"""Completed invalid productions and neighboring scanner boundaries."""
from probe import observe, require
import engine


def inputs():
    for mode in ("exec", "eval", "single", "func_type"):
        prefix = "(A)->" if mode == "func_type" else ""
        for opening, close, valid in (("f(k=1,", ")", "*xs"), ("f(**d,", ")", "x=2"),
                                      ("{k:1,", "}", "x:2"), ("{**d,", "}", "**more")):
            for item in ("π", " (x + y),", "\n f(δ)", valid):
                yield mode, (prefix + opening + item + close).encode(), item == valid
        for text in ("a{", "a:=[", "x(a=b,c,d=[", "v(w=3,y for y in z[", "f(k=1,x[y for i",
                     "f(k=1,x[Σ async for x in t if h[", "f(k=1,x[x if b else v for a[0]",
                     "f(k=1,x[Σ for a in s if f(x) + x if a"):
            yield mode, (prefix + text).encode(), False
    for text in ("print(73)\nf(k=1,π, *a, y=3)", "print(73)\n{**d, ('key')}",
                 "class C(k=1, B): pass", "{1:2, a b}", "{x:y, k # key\n}",
                 "{a:b,(π+\n              δ)}", "f(k=1,x[Σ for x,y\r\n# ok\n]"):
        yield "exec", text.encode(), False
    yield "exec", b"f(k=1,x[x for i in \n#\xff", False


def check(stage, exe):
    rows, cases = [], []
    for i, (mode, raw, valid) in enumerate(inputs()):
        row, requests, wires = observe(exe, stage/"input.py", "boundary", f"completed-{i}", mode, raw)
        require(row["parsed"] is valid, row["key"])
        engine.cli(row, stage, raw)
        for lane in ("ast", "code", "syntax", "diagnostic", "file", "command", "tokens"):
            if lane in row:
                expected = "rejected" if not valid and lane in ("ast", "code") else "match"
                require(row[lane] == expected, (mode, raw, lane, row[lane]))
        rows.append(row)
        cases.append((requests, wires))
    return rows, cases
