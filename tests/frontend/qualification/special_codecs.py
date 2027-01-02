"""Direct decoder differential checks and separate source-cookie applicability."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile
import warnings

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import codec_registry
import single_tables
from probe import oracle, require

NAMES = ("utf-7 raw-unicode-escape unicode-escape idna utf-16-be utf-16-le utf-16 punycode "
         "utf-32-be utf-32-le utf-32 undefined cp037 cp1026 cp1140 cp273 cp424 cp500 cp875").split()


def vectors():
    for name in NAMES:
        yield name, b"", []
        yield name, f"# coding:{name}\nx=1\n".encode(), []
    for name in NAMES[:11]:
        for text in ["abc", "λπ", "Bücher", "𐀀ß", "日本", "é🚲", "café.net"]:
            yield name, text.encode(name), []
    for name in NAMES[4:7]+NAMES[8:11]:
        for raw in (b'\x00', b'\xff\xfe\x00', b'\xd8\x00\x00\x01', b'\x00\xd8', b'abcd', b'\x00\xdc'):
            yield name, raw, []
    for raw in [b'+', b'+!', b'+A-', b'+AEI', b'+AAB-', b'+AAB', b'\x80', b'+-', b'+AEI+AA-']:
        yield "utf-7", raw, []
    yield "utf-7", b'x+-+AOk-!', [1, 3, 8, 9]
    yield "utf-7", b'+AOkA6Q-', [4, 8]
    for name in NAMES[1:3]:
        for raw in [b'\\', b'\\U', br'\u01', br'\U1234', br'\Uffffffff', br'\N{}', br'\N', br'\N{ABC}',
                    br'\N{LATIN CAPITAL LETTER C}', br'\x3G', br'\n\0\377', b'\\\n\r', br'\\\u00e9', b'\xff']:
            yield name, raw, []
        yield name, br'a\u00e9x', [1, 7, 8]
    for raw in [b'#', b'z', b'\xff', b'abc-', b'hello', b'fiqs8s']:
        yield "punycode", raw, []
    for raw in [b'xn--', b'xn--#', b'xn--a', b'xn--abc', b'xn--a-', b'xn--z', b'XN--BCHER-KVA', b'\xff']:
        yield "idna", raw, []
    for label in ("ß", "faß", "BÜCHER", "Ａ", "Σ", "á", "aא", "אa", "א12", "😀", "Å", "가",
                  "\u00ad", "\u200e", "\uffff", "\u3000", "a\u00ad", "xn--ß", "שלום", "בב"):
        yield "idna", b"xn--"+label.encode("punycode"), []
    yield "idna", b'.xn--bcher-kva.', [1]+[14]*6+[15]
    yield "utf-16", "a🚲".encode("utf-16"), [4, 8]
    yield "utf-32", "a🚲".encode("utf-32"), [8, 12]


def check(index, name, raw, offsets):
    code = NAMES.index(name)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            text = raw.decode(name)
        except UnicodeError as error:
            at = getattr(error, "start", 0)
            body = f"""
    let result = try decode_special(bytes, {code}, mut ends)
    assert result is .Err(.InvalidSequence({at}))
    assert ends.len() == 0
    let expected = std.enc.hex_decode_vec("{str(error).encode().hex()}")?
    assert special_reason(bytes, {code}, {at}) == std.text.from_utf8_slice(expected)?
"""
        else:
            body = f"""
    let value = decode_special(bytes, {code}, mut ends)?
    let expected = std.enc.hex_decode_vec("{text.encode().hex()}")?
    assert value == std.text.from_utf8_slice(expected)?
    assert ends.len() == {len(text)}
    let last: u64 = 0
    for end in ends {{ assert last <= end && end <= bytes.len(); last = end }}
"""
            for i, end in enumerate(offsets):
                body += f"    assert ends[{i}] == {end}\n"
    return f"""
test "special {index} {name}" {{
    let bytes = std.enc.hex_decode_vec("{raw.hex()}")?
    let ends: Vec<u64> = []
{body}
}}
"""


def ebcdic(code, name):
    values = "".join(f"{point & 0xffff:04x}" for point in single_tables.points(name))
    return f"""
test "ebcdic {code}" {{
    let expected = std.enc.hex_decode_vec("{values}")?
    for i in 0..256 {{
        let point = expected[i*2].to_u32()*256+expected[i*2+1].to_u32()
        let ends: Vec<u64> = []
        let result = try decode_special([i.to_u8()], {code}, mut ends)
        if point == 65535 {{
            assert result is .Err(.InvalidSequence(0))
        }} else {{
            let text = ""
            text.push_char(std.text.Char(point))
            assert result is .Ok(value) && value == text
            assert ends.len() == 1 && ends[0] == 1
        }}
    }}
}}
"""


def applicability():
    # This section characterizes the oracle interfaces. It does not count
    # as a Coral parser or execution comparison.
    modes = Counter()
    files = Counter()
    tests = []
    rows = list(codec_registry.inventory())
    require(codec_registry.manifest(rows) == codec_registry.REGISTRY.read_text(), "registry")
    with tempfile.TemporaryDirectory() as tmp:
        for label, _, _, name, *_ in rows:
            if name not in NAMES and name not in {"nontext", "unavailable"}:
                continue
            family = "special" if name in NAMES else name
            check = "assert special_name(\" " + label + " \") is "
            if name in NAMES:
                code = NAMES.index(name)
                check += f'.Some({code}); assert special_label({code}) == "{name}"'
            else:
                check += ".None"
            tests.append(f'test "label {label}" {{ {check} }}')
            header = f"# coding:{label}\n".encode()
            for mode in ("exec", "eval", "single", "func_type"):
                raw = header+(b"(a)->b\n" if mode == "func_type" else b"42\n")
                for mask in ((1024,) if mode == "func_type" else (1024, 0)):
                    outcome = codec_registry.outcome(
                        lambda: compile(raw, "source", mode, mask, dont_inherit=True))
                    modes[f"{family}-{mode}-{outcome}"] += 1
            # Only a fixed print control is launched.
            result = single_tables.single_byte.launch(Path(tmp), [sys.executable, "-ISB"],
                                                       header+b"print(6*7)\n")
            status, out, err = result
            require(status in (0, 1) and out in ("", "34320a") and bool(err) == bool(status), result)
            files[f"{family}-{status}-" + ("42" if out else "empty")] += 1
        for name in NAMES[12:]:
            # Neither raw comment nor legal initial whitespace before it
            # can introduce an EBCDIC comment or string in compile(bytes).
            require(b" \t\f\n\r#".decode(name) == "\x80\x8d\x0c\x8e\r\x83", name)
            raw = f"#coding:{name}\n".encode()+"\nprint(6*7)\n".encode(name)
            require(codec_registry.outcome(lambda: compile(raw, "sample", "exec")) == "SyntaxError", name)
            result = single_tables.single_byte.launch(Path(tmp), [sys.executable, "-ISB"], raw)
            require(result == [0, "34320a", ""], (name, result))
    # UTF-32 always requires at least one NUL per scalar, rejected before
    # cookie decoding on compile(bytes). UTF-16 has successful counterexamples.
    for name in NAMES[8:11]:
        raw = f"#coding:{name}\n".encode()+"42\n".encode(name)
        try:
            compile(raw, "source", "exec")
        except SyntaxError as error:
            require(error.msg == "source code string cannot contain null bytes", error)
        else:
            raise ValueError(name)
    for mode, raw in [("eval", b"#coding:u16\n"), ("eval", b"\t#coding:unicodebigunmarked\n"),
                      ("eval", b"#coding:utf_16le\npass\n"), ("single", b"#coding:punycode \npass\n-")]:
        for mask in (1024, 0):
            compile(raw, "source", mode, mask, dont_inherit=True)
    expected = Counter()
    for mode in ("exec", "eval", "single", "func_type"):
        repeat = 1 if mode == "func_type" else 2
        for family, count in (("special", 50), ("nontext", 18), ("unavailable", 6)):
            expected[f"{family}-{mode}-SyntaxError"] = count*repeat
        expected[f"special-{mode}-ok"] = 7*repeat
    require(modes == expected, modes)
    require(files == {"special-0-empty": 33, "special-1-empty": 17, "special-0-42": 7,
                      "nontext-1-empty": 18, "unavailable-1-empty": 6}, files)
    return tests, modes, files


def suite():
    tests = [check(i, *row) for i, row in enumerate(vectors())]
    tests.extend(ebcdic(i, name) for i, name in enumerate(NAMES) if i >= 12)
    return tests


if __name__ == "__main__":
    oracle.reference()
    labels, modes, files = applicability()
    tests = suite()+labels
    require(len(tests) == 317, "decoder groups")
    single_tables.run_tables(tests)
    print(json.dumps({"groups": len(tests), "bytes": 7*256, "oracle_modes": modes,
                      "oracle_files": files, "ebcdic_files": 7}))
