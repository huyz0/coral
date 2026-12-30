"""Index ordered top-level alternatives in a local, pinned Grammar/python.gram."""
import collections
import hashlib
from pathlib import Path
import re
import sys

GRAMMAR = "efc77bdaffa4816c7e98e44396679d97d19a3a357b61d20790806317343fa7e6"
INDEX = Path(__file__).with_name("grammar.tsv")
# No grammar bodies or semantic actions are distributed. Witnesses mean
# syntax by inspection, never PEG instrumentation or unique branch hits.
ROOTS = {"file": "m2-crlf", "interactive": "root-27-single", "eval": "root-29-eval",
         "func_type": "function-0"}
DISPATCH = {"simple_stmt": (28, 14, 29, 0, 19, 24, 27, 23, 25, 22, 1, 26, 20, 21),
            "compound_stmt": (12, 10, 13, 17, 16, 32, 18, 15)}
# Positive exec inputs in recovery.name_ranges. The pinned fingerprint
# checks full trees and token records before they can serve as witnesses.
STRING_ARMS = {
    ("atom", 1): 1, ("atom", 5): 0, ("string", 1): 0, ("strings", 1): 2,
}
# Separate non-name fields checked by recovery.debug_fields.
DEBUG_ARMS = {
    ("fstring", 1): 0, ("fstring_middle", 1): 0, ("fstring_middle", 2): 0,
    ("fstring_replacement_field", 1): 0, ("fstring_conversion", 1): 0,
    ("fstring_full_format_spec", 1): 0, ("fstring_format_spec", 1): 0,
    ("fstring_format_spec", 2): 1,
}
HEADER = re.compile(r"^([a-z_]\w*)(?:\[[^]]+\])?\s*(?:\(memo\))?\s*:")
# Quotes and comments precede punctuation so pipes inside strings, comments,
# lookahead groups, brackets and C actions never start new alternatives.
LEX = re.compile(r'''#[^\n]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[a-zA-Z_]\w*|\S''')


def extract(raw):
    if hashlib.sha256(raw).hexdigest() != GRAMMAR:
        raise ValueError("expected CPython v3.12.16 Grammar/python.gram")
    rules = {}
    depth = braces = 0
    for lineno, text in enumerate(raw.decode().splitlines(), 1):
        if lineno < 86:
            continue
        if match := HEADER.match(text):
            name = match[1]
            if name in rules or depth or braces:
                raise ValueError((name, lineno))
            alternatives = rules[name] = []
            current = None
            text = text[match.end():]
        for token in LEX.findall(text):
            if token.startswith("#"):
                break
            if token == "{":
                braces += 1
            elif token == "}":
                braces -= 1
            elif braces and token.startswith("RAISE_"):
                current[2] = True
            elif not braces:
                if token == "|" and depth == 0:
                    current = None
                    continue
                if current is None:
                    current = [lineno, False, False]
                    alternatives.append(current)
                if token.startswith("invalid_"):
                    current[1] = True
                depth += int(token in ("(", "[")) - int(token in (")", "]"))
    if depth or braces or len(rules) != 244 or not all(rules.values()):
        raise ValueError("incomplete PEG index")
    for rule, alternatives in rules.items():
        for number, (line, retry, raises) in enumerate(alternatives, 1):
            if rule.startswith("invalid_"):
                kind = "diagnostic"
            elif raises:
                kind = "inline-error"
            elif retry:
                kind = "retry-reference"
            else:
                kind = "ordinary"
            if rule in DISPATCH:
                witness = f"root-{DISPATCH[rule][number-1]}-exec"
            elif (rule, number) in DEBUG_ARMS:
                witness = f"debug-{DEBUG_ARMS[rule, number]}"
            elif (rule, number) in STRING_ARMS:
                witness = f"name-{STRING_ARMS[rule, number]}"
            else:
                witness = ROOTS.get(rule, "-")
            yield f"{rule}\t{number}\t{line}\t{kind}\t{witness}\n"


def inventory(rows):
    seen = collections.Counter()
    kinds = collections.Counter()
    examples = {r["key"]: r for r in rows}
    for record in INDEX.read_text().splitlines():
        rule, number, line, kind, name = record.split("\t")
        seen[rule] += 1
        if seen[rule] != int(number) or int(line) < 86:
            raise ValueError(record)
        if name != "-" and examples[name]["ast"] != "match":
            raise ValueError("missing inspected witness: " + record)
        kinds[kind] += 1
        kinds["witness" if name != "-" else "untraced"] += 1
    return dict(rules=len(seen), **kinds)


if __name__ == "__main__":
    sys.stdout.writelines(extract(Path(sys.argv[1]).read_bytes()))
