"""Review follow-up for signatures and assignment prefixes. Build release first."""
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arms
import engine
from probe import ROOT, digest, oracle, require
from signature_matrix import check


def params():
    forms = ("def h(", "async def add(", "lambda ", "out = lambda ")
    arguments = ("x=1, y, /,", "π, **a, *b", "x:U=,", "*, u=,", "v, /, z, /", "/ , *π",
                 "z=0, /, t: X", "x=2, *, x")
    for intro, args, tail in product(forms, arguments, ("): pass", ": x", "\n", " ) # type: x\n")):
        yield intro + args + tail


def targets():
    expressions = ("a, [1,b]", "a and b", "t(*a)", "*π, *a", "x+y", "True", "(x:=z)", "{a,b}")
    for expr, tail in product(expressions, (" = 0", " : T = 3", " += x", " = (", " := r")):
        yield expr + tail


def cases():
    for texts, count, pin in (
            (params(), 128, "be70a8e3bc5fb0e272efd688e277064f8fd10a95ee9f5474a7714204e3196bc1"),
            (targets(), 40, "159177862e7178efc38e712a7811948468a5bb8518441ba61efdf0850596c7a5")):
        rows = [("exec", text) for text in texts]
        require(len(rows) == count and digest(json.dumps(rows).encode()) == pin, "retained input drift")
        yield from rows
    for lhs in ("(True)", "(a and b)", "not x", "a,1", "1,x", "a,1,", "a,[1],b", "(1,x)", "a,True", "*f()"):
        yield "exec", lhs + " = ("


def run(stage, exe):
    checks, launches = [], 0
    for i, (mode, text) in enumerate(cases()):
        raw = text.encode()
        pair = check(exe, stage/"case.py", mode, raw, 0)
        checks.append(pair)
        if not pair[0][1][5]:
            row = dict(group="boundary", mode=mode, key=f"cutoff-{i}", compiled=False)
            engine.cli(row, stage, raw)
            require(row["file"] == row["command"] == "match", row)
            launches += 2
    require(len(checks) == 178, "case drift")
    tests = [engine.vm_test(checks[i:i+6], i) for i in range(0, len(checks), 6)]
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        engine.run_vm(Path(folder), "namespace coral\n" + "\n".join(tests), len(tests))
    print(json.dumps(dict(params=128, targets=40, competitors=10, launches=launches, vmRequests=2*len(checks))))


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        run(Path(folder), arms.build_adapter(Path(folder)))
