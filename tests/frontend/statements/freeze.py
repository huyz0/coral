"""Freeze or replay public statement references without running their bodies."""
import argparse
import ast
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2] / "scripts"), str(HERE)]
import frontend_oracle as oracle
from sources import AUGMENTED, FILES, PAIRED, TYPE_COMMENTS

FIXTURE = HERE / "v1.json"


def inputs():
    pairs = PAIRED + [(f"aug-{name}", f"x {op}= y") for name, op in AUGMENTED]
    for name, source in pairs:
        for mode in ("exec", "single"):
            yield name, source, mode, 0
    for name, source in TYPE_COMMENTS:
        for mode in ("exec", "single"):
            yield name, source, mode, ast.PyCF_TYPE_COMMENTS
    yield "ignore", "x = value # type: ignore[attr]\n", "exec", ast.PyCF_TYPE_COMMENTS
    for name, source in FILES:
        yield name, source, "exec", 0


def validate(node, lines, kinds):
    if isinstance(node, list):
        for child in node:
            validate(child, lines, kinds)
    elif isinstance(node, dict) and "node" in node:
        kinds.add(node["node"])
        attrs = node["attributes"]
        if "lineno" in attrs:
            start = attrs["lineno"], attrs["col_offset"]
            end = attrs["end_lineno"], attrs["end_col_offset"]
            if start >= end:
                raise ValueError(f"empty or reversed range {start}..{end}")
            for row, col in (start, end):
                if not (1 <= row <= len(lines) and 0 <= col <= len(lines[row - 1])):
                    raise ValueError(f"out of range {row}, {col}")
                lines[row - 1][:col].decode("utf-8")
        for child in node["fields"].values():
            validate(child, lines, kinds)


def reference():
    if (not sys.flags.isolated or sys.implementation.name != "cpython"
            or sys.version_info[:4] != (3, 12, 16, "final")):
        raise ValueError("need isolated CPython 3.12.16 (python3 -I)")
    cases = {}
    kinds = {mode: set() for mode in ("exec", "single")}
    for name, source, mode, flags in inputs():
        key = f"stmt-{name}-{mode}"
        if key in cases:
            raise ValueError(f"duplicate ID {key}")
        raw = source.encode("utf-8")
        case = oracle.case(key, raw, mode, flags)
        for lane in oracle.LANES:
            if case[lane]["status"] != "accepted":
                raise ValueError(f"{key} {lane} {case[lane]}")
        validate(case["ast"]["tree"], raw.splitlines(), kinds[mode])
        cases[key] = case
    required = {cls.__name__ for base in (ast.stmt, ast.pattern, ast.type_param)
                for cls in base.__subclasses__()}
    for mode, seen in kinds.items():
        if missing := required - seen:
            raise ValueError(f"{mode} missing {sorted(missing)}")
    return {"schema": 1, "producer": "CPython 3.12.16", "seed": 0,
            "cases": list(cases.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--generate", action="store_true")
    action.add_argument("--mutate", action="store_true",
                        help="shorten a frozen UTF-8 endpoint in memory, expect exit 1")
    args = parser.parse_args()
    expected = reference()
    if args.generate:
        # Keep each case on its own line for localized diffs.
        cases = expected.pop("cases")
        print(json.dumps(expected)[:-1] + ', "cases": [')
        print(",\n".join(json.dumps(c, separators=(",", ":")) for c in cases))
        print("]}")
        return 0
    actual = json.loads(FIXTURE.read_bytes(), object_pairs_hook=oracle.unique)
    if args.mutate:
        case = next(c for c in actual["cases"] if c["id"] == "stmt-semicolon-single")
        target = case["ast"]["tree"]["fields"]["body"][1]["fields"]["targets"][0]
        target["attributes"]["end_col_offset"] -= 1
    return oracle.check(expected, actual, "statement-fixture", None)


if __name__ == "__main__":
    sys.exit(main())
