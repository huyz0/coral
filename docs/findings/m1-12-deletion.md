# M1-12 deletion diagnostics and grouped condition hints

Base 19389f5, oracle CPython 3.12.16. This is a diagnostic change. The
parser still converts legal deletion targets through set_target with
Del context. Receivers, indices and comprehension inputs stay Load.
The runtime accepts no additional programs.

## Ordered choices

The pinned [grammar](https://github.com/python/cpython/blob/v3.12.16/Grammar/python.gram)
requires del_targets followed by a semicolon or newline at lines 187–189.
The recursive target productions start at 1085. On failure,
invalid_del_stmt considers star_expressions, including expressions that
cannot be deleted. A failed target conversion may already have consumed a
starred node. Retain the current item's first token and reparse only on
the complete diagnostic path, using an independent arena. Walk tuple and
list children left to right. A call within a receiver, as in
`del f().x`, is legal. The call in `del [a, f(), 3]` is the first bad
target. Use the child's own AST extent, excluding redundant grouping.

An unfinished binary operator can leave a complete shorter expression.
Require a full parse of that prefix. In `del a+,q` it ends before the
plus, which receives the generic error at offset 6. In `del f()+,q`
the prefix is a call, so the invalid target takes precedence. In
`del (a+,q)` the prefix is unbalanced and cannot justify moving the
error off the comma. No scanner, partial decoder or dictionary retry
is changed.

The last invalid_named_expression choice at 1181 excludes a leading
list, tuple, generator, True, None or False. Follow the receiver chain
and compare the atom's UTF-8 start to the first token. A tuple opens
`if (x,)[0]=v: pass`, so the equal sign gets plain invalid syntax.
An additional outer group in `if ((x,))[0]=v: pass` begins before
the tuple and permits the assignment hint. A list comprehension is
distinct from a list. The NAME and walrus checks stay separate.

## Evidence

Run `scripts/coral verify` for the deletion_ranges controls in
[recovery.py](../../tests/frontend/qualification/recovery.py) and
`scripts/coral qualify` for the installed corpus and reductions.
All 156 mode/input pairs are retained, including valid assignments,
starred unpacking, comprehensions, Unicode, formatted strings,
earlier failures and competing scanner errors.

| Focused observations | Base | Candidate |
| --- | ---: | ---: |
| Valid native trees with UTF-8 spans and public token records | 48/48 | 48/48 |
| Native AST-only negative diagnostic | 24/108 | 107/108 |
| Native ordinary negative diagnostic | 24/108 | 107/108 |
| File exit, stdout and stderr | 15/59 | 58/59 |
| Command exit, stdout and stderr | 15/59 | 58/59 |

VM replay compares 312 native classification and diagnostic records,
including the wrong answers. It cannot confer independent oracle credit.
The remaining negative is `del a+,q` followed by a newline and open
parenthesis. An incomplete scanner window still displaces the earlier
syntax error. Its two masks and CLI mismatches stay in the fingerprint.
The separate 18 formatted deletion sources, including named escapes,
now match 36/36 API records and 18/18 per CLI lane.

The handoff includes a broader authored composition grid. Each row of
the table below counts requests across exec and single, with AST-only
and ordinary compilation. No previously exact results were lost or
remaining wrong records changed in this grid.

| Family | Base | Candidate |
| --- | ---: | ---: |
| Deletion with operators, containers and trailers | 3416/8840 | 6904/8840 |
| Initial atoms, trailers and conditional right sides | 9864/15840 | 15048/15840 |
| Earlier errors, partial bytes and scanner competition | 2000/3168 | 2924/3168 |

Sampling every eleventh input per family gave 633 CLI candidates.
Six valid controls were never executed and eight malformed byte strings
lacked a command lane. File matches rose from 366 to 576 of 627 and
command matches from 360 to 569 of 619. This sample overlaps the API
study. The earlier missing-item grid stays at 8423/9688 exact.

These are worker observations. Retain the separate reviewer inventories
of 500 deletion records on 185 sources, 3564 grouped cases per CLI lane,
the larger stress sweeps and 28 dictionary records on eight sources.
Do not infer totals from similar authored cases. The dictionary example
`{a:1,x+,}` still needs its own colon diagnostic. Keep the 16 reduced
differences, both try controls, normalized-name, guard, signature,
codec, resource, numeric and complex formatted-name gaps open.
No new alternative credit. Coverage stays 282/587, with 655/807 observed
schema states. M1-12 remains active.

## Shared-host measurement

Blood 0.0.25 release with Clang 19.1.7, alternating CLI launch pairs
on Linux. Discard 20 warmups and retain 240 pairs per input. Times in
microseconds include startup. The interval resamples paired indices
1000 times. The two repaired diagnostics have changed stderr.

| Workload | Median base / new | p95 base / new | Median ratio and 95% interval |
| --- | ---: | ---: | ---: |
| M0 print | 699 / 731 | 920 / 958 | 1.045 [1.022, 1.070] |
| Unsupported call | 658 / 668 | 799 / 833 | 1.015 [1.005, 1.032] |
| Call order | 638 / 654 | 862 / 881 | 1.025 [1.003, 1.048] |
| Invalid conversion | 619 / 628 | 791 / 779 | 1.016 [0.999, 1.042] |
| Missing item | 645 / 658 | 888 / 822 | 1.021 [0.992, 1.044] |
| Deletion | 643 / 648 | 793 / 822 | 1.008 [0.988, 1.026] |
| Grouped condition | 656 / 666 | 796 / 802 | 1.016 [1.005, 1.033] |

Release size rose from 2,025,776 to 2,030,640 bytes. M0's interval
crosses the 5% investigation threshold. Keep dedicated-host timing,
tail and memory follow-up open.

## Independent review of 21fef55

The independent replay recovered all 3,564 grouped cases in each CLI
mode and all 36 formatted deletion records. It recovered 404 of the
500 deletion records and all 13,860 in the separate concentrated
sweep. The 28 dictionary records still differ. Among 58,920 frozen
requests, 37,693 exact results held, 3,942 improved, 17,277 misses
were unchanged and eight changed but still missed. All 6,926 successful
tree observations matched. Eight gains in the earlier 1,309 probes
leave 240 mismatches. These samples overlap.

Prioritize diagnostic source text. The remaining 96 deletion records
span 38 sources with continuations. The eight changed misses involve
Latin-1. A separate encoding and continuation sweep found 5,920 changed
misses across 1,480 sources. Correct CLI rendering can mask incorrect
exception text. Keep the later opening parenthesis after `del a+,q`
and dictionary colon precedence open. Preserve both deferred try arms,
prior diagnostic inventories and unsupported valid inputs.

The reviewer reproduced the parent binary and used a fresh directory
after an occupied adapter stage interrupted an auxiliary check.
A short repeat of 96 pairs gave a grouped median ratio of 1.699
[0.992, 1.871] with changed stderr. Conversion, missing-item and grouped
p95 observations above 1.05 need dedicated-host follow-up. No speed,
memory or tail qualification.
