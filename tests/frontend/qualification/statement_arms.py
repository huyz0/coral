"""Statement diagnostics with closed headers, complete operands and valid repairs."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arms
import diagnostic_arms
import further
import field_retries
from probe import ROOT, digest, oracle, require

SWAP = "Did you mean to use 'from ... import ...' instead?"
TRAIL = "trailing comma not allowed without surrounding parentheses"
MIX = "cannot have both 'except' and 'except*' on the same 'try'"
LIST = "only single target (not list) can be annotated"
TUPLE = "only single target (not tuple) can be annotated"
POSITIONAL = "positional patterns follow keyword patterns"


def witnesses():
    yield "invalid_import/1", 1295, "import names from pkg", SWAP, "from pkg import names", "ImportFrom"
    yield "import_stmt/1", 196, "import red,blue from pkg.colors", SWAP, "from pkg.colors import red,blue", "ImportFrom"
    yield "invalid_import_from_targets/1", 1299, "from m import path,\n", TRAIL, "from m import (path,)\n", "ImportFrom"
    yield ("import_from_targets/4", 214, "from .sub import func as alias,\n", TRAIL,
           "from .sub import func as alias\n", "ImportFrom")

    yield ("invalid_with_stmt/2", 1304, "with (handle as fd,)\n", "expected ':'",
           "with (handle as fd,): pass\n", "With")
    yield ("invalid_try_stmt/3", 1315, "try: run()\nexcept E: pass\nexcept* F: pass", MIX,
           "try: run()\nexcept E: pass\nexcept F: pass", "Try")
    yield ("invalid_try_stmt/4", 1317, "try: get()\nexcept* E: pass\nexcept F: pass", MIX,
           "try: get()\nexcept* E: pass\nexcept* F: pass", "TryStar")
    yield ("invalid_except_stmt/1", 1320, "try: run()\nexcept A,B as err: pass",
           "multiple exception types must be parenthesized", "try: run()\nexcept (A,B) as err: pass", "Try")

    # Distinct punctuation fixes one of three paths into invalid_ann_assign_target.
    # The unparenthesized comma form instead highlights just its first item.
    yield "invalid_assignment/1", 1186, "[x,y]: Vec", LIST, "x: Vec", "AnnAssign"
    yield "invalid_assignment/2", 1192, "left,right: T", TUPLE, "left: T", "AnnAssign"
    yield "invalid_assignment/3", 1194, "get(): T", "illegal target for annotation", "get: T", "AnnAssign"
    yield ("invalid_assignment/5", 1198, "def task(): x = yield data = z",
           "assignment to yield expression not possible", "def task(): x = yield data", "FunctionDef")
    yield ("invalid_assignment/6", 1199, "total() += delta",
           "'function call' is an illegal expression for augmented assignment", "total += delta", "AugAssign")
    yield "invalid_ann_assign_target/1", 1206, "[head]: Entry", LIST, "head: Entry", "AnnAssign"
    yield "invalid_ann_assign_target/2", 1207, "(a,b): Pair", TUPLE, "(a): Pair", "AnnAssign"
    yield "invalid_ann_assign_target/3", 1208, "([key,value]): Map", LIST, "(value): Map", "AnnAssign"
    yield ("invalid_named_expression/1", 1176, "(obj.prop := next_value)",
           "cannot use assignment expressions with attribute", "(prop := next_value)", "NamedExpr")

    for key, line, bad, message, good in (
        ("invalid_as_pattern/1", 1344, "1 as _", "cannot use '_' as a target", "1 as one"),
        ("invalid_as_pattern/2", 1345, "[item] as (x,y)", "invalid pattern target", "[item] as pair"),
        ("as_pattern/2", 471, "1 | 2 as 3", "invalid pattern target", "1 | 2 as n"),
        ("invalid_class_pattern/1", 1347, "Point(x=1,y)", POSITIONAL, "Point(y,x=1)"),
        ("invalid_class_argument_pattern/1", 1352, "Node(a,b=1,c,d)", POSITIONAL, "Node(a,c,d,b=1)"),
        ("class_pattern/5", 618, "pkg.C(key=flag,3)", POSITIONAL, "pkg.C(3,key=flag)"),
    ):
        yield key, line, f"match row:\n case {bad}: pass", message, f"match row:\n case {good}: pass", "Match"


def cases():
    yield from witnesses()
    yield ("alias", 0, "import x as y from mod", "invalid syntax", "from mod import x as y", "ImportFrom")
    yield ("double-star", 0, "try: work()\nexcept* E,F: pass",
           "multiple exception types must be parenthesized", "try: work()\nexcept* (E,F): pass", "TryStar")
    yield "single", 0, "entry,: Tag", TUPLE, "entry: Tag", "AnnAssign"
    yield "nested", 0, "((a,b)): Node", TUPLE, "((a)): Node", "AnnAssign"
    yield ("augmented", 0, "a,b += row", "'tuple' is an illegal expression for augmented assignment",
           "a += row", "AugAssign")
    yield ("walrus", 0, "(items[0] := item)", "cannot use assignment expressions with subscript",
           "(selected := item)", "NamedExpr")

    yield ("malformed-with", 0, "with (ctx as)\n", "invalid syntax", "with (ctx as y): pass\n", "With")
    yield ("malformed-mixed", 0, "try: go()\nexcept X: pass\nexcept*: pass", "expected one or more exception types",
           "try: go()\nexcept X: pass\nexcept Y: pass", "Try")
    yield ("nested-target", 0, "((x:=y) := 1)", "cannot use assignment expressions with named expression",
           "(x:=y)", "NamedExpr")

    for first, second, root in (("except", "except*", "Try"), ("except*", "except", "TryStar")):
        for alias in ("", " as err"):
            prefix = f"try: run()\n{first} X: pass\n"
            yield (f"unfinished-{first}-{alias}", 0, f"{prefix}{second} A,B{alias}\n", "invalid syntax",
                   f"{prefix}{first} (A,B){alias}: pass", root)


def inventory():
    table, reserved, prior, seen = field_retries.inventory()
    require(len(prior) == 555, "prior grammar coverage")
    require(digest(json.dumps(list(cases())).encode()) ==
            "ab59f3542789ef0dc78a0167cdac84f229a0df49c1b8764f70ef20a62d98a0a4", "review changed statement cases")
    for key, line, bad, _, good, _ in cases():
        if line:
            kind = "diagnostic" if key.startswith("invalid_") else "retry-reference"
            require(key not in prior | reserved and table[key] == (line, kind, "-"), key)
            prior.add(key)
        for source in (bad, good):
            require(source.encode() not in seen, (key, source))
            seen.add(source.encode())
    remaining = Counter(table[key][1] for key in table.keys() - prior)
    require(len(prior) == 578 and remaining == {
        "ordinary": 2, "diagnostic": 5, "retry-reference": 2}, remaining)
    return table, reserved, prior, seen


def main():
    oracle.reference()
    table, _, prior, _ = inventory()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp).resolve()
        checks, trees, records = diagnostic_arms.check(stage, arms.build_adapter(stage), cases)
    vm = further.vm(checks, trees, records)
    require(len(checks) == 72 and vm == dict(requests=144, trees=36, token_streams=72), vm)
    print(json.dumps(dict(vm=vm, file=36, command=36, witnessed=len(prior),
                          remaining=Counter(table[k][1] for k in table.keys() - prior),
                          witnesses=[case[0] for case in witnesses()])))


if __name__ == "__main__":
    main()
