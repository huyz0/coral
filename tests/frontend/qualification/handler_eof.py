"""Compare a missing handler at EOF with competing single-input margins."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
import upstream
from probe import ROOT, observe, oracle, reference, require
from test_parser import build_adapter


def cases():
    # Keep the upstream test_syntax.py doctest as an exact text fixture.
    yield "try:\n   x = 34\n"
    for suite, end in product(("try: pass", "try:\n   x = π", "try:\n   if ok:\n      pass",
                               "try:\n\tpass", "if ok:\n   try:\n      pass"),
                              ("", "\n", "\r\n", "\n\n", "\n # comment\n")):
        yield suite+end
    for block, end in product(("try:\n   pass\n", "try:\n\tpass\n"),
                              (" ", "  ", "   ", "    ", "\t", "\t ", " \t", "  q", "\tq",
                               "  π\n", " #comment", "#comment", "   \n", "next_step")):
        yield block+end
    for text in ("try:\n   pass\nexcept: pass\n", "try:\n   pass\nfinally: pass\n",
                 "if ok:\n   pass\n", "try:\n   pass\n   pass\n",
                 "try:\n   pass\n #hi\n ", "try:\n   pass\n    q"):
        yield text


def check(stage, exe):
    rows = list(cases())
    require(len(rows) == len(set(rows)) == 60, "handler controls")
    counts, batch = Counter(), []
    for mode, (i, text) in product(("single", "exec"), enumerate(rows)):
        raw = text.encode()
        row, entries, wires = observe(exe, stage/"input.py", "boundary", str(i), mode, raw)
        require(row["syntax"] == row["diagnostic"] == "match", (mode, i, row))
        require(row["parsed"] == row["compiled"], row)
        require(row["ast"] == row["code"] == ("match" if row["parsed"] else "rejected"), row)
        error = reference(raw, mode, 0)[1]
        counts[mode, error["msg"] if error else "accepted"] += 1
        batch.append((entries, wires))
    return {mode: {k: n for (m, k), n in counts.items() if m == mode}
            for mode in ("single", "exec")}, batch


def nested_margins(stage, exe):
    blocks = ("try:\n    pass", "if ready:\n    pass", "try:\n    if ok:\n        pass",
              "if ready:\n    try:\n        pass", "try:\n\tpass",
              "try:\n    pass\nexcept:\n    pass")
    tails = ("  ", "   ", "    ", "     ", "        ", "\t", "    \t", "\t ", " \t",
             "  j", " \tq", "\tq", "      x", "\n   ", "    # hi\n   ")
    batch = []
    for i, (block, tail) in enumerate(product(blocks, tails)):
        raw = (block+"\n"+tail).encode()
        row, entries, wires = observe(exe, stage/"input.py", "boundary", str(i), "single", raw)
        require(upstream.exact(row), (i, row))
        batch.append((entries, wires))
    require(len(batch) == 90, "nested margin controls")
    return batch


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        exe = build_adapter(stage)
        counts, batch = check(stage, exe)
        margins = nested_margins(stage, exe)
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        exe = upstream.adapter(stage)
        for text in cases():
            row = upstream.compare(exe, stage/"input.py", text, "single")
            require(upstream.exact(row), row)
    vm = engine.vm(batch, 2)
    require(vm == 240, vm)
    nested = engine.vm(margins, 2)
    require(nested == 180, nested)
    print(json.dumps(dict(vm=vm, text=60, nested=nested, **counts)))


if __name__ == "__main__":
    main()
