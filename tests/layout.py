"""Layout v1. Run python3 -I tests/layout.py [--vm] [--mutate] after scanner hookup."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from tokens import HELPER, oracle, runner, VALID

VALID_LAYOUT = {
    "nested": b"if a:\n if b:\n  pass",
    "suite": b"if x:\n pass",
    "continued": VALID["continued"],
    "backslash": b"x = 1 + \\\n 2",
    "comment": b"if a:\n  pass\n # no dedent\n\n\t# tab\n  pass\n# end",
    "tabs": b"if x:\n\tif y:\n\t\tpass\n\tpass\npass",
    "tab-space": b"if x:\n \tpass\n \tpass\n",
    "ff": b"if x:\n   \f pass\n \f pass\n\fpass\n",
    "space-eof": b"if x:\n pass\n  ",
    "crlf": "if é:\r\n  λ = (\r\n  # 🌊\r\n  3)\r\nx".encode(),
    "brackets": b"if a:\n b = [\n{1: (\n 2,\n)},\n ]\n c\n",
    "joins": b"if x:\r\n y = \\\r\n 1 + \\\r\n 2\r\n z",
    "join-comment": b"x\\\n# end",
    "join-blank": b"x\\\n\n",
    "join-leading": b"if x:\n \\\n   pass\n pass",
    "join-zero": b"if x:\n\\\n pass",
    "join-empty-indent": b"if x:\n \\\npass",
    "hash": b"# ) \\\nif a:\n pass # (\\\n",
    "mid-dedent": b"if a:\n if b:\n  if c:\n   pass\n pass\nx",
    "blank": b"   \n\t# foo\r\n  \n",
    "empty": b"",
}
for depth in range(1, 8):
    for unit, label in ((b"\t", "tab"), (b"  ", "spaces")):
        block = b"".join(unit*i + b"if x:\n" for i in range(depth))
        VALID_LAYOUT[f"{label}-{depth}"] = block + unit*depth + b"pass\nx\n"

INVALID = {
    "unindent": (b"if x:\n  pass\n pass", "Unindent"),
    "tabs-equal": (b"if x:\n\tpass\n        pass", "Tabs"),
    "tabs-increase": (b"if x:\n    if y:\n\tpass", "Tabs"),
    "tabs-decrease": (b"if x:\n\tif y:\n\t pass\n        pass", "Tabs"),
    "unmatched": (b")", "Layout"),
    "mismatch": (b"([)]", "Layout"),
    "open": (b"x=(\n 1", "Layout"),
    "slash": (b"x = 1 \\", "Layout"),
    "join-eof": (b"x = 1 \\\n", "Layout"),
    "slash-space": (b"x = 1 \\ \n", "Layout"),
    "bracket-limit": (b"("*201 + b"x" + b")"*201, "Layout"),
    "indent-limit": (b"".join(b" "*i + b"if x:\n" for i in range(100)) + b" "*100 + b"pass", "TooDeep"),
}
CATEGORY = {"Unindent": "IndentationError", "Tabs": "TabError",
            "Layout": "SyntaxError", "TooDeep": "IndentationError"}


def generate(mutate):
    suite = [HELPER, r"""
test "layout-v1 cursor reset" {
    for _ in 0..4 {
        assert (try scan(source_text("if a:\n pass\n (")?)) is .Err(.Layout)
        let s = scan(source_text("if a:\n # b\n pass")?)?
        let c = s.cursor()
        assert c.index == 0
        for _ in 0..4 { c.bump(s) }
        assert s.tokens[c.index].kind == "INDENT"
        for _ in 0..3 { c.bump(s) }
        assert s.tokens[c.index].kind == "DEDENT"
        c.bump(s)
        c.bump(s)
        assert s.tokens[c.index].kind == "ENDMARKER"
        assert scan(source_text("x")?)?.cursor().index == 0
    }
}
"""]
    count = 0
    for key, raw in VALID_LAYOUT.items():
        case = oracle.case(key, raw)
        records = case["tokens"]["records"]
        count += len(records)
        if mutate and key == "nested":
            if records[-2]["type"] != "DEDENT":
                raise ValueError("changed mutation target")
            records[-2]["start"][0] -= 1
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
        suite.append(f'test "layout-v1 {key}" {{ token_check({list(raw)}, {rows}, {list(data)})? }}')
    for key, (raw, error) in INVALID.items():
        case = oracle.case(key, raw)
        if (case["compile"]["error"]["category"] != CATEGORY[error]
                or case["tokens"]["status"] != "skipped"):
            raise ValueError(key)
        suite.append(f'test "layout-v1 {key}" {{ assert (try scan(source_bytes({list(raw)})?)) is .Err(.{error}) }}')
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
    total = len(VALID_LAYOUT) + len(INVALID)
    path = ROOT / "src/layout_generated_tests.blood"
    report = {}
    with path.open("x") as stream:
        try:
            stream.write(suite)
            stream.flush()
            for engine in (("vm",) if opts.vm else ("vm", "native")):
                name = "layout-v1 nested" if opts.mutate else "layout-v1"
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
                    report[engine] = {"caught": "nested final DEDENT start line"}
                else:
                    if proc.returncode:
                        print(proc.stderr.decode(), file=sys.stderr)
                        for choice in result["choices"]:
                            if choice["observation"]["stop"] == "Failed":
                                print(choice, file=sys.stderr)
                        raise ValueError(f"{engine} layout tests failed")
                    runner.blood_counts(result, engine, expected=total+1)
                    report[engine] = dict(total=total, matched=total, records=records,
                                          rejected=len(INVALID), unsupported=0,
                                          skipped=0, different=0, untested=0)
        finally:
            path.unlink()
    print(json.dumps(report))


if __name__ == "__main__":
    main()
