# M1-12 valid nested keys and inert files

Base `9adee436c87717b73fe8236c59fb8d15adc394ef`. The
[extended diagnostic comparison](m1-12-zero-diagnostics.md) recorded
three parseable key inputs without trees and eight successful file
programs refused by the evaluator. This comparison checks those
observable results separately from the absence of a diagnostic.

## Singleton enclosures

The recursive budget stays at 128 and the scanner limit stays at
200 open delimiters. At the midpoint, the previous implementation
used the number of remaining openers to decide whether to collapse
a run. It did not account for the cost of parsing the innermost key.
The first repair `48f6a0d` reserved two extra descents. Independent
review still found a refusal for `{not(not x): 1}` inside 125 pairs
of parentheses. The correction `c721715` uses the existing explicit
stack whenever two or more outer singleton frames can share a
descent. It preserves the ordinary innermost parse and bounded
lookahead. No nesting or stack limits were raised.

The 414 original inputs retain their pinned order and digest. At
each of 4 and 8 MiB, valid tree and compile comparisons improve
from 54/57 to 57/57. The 357 invalid inputs remain rejected with
matching syntax and compile errors and matching file and command
results. The VM checks 828 requests against native classification,
flags and diagnostic bytes. It does not compare all tree fields.
Thirty additional operand controls compare native trees, compile
results, tokens and both diagnostic masks at each stack budget.

## Inert file execution

The evaluator accepts top-level sequences of pass statements and
try statements whose protected, handler, else and finally suites
contain only pass statements. The protected suite cannot raise an
application exception. A named handler therefore needs no lookup.
Both ordinary and starred handlers can use a simple name without
a binding. An ordinary bare handler must be last. The evaluator
validates the complete module before returning empty output.
Aliases, arbitrary exception expressions, nested control flow
and mixtures with printing remain outside this execution path.

The eight direct inputs pair a try/except* or try/finally body
with four malformed UTF-8 comment endings. The file oracle uses
the original bytes. The source and token lanes keep their existing
refusals. Changing the file result cannot earn token credit.

| Authored observation | Base | Revised |
| --- | ---: | ---: |
| Direct files | 92/100 | 100/100 |
| Distinct eligible files | 251/259 | 259/259 |
| File executions | 252/260 | 260/260 |
| Distinct eligible commands | 120/120 | 120/120 |
| Command executions | 121/121 | 121/121 |

The frozen prediction changed only the eight successful file results
and removed their refusal deltas. All 371 observations matched it.
Reversing just those changes restores the prior fingerprint.
The pre-integration negative check rejected the old runtime on
`direct-7-0`. The independent reviewer checked five altered ASTs
before subprocess execution and 24 fresh inert files.

* Base digest `b9f8319db45d3fd41965e1605562c59772c237519fc43dbed768a7f05e7afdba`
* Revised digest `c043c622875aad68d5655cdc66d67270ade63b1ad97df927b0d4ba6217ccb015`

## Verification

Independent review accepted the integrated production tree
`42a955a8b099c7a1766e5013f3d9ab79e0b7b7e8`. The 51 key probes
included 39 valid comparisons and 12 invalid controls. Another
200 boundary controls passed at both stack sizes. The merged check
also included 16 new runtime launches. The [prior diagnostic
studies](m1-12-zero-diagnostics.md) repeated in strict mode with
no losses or new differences. Prior unavailable results remain
uncredited.

Full verification caught a stale duplicate summary for the VM
selection in the authored manifest. The selection covers all 371
authored rows. Commit `94e17049d9eb3bbe5a92ce62ff09d85ca055652f`
changed only that summary. Review reconstructed both summaries and
the census from the archived rows and caught five negative controls.
The existing 802 VM requests include 736 distinct requests.

Run `scripts/setup-blood.sh`, `scripts/coral doctor`, `scripts/coral verify`,
`scripts/coral bench` and `scripts/coral qualify`. All 32 verification
steps passed with Blood 0.0.25, Debian Clang 19.1.7 and CPython
3.12.16 as the reference. The 1,372 standard-library observations,
96 VM requests and stack checks passed. Repeat the 36 supplements
from the previous comparison, including the extended
`adverse_nesting.py`, then run
`python3 -ISB -X utf8 tests/frontend/qualification/inert_try.py`.
All 37 passed. The last checks the eight files, 52 generated successful
launches, 32 atomic refusals, ten invalid launches and 50 VM cases.
An expected refusal verifies isolation and receives no execution credit.

## Shared-host measurements

The verified release SHA-256 is
`75c51bea38392aac709d6028e2b62fef5dcf4a1c5fb27d231a4c4cee3d0ba273`.
Startup-inclusive bench medians over ten samples were 1.677 ms for
Coral and 13.376 ms for CPython on startup_print, and 1.904 ms and
15.529 ms respectively on arithmetic_100. The recovery archive keeps
both releases' bench reports and the following separate file study.

Each study used three sessions on shared Linux x86-64, three warmups
and 100 measured fresh processes per engine and workload per session.
A fixed seed shuffled workloads and engine order. A separate launcher
used the monotonic clock through child exit and collected process CPU
and peak RSS with wait4. The harness checked input hashes, exit,
stdout and stderr. CPython used isolated mode. Both studies retained
3,000 measured observations each. On the two new file paths the base
executable refused during preflight, so it has no comparable timings.
The repeat used identical binaries, workloads and seeds.

| File | Study | Coral median / p95 ms | CPython median / p95 ms | Median peak RSS KiB Coral / CPython |
| --- | --- | ---: | ---: | ---: |
| except* | First | 1.648 / 5.210 | 17.418 / 36.121 | 1826 / 7208 |
| except* | Repeat | 1.495 / 4.948 | 17.959 / 37.815 | 1796 / 7208 |
| finally | First | 1.672 / 5.953 | 17.391 / 35.960 | 1820 / 7208 |
| finally | Repeat | 1.531 / 4.645 | 17.469 / 35.265 | 1792 / 7208 |

The paired geometric mean of base time divided by candidate time
is below one when the candidate takes longer. Intervals are the
central 95% of 2,000 bootstrap replicates resampled within sessions.

| Control | Study | Ratio and interval | Median peak RSS KiB base / candidate |
| --- | --- | ---: | ---: |
| pass | First | 0.959 (0.899–1.026) | 1652 / 1620 |
| pass | Repeat | 0.952 (0.892–1.013) | 1652 / 1620 |
| print(0) | First | 0.901 (0.839–0.965) | 1520 / 1620 |
| print(0) | Repeat | 0.959 (0.898–1.027) | 1536 / 1620 |

The first print study showed a slowdown. The repeat wall-time
interval includes one. Print median peak RSS increased 100 KiB and
84 KiB respectively. Retain the independently reviewed correctness
repair and profile this cost on a dedicated host. These are
exploratory process measurements. Interpreter throughput, sustained
tail latency and dedicated-host RSS remain unqualified.

## Remaining limits

M1-12 stays active. Source grammar credit remains 585/587 with the
two interactive cases. Earlier PEG alternatives still shadow
`invalid_arguments/3` and `invalid_replacement_field/11`. The isolated
experiment cannot earn source credit. The AST index retains 655/807
source observations plus 152 separately constructed states. The latter
comprise 118 absent integer end positions, one absent import level
and 33 empty lists required to be nonempty by source grammar.
No additional source witness was identified. Keep previous encoding,
token, resource, warning and runtime limits, including the 257-step
refusal. This slice does not implement general exception execution.
