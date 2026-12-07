# D16 — Sign of `resultant`

**✅ Resolved (2026-09-20): the standard definition, PARI's.**
`resultant(f, g, x)` is `lc(f)^deg(g) * prod g(a)` over the roots `a` of `f`, so it is not
symmetric: `Res(f, g) = (-1)^(deg f · deg g) · Res(g, f)`. This is the only place so far where
the "same answer from both backends" rule could not be kept as written: `sympy.resultant` puts
the polynomial of higher degree first without paying the sign of the swap, so it answers
`Res(g, f)` when `deg f < deg g`, and returns the same value for `resultant(f, g)` and
`resultant(g, f)` even when the definition says they differ (69 of 300 random pairs;
`sympy.resultant(x - 1, x^3 - 8, x)` is `7`, and `-7` is correct). ER2 therefore corrects the
SymPy route rather than PARI, and matches PARI, Sage, Maple and Magma. Precedent: `isirreducible`
already follows PARI against SymPy for constants (§3.4). Rejected: following SymPy, which would
ship a self-inconsistent `resultant`. `discriminant` is unaffected — it is `Res(f, f')` with
`deg f' = deg f - 1`, so one degree is always even and the swap costs no sign; PARI and SymPy
agreed on 400 random polynomials.
