"""Run after a release build. Execute only pass controls and the fixed else print on CPython."""
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
from probe import ENV, ROOT, inventory, oracle, reference, require
from test_parser import FAILURE


def positives():
    # The unknown exception name must not be resolved on the success path.
    for body, clause, ending in product(
            ("try: pass", "try:\n pass; pass"),
            ("finally: pass", "except: pass", "except Missing: pass", "except* Ω:\n pass",
             "except A: pass\nexcept: pass\nelse: pass\nfinally: pass",
             "except* A: pass\nexcept* B: pass\nelse: pass\nfinally: pass"),
            ("", "\npass\n")):
        yield f"{body}\n{clause}{ending}"
    yield "pass\r\ntry: pass\r\nfinally: pass\r\n"
    yield "try: pass\nfinally: pass\n" * 80


def refused():
    for suite in ("try: pass\nexcept* E: pass", "try: pass\nfinally: pass"):
        yield "print(1)\n" + suite
        yield suite + "\nprint(1)"
        yield suite.replace("try: pass", "try: print(1)")
    for clause in ("except E: print(1)", "except* E: x=1", "except E as e: pass",
                   "except lookup(): pass", "except (A,B): pass", "except obj.E: pass",
                   "except: pass\nelse: print(1)", "finally: print(1)",
                   "finally:\n try: pass\n finally: pass"):
        yield "try: pass\n" + clause
    yield "try: pass\nfinally: pass\n" * 80 + "raise E"


def launch(stage, program, args):
    proc = subprocess.run([*program, *args], cwd=stage, stdin=subprocess.DEVNULL, env=ENV,
                          timeout=10, capture_output=True)
    return proc.returncode, proc.stdout, proc.stderr


def vm_test(items, index):
    data = bytearray()
    specs = []
    for raw, expected in items:
        specs += [len(data), len(data)+len(raw), int(expected)]
        data.extend(raw)
    return f'''
test "inert suites {index}" {{
    let data = std.enc.hex_decode_vec("{data.hex()}")?
    let spec: Vec<u64> = {specs}
    for i in 0..{len(items)} {{
        let j = i*3
        let raw = data[spec[j]..spec[j+1]]
        let source = source_bytes(raw) catch {{ error => {{
            let recovered: Option<Source> = .None
            assert decode_issue(raw, error, "diag.py", true, mut recovered).is_none()
            let .Some(text) = recovered else {{ assert false; return }}
            text
        }} }}
        let result = try parse_module(move source)
        if spec[j+2] == 1 {{
            let .Ok(module) = result else {{ assert false; return }}
            assert evaluate(module)? == ""
        }} else {{ assert result is .Err(.Unsupported) }}
    }}
}}
'''


def main():
    oracle.reference()
    items = []
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        stage = Path(folder)
        for group, key, mode, raw, _ in inventory(False):
            if group == "direct" and reference(raw, mode, 0)[0] is not None:
                row = dict(group=group, key=key, mode=mode, compiled=True)
                engine.cli(row, stage, raw)
                require(row["file"] == "match", row)
                items.append((raw, True))
        require(len(items) == 8, "direct control drift")
        for accepted, cases in ((True, positives()), (False, refused())):
            for text in cases:
                raw = text.encode()
                require(reference(raw, "exec", 0)[0] is not None, text)
                (stage/"diag.py").write_bytes(raw)
                for args in (("diag.py",), ("-c", text)):
                    expected = FAILURE
                    if accepted:
                        expected = launch(stage, (sys.executable, "-ISB"), args)
                        require(expected == (0, b"", b""), (text, expected))
                    elif text == "try: pass\nexcept: pass\nelse: print(1)":
                        expected = launch(stage, (sys.executable, "-ISB"), args)
                        require(expected == (0, b"1\n", b""), (text, expected))
                    require(launch(stage, (ROOT/"build/coral",), args) == expected, (text, args))
                items.append((raw, accepted))
        for i, text in enumerate(("try: pass", "try: pass\nexcept: pass\nexcept E: pass",
                                  "try: pass\nexcept* E: pass\nexcept F: pass",
                                  "try: pass\nexcept* E: return", "try: pass\nfinally: break")):
            row = dict(group="boundary", key=f"inert-{i}", mode="exec", compiled=False)
            engine.cli(row, stage, text.encode())
            require(row["command"] == row["file"] == "match", row)
    require(len(items) == len(set(items)) == 50 and sum(ok for _, ok in items) == 34, len(items))
    tests = [vm_test(items[i:i+5], i) for i in range(0, len(items), 5)]
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        engine.run_vm(Path(folder), "namespace coral\n" + "\n".join(tests), len(tests))
    print(json.dumps(dict(directFiles=8, generatedLaunches=52, atomicRefusals=30, elseLaunches=2, invalidLaunches=10, vm=50)))


if __name__ == "__main__":
    main()
