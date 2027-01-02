"""Compare East Asian source decoders with pinned CPython, without importing sources."""
from collections import Counter
from pathlib import Path
import json
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import codec_registry
import engine
import multibyte
from probe import ROOT, observe, oracle, require
import single_byte
import single_tables
from test_parser import build_adapter


def pointer_bytes(n):
    return bytes((129+n//12600, 48+n//1260%10, 129+n//10%126, 48+n%10))


def inventory():
    # Inspect every cell, including holes. The production generator uses
    # a different data provider and does not participate in this check.
    pattern = r'fn (\w+)\(\) -> str \{ "([0-9a-f]+)" \}'
    source = (ROOT/"src/cjk_data.blood").read_text()
    tables = dict(re.findall(pattern, source))
    ranges = tables.pop("gb_ranges")
    pairs = tables.pop("cjk_combinations")
    cells = tables.pop("cjk_cells")
    extra = tables.pop("cjk_overflow")
    require(not tables and len(extra) == 2008*6, "overflow inventory")
    overflow = [int(extra[i:i+6], 16) for i in range(0, len(extra), 6)]
    require(min(overflow) > 65535 and len(set(overflow)) == len(overflow), "overflow drift")
    tables = dict(re.findall(r'fn (\w+)\(\) -> u64 \{ (\d+) \}', source))
    used = set()
    offset = 0
    require(set(tables) == {"cjk_"+n for n in codec_registry.CJK}, "table drift")
    totals = Counter()
    examples = {}
    for name in sorted(codec_registry.CJK):
        require(int(tables["cjk_"+name]) == offset, name)
        size = 24832+(8836 if name.startswith("euc_j") else 0)
        table = cells[offset*4:(offset+size)*4]
        offset += size
        singles = set()
        specials = {}
        for index in range(size):
            if index < 256:
                raw = bytes([index])
            elif index < 24832:
                a, b = divmod(index-256, 192)
                raw = bytes([a+128, b+64])
            else:
                a, b = divmod(index-24832, 94)
                raw = bytes([143, a+161, b+161])
            point = int(table[4*index:4*index+4], 16)
            if 0xd800 <= point <= 0xdfff:
                used.add(point)
                point = overflow[point-0xd800]
            value = ""
            if point >= 0x110000:
                i = 12*(point-0x110000)
                value = chr(int(pairs[i:i+6], 16))+chr(int(pairs[i+6:i+12], 16))
            elif point or not index:
                value = chr(point)
            expected = ""
            if len(raw) == 1 or raw[0] not in singles:
                try:
                    expected = raw.decode(name)
                except UnicodeDecodeError:
                    pass
            require(value == expected, (name, raw, value, expected))
            if len(raw) == 1 and value:
                singles.add(raw[0])
            totals["cells"] += 1
            if value:
                totals["assigned"] += 1
            if value and (len(value) == 2 or len(raw) == 3 or point > 65535):
                specials.setdefault((len(raw), len(value), point > 65535), raw)
        examples[name] = list(specials.values())
    require(len(cells) == 4*offset and len(used) == len(overflow), "unused CJK data")
    # Strict GB18030 includes a pointer gap and a final unassigned tail.
    bounds = [int(ranges[i:i+6], 16) for i in range(0, len(ranges), 6)]
    require(len(bounds) == 414, "range count")
    start = 0
    for n in range(126*10*126*10):
        if start+2 < len(bounds) and n == bounds[start+2]:
            start += 2
        try:
            actual = ord(pointer_bytes(n).decode("gb18030"))
        except UnicodeDecodeError:
            actual = None
        expected = None if 39419 < n < 189000 or n > 1237575 else bounds[start+1]+n-bounds[start]
        require(expected == actual, (n, expected, actual))
        totals["pointers"] += 1
        if actual is not None:
            totals["mapped"] += 1
    examples["gb18030"].extend(pointer_bytes(n) for n in (0, 39419, 189000, 1237575))
    examples["euc_kr"].append("똠".encode("euc_kr"))
    return totals, examples


def sources(examples):
    for label, _, _, name, *_ in codec_registry.inventory():
        if name in examples:
            yield "aliases", label, name, "中".encode(name), True
    for name, cases in examples.items():
        for raw in cases:
            yield "extended", name, name, raw, True
        yield "maps", name, name, "中".encode(name)*67, True
        yield "invalid", name, name, b"\x81 ", False
    for name, raw in (("gb18030", b"\x810"), ("euc_kr", b"\xa4\xd4"), ("euc_jp", b"\x8f"),
                      ("euc_jis_2004", b"\x8f"), ("euc_jisx0213", b"\x8f")):
        yield "incomplete", name, name, raw, False


def check(stage, exe, counts, examples, generate=sources):
    suite, rows = [], []
    for i, (kind, label, name, data, valid) in enumerate(generate(examples)):
        head = f"# coding: {label}\r\n".encode()
        raw = head+(b"#"+data if kind == "incomplete" else b"x='"+data+b"'\r\n")
        row, requests, wires = observe(exe, stage/"case.py", "codec", str(i), "exec", raw)
        require(row["parsed"] == row["compiled"] == valid, (label, data, row))
        require(row["ast"] == row["code"] == ("match" if valid else "rejected"), (label, data, row))
        require(row["syntax"] == row["diagnostic"] == "match", (label, data, row))
        if valid:
            require(row["tokens"] == "match", (label, data, row))
            counts["records"] += row["records"]
        if kind in ("maps", "extended"):
            value, points = multibyte.coordinates(name, raw)
            suite.append(f'test "source map {i}" {{ check_map({list(raw)}, {value}, {points})? }}')
        if kind in ("invalid", "incomplete"):
            engine.cli(row, stage, raw)
            require(row["file"] == "match", (label, data, row))
            counts["negative_files"] += 1
        counts[kind] += 1
        rows.append((requests, wires))
    for name in sorted(examples):
        raw = f"# coding: {name}\nprint(6*7) # ".encode()+"中".encode(name)+b"\n"
        expected = single_byte.launch(stage, [sys.executable, "-ISB"], raw)
        actual = single_byte.launch(stage, [ROOT/"build/coral"], raw)
        require(expected == actual == [0, "34320a", ""], (name, expected, actual))
        counts["positive_files"] += 1
    return rows, suite


if __name__ == "__main__":
    oracle.reference()
    counts, examples = inventory()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        rows, suite = check(stage, build_adapter(stage), counts, examples)
    single_tables.run_tables(suite)
    counts["vm"] = sum(engine.vm(rows[i:i+64], 4) for i in range(0, len(rows), 64))
    require(counts == {"cells": 374156, "assigned": 208964, "pointers": 1587600, "mapped": 1087996,
                       "records": 760, "aliases": 61, "extended": 20, "maps": 14, "negative_files": 19,
                       "invalid": 14, "incomplete": 5, "positive_files": 14, "vm": 228}, counts)
    print(json.dumps(counts))
