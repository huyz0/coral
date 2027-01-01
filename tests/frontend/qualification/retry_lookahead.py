"""Reproduce the five independent lookahead grids on both compile masks."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe import ROOT, NAME, compare_issue, digest, invoke, oracle, reference, require
from test_parser import build_adapter


def cases():
    conditional = product(
        ("result = ", "if ok: ", "case(κ=0, ", "while ok: ", "return "),
        ("ε if n", "i if j if k", "answer if yes else", "one if t and flag", "π if (α or n)", "m if n := 5"),
        (" ;", "\n{", " +", " else 0)", ": pass"))
    expressions = product(("key[ν]", "(n)", "τ + 7", "let or k", "(n,λ)", "node.x"),
                          (" := (", " := fn(p=", " = [", " =\n# π", " if (", " and (m if n)"))
    retry = product(
        ("", "try: y\n", "while x: ", "raise "),
        ("v = [a = 3", "q(β=1, 2)", "r(k=1, b z)", "{x: z +}", "p(x=3,value if ok", "fn(a=,b=3)", "arr[k[q]=w", "u[x y]"),
        (" a", "\r\n  ζ", "\n(", "\n]"))
    suite = product(("try: ...\n", "if yes:\n try: q\n ", "try:\n if flag:\n  ...\n"),
                    ("@a.b(1", "else: q(", "except (Foo,", "finally: ([", "except* T: f(a=2,y)", "def inc(n, x="))
    nested = ((left*n, text, right*n) for n, (left, right), text in product(
        (2, 61, 126, 142, 162, 190), (("(", ")"), ("[", "]"), ("k(", ")"), ("{r:", "}")),
        ("{x: v := 4}", "{q: z or}", "{k:v, k2: +}", "{a:q, b:**}", "x if ok", "a +")))
    for label, series, size, expected in (
            ("conditional", conditional, 150, "451a12bdef77b0452abd77b481559ca8b7521c27d33942edfdf2b6304621e2fe"),
            ("eval", expressions, 36, "54ee2e284fbd35c8e42a343a0c24769dc80333b4eef948525077c2abbeee2f88"),
            ("retry", retry, 128, "12838eed9d24a86a9d060a8bf0f7d178caf982e5b80e9047eb5f9dd924f4649c"),
            ("suite", suite, 18, "e43314a86b3b4e74c519d906ffac30b684cc1a0879adcef4269102cd0971e535"),
            ("nested", nested, 144, "826aad556b758a3f4755e053591f7ad868bf131a59af383d5ed65f4d6eeb359e")):
        mode = "eval" if label == "eval" else "exec"
        rows = [(mode, "".join(parts)) for parts in series]
        require(len(rows) == size and digest(json.dumps(rows).encode()) == expected, label)
        for index, (_, text) in enumerate(rows):
            yield label, index, mode, text.encode()


def check(stage, exe):
    counts = Counter()
    path = stage/"lookahead.py"
    for label, index, mode, raw in cases():
        path.write_bytes(raw)
        for lane, mask in (("syntax", 1024), ("diagnostic", 0)):
            _, want, _ = reference(raw, mode, mask)
            status, wire = invoke(exe, path, lane, NAME, mode)
            got = json.loads(wire) if status == "ok" else None
            delta = compare_issue(want, status, got)
            require(delta == "match", (label, index, lane, delta, want, got))
            counts[label] += 1
    return counts


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        print(json.dumps(check(stage, build_adapter(stage))))
