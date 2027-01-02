# M1-13 source fidelity exit audit

Base `30ae4fb0291f5f63d3155d50d629ef938a554727`. The original
[twelve work packages](../plans/m1.md) remain complete. This separate
audit follows the [milestone criteria](../plan.md) across their boundaries.
Keep [the earlier qualification](m1-12-qualification.md) as historical
evidence. Its limitations remain visible until independently resolved.

## Source observations

The [reachability checks](m1-12-reachability.md) preserve every inventory
member. The source counts are 585/587 grammar alternatives, 655/807 schema
states and 62/70 token labels. The other two productions are shadowed by
ordered choice. The 119 absent integers and 33 empty sequences have direct
construction checks. The byte-token API cannot emit the eight internal
labels. No isolated action, construction or internal label earns source
credit.

The strict scanner, public tokenizer and compiler answer different questions.
The 48 map cases now include three comment recovery cases. Of 108 original
tokenizer inputs, 106 supply streams with 753 records. Two fail in the
reference tokenizer. Of 51 distinct authored qualification inputs, 50
supply streams with 543 records. One has no reference stream. Retain all
three exceptions as separate observations. The field retry set keeps all
36 streams, including 12 that the strict scanner still refuses. Signature,
field and layout negatives continue to run independently.

## Earlier refusal inventories

[Foundations](../../tests/frontend/qualification/foundations.py) imports
the original cases. It compares all 143 M0 parser inputs through the wider
frontend. The 135 legal inputs include assignment, power, a float and a
129-step unary chain that the restricted evaluator cannot run. The eight
syntax errors require full exception records under both masks. Preserve
the M0 tree and CLI expectations unchanged.

For eval, simple statements, compound statements, definitions, imports and
patterns, retain respectively 176, 104, 111, 83, 92 and 106 syntax
refusals. The selection includes nine explicit flag requests compared
through the configured mode adapter. Preserve each original group and
count cross-group overlaps per inventory. The diagnostic replay adds 18
numeric f-string probes and eight NUL precedence probes. The earlier tree
comparisons still exclude invalid inputs because no reference tree exists.

The first diagnostic sweep found 80 differences among unflagged inputs
before correction. Examples include a decimal literal exceeding the 4,300
digit conversion limit, the span of a grouped annotation target, an
invalid complex pattern, the spelling of a normalized conversion name,
and trailing whitespace in interactive input. A second sweep found one
remaining interactive margin mismatch. The replay parser now consults a
fresh scanner for that margin. The mode adapter groups the 18 flagged
observations into two VM tests to retain the harness minimum of two tests.

## Modes, flags and warnings

[Mode diagnostics](../../tests/frontend/qualification/mode_diagnostics.py)
preserve all 1,938 requests plus two feature-selector argument errors.
There are 1,260 successful requests and 680 exceptions. Of these errors,
652 previously had only generic refusals, 26 were context failures and
two came from the wrapper. Another 727 probes exercise boundaries,
caller flags, signed masks and optimization arguments. The adapter
projects the relevant argument behavior in Blood. Python object wrappers
and running caller frames remain runtime work.

[Warning events](../../tests/frontend/qualification/warning_events.py)
check category, message, position, ordering and escalation for 118
examples with two masks and six filters. The original 36 observations and
five deliberate perturbations remain separate. Source-level warning
comparison does not implement the runtime warnings module.

## Reproduction

Use Blood 0.0.25, Clang 19.1.7 and CPython 3.12.16 for the oracle.
Bootstrap with `scripts/setup-blood.sh`. Run `scripts/coral doctor`,
`scripts/coral docs`, `scripts/coral check`, `scripts/coral verify`,
`scripts/coral bench` and `scripts/coral qualify` separately on clean
sources. Keep the [upstream discovery](m1-12-upstream.md) and reachability
replays in the isolated workspace with the pinned source distribution.
The oracle never supplies execution services to Coral.
