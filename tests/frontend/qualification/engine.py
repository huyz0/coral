"""Guarded release launches, test-only VM classifications and M2 span controls."""
import ast
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from probe import ENV, NAME, ROOT, diag, digest, expand, invoke, oracle, reference, require
from test_eval_vm import run_vm
from test_parser import FAILURE


def cli(row, stage, raw):
    # Never run stdlib sources, mutations or arbitrary successful programs.
    if row["group"] not in {"direct", "boundary", "root", "bytes", "codec"} or row["mode"] != "exec":
        return
    if row["compiled"] and row["group"] != "direct":
        return
    (stage / "diag.py").write_bytes(raw)
    if row["compiled"]:
        # Never authorize successful execution by corpus ID alone. Verify
        # that the trusted try/pass control has no other statements or calls.
        require(row["key"].split("-")[1] in {"7", "20"}, row["key"])
        tree = compile(raw, diag.FILE, "exec", ast.PyCF_ONLY_AST, dont_inherit=True)
        require(len(tree.body) == 1 and isinstance(tree.body[0], (ast.Try, ast.TryStar)), row["key"])
        allowed = (ast.Module, ast.Try, ast.TryStar, ast.Pass, ast.ExceptHandler, ast.Name, ast.Load)
        require(all(isinstance(node, allowed) for node in ast.walk(tree)), row["key"])
        ref = subprocess.run([sys.executable, *diag.REF["OPTIONS"], diag.FILE], cwd=stage,
                             stdin=subprocess.DEVNULL, env=ENV, capture_output=True, timeout=10)
        require((ref.returncode, ref.stdout, ref.stderr) == (0, b"", b""), row["key"])
        launches = {"file": dict(status=0, stdout="", stderr="")}
    else:
        launches = diag.REF["cli"](stage, raw, reference(raw, "exec", 0)[1])
    for lane, expected in launches.items():
        if "skip" in expected:
            continue
        args = [diag.FILE] if lane == "file" else ["-c", raw.decode()]
        p = subprocess.run([ROOT / "build/coral", *args], cwd=stage, env=ENV, capture_output=True,
                           stdin=subprocess.DEVNULL, timeout=10)
        actual = (p.returncode, p.stdout, p.stderr)
        require(not (p.returncode and p.stdout), "partial output " + row["key"])
        target = (expected["status"], expected["stdout"].encode(), expected["stderr"].encode())
        row[lane] = ("match" if actual == target else
                     "unsupported" if actual == FAILURE and row["compiled"] else "different")
        if actual != target:
            row[lane+"Delta"] = digest(repr((target, actual)).encode())


def span_fixture(exe, path, key, raw):
    # Ordered inner-to-outer operations for these straight-line fixtures.
    module = compile(raw, NAME, "exec", ast.PyCF_ONLY_AST, dont_inherit=True)
    path.write_bytes(raw)
    status, result = invoke(exe, path, "frontend", "exec", "12", "1024")
    require(status == "ok", key)
    tree = expand(result["tree"])
    require(not oracle.difference(oracle.tree(module), tree, key), key)
    spans = []

    def visit(item):
        if isinstance(item, list):
            for child in item:
                visit(child)
        elif isinstance(item, dict) and "node" in item:
            for value in item["fields"].values():
                visit(value)
            if item["node"] in ("BinOp", "Call"):
                spans.append(dict(kind=item["node"], **item["attributes"]))
    visit(tree)
    require(len(spans) >= 2, key)
    fixture = dict(id=key, source_utf8=raw.decode(), sha256=digest(raw), operations=spans)
    altered = copy.deepcopy(fixture)
    altered["operations"][0]["col_offset"] += 1
    require(oracle.difference(fixture, altered, key).startswith(key+".operations[0].col_offset"), key)
    return fixture


def vm_test(items, start):
    # Hex only. Even the installed sources are data in a disposable package.
    data, specs = bytearray(), []
    for entries, reports in items:
        require(len(entries) == len(reports), "missing native diagnostic verdict")
        for (raw, mode, minor, flags, parsed, valid, codeflags), report in zip(entries, reports, strict=True):
            index = ("exec", "eval", "single", "func_type").index(mode)
            specs.extend([len(data), len(data)+len(raw), len(data)+len(raw)+len(report),
                          index, flags, int(parsed), int(valid), codeflags])
            data.extend(raw)
            data.extend(report)
    return f'''
test "qualification {start}" {{
    let data = std.enc.hex_decode_vec("{data.hex()}")?
    let spec: Vec<u64> = {specs}
    let modes: Vec<InputMode> = [.Exec, .Eval, .Single, .FuncType]
    for i in 0..{len(specs)//8} {{
        let j = i*8
        let raw = data[spec[j]..spec[j+1]]
        let mode = modes[spec[j+3]]
        let flags = spec[j+4]
        let decoded = try compilation_buffer(raw, mode is .Exec)
        if decoded is .Ok(source) {{
            let parsed = try frontend(source.clone(), mode, 12, flags)
            if parsed is .Ok(item) {{
                assert spec[j+5] == 1 && item.valid == (spec[j+6] == 1)
                assert item.code_flags == spec[j+7]
            }} else {{ assert spec[j+5] == 0 }}
        }} else {{ assert spec[j+5] == 0 }}
        let d = input_issue(raw, "β-probe.py", mode, flags == 0)
        let out = if d is .Some(issue) {{ issue.diagnostic_json() }} else {{ "null" }}
        assert out.len() == spec[j+2]-spec[j+1]
        for k in 0..out.len() {{ assert data[spec[j+1]+k] == out.byte(k) }}
    }}
}}
'''


def vm(items, width):
    require(items, "empty VM selection")
    tests = [vm_test(items[i:i+width], i) for i in range(0, len(items), width)]
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        run_vm(Path(folder), "namespace coral\n" + "\n".join(tests), len(tests))
    return sum(len(entries) for entries, _ in items)
