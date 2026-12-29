"""Generate trusted file workloads and check both CLIs. No timers."""
import argparse
from dataclasses import dataclass, replace
from hashlib import sha256
import io
import json
from pathlib import Path
import random
import subprocess
import sys
import tokenize

SEED = 804
ENV = {"LC_ALL": "C.UTF-8", "TZ": "UTC"}
REJECT = (1, b"", b"blood failure: coral.EvalError\n")


@dataclass(frozen=True)
class Case:
    name: str
    source: bytes
    output: bytes
    kind: str = "supported"

    def expected(self, path):
        if self.kind == "malformed":
            line = self.source.count(b"\n")
            error = (f'  File "{path}", line {line}\n'
                     '    print(1+)\n            ^\nSyntaxError: invalid syntax\n')
            return 1, b"", error.encode()
        return 0, self.output, b""


def malformed(name, prefix, newline=b"\n"):
    return Case(name + "-bad", prefix + b"print(1+)" + newline, b"", "malformed")


def boundaries(position):
    # Count raw records (including COMMENT and NL), excluding ENCODING.
    crlf = b"\r\n"
    prefix = b"print(0)\r\n" * 49 + b"# x\r\n" * 2
    output = b"0\n" * 49
    for label, offset, marker in (("close", 4, ")"), ("bad", 5, ")"),
                                  ("debug", 3, 'f"')):
        head = prefix + crlf * (position - 249 - offset)
        name = f"boundary-{position}"
        if label == "bad":
            case = malformed(name, head, crlf)
        elif label == "debug":
            case = Case(name + "-debug", head + b'print(f"{1=}")\r\n',
                        output + b"1=1\n", "unsupported")
        else:
            case = Case(name + "-close", head + b"print(7)\r\n", output + b"7\n")
        tokens = list(tokenize.tokenize(io.BytesIO(case.source).readline))
        token = tokens[position]  # ENCODING occupies index zero
        if token.string != marker or token.start[0] != head.count(b"\n") + 1:
            raise ValueError(case.name)
        yield case


def cases():
    for n in (1, 256, 2048, 20000):
        dense = b"print((2+3)*4)\n" * n
        yield Case(f"dense-{n}", dense, b"20\n" * n)
        yield malformed(f"dense-{n}", dense)
        sparse = (b"#" + b" " * 13 + b"\n") * n + b"print(7)\n"
        yield Case(f"sparse-{n}", sparse, b"7\n")
        trivia = b"print(1+\r\n" + b"# comment\r\n\r\n" * n + b"2)\r\n"
        yield Case(f"trivia-{n}", trivia, b"3\n")
        rng = random.Random(SEED)
        digits = [rng.randrange(10) for _ in range(n)]
        mixed = "".join(f"print({d}) # é漢🐚e\u0301\r\n" for d in digits)
        output = "".join(f"{d}\n" for d in digits).encode()
        yield Case(f"unicode-{n}", mixed.encode(), output)
        yield malformed(f"unicode-{n}", mixed.encode(), b"\r\n")
    for position in (255, 256, 257):
        yield from boundaries(position)
    for n in (256, 10000):
        yield Case(f"fields-{n}", b'print(f"' + b"{1}" * n + b'")\n',
                   b"1" * n + b"\n", "unsupported")


def digest(data):
    return sha256(data).hexdigest()


def record(result):
    status, out, err = result
    return dict(status=status, stdout=out.decode("latin1"), stderr=err.decode("latin1"),
                stdout_sha256=digest(out), stderr_sha256=digest(err))


def classify(case, expected, python, coral, path=None):
    if python != expected:
        return "failed"
    if case.kind == "supported":
        if expected != (0, case.output, b"") or coral != expected:
            return "failed"
        return "comparable"
    if case.kind == "malformed":
        if path is None or coral != expected or expected != case.expected(path):
            return "failed"
        return "comparable"
    if case.kind != "unsupported" or coral != REJECT:
        return "failed"
    return "unsupported"


def run(command, path, source):
    if path.read_bytes() != source:
        raise ValueError("source changed")
    sink = path.parent / "out"
    with sink.open("wb") as stream:
        result = subprocess.run([*command, path], cwd=path.parent, env=ENV,
                                stdin=subprocess.DEVNULL, stdout=stream,
                                stderr=subprocess.PIPE, timeout=15)
    return result.returncode, sink.read_bytes(), result.stderr


def save(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new output directory")
    parser.add_argument("--coral", type=Path, default=Path("build/coral"))
    parser.add_argument("--mutate", action="store_true", help="corrupt dense-1 stdout")
    args = parser.parse_args()
    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 16):
        parser.error("requires CPython 3.12.16")
    root = args.directory.resolve()
    binary = args.coral.resolve(strict=True)
    root.mkdir(parents=True, exist_ok=False)
    suite = list(cases())
    if args.mutate:
        suite[0] = replace(suite[0], output=b"21\n")
    manifest = {}
    for case in suite:
        path = root / (case.name + ".py")
        with path.open("xb") as f:
            f.write(case.source)
        manifest[case.name] = dict(kind=case.kind, bytes=len(case.source),
                                   source_sha256=digest(case.source),
                                   expected=record(case.expected("{file}")))
    save(root / "manifest.json", dict(seed=SEED, cases=manifest))
    counts = dict(comparable=0, different=0, unsupported=0, failed=0, skipped=0)
    rows = {}
    for case in suite:
        path = root / (case.name + ".py")
        row = rows[case.name] = {}
        expected = case.expected(path)
        row["expected"] = record(expected)
        try:
            python = run([sys.executable, "-I"], path, case.source)
            row["python"] = record(python)
            coral = run([binary], path, case.source)
            row["coral"] = record(coral)
            outcome = classify(case, expected, python, coral, path)
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            row["error"] = str(error)
            outcome = "failed"
        row["outcome"] = outcome
        counts[outcome] += 1
    eligible = sorted(name for name, row in rows.items() if row["outcome"] == "comparable")
    save(root / "report.json", dict(attempted=len(rows), counts=counts, cases=rows,
         eligible=[] if counts["failed"] else eligible, env=ENV, python=sys.version,
         python_sha256=digest(Path(sys.executable).read_bytes()),
         coral_sha256=digest(binary.read_bytes()),
         manifest_sha256=digest((root / "manifest.json").read_bytes())))
    print("attempted", len(rows), counts)
    return int(bool(counts["failed"]))


if __name__ == "__main__":
    sys.exit(main())
