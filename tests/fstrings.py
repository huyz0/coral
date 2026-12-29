"""F-string v1. Run python3 -I tests/fstrings.py [--vm] [--mutate]."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from tokens import HELPER, oracle, runner

VALID = {
    "normalized": "f'{é=!ſ:>{w!ｒ}}{a!𝕒}'".encode(),
    "spec-continuation": bytes.fromhex("66227b613a7b627d7b7b5c0a7d22"),
    "nested": b'f"{{{x!r:>{w}}}}"',
    "debug": b'f"{x=}"',
    "debug-space": b'f"{ x + 2 = !s:>8}"',
    "debug-comment": b'f"{ x # note\n + y = !r}"',
    "reuse": b'f"{data["key"]}"',
    "recursive": b'f"{f"{x!r}"}"',
    "comments": b'f"{(x # } : !\n + 1) # end\n}"',
    "suite": 'if x:\r\n  y = (f"""a\r\nb{K # 🌊\r\n +1}\r\nc""")\r\nz'.encode(),
    "triple": b'f"""\n{x}\n"""\n',
    "empty": b'f""',
    "literal": b'F"text # () [ ]"',
    "braces": 'f"é{{あ}}𐐀{{}}!"'.encode(),
    "adjacent": b'f"{x}" "hi" f"{y}"',
    "mapping": b'f"{ {a:b, c:d}[a] }"',
    "set": b'f"{ {x for x in y} }"',
    "slice": b'f"{a[1:2:3]!a}"',
    "compare": b'f"{x!=y} {x==y} {x>=y} {x<=y}"',
    "call": b'f"{func(x=1, y=2)=}"',
    "walrus": b'f"{(x:=10)}{x:=10}"',
    "lambda": b'f"{(lambda a: a)(3)}"',
    "spec": b'f"{x:{width}.{precision}f}"',
    "spec-tail": b'f"{x:{w}{{y}}}"',
    "spec-nl": b'f"{x:\n# end\n}"',
    "spec-crlf": b'f"{x:>\r\n }"',
    "spec-fields": b'f"{x:{a}{b}}"',
    "spec-depth": b'f"{x:{y:{z}}}"',
    "spec-dict": b'f"{x:{{}}}"',
    "spec-lines": b'f"""{x:>\n3}"""',
    "conversion-space": b'f"{x!r }"',
    "escaped": br'f"abc\"xyz{a}"',
    "name": br'f"a\N{SPACE}b{x}"',
    "raw": br'rF"\N{SPACE}\{x}"',
    "join": b'f"{a + \\\n b}"',
    "latin": b'# coding: latin-1\nf"\xe9{\xe9}"',
    "multi-string": b'f"{"""a\nb"""}"',
}
for i, conv in enumerate(("", "!a", "!r", "!s")):
    for j, spec in enumerate(("", ":", ":03", ":>{w}", ":{w}.{p}")):
        VALID[f"format-{i}-{j}"] = ('Fr"pre{value' + conv + spec + '}post"').encode()

INVALID = {
    "empty-field": (b'f"{}"', "Literal"),
    "spaces": (b'f"{  }"', "Literal"),
    "comment-only": (b'f"{ # x\n}"', "Literal"),
    "empty-debug": (b'f"{=}"', "Literal"),
    "empty-conversion": (b'f"{!s}"', "Literal"),
    "empty-spec": (b'f"{:x}"', "Literal"),
    "close": (b'f"}"', "Literal"),
    "open": (b'f"{"', "Literal"),
    "unclosed": (b'f"{x', "Layout"),
    "bad-triple": (b'f"""a', "Literal"),
    "mismatch": (b'f"{[)}"', "Layout"),
    "bad-conversion": (b'f"{x!q}"', "Literal"),
    "missing": (b'f"{x!}"', "Literal"),
    "long": (b'f"{x!rs}"', "Literal"),
    "space": (b'f"{x! r}"', "Literal"),
    "repeat": (b'f"{x!r!r}"', "Literal"),
    "debug-tail": (b'f"{x=foo}"', "Literal"),
    "bad-inner": (b'f"{x:{}}"', "Literal"),
    "deep": (b'f"{x:{y:{z:{w}}}}"', "TooDeep"),
    "strings": (b'f"{'*150 + b'x' + b'}"'*150, "TooDeep"),
}
# A source-reader limit, kept separate from valid record matches.
GAPS = {"bare-cr": b'f"{x}"\ry'}


def generate(mutate):
    suite = [HELPER]
    count = 0
    for key, raw in VALID.items():
        case = oracle.case(key, raw)
        records = case["tokens"]["records"]
        count += len(records)
        if mutate and key == "nested":
            if records[2]["text"] != "{" or records[2]["type"] != "FSTRING_MIDDLE":
                raise ValueError("changed mutation target")
            records[2]["end"][1] += 1
        rows, data = [], bytearray()
        for t in records:
            rows.extend(t["start"] + t["end"])
            for field in ("type", "exact_type", "text", "line"):
                data.extend(t[field].encode())
                rows.append(len(data))
            name = t["type"] == "NAME"
            if name:
                data.extend(unicodedata.normalize("NFKC", t["text"]).encode())
            rows.extend((int(name), len(data)))
        suite.append(f'test "fstrings-v1 {key}" {{ token_check({list(raw)}, {rows}, {list(data)})? }}')
    for key, (raw, error) in INVALID.items():
        case = oracle.case(key, raw)
        if (case["compile"]["error"]["category"] != "SyntaxError"
                or case["tokens"]["status"] != "skipped"):
            raise ValueError(key)
        suite.append(f'test "fstrings-v1 {key}" {{ assert (try scan(source_bytes({list(raw)})?)) is .Err(.{error}) }}')
    for key, raw in GAPS.items():
        if oracle.case(key, raw)["compile"]["status"] != "accepted":
            raise ValueError(key)
        suite.append(f'test "fstrings-v1 {key}" {{ assert (try scan(source_bytes({list(raw)})?)) is .Err(.BareCR) }}')
    return "\n".join(suite) + "\n", count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vm", action="store_true")
    parser.add_argument("--mutate", action="store_true")
    opts = parser.parse_args()
    oracle.reference()
    os.chdir(ROOT)
    os.environ.update(runner.environment())
    runner.tools(native=not opts.vm)
    suite, records = generate(opts.mutate)
    total = len(VALID) + len(INVALID) + len(GAPS)
    path = ROOT / "src/fstrings_generated_tests.blood"
    report = {}
    with path.open("x") as stream:
        try:
            stream.write(suite)
            stream.flush()
            for engine in (("vm",) if opts.vm else ("vm", "native")):
                name = "fstrings-v1 nested" if opts.mutate else "fstrings-v1"
                proc = subprocess.run([runner.BLOOD, "test", "--engine", engine, "-k", name, "--json"],
                                      capture_output=True, timeout=180)
                result = json.loads(proc.stdout)
                if opts.mutate:
                    choice, = result["choices"]
                    obs = choice["observation"]
                    if (choice["name"] != "coral." + name or obs["engine"] != engine
                            or obs["ran"] != 1 or obs["stop"] != "Failed"
                            or "assertion_failed" not in obs["detail"] or proc.returncode != 1
                            or result["executed"] != 1 or result["failed"] != 1 or result["refused"]):
                        raise ValueError(f"mutation escaped or test unavailable: {engine}")
                    report[engine] = {"caught": "nested escaped brace end column"}
                else:
                    if proc.returncode:
                        print(result["refusals"], file=sys.stderr)
                        print(proc.stderr.decode(), file=sys.stderr)
                        for choice in result["choices"]:
                            if choice["observation"]["stop"] == "Failed":
                                print(choice, file=sys.stderr)
                        raise ValueError(f"{engine} fstrings tests failed")
                    runner.blood_counts(result, engine, expected=total)
                    report[engine] = dict(total=total, matched=total-len(GAPS), records=records,
                                          rejected=len(INVALID), unsupported=len(GAPS),
                                          skipped=0, different=0, untested=0)
        finally:
            path.unlink()
    print(json.dumps(report))


if __name__ == "__main__":
    main()
