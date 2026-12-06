# How far native PARI/GP goes in symbolic algebra

What PARI/GP can do by itself for the symbolic operations ER2 delegates to SymPy today, and what it
cannot. It is the first step of the idea *design a language for AI* (`2026-11-27`): a symbolic core
of ER2's own on top of PARI, without modifying PARI. Measured on 2026-11-28 with PARI 2.17.2
(cypari2 2.2.4) and SymPy 1.14.0; `uv run python tools/pari_symbolic.py` repeats it.

## Summary

PARI is a **complete, very fast engine for one fragment of symbolic algebra**:
- polynomials and rational functions in several variables, with exact coefficients;
- power series, transcendental ones included;
- linear algebra and number fields over them.

Inside that fragment it is 3 to 50 000 times faster than SymPy (table below). **It has no expression
trees**: `sin(x)` is not a symbol but the series `x - x^3/6 + …`. Everything outside the fragment
stays with SymPy:
- trigonometric and other transcendental identities, and `simplify` of them;
- integrals that are not polynomials or rational functions;
- symbolic limits;
- `solve` in radicals;
- Gröbner bases.

For ER2 this suggests a dispatch rule rather than a replacement: **an expression that is a rational
function of declared symbols goes to PARI; anything with a transcendental head goes to SymPy.**

## SymPy operations ER2 uses, one by one

Coverage: **yes** = PARI does it exactly and in general; **part** = only in a case; **no** = not
available (or only numerically).

| SymPy | PARI | Coverage | Example and note |
| --- | --- | --- | --- |
| `diff` | `deriv`, `diffop` | **part** | Exact for polynomials and rational functions, in any variable (`deriv((x^2+1)/(x-1), x)`); `diffop` applies a derivation given the derivative of each variable. `deriv(sin(x)*exp(x^2))` silently returns a **series**, not a symbolic result |
| `integrate` | `intformal` | **part** | Polynomials and rational functions whose primitive is rational. `intformal(1/x)` and `intformal(1/(x^2+1))` fail (no `log`, no `atan`); no Risch algorithm. ER2 adds the `log` and `atan` terms itself (D36a) and holds them in a `LogarithmicFunction` (D39) |
| `series`, `O`/`Order` | power series (`t_SER`), `taylor` | **yes** | Taylor and Laurent series of transcendental functions (`1/sin(x)`), several variables with `taylor(…, y)`; the precision is a global setting (`seriesprecision`) |
| `limit` | `limitnum` | **no** | Only numerical (`limitnum(n->(1+1/n)^n)` = 2.718…) |
| `solve` | `nfroots`, `polroots`, `matsolve` | **part** | Exact rational roots (`nfroots`), roots in a number field, numerical roots of any degree, exact linear systems with symbolic entries (`matsolve([a,1;1,a], [1;0])`); no radicals, no non-polynomial equations |
| `simplify` | (automatic) | **part** | Rational functions are always in lowest terms (`(x^2-1)/(x-1)` = `x + 1`); `sin(x)^2 + cos(x)^2` gives `1 + O(x^12)`, a series |
| `expand` | (automatic) | **yes** for polynomials | Polynomials are always expanded |
| `factor` | `factor`, `nffactor` | **yes** | Multivariate over Q (`factor(x^2*y - y^3)`), over number fields with `nffactor` |
| `gcd`, `lcm` | `gcd`, `lcm` | **yes** | Multivariate polynomials |
| `together`, `cancel` | (automatic) | **yes** | `1/(x-1) - 1/(x+1)` = `2/(x^2 - 1)` |
| `collect` | `polcoef` | **yes** | Polynomials are stored by powers of each variable (nested by variable priority) |
| `fraction` | `numerator`, `denominator` | **yes** | |
| `Poly`, `degree` | `t_POL`, `poldegree`, `polcoef` | **yes** | The variable order is PARI's *priority*: it decides how a multivariate polynomial is nested |
| `resultant` | `polresultant` | **yes** | With respect to any variable |
| `discriminant` | `poldisc` | **yes** | Symbolic coefficients (`poldisc(a*x^2+b*x+c)` = `b^2 - 4ac`) |
| `groebner`, `reduced` | — | **no** | PARI has no Gröbner bases |
| `minimal_polynomial` | `minpoly`, `algdep` | **part** | Exact for an algebraic number given in a number field (`minpoly(Mod(t, t^4-10t^2+1))`); `algdep` guesses it from a numerical value |
| `subs` | `subst`, `substvec`, `substpol` | **yes** | |
| `Matrix` (symbolic) | `matrix`, `matdet`, `matsolve`… | **yes** | Entries can be polynomials or rational functions |
| `factorial` | `!`, `factorial` | **yes** | Exact |
| `QQ`, `ZZ` domains | `t_INT`, `t_FRAC`, `Mod`, `nf` | **yes** | Integers, rationals, finite fields, number fields |

Of the 30 names SymEngine lacks (idea `symengine-fork-completo`), PARI covers in general `factor`,
`gcd`, `lcm`, `together`, `cancel`, `collect`, `Poly`, `degree`, `resultant`, `discriminant`, the
series with `O`/`Order` and the domains; in part `integrate`, `solve`, `simplify` and
`minimal_polynomial`; and not at all `limit` and `groebner`.

## Speed where both can do it

Mean time per call, microseconds. The spread between runs is large for SymPy (cache): the
resultant ranged from ×30 to ×190 in two runs.

| Operation | PARI | SymPy | SymPy / PARI |
| --- | ---: | ---: | ---: |
| Determinant of an 8×8 polynomial matrix | 500 | 1 650 000 | ×3 300 |
| Series of `exp(sin x)` to order 10 | 15 | 750 000 | ×50 000 |
| Resultant in `x` of two bivariate polynomials | 9–32 | 1 000–1 750 | ×30–190 |
| gcd of two multivariate polynomials | 45–115 | 700–1 300 | ×11–16 |
| Derivative of a rational function | 35 | 90–145 | ×3–4 |
| Factor a multivariate polynomial | 5 900–6 300 | 5 900–7 000 | ×1 |

## What it means for an ER2 symbolic core

1. **Routing.** A value built only from declared symbols, numbers and `+ - * / ^` (integer
   exponents) is a PARI `t_POL`/`t_RFRAC` and should stay one; ER2 already keeps series in PARI
   (M6). Calling a transcendental function on a symbol must produce a SymPy expression, **never**
   PARI's series: `deriv(sin(x))` returning a series would change the meaning of a program
   silently.
2. **Variables.** PARI orders variables by priority (creation order) and nests multivariate
   polynomials by it. The core has to create PARI variables in a fixed order per program and
   print them in ER2's own order, or results will look different from SymPy's.
3. **Gaps that stay in SymPy:** `limit`, `groebner`, `solve` beyond polynomials and linear systems,
   `integrate` beyond rational results, `simplify` of non-rational expressions. Gröbner bases are
   the one algebraic gap worth filling later (Buchberger/F4 on PARI polynomials).
4. **Where the gain is.** Linear algebra and series are the big wins (×1 000 and more);
   factoring is a draw, so it can stay in either engine. The next task (*separate intention from
   execution in the dispatcher*) is where the rule above would live.
