"""Exercise audit rejection paths in memory using two genuine SCALE runs."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check
import scale


class Controls(unittest.TestCase):
    def test_malformed_suffix(self):
        case = scale.malformed("control", b"print(1)\n")
        expected = case.expected("x.py")
        self.assertEqual(scale.classify(case, expected, expected, expected, "x.py"), "comparable")
        for bad in (scale.REJECT, (1, b"1\n", expected[2]), (1, b"", expected[2][:-1])):
            self.assertEqual(scale.classify(case, expected, expected, bad, "x.py"), "failed")
            self.assertEqual(scale.classify(case, bad, bad, bad, "x.py"), "failed")

    def test_classifier(self):
        case = scale.Case("control", b"print(1)\n", b"1\n")
        for bad in (scale.REJECT, (0, b"1\n", b"warning"), (0, b"2\n", b"")):
            self.assertEqual(scale.classify(case, bad, bad, bad), "failed")

    def test_audit(self):
        for mutated, folder in enumerate(folders):
            raw = (folder / "manifest.json").read_bytes()
            original = (folder / "report.json").read_bytes()
            check.validate(folder, mutated, binary, raw, original)
            for label in ("promotion", "nonzero", "diagnostic", "leak", "status",
                          "digest", "binary", "counts", "eligible", "duplicate"):
                with self.subTest(folder=folder, label=label):
                    report = json.loads(original)
                    manifest = json.loads(raw)
                    rows = report["cases"]
                    dense = rows["dense-1"]
                    fields = rows["fields-256"]
                    if label == "promotion":
                        manifest["cases"]["fields-256"]["kind"] = "supported"
                        fields.update(coral=fields["python"], outcome="comparable")
                        report["eligible"] = sorted(report["eligible"] + ["fields-256"])
                    elif label == "nonzero":
                        failure = scale.record(scale.REJECT)
                        manifest["cases"]["dense-1"]["expected"] = failure
                        dense.update(expected=failure, python=failure, coral=failure)
                    elif label == "diagnostic":
                        rows["dense-1-bad"]["coral"] = scale.record((1, b"", b"wrong"))
                    elif label == "leak":
                        fields["coral"] = scale.record((1, b"leak", b""))
                    elif label == "status":
                        bad = scale.record((1, b"20\n", b"unexpected"))
                        dense.update(python=bad, coral=bad)
                    elif label == "digest":
                        fields["coral"]["stderr_sha256"] = "0" * 64
                    elif label == "binary":
                        report["coral_sha256"] = "0" * 64
                    elif label == "counts":
                        report["counts"]["comparable"] += 1
                    elif label == "eligible":
                        report["eligible"].append("fields-256")
                    changed = check.canonical(manifest)
                    report["manifest_sha256"] = scale.digest(changed)
                    encoded = check.canonical(report)
                    if label == "duplicate":
                        encoded = b'{"attempted": 35,' + encoded[1:]
                    with self.assertRaises(ValueError):
                        check.validate(folder, mutated, binary, changed, encoded)


if __name__ == "__main__":
    clean, mutated = map(Path, sys.argv[1:])
    folders = (clean, mutated)
    binary = Path("build/coral")
    unittest.main(argv=[sys.argv[0]])
