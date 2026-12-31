# M1-12 • Shift-JIS and Big5 byte sources

Base `4ef45e17936031615398efdc5d65b46502616e40`, Linux x86-64,
Blood 0.0.25 and Debian Clang 19.1.7. CPython 3.12.16 supplies the
test oracle. The runtime decodes directly in Blood. File decoding
and compile(bytes) are distinct from an already decoded command.
This work covers source input only. It adds no public codec registry,
encoder, runtime transcoding service or evaluator feature.

## Mapping provenance

Use the Unicode Consortium's historical version 2.0 tables under the
[Unicode license](../../UNICODE-LICENSE.txt). Download the following
files into an empty directory. The generator checks both SHA-256 digests.

* [SHIFTJIS.TXT](https://www.unicode.org/Public/MAPPINGS/OBSOLETE/EASTASIA/JIS/SHIFTJIS.TXT)
  `52d6467329db0753c4a658591a3b2b2efdf9bef39ea11d6d1c0c4187917a2368`
* [BIG5.TXT](https://www.unicode.org/Public/MAPPINGS/OBSOLETE/EASTASIA/OTHER/BIG5.TXT)
  `d1b60c58a1d327918f1616a620162c60ad2079a229ee42a73488f186e11f3aac`

    python3 -ISB scripts/multibyte_data.py "$DIR" | cmp - src/multibyte_data.blood
    scripts/coral check
    scripts/coral verify
    scripts/coral qualify
    python3 -ISB -X utf8 tests/frontend/qualification/single_byte.py
    python3 -ISB -X utf8 tests/frontend/qualification/multibyte.py

The legacy mappings are incomplete conventions. An exhaustive comparison
with the pinned decoder found three Shift-JIS differences and seven Big5
differences among listed entries. ASCII is identity, including backslash
and tilde. Shift-JIS A1–DF map consecutively from U+FF61. Pair 815F maps
to U+FF3C. Big5 A15A, A1C3, A1C5, A1FE, A240, A2CC and A2CE map to
U+2574, U+FFE3, U+02CD, U+FF0F, U+FF3C, U+5341 and U+5345 respectively
instead of the table's U+FFFD placeholders. The generator uses explicit
choices and no host codec. The tests independently derive all expected
pair scalars with strict decoding.

The single-byte path and pair rows are separate. The source index counts
original bytes by walking forward over consumed leads. This preserves
duplicate Big5 encodings and separates UTF-8 AST columns from public
token columns. Interior byte boundaries and CRLF interiors are invalid
coordinates. No Shift-JIS trail byte is reinterpreted as an ASCII escape.
CP932, CP950, Shift-JIS-2004 and Big5-HKSCS remain distinct.

## Checks and accounting

On the base, raw 82 A0 under shift_jis and A4 40 under big5 in quoted
assignments failed the frontend. The supplemental inventory freezes
inputs, tokens, full trees, flags, errors, coordinate maps and CLI
expectations before comparison. Only the random directory is removed
from the expected stderr fingerprint. Actual CLI streams compare directly.

* Each engine checks every high first byte followed by every byte in
  both tables, 65,536 pair slots including holes. There are 6,879
  Shift-JIS and 13,710 Big5 assigned pairs. The separate 512 one-byte
  source checks include the two source NUL refusals. Six maps check all
  boundaries across 64-scalar checkpoints for LF, CRLF and bare CR.
* There are 114 sources across four modes, 64 complete trees and token
  streams, 114 AST requests and 100 normal compile requests. Full
  exception or absence, acceptance and flags are compared to the
  reference in native mode. The VM checks the verified native wires
  and classifications independently. Aliases, invalid labels, BOM
  conflicts, halfwidth kana, duplicate scalars, bad trails, holes and
  incomplete sequences have separate controls.
* A final 81 hex after a comment under either codec is illegal for exec
  because the tokenizer appends a newline. Other roots can see an
  incomplete lead. File EOF flush reports a pending lead relative to
  its own decoder buffer and renders the previous complete physical
  line. An invalid pair followed by a newline instead gives an encoding
  problem. Mixed scanner failures outside these controls remain open.
* Of 144 files, 120 match status and both streams, including arithmetic
  and atomic failure. Twelve embedded-NUL cases after a print still
  lack the reference file diagnostic. Twelve assignment programs such
  as `x='あ'` under Shift-JIS remain outside M0. No partial output is
  allowed in either group. All twelve decoded command controls match.

The original `sjis` source and `codec-shift_jis` qualification inputs
were retained. Before implementation, the entire base authored result
was reproduced and the sole affected row projected from CPython.
The source map moves from an expected refusal to a full map. The token
inventory gains eight records. The 371 authored rows retain their order
and original digest checks with the new expected result, 87/87 distinct
parsed trees and 41/51 accepted token inputs. No grammar or schema
credit is added. Preserve the [403 structural alternatives](m1-12-single-byte.md)
and 655/807 schema states. Six ordinary grammar alternatives, five
complex formatted named escapes, bare CR public tokens, previous
diagnostic and [caller-context debt](m1-12-flat.md) remain open.
This sample provides no dedicated-host latency or memory qualification.

## Independent review and open work

Review accepted the bounded source decoding change at `22c5e21`.
The reviewer reproduced the generated tables and the pre-implementation
projection for the single Shift-JIS row. Source maps rose from 44 to
45 of 48 and tokenizer matches from 100 to 101 of 108. Authored volume
remains 371 inputs, 802 VM requests and five spans. Twenty additional
mixed-width maps passed per engine, including invalid interior offsets.

At both 4 and 8 MiB, exact private file comparisons improved from 506
to 1,530 of 1,952 and the previous sample from 882 to 908 of 992.
Review found no lost exact outcome or previously correct message in these
samples. The separate grid reached 48/53 valid and 42/63 adverse files.
All 22 historical logs matched. Depth stayed at 84/84 and extended cases
at 198/202, with two suite and two return misses. Preserve the 24 prior
depth refusals and the diagnostic, resource, codec and evaluator gaps.
Fresh chains remain 252/252, warmed and callback cases 168/252 each.
The [earlier warm and callback discrepancies](m1-12-single-byte.md)
still apply separately. M1-12 remains active.

The reviewer's matched-output Windows-1252 file timings were sensitive
to run order. An initial 4 KiB wall median ratio of 1.3223 became
1.0085–1.0749 across three randomized seeds. The 64 KiB ratios were
1.0177–1.0214. Investigate on a dedicated host alongside the earlier
startup cases. These shared-host measurements cannot settle the cost.
