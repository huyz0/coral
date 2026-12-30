# M1-12 missing operands, elements and names

Against 9a8f33b this change fills an absent parse diagnostic only after
the scanner has completed, outside f-string replacement fields, when the
ordinary parser has no existing diagnosis. It never retries a scanner
error, changes acceptance or changes an AST. No new grammar credit.

## Reduction accounting

Replaying the 102 deletion histories against CPython 3.12.16 gives 96
distinct reduced byte strings. The base matched 76. Of the 20 differences,
seven lacked diagnostics, eleven had the wrong message, one had the wrong
category and one the wrong source text. Four previously missing errors now
match all exception fields. Reversing just those four final booleans in
the replay vector reproduces the previous SHA-256. The original 475
distinct invalid installed edits and 208 valid edits have separate
denominators. No reduction is an additional installed edit.

The pinned [grammar](https://github.com/python/cpython/blob/v3.12.16/Grammar/python.gram)
requires a NAME after a primary's dot (818) and after class and def
(251–278). For example, the opening parenthesis in `().(x)` or
`class (B): pass` cannot start that name. A list (931) uses the
comma-separated star_named_expressions production (692). Its optional
trailing comma does not admit a second comma in `[x,,y]`. A term
(790–797) after multiplication requires a factor before the comma in
`(p*,)`. The error belongs to the offending token in each case.
The reductions come from sre_constants, pgen2/grammar, ntpath and ssl
respectively. A leading unpack or parameter star is not evidence for
a binary operator. Retain the existing specialized diagnostics first.

Run `scripts/coral qualify` for the original and reduced histories and
`scripts/coral verify` for the independent item_ranges boundary controls.
The [generator](../../tests/frontend/qualification/recovery.py) supplies
82 mode/input pairs. Six valid and ten invalid function types have no
ordinary compilation lane. The other modes cover exec, single and eval.

| Observation | Base | Candidate |
| --- | ---: | ---: |
| Native trees, UTF-8 spans and public tokens | 33/33 | 33/33 |
| Native AST-only diagnostic requests including valid controls | 57/82 | 82/82 |
| Native ordinary diagnostic requests including valid controls | 41/66 | 66/66 |
| File status, stdout and stderr | 2/16 | 16/16 |
| Command status, stdout and stderr | 2/16 | 16/16 |

The VM compares all 148 classification and diagnostic requests with
the native adapter. No generic refusal earns credit. An invalid suffix
after print must leave stdout empty. No boundary cases were skipped.

A separate native composition sweep includes comments, CRLF, operator
families, incomplete bytes, malformed prefixes, pending delimiters,
f-strings and prior errors. Across 1,384 inputs per mode and mask
(9,688 requests), 6,119 exact records became 8,423. All 1,265 remaining
nonmatches were unchanged. A preliminary version supplied the wrong
generic message inside replacement fields. The final comparison excludes
no such probes and leaves their existing failures visible.

## Sixteen remaining reduced differences

* Missing diagnostics for two dictionary retries after a name followed
  by a brace (aliases and html/entities) and an incomplete replacement
  after a name (stackviewer).
* Five syntax errors displaced by a later unclosed parenthesis
  (textpad, ascii, cookiejar, bootstrap_external and fix_renames).
* Three missing-comma suggestions lost to generic syntax (cp850, cp852
  and euc_jp), one dictionary colon lost to a comma hint (cp863), and
  two positional-after-keyword messages lost to syntax (gb2312 and
  fix_asserts).
* Indentation displaces an unmatched closer in logging/handlers.
  The multiline sqlite3 reduction has incorrect source text.

The two try-handler controls remain deferred. The 248 independent probe
differences, grouped targets, deletion, normalized identifiers, guard,
signature and degraded messages are separate, overlapping inventories.
There is no inferred improvement on reviewer-only data. Coverage stays
282/587 alternatives and 655/807 observed schema states. The 152 source
exclusions receive no credit. Complex formatted names, codec, numeric,
depth and long-chain gaps remain open. M1-12 stays active.

## Performance investigation

Shared Linux host, Blood 0.0.25 release, Clang 19.1.7. Alternating CLI
pairs include process startup, with 20 warmups and 240 retained per
workload. Times are microseconds, base then candidate. Intervals use
1,000 paired bootstrap resamples of the median ratio.

| Workload | Median | p95 | Candidate/base median and 95% interval |
| --- | ---: | ---: | ---: |
| M0 print | 684 / 709 | 1262 / 1529 | 1.037 [1.007, 1.066] |
| Unsupported call | 644 / 681 | 849 / 876 | 1.059 [1.038, 1.071] |
| Call argument order | 641 / 680 | 824 / 841 | 1.061 [1.046, 1.079] |
| Invalid conversion | 651 / 684 | 842 / 852 | 1.052 [1.027, 1.072] |
| Missing operand | 624 / 655 | 753 / 790 | 1.051 [1.037, 1.069] |

Binary size grew from 2,023,664 to 2,025,776 bytes. The missing-operand
comparison includes changed stderr. Four median ratios cross the 5%
investigation threshold, including paths outside this diagnostic.
Keep startup, RSS and dedicated-host tail work open. No speed claim.

## Independent review of 8f74ade

Review accepted this bounded change. Its 40,771 frozen requests
retained 27,279 exact results, gained 1,042 and left 12,450 unchanged
misses. The 13,345 valid checks matched. No previously exact comparison
was lost in the reviewed samples.

Wider testing found 500 records on 185 deletion sources where the
new fallback supplies an incorrect diagnostic in place of a generic
refusal. Of these, 316 have the right message but a wrong range and
184 have a wrong message. In `del a+,q` CPython points to offset 6
and Coral points to 7. Another 28 records on eight dictionary sources
also changed but remain incorrect. For `{a:1,x+,}` CPython gives a
colon-specific error and Coral reports invalid syntax. These get no
credit. Prioritize deletion and dictionary error selection before
extending this fallback. Overlapping stress tests found 13,860 changed
deletion misses on 3,630 sources and 2,688 dictionary misses on 672
sources. Do not sum these inventories.

Keep 16 reduced inputs and both try-statement controls open, along
with the existing grouped-target, deletion, normalized-name, guard,
signature, codec and valid-input gaps. The short 112-pair independent
timing check was noisy and the missing-operand output changed. Keep
the four worker medians above the investigation threshold visible
until matched-output repeats, dedicated p95 and RSS checks resolve
the cost. No performance or M1 signoff.
