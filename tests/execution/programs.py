"""Only trusted, deterministic sources. No discovery or arbitrary execution."""
import random


def programs():
    rows = {
        "singletons": "print(None, True, False, ..., type(None), type(...))",
        "bool": "print(+True, -False, True+True, True&False, not None, bool(0j))",
        "types": "print(type(True), type(True+0), type(1j), type(0.0), type(b''), type(''))",
        "promotion": "print(2**63, -2**63-1, 2**512, 0xdead_beef, 0o777, 0b10101)",
        "signed": "print(-3//2,-3%2,3//-2,3%-2,-3//-2,-3%-2)",
        "shift": "print(-17>>3, 1<<130, -1>>999, ~2, ~-2, 0<<99999)",
        "ratio": "print(-3/2, 0/-1, (10**400)/(10**399), 2**-2)",
        "complex": "print(1+2j, -0j, 1j**2, complex(-0.0,-0.0), abs(3+4j), (1+2j)/(3-4j))",
        "zero": "print(0.0, -0., -0.0*2, -0.0//2, 0.0%-1, -0.0/3, repr(-0.0))",
        "float": "print(1e16,1e-5,1e-4,0.1+0.2,1.0//0.1,1.0%0.1,1e309,5e-324)",
        "conversion": "print(int(1e30), int(-1.5), float(2**64), int('  -0_0123 '), float('1.5'))",
        "empty": "print(int(),float(),bool(),bytes(),str(),complex())",
        "embedded": r"print('a\x00b', b'a\x00b', repr('a\x00b'), ord('\x00'))",
        "bytes": r"""print(b'\x00\xff' + b'!', b"'"*2, bytes(2), len(b'abc'), ord(b'\xff'))""",
        "unicode": "print('é'+'🌊',len('🌊'),len('é'),chr(9731),ord('🌊'),'x'*-2, 3*'é')",
        "surrogates": r"print(repr('\ud800'), repr(chr(57343)), ord('\udfff'), len('a\ud800'))",
        "repr": r"""print(repr("'"),repr('\t\r\n\\'),repr('\u200b'),repr(b'\x00\xff'))""",
        "branch": "print(0 and 1/0, 1 or 1/0, 3 if False else 4)",
        "nested": "print(print('first'), print('second'), 'last')",
        "chain": "print(1<2<3, 2<1<1/0, 1 == True, None is None, ... is not None)",
        "mixed": "print(2**53+1>float(2**53), 1==1+0j, 2.0<=2, -3 < -2.1)",
        "membership": "print('é' in 'é🌊', 'ab' not in 'a', 0 in b'\\x00', b'bc' in b'abc')",
        "handler": "try:\n print('before')\n print(1/0)\nexcept ZeroDivisionError:\n print('caught')\nprint('after')",
        "else": "try:\n print(1)\nexcept Exception:\n print(2)\nelse:\n print(3)",
        "context": "try:\n 1/0\nexcept Exception:\n 1+'bad'",
        "cause": "raise ValueError('bad') from TypeError('cause')",
        "suppressed": "try:\n 1/0\nexcept Exception:\n raise ValueError('bad') from None",
        "warning": r"print('\q')",
        "syntax": "print('before')\nprint(1+)",
        "precedence": "print(1/0)\nif",
        "multiline": "print(1 /\n 0)",
        "late": "print(42); print(1 / 0)",
        "limit-ok": "print(len(str(10**4299)))",
        "limit-fail": "print(10**4300)",
        "limit-in": "print(int('1'*4301))",
        "effect": "print(print(1),1//0,print(2))",
        "encode": r"print('ok', 'a\ud800')",
        "type-unicode": "print('🌊' + 1)",
        "literal-boundary": "print(" + "9"*4300 + ")",
        "literal-over": "print(7)\nprint(" + "9"*4301 + ")",
        "literal-separated": "print(" + "1_"*4300 + "1)",
        "zeros": "print(" + "0"*5000 + ")",
        "hex-limit": "print(0x" + "f"*3600 + ")",
        "complex-conversion": "print(complex('j'), complex(' -1.25+3e2j '), complex('(-0-0j)'))",
        "unicode-conversion": "print(int('١٢٣'),float('١.٢'),int('　０５　'))",
        "complex-power": "print(2**(1+1j))",
        "cache": "print(int('42') is int('42'), 1 is 1, 2 is not True)",
        "bool-repetition": "print(True*'a', 'b'*False, True*2, 2*True, type(True|False))",
        "raise-int": "print(1)\nraise ValueError(42)",
        "raise-many": "raise TypeError(1, 'wrong', None, True)",
        "raise-bytes": "raise KeyError(b'\\x00')",
        "raise-float": "raise ValueError(-0.0, 1.5, 2j)",
        "cause-int": "raise RuntimeError('x') from ValueError(3)",
        "explicit-suppression": "try:\n 1/0\nexcept Exception:\n raise ValueError(0) from None",
        "typed-context": "try:\n raise ValueError(1)\nexcept ValueError:\n raise KeyError(2)",
        "rethrow": "try:\n raise TypeError(42)\nexcept Exception:\n raise",
        "handler-fallthrough": "try:\n 1/0\nexcept TypeError:\n print(0)\nexcept ArithmeticError:\n print(1)",
        "empty-raise": "raise ValueError('')",
        "surrogate-raise": r"print(6); raise ValueError('a\udfff')",
        "surrogate-key": r"raise KeyError('\ud800')",
        "utf8-low": r"print('before'); print('a\udc80\udcff🌊', 23); print('after')",
        "utf8-low-fault": r"print('a\udc80'); print(1/0)",
        "utf8-mixed": r"print('ok', 'a\udc80\ud800\udc80')",
        "utf8-bound": r"print('\udc7f\udc80')",
        "inert": "pass",
    }
    for i, expr in enumerate((
            "1/0", "1//0", "1%0", "1.0/0", "1.0//0", "1.0%0", "1/0j",
            "0**-1", "1<<-1", "3>>-1", "1+None", "1-'a'", "b''+'a'", "'a'+b''",
            "None*'a'", "-'a'", "~1.0", "int('bad')", "float('bad')", "abs(None)",
            "len(True)", "chr(-1)", "ord('')", "float(10**400)", "int(float('inf'))",
            "1 < 'a'", "1j < 2j", "1 @ 2", "bytes(-1)", "1/(2-2)",
            "(1<<1100)&0.5", "(1<<1100)<<3.0", "(1<<1100)@3.0", "bytes(1<<100)",
            "chr(1<<70)", "chr(2147483648)", "chr(-2147483649)", "abs(complex(1.7e308,1.7e308))",
            "1e300**2", "1.7e308j**2", "complex('x')", "complex('1__2')", "complex('0b_11')")):
        rows[f"fault-{i}"] = f"print(42)\nprint({expr})"
    rng = random.Random(12016)
    for i in range(64):
        a = rng.randrange(-2**100, 2**100)
        b = rng.randrange(1, 125)
        op = ("+", "-", "*", "**", "//", "%", "/", ">>", "<<", "|", "&", "^")[i % 12]
        if op == "**":
            b %= 9
        elif i % 2 and op not in (">>", "<<"):
            b = -b
        rows[f"pair-{i}"] = f"print(({a}) {op} ({b}))"
    return rows


def bounded_programs():
    # Preserve the exact earlier restricted inputs alongside new CLI behavior.
    from test_parser import LIMIT, DEFERRED
    from inert_try import refused
    yield from (s.decode() for s in (LIMIT | DEFERRED).values())
    yield from (r"'\N{SNOWMAN}'", r"f'\N{SNOWMAN}{x}'", r"print('\N{SNOWMAN}')", "-" * 129 + "x")
    yield "print(1)\npass"
    yield from refused()


def subclass_controls():
    # Bool is executable. General user-defined numeric slots belong to M4.
    yield ("class N(int):\n def __radd__(self, other):\n  print('right')\n  return 42\n"
           "print(1+N(2))", b"right\n42\n")
    yield ("class A:\n def __add__(self, other):\n  print('left')\n  return NotImplemented\n"
           "class B:\n def __radd__(self, other):\n  print('right')\n  return 7\n"
           "print(A()+B())", b"left\nright\n7\n")
