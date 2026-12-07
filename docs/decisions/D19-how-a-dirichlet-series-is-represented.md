# D19 — How a Dirichlet series is represented

**✅ Resolved (2026-09-20): a `DirichletSeries`
type.** The opposite answer to D18, for a reason worth stating. PARI passes a Dirichlet series
as a bare vector of coefficients, and a Python list cannot carry a `latex()` method, which
§3.6 makes a hard requirement for every mathematical type. It also cannot tell a reader what
it is: `[1, 1, 1, 1]` is a list, `sum n^-s` is a Dirichlet series. And its indexing is wrong —
`a[5]` would be a_6, where the mathematics indexes from 1. A type fixes all three, and gives
`*` and `/` (PARI's `dirmul`, `dirdiv`) their meaning. It stores plain Python coefficients, so
no PARI object outlives the call (M4), as `FiniteFieldElement` and `NumberField` do.
**D18 and D19 differ because the question is not "type or no type" but "does a type carry
something the existing object cannot".** A SymPy series already carries everything; a list
carries nothing.
