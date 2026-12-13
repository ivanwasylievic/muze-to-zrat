import contextlib
import io
import pathlib
import runpy
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "tools/pilot_dry_run.py"


class DryRun(unittest.TestCase):
    def test_exact_summary_and_determinism(self):
        def run():
            return subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True)
        a = run()
        self.assertEqual(a.returncode, 0, a.stdout + a.stderr)
        self.assertTrue(a.stdout.endswith("Scénáře: 5; formálně připraveno: 2; blokováno: 3; odchylky: 0\n"))
        self.assertIn("M1–M9 nejsou měřeny", a.stdout)
        self.assertEqual(a.stdout, run().stdout)

    def test_dry_run_no_files_and_rejects_input(self):
        with tempfile.TemporaryDirectory() as work:
            for args, code in (([], 0), (["private.json"], 2)):
                p = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=work, capture_output=True)
                self.assertEqual(p.returncode, code)
                self.assertEqual(list(pathlib.Path(work).iterdir()), [])

    def test_deviation_and_error_are_not_printed_as_input(self):
        sys.path.insert(0, str(SCRIPT.parent))
        try:
            main = runpy.run_path(str(SCRIPT))["main"]
        finally:
            sys.path.pop(0)
        def failure(rec):
            raise ValueError("NEVER_PRINT")
        def deviation(rec):
            return {"ready_for_handover": True, "blockers": [], "info": ["NEVER_PRINT"]}
        for validate in (deviation, failure):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertNotEqual(main([], validate), 0)
            self.assertNotIn("NEVER_PRINT", out.getvalue())


if __name__ == "__main__":
    unittest.main()
