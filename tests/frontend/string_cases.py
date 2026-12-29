"""3.12 literal and replacement-field interactions in eval mode."""
import random

STRINGS = [
    "'a' 'b'", "u'a' U'b'", "''u'x'", "('é' # comment\r\n '🥧')",
    r"rb'\n' b'\x00\377'", "B'' b''", r"'\ud800'", r"'\udfff' 'é'",
    "f''", "f'{x}'", "f'{é=}'", "f'{é:}'", "f'{é!a}'", "f'{é!r:>{w}}'",
    "f'{x:0{w=}}'", "f'{x:{y:{z}}}'", "f'{x:=3}'", "f'{x=:.2f}'",
    "f'{ x = !s:0{w}.{d}f}'", "f'{x:{{}}}'", "f'{{{é}}}'", "f'α{{β}}'",
    "'abc' f'{{' 'de' f'{x}' ''", "u'' f'hi{x}there' '!'",
    "f'{x}' f'{y}'", "f'{x}' 'a' f'b{z}'", "f'{f'{x!s}'}'",
    "f'{d['key']}'", "f'{(lambda x:x)(1)}'", "f'{(x:=y)}'", "f'{a,b,}'",
    "f'{*xs,}'", "f'{[i for i in xs if i]}'", "f'{x # comment\r\n = }'",
    "f'''α\r\n{a +\r\n b=}\r\n'''", "f'{x # } \n}'", "f'{x= # debug\n}'",
    r"fr'\n{x:\n}'", r"RF'\{{{x}}}'", r"f'\x41\u20ac{x}\udfff'",
    r"f'{'\n'.join(items)}'", r"f'\{x}'", "f'{x!s:}'", "f'{x=:{w}}'",
    "f'{x!r:{w}.{d}}'.encode()", "f'{a if b else c}'", "f'{x:>{w!s}}'",
    "'a' " * 270 + "f'{b}'", "f'" + "{α=}" * 90 + "'",
]
STRING_INVALID = [
    "b'a' 'b'", "'a' b'b'", "f'' b''", "b'' f'{x}'", "f'{}'", "f'{ }'",
    "f'{x!z}'", "f'{x! r}'", "f'{x!}'", "f'{x!rr}'", "f'{x+}'", "f'{x'",
    "f'}'", "f'{'", "f'{lambda x:x}'", "f'{x=+}'", "f'{x:{}}'",
    "f'{x:{y:{z:{w}}}}'", "f'{x}' junk", r"f'\x0{x}'", "f'{x;}'",
    "f'{x for x in y}'", "f'{**d}'", "f'{x:abc'", "f'{(x]}'",
]
STRING_SCOPE = ["f'{await x}'", "f'{yield}'", "f'{yield from x}'", "f'{*xs}'",
                "f'{x:{await w}}'", "f'{[i for i in (t:=xs)]}'"]


def generated_strings(seed, count):
    rng = random.Random(seed)
    for index in range(count):
        expr = rng.choice(("é", "a[i]", "(x:=1)", "x+y", "f'{k}'", "obj.x", "a,b"))
        debug = rng.choice(("", " = ", "="))
        conversion = rng.choice(("", "!a", "!r", "!s"))
        spec = rng.choice(("", ":", ":>{w}", ":{w}.{d}f", ":0{w:{d}}"))
        prefix = rng.choice(("f", "Fr", "RF"))
        text = rng.choice(("{{", "🌊", "}}x", "", r"\t"))
        source = prefix + "'" + text + "{" + expr + debug + conversion + spec + "}'"
        yield f"strings-{seed}-{index}", rng.choice(("", "'p' ", "f'{a}' ")) + source


def conversion_names():
    """Single-code-point non-ASCII identifiers normalizing to a conversion."""
    import unicodedata
    for point in range(128, 0x110000):
        c = chr(point)
        if c.isidentifier() and unicodedata.normalize("NFKC", c) in ("a", "r", "s"):
            yield 'f"{x!' + c + '}"'


CONTINUATION = "\\\n"
STRINGS.extend(conversion_names())
STRINGS.extend([
    "f'{é=!ſ:>{w!ｒ}}'", "f'{f'{x!𝕤}'!ａ}'",
    *(prefix + '"{a:{b}{{' + CONTINUATION + '}"' for prefix in ("f", "Fr", "rf")),
    'f"{é:{β}{{\\\r\n}"', 'f"{a:{b}{{' + CONTINUATION * 2 + '}"',
    'f"{a:{b}{{' + CONTINUATION + '{c}}"', 'f"{a:{b}{{' + CONTINUATION + 'Q}"',
    'f"{a:{b}' + CONTINUATION + '}"', 'f"{a:' + CONTINUATION + '{c=}}"',
    'f"{a:{b}' + CONTINUATION + '{c=}}"', 'f"{{' + CONTINUATION + '"',
    'f"{{' + CONTINUATION + '{c=}"', 'f"{a:{b}{{}"',
])
STRING_INVALID.extend('f"{x!' + name + '}"' for name in
                      (" ſ", "ſr", "ｓ0", "ｒ_", "ａ\u0301", "ﬅ", "Ｓ", "α", "𝕤𝕤"))
