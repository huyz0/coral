"""Compare against CPython. Executed positives are trusted pass, print and comment probes."""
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
    scoped = stage_name in ("decode", "scan") or label == "missing-suite" or (label.startswith("order-") and stage_name == "parse")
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
    cli(stage, raw, launches, scoped or stage_name == "accepted", counts)


def vm(stage, rows, *, check_accepted=False):
    tests = ["namespace coral"]
    for start in range(0, len(rows), 24):
        data = bytearray()
        specs = []
        for raw, filename, out in rows[start:start+24]:
            begin = len(data)
            data.extend(raw)
            end = len(data)
            data.extend(out)
            specs.extend((begin, end, len(data), int(filename == FILE), int(check_accepted and out == b"null" and filename != FILE)))
        tests.append(f'''
test "diagnostic fields {start}" {{
    let bytes = std.enc.hex_decode_vec("{data.hex()}")?
    let spec: Vec<u64> = {specs}
    for n in 0..{len(specs)//5} {{
        let i = 5*n
        let raw = bytes[spec[i]..spec[i+1]]
        let file = if spec[i+3] == 1 {{ "{FILE}" }} else {{ "β-probe.py" }}
        if spec[i+4] == 1 {{
            let parsed = parse_input(compilation_source(raw)?, .Exec)?
            assert parsed.valid_context()
        }}
        let issue = source_issue(raw, file)
        let report = if issue is .Some(d) {{ d.diagnostic_json() }} else {{ "null" }}
        assert report.len() == spec[i+2]-spec[i+1]
        for j in 0..report.len() {{ assert report.byte(j) == bytes[spec[i+1]+j] }}
    }}
}}''')
    run_vm(stage, "\n".join(tests), len(tests)-1)


def ordering():
    # The first two families include the 80 outstanding review inputs.
    for head in (b"", b"# coding: UTF-8\r\n", b"\xef\xbb\xbf", b"# coding: utf-8\npass\r\n"):
        for bad in (b"\x81", b"\xc2", b"\xe0\xa0", b"\xf0\x90\x80", b"\xed\xa0\x80",
                    b"\xf4\x90", b"\xc1\xbf", b"\xf5", b"\xff\xfe", b"\x80q\xff"):
            yield "scan", head + b")\nx=" + bad + b"\n"
            yield "accepted", head + b"# c" + bad + b"\npass"
    for head in (b"", b"\xef\xbb\xbf", b"# coding: utf-8\n", b"# h\r\n# coding: UTF-8\r\n"):
        for body in (b"print(7) #\xff", b"#\xff\r\nprint(2) #\xc3\r\n", b"print(1+ #\x80\n 2)",
                     b"#\xff", b"pass\n# \xff\npass", b"print(1)\n" * 60 + b"#\xc3\nprint(4)"):
            yield "accepted", head + body
        for body in (b"print(01)\n#\xff", b"print(1)\n" * 90 + b"(]\r\n#\xff", b") #\xff",
                     b"#\xff\n)", b"#\xff\r\n0x", b"\\q\n#\xff", b"[\n#\xff"):
            yield "scan", head + body
        for body in (b"x='#\xff'", b"#\xff\nx=\xc3", b"#\xff\r\nx='z\xff'", b"v='\xff' #\xff"):
            yield "decode", head + body
    for head in (b"", b"# h\r\n", b"pass\n", b"print(1)\n" * 90):
        for tail in (b"\t0o8", b"   (\n", b"\t)", b"\t0x1_", b"\t'z", b"\t'''z", b"\t(]",
                     b"\t\xe2\x80\x8b", b"\t[ \n#c", b"if x:\n[", b"if x:\n# c\npass",
                     b"while 1:\nfoo", b"def f():\nx", b"if 1:\n", b"x=\n\\z", b"x=\n["):
            yield "parse", head + tail
    for head in (b"# coding: utf8\n", b"# coding: ascii\n"):
        for body in (b"#\xff\npass", b")\nx=\xff\n"):
            yield "decode", head + body


    for head in (b"", b"\xef\xbb\xbf", b"# coding: utf-8\n"):
        for incomplete in (b"x=\n", b"if q:\r\n"):
            for bad in (b"\xc2", b"\xffabc", b"\xe2\x82", b"ab\xf0\x90\x80_"):
                yield "decode", head + incomplete + b"x=" + bad + b"\n"
    for head in (b"", b"# coding: utf-8\n"):
        for body in (b"if x:\n#\xff\n", b"x= #\xe2\x82", b"if x: #\xff", b"pass\nx=\n"):
            yield "parse", head + body
        for body in (b"if x:\n(]", b"x=\n01"):
            yield "scan", head + body
    for body in (b")\nx=\xc3", b"print(01)\nx=\xe2\x82"):
        yield "decode", b"# coding: utf8\n" + body


def observe_bytes(raw, filename, flags=0):
    try:
        return REF["observe"](raw, filename, "exec", flags)
    except UnicodeDecodeError as e:
        encoding, obj, start, end, reason = e.args
        return dict(status="rejected", category=type(e).__name__, msg=str(e),
                    args=[encoding, {"hex": obj.hex()}, start, end, reason])


def cookie_inputs():
    # File validation of an undeclared line precedes any later cookie.
    # The byte compilation API instead selects a whole-buffer codec.
    for first in (b"\xff", b"\xe2\x80", b"\x81\xfe", b"OK"):
        for enc in (b"utf-8", b"latin-1", b"UTF_8", b"utf8", b"ascii", b"unknown"):
            for nl in (b"\n", b"\r\n"):
                for body in (b"pass", b"print(73)", b"print(01)"):
                    yield nl.join((b"#" + first, b"# coding: " + enc, body))
    for nl in (b"\n", b"\r\n", b"\r"):
        for enc in (b"UTF-8", b"utf8", b"ascii", b"latin-1"):
            cookie = b"# coding: " + enc
            for head in (cookie + b" #\xff", b"#\xff coding: " + enc, b"# ok" + nl + cookie + b" \xff",
                         b"\xef\xbb\xbf#\xff" + nl + cookie, b" #\xc3\xa9" + nl + cookie,
                         b"\t#!\xff" + nl + cookie):
                yield head + nl + b"print(2+7)"
    for raw in (b"pass\n\\", b"pass\n \\", b"pass\npass\n\\", b"print(1)\npass\n\\",
                b"# coding:utf8\n  pass\n#\xe2\x80"):
        yield raw


def cookie_cases():
    for raw in cookie_inputs():
        expected = observe_bytes(raw, "β-probe.py")
        if expected["status"] == "accepted":
            yield "accepted", raw
        elif expected["msg"].startswith(("leading zeros", "unexpected EOF")):
            yield "scan", raw
        else:
            yield "decode", raw


def order_check(stage, adapter, rows, cookies=False):
    from test_ast import compare as compare_ast, expand
    counts = Counter()
    for i, (kind, raw) in enumerate(cookie_cases() if cookies else ordering()):
        label = f"order-{i}"
        filename = "β-probe.py"
        parsed = observe_bytes(raw, filename, ast.PyCF_ONLY_AST)
        compiled = observe_bytes(raw, filename)
        if (compiled["status"] == "accepted") != (kind == "accepted") or parsed != compiled:
            raise ValueError((label, raw[:70], parsed, compiled))
        if kind == "accepted":
            # Trusted pass, comment and print workloads only. The file
            # reader can still reject bytes that compile() ignored.
            path = stage / "diag.py"
            path.write_bytes(raw)
            code, out, err = run(adapter, path, "input", "exec", "0")
            if code or err:
                raise ValueError((label, raw, code, err))
            sample = json.loads(out, object_pairs_hook=oracle.unique)
            expected = oracle.tree(compile(raw, filename, "exec", ast.PyCF_ONLY_AST, dont_inherit=True))
            compare_ast(label, expected, expand(sample["tree"]))
            if not sample["valid_context"]:
                raise ValueError(label)
        if kind == "accepted" or cookies:
            # The decoder selected by the API may reject bytes which
            # the file loader consumed before installing the codec.
            (stage / "diag.py").write_bytes(raw)
            ref = subprocess.run([sys.executable, *REF["OPTIONS"], FILE], cwd=stage, env=REF["ENV"],
                                 stdin=subprocess.DEVNULL, timeout=10, capture_output=True)
            if ref.returncode not in (0, 1) or (ref.returncode and ref.stdout):
                raise ValueError((label, ref))
            counts["file_refused" if ref.returncode else "file_accepted"] += 1
            launches = dict(file=dict(status=ref.returncode, stdout=ref.stdout.decode(), stderr=ref.stderr.decode()))
        else:
            launches = REF["cli"](stage, raw, compiled)
        check(stage, adapter, rows, counts, raw, label, kind, filename,
              json.loads(json.dumps(parsed)), json.loads(json.dumps(compiled)), launches)
    return counts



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
            ordered = order_check(stage, adapter, rows)
            cookies = order_check(stage, adapter, rows, cookies=True)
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
        vm(Path(folder), rows, check_accepted=True)
    print(json.dumps(dict(public=public, generated=extra, malformed=malformed, ordered=ordered, cookies=cookies, vm=len(rows))))


if __name__ == "__main__":
    main()
