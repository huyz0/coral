"""Validate Coral's task graph, evidence accounting and local documentation routes."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def check_queue(tasks, planned):
    require(isinstance(tasks, list) and tasks, "empty queue")
    board = {}
    for t in tasks:
        require(set(t) == {"id", "title", "needs", "owner", "status", "evidence"}, "task keys")
        key = t["id"]
        require(re.fullmatch(r"M\d+-\d{2,}", key) and key not in board, f"duplicate or invalid {key}")
        require(isinstance(t["title"], str) and t["title"].strip(), f"{key} title")
        deps = t["needs"]
        require(isinstance(deps, list) and len(set(deps)) == len(deps), f"{key} dependencies")
        state, owner, evidence = t["status"], t["owner"], t["evidence"]
        require(state in {"queued", "active", "review", "blocked", "done"}, f"{key} state")
        if state in {"queued", "done"}:
            require(owner is None, f"{key} must release owner")
        else:
            require(isinstance(owner, str) and owner.strip(), f"{key} requires owner")
        if state in {"review", "blocked", "done"}:
            require(isinstance(evidence, str) and re.fullmatch(r"findings/[\w.-]+\.md", evidence)
                    and (DOCS / evidence).is_file() and key in (DOCS / evidence).read_text(),
                    f"{key} requires findings naming this task")
        else:
            require(evidence is None, f"{key} unexpected evidence")
        board[key] = t
    require(set(board) == set(planned) and len(planned) == len(board), "queue and plan IDs differ")
    ready = []
    seen = set()
    visiting = set()

    def visit(key):
        require(key in board, f"missing dependency {key}")
        require(key not in visiting, f"dependency cycle at {key}")
        if key in seen:
            return
        visiting.add(key)
        for dep in board[key]["needs"]:
            visit(dep)
        visiting.remove(key)
        seen.add(key)

    for key, t in board.items():
        visit(key)
        unlocked = all(board[d]["status"] == "done" for d in t["needs"])
        if t["status"] == "queued" and unlocked:
            ready.append(key)
        require(unlocked or t["status"] in {"queued", "blocked"}, f"{key} premature start")
    return ready


def check_counts(ledger):
    rows = []
    for line in ledger.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if cells[0] == "Surface" or cells[0].startswith("---"):
            continue
        require(len(cells) == 7, f"invalid parity row {line}")
        rows.append(cells[0])
        if cells[2:] == ["unknown"] * 5:
            continue
        require(re.fullmatch(r"\d+ / \d+", cells[2]) and all(c.isdecimal() for c in cells[3:]),
                f"invalid counts {cells[0]}")
        matched, total = map(int, cells[2].split(" / "))
        require(total > 0 and matched + sum(map(int, cells[3:])) == total, f"bad total {cells[0]}")
    require(rows and len(rows) == len(set(rows)), "missing or duplicate parity rows")


def check_links():
    pages = [ROOT / "AGENTS.md", ROOT / "README.md", *DOCS.rglob("*.md"),
             *(ROOT / ".agents/skills").glob("*/SKILL.md")]
    for page in pages:
        for link in re.findall(r"\]\(([^)\s]+)\)", page.read_text()):
            if link.startswith(("https://", "http://", "#")):
                continue
            target = (page.parent / link.partition("#")[0]).resolve()
            require(target.is_relative_to(ROOT) and target.exists(), f"{page.name}: broken link {link}")
    return len(pages)


def self_test():
    fixture = [dict(id="M1-01", title="sample", needs=[], owner=None, status="queued", evidence=None)]
    require(check_queue(fixture, ["M1-01"]) == ["M1-01"], "ready task omitted")
    for bad in (dict(needs=["M1-01"]), dict(needs=["M1-02"]), dict(status="active"),
                dict(status="done"), dict(status="invented")):
        row = deepcopy(fixture[0])
        row.update(bad)
        try:
            check_queue([row], ["M1-01"])
        except ValueError:
            continue
        raise ValueError(f"accepted invalid task {bad}")
    try:
        check_counts("| bad | sample | 5 / 5 | 1 | 0 | 0 | 0 |")
    except ValueError:
        return
    raise ValueError("accepted inconsistent total")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ready", action="store_true", help="list available tasks and plan sections")
    args = parser.parse_args()
    self_test()
    tasks = json.loads((DOCS / "queue.json").read_text())
    planned = []
    for plan in (DOCS / "plans").glob("m[0-9]*.md"):
        planned.extend(re.findall(r"^## (M\d+-\d{2,})\b", plan.read_text(), re.M))
    ready = check_queue(tasks, planned)
    check_counts((DOCS / "parity.md").read_text())
    count = check_links()
    print(f"OK: {count} pages, {len(tasks)} tasks, {len(ready)} ready, parity totals, 6 negative controls")
    if args.ready:
        for task in tasks:
            key = task["id"]
            if key in ready:
                print(key, task["title"], f"docs/plans/{key.split('-')[0].lower()}.md", f"heading {key}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, TypeError, ValueError, KeyError) as error:
        sys.exit(f"docs check failed: {error}")
