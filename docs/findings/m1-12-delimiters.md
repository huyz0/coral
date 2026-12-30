# M1-12 delimiters during a syntax retry

Two file failures on 3061227 illustrate the CPython 3.12.16 behavior.

* In `b"# coding:utf-8\nx =\nf'\xff'\n]"`, a prior incomplete assignment
  starts a syntax retry before the parser decodes the malformed f-string
  chunk. The scanner encounters the unmatched bracket on line four.
  Without the assignment, the chunk raises UnicodeDecodeError directly.
* In `b"\xef\xbb\xbf(\n'\xff'"`, the remaining opener on line one
  precedes the ordinary string syntax error on line two. Moving the
  opener to line two restores the literal error.

Use the immediate closing delimiter already found by the scanner when
the completed prefix or pending field has a syntax error before the
chunk. Preserve the direct codec path otherwise. At physical EOF check
the line of the innermost remaining opener only after checking for an
earlier error and a direct codec failure. Keep the original default
file reader, explicit continuations and active f-string frames separate.

## Checks

Run scripts/coral verify for the [delimiter group](../../tests/frontend/qualification/recovery.py)
and scripts/coral qualify for installed edits. The base fails the first
negative control. The byte exception helper now records direct decoder
exceptions for all four roots using the requested compile mode.

The group has 188 requests over 162 byte strings. All 176 AST-only and
166 ordinary exceptions match. Twelve balanced neighbors match trees,
tokens, spans and flags. VM and native agree on 363 requests. The 146
negative exec files match status, empty stdout and stderr. Malformed
bytes cannot enter the UTF-8 command lane.

The 96 prior file differences now match. Three declared or BOM readers
each gained 24 competing f-string cases and eight unclosed-opener cases.
The 32 default-reader controls stayed exact. A separate 2,560-file
survey rose from 2,284 to 2,560 exact refusals.

The 9,720-source exploratory sweep improved from 20,726 to 24,958 of
38,880 AST-only comparisons and 17,234 to 20,462 of 29,160 ordinary
comparisons. No exact record was lost. Another 264 and 144 respectively
changed but still differ. Examples include `b"(T)->(\n'\xff'"` in exec
and `b"pass\nf'{}\xff'\n]"` in single. Samples overlap.

Keep M1-12 active. Earlier invalid roots, single-statement boundaries,
Unicode escapes, broader parser recovery, resource limits, quiet-host p95
and prior compatibility exclusions remain open. No execution changes.

## Independent review of e08c09f against 3061227

All 96 prior differences matched in file mode. The 72 f-string and 24
unclosed-delimiter corrections retained 32 default-reader controls.
Together with the previous 192 indentation, 72 closing-bracket and 104
encoded-source inputs, 464 native and 928 VM observations matched.
The prior 1,328 UTF-8 regressions stayed resolved per compile mask.

On 24,545 fresh sources across 49,091 mode requests the reviewer found
2,491 additional exact AST-only and 2,119 ordinary results. Of the
13,937 and 9,649 remaining differences, respectively 259 and 159 changed
without becoming exact. All 636 successful reference ASTs matched.
No previously exact result was lost in these comparisons.

In a separate sample, nonzero-exit file matches rose from 5,097 to
5,267 of 6,047. Command matches held at 1,240/1,401 with 4,691 non-UTF-8
inputs excluded. Successful execution still matched only 10/273 files
and 7/228 commands. These samples overlap. The 371 authored and 1,372
installed inventory rows retained their fingerprints.

## Next qualification work

1. In the 9,720-source sweep, an earlier invalid root still needs priority
   over an unclosed opener in 240 AST-only and 120 ordinary comparisons.
   Another 24 in each mask require a multiple-statement error in single
   mode. Replay these with valid roots, genuine unclosed delimiters and
   single statements as controls. Preserve the 96 corrected files.
2. Return to the installed mutations. None of the changed inputs in that
   sweep share a source digest with the 79 outstanding invalid exec edits.
   Recompiling the distinct edits with CPython 3.12.16 groups the expected
   messages into 46 plain invalid syntax errors, 20 missing-comma suggestions
   and 13 others. Start with the 20 suggestions and paired negatives from
   the 46. Check grammar context, spans and error ordering before updating
   any fingerprints. These are target counts, not predicted gains.
3. Link new witnesses to the grammar and schema inventories. Track valid
   named escapes separately from invalid Unicode escape diagnostics.
   Keep valid-input, token, scope, resource, numeric, runtime and dedicated
   performance requirements open.
