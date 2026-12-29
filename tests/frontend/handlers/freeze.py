"""Freeze or replay public exception-handler observations without running code."""
import argparse
import ast
import base64
from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from contextlib import chdir

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "scripts")]
from frontend_oracle import difference, observe, unique
from sources import sources


def reference():
    rows = []
    ids = set()
    inputs = set()
    stages = {
        ("accepted", "accepted"): "valid",
        ("accepted", "rejected"): "compile-only-rejection",
        ("rejected", "rejected"): "ast-rejection",
    }
    # SyntaxError.text can depend on a matching file in the current directory.
    with TemporaryDirectory() as empty, chdir(empty):
        for stem, text in sources():
            source = text.encode()
            for mode in ("exec", "single"):
                key = f"handler-{stem}-{mode}"
                if key in ids or (source, mode) in inputs:
                    raise ValueError(f"duplicate case {key}")
                ids.add(key)
                inputs.add((source, mode))
                filename = f"<{key}>"
                tree = observe(source, filename, mode, ast.PyCF_ONLY_AST)
                code = observe(source, filename, mode, 0)
                stage = stages[tree["status"], code["status"]]
                rows.append(dict(id=key, mode=mode, filename=filename, flags=0, optimize=0,
                                 source_b64=base64.b64encode(source).decode(), stage=stage,
                                 ast=tree, compile=code))
    if not rows:
        raise ValueError("empty handler corpus")
    return dict(schema="handlers-v1", producer="CPython 3.12.16", seed=0, cases=rows)


def encode(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def check(raw, expected):
    actual = json.loads(raw, object_pairs_hook=unique)
    diff = difference(expected, actual, "")
    if diff:
        if diff.startswith("cases["):
            index = int(diff.split("]")[0][6:])
            diff = expected["cases"][index]["id"] + " " + diff
        raise ValueError(diff)
    if raw != encode(expected):
        raise ValueError("noncanonical fixture bytes")


def controls(raw, expected):
    def detect(damaged, path):
        try:
            check(damaged, expected)
        except ValueError as exc:
            if str(exc).split(":")[0] != path:
                raise
            print("detected", exc)
        else:
            raise ValueError(f"missed mutation {path}")

    def change(stem, field, replacement):
        data = json.loads(raw)
        key = f"handler-{stem}-exec"
        index = next(i for i, row in enumerate(data["cases"]) if row["id"] == key)
        target = data["cases"][index]
        *parts, last = field.split(".")
        for part in parts:
            target = target[int(part)] if part.isdigit() else target[part]
        target[last] = replacement
        path = field.replace(".0", "[0]")
        detect(encode(data), f"{key} cases[{index}].{path}")

    root = "ast.tree.fields.body.0"
    handler = root + ".fields.handlers.0"
    target = handler + ".fields.body.0.fields.targets.0"
    change("star-both", root + ".node", "Try")
    change("star-both", handler + ".fields.name", "e\u0301")
    change("star-both", handler + ".attributes.end_col_offset", 23)
    change("star-both", target + ".attributes.end_col_offset", 7)
    change("star-both", target + ".fields.ctx.node", "Load")
    change("plain-none", root + ".fields.finalbody", None)
    change("bare-before", "stage", "ast-rejection")
    change("bare-before", "compile.status", "accepted")
    change("mixed-reverse", "ast.status", "accepted")
    change("indent-star", "ast.error.category", "SyntaxError")
    change("colon-star", "compile.error.end_offset", -99)
    change("plain-else", "flags", False)
    change("plain-else", "source_b64", "")
    change("plain-else", "id", expected["cases"][0]["id"])
    detect(encode({**expected, "cases": expected["cases"][:-1]}), "cases.length")
    detect(b'{"seed":0,' + raw[1:], "duplicate JSON key seed")
    detect(raw + b" ", "noncanonical fixture bytes")


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--generate", action="store_true")
    group.add_argument("--controls", action="store_true")
    group.add_argument("--check", type=Path, default=HERE / "v1.json")
    args = parser.parse_args()
    if (sys.implementation.name != "cpython" or sys.version_info != (3, 12, 16, "final", 0)
            or not sys.flags.isolated or sys.flags.optimize):
        parser.error("requires CPython 3.12.16 -I without optimization")
    expected = reference()
    if args.generate:
        sys.stdout.buffer.write(encode(expected))
        return
    raw = args.check.read_bytes()
    check(raw, expected)
    for mode in ("exec", "single"):
        counts = Counter(row["stage"] for row in expected["cases"] if row["mode"] == mode)
        print(mode, counts.total(), dict(counts))
    if args.controls:
        controls(raw, expected)


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        sys.exit(str(exc))
