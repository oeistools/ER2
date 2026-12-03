# Proposal: elliptic curves (D29)

| | |
| --- | --- |
| Status | **Accepted** by the maintainer on 2026-11-29, all five as proposed: D29a (1) `EllipticCurve` in the prelude, D29b (1) plain data, D29c (1) `rank()` raises with the bounds when unproven, D29d same answer as SymPy where it answers, D29e (1) over Q and F_p first. **Steps 1 and 2 done** (2026-11-29): `er2/runtime/elliptic.py`, `tests/runtime/test_elliptic.py`; over F_p, `order()` is the order of the group (§5) |
| Follows | The survey of what PARI does better than SymPy (`tools/pari_candidates.py`, 2026-11-29) |
| Measurements | `uv run python tools/elliptic_costs.py` (PARI 2.17.2, cypari2 2.2.4, SymPy 1.14.0) |

## 1. Why

Elliptic curves are where PARI adds the most that ER2 does not have: some 120 `ell*` functions
(group law, torsion, rank, generators, heights, conductor and minimal models, `a_p` and point
counts, L-functions, isogenies, curves over finite and number fields). ER2 reaches them today
only through `pari.<name>`, which is not stable API (STABILITY.md N1) and returns PARI's raw
vectors. SymPy has a small `EllipticCurve` (`sympy.ntheory.elliptic_curve`): discriminant,
j-invariant, torsion points, and the number of points over F_p by enumeration; its `rank`
raises `NotImplementedError`.

## 2. What the measurements say

Curve `y^2 = x^3 - x + 1`.

| Job | SymPy | PARI | × |
| --- | ---: | ---: | ---: |
| torsion points over Q | 14 ms | 0.009 ms | 1 600 |
| number of points over F_10007 | 9.4 s | 0.018 ms | 520 000 |
| number of points over F_1000003 | minutes (enumeration) | 0.024 ms | — |

Only PARI: conductor (92), rank (1, proven by `ellrank`'s bounds), analytic rank (1), `L(E, 1)`
(0 to 38 digits), `a_p` for every `p`.

## 3. The proposal

A new ER2 type in the prelude, **`EllipticCurve`**, over Q and over F_p, with points:

```er2
E = EllipticCurve([0, 0, 0, -1, 1])      # a1, a2, a3, a4, a6 (Weierstrass), or EllipticCurve(-1, 1)
E                                         # y^2 = x^3 - x + 1
E.conductor(), E.discriminant(), E.j_invariant()
E.torsion()                               # the torsion subgroup and its points
E.rank()                                  # 1, when proven
P = E(1, 1)                               # a point; P + P, 3*P, -P, P.order(), P.height()
E.ap(p), E.count_points(p)                # over F_p
E.lseries(1)                              # L(E, 1)
E.change_ring(GF(10007)).order()          # over a finite field
```

As implemented (steps 1 and 2), two names differ from this sketch: `E.torsion_points()` for
`E.torsion()`, and `E.reduce(p)` for `E.change_ring(GF(p))`. The docstrings of
`er2/runtime/elliptic.py` are the reference.

## 4. Decisions for the maintainer

| ID | Question | Options | Proposal |
| --- | --- | --- | --- |
| D29a | Add elliptic curves to the prelude? | (1) Yes, `EllipticCurve` and its points as above. (2) No: `pari.ellinit` is enough | (1) |
| D29b | What the value holds | (1) Plain data: the a-invariants and the field (M4 rule); PARI's `ellinit` is redone per call (microseconds over Q and F_p). (2) A live PARI object, as D26c | (1): `ellinit` costs little, and plain data pickles and survives `set_stack` with no exception |
| D29c | The rank when it is not proven | (1) `rank()` returns the rank when `ellrank`'s bounds agree, and raises `ValueError` with the bounds otherwise; `rank_bounds()` gives them; `analytic_rank()` is separate and says it is numerical. (2) Return the lower bound | (1): a program must not get an unproven rank silently |
| D29d | "Same answer" with SymPy | Where SymPy can answer (discriminant, j-invariant, torsion points, points over F_p), ER2 must give the same; tests compare. Elsewhere, PARI's documented results | As proposed |
| D29e | Scope of the first version | (1) Over Q and F_p: the methods of §3. (2) Also number fields, isogenies and heights matrices | (1) first; (2) when programs need it |

What programs would notice: a new prelude name `EllipticCurve` (ER2's, not SymPy's; SymPy's
stays importable from `sympy.ntheory.elliptic_curve`).

## 5. SymPy's torsion points are wrong for the general form (found in step 1)

SymPy's `torsion_points` (`sympy.ntheory.elliptic_curve`, SymPy 1.14.0) is **wrong for curves in
general Weierstrass form** (`a1`, `a2` or `a3` nonzero): it lists points of infinite order as
torsion points and misses true ones. It seems to take the points with `y = 0` as the points of
order 2, which holds only when `a1 = a3 = 0`. Examples, checked with PARI's `ellorder`:

| Curve `[a1, a2, a3, a4, a6]` | SymPy's `torsion_points` | Correct (ER2, PARI's `elltors`) |
| --- | --- | --- |
| `[-2, -1, 0, -5, -3]` | `O, (-1, 0), (3, 0)` (both of infinite order) | `O` |
| `[-2, 0, 2, 4, 0]` | `O, (0, 0)` (misses `(0, -2)`, of order 3) | `O, (0, 0), (0, -2)` |
| `[2, 0, 2, -1, 0]` | `O, (-1, 0), (0, 0), (1, 0)` (`(0, 0)`, `(1, 0)` of infinite order) | `O, (-1, 0)` |

On short Weierstrass curves `y^2 = x^3 + a x + b` it is right, and there ER2 gives the same list in
the same order. SymPy's discriminant and j-invariant are right in both forms. The user decided
(2026-11-29) that ER2 gives the correct answer: a wrong answer is a bug, not something to copy
(STABILITY.md). `tests/runtime/test_elliptic.py::test_sympy_torsion_bug_is_pinned` pins the
premise, so the test fails, and this note must be revised, when SymPy fixes it.

Over F_p, SymPy's `order` counts the affine points only, one fewer than the order of the group
`#E(F_p) = p + 1 - a_p` (`y^2 = x^3 - x + 1` over F_7: SymPy 11, the group 12). The user decided
(2026-11-29) that ER2's `order()` is the order of the group, PARI's `ellcard`; the affine points
are compared with SymPy's in the tests, and `test_sympy_order_counts_affine_points_only` pins
the difference.

SymPy tracks the torsion bug: [#31160](https://github.com/sympy/sympy/issues/31160) (`EllipticCurvePoint.order()`
assumes the short-form negation, which corrupts `torsion_points()`; fix proposed in
[#31176](https://github.com/sympy/sympy/pull/31176), open on 2026-11-29) and
[#31296](https://github.com/sympy/sympy/issues/31296), which notes that the torsion candidates
come from the short-form Nagell–Lutz theorem and are incomplete. That last part, the missing
torsion points, was reported from here as
[#31417](https://github.com/sympy/sympy/issues/31417) (2026-11-29). SymPy's group law is wrong in
the general form too (`(-1, 0)` above has "order 2"); ER2 uses PARI's (`elladd`, `ellorder`).

## 6. Steps, if accepted

1. The type over Q: construction, printing, LaTeX, invariants, torsion, rank, points and the
   group law; tests against SymPy where it answers and against PARI values elsewhere.
2. Over F_p: points, order, `ap`; L-series; benchmarks; STABILITY.md and LANGUAGE.md (prelude).
