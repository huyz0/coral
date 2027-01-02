"""Compile-only comparison on the pinned CPython test archive. No test imports."""
import argparse
import ast
from collections import Counter
import io
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tarfile
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe import (HERE, ROOT, NAME, compare_issue, compare_tree, digest, invoke, oracle,
                   reference, require)

ARCHIVE = "710c3e75dac8b2f258d9cd0f76e5c4c2e9175fac9e249c98901552f7cf33b7dd"
PREFIX = "Python-3.12.16/Lib/test/"


def modules(archive):
    # Read regular members from these exact bytes. No unpacking, imports
    # or modification of the interpreter's own standard library.
    raw = archive.read_bytes()
    require(digest(raw) == ARCHIVE, "need the pinned Python-3.12.16.tgz")
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tar:
        members = [m for m in tar if m.name.startswith(PREFIX) and m.isfile()]
        require(len(members) == len({m.name for m in members}) == 1593, "Lib/test drift")
        for member in sorted(members, key=lambda m: m.name):
            if member.name.endswith(".py"):
                yield member.name[len(PREFIX):], tar.extractfile(member).read()


def adapter(stage):
    for name in ("package.blood", "workspace.blood"):
        shutil.copy(ROOT / name, stage)
    shutil.copytree(ROOT / "src", stage / "src", ignore=shutil.ignore_patterns("*_tests.blood"))
    shutil.copy(HERE.parent / "parser_adapter.blood", stage / "src")
    shutil.copy(HERE / "upstream_adapter.blood", stage / "src")
    exe = stage / "adapter"
    env = runpy.run_path(str(ROOT / "scripts/coral"))["environment"]()
    subprocess.run([ROOT / ".toolchain/blood", "build", "coral.upstream_test.main",
                    "--release", "-o", exe], cwd=stage, env=env, check=True,
                   stdout=sys.stderr, timeout=120)
    return exe


def compare(exe, path, source, mode, module=False):
    # Source modules get one AST-only request. Extracted fixtures also
    # check ordinary compilation. Never call a returned code object.
    binary = isinstance(source, bytes)
    raw = source if binary else source.encode()
    kind = "bytes" if binary else "text"
    path.write_bytes(raw)
    result = dict(mode=mode, input=kind, sha256=digest(raw), size=len(raw))
    parsed, syntax, _ = reference(source, mode, ast.PyCF_ONLY_AST)
    tree = oracle.tree(parsed) if parsed is not None else None
    result["parsed"] = tree is not None
    for lane, diag in (("ast", "syntax"), ("code", "diagnostic")):
        if lane == "code" and (module or mode == "func_type"):
            continue
        if lane == "ast":
            error = syntax
            accepted = parsed is not None
            flags = 0
        else:
            compiled, error, _ = reference(source, mode, 0)
            accepted = compiled is not None
            result["compiled"] = accepted
            flags = compiled.co_flags if accepted else 0
        status, sample = invoke(exe, path, lane, kind, mode, NAME)
        if status == "ok":
            outcome = "false-accept" if tree is None else compare_tree(tree, sample)
            if outcome == "match" and sample["valid"] is not accepted:
                outcome = "context"
            if outcome == "match" and accepted and sample["code_flags"] != flags:
                outcome = "flags"
        else:
            outcome = "rejected" if status == "refused" and tree is None else status
        result[lane] = outcome
        if error is not None:
            status, wire = invoke(exe, path, diag, kind, mode, NAME)
            actual = json.loads(wire, object_pairs_hook=oracle.unique) if status == "ok" else None
            result[diag] = compare_issue(error, status, actual)
    return result


def exact(row):
    for lane in ("ast", "code"):
        if lane in row and row[lane] != ("match" if row["parsed"] else "rejected"):
            return False
    return all(row.get(lane, "match") == "match" for lane in ("syntax", "diagnostic"))


def totals(rows):
    counts = {lane: Counter(row[lane] for row in rows if lane in row)
              for lane in ("ast", "code", "syntax", "diagnostic")}
    return dict(requests=len(rows), exact=sum(map(exact, rows)),
                valid_trees=sum(r["parsed"] for r in rows),
                context_failures=sum(r["parsed"] and r.get("compiled") is False for r in rows),
                outcomes=counts, fingerprint=digest(json.dumps(rows, sort_keys=True).encode()))


def main():
    import upstream_fixtures as fixtures

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--part", choices=("all", "modules", "fixtures", "eval", "discovery"),
                        default="all")
    parser.add_argument("--rows", action="store_true", help="write per-input outcomes to stderr")
    parser.add_argument("--require-exact", action="store_true")
    parser.add_argument("--compile-modules", action="store_true",
                        help="also check ordinary compilation for all Lib/test modules")
    args = parser.parse_args()
    oracle.reference()
    files = dict(modules(args.archive))
    require(len(files) == 1052, "Python file census")
    census, inputs = fixtures.discover(files)
    neighbors = fixtures.eval_neighbors(inputs)
    for key, (value, sites) in neighbors.items():
        require(key not in inputs or inputs[key][0] == value, "digest conflict")
    fingerprint = digest(json.dumps([(key, sites) for key, (_, sites) in inputs.items()]).encode())
    require(fingerprint == "e7dc7fcad2918d0c09ac613d4870f0e80a02d8eea7aeb905c22cffcb9f551120",
            "fixture index drift")
    require(census["counts"]["candidates"] == 1572 and census["occurrences"] == 1235 and
            len(inputs) == 1204 and len(neighbors) == 77, "fixture count drift")
    report = dict(archive=ARCHIVE, files=1593, python_files=len(files), fixture_index=fingerprint,
                  discovery=census, trimmed=len(neighbors), overlap=len(inputs.keys() & neighbors.keys()))
    if args.part == "discovery":
        print(json.dumps(report, sort_keys=True))
        return
    groups = {"modules": [], "fixtures": [], "eval": []}
    if args.part != "all":
        groups = {args.part: []}
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as tmp:
        stage = Path(tmp)
        exe = adapter(stage)
        for group, rows in groups.items():
            if group == "modules":
                stream = ((key, "exec", raw) for key, raw in files.items())
            else:
                index = inputs if group == "fixtures" else neighbors
                stream = ((sites, mode, raw) for (mode, _, _), (raw, sites) in index.items())
            for sites, mode, raw in stream:
                row = compare(exe, stage / "input.py", raw, mode, group == "modules" and not args.compile_modules)
                row["sites"] = sites
                rows.append(row)
                if args.rows:
                    print(json.dumps(dict(group=group, **row), sort_keys=True), file=sys.stderr, flush=True)
    if "modules" in groups:
        selected = [row for row in groups["modules"] if fixtures.suite(row["sites"]) in fixtures.SUITES]
        require(len(selected) == 68, "suite census")
        report["selected_module_subset"] = totals(selected)
    report["results"] = {group: totals(rows) for group, rows in groups.items()}
    if args.compile_modules and "modules" in groups and args.require_exact:
        modules_report = report["results"]["modules"]
        require(modules_report["valid_trees"] == 1043 and modules_report["context_failures"] == 8 and
                modules_report["outcomes"]["diagnostic"] == {"match": 17}, modules_report)
    print(json.dumps(report, sort_keys=True))
    if args.require_exact and not all(exact(row) for rows in groups.values() for row in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
