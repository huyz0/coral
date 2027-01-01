"""Reproduce three file-only diagnostics studies and clipped scalar boundaries."""
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
import nul
from nul_stream import ROOT, compare, digest, oracle, require


def declaration():
    codecs = (("1252", b"\x90"), ("cp1251", b"\x98"), ("us-ascii", b"\xa6"),
              ("utf8", b"\xf0\x9f\x92"), ("big5", b"\xa1"), ("shift_jis", b"\x82"))
    for (name, bad), n in product(codecs, (8185, 8186, 8187, 8188, 8190, 16379, 24572)):
        head = f"# hi\r\n# coding:{name}\r\n#".encode() + b"y"*n
        for tail in (b"\0\r#"+bad+b"0", b"\0\r\n#"+bad+b"0", bad+b"\0", b"\0"+bad+b"0", b"\n#"+bad+b"\0"):
            yield head + tail
    prefixes = ("f'{x!}'", "f'{w'", "f'{:=}'", "f'{q!z}'", "f'{x' + c", "g(]", "try: y", "if x:\npass")
    for prefix, tail in product(prefixes, (b"\n#\0", b"\r\n#\0\n", b"\nprint(5)\n\0")):
        yield prefix.encode() + tail


def carriage():
    codecs = (("ascii", b"\xff"), ("utf8", b"\xef\xa0"), ("cp1252", b"\x8d"),
              ("big5", b"\xa1"), ("shift_jis", b"\x82"))
    lengths = (8179, 8185, 8186, 8187, 8188, 8189, 16377, 24569)
    for (name, bad), n, sep in product(codecs, lengths, ("\n", "\r\n", "\r")):
        head = f"#coding:{name}{sep}#".encode() + b"t"*n
        for tail in (b"\0\r\n#"+bad+b"9", bad+b"\0", b"\0"+bad+b"!", b"\r#"+bad+b"\0\n"):
            yield head + tail
    prefixes = ('f"{d"', 'f"{s=!"', 'f"{}"', 'f"{j!z}"', 'print(2)\nq = )', 'try: pass\n(', 'if x:\n y', 'x = 1+')
    for prefix, tail in product(prefixes, (b"\r\0", b"\n#\0", b"\n\n\0", b"\n# bad\0\xff")):
        yield prefix.encode() + tail


def boundary():
    codecs = (("utf8", b"\xe2\x80", b"\xe2"), ("ascii", b"\x80", b"\xff"),
              ("shift_jis", b"\x82", b"\x81"), ("cp1252", b"\x8d", b"\x81"),
              ("big5", b"\xa2", b"\xa1"), ("cp1251", b"\x98", b"\x98"))
    for (name, bad, lead), n in product(codecs, (*range(8186, 8193), 16380, 16381, 16382)):
        head = f"# coding:{name}\n#".encode() + b"q"*n
        for tail in (b"\0\r#"+bad+b"\n", b"\0"+lead+b"0", b"\0\r\n#"+bad, bad+b"\0\n", b"\n#"+lead+b"\0"):
            yield head + tail
    prefixes = ("f'{q'", "f'{y!}'", "f'{}'", "f'{z=}'", "f'{z:'", "x = )", "x =", "try: pass",
                "class A:", "import a,", "if True:\n   pass", "'oops", "\tq", "1 1")
    for prefix, tail in product(prefixes, (b"\n#\0x", b"\r\n\0", b"\nprint(22)\n\0")):
        yield prefix.encode() + tail


def clipped():
    for name, scalar, bad in (("utf8", "🍎".encode(), b"\xff"), ("cp1252", b"\xe9", b"\x90"),
                              ("big5", b"\xa1\xa1", b"\xa1"), ("shift_jis", b"\x82\xa0", b"\x82")):
        for start in range(995, 1000):
            line = b"#" + b"x"*(start-1) + scalar
            yield f"#coding:{name}\n".encode() + line.ljust(8189, b"y") + b"\n#" + bad + b"\0"


STUDIES = (
    (declaration, 234, "ed962f59e9a3ad58f77e3321a61cf4fbceae18bd3c6377aa04026df7ba8d742a"),
    (carriage, 512, "151d80817307024767fdda2ddf683ac0badb3ca3dbecfe42225239ba9c985ae1"),
    (boundary, 342, "5428baaad58c66f5526832d7e5067ba51445bff3529263cf330b918b71a312cd"),
)


def main():
    oracle.reference()
    tests = []
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
        stage = Path(folder)
        for study, size, pin in STUDIES:
            files = list(study())
            require(len(files) == size and digest(json.dumps([b.hex() for b in files]).encode()) == pin, study)
            for raw in files:
                err = compare(stage, raw)
                if any(len(line) == 1003 for line in err.splitlines()):
                    tests.append(nul.file_test([(raw, err)], len(tests)))
            print(study.__name__, size, flush=True)
        for raw in clipped():
            tests.append(nul.file_test([(raw, compare(stage, raw))], len(tests)))
        require(len(tests) == 94, "VM coverage drift")
        print("clipped", 20, "VM", len(tests), flush=True)
    for start in (0, 47):
        batch = tests[start:start+47]
        with tempfile.TemporaryDirectory(dir=ROOT/"build") as folder:
            engine.run_vm(Path(folder), "namespace coral\n" + "\n".join(batch), len(batch))


if __name__ == "__main__":
    main()
