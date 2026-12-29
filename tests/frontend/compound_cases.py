"""Default flags. Reuse only the authored input strings from reference lanes."""
from handlers.sources import sources
from scopes.sources import inputs
from statements.sources import PAIRED


def inventory():
    for name, text in sources():
        deferred = name in {"plain-nested-return", "star-nested-return", "inner-def",
                            "star-tail-return", "nonlocal", "async-handler"}
        for mode in ("exec", "single"):
            yield f"handler-{name}-{mode}", mode, text, deferred
    for name, _, text in inputs():
        if name in {"break-else", "continue-else", "break-outer", "continue-outer",
                    "group-local", "group-jump"}:
            yield f"scope-{name}", "exec", text, False
    for name, text in PAIRED:
        if name in {"if", "else", "elif", "layout", "while", "while-else", "for", "for-else",
                    "with", "with-group", "finally", "except", "except-all", "group-one", "group-all"}:
            for mode in ("exec", "single"):
                yield f"stmt-{name}-{mode}", mode, text, False
    for name, text in (
        ("semi-end", "try: pass;\nexcept E: 𐐀; # tail\n"),
        ("semi-nested", "if x:\n  if y: pass; # tail\n"),
        ("comment-eof", "if x:\n  pass\n# tail"),
        ("elif-flat", "if a: pass\n" + "elif b: pass\n" * 101),
        ("white-eof", "if x: pass\n  "),
        ("inline-comment", "if x: pass\n # tail"),
        ("inline", "if π: pass;"),
        ("dedent", "if x:\n    if y:\n        pass"),
        ("chain", "if x := f(): a; b;\nelif y := g():\n  pass\nelif z: x\nelse: y; # tail\n"),
        ("utf8", "if é:\r\n  a = 1; 𐐀 = 2; # end\r\n# gap\r\nelif β: π;\r\nelse: 𐐀\r\n"),
        ("dangling", "if a:\n if b: pass\n else: pass\nelse: pass\n"),
        ("outer", "while x := f():\n if x: continue\n break\nelse: done()\n"),
        ("iter", "for (a, [b,*c]) in xs, *ys,: pass\n"),
        ("comma", "for a, in b,: pass\n"),
        ("async-for", "async for i in data:\n pass\nelse: finish()\n"),
        ("async-with", "async with (a as b, c,): pass\n"),
        ("jump", "while x:\n try: break\n except* E: pass\n else: continue\n finally: break\n"),
        ("nested-jump", "while x:\n try: pass\n except* E:\n  try: pass\n  finally: break\n"),
        ("except-global", "try: pass\nexcept E: global x\nelse: x\n"),
        ("else-global", "try: pass\nexcept E: x\nelse: global x\n"),
        ("if-global", "if x: global x\n"),
        ("for-global", "for x in xs: global x\n"),
        ("with-global", "with x as y: global y\n"),
        ("unreachable", "if False: break\n"),
        ("wrong-elif", "if x: pass\nelse: pass\nelif y: pass\n"),
        ("duplicate", "while x: pass\nelse: pass\nelse: pass\n"),
        ("bad-indent", "if x:\n    pass\n  x = 1\n"),
        ("tab", "if x:\n\tpass\n        pass\n"),
        ("empty", "if x:\n # hi\n"),
        ("inline-compound", "if x: while y: pass\n"),
        ("nested-inline", "if x: pass; if y: pass\n"),
        ("bad-for", "for x+y in xs: pass\n"),
        ("star-target", "for *x in xs: pass\n"),
        ("double-star", "for *x, *y in xs: pass\n"),
        ("star-iter", "for x in *xs: pass\n"),
        ("joined", "if (\n True\n):\n  pass\n\n# next\nelse: pass\n"),
        ("long", "if x:\n" + "    a = 1\n" * 90 + "else: 𐐀\n"),
        ("late-error", "while True:\n" + "    pass\n" * 140 + "else:\n"),
        ("deep", "if x:\n" + "".join(" " * i + "if y:\n" for i in range(1, 12)) + " " * 12 + "pass\n"),
    ):
        for mode in ("exec", "single"):
            yield f"flow-{name}-{mode}", mode, text, False
    for i, managers in enumerate((
            "(a,b)", "(a,b) as x", "(a,b), c", "(a as x, b as (y,z),)", "()", "((a,b))",
            "(x for x in xs)", "(x := a)", "(x, *y)", "a as [x,*y]", "a as *x", "a as b+c",
            "(x as a), y", "f(),", "(lambda x, *a: x,)", "(x as a,,)", "(" + "m," * 140 + ")")):
        for mode in ("exec", "single"):
            yield f"with-{i}-{mode}", mode, f"with {managers}: pass\n", False
    for i, text in enumerate(("if x: pass\n", "while ok: break\n", "try: x\nfinally: y\n")):
        yield f"eval-{i}", "eval", text, False

    for n in range(18, 23):
        header = "with " + ", ".join(["m"] * n) + ":"
        for name, tail in (("plain", " pass"), ("loop", "\n while x: pass"),
                           ("handler", "\n try: pass\n except E: pass"),
                           ("group", "\n try: pass\n except* E: pass\n finally: pass")):
            yield f"blocks-{name}-{n}", "exec", header + tail + "\n", False
