# M1-12 completed productions and delimiter diagnostics

The [original qualification](m1-12.md) at 9df34ed remains the baseline.
Run `scripts/coral verify` for authored and focused checks and
`scripts/coral qualify` for the installed inventory and historical reductions.
Use CPython 3.12.16 solely as the test oracle. Never execute installed
modules or mutations as part of this comparison.

## Changes and limits

* After a dictionary entry or unpacking, retain the parsed key when its
  colon is missing. Use the expression's end column and report a zero end
  offset. Check physical lookahead, UTF-8 and the file reader's different
  treatment of the first newline in multiline keys.
* After keywords or mapping unpacking, require a positional suffix that
  consumes the closing parenthesis under the ordinary argument grammar.
  Report that closing token. The suffix cannot be a bare generator.
  The diagnostic retry runs only after the complete input scanned.
  Neither recovery runs on a failed scan or a decoder prefix.
* Only exec supplies a synthetic final newline for an unclosed delimiter.
  Eval and function-type roots forbid an unparenthesized assignment
  expression. Before reporting a top-level walrus ahead of an open
  delimiter, parse its entire left prefix as a root in that mode.
  No change to statement-mode scanner precedence or supported execution.

## Fixed inventories

Each native exception lane gains 21 exact installed mutations, 14 dictionary
keys and seven argument lists. The result is 397/478 path observations
(previously 376) and 394/475 distinct inputs (previously 373). Of the 81
remaining distinct errors, 63 differ and 18 lack diagnostics. The 686
installed paths, 208 valid edits and 371 authored requests retain their
original observations. VM selection on installed inputs remains sampled.

Keep all 102 original histories and their deletion ranges, including
repaired inputs. Pin the history bytes and both outcomes per history.
Require the historical discrepancy signature on unresolved inputs and an
exact ordinary compile exception on each resolved input. Seventeen pairs
match on both sides, four only before reduction and one only after it.
Eighty pairs retain both discrepancies. This gives 18/96 distinct reduced
matches. Deletions can change the grammar context.

The separate [focused cases](../../tests/frontend/qualification/recovery.py)
cover 104 mode and byte pairs across 56 byte strings. Native checks include
16 valid trees, 88 AST-only refusals, 68 ordinary compile refusals and exact
file (28) and command (27) output. One malformed byte string has no command
form. The VM compares classification, flags and diagnostic bytes on 184
requests. These inventories overlap and must stay separate.

M1-12 remains open. Incomplete argument lists, generator ambiguity, earlier
parser errors competing with scanner failures, suggestions and f-string
diagnostics still need work. All exclusions in the original findings remain,
including direct UTF-8 ranges, unsupported runtime inputs, compiler and scope
behavior, codecs, wrappers, numeric limits, recursion, the long addition
chain and unfinished grammar and schema coverage. No dedicated quiet host was available for p95.

## Independent review of 3098266 against 9df34ed

The reviewer compared 105,612 distinct mode and byte pairs. Of 103,585
syntax exceptions, exact observations rose from 40,208 to 51,626. No
previously exact exception was lost in either compile mode. The remaining
inputs comprised 515 successful AST parses and 1,512 decoding exceptions.
The reviewer reproduced all 288 paired command and file refusals. The
focused gate caught the old adapter on a positional argument after a
keyword. A separate sample of 230 edits disjoint from the published
inventory retained 42 valid outcomes. Exact invalid results rose from
148 to 152 of 188 in each lane. The earlier independent sample used
different inputs and cannot serve as the denominator for this comparison.

Next isolate a single family of missing diagnostics. Require a completed
grammar predicate, negative neighbors, exact locations in both compile
modes and atomic CLI rejection. Preserve historical failures for replay.
Keep retry suggestions and f-string errors separate. Report-only instruction
counts on fixed, digest-checked valid and malformed workloads could help
explain timing variance. Quiet-host latency and memory checks remain open.
