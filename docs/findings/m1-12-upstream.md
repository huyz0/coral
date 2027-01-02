# M1-12 pinned upstream source comparison

The [harness](../../tests/frontend/qualification/upstream.py) reads the
verified CPython 3.12.16 release archive and compares the native Blood
frontend with the isolated CPython compiler. It never imports upstream
test modules, runs doctests, calls generated code objects or launches
fixtures through a CLI. No upstream program runs. A module comparison
and a literal fixture comparison measure different inputs.

## Reproduction

Use the pinned toolchain and an existing trusted Python-3.12.16.tgz
with SHA-256 `710c3e75dac8b2f258d9cd0f76e5c4c2e9175fac9e249c98901552f7cf33b7dd`.

    scripts/coral doctor
    python3 -ISB -X utf8 tests/frontend/qualification/upstream.py build/Python-3.12.16.tgz

Use `--part discovery` for the inventory alone. The three comparison
parts are `modules`, `fixtures` and `eval`. Add `--rows` for hashes,
source sites and outcomes on stderr alongside compiler logs. The
default run reports differences. Use `--require-exact` to also fail
the command when a comparison differs. The existing parser adapter
and [resource limits](../../tests/frontend/qualification/probe.py)
bound each native request. A timeout or transport failure counts as a
difference. The report includes a fingerprint for each population.

## Discovery

There are 1,593 regular files in Lib/test, including 1,052 Python
files totaling 20,770,927 bytes. All 1,052 enter the source-only AST
comparison. The 541 other files include text fixtures and external
formats. A filename beginning with `test_` counts as a test module.
This convention counts files, not individual test methods.

| Python files | Test modules | Other modules and data | Total |
| --- | ---: | ---: | ---: |
| Selected for static extraction | 52 | 16 | 68 |
| Module comparison only | 643 | 341 | 984 |
| Total | 695 | 357 | 1,052 |

The [selection](../../tests/frontend/qualification/upstream_fixtures.py)
lists 45 top-level suites covering grammar, syntax, tokenization,
literals, ASTs, compiler entry points and related language features.
Selection includes all Python files under each chosen package. It
does not imply every test or helper in that package targets M1.

The extractor recognizes module docstring examples, AST and numeric
literal tables, and explicit source arguments to selected calls and
exception assertions. It also recognizes a directly preceding local
literal assignment. It inspects syntax without resolving Python names.
It does not expand loops or evaluate expressions and does not emulate
an enclosing Python frame. Of 1,572 recognized candidates, 297 have
dynamic or non-source arguments, 31 use additional options and nine
have unresolved or unsuitable modes. The remaining 1,235 occurrences
give 1,204 distinct inputs keyed by mode, text versus bytes and SHA-256.
All sites for duplicate inputs remain in the index.

Both AST-only and ordinary compilation use the same literal source
and mode, default grammar, no inherited flags and optimization zero.
The byte path retains encoding declarations. The decoded text path
does not reinterpret cookies. Module files use only the AST request.
For invalid input the harness checks exact exception arguments and
locations separately from parser refusal. A successful code request
checks acceptance, flags and the tree available before code generation.
This comparison excludes warning output and execution semantics.

## Baseline on 4674cfa

All 68 selected module trees matched. Across the full module inventory,
1,042 of 1,043 trees matched and all nine invalid files had exact
syntax errors. The remaining valid file uses KOI8-R.

| Static population | Exact overall | Trees | Syntax errors | Ordinary compile errors |
| --- | ---: | ---: | ---: | ---: |
| Unmodified literal inputs | 1,058/1,204 | 449/450 | 613/754 | 742/887 |
| Leading whitespace removed for eval | 52/77 | 42/42 | 10/35 | 10/35 |

The original inputs include 133 trees rejected only in ordinary
compilation. CP949 accounts for the one missing tree. The remaining
145 differing inputs include 141 syntax errors and four context errors.
A generic refusal supplies no exact diagnostic credit.

CPython's `builtin_eval_impl` in Python/bltinmodule.c removes leading
ASCII spaces and tabs before parsing. Direct compilation in eval mode
preserves them. For literal arguments to eval and the formatted-string
helper that calls it, the harness separately compares the 77 inputs
changed by that rule, still using compilation only. These controls
share no exact input keys with the original population. The 25 missing
diagnostics after trimming involve truncated Unicode or byte escapes
and non-ASCII bytes literals. Neither population replaces the other.

## Parser and context follow-up before codec integration

The isolated parser changes on top of the baseline harness retain
every exact input and improve 141 original inputs and 25 trimmed ones.
The five remaining original inputs on this branch require CP949 for a
tree, CP932 for a legacy statement diagnostic and final-line handling
for three malformed UTF-8 byte strings in eval mode. The nine invalid
module files were replayed separately and still have exact diagnostics.
The complete module count above remains the baseline measurement.

| Static population | Exact overall | Trees | Syntax errors | Ordinary compile errors |
| --- | ---: | ---: | ---: | ---: |
| Unmodified literal inputs | 1,199/1,204 | 449/450 | 750/754 | 883/887 |
| Leading whitespace removed for eval | 77/77 | 42/42 | 35/35 | 35/35 |

The [authored controls](../../tests/frontend/qualification/upstream_neighbors.py)
cover 74 further inputs, including invalid escapes, mixed literals,
field boundaries, malformed statements, annotation scopes and the
static block limit. Native comparisons check full trees, acceptance,
flags and exception arguments against the pinned compiler. The VM
replays acceptance, flags and serialized diagnostics from those native
comparisons. Both lanes passed 148 requests each with no skips.

    python3 -ISB -X utf8 tests/frontend/qualification/upstream_neighbors.py

## Combined frontend replay

Tree `907d58fffb3828f7f941f446d233d9897ce1e294` matched all
1,052 AST-only module requests, 1,204 unmodified static fixture inputs
and 77 trimmed eval inputs. The 1,204 inputs include 450 legal trees
and 754 syntax failures. Ordinary compilation produced 887 rejections.

A separate run on `e4a5527` compared ordinary compilation for all
1,052 modules as well. Of 1,043 legal trees, eight failed context checks
and 1,035 compiled. The other nine failed syntax checks. All 17 ordinary
diagnostics and all 1,052 verdicts matched. The module report fingerprint
was `40b93cae91020e0e7f4a2661cbf29f72bb5cffdc3d3d6a0a339997f1c25abf18`.
Repeat with `--compile-modules --require-exact`. The original AST-only
lane remains the default. No module code executes in either lane.
