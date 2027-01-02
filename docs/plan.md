# Coral development roadmap

**Goal: 100% compatibility with CPython and very high performance.** Run Python programs directly in an independent Blood implementation. Begin with CPython 3.12.16, Blood 0.0.25 and Linux x86-64. A faster answer with different observable behavior fails. Every milestone has both a compatibility gate and a [performance program](plans/performance.md).

## Start here

1. Read the [baseline findings](findings/bootstrap.md), [coverage ledger](parity.md) and [frontend research](research/frontend.md). Run `scripts/coral doctor` and `scripts/coral verify`.
2. Use the [worker workflow](workflow.md) and [queue](queue.json). Dispatch ready tasks from the published queue. Reuse [persistent threads](plans/parallel.md) for related work with one owner per feature and file.
3. Bring the existing arithmetic corpus through the AST before expanding execution. Keep both VM and release CLI checks. Do not silently reinterpret syntax success as executable support.

## Compatibility contract

Build a versioned inventory from the tagged grammar, ASDL, language and library manuals, CLI switches and environment variables, [upstream tests](https://github.com/python/cpython/tree/v3.12.16/Lib/test), built-in signatures, extension headers, exported symbols and observed behavior. Inventory alternatives, error paths, optional dependencies and interactions. For example, a descriptor lookup inside a comprehension during tracing spans object, scope and frame behavior. Keep that interaction as its own case.

For each surface, record the version, build options, OS, architecture, locale, encoding, flags, entry point and enabled dependencies. Start with a single reproducible environment. Add Linux arm64, macOS and Windows, then reconcile every remaining upstream platform and build profile. A missing Blood target remains a documented gap. Establish applicability against the reference, including expected absences. An extension missing only on Coral is unsupported. Record nondeterministic properties, such as unordered results, with justified equivalence rules and preserve raw samples. Do not normalize away meaningful order, paths, warnings or exception text.

Apply [the accounting contract](parity.md) independently to every area. Require complete reviewed inventories, zero mismatches, unsupported cases, skips and untested items in the claimed matrix. Include public and implementation-specific behavior, introspection, serialization, startup, tooling, binary interoperability and failure semantics. Separately publish upstream test discovery, execution and result counts. A green suite cannot prove universal equivalence. Any new counterexample reopens its row. Never average away an incomplete platform.

## Architecture and dependencies

The proposed execution path is bytes → decoded source and locations → tokens → AST → scope analysis → verified instructions → frames and values → host services. Keep the frontend usable without the evaluator. Preserve source locations through instructions, exception tables and frames. Isolate OS access and native extension entry points. Reference generation belongs only in development tooling. Test the compiled executable in a minimal environment without a host Python installation or libpython fallback.

Numbers describe delivery areas. Parallel design and evidence work can begin earlier. Hold a milestone open when it depends on a later component, such as M1 codec coverage or M3 generator finalization. Expand each area into reviewed work packages like [M1](plans/m1.md) before assigning implementation. Require a named owner per shared interface, negative evidence for new gates, a benchmark baseline, independent review with fresh probes and a ledger update for each change.

### M0 • Protect the bootstrap

Freeze the original 115 bounded arithmetic positives, authored rejections and file smoke as regression lanes. Preserve original inputs even when a former rejection becomes executable. In that change migrate its expectation to a pinned positive and record why. Rebuild from clean sources, verify compiler identity, run the harness with a missing prerequisite and a changed expected result. Distinguish a failed tool from a failed semantic case. Record startup samples without extrapolating to general Python performance.

### M1 • Source fidelity

Execute [the twelve frontend work packages](plans/m1.md). Prioritize independent fixtures, byte positions and complete-module parsing. Keep lexical, tree, contextual validation and CLI diagnostics separate. Close only when grammar alternatives and modes, flags, encodings, warnings and error locations are accounted for. Hold out unseen valid modules and invalid mutations for review.

See the [M1 exit audit](findings/m1-exit.md) for the scoped source fidelity decision, retained denominators and downstream limits.

### M2 • Execution core

Follow the [instruction, frame and adaptive data contracts](plans/m2.md).

1. From M1-08, lower constants, expressions and calls to a small stack instruction set with explicit operands, source ranges and stack effects. Verify branch destinations, stack joins, exception entries and constant indices before execution. Run the original arithmetic programs through the new loop. Keep public code-object and disassembly compatibility as a separate obligation.
2. Define handles, ownership and root scanning before allocating graphs. Add singletons, bool and integer promotion, floor division, modulo, shifts, floating point, complex, text and bytes in separate families. Probe `-3//2`, `-3%2`, huge integers, signed zero, embedded NUL and surrogate handling. Compare types, repr, conversion limits, errors and chained side effects.
3. Introduce frame unwinding, exception type and arguments, context and cause, warnings and location rendering. Distinguish syntax-before-execution from runtime failure after prior output. Exit on generic instruction equivalence to pinned transcripts, no truncation or fatal host failures, and verified malformed-instruction rejection.

### M3 • Binding, control and suspension

Follow the [control flow and frame recovery contracts](plans/m3.md).

1. Share a symbol pass with M1 diagnostics. Resolve locals, globals, free and cell variables, comprehensions and class scopes. Check unbound locals versus missing names. Lower short-circuit expressions, loops with else, try/finally, exception groups, with and match. Log the order of observable callbacks.
2. Build argument binding for positional-only, keyword-only, defaults, unpacking and duplicate failures. Test closures capturing loop variables and default evaluation time. Add iteration, generator send/throw/close, delegation, coroutines and suspension across finally. Keep the event loop integration in M6.
3. Check traceback frame order, tracing, profiling, recursion limits and restored exception state on reentry. Exit with correct values, side effects, exceptions and cleanup on normal, exceptional and suspended paths, including generator teardown after M4.

### M4 • Objects, containers and lifetime

1. Bootstrap type and object, then MRO, metaclasses, descriptors, attribute hooks, slots, super and reflected operations. Verify data descriptor precedence, NotImplemented dispatch and class mutation after a cached lookup.
2. Add mutable and immutable containers, slicing, views, iterators, buffer handling, sorting and hashing. Test insertion order after deletion, same-key comparisons, mutation during iteration and exceptions from user equality.
3. Qualify identity, weak references, cycles, finalizers, resurrection and allocation failure. Trace roots in stacks, closures, caches and extension handles. Exit after comparing lifecycle event logs and checking repeated cycles for retained memory. Do not enable speculative lookup without invalidation tests.

### M5 • Imports, library and tools

Follow the [selective Blood port plan](plans/m5.md). Profile shared M2
primitives and qualify each accelerated operation separately from imports
and Python wrappers.

1. Implement startup and import state, specs, finders, loaders, packages, circular imports and rollback after failure. Exercise file, directory, module, zip, stdin and interactive entry points. Track environment isolation, cache formats and bytecode interchange.
2. Inventory pure Python, built-in, frozen and extension modules. Start with codecs, I/O, paths and collections. Follow dependency closures through serialization, regex, numeric libraries, networking, packaging and tooling. Record provenance and redistribution requirements before incorporating upstream data or sources. No delegation to a host interpreter.
3. Run reviewed upstream tests in disposable workspaces with bounded resources, synthetic files, no credentials and controlled services. Compare discovery and skips to the same reference environment. Gate by module, exported symbol and observable behavior, with separate installed-package smoke tests. Keep platform-specific and integration failures visible.

### M6 • Native and concurrent compatibility

1. Begin ABI research before M2 object layout freezes. Separate source rebuilds, stable ABI binaries, version-specific binaries and embedding. Inventory headers, calling conventions, layouts, symbols, ownership and exception conventions. Run identical trusted extension binaries on both implementations in isolated processes. A rebuild alone cannot pass binary compatibility.
2. Stage initialization and shutdown, borrowed references, buffers, callbacks, per-interpreter state, thread attachment and finalization. Exercise reentrant callbacks, reference lifetimes and cleanup on initialization failure.
3. Qualify threads, locks, context variables, async cancellation, signals, child processes and platform loops. Compare allowed event orders and deadlines across repeated schedules. Crashes, deadlocks, leaked resources and unexplained flakes block closure. Require a separate reviewer for native boundaries.

### MJ • Just-in-time compilation

Run [MJ research and qualification](plans/jit.md) alongside the numbered milestones.
M1 preserves locations, M2 defines verified instructions and M3 defines resumable
frames. Profile generic execution, specialize adaptively and prove recovery before
compiling hot regions. Gate object and concurrency optimizations on M4 and M6.
M7 qualifies each enabled tier, including interpreter-only builds.

### M7 • Integrated performance and release qualification

Reproduce the [measurement protocol](plans/performance.md) on clean machines. Run the full matrix with optimizations off and on, compare fresh installation, startup, real workloads, teardown, memory and fault paths. Publish distributions, corpus hashes, failures and missing comparisons alongside the ledger. Verify artifact provenance, licensing, name availability, upgrade and rollback before any release decision. Coral remains the working name. Publication is a separate authorized action.

## Pin changes

Freeze the previous fixtures and benchmark environment. Diff upstream source, grammar, APIs, tests and release notes between exact tags. Generate both sets of expectations in isolation. Label every changed result as intentional drift, regression, tooling error or unresolved. Port and qualify changes in a separate lane, retain historical reports and update pins atomically only after review. Change Blood separately and rerun semantic and performance checks to distinguish toolchain regressions from language changes.
