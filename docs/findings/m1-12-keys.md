# M1-12 dictionary keys and unfinished handlers

Base 7121322. The oracle is CPython 3.12.16. Reproduce the fixed
inventory with `scripts/coral verify` and the 102 reduction histories
with `scripts/coral qualify`. The release compiler is Blood 0.0.25 with
Clang 19.1.7. Source execution remains limited to M0.

## What the parser knows

The pinned [grammar](https://github.com/python/cpython/blob/v3.12.16/Grammar/python.gram)
uses `invalid_kvpair` to test an expression followed by a negative
lookahead for a colon. In `{a:1,x+,}`, a trailing binary operator
cannot consume a right operand. The shorter expression is x. Point at
column 6 and leave the end offset zero. Keep the original source line
unless reading the failed operand has crossed a physical newline.
Retry a complete key prefix only after the display has committed to
a dictionary. A nested call such as `{a:1, f(x+,)}` still disagrees.
The incomplete call prevents a complete key before the operator.

At statement level `invalid_expression` can enter a second expression
after a simple reference. In `obj {a:1, x,}` that expression can fail
inside the dictionary before the level-zero comma check. Restrict this
additional read to a brace following a standalone reference in exec or
single mode. It is diagnostic-only.

For `invalid_try_stmt`, the lookahead immediately after the suite must
exclude both except and finally. When an unclosed delimiter truncates
an inline handler, retain that one token decision across the last
logical newline. A synthetic end marker cannot then establish a missing
handler. Earlier failures, real layout tokens, decoder windows and
replacement-field retries retain their existing priority. This does
not recover arbitrary failures inside a partial handler.

## Evidence

The [new gate](../../tests/frontend/qualification/recovery.py)
covers 103 mode/input pairs with 32 whole trees and public token streams,
including dictionary unpacking, comprehensions, sets, try, except,
except*, raise and finally. The two masks give 188 requests because
func_type takes the AST mask only. VM compares all 188 decisions and
diagnostic wires against native. Seven records for the nested malformed
call above still have the wrong message and remain in the fingerprint.

| Observation | Base | Candidate |
| --- | ---: | ---: |
| New AST-mask exceptions or absence | 54/103 | 99/103 |
| New compile exceptions or absence | 45/85 | 82/85 |
| File and command, each complete negative stream | 10/26 | 25/26 |
| Distinct reduced compile exceptions | 80/96 | 82/96 |
| Additional grammar requests per engine | 1010/1014 | 1014/1014 |
| Additional grammar CLI negatives per lane | 167/169 | 169/169 |

Only the reductions from encodings/aliases.py and html/entities.py
change. Both are adjacent dictionaries. The remaining 14 include 11
message mismatches, one absent diagnostic, one category and one source
line mismatch. The incomplete later display in the cp863 reduction
still competes with an earlier missing colon. Preserve every history
and source digest.

The [existing witnesses](../../tests/frontend/qualification/more_cases.py)
use the absent exception on a bare raise versus a call, and the tuple
type in a typed handler versus a bare handler. Their distinct negatives
are `except: raise Failure(` and `except (A,B` following inline try
suites. The scanner, both masks, CLI streams, whole positive and
counterexample trees, spans and public tokens now agree. Credit
raise_stmt/2 (line 179) and except_block/2 (line 426) once each.
The cumulative count is 284/587. Of the 303 untraced alternatives,
125 are ordinary, 126 diagnostic, 49 retry references and three inline
errors. Source schema stays 655/807 with 152 separate exclusions.

## Additional authored probes

Freeze the primary grid before editing. Generate 2,560 sources from
dictionary suffixes and try continuations, run exec, eval, single and
function-type roots, and compare complete exception objects. The 417
successful requests check unchanged diagnostic absence only. Of 17,503
invalid requests, exact matches rose from 13,599 to 15,233. No exact
losses or changed nonmatches. File observations rose from 1,718 to
2,058 of 2,462. Command results rose from 1,667 to 2,012 of 2,413
with 49 unavailable commands. Both lanes had zero losses and zero
changed nonmatches. Exclude 98 valid exec programs from execution.

A second stress grid of 2,980 sources includes malformed nested
expressions, prefixes, clause bodies and partial bytes. Exact records
rose from 11,386 to 14,330 of 20,482 invalid requests. Another 378
successful diagnostic controls stayed unchanged. Zero exact losses and
zero previously correct messages lost. There were 88 changed nonmatches.
For example, after `try: pass`, the line `finally: 1 2;g(` should
report invalid syntax. The opening parenthesis now wins over the
spurious missing-handler error. These overlapping grids must not be
added or used as a proxy for independent review.

The [prior continuation](m1-12-recalled.md) probes retain 234 encoding
and 59 competing-error misses per mode and mask. Keep the missing-else
and deletion precedence, 160 changed incorrect supplementary records,
scanner conflicts and other independent inventories open. M1-12 is
active. Next reconcile remaining ordinary alternatives with disjoint
valid-input witnesses and qualify codecs, large numbers, nesting,
operator chains and complex formatted strings under the
[M1 exit criteria](../plans/m1.md). Maintain the dedicated p95 and
memory follow-up.

## Matched-output smoke

On shared Linux, alternate the two release binaries with command startup
and capture status and both streams. Discard 20 pairs then keep 240
per input. All 11 matched-output groups had median ratios in 0.9928
to 1.0175. Every paired 95% interval from 1,000 bootstrap resamples
included one. Exclude the two repaired cases with changed stderr from
this comparison. Times below are microseconds. Binary size grew from
2,031,984 to 2,035,056 bytes.

| Input | Median base / candidate | p95 base / candidate |
| --- | ---: | ---: |
| M0 print | 742 / 755 | 1401 / 1564 |
| Missing colon, complete key | 634 / 640 | 745 / 779 |
| Valid handler, unsupported execution | 641 / 649 | 773 / 795 |
| Set comprehension, unsupported execution | 673 / 672 | 848 / 941 |

Several tails rose over 5%. These shared-host results warrant a
dedicated rerun and provide no tail qualification.

## Independent review of 9bbda79

The reviewer recovered all 28 dictionary records. Across 52,640 frozen
API observations, 38,230 retained exact results, 416 improved and
13,994 remained incorrect. All 2,964 accepted tree observations matched.
The reviewer found no loss of a previously exact result. The separate
historical replay retained 9,615 API and 435 file matches and all
3,564 grouped cases in each CLI mode.

The worker found 88 changed but still incorrect records on 26 sources.
The reviewer found 684 on 227 sources without losing a previously
correct message. These studies overlap. Keep nested malformed keys,
the 160 earlier supplemental misses, scanner order, 234 encoding and
59 competing-error differences open. None receives compatibility credit.

The two recovered try controls bring witnessed alternatives to 284/587.
Of the 303 uncredited alternatives, 125 are ordinary alternatives.
The 82/96 reduced matches leave 14 differences. Schema observations
remain 655/807. Retain valid-input, numeric, depth, long-expression,
formatted-string, codec and runtime limits. The binary grew 3,072 bytes.
Worker p95 ratios above 1.05 still require dedicated-host investigation.
No memory, timing or milestone signoff.
