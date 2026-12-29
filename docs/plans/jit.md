# MJ • Just-in-time compilation

**Status** — [J0 research reviewed](../research/jit.md). J1 awaits verified execution and loops. The first target is
Linux x86-64 with Blood 0.0.25. CPython 3.12.16 remains the behavioral oracle.
The JIT compiles hot Python instructions inside Coral. Building the Coral
executable with Blood is a separate operation.

## Dependencies and ownership

| Package | Requires | Deliverable and exit test |
| --- | --- | --- |
| J0 Research | Current toolchain | Independent research report with dated primary sources, feasibility matrix, unknowns and a proposed experiment. No runtime edits. |
| J1 Baseline | [M2](m2.md) verifier and [M3](m3.md) loops | Measure generic dispatch, calls and allocations. Identify repeatable hot sites and the fraction of time available to recover. |
| J2 Adaptive interpreter | J1 | Per-site counters, guarded specialization and reversible fallback. Force misses on every specialized opcode and compare generic results. |
| J3 Recovery | J2 and resumable frames | Reconstruct interpreter state from a simulated compiled region at each exit. Reject missing roots and inconsistent stack maps before native execution. |
| J4 Baseline compiler | J0, J3 and a measured bottleneck | Opt-in native execution for one bounded region. Demonstrate entry, useful work, guard failure and safe retirement with counters and independent review. |
| J5 Optimizer | J4 and fresh profiles | Trial unboxing, redundant guard removal, then inlining separately. Preserve identity, callbacks and exception order. Retain only measured wins. |
| J6 Qualification | J4 plus applicable M4–M6 guarantees | Qualify each enabled platform and feature against the matrix below before [M7](../plan.md). Leave unsupported regions interpreted. |

The M1 queue stays independent. J0 owns `docs/research/jit.md`. The
coordinator records decisions after review. Before implementing J1–J6,
split each into queue tasks with a named owner and independent reviewer.
Keep backend choice and default enablement open until the evidence exists.

## J0 research brief

Compare an adaptive interpreter alone, [copy-and-patch](https://peps.python.org/pep-0744/),
LLVM ORC and Cranelift. Use [PEP 659](https://peps.python.org/pep-0659/)
as a specialization reference. Verify the interfaces available to the
pinned Blood compiler. Distinguish build-time tooling from runtime dependencies.
For each option report binding and ABI costs, license and distribution terms,
target coverage, build size, compilation latency, executable memory policy,
unwind and root map support, invalidation and maintenance. Identify what
requires an experiment. Include a no-JIT build and a fallback on restricted hosts.
Document exact versions and links. A newer CPython JIT is a performance
comparator only. No CPython runtime or libpython dependency is allowed.

## First native experiment

Select a hot basic block or loop from J1. Begin with exact integer operands,
a checked addition and a conditional branch. Exclude subclasses and bool
from the exact-int path. Guard before consuming operands. On overflow,
resume the generic arbitrary-precision operation with both original inputs.
Mutate a global or change an operand after warmup and verify fallback.
Count actual native entries, iterations, exits by reason and recompilations.
A run with zero native entries cannot qualify native execution.

Use versioned dependencies for code, namespace and type assumptions.
Invalidate on mutation before the next dependent use. Bound recompilation
after repeated misses. Keep mappings from native PCs to logical instructions
and live values at every exit, call and safepoint. Preserve handler state,
traceback locations and pending exceptions. Never replay a committed store
or call. Initially exit before callbacks, tracing, yield and unsupported
operations. Require M4 lifetime guarantees before optimizing object access
and M6 synchronization guarantees before concurrent use.

Separate code generation from installation. Never leave writable executable
pages. Check platform permissions and instruction-cache synchronization
before entry. Bound code and metadata bytes, stop new entries on invalidation,
and reclaim only once no active frame can return into the region. Exercise
allocation failure, unsupported CPUs, permission denial, eviction, shutdown
and disabled compilation. Every refusal must leave the interpreter usable.

## Acceptance matrix

- Compare the same programs on pinned CPython, generic Coral, adaptive Coral
  and JIT Coral with normal and forced exits. Record tier coverage separately
  from language matches. Verify values, types, identity, stdout, stderr, status,
  mutations, callback order, exception chains, frames and trace events.
- Include cold code, stable loops, alternating types, late overflow, changing
  globals, reentrant callbacks and cache pressure. Corrupt one resume PC and
  one root map in test fixtures. Require specific failures before accepting the gate.
- Follow the [measurement protocol](performance.md). Report startup, time to
  first compilation, break-even iteration, steady throughput, p95, CPU, peak
  RSS, code bytes and retained metadata. Charge warmup and failed compilations.
  Compare to the fastest correct interpreter mode as well as CPython.
- Require repeatable benefit on prespecified workloads, all applicable semantic
  checks green and independent review of regressions above the proposed 5%
  trigger. Keep an off switch and test removal of the backend dependency.
  Any unresolved semantic divergence blocks enablement for that region.
