"""Hand-authored UTF-8 inputs. Only fixed parser options vary within a family."""
import ast
import __future__


def cases():
    for name, source in {
        "empty": "() -> None",
        "one": "(é) -> 结果",
        "multi": "(list[é], str | bytes) -> tuple[é, ...]\r\n\r\n",
        "star": "(*A) -> R",
        "kwargs": "(**K) -> R",
        "both": "(*A, **K) -> R",
        "prefix-star": "(A, *B) -> R",
        "prefix-kwargs": "(A, **B) -> R",
        "full": "(é, *β, **γ) -> δ",
        "ellipsis": "(...) -> R",
        "lines": "(\r\n é,\r\n β\r\n) -> λ",
        "comma": "(A,) -> R",
        "bare": "(A, *) -> R",
        "after-star": "(*A, B) -> R",
        "reverse": "(**A, *B) -> R",
        "duplicate": "(*A, *B) -> R",
        "name": "(x: A) -> R",
        "slash": "(A, /) -> R",
        "arrow": "(é) R",
        "missing": "(é) ->",
        "extra": "(é) -> R\nx",
        "result-comma": "() -> A, B",
    }.items():
        yield f"func-{name}", source, "func_type", {}

    for mode in ("exec", "eval", "single"):
        yield f"entry-{mode}", "(é) -> 结果", mode, {}
        yield f"expr-{mode}", "é + 1\n", mode, {}
        yield f"lines-{mode}", "é = 1\nβ = 2\n", mode, {}

    for minor, name, source in (
        (5, "async", "async def f(): await g()"),
        (6, "fstring", "f'{é}'"),
        (6, "separator", "1_000"),
        (7, "reserved", "async = 1"),
        (8, "walrus", "(é := 1)"),
        (8, "posonly", "def f(é, /): pass"),
        (9, "decorator", "@a[0]\ndef f(): pass"),
        (10, "match", "match é:\n case _: pass"),
        (10, "with", "with (a as b, c as d): pass"),
        (11, "group", "try: pass\nexcept* E: pass"),
        (12, "alias", "type Pair[T] = tuple[T, T]"),
        (12, "params", "def f[T](x: T): pass"),
        (12, "reuse", 'f"{d["é"]}"'),
    ):
        for version in (minor - 1, minor):
            yield f"version-{name}-{version}", source, "exec", {"version": (3, version)}
    for name, version in (("int", 9), ("future", (3, 13)), ("major", (2, 7)),
                          ("negative", -1), ("wrong", "9")):
        yield f"version-{name}", "match é:\n case _: pass", "exec", {"version": version}

    for name, source in {
        "assign": "é = 1  # type: list[β]  \r\n",
        "ignore": "# type: ignore\r\né = 1 # type: ignore[attr-defined]\r\n",
        "near": "é = 1 # type: ignoreme",
        "case": "é = 1 # Type: int",
        "signature": "def f(é): # type: (β) -> γ\n pass",
        "suite": "def f(é):\n # type: (β) -> γ\n pass",
        "args": "def f(é, # type: β\n x # type: int\n): pass",
        "async": "async def f(): # type: () -> int\n pass",
        "for": "for é in xs: # type: β\n pass",
        "with": "with ctx as é: # type: β\n pass",
        "async-for": "async def f():\n async for é in xs: # type: β\n  pass",
        "async-with": "async def f():\n async with ctx as é: # type: β\n  pass",
        "duplicate": "def f(): # type: () -> int\n # type: () -> int\n pass",
        "annotation": "é: int = 1 # type: int",
        "orphan": "# type: int\n",
        "expr": "é # type: int",
        "aug": "é += 1 # type: int",
    }.items():
        for enabled in (False, True):
            yield f"comment-{name}-{int(enabled)}", source, "exec", {"comments": enabled}

    for name, mode, source, flag in (
        ("await", "eval", "await é()", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT),
        ("await-single", "single", "await é()\n", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT),
        ("async-for", "exec", "async for é in xs: pass", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT),
        ("sync", "exec", "def f(): await é()", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT),
        ("barry", "eval", "é <> 2", __future__.barry_as_FLUFL.compiler_flag),
        ("unequal", "eval", "é != 2", __future__.barry_as_FLUFL.compiler_flag),
        ("annotations", "exec", "é: β", __future__.annotations.compiler_flag),
        ("invalid", "exec", "pass", 1 << 29),
    ):
        for mask in (0, flag):
            yield f"flag-{name}-{int(bool(mask))}", source, mode, {"flags": mask}
    yield "combined", "é = await g() # type: β", "exec", {
        "comments": True, "flags": ast.PyCF_ALLOW_TOP_LEVEL_AWAIT, "version": (3, 12)}
