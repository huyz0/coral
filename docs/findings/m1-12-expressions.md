# M1-12 completed expressions and legacy names

On a6aab1d five installed edits lacked diagnostics and one had the
wrong category. Four now match CPython 3.12.16 under both masks.
Complete matches rise from **469 to 473 of 475** distinct invalid
edits (472 to 476 of 478 paths). Only four of 1,372 observations
changed. All 682 distinct modules and 208 valid edits retain their
trees, flags and public token records. No installed code ran.

The original exceptions in the 102 reduction histories move from 96
to 100 matches. Among 96 distinct reduced inputs, matches move from
73 to 75. The reductions for ast and fix_itertools_imports improved.
The smaller ntpath and sre_constants cases still differ. All original
digests and deletion sequences remain fixed.

## Diagnostic boundaries

See the [pinned grammar](https://github.com/python/cpython/blob/v3.12.16/Grammar/python.gram).

* In ast, invalid_group at line 1289 requires the closing parenthesis.
  Report the starred node including its star. A comma makes a tuple.
* In lib2to3/fixes/fix_itertools_imports, a completed conditional test
  reaches an equals sign. The invalid_expression arm at line 1171
  reports the missing else over the body and test nodes. This excludes
  redundant grouping. A comparison consumes its own operator.
* In ntpath and sre_constants, an isolated exclamation mark after a
  completed header test or comprehension filter cannot continue the
  test (lines 357 and 965). Report that token. Leave conversion fields
  and the distinct comparison operator alone.
* Lines 671–674 put invalid_expression and invalid_legacy_expression
  ahead of normal expressions. Line 1168 excludes NAME STRING from
  the comma suggestion. For a bare name followed by a string, use
  the normalized identifier to recognize print or exec. Require a
  parsed star_expressions operand at a boundary before issuing the
  missing-parentheses error. Use the original node coordinates even
  when the identifier has a compatibility spelling. This retry precedes
  the positional-after-keyword fallback in invalid_arguments. Restore
  the parser position and failure state on unsuccessful lookahead.

These diagnostics require a complete stream. No scanner, partial
decoder, runtime capability or global error ordering changed.

## Verification

Run `scripts/coral verify` and `scripts/coral qualify`. The new
[expression controls](../../tests/frontend/qualification/recovery.py)
cover 198 distinct mode and input pairs on 76 byte strings. They check
66 valid trees with tokens, 132 exact exceptions per mask, 396 VM
records against native and 53 full CLI results per lane. Earlier-error
cases include a valid print prefix followed by a refusal with no stdout.

The separate development sweeps compare complete diagnostic records
including null for success. Counts below are per mask. Inventories
overlap and are not added together.

| Inputs | exec before / after | single before / after | eval before / after |
| --- | --- | --- | --- |
| 4,310 completion and stream neighbors | 1795 / 2705 | 1824 / 2704 | 2586 / 3089 |
| 5,844 nested contexts | 1676 / 4150 | 1678 / 4152 | 3407 / 4562 |
| 19,230 previous adjacency cases | 8603 / 9219 | 8588 / 9204 | 10919 / 11535 |
| 5,616 previous additional cases | 3287 / 3358 | 3395 / 3466 | 3967 / 4025 |

No previously exact result regressed in these sweeps. In the first
study, `if print[1] ! 1: pass` changed but remains incorrect under exec
and single. CPython can parse the bracketed display as a legacy
operand. Coral reports invalid syntax at the exclamation mark. This
also accounts for the only changed miss in each new CLI sample
(451 to 615 of 941 files, 331 to 484 of 799 commands). Previous
adjacency CLI matches rose from 1098 to 1129 of 1772 files and
895 to 926 of 1546 commands. No exact CLI losses in either sample.

## Open work

The asyncio/base_tasks edit still lacks a diagnostic for a mismatched
delimiter inside a replacement field. In logging/handlers, unexpected
indentation still displaces an unmatched close. Both need scanner
ordering work separate from expression recovery.

The independent adjacency study reported 2859 changed misses across
1190 sources and 873 per CLI lane. Only the disclosed example and
authored neighbors were tested here. Keep the private totals pending
independent replay. Retain the overlapping signature findings (60,
726 and 955 changed misses including 118 degraded messages on 59
sources), 3564 grouped targets, 50 additional, 1580 degraded messages,
36 deletion and four annotation discrepancies. No credit for generic
refusal. Grammar and schema evidence remains 115/587 and 655/807.
Codec, scope, depth, numeric, long-chain and runtime limits remain.
The memory trigger and dedicated-host tail qualification stay open.
M1-12 remains active.

## Independent review of 9858b4f

Review accepted the bounded correction. All 9,446 successful tree
checks matched and the earlier 402 adjacent-expression gains held.
No previously exact output was lost in the comparisons. Among the
2,859 previously missed normalized-name API records, 1,827 now match.
These gains cover 686 of 1,190 sources in the argument family.
The other 504 sources account for 1,032 remaining expression-root
mismatches. Each CLI mode recovered 646 of 873 cases, leaving 227.

A separate interaction grid exposed 156 changed but still incorrect
records on 78 sources. For `if print[1] ! 1: pass`, CPython suggests
parentheses for print. The parent lacked a structured diagnostic and
the candidate reports invalid syntax at the exclamation mark. These
results earn no credit. The inventories overlap and must not be added.

Investigate scanner ordering next in asyncio/base_tasks.py and
logging/handlers.py with controls for earlier competing errors. Retain
the 3,564 grouped targets, 36 deletion records, four annotation cases,
50 other discrepancies, 1,580 degraded messages and the separate
signature inventories of 60, 726 and 955 changed errors. M1-12 stays
active. Grammar and schema coverage remain 115/587 and 655/807.
Lookup memory and quiet-host p95 measurements are still open.
