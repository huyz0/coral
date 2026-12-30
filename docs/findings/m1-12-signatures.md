# M1-12 function signature diagnostics

On 2fb661e the pinned installed edits reproduce 460 exact exceptions
among 475 distinct invalid inputs. Ten lack structured diagnostics,
two first differ in message, two in source text and one in category.
All 15 were replayed under both AST and code masks on native and VM.
A combined VM test exceeded the 30-second case budget. Separating
requests gave 30/30 native and VM agreements at the original limit.
Agreement includes the residual failures below.

## Three related repairs

* In asyncio/transports.py a complete positional parameter follows a
  default. Retain the parameter span including its annotation, excluding
  the following comma. Require a delimiter, and leave a competing
  repeated slash alone.
* In unittest/async_case.py a second star starts another parameter.
  On a complete stream require the following comma or parameter without
  a default, as in invalid_star_etc. Keep the original syntax error for
  incomplete second arguments. Also exclude the first variadic parameter
  if its annotation is itself Starred. That form uses
  param_no_default_star_annotation at line 313 of the pinned grammar,
  excluded by invalid_star_etc at line 1244. A star nested inside a
  subscription remains part of an ordinary annotation.
* In ssl.py the default is missing the right operand of multiplication.
  Point at the following separator. Exclude nested displays whose comma
  belongs to a different production.

These apply to def and async def. Lambda, incomplete scanner windows
and the first-error dispatcher retain their previous decisions.
The new [controls](../../tests/frontend/qualification/recovery.py)
run in `scripts/coral verify`. Run `scripts/coral qualify` to replay the
installed observations and 102 reduction histories. No installed source
is executed.

Both masks now match **463/475** distinct invalid inputs (466/478 paths).
Exactly those three rows changed among 1,372 observations. The 686
original paths (682 distinct), 208 valid edits and all previous exact
results are unchanged. Only these three histories changed verdicts.
Original matches rise from 87 to 90 of 102 and distinct reduced matches
from 70 to 72 of 96. Digests and deletion steps of the source reductions
are unchanged.

The focused suite has 272 requests on 142 strings, 68 complete valid trees
and token streams, 204 exact errors per mask and 108 exact refusals per
CLI lane with empty stdout. VM checks 544 classifications and diagnostic
records against native. No unsupported or skipped cases in this suite.
A broader 1,068-string study including malformed headers and competing
scanner failures gained 477 exec matches per mask (352 to 829) and 465
single matches (352 to 817). Eval remained at 927. No loss or changed
but still incorrect record in that study. Counts overlap.

## Annotation regression check

Independent review of f0f5088 found 154 previously exact sources that
lost the ordinary syntax error after a starred annotation. The corrected
candidate restores all 616 API records per engine across exec and single
and both masks, plus 154 file and 154 command results. An additional
3,006-source study covered annotation shape, intervening keyword-only
parameters, lambdas, generics and invalid suffixes. Per mask, exec and
single each improved from 2,502 to 3,002 exact diagnostic outcomes and
eval stayed at 3,002. Four pre-existing discrepancies remain per lane.
No exact result regressed in that study. The original independent sample
also reported 60 changed but still wrong cases, including six degraded
messages under both masks. Keep these open pending independent replay.
Counts are separate from the installed mutation inventory.

## Remaining installed differences

| Family | Paths | First divergence |
| --- | --- | --- |
| Bare exclamation after an expression | ntpath, sre_constants | 2 missing |
| Adjacent primary and multi-line call | _osx_support, sqlite3/__main__ | 2 source texts |
| Adjacent formatted string or empty subscription | idlelib/stackviewer, lib2to3/pgen2/grammar | 2 missing |
| Positional after keyword with adjacent string | lib2to3/fixes/fix_asserts, turtledemo/two_canvases | 1 message, 1 missing |
| Starred group | ast | 1 missing |
| Conditional expression missing else | lib2to3/fixes/fix_itertools_imports | 1 missing |
| Delimiter in replacement field | asyncio/base_tasks | 1 missing |
| Unmatched close versus indentation | logging/handlers | 1 category |

Prioritize the adjacent primary and call failures separately. Grouped
condition targets and deletion use different productions. The earlier
3,564 grouped-target failures, 50 additional discrepancies and 1,580
degraded messages remain open. Their private lists were unavailable for
exact replay. Fresh controls on 3,600 grouped expressions and 60 other
invalid targets match 1,800 and seven respectively per CLI lane, with
byte-identical base and candidate results. The existing 18 authored
deletion neighbors still differ in 36 API records and 18 per CLI lane.
Do not combine inventories or count refusal alone as parity.

## Shared-host performance and scope

240 interleaved process pairs per workload after 20 warmups, wall times
in microseconds. Intervals are paired bootstrap 95% intervals for the
median ratio. The final row compares a changed diagnostic.

| CLI input | Median base / new | Ratio and interval | p95 base / new |
| --- | --- | --- | --- |
| M0 print | 705 / 692 | 0.981 [0.952, 1.021] | 1090 / 978 |
| Valid definition refusal | 717 / 708 | 0.986 [0.960, 1.010] | 1183 / 1420 |
| Bare star control | 691 / 707 | 1.024 [0.989, 1.061] | 1373 / 1412 |
| Required parameter | 685 / 705 | 1.029 [1.002, 1.048] | 1110 / 1030 |

Release size grew from 2,011,632 to 2,014,384 bytes. One interval crosses
1.05 and tails increased on two workloads. Retain the 5% trigger,
lookup memory investigation and dedicated quiet-host follow-up.
No performance parity claim. No runtime expansion or new grammar credit.
Keep 115/587 witnessed alternatives, 655/807 observed schema states,
codec, numeric, scope, depth and 10,000-addition gaps. M1-12 stays active.

## Independent re-review and integration

Independent review accepted c4e65d6 for the bounded signature repair.
All 154 earlier failures were restored, covering 616 API records per
engine and 154 launches in each CLI mode. The review found no losses
of complete, previously exact results in the samples. It matched
3,515 trees across the original and supplemental checks.

The [ledger](../parity.md) scores a diagnostic only when all promised
observations agree. As in the [comma review](m1-12-commas.md), retain
component regressions separately. These overlapping studies must not
be summed. None of the following changed but incorrect results earns
credit.

- Replay confirmed 60 changed errors, including 12 worse messages on
  six sources across the two masks.
- On 6,258 fresh source and mode pairs, 726 of 12,516 records changed
  but stayed wrong. Of these, 580 previously lacked a diagnostic, 118
  lost a correct message on 59 sources and 28 had other mismatches.
- The 23,652-source replay retained 955 changed errors per lane,
  including 140 degraded messages. The 42,417 compound and competing
  errors yielded 404 changed errors, including 68 degraded messages.
  Revisit slash placement and invalid defaults competing for priority.

The reviewer replayed the private controls unavailable to the worker.
The 3,564 grouped targets and 1,580 prior message regressions were
unchanged per CLI lane. Keep the 50 additional discrepancies, 36
deletion records, four annotation differences per lane and 12 installed
failures open. The combined installed VM run timed out without a raw
trace. All 30 individual checks completed at unchanged limits, including
agreement on discrepancies. Initial supplemental review runs failed
because output directories were missing and a build directory already
existed. The reviewer corrected the directories and completed the
comparison with matching binaries. Only completed runs count.
The six clean review gates passed. Memory and quiet-host p95 remain
open. This is a partial diagnostic repair within active M1-12.
