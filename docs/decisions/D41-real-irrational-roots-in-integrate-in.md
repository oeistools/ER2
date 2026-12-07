# D41 — Real irrational roots in `integrate`, in ER2's form

**✅ Resolved 2026-12-07 (the
maintainer).** D39 left to SymPy a quadratic factor whose roots are real and irrational
(`1/(x^2 - 2)`), because SymPy writes some of them in a form that cannot be reproduced
(`1/((x^2 - 2)*(x + 1))` gives `log(x - 21/17 - 3*sqrt(2)/17 + 56*(1/2 - sqrt(2)/4)^2/17)`).
The maintainer chose ER2's own form: Hermite's reduction as for complex roots, then
`K/g = K/sqrt(D)*(1/(x - r1) - 1/(x - r2))`, merged with the factor's `log(g)` into a pair of
conjugate logarithms `(c0 ± c1*sqrt(r))*log(x - s0 ∓ s1*sqrt(r))` held by
`LogarithmicFunction`. Its text and LaTeX are what SymPy prints for that expression, and in
the simple cases what `sympy.integrate` writes (`sqrt(2)*log(x - sqrt(2))/4 -
sqrt(2)*log(x + sqrt(2))/4`); the antiderivative is SymPy's up to a constant (D36a). Only
factors of degree 3 or more (SymPy's `RootSum`) stay SymPy's. `sympy_like` folds a numeric
factor such as `(sqrt(2)/4 + 1/2)` into a term's coefficient when it orders terms, as SymPy's
`as_terms` does. `tests/runtime/test_logarithmic.py`.
