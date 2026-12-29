---
name: coral-semantics
description: Implement or diagnose a Python language behavior in Coral with independent CPython differential tests.
---

# Semantic development

1. Identify the observable and upstream anchor in the [plan](../../../docs/plan.md). Pin the case ID, mode, exact bytes and source location. Keep the oracle independent of the Blood implementation.
2. Produce a positive, rejection, nearby boundary and deterministic generated family where applicable. For a valid source compare token tuples with tokenize. Compare AST fields and UTF-8 byte spans separately. Call compile for rejection including context checks. Never execute arbitrary input. For runtime tests compare stdout, stderr and exit, including effects before failure.
3. Demonstrate a failing example. Implement in Blood. Keep unsupported valid cases explicit. Avoid special-casing fixture strings. Run `scripts/coral check`, area comparisons and `scripts/coral verify`. Verify native file mode where relevant. Check whether the new cases actually ran.
4. Fill [findings](../../../docs/templates.md), update [parity](../../../docs/parity.md) and assess the measured workload. Return one minimized discrepancy for every remaining failure class.
