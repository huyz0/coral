"""Report shape-sensitive depth differences separately from syntax refusal.

Run python3 -I tests/frontend/probe_operator_depth.py after scripts/build.sh.
Do not recursively expand the left spine in the test harness.
"""
import ast
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_parser import ROOT, build_adapter, oracle, run


def reference(text, mode, flags):
    try:
        compile(text, "<depth>", mode, flags=flags, dont_inherit=True, optimize=0)
    except RecursionError as error:
        return f"RecursionError: {error}"
    return "accepted"


def probe(adapter, path):
    rows = []
    for n in (1024, 2048, 10000):
        for op, tag in (("+", "BinOp"), (" and ", "BoolOp"), (" < ", "Compare")):
            source = "x" + (op + "x") * n
            path.write_bytes(source.encode())
            status, out, err = run(adapter, path, "eval")
            if status or err:
                raise ValueError((op, n, status, err))
            tree = json.loads(out, object_pairs_hook=oracle.unique)["tree"]
            arena = tree["arena"]["expressions"]
            root = tree["root"]["Expression"]["body"]["index"]
            fields = arena[root]["node"][tag]
            if tag == "BinOp":
                count = 0
                while "BinOp" in arena[root]["node"]:
                    node = arena[root]["node"]["BinOp"]
                    left = node["left"]["index"]
                    if node["op"] != "Add" or not 0 <= left < root:
                        raise ValueError((n, node))
                    count += 1
                    root = left
            elif tag == "BoolOp":
                count = len(fields["values"]) - 1
            else:
                count = len(fields["comparators"])
            if count != n:
                raise ValueError((op, n, count))
            rows.append(dict(mode="eval", op=op, n=n, coral_nodes=count,
                             ast=reference(source, "eval", ast.PyCF_ONLY_AST),
                             compile=reference(source, "eval", 0)))

        # Execute only the fixed arithmetic probe on the two CLIs.
        source = "print(0" + "+1" * n + ")\n"
        path.write_bytes(source.encode())
        for entry, args in (("command", ["-c", source]), ("file", [path])):
            result = run(ROOT / "build/coral", *args)
            expected = run(sys.executable, "-I", *args)
            rows.append(dict(mode=entry, n=n, equal=result == expected,
                             coral_status=result[0], reference_status=expected[0],
                             reference_error=expected[2].decode().splitlines()[-1:]))
    return rows


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        stage = Path(folder)
        print(json.dumps(dict(recursion_limit=sys.getrecursionlimit(),
                              rows=probe(build_adapter(stage), stage / "case.py")), indent=2))
