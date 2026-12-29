# M1 performance and long expression review

Measured [9d7c1fb](https://github.com/huyz0/coral/commit/9d7c1fbaabcb367a158936125b3e26526dfa1960)
on shared Linux x86-64 with Blood 0.0.25, Clang 19.1.7 and isolated
CPython 3.12.16. Release SHA-256 prefixes were 2fc59b4c44a5 for Coral and
d167e4565981 for the historical M0 evaluator at 6180ac0. Independent
review checked all 21 local evidence checksums, inspected the paired
driver and reproduced the complete summary from the raw samples. The
coordinator reran the long-chain probes separately. No runtime change.

## Whole process comparison

Use the [parser benchmark inputs](../../tests/frontend/bench_parser.py).
The valid file contains 20,000 copies of `print((2+3)*4)` followed by LF.
Require status zero, empty stderr and 20,000 lines of 20. For the malformed
version append `print(1+)` and LF. Both engines refuse it without stdout.
Coral emits EvalError and CPython reports SyntaxError at line 20001.
Exclude that CPython comparison from speed ratios.

Three consecutive sessions on one host used seeds 804–806, randomized
comparator and execution order, warm caches and fresh processes. Per
input and comparator each session used one warmup, 34 timed pairs and
six separate Linux VmHWM pairs. The driver checked both streams and
status after each process and detected one corrupted expectation per
session. Timing includes startup, compilation, execution, output and
exit. Memory sampling can miss peaks.

| Valid file | Median wall ms | Exploratory p95 ms | Median sampled peak KiB |
| --- | ---: | ---: | ---: |
| CPython | 161.881 | 346.898 | 84556 |
| Coral paired with CPython | 26.688 | 42.412 | 21612 |
| M0 | 3.739 | 6.996 | 1792 |
| Coral paired with M0 | 28.640 | 36.609 | 21626 |

The CPython / Coral ratio of wall medians is 6.07. The geometric mean
of individual paired ratios is 6.391 (95% bootstrap interval 5.937–6.868).
Coral / M0 paired geometric means were 7.269 for wall time (6.831–7.699)
and 12.087 for peak RSS (12.070–12.105). Intervals use 5,000 resamples
within sessions, seed 919. Retain outliers. Intervals omit cross-host
variation. The [M0 regression](m1-08-review.md) remains open. One program
does not qualify steady throughput or whole-interpreter performance.

## Priorities before M1-12

Instrumented runs used seven trials after warmup. Allocation requests
include vector growth. They measure a different quantity from resident memory.

1. Profile compact AST storage and shared call argument ranges. The dense
   module has 140,000 expressions and 20,000 statements. The arena reserved
   19,201,136 bytes. Scanning and tree creation after reservation took
   16.26 ms versus 2.89 ms for evaluation. Preserve complete parsing,
   argument order, identity and UTF-8 locations.
2. Bound parser windows across trivia and nested f-string modes. A run of
   20,000 comments generated 40,002 tokens in one fill. A single 10,000-field
   f-string reached 30,005 records before refusal. Check refill and rewind
   at 255–257, including comments, CRLF, debug text and late failures.
3. Compare density-aware reservation on sparse modules. One print after
   20,000 comments reserved 19,202,096 bytes with only 8 KiB immediate RSS
   growth. Retest dense inputs and measure allocation and RSS separately.

## Flat addition chain discrepancy

Reproduce after `scripts/build.sh`. Run in fresh processes at the default
recursion limit. Keep AST construction, compilation and CLI outcomes separate.

```sh
python3 -I - <<'PY'
import ast, pathlib, subprocess, sys, tempfile
assert sys.version_info[:3] == (3, 12, 16) and sys.getrecursionlimit() == 1000
with tempfile.TemporaryDirectory(dir="build") as folder:
    path = pathlib.Path(folder) / "chain.py"
    for n in (1024, 2048, 10000):
        source = "print(0" + "+1" * n + ")\n"
        path.write_bytes(source.encode())
        for flags in (ast.PyCF_ONLY_AST, 0):
            try:
                compile(source, "chain.py", "exec", flags=flags)
                print(n, flags, "accepted")
            except RecursionError as error:
                print(n, flags, type(error).__name__, str(error))
        for args in (["-c", source], [path]):
            for cmd in ([sys.executable, "-I"], ["build/coral"]):
                p = subprocess.run(cmd + args, capture_output=True, timeout=10)
                print(n, len(args), cmd[0], p.returncode, p.stdout, p.stderr)
PY
```

Both CLI modes matched at 1,024 and 2,048. At 10,000 Coral exited zero
and printed 10000 with LF. CPython exited one with empty stdout and
`RecursionError: maximum recursion depth exceeded during compilation`.
AST-only compilation raised RecursionError during AST construction.
This is a difference, excluded from timing. M1-09 should vary expression
shape and length. M1-11 should qualify exception stage and diagnostics,
then M1-12 should repeat both entry points. These samples establish
neither a universal cutoff nor a root cause. Keep recursion settings
and build identity in the record.
