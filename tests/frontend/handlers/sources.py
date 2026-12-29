"""Trusted public handler probes. Each source runs in both entry modes."""


def sources():
    start = "try: run()\n"
    other = "else: done()\n"
    final = "finally: close()\n"
    for family, keyword in (("plain", "except"), ("star", "except*")):
        # A decomposed alias and an astral assignment target and use.
        head = start + f"{keyword} (\n    pkg.É,\n    Fault,\n) as e\u0301:\n    𝑥 = é; log(𝑥) # tail\n"
        for tail, clauses in (("none", ""), ("else", other), ("final", final),
                              ("both", other + final)):
            yield f"{family}-{tail}", (head + "# gap\n" + clauses).replace("\n", "\r\n")

        clause = f"{keyword} É: recover()\n"
        for name, header in (
            ("comma", "É, F"), ("attr", "É as obj.x"), ("tuple", "É as (x,y)"),
            ("empty-as", "É as"), ("keyword", "É as for"),
        ):
            yield f"{family}-{name}", start + f"{keyword} {header}: pass\n"
        yield f"{family}-debug", start + f"{keyword} É as __debug__: pass\n"
        yield f"{family}-global", start + f"{keyword} É as err:\n    global err\n"
        yield f"{family}-orphan", clause
        yield f"{family}-late", start + clause + other + clause
        yield f"{family}-after-final", start + final + clause
        yield f"{family}-outer-break", f"while ok:\n    try: run()\n    {keyword} É: break\n"
        yield f"{family}-outer-continue", f"for x in xs:\n    try: run()\n    {keyword} É: continue\n"
        yield f"{family}-nested-return", (
            f"def f():\n    try: run()\n    {keyword} É:\n"
            "        try: retry()\n        finally: return value\n"
        )
        yield f"{family}-multi", start + clause + f"{keyword} F as err: raise G from err\n"
        yield f"{family}-trailing", start + clause + "next_step()\n"

    for name, prefix, header in (
        ("try", "", "try"),
        ("plain", start, "except É as é"),
        ("bare", start, "except"),
        ("star", start, "except* É as é"),
        ("else", start + "except: raise\n", "else"),
        ("final", start, "finally"),
    ):
        suffix = final if name == "try" else ""
        yield f"colon-{name}", prefix + header + "\n    run()\n" + suffix
        yield f"indent-{name}", prefix + header + ":\n# gap\nrun()\n" + suffix

    plain = "except E as e: handle(e)\n"
    star = "except* G as g: split(g)\n"
    yield "mixed-forward", start + plain + star
    yield "mixed-reverse", start + star + plain
    yield "bare-star", start + "except *: raise\n"
    yield "bare-before", start + "except: raise\n" + plain
    yield "bare-twice", start + "except: raise\nexcept: pass\n"
    yield "no-clause", start
    yield "no-handler", start + other + final
    yield "else-twice", start + star + other + other
    yield "final-twice", start + final + final
    yield "else-after-final", start + plain + final + other
    yield "orphan-final", final
    yield "orphan-else", other
    yield "bare-else", start + "except: raise\n" + other
    yield "nested-eof", (
        "try:\n    try: run()\n    except* E: recover()\n    else: ok()\n"
        "except F:\n    try: retry()\n    finally: close()\nelse: done()\nfinally: finish()"
    )
    yield "inner-plain", start + "except * É:\n    try: retry()\n    except: raise\n"
    yield "inner-loop", start + "except* E:\n    for x in xs:\n        if x: continue\n        break\n"
    yield "inner-def", start + "except* E:\n    def f(): return value\n"
    yield "star-tail-return", (
        "def f():\n    try: run()\n    except* E: pass\n    else: return ok\n    finally: return end\n"
    )
    yield "nonlocal", (
        "def f():\n    try: run()\n    except* E as err:\n"
        "        def g():\n            nonlocal err\n            return err\n"
    )
    yield "await-handler", start + "except E: await recover()\n"
    yield "async-handler", "async def f():\n    try: run()\n    except E: await recover()\n"
