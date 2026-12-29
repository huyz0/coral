"""Generate or check the M1 frontend fixture. Run with python3 -I."""
import argparse
import ast
import base64
import collections
import io
import json
from pathlib import Path
import sys
import tokenize

FIXTURE = Path(__file__).resolve().parents[1] / "tests/frontend/v1.json"
LANES = ("tokens", "ast", "compile")
# Fixed, trusted bytes. Seed zero denotes the hand-written corpus.
SOURCES = {
    "control": b"print(0)",
    "comment": b"print(1) # ok",
    "assignment": b"x = 1",
    "power": b"print(10**2)",
    "intermediate": b"print(1000000000 + 1 - 1)",
    "leading-zero": b"print(01)",
    "unicode": "é = 1\n".encode(),
    "return-scope": b"return 1",
    "empty": b"",
    "crlf": b"x = 1\r\nprint(x)\r\n",
    "no-final-newline": b"x = 1\nprint(x)",
}


def tree(value):
    if isinstance(value, ast.AST):
        def members(names):
            return {k: tree(getattr(value, k)) if hasattr(value, k) else {"missing": True}
                    for k in names}
        node = {"node": type(value).__name__, "fields": members(value._fields),
                "attributes": members(value._attributes)}
        if isinstance(value, ast.Constant):
            literal = value.value
            node["fields"]["value"] = {"type": type(literal).__name__, "repr": repr(literal)}
        return node
    if isinstance(value, list):
        return [tree(item) for item in value]
    return value


def observe(source, filename, mode, flags):
    try:
        result = compile(source, filename, mode, flags=flags, dont_inherit=True, optimize=0)
    except SyntaxError as exc:
        error = {k: getattr(exc, k) for k in
                 ("msg", "filename", "text", "lineno", "offset", "end_lineno", "end_offset")}
        return {"status": "rejected", "error": {"category": type(exc).__name__, **error}}
    outcome = {"status": "accepted"}
    if flags & ast.PyCF_ONLY_AST:
        outcome["tree"] = tree(result)
    return outcome


def case(case_id, source, mode="exec", flags=0):
    filename = f"<{case_id}>"
    compiled = observe(source, filename, mode, flags)
    parsed = observe(source, filename, mode, flags | ast.PyCF_ONLY_AST)
    tokens = {"status": "skipped", "reason": "compile rejected"}
    if compiled["status"] == "accepted":
        records = [{"type": tokenize.tok_name[t.type], "exact_type": tokenize.tok_name[t.exact_type],
                    "text": t.string, "start": list(t.start), "end": list(t.end), "line": t.line}
                   for t in tokenize.tokenize(io.BytesIO(source).readline)]
        tokens = {"status": "accepted", "records": records}
    return {"id": case_id, "source_b64": base64.b64encode(source).decode("ascii"),
            "mode": mode, "filename": filename, "flags": flags, "optimize": 0,
            "tokens": tokens, "ast": parsed, "compile": compiled}


def reference():
    if (not sys.flags.isolated or sys.implementation.name != "cpython"
            or sys.version_info[:3] != (3, 12, 16) or sys.version_info[3] != "final"):
        raise ValueError("need isolated CPython 3.12.16 (python3 -I)")
    return {"schema": 1, "producer": "CPython 3.12.16", "seed": 0,
            "cases": [case(key, src) for key, src in SOURCES.items()]}


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {key}")
        obj[key] = value
    return obj


def difference(expected, actual, path):
    """Return the first differing field, keeping bool, integer and float distinct."""
    if type(expected) is not type(actual):
        return path
    if isinstance(expected, dict):
        for key, value in expected.items():
            field = f"{path}.{key}" if path else key
            if key not in actual:
                return field
            diff = difference(value, actual[key], field)
            if diff:
                return diff
        for key in actual:
            if key not in expected:
                return f"{path}.{key}"
    elif isinstance(expected, list):
        if len(expected) != len(actual):
            return f"{path}.length"
        for i, (left, right) in enumerate(zip(expected, actual)):
            diff = difference(left, right, f"{path}[{i}]")
            if diff:
                return diff
    elif expected != actual:
        return f"{path}: expected {expected!r}, got {actual!r}"


def check(expected, actual, engine, selection):
    if not isinstance(actual, dict) or not isinstance(actual.get("cases"), list):
        raise ValueError("malformed envelope")
    inputs = actual.pop("cases")
    if not inputs:
        raise ValueError("empty cases")
    corpus = {c["id"]: c for c in expected.pop("cases")}
    mismatch = difference(expected, actual, "envelope")
    if mismatch:
        raise ValueError(mismatch)
    indexed = {}
    for item in inputs:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            raise ValueError("invalid case ID")
        key = item["id"]
        if key in indexed:
            raise ValueError(f"duplicate ID {key}")
        if key not in corpus:
            raise ValueError(f"unknown case {key}")
        # Exact comparison to canonical base64 also rejects invalid padding and bytes.
        metadata = {k: v for k, v in corpus[key].items() if k not in LANES}
        mismatch = difference(metadata, {k: v for k, v in item.items() if k not in LANES}, key)
        if mismatch:
            raise ValueError(mismatch)
        for lane in LANES:
            if not isinstance(item.get(lane), dict) or not isinstance(item[lane].get("status"), str):
                raise ValueError(f"{key} {lane} missing outcome")
        indexed[key] = item
    if indexed.keys() != corpus.keys():
        raise ValueError(f"missing cases {sorted(corpus.keys() - indexed.keys())}")
    if selection is not None and selection not in corpus:
        raise ValueError(f"unknown case {selection}")

    counts = {lane: collections.Counter(matched=0, different=0, unsupported=0, skipped=0,
                                        untested=0, total=0) for lane in LANES}
    failed = False
    for key, ref in corpus.items():
        if selection is not None and key != selection:
            continue
        for lane, count in counts.items():
            count["total"] += 1
            wanted, got = ref[lane], indexed[key][lane]
            mismatch = difference(wanted, got, lane)
            if not mismatch:
                count["skipped" if wanted["status"] == "skipped" else "matched"] += 1
                continue
            failed = True
            if (wanted["status"] == "accepted" and got["status"] == "unsupported"
                    and set(got) == {"status", "reason"} and isinstance(got["reason"], str)
                    and got["reason"].strip()):
                count["unsupported"] += 1
                mismatch = f"{lane} unsupported: {got['reason']}"
            else:
                count["different"] += 1
            print(engine, key, mismatch, file=sys.stderr)
    print(json.dumps({"engine": engine, **counts}))
    return int(failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--generate", action="store_true", help="write full fixture to stdout")
    action.add_argument("--compare", type=Path, help="check a full adapter result instead of v1.json")
    parser.add_argument("--engine", help="adapter label, required with --compare")
    parser.add_argument("--case", help="compare only this ID in a full envelope")
    args = parser.parse_args()
    if bool(args.compare) != bool(args.engine) or (args.generate and args.case is not None):
        parser.error("use --compare with --engine and --case only for comparison")
    try:
        expected = reference()
        if args.generate:
            print(json.dumps(expected, indent=2))
            return 0
        actual = json.loads((args.compare or FIXTURE).read_bytes(), object_pairs_hook=unique)
        return check(expected, actual, args.engine or "fixture", args.case)
    except (ValueError, OSError) as exc:
        parser.error(f"{args.engine or 'fixture'} {exc}")


if __name__ == "__main__":
    sys.exit(main())
