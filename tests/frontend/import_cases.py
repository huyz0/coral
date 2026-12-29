"""Source and initial flags only. Compile with the pinned oracle, never execute."""
import __future__
from modes.sources import cases
from statements.sources import FILES, PAIRED

BARRY = __future__.barry_as_FLUFL.compiler_flag
ANNOTATIONS = __future__.annotations.compiler_flag
FUTURE = "from __future__ import "


def sources():
    for name, text in PAIRED:
        if name in {"import", "from", "relative", "dots", "star", "future"}:
            yield name, text
    for i, text in enumerate((
        "import é . 𐐀 as K, type.match.case", "import __future__", "import x as x, x as x",
        "import a.\\\nb as c", "import match as case; import type as _", "import ｉｆ as 𝑥",
        "from ..... import *", "from ... . pkg.sub import é as β, y",
        "from ..m import (é as β, # tail\r\n 𐐀 as K,\r\n) # done",
        "from . import (a)", "from m import (a as b)", "from m import (a, b)",
        "from m import a as x, b as x", "from m import x; global x", "import x.y; global x",
        "import __debug__", "import __debug__ as ok", "import __debug__.x", "import x.__debug__",
        "import x.y as __debug__", "from m import __debug__ as ok", "from m import __debug__",
        "from __debug__ import a as __debug__", "from __debug__ import *",
        "if x: from p import *\n", "class C: from p import *\n", "async def f(): from . import *\n",
        "def f(): import x as y; global y\n", "def f(): import m; m: T\n",
        "def f():\n import x.y\n def g(): nonlocal x\n",
        "def f():\n import x.y\n def g(): nonlocal y\n",
        "def f():\n import a.b as c\n def g(): nonlocal a\n",
        "def f():\n def g(): nonlocal c\n from p import b as c\n",
        "def f():\n x=1\n def g(): import x; nonlocal x\n",
        "class C:\n def f():\n  import __x.y\n  def g(): nonlocal _C__x\n",
        "class C:\n def f():\n  from m import x as _C__x\n  def g(): nonlocal __x\n",
        "class C:\n import x as __y\n global _C__y\n",
        "import " + ", ".join(f"p{i}.q as x{i}" for i in range(100)),
        "from " + "." * 128 + " import a",
        "import", "import *", "import .x", "import a.", "import x..y", "import x as",
        "import a as b.c", "import (x)", "import a,", "import a,,b", "import a b", "import for",
        "from", "from import a", "from .", "from m import", "from m import a,",
        "from m import ()", "from m import (*)", "from m import *,", "from m import * as x",
        "from m import x, *", "from m import x.y", "from m import (x), y",
        "from m import ((x))", "from m import (x,,)", "from m import (x as,)",
        "from m import (if)", "from m import x as class", "from x. import a", "from x..y import a",
        "from ..m import (x", "from ... import .a", "from m import (x) as a",
    )):
        yield f"syntax-{i}", text
    for feature in __future__.all_feature_names:
        yield f"feature-{feature}", FUTURE + feature + " as enabled"
    for i, text in enumerate((
        "braces", "*", "unknown", "(annotations, division,)", "annotations as __debug__",
        "annotations, annotations", "annotations; global annotations", "annotations as a; global a",
        "division; " + FUTURE + "annotations", "annotations; pass; " + FUTURE + "division",
        "barry_as_FLUFL; a<>b", "barry_as_FLUFL; a!=b", "barry_as_FLUFL; a < > b",
        "barry_as_FLUFL; a<b<>c<=d", "barry_as_FLUFL as b; f'{x<>y}'",
        "division as barry_as_FLUFL; x<>y", "(annotations, barry_as_FLUFL,); x<>y",
        "annotations; x: T; global T", "annotations; x: (a:=1)", "annotations; x: await f()",
        "annotations; x: (yield 1)", "annotations; x: f(a=1,a=2)", "annotations; x: lambda a,a:a",
        "annotations; x: [(y:=i) for i in xs]", "annotations; x: [i for i in xs if (i:=1)]",
        "annotations; x: (lambda: (yield x))", "annotations; x: [i async for i in xs]",
    )):
        yield f"directive-{i}", FUTURE + text
    for i, prefix in enumerate((
        "'doc'; ", "('a' 'b'); ", "u'd'; ", "''; ", "b'd'; ", "f'd'; ", "'a'+'b'; ",
        "0; ", "pass; ", "import x; ", "'doc'; pass; ", "'a'; 'b'; ", "if x: ",
        "while x: ", "class C: ", "def f(): ", "if False: ", "# header\n", "x=1\n",
    )):
        yield f"placement-{i}", prefix + FUTURE + "annotations\n"
    for i, text in enumerate((
        "pass; " + FUTURE + "barry_as_FLUFL; x<>y", "a!=b; " + FUTURE + "barry_as_FLUFL; x<>y",
        "from .__future__ import annotations; x: (a:=1)", "from ..__future__ import nope",
        "from .__future__ import barry_as_FLUFL; x!=y", "from .__future__ import barry_as_FLUFL; x<>y",
        "from __future__.pkg import nope", "from pkg import barry_as_FLUFL; x<>y",
    )):
        yield f"relative-{i}", text


def inventory():
    for name, text in sources():
        for mode in ("exec", "single"):
            yield f"import-{name}-{mode}", mode, text, False, 0
    yield "import-file", "exec", dict(FILES)["future-file"], False, 0
    for i, body in enumerate((
        "def f(x: (y:=1)): pass", "def f(x: await x): pass", "def f(x: (yield 1)): pass",
        "def f(x: T) -> U: pass\nglobal T, U", "def f(x: f(a=1,a=2)): pass",
        "def f(x=f(a=1,a=2)): pass", "def f(): x: T; global T", "def f(): x: await g()",
        "async def f(): x: (yield 1)", "class C:\n def f[T](x: lambda: 1): pass",
        "class C:\n x: T\n global T", "class C:\n def f(self): x: (y:=1)",
        "def f[T: (a:=1)](): pass", "type X = (a:=1)", "x: T = f(a=1,a=2)",
        "class C: x: [y:=i for i in xs]", "class C: x: lambda: [y:=i for i in xs]",
        "def f[T](x: [y:=i for i in xs]): pass", "def f[T](): x: [y:=i for i in xs]",
        "class C:\n def f(x: [i for i in xs if (y:=1)]): pass",
        "class C:\n def f[T](x: [i for i in xs if (y:=1)]): pass",
        "def f():\n x: [y:=i for i in xs]\n global y",
        "def f():\n x: [y:=i for i in xs]\n def g(): nonlocal y",
        "def f():\n def g(x: [y:=i for i in xs]): pass\n global y",
        "pass\n" + FUTURE + "division", "if x:\n " + FUTURE + "annotations",
    )):
        yield f"postponed-{i}", "exec", FUTURE + "annotations\n" + body, False, 0
    for i, text in enumerate(("import m", "from x import *", FUTURE + "annotations")):
        yield f"import-eval-{i}", "eval", text, False, 0
    for name, text, mode, options in cases():
        if name.startswith(("flag-barry-", "flag-unequal-", "flag-annotations-")):
            yield name, mode, text, False, options["flags"]
    for mode in ("exec", "single"):
        for i, text in enumerate(("x: (a:=1)", "a<>b", "a!=b", "a<>b; x:T; global T")):
            for mask in (BARRY, ANNOTATIONS, BARRY | ANNOTATIONS):
                yield f"flags-{mode}-{i}-{mask}", mode, text, False, mask
