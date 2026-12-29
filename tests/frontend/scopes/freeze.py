"""Replay public CPython scope observations. Never execute the resulting code."""
import argparse
import ast
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import symtable
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2] / "scripts"), str(HERE)]
from frontend_oracle import difference, tree, unique
from sources import inputs

FIXTURE = HERE / "v1.json"
FLAGS = ("annotated", "assigned", "declared_global", "free", "global", "imported",
         "local", "namespace", "nonlocal", "parameter", "referenced")
ERROR_FIELDS = ("msg", "filename", "text", "lineno", "offset", "end_lineno",
                "end_offset", "print_file_and_line")


def snapshot(table):
    symbols = {}
    for symbol in table.get_symbols():
        symbols[symbol.get_name()] = {
            flag: getattr(symbol, "is_" + flag)() for flag in FLAGS
        }
    return dict(name=table.get_name(), type=table.get_type(), lineno=table.get_lineno(),
                nested=table.is_nested(), optimized=table.is_optimized(), symbols=symbols,
                children=[snapshot(child) for child in table.get_children()])


def observe(lane, source, filename):
    try:
        if lane == "symtable":
            result = symtable.symtable(source, filename, "exec")
        else:
            flags = ast.PyCF_ONLY_AST if lane == "ast" else 0
            result = compile(source, filename, "exec", flags, dont_inherit=True, optimize=0)
    except SyntaxError as exc:
        fields = {key: getattr(exc, key) for key in ERROR_FIELDS}
        return dict(status="rejected", category=type(exc).__name__,
                    args=json.loads(json.dumps(exc.args)), **fields)
    if lane == "compile":
        return dict(status="accepted")
    return dict(status="accepted", tree=tree(result) if lane == "ast" else snapshot(result))


def reference():
    if (not sys.flags.isolated or sys.implementation.name != "cpython"
            or sys.version_info[:4] != (3, 12, 16, "final")):
        raise ValueError("need isolated CPython 3.12.16 (-I)")
    cases = {}
    lanes = ("ast", "symtable", "compile")
    stages = {"+++": "accept", "---": "ast", "+--": "symtable", "++-": "compile"}
    for name, expected, source in inputs():
        if name in cases or not name or not source:
            raise ValueError(f"empty input or duplicate ID {name!r}")
        filename = f"<scope-{name}>"
        results = {lane: observe(lane, source, filename) for lane in lanes}
        pattern = "".join("+" if results[k]["status"] == "accepted" else "-" for k in lanes)
        if stages.get(pattern) != expected:
            raise ValueError(f"{name}: expected {expected}, got {pattern}")
        cases[name] = dict(source=source, filename=filename, stage=stages[pattern], **results)
    if set(stages.values()) != {case["stage"] for case in cases.values()}:
        raise ValueError("incomplete stage coverage")
    return dict(schema="scope-v1", producer="CPython 3.12.16", mode="exec", seed=0,
                ast_flags=ast.PyCF_ONLY_AST, compile_flags=0, dont_inherit=True,
                optimize=0, cases=cases)


def check(expected, actual):
    error = difference(expected, actual, "scope-v1")
    if error:
        raise ValueError(error)


def controls(expected, actual):
    inner = "closure.symtable.tree.children.0.children.0"
    body = "closure.ast.tree.fields.body.0"
    mutations = [
        (body + ".fields.name", "cafe"),
        (body + ".fields.args.fields.args.0.attributes.end_col_offset", 11),
        (body + ".attributes.lineno", True),
        (inner + ".symbols.π.free", False),
        (inner + ".symbols.x.parameter", False),
        ("break-class.stage", "symtable"),
        ("break-class.symtable.status", "rejected"),
        ("break-class.compile.status", "accepted"),
        ("bad-decl.ast.status", "accepted"),
        ("bad-decl.ast.category", "IndentationError"),
        ("global-read.symtable.offset", 99),
        ("global-read.compile.end_offset", None),
        ("global-read.compile.text", ""),
        ("global-read.compile.args.0", "wrong"),
    ]
    for path, value in mutations:
        changed = deepcopy(expected)
        parent = changed["cases"]
        field = "scope-v1.cases"
        parts = path.split(".")
        for index, part in enumerate(parts):
            key = int(part) if part.isdigit() else part
            field += f"[{key}]" if isinstance(key, int) else f".{key}"
            if index == len(parts) - 1:
                parent[key] = value
            else:
                parent = parent[key]
        try:
            check(changed, actual)
        except ValueError as exc:
            if str(exc).partition(":")[0] != field:
                raise
            print("detected", exc)
        else:
            raise ValueError(f"missed mutation {field}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--emit", action="store_true", help="write fresh JSON to stdout")
    group.add_argument("--controls", action="store_true", help="also verify mutations")
    args = parser.parse_args()
    actual = reference()
    if args.emit:
        print(json.dumps(actual, sort_keys=True, indent=2))
        return
    expected = json.loads(FIXTURE.read_bytes(), object_pairs_hook=unique)
    check(expected, actual)
    cases = actual["cases"]
    print(f"CPython 3.12.16: {len(cases)} cases, 0 differences, 0 skips")
    print("first rejection or accept", dict(Counter(c["stage"] for c in cases.values())))
    for lane in ("ast", "symtable", "compile"):
        print(lane, dict(Counter(c[lane]["status"] for c in cases.values())))
    if args.controls:
        controls(expected, actual)


if __name__ == "__main__":
    main()
