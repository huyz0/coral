"""Bounded, deterministic deletion reduction. Output contains no source text."""
import io
import json
from pathlib import Path
import sys
import tempfile
import tokenize

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe import NAME, ROOT, compare_issue, digest, inventory, invoke, reference, require


def signature(exe, path, raw, mode):
    try:
        encoding = tokenize.detect_encoding(io.BytesIO(raw).readline)[0]
        raw.decode(encoding)
        _, want, _ = reference(raw, mode, 0)
    except (UnicodeError, SyntaxError, ValueError, RecursionError):
        return None, 0
    if not want:
        return None, 0
    path.write_bytes(raw)
    status, wire = invoke(exe, path, "diagnostic", NAME, mode)
    require(status == "ok", status)
    got = json.loads(wire)
    diff = compare_issue(want, status, got)
    if diff == "match":
        return None, 0
    return (mode, encoding, diff, want["category"], want["msg"],
            got and got["category"], got and got["msg"]), want["lineno"]


def minimize(exe, path, raw, mode, expected, lineno):
    attempts = 0
    deletions = []

    def remove(start, stop):
        nonlocal raw, attempts
        if start >= stop or attempts >= 128:
            return False
        attempts += 1
        trial = raw[:start]+raw[stop:]
        if signature(exe, path, trial, mode)[0] != expected:
            return False
        deletions.append([start, stop])
        raw = trial
        return True

    lines = raw.splitlines(keepends=True)
    for margin in (0, 1, 3, 8):
        if remove(sum(map(len, lines[:lineno+margin])), len(raw)):
            break
    for margin in (0, 1, 3, 8):
        if remove(0, min(len(raw), sum(map(len, lines[:max(lineno-margin-1, 0)])))):
            break
    width = max(len(raw)//2, 1)
    while width and attempts < 128:
        index = 0
        while index < len(raw) and attempts < 128:
            if not remove(index, min(len(raw), index+width)):
                index += width
        width //= 2
    require(signature(exe, path, raw, mode)[0] == expected, "lost discrepancy")
    return dict(after=digest(raw), length=len(raw), attempts=attempts, deletions=deletions)


def replay(exe, path, raw, mode, data):
    sig = signature(exe, path, raw, mode)[0]
    require(sig and digest(raw) == data["before"] and digest(json.dumps(sig).encode()) == data["signature"],
            "changed reduction input")
    require((data["mode"], data["codec"], data["field"]) == sig[:3] and
            data["length"] < len(raw) and len(data["deletions"]) <= data["attempts"] <= 128,
            "changed reduction metadata")
    for start, stop in data["deletions"]:
        require(0 <= start < stop <= len(raw), "invalid deletion")
        raw = raw[:start]+raw[stop:]
    require(len(raw) == data["length"] and digest(raw) == data["after"] and
            signature(exe, path, raw, mode)[0] == sig, "changed reduced discrepancy")


if __name__ == "__main__":
    exe = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as tmp:
        path = Path(tmp) / "input.py"
        for group, key, mode, raw, _ in inventory(True):
            if group != "mutation":
                continue
            sig, lineno = signature(exe, path, raw, mode)
            if sig:
                row = dict(key=key, before=digest(raw), mode=mode, codec=sig[1], field=sig[2],
                           signature=digest(json.dumps(sig).encode()))
                row.update(minimize(exe, path, raw, mode, sig, lineno))
                print(json.dumps(row, separators=(",", ":")), flush=True)
