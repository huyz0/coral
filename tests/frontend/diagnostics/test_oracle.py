"""Exercise the public DIAG generator and comparator as separate processes."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CMD = [sys.executable, "-I", "-S", "-B", "-X", "utf8", HERE / "oracle.py"]
FROZEN = (HERE / "v1.json").read_bytes()


def main():
    for number in (1, 2):
        data = subprocess.check_output([*CMD, "--generate"], timeout=90)
        if data != FROZEN:
            sys.exit(f"generation {number} differs from v1.json")
        print(number, hashlib.sha256(data).hexdigest(), flush=True)
    subprocess.run(CMD, check=True, timeout=90)
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory, "changed.json")
        for key, lane, field, value in (
            ("return", "compile", "offset", 2),
            ("tabs", "ast", "category", "IndentationError"),
            ("join-space", "cli", "command", None),
        ):
            doc = json.loads(FROZEN)
            row = next(r for r in doc["cases"] if r["id"] == key)
            label = f"CPython.cases[{key}].{lane}.{field}"
            if lane == "cli":
                row[lane][field]["stderr"] += " "
                label += ".stderr"
            else:
                row[lane][field] = value
            path.write_text(json.dumps(doc), encoding="ascii")
            run = subprocess.run([*CMD, "--check", path], capture_output=True,
                                 text=True, timeout=90)
            if run.returncode != 1 or not run.stderr.startswith(label + ":"):
                sys.exit(f"missed mutation {label}: {run.stderr}")
            print("caught", run.stderr.strip())


if __name__ == "__main__":
    main()
