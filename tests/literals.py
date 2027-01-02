"""M1-05 v1, isolated CPython 3.12.16, eval, no evaluation.

python3 -I tests/literals.py [--vm] [--mutate]
Use --integrated after scanner hookup to check complete public records too.
"""
import argparse
import ast
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tokenize
import warnings

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))
import frontend_oracle as oracle
from source import runner
from tokens import HELPER as TOKEN_CHECK

VALID = {
    "zeros": "0_0", "hex": "0x_FF", "float": ".5e-2", "imag": "2j",
    "long": "1234567890123456789012345678901234567890",
    "big-hex": "0X_ffFF_ffff_FFFF_ffff_FFFF", "octal": "0O_7_0",
    "binary": "0b_10_10", "point": "1.", "exp": "1.e+12",
    "zero-float": "01.0", "zero-imag": "09J", "exp-imag": ".03E-1_0J",
    "empty": "''", "triple": "'''a''b\nc'''", "triple-double": '"""a\r\n𐐀"""',
    "raw": r"r'a\\b\'c'", "raw-triple": "R'''\\n\\\n'''",
    "continuation": "'a\\\r\nb'", "adjacent": "'a' 'é'R'\\n'",
    "byte-pair": r"b'\xff' RB'\xff'", "bytes": r"B'\0\377\xff'",
    "escapes": r"'\a\b\f\n\r\t\v\\\'\"'", "unicode": r"u'\xE9\u03BB\U0001F30A'",
    "surrogate": r"'\ud800'", "nonascii": r"'é🌊\é'", "octal-escape": r"'\1234'",
    "unknown": r"'\q\z'", "octal-warning": r"'\400'", "byte-warning": r"b'\777'",
    "byte-unicode": r"b'\u1234'", "two-warnings": r"'\q' '\z'",
}
for index, digits in enumerate(("0", "00", "1_0", "9_9_9")):
    for suffix, tail in enumerate((".0_1", "e3", "E+0_3", ".3j", "J")):
        VALID[f"number-{index}-{suffix}"] = digits + tail
for index, prefix in enumerate(("", "u", "U", "R", "r", "b", "B", "Br", "rB", "BR")):
    for q, quote in enumerate(("'", '"', "'''", '"""')):
        VALID[f"quote-{index}-{q}"] = prefix + quote + r"\x61\\z" + quote

REJECT = {
    "leading": "01", "leading-separator": "0_1", "underscore": "1__2",
    "trailing": "1_", "exp-sign": "1e+", "exp": "1e", "fraction": ".1_",
    "no-hex": "0x", "hex-separator": "0x__1", "binary-digit": "0b102",
    "octal-digit": "0o8", "single": "'abc", "odd-raw": "r'end\\'",
    "triple": "'''abc\nxyz", "triple-prefix": 'Br"""x\n',
    "imaginary-digit": "1j2", "hex-text": r"'é\xg'", "hex-byte": r"b'a\x1g'",
    "short-unicode": r"'\u1g'", "too-large": r"'\U00110000'", "short-name": r"'\N{}'",
    "mixed": "b'a' 'b'", "mixed-reverse": "'a' b'b'", "nonascii-byte": "b'é'",
}
FORMATTED = {"formatted": 'f"{x}"'}
VALID.update({"named": r"'\N{SNOWMAN}'"})

HELPER = """
namespace coral

fn literal_check(raw: [u8], rows: [u64], data: [u8], units: [u64], radix: u64,
    digits: [u8], form: [u8]) fails { SourceError, std.Malformed } {
    let source = source_bytes(raw)?
    let s = source.normalized
    let i: u64 = 0
    let j: u64 = 0
    let p: u64 = 0
    let result = LiteralData { form: "", radix: 0, digits: "", units: [],
        warning: "", message: "", deferred: false }
    while i < s.len() {
        if horizontal(s.byte(i)) { i += 1; continue }
        let t = literal_extent(s, i)
        assert t.end > i && t.start == i
        let span = source.span(i, t.end)?
        assert span.start.line == rows[j] && span.start.column == rows[j+1]
        assert span.end.line == rows[j+2] && span.end.column == rows[j+3]
        assert t.kind == std.text.from_utf8_slice(data[p..rows[j+4]])?
        assert source.decoded[span.start.decoded..span.end.decoded] ==
            std.text.from_utf8_slice(data[rows[j+4]..rows[j+5]])?
        let value = decode_literal(s, t)
        assert !value.deferred && value.message == ""
        assert value.warning == std.text.from_utf8_slice(data[rows[j+5]..rows[j+6]])?
        if value.warning != "" { assert span.start.line == rows[j+7] }
        if j == 0 { result = move value } else { append_literal(mut result, value) }
        p = rows[j+6]
        j += 8
        i = t.end
    }
    assert j == rows.len() && p == data.len() && result.message == ""
    assert result.form == std.text.from_utf8_slice(form)?
    assert result.radix == radix && result.digits == std.text.from_utf8_slice(digits)?
    assert result.units.len() == units.len()
    for k in 0..units.len() { assert result.units[k] == units[k] }
}

fn literal_reject(raw: [u8], msg: [u8], line: u64, offset: u64)
    fails { SourceError, std.Malformed } {
    let source = source_bytes(raw)?
    let s = source.normalized
    let t = literal_extent(s, 0)
    let at = t.at
    let message = t.message.clone()
    if t.kind == "STRING" {
        let left = decode_literal(s, t)
        let i = t.end
        while i < s.len() && horizontal(s.byte(i)) { i += 1 }
        if i < s.len() {
            let right = literal_extent(s, i)
            assert right.kind == "STRING" && right.end == s.len()
            append_literal(mut left, decode_literal(s, right))
            at = right.end-1
        }
        assert !left.deferred
        message = left.message.clone()
    } else { assert t.kind == "ERROR" }
    assert message != "" && message == std.text.from_utf8_slice(msg)?
    let pos = source.at_normalized(at)?
    assert pos.line == line && pos.column+1 == offset
}
"""


def vec(s):
    return list(s.encode())


def reference(key, s):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        result = oracle.observe(s.encode(), f"<{key}>", "eval", 0)
    if any(w.category is not SyntaxWarning or w.filename != f"<{key}>" for w in caught):
        raise ValueError(key)
    return result, [(str(w.message), w.lineno) for w in caught]


def positive(key, s, mutate, integrated):
    result, notices = reference(key, s)
    if result["status"] != "accepted":
        raise ValueError(key)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        node = compile(s.encode(), f"<{key}>", "eval", flags=ast.PyCF_ONLY_AST,
                       dont_inherit=True, optimize=0).body
    if not isinstance(node, ast.Constant):
        raise ValueError(key)
    value = node.value
    form = {int: "int", float: "float", complex: "imaginary", str: "text", bytes: "bytes"}[type(value)]
    units, digits, radix = [], "", 0
    if isinstance(value, str):
        units = list(map(ord, value))
    elif isinstance(value, bytes):
        units = list(value)
    else:
        radix = {"0x": 16, "0b": 2, "0o": 8}.get(s[:2].lower(), 10)
        digits = s[0 if radix == 10 else 2:].replace("_", "")
        if form == "int" and int(digits, radix) != value:
            raise ValueError(key)
    if mutate and key == "bytes":
        units[-1] ^= 1
    records = list(tokenize.tokenize(io.BytesIO(s.encode()).readline))
    tokens = records[1:-2]
    if not tokens or any(t.type not in (tokenize.NUMBER, tokenize.STRING) for t in tokens):
        raise ValueError(key)
    if notices and len(notices) != len(tokens):
        raise ValueError("ambiguous warning assignment")
    rows, data = [], []
    for t, (msg, line) in zip(tokens, notices or [("", 0)] * len(tokens), strict=True):
        rows.extend(t.start + t.end)
        for field in (tokenize.tok_name[t.type], t.string, msg):
            data.extend(vec(field))
            rows.append(len(data))
        rows.append(line)
    call = f"literal_check({vec(s)}, {rows}, {data}, {units}, {radix}, {vec(digits)}, {vec(form)})?"
    if integrated:
        rows, data = [], []
        for t in records:
            rows.extend(t.start + t.end)
            for field in (tokenize.tok_name[t.type], tokenize.tok_name[t.exact_type], t.string, t.line):
                data.extend(vec(field))
                rows.append(len(data))
            rows.extend((0, len(data)))
        call += f"\n token_check({vec(s)}, {rows}, {data})?"
    return call, len(tokens), len(notices), len(records)


def generate(mutate, integrated):
    suite = [HELPER]
    if integrated:
        suite.append(TOKEN_CHECK.split("namespace coral", 1)[1])
    tokens = notices = records = 0
    for key, s in VALID.items():
        call, n, w, r = positive(key, s, mutate, integrated)
        suite.append(f'test "literal-v1 valid-{key}" {{ {call} }}')
        tokens += n
        notices += w
        records += r
    for key, s in REJECT.items():
        result, caught = reference(key, s)
        err = result["error"]
        if err["category"] != "SyntaxError" or caught:
            raise ValueError(key)
        call = f'literal_reject({vec(s)}, {vec(err["msg"])}, {err["lineno"]}, {err["offset"]})?'
        suite.append(f'test "literal-v1 reject-{key}" {{ {call} }}')
    for key, s in FORMATTED.items():
        if reference(key, s) != ({"status": "accepted"}, []):
            raise ValueError(key)
        # F-string pieces are parsed as a group. Keep the original lexical
        # transfer assertion and compare the joined value and replacement.
        tree = ast.parse(s, mode="eval").body
        if not (isinstance(tree, ast.JoinedStr) and len(tree.values) == 1
                and isinstance(tree.values[0], ast.FormattedValue)
                and tree.values[0].conversion == -1 and tree.values[0].format_spec is None
                and isinstance(tree.values[0].value, ast.Name) and tree.values[0].value.id == "x"):
            raise ValueError(key)
        suite.append(f'''
test "literal-v1 formatted-{key}" {{
    let source = source_bytes({vec(s)})?
    assert literal_extent(source.normalized, 0).kind == "FSTRING"
    let parsed = parse_eval(move source)?
    let .Expression(root) = parsed.root else {{ assert false; return }}
    let .Some(expr) = parsed.arena.expression(root) else {{ assert false; return }}
    let .JoinedStr(values) = expr.node else {{ assert false; return }}
    assert values.len() == 1
    let .Some(part) = parsed.arena.expression(values[0]) else {{ assert false; return }}
    let .FormattedValue {{ value, conversion, format_spec }} = part.node else {{ assert false; return }}
    assert conversion == -1 && format_spec.is_none()
    let .Some(name) = parsed.arena.expression(value) else {{ assert false; return }}
    let .Name {{ id, ctx }} = name.node else {{ assert false; return }}
    assert id == "x" && ctx == .Load
}}''')
    counts = dict(total=len(VALID)+len(REJECT)+len(FORMATTED), matched=len(VALID)+len(REJECT)+len(FORMATTED),
                  valid=len(VALID)+len(FORMATTED), rejected=len(REJECT), unsupported=0, skipped=0,
                  different=0, untested=0, literals=tokens, warnings=notices,
                  public_records=records if integrated else 0)
    return "\n".join(suite) + "\n", counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("vm", "mutate", "integrated"):
        parser.add_argument("--" + name, action="store_true")
    args = parser.parse_args()
    os.chdir(ROOT)
    oracle.reference()
    os.environ.update(runner.environment())
    runner.tools(native=not args.vm)
    suite, counts = generate(args.mutate, args.integrated)
    path = ROOT / "src/literals_generated_tests.blood"
    report = {}
    with path.open("x") as stream:
        try:
            stream.write(suite)
            stream.flush()
            for engine in (("vm",) if args.vm else ("vm", "native")):
                target = "literal-v1 valid-bytes" if args.mutate else "literal-v1"
                cmd = [runner.BLOOD, "test", "--engine", engine, "-k", target, "--json"]
                if not args.mutate:
                    runner.blood_counts(json.loads(runner.output(*cmd, timeout=240)),
                                        engine, expected=counts["total"])
                    report[engine] = counts
                    continue
                proc = subprocess.run(cmd, capture_output=True, timeout=240)
                result = json.loads(proc.stdout)
                choice, = result["choices"]
                obs = choice["observation"]
                if (proc.returncode != 1 or result["executed"] != 1 or result["failed"] != 1
                        or result["refused"] or choice["name"] != "coral." + target
                        or obs["engine"] != engine or obs["ran"] != 1 or obs["stop"] != "Failed"
                        or "assertion_failed" not in obs["detail"]):
                    raise ValueError(f"escaped byte mutation or unavailable engine: {engine}")
                report[engine] = {"caught": "bytes units[2]"}
        finally:
            path.unlink()
    print(json.dumps(report))


if __name__ == "__main__":
    main()
