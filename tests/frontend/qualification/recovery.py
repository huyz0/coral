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


def check(stage, exe, generate=inputs, label="completed"):
    rows, cases = [], []
    for i, (mode, raw, valid) in enumerate(generate()):
        row, requests, wires = observe(exe, stage/"input.py", "boundary", f"{label}-{i}", mode, raw)
        require(row["parsed"] is valid, row["key"])
        engine.cli(row, stage, raw)
        for lane in ("ast", "code", "syntax", "diagnostic", "file", "command", "tokens"):
            if lane in row:
                expected = "rejected" if not valid and lane in ("ast", "code") else "match"
                require(row[lane] == expected, (mode, raw, lane, row[lane]))
        rows.append(row)
        cases.append((requests, wires))
    return rows, cases


def braces():
    for mode in ("exec", "single", "eval", "func_type"):
        prefix = "(A)->" if mode == "func_type" else ""
        for opening, body, quote in (("f'", "", "'"), ('Fr"', "π{{", '"'),
                                     ("f'", "{x}", "'"), ("f'", "{x:{width}}", "'"),
                                     ("f'''", "first\r\nβ", "'''"), ("f'", '{f"{x}"}', "'")):
            for count in range(1, 5):
                text = prefix + opening + body + "}" * count + quote
                yield mode, text.encode(), count % 2 == 0
        for text in ("f'{f\"a}\"}'", "f'{x!r}}'", "f'{} }'", "f'{x!q}}'", "f'}", "f'}' + ("):
            yield mode, (prefix + text).encode(), False
    for left in ("print(73)\n", "x =\n", "if x\n", "if x:\n", 'f"{}" + '):
        for end in (b"", b"\r\n", b"\n#\xff", b" #\xff"):
            yield "exec", left.encode() + b"f'}'" + end, False
    for source in ("# coding: utf-8\nf'{x!q}}'", "f'{} }'", "f'π}'"):
        yield "exec", source.encode() + b"\n#\xff", False


def malformed_prefixes():
    # Bad bytes in a prior literal precede both a malformed replacement
    # field and its trailing unpaired brace. File loaders can reject even
    # earlier than compile(bytes). These bytes have no command form.
    for mode in ("exec", "single", "eval"):
        for token in (b"'?'", b'"a?b"', b"r'?'", b"'''?'''"):
            for bad in (b"\xff", b"\xc3", b"\xe2\x82"):
                for newline in (b"\n", b"\r\n"):
                    for field in (b'f"{x!d}}"', b'f"{} }"'):
                        yield mode, token.replace(b"?", bad) + newline + field, False
