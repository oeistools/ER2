# D21 — `expand` on a quotient of power series

**✅ Resolved (2026-09-20): PARI divides, and
ER2's `expand` is therefore stronger than SymPy's.** The single deliberate exception to "the
PARI route must return what SymPy returns". The rule exists so that the backend choice is
invisible to the user; here SymPy is not offering a competing answer but declining to answer.
`sympy.expand(s/t)` leaves a sum of nested fractions
(`1/(1 + x + x^2 + …) + x/(1 + x + …) + …`), which is not a series and is of no use. PARI gives
`1 - x^2/2 - x^3/3 - x^4/8 + O(x^5)`, which is exactly
`sympy.series(exp(x)*(1 - x), x, 0, 5)` — so ER2 agrees with SymPy's *own* `series`, just not
with its `expand`. Multiplication, powers and mixed precisions agree with `sympy.expand`
exactly, and are tested on random input. `tests/runtime/test_series.py` pins the premise: if a future
SymPy learns to expand such a quotient, the test fails and this decision is revisited rather
than silently kept.
