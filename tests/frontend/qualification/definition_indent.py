"""Compare decorator and definition errors before an unexpected indent."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
from probe import ROOT, observe, oracle, require
from test_parser import build_adapter


def cases():
    yield ("class NextafterTests(unittest.TestCase):\n    @hypothesis.given(\n"
           "        y=floats),\n        b=integers(min_value=0))\n")
    yield "class():()\n )"
    for prefix, sep, tail in product(
            ("class K:\n  @d(\n   key=y),", "class K:\n  @d(\n   key=y)", "@d,", "@d",
             "class():()", "def ():", "x = m @ d,", "class K:\n  x=f(),"),
            ("\n", "\r\n"), ("a=f(5))", "value]", "pass")):
        yield prefix + sep + "    " + tail


def check(stage, exe):
    rows = list(cases())
    require(len(rows) == len(set(rows)) == 50, "definition controls")
    counts, batch = Counter(), []
    for i, text in enumerate(rows):
        raw = text.encode()
        row, entries, wires = observe(exe, stage/"input.py", "boundary", str(i), "exec", raw)
        require(not row["parsed"] and not row["compiled"], row)
        require(row["ast"] == row["code"] == "rejected", row)
        require(row["syntax"] == row["diagnostic"] == "match", row)
        engine.cli(row, stage, raw)
        require(row["file"] == row["command"] == "match", row)
        counts["inputs"] += 1
        batch.append((entries, wires))
    return counts, batch


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        counts, batch = check(stage, build_adapter(stage))
    vm = engine.vm(batch, 2)
    require(vm == 100, vm)
    print(json.dumps(dict(vm=vm, **counts)))


if __name__ == "__main__":
    main()
