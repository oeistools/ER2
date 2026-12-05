# Proposal: what only SymPy does today, and PARI does better (D35)

| | |
| --- | --- |
| Status | **Accepted** 2026-12-05: D35a (1), D35b (2), D35c (1), D35d (2), as proposed (§4); **D35d revised** the same day to (1) after measuring it (×190). **Done**: steps 1–4 of §5 and `apart` |
| Follows | D34 (SymPy optional): the list of candidates in its TODO entry, and LANGUAGE.md §7 R7 (the faster engine) |
| Measurements | Python 3.14.6, SymPy 1.14.0, cypari2 2.2.4 (PARI 2.17.2), x86_64, idle machine |

## 1. Why

D34 made SymPy optional and §7 R7 asks for the faster engine on every call. Some operations
still have only a SymPy route although PARI computes them directly, hundreds of times faster.
This proposal measures the six candidates listed when D34 closed and proposes routes for the
ones where PARI gives SymPy's answer.

## 2. The candidates

| Candidate | Today | Finding |
| --- | --- | --- |
| `echelon_form` over Q | SymPy | **Done** in D34 step 5: the ER2 `Matrix` computes `rref` on PARI |
| `solve` of degree ≥ 3 | PARI when every factor has degree ≤ 2, else SymPy | **Nothing to add**: an irreducible cubic needs radicals, which PARI does not give |
| `series` of `log`, `sqrt`, `atan`, `asin`… at 0 | SymPy | **Proposed** (D35a) |
| `limit` of a rational function | SymPy | **Proposed** (D35b) |
| `generating_function` | SymPy (construction) | **Proposed** (D35c) |
| `apart` | not an ER2 function | **Open** (D35d): a new public name |

## 3. Measurements

SymPy is timed with a new input on every call (it caches results); PARI's time is the raw
computation, and the last row is what ER2's existing PARI route for series costs end to end,
conversions included. Every PARI result was compared with SymPy's: all equal.

| Operation | SymPy | PARI | ER2 route, end to end |
| --- | --- | --- | --- |
| `series(log(1 + k*x + x^2), x, 0, 12)` | 30.5 ms | 0.009 ms | ≈ 0.06–0.3 ms |
| `series(atan(x + k*x^2), x, 0, 12)` | 62.0 ms | 0.011 ms | ≈ 0.06–0.3 ms |
| `series(exp(x)*log(1 - x), x, 0, 20)` | 368 ms (cache cleared) | 0.043 ms | ≈ 0.1–0.4 ms |
| `series(asin(x), x, 0, 20)` | 42 ms (cache cleared) | 0.076 ms | ≈ 0.1–0.4 ms |
| `limit((x^3 - k^3)/(x^2 - k^2), x, k)` | 19.1 ms | 0.011 ms | ≈ 0.05–0.1 ms |
| `limit((k*x^3 + x)/(x^3 - 5), x, oo)` | 2.8 ms | 0.013 ms | ≈ 0.05–0.1 ms |
| `generating_function` of 30 Fibonacci numbers | 0.16 ms | 0.018 ms | ≈ 0.05 ms |
| `series(1/(1 + k*x + x^2), x, 0, 12)`, ER2 today | — | — | 0.058 ms |

The range in the last column is the conversion of a SymPy argument to PARI (0–0.3 ms, measured
for matrices and polynomials in BENCHMARKS.md); even at its top, the routes are about ×100–1000
faster than SymPy.

## 4. Decisions for the maintainer

| ID | Question | Options | Proposal |
| --- | --- | --- | --- |
| D35a | `series` of elementary functions at 0 | (1) PARI when the expression is built from rational functions over Q and `log`, `exp`, `sqrt`, `sin`, `cos`, `tan`, `atan`, `asin`, `acos`, `sinh`, `cosh`, `tanh`, `asinh`, `atanh` of arguments regular at 0 (`log` of an argument that is 1 at 0, `sqrt` of one that is not 0), around 0; the result a `PowerSeries`. Anything else (`log(x)`, `sqrt(x)`, another point, symbolic coefficients) stays SymPy's. (2) Leave it to SymPy | (1) |
| D35b | `limit` of rational functions | (1) PARI for a rational function over Q at a rational point or at ±oo, with SymPy's direction (`dir="+"` by default); a finite limit is an ER2 number, an infinite one SymPy's `oo`/`-oo`/`zoo` (needs SymPy, as D34e). (2) Also the limit at 0 of ER2 elementary values (`sin(x)/x`), from their PARI series. (3) Leave it to SymPy | (2): (1) plus elementary values at 0, which the same series give |
| D35c | `generating_function` | (1) Build the series in PARI and return a `PowerSeries` (it then works without SymPy); exponential ones divide by `n!`. (2) Keep SymPy's construction | (1) |
| D35d | `apart` (partial fractions) | (1) A new public function `apart(f, x)` on PARI for rational functions over Q (Bézout on the factored denominator), printing as SymPy's `apart`. (2) Not now | (2): a new name is a change to the public API (STABILITY.md); worth it only if programs ask for it |

D35d, measured afterwards (2026-12-05, the maintainer asked): a GP prototype (factor the
denominator, split it with Bézout, expand each numerator in powers of its factor) gives the right
value on 30 random rational functions of degree up to 14, in 0.19 ms against `sympy.apart`'s
36 ms on new inputs (×190). Two costs remain: ER2 has no value for an unevaluated sum of
fractions (a `RationalFunction` adds them back into one, R5), so `apart` needs a display type
like `FactoredForm`; and SymPy's text takes the content out of each term
(`-(71*x + 73)/(5043*(x^2 + 2*x + 3))`), which that type must reproduce. Through a SymPy
expression built from PARI's terms it costs 6.6 ms (×5).

Every proposed route keeps LANGUAGE.md §7 R2 (same answer): each needs a test comparing it with
SymPy on random input, as D34 did, and goes into `benchmarks/routes.py` (§7 R7).

Without SymPy: D35a does not change what needs SymPy (`log`, `sqrt`, `atan`… are SymPy names,
D34e); it only makes the call fast. D35c makes `generating_function` work without SymPy. D35b
does too, for finite limits of ER2 values.

## 5. Steps, if accepted

1. D35c, the smallest: `generating_function` on PARI, with its random comparison test.
2. D35b: `limit` of ER2 rational functions (and elementary values at 0, if (2)); then of SymPy
   rational expressions, converted to PARI.
3. D35a: `series` of elementary SymPy expressions at 0, through `to_pari` of the expression (a
   whitelist of functions) and PARI's series arithmetic.
4. CHANGELOG, ARCHITECTURE (D35), DISPATCH.md, ROUTES.md.
