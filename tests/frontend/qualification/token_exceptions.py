"""Public tokenize exception arguments, independent of complete record checks.

No byte input is executed. Reuse the original selectors; an unavailable
record stream stays unavailable even when its exception is now exact.
"""
from collections import Counter
import io
import json
from pathlib import Path
import sys
import tokenize
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import codec_registry
import further
import public_invalid
import public_lines
import single_tables
import special_edges
import special_sources
import tokens as scanner
from probe import inventory, oracle, reference, require


def accepted(raw, mode):
    return reference(raw, mode, 1024 if mode == "func_type" else 0)[0] is not None


def selected():
    for raw, _ in public_invalid.cases():
        yield "public_invalid", raw
    for raw in scanner.UNAVAILABLE.values():
        yield "scanner", raw
    # Multiple grammar roots reuse some byte inputs. Public tokenize
    # has no grammar mode; use the original distinct-input denominator.
    authored = dict.fromkeys(raw for _, _, mode, raw, _ in inventory(False) if accepted(raw, mode))
    require(len(authored) == 51, "authored selection drift")
    for raw in authored:
        yield "authored", raw
    for mode, raw in special_sources.inputs():
        if accepted(raw, mode):
            yield "special_sources", raw
        elif b"idna" in raw.lower():
            yield "rejected_idna_sources", raw
    for raw in [*special_edges.inventory(), *special_edges.additional()]:
        if accepted(raw, "exec"):
            yield "special_edges", raw
        elif b"idna" in raw.lower():
            yield "rejected_idna_edges", raw
    for raw, _ in public_lines.cases():
        yield "public_lines", raw
    for raw in (b"x\r\r", b"x\r\r\n", b"x\r\ry"):
        yield "public_lines", raw
    for raw in (b'"', b'(', b'\x00', b"'x", b'\\ '):
        yield "reachability", raw
    for label, _, _, name, *_ in codec_registry.inventory():
        if name in {"nontext", "unavailable", "idna", "undefined"}:
            yield "registry", f"# coding:{label}\nx=1\n".encode()
    for raw in [b"x\n\t 0b2", b"x\n0b102", b"0o999", b"0x_", "π=1e+".encode(),
                "é\x04".encode(), b"\t a=0xZZ", b"\\", b"x\\\n", b"x\\\r\n",
                b"\n(\nfoo\n", b'x = """unterminated', b"x=u'abc", b" #a\n#\xff",
                b"\xef\xbb\xbf#coding:UTF8\n", b"\xef\xbb\xbf#coding:xyz\n",
                b"#coding:IDNA\n#\xff\n", b"#coding:idna\xff\n",
                b"\n\ty\x00", b"#valid\n\n#\x00\n", b"\x00# coding:utf8\n"]:
        yield "boundary", raw


def exception(raw):
    try:
        list(tokenize.tokenize(io.BytesIO(raw).readline))
    except (tokenize.TokenError, UnicodeError, SyntaxError, LookupError) as error:
        if isinstance(error, tokenize.TokenError):
            message, (line, column) = error.args
            require(type(error.args[1]) is tuple, "location shape")
            return type(error).__name__, message, line, column
        if isinstance(error, IndentationError):
            return type(error).__name__, *error.args
        message, = error.args
        return type(error).__name__, message, None, None
    return None


def generate(start, rows):
    blocks = bytearray()
    bounds = []
    for raw, error in rows:
        name, message, line, column = error or ("", "", None, None)
        bounds.append(len(blocks))
        blocks.extend(raw)
        bounds.append(len(blocks))
        blocks.extend(name.encode())
        bounds.append(len(blocks))
        blocks.extend(message.encode())
        bounds.extend([len(blocks), line or 0, column or 0])
    return f"""
test "public token exceptions {start}" {{
    let data = std.enc.hex_decode_vec("{blocks.hex()}")?
    let spec: Vec<u64> = {bounds}
    for i in 0..{len(rows)} {{
        let j = i*6
        let raw = data[spec[j]..spec[j+1]]
        let result = token_exception(raw)?
        if spec[j+1] == spec[j+2] {{ assert result.is_none(); continue }}
        let .Some(issue) = result else {{ assert false; return }}
        assert issue.category == std.text.from_utf8_slice(data[spec[j+1]..spec[j+2]])?
        assert issue.message == std.text.from_utf8_slice(data[spec[j+2]..spec[j+3]])?
        assert issue.indentation.is_none()
        if spec[j+4] == 0 {{ assert issue.location.is_none(); continue }}
        let .Some(pos) = issue.location else {{ assert false; return }}
        assert pos.line == spec[j+4] && pos.column == spec[j+5]
    }}
}}
"""


def check():
    errors, controls, classes = Counter(), Counter(), Counter()
    cases, unique = [], set()
    for group, raw in selected():
        error = exception(raw)
        if error:
            errors[group] += 1
            classes[error[0]] += 1
            unique.add(raw)
        else:
            controls[group] += 1
        cases.append((raw, error))
    result = dict(errors=errors, classes=classes, controls=controls,
                  distinct_errors=len(unique), observations=len(cases))
    require(errors == dict(public_invalid=32, scanner=2, authored=1, special_sources=9,
                           special_edges=32, public_lines=3, reachability=5, registry=26,
                           boundary=21, rejected_idna_sources=11, rejected_idna_edges=27), result)
    require(controls == dict(public_invalid=21, authored=50, special_sources=44,
                             special_edges=83, public_lines=35), result)
    require(classes == dict(TokenError=62, UnicodeError=55, LookupError=18, SyntaxError=34),
            result)
    require(len(unique) == 166 and len(cases) == 402, result)
    return [generate(i, cases[i:i+6]) for i in range(0, len(cases), 6)], result


def review_cases():
    # This catch-up batch contains the 50 non-conversion occurrences.
    # The two f"{x!}" controls use the public field hook in integration.
    for prefix in (b"", b"# first\r\n"):
        for body in (b"(", b"1 + (\n", b"    (\n", b'"x', b'"""hi', b"b'abc",
                     b"x=\\", b"x=\\\n", b"\xff", b"x=\0", b"x\x01", b'f"{"', b'f"{x"',
                     b"f'''{x}", b"x=1_\n", b"0b2", b"1e+", b"if 1:\n  x\n y\n",
                     b"if 1:\n\tx\n        y\n", b"#coding:no_codec\n",
                     b"\xef\xbb\xbf#coding:latin-1\n", b")", b"([)]", b"0x_", b"1e_"):
            yield prefix+body


def neighbors():
    for body in (b"if 1:\n  x\n yyy=1 #hi\n", b"if 1:\r\n  x\r\n y\r\n",
                 b"if 1:\n  x\n y", "if 1:\n  x\n ππ\n".encode(),
                 b"if 1:\n\tx\n        yabc\n", b"if 1:\n        x\n\tz\r\n",
                 b" \\", b"x=\\\r\n", b"x=\\\r", b'fr"{x"', b'f"{"\n', b'f"x}',
                 b'f"abc', b'f"{{', b"([)", b"](", b"("*201, b"]", b"}", b")x",
                 b")\n  x", b"([))\n", b"{(])", b"[(])\n", b"()])"):
        yield body


def indentation_test(index, raw, error):
    category, message, (filename, line, offset, text, end_line, end_offset) = error
    require((filename, end_line, end_offset) == ("<string>", None, None), error)
    return f"""
test "public indentation {index}" {{
    let raw = std.enc.hex_decode_vec("{raw.hex()}")?
    let .Some(issue) = token_exception(raw)? else {{ assert false; return }}
    let expected = std.enc.hex_decode_vec("{message.encode().hex()}")?
    assert issue.category == "{category}" && issue.message == std.text.from_utf8_slice(expected)?
    let .Some(pos) = issue.location else {{ assert false; return }}
    assert pos.line == {line} && pos.column == {offset}
    let .Some(meta) = issue.indentation else {{ assert false; return }}
    let text = std.enc.hex_decode_vec("{text.encode().hex()}")?
    assert meta.filename == "<string>" && meta.text == std.text.from_utf8_slice(text)?
    assert meta.end_lineno.is_none() && meta.end_offset.is_none()
}}
"""


def recheck(stage, exe):
    samples = [*review_cases(), *neighbors()]
    require(len(samples) == 75, "token follow-up drift")
    rows, tests, records = [], [], []
    counts = Counter()
    for i, raw in enumerate(samples):
        issue = exception(raw)
        counts[issue[0] if issue else "no_error"] += 1
        if issue and issue[0] in ("IndentationError", "TabError"):
            tests.append(indentation_test(i, raw, issue))
        else:
            rows.append((raw, issue))
        if issue is None:
            wire, n = further.token_wire(exe, stage/"case.py", raw)
            counts["records"] += n
            records.append((raw, wire))
            if b")" in raw or b"]" in raw or b"}" in raw:
                require(not accepted(raw, "exec"), "mismatched closer compiled")
                tests.append(f'test "strict closer {i}" {{ '
                             f'assert (try scan(source_bytes({list(raw)})?)) is .Err(.Layout) }}')
                counts["strict"] += 1
    # Empty conversions are public token streams despite parse rejection.
    for i, raw in enumerate((b'f"{x!}"', b'rf"{x!}"')):
        require(exception(raw) is None and not accepted(raw, "exec"), raw)
        wire, n = further.token_wire(exe, stage/"case.py", raw)
        rows.append((raw, None))
        records.append((raw, wire))
        counts["fields"] += 1
        counts["field_records"] += n
    tests.extend(generate(i+1000, rows[i:i+6]) for i in range(0, len(rows), 6))
    adapter = (single_tables.ROOT/"tests/frontend/parser_adapter.blood").read_text()
    start = adapter.index("@derive(std.Json)\nstruct PublicToken")
    code = adapter[start:adapter.index("namespace coral.parser_test", start)]
    groups = [further.record_test(records[i:i+3], i) for i in range(0, len(records), 3)]
    groups[0] = code + groups[0]
    require(counts == dict(fields=2, field_records=18, records=94, TokenError=45, no_error=15, strict=12,
                           IndentationError=6, SyntaxError=5, TabError=4), counts)
    return tests+groups, counts


def eof_checks():
    cases = []
    for prefix in ("", "# lead\r\n"):
        for body in ("π=\\", "π=\\\n", "x\\\n  y\\", "x\\\n  y\\\r\n",
                     "x\\\n\\\n", "(x\n  y\\", "\\\nx=\\", "if 1:\n x=\\",
                     "(", "x=\\\n  (", 'f"{x}"+(', 'f"{x', 'f"{', 'f"{x + (',
                     'π=f"{π', 'f"{x\r\n', 'f"{x\n  \\', 'f"{x\n# end',
                     'f"""a\n{x', 'f"""a\n{x\n', 'f"{x}"+f"{x', '(\nf"{x',
                     "x\\\n  f'{π", 'f"{f\'{x'):
            raw = (prefix+body).encode()
            issue = exception(raw)
            require(issue and issue[:2] == ("TokenError", "unexpected EOF in multi-line statement"),
                    (raw, issue))
            cases.append((raw, issue))
    require(len(cases) == 48, "EOF control count")
    return [generate(i+2000, cases[i:i+6]) for i in range(0, len(cases), 6)], len(cases)


def malformed_joins():
    samples = ["a\\ z", "  \\foo", "\\\n\\ z", 'f"{x\n  \\λx']
    for name in ("λ", "z", "界", "𐀀"):
        for suffix in ("\\ a", " \\xyz", "\\λx\r\n", "\\ bad\nnext", "\\\na\\ z"):
            samples.append(name+suffix)
    cases = []
    for text in samples:
        raw = text.encode()
        issue = exception(raw)
        require(issue and issue[:2] == ("TokenError", "unexpected character after line continuation character"),
                (raw, issue))
        cases.append((raw, issue))
    require(len(cases) == 24, "malformed join control count")
    return [generate(i+3000, cases[i:i+6]) for i in range(0, len(cases), 6)], len(cases)


if __name__ == "__main__":
    oracle.reference()
    suite, result = check()
    with tempfile.TemporaryDirectory(dir=single_tables.ROOT/"build") as folder:
        stage = Path(folder)
        extra, result["followup"] = recheck(stage, single_tables.build_adapter(stage))
    eof, result["eof"] = eof_checks()
    joins, result["joins"] = malformed_joins()
    single_tables.run_tables(suite+extra+eof+joins)
    print(json.dumps(result))
