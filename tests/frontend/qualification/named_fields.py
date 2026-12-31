"""Supplemental named escape checks. Run with python3 -ISB -X utf8."""
from collections import defaultdict
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arms
import further
import ordinary
from probe import ROOT, observe, oracle, reference, require
from single_byte import launch
from test_parser import FAILURE


def cases():
    for name in ("LF", "LEFT CURLY BRACKET", "snowman", "NUL"):
        for pattern in (
            r"f'@{n}'", r"f'{n}@'", r"f'{n:@}'", r"f'{{@}}'", r"f'{n=}@'",
            r"f'{q=:@}'", r"f'{q=!s:@}'", r"f'{q=:@{w}}'", r"f'{q=:a@>5}'",
            r"f'{x:{w}@{k=}}'", r"f'{x:{w}@X{k=}}'", r"f'{x:{w}{{@{k=:2}}'",
            r"f'{x:{y:@}}'", r"f'{x:@@}'", r"f'π@{α = !r:@>5}@'",
            'f"{f"@{n}"}"', r"'b' f'@' f'{n}@' 'a'", r"f'\\N{LF}@{q}'",
            "f'''π@\r\n{x = #ok\n!s:>4}@'''", "f'{x:@\\\n}'",
        ):
            yield "exec", pattern.replace("@", "\\N{" + name + "}"), True
    for mode in ("exec", "eval", "single", "func_type"):
        prefix = "(T)->" if mode == "func_type" else ""
        for text in (r"f'{n:>4}'", r"rf'\N{LF}{q}'", r"f'{n!a:\N{LF}{w}}'",
                     r"f'{x:{y}\N{SPACE}{k=:\N{LF}}}'", r"f'\N{LF}{{{n}}}\N{NUL}'"):
            yield mode, prefix + text, True
        for text in (r"f'\N{LF}{n!z}'", r"f'\N{LF}{}'", r"f'\N{LF}{n}' +",
                     r"f'{n}\N{BAD NAME}' + )", r"f'{n}\N{LF}' + f'}'"):
            yield mode, prefix + text, False
    # An open f-string keeps the scanner running past its 256-token target.
    for count in (252, 253, 254, 255, 256):
        yield "exec", "f'" + r"\N{LF}" * count + r"{q=:\N{LF}}'", True


def spread_long_lines(items, width):
    # cases() ends with five long exec inputs. Each appears once in
    # both lists. Keep the requests and diagnostic wires paired.
    short = items[:-5]
    for i, item in enumerate(items[-5:]):
        short.insert(width*i, item)
    return short


def check(stage, exe):
    checks, trees, records = [], defaultdict(list), []
    file = stage / "input.py"
    refused = 0
    for i, (mode, text, valid) in enumerate(cases()):
        raw = text.encode()
        row, requests, wires = observe(exe, file, "named", str(i), mode, raw)
        require(row["parsed"] == valid and row["compiled"] in (None, valid), row)
        for lane in ("ast", "code", "syntax", "diagnostic", "tokens"):
            if lane in row:
                target = "rejected" if not valid and lane in ("ast", "code") else "match"
                require(row[lane] == target, (text, lane, row))
        checks.append((requests, wires))
        if valid:
            tree = reference(raw, mode, 1024)[0]
            trees[mode].append((raw, ordinary.tree_wire(file, exe, mode, tree, None)))
            records.append((raw, further.token_wire(exe, file, raw)[0]))
            if mode == "exec":
                for command in (False, True):
                    actual = launch(stage, [ROOT/"build/coral"], b"print(73)\n" + raw, command)
                    require(actual == [FAILURE[0], "", FAILURE[2].hex()], (text, actual))
                    refused += 1
    # arms.vm classifies eight inputs per test. further.vm compares
    # four token streams per test, with a full line per token.
    checks = spread_long_lines(checks, 8)
    records = spread_long_lines(records, 4)
    return checks, trees, records, refused


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp).resolve()
        checks, trees, records, refused = check(stage, arms.build_adapter(stage))
    vm = ordinary.vm(checks, trees, records)
    require(vm == dict(requests=240, trees=105, token_streams=105) and refused == 180, vm)
    print(json.dumps(dict(vm=vm, inputs=len(checks), unsupported_runtime=refused)))


if __name__ == "__main__":
    main()
