# Design decisions

Every design decision, D1–D44, one file each, with the date it was
resolved and by whom; all are resolved. A new one is proposed to the
maintainer and recorded here, in a file of its own and in this list,
before it is implemented. They were §6 of
[ARCHITECTURE.md](../../ARCHITECTURE.md) until 2026-12-07; a bare `§`
in them names a section of ARCHITECTURE.md.

D12–D15 were taken for M5 ([HISTORY.md](../HISTORY.md)) with the user on
2026-09-19; in each case the proposal was accepted.

- [D1 — `^` as power](D01-as-power.md) (2026-09-18)
- [D2 — Exact by default](D02-exact-by-default.md) (2026-09-18)
- [D3 — Predefined `_x`](D03-predefined-x.md) (2026-09-18)
- [D4 — `sym` as a soft keyword](D04-sym-as-a-soft-keyword.md) (2026-09-18)
- [D5 — `psi`](D05-psi.md) (2026-09-19)
- [D6 — Canonical integer type](D06-canonical-integer-type.md) (2026-09-18)
- [D7 — Expensive factorizations](D07-expensive-factorizations.md) (2026-09-19)
- [D8 — `Omega` violates PEP 8](D08-omega-violates-pep-8.md) (2026-09-19)
- [D9 — Kernelspec language](D09-kernelspec-language.md) (2026-09-18)
- [D10 — Exposure of PARI functions](D10-exposure-of-pari-functions.md) (2026-09-19)
- [D11 — `x^2` in `print()`](D11-x-2-in-print.md) (2026-09-18)
- [D12 — Matrix type](D12-matrix-type.md) (2026-09-19)
- [D13 — Finite-field syntax](D13-finite-field-syntax.md) (2026-09-19)
- [D14 — Number-field API](D14-number-field-api.md) (2026-09-19)
- [D15 — Scope of 0.5](D15-scope-of-0-5.md) (2026-09-19)
- [D16 — Sign of `resultant`](D16-sign-of-resultant.md) (2026-09-20)
- [D17 — Reduction modulo a basis](D17-reduction-modulo-a-basis.md) (2026-09-20)
- [D18 — How a power series is represented](D18-how-a-power-series-is-represented.md) (2026-09-20)
- [D19 — How a Dirichlet series is represented](D19-how-a-dirichlet-series-is-represented.md) (2026-09-20)
- [D20 — Scope of M6](D20-scope-of-m6.md) (2026-09-20)
- [D21 — `expand` on a quotient of power series](D21-expand-on-a-quotient-of-power.md) (2026-09-20)
- [D22 — Integers are plain `int`; `/` and `**` are exact operators](D22-integers-are-plain-int-and-are.md) (2026-11-26)
- [D23 — Integer matrices reach PARI as GP text](D23-integer-matrices-reach-pari-as-gp.md) (2026-11-26)
- [D24 — PARI is loaded on first use](D24-pari-is-loaded-on-first-use.md) (2026-11-26)
- [D25 — Rational symbolic expressions go to PARI](D25-rational-symbolic-expressions-go-to-pari.md) (2026-11-29)
- [D26 — `RationalFunction` over a live PARI object](D26-rationalfunction-over-a-live-pari-object.md) (2026-11-29)
- [D27 — Trigonometric expressions in PARI through Euler's formula](D27-trigonometric-expressions-in-pari-through-euler.md) (2026-11-29)
- [D28 — Exponentials and hyperbolic functions in PARI](D28-exponentials-and-hyperbolic-functions-in-pari.md) (2026-11-29)
- [D29 — Elliptic curves](D29-elliptic-curves.md) (2026-11-29)
- [D30 — Arithmetic functions PARI lacks, and the user's own GP functions](D30-arithmetic-functions-pari-lacks-and-the.md) (2026-11-29)
- [D31 — `` ```{er2} `` cells with ER2-ENGINE](D31-er2-cells-with-er2-engine.md) (2026-11-29)
- [D32 — Printing symbolic values without SymPy](D32-printing-symbolic-values-without-sympy.md) (2026-11-30)
- [D33 — What the dispatcher shows and checks](D33-what-the-dispatcher-shows-and-checks.md) (2026-12-03)
- [D34 — SymPy as an optional engine](D34-sympy-as-an-optional-engine.md) (2026-12-05)
- [D35 — What only SymPy did and PARI does better](D35-what-only-sympy-did-and-pari.md) (2026-12-05)
- [D36 — Fewer SymPy-only values, more calculus on PARI](D36-fewer-sympy-only-values-more-calculus.md) (2026-12-05)
- [D37 — Batch evaluation, python-flint, the user's GP files](D37-batch-evaluation-python-flint-the-user.md) (2026-12-05)
- [D38 — ER2's own `oo`](D38-er2-s-own-oo.md) (2026-12-06)
- [D39 — `log` and `atan` in ER2's antiderivatives](D39-log-and-atan-in-er2-s.md) (2026-12-06)
- [D40 — `simplify` of a rational function without SymPy](D40-simplify-of-a-rational-function-without.md) (2026-12-06)
- [D41 — Real irrational roots in `integrate`, in ER2's form](D41-real-irrational-roots-in-integrate-in.md) (2026-12-07)
- [D42 — Two PARI versions: 2.19 and 2.17](D42-two-pari-versions.md) (2026-12-08; replaced by D43)
- [D43 — Python 3.13 or later, and one PARI (2.19)](D43-python-313-and-one-pari.md) (2026-12-09)
- [D44 — PARI 2.19's new functions: `isregularprime`, and no bit setters](D44-new-pari-219-functions.md) (2026-12-09)
