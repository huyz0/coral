# M1 source codecs and public tokenizer

**Scope.** On Linux x86-64 the pinned CPython 3.12.16 registry exposes
110 distinct text lookup names under 422 stock labels. Coral selects
source decoders in Blood 0.0.25. A recognized codec can still reject
the source, and compilation and public tokenization can disagree even
on the same bytes. Runtime codec registration, arbitrary encoders and
Python exception objects remain separate work.

This note reconciles the source and exception studies through
`d052f8c` with the integration tree at `41c36b5`, including the CJK
recheck at `371bffd` and stateful changes through `b7236ec`. These are
separate source revisions. The audit reproduced the registry, recounted
the public inputs and compared five generated tables byte for byte.
The engine counts below come from the individual studies and their
checked expectations. They do not certify a combined release.

## Reading the registry

[codec_registry.tsv](../../tests/frontend/qualification/codec_registry.tsv)
takes the union of 121 module names and 326 alias keys. `iso8859_1`
occurs in both. The 446 rows retain the alias target, actual lookup name
and two oracle outcomes for the fixed ASCII probe
`# coding:LABEL\nx=1\n`. The final columns below count successful calls
on that probe, **not** supported languages or general codec coverage.

| Family | Text lookup names | Labels | compile(bytes) | tokenize |
| --- | ---: | ---: | ---: | ---: |
| Basic and original pair decoders | 9 | 54 | 54 | 54 |
| Additional single-byte | 60 | 223 | 223 | 223 |
| Additional stateless CJK | 14 | 61 | 61 | 61 |
| HZ and ISO-2022 | 8 | 27 | 27 | 27 |
| Special | 19 | 57 | 7 | 23 |
| Nontext transforms | 0 | 18 | 0 | 0 |
| Unavailable on this installation | 0 | 6 | 0 | 0 |
| Total | 110 | 446 | 372 | 388 |

The nine basic names use eight source paths. The cookie reader normalizes
UTF-8-SIG to UTF-8. The others are ASCII, Latin-1, Windows-1251,
Windows-1252, Latin-9, Shift-JIS and Big5. UTF-8 BOM handling precedes
ordinary cookie selection. A first-line statement closes the declaration
window. Case, separator folding, a second-line declaration and selected
Latin-1 and UTF-8 prefixes matter. Dotted alias keys can resolve
(`windows.1252`), but replacing a module separator with a dot does not
generally work (`cp.1252`). The stock names exclude user registrations.
Additional spelling tests generate 221 labels, 202 positive and 221
negative source probes, with 2,020 successful public records.

## Which bytes reach each interface

* **Strict maps.** `source_bytes` retains original bytes, decoded UTF-8
  and normalized offsets. Line numbers start at one. Character and UTF-8
  columns start at zero. CRLF occupies a single logical boundary. The
  index samples every 64 scalars. Pair decoders walk forward because Big5
  can encode a scalar more than one way. Variable-width paths keep an
  exclusive byte end per scalar. A decoded sequence can share an end,
  including reordered Punycode output. Interior and repeated offsets
  do not imply a one-to-one inverse map.
* **Byte compilation.** Raw NUL has an unlocated rejection. Newline
  translation and the extra final LF of file input can change a decoder's
  last unit. For example a trailing Shift-JIS lead can be illegal in
  `exec` and incomplete in another mode. HZ can consume even the implicit
  LF as a continuation, leaving an active statement without a terminator.
  A NUL produced by escape decoding truncates the compiler input in the
  tested cases. Isolated surrogate units produce UTF-8 encoding errors
  with scalar positions. A subsequent malformed escape can take priority.
* **Native files.** The reader processes the declaration before turning
  on a stream decoder. It may flush a buffered suffix at EOF, with positions
  relative to that suffix and context from the previous complete line.
  An immediate decoder fault can instead yield an encoding problem.
  Decoded NUL diagnostics show the line up to the NUL. File comparisons
  check exit status, stdout and stderr. Command arguments already carry
  text and do not undergo source-cookie reinterpretation.
* **Public records.** Detection checks UTF-8 on the first and, when
  required, second LF-delimited chunk. A bad byte in such a chunk can
  prevent any stream even when compilation accepts a comment. Later
  malformed bytes in comments can have mapped replacements. Bare CR
  within a chunk behaves differently from universal newline translation.
  Stateful shifts and replacement handling are local to public readline
  decoding. Virtual terminators must not appear in the reported line text.

The special family comprises UTF-7, Unicode escape, raw Unicode escape,
IDNA, Punycode, three UTF-16 and three UTF-32 names, undefined, and
CP037, CP1026, CP1140, CP273, CP424, CP500 and CP875. Of the 57 spelling
probes, six succeed on both interfaces, IDNA compiles but raises
`UnicodeError` for public replacement handling, 17 tokenize only, 32
raise `TokenError` and one raises `UnicodeError` after compilation fails.

The 81-label applicability experiment includes all 24 nontext and
unavailable controls. Across `exec`, `eval`, `single` and AST-only
`func_type`, 49 of 567 oracle requests succeed and 518 raise
`SyntaxError`. For the fixed print file, seven print 42, 33 exit silently
and 41 fail. These are reference observations. The following differences
explain why a failed ASCII probe is insufficient to classify a codec.

* In UTF-32 every valid scalar needs a zero byte. The raw-NUL check
  prevents ordinary byte compilation. UTF-16 admits NUL-free inputs,
  including `b"#coding:u16\n"` under `eval`. The single-input probe
  `b"#coding:punycode \npass\n-"` also succeeds.
* Under the seven EBCDIC mappings, the ASCII cookie marker decodes as
  U+0083. Space, tab and LF map to U+0080, U+008D and U+008E. CR and
  form feed cannot turn that marker into a comment. The file reader
  discards its first decoded readline, and an ASCII LF differs from
  EBCDIC LF (25 hex). Adding an encoded newline before an encoded
  `print(6*7)` yields 42 in all seven file controls.
* RFC 3492 Punycode and RFC 3491 Nameprep use different layers.
  IDNA checks normalization, prohibited characters, directionality and
  the ASCII round trip. For example `xn--zca` decodes to sharp s, whose
  Nameprep spelling is `ss`, so the label fails the round trip.

## Evidence by denominator

The studies overlap. Preserve each denominator. A request means one
source, mode and mask, usually 1024 (AST) or 0 (ordinary compilation).
Native frontend checks compare trees, flags and diagnostic arguments.
The VM replay in `engine.py` checks classifications, flags and diagnostic
wires. A code projection does not execute the module. Complete public
records compare kind, exact kind, spelling, physical line and both ends.

| Study under tests/frontend/qualification | Evidence |
| --- | --- |
| `western.py` | 168 inputs, 331 requests, 145 trees and streams. Native files include 23 diagnostic, 24 successful and 84 atomic refusal checks. |
| [single_byte.py](m1-12-single-byte.md) | 512 byte probes and four maps per engine. 314 sources, 619 requests, 294 valid trees and streams. 126 files and 14 commands. |
| [multibyte.py](m1-12-multibyte.md) | 65,536 pair slots, 512 byte checks and six maps per engine. 114 sources, 214 requests, 64 trees and streams. 132 of 144 files match including 12 NUL cases. Twelve assignments still lack runtime support. All 12 commands match. |
| `single_tables.py` | 15,360 byte slots including 292 undefined. 281 spellings with dotted variants and 60 map controls give 341 valid inputs and 3,290 records. 60 BOM conflicts and 20 holes give 80 negatives. 842 requests and 140 files. |
| `cjk_sources.py` | 61 aliases, 20 extended cases and 14 map cases give 95 streams and 760 records. 14 invalid and five incomplete cases. 228 requests, 34 map checks and 33 files. |
| `shift_sources.py` | HZ, ISO-2022-JP, JP-1, JP-2, JP-2004, JP-3, JP-EXT and KR. 27 aliases, eight map cases, ten transition controls and 28 faults. The 45 valid controls produce 360 records. 36 files. |
| `special_codecs.py` | Each engine checks 317 groups comprising 229 direct vectors, seven full EBCDIC rows (1,792 byte slots) and 81 name checks. |
| `special_sources.py` | 369 inputs, 657 requests, 53 accepted, 316 rejected. 44 streams and 301 records, nine IDNA exceptions. Three maps, 128 files split evenly between successful and rejected. |
| `special_edges.py` | 277 original plus 30 additional cases, 614 requests. 115 accepted, 192 rejected. 83 streams and 653 records. The oracle raises 22 UnicodeError, six TokenError and four SyntaxError exceptions. |
| `special_files.py` | 42 decoded NUL and surrogate file diagnostics over LF and CRLF, with 42 native and 42 VM render comparisons. |

The stateful study also retains 36 terminal probes from three malformed
UTF-8 prefixes, three endings (none, LF, CRLF) and four modes. Another
24 HZ controls cross two bodies, three endings and four shift suffixes.
These bring the stateful study to 133 inputs and 257 requests. The
360-record subtotal excludes the additional controls.

Raw NUL studies remain separate. `nul.py` checks 103 API requests,
48 files and seven read-ahead boundaries. `nul_stream.py` covers 345
files plus 15 competitors and replays 50 plus 15 on the VM.
`nul_excerpt.py` keeps 234 declaration, 512 carriage-return, 342
boundary and 20 clipped cases, with 94 selected VM checks. These
inventories reuse earlier files and do not increase runtime coverage.

## Token counts and exceptions

* `tests/source.py` retains 48 inputs, 34 maps and 14 rejections. Three
  repaired-comment maps still require strict decoding to fail.
* `tests/tokens.py` retains 108 inputs. The 103 ordinary streams have
  735 records. Independent public checks on three compilation rejections
  add 18 records, giving 106 streams and 753 records. Two malformed
  headers have no oracle stream. `public_lines.py` checks 35 streams,
  230 records and 35 maps plus three consecutive-CR refusals.
  `public_invalid.py` checks 21 streams with 102 records and 32 refusals.
* The authored inventory has 371 executions and 370 distinct compiler
  inputs. Its 73 accepted public checks give 72 streams and 735 records.
  Deduplicating by original bytes instead of mode yields 50 streams
  and 543 records from 51 inputs. The remaining input raises SyntaxError.
  The 36 field-retry public streams in `41c36b5` coexist with 12 strict
  scanner refusals. A public record does not prove grammar acceptance.
* [token_exceptions.py](../../tests/frontend/qualification/token_exceptions.py)
  tests the separate Blood `token_exception` query on both engines.
  Its 67 groups contain 402 observations, 233 successful controls and
  169 exception occurrences across 166 distinct byte inputs. Exact class
  and arguments cover 62 TokenError, 55 UnicodeError, 34 SyntaxError
  and 18 LookupError occurrences. TokenError carries a message and a
  line-column pair. The other checked cases carry one string.
  The 169 retain 32 public-invalid, two scanner, one authored, nine
  special-source, 32 special-edge, 38 compile-rejected IDNA, three
  consecutive-CR, five reachability, 26 registry and 21 boundary cases.
  Successful controls check completion only. A matching exception
  leaves the corresponding stream unavailable.

## Provenance and reproduction

Use Linux x86-64, CPython 3.12.16 as the isolated reference, Blood
0.0.25 and Clang 19.1.7. Run from the repository root with the pinned
Python first on PATH. The commands below target a checkout containing
both the integration work and the exception supplement. They are
targeted checks. Serial integration still owns the six release gates.

```sh
scripts/setup-blood.sh
scripts/coral doctor
scripts/build.sh
python3 -I tests/source.py
python3 -I tests/tokens.py
for study in western single_byte multibyte codec_registry single_tables cjk_sources \
    shift_sources special_codecs special_sources special_edges special_files \
    public_lines public_invalid token_exceptions nul nul_stream nul_excerpt
do
    python3 -ISB -X utf8 "tests/frontend/qualification/$study.py" || exit 1
done
```

For the field trace, pass the path to the configured and built CPython
3.12.16 oracle tree as the only argument to `field_retries.py`. Its
temporary parser instrumentation and static reference library belong
only to the test oracle.

Coral code is under the [Apache License 2.0](../../LICENSE). Keep the
[Unicode license](../../UNICODE-LICENSE.txt), [vendor and ICU
notices](../../SINGLE-BYTE-NOTICES.txt) and the range-index notice
below with their respective data. The following are offline generation
inputs. No host codec, Python interpreter or external table file is
required by the Blood decoders at runtime.

* The [mapping manifest](../../scripts/single_byte_maps.tsv) lists
  source URLs, SHA-256 values and aliases. Save each URL by its final
  component in `MAPS`. The generator records compatibility choices for
  CP720, CP858, Palm and TIS-620. The [original pair study](m1-12-multibyte.md)
  links the pinned historical SHIFTJIS.TXT and BIG5.TXT files.
* `ebcdic_data.py` identifies the six ICU-data glibc IBM mapping files
  and hashes. CP1140 uses the CP037 row with the Euro substitution.
  The script records the remaining variant choices.
* `cjk_data.py` queries glibc 2.41 iconv during generation, using its
  installed conversion modules. It records numeric results, resets
  converter state per cell and applies explicit version and repertoire
  changes, including HKSCS, JIS X 0213, Johab and GB 18030-2000. CP950
  also reads the checked-in Big5 data. No glibc code or conversion
  modules are embedded. HZ and ISO-2022 reuse the mapping tables.
  [WHATWG ranges](https://encoding.spec.whatwg.org/index-gb18030-ranges.txt)
  dated 2024-09-18 supply 207 pointer boundaries, packed as hex fields.
  SHA-256 `874c6b6f6f74cf7d427ad228d5b41ddd9354fffd92a2259bf429f86e6baa7a1e`.
* The CJK inventory checks generated data directly against the oracle,
  covering 374,156 cells (208,964 assigned) and all 1,587,600 GB18030
  pointers (1,087,996 mapped). Those are table comparisons, separate
  from the Blood execution counts. Unicode 15 printability compares all
  1,114,112 code points in 1,423 ranges.
* `nameprep_data.py` pins UnicodeData, CaseFolding and
  DerivedNormalizationProps from the Unicode 3.2 update. The parser
  uses [Unicode 15.0](https://www.unicode.org/Public/zipped/15.0.0/UCD.zip)
  for identifiers, named escapes and printability. The scripts verify
  their inputs before emitting Blood.

```bash
set -eo pipefail
python3 -ISB scripts/multibyte_data.py "$MAPS" | cmp - src/multibyte_data.blood
python3 -ISB scripts/single_byte_data.py "$MAPS" | cmp - src/single_byte_data.blood
python3 -ISB scripts/ebcdic_data.py "$IBM" | cmp - src/ebcdic_data.blood
python3 -ISB scripts/cjk_data.py "$RANGES" | cmp - src/cjk_data.blood
python3 -ISB scripts/nameprep_data.py "$UCD32" | cmp - src/nameprep_data.blood
python3 -ISB scripts/printable_data.py "$UCD15_ZIP" | cmp - src/printable_data.blood
```

Here `IBM` and `UCD32` are directories holding the files named by their
generators. `RANGES` and `UCD15_ZIP` are files. This audit regenerated
the last five outputs. The first command reproduces the earlier pair
inventory.

## Remaining risks

Preserve the 12 unsupported assignment files, existing resource and
diagnostic debt, and dedicated-host p95 and RSS requirements. The
bounded studies leave open mixed-fault precedence, unusual cookie
spellings, incomplete shifts split at arbitrary read boundaries,
malformed ACE labels, codec warning behavior and general Python codec
services. The exception query propagates unclassified scanner failures.
Independent review on `d052f8c` reproduced the 402 observations but
found 18 gaps in 52 fresh controls (two backslash EOF columns and 16
unclassified inputs), plus 12 refusals in 46 field controls. These
follow-ups stay separate from the scanner record totals.
The query makes no claim about every prefix emitted before a failure. See
the [exit audit](m1-exit.md) for the subsequent M1 review. M5 and
performance qualification remain separate.

### Integrated follow-up

The [exception replay](../../tests/frontend/qualification/token_exceptions.py)
preserves all 402 original observations. Revisions `6ed4169` and
`3feb4d7` address the 52 review controls and 25 neighbors, including
empty conversion fields. The public tokenizer now follows its own field
rules. All 36 public field streams have comparisons and the strict VM
scanner separately checks its 12 rejections. Revisions `4acef12` and
`35baf21` retain the buffer position for line continuations. The 48 EOF
and 24 malformed join checks bring the native and VM exception inventory
to 551 observations apiece, including successful controls.

## GB18030 range-index notice

The [WHATWG Encoding license](https://github.com/whatwg/encoding/blob/main/LICENSE)
specifies the following terms for portions incorporated into source code.

```text
Copyright © WHATWG (Apple, Google, Mozilla, Microsoft).

BSD 3-Clause License

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its
   contributors may be used to endorse or promote products derived from
   this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

```
