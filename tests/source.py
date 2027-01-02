"""Run from the repository root with python3 -I tests/source.py.

Test-only source map v1, CPython 3.12.16. Never execute a fixture. Only
numeric vectors and fixed identifiers enter the temporary Blood tests.
"""
import ast
import io
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
import os
import itertools
import json
from pathlib import Path
import re
import sys
import tokenize

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
loader = SourceFileLoader("runner", str(ROOT / "scripts/coral"))
runner = module_from_spec(spec_from_loader("runner", loader))
loader.exec_module(runner)

BOM = b"\xef\xbb\xbf"
VALID = {
    "empty": b"",
    "checkpoint-crlf": b"#" + b"a"*63 + b"\r\n" + "𐐀=1".encode(),
    "latin1-checkpoint": b"# coding: latin-1\n#" + b"\xe9"*64 + b"\r\n",
    "bom-astral": BOM + "𐐀=1\r\n".encode(),
    "signature": BOM,
    "name": "é = 1".encode(),
    "combining": "e\u0301 = 2\n".encode(),
    "astral": "# 🌊\r\nπ=1".encode(),
    "cookie": b"# -*- coding: latin-1 -*-\n\xe9=1",
    "second": b"#!/bin/python\r\n# coding=ISO_8859-1\r\n\xe9=1",
    "iso-latin": b"# coding: iso-latin-1\n\xe9=1",
    "ascii": b"\n# coding: us-ascii\na=0\n",
    "sig-cookie": BOM + b"# coding: UTF_8\nx=1",
    "statement": b"x=1\n# coding: bogus\n",
    "late": b"#\n\n# coding: bogus\n",
    "continued": b"x=(1+\r\n 2)\n",
}
for n, (nl, body) in enumerate(itertools.product(
        ["\n", "\r", "\r\n"], ["", "#\t🌊", "é=1", "a\u0301=1"])):
    VALID[f"generated-{n}"] = (body + nl + "# end" + nl).encode()

# Require the pinned compiler to confirm the rejection class before comparing
# Blood's source-level error. Exact SyntaxError locations belong to M1-11.
NEGATIVE = {
    "bom-conflict": (BOM + b"# coding: latin1", "BomConflict", "with BOM"),
    "bom-alias": (BOM + b"# coding: utf8", "BomConflict", "with BOM"),
    "retry-cookie": (b"# coding: ! coding: bad", "UnknownEncoding", "unknown encoding"),
    "unknown": (b"# coding: bogus", "UnknownEncoding", "unknown encoding"),
    "nul": (b"# coding: bogus\0", "NullByte", "null bytes"),
    "ascii-high": (b"# coding: ascii\n\xe9", "InvalidAscii", "'ascii' codec"),
}
for n, bad in enumerate([b"\xff", b"\xc0\x80", b"\xed\xa0\x80", b"\xf0\x9f",
                         b"\xf4\x90\x80\x80", b"\x80", b"\xe2("]):
    NEGATIVE[f"malformed-{n}"] = bad, "InvalidUtf8", "'utf-8' codec"
VALID["windows"] = b"# coding: cp1252\n\xe9=1"
VALID["windows-checkpoint"] = b"# coding: windows-1252\r\n#" + b"\x80\x9f"*40 + b"\r\n\x8c=1"
NEGATIVE["windows-undefined"] = b"#coding:1252\n#\x9d", "UndefinedByte", "'charmap' codec"
VALID["sjis"] = b"# coding: shift_jis\nx=1"
DEBT = {}

# compile() accepts some bytes in comments that strict UTF-8 rejects.
# Require both strict decoder refusal and a scanner-verified comment map.
COMMENTS = {"comment-first": b"#\xff\n", "comment-inline": b"x=1 #\xff\n",
                "comment-declared": b"# coding: utf-8\n#\xff\n"}

HELPER = """
namespace coral

fn check_map(raw: [u8], expected: [u8], rows: [u64]) fails { SourceError, std.Malformed } {
    let s = mapped_source(raw)?
    assert s.normalized == std.text.from_utf8_slice(expected)?
    let i: u64 = 0
    while i < rows.len() {
        let p = s.at_normalized(rows[i])?
        assert p.original == rows[i+1] && p.decoded == rows[i+2]
        assert p.line == rows[i+3] && p.column == rows[i+4] && p.utf8_column == rows[i+5]
        assert s.at_original(p.original)?.normalized == p.normalized
        assert s.at_decoded(p.decoded)?.normalized == p.normalized
        assert s.at_column(p.line, p.column)?.normalized == p.normalized
        assert s.at_utf8_column(p.line, p.utf8_column)?.normalized == p.normalized
        i += 6
    }
}
"""


def compile_case(raw):
    return compile(raw, "source.py", "exec", dont_inherit=True, optimize=0)


def reference(raw, comments=False):
    compile_case(raw)
    if comments:
        # UTF-8 error boundaries from the pinned strict decoder. Preserve
        # physical byte widths when one replacement covers several bytes.
        codec = "utf-8"
        decoded = raw.decode(codec, errors="replace")
        offsets = [0]
        while offsets[-1] < len(raw):
            start = offsets[-1]
            try:
                part = raw[start:].decode(codec)
            except UnicodeDecodeError as error:
                part = raw[start:start+error.start].decode(codec)
                for char in part:
                    offsets.append(offsets[-1] + len(char.encode()))
                offsets.append(start + error.end)
            else:
                for char in part:
                    offsets.append(offsets[-1] + len(char.encode()))
        assert len(offsets) == len(decoded)+1
    else:
        codec, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
        decoded = raw.decode(codec)
    normalized = io.StringIO(decoded, newline=None).read()
    rows = []
    for i in range(len(normalized) + 1):
        prefix = normalized[:i]
        line = prefix.count("\n") + 1
        last = prefix.rsplit("\n", 1)[-1]
        # Expand translated newlines through the physical delimiters.
        physical = i + sum(x == "\r\n" for x in re.findall(r"\r\n?|\n", decoded)[:line-1])
        before = decoded[:physical]
        rows += [len(prefix.encode()), offsets[physical] if comments else len(before.encode(codec)), len(before.encode()),
                 line, len(last), len(last.encode())]
    return list(normalized.encode()), rows


def generate():
    yield HELPER
    for name, raw in VALID.items():
        expected, rows = reference(raw)
        yield f'test "map-v1 {name}" {{ check_map({list(raw)}, {expected}, {rows})? }}'
    for name, (raw, error, fragment) in NEGATIVE.items():
        try:
            compile_case(raw)
        except SyntaxError as exc:
            if fragment not in exc.msg:
                raise
        else:
            raise ValueError(f"unexpected reference acceptance: {name}")
        yield f'test "map-v1 {name}" {{ assert (try source_bytes({list(raw)})) is .Err(.{error}) }}'
    for name, raw in COMMENTS.items():
        expected, rows = reference(raw, comments=True)
        yield (f'test "map-v1 {name}" {{ assert (try source_bytes({list(raw)})) is .Err(.InvalidUtf8); '
               f'check_map({list(raw)}, {expected}, {rows})? }}')
    for name, raw in DEBT.items():
        compile_case(raw)
        yield f'test "map-v1 {name}" {{ assert (try source_bytes({list(raw)})) is .Err(.UnsupportedEncoding) }}'


def main():
    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 16):
        raise SystemExit("requires CPython 3.12.16")
    if not sys.flags.isolated:
        raise SystemExit("use python3 -I tests/source.py")
    # Confirm the coordinate contract at both upstream surfaces.
    name = next(t for t in tokenize.tokenize(io.BytesIO(VALID["name"]).readline)
                if t.type == tokenize.NAME)
    if name.end != (1, 1) or ast.parse(VALID["name"]).body[0].targets[0].end_col_offset != 2:
        raise ValueError("unexpected token/AST columns")
    os.chdir(ROOT)
    os.environ.update(runner.environment())
    engines = ("vm",) if sys.argv[1:] == ["--vm"] else ("vm", "native")
    if sys.argv[1:] not in ([], ["--vm"]):
        raise SystemExit("usage: python3 -I tests/source.py [--vm]")
    runner.tools(native="native" in engines)
    suite = "\n".join(generate()) + "\n"
    debt = len(DEBT)
    count = len(VALID) + len(NEGATIVE) + len(COMMENTS) + debt
    report = {}
    path = ROOT / "src/source_generated_tests.blood"
    with path.open("x") as stream:
        try:
            stream.write(suite)
            stream.flush()
            for engine in engines:
                output = runner.output(runner.BLOOD, "test", "--engine", engine,
                                       "-k", "map-v1", "--json")
                runner.blood_counts(json.loads(output), engine, expected=count)
                report[engine] = dict(total=count, maps=len(VALID)+len(COMMENTS), rejections=len(NEGATIVE),
                                      matched=count-debt, unsupported=debt, different=0, skipped=0)
        finally:
            path.unlink()
    print(json.dumps(report))


if __name__ == "__main__":
    main()
