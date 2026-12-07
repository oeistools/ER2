# D29 — Elliptic curves

**✅ Resolved (2026-11-29, the user, all five as proposed in
[docs/ELLIPTIC_PROPOSAL.md](../ELLIPTIC_PROPOSAL.md)).** A prelude type `EllipticCurve` over Q
and F_p on PARI's `ellinit` (torsion ×1 600, points over F_10007 ×520 000 against SymPy's small
`EllipticCurve`; rank, conductor and L-series only in PARI). (a) `EllipticCurve` and its
points join the prelude. (b) A value holds plain data (the a-invariants and the field) and redoes
`ellinit` per call: no new exception to the M4 rule. (c) `rank()` returns the rank only when
`ellrank`'s bounds agree, and raises `ValueError` with them otherwise; `rank_bounds()` and
`analytic_rank()` (numerical) are separate. (d) Where SymPy answers (discriminant, j-invariant,
torsion points, points over F_p), the same answer; tests compare. (e) Over Q and F_p first;
number fields and isogenies later. **Found in step 1 (2026-11-29, decided by the user):
SymPy's `torsion_points` is wrong for curves in general Weierstrass form** (`a1`, `a2` or `a3`
nonzero): it lists points of infinite order (`[-2, -1, 0, -5, -3]`: `(-1, 0)`, `(3, 0)`) and
misses true ones (`[-2, 0, 2, 4, 0]`: `(0, -2)`, of order 3), apparently taking `y = 0` as the
2-torsion. ER2 gives the correct answer; the comparison with SymPy is kept on short Weierstrass
curves, where SymPy is right, and a test pins the bug
([ELLIPTIC_PROPOSAL.md](../ELLIPTIC_PROPOSAL.md) §5; SymPy issues #31160, #31296, PR #31176, and
[#31417](https://github.com/sympy/sympy/issues/31417), reported from ER2 for the missing torsion
points).
