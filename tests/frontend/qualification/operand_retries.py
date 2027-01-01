"""Replay frozen operand and retry studies against the syntax oracle only."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe import NAME, ROOT, compare_issue, digest, invoke, oracle, reference, require
from test_parser import build_adapter


def retry():
    targets = ("f()", "g[0]", "obj.x", "a", "True", "(x,y)", "if x", "lambda x",
               "match x", "case x", "()", "*x")
    values = ("o(x y)", "f(a=1,b)", "f(**kw,a)", "y z", 'x f"{v}"', '(a f"{q}")',
              "d(x=1, 2,=)", "{q:1, x(α+,)}", "a=b", "y z(", "f(a=1,b):", "g(a=1,b c)")
    for left, right in product(targets, values):
        yield "exec", left+": "+right+"\n"
    starts = ("(", "g(", "[", "q[", "if ", "def f(", "f(x=1, ", "{x:1, ")
    terms = (":", 'w f"{x}"', 'q f"{:', "a + (:", "x= q q=1", 'z("x", a+,)', 'x"v"',
             "x = q", "b+", "Y < x = 2")
    for start, term, tail in product(starts, terms, ("", "\n(", "\n)", "}", "\n# hi\n[")):
        yield "exec", start+term+tail
    statements = ("< 1", 'x f"{', "x=y except E:", "1+", 'f(a=1, r"z", =2)', "a = y z=x",
                  "x = (", 't f"{k:"')
    for start, value, end in product(("", "x=1\n", "class C: ", "try: "), statements,
                                     ("\n(\n", "\n z\n)", "\n  w\n(", '\n"""')):
        yield "exec", start+value+end


def legacy():
    words = ("print", "exec", "match", "case", "type", "_", "δ", "prınt", "ｐｒｉｎｔ")
    values = ("μ", "'μ'", "(μ)", "μ if x else y", "μ or ν", "μ if x", "μ or", "lambda τ: τ")
    forms = ("{}", "[{}]", "[{},]", "({})", "call({})", "[\n {}\n]")
    for word, value, form, mode in product(words, values, forms, ("exec", "eval", "single", "func_type")):
        yield mode, ("(A) -> " if mode == "func_type" else "")+form.format(word+" "+value)


def held():
    terms = (
        'π if β', 'π if β else κ', 'π if β:', 'π if β,κ', 'λ if ξ if μ', 'print ν if x',
        'print ν if x else σ', 'π or ξ', 'π or', 'π ν if χ', 'π ν if χ else ψ', 'π ν or', 'π ν or δ',
        'π := ', 'π := x', 'π + σ := x', 'π=ν', 'π==ν', 'π,ν=χ', 'lambda π=ν,σ:π',
        'lambda π=ν,σ=χ:π', 'lambda π,*:π', 'f(π=ν, δ)', 'f(π=ν, δ=μ)', 'f(π + ν = 3)', 'f(π=)',
        'f(π for π in χ,ν)', 'f(π,ν for ν in χ)', 'f(*π,**ν,*χ)', '{π:}', '{π:ν,χ}', '{π:ν,χ:χ}',
        '{π:ν,χ:}', '{π:ν,χ:ψ for χ in μ}', '{π for π in χ}', '[π,ν for π in χ]', '[*π for π in χ]',
        "f'{π!u}'", "f'{π!s}'", "f'{π!}'", "f'{=}'", "f'{π=ν}'", "f'{π ν}'", "f'{lambda x:x}'",
        "f'{(lambda x:x)}'", "f'{π:μ}'", '**π', '*π', '*π,', '*π + ν', '*π or ν',
    )
    statements = (
        'if π\n', 'if π:\n', 'if π:\n  pass\n', 'if π:\npass\n', 'if π:pass\nelif ν\n',
        'if π:pass\nelse:\n', 'for 1 in π:pass\n', 'for ν in π:pass\n', 'for ν in π\n', 'while π\n',
        'while π:\npass\n', 'with f() as 1:pass\n', 'with f() as ν:pass\n', 'try:pass\n',
        'try:pass\nexcept π,ν:pass\n', 'try:pass\nexcept* :pass\n', 'try:pass\nfinally:\n',
        'def f(π=1,ν):pass\n', 'def f(π=1,ν=2):pass\n', 'def f(*):pass\n', 'def f(π)\n',
        'def f(π):\n', 'class C(π)\n', 'class C(π):\n', 'del π + ν\n', 'del π\n', 'π+ν=3\n',
        'π+ν+=3\n', 'π,ν: int\n', 'π: int = 3\n', 'match π:\n case C(π=ν,χ):pass\n',
        'match π:\n case C(χ,π=ν):pass\n', 'match π:\n case χ as _:pass\n',
        'match π:\n case χ as ν:pass\n', 'import π from μ\n', 'from π import ν,\n',
        'from π import (ν,)\n', 'from . import ν\n', 'from π import ν\n', 'from ..π import ν\n',
        'match π:\n case [] | {}: pass\n', 'def f(*,x):pass\n', '{**π}\n', 'set()\n', '{}\n', '()\n',
        'None\n', '\n\n', '\n', '# note\n\n',
    )
    for term, form, mode in product(terms, ("{}", "[{}]", "({})", "f({})"),
                                    ("exec", "single", "eval", "func_type")):
        yield mode, ("(Ω) -> " if mode == "func_type" else "")+form.format(term)
    yield from ((mode, text) for text, mode in product(statements, ("exec", "single")))


def fresh():
    terms = ("x if δ", "x if δ else y", "x if δ else", "a:=42", "λ+ξ:=μ", "f(x=λ,δ)",
             "f(x=λ,*δ)", "f(λ=)", "(x=ξ)", "(λ and ξ) = δ", "{x:}", "{x:1, δ}",
             "f'{λ!t}'", "f'{λ!a}'", "(*λ)", "(λ for λ in δ,)")
    for term, form in product(terms, ("{}", "[{}]", "call({})", "x = {}", "if {}:pass\n")):
        yield "exec", form.format(term)


STUDIES = (
    (retry, 672, "3b7103c087253742e4b85640defc326419d2c5e40d7638c5a558949881651e19"),
    (legacy, 1728, "a4dfb29838be3b8e340ce9ae2c0508f0cd7f79d8cbbe4fcb3883f83b079b0b75"),
    (held, 916, "ef6cb97e55325c78ddc48194c5e32bbdae684c7ef310de4b2ab78b7d6cf22c03"),
    (fresh, 80, "38f6a822d2fb3f0be5717d2db4b463691ab7d766a4fe82d55481fab63e486ed2"),
)


def check(stage, exe):
    path = stage / "input.py"
    counts = Counter()
    for generate, size, fingerprint in STUDIES:
        rows = list(generate())
        label = generate.__name__
        require(len(rows) == size and digest(json.dumps(rows).encode()) == fingerprint, label)
        for i, (mode, text) in enumerate(rows):
            raw = text.encode()
            path.write_bytes(raw)
            _, expected, _ = reference(raw, mode, 1024)
            status, wire = invoke(exe, path, "syntax", NAME, mode)
            actual = json.loads(wire, object_pairs_hook=oracle.unique) if status == "ok" else None
            require(compare_issue(expected, status, actual) == "match", (label, i, text, expected, actual))
            counts[label] += 1
    return counts


def main():
    oracle.reference()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        stage = Path(tmp)
        counts = check(stage, build_adapter(stage))
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
