"""Token inventory v1. Run python3 -I tests/tokens.py [--vm] [--mutate].

Only numeric vectors and fixed test IDs enter Blood code. --mutate changes
one oracle exact_type and requires both selected engines to detect it. All sources are compile-only.
"""
import argparse
import io
import tokenize
import json
import os
import subprocess
from pathlib import Path
import sys
import token
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))
import frontend_oracle as oracle
from source import VALID, DEBT, COMMENTS, compile_case, runner

CASES = {
    **oracle.SOURCES,
    **{f"map-{k}": v for k, v in VALID.items()
       if v not in oracle.SOURCES.values() and b"\r" not in v.replace(b"\r\n", b"")
       and k != "continued"},
    "kelvin": "K=1".encode(),
    "angstrom": "Å=Å=1".encode(),
    "ligature": "ﬁ=2 #K".encode(),
    "astral-comment": "𐐀=1\r\n#é".encode(),
    "form-feed": b"x=1\f",
    "tabs": b"a\t=\t1 #hi\r\n",
    "last-ff": b"a=1\n\f",
    "ellipsis": b"x=1;...",
    "walrus-unicode": "(λ:=...)".encode(),
    "marks": "a\u0301\u0315\u0300=1".encode(),
    "hangul": "각=각=1".encode(),
    "last-comment": b"x=1\n\t# last",
    "context": b"match = case = 1",
    "shift": b"a >>= 2",
    "walrus": b"(type := ...)",
    "hard": b"if True and not False: pass",
    "arrow": b"def f(x: T) -> T: return x",
    "punct": b"a.b[0] = {x: ~y, z: (1,)}; ...",
    "nfkc": "é = é = K = ﬀ = 𐐀 = Ａ = 각 = a\u0315\u0300 = 1".encode(),
    "xid": "变量２ = a·b = ᢅ = 𑼂 = 1".encode(),
    "trailing": b"x   \t",
    "spaces": b"  ",
    "comments": b"\t# a\r\n\n #b",
    "blank-final": b"x\n\t",
    "alias": b"# coding: UTF8\nx",
    "latin-alias": b"# coding: latin1\n\xe9",
    "boundary": ("a"*63 + "é=1\r\n").encode(),
    "large": b"999999999999999999999999999999",
    "invalid-char": "🌊=1".encode(),
}
for op in "+ - * ** / // % @ & | ^ << >> < > <= >= == !=".split():
    CASES[f"op-{token.EXACT_TOKEN_TYPES[op]}"] = f"x{op}y".encode()
    if op + "=" in token.EXACT_TOKEN_TYPES and op not in ("<", ">"):
        CASES[f"aug-{token.EXACT_TOKEN_TYPES[op+'=']}"] = f"x{op}=y".encode()

# Explicitly probe refusal of valid inputs. Never convert any into a match.
GAPS = {
    "bare-cr": (b"x\ry", "BareCR"),
    "suite": (b"if x:\n pass", "Layout"),
    "continued": (VALID["continued"], "Layout"),
    "backslash": (b"x = 1 + \\\n 2", "Layout"),
    "hex": (b"0x_FF", "Literal"),
    "float": (b".5e-2", "Literal"),
    "text": (b"'a'", "Literal"),
    "formatted": (b'f"{x}"', "Literal"),
}
for key in ("suite", "continued", "backslash", "hex", "float", "text", "formatted"):
    CASES[key] = GAPS.pop(key)[0]
CASES["bare-cr"] = GAPS.pop("bare-cr")[0]
CASES["comment-declared"] = COMMENTS["comment-declared"]
UNAVAILABLE = {k: raw for k, raw in COMMENTS.items() if k not in CASES}
REJECTED = {"leading-zero", "return-scope", "invalid-char"}

HELPER = """
namespace coral

fn token_check(raw: [u8], rows: [u64], bytes: [u8])
    fails { SourceError, ScanError, std.Malformed, NotFound } {
    let s = scan(token_source(raw)?)?
    assert s.tokens.len()*10 == rows.len()
    let p: u64 = 0
    for i in 0..s.tokens.len() {
        let r = s.record(i)?
        let j = i*10
        assert r.start_line == rows[j] && r.start_column == rows[j+1]
        assert r.end_line == rows[j+2] && r.end_column == rows[j+3]
        assert r.kind == std.text.from_utf8_slice(bytes[p..rows[j+4]])?
        assert r.exact == std.text.from_utf8_slice(bytes[rows[j+4]..rows[j+5]])?
        assert r.text == std.text.from_utf8_slice(bytes[rows[j+5]..rows[j+6]])?
        assert r.line == std.text.from_utf8_slice(bytes[rows[j+6]..rows[j+7]])?
        if rows[j+8] != 0 {
            assert s.identity(i)? == std.text.from_utf8_slice(bytes[rows[j+7]..rows[j+9]])?
        }
        p = rows[j+9]
    }
    assert p == bytes.len()
}
"""


def generate(mutate):
    suite = [HELPER]
    operators = set()
    count = 0
    for key, raw in CASES.items():
        case = oracle.case(key, raw)
        if key in REJECTED:
            if case["compile"]["status"] != "rejected" or case["tokens"]["status"] != "skipped":
                raise ValueError(key)
            # Keep the compile-first contract intact. Exercise the
            # independent public tokenizer even on these rejections.
            records = [dict(type=token.tok_name[t.type], exact_type=token.tok_name[t.exact_type],
                            text=t.string, start=t.start, end=t.end, line=t.line)
                       for t in tokenize.tokenize(io.BytesIO(raw).readline)]
        else:
            records = case["tokens"]["records"]
        rows, data = [], bytearray()
        count += len(records)
        if key == "kelvin":
            name = case["ast"]["tree"]["fields"]["body"][0]["fields"]["targets"][0]
            if (name["fields"]["id"] != "K" or name["attributes"]["end_col_offset"] != 3
                    or records[1]["text"] != "K" or records[1]["end"] != [1, 1]):
                raise ValueError("unexpected Kelvin sign reference")
        if mutate and key == "shift":
            if records[2]["exact_type"] != "RIGHTSHIFTEQUAL":
                raise ValueError("mutation target changed")
            records[2]["exact_type"] = "LEFTSHIFTEQUAL"
        for t in records:
            if t["type"] == "OP":
                operators.add(t["text"])
            rows.extend(t["start"] + t["end"])
            for field in ("type", "exact_type", "text", "line"):
                data.extend(t[field].encode())
                rows.append(len(data))
            name = t["type"] == "NAME"
            if name:
                data.extend(unicodedata.normalize("NFKC", t["text"]).encode())
            rows.extend((int(name), len(data)))
        suite.append(f'test "tokens-v1 {key}" {{ token_check({list(raw)}, {rows}, {list(data)})? }}')
    if operators != (set(token.EXACT_TOKEN_TYPES) - {"!"}) | {"\ry"}:
        raise ValueError("operator coverage changed")
    for key, (raw, error) in GAPS.items():
        compile_case(raw)
        suite.append(f'test "tokens-v1 {key}" {{ assert (try scan(source_bytes({list(raw)})?)) is .Err(.{error}) }}')
    for key, raw in UNAVAILABLE.items():
        compile_case(raw)
        try:
            oracle.case(key, raw)
        except SyntaxError as error:
            if error.msg != "invalid or missing encoding declaration":
                raise
        else:
            raise ValueError(f"unexpected public token stream for {key}")
        suite.append(f'test "tokens-v1 {key}" {{ assert (try token_source({list(raw)})) is .Err(.InvalidUtf8) }}')
    for group, error in ((DEBT, "UnsupportedEncoding"),):
        for key, raw in group.items():
            compile_case(raw)
            suite.append(f'test "tokens-v1 {key}" {{ assert (try source_bytes({list(raw)})) is .Err(.{error}) }}')
    return "\n".join(suite) + "\n", count


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--vm", action="store_true")
    args.add_argument("--mutate", action="store_true")
    opts = args.parse_args()
    oracle.reference()  # enforce isolated, exact, final CPython
    os.chdir(ROOT)
    os.environ.update(runner.environment())
    runner.tools(native=not opts.vm)
    suite, records = generate(opts.mutate)
    debt = len(GAPS) + len(DEBT)
    total = len(CASES) + debt + len(UNAVAILABLE)
    checked = total
    path = ROOT / "src/tokens_generated_tests.blood"
    report = {}
    with path.open("x") as stream:
        try:
            stream.write(suite)
            stream.flush()
            for engine in (("vm",) if opts.vm else ("vm", "native")):
                if opts.mutate:
                    result = subprocess.run([runner.BLOOD, "test", "--engine", engine,
                                             "-k", "tokens-v1 shift", "--json"],
                                            capture_output=True, timeout=120)
                    result_json = json.loads(result.stdout)
                    choice, = result_json["choices"]
                    obs = choice["observation"]
                    if (choice["name"] != "coral.tokens-v1 shift" or obs["engine"] != engine
                            or obs["ran"] != 1 or obs["stop"] != "Failed"
                            or "assertion_failed" not in obs["detail"]
                            or result.returncode != 1 or result_json["executed"] != 1
                            or result_json["failed"] != 1 or result_json["refused"]):
                        raise ValueError(f"mutation escaped or test unavailable: {engine}")
                    report[engine] = {"caught": "shift records[2].exact_type"}
                    print(f"{engine} shift records[2].exact_type mutation caught", file=sys.stderr)
                    continue
                output = runner.output(runner.BLOOD, "test", "--engine", engine,
                                       "-k", "tokens-v1", "--json", timeout=180)
                runner.blood_counts(json.loads(output), engine, expected=checked)
                report[engine] = dict(total=total, matched=checked-debt-len(UNAVAILABLE), records=records,
                                      unavailable=len(UNAVAILABLE),
                                      unsupported=debt, skipped=0, different=0, untested=0)
        finally:
            path.unlink()
    print(json.dumps(report))


if __name__ == "__main__":
    main()
