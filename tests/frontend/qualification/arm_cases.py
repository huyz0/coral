"""One source per selected top-level arm of CPython v3.12.16 python.gram.

Rows are (rule/ordinal, upstream line, path from Module.body[0], required
value, positive, competing valid form, invalid neighbor). An AST type is
identified by its class name. No credit for the competing or invalid forms.
"""


def cases():
    # The syntax plus the outer ASDL operator distinguishes alternatives,
    # including the two-token comparisons. No fallback chain is inferred.
    for key, line, op, tag, alt in (
        ("sum/1", 786, "+", "Add", "-"), ("sum/2", 787, "-", "Sub", "*"),
        ("term/1", 791, "*", "Mult", "+"), ("term/2", 792, "/", "Div", "//"),
        ("term/3", 793, "//", "FloorDiv", "/"), ("term/4", 794, "%", "Mod", "@"),
        ("term/5", 795, "@", "MatMult", "%"), ("power/1", 805, "**", "Pow", "*"),
        ("shift_expr/1", 778, "<<", "LShift", ">>"),
        ("shift_expr/2", 779, ">>", "RShift", "<<"),
        ("bitwise_and/1", 774, "&", "BitAnd", "|"),
        ("bitwise_xor/1", 770, "^", "BitXor", "&"),
        ("bitwise_or/1", 766, "|", "BitOr", "^"),
        ("disjunction/1", 709, "or", "Or", "and"),
        ("conjunction/1", 716, "and", "And", "or"),
        ("eq_bitwise_or/1", 750, "==", "Eq", "!="),
        ("noteq_bitwise_or/1", 752, "!=", "NotEq", "=="),
        ("lte_bitwise_or/1", 753, "<=", "LtE", "<"),
        ("lt_bitwise_or/1", 754, "<", "Lt", "<="),
        ("gte_bitwise_or/1", 755, ">=", "GtE", ">"),
        ("gt_bitwise_or/1", 756, ">", "Gt", ">="),
        ("notin_bitwise_or/1", 757, "not in", "NotIn", "in"),
        ("in_bitwise_or/1", 758, "in", "In", "not in"),
        ("isnot_bitwise_or/1", 759, "is not", "IsNot", "is"),
        ("is_bitwise_or/1", 760, "is", "Is", "is not"),
    ):
        path = "value.ops.0" if 750 <= line <= 760 else "value.op"
        left = "δ" + tag.lower() + " "
        yield key, line, path, tag, left + op + " rhs", left + alt + " rhs", left + op

    yield from [
        ("factor/3", 801, "value.op", "Invert", "~mask", "-mask", "~"),
        ("inversion/1", 723, "value.op", "Not", "not ready", "+ready", "not"),
        ("expression/3", 674, "value", "IfExp", "a if flag else b", "a or b", "a if flag else"),
        ("lambdef/1", 856, "value", "Lambda", "lambda π: π.real", "π.imag", "lambda π:"),
        ("assignment_expression/1", 699, "value", "NamedExpr", "(size := n)", "(size == n)", "(size := )"),
        ("primary/1", 818, "value", "Attribute", "π.real", "π[0]", "π."),
        ("primary/3", 820, "value", "Call", "run(α, option=True)", "run[α]", "run(α, option=True"),
        ("primary/4", 825, "value", "Subscript", "data[1:stop:2]", "data.stop", "data[1:stop:2"),
        ("list/1", 932, "value", "List", "[first, *tail]", "(first, *tail)", "[first, *tail"),
        ("tuple/1", 935, "value", "Tuple", "(é,)", "(é)", "(é,"),
        ("set/1", 938, "value", "Set", "{red, blue}", "[red, blue]", "{red, blue"),
        ("dict/1", 944, "value", "Dict", "{key: val, **extra}", "{key, val}", "{key: val, **extra"),
        ("listcomp/1", 973, "value", "ListComp", "[x for x in seq if x]", "[x]", "[x for x in seq if x"),
        ("setcomp/1", 977, "value", "SetComp", "{k for k in keys}", "{k}", "{k for k in keys"),
        ("genexp/1", 981, "value", "GeneratorExp", "(y for y in ys)", "(y,)", "(y for y in ys"),
        ("dictcomp/1", 985, "value", "DictComp", "{i:v for i,v in pairs}", "{i:v}", "{i:v for i,v in pairs"),
        ("for_if_clause/1", 966, "value.generators.0.is_async", 1,
         "(n async for n in feed)", "(n for n in feed)", "(n async for n in feed"),
        ("for_if_clause/2", 968, "value.generators.0.is_async", 0,
         "(row for row in rows if ok)", "(row async for row in rows if ok)", "(row for row in rows if ok"),
        ("assignment/1", 141, "simple", 1, "key: K = v", "(key): K = v", "key: K ="),
        ("assignment/2", 148, "simple", 0, "obj.x: int", "x: int", "obj.x:"),
        ("assignment/3", 151, "", "Assign", "a = b = c", "a == b == c", "a = b ="),
        ("assignment/4", 153, "", "AugAssign", "count += 1", "count = 1", "count +="),
        ("import_from/1", 206, "module", "tools", "from .tools import read", "from . import read", "from .tools import (read"),
        ("import_from/2", 208, "module", None, "from ... import base", "from ...pkg import base", "from ... import (base"),
        ("raise_stmt/1", 178, "cause", "Name", "raise err from ctx", "raise", "raise err from"),
        ("if_stmt/2", 359, "orelse.0", "If", "if x: pass\nelif y: pass", "if x: pass\nelse: pass", "if x: pass\nelif y"),
        ("if_stmt/3", 361, "orelse.0", "Pass", "if test: pass\nelse: pass", "if test: pass\nelif ok: pass", "if test"),
        ("while_stmt/2", 376, "", "While", "while more: break", "if more: pass", "while more"),
        ("for_stmt/2", 383, "", "For", "for k in d: continue", "while d: continue", "for k in d"),
        ("for_stmt/3", 385, "body.0", "AsyncFor", "async def f():\n async for x in xs: pass",
         "async def f():\n for x in xs: pass", "async for x in xs: pass"),
        ("with_stmt/3", 396, "", "With", "with lock as gate: pass", "if lock: pass", "with lock as gate"),
        ("with_stmt/5", 400, "body.0", "AsyncWith", "async def g():\n async with pool: pass",
         "async def g():\n with pool: pass", "async with pool: pass"),
        ("try_stmt/2", 414, "handlers", [], "try: work()\nfinally: done()", "try: work()\nexcept: pass", "try: work()"),
        ("try_stmt/3", 415, "handlers.length", 1, "try: run()\nexcept E as e: pass",
         "try: run()\nfinally: pass", "try: run()\nexcept E as e"),
        ("try_stmt/4", 416, "", "TryStar", "try: step()\nexcept* OSError: pass",
         "try: step()\nexcept OSError: pass", "try: step()\nexcept* OSError"),
        ("class_def/1", 248, "decorator_list.length", 1, "@register\nclass Widget: pass", "class Widget: pass", "@register\nclass Widget"),
        ("function_def/1", 263, "decorator_list.length", 1, "@cached\ndef fetch(): pass", "def fetch(): pass", "@cached\ndef fetch()"),
        ("function_def_raw/2", 268, "", "FunctionDef", "def total(x: T=1) -> T: return x",
         "async def total(x: T=1) -> T: return x", "def total(x: T=1) -> T"),
        ("function_def_raw/3", 272, "", "AsyncFunctionDef", "async def nextval(): return 2",
         "def nextval(): return 2", "async def nextval()"),
        ("type_alias/1", 633, "", "TypeAlias", "type Pair = tuple[int, int]", "Pair = tuple[int, int]", "type Pair ="),
        ("type_param/1", 646, "type_params.0", "TypeVar", "class Box[T: Bound]: pass", "class Box[*T]: pass", "class Box[T: Bound"),
        ("type_param/3", 652, "type_params.0", "TypeVarTuple", "type Pack[*Ts] = tuple[*Ts]",
         "type Pack[Ts] = tuple[Ts]", "type Pack[*Ts"),
        ("type_param/5", 658, "type_params.0", "ParamSpec", "def wrap[**P](): pass", "def wrap[P](): pass", "def wrap[**P"),
    ]

    # Embed each pattern in its own match statement. A missing case colon
    # is the invalid neighbor. A distinct pattern changes the target field.
    for key, line, path, tag, pattern, other in (
        ("as_pattern/1", 469, "pattern.pattern", "MatchClass", "C() as obj", "obj"),
        ("or_pattern/1", 474, "pattern", "MatchOr", "1 | 2", "1"),
        ("literal_pattern/2", 490, "pattern.value", "BinOp", "2+3j", "2"),
        ("literal_pattern/4", 492, "pattern.value", None, "None", "False"),
        ("value_pattern/1", 536, "pattern", "MatchValue", "Color.RED", "Color()"),
        ("sequence_pattern/1", 550, "pattern", "MatchSequence", "[a, b]", "Pair(a, b)"),
        ("star_pattern/1", 565, "pattern.patterns.1.name", "rest", "[head, *rest]", "[head, *_]"),
        ("mapping_pattern/3", 575, "pattern.rest", "extras", "{'id': i, **extras}", "{'id': i}"),
        ("class_pattern/4", 610, "pattern.kwd_attrs", ["y"], "Point(x, y=z)", "Point(x, z)"),
        ("guard/1", 457, "guard", "Call", "value if test(value)", "value"),
    ):
        prefix = "match subject:\n case "
        yield key, line, "cases.0." + path, tag, prefix + pattern + ": pass", prefix + other + ": pass", prefix + pattern
