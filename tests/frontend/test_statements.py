"""Default input grammar. Run with python3 -I after scripts/build.sh."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from field_inventory import Witnesses
from statements.sources import PAIRED
from compound_cases import inventory as compounds
from import_cases import inventory as imports, BARRY, ANNOTATIONS
from pattern_cases import inventory as patterns
from definition_cases import inventory as definitions
from test_parser import ROOT, FAILURE, build_adapter, run, expand, compare, oracle
from test_eval_vm import run_vm
from test_modes import collect_nodes, check_modes, check_nodes, modes_vm


def inventory():
    # Reuse public inputs only. Generate fresh CPython observations from bytes.
    paired = dict(PAIRED)
    for name in """pass semicolon expression chain unpack tuple singleton group empty-list
                   empty-tuple store norm ann ann-value ann-group ann-attr ann-index aug-group
                   aug-attr aug-index delete delete-empty assert assert-msg raise raise-value
                   raise-cause global""".split():
        for mode in ("exec", "single"):
            yield mode, paired[name], False
    for text in ("", "# trivia", "é + 1\n", "é = 1\nβ = 2\n", "pass\npass\n", "a; b",
                 "(é) -> 结果", "x, *xs,", "return 1", "await f()", "a = 1", "x,"):
        for mode in ("exec", "single", "eval"):
            yield mode, text, False
    for op in "+ - * @ / // % ** << >> & | ^".split():
        for target in ("é", "(obj.a)", "f(x)[i:j]"):
            yield "exec", f"{target} {op}= (v, *rest)", False
    for text in (
        "x = yield x", "y: T = yield y", "z += yield from xs", "yield", "yield x, *xs,",
        "return", "return x, *xs", "break", "continue", "nonlocal x, é", "x; global x",
        "global x; x = 1; global x", "global x; x = 1", "lambda: x; global x",
        "[x:=i for i in s]; global x", "(x:=i); global x", "[x for x in s]; global s",
        "a, *[b, c] = d", "obj.__debug__ += 1", "del obj.__debug__", "a, (*b) = v",
        "del __debug__", "obj.__debug__ = 1", "__debug__ += 1", "f(x=1, x=2)",
        "x = lambda a,a: a", "*a, *b = xs", "a, [b, *c, *d] = xs", "*a = v", "x = *xs", "*a",
        "a = b, c = (1, 2)", "x = (yield 1)", "(x := 3)", "a = b = 1,",
        "f(x for x in y).z = a", "del f(x for x in y)[0]", "del a, (b, [c]),",
        "a = (\r\n  é # tail\r\n); 𐐀: T = 1", "a=v # type: int", "a = f'{é!r}'",
        "x = [a for a in xs if a]", "é = lambda x: (x + 1)", "assert (x := y), f'{x=}'",
        "a + b = 1", "del f()", "del *x", "del (a, *b)", "a,b: T", "[a]: T", "a,b += c",
        "f() = x", "x = f() = y", "x: T = y = 1", "x = ", "return a,,", "assert a,",
        "raise from e", "global a,", "nonlocal for", "a := b", "x = y := z", "pass;;",
        ";pass", "pass; ;x", " x=1", "a = yield from", "yield from x,", "a = 2; if x: pass",
    ):
        for mode in ("exec", "single"):
            yield mode, text, False
    for n in (255, 256):
        yield "exec", "a," * n + "*rest = xs", False
    yield "exec", "x = 1\n" * 100 + "del x\n", False
    yield "exec", "pass;" * 140 + "a =\n", False
    yield "exec", "if x: pass", False
    yield "exec", "def f(): pass", False
    yield "exec", "import x", False
    yield "exec", "type A = int", False
    yield "exec", "match x:\n case _: pass", False
    # Preserve previous IDs. Vary the grouped primary independently of its
    # trailers and contrast a group enclosing the complete target.
    for mode in ("exec", "single"):
        for base in ("x", "x.y", "x[i]", "(x)", "(x).y", "x + y", "f()", "x,", "[x]",
                     "x for x in xs", "x := y", "x.y()"):
            for tail in (".y", "[i]", "().a[0].b"):
                yield mode, f"({base}){tail}: T", False
        for text in (
            "((x).y): T", "((x)[i]): T = v", "(x)[i]: T = yield from z",
            "(x).y += 1", "(x)[i] = 1", "del (x).y", "(x).y; (x):T",
            "é = 1; (𐐀).y: T", "é = 1; ((𐐀).y): T", "(\n x\n).y: T",
            "(x):T;global x", "((x)):T;global x", "x:T;global x", "(x):T=v;global x",
            "(x):x;global x", "(x):T;global T", "(x):T;global x; x=1;global x",
            "(x):T;global x; x=1", "(__debug__):T", "(x.a):T;global x",
            "(x[i]):T;global i", "(x[i]):T;global x", "(K):T;global K",
        ):
            yield mode, text, False


def mutate(key, expected, actual):
    target = actual["fields"]["body"][1]["fields"]["targets"][0]
    changes = ((target["attributes"], "end_col_offset", 11),
               (target["fields"]["ctx"], "node", "Load"),
               (actual, "node", "Module"))
    reject_changes(key, expected, actual, changes)


def reject_changes(key, expected, actual, changes):
    for obj, field, wrong in changes:
        original = obj[field]
        obj[field] = wrong
        try:
            compare(key, expected, actual)
        except ValueError as e:
            suffix = ".length" if isinstance(wrong, list) else ""
            if not str(e).split(":")[0].endswith("." + field + suffix):
                raise
        else:
            raise ValueError(f"missed {field} mutation")
        obj[field] = original


def simple_cases():
    for i, (mode, text, deferred) in enumerate(inventory()):
        yield f"simple-{mode}-{i}", mode, text, deferred


def check(stage, adapter, cases, groups, names):
    path = stage / "statement.py"
    counts = Counter()
    seen = set()
    for key, mode, text, deferred, *initial in cases:
        flags = initial[0] if initial else 0
        if (mode, text, flags) in seen:
            raise ValueError(f"duplicate observation {key}")
        seen.add((mode, text, flags))
        raw = text.encode()
        path.write_bytes(raw)
        ref = oracle.case(key, raw, mode, flags)
        parsed = ref["ast"]["status"] == "accepted"
        compiled = ref["compile"]["status"] == "accepted"
        groups[mode, flags, parsed and not deferred, compiled and not deferred].append(raw)
        result = run(adapter, path, "input", mode, str(flags))
        if deferred or not parsed:
            if result != FAILURE or (deferred and not parsed):
                raise ValueError((key, text, result))
            counts["unsupported" if deferred else "refused"] += 1
            if deferred and not compiled:
                counts["unsupported_compile_only"] += 1
            continue
        status, out, err = result
        if status or err:
            raise ValueError((key, text, status, err))
        sample = json.loads(out, object_pairs_hook=oracle.unique)
        actual = expand(sample["tree"])
        compare(key, ref["ast"]["tree"], actual)
        collect_nodes(actual, names, key)
        if sample["valid_context"] is not compiled:
            raise ValueError((key, text, compiled))
        if compiled and initial:
            code = compile(raw, "<flags>", mode, flags, dont_inherit=True, optimize=0)
            expected = dict(barry=bool(code.co_flags & BARRY), annotations=bool(code.co_flags & ANNOTATIONS))
            if sample["tree"]["flags"] != expected:
                raise ValueError((key, text, expected, sample["tree"]["flags"]))
            counts["flags"] += 1
        counts["matched"] += 1
        if not compiled:
            counts["compile_only"] += 1
        if text == dict(PAIRED)["semicolon"] and mode == "single":
            mutate(key, ref["ast"]["tree"], actual)
            counts["controls"] += 3
        if key == "handler-star-both-single":
            node = actual["fields"]["body"][0]
            handler = node["fields"]["handlers"][0]
            reject_changes(key, ref["ast"]["tree"], actual, (
                (node, "node", "Try"),
                (handler["fields"], "name", "e"),
                (handler["attributes"], "end_col_offset", 23),
                (node["fields"], "finalbody", []),
            ))
            counts["controls"] += 4
        if key == "pattern-pattern-or-single":
            case = actual["fields"]["body"][0]["fields"]["cases"][0]["fields"]
            pattern = case["pattern"]
            seq, mapping = pattern["fields"]["patterns"]
            reject_changes(key, ref["ast"]["tree"], actual, (
                (case, "guard", None), (pattern, "node", "MatchSequence"),
                (seq["fields"]["patterns"][0]["fields"], "name", None),
                (mapping["fields"], "rest", "extra"),
                (pattern["attributes"], "end_col_offset", 1),
                (case["body"][0]["attributes"], "end_lineno", 1),
            ))
            counts["controls"] += 6
        if key == "pattern-class-pattern-exec":
            fields = actual["fields"]["body"][0]["fields"]["cases"][-1]["fields"]["pattern"]["fields"]
            reject_changes(key, ref["ast"]["tree"], actual, (
                (fields, "kwd_attrs", []), (fields, "kwd_patterns", []),
                (fields["cls"]["fields"], "attr", "Wrong"),
            ))
            counts["controls"] += 3
        if key == "import-relative-single":
            node = actual["fields"]["body"][0]
            fields = node["fields"]
            alias = fields["names"][0]
            reject_changes(key, ref["ast"]["tree"], actual, (
                (fields, "level", 1), (fields, "module", None),
                (alias["fields"], "name", "e"), (alias["fields"], "asname", None),
                (alias["attributes"], "end_col_offset", 1),
                (node["attributes"], "end_lineno", 2),
            ))
            counts["controls"] += 6
        if key == "stmt-decorated-single":
            definition = actual["fields"]["body"][0]
            fields = definition["fields"]
            arg = fields["args"]["fields"]["posonlyargs"][0]
            reject_changes(key, ref["ast"]["tree"], actual, (
                (definition["attributes"], "lineno", 1),
                (fields, "decorator_list", []),
                (arg["fields"], "annotation", None),
                (arg["attributes"], "end_col_offset", 1),
                (fields["type_params"][0]["fields"], "name", "Other"),
                (fields, "returns", None),
            ))
            counts["controls"] += 6
        if key == "stmt-alias-pair-exec":
            name = actual["fields"]["body"][0]["fields"]["name"]
            reject_changes(key, ref["ast"]["tree"], actual, (
                (name["fields"]["ctx"], "node", "Load"),
            ))
            counts["controls"] += 1
    return counts


def field_case():
    yield "field-combinations", "exec", "x = ({}, f'', f'{z[::-1]:>8}')", False


def cli_check(stage):
    path = stage / "statement.py"
    checked = 0
    for suffix in ("x=1", "pass", "x+=1", "a =", "return 1", "if x: pass",
                   "while x: break", "for a in b: pass", "try: pass\nexcept* E: pass",
                   "try: pass\nexcept: pass\nexcept E: pass", "if x:\n pass\nelse:",
                   "def f(): pass", "class C[T]: pass", "type A = int", "@d\ndef g(): pass",
                   "async def g(): await f()", "def f(x=1,y): pass", "def g(x,x): pass",
                   "import x", "from . import *", "from p import (x as y,)", "import a,",
                   "from __future__ import annotations", "from __future__ import barry_as_FLUFL; a<>b",
                   "match s:\n case _: pass", "match s:\n case [x,x]: pass",
                   "match s:\n case A(x=1,y): pass", "match s:\n case x if x: pass"):
        raw = "print(1)\n" + suffix
        path.write_text(raw)
        for args in (("-c", raw), (path,)):
            expected = FAILURE
            if suffix == "pass":
                expected = run(sys.executable, "-I", *args)
                if expected != (0, b"1\n", b""):
                    raise ValueError(expected)
            elif suffix in ("def f(x=1,y): pass", "import a,", "a =", "if x:\n pass\nelse:", "return 1", "def g(x,x): pass",
                          "try: pass\nexcept: pass\nexcept E: pass", "match s:\n case [x,x]: pass",
                          "match s:\n case A(x=1,y): pass",
                          "from __future__ import annotations", "from __future__ import barry_as_FLUFL; a<>b"):
                expected = run(sys.executable, "-I", *args)
                if expected[:2] != (1, b"") or expected == FAILURE:
                    raise ValueError(f"unexpected reference refusal for {suffix}")
            if run(ROOT / "build/coral", *args) != expected:
                raise ValueError(f"unexpected M0 output for {suffix}")
            checked += 1
    return checked


def vm(stage, groups):
    tests = ["namespace coral"]
    for (mode, flags, parsed, compiled), rows in groups.items():
        data = bytearray()
        offsets = [0]
        for row in rows:
            data.extend(row)
            offsets.append(len(data))
        initial = ("FutureFlags { barry: " + str(bool(flags & BARRY)).lower()
                   + ", annotations: " + str(bool(flags & ANNOTATIONS)).lower() + " }")
        call = f"parse_configured(source_bytes(raw)?, .{mode.title()}, {initial})"
        check = (f"let tree = {call}?\n        assert tree.valid_context() == {str(compiled).lower()}"
                 if parsed else f"assert (try {call}) is .Err(_)")
        tests.append(f'''
test "statement {mode} {flags} parse {parsed} compile {compiled}" {{
    let data = std.enc.hex_decode_vec("{data.hex()}")?
    let offsets: Vec<u64> = {offsets}
    for i in 0..{len(rows)} {{
        let raw = data[offsets[i]..offsets[i+1]]
        {check}
    }}
}}''')
    run_vm(stage, "\n".join(tests), len(groups))


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        stage = Path(folder)
        adapter = build_adapter(stage)
        groups = defaultdict(list)
        names = Witnesses()
        counts = dict(simple=check(stage, adapter, simple_cases(), groups, names),
                      compound=check(stage, adapter, compounds(), groups, names),
                      definitions=check(stage, adapter, definitions(), groups, names),
                      imports=check(stage, adapter, imports(), groups, names),
                      patterns=check(stage, adapter, patterns(), groups, names),
                      cli_checked=cli_check(stage))
        counts["modes"], rows = check_modes(stage, adapter, names, reject_changes)
        counts["asdl"] = check_nodes(names)
        # Extra native field combination, outside the existing VM groups.
        counts["field_case"] = check(stage, adapter, field_case(), defaultdict(list), names)
        counts["members"] = names.check()
        if sys.argv[1:] == ["--witnesses"]:
            print(json.dumps(names, sort_keys=True), file=sys.stderr)
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        vm(Path(folder), groups)
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        modes_vm(Path(folder), rows)
    counts["vm"] = sum(map(len, groups.values()))
    print(json.dumps(counts))
