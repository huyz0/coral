# M1-12 — named assignment and recovery expressions

The coverage ledger moves from 403 to **407 of 587** ordered alternatives
by structural inspection. There are no dynamic PEG counters. The pinned
[index](../../tests/frontend/qualification/grammar.tsv) remains unchanged.
Regenerate it with [grammar.py](../../tests/frontend/qualification/grammar.py)
on CPython 3.12.16 Grammar/python.gram, SHA-256
`efc77bdaffa4816c7e98e44396679d97d19a3a357b61d20790806317343fa7e6`.

## Restored negative control

The original [assignment_expression/1](../../tests/frontend/qualification/arm_cases.py)
at line 699 still uses `(size := n)`, `(size == n)` and `(size := )`.
The first gives a NamedExpr with a Store name, the second a Compare.
In the third, the grammar commits after := and requires an expression.
The closing parenthesis gets SyntaxError at offsets 10–11.

The [diagnostic](../../src/parse_diagnostics.blood) checks a consumed
COLONEQUAL immediately before a closing delimiter, allowing comments
and non-significant newlines. It runs in the existing complete-input
missing-item path and excludes replacement fields. No acceptance change.
The 78 original triples now require 468 exact classifications and
diagnostic wires, 158 trees and 78 file and command negatives per CLI
lane. Only the original negative changed in that inventory. Subsequent
gates inherit one more witness with their observation hashes unchanged.

A separate frozen native comparison of 438 mode inputs gained 81 AST
diagnostics, 81 normal diagnostics and 48 file and 48 command matches.
It retained every exact result. Of those same inputs, 61 AST diagnostic
and 57 normal diagnostic records still differ, including 47 missing in
each lane. Each CLI lane still differs on 25 of 99 negative launches.

## Distinguishing the three recovery operands

Run `scripts/coral verify`, then run `python3 -ISB -X utf8` on
[single_byte.py](../../tests/frontend/qualification/single_byte.py) for
the two earlier comment witnesses and on
[retry_arms.py](../../tests/frontend/qualification/retry_arms.py) for
the new recovery witnesses. The cumulative counts are 116 after arms,
285 after further, 402 after ordinary, 404 with the two comment forms
and 407 with these three additional alternatives.

At line 1168, invalid_expression uses expression_without_invalid as
the right operand. The missing-comma suggestion spans the entire pair
inside the list. Each left name avoids soft keywords and the legacy
statement guard. A comma inserted before the right operand exposes its
complete subtree. A competing operand changes both shape and end offset.

| Alternative | Line | Invalid list | Repaired right operand | Competing operand |
| --- | ---: | --- | --- | --- |
| expression_without_invalid/1 | 1157 | `[π χ if β else γ]` | IfExp | `χ or β` |
| expression_without_invalid/2 | 1158 | `[δ r or s]` | BoolOp with Or | `r if s else t` |
| expression_without_invalid/3 | 1159 | `[ω lambda ξ: ξ+1]` | Lambda | `v and u` |

The first span extends through γ, excluding a prefix ending at χ.
The second has a complete disjunction and no conditional suffix.
Only the third begins with lambda. Public tokens, exception records
and mutated end offsets check the failing inputs themselves. Across
exec, single, eval and func_type the supplement checks 48 streams,
24 repaired trees and 84 requests per engine. All six negative exec
cases check status and both streams in both CLI lanes. The VM compares
native serialization after independent oracle checks. These sources
already worked on the parent. No incidental credit for enclosing rules.

## Open evidence

The two remaining ordinary entries are statement_newline/3 and /4
(lines 101–102). CPython's prompt tokenizer can deliver a blank NEWLINE
for a synthetic Pass. Its ENDMARKER action signals interactive exit.
See Parser/tokenizer.c lines 1790–1798 and Parser/pegen.c lines 12–18
in the pinned source. Empty bytes, LF, CRLF, a space-only line and a
comment line under string-mode single compilation instead raised
SyntaxError. Coral lacked those five records. A real prompt and
session-end contract is needed to demonstrate both behaviors.

Other uncredited entries comprise 126 diagnostic, 49 retry-reference
and three inline errors. The next candidates are invalid_expression/1
and invalid_legacy_expression/1 with separate expression/1 and /2
controls. Level-zero adjacency, NAME STRING, soft keywords and actual
parenthesized calls must compete. Incomplete right operands such as
`[π χ if β]` and `[π χ or ]` still give wrong messages. The schema
remains 655/807. The earlier [named-field limitations](m1-12-named-fields.md),
runtime, recursion, codec and performance gaps remain open.

## Independent verification

Review accepted the bounded diagnostic and four structural witnesses at
`c67cfb9`. The reviewer rebuilt the pinned index and reproduced the
original 78 triples with matched adapters and CLIs. For each 4 and 8 MiB
stack, 4,248 fresh private cases gained two exact records in each
diagnostic lane with no exact losses. Syntax still had 439 missing and
231 other differences, normal compilation 434 missing and 229 other
differences. A separate challenge of 931 inputs gained 376 exact
records, leaving 384 missing and 14 category errors. These studies
overlap and must be counted separately.

The 438-input study also matched 773 VM requests and diagnostic wires
to native per stack. Native agreement does not resolve the differences
with CPython. All 2,654 prior private cases retained their results,
including the 23 missing-to-incorrect diagnostic transitions. Keep
the ten longer examples, 146 and 612 historical differences and 70
unstructured ValueErrors open. All 22 historical logs matched the
worker. The grid remains 53/53 valid and 42/63 adverse, with 82/96
reductions, 24 valid depth refusals and four suite and return misses.
Fresh flat chains remain 252/252 and primed and callback checks each
168/252. See [caller limits](m1-12-flat.md). Dedicated p95 and RSS
measurements and Windows-1252 profiling remain outstanding. M1-12
remains active.
