"""Stateful source codecs, with explicit transitions and terminal faults."""
from collections import Counter
from pathlib import Path
import json
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cjk_sources
import codec_registry
import engine
from probe import ROOT, observe, oracle, require
import single_tables
from test_parser import build_adapter


def cases(names):
    for label, _, _, name, *_ in codec_registry.inventory():
        if name in names:
            yield "aliases", label, name, "中".encode(name), True
    for name in sorted(names):
        yield "maps", name, name, ("中a"*67).encode(name), True
        for data in (b"\x80", b"~x" if name == "hz" else b"\x1b(Z"):
            yield "invalid", name, name, data, False
        yield "incomplete", name, name, b"~{!" if name == "hz" else b"\x1b$", False
    for name, data in (
        ("hz", b"~~~{VP~}"), ("iso2022_kr", b"\x1b$)C\x0e$T\x0f"),
        ("iso2022_jp", b"\x1b(J\\~\x1b(B"), ("iso2022_jp", b"\x1b&@\x1b$B!!\x1b(B"),
        ("iso2022_jp_1", b"\x1b$(D"+ b"0!\x1b(B"),
        ("iso2022_jp_2", b"\x1b.A\x1bN!\x1b.F\x1bN5"),
        ("iso2022_jp_2", b"\x1b$A!!\x1b$C!!\x1b(B"),
        ("iso2022_jp_ext", b"\x1b(I!_\x1b(B"),
        ("iso2022_jp_3", b"\x1b$(O\"2\x1b$(P};\x1b(B"),
        ("iso2022_jp_2004", b"\x1b$(Q\"2\x1b$(P};\x1b(B"),
    ):
        yield "extended", name, name, data, True
    for name, data in (("iso2022_jp", b"\x1b$B! "), ("iso2022_jp_ext", b"\x1b$(X"),
                       ("iso2022_jp_2", b"\x1b.F\x1bN$"), ("hz", b"~{~~")):
        yield "invalid", name, name, data, False


def run(stage, exe):
    counts = Counter()
    rows, suite = cjk_sources.check(stage, exe, counts, codec_registry.SHIFT, cases)
    for mode in ("exec", "single", "eval", "func_type"):
        for data in (b"\xff ", b"\xef ", b"\xef\xbb "):
            for tail in (b"", b"\n", b"\r\n"):
                row, requests, wires = observe(exe, stage/"case.py", "terminal", mode, mode, data+tail)
                require(row["syntax"] == row.get("diagnostic", "match") == "match", row)
                require(row["ast"] == row.get("code", "rejected") == "rejected", row)
                counts["terminal"] += 1
                rows.append((requests, wires))
    for body in (b"#", b"x=42 #"):
        for tail in (b"", b"\r\n", b"\n"):
            for marker in (b"~", b"~~", b"~{!", b"~x"):
                raw = b"# coding: hz\r\n"+body+marker+tail
                row, requests, wires = observe(exe, stage/"case.py", "hz", str(counts["hz"]), "exec", raw)
                require(row["syntax"] == row["diagnostic"] == "match", row)
                require(row["ast"] == row["code"] == ("match" if row["parsed"] else "rejected"), row)
                require(row.get("tokens", "match") == "match", row)
                counts["hz"] += 1
                rows.append((requests, wires))
    single_tables.run_tables(suite)
    counts["vm"] = sum(engine.vm(rows[i:i+64], 4) for i in range(0, len(rows), 64))
    require(counts == dict(records=360, aliases=27, maps=8, negative_files=28, invalid=20,
                           incomplete=8, extended=10, positive_files=8, terminal=36, hz=24, vm=257), counts)
    return counts


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        print(json.dumps(run(stage, build_adapter(stage))))
