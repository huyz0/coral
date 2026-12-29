# AI development workflow

The maintainer sets priorities and resolves product choices in the main conversation. The coordinator owns setup, assignment, integration and reporting. Reuse one implementation thread for related investigation and development and one independent reviewer for the same work. A new worker should be able to restart from Git and the [queue](queue.json) without chat history.

## Start a wave

1. Read [project rules](../AGENTS.md), [plan](plan.md), [ledger](parity.md) and adjacent findings. Record the starting SHA with `git rev-parse HEAD`. Inspect `git status --short`. Keep unrelated changes intact.
2. Inspect test sources first. Use only trusted fixtures on this host. Run `scripts/coral doctor` and `python3 scripts/check_docs.py --ready`. Ready means queued with all dependencies done. The queue holds the current actionable plan, initially [M1](plans/m1.md). For a new milestone add a plan under `docs/plans/mN.md` with level-two task ID headings and matching rows together.
3. The coordinator groups related [briefs](templates.md) under a persistent owner. Activate each task only when its dependencies clear. For queued implementation, record a unique worker label in `owner` and move the task to `active`. Reserve disjoint write paths and a single editor for shared interfaces. Let other workers propose patches for shared files. Use one isolated checkout per thread. Never share a generated suite or build directory between parallel runs.
4. Check [existing assignments](plans/parallel.md) and pending work before resuming a thread. Fold small research and fixture tasks into the relevant assignment. Record each brief separately without advancing the task it will support.

## Freeze, review and integrate

1. The owner freezes the base SHA, candidate SHA, path list, verified Git bundle and evidence checksums. The independent reviewer never implements the candidate. For each revision, freeze fresh held-out fixtures before inspecting the change, replay earlier failures and test that exact SHA in isolation. Record ACCEPT or REVISE with evidence and explicit gaps. Keep unused cases private.
2. Return concrete failures to the owner. Preserve the original candidate and require a new verdict on the corrected SHA. Keep partial increments active until all acceptance criteria pass.
3. The coordinator integrates one accepted change at a time on verified main. Preserve intervening work, resolve shared files, rerun affected consumers and apply the existing verification and performance gates. Material behavior changes require renewed independent review. Publish only the tested tree and confirm the remote SHA and tree.
4. Record findings and the published SHA. Dot keeps both threads between slices and archives each only after the full assignment and follow-ups are complete and verified publication is recorded. Preserve evidence, keep the coordinator open and leave unresolved or continuing owners active. Recheck the queue before resuming the next brief.

## State and recovery

| Status | Owner | Evidence field | Next step |
| --- | --- | --- | --- |
| queued | null | null | coordinator checks dependencies and assigns |
| active | worker | null | produce code, tests, research, findings and ledger delta |
| blocked | responsible worker | findings path | record blocker, exact repro and unlock condition |
| review | implementing worker | findings path | independent worker attempts to disprove the claim |
| done | null | findings path | coordinator accepts after verification and integration |

Use a path like `findings/m1-01.md` relative to docs, naming the exact ID inside. When re-opening a task, retain earlier findings, reset the evidence field for active work and reassess dependent tasks. If a worker disappears, inspect its diff and reports against the base SHA before reassignment. Never silently discard work or count a timeout as success. Split large tasks before claiming them. Update dependent IDs, plans and queue together.

## Work and review

- Start with an upstream example or counterexample. Write the failing comparison, implement the smallest useful Blood change, then run focused and full checks. Preserve the failing case as a regression. Pin generators and compare the same inputs. Measure before optimizing and rerun correctness afterward. Give any unmeasured workload a follow-up with a clear reason.
- `scripts/coral docs` checks local Markdown file links, task IDs, dependencies, states, evidence paths and numeric ledger sums. Six negative controls exercise cycle, missing dependency, missing owner, missing evidence, invalid status and bad totals. It cannot assess prose, fragments, external links, inventory completeness, reviewer independence or a claimed benchmark. A reviewer checks these.
- `scripts/coral check` is the fast loop. `scripts/coral verify` validates integration, including VM and native checks. `scripts/coral bench` measures startup-inclusive CLI samples. Run separate area workloads for performance decisions. See [measurement](plans/performance.md). For docs-only edits, the docs check and a reader walkthrough suffice.
- Retain raw reports locally. Use `--report build/reports/NAME.json` with distinct names per run, e.g. `scripts/coral verify --report build/reports/m1-03-review.json`. Summarize reproducible evidence in tracked findings. Keep generated binaries, local paths, secrets and credentials out of submissions.
- An independent reviewer runs the [review procedure](../.agents/skills/coral-review/SKILL.md). Mark corrections active again until the repro passes. Integrate disjoint changes in dependency order and rerun checks on the combined tree. If a check is red, report what failed, isolate a fix and withhold completion.
- The maintainer's current workflow is direct to `main` for authorized changes. The coordinator checks the latest remote head, preserves intervening work, publishes only reviewed paths, confirms the remote SHA and compares contents. Workers never push independently. No force push. Use PRs only when the maintainer asks. Releases and deployment require separate authorization.

## Patterns adapted from lucene-rust

The [agent guide](https://github.com/zeroio/lucene-rust/blob/main/AGENTS.md) routes work to narrowly scoped skills. The [port workflow](https://github.com/zeroio/lucene-rust/blob/main/.agents/skills/port-workflow/SKILL.md) establishes correctness before tuning. The [fixture practice](https://github.com/zeroio/lucene-rust/blob/main/.agents/skills/differential-testing/SKILL.md) generates truth from an independent implementation. The [ledger](https://github.com/zeroio/lucene-rust/blob/main/docs/parity.md) and [maintenance rules](https://github.com/zeroio/lucene-rust/blob/main/.agents/skills/parity-tracking/SKILL.md) keep current facts beside the code. Coral uses these patterns at Python behavior boundaries. Java class counts and format byte compatibility would give a misleading denominator for a language runtime.
