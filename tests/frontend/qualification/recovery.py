"""Completed invalid productions and neighboring scanner boundaries."""
from probe import observe, require
import engine


def inputs():
    for mode in ("exec", "eval", "single", "func_type"):
        prefix = "(A)->" if mode == "func_type" else ""
        for opening, close, valid in (("f(k=1,", ")", "*xs"), ("f(**d,", ")", "x=2"),
                                      ("{k:1,", "}", "x:2"), ("{**d,", "}", "**more")):
            for item in ("π", " (x + y),", "\n f(δ)", valid):
                yield mode, (prefix + opening + item + close).encode(), item == valid
        for text in ("a{", "a:=[", "x(a=b,c,d=[", "v(w=3,y for y in z[", "f(k=1,x[y for i",
                     "f(k=1,x[Σ async for x in t if h[", "f(k=1,x[x if b else v for a[0]",
                     "f(k=1,x[Σ for a in s if f(x) + x if a"):
            yield mode, (prefix + text).encode(), False
    for text in ("print(73)\nf(k=1,π, *a, y=3)", "print(73)\n{**d, ('key')}",
                 "class C(k=1, B): pass", "{1:2, a b}", "{x:y, k # key\n}",
                 "{a:b,(π+\n              δ)}", "f(k=1,x[Σ for x,y\r\n# ok\n]"):
        yield "exec", text.encode(), False
    yield "exec", b"f(k=1,x[x for i in \n#\xff", False


def check(stage, exe, generate=inputs, label="completed"):
    rows, cases = [], []
    for i, (mode, raw, valid) in enumerate(generate()):
        row, requests, wires = observe(exe, stage/"input.py", "boundary", f"{label}-{i}", mode, raw)
        require(row["parsed"] is valid, row["key"])
        engine.cli(row, stage, raw)
        for lane in ("ast", "code", "syntax", "diagnostic", "file", "command", "tokens"):
            if lane in row:
                expected = "rejected" if not valid and lane in ("ast", "code") else "match"
                require(row[lane] == expected, (mode, raw, lane, row[lane]))
        rows.append(row)
        cases.append((requests, wires))
    return rows, cases


def braces():
    for mode in ("exec", "single", "eval", "func_type"):
        prefix = "(A)->" if mode == "func_type" else ""
        for opening, body, quote in (("f'", "", "'"), ('Fr"', "π{{", '"'),
                                     ("f'", "{x}", "'"), ("f'", "{x:{width}}", "'"),
                                     ("f'''", "first\r\nβ", "'''"), ("f'", '{f"{x}"}', "'")):
            for count in range(1, 5):
                text = prefix + opening + body + "}" * count + quote
                yield mode, text.encode(), count % 2 == 0
        for text in ("f'{f\"a}\"}'", "f'{x!r}}'", "f'{} }'", "f'{x!q}}'", "f'}", "f'}' + ("):
            yield mode, (prefix + text).encode(), False
    for left in ("print(73)\n", "x =\n", "if x\n", "if x:\n", 'f"{}" + '):
        for end in (b"", b"\r\n", b"\n#\xff", b" #\xff"):
            yield "exec", left.encode() + b"f'}'" + end, False
    for source in ("# coding: utf-8\nf'{x!q}}'", "f'{} }'", "f'π}'"):
        yield "exec", source.encode() + b"\n#\xff", False


def malformed_prefixes():
    # Bad bytes in a prior literal precede both a malformed replacement
    # field and its trailing unpaired brace. File loaders can reject even
    # earlier than compile(bytes). These bytes have no command form.
    for mode in ("exec", "single", "eval"):
        for token in (b"'?'", b'"a?b"', b"r'?'", b"'''?'''"):
            for bad in (b"\xff", b"\xc3", b"\xe2\x82"):
                for newline in (b"\n", b"\r\n"):
                    for field in (b'f"{x!d}}"', b'f"{} }"'):
                        yield mode, token.replace(b"?", bad) + newline + field, False


def encoded_literals():
    # Direct UTF-8 and BOM readers can deliver malformed literal bytes to
    # the parser. Default files validate lines before delivering tokens.
    for head in (b"", b"# coding: utf-8\n", b"\xef\xbb\xbf"):
        for token in (b"'?'", b"r'a?z'", b"b'?'", b'f"a?b"', b'f"{v}?"', b'f"{{?}}"'):
            good = b"x" if token.startswith(b"b") else "δ".encode()
            yield "exec", head + token.replace(b"?", good) + b'\nf"}}"', True
            for bad in (b"\xff", b"\xc3", b"\xe2\x82"):
                for end in (b'\nf"}"', b' + f"{x}}"', b'\r\nf"{x!d}}"'):
                    yield "exec", head + b"print(73)\n" + token.replace(b"?", bad) + end, False
    for head in (b"# coding: utf-8\n", b"\xef\xbb\xbf"):
        for left in (b"x =\n", b'f"{}" + ', b'f"{x!d}" + '):
            yield "exec", head + left + b"'\xff'\nf'}'", False


def encoded_files(stage):
    """Trusted arithmetic only. Check valid source loading and output."""
    import subprocess
    import sys
    from probe import ENV, ROOT, diag

    sources = set()
    for header, comment in ((b"", "π".encode()), (b"# coding:utf-8", "δ".encode()),
                            (b"\xef\xbb\xbf", "é".encode()), (b"# coding:utf8", "β".encode()),
                            (b"# coding:latin-1", b"\xff"), (b"# coding:ascii", b"text")):
        for nl in (b"\n", b"\r\n"):
            raw = header + nl + b"print(70+3) # " + comment + nl
            sources.add(raw)
            (stage / "diag.py").write_bytes(raw)
            for cmd in ([sys.executable, *diag.REF["OPTIONS"]], [ROOT/"build/coral"]):
                run = subprocess.run([*cmd, diag.FILE], cwd=stage, env=ENV, stdin=subprocess.DEVNULL,
                                     capture_output=True, timeout=10)
                require((run.returncode, run.stdout, run.stderr) == (0, b"73\n", b""), raw)
    return len(sources)


def escape_ranges():
    # Test the UTF-8 run before processing escapes, including escapes
    # following the bad byte. Raw and formatted tokens keep their ranges.
    for header in (b"", b"# coding:utf-8\r\n", b"\xef\xbb\xbf"):
        for body in (br"'\N{LATIN ?}'", br"'\xA?f'", br"u'\u12?3'", br"'a?\n'",
                     "'\\tπδ?z'".encode(), br"'a\?'", br"r'\n?z'", br"f'\n?z'",
                     br"'plain?z'", br"b'\t?z'"):
            for bad in (b"\xff", b"\xc3", b"\xe2\x82", b"\xc3\xff"):
                yield "exec", header + b"print(73)\n" + body.replace(b"?", bad) + b'\nf"}"', False
        for good in (br"'\u0061'", br"'\xAf'", "'π\\tδ'".encode(), br"r'\xA'"):
            yield "exec", header + good, True
    for before in (b"x =\n", b'f"{}" + ', b'f"{x!d}" + '):
        yield "exec", b"# coding:utf-8\n" + before + b"'\\x\xc3z'", False
    for mode in ("eval", "single", "func_type"):
        root = b"(A)->" if mode == "func_type" else b""
        for body in ("'\\nδ".encode(), b"'abc\\N{", b"'a\\x"):
            yield mode, root + body + b"\xe2\x82z'", False


def bracket_ranges():
    # Cross the prior 72 file failures with every closing delimiter.
    for header in (b"# coding:utf-8\n", b"\xef\xbb\xbf"):
        for template in (b"'?'", b"x='a?z'", b"b'?'", b"r'?'", b'"?"', b"'''?'''"):
            for sep in (b"\n", b" + ", b"; "):
                for bad in (b"\xff", b"\xc3"):
                    for close in (b"]", b")", b"}"):
                        yield "exec", header + template.replace(b"?", bad) + sep + close, False
    for mode in ("exec", "eval", "single", "func_type"):
        root = b"(A)->" if mode == "func_type" else b""
        for token in ("'πδ'".encode(), b"b'ab'", b"r'x'"):
            yield mode, root + b"[" + token + b"]", True
        for token in ("'π".encode() + b"\xff'", b"b'\xe2\x82'", b"'\\x\xc3z'"):
            for left, right in ((b"(\r\n", b"]"), (b"[", b"\n}"), (b"", b" + )\n")):
                yield mode, root + left + token + right, False
    for header in (b"", b"# coding:utf-8\n", b"\xef\xbb\xbf"):
        for body in (b"print(73)\n'\xff'\n]", b"f'\xff' + ]", b"'\xff' + (", b"'\xff' + f'}'",
                     b"'\xff' + f'{(]}'", b"'\xff' + 1 # ]", b"'\xff' + ']'"):
            yield "exec", header + body, False
    for left in (b"01\n", b"x =\n", b"f'{}' + ", b"  "):
        yield "exec", b"# coding:utf-8\n" + left + b"'\xff' + ]", False


def indent_ranges():
    # File readers validate default UTF-8 before delivering a physical
    # line. Direct readers and compile(bytes) can see the missing INDENT.
    for header in (b"", b"# coding: utf-8\n", b"\xef\xbb\xbf", b"#!/usr/bin/env python\n# coding:UTF_8\r\n"):
        for token in (b"'?'", b'"a?z"', b"b'?'", b"f'?'", b'f"{v}?"', b'f"{{?}}"'):
            for bad in (b"\xff", b"\xe2\x82"):
                for tail in (b'\nf"}"', b' + f"{x!d}}"', b'\r\nf"{x:{y}}}"', b'; f"{} }"'):
                    yield "exec", header + b"if v:\n" + token.replace(b"?", bad) + tail, False
    for mode in ("exec", "single"):
        for head in (b"if v:\n", b"def f():\n # comment\n", b"while x:\r\n\r\n", b"if x:\n if y:\n "):
            for token in (b"'\xff'", b"b'a\xe2\x82z'", b'f"{v}\xff"', "'πδ'".encode()):
                yield mode, head + token, False
            for margin in (b"  ", b"\t"):
                yield mode, head + margin + b"'ok'\n", True
        for margin in (b"", b" "):
            for tail in (b"", b'\nf"}"'):
                yield mode, b"if x:\n if y:\n  if z:\n" + margin + b"'\xff'" + tail, False
    for left in (b"print(73)\n", b"01\n", b"x =\n", b"  "):
        yield "exec", b"# coding:utf-8\n" + left + b"if v:\n'\xff'\nf'}'", False
    for body in (b" '\xff'", b"\tb'\xff'", b"'\xff' + ]", b"f'{}' + '\xff'"):
        yield "exec", b"# coding:utf-8\nif v:\n" + body, False


def delimiter_ranges():
    # The 96 residual files from the bracket survey, plus the default
    # reader controls. Separate the parser retry from direct codec errors.
    for header in (b"# coding: utf-8\n", b"\xef\xbb\xbf", b"#!/usr/bin/env python\n# coding:UTF_8\r\n", b""):
        for bad in (b"\xff", b"\xe2\x82"):
            for prefix in (b"x =\n", b'f"{}" + '):
                for chunk in (b"f'?'", b'f"{v}?"'):
                    for tail in (b"\n]", b" + )\n", b" + [}"):
                        yield "exec", header + prefix + chunk.replace(b"?", bad) + tail, False
            for ordinary in (b"'?'", br"'\x0?f'", b"b'?'", b"r'?'"):
                yield "exec", header + b"(\n" + ordinary.replace(b"?", bad) + b" + ']'", False
    for mode in ("exec", "single", "eval", "func_type"):
        root = b"(A)->" if mode == "func_type" else b""
        for left, right in ((b"(\r\n", b")"), (b"[\n", b"]"), (b"{\n", b"}")):
            yield mode, root + left + b"'ok'" + right, True
            yield mode, root + left + b"'\xff'", False
            yield mode, root + left + b"f'\xff'", False
        for body in (b"('\xff'", b"(\n'\xff' + [", b"f'\xff' + ]", b"f'{}' + f'\xff' + ]"):
            yield mode, root + body, False
    for prefix in (b"print(73)\n", b"01\n", b"x =\n", b'f"{}" + '):
        for body in (b"(\n'\xff'", b"f'\xff' + ]"):
            yield "exec", b"# coding:utf-8\n" + prefix + body, False


def root_ranges():
    # The complete previously changed but still wrong subset of the
    # 9,720-source delimiter sweep, across four grammar roots.
    for mode in ("exec", "single", "eval", "func_type"):
        roots = (b"[\n", b"{\n", "π(\n".encode()) if mode == "func_type" else (b"(T)->(\n",)
        for root in roots:
            for token in (b"'?'", b"b'?'", br"'\x0?f'", b'f"{\'?\'}"'):
                for bad in (b"\xff", b"\xe2\x82"):
                    for end in (b"", b"\n", b"\n+1", b"\n\n", b" + ']'"):
                        yield mode, root + token.replace(b"?", bad) + end, False
        prefix = b"(T)->" if mode == "func_type" else b""
        for left, right in ((b"(\n", b")"), (b"[\n", b"]"), (b"{\n", b"}")):
            yield mode, prefix + left + b"1" + right, True
            yield mode, prefix + left + b"'\xff'\n", False
        yield mode, prefix + b"(1 + 2)", True
    for token in (b'f"{}?"', b'f"{v!z}?"'):
        for bad in (b"\xff", b"\xe2\x82"):
            for end in (b"\n]", b" + )\n", b" + [}", b"] #\xff", b"\r\n)", b"+1\n]"):
                yield "single", b"pass\n" + token.replace(b"?", bad) + end, False
    for prefix in (b"pass\n", b"x = 2\n", b"pass # comment\n", b"pass;\n"):
        yield "single", prefix + b"'\xff'", False
        yield "single", prefix + b"1", False
    for mode in ("single", "exec"):
        yield mode, b"def f() -> (\n T): pass\n", True
        yield mode, b"def f() -> (\n'\xff'", False
        yield mode, b"if x:\n pass\n", True


def comma_ranges():
    # Every two consecutive observations differ only by a separator.
    # Parameter and import names are plain syntax errors, whereas an
    # adjacent expression in a value can warrant a suggestion.
    for shape, statement in (
            ("def z(x=$@b=2): pass\n", True),
            ("def z(*, x=$@b=2): pass\n", True),
            ("z(x=$@b=2)", False),
            ("{a:$@b:2}", False),
            ("V[$@...]", False),
            ("z($@b)", False),
            ("[$@b]", False),
            ("z(lambda: $@b)", False),
            ("def z(a@b=$): pass\n", True),
            ("from y import (a@b)\n", True)):
        modes = ("exec", "single") if statement else ("exec", "single", "eval", "func_type")
        for mode in modes:
            for value, layout in (("1", " "), ("π", " # note\r\n  "), ("q().r", "\n  ")):
                prefix = "(A)->" if mode == "func_type" else ""
                if "$" not in shape and value != "1":
                    prefix = "# " + value + "\n"
                for valid in (True, False):
                    text = shape.replace("$", value).replace("@", ("," if valid else "") + layout)
                    yield mode, (prefix + text).encode(), valid
    for mode in ("exec", "eval", "single", "func_type"):
        prefix = "(A)->" if mode == "func_type" else ""
        for source in ('f(a "b",\n c)', '{k:a b\n}', 'f(a.b "x")', 'z((x + y) b)',
                       'z(x if y else z b)', 'z(a b if c else d)', 'f(match x)', 'z(a ...)',
                       'f(k=a b=1)', 'f(x, y z)', 'z(a b]', 'z(a b'):
            yield mode, (prefix + source).encode(), False
    for source in ("f(a=1 b=2)", "{a:1 b:2}", "def z(a b): pass\n", "from y import (a b)"):
        yield "exec", ("print(73)\n" + source).encode(), False


def alias_ranges():
    # Soft-keyword alias retry, class and function parameter controls.
    for mode in ("exec", "single"):
        for header, tail in (("type T[", "]=int"), ("type Ω[X, ", "] = list[X]"),
                             ("class C[", "]: pass\n"), ("def f(", "): pass\n"),
                             ("from mod import (", ")")):
            for left, layout in (("A", " "), ("π", " # value\r\n "), ("Xx", "\n  ")):
                for valid in (False, True):
                    join = ("," if valid else "") + layout
                    yield mode, (header + left + join + "B" + tail).encode(), valid
        for body in ("A: X Y", "*Ts B", "**P, A B", "A 1", "A ...", "A B + C",
                     "A 'b'", "match B", "X: list[int], A B", "A B\n"):
            yield mode, ("type T[" + body + "] = int").encode(), False
        for text in ("class K[X: list[int], A B]: pass\n", "class K[X: int, A B]: pass\n",
                     "class K[X: A B]: pass\n", "def f[T](x y): pass\n"):
            yield mode, text.encode(), False
        for text in ("type T[A: int, *B, **P] = A", "def f[A, B](): pass\n",
                     "type = T[A, B]", "class K[A: list[int], B]: pass\n"):
            yield mode, text.encode(), True
    for mode in ("exec", "single", "eval", "func_type"):
        prefix = "(A)->" if mode == "func_type" else ""
        for soft in ("type", "case", "match", "_"):
            for tail in ("[x] y", " x z", " x", " a 'b'", "(x) y"):
                yield mode, (prefix + "f(" + soft + tail + ")").encode(), False
            yield mode, (prefix + "f(" + soft + "[x], y)").encode(), True
    yield "exec", b"print(73)\ntype T[A B]=int", False


def header_ranges():
    # Delete just the header's closing parenthesis. Keep all earlier
    # logical lines, comments, byte columns and suite tokens intact.
    for mode in ("exec", "single"):
        for start in ("if check(π, 1", "if a: pass\nelif π in (a,b", "class Ω(Base",
                      "def f(self, π=None", "def f(", "if not test(v[1:]",
                      "try: pass\nexcept (A, B", "for a,b in list(d.items()",
                      "while (φ", "with resource(π"):
            for tail in (": pass\n", ": # α\r\n pass\r\n", ":\n    pass\n"):
                for valid in (False, True):
                    yield mode, (start + (")" if valid else "") + tail).encode(), valid
        for text in ("if (\n x:", "def f(x:", "if (lambda x:", "if q(x: ]",
                     "if q(x:", "if (x[1:]", "f(x"):
            yield mode, text.encode(), False
    yield "exec", b"print(73)\nif q(x:", False
    yield "exec", b"x =\nif q(x:", False
    yield "exec", b"if a:\nif q(x:", False


def condition_ranges():
    # A removed equals sign changes a comparison into an invalid
    # named expression. Only bare identifiers get the walrus hint.
    for mode in ("exec", "single"):
        for header in ("if ", "if ok: pass\nelif ", "while "):
            for left, right in (("π", "'tag'"), ("f(k=1)", "x"), ("x.count", "3"),
                                ("s[:3]", "q * 3"), ("(x)", "y"), ("obj.get()", "π.δ")):
                for op in (" == ", " = "):
                    source = header + left + op + right + ": pass\r\n"
                    yield mode, source.encode(), op == " == "
            for test in ("x := q()", "(π := f(k=1))", "a != b", "a == b == c"):
                yield mode, (header + test + ":\n pass\n").encode(), True
            for test in ("x = y = z", "q() = x := y", "x =", "x = (y)", "x = y +",
                         "s[:3] = q*", "x = y and z", "x = y == z", "x = not y",
                         "x = (a\n )", "f() = (a +\n b)", "π.δ = (\n 1)"):
                yield mode, (header + test + ": pass\n").encode(), False
        for text in ("x = y = 1", "obj.x = 2", "s[0] = y", "f(x=1)"):
            yield mode, text.encode(), True
        for text in ("f() = y", "x + y = z", "if a:\nif x = y:", "if x = y: ]"):
            yield mode, text.encode(), False
    for pre in ("print(73)\n", "x =\n", "f'}'\n"):
        yield "exec", (pre + "if x = y: pass\n").encode(), False


def name_ranges():
    # Complete ordinary literals. Unknown names and sequences retain
    # their previous refusal and are tested separately.
    for mode in ("exec", "single", "eval", "func_type"):
        prefix = "(T)->" if mode == "func_type" else ""
        for item in (r"'\N{SNOWMAN}'", r"print('\N{LF}')", r"'\N{SPACE}' '\N{LF}'",
                     r"u'π\N{latin small letter a}'", r"'\N{NUL}\N{BELL}\N{BEL}'",
                     r"'\N{HANGUL SYLLABLE GA}'", r"'\N{HANGUL SYLLABLE GGAG}'",
                     r"'\N{CJK UNIFIED IDEOGRAPH-04E00}'", r"'\N{CJK UNIFIED IDEOGRAPH-323AF}'",
                     r"'\N{GRINNING FACE}'", r"r'\N{BAD}'", r"b'\N{BAD}'", r"br'\N{BAD}'",
                     r"'\\N{BAD}'", r"'\\\N{LF}'", r"'\N{LEFT CURLY BRACKET}\N{RIGHT CURLY BRACKET}'",
                     r"('\N{Null}', '\N{SPACE}', '\N{TAB}')", "'''α\r\n\\N{LF}β'''"):
            yield mode, (prefix + item).encode(), True
        for item in (r"1 2;'\N{LF}'", r"'\N{LF}' + (", r"'\N{LF}' + ]"):
            yield mode, (prefix + item).encode(), False

    # Standalone formatted text plus non-name field controls. Witnesses
    # for conversion and specs are independent of name lookup support.
    for mode in ("exec", "single", "eval", "func_type"):
        prefix = "(T)->" if mode == "func_type" else ""
        for item in (r"f'π\N{SNOWMAN}'", r"f'π{x!r:>5}'", r"f'{x:>{w}}'",
                     r"f'\N{LF}'", r"F'\N{NUL}\N{SPACE}\N{SNOWMAN}'",
                     r"f'\N{CJK UNIFIED IDEOGRAPH-04E00}'", r"f'\N{HANGUL SYLLABLE GA}'",
                     r"f'\N{latin small letter a}'", r"f'\\\N{TAB}'",
                     r"f'\N{LEFT CURLY BRACKET}\N{RIGHT CURLY BRACKET}'",
                     r"f'β\n\N{GRINNING FACE}π'", r"f'\N{NULL}\u03c0\N{BEL}'",
                     "f'''α\r\n\\N{LF}β'''", "f'\\N{LF}\\\n'", "F'\\\n\\N{SPACE}'",
                     r"f'{{{x=}}}'", r"rf'\N{x}'", r"f'\\N{x}'"):
            yield mode, (prefix + item).encode(), True
        for item in (r"1 2;f'\N{LF}'", r"f'\N{SPACE}' + (", r"f'\N{TAB}' + ]"):
            yield mode, (prefix + item).encode(), False
    # A literal-only token may share an expression with arbitrary
    # siblings, including fields that reuse an earlier debug capture.
    for mode in ("exec", "single", "eval", "func_type"):
        prefix = "(T)->" if mode == "func_type" else ""
        for item in (r"f'{x:{w}{k=}}'+f'\N{LF}'",
                     r"[f'\N{SPACE}', f'{x:{w}{{{k=}}']",
                     r"(f'\N{LF}', f'{x:{w}{k=}}')",
                     r"(f'\N{LF}' if ok else f'{q=:{w}}')"):
            yield mode, (prefix + item).encode(), True


def sibling_controls(stage, exe):
    """Check four distinct outer productions and their semantic mutations."""
    import ast
    from probe import compare_tree, invoke, oracle

    # A syntax witness requires exact tokens and trees in name_ranges.
    # Here independently require the expected outer shape and prove
    # that a nearby valid alternative fails that same tree comparison.
    controls = (
        ("sum", ast.BinOp, lambda s: s.replace(b"+", b"-")),
        ("list", ast.List, lambda s: b"{" + s[1:-1] + b"}"),
        ("tuple", ast.Tuple, lambda s: b"[" + s[1:-1] + b"]"),
        ("expression", ast.IfExp, lambda s: s.replace(b" if ok else ", b" or ")),
    )
    path = stage / "sibling.py"
    for (rule, kind, change), (mode, raw, valid) in zip(controls, list(name_ranges())[168:172], strict=True):
        tree = compile(raw, "sibling.py", mode, ast.PyCF_ONLY_AST, dont_inherit=True)
        node = tree.body[0].value
        require(mode == "exec" and valid and isinstance(node, kind), rule)
        if rule == "sum":
            require(isinstance(node.op, ast.Add), rule)
        for source in (raw, change(raw)):
            path.write_bytes(source)
            expected = compile(source, "sibling.py", mode, ast.PyCF_ONLY_AST, dont_inherit=True)
            status, sample = invoke(exe, path, "frontend", mode, "12", "1024")
            require(status == "ok" and compare_tree(oracle.tree(expected), sample) == "match", rule)
            require((compare_tree(oracle.tree(tree), sample) == "match") == (source == raw), rule)
        require(change(raw) != raw, rule + " unchanged control")


def debug_fields():
    # The debug spelling and the Constant's UTF-8 extent can begin
    # at different fields. Keep adjacent fields and literal gaps paired.
    for mode in ("exec", "single", "eval", "func_type"):
        prefix = "(T)->" if mode == "func_type" else ""
        for item in ("f'π{q= !r:>5}'", "f'{x:{w}{k=}}'", "f'{x:{w}{{{k=}}'",
                     "f'{x:{w}{{{{{k=}}'", "f'{x:{w}π{k=}}'", "f'{x:{w}π{{{k=}}'",
                     "f'{x:{w}{{π{k=}}'", "f'{x:{w}{k=:4}}'", "f'{x:{w!r}{k=:4}}'",
                     "f'{x:>{w}{k=:4}}'", "f'{x:{w}{k=!s:4}}'", "f'{x:{w}{k=}{m=}}'",
                     "rf'{x:{w:2}{κ = }}'", "Fr'{x:{α:>{z}}{k=}}'", "f'{x:{a:{b}}{k=}}'",
                     "f'{x:{a}{b!s}{k=}}'", "f'{x:{w}{k=}}'+f'Z'", "f'Z'+f'{x:{w}{k=}}'",
                     "f'''β{δ= # note\r\n!s}'''", "f'''{x:{w}{k= # x\n:3}}'''",
                     "f'''{x:{w}{{{q=\n!s}}'''",
                     "f'{q=}{k=}'", "f'{{{x=}}}'", "f'{x:{w}{k}}'", "f'{x:{w:{k}}}'"):
            yield mode, (prefix + item).encode(), True


def signature_ranges():
    # def and async def share the signature grammar. Lambda has separate
    # invalid productions and should remain unaffected.
    for mode in ("exec", "single"):
        for intro in ("def f", "async def δ", "@dec\ndef wrap[T]"):
            for params in ("a=1, b=2", "a=1, /, b=2", "a=1, *, b", "*args, x, **kwargs",
                           "p=None, *, k=0", "p=π * n, q=2", "a, /, *args, b: T = 1"):
                yield mode, (intro + "(" + params + "): pass\n").encode(), True
            for params in ("a=None, b", "x=0, /, δ: T", "a, /, b=1, c", "x=1, y,\n z",
                           "a=1,\n b: list[π]", "a=1, b:(\n T)", "x=0, y, # note\n z",
                           "*args, *kwargs", "*, *var", "*a, *, b", "*a, b=1, *z: T",
                           "*v, *w,\n x", "x, /, *args, *kwargs", "*a, *b=2", "*a, *",
                           "p=None *, k=0", "p=f(π) *,\n k=2", "x=2 **, y", "a=1, b, *, z"):
                yield mode, (intro + "(" + params + "): pass\r\n").encode(), False
        yield mode, b"lambda a=1, *, b: b", True
        for text in ("def f(a=1,b", "def f(*x,*y", "def f(*x,*y): ]"):
            yield mode, text.encode(), False
    for before in ("print(73)\n", "x =\n", "f'}'\n", "if ok:\n"):
        for params in ("a=0,b", "*v,*w", "x=1 *, y=2"):
            yield "exec", (before + "def f(" + params + "): pass\n").encode(), False
    # Only the top-level starred annotation excludes invalid_star_etc.
    # Preserve this distinction across keyword-only arguments.
    for mode in ("exec", "single"):
        for intro in ("def f", "async def δ", "@dec\ndef wrap[*Ts]"):
            for annotation in ("*Ts", "*tuple[*Ts]", "tuple[*Ts]", "T"):
                for suffix in ("**kw", "*q", "k: T=1, *q", "k=lambda x:x, *, z"):
                    source = intro + "(*args: " + annotation + ", " + suffix + "): pass\n"
                    yield mode, source.encode(), suffix == "**kw"


def adjacent_ranges():
    # Contrast statement-level adjacency with open-delimiter expressions.
    # A completed multiline call advances the tokenizer beyond the error.
    for mode in ("exec", "single", "eval"):
        for name in ("obj.π", "name"):
            for suffix in (" []", "[ ]", ' f"{x}"', ' rf"{π!r}"', " call(\n x=1)",
                           ' fn("x"\n % (q,))', " run(x, # note\r\n y)", " run()"):
                yield mode, (name + suffix + "\n").encode(), False
            for suffix in ("[0]", "[:]", "(f'{π}')", "(\n x=1)", " == call(\n y)"):
                yield mode, (name + suffix + "\n").encode(), True
        for start in ("f(x=1, ", "δ(**d, ", "g(a, k=2, "):
            for tail in ('π"text")', 'word "text",)', 'item"s", run=3)',
                         'tag"v", # note\n opt=3)', "z'v', a\n = 1)", "v)"):
                yield mode, (start + tail + "\n").encode(), False
            for tail in ('item="v")', 'tag=f"{x}", name=2)', '**other)'):
                yield mode, (start + tail + "\n").encode(), True
        for text in ('(obj.x f"{z}")', '(q run(\n1))', 'fn(a b)', 'v(π, x=2, y)',
                     'f(x=1, q"v", k=(', 'a b(\n 2', 'x f"}"'):
            yield mode, (text + "\n").encode(), False
    for pre in ("print(73)\n", "if ok:\n ", "def g():\n ", "x=\n", 'f"}"\n'):
        for bad in ("item []", 'π.y f"{v}"', "x f(\n q=2)", 'f(k=1, tag"v")'):
            yield "exec", (pre + bad + "\n").encode(), False


def check_adjacent(stage, exe):
    # Keep both pre-existing discrepancies in the fingerprint and VM
    # replay. Neither contributes a match to the exception totals.
    rows, cases = [], []
    for i, (mode, raw, valid) in enumerate(adjacent_ranges()):
        row, requests, wires = observe(exe, stage/"input.py", "boundary", f"adjacent-{i}", mode, raw)
        engine.cli(row, stage, raw)
        require(row["parsed"] is valid and row["compiled"] is valid, row["key"])
        expected = "match" if valid else "rejected"
        require(row["ast"] == row["code"] == expected, row["key"])
        if valid:
            require(row["tokens"] == "match", row["key"])
        issue = "match"
        if raw == b'(obj.x f"{z}")\n':
            issue = "error.args[0]" if mode == "eval" else "missing"
        elif raw == b'f(x=1, q"v", k=(\n':
            issue = "error.args[0]"
        require(row["syntax"] == row["diagnostic"] == issue, row["key"])
        if mode == "exec" and not valid:
            require(row["file"] == row["command"] ==
                    ("match" if issue == "match" else "different"), row["key"])
        rows.append(row)
        cases.append((requests, wires))
    return rows, cases


def completed_ranges():
    # invalid_group and invalid_expression use the operand spans, including
    # the star but excluding redundant parentheses around the condition.
    for mode in ("exec", "single", "eval"):
        for src in ("(*α)", "(*x * b)", "(*obj.π[1:])", "outer((*x))",
                    "'s' if item[1] = 'f'", "(α) if (β) = 3", "λ if call() = 1",
                    "[x for x in data if x ! 0]", "{k:v for k,v in data if k[:2] ! '__'}"):
            yield mode, (src + "\n").encode(), False
        for src in ("(*α,)", "(*x, *b)", "x if item[1] == 'f' else y",
                    "[x for x in data if x != 0]", "f'{x!r}'"):
            yield mode, (src + "\n").encode(), True
        # Use NFKC only for identifying the two legacy names. Keep the
        # original spelling for offsets, text, and both forms of stderr.
        for name in ("print", "exec", "ｐｒｉｎｔ", "ｅｘｅｃ", "prⅰnt"):
            for fmt in ('@ "x"', 'f(k=1, @ "x")', 'δ(**d, @ "π",)',
                        'f(k=1, @ "x", y=2)', 'f(k=1, @ "x",\n y=2)'):
                yield mode, (fmt.replace("@", name) + "\n").encode(), False
            for fmt in ('@("π")', 'f(@, k=1)', 'f(k=1, v=@("x"))'):
                yield mode, (fmt.replace("@", name) + "\n").encode(), True
        for name in ("tag", "Print", "Ｅxec", "ｅｘｅｃｘ"):
            yield mode, ('f(k=1, ' + name + ' "x")\n').encode(), False
    for mode in ("exec", "single"):
        for header in ("if x", "while obj.π()", "if a.lower()"):
            for op in (" ! ", " != "):
                yield mode, (header + op + "v: pass\n").encode(), op == " != "
    for prefix in ("x =\n", "print(73)\n", 'f"}"\n'):
        for body in ("(*x)", "if obj.m() ! n: pass", "a if y = b", 'f(k=1, ｐｒｉｎｔ "x")'):
            yield "exec", (prefix + body + "\n").encode(), False


def close_ranges():
    # A spec quote can leave the field opener on the tokenizer stack.
    # Keep bracket characters in nested expressions and strings distinct.
    for mode in ("exec", "single", "eval"):
        for name in ("x", "π"):
            for expr in (name, name + "!r", name + "!a (a b)", name + "!s [0:1]"):
                for end in (":')", ":>4']", ":', arg=f(')'))", ":', flag=1)\r\n"):
                    yield mode, ("f'{" + expr + end).encode(), False
            for spec in (":", "!s:>3", "!a", "!r:{width}"):
                yield mode, ("f'{" + name + spec + "}'\n").encode(), True
        for start in ("x''", 'E "π"', 'obj "x" # c'):
            for end in ("\n )", '\n  "z"]', "\r\n\t}", "\n# c\n   v)\n"):
                yield mode, (start + end).encode(), False
    for mode in ("exec", "single"):
        for prefix in ("if ok:\n ", "def f():\n "):
            for word in ("raise E", "return item"):
                yield mode, (prefix + word + "'x'\n    'y')\n").encode(), False
            yield mode, (prefix + "raise E('x'\n    'y')\n").encode(), True
    # A valid first statement never triggers the malformed-prefix retry.
    for prefix in ("x", 'raise E("s")', 'assert "test"', 'return "s"', 'a = "s"'):
        yield "exec", (prefix + '\n   "q")').encode(), False
    for header in (b"", b"# coding:utf-8\n", b"#coding:utf8\r\n", b"\xef\xbb\xbf"):
        for src in (b"f'{x!r ():')", b"x''\n )"):
            yield "exec", header + b"print(73)\n" + src, False
    for prefix in ("x =\n", "1 2; ", "  "):
        yield "exec", (prefix + "f'{x!r ():')").encode(), False


def item_ranges():
    # A complete token stream is essential. Compare mandatory NAME,
    # missing operands and missing sequence elements to their neighbors.
    for mode in ("exec", "single", "eval", "func_type"):
        prefix = "(A)->" if mode == "func_type" else ""
        for left, right in (("().", "attr"), ("(π*", "x"), ("[a,", "b"),
                            ("(value**", "exp"), ("f(x,", "y"), ("[item @", "v")):
            for middle in ("", right):
                if left.endswith("."):
                    text = left + middle + "(x)"
                else:
                    text = left + middle + ",z" + ("]" if left[0] == "[" else ")")
                yield mode, (prefix + text).encode(), bool(middle)
        for text in ("(v, # comment\n ,y)", "(π *\r\n ,)", "f(k=1,x)", "1 2; [x,,y]"):
            yield mode, (prefix + text).encode(), False
    for mode in ("exec", "single"):
        for head in ("class ", "def ", "async def "):
            for name in ("", "Δ"):
                yield mode, (head + name + "(x): pass\n").encode(), bool(name)
    for text in ("print(73)\na.()", "π = [a,,b]", "x = f'{q}'\n(x+,)",
                 "def fn(*a, b): pass", "x = (*y,)", "class A(B): pass"):
        yield "exec", text.encode(), text.endswith("pass") or text.endswith("y,)")


def deletion_ranges():
    # invalid_del_stmt descends into target displays, but never into
    # attribute receivers or subscript indices. Preserve genuine Load
    # contexts and reject the first invalid child in source order.
    for mode in ("exec", "single"):
        for target in ("δ", "obj.f()[i+1]", "(a, [b, c])", "[q().a, t[k()]]",
                       "(obj.x)", "[]", "a, b,", "f'{i}'.attr", "(x+y).field"):
            yield mode, ("del " + target).encode(), True
        for target in ("f'abc'", r"(f'\N{LF}')", "x, f'{π}'", "[(f'Z',)]", "f(), a",
                       "(δ + 1)", "π, [attr, f(), 1]", "[x, *y]", "*rest", "a, *xs",
                       "x and y", "x != y", "True", "False", "None", "...", "'x'", "12",
                       "lambda: x", "(q := y)", "a if b else c", "(yield x)", "await f()",
                       "{}", "{x}", "[x for x in it]", "(x for x in it)",
                       "{k:v for k in it}", "{x for x in it}", "(\n f()\n)",
                       "a+,q", "b, δ **, x", "t[i] @, z", "a().x-,v", "f() +, k",
                       "(x+y)*, b", "(a+,q)", "[a+,q]", "a,,b", "(*x)"):
            yield mode, ("del " + target).encode(), False
        # The first atom, rather than the type of the final trailer,
        # distinguishes a forbidden assignment hint from a legal one.
        for expr in ("(x,)[0]", "((x,))[0]", "[a].field", "([a]).field", "True.x",
                     "(True).x", "(x for x in y).z", "[x for x in y].z", "obj[δ]"):
            for op in ("=", "=="):
                yield mode, ("if " + expr + op + "q: pass\n").encode(), op == "=="
        for text in ("[head, *rest] = it", "(x,)[0] = 1", "[x for x,y in it]",
                     "if (x := f()): pass\n", "a.b += 1", "x = [c for c in t]"):
            yield mode, text.encode(), True
    for text in ("print(73)\ndel f'{x}'", "print(3)\ndel a+,q", "1 2; del x+,q",
                 "x =\ndel [*t]", "if x:\ndel f()", "f'{}'\ndel a+,q",
                 "del obj()\n]", "del a+,q\n(", "del a+,q\n# tail", "a + b = 3"):
        yield "exec", text.encode(), False


def check_deletion(stage, exe):
    rows, cases = [], []
    for i, (mode, raw, valid) in enumerate(deletion_ranges()):
        row, requests, wires = observe(exe, stage/"input.py", "boundary", f"deletion-{i}", mode, raw)
        engine.cli(row, stage, raw)
        require(row["parsed"] is valid and row["compiled"] is valid, row["key"])
        require(row["ast"] == row["code"] == ("match" if valid else "rejected"), row["key"])
        if valid:
            require(row["tokens"] == "match", row["key"])
        # A later scanner failure still bypasses the complete-stream
        # diagnostic. Record the mismatch without granting parity.
        incomplete = raw == b"del a+,q\n("
        require(row["syntax"] == row["diagnostic"] ==
                ("error.args[0]" if incomplete else "match"), row["key"])
        if mode == "exec" and not valid:
            require(row["file"] == row["command"] ==
                    ("different" if incomplete else "match"), row["key"])
        rows.append(row)
        cases.append((requests, wires))
    return rows, cases


def recalled_ranges():
    # Current vs earlier physical line, and a join beyond the point
    # where star_expressions has already stopped. CLI receives decoded
    # file text, while compile(bytes) can reread the original bytes.
    for mode in ("exec", "single"):
        for cookie, codec in (("", "utf8"), ("#coding:latin-1\n", "latin1"),
                              ("#coding:iso-8859-1\n", "latin1")):
            for newline in ("\n", "\r\n"):
                for text in ("é(),\\\n x", "é()\\\n,x", "é(), q\\\n, z", "é(), q;\\\n z",
                             "é+,\\\n q", "é+\\\n,q", "éé**\\\n,q", "é+ # note",
                             "f'é', (x,\n y)", "[é, *q],\\\n z", "(é()\n )", "(é() +\n q)",
                             "'Ã©',\\\n z", "é(), x+,\\\n z", "é(), q +\\\n ,z"):
                    yield mode, (cookie + "del " + text).replace("\n", newline).encode(codec), False
                for text in ("é,\\\n obj[k]", "(é,\n [x, f().y])"):
                    yield mode, (cookie + "del " + text).replace("\n", newline).encode(codec), True
    for text in ("print(73)\ndel x+,\\\nq", "1 2; del a+,\\\nq", "f'{}'\ndel é(),\\\n x",
                 "del 1,\\\n q\n]", "del (a +,q)", "del x+, q; pass"):
        yield "exec", text.encode(), False


def key_clause_ranges():
    # Distinguish a committed dict from a set, an unpack and a nested
    # expression. A failed operand can end an otherwise complete key.
    for mode in ("exec", "single", "eval", "func_type"):
        prefix = "()->" if mode == "func_type" else ""
        for value in ("{a:1,x+,}", "{a:1,x+}", "{**d, k*n**,}", "{a:1, δ - # gap\n ,}",
                      "{a:1,obj[idx] /,}", "{a:1,(x+y)*,}", "{a:1, f(π) |,}", "{1:2,0 <<,}",
                      "{x+,}", "{k: f(x+,)}", "{a:1, f(x+,)}", "{a:1, x: y+,}"):
            yield mode, (prefix + value).encode(), False
        for value in ("{a:1, x+y:z}", "{**d, k:f(), **rest}", "{x, *xs, y}",
                      "{k:v for k,v in pairs}", "{x*x for x in a}", "{a:1, f(π): (x+y)}"):
            yield mode, (prefix + value).encode(), True
    for mode in ("exec", "single"):
        for value in ("obj {a:1, x,}", "obj {a:1, x\n 8,}", "try: pass\nexcept (A,",
                      "try: pass\nexcept* E: raise G(", "try: work()\nfinally: f[",
                      "try: pass\n# note\nexcept: raise X from f(",
                      "try:\n pass\nexcept (A,B", "try: pass\npass\n(", "try: pass\n"):
            yield mode, value.encode(), False
        for value in ("try: pass\nexcept E: raise\n", "try: pass\nfinally: work()\n",
                      "try: f()\nexcept* (E,F) as err: raise X from err\n",
                      "try: pass\nexcept (A,B): pass\nelse: f()\nfinally: pass\n"):
            yield mode, value.encode(), True
    for value in ("1 2; obj {a:1, x,}", "f'{}'\n{a:1,x+,}", "print(73)\n{**d, x+,}",
                  "1 2\ntry: pass\nexcept (", "try: pass\nexcept E: pass\nfinally: f("):
        yield "exec", value.encode(), False


def check_keys(stage, exe):
    rows, cases = [], []
    for i, (mode, raw, valid) in enumerate(key_clause_ranges()):
        row, requests, wires = observe(exe, stage/"input.py", "boundary", f"key-clause-{i}", mode, raw)
        engine.cli(row, stage, raw)
        require(row["parsed"] is valid, row["key"])
        # Preserve the nested invalid-call mismatch in the report.
        nested = raw.endswith(b"{a:1, f(x+,)}")
        for lane in ("ast", "code", "syntax", "diagnostic", "file", "command", "tokens"):
            if lane not in row:
                continue
            expected = "rejected" if not valid and lane in ("ast", "code") else "match"
            if nested and lane in ("syntax", "diagnostic", "file", "command"):
                expected = "error.args[0]" if lane in ("syntax", "diagnostic") else "different"
            require(row[lane] == expected, (mode, raw, lane, row[lane]))
        rows.append(row)
        cases.append((requests, wires))
    return rows, cases
