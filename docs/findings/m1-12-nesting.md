# M1-12 bounded expression nesting

Base 7597857335bcd2ffda3ab0fe1f52443256a0b100. Blood 0.0.25, Clang
19.1.7, Linux x86-64 and offline CPython 3.12.16. Use
`scripts/coral verify` for the [tree and mode checks](../../tests/frontend/qualification/nesting.py)
and `scripts/coral qualify` for the original isolated limits inventory.
M1-12 remains active under the [M1 exit criteria](../plans/m1.md).

## Failure mechanism and bounds

The same refusal began at 129 with either a 4 or 8 MiB process stack.
The expression, inversion and binary productions explicitly fail with
Limit after depth 128. Nesting a single list element formerly kept
those productions and the primary, sequence and named-expression
callers live for every bracket. A prefix retained a binary or inversion
frame per operator. The scanner separately refuses a 201st delimiter.

[Pending constructors](../../src/nesting.blood) use the midpoint of
the existing recursion budget. At depth 64 a prefix run replaces one
recursive step with a vector of at most 129 pending operations. Its
operand still descends at 65. This permits up to 256 consecutive signs
or inversions. The operand grammar distinguishes power from comparison.
A run of more than 64 consecutive enclosures at that same point can
also use a vector. A cursor checks the nested boundaries including
interior trailers and commas. The innermost expression remains in the
usual grammar. The outer frames retain their original marks, call or
index receivers and dictionary keys. Rebuilding inside out preserves
grouping vs tuple construction and UTF-8 endpoints.

Lookahead considers 1,024 token slots including trivia. The scanner
can finish one layout or formatted string unit at the window boundary.
The preview uses a scanner copy and drops its extra tokens, so later
siblings cannot accumulate them. A failed preview falls back. The
recursive checks at 128, scanner limit, suite guards, timeouts, address
limit and restricted print evaluator stay in place. These steps cover
certain shapes. A large interior, complex receivers, a run beginning at
another depth or a different operator mix can still hit Limit.

## Measured observations

The original 84 acceptance rows retain both stack budgets, both flags,
512 MiB address space, and all counts. All 40 former valid refusals now
match. This moves 40/84 to 80/84 including 16 paired rejections judged
only for acceptance. Four flat 10,000-addition comparisons still accept
when the oracle raises RecursionError. The eight output probes stay
separate. Full frontend trees do not expand M0 execution.

The new gate checks 33 inputs twice natively. VM checks classification
and diagnostic wires for 65 requests against native and replays all
27 accepted AST wires, whose fields and locations matched CPython.
The range mutation changes a fresh projection after comparison. Five
malformed controls check rejection. The remaining valid expression
uses 255 signs plus exponentiation and another sign, consuming 257
steps. Its refusal earns no credit. Diagnostic wires include known
differences and do not count as exact errors merely by agreeing across
engines. The existing eval and diagnostic gates now require the
129-minus input to match, including its full native tree. The 53 valid
probes from [the previous study](m1-12-ordinary.md) move from 35 to
44 exact. Four codecs and five formatted-name combinations still refuse.

The private reproducible grid contains 299 rows, 297 distinct
mode/source pairs and 277 distinct byte strings per budget. Two mixed
depth labels repeat a pair because the shape repeats in threes. Results
agreed across budgets. Counts below use distinct mode/source pairs per
budget, with function types excluded from ordinary compilation.

| Observation | Parent | Candidate |
| --- | ---: | ---: |
| Whole AST on parseable inputs | 70/217 | 193/217 |
| Whole tree and ordinary context/flags | 65/201 | 177/201 |
| Syntax record including null | 217/297 | 245/297 |
| Compile record including null | 199/277 | 229/277 |
| Tokens where requested | 215/215 | 215/215 |

All 80 parse rejections and 76 applicable compile-lane parse rejections
remained rejections. The remaining 24 valid tree refusals cover signs
or inversions at 257 and recursive power or conditional tails. One
malformed nested call containing yield changed from a missing diagnostic
to a wrong message in each mask. No previously exact record was lost.

A separate 296-source mixture retained two malformed list sources per
budget where CPython itself raised MemoryError in both masks. Coral
refused without that structured error. Across the remaining 588 stack
rows, 346 whole-tree comparisons improved per mask with zero previously
exact losses. Four missing diagnostics per mask became wrong messages.
Repeated 10,000-sign, group and list probes and a 5,000-conditional
probe refused deterministically. A list 64 levels deep containing
10,000 siblings serialized twice identically per mask and budget.
These last five stress shapes measure resources only.

## Performance and outstanding work

Ten warm-cache CLI workloads compared identical exit status and streams,
20 discarded then 240 alternating pairs each. Median ratios ranged
from 0.9844 to 1.0286. Dictionary diagnostic p95 rose from 1,314 to
1,385 microseconds. In 120 retained adapter pairs per workload, 128
nested calls took 1,127 vs 1,135 microseconds median wall and 853 vs
859 microseconds median child CPU. Median sampled VmHWM was 1,988 vs
1,944 KiB with the child blocked on output. Call p95 increased from
1,704 to 2,318 microseconds. Binary size rose from 2,037,488 to
2,056,432 bytes. Shared-host tail signals exceed 5%. Keep dedicated
tail, CPU and memory qualification open.

No new grammar or schema credit. Retain 401/587 structural witnesses
and 655/807 observed schema states. The 186 uncredited alternatives
comprise eight ordinary, 126 diagnostic, 49 retry references and three
inline errors. Keep 152 source-parser exclusions separate. Open issues
include 14 reductions, 88 stress and 684 independent changed misses,
160 supplemental changes, 234 encoding and 59 competing errors, eight
changed long-input errors, scanner conflicts, nested keys, deletion
ordering, dotted Windows aliases, CR-only, NUL and complex format and
runtime gaps. The corpora overlap. Next measure flat-chain construction,
compilation recursion and execution refusal separately. Do not use the
nesting gains as evidence for that independent work.

## Dictionary-key correction after independent review

Review of d8f9e64 found 56 distinct invalid inputs where compressing
a NAME followed by a colon selected an identifier error too early.
For example, put `{not:` before 63 parenthesized levels around x,
close the dictionary and enclose it in 65 more groups. The correct
highlight is the colon at columns 70–71. The former fast path instead
selected columns 67–70. A reserved await at that position has the
same issue. The constructor now leaves both expression prefixes to
the ordinary grammar, alongside lambda. Raw keyword spelling and
the parser's version and async context determine eligibility. A
fullwidth spelling can still produce an identifier. No scanner,
recursion, evaluator, time or memory limit changed.

Both disclosed files contained the same 56 byte strings. At each
stack budget the candidate restores 112 exact native records, 112 VM
comparisons against native and 56 full outcomes in each CLI lane.
The new permanent gate covers 30 exact valid trees per engine and ten
invalid keys. Eight invalids match both masks and CLI lanes. With 127
outer groups, not reaches the existing depth guard before the colon
for two shapes. Those two retain the parent's missing record and wrong
stderr. They earn no credit. Keep the original 33-case fingerprint
and all previous controls separate.

A supplemental 535 mode/source grid per budget retains every exact
parent comparison. Whole ASTs improve from 18 to 185 of 257 parseable
inputs. Ordinary comparisons improve from 18 to 165 of 222 applicable
parsed inputs. Of 248 invalid exec files and commands, 247 match per
lane. The remaining 72 valid AST refusals, 57 ordinary refusals,
one missing syntax and 21 missing ordinary diagnostics stay open.
Twenty more version checks per budget match for versions 5, 6, 7
and 12. The previous 299-row and 296-source studies reproduced.
The separate private 23,974-request grid per stack awaits reviewer
replay on the correction. Retain the previous 921 changed misses
including 867 resource outcomes, supplemental star and resource
differences, and all earlier debt. No further coverage credit.

The revised binary is 2,056,496 bytes. Matched CLI median ratios
range from 0.9692 to 1.0140. For 128 calls, parent vs revised median
wall was 1,010 vs 987 microseconds, median child CPU 788 vs 766
microseconds, median sampled VmHWM 1,932 vs 1,946 KiB and p95 wall
1,240 vs 1,243 microseconds. The earlier 1,704 to 2,318 microsecond
call p95 increase did not reproduce. Other tails still exceed 5%,
including plain file, Windows-1252 4 KiB and wide-list workloads.
Dedicated-host tail and RSS work remains open.

## Independent review of 81911bf

Both 4 MiB and 8 MiB runs recovered all 56 disclosed inputs, including
112 API observations per engine and 56 per CLI mode. The 23,974 previous
requests per budget held steady. All 100 lost ranges in the separate
8,500-request study recovered. The 3,204 fresh pairs gained 699 exact
trees and 663 ordinary results. A separate 660 version probes gained
194 trees. No previously exact result or correct message was lost.

Keep the denominators separate. The depth inventory matches 80/84,
including 16 classified refusals. The valid grid matches 44/53.
Of 217 parseable cases, 193 trees match. Ordinary compilation matches
177/201. Keep the 24 valid refusals, four malformed starred dictionary
inputs with generic errors, two missing diagnostics involving `not`,
malformed list resource outcomes and four 10,000-addition differences
open. The flat-chain follow-up must distinguish construction, compilation
and execution. No change to structural coverage or prior diagnostic debt.

The worker retained an interrupted VM attempt (signal 9) and repeated
the checks unchanged. The reviewer rebuilt a missing lab release and
restored the historical directory links before repeating the affected
comparisons unchanged. The corrected binary is 2,056,496 bytes.
Nested-call p95 measured 1.240 and 1.243 ms in the repeat. Plain file,
4 KiB Windows and wide-list tail signals still need investigation.
Dedicated-host p95 and memory qualification remain open.
