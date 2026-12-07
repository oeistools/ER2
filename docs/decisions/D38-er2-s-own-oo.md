# D38 — ER2's own `oo`

**✅ Resolved 2026-12-06 (the maintainer).** The random tests showed that
`limit(f, x, oo)`, which PARI computes (D35b), stopped a program without SymPy, because `oo`
was SymPy's. The maintainer chose an ER2 value, as `I` and `sqrt` (D36): `er2.runtime.infinity`,
`oo` and `-oo`, which print, typeset and compare as SymPy's, compute what has one answer
(`oo + 1`, `-2*oo`, `1/oo`, `oo^2`) and give SymPy's value for the rest (`oo - oo`, symbols),
equal to SymPy's `oo` and converted to it. An infinite limit computed by PARI is ER2's `oo`, and
so is SymPy's, converted on the way back (`sympy_backend.from_sympy`). `tests/runtime/test_infinity.py`.
