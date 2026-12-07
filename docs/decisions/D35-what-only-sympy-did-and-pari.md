# D35 — What only SymPy did and PARI does better

**✅ Resolved 2026-12-05 (the proposal as
written).** `docs/SYMPY_TO_PARI_PROPOSAL.md` measured the six candidates left when D34 closed:
`echelon_form` over Q was already done (D34 step 5) and `solve` of degree ≥ 3 has nothing to
add (an irreducible cubic needs radicals). The maintainer accepted: (a) `series` at 0 of
expressions built from rational functions over Q and `log`, `exp`, `sqrt`, the trigonometric
and hyperbolic functions and their inverses, of arguments regular at 0, on PARI, returning a
`PowerSeries` (SymPy 30–370 ms, PARI 0.01–0.08 ms, same coefficients); (b) `limit` of rational
functions over Q at a rational point or ±oo, with SymPy's direction, and of ER2 elementary
values at 0, on PARI; (c) `generating_function` built in PARI as a `PowerSeries`, so it needs
no SymPy; (d) no `apart` for now: a new public name is an API change (STABILITY.md). Done the same day: `pari_backend.elementary_series` builds the series node by node in
PARI (a coefficient that is not rational sends the call back to SymPy), `limit_of_series` reads
the limit from the valuation and the leading coefficient, and `generating_function` is PARI's
`Ser`; `tests/runtime/test_elementary_series.py`, `test_limit.py` and `test_generating_function.py`
compare them with SymPy on random input.
D35d revised the same day by the maintainer, once measured (×190): `apart(f, x)` is public,
computed in one GP call (`_GP_APART`: the denominator made primitive, factored, split with
Bézout, each numerator expanded in powers of its factor), and returns `PartialFractions`, a
`RationalFunction` that prints as SymPy's `apart` (content outside each term, primitive
factors), like `FactoredForm` for `factor`. `tests/runtime/test_apart.py` compares it with SymPy.
