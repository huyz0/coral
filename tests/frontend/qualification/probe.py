"""Isolated differential probes. Never pass installed sources to either execution CLI."""
import ast
from collections import Counter
import io
import json
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import tokenize
import warnings

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from corpus import MANIFEST, authored, authored_digest, digest, manifest, modules, mutation
import test_diagnostics as diag
from test_ast import expand, oracle
from test_parser import FAILURE, ROOT

PIN = "8c24c16e48234901eb333ccba82ffdd7813db3ea27d81857fad4e110ea0d8e81"
AUTHORED = "f9c62d040bd8d6cbbe9c865b9dc0f7970422127039ca9a024e86c4a622656419"
NAME = "β-probe.py"
ENV = diag.REF["ENV"]
CODEC_FAILURE = b"blood failure: coral.SourceError\n"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def inventory(stdlib):
    oracle.reference()
    require(authored_digest() == AUTHORED, "authored corpus drift")
    if not stdlib:
        for key, mode, raw in authored():
            yield key.split("-")[0], key, mode, raw, True
        return
    frozen = MANIFEST.read_bytes()
    require(digest(frozen) == PIN and "".join(manifest()).encode() == frozen,
            "different stdlib installation, do not substitute an unchecked manifest")
    for (path, raw), row in zip(modules(), frozen.decode().splitlines(), strict=True):
        name, size, sha, at, alternate, vm = row.split("\t")
        pos, changed = mutation(path, raw)
        require((path, len(raw), digest(raw), pos, digest(changed)) ==
                (name, int(size), sha, int(at), alternate), "changed during inventory")
        yield "stdlib", name, "exec", raw, vm == "1"
        yield "mutation", name, "exec", changed, vm == "1"


def limits():
    for key, maximum in ((resource.RLIMIT_CORE, 0), (resource.RLIMIT_AS, 512 << 20),
                         (resource.RLIMIT_STACK, 8 << 20), (resource.RLIMIT_FSIZE, 80 << 20)):
        old, hard = resource.getrlimit(key)
        resource.setrlimit(key, (maximum if old < 0 else min(old, maximum), hard))


def invoke(exe, path, *args):
    try:
        with tempfile.TemporaryFile(dir=path.parent) as out:
            p = subprocess.run([exe, path, *args], timeout=10, stdin=subprocess.DEVNULL, stdout=out,
                               stderr=subprocess.PIPE, env=ENV, cwd=path.parent, preexec_fn=limits)
            if p.returncode:
                if p.returncode == 1 and not out.tell() and p.stderr in (FAILURE[2], CODEC_FAILURE):
                    return "refused", None
                return "exit-" + str(p.returncode), None
            if p.stderr:
                return "stderr", None
            out.seek(0)
            if args[0] in ("syntax", "diagnostic"):
                return "ok", out.read()
            return "ok", json.load(out, object_pairs_hook=oracle.unique)
    except subprocess.TimeoutExpired:
        return "timeout", None
    except (ValueError, RecursionError, UnicodeError):
        return "invalid-json", None


def reference(raw, mode, mask):
    try:
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            result = compile(raw, NAME, mode, mask, dont_inherit=True, optimize=0)
        return result, None, sorted(w.category.__name__ for w in seen)
    except (SyntaxError, UnicodeDecodeError):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            if mode == "exec":
                err = diag.observe_bytes(raw, NAME, mask)
            else:
                err = diag.REF["observe"](raw, NAME, mode, mask)
        return None, json.loads(json.dumps(err)), sorted(w.category.__name__ for w in seen)


def tokens(raw):
    return [dict(kind=tokenize.tok_name[t.type], exact=tokenize.tok_name[t.exact_type],
                 text=t.string, line=t.line, start_line=t.start[0], start_column=t.start[1],
                 end_line=t.end[0], end_column=t.end[1])
            for t in tokenize.tokenize(io.BytesIO(raw).readline)]


def compare_tree(expected, sample):
    try:
        actual = expand(sample["tree"])
        return (oracle.difference(expected, actual, "tree") or "match").partition(":")[0]
    except (KeyError, TypeError, IndexError, ValueError, OverflowError, RecursionError) as error:
        return "adapter-" + type(error).__name__


def compare_issue(expected, status, actual):
    if status != "ok":
        return status
    if actual is not None:
        actual = dict(actual)
        require(actual.pop("stage") in ("decode", "scan", "parse", "scope", "compile"), "unknown stage")
    if actual is None and expected is not None:
        return "missing"
    return (oracle.difference(expected, actual, "error") or "match").partition(":")[0]


def observe(exe, path, group, key, mode, raw):
    path.write_bytes(raw)
    parsed, syntax, ast_warnings = reference(raw, mode, ast.PyCF_ONLY_AST)
    code, error, code_warnings = (None, None, []) if mode == "func_type" else reference(raw, mode, 0)
    accepted = parsed is not None if mode == "func_type" else code is not None
    expected = oracle.tree(parsed) if parsed is not None else None
    row = dict(group=group, key=key, mode=mode, sha256=digest(raw), size=len(raw),
               parsed=parsed is not None, compiled=None if mode == "func_type" else accepted,
               warnings=[ast_warnings, code_warnings])
    vm = []
    for lane, mask in (("ast", 1024), ("code", 0)):
        if not mask and mode == "func_type":
            continue
        status, sample = invoke(exe, path, "frontend", mode, "12", str(mask))
        if status == "ok":
            outcome = "false-accept" if expected is None else compare_tree(expected, sample)
            valid, flags = sample["valid"], sample["code_flags"]
            if outcome == "match" and valid is not (bool(mask) or accepted):
                outcome = "context"
            if outcome == "match" and valid and flags != (0 if mask else code.co_flags):
                outcome = "flags"
        else:
            valid, flags = False, 0
            outcome = "rejected" if status == "refused" and expected is None else status
        row[lane] = outcome
        vm.append((raw, mode, 12, mask, status == "ok", valid, flags))
    diagnostics = []
    for lane, result in (("syntax", syntax), ("diagnostic", error)):
        if mode == "func_type" and lane == "diagnostic":
            continue
        status, wire = invoke(exe, path, lane, NAME, mode)
        actual = json.loads(wire, object_pairs_hook=oracle.unique) if status == "ok" else None
        row[lane] = compare_issue(result, status, actual)
        if row[lane] != "match":
            row[lane+"Delta"] = digest(json.dumps([result, actual], sort_keys=True).encode())
        if actual:
            row[lane+"Stage"] = actual["stage"]
        if status == "ok":
            diagnostics.append(wire)
    if accepted:
        try:
            records = tokens(raw)
        except (UnicodeError, SyntaxError, tokenize.TokenError) as exc:
            row["tokens"] = "oracle-" + type(exc).__name__
        else:
            status, observed = invoke(exe, path, "records")
            row["tokens"] = (oracle.difference(records, observed, "records") or "match").partition(":")[0] if status == "ok" else status
            if row["tokens"] == "match":
                row["kinds"] = sorted({t["exact"] for t in records} | {t["kind"] for t in records})
                row["records"] = len(records)
    return row, vm, diagnostics


def summary(rows):
    result = {}
    for group in sorted({r["group"] for r in rows}):
        members = [r for r in rows if r["group"] == group]
        counters = dict(total=len(members), parsed=sum(r["parsed"] for r in members),
                        compiled=sum(r["compiled"] is True for r in members),
                        warnings=sum(any(r["warnings"]) for r in members))
        for lane in ("ast", "code", "syntax", "diagnostic", "tokens", "file", "command"):
            totals = Counter()
            for row in members:
                if lane in row:
                    item = row[lane]
                    category = item if item in {"match", "refused", "rejected", "missing", "unsupported"} else "different"
                    totals[category] += 1
            if totals:
                counters[lane] = dict(totals)
        result[group] = counters
    return result
