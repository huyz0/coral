"""Probe parameter and assignment failures before and after EOF. Build release first."""
from collections import Counter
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

PIN = "a791ef57bf0a532a4c3ee42132cc2c4bd5aa5bbc26696a21b072b9a9119ac2bc"


def retained():
    args = ("y=0,x", "*a=1", "/,x", "a,,b", "a:int=", "x,*,", "a, /, /", "a=2, # type: int\n b")
    tails = ("): pass", ": y", "): # type: int\n pass", "\n", " )")
    for intro, params, tail in product(("def f(", "async def g(", "lambda "), args, tails):
        yield intro + params + tail
    targets = ("x.y", "a=b", "u, [v]", "a+1", "*b", "q()", "q if p else t")
    ops = (": int", " +=", " =", " = # type: int", " :=")
    for lhs, op, end in product(targets, ops, (" z", " (", " 3 # type: int", "")):
        yield lhs + op + end + "\n"


def competitors():
    for prefix, tail in product(("x=", "a ", "if z: ", ""), ("", "\n# ζ\n", "\n(")):
        yield prefix + "lambda x=2,y: z" + tail
    for tail in ("\n(", "\n   p\n[", "\n"):
        yield "x = x, =" + tail
    yield from ("*x,*y = z", "[*a,*b] = t", "(a,(*x,*y))= z", "for *a,*b in xs: pass",
                "[0 for *a,*b in xs]", "x,"*256+"*r = t", "*x,*y,"+"a,"*256+"*b = t",
                "a,*x,*y=()\nglobal a\n", "a,(b,*x,*y),[*z,*t]=z",
                "x,"*255+"*r = t", "a, (*x,), [*y] = z", "(q if p else t) = z",
                "x = (a,b) =", "x = *a,b =", "x = (a),b =", "x = a, = (",
                "a, (y) := 1", "x, *z := 1", "(a,b):=z", "x = (y := 1)")


def run(stage, exe):
    rows = [("exec", text) for text in retained()]
    require(len(rows) == 260 and digest(json.dumps(rows).encode()) == PIN, "study drift")
    extra = [("exec", text) for text in competitors()]
    require(len(extra) == 35, "control drift")
    tests, totals = [], Counter()
    for i, (mode, text) in enumerate(rows + extra):
        raw = text.encode()
        pair = check(exe, stage/"case.py", mode, raw, 0)
        tests.append(pair)
        totals["retained" if i < len(rows) else "extra"] += 1
        if not pair[0][1][5]:
            if pair[0][0][4]:
                totals["compileOnly"] += 1
            row = dict(group="boundary", mode=mode, key=f"params-{i}", compiled=False)
            engine.cli(row, stage, raw)
            require(row["file"] == row["command"] == "match", row)
            totals["launches"] += 2
    require(totals["compileOnly"] == 11 and totals["launches"] == 566, totals)
    groups = [engine.vm_test(tests[i:i+6], i) for i in range(0, len(tests), 6)]
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        engine.run_vm(Path(folder), "namespace coral\n" + "\n".join(groups), len(groups))
    totals["vmRequests"] = len(tests)*2
    print(json.dumps(totals, sort_keys=True))


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        run(Path(folder), arms.build_adapter(Path(folder)))
