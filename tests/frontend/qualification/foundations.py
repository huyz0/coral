"""Revisit the M0 parser inputs and every earlier generic syntax refusal."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
import mode_diagnostics
from probe import ROOT, observe, oracle, reference, require
import test_expressions
import test_parser
import test_statements


def cases():
    base = {f"m0-{i}": s.encode() for i, s in enumerate(test_parser.cases())}
    for key, raw in (base | test_parser.POSITIVE | test_parser.FILE_ONLY | test_parser.LIMIT |
                     test_parser.DEFERRED | test_parser.INVALID).items():
        yield "parser", key, "exec", raw, 0, key not in test_parser.INVALID
    for i, item in enumerate(dict(test_expressions.inventory())["invalid"]):
        key, text = item if isinstance(item, tuple) else (str(i), item)
        yield "eval", key, "eval", text.encode(), 0, False
    for cookie in ("unknown-encoding", "hz", "base64", "utf-7"):
        for mode in ("exec", "eval"):
            yield "nul", cookie, mode, f"# coding:{cookie}\n\0".encode(), 0, False
    for prefix in ("f", "rf"):
        for bad in ("1e", "1e+", "1__2", "01", "0xZZ", "1ex", "0x", "2jj", "1a"):
            raw = (prefix + '"{' + bad + '}"\n').encode()
            yield "numeric", prefix+bad, "exec", raw, 0, False
    for group, inputs in (("simple", test_statements.simple_cases), ("compound", test_statements.compounds),
                          ("definition", test_statements.definitions), ("import", test_statements.imports),
                          ("pattern", test_statements.patterns)):
        for key, mode, text, _, *initial in inputs():
            flags = initial[0] if initial else 0
            raw = text.encode()
            if reference(raw, mode, flags | 1024)[0] is None:
                yield group, key, mode, raw, flags, False


def check(stage, exe):
    counts, batch, flagged = Counter(), [], []
    for group, key, mode, raw, flags, valid in cases():
        counts[group] += 1
        if flags:
            for lane, mask in (("ast", 1024), ("code", 0)):
                flagged.append((lane, key, raw.decode(), mode, None, flags | mask))
            continue
        row, requests, wires = observe(exe, stage/"case.py", group, key, mode, raw)
        require(row["parsed"] == row["compiled"] == valid, row)
        require(row["ast"] == row["code"] == ("match" if valid else "rejected"), row)
        require(row["syntax"] == row["diagnostic"] == "match", row)
        counts["trees" if valid else "refusals"] += 1
        batch.append((requests, wires))
    require(counts == dict(parser=143, eval=176, simple=104, compound=111, definition=83,
                           **{"import": 92}, pattern=106, numeric=18, nul=8, trees=135, refusals=697), counts)
    require(len(flagged) == 18, len(flagged))
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        folder = Path(tmp)
        adapter = mode_diagnostics.native(folder)
        rows = [mode_diagnostics.check(adapter, folder/"case.py", row) for row in flagged]
        require(all(isinstance(json.loads(row[-1]), dict) for row in rows), "flagged refusals")
        mode_diagnostics.vm(rows, width=9)
    counts["flagged"] = len(flagged)//2
    counts["vm"] = len(rows) + sum(engine.vm(batch[i:i+80], 8) for i in range(0, len(batch), 80))
    require(counts["vm"] == 1682, counts)
    return counts


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        print(json.dumps(check(stage, test_parser.build_adapter(stage))))
