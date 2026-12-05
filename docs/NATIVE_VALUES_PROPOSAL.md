# Proposal: fewer SymPy-only values, more calculus on PARI (D36)

| | |
| --- | --- |
| Status | **Accepted** 2026-12-05: D36a (1), D36b (1), D36c (1), D36d (2), D36e (1), as proposed (§3). D36e was already done for ER2 values (`pari_rational.summation`, D26); the measurement used SymPy symbols. **Done**: D36a, D36b, D36c (one type, `QuadraticNumber`, on Python fractions) |
| Follows | D34 (SymPy optional), D35 (series, limit, apart on PARI), and the disadvantages listed in [COMPARISON.md](COMPARISON.md) |
| Measurements | Python 3.14.6, SymPy 1.14.0, cypari2 2.2.4 (PARI 2.17.2), x86_64, idle machine; SymPy timed with a new input on every call |

## 1. Why

After D34 and D35, what still needs SymPy falls in two groups: values ER2 has no type for (`pi`,
`E`, `I`, `sqrt`, `log`: D34e), and calculus SymPy does alone (`integrate` of rational
functions, `summation`, `solve` with radicals). The maintainer asked to reduce both
(2026-12-05). This proposal measures the candidates.

## 2. Measurements

| Candidate | SymPy | PARI | Note |
| --- | --- | --- | --- |
| `integrate((x + 3)/((x - 1)^2 (x^2 + 2x + 3)), x)` | 29.6 ms | ≈ 0.2 ms | `apart` (D35d), then `log` and `atan` terms |
| `integrate(1/(x^3 - 1), x)` | 58.1 ms | ≈ 0.2 ms | the same |
| `summation(k^3, (k, 1, n))` | 0.6 ms | 0.004 ms | PARI's `sumformal` (polynomials only) |
| `summation(1/(k(k + 1)), (k, 1, n))` | 6.2 ms | — | needs digamma/telescoping: SymPy's |
| `solve(x^3 - 2, x)` (radicals) | 3.3 ms | — | PARI gives no radicals: SymPy's |
| `(1 + I)^10` | 0.095 ms | 0.003 ms | PARI's exact complex numbers (`t_COMPLEX` over Q) |
| `(1 + sqrt(2))^10` | ≈ 0.2 ms | 0.004 ms | PARI's quadratic numbers (`t_QUAD`) |
| `float(6/pi^2)` | 0.04 ms | — | an exact `pi` needs a symbolic constant type |

The largest gain is `integrate` of rational functions (×100–300). For `I` and `sqrt` the
gain is less speed than independence: programs with them would run without SymPy.

## 3. Decisions for the maintainer

| ID | Question | Options | Proposal |
| --- | --- | --- | --- |
| D36a | `integrate` of a rational function over Q | (1) PARI when every irreducible factor of the denominator has degree ≤ 2: `apart`, then each term integrated (`log` for linear factors, `log` and `atan` for quadratic ones, a rational part for powers); the result a SymPy expression with SymPy's `log` and `atan` (needs SymPy), checked equal to SymPy's antiderivative up to a constant, as D27f. Degree ≥ 3 factors (SymPy's `RootSum`) stay SymPy's. (2) Leave it to SymPy | (1) |
| D36b | `I` without SymPy | (1) An ER2 Gaussian rational (`a + b*I`, `a`, `b` in Q) on PARI's `t_COMPLEX`, printed as SymPy prints it; anything else with `I` (`I*pi`, `sqrt(-2)`) stays SymPy's. (2) Keep `I` SymPy's (D34e) | (1) |
| D36c | `sqrt` without SymPy | (1) `sqrt` of a rational number that is not a square becomes an ER2 quadratic number on PARI's `t_QUAD` (`1 + sqrt(2)` exact, `(1 + sqrt(2))^10` ×50 faster), printed as SymPy; two different radicals (`sqrt(2) + sqrt(3)`) or `sqrt` of a symbol stay SymPy's (number fields are `NumberField`, D14). (2) Keep `sqrt` SymPy's | (1) |
| D36d | `pi` and `E` without SymPy | (1) A symbolic constant type (exact, `float` from PARI's `Pi` and `exp(1)`): a new kind of expression, with its arithmetic and printing. (2) Keep them SymPy's (D34e) | (2): the cost is a second expression system; `6/pi^2` already works with SymPy installed |
| D36e | `summation` of polynomials | (1) PARI's `sumformal` for a polynomial over Q summed from an integer to `n` (×150). (2) Leave it to SymPy | (1), small |

Every new route keeps LANGUAGE.md §7 R2: a test compares it with SymPy on random input, and it
goes into `benchmarks/routes.py` (§7 R7).

## 4. Steps, if accepted

1. D36e, the smallest.
2. D36a: `integrate` of rational functions (needs D35d's `apart`, done).
3. D36b: Gaussian rationals; then D36c: quadratic numbers.
4. CHANGELOG, ARCHITECTURE (D36), LANGUAGE.md (the prelude names that stop needing SymPy),
   DISPATCH.md, ROUTES.md.
