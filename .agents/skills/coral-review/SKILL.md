---
name: coral-review
description: Independently challenge a Coral task, benchmark, gate or milestone before integration.
---

# Independent review

Use a worker other than the implementer. Read the [brief](../../../docs/templates.md) and inspect the actual diff against its stated base.

1. Trace a new edge case against the pinned reference without consulting the author's expected output. Check for hidden CPython delegation, fixture-dependent behavior, ignored errors and stale generated tests.
2. Recompute [ledger](../../../docs/parity.md) totals including gaps. Inspect deleted or weakened checks. For each new gate, demonstrate the defect in a disposable copy or isolated fixture and require a specific failure. Record blind spots.
3. Rerun the relevant [workflow](../../../docs/workflow.md) commands. Check version pins, actual execution counts, native entry point, file mode and benchmark fairness. Confirm any performance conclusion holds on matched outputs.
4. Report blocking findings with path, case and reproduction. Record remaining risks and an explicit accept or revise decision. Leave queue acceptance and publication to the coordinator.
