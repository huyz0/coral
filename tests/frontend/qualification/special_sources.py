"""Compare byte compilation, successful public token streams and native files."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import codec_registry
import engine
import multibyte
import single_byte
import single_tables
from special_codecs import NAMES
from probe import ROOT, invoke, observe, oracle, require
from test_parser import build_adapter


def headers():
    for label, _, _, name, *_ in codec_registry.inventory():
        if name in NAMES or name in {"nontext", "unavailable"}:
            yield f"# coding:{label}\n".encode()


def inputs():
    for header in headers():
        for mode in ("exec", "eval", "single", "func_type"):
            yield mode, header+(b"(a)->b\n" if mode == "func_type" else b"42\n")
    yield "eval", b"#coding:u16\n"
    yield "eval", b"\t#coding:unicodebigunmarked\n"
    yield "eval", b"#coding:utf_16le\npass\n"
    yield "single", b"#coding:punycode \npass\n-"
    for name in NAMES[:4]:
        for body in [b"+", b"+A", br"\xFOO", br"\u00e9", b"\xff", b"xn--a", b"# comment \r\npass\n"]:
            yield "exec", f"#coding:{name}\r\n".encode()+body
    for name, body in [("utf7", b"+AOk-"), ("unicode_escape", br"\N{SNOWMAN}"),
                       ("raw_unicode_escape", br"\U0001f6b2")]:
        yield "exec", f"#coding:{name}\n".encode()+b"x='"+body+b"'\n"
    yield "exec", b"# coding: cp1250"
    for label in ("ß", "faß", "BÜCHER", "Ａ", "Σ", "á", "שלום", "bücher", "aא"):
        yield "exec", b"#coding:idna\n# .xn--"+label.encode("punycode")+b".\npass\n"


def files():
    for header in headers():
        yield header+b"print(6*7)\n"
    for name in NAMES:
        if name == "undefined":
            continue
        for body in ("print(6*7)\n", "\nprint(6*7)\n"):
            yield f"#coding:{name}\n".encode()+body.encode(name)
    for name, bodies in [("utf7", [b"+Q", b"+!", b"+QU-", b"\xff"]),
                         ("unicode_escape", [b"\\", br"\u12", br"\N{}", br"\xG", b"#a\n#b\\u1"]),
                         ("raw_unicode_escape", [br"\u12", br"\U0"])]:
        for body in bodies:
            yield f"#coding:{name}\n".encode()+body


def maps():
    for i, (name, body) in enumerate([("utf-7", b"+AOk-!"), ("unicode-escape", br"\N{SNOWMAN}"),
                                      ("raw-unicode-escape", br"\U0001f6b2")]):
        raw = f"# coding:{name}\r\n#".encode()+body*67+b"\r\npass\n"
        text, points = multibyte.coordinates(name, raw)
        yield f'test "special map {i}" {{ check_map({list(raw)}, {text}, {points})? }}'


def check(stage, exe):
    counts = Counter()
    rows = []
    for i, (mode, raw) in enumerate(inputs()):
        path = stage/"sample.py"
        row, requests, wires = observe(exe, path, "codec", str(i), mode, raw)
        result = "match" if row["parsed"] else "rejected"
        require(row["ast"] == result and row["syntax"] == "match", (raw, row, wires))
        if mode != "func_type":
            require(row["code"] == result and row["diagnostic"] == "match", (raw, row, wires))
        counts[result] += 1
        if row["parsed"]:
            if row["tokens"] == "oracle-UnicodeError":
                require(b"idna" in raw and invoke(exe, path, "records")[0] == "refused", row)
                counts["unavailable"] += 1
            else:
                require(row["tokens"] == "match", (raw, row))
                counts["streams"] += 1
                counts["records"] += row["records"]
        rows.append((requests, wires))
    for raw in files():
        expected = single_byte.launch(stage, [sys.executable, "-ISB"], raw)
        actual = single_byte.launch(stage, [ROOT/"build/coral"], raw)
        require(expected == actual, (raw, expected, actual))
        counts["files"] += 1
    return counts, rows


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        counts, rows = check(stage, build_adapter(stage))
    single_tables.run_tables(list(maps()))
    counts["vm"] = sum(engine.vm(rows[i:i+96], 4) for i in range(0, len(rows), 96))
    require(counts == dict(rejected=316, match=53, streams=44, records=301,
                           unavailable=9, files=128, vm=657), counts)
    print(json.dumps(counts))
