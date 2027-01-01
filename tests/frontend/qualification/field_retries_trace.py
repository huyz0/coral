"""Instrument an ephemeral copy of CPython 3.12.16's generated parser.

Trace retry calls separately from diagnostic actions. A nested diagnostic
raises before its caller's generated success block. Only the pinned oracle
uses this instrumentation. No CPython objects or code enter Coral.
"""
from collections import Counter
import re
import runpy
import subprocess

from probe import HERE, ROOT, digest, require


def build_trace(stage, cpython):
    parser = (cpython/"Parser/parser.c").read_bytes()
    require(digest(parser) == "b65d895d0cf495016220e8e5880ca86f68f7fb1eaa62240716b9259d806ee6af",
            "generated PEG parser changed")
    require(digest((cpython/"Grammar/python.gram").read_bytes()) ==
            "efc77bdaffa4816c7e98e44396679d97d19a3a357b61d20790806317343fa7e6", "grammar changed")
    counts = Counter()

    def action(match):
        rule = match[1]
        counts[rule] += 1
        return match[0] + f'\n            fprintf(stderr, " {rule}/{counts[rule]}");'

    pattern = r' +D\(fprintf\(stderr, "%\*c\+ (invalid_(?:expression|replacement_field|conversion_character))\[.*succeeded!.*'
    source = re.sub(pattern, action, parser.decode())
    require(counts == dict(invalid_expression=3, invalid_replacement_field=11,
                           invalid_conversion_character=2), counts)
    for rule, arm in (("invalid_replacement_field", "fstring_replacement_field/2"),
                      ("invalid_conversion_character", "invalid_replacement_field/8")):
        call = rule + "_rule(p)"
        require(source.count(call) == 1, rule)
        source = source.replace(call, f'(fprintf(stderr, " call:{arm}"), {call})')
    local = stage/"trace.c"
    local.write_text(source)
    tokenizer = (cpython/"Parser/tokenizer.c").read_bytes()
    require(digest(tokenizer) == "e117204de801af981ac78d9ce24edb006a0c115766a46064d095f84d11466d21",
            "tokenizer changed")
    marker = """syntaxerror(tok, "f-string: expecting '}'", start)"""
    lex = stage/"tokenizer.c"
    require(tokenizer.decode().count(marker) == 1, marker)
    lex.write_text(tokenizer.decode().replace(marker, f'(fprintf(stderr, " tokenizer:2451"), {marker})'))
    env = runpy.run_path(str(ROOT/"scripts/coral"))["environment"]()
    exe = stage/"oracle"
    subprocess.run([env.get("BLOOD_CC", "clang"), "-DPy_BUILD_CORE", "-I", cpython,
                    "-I", cpython/"Include", "-I", cpython/"Include/internal", "-I", cpython/"Parser",
                    local, lex, HERE/"field_retries_oracle.c", cpython/"libpython3.12.a",
                    "-ldl", "-lm", "-o", exe], env=env, check=True, timeout=120)
    return exe


def shadow_controls():
    # After a parsed operand, optional debug sign and optional conversion:
    #   * /9 diagnoses a token other than colon or close.
    #   * /10 diagnoses a colon and specs without a following close.
    #   * The close itself fails /11's negative lookahead.
    #   * Valid colon/specs/close normally succeed at line 915 before retry.
    # The last point is an ordering argument, not an exhaustive proof of
    # unreachability. Retain /11 as unobserved even when the tokenizer
    # reports identical text (Parser/tokenizer.c line 2451).
    for operand in ("x", "x=", "x!r", "x=!a", "x!s"):
        for tail in ("", ":", ":>3", ":{w}", ":>3\n2", ":>3\n ", ";"):
            for suffix in ("}'", "}' +", "'"):
                yield "f'{" + operand + tail + suffix


def trace(stage, cpython, fixtures):
    exe = build_trace(stage, cpython)
    controls = list(shadow_controls())
    require(len(controls) == len(set(controls)) == 105, "shadow input drift")
    keys = {bad: key for key, _, bad, *_ in fixtures}
    sources = list(keys) + [good for _, _, _, _, good, *_ in fixtures] + controls
    result = subprocess.run([exe, cpython/"Lib", *sources], capture_output=True,
                            timeout=30, check=True)
    counts = Counter()
    for text, row, message in zip(sources, result.stderr.decode().splitlines(),
                                  result.stdout.decode().splitlines(), strict=True):
        try:
            compile(text, "<trial>", "exec", 1024, dont_inherit=True)
            expected = "valid"
        except SyntaxError as error:
            expected = error.msg
        require(message == expected, (text, message, expected))
        events = row.split()
        require("invalid_replacement_field/11" not in events, ("review newly reached arm", text))
        if text in keys:
            key = keys[text]
            if key in ("fstring_replacement_field/2", "invalid_replacement_field/8"):
                require("call:" + key in events, (text, events))
            elif key.startswith("invalid_"):
                require(key in events, (text, events))
        if text in controls:
            counts["valid" if message == "valid" else "invalid"] += 1
            if message == "f-string: expecting '}'":
                require(set(events) == {"tokenizer:2451"}, (text, events))
                counts["tokenizer_only"] += 1
    require(counts["tokenizer_only"] > 0, counts)
    return dict(counts)
