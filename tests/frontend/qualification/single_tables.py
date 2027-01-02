"""All bytes, cookie aliases, map boundaries and file controls for 60 codecs."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import codec_registry
import engine
import single_byte
import source
from probe import ROOT, observe, oracle, require
from test_parser import build_adapter


def points(codec):
    for i in range(256):
        try:
            yield ord(bytes([i]).decode(codec))
        except UnicodeDecodeError:
            yield -1


def names():
    require(len(codec_registry.SINGLE) == 60, "single-byte family")
    for name in sorted(codec_registry.SINGLE):
        yield name, list(points(name))


def byte_checks(index, name, table):
    # Surrogates cannot occur in these scalar tables. Reserve FFFF for
    # undefined slots so that a decoded NUL remains distinguishable.
    require(all(-1 <= point < 0xffff for point in table), name)
    data = "".join(f"{point & 0xffff:04x}" for point in table)
    return f"""
test "single row {index}" {{
    let bytes = std.enc.hex_decode_vec("{data}")?
    let encoding = encoding_of("{name}", false)?
    let .Single(code) = encoding else {{ assert false; return }}
    let table = single_table(code)
    for i in 0..256 {{
        let expected = bytes[2*i].to_u32()*256 + bytes[2*i+1].to_u32()
        let result = try single_scalar(code, table, i.to_u8())
        if expected == 65535 {{ assert result is .Err(.UndefinedByte) }}
        else {{ assert result is .Ok(expected_point) && expected_point == expected }}
    }}
}}
"""


def mapped_byte(name, table):
    for i in range(255, 127, -1):
        if table[i] >= 160 and chr(table[i]).encode(name) == bytes([i]):
            return bytes([i])
    raise ValueError(name)


def labels():
    found = {}
    for label, _, target, name, *_ in codec_registry.inventory():
        if name in codec_registry.SINGLE:
            found[label] = name
            if target != "-":
                found[label.replace("_", ".")] = name
    return sorted(found.items())


def streams():
    tables = dict(names())
    for label, name in labels():
        body = mapped_byte(name, tables[name])
        yield "alias", f"# lead\r\n# coding: {label}\r\nx='".encode() + body + b"'\n", True
    for name, table in names():
        head = f"#coding:{name}\r\n".encode()
        yield "bom", b"\xef\xbb\xbf" + head + b"pass\n", False
        if -1 in table:
            yield "hole", head + b"x='" + bytes([table.index(-1)]) + b"'\r\n", False
        yield "mapping", head + b"#" + mapped_byte(name, table)*129 + b"%\r\npass\n", True


def run_tables(suite):
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        folder = Path(tmp)
        engine.run_vm(folder, source.HELPER + "\n".join(suite), len(suite))
        result = subprocess.check_output(
            [ROOT/".toolchain/blood", "test", "src/eval_inventory_tests.blood",
             "--engine", "native", "--json"], cwd=folder, timeout=240, env=source.runner.environment())
        source.runner.blood_counts(json.loads(result), "native", len(suite))


def check(stage, exe):
    counts = Counter()
    rows, suite = [], []
    for index, (name, table) in enumerate(names()):
        suite.append(byte_checks(index, name, table))
        counts["bytes"] += 256
        counts["undefined"] += table.count(-1)
    for i, (label, raw, valid) in enumerate(streams()):
        row, entries, wires = observe(exe, stage/"input.py", "codec", str(i), "exec", raw)
        require(row["parsed"] == row["compiled"] == valid, (label, raw, row))
        require(row["ast"] == row["code"] == ("match" if valid else "rejected"), (label, raw, row))
        require(row["syntax"] == row["diagnostic"] == "match", (label, raw, row))
        if valid:
            require(row["tokens"] == "match", (label, raw, row))
            counts["records"] += row["records"]
        else:
            engine.cli(row, stage, raw)
            require(row["file"] == "match", (label, raw, row))
        if label == "mapping":
            value, offsets = source.reference(raw)
            suite.append(f'test "map {i}" {{ check_map({list(raw)}, {value}, {offsets})? }}')
        counts[label] += 1
        rows.append((entries, wires))
    for name, _ in names():
        raw = f"# coding:{name}\nprint(6*7)\n".encode()
        expected = single_byte.launch(stage, [sys.executable, "-ISB"], raw)
        actual = single_byte.launch(stage, [ROOT/"build/coral"], raw)
        require(expected == actual == [0, "34320a", ""], (name, expected, actual))
        counts["positive_files"] += 1
    require(counts == dict(alias=281, mapping=60, bom=60, hole=20, positive_files=60,
                           bytes=15360, undefined=292, records=3290), counts)
    return counts, rows, suite


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        counts, rows, suite = check(stage, build_adapter(stage))
    run_tables(suite)
    counts["vm"] = sum(engine.vm(rows[i:i+96], 4) for i in range(0, len(rows), 96))
    require(counts["vm"] == 842, counts)
    print(json.dumps(counts))
