"""Compare the scanner with fresh CPython observations. Execute only trusted CLI negatives."""
import ast
import base64
from collections import Counter
from contextlib import chdir
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_parser import ROOT, FAILURE, build_adapter, oracle, run
from test_eval_vm import run_vm

REF = runpy.run_path(str(HERE / "diagnostics/oracle.py"))
FILE = REF["FILE"]
compare = REF["compare"]


def generated():
    for prefix in ("é = ", "𐐀 = ", "if flag:\n\tvalue = "):
        for token in ("00_01", "1__2", "1_", "0b2", "0o9", "0x", "1e+", "1 + \\z",
                      "1 + \\ ", "1 + \\#", "(1]", "(\n  ]", "([1)]", ")", "[[\n  1",
                      "( # tail\n 2", "1\u00a0+2", "\u200b", "☃", "'bad", "r'xx", '"""a\nb'):
            for newline in ("\n", "\r\n"):
                yield "scan", (prefix + token + "\n").replace("\n", newline).encode()
    for left, right in [("\t", "        "), ("        ", "\t"), ("    ", "  "), ("  ", " ")]:
        for tail in ("é = 1", "pass # tail", "𐐀"):
            yield "scan", f"if ok:\n{left}pass\n{right}{tail}\n".encode()
    for head in (b"", b"#!/usr/bin/python\n", b"\xef\xbb\xbf"):
        for enc in ("ascii", "utf8", "no-such-codec"):
            yield "decode", head + f"# coding: {enc}\ns='".encode() + b"\xff'\n"
    for head in (b"", b"# coding: utf-8\n"):
        for body in (b"s='a\xffb'", b"s='\xc3'", b"s='a\xc3\xa9\xff'", b"x=\xff"):
            yield "decode", head + body + b"\n"
    for newline in (b"\n", b"\r\n"):
        for codec in (b"ascii", b"us-ascii", b"utf8", b"UTF-8"):
            yield "decode", newline.join((b"# header", b"# coding: " + codec, b"s='\xff'"))
    for n in (1, 127, 260):
        yield "scan", b"print(1)\n" * n + b"print(01)"
        yield "scan", b"print(" + b"1+" * n + b"1]"
        yield "scan", b"print(" + b"1+" * n + b"1"


def malformed_utf8():
    for head in (b"", b"\xef\xbb\xbf", b"# coding: utf-8\n", b"# coding: utf8\n"):
        for lead in (0xc3, 0xe2, 0xf0, 0xff):
            for tail in (b"", b"\n", b"+2", b" ", b"\r\n", b"abc", b"#tok"):
                yield head + b"x=" + bytes([lead]) + tail
        for bad in (b"\x80", b"\xc0", b"\xe2\x82", b"\xf0\x90\x80", b"\xed\xa0\x80",
                    b"\xff\xff", b"\xf4\x90\x80\x80", b"\xe2\x82\xff"):
            for left, right in (("𐐀=é", "a123\r\n"), ("x=name", ""), ("z='", "'"), ('π="é', '界"\n')):
                yield head + left.encode() + bad + right.encode()


def negative(expected, actual, key, wrong):
    changed = dict(actual)
    changed[key] = wrong
    try:
        compare(expected, changed, "mutation")
    except ValueError as error:
        if str(error).startswith("mutation." + key):
            return
        raise
    raise ValueError(f"undetected {key} mutation")


def cli(stage, raw, observations, scoped, counts):
    for name, ref in observations.items():
        if name == "skip" or "skip" in ref:
            continue
        args = ["-c", raw.decode()] if name == "command" else [FILE]
        result = subprocess.run([ROOT / "build/coral", *args], capture_output=True,
                                stdin=subprocess.DEVNULL, timeout=10, cwd=stage, env=REF["ENV"])
        if not scoped:
            if (result.returncode, result.stdout, result.stderr) != FAILURE:
                raise ValueError((name, raw[:80], result.returncode, result.stderr[:200]))
            counts["cli_deferred"] += 1
            continue
        actual = dict(status=result.returncode, stdout=result.stdout.decode(), stderr=result.stderr.decode())
        expected = {k: ref[k] for k in actual}
        compare(expected, actual, name)
        if counts[name] == 0:
            for key, wrong in (("status", 0), ("stdout", "1\n"), ("stderr", actual["stderr"][:-1])):
                negative(expected, actual, key, wrong)
                counts["controls"] += 1
        counts[name] += 1


def check(stage, adapter, rows, counts, raw, label, stage_name, filename, parsed, compiled, launches):
    path = stage / "diag.py"
    path.write_bytes(raw)
    code, out, err = run(adapter, path, "diagnostic", filename)
    if code or err:
        raise ValueError((label, code, err))
    issue = json.loads(out, object_pairs_hook=oracle.unique)
    rows.append((raw, filename, out.strip()))
    scoped = stage_name in ("decode", "scan")
    if scoped:
        expected = dict(stage=stage_name, **parsed)
        compare(expected, issue, label + ".ast")
        compare(dict(stage=stage_name, **compiled), issue, label + ".compile")
        counts[stage_name] += 1
        if label == "join-crlf":
            for key, wrong in (("offset", issue["offset"] + 1), ("end_offset", None),
                               ("end_lineno", 2), ("lineno", 2), ("text", ""),
                               ("filename", "<string>"), ("category", "TabError"),
                               ("stage", "parse"), ("args", []), ("msg", "")):
                negative(expected, issue, key, wrong)
                counts["controls"] += 1
    else:
        if issue is not None:
            raise ValueError((label, "unexpected scanner claim", issue))
        counts[stage_name] += 1
    if label == "utf8-0":
        for key, wrong in (("offset", 0), ("text", None), ("msg", "invalid continuation byte")):
            negative(expected, issue, key, wrong)
            counts["controls"] += 1
    cli(stage, raw, launches, scoped, counts)


def vm(stage, rows):
    tests = ["namespace coral"]
    for start in range(0, len(rows), 24):
        data = bytearray()
        specs = []
        for raw, filename, out in rows[start:start+24]:
            begin = len(data)
            data.extend(raw)
            end = len(data)
            data.extend(out)
            specs.extend((begin, end, len(data), int(filename == FILE)))
        tests.append(f'''
test "diagnostic fields {start}" {{
    let bytes = std.enc.hex_decode_vec("{data.hex()}")?
    let spec: Vec<u64> = {specs}
    for n in 0..{len(specs)//4} {{
        let i = 4*n
        let raw = bytes[spec[i]..spec[i+1]]
        let file = if spec[i+3] == 1 {{ "{FILE}" }} else {{ "β-probe.py" }}
        let issue = source_issue(raw, file)
        let report = if issue is .Some(d) {{ d.diagnostic_json() }} else {{ "null" }}
        assert report.len() == spec[i+2]-spec[i+1]
        for j in 0..report.len() {{ assert report.byte(j) == bytes[spec[i+1]+j] }}
    }}
}}''')
    run_vm(stage, "\n".join(tests), len(tests)-1)


def main():
    oracle.reference()
    public, extra, malformed, rows = Counter(), Counter(), Counter(), []
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder, tempfile.TemporaryDirectory() as empty:
        stage = Path(folder).resolve()
        adapter = build_adapter(stage)
        with chdir(empty):
            fresh = json.loads(json.dumps(REF["generate"]()))
            compare(json.loads(REF["FROZEN"].read_bytes()), fresh)
            for item in fresh["cases"]:
                raw = base64.b64decode(item["source_b64"])
                check(stage, adapter, rows, public, raw, item["id"], item["stage"],
                      FILE, item["ast"], item["compile"], item["cli"])
                # Compare the actual parser and compiler boundary separately.
                if item["stage"] in ("parse", "scope", "compile", "valid"):
                    observed = run(adapter, stage / "diag.py", "frontend", item["mode"], "12", "0")
                    if item["stage"] == "parse":
                        if observed != FAILURE:
                            raise ValueError(item["id"])
                    elif observed[0] or observed[2] or json.loads(observed[1])["valid"] != (item["stage"] == "valid"):
                        raise ValueError(item["id"])
            inputs = [("generated", extra, kind, raw) for kind, raw in generated()]
            inputs.extend(("utf8", malformed, "decode", raw) for raw in malformed_utf8())
            for group, counts, kind, raw in inputs:
                filename = "β-probe.py"
                parsed = REF["observe"](raw, filename, "exec", ast.PyCF_ONLY_AST)
                compiled = REF["observe"](raw, filename, "exec")
                if parsed["status"] != "rejected" or parsed != compiled:
                    raise ValueError(("unclassified", raw))
                launches = REF["cli"](stage, raw, compiled)
                check(stage, adapter, rows, counts, raw, f"{group}-{counts[kind]}", kind, filename,
                      json.loads(json.dumps(parsed)), json.loads(json.dumps(compiled)), launches)
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        vm(Path(folder), rows)
    print(json.dumps(dict(public=public, generated=extra, malformed=malformed, vm=len(rows))))


if __name__ == "__main__":
    main()
