# Performance from the first slice

**Proposed release targets, not results.** For every supported platform aim for at least **2×** CPython steady-state throughput by geometric mean over a fixed representative suite, **2×** faster fresh-process startup and **≤1×** peak resident memory on comparable workloads. Target no individual repeatable slowdown, including p95 latency. Ratify these budgets after the first reproducible complete baseline. Keep misses visible even if the aggregate improves. Only semantic equivalents enter a speed comparison.

## Available now

Run `scripts/coral verify` then `scripts/coral bench`. Keep the raw report from `build/reports/bench.json` with the revision and machine details. This is a smoke measurement including process startup, pipes and printing. It cannot isolate interpreter speed. CPython runs with `-I`. Coral lacks much of the startup work of a complete interpreter. Treat startup figures as provisional until functionality matches.

One exploratory Linux x86-64 run on the M0 source with Blood 0.0.25 and Clang 19.1.7 produced these wall-clock medians after one warmup pair and ten alternating timed pairs. Each invocation starts a fresh process with warm host caches.

| Input | CPython 3.12.16 | Coral release |
|---|---:|---:|
| `print(0)` | 10.150 ms | 1.090 ms |
| 100 arithmetic prints | 12.138 ms | 1.014 ms |

The longer Coral sample appearing quicker illustrates the limits of tiny workloads. No speed gate, CPU or memory conclusion follows. These timings predate full compatibility.

## Proposed measurement protocol

1. Freeze the workload manifest, classes, weights, scaling factors, seed, source bytes and expected results before timing. Include held-out real applications once supported. Report attempted, comparable, unsupported, failed and skipped counts. Never silently remove a slow case.
2. Record CPU, RAM, OS, kernel, microcode, power mode, core affinity, limits, background load, compiler options, allocator, runtime build flags, dependency versions, binary hashes and source revision. Compare optimized release binaries on the same host, document CPython PGO/LTO status, and run production defaults separately from isolated diagnostics.
3. Give both programs identical input, output sinks, I/O boundaries, environment, locale, hash seed policy and work. Verify stdout, stderr, status, resulting files and a workload-specific checksum outside the timed region. Measure compilation and warmup separately. For end-to-end latency include startup through exit, imports, compilation and any specialization costs. Never compare an internal Blood function with a Python subprocess as a speedup.
4. Separate cold machine or fresh image, fresh process on warm caches and steady state in one process. For the last, perform equivalent warmup iterations, retain the warmup curve, batch enough work for at least 200 ms and consume the result. Never clear shared host caches. Report first request and break-even iteration for adaptive features.
5. Randomize pair order with a recorded seed across at least 30 independent process pairs per workload and repeat on three sessions. Use at least 100 independent samples for tail estimates and label sparse tails exploratory. Keep failures and raw observations. Record monotonic wall time, process user + system CPU, peak RSS, post-GC retained bytes and allocation counts where instrumented. Separate instrumentation runs from headline timings.
6. Compute paired time ratios CPython / Coral for equal work, median and p95 latency per engine, per-workload geometric means and a geometric mean across prespecified workloads. Bootstrap a 95% interval over independent pairs stratified by session. Report per-platform results. If the interval crosses the target, leave it inconclusive. Do not average cold, steady and memory results.
7. Compare candidate to the previous good Coral revision as well. Proposed regression trigger is >5% worse latency, CPU or peak RSS sustained beyond noise on repeat runs. Pause the optimization, reproduce and profile. Require independent review for a correctness repair with an unavoidable cost. Keep the fix, quantify the debt and reopen optimization work. Reject any fast path that changes observable behavior.

## Experiment sequence

| Area | Workload and metric | First experiment and failure control |
|---|---|---|
| M0 | CLI wall time and process CPU across input sizes | Separate launch from output volume. Change one expected byte to prove timing is rejected. |
| M1 | Tokens/s, AST nodes/s, peak bytes, malformed input scaling | Offset spans versus copies and selective parser memoization. Double nesting and chain lengths, check locations and limits. |
| M2 | Arithmetic loops, mixed numeric values, dispatch CPU | Compare compact instructions and tagged small integers with generic dispatch. Force overflow, bool mixing and subclass fallback. |
| M3 | Calls/s, generator resume latency, frame allocation | Reuse frames only when unobservable. Retain a traceback, enable tracing and reenter through a callback. |
| M4 | Attribute calls, dictionary churn, p95 collection pauses | Guard lookup caches by type changes and descriptor state. Mutate a base class, change an instance and resurrect a cycle. |
| M5 | Startup, imports, application wall time, RSS | Compare module caching and lazy allocation. Invalidate paths and check side-effect order after failed import. |
| [M5 Blood ports](m5.md) | Cold import, first call, throughput, native hit rate, binary size and RSS | Profile applications first. Compare CPython, generic Coral, forced Blood and automatic selection. Force misses and a callback failure. |
| M6 | Extension calls/s, thread scaling, cancellation tails | Batch boundary work only if callbacks, ownership, signal delivery and exception timing remain equivalent. |
| [MJ](jit.md) | Compile time, break-even, steady throughput, code cache and peak RSS | Compare generic, adaptive and compiled modes. Force overflow, invalidation and eviction. Verify native entry counts and exact recovery. |
| M7 | Whole programs, long-running throughput, memory slope | Compare default, generic and specialized execution, then reproduce on a second machine with unseen inputs. |

Use [PEP 659](https://peps.python.org/pep-0659/) to design guarded specialization experiments. Count hits, misses, transitions, code size and deoptimizations. Keep a generic path and compare both against CPython on identical tests. Make guards fail deliberately and verify resume position, stack, side effects, exceptions and tracing. Explore superinstructions, profile-guided builds or JIT compilation only after profiles demonstrate a bottleneck. Charge compilation, code cache memory and fallback costs to the relevant workload. Record abandoned experiments in findings to prevent future agents repeating them.

## M1 dedicated-host repeat

Use the [Linux CLI profile protocol](../../tests/performance/frontend/cli_profile.md)
with the [tail investigation](../findings/m1-tail-audit.md) as the
shared-host reference. Reserve an exclusive machine and record the
reservation, topology, frequency policy and competing processes with
the metadata above. Verify each binary against its own release reports.
Preserve the original files and run the default schedule first. Repeat
in new output directories with CPU affinity alone, fresh copies alone,
and both. Choose one available physical core in advance and keep its
SMT sibling idle. Retain every session, including failed attempts,
and audit each completed directory. Report the four conditions
separately. Compare release to base on all 15 inputs and to historical
on the eight common inputs. For each metric, resample matched rounds
within session and recompute the quantile ratio before combining
sessions. Investigate repeated increases above 5% and retain inconclusive
intervals. Pinning a process on a shared host cannot certify this gate.
