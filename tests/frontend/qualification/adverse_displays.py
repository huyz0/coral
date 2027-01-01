"""Earlier display, generator, argument-order and unpacking diagnostics."""
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
from probe import ROOT, digest, observe, oracle, require
from test_parser import build_adapter


def displays():
    starts = (("[π,δ", "]"), ("{π,δ", "}"), ("(π,δ", ")"), ("f(π,δ", ")"),
              ("f(r=π", ")"), ("f(**π", ")"), ("{π:δ", "}"), ("{**δ", "}"))
    suffixes = (" for π in xs", " for π in xs,", " for π in xs if κ", " for π in xs, z",
                " for π in (xs, z)", " async for λ in y", ",", " ,δ", " ,*δ", " ,**δ",
                " ,β=3", " ,γ:ξ", " ,π:", ",π:*μ", ",π=", " ,π for π in δ")
    for (start, end), suffix, mode in product(starts, suffixes, ("exec", "eval")):
        yield mode, start + suffix + end
    items = ("{π:}", "{π:*δ}", "{**π,ζ}", "{δ, **π}", "{**π,ζ:}", "{δ for γ in ξ,}",
             "{*π for γ in ξ}", "{π:δ for ξ in μ,}", "(a,b for a in x)", "[δ,π for π in x]",
             "f(None=1)", "f(δ=1,ξ)", "f(ζ:=a)", "f(**kw, *args)", "f(k=2 for t in v)",
             "f((π for x in y),z)", "f(*π=2)", "f(a=1, x=)", "f(π=x,π=3)", "(*π)", "(**π)",
             "(*π,)", "[*π]", "*π,")
    for text, mode in product(items, ("exec", "single", "eval", "func_type")):
        yield mode, ("(T)->" if mode == "func_type" else "") + text


def operands():
    # First 426 entries of the 626-row product. The trailing 200
    # assignment contexts are checked in the target inventory.
    tails = ("x for y in z", "x for y in z,", "x for y in z if ok", "x for y in z, a",
             "*q=2", "**q=3", "*", "*,", "*a", "*a, x=4", "*a, #note\n *y", "*a, δ",
             "*a for y in seq", "x if y", "x y", "x == y", "x := 4", "x=3, z", "*a,*b", "**x=")
    calls = ("", "x,", "x=1,", "**d,", "*a,", "x,**d,", "**d,**b,", "*a,k=3,")
    keywords = ("True=1", "None=", "x=", "x=3 for a in b", "x+1 =3", "x.a=4", "x=4=5")
    for head, tail in product(calls, keywords+tails):
        yield "exec", "f(" + head + tail + ")"
    braces = ("", "x,", "x:1,", "**d,", "*a,", "x:1,**d,", "**d,**b,")
    pairs = ("True=1", "None=", "x:", "x:*", "x:*v", "x:*a,ζ:1", "x:3 for a in b",
             "x+1 :3", "x.a:4", "x:4:5")
    for head, tail in product(braces, pairs+tails):
        yield "exec", "{" + head + tail + "}"


def cases():
    for generate, count, fingerprint in (
        (displays, 352, "c35f28b8a8707570650fb2e55640249e0e703be85cf819f70a90e740534cc3e5"),
        (operands, 426, "aa1cd1d6102a266cce87c810f0a582e46bffe8ea7ff894f3fa0fade9bc2f317b"),
    ):
        items = list(generate())
        require(len(items) == count and digest(json.dumps(items).encode()) == fingerprint, generate.__name__)
        yield from items


def check(stage, exe):
    checks = []
    path = stage/"display.py"
    for i, (mode, text) in enumerate(cases()):
        row, entries, wires = observe(exe, path, "boundary", str(i), mode, text.encode())
        require(row["syntax"] == row.get("diagnostic", "match") == "match", row)
        expected = "match" if row["parsed"] else "rejected"
        require(row["ast"] == row.get("code", expected) == expected, row)
        if row["compiled"] or (mode == "func_type" and row["parsed"]):
            require(row["tokens"] == "match", row)
        checks.append((entries, wires))
    for head, tail in product(("arr[index[k] = (v, call(k))", "[k = v", "(k = v"), (" w", "\n w")):
        raw = (head + tail).encode()
        row, entries, wires = observe(exe, path, "boundary", head, "exec", raw)
        require(row["syntax"] == row["diagnostic"] == "match" and not row["parsed"], row)
        checks.append((entries, wires))
    return checks


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        checks = check(stage, build_adapter(stage))
    vm = sum(engine.vm(batch, 8) for batch in (checks[:352], checks[352:778]))
    require(vm == 1532, vm)
    require(engine.vm(checks[778:], 4) == 12, "open assignment controls")
    print(json.dumps(dict(displays=352, operands=426, vm=vm, open_assignment=12)))


if __name__ == "__main__":
    main()
