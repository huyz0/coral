"""Exercise profile validation against a genuine smoke or full result."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cli_profile as profile


class Controls(unittest.TestCase):
    def test_manifest_and_schedule(self):
        spec = profile.workload("/tmp/input.py")
        self.assertEqual((len(spec), sum(len(v[2]) for v in spec.values())), (15, 38))
        for seed in profile.SEEDS:
            order = list(profile.schedule(seed, 100, 3))
            self.assertEqual(len(set(order)), 38*103)
            self.assertEqual(sum(i >= 0 for i, _, _ in order), 3800)

    def test_statistics(self):
        values = [[i]*7 for i in range(1, 101)]
        self.assertEqual(profile.statistics(values, 100)["peak_kib"], dict(median=50.5, p95=95))
        self.assertIsNone(profile.statistics(values[:1], 1)["wall_ns"]["p95"])
        with self.assertRaises(ValueError):
            profile.statistics(values, 99)

    def test_saved_evidence(self):
        profile.audit(source)
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder)
            for pattern in ("*.json", "*.jsonl"):
                for p in source.glob(pattern):
                    (d/p.name).write_bytes(p.read_bytes())
            profile.audit(d)
            p = d/"3301.jsonl"
            lines = p.read_bytes().splitlines(keepends=True)
            for name, change in (
                ("missing", lines[:-1]), ("duplicate", lines+[lines[-1]]),
                ("reordered", [lines[1], lines[0], *lines[2:]]),
            ):
                with self.subTest(case=name), self.assertRaises(ValueError):
                    p.write_bytes(b"".join(change))
                    profile.summarize(d)
            for field, value in (
                ("start_ns", 0), ("stop_ns", 1), ("peak_kib", 0), ("system_us", -1),
                ("user_us", True), ("minor_faults", -1), ("major_faults", -1), ("status", 2),
                ("stdout", "0"*64), ("stderr", "0"*64),
            ):
                row = json.loads(lines[0])
                if field in profile.FIELDS:
                    row[3][profile.FIELDS.index(field)] = value
                else:
                    row[4][1 if field == "stdout" else 2] = value
                with self.subTest(field=field), self.assertRaises(ValueError):
                    p.write_bytes(profile.canonical(row)+b"".join(lines[1:]))
                    profile.summarize(d)
            p.write_bytes(b"".join(lines))
            for name, field in (("manifest", "work"), ("3301", "manifest_sha256"),
                                ("summary", "sessions")):
                p = d/(name+".json")
                before = p.read_bytes()
                bad = json.loads(before)
                bad[field] = {}
                p.write_bytes(profile.canonical(bad))
                with self.subTest(file=name), self.assertRaises(ValueError):
                    profile.audit(d)
                p.write_bytes(before)

    def test_child_side_effects(self):
        for action in ("open('leak','w').close()", "open('input.py','w').close()",
                       "import os; os.utime('input.py', ns=(0, 0))"):
            with self.subTest(action=action), tempfile.TemporaryDirectory() as folder:
                d = Path(folder)
                path = d/"input.py"
                path.write_bytes(b"pass")
                with self.assertRaises(ValueError):
                    profile.checked_run([sys.executable, "-IS", "-c", action], d,
                                        b"pass", profile.metadata(path), False)

    def test_reject_failed_child(self):
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder)
            path = d/"input.py"
            path.write_bytes(b"pass")
            with self.assertRaises(ValueError):
                profile.checked_run([source/"cli-launch", "stats", d/"missing", "input.py"],
                                    d, b"pass", profile.metadata(path), True)


if __name__ == "__main__":
    source = Path(sys.argv.pop(1)).resolve(strict=True)
    unittest.main()
