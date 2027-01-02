#!/usr/bin/env python3
"""Official scoring script for the fraud-eval leaderboard.

Scores a predictions file against the fraud-eval test set using the
benchmark's own metric definitions, taken from fraud_eval/metrics.py
(PackMetrics) in the benchmark code repository:
https://github.com/RishabhPande/fraud-eval

Metrics reported per pack and overall:
  detection_rate       recall on fraud cases, TP / (TP + FN)
  false_positive_rate  FP / (FP + TN) on benign cases
  precision            TP / (TP + FP)
  f1_score             2TP / (2TP + FP + FN)
  balanced_accuracy    mean of detection rate and specificity
  accuracy             (TP + TN) / all cases

Overall numbers are reported two ways, matching how the benchmark
itself reports them:
  pack-average  the mean of the per-pack rates (the headline figures
                used on the dataset card and by the repo Evaluator)
  pooled        all cases pooled into one confusion matrix

Wilson 95 percent confidence intervals are given for the pooled
detection rate and pooled false-positive rate, the same convention
as the benchmark's published baseline report.

Predictions file format: JSON Lines, one object per line:
  {"id": "ato-001", "flagged": true}
Optional fields: "confidence" (0.0 to 1.0), "cost_usd" (number).
Every test case id must appear exactly once. Unknown or missing
ids are rejected.

Usage:
  python3 score.py predictions.jsonl
  python3 score.py predictions.jsonl --data data/test.jsonl --json out.json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z / denom) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, centre - half), min(1.0, centre + half))


def pack_metrics(name: str, rows: list[tuple[bool, bool]]) -> dict:
    """rows: list of (label, flagged). Mirrors fraud_eval.metrics.PackMetrics."""
    tp = sum(1 for lab, f in rows if lab and f)
    fn = sum(1 for lab, f in rows if lab and not f)
    fp = sum(1 for lab, f in rows if not lab and f)
    tn = sum(1 for lab, f in rows if not lab and not f)
    detection = tp / (tp + fn) if (tp + fn) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    specificity = tn / (tn + fp) if (tn + fp) else 0.0
    f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0
    return {
        "pack": name,
        "n_cases": len(rows),
        "n_fraud": tp + fn,
        "n_benign": fp + tn,
        "tp": tp, "fn": fn, "fp": fp, "tn": tn,
        "detection_rate": detection,
        "false_positive_rate": fpr,
        "precision": precision,
        "specificity": specificity,
        "f1_score": f1,
        "balanced_accuracy": (detection + specificity) / 2,
        "accuracy": (tp + tn) / len(rows) if rows else 0.0,
    }


def _no_repeated_keys(pairs: list) -> dict:
    # json keeps the last value, so a repeated "flagged" would be scored silently
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"key {key!r} appears twice")
        out[key] = value
    return out


def load_jsonl(path: Path) -> list[dict]:
    """One JSON object per line. Errors name the file and line."""
    out = []
    # utf-8-sig also accepts the byte-order mark some Windows editors add
    with path.open(encoding="utf-8-sig") as fh:
        for number, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            where = f"error: {path.name} line {number}"
            try:
                row = json.loads(line, object_pairs_hook=_no_repeated_keys)
            except ValueError as exc:
                raise SystemExit(f"{where}: {exc}")
            if not isinstance(row, dict) or not isinstance(row.get("id"), str):
                raise SystemExit(f'{where}: expected an object with a text "id"')
            out.append(row)
    return out


def score(predictions_path: Path, data_path: Path) -> dict:
    cases = load_jsonl(data_path)
    preds = load_jsonl(predictions_path)

    ref = {c["id"]: bool(c["label"]) for c in cases}
    pack_of = {c["id"]: c["pack"] for c in cases}

    seen: dict[str, bool] = {}
    for p in preds:
        cid = p.get("id")
        if cid not in ref:
            raise SystemExit(f"error: unknown case id in predictions: {cid!r}")
        if cid in seen:
            raise SystemExit(f"error: duplicate prediction for case id: {cid!r}")
        if not isinstance(p.get("flagged"), bool):
            raise SystemExit(f"error: 'flagged' must be true or false for id {cid!r}")
        seen[cid] = p["flagged"]
    missing = sorted(set(ref) - set(seen))
    if missing:
        raise SystemExit(f"error: predictions missing for case ids: {missing}")

    by_pack: dict[str, list[tuple[bool, bool]]] = {}
    for cid, label in ref.items():
        by_pack.setdefault(pack_of[cid], []).append((label, seen[cid]))

    packs = [pack_metrics(name, by_pack[name]) for name in sorted(by_pack)]
    pooled = pack_metrics("pooled", [(lab, seen[cid]) for cid, lab in ref.items()])

    rate_keys = ["detection_rate", "false_positive_rate", "precision",
                 "f1_score", "balanced_accuracy", "accuracy"]
    pack_average = {k: sum(p[k] for p in packs) / len(packs) for k in rate_keys}
    pack_average["n_cases"] = pooled["n_cases"]

    det_lo, det_hi = wilson(pooled["tp"], pooled["tp"] + pooled["fn"])
    fpr_lo, fpr_hi = wilson(pooled["fp"], pooled["fp"] + pooled["tn"])

    return {
        "n_cases": pooled["n_cases"],
        "n_fraud": pooled["n_fraud"],
        "n_benign": pooled["n_benign"],
        "packs": packs,
        "pack_average": pack_average,
        "pooled": pooled,
        "pooled_detection_rate_wilson95": [round(det_lo, 4), round(det_hi, 4)],
        "pooled_false_positive_rate_wilson95": [round(fpr_lo, 4), round(fpr_hi, 4)],
    }


def fmt(x: float) -> str:
    return f"{x:.3f}"


def print_report(r: dict) -> None:
    print(f"fraud-eval official scoring: {r['n_cases']} cases "
          f"({r['n_fraud']} fraud, {r['n_benign']} benign)")
    print()
    header = (f"{'pack':<20} {'cases':>5} {'detect':>7} {'FPR':>7} "
              f"{'prec':>6} {'F1':>6} {'balacc':>7}")
    print(header)
    print("-" * len(header))
    for p in r["packs"]:
        print(f"{p['pack']:<20} {p['n_cases']:>5} {fmt(p['detection_rate']):>7} "
              f"{fmt(p['false_positive_rate']):>7} {fmt(p['precision']):>6} "
              f"{fmt(p['f1_score']):>6} {fmt(p['balanced_accuracy']):>7}")
    pa, po = r["pack_average"], r["pooled"]
    print("-" * len(header))
    print(f"{'PACK-AVERAGE':<20} {pa['n_cases']:>5} {fmt(pa['detection_rate']):>7} "
          f"{fmt(pa['false_positive_rate']):>7} {fmt(pa['precision']):>6} "
          f"{fmt(pa['f1_score']):>6} {fmt(pa['balanced_accuracy']):>7}")
    print(f"{'POOLED':<20} {po['n_cases']:>5} {fmt(po['detection_rate']):>7} "
          f"{fmt(po['false_positive_rate']):>7} {fmt(po['precision']):>6} "
          f"{fmt(po['f1_score']):>6} {fmt(po['balanced_accuracy']):>7}")
    print()
    print(f"pooled detection rate {fmt(po['detection_rate'])} "
          f"(Wilson 95 CI {r['pooled_detection_rate_wilson95']})")
    print(f"pooled false-positive rate {fmt(po['false_positive_rate'])} "
          f"(Wilson 95 CI {r['pooled_false_positive_rate_wilson95']})")
    print()
    print("Note: with 20 cases, one case moves a pack rate by 20 to 33 points. "
          "Treat v0.1.0 scores as a smoke test, not production results.")


def main() -> int:
    ap = argparse.ArgumentParser(description="Score a fraud-eval predictions file.")
    ap.add_argument("predictions", help="predictions JSONL file")
    ap.add_argument("--data", default=str(Path(__file__).parent / "data" / "test.jsonl"),
                    help="reference test.jsonl (default: bundled v0.1.0 copy)")
    ap.add_argument("--json", default=None, help="also write full results as JSON here")
    args = ap.parse_args()

    result = score(Path(args.predictions), Path(args.data))
    print_report(result)
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(f"\nwrote {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
