"""Compile-only warning events, including promotion and frozen-corpus replay."""
import json
import copy
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import warnings

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe import ENV, NAME, ROOT, inventory, oracle, require
from test_eval_vm import run_vm

HERE = Path(__file__).resolve().parent.parent
ACTIONS = ("always", "ignore", "default", "error", "module", "once")


def examples():
    for source in (
        "x is (1,(2,))", "x is (1+2)", "x is (1+y)", "x is (1, (a,))",
        r"f'\{x}'", r"f'abc\q{x}'", r"f'{x}\q'", r"'é\q'", "0b10if a else b",
        r"x='\q'", r"x=b'\777'", r"'\q' '\q'", r"r'\q'", r"'\377'", r"'\400'",
        r"u'\s'", r"f'\s{x}'", "é='\\q'\r\n", "s='''ok\n\\w'''", r"'\q\s'",
        "x=1 is 2", "a is not -1", "a is None", "True is False", "a is ...",
        "a is (x,)", "x is ()", "1 is 2 is 3", "'s' is b's'", "é=1 is 2",
        "x=123if y else 2", "0xFif y else 3", "assert (1,2)", "assert ()",
        "1 is 2\n'\\q'\nassert (a,b)\n(1,2)(x)\n", "a = ('x',)('y',)",
        "y = 1.2[0]", "y={}['key']", "y=[1][True]", "a = [1]['a']", "'a'[1,2]",
        "def f():\n return 1 is 2\n", "lambda: None", "a = 1 + 2",
    ):
        yield source.encode(), "exec", 12, 0
    for term in ("1/(not False)", "1/(not 0)", "3//(not 0)", "1%(not False)",
                 "1/(9007199254740993-9007199254740992)", "1/(not 1)", "1/(1<<64)",
                 "1/(5%-3+1)", "1/(-3//2+2)", "1/(~(-1))",
                 "(1.0+1.0)**2", "(1.0-1.0)**-1", "(1e200*2)**4", "(1.0/2)**3",
                 "(2.0**2)**3", "1/(1.0+1.0)", "1/(1.0-1.0)",
                 "1e308**2", "2.0**1024", "1e-200**-2", "1.0**1000", "2.0**-1024",
                 "2.0**0", "1/1j", "2.0**1023", "(-2.0)**1024", "0.0**-1",
                 "2**-True", "1<<-True", "1/2.0", "0x10**2", "(1+2)*4", "5/(-True)",
                 "(1,2)[-True]", "(1,2)[-2]", "(1,2)[0]", "0.5**2", "1*2*3", "1/0.0",
                 "2**5", "2**1000", "1<<999", "1/0", "1//0", "1%0", "1<<-1",
                 "'s'*3", "'s'*4097", "(1,)*3", "(1,)*257", "(1,)[0]", "(1,)[1]",
                 "(1,)[-1]", "b'x'[0]", "(x,)[0]"):
        yield ("x is " + term).encode(), "exec", 12, 0
    for op in ("+", "-", "*", "/", "//", "%", "**", "<<", ">>", "&", "|", "^"):
        yield f"x is 1{op}1".encode(), "exec", 12, 0
    for mode in ("eval", "single"):
        yield b"'\\q' is 2", mode, 12, 0
    for minor in (11, 12, 13):
        yield b"b'\\q'", "exec", minor, 0
    for opt in (1, 2):
        yield b"assert (a,b)", "exec", 12, opt


def reference(raw, mode, minor, mask, opt, action):
    error = None
    with warnings.catch_warnings(record=True) as seen:
        if action == "once":
            warnings.onceregistry.clear()
        warnings.simplefilter(action)
        try:
            compile(raw, NAME, mode, mask, dont_inherit=True, optimize=opt, _feature_version=minor)
        except SyntaxError as exc:
            if action != "error":
                raise
            error = dict(category=type(exc).__name__, msg=exc.msg, filename=exc.filename,
                         lineno=exc.lineno, offset=exc.offset, text=exc.text,
                         end_lineno=exc.end_lineno, end_offset=exc.end_offset,
                         args=json.loads(json.dumps(exc.args)), status="rejected", print_file_and_line=None)
    return [[dict(category=w.category.__name__, message=str(w.message), filename=w.filename,
                  lineno=w.lineno) for w in seen], error]


def build(stage):
    for name in ("package.blood", "workspace.blood"):
        shutil.copy(ROOT / name, stage)
    shutil.copytree(ROOT / "src", stage / "src", ignore=shutil.ignore_patterns("*_tests.blood"))
    shutil.copy(HERE / "warning_adapter.blood", stage / "src")
    exe = stage / "warnings"
    env = runpy.run_path(str(ROOT / "scripts/coral"))["environment"]()
    subprocess.run([ROOT / ".toolchain/blood", "build", "coral.warning_test.main",
                    "--release", "-o", exe], cwd=stage, env=env, check=True, stdout=sys.stderr, timeout=180)
    return exe


def compare(wire, expected, label):
    result = json.loads(wire, object_pairs_hook=oracle.unique)
    if result[1]:
        result[1].pop("stage")
    require(result == expected, (label, result, expected))


def controls(rows):
    count = 0
    for *_, wire in rows:
        events, error = json.loads(wire)
        if error or len(events) < 2 or events[0] == events[-1]:
            continue
        for field in ("category", "filename", "lineno", "message", "order"):
            changed = copy.deepcopy(events)
            if field == "order":
                changed.reverse()
            elif field == "lineno":
                changed[0][field] += 1
            else:
                changed[0][field] += "!"
            try:
                compare(wire, [changed, None], field)
            except ValueError:
                count += 1
        break
    require(count == 5, "warning mutations escaped comparison")
    return count


def check(exe, path, inputs):
    rows = []
    for raw, mode, minor, opt in inputs:
        path.write_bytes(raw)
        for mask in (1024, 0):
            for action in ACTIONS:
                expected = reference(raw, mode, minor, mask, opt, action)
                proc = subprocess.run([exe, path, NAME, mode, str(minor), str(mask), str(opt), action],
                                      capture_output=True, timeout=15, env=ENV)
                require(not proc.returncode and not proc.stderr, (raw[:60], proc.stderr))
                compare(proc.stdout, expected, (raw[:60], mode, mask, action))
                rows.append((raw, mode, minor, mask, opt, action, proc.stdout))
    return rows


def vm(rows):
    # Only embed length-delimited hex. Neither fixture text nor warnings
    # become part of Blood source syntax.
    code = (HERE / "warning_adapter.blood").read_text().split("namespace coral.warning_test")[0]
    modes = ("exec", "eval", "single")
    width = 40
    for start in range(0, len(rows), width):
        data, spec = bytearray(), []
        for raw, mode, minor, mask, opt, action, wire in rows[start:start+width]:
            pos = len(data)
            data.extend(raw)
            end = len(data)
            data.extend(wire)
            spec.extend((pos, end, len(data), modes.index(mode), minor, mask, opt, ACTIONS.index(action)))
        code += f'''
test "warning events {start}" {{
    let data = std.enc.hex_decode_vec("{data.hex()}")?
    let spec: Vec<u64> = {spec}
    let modes: Vec<str> = ["exec", "eval", "single"]
    let actions: Vec<str> = ["always", "ignore", "default", "error", "module", "once"]
    for i in 0..{len(spec)//8} {{
        let j = i*8
        let raw = data[spec[j]..spec[j+1]]
        let out = warning_json(raw, "β-probe.py", modes[spec[j+3]], spec[j+4],
            spec[j+5], spec[j+6], actions[spec[j+7]])?
        assert out.len() == spec[j+2]-spec[j+1]
        for k in 0..out.len() {{ assert data[spec[j+1]+k] == out.byte(k) }}
    }}
}}
'''
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        run_vm(Path(folder), code, (len(rows)+width-1)//width)


def frozen():
    for full in (False, True):
        for group, key, mode, raw, _ in inventory(full):
            if key in ("bytes-6", "bytes-7") or (group == "mutation" and key == "stat.py"):
                yield raw, mode, 12, 0


def main():
    oracle.reference()
    inputs = list(examples())
    replay = list(frozen())
    require(len(replay) == 3, "missing warning source")
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        stage = Path(folder)
        exe = build(stage)
        rows = check(exe, stage / "input.py", inputs)
        retained = check(exe, stage / "input.py", replay)
    changes = controls(rows)
    vm(rows)
    print(json.dumps(dict(examples=len(inputs), native=len(rows), vm=len(rows), frozen=len(retained), controls=changes)))


if __name__ == "__main__":
    main()
