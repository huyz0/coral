"""Public M1-10 mode references. Never evaluate a compiled result."""
import argparse
import ast
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scripts"))
sys.path.insert(0, str(HERE))
from frontend_oracle import difference, tree, unique
from sources import cases


def observe(call):
    try:
        value = call()
    except (SyntaxError, ValueError, TypeError) as exc:
        error = {"category": type(exc).__name__}
        if isinstance(exc, SyntaxError):
            for key in ("msg", "filename", "text", "lineno", "offset", "end_lineno", "end_offset"):
                error[key] = getattr(exc, key)
        else:
            error["msg"] = str(exc)
        return {"status": "rejected", "error": error}
    if isinstance(value, ast.AST):
        return {"status": "accepted", "tree": tree(value)}
    return {"status": "accepted", "co_flags": value.co_flags}


def record(key, source, mode, options):
    filename = f"<{key}>"
    comments = options.get("comments", False)
    version = options.get("version")
    flags = options.get("flags", 0) | (ast.PyCF_TYPE_COMMENTS if comments else 0)
    item = {"id": key, "source": source, "filename": filename, "mode": mode,
            "parse": {"type_comments": comments, "feature_version": version,
                      "result": observe(lambda: ast.parse(
                          source, filename, mode, type_comments=comments, feature_version=version))}}
    # The public tuple validation belongs to ast.parse. compile accepts a minor only.
    if isinstance(version, tuple) and version[0] != 3:
        return item
    minor = version[1] if isinstance(version, tuple) else version
    for name, mask in (("ast", flags | ast.PyCF_ONLY_AST), ("code", flags)):
        args = dict(flags=mask, dont_inherit=True, optimize=0,
                    _feature_version=-1 if minor is None else minor)
        item[name] = {**args, "result": observe(lambda: compile(source, filename, mode, **args))}
    return item


def cli():
    prefix = ["-I", "-B", "-S", "-X", "utf8"]
    for mode, source, comments in (("func_type", "(é) -> 结果", True),
                                   ("exec", "é = 1 # type: β", True),
                                   ("exec", "é = 1 # type: β", False)):
        args = prefix + ["-m", "ast", "-a", "-m", mode]
        if not comments:
            args.append("--no-type-comments")
        proc = subprocess.run([sys.executable, *args], input=source.encode(),
                              capture_output=True, timeout=10)
        node = ast.parse(source, mode=mode, type_comments=comments)
        expected = ast.dump(node, include_attributes=True, indent=3) + "\n"
        if proc.returncode or proc.stderr or proc.stdout != expected.encode():
            raise ValueError(f"unexpected ast CLI result {proc!r}")
        yield {"argv": args, "stdin": source, "status": 0, "stdout": expected, "stderr": ""}
    # Fixed invalid command only. Refuse to launch if ordinary compilation accepts.
    source = "(é) -> 结果"
    try:
        compile(source, "<string>", "exec", dont_inherit=True, optimize=0)
    except SyntaxError:
        pass
    else:
        raise ValueError("unsafe command probe")
    args = prefix + ["-c", source]
    proc = subprocess.run([sys.executable, *args], stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=10)
    if proc.returncode != 1 or proc.stdout or b"SyntaxError:" not in proc.stderr:
        raise ValueError(f"unexpected command result {proc!r}")
    yield {"argv": args, "stdin": "", "status": 1, "stdout": "", "stderr": proc.stderr.decode()}


def reference():
    rows = [record(*case) for case in cases()]
    if not rows or len(rows) != len({row["id"] for row in rows}):
        raise ValueError("empty corpus or duplicate id")
    return {"schema": "coral-modes-v1", "producer": "CPython 3.12.16",
            "seed": 0, "cases": rows, "cli": list(cli())}


def encode(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def check(raw, expected):
    actual = json.loads(raw, object_pairs_hook=unique)
    diff = difference(expected, actual, "")
    if diff:
        raise ValueError(diff)
    if raw != encode(expected):
        raise ValueError("noncanonical fixture bytes")


def controls(raw, expected):
    def mutate(name, key, path, replacement):
        data = json.loads(raw)
        index = next(i for i, row in enumerate(data["cases"]) if row["id"] == key)
        target = data["cases"][index]
        location = f"cases[{index}]"
        for part in path[:-1]:
            target = target[part]
            location += f"[{part}]" if isinstance(part, int) else "." + part
        target[path[-1]] = replacement
        return name, encode(data), location + "." + path[-1]

    fields = ["ast", "result", "tree", "fields"]
    tests = [
        mutate("utf8", "func-one", fields + ["argtypes", 0, "attributes", "end_col_offset"], 2),
        mutate("comment", "comment-assign-1", fields + ["body", 0, "fields", "type_comment"], None),
        mutate("mode", "func-empty", ["code", "result", "error", "category"], "SyntaxError"),
        mutate("version", "version-match-9", ["parse", "result", "status"], "accepted"),
        mutate("flags", "flag-await-1", ["code", "flags"], 0),
        mutate("typed", "expr-exec", ["code", "optimize"], False),
        mutate("offset", "func-arrow", ["parse", "result", "error", "offset"], -42),
        ("missing", encode({**expected, "cases": expected["cases"][:-1]}), "cases.length"),
        ("cli", encode({**expected, "cli": []}), "cli.length"),
        ("duplicate", b'{"seed":0,' + raw[1:], "duplicate JSON key seed"),
        ("bytes", raw + b" ", "noncanonical fixture bytes"),
    ]
    for name, damaged, path in tests:
        try:
            check(damaged, expected)
        except ValueError as exc:
            if str(exc).split(":")[0] != path:
                raise
            print(f"detected {name} {exc}")
        else:
            raise ValueError(f"missed mutation {name}")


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
    # Round-trip tuple options to the JSON array representation.
    raw = encode(reference())
    if args.generate:
        sys.stdout.buffer.write(raw)
        return
    expected = json.loads(raw, object_pairs_hook=unique)
    candidate = args.check.read_bytes()
    check(candidate, expected)
    for lane in ("parse", "ast", "code"):
        results = [row[lane]["result"] for row in expected["cases"] if lane in row]
        accepted = sum(result["status"] == "accepted" for result in results)
        print(lane, len(results), "accepted", accepted, "rejected", len(results) - accepted)
    print("CLI", len(expected["cli"]), "verified")
    if args.controls:
        controls(candidate, expected)


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        sys.exit(str(exc))
