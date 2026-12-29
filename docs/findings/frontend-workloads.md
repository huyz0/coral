# SCALE file workloads for M1-12

This is public preparation on d7cc4ca7a44ae5936bf6182a5a7c1d7a4df476a5.
The [existing profile](m1-profile-9d7c1fb.md) motivates the sizes, late
failures, trivia pressure and boundary cases. The
[generator](../../tests/performance/frontend/scale.py) uses only trusted
synthetic programs. The dense pair at 20,000 repeats the
[parser benchmark](../../tests/frontend/bench_parser.py) input bytes.
Other cases are original variations. No held-out inputs or ledger changes.

## Reproduce on Linux x86-64

Use the repository toolchain and private build and cache directories.
Run from the root with fresh output paths. This run used CPython 3.12.16,
Blood 0.0.25 (store e480e909), Debian Clang 19.1.7 and Blood --release.

```sh
set -eu
scripts/coral verify --report build/reports/verify.json
f=tests/performance/frontend
python3 -I "$f/scale.py" build/clean
python3 -I "$f/scale.py" build/repeat
cmp build/clean/manifest.json build/repeat/manifest.json
sha256sum build/{clean,repeat}/manifest.json build/coral
rc=0
python3 -I "$f/scale.py" build/mutated --mutate || rc=$?
test "$rc" -eq 1
python3 -I "$f/check.py" build/clean build/mutated
python3 -I "$f/check.py" build/repeat build/mutated
python3 -I "$f/regression.py" build/clean build/mutated
```

Each directory contains exact .py files, a pre-run manifest and a report.
Case IDs are file stems. The manifest pins seed 804, byte lengths, source
SHA-256, class, expected CPython status and both streams with SHA-256.
Only the absolute filename in expected syntax errors uses a {file} template.
Reports retain expanded expectations, actual bytes, exit statuses, binary
hashes and the manifest hash. Decode JSON stream strings via Latin-1 back
to bytes. Comparison uses raw bytes including paths. Reports vary by path.

## Coverage and observed exclusions

| File family | Attempted | Comparable | Different diagnostics | Unsupported |
| --- | ---: | ---: | ---: | ---: |
| Dense arithmetic with and without malformed suffix | 8 | 4 | 4 | 0 |
| Sparse comments then one print | 4 | 4 | 0 | 0 |
| Comment and blank runs inside addition | 4 | 4 | 0 | 0 |
| Mixed UTF-8 comments with and without malformed suffix | 8 | 4 | 4 | 0 |
| CRLF close, late failure and debug f-string at 255–257 | 9 | 3 | 3 | 3 |
| F-strings with 256 and 10,000 fields | 2 | 0 | 0 | 2 |
| Total | 35 | 19 | 11 | 5 |

The first four families scale at 1, 256, 2,048 and 20,000 units.
Dense and sparse each spend 15 bytes per unit, plus nine final bytes
for sparse. Output volume differs. Unicode mixes Latin, CJK, emoji and
combining marks with seeded digits, restarting the sequence for each size.
The boundary marker is the closing parenthesis or FSTRING_START at the
one-based CPython token ordinal including COMMENT and NL, excluding ENCODING.
The generator checks ordinal and line. The parser requests 256 records,
but trivia or open modes can extend a fill. CLI checks cannot establish
internal refill positions, rewind behavior, AST identity or locations.

Both clean runs had zero failures and skips. The manifest SHA-256 was
`f1bc12a075eeccd13f77b9268c7888fc313bcd4218fe0af8d6373687b8cbd379`
twice. The release SHA-256 was
`c8bdc8167d83fe5296a220b42b469d768d220a6a8ca75c1b4eef17e11408b409`.
Every malformed file suppressed earlier prints and exited one on both
engines. CPython rendered SyntaxError and Coral emitted its generic
EvalError. The five f-string files succeeded only on CPython.
The harness checks Coral's exact known refusal on both excluded classes.
A changed refusal requires review, even if support improves.

Only exact supported successes enter the report's eligible list. Changing
dense-1's expected stdout from 20 to 21 with LF preserved produced one
failure, exit one and an empty list despite 18 remaining exact successes.
The [audit](../../tests/performance/frontend/check.py) checks both runs,
source hashes, excluded classes and eligibility. Exit zero on clean runs
means the expected inventory was observed. It does not establish parity.

## Measurement boundary

Fresh processes use the same absolute file, working directory, C.UTF-8
locale, UTC, null stdin, truncated output file, stderr pipe and 15-second
timeout. CPython uses -I and Coral runs directly. Both inherit only LC_ALL
and TZ. CPython's hash randomization remains at isolated defaults.
No timer runs here. A future quiet session should freeze the manifest,
weights and eligible list, then follow the [protocol](../plans/performance.md)
including randomized pairs and post-run validation. Measure launch through
exit with file reads, compilation, evaluation and output included. Keep
generation, hashing and validation outside timing. Shared-host contention,
startup and I/O prevent frontend-only conclusions. Internal throughput,
memory, command mode, long-chain recursion and production defaults remain
separate work. Recheck against current main before use.

## Audit correction after independent review

The first audit trusted rehashed manifests, partial refusal records and
reported counts. It could approve an extra eligible case or equal failures.
The corrected classifier requires status zero, exact expected output and
empty stderr for supported cases. The audit pins both canonical manifest
hashes, reverses the one-byte mutation and checks the clean hash again.
It reconstructs the entire canonical report, including counts, eligibility,
stream hashes, exact refusal bytes and both local executable hashes.
Run it in the original output location with the same CPython and release
binary. Pass the same --coral path to generation and audit for a custom
release. A moved directory or reformatted JSON requires regeneration.
These checks establish consistency with the frozen workload and local
tools. They cannot authenticate fabricated observations. The
[regression controls](../../tests/performance/frontend/regression.py)
exercise three invalid classifier tuples and ten corruptions per report
using the default build/coral.

## Integration review

The first submission allowed altered reports and matching nonzero failures
to qualify. Independent review accepted the correction at
`cc82d0604a241c951448daff648da5c1864c25e7`. All 14 prior corruption probes
and 24 additional report controls were rejected. Independent subprocess
runs confirmed the status and both streams for all 35 pairs. The reviewer
reused the verified release because build inputs were unchanged.

The checks establish consistency with pinned inputs and local binary
identities. They cannot authenticate a fabricated run. Preserve the raw
reports and rerun on the target checkout. Eligibility conveys no timing
result or compatibility credit.

## M1-11 parser diagnostic update

The [parser slice](m1-11.md) changes the expected Coral result for the
11 malformed suffixes. Each now requires the complete path-specific
CPython error with exit one and empty stdout. Keep the original inputs,
manifest hashes and historical results above. In two new runs the same
35 cases yielded 19 exact successes, 11 exact SyntaxErrors and five
unsupported f-string workloads. The eligible list now includes the
30 exact outcomes. Keep malformed and successful measurements separate.
Changing one output byte left 29 matches and zero eligible cases.
The audit reconstructs these reports. Classifier controls include equal
incorrect failures and partial output on a malformed file.
