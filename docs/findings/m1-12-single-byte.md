# M1-12 • Two byte encodings and two type-comment forms

Base `e09cd473d928f8ef73f0e6003d9ddfde026a52a3`, Linux x86-64,
CPython 3.12.16, Blood 0.0.25 and Clang 19.1.7. Run the existing
`scripts/coral verify` and `scripts/coral qualify` gates, then run
`python3 -ISB -X utf8 tests/frontend/qualification/single_byte.py`.
This supplemental test requires the freshly built native CLI. Its
oracle digest fixes the input bytes, exception data, token records,
ASTs, flags, source coordinates and launch results. Only the random
staging directory in the frozen stderr is replaced. The actual launch
comparisons use the same filename and compare unmodified streams.

## Decoding

On the base, `#coding:cp1251` followed by `x='\xa4'` (one raw A4
byte) was refused. The same input was refused with `iso-8859-15`
or `windows.1252`. The first and last decode A4 as U+00A4 and
Latin-9 decodes it as U+20AC. CP1251 byte 98 hex is undefined,
including in comments. The diagnostic locates the first undefined
byte for the selected codec after physical CRLF folding. Compare
`#coding:cp1251\r\n#\x81\x97\x98\x99` with CP1252, where byte 81
hex already fails. The file reader treats bytes on the declaration
line separately. Dotted aliases are explicit. `cp.1252` stays unknown.

Mapping sources under the [Unicode license](../../UNICODE-LICENSE.txt)
were checked against every byte with the independent CPython decoder.

* [CP1251.TXT](https://www.unicode.org/Public/MAPPINGS/VENDORS/MICSFT/WINDOWS/CP1251.TXT)
  SHA-256 `d9d491808bd7956c26ef8ed07fa63015bfab32860720e07d5bf3a64a609927ee`.
  C0–FF map consecutively to U+0410–044F. Other differences use explicit entries.
* [8859-15.TXT](https://www.unicode.org/Public/MAPPINGS/ISO8859/8859-15.TXT)
  SHA-256 `bc72d7bd5be1d15bdad8e684f9ae9f573c361bb73812c3084ed1b7622a05e58f`.
  Eight replacements relative to Latin-1.

Each engine checks 512 single-byte records (509 decoded, two NUL
refusals and one undefined byte) plus four complete maps crossing two
64-scalar boundaries under LF and CRLF. NUL is a source restriction,
not an undefined codec entry. The 314 frontend inputs include all high
bytes in quoted strings, aliases, invalid cookies, BOM conflicts and
neighboring encodings. They give 294 valid trees and 20 invalid inputs.
The 619 requests count AST and ordinary compilation separately except
for the nine func_type sources. VM classifications and diagnostic
serializations compare with checked native results. Launches cover
42 accepted files, 84 negative files with no partial output and 14
commands whose text is already decoded.

## Structural evidence

The [pinned grammar](https://github.com/python/cpython/blob/v3.12.16/Grammar/python.gram#L1119-L1122)
has two ordinary func_type_comment alternatives. At line 1120 the
comment follows the header newline and precedes an indented block.
At line 1122 it is on the header line. The public COMMENT token line
distinguishes the two placements. Both require exact FunctionDef
type_comment values with flags 5120 and 4096 and absence with 1024
and 0. The same tests compare complete trees, UTF-8 spans, code flags
and a mutated field, a plain function, duplicate comments and an
unindented body. Of 20 requests, 14 produce exact trees and six are
refusals without diagnostic credit. Five token streams are checked
independently of flag selection.

This adds two disjoint structural witnesses to the [prior 401](m1-12-ordinary.md),
giving 403/587 by inspection, without parser branch instrumentation.
The remaining six ordinary alternatives still need the original
assignment-expression negative, interactive blank and end inputs,
and three error recovery paths. Schema remains 655/807.

## Boundaries

The separate preflight grid still excludes Shift-JIS (82 A0), Big5
(A4 40) and five combinations of formatted fields with named escapes.
Multibyte support needs strict lead and trail handling and source
offsets. Keep that separate from formatted text. Bare CR public token
records and embedded NUL file errors remain open, including
`#coding:windows.1252\rprint(7)\r` and `#coding:cp1251\nprint(7)\0\n`.
Neither a source refusal nor a generic syntax refusal earns structured
diagnostic credit. The [caller and stack limits](m1-12-flat.md)
remain in force. No runtime codec registry or new evaluator behavior
is claimed. Shared-host startup measurements cannot establish a
dedicated-host performance or memory result.

## Independent review and remaining qualification work

Independent review accepted the bounded correction at `269d87e` subject
to uninterrupted coordinator verification. The worker passed all six
gates. The reviewer passed five. Two aggregate verification runs hit the
600-second authored limit and one hit the 420-second diagnostic limit.
All 32 steps passed separately, including an authored run of 626 seconds.
These individual results do not count as an aggregate pass.

At each of 4 and 8 MiB, independent exact file comparisons rose from
278 to 882 of 992. No reproducible loss or degradation of a previously
correct diagnostic message was found in that sample. The 110 remaining
file differences and non-exact diagnostic and token records remain open.
Independent Blood checks passed 536/536 per engine. The separate grid
reached 46/53 valid and 30/63 adverse files. Depth remained 84/84 and
the extended sample 198/202, missing two suites and two returns. Review
reproduced all 22 historical logs, the 475 invalid and 208 valid mutation
controls, 82/96 reductions and 56 keyword fixes.

Fresh flat chains remain 252/252 per budget. Warmed and callback cases
each remain 168/252. Preserve the earlier 84 warmed gains and 84 losses,
the separate private losses of 83 accepts and one syntax classification,
84 callback misses and 21 independent warmed gains and losses each.
These counts overlap. The 24 earlier valid refusals and existing
diagnostic, resource, codec and runtime gaps remain open. M1-12 stays active.

For matching outputs on the review host, median candidate/base startup
ratios were 1.0072 for UTF-8 files, 1.0606 for invalid continuations and
1.0416 for malformed handlers. Profile both slower error paths and UTF-8
on a dedicated host. Fresh builds reproduced the worker hashes, but
historical binary differences remain unexplained. No cross-host speed
comparison or performance qualification follows.
