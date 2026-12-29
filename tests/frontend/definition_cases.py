"""Default 3.12 inputs only. Never evaluate definitions or decorators."""
from modes.sources import cases
from scopes.sources import inputs
from statements.sources import PAIRED


def inventory():
    for name, text in PAIRED:
        if name in {
            "nonlocal", "return", "yield", "yield-rhs", "async-for", "async-with",
            "class", "class-empty", "class-bases", "class-generic", "func", "defaults",
            "slash", "slash-default", "slash-more", "keyword", "kwargs", "variadic",
            "variadic-more", "decorated", "async-def", "alias", "alias-pair",
            "alias-bound", "alias-pack", "alias-spec",
        }:
            for mode in ("exec", "single"):
                yield f"stmt-{name}-{mode}", mode, text, False
    for name, _, text in inputs():
        if name in {"break-else", "continue-else", "break-outer", "continue-outer",
                    "group-local", "group-jump"}:
            continue  # already exercised by compound_cases
        deferred = name in {"import", "star-import", "global-capture", "nonlocal-capture",
                            "duplicate-pattern"}
        yield f"scope-{name}", "exec", text, deferred
    for name, text, mode, options in cases():
        if name in {"version-params-12", "version-posonly-8", "version-decorator-9",
                    "version-async-5", "flag-sync-0"} or (
                options == {"comments": False} and text.startswith(("def ", "async def "))):
            yield f"default-{name}", mode, text, False
    for i, params in enumerate((
            "x: (T), /, y: list[int] = [], *, z: U, k=1, **kw: V",
            "x=1, /, *a, b, **k,", "a,/,b,/,c", "a=1, /, b", "a=1, /, b=2",
            "a=1, b", "a, /, /", "a, *, /", "/", "*,", "*, **kw", "*", "*a=1",
            "*a, *b", "**kw=1", "**kw, a", "*, x, x", "x, /, x", "a, /, *a",
            "a, /, **a", "a: *Ts", "*a: *Ts, **kw: T", "**kw: *Ts", "a: T =",
            "x: lambda: int = lambda: 1, *, y: T=None", "a: (x := T)", "__debug__",
            "a, K, /, *, K", "self, /, *, match, case, type", "a: T, /, *, b: U,",
            "x, /, *, x", "x=1,/,y=2,*a:tuple,z=3,**k:dict", "x=yield 1", "x=(yield 1)",
            "a, # α\n    b: (T), /,\n    *xs: *Ts, k: int=1, **kw: Any,",
    )):
        for prefix in ("def", "async def"):
            yield f"params-{prefix.split()[0]}-{i}", "exec", f"{prefix} f({params}) -> R: pass\n", False
    for i, params in enumerate((
            "T", "T: (int, str), *Ts, **P,", "T: list[tuple[int, ...]]", "T, T", "K, K",
            "T, *T", "**P, **Q", "*Ts, *Us", "__debug__", "", ",", "T,,U",
            "*Ts: int", "**P: (A, B)", "T = int", "T: (x:=1)", "T: await f()",
            "*Ts: (int, str)", "**P: str", "T: (yield 1)", "T: (lambda: int)",
    )):
        for form, template in (("class", "class C[{}](Base): pass"),
                               ("func", "def g[{}](x: T) -> T: return x"),
                               ("alias", "type B[{}] = tuple[T, ...]")):
            yield f"types-{form}-{i}", "exec", template.format(params), False
    for name, text in (
        ("dec", "@d\n@pkg.dec(é, x=1)\nclass 𐐀[T: (A,B), *Ts, **P](A, *bases, metaclass=M, **kw): pass;\n"),
        ("walrus", "@d := factory()\ndef f(): pass\n"),
        ("dec-gap", "@a\n# gap\n\n@b[0]\nasync def f():\n await g()\n"),
        ("wrong-dec", "@a\nif x: pass\n"), ("missing-dec", "@\nclass C: pass\n"),
        ("dec-pair", "@a,b\nclass C: pass\n"), ("dec-inline", "if x: def f(): pass\n"),
        ("class-gen", "class C(x for x in y): pass\n"),
        ("class-group", "class C((x for x in y)): pass\n"),
        ("class-keys", "class C(x=1, x=2): pass\n"),
        ("class-order", "class C(meta=M, X): pass\n"),
        ("class-debug", "class __debug__: pass\n"), ("name-debug", "def __debug__(): pass\n"),
        ("alias-debug", "type __debug__ = int\n"), ("alias-tuple", "type A = T, U\n"),
        ("alias-walrus", "type A = (v:=T)\n"), ("alias-soft", "type = 2; type A = type; type is int\n"),
        ("alias-cond", "type if x else y\n"), ("alias-inner", "def f():\n type A[T] = list[T]\n return A\n"),
        ("generic-base", "class C[T]((x:=A)): pass\n"),
        ("generic-ann", "def f[T](x:(a:=T)): pass\n"),
        ("generic-default", "def f[T](x=(a:=T)): pass\n"),
        ("generic-nonlocal", "def f[T](): nonlocal T\n"),
        ("return-async", "async def f():\n return 1\n yield 2\n"),
        ("bare-async", "async def f():\n yield await g()\n return\n"),
        ("lambda-async", "async def f():\n g = lambda: (yield 1)\n return g\n"),
        ("nested-async", "async def f():\n def g(): yield 1\n return g\n"),
        ("async-star", "async def f():\n try: pass\n except* E:\n  while x: return\n"),
        ("bad-return", "def f(): return *x\n"),
        ("bad-async", "def f():\n async with x: pass\n"),
        ("bad-class", "async class C: pass\n"), ("bare-async-def", "async def f: pass\n"),
        ("alias-yield", "def f():\n type X = (yield 1)\n"),
        ("decl", "def f():\n global x\n x: T\n"),
        ("nonlocal-ann", "def f():\n x=0\n def g():\n  nonlocal x\n  x: int\n"),
        ("class-cell", "class C:\n def g(): nonlocal __class__\n"),
        ("late-except", "def f():\n def g(): nonlocal err\n try: pass\n except E as err: pass\n"),
        ("late-def", "def f():\n def g(): nonlocal h\n def h(): pass\n"),
        ("private", "class C:\n def f(__x, _C__x): pass\n"),
        ("private-directive", "class C:\n __x=1\n global _C__x\n"),
        ("private-method", "class C:\n def f(self):\n  __x=1\n  global _C__x\n"),
        ("private-kw", "class C:\n def f(__x, /, *, _C__x): pass\n"),
        ("private-strip", "class __C:\n f = lambda __x, _C__x: 1\n"),
        ("private-dunder", "class C:\n def f(__x__, _C__x__): pass\n"),
        ("private-types", "class C[__x, _C__x]: pass\n"),
        ("private-ok", "class ___:\n def f(__x, _C__x): pass\n"),
        ("class-alias-lambda", "class C:\n type A = (lambda: (yield 1))\n"),
        ("class-alias-comp", "class C[T]:\n type A = [x for x in xs]\n"),
        ("class-bound-lambda", "class C:\n def g[T: lambda: int](): pass\n"),
        ("ann-await", "def f():\n x: await x\n"),
        ("ann-await-generic", "def f[T]():\n x: await x\n"),
        ("ann-keyword", "def f():\n x: f(a=1,a=2)\n"),
        ("ann-evaluated", "def f(x: f(a=1,a=2)): pass\n"),
        ("ann-yield", "async def f():\n x: (yield 1)\n return 1\n"),
        ("class-no-newline", "class C: pass"),
        ("complex", "@deco\r\nasync def 𐐀[É, *Ts](é: É, /, *args: *Ts, c: T=1) -> É:\r\n return é # fin"),
        ("long", "def f(" + ",".join(f"p{i}:T={i}" for i in range(90)) + "): return p0\n"),
    ):
        for mode in ("exec", "single"):
            yield f"def-{name}-{mode}", mode, text, False
    for i, text in enumerate(("def f(): pass", "class C: pass", "type A[T] = T", "@d\ndef f(): pass\n")):
        yield f"definition-eval-{i}", "eval", text, False
    yield from scope_regressions()


def scope_regressions():
    for name, text in (
        ("list-global", "def f():\n [x:=y for y in z]\n global x\n"),
        ("gen-global", "def f():\n (x:=y for y in z)\n global x\n"),
        ("set-global", "async def f():\n {x:=y for y in z}\n global x\n"),
        ("dict-global", "def f():\n {y:x for y in z if (x:=y)}\n global x\n"),
        ("early-global", "def f():\n global x\n [x:=a for a in z]\n"),
        ("repeat-global", "def f(): global x; [x:=i for i in z]; global x\n"),
        ("nested-global", "def f(): [[x:=a for a in b] for b in c]; global x\n"),
        ("lambda-local", "def f(): (lambda: [x:=i for i in z]); global x\n"),
        ("lambda-default", "def f(): (lambda a=[x:=i for i in z]: a); global x\n"),
        ("iteration-local", "def f():\n [x for x in z]\n global x\n"),
        ("module", "if True: [x:=i for i in z]; global x\n"),
        ("closure", "def f():\n [x:=y for y in z]\n def g(): nonlocal x\n"),
        ("late-nonlocal", "def f():\n x=1\n def g():\n  [x:=a for a in z]\n  nonlocal x\n"),
        ("early-nonlocal", "def f():\n x=1\n def g(): nonlocal x; [x:=a for a in z]\n"),
        ("dict-cell", "class C:\n def f(): nonlocal __classdict__\n"),
        ("dict-nested", "class C:\n def f():\n  def g(): nonlocal __classdict__\n"),
        ("dict-class", "class C:\n nonlocal __classdict__\n"),
        ("dict-function", "def f(): nonlocal __classdict__\n"),
        ("cell-miss", "class C:\n def f(): nonlocal __other__\n"),
        ("private-target", "class C:\n def f():\n  [(__x:=y) for _C__x in z]\n"),
        ("private-walrus", "class C:\n def f():\n  [(_C__x:=y) for __x in z]\n"),
        ("private-star", "class __C:\n def f(): [__x:=a for a,*_C__x in z]\n"),
        ("private-nested", "class C:\n def f(): [[_C__x:=i for i in z] for __x in a]\n"),
        ("private-filter", "class C:\n def f(): [i for __x in z for i in a if (_C__x:=i)]\n"),
        ("private-other", "class D:\n def f(): [_C__x:=y for __x in z]\n"),
        ("private-end", "class C:\n def f(): [_C__x__:=y for __x__ in z]\n"),
        ("private-global", "class C:\n def f(): [__x:=i for i in z]; global _C__x\n"),
    ):
        for mode in ("exec", "single"):
            yield f"scope-{name}-{mode}", mode, text, False
