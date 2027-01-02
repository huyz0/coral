"""Named-escape scalar lookup, malformed names and Unicode error offsets."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe import ROOT, observe, oracle, require, invoke, tokens
import engine
from test_parser import build_adapter


def cases():
    for name in ("WRONG NAME", "KEYCAP NUMBER SIGN", "SNOWMAN", "snowman", "LF", ""):
        for prefix in ("", "f"):
            for start in ("", "# coding: utf-8\n", "x = "):
                text = start + prefix + r"'\N{" + name + "}'\n"
                yield "exec", text.encode()
    for prefix in ("", "f"):
        for name in ("WRONG NAME", "NOT A NAME", "GREEK SMALL LETTER OMEGA"):
            for leading in ("π", "abc"):
                yield "eval", (prefix + "'" + leading + r"\N{" + name + "}'").encode()


def main():
    oracle.reference()
    checks, counts = [], Counter()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        exe = build_adapter(stage)
        path = stage/"case.py"
        for i, (mode, raw) in enumerate(cases()):
            row, calls, reports = observe(exe, path, "named", str(i), mode, raw)
            outcome = "match" if row["parsed"] else "rejected"
            require(row["ast"] == row["code"] == outcome and
                    row["syntax"] == row["diagnostic"] == "match", row)
            status, records = invoke(exe, path, "records")
            require(status == "ok" and not oracle.difference(tokens(raw), records, "tokens"), row)
            counts[outcome] += 1
            checks.append((calls, reports))
    require(counts == dict(match=22, rejected=26), counts)
    require(engine.vm(checks, 6) == 96, "VM requests")
    print(json.dumps(dict(outcomes=counts, streams=len(checks), native=96, vm=96)))


if __name__ == "__main__":
    main()
