# M1-12 — named escapes with replacement fields

CPython 3.12.16 ends a middle token at the closing brace of a
non-raw named escape. The [parser](../../src/strings.blood) previously
decoded such tokens only in a contiguous, standalone run. It now uses
the same scalar lookup as ordinary text for each middle token, retaining
the partial-window diagnostic guard. No rescanning of decoded braces as
fields. Raw literal text and doubled backslashes retain their spelling.

Three details affect the AST.

* In `f'{q:>5}'` the spec is a JoinedStr. In `f'{q:\N{LF}}'` the name
  and an empty final middle fold to a Constant with byte columns 5–11.
  A nested replacement keeps the JoinedStr. The buffer counts text
  pieces even when a long literal exceeds the scanner window target.
* In `f'{q=:\N{LF}}'` the label is `q=` at columns 3–6. Its span ends
  at the start of the folded spec. An explicit conversion ends the
  label at the exclamation mark instead.
* In `f'{x:{w}\N{LF}{k=}}'` the spec contains a newline followed by
  the source spelling `w}\N{LF}{k=` in the same Constant. A following
  field starts a new scanner run after a name. Literal text between
  the name and that field changes where the debug capture begins.

## Reproduction and limits

Run `python3 -ISB -X utf8 tests/frontend/qualification/named_fields.py`
after a release build with the pinned toolchain. The [supplement](../../tests/frontend/qualification/named_fields.py)
compares 105 valid trees and token streams and 20 syntax failures across
exec, eval, single and func_type. The normal compile lane excludes
func_type. The VM checks the native wires after differential comparison,
including mutations of AST and public token ranges. The 90 valid exec
cases each have a print prefix in the file and command checks. All
180 launches must refuse before output. Execution remains unsupported.

Independent review hit the 30-second VM test timeout when all five
long inputs shared the final classification batch. The supplement now
places one long input in each of the first five batches of eight for
classification. Token comparisons keep one per batch of four. The
inputs, tree checks, diagnostic wires and timeouts are unchanged.

A separate frozen native study of 135 expressions in four modes gave
476 exact valid trees (8 before) with matching public tokens, including
357 ordinary compilation comparisons (6 before). Repeating AST checks
at feature minors 5, 7 and 11 and with type comments at 12, plus normal
compilation at minor 5, found no false acceptance. Of 56 SyntaxError
inputs, 32 matched, 20 missed a diagnostic and four bytes/text mixtures
changed from absent to incorrect messages. Eight deep debug inputs
required ValueError and remained unstructured. No warning credit.

The historical [formatted text](m1-12-formatted-text.md) groups have
350 and 1,372 requests. Of these, 280 and 1,372 valid requests now
match the oracle AST, context and flags. The 70 deep ValueError requests
still refuse. Keep the separate [146 and 612 incorrect diagnostic
records](m1-12-debug-spelling.md) open. These studies overlap. No new
grammar or schema credit, execution result or performance claim.

## Independent review and remaining diagnostics

Review accepted `95f480d` after the batching correction. On the earlier
revision, classification test 120 reached 30 seconds twice at 8 MiB and
once at 4 MiB. The release binary was identical across revisions. Review
reproduced every assertion and ran the corrected supplement twice per
stack budget. No test limit changed. Existing expression and diagnostic
controls for the newly supported inputs now require positive comparisons.

At each budget, replay of 2,654 independent requests retained all prior
exact results and correct messages. However, 23 previously missing
diagnostics now give incorrect messages. Ten additional long inputs
showed the same gap. For example, a named escape followed by a field
containing `1+` gives generic invalid syntax instead of the specific
delimiter message. These counts are separate from the historical
diagnostic studies above. A refusal alone earns no diagnostic credit.

All 22 historical logs matched the worker, including the 1,652 valid
complex requests across the two formatted-text groups. The preflight
grid advanced from 48 to 53 of 53 valid files. Adverse files stayed at
42/63. Grammar stays at 403/587 and schema at 655/807. The 24 earlier
valid depth refusals, four suite and return misses, bare CR, NUL, codec,
warning, diagnostic, runtime and [caller-context gaps](m1-12-flat.md)
remain open. M1-12 stays active. Shared-host handler and Windows-1252
timings varied with run order. Dedicated p95 and peak RSS checks remain
outstanding.
