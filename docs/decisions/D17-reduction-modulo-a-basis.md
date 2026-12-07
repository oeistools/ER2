# D17 — Reduction modulo a basis

**✅ Resolved (2026-09-20): `reduce(f, G)`, the remainder.**
The name PLAN.md task 6 asks for, with the standard mathematical meaning: "reduce `f` modulo
`G`" is the normal form, so `reduce(x^2 + y^2, G)` is `1`, not `([x + y, 1], 1)`. It is safe as
a prelude name because `reduce` is not a Python 3 builtin (it is `functools.reduce`, and an
`import` of that shadows the prelude as usual). SymPy's `G.reduce(f)` still gives the quotients
alongside the remainder. Rejected: SymPy's `([quotients], remainder)` shape, which makes the
common case `reduce(f, G)[1]`, and `normal_form`, which departs from the plan's name.
