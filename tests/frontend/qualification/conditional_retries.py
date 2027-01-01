"""Replay the frozen 746 conditional, eval and handler syntax probes."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
from probe import NAME, ROOT, compare_issue, digest, invoke, observe, oracle, reference, require
from test_parser import build_adapter


def cases():
    contexts = ("{}", "({})", "z[{}]", "[{}]", "f({})", "{{x:{}}}", "lambda: {}", "assert {}",
                "return {}", "if {}: pass", "x = {}", "for x in {}: pass", "yield {}",
                "a = lambda x={}: y", "[x for x in y if {}]")
    tails = ("", " and", " .", ";", " if z", " ,", " := z", " *", " + 3", " b", " = 3", " else")
    for context, term, tail in product(contexts, ("x if y", "x if (y)", "x if x+y"), tails):
        yield "exec", context.format(term+tail)+"\n"
    roots = ("a", "a + b", "a,", "lambda x", "a if p", "(x)", "x := a", "await x",
             "True", "x.y", "[x]", "f(y=1)", "x[1]", "~x")
    ends = (" = (", " = [1}", " := (", " := )", " = x\\  \n", " = )", " := x\\  \n", " = z + (", " = ]")
    for root, end in product(roots, ends):
        yield "eval", root+end
    suites = ("try: pass\n", "try:\n pass\n", "try: g()\n#hi\n", "if True:\n try: x\n ",
              "try:\n if p: pass\n")
    follows = (" * (", " except (", "except* (", "except (", "finally: (", "case 1: (", "x if z (",
               "+ (", "@ (", "else: (", "x = )", "match s: (", "def f(", 'f"{x"', "(\n#trivia\n", "α = [")
    for suite, follow in product(suites, follows):
        yield "exec", suite+follow


def check(stage, exe):
    rows = list(cases())
    require(len(rows) == 746 and digest(json.dumps(rows).encode()) ==
            "69390a19bd83fd7cb7a5e354388bd15ec42d122aea8ece621a6d88f0da5a6ba0", "inventory drift")
    checks, counts = [], Counter()
    path = stage / "input.py"
    for i, (mode, text) in enumerate(rows):
        raw = text.encode()
        path.write_bytes(raw)
        for lane, mask in (("syntax", 1024), ("diagnostic", 0)):
            _, expected, _ = reference(raw, mode, mask)
            status, wire = invoke(exe, path, lane, NAME, mode)
            actual = json.loads(wire, object_pairs_hook=oracle.unique) if status == "ok" else None
            require(compare_issue(expected, status, actual) == "match", (i, text, expected, actual))
            counts[lane] += 1
        # Sample changed paths plus close competitors and legal comprehension filters.
        if i in {0, 1, 2, 7, 13, 37, 47, 79, 95, 120, 182, 209, 327, 401, 504, 505, 520,
                 558, 562, 567, 569, 576, 582, 666, 667, 668, 669, 679, 683, 698, 714, 727, 731}:
            row, requests, wires = observe(exe, path, "conditional", str(i), mode, raw)
            for lane in ("ast", "code"):
                require(row[lane] == ("match" if row["parsed"] else "rejected"), row)
            checks.append((requests, wires))
    return checks, counts


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        checks, counts = check(stage, build_adapter(stage))
    vm = engine.vm(checks, 4)
    require(vm == 66, vm)
    print(json.dumps(dict(vm=vm, **counts)))


if __name__ == "__main__":
    main()
