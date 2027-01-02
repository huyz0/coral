"""Pinned source invariants and native/VM controls. See m1-12-reachability.md."""
import ast
from collections import Counter
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import token
import tokenize

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arms
import further
import schema_constructed
from probe import ROOT, digest, oracle, require

PINS = {
    "Grammar/python.gram": "efc77bdaffa4816c7e98e44396679d97d19a3a357b61d20790806317343fa7e6",
    "Parser/Python.asdl": "ecc26bc2818ebddec685f96663c811de8915beaa74a7cb1ace6eea3920679ac7",
    "Parser/action_helpers.c": "9f9cd9de26babcc2010e5c036fe478d60101c6d0e4b75db7d15d856da640f2d0",
    "Parser/pegen.c": "628251cf177ac65cd8691aa0e4af74a8b20a7383c02c268583663ac682607850",
    "Python/Python-ast.c": "07983b321fa333242448efc0eb9990f64823532a4a95b01eccf672f69c8c3b4e",
    "Parser/tokenizer.c": "e117204de801af981ac78d9ce24edb006a0c115766a46064d095f84d11466d21",
    "Parser/token.c": "25a836c09de121d6bc79d48a9681a93491086fd9f48c48d0f4f768c05631a67a",
    "Python/Python-tokenize.c": "95b99404fda67bfe086b966b1ea247011239ddb137d6ea132cfce3647a593133",
    "Lib/tokenize.py": "026f566ac63e60d69c8185a3880831b657accc5eac984fadf271fc99a5e5825d",
    "Lib/token.py": "1a4d994ce9744f4bfe2d964fc24d112a1e76796a08c2e45a2d73c82a8587f922",
}


def controls():
    yield "async def f(x: 'T') -> T:\n    await x\n    async for y in z: pass\n    async with x: pass\n"
    yield "match value:\n    case 1 | 2: pass\n    case [a, *b]: pass\n    case C(x=_) as c: pass\n    case {'x': True}: pass\n"
    yield "type Vector[T, *Ts, **P] = list[T]\nclass C: pass\n"
    yield "x = 1 # type: int\n# type: ignore\n\nif x: pass\nwhile y: break\nfor z in k: continue\n"
    yield "def f():\n    global x\n    y = 1\n    def g():\n        nonlocal y\n        return lambda: y\n"
    yield "import a\nfrom a import b\nfrom . import c\nwith x: del y\n"
    yield "try: pass\nexcept E: raise\ntry: pass\nexcept* E: pass\n"
    yield "def g():\n    yield x\n    yield from y\nassert x and not y\n"
    yield "a.b[0:] = {x: ~y, z: (1,)}; ...\nx += 1\ny: T = (z := f'v={x!r}')\n"
    yield "s = {x}\nt = [*a] if b else f(a=1)\n"
    for fmt in ("[x]", "{x}", "(x)", "{x:x}"):
        yield fmt[:-1] + " for x in y" + fmt[-1] + "\n"
    for op in "+ - * ** / // % @ & | ^ << >> < > <= >= == !=".split():
        yield f"x {op} y\n"
        if op in "+ - * ** / // % @ & | ^ << >>".split():
            yield f"x {op}= y\n"


def exercise(allowed, targets):
    trees, records, observed, labels, names = [], [], set(), set(), set()
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as tmp:
        stage = Path(tmp)
        exe = arms.build_adapter(stage)
        path = stage / "case.py"
        for text in controls():
            raw = text.encode()
            compile(raw, "case.py", "exec", dont_inherit=True)
            tree = compile(raw, "case.py", "exec", ast.PyCF_ONLY_AST, dont_inherit=True)
            trees.append((raw, arms.verified_wire(exe, path, raw, oracle.tree(tree), None)))
            wire, _ = further.token_wire(exe, path, raw)
            records.append((raw, wire))
            for row in json.loads(wire):
                labels.update((row["kind"], row["exact"]))
                if row["kind"] == row["exact"] == "NAME":
                    names.add(row["text"])
            for node in ast.walk(tree):
                for field in node._fields + node._attributes:
                    key = type(node).__name__, field
                    if key in targets:
                        value = getattr(node, field)
                        require(type(value) is int if targets[key] == "absent" else
                                isinstance(value, list) and value, key)
                        observed.add(key)
    require(len(records) == len({raw for raw, _ in records}) == 46, "control drift")
    require(labels == allowed, labels ^ allowed)
    require({"_", "match", "case", "type", "async", "await"} <= names, names)
    # The interactive root is specific to single mode.
    single = compile(b"pass\n", "case.py", "single", ast.PyCF_ONLY_AST, dont_inherit=True)
    require(isinstance(single, ast.Interactive) and len(single.body) == 1 and
            targets.keys() - observed == {("Interactive", "body")}, targets.keys() - observed)
    vm = further.vm([], trees, records)
    require(vm["trees"] == vm["token_streams"] == len(trees), vm)
    return dict(streams=len(records), tokens=sum(len(json.loads(r)) for _, r in records),
                labels=len(labels), exec_opposites=len(observed), single_oracle=1, vm=vm)


def boxed(cp, code):
    import asdl

    require("return PyLong_FromLong(b);" in code.split("static PyObject* ast2obj_int(", 1)[1]
            .split("}", 1)[0], "integer conversion")
    states = set()
    for definition in asdl.parse(str(cp / "Parser/Python.asdl")).dfns:
        group = definition.value
        for cls in getattr(group, "types", [group]):
            tag = getattr(cls, "name", definition.name)
            for field in cls.fields + group.attributes:
                if field.type != "int" or not field.opt:
                    continue
                name = field.name
                body = code.split(f"\nast2obj_{definition.name}(", 1)[1].split("\n}", 1)[0]
                path = name if field in group.attributes else f"v.{tag}.{name}"
                require(f"value = ast2obj_int(state, vstate, o->{path});" in body and
                        f"PyObject_SetAttr(result, state->{name}, value)" in body, (tag, name))
                states.add((tag, name))
    require(Counter(field for _, field in states) ==
            {"level": 1, "end_lineno": 59, "end_col_offset": 59}, states)
    return states


def arguments(text):
    # The relevant constructor arguments in this grammar contain no string
    # literals with embedded commas. Nested calls and casts are common.
    depth, start = 0, 0
    for i, char in enumerate(text):
        if char in ",)" and depth == 0:
            yield text[start:i].strip()
            if char == ")":
                return
            start = i + 1
        depth += (char == "(") - (char == ")")
    raise ValueError(text)


def nonempty(rules, keys, sources):
    from pegen.grammar import Gather, NameLeaf, Repeat1

    def lower(item):
        if isinstance(item, (Gather, Repeat1)):
            return 1
        require(isinstance(item, NameLeaf), ("no lower bound", item))
        # Only successful first-pass reductions construct accepted trees.
        return min(result(alt) for alt in rules[item.value].rhs.alts
                   if str(alt.items[0].item) not in
                   {"invalid_import_from_targets", "invalid_block", "$"})

    def result(alt):
        action = alt.action or ""
        if "_PyPegen_singleton_seq" in action:
            return 1
        if "_PyPegen_seq_flatten" in action:
            plus = alt.items[0].item
            require(isinstance(plus, Repeat1), plus)
            return lower(plus.node)
        if not action:
            return lower(alt.items[0].item)
        return lower(next(i.item for i in alt.items if i.name == action))

    parser = sources["Parser/pegen.c"]
    require("return NULL;" in parser.split("_PyPegen_interactive_exit(", 1)[1].split("\n}", 1)[0],
            "EOF must produce no root")
    require("reset_parser_state_for_error_pass(p);\n        _PyPegen_parse(p);" in parser,
            "diagnostic retry result must be discarded")
    helpers = sources["Parser/action_helpers.c"]
    require("_PyAST_ImportFrom(module, names, level," in helpers, "future import")
    for tag in ("ClassDef", "AsyncFunctionDef", "FunctionDef"):
        require(f"->v.{tag}.body, decorators," in helpers, tag)
    for function in ("map_names_to_ids", "get_cmpops", "get_exprs"):
        body = helpers.split(f"_PyPegen_{function}(", 1)[1].split("\n}", 1)[0]
        require("len = asdl_seq_LEN(seq);" in body and "_seq_new(len, p->arena)" in body and
                "asdl_seq_SET(new_seq, i," in body, function)
    counts = Counter()
    for rule in rules.values():
        for alt in rule.rhs.alts:
            action = (alt.action or "").replace("_PyPegen_checked_future_import ( p ,",
                                                "_PyAST_ImportFrom (")
            bindings = {i.name: i.item for i in alt.items if i.name}
            for tag, field in sorted(keys):
                call = "_PyAST_" + tag + " ("
                if call not in action:
                    continue
                index = getattr(ast, tag)._fields.index(field)
                arg = list(arguments(action.split(call, 1)[1]))[index]
                # The pinned helpers map one output per input, except
                # seq_insert_in_front which adds the leading operand.
                helper = re.search(r"_PyPegen_(\w+) \( p , (?:a , )?(\w+) \)", arg)
                extra = 0
                if helper:
                    name, arg = helper.groups()
                    require(name in {"map_names_to_ids", "get_cmpops", "get_exprs",
                                     "seq_insert_in_front"}, name)
                    extra = int(name == "seq_insert_in_front")
                require(lower(bindings[arg]) + extra >= 1, (tag, field, action))
                counts[tag, field] += 1
    require(counts.keys() == keys and len(keys) == 33, counts)
    # Audit the constructor census independently of the top-level walk.
    for tag in {tag for tag, _ in keys}:
        count = sources["Grammar/python.gram"].count(f"_PyAST_{tag}(")
        count += int(tag == "ImportFrom")
        require(all(n == count for (name, _), n in counts.items() if name == tag), tag)
    return sum(counts.values())


def shadows(cp, rules):
    import shadow

    def pattern(rule, n=1):
        return [str(i.item) for i in rules[rule].rhs.alts[n - 1].items]

    require(pattern("arguments", 1)[0] == "args" and
            pattern("arguments", 2) == ["invalid_arguments"] and
            pattern("args", 2) == ["kwargs"] and
            pattern("kwargs")[0] == "','.kwarg_or_starred+" and
            pattern("kwarg_or_starred") == ["invalid_kwarg"], "keyword order")
    require(pattern("invalid_kwarg", 2) == pattern("invalid_arguments", 3) ==
            ["NAME", "'='", "expression", "for_if_clauses"], "keyword prefix")
    field = "invalid_replacement_field"
    require(pattern("fstring_replacement_field", 2) == [field], field)
    first = pattern("fstring_replacement_field")
    prefix = first[:3] + ["['!' NAME]"]
    require(first[3:] == ["fstring_conversion?", "fstring_full_format_spec?", "'}'"] and
            pattern("fstring_conversion") == ['"!"', "NAME"] and
            pattern("fstring_full_format_spec") == ["':'", "fstring_format_spec*"], first)
    require(pattern(field, 9) == prefix + ["!(':' | '}')"] and
            pattern(field, 10) == prefix + pattern("fstring_full_format_spec") + ["!'}'"] and
            pattern(field, 11) == prefix + ["!'}'"], "field guards")
    # Fresh competitor controls. Retain both the matched and the losing
    # actions for each source, even when the exception text is identical.
    keywords = [f"fn(k={x} {clause} for j in js if j)"
                for x in ("i", "i+j", "(i,j)", "g(i)")
                for clause in ("for i in items", "async for i in items")]
    fields = ["f'{item" + debug + conv + ":>6}' +"
              for debug in ("", "=") for conv in ("", "!s", "!r", "!a")]
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as tmp:
        exe = shadow.build(Path(tmp), cp)
        for sources, mode, earlier, later in (
            (keywords, "keyword", shadow.KEYWORD, shadow.ARGUMENT),
            (fields, "field", shadow.FIELD, shadow.MISSING_CLOSE),
        ):
            normal = shadow.run(exe, cp, sources, "normal")
            isolated = shadow.run(exe, cp, sources, mode)
            for text in sources:
                message, hits = normal[text]
                require(earlier in hits and later not in hits and
                        message == shadow.oracle_message(text) != "valid", (text, normal[text]))
                isolated_message, events = isolated[text]
                skip = earlier.replace("1:", "skip:")
                require(earlier not in events and events.count(later) == 1 and
                        events.index(skip) < events.index(later) and
                        isolated_message == (message if mode == "keyword" else shadow.CLOSE_MSG),
                        (text, isolated[text]))
    return dict(ordinary=len(keywords + fields), target_hits=0,
                isolated_keyword=len(keywords), isolated_field=len(fields))


def public_labels(sources):
    lexer = sources["Parser/tokenizer.c"]
    iterator = sources["Python/Python-tokenize.c"]
    require("tok->type_comments = 0;" in lexer and "type_comments" not in iterator and
            "self->tok->tok_extra_tokens = 1;" in iterator and
            "extra_tokens=True" in sources["Lib/tokenize.py"], "tokenizer flags")
    require("if (type == ERRORTOKEN)" in iterator and
            "else if (type == ASYNC || type == AWAIT)" in iterator, "iterator mapping")
    # Start with direct emissions and the three punctuation lookup tables.
    # Dynamic errors yield ERRORTOKEN. Type comments have a separate macro
    # under tok->type_comments, which remains off for this public iterator.
    emissions = set(re.findall(r"return MAKE_TOKEN\(\s*(\w+)", lexer))
    direct = {name for name in emissions if name.isupper()}
    require(emissions - direct == {"syntaxerror", "indenterror", "syntaxerror_known_range",
                                   "_PyToken_OneChar", "current_token", "tok"}, emissions)
    require(set(re.findall(r"return MAKE_TYPE_COMMENT_TOKEN\(\s*(\w+)", lexer)) ==
            {"TYPE_IGNORE", "TYPE_COMMENT"}, "comment gates")
    operators = set(re.findall(r"return ([A-Z_]+);", sources["Parser/token.c"]))
    exact = {token.tok_name[x] for x in token.EXACT_TOKEN_TYPES.values()}
    require(operators == exact | {"OP"} and len(exact) == 48, operators ^ exact)
    removed = {"ERRORTOKEN", "ASYNC", "AWAIT"}
    require(removed <= direct, direct)
    allowed = (direct - removed) | {"ENCODING", "OP", "NAME"} | exact
    universe = set(token.tok_name.values())
    require(len(universe) == 70 and allowed <= universe and universe - allowed ==
            removed | {"NT_OFFSET", "N_TOKENS", "SOFT_KEYWORD", "TYPE_IGNORE", "TYPE_COMMENT"},
            universe ^ allowed)
    for raw in (b'"', b'(', b'\x00', b"'x", b'\\ '):
        try:
            for row in tokenize.tokenize(io.BytesIO(raw).readline):
                require({token.tok_name[row.type], token.tok_name[row.exact_type]} <= allowed, row)
        except tokenize.TokenError:
            continue
        raise ValueError(raw)
    return allowed


def main():
    oracle.reference()
    cp = Path(sys.argv[1]).resolve()
    sources = {}
    for path, sha in PINS.items():
        raw = (cp / path).read_bytes()
        require(digest(raw) == sha, path)
        sources[path] = raw.decode()
    sys.path[:0] = [str(cp / "Parser"), str(cp / "Tools/peg_generator")]
    from pegen.build import build_parser

    rules = build_parser(str(cp / "Grammar/python.gram"))[0].rules
    require(len(rules) == 244 and sum(len(r.rhs.alts) for r in rules.values()) == 587,
            "grammar inventory")
    targets = {(tag, member): state for (tag, _, member), state in schema_constructed.targets().items()}
    integers = boxed(cp, sources["Python/Python-ast.c"])
    require(integers == {key for key, state in targets.items() if state == "absent"}, integers)
    lists = {key for key, state in targets.items() if state == "empty"}
    bindings = nonempty(rules, lists, sources)
    report = dict(integer_states=len(integers), sequence_states=len(lists), bindings=bindings,
                  shadows=shadows(cp, rules), controls=exercise(public_labels(sources), targets),
                  added_source_witnesses=0)
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
