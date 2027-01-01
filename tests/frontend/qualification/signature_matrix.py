"""Retained syntax and compile probes. Build release before running."""
import ast
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arms
import engine
import nul
from probe import NAME, ROOT, compare_issue, compare_tree, digest, invoke, oracle, reference, require
from signature_matrix_cases import FORMER, MATRICES, rows


def check(exe, path, mode, raw, flags):
    path.write_bytes(raw)
    entries, wires = [], []
    tree = None
    for lane, bit in (("syntax", ast.PyCF_ONLY_AST), ("diagnostic", 0)):
        mask = bit | flags
        ref, error, _ = reference(raw, mode, mask)
        if bit and ref is not None:
            tree = oracle.tree(ref)
        status, sample = invoke(exe, path, "frontend", mode, "12", str(mask))
        if tree is None:
            require(status == "refused", (raw, mode, mask, status))
            valid, code_flags = False, 0
        else:
            require(status == "ok" and compare_tree(tree, sample) == "match", (raw, mode, mask, status, sample))
            valid, code_flags = sample["valid"], sample["code_flags"]
            require(valid is (error is None), (raw, mask, valid, error))
            if valid:
                require(code_flags == (0 if bit else ref.co_flags), (raw, mask, code_flags))
        status, wire = invoke(exe, path, lane, NAME, mode, *([str(flags)] if flags else []))
        require(status == "ok", (raw, lane, status))
        actual = json.loads(wire, object_pairs_hook=oracle.unique)
        require(compare_issue(error, status, actual) == "match", (raw, mask, actual, error))
        entries.append((raw, mode, 12, mask, tree is not None, valid, code_flags))
        wires.append(wire)
    return entries, wires


def run(stage, exe):
    totals, checks, typed = Counter(), [], []
    for name, cases in rows():
        require((len(cases), digest(json.dumps(cases).encode())) == MATRICES[name], name)
        flags = ast.PyCF_TYPE_COMMENTS if name == "typed" else 0
        for i, (mode, text) in enumerate(cases):
            raw = text.encode()
            pair = check(exe, stage/"case.py", mode, raw, flags)
            totals[name] += 1
            if i in FORMER[name]:
                require(not pair[0][0][4], (name, i))
                totals["former"] += 1
            elif name == "targets" and pair[0][0][4] and not pair[0][1][5]:
                totals["compileOnlyTargets"] += 1
            else:
                continue
            (typed if flags else checks).append(pair)
            if not flags and mode == "exec":
                row = dict(group="boundary", mode=mode, key=f"{name}-{i}", compiled=False)
                engine.cli(row, stage, raw)
                require(row["file"] == row["command"] == "match", row)
                totals["launches"] += 2
        print(name, totals[name], flush=True)
    require(totals["former"] == 216 and totals["compileOnlyTargets"] == 6, totals)
    nul.vm(checks, typed, [])
    totals["vmRequests"] = 2 * (len(checks) + len(typed))
    print(json.dumps(totals, sort_keys=True))


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        run(Path(folder), arms.build_adapter(Path(folder)))
