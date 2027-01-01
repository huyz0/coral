"""Replay malformed displays, nested keyword keys and formatted delimiters."""
from itertools import product
import json
from pathlib import Path
import resource
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
from probe import ROOT, digest, observe, oracle, require
from test_parser import build_adapter


def cases():
    forms = ("{q:x%s}", "{v%s}", "{*v%s}", "{**v%s}", "{k:q,y:%s}", "{k:(v)%s}",
             'f"{v%s}"', "{q:obj.attr%s}", "{k:x%s #abc\n}")
    for n, op, form in product((1, 127, 150), ("+", "**", "%", "<<", "@", "|", ",", ":="), forms):
        yield "("*(n-1) + form % op + ")"*(n-1)
    prefixes = ("", "try: pass\n", "1+)\n", "x =\n", 'f"{', "[a for a in ", "# Ω\n"*70, "a = [\n")
    for n, prefix, suffix in product((199, 200, 201, 205), prefixes, ("x", "]", "+", "x"+"}"*201)):
        yield prefix + "{"*n + suffix
    keys = ("not:", "not not:", "not x:", "not #α\n:", "notable:", "await:", "not(1):")
    for n, key in product((1, 63, 64, 125, 126, 127, 128, 129, 140, 191), keys):
        yield "("*n + "{" + key + " 1}" + ")"*n


def check(stage, exe):
    texts = list(cases())
    require(len(texts) == len(set(texts)) == 414 and digest(json.dumps(texts).encode()) ==
            "defff7324dfc2d5adaecf61299d487f03b13ee7037b039baa66a62038a392ad7", "nesting drift")
    checks, rows = [], []
    old = resource.getrlimit(resource.RLIMIT_STACK)
    try:
        for budget in (4, 8):
            resource.setrlimit(resource.RLIMIT_STACK, (budget << 20, old[1]))
            for i, text in enumerate(texts):
                raw = text.encode()
                row, entries, wires = observe(exe, stage/"input.py", "boundary", str(i), "exec", raw)
                require(row["syntax"] == row["diagnostic"] == "match", row)
                require(row["parsed"] == row["compiled"], row)
                expected = "match" if row["parsed"] else "rejected"
                # Three valid keys hit the existing expression depth guard.
                # A null diagnostic does not confer tree credit.
                if i in (378, 381, 385):
                    require(row["parsed"], row)
                    expected = "refused"
                require(row["ast"] == row["code"] == expected, row)
                if row["compiled"]:
                    require(row["tokens"] == "match", row)
                else:
                    engine.cli(row, stage, raw)
                    require(row["file"] == row["command"] == "match", row)
                if budget == 8:
                    checks.append((entries, wires))
                rows.append(row)
    finally:
        resource.setrlimit(resource.RLIMIT_STACK, old)
    require(rows[:414] == rows[414:] and sum(r["parsed"] for r in rows[:414]) == 57, "stack drift")
    return checks


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        checks = check(stage, build_adapter(stage))
    vm = sum(engine.vm(checks[i:i+64], 2) for i in range(0, len(checks), 64))
    require(vm == 828, vm)
    print(json.dumps(dict(inputs=len(checks), stacks=[4, 8], vm=vm, trees=54, refused=3, files=357, commands=357)))


if __name__ == "__main__":
    main()
