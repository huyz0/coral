"""Structural witnesses for the two competing expression retry branches."""
import ast
from collections import defaultdict
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arms
import engine
import further
import ordinary
import retry_arms
from probe import ROOT, compare_issue, observe, oracle, reference, require

COMMA = retry_arms.MESSAGE
GENERIC = "invalid syntax"
PRINT = "Missing parentheses in call to 'print'. Did you mean print(...)?"
EXEC = "Missing parentheses in call to 'exec'. Did you mean exec(...)?"

# The retry references are the only callers of the two diagnostic rules.
# Give each a distinct source and check the entire highlighted substring.
WITNESSES = (
    ("invalid_expression/1", 1168, "diagnostic", "[π ξ]", COMMA, "π ξ"),
    ("invalid_legacy_expression/1", 1161, "diagnostic", "[print ξ]", PRINT, "print ξ"),
    ("expression/1", 672, "retry-reference", "[print('ξ') ζ]", COMMA, "print('ξ') ζ"),
    ("expression/2", 673, "retry-reference", "[exec 'ξ', γ]", EXEC, "exec 'ξ', γ"),
)


def inventory():
    table, reserved, prior, seen = retry_arms.inventory()
    require(len(prior) == 407, "prior coverage")
    for _, _, left, source, competitor, _ in retry_arms.ARMS:
        for rhs in (source, competitor):
            for sep in (", ", " "):
                for prefix in ("", "(T)->"):
                    seen.add(f"{prefix}[{left}{sep}{rhs}]".encode())
    for key, line, kind, *_ in WITNESSES:
        require(key not in prior | reserved and table[key] == (line, kind, "-"), key)
        prior.add(key)
    require(len(prior) == 411, "overlapping grammar entries")
    return table, reserved, prior, seen


def cases():
    for key, _, _, text, message, span in WITNESSES:
        yield key, text, message, span
    yield "level-zero", "π ξ", GENERIC, "ξ"
    yield "name-string", "[π 'ξ']", GENERIC, "'ξ'"
    yield "legacy-string", "[print 'ξ']", PRINT, "print 'ξ'"
    for soft in ("match", "case", "type", "_"):
        yield soft, f"[{soft} ξ]", GENERIC, "ξ"
    # Each repair must expose the corresponding operands or call.
    yield "pair", "[π, ξ]", None, (ast.Name, ast.Name)
    yield "print-call", "[print(ξ)]", None, (ast.Call,)
    yield "call-pair", "[print('ξ'), ζ]", None, (ast.Call, ast.Name)
    yield "exec-call", "[exec('ξ', γ)]", None, (ast.Call,)


def check(stage, exe):
    path = stage/"input.py"
    checks, trees, records = [], defaultdict(list), []
    seen = inventory()[3]
    tested = set()
    for key, source, message, target in cases():
        for mode in ordinary.MODES:
            text = ("(T)->" if mode == "func_type" else "") + source
            raw = text.encode()
            require(raw not in seen and (mode, raw) not in tested, text)
            tested.add((mode, raw))
            row, requests, wires = observe(exe, path, "boundary", key, mode, raw)
            valid = message is None
            require(row["parsed"] == valid and row["ast"] == ("match" if valid else "rejected"), row)
            require(row["syntax"] == "match", row)
            if mode != "func_type":
                require(row["compiled"] == valid and row["code"] == row["ast"]
                        and row["diagnostic"] == "match", row)
            tree, error, _ = reference(raw, mode, 1024)
            if valid:
                root = (tree.returns if mode == "func_type" else
                        tree.body if mode == "eval" else tree.body[0].value)
                require(isinstance(root, ast.List) and tuple(map(type, root.elts)) == target, text)
                trees[mode].append((raw, ordinary.tree_wire(path, exe, mode, tree, None)))
            else:
                start = text.index(target) + 1
                require(error["msg"] == message and error["offset"] == start
                        and error["end_offset"] == start + len(target), error)
                for mutation in (dict(end_offset=start), dict(msg=PRINT if message == COMMA else COMMA)):
                    require(compare_issue(error | mutation, "ok", json.loads(wires[0])) != "match", text)
                if mode == "exec":
                    engine.cli(row, stage, raw)
                    require(row["file"] == row["command"] == "match", row)
            checks.append((requests, wires))
            records.append((raw, further.token_wire(exe, path, raw)[0]))
    return checks, trees, records


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp).resolve()
        checks, trees, records = check(stage, arms.build_adapter(stage))
    vm = ordinary.vm(checks, trees, records)
    require(len(checks) == 60 and vm == dict(requests=105, trees=16, token_streams=60), vm)
    print(json.dumps(dict(vm=vm, witnesses=[case[0] for case in WITNESSES])))


if __name__ == "__main__":
    main()
