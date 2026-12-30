# M1-12 closing delimiters after malformed ordinary strings

On 0081e2c, CPython 3.12.16 reports an unmatched closing bracket on
line three for `b"# coding:utf-8\n'\xff'\n]"`. Coral reported a Unicode
syntax error on line two. Retain the immediate delimiter error already
found by the diagnostic scanner when the first malformed non-comment
byte belongs to a completed single-line ordinary string. The tokenizer
can expose this error during a syntax retry. Preserve the separate
default file reader, prior indentation checks, direct f-string chunk
errors and active replacement fields. Exclude explicit joins, unclosed
openers at EOF and single mode after an earlier logical newline.

## Evidence

Run scripts/coral verify for the [authored group](../../tests/frontend/qualification/recovery.py)
and scripts/coral qualify for the installed inventory. The base fails
the first negative control. The group contains 289 distinct mode and
input pairs on 265 byte strings. The 72 prior file cases combine direct
UTF-8 or BOM, six literal forms, three separators and two bad bytes.
All 72 match, as do 144 variants with the other closing delimiters.

* All 277 AST-only and 268 applicable ordinary exceptions match. The
  12 successful parses match trees, spans, flags and token records.
* VM and native agree on 566 requests. All 250 negative exec files
  match status and stderr with empty stdout. Invalid bytes cannot be
  supplied by the UTF-8 command lane.

Separate exploratory samples overlap. The 6,912-source matrix improved
from 9,120 to 17,632 exact AST-only records of 27,648, and from 8,144 to
14,336 ordinary records of 20,736. All changed records matched. A separate
file sample rose from 1,872 to 2,208 exact refusals of 2,304. Neither
sample lost an exact result.

## Boundaries

Of those 96 file differences, 72 involve an earlier syntax error before
a malformed f-string chunk, as in `b"# coding:utf-8\nx =\nf'\xff'\n]"`.
The other 24 start with an open parenthesis, for example
`b"# coding:utf-8\n(\n'\xff' + ']'"`. The quoted bracket is data.
Single mode with a preceding logical line remains conservative because
a prior statement can already have completed. Keep the 144 missing
indentation cases, invalid Unicode escapes, valid named escapes, broader
parser recovery and all prior qualification exclusions open. No change
to execution. M1-12 remains active pending further work and quiet-host
p95 measurement.

## Independent review of ec2f9e2 against 0081e2c

The reviewer reproduced all 72 bracket failures on the published parent.
The candidate matched all 36 files with a byte-order mark and 36 with
a UTF-8 declaration. The original 104 encoded-source files stayed exact.
For these 176 inputs, native exec matched both compile masks and all
352 VM requests agreed with native. The earlier 1,328 UTF-8 regressions
stayed resolved in each mask. The encoded file study reached 2,010 exact
refusals out of 2,010, excluding 102 successes.

The fresh sample had 19,466 byte strings and 38,933 mode requests.
AST-only and ordinary comparisons gained 5,374 and 4,451 exact results
respectively, leaving 10,190 and 7,078 differences. No previously exact
result was lost in those checks. Of 555 reference AST successes, native
retained 521 matches and 34 refusals.

The separate nonzero-exit file sample improved from 3,712 to 4,226 exact
results out of 4,802. Command failures stayed at 558/643. Successful
execution remained limited to 49/222 exact files and 25/131 commands.
The command sample excluded 4,250 unrepresentable inputs. These samples
overlap. The 371 authored and 1,372 installed rows were unchanged,
including 396/475 exact diagnostics on distinct invalid installed edits.
