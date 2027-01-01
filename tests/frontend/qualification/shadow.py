"""Isolate two shadowed PEG actions on a disposable CPython 3.12.16 copy.

Run with python3 -ISB -X utf8 shadow.py CPYTHON_SOURCE. See shadow.md.
This experiment does not contribute to the source witness inventory.
"""
from collections import Counter
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe import HERE, ROOT, digest, oracle, require


def instrument(cpython):
    parser = (cpython/"Parser/parser.c").read_bytes()
    require(digest(parser) == "b65d895d0cf495016220e8e5880ca86f68f7fb1eaa62240716b9259d806ee6af",
            "generated parser changed")
    require(digest((cpython/"Grammar/python.gram").read_bytes()) ==
            "efc77bdaffa4816c7e98e44396679d97d19a3a357b61d20790806317343fa7e6", "grammar changed")
    source = parser.decode()
    expected = dict(invalid_arguments=7, invalid_kwarg=4, invalid_replacement_field=11,
                    fstring_replacement_field=2)
    counts = Counter()

    def observe(match):
        rule = match[1]
        counts[rule] += 1
        key = f"{rule}/{counts[rule]}"
        return match[0] + f'\n            fprintf(stderr, " %d:{key}", (int)p->call_invalid_rules);'

    names = "|".join(expected)
    pattern = r' +D\(fprintf\(stderr, "%\*c\+ (' + names + r')\[.*succeeded!.*'
    source = re.sub(pattern, observe, source)
    require(counts == expected, counts)
    # Change only the guards of two earlier competitors, only during
    # retry, one at a time. Keep both target actions and guards intact.
    for rule, arm, mode in (("invalid_kwarg", 2, "keyword"), ("fstring_replacement_field", 1, "field")):
        start = list(re.finditer(r' +D\(fprintf\(stderr, "%\*c> ' + rule + r'\[.*', source))
        require(len(start) == expected[rule], rule)
        block = source[start[arm-1].end():start[arm].start()]
        guard = "        if (\n"
        require(block.count(guard) == 1, rule)
        index = start[arm-1].end() + block.index(guard) + len(guard)
        test = f'            allow_branch(p, "{mode}", "{rule}/{arm}") &&\n'
        source = source[:index] + test + source[index:]
    header = '#include "pegen.h"'
    require(source.count(header) == 1, header)
    return source.replace(header, header + r"""
static int allow_branch(Parser *p, const char *mode, const char *key) {
    const char *selected = getenv("CORAL_SHADOW");
    if (!p->call_invalid_rules || !selected || strcmp(selected, mode) != 0)
        return 1;
    fprintf(stderr, " skip:%s", key);
    return 0;
}
""")


def build(stage, cpython):
    local = stage/"trace.c"
    local.write_text(instrument(cpython))
    env = runpy.run_path(str(ROOT/"scripts/coral"))["environment"]()
    exe = stage/"probe"
    subprocess.run([env.get("BLOOD_CC", "clang"), "-DPy_BUILD_CORE", "-I", cpython,
                    "-I", cpython/"Include", "-I", cpython/"Include/internal", "-I", cpython/"Parser",
                    local, HERE/"field_retries_oracle.c", cpython/"libpython3.12.a",
                    "-ldl", "-lm", "-o", exe], env=env, check=True, timeout=120)
    return exe


def run(exe, cpython, sources, mode):
    result = subprocess.run([exe, cpython/"Lib", *sources], capture_output=True,
                            env={"CORAL_SHADOW": mode}, timeout=30, check=True)
    return {text: (message, row.split()) for text, row, message in
            zip(sources, result.stderr.decode().splitlines(), result.stdout.decode().splitlines(), strict=True)}


KEYWORD = "1:invalid_kwarg/2"
ARGUMENT = "1:invalid_arguments/3"
FIRST = "0:fstring_replacement_field/1"
FIELD = "1:fstring_replacement_field/1"
MISSING_CLOSE = "1:invalid_replacement_field/11"
CLOSE_MSG = "f-string: expecting '}'"


def cases():
    # Expected ordinary actions, with synthetic isolation expectations
    # specified separately. An outer dangling plus forces a second pass.
    for body in ("x for x in y", "x async for x in y", "x+1 for x in y if x",
                 "x for row in rows for x in row"):
        yield f"f(a={body})", [KEYWORD], "keyword", [ARGUMENT]
    for spec in (":", ":>2", "!s:>2", "=!a:^7"):
        yield "f'{x" + spec + "}' +", [FIRST, FIELD], "field", [FIRST, MISSING_CLOSE]

    # A direct close fails /11's negative lookahead even in isolation.
    yield "f'{x}' +", [FIRST, FIELD], "field", [FIRST]
    for source, ordinary in (
        ("f(a=(x for x in y))", []),
        ("f(a=x)", []),
        ("f(a=)", ["1:invalid_arguments/4"]),
        ("f(True=x)", ["1:invalid_kwarg/1"]),
        ("f(x for x in y, z)", ["1:invalid_arguments/2"]),
        ("f'{x:>2}'", [FIRST]),
        ("f'{x!s plus}'", ["1:invalid_replacement_field/9"]),
        ("f'{x:>2\n1}'", ["1:invalid_replacement_field/10"]),
        ("f'{x'", []),  # Same text from the tokenizer, no parser action.
    ):
        yield source, ordinary, None, None


def oracle_message(source):
    try:
        compile(source, "<trial>", "exec", 1024, dont_inherit=True)
    except SyntaxError as exc:
        return exc.msg
    return "valid"


def check(exe, cpython):
    fixtures = list(cases())
    sources = [row[0] for row in fixtures]
    require(len(set(sources)) == len(sources) == 18, "control drift")
    reference = {source: oracle_message(source) for source in sources}
    require(reference["f'{x'"] == CLOSE_MSG, "tokenizer competitor")
    disabled = {"keyword": "skip:invalid_kwarg/2", "field": "skip:fstring_replacement_field/1"}
    isolated = Counter()
    for mode in ("normal", "keyword", "field"):
        traces = run(exe, cpython, sources, mode)
        for source, ordinary, experiment, alternative in fixtures:
            message, events = traces[source]
            actions = [e for e in events if e != disabled.get(mode)]
            expected = alternative if mode == experiment else ordinary
            detail = (mode, source, message, events)
            require(actions == expected, detail)
            if mode == experiment:
                require(disabled[mode] in events, detail)
            if mode == "normal":
                require(ARGUMENT not in events and MISSING_CLOSE not in events, detail)
            for target in (ARGUMENT, MISSING_CLOSE):
                if target in actions:
                    require(mode == experiment and events.index(disabled[mode]) < events.index(target), detail)
                    isolated[target] += 1
            require(message == (CLOSE_MSG if MISSING_CLOSE in expected else reference[source]), detail)
            print(json.dumps(dict(mode=mode, source=source, message=message, events=events)))
    require(isolated == {ARGUMENT: 4, MISSING_CLOSE: 4}, isolated)
    print(json.dumps(dict(ordinary=len(fixtures), isolated=isolated, new_source_witnesses=0)))


def main():
    oracle.reference()
    cpython = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as tmp:
        check(build(Path(tmp), cpython), cpython)


if __name__ == "__main__":
    main()
