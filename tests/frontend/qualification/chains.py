"""Check flat chains without recursively expanding either tree."""
import ast
import json
import sys

from probe import ROOT, require

# Keep the first compile call in a new interpreter. Repeated calls at a
# specialized call site need not have the same remaining C recursion budget.
REFERENCE = """
import sys
try:
    compile(open(sys.argv[1], 'rb').read(), 'chain', sys.argv[2], int(sys.argv[3]), dont_inherit=True)
except RecursionError as error:
    print(str(error))
else:
    print("accepted")
"""


def check_tree(raw, sample):
    # The children carry the operand order. Check every operator, leaf,
    # context and UTF-8 span, including internal nodes with identical starts.
    tree = compile(raw, "chain", "eval", ast.PyCF_ONLY_AST, dont_inherit=True)
    arena = sample["tree"]["arena"]["expressions"]
    todo = [(tree.body, sample["tree"]["root"]["Expression"]["body"])]
    seen = set()
    while todo:
        node, ref = todo.pop()
        index = ref["index"]
        require(0 <= index < len(arena) and index not in seen, "chain reference")
        seen.add(index)
        item = arena[index]
        require(item["span"] == {k: getattr(node, k) for k in node._attributes}, "chain span")
        fields = item["node"][type(node).__name__]
        if isinstance(node, ast.Name):
            require(fields == dict(id=node.id, ctx="Load"), "chain name")
            continue
        require(fields["op"] == type(node.op).__name__, "chain operator")
        for key in node._fields:
            if key != "op":
                todo.append((getattr(node, key), fields[key]))
    require(len(seen) == len(arena), "unused chain nodes")


def boundaries(exe, path, run, recursion):
    for stack in (4, 8):
        for mode, prefix in (("exec", ""), ("eval", ""), ("single", ""), ("func_type", "()->")):
            for mask in (("1024",) if mode == "func_type" else ("1024", "0")):
                first = 9995 + (mode in ("eval", "func_type")) + (mask == "0")
                for n in (first-1, first):
                    path.write_text(prefix + "x" + "+x"*n)
                    ref = run([sys.executable, "-ISB", "-c", REFERENCE, path, mode, mask], stack)
                    target = recursion(mask)
                    text = target["msg"] if n == first else "accepted"
                    require(ref == (0, (text+"\n").encode(), b""), f"reference {mode}/{mask}/{n}")
                    code, out, err = run([exe, path, "frontend", mode, "12", mask], stack)
                    require(not code and not err, "flat frontend failure")
                    result = json.loads(out)
                    if n == first:
                        require(result == target, "wrong resource stage")
                        lane = "syntax" if mask == "1024" else "diagnostic"
                        code, out, err = run([exe, path, lane, "chain", mode], stack)
                        require(not code and not err and json.loads(out) == target, lane)
                    else:
                        require(result["valid"], "early resource failure")

        for text in ("π"+"-y"*9876, "-x"+"+π*y//z"*3200, "x"+"<<y"*9000+"|~z"):
            raw = text.encode()
            path.write_bytes(raw)
            code, out, err = run([exe, path, "frontend", "eval", "12", "1024"], stack)
            require(not code and not err, "flat tree refusal")
            check_tree(raw, json.loads(out))

        for text in ("x"+" and x"*10000, "x"+"<x"*10000, "x"+"+x"*6000+";y"+"+y"*6000):
            path.write_text(text)
            for mask in ("1024", "0"):
                ref = run([sys.executable, "-ISB", "-c", REFERENCE, path, "exec", mask], stack)
                require(ref == (0, b"accepted\n", b""), "reference width")
                code, out, err = run([exe, path, "frontend", "exec", "12", mask], stack)
                require(not code and not err and json.loads(out)["valid"], "width confused with depth")

        for n in (9997, 9998, 10000, 25000):
            text = "print(7)\nprint(0" + "+1"*n + ")\n"
            path.write_text(text)
            for args in (["-c", text], [path]):
                target = run([sys.executable, "-ISB", *args], stack)
                require(target == ((0, b"7\n9997\n", b"") if n == 9997 else
                                   (1, b"", b"RecursionError: maximum recursion depth exceeded during compilation\n")),
                        f"reference command/file boundary {n}")
                require(run([ROOT/"build/coral", *args], stack) == target, f"flat CLI {n}")
        broken = "print(7)\nprint(1" + "+1"*10000 + "+)"
        target = run([sys.executable, "-ISB", "-c", broken], stack)
        require(target[:2] == (1, b"") and target[2].endswith(b"SyntaxError: invalid syntax\n"),
                "reference trailing operand")
        require(run([ROOT/"build/coral", "-c", broken], stack) == target, "parse before compile")

        # Directive prefix validation is earlier than the compiler walk.
        # Placement and control-flow errors are later. Parsing precedes both.
        for prefix in ("from __future__ import missing\n", "from __future__ import braces\n",
                       "pass;from __future__ import annotations\n", "break;", "1 2;"):
            text = prefix + "print(0" + "+1"*10000 + ")"
            target = run([sys.executable, "-ISB", "-c", text], stack)
            require(target[:2] == (1, b""), "competing error reference")
            require(run([ROOT/"build/coral", "-c", text], stack) == target, prefix)
