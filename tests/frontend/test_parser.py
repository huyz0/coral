"""Run python3 -I tests/frontend/test_parser.py after scripts/build.sh."""
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from test_ast import compare, expand, oracle
from oracle import cases

# The AST can represent numbers outside the evaluator's range.
POSITIVE = {
    "empty": b"",
    "windows": b"print((2+3)*4)\n" * 260,
    "joined": "ｐrint(\r\n  (1 # é\r\n   + 2) * -3) # eol".encode(),
    "explicit": b"print(1 + " + bytes([92]) + b"\n2)",
    "trivia": b"# trivia\n" * 300 + b"print(1) # fin",
    "comment": b"print(1) # ok",
    "lines": "# 🌊\r\nprint(4-3-2) # ok\r\n\nprint(-+-(-2)*3)".encode(),
    "group": b"print ( ((3+2) * (5-1)) - (2) + - (4) ) # end",
    "identity": "ｐrint(2)".encode(),
    "comment-only": b"  # no code",
    "unary-boundary": b"print(" + b"-" * 128 + b"1)",
    "paren-boundary": b"print(" + b"(" * 128 + b"2" + b")" * 129,
}
FILE_ONLY = {
    "signature": b"\xef\xbb\xbfprint(4) # signature\n",
    "latin": b"# coding: latin-1\nprint(5) # \xe9",
}
LIMIT = {"integer": b"print(1000000001)", "intermediate": b"print(1000000000+1-1)"}
DEFERRED = {
    "assignment": b"x = 1", "power": b"print(10**2)", "float": b"print(1.0)",
    "depth": b"print(" + b"-" * 129 + b"1)",
}
INVALID = {
    "window-suffix": b"print((2+3)*4)\n" * 260 + b"print(1+)\n",
    "window-indent": b"print(1)\n" * 100 + b" print(1)\n",
    "later": b"print(1)\nif", "digit": b"print(01)", "operand": b"print(1+)",
    "closer": b"print(1))", "trailing": b"print(1) extra", "indent": b" print(1)",
}
FAILURE = (1, b"", b"blood failure: coral.EvalError\n")


def run(*cmd):
    p = subprocess.run(cmd, capture_output=True, timeout=10)
    return p.returncode, p.stdout, p.stderr


def build_adapter(stage):
    for name in ("package.blood", "workspace.blood"):
        shutil.copy(ROOT / name, stage)
    shutil.copytree(ROOT / "src", stage / "src", ignore=shutil.ignore_patterns("*_tests.blood"))
    shutil.copy(HERE / "parser_adapter.blood", stage / "src")
    adapter = stage / "adapter"
    env = runpy.run_path(str(ROOT / "scripts/coral"))["environment"]()
    subprocess.run([ROOT / ".toolchain/blood", "build", "coral.parser_test.main",
                    "--release", "-o", adapter], cwd=stage, env=env, check=True,
                   stdout=sys.stderr, timeout=120)
    return adapter


def check(stage):
    adapter = build_adapter(stage)
    cli = ROOT / "build/coral"
    path = stage / "case.py"
    counts = {lane: dict(matched=0, different=0, unsupported=0, skipped=0)
              for lane in ("ast", "command", "file")}
    controls = []
    m0 = {f"m0-{i}": s.encode() for i, s in enumerate(cases())}
    for key, raw in (m0 | POSITIVE | FILE_ONLY | LIMIT | DEFERRED | INVALID).items():
        path.write_bytes(raw)
        ref = oracle.case(key, raw)
        if (ref["compile"]["status"] == "rejected") != (key in INVALID):
            raise ValueError(f"wrong compile classification {key}")
        status, out, err = run(adapter, path)
        if key in INVALID or key in DEFERRED:
            if (status, out, err) != FAILURE:
                raise ValueError((key, status, out, err))
            counts["ast"]["skipped" if key in INVALID else "unsupported"] += 1
        else:
            if status or err:
                raise ValueError((key, status, err))
            actual = expand(json.loads(out, object_pairs_hook=oracle.unique))
            expected = ref["ast"]["tree"]
            compare(key, expected, actual)
            counts["ast"]["matched"] += 1
            if key == "identity":
                func = actual["fields"]["body"][0]["fields"]["value"]["fields"]["func"]
                func["attributes"]["end_col_offset"] = len("print")
                try:
                    compare(key, expected, actual)
                except ValueError as exc:
                    if not str(exc).split(":")[0].endswith("func.attributes.end_col_offset"):
                        raise
                    controls.append(str(exc))
                else:
                    raise ValueError("missed normalized-name span mutation")
        for lane in ("command", "file"):
            if lane == "command" and key in FILE_ONLY:
                continue
            args = ["-c", raw.decode()] if lane == "command" else [path]
            observed = run(cli, *args)
            if key in INVALID:
                reference = run(sys.executable, "-I", *args)
                if key in ("digit", "closer", "indent", "window-indent"):
                    if reference[:2] != (1, b"") or observed != reference:
                        raise ValueError((key, lane, reference, observed))
                    counts[lane]["matched"] += 1
                    continue
                if reference[:2] != (1, b"") or observed != FAILURE or reference == observed:
                    raise ValueError((key, lane, reference, observed))
                counts[lane]["different"] += 1  # generic diagnostic
            elif key in LIMIT or key in DEFERRED:
                if observed != FAILURE:
                    raise ValueError((key, lane, observed))
                counts[lane]["unsupported"] += 1
            else:
                reference = run(sys.executable, "-I", *args)
                if reference[0] or reference[2] or observed != reference:
                    raise ValueError((key, lane, reference, observed))
                counts[lane]["matched"] += 1
    return dict(counts, negative_controls=controls)


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        print(json.dumps(check(Path(folder))))
