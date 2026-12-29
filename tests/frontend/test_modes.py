"""Check front-end entry points against live pinned CPython. Never execute code objects."""
import ast
from collections import Counter
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from modes.sources import cases
from statements.sources import TYPE_COMMENTS
from test_parser import run, oracle, compare, expand, FAILURE
from test_eval_vm import run_vm
from test_ast import inventory as schema_count


def inventory():
    yield from cases()
    for key, text in TYPE_COMMENTS:
        yield key, text, "exec", {"comments": True}
    # Exercise concrete ASDL variants otherwise seen only in expression tests.
    yield "operators", "not (a == b > c >= d in e not in f is not g) and +x or ~y", "exec", {}
    yield "displays", "x = {1, 2}; y = {x: 1}", "exec", {}
    for i, source in enumerate((
        "(A,*B,**K) -> R", "(*A,) -> R", "(**A,) -> R", "(A,*B,) -> R",
        "((a:=b), lambda: 0) -> await T", "(list[𐐀], *β, **K) -> R # tail",
        "(# note\n A,\n *B) -> R", "() -> (A,B)", "(*) -> R", "(A, *, **B) -> R",
    )):
        yield f"function-type-{i}", source, "func_type", {}
    for i, source in enumerate((
        "# type: ignore", " #type:ignore[β]\nx = 1 #type: ignore_",
        "x=1 #type:ignore1", "x=1 #type:ignoreπ", "x=1 #type:ignore!",
        "x=1 #type:", "x=1 # type : T", "x=y=1 #type:\tT  ", "x=1; #type:T",
        "x = 1, #type:T", "x = yield #type:T", "x = '#type:T'", "x = (1 #type: ignore\n)",
        "x = (\n # type: ignore\n 1)", "x=1 #type:T\n#type:X\n",
        "def f(a=1, # type: a\n *args, # type: b\n **kw # type: c\n): pass",
        "def f(x:A # type: β\n): pass", "def f(*, # type: T\n x): pass",
        "def f(x, /, # type: T\n y): pass", "def f(x # type: T\n ,y):pass",
        "def f(x, # type: T\n /, y=1, # type: U\n *, z #type: V\n): pass",
        "def f():\n # ordinary\n # type: () -> β\n pass", "def f():\n #type: ignore\n pass",
        "with (a as b): # type:T\n pass", "with (a,b): # type:T\n pass",
        "if x: # type:T\n pass", "for x in y:\n #type: T\n pass",
        ("pass\n" * 150) + "é = 1 #type: T\n#type: ignore[a]\n",
    )):
        yield f"typed-{i}", source, "exec", {"comments": True}
    # Backslash joins preserve whether code preceded the comment.
    # NL inside parentheses and backslashes in comments are controls.
    for i, (prefix, tail) in enumerate((
        ("π=1 ", ""), ("if π:\n pass ", ""), ("π=(1 ", ")"),
        ("π=(1\n", ")"), ("π=1\n", ""), ("# note" + chr(92) + "\n", ""),
    )):
        for joins in (1, 2):
            for j, (newline, margin, ending) in enumerate((
                ("\n", "", "\n"), ("\r\n", "\t", "\r\n"), ("\n", "  ", ""),
            )):
                source = prefix + (chr(92) + newline) * joins + margin + "# type: ignore[β]"
                source += newline + tail if tail else ending
                yield f"join-{i}-{joins}-{j}", source, "exec", {"comments": True}
    for mode in ("exec", "single", "eval"):
        for i, source in enumerate(("é = 1 # type: T", "1 # type: ignore", "1 # type: T")):
            yield f"typed-{mode}-{i}", source, mode, {"comments": True}
    for minor, source in ((5, "a @ b"), (5, "a @= b"), (6, "x:T"), (7, "await=1"),
                          (6, "async def f(): return [x async for x in y]"),
                          (7, "await x"), (7, "async with x: pass"), (8, "lambda a, /: a"),
                          (12, "class C[T]: pass"), (12, "async def f[T](): pass")):
        for v in (minor-1, minor):
            yield f"minor-{v}-{source[:7]}", source, "exec", {"version": v}
    for i, source in enumerate((
        "pass", "await f()", "async with cm: pass", "[x async for x in a]", "(x async for x in a)",
        "(await x for x in y)", "(x for x in await it)", "def f(x=await y): pass",
        "class C: await f()", "async def f(): await g()", "lambda: await f()",
        "return 1", "yield 1", "if False: await g()", "def f():\n async for x in xs: pass",
    )):
        for flags in (0, ast.PyCF_ALLOW_TOP_LEVEL_AWAIT):
            yield f"top-{i}-{flags}", source, "exec", {"flags": flags}
    # The last AST position can precede the last logical line. Keep
    # inline suites, indented suites and simple roots separate at EOF.
    for i, suite in enumerate(("if x:\n pass", "def f():\n π=1",
                               "match x:\n case _: pass", "if x: pass")):
        for j, suffix in enumerate((
            " \\\n # ok", " \\\n # type: ignore[β]", " \\\n\\\n\t#type:ignore",
            "\n# ordinary", "\n# type: ignore", "\n#type:ignore\n ",
            " \\\n# type: ignore\n", "\n#type:ignore\n", "\n\\\n #type:ignore",
        )):
            for mask in (0, 512, 4096, 4608):
                source = suite + suffix
                if j in (2, 4, 6):
                    source = source.replace("\n", "\r\n")
                yield f"eof-{i}-{j}-{mask}", source, "single", {
                    "flags": mask & 512, "comments": bool(mask & 4096)}
    for i, source in enumerate((
        "pass\n# type: T", "pass\n\\\n# type: ignore", "pass\n# tail\\\n  ",
        "if x:\n pass\n\f", "if x: pass\n\f ", "if x:\n pass\n#type:ignoreme",
        "if x:\n if y:\n  pass \\\n #ok", "if x:\n" + " pass\n"*128 + " pass \\\n #ok",
    )):
        yield f"end-{i}", source, "single", {"comments": i != 7}
    for flags in (512, 16384, 512 | 16384):
        for i, source in enumerate(("if x:\n pass", "if x:\n pass\n", "x = 1", "if x:", "(")):
            yield f"single-{i}-{flags}", source, "single", {"flags": flags}
    # The same suffix has different end-marker rules in each root.
    for mode, head in (("eval", "é"), ("func_type", "(A)->É"),
                       ("single", "é"), ("exec", "é")):
        for i, tail in enumerate((
            " ", "\n ", "\n\t", "\n \f", "\n\f ", "\n \n", "\n # ok  ",
            "\n#type: ignore\n\t", "\n \\\n\f", "\n\\\n\f", " \\\n  ",
            "\n \\\n #type: ignore", "\n \\\n  \n", "\n  x=1",
        )):
            for j, newline in enumerate(("\n", "\r\n") if "\n" in tail else ("\n",)):
                for comments in (False, True):
                    source = head + tail.replace("\n", newline)
                    yield f"margin-{mode}-{i}-{j}-{int(comments)}", source, mode, {
                        "comments": comments}
    for bit in (4, *range(17, 25)):
        yield f"future-bit-{bit}", "pass", "exec", {"flags": 1 << bit}
    yield "combined-bits", "é = await g() #type:T\né<>b", "exec", {
        "flags": 8192 | 4194304 | 16777216, "comments": True}


def collect_nodes(value, names, key):
    if isinstance(value, list):
        for item in value:
            collect_nodes(item, names, key)
    elif isinstance(value, dict) and "node" in value:
        names.setdefault(value["node"], key)
        if hasattr(names, "record"):
            names.record(value, key)
        for item in value["fields"].values():
            collect_nodes(item, names, key)


def check_modes(stage, adapter, names, reject_changes):
    result = Counter()
    rows = []
    path = stage / "mode.py"
    for key, source, mode, options in inventory():
        raw = source.encode()
        path.write_bytes(raw)
        version = options.get("version")
        comments = options.get("comments", False)
        flags = options.get("flags", 0) | (ast.PyCF_TYPE_COMMENTS if comments else 0)
        result["inputs"] += 1
        # The adapter takes an unsigned minor. Invalid Python argument types
        # and tuple major validation are separate API work.
        if isinstance(version, str) or (isinstance(version, tuple) and version[0] != 3):
            try:
                ast.parse(source, key, mode, feature_version=version)
            except (TypeError if isinstance(version, str) else ValueError):
                result["unsupported"] += 1
                continue
            raise ValueError(f"{key}: unexpected wrapper acceptance")
        minor = version[1] if isinstance(version, tuple) else version
        minor = 12 if minor is None or minor == -1 else minor
        for lane in ("parse", "ast", "code"):
            mask = flags
            if lane == "parse":
                mask = ast.PyCF_TYPE_COMMENTS if comments else 0
            if lane != "code":
                mask |= ast.PyCF_ONLY_AST
            try:
                if lane == "parse":
                    reference = ast.parse(source, key, mode, type_comments=comments, feature_version=version)
                else:
                    reference = compile(source, key, mode, mask, dont_inherit=True,
                                        optimize=0, _feature_version=minor)
            except (SyntaxError, ValueError):
                reference = None
            expected = reference
            if lane == "code":
                try:
                    expected = (None if mode == "func_type" else
                                compile(source, key, mode, mask | ast.PyCF_ONLY_AST,
                                        dont_inherit=True, optimize=0))
                except (SyntaxError, ValueError):
                    expected = None
            parsed = expected is not None
            accepted = reference is not None
            code_flags = reference.co_flags if lane == "code" and accepted else 0
            observed = run(adapter, path, "frontend", mode, str(minor), str(mask))
            rows.append((raw, mode, minor, mask, parsed, accepted, code_flags))
            if not parsed:
                if observed != FAILURE or accepted:
                    raise ValueError((key, lane, source, "expected refusal", observed[0], observed[2]))
                result["refused"] += 1
                continue
            if observed[0] or observed[2]:
                raise ValueError((key, lane, source, "unexpected refusal", observed[0], observed[2]))
            sample = json.loads(observed[1], object_pairs_hook=oracle.unique)
            actual = expand(sample["tree"])
            tree = oracle.tree(expected)
            compare(key, tree, actual)
            collect_nodes(actual, names, key)
            if sample["valid"] is not accepted or (accepted and sample["code_flags"] != code_flags):
                raise ValueError((key, lane, source, accepted, code_flags, sample["valid"], sample["code_flags"]))
            result[lane] += 1
            if lane == "code" and not accepted:
                result["compile_only"] += 1
            if lane == "ast":
                f = actual["fields"]
                changes = []
                if key == "func-full":
                    changes = [(f, "argtypes", []), (f["returns"]["attributes"], "col_offset", 0)]
                if key == "margin-eval-3-0-0":
                    changes = [(f["body"]["attributes"], "end_col_offset", 1)]
                if key == "margin-func_type-6-1-1":
                    changes = [(f["returns"]["attributes"], "end_lineno", 2)]
                if key == "eof-0-1-4096":
                    changes = [(f["body"][0]["attributes"], "end_lineno", 3)]
                if key == "join-0-1-0":
                    changes = [(f["type_ignores"][0]["fields"], "tag", "[β]\n")]
                if key == "comment-ignore-1":
                    changes = [(f["type_ignores"][0]["fields"], "tag", ""),
                               (f["type_ignores"][1]["fields"], "lineno", 1)]
                if key == "comment-assign-1":
                    changes = [(f["body"][0]["fields"], "type_comment", None),
                               (f["body"][0]["attributes"], "end_col_offset", 1)]
                if key == "comment-args-1":
                    arg = f["body"][0]["fields"]["args"]["fields"]["args"][0]
                    changes = [(arg["fields"], "type_comment", None), (arg["attributes"], "end_col_offset", 1)]
                reject_changes(key, tree, actual, changes)
                result["controls"] += len(changes)
    result["vm"] = len(rows)
    return result, rows


def check_nodes(names):
    import _ast
    classes = {c for c in vars(_ast).values() if isinstance(c, type)
               and issubclass(c, ast.AST) and c != ast.AST}
    concrete = {c.__name__ for c in classes - {b for c in classes for b in c.__bases__}}
    names = set(names)
    if names != concrete or len(names) != schema_count():
        raise ValueError(f"ASDL witness mismatch {names ^ concrete}")
    return len(names)


def modes_vm(stage, rows):
    tests = ["namespace coral"]
    for start in range(0, len(rows), 80):
        data = bytearray()
        specs = []
        for raw, mode, minor, mask, parsed, accepted, flags in rows[start:start+80]:
            entry = ("exec", "single", "eval", "func_type").index(mode)
            specs.extend((len(data), len(data)+len(raw), entry, minor, mask, int(parsed), int(accepted), flags))
            data.extend(raw)
        tests.append(f'''
test "mode requests {start}" {{
    let data = std.enc.hex_decode_vec("{data.hex()}")?
    let spec: Vec<u64> = {specs}
    let modes: Vec<InputMode> = [.Exec, .Single, .Eval, .FuncType]
    for i in 0..{len(specs)//8} {{
        let j = i*8
        let raw = data[spec[j]..spec[j+1]]
        let sample = try frontend(source_bytes(raw)?, modes[spec[j+2]], spec[j+3], spec[j+4])
        if spec[j+5] == 0 {{ assert sample is .Err(_) }}
        else {{
            let .Ok(item) = sample else {{ assert false; return }}
            assert item.valid == (spec[j+6] == 1)
            if item.valid {{ assert item.code_flags == spec[j+7] }}
        }}
    }}
}}''')
    run_vm(stage, "\n".join(tests), len(tests)-1)
