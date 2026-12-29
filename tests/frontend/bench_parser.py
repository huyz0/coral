"""Reproduce M1-08 review pairs on Linux. Supply two verified release builds."""
import argparse
import hashlib
import json
from pathlib import Path
import random
from statistics import median
import subprocess
import sys
import tempfile
import time


def run(binary, source, output, expected, memory):
    with output.open("wb") as sink:
        start = time.perf_counter_ns()
        with subprocess.Popen([binary, source], stdout=sink, stderr=subprocess.PIPE) as p:
            hwm = 0
            if memory:
                status = Path(f"/proc/{p.pid}/status")
                deadline = time.monotonic() + 10
                while p.poll() is None:
                    if time.monotonic() > deadline:
                        p.kill()
                        raise TimeoutError(binary)
                    try:
                        fields = status.read_text().splitlines()
                    except (FileNotFoundError, ProcessLookupError):
                        break
                    for line in fields:
                        if line.startswith("VmHWM:"):
                            hwm = max(hwm, int(line.split()[1]))
                            break
            try:
                _, stderr = p.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()
                raise
            elapsed = time.perf_counter_ns() - start
    if (p.returncode, output.read_bytes(), stderr) != expected:
        raise ValueError((binary, source, p.returncode, stderr[:200]))
    if memory and not hwm:
        raise ValueError(f"no VmHWM sample for {binary}")
    return hwm if memory else elapsed


def measure(folder, binaries):
    rng = random.Random(804)
    source, output = folder / "case.py", folder / "out"
    report = {"sha256": {k: hashlib.sha256(v.read_bytes()).hexdigest()
                         for k, v in binaries.items()}, "seed": 804}
    for key, suffix in (("valid", b""), ("malformed", b"print(1+)\n")):
        raw = b"print((2+3)*4)\n" * 20_000 + suffix
        source.write_bytes(raw)
        expected = ((1, b"", b"blood failure: coral.EvalError\n") if suffix
                    else (0, b"20\n" * 20_000, b""))
        oracle = subprocess.run([sys.executable, "-I", source], capture_output=True, timeout=10)
        if (oracle.returncode, oracle.stdout) != expected[:2] or (
                b"SyntaxError" not in oracle.stderr if suffix else bool(oracle.stderr)):
            raise ValueError("unexpected CPython status, stdout or diagnostic")
        data = report[key] = {"source_sha256": hashlib.sha256(raw).hexdigest()}
        # The historical baseline emits the generic evaluator failure.
        by_binary = {"base": expected, "candidate": (oracle.returncode, oracle.stdout, oracle.stderr)}
        for label, binary in binaries.items():
            run(binary, source, output, by_binary[label], False)
        for metric, pairs in (("ns", 30), ("kib", 5)):
            results = data[metric] = []
            for _ in range(pairs):
                order = list(binaries)
                rng.shuffle(order)
                results.append({k: run(binaries[k], source, output, by_binary[k], metric == "kib")
                                for k in order})
            data[metric + "_median"] = {k: median(row[k] for row in results) for k in binaries}
            data[metric + "_paired_ratio"] = median(row["candidate"] / row["base"]
                                                    for row in results)
    return report


if __name__ == "__main__":
    if not sys.flags.isolated or sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 16):
        raise ValueError("requires isolated CPython 3.12.16")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir="build") as folder:
        print(json.dumps(measure(Path(folder), {k: v.resolve() for k, v in vars(args).items()})))
