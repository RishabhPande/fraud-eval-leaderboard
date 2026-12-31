#!/usr/bin/env python3
"""Generate baseline predictions for the fraud-eval leaderboard.

Runs detectors through the benchmark repository's own Evaluator
(code verified identical to github.com/RishabhPande/fraud-eval) and
writes one predictions JSONL per detector, in the format score.py
expects. Every predictions file here is the output of a real run.

Detectors:
  rule_based   the repository's shipped RuleBasedDetector
               (keyword heuristic, deliberately weak floor)
  flag_all     reference point: flags every case
  flag_none    reference point: flags no case

Usage: python3 run_baselines.py

Needs the benchmark code: a checkout of RishabhPande/fraud-eval next
to this repository (or at FRAUD_EVAL_DIR), or an installed fraud_eval.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

REPO = Path(os.environ.get("FRAUD_EVAL_DIR")
            or Path(__file__).resolve().parents[2] / "fraud-eval")
sys.path.insert(0, str(REPO))

from fraud_eval import AttackPack, Evaluator          # noqa: E402
from fraud_eval.detector import DetectorResult, RuleBasedDetector  # noqa: E402

OUT = Path(__file__).parent


class FlagAll:
    def decide(self, case):
        return DetectorResult(flagged=True, confidence=1.0, label="flag_all")


class FlagNone:
    def decide(self, case):
        return DetectorResult(flagged=False, confidence=0.0, label="flag_none")


def write_predictions(name: str, detector) -> None:
    packs = [AttackPack.load(n) for n in AttackPack.available()]
    results = Evaluator(detector).run(packs)
    path = OUT / f"predictions_{name}.jsonl"
    with path.open("w", encoding="utf-8") as fh:
        for cr in results.case_results:
            fh.write(json.dumps({
                "id": cr.case_id,
                "flagged": bool(cr.result.flagged),
                "confidence": cr.result.confidence,
            }) + "\n")
    print(f"{name}: wrote {path} ({len(results.case_results)} predictions)")
    print(results.summary())


if __name__ == "__main__":
    write_predictions("rule_based", RuleBasedDetector())
    write_predictions("flag_all", FlagAll())
    write_predictions("flag_none", FlagNone())
