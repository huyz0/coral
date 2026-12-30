# M1-12 escaped text and UTF-8 error positions

On 1300259, the CPython 3.12.16 file oracle and Coral differed for
`b"# coding:utf-8\n'\\xA\xc3f'"`. CPython reports byte 0xc3 in
position 0 with unexpected end of data. Coral reported position 3
with an invalid continuation byte.

In completed ordinary text containing a backslash, the decoder sees
each consecutive non-ASCII byte run before interpreting the escapes.
A backslash anywhere in the body selects this path. Walk back to the
start of the run and check the byte after the malformed sequence for
an ASCII boundary. A non-ASCII continuation failure stays inside the
run. The relative byte index counts preceding UTF-8 bytes, including
valid multibyte characters. Source offsets and the displayed literal
range still use the original position. Keep raw, bytes, unescaped text,
f-string middle tokens and file-header dispatch unchanged.

## Reproduction

Run scripts/coral verify for the [escape cases](../../tests/frontend/qualification/recovery.py)
and scripts/coral qualify for the installed inventory. The base fails
the named escape negative control. The strict set has 144 mode and input
pairs over 141 byte strings. Across exec, eval, single and func_type,
all 132 AST-only exceptions matched. Ordinary compilation matched all
129 applicable exceptions. All 12 valid inputs matched tokens, trees,
spans and flags. VM and native agreed on 285 requests. File checks
matched all 123 negative exec inputs with empty stdout. Malformed bytes
are outside the UTF-8 command lane.

The separate authored file sweep rose from 936 to 1,152 exact of 1,152,
including competing earlier failures and second-line declarations. A
2,560-source exploratory matrix increased AST-only matches from 2,016
to 6,240 of 10,240, ordinary matches from 2,016 to 6,240 of 7,680.
Neither sweep lost an exact result. In the matrix 2,816 AST-only and
1,056 ordinary outcomes changed but still differed. Examples include
a missing function-type root and a later unmatched closing bracket.
These samples overlap. The independent replay results follow.

## Independent review of 3b544ae against 1300259

All 104 original files now match CPython on status and both output
streams. The 78 prior matches held. The other 26 now report position zero,
including four with corrected decoder reasons. Both compile masks matched
all 104 exec requests, and the VM agreed with native on 208 requests.
Extending the comparison to single, eval and function-type inputs left
123 AST-only and 19 ordinary differences across the applicable modes.

On 15,339 fresh byte strings across 30,678 mode requests, exact diagnostic
matches increased by 2,684 AST-only and 2,670 ordinary with no observed
loss of previously exact results. Another 1,441 and 765 results respectively
changed but still differed. Of 1,756 successful CPython parses, native trees
retained 1,598 matches and 158 refusals. A separate nonzero-exit file
sample improved from 2,466 to 2,801 exact results out of 3,573. These
samples overlap. The earlier 1,328 UTF-8 regressions stayed resolved.

The installed inventory retained 396 exact diagnostics out of 475 distinct
invalid mutations. Next isolate the 72 cases with a competing unmatched
closing bracket. Check valid neighbors and earlier errors before changing
precedence. Keep the 144 missing-indentation cases and invalid Unicode
escape handling separate.

## Limits

A valid named escape such as `'\N{LATIN SMALL LETTER A}'` remains
unsupported by the AST adapter. The valid cases above use numeric
Unicode escapes, hex escapes, non-ASCII text and raw strings. No change
to execution, multiline recovery, bracket or indentation precedence,
codec coverage, resource limits or performance qualification. Keep M1-12
active and the dedicated-host p95 check open.
