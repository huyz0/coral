"""Authored neighbors for grammar and compiler errors found by upstream.py."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe import ROOT, observe, oracle, require
import engine
from test_parser import build_adapter


def cases():
    for mode in ("eval", "single", "exec"):
        for text in ("b'abc' f'{n}'", "'abc' b'xyz' + s", "(b'a' 'b')",
                     r"'\u0'", r"f'\N{open'", "b'π'", "f'{a $ b}'", "a $ b",
                     "call(*:)", "obj[*(0:4)]", "call(*args)", "f'{(lambda: 7)()}'"):
            yield "literal", mode, text
    for text in ("  xyz", "  '\\x0'", "xyz", "'\\x0'", "f'{a, lambda y:y}'",
                 "f'{x:{{<5}'", "f'{x;'", "f'{-;'", "f'{~ lambda:z}'"):
        yield "expression", "eval", text
    for text in ("(n for n in it) = 3", "((n for n in it)) = 3",
                 "def f(x, y/3): pass", "except_type = 1", "raise Error, x",
                 "try: pass\nexcept E as x.y: pass", "async = z", "class C&D: pass",
                 "x: T = n = 2", "del x += 2", "fn{}", "del (,)", "def f(): 2, yield 3",
                 "def f(): yield from (), 3", "call(a=2, item); z $ 4"):
        yield "statement", "exec", text
    for text in ("type Alias = [(t := u) for u in seq]",
                 "def f[T: {(t := u) for u in seq}](): pass",
                 "class C[T]([(t := u) for u in seq]): pass",
                 "type Alias = [u for u in seq]"):
        yield "annotation", "exec", text
    for count in (21, 22):
        for header in ("while x:", "for x in it:", "with ctx:", "try:"):
            code = "".join(" "*i + header + "\n" for i in range(count)) + " "*count + "pass\n"
            if header == "try:":
                code += "".join(" "*i + "finally: pass\n" for i in reversed(range(count)))
            yield "blocks", "exec", code
        prefix = "".join(" "*i + "while x:\n" for i in range(count-2))
        yield "blocks", "exec", prefix + " "*(count-2) + "try: pass\n" + " "*(count-2) + "except: pass\n"


def main():
    oracle.reference()
    checks, counts = [], Counter()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        exe = build_adapter(stage)
        for i, (group, mode, source) in enumerate(cases()):
            row, calls, reports = observe(exe, stage/"case.py", group, str(i), mode, source.encode())
            outcome = "match" if row["parsed"] else "rejected"
            require(row["ast"] == row["code"] == outcome and
                    row["syntax"] == row["diagnostic"] == "match", row)
            counts[group] += 1
            checks.append((calls, reports))
    require(counts == dict(literal=36, expression=9, statement=15, annotation=4, blocks=10), counts)
    require(engine.vm(checks, 6) == 148, "VM requests")
    print(json.dumps(dict(groups=counts, native=148, vm=148)))


if __name__ == "__main__":
    main()
