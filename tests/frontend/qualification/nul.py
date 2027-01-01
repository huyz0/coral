"""Embedded-NUL refusal and diagnostic differential. Run after release build."""
import ast
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arms
import engine
import multibyte
import western
from probe import NAME, ROOT, compare_issue, inventory, invoke, oracle, reference, require
from single_byte import launch


def files():
    baseline = [raw for _, key, _, raw, _ in inventory(False) if key == "bytes-5"]
    require(baseline == [b"x = 1\0"], baseline)
    yield "bytes-5", baseline[0]
    for _, raw in western.cases():
        if 0 in raw:
            yield "western", raw
    for command, raw in multibyte.launches():
        if 0 in raw:
            require(not command, "NUL cannot be passed in argv")
            yield "multibyte", raw
    for raw in (
        b"\0", b"\0\n\0", b"#\0coding: bogus", b"  \t\f# hi \0ignored", b"#\0\xff",
        b"print(1)\rprint(2)\r#abc\0x", b"print(1)\r\n#\0", "print(1)\n# π 🐍\0".encode(),
        b"\xef\xbb\xbf#abc\0", b"\xef\xbb\xbf#\xff\0", b"# coding: bogus\n\0",
        b"\xef\xbb\xbf# coding: latin1\n\0", b"# coding: cp1252\n#\x80\0",
        b"# coding: latin-1\n#\xff\0", b"# coding: big5\n#\xa4\x40\0",
        b"# coding: shift_jis\n#\x82\xa0\0", b"# coding: shift_jis\n#\x82\0",
        b"# coding: shift_jis\nprint(1)\n#\0\x81", b"# coding: big5\n#\0\n#\x81",
        b"# coding: utf8\n#\0\xe1", b"# coding: cp1252\n#\0\x81", b"# coding: ascii\n#\0\xff",
        b"print(1)\n#\xff\0", b"x=\n#\0", b"  x=1\n\0", b"1+)\n\0", b"'unterminated\n\0",
        b"if True:\n\0", b"(\n\0", b"'''\n\0",
    ):
        yield "additional", raw


def api(exe, path, raw, mode, flags=0):
    entries, wires = [], []
    for lane, bit in (("syntax", ast.PyCF_ONLY_AST), ("diagnostic", 0)):
        if not bit and mode == "func_type":
            continue
        mask = bit | flags
        _, error, _ = reference(raw, mode, mask)
        require(error["args"] == ["source code string cannot contain null bytes"], error)
        require(invoke(exe, path, "frontend", mode, "12", str(mask))[0] == "refused", (raw, mask))
        status, wire = invoke(exe, path, lane, NAME, mode, *([str(flags)] if flags else []))
        require(status == "ok", (raw, lane, status))
        actual = json.loads(wire, object_pairs_hook=oracle.unique)
        require(actual["stage"] == "decode" and compare_issue(error, status, actual) == "match",
                (raw, mask, actual, error))
        for change in ({"filename": NAME}, {"lineno": 0}, {"args": error["args"] + [None]}):
            require(compare_issue(error | change, status, actual) != "match", change)
        entries.append((raw, mode, 12, mask, False, False, 0))
        wires.append(wire)
    return entries, wires


def check(stage, exe):
    totals = Counter()
    checks, typed, renders = [], [], []
    path = stage/"input.py"
    for group, raw in files():
        path.write_bytes(raw)
        require(invoke(exe, path, "records")[0] == "refused", (group, raw))
        checks.append(api(exe, path, raw, "exec"))
        if group == "bytes-5":
            for mode in ("eval", "single", "func_type"):
                checks.append(api(exe, path, raw, mode))
            typed.append(api(exe, path, raw, "exec", ast.PyCF_TYPE_COMMENTS))
        expected = launch(stage, [sys.executable, "-ISB"], raw)
        actual = launch(stage, [ROOT/"build/coral"], raw)
        require(expected[:2] == [1, ""] and actual == expected, (raw, expected, actual))
        err = bytes.fromhex(expected[2]).replace(bytes(stage/"sample.py"), b"sample.py")
        renders.append((raw, err))
        totals[group] += 1
    require(totals == {"bytes-5": 1, "western": 5, "multibyte": 12, "additional": 30}, totals)
    require(len(set(raw for raw, _ in renders)) == len(renders), "duplicate file")
    # A stream decoder begins one byte before the end of the cookie
    # line. Check both sides of its initial read-ahead and a later read.
    for index in (8190, 8191):
        raw = b"# coding: cp1252\n#\0\n" + b"#"*(index-3) + b"\x81"
        expected = launch(stage, [sys.executable, "-ISB"], raw)
        require(expected[:2] == [1, ""] and launch(stage, [ROOT/"build/coral"], raw) == expected, index)
    for codec, bad in ((b"cp1252", b"\x81"), (b"utf8", b"\xff"), (b"ascii", b"\xff"),
                       (b"shift_jis", b"\x81\x30"), (b"big5", b"\x81\x30")):
        raw = b"#coding:" + codec + b"\n#" + b"a"*8191 + b"\0" + bad
        expected = launch(stage, [sys.executable, "-ISB"], raw)
        require(expected[:2] == [1, ""] and launch(stage, [ROOT/"build/coral"], raw) == expected, codec)
    return checks, typed, renders, totals


def file_test(items, start):
    data, specs = bytearray(), []
    for raw, err in items:
        specs.extend([len(data), len(data)+len(raw), len(data)+len(raw)+len(err)])
        data.extend(raw)
        data.extend(err)
    return f'''
test "NUL file {start}" {{
    let data = std.enc.hex_decode_vec("{data.hex()}")?
    let spec: Vec<u64> = {specs}
    for i in 0..{len(items)} {{
        let j = i*3
        let raw = data[spec[j]..spec[j+1]]
        assert (try source_bytes(raw)) is .Err(.NullByte)
        assert (try compilation_source(raw)) is .Err(.NullByte)
        let bytes: Vec<u8> = []
        for b in raw {{ bytes.push(b) }}
        let recovered: Option<Source> = .None
        let issue: Option<Diagnostic> = if file_header(mut bytes) is .Some(bad) {{
            .Some(undeclared_byte("sample.py", 1, bad))
        }} else {{ decode_issue(bytes, .NullByte, "sample.py", true, mut recovered) }}
        assert recovered.is_none()
        let .Some(d) = issue else {{ assert false; return }}
        let out = d.render()
        assert out.len() == spec[j+2]-spec[j+1]
        for k in 0..out.len() {{ assert data[spec[j+1]+k] == out.byte(k) }}
    }}
}}
'''


def vm(checks, typed, renders):
    tests = [engine.vm_test(checks[i:i+6], i) for i in range(0, len(checks), 6)]
    test = engine.vm_test(typed, len(checks))
    call = 'input_issue(raw, "β-probe.py", mode, flags == 0)'
    require(test.count(call) == 1, "VM diagnostic helper changed")
    tests.append(test.replace(call, 'type_input_issue(raw, "β-probe.py", mode, flags == 4096)'))
    tests.extend(file_test(renders[i:i+6], i) for i in range(0, len(renders), 6))
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        engine.run_vm(Path(folder), "namespace coral\n" + "\n".join(tests), len(tests))


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        stage = Path(folder)
        checks, typed, renders, totals = check(stage, arms.build_adapter(stage))
    vm(checks, typed, renders)
    requests = sum(len(entries) for entries, _ in checks + typed)
    require(requests == 103 and len(renders) == 48, (requests, len(renders)))
    print(json.dumps(dict(requests=requests, files=totals, file_boundaries=7, strict_refusals=len(renders))))


if __name__ == "__main__":
    main()
