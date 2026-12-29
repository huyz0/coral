---
name: coral-performance
description: Benchmark or optimize Coral and qualify speed claims against pinned CPython.
---

# Performance work

1. Read the [performance plan](../../../docs/plans/performance.md). Define the user-visible workload, pass conditions, units, environment and acceptable variance before measuring. Reproduce correct output on both engines first.
2. Run `scripts/coral verify`, then `scripts/coral bench --report build/reports/baseline.json` on the base revision. Repeat on the candidate with a new report name. Run alone on the same machine with identical inputs. Keep cold start, warm throughput and memory separate. Use a dedicated benchmark if the tiny CLI samples miss the changed path.
3. Profile the bottleneck and test a single change. Include small and adversarial inputs. Preserve generic behavior, error timing and fallback paths. Rerun correctness and measurements. Inspect raw samples and report noise or inconclusive results explicitly.
4. Record revisions, compiler flags, warmups, repetitions, medians, spread, input hashes, paired ratios with direction and limitations in [findings](../../../docs/templates.md). A faster CLI start cannot establish faster interpretation. Any correctness regression blocks acceptance.
