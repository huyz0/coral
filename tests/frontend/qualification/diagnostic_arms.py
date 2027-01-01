"""Structural witnesses for diagnostic alternatives and retry references.

The pinned sources, alternative lines and repair shapes require independent
review. This records observable behavior, not runtime PEG branch counters.
"""
import ast
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arms
from diagnostic_cases import cases
import engine
import expression_retries
import further
import ordinary
from probe import ROOT, compare_issue, digest, observe, oracle, reference, require


def inventory():
    table, reserved, prior, seen = expression_retries.inventory()
    for _, source, *_ in expression_retries.cases():
        seen.update((source.encode(), ("(T)->" + source).encode()))
    require(len(prior) == 411, "prior grammar coverage")
    fixtures = list(cases())
    require(digest(json.dumps(fixtures).encode()) ==
            "19e0b23598b6e966896f1aa1733c25c761757b1ad6e7900f90387e3a50b41017", "review changed diagnostic cases")
    for key, line, bad, _, good, _ in fixtures:
        kind = "diagnostic" if key.startswith("invalid_") else "retry-reference"
        require(key not in prior | reserved and table[key] == (line, kind, "-"), key)
        prior.add(key)
        for source in (bad, good):
            require(source.encode() not in seen, (key, source))
            seen.add(source.encode())
    remaining = Counter(table[key][1] for key in table.keys() - prior)
    require(len(prior) == 475 and remaining == {
        "ordinary": 2, "diagnostic": 84, "retry-reference": 23, "inline-error": 3}, remaining)
    return table, reserved, prior, seen


def check(stage, exe, generate=cases):
    path = stage/"input.py"
    checks, trees, records = [], [], []
    for key, _, bad, message, good, root in generate():
        for valid, text in ((False, bad), (True, good)):
            raw = text.encode()
            row, requests, wires = observe(exe, path, "boundary", key, "exec", raw)
            require(row["parsed"] == row["compiled"] == valid, row)
            require(row["ast"] == row["code"] == ("match" if valid else "rejected"), row)
            require(row["syntax"] == row["diagnostic"] == "match", row)
            tree, error, _ = reference(raw, "exec", ast.PyCF_ONLY_AST)
            if valid:
                require(len(tree.body) == 1, key)
                stmt = tree.body[0]
                node = stmt.value if isinstance(stmt, ast.Expr) else stmt
                require(type(node).__name__ == root and row["tokens"] == "match", row)
                trees.append((raw, ordinary.tree_wire(path, exe, "exec", tree, None)))
            else:
                indent = message.startswith("expected an indented block")
                category = "IndentationError" if indent else "SyntaxError"
                require(error["msg"] == message and error["category"] == category, (key, error))
                wrong = "invalid syntax" if message != "invalid syntax" else "expected value"
                for wire in wires:
                    for change in ({"msg": wrong}, {"offset": error["offset"] + 1}):
                        require(compare_issue(error | change, "ok", json.loads(wire)) != "match", key)
                engine.cli(row, stage, raw)
                require(row["file"] == row["command"] == "match", row)
            records.append((raw, further.token_wire(exe, path, raw)[0]))
            checks.append((requests, wires))
    return checks, trees, records


def main():
    oracle.reference()
    table, _, prior, _ = inventory()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp).resolve()
        checks, trees, records = check(stage, arms.build_adapter(stage))
    vm = further.vm(checks, trees, records)
    require(len(checks) == 128 and vm == dict(requests=256, trees=64, token_streams=128), vm)
    print(json.dumps(dict(vm=vm, file=64, command=64, witnessed=len(prior),
                          remaining=Counter(table[k][1] for k in table.keys() - prior),
                          witnesses=[case[0] for case in cases()])))


if __name__ == "__main__":
    main()
