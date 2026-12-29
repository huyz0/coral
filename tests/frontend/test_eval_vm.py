"""VM eval classification, run with python3 -I. Native checks full ASTs."""
from collections import Counter
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import warnings

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_expressions import ROOT, inventory, oracle
from oracle import blood_counts


def generate():
    # Keep every source byte out of Blood syntax. Hex encoding also avoids
    # large arrays of numeric literals for the decimal boundary inputs.
    tests = ["namespace coral"]
    counts = Counter()
    for group, items in inventory():
        offsets = [0]
        data = bytearray()
        for i, item in enumerate(items):
            key, text = item if isinstance(item, tuple) else (f"{group}-{i}", item)
            raw = text.encode()
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", SyntaxWarning)
                ref = oracle.case(key, raw, "eval")
            parsed = ref["ast"]["status"] == "accepted"
            compiled = ref["compile"]["status"] == "accepted"
            if parsed != (group != "invalid") or compiled != (group not in ("invalid", "context", "scope")):
                raise ValueError(f"{key} unexpected CPython classification")
            data.extend(raw)
            offsets.append(len(data))
        if len(offsets) < 2:
            raise ValueError("empty VM group")
        size = len(offsets) - 1
        if group in ("invalid", "deferred"):
            counts["refused" if group == "invalid" else "unsupported"] += size
            check = "assert (try parse_eval(source_bytes(raw)?)) is .Err(_)"
        else:
            counts["accepted"] += size
            if not compiled:
                counts["compile_only"] += size
            check = f"""let tree = parse_eval(source_bytes(raw)?)?
        let .Expression(root) = tree.root else {{ assert false; return }}
        assert tree.arena.valid_call_keywords() == {str(group != 'context').lower()}
        assert tree.arena.valid_eval_context(root) == {str(group != 'scope').lower()}"""
        tests.append(f'''
test "eval classification {len(tests)}" {{
    let data = std.enc.hex_decode_vec("{data.hex()}")?
    let offsets: Vec<u64> = {offsets}
    for i in 0..{size} {{
        let raw = data[offsets[i]..offsets[i+1]]
        {check}
    }}
}}''')
    return "\n".join(tests), len(tests) - 1, counts


def check_vm(stage):
    code, groups, counts = generate()
    run_vm(stage, code, groups)
    return counts


def run_vm(stage, code, groups):
    for name in ("package.blood", "workspace.blood"):
        shutil.copy(ROOT / name, stage)
    shutil.copytree(ROOT / "src", stage / "src", ignore=shutil.ignore_patterns("*_tests.blood"))
    test = stage / "src/eval_inventory_tests.blood"
    test.write_text(code)
    env = runpy.run_path(str(ROOT / "scripts/coral"))["environment"]()
    proc = subprocess.run([ROOT / ".toolchain/blood", "test", test.relative_to(stage),
                           "--engine", "vm", "--json"], cwd=stage, env=env,
                          stdout=subprocess.PIPE, timeout=240)
    if not proc.stdout:
        raise ValueError(f"VM exited {proc.returncode} without a JSON verdict")
    result = json.loads(proc.stdout)
    if proc.returncode:
        failures = [(c["name"], c.get("observation"), c.get("refusal"))
                    for c in result.get("choices", [])
                    if c.get("observation", {}).get("stop") != "Complete" or c.get("refusal")]
        raise ValueError(f"VM classification failures: {failures or result.get('failed')}")
    blood_counts(result, "vm", groups)


if __name__ == "__main__":
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        print(json.dumps(check_vm(Path(folder))))
