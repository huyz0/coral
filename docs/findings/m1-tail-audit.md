# M1 file launch tail investigation

The [resident data change](m1-resident-data.md) shipped in `265167f`.
This follow-up changes measurement only. The previous shared-host run
still counts. Its eight historical cases showed 8.33–17.03% more p95
peak RSS across 24 comparisons with `30ae4fb`. The repeat changed
both CPU affinity and executable files, so it could not isolate either
factor. In particular, pooled bad-128 p95 grew from 2,084 to 2,116 KiB
even as the gap narrowed. The historical binary grew from 1,920 to
2,088 KiB on that measure.

## Separating the two factors

We randomized the same eight inputs, affinity (inherited or CPU 2),
executable (original or a byte-identical copy per session) and version
within each round. Seeds 881–883 each used three warmup rounds and 100
measured rounds. All 19,200 measured launches matched the frozen status
and stream digests. Each entry below gives the range across 24 ratios
of release to historical nearest-rank p95 peak RSS.

| Affinity | Original | Copy |
| --- | ---: | ---: |
| Inherited | 0.963–1.000 | 1.013–1.019 |
| CPU 2 | 0.946–1.007 | 1.013–1.015 |

The earlier increase did not reproduce. Two p95 wall time comparisons
exceeded 1.05 in all three sessions, dense-128 on inherited originals
and bad-64 on pinned copies. We repeated both across all four conditions
with seeds 884–886, three warmups and 500 measurements per session
(24,000 measured launches). Neither crossed that screen again. Individual
session ratios still ranged from 0.844 to 1.186.

Separately, 5,760 Linux smaps snapshots sampled processes with output
blocked on a full pipe. On unpinned dense-16 the release original had
median RSS of 1,628 KiB versus 1,808 for each of three copies. Read-only
executable mappings accounted for 244 versus 428 KiB, with executable
code at 640 KiB in both. These snapshots illustrate sensitivity to file
identity and cache state. They neither measure peak memory nor establish
the cause of the historical change. No timing or output parity credit
comes from these probes.

## Scope

Four additional programs using assignment, a function, list indexing
and a loop each printed 42 in isolated CPython 3.12.16. Coral refused
all four with EvalError. No speed ratio applies to those programs.

## Full schedule

The [new harness](../../tests/performance/frontend/cli_profile.md) ran
the 15-input schedule three times. Each series passed the offline audit,
five controls and all 342 warmups and 11,400 measured launches.
The first series started on clean `829ef01`. The pinned series and
the repeat recorded a dirty checkout at the same revision during
documentation edits. Independent review verified identical driver,
launcher source and executable hashes across all three. CPython
checked behavior outside measurement. Base is `4ffc7a6` and historical
is `30ae4fb`. These are ranges of p95 peak RSS ratios across 45 and
24 workload-session pairs respectively.

| Series | Release / base | Release / historical |
| --- | ---: | ---: |
| Inherited originals | 0.723–0.933 | 0.962–1.007 |
| CPU 2 and per-session copies | 0.706–0.906 | 1.007–1.016 |
| Inherited originals repeated | 0.716–0.933 | 0.948–1.007 |

No median wall time, median CPU, median RSS or p95 RSS ratio crossed
1.05 in all three sessions of a series for one workload. CRLF p95 time
against base was 1.028, 1.164 and 0.935 in the first series. These are
all wall p95 flags, with exploratory 95% percentile intervals for the
geometric mean of session ratios from 2,000 paired round resamples
within sessions (seed 131).

| Series | Workload | Comparator | Session ratios | Interval |
| --- | --- | --- | --- | --- |
| First | dense-64 | base | 1.510, 1.057, 1.116 | 1.013–1.665 |
| First | bad-16 | historical | 1.533, 1.072, 1.052 | 0.812–1.460 |
| Repeat | dense-128 | base | 1.268, 1.070, 1.216 | 0.843–1.552 |
| Repeat | dense-128 | historical | 1.160, 1.111, 1.252 | 0.856–1.531 |

The pinned series had no flags. Dense-128 recurred across experiments,
but missed the screen on the larger repeat and the first full series.
All four intervals include 1.05. Retain these cases for a
[dedicated repeat](../plans/performance.md#m1-dedicated-host-repeat).
The shared cgroup allowed CPUs 0–4 with a four-CPU quota and no exclusive
CPU set. Neither tail latency nor RSS is qualified. The evidence does
not justify another runtime change.

Two scale replays retained 30 comparable and five unsupported cases
out of 35. The deliberate mutation invalidated the entire result.
