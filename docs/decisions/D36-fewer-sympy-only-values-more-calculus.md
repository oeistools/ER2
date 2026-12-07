# D36 — Fewer SymPy-only values, more calculus on PARI

**✅ Resolved 2026-12-05 (the proposal
as written).** `docs/NATIVE_VALUES_PROPOSAL.md` measured what still needed SymPy after D35. The
maintainer accepted: (a) `integrate` of a rational function over Q on PARI when every
irreducible factor of the denominator has degree ≤ 2 (`apart`, then `log`/`atan` terms; the
same antiderivative as SymPy's up to a constant, as D27f; SymPy 18–58 ms, PARI ≈ 0.2 ms);
(b) `I` as an ER2 Gaussian rational on PARI's `t_COMPLEX`; (c) `sqrt` of a rational that is not
a square as an ER2 quadratic number on `t_QUAD`; (d) `pi` and `E` stay SymPy's (a symbolic
constant type would be a second expression system); (e) `summation` of a polynomial over Q with
PARI's `sumformal`.
Done the same day: (e) was already PARI's for ER2 values (`pari_rational.summation`, D26);
(a) is `pari_rational.integrate` (`apart`, `log`/`atan` terms with SymPy's primitive integer
arguments, Hermite's reduction for powers of quadratics); (b) and (c) are one type,
`QuadraticNumber` (`er2/runtime/quadratic.py`), `a + b*sqrt(d)` on plain Python fractions,
`I` being `d = -1`: plain data computed in microseconds needs no PARI (`t_COMPLEX` and
`t_QUAD` are its conversions), and its text follows SymPy's term order
(`Expr.as_ordered_terms`: for an imaginary number, or a positive rational with a negative
root term, the rational term first; otherwise the smaller term first, `sqrt(2)/3 + 1/2`;
`_rational_first`, checked on 2 000 random numbers). `tests/runtime/test_quadratic.py`,
`test_integrate_rational.py` compare them with SymPy.
