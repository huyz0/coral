# M1-12 — rejected roots before delimiter retry

Against bbd08f36, CPython 3.12.16's bytes API selects the earlier syntax
error when a malformed literal follows an unclosed delimiter in an
already rejected root. Limit this check to the existing decoding retry.
A function type needs an opening parenthesis. In other modes a completed
expression before an arrow rules out a return annotation. In single mode
ask the existing grammar about multiple statements before the exec retry.

The [root_ranges cases](../../tests/frontend/qualification/recovery.py)
cover all 240 AST-only and 120 ordinary invalid-root disagreements changed
by the delimiter correction, plus 24 multiple-statement disagreements per
mask. These are overlapping requests. The strict set has 306 requests
on 206 byte strings, with 286 AST-only errors, 163 ordinary errors and
20 valid trees (16 also compiled). File execution checks 44 exec errors
including empty stdout. Command arguments cannot represent these arbitrary
source bytes.

On the same 9,720 sources, exact AST-only records rose from 24,958 to
25,522 of 38,880 and ordinary records from 20,462 to 20,906 of 29,160.
On 6,400 neighboring sources, the corresponding counts rose from 10,566 to
13,172 of 25,600 and 8,869 to 11,310 of 19,200. Neither sweep lost a prior
match. Other competing syntax and decoding errors remain unresolved.

## Witnesses and limits

Zero-based positions 40, 87, 134 and 261 witness the file, interactive,
eval and func_type roots in [grammar.tsv](../../tests/frontend/qualification/grammar.tsv)
lines 86–89. Their nonempty Module.body, Interactive.body, Expression.body
and FunctionType.argtypes and returns correspond to
[fields.tsv](../../tests/frontend/qualification/fields.tsv) lines 3, 8, 10,
13 and 14. Positions 300 and 303 preserve FunctionDef.returns (line 23).
These repeat existing witnesses. The baseline gaps of 561 alternatives
and 152 field states remain open.

Installed-library invalid edits remain at 396/475 distinct exact diagnostics.
The 79 remaining include 20 missing-comma suggestions, 46 plain syntax
errors and 13 others. Parser suggestions, Unicode escapes, resource limits
and dedicated-host p95 qualification remain separate. M1-12 stays open.

## Independent review of de1f119 against bbd08f3

The previous 408 incorrect records represent 264 distinct mode and
source pairs. Both native and VM replay matched the reference. The prior
464 decoding, indentation and bracket controls also passed, with 928 VM
observations. These samples overlap.

On 23,787 fresh sources and 95,148 mode requests, AST-only comparisons
gained 3,530 exact outcomes and ordinary compilation gained 3,101.
No previously exact result was lost. On this adversarial set 39,996
AST-only and 28,580 ordinary differences remain. All 988 successful
reference ASTs matched. Only 51 of 224 successful reference executions
matched in the new CLI sample. Syntax agreement does not imply execution
support.

A separate single-mode stress set of 33,600 requests gained 8,484 exact
results per mask, leaving 17,642 mismatches per mask. In 606 changed
mismatches per mask the multiple-statement message now matches but the
end offset and corresponding exception argument differ. Preserve these
as failures, along with the 120 AST-only and 100 ordinary retry cases
that still differ.

## Next qualification work

Target contextual missing-comma suggestions for keyword values,
dictionary entries and defaults. The adjacency study retained 180 valid
neighbors and matched only 36 of 180 invalid inputs. Use the 20 missed
installed suggestions as targets and the 46 plain syntax errors as
controls, including parameter and import contexts. Check locations and
both compile masks. Preserve the original reduction histories and require
a per-input explanation before refreshing any fingerprint. Link each
new grammar witness and field state to a concrete example. Keep the
single-mode end offsets and Unicode escapes as separate follow-ups.
