"""Keep LF readline records distinct from universal-newline source maps."""
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tokenize

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import engine
import further
import source
from probe import ROOT, invoke, oracle, require, tokens
from test_parser import build_adapter


def cases():
    for raw in (b"x\r", b"x\r\n", b"x\ry\n", b"\rx", b"#a\rb", b"#a\r", b"x\r1\r2", b"x\r#abc\n",
                b"\r", b"x\r(a)", b"x\r+1", b"x\r123", b"x\r'abc'", b"x\rpass\ry", b"\xef\xbb\xbfx\ry",
                b"x\r[1]", b"x\r{1:3}", b"x\r...", b"x\rr'abc'", b"x #a\rbcd\n"):
        yield raw, False
    # Cross a source checkpoint and distinguish a real U+FFFD from a
    # replacement for a one-, two- or three-byte invalid subsequence.
    for header, bad in product((b"# coding:utf-8\r\n", b"pass\n", b"# coding:utf-8\n"),
                               (b"\xc3", b"\xff", b"\xe2\x80", b"\xf0\x91\x81", b"\xff\xff")):
        yield header + b"#" + b"q"*63 + "�".encode() + bad + b"\r\npass\n", True


def check(stage, exe):
    records, maps = [], []
    for i, (raw, repaired) in enumerate(cases()):
        value, rows = source.reference(raw, comments=repaired)
        maps.append(f'test "physical map {i}" {{ check_map({list(raw)}, {value}, {rows})? }}')
        records.append((raw, further.token_wire(exe, stage/"input.py", raw)[0]))
    require(len(records) == len({raw for raw, _ in records}) == 35, "line control drift")
    # Compilation accepts consecutive CRs. Public tokenization rejects
    # their second non-printable character. Keep these out of stream totals.
    rejected = []
    for i, raw in enumerate((b"x\r\r", b"x\r\r\n", b"x\r\ry")):
        source.compile_case(raw)
        try:
            tokens(raw)
        except tokenize.TokenError as err:
            require("U+000D" in err.args[0], err)
        else:
            raise ValueError("unexpected consecutive CR acceptance")
        path = stage/"input.py"
        path.write_bytes(raw)
        require(invoke(exe, path, "records")[0] == "refused", raw)
        rejected.append(f'test "physical rejection {i}" {{ '
                        f'assert (try scan(token_source({list(raw)})?)) is .Err(.InvalidCharacter) }}')
    adapter = (ROOT/"tests/frontend/parser_adapter.blood").read_text()
    start = adapter.index("@derive(std.Json)\nstruct PublicToken")
    code = adapter[start:adapter.index("namespace coral.parser_test", start)]
    groups = [further.record_test(records[i:i+2], i) for i in range(0, len(records), 2)]
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        folder = Path(tmp)
        count = len(groups) + len(maps) + len(rejected)
        engine.run_vm(folder, source.HELPER + code + "\n".join(maps + groups + rejected), count)
        result = subprocess.check_output(
            [ROOT/".toolchain/blood", "test", "src/eval_inventory_tests.blood",
             "--engine", "native", "--json"], cwd=folder, timeout=240, env=source.runner.environment())
        source.runner.blood_counts(json.loads(result), "native", count)
    return dict(refusals=len(rejected), streams=len(records), maps=len(maps), records=sum(len(json.loads(w)) for _, w in records))


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        print(json.dumps(check(stage, build_adapter(stage))))
