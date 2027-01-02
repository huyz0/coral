"""Special codec newline, decode fault, surrogate and NUL controls."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import engine
from probe import ROOT, observe, oracle, require
from special_codecs import NAMES
from test_parser import build_adapter


def inventory():
    for name in ("utf7", "unicode_escape", "raw_unicode_escape", "idna"):
        header = f"#coding:{name}".encode()
        for sep in (b"\n", b"\r\n", b"\r"):
            for lead in (header, b"# note"+sep+header, b"\xef\xbb\xbf"+header):
                for body in (b"x=1", b"x=1+", b"# \xff", b"# foo", b"x='\\n'"):
                    yield lead+sep+body
    for name in NAMES:
        for sep in (b"\n", b"\r\n"):
            yield f"#coding:{name}".encode()+sep+b"x=1"+sep
            # Preserve both separator cohorts' no-terminator controls.
            yield f"#coding:{name}".encode()
    for name in ("utf7", "unicode_escape", "raw_unicode_escape"):
        for body in (br"\x00", br"\u0000", b"+AAA-", b"+2AA-", br"\ud800",
                     br"\N{SNOWMAN}", b"abc\\\n"):
            yield f"#coding:{name}\n".encode()+b"#"+body+b"\npass\n"


def additional():
    for name in ("unicode_escape", "raw_unicode_escape"):
        for body in (br"\ud800\udc00", br"\udfff\ud800", br"\ud800ab\udfff", br"\ud800\uQ",
                     br"\U0001f6b2\ud800", br"\u0000x=1"):
            yield f"#coding:{name}\n".encode()+b"#"+body+b"\npass\n"
    for body in (b"+3AA-", b"+2AA-+3AA-", b"+2AAAXA-", b"+2AA-+!", b"+2D3esg-"):
        yield b"#coding:utf7\n#"+body+b"\npass\n"
    for code in (0x80, 0xa0, 0xad, 0x378, 0xA65, 0x200d, 0x2065, 0x3000, 0xe000,
                 0xfdd0, 0xffff, 0x1f6b2, 0x10ffff):
        yield chr(code).encode()+b"\n"


def printable():
    table = (ROOT/"src/printable_data.blood").read_text()
    data, = re.findall(r'fn printable_ranges\(\) -> str \{ "([0-9a-f]+)" \}', table)
    expect = []
    for code in range(0x110000):
        bit = chr(code).isprintable()
        if not code or bit != last:
            expect.append(f"{code:06x}{bit:06x}")
        last = bit
    require(data == "".join(expect), "Unicode 15.0 printability mismatch")
    return len(expect)


def check(stage, exe):
    counts = Counter()
    rows = []
    for i, raw in enumerate([*inventory(), *additional()]):
        row, requests, wires = observe(exe, stage/"sample.py", "codec", str(i), "exec", raw)
        result = "match" if row["parsed"] else "rejected"
        require(row["ast"] == row["code"] == result and row["diagnostic"] == row["syntax"] == "match",
                (raw, row, wires))
        counts[result] += 1
        if row["parsed"]:
            require(row["tokens"] in {"match", "oracle-TokenError", "oracle-UnicodeError",
                                      "oracle-SyntaxError"}, (raw, row))
            counts["records"] += row.get("records", 0)
            counts["streams" if row["tokens"] == "match" else row["tokens"]] += 1
        rows.append((requests, wires))
    counts["ranges"] = printable()
    return counts, rows


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        counts, rows = check(stage, build_adapter(stage))
    counts["vm"] = sum(engine.vm(rows[i:i+96], 4) for i in range(0, len(rows), 96))
    require(counts == {"ranges": 1423, "records": 653, "rejected": 192, "match": 115, "streams": 83,
                       "oracle-UnicodeError": 22, "oracle-TokenError": 6, "oracle-SyntaxError": 4,
                       "vm": 614}, counts)
    print(json.dumps(counts))
