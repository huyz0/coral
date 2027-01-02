"""Run after release build with python3 -ISB -X utf8 field_retries.py CPYTHON_SOURCE.

Use a trusted CPython 3.12.16 source tree with libpython3.12.a built by
./configure --without-ensurepip and make libpython3.12.a on Linux x86-64.
"""
from collections import Counter
import ast
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arms
import display_arms
import engine
import field_retries_trace
import further
import ordinary
from probe import ROOT, compare_issue, digest, invoke, observe, oracle, reference, require, tokens

DELIMITER = "expecting '=', or '!', or ':', or '}'"
CONVERSION = "expecting ':' or '}'"
MISSING = "missing conversion character"
LAMBDA = "lambda expressions are not allowed without parentheses"


def forms():
    # Diagnostic or retry, physical line, rejected field, expected detail,
    # repaired field, and whether the public scanner accepts the rejection.
    for i, (bad, good) in enumerate((("=", "size="), ("!s", "title!s"),
                                     (":>7", "size:>7"), ("", "title")), 1):
        char = bad[0] if bad else "}"
        yield (f"invalid_replacement_field/{i}", 1392+i, bad,
               f"valid expression required before '{char}'", good, False)
    yield "invalid_replacement_field/5", 1397, "if", "expecting a valid expression after '{'", "flag", True
    yield "invalid_replacement_field/6", 1398, "value;", DELIMITER, "value", True
    yield "invalid_replacement_field/7", 1400, "label= 1", "expecting '!', or ':', or '}'", "label= ", False
    yield "invalid_replacement_field/8", 1402, "ok=!", MISSING, "ok=!s", False
    yield "invalid_replacement_field/9", 1403, "ok!s plus", CONVERSION, "ok!s", False
    yield ("invalid_replacement_field/10", 1405, "value:>2\n1",
           "expecting '}', or format specs", "value:>2", False)
    yield "invalid_conversion_character/1", 1411, "name!:", MISSING, "name!a:", False
    yield "invalid_conversion_character/2", 1412, "name!42", "invalid conversion character", "name!r", False
    yield "invalid_expression/3", 1172, "lambda arg:arg", LAMBDA, "(lambda arg:arg)", True
    yield "fstring_replacement_field/2", 917, "a+", DELIMITER, "a+1", True

    # Competitors add no grammar credit. An invalid NAME conversion
    # reaches the conversion validator, not invalid_conversion_character.
    yield "bad-name", 0, "x!u", "invalid conversion character 'u': expected 's', 'r', or 'a'", "x!a", False
    yield "duplicate", 0, "x!r!", CONVERSION, "x!r", False
    yield "no-args", 0, "lambda:1", LAMBDA, "(lambda:1)", True
    yield "adjacent", 0, "x y", "invalid syntax. Perhaps you forgot a comma?", "x,y", True


def cases():
    for key, number, bad, detail, good, public in forms():
        prefix = "" if key == "adjacent" else "f-string: "
        yield key, number, "f'π:{" + bad + "}'", prefix + detail, "f'π:{" + good + "}'", public


def inventory():
    table, reserved, prior, seen = display_arms.inventory()
    require(len(prior) == 541, "display coverage")
    require(digest(json.dumps(list(cases())).encode()) == "a13e497151edc15a756982755b53b2a15aea8d1c895d2a45777d4f938060732f", "review changed field fixtures")
    for key, line, bad, _, good, _ in cases():
        if line:
            kind = "diagnostic" if key.startswith("invalid_") else "retry-reference"
            require(key not in prior | reserved and table[key] == (line, kind, "-"), key)
            prior.add(key)
        for source in (bad, good):
            require(source.encode() not in seen, (key, source))
            seen.add(source.encode())
    remaining = Counter(table[key][1] for key in table.keys() - prior)
    require(len(prior) == 555 and remaining == dict(ordinary=2, diagnostic=24, **{"retry-reference": 6}),
            remaining)
    return table, reserved, prior, seen


def check(stage, exe):
    path = stage/"input.py"
    checks, trees, records, refused = [], [], [], []
    for key, _, bad, message, good, public in cases():
        for valid, text in ((False, bad), (True, good)):
            raw = text.encode()
            row, requests, wires = observe(exe, path, "boundary", key, "exec", raw)
            require(row["parsed"] == row["compiled"] == valid, row)
            require(row["ast"] == row["code"] == ("match" if valid else "rejected"), row)
            require(row["syntax"] == row["diagnostic"] == "match", row)
            tree, error, _ = reference(raw, "exec", ast.PyCF_ONLY_AST)
            if valid:
                value = tree.body[0].value
                require(isinstance(value, ast.JoinedStr) and isinstance(value.values[-1], ast.FormattedValue), key)
                trees.append((raw, ordinary.tree_wire(path, exe, "exec", tree, None)))
            else:
                require(error["msg"] == message and error["category"] == "SyntaxError", (key, error))
                for wire in wires:
                    for change in ({"msg": "wrong field"}, {"offset": error["offset"] + 1}):
                        require(compare_issue(error | change, "ok", json.loads(wire)) != "match", key)
                engine.cli(row, stage, raw)
                require(row["file"] == row["command"] == "match", row)
            records.append((raw, further.token_wire(exe, path, raw)[0]))
            # Preserve the original twelve strict scanner refusals separately.
            if not valid and not public:
                refused.append(raw)
            checks.append((requests, wires))
    return checks, trees, records, refused


def refusal_tests(refused, records):
    tests = ["namespace coral"]
    for i, (raw, _) in enumerate(records):
        tests.append(f'test "public field {i}" {{ assert token_exception({list(raw)})?.is_none() }}')
    for i, raw in enumerate(refused):
        tests.append(f'''
test "strict field scanner {i}" {{
    let data = std.enc.hex_decode_vec("{raw.hex()}")?
    assert (try scan(source_bytes(data)?)) is .Err(.Literal)
}}
''')
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        engine.run_vm(Path(tmp), "\n".join(tests), len(refused)+len(records))


def main():
    oracle.reference()
    table, _, prior, _ = inventory()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp).resolve()
        shadow = field_retries_trace.trace(stage, Path(sys.argv[1]).resolve(), list(cases()))
        checks, trees, records, refused = check(stage, arms.build_adapter(stage))
    vm = further.vm(checks, trees, records)
    refusal_tests(refused, records)
    require(len(checks) == 36 and len(refused) == 12 and
            vm == dict(requests=72, trees=18, token_streams=36), vm)
    require(shadow == dict(valid=25, invalid=80, tokenizer_only=10), shadow)
    print(json.dumps(dict(vm=vm, file=18, command=18, strict_refusals=len(refused), token_refusals=0,
                          shadow=shadow, witnessed=len(prior),
                          remaining=Counter(table[k][1] for k in table.keys() - prior),
                          witnesses=[k for k, line, *_ in cases() if line])))


if __name__ == "__main__":
    main()
