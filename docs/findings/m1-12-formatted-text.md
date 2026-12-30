# M1-12 — scalar names in formatted text

## What changed

The parent 73796e7 refused both `f'\N{LF}'` and
`f'{x:{w}{k=}}'+f'\N{LF}'`. CPython 3.12.16 gives the latter a
BinOp whose left format spec contains the debug text `w}{k=` and
whose right JoinedStr contains a single line feed. Check the sibling
values and byte columns together in [Blood](../../src/strings_tests.blood).
The [debug correction](m1-12-debug-spelling.md) and [compact scalar
lookup](m1-12-name-locality.md) are both prerequisites for this study.

The parser retries a deferred first middle token with name resolution
only in a complete window outside replacement fields. Consecutive text
pieces must have contiguous spans up to FSTRING_END. A decoded empty
trailing continuation does not extend the preceding Constant. Gaps
from doubled braces, fields, format specs, implicit concatenation and
nested named f-strings inside replacements stay outside this path.
Earlier successful paths for ordinary names, raw prefixes and escaped
backslashes remain in place. No scanner change, parser-wide refusal,
diagnostic priority override or new execution capability.

## Differential evidence

The [name inventory](../../tests/frontend/qualification/recovery.py)
retains its first 84 rows and their fingerprint. The next 84 check
standalone text and neighboring errors and fields. Sixteen more place
the named literal next to a separate formatted expression. Across
exec, single, eval and func_type, these give 184 requests over 92 byte
strings, 160 valid token and AST comparisons, 24 syntax comparisons
and 322 VM requests including ordinary compilation lanes. Six exec
errors are compared in each CLI lane. All 40 valid exec sources
still refuse execution atomically.

The existing coverage index remains at 38/587 inspected alternatives.
The supplemental checks below exercise distinct shapes outside the
index. Each checks the entire original and mutated AST against the
oracle, then requires the mutation to fail the original comparison.
These are syntax witnesses by inspection, without PEG branch tracing.

| Exec input | Grammar alternative | Expected shape | Mutation |
|---|---|---|---|
| name-168 | sum 1 | BinOp with Add | Sub |
| name-169 | list 1 | List | Set |
| name-170 | tuple 1 | Tuple | List |
| name-171 | expression 3 | IfExp | BoolOp with Or |

Schema stays at 655/807. JoinedStr, FormattedValue, Constant and the
outer shapes already have observed fields. No credit for the 118
absent end attributes, missing ImportFrom.level or 33 empty lists.

## Extended offline checks

The same scalar or alias was checked in ordinary and formatted text
using literal blocks of up to 256 names. The full decoded contents
and byte spans matched for 143,041 official names and 473 aliases
per form. The 461 named sequences per form refused individually
without structured diagnostics. A new deterministic mixed-case
sample of 15,270 explicit names matched in 120 formatted blocks.
It is independent of any private reviewer inventory. Do not combine
these overlapping counts or infer warning parity.

| Study | Parent | Candidate |
|---|---:|---:|
| Standalone text including refill boundaries | 0/422 | 422/422 |
| Adjacent and field controls | 8/80 | 8/80 |
| Prior sibling blockers, 33 sources | 0/100 | 100/100 |
| Context product, valid requests | 28/3,432 | 3,432/3,432 |
| New sibling combinations | 0/384 | 384/384 |
| Authored debug trees | 3,982/3,982 | 3,982/3,982 |
| Name-free doubled-brace requests | 343/343 | 343/343 |
| Mixed valid requests across modes | 448/888 | 536/888 |
| Interrupted valid requests | 69/161 | 69/161 |
| Historical valid requests | 84/192 | 100/192 |
| Spec trees per mode | 314/410 | 314/410 |
| Spec syntax records per mode | 24/302 | 24/302 |

The 350 and 1,372 original requests with names inside complex fields
remain refusals, including 1,652 valid unsupported requests and 70
unstructured ValueErrors. Likewise, the context product has 336 deep
ValueErrors beyond its valid requests. A separate 947-request VM
replay includes 100 corrected siblings, 497 exact controls and 350
unstructured deep refusals. VM checks classifications and diagnostics.
Full AST comparisons use the native adapter. All 1,536 CLI checks of
new sibling combinations including print prefixes refused atomically.

Native and VM retained 3,903 and 5,712 historical API errors.
File outcomes held at 435/435 and 555/672 adjacent cases, including
partial UTF-8 inputs. No structured credit for refusals. M1-12
remains open with 15 installed diagnostic gaps, 3,564 grouped-target
cases, 1,580 degraded messages, broader recovery, scope, numeric,
codec, wrapper, depth and 10,000-addition debt.

## Cost on the shared host

Both sides used Blood 0.0.25 release, Clang 19.1.7 and the same compact
Unicode tables. Executable size changed from 2,010,288 to 2,011,632
bytes. Three interleaved sessions on CPU 7 used seeds 371–373, discarded
five warmup pairs each and kept 100 pairs per CLI workload per session.
Equal-length paths shared a directory. All CLI strings refuse execution.
Print is the execution control. Each CLI pair had matching status, stdout
and stderr in preflight. Wall time includes fork through wait, with warm
page cache. Ratios are paired candidate / parent medians with stratified
95% bootstrap intervals (2,000 resamples). Peak resident size is in KiB.

The parse row times 8,000 successful ordinary-literal parses per process,
128 mixed names per parse as in the [lookup study](m1-12-name-locality.md).
Thirty pairs per session verify the decoded bytes on each iteration.
Times below are microseconds for CLI and milliseconds for parser batches.
The table gives parent then candidate.

| Workload | Median wall | p95 wall | Ratio [95%] | Median CPU | Peak median | Minor faults |
|---|---:|---:|---:|---:|---:|---:|
| alias | 503 / 494 | 751 / 693 | 0.988 [0.978, 0.996] | 465 / 452 | 1684 / 1696 | 253 / 251 |
| cjk | 500 / 496 | 766 / 709 | 0.993 [0.986, 0.999] | 462 / 455 | 1508 / 1508 | 251 / 250 |
| debug | 508 / 502 | 742 / 713 | 0.992 [0.987, 0.998] | 470 / 464 | 1512 / 1516 | 256 / 253 |
| formatted | 497 / 500 | 675 / 799 | 1.006 [1.000, 1.010] | 455 / 460 | 1512 / 1696 | 253 / 253 |
| formatted128 | 526 / 540 | 723 / 784 | 1.027 [1.019, 1.036] | 486 / 498 | 1512 / 1700 | 260 / 261 |
| hangul | 497 / 496 | 661 / 750 | 0.996 [0.988, 1.000] | 458 / 454 | 1508 / 1516 | 254 / 252 |
| miss | 498 / 496 | 732 / 804 | 0.997 [0.991, 1.004] | 458 / 456 | 1688 / 1692 | 253 / 251 |
| mixed | 589 / 587 | 949 / 872 | 0.996 [0.983, 1.006] | 550 / 546 | 2008 / 2016 | 265 / 263 |
| parse | 332.0 / 332.4 | 368.6 / 372.0 | 1.002 [0.994, 1.006] | 330.5 / 331.8 | 1680 / 1684 | 263 / 261 |
| plain | 492 / 492 | 769 / 742 | 0.994 [0.988, 1.000] | 452 / 450 | 1564 / 1572 | 252 / 250 |
| print | 504 / 501 | 797 / 707 | 0.996 [0.989, 1.001] | 462 / 461 | 1436 / 1436 | 247 / 245 |
| repeat | 543 / 532 | 797 / 739 | 0.992 [0.985, 0.998] | 502 / 491 | 1696 / 1700 | 259 / 258 |
| scalar | 507 / 499 | 719 / 813 | 0.994 [0.988, 1.001] | 462 / 458 | 1686 / 1692 | 253 / 251 |
| sibling | 512 / 512 | 727 / 701 | 1.002 [0.995, 1.015] | 474 / 473 | 1508 / 1696 | 256 / 255 |

Formatted and formatted128 use SNOWMAN once or 128 times. Debug is
the left operand of the example above and sibling is the full sum.
The other CLI strings are ordinary controls. On the candidate alone,
30 additional batches of 8,000 successful mixed formatted parses each
took 301.1 ms median, 323.8 ms p95, 300.8 ms median CPU and 1,684 KiB
median peak RSS. Five warmups were excluded. The parent refused the
same expression, so no speed ratio applies. A corrupted expected
output failed the candidate harness.

Keep the 5% trigger open. The repeated formatted CLI refusal took
2.72% longer [1.94%, 3.64%], with a larger RSS cost. Median paired
peak ratios were 1.113, 1.115 and 1.120 by session. Single scalar
and sibling also exceeded 1.10 each session. Eleven separate snapshots
at blocked output show non-anonymous RSS changing from 1,468 to
1,620 KiB for the repeated case and anonymous from 164 to 168 KiB.
These figures are consistent with touching the mapped lookup data
that the parent skipped. No dedicated-host tail or runtime speed claim.
The earlier ordinary-name trigger still needs independent follow-up.

## Independent review of 0434a8e

Review found 1,462 newly exact held-out results and 6,144 additional
matches. No previously exact result was lost in the reviewed samples.
The 1,722 complex requests still refused include 1,652 valid inputs
and 70 requiring a structured ValueError. Nine deletion targets changed
18 already incorrect records. For example, CPython reports
`cannot delete f-string expression` for `del f'\N{LF}'` where Coral
reports `invalid syntax`. The base also misses the plain `del f'Z'`
control. Track these with grouped-target recovery.

Independent repeated refusal measurements gave a wall ratio of
1.0445 [1.0051, 1.1071] and peak RSS of 1,512 to 1,696 KiB (+12.2%).
The increase exceeds the 5% investigation threshold. Keep lookup
memory and quiet-host tail measurements open. The candidate took
150.53 ms for 8,000 checked successful parses. The base refused those
inputs, so this gives no comparative speed estimate.

M1-12 stays active with 460/475 installed diagnostic matches,
38/587 grammar and 655/807 schema coverage. Prioritize genuine
coverage witnesses and the remaining 15 installed differences.
