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
