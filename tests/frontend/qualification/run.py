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


def collect(stage, exe, full, save=None, *, witnesses=()):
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
        # Check exceptions and the absence of a diagnostic on successful inputs.
        require(row["syntax"] == "match" and
                (mode == "func_type" or row["diagnostic"] == "match"), (group, key, mode, row))
        if full and group == "mutation":
            if key in reductions:
                histories[key] = reduce.replay(exe, path, raw, mode, reductions.pop(key))
            else:
                require(row["diagnostic"] == "match", "new mutation discrepancy")
        if not full:
            engine.cli(row, stage, raw)
            if row["compiled"] is False:
                for lane in ("file", "command"):
                    if lane in row:
                        require(row[lane] == "match", (key, lane, row))
            if group == "m2":
                spans.append(engine.span_fixture(exe, path, key, raw))
        if use_vm:
            cases.append((requests, wires))
            selected.append(row)
        rows.append(row)
        if save:
            print(json.dumps(row, sort_keys=True), file=save, flush=True)
    if full:
        require(all(original and reduced for _, _, original, reduced in histories.values()),
                "unmatched diagnostic in a reduction history")
        require(fingerprint(histories) == "d58267a3e4500a27c01bf03a58019f30b5278f249b52d5f36dbe8db3d20cfa36",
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
        report["grammar"] = grammar.inventory([*rows, *witnesses])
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
        name_rows, debug_rows = [], []
        if not args.stdlib:
            name_rows, name_checks = recovery.check(stage, adapter, recovery.name_ranges, "name")
            require(len(name_rows) == 184 and fingerprint(name_rows[:84]) ==
                    "25059f3b1eec682832988d057a66c0a9714f2e1381a764558de75dc1fb2b3837",
                    "changed ordinary named string inventory")
            require(fingerprint(name_rows[:168]) ==
                    "a9266684504e6d56c01ee0eca037d78e5a9bb258e22495043124a2861332e56b",
                    "changed standalone named text inventory")
            require(fingerprint(name_rows) ==
                    "94ca5b3ba5f0f639ab6611801bebfdb8de5299e9fdd23836f3f14d067306f046",
                    "changed formatted sibling inventory")
            recovery.sibling_controls(stage, adapter)
            debug_rows, debug_checks = recovery.check(stage, adapter, recovery.debug_fields, "debug")
            require(len(debug_rows) == 100 and fingerprint(debug_rows) ==
                    "ab5f43256b3c8f470f5976c7c1a81ee191057eff359a73598e9233f6a4b09af7",
                    "changed formatted debug inventory")
        result, cases, spans = collect(stage, adapter, args.stdlib, sys.stderr if args.observations else None,
                                       witnesses=[*name_rows, *debug_rows])
        if not args.stdlib:
            samples, checks = recovery.check(stage, adapter)
            require(len(samples) == 104 and fingerprint(samples) ==
                    "2e90032bdb9870a89ca1081ef748b13da00b9cb01a8d67ff47701c14587f0229",
                    "changed recovery coverage")
            brace_rows, brace_checks = recovery.check(stage, adapter, recovery.braces, "brace")
            require(len(brace_rows) == 143 and fingerprint(brace_rows) ==
                    "29ac5dde1b546583b3009fad87aefbb46f9be7bd71a6a5efcdaf14f98136c70d",
                    "changed f-string brace coverage")
            prefix_rows, prefix_checks = recovery.check(stage, adapter, recovery.malformed_prefixes, "prefix")
            require(len(prefix_rows) == 144 and fingerprint(prefix_rows) ==
                    "7592251c2073dfdad1313c38a8a5bb94dfda38342b6003231a29bd593430ec15",
                    "changed malformed prefix coverage")
            encoded_rows, encoded_checks = recovery.check(stage, adapter, recovery.encoded_literals, "encoded")
            require(len(encoded_rows) == 186 and fingerprint(encoded_rows) ==
                    "1ec9589dafc15ba7bb2ea9498228bf474e2981461dd63dd80555c4f7d4b51781",
                    "changed encoded literal coverage")
            escape_rows, escape_checks = recovery.check(stage, adapter, recovery.escape_ranges, "escape")
            require(len(escape_rows) == 144 and fingerprint(escape_rows) ==
                    "55a2e36f8ec2ebc1dbf9766fefa6bf6a4b6f04ce914150c4e5f4310bdc24a88d",
                    "changed escape range coverage")
            bracket_rows, bracket_checks = recovery.check(stage, adapter, recovery.bracket_ranges, "bracket")
            require(len(bracket_rows) == 289 and fingerprint(bracket_rows) ==
                    "9dff820c4159adca3423d198b0e52329aabac6fe4b8be1ec5c639cceeadcb12c",
                    "changed closing bracket coverage")
            indent_rows, indent_checks = recovery.check(stage, adapter, recovery.indent_ranges, "indent")
            require(len(indent_rows) == 256 and fingerprint(indent_rows) ==
                    "cd90ee3ee836e440ae418ec44484ebb2e52116257b168bce943f4278f520dc50",
                    "changed missing indentation coverage")
            delimiter_rows, delimiter_checks = recovery.check(
                stage, adapter, recovery.delimiter_ranges, "delimiter")
            require(len(delimiter_rows) == 188 and fingerprint(delimiter_rows) ==
                    "8f5444db3fcfb22da87151372b88a1ff065f71e658b95ec3299d66ddfce8b82c",
                    "changed delimiter retry coverage")
            root_rows, root_checks = recovery.check(stage, adapter, recovery.root_ranges, "root")
            require(len(root_rows) == 306 and fingerprint(root_rows) ==
                    "29eef0f6c030c8c1a674e6709a6e1420587a3937973f9bbb9fd9c75c7426b529",
                    "changed root precedence coverage")
            comma_rows, comma_checks = recovery.check(stage, adapter, recovery.comma_ranges, "comma")
            require(len(comma_rows) == 244 and fingerprint(comma_rows) ==
                    "bd003d1543be29e50b517cd3c399814f53f77328e932693c5aa4fbc2e5ac39f5",
                    "changed adjacency diagnostics or neighbors")
            alias_rows, alias_checks = recovery.check(stage, adapter, recovery.alias_ranges, "alias")
            require(len(alias_rows) == 193 and fingerprint(alias_rows) ==
                    "fe58bc919cdef928781b416f4a614a318ee7bbe2163bd73a25dd86bb99510030",
                    "changed alias retry diagnostics or neighbors")
            header_rows, header_checks = recovery.check(stage, adapter, recovery.header_ranges, "header")
            require(len(header_rows) == 137 and fingerprint(header_rows) ==
                    "bfa12a07cd5d88e6f917d59489c3509e56ee3fb436d2ebfe95f3d49e35f9e70a",
                    "changed unclosed headers or neighbors")
            condition_rows, condition_checks = recovery.check(
                stage, adapter, recovery.condition_ranges, "condition")
            require(len(condition_rows) == 187 and fingerprint(condition_rows) ==
                    "ecf95b5174a7e79be1e7f0859c0b60a2f866cc814c21154fe1e9df98d2ef5bec",
                    "changed condition assignments or neighbors")
            signature_rows, signature_checks = recovery.check(
                stage, adapter, recovery.signature_ranges, "signature")
            require(len(signature_rows) == 272 and fingerprint(signature_rows) ==
                    "4fcc61a0a2232270bdace3b81a0ac3c985091880778e556890e6828babaa94db",
                    "changed signature failures or neighbors")
            adjacent_rows, adjacent_checks = recovery.check(stage, adapter, recovery.adjacent_ranges, "adjacent")
            require(len(adjacent_rows) == 200 and fingerprint(adjacent_rows) ==
                    "b36fd26519eecb6314bb03d4d4e0ec97a56bddecabbfe31f9829ae76521ba068",
                    "changed adjacent primary and argument observations")
            expr_rows, expr_checks = recovery.check(stage, adapter, recovery.completed_ranges, "expr")
            require(len(expr_rows) == 198 and fingerprint(expr_rows) ==
                    "172d4604ab0a0e32701a044bccf75fcef3854474056e4531b0fc3454e31f1595",
                    "changed completed expression diagnostics or neighbors")
            close_rows, close_checks = recovery.check(stage, adapter, recovery.close_ranges, "close")
            require(len(close_rows) == 184 and fingerprint(close_rows) ==
                    "3c0d8bcfe74ced30830388d90d36bedf093d5dc0899363abcc25abd8ab7befef",
                    "changed competing delimiter diagnostics or neighbors")
            item_rows, item_checks = recovery.check(stage, adapter, recovery.item_ranges, "item")
            require(len(item_rows) == 82 and fingerprint(item_rows) ==
                    "484944c860e044dc897ad2ac62ba07fd95bdf1bb275f456beccc75b750251d9e",
                    "changed missing-item diagnostics or neighbors")
            deletion_rows, deletion_checks = recovery.check(stage, adapter, recovery.deletion_ranges, "deletion")
            require(len(deletion_rows) == 156 and fingerprint(deletion_rows) ==
                    "8e6dc63cb50057f2ec19f2218a220ff16af1d5a08381d711a36644d6f4ab577f",
                    "changed deletion or grouped condition controls")
            recalled_rows, recalled_checks = recovery.check(stage, adapter, recovery.recalled_ranges, "recalled")
            require(len(recalled_rows) == 210 and fingerprint(recalled_rows) ==
                    "eb1664378ec45f91a9fec832eefdeffb0895887d56dd3de2adfcd77a91a55bc7",
                    "changed continued deletion diagnostics or neighbors")
            key_rows, key_checks = recovery.check(stage, adapter, recovery.key_clause_ranges, "key-clause")
            require(len(key_rows) == 103 and fingerprint(key_rows) ==
                    "997c5b8bafe706c5fe8ca49f6436303bb310327234fb7421522e030df91d273b",
                    "changed dictionary or try-clause observations")
            valid_files = recovery.encoded_files(stage)
            require(valid_files == 12, "changed valid encoded file inventory")
    if not args.stdlib:
        require(spans == json.loads((HERE/"m2.json").read_text()), "M2 span drift")
    require(result == expected, f"{group} changed, inspect observations: {result}")
    count = engine.vm(cases, 2 if args.stdlib else 16)
    boundary = None if args.stdlib else dict(inputs=len(samples), vm=engine.vm(checks, 12))
    braces = None if args.stdlib else dict(inputs=len(brace_rows), vm=engine.vm(brace_checks, 12))
    prefixes = None if args.stdlib else dict(inputs=len(prefix_rows), vm=engine.vm(prefix_checks, 12))
    debug = None if args.stdlib else dict(inputs=len(debug_rows), vm=engine.vm(debug_checks, 12))
    names = None if args.stdlib else dict(inputs=len(name_rows), vm=engine.vm(name_checks, 12))
    signatures = None if args.stdlib else dict(inputs=len(signature_rows), vm=engine.vm(signature_checks, 12))
    keys = None if args.stdlib else dict(inputs=len(key_rows), vm=engine.vm(key_checks, 12))
    recalled = None if args.stdlib else dict(inputs=len(recalled_rows), vm=engine.vm(recalled_checks, 12))
    deletion = None if args.stdlib else dict(inputs=len(deletion_rows), vm=engine.vm(deletion_checks, 12))
    items = None if args.stdlib else dict(inputs=len(item_rows), vm=engine.vm(item_checks, 12))
    close = None if args.stdlib else dict(inputs=len(close_rows), vm=engine.vm(close_checks, 12))
    expr = None if args.stdlib else dict(inputs=len(expr_rows), vm=engine.vm(expr_checks, 12))
    adjacent = None if args.stdlib else dict(inputs=len(adjacent_rows), vm=engine.vm(adjacent_checks, 12))
    conditions = None if args.stdlib else dict(inputs=len(condition_rows), vm=engine.vm(condition_checks, 12))
    headers = None if args.stdlib else dict(inputs=len(header_rows), vm=engine.vm(header_checks, 12))
    aliases = None if args.stdlib else dict(inputs=len(alias_rows), vm=engine.vm(alias_checks, 12))
    commas = None if args.stdlib else dict(inputs=len(comma_rows), vm=engine.vm(comma_checks, 12))
    roots = None if args.stdlib else dict(inputs=len(root_rows), vm=engine.vm(root_checks, 12))
    delimiters = None if args.stdlib else dict(inputs=len(delimiter_rows), vm=engine.vm(delimiter_checks, 12))
    indents = None if args.stdlib else dict(inputs=len(indent_rows), vm=engine.vm(indent_checks, 12))
    brackets = None if args.stdlib else dict(inputs=len(bracket_rows), vm=engine.vm(bracket_checks, 12))
    escapes = None if args.stdlib else dict(inputs=len(escape_rows), vm=engine.vm(escape_checks, 12))
    encoded = None if args.stdlib else dict(inputs=len(encoded_rows), vm=engine.vm(encoded_checks, 12),
                                            valid_files=valid_files)
    print(json.dumps(dict(recovery=boundary, braces=braces, prefixes=prefixes, encoded=encoded,
                          escapes=escapes, brackets=brackets, indents=indents,
                          delimiters=delimiters, roots=roots, commas=commas, aliases=aliases, headers=headers,
                          conditions=conditions, signatures=signatures, adjacent=adjacent, expr=expr,
                          keys=keys, recalled=recalled, deletion=deletion, items=items, close=close, names=names, debug=debug,
                          corpus=group,
                          digest=result["digest"], rows=result["cases"],
                          vm=count, spans=len(spans), groups=result["groups"],
                          accounting=result["accounting"])))


if __name__ == "__main__":
    main()
