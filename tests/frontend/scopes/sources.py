"""Authored exec inputs grouped by the first public API expected to reject."""


def inputs():
    for jump in ("break", "continue"):
        for name, body in (("function", "def inner():"), ("class", "class Inner:"),
                           ("async", "async def inner():")):
            yield f"{jump}-{name}", "compile", f"for item in items:\n    {body}\n        {jump}\n"
        yield f"{jump}-local", "accept", (
            f"for item in items:\n    def inner():\n        while item:\n            {jump}\n")
        yield f"{jump}-else", "compile", f"for item in items: pass\nelse: {jump}\n"
        yield f"{jump}-outer", "accept", (
            f"while ready:\n    for item in items: pass\n    else: {jump}\n")

    for directive in ("global", "nonlocal"):
        prefix = "def outer(count):\n    def inner"
        decl = f"        {directive} count\n"
        yield f"{directive}-update", "accept", prefix + "():\n" + decl + "        count += 1\n"
        yield f"{directive}-parameter", "symtable", prefix + "(count):\n" + decl
        for tag, prior in (("write", "count = 1"), ("annotation", "count: int"),
                           ("read", "π = count"), ("delete", "del count"),
                           ("capture", "match value:\n            case count: pass")):
            yield f"{directive}-{tag}", "symtable", prefix + "():\n        " + prior + "\n" + decl

    for name, source in (
        ("closure", "def café(π):\r\n    def 𐐀(x=π): return π + x\r\n    return 𐐀"),
        ("class-skip", "def outer(x):\n    class C:\n        x = 2\n        def m(self): return x, __class__\n"),
        ("late", "def outer():\n    def inner():\n        nonlocal n\n        n += 1\n    n = 0\n"),
        ("import", "def outer():\n    import a as alias\n    def f():\n        nonlocal alias\n        return alias\n"),
        ("annotation", "def outer():\n    n: int\n    def inner():\n        nonlocal n\n        return n\n"),
        ("normalized", "def f(K):\n    def g():\n        nonlocal K\n        return K\n"),
        ("starred", "def f(xs):\n    yield 1, *xs\n    return *xs, 2\n"),
        ("generator", "def f(xs): return (lambda: x for x in xs)\n"),
        ("inlined", "def f(xs): return [lambda: x for x in xs]\n"),
        ("shadow", "def f(x): return [x for x in x], x\n"),
        ("class-read", "class C:\n    xs = data\n    ys = [xs for item in xs]\n"),
        ("walrus-local", "def f(xs): return [last for x in xs if (last := x)], last\n"),
        ("walrus-module", "pairs = {x: (last := x) for x in xs}\n"),
        ("walrus-lambda", "class C:\n    ys = [(lambda: (n := x)) for x in xs]\n"),
        ("walrus-global", "def f(xs):\n    global n\n    return {(n := x) for x in xs}\n"),
        ("walrus-nonlocal", "def f(n):\n    def g(xs):\n        nonlocal n\n        return ((n := x) for x in xs)\n"),
        ("group-local", "try: pass\nexcept* E:\n    while flag: break\n"),
        ("await-local", "async def f(xs): return [await g(x) for x in xs]\n"),
    ):
        yield name, "accept", source

    for name, source in (
        ("both", "def outer(n):\n    def inner():\n        nonlocal n\n        global n\n"),
        ("class-binding", "class C:\n    n = 1\n    def m(self): nonlocal n\n"),
        ("global-barrier", "def f(n):\n    def g():\n        global n\n        def h(): nonlocal n\n"),
        ("normalized-duplicate", "def f(K, /, *K): pass\n"),
        ("normalized-global", "def f():\n    K = 1\n    global K\n"),
        ("walrus-class", "class C:\n    ys = [(n := x) for x in xs]\n"),
        ("walrus-iter", "def f(): return [x for x in (items := data)]\n"),
        ("walrus-later", "ys = [y for x in xs if (y := x) for y in data]\n"),
        ("walrus-nested", "ys = [[(x := y) for y in row] for x in xs]\n"),
        ("yield-comprehension", "def f(xs): return [(yield x) for x in xs]\n"),
        ("star-import", "def f():\n    from pkg import *\n"),
    ):
        yield name, "symtable", source

    for name, source in (
        ("class-return", "def f():\n    class C:\n        return 1\n"),
        ("async-nested", "async def f():\n    def g(): return await work()\n"),
        ("async-yield-from", "async def f(xs):\n    yield from xs\n"),
        ("group-jump", "while flag:\n    try: pass\n    except* E: continue\n"),
        ("duplicate-pattern", "match subject:\n    case (π, [π]): pass\n"),
    ):
        yield name, "compile", source

    yield "bad-decl", "ast", "def f():\n    nonlocal a.b\n"
    yield "bad-walrus", "ast", "ys = [(obj.attr := x) for x in xs]\n"
