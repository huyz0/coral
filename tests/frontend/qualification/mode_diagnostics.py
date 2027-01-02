"""Compare decoded mode diagnostics with an isolated CPython 3.12.16 oracle."""
import ast
from collections import Counter
import copy
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
from types import FunctionType

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe import HERE, ROOT, oracle, require
from test_eval_vm import run_vm
import test_modes

ADAPTER = HERE.parent / "mode_diagnostics_adapter.blood"
MODES = ("exec", "single", "eval", "func_type")


def matrix():
    for key, text, mode, options in test_modes.inventory():
        version = options.get("version")
        comments = ast.PyCF_TYPE_COMMENTS if options.get("comments") else 0
        wrapper = isinstance(version, str) or isinstance(version, tuple) and version[0] != 3
        yield "wrapper" if wrapper else "parse", key, text, mode, version, comments | ast.PyCF_ONLY_AST
        if not wrapper:
            flags = comments | options.get("flags", 0)
            minor = version[1] if isinstance(version, tuple) else version
            yield "ast", key, text, mode, minor, flags | ast.PyCF_ONLY_AST
            yield "code", key, text, mode, minor, flags


def extra():
    bits = (-(2**31)-1, -(2**31), -2, -1, 0, 3, 12, 13, 2**31-1, 2**31)
    for n in bits:
        for version in (n, (3, n)):
            yield "parse", "selector", "match x:\n case _: pass", "exec", version, 1024
        for flags in (0, 1024):
            yield "compile", "selector", "pass", "exec", n, flags
        for mode in MODES:
            text = {"func_type": "(A)->B", "eval": "x"}.get(mode, "pass")
            yield "compile", "signed", text, mode, None, n
    for major in (-1, 0, 2, 4, 42):
        yield "parse", "major", "!", "exec", (major, 12), 1024
    for version in ("", "12", "3.12"):
        yield "parse", "string", "!", "exec", version, 1024
    for bit in range(31):
        for mode in ("exec", "func_type"):
            yield "compile", "flag", "pass" if mode == "exec" else "() -> str", mode, None, 1 << bit
    for minor, text in (
        (5, "a @ b + 2"), (5, "async def f(): await g() + b"), (5, "x @= a"),
        (6, "a.b: int"), (6, "n = 12_34"), (6, "async def g(): return [i async for i in a if i]"),
        (8, "def f(x, /, y: int): pass"), (8, "if (x:=g()): pass"),
        (10, "match x:\n case _: pass\n"), (11, "try: pass\nexcept* ValueError: pass"),
        (12, "type T = int"), (12, "def f[T: list[int]](): pass"),
    ):
        for n in (minor-1, minor):
            yield "parse", "feature", text, "exec", n, 1024
    for head in ("if x", "for x in y", "while x", "with x", "class C", "async for x in y",
                 "async with x", "def f()"):
        yield "parse", "typed", head + ":\n # type: T\n pass", "exec", None, 5120
    for text in ("(", "x +", "if ok:", "if ok:\n pass", "if ok:\n pass\n", "pass", ")"):
        for mask in (0, 512, 16384, 16896):
            yield "compile", "single", text, "single", None, mask


def boundaries():
    # Retain the full follow-up grid, including all comparator failures.
    for text, minor in (
        ("a @ b", 4), ("a @ b * c", 4), ("z:T=1", 5), ("x = 1_2", 5), ("f'{x}'", 5),
        ("lambda x, /: x", 7), ("f(x:=1)", 7), ("x:=1", 7), ("async def f(): pass", 4),
        ("async def f():\n pass", 4), ("async def f():\n pass\npass", 4),
        ("def f[T](): pass", 11), ("type A = int", 11), ("match x:\n case _: pass", 9),
        ("match x:\n case _: pass\npass", 9), ("try: pass\nexcept* E: pass", 10),
    ):
        for suffix in ("", "\n"):
            for mode in ("exec", "single", "eval"):
                yield "parse", "feature", text + suffix, mode, minor, 1024
    for text in ("", "(", "a = (", "a = ", "x +", "x +\n", "x yz", "x 2", "x 2\n",
                 "return", "if x:", "if x:\n", "if x:\n pass", "if x: pass", "if x: pass\n",
                 "x = #foo", "x=\x00", "1__2"):
        for mode in ("single", "exec", "eval"):
            for flags in (16384, 16896):
                yield "compile", "incomplete", text, mode, None, flags
    for minor, text in ((4, "async def g(): pass\nawait = 3"),
                        (5, "z: T = a, b"), (7, "[u:=j for j in rows]"),
                        (7, "if flag:=check(): pass"), (10, "try: pass\nexcept* E: pass\nvalue=3")):
        yield "parse", "lookahead", text, "exec", minor, 1024
    for text in ("", " ", "\r\n", "\n\t", "  # β", "# note\n", "\f", "\n\n", "\n # end"):
        for mode in MODES:
            for flags in (0, 1024):
                yield "compile", "empty", text, mode, None, flags


def settings():
    for opt in (-(2**31)-1, -2, -1, 0, 1, 2, 3, 2**31):
        for mode in MODES:
            for flags in (0, 1024, 1 << 30):
                text = {"func_type": "(T)->R", "eval": "x"}.get(mode, "assert x")
                yield "compile", "opt", text, mode, None, flags, opt, 1, 0
    for caller in (0, 16, 512, 1024, 8192, 33423360, *(1 << n for n in range(17, 25))):
        for ignore in (0, 1):
            for text, flags in (("x: T", 0), ("a <> b", 0), ("a != b", 1024),
                                ("a <> b", 4194304), ("x: T", 16777216)):
                yield "compile", "inherit", text, "exec", None, flags, 0, ignore, caller


def oracle_compile(text, key, mode, flags, ignore, optimize, version):
    # Only this fixed helper executes. Its result is never called.
    return compile(text, key, mode, flags, dont_inherit=ignore, optimize=optimize,
                   _feature_version=-1 if version is None else version)


def reference(lane, key, text, mode, version, flags, *config):
    try:
        if lane in ("parse", "wrapper"):
            ast.parse(text, key, mode, type_comments=bool(flags & 4096), feature_version=version)
        else:
            opt, ignore, caller = config or (0, 1, 0)
            fn = oracle_compile
            if caller:
                # Give a trusted compile-only caller real frame flags.
                code = fn.__code__.replace(co_flags=fn.__code__.co_flags | caller)
                fn = FunctionType(code, globals())
            result = fn(text, key, mode, flags, ignore, opt, version)
            if config:
                return getattr(result, "co_flags", 0)
    except (SyntaxError, TypeError, ValueError, OverflowError) as exc:
        error = dict(category=type(exc).__name__, args=list(exc.args), status="rejected")
        if isinstance(exc, SyntaxError):
            for field in ("msg", "filename", "lineno", "offset", "text", "end_lineno",
                          "end_offset", "print_file_and_line"):
                error[field] = getattr(exc, field)
        else:
            error["msg"] = str(exc)
        return json.loads(json.dumps(error))
    return None


def specification(mode, version, flags):
    if isinstance(version, tuple):
        tag, (major, minor) = 2, version
    elif isinstance(version, int):
        tag, major, minor = 1, 0, version
    else:
        tag, major, minor = (3 if isinstance(version, str) else 0), 0, 0
    return MODES.index(mode), tag, major, minor, flags


def native(stage):
    for name in ("package.blood", "workspace.blood"):
        shutil.copy(ROOT / name, stage)
    shutil.copytree(ROOT / "src", stage / "src", ignore=shutil.ignore_patterns("*_tests.blood"))
    shutil.copy(ADAPTER, stage / "src")
    binary = stage / "adapter"
    env = runpy.run_path(str(ROOT / "scripts/coral"))["environment"]()
    subprocess.run([ROOT / ".toolchain/blood", "build", "coral.mode_test.main",
                    "--release", "-o", binary], cwd=stage, env=env, check=True,
                   stdout=sys.stderr, timeout=120)
    return binary


def check(binary, path, row):
    lane, key, text, mode, version, flags, *config = row
    expected = reference(*row)
    raw = text.encode()
    path.write_bytes(raw)
    spec = (*specification(mode, version, flags), *config)
    result = subprocess.run([binary, path, key, *map(str, spec)], capture_output=True, timeout=10)
    require(result.returncode == 0 and not result.stderr, (row, result))
    actual = json.loads(result.stdout, object_pairs_hook=oracle.unique)
    if isinstance(actual, dict):
        stage = actual.pop("stage")
        if actual["category"] in {"TypeError", "ValueError", "OverflowError"}:
            require(stage == "argument", (row, stage))
        elif "\0" in text:
            require(stage == "decode", (row, stage))
        elif actual.get("text") is None:
            require(stage in {"scope", "compile"}, (row, stage))
        else:
            require(stage in {"scan", "parse"}, (row, stage))
    require(not oracle.difference(expected, actual, key), (row, expected, actual))
    if isinstance(expected, dict):
        changed = copy.deepcopy(expected)
        changed["args"][0] += "!"
        require(oracle.difference(changed, actual, key), row)
    return raw, key.encode(), spec, result.stdout


def vm(rows, width=48):
    tests = [ADAPTER.read_text().split("namespace coral.mode_test")[0]]
    for start in range(0, len(rows), width):
        data, specs = bytearray(), []
        for raw, key, spec, wire in rows[start:start+width]:
            specs.append(len(data))
            for part in (raw, key, wire):
                data.extend(part)
                specs.append(len(data))
            specs.extend(spec if len(spec) == 8 else (*spec, -1, 1, 0))
            specs.append(int(len(spec) == 8))
        tests.append(f'''
test "mode diagnostic {start}" {{
    let data = std.enc.hex_decode_vec("{data.hex()}")?
    let spec: Vec<i64> = {specs}
    for i in 0..{len(specs)//13} {{
        let j = i*13
        let a = spec[j].to_u64()
        let b = spec[j+1].to_u64()
        let c = spec[j+2].to_u64()
        let d = spec[j+3].to_u64()
        let file = std.text.from_utf8_slice(data[b..c])?
        let wire = mode_report(data[a..b], file, spec[j+4].to_u64(), spec[j+5].to_u64(),
                               spec[j+6], spec[j+7], spec[j+8], spec[j+9],
                               spec[j+10] == 1, spec[j+11].to_u64(), spec[j+12] == 1)?
        assert std.bytes.of_str(wire) == data[c..d]
    }}
}}
''')
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as tmp:
        run_vm(Path(tmp), "\n".join(tests), len(tests)-1)


def main():
    oracle.reference()
    counts, modes, rows = Counter(), Counter(), []
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as tmp:
        path = Path(tmp) / "case.py"
        binary = native(Path(tmp))
        for group, inputs in (("matrix", matrix()), ("extra", extra()),
                              ("boundaries", boundaries()), ("settings", settings())):
            for row in inputs:
                result = check(binary, path, row)
                rows.append(result)
                rejected = isinstance(json.loads(result[-1]), dict)
                counts[group + ("_rejected" if rejected else "_accepted")] += 1
                lane, key, text, mode, version, flags, *config = row
                if group == "matrix" and rejected:
                    if lane == "wrapper":
                        modes["wrapper"] += 1
                    elif lane == "code" and mode != "func_type" and reference(
                            "ast", key, text, mode, None, flags | ast.PyCF_ONLY_AST) is None:
                        modes["context"] += 1
                    else:
                        modes[mode] += 1
    require(modes == dict(wrapper=2, context=26, exec=104, eval=90, single=292, func_type=166), modes)
    require(counts["matrix_accepted"] == 1260 and counts["matrix_rejected"] == 680, counts)
    require(counts["extra_accepted"] == 69 and counts["extra_rejected"] == 141, counts)
    require(counts["boundaries_accepted"] == 35 and counts["boundaries_rejected"] == 246, counts)
    require(counts["settings_accepted"] == 140 and counts["settings_rejected"] == 96, counts)
    vm(rows)
    print(json.dumps(dict(counts=counts, native=len(rows), vm=len(rows), matrix_rejections=modes,
                          different=0, unsupported=0, skipped=0), sort_keys=True))


if __name__ == "__main__":
    main()
