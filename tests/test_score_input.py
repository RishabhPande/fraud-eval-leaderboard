"""Submitted prediction files get a clear error instead of a traceback."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOOD = (ROOT / "baselines" / "predictions_rule_based.jsonl").read_text(encoding="utf-8")


def run(text, encoding="utf-8"):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp, "p.jsonl")
        path.write_text(text, encoding=encoding)
        return subprocess.run([sys.executable, str(ROOT / "score.py"), str(path)],
                              capture_output=True, text=True, timeout=60)


class ScoreInput(unittest.TestCase):
    def assert_rejected(self, first_line, message):
        rest = GOOD.split("\n", 1)[1]
        done = run(first_line + "\n" + rest)
        self.assertEqual(done.returncode, 1)
        self.assertIn("p.jsonl line 1", done.stderr)
        self.assertIn(message, done.stderr)
        self.assertNotIn("Traceback", done.stderr)

    def test_bad_lines_are_named(self):
        first = json.loads(GOOD.split("\n", 1)[0])
        self.assert_rejected('{"id": "ato-001", "flagged": true,}', "error")
        self.assert_rejected('["ato-001", true]', "expected an object")
        self.assert_rejected(json.dumps(dict(first, id=[first["id"]])), "expected an object")
        self.assert_rejected(
            '{"id": "%s", "flagged": false, "flagged": true}' % first["id"], "appears twice")

    def test_byte_order_mark_is_accepted(self):
        plain, marked = run(GOOD), run(GOOD, encoding="utf-8-sig")
        self.assertEqual(marked.returncode, 0, marked.stderr)
        self.assertEqual(marked.stdout, plain.stdout)


if __name__ == "__main__":
    unittest.main()
