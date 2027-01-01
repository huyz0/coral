"""Nesting rejection controls. Run after a release build, using CPython 3.12.16."""
from collections import Counter
import json
from pathlib import Path
import resource
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
import nesting
from probe import ROOT, compare_issue, observe, oracle, reference, require

DEPTH = "too many nested parentheses"


def cases():
    # Keep independent of whether the original cohort still tags a gap.
    for i, (mode, text) in enumerate(nesting.cases()):
        if 28 <= i <= 32:
            require(mode == "exec", i)
            yield f"nest-{i}", text
    for i, (text, valid, _) in enumerate(nesting.key_cases()):
        if i in (24, 32):
            require(not valid and text.startswith("("*127 + "{not:"), i)
            yield f"key-{i}", text

    for n in (1, 126, 127, 149):
        for op in ("+", "-", "*"):
            yield f"dict-{n}-{op}", "{k:"*n + "x"+op + "}"*n
    for left, right in (("(", ")"), ("[", "]"), ("{", "}")):
        yield f"depth-{left}", "π="+left*201+"x"+right*201
        yield f"line-{left}", "("*200+"\n  "+left+"\n"
    yield "refill", "print(1)\n"*70 + "("*201+"x"
    yield "adjacent", "("*199 + "x+" + ")"*199
    yield "keyword", "("*126 + "{not: x}" + ")"*126
    yield "mismatch", "["*200 + "x)"


def check(stage, exe):
    old = resource.getrlimit(resource.RLIMIT_STACK)
    all_rows = []
    checks = []
    try:
        for budget in (4, 8):
            resource.setrlimit(resource.RLIMIT_STACK, (budget << 20, old[1]))
            rows = []
            for key, text in cases():
                raw = text.encode()
                row, entries, reports = observe(exe, stage/"input.py", "boundary", key, "exec", raw)
                require(not row["parsed"] and not row["compiled"], row)
                require(row["ast"] == row["code"] == "rejected", row)
                require(row["syntax"] == row["diagnostic"] == "match" and len(reports) == 2, row)
                expected = reference(raw, "exec", 1024)[1]
                for wire in reports:
                    actual = json.loads(wire, object_pairs_hook=oracle.unique)
                    for change in ({"offset": expected["offset"]+1}, {"msg": "wrong diagnostic"}):
                        require(compare_issue(expected | change, "ok", actual) != "match", key)
                    if key.startswith(("depth-", "line-")) or key in ("nest-32", "refill"):
                        require(actual["stage"] == "scan" and actual["msg"] == DEPTH, key)
                engine.cli(row, stage, raw)
                require(row["file"] == row["command"] == "match", row)
                rows.append(row)
                if budget == 8:
                    checks.append((entries, reports))
            all_rows.append(rows)
    finally:
        resource.setrlimit(resource.RLIMIT_STACK, old)
    require(all_rows[0] == all_rows[1] and len(checks) == 29, "nesting budget or case drift")
    require(len({r["sha256"] for r in all_rows[0]}) == len(checks), "duplicate nesting control")
    return checks, Counter(row["syntaxStage"] for row in all_rows[0])


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        stage = Path(folder)
        checks, stages = check(stage, nesting.build_adapter(stage))
    requests = engine.vm(checks, 1)
    require(requests == 58, requests)
    print(json.dumps(dict(stacks=[4, 8], api=requests, files=len(checks), commands=len(checks), stages=stages)))


if __name__ == "__main__":
    main()
