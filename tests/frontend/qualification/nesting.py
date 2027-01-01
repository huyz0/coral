"""Compare stack budgets, ASTs, modes and context without executing user code."""
import json
from pathlib import Path
import resource
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
import ordinary
from probe import ROOT, digest, observe, oracle, reference, require
from test_parser import build_adapter


# 255 signs plus power and the right-hand minus consume 257 steps.
BEYOND = "-~+"*85+"x**-y * 2"


def cases():
    # The original nine valid refusals. Distribute neighboring cases over
    # the other roots. FunctionType has no compile lane.
    for n in (129, 175, 200):
        for left, body, right in (("(", "value", ")"), ("[", "val", "]"), ("-", "z", "")):
            yield "exec", left*n+body+right*n
    for left, body, right in (
        ("f(", "α, β", ")"), ("{0:", "x | y", "}"), ("{", "x", "}"),
        ("(", "x", ",)"), ("a[", "1:2", "]"), ("[", "x for x in items", "]"),
        ("(", "x := 1", ")"), ("[\n", "α + β", "\n]"),
        ("(", "(λ + x).y[z]", ")"), ("f(", "k=1", ")"),
    ):
        yield "eval", left*150+body+right*150
    yield "single", "f([("*66+"α"+")])"*66+"\n"
    yield "func_type", "(T) -> "+"["*200+"Τ"+"]"*200
    yield "exec", "result = f'{"+ "("*170+"x"+")"*170+"}'"
    yield "eval", BEYOND
    yield "eval", "-~+"*84+"x**-y * 2"
    yield "eval", "~"*256+"x"
    yield "eval", "not "*200+"x < y and z"
    yield "exec", "result = "+"("*150+"yield 0"+")"*150
    yield "exec", "result = "+"("*150+"await x"+")"*150
    for left, bad, right in (("(", "x+", ")"), ("[", "x y", "]"), ("f(", "k=", ")"),
                             ("{k:", "x+", "}"), ("(", "x", ")")):
        n = 201 if bad == "x" else 150
        yield "exec", left*n+bad+right*n


def check(exe, path):
    old = resource.getrlimit(resource.RLIMIT_STACK)
    checks, trees, rows = [], [], []
    try:
        for budget in (4, 8):
            resource.setrlimit(resource.RLIMIT_STACK, (budget << 20, old[1]))
            for i, (mode, text) in enumerate(cases()):
                raw = text.encode()
                row, requests, wires = observe(exe, path, "nesting", str(i), mode, raw)
                expected = "match" if row["parsed"] else "rejected"
                if text == BEYOND:
                    require(row["parsed"] and row["compiled"], "unexpected oracle limit")
                    expected = "refused"
                for field in ("ast", "code"):
                    require(row.get(field, expected) == expected, row)
                if row["compiled"] is not False:
                    require(row["tokens"] == "match", row)
                if row["parsed"] and row["compiled"] is not False:
                    require(row["syntax"] == row.get("diagnostic", "match") == "match", row)
                if i == 30:
                    # The innermost missing keyword value must survive
                    # the compressed call chain at both stack budgets.
                    require(mode == "exec" and text == "f("*150+"k="+")"*150, row)
                    require(not row["parsed"] and not row["compiled"]
                            and row["syntax"] == row["diagnostic"] == "match"
                            and len(wires) == 2, row)
                    for wire in wires:
                        error = json.loads(wire, object_pairs_hook=oracle.unique)
                        require(error["stage"] == "parse" and error["category"] == "SyntaxError"
                                and error["msg"] == "expected argument value expression"
                                and (error["lineno"], error["offset"], error["end_lineno"],
                                     error["end_offset"]) == (1, 301, 1, 303), error)
                rows.append(row)
                if budget == 8:
                    checks.append((requests, wires))
                    if expected == "match":
                        tree = reference(raw, mode, 1024)[0]
                        wire = ordinary.tree_wire(path, exe, mode, tree, None)
                        trees.append(ordinary.arms.tree_test([(raw, wire)], i, ordinary.MODES[mode]))
    finally:
        resource.setrlimit(resource.RLIMIT_STACK, old)
    require(rows[:len(checks)] == rows[len(checks):], "stack-dependent observations")
    return rows[:len(checks)], checks, trees


def key_cases():
    # Immediately below, at and above the first compressed run.
    for outer, inner in ((65, 62), (65, 63), (126, 3), (127, 2), (127, 64)):
        for key in ("not", "await", "notable", "awaiting", "ｎｏｔ", "ａｗａｉｔ", "True", "0"):
            text = "("*outer + "{" + key + ":" + "("*inner + "x" + ")"*inner + "}" + ")"*outer
            # At 127 groups, not recurses beyond the original guard
            # before reaching the colon. Preserve the recorded gap.
            yield text, key not in ("not", "await"), outer == 127 and key == "not"


def check_keys(exe, path):
    old = resource.getrlimit(resource.RLIMIT_STACK)
    checks, trees, rows = [], [], []
    try:
        for budget in (4, 8):
            resource.setrlimit(resource.RLIMIT_STACK, (budget << 20, old[1]))
            for i, (text, valid, gap) in enumerate(key_cases()):
                raw = text.encode()
                row, requests, wires = observe(exe, path, "boundary", f"key-{i}", "exec", raw)
                require(row["parsed"] == row["compiled"] == valid, row)
                require(row["ast"] == row["code"] == ("match" if valid else "rejected"), row)
                require(row["syntax"] == row["diagnostic"] == ("missing" if gap else "match"), row)
                if valid:
                    require(row["tokens"] == "match", row)
                    if budget == 8:
                        tree = reference(raw, "exec", 1024)[0]
                        wire = ordinary.tree_wire(path, exe, "exec", tree, None)
                        trees.append(ordinary.arms.tree_test([(raw, wire)], 100+i))
                else:
                    engine.cli(row, path.parent, raw)
                    require(row["file"] == row["command"] == ("different" if gap else "match"), row)
                if budget == 8:
                    checks.append((requests, wires))
                rows.append(row)
    finally:
        resource.setrlimit(resource.RLIMIT_STACK, old)
    require(rows[:len(checks)] == rows[len(checks):], "stack-dependent key observations")
    return rows[:len(checks)], checks, trees


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        folder = Path(tmp)
        exe = build_adapter(folder)
        rows, checks, trees = check(exe, folder/"case.py")
        keys, more, extra = check_keys(exe, folder/"case.py")
    engine.vm(more, 1)
    engine.vm(checks, 1)
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        engine.run_vm(Path(tmp), "namespace coral\n" + "\n".join(trees+extra), len(trees)+len(extra))
    print(json.dumps(dict(inputs=len(rows), stacks=[4, 8], trees=len(trees),
                          requests=sum(len(r) for r, _ in checks),
                          keys=dict(inputs=len(keys), trees=len(extra), requests=sum(len(r) for r, _ in more),
                                    digest=digest(json.dumps(keys, sort_keys=True).encode())),
                          fingerprint=digest(json.dumps(rows, sort_keys=True).encode()))))


if __name__ == "__main__":
    main()
