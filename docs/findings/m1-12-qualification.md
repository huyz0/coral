# M1-12 independent qualification

The [work package](../plans/m1.md) measures the frontend and records its limits.
See the later [M1 exit audit](m1-exit.md) for follow-up evidence. The [ledger](../parity.md) retains missing
source witnesses, unsupported valid programs and separate runtime and resource
limits. The [original audit](m1-12.md) records the earlier baseline.

Base `940197ab41662b380b3dc7a27fdbc28534f0256f`, tested implementation
`76bfac7844ae595840ce4d65c4d26b3460083538`. Linux x86-64, Blood 0.0.25,
Clang 19.1.7 and CPython 3.12.16 as an independent oracle only.
No test denominator, timeout or acceptance threshold changed.

**Independent verdict — ACCEPT** for M1-12 at `76bfac7`. The reviewer
checked the six gate reports and 39 supplements, reconciled the inventories
and held-out evidence, and recomputed the timing tables and intervals.
This closes the independent qualification task. The [roadmap](../plan.md)
still requires the outstanding compatibility work before closing M1.

## Acceptance evidence

* The [structural audit](m1-12-structural-audit.md) reconciles 587 grammar
  alternatives. The 583 indexed witnesses and two interactive alternatives
  give 585 source witnesses. Ordered choice still shadows `invalid_arguments/3`
  and `invalid_replacement_field/11`. Their isolated tests earn no source
  credit. Of 807 schema states, 655 have source witnesses and 152 have
  construction tests only. The M2 handoff covers five fixtures and 12
  operation ranges with 24 column perturbations. M2 must preserve the
  ranges through lowering and test them after releasing frontend storage.
* The [interface audit](m1-12-interface-audit.md) covers four modes, flags,
  encodings, token kinds, warnings and error locations. Public tokens
  matched 41 of 51 distinct authored streams. Bare CR, malformed comment
  bytes and an unavailable reference result remain separate. Codec coverage,
  wrapper behavior and public warnings remain limited. Context diagnostics
  still depend on scope analysis for general compatibility.
* Regenerated the grammar and installed-library manifests byte for byte.
  The installed run kept 686 originals and 686 edits. Compilation accepted
  208 edits and rejected 478. Distinct counts are 682 originals and 683 edits,
  including 475 distinct invalid edits. See the [diagnostic replay](m1-12-frozen-diagnostics.md).
  The installed VM sample covers 48 inputs and 96 distinct requests.
  The authored VM batch runs 371 rows
  and repeats 32 in process to check state after failures. CLI, VM and
  adapter evidence have separate denominators.
* The runner exercises a forced timeout. The 84 depth checks at 4 and 8 MiB
  include 64 acceptances, four recursion failures and 16 syntax or indentation
  refusals. Refusal alone gives no exact diagnostic credit. The operator
  probe checked nine shapes at lengths 1,024, 2,048 and 10,000 and six
  file and command outcomes. Keep [depth and runtime limits](m1-12-valid-inputs.md),
  including the 257-unary case, and [oracle memory failures](m1-12-zero-diagnostics.md)
  open. The extended variant replay retained 2,236 matches and four unavailable
  observations out of 2,240.
* The scale study ran twice on the same 35 files. Each pass had 30 comparable
  outcomes, five unsupported and zero different, failed or skipped. Deliberately
  changing stdout caused a failure and excluded the entire run from timing.

## Independent challenge

The reviewer froze two disjoint samples from the pinned standard library
test sources outside the installed inventory. Each manifest records the
original digest, deletion position, resulting digest and mode. Parse only
in isolation. Reclassify every single-byte deletion with the oracle and
compare AST-only and ordinary compilation separately. Never run the modules.

| Sample | Originals | Legal edits | Invalid edits | Token records on successes | Invalid matches per mask before repair | After |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| First | 24 | 4 | 20 | 14,818 | 19 | 20 |
| Reserve | 16 | 2 | 14 | 11,768 | 13 | 14 |

The first REVISE reduced to `class():()\n )` in UTF-8 exec mode.
Commit `5efa39f` corrected diagnostic ordering around malformed definitions
and indentation. The reserve REVISE reduced to `(,` in the same mode and
encoding. Commit `76bfac7` retries a leading comma before reporting an
unclosed group. Independent native recheck **ACCEPT** on that revision
covered all 80 records under both masks, 58 diagnostic controls and 15 legal
neighbors. These observations stay separate from the frozen regression counts.

[Definition indentation](../../tests/frontend/qualification/definition_indent.py)
and [leading commas](../../tests/frontend/qualification/leading_comma.py)
add 50 and 40 inputs. Each checks both native diagnostic lanes, VM responses,
file and command status and complete streams. The six gates passed on the
integrated code, including the M0 suite. Both base and candidate passed
all 37 previous supplements. The candidate also passed both new suites.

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
| bad-128 | – | – | – | – | 1.851/5.513 |
| bad-16 | – | – | – | – | 1.394/3.841 |
| bad-32 | – | – | – | – | 1.478/4.479 |
| bad-64 | – | – | – | – | 1.624/4.943 |
| chain-128 | 118130 | 346180 | 2.201/5.603 | 1.491/4.639 | – |
| chain-16 | 28074 | 51758 | 1.282/3.625 | 1.314/4.969 | – |
| chain-32 | 50208 | 96363 | 1.354/3.964 | 1.370/4.119 | – |
| chain-64 | 84524 | 188374 | 1.562/4.860 | 1.380/4.472 | – |
| dense-128 | 494421 | 516613 | 2.852/6.487 | 2.727/7.299 | – |
| dense-16 | 122304 | 120089 | 1.455/3.859 | 1.474/4.262 | – |
| dense-32 | 232029 | 225360 | 1.526/4.231 | 1.566/4.852 | – |
| dense-64 | 340619 | 329155 | 2.073/4.642 | 2.142/6.658 | – |
| nest-128 | 129895 | 2645 | 2.002/6.016 | 1.512/4.823 | – |
| nest-16 | 29254 | 3269 | 1.231/3.956 | 1.224/3.965 | – |
| nest-32 | 48914 | 3010 | 1.390/3.873 | 1.329/4.169 | – |
| nest-64 | 92655 | 2928 | 1.425/3.779 | 1.366/3.991 | – |

File launches compare previous release, candidate and isolated CPython
on identical work. Ratios divide the named engine time by candidate time.
Brackets show 95% bootstrap intervals from 2,000 resamples of paired
log ratios within sessions. Each of the eight workloads has equal weight.

| Input | Base ms | Candidate ms | Oracle ms | Base ratio | Oracle ratio | Candidate CPU median ms | Median RSS KiB base / candidate / oracle |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| bad-128 | 1.579/4.533 | 1.582/4.758 | 20.312/45.905 | 0.992 [0.928, 1.064] | 11.944 [11.244, 12.644] | 1.409 | 1956 / 1928 / 8932 |
| bad-16 | 1.396/4.287 | 1.342/3.932 | 16.177/29.664 | 1.042 [0.980, 1.106] | 11.213 [10.683, 11.781] | 1.1945 | 1772 / 1840 / 7908 |
| bad-32 | 1.392/3.674 | 1.351/4.503 | 18.033/37.521 | 0.990 [0.923, 1.058] | 11.626 [10.999, 12.242] | 1.179 | 1772 / 1840 / 8164 |
| bad-64 | 1.481/4.354 | 1.501/4.145 | 17.997/36.982 | 1.008 [0.945, 1.077] | 11.672 [11.064, 12.312] | 1.2535 | 1772 / 1840 / 8420 |
| dense-128 | 1.614/3.886 | 1.511/4.375 | 18.510/35.480 | 1.027 [0.959, 1.095] | 11.266 [10.652, 11.929] | 1.341 | 1844 / 1898 / 8292 |
| dense-16 | 1.292/3.265 | 1.359/3.943 | 16.653/35.496 | 0.937 [0.877, 1.001] | 11.235 [10.611, 11.877] | 1.184 | 1716 / 1768 / 7524 |
| dense-32 | 1.295/3.581 | 1.248/3.591 | 16.655/33.440 | 1.037 [0.973, 1.105] | 12.339 [11.562, 13.120] | 1.13 | 1716 / 1752 / 7652 |
| dense-64 | 1.393/3.898 | 1.371/4.180 | 17.374/34.136 | 0.990 [0.926, 1.062] | 11.685 [11.048, 12.364] | 1.24 | 1716 / 1754 / 7908 |

Base geometric mean 1.002 [0.979, 1.025].
Oracle geometric mean 11.617 [11.371, 11.864].

The base interval includes parity. The oracle performs more startup work.
These results support no interpreter speed claim. CPython used optimization
training and full LTO. The host reported microcode 0x1000065, a 16 GiB
memory limit and four CPU equivalents. Power policy and neighboring load
were uncontrolled. No cold-cache, steady-state or allocation result.

Candidate p95 latency exceeded baseline by over 5% in all three sessions
for bad-32 and dense-16. A separate follow-up pinned both programs to CPU 2
and sampled 500 more pairs per workload per session with seeds 2201–2203.
Base/candidate p95 milliseconds were 2.612/2.616, 3.475/3.342 and
2.265/2.164 for bad-32 and 2.568/3.076, 2.601/2.565 and 2.743/2.717
for dense-16. The dense first run also showed higher CPU p95 (2.698 vs
2.275 ms). Neither slowdown persisted across the follow-up sessions.
Keep these findings and previous latency and memory concerns open for
dedicated-host p95 and RSS qualification.

## Reproduction

Bootstrap via `scripts/setup-blood.sh` and put the pinned oracle first on
PATH. Run `scripts/coral` with doctor, docs, check, verify, bench and
qualify separately. Use the [audit procedure](m1-12-structural-audit.md)
and the archived accept-supplements driver for the separate tests.
Run the two new Python suites with `python3 -ISB -X utf8` after building
the release. The inventory summary alone runs no gates.

The local recovery archive includes the launcher, workload generator,
hashes, raw samples, profiles and reports. Build both revisions via
`scripts/build.sh`, copy the previous executable to
`build/qualification-base` and build the candidate adapter via the
archived `bash build/adapter-only`. Compile the observer with
`python3 -ISB build/launch-compile.py`. In a fresh study directory use
`python3 -ISB -X utf8 build/closing/measure.py freeze` before sessions
0, 1 and 2. Retain the same absolute launch directory for file errors.
Check digests before comparing runs. Run summarize.py, tables.py and
profile.py under the same interpreter. Keep the private review manifests
separate from public cases.
