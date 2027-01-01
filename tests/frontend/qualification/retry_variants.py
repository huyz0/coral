"""Replay frozen reduction variants and nearby controls without executing their bytes."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe import HERE, NAME, ROOT, compare_issue, digest, invoke, oracle, reference, require
from reduced_retries import reduced
from test_parser import build_adapter


def reductions():
    samples = {digest(raw): raw for _, _, _, raw, _ in reduced()}
    return [samples[json.loads(row)["after"]] for row in (HERE/"reductions.jsonl").read_text().splitlines()]


def variants(inputs):
    prefixes = (b"# held\n", b"pass\n", b"if False:\n pass\n", "# β\r\n".encode())
    suffixes = (b"", b"\n)\n", b"\nx = (\n", b"\nprint(0)\n", b"\n#no newline")
    expanded = {25, 29, 38, 39, 43, 48, 49, 64, 69, 71, 77, 83, 87, 89}
    seen = set()
    for i, raw in enumerate(inputs):
        if raw in seen:
            continue
        seen.add(raw)
        if i in expanded:
            for prefix, suffix in product(prefixes, suffixes):
                yield "variant", "exec", prefix+raw+suffix
        else:
            yield "variant", "exec", b"\n#h\n"+raw
    terms = ("(:", "[:", "(:x)", 't f"{:', "(α y)", "f(β=1,b)", "f(a=1 z=2)", "{q:α,B S}",
             "(a=b)", "f(x a)", "{1: 2,3 z}", 'def f(x, """', "g(f=1,2,3)")
    for mode, start, term, end in product(("exec", "eval", "single"), ("", "x = ", "key():", "if q: "),
                                          terms, ("", "# random", "(\n")):
        yield "control", mode, (start+term+"\n"+end).encode()


def boundaries(inputs):
    starts = ("try: pass\n", "try:\r\n\tpass\r\n", "try: pass\n# skip\n", "if p:\n try: pass\n ")
    ends = ("f([", "α = {", "x = (\n", "except (", "finally: g(", "else: (", "@deco(", "yield q", "pass")
    for start, end, suffix in product(starts, ends, (b"", b"\n#\xe2")):
        yield "try", "exec", (start+end).encode()+suffix
    roots = ("raise X", "with x: pass", "try: x", "async for q in r: pass", "del z", "type T = X",
             "match y:", "yield from x", "def f(", "await foo", "x := y", "(a := b)", "a = b",
             "a; b", "class Y: pass", "if x else y", "q if p", "q if p else", "a if b if c",
             "(a if b)", "a if (b if c) else z", "[q if p]", "(lambda: q if p)", "f(q if p, r)",
             "foo if lambda: b", "α if β # hi", "x if y\nelse z", "[a for a in b if c]")
    for text, mode in product(roots, ("eval", "exec", "single")):
        yield "root", mode, (text+"\n").encode()
    nul = (b"\0", b"print(88)\n\0x", b"x=\0\n", b"#x\0\r\n", b'x="\0"', b"# coding: latin-1\n#\xff\0",
           b"\xef\xbb\xbfpass\0", b"\xff\0", b"x=)\n#\0", b"\0\0", b"# coding:no-such\n\0", b"\0\xff")
    for raw, mode in product(nul, ("exec", "eval", "single", "func_type")):
        yield "nul", mode, raw
    for n in (2, 63, 64, 65, 126, 127, 128, 129, 171, 200, 201):
        for left, term, right in (("(", "x if p", ")"), ("f(", "z=", ")"), ("{q:", "v+", "}"),
                                  ("[", "x y", "]"), ("(", "pass", ")"), ("g(", "α if β", ")")):
            yield "nested", "exec", (left*n+term+right*n).encode()
    for raw in inputs[::4]:
        yield "reduced", "exec", b"\n"+raw


def cases():
    inputs = reductions()
    for generate, count, expected in (
            (variants, 830, "a3bda3f4062783387f39ff05dc199ed19087295c0ff79e369423ff4da0f81cb1"),
            (boundaries, 296, "601ebd472e951cfe9dbc7759e1e00236e3d3654eae37147e96c95ff8cc815b7f")):
        rows = list(generate(inputs))
        index = [(g, m, digest(raw)) for g, m, raw in rows]
        require(len(rows) == count and digest(json.dumps(index).encode()) == expected, generate.__name__)
        for i, (group, mode, raw) in enumerate(rows):
            yield i, group, mode, raw


def check(stage, exe):
    counts = Counter()
    path = stage/"input.py"
    for i, group, mode, raw in cases():
        path.write_bytes(raw)
        for lane, mask in (("syntax", 1024), ("diagnostic", 0)):
            if mode == "func_type" and not mask:
                continue
            try:
                _, expected, _ = reference(raw, mode, mask)
            except MemoryError:
                # Preserve, but never credit, the two historical oracle failures.
                require(group == "nested" and i in (260, 261), (group, i, lane))
                counts[lane+"Unavailable"] += 1
                continue
            status, wire = invoke(exe, path, lane, NAME, mode)
            actual = json.loads(wire, object_pairs_hook=oracle.unique) if status == "ok" else None
            require(compare_issue(expected, status, actual) == "match", (group, i, lane, expected, actual))
            counts[lane] += 1
    return counts


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        counts = check(stage, build_adapter(stage))
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
