"""Reconcile static M1 inventories. This command runs no parser or VM gates.

Use --prompt-report with the JSON stdout of a successful prompt.py run on
the same revision. Its counters describe reported evidence only. Without
that report neither interactive alternative receives source credit.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema_gaps
import type_comment_arms
from probe import HERE, digest, oracle, require

PROMPT = {"statement_newline/3": 101, "statement_newline/4": 102}
ISOLATED = {"invalid_arguments/3": 1136, "invalid_replacement_field/11": 1407}


def prompt_evidence(path):
    if path is None:
        return None
    require((HERE / "prompt.py").is_file(), "missing prompt gate")
    import prompt

    require(prompt.SESSIONS[:2] == ["\n", ""] and len(prompt.SESSIONS) == 36
            and len(prompt.SINGLE) == 35, "prompt fixture drift")
    raw = path.read_bytes()
    report = json.loads(raw, object_pairs_hook=oracle.unique)
    expected = dict(sessions=36, single=35, witnesses=list(PROMPT), continuations=51,
                    exits=36, refusals=12, synthetic=45, trees=72,
                    single_refusals=32, single_trees=3)
    require(json.dumps(report, sort_keys=True) == json.dumps(expected, sort_keys=True),
            "expected complete prompt.py stdout")
    return digest(raw)


def shadow_index():
    if not (HERE / "shadow.py").is_file():
        return False
    import shadow

    isolated = Counter()
    for _, normal, _, alternative in shadow.cases():
        for key in ISOLATED:
            event = "1:" + key
            require(event not in normal, ("review normal source evidence", key))
            isolated[key] += (alternative or []).count(event)
    require(isolated == {key: 4 for key in ISOLATED}, isolated)
    return True


def grammar(report):
    table, reserved, source, _ = type_comment_arms.inventory()
    require(len(table) == 587 and len(source) == 583 and reserved <= source, "grammar drift")
    require(table.keys() - source == PROMPT.keys() | ISOLATED.keys(), "unclassified alternatives")
    for entries, kind in ((PROMPT, "ordinary"), (ISOLATED, "diagnostic")):
        for key, line in entries.items():
            require(table[key] == (line, kind, "-"), key)
    evidence = prompt_evidence(report)
    interactive = set(PROMPT) if evidence else set()
    credited = source | interactive
    missing = table.keys() - credited
    require(len(credited) == len(source) + len(interactive)
            and missing == ISOLATED.keys() | (PROMPT.keys() - interactive), "source credit drift")
    return dict(total=len(table), indexed_source=len(source), prompt_report_sha256=evidence,
                reported_interactive=sorted(interactive), combined_source=len(credited),
                uncredited=sorted(missing), isolated_only=sorted(ISOLATED),
                shadow_index_checked=shadow_index())


def schema():
    classification = schema_gaps.classify()
    indexed, source, targets = set(), set(), set()
    for row in (HERE / "fields.tsv").read_text().splitlines():
        tag, section, member, _, state, witness = row.split("\t")
        # Presence and absence of the same optional member are distinct.
        key = tag, section, member, state
        require(key not in indexed, key)
        indexed.add(key)
        (targets if witness == "-" else source).add(key)
    require(len(indexed) == classification["total"] == 807
            and len(source) == classification["observed"] == 655
            and len(targets) == classification["source_unreachable"] == 152
            and source.isdisjoint(targets) and source | targets == indexed, "schema drift")
    checked = (HERE / "schema_constructed.py").is_file()
    if checked:
        import schema_constructed

        actual = {(*key, state) for key, state in schema_constructed.targets().items()}
        require(actual == targets, ("constructed state drift", sorted(actual ^ targets)))
    return dict(total=len(indexed), indexed_source=len(source), constructed_targets=len(targets),
                constructed_index_checked=checked, additional_source_credit=0,
                target_reasons=classification["reasons"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt-report", type=Path)
    args = parser.parse_args()
    oracle.reference()
    print(json.dumps(dict(kind="inventory", gates_run=False,
                          grammar=grammar(args.prompt_report), schema=schema()), sort_keys=True))


if __name__ == "__main__":
    main()
