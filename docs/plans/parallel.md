# M1 thread assignments

Keep the coordinator and two persistent visible Coral cloud threads.
Dot checks the [queue](../queue.json), current turns and pending handoffs
before resuming either owner. Preserve any review already in progress.

- The implementation owner carries statement grammar through modes and
  continues into M1-11 diagnostics and M1-12 qualification support where
  expertise and ownership fit. Start each ready task from verified main.
- The independent reviewer owns private probes and qualification, including
  M1-12 held-out evaluation. The reviewer never implements the candidate.
  Keep the same reviewer across related tasks while independence holds.
- The dedicated performance reviewer stays only through resolution of the
  [M1-10 tail latency follow-up](../findings/m1-10.md).

Keep handoffs short. Record thread link, brief, base and candidate SHAs,
paths, status, evidence links and outstanding risks. Reuse recorded results
instead of copying logs. Keep separate verdicts and gates for each change.
Resume the same owners after corrections or publication. Keep them open
between slices until their full assignments and follow-ups are complete.

Fold small research and fixture work into existing assignments. Add another
thread only when necessary and clearly advantageous. Record why, its
exclusive paths and consumer, and check capacity first. Replace a conflicted
reviewer with an independent one. Give parser builds priority.

## Completed preparation briefs

The following briefs document existing artifacts. Reuse their evidence
without dispatching duplicate work. Preparation alone clears no dependency
and earns no Coral match credit.
Each brief includes a self-contained reproduction command, exact versions,
source provenance, stable case IDs where relevant, limitations and a local
commit plus verified bundle. Return raw logs and checksums separately.

### STMT · Valid statement references

Own only `tests/frontend/statements/` and `docs/findings/statement-oracle.md`.
Use isolated CPython 3.12.16 and the existing oracle read-only. Map tagged
grammar alternatives to valid exec and single fixtures for assignments,
suites, decorators, type parameters, imports, exception groups and patterns.
Capture recursive ASTs and UTF-8 byte ranges, compile status and valid-input
token records. Never execute fixture bodies. Include CRLF and non-ASCII names.
Supply deterministic regeneration, two identical hashes, coverage gaps and
a detected end-column mutation. Exclude invalid diagnostics and reserved
expression cases. M1-10 consumes this after M1-09 passes all four increments.

### DIAG · Invalid and contextual references

Own only `tests/frontend/diagnostics/` and `docs/findings/diagnostic-oracle.md`.
Use the same pin and fixed filenames. Separate AST-only acceptance from
compile rejection for invalid syntax and context, including tabs, missing
bindings, duplicate arguments, illegal control flow and malformed joins.
Record category, message, source text and both endpoints with missing values
preserved. Check command and file stderr and status only on trusted input
already confirmed to fail compilation in that mode. Reclassify mutations
that compile successfully. Require deterministic regeneration and detection
of a changed offset and category. No Coral error mapping or changes to the
shared oracle. M1-11 still requires M1-10 and any necessary scope analysis.

### SCALE · Reusable frontend workload harness

Own only `tests/performance/frontend/` and `docs/findings/frontend-workloads.md`.
Use the [existing profile](../findings/m1-profile-9d7c1fb.md) as input.
Build a reproducible workload generator and correctness preflight for dense
and sparse files, long trivia runs, 255–257 token boundaries, mixed Unicode
and malformed suffixes. Preserve hashes, seeds, expected output and status.
Run against the published CLI and isolated CPython. Demonstrate that an
altered expected byte fails and mismatched diagnostics or unsupported inputs
cannot enter speed ratios. Report attempted and comparable totals. Leave
timing campaigns to a quiet window under the [performance protocol](performance.md).
No instrumentation, parser edits, duplicate baseline study or runner edits.
M1-12 consumes the harness after review.

### STRUCT · First Blood module feasibility study

Own only `docs/research/struct.md`. Compare pinned public `struct` and private
`_struct` interfaces, tests, error behavior, native alignment, buffer ownership
and `__index__` callbacks with documented Blood capabilities. Include dated
primary sources, licensing, dependencies, an API and edge-case matrix, unknowns
and one falsifiable workload proposal. Research only. No module implementation,
FFI changes or speed claims. Feed the [M2](m2.md) and [M5](m5.md) decisions
after profiling and buffer support. Do not assume this candidate wins priority.

## Shared boundaries

The active parser owner alone changes parser grammar and its AST adapter.
Preparation threads may read published interfaces. They never edit `src/`,
`scripts/`, shared fixtures, plans, the ledger or queue. Hand integration
suggestions to the coordinator. Public regression fixtures remain separate
from the private qualification corpus. For each frozen candidate,
the reviewer freezes fresh probes before inspecting its changes. A preparation author cannot
independently accept their own work.

Use separate checkout, temporary output, generated tests and compiler cache
per thread. On a shared host check free space first and avoid parallel timed
runs. Record contention. If an interface changes, rerun dependent evidence
on current main before integration. Follow the [workflow](../workflow.md)
for publication and archival. Never count reference generation as runtime parity.

## M2 execution wave

Start from `bbdf135`. The implementation owner has the machine and
`src/coral.blood`. The schema thread owns only `src/integer*.blood`
as an additional implementation owner. Signed arithmetic needs an
independent generated numeric matrix and can be verified in isolation
while the machine consumes the shared handle interface. The coordinator
owns that interface, value operations, exception rendering, public
differentials, gates and docs. The reviewer owns private probes only.
Use separate caches and checkouts, one timed workload at a time.
