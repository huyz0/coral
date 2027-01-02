"""Fresh-process CPython and recovery checks for the verified execution core."""
import argparse
import ast
import copy
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import warnings

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "scripts")]
from programs import programs
from oracle import cases, digest, ORACLE_VERSION


def require(test, detail):
    if not test:
        raise ValueError(detail)


def build_adapter(stage):
    for name in ("workspace.blood", "package.blood"):
        shutil.copy(ROOT / name, stage)
    shutil.copytree(ROOT / "src", stage / "src", ignore=shutil.ignore_patterns("*_tests.blood"))
    shutil.copy(HERE / "adapter.blood.in", stage / "src/adapter.blood")
    target = stage / "adapter"
    env = runpy.run_path(str(ROOT / "scripts/coral"))["environment"]()
    subprocess.run([ROOT / ".toolchain/blood", "build", "coral.execution_test.main",
                    "--release", "--opt", "s", "-o", target], cwd=stage, check=True, env=env,
                   stdout=sys.stderr, timeout=240)
    return target


def launch(*cmd):
    r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=10)
    return r.returncode, r.stdout, r.stderr


def sample(adapter, path, mode, paused, count):
    status, out, err = launch(adapter, path, mode, "pause" if paused else "run",
                              "count" if count else "off")
    require(status == 0 and not err, (status, err))
    return json.loads(out)


def locations(source):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return set()
    return {(n.lineno, n.col_offset, n.end_lineno, n.end_col_offset)
            for n in ast.walk(tree) if isinstance(n, (ast.expr, ast.stmt))}


def graph(trace):
    """Resolve the escaping exception, its context and its explicit cause."""
    nodes = trace["faults"]
    def visit(i, seen):
        if i is None:
            return None
        require(0 <= i < len(nodes) and i not in seen, "bad exception link")
        node = nodes[i]
        require(node["site"] < trace["stats"]["instructions"], "fault site")
        kinds = node["arg_kinds"] or ["str"] * len(node["args"])
        args = []
        for kind, value in zip(kinds, node["args"], strict=True):
            if kind == "codepoints":
                args.append(("str", repr("".join(map(chr, node["arg_units"])))))
            else:
                require(kind in {"int", "str", "float", "complex", "bytes", "NoneType", "bool",
                                 "ellipsis"}, "arg kind")
                args.append((kind, repr(value) if kind == "str" else value))
        return (node["category"], node["message"], tuple(args), node["has_trace"],
                node["suppress_context"], visit(node["context"], seen | {i}),
                visit(node["cause"], seen | {i}))
    return visit(trace["escaped"], set())


def oracle_graph(text):
    # The fixed digest below covers the complete set before any execution.
    # Keep this independent of the adapter's exception representation.
    import contextlib
    import io
    def visit(exc):
        if exc is None:
            return None
        args = tuple((type(x).__name__, repr(x)) for x in exc.args)
        message = str(exc).encode("utf-8", "backslashreplace").decode()
        return (type(exc).__name__, message, args, exc.__traceback__ is not None,
                exc.__suppress_context__, visit(exc.__context__), visit(exc.__cause__))
    with contextlib.redirect_stdout(io.TextIOWrapper(io.BytesIO(), encoding="utf-8", errors="surrogateescape")), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            exec(compile(text, "<string>", "exec", dont_inherit=True), {})
        except SyntaxError:
            return None
        except Exception as exc:
            return visit(exc)
    return None


def audit(trace, expected, spans, count):
    raw = trace["output_raw"]
    require(not (raw and trace["output"]), "two stdout representations")
    output = bytes(raw) if raw else trace["output"].encode()
    require((int(trace["raised"]), output, trace["error"].encode()) == expected,
            ("observable", expected, trace["output"], trace["error"]))
    stats = trace["stats"]
    events = trace["events"]
    if stats is None:
        require(expected[0] == 1 and not events and not trace["sites"] and not spans, "syntax")
        return 0
    n = stats["instructions"]
    require(n > 0 and stats["instruction_bytes"] == n * 8 and stats["metadata_bytes"] >= n * 16,
            "payload")
    require(events and events[0]["site"] == 0 and events[-1]["done"], "termination")
    hits = [0] * n
    mapped = 0
    for i, e in enumerate(events):
        require(0 <= e["site"] < n and e["done"] == (i == len(events)-1), "site")
        hits[e["site"]] += 1
        if i:
            prev = events[i-1]
            require(prev["next"] == e["site"] and prev["after"] == e["before"], "continuity")
            require(prev["output_bytes"] <= e["output_bytes"], "output history")
        require(e["roots"] >= e["after"] and e["after"] <= stats["stack_peak"], "roots")
        if e["opcode"] in (1, 3, 4) or 16 <= e["opcode"] <= 42:
            pos = e["range"]
            key = tuple(pos[k] for k in ("line", "column", "end_line", "end_column"))
            require(key in spans, ("source", key, spans))
            mapped += 1
        if e["raised"]:
            require(e["effect"]["raises"], "raise effect")
    require(events[-1]["output_bytes"] == len(expected[1]), "final output")
    require(trace["sites"] == (hits if count else []) and
            stats["counter_bytes"] == (8*n if count else 0), "counters")
    return mapped


def controls(trace, expected, spans):
    for key in ("output", "error", "raised", "column", "counter", "done", "site", "roots"):
        bad = copy.deepcopy(trace)
        event = bad["events"][0]
        if key in ("output", "error"):
            bad[key] += "!"
        elif key == "raised":
            bad[key] = not bad[key]
        elif key == "column":
            event["range"]["column"] += 100
        elif key == "counter":
            bad["sites"][0] += 1
        elif key == "done":
            event["done"] = True
        elif key == "site":
            event["site"] = 1
        else:
            event["roots"] = 0
        try:
            audit(bad, expected, spans, True)
        except ValueError:
            continue
        raise ValueError(f"missed mutation {key}")
    return 8


def boundaries(stage, cli, adapter):
    sys.path[:0] = [str(ROOT / "tests/frontend"), str(ROOT / "tests/frontend/qualification")]
    from programs import bounded_programs, subclass_controls
    from test_parser import FAILURE
    source = stage / "earlier.py"
    bounded = list(bounded_programs())
    require(len(bounded) == 27, "bounded inventory")
    for text in bounded:
        source.write_bytes(text.encode())
        for mode in ("command", "file"):
            require(launch(adapter, source, "bounded", mode, "off") == FAILURE, (mode, text))
    bootstrap = ("print(0)", "print(1) # ok", "x = 1", "print(10**2)",
                 "print(1000000000 + 1 - 1)", "print(01)")
    for text in bootstrap:
        actual = launch(cli, "-c", text)
        expected = launch(sys.executable, "-ISB", "-c", text)
        if text == "x = 1":
            require(expected == (0, b"", b"") and actual == FAILURE, "assignment")
        else:
            require(actual == expected, ("bootstrap", text, actual))
    gaps = 0
    for text, out in subclass_controls():
        source.write_bytes(text.encode())
        for args in (("-c", text), (source,)):
            require(launch(sys.executable, "-ISB", *args) == (0, out, b""), "slot ordering")
            require(launch(cli, *args) == FAILURE, "reassess M4 slot coverage")
            gaps += 1
    return {"bounded_refusals": len(bounded)*2, "slot_unsupported": gaps,
            "bootstrap_matched": 5, "bootstrap_unsupported": 1}


def check(stage, cli, adapter, raw=None):
    require(sys.version_info[:3] == ORACLE_VERSION and sys.implementation.name == "cpython",
            "wrong oracle")
    work = {f"m0-{i}": s for i, s in enumerate(cases())}
    work.update(programs())
    require(len(work) == 287 and digest(work) ==
            "0b7c5362c9399716b2db8348b82783e234ae60723c08b42fa4668e45855fc787", "inventory")
    summary = dict(programs=len(work), digest=digest(work), command=0, file=0, transcripts=0,
                   mapped=0, graphs=0, controls=0, different=0, unsupported=0, skipped=0)
    path = stage / "input.py"
    for label, text in work.items():
        path.write_bytes(text.encode())
        spans = locations(text)
        fault = oracle_graph(text)
        for mode, args in (("command", ("-c", text)), ("file", (path,))):
            expected = launch(sys.executable, "-ISB", *args)
            actual = launch(cli, *args)
            require(expected[0] in (0, 1) and actual == expected, (label, mode, actual, expected))
            summary[mode] += 1
            base = None
            for pause, count in ((False, False), (True, False), (False, True), (True, True)):
                t = sample(adapter, path, mode, pause, count)
                try:
                    mapped = audit(t, expected, spans, count)
                except ValueError as exc:
                    raise ValueError((label, mode, pause, count, exc.args)) from exc
                if raw:
                    print(json.dumps([label, mode, pause, count, t]), file=raw)
                if label == "m0-0" and mode == "command" and pause and count:
                    summary["controls"] = controls(t, expected, spans)
                if count:
                    t["sites"] = []
                    if t["stats"]:
                        t["stats"]["counter_bytes"] = 0
                if base is None:
                    observed = graph(t)
                    require(observed == fault, (label, mode, observed, fault))
                    if label == "cause-int" and mode == "file":
                        for field, bad in (("args", ["other"]), ("cause", None),
                                           ("suppress_context", False)):
                            changed = copy.deepcopy(t)
                            changed["faults"][changed["escaped"]][field] = bad
                            require(graph(changed) != fault, ("missed graph mutation", field))
                            summary["controls"] += 1
                    summary["graphs"] += int(fault is not None)
                    base = t
                    summary["mapped"] += mapped
                require(base == t, ("restore", label, mode, pause, count))
                summary["transcripts"] += 1
    summary.update(boundaries(stage, cli, adapter))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=argparse.FileType("x"))
    parser.add_argument("--adapter", type=Path)
    parser.add_argument("--cli", type=Path, default=ROOT / "build/coral")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as tmp:
        stage = Path(tmp)
        print(json.dumps(check(stage, args.cli, args.adapter or build_adapter(stage), args.raw)))
