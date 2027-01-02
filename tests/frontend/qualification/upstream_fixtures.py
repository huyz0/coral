"""Static CPython fixture discovery. No imports or execution of upstream tests."""
import ast
from collections import Counter
import doctest
from pathlib import PurePosixPath

from probe import digest, reference, require

# Select whole suites for literal extraction, including their helper
# modules. Other Python files still participate in the module comparison.
SUITES = frozenset("test_" + name for name in """
asdl_parser ast asyncgen augassign codeop compile coroutines decorators
dictcomps except_star fstring future_stmt generators genexps grammar
int_literal keyword keywordonlyarg listcomps longexp named_expressions
patma peg_generator pep646_syntax positional_only_arg scope setcomps
slice source_encoding string_literals symtable syntax tabnanny tokenize
type_aliases type_annotations type_comments type_params unicode_identifiers
unpack unpack_ex unparse utf8source with yield_from
""".split())
MODES = {"exec", "eval", "single", "func_type"}


def suite(path):
    return PurePosixPath(path.split("/")[0]).stem


def literal(node):
    if isinstance(node, ast.Constant):
        return node.value
    return None


def source_calls(path, call):
    # Recognize the syntax of calls only. Do not resolve names or import
    # test helpers. All strings are fresh inputs to the default compiler.
    fn, args = call.func, call.args
    if isinstance(fn, ast.Attribute) and fn.attr in {"assertRaises", "assertRaisesRegex"}:
        n = 1 if fn.attr == "assertRaises" else 2
        if len(args) <= n:
            return
        fn, args = args[n], args[n+1:]
    kw = {item.arg: item.value for item in call.keywords}

    def arg(pos, name, default=None):
        return args[pos] if len(args) > pos else kw.get(name, ast.Constant(default))

    if isinstance(fn, ast.Name) and fn.id in ("compile", "eval", "exec"):
        if fn.id == "compile":
            mode = literal(arg(2, "mode"))
            if len(args) > 3 or kw.keys() - {"source", "filename", "mode"}:
                yield "options", None, None
                return
        else:
            mode = fn.id
        yield fn.id, mode, arg(0, "source")
    elif isinstance(fn, ast.Attribute):
        if fn.attr == "parse" and isinstance(fn.value, ast.Name) and fn.value.id == "ast":
            if len(args) > 3 or kw.keys() - {"source", "filename", "mode"}:
                yield "options", None, None
                return
            yield "ast.parse", literal(arg(2, "mode", "exec")), arg(0, "source")
        elif fn.attr == "_check_error" and path == "test_syntax.py":
            yield "syntax", literal(arg(3, "mode", "exec")), arg(0, "code")
        elif fn.attr == "assertAllRaise" and path == "test_fstring.py":
            items = arg(2, "error_strings")
            if isinstance(items, (ast.List, ast.Tuple)):
                for value in items.elts:
                    yield "formatted", "eval", value
            else:
                yield "formatted", "eval", items
        elif fn.attr == "check_syntax_error" and isinstance(fn.value, ast.Name):
            yield "helper", "exec", arg(0 if fn.value.id == "self" else 1, "statement")
    elif isinstance(fn, ast.Name) and fn.id == "check_syntax_error":
        yield "helper", "exec", arg(1, "statement")


def extract(path, root):
    # Parse examples as data. Do not import the suite or invoke a doctest
    # runner. The examples model single input, with state reset each time.
    doc = ast.get_docstring(root, clean=False)
    if doc and ">>>" in doc:
        for ex in doctest.DocTestParser().get_examples(doc):
            line = root.body[0].lineno + ex.lineno
            if ex.options.get(doctest.SKIP):
                yield line, "doctest-skip", None, None
            else:
                yield line, "doctest", "single", ex.source
    tables = {
        "test_ast/snippets.py": {"exec_tests": "exec", "single_tests": "single", "eval_tests": "eval"},
        "test_grammar.py": {"VALID_UNDERSCORE_LITERALS": "eval", "INVALID_UNDERSCORE_LITERALS": "eval"},
    }
    for item in root.body:
        if isinstance(item, ast.Assign) and isinstance(item.value, (ast.List, ast.Tuple)):
            for name in item.targets:
                if isinstance(name, ast.Name) and name.id in tables.get(path, {}):
                    for value in item.value.elts:
                        yield value.lineno, "table", tables[path][name.id], literal(value)

    # Also extract a directly preceding local literal binding. Only
    # accept the first statement in an assertion context manager.
    bindings = {}
    for parent in ast.walk(root):
        body = getattr(parent, "body", None)
        if not isinstance(body, list):
            continue
        for previous, statement in zip(body, body[1:]):
            if not isinstance(previous, ast.Assign) or len(previous.targets) != 1:
                continue
            name = previous.targets[0]
            if isinstance(statement, ast.With):
                statement = statement.body[0]
            if isinstance(name, ast.Name) and isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call):
                bindings[statement.value] = name.id, literal(previous.value)

    for call in ast.walk(root):
        if isinstance(call, ast.Call):
            for origin, mode, arg in source_calls(path, call):
                value = literal(arg)
                if isinstance(arg, ast.Name) and call in bindings and arg.id == bindings[call][0]:
                    value = bindings[call][1]
                yield call.lineno, origin, mode, value


def discover(files):
    counts, excluded, origins = Counter(), Counter(), Counter()
    rows = {}
    found = set()
    for path, raw in files.items():
        is_test = PurePosixPath(path).name.startswith("test_")
        chosen = suite(path) in SUITES
        counts[("selected" if chosen else "other") + ("_tests" if is_test else "_support")] += 1
        if not chosen:
            continue
        found.add(suite(path))
        tree, _, _ = reference(raw, "exec", ast.PyCF_ONLY_AST)
        if tree is None:
            counts["unparsed_files"] += 1
            continue
        for line, origin, mode, value in extract(path, tree):
            counts["candidates"] += 1
            if origin in {"options", "doctest-skip"}:
                excluded[origin] += 1
            elif mode not in MODES:
                excluded["mode"] += 1
            elif not isinstance(value, (str, bytes)):
                excluded["dynamic_or_non_source"] += 1
            else:
                try:
                    payload = value if isinstance(value, bytes) else value.encode()
                except UnicodeEncodeError:
                    excluded["surrogate"] += 1
                    continue
                key = (mode, type(value).__name__, digest(payload))
                rows.setdefault(key, (value, []))[1].append((path, line, origin))
                origins[origin] += 1
    require(found == SUITES, SUITES - found)
    require(sum(origins.values()) + sum(excluded.values()) == counts["candidates"], counts)
    return dict(counts=counts, suites=len(found), origins=origins, excluded=excluded,
                occurrences=sum(origins.values()), distinct=len(rows)), rows


def eval_neighbors(fixtures):
    # builtin_eval strips leading ASCII spaces and tabs before the
    # Py_eval_input parse. Retain the original compile(..., "eval")
    # population in full, and deduplicate the changed neighbours here.
    rows = {}
    for (mode, kind, _), (source, sites) in fixtures.items():
        hits = [site for site in sites if site[2] in {"eval", "formatted"}]
        if not hits:
            continue
        require(mode == "eval", sites)
        trimmed = source.lstrip(b" \t" if isinstance(source, bytes) else " \t")
        if source != trimmed:
            key = (mode, kind, digest(trimmed if isinstance(trimmed, bytes) else trimmed.encode()))
            rows.setdefault(key, (trimmed, []))[1].extend(hits)
    return rows
