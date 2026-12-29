"""No imports of candidate modules. The freeze step only reads and hashes bytes."""
import hashlib
import itertools
import json
import os
from pathlib import Path
import sys
import sysconfig

HERE = Path(__file__).resolve().parent
STDLIB = Path(sysconfig.get_path("stdlib")).resolve()
MANIFEST = HERE / "manifest.tsv"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def mutation(path, raw):
    # Deleting punctuation often changes syntax. A deletion in a comment
    # or string can remain valid. Preserve the first two physical lines
    # of real modules when possible, including encoding declarations.
    start = sum(map(len, raw.splitlines(keepends=True)[:2]))
    choices = [i for i in range(start, len(raw)) if raw[i] in b":,=()[]{}+-*/"]
    if not choices:
        return len(raw), raw + b")"
    i = choices[int(digest(b"coral-12\0" + path.encode()), 16) % len(choices)]
    return i, raw[:i] + raw[i+1:]


def modules():
    for root, dirs, files in os.walk(STDLIB):
        folder = Path(root)
        dirs[:] = sorted(d for d in dirs if d not in ("site-packages", "dist-packages", "__pycache__"))
        for d in dirs:
            if (folder / d).is_symlink():
                raise ValueError("symlink in stdlib directory inventory")
        for name in sorted(files):
            if name.endswith(".py"):
                p = folder / name
                if not p.is_file() or p.is_symlink():
                    raise ValueError("non-regular stdlib source")
                key = p.relative_to(STDLIB).as_posix()
                yield key, p.read_bytes()


def operations():
    # M2 handoff. Calls are deliberately never executed.
    yield "unicode", "π = α + β * γ\n"
    yield "crlf", "π = (α +\r\n     β * γ)\r\n"
    yield "multiline", "x = (\n    f(α)\n    + g(β)\n)\n"
    yield "same-line", "α = f(1); β = g(2)\n"
    yield "astral", "𐐀 = (x / y) + (z % q) # λ\r\n"


def authored():
    for name, text in operations():
        yield "m2-" + name, "exec", text.encode()
    for i, text in enumerate(("return 1", "break", "def f(): nonlocal y", "def f(x,x):pass",
                              "if x:\n\tpass\n        pass", "x=1+\\ \n2", "print(01)",
                              "x if y", "try: pass\nx=(", "x=0\nif v:\npass", "if 1: pass",
                              "try: pass\nexcept* E: pass", "def f(a,/,*b,**c): pass", "class C[T]: pass",
                              "type Pair[T] = tuple[T,T]", "match x:\n case [x, *z]: pass",
                              "for i in it: break", "with f(): pass", "while False: pass",
                              "import sys", "global a", "def f():\n nonlocal a", "assert x", "del a",
                              "raise E", "yield x", "continue", "pass", "a=2", "a + b",
                              "f'{x=}'", "print(1); print(2)", "try: pass\nfinally: pass")):
        for mode in ("exec", "single", "eval"):
            yield f"root-{i}-{mode}", mode, (text+"\n").encode()
    for i, text in enumerate(("() -> T", "(int, *A, **B) -> R", "(str,) -> T", "A -> T")):
        yield f"function-{i}", "func_type", text.encode()
    for codec in ("utf-8", "utf8", "utf_8", "utf-8-sig", "ascii", "us-ascii", "latin-1",
                  "iso-8859-1", "cp1252", "shift_jis", "no-such-codec"):
        yield "codec-"+codec, "exec", ("# coding: "+codec+"\nx = 1\n").encode()
    for i, raw in enumerate((b"\xef\xbb\xbfpass\n", b"# coding: latin-1\nx = '\xe9'\n",
                             b"# coding: utf-8\nx=\xff", b"x = 1\rpass\r", b"#\xff\npass",
                             b"x = 1\0", b"y = '\\q'\n", b"x=1 is 2")):
        yield f"bytes-{i}", "exec", raw
    for i, (cookie, body, tok, tail) in enumerate(itertools.product(
            (b"", b"# coding:utf-8\n", b"# coding:utf8\n"), (b"try: pass\n", b"try:\n pass\n"),
            (b"x=(", b"x=1", "π = (".encode(), "π = 1".encode(), b"pass", b"pass # hi"),
            (b"", b"\n", b"\n#ok", b"\n#\xc2"))):
        yield f"boundary-{i}", "exec", cookie+body+tok+tail
    for i, stem in enumerate(("try: pass", "try:\n pass", "try:\n if True: pass",
                              "if True:\n try: pass\n pass", "try: pass\nelse: pass", "try: pass\nexcept",
                              "try: pass\nexcept E:", "try:\n pass\nexcept* E:\n pass", "try: pass\nfinally:",
                              "try: pass\n# ok\npass", "try: pass\nπ = (1)", "try: pass\nπ = (",
                              "try: pass\n@d", "try: pass\nprint(0)", "try: pass\nif 1: pass",
                              "try: pass\ntry: pass", "try: pass\ndef f(): pass", "try: pass\n\n\n",
                              "try: pass\n # hi\n\t# hi", "try: pass\n__debug__=2",
                              "try:\n pass\nfinally: pass", "print(5)\ntry: pass\npass", "x=",
                              "if True:\n try:\n  pass\nelse: pass", "if 1:\n try: pass\n\n#hi\nprint(0)")):
        for j, suffix in enumerate((b"#\xc3", b"#\xff", b"#\xe2\x80\n", b"#\xf0\x91\x81")):
            yield f"direct-{i}-{j}", "exec", b"# coding:utf-8\n"+stem.encode()+b"\n"+suffix


def manifest():
    items = list(modules())
    # A bounded VM stratum, selected before parsing and independent of outcomes.
    eligible = sorted((digest(name.encode()), name) for name, raw in items if 0 < len(raw) <= 4096)
    vm = {name for _, name in eligible[:24]}
    if len(vm) != 24 or len(items) != len(set(name for name, _ in items)):
        raise ValueError("incomplete inventory")
    for name, raw in items:
        pos, changed = mutation(name, raw)
        yield f"{name}\t{len(raw)}\t{digest(raw)}\t{pos}\t{digest(changed)}\t{int(name in vm)}\n"


def authored_digest():
    rows = [(name, mode, digest(raw)) for name, mode, raw in authored()]
    if not rows or len(set(name for name, _, _ in rows)) != len(rows):
        raise ValueError("empty or duplicate corpus")
    return digest(json.dumps(rows, separators=(",", ":")).encode())


if __name__ == "__main__":
    if not sys.flags.isolated or sys.version_info[:3] != (3, 12, 16):
        raise SystemExit("need isolated CPython 3.12.16")
    sys.stdout.writelines(manifest())
    print("authored", authored_digest(), file=sys.stderr)
