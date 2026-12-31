"""CPython byte-source controls. No user programs are executed."""
from collections import defaultdict
import itertools
import json
import subprocess
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import engine
import further
import ordinary
from probe import ENV, ROOT, observe, oracle, reference, require
from run import fingerprint


def cases():
    # Every high byte is checked independently, including undefined slots.
    for byte in range(128, 256):
        yield "exec", b"# coding: cp1252\nprice = '" + bytes([byte]) + b"'\n"
    for label in ("cp1252", "WINDOWS-1252", "1252", "windows__1252", "Cp1252"):
        header = ("# comment\r\n# coding=" + label + "\r\n").encode()
        for mode, body in (("exec", b"\x8c = '\x93ok\x94'\r\n"),
                           ("single", b"print('\x80')\n"), ("eval", b"('\x96', '\x99')"),
                           ("func_type", b"(\x8c) -> \x9c"), ("exec", b"x = '\x80' +\r\n"),
                           ("exec", b"# \x80\r\nx='\x9d'"), ("exec", b"x=1\x00")):
            yield mode, header + body
    yield "exec", b"\xef\xbb\xbf#coding:cp1252\n"
    yield "exec", b"#coding:cp-1252\nx=1"
    yield "exec", b"#coding:windows1252\nx=1"
    yield "exec", b"#coding:latin-1\nx='\x81'"
    yield "exec", b"#coding:utf-8\nx='\xe2\x82\xac'"


def native(stage, exe):
    rows, checks = [], []
    for i, (mode, raw) in enumerate(cases()):
        row, requests, wires = observe(exe, stage/"input.py", "boundary", f"western-{i}", mode, raw)
        engine.cli(row, stage, raw)
        rows.append(row)
        checks.append((requests, wires))
    return rows, checks


def files(stage):
    # Only these fixed byte programs are run. The leading print must
    # produce no output when a later byte or syntax error invalidates it.
    valid = invalid = 0
    for label, sep, body in itertools.product(
            (b"cp1252", b"WINDOWS-1252", b"1252", b"windows__1252"), (b"\n", b"\r\n", b"\r"),
            (b"print(6*7) # \x80", b"pass # \x9f", b"print(42)\n#\x81", b"print(42)\nx='\x9d'",
             b"print(42)\nx=\x8c+", b"print(42)\nx='\x80'+", b"print(42)\ndel \x8c(),\\\n x",
             b"print(42)\n1 2\n#\x81", b"print(42)\n#\x80\n#\x90")):
        raw = (b"# coding: " + label + b"\n" + body).replace(b"\n", sep)
        (stage/"t.py").write_bytes(raw)

        def launch(*cmd):
            r = subprocess.run([*cmd, "t.py"], cwd=stage, env=ENV, stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=10)
            return r.returncode, r.stdout, r.stderr

        expected = launch(sys.executable, "-ISB")
        require(launch(ROOT/"build/coral") == expected, ("file mismatch", raw))
        if expected[0]:
            require(expected[0] == 1 and not expected[1], raw)
            invalid += 1
        else:
            valid += 1
    return dict(valid=valid, invalid=invalid)


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        cli = files(stage)
        tree_exe = further.arms.build_adapter(stage)
        rows, checks = native(stage, tree_exe)
        trees, records = defaultdict(list), []
        for (mode, raw), row in zip(cases(), rows, strict=True):
            if not row["parsed"]:
                continue
            file = stage/"input.py"
            file.write_bytes(raw)
            tree = reference(raw, mode, 1024)[0]
            trees[mode].append((raw, ordinary.tree_wire(file, tree_exe, mode, tree, None)))
            records.append((raw, further.token_wire(tree_exe, file, raw)[0]))
    for (_, raw), row in zip(cases(), rows, strict=True):
        for lane in ("ast", "code", "syntax", "diagnostic", "tokens", "file", "command"):
            if lane in row:
                expected = "rejected" if lane in ("ast", "code") and not row["parsed"] else "match"
                # Embedded NUL is still a refusal without a structured error.
                if b"\0" in raw and lane in ("syntax", "diagnostic", "file"):
                    expected = "different" if lane == "file" else "missing"
                require(row[lane] == expected, (row["key"], lane, row[lane]))
    print(json.dumps(dict(inputs=len(rows), files=cli, digest=fingerprint(rows), vm=ordinary.vm(checks, trees, records))))


if __name__ == "__main__":
    main()
