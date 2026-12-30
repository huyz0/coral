# M1-12 source text for continued deletion errors

Base 52cd440, CPython 3.12.16. The observable is the full exception
including source text and both endpoints. The CLI may already print
the expected line while the byte API reports a different string.

## Which physical line was read

In [the ordered grammar](https://github.com/python/cpython/blob/v3.12.16/Grammar/python.gram)
invalid_del_stmt considers star_expressions before selecting an invalid
target. A comma can make the parser read another physical line. For
example, join the lines of `del f(),` and `x` with a backslash.
The exception names the call and its source ends in the backslash
without a newline. With `del a+,` before the join, the missing right
operand stops lookahead at the comma. That line retains its newline.
A semicolon also stops the item list.

On the existing complete deletion retry, consume following items only
to locate that lookahead. Keep the first bad child and its span.
A trailing comment is trivia when locating a dangling infix. Do not
retry on scanner failures or move across statement boundaries.

For compile(bytes) a recalled Latin-1 line comes from the original
bytes read as UTF-8 with replacement. Reuse the malformed-sequence
decoder for this single line, then project the two original UTF-8
columns onto complete characters of the displayed text. For example
a Latin-1 encoded `del é(),` with a join to the next item reports
`del �(),` followed by the backslash, with offsets 5 and 7. File
execution shows é with three carets. Preserve decoded file text,
same-line text, command input and the original source used for ASTs.
The mapping belongs to the byte diagnostic path alone.

## Qualification

Run `scripts/coral verify` for the
[recalled_ranges](../../tests/frontend/qualification/recovery.py)
controls. All 210 mode/input pairs run. Each mask has 24 valid controls
and 186 negative comparisons. Each successful parse requires whole-tree,
context, span and public-token agreement. The VM compares 420 native
classification and diagnostic records. No new alternative credit.

| Focused native checks | Base | Candidate |
| --- | ---: | ---: |
| Valid trees and public tokens | 24/24 | 24/24 |
| Negative AST-only diagnostics | 54/186 | 186/186 |
| Negative compile diagnostics | 54/186 | 186/186 |
| File status, stdout and stderr | 90/96 | 96/96 |
| Command status, stdout and stderr | 38/40 | 40/40 |

The other 56 exec negatives cannot be supplied as UTF-8 commands.
A separate 448-input matrix matched 448/448 in both exec and single
ordinary compilation, up from 344 per mode. File comparisons rose
from 440 to 448 and command comparisons from 246 to 250. No credit
for the other 198 command inputs.

The larger handoff sweeps include multi-byte names, literal byte pairs
forming valid UTF-8, BOM, LF, CRLF, CR, aliases, comment and expression
boundaries, print prefixes, incomplete bytes and competing errors.
Each row below applies independently to both API masks. No previous
exact loss or changed incorrect record appeared in these comparisons.

| Native request set | Base | Candidate |
| --- | ---: | ---: |
| Encoding and continuation per mode | 5326/10566 | 10332/10566 |
| Competing errors, exec | 594/900 | 841/900 |
| Competing errors, single | 636/900 | 841/900 |

The exec compile residuals include 225 cases of a later malformed
call needing the missing-comma hint, nine earlier-line Latin-1 cases
from the separate invalid starred group rule and 59 competing failures
with a later open delimiter. Examples include `del 1, x(1 2)`,
`del (*é` followed by a closing parenthesis on the next line, and
`del a+,q` followed by an open parenthesis. Scanner precedence and
dictionary-key diagnostics remain separate. Sampling every seventeenth
encoding input yielded 586/599 file and 363/368 command matches.
Twenty-three valid inputs were never executed. Sampling every seventh
competition yielded 116/129 file and 88/96 command matches. The two
samples exclude 231 and 33 unavailable command comparisons respectively.

Do not combine these overlapping sets with the independent 96 records
on 38 sources, eight Latin-1 differences or 5920 changed misses. Those
require reviewer replay. Keep the 16 reduced discrepancies, two try
controls, normalized identifiers, guard, signature, unsupported codecs,
complex names, numeric and depth gaps open. Grammar stays 282/587 and
schema stays 655/807. M1-12 is active.

## Shared-host measurements

Blood 0.0.25 release, Clang 19.1.7 on Linux. The independently rebuilt
parent matched its published binary hash. Both executables were on the
same temporary volume. Alternating launch pairs include startup. Discard
20 warmups and retain 240 pairs per workload, with 1000 paired bootstrap
resamples. Times are microseconds. The comment case has changed stderr.

| Input | Median base / new | p95 base / new | Median ratio and 95% interval |
| --- | ---: | ---: | ---: |
| M0 print | 671 / 683 | 879 / 937 | 1.018 [0.988, 1.038] |
| Unsupported call | 676 / 681 | 867 / 841 | 1.008 [0.984, 1.030] |
| Call order | 677 / 688 | 849 / 825 | 1.017 [0.991, 1.035] |
| Conversion | 670 / 684 | 833 / 818 | 1.021 [0.997, 1.044] |
| Missing item | 654 / 669 | 816 / 801 | 1.022 [0.994, 1.043] |
| Deletion | 630 / 639 | 774 / 781 | 1.014 [0.999, 1.028] |
| Grouped condition | 666 / 673 | 800 / 823 | 1.011 [0.995, 1.033] |
| Continued deletion | 667 / 664 | 869 / 889 | 0.996 [0.978, 1.023] |
| Dangling operator before comment | 630 / 635 | 889 / 924 | 1.009 [0.990, 1.031] |

The binary grew from 2,030,640 to 2,031,984 bytes. M0 p95 rose by
more than 5%. All median intervals include one. Keep the dedicated
tail and memory investigation open.

## Independent review of 130c8a2

All 96 prior continuation errors, eight Latin-1 cases and 5,920
encoding and continuation records now match. These samples overlap.
All 3,564 grouped cases in each CLI mode and 36 formatted deletion
records retained their matches. The frozen sample gained 2,062 matches
without losing a previously exact result. All 5,226 successful tree
observations matched. The historical replay retained 9,615 API records
and 435 file cases.

A wider sweep gained 12,856 matches and changed 160 records across
40 sources that still disagree. Give those no credit. Keep 234 encoding
and 59 competing-error differences, the later scanner conflict, 28
dictionary records and missing-else precedence after a bad deletion
target open. Preserve the 16 reduced discrepancies, both try controls,
and existing grammar, valid-input, codec, depth and runtime limits.
Coverage stays at 80/96 reduced inputs, 282/587 grammar alternatives
and 655/807 observed schema states.

The worker repeated an interrupted historical VM run. Independent
verification encountered a 120-second VM timeout, signal 9 during
checks, statements and qualification, and a missing layout result.
The reviewer completed all six gates across unchanged retries with
single-CPU verification and a fresh qualification workspace. The
88-pair continuation CLI median ratio of 1.0912 had a wide interval
[0.4553, 2.2764]. Dedicated-host p95 and memory remain open.
