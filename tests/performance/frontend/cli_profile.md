# Fresh-process CLI latency and peak memory on Linux

Use a trusted checkout and three previously verified native executables.
Run `scripts/coral doctor` with CPython 3.12.16 selected, and keep each
build's `scripts/coral verify` and `scripts/coral bench` reports, revision,
compiler flags and binary SHA-256 alongside the study. The harness records
the local tool versions and binary hashes. It cannot infer how an arbitrary
supplied executable was built.

The M1 comparison uses `4ffc7a6` as base, the candidate as release and
`30ae4fb` as historical. Set `BASE`, `RELEASE`, and `HISTORICAL` to absolute
paths to those binaries. Run from the repository root. Choose a **new**
result directory each time.

```sh
study=tests/performance/frontend/cli_profile.py
python3 -ISB -X utf8 "$study" build/cli-smoke --smoke \
  --base "$BASE" --release "$RELEASE" --historical "$HISTORICAL"
python3 -ISB -X utf8 tests/performance/frontend/test_cli_profile.py build/cli-smoke
python3 -ISB -X utf8 "$study" build/cli-profile \
  --base "$BASE" --release "$RELEASE" --historical "$HISTORICAL"
python3 -ISB -X utf8 "$study" build/cli-profile --audit
```

The driver builds `cli_launch.c` locally using the pinned Clang 19.1.7.
Blood 0.0.25 is required. Use `--cpu N` to restrict the driver, launcher
and children to one allowed logical CPU. Use `--fresh-copies` for a
separate investigation of executable layout sensitivity. It copies the
three binaries to distinct retained files per session, checks hashes and
records file identity. This does not flush caches, fix address layout or
reserve CPUs. Record affinity, copy policy and host conditions with any
comparison. The driver never establishes host exclusivity. Keep dedicated
hardware assessment and host reservations separate.

## Fixed work and checks

The fifteen inputs preserve the M1 extended file-launch manifest in this
order. Every launch reads the relative filename `input.py` in one fixed
working directory, with stdin closed to input, both output streams captured
and `LC_ALL=C.UTF-8`, `TZ=UTC` as the environment.

* Eight cases repeat `print((2+3)*4)` for 16, 32, 64 and 128 LF lines.
  Each size also has a malformed variant ending in `print(1+)`. All three
  engines run these inputs, giving 24 launches per round.
* Five codec files use GBK, Big5-HKSCS, ISO-2022-JP, Shift JIS and UTF-8
  cookies with a comment repeating a fixed string 32,000 times before
  `print(42)`. The last two inputs contain 5,000 ASCII prints with LF or
  CRLF endings. Only base and release run these seven, giving 14 launches.

Before and after each session, the driver compares all eligible lanes
and isolated CPython against fixed expected status and stream digests.
The oracle is outside measurement. Malformed input requires status 1,
empty stdout and the full error including the absolute path. Each timed
launch checks the same outputs, monotonic timestamps, positive peak RSS,
input bytes and metadata, and the working directory contents. The helper
creates a new stats file exclusively after child exit. Failure, signal,
timeout or disagreement aborts the run. Keep partial files for diagnosis.
A missing or invalid summary disqualifies the run.

Seeds 3301, 3302 and 3303 randomize workload order and then engine order
within each workload. Each session includes three warmup rounds and
100 measured rounds, yielding 342 warmups and 11,400 measured launches.
Fresh processes run on warm host caches. Their latency includes spawn,
file I/O, parsing, execution or diagnosis, output, and exit through
`wait4`. The helper excludes its own startup, writing its counters and
checking the results from this interval. The smoke mode performs just
one 38-launch round without warmups or p95.

## Files and interpretation

* `manifest.json` freezes the input path, source hashes, expected
  `[exit, stdout_sha256, stderr_sha256]`, lanes, seeds, environment,
  affinity, driver and helper source hashes, build facts and executable
  metadata. A file identity is `[device, inode, bytes, mtime_ns, ctime_ns]`.
* `SEED.json` records the manifest digest, session binary identities
  and start/stop host observations. These include monotonic and Unix
  timestamps, platform, CPU, memory, affinity, load, cgroup settings
  and governors where available. Missing optional values appear as null.
* `SEED.jsonl` contains ordered rows
  `[round, workload, lane, counters, observed]`. Warmup rounds are
  negative. The observed triple uses the manifest's verdict format.
  Counter order is declared in `manifest.fields`. The first two fields
  are Linux CLOCK_MONOTONIC start and stop nanoseconds. Next come child
  user and system microseconds, child peak RSS in KiB, minor and major
  faults, voluntary and involuntary context switches and exit status.
  Retain zero CPU readings on short processes.
* `summary.json` binds the manifest, raw rows and session metadata with
  SHA-256. It reports each workload and lane within each session. Wall
  time is stop minus start. CPU is user plus system. Median and nearest
  rank p95 use all measured samples, so p95 is observation 95 of 100
  after sorting. Compare like workloads within each round and session.
  Use the [performance plan](../../../docs/plans/performance.md) for
  ratios, uncertainty and repeated regressions. These runs measure
  process launches only.
* `--audit` regenerates the workload, schedule and summaries and checks
  the recorded digests offline. It does not launch saved binaries or
  verify who collected the data. Keep the original archive and its
  independent checksum. Run the negative tests only against a trusted
  local result directory containing the compiled launcher.
