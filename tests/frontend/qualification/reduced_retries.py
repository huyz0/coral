"""Parse distinct reduced inputs only. No CLI or evaluation of library bytes."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
from probe import HERE, ROOT, compare_issue, digest, inventory, observe, oracle, reference, require
from test_parser import build_adapter


def reduced():
    data = (HERE / "reductions.jsonl").read_bytes()
    require(digest(data) == "886fa350888f4ce7cdd38cb94fa20f0f09c1ec2a81f8281e43c59ac1876c20a2",
            "historical reductions changed")
    entries = [json.loads(line, object_pairs_hook=oracle.unique) for line in data.splitlines()]
    pending = {entry["key"]: entry for entry in entries}
    require(len(pending) == len({r["before"] for r in entries}) == 102, "reduction history drift")
    seen = set()
    for group, key, mode, raw, _ in inventory(True):
        if group != "mutation" or key not in pending:
            continue
        record = pending.pop(key)
        require(mode == record["mode"] == "exec" and digest(raw) == record["before"], key)
        for first, last in record["deletions"]:
            require(0 <= first < last <= len(raw), key)
            raw = raw[:first] + raw[last:]
        require(len(raw) == record["length"] and digest(raw) == record["after"], key)
        if raw not in seen:
            seen.add(raw)
            yield "reduced", key, mode, raw, False
    require(not pending and len(seen) == 96, "missing reduced bytes")


def controls():
    for mode in ("exec", "single", "eval"):
        for text in ('(obj.x f"{z}")', 'f(x=1, q"v", k=(', 'f(x=1, "ab",\n=1)',
                     '(:', '((:', 'f(a=b, c)', 't f"{:', 'f(x=1, q"v", k=2)'):
            yield mode, (text + "\n").encode(), False
    for mode in ("exec", "single", "eval", "func_type"):
        prefix = "()->" if mode == "func_type" else ""
        for expr in ("{a:1, f(x+,)}", "{a:1, (x+,)}", "{a:1, obj.f(x+,)}"):
            yield mode, (prefix + expr).encode(), False
    for mode in ("exec", "single"):
        for text in ("f(): int", "f(): o(x y)", "f(): o(k=1,y)", "x: o(k=1,y)",
                     "def f():x y(\n)", "if x:\n a b(\n)", "x=y except E:\n pass\nz)"):
            yield mode, (text + "\n").encode(), False
        for text in ("v: o(k=1)", "obj.v: T", "a[0]: o(x, y)", "f(x, y=1)"):
            yield mode, (text + "\n").encode(), True
    for text in ("del a+,q\n(", "del a+,q", "1 2; f(): o(x y)", "x =\nf(): o(k=1,y)"):
        yield "exec", text.encode(), False


def cases():
    yield from reduced()
    checks = list(controls())
    index = [(m, digest(raw), valid) for m, raw, valid in checks]
    require(digest(json.dumps(index).encode()) ==
            "315587f417a13aadd37002e18dbae144a717fc98d411c3be17d3dc4894c78f84", "control drift")
    for i, (mode, raw, valid) in enumerate(checks):
        yield "control", f"retry-{i}", mode, raw, valid


def check(stage, exe):
    checks, counts = [], Counter()
    for group, key, mode, raw, valid in cases():
        row, requests, wires = observe(exe, stage/"input.py", group, key, mode, raw)
        require(row["parsed"] is valid, row)
        if mode != "func_type":
            require(row["compiled"] is valid, row)
        expected = "match" if valid else "rejected"
        require(row["ast"] == row.get("code", expected) == expected, row)
        require(row["syntax"] == row.get("diagnostic", "match") == "match", row)
        if valid:
            require(row["tokens"] == "match", row)
        else:
            for entry, wire in zip(requests, wires, strict=True):
                _, error, _ = reference(raw, mode, entry[3])
                actual = json.loads(wire, object_pairs_hook=oracle.unique)
                for change in ({"msg": "changed"}, {"offset": error["offset"] + 1}):
                    require(compare_issue(error | change, "ok", actual) != "match", key)
        counts[group] += 1
        counts[group + "_requests"] += len(requests)
        checks.append((requests, wires))
    require(counts == dict(reduced=96, reduced_requests=192, control=62, control_requests=121), counts)
    return checks, counts


def vm_batches(checks):
    # Keep each reduced input and its paired masks together, in the
    # original order. Long reductions otherwise dominate a single VM
    # invocation. Each batch uses the shared runner's unchanged limits.
    batch = []
    size = 0
    for entries, reports in checks:
        raw = entries[0][0]
        if batch and size + len(raw) > 48 * 1024:
            yield batch
            batch, size = [], 0
        batch.append((entries, reports))
        size += len(raw)
    if batch:
        yield batch


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        checks, counts = check(stage, build_adapter(stage))
    vm = sum(engine.vm(batch, 1) for batch in vm_batches(checks))
    require(vm == 313, vm)
    print(json.dumps(dict(vm=vm, **counts)))


if __name__ == "__main__":
    main()
