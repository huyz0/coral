# M1-12 diagnostic comparison after independent review

Base `9fcba7ed38c9a2f5953d9ed7b8e30b70dbaa9e92`. This extends the
[adverse replay](m1-12-adverse-diagnostics.md). The boundary is the
frozen review inventories, the new independent checks and the existing
qualification suites. Each inventory retains its own input order,
modes, masks, duplicates and resource settings. Studies overlap,
including subsets of previously disclosed failures. Never sum rows
to infer distinct coverage. CPython 3.12.16 supplies oracle results
only. Coral runs as Blood 0.0.25 code built with Clang 19.1.7.

## Released review studies

The API rows compare the full exception or the absence of an error
for each requested mask. A syntax-only observation does not imply a
compile result. File rows compare native stderr. The last column
counts oracle exhaustion retained in the denominator without credit.

| Study | Inputs | Records | Base exact | Revised exact | Unavailable |
| --- | ---: | ---: | ---: | ---: | ---: |
| debug-boundary API | 624 | 1248 | 712 | 1248 | 0 |
| debug-disclosed API | 200 | 350 | 350 | 350 | 0 |
| df-only API | 68 | 136 | 4 | 136 | 0 |
| private-adj API | 472 | 944 | 698 | 944 | 0 |
| private-conversion API | 360 | 720 | 678 | 720 | 0 |
| private-debug API | 285 | 565 | 565 | 565 | 0 |
| private-deep2 API | 180 | 360 | 302 | 360 | 0 |
| private-fields API | 812 | 1624 | 1092 | 1624 | 0 |
| private-lastmerge API | 300 | 600 | 514 | 600 | 0 |
| private-line API | 80 | 160 | 160 | 160 | 0 |
| private-look API | 315 | 630 | 390 | 630 | 0 |
| private-merge API | 300 | 600 | 498 | 600 | 0 |
| private-params API | 260 | 520 | 456 | 520 | 0 |
| private-parser API | 604 | 1208 | 902 | 1206 | 2 |
| private-pgen API | 200 | 400 | 362 | 400 | 0 |
| private-prefix API | 726 | 1452 | 1300 | 1452 | 0 |
| private-quote API | 96 | 192 | 168 | 192 | 0 |
| private-red2 API | 160 | 320 | 296 | 320 | 0 |
| private-token API | 300 | 600 | 414 | 600 | 0 |
| private-trivia API | 300 | 600 | 430 | 600 | 0 |
| released-df823bf-full API | 104 | 208 | 208 | 208 | 0 |
| released-df823bf API | 82 | 164 | 164 | 164 | 0 |
| target-merge API | 90 | 180 | 120 | 180 | 0 |
| private-parser syntax | 604 | 604 | 451 | 603 | 1 |
| private-nested syntax | 448 | 448 | 391 | 440 | 8 |
| private-retry syntax | 506 | 506 | 398 | 506 | 0 |
| private-nul file | 234 | 234 | 214 | 234 | 0 |
| nul-second file | 512 | 512 | 485 | 512 | 0 |
| nul-fresh file | 342 | 342 | 315 | 342 | 0 |

## What changed

* The scanner keeps byte limits for file excerpts when a NUL interrupts
  decoding. The syntax and compile APIs retain their own error data.
* The parser retries incomplete conditional expressions, parameter
  lists, calls, displays and inline suites using real lookahead. A
  synthetic end marker cannot prove an adjacent operand complete.
* Replacement fields preserve the order of conversion, format spec,
  delimiter and literal failures. Opening quotes are distinguished
  by width. An invalid eval root can precede an adjacent field.
* Target analysis retains symbol processing and records the first
  unpacking error, including multiple starred targets and the limit
  on entries before a star. Syntax-only acceptance remains separate
  from the compile error for `*x,*y = 1`.

Independent integration review blocked `a6476d4` on eight lost API
matches and four signature differences. The broader replay found
14 parser inputs and nine eval controls with different diagnostics.
The fixes passed the independent checks on `a42c31e`, including
2,342 initial, 189 follow-up, 48 conflict, 36 key and 20 additional
API observations, plus 120 NUL files. The parameter delimiter
supplement overlaps 24 of the conflict inputs.

The standard-library mutation preflight then caught 12 regressions
on both masks. A name from the next statement could trigger a comma
suggestion in an unfinished group. The correction in `5c80a4a`
requires confirmation on the same physical line during this retry.
The 54 new adjacent cutoff controls exercise both masks with calls,
subscriptions, dictionaries, comments and line changes.

That first rule suppressed an already established comma diagnostic in
20 retry variants and one prefix input on both masks. The correction
`7e8a3ed413c2e0615634f864103cf2fb98cf2417` compares the line of the
token confirming adjacency with the line of the actual unmatched
opener. A later open group cannot override the earlier error. Nine
more controls bring `adjacent_cutoff.py` to 63 inputs and 126 requests.

## Independent checks

All 2,815 API observations matched, including the previous 2,635,
120 multiline and 60 later-opener observations. All 120 independently
selected file cases matched. Private input data, the replay harness
and per-revision verdicts remain in the local review archive.

The strict replay also retained the following separate inventories.

* All 6,006 earlier syntax comparisons and 184 close controls matched.
* The 746, 414 and 672 syntax studies matched at 8 MiB. The 414
  study repeated at 4 MiB. The 448 nested cases returned 440 matches
  and eight oracle memory failures at each stack size.
* The retry variants retained 1,124 syntax and 1,112 compile matches,
  with two oracle memory failures per mask. The 12 function type
  inputs have no compile request.
* At 4 and 8 MiB the nesting checks retained 33/33 and 61/64
  matches. The latter includes three oracle memory failures.

These comparisons found no remaining difference where the oracle
returned a result. No claim extends beyond the measured interfaces
and inputs. The [frozen corpus](m1-12-frozen-diagnostics.md) and
[prior debt](m1-12-retry-arms.md) keep their denominators.

## Verification and measurements

The diagnostics gate blocked `7e8a3ed`. The 248 competing-fault
cases include completed fields before invalid line continuations and
earlier unclosed groups. Correcting these cases exposed another eight
inputs with both errors in independent review. The production revision
`7e1a9bdf0f3dde44c320d6874fdc228e1d87fc3b` restored all prior checks.
The independent review reached 2,967/2,967 API observations, including
72 join, 48 opening-delimiter and 32 additional observations beyond
the earlier 2,815. The same 120 NUL files and 248 competing files
with 144 command cases passed. Strict replay of the released studies
on that revision found no differences on available observations.

Two authored qualification runs timed out at 600 seconds.
`8cc304999783e478b0ae0250b03de04a30c89f39` changes only
`tests/frontend/qualification/run.py`. It runs up to two independent
recovery VM packages concurrently. Each of the 23 packages keeps its
inputs, ordering, width, temporary directory isolation and checks.
The JSON report key order changed. Independent scheduling review
compared parsed values and checked that 16 injected failures prevented
reporting. A separate oracle VM invocation timed out at 60 seconds.
The next run passed all 32 verification steps with unchanged limits,
including authored qualification in 455.73 seconds.

The shared-host benchmark used release
`3267c36a401fae850f49209cb159b4bdbe04e6adb802b002c6ea57ef7892dd30`.

| Workload | Process | Samples | Min ms | Median ms | Max ms |
| --- | --- | ---: | ---: | ---: | ---: |
| startup_print | cpython | 10 | 14.579 | 24.207 | 36.699 |
| startup_print | coral | 10 | 1.370 | 2.018 | 11.346 |
| arithmetic_100 | cpython | 10 | 20.228 | 35.578 | 425.237 |
| arithmetic_100 | coral | 10 | 2.253 | 3.673 | 42.001 |

The recovery bundle contains the raw samples and source hashes.
These process timings include startup. Dedicated-host p95 and RSS
qualification remains open.

## Reproduction and remaining work

Follow the [previous reproduction steps](m1-12-adverse-diagnostics.md)
and run these nine additional modules from `tests/frontend/qualification`
with the same isolated oracle. All 36 supplements passed. Qualification
retained the 1,372 standard-library rows, 96 VM requests, 102 reduction
histories with 96 distinct results and the stack-limit checks.

| Module | Separate observations |
| --- | --- |
| nul_excerpt | 234, 512, 342 and 20 files, 94 VM requests |
| parameter_prefix | 260 retained and 35 extra inputs, 566 launches, 590 VM requests |
| parameter_cutoff | 128 parameter, 40 target and 10 competitor inputs, 356 launches and 356 VM requests |
| parameter_delimiters | 24 review and 21 control inputs, 90 requests |
| adjacent_cutoff | 63 inputs, 126 requests |
| display_tails | 160 adjacent, 160 line and 16 competitor requests, 32 VM requests |
| retry_lookahead | 300 conditional, 72 eval, 256 retry, 36 suite and 288 nested requests |
| retry_matrix | 3,765 exact and 17 unavailable per mask, including both stack runs |
| field_matrix | 8,727 native requests across 15 studies, 267 VM requests |

Run `scripts/coral docs` to check the updated ledger. The private review
archive includes the additional frozen inventories and the strict replay
instructions. Only the recorded diagnostic differences are closed.
M1-12 stays active. Grammar source credit remains 585/587 including
the two interactive observations. `invalid_arguments/3` and
`invalid_replacement_field/11` have isolated evidence only. AST source
credit remains 655/807 with 152 separately constructed states. Three
valid nested keys remain refused. The eight successful try/pass programs
remain unsupported at runtime. Preserve all earlier resource, warning,
token, CLI, runtime and unmeasured performance limits.
