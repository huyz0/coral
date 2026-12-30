# Coral contributor guidance

- Implement the interpreter and runtime in Anomaly Blood; do not invoke or link CPython to execute user programs. CPython is a reference and test oracle only.
- Start by reading README and the pinned Blood documentation. The reference release is CPython 3.12.16 and Blood 0.0.25. Do not silently update either; version changes need a discrete compatibility task.
- Every semantic feature needs independent CPython differential tests (positive, negative, boundary and generated inputs as appropriate). Report total tested, differences, unsupported cases and skips; never count unsupported behavior as passing full parity.
- Preserve existing tests. Run Blood checks, VM tests and the CPython oracle harness. Run native CLI differential tests whenever a native compiler is available. Keep CLI, VM, stdlib and ABI evidence separate; no performance or compatibility claims without measurements.
- Build an explicit coverage ledger as implementation expands. Use the upstream CPython regression suite only in an isolated, controlled test workspace. No host-destructive tests, cloud credentials, or untrusted user code execution.
- Keep tests deterministic and fixture generation reproducible. Review milestones independently before release; do not publish, push or deploy without approval. 

## AI development routes

Targets are **100% CPython compatibility and very high performance**. Track them from the first slice. Read the [development map](docs/README.md) and [workflow](docs/workflow.md). Keep the main conversation for setup, decisions and coordination. Assign implementation and independent review to separate worker threads. Only the coordinator integrates approved changes directly on main. No PR unless requested, no force push.

- [Semantic development](.agents/skills/coral-semantics/SKILL.md) for interpreter changes. Update the [ledger](docs/parity.md) in the same change.
- [Performance](.agents/skills/coral-performance/SKILL.md) for profiling and optimization.
- [Independent review](.agents/skills/coral-review/SKILL.md) before accepting a slice.
- Use `scripts/coral doctor` for prerequisites, `scripts/coral check` for iteration and `scripts/coral verify` for integration. Run `scripts/coral docs` for docs alone and `scripts/coral bench` for startup measurements.

## Persistent cloud threads

- Keep the coordinator open. Ask Dot to reuse one visible Coral implementation thread and one separate independent review thread across related slices and tasks. Check assignments and pending handoffs before resuming. Use the [execution plan](docs/plans/parallel.md) for exceptions.
- Give each feature and shared file one writer. Use isolated checkouts, build outputs and caches. Keep one parser implementation. Return proposed changes to other owners separately.
- The reviewer must never implement the candidate. Freeze every candidate and its evidence. Before inspecting each revision, freeze fresh private probes. Replay prior failures and record an independent verdict on the exact commit, including corrections.
- Only the coordinator integrates accepted changes serially, verifies the combined tree and confirms the published SHA. Keep owners across slices. Archive only after the broader assignment and follow-ups are complete and verified publication and evidence are recorded.

## Recoverable handoffs

At every candidate freeze, independent verdict and integration, save a private
archive in the user's Library outside the cloud computer. Include the exact
base, commit and tree, reproduction steps, reports and a SHA-256 manifest.
Include a restorable Git bundle for unpublished commits. Keep held-out inputs
in the private review archive. Exclude credentials, caches and third-party
corpora. Download each archive into a fresh directory, compare its SHA-256,
check all manifest entries and verify any bundles against the recorded base.
Give Dot the file ID and digest privately before advancing. After a rollback,
fetch published main first and check what landed before replaying anything.
Reverify the combined tree and keep unverified results out of the ledger.
