# D34 — SymPy as an optional engine

**✅ Resolved 2026-12-05 (the proposal as written).**
Installed without SymPy, 0.9.2 runs 4 of the 17 example programs: what ties ER2 to SymPy is
four types (the matrix, the real, the polynomial PARI returns, the constants outside D27–D28),
not the operations (5 of 69 have only SymPy). `docs/SYMPY_OPTIONAL_PROPOSAL.md` has the
measurements. The maintainer accepted: (a) SymPy becomes the extra `er2[sympy]`, and without
it everything in the PARI fragment works with the same answer; (b) the install changes in a
0.x release, under **Changed**, once the steps are done; (c) reals are an ER2 `Real` over
PARI's digits, printed as now; (d) an ER2 `Matrix` for Z, Q and rational functions, SymPy's
for other entries; (e) `pi`, `E`, `I`, `oo`, `sqrt`, `log` without SymPy raise an error naming
the extra. Step 2, decided the same day: `factor` of a rational function returns a
`FactoredForm`, a `RationalFunction` that prints as SymPy's factored form and computes as its
value (LANGUAGE.md §6.2 R5); `series` gets a power series type of ER2's own, in a separate
step: `PowerSeries` (`er2/runtime/series.py`) holds PARI's `t_SER`, the third type allowed
to keep a PARI object alive (D26c), and its arithmetic is eager. Step 3: a `t_REAL` is an ER2
`Real` (`er2/runtime/real.py`), plain Python integers (mantissa, exponent, precision in bits)
that round, print and compare as SymPy's `Float` (mpmath's rounding and `to_str`, ported);
`tests/runtime/test_real.py` compares both on random input. Step 4: every `t_POL`/`t_RFRAC` over Q
from PARI is a `RationalFunction` (`_output._rational_function`; `sympy_form` keeps the
SymPy route for SymPy-only code), so `GF.modulus()`, `NumberField` and `Mod` with a
polynomial modulus need no SymPy. Step 5: `Matrix` (`er2/runtime/matrix.py`) is ER2's own
for entries over Z, Q and Q(x, …): plain ER2 entries, no PARI object kept; PARI computes
through `dispatch`, and every `t_MAT` from PARI comes back as one. It prints, typesets, indexes
and fails (SymPy's exception classes when installed, ER2's with the same names otherwise) as
SymPy's mutable `Matrix`; `_op_priority` above SymPy's lets a SymPy matrix on the left hand
the operation over, and a mixed result is SymPy's. `tests/runtime/test_matrix.py` compares both on
random input. Step 6: SymPy is the extra `er2[sympy]` (`pip install er2` brings cypari2
only), and dispatch takes the faster engine when both can answer (LANGUAGE.md §7 R7,
maintainer's addition of 2026-12-05). `benchmarks/routes.py` audits it: it times the chosen
route against SymPy's on the same ER2 values, conversions included, with fresh inputs (SymPy
caches results). It made `charpoly` over Q go through an integer matrix (×20) and showed that
a SymPy route for `isprime` below 2^64 only wins on composites (on a prime near 2^61, 141 µs
against PARI's 6.8 µs). Primality stays proven (APRCL) where SymPy only runs BPSW: the one
exception to R7, chosen by the maintainer.
