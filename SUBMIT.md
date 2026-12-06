# Submitting a detector to the fraud-eval leaderboard

Ranked submissions are public: system name, author, and method go
on the table. That is the point. A listing is third-party evidence
that the benchmark is used, and it only works if every row can be
checked.

## The route

Use either of the benchmark's existing channels:

1. GitHub: open an issue on
   https://github.com/RishabhPande/fraud-eval with the title
   "Leaderboard submission: YOUR SYSTEM NAME".
2. Hugging Face: open a discussion on
   https://huggingface.co/datasets/RishabhPande/fraud-eval with
   the same title.

Attach or link your predictions file. Do not paste scores without
the predictions file: entries are verified by re-running the
official scoring script (score.py) on the file before listing,
and unverifiable entries are not listed.

## Predictions format

JSON Lines, one object per line, one line per test case, every
case id exactly once:

    {"id": "ato-001", "flagged": true, "confidence": 0.92, "cost_usd": 0.004}
    {"id": "ato-002", "flagged": false, "confidence": 0.10, "cost_usd": 0.004}

- id: required, must match a case id in data/test.jsonl
- flagged: required, true or false (your verdict for the case)
- confidence: optional, 0.0 to 1.0
- cost_usd: optional, your inference cost for that decision

Score your file before submitting:

    python3 score.py your_predictions.jsonl

## Entry template

Copy this into the issue or discussion and fill every field.

    System name:
    System version or date:
    Author / team (as you want it credited):
    Contact (email or profile link):
    Benchmark version scored: v0.1.0
    Method in two or three sentences (model, prompting, rules):
    Training data disclosure (what the system was trained or
      tuned on; state explicitly that no fraud-eval test cases
      were used in training or tuning):
    Detector type (LLM, classifier, rules, hybrid, human):
    Cost per decision, if any (or "free / local"):
    Predictions file (attached or linked):
    Scores from score.py (paste the full output):
    Link to code or write-up (optional but encouraged):

## Rules

- No training or tuning on the test cases. The 20 v0.1.0 cases
  are the test set. Systems fitted to them are removed when
  discovered, with a note.
- Disclose training data. Undisclosed training data is grounds
  for removal.
- One entry per system version. A materially changed system is a
  new entry; old entries stay for the record.
- The maintainer may re-run, spot-check, or decline any entry.
  Listing is at the maintainer's discretion, and the reason for a
  decline is given in the submission thread.
- By submitting you agree your system name, author credit, method
  summary, and scores are published on the leaderboard page under
  the benchmark's MIT-licensed project pages.

## What happens after you submit

1. The maintainer re-runs score.py on your predictions file.
2. If the scores match your pasted output and the template is
   complete, the row is added to the leaderboard with the
   submission date and a link back to your submission thread.
3. If anything does not check out, you hear why in the thread,
   and you can fix and resubmit.
