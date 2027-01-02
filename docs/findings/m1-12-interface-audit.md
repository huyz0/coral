# M1-12 interface audit

Audited `940197ab41662b380b3dc7a27fdbc28534f0256f` on Linux x86-64.
The counts below reconcile the [parity ledger](../parity.md) with the
checked-in test expectations. I recounted the mode matrix and replayed
the two manifests with CPython 3.12.16 as a compile-only oracle. Coral
results here come from the existing ledgers. This audit adds no engine
runs, grammar witnesses or milestone credit.

## Public tokens

[Accounting](../../tests/frontend/qualification/accounting.py) keys
compiler cases by mode and byte digest within each fixed mask. Public
token inputs use only the byte digest. The [authored](../../tests/frontend/qualification/authored.json)
and [installed](../../tests/frontend/qualification/stdlib.json) inventories
give these native comparisons.

| Inventory | Executions | Distinct compiler inputs | Distinct byte streams checked | Matching streams | Records on matches |
| --- | ---: | ---: | ---: | ---: | ---: |
| Authored | 371 | 370 | 51 | 41 | 379 |
| Installed originals | 686 | 682 | 682 | 682 | 1,577,318 |
| Installed single edits | 686 | 683 | 208 | 208 | 528,862 |

Authored inputs span 300 exec, 33 eval, 33 single and four func_type
cases after collapsing one duplicate. The 87 matching parsed trees
include two function types. Ordinary compilation covers 366 inputs,
with 85 matching trees including 14 context failures, plus 281 parse
refusals. This gives 295 ordinary exceptions and 283 AST-only exceptions.
Public checks run on accepted inputs, including parsed function types.
Retaining mode repeats gives 73 checks, 63 matches and 571 matching
records. The ten gaps also survive deduplication.

* `bytes-3` uses bare CR. The strict scanner refuses it.
* `direct-7-0` through `direct-7-3` and `direct-20-0` through
  `direct-20-3` end in malformed UTF-8 inside comments. Compilation can
  discard those bytes. Strict source mapping for public records fails.
* `bytes-4` compiles, but CPython public tokenization raises SyntaxError
  for an invalid first-line encoding declaration. No comparable stream
  is available.

The installed run includes 475 distinct invalid edits outside the token
denominator. The 2,106,221 recorded tokens across all installed executions
include 41 repeated records. Do not add overlapping suites to these totals.

The union of public type and exact type names covers 29 of the pinned
70 `token.tok_name` labels in the authored run and 62 in the installed
run. The latter misses eight labels. NT_OFFSET and N_TOKENS are constants.
ASYNC and AWAIT spellings and soft keywords use NAME in this public path.
TYPE_COMMENT and TYPE_IGNORE have separate parser checks. ERRORTOKEN
has no witness here. Invalid-stream diagnostics cannot supply that token
record. These counts describe the frozen samples, without a reachability
claim for other tokenizer entry points.

The separate [scanner inventory](../../tests/tokens.py) matches 101/108
programs and 724 records per engine. Three compile rejections skip public
comparison. Bare CR and three malformed comment sources account for the
four unsupported inputs. Its exact operator check covers 47 of 48
spellings, leaving standalone `!` to formatted strings. EXCLAMATION is
present in the installed inventory. The mutated shift operator remains
a required negative control.

## Entry points and flags

The [mode inventory](../../tests/frontend/test_modes.py) contains 648
inputs. Wrong-major and string feature versions exercise only the Python
wrapper. Each remaining input contributes three requests per engine.

| Mode | Inputs | ast.parse trees | AST compile trees | Code requests with trees | Of those, context failures | Generic refusals across lanes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| exec | 265 | 225 | 225 | 241 | 24 | 104 |
| eval | 66 | 36 | 36 | 36 | 1 | 90 |
| single | 229 | 145 | 125 | 125 | 1 | 292 |
| func_type | 86 | 46 | 46 | 0 | 0 | 166 |
| Total | 646 | 452 | 432 | 402 | 26 | 652 |

Thus 1,286 of 1,938 requests have native tree evidence. The VM checks
classification and applicable flags. Generic refusals include every
function-type code request and earn no exact diagnostic credit. To
reproduce the split, follow `check_modes` through construction of
`expected`. Count a tree when `expected` is present and a context failure
when the code request also lacks `reference`. The code lane constructs
its comparison tree separately with ONLY_AST and the default grammar.

There are 38 distinct effective masks including invalid controls and ten
minor selectors from 4 through 13. The default and explicit 12 account
for 603 inputs. The parse lane uses ONLY_AST and optional TYPE_COMMENTS.
The two compile lanes also exercise explicit flags, including top-level
await, incomplete input, dedent handling, nested scopes and future bits
17 through 24. Compile uses `dont_inherit=True` and optimization zero.
Keep [selector limits](m1-10.md), signed masks, caller inheritance,
interactive state across requests, optimizer effects, Python argument
conversion and full symbol analysis open. Minor selection uses the pinned
parser throughout. It does not qualify other interpreter releases.

## Byte encodings

[Source selection](../../src/source.blood) distinguishes decoded text
from eight byte decoders. The eleven authored cookie controls include
ten accepted spellings across UTF-8, ASCII, Latin-1, Windows-1252 and
Shift-JIS, plus one unknown name. Windows-1252 and Shift-JIS account for
the two gains over the [original audit](m1-12.md). The other supported
decoders are Windows-1251, Latin-9 and Big5. Recognizing a codec name for
diagnostics provides no decoder coverage. Registry completion belongs
to M5.

| Supplemental sample with neighboring controls | Sources | Valid trees and token streams | API requests | File comparisons |
| --- | ---: | ---: | ---: | --- |
| [Windows-1252](../../tests/frontend/qualification/western.py) | 168 | 145 | 331 | 24 positive and 84 negative |
| [Windows-1251 and Latin-9](m1-12-single-byte.md) | 314 | 294 | 619 | 126/126 |
| [Shift-JIS and Big5](m1-12-multibyte.md) | 114 | 64 | 214 | 132/144 |

Use the current parity ledger for the multibyte files. The earlier 120
matches gained twelve NUL diagnostics. Twelve assignment programs still
lack runtime support. Keep the separate 23 Windows-1252 file diagnostics
outside the 108-launch sample. Both engines check 512 single-byte
records and four maps in the single-byte supplement, plus 65,536 pair
slots including holes, 512 one-byte records and six maps in the multibyte
supplement. Strict [source maps](../../tests/source.py) remain 45/48
per engine with three malformed comments open. Decoder, token, file
and decoded command results have separate denominators.

## Warnings and replay

[Literal tests](../../tests/literals.py) compare six warning messages
and lines per engine across 93 valid samples. The current gate checks
97 literal extents, 376 public records, 24 rejections and one unsupported
case. The [frontend probe](../../tests/frontend/qualification/probe.py)
records sorted oracle categories only. With the always filter, `bytes-6`
produces SyntaxWarning under both masks. `bytes-7` and the `stat.py`
mutation each produce one under ordinary compilation. This yields four
observations across three sources. Frontend warning emission, ordering,
filter actions, promotion to errors, filenames and locations still need
an independent comparison.

Use Blood 0.0.25, Clang 19.1.7 and the exact pinned Python installation
from the [freeze procedure](m1-12.md). Keep the pre-run manifest intact.
Run the six gates in the workflow and the two supplemental scripts
after the release build. The authored replay and Windows-1252 check run
under verify. The installed replay runs under qualify.

    scripts/coral doctor
    scripts/coral docs
    scripts/coral check
    scripts/coral verify
    python3 -ISB -X utf8 tests/frontend/qualification/single_byte.py
    python3 -ISB -X utf8 tests/frontend/qualification/multibyte.py
    scripts/coral qualify
    scripts/coral bench

For the warning recount iterate `probe.inventory(False)` and
`probe.inventory(True)`. Inspect element 2 of `probe.reference(raw, mode,
mask)` for 1024 and 0, skipping 0 for func_type. Never execute returned
code. Compare each JSON inventory's disjoint `kinds` and `unobserved`
union to the pinned token names. These checks leave independent review,
resource boundaries, runtime behavior and dedicated-host p95 and RSS
qualification separate.
