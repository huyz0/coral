"""Recreate earlier field studies, retaining each order and overlap."""
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe import NAME, ROOT, compare_issue, digest, invoke, oracle, reference, require
from test_parser import build_adapter
import deep_debug
import engine


def combine(*groups, mode="exec"):
    for row in product(*groups):
        yield mode, "".join(row)


def adjacent():
    yield from combine(
        ("q ", "1 ", "a+b ", "return x ", "f(a ", "({", "[x, ", "{a:"),
        ('f"{:', 'f"{ζ:', 'f"{w!', 'f"{a:{', 'f"{q=', 'f"{q!z', 'f"{+'),
        ("\n}", '"', '}"', '}"\n(', ']"', "\n# x\n", '}"])'))


def fields():
    yield from combine(
        ('f"{', "rf'{", 'f"x{a}{', 'f"{w:>{'),
        ("β", "x +", "x=", "x=x", "x==", "x!", "x!r", "x!q", "x:", "x:=", "1 + x",
         "(1)", "foo.bar", "x,", "x= !q", "x!a!", "x # hi\n"),
        ("", '"', "'", "\n", "}", ']"', '!"', " )", '" + 0'))
    yield from combine(
        ('f"{', 'f"{x=', 'f"{y!r:', 'f"{a:{b:'),
        ("π=", "q!f", "k=:", "z=", "+", "{w=}", "{t!}", "{v!r}", "y!r", "z if y"),
        ('}"\n(', '}}"', '}" + 0', '}}"\nq = 1', '}}}"'), mode="eval")


def conversion():
    yield from combine(
        ("{", "({", "[{", "{w:", "a = {", "{**d,", 'x f"" ', "q ", "f("), ('f"{',),
        ("x!z", "a=!r", "a=! ", "a!", "x!π", "a:{b!q}", "x=!", "x!5"), ('}"',),
        ("", "\n(", ",", "}", " ]"))


def trivia():
    yield from combine(
        ("{", "q ", "x=", "[w,", ""), ('f"{',), ("a!z", "τ!", "t=!f", "x:y{z!a", "x!=", "p!4"),
        ("\r\n", "\r\n\t# ζ\n", "\n#\n#", "  \n\n", '\n# z\n }"', '\n }"', '\n#z\n)"', "}\n", " # z", "\t "))


def token():
    yield from combine(
        ("[", "", "a "), ('f"{a!',),
        ("4", ".1", "42", "q", "ζ", "class", "+", "(", ")", "*", "...", "!=", ":", "=", "''", "'n'", "", "?", " τ", " 2"),
        ("", "\n# t\n", " ", '}"', "\n )"))


def look():
    yield from combine(
        ("", 'k f"" ', "{z:"), ('f"{x!',),
        ("ä", "or", "True", "None", "case", "type", "def", "pass", "in", "lambda", "π", "𐐀",
         "\tq", "r", "+", "**", "0.2", "0xab", "...", "(", "\\"),
        ("", "\n# z", '}"', '  }"', "\r\n# t\r\n"))


def quote():
    yield from combine(
        ("f'''{", 'f"""{', "f'''{{{"), ("=q}", "}", "!r}", ":>2}", " =q}", "k!t}", "q!=", "x!"),
        ("", "\n", "\n# ζ", "}"), mode="eval")


def deep2():
    yield from combine(
        ("(3, ", "", "x y ", "print(0); ", "a = "), ("f'{a:{b:{",),
        ("k=!", "k= !", "t=!s", "t=!g", "z!", "π = !"), ("}}",),
        ("}", "}}", "}{}", "}{w=}", "}'\n(", "}}\n"), ("'",))


def debug_boundary():
    for item, suffix, prefix in product(
            ("k=", "k=!r", "k=:>3", "k=!z", "k=+", "k=!", "k=:{m}", "k=:{z=}", "k= f", "k!x", "k= #h\n", "k=\n !s"),
            ("}}}", "}}", "}", "", "}}}}", "}}}{w=}", "}}}{}", "}}}{z!x}", "}}}\\x", "}}}\\N{SNOWMAN}"),
            ("", "1+; ", "print(1); ", "(1, ")):
        yield "exec", prefix + "f'{x:{y:{" + item + suffix + "'"
    for field, before, mode in product(
            ("x=", "q= ", "k=!z", "k!:", "k=:", "a = :>", "a!r", "(x:=1)="),
            ("", "{a=}", "{a!s}", "Γ", "{a:{b}}", "{z=}{q=}"), ("eval", "single", "exec")):
        yield mode, 'rf"{h:{a:' + before + "{" + field + '}}}"'


def debug():
    for text, template, suffix in product(
            ("k=", "α = ", "(x+1)=", "k=!a", "x=:>1", "x!s", "k= !z", "k= +", "k=:#"),
            ("{n:{m:%s}}", "{u!r:0{w:>{%s}}d}", "{x:{w:{%s}}}", "{x:{m:1{%s}{q}}}", "{q:{k:{z}{%s}}}", "{a:{b:{%s}}}{c=}"),
            ("", " +", "\n(", "\n1=2", "\n# ok")):
        yield "exec", "f'" + template % text + "'" + suffix
    for mode, text in product(("single", "eval", "func_type"),
                              ("{n:{m:{k=}}}", "{x:{y:{u=!s}}}", "{q:0{p:{β = }}}", "{n:{x:{z}}}", "{x=:{y:{z=}}}")):
        yield mode, ("(T)->" if mode == "func_type" else "") + 'rf"' + text + '"\n'


def debug_disclosed():
    for expr, marker, mode in product(
            ("x", "π", "(k+1)", "v[0]", "obj.foo"), ("=", "=!s", "=!r", "=!a", "=:>4", " = ", "", "!s", "!r", ":"),
            ("exec", "eval", "single", "func_type")):
        yield mode, ("(T)->" if mode == "func_type" else "") + "f'{x:{y:{" + expr + marker + "}}}'"


def conversion_cutoff():
    yield from combine(
        ("set_ = {", "a+b ", "out = ", "h(x, "), ('f"{ζ!',),
        ("x", "4", "return", "case", "+", " ", "α", "q.q", "s!r"),
        ("\r\n#doc\n", '}")', ' "', '}"]\n', '}"'))


def field_cutoff():
    yield from combine(
        ("", "msg ", "if t: result = "), ('f"',),
        ("{name:", "{s!r:", "{x==", "{=a}", "{v!aX}", "{q= !}", "{q:=3}", "{x:{missing!s}", "{x!q:"),
        ('"\n]', "\n# w\n", '}"\n(', '}"', '" + 4'))


def debug_cutoff():
    for mode, value, suffix in product(
            ("exec", "single", "eval", "func_type"), ("α=", "δ=!s", "t=!", "k!a", "k=!z", "n = :2", "u= ", "z==4"),
            ("}", "", "{u=}", "{}", r"\x")):
        yield mode, ("()->" if mode == "func_type" else "") + "f'{n:{w:{" + value + "}}}" + suffix + "'"


def triple_cutoff():
    yield from combine(("f'''", 'rf"""'), tuple("{" * n for n in (1, 3, 65, 125, 191, 201)),
                       ("!s}", "=v}", "}", ":}", "x=!", "λ!p\n"), mode="eval")


STUDIES = (
    (conversion_cutoff, 180, "30338838706dd0513bec37e7005327b45dbdb6d1fada041b415bb41f1a5e000b"),
    (field_cutoff, 135, "3054e5dcf7cff46a86b830d59931d680683fb63d24c0293553b9287e0941c1f4"),
    (debug_cutoff, 160, "161cf4de9abd7333e0b5523cf209f793ff9cdab35e214104687917f2848f3890"),
    (triple_cutoff, 72, "298ff7b95c4c90e3241792e00304db4f5933ffc34faf75687c326eb5896e5415"),
    (adjacent, 392, "0cf0a8ba4a0dffed3296054106bdb0086fd5f777fefb2f07e53464d32e7101ec"),
    (fields, 812, "714c39cd9cffa2104c0568d3cc7813b6061f3d25c4cfe2e0ebcca4a93f12317a"),
    (conversion, 360, "d3a414e670fbf8adeabd47e082c62bfc1a0689af3294506dc563c8630664e5c2"),
    (trivia, 300, "55cfd3bb46851f67c302797f774497d0d2c3e2baabe31bdbc4382c994dc416ff"),
    (token, 300, "c3e2aa3042d37d28133fc145eae50321c7625dfaf7bb8176d386c6666ee0c91b"),
    (look, 315, "51b85c5122a111bb5f60c5b3e357d561441d36fdea4c863d4a1a213a63f91b50"),
    (quote, 96, "e82f3206b9158cbddf534ecebc89dc5e9ada68d88419e30b6bd4ac5235d52334"),
    (deep2, 180, "f57ee8137f0583d7a06b755c0e6b92780fed164ade5363365d21d6131cb8deb2"),
    (debug_boundary, 624, "4fd5b955a3a54d56e12f15acfcd7b8778a24aa536f6fa6f18d38163ad35b3971"),
    (debug, 285, "da89927b7a94ed0a9ce833c7363e545fa57c50873825939b0157f12151d8ca5e"),
    (debug_disclosed, 200, "fdec1fa29edac9180cf89b3007b35413833ecfc9825a2768daf4c1561af79f90"),
)


def cases():
    for generate, count, pin in STUDIES:
        rows = list(dict.fromkeys(generate()))
        require(len(rows) == count and digest(json.dumps(rows).encode()) == pin, generate.__name__)
        for i, (mode, text) in enumerate(rows):
            yield generate.__name__, i, mode, text


def check(stage, exe):
    path = stage/"input.py"
    totals, samples = {}, []
    for group, i, mode, text in cases():
        raw = text.encode()
        path.write_bytes(raw)
        entries, wires = [], []
        for lane, mask in (("syntax", 1024), ("diagnostic", 0)):
            if mode == "func_type" and mask == 0:
                continue
            try:
                _, expected, _ = reference(raw, mode, mask)
            except ValueError:
                expected = deep_debug.expected(raw, mode, mask)
            status, wire = invoke(exe, path, lane, NAME, mode)
            actual = json.loads(wire, object_pairs_hook=oracle.unique) if status == "ok" else None
            require(compare_issue(expected, status, actual) == "match",
                    (group, i, mode, lane, expected, actual))
            totals[group] = totals.get(group, 0) + 1
            if expected is not None:
                entries.append((raw, mode, 12, mask, False, False, 0))
                wires.append(wire)
        # Keep the VM sample separate. A syntax failure is required
        # here because a compile-only rejection can still have a tree.
        if i % 32 == 0 and entries and entries[0][3] == 1024:
            samples.append((entries, wires))
    return totals, samples


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        totals, samples = check(stage, build_adapter(stage))
    print(json.dumps(dict(native=totals, vm=engine.vm(samples, 4))))


if __name__ == "__main__":
    main()
