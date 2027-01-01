"""Flag-specific retries. Compare the same bytes with type comments disabled."""
import ast
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arms
import engine
import further
import statement_arms
from probe import (ENV, NAME, ROOT, compare_issue, compare_tree, digest, invoke, oracle,
                   reference, require)

BLOCK = "expected an indented block"
DOUBLE = "Cannot have two type comments on def"
STAR = "bare * has associated type comment"


def cases():
    # Inline TYPE_COMMENT separates ':' from NEWLINE. Without it the
    # construct-specific indentation productions win before block/3.
    yield ("block/3", 240, "for x in src: # type: int\npass\n", BLOCK,
           "for x in src: # type: int\n pass\n", BLOCK + " after 'for' statement on line 1")
    yield ("invalid_block/1", 1213, "def f(): # type: () -> int\npass\n", BLOCK,
           "def f(): # type: () -> int\n pass\n", BLOCK + " after function definition on line 1")
    yield ("invalid_star_etc/2", 1242, "def task(*, # type: Τυ\n flag): pass\n", STAR,
           "def task(*, flag, # type: Τυ\n): pass\n", None)
    # Both comments and the following INDENT are necessary. A single
    # comment in either position is a legal function type comment.
    yield ("func_type_comment/2", 1121, "def g(): # type: () -> int\n # type: () -> str\n pass\n", DOUBLE,
           "def g():\n # type: () -> str\n pass\n", None)
    yield ("invalid_double_type_comments/1", 1279,
           "def h(x): # type: (int) -> str\n    # type: (str) -> int\n    pass\n", DOUBLE,
           "def h(x): # type: (int) -> str\n    pass\n", None)
    yield ("without-indent", 0, "def i(): # type: () -> int\n # type: () -> str\npass\n", BLOCK,
           "def i():\n # type: () -> int\n pass\n", BLOCK + " after function definition on line 1")


def inventory():
    table, reserved, prior, seen = statement_arms.inventory()
    require(len(prior) == 578, "prior grammar coverage")
    require(digest(json.dumps(list(cases())).encode()) ==
            "d061ca9c0f1004db0c8388502647b9b6689eb309cb4bd868de2c627ecc5ded15", "review changed type cases")
    for key, line, bad, _, good, _ in cases():
        if line:
            kind = "diagnostic" if key.startswith("invalid_") else "retry-reference"
            require(key not in prior | reserved and table[key] == (line, kind, "-"), key)
            prior.add(key)
        for source in (bad, good):
            require(source.encode() not in seen, (key, source))
            seen.add(source.encode())
    require(table.keys() - prior == {"statement_newline/3", "statement_newline/4",
                                    "invalid_arguments/3", "invalid_replacement_field/11"}, "remaining arms")
    return table, reserved, prior, seen


def check(exe, path, raw, flags, message):
    requests, reports = [], []
    tree, syntax, _ = reference(raw, "exec", flags | ast.PyCF_ONLY_AST)
    code, error, _ = reference(raw, "exec", flags)
    valid = message is None
    require((tree is not None) == (code is not None) == valid and error == syntax, (raw, flags))
    if not valid:
        category = "IndentationError" if message.startswith(BLOCK) else "SyntaxError"
        require(error["category"] == category and error["msg"] == message, (raw, flags, error))
    for lane, bit in (("syntax", ast.PyCF_ONLY_AST), ("diagnostic", 0)):
        mask = flags | bit
        status, sample = invoke(exe, path, "frontend", "exec", "12", str(mask))
        require(status == ("ok" if valid else "refused"), (raw, mask, status))
        codeflags = code.co_flags if valid and not bit else 0
        if valid:
            expected = oracle.tree(tree)
            require(compare_tree(expected, sample) == "match", (raw, mask, "tree"))
            require(sample["valid"] and sample["code_flags"] == codeflags, (raw, mask, "flags"))
            expected["fields"]["body"][0]["attributes"]["end_col_offset"] += 1
            require("end_col_offset" in compare_tree(expected, sample), "missed range mutation")
        extra = [str(flags)] if flags else []
        status, wire = invoke(exe, path, lane, NAME, "exec", *extra)
        require(status == "ok", (status, raw))
        actual = json.loads(wire, object_pairs_hook=oracle.unique)
        require(compare_issue(error, status, actual) == "match", (raw, mask, actual, error))
        if error:
            for change in ({"msg": "changed"}, {"offset": error["offset"] + 1}):
                require(compare_issue(error | change, status, actual) != "match", (raw, mask))
        requests.append((raw, "exec", 12, mask, valid, valid, codeflags))
        reports.append(wire)
    return requests, reports


def native(stage, exe):
    path = stage / "input.py"
    lanes = {0: ([], []), ast.PyCF_TYPE_COMMENTS: ([], [])}
    records = []
    for _, _, bad, message, good, control in cases():
        for source in (bad, good):
            raw = source.encode()
            path.write_bytes(raw)
            records.append((raw, further.token_wire(exe, path, raw)[0]))
            for flags, (checks, trees) in lanes.items():
                expected = (message if flags else control) if source == bad else None
                checks.append(check(exe, path, raw, flags, expected))
                if expected is None:
                    mask = flags | ast.PyCF_ONLY_AST
                    wire = subprocess.check_output([exe, path, "frontend", "exec", "12", str(mask)],
                                                   stdin=subprocess.DEVNULL, env=ENV, timeout=10)
                    tree, _, _ = reference(raw, "exec", mask)
                    require(compare_tree(oracle.tree(tree), json.loads(wire, object_pairs_hook=oracle.unique))
                            == "match", "VM baseline")
                    trees.append((raw, wire))
    return lanes, records


def vm(lanes, records):
    default = further.vm(*lanes[0], records)
    checks, trees = lanes[ast.PyCF_TYPE_COMMENTS]
    # Keep the shared generated tests and original masks unchanged.
    tests = []
    for i in range(0, len(checks), 6):
        test = engine.vm_test(checks[i:i+6], i)
        call = 'input_issue(raw, "β-probe.py", mode, flags == 0)'
        require(test.count(call) == 1, "VM diagnostic helper changed")
        tests.append(test.replace(call, 'type_input_issue(raw, "β-probe.py", mode, flags == 4096)'))
    for i in range(0, len(trees), 3):
        test = arms.tree_test(trees[i:i+3], i)
        require(test.count(".Exec, 12, 1024") == 1, "VM tree helper changed")
        tests.append(test.replace(".Exec, 12, 1024", ".Exec, 12, 5120"))
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        engine.run_vm(Path(tmp), "namespace coral\n" + "\n".join(tests), len(tests))
    typed = dict(requests=sum(len(entries) for entries, _ in checks), trees=len(trees))
    require(default == dict(requests=24, trees=9, token_streams=12), default)
    require(typed == dict(requests=24, trees=6), typed)
    return dict(default=default, typed=typed)


def main():
    oracle.reference()
    table, _, prior, _ = inventory()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp).resolve()
        lanes, records = native(stage, arms.build_adapter(stage))
    print(json.dumps(dict(vm=vm(lanes, records), witnessed=len(prior),
                          remaining=Counter(table[k][1] for k in table.keys() - prior),
                          witnesses=[key for key, line, *_ in cases() if line])))


if __name__ == "__main__":
    main()
