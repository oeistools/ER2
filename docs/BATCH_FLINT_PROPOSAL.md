# Proposal: batch evaluation, python-flint, and the user's GP files (D37)

| | |
| --- | --- |
| Status | **Accepted** 2026-12-05: D37a (1), D37b (2), D37c (1), as proposed (§2); after the prototype (§3), D37b (1): the engine `er2[flint]`. **Done** |
| Follows | The review of 2026-12-05 (idea `mejoras-para-er2`: PERF-005 batch evaluation, PERF-007 python-flint, the security of `.gp` files) |
| Measurements | Python 3.14.6, cypari2 2.2.4 (PARI 2.17.2), python-flint 0.9.0, x86_64, idle machine |

## 1. Measurements

**Batch evaluation.** An arithmetic function over `1..10^4`: one call per number crosses
Python and PARI ten thousand times; one GP call (`vector(n, k, f(k))`) crosses once.

| Function | ER2, a loop | cypari2, a loop | one GP call | Gain over ER2 |
| --- | --- | --- | --- | --- |
| `phi` | 31.9 ms | 7.5 ms | 3.6 ms | ×9 |
| `sigma` | 32.5 ms | 7.7 ms | 4.2 ms | ×8 |
| `isprime` | 15.5 ms | 5.9 ms | 1.9 ms | ×8 |
| `mu` | 25.2 ms | 6.4 ms | 3.2 ms | ×8 |

**python-flint** (FLINT, the C library SageMath also uses) against PARI, raw (no ER2
conversion):

| Operation | PARI | python-flint | |
| --- | --- | --- | --- |
| `factor` of a semiprime near 10^18 | 463 µs | 269 µs | ×1.7 |
| `factor` of a polynomial of degree 60 over Z | 5.3 ms | 1.2 ms | ×4.5 |
| `det`, 10x10 / 20x20 / 50x50 over Z | 18.5 / 153 / 2 432 µs | 5.1 / 31 / 457 µs | ×3.6–5.3 |
| `isprime(2^127 - 1)`, proven | 263 µs | 190 µs | ×1.4 |
| `phi(123456789)` | 5.8 µs | 0.9 µs | ×6.4 |
| `(1 + x)^1000` | 1.7 ms | 0.095 ms | ×18 |

FLINT covers integers, rationals, polynomials and matrices over them, finite fields and
`arb` ball arithmetic; PARI keeps what FLINT lacks (number fields, elliptic curves, Dirichlet
series, most of `pari.<name>`). python-flint has wheels for Windows too, which cypari2 has not.
The end-to-end gain depends on converting ER2 values to FLINT, not measured yet.

**The user's GP files.** Every `*.gp` in `~/.config/er2/gp/` and `ER2_GP_PATH` runs when PARI
starts, in every program; the only way to run without them is to point `XDG_CONFIG_HOME`
elsewhere (README).

## 2. Options

| ID | Question | Options | Proposal |
| --- | --- | --- | --- |
| D37a | Batch evaluation | (1) Arithmetic functions accept a `range` and return a list, computed in one GP call: `phi(range(1, 10001))` (an overload of the existing names; LANGUAGE.md §7 R1 "one name, every type"). (2) A new function, `pari.vector(phi, 1, 10000)` or `batch(phi, range)`. (3) Nothing: a loop is fine below ~10^5 calls | (1): no new name, the speed where it matters, and lists are what Python code builds anyway |
| D37b | python-flint | (1) An optional engine `er2[flint]`: with it installed, dispatch takes FLINT where it is faster (`factor`, `det`, `inverse`, polynomial powers, arithmetic functions), measured end to end in `benchmarks/routes.py`, with the same answers. (2) First a prototype for `factor` and `det` with ER2's conversions, to measure end to end, then decide. (3) Not now | (2): the raw gains are large, but conversion decides; one prototype answers it |
| D37c | Running without the user's GP files | (1) An environment variable `ER2_NO_USER_GP=1` that skips them. (2) A `config` switch (`er2.config.user_gp = False`). (3) Leave it to `XDG_CONFIG_HOME` | (1): it works for programs, the REPL and the kernel alike, before PARI starts |

## 3. D37b, the prototype (2026-12-05)

`factor` and `det` through python-flint with ER2's own conversions (an ER2 polynomial's PARI
coefficients to `fmpz_poly` and the factors back to a `FactoredForm`; an ER2 `Matrix` to
`fmpz_mat`), against ER2 today (PARI), end to end; the printed result was the same in every
case:

| Case | ER2 (PARI) | ER2 with python-flint | Gain |
| --- | --- | --- | --- |
| `det`, 10x10 over Z | 62 µs | 16 µs | ×4.0 |
| `det`, 20x20 | 318 µs | 73 µs | ×4.4 |
| `det`, 50x50 | 3.1 ms | 0.76 ms | ×4.2 |
| `factor`, degree 24 over Z | 1.2 ms | 0.42 ms | ×2.8 |
| `factor`, degree 60 | 10.3 ms | 1.1 ms | ×9.5 |
| `factor`, degree 120 | 33.5 ms | 4.8 ms | ×7.0 |

The conversion costs little against FLINT's lead, so an optional engine `er2[flint]` would keep
most of the raw gain. What it would take: routes in the dispatch table for the operations FLINT
does faster, each compared with PARI on random input (§7 R2) and timed in `benchmarks/routes.py`
(§7 R7); a CI job with and without it; and the extra in `pyproject.toml`.

## 4. More FLINT routes (2026-12-06)

The maintainer asked to keep improving the engine. Measured end to end, with ER2's conversions,
against ER2 on PARI (the same result in every case):

| Operation | Gain | Taken |
| --- | --- | --- |
| `rank`, 5x5 / 10x10 / 20x20 over Z | ×4.4 / ×2.1 / ×2.6 | yes |
| `charpoly`, 5x5 / 10x10 / 20x20 over Z | ×4.0 / ×1.9 / ×7.4 | yes |
| `factor`, degree 20 / 60 over Q | ×5.2 / ×7.0 | yes |
| `gcd`, degree 20 / 60 over Z | ×2.1 / ×2.8 | yes |
| `solve(A, b)` over Q | ×1.3–2.5 | not yet (a singular matrix must raise PARI's error) |
| `det` over Q | ×1.1–1.3 | no |
| `inverse` over Z or Q | ×0.6–1.7, slower from 10x10 | no |

## 5. Still more FLINT routes (2026-12-06)

| Operation | Gain, end to end | Taken |
| --- | --- | --- |
| `minpoly`, 5x5 / 10x10 / 20x20 over Q | ×4.3 / ×21 / ×247 | yes |
| `kernel`, 5x5 to 20x20 | ×11–46 | yes |
| `Matrix.rref`, 5x5 to 20x20 over Q | ×16–23 | yes |
| `smith_form`, 5x5 to 20x20 | ×2.6–4.2 | yes |
| `factor(f, modulus=p)`, degree 12 / 48 | ×4.6 / ×2.9 | yes |
| `resultant`, `discriminant` over Z | ×1.7–2.8 | yes |
| `isprime` below 2^64 (a proof there) | ×1.4–1.6 a number, ×2 a range | yes |
| `hermite_form` | — | no: FLINT's normal form follows another convention |
| `fibonacci`, `binomial` | ×1.5–7, in microseconds | no |

At 31 digits FLINT's `is_prime` takes as long as PARI's APRCL proof (1.7 ms against 2.0 ms),
which suggests it proves too; until its documentation says so, numbers from 2^64 up stay with
PARI's proof, by the maintainer's decision. (Settled in §7.)

## 6. Number theory below 2^64, products and systems (2026-12-06)

Below 2^64 FLINT's factorization is certain (BPSW is deterministic there), and much faster than
PARI's, which proves every factor. End to end, against ER2 on PARI:

| Operation | Gain | Taken |
| --- | --- | --- |
| `factor(n)`, `phi`, `sigma`, `numdiv`, `omega`, `bigomega`, `issquarefree`, random n near 10^18 | ×4–5 (×1.6 near 10^9; level below 10^6, where dispatch dominates) | yes, for 1 <= n < 2^64 |
| `mu`, random n near 10^18 | ×55 | yes |
| `A*B`, 10x10 / 40x40 over Q | ×3 / ×3.2 | yes |
| `solve(A, b)`, 10x10 over Q | ×4.6 | yes; a singular `A` gets PARI's error |
| `kernel`, regular / singular / wide, 5x5 to 40x40 | ×1.4–4.2 | yes, the echelon basis computed by FLINT too |

0, negative numbers and n >= 2^64 keep PARI (its conventions, and its proofs above 2^64).

## 7. `isprime` above 2^64 (2026-12-06)

The source settles §5's question. python-flint's `fmpz.is_prime` calls FLINT's `fmpz_is_prime`
(`src/flint/types/fmpz.pyx`), which shares its first steps with the probable-prime test
(`src/fmpz/is_prime.c`: trial division, a square test, a base-2 strong test) and then, where the
probable-prime test would stop at BPSW, proves: two-word numbers through `n_ll_is_prime`, larger
ones by Pocklington, Brillhart–Lehmer–Selfridge, Morrison, and finally ECPP (from 250 bits) or
APRCL. When nothing proves or disproves it, it raises an error instead of answering "probably".
FLINT 3.6.0, the one python-flint 0.9.0 bundles.

Timed on primes, the median of five random ones per size (composites take microseconds on both):

| Size | FLINT against PARI | Taken |
| --- | --- | --- |
| 65–80 bits | ×50–120 | yes |
| 84–330 bits | ×0.45–1.4, a tie at best | no: PARI at equal speed |
| 360 / 400 / 500 bits | ×1.8 / ×1.3 / ×2.0 | yes, from 2^360 |

So `isprime` takes FLINT for 0 <= n < 2^80 and n >= 2^360 (a `range` entirely in one of them);
PARI keeps the rest, and negative numbers.

