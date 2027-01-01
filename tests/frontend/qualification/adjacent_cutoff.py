"""Check which physical line confirms the right operand before scanner EOF."""
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arms
from probe import ROOT, oracle, require
from signature_matrix import check


def cases():
    for left, separator, tail in product(("f(a", "x[3", "f(k=1, π", "{a:δ"),
                                         (" ", "\n", "\r\n # comment\n "),
                                         ("b,", "b\nc", "next.attr = 0", "value[i] = 1")):
        yield left+separator+tail
    for left, tail in product(("f(a", "x[3", "f(k=1, π", "{a:δ"), ("[", "(")):
        yield left+" b\n   c\n"+tail
    yield "f(k=1, a=b\n c=d)\nx = ("
    for left, tail in product(("f(k=1, π", "{a:δ"), ("!", "\n  u\n", "")):
        yield left+' f"{x}"'+tail


def run(stage, exe):
    rows = list(cases())
    require(len(rows) == len(set(rows)) == 63, "adjacent cutoff controls")
    for text in rows:
        check(exe, stage/"case.py", "exec", text.encode(), 0)
    print(json.dumps(dict(inputs=len(rows), requests=len(rows)*2)))


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        run(Path(folder), arms.build_adapter(Path(folder)))
