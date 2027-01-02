# M2 execution regression and measurement

From a trusted repository root with the pinned toolchain, select
CPython 3.12.16 and run the following commands. Use a new output
directory on every run.

```sh
scripts/coral doctor
scripts/build.sh
mkdir build/core-study
python3 -ISB tests/execution/check.py --raw build/core-study/traces.jsonl
python3 -ISB tests/execution/profile.py build/core-study/batches.jsonl
```

The Python harness runs only the fixed [programs](programs.py) and
[arithmetic cases](../../scripts/oracle.py). It checks their combined
digest before executing the main matrix. The oracle runs in separate
processes for CLI observations. The isolated test process also catches
exceptions from the same trusted sources to compare their types,
messages, typed arguments, context, explicit cause and suppression.
A UTF-8 stream with surrogateescape models stdout for that comparison.
The Blood runtime has no Python dependency.

The test-only adapter links the same Blood implementation as the CLI.
For each mode, compare status and both streams to the oracle, then run
the cross product of pause and counting. Compare every instruction
event, including source range, live root count, stack depth, exception
transfer and output length. Check constant, operator and call locations
against the set of pinned AST byte spans. The machine unit tests also
check exact operation locations and reject malformed raw programs.
The raw JSONL format is an array per observation with case ID, mode,
pause, counting and the full report. No raw events are needed in the
production CLI.

Keep the bounded API refusals as controls after promoting supported
CLI inputs to positive comparisons. The separate subclass controls
record unavailable user-defined dispatch. A newly passing control
requires a reviewed migration. Neither group contributes positive
Python compatibility credit.

## Reading the batch profile

The optional profiler uses the same release adapter. Every sample
includes process startup, reading the file, a single preparation step,
all repetitions, encoding the report and process exit. It times with
the parent monotonic clock and consumes and checks the report outside
the interval. It records calibration samples, one warmup per condition
per session, then five samples per primitive or 30 randomized pairs
with counting enabled and disabled. Seeds are 2201, 2202 and 2203.
Compare medians and preserve the raw records. Batches target at least
300 ms in calibration. Inspect shorter samples before interpretation.

* Dispatch repeats a verified stream of 1,023 no-ops and one halt.
* Byte scanning counts newline bytes. Unicode traversal sums decoded
  code points. Integer conversion parses and formats 320 decimal digits.
* Arithmetic parses and verifies 32 print expressions once per batch.
  Each repetition constructs a fresh frame, interprets all operations
  and buffers output. Site counters persist within each batch only.
  The script checks output length, error count and every site count.
  Report logical instruction and metadata payloads separately from RSS.

These are within-Coral diagnostics on trusted workloads. The separate
[performance plan](../../docs/plans/performance.md) governs comparative
speed claims and dedicated-host p95 and RSS qualification.
