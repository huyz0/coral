"""Non-field adjacent display tails and retained multiline assignment ranges."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
from probe import ROOT, digest, observe, oracle, require
from test_parser import build_adapter


def cases():
    # The first 392 private-adj inputs are formatted strings, tested separately.
    adjacent = product(("[x,", "{x,", "(x,", "f(x,"), ("u v", "a=3 b=4", "*x if p", "k:", "v for z in"),
                       ("]", "}", ")", ""))
    lines = product(("[a = ", "(a = ", "values[x[k] = ", "z = [α="), ("1", "(1,\n 2)", "fn(\n v)", "z +\n q"),
                    (" w", "\n w", " \r\n # c\n w", "\n,", "\n + y"))
    for label, offset, triples, expected in (
            ("adjacent", 392, adjacent, "2dd78d54812183729254c136c519e61b954d3089b49d423d74470006c5d58d13"),
            ("line", 0, lines, "dc0171eafc9a5ea4636c043d04dcf98647963099222a8fe01a2e3c9e14957153")):
        rows = [("exec", "".join(parts)) for parts in triples]
        require(len(rows) == 80 and digest(json.dumps(rows).encode()) == expected, label)
        for index, (_, text) in enumerate(rows, offset):
            yield label, index, text, False
    for i, text in enumerate(("a[x, y:]", "a[x, y:z]", "{x:y, k:v}", "{x, *xs}", "(x, *xs)",
                              "[x, *xs]", "f(x, *xs if p else ys)", "(v for v in xs)")):
        yield "competitor", i, text, True


def check(stage, exe):
    batch, counts = [], Counter()
    for label, i, text, valid in cases():
        row, entries, wires = observe(exe, stage/"input.py", label, str(i), "exec", text.encode())
        require(row["parsed"] is valid and row["compiled"] is valid, row)
        for lane in ("ast", "code"):
            require(row[lane] == ("match" if valid else "rejected"), row)
        for lane in ("syntax", "diagnostic"):
            require(row[lane] == "match", row)
            counts[label] += 1
        if label == "competitor" or (label == "adjacent" and i in (403, 407, 423, 427, 443, 447, 451, 467)):
            batch.append((entries, wires))
    return counts, batch


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        counts, batch = check(stage, build_adapter(stage))
    vm = engine.vm(batch, 4)
    require(vm == 32, vm)
    print(json.dumps(dict(vm=vm, **counts)))


if __name__ == "__main__":
    main()
