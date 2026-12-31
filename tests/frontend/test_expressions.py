"""Native, parse-only eval inventory. Run with python3 -I."""
import copy
import json
from pathlib import Path
import random
import sys
import tempfile
import warnings

sys.path.insert(0, str(Path(__file__).resolve().parent))
from string_cases import STRINGS, STRING_INVALID, STRING_SCOPE, generated_strings
from context_cases import BINDINGS, SCOPE_ERRORS, SYNTAX_ERRORS, generated_bindings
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
ATOMS += [r"'\N{SNOWMAN}'"]
ATOMS.append("-" * 129 + "x")
DEFERRED = [r"f'\N{SNOWMAN}{x}'"]


BINARY = ("+", "-", "*", "@", "/", "//", "%", "**", "<<", ">>", "&", "^", "|")
COMPARISON = ("<", ">", "==", ">=", "<=", "!=", "in", "not in", "is", "is not")
OPERATORS = [
    "x**2", "x**y", "f(*a,x=b**c)", "{x:y**d}", "-2**2", "2**-1", "(-2)**2",
    "a**b**c", "-é**-b**c", "~~+a**~b*c", "x - y - z", "x + y << z & p ^ q | r",
    "a / b // c @ d % e * f", "a < b <= c", "not a in b", "not not a is not b",
    "a == (b == c)", "(a < b) < c", "a is not b not in c is d", "x and y and z",
    "x and (y and z)", "(x and y) and z", "a or b and not c or d", "a if b else c if d else e",
    "(a if b else c) if d else e", "a if (b if c else d) else e", "a if b or c else d and e",
    "é(Ω**2 if x else y, k=t and v)[a or b:~z:-q**2].x",
    "(é is # gap\r\n not Ω not # gap\r\n in (x or y))",
    "(a +\r\n b) * (c - d)", "f(*a or b)", "f(**a if b else c)", "a[*x if y else z]",
    "[*(a or b)]", "[*x|y]", "{**(a if b else c)}", "{**a|b}", "(*x**2,)",
    *("x + " * n + "x is not y not in z" for n in range(125, 130)),
    *(f"a {first} b {second} c" for first in BINARY for second in BINARY),
    *(f"a {first} b {second} c" for first in COMPARISON for second in COMPARISON),
]
INVALID += [
    *(f"x {op}" for op in (*BINARY, *COMPARISON, "and", "or", "not", "if", "else")),
    "x *** y", "x <> y", "a ! b", "a not b", "x is not in y", "a < not b", "x ** not y",
    "a + not b", "not", "x or and y", "a if b", "a if b else", "a if b if c else d else e",
    "a if b else c extra", "a < b; c", "a or b\nc", "a**2 z", "[*x and y]", "{*x < y}",
    "(*x if y else z,)", "{**a or b}", "{**a < b}", "x and " * 300 + "x z",
]


def operator_cases(seed, count):
    rng = random.Random(seed)

    def expr(depth):
        if not depth:
            return rng.choice(("x", "é", "t[i]", "f()", "w.x"))
        op = rng.choice((*BINARY, *COMPARISON, "and", "or", "not", "~", "if"))
        left = expr(depth - 1)
        if op in ("not", "~"):
            return f"{op} ({left})"
        right = expr(rng.randrange(depth))
        if op == "if":
            return f"{left} if ok else {right}"
        # Grouping the right operand keeps lower-precedence forms legal.
        return f"{left} {op} ({right})"

    for i in range(count):
        yield f"ops-{seed}-{i}", expr(rng.randint(1, 5))


def generate(seed, count):
    rng = random.Random(seed)
    for i in range(count):
        item = rng.choice(["α", "None", "1", "a.b", "x[1]", "'hi'"])
        for _ in range(rng.randint(1, 4)):
            item = rng.choice(["({},)", "[{}, *xs]", "{{x:{}, **d}}", "f({}, k=1)",
                               "({}).x", "x[{}::]", "({})[i,j]", "{{{}, *ys}}"]).format(item)
        yield f"g{seed}-{i}", item


def inventory():
    return (("m0", M0), ("atoms", ATOMS), ("invalid", INVALID + SYNTAX_ERRORS + STRING_INVALID),
            ("context", CONTEXT), ("scope", SCOPE_ERRORS + STRING_SCOPE), ("bindings", BINDINGS),
            ("strings", STRINGS), ("generated-strings", list(generated_strings(409, 96))),
            ("held-strings", list(generated_strings(919, 40))),
            ("generated-bindings", list(generated_bindings(309, 96))),
            ("held-bindings", list(generated_bindings(719, 40))),
            ("deferred", DEFERRED), ("generated", list(generate(109, 80))),
            ("held", list(generate(319, 32))), ("operators", OPERATORS),
            ("mixed", list(operator_cases(209, 120))),
            ("reserved", list(operator_cases(419, 48))))


def check(adapter, path):
    counts = dict(matched=0, refused=0, keyword_rejected=0, scope_rejected=0, unsupported=0, controls=0)
    mutations = {"a < b <= c", "a**b**c", "a if b else c if d else e"}
    for group, items in inventory():
        for i, item in enumerate(items):
            key, text = item if isinstance(item, tuple) else (f"{group}-{i}", item)
            raw = text.encode()
            # Warnings are outside this AST and acceptance inventory.
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", SyntaxWarning)
                ref = oracle.case(key, raw, "eval")
            if ((ref["ast"]["status"] == "rejected") != (group == "invalid")
                    or (ref["compile"]["status"] == "rejected") != (group in ("invalid", "context", "scope"))):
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
            if sample["valid_context"] is not (group != "scope"):
                raise ValueError((key, text, "wrong eval scope classification"))
            counts["scope_rejected"] += group == "scope"
            counts["matched"] += 1
            if text in ("[x for x in y]", "lambda a,/,b=2,*args,c,**kw:b", "(x:=1)"):
                mutant = copy.deepcopy(actual)
                fields = mutant["fields"]["body"]["fields"]
                if text == "[x for x in y]":
                    fields["generators"][0]["fields"]["target"]["fields"]["ctx"]["node"] = "Load"
                    suffix = "generators[0].fields.target.fields.ctx.node"
                elif text == "(x:=1)":
                    fields["target"]["attributes"]["end_col_offset"] += 1
                    suffix = "target.attributes.end_col_offset"
                else:
                    fields["args"]["fields"]["kw_defaults"][0] = fields["body"]
                    suffix = "args.fields.kw_defaults[0]"
                try:
                    compare(key, expected, mutant)
                except ValueError as exc:
                    if str(exc).split(":")[0] != f"native {key} ast.fields.body.fields.{suffix}":
                        raise
                    counts["controls"] += 1
                else:
                    raise ValueError("missed binding mutation")
            if group == "strings" and text == "f'{é=}'":
                for index, path_parts, replacement in (
                    (0, ("fields", "value", "repr"), "'e='"),
                    (1, ("fields", "conversion"), -1),
                    (1, ("fields", "format_spec"), {"node": "JoinedStr", "fields": {"values": []}, "attributes": {}}),
                    (1, ("fields", "value", "attributes", "end_col_offset"), 4),
                ):
                    mutant = copy.deepcopy(actual)
                    target = mutant["fields"]["body"]["fields"]["values"][index]
                    for part in path_parts[:-1]:
                        target = target[part]
                    target[path_parts[-1]] = replacement
                    suffix = f"values[{index}]." + ".".join(path_parts)
                    try:
                        compare(key, expected, mutant)
                    except ValueError as exc:
                        if str(exc).split(":")[0] != f"native {key} ast.fields.body.fields.{suffix}":
                            raise
                        counts["controls"] += 1
                    else:
                        raise ValueError("missed string mutation")
            if text in mutations:
                mutations.remove(text)
                mutant = copy.deepcopy(actual)
                fields = mutant["fields"]["body"]["fields"]
                if text == "a < b <= c":
                    fields["ops"][1]["node"] = "Lt"
                    suffix = "ops[1].node"
                elif text == "a**b**c":
                    fields["right"]["fields"]["op"]["node"] = "Mult"
                    suffix = "right.fields.op.node"
                else:
                    fields["test"], fields["body"] = fields["body"], fields["test"]
                    suffix = "test.fields.id"
                try:
                    compare(key, expected, mutant)
                except ValueError as exc:
                    if str(exc).split(":")[0] != f"native {key} ast.fields.body.fields.{suffix}":
                        raise
                    counts["controls"] += 1
                else:
                    raise ValueError("missed operator mutation")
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
