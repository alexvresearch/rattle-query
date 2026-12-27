"""Exercise the SQLite checker with controlled output from the query runner."""
import pathlib, shutil, subprocess, sys, tempfile, unittest


class CheckerTest(unittest.TestCase):
    def check_output(self, output, query="SELECT id FROM e;"):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "examples").mkdir()
            tools = root / "tools"
            tools.mkdir()
            for name in ("against_sqlite.py", "show.rt"):
                shutil.copy(pathlib.Path(__file__).with_name(name), tools)
            (tools / "queries.sql").write_text(query)
            (root / "run").write_text("#!/bin/sh\ncat output\n")
            (root / "run").chmod(0o700)
            (root / "output").write_text(output)
            return subprocess.run([sys.executable, "tools/against_sqlite.py", "0"],
                                  cwd=root, capture_output=True, text=True)

    def test_empty_result_needs_a_header(self):
        self.assertEqual(self.check_output("0\x1fok\n").returncode, 0)
        missing = self.check_output("")
        self.assertNotEqual(missing.returncode, 0, missing.stdout)

    def test_invalid_records(self):
        ok = "0\x1fok\n"
        row = "0\x1frow\x1fi1\n"
        for output in (ok + ok, ok + "1\x1fok\n", ok + "0\x1fbad\n", row,
                       "0\x1ferror\x1fOverflow\n" + row):
            with self.subTest(output=output):
                result = self.check_output(output)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("query", result.stderr)

    def test_invalid_cells_do_not_match_text_or_false(self):
        for cell, sql in (("xAda", "SELECT 'Ada'"), ("bunknown", "SELECT 0")):
            with self.subTest(cell=cell):
                result = self.check_output(f"0\x1fok\n0\x1frow\x1f{cell}\n", sql)
                self.assertNotEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
