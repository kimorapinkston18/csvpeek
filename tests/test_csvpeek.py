"""Tests for csvpeek using only the standard library (unittest)."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from csvpeek.cli import main
from csvpeek.core import _infer_type, head, numeric_stats, summarize

SAMPLE = """name,age,score,active,notes
alice,34,91.5,true,likes cats
bob,28,77.0,false,
carol,41,88.25,true,team lead
dan,28,,false,on leave
"""


class CsvpeekTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.csv_path = Path(self.tmp.name) / "sample.csv"
        self.csv_path.write_text(SAMPLE, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    # --- type inference -------------------------------------------------

    def test_infer_int(self):
        self.assertEqual(_infer_type(["1", "2", "30"]), "int")

    def test_infer_float(self):
        self.assertEqual(_infer_type(["1.5", "2", "3.0"]), "float")

    def test_infer_bool(self):
        self.assertEqual(_infer_type(["true", "FALSE", "yes"]), "bool")

    def test_infer_str(self):
        self.assertEqual(_infer_type(["1", "two", "3"]), "str")

    def test_infer_empty(self):
        self.assertEqual(_infer_type(["", "  ", ""]), "empty")

    def test_empty_values_ignored_for_inference(self):
        self.assertEqual(_infer_type(["", "42", ""]), "int")

    # --- summarize ------------------------------------------------------

    def test_summarize_shape(self):
        summary = summarize(self.csv_path)
        self.assertEqual(summary.rows, 4)
        self.assertEqual([c.name for c in summary.columns],
                         ["name", "age", "score", "active", "notes"])

    def test_summarize_types(self):
        summary = summarize(self.csv_path)
        types = {c.name: c.inferred_type for c in summary.columns}
        self.assertEqual(types["age"], "int")
        self.assertEqual(types["score"], "float")
        self.assertEqual(types["active"], "bool")
        self.assertEqual(types["name"], "str")

    def test_summarize_empty_counts(self):
        summary = summarize(self.csv_path)
        score = next(c for c in summary.columns if c.name == "score")
        self.assertEqual(score.non_empty, 3)
        self.assertEqual(score.empty, 1)

    def test_summarize_unique(self):
        summary = summarize(self.csv_path)
        age = next(c for c in summary.columns if c.name == "age")
        self.assertEqual(age.unique, 3)  # 34, 28, 41 (28 repeats)

    # --- numeric stats ---------------------------------------------------

    def test_stats_columns(self):
        stats = numeric_stats(self.csv_path)
        self.assertEqual(set(stats), {"age", "score"})

    def test_stats_values(self):
        stats = numeric_stats(self.csv_path)
        self.assertEqual(stats["age"]["min"], 28)
        self.assertEqual(stats["age"]["max"], 41)
        self.assertAlmostEqual(stats["age"]["mean"], 32.75)
        self.assertEqual(stats["score"]["count"], 3)

    # --- head -------------------------------------------------------------

    def test_head_limits_rows(self):
        header, rows = head(self.csv_path, n=2)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0][0], "alice")

    # --- CLI ----------------------------------------------------------------

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_cli_head(self):
        code, out, _ = self.run_cli("head", str(self.csv_path), "-n", "1")
        self.assertEqual(code, 0)
        self.assertIn("alice", out)
        self.assertNotIn("bob", out)

    def test_cli_info(self):
        code, out, _ = self.run_cli("info", str(self.csv_path))
        self.assertEqual(code, 0)
        self.assertIn("4 rows x 5 columns", out)

    def test_cli_stats(self):
        code, out, _ = self.run_cli("stats", str(self.csv_path))
        self.assertEqual(code, 0)
        self.assertIn("age", out)

    def test_cli_missing_file(self):
        code, _, err = self.run_cli("info", "does-not-exist.csv")
        self.assertEqual(code, 2)
        self.assertIn("no such file", err)

    def test_cli_empty_file(self):
        empty = Path(self.tmp.name) / "empty.csv"
        empty.write_text("", encoding="utf-8")
        code, _, err = self.run_cli("info", str(empty))
        self.assertEqual(code, 2)
        self.assertIn("empty", err)


if __name__ == "__main__":
    unittest.main()
