"""Public DIAG references. Only the literals below may reach subprocesses."""
import argparse
import ast
import base64
from collections import Counter
from contextlib import chdir
import json
from pathlib import Path
import subprocess
import sys
import tempfile

FILE = "/proc/self/cwd/diag.py"
FROZEN = Path(__file__).with_name("v1.json")
OPTIONS = ["-I", "-S", "-B", "-X", "utf8"]
ENV = {"LC_ALL": "C.UTF-8", "TZ": "UTC"}
# IDs and stage assignments are independent of the observed error strings.
CASES = [
    ("unknown-cookie", "decode", b"# coding: coral-unknown\nx = 1\n"),
    ("bom-conflict", "decode", b"\xef\xbb\xbf# coding: latin-1\nx = 1\n"),
    ("invalid-utf8", "decode", b"# coding: utf-8\ns = '\xff'\n"),
    ("second-cookie", "decode", b"#!/usr/bin/python\n# coding: ascii\ns = '\xe9'\n"),
    ("tabs", "scan", "if True:\n\tpass\n        pass\n"),
    ("dedent", "scan", "if True:\n    pass\n  pass\n"),
    ("join-space", "scan", "x = 1 + \\ \n2\n"),
    ("join-comment", "scan", "x = 1 + \\# bad\n2\n"),
    ("join-eof", "scan", "x = \\"),
    ("join-crlf", "scan", "é = 1 + \\x\r\n2\r\n"),
    ("leading-zero", "scan", "print(01)"),
    ("numeric-gap", "scan", "x = 1__2\n"),
    ("unterminated", "scan", "x = '''a\nb\n"),
    ("closer", "scan", "x = (1]\n"),
    ("open-list", "scan", "x = [1,\n  2\n"),
    ("invalid-char", "scan", "x = 1\u00a0+ 2\n"),
    ("missing-suite", "parse", "if True:\npass\n"),
    ("missing-colon", "parse", "if x\n    pass\n"),
    ("bare-star", "parse", "def f(*): pass\n"),
    ("assignment", "parse", "a + b = 3\n"),
    ("unicode-crlf", "parse", "𐐀 = 'é'\r\né = 𐐀 + * 1\r\n"),
    ("missing-comma", "parse", "xs = [(1 +\n       2) 3]\n"),
    ("first-error", "parse", "x = * +\nif :\n"),
    ("empty-field", "parse", "f'{}'\n"),
    ("bad-conversion", "parse", "f'{x!q}'\n"),
    ("eval-trailing", "parse", "1 2", "eval"),
    ("single-many", "parse", "pass\npass\n", "single"),
    ("missing-binding", "scope", "def f():\n    nonlocal x\n"),
    ("module-nonlocal", "scope", "nonlocal x\n"),
    ("duplicate-arg", "scope", "def f(x, x): pass\n"),
    ("duplicate-kwonly", "scope", "def f(é, /, *, é): pass\n"),
    ("global-after-use", "scope", "def f():\n    x\n    global x\n"),
    ("walrus-rebind", "scope", "[(x := 0) for x in xs]\n"),
    ("return", "compile", "return 1"),
    ("break", "compile", "break"),
    ("continue", "compile", "continue\n"),
    ("yield", "compile", "yield 1\n"),
    ("await", "compile", "await f()", "eval"),
    ("single-return", "compile", "return 1\n", "single"),
    ("async-return", "compile", "async def f():\n    yield 1\n    return 2\n"),
    ("except-star", "compile", "def f():\n    try: pass\n    except* E: return\n"),
    ("pattern-capture", "compile", "match x:\n    case [a, a]: pass\n"),
    ("late-future", "compile", "pass\nfrom __future__ import annotations\n"),
    ("duplicate-keyword", "compile", "f(a=1, a=2)\n"),
]
# One edit per parent. Always classify by compiling before deciding CLI eligibility.
MUTATIONS = [
    ("zero-ok", "leading-zero", "01", "00"),
    ("join-ok", "join-space", "\\ ", "\\"),
    ("arg-ok", "duplicate-arg", ", x", ", y"),
    ("arg-still-duplicate", "duplicate-arg", ", ", ","),
]


def observe(source, filename, mode, flags=0):
    try:
        compile(source, filename, mode, flags, dont_inherit=True, optimize=0)
    except SyntaxError as exc:
        fields = ("msg", "filename", "text", "lineno", "offset", "end_lineno",
                  "end_offset", "print_file_and_line")
        return dict(status="rejected", category=type(exc).__name__,
                    args=exc.args, **{key: getattr(exc, key) for key in fields})
    return {"status": "accepted"}


def cli(directory, source, file_result):
    # -c receives decoded text and CPython appends a newline. Check both forms.
    if file_result["status"] != "rejected":
        raise ValueError("accepted source cannot enter CLI")
    result = {}
    Path(directory, "diag.py").write_bytes(source)
    for name in ("file", "command"):
        args = [FILE]
        if name == "command":
            try:
                text = source.decode("utf-8")
            except UnicodeDecodeError:
                result[name] = {"skip": "not UTF-8 argv"}
                continue
            if "\0" in text:
                result[name] = {"skip": "NUL in argv"}
                continue
            guards = [observe(text + suffix, "<string>", "exec") for suffix in ("", "\n")]
            if any(g["status"] == "accepted" for g in guards):
                result[name] = {"skip": "command preflight accepted", "preflight": guards}
                continue
            args = ["-c", text]
        run = subprocess.run([sys.executable, *OPTIONS, *args], cwd=directory,
                             env=ENV, stdin=subprocess.DEVNULL, capture_output=True,
                             timeout=10)
        if run.returncode != 1 or run.stdout or b"Error:" not in run.stderr:
            raise ValueError((name, run))
        result[name] = dict(status=run.returncode, stdout=run.stdout.decode(),
                            stderr=run.stderr.decode())
        if name == "command":
            result[name]["preflight"] = guards
    return result


def generate():
    rows = []
    parents = {key: (stage, source) for key, stage, source, *_ in CASES}
    variants = {}
    for key, parent, old, new in MUTATIONS:
        stage, source = parents[parent]
        if source.count(old) != 1:
            raise ValueError(key)
        variants[key] = (stage, source.replace(old, new))
    inputs = CASES + [(key, *variants[key]) for key, *_ in MUTATIONS]
    if len({row[0] for row in inputs}) != len(inputs):
        raise ValueError("duplicate case ID")
    with tempfile.TemporaryDirectory() as directory:
        for key, stage, source, *modes in inputs:
            mode = modes[0] if modes else "exec"
            data = source if isinstance(source, bytes) else source.encode()
            parsed = observe(data, FILE, mode, ast.PyCF_ONLY_AST)
            compiled = observe(data, FILE, mode)
            accepted = compiled["status"] == "accepted"
            if accepted:
                if key not in variants:
                    raise ValueError(f"{key}: unexpected acceptance")
                stage = "valid"
            if (parsed["status"] == "accepted") != (stage in ("scope", "compile", "valid")):
                raise ValueError(f"{key}: check stage")
            row = dict(id=key, stage=stage, mode=mode, filename=FILE,
                       source_b64=base64.b64encode(data).decode(), ast=parsed,
                       compile=compiled)
            if accepted or mode != "exec":
                row["cli"] = {"skip": "valid" if accepted else "not exec"}
            else:
                row["cli"] = cli(directory, data, compiled)
            rows.append(row)
    return dict(schema="diag-v1", producer="CPython 3.12.16", seed=0, flags=0,
                ast_flags=ast.PyCF_ONLY_AST, optimize=0, dont_inherit=True,
                cli_options=OPTIONS, cli_env=ENV, mutations=MUTATIONS, cases=rows)


def compare(expected, actual, path="CPython"):
    if type(expected) is type(actual):
        if isinstance(actual, dict) and expected.keys() == actual.keys():
            for key in actual:
                compare(expected[key], actual[key], path + "." + key)
            return
        if isinstance(actual, list) and len(expected) == len(actual):
            for i, (left, right) in enumerate(zip(expected, actual)):
                label = right["id"] if path == "CPython.cases" else i
                compare(left, right, f"{path}[{label}]")
            return
        if expected == actual:
            return
    raise ValueError(f"{path}: expected {repr(expected)[:300]}, got {repr(actual)[:300]}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--check", type=Path, default=FROZEN)
    args = parser.parse_args()
    if (sys.implementation.name != "cpython" or sys.version_info[:4] != (3, 12, 16, "final")
            or not sys.flags.isolated or not sys.flags.no_site or not sys.flags.utf8_mode
            or sys.flags.optimize or not sys.platform.startswith("linux")):
        parser.error("requires Linux CPython 3.12.16 -I -S -B -X utf8")
    # Keep source lookup for compile() independent of files in the caller’s cwd.
    with tempfile.TemporaryDirectory() as empty, chdir(empty):
        encoded = json.dumps(generate(), indent=2, sort_keys=True, allow_nan=False)
    if args.generate:
        print(encoded)
        return
    actual = json.loads(encoded)
    try:
        compare(json.loads(args.check.read_bytes()), actual)
    except ValueError as error:
        sys.exit(str(error))
    rows = actual["cases"]
    print("CPython replay", len(rows), dict(Counter(row["stage"] for row in rows)))
    for name in ("file", "command"):
        print(name, dict(Counter(row["cli"].get("skip") or
                                 row["cli"][name].get("skip", "rejected") for row in rows)))


if __name__ == "__main__":
    main()
