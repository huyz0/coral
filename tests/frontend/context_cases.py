"""Eval-only grammar and compile-context fixtures, never executed."""
import random

BINDINGS = [
    "lambda: x", "[x for x in y]", "(x:=1)", "(z := lambda: 0)",
    "(x:=(y:=f()))", "[n:=len(seq),n]", "{n:=len(s)}", "f(n:=1, *xs, k=(v:=2))",
    "a[n:=1]", "a[x:=1, y:=2]", "a[(lo:=1):(hi:=3)]", "a[(x:=y)]",
    "{(k:=f()): (v:=k)}", "[(k:=f(x)) for x in xs if k]", "[x:=y for y in xs]",
    "(x for x in seq)", "f(x for x in seq)", "f((x for x in seq), 2)",
    "f(\r\n é # element\r\n for K in xs if K\r\n)", "f(x:=y for y in seq)",
    "{x for x in y if x if z}", "{k:v for k,v in it if k for v in k if v}",
    "[(a,b) for a in xs for b in a if a < b]", "[y for a, in pairs]",
    "[v for (x), [a,*b], obj.x, recv()[i] in rows]", "[v for [é,*tail] in seq]",
    "[x for (a,(b,*c)) in t]", "[x for *a, in t]", "[x for [] in t]", "[x for () in t]",
    "[x for obj[a:b] in s]", "[x for (f()).a in y]", "[(a:=0) for a.b in s]",
    "[g for g in (x for x in s) if (v:=g)]", "[(lambda: (x:=1)) for x in y]",
    "[x for x in (a if b else c)]", "[lambda: x for x in xs]", "{x:=f(y) for y in z}",
    "lambda a,b=2,/:a", "lambda a,/,b=2,*args,c,**kw:b",
    "lambda x,/,*,q=0,K: q", "lambda a, /: a", "lambda *args: args", "lambda **kw:kw",
    "lambda x=1,/,y=2,*,z, w=None,**k: (x,y,z,w,k)", "lambda K, é=2,: é",
    "lambda x=lambda y: y: x", "lambda x: lambda y: x+y", "lambda: (n:=1)",
    "lambda x: (yield)", "lambda: (yield x,)", "lambda: (yield from y)",
    "lambda: (yield x, *ys, z)", "lambda: [x for x in (yield y)]",
    "lambda: (yield (v:=1))", "lambda: (yield from (x for x in y))",
    "(x async for x in xs)", "(await f(x) for x in xs)", "(x for x in xs if await p(x))",
    "(x async for x in xs async for y in x if await p(y))",
    "([x async for x in y] for y in z)", "lambda: (await x for x in xs)",
    "[(x async for x in xs) for xs in seq]", "(x for y in ys for x in await f(y))",
    "(a # name\r\n := [x for x in t])", "(lambda é, /, *, K=1: (é,K))",
    *("f(" + "v," * n + "z:=k)" for n in range(124, 130)),
]

SCOPE_ERRORS = [
    "lambda x,x:x", "lambda K,K:0", "lambda a,/,*a:0", "lambda x,*,x:x",
    "lambda *v,**v:1", "lambda __debug__:1", "(__debug__:=1)",
    "[x for __debug__ in xs]", "[x for a.__debug__ in xs]", "[x for *x in xs]",
    "[x for a,*b,*c in xs]", "[x for [*a,*b] in t]", "[(x:=1) for x in xs]",
    "[x for y in xs if (x:=1) for x in ys]", "[x for x in (y:=xs)]",
    "[x for x in (lambda:(y:=xs))()]", "[x for x in xs if (x:=1)]",
    "[[(x:=y) for y in ys] for x in xs]", "[(lambda a=(x:=1):a) for x in y]",
    "[x for obj[(a:=0)] in xs]", "[(K:=1) for K in xs]", "f(x:=a for x in xs)",
    "(yield)", "(yield x)", "(yield from xs)", "(yield a, *b)", "lambda: (yield *xs)",
    "lambda x=(yield 1): x", "lambda: [(yield x) for x in y]", "lambda: ((yield x) for x in y)",
    "await f()", "-await f().x**2", "lambda: await f()", "f(await x)",
    "[await p(x) for x in xs]", "{x async for x in y}", "[x async for x in y]",
    "{k:v async for k,v in xs}", "(x for x in await xs)", "[x for x in y if await f(x)]",
]

SYNTAX_ERRORS = [
    "x:=1", "((x):=1)", "(x.y:=1)", "(f():=1)", "(1:=x)", "(x,y:=)",
    "(x:=y:=z)", "(x[0]:=1)", "(x+1:=2)", "{x:=1:y}", "a[x:=1:y]", "f(k=x:=1)",
    "[x for x in y if z:=1]", "[x for x in a, b]", "[x for x in a if b else c]",
    "[*x for x in y]", "{**x for x in y}", "{*x for x in y}", "(x,y for x in y)",
    "f(x for x in t,)", "f(*x for x in y)", "f(k=x for x in y)", "f(x, y for y in z)",
    "f(x for x in y,k=2)", "[x for a+b in t]", "[x for f() in t]", "[x for 1 in t]",
    "[x for (a:=b) in t]", "[x for **a in t]", "[x async x in xs]", "[x for a in y if]",
    "lambda /:1", "lambda a=1,b:b", "lambda a=1,/,b:b", "lambda *,**kw:0",
    "lambda *:0", "lambda a,/,/:0", "lambda *a,/:0", "lambda **k,x:0",
    "lambda x: yield x", "lambda: x:=1", "lambda a,:", "yield x","(yield from x,y)",
    "(yield from)", "await", "await await x", "await -x", "(x:=y) extra",
    "lambda: x; y", "f(x for x in xs) trailing",
]


def generated_bindings(seed, count):
    rng = random.Random(seed)
    for index in range(count):
        text = rng.choice(("x", "f(é)", "t[i]", "(v:=x)", "a if c else b"))
        for depth in range(rng.randint(1, 4)):
            name = f"k{depth}"
            text = rng.choice((
                f"[({text}) for {name},*tail in items if {name}]",
                f"{{{name}: ({text}) for {name} in seq}}",
                f"(lambda {name}, /, *, flag=True: ({text}))",
                f"f(({text}) for {name} in seq)",
                f"({name}_value := ({text}))",
                f"(lambda: (yield ({text})))",
                f"(({text}) async for {name} in source)",
            ))
        yield f"bind-{seed}-{index}", text
