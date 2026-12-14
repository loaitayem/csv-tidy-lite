import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from csvtidy_lite import clean_headers, main, tidy_csv


class TestCsvTidyLite(unittest.TestCase):
    def test_clean_headers_snake_disambiguates_duplicates_and_blanks(self):
        self.assertEqual(
            clean_headers([" Email ", "", "Plan", "Plan"], mode="snake"),
            ["email", "col_2", "plan", "plan_2"],
        )

    def test_dedupe_ignore_case_and_collapse_space(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.csv"
            dst = Path(tmp) / "out.csv"
            src.write_text(
                "Email,Name,Plan\n"
                "ana@example.com,Ana  Silva,Free\n"
                "ANA@example.com ,Ana Silva,Free\n"
                "ben@example.com,Ben  Okoye,Pro\n",
                encoding="utf-8",
            )
            stats = tidy_csv(
                src,
                dst,
                header_mode="snake",
                collapse_space=True,
                dedupe_on=["Email"],
                ignore_case=True,
            )
            self.assertEqual(stats["rows_in"], 3)
            self.assertEqual(stats["rows_out"], 2)
            self.assertEqual(stats["duplicates_removed"], 1)
            self.assertEqual(
                dst.read_text(encoding="utf-8").splitlines(),
                [
                    "email,name,plan",
                    "ana@example.com,Ana Silva,Free",
                    "ben@example.com,Ben Okoye,Pro",
                ],
            )

    def test_keep_last_preserves_later_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.csv"
            dst = Path(tmp) / "out.csv"
            src.write_text(
                "id,status\n1,old\n1,new\n2,ok\n",
                encoding="utf-8",
            )
            stats = tidy_csv(src, dst, dedupe_on=["id"], keep="last")
            self.assertEqual(stats["rows_out"], 2)
            self.assertIn("1,new", dst.read_text(encoding="utf-8"))
            self.assertNotIn("1,old", dst.read_text(encoding="utf-8"))

    def test_blank_keys_are_never_collapsed(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.csv"
            dst = Path(tmp) / "out.csv"
            src.write_text("id,val\n,a\n,b\n", encoding="utf-8")
            stats = tidy_csv(src, dst, dedupe_on=["id"])
            self.assertEqual(stats["rows_out"], 2)
            self.assertEqual(stats["duplicates_removed"], 0)

    def test_refuses_overwrite_without_force(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.csv"
            dst = Path(tmp) / "out.csv"
            src.write_text("a\n1\n", encoding="utf-8")
            dst.write_text("existing\n", encoding="utf-8")
            rc = main([str(src), "-o", str(dst)])
            self.assertEqual(rc, 2)
            self.assertEqual(dst.read_text(encoding="utf-8"), "existing\n")

    def test_dry_run_writes_no_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.csv"
            dst = Path(tmp) / "out.csv"
            src.write_text("a\n1\n1\n", encoding="utf-8")
            rc = main([str(src), "-o", str(dst), "--dedupe-on", "a", "--dry-run"])
            self.assertEqual(rc, 0)
            self.assertFalse(dst.exists())


if __name__ == "__main__":
    unittest.main()
