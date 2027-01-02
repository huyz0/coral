"""Run after correctness checks. Batch timings include one launch per sample."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import random
import statistics
import sys
import tempfile
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import build_adapter, launch, require, ROOT

# Work is fixed for each process and verified outside timing.
TEXT = {"bytes": "abc\n"*4096, "unicode": "aé漢🌊"*4096,
        "integer": "1234567890"*32, "dispatch": "x"*1023,
        "cost": "print((2+3)*4)\n"*32}
SEEDS = (2201, 2202, 2203)


def run(adapter, path, key, n, count=False):
    start = perf_counter_ns()
    code, data, err = launch(adapter, path, key, str(n), "count" if count else "off")
    elapsed = perf_counter_ns()-start
    require(not code and not err, (key, code, err))
    record = json.loads(data)
    require(record["repeats"] == n, "batch size")
    text = TEXT[key]
    if key == "cost":
        stats = record["stats"]
        units = stats["instructions"]
        require(units == 32*7+1 and record["output_bytes"] == n*32*3 and
                not record["errors"] and record["pool_entries"] >= 4*n and
                record["sites"] == ([n]*units if count else []) and
                stats["counter_bytes"] == (8*units if count else 0), record)
    else:
        units = len(text) + int(key == "dispatch")
        per = {"integer": len(str(int(text))) if key == "integer" else 0,
               "bytes": text.count("\n"), "dispatch": units, "unicode": sum(map(ord, text))}
        require(record == dict(kind=key, units=units, repeats=n, checksum=per[key]*n), record)
    return {"elapsed_ns": elapsed, "ns_per_unit": elapsed/(units*n), "count": count, "result": record}


def study(adapter, stage, out):
    def save(row):
        print(json.dumps(row), file=out, flush=True)

    save({"sha256": hashlib.sha256(adapter.read_bytes()).hexdigest(), "seeds": SEEDS,
          "affinity": sorted(os.sched_getaffinity(0)), "python": sys.version,
          "work": {k: hashlib.sha256(v.encode()).hexdigest() for k,v in TEXT.items()}})
    paths = {k: stage / f"{k}.txt" for k in TEXT}
    batches = {}
    for key, text in TEXT.items():
        paths[key].write_bytes(text.encode())
        n = 16
        while True:
            row = run(adapter, paths[key], key, n)
            save(dict(key=key, phase="calibration", **row))
            if row["elapsed_ns"] >= 300_000_000:
                break
            n *= min(16, max(2, math.ceil(300_000_000/row["elapsed_ns"])))
            require(n <= 2**30, "calibration stalled")
        batches[key] = n
    for seed in SEEDS:
        rng = random.Random(seed)
        for key in rng.sample(list(TEXT), len(TEXT)):
            values = []
            for j in range(-1, 30 if key == "cost" else 5):
                measures = {}
                for counter in (rng.sample([False, True], 2) if key == "cost" else [False]):
                    row = run(adapter, paths[key], key, batches[key], counter)
                    save(dict(key=key, seed=seed, index=j, phase="warmup" if j < 0 else "sample", **row))
                    measures[counter] = row["ns_per_unit"]
                if j >= 0:
                    values.append(measures)
            print(seed, key, "median ns/unit", statistics.median(x[False] for x in values))
            if key == "cost":
                print("counter on/off median", statistics.median(x[True]/x[False] for x in values))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=argparse.FileType("x"))
    parser.add_argument("--adapter", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        stage = Path(folder)
        study(args.adapter or build_adapter(stage), stage, args.output)
