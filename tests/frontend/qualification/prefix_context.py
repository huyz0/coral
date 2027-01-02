"""Compile-only measurements for unary paths with enclosing expressions and suites."""
from collections import Counter
from pathlib import Path
import json
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prefix_depth import ROOT, REFERENCE, build_adapter, oracle, require, wire


def samples():
    for head, tail in (("(", "x)"), ("x + ", "1"), ("", "1"), ("x=(", "a)"), ("if 1:\n ", "x")):
        for n in (5950, 5964, 5969, 5970, 5975, 6001):
            yield "near", "exec", head + "-"*n + tail
    for head, tail in (("y = (", "x)"), ("[", "x]"), ("a+(", "x)"),
                       ("if x:\n    (", "x)"), ("f((", "x))")):
        for n in (5900, 5960, 5968, 5972, 6000, 10000):
            yield "outer", "exec", head + "-"*n + tail
    # Short controls and adjacent lengths in different combinations of
    # the same grammar paths. Calls and subscript operations never run.
    for mode, head, op, tail, first in (
            ("eval", "fn([", "+", "a])", 5923),
            ("exec", "x = call((", "~", "a))", 5934),
            ("single", "left | [", "-", "x]", 5943),
            ("exec", "while a:\n if b:\n  ", "not ", "x", 5958),
            ("exec", "while q: ", "-", "2", 5966),
            ("exec", "x = y = [", "~", "z]", 5957),
            ("exec", "([", "-", "t])", 5959),
            ("eval", "x + (", "+", "1)", 5947),
            ("exec", "(call(", "~", "x))", 5964),
            ("exec", "a = 7 << ", "-", "x", 5968)):
        for n in (3, first-1, first):
            yield "composed", mode, head + op*n + tail


def check(exe, path, stack):
    counts = Counter()
    for i, (group, mode, text) in enumerate(samples()):
        path.write_text(text)
        for mask, lane in (("1024", "syntax"), ("0", "diagnostic")):
            expected = wire([sys.executable, "-ISB", "-c", REFERENCE, path, mode, mask], stack)
            key = (group, i, stack, mask)
            if group == "composed":
                require(bool(expected) == (i % 3 == 2), ("oracle boundary", key))
            sample = wire([exe, path, "frontend", mode, "12", mask], stack)
            require(sample == expected if expected else sample.get("valid") is True, key)
            require(wire([exe, path, lane, "prefix", mode], stack) == expected, key)
            counts[group + ("-memory" if expected else "-accepted")] += 1
    require(counts == {"near-memory": 46, "near-accepted": 14, "outer-memory": 50,
                       "outer-accepted": 10, "composed-memory": 20, "composed-accepted": 40}, counts)
    return counts


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        exe = build_adapter(stage)
        print(json.dumps({s: check(exe, stage/"mixed.py", s) for s in (4, 8)}))
