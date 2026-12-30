"""Compare a fixed qualification run with its complete observation fingerprint."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
import token

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe import HERE, ROOT, digest, inventory, observe, require, summary
import accounting
import engine
import grammar
import reduce
import recovery
from test_parser import build_adapter


def fingerprint(rows):
    return digest(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode())


def collect(stage, exe, full, save=None):
    rows, cases, spans, selected = [], [], [], []
    reductions, histories = {}, {}
    if full:
        require(digest((HERE/"reductions.jsonl").read_bytes()) ==
                "886fa350888f4ce7cdd38cb94fa20f0f09c1ec2a81f8281e43c59ac1876c20a2",
                "historical reduction set changed")
        for line in (HERE/"reductions.jsonl").read_text().splitlines():
            data = json.loads(line)
            require(data["key"] not in reductions, "duplicate reduction")
            reductions[data["key"]] = data
        require(len(reductions) == 102, "incomplete reduction set")
        require(len({r["before"] for r in reductions.values()}) == 102 and
                len({r["after"] for r in reductions.values()}) == 96, "reduction incidence drift")
    path = stage / "input.py"
    for group, key, mode, raw, use_vm in inventory(full):
        row, requests, wires = observe(exe, path, group, key, mode, raw)
        if full and group == "mutation":
            if key in reductions:
                histories[key] = reduce.replay(exe, path, raw, mode, reductions.pop(key))
            else:
                require(row["diagnostic"] == "match", "new mutation discrepancy")
        if not full:
            engine.cli(row, stage, raw)
            if group == "m2":
                spans.append(engine.span_fixture(exe, path, key, raw))
        if use_vm:
            cases.append((requests, wires))
            selected.append(row)
        rows.append(row)
        if save:
            print(json.dumps(row, sort_keys=True), file=save, flush=True)
    if full:
        require(fingerprint(histories) == "2c5aaef0b249848c1936f15ea80dbfaaaea3b3f9aa86574d985b8a4686048984",
                "changed original or reduced diagnostic status")
    require(not reductions, "missing discrepancy reduction")
    require(len(rows) == (1372 if full else 371), "incomplete corpus")
    require(len(selected) == (48 if full else 371), "incomplete VM selection")
    if not full:
        # One VM loop repeatedly alternates good and bad requests using a
        # fresh parser each time, exposing leakage within a single process.
        cases.extend([cases[0], cases[-1], cases[1], cases[-2]] * 8)
    # Dropping a refusal, reordering rows or accepting a rejected input
    # must all invalidate the fingerprint even if the totals look plausible.
    observed = fingerprint(rows)
    rejected = next(i for i, row in enumerate(rows) if not row["parsed"])
    changed = rows.copy()
    changed[rejected] = dict(rows[rejected], ast="false-accept")
    for altered in (rows[:rejected]+rows[rejected+1:], rows[::-1], changed):
        require(fingerprint(altered) != observed, "observation control undetected")
    counts = summary(rows)
    kinds = sorted({kind for row in rows for kind in row.get("kinds", [])})
    report = dict(cases=len(rows), digest=observed, groups=counts, kinds=kinds,
                  unobserved=sorted(set(token.tok_name.values())-set(kinds)),
                  records=sum(r.get("records", 0) for r in rows),
                  vm_sources=len(selected), vm_groups=summary(selected) if full else counts)
    group = "stdlib" if full else "authored"
    expected = json.loads((HERE/(group+".json")).read_text())["accounting"]
    report["accounting"] = accounting.check(rows, selected, full, expected)
    if not full:
        report["grammar"] = grammar.inventory(rows)
        report["index"] = digest(grammar.INDEX.read_bytes())
    return report, cases, spans


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stdlib", action="store_true")
    parser.add_argument("--observations", action="store_true", help="write metadata JSONL to stderr")
    args = parser.parse_args()
    group = "stdlib" if args.stdlib else "authored"
    expected = json.loads((HERE/(group+".json")).read_text())
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as tmp:
        stage = Path(tmp)
        adapter = build_adapter(stage)
        result, cases, spans = collect(stage, adapter, args.stdlib, sys.stderr if args.observations else None)
        if not args.stdlib:
            samples, checks = recovery.check(stage, adapter)
            require(len(samples) == 104 and fingerprint(samples) ==
                    "2e90032bdb9870a89ca1081ef748b13da00b9cb01a8d67ff47701c14587f0229",
                    "changed recovery coverage")
    if not args.stdlib:
        require(spans == json.loads((HERE/"m2.json").read_text()), "M2 span drift")
    require(result == expected, f"{group} changed, inspect observations: {result}")
    count = engine.vm(cases, 2 if args.stdlib else 16)
    boundary = None if args.stdlib else dict(inputs=len(samples), vm=engine.vm(checks, 12))
    print(json.dumps(dict(recovery=boundary, corpus=group, digest=result["digest"], rows=result["cases"],
                          vm=count, spans=len(spans), groups=result["groups"],
                          accounting=result["accounting"])))


if __name__ == "__main__":
    main()
