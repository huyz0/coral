"""Ordered rule/ordinal, pinned first line, selector, expected value,
source, competing source and rejection. Selectors start at the root.
The complete public token stream disambiguates punctuation erased in ASDL.
"""


def cases():
    # Root, layout and statement boundaries. Single accepts one logical
    # statement, including a semicolon list, and has its own compound rule.
    yield from (
        ("statements/1", 94, "body.length", 2, "u=21\nv=34", "u=v=21", "u=21\nv="),
        ("statement/1", 96, "body.0", "If", "if ready: submit()", "submit() if ready else wait()", "if ready"),
        ("statement/2", 96, "body.0", "Assert", "assert loaded", "if loaded: pass", "assert loaded,"),
        ("statement_newline/1", 99, "body.0", "While", "while queued: break\n", "queued=False\n", "while queued", "single"),
        ("statement_newline/2", 100, "body.0", "Assign", "active=1; active+=2\n", "if active: active+=2\n", "active=1; active+=", "single"),
        ("simple_stmts/1", 105, "body.length", 1, "ready_now=True\n", "ready_now=True; report()", "ready_now="),
        ("simple_stmts/2", 106, "body.length", 2, "alive=1; awake=2;\n", "alive=awake=1", "alive=1; awake="),
        ("block/1", 238, "body.0.body.0.lineno", 2, "if prepared:\n  prepare()", "if prepared: prepare()", "if prepared:\nprepare()"),
        ("block/2", 239, "body.0.body.0.lineno", 1, "while more: consume()", "while more:\n consume()", "while more:\nconsume()"),
        ("class_def/2", 249, "body.0.decorator_list.length", 0, "class Cursor: pass", "@frozen\nclass Cursor: pass", "class Cursor"),
        ("function_def/2", 264, "body.0.decorator_list.length", 0, "def emit(): pass", "@trace\ndef emit(): pass", "def emit()"),
    )
    for key, line, path, target, src, other, bad in (
        ("import_stmt/2", 197, "", "Import", "import pool", "from pool import new", "import pool."),
        ("import_stmt/3", 198, "", "ImportFrom", "from ui import Panel", "import ui.Panel", "from ui import (Panel"),
        ("import_from_as_names/1", 216, "names.length", 2, "from devices import (read, write)", "from devices import *", "from devices import (read, write"),
        ("import_from_as_name/1", 218, "names.0.asname", "item", "from m import payload as item", "from m import *", "from m import (payload as item"),
        ("dotted_as_names/1", 222, "names.length", 2, "import a.b, c.d", "from a import b", "import a.b, c."),
        ("dotted_as_name/1", 224, "names.0.asname", "leaf", "import tree.branch as leaf", "from tree import branch", "import tree.branch as"),
        ("dotted_name/2", 229, "names.0.name", "worker", "import worker", "import worker.job", "import worker."),
        ("params/2", 287, "args.args.length", 1, "def pack(x): pass", "def pack(): pass", "def pack(x"),
        ("param_no_default/1", 337, "args.args.length", 2, "def link(a,b): pass", "def link(a): pass", "def link(a,"),
        ("param_no_default/2", 338, "args.defaults.length", 0, "def lone(n): pass", "def lone(n=2): pass", "def lone(n"),
        ("param/1", 348, "args.args.0.annotation", "Name", "def typed(a:A): pass", "def typed(a): pass", "def typed(a:A"),
        ("param_star_annotation/1", 349, "args.vararg.annotation", "Starred", "def gather(*ts:*Ts): pass", "def gather(*ts:Ts): pass", "def gather(*ts:*Ts"),
        ("star_annotation/1", 351, "args.vararg.annotation", "Starred", "def stack(*xs:*tuple[int]): pass", "def stack(*xs:tuple[int]): pass", "def stack(*xs:*tuple[int]"),
    ):
        yield key, line, "body.0" + ("." + path if path else ""), target, src, other, bad
    yield from patterns()
    yield from expressions()
    yield from parameters()
    yield from targets()


def patterns():
    base = "body.0.cases.0.pattern"
    yield "match_stmt/1", 443, "body.0", "Match", "match state:\n case 0: reset()", "match = state", "match state"
    yield "case_block/2", 454, "body.0.cases.length", 2, "match item:\n case 2: pass\n case _: pass", \
        "match item:\n case 2: pass", "match item:\n case 2: pass\n case _"
    for i, (key, line, path, tag, pat, other) in enumerate((
        ("closed_pattern/1", 478, "", "MatchSingleton", "True", "Flag.on"),
        ("closed_pattern/2", 479, "name", "part", "part", "_"),
        ("closed_pattern/3", 480, "name", None, "_", "choice"),
        ("closed_pattern/4", 481, "value", "Attribute", "Kind.green", "14"),
        ("closed_pattern/5", 482, "", "MatchOr", "(0 | 1)", "(0, 1)"),
        ("closed_pattern/6", 483, "", "MatchSequence", "[_, h]", "H(h)"),
        ("closed_pattern/7", 484, "", "MatchMapping", "{'key': v}", "['key', v]"),
        ("closed_pattern/8", 485, "", "MatchClass", "Tree(x)", "[x]"),
        ("literal_expr/4", 501, "keys.0.value", None, "{None: val}", "{0: val}"),
        ("literal_expr/5", 502, "keys.0.value", True, "{True: bit}", "{False: bit}"),
        ("literal_expr/6", 503, "keys.0.value", False, "{False: flag}", "{True: flag}"),
        ("signed_number/1", 512, "value", "Constant", "123", "-123"),
        ("signed_number/2", 513, "value", "UnaryOp", "-6", "6"),
        ("signed_real_number/1", 516, "value.left", "Constant", "3+2j", "-3+2j"),
        ("signed_real_number/2", 517, "value.left", "UnaryOp", "-5-1j", "5-1j"),
        ("real_number/1", 520, "value", "BinOp", "7.5+2j", "7.5"),
        ("imaginary_number/1", 523, "value", "BinOp", "8-3j", "8"),
        ("pattern_capture_target/1", 529, "name", "bound", "2 as bound", "_"),
        ("attr/1", 539, "keys.0", "Attribute", "{Tag.red: x}", "{2: x}"),
        ("open_sequence_pattern/1", 554, "", "MatchSequence", "head, tail", "head"),
        ("maybe_sequence_pattern/1", 558, "patterns.length", 2, "[x, y,]", "[]"),
        ("maybe_star_pattern/1", 561, "patterns.0", "MatchStar", "[*lead, end]", "[lead, end]"),
        ("maybe_star_pattern/2", 562, "patterns.0", "MatchAs", "[start]", "[*start]"),
        ("items_pattern/1", 589, "keys.length", 2, "{0: a, 1: b}", "{**rest}"),
        ("key_value_pattern/1", 592, "keys.length", 1, "{'ok': True}", "{}"),
        ("double_star_pattern/1", 596, "rest", "rest", "{**rest}", "{}"),
        ("positional_patterns/1", 621, "patterns.length", 2, "Node(a,b)", "Node()"),
        ("keyword_patterns/1", 624, "kwd_patterns.length", 2, "Pair(x=a,y=b)", "Pair(a,b)"),
        ("keyword_pattern/1", 627, "kwd_attrs.length", 1, "Pixel(color=c)", "Pixel(c)"),
    )):
        prefix = f"match sample{i}:\n case "
        yield key, line, base + ("." + path if path else ""), tag, prefix+pat+": pass", prefix+other+": pass", prefix+pat


def expressions():
    # Eval uniquely enters expressions at its root. In exec a lone
    # comma instead belongs to star_expressions.
    yield from (
        ("expressions/1", 666, "body.elts.length", 2, "width, height", "width,", "width, height +", "eval"),
        ("expressions/2", 668, "body", "Tuple", "scale,", "scale", "scale,,", "eval"),
        ("expressions/3", 669, "body", "Attribute", "meta.value", "meta.value,", "meta.", "eval"),
        ("star_expressions/3", 686, "body.0.value", "Name", "shape = source", "shape = source,", "shape = source +"),
        ("star_expression/2", 690, "body.0.value.elts.0", "Name", "packet = part, more", "packet = *part, more", "packet = part,, more"),
        ("star_named_expressions/1", 692, "body.0.value.elts.length", 2, "[slot, *buffer]", "[]", "[slot, *buffer"),
        ("double_starred_kvpairs/1", 951, "body.0.value.values.length", 2, "{'k': p, **options}", "{}", "{'k': p, **options"),
    )
    for n, (symbol, tag) in enumerate((
        ("==", "Eq"), ("!=", "NotEq"), ("<=", "LtE"), ("<", "Lt"), (">=", "GtE"),
        (">", "Gt"), ("not in", "NotIn"), ("in", "In"), ("is not", "IsNot"), ("is", "Is"),
    ), 1):
        # The target is specifically the *second* pair after a fixed
        # prefix, disjoint from the one-comparison operator witnesses.
        prefix = f"origin{n} < middle "
        yield (f"compare_op_bitwise_or_pair/{n}", 738+n, "body.0.value.ops.1", tag,
               prefix+symbol+" end", prefix+("is" if n != 10 else "in")+" end", prefix+symbol)
    # Select only the outer operator. The positive consumes a single
    # operand of the immediately tighter precedence. The mutation adds
    # the operator at the named level. Never count an inferred child.
    for key, line, tag, pos, alt in (
        ("expression/4", 675, "BoolOp", "north or south", "north if enabled else south"),
        ("expression/5", 676, "Lambda", "lambda val: val", "val"),
        ("disjunction/2", 713, "And", "cold and wet", "cold or wet"),
        ("conjunction/2", 720, "UnaryOp", "not blocked", "blocked and free"),
        ("inversion/2", 724, "Compare", "red < blue", "not red < blue"),
        ("comparison/1", 730, "Compare", "left < pivot <= right", "left | pivot"),
        ("comparison/2", 736, "BinOp", "flags | mask", "flags == mask"),
        ("bitwise_or/2", 767, "BitXor", "alpha ^ beta", "alpha | beta"),
        ("bitwise_xor/2", 771, "BitAnd", "bits & keep", "bits ^ keep"),
        ("bitwise_and/2", 775, "LShift", "label << step", "label & step"),
        ("shift_expr/3", 780, "Add", "score + gain", "score >> gain"),
        ("sum/3", 788, "Mult", "area * count", "area - count"),
        ("term/6", 796, "UnaryOp", "-balance", "balance / cost"),
        ("factor/4", 802, "BinOp", "radius ** power", "-radius ** power"),
        ("power/2", 806, "Call", "readout()", "readout() ** index"),
        ("primary/5", 826, "Name", "record", "record.item"),
    ):
        path = "body.op" if tag in ("And", "BitXor", "BitAnd", "LShift", "Add", "Mult") else "body"
        yield key, line, path, tag, pos, alt, pos + " +", "eval"
    yield ("await_primary/2", 815, "body.0.body.0.value", "Call", "async def get(): return fetch()",
           "async def get(): return await fetch()", "async def get(): return fetch(")


def parameters():
    for key, line, path, tag, pos, other in (
        ("lambda_params/2", 861, "args.length", 1, "entry", ""),
        ("lambda_slash_no_default/1", 878, "args.length", 1, "key, /, data", "key, /"),
        ("lambda_slash_no_default/2", 879, "posonlyargs.length", 1, "mode, /", "mode"),
        ("lambda_slash_with_default/1", 882, "args.length", 1, "rate=1, /, count=2", "rate=1, /"),
        ("lambda_slash_with_default/2", 883, "defaults.length", 1, "maxval=3, /", "maxval, /"),
        ("lambda_kwds/2", 895, "kwarg", "arg", "**options", "*options"),
        ("lambda_param_no_default/1", 898, "args.length", 2, "src, dst", "src"),
        ("lambda_param_no_default/2", 899, "defaults.length", 0, "file", "file=None"),
        ("lambda_param_with_default/1", 901, "defaults.length", 2, "a=0,b=1", "a=0"),
        ("lambda_param_with_default/2", 902, "defaults.length", 1, "unit=5", "unit"),
        ("lambda_param_maybe_default/1", 904, "kwonlyargs.length", 2, "*, x, y=0", "*, x"),
        ("lambda_param_maybe_default/2", 905, "kwonlyargs.length", 1, "*a, flag=0", "*a"),
        ("lambda_param/1", 906, "args.length", 1, "node", "**node"),
    ):
        def lam(args):
            return f"lambda {args}: flag{line}"
        yield key, line, "body.args."+path, tag, lam(pos), lam(other), lam(pos).split(":")[0]+":", "eval"


def targets():
    yield from (
        ("star_target/2", 1046, "body.0.targets.0.elts.0", "Attribute", "a.tag, b = pair", "*a.tag, b = pair", "a.tag, b ="),
        ("target_with_star_atom/3", 1051, "body.0.targets.0", "List", "[value] = results", "sink.value = results", "[value] ="),
        ("t_primary/5", 1078, "body.0.targets.0.value", "Name", "leaf.x = number", "leaf.node.x = number", "leaf.x ="),
        ("t_lookahead/1", 1080, "body.0.targets.0.value", "Call", "get().key = item", "get[0].key = item", "get().key ="),
        ("t_lookahead/2", 1080, "body.0.targets.0.value", "Subscript", "items[idx].attr = z", "items().attr = z", "items[idx].attr ="),
        ("t_lookahead/3", 1080, "body.0.targets.0.value", "Attribute", "tree.path.flag = z", "tree[0].flag = z", "tree.path.flag ="),
        ("del_targets/1", 1085, "body.0.targets.length", 2, "del cache[k], key", "del (cache[k], key)", "del cache[k], key["),
        ("del_target/3", 1090, "body.0.targets.0", "List", "del [a,b]", "del store.a", "del [a,b"),
    )
    # FunctionType drops stars. Check original token records in addition
    # to changing the arity, which alone cannot identify the alternative.
    for n, (line, args, length, other) in enumerate((
        (1103, "A, *B, **C", 3, "A, B"), (1108, "A, *B", 2, "A"),
        (1109, "A, **B", 2, "**B"), (1110, "*A, **B", 2, "*A"),
        (1115, "*A", 1, "*A, **B"), (1116, "**A", 1, "A, **B"),
        (1117, "A,B,C", 3, "A,*B"),
    ), 1):
        yield (f"type_expressions/{n}", line, "argtypes.length", length,
               f"({args})->Result{n}", f"({other})->Result{n}", f"({args})->", "func_type")
