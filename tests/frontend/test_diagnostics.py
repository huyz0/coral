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


def check(stage, adapter, rows, counts, raw, label, stage_name, filename, parsed, compiled, launches, mode="exec"):
    path = stage / "diag.py"
    path.write_bytes(raw)
    code, out, err = run(adapter, path, "diagnostic", filename, mode)
    if code or err:
        raise ValueError((label, code, err))
    issue = json.loads(out, object_pairs_hook=oracle.unique)
    rows.append((raw, filename, out.strip(), mode))
    scoped = stage_name in ("decode", "scan", "parse")
    if stage_name in ("scope", "compile"):
        if parsed["status"] != "accepted" or compiled["status"] != "rejected":
            raise ValueError((label, parsed, compiled))
        if run(adapter, path, "syntax", filename, mode) != (0, b"null", b""):
            raise ValueError((label, "context failure during AST request"))
        expected = dict(stage=stage_name, **compiled)
        compare(expected, issue, label + ".compile")
        if counts[stage_name] == 0:
            for key, wrong in (("stage", "parse"), ("args", []), ("text", "line"),
                               ("end_offset", None), ("offset", issue["offset"]+1)):
                negative(expected, issue, key, wrong)
                counts["context_controls"] += 1
        counts[stage_name] += 1
        scoped = True
    elif scoped:
        expected = dict(stage=stage_name, **parsed)
        compare(expected, issue, label + ".ast")
        if compiled is not None:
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
        for raw, filename, out, *modes in rows[start:start+24]:
            mode = modes[0] if modes else "exec"
            begin = len(data)
            data.extend(raw)
            end = len(data)
            data.extend(out)
            accepted = check_accepted and out == b"null" and filename != FILE
            specs.extend((begin, end, len(data), int(filename == FILE),
                          int(accepted), ("exec", "eval", "single", "func_type").index(mode)))
        tests.append(f'''
test "diagnostic fields {start}" {{
    let bytes = std.enc.hex_decode_vec("{data.hex()}")?
    let spec: Vec<u64> = {specs}
    for n in 0..{len(specs)//6} {{
        let i = 6*n
        let mode: InputMode = match spec[i+5] {{ 1 => .Eval, 2 => .Single, 3 => .FuncType, _ => .Exec }}
        let raw = bytes[spec[i]..spec[i+1]]
        let file = if spec[i+3] == 1 {{ "{FILE}" }} else {{ "β-probe.py" }}
        if spec[i+4] == 1 {{
            let parsed = parse_input(compilation_source(raw)?, mode)?
            assert parsed.valid_context()
        }}
        let issue = input_issue(raw, file, mode, mode != .FuncType)
        if issue is .Some(d) && d.contextual() {{
            assert source_issue_mode(raw, file, mode).is_none()
            let parsed = parse_input(compilation_source(raw)?, mode)?
            assert !parsed.valid_context()
        }}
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


def observe_bytes(raw, filename, flags=0, *, mode="exec"):
    try:
        return REF["observe"](raw, filename, mode, flags)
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


def comment_ranges():
    # Include the review's 240 combinations. A malformed comment can
    # be ignored by byte compilation and rejected by the file reader.
    for head in (b"", b"# coding:utf-8\n", b"\xef\xbb\xbf"):
        for body in ("if x", "if π", "while 1", "x =", "if x:", "1 +", "def g()", "pass"):
            for tail in (b"#ok", b"#\xfe", b"#a\xe2\x82", b"#\xc3\xa9\xff ok", b"#\xff\xff"):
                for end in (b"", b"\n"):
                    yield "accepted" if body == "pass" else "parse", head + body.encode() + b" " + tail + end
    for body in ("if 𐐀", "for 甲 in xs", "𐐀 = 1 +", "x = 1 + \\\n\t"):
        for tail in (b"#", "# é𐐀 ".encode(), b"#\xff\xffabc", b"#\xf0\x90\x80", b"#\xff\xf0\x90\x80\x80"):
            for end in (b"", b"\n", b"\r\n"):
                source = b"# coding:utf-8\n" + body.encode() + b" " + tail
                yield "parse", source.replace(b"\n", end or b"\n") + end


def order_check(stage, adapter, rows, cookies=False, ranges=False):
    from test_ast import compare as compare_ast, expand
    counts = Counter()
    cases = comment_ranges() if ranges else cookie_cases() if cookies else ordering()
    for i, (kind, raw) in enumerate(cases):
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
        if kind == "accepted" or cookies or ranges:
            # The decoder selected by the API may reject bytes which
            # the file loader consumed before installing the codec.
            (stage / "diag.py").write_bytes(raw)
            ref = subprocess.run([sys.executable, *REF["OPTIONS"], FILE], cwd=stage, env=REF["ENV"],
                                 stdin=subprocess.DEVNULL, timeout=10, capture_output=True)
            if ref.returncode not in (0, 1) or (ref.returncode and ref.stdout):
                raise ValueError((label, ref))
            counts["file_refused" if ref.returncode else "file_accepted"] += 1
            launches = dict(file=dict(status=ref.returncode, stdout=ref.stdout.decode(), stderr=ref.stderr.decode()))
            if ranges:
                try:
                    text = raw.decode()
                except UnicodeDecodeError:
                    text = None
                if text is not None:
                    command = subprocess.run([sys.executable, *REF["OPTIONS"], "-c", text], cwd=stage,
                                             env=REF["ENV"], stdin=subprocess.DEVNULL, timeout=10,
                                             capture_output=True)
                    if command.returncode not in (0, 1) or command.stdout:
                        raise ValueError((label, command))
                    launches["command"] = dict(status=command.returncode, stdout="", stderr=command.stderr.decode())
        else:
            launches = REF["cli"](stage, raw, compiled)
        check(stage, adapter, rows, counts, raw, label, kind, filename,
              json.loads(json.dumps(parsed)), json.loads(json.dumps(compiled)), launches)
    return counts



def parser_cases():
    for nl in ("\n", "\r\n"):
        for source in (
            "if π", "while True # test", "for a in b", "with x as a", "def f(a: int)", "class C",
            "if ok:\n pass\nelif π", "if x\n  pass", "if :", "if", "print(1)\nif",
            "def f(*): pass", "def f(*,): pass", "def f(x, *, **k): pass",
            "async def f(é, *): pass", "x = lambda *: 1", "x = lambda a, *, **kw: 1",
            "a + b = 3", "(é - 𐐀) = 3", "f(1) = x", "1 = 3", "a+b=", "a = b*c = d",
            "x = (a + b) = y", "a or b = c", "a == b = c", "a + b = 3\nif :",
            "𐐀 = 'é'\né = 𐐀 + * 1", "x = * +\nif :", "x = * +\ny =", "a + * b", "print(1+)",
            "print(1) extra", "print(1)\nprint(2-)", "x = + # wrong", "1 2", "a = 1 + * 2",
            "[1 2]", "f(a b)", "[(1) 2]", "x = [a+b c+d]", "π = [é 𐐀]", "a = [1, 2 3]",
            "xs = [(1 +\n       2) 3]", "[1\n 2]", "[\n 1 + 2\n 3]", "[(a+\n é) 𐐀]",
            'f"{}"', 'f"{ }"', 'f"{:}"', 'f"{=}"', 'f"{!r}"', 'f"{x!q}"', 'f"é{x!xyz}"',
            'f"{x!é}"', 'f"{x!}"', 'f"{x! q}"', 'f"{x!2}"', 'f"{v:{x!bad}}"',
        ):
            yield "parse", "exec", (source + "\n").replace("\n", nl).encode()
        for prefix in ("", "é = ", "𐐀=", "if x:\n\tz = "):
            for tail in ("", "  ", "# tail", "  # é", "\t"):
                yield "parse", "exec", (prefix + "1 + \\\n" + tail + "\n").replace("\n", nl).encode()
        for first in ("if x", "a + b = 3", "x = * +", "[1 2]"):
            for stage, suffix in (("scan", ")"), ("scan", "01"), ("scan", "'bad"), ("parse", "("),
                                  ("parse", "if :"), ("parse", "x ="), ("parse", 'f"{}"')):
                yield stage, "exec", (first + "\n" + suffix + "\n").replace("\n", nl).encode()
        for mode in ("single", "eval"):
            for source in ("1 2", "π + * 1", "[1 2]", "f(a b)", "x +", "x =", "if π", "if :", "if x:",
                           "if x:\npass", 'f"{}"', 'f"{x!q}"', "a\nb", "a # c\nb", "é\n# hi\n𐐀"):
                for end in ("", nl):
                    yield "parse", mode, source.replace("\n", nl).encode() + end.encode()
            for source in ("1", "π + 𐐀", "[a, b]", "f(1, 2)", "lambda *, arg: arg", "1 + \\\n 2", 'f"{x!s}"'):
                yield "accepted", mode, (source + nl).encode()
        for suffix in (")", "(", "01", 'f"{}"', "pass", "x ="):
            yield "parse", "single", ("pass" + nl + suffix).encode()
        for source in ("if x: pass", "def f(*args): pass", "def f(*, x, **k): pass", "a = b = c",
                       "é = 𐐀 + 1", "xs = [(1 +\n       2), 3]", "f(a, b)", 'f"{{}}"', 'f"{v!a}"',
                       'f"{v:{w!r}}"', "print(1 + 2)", "x = 1 + \\\n  2", "a + b == 3"):
            yield "accepted", "exec", (source + "\n").replace("\n", nl).encode()


def competing_faults():
    # Preserve the 128 review pairs. An immediate token error can win
    # over a pending parser failure. The file reader validates bytes
    # separately, even in a comment that compile(bytes) can ignore.
    for first in (b"f'{}'", b"f'{v!q}'", b"f'{ }'", b"f'{v!}'", b"x = * +", b"if x",
                  b"print(01)", b")"):
        for last in (b"#\xff", b"x=\xc3", b"0o8", b")", b"01", b"(", b"\\q", b"pass"):
            if first in (b"print(01)", b")") or last in (b"0o8", b")", b"01"):
                kind = "scan"
            else:
                kind = "decode" if last == b"x=\xc3" else "parse"
            for nl in (b"\n", b"\r\n"):
                yield kind, first + nl + last
    for fault in (b"f'{:}'", b"f'{v:{x!qq}}'", b"def f(*): pass", b"a+b=3", b"[1 2]", b"print(1+)"):
        for header in (b"", b"# coding: utf-8\n"):
            for before, after in ((b"#\xff", "parse"), (b'x="\xff"', "decode"),
                                  (b"x=\xc3", "decode"), (b"0o8", "scan"), (b"(", "scan")):
                yield after, header + before + b"\n" + fault
                kind = "scan" if before == b"0o8" else "decode" if before == b"x=\xc3" else "parse"
                yield kind, header + fault + b"\n" + before


def competing_check(stage, adapter, rows):
    counts = Counter()
    name = "β-probe.py"
    for i, (kind, raw) in enumerate(competing_faults()):
        parsed = observe_bytes(raw, name, ast.PyCF_ONLY_AST)
        compiled = observe_bytes(raw, name)
        if compiled["status"] != "rejected" or compiled != parsed:
            raise ValueError((raw, parsed, compiled))
        launches = REF["cli"](stage, raw, compiled)
        check(stage, adapter, rows, counts, raw, f"competing-{i}", kind, name,
              json.loads(json.dumps(parsed)), json.loads(json.dumps(compiled)), launches)
    return counts


def deferred_check(stage, adapter):
    # Keep both lanes for each input, including the two newly executable strings.
    from test_ast import compare as compare_ast, expand
    counts = Counter()
    for source in (r"'\N{SNOWMAN}'", r"f'\N{SNOWMAN}{x}'", r"print('\N{SNOWMAN}')", "-" * 129 + "x"):
        raw = source.encode()
        path = stage / "diag.py"
        path.write_bytes(raw)
        for mode in ("exec", "single", "eval"):
            compile(raw, FILE, mode, dont_inherit=True)
            parsed = run(adapter, path, "input", mode, "0")
            code, out, err = parsed
            if code or err:
                raise ValueError((source, mode, code, err))
            sample = json.loads(out, object_pairs_hook=oracle.unique)
            expected = compile(raw, FILE, mode, ast.PyCF_ONLY_AST, dont_inherit=True)
            compare_ast(source, oracle.tree(expected), expand(sample["tree"]))
            if not sample["valid_context"]:
                raise ValueError((source, mode))
            counts["parsed"] += 1
            code, out, err = run(adapter, path, "diagnostic", FILE, mode)
            if code or err or out.strip() != b"null":
                raise ValueError((source, mode, out))
        for args in (("-c", source), (path,)):
            actual = run(ROOT / "build/coral", *args)
            if source.startswith(("'", "print(")):
                reference = run(sys.executable, "-I", *args)
                if reference[0] or reference[2] or actual != reference:
                    raise ValueError((source, args, actual, reference))
                counts["executed"] += 1
            else:
                if actual != FAILURE:
                    raise ValueError((source, args, actual))
                counts["refusals"] += 1
    # Compare complete trees even on the normal compilation lane.
    for raw in (br"f'{q=:\N{LF}}'", br"f'{x:{y}\N{LF}{{{k=}}'", br"f'\N{LF}{{}}'",
                br"f'{{}}\N{LF}'", br"f'\N{LF}' 'a'", br"'a' f'\N{LF}'",
                br"""f"{f'\N{LF}'}" """, br"f'{x}\N{LF}'"):
        path.write_bytes(raw)
        for mask in (0, ast.PyCF_ONLY_AST):
            ref = compile(raw, FILE, "exec", mask, dont_inherit=True)
            expected = ref if mask else compile(raw, FILE, "exec", ast.PyCF_ONLY_AST, dont_inherit=True)
            code, out, err = run(adapter, path, "frontend", "exec", "12", str(mask))
            if code or err:
                raise ValueError((raw, mask, code, err))
            sample = json.loads(out, object_pairs_hook=oracle.unique)
            compare_ast(raw.decode(), oracle.tree(expected), expand(sample["tree"]))
            if not sample["valid"] or sample["code_flags"] != (0 if mask else ref.co_flags):
                raise ValueError((raw, mask))
            counts["complex_parsed"] += 1
    # CPython lacks debug metadata two specs deep and raises ValueError.
    # Require the unlocated exception record as well as the frontend refusal.
    for raw in (b"f'{x:{y:{k=}}}'", b"f'{x:{y:>{k=!s}}}'"):
        path.write_bytes(raw)
        for mask in (0, ast.PyCF_ONLY_AST):
            try:
                compile(raw, FILE, "exec", mask, dont_inherit=True)
            except ValueError as exc:
                message = str(exc)
                if message != "field 'value' is required for Constant":
                    raise
            else:
                raise ValueError(raw)
            if run(adapter, path, "frontend", "exec", "12", str(mask)) != FAILURE:
                raise ValueError((raw, mask))
            lane = "syntax" if mask else "diagnostic"
            rc, out, err = run(adapter, path, lane, FILE, "exec")
            if rc or err:
                raise ValueError((raw, lane, rc, err))
            compare(dict(stage="parse", status="rejected", category="ValueError",
                         msg=message, args=[message]), json.loads(out, object_pairs_hook=oracle.unique), lane)
            counts["value_error_refusals"] += 1
    # The incomplete UTF-8 suffix is delivered only after the
    # incremental decoder has provided the preceding physical line.
    for literal in (br"'\N{LF}'", br"u'\N{HANGUL SYLLABLE GA}'", br"f'\N{LF}'"):
        for tail in (b"\xc2", b"\xe2\x82", b"\xf0\x9f\x92"):
            data = b"#coding:utf8\n(" + literal + b" 0\n" + tail
            ref = REF["cli"](stage, data, observe_bytes(data, FILE))["file"]
            actual = subprocess.run([ROOT / "build/coral", FILE], cwd=stage, env=REF["ENV"],
                                    capture_output=True, stdin=subprocess.DEVNULL, timeout=10)
            if (ref["status"], ref["stdout"]) != (1, "") or "SyntaxError:" not in ref["stderr"]:
                raise ValueError(ref)
            if (actual.returncode, actual.stdout, actual.stderr) != (1, b"", ref["stderr"].encode()):
                raise ValueError((data, actual))
            counts["stream"] += 1
    return counts


def header_cases():
    headers = ("if x", "while x", "for x in y", "with x", "def f()", "def f(x)",
               "def β(x: int) -> int", "async def f()", "class C", "class C(B)",
               "async for x in y", "async with x", "if x:\n pass\nelse",
               "try:\n pass\nexcept", "match x", "if (a or b)")
    neighbors = ("try", "try: pass", "try: pass\nfinally", "try: pass\nexcept*",
                 "try: pass\nexcept* E:", "match x:\n case a if β", "match x:\n case 1:",
                 "if x:\n def f()")
    for mode in ("exec", "single", "eval", "func_type"):
        for header in headers + neighbors:
            for tail in (("", " #u", "\t#π", "  ") if header in headers else (" #π",)):
                for end in ("", "\n", "\r\n"):
                    yield "parse", mode, (header + tail + end).encode()
        if mode != "func_type":
            for expression in ("match", "match(x)", "match[x]", "match + β"):
                yield "accepted", mode, expression.encode()


def parser_check(stage, adapter, rows, cases=parser_cases):
    from test_ast import compare as compare_ast, expand
    counts = Counter()
    for i, (kind, mode, raw) in enumerate(dict.fromkeys(cases())):
        label = f"syntax-{i}"
        name = "β-probe.py"
        def observe(flags):
            return json.loads(json.dumps(REF["observe"](raw, name, mode, flags)))
        parsed = observe(ast.PyCF_ONLY_AST)
        # func_type requires ONLY_AST. A flagless request fails before parsing.
        compiled = None if mode == "func_type" else observe(0)
        if (compiled is not None and parsed != compiled) or (parsed["status"] == "accepted") != (kind == "accepted"):
            raise ValueError((label, raw, parsed, compiled))
        launches = REF["cli"](stage, raw, compiled) if mode == "exec" and kind != "accepted" else {}
        check(stage, adapter, rows, counts, raw, label, kind, name, parsed, compiled, launches, mode)
        if mode == "func_type":
            if run(adapter, stage / "diag.py", "frontend", mode, "12", "1024") != FAILURE:
                raise ValueError((label, raw, mode))
            continue
        result = run(adapter, stage / "diag.py", "input", mode, "0")
        if kind != "accepted":
            if result != FAILURE:
                raise ValueError((label, raw, result))
            if kind == "parse" and compiled["lineno"] != compiled["end_lineno"] and not counts["multiline"]:
                expected = dict(stage=kind, **parsed)
                actual = json.loads(rows[-1][2])
                for key, wrong in (("end_lineno", actual["lineno"]), ("text", actual["text"] + "\n"),
                                   ("offset", actual["offset"] - 1), ("end_offset", None)):
                    negative(expected, actual, key, wrong)
                    counts["multiline"] += 1
        else:
            if result[0] or result[2]:
                raise ValueError((label, raw, result))
            sample = json.loads(result[1], object_pairs_hook=oracle.unique)
            tree = compile(raw, name, mode, ast.PyCF_ONLY_AST, dont_inherit=True)
            compare_ast(label, oracle.tree(tree), expand(sample["tree"]))
            if not sample["valid_context"]:
                raise ValueError(label)
    return counts


def context_cases():
    # Compilation after successful parsing, plus acceptance controls.
    scope = [
        "def f():\n return 1\n nonlocal y", "def f():\n global x\n def g(): nonlocal x",
        "[i for i in a if (j:=i) for j in b]", "[i for i in a if (j:=i) for (j,k) in b]",
        "[(j:=1) for i in a for j in b]", "[i for i in a if (i:=2) for j in b]",
        "class C[T: await f()](Base): pass", "type X = await f()", "type T = (yield x)",
        "def f[T](x: await f()): pass", "class C[T](await f()): pass", "def f[T,T](): pass",
        "class C: type T = lambda: 0", "def f[T: (x:=1)](): pass", "type X=(y:=1)",
        "[(yield x) for x in y]", "((yield from x) for x in y)", "{x:(yield x) for x in y}",
        "nonlocal x, y", "def f():\n nonlocal a, b", "def f[T](): nonlocal T",
        "class C:\n def f(self): nonlocal __x", "def f():\n x=1\n nonlocal x",
        "def f():\n nonlocal x\n global x", "global a\nnonlocal a",
        "x: int\nglobal x", "def f():\n global x\n x:T", "def f(x): nonlocal x",
        "def f():\n a: y\n global y", "def f():\n x=1\n x\n global x",
        "def f(): from m import *", "from __future__ import cheese",
        "from __future__ import braces", "class C:\n def f(__x): global __x",
        "class C:\n def f(self,_C__a,__a): pass", "def f(*a,a):pass",
        "def f(a,/,*a): pass", "def f(x,*,y=0,**x): pass",
        "def f(a,\n a: int): pass", "def f(a, a: list[\n int]): pass",
        "def f():\n [x:=y for y in z]\n global x", "[x for x in (y:=z)]",
        "class C: [(x:=y) for z in y]", "class C:\n def f(self): return [(__x:=0) for _C__x in y]",
        "from __future__ import annotations\nx:(y:=1)",
        "from __future__ import annotations\nx:(await f())",
    ]
    compiler = [
        "async def f():\n return 1\n break\n yield 2", "async def f():\n return 1\n yield from x",
        "async def f():\n break\n return 1\n yield 2", "async def f():\n return g(x=1,x=2)\n yield 2",
        "async def f():\n try: pass\n except* E: return 2\n yield 1",
        "def f():\n try: pass\n except* E: return f(x=1,x=2)",
        "f(x=1,x=2),g(y=1,y=2)", "[f(x=1,x=2),g(y=1,y=2)]", "h(f(x=1,x=2),g(y=1,y=2))",
        "match s:\n case [*_, *_]:pass", "match s:\n case C(x=1,x=2):pass",
        "match s:\n case (a as b):pass\n case 0:pass", "def f():\n try:pass\n except* E:return 2*3",
        "class C[T](Base, a=1,a=2): pass", "f(x=1,x=2)+g(y=1,y=2)", "[await x for x in y]",
        "def f():\n try:pass\n except* E:return x", "def f():\n try:pass\n except* E:return (1+2)",
        "return", "return (\n 1\n)", "if a:\n\treturn α", "class C: return 1",
        "break", "continue", "while a: pass\nelse: break",
        "yield from xs", "class C: yield x", "def f(): await x", "class C: await f()",
        "async for x in xs: pass", "async with a: pass", "[x async for x in xs]",
        "async def f(): yield from x", "async def f():\n return 2\n yield x",
        "async def f():\n yield 1\n if p: return x", "try: pass\nexcept* E: break",
        "try: pass\nexcept* E: continue", "try: pass\nexcept* E: return",
        "def f():\n try: pass\n except* E: return 3", "try:pass\nexcept:pass\nexcept E:pass",
        "def f(): from __future__ import annotations", "pass;from __future__ import annotations",
        "match s:\n case [a,*a]:pass", "match s:\n case [a]|[b]: pass",
        "match s:\n case a:pass\n case 1:pass", "match s:\n case _:pass\n case 1:pass",
        "match s:\n case {'x': x, **x}: pass", "f(a=1, **d, a=2)", "class C(A, a=1, a=2): pass",
    ]
    valid = [
        "class C[T: int](Base): pass", "type X = list[int]", "def f[T](x: T): pass",
        "def f(): a: lambda: [x async for x in z]", "async def f(): a: lambda: [x async for x in z]",
        "def f(): a: lambda: await x", "def f(): a: f(x=1,x=2)", "def f(): a: [x async for x in xs]",
        "def f():\n def g(): nonlocal x\n x=1", "class C:\n def f(self): nonlocal __class__",
        "def f(): global x; x = 1", "def f(a, /, *b, c, **d): return a",
        "async def f():\n yield x\n return", "async def f(): return await g()",
        "while p:\n try: pass\n except* E:\n  while x: break", "for i in xs: continue",
        "from __future__ import annotations\nx:f(a=1,a=2)", "match s:\n case [a,b]: pass",
        "match s:\n case x if y:pass\n case _:pass", "def f(): yield from xs",
    ]
    for name in ("π", "𐐀", "x"):
        scope.extend((f"def f({name}, /, *, {name}): pass", f"def f():\n nonlocal {name}",
                      f"def f({name}): global {name}", f"({name}:=0)\nglobal {name}",
                      f"{name}=1\nglobal {name}", f"def f():\n {name}\n global {name}"))
        compiler.extend((f"{name}=0; return {name}", f"match x:\n case [{name},{name}]: pass"))
    for kind, bodies in (("scope", scope), ("compile", compiler), ("accepted", valid)):
        for body in bodies:
            for mode in ("exec", "single"):
                if mode == "single" and "\n" in body and any(
                        line and not line[0].isspace() and not line.startswith(("else:", "except"))
                        for line in body.splitlines()[1:]):
                    continue
                for nl in ("\n", "\r\n"):
                    yield kind, mode, (body.replace("\n", nl) + nl).encode()
    for name in ("a", "β", "𐐀"):
        for kind, expr in (("scope", f"lambda {name}, {name}: 1"),
                           ("scope", f"[({name}:=1) for {name} in xs]"),
                           ("compile", f"f({name}=1, {name}=2)"),
                           ("compile", f"await {name}"), ("compile", f"(yield {name})"),
                           ("accepted", f"[({name}:=1) for z in xs]")):
            for mode in ("eval", "exec", "single"):
                yield kind, mode, expr.encode()
    for suffix, kind in (("return 1", "compile"), ("break", "compile"), ("nonlocal x", "scope"),
                         ("def f(x,x): pass", "scope"), ("f(a=1,a=2)", "compile")):
        for tail, stage in (("", kind), ("\nx =", "parse"), ("\n0o8", "scan"), ("\n)", "scan"),
                            ("\nif q", "parse"), ("\ndef g(z,z): pass", "scope")):
            yield stage, "exec", ("print(19)\n" + suffix + tail + "\n").encode()
        yield "decode", "exec", b"# coding: utf-8\n" + suffix.encode() + b"\nx=\xff\n"


def target_cases():
    # Compiler checks run after AST construction and scope resolution.
    for prefix in ("", "def f():\n ", "async def f():\n ", "while True:\n "):
        for body in ("__debug__ = 3", "del __debug__"):
            for tail in ("", "  # π🌿\r\n"):
                yield "compile", "exec", (prefix + body + tail).encode()
    groups = {
        "accepted": ("D", "a.D", "D.a=3", "del D.a", "a[D]=3", "del a[D]", "del a.D",
                     "a.D += 1", "import D as x", "import D.a as m", "from x import D as y",
                     "from D import x", "global D", "def f(): x: (D:=1)", "def f(): x: lambda D:1",
                     "def f(): x: [1 for D in xs]", "def f(): x: f(D=1)", "class C: __debug=3",
                     "from __future__ import annotations\nx: f(D=1)", "match v:\n case C.D: pass"),
        "compile": ("D += 1", "D: int", "(D): int", "D: int=1", "a.D = 1", "a.D: int",
                    "a.D: int=1", "x=D=1", "π, D=1,2", "x,*D=xs", "del π,D", "del (D,)",
                    "(D:=3)", "[D:=x for x in y]", "[x for D in y]", "[x for a.D in y]",
                    "[x for x in y if (D:=1)]", "for D in x: pass", "with f() as D: pass",
                    "try: pass\nexcept E as D: pass", "try: pass\nexcept* E as D: pass",
                    "def D(): pass", "async def D(): pass", "@foo\ndef D(π): pass",
                    "class D: pass", "type D=int", "def f[D](): pass", "type T[D]=D",
                    "class C[D]: pass", "def f[*D](): pass", "def f[**D](): pass",
                    "def f(*D):pass", "def f(D): pass", "def f(D: T): pass", "lambda D: D",
                    "def f(**D):pass", "f(D=1)", "class C(D=3): pass", "import D", "import D.a",
                    "import x as D", "from x import D", "from x import a as D",
                    "def f(): (D): int", "def f(): a.D: int", "class C: D=1", "if False: D=1",
                    "D=await x", "D+=await x", "D:T=await x", "(D:=await x)", "D=f(a=1,a=2)",
                    "def D(D): pass", "def D(): break", "for D in await t: pass",
                    "match v:\n case D: pass\n case _: pass", "match v:\n case D | 1:pass",
                    "(await x).D=0", "(await x).D:T=1", "(await x).D:T", "def f[D](D):pass",
                    "def f[D](): break", "def f(D=await z): pass", "def f(D: await z):pass",
                    "class D: return 1", "D=1;del D", "del D;D=2", "import x as D;global D",
                    "print(73)\nD=2", "__ｄebug__=1"),
        "scope": ("nonlocal D", "def f(): nonlocal D", "D=1\nglobal D", "D=1\nnonlocal x",
                  "def f(D,D):pass", "def f(D):global D", "[D:=x for D in z]"),
        "parse": ("D=1\nif x", "del D\nx="),
        "scan": ("D=1\n0o9", "del D\n)"),
    }
    for pattern in ("D", "[D,D]", "[D,x,x]", "[x,x,D]", "[D,*x,*y]", "[*D]", "{'x': x, **D}", "C(D=x)", "C(a=D)", "1 as D"):
        groups["compile"] += (f"match v:\n case {pattern}:pass",)
    for kind, bodies in groups.items():
        for body in bodies:
            text = body.replace("D", "__debug__")
            yield kind, "exec", text.encode()
            if "\n" not in text:
                yield kind, "single", (text + " # β\r\n").encode()
    for text in ("lambda __debug__: 1", "(__debug__:=1)", "[1 for __debug__ in xs]"):
        yield "compile", "eval", text.encode()


def context_check(stage, adapter, rows, cases=context_cases):
    from test_ast import compare as compare_ast, expand
    counts = Counter()
    name = "β-probe.py"
    for i, (kind, mode, raw) in enumerate(dict.fromkeys(cases())):
        label = f"context-{i}-{mode}"
        def observe(flags):
            return json.loads(json.dumps(REF["observe"](raw, name, mode, flags)))
        parsed, compiled = observe(ast.PyCF_ONLY_AST), observe(0)
        if (compiled["status"] == "accepted") != (kind == "accepted"):
            raise ValueError((label, raw, compiled))
        launches = REF["cli"](stage, raw, compiled) if mode == "exec" and kind != "accepted" else {}
        check(stage, adapter, rows, counts, raw, label, kind, name, parsed, compiled, launches, mode)
        path = stage / "diag.py"
        if parsed["status"] != "accepted":
            expected = (1, b"", b"blood failure: coral.SourceError\n") if kind == "decode" else FAILURE
            result = run(adapter, path, "input", mode, "0")
            if result != expected:
                raise ValueError((label, raw, result))
            continue
        rc, out, err = run(adapter, path, "input", mode, "0")
        if rc or err:
            raise ValueError((label, raw, rc, err))
        sample = json.loads(out, object_pairs_hook=oracle.unique)
        tree = compile(raw, name, mode, ast.PyCF_ONLY_AST, dont_inherit=True)
        compare_ast(label, oracle.tree(tree), expand(sample["tree"]))
        if sample["valid_context"] != (kind == "accepted"):
            raise ValueError((label, raw, sample["valid_context"]))
        counts["trees"] += 1
        if mode == "exec" and kind == "accepted":
            for args in ((FILE,), ("-c", raw.decode())):
                r = subprocess.run([ROOT / "build/coral", *args], cwd=stage, env=REF["ENV"],
                                   stdin=subprocess.DEVNULL, capture_output=True, timeout=10)
                if (r.returncode, r.stdout, r.stderr) != FAILURE:
                    raise ValueError((label, args, r))
                counts["unsupported"] += 1
    return counts


def alias_cases():
    for codec in ("utf8", "UTF8", "u8", "utf", "cp65001", "utf8-ucs2", "utf8-ucs4"):
        for nl in ("\n", "\r\n"):
            for body in ("x=", "if π", "__debug__=3", "pass", "0o8"):
                for tail in (b"\xc2", b"\xe2\x80", b"\xf0\x90\x80", b"\xff", b"\xc2\n"):
                    yield (f"# coding:{codec}{nl}{body}{nl}#").encode() + tail
    for body in (" x=1", "if True:\npass", "try:pass", "if x:\n  pass", "if x:\n pass\n y=",
                 "x=\\", "x=(", "if x:\n# foo", "x=\n#ok", "x=\n0o8", "return 1\nif q",
                 "try:\n pass\nexcept E:", "def f(a,a):pass", "f'{}'", "1 +", "a+b=3",
                 "def f():", "if x:", "print(73)\nx=", "x=1\nif q"):
        yield (f"# coding:utf8\n{body}\n#").encode() + b"\xe2\x80"


def handler_cases():
    for alias in ("utf8", "utf", "UTF8", "cp65001", "u8", "utf8-ucs2", "utf8-ucs4"):
        for body in ("try: pass", "try:\n pass"):
            for after in ("", "pass\n", "x=1\n", "# hi\n", "finally: pass\n"):
                for newline in ("\n", "\r\n"):
                    prefix = f"# coding:{alias}\n{body}\n{after}".replace("\n", newline)
                    for tail in (b"#\xc2", b"#\xe2\x80", b"#\xf0\x90\x80"):
                        yield prefix.encode() + tail
    # A real dedent may have the same end offset as a synthetic one.
    for body in ("def f():\n try: pass", "def f():\n if q:", "match v:\n case _:"):
        for after in ("", "# comment\n", "pass\n", "x=(\n"):
            for newline in ("\n", "\r\n"):
                prefix = f"# coding:utf8\n{body}\n{after}".replace("\n", newline)
                yield prefix.encode() + b"#\xc2"


def handler_check(stage, adapter, rows):
    name = "β-probe.py"
    counts = Counter()
    for i, data in enumerate(handler_cases()):
        observed = observe_bytes(data, name)
        syntax = observe_bytes(data, name, ast.PyCF_ONLY_AST)
        launches = REF["cli"](stage, data, observed)
        check(stage, adapter, rows, counts, data, f"retry-{i}", "decode", name,
              json.loads(json.dumps(syntax)), json.loads(json.dumps(observed)), launches)
        rc, out, err = run(adapter, stage / "diag.py", "syntax", name, "exec")
        if rc or err or out.strip() != rows[-1][2]:
            raise ValueError(("syntax", data, rc, err, out))
        if launches["file"]["stderr"].startswith("Traceback"):
            counts["tracebacks"] += 1
    return counts


def alias_check(stage, adapter, rows):
    # A file decoder traceback remains distinct from the compile(bytes) error.
    raw = b"# coding:utf8\nx=\n#\xe2\x80"
    name = "β-probe.py"
    result = observe_bytes(raw, name)
    parsed = observe_bytes(raw, name, ast.PyCF_ONLY_AST)
    counts = Counter()
    check(stage, adapter, rows, counts, raw, "alias", "decode", name,
          json.loads(json.dumps(parsed)), json.loads(json.dumps(result)), {})
    ref = REF["cli"](stage, raw, result)["file"]
    cli(stage, raw, {"file": ref}, True, counts)
    reason = "'utf-8' codec can't decode bytes in position 0-1: unexpected end of data\n"
    traceback = ('Traceback (most recent call last):\n  File "<frozen codecs>", line 322, in decode\n'
                 'UnicodeDecodeError: ' + reason)
    actual = subprocess.run([ROOT / "build/coral", FILE], cwd=stage, env=REF["ENV"],
                            capture_output=True, stdin=subprocess.DEVNULL, timeout=10)
    if (ref["status"], ref["stdout"], ref["stderr"]) != (1, "", traceback):
        raise ValueError(ref)
    if (actual.returncode, actual.stdout, actual.stderr) != (1, b"", traceback.encode()):
        raise ValueError(actual)
    counts["tracebacks"] += 1
    for i, data in enumerate(alias_cases()):
        if data == raw:
            continue
        observed = observe_bytes(data, name)
        syntax = observe_bytes(data, name, ast.PyCF_ONLY_AST)
        launches = REF["cli"](stage, data, observed)
        check(stage, adapter, rows, counts, data, f"alias-{i}", "decode", name,
              json.loads(json.dumps(syntax)), json.loads(json.dumps(observed)), launches)
        if launches["file"]["stderr"].startswith("Traceback"):
            counts["tracebacks"] += 1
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
                      FILE, item["ast"], item["compile"], item["cli"], item["mode"])
                # Compare the actual parser and compiler boundary separately.
                if item["stage"] in ("parse", "scope", "compile", "valid"):
                    observed = run(adapter, stage / "diag.py", "frontend", item["mode"], "12", "0")
                    if item["stage"] == "parse":
                        if observed != FAILURE:
                            raise ValueError(item["id"])
                    elif observed[0] or observed[2] or json.loads(observed[1])["valid"] != (item["stage"] == "valid"):
                        raise ValueError(item["id"])
            deferred = deferred_check(stage, adapter)
            competing = competing_check(stage, adapter, rows)
            syntax = parser_check(stage, adapter, rows)
            headers = parser_check(stage, adapter, rows, header_cases)
            context = context_check(stage, adapter, rows)
            targets = context_check(stage, adapter, rows, target_cases)
            alias = alias_check(stage, adapter, rows)
            retry = handler_check(stage, adapter, rows)
            ranges = order_check(stage, adapter, rows, ranges=True)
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
    # Bound the compiler's live generated test source. Each invocation
    # validates its complete verdict count before the next batch runs.
    for start in range(0, len(rows), 600):
        with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
            vm(Path(folder), rows[start:start+600], check_accepted=True)
    print(json.dumps(dict(public=public, generated=extra, malformed=malformed, ordered=ordered, cookies=cookies,
                          syntax=syntax, headers=headers, context=context, targets=targets, alias=alias,
                          retry=retry, deferred=deferred,
                          competing=competing, ranges=ranges, vm=len(rows))))


if __name__ == "__main__":
    main()
