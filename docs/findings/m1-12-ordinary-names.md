# M1-12 — ordinary named Unicode escapes

The parent f29eaef refused the valid literal `'\N{SNOWMAN}'`.
Ordinary string tokens now resolve complete scalar names. Formatted
literal regions retain the parent's refusal. The scanner, field
grammar and diagnostic selection order are unchanged.

A partial decoder window must stop at the original deferred literal
boundary. For example, in a file with a utf8 cookie and an incomplete
final byte, looking past the literal in `('\N{LF}' 0` could trigger
a grammar retry before final decoding. The file would then display
a decoder traceback in place of a source-located syntax error.
The diagnostic parser enables lookup only for complete windows.
The regular parser retains it for all ordinary string tokens.

## Data and lookup

[The generator](../../scripts/unicode_names.py) checks the SHA-256 of
[UCD 15.0.0](https://www.unicode.org/Public/zipped/15.0.0/UCD.zip)
before reading UnicodeData.txt, NameAliases.txt and Jamo.txt. The
[Unicode license](../../UNICODE-LICENSE.txt) applies to the derived
table. To reproduce it with the downloaded archive, run

    python3 -ISB scripts/unicode_names.py build/UCD.zip | cmp - src/name_data.blood

At 9b30290, before the [prefix directory](m1-12-name-locality.md), the generated SHA-256 was
`bdd7225f62adf3f13984b489d59bab48f4bf8eb882f53ea9a3eb6db739924f8e`.
The 1,328,575-byte source embeds sorted labels and a packed offset
and scalar index. Blood compares ASCII labels in place, using the
same case folding for 34,823 explicit names and 473 aliases. Hangul
uses the longest Jamo short names and CJK uses certified ranges and
four or five uppercase hex digits. These algorithmic spellings are
case sensitive. No host lookup, Python runtime or external database
is needed by Coral.

The offline audit compared all 143,041 Unicode 15 scalar names and
473 aliases in ordinary eval strings against CPython 3.12.16. Every
AST matched including spans, in batches of up to 256 names. All 461
named sequences were individually refused. Their structured exceptions
are missing. Unknown names and previously malformed escapes keep the
original refusal or diagnostic path.

## Validation

The [ordinary string probes](../../tests/frontend/qualification/recovery.py)
make 84 requests over 42 byte strings across the four roots. Native
matches 72 valid trees and token streams, 12 AST-only and nine ordinary
exceptions, and three invalid files and commands. VM compares 147
records. All 18 valid exec inputs are still refused atomically in both
CLI lanes. The literal and eval inventories each convert one gap to
a required positive. Two former deferred sources now require all six
trees. The formatted text and depth controls retain their six refusals,
and all eight execution refusals remain mandatory.

The file suite adds nine partial decoder checks. The separate disclosed
435-file inventory recovered all 435 parent matches. A fresh matrix
of cookies, named and raw literals, adjacency, prefixes and incomplete
UTF-8 suffixes kept 555/672 exact file results, with 117 open differences.
Among 648 mixed ordinary and formatted sources the accepted AST count
across modes rises from 305 to 448 of 888. All 440 remaining gaps
are deferred. The two prior field products keep the parent's 69/161
and 0/168 exact trees and 18,443/45,059 and 7,529/27,471 exact error
records. The two disclosed API correction sets keep 3,903/3,903 and
5,712/5,712 matches. These inventories overlap.

## Qualification and cost

The [grammar index](../../tests/frontend/qualification/grammar.tsv)
adds four inspected alternatives. In the focused exec rows, name-0
covers a string atom and string, name-1 the print name atom and name-2
a concatenation. Each requires a complete tree comparison. These are
inspected witnesses without PEG instrumentation. Count 30/587,
leaving 557 unmapped including 379 ordinary alternatives. The frozen
371 authored requests and schema states remain unchanged at 655/807
observed. Retain all 152 unobserved states.

Release size grew from 805,744 to 2,141,936 bytes. Across 11 Linux
file launches per program median child peak RSS in KiB went from
1,404 to 1,412 for arithmetic, 1,400 to 1,992 for a named string,
1,404 to 1,612 for an invalid prefix and 8,328 to 8,440 with 8,192
preceding assignments. These local measurements do not establish
sustained p95. Keep the dedicated-host follow-up and the 5% trigger.

M1-12 remains active. Retain the 15 installed discrepancies, 3,564
grouped-target cases, 1,580 degraded messages, broader recovery,
f-string names, warning, wrapper, scope, numeric, codec, depth and
10,000-addition gaps. Runtime support is unchanged.

## Integration decision and open lookup optimization

Independent review accepted ordinary tokens only. Of 559 valid trees in
the blind study, 239 stayed exact, 240 improved and 80 remain refused.
All 435 previously regressed file outcomes recovered. The reviewer
preserved a failed verify attempt after Blood rejected a cache symlink.
The complete rerun with a physical cache passed unchanged.

The [performance plan](../plans/performance.md) calls for retaining an
independently reviewed correctness repair and investigating its costs.
Resolving names requires data absent in the parent. The size and layout
of this first table remain open to optimization. The 5% trigger fired.
This accepts bounded correctness only. No performance target is closed.

Independent startup repeats on the refused SNOWMAN literal gave
candidate/base median paired ratios 1.055 and 1.063. Coordinator replay
on Linux x86-64 with Blood 0.0.25 and Clang 19.1.7 used release builds
f29eaef and 3ba6112 pinned to CPU 7. Each of three randomized runs
used 11 warmups and 200 fresh process pairs per input on warm caches.
The seeds were 73291, 92143 and 34981. Status, stdout and stderr
matched between builds. Timing redirected output to the null device.
The table reports paired wall ratios with 95% intervals from 2,000
bootstrap resamples stratified by run.

| Command input | Median | Interval |
| --- | ---: | ---: |
| print(7) | 1.026 | 1.013–1.038 |
| Plain string | 1.040 | 1.025–1.051 |
| Algorithmic CJK name | 1.018 | 1.006–1.028 |
| SNOWMAN | 1.057 | 1.045–1.074 |
| LF alias | 1.061 | 1.046–1.076 |
| Unknown name | 1.056 | 1.045–1.070 |

The string cases measure CLI refusal. They cannot establish successful
execution speed. The table lookup intervals cross 1.05. The memory cost
reproduced. Across 40 separate samples per build at blocked output,
median SNOWMAN RSS grew from 1,460 to 2,008 KiB while anonymous memory
went from 136 to 132 KiB. Median minor faults rose from 218 to 228
versus 217 to 221 for algorithmic CJK. Read-only data grew by 1,328,196
bytes of the 1,336,192-byte binary increase. This points to mapped
table pages as a cost worth isolating.

Keep a dedicated-host startup, peak RSS and p95 repeat open. Compare
a small prefix directory with contiguous blocks of labels and offsets
against this binary to reduce scattered reads. Check every scalar and
alias, rejection boundaries and actual parser output before crediting
any gain. Measure repeated successful decoding separately.
