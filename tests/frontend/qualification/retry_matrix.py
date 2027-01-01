"""Frozen retry studies. Compare diagnostics only, preserving original order and overlaps."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import resource
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe import NAME, ROOT, compare_issue, digest, invoke, oracle, reference, require
from test_parser import build_adapter


def combine(starts, terms, ends, mode="exec"):
    for start, term, end in product(starts, terms, ends):
        yield mode, start+term+end


def parser():
    yield from combine(("g[0]: ", "{a:", "fn(a=0, ", "assert ", "", "lambda: ", "if y: "),
                       ("ζ if δ else", "u if v if w", 'δ f"{u}"', "val if y", "val if +y", "u if (y,)",
                        "a +", "a if v := 1", "a if 0 and", "q := (", "k if lambda: y"),
                       ("", "\n(", "\n]", "\n  u\n", "!", "\n# bad"))
    for n in (3, 62, 124, 127, 151, 197, 201):
        for start, term, end in (("f(", "z if β", ")"), ("[", "b %", "]"), ("(", "x //", ")"),
                                 ("{a:", "b if q", "}"), ("h(", "b =", ")"), ("(", "pass", ")")):
            yield "eval", start*n+term+end*n
    yield from combine(("z=1\n", "", "try: ", "def f(): "),
                       ('q f"{t:"', 'q f"{u!', 'ζ f"{', 'q f"{:', 's f"{1!q"'),
                       ("\n  z\n]", "\n'''", '\n"""\nabc', "\n ", "\n}"))


def retry():
    yield from combine(("a=", "lambda: ", "yield ", "if q: ", "raise ", "h(x=0, ", "(", "[", "assert "),
                       ("α if β", "(α) if (β)", "x if y and z", "x if y if z", "x if not t", "x if t or"),
                       (" = v", " ;", " (", " and", " else z", ":", " + w", "\n)"))
    yield from combine(("try: pass\n", "try:\n pass\n", "if x:\n try: pass\n ", "try:\n if x:\n  pass\n"),
                       ("",), ("@q\n(", "q.(", "if (", "else: [", "except: (", "finally: (", "for x in (", "pass\n("))
    yield from combine(("a + b", "x, y", "x if β else y", "x[1]", "λ", "x or None", "x"), ("",),
                       (" := [", " = (", " := )", " = \\ \n", " = q + (", " := f(a="), "eval")


def nested():
    for left, right in (("(", ")"), ("[", "]"), ("q(", ")"), ("{a:", "}")):
        for n in (1, 62, 64, 124, 127, 149, 175, 195):
            for item in ("{x:42, y:+}", "{x:1,y:**}", "{x:val:=}", "{k:(x):=}",
                         "{u: a @}", "{**x, +}", "{k:a:=2}", "{k:x if y}"):
                yield "exec", left*n+item+right*n
    for n in (1, 8, 63, 127, 191, 198, 199, 201):
        yield from combine(('f"{', 'f"{q:', 'rf"{p=:', "f'''{"), ("{"*n,), ("]", "{", "}", "x", "!z", "\n"))


def pgen():
    yield from combine(("if q: ", "raise ", "a = ", "return ", ""),
                       ("fn(a=1,b c)", 'f"{x!z}"', 'f"{=q', "g(v if p", 'r"q" "t"', "(w=2)", "g[1:",
                        "for k in v", "a or b if x", "lambda z: q"), (" \n\n(", "\n# π\n)", "\n\tpass", "\n x = 2"))


def merge():
    yield from combine(("x=", "a ", "if z: ", "try: pass\n", ""),
                       ("[y=1]", "lambda x=2,y: z", 'f"{x!a:', 'f"{x!7', 'f"{q!t', 'f"{x:{y:{z=!}}}"',
                        "[v u if t]", "f(x=0,2)", "if x y: pass", "(a b)", "x if p", "{x: *u}"),
                       ("", "\n# ζ\n", "\n(", ')"', "\n]\n"))


def lastmerge():
    yield from combine(("r=", "b ", "if a: ", "try: x\n", ""),
                       ("(b=3)", "g(*a, k=1,β if z", "fn(x=0, t u", 'f"{x!7', 'f"{q!t', 'f"{x:{y:{z=!}}}"',
                        "[v u if t]", "f(x=0,2)", "if x y: pass", "(a b)", 'f"{:}"', "{x: *u}"),
                       ("", "\n# c\n", "\n(", ")", "\n]\n"))


def red2():
    yield from combine(("a = ", "if z: ", "def q(): ", "", "try: pass\n"),
                       ("f(1=3)", "{w: *}", 'f"{:', "f(α=x,1)", "a if z", "x y", "x y +", "(x="),
                       ("\n(\n", "\n", "\n# a", "\n}"))


def prefix():
    yield from combine(("", "x = ", "class C: ", "def h(): ", "if x: ", "try:\n pass\n", "g(k=1, ", "{π:1, "),
                       ("< 3", 'r f"{:', "q(z=1,v)", "a x", "*5", "α=1 a=2", "x=3 except:", "v.x =",
                        "(x +", "f(x y)", "(x,y): q", "x, ="), (")", "\n(", "]", "\n λ\n)", "\n   p\n[", "\n'''"))
    yield from combine(("(", "[", "if ", "λ(", "f(a=1, "),
                       ("1 2", "x y", "a + t = b", 'd f"{:', "a if z", "v w=3"),
                       ("", "(\n", "[\n", "\n)", "]"))


def target_merge():
    yield from combine(("", "x = ", "raise "),
                       ("f(a=0,x z)", "f(a=0,x=1,b c)", "f(a=0,x y, z=3)", "g(i,j=0, t t)", "[q=1]",
                        "{r=1}", 'f"""a{x"""', 'f"""z{x + """', "f'''abc{θ'''", 'f"""a{x + '+"'''"),
                       ("", "\n(", "\n# ζ\n"))


STUDIES = (
    (parser, 604, "9c0ced3949f799acc9d63ed00a1e091dbad4c28c7d9c62439c9c26d817f53609"),
    (retry, 506, "2df6fe1bb95aae2bdbb7c87ab91474e77279232623ca5e3580de42c8366455e9"),
    (nested, 448, "f8ce0f7f386aa592de3885b052bb16f2e36220c98511243b2072a2e1ee1d5605"),
    (pgen, 200, "f8901a757a84242d1eee95b8c39785c6bb880717f5fd703a86d5ff138ef54225"),
    (merge, 300, "33f42a8ed02518b73eecd9c307ef3f56761cbce1716e9f52e743024836599ede"),
    (lastmerge, 300, "383621c3b3dadf3033a1518517d3579701c4da27042319dfe7535e9ce0aa73ea"),
    (red2, 160, "d1dca878303d71265b7410134b7a246088d84bf9bed2ea7563ede90d38b6c632"),
    (prefix, 726, "e6f52744853a9faf07decb8a30f06e2bceab21959e4e8c15a55eea0bee66c2c8"),
    (target_merge, 90, "3d1c71af7c4cb4c4a64aeecaeeb1e92bc6975ed00e0653031fec9ae234f58228"),
)


def cases():
    for generate, size, expected in STUDIES:
        rows = list(dict.fromkeys(generate()))
        require(len(rows) == size and digest(json.dumps(rows).encode()) == expected, generate.__name__)
        for stack in ((4, 8) if generate is nested else (8,)):
            for i, (mode, text) in enumerate(rows):
                yield generate.__name__, stack, i, mode, text


def check(stage, exe):
    path = stage/"input.py"
    counts = Counter()
    original = resource.getrlimit(resource.RLIMIT_STACK)
    budget = 0
    try:
        for group, stack, i, mode, text in cases():
            if budget != stack:
                resource.setrlimit(resource.RLIMIT_STACK, (stack << 20, original[1]))
                budget = stack
            raw = text.encode()
            path.write_bytes(raw)
            for lane, mask in (("syntax", 1024), ("diagnostic", 0)):
                key = (group, stack, i, lane)
                try:
                    _, expected, _ = reference(raw, mode, mask)
                except MemoryError:
                    # Count the original exhausted oracle cases separately.
                    require((group == "parser" and i == 493) or
                            (group == "nested" and 120 <= i <= 127), key)
                    counts[lane+"Unavailable"] += 1
                    continue
                status, wire = invoke(exe, path, lane, NAME, mode)
                actual = json.loads(wire, object_pairs_hook=oracle.unique) if status == "ok" else None
                require(compare_issue(expected, status, actual) == "match", (key, expected, actual))
                counts[lane] += 1
    finally:
        resource.setrlimit(resource.RLIMIT_STACK, original)
    return counts


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        counts = check(stage, build_adapter(stage))
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
