"""Check debug labels two format specifications deep without executing input."""
import ast
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
from probe import NAME, ROOT, compare_issue, invoke, observe, oracle, require
from test_parser import build_adapter, run


def expressions():
    for prefix in ("f", "rf"):
        for field in ("k", "π", "v.attr", "a + b", "d[0]"):
            for suffix in ("=", " = !s", "=!a", "=!r", "=:>4"):
                yield prefix + "'{x:{y:>{" + field + suffix + "}}}'"


def expected(raw, mode, mask):
    try:
        compile(raw, NAME, mode, mask, dont_inherit=True)
    except ValueError as exc:
        require(type(exc) is ValueError and exc.args == ("field 'value' is required for Constant",), raw)
        return dict(status="rejected", category=type(exc).__name__, args=list(exc.args), msg=str(exc))
    raise ValueError((raw, mode, mask))


def check(stage, exe):
    checks = []
    path = stage/"debug.py"
    texts = list(expressions())
    require(len(set(texts)) == len(texts) == 50, "debug expression drift")
    for text in texts:
        for mode in ("exec", "single", "eval", "func_type"):
            raw = (("()->" if mode == "func_type" else "") + text).encode()
            path.write_bytes(raw)
            entries, wires = [], []
            for lane, mask in (("syntax", ast.PyCF_ONLY_AST), ("diagnostic", 0)):
                if mode == "func_type" and not mask:
                    continue
                want = expected(raw, mode, mask)
                require(invoke(exe, path, "frontend", mode, "12", str(mask))[0] == "refused", raw)
                status, wire = invoke(exe, path, lane, NAME, mode)
                require(status == "ok", (raw, lane, status))
                actual = json.loads(wire, object_pairs_hook=oracle.unique)
                require(actual["stage"] == "parse" and compare_issue(want, status, actual) == "match", actual)
                for mutation in ({"category": "SyntaxError"}, {"args": []}, {"msg": "changed"}):
                    require(compare_issue(want, status, actual | mutation) != "match", raw)
                entries.append((raw, mode, 12, mask, False, False, 0))
                wires.append(wire)
            checks.append((entries, wires))
            if mode == "exec":
                expected(raw + b"\n", mode, 0)
                for args in ((path,), ("-c", text)):
                    ref = run(sys.executable, "-ISB", *args)
                    require(ref[:2] == (1, b"") and run(ROOT/"build/coral", *args) == ref, raw)
    for i, field in enumerate(("k", "k!r", "k=+", "k=!z", "k=!")):
        raw = ("f'{x:{y:{" + field + "}}}'").encode()
        row, entries, wires = observe(exe, path, "boundary", str(i), "exec", raw)
        valid = i < 2
        require(row["parsed"] == row["compiled"] == valid, row)
        require(row["syntax"] == row["diagnostic"] == "match", row)
        require(row["ast"] == row["code"] == ("match" if valid else "rejected"), row)
        if valid:
            require(row["tokens"] == "match", row)
        else:
            engine.cli(row, stage, raw)
            require(row["file"] == row["command"] == "match", row)
        checks.append((entries, wires))
    return checks


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        checks = check(stage, build_adapter(stage))
    vm = engine.vm(checks, 8)
    require(vm == 360, vm)
    print(json.dumps(dict(value_errors=350, neighbors=10, vm=vm, files=53, commands=53)))


if __name__ == "__main__":
    main()
