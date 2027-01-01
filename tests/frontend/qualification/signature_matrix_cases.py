"""Reproduce retained signature, corrected statement, type-comment and target probes."""
from itertools import product


def signatures():
    heads = ("a,/,", "a=4,/,", "a=4,/,b=2,", "a=3,", "a,b=3,", "*k,", "*,", "**kw,",
             "a,*k,", "a,**kw,", "a=3,/,c,", "")
    tails = ("a,/", "a,b,/", "a=3,b,/", "/", "a,/*k", "(k)", "z=", "z=,", "*v=1", "**v=1",
             "*x,*y", "**x,/,", "*,**kw=", "/ , a", "*b,c,/", "(x,y)", "(x=)", "π,", "λ")
    for form, head, tail in product(("def f({}): pass", "lambda {}: 1", "x = (lambda {}: 1)"), heads, tails):
        yield form.format(head + tail)
    bounds = ("x", "(x)", "(x,)", "()", "a,", "*x", "a b", "x if y", "x if y else z",
              "x if y else z,**Q", "lambda:1", "A[B]", "A[B", "(A,B ) # η\n ", "a +", "(y:=1)",
              "A or B", "A, b", "x,:", "")
    forms = ("def f[{}]():pass", "class C[{}]:pass", "type F[{}] = int")
    for form, pack, bound in product(forms, ("*T", "**P"), bounds):
        yield form.format(pack + ": " + bound)
    for args in ("**kw, # ok\n x", "**kw,\n  *x", "/\n,", "a=3,/,b=4,c, d=5, e, /",
                 "a=3,/,b=4,c, d=5, e, *a", "a=3,/,b=4,c: T", "x,(*a)", "x,(a: T)", "x,(z,)",
                 "a=\n ,b", "*k: *Ts,/,b", "*k: *Ts,*v", "*k: *Ts=1",
                 "a=3,/,x: str, y: Y=3,z:Z, /", "**x, y: T()"):
        yield f"def f({args}): pass"


def corrected():
    first = ("except E", "except* E", "except E as err", "except* (E,F)", "except", "except X,Y")
    second = ("except* A", "except A", "except* A,B", "except A,B", "except* (A,B)", "except (A,B)",
              "except* A as e", "except", "except*", "except* G,", "except G,", "except E+F,B")
    for left, right, mode in product(first, second, ("exec", "single")):
        yield mode, f"try: pass\n{left}: pass\n{right}: pass\n"
    operands = ("x", "[x]", "(x,)", "((x,y))", "None", "(None)", "f()", "x.y", "(a+b)", "obj[2]",
                "a+b", "λ", "(x,y)", "(a)")
    for operand, form in product(operands, ("{}: T", "{} := 1", "({} := 1)", "{} += 2", "{}: int = 1", "{} = x")):
        yield "exec", form.format(operand)


def typed():
    params = ("x", "x, *args", "*, # type: int\n z", "*, # type: ignore\n z", "x, # type: str\n y")
    heads = ("", " # type: (int)->int", " # type: ignore")
    comment = " # type: (str)->str\n"
    for prefix, args, head, body in product(("def fn", "async def fn"), params, heads,
                                            (comment, " # type: ignore\n", comment * 2, "")):
        yield f"{prefix}({args}):{head}\n{body} pass\n"


def targets():
    expressions = ("None", "True", "False", "...", "42", "f()", "(1, 3)", "a+b", "b in c", "(f(),x)",
                   "obj.k", "x[3]", "*x", "*f()", "(x:=1)", "x, f()", "x,1", "λ()", "(True)", "False or True")
    forms = ("{} = 3", "{} =", "for {} in arr: pass", "for {}:pass", "with c as {}:pass",
             "with (c as {}):pass", "[x for {} in xs]", "del {}", "let = {} = 1", "if {}=1:pass")
    for expr, form in product(expressions, forms):
        yield form.format(expr)


# The hashes bind source, mode and order to the retained probes. Indices
# select former syntax differences for VM and release launcher checks.
MATRICES = {
    "signatures": (819, "1695aee4ae9153853a73707007538b515bd0acd94b835ab8b4ba06ee56b39d4a"),
    "corrected": (228, "6b99b7d063a84091adee000288606202c63348c785b7785824c0ad7b96bacb0a"),
    "typed": (120, "fbc6f4e12b4db345cac72b33fcbbd3cdff393220c2dbff418532fdafeb21b2aa"),
    "targets": (200, "fcd9beda5f09e5c0432b8b4e1dfc73bc71c33f7aed8a149b6447bf420a34a044"),
}


def rows():
    yield "signatures", [("exec", text) for text in dict.fromkeys(signatures())]
    yield "corrected", list(corrected())
    yield "typed", [("exec", text) for text in typed()]
    yield "targets", [("exec", text) for text in targets()]


FORMER = {
    "signatures": {
        5, 15, 16, 24, 34, 35, 43, 53, 54, 62, 72, 73, 81, 91, 92, 100, 110, 111, 119, 129, 130,
        157, 167, 168, 196, 197, 233, 243, 244, 252, 262, 263, 271, 281, 282, 290, 300, 301, 309,
        319, 320, 328, 338, 339, 347, 357, 358, 385, 395, 396, 425, 461, 471, 472, 480, 490, 491,
        499, 509, 510, 518, 528, 529, 537, 547, 548, 556, 566, 567, 575, 585, 586, 613, 623, 624,
        653, 689, 690, 691, 696, 698, 703, 709, 710, 711, 716, 718, 723, 729, 730, 731, 736, 738,
        743, 749, 750, 751, 756, 758, 763, 769, 770, 771, 776, 778, 783, 789, 790, 791, 796, 798,
        803, 806, 814, 816
    },
    "corrected": {
        145, 151, 157, 163, 169, 170, 175, 179, 181, 187, 193, 199, 205, 211, 217, 223
    },
    "typed": {
        2, 10, 14, 22, 38, 46, 50, 58, 62, 70, 74, 82, 98, 106, 110, 118
    },
    "targets": {
        1, 9, 11, 19, 21, 29, 39, 49, 60, 61, 62, 63, 64, 65, 66, 68, 69, 72, 73, 74, 75, 76, 79,
        84, 85, 88, 89, 90, 91, 92, 93, 94, 95, 96, 98, 99, 130, 131, 132, 133, 135, 136, 138,
        140, 141, 142, 143, 144, 145, 146, 148, 149, 150, 151, 158, 159, 160, 161, 168, 169, 180,
        189, 192, 193, 194, 195, 196, 198, 199
    },
}
