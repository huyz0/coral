"""Record concrete runtime field witnesses only after complete AST comparison."""
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAPSHOT = HERE / "qualification" / "fields.tsv"


class Witnesses(dict):
    def __init__(self):
        super().__init__()
        self.examples = {}

    def record(self, value, key):
        tag = value["node"]
        for section in ("fields", "attributes"):
            for member, item in value[section].items():
                if item == {"missing": True}:
                    raise ValueError(f"missing {tag}.{member}")
                state = ("absent" if item is None else "empty" if item == [] else "present")
                self.examples.setdefault((tag, section, member, state), key)

    def records(self):
        schema = (HERE/"3.12.16.asdl").read_text().replace("\n    ", " ")
        for line in schema.splitlines():
            base, rhs = line.split(" = ")
            choices, _, attrs = rhs.partition(" attributes ")
            for choice in choices.split(" | "):
                name, _, fields = choice.partition("(")
                tag = name or base
                yield f"{tag}\tclass\t{base}\t-\tobserved\t{self[tag]}\n"
                for part, spec in (("fields", fields), ("attributes", attrs)):
                    if not spec:
                        continue
                    for field in spec.strip("()").split(", "):
                        typ, member = field.split()
                        states = (("empty", "present") if typ.endswith("*") else
                                  ("absent", "present") if typ.endswith("?") else ("present",))
                        if not any((tag, part, member, s) in self.examples for s in states):
                            raise ValueError(f"no witness for {tag}.{member}")
                        for state in states:
                            key = self.examples.get((tag, part, member, state), "-")
                            yield f"{tag}\t{part}\t{member}\t{typ}\t{state}\t{key}\n"

    def check(self):
        rows = list(self.records())
        if "".join(rows) != SNAPSHOT.read_text():
            raise ValueError("ASDL field witnesses changed")
        totals = Counter()
        for row in rows:
            _, section, _, _, state, key = row.rstrip().split("\t")
            if state in ("observed", "present"):
                totals[section] += 1
            if key == "-":
                totals["unobserved_states"] += 1
            else:
                totals["observed_states"] += 1
        return dict(totals)
