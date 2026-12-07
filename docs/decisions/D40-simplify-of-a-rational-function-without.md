# D40 — `simplify` of a rational function without SymPy

**✅ Resolved 2026-12-06 (the
maintainer).** A `RationalFunction` is always in lowest terms, but `simplify` still needed
SymPy, whose heuristics pick the shortest of several forms: on 200 random rational functions
its text differed from the lowest terms in 120 (`(3*x + 5)/(2*(x^2 + 1))` for
`(3*x + 5)/(2*x^2 + 2)`), always with the same value. The maintainer chose: without SymPy
installed, `simplify(f)` and `f.simplify()` return `f` (equal in value, as D27d); with SymPy,
SymPy's form, as before. The one place where the answer without SymPy is not the text SymPy
gives (LANGUAGE.md §7 R6). `tests/dispatch/test_without_sympy.py`, `test_integrate_rational.py`.
