# M1-12 — explicit Unicode name locality

## Scope

On 8f102af, every explicit scalar or alias looked up two offsets and
then a label during each binary search step, often touching distant
pages. Keep the sorted lookup and move each prefix's offsets and
records into one contiguous block. The first two ASCII-folded bytes
select the block. The remaining bytes must match exactly after ASCII
folding, including the empty suffix for LF. No startup initialization,
separate file, interpreter dependency or change to the algorithmic
CJK and Hangul routines.

Design references from CPython v3.12.16 are
[unicodeobject.c](https://github.com/python/cpython/blob/v3.12.16/Objects/unicodeobject.c#L6244)
for scalar-only decoding,
[unicodedata.c](https://github.com/python/cpython/blob/v3.12.16/Modules/unicodedata.c#L1366)
for complete name verification after hashing and
[makeunicodedata.py](https://github.com/python/cpython/blob/v3.12.16/Tools/unicode/makeunicodedata.py#L719)
for generation of a compact dictionary. Coral shares a two-byte prefix
per block and needs neither a phrasebook nor a hash table.

The [generator](../../scripts/unicode_names.py) still pins the
[licensed](../../UNICODE-LICENSE.txt) Unicode 15.0.0 archive. Reproduce
with the UCD.zip download in the generator header.

    python3 -ISB scripts/unicode_names.py build/UCD.zip | cmp - src/name_data.blood

Generated SHA-256
`25f3dafd8fa0e6300c98a2033e3cf5c3553256531bea218217d1fb473ecb911c`.
The 9,210-byte directory contains 1,534 starts and one sentinel.
251 nonempty blocks hold 35,296 sorted explicit records. Four hex
digits encode each block-local byte offset. The largest block has
64,062 bytes, close to the 65,535 limit. Regeneration checks the
bounds and must revisit this encoding on overflow. Independent
reconstruction from the emitted bytes matched every UCD record.

## Measurement

Both sides use Blood 0.0.25 release and Clang 19.1.7 on Linux x86-64,
CPU 7, warm page cache. Every CLI result including stderr and status
was checked before timing. Only print executes. All string CLI rows
measure refusal. Parse uses a separate release harness that parses the
128-name mixed literal 8,000 times per process and checks the decoded
bytes against CPython 3.12.16 every time. Each mixed literal repeats
SNOWMAN, LF, LATIN CAPITAL LETTER W, ZOMBIE, CJK UNIFIED IDEOGRAPH-4E00,
HANGUL SYLLABLE GA, LATIN SMALL LETTER E WITH ACUTE and GREEK SMALL
LETTER PI sixteen times. The repeated scalar row uses SNOWMAN 128 times.

Three randomized sessions (371–373) each discarded five warmup pairs
and kept 100 fresh pairs per CLI and 30 per parser batch. Wall covers
fork to wait. CPU sums user and system. Times in microseconds except
the parse row in milliseconds. Each cell lists parent then candidate.
Ratio is median paired candidate / parent wall with a 95% bootstrap
interval over pairs stratified by session (2,000 resamples). Peak
resident memory in KiB comes from wait4. No major faults recorded.

| Input | Median wall | p95 wall | Ratio [95%] | Median CPU | Peak median | Minor faults |
|---|---:|---:|---:|---:|---:|---:|
| alias | 512 / 513 | 788 / 844 | 1.016 [1.011, 1.024] | 468 / 474 | 2228 / 1584 | 256 / 257 |
| cjk | 495 / 506 | 748 / 807 | 1.023 [1.018, 1.028] | 454 / 466 | 1668 / 1456 | 250 / 255 |
| hangul | 498 / 514 | 763 / 887 | 1.026 [1.018, 1.035] | 458 / 472 | 1672 / 1456 | 252 / 257 |
| miss | 503 / 515 | 781 / 814 | 1.017 [1.011, 1.024] | 464 / 471 | 2160 / 1520 | 256 / 256 |
| mixed | 615 / 626 | 850 / 989 | 1.017 [1.009, 1.030] | 572 / 582 | 2604 / 1716 | 268 / 268 |
| parse | 380.5 / 332.2 | 424.4 / 361.2 | 0.870 [0.867, 0.879] | 379.5 / 330.9 | 2440 / 1680 | 271 / 262 |
| plain | 500 / 507 | 786 / 799 | 1.028 [1.023, 1.034] | 459 / 466 | 1640 / 1456 | 251 / 256 |
| print | 497 / 519 | 682 / 791 | 1.032 [1.027, 1.046] | 458 / 477 | 1504 / 1328 | 246 / 250 |
| repeat | 560 / 555 | 858 / 868 | 0.988 [0.980, 0.997] | 517 / 512 | 2200 / 1588 | 262 / 263 |
| scalar | 508 / 513 | 763 / 768 | 1.013 [1.007, 1.022] | 467 / 472 | 2208 / 1584 | 256 / 257 |

The print control is `print(7)`, plain is `'☃'`, miss is SNOWMANN.
Scalar is SNOWMAN and alias is LF. CJK and Hangul use the single
algorithmic names from the mixed case. Eleven separate samples per
row held the final write on a full pipe and read smaps_rollup.
Median non-anonymous / anonymous KiB changed from 2,132 / 132 to
1,488 / 140 for SNOWMAN, 2,260 / 136 to 1,616 / 144 for parse and
1,508 / 120 to 1,332 / 124 for print. Non-anonymous memory estimates
file-backed pages and can include shared mappings. Fewer resident
pages did not consistently reduce the number of minor faults.

## Compatibility boundaries

No new syntax, recovery path or assumption about execution. Against
CPython 3.12.16, all 143,041 assigned scalar names and 473 aliases
matched as ordinary literal contents in blocks of up to 256. Formatted
blocks still refused. All 461 named sequences refused individually
in each form without the expected structured error. A separate sweep
of all two-byte slots and 16 adjacent cases gave 25 exact valid trees
and 1,525 unchanged invalid refusals. The 648-source neighbor matrix
retained all previously matched classifications and diagnostic bytes,
including raw strings, bytes, formatted fields and malformed escapes.

The two historical malformed-input sets contain 3,903 and 5,712 API
requests, including AST-only and compilation lanes. All retained
their exact errors in native and VM checks. File results held at
435/435 and 555/672 adjacent cases. Debug spelling matched 3,982
authored trees and 343 distinct name-free requests from the earlier
doubled-brace inventory. The 100 named sibling requests remain
unsupported and 350 deep requests still lack the structured ValueError.
These inventories overlap. No grammar or schema credit is added.

## Decision

Independent review accepted the bounded lookup change. Release size fell from 2,142,896
to 2,010,288 bytes. Successful repeated parsing took 13.0% less
paired wall time, with a similar CPU saving. Explicit scalar and
alias peak RSS fell by more than 600 KiB in this run. A few CLI
controls were slower. Print had one session over 5% and an overall
3.2% increase. Timing on the shared host depends on placement and
session, so the archive retains both runs.

A second CLI series used equal-length paths in one fresh directory,
the same binaries and seeds 381–383. Print wall ratio was 1.003
[0.998, 1.009], scalar 0.992 [0.988, 0.998], alias 0.982
[0.974, 0.990] and repeated scalar 0.970 [0.963, 0.976].
Scalar peak RSS changed from 2,202 to 1,688 KiB. Neither series
showed a sustained median, CPU or peak regression above 5%.
The earlier ordinary-name trigger remains open against its original
baseline. Retest startup and tails on a dedicated quiet host.
The shared-host p95 values are exploratory, especially for 90 parse
pairs. No runtime capability or tail parity claim follows.

## Independent replay of 6f70cde

The release shrank by 132,608 bytes. Across 64,024 CLI observations
the two Coral revisions returned identical results. Of these, 40,934
matched CPython. The lookup adds no syntax or coverage credit.

The reviewer used three randomized sessions on shared CPU 7 with
other checks active. Each successful run checked 8,000 parses of
128 names against CPython output. These 15 pairs per workload are
supplemental to the larger study above. Ratios are candidate/base
paired median wall time with stratified 95% bootstrap intervals.
RSS is the median of five blocked-output snapshots per build in KiB.

| Successful parse workload | Wall ratio | CPU ratio | RSS before | RSS after |
| --- | ---: | ---: | ---: | ---: |
| Mixed names | 0.8703 [0.8238, 0.8860] | 0.8735 | 2,592 | 2,004 |
| Repeated SNOWMAN | 0.5324 [0.5124, 0.6441] | 0.5289 | 2,176 | 1,652 |

For 192 CLI pairs per input, repeated named-string refusal took 3.1%
less CPU but the wall ratio was 1.0488 [0.9674, 1.1238]. Plain string
refusal measured 1.1067 [0.9817, 1.2494]. First scalar RSS fell from
2,200 to 1,808 KiB. Startup remains inconclusive. Keep the original
5% investigation and dedicated-host p95 repeat open. These measurements
do not qualify general execution speed. M1-12 remains active.
