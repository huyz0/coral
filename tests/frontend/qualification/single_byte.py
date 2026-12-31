"""Supplemental byte-source and func_type_comment checks. Run with -ISB -X utf8."""
from collections import defaultdict
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import arms
import engine
import further
import ordinary
import ordinary_cases
import source
from probe import ENV, ROOT, compare_tree, digest, observe, oracle, reference, require, tokens

PIN = "166633e584a77ae0028789b0b45b99da8f52cd6da52ab665e932e0ce8b959c9d"
LABELS = ("cp1251", "1251", "WINDOWS-1251", "windows.1251", "iso-8859-15",
          "iso8859-15", "latin9", "l9", "windows.1252")
UNKNOWN = ("cp.1252", "cp.1251", "windows1251", "latin-9", "iso8859.15")
COMMENTS = (
    b"def separate(arg):\n # type: (bytes) -> bytes\n return arg\n",
    b"def inline(arg): # type: (int) -> int\n return arg\n",
    b"def plain(arg):\n return arg\n",
    b"def twice(arg): # type: (int) -> int\n # type: (str) -> str\n return arg\n",
    b"def broken(arg):\n # type: (int) -> int\npass\n",
)


def sources():
    for codec in ("cp1251", "iso-8859-15"):
        header = f"# coding: {codec}\r\n".encode()
        for value in range(128, 256):
            yield "exec", header + b"word = '" + bytes([value]) + b"'\r\n"
    for label in LABELS:
        head = f"# lead\r\n# coding={label}\r\n".encode()
        char = "Я" if "1251" in label else "Œ"
        for mode, text in (("exec", f"{char} = '€'"), ("eval", f"('{char}', '€')"),
                           ("single", f"print('{char}')"), ("func_type", f"({char})->{char}"),
                           ("exec", f"{char} = '€'+")):
            yield mode, head + (text + "\r\n").encode(label)
    for label in UNKNOWN:
        yield "exec", f"#coding:{label}\nx=1".encode()
    for raw in (b"#coding:cp1251\r\n#\x81\x97\x98\x99", b"#coding:cp1251\nx='\x98'",
                b"#coding:windows.1252\n#\x81", b"\xef\xbb\xbf#coding:cp1251\n",
                b"\xef\xbb\xbf#coding:iso-8859-15\n", b"#coding:latin1\nx='\xa4'",
                b"#coding:cp1252\nx='\x98'", b"#coding:utf8\nx='\xd0\x90'"):
        yield "exec", raw


def maps():
    # Check every scalar individually, including ASCII controls in isolation.
    for label in ("cp1251", "iso-8859-15"):
        head = f"# coding: {label}\n".encode()
        for value in range(256):
            raw = head + bytes([value])
            try:
                expected = raw.decode(label)
            except UnicodeDecodeError:
                require((label, value) == ("cp1251", 152), "undefined byte")
                yield raw, "UndefinedByte", None
            else:
                yield raw, "NullByte" if not value else list(expected.encode()), None
        for sep in (b"\r\n", b"\n"):
            raw = head + b"#" + b"\xa4\xc0"*65 + sep + b"x='\x97\x99'" + sep
            expected, rows = source.reference(raw)
            yield raw, expected, rows


def files():
    for label in LABELS + UNKNOWN:
        for sep in (b"\r", b"\r\n", b"\n"):
            for body in (b"print(42) # \xa4", b"print(7)\nprint(1+)", b"print(7)\n#\x98"):
                yield (f"#coding:{label}\n".encode() + body + b"\n").replace(b"\n", sep)


def launch(stage, cmd, raw, command=False):
    if command:
        args = ["-c", raw.decode()]
    else:
        (stage/"sample.py").write_bytes(raw)
        args = ["sample.py"]
    result = subprocess.run([*cmd, *args], cwd=stage, env=ENV, capture_output=True,
                            stdin=subprocess.DEVNULL, timeout=10)
    return [result.returncode, result.stdout.hex(), result.stderr.hex()]


def expectations(stage):
    for raw, value, rows in maps():
        yield [raw.hex(), value, rows]
    for mode, raw in [*sources(), *(("exec", r) for r in COMMENTS)]:
        for mask in ((5120, 4096, 1024, 0) if raw in COMMENTS else
                     (1024,) if mode == "func_type" else (1024, 0)):
            result, error, warnings = reference(raw, mode, mask)
            expected = (None if result is None else
                        oracle.tree(result) if mask & 1024 else result.co_flags)
            yield [mode, raw.hex(), mask, expected, error, warnings,
                   tokens(raw) if result is not None else None]
    for command, raw in launches():
        # Only the frozen digest substitutes the random directory. check_cli
        # compares both raw streams in the same directory without substitution.
        status, out, err = launch(stage, [sys.executable, "-ISB"], raw, command)
        yield [command, raw.hex(), status, out, err.replace(str(stage).encode().hex(), "<stage>")]


def launches():
    for raw in files():
        yield False, raw
    for label in LABELS + UNKNOWN:
        yield True, f"#coding:{label}\nprint(6*7)".encode()


def freeze(stage):
    return digest(json.dumps(list(expectations(stage)), sort_keys=True).encode())


def check_maps():
    suite = [source.HELPER]
    for i, (raw, value, rows) in enumerate(maps()):
        if rows:
            test = f"check_map({list(raw)}, {value}, {rows})?"
        elif isinstance(value, str):
            test = f"assert (try source_bytes({list(raw)})) is .Err(.{value})"
        else:
            test = f"assert std.bytes.of_str(source_bytes({list(raw)})?.decoded) == {value}"
        suite.append(f'test "single byte {i}" {{ {test} }}')
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        stage = Path(folder)
        count = len(suite)-1
        engine.run_vm(stage, "\n".join(suite), count)
        result = subprocess.check_output(
            [ROOT/".toolchain/blood", "test", "src/eval_inventory_tests.blood",
             "--engine", "native", "--json"], cwd=stage, timeout=240,
            env=source.runner.environment())
        source.runner.blood_counts(json.loads(result), "native", count)
    return count


def check_bytes(stage, exe):
    checks, trees, records = [], defaultdict(list), []
    path = stage/"input.py"
    for i, (mode, raw) in enumerate(sources()):
        row, requests, wires = observe(exe, path, "boundary", str(i), mode, raw)
        for lane in ("ast", "code", "syntax", "diagnostic", "tokens"):
            if lane in row:
                target = "rejected" if lane in ("ast", "code") and not row["parsed"] else "match"
                require(row[lane] == target, (raw, lane, row))
        checks.append((requests, wires))
        if row["parsed"]:
            tree = reference(raw, mode, 1024)[0]
            trees[mode].append((raw, ordinary.tree_wire(path, exe, mode, tree, None)))
            records.append((raw, further.token_wire(exe, path, raw)[0]))
    return checks, trees, records


def check_cli(stage):
    counts = defaultdict(int)
    for command, raw in launches():
        expected = launch(stage, [sys.executable, "-ISB"], raw, command)
        actual = launch(stage, [ROOT/"build/coral"], raw, command)
        require(actual == expected and expected[0] in (0, 1), (raw, actual, expected))
        require(not actual[0] or not actual[1], "partial output")
        counts[("command" if command else "file") + str(actual[0])] += 1
    return counts


def comments(stage, exe):
    table, reserved, prior, seen = ordinary.inventory()
    for key, _, _, _, *forms in ordinary_cases.cases():
        prior.add(key)
        seen.update(s.encode() for s in forms[:3])
    require(len(prior) == 402, "recheck predecessor evidence")
    for key, line, raw, number in (("func_type_comment/1", 1120, COMMENTS[0], 2),
                                    ("func_type_comment/3", 1122, COMMENTS[1], 1)):
        require(key not in prior | reserved and raw not in seen and
                table[key] == (line, "ordinary", "-"), key)
        comment = next(t for t in tokens(raw) if t["kind"] == "COMMENT")
        require(comment["start_line"] == number, key)
    path = stage/"func.py"
    tests, streams = [], []
    for i, raw in enumerate(COMMENTS):
        path.write_bytes(raw)
        streams.append((raw, further.token_wire(exe, path, raw)[0]))
        for mask in (5120, 4096, 1024, 0):
            tree = reference(raw, "exec", mask | 1024)[0]
            code = reference(raw, "exec", mask & ~1024)[0]
            accepted = i != 4 and (i != 3 or not mask & 4096)
            require((tree is not None) == accepted == (code is not None), raw)
            cmd = [exe, path, "frontend", "exec", "12", str(mask)]
            p = subprocess.run(cmd, env=ENV, capture_output=True, timeout=10)
            if accepted:
                expected = ("(bytes) -> bytes", "(int) -> int", None, None)[i] if mask & 4096 else None
                require(tree.body[0].type_comment == expected, raw)
                sample = json.loads(p.stdout, object_pairs_hook=oracle.unique)
                require(not p.returncode and not p.stderr and sample["valid"] and
                        sample["code_flags"] == (0 if mask & 1024 else code.co_flags) and
                        compare_tree(oracle.tree(tree), sample) == "match", (raw, mask))
                tree.body[0].type_comment = None if expected else "(float) -> float"
                require("type_comment" in compare_tree(oracle.tree(tree), sample), "lost comment")
                test = arms.tree_test([(raw, p.stdout)], len(tests))
                require(test.count(".Exec, 12, 1024") == 1, "tree template drift")
                tests.append(test.replace(".Exec, 12, 1024", f".Exec, 12, {mask}"))
            else:
                require((p.returncode, p.stdout, p.stderr) == engine.FAILURE, (raw, mask))
                tests.append(f'''test "comment rejection {len(tests)}" {{
    let s = compilation_source({list(raw)})?
    assert (try frontend(s, .Exec, 12, {mask})) is .Err(_)
}}''')
    return tests, streams


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp).resolve()
        require(freeze(stage) == PIN, "oracle drift")
        exe = arms.build_adapter(stage)
        cli = check_cli(stage)
        tests, streams = comments(stage, exe)
        checks, trees, records = check_bytes(stage, exe)
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        engine.run_vm(Path(tmp), "namespace coral\n" + "\n".join(tests), len(tests))
    mapped = check_maps()
    result = ordinary.vm(checks, trees, records + streams)
    require(result == dict(requests=619, trees=294, token_streams=299), result)
    require(cli == dict(file0=42, file1=84, command0=14), cli)
    require((mapped, len(tests), len(checks)) == (516, 20, 314), "inventory drift")
    print(json.dumps(dict(cli=cli, comments=len(tests), maps=mapped, inputs=len(checks),
                          vm=result)))


if __name__ == "__main__":
    main()
