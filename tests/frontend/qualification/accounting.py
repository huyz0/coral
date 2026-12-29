"""Count inputs within a fixed interface and flag lane, retaining path evidence."""
from collections import Counter, defaultdict

from probe import require


def distinct(rows):
    # Fixed filename, minor, optimization and pair of masks within this run.
    # func_type has the AST lane only. Never merge different modes.
    groups = defaultdict(list)
    for row in rows:
        groups[row["mode"], row["sha256"]].append(row)
    overlaps = []
    unique = []
    for members in groups.values():
        first = members[0]
        unique.append(first)
        if len(members) > 1:
            labels = [[r["group"], r["key"]] for r in members]
            overlaps.append(labels)
            for other in members[1:]:
                require(dict(other, group=first["group"], key=first["key"]) == first,
                        f"conflicting duplicate outcomes {labels}")
    return unique, overlaps


def counts(rows):
    result = dict(inputs=len(rows), byte_strings=len({r["sha256"] for r in rows}),
                  bytes=sum(r["size"] for r in rows), modes=Counter(r["mode"] for r in rows),
                  records=sum(r.get("records", 0) for r in rows))
    for name in ("ast", "code", "syntax", "diagnostic", "file", "command", "tokens"):
        # Null diagnostics on successful inputs are outside exception totals.
        result[name] = Counter(r[name] for r in rows if name in r
                               and (name != "syntax" or not r["parsed"])
                               and (name != "diagnostic" or r["compiled"] is False))
    return result


def token_inputs(rows):
    # Public tokenization sees bytes only. A single source can compile in
    # several modes, each of which triggers another check of the same stream.
    streams = {}
    for r in rows:
        if "tokens" in r:
            item = (r["tokens"], r.get("records", 0), r.get("kinds", []))
            require(streams.setdefault(r["sha256"], item) == item, "conflicting token results")
    return dict(inputs=len(streams), results=Counter(v[0] for v in streams.values()),
                records=sum(v[1] for v in streams.values()))


def census(rows, selected, full):
    unique, overlaps = distinct(rows)
    # Keep original and edited paths separate even though keys are shared.
    result = dict(overlaps=overlaps)
    for group in (("stdlib", "mutation") if full else ("authored",)):
        members = [r for r in rows if not full or r["group"] == group]
        inputs = [r for r in unique if not full or r["group"] == group]
        result[group] = dict(executions=counts(members), distinct=counts(inputs),
                             token_sources=token_inputs(members))
    vm, _ = distinct(selected)
    result["vm_distinct_requests"] = sum(1 if r["mode"] == "func_type" else 2 for r in vm)
    return result


def check(rows, selected, full, expected):
    actual = census(rows, selected, full)
    require(actual == expected, f"qualification accounting changed {actual}")
    # Preserve totals while swapping one repeated observation's membership.
    group, key = actual["overlaps"][0][-1]
    victim = next(i for i, r in enumerate(rows) if (r["group"], r["key"]) == (group, key))
    altered = rows.copy()
    altered[victim] = dict(rows[victim], key="changed-label")
    require(census(altered, selected, full) != expected, "lost overlap identity")
    altered[victim] = dict(rows[victim], diagnostic="changed")
    try:
        distinct(altered)
    except ValueError as error:
        require(str(error).startswith("conflicting duplicate outcomes"), str(error))
    else:
        raise ValueError("conflicting duplicates silently collapsed")
    return actual
