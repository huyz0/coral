"""Audit canonical SCALE artifacts against the frozen workload and local binaries."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

CLEAN = "f1bc12a075eeccd13f77b9268c7888fc313bcd4218fe0af8d6373687b8cbd379"
MUTATED = "6f9f529e4821bea22e9e2138ff0591c310e7b26d3e3af80b60cd7681e782bcc9"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, indent=2) + "\n").encode("ascii")


def result(status, out=b"", err=b""):
    return dict(status=status, stdout=out.decode("latin1"), stderr=err.decode("latin1"),
                stdout_sha256=sha(out), stderr_sha256=sha(err))


def validate(folder, mutated, binary, raw, report):
    # Never take the digest from the report as authority for workload identity.
    require(sha(raw) == (MUTATED if mutated else CLEAN), "unexpected manifest")
    data = json.loads(raw)
    manifest = data["cases"]
    if mutated:
        require(manifest["dense-1"]["expected"] == result(0, b"21\n"), "mutation")
        manifest["dense-1"]["expected"] = result(0, b"20\n")
        require(sha(canonical(data)) == CLEAN, "mutation changed other expectations")

    counts = dict(comparable=0, different=0, unsupported=0, failed=0, skipped=0)
    comparable = []
    rows = {}
    for name, spec in manifest.items():
        path = folder.resolve() / (name + ".py")
        source = path.read_bytes()
        require(len(source) == spec["bytes"] and sha(source) == spec["source_sha256"], name)
        template = spec["expected"]
        out = template["stdout"].encode("latin1")
        err = template["stderr"].encode("latin1").replace(b"{file}", str(path).encode())
        python = result(template["status"], out, err)
        expected = python
        if spec["kind"] == "supported":
            require(python == result(0, out), name)
            coral = python
            if mutated and name == "dense-1":
                expected = result(0, b"21\n")
                outcome = "failed"
            else:
                comparable.append(name)
                outcome = "comparable"
        elif spec["kind"] == "malformed":
            coral = python
            comparable.append(name)
            outcome = "comparable"
        else:
            require(spec["kind"] == "unsupported", name)
            coral = result(1, err=b"blood failure: coral.EvalError\n")
            outcome = "unsupported"
        counts[outcome] += 1
        rows[name] = dict(expected=expected, python=python, coral=coral, outcome=outcome)

    eligible = [] if counts["failed"] else sorted(comparable)
    reference = dict(attempted=len(rows), counts=counts, cases=rows, eligible=eligible,
                     env={"LC_ALL": "C.UTF-8", "TZ": "UTC"}, python=sys.version,
                     python_sha256=sha(Path(sys.executable).read_bytes()),
                     coral_sha256=sha(binary.read_bytes()), manifest_sha256=sha(raw))
    # Exact serialization also rejects duplicate keys and bool/int substitutions.
    require(report == canonical(reference), "report differs from expected canonical bytes")
    return counts, eligible


def audit(folder, mutated, binary=Path("build/coral")):
    counts, eligible = validate(folder, mutated, binary, (folder / "manifest.json").read_bytes(),
                                (folder / "report.json").read_bytes())
    print(folder, "verified", counts, "eligible", len(eligible))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clean", type=Path)
    parser.add_argument("mutated", type=Path)
    parser.add_argument("--coral", type=Path, default=Path("build/coral"))
    args = parser.parse_args()
    audit(args.clean, False, args.coral)
    audit(args.mutated, True, args.coral)
