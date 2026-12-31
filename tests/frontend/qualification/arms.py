"""Disjoint, inspectable witnesses for the pinned top-level grammar index.

No branching instrumentation. A case needs a unique source and line,
a specific AST discriminator and a competing semantic mutation. Fail
closed on source drift, diagnostic changes or an unexpected control.
"""
import ast
import collections
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arm_cases
import engine
import grammar
import schema_gaps
from probe import ENV, NAME, ROOT, compare_tree, digest, observe, oracle, reference, require
from test_parser import build_adapter


def select(node, path):
    for part in path.split(".") if path else ():
        if part == "length":
            node = len(node)
        elif part.isdigit():
            node = node[int(part)]
        else:
            node = getattr(node, part)
    return type(node).__name__ if isinstance(node, ast.AST) else node


def index():
    data = grammar.INDEX.read_bytes()
    require(digest(data) == "c6a6dd4a71b157dbe3e9681e6e40bc2ef90a4d865758c333adb3e1a1c57a3d48",
            "review changed grammar index against pinned source")
    entries = {}
    for row in data.decode().splitlines():
        rule, arm, line, kind, witness = row.split()
        key = rule + "/" + arm
        require(key not in entries, key)
        entries[key] = (int(line), kind, witness)
    return entries


def verified_wire(exe, path, raw, expected, other):
    # Keep the original adapter bytes only after independently expanding
    # the entire tree against the pinned CPython oracle. This is also the
    # expected serialization for the VM on the same source.
    path.write_bytes(raw)
    wire = subprocess.check_output([exe, path, "frontend", "exec", "12", "1024"],
                                   env=ENV, stdin=subprocess.DEVNULL, timeout=10)
    sample = json.loads(wire, object_pairs_hook=oracle.unique)
    require(compare_tree(expected, sample) == "match", raw)
    if other is not None:
        require(compare_tree(other, sample) != "match", "undetected alternative mutation")
    shifted = copy.deepcopy(expected)
    shifted["fields"]["body"][0]["attributes"]["end_col_offset"] += 1
    require("end_col_offset" in compare_tree(shifted, sample), "undetected range mutation")
    return wire


def inspect_arm(stage, exe, case):
    key, line, path, target, source, mutant, bad = case
    rows, checks, trees = [], [], []
    positive = None
    for role, text in (("source", source), ("mutant", mutant), ("negative", bad)):
        raw = text.encode()
        file = stage / "arm.py"
        row, entries, wires = observe(exe, file, "boundary", key + "-" + role, "exec", raw)
        parsed = row["parsed"]
        if role == "negative":
            require(not row["compiled"], (key, "valid negative"))
            engine.cli(row, stage, raw)
        else:
            require(parsed and row["compiled"] and row["tokens"] == "match", row)
        outcome = "match" if parsed else "rejected"
        require(row["ast"] == row["code"] == outcome, row)
        if parsed:
            tree = reference(raw, "exec", ast.PyCF_ONLY_AST)[0]
            expected = oracle.tree(tree)
            if role != "negative":
                require(len(tree.body) == 1, key)
                value = select(tree.body[0], path)
                hit = type(value) is type(target) and value == target
                require(hit == (role == "source"), (key, role, path, value))
            trees.append((raw, verified_wire(exe, file, raw, expected, positive)))
            if role == "source":
                positive = expected
        rows.append(row)
        checks.append((entries, wires))
    return rows, checks, trees


def native(stage, exe):
    entries = index()
    seen, observations = set(), {}
    checks, trees = [], []
    for case in arm_cases.cases():
        key, line, path, target, *texts = case
        require(entries[key] == (line, "ordinary", "-") and key not in observations, key)
        for text in texts:
            require(text not in seen, "duplicate source " + text)
            seen.add(text)
        rows, requests, buffers = inspect_arm(stage, exe, case)
        checks.extend(requests)
        trees.extend(buffers)
        observations[key] = dict(line=line, selector=path, expected=target, rows=rows)
    return observations, checks, trees


def tree_test(group, n, mode="Exec"):
    data = bytearray()
    ends = []
    for raw, wire in group:
        data.extend(raw)
        ends.append(len(data))
        data.extend(wire)
        ends.append(len(data))
    return f'''
test "full tree {n}" {{
    let data = std.enc.hex_decode_vec("{data.hex()}")?
    let ends: Vec<u64> = {ends}
    let start: u64 = 0
    for i in 0..{len(group)} {{
        let mid = ends[2*i]
        let end = ends[2*i+1]
        let item = frontend(compilation_source(data[start..mid])?, .{mode}, 12, 1024)?
        let wire = std.json.encode(item)
        assert std.bytes.of_str(wire) == data[mid..end]
        start = end
    }}
}}
'''


def vm(checks, trees):
    modules = [engine.vm_test(checks[i:i+8], i) for i in range(0, len(checks), 8)]
    modules.extend(tree_test(trees[i:i+4], i) for i in range(0, len(trees), 4))
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        engine.run_vm(Path(folder), "namespace coral\n" + "\n".join(modules), len(modules))
    return dict(requests=sum(len(entries) for entries, _ in checks), trees=len(trees))


def report(observations, vm_result):
    # A parsed positive alone cannot turn an entry green. The diagnostic
    # and CLI controls count even if another source reached the same rule.
    credited, deferred = set(), {}
    for key, case in observations.items():
        gaps = [r["key"] + "-" + lane for r in case["rows"]
                for lane in ("syntax", "diagnostic", "file", "command")
                if r.get(lane, "match") != "match"]
        if gaps:
            deferred[key] = gaps
        else:
            credited.add(key)
    table = index()
    prior = {k for k, (_, _, w) in table.items() if w != "-"}
    require(not prior.intersection(observations), "overlapping witness")
    remaining = collections.Counter(kind for k, (_, kind, _) in table.items()
                                    if k not in prior | credited)
    return dict(total=len(table), prior=len(prior), attempted=len(observations),
                added=len(credited), witnessed=len(prior | credited),
                untraced=sum(remaining.values()), by_kind=dict(remaining), deferred=deferred,
                schema=schema_gaps.classify(), vm=vm_result,
                fingerprint=digest(json.dumps(observations, sort_keys=True).encode()))


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        stage = Path(folder)
        observations, checks, trees = native(stage, build_adapter(stage))
    result = report(observations, vm(checks, trees))
    if "--observations" in sys.argv:
        print(json.dumps(observations, sort_keys=True), file=sys.stderr)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
