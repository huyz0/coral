# M1-12 diagnostic replay beyond the frozen corpus

Base `14053455c87fdadb508c5b51c2c264202043ffeb`. The boundary is the
recoverable adverse studies from earlier reviews. CPython 3.12.16
provides oracle observations only. Blood 0.0.25 and Clang 19.1.7 build
Coral. The [frozen corpus](m1-12-frozen-diagnostics.md) stays separate.

## Historical replay

These are exact native syntax outcomes including successful controls
with no exception. Each row retains its own ordering, repetitions and
mode choices. Studies overlap. Do not add these counts to qualification
denominators or infer coverage of other masks or interfaces.

| Study | Base | Integrated |
| --- | ---: | ---: |
| Operand retries | 1244/1728 | 1728/1728 |
| Second operand study | 831/916 | 916/916 |
| Second study controls | 59/80 | 80/80 |
| Signature controls | 216/216 | 216/216 |
| Signature competitors | 704/819 | 819/819 |
| Displays | 313/352 | 352/352 |
| Display competitors including 200 signature cases | 442/626 | 626/626 |
| Replacement fields | 273/384 | 384/384 |
| Statement controls | 144/144 | 144/144 |
| Corrected headers | 212/228 | 228/228 |
| Type comments | 104/120 | 120/120 |
| Shadowed errors | 242/393 | 393/393 |
| Conditional retries | 559/746 | 746/746 |
| Nesting at each of two budgets | 363/414 | 414/414 |
| Reduced operand competitors | 459/672 | 672/672 |

The parser retains the offending operand and delimiter context across
diagnostic retries. A named display operand needs the assignment hint
only after a complete operand. Treating it as an open condition gave
the hint too early for `(x = q` and `[x = q`. Field recovery also has to
distinguish a quote ending the outer string from a new literal. Once
a conversion is complete an unfinished containing display cannot
suppress its error.

## Other interfaces and controls

* `retry_variants.py` keeps all 362 reduction variants, 468 neighboring
  controls and 296 boundaries. Of 1,126 rows, 12 use the syntax-only
  function type mode. At each applicable mask two deep inputs still
  raise oracle MemoryError. They earn no credit. The resulting native
  targets are 1,124 syntax and 1,112 compile comparisons.
* `nul_stream.py` checks the 345 negative files including all 50
  earlier mismatches, plus 15 competitors. VM replay covers the
  earlier 50 and the extra 15. Keep the 512 MiB process limit separate
  from peak RSS measurement.
* `deep_debug.py` uses a new reproducible product of 350 ValueError
  requests and ten neighbors. The earlier pre-archive product cannot
  be identified byte for byte. Keep both studies separate. The four
  existing native two-spec checks still require frontend refusal and
  now require the exact exception too. These exceptions confer no AST
  or execution credit.
* `adverse_nesting.py` repeats 414 rows at 4 and 8 MiB native stack
  limits. Three of the 57 valid inputs still hit the expression depth
  guard. A missing error on a valid input does not prove tree equality.
  Only 54 trees match. The 357 invalid files and 357 commands per
  budget and the 828 VM requests have separate denominators.

## Reproduction

Run `scripts/setup-blood.sh` and `scripts/coral doctor`, then
`scripts/coral verify`, `scripts/coral bench` and `scripts/coral qualify`.
Repeat the [18 earlier supplements](m1-12-frozen-diagnostics.md) and
run each of the following from the repository root with the pinned
oracle using `python3 -ISB -X utf8 tests/frontend/qualification/NAME.py`.

```text
deep_debug nul_stream conditional_retries operand_retries
adverse_fields adverse_displays adverse_nesting signature_matrix retry_variants
```

## Independent review and limits

Review accepted the combined code at `2f91d8d` after replaying the
earlier blockers. The first combined tree `df823bf` lost six reduced
operands and seven variant controls relative to the accepted branches.
It also failed on 104 reviewer inputs across earlier revisions. The
correction restored all 208 API comparisons. It required a further
change to preserve an earlier field failure when the outer triple
literal was unfinished. The reviewer verified all three such failures
and found no loss of an exact result against the base or accepted
feature branches in the compared records.

New private studies remain outside the historical tables. Counts are
per study and include unavailable observations in the denominator.

| Independent study | Base exact | Integrated exact | Missing | Different | Unavailable |
| --- | ---: | ---: | ---: | ---: | ---: |
| Parser | 389/604 | 451/604 | 15 | 137 | 1 |
| Nested | 178/448 | 391/448 | 31 | 18 | 8 |
| Retry | 362/506 | 398/506 | 7 | 101 | 0 |
| Final quote probes, API records | 54/192 | 168/192 | 0 | 24 | 0 |

Six nested omissions and five retry omissions became incorrect
diagnostics. The final quote probes also include 24 such cases.
Additional file probes expose long-line rendering differences around
NUL input. Compilation still misses the multiple-star target error in
`*x,*y = 1`. Keep the [earlier debt](m1-12-retry-arms.md), including
resource limits and runtime refusals. This replay cannot establish
general diagnostic parity or complete M1-12.

## Verification and measurements

Standard-library qualification then blocked `2f91d8d`. For the frozen
mutation of `lib2to3/pgen2/pgen.py`, assignment lookahead crossed a
physical line and displaced the unclosed bracket. The reviewer confirmed
the correction on both API masks, six new controls and 160 multiline
comparisons. A further 400 fresh API comparisons retained 362 matches.

All 32 verify steps and bench passed at `853fd65`. Release SHA-256
was `e0a413931bdd70b09918da5a428fa2cabae0e178bf7c9819df470f7537011209`.
The shared Linux x86-64 host produced the following startup-inclusive
medians and ranges in milliseconds over ten launches per workload
and engine. The recovery report retains workload hashes and raw samples.

| Workload | Coral | CPython | CPython median / Coral median |
| --- | ---: | ---: | ---: |
| startup_print | 3.100 (1.954–5.186) | 22.489 (13.953–41.397) | 7.25 |
| arithmetic_100 | 6.074 (2.158–9.409) | 40.166 (21.599–66.611) | 6.61 |

These launches do not measure diagnostic throughput. Dedicated-host
p95 and RSS qualification remains open.

## Final replay

Qualification and all 27 supplements passed at `853fd65` with the
same release hash as verification and bench. Source grammar coverage
remains 585/587 including two interactive witnesses. The isolated
`invalid_arguments/3` and `invalid_replacement_field/11` actions earn
no source credit. Source AST coverage remains 655/807 with the other
152 states exercised separately by construction.

| Supplement | Native scope | VM requests or inputs |
| --- | --- | ---: |
| deep_debug | 350 errors and 10 neighbors, 53 files and 53 commands | 360 |
| nul_stream | 345 files and 15 extra | 65 inputs |
| conditional_retries | 746 per mask | 66 |
| operand_retries | 672, 1728, 916 and 80 syntax comparisons | separate native study |
| adverse_fields | 777 per mask, 20 extra requests, 485 file and command pairs | 1554 + 20 |
| adverse_displays | 352 and 426 inputs plus six line controls | 1532 + 12 |
| adverse_nesting | 414 per stack budget | 828 |
| signature_matrix | 216 former, 819 signatures, 228 corrected, 120 typed, 200 targets, 412 launches | 444 |
| retry_variants | 1124 syntax and 1112 compile matches | separate native study |

Of the 777 field inputs, 155 parse and 142 compile. Retain those
distinctions and all previous warning, token, CLI and runtime ledgers.
