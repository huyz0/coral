"""Run with python3 -ISB -X utf8 prompt.py /path/to/built/Python-3.12.16.

Use a trusted, unmodified CPython 3.12.16 source release on Linux x86-64.
In that tree run ./configure --without-ensurepip and make libpython3.12.a.
The test executable calls only the interactive parser, never the evaluator.
"""
import ast
from collections import Counter
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arms import index
from probe import HERE, ROOT, digest, expand, oracle, require
from test_eval_vm import run_vm


# The first two sessions distinguish the two prompt-only alternatives.
# The others exercise competition, command boundaries and recovery.
BLANKS = [prefix + comment + newline
          for prefix in ("", " ", "\t", "\f", " \t\f  ")
          for comment in ("", "#", "# π🦀") for newline in ("\n", "\r\n")]
SESSIONS = [
    "\n", "", "".join(BLANKS), "pass\n\nx=1; y=2\n# after\n",
    "if True: pass\n\n\npass\n", "if x:\n pass\n # trivia\n \n\npass\n",
    "if x:\n pass\n\t\f\npass\n", "if x: pass\nelse: pass\n\n",
    "(\n\n 1\n)\n\n", "x = \\\n 2\n\n", "s = '''a\n\nb'''\n\n",
    "x =\n\npass\n", "if x:\n\npass\n", "if x:\n pass\npass\n\n",
    "if x:\n pass\n", "if x:\n", "f(\n", "pass", "# no LF", " ",
    "\\\n\n", "# " + "ξ" * 1024 + "\n\n",
    # A malformed open group must release the prompt. A valid incomplete
    # group or header must keep it, including across blank lines.
    "(pass\n\n", "(pass\n17\n", "(return\n\n", "[x,,\npass\n",
    "(1+\n2)\n", "if (x\n and y):\n pass\n\n", "(\npass\n\n",
    "[\n1,\n2,\n]\n", "x=(\n# hi\n1\n)\n", "def fn(\n x,\n y\n):\n pass\n\n",
    "(a\n for a in xs)\n", "(\n(\n x\n )\n)\n", "if 1:\n pass\n\n",
    "if a:\n if b:\n  (pass\n17\n",
]
SINGLE = ["", *BLANKS, "pass\n", "x = 1\n", "if x: pass\n", "pass\npass\n"]


def build(stage, cpython):
    source_files = {
        "Grammar/python.gram": "efc77bdaffa4816c7e98e44396679d97d19a3a357b61d20790806317343fa7e6",
        "Parser/parser.c": "b65d895d0cf495016220e8e5880ca86f68f7fb1eaa62240716b9259d806ee6af",
        "Parser/pegen.c": "628251cf177ac65cd8691aa0e4af74a8b20a7383c02c268583663ac682607850",
        "Parser/tokenizer.c": "e117204de801af981ac78d9ce24edb006a0c115766a46064d095f84d11466d21",
        "Parser/peg_api.c": "3dede057aa49929cb2d824eb01c9a82614d7bebbcb55d8a067e4d63c77ff0a26",
        "Parser/myreadline.c": "c81e02894abffac1bbb9cb6df761209a84042cb03652ddb9687e4ecfbd94aeba",
        "Lib/ast.py": "b515c23dbbc459329d3b802a3aac742cc456d7472e66f7ed6e9dc97e40596d7d",
    }
    for path, checksum in source_files.items():
        require(digest((cpython / path).read_bytes()) == checksum, path)
    env = runpy.run_path(str(ROOT / "scripts/coral"))["environment"]()
    subprocess.run([env.get("BLOOD_CC", "clang"), "-I", cpython, "-I", cpython/"Include",
                    "-I", cpython/"Include/internal", HERE/"prompt_oracle.c",
                    cpython/"libpython3.12.a", "-ldl", "-lm", "-o", stage/"reference"],
                   env=env, check=True, timeout=60)
    for name in ("package.blood", "workspace.blood"):
        shutil.copy(ROOT / name, stage)
    shutil.copytree(ROOT / "src", stage / "src", ignore=shutil.ignore_patterns("*_tests.blood"))
    shutil.copy(HERE.parent / "prompt_adapter.blood", stage / "src")
    subprocess.run([ROOT / ".toolchain/blood", "build", "coral.prompt_test.main",
                    "--release", "-o", stage/"adapter"], cwd=stage, env=env, check=True,
                   stdout=sys.stderr, timeout=180)


def expected(group, dump, counts):
    if dump == "E_EOF":
        counts["exits"] += 1
        return "Exit"
    if dump == "SyntaxError":
        counts["refusals"] += 1
        return "Refused"
    normalized = group.replace(b"\r\n", b"\n")
    try:
        tree = ast.parse(group.decode(), mode="single")
    except SyntaxError:
        # A prompt-only NEWLINE covers from '#' or LF through the end
        # of the normalized line. Columns are UTF-8 byte offsets.
        lines = normalized.split(b"\n")
        require(lines[-1] == b"" and len(lines) >= 2, group)
        line = lines[-2]
        tail = line.lstrip(b" \t\f")
        require(not tail or tail.startswith(b"#"), group)
        stmt = ast.Pass(lineno=len(lines)-1, col_offset=len(line)-len(tail),
                        end_lineno=len(lines)-1, end_col_offset=len(line)+1)
        tree = ast.Interactive([stmt])
        counts["synthetic"] += 1
    require(ast.dump(tree, include_attributes=True) == dump, (group, dump))
    counts["trees"] += 1
    return oracle.tree(tree)


def session(stage, lib, raw, counts):
    with (stage/"input").open("rb") as stream:
        proc = subprocess.run([stage/"reference", lib], stdin=stream, capture_output=True,
                              timeout=10, check=True)
    result = []
    start = 0
    prompts = proc.stderr.split(b";")
    require(prompts.pop() == b"", proc.stderr)
    for trace, row in zip(prompts, proc.stdout.decode().splitlines(), strict=True):
        number, dump = row.split("\t", 1)
        stop = int(number)
        require(start <= stop <= len(raw), (start, stop))
        group = raw[start:stop]
        requests = group.count(b"\n") + int(bool(group) and not group.endswith(b"\n"))
        eof = trace.endswith(b"\n")
        requests += int(eof)
        require(requests and trace == b">" + b"+"*(requests-1) + b"\n"*eof, (group, trace))
        require(not eof or stop == len(raw), trace)
        result.extend(["More"] * (requests-1))
        counts["continuations"] += requests-1
        result.append(expected(group, dump, counts))
        start = stop
    require(start == len(raw) and result[-1] == "Exit" and result.count("Exit") == 1, raw)
    return result


def check(stage, lib):
    counts = Counter()
    tests = [(HERE.parent / "prompt_adapter.blood").read_text(), "namespace coral"]
    for single, cases in ((False, SESSIONS), (True, SINGLE)):
        require(len(set(cases)) == len(cases), "duplicate prompt input")
        for n, text in enumerate(cases):
            raw = text.encode()
            path = stage / "input"
            path.write_bytes(raw)
            args = [stage/"adapter", path]
            if single:
                args.append("single")
                try:
                    ref = oracle.tree(ast.parse(text, mode="single"))
                    counts["single_trees"] += 1
                except SyntaxError:
                    ref = "Refused"
                    counts["single_refusals"] += 1
            else:
                ref = session(stage, lib, raw, counts)
            result = subprocess.run(args, capture_output=True, timeout=10, check=True)
            require(not result.stderr, result.stderr)
            wire = json.loads(result.stdout, object_pairs_hook=oracle.unique)
            if single:
                actual = wire if wire == "Refused" else expand(wire)
            else:
                actual = [expand(v["Tree"]["tree"]) if isinstance(v, dict) else v for v in wire]
            delta = oracle.difference(ref, actual, "events")
            require(not delta, (text, delta))
            if not single and n == 0:
                require(len(ref) == 2 and ref[0]["fields"]["body"][0]["node"] == "Pass", ref)
                actual[0]["fields"]["body"][0]["attributes"]["end_col_offset"] = 0
                require(oracle.difference(ref, actual, "events").startswith(
                        "events[0].fields.body[0].attributes.end_col_offset"), "missed span change")
            if not single and n == 1:
                require(ref == ["Exit"] and oracle.difference(ref, ["More"], "events"), ref)
            tests.append(f'''
test "prompt {single} {n}" {{
    let data = std.enc.hex_decode_vec("{(raw+result.stdout).hex()}")?
    let wire = prompt_transcript(data[0..{len(raw)}], {str(single).lower()})?
    assert std.bytes.of_str(wire) == data[{len(raw)}..data.len()]
}}
''')
    return counts, "\n".join(tests)


def main():
    oracle.reference()
    table = index()
    witnesses = ["statement_newline/3", "statement_newline/4"]
    for key, number in zip(witnesses, (101, 102), strict=True):
        require(table[key] == (number, "ordinary", "-"), key)
    cpython = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        stage = Path(folder)
        build(stage, cpython)
        counts, code = check(stage, cpython/"Lib")
    require(len(SESSIONS) == 36 and len(SINGLE) == 35 and counts == dict(
        continuations=51, exits=36, refusals=12, synthetic=45, trees=72,
        single_refusals=32, single_trees=3), counts)
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        run_vm(Path(folder), code, len(SESSIONS)+len(SINGLE))
    print(json.dumps(dict(sessions=len(SESSIONS), single=len(SINGLE), witnesses=witnesses,
                          **counts), sort_keys=True))


if __name__ == "__main__":
    main()
