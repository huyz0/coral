"""Native, parse-only eval inventory. Run with python3 -I."""
import copy
import json
from pathlib import Path
import random
import sys
import tempfile
import warnings

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_parser import ROOT, FAILURE, build_adapter, cases, compare, expand, oracle, run

M0 = [line for source in cases() for line in source.splitlines() if line]
ATOMS = [
    *(sep.join("0" * n) for n in (4300, 4301) for sep in ("", "_")),
    *(sep.join("1" * 4300) for sep in ("", "_")),
    "x", "match", "case", "type", "K", "ｉｆ", "None", "True", "False", "...",
    "0_0", "0x_FF", "0o17", "0b101", "1_234", "1" * 100, ".5e-2", "2j", "1.5E4J",
    "u'🦀'", "U'X'", r"b'\xff'", r"r'\n'", r"'\u00e9'", "'''a\r\nb'''",
    "()", "(x)", "(x,)", "x,", "a,b,c", "(*x,)", "[]", "[x,y,]", "[*x,1,*y]",
    "{}", "{x}", "{x,*y,}", "{**a,b:c,**d}", "{x:1,x:2}", "((a+b)*c).K",
    "f()", "f(x,)", "f(x,*xs,y,k=1,*ys,**d,t=2,**e)", "f(a # ok\r\n = 1)",
    "(é).x(é,K=(y))[::2].z", "x[:]", "x[::]", "x[1:]", "x[:b]", "x[a::c]",
    "x[a:b:]", "x[1,]", "x[*i]", "x[*i, :, x:y:]", "x[(a,b)]", "x[(),(x,)]",
    "x[\r\n é : # hi\r\n : -1,\r\n]", "x # fin", "x\n\n# ok", "x[1:2,3:4:5,]",
    *("f(" + "x," * n + "K=1)" for n in range(124, 130)),
]
INVALID = [
    *(sep.join("1" * 4301) for sep in ("", "_")),
    "", "# only", "if", "True.x.", "(x)y", "x\ny", "x;", "x = 1", "x # ok\ny",
    "x,,",
    "(*x)", "*x,", "(,)", "[,]", "[**d]", "{*x:y}", "{x:y,z}", "{x,**y}",
    "{:x}", "{a:}", "f(,)", "f(a=1,b)", "f(**d,*x)", "f((x)=1)", "f(x.y=1)",
    "f(None=1)", "f(if=1)", "x.if", "x[]", "x[:::]", "x[*i:]", "x[,]", "x[a,,b]",
    "01", "1__2", r"'\x0'", "x[1] extra", "f(" + "x," * 300 + "y) z",
]
CONTEXT = ["f(x=1,x=2)", "f(K=1,**kw,K=2)", "g(f(__debug__=1))"]
DEFERRED = ["x**2", "lambda: x", "[x for x in y]", "(x:=1)", "'a' 'b'", "f'{x}'",
            r"'\N{SNOWMAN}'", r"'\ud800'", "-" * 129 + "x"]


def generate(seed, count):
    rng = random.Random(seed)
    for i in range(count):
        item = rng.choice(["α", "None", "1", "a.b", "x[1]", "'hi'"])
        for _ in range(rng.randint(1, 4)):
            item = rng.choice(["({},)", "[{}, *xs]", "{{x:{}, **d}}", "f({}, k=1)",
                               "({}).x", "x[{}::]", "({})[i,j]", "{{{}, *ys}}"]).format(item)
        yield f"g{seed}-{i}", item


def check(adapter, path):
    counts = dict(matched=0, refused=0, keyword_rejected=0, unsupported=0, controls=0)
    for group, items in (("m0", M0), ("atoms", ATOMS), ("invalid", INVALID), ("context", CONTEXT),
                         ("deferred", DEFERRED), ("generated", list(generate(109, 80))),
                         ("held", list(generate(319, 32)))):
        for i, item in enumerate(items):
            key, text = item if isinstance(item, tuple) else (f"{group}-{i}", item)
            raw = text.encode()
            # Warnings are outside this AST and acceptance inventory.
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", SyntaxWarning)
                ref = oracle.case(key, raw, "eval")
            if ((ref["ast"]["status"] == "rejected") != (group == "invalid")
                    or (ref["compile"]["status"] == "rejected") != (group in ("invalid", "context"))):
                raise ValueError(("unexpected CPython classification", key, text, ref["compile"]))
            path.write_bytes(raw)
            result = run(adapter, path, "eval")
            if group in ("invalid", "deferred"):
                if result != FAILURE:
                    raise ValueError((key, text, result))
                counts["refused" if group == "invalid" else "unsupported"] += 1
                continue
            status, out, err = result
            if status or err:
                raise ValueError((key, text, status, err))
            sample = json.loads(out, object_pairs_hook=oracle.unique)
            expected = ref["ast"]["tree"]
            actual = expand(sample["tree"])
            compare(key, expected, actual)
            if sample["valid_keywords"] is not (group != "context"):
                raise ValueError((key, text, "wrong keyword validation"))
            counts["keyword_rejected"] += group == "context"
            counts["matched"] += 1
            if text == "K":
                for section, field, value in (("attributes", "end_col_offset", 2),
                                               ("fields", "ctx", {"node": "Store", "fields": {}, "attributes": {}})):
                    mutant = copy.deepcopy(actual)
                    mutant["fields"]["body"][section][field] = value
                    try:
                        compare(key, expected, mutant)
                    except ValueError as exc:
                        if f"native {key} ast.fields.body.{section}.{field}" not in str(exc):
                            raise
                        counts["controls"] += 1
                    else:
                        raise ValueError("missed mutation")
    return counts


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        stage = Path(folder)
        print(json.dumps(check(build_adapter(stage), stage / "case.py")))
