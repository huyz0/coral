"""Reproduce the 345 malformed-file review controls after a release build.

Run with python3 -ISB -X utf8. All inputs are fixed syntax refusals.
The VM selection exercises every previously divergent stream and quote.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import resource
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
import nul
from probe import ROOT, digest, oracle, require
from single_byte import launch

PIN = "36a2bbd3a0d4fb173eaf9611855426082f3b05a8eea2b01d8161d0c41a2ab721"


def cases():
    # The stream decoder starts with the final byte of the declaration.
    # The UTF-8 spelling with a hyphen follows the ordinary reader.
    for codec, bad in (("ascii", b"\xff"), ("cp1252", b"\x81"), ("cp1251", b"\x98"),
                       ("shift_jis", b"\x81"), ("big5", b"\xa1"),
                       ("utf8", b"\xe2\x80"), ("utf-8", b"\xff")):
        header = f"#coding:{codec}\n#".encode()
        for n in (0, 8187, 8188, 8189, 8190, 8191, 8192, 16383):
            for tail in (bad, bad+b"0", b"\n#"+bad, b"\r\n#"+bad+b"\n"):
                # CR at a chunk boundary and incomplete scalar prefixes.
                cross = n == 8188 and tail.startswith(b"\r") and codec != "utf-8"
                if tail == bad+b"0":
                    cross |= n == 8188 and codec in ("shift_jis", "big5", "utf8")
                    cross |= n == 8187 and codec == "utf8"
                yield "tail", header+b"x"*n+b"\0"+tail, cross
        for n, sep in product((1, 8192, 16384), (b"\n", b"\r", b"\r\n")):
            yield "prior", header+b"a"*n+sep+b"#"+bad+b"\0\n", n > 1 and codec != "utf-8"
    earlier = (b"x=\n", b"if :\n", b"if 1:\npass\n", b"try: pass\nx=(\n", b"1 + )\n", b"1 + (\n",
               b"pass\n  x\n", b"print(1)\n", b"'''\n", b"f'{x'\n", b"#\xff\n", b"1+\n", b"# coding:bogus\n")
    for prefix, suffix in product(earlier, (b"\0", b"\0\xff", b"#\0\n", b"foo\0\r\n")):
        yield "priority", prefix+suffix, prefix.startswith(b"f'")
    for n in (65536, 1048576, 4194304):
        yield "long", b"#coding:ascii\nprint(77)\n#\0"+b"x"*n+b"\xff\n", False
        yield "long", b"#coding:cp1252\n#"+b"x"*n+b"\0\n", False


def competitors():
    # A bare CR needs the next decoded character, even if that
    # character is split across reads. CRLF is already complete.
    for codec, lead in (("utf8", b"\xf0\x90\x80"), ("shift_jis", b"\x82"), ("big5", b"\xa4")):
        header = f"#coding:{codec}\n#".encode()
        yield header+b"foo\r\0"+lead
        for newline in (b"\r", b"\r\n"):
            yield header+b"x"*8187+b"\0"+newline+lead
    # Disambiguate an unterminated nested quote, a valid string,
    # deferred triple-quoted text and an ordinary malformed field.
    for text in ("f'{π'", "f'{x + '", "f'{x + \"abc", "f'{x!r}'", "f'{x+'''", "f'{}'"):
        yield text.encode()+b"\n#\0"


def compare(stage, raw):
    require(b"\0" in raw, "file launch must contain NUL")
    expected = launch(stage, [sys.executable, "-ISB"], raw)
    actual = launch(stage, [ROOT/"build/coral"], raw)
    require(expected[:2] == [1, ""] and actual == expected,
            (digest(raw), expected[0], actual[0], expected[2][-240:], actual[2][-240:]))
    return bytes.fromhex(expected[2]).replace(bytes(stage/"sample.py"), b"sample.py")


def main():
    oracle.reference()
    totals, selected = Counter(), Counter()
    fingerprints, tests = [], []
    old = resource.getrlimit(resource.RLIMIT_AS)
    try:
        resource.setrlimit(resource.RLIMIT_AS, (512 << 20, old[1]))
        with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
            stage = Path(folder)
            for i, (group, raw, vm) in enumerate(cases()):
                fingerprints.append((group, len(raw), digest(raw)))
                err = compare(stage, raw)
                totals[group] += 1
                if vm:
                    tests.append(nul.file_test([(raw, err)], i))
                    selected[group] += 1
            extra = [(raw, compare(stage, raw)) for raw in competitors()]
            require(len(extra) == len({raw for raw, _ in extra}) == 15, "competitor drift")
            for i in range(0, len(extra), 3):
                tests.append(nul.file_test(extra[i:i+3], len(fingerprints)+i))
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old)
    require(digest(str(fingerprints).encode()) == PIN and len(set(fingerprints)) == 345, "file drift")
    require(totals == dict(tail=224, prior=63, priority=52, long=6), totals)
    require(selected == dict(tail=10, prior=36, priority=4), selected)
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        engine.run_vm(Path(folder), "namespace coral\n" + "\n".join(tests), len(tests))
    print(json.dumps(dict(files=totals, vm=selected, extra_files_and_vm=len(extra), release_mib=512)))


if __name__ == "__main__":
    main()
