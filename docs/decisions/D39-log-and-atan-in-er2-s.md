# D39 — `log` and `atan` in ER2's antiderivatives

**✅ Resolved 2026-12-06 (the maintainer).**
`integrate` of a rational function was computed by PARI (D36a), but a result with `log` or
`atan` terms was built as a SymPy expression, so it needed SymPy. The maintainer chose an ER2
value, as for `oo` (D38): `er2.runtime.logarithmic.LogarithmicFunction`, a rational function
plus `c*log(g)` terms (`g` over Q) and `k*2/sqrt(D)*atan((p*x + q)/sqrt(D))` terms, held as
plain data. It prints and typesets as SymPy does the same expression, through `sympy_like`
(extended with `log`, `atan` and `sqrt(n)`, D32), adds, subtracts and scales by exact numbers
and rational functions, and differentiates back to a rational function on PARI; anything else
(`subs`, `evalf`, a product with `x`) is SymPy's, on its SymPy form, as before. End to end,
×44–50 over SymPy. A quadratic factor with real roots (logarithms of `x - sqrt(2)`) and
factors of degree 3 or more (SymPy's `RootSum`) stay SymPy's. `tests/runtime/test_logarithmic.py`
compares text, LaTeX and value with SymPy on random integrands.
