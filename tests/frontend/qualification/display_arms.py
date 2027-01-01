"""Call, display and target diagnostics with competing structural witnesses."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arms
import diagnostic_arms
import further
import signature_arms
from probe import ROOT, digest, oracle, require

CALL = "cannot assign to function call"
LITERAL = "cannot assign to literal"
UNPACK = "iterable unpacking cannot be used in comprehension"
PARENS = "did you forget parentheses around the comprehension target?"
DICT = "dict unpacking cannot be used in dict comprehension"
STAR_VALUE = "cannot use a starred expression in a dictionary value"
MISSING = "expression expected after dictionary key and ':'"
GENERATOR = "Generator expression must be parenthesized"
STAR_ASSIGN = "cannot assign to iterable argument unpacking"
AFTER = "iterable argument unpacking follows keyword argument unpacking"


def witnesses():
    yield "invalid_del_stmt/1", 1210, "del compute()", "cannot delete function call", "del compute", "Delete"
    yield "del_stmt/2", 189, "del key, 12", "cannot delete literal", "del key, table[12]", "Delete"
    yield "invalid_for_target/1", 1286, "for f() in boxes: pass", CALL, "for item in boxes: pass", "For"
    yield "for_stmt/4", 387, "for 4 in stream: pass", LITERAL, "for out[4] in stream: pass", "For"
    yield "for_if_clause/3", 970, "[x for True in xs]", "cannot assign to True", "[x for x in xs]", "ListComp"
    yield ("invalid_with_item/1", 1282, "with ctx as fetch(): pass", CALL,
           "with ctx as handle: pass", "With")
    yield "with_item/2", 406, "with (stream as 3): pass", LITERAL, "with (stream as fds[3]): pass", "With"
    yield ("invalid_group/2", 1292, "(**names)", "cannot use double starred expression here",
           "({**names})", "Dict")

    # Without a preceding dictionary item the error comes directly from
    # invalid_double_starred_kvpairs. After one, invalid_kvpair handles it.
    yield "invalid_double_starred_kvpairs/2", 1382, "{slot:*xs}", STAR_VALUE, "{slot:xs}", "Dict"
    yield "invalid_double_starred_kvpairs/3", 1383, "{slot:}", MISSING, "{slot:42}", "Dict"
    yield "invalid_kvpair/2", 1387, "{**base,k:*v}", STAR_VALUE, "{**base,k:v}", "Dict"
    yield "invalid_kvpair/3", 1388, "{1:x,k:,}", MISSING, "{1:x,k:8,}", "Dict"

    # Atom lookahead fixes the caller. A double star with braces must
    # encounter invalid_dict_comprehension before the set alternative.
    yield "invalid_comprehension/1", 1215, "[*xs for xs in groups]", UNPACK, "[xs for xs in groups]", "ListComp"
    yield "invalid_comprehension/2", 1217, "{x,y for x in rows}", PARENS, "{(x,y) for x in rows}", "SetComp"
    yield "invalid_comprehension/3", 1220, "[π, for π in ns]", PARENS, "[(π,) for π in ns]", "ListComp"
    yield ("invalid_dict_comprehension/1", 1223, "{**d for d in rows}", DICT,
           "{key:d for d in rows}", "DictComp")
    yield "listcomp/2", 974, "[a,b,c for a in src]", PARENS, "[(a,b,c) for a in src]", "ListComp"
    yield "setcomp/2", 978, "{*v for v in data}", UNPACK, "{v for v in data}", "SetComp"
    yield "genexp/2", 982, "(*v for v in data)", UNPACK, "(v for v in data)", "GeneratorExp"
    yield ("dictcomp/2", 986, "{**entry for entry in src if ok}", DICT,
           "{label:entry for entry in src if ok}", "DictComp")

    # Distinguish a leading generator with a trailing comma, an args
    # prefix with two positional arguments, and a keyword-only prefix
    # that cannot include the comprehension element in its args.
    yield "invalid_arguments/1", 1132, "f(**opts,*more)", AFTER, "f(*more,**opts)", "Call"
    yield ("invalid_arguments/2", 1134, "f(i for i in src,2)", GENERATOR,
           "f((i for i in src),2)", "Call")
    yield "invalid_arguments/4", 1138, "f(pos,mode=,)", "expected argument value expression", "f(pos,mode=2,)", "Call"
    yield ("invalid_arguments/5", 1140, "f(pos,i for i in src if ok)", GENERATOR,
           "f(pos,(i for i in src if ok))", "Call")
    yield ("invalid_arguments/6", 1141, "f(mode=1,i for i in src)", GENERATOR,
           "f(mode=1,data=(i for i in src))", "Call")

    # The invalid_kwarg probe precedes the valid keyword alternatives.
    # A preceding **opts forces kwarg_or_double_starred instead.
    yield "invalid_kwarg/1", 1145, "f(True=1)", "cannot assign to True", "f(flag=True)", "Call"
    yield ("invalid_kwarg/2", 1147, "f(k=x for x in source)", "invalid syntax. Maybe you meant '==' or ':=' instead of '='?",
           "f(k=(x for x in source))", "Call")
    yield ("invalid_kwarg/3", 1149, "f(obj.level=3)", 'expression cannot contain assignment, perhaps you meant "=="?',
           "f(obj.level==3)", "Call")
    yield ("invalid_kwarg/4", 1152, "f(**opts=more)", "cannot assign to keyword argument unpacking",
           "f(**opts,**more)", "Call")
    yield "kwarg_or_starred/1", 1014, "g(False=tag)", "cannot assign to False", "g(value=tag)", "Call"
    yield ("kwarg_or_double_starred/1", 1020, "g(**opts,None=tag)", "cannot assign to None",
           "g(**opts,value=tag)", "Call")
    yield "invalid_starred_expression/1", 1390, "emit(*a=b)", STAR_ASSIGN, "emit(*a,b)", "Call"
    yield "starred_expression/1", 1009, "obj[*index=3]", STAR_ASSIGN, "obj[*index]", "Subscript"
    yield "starred_expression/3", 1011, "probe(*)", "Invalid star expression", "probe(*args)", "Call"


def cases():
    yield from witnesses()
    yield ("class", 0, "class Child(x for x in src): pass", "invalid syntax",
           "class Child((x for x in src)): pass", "ClassDef")
    yield ("class-star", 0, "class Child(*x for x in src): pass", "invalid syntax",
           "class Child(*bases): pass", "ClassDef")
    yield ("star-comma", 0, "{*x, for x in src}", PARENS, "{(*x,) for x in src}", "SetComp")
    yield ("order", 0, "f(**options,*values=3)", STAR_ASSIGN, "f(*values,**options)", "Call")
    yield ("multiple", 0, "f(**a,*b,*c)", AFTER, "f(*b,*c,**a)", "Call")
    yield ("attribute", 0, "f(**args, x.y=1)", 'expression cannot contain assignment, perhaps you meant "=="?',
           "f(**args, x=1)", "Call")


def inventory():
    table, reserved, prior, seen = signature_arms.inventory()
    require(len(prior) == 507, "prior grammar coverage")
    require(digest(json.dumps(list(cases())).encode()) ==
            "80bdea41b084f85a464c73b087ebc70a709e05b9ed3ed8c7fa7a726fe190c767", "review changed display cases")
    for key, line, bad, _, good, _ in cases():
        if line:
            kind = ("inline-error" if key == "starred_expression/3" else
                    "diagnostic" if key.startswith("invalid_") else "retry-reference")
            require(key not in prior | reserved and table[key] == (line, kind, "-"), key)
            prior.add(key)
        for source in (bad, good):
            require(source.encode() not in seen, (key, source))
            seen.add(source.encode())
    remaining = Counter(table[key][1] for key in table.keys() - prior)
    require(len(prior) == 541 and remaining == {
        "ordinary": 2, "diagnostic": 37, "retry-reference": 7}, remaining)
    return table, reserved, prior, seen


def main():
    oracle.reference()
    table, _, prior, _ = inventory()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp).resolve()
        checks, trees, records = diagnostic_arms.check(stage, arms.build_adapter(stage), cases)
    vm = further.vm(checks, trees, records)
    require(len(checks) == 80 and vm == dict(requests=160, trees=40, token_streams=80), vm)
    print(json.dumps(dict(vm=vm, file=40, command=40, witnessed=len(prior),
                          remaining=Counter(table[k][1] for k in table.keys() - prior),
                          witnesses=[case[0] for case in witnesses()])))


if __name__ == "__main__":
    main()
