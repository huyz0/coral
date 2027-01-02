# M2 execution core

Base `bbdf1358d622dce64fbac8df9ea0561d5c0a03cd`. The
[execution plan](../plans/m2.md) covers the generic interpreter.
The [test protocol](../../tests/execution/README.md) describes the
oracle, retained refusals, recovery transcripts and cost measurements.

## M2-01 Verified instructions and frames

One immutable vector of 64-bit words uses the low byte for the operation
and the high 56 bits for an operand. The instruction index is the local
site ID. Branch addresses must be aligned to eight bytes. Range records
use one-based lines and half-open UTF-8 byte columns. Public offset maps
are separate and empty for ordinary source. This gives no compatibility
credit for public code objects or disassembly.

Lowering uses an explicit work stack. The verifier checks operands,
literal payloads, forward targets, handler nesting, stack effects,
join depths and terminal state before dispatch. A normal edge consumes
the declared operands and produces the result. A short-circuit edge can
keep the operand. Exceptions unwind to the protected depth and select
a handler or escape. No backward edges or native tier are enabled.

A frame owns the next instruction, initialized local slots, operand
handles, constants in use, active and escaped faults, the scalar pool and
committed output. Roots use indices into the owned pool. A before-operation
snapshot includes all previous effects. Restoring at the next boundary
must not repeat a write or a handler transfer. The saved image is local
to the invocation. Cross-process deserialization is outside this API.

A counter vector lives outside the verified stream. Its key is the
invocation's code version and logical site. Disabled counters use an
empty vector. Version mismatches fail and teardown drops the entire
vector. No adaptive cache entries or mutable instructions persist.

## M2-02 Signed integers

The native implementation in `37eaaf6` checks small operations before
promotion to Blood BigInt. Floor division corrects a nonzero remainder
when signs differ. True division rounds the exact ratio, including
subnormals. Decimal display and input conversion have a 4,300-digit
Python limit. The separate operational guard is 131,072 bits per integer.
Resource refusals are outside Python parity.

The integer adapter checked 33,344 cases, comprising 31,528 values,
899 caller-error controls, 280 operational limits and 637 float
overflows. Independent review replayed those and checked 10,839 new
cases, including 9,989 values, 640 caller errors and 210 limits.
These are operation comparisons. The CLI suite checks Python exceptions
separately. Decimal padding forces the generic path for the same small
values in 35 VM and native checks.

## M2-03 Values and runtime errors

A frame owns immutable scalar payloads. None, the two bools and Ellipsis
have reserved handles, and small integer handles are cached lazily.
A snapshot owns its copies and preserves logical indices. The
[M6 constraints](../plan.md) on stable binary layout, references,
ownership and exceptions rule out exposing pool indices as C pointers.
No object graph, moving collector or public ABI has been frozen.

Text uses code points and bytes keep byte values. Ordinary print,
repr and the raw output stream are different operations. Source
diagnostics run before dispatch, while a runtime exception retains
earlier output. The regression matrix includes invalid suffixes after
valid prints and oversized decimal literals, prior output before
a failed numeric conversion, nested calls, chained comparisons,
warning locations, handler cleanup, context, explicit cause and
suppression. The test adapter reports the typed argument list separately
from the rendered message.

The scanner and original M0 tree adapter retain their restricted
contracts. Of the original 141 command and 143 file parser checks,
the two magnitude controls, power, float and deep unary case now execute.
Assignment still refuses. Four formerly refused named-string launches,
two mixed pass and print launches and two try-else launches now compare
to pinned success. The bounded API separately replays all 54 original
refusal controls. No M1 grammar or schema credit changes.

## M2-04 Independent execution qualification

The six gates remain mandatory. The execution matrix extends verify.
See the [ledger](../parity.md) for separate denominators. Preserve the
[M1 tail investigation](m1-tail-audit.md) and dedicated-host p95 latency
and RSS qualification.

Independent review of the combined runtime recorded 1,095 matches and
14 explicit refusals across 1,109 CLI observations. The refusals covered
four name lookups and two observations each for user-defined reflected
methods, print keywords, assignment, mixed finally and f-strings.
The reviewer also checked 38 supplementary cases, 1,092 resumptions,
218 counter runs and 56 verifier cases including nine positive controls.
Three file encoding checks had no corresponding frame transcript.
The private probes remain separate from the public suite.

Review led to fixes for stale restored depths and malformed constants,
integer narrowing in chr and bytes, large bitwise operands, malformed
complex text, typed exception arguments and raw output. An oversized
decimal literal must fail before earlier effects become visible. Testing
also exposed the file diagnostic excerpt limit for this case.

### Shared-host measurements

Linux x86-64, Blood 0.0.25, Clang 19.1.7 and the CPython 3.12.16
oracle. The release adapter ran three sessions with seeds 2201–2203.
The shortest of 240 measured batches took 294 ms. The columns below
are session medians including process and preparation costs amortized
over each batch.

| Work | Unit | 2201 | 2202 | 2203 |
| --- | --- | ---: | ---: | ---: |
| Newline scan | ns/byte | 1.69 | 1.77 | 1.69 |
| UTF-8 traversal | ns/code point | 6.51 | 7.52 | 6.46 |
| Decimal parse and format | ns/digit | 4.50 | 5.18 | 3.88 |
| No-op dispatch | ns/instruction | 6.99 | 8.30 | 6.41 |
| Arithmetic with counting disabled | ns/instruction | 83.22 | 79.68 | 74.52 |
| Paired counting on/off | elapsed ratio | 0.983 | 1.003 | 0.994 |

For 32 prints the 225 instructions occupy 1,800 bytes with 3,600
bytes of range metadata and zero or 1,800 bytes of counters. Payload
sizes exclude allocator overhead and constant storage. Each session
used five measured batches per primitive and 30 randomized pairs for
arithmetic. The small variation around one does not resolve a counter
cost or establish a speedup over CPython.

### Open performance debt

The [CLI protocol](../../tests/performance/frontend/cli_profile.md)
compared release to bbdf135 across 15 files and retained eight historical
comparisons. Both the default schedule and fresh copies pinned to CPU 2
used three sessions of 100 rounds, 11,400 measured launches and 342
warmups per schedule. These are Coral-to-Coral comparisons. Each entry
below combines three session ratios geometrically. Brackets give 95%
intervals from 2,000 paired resamples stratified by session.

| 5,000 prints | Median wall | p95 wall | Median peak RSS |
| --- | --- | --- | --- |
| LF default | 1.432 [1.364, 1.520] | 1.336 [1.103, 1.592] | 1.229 [1.223, 1.236] |
| LF pinned copies | 1.452 [1.395, 1.513] | 1.508 [1.253, 1.757] | 1.228 [1.224, 1.233] |
| CRLF default | 1.352 [1.292, 1.420] | 1.507 [1.230, 2.192] | 1.214 [1.208, 1.218] |
| CRLF pinned copies | 1.417 [1.343, 1.465] | 1.286 [1.071, 1.620] | 1.206 [1.201, 1.211] |

The lower bound exceeded 1.05 on 11 and 10 median wall comparisons,
11 and 11 median CPU comparisons and all 15 median RSS comparisons
in each schedule. LF median CPU ratios were 1.424 and 1.461.
The executable text reported by size grew from 3,572,059 to 3,765,841
bytes. Even invalid files incur additional cost, so dispatch alone
cannot explain this. Profile startup and code layout separately from
lowering, verification and frame allocation before optimizing. Keep
verification and precise effects intact. The shared four-CPU quota
leaves dedicated-host p95 and RSS qualification open under the
[performance plan](../plans/performance.md).

### Exit decision

M2 covers the verified generic loop and its bounded value and exception
contracts. Accept this scope only with independent review and all six
gates on the same tree. Keep the performance regressions open alongside
the following semantic limits.

## Boundaries

* Direct scalar arguments to selected built-in exceptions are supported.
  General expression arguments, specialized exception constructors,
  general keywords and starred arguments need later work.
* Bool promotion and the reflected sequence operand are exercised.
  Two programs testing user-defined subclasses and reflected methods
  remain unsupported in both modes. M3 binding and M4 class dispatch
  are needed. Assignment, general names, functions, mixed try/finally
  and f-string evaluation also remain outside this execution core.
* Runtime limits include 4,194,304 sequence elements for repetition
  and concatenation, 64 MiB of charged pool payload, 1,048,576 pool
  entries and 128 MiB of buffered output. These are local safeguards,
  not guarantees of safe execution for untrusted input. The CLI
  continues to refuse unsupported modules before exposing effects.
* Identity beyond the tested singletons, constant sites and small
  integers, all float and complex rounding cases, host encodings,
  complete exception protocols and general Python performance remain
  unqualified.
