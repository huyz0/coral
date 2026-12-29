"""Pattern sources only. The default oracle observes syntax and compilation independently."""
from modes.sources import cases
from statements.sources import PAIRED


def patterns():
    yield from (
        "_", "é", "match", "case", "type", "None", "False", "True", "1", "-1", "1J", "-1j",
        "-2.5e-3+4J", "0xA-1j", "000", "1_000", "b'a' b'b'", "'a' 'b'", "u'c'", "f'abc'",
        'f"{x}"', '"""line\nnext"""', "+1", "...", "1+2", "1j+2j", "-1j-2j", "1+-2j",
        "-(1)", "True+2j", "_ as x", "x as x", "x as _", "x as y as z", "x as y | a",
        "__debug__", "__debug__.attr", "A.__debug__", "A.B.C", "_.a", "x.a[1]", "(x).y",
        "((x))", "(1 as x)", "((1)) | (2) as a", "1 | _", "_ | 1", "x | x", "[x] | x",
        "[x] | [y]", "[a,b] | [b,a]", "(x,y) | (x,x)", "1 | 2 | 3", "1 |", "| 1",
        "((1 as x) | (2 as x)) as y", "[a, ([b] | [b])]", "[a, ([a] | [a])]",
        "[]", "()", "(a,)", "a,", "(a),", "a, b,", "(a,b)", "[(x), y]", "[x, [x]]",
        "[K, K]", "[*tail]", "[*_,a]", "[x, *_, x]", "[*,x]", "[*a, *b]", "*x", "*x,",
        "*_, y", "(*x)", "(*x,)", "[*(a)]", "[*x as y]", "[*__debug__]", "[*x.y]",
        "[a, (b, *c), [d, *e]]", "[a,]", "[a,,]", "(,)", "a,,b", "(a | b, c)",
        "{}", "{**rest}", "{**rest,}", "{**_}", "{**x, **y}", "{**x, 1:y}", "{*x}",
        "{k:x}", "{_: x}", "{_.k:x}", "{k.x:a, k.x:b}", "{1: a, **a}", "{1: _, **__debug__}",
        "{'a': x, **rest}", "{-1+2j: a, b'b': b}", "{f'x': a}", "{'a': x, 'a': y}",
        "{1:a,True:b}", "{False:_, -0.0:_}", "{0x10:_,16:_}", "{0b11:_,0o3:_}",
        "{1e20:_,100000000000000000000:_}", "{18446744073709551616:_,18446744073709551616.0:_}",
        "{9007199254740993:_,9007199254740992.0:_}", "{0x10000000000000000:_,18446744073709551616:_}",
        "{1e999:_,1e998:_}", "{1e-999:_,0:_}", "{.5:_,5e-1:_}", "{-1.0:_,-1:_}",
        "{1e0:_,1:_}", "{0+1j:_,1j:_}", "{1-0j:_,True:_}", "{1+2j:_,1-2j:_}",
        "{None:_,None:_}", "{'x':_, b'x':_}", "{1: [a, *b], 2: C(q=x), **r}",
        "{1: a | b}", "{(1): x}", "{'x':}", "{a.b(): x}", "{1: a, ,}",
        "A()", "A.B()", "A(a,)", "A(a,b,k=c,)", "A(é=x, 𐐀=y)", "A(x=1, y)",
        "A(a=x,a=y)", "A(K=x,K=y)", "A(__debug__=x)", "A(x,x)", "A(a,a=a)",
        "A(*x)", "A(**x)", "A(_=x)", "A(a,_=x)", "A(a,k=x,_=y)", "A(a.b=x)",
        "_()", "A(x=)", "A(,)", "A(A(1) | B(2), x=(1 as y))", "A(a=x) | [x]",
    )


def inventory():
    for name, text in PAIRED:
        if name in {"soft", "guard", "or", "literal", "open", "one", "sequence",
                    "map", "map-literal", "class-pattern", "pattern-or"}:
            for mode in ("exec", "single"):
                yield f"pattern-{name}-{mode}", mode, text, False
    for name, text, mode, options in cases():
        if name == "version-match-10":
            yield "pattern-default-mode", mode, text, False
    for i, pattern in enumerate(patterns()):
        for mode in ("exec", "single"):
            yield f"pattern-{i}-{mode}", mode, f"match value:\n case {pattern}: pass\n", False
    for i, subject in enumerate(("a := b", "*xs,", "*xs", "a,b:=1", "a, *xs, y,", "(x := 1)",
                                 "lambda: 1", "x if cond else y", "await f()", "(yield x)",
                                 "z[1:2]", "(x for x in y)", "é, 𐐀", "a,,b", "a, *x if v else y")):
        for mode in ("exec", "single"):
            yield f"subject-{i}-{mode}", mode, f"match {subject}:\n case (x,) if ok := x: pass\n", False
    for i, text in enumerate((
        "match = 1", "case = match", "match.case[1]: T", "match(a, b)", "match [x]: T = 1",
        "match: T", "match: lambda: 1", "match + case; match = 2", "match x: case _: pass",
        "match x:\n pass\n", "match x:\n case _: pass\n pass\n", "case x: pass",
        "match x:\n case _: pass\n case 1: pass\n", "match x:\n case x if False: pass\n case y: pass\n",
        "match x:\n case (1 | _) as x: pass\n case 2: pass\n",
        "match x:\n case [a]: pass\n case [b]: pass\n",
        "match x:\n case _ if a,b: pass\n", "match x:\n case _ if (a:=b): pass\n",
        "match x:\n case _ if await x: pass\n", "match x:\n case _ if: pass\n",
        "match x:\n case _:\n  match y:\n   case a: pass\n", "match x:\n case _: a; b;",
        "match x:\n case _:\n  pass", "match é:\r\n case [\r\n  𐐀, *β,\r\n ] if 𐐀:\r\n  pass # x\r\n",
        "match x:\n case _:\n  break\n", "while a:\n match b:\n  case _: continue\n",
        "def f(x):\n match x:\n  case (a,b): return a+b\n",
        "async def f():\n match await x:\n  case y if await y: return y\n",
        "def f():\n match y:\n  case [a]: pass\n def g(): nonlocal a\n",
        "def f():\n match y:\n  case _: pass\n def g(): nonlocal _\n",
        "def f():\n match y:\n  case {**r}: pass\n global r\n",
        "def f():\n match y:\n  case A.B: pass\n global A\n",
        "class C:\n match y:\n  case [__a, _C__a]: pass\n",
        "class C:\n match y:\n  case [__a] | [_C__a]: pass\n",
        "class C:\n match y:\n  case A(__x=a, _C__x=b): pass\n",
        "class C:\n def f():\n  match v:\n   case __a: pass\n  global _C__a\n",
        "try: pass\nexcept* E:\n match x:\n  case _: break\n",
        "from __future__ import barry_as_FLUFL\nmatch x:\n case y if y<>1: pass\n",
        "match x:\n case _: from __future__ import annotations\n",
    )):
        for mode in ("exec", "single"):
            yield f"match-{i}-{mode}", mode, text, False
    for n in (255, 256):
        yield f"star-boundary-{n}", "exec", "match s:\n case [" + "_," * n + "*xs]: pass", False
    yield "match-window", "exec", "match " + "a," * 150 + ":\n case _: pass", False
    yield "match-long-or", "exec", "match s:\n case " + "1|" * 140 + "2: pass", False
    yield "match-eval", "eval", "match s:\n case _: pass", False
    yield "match-soft-eval", "eval", "match(case)", False
    yield from pattern_boundaries()


def pattern_boundaries():
    for mode in ("exec", "single"):
        for n in (254, 255, 256, 257):
            for i, tail in enumerate(("*_", "*_,1", "*_,x", "*_,_", "*r,1", "*_,*y", "*r,*_")):
                text = "match s:\n case [" + "_," * n + tail + "]: pass\n"
                yield f"star-{mode}-{n}-{i}", mode, text, False
        for n in (255, 256):
            for i, tail in enumerate(("*_", "*r")):
                text = "match s:\n case 1," + "_," * (n-1) + tail + ",y: pass\n"
                yield f"open-star-{mode}-{n}-{i}", mode, text, False

        # Include ties rounding in both directions and exact adjacent integers.
        for power in (53, 54, 64):
            base = 1 << power
            half = 1 << (power - 53)
            for i, offset in enumerate((-1, 0, half, half+1, 3*half)):
                n = base + offset
                for j, (left, right) in enumerate((
                    (f"{n}+0j", str(base)), (f"{n}-0j", str(n)),
                    (f"-{n}+2J", f"-{base}+2j"), (f"{hex(n)}-2j", f"{base}-2j"),
                    (f"{n}+1j", f"{base+4*half}+1j"), (str(n), str(base)),
                )):
                    text = f"match s:\n case {{{left}:_,{right}:_}}: pass\n"
                    yield f"complex-{mode}-{power}-{i}-{j}", mode, text, False
        overflow = (1 << 1024) - (1 << 970)
        for i, n in enumerate((overflow-1, overflow, -overflow)):
            for j, pattern in enumerate((f"{n}+1j", f"{{{n}-0j:_}}", f"{{{n}:_}}")):
                yield f"overflow-{mode}-{i}-{j}", mode, f"match s:\n case {pattern}: pass\n", False
