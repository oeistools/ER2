# D13 — Finite-field syntax

**✅ Resolved (2026-09-19): `GF(q)`, generator `a`, `ffinit`.**
Implemented in `er2/runtime/finite_field.py`.  An element stores its coefficients over `F_p`,
not a PARI object, so no PARI object outlives the call that made it (the M4 stack rule); every
operation rebuilds the generator, which costs a few microseconds.  `F.primitive_element()` is
the first primitive element in the order of `F.elements()`, because PARI's `ffprimroot` is
random.  `trace`, `norm`, `minpoly` and `charpoly` lift PARI's `Mod(·, p)` coefficients to
integers in `[0, p)`.  `F(3) == 3` is true, as in PARI and SageMath (unlike `Mod`, where D5's
`Mod(3, 7) != 3`).  Sage model: `F = GF(9)` or `GF(3, 2)`, with
`F.gen()` (printed `a`) and `F(5)`; elements are an ER2 `FiniteFieldElement` backed by PARI's
`t_FFELT` that prints as a polynomial in the generator (`a^2 + 1`). `GF(p)` is a field of
degree 1 whose elements interoperate with `Mod(n, p)`. The generator is named `a` by default
(`GF(9, "t")` renames it). The defining polynomial is PARI's `ffinit`, so ER2 needs no data
table; Conway polynomials (Sage's default) were rejected. As a result, `GF(q)` elements may
print differently from Sage or Magma.
