# M1-12 frozen diagnostic replay

Base `1fdbdce37e105fd10ab2cc84ee41e777d37b7ad3`. The scope is the
existing frontend qualification inventories. CPython 3.12.16 supplies
reference observations. Coral uses Blood 0.0.25 and Clang 19.1.7.
No installed source, mutation or reduction is executed as a program.

## Accounting

For each changed inventory compare the ordered rows against the base.
Keep mode, source hash, label, warnings, AST, flags and public token
results fixed. Only differing or missing diagnostics and different CLI
outcomes may become matches, with their corresponding stage and delta
metadata. Keep the input generators and the historical deletion file
fixed. Require successful inputs to have no diagnostic. Check eligible
failing launches for exit status, stdout and stderr. The VM replays
native classifications and diagnostic bytes after native oracle checks.

| Native comparison | Base | Replay |
| --- | ---: | ---: |
| Distinct authored syntax exceptions | 228/283 | 283/283 |
| Distinct authored compile exceptions | 240/295 | 295/295 |
| Authored files, including eight successful runtime gaps | 205/259 | 251/259 |
| Authored commands | 83/120 | 120/120 |
| Invalid installed edits per mask | 475/475 | 475/475 |
| Distinct reduced compile errors | 82/96 | 96/96 |
| Adjacent expressions per mask | 137/143 | 143/143 |
| Adjacent file and command per lane | 59/61 | 61/61 |
| Grouped deletion per mask | 107/108 | 108/108 |
| Grouped deletion file and command per lane | 58/59 | 59/59 |
| Dictionary and handler requests | 181/188 | 188/188 |
| Dictionary and handler file and command per lane | 25/26 | 26/26 |
| Windows-1252 requests | 321/331 | 331/331 |
| Windows-1252 negative files | 18/23 | 23/23 |
| Multibyte files, including twelve runtime gaps | 120/144 | 132/144 |
| Five malformed deep inputs per stack, both masks | 6/10 | 10/10 |
| Deep keyword errors per stack, both masks | 16/20 | 20/20 |
| Deep keyword file and command per lane and stack | 8/10 | 10/10 |

The 371 authored executions include a repeated input. The 56 gains per
mask represent 55 distinct errors. The 47 file and 38 command gains
represent 46 and 37 distinct outcomes respectively. All 87 authored
trees and the 41 matches, nine refusals and one oracle skip across 51
public streams retain their classifications. The 802 VM requests
include repeated state checks. The installed inventory still covers
686 paths and 686 mutations with 96 VM requests. All 102 original
history entries stay exact. Twenty corrected deletion results account
for 14 distinct gains. The supplemental reduction replay checks both
masks across the 96 distinct results on both engines.

## Boundaries

Keep M1-12 active. Public token gaps, the 257-step refusal, runtime
limitations, isolated grammar actions and constructed AST states retain
their previous status. The separate two-spec debug ValueError controls
in test_diagnostics.py still lack structured errors. A private review
of 345 additional malformed files found no partial output or abnormal
exit but 50 differences in tail handling (10), earlier codec failures
(36) and formatted strings (4). Whole-line buffering remains a resource
risk. These exploratory inputs are outside the frozen totals.

## Reproduction

Use the [pinned installation](m1-12-expression-retries.md) for the
installed inventory. Run `scripts/setup-blood.sh`, `scripts/coral doctor`,
`scripts/coral verify`, `scripts/coral bench` and `scripts/coral qualify`.
Keep the existing supplements and run these additional scripts under
tests/frontend/qualification with `python3 -ISB -X utf8`.

| Script | Coverage |
| --- | --- |
| retry_precedence.py | 99 inputs, 198 requests, 71 files and 51 commands |
| nul.py | 103 requests, 48 files and seven decoder boundaries |
| nesting_errors.py | 58 requests and 29 file and command pairs, 4 and 8 MiB stacks |
| reduced_retries.py | 192 reduced requests plus 121 neighboring requests |

All supplements overlap other inventories. Preserve both masks together
when batching large reductions. The original single VM invocation hit
the shared 240-second limit. Batches target 48 KiB of input and retain
all requests in order under the same per-invocation limit.

## Independent review and integration

* `b275798` preserves real handler lookahead and earlier expression
  failures across scanner errors. In a separate 746-input syntax study
  exact results rose from 196 to 559, leaving 80 missing and 107 different.
* `4d03f4a` separates unlocated NUL errors from streaming file reports.
  The additional 345-file study above remains separate from the frozen
  controls.
* `e66c6d6` preserves the failing colon and missing dictionary operand
  at depth and locates the opener exceeding the delimiter limit. In 414
  extra syntax probes, 174 exact became 359 with 50 missing and five
  different. Both stack budgets retain 27/33 and 30/40 whole trees in
  their respective inventories.
* `5729bff` retries incomplete prefixes with real tokens before the
  scanner cutoff. Independent review caught all 14 predecessor defects.
  In 672 additional syntax probes, 365 exact became 459 with no exact
  losses. Twelve missing diagnostics became incorrect messages when
  adjacent formatted strings competed with an unterminated triple
  quote or a mismatched closer. Keep these open. Review also checked
  the five batches in `a726e15` for preservation of both masks and order.

All 32 steps of `scripts/coral verify` passed on `e3d066b`. Review found
a stale three-field unpack in the separate nesting supplement. The
one-line correction in `fecd6c2` retained all 29 controls and the 40
original key cases in order. The production sources, verification
runner and all inputs used by verify and bench were unchanged.

## Startup measurements

The verification and benchmark release SHA-256 was
`eb33745d017e57bece89d56cee9509eb64588ac620e966f784d9d889a19bedb5`.
Ten startup-inclusive launches per engine and workload on shared
Linux x86-64 yielded the following medians and ranges in milliseconds.

| Workload | Coral | CPython | CPython median / Coral median |
| --- | ---: | ---: | ---: |
| startup_print | 1.351 (1.066–1.705) | 11.205 (10.599–14.036) | 8.29 |
| arithmetic_100 | 1.717 (1.448–2.356) | 12.756 (12.379–14.202) | 7.43 |

The benchmark report retains the raw samples and workload hashes.
These small CLI workloads do not measure diagnostic throughput.
Dedicated-host p95 and RSS qualification remains open, along with
[previous diagnostic and resource debt](m1-12-retry-arms.md).

## Final replay

`scripts/coral qualify` and all 18 supplemental scripts passed on
`fecd6c2` with the same release hash. The corrected nesting replay
confirmed 20 parse and nine scan failures. The reduction supplement
replayed 313 VM requests. The coverage summary retains 585/587 source
grammar witnesses (583 indexed plus two prompt cases). The isolated
`invalid_arguments/3` and `invalid_replacement_field/11` actions earn no
source credit. The schema retains 655/807
source AST states with 152 separate constructed states.
