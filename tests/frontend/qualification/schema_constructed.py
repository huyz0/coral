"""Compare constructed AST states separately from grammar and parser coverage."""
import ast
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema_gaps
from probe import HERE, ROOT, expand, oracle, require
from test_ast import inventory
from test_eval_vm import run_vm


def reference(which):
    if which == "empty":
        return ast.Interactive([])
    if which == "source":
        tree = ast.parse("from pkg import x\nfrom . import y\nfrom ...pkg import z\n")
        require([stmt.level for stmt in tree.body] == [0, 1, 3], "absolute and relative levels")
        return tree

    # These independent constructors exercise ASDL shape only. Do not compile
    # or execute these intentionally invalid trees.
    x = ast.Name("ξ", ast.Load())
    args = ast.arguments([], [ast.arg("x", None, None)], None, [], [], None, [])
    exprs = [
        ast.BoolOp(ast.And(), []), ast.NamedExpr(x, x), ast.BinOp(x, ast.Add(), x),
        ast.UnaryOp(ast.Not(), x), ast.Lambda(args, x), ast.IfExp(x, x, x),
        ast.Dict([], []), ast.Set([]), ast.ListComp(x, []), ast.SetComp(x, []),
        ast.DictComp(x, x, []), ast.GeneratorExp(x, []), ast.Await(x),
        ast.Yield(None), ast.YieldFrom(x), ast.Compare(x, [], []),
        ast.Call(x, [], [ast.keyword("k", x)]), ast.FormattedValue(x, -1, None),
        ast.JoinedStr([]), ast.Constant(None, None), ast.Attribute(x, "a", ast.Load()),
        ast.Subscript(x, x, ast.Load()), ast.Starred(x, ast.Load()),
        ast.List([], ast.Load()), ast.Tuple([], ast.Load()), ast.Slice(None, None, None),
    ]
    simple = [
        ast.Return(None), ast.Delete([]), ast.Assign([], x, None),
        ast.AugAssign(x, ast.Add(), x), ast.AnnAssign(x, x, None, 1),
        ast.Raise(None, None), ast.Assert(x, None), ast.Import([]),
        ast.Import([ast.alias("y", None)]), ast.ImportFrom("pkg", [], None),
        ast.ImportFrom("pkg", [], 0), ast.Global([]), ast.Nonlocal([]),
        ast.Pass(), ast.Break(), ast.Continue(),
    ]
    branch = ast.match_case(ast.MatchOr([]), None, [])
    handler = ast.ExceptHandler(None, None, [])
    compound = [
        ast.FunctionDef("f", args, [], [], None, None, []),
        ast.AsyncFunctionDef("f", args, [], [], None, None, []),
        ast.ClassDef("C", [], [], [], [], []), ast.TypeAlias(x, [], x),
        ast.For(x, x, [], [], None), ast.AsyncFor(x, x, [], [], None),
        ast.While(x, [], []), ast.If(x, [], []),
        ast.With([], [], None), ast.AsyncWith([], [], None),
        ast.Match(x, []), ast.Match(x, [branch]),
        ast.Try([], [handler], [], []), ast.TryStar([], [], [], []),
    ]
    tree = ast.Module([ast.Expr(expr) for expr in exprs] + simple + compound, [])
    for node in ast.walk(tree):
        if "lineno" in node._attributes:
            node.lineno, node.col_offset = 1, 0
            required = isinstance(node, ast.pattern)
            node.end_lineno = 1 if required or which == "line" else None
            node.end_col_offset = 2 if required or which == "column" else None
    return tree


def targets():
    # The source index stays immutable. No source witness is assigned here.
    schema_gaps.classify()
    gaps = {}
    for row in (HERE / "fields.tsv").read_text().splitlines():
        tag, section, member, _, state, witness = row.split("\t")
        if witness == "-":
            gaps[tag, section, member] = state
    require(len(gaps) == 152, "reconcile source index")
    return gaps


def check(which, wire, gaps):
    expected = oracle.tree(reference(which))
    actual = expand(json.loads(wire, object_pairs_hook=oracle.unique))
    mismatch = oracle.difference(expected, actual, which)
    require(not mismatch, mismatch)
    found = set()

    def visit(item, path):
        if isinstance(item, list):
            for i, child in enumerate(item):
                visit(child, f"{path}[{i}]")
        elif isinstance(item, dict) and "node" in item:
            for section in ("fields", "attributes"):
                record = item[section]
                for member in tuple(record):
                    key = item["node"], section, member
                    value = record[member]
                    label = f"{path}.{section}.{member}"
                    visit(value, label)
                    if key not in gaps or key in found:
                        continue
                    empty = gaps[key] == "empty"
                    if value != ([] if empty else None):
                        continue
                    # An omitted member, an empty vector, and a null optional
                    # integer are different shapes. Zero is a present integer.
                    del record[member]
                    require(oracle.difference(expected, actual, which) == label, key)
                    record[member] = [None] if empty else 0
                    require(oracle.difference(expected, actual, which) ==
                            label + (".length" if empty else ""), key)
                    record[member] = value
                    found.add(key)

    visit(actual, which)
    return found


def native(stage):
    for name in ("package.blood", "workspace.blood"):
        shutil.copy(ROOT / name, stage)
    shutil.copytree(ROOT / "src", stage / "src", ignore=shutil.ignore_patterns("*_tests.blood"))
    shutil.copy(HERE.parent / "schema_constructed.blood", stage / "src")
    binary = stage / "adapter"
    env = runpy.run_path(str(ROOT / "scripts/coral"))["environment"]()
    subprocess.run([ROOT / ".toolchain/blood", "build", "coral.schema_test.main",
                    "--release", "-o", binary], cwd=stage, env=env, check=True,
                   stdout=sys.stderr, timeout=120)
    return binary


def main():
    oracle.reference()
    require(inventory() == 111, "ASDL drift")
    gaps = targets()
    tests = [(HERE.parent / "schema_constructed.blood").read_text(), "namespace coral"]
    covered = set()
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        binary = native(Path(folder))
        for which in ("empty", "missing", "line", "column", "source"):
            result = subprocess.run([binary, which], capture_output=True, check=True, timeout=10)
            require(not result.stderr, result.stderr)
            found = check(which, result.stdout, gaps)
            wanted = {key for key in gaps if key[0] != "Interactive"}
            if which == "empty":
                wanted = {("Interactive", "fields", "body")}
            elif which == "source":
                wanted = set()
            elif which in ("line", "column"):
                present = "end_lineno" if which == "line" else "end_col_offset"
                wanted = {key for key in wanted if key[2] != present}
            require(found == wanted, (which, found ^ wanted))
            covered.update(found)
            tests.append(f'''
test "schema {which}" {{
    let data = std.enc.hex_decode_vec("{result.stdout.hex()}")?
    let wire = schema_wire("{which}")?
    assert std.bytes.of_str(wire) == data[0..data.len()]
}}
''')
    require(covered == gaps.keys(), "incomplete constructed state coverage")
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        run_vm(Path(folder), "\n".join(tests), 5)
    print(json.dumps(dict(constructed=len(covered), native_trees=5, vm_trees=5,
                          new_source_states=0, import_levels=[0, 1, 3])))


if __name__ == "__main__":
    main()
