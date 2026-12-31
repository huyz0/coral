"""Root-aware structural witnesses for ordinary grammar alternatives.

No parser instrumentation. The ordered index, source, token stream,
AST discriminator and independent competing form are all required.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arms
import engine
import further
import more_cases
import ordinary_cases
from probe import ENV, ROOT, compare_tree, digest, observe, oracle, reference, require, tokens

MODES = {"exec": "Exec", "single": "Single", "eval": "Eval", "func_type": "FuncType"}


def inventory():
    table = arms.index()
    reserved, prior, seen = further.previous(table)
    raw = (HERE/"further.json").read_bytes()
    require(digest(raw) == "0361f8555a3a7d5f801cdc2c65c4c2df4c14a6cbdd35ef9c0918c4b7fbeec9ee",
            "reconcile prior grammar evidence")
    for key, _, _, _, *texts in more_cases.cases():
        reserved.add(key)
        prior.add(key)
        seen.update(t.encode() for t in texts)
    require(len(prior) == 284, "overlapping prior evidence")
    return table, reserved, prior, seen


def surface(key, raw):
    # ASDL loses grouping, trailing separators and function type stars.
    # Explicitly bind the most ambiguous choices to lexical evidence.
    ts = tokens(raw)
    words = [t["text"] for t in ts if t["kind"] not in
             ("ENCODING", "NL", "NEWLINE", "INDENT", "DEDENT", "ENDMARKER")]
    rule, n = key.split("/")
    i = int(n)-1
    if rule == "type_expressions":
        layout = ("A,*B,**C", "A,*B", "A,**B", "*A,**B", "*A", "**A", "A,B,C")
        require("".join(words[1:words.index(")")]) == layout[i], key)
    elif rule == "t_lookahead":
        require(words[1] == ("(", "[", ".")[i], key)
    elif rule == "closed_pattern" and n == "5":
        require(words[words.index("case")+1:-2] == ["(", "0", "|", "1", ")"], key)
    elif rule == "simple_stmts":
        require((";" in words) == (i == 1), key)
    elif rule == "block":
        require(any(t["kind"] == "INDENT" for t in ts) == (i == 0), key)
    elif rule.startswith("lambda_slash"):
        require(words[words.index("/")+1] == (",", ":")[i], key)
    elif rule in ("lambda_param_no_default", "lambda_param_with_default", "lambda_param_maybe_default"):
        start = words.index(",")+1 if rule.endswith("maybe_default") else 1
        end = start + (3 if words[start+1] == "=" else 1)
        require(words[end] == (",", ":")[i], key)
    elif rule == "param_no_default":
        require(words[4] == (",", ")")[i], key)
    return words


def tree_wire(path, exe, mode, tree, other):
    wire = subprocess.check_output([exe, path, "frontend", mode, "12", "1024"],
                                   stdin=subprocess.DEVNULL, env=ENV, timeout=10)
    sample = json.loads(wire, object_pairs_hook=oracle.unique)
    expected = oracle.tree(tree)
    require(compare_tree(expected, sample) == "match", "wrong tree")
    if other is not None:
        require(compare_tree(oracle.tree(other), sample) != "match", "missed tree mutation")
    # oracle.tree returned a fresh local projection. Mutate it only after
    # both comparisons, avoiding a second recursive walk through deepcopy.
    shifted = expected
    root = shifted["fields"]
    node = root["returns"] if mode == "func_type" else root["body"] if mode == "eval" else root["body"][0]
    node["attributes"]["end_col_offset"] += 1
    require("end_col_offset" in compare_tree(shifted, sample), "missed range mutation")
    return wire


def native(stage, exe):
    table, reserved, prior, seen = inventory()
    observations, checks, trees, records = {}, [], defaultdict(list), []
    for key, line, path, target, text, alt, bad, *setting in ordinary_cases.cases():
        mode = setting[0] if setting else "exec"
        require(key not in reserved and key not in observations and table[key] == (line, "ordinary", "-"), key)
        rows = []
        positive = None
        words = surface(key, text.encode())
        for role, source in (("source", text), ("mutant", alt), ("negative", bad)):
            raw = source.encode()
            require(raw not in seen, ("reused source", key, source))
            seen.add(raw)
            file = stage/"input.py"
            row, requests, wires = observe(exe, file, "boundary", key+"-"+role, mode, raw)
            if role == "negative":
                require(not row["parsed"], (key, "expected syntax rejection"))
                engine.cli(row, stage, raw)
            else:
                require(row["parsed"] and row["compiled"] is not False and row["tokens"] == "match", row)
                tree = reference(raw, mode, 1024)[0]
                value = arms.select(tree, path)
                require((type(value) is type(target) and value == target) == (role == "source"),
                        (key, path, value))
                trees[mode].append((raw, tree_wire(file, exe, mode, tree, positive)))
                positive = tree
                wire, count = further.token_wire(exe, file, raw)
                records.append((raw, wire))
                row.update(token_digest=digest(wire), public_tokens=count)
            for lane in ("ast", "code"):
                if lane in row:
                    require(row[lane] == ("match" if row["parsed"] else "rejected"), row)
            checks.append((requests, wires))
            rows.append(row)
        observations[key] = dict(line=line, mode=mode, selector=path, expected=target,
                                 words=words, rows=rows)
    return observations, checks, trees, records


def vm(checks, trees, records):
    result = further.vm(checks, trees["exec"], records)
    # Group the smaller roots in one VM run. Each tree still uses
    # its own mode, including when a root has only one group.
    groups = []
    for mode, pairs in trees.items():
        if mode == "exec":
            continue
        for i in range(0, len(pairs), 4):
            groups.append(arms.tree_test(pairs[i:i+4], len(groups), MODES[mode]))
        result["trees"] += len(pairs)
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        engine.run_vm(Path(folder), "namespace coral\n" + "\n".join(groups), len(groups))
    return result


def report(observations, vm_result):
    table, _, prior, _ = inventory()
    gaps = arms.report(observations, vm_result)["deferred"]
    credited = observations.keys() - gaps.keys()
    remaining = table.keys() - prior - credited
    rows = [row for case in observations.values() for row in case["rows"]]
    return dict(total=len(table), previous=len(prior), attempted=len(observations),
                added=len(credited), witnessed=len(prior | credited), untraced=len(remaining),
                by_kind=Counter(table[k][1] for k in remaining), deferred=gaps,
                ordinary_left=sorted(k for k in remaining if table[k][1] == "ordinary"),
                modes=Counter(r["mode"] for r in rows), cli=sum("file" in r for r in rows),
                tokens=sum(r.get("public_tokens", 0) for r in rows), vm=vm_result,
                fingerprint=digest(json.dumps(observations, sort_keys=True).encode()))


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        stage = Path(folder)
        observations, checks, trees, records = native(stage, arms.build_adapter(stage))
    if "--observations" in sys.argv:
        print(json.dumps(observations, sort_keys=True), file=sys.stderr)
    print(json.dumps(report(observations, vm(checks, trees, records)), sort_keys=True))


if __name__ == "__main__":
    main()
