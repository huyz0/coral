# M1-12 — accidental assignment in a condition

On fd61024 the bytes adapter rejects `if π = 1: pass` without a
diagnostic. CPython 3.12.16 underlines the range from π through 1 and
suggests both comparison and assignment expression operators. For
`if s[:3] = q*3: pass` it underlines the subscript and suggests only
comparison. A grouped name has its own target range.

## Rule and boundaries

Record a lone equal token following the parsed test of if, elif or
while. Only a complete diagnostic token stream can use this retry.
Calls consume keyword arguments first. Comparisons, valid named
expressions and ordinary assignments retain their existing paths.
The right operand uses bitwise-or precedence. A following equal or
walrus blocks the suggestion. For a dangling binary operator, retry
once and require the entire shorter operand to parse. This matters for
the historical reduction ending in `q*`. Lookahead across a physical
line retrieves the earlier source line without its terminator.

## Evidence

Both API masks now match 460/475 distinct invalid installed edits,
up from 455. Counting paths gives 463/478, up from 458. The only five
changes among 1,372 observations replace missing diagnostics with
complete matches for two names, two calls and a subscript. Their five
reductions also match. All 102 histories retain the same source digests
and deletion steps. Original matches rise from 82 to 87 and distinct
reduced matches from 65 to 70 of 96. This explains both fingerprint
changes. All 686 original paths (682 distinct) and 208 valid edits
retain their results. Installed source was never executed.

[condition_ranges](../../tests/frontend/qualification/recovery.py)
covers 187 requests on 95 strings. All 119 invalid requests match
exception fields under each mask. All 68 valid requests match trees,
UTF-8 spans, tokens and classification. VM compares 374 records with
native. Both command and file lanes rise from 6 to 61 exact refusals
out of 61 with empty stdout, including a preceding print statement.

The broader 4,264-string comparison gains 808 exec and 788 single
matches per mask without losing an exact result. No changed exception
remains wrong there. Ordinary exec still misses 1,607/3,414 invalid
requests and single misses 1,578/3,420. The study includes out-of-scope
forms such as `if (x = v): pass` and `if a+b = x: pass`. No eval or
function-type outcomes changed. Do not sum overlapping studies.

## Coverage and remaining work

Zero-based exec witnesses below are by inspection. These links to the
[grammar](../../tests/frontend/qualification/grammar.tsv) and
[fields](../../tests/frontend/qualification/fields.tsv) do not assert
PEG branch traces.

| Index | Production or diagnostic | Present fields on valid examples |
| --- | --- | --- |
| 0, 2, 6 | if_stmt with comparison | If.test, Compare.ops, Call.keywords, Subscript.slice |
| 12, 13 | assignment_expression | NamedExpr.target, NamedExpr.value |
| 28, 56 | elif_stmt, while_stmt | If.orelse, While.test |
| 1, 3, 5, 7, 9 | invalid_named_expression | Rejected before AST return |

Of fifteen remaining installed failures, ten lack a diagnostic, two
first differ in message, two in text and one in category. Retain the
[1,580 message degradations](m1-12-commas.md), earlier recovery and
end-offset gaps, codec, numeric, scope, wrapper, depth, 10,000-addition
and runtime limitations. Prioritize valid named Unicode escapes and
classifying the 561 untraced grammar alternatives and 152 unobserved
schema states. The dedicated quiet p95 host remains unavailable. Keep
the sustained 5% trigger and M1-12 active.

## Independent review of 931a085

The reviewer froze 75,704 distinct inputs before inspection. AST-only
and ordinary compilation each gained 6,772 exec and 6,640 single matches.
No previously exact result was lost in this study. Both revisions matched
15,289 successful trees. The adversarial inputs still produced 99,529
AST-only and 93,137 ordinary differences across modes.

In a separate grouped-target study each API gained 35,880 matches but
7,128 previously missing diagnostics per API changed to incorrect hints.
For example, CPython reports plain invalid syntax at the equals sign in
`if (x,)[0]=1: pass`. Coral now suggests equality on the subscript.
All 3,564 affected files and the corresponding commands still failed
with empty stdout. Preserve these failures and check the initial atom
and grouping before expanding suggestions. Another expression study
found 737 incorrect hints and 45 wrong ranges among 782 changed misses
per API. These studies overlap.
