# M1-08 · Parser performance review

**Revise before integration.** On Linux x86-64 with Blood 0.0.25 and Clang
19.1.7, isolated release builds of 6180ac0 and 47be94c reproduced the
worker hashes d167e4565981 and e5acde47cdf2 (SHA-256 prefixes). The candidate
passed its isolated native inventory with 127 AST matches, four unsupported
and six skips. Command and file matched 123 and 125 respectively, each with
six unsupported and six different diagnostics. The UTF-8 mutation was caught.

Write 20,000 copies of `print((2+3)*4)` each followed by LF. Repeat with
`print(1+)` and LF appended. One warmup, 30 fresh process pairs per file
on warm caches, order randomized with Python Random(804). Redirect stdout
to the same file, capture stderr, check exact bytes and status after timing.
Sample Linux VmHWM separately over five pairs. Medians on one shared host:

| File | Base ms | Candidate ms | Base KiB | Candidate KiB |
| --- | ---: | ---: | ---: | ---: |
| Valid | 2.984 | 52.277 | 1800 | 38268 |
| Invalid suffix | 3.405 | 50.842 | 1808 | 38272 |

The malformed suffix prevents evaluation yet retains most costs. Source
mapping, owned token strings and located arena nodes coexist during parsing.
Profile each phase and reduce avoidable allocations and lifetime overlap.
Keep complete parsing, byte locations and empty stdout on syntax failure.
Rerun against the integrated scanner and quantify residual costs under the
[performance protocol](../plans/performance.md). Sampling can miss peaks.
These exploratory measurements do not establish release throughput.

## Combined scanner check

With [layout](m1-04.md) and [literals](m1-05.md) in an isolated build,
the native inventories stayed unchanged. Both CLI modes accepted implicit
and explicit joins, refused float and hexadecimal arguments, and produced
no stdout on trailing syntax or indentation errors. For 300,000-byte files
of 20,000 identical lines, one warmup and ten runs gave median wall times
of 8.87 ms for `#1234567890123`, 39.48 ms for `x=1+2+3+4+5+6 ` and
69.63 ms for `print((2+3)*4)`, each line LF-terminated. The assignment
fails on the first name after scanning the entire file. Investigate token
allocation first. These workloads differ in token counts and output and
cannot isolate phase costs.

## Revision b698719 with M1-06

See [worker phase measurements](m1-08.md) for the scanner windows,
monotonic span lookup and evaluator scratch reuse. The combined release
hash starts with 2fc59b4c. The [comparison driver](../../tests/frontend/bench_parser.py)
gave the following medians under concurrent build load. Use the same
30-pair and five-sample protocol as above. All outputs were checked.

| File | M0 ms | Combined ms | M0 KiB | Combined KiB |
| --- | ---: | ---: | ---: | ---: |
| Valid | 4.708 | 34.759 | 1800 | 21620 |
| Invalid suffix | 4.151 | 30.021 | 1812 | 21648 |

A separate valid-file run compared isolated CPython 3.12.16 and the
combined CLI. Random(804) sampled both orders, one warmup, 30 timed pairs
then ten more pairs for Linux wait4 peak RSS. Both redirected stdout and
stderr to the same files. Verified status zero, empty stderr and exactly
20,000 lines of 20. Median wall time was 166.372 vs 28.754 ms, process
CPU 165.822 vs 28.067 ms and peak RSS 82.36 vs 21.04 MiB. The original
47be94c comparison gave 156.28 vs 57.12 ms and 81.90 vs 37.27 MiB.
Separate sessions cannot establish a paired improvement. These are
startup-inclusive measurements on one narrow workload.

The proposed 5% regression trigger remains exceeded against M0. Independent
review supports the correctness migration under the [performance policy](../plans/performance.md).
M0 skipped the required complete located tree and could report an evaluation
limit before detecting later invalid syntax. A complete tree necessarily
retains nodes through parsing, though its present cost is not a lower bound.
The worker measured a 44% peak reduction and over 60% wall reduction
against the prior integrated parser. Keep the residual regression open.
Before M1-12, profile compact arena payloads, optional end positions, long
comment and f-string windows and capacity estimates on sparse input.
Repeat on three sessions with held-out mixed modules. Reject any change
that drops location fidelity or permits evaluation before syntax checks.

Independent CLI probes used 47 through 55 CRLF print statements before a
Unicode multiline print, an invalid operand or a 35-field f-string. Both
entry points passed all 54 checks, including empty stdout on late rejection.
The f-string is valid but unsupported by the evaluator. VM and native
structural comparison remain distinct. Only native has the JSON adapter.

**Accepted for the bounded migration with performance debt open.**
Combined check, verify and bench passed. The first native run exhausted
the home cache. Repeating with HOME and XDG_CACHE_HOME on the workspace
passed 27 authored tests and 115 arithmetic cases per engine, native file
smoke, seven model comparisons and 131 parsed AST matches. Generic CLI
diagnostics still differ in eight cases per mode. UTF-8 offset corruption
was detected. Combined startup smoke medians were 1.522 and 1.722 ms.
