"""Run with python3 -I tests/frontend/test_ast.py [--bench] on Linux."""
import argparse
import ast
import copy
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import frontend_oracle as oracle


def inventory():
    """Check the pinned schema against every concrete runtime class."""
    classes = set()
    schema = (HERE / "3.12.16.asdl").read_text().replace("\n    ", " ")
    for line in schema.splitlines():
        base, rhs = line.split(" = ")
        choices, _, attrs = rhs.partition(" attributes ")
        for choice in choices.split(" | "):
            name, _, fields = choice.partition("(")
            cls = getattr(ast, name or base)

            def names(spec):
                return tuple(f.split()[1] for f in spec.strip("()").split(", ")) if spec else ()

            if (cls in classes or not issubclass(cls, getattr(ast, base))
                    or cls._fields != names(fields) or cls._attributes != names(attrs)):
                raise ValueError(f"schema mismatch at {cls}")
            classes.add(cls)
    # Product types are direct AST subclasses, sums have concrete children.
    # The stdlib adds compatibility aliases, so use the native export set.
    import _ast
    concrete = {c for c in vars(_ast).values()
                if isinstance(c, type) and issubclass(c, ast.AST) and c != ast.AST}
    concrete -= {base for c in concrete for base in c.__bases__}
    if classes != concrete:
        raise ValueError(f"incomplete inventory {classes ^ concrete}")
    return len(classes)


def decimal_integer(digits):
    # int(str) applies the limit even to all-zero strings. The parser
    # accepts them without requiring a decimal conversion.
    if digits and not digits.strip("0"):
        return 0
    return int(digits)


def literal(encoded):
    if encoded in ("Null", "Ellipsis"):
        value = None if encoded == "Null" else Ellipsis
    else:
        (tag, data), = encoded.items()
        value = {
            "Bool": lambda: data["value"],
            "Int": lambda: decimal_integer(data["digits"]),
            "RadixInt": lambda: int(data["spelling"], 0),
            "Float": lambda: float(data["decimal"]),
            "Imaginary": lambda: complex(0, float(data["decimal"])),
            "CodePoints": lambda: "".join(map(chr, data["units"])),
            "Text": lambda: data["value"],
            "Bytes": lambda: bytes(data["value"]),
        }[tag]()
    return {"type": type(value).__name__, "repr": repr(value)}


def expand(sample):
    """Resolve arena-local references without filling absent ASDL fields."""
    def lookup(ref, table="expressions"):
        index = ref["index"]
        if type(index) is not int or index < 0:
            raise ValueError(f"bad {table} index {index}")
        item = sample["arena"][table][index]
        node = item["node"]
        if table == "statements" and "Simple" in node:
            index = node["Simple"]["index"]
            if type(index) is not int or index < 0:
                raise ValueError(f"bad simple statement index {index}")
            node = sample["arena"]["simple"][index]
            if node in ("Pass", "Break", "Continue"):
                node = {node: {}}
        elif table == "statements" and "Compound" in node:
            index = node["Compound"]["index"]
            if type(index) is not int or index < 0:
                raise ValueError(f"bad compound statement index {index}")
            node = sample["arena"]["compounds"][index]
        return unpack(node, item["span"])

    def product(tag, record):
        fields = dict(record)
        span = fields.pop("span", {})
        return unpack({tag: fields}, span)

    def unpack(encoded, attributes):
        (tag, fields), = encoded.items()
        result = {}
        for key, value in fields.items():
            if key in ("body", "orelse", "finalbody") and tag in (
                    "Module", "Interactive", "match_case", "If", "For", "AsyncFor", "While", "Try", "TryStar",
                    "ExceptHandler", "With", "AsyncWith", "ClassDef", "FunctionDef", "AsyncFunctionDef"):
                value = [lookup(i, "statements") for i in value]
            elif key == "cases":
                value = [product("match_case", i) for i in value]
            elif key in ("subject", "cls", "guard"):
                if value is not None:
                    value = lookup(value)
            elif key == "pattern":
                if value is not None:
                    value = lookup(value, "patterns")
            elif key in ("patterns", "kwd_patterns"):
                value = [lookup(i, "patterns") for i in value]
            elif key == "type_params":
                value = [unpack(i["node"], i["span"]) for i in value]
            elif tag == "TypeAlias" and key == "name":
                value = lookup(value)
            elif tag in ("Import", "ImportFrom") and key == "names":
                value = [product("alias", i) for i in value]
            elif key == "handlers":
                value = [product("ExceptHandler", i) for i in value]
            elif key == "items":
                value = [product("withitem", i) for i in value]
            elif key == "type_ignores":
                value = [product("TypeIgnore", i) for i in value]
            elif key == "keywords":
                value = [product("keyword", i) for i in value]
            elif tag in ("Lambda", "FunctionDef", "AsyncFunctionDef") and key == "args":
                index = value["index"]
                if type(index) is not int or index < 0:
                    raise ValueError(f"bad arguments index {index}")
                value = product("arguments", sample["arena"]["arguments"][index])
            elif tag == "arguments" and key in ("args", "posonlyargs", "kwonlyargs"):
                value = [product("arg", i) for i in value]
            elif tag == "arguments" and key in ("vararg", "kwarg"):
                if value is not None:
                    value = product("arg", value)
            elif key == "generators":
                value = [product("comprehension", i) for i in value]
            elif key in ("argtypes", "bases", "decorator_list", "args", "targets", "elts", "values", "comparators", "ifs", "defaults"):
                value = [lookup(i) for i in value]
            elif key == "ops":
                value = [unpack({op: {}}, {}) for op in value]
            elif key in ("keys", "kw_defaults"):
                value = [None if i is None else lookup(i) for i in value]
            elif key in ("lower", "upper", "step", "slice", "annotation", "format_spec") or (
                    tag in ("Yield", "Return", "AnnAssign") and key == "value"
                    or key in ("returns", "bound", "exc", "cause", "msg", "optional_vars", "type")):
                if value is not None:
                    value = lookup(value)
            elif key in ("ctx", "op"):
                value = unpack({value: {}}, {})
            elif tag == "MatchSingleton" and key == "value":
                if value is not None and type(value) is not bool:
                    raise ValueError("invalid singleton")
            elif tag == "Constant" and key == "value":
                value = literal(value)
            elif key in ("body", "value", "func", "left", "right", "operand", "test", "orelse",
                         "target", "iter", "elt", "key", "context_expr"):
                value = lookup(value)
            result[key] = value
        return {"node": tag, "fields": result, "attributes": attributes}

    return unpack(sample["root"], {})


def compare(case, expected, actual):
    path = oracle.difference(expected, actual, f"native {case} ast")
    if path:
        raise ValueError(path)


def check(samples):
    corpus = {c["id"]: c["ast"]["tree"] for c in oracle.reference()["cases"]
              if c["ast"]["status"] == "accepted"}
    expected = {
        "empty": corpus["empty"],
        "mixed": oracle.case("mixed", "é(True,1,1.0,1j,x=-a+2)".encode())["ast"]["tree"],
        "target": corpus["unicode"]["fields"]["body"][0]["fields"]["targets"][0],
    }
    for n in (0, 1, 3, 128):
        key = f"chain-{n}"
        expected[key] = oracle.case(key, b"-" * n + b"x", "eval")["ast"]["tree"]
    actual = dict(zip(expected, map(expand, samples), strict=True))
    actual["target"] = actual["target"]["fields"]["body"]
    for case, tree in expected.items():
        compare(case, tree, actual[case])

    def reject(case, path, replacement):
        mutant = copy.deepcopy(actual[case])
        parent = mutant
        label = f"native {case} ast"
        for part in path:
            label += f"[{part}]" if isinstance(part, int) else f".{part}"
        for part in path[:-1]:
            parent = parent[part]
        if replacement is ...:
            del parent[path[-1]]
        else:
            parent[path[-1]] = replacement
        try:
            compare(case, expected[case], mutant)
        except ValueError as exc:
            if str(exc).split(":")[0] == label:
                return label
            raise
        raise ValueError(f"missed mutation {label}")

    arg = ["fields", "body", 0, "fields", "value", "fields", "args", 0, "fields"]
    return {"matched": len(expected), "negative_controls": [
        reject("target", ["fields", "ctx", "node"], "Load"),
        reject("target", ["attributes", "end_col_offset"], 1),
        reject("target", ["attributes", "end_lineno"], ...),
        reject("target", ["attributes", "end_lineno"], None),
        reject("mixed", arg + ["kind"], ...),
        reject("mixed", arg + ["kind"], {"missing": True}),
        reject("mixed", arg + ["value", "type"], "int"),
    ]}


def measure(binary, count, depth):
    source = "-" * depth + "x"
    start = time.perf_counter_ns()
    peak = 0
    with subprocess.Popen([binary, str(count), source], stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE) as proc:
        status = Path(f"/proc/{proc.pid}/status")
        while proc.poll() is None:
            try:
                for line in status.read_text().splitlines():
                    if line.startswith("VmHWM:"):
                        peak = max(peak, int(line.split()[1]))
            except (FileNotFoundError, ProcessLookupError):
                break
            if time.perf_counter_ns() - start > 30_000_000_000:
                proc.kill()
                raise TimeoutError("arena probe")
            time.sleep(.002)
        out, err = proc.communicate(timeout=5)
    elapsed = time.perf_counter_ns() - start
    if proc.returncode or err or out != f"{count * (depth + 1)}\n".encode() or not peak:
        raise ValueError((proc.returncode, out, err, peak))
    return dict(parses=count, depth=depth, peak_kib=peak, wall_ns=elapsed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bench", action="store_true")
    args = parser.parse_args()
    oracle.reference()  # Require isolated, pinned interpreter before compilation.
    report = {"inventory": inventory()}
    env = runpy.run_path(str(ROOT / "scripts/coral"))["environment"]()
    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=build) as folder:
        stage = Path(folder)
        (stage / "src").mkdir()
        for name in ("package.blood", "workspace.blood", "src/ast.blood"):
            shutil.copy(ROOT / name, stage / name)
        shutil.copy(HERE / "ast_adapter.blood", stage / "src")
        binary = stage / "adapter"
        subprocess.run([ROOT / ".toolchain/blood", "build", "coral.ast.main",
                        "--release", "-o", binary], cwd=stage, env=env, check=True,
                       stdout=sys.stderr, timeout=90)
        result = subprocess.run([binary], capture_output=True, check=True, timeout=10)
        if result.stderr:
            raise ValueError(result.stderr)
        report.update(check(json.loads(result.stdout, object_pairs_hook=oracle.unique)))
        if args.bench:
            report["runs"] = [measure(binary, count, 128) for _ in range(3)
                              for count in (400_000, 2_000_000)]
    print(json.dumps(report))


if __name__ == "__main__":
    main()
