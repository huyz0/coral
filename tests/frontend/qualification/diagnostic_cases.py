"""Exec-only rejection/repair pairs, keyed by the pinned PEG index.

Each tuple names one structural witness. A retry reference gets a
separate input even when its diagnostic rule has only one caller.
"""


def headers():
    # NEWLINE at the end of a completed header, excluding forced-token
    # failures such as the colon after an ordinary function signature.
    for key, line, head, root in (
        ("invalid_if_stmt/1", 1354, "if audible", "If"),
        ("invalid_elif_stmt/1", 1358, "if day: rest()\nelif night", "If"),
        ("invalid_while_stmt/1", 1365, "while pending()", "While"),
        ("invalid_for_stmt/1", 1369, "for task in queue", "For"),
        ("invalid_with_stmt/1", 1303, "with scope as resource", "With"),
        ("invalid_class_def_raw/1", 1376, "class Particle", "ClassDef"),
        ("invalid_match_stmt/1", 1336, "match outcome", "Match"),
        ("invalid_case_block/1", 1340, "match outcome:\n case 7", "Match"),
        ("invalid_except_stmt/2", 1322, "try: run()\nexcept Fault as issue", "Try"),
        ("invalid_except_stmt/3", 1323, "try: run()\nexcept", "Try"),
        ("if_stmt/1", 358, "if light and sound", "If"),
        ("elif_stmt/1", 363, "if north: turn()\nelif south or west", "If"),
        ("while_stmt/1", 375, "while size > limit", "While"),
        ("for_stmt/1", 382, "for x, y in pairs", "For"),
        ("with_stmt/6", 402, "with left as x, right as y", "With"),
        ("class_def_raw/1", 252, "class Quark(Particle)", "ClassDef"),
        ("match_stmt/2", 445, "match result, status", "Match"),
        ("case_block/1", 453, "match value:\n case z if z > 0", "Match"),
        ("except_block/4", 429, "try: listen()\nexcept (Noise, Echo)", "Try"),
        # A leading starred handler rules out the ordinary except_block+
        # run. The malformed second handler can only use the starred loop.
        ("except_star_block/3", 434, "try: run()\nexcept* F: pass\nexcept* G", "TryStar"),
    ):
        repair = ":\n case _: pass\n" if head.startswith("match ") and "\n" not in head else ": pass\n"
        yield key, line, head + "\n", "expected ':'", head + repair, root


def suites():
    # The first token of the suite is at header depth. Repair only its
    # indentation. 'as' inside the parentheses excludes a grouped expression.
    for key, line, word, head, root in (
        ("invalid_if_stmt/2", 1355, "if", "if rising", "If"),
        ("invalid_elif_stmt/2", 1359, "elif", "if dawn: wake()\nelif dusk", "If"),
        ("invalid_else_stmt/1", 1362, "else", "if hot: cool()\nelse", "If"),
        ("invalid_while_stmt/2", 1366, "while", "while active_jobs", "While"),
        ("invalid_for_stmt/2", 1370, "for", "for row in data", "For"),
        ("invalid_with_stmt_indent/1", 1306, "with", "with session as token", "With"),
        ("invalid_with_stmt_indent/2", 1308, "with", "with (source as stream,)", "With"),
        ("invalid_try_stmt/1", 1312, "try", "try", "Try"),
        ("invalid_except_stmt_indent/1", 1329, "except", "try: run()\nexcept Error", "Try"),
        ("invalid_except_stmt_indent/2", 1331, "except", "try: run()\nexcept", "Try"),
        ("invalid_except_star_stmt_indent/1", 1333, "except*", "try: run()\nexcept* Error", "TryStar"),
        ("invalid_finally_stmt/1", 1326, "finally", "try: run()\nfinally", "Try"),
        ("invalid_match_stmt/2", 1337, "match", "match action", "Match"),
        ("invalid_case_block/2", 1341, "case", "match action:\n case 12", "Match"),
        ("invalid_def_raw/1", 1373, "function definition", "def measure(arg)", "FunctionDef"),
        ("invalid_class_def_raw/2", 1377, "class definition", "class Blob", "ClassDef"),
        ("function_def_raw/1", 267, "function definition", "async def fetch(x: T) -> U", "AsyncFunctionDef"),
        ("else_block/1", 368, "else", "while searching: break\nelse", "While"),
        ("with_stmt/1", 393, "with", "with (a as x, b as y)", "With"),
        ("except_block/1", 425, "except", "try: fetch()\nexcept Timeout as err", "Try"),
        ("except_star_block/1", 431, "except*", "try: fetch()\nexcept* Timeout as err", "TryStar"),
        ("finally_block/1", 436, "finally", "try: attempt()\nexcept E: pass\nfinally", "Try"),
    ):
        title = word if word.endswith("definition") else f"'{word}' statement"
        number = len(head.splitlines())
        message = f"expected an indented block after {title} on line {number}"
        prefix = head + ":\n" + (" " if word == "case" else "")
        body = "case _: pass\n" if word == "match" else "pass\n"
        if word == "try":
            body += "finally: pass\n"
        yield key, line, prefix + body, message, prefix + " " + body, root


def signatures():
    required = "parameter without a default follows parameter with a default"
    bare = "named arguments must follow bare *"
    duplicate = "* argument may appear only once"
    # With a default before '/', only slash_with_default can consume
    # that slash. Without '/', only param_with_default+ can succeed.
    for key, line, bad, message, good in (
        ("invalid_parameters/3", 1230, "a=2,b", required, "a=2,b=4"),
        ("invalid_parameters_helper/1", 1251, "a=3,/,b", required, "a=3,/,b=4"),
        ("invalid_parameters_helper/2", 1252, "a=3,b=4,c", required, "a=3,b=4,c=5"),
        ("params/1", 286, "x,y=8,z", required, "x,y=8,z=9"),
        ("invalid_star_etc/1", 1241, "base,*", bare, "base,*tail"),
        ("invalid_star_etc/4", 1244, "*first,*second", duplicate, "*first,second"),
        ("star_etc/1", 310, "*,**options", bare, "*,mode,**options"),
    ):
        yield key, line, f"def calc({bad}): pass", message, f"def calc({good}): pass", "FunctionDef"
    yield "invalid_lambda_star_etc/1", 1270, "lambda *:17", bare, "lambda *args:17", "Lambda"
    yield "lambda_star_etc/1", 886, "lambda *,**kw:7", bare, "lambda *,flag,**kw:7", "Lambda"


def cases():
    yield from headers()
    yield from suites()
    yield from signatures()
    handler = "expected 'except' or 'finally' block"
    yield "invalid_try_stmt/2", 1314, "try: act()\n", handler, "try: act()\nfinally: pass\n", "Try"
    yield "try_stmt/1", 413, "try:\n read()\n", handler, "try:\n read()\nexcept EOFError: pass\n", "Try"
    yield ("invalid_except_stmt/4", 1324, "try: act()\nexcept*: pass", "expected one or more exception types",
           "try: act()\nexcept* E: pass", "TryStar")

    # Named expressions in conditions, versus ordinary statement targets.
    yield ("invalid_named_expression/2", 1179, "if count=12: pass",
           "invalid syntax. Maybe you meant '==' or ':=' instead of '='?", "if count==12: pass", "If")
    yield ("invalid_named_expression/3", 1181, "if state.ready=1: pass",
           "cannot assign to attribute here. Maybe you meant '==' instead of '='?",
           "if state.ready==1: pass", "If")
    yield ("named_expression/2", 705, "while size()=32: pass",
           "cannot assign to function call here. Maybe you meant '==' instead of '='?",
           "while size()==32: pass", "While")
    # A leading target prevents the annotation probe (line 1192) from
    # raising invalid_named_expression on the erroneous target first.
    yield ("invalid_assignment/4", 1196, "result = lookup() = rhs",
           "cannot assign to function call",
           "result = lookup = rhs", "Assign")
    yield "assignment/5", 155, "left = 23 = rhs", "cannot assign to literal", "left = mid = rhs", "Assign"

    # A completed args prefix followed by a positional expression. A
    # dictionary needs a completed kvpair or unpack before the bare key.
    yield ("invalid_arguments/7", 1143, "send(k=3, payload)", "positional argument follows keyword argument",
           "send(k=3, body=payload)", "Call")
    yield ("arguments/2", 993, "send(**flags, payload)", "positional argument follows keyword argument unpacking",
           "send(**flags, body=payload)", "Call")
    missing = "':' expected after dictionary key"
    yield "invalid_kvpair/1", 1385, "{7:8, target}", missing, "{7:8, target:9}", "Dict"
    yield "invalid_double_starred_kvpairs/1", 1381, "{**opts, target}", missing, "{**opts, target:4}", "Dict"
    yield "dict/2", 949, "{1:2, **extra, f(z)}", missing, "{1:2, **extra, f(z):3}", "Dict"
