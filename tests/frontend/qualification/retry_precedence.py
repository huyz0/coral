"""Competing scan and grammar failures, including real handler lookahead."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
from probe import ROOT, compare_issue, digest, inventory, observe, oracle, reference, require
from test_parser import build_adapter


def fixtures():
    for group, key, mode, raw, _ in inventory(False):
        # Carry every originally affected row, including the repeated
        # root/boundary bytes. The frozen corpus counts them separately.
        if group == "root" and key in {"root-4-eval", "root-5-eval", "root-7-exec",
                                       "root-7-single", "root-7-eval", "root-8-exec", "root-8-single"}:
            yield group, key, mode, raw
        if group in ("boundary", "direct") and (b"x=(" in raw or "π = (".encode() in raw):
            # Include the closed-group and incremental utf8 decoder controls.
            yield group, key, mode, raw
    for mode in ("exec", "single"):
        for i, src in enumerate((
            "try: work()\n# trivia\nfoo(",
            "try:\n work()\n# trivia\nπ = [",
            "if ok:\n try: work()\nother(",
            "try: work()\nexcept (E,",
            "try:\n work()\nfinally: cleanup(",
            "try:\n work()\n more(",
            "try: work()\nexcept E: pass\n",
            "try:\n work()\nfinally: cleanup()\n",
        )):
            yield "handler", f"handler-{mode}-{i}", mode, src.encode()
    for mode in ("exec", "single", "eval"):
        for i, src in enumerate(("x if y:", "δ if (β) # tail\n", "f(x if ok)", "x if y else z")):
            yield "conditional", f"conditional-{mode}-{i}", mode, src.encode()
    for mode in ("eval", "exec"):
        for i, src in enumerate(("if ok:\n  y\n z\n", "π = x+\\ \n", "x + \\ \n", "v = f(")):
            yield "layout", f"layout-{mode}-{i}", mode, src.encode()


def check(stage, exe):
    checks, rows = [], []
    path = stage / "input.py"
    cases = list(fixtures())
    index = [(g, k, m, digest(b)) for g, k, m, b in cases]
    require(digest(json.dumps(index).encode()) ==
            "12ba5dba098f1bb9724fd29662f3df314d1fa682687df47363252a1ae4ba90b1", "fixture drift")
    require(Counter(g for g, *_ in cases) == dict(boundary=48, handler=16, conditional=12,
                                                 direct=8, layout=8, root=7), "case counts")
    for group, key, mode, raw in cases:
        row, requests, wires = observe(exe, path, "boundary", key, mode, raw)
        require(row["parsed"] == row["compiled"], row)
        expected = "match" if row["parsed"] else "rejected"
        require(row["ast"] == row["code"] == expected, row)
        require(row["syntax"] == row["diagnostic"] == "match", row)
        if row["compiled"]:
            require(group in {"conditional", "handler"} and row["tokens"] == "match", row)
        else:
            for mask, wire in zip((1024, 0), wires, strict=True):
                _, error, _ = reference(raw, mode, mask)
                actual = json.loads(wire, object_pairs_hook=oracle.unique)
                for mutation in ({"msg": "changed"}, {"offset": error["offset"] + 1}):
                    require(compare_issue(error | mutation, "ok", actual) != "match", key)
            if mode == "exec":
                engine.cli(row, stage, raw)
                require(row["file"] == row.get("command", "match") == "match", row)
        rows.append(row)
        checks.append((requests, wires))
    return checks, rows


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        stage = Path(folder)
        checks, rows = check(stage, build_adapter(stage))
    vm = engine.vm(checks, 6)
    counts = dict(inputs=len(rows), vm=vm, file=sum("file" in r for r in rows),
                  command=sum("command" in r for r in rows), accepted=sum(r["compiled"] for r in rows))
    require(counts == dict(inputs=99, vm=198, file=71, command=51, accepted=7), counts)
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
