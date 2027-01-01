"""Function/lambda retries, type parameter inline errors and grouped controls."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arms
import diagnostic_arms
import further
from probe import ROOT, digest, oracle, require

FIRST = "at least one argument must precede /"
REPEAT = "/ may appear only once"
LATE = "/ must be ahead of *"
COMMA = "expected comma between / and *"
REQUIRED = "parameter without a default follows parameter with a default"
VALUE = "expected default value expression"
VARARG = "var-positional argument cannot have default value"
KWARG = "var-keyword argument cannot have default value"
AFTER = "arguments cannot follow var-keyword argument"


def witnesses():
    for key, line, bad, message, good in (
        ("invalid_parameters/1", 1226, "/,first", FIRST, "first,/"),
        ("invalid_parameters/2", 1228, "a,/,b,/", REPEAT, "a,/,b"),
        ("invalid_parameters/4", 1232, "x,(y: T,z)", "Function parameters cannot be parenthesized", "x,y: T,z"),
        ("invalid_parameters/5", 1234, "*rest,/", LATE, "head,/,*rest"),
        ("invalid_parameters/6", 1236, "key,/*values", COMMA, "key,/,*values"),
        ("invalid_default/1", 1239, "option=", VALUE, "option=4"),
        ("invalid_star_etc/3", 1243, "*paths=2", VARARG, "*paths"),
        ("invalid_kwds/1", 1247, "**pairs=3", KWARG, "**pairs"),
        ("invalid_kwds/2", 1248, "**pairs,π:T", AFTER, "π:T,**pairs"),
        ("invalid_kwds/3", 1249, "**pairs,*args", AFTER, "*args,**pairs"),
        ("kwds/1", 320, "x,**pairs,/", AFTER, "x,/,**pairs"),
    ):
        yield key, line, f"def store({bad}): pass", message, f"def store({good}): pass", "FunctionDef"

    # A default immediately before / requires the slash helper. Without
    # the slash only the run of lambda_param_with_default can consume it.
    for key, line, bad, message, good in (
        ("invalid_lambda_parameters/1", 1254, "/,value", FIRST, "value,/"),
        ("invalid_lambda_parameters/2", 1256, "v,/,/", REPEAT, "v,/"),
        ("invalid_lambda_parameters/3", 1258, "x=3,y", REQUIRED, "x=3,y=4"),
        ("invalid_lambda_parameters/4", 1260, "(x,y)", "Lambda expression parameters cannot be parenthesized", "x,y"),
        ("invalid_lambda_parameters/5", 1262, "*,x,/", LATE, "x,/,*,y"),
        ("invalid_lambda_parameters/6", 1264, "π,/*tail", COMMA, "π,/,*tail"),
        ("invalid_lambda_parameters_helper/1", 1267, "a=5,/,b", REQUIRED, "a=5,/,b=6"),
        ("invalid_lambda_parameters_helper/2", 1268, "a=1,b=2,c", REQUIRED, "a=1,b=2,c=3"),
        ("invalid_lambda_star_etc/2", 1271, "*data=0", VARARG, "*data"),
        ("invalid_lambda_star_etc/3", 1272, "*x,*y", "* argument may appear only once", "*x,y"),
        ("invalid_lambda_kwds/1", 1275, "**kw=0", KWARG, "**kw"),
        ("invalid_lambda_kwds/2", 1276, "**kw,flag", AFTER, "flag,**kw"),
        ("invalid_lambda_kwds/3", 1277, "**kw,**extra", AFTER, "extra,**kw"),
        ("lambda_params/1", 860, "x,/,y=4,z", REQUIRED, "x,/,y=4,z=5"),
        ("lambda_kwds/1", 894, "*a,**kw,b", AFTER, "*a,b,**kw"),
        ("default/2", 352, "a=,b=1", VALUE, "a=0,b=1"),
    ):
        yield key, line, f"lambda {bad}: 31", message, f"lambda {good}: 31", "Lambda"

    yield ("type_param/2", 647, "class Box[*Ts: Item]: pass", "cannot use bound with TypeVarTuple",
           "class Box[*Ts]: pass", "ClassDef")
    yield ("type_param/4", 653, "type Node[**P: (A,B)] = T", "cannot use constraints with ParamSpec",
           "type Node[**P] = T", "TypeAlias")

    # The preceding gate used legal grouping. A lone star with no comma
    # is invalid_group, while a comma creates a tuple and a plain grouped
    # expression does not. '=' cannot complete the conditional expression.
    yield ("invalid_group/1", 1290, "(*entries)", "cannot use starred expression here", "(*entries,)", "Tuple")
    yield ("group/2", 850, "wrap((*items))", "cannot use starred expression here", "wrap((items))", "Call")
    yield ("invalid_expression/2", 1171, "answer if flag = 9", "expected 'else' after 'if' expression",
           "answer if flag else 9", "IfExp")


def cases():
    yield from witnesses()
    # Counterexamples to selecting a diagnostic from one punctuation mark.
    # These never add grammar credit.
    yield ("constraints", 0, "type Bundle[*Ts: (A,B)] = T", "cannot use constraints with TypeVarTuple",
           "type Bundle[Ts: (A,B)] = T", "TypeAlias")
    yield ("bound", 0, "def collect[**P: (Item)  ](): pass", "cannot use bound with ParamSpec",
           "def collect[P: (Item)](): pass", "FunctionDef")
    yield ("multiline", 0, "class C[**P: A # item\n]: pass", "cannot use bound with ParamSpec",
           "class C[P: A # item\n]: pass", "ClassDef")
    yield ("priority", 0, "lambda x=1,/,y,z,/: 7", REPEAT, "lambda x=1,/,y=2,z=3: 7", "Lambda")
    yield ("mixed", 0, "lambda x=1,/,y=2,z: 7", "invalid syntax", "lambda x=1,/,y=2,z=4: 7", "Lambda")
    yield ("no-comma", 0, "def store(/): pass", "invalid syntax", "def store(): pass", "FunctionDef")
    yield ("second-default", 0, "lambda *first,*tail=1: 9", "invalid syntax", "lambda *first,tail=1: 9", "Lambda")
    yield ("bare-first", 0, "def read(*,**kw=3): pass", "named arguments must follow bare *",
           "def read(*,key,**kw): pass", "FunctionDef")


def inventory():
    table, reserved, prior, seen = diagnostic_arms.inventory()
    require(len(prior) == 475, "prior grammar coverage")
    require(digest(json.dumps(list(cases())).encode()) ==
            "4c30e313b1bff57db7506a69eb872b5c7bccc7e74f6684e8e5a9d1a7e2eff19f", "review changed signature cases")
    for key, line, bad, _, good, _ in cases():
        if line:
            kind = ("inline-error" if key.startswith("type_param/") else
                    "diagnostic" if key.startswith("invalid_") else "retry-reference")
            require(key not in prior | reserved and table[key] == (line, kind, "-"), key)
            prior.add(key)
        for source in (bad, good):
            require(source.encode() not in seen, (key, source))
            seen.add(source.encode())
    remaining = Counter(table[key][1] for key in table.keys() - prior)
    require(len(prior) == 507 and remaining == {
        "ordinary": 2, "diagnostic": 59, "retry-reference": 18, "inline-error": 1}, remaining)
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
