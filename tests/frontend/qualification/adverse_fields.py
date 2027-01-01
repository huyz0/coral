"""Replay the earlier field and shadow syntax inventories independently."""
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deep_debug
import engine
from probe import NAME, ROOT, compare_issue, digest, invoke, observe, oracle, reference, require
from test_parser import build_adapter


def fields():
    bodies = ("", " ", "=", "!r", ":x", "!", "!s", "!p", "!π", "!5", "!β:4", "!ss", "a", "x y",
              "x+", "x=foo", "x==", "x!", "x!!", "x!=", "x!=y", "x!r", "x!s", "x!a", "x!ζ",
              "x!3", "x!+", "x! r", "x !r", "x!r q", "x!r=", "x!r:", "x!r:f", "x!r!s", "x=",
              "x= :4", "x=!r", "x= !u", "x:", "x:{w}", "x:{!s}", "x:{y!k}", "x:{y:{z}}",
              "x:{", "x:}", "x::", "x!r::", "lambda q:q", "(lambda q:q)", "lambda:2", "1,",
              "**a", "*x", "a if b", "a if b else c", "x\n", "x # foo\n")
    for prefix, quote, body in product(("f", "fr"), ("'", '"""'), bodies):
        yield "exec", prefix + quote + "α{" + body + "}" + quote
    ends = ("A{", "{!", "{=", "{x", "{x=", "{x!", "{x!r", "{x:", "{x!v", "{x:y", "{x:{a}",
            "{x:{a!b", "{(x}", "{{", "{{{", "}", "}}", "{x+", "{x!=", "{x!==", "{x x",
            "{x= x", "{=x}", "{x!s q", "{x!s x}", "{x!s=}")
    for start, end in product(("f'", "f'''", 'f"'), ends):
        for suffix in ("", start[1:]):
            yield "eval", start + end + suffix


def shadow():
    heads = ("v", "v=", "v!a", "v=!s", "(x,y)", "(yield x)", "r[0]", "v!r")
    tails = ("", "!", "!w", "!r=", "::", "!r:", " :{v}", "!s:{", ">", "!s>", "!r\n",
             " :\n", "!s# x\n", "!r:{{}}", ":\nX", ":{x!s}")
    for head, tail, close in product(heads, tails, ("}'", "'", "}' +")):
        yield "exec", "f'{" + head + tail + close
    for text in ("f(x=π for π in xs)", "f(x=π for π in xs, arg)", "f(**k, x=a for a in t)",
                 "f(x, y=z for z in v)", "f(x=(i for i in seq))", "f(x=y for y in a if b)",
                 "f(k=x for x in missing, **kw)", "if a:\n", "def f():\n", "with x:\n",
                 "if a:\n#hi\npass", "match x:\n case A(x=p,z): pass"):
        yield "exec", text


def inputs():
    for generate, count, fingerprint in (
        (fields, 384, "62b5ac00f50ce464cc1cfdeb5510c2765ea200ed96488ec9658afb39e737517d"),
        (shadow, 393, "d46d448c81ac249ba55eb4aa333b70e81b5a5d49eedc29709f33474ae6753871"),
    ):
        cases = list(dict.fromkeys(generate()))
        require(len(cases) == count and digest(json.dumps(cases).encode()) == fingerprint, generate.__name__)
        yield from cases


def check(stage, exe):
    checks, rows = [], []
    for i, (mode, text) in enumerate(inputs()):
        raw = text.encode()
        row, entries, wires = observe(exe, stage/"input.py", "boundary", str(i), mode, raw)
        require(row["syntax"] == row["diagnostic"] == "match", row)
        require(row["ast"] == row["code"] == ("match" if row["parsed"] else "rejected"), row)
        if row["compiled"]:
            require(row["tokens"] == "match", row)
        elif mode == "exec":
            engine.cli(row, stage, raw)
            require(row["file"] == row["command"] == "match", row)
        rows.append(row)
        checks.append((entries, wires))
    totals = dict(inputs=len(rows), parsed=sum(r["parsed"] for r in rows),
                  compiled=sum(r["compiled"] for r in rows), files=sum("file" in r for r in rows),
                  commands=sum("command" in r for r in rows))
    require(totals == dict(inputs=777, parsed=155, compiled=142, files=485, commands=485), totals)
    return checks, totals


def competing(stage, exe):
    # Resuming after a missing conversion drops the bang from the token
    # prefix. A later close must not create a spurious debug ValueError.
    checks = []
    for i, (suffix, tail) in enumerate(product(("!", "!r"), ("", r"\N{SNOWMAN}"))):
        raw = ("(1, f'{x:{y:{k=" + suffix + "}}}" + tail + "'\n").encode()
        path = stage/"debug.py"
        path.write_bytes(raw)
        entries, wires = [], []
        for lane, mask in (("syntax", 1024), ("diagnostic", 0)):
            try:
                compile(raw, NAME, "exec", mask, dont_inherit=True)
            except SyntaxError:
                want = reference(raw, "exec", mask)[1]
                require(suffix == "!" and want["msg"] == "f-string: missing conversion character", raw)
            except ValueError:
                require(suffix == "!r", raw)
                want = deep_debug.expected(raw, "exec", mask)
            else:
                raise ValueError(raw)
            status, wire = invoke(exe, path, lane, NAME, "exec")
            require(status == "ok", (i, lane))
            require(compare_issue(want, status, json.loads(wire, object_pairs_hook=oracle.unique)) == "match", raw)
            entries.append((raw, "exec", 12, mask, False, False, 0))
            wires.append(wire)
        checks.append((entries, wires))
    # A closed field inside an open display has already validated
    # the conversion, independently of the surrounding delimiter.
    for prefix in ("({", "{a:"):
        raw = (prefix + 'f"{q!z}"').encode()
        row, entries, wires = observe(exe, stage/"input.py", "boundary", prefix, "exec", raw)
        require(row["syntax"] == row["diagnostic"] == "match" and not row["parsed"], row)
        checks.append((entries, wires))
    for tail in ("123 ", "+", "var\n# end", "\n# end"):
        raw = ('f"{value!' + tail).encode()
        row, entries, wires = observe(exe, stage/"input.py", "boundary", tail, "exec", raw)
        require(row["syntax"] == row["diagnostic"] == "match" and not row["parsed"], row)
        checks.append((entries, wires))
    return checks


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        exe = build_adapter(stage)
        checks, totals = check(stage, exe)
        more = competing(stage, exe)
    vm = sum(engine.vm(batch, 8) for batch in (checks[:384], checks[384:]))
    require(vm == 1554, vm)
    require(engine.vm(more, 4) == 20, "missing conversion controls")
    print(json.dumps(dict(vm=vm, competing=20, **totals)))


if __name__ == "__main__":
    main()
