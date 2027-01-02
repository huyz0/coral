# Coral development map

**Targets** · Complete CPython 3.12.16 compatibility and very high native performance. Execution covers bounded arithmetic and selected inert files. Frontend comparisons cover a wider range of programs.

| Question | Start here |
| --- | --- |
| What comes next? | [Roadmap](plan.md), [M2 execution results](findings/m2-execution.md) and [M3 recovery](plans/m3.md) |
| What can I start today? | [Task queue](queue.json) and [AI development workflow](workflow.md) |
| Which behaviors work? | [Compatibility ledger](parity.md) and [bootstrap findings](findings/bootstrap.md) |
| Which upstream surfaces define the frontend? | [Frontend research](research/frontend.md) |
| How will Coral support JIT compilation? | [MJ milestone](plans/jit.md), [M1 frontend](plans/m1.md), [M2 execution](plans/m2.md), [M3 recovery](plans/m3.md) |
| Which modules should move to Blood? | [M5 port priorities and gates](plans/m5.md) |
| Which JIT approach should we test first? | [J0 feasibility review](research/jit.md) |
| How will we measure speed? | [Performance plan](plans/performance.md) |
| Which frontend workloads qualify for timing? | [SCALE inputs and exclusions](findings/frontend-workloads.md) |
| How do I hand work off? | [Brief and review templates](templates.md) |
| Where are the statement references? | [STMT reproduction and review](findings/statement-oracle.md) |
| How do exception handler forms compile? | [Handler references](findings/handler-oracle.md) |
| Which scope errors appear only at compilation? | [Scope references](findings/scope-oracle.md) |
| Which statement grammar cases remain uncovered? | [Statement grammar map](findings/statement-grammar-map.md) |
| How does file decoding differ from compiling bytes? | [Source codec research](research/source-codecs.md) |
| How do entry modes and compiler flags differ? | [MODES references and limits](findings/frontend-modes.md) |
| What did independent qualification establish? | [M1-12 results, limits and M2 handoff](findings/m1-12-qualification.md) |
| How do we reproduce syntax errors? | [DIAG references and review](findings/diagnostic-oracle.md) |
| What does each worker need? | [Project rules](../AGENTS.md), [semantic work](../.agents/skills/coral-semantics/SKILL.md), [performance](../.agents/skills/coral-performance/SKILL.md), [review](../.agents/skills/coral-review/SKILL.md) |

Keep plans in `plans/` with dependencies and exit tests, research in `research/` with pinned sources and options, and findings in `findings/` with commands, observations, limitations and decisions. Link new pages here or from an area plan. The ledger holds current facts. Findings retain historical evidence.
