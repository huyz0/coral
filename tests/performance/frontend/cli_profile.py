"""Linux CLI launch study on trusted binaries. See cli_profile.md."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import platform
import random
import re
import shutil
import signal
from statistics import median
import subprocess
import sys
import sysconfig
import time

ROOT = Path(__file__).resolve().parents[3]
LAUNCHER = Path(__file__).with_name("cli_launch.c")
ENV = {"LC_ALL": "C.UTF-8", "TZ": "UTC"}
LANES = ("base", "release", "historical")
SEEDS = (3301, 3302, 3303)
FIELDS = ("start_ns", "stop_ns", "user_us", "system_us", "peak_kib", "minor_faults",
          "major_faults", "voluntary_switches", "involuntary_switches", "status")


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, allow_nan=False) + "\n").encode()


def write(path, data):
    with path.open("xb") as f:
        f.write(canonical(data))


def read(path):
    data = path.read_bytes()
    value = json.loads(data)
    require(canonical(value) == data, f"noncanonical JSON {path}")
    return value


def inputs():
    for n in (16, 32, 64, 128):
        dense = b"print((2+3)*4)\n" * n
        yield f"dense-{n}", dense
        yield f"bad-{n}", dense + b"print(1+)\n"
    for codec, chars in (("gbk", "中文"), ("big5hkscs", "𧉧"), ("iso2022_jp", "日本"),
                         ("shift_jis", "日本"), ("utf-8", "日本")):
        yield codec, ("# coding: "+codec+"\n# "+chars*32000+"\nprint(42)\n").encode(codec)
    yield "ascii", b"print(42)\n"*5000
    yield "crlf", b"print(42)\r\n"*5000


def verdict(code, out, err):
    return [code, digest(out), digest(err)]


def workload(path):
    work = {}
    for name, raw in inputs():
        lines = raw.count(b"\n")
        if name.startswith("bad-"):
            error = (f'  File "{path}", line {lines}\n'
                     '    print(1+)\n            ^\nSyntaxError: invalid syntax\n')
            expected = verdict(1, b"", error.encode())
        else:
            output = b"20\n"*lines if name.startswith("dense-") else b"42\n" * (
                5000 if name in ("ascii", "crlf") else 1)
            expected = verdict(0, output, b"")
        lanes = LANES if name.startswith(("dense-", "bad-")) else LANES[:2]
        work[name] = [digest(raw), expected, list(lanes)]
    require(len(work) == 15 and sum(len(x[2]) for x in work.values()) == 38, "workload drift")
    selection = {k: [v[0], v[2]] for k, v in work.items()}
    require(digest(json.dumps(selection, sort_keys=True).encode()) ==
            "4a80004947770f8209d34af130af2ef6f3993131506c9cb291a89f586ee77844",
            "input bytes or lanes changed")
    return work


def schedule(seed, rounds, warmups):
    # Seeded sample order depends on generator order, never sorted JSON keys.
    rng = random.Random(seed)
    work = workload("input.py")
    for i in range(-warmups, rounds):
        for name in rng.sample(list(work), len(work)):
            lanes = work[name][2]
            for lane in rng.sample(lanes, len(lanes)):
                yield i, name, lane


def metadata(path):
    st = path.stat()
    return [st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns]


def optional(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def host():
    affinity = sorted(os.sched_getaffinity(0))
    cpu = Path("/proc/cpuinfo").read_text().split("\n\n")[0]
    facts = {k.strip(): v.strip() for k, v in re.findall(r"^([^:\n]+):(.*)$", cpu, re.M)
             if k.strip() in ("model name", "microcode", "vendor_id", "cpu family", "stepping")}
    paths = ("/sys/fs/cgroup/cpu.max", "/sys/fs/cgroup/memory.max",
             "/sys/fs/cgroup/cpuset.cpus.effective", "/proc/sys/kernel/randomize_va_space",
             "/sys/kernel/mm/transparent_hugepage/enabled")
    return dict(unix_ns=time.time_ns(), monotonic_ns=time.monotonic_ns(),
                platform=platform.platform(), cpu=facts, affinity=affinity, load=os.getloadavg(),
                memory=Path("/proc/meminfo").read_text().splitlines()[0],
                limits={k: optional(k) for k in paths}, cpu_stat=optional("/sys/fs/cgroup/cpu.stat"),
                governor={str(i): optional(f"/sys/devices/system/cpu/cpu{i}/cpufreq/scaling_governor")
                          for i in affinity})


def output(*args, env=None):
    return subprocess.check_output(args, cwd=ROOT, env=env, text=True, timeout=30).strip()


def build_helper(target):
    # Same pinned compiler path as scripts/build.sh, or the installed
    # compiler when a local toolchain is unavailable.
    env = os.environ.copy()
    usr = ROOT/".toolchain/clang/usr"
    llvm = usr/"lib/llvm-19"
    clang = llvm/"bin/clang"
    if clang.is_file():
        env["LD_LIBRARY_PATH"] = os.pathsep.join(filter(None, [
            str(usr/"lib/x86_64-linux-gnu"), str(llvm/"lib"), env.get("LD_LIBRARY_PATH")]))
    else:
        clang = env.get("BLOOD_CC", "clang")
    version = output(clang, "--version", env=env).splitlines()[0]
    blood = output(".toolchain/blood", "--version")
    require(re.search(r"clang version 19\.1\.7\b", version) and blood.startswith("blood 0.0.25 "),
            "need Clang 19.1.7 and Blood 0.0.25")
    flags = ["-std=c11", "-Wall", "-Wextra", "-Werror", "-O2"]
    output(clang, *flags, LAUNCHER, "-o", target, env=env)
    return dict(clang=version, blood=blood, helper_flags=flags,
                python=sys.version, python_build=sysconfig.get_config_var("CONFIG_ARGS"),
                revision=output("git", "rev-parse", "HEAD"),
                dirty=bool(output("git", "status", "--porcelain", "--untracked-files=no")),
                driver_sha256=digest(Path(__file__).read_bytes()),
                launcher_sha256=digest(LAUNCHER.read_bytes()))


def checked_run(args, directory, source, stamp, measured):
    stats = directory/"stats"
    path = directory/"input.py"
    require(not stats.exists() and not stats.is_symlink(), "stale stats")
    before = time.monotonic_ns()
    with subprocess.Popen(args, cwd=directory, env=ENV, start_new_session=True,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE) as child:
        try:
            out, err = child.communicate(timeout=15)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            os.killpg(child.pid, signal.SIGKILL)
            child.wait()
            raise
    after = time.monotonic_ns()
    require(not path.is_symlink() and metadata(path) == stamp and path.read_bytes() == source,
            "changed input")
    names = set(os.listdir(directory))
    require(names == ({"input.py", "stats"} if measured else {"input.py"}), "file side effect")
    if not measured:
        return verdict(child.returncode, out, err)
    require(child.returncode == 0 and stats.is_file() and not stats.is_symlink(),
            f"launcher failed {child.returncode}")
    values = list(map(int, stats.read_bytes().split()))
    stats.unlink()
    require(len(values) == len(FIELDS) and before <= values[0] < values[1] <= after,
            "bad launcher clock or field count")
    return values, verdict(values[-1], out, err)


def validate(values, streams, expected, previous):
    require(len(values) == len(FIELDS) and all(type(v) is int and v >= 0 for v in values),
            "invalid counters")
    start, stop, user, system, peak = values[:5]
    require(0 < start < stop and previous <= start and peak > 0, "invalid timestamp or peak RSS")
    require(canonical(streams) == canonical(expected) and values[-1] == expected[0],
            "wrong exit status or output")
    # Linux can report zero CPU for short-lived processes. Keep every sample.
    return [stop-start, user+system, peak, *values[5:-1]]


def preflight(directory, programs, work):
    path = directory/"input.py"
    for name, raw in inputs():
        path.write_bytes(raw)
        stamp = metadata(path)
        _, expected, lanes = work[name]
        for cmd in [[sys.executable, "-I"], *([programs[k]] for k in lanes)]:
            result = checked_run([*cmd, path.name], directory, raw, stamp, False)
            require(result == expected, (name, cmd, result, expected))


def file_info(programs):
    return {k: dict(path=str(p), stat=metadata(p), sha256=digest(p.read_bytes()))
            for k, p in programs.items()}


def record(folder, manifest, programs, helper, seed):
    if manifest["fresh_copies"]:
        copies = folder/f"copies-{seed}"
        copies.mkdir()
        programs = {k: Path(shutil.copy(p, copies/k)) for k, p in programs.items()}
    directory = folder/"work"
    path = directory/"input.py"
    info = file_info(programs)
    for k, item in info.items():
        require(item["sha256"] == manifest["binaries"][k]["sha256"], "binary drift")
    work = manifest["work"]
    preflight(directory, programs, work)
    raw = dict(inputs())
    session = dict(seed=seed, programs=info, start=host(),
                   manifest_sha256=digest(canonical(manifest)))
    previous = session["start"]["monotonic_ns"]
    last = None
    with (folder/f"{seed}.jsonl").open("xb") as f:
        for i, name, lane in schedule(seed, manifest["rounds"], manifest["warmups"]):
            if last != (i, name):
                path.write_bytes(raw[name])
                last = (i, name)
            values, result = checked_run([helper, "stats", programs[lane], path.name], directory,
                                         raw[name], metadata(path), True)
            validate(values, result, work[name][1], previous)
            previous = values[1]
            f.write(canonical([i, name, lane, values, result]))
            f.flush()
    session["stop"] = host()
    preflight(directory, programs, work)
    require(file_info(programs) == info, "session binary changed")
    write(folder/f"{seed}.json", session)


def statistics(samples, rounds):
    require(len(samples) == rounds, "incomplete lane")
    metrics = ("wall_ns", "cpu_us", "peak_kib", *FIELDS[5:-1])
    return {key: dict(median=median(series),
                      p95=sorted(series)[math.ceil(.95*rounds)-1] if rounds >= 100 else None)
            for key, series in zip(metrics, zip(*samples, strict=True), strict=True)}


def session_summary(folder, manifest, seed, seen):
    meta = read(folder/f"{seed}.json")
    require(meta["manifest_sha256"] == digest(canonical(manifest)) and meta["seed"] == seed,
            "session identity")
    for side in ("start", "stop"):
        require(meta[side]["affinity"] == manifest["affinity"], "affinity changed")
    for lane in LANES:
        item = meta["programs"][lane]
        origin = manifest["binaries"][lane]
        if manifest["fresh_copies"]:
            identity = tuple(item["stat"][:2])
            require(identity not in seen and item["sha256"] == origin["sha256"], "copy drift")
            seen.add(identity)
        else:
            require(item == origin, "program drift")
    rounds, warmups = manifest["rounds"], manifest["warmups"]
    samples = defaultdict(list)
    rows = (folder/f"{seed}.jsonl").read_bytes()
    previous = meta["start"]["monotonic_ns"]
    require(type(previous) is int and previous > 0 and
            type(meta["stop"]["monotonic_ns"]) is int, "bad session clocks")
    for line, key in zip(rows.splitlines(keepends=True), schedule(seed, rounds, warmups), strict=True):
        row = json.loads(line)
        require(canonical(row) == line and len(row) == 5 and canonical(row[:3]) == canonical(key),
                "bad row or launch order")
        i, name, lane = key
        metrics = validate(row[3], row[4], manifest["work"][name][1], previous)
        previous = row[3][1]
        if i >= 0:
            samples[name, lane].append(metrics)
    require(previous <= meta["stop"]["monotonic_ns"] and len(samples) == 38, "incomplete session")
    results = {name: {k: statistics(samples[name, k], rounds) for k in lanes}
               for name, (_, _, lanes) in manifest["work"].items()}
    return dict(raw_sha256=digest(rows), metadata_sha256=digest(canonical(meta)),
                measured=38*rounds, warmup=38*warmups, results=results)


def parameters(smoke):
    return dict(rounds=1, warmups=0, seeds=[SEEDS[0]]) if smoke else dict(
        rounds=100, warmups=3, seeds=list(SEEDS))


def summarize(folder):
    manifest = read(folder/"manifest.json")
    for k, v in parameters(manifest["smoke"]).items():
        require(canonical(manifest[k]) == canonical(v), "study count or seed drift")
    require(manifest["env"] == ENV and manifest["fields"] == list(FIELDS), "schema drift")
    require(canonical(manifest["work"]) == canonical(workload(manifest["input"])), "workload drift")
    require(set(manifest["binaries"]) == {*LANES, "oracle", "helper"}, "incomplete programs")
    seen = {tuple(item["stat"][:2]) for item in manifest["binaries"].values()}
    sessions = {}
    last = 0
    for seed in manifest["seeds"]:
        sessions[str(seed)] = session_summary(folder, manifest, seed, seen)
        timing = read(folder/f"{seed}.json")
        require(last < timing["start"]["monotonic_ns"], "sessions overlap")
        last = timing["stop"]["monotonic_ns"]
    return dict(manifest_sha256=digest(canonical(manifest)), sessions=sessions,
                host_exclusivity="unverified", smoke=manifest["smoke"])


def audit(folder):
    require((folder/"summary.json").read_bytes() == canonical(summarize(folder)), "summary drift")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="new result directory, or existing with --audit")
    for name in LANES:
        parser.add_argument("--"+name, type=Path, help="trusted executable")
    parser.add_argument("--cpu", type=int, help="pin launcher, children and driver to one allowed CPU")
    parser.add_argument("--fresh-copies", action="store_true", help="use new executable inodes per session")
    parser.add_argument("--smoke", action="store_true", help="one round, no p95")
    parser.add_argument("--audit", action="store_true", help="validate saved data without launching programs")
    args = parser.parse_args()
    folder = args.folder.resolve()
    require(sys.implementation.name == "cpython" and sys.version_info[:3] == (3, 12, 16),
            "need CPython 3.12.16")
    if args.audit:
        audit(folder)
        print("validated", folder)
        return
    if not all(getattr(args, name) for name in LANES):
        parser.error("provide --base, --release and --historical")
    require(sys.platform == "linux", "need Linux wait4 RSS units")
    original = sorted(os.sched_getaffinity(0))
    if args.cpu is not None:
        require(args.cpu in original, "CPU outside current affinity")
        os.sched_setaffinity(0, {args.cpu})
    programs = {name: getattr(args, name).resolve(strict=True) for name in LANES}
    for p in programs.values():
        require(p.is_file() and os.access(p, os.X_OK), f"not executable {p}")
    folder.mkdir(parents=True)
    helper = folder/"cli-launch"
    tools = build_helper(helper)
    files = dict(programs, helper=helper, oracle=Path(sys.executable))
    directory = folder/"work"
    directory.mkdir()
    path = directory/"input.py"
    manifest = dict(**parameters(args.smoke), tools=tools, binaries=file_info(files),
                    env=ENV, input=str(path), work=workload(path), fields=FIELDS,
                    original_affinity=original, affinity=sorted(os.sched_getaffinity(0)),
                    fresh_copies=args.fresh_copies, smoke=args.smoke)
    write(folder/"manifest.json", manifest)
    for seed in manifest["seeds"]:
        record(folder, manifest, programs, helper, seed)
        require(file_info(files) == manifest["binaries"], "changed executable")
        print(f"session {seed} complete", flush=True)
    summary = summarize(folder)
    require(summary["manifest_sha256"] == digest(canonical(manifest)), "changed manifest")
    write(folder/"summary.json", summary)
    print(folder/"summary.json")


if __name__ == "__main__":
    main()
