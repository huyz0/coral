"""New ordinary alternatives in CPython v3.12.16, indexed by rule and line.

As in arm_cases, each row supplies an AST path from the sole statement,
expected value, positive, valid competitor and negative. The token spelling
and selected node together identify the arm. No incidental branch credit.
"""


def cases():
    # Unary signs bind differently on the two sides of exponentiation.
    yield from [
        ("factor/1", 799, "value.op", "UAdd", "+δ ** n", "δ ** +n", "+δ **"),
        ("factor/2", 800, "value.right.op", "USub", "base ** -index", "base ** ~index", "base ** -"),
        ("await_primary/1", 814, "body.0.value", "Await", "async def pull(): return await src.get()",
         "async def pull(): return src.get()", "await src.get()"),
        ("primary/2", 819, "value.args.0", "GeneratorExp", "consume(t for t in stream)",
         "consume([t for t in stream])", "consume(t for t in stream"),
        ("slices/1", 829, "value.slice", "Name", "axis[row]", "axis[row,]", "axis[row"),
        ("slices/2", 830, "value.slice", "Tuple", "plane[0, *axes]", "plane[0]", "plane[0, *axes"),
        ("slice/1", 833, "value.slice", "Slice", "image[lo:hi:-stride]",
         "image[-stride]", "image[lo:hi:-stride"),
        ("slice/2", 834, "value.slice", "NamedExpr", "index[pos := key]", "index[pos:]",
         "index[pos := key"),
        ("group/1", 849, "value.left", "BinOp", "(a+b)*c", "a+b*c", "(a+b"),
        ("atom/2", 838, "value.value", True, "flag = True", "flag = False", "flag = True and"),
        ("atom/3", 839, "value.value", False, "empty = False", "empty = True", "empty = False or"),
        ("atom/4", 840, "value.value", None, "sentinel = None", "sentinel = False", "sentinel = None is"),
        ("atom/6", 842, "value.value", 42, "mask = 0x2a", "mask = None", "mask = 0x2a |"),
        ("atom/7", 843, "value", "Tuple", "point = (lon, lat)", "point = [lon, lat]", "point = (lon, lat"),
        ("atom/8", 844, "value", "ListComp", "evens = [n for n in ns if n%2==0]",
         "evens = {n for n in ns if n%2==0}", "evens = [n for n in ns"),
        ("atom/9", 845, "value", "Set", "colors = {red}", "colors = [red]", "colors = {red"),
        ("atom/10", 846, "value", "Constant", "stub = ...", "stub = Ellipsis", "stub = ... +"),
        ("for_if_clauses/1", 963, "value", "ListComp", "[v for row in grid for v in row if v]",
         "[v, row]", "[v for row in grid for v in row"),
        ("double_starred_kvpair/1", 954, "value.keys.0", None, "{**base, 'π': v}",
         "{'base': base, 'π': v}", "{**base, 'π': v"),
        ("double_starred_kvpair/2", 955, "value.keys.0", "Call", "{key(): val}", "{**val}", "{key(): val"),
        ("kvpair/1", 957, "value", "Dict", "{idx: obj}",
         "{idx, obj}", "{idx: obj"),
        ("star_expressions/1", 683, "value.elts.length", 2, "parts = first, last",
         "parts = first,", "parts = first, last +"),
        ("star_expressions/2", 685, "value", "Tuple", "only = elem,", "only = elem", "only = elem, ("),
        ("star_expression/1", 689, "value.elts.0", "Starred", "joined = *left, right",
         "joined = left, right", "joined = *left, ("),
        ("star_named_expression/1", 695, "value.elts.1", "Starred", "[start, *suffix]",
         "[start, suffix]", "[start, *suffix"),
        ("star_named_expression/2", 696, "value.elts.0", "NamedExpr", "[limit := cap]",
         "[*cap]", "[limit := cap"),
        ("named_expression/1", 704, "test", "NamedExpr", "if entry := read(): pass",
         "if entry == read(): pass", "if entry := read()"),
        ("named_expression/3", 706, "test", "Compare", "if depth < maximum: pass",
         "if depth := maximum: pass", "if depth < maximum"),
    ]
    # args/1 starts with a non-keyword. Leading NAME '=' forces kwargs.
    # A ** cannot belong to kwarg_or_starred. Starting with ** skips
    # both earlier kwargs alternatives, even for later explicit keywords.
    for key, line, field, wanted, args, alt in (
        ("arguments/1", 992, "args.length", 2, "x, y,", ""),
        ("args/1", 996, "args.length", 1, "n:=size, axis=0", "n=size, axis=0"),
        ("args/2", 998, "args.length", 0, "key=value", "value, key=value"),
        ("kwargs/1", 1004, "keywords.1.arg", None, "item=v, *xs, **opts", "item=v, *xs, limit=n"),
        ("kwargs/2", 1005, "args.length", 1, "k=v, *more", "k=v, **more"),
        ("kwargs/3", 1006, "keywords.0.arg", None, "**options, level=3", "options=k, level=3"),
        ("starred_expression/2", 1010, "args.0", "Starred", "*items, stop=0", "items, stop=0"),
        ("kwarg_or_starred/2", 1015, "keywords.0.arg", "width", "width=w", "**w"),
        ("kwarg_or_starred/3", 1017, "args.0", "Starred", "size=s, *values", "values, size=s"),
        ("kwarg_or_double_starred/2", 1021, "keywords.1.arg", "mode", "**kw, mode=m", "**kw, **m"),
        ("kwarg_or_double_starred/3", 1023, "keywords.0.arg", None, "**params", "params=x"),
    ):
        call = "invoke("
        yield key, line, "value." + field, wanted, call + args + ")", call + alt + ")", call + args

    # Each augmented assignment has a different token and ASDL operator.
    for i, (op, kind) in enumerate((
        ("+", "Add"), ("-", "Sub"), ("*", "Mult"), ("@", "MatMult"), ("/", "Div"),
        ("%", "Mod"), ("&", "BitAnd"), ("|", "BitOr"), ("^", "BitXor"), ("<<", "LShift"),
        (">>", "RShift"), ("**", "Pow"), ("//", "FloorDiv"),
    ), 1):
        name = kind.lower() + "_acc "
        part = name + op + "="
        yield f"augassign/{i}", 159+i, "op", kind, part + " step", name + ("-= step" if i == 1 else "+= step"), part

    yield from targets()
    yield from statements()
    yield from definitions()
    yield from patterns()


def targets():
    # '=' selects star_targets. Compare the final Store node with each
    # intermediate Load receiver. An augmented target uses single_target.
    for key, line, path, tag, left, other in (
        ("star_targets/1", 1033, "", "Name", "row", "row,"),
        ("star_targets/2", 1034, "", "Tuple", "column, cell", "column"),
        ("star_targets_list_seq/1", 1037, "", "List", "[a, *rest]", "(a, *rest)"),
        ("star_targets_tuple_seq/1", 1040, "elts.length", 2, "(lo, hi)", "(lo,)"),
        ("star_targets_tuple_seq/2", 1041, "", "Tuple", "(cell,)", "(cell)"),
        ("star_target/1", 1044, "elts.1", "Starred", "key, *values", "key, values"),
        ("target_with_star_atom/1", 1049, "", "Attribute", "table.π", "table[π]"),
        ("target_with_star_atom/2", 1050, "", "Subscript", "grid[i, j]", "grid.item"),
        ("star_atom/1", 1054, "", "Name", "entry", "[entry]"),
        ("star_atom/2", 1055, "", "Name", "(wrapped)", "(wrapped,)"),
        ("star_atom/3", 1056, "", "Tuple", "(u, v)", "[u, v]"),
        ("star_atom/4", 1057, "", "List", "[x, y]", "(x, y)"),
        ("t_primary/1", 1069, "value", "Attribute", "ns.obj.field", "ns[obj].field"),
        ("t_primary/2", 1070, "value", "Subscript", "cache[id].stamp", "cache(id).stamp"),
        ("t_primary/3", 1071, "value.args.0", "GeneratorExp", "pick(t for t in bag).x", "pick(bag).x"),
        ("t_primary/4", 1073, "value", "Call", "factory(seed)[0]", "factory[seed][0]"),
    ):
        selector = "targets.0" + ("." + path if path else "")
        yield key, line, selector, tag, left + " = source", other + " = source", left + " ="

    for key, line, tag, lhs, alt in (
        ("single_target/1", 1060, "Attribute", "point.x", "point"),
        ("single_target/2", 1061, "Name", "score", "score.total"),
        ("single_target/3", 1062, "Name", "(balance)", "balance[i]"),
        ("single_subscript_attribute_target/1", 1065, "Attribute", "stats.total", "stats[total]"),
        ("single_subscript_attribute_target/2", 1066, "Subscript", "bins[k]", "bins.k"),
    ):
        yield key, line, "target", tag, lhs + " += delta", alt + " += delta", lhs + " +="

    for key, line, tag, lhs, alt in (
        ("del_target/1", 1088, "Attribute", "obj.attr", "obj[attr]"),
        ("del_target/2", 1089, "Subscript", "arr[lo:]", "arr.tail"),
        ("del_t_atom/1", 1093, "Name", "stale", "[stale]"),
        ("del_t_atom/2", 1094, "Name", "(old)", "(old,)"),
        ("del_t_atom/3", 1095, "Tuple", "(col,)", "(col)"),
        ("del_t_atom/4", 1096, "List", "[head, tail]", "(head, tail)"),
    ):
        yield key, line, "targets.0", tag, "del " + lhs, "del " + alt, "del " + lhs + ", ("


def statements():
    yield from [
        ("annotated_rhs/1", 157, "body.0.value", "Yield", "def send(): slot: T = yield item",
         "def send(): slot: T = item", "slot: T = yield item"),
        ("annotated_rhs/2", 157, "body.0.value", "Tuple", "def pack(): xs: T = a, b",
         "def pack(): xs: T = yield a", "def pack(): xs: T = a, ("),
        ("return_stmt/1", 175, "body.0", "Return", "def result(): return ok, data",
         "def result(): yield ok, data", "return ok, data"),
        ("raise_stmt/2", 179, "handlers.0.body.0.exc", None,
         "try: work()\nexcept: raise", "try: work()\nexcept: raise Failure()",
         "try: work()\nexcept: raise Failure("),
        ("global_stmt/1", 181, "body.0", "Global", "def change(): global a, b",
         "def change(): a, b = pair", "def change(): a = 0; global a"),
        ("nonlocal_stmt/1", 184, "body.1.body.0", "Nonlocal",
         "def outer():\n x=1\n def inner(): nonlocal x",
         "def outer():\n x=1\n def inner(): global x", "nonlocal missing"),
        ("del_stmt/1", 188, "", "Delete", "del stale_key, unused", "stale_key, unused", "del stale_key, ("),
        ("yield_stmt/1", 191, "body.0", "Expr", "def stream(): yield batch",
         "def stream(): return batch", "yield batch"),
        ("yield_expr/1", 679, "body.0.value", "YieldFrom", "def drain(): yield from feed",
         "def drain(): yield feed", "yield from feed"),
        ("yield_expr/2", 680, "body.0.value", "Yield", "def wait(): yield",
         "def wait(): yield from tasks", "yield token"),
        ("assert_stmt/1", 193, "", "Assert", "assert ready, reason", "ready, reason", "assert ready, ("),
        ("import_name/1", 203, "", "Import", "import pkg.engine as core", "from pkg import engine as core",
         "import pkg.engine as"),
        ("import_from_targets/1", 211, "names.length", 2, "from api import (one, two,)",
         "from api import one", "from api import (one, two,"),
        ("import_from_targets/2", 212, "names.0.name", "reader", "from io import reader as r",
         "from io import *", "from io import reader as"),
        ("import_from_targets/3", 213, "names.0.name", "*", "from pkg import *",
         "from pkg import value", "def local(): from pkg import *"),
        ("dotted_name/1", 228, "module", "alpha.beta", "from alpha.beta import helper",
         "from alpha import helper", "from alpha.beta import (helper"),
        ("elif_stmt/2", 364, "orelse.0.orelse.0", "If", "if a: pass\nelif b: pass\nelif c: pass",
         "if a: pass\nelif b: pass\nelse: pass", "if a: pass\nelif b: pass\nelif c"),
        ("elif_stmt/3", 366, "orelse.0.orelse.length", 0, "if warm: pass\nelif cold: pass",
         "if warm: pass\nelif cold: pass\nelif hot: pass", "if warm: pass\nelif cold"),
        ("else_block/2", 369, "orelse.0", "Pass", "if test_ok: go()\nelse: pass",
         "if test_ok: go()\nelif retry: pass", "if test_ok: go()\nelse"),
        ("with_stmt/2", 394, "items.length", 2, "with (a as x, b as y,): pass",
         "with a as x: pass", "with (a as x, b as y,"),
        ("with_stmt/4", 398, "body.0.items.length", 2, "async def use():\n async with (one as a, two,): pass",
         "async def use():\n async with one as a: pass", "async with (one as a, two,): pass"),
        ("with_item/1", 405, "items.0.optional_vars", "Tuple", "with pair as (x,y): pass",
         "with pair: pass", "with pair as (x,y)"),
        ("with_item/3", 407, "items.0.optional_vars", None, "with lock(): pass",
         "with lock() as held: pass", "with lock()"),
        ("except_block/2", 426, "handlers.0.type", "Tuple", "try: pass\nexcept (A,B) as exc: pass",
         "try: pass\nexcept: pass", "try: pass\nexcept (A,B"),
        ("except_block/3", 428, "handlers.0.type", None, "try: fire()\nexcept: stop()",
         "try: fire()\nexcept E: stop()", "try: fire()\nexcept"),
        ("except_star_block/2", 432, "", "TryStar", "try: pass\nexcept* Group as g: pass",
         "try: pass\nexcept Group as g: pass", "try: pass\nexcept* Group as g"),
        ("finally_block/2", 437, "finalbody.length", 1, "try: enter()\nfinally: leave()",
         "try: enter()\nexcept E: leave()", "try: enter()\nfinally"),
    ]


def definitions():
    # A slash, defaults to its left and the first parameter kind decide
    # the parameters arms in that order. For slash terminators, require
    # another argument after the comma so the AST changes too.
    for key, line, name, path, expected, params, alt in (
        ("parameters/1", 290, "sort", "posonlyargs.length", 1, "xs, /, key=None", "xs, key=None"),
        ("parameters/2", 292, "connect", "defaults.length", 1, "port=80, /, *, secure", "port, /, *, secure"),
        ("parameters/3", 294, "write", "args.length", 2, "data, mode=0", "data, /, mode=0"),
        ("parameters/4", 296, "open_log", "defaults.length", 2, "level=0, path='.'", "level, path='.'"),
        ("parameters/5", 297, "listen", "args.length", 0, "*, port", "port"),
        ("slash_no_default/1", 303, "scale", "args.length", 1, "v, /, amount", "v, /"),
        ("slash_no_default/2", 304, "reset", "kwonlyargs.length", 0, "obj, /", "obj, /, *, deep"),
        ("slash_with_default/1", 306, "range_of", "args.length", 1, "start=0, /, end=9", "start=0, /"),
        ("slash_with_default/2", 307, "choose", "args.length", 0, "a, b=None, /", "a, b=None, /, c=1"),
        ("star_etc/2", 311, "trace", "vararg.annotation", "Name", "*values: T", "*values: *T"),
        ("star_etc/3", 313, "concat", "vararg.annotation", "Starred", "*args: *Ts", "*args: Ts"),
        ("star_etc/4", 315, "save", "vararg", None, "*, force=False", "*flags, force=False"),
        ("star_etc/5", 317, "dispatch", "kwarg", "arg", "**routes", "*routes"),
        ("kwds/2", 321, "plan", "kwarg", "arg", "x, *, cost, **opts", "x, *, cost"),
        ("param_no_default_star_annotation/1", 340, "merge", "kwonlyargs.length", 1,
         "*parts: *Pack, key", "*parts: *Pack"),
        ("param_no_default_star_annotation/2", 341, "bundle", "kwarg", None,
         "*items: *tuple[*Ts]", "*items: *tuple[*Ts], **options"),
        ("param_with_default/1", 343, "fetch", "defaults.length", 2, "x=1, y=2", "x=1"),
        ("param_with_default/2", 344, "read", "kwonlyargs.length", 0, "limit=9", "limit=9, *, strict"),
        ("param_maybe_default/1", 346, "move", "kwonlyargs.length", 2, "*, x, y=1", "*, x"),
        ("param_maybe_default/2", 347, "render", "kwarg", None, "*args, width=4", "*args, width=4, **kw"),
        ("annotation/1", 350, "cast", "args.0.annotation", "Subscript", "π: list[int]", "π"),
        ("default/1", 352, "compute", "defaults.length", 1, "total=calc()", "total"),
    ):
        start = "def " + name + "("
        yield key, line, "args." + path, expected, start + params + "): pass", start + alt + "): pass", start + params

    # Lambda arguments terminate at a colon and have no annotations.
    for key, line, path, expected, params, alt, body in (
        ("lambda_parameters/1", 868, "posonlyargs.length", 1, "x, /, k", "x, k", "x*k"),
        ("lambda_parameters/2", 870, "defaults.length", 1, "n=1, /", "n, /", "n+1"),
        ("lambda_parameters/3", 872, "args.length", 1, "p, *xs", "p, /, *xs", "p(xs)"),
        ("lambda_parameters/4", 874, "defaults.length", 1, "v=None", "v", "v is None"),
        ("lambda_parameters/5", 875, "args.length", 0, "*, seed", "seed", "seed"),
        ("lambda_star_etc/2", 887, "vararg", "arg", "*rest, x", "*, x", "x"),
        ("lambda_star_etc/3", 889, "vararg", None, "*, x, y", "*a, x, y", "x-y"),
        ("lambda_star_etc/4", 891, "kwarg", "arg", "**kwargs", "*kwargs", "kwargs"),
    ):
        arm = "lambda " + params + ":"
        yield key, line, "value.args." + path, expected, arm + " " + body, "lambda " + alt + ": " + body, arm

    yield from [
        ("class_def_raw/2", 253, "", "ClassDef", "class Node(Base, metaclass=M): pass",
         "def Node(Base, metaclass=M): pass", "class Node(Base, metaclass=M"),
        ("decorators/1", 242, "decorator_list.length", 2, "@api.get('/')\n@memo\ndef entry(): pass",
         "def entry(): pass", "@api.get('/')\n@memo\ndef entry()"),
        ("type_params/1", 640, "type_params.length", 1, "class Stack[T]: pass",
         "class Stack: pass", "class Stack[T"),
        ("type_param_seq/1", 643, "type_params.length", 3,
         "type Binder[T, *Ts, **P,] = T", "type Binder = T", "type Binder[T, *Ts, **P,"),
        ("type_param_bound/1", 660, "type_params.0.bound", "BinOp",
         "def identity[T: A|B](arg: T): return arg", "def identity[T](arg: T): return arg",
         "def identity[T: A|B"),
    ]


def patterns():
    # Use the pattern position, not expression syntax. In particular,
    # mapping keys use literal_expr, and a bare '_' cannot capture.
    for key, line, path, expected, pattern, alt in (
        ("patterns/1", 460, "", "MatchSequence", "first, *others", "first"),
        ("patterns/2", 462, "", "MatchClass", "Item(token)", "token,"),
        ("pattern/1", 465, "", "MatchAs", "True as truth", "0"),
        ("pattern/2", 466, "", "MatchOr", "4 | 5", "4 | 5 as digit"),
        ("literal_pattern/1", 489, "value", "UnaryOp", "-42", "4-2j"),
        ("literal_pattern/3", 491, "value.value", "abc", "'a' 'bc'", "3"),
        ("literal_pattern/5", 493, "value", True, "True", "None"),
        ("literal_pattern/6", 494, "value", False, "False", "1"),
        ("complex_number/1", 506, "value.op", "Add", "-1+2j", "-1-2j"),
        ("complex_number/2", 508, "value.op", "Sub", "3-4j", "3+4j"),
        ("capture_pattern/1", 526, "pattern", None, "result", "2 as result"),
        ("wildcard_pattern/1", 533, "name", None, "_", "captured"),
        ("name_or_attr/1", 543, "cls", "Attribute", "mod.Node()", "Node()"),
        ("name_or_attr/2", 544, "cls", "Name", "Leaf(x)", "tree.Leaf(x)"),
        ("group_pattern/1", 547, "", "MatchOr", "(7 | 8)", "(7 | 8,)"),
        ("sequence_pattern/2", 551, "", "MatchSequence", "(left,right)", "Pair(left,right)"),
        ("star_pattern/2", 567, "patterns.0.name", None, "[*_, end]", "[*prefix, end]"),
        ("mapping_pattern/1", 571, "keys.length", 0, "{}", "{'q': x}"),
        ("mapping_pattern/2", 573, "rest", "rest", "{**rest}", "{'q': q}"),
        ("mapping_pattern/4", 581, "rest", None, "{'a': a, 'b': b}", "{'a': a, **b}"),
        ("literal_expr/1", 498, "keys.0", "UnaryOp", "{-8: z}", "{A.B: z}"),
        ("literal_expr/2", 499, "keys.0", "BinOp", "{2+4j: imag}", "{2: imag}"),
        ("literal_expr/3", 500, "keys.0.value", "id", "{'id': code}", "{3: code}"),
        ("class_pattern/1", 599, "patterns.length", 0, "Empty()", "Empty(x)"),
        ("class_pattern/2", 601, "patterns.length", 2, "Vec(x,y)", "Vec(x=x,y=y)"),
        ("class_pattern/3", 603, "kwd_attrs", ["height"], "Rect(height=h)", "Rect(h)"),
    ):
        prefix = "match record:\n case "
        selector = "cases.0.pattern" + ("." + path if path else "")
        yield key, line, selector, expected, prefix + pattern + ": pass", prefix + alt + ": pass", prefix + pattern

    yield "subject_expr/1", 448, "subject", "Tuple", "match a, b:\n case _: pass", "match a:\n case _: pass", "match a, b"
    yield "subject_expr/2", 450, "subject", "NamedExpr", "match tag := read():\n case _: pass", \
        "match tag, extra:\n case _: pass", "match tag := read()"
