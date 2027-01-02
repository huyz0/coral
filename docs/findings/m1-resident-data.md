# M1 follow-up on CLI startup and resident memory

The [final comparison](#final-comparison) supersedes the first trial below.

## First trial
Compare merged M1 `4ffc7a6` with `08cb516` on the [exit audit](m1-exit.md)
inputs. The candidate used about 3.5% less time across the eight CLI
workloads and 420–560 KiB less median peak RSS. This comparison uses
the measured pair ratios below. It does not establish general interpreter
throughput. Dedicated-host tail latency and memory qualification remain open.

## Changes and checks

* The fourteen East Asian source tables share one literal. Each of
  374,156 cells uses three printable six-bit digits instead of six hex
  digits. The generator rejects scalar values overlapping the reserved
  pair range, surrogates and overflowing pair indices. The lookup restores
  the existing pair sentinel. Ranges and pair contents keep six digits.
  Repeat the [generator comparison](m1-codecs.md) and run
  `scripts/coral qualify`. The test independently decodes the literal,
  checks every offset and compares all cells including holes and
  1,587,600 GB18030 pointers against the pinned oracle.
* Source indexing uses the leading byte of validated UTF-8 to get width.
  Without CR, it skips both replacement passes. For files, the length
  change measures the CRLF count. Lone CR still triggers physical line
  handling. The restricted print parser reuses a literal for an exact
  spelling. Other names still undergo NFKC. Check both source and parser
  tests with the VM and native engines.
* Blood 0.0.25 and Clang 19.1.7 produced both releases. The CLI build
  changes from `--release` to `--release --opt s`. Adapter flags stay
  unchanged. The CLI shrank from 5,024,152 to 3,586,456 bytes. GNU size
  reported 5,016,653 versus 3,571,494 bytes of text and read-only data.
  Embedded data size and resident memory are distinct measurements.

Size optimization alone raised concerns on large files in an initial
screen. A four-digit table with an overflow lookup also cost CPU on
some inputs. The next trial combined direct three-digit lookup and
source indexing with `--opt 2`. It saved 368–388 KiB median peak RSS,
but its baseline/candidate time ratio of 0.997 [0.982, 1.013] was
inconclusive. Rechecking the smaller build after the source changes
motivated retaining it and removing the repeated callee and CRLF work.

Independent review reconstructed every old cell including 104 pair
references and checked 180,493 source positions on 288 inputs plus
160 malformed refusals. The final CLI preserved all 140 original outcomes
and 502 fresh name and line-ending observations. Keep the 12 existing
execution or depth refusals and two existing missing-parentheses hint
differences in the original set. The fresh set includes 278 exact
observations, including all 72 encoded inputs, and 224 unchanged runtime
refusals. No new compatibility credit follows from unchanged refusals.

## Shared-host measurements

Linux 6.18.64, AMD EPYC 9V74, logical CPUs 0–4, glibc 2.41.
The [protocol](../plans/performance.md) smoke gate and paired study
measure fresh processes with warm caches. Three sessions used seeds
1201 through 1203, randomized workload and engine order, three warmups
and 100 measured rounds each. All 16 inputs passed preflight and all
15,600 measured requests matched status and stream digests. No exclusions.
The launcher times spawn through exit using a monotonic clock and wait4.
Validation of bytes, output and files occurs outside the timed interval.

The adapter includes input and JSON serialization. Nest wraps x in n pairs
of parentheses, chain appends n additions of x, dense repeats
`print((2+3)*4)` on n lines and bad appends `print(1+)` to dense.
Rates divide public records or AST nodes including context and operator
nodes by median seconds. Times are median/p95 milliseconds.

| Input | Records/s | Nodes/s | Tokens ms | Tree ms | Diagnostic ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| bad-128 | – | – | – | – | 1.538/2.926 |
| bad-16 | – | – | – | – | 1.140/2.534 |
| bad-32 | – | – | – | – | 1.141/2.724 |
| bad-64 | – | – | – | – | 1.323/2.794 |
| chain-128 | 161492 | 431180 | 1.610/3.301 | 1.197/3.023 | – |
| chain-16 | 35991 | 67773 | 1.000/2.851 | 1.003/2.234 | – |
| chain-32 | 64125 | 128319 | 1.060/2.437 | 1.029/2.275 | – |
| chain-64 | 112351 | 237355 | 1.175/2.742 | 1.095/2.638 | – |
| dense-128 | 671784 | 721415 | 2.099/5.074 | 1.953/4.921 | – |
| dense-16 | 158663 | 152225 | 1.122/2.276 | 1.163/2.693 | – |
| dense-32 | 280076 | 271434 | 1.264/2.580 | 1.300/3.478 | – |
| dense-64 | 434909 | 439873 | 1.623/3.426 | 1.603/3.820 | – |
| nest-128 | 178716 | 3732 | 1.455/2.540 | 1.072/2.106 | – |
| nest-16 | 36414 | 3909 | 0.989/2.017 | 1.023/2.129 | – |
| nest-32 | 64984 | 3931 | 1.046/2.412 | 1.018/2.077 | – |
| nest-64 | 118034 | 3696 | 1.118/2.444 | 1.082/2.074 | – |

File launches compare previous release, candidate and isolated CPython
on identical work. Ratios divide the named engine time by candidate time.
Brackets show 95% bootstrap intervals from 2,000 resamples of paired
log ratios within sessions. Each of the eight workloads has equal weight.

| Input | Base ms | Candidate ms | Oracle ms | Base ratio | Oracle ratio | Candidate CPU median ms | Median RSS KiB base / candidate / oracle |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| bad-128 | 1.314/2.862 | 1.281/2.715 | 14.937/26.136 | 1.023 [0.974, 1.077] | 11.509 [11.001, 12.040] | 1.1915 | 2372 / 1812 / 8932 |
| bad-16 | 1.099/2.448 | 1.061/2.649 | 13.073/24.080 | 1.017 [0.967, 1.072] | 11.506 [10.981, 12.011] | 0.9875 | 2236 / 1700 / 7908 |
| bad-32 | 1.159/2.552 | 1.082/2.321 | 12.929/27.346 | 1.058 [1.012, 1.106] | 11.846 [11.367, 12.386] | 1.0095 | 2236 / 1700 / 8164 |
| bad-64 | 1.167/3.289 | 1.182/2.463 | 13.906/26.907 | 1.053 [1.001, 1.105] | 12.000 [11.563, 12.474] | 1.0985 | 2236 / 1700 / 8420 |
| dense-128 | 1.294/2.988 | 1.233/2.885 | 13.887/25.330 | 1.016 [0.964, 1.070] | 10.814 [10.290, 11.334] | 1.137 | 2236 / 1780 / 8292 |
| dense-16 | 1.050/2.234 | 1.028/1.992 | 12.424/21.298 | 1.039 [0.994, 1.086] | 11.844 [11.388, 12.328] | 0.9495 | 2108 / 1684 / 7524 |
| dense-32 | 1.130/2.100 | 1.047/2.365 | 12.997/26.222 | 1.045 [0.988, 1.101] | 12.127 [11.573, 12.711] | 0.9655 | 2104 / 1652 / 7652 |
| dense-64 | 1.154/3.387 | 1.154/2.712 | 13.034/24.467 | 1.044 [0.981, 1.112] | 10.873 [10.307, 11.388] | 1.0405 | 2104 / 1684 / 7908 |

Base geometric mean 1.037 [1.018, 1.056].
Oracle geometric mean 11.556 [11.360, 11.750].

## Investigation beyond the aggregate

No original CLI workload crossed the 5% regression threshold in all
three sessions against merged M1. Individual p95 times rose for bad-16
and dense-32. Both 35-case scale runs kept 30 comparable and five
unsupported cases. One deliberate mutation invalidated its whole run.

In the following investigations ratios divide the candidate by the
reference. Lower values favor the candidate. For a separate comparison with `30ae4fb`, repeat the eight CLI cases
with three engines (old, merged M1 and candidate). Add seven paired
workloads against merged M1. Five use a coding declaration, one comment
with 32,000 repetitions and a print of 42. The repeated strings are
中文 for GBK, 𧉧 for Big5-HKSCS and 日本 for ISO-2022-JP, Shift JIS and
UTF-8. Two repeat a print of 42 on 5,000 lines with LF or CRLF.
Preflight expected streams with isolated CPython. Use seeds 3301–3303,
then 5501–5503 pinned to CPU 2 with fresh byte-identical executable
copies per session. Each series measured 11,400 launches after warmups.

Relative to `30ae4fb`, median peak RSS in the first series stayed
12–40 KiB higher on dense files and fell 60–72 KiB on malformed files.
The p95 RSS increases of roughly 9–17% relative to this older baseline
fell below 2% by median session ratio with pinned fresh copies. The
first series also flagged p95 RSS on GBK, Big5-HKSCS and ISO-2022-JP
against merged M1. All three fell in the pinned repeats. Cache state,
file layout and scheduling were uncontrolled. No causal attribution
to a single factor is warranted.

Across the five encoded workloads the median of session median time
ratios ranged from 0.832 to 0.904 against merged M1. The LF and CRLF
ratios were 1.008 and 1.042. CRLF p95 ratios of 1.823, 1.297 and 1.112
triggered investigation. The pinned repeats gave a median p95 ratio
of 1.223 (2.076, 0.869 and 1.223) and a median time ratio of 1.065.
Keep large CRLF workloads under observation.

Pinned trials against `30ae4fb` flagged bad-32 and bad-64 p95 and
bad-128 median time and CPU. Another three sessions with 500 measured
pairs per workload and three warmups on CPU 2, using the original
executables, did not sustain those timing thresholds. Bad-128 median time ratios were 0.964, 1.004 and 0.991.
Bad-64 p95 time remained higher in two sessions. In this 500-pair
repeat, p95 RSS exceeded the historical baseline in all three sessions
by 8.3–13.0% across the three malformed workloads. Preserve that
regression alongside the fresh-copy results. Keep these historical
comparisons separate from the release-to-release results.

## Final comparison

Implementation `89b4ff7` includes `e118e3c`. After successful UTF-8
validation, the source reader can bulk-copy decoded bytes if there was
no BOM. For sources without a per-scalar offset map, ASCII runs advance
all byte offsets equally. Each run stops at a newline, a non-ASCII byte
or the next 64-column checkpoint. The old path handles those boundaries.
Independent review compared 584,629 positions in 828 source maps, retained
160 malformed refusals and found no change to the 642 CLI outcomes above.

The final CLI was 3,586,456 bytes, down 28.6% against merged M1. GNU size
reported 3,572,059 bytes of text and read-only data. Repeating the original
15,600 measured launches with the same manifest and expected outputs gave
a previous-release/candidate ratio of 1.025 [1.011, 1.041] and a
CPython/candidate ratio of 11.165 [11.010, 11.326]. The latter covers
only the eight startup-inclusive CLI cases. Median peak RSS savings were
356–484 KiB against merged M1. No CLI timing, CPU or RSS regression
exceeded 5% for all three sessions on the original cases.

| Input | Base ms | Candidate ms | Oracle ms | Base ratio | Oracle ratio | Candidate CPU median ms | Median RSS KiB base / candidate / oracle |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| bad-128 | 1.305/2.742 | 1.221/2.870 | 14.585/25.437 | 1.058 [1.012, 1.113] | 11.365 [10.876, 11.869] | 1.15 | 2300 / 1822 / 8932 |
| bad-16 | 1.092/2.578 | 1.068/2.697 | 12.490/24.066 | 1.018 [0.970, 1.070] | 11.306 [10.848, 11.774] | 0.979 | 2164 / 1684 / 7908 |
| bad-32 | 1.151/2.544 | 1.100/1.891 | 12.928/21.574 | 1.058 [1.013, 1.103] | 11.508 [11.061, 11.971] | 1.024 | 2164 / 1686 / 8164 |
| bad-64 | 1.178/2.862 | 1.117/2.442 | 13.177/22.870 | 1.048 [1.005, 1.093] | 11.495 [11.031, 11.990] | 1.026 | 2164 / 1680 / 8420 |
| dense-128 | 1.259/2.670 | 1.254/2.941 | 13.560/22.600 | 0.977 [0.935, 1.019] | 10.287 [9.887, 10.708] | 1.173 | 2168 / 1800 / 8292 |
| dense-16 | 1.070/2.342 | 1.036/2.351 | 12.022/20.343 | 1.017 [0.973, 1.059] | 11.314 [10.847, 11.803] | 0.947 | 2040 / 1684 / 7524 |
| dense-32 | 1.081/2.317 | 1.054/2.268 | 12.234/21.204 | 1.021 [0.974, 1.071] | 11.232 [10.774, 11.689] | 0.969 | 2060 / 1652 / 7652 |
| dense-64 | 1.133/2.094 | 1.091/2.449 | 12.276/21.671 | 1.009 [0.966, 1.050] | 10.865 [10.404, 11.320] | 1.021 | 2032 / 1652 / 7908 |

The supplemental comparisons below use candidate/reference ratios.
A three-way comparison with seeds 6601–6603 measured 13,500 launches
across all 15 CLI workloads. Relative to the first trial, the median
of session median times was 0.943 for the large LF file and 0.918 for
CRLF. The Shift JIS ratio was 1.051 against that trial but 0.948 against
merged M1. The two trials did not improve every case equally.

Repeat the supplemental series with seeds 3301–3303, then 7701–7703
on CPU 2 with fresh copies, 11,400 launches each. Against merged M1,
the five encoded files had median time ratios of 0.808–0.961 in the
first series and 0.820–0.935 pinned. The large CRLF median time ratio
was 1.003 and its p95 ratios of 1.064, 1.130 and 1.254 still triggered
investigation. The corresponding pinned median ratios were 0.982 for
time and 0.865 for p95. The unpinned GBK, Big5-HKSCS and ISO-2022-JP
p95 RSS increases also did not recur on fresh copies.

Against the older `30ae4fb`, pooled median RSS stayed 8–64 KiB higher
on dense files and fell 56–84 KiB on malformed files. The first series
still triggered p95 RSS investigation on all eight historical cases.
The pinned median session ratios were 1.013–1.015. Retain the
dedicated-host requirement for p95 and RSS. The shared-host results do
not establish that tail regressions have been eliminated.
