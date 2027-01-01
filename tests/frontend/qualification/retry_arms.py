"""Inspect expression_without_invalid via the enclosing comma diagnostic."""
import ast
from collections import defaultdict
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arms
import engine
import further
import ordinary
import ordinary_cases
from probe import ROOT, compare_issue, digest, observe, oracle, reference, require
from single_byte import COMMENTS

# Each control changes the ordered alternative and its diagnostic end.
ARMS = (
    ("expression_without_invalid/1", 1157, "π", "χ if β else γ", "χ or β", ast.IfExp),
    ("expression_without_invalid/2", 1158, "δ", "r or s", "r if s else t", ast.BoolOp),
    ("expression_without_invalid/3", 1159, "ω", "lambda ξ: ξ+1", "v and u", ast.Lambda),
)
MESSAGE = "invalid syntax. Perhaps you forgot a comma?"


def inventory():
    table, reserved, prior, seen = ordinary.inventory()
    require(digest((HERE/"ordinary.json").read_bytes()) ==
            "6671c25a860a3e928463b3ab8f2fdb21ecf1b8dd5b78b307e2ac69cddbd313c6",
            "reconcile ordinary grammar results")
    for key, _, _, _, *forms in ordinary_cases.cases():
        prior.add(key)
        seen.update(s.encode() for s in forms[:3])
    prior.update(("func_type_comment/1", "func_type_comment/3"))
    seen.update(COMMENTS)
    require(len(prior) == 404 and "assignment_expression/1" in prior, "prior coverage")
    for key, line, *_ in ARMS:
        require(key not in reserved | prior and table[key] == (line, "ordinary", "-"), key)
        prior.add(key)
    remaining = sorted(k for k in table.keys() - prior if table[k][1] == "ordinary")
    require(remaining == ["statement_newline/3", "statement_newline/4"], remaining)
    return table, reserved, prior, seen


def check(stage, exe):
    prior = inventory()[3]
    seen = set()
    checks, trees, records = [], defaultdict(list), []
    path = stage/"input.py"
    for key, _, left, source, competitor, kind in ARMS:
        for mode in ordinary.MODES:
            prefix = "(T)->" if mode == "func_type" else ""
            original = None
            for rhs in (source, competitor):
                # Inserting the comma exposes exactly the right-hand
                # expression as a list element, without changing its text.
                for sep in (", ", " "):
                    valid = sep == ", "
                    text = prefix + "[" + left + sep + rhs + "]"
                    raw = text.encode()
                    require(raw not in prior and (mode, raw) not in seen, text)
                    seen.add((mode, raw))
                    row, requests, wires = observe(exe, path, "boundary", key, mode, raw)
                    require(row["parsed"] == valid and row["compiled"] in (None, valid), row)
                    require(row["ast"] == ("match" if valid else "rejected"), row)
                    if mode != "func_type":
                        require(row["code"] == row["ast"] and row["diagnostic"] == "match", row)
                    require(row["syntax"] == "match", row)
                    tree, error, _ = reference(raw, mode, 1024)
                    if valid:
                        root = (tree.returns if mode == "func_type" else
                                tree.body if mode == "eval" else tree.body[0].value)
                        require(isinstance(root, ast.List) and len(root.elts) == 2, text)
                        right = root.elts[1]
                        require(ast.get_source_segment(text, right) == rhs and
                                isinstance(right, kind) == (rhs == source), text)
                        trees[mode].append((raw, ordinary.tree_wire(path, exe, mode, tree, original)))
                        original = tree
                    else:
                        require(error["msg"] == MESSAGE and error["offset"] == len(prefix)+2
                                and error["end_offset"] == len(text), error)
                        # A successful prefix parse of the right operand
                        # cannot justify a range reaching the last token.
                        error["end_offset"] -= 1
                        require(compare_issue(error, "ok", json.loads(wires[0])) != "match", text)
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
    require(len(checks) == 48 and vm == dict(requests=84, trees=24, token_streams=48), vm)
    print(json.dumps(dict(vm=vm, witnesses=[case[0] for case in ARMS])))


if __name__ == "__main__":
    main()
