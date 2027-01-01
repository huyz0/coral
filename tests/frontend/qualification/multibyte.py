"""Supplemental East Asian byte-source checks. Run with python3 -ISB -X utf8."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import arms
import engine
import further
import ordinary
import source
from probe import ROOT, digest, observe, oracle, reference, require, tokens
from single_byte import launch

CODECS = ("shift_jis", "big5")
ALIASES = (("shift_jis", "Shift-JIS", "SJIS", "shiftjis", "csshiftjis", "s-jis", "x_mac_japanese"),
           ("big5", "BiG5-TW", "big5.tw", "csbig5", "x_mac_trad_chinese"))
PAIRS = (b"\x82\xa0", b"\xa4\x40")
# Leading byte followed by a backslash, an ASCII letter, or a delimiter byte.
TRAILS = (b"\x81\x5c\x81\x41\x81\x7b", b"\xa4\x5c\xa4\x41\xa4\x7b")
BAD = ((b"\x80", b"\x81\x30", b"\x81\x7f", b"\x82\x40", b"\xeb\x40", b"\xff"),
       (b"\x80", b"\xa4\x30", b"\xa1\x7f", b"\xa1\xa0", b"\xfau", b"\xff"))
PIN = "8d2fb3b14e7d1e9af02f422ec45895a3b435dc38c99784ee2e1b0e017e655914"


def cases():
    for i, codec in enumerate(CODECS):
        pair = PAIRS[i]
        for label in ALIASES[i]:
            head = f"# lead\r\n# coding={label}\r\n".encode()
            for mode, body in (("exec", pair+b" = '"+TRAILS[i]+b"'"),
                               ("eval", b"('"+pair+b"', "+pair+b")"),
                               ("single", b"print('"+pair+b"')"),
                               ("func_type", b"("+pair+b")->"+pair),
                               ("exec", pair+b" = '"+pair+b"' +")):
                yield mode, head+body+b"\r\n"
        head = f"# coding:{codec}\n".encode()
        yield "exec", b"\xef\xbb\xbf"+head+b"print(1)"
        yield "exec", head+b"x='~\\\\'\n"
        yield "exec", head+b"#"+pair*67+b"\r\n"+pair+b" = 42\n"
        for bad in BAD[i]:
            yield "exec", head+b"#"+pair+b"\r\nx='"+bad+b"'\n"
            yield "exec", head+b"#"+bad+b"\n"
        for mode in ("exec", "eval", "single", "func_type"):
            yield mode, head+b"#"+pair+b"\x81"
        for raw in ((b"\x81\x5f", b"\xa1\xdf", b"\x81\x40", b"\xea\xa4") if not i else
                    (b"\xa1\x5a", b"\xa1\xc3", b"\xa1\xc5", b"\xa1\xfe", b"\xa2\x40",
                     b"\xa2\xcc", b"\xa2\xce", b"\xf9\xd5")):
            yield "exec", head+b"v='"+raw+b"'\n"
    for label in ("shift.jis", "big-5", "shift_jiss", "big5_tw2"):
        yield "exec", f"#coding:{label}\nx=1".encode()


def launches():
    for i, labels in enumerate(ALIASES):
        for label in labels:
            head = f"#coding:{label}\n".encode()
            yield True, head+b"print(6*7)"
            for sep in (b"\n", b"\r", b"\r\n"):
                for body in (b"print(42)#"+TRAILS[i], b"print(1)\nprint(2+)",
                             b"print(1)\n#\x81\x30"):
                    yield False, (head+body+b"\n").replace(b"\n", sep)
            yield False, head+b"print(1)\n#\x81"
            yield False, head+b"print(1)\n#\0"
            yield False, head+b"x='"+PAIRS[i]+b"'\n"


def coordinates(codec, raw):
    # Walk the input in decode order. Big5 has duplicate mappings, so
    # re-encoding the Unicode prefix would be an unsafe way to get offsets.
    import codecs
    decoder = codecs.getincrementaldecoder(codec)()
    points = [(0, 0, 0, 1, 0, 0)]
    decoded = ""
    for i, byte in enumerate(raw):
        scalar = decoder.decode(bytes([byte]))
        if not scalar:
            continue
        decoded += scalar
        if raw[i:i+2] == b"\r\n":
            continue
        text = decoded.replace("\r\n", "\n").replace("\r", "\n")
        last = text.split("\n")[-1]
        points.append((len(text.encode()), i+1, len(decoded.encode()), text.count("\n")+1,
                       len(last), len(last.encode())))
    require(not decoder.decode(b"", final=True), "incomplete map")
    return list(text.encode()), [n for row in points for n in row]


def maps():
    for i, codec in enumerate(CODECS):
        unit = PAIRS[i] + (b"\xb1" if not i else b"\xa2\xcc") + b"q"
        for sep in (b"\n", b"\r\n", b"\r"):
            raw = sep.join([f"#coding:{codec}".encode(), b"#"+unit*45, b"v='"+TRAILS[i]+b"'", b""])
            compile(raw, "map.py", "exec", dont_inherit=True)
            yield raw, *coordinates(codec, raw)


def freeze(stage):
    rows = [[raw.hex(), text, offsets] for raw, text, offsets in maps()]
    for mode, raw in cases():
        for flag in ((1024,) if mode == "func_type" else (1024, 0)):
            result, error, warnings = reference(raw, mode, flag)
            value = None if result is None else oracle.tree(result) if flag else result.co_flags
            rows.append([raw.hex(), mode, flag, value, error, warnings,
                         tokens(raw) if result is not None else None])
    for command, raw in launches():
        status, out, err = launch(stage, [sys.executable, "-ISB"], raw, command)
        rows.append([command, raw.hex(), status, out, err.replace(str(stage).encode().hex(), "<stage>")])
    return digest(json.dumps(rows, sort_keys=True).encode())


def pair_tests():
    # A pair is a single scalar precisely when strict decoding returns
    # one character. This excludes adjacent ASCII or halfwidth characters.
    for index, codec in enumerate(CODECS):
        table = ("shiftjis_pairs", "big5_pairs")[index]
        assigned = 0
        for start in range(128, 256, 16):
            data = bytearray()
            for lead in range(start, start+16):
                for trail in range(256):
                    try:
                        value = bytes([lead, trail]).decode(codec)
                    except UnicodeDecodeError:
                        value = ""
                    scalar = ord(value) if len(value) == 1 else 0
                    assigned += bool(scalar)
                    data.extend(scalar.to_bytes(2, "big"))
            yield f'''
test "pair {index} {start}" {{
    let expected = std.enc.hex_decode_vec("{data.hex()}")?
    let table = {table}()
    for i in 0..4096 {{
        let point = pair_scalar(table, {str(not index).lower()}, ({start}+i/256).to_u8(), (i%256).to_u8())
        assert point == expected[i*2].to_u32()*256 + expected[i*2+1].to_u32()
    }}
}}'''
        require(assigned == (6879, 13710)[index], codec)


def decoder_tests():
    for i, codec in enumerate(CODECS):
        header = f"#coding:{codec}\n".encode()
        for n in range(256):
            raw = header + bytes([n])
            try:
                decoded = raw.decode(codec)
            except UnicodeDecodeError:
                target = f"(try source_bytes({list(raw)})) is .Err(.InvalidSequence({len(header)}))"
            else:
                target = (f"std.bytes.of_str(source_bytes({list(raw)})?.decoded) == {list(decoded.encode())}"
                          if n else f"(try source_bytes({list(raw)})) is .Err(.NullByte)")
            yield f'test "strict {i} {n}" {{ assert {target} }}'
    for j, (raw, expected, offsets) in enumerate(maps()):
        missing = sorted(set(range(len(raw)+1))-set(offsets[1::6]))
        yield f'''test "coordinates {j}" {{
    check_map({list(raw)}, {expected}, {offsets})?
    let s = source_bytes({list(raw)})?
    let interior: Vec<u64> = {missing}
    for pos in interior {{ assert (try s.at_original(pos)) is .Err(.InvalidPosition) }}
}}'''


def run_both():
    tests = [*pair_tests(), *decoder_tests()]
    require(len(tests) == 534, "decoder case drift")
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        stage = Path(folder)
        engine.run_vm(stage, source.HELPER+"\n".join(tests), len(tests))
        result = subprocess.check_output(
            [ROOT/".toolchain/blood", "test", "src/eval_inventory_tests.blood",
             "--engine", "native", "--json"], cwd=stage, timeout=240,
            env=source.runner.environment())
        source.runner.blood_counts(json.loads(result), "native", len(tests))


def check_cli(stage):
    stats = Counter()
    for command, raw in launches():
        expected = launch(stage, [sys.executable, "-ISB"], raw, command)
        actual = launch(stage, [ROOT/"build/coral"], raw, command)
        if b"\0" in raw:
            require(not command and actual == expected and actual[:2] == [1, ""], (raw, expected, actual))
            stats["nul_match"] += 1
        elif b"x=" in raw:
            require(actual == [1, "", engine.FAILURE[2].hex()] and expected[0] == 0
                    and actual != expected, (raw, expected, actual))
            stats["unsupported_runtime"] += 1
        else:
            require(actual == expected and (not actual[0] or not actual[1]), (raw, expected, actual))
            stats["command" if command else "file"] += 1
    require(stats == dict(command=12, file=120, nul_match=12, unsupported_runtime=12), stats)
    return stats


def check_frontend(stage, exe):
    checks, trees, records = [], defaultdict(list), []
    path = stage/"input.py"
    for i, (mode, raw) in enumerate(cases()):
        row, requests, wires = observe(exe, path, "boundary", str(i), mode, raw)
        for lane in ("ast", "code", "syntax", "diagnostic", "tokens"):
            if lane in row:
                target = "rejected" if lane in ("ast", "code") and not row["parsed"] else "match"
                require(row[lane] == target, (raw, lane, row))
        checks.append((requests, wires))
        if row["parsed"]:
            tree = reference(raw, mode, 1024)[0]
            trees[mode].append((raw, ordinary.tree_wire(path, exe, mode, tree, None)))
            records.append((raw, further.token_wire(exe, path, raw)[0]))
    require(len(checks) == 114 and len(records) == 64, "frontend case drift")
    return checks, trees, records


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp).resolve()
        require(freeze(stage) == PIN, "reference drift")
        cli = check_cli(stage)
        checks, trees, records = check_frontend(stage, arms.build_adapter(stage))
    run_both()
    vm = ordinary.vm(checks, trees, records)
    require(vm == dict(requests=214, trees=64, token_streams=64), vm)
    print(json.dumps(dict(cli=cli, inputs=len(checks), vm=vm, pairs=65536, bytes=512, maps=6)))


if __name__ == "__main__":
    main()
