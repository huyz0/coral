"""Classify absent states for CPython 3.12.16 source-produced ASTs only."""
from collections import Counter

from probe import HERE, digest, require


# Evidence for the nonempty fields. Line ranges refer to v3.12.16
# Grammar/python.gram. See the findings for construction helpers.
NONEMPTY = {
    "Interactive.body": "99-106: statement(s), Pass, or exit without a module",
    "Delete.targets": "188,1085: one or more deletion targets",
    "Assign.targets": "151: one or more target/equals pairs",
    "With.items": "394-396: one or more items",
    "AsyncWith.items": "398-400: one or more items",
    "Match.cases": "443: one or more case blocks",
    "TryStar.handlers": "416: one or more starred handlers",
    "Import.names": "203,221-222: one or more dotted names",
    "ImportFrom.names": "206-216: named list or one star",
    "Global.names": "181: one or more identifiers",
    "Nonlocal.names": "184: one or more identifiers",
    "BoolOp.values": "709-720: first operand and at least one more",
    "Set.elts": "692,938: nonempty display, empty braces construct Dict",
    "Compare.ops": "730-736: comparison pairs, otherwise no Compare",
    "Compare.comparators": "730-736: right operand for each pair",
    "MatchOr.patterns": "474-475: singleton collapses, two or more remain",
}
for node in ("ListComp", "SetComp", "GeneratorExp", "DictComp"):
    NONEMPTY[node + ".generators"] = "963,973-985: one or more for clauses"
for node in ("FunctionDef", "AsyncFunctionDef", "ClassDef", "For", "AsyncFor",
             "While", "If", "With", "AsyncWith", "Try", "TryStar",
             "ExceptHandler", "match_case"):
    NONEMPTY[node + ".body"] = "94,105-106,238-239: indented or inline nonempty suite"


def classify():
    data = (HERE / "fields.tsv").read_bytes()
    require(digest(data) == "701e2b5c05a810fd6800f62bf23975356639562c17750eea27ac8e8405314dd3",
            "review the new field inventory")
    require(digest((HERE.parent / "3.12.16.asdl").read_bytes()) ==
            "875d0f52673228190f6bdfc35988f74c9655e740be644c09f529c3d287d6defe", "ASDL drift")
    seen = Counter()
    gaps = {}
    for row in data.decode().splitlines():
        tag, section, member, typ, state, key = row.split("\t")
        if key != "-":
            seen["observed"] += 1
            continue
        field = tag + "." + member
        if section == "attributes" and member in ("end_lineno", "end_col_offset"):
            require((typ, state) == ("int?", "absent"), row)
            reason = "integer-end"
        elif field == "ImportFrom.level" and (section, typ, state) == ("fields", "int?", "absent"):
            reason = "integer-level"
        else:
            require(section == "fields" and typ.endswith("*") and state == "empty"
                    and field in NONEMPTY, row)
            reason = "nonempty"
        require(field not in gaps, field)
        gaps[field] = reason
        seen[reason] += 1
    require({f for f in gaps if gaps[f] == "nonempty"} == set(NONEMPTY), "unreviewed empty list")
    require(seen == dict(observed=655, **{"integer-end": 118, "integer-level": 1, "nonempty": 33}),
            "unclassified schema states")
    return dict(total=sum(seen.values()), observed=seen["observed"], source_unreachable=len(gaps),
                needs_example=0, unsupported=0, reasons=dict(Counter(gaps.values())))
