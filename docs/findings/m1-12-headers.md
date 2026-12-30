# M1-12 — unclosed parentheses in statement headers

For `if test(π:`, CPython 3.12.16 points at the colon with invalid
syntax. On 65c9315 Coral reported the opening parenthesis. The new
diagnostic retry applies to exec and single only, on a non-streaming
unclosed parenthesis without a pending field or earlier prefix issue.
It locates the first colon at the opening's depth on that physical
line and checks the header keyword. It requires the statement grammar
to stop at that same token with an ordinary failure. A colon consumed
as part of a lambda, annotation or slice cannot pass this test. Return
annotations, inline suite bodies and bare stars retain their own paths.
Parsing valid input and executing programs are unchanged.

## Installed inventory

Only twelve rows in the 1,372-row comparison changed, each from a
message difference to a full exception match under both masks.
This includes the five class headers, two function headers, three
if or elif conditions, one for iterable and one exception tuple.
Distinct invalid edits rose from 443 to 455 matches out of 475.
Counting paths gives 458/478, previously 446/478. Of twenty failures
(seven plain syntax and thirteen other), fifteen lack diagnostics,
two differ first in message, two in source text and one in category.
All 686 original paths (682 distinct) and 208 valid edits kept their
results. No installed source was executed.

The unchanged 102 deletion histories have 82 matching original
diagnostics, up from 70. The socketserver reduction also matches,
bringing distinct reduced matches to 65/96 from 64/96. Remaining
reductions retain their pinned signatures. The two updated fingerprints
record these transitions. The authored corpus fingerprint is unchanged.

## Coverage and limits

[header_ranges](../../tests/frontend/qualification/recovery.py) has
137 distinct requests on 70 byte strings. Both API masks match on all
77 negative requests. All 60 valid requests match trees, spans, tokens
and classification. VM compares 274 records against native. Both file
and command match all 40 refusals with empty stdout, previously eight
each. The thirty paired deletions use three layouts per header.

Each positive exec example below follows its deletion. Zero-based
indices are witnesses by inspection alongside the pinned
[grammar](../../tests/frontend/qualification/grammar.tsv) and
[field](../../tests/frontend/qualification/fields.tsv) inventories.

| Index | Production | Present fields |
| --- | --- | --- |
| 1, 7 | if_stmt, elif_stmt | If.test, If.orelse |
| 13 | class_def_raw | ClassDef.bases |
| 19, 25 | function_def_raw | FunctionDef.args, arguments.defaults (19) |
| 31 | slices | Subscript.slice |
| 37 | except_block | ExceptHandler.type |
| 43 | for_stmt | For.target, For.iter |
| 49 | while_stmt | While.test |
| 55 | with_stmt | With.items, withitem.context_expr |

A broader 7,511-string study gained 1,352 exec and 1,276 single
exceptions per mask. No previously exact record was lost and no changed
exception remained wrong in that study. Ordinary exec still misses
2,577 of 7,266 invalid requests and single misses 2,588 of 7,280.
Examples include a standalone call `f(x:` and the single-mode range
of a missing indent before `if q(x:`. Those cases remain in the
broader comparison. The strict gate measures only its listed families.

Keep the 1,580 already-inexact ordinary message degradations from
[comma recovery](m1-12-commas.md) open, along with earlier retry
and end-offset gaps, Unicode escapes, codec, numeric, depth, flat
10,000-addition, scope, wrapper and runtime debt. The 561 untraced
grammar alternatives and 152 unobserved schema states still require
qualification. A dedicated quiet host remains unavailable for cumulative
p95. Keep the sustained 5% trigger. M1-12 remains active.

## Independent review of 620d435

The blind study covered 30,624 distinct sources in four modes.
Each compile mask gained 663 exec and 554 single matches. All 2,434
improvements reproduced on native and VM, and 1,620 successful
trees matched including positions. The mixed set still had 39,842
AST-only and 30,789 ordinary differences across modes.

A separate stress study of 69,824 sources gained 18,607 matches per
mask with 64,683 remaining differences per mask. Neither study lost
previously exact records. On a separate sample of 1,375 invalid
inputs the command and file results each rose from 883 to 895 exact.
These studies overlap. Keep the previous 1,580 cases with degraded
messages visible even though this change left their output unchanged.
