"""Compare open parameter tails with calls and incomplete defaults on the merged parser."""
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arms
from probe import ROOT, digest, oracle, require
from signature_matrix import check


def cases():
    calls = ("fn(λ=1, n if yes", "fn(key=1, value", 'fn(key=1, f"{x}")')
    rows = [("exec", head+call+tail)
            for head, call, tail in product(("w = ", "if flag: "), calls, ("\n(", ")"))]
    args = ("k=0, i", "k=0, i=x if ok", "k=0, i=π")
    rows.extend(("exec", head+arg+tail)
                for head, arg, tail in product(("def fn(", "async def α("), args, ("): pass", "\n(")))
    pin = "93996435f8a1268d9eee0ecd76b17c604807b2e759bed6fa2fc835647db4a689"
    require(len(rows) == 24 and digest(json.dumps(rows).encode()) == pin, "review matrix drift")
    yield from rows
    for prefix, tail in product(("def h(a, y", "def h(*y", "def h(**y", "def h(y: T", "def h(y=π",
                                 "fn(x=0,y", "class C(x=0,y"), ("\n(", "\n[", "\n{")):
        yield "exec", prefix+tail


def run(stage, exe):
    rows = list(cases())
    require(len(rows) == len(set(rows)) == 45, "control drift")
    for mode, text in rows:
        check(exe, stage/"case.py", mode, text.encode(), 0)
    print(json.dumps(dict(review=24, controls=21, requests=len(rows)*2)))


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        run(Path(folder), arms.build_adapter(Path(folder)))
