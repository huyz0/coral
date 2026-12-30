# M1-12 adjacent expressions and malformed calls

On 294e649 the installed mutation corpus reproduced 12 distinct failures
under each mask. Eight lacked diagnostics, two differed first in source
text, one in message and one in category. Six improvements increase
complete matches from **463 to 469 of 475** distinct invalid edits
(466 to 472 of 478 paths). No previously exact installed result changed.
Both masks agreed on all six changes. The VM reproduced all 24 native
records for the 12 failures using the original single-request test width
and timeout. Twelve records still disagree with CPython across the masks.

## Why the error location changes

References are to the pinned
[CPython 3.12.16 grammar](https://github.com/python/cpython/blob/v3.12.16/Grammar/python.gram).
Only diagnostic retries on complete streams changed. The ordinary
grammar, runtime, incomplete scanner and streaming decoder decisions
are unchanged.

* In _osx_support and sqlite3/__main__, a second expression begins with
  a multiline call. Lines 1168–1170 read the second operand before
  suppressing the comma suggestion at level zero. Keep the error on
  the adjacent name. If the lookahead crossed a line, retrieve the
  original line without its terminator. A completed formatted string
  can also be the second operand, as in idlelib/stackviewer.
* In lib2to3/pgen2/grammar a dotted reference is followed by empty
  brackets. Line 825 requires slices. Point at the closing bracket.
  Restrict these retries to a standalone name or dotted reference.
  Nested displays and soft keywords can select different productions.
* In lib2to3/fixes/fix_asserts and turtledemo/two_canvases a keyword
  argument is followed by a name adjacent to an ordinary string.
  Line 1168 excludes NAME STRING from the comma suggestion. The second
  args at line 1143 can end after that name. Lookahead through the
  legacy expression at 1160–1163 reaches the call close or the equals
  of a following keyword. Require a parsed name, a decodable literal
  and one of these boundaries. Preserve the unpacking-specific message.

All 686 installed paths (682 distinct) and 208 valid edits retain
their results. Exactly six of 1,372 observations changed. Original
matches among the 102 reduction histories rise from 90 to 96 and
distinct reduced matches from 72 to 73 of 96. Only the _osx_support
reduction also gained a match. Source digests and deletion steps stay
fixed. Installed inputs are never executed.

## Controls

Run `scripts/coral verify` and `scripts/coral qualify`. The new
[adjacency inventory](../../tests/frontend/qualification/recovery.py)
covers 200 mode and source pairs on 80 byte strings. All 57 valid
trees, token streams and context checks match. Each mask matches
137/143 exceptions, with four message differences and two missing.
Each CLI lane matches 59/61 complete refusals, including status and
both streams. The VM agrees with native on 400 classifications and
diagnostic records, including the discrepancies. The six mismatches
per mask stay in the fingerprint. They involve a formatted string
inside a group and an unfinished call after an adjacent string.

Additional sweeps compare diagnostic results, including null on valid
inputs, separately from tree coverage. Counts overlap across studies.

| Study | Distinct sources | exec before / after | single before / after | eval before / after |
| --- | ---: | ---: | ---: | ---: |
| Adjacent expressions, calls and malformed bytes | 19,230 | 4,617 / 8,603 | 4,618 / 8,588 | 7,419 / 10,919 |
| Earlier errors and surrounding contexts | 5,616 | 1,364 / 3,287 | 1,886 / 3,395 | 3,277 / 3,967 |

Each mask produced those counts. No exact result was lost and no
changed result remained wrong in those sweeps. A separate CLI sample
rose from 711 to 1,098 of 1,772 files and 520 to 895 of 1,546 commands.
226 byte sources were ineligible as command arguments. No previously
exact CLI result regressed. All launches refused with empty stdout.

## Remaining work

Five installed edits still lack structured errors. These involve
a starred group in ast, lone exclamation marks in ntpath and
sre_constants, a replacement-field mismatch in asyncio/base_tasks,
and a missing else in lib2to3/fixes/fix_itertools_imports.
In logging/handlers the error category still differs for unmatched
close versus indentation. No installed message or source-text
differences remain as the first divergence.

Keep the overlapping signature review observations open (60, 726 and
955 changed misses including 118 degraded messages on 59 sources in
the second study). Also retain the 3,564 grouped-target, 50 additional,
1,580 degraded-message and 36 deletion records for separate recovery.
Only disclosed inventories are replayed by this lane. No extra grammar
or schema credit. Keep 115/587 witnessed alternatives and 655/807
observed schema states. Codec, numeric, scope, recursion, 10,000-addition
and runtime limitations remain. M1-12 stays active.

## Performance

Shared host, 240 interleaved process pairs per workload after 20 warmups.
Wall times in microseconds, paired bootstrap 95% intervals on median
ratios. The adjacent-string row changes the rendered refusal.

| Command | Median base / new | Ratio and interval | p95 base / new |
| --- | --- | --- | --- |
| M0 print | 739 / 748 | 1.011 [0.986, 1.038] | 1008 / 960 |
| Valid call refusal | 753 / 760 | 1.010 [0.989, 1.033] | 1028 / 984 |
| Argument order | 743 / 738 | 0.994 [0.965, 1.019] | 1040 / 1064 |
| Adjacent string | 651 / 662 | 1.016 [0.996, 1.033] | 922 / 929 |
| Multiline call | 657 / 652 | 0.993 [0.975, 1.017] | 821 / 826 |

Release size grew from 2,014,384 to 2,016,368 bytes. Retain the 5%
investigation threshold, named lookup memory investigation and dedicated
quiet-host tail follow-up. No tail parity claim.

## Independent review of 1902696

The reviewer accepted this bounded change. Across 15,054 frozen
probes, 402 API results became exact and none lost an exact match.
All 4,670 fresh and 3,515 earlier valid tree observations matched.
The focused suite matched 57 valid cases, 137 of 143 errors per mask
and 59 of 61 refusals per CLI mode. VM agreement on an incorrect
result earns no compatibility credit.

A separate stress study found 2,859 changed but still incorrect API
records across 1,190 sources involving names that normalize to
`print` or `exec`. Of these, 1,833 previously lacked a structured
diagnostic and 1,026 already had a wrong message. The CLI replay
found 873 changed mismatches per mode. For `f(k=1, ｐｒｉｎｔ "x")`
CPython suggests parentheses around the print argument. The base
refused generically and the candidate reports a positional argument
after a keyword. Investigate normalized names in legacy error selection
alongside raw spellings and ordinary keyword and unpacking controls.

The reviewer replayed the overlapping signature inventories of 60,
726 and 955 changed errors, the 404 compound residuals, four annotation
cases per lane, 3,564 grouped targets, 50 additional discrepancies,
1,580 degraded messages and 36 deletion records. Keep these open and
separate. All 24 individual installed VM checks agreed with native.
The earlier combined VM timeout remains operational debt. Five missing
diagnostics and one category mismatch remain in the installed set.
M1-12 and the memory and quiet-host p95 follow-ups remain open.
