"""PEG prefix budget. Parse only, except for two fixed arithmetic print controls."""
import json
from collections import Counter
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from limits import ROOT, build_adapter, oracle, require, run

REFERENCE = """
import json, sys
try:
    compile(open(sys.argv[1], 'rb').read(), 'prefix', sys.argv[2], int(sys.argv[3]), dont_inherit=True)
except MemoryError as exc:
    print(json.dumps(dict(stage="resource", category=type(exc).__name__, msg=str(exc),
                          args=exc.args, status="rejected")))
else:
    print("null")
"""


def cases():
    # Independently compare both sides of the pinned parser's boundary.
    for mode, head, op, tail, first in (
            ("exec", "", "-", "x", 5970), ("exec", "", "+", "0", 5969),
            ("exec", "", "not ", "name", 5970), ("exec", "", "~", "2", 5969),
            ("exec", "", "-", "'abc'", 5966), ("single", "", "-", "z", 5972),
            ("eval", "", "not ", "y", 5976), ("func_type", "(X)->", "+", "Y", 5977),
            ("exec", "q = ", "-", "x", 5968), ("exec", "run(", "+", "42)", 5964)):
        for n in (first-1, first):
            yield mode, head+op*n+tail, n == first
    for mode, depth, first in (("eval", 1, 5947), ("eval", 2, 5919), ("exec", 1, 5960),
                               ("exec", 2, 5959), ("single", 3, 5933)):
        for n in (first-1, first):
            yield mode, "("*depth + "-"*n + "1" + ")"*depth, n == first
    for n in (64, 257, 2048, 10000):
        yield "exec", "+-~"*(n//3)+"-"*(n%3)+"k", n == 10000
    for op in ("+", "-", "~", "not "):
        yield "exec", op*10000+"x", True
        yield "eval", "(" + op*6000 + "1)", True
        yield "exec", "value = (" + op*6000 + "1)", True


def wire(command, stack):
    rc, out, err = run(command, stack)
    require(rc == 0 and not err, (command[:2], stack, rc, err[:128]))
    return json.loads(out)


def check(exe, path, stack):
    counts = Counter()
    for mode, text, rejected in cases():
        path.write_text(text)
        for mask in ("1024", "0"):
            if mode == "func_type" and mask == "0":
                continue
            expected = wire([sys.executable, "-ISB", "-c", REFERENCE, path, mode, mask], stack)
            require(bool(expected) == rejected, (mode, len(text), mask))
            result = wire([exe, path, "frontend", mode, "12", mask], stack)
            if rejected:
                require(expected == result, (mode, len(text), mask, result.get("category")))
                counts["memory"] += 1
            else:
                require(result.get("valid") is True, (mode, len(text), mask))
                counts["accepted"] += 1
            lane = "syntax" if mask == "1024" else "diagnostic"
            require(wire([exe, path, lane, "prefix", mode], stack) == expected, (lane, mode, len(text)))
    for prefix in ("", "print(7)\n"):
        # No output may escape before a later parse failure.
        text = prefix + "print(" + "-"*10000 + "1)"
        path.write_text(text)
        for args in (["-c", text], [path]):
            expected = run([sys.executable, "-ISB", *args], stack)
            require(expected[:2] == (1, b"") and expected[2].startswith(b"MemoryError:"), expected)
            require(run([ROOT/"build/coral", *args], stack) == expected, stack)
            counts["cli"] += 1
    require(counts == dict(memory=55, accepted=35, cli=4), counts)
    return counts


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        exe = build_adapter(stage)
        print(json.dumps({s: check(exe, stage/"prefix.py", s) for s in (4, 8)}))
