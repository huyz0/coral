# M1-13 source fidelity exit audit

Base `30ae4fb0291f5f63d3155d50d629ef938a554727`. The original
[twelve work packages](../plans/m1.md) remain complete. This separate
audit follows the [milestone criteria](../plan.md) across their boundaries.
Keep [the earlier qualification](m1-12-qualification.md) as historical
evidence. Its limitations remain visible until independently resolved.

## Source observations

The [reachability checks](m1-12-reachability.md) preserve every inventory
member. The source counts are 585/587 grammar alternatives, 655/807 schema
states and 62/70 token labels. The other two productions are shadowed by
ordered choice. The 119 absent integers and 33 empty sequences have direct
construction checks. The byte-token API cannot emit the eight internal
labels. No isolated action, construction or internal label earns source
credit.

The strict scanner, public tokenizer and compiler answer different questions.
The 48 map cases now include three comment recovery cases. Of 108 original
tokenizer inputs, 106 supply streams with 753 records. Two fail in the
reference tokenizer. Of 51 distinct authored qualification inputs, 50
supply streams with 543 records. One has no reference stream. Retain all
three exceptions as separate observations. The field retry set keeps all
36 streams, including 12 that the strict scanner still refuses. Signature,
field and layout negatives continue to run independently.

## Earlier refusal inventories

[Foundations](../../tests/frontend/qualification/foundations.py) imports
the original cases. It compares all 143 M0 parser inputs through the wider
frontend. The 135 legal inputs include assignment, power, a float and a
129-step unary chain that the restricted evaluator cannot run. The eight
syntax errors require full exception records under both masks. Preserve
the M0 tree and CLI expectations unchanged.

For eval, simple statements, compound statements, definitions, imports and
patterns, retain respectively 176, 104, 111, 83, 92 and 106 syntax
refusals. The selection includes nine explicit flag requests compared
through the configured mode adapter. Preserve each original group and
count cross-group overlaps per inventory. The diagnostic replay adds 18
numeric f-string probes and eight NUL precedence probes. The earlier tree
comparisons still exclude invalid inputs because no reference tree exists.

The first diagnostic sweep found 80 differences among unflagged inputs
before correction. Examples include a decimal literal exceeding the 4,300
digit conversion limit, the span of a grouped annotation target, an
invalid complex pattern, the spelling of a normalized conversion name,
and trailing whitespace in interactive input. A second sweep found one
remaining interactive margin mismatch. The replay parser now consults a
fresh scanner for that margin. The mode adapter groups the 18 flagged
observations into two VM tests to retain the harness minimum of two tests.

## Modes, flags and warnings

[Mode diagnostics](../../tests/frontend/qualification/mode_diagnostics.py)
preserve all 1,938 requests plus two feature-selector argument errors.
There are 1,260 successful requests and 680 exceptions. Of these errors,
652 previously had only generic refusals, 26 were context failures and
two came from the wrapper. Another 727 probes exercise boundaries,
caller flags, signed masks and optimization arguments. The adapter
projects the relevant argument behavior in Blood. Python object wrappers
and running caller frames remain runtime work.

[Warning events](../../tests/frontend/qualification/warning_events.py)
check category, message, position, ordering and escalation for 118
examples with two masks and six filters. The original 36 observations and
five deliberate perturbations remain separate. Source-level warning
comparison does not implement the runtime warnings module.

## Reproduction

Use Blood 0.0.25, Clang 19.1.7 and CPython 3.12.16 for the oracle.
Bootstrap with `scripts/setup-blood.sh`. Run `scripts/coral doctor`,
`scripts/coral docs`, `scripts/coral check`, `scripts/coral verify`,
`scripts/coral bench` and `scripts/coral qualify` separately on clean
sources. Keep the [upstream discovery](m1-12-upstream.md) and reachability
replays in the isolated workspace with the pinned source distribution.
The oracle never supplies execution services to Coral.

## Independent challenge and corrections

The first combined implementation was `36a049d9fdf34d0c8d6af443c0105102a21ebfcd`.
The [codec audit](m1-codecs.md) records the registry, all 551 tokenizer
observations per engine and the remaining service boundaries. The
[upstream replay](m1-12-upstream.md) retains the 1,052 modules. Of these,
1,043 produced trees and 1,035 compiled. Nine failed syntax checks and
eight more failed contextual checks. The test compiles without executing
the modules.

The reviewer froze two batches of 40 modules and 40 single deletions.
The first originals overlapped the expanded discovery inventory, so
the reviewer froze a disjoint second set. At `bff62bf` one of 160 inputs
missed the comma hint and span in both compiler modes. In `(x[])` the
oracle highlights `x[]`. Revision `27ff64d` corrected the diagnostic.
The reviewer accepted all 160, then 12 fresh modules and their 12 edits
and 80 comma controls. Of 92 deletions, 14 + 8 + 5 remained legal.
Only 52 originals and their 52 edits count as disjoint from discovery.
The [regression suite](../../tests/frontend/qualification/list_adjacency.py)
keeps 70 inputs, 140 mode comparisons per engine and 120 CLI checks.

The [mixed depth replay](../../tests/frontend/qualification/prefix_context.py)
retains 120 paths including 52 prior differences and adds 60 compositions
at each of 4 and 8 MiB. Keep the 90 unary and 292 display cases per
budget separate. Unknown grammar paths use conservative stack accounting.
The [type list controls](../../tests/frontend/qualification/type_defaults.py)
cover 128 inputs with two masks. Independent review accepted 307 checks
including the four earlier type list failures.

An earlier verification attempt exceeded the 60-second VM oracle limit.
Two invocations in the same workspace also exceeded it. Each partition
now uses its own copy of the source under one shared 60-second deadline.
The oracle checks 58 and 57 executed cases separately, with the unchanged
115-case digest and independent native comparison. The reviewer confirmed
14 injected failures propagated. The superseded qualification preview
was interrupted after the holdout failure. Neither attempt earns credit.

## Shared-host measurements

Linux 6.18.64, AMD EPYC 9V74, logical CPUs 0–4, glibc 2.41.
The [protocol](../plans/performance.md) smoke gate and paired study
measure fresh processes with warm caches. Three sessions used seeds
1201 through 1203, randomized workload and engine order, three warmups
and 100 measured rounds each. All 16 inputs passed preflight and all
15,600 measured requests matched status and stream digests. No exclusions.
The launcher times spawn through exit using a monotonic clock and wait4.
Validation of bytes, output and files occurs outside the timed interval.

The adapter includes input and JSON serialization. Nest wraps x in n pairs
of parentheses, chain appends n additions of x, dense repeats
`print((2+3)*4)` on n lines and bad appends `print(1+)` to dense.
Rates divide public records or AST nodes including context and operator
nodes by median seconds. Times are median/p95 milliseconds.

| Input | Records/s | Nodes/s | Tokens ms | Tree ms | Diagnostic ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| bad-128 | – | – | – | – | 1.533/2.984 |
| bad-16 | – | – | – | – | 1.147/2.479 |
| bad-32 | – | – | – | – | 1.235/2.479 |
| bad-64 | – | – | – | – | 1.342/3.047 |
| chain-128 | 159651 | 437402 | 1.629/2.986 | 1.180/2.160 | – |
| chain-16 | 35149 | 66120 | 1.024/2.278 | 1.028/2.050 | – |
| chain-32 | 62650 | 122795 | 1.085/2.007 | 1.075/2.426 | – |
| chain-64 | 108481 | 242536 | 1.217/2.453 | 1.072/2.065 | – |
| dense-128 | 666587 | 714625 | 2.115/4.322 | 1.972/3.581 | – |
| dense-16 | 158446 | 146799 | 1.123/2.026 | 1.206/2.948 | – |
| dense-32 | 274525 | 263306 | 1.289/2.843 | 1.341/2.877 | – |
| dense-64 | 425532 | 441255 | 1.659/3.475 | 1.598/3.455 | – |
| nest-128 | 170472 | 3605 | 1.525/3.246 | 1.109/2.556 | – |
| nest-16 | 35262 | 4009 | 1.021/1.999 | 0.998/2.389 | – |
| nest-32 | 62723 | 3882 | 1.084/2.411 | 1.030/2.177 | – |
| nest-64 | 110735 | 3774 | 1.192/2.228 | 1.060/2.178 | – |

File launches compare previous release, candidate and isolated CPython
on identical work. Ratios divide the named engine time by candidate time.
Brackets show 95% bootstrap intervals from 2,000 resamples of paired
log ratios within sessions. Each of the eight workloads has equal weight.

| Input | Base ms | Candidate ms | Oracle ms | Base ratio | Oracle ratio | Candidate CPU median ms | Median RSS KiB base / candidate / oracle |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| bad-128 | 1.246/2.384 | 1.292/2.243 | 15.087/28.824 | 0.988 [0.953, 1.029] | 11.847 [11.438, 12.279] | 1.1995 | 1868 / 2356 / 8932 |
| bad-16 | 1.078/2.591 | 1.127/2.454 | 12.391/27.062 | 0.965 [0.918, 1.013] | 10.807 [10.324, 11.282] | 1.0555 | 1732 / 2232 / 7908 |
| bad-32 | 1.119/1.909 | 1.161/3.030 | 12.940/28.009 | 0.919 [0.878, 0.961] | 10.815 [10.375, 11.280] | 1.084 | 1724 / 2236 / 8164 |
| bad-64 | 1.154/2.302 | 1.189/2.370 | 13.739/23.925 | 0.966 [0.922, 1.013] | 11.283 [10.892, 11.692] | 1.0975 | 1724 / 2236 / 8420 |
| dense-128 | 1.237/2.665 | 1.288/3.215 | 13.962/26.385 | 0.956 [0.915, 0.999] | 10.388 [9.990, 10.796] | 1.2025 | 1804 / 2284 / 8292 |
| dense-16 | 1.090/2.807 | 1.067/2.472 | 12.378/24.652 | 1.010 [0.962, 1.059] | 11.287 [10.798, 11.822] | 0.9895 | 1676 / 2136 / 7524 |
| dense-32 | 1.110/2.628 | 1.155/2.558 | 12.660/23.873 | 0.974 [0.924, 1.025] | 11.094 [10.593, 11.587] | 1.0435 | 1676 / 2136 / 7652 |
| dense-64 | 1.147/2.599 | 1.178/3.344 | 13.170/28.665 | 0.964 [0.919, 1.012] | 10.951 [10.477, 11.441] | 1.0905 | 1676 / 2100 / 7908 |

Base geometric mean 0.968 [0.952, 0.984].
Oracle geometric mean 11.052 [10.893, 11.211].

The base is `30ae4fb`. The candidate took about 3.3% longer overall.
Median peak RSS grew by 424–512 KiB. All eight workloads exceeded the
5% investigation threshold for median and p95 RSS in all three sessions.
GNU size reports 5,013,525 bytes of text and read-only data versus
2,425,862 previously. Embedded codec tables account for much of the
binary growth. The RSS measurements cannot isolate their contribution.

For bad-32 the candidate/base p95 time ratios were 1.581, 1.729 and
1.494. Three additional sessions pinned to CPU 2 with 500 measured
pairs per input and three warmups produced base/candidate p95 times of
2.240/2.634, 2.801/2.879 and 1.703/1.796 ms. The magnitude varied.
Keep the tail latency and memory regressions open for dedicated-host
qualification. No steady-state throughput conclusion follows.

Both scaling runs retained 30 comparable and five unsupported observations
out of 35. The deliberate mutation produced one failure and invalidated
the entire comparison. Execution beyond the restricted evaluator, runtime
caller and warning state, arbitrary resource limits and general codec
services remain outside this frontend result.

## Handler correction after the first gate run

The six gates on `b47af67` passed, but a separate upstream replay
caught one wrong message in 1,204 fixtures. The interactive example
in test_syntax.py line 1233 ended a try suite without a handler.
An EOF check after dedent took precedence over the missing handler.
Revisions `70054e2` and `be5db08` recover the specific error while
checking whether unfinished whitespace prevents the required dedents.

[Handler replay](../../tests/frontend/qualification/handler_eof.py)
retains 120 byte inputs across two modes, 60 decoded strings and
90 nested margins. VM checks cover both masks for all 210 byte inputs.
The independent reviewer accepted 96 initial probes, 90 nested controls
and 48 fresh cases under both masks. The 26 initial and ten nested
differences are included in these counts.

The corrected implementation is `192f12feb59f578b72a663149fa3f83c2f9343a2`.
The original timing table above remains evidence for the earlier build.
On the same 16 inputs, another 15,600 measured launches matched all
statuses and output digests. The previous release divided by the corrected
build yielded 0.983 [0.969, 0.996] and CPython divided by the corrected
build yielded 11.492 [11.308, 11.673] for the eight CLI workloads.
The corrected build took about 1.7% longer than the previous release.
All eight workloads still triggered median and p95 RSS investigation.
Median peak RSS increased by 452–482 KiB. The corrected binary has
5,016,653 bytes of text and read-only data by GNU size.

Dense-16 triggered p95 time investigation at candidate/base ratios
1.161, 1.309 and 1.155. Pinned repeats gave base/candidate p95 times
of 1.249/1.495, 2.261/2.101 and 1.618/1.628 ms. This repeat did not
establish a consistent slowdown. Retain both timing studies and the
dedicated-host requirement. The scaling inventory and negative control
kept their original outcomes.

## Exit decision

Accept M1 for the pinned source fidelity inventory once the six gates,
39 supplemental suites, reachability and upstream comparisons pass on
the reviewed implementation. Publication requires an independent verdict
on the combined tree. The gate reports and private review evidence travel
with the recovery archives. Keep the original twelve tasks and this
cross-cutting audit separate. The decision covers the measured frontend
and the documented impossibility results. It gives no project-wide
compatibility percentage or dedicated-host performance qualification.
