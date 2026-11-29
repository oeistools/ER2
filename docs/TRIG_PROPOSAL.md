# Proposal: trigonometric expressions in PARI through Euler's formula (D27)

| | |
| --- | --- |
| Status | Names since D28b ([EXP_PROPOSAL.md](EXP_PROPOSAL.md)): the type is `ElementaryFunction` and the switch `elementary_core`. **Accepted** by the maintainer on 2026-11-29, all five as proposed: D27a (1), D27b (1) `TrigFunction`, D27c (1) linearized form, D27d (1) equality of value, D27e (1) constants out of scope. **Step 1 done** (2026-11-29): `er2/runtime/trig.py`, `er2.config.trig_core` (off by default), `tests/runtime/test_trig.py` (values compared with SymPy at random points). **D27f** (2026-11-29, the maintainer): `integrate` returns the termwise antiderivative, with no constant added, which may differ from SymPy's by a constant; the second exception to LANGUAGE.md §7 R3 beside D21, written there in step 3. **Step 2 done** (2026-11-29): `er2/backends/pari_trig.py` — `diff` (×120), `integrate` of trigonometric polynomials times polynomials (×540), `series` around 0 (×27), `.subs` by 0 or linear combinations (×20), and `expand`, `simplify`, `cancel`, `.trigsimp` return the value. **Step 3 done** (2026-11-29, the maintainer): LANGUAGE.md §6.2 R6 and §7 R3 (D27f), `trig_core` on by default, benchmarks in `docs/BENCHMARKS.md` |
| Follows | D25 (rational expressions go to PARI, transcendental ones to SymPy) and D26 (`RationalFunction` over a live PARI object), [EXPRESSIONS_PROPOSAL.md](EXPRESSIONS_PROPOSAL.md) |
| Measurements | `uv run python tools/trig_costs.py` (PARI 2.17.2, cypari2 2.2.4, SymPy 1.14.0) |

## 1. The idea

With `z = e^(ix)`, Euler's formula gives

```text
sin x = (z - 1/z) / (2i)        cos x = (z + 1/z) / 2        tan x = sin x / cos x
sin(kx), cos(kx): the same with z^k
```

so a rational expression in `sin` and `cos` of `x` is a **rational function in `z` with
coefficients in Q(i)**, and PARI computes those natively (`t_POL`/`t_RFRAC` over Gaussian
rationals). Each symbol `x` that appears inside `sin`/`cos` gets its own PARI variable `z_x`, and
`x` itself can stay a separate variable: `x` and `e^(ix)` are algebraically independent, so
`x*sin(x)` is the polynomial `x * (z_x - 1/z_x)/(2i)` in two independent variables.

What it buys is the same thing D26 bought for rational functions: **a canonical form**. In the `z`
form an expression that is identically zero *is* `0` as soon as it is built; no simplification
heuristic is involved, so trigonometric identities are decided exactly and fast. Derivatives are
a derivation of the ring (`d/dx z_x = i z_x`), and integrating a trigonometric polynomial is
termwise (`z^k ↦ z^k/(ik)`).

## 2. What the measurements say

SymPy's cache is cleared before each call. The PARI column for the first two rows is the
computation alone; for the last two it includes the conversion back to SymPy's `sin(kx)` and
`cos(kx)` that printing needs.

| Job | SymPy | SymPy time | PARI (z form) | × |
| --- | --- | ---: | ---: | ---: |
| identity (sin x + cos x)^8 - (1 + sin 2x)^4 = 0 | `trigsimp` | 237 ms | 53 µs | 4 500 |
| identity sin 3x - (3 sin x - 4 sin^3 x) = 0 | `simplify` | 68 ms | 46 µs | 1 500 |
| linearize sin^5 x cos^4 x | `fu` | 36 ms | 179 µs | 200 |
| expand (sin x + 2 cos 3x)^6 in sin(kx), cos(kx) | `fu(expand)` | 333 ms | 325 µs | 1 000 |

Two things the table does not show:

1. **SymPy has no canonical form here.** `trigsimp`, `expand_trig`, `fu` and `simplify` give
   different, equally valid forms, and some return their input unchanged: `fu(sin(x)^5*cos(x)^4)`
   is `sin(x)^5*cos(x)^4`, while the `z` form gives
   `3*sin(x)/128 + sin(3*x)/64 - sin(5*x)/64 - sin(7*x)/256 + sin(9*x)/256`. So "the same answer
   as SymPy" (LANGUAGE.md §7 R2) cannot mean the same *written form*; it can mean the same value,
   which the `z` form decides exactly.
2. **The conversion is again where the time goes** (ARCHITECTURE §2.1, D26): the PARI arithmetic
   is a few microseconds and the conversion to SymPy for output is most of the 179–325 µs. As
   with D26, the value should live in PARI and be converted only when shown.

## 3. Scope

**In:** `sin`, `cos`, `tan` (and `cot`, `sec`, `csc`, which are quotients) of arguments that are
*linear* in the symbols with rational coefficients — `sin(x)`, `cos(3*x/2)`, `sin(x - 2*y)` —
combined with symbols and exact numbers by `+ - * /` and integer powers. Results that do not
depend on the argument any more are `RationalFunction` values or numbers (`sin(x)^2 + cos(x)^2`
is `1`).

**Out, to SymPy as today:** non-linear arguments (`sin(x^2)`), a constant in the argument
(`sin(x + 1)`, see D27e), inverse functions (`asin`), square roots, `exp`/`log` mixed in, floats.

## 4. Decisions for the maintainer

| ID | Question | Options | Proposal |
| --- | --- | --- | --- |
| D27a | Does D25 change? | (1) Yes: this trigonometric fragment goes to PARI too. (2) No: everything transcendental stays in SymPy | (1), only for the fragment of §3; everything else as D25 says |
| D27b | What the value is | (1) A new type, `TrigFunction`, over a live PARI object, as D26c allows. (2) A SymPy expression converted per call | (1): per-call conversion is what D26 measured to lose |
| D27c | Its printed (normal) form | (1) **Linearized**: `sum a_k cos(k x) + b_k sin(k x)` (Fourier form), numerator and denominator separately for quotients. (2) **Powers**: a polynomial in `cos x` with `sin x` to the power 0 or 1 at most (`sin^2` rewritten as `1 - cos^2`) | (1): it is unique, it is what Fourier analysis and integration use, and it is what the `z` form gives without extra work |
| D27d | The "same answer" rule | (1) A new language rule beside §6.2 R5: trigonometric values have the normal form of D27c, and equality with SymPy is equality of value (checked by `simplify(a - b) == 0` in the tests). (2) Keep SymPy's forms, which means converting per call | (1), recorded in LANGUAGE.md like §6.2 R5 |
| D27e | Constants in the argument (`sin(x + 1)`) | (1) Out of scope at first. (2) `e^i` as one more independent variable (it is transcendental, so no relation is lost) | (1) now; (2) later if programs need it |

What programs would notice, if accepted: `sin(x)^2` prints `1/2 - cos(2*x)/2`; values compare
equal to SymPy's; `isinstance(v, sympy.Expr)` is False for them, as for `RationalFunction`; SymPy
methods fall back to the SymPy form with an `ER2PerformanceWarning`.

## 5. Steps, if accepted

Each one merged only with `make check` green, behind a switch first as D26 was:

1. The type: building it from `sin`/`cos`/`tan` of linear arguments, arithmetic, zero test,
   printing in the D27c form, LaTeX, pickling; random tests that compare values with SymPy.
2. Operations: `diff`, `integrate` of trigonometric polynomials (times polynomials in `x` by
   parts), `expand`, `simplify`/`trigsimp` (return the normal form), `subs` of numbers, `series`.
3. Benchmarks in `docs/BENCHMARKS.md`; LANGUAGE.md rule; the switch on by default, with a
   changelog entry.
