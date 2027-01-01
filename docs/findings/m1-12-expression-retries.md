# M1-12 · Competing expression retries

The candidate at `7d508d7` adds four structural witnesses to the
[407 earlier alternatives](m1-12-retry-arms.md). This gives 411/587
by inspection of the pinned [index](../../tests/frontend/qualification/grammar.tsv).
These are structural witnesses without dynamic PEG counters. Schema
coverage remains 655/807. M1-12 stays open.

## Dispatch and controls

On `cd4a548`, `[print ξ]` gave a missing-comma suggestion in all four
modes. CPython 3.12.16 suppresses the suggestion for a legacy statement
name. The [diagnostic retry](../../src/parse_diagnostics.blood) now
tries the existing legacy check for an adjacent NAME as well as STRING
in the complete input path. The check uses the normalized name, parses
star expressions, and reports the range of the original operands.
This change concerns diagnostics only.

| Alternative | Grammar line | Source | Distinguishing observation |
| --- | --- | --- | --- |
| invalid_expression/1 | 1168 | `[π ξ]` | Missing comma over both names inside the brackets |
| invalid_legacy_expression/1 | 1161 | `[print ξ]` | Missing parentheses over the same operand shape |
| expression/1 | 672 | `[print('ξ') ζ]` | A call can be the left operand of the comma suggestion |
| expression/2 | 673 | `[exec 'ξ', γ]` | NAME STRING excludes the comma rule and the legacy range extends through γ |

Lines 672 and 673 are the sole references to the two diagnostic rules.
The [supplement](../../tests/frontend/qualification/expression_retries.py)
also checks level-zero adjacency, a nonlegacy NAME STRING pair, a legacy
string, all four soft keywords and four repairs including real calls.
The func_type inputs add a return-type prefix. Wrong message and end
offset mutations must fail comparison.

After `scripts/coral verify`, run `python3 -ISB -X utf8` on
[retry_arms.py](../../tests/frontend/qualification/retry_arms.py)
and then the supplement. With Blood 0.0.25 and Debian Clang 19.1.7,
the supplement compares 60 token streams, 16 valid trees and 105
requests per engine. Native checks CPython directly and the VM checks
the native wires. Normal compilation excludes func_type. The 11 exec
negatives compare file and command exit status and both output streams.

## Independent review and limits

Review accepted `7d508d7` for this scope and verified that reverting the
behavior fails the supplement. On 1,728 frozen native inputs, syntax
records improved from 1,004 to 1,244 exact, leaving 388 message and
96 source-text differences. Normal compilation improved from 753 to
933 exact out of 1,296, leaving 291 message and 72 text differences.
No exact matches were lost. All 216 trees and their token streams
matched and 1,512 syntax rejections were expected.

Separately, the author's 312 exec inputs gained 90 exact records in
each lane and retained 97. Each lane still has 77 other differences
and 48 missing records. Do not pool the studies.

The 176 uncredited entries include 124 diagnostics, 47 retry references,
three inline errors and both interactive statement_newline alternatives
3 and 4. Keep incomplete operands, the [prior resource and diagnostic
studies](m1-12-retry-arms.md), [named-field debt](m1-12-named-fields.md),
runtime, codec, warning, Windows-1252 profiling and dedicated-host p95
and peak RSS qualification open.

## Replay blocker

The installed CPython 3.12.16 differs from the frozen 686-file manifest
in _sysconfigdata__linux_x86_64-linux-gnu.py, ssl.py and sysconfig.py.
The 20261208 standalone distribution matches 685 files but differs in
ssl.py. Run `python3 -ISB tests/frontend/qualification/corpus.py` and
compare its output byte for byte with the [manifest](../../tests/frontend/qualification/manifest.tsv).
Restore the exact installation before rerunning `scripts/coral qualify`.
The manifest and 1,372-input denominator remain unchanged.

## Coordinator replay and measurement

Both cd4a548 and 7d508d7 passed `scripts/coral verify`. On the candidate,
single_byte.py, multibyte.py, named_fields.py, retry_arms.py and
expression_retries.py passed their frozen checks. After the library
mismatch stopped qualify, limits.py separately reproduced all 84 depth
and eight output observations, preserving the existing gaps.

After verification, `scripts/coral bench` ran serially on shared Linux
x86-64 with Blood `build --release` and Clang 19.1.7. Each workload had
one warmup pair and ten alternating pairs with checked output. Times
include process startup and I/O. Entries give median milliseconds and
observed range. Ratios divide CPython's median by Coral's median.

| Revision | Workload | Coral | CPython 3.12.16 | Ratio |
| --- | --- | --- | --- | --- |
| cd4a548 | print(0) | 2.426 (1.569–4.037) | 23.899 (16.978–38.401) | 9.85 |
| cd4a548 | 100 prints | 2.428 (1.384–10.771) | 26.509 (14.978–280.722) | 10.92 |
| 7d508d7 | print(0) | 1.627 (1.280–2.058) | 14.448 (13.090–27.522) | 8.88 |
| 7d508d7 | 100 prints | 4.349 (1.415–17.509) | 22.093 (13.867–266.539) | 5.08 |

Source SHA-256 values for print(0) and 100 prints respectively are
`83886bbc5808db2ba6af44f6b236f39a741752dd47909a1b906a59a6d1adb0e0`
and `4f898bc194b6ceb9c147bfa7767a63a62fd86cdf532eb005578bfdab24f6098f`.
The 100-print median rose, with large variation on both engines.
Neither workload enters the diagnostic retry. A dedicated comparison
on equivalent errors and a repeat of both workloads are outstanding.
No speed conclusion follows from these samples.
