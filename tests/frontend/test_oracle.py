"""Exercise the public oracle CLI in fresh isolated processes."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parents[1] / "scripts/frontend_oracle.py"
FIXTURE = HERE / "v1.json"


def run(*args):
    return subprocess.run([sys.executable, "-I", SCRIPT, *args],
                          capture_output=True, timeout=10)


class Oracle(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(FIXTURE.read_bytes())
        self.cases = self.data["cases"]
        self.by_id = {c["id"]: c for c in self.cases}

    def fail_comparison(self, message, *args):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "mutant.json"
            path.write_text(json.dumps(self.data))
            result = run("--compare", path, "--engine", "test-vm", *args)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(message, result.stderr.decode())
        self.assertNotIn(b"Traceback", result.stderr)
        return result

    def test_reproduction(self):
        for _ in range(2):
            result = run("--generate")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, FIXTURE.read_bytes())
        result = run()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["tokens"]["skipped"], 2)

    def test_unicode_position(self):
        case = self.by_id["unicode"]
        self.assertEqual(case["tokens"]["records"][1]["end"], [1, 1])
        self.assertEqual(case["ast"]["tree"]["fields"]["body"][0]["fields"]
                         ["targets"][0]["attributes"]["end_col_offset"], 2)
        case["tokens"]["records"][1]["end"][1] += 1
        self.fail_comparison("test-vm unicode tokens.records[1].end[1]")

    def test_scope_and_rejection(self):
        case = self.by_id["return-scope"]
        self.assertEqual(case["ast"]["status"], "accepted")
        self.assertEqual(case["tokens"]["status"], "skipped")
        self.assertEqual(case["compile"]["error"]["msg"], "'return' outside function")
        case["compile"]["error"]["msg"] = "generic failure"
        self.fail_comparison("test-vm return-scope compile.error.msg")

    def test_rejection_position(self):
        case = self.by_id["leading-zero"]
        self.assertEqual(case["tokens"]["status"], "skipped")
        self.assertEqual(case["ast"]["status"], "rejected")
        case["compile"]["error"]["end_offset"] += 1
        self.fail_comparison("test-vm leading-zero compile.error.end_offset")

    def test_mode_and_selection(self):
        result = run("--case", "empty")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["tokens"]["matched"], 1)
        self.by_id["empty"]["mode"] = "eval"
        self.fail_comparison("empty.mode")

    def test_missing_outcome(self):
        del self.cases[0]["ast"]
        self.fail_comparison("control ast")

    def test_duplicate(self):
        self.cases.append(self.cases[0])
        self.fail_comparison("duplicate ID")

    def test_bad_bytes(self):
        self.cases[0]["source_b64"] = "!!!"
        self.fail_comparison("source_b64")

    def test_empty_selection(self):
        self.fail_comparison("unknown case", "--case", "absent")
        self.cases.clear()
        self.fail_comparison("empty")

    def test_bad_envelope(self):
        self.data["schema"] = True
        self.fail_comparison("schema")
        self.data = []
        self.fail_comparison("envelope")

    def test_unsupported(self):
        self.cases[0]["tokens"] = {"status": "unsupported", "reason": "no adapter"}
        result = self.fail_comparison("unsupported")
        self.assertEqual(json.loads(result.stdout)["tokens"]["unsupported"], 1)
        self.by_id["return-scope"]["compile"] = self.cases[0]["tokens"]
        result = self.fail_comparison("return-scope compile")
        self.assertEqual(json.loads(result.stdout)["compile"]["different"], 1)

    def test_wrong_version(self):
        result = subprocess.run([sys.executable, "-I", "-c",
                                 "import runpy,sys; sys.version_info=(3,12,15); "
                                 "runpy.run_path(sys.argv.pop(),run_name='__main__')",
                                 SCRIPT], capture_output=True, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"need isolated CPython 3.12.16", result.stderr)


if __name__ == "__main__":
    unittest.main()
