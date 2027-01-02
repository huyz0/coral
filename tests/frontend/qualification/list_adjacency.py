"""Prove display retries after a failed subscription, preserving valid slices."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
from probe import ROOT, observe, oracle, reference, require
from test_parser import build_adapter


def cases():
    for body, end in product(("f(x() [])", "(x[])", "(1[])", "(x [v for v in a])"),
                             ("", "\n")):
        yield body+end, "comma"
    for body in ("(x[] + 2)", "(x + y[])", "(x[][])", "f(x[]())", "[x[]]", "{x[]:2}",
                 "a[x[]]", "(x[1][])", "(x[] and 1)", "(x [] if y else 3)", "(x[] = 1)",
                 "(x[].y)", "(x, y[])", "f(x=y[])", "(x[1,][])", "(x[] +)", "(a[] b)",
                 "(x := a[])", "f(x=1, y[])", "f(x[], y)", "(x[\n])", "(x[ #a\n])",
                 "(x\n[])", "(x[]\n)", "(a[:],x[])", "(π[ ])", "[x[] for x in L]",
                 "(x for y[] in z)", "(not x[])", "f((x) [])", "(lambda: x[])",
                 "(x[] if y)", "(x [v for v in a] + y)", "f(x() [ ] )"):
        yield body, "comma"
    for body in ("x[]", "(x[ ,])", "(x[)])", "(x[]", "x = x[]", "(x if y[] else z)",
                 "(match[])", "(case[])", "(print[])", "(type[])", "(_[])", "x = 1[]",
                 "(x for x in y[])", "(x)[]", "print[]", "exec[]", "x [v for v in a]",
                 "(x [v for v in ])"):
        yield body, "other"
    for body in ("f(x(), [])", "(x, [])", "(1, [])", "(x, [v for v in a])",
                 "f(x()[0])", "(x[:])", "x[[]]", "x[1,2]", "x[::]", "x[y:=1]"):
        yield body, "accepted"


def check(stage, exe):
    rows = list(cases())
    require(len(rows) == len({text for text, _ in rows}) == 70, "list adjacency controls")
    counts, batch = Counter(), []
    for i, (text, category) in enumerate(rows):
        raw = text.encode()
        row, entries, wires = observe(exe, stage/"input.py", "boundary", str(i), "exec", raw)
        accepted = category == "accepted"
        require(row["parsed"] == row["compiled"] == accepted, row)
        require(row["ast"] == row["code"] == ("match" if accepted else "rejected"), row)
        require(row["syntax"] == row["diagnostic"] == "match", row)
        if not accepted:
            error = reference(raw, "exec", 0)[1]
            hint = error["msg"] == "invalid syntax. Perhaps you forgot a comma?"
            require(hint == (category == "comma"), row)
            engine.cli(row, stage, raw)
            require(row["file"] == row["command"] == "match", row)
        counts[category] += 1
        batch.append((entries, wires))
    require(counts == dict(comma=42, other=18, accepted=10), counts)
    return counts, batch


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        counts, batch = check(stage, build_adapter(stage))
    vm = engine.vm(batch, 2)
    require(vm == 140, vm)
    print(json.dumps(dict(vm=vm, **counts)))


if __name__ == "__main__":
    main()
