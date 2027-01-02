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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import codec_registry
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


if __name__ == "__main__":
    oracle.reference()
    suite, result = check()
    single_tables.run_tables(suite)
    print(json.dumps(result))
