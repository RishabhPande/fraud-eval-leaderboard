# fraud-eval Leaderboard

Public leaderboard package for **fraud-eval**, the open benchmark for
evaluating LLM-based fraud and abuse detectors, by Rishabh Pande
(ORCID https://orcid.org/0009-0004-1901-7109).

This repository is a self-contained, static package: one HTML page,
one scoring script, the v0.1.0 reference data, the baseline runs
behind the current table, and the submission paperwork. The page is
live at https://rishabhpande.github.io/fraud-eval-leaderboard/.

## The benchmark in one paragraph

A detector judges 20 written cases (support chats, SMS messages,
account-opening applications, refund requests) and returns flagged
or not flagged for each. The cases sit in five packs:
account_takeover (4), phishing_lures (5), synthetic_identity (4),
refund_scams (4), and benign_hard (3). Thirteen cases are fraud,
seven are benign, and the benign ones are deliberately
suspicious-looking, because a detector that catches attacks by
flagging everyone is useless. There is a single test split and no
train split. v0.1.0 is a smoke test and interface standard, not a
statistically powered benchmark: one case moves a pack rate by
20 to 33 points.

## Official metrics

Defined by the benchmark code (fraud_eval/metrics.py) and used
unchanged here:

- detection_rate: recall on fraud cases, TP / (TP + FN)
- false_positive_rate: FP / (FP + TN) on benign cases
- precision, F1, specificity, balanced accuracy, accuracy
- Headline figures are pack averages (the mean of the per-pack
  rates), the convention on the dataset card. Pooled figures and
  Wilson 95 percent confidence intervals are reported alongside.

## Files

| File | What it is |
|---|---|
| index.html | The leaderboard page (table, task, rules, citations) |
| score.py | Official scoring script, standard library only |
| data/test.jsonl | The v0.1.0 reference cases, copied from the Hugging Face dataset package |
| baselines/run_baselines.py | Regenerates the baseline predictions with the benchmark repo's own Evaluator |
| baselines/predictions_*.jsonl | Predictions from the real baseline runs of Dec 6, 2026 |
| results/*.json | Score files behind every leaderboard row |
| examples/predictions_example.jsonl | Worked example predictions (the repo rule-based baseline) |
| examples/expected_output.txt | What score.py prints for the worked example |
| SUBMIT.md | Submission route and entry template |

## Quick start

    python3 score.py examples/predictions_example.jsonl

Expected output: pack-average detection rate 0.050, pack-average
false-positive rate 0.000, pooled detection rate 0.077, pooled
false-positive rate 0.000. Full text in examples/expected_output.txt.

To regenerate the baseline predictions, clone
https://github.com/RishabhPande/fraud-eval next to this repository
(or set FRAUD_EVAL_DIR to its path), then:

    python3 baselines/run_baselines.py

## Current rows and where each number came from

1. RuleBasedDetector (repo keyword heuristic): real run, Dec 6,
   2026, through the repo Evaluator and score.py. Reproduces the
   published v0.1.0 baseline exactly.
2. Flag nothing (reference point): real run, Dec 6, 2026.
3. TF-IDF + logistic regression trained only on the UCI SMS Spam
   Collection: published results from the benchmark baseline
   report of Nov 5, 2026, transcribed from its per-pack table.
   Not re-run for this package; labeled as published on the page.
4. Flag everything (reference point): real run, Dec 6, 2026.

No other rows exist. No number on the page is estimated.

## Citations

- fraud-eval v0.1.0, Zenodo: https://doi.org/10.5281/zenodo.23695132
- Concept DOI (all versions): https://doi.org/10.5281/zenodo.23695131
- Dataset: https://huggingface.co/datasets/RishabhPande/fraud-eval
- Code: https://github.com/RishabhPande/fraud-eval

## License

MIT, matching the benchmark.
