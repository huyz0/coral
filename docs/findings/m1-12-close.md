# M1-12 competing closing delimiters

Against dc11bc3, the last two invalid edits in the frozen installed
corpus now match CPython 3.12.16. Each mask moves from 473 to **475 of
475 distinct invalid edits** (476 to 478 of 478 paths). No other row
in the 1,372 observations changed. The 682 distinct installed modules
and 208 valid edits retain their results. Installed bytes are compiler
input only. No installed code runs as a test.

This completes one diagnostic inventory. Among the 102 original error
histories all 102 now match. Among the 96 distinct reductions only 76
match, up from 75. The original logging reduction still differs even
though the full mutation matches. No digests or deletion steps changed.

## Reproduction and boundaries

Use `scripts/coral verify` for the [focused probes](../../tests/frontend/qualification/recovery.py)
and `scripts/coral qualify` for the pinned installed sources and edits.
The qualification manifest pins both hashes and the zero-based byte
index. These short examples isolate the failures without distributing
the modules.

* Removing byte 125 at index 2356 in asyncio/base_tasks.py leaves a
  field open after a conversion. CPython reports the closing parenthesis
  against the opening brace, from line 87 column 75 to the same point.
  Reduce to `f'{x!r ():')` or `f'{x:')`. The old scanner stopped
  without a diagnostic. The diagnostic retry keeps the field brace on
  the bracket stack across the quote. It uses ordinary tokenization to
  find a field-level colon after an interrupted conversion and to skip
  strings, nested parentheses and comments after the quote. This applies
  only when there was no pending issue and a simple spec and conflicting
  close are visible within one physical line. Escapes or braces in that
  spec, deeper fields and later lines are outside this proof.
* Removing byte 40 at index 49614 in logging/handlers.py exposes a bare
  name followed by a string. CPython reports an unmatched right parenthesis
  at line 1236 column 48, also with equal end coordinates. Reduce to
  `x''` followed by a newline, a space and `)`. Coral formerly reported
  unexpected indentation. The prefix parse must fail at the string after
  a completed name before the indent. Blank and comment-only lines do
  not add statements. If the prefix parses, unexpected indentation retains
  precedence. A close on a different line is outside this retry.

Both checks operate only on diagnostic input without pending field
errors, decoder repairs or a partial stream. Neither changes successful
tokenization, parser acceptance or execution.

## Checks and exclusions

The 184 mode/input pairs on 74 byte strings include 28 valid full trees
and public token comparisons. Of 156 invalid requests per mask, the
parent missed 102 diagnostics and returned 48 wrong categories. The six
previous matches remain exact. All 156 now match, including physical
text and ranges. The VM checks 368 records against native. File and
command each compare status and both streams on 64 invalid inputs.

A separate development sweep of 13,463 sources includes conversions,
nested delimiters, comments, malformed UTF-8, cookies, BOMs, competing
errors and EOF. Each mask compares complete diagnostic outcomes,
including null for successful compilations. A null result alone does
not certify an AST.

| Lane | Parent | Candidate | Total |
| --- | --- | --- | --- |
| exec per mask | 4629 | 6113 | 13463 |
| single per mask | 4737 | 6026 | 13463 |
| eval per mask | 2991 | 4139 | 13463 |
| File sample | 668 | 850 | 1710 |
| Command sample | 457 | 623 | 1414 |

No exact losses or changed misses in this sweep. The command sample
excludes 296 ineligible byte strings. Counts overlap. Incorrect results
and generic refusals earn no credit.

Keep the independent inventories separate pending reviewer replay.
These include the 402 adjacency and 1827 normalized-name gains, 1032
normalized misses and 227 per CLI lane, 156 changed misses on 78 sources,
signature sets of 60, 726 and 955, 3564 grouped targets, 50 other cases,
1580 degraded messages, 36 deletions and four annotation discrepancies.
Grammar and schema remain 115/587 and 655/807. Broader recovery, codecs,
numeric and depth limits, 10,000 additions, runtime support, lookup RSS
and dedicated-host tail qualification remain open. M1-12 stays active.

## Independent review of b73872e

Review accepted this change for scanner error ordering. The 475/475
result covers distinct invalid edits in the pinned installed corpus.
The 208 valid edits retained their results. All 102 original cases in
the reduction histories matched. Only 76 of the 96 distinct reduced
inputs matched, up from 75. Keep the remaining 20 open.

Review found 11,478 exact valid tree observations. In a separate
187,886-record diagnostic study, 34,134 outcomes stayed exact, 62,196
became exact and 91,556 stayed wrong. No previously exact result was
lost in those comparisons. The CLI sample still had 445 file and
382 command differences. Do not add overlapping inventories.

Replay retained the 402 adjacency and 1,827 normalized-name gains
and checked the 154 signature cases, 9,615 earlier corrections and
435 files. The previously listed gaps remain open. A supplemental
script failed on missing grouped-target input. Review verified the
retry separately from the six clean gates. Of 587 grammar alternatives,
472 still lack witnesses. The 152 source-schema exclusions add no
observed coverage.

Shared-host M0 p95 rose from 815 to 930 microseconds in the worker
run and from 2,021 to 2,127 in review. Argument-order p95 rose from
1,175 to 1,247 in the worker run and fell from 2,636 to 2,307 in
review. Retain the 5% investigation trigger. Measure latency and peak
RSS on a quiet dedicated host before drawing performance conclusions.
