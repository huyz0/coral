# Reusable worker briefs

## Dispatch

```text
Task ID, owner, independent reviewer and base SHA:
Plan section and completed dependencies:
Observable behavior and explicit exclusions:
Read these pinned sources and existing findings:
Owned write paths and shared interface decisions:
Failing example, expected result and boundary cases:
Required commands, workload and pass conditions:
Return findings path and ledger delta. Report blockers. No independent push.
```

## Findings and handoff

Copy into `docs/findings/<task>.md`. Link from the [queue](queue.json) and [ledger](parity.md) as appropriate.

```text
# Task ID and behavior
Base SHA / patch identity / observed platform and exact tool versions:
Original hypothesis and source links:
Smallest counterexample, expected vs actual, prior failing output:
Change, alternatives rejected, files, contracts and rollback boundary:
Reproduction commands, fixtures, seed and input digest:
Per surface: total / executed / matched / different / unsupported / skipped / untested:
Performance: workload, controls, raw report location, median and spread, caveats:
Limitations, named gaps, blockers, next owner and unlock conditions:
Independent reviewer, tested revision, adversarial case, rerun results and decision:
```

## Coordinator update

Report what changed, which checks passed or failed, what remains untested, performance uncertainty, publication SHA if applicable and the next eligible task. Ask the maintainer for decisions only where requirements, risks or scope genuinely diverge.
