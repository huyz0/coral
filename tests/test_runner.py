"""Fault injection tests for the local Coral development runner."""
import contextlib
import io
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
loader = SourceFileLoader("runner", str(SCRIPTS / "coral"))
runner = module_from_spec(spec_from_loader("runner", loader))
loader.exec_module(runner)


class Gates(unittest.TestCase):
    def test_execution_required(self):
        good = dict(picked=2, executed=2, passed=2, failed=0, skipped=0, refused=0,
                    cached=0, omitted=0, ok=True, requested_engine="native",
                    choices=[{"observation": {"engine": "native", "ran": 1}}] * 2)
        self.assertEqual(runner.blood_counts(good, "native")["passed"], 2)
        for change in [dict(picked=0, executed=0, passed=0, choices=[]),
                       dict(skipped=1), dict(executed=1), dict(cached=1), dict(refused=1),
                       dict(choices=[{"observation": {"engine": "vm", "ran": 1}}] * 2)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                runner.blood_counts(good | change, "native")
        with self.assertRaises(ValueError):
            runner.blood_counts(good, "native", expected=115)

    def test_missing_native_results(self):
        vm = {"passed": len(runner.cases()), "skipped": 0, "failed": 0}
        with patch.object(runner, "output", return_value=json.dumps({"vm": vm})), \
                self.assertRaisesRegex(KeyError, "native"):
            runner.oracle()

    def test_replaced_corpus(self):
        with patch.object(Path, "read_text", return_value=json.dumps(["print(1)"] * 15)), \
                self.assertRaisesRegex(ValueError, "M0"):
            runner.cases()

    def test_stale_binary(self):
        with patch.object(runner, "CLI", Path(sys.executable)), \
                patch.object(runner, "output", return_value="ok"), self.assertRaises(ValueError):
            runner.release()

    def test_timeout_and_nonzero(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            runner.run(sys.executable, "-c", "import time; time.sleep(10)", timeout=0.02)
        with self.assertRaises(ValueError):
            runner.run(sys.executable, "-c", "raise SystemExit(2)")

    def test_benchmark_rejects_mismatch(self):
        for result in [(b"2", b""), (b"1", b"warning")]:
            with patch.object(runner, "run", side_effect=[(b"1", b""), result]), \
                    self.assertRaises(ValueError):
                runner.compare(["-c", "print(1)"], 0)

    def test_report_cannot_replace_fixtures(self):
        with self.assertRaises(ValueError):
            runner.report_path("check", Path("tests/cases.json"))

    def test_failed_gate_overwrites_prior_success(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(runner, "REPORTS", Path(tmp)), \
                patch.object(runner, "tools", side_effect=ValueError("wrong compiler")), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            path = Path(tmp) / "doctor.json"
            path.write_text('{"status":"passed"}')
            self.assertEqual(runner.execute("doctor", path), 1)
            report = json.loads(path.read_text())
            self.assertEqual(report["status"], "failed")
            self.assertEqual(report["error"], "wrong compiler")


if __name__ == "__main__":
    if sys.argv[1:] == ["--json"]:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(Gates)
        result = unittest.TextTestRunner(stream=io.StringIO()).run(suite)
        if not result.wasSuccessful():
            for test, error in result.failures + result.errors:
                print(test, error, file=sys.stderr)
            sys.exit(1)
        print(json.dumps({"passed": result.testsRun - len(result.skipped),
                          "failed": 0, "skipped": len(result.skipped)}))
    else:
        unittest.main()
