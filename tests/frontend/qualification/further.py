"""Disjoint ordinary grammar witnesses beyond the original two sets."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arm_cases
import arms
import engine
import more_cases
import recovery
from probe import ENV, ROOT, digest, inventory, oracle, require, tokens


def previous(table):
    # The predecessor's full independent gate still runs first. Never
    # merge the earlier deferred row into either the new or credited set.
    raw = (HERE / "arms.json").read_bytes()
    require(digest(raw) == "91fdebbebdfb82d00d1f5f2a146f6f9e3b7fb583a1bdffd20b513f531d47253c",
            "reconcile earlier evidence before extending it")
    earlier = json.loads(raw)
    initial = {k for k, (_, _, name) in table.items() if name != "-"}
    tried = {row[0] for row in arm_cases.cases()}
    witnessed = initial | (tried - earlier["deferred"].keys())
    require(len(tried) == earlier["attempted"] and len(witnessed) == earlier["witnessed"],
            "prior inventory overlap")
    seen = {text.encode() for row in arm_cases.cases() for text in row[4:]}
    seen.update(raw for _, _, _, raw, _ in inventory(False))
    for name, generate in vars(recovery).items():
        if name.endswith("_ranges") or name in {"inputs", "debug_fields", "braces",
                                               "malformed_prefixes", "encoded_literals"}:
            seen.update(raw for _, raw, _ in generate())
    return initial | tried, witnessed, seen


def token_wire(exe, file, raw):
    # Also check tokens for trees whose context prevents compilation.
    file.write_bytes(raw)
    wire = subprocess.check_output([exe, file, "records"], env=ENV,
                                   stdin=subprocess.DEVNULL, timeout=10)
    actual = json.loads(wire, object_pairs_hook=oracle.unique)
    expected = tokens(raw)
    require(not oracle.difference(expected, actual, "records"), raw)
    next(t for t in expected if t["kind"] != "ENCODING")["end_column"] += 1
    require(oracle.difference(expected, actual, "records"), "missed token range mutation")
    return wire, len(actual)


def native(stage, exe):
    table = arms.index()
    reserved, _, seen = previous(table)
    observations, checks, trees, records = {}, [], [], []
    for case in more_cases.cases():
        key, line, path, target, *texts = case
        require(key not in reserved and key not in observations and
                table[key] == (line, "ordinary", "-"), key)
        for text in texts:
            require(text.encode() not in seen, "reused control " + text)
            seen.add(text.encode())
        rows, requests, buffers = arms.inspect_arm(stage, exe, case)
        for row, text in zip(rows, texts, strict=True):
            if row["parsed"]:
                raw = text.encode()
                wire, n = token_wire(exe, stage / "tokens.py", raw)
                row["token_digest"] = digest(wire)
                row["public_tokens"] = n
                records.append((raw, wire))
        observations[key] = dict(line=line, selector=path, expected=target, rows=rows)
        checks.extend(requests)
        trees.extend(buffers)
    require([s for s, _ in trees] == [s for s, _ in records], "token selection")
    return observations, checks, trees, records


def record_test(group, n):
    data, ends = bytearray(), []
    for raw, wire in group:
        data.extend(raw)
        ends.append(len(data))
        data.extend(wire)
        ends.append(len(data))
    return f"""
test "public records {n}" {{
    let data = std.enc.hex_decode_vec("{data.hex()}")?
    let ends: Vec<u64> = {ends}
    let start: u64 = 0
    for i in 0..{len(group)} {{
        let mid = ends[2*i]
        let end = ends[2*i+1]
        let wire = records_json(source_bytes(data[start..mid])?)?
        assert std.bytes.of_str(wire) == data[mid..end]
        start = end
    }}
}}
"""


def vm(checks, trees, records):
    result = arms.vm(checks, trees)
    adapter = (ROOT / "tests/frontend/parser_adapter.blood").read_text()
    start = adapter.index("@derive(std.Json)\nstruct PublicToken")
    code = adapter[start:adapter.index("namespace coral.parser_test", start)]
    groups = [record_test(records[i:i+4], i) for i in range(0, len(records), 4)]
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        engine.run_vm(Path(folder), "namespace coral\n" + code + "\n".join(groups), len(groups))
    return dict(result, token_streams=len(records))


def report(observations, vm_result):
    table = arms.index()
    _, prior, _ = previous(table)
    gaps = arms.report(observations, vm_result)["deferred"]
    credited = observations.keys() - gaps.keys()
    remaining = Counter(kind for key, (_, kind, _) in table.items() if key not in prior | credited)
    rows = [r for case in observations.values() for r in case["rows"]]
    return dict(total=len(table), previous=len(prior), attempted=len(observations),
                added=len(credited), witnessed=len(prior | credited), by_kind=dict(remaining),
                untraced=sum(remaining.values()), deferred=gaps,
                context_only=sum(r["parsed"] and not r["compiled"] for r in rows),
                streams=sum(r["parsed"] for r in rows), tokens=sum(r.get("public_tokens", 0) for r in rows),
                vm=vm_result, fingerprint=digest(json.dumps(observations, sort_keys=True).encode()))


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        stage = Path(folder)
        observations, checks, trees, records = native(stage, arms.build_adapter(stage))
    result = report(observations, vm(checks, trees, records))
    if "--observations" in sys.argv:
        print(json.dumps(observations, sort_keys=True), file=sys.stderr)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
