"""Keep historical exclusions intact and measure deep invalid-rule retries separately."""
import json
from collections import Counter
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prefix_depth import ROOT, build_adapter, oracle, require, wire
from probe import NAME, compare_issue, reference
from retry_variants import boundaries


def samples():
    # The final reduction suffix in boundaries() follows every nested input.
    for i, (kind, mode, raw) in enumerate(boundaries([])):
        if i in (260, 261):
            require(kind == "nested" and mode == "exec", i)
            yield "historical", mode, raw
    for mode in ("exec", "eval", "single"):
        for n in (192, 193, 194, 196, 197, 199, 200, 201):
            for lists, term in ((n, "a b"), (0, "v+"), (n//2, "q *")):
                left = "["*lists + "{key:"*(n-lists)
                right = "}"*(n-lists) + "]"*lists
                for inner in (term, "item"):
                    yield "neighbors", mode, (left+inner+right).encode()


def check(exe, path, stack):
    counts = Counter()
    for group, mode, raw in samples():
        path.write_bytes(raw)
        for mask in (1024, 0):
            sample = "accepted"
            try:
                _, expected, _ = reference(raw, mode, mask)
                if expected is not None:
                    sample = "syntax"
            except MemoryError as exc:
                sample = "memory"
                expected = dict(stage="resource", category=type(exc).__name__, msg=str(exc),
                                args=list(exc.args), status="rejected")
            if group == "historical":
                require(sample == "memory", "historical oracle drift")
            lane = "syntax" if mask else "diagnostic"
            actual = wire([exe, path, lane, NAME, mode], stack)
            key = (group, mode, mask, len(raw))
            if sample == "memory":
                require(actual == expected, (key, actual))
                require(wire([exe, path, "frontend", mode, "12", str(mask)], stack) == expected, key)
            else:
                require(compare_issue(expected, "ok", actual) == "match", (key, actual))
                if sample == "accepted":
                    require(wire([exe, path, "frontend", mode, "12", str(mask)], stack)["valid"], key)
            counts[group+"-"+sample] += 1
    require(counts["historical-memory"] == 4 and sum(counts.values()) == 292, counts)
    return counts


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        exe = build_adapter(stage)
        print(json.dumps({s: check(exe, stage/"display.py", s) for s in (4, 8)}))
