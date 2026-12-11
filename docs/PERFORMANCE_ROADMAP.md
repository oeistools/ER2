# ER2 performance roadmap

What "fast enough" means for ER2, how it is measured, and what is left. The figures come from
`benchmarks/run.py`; their history, run after run, is in [PERFORMANCE.md](PERFORMANCE.md).

## Goals, by subsystem

ER2 should be **faster than Python where it can be, and charge little over PARI/GP and SymPy
where it calls them**. Exactness and choosing the engine for the user have a price; the goal is
to keep that price small and measured, not to pretend it is zero.

| Subsystem | Target (ER2 / reference) | Reference | Benchmark section |
| --- | --- | --- | --- |
| Integer arithmetic | about 1.0 | the same code in Python | Integer arithmetic |
| Exact rationals | under 1.5 | `fractions.Fraction` | Exact rationals and large integers |
| Number theory on integers | under 2 | cypari2 on the same input | Number theory |
| Polynomials and matrices through PARI | under 3 at degree 20 / size 20 | cypari2 on PARI objects | Polynomials over F_p, Linear algebra |
| Symbolic calculus | about 1.0 | SymPy | Calculus and series |
| Rational and elementary functions in PARI (D26–D28) | well under 1 | SymPy | Rational functions, Elementary functions |
| Startup without symbols | under 3 | `python -c pass` | Startup |

The reference for PARI rows is handed objects already in PARI, so it times the backend alone;
ER2's time includes converting a SymPy object both ways. The *Conversions* section times those
conversions on their own, against the computation they serve.

## How a change is accepted

1. `make bench-baseline` before, if there is no baseline for the machine yet.
2. The change, with tests showing the results are unchanged (the same answer as before, or as
   the reference library, on random input where possible).
3. `make bench-compare`: the rows the change aims at improve, and no other row gets more than
   about 10 % worse (smaller differences are usually noise).
4. `make bench-record NOTE="what changed"`, so the history shows the step.

Measure before explaining (ARCHITECTURE §1.5): profile the call, find where the time goes, and
change that. The end-to-end figure is the one to quote, never the backend's.

## Done (2026-11-25 and 26)

| Change | Effect |
| --- | --- |
| Rational `+ - * /` built directly | `a + b` from 2.8 to about 1.5 times `Fraction` |
| D22: integers are `int`, `/` and `**` exact | numeric loop from 13.9 to 1.0 times Python |
| `factor(f, modulus=p)`: one conversion per call, terms read directly | degree 12 mod 7 from 49 to 14 times cypari2 |
| Faster start (smaller prime table, lazy version and REPL modules) | 145 to 93 ms without symbols |
| D23: integer matrices to PARI as GP text; matrices back from text | `det` 10x10 from 8.4 to 6.4 times cypari2 |
| Polynomials to PARI read from their terms | degree-12 conversion from 221 to 84 us |

## Done (2026-11-29, 0.9.0)

| Change | Effect |
| --- | --- |
| D26: rational functions of symbols held by PARI | `f + g` in x, y 21.6 us against 40.3 ms for SymPy's `cancel`; 3x3 `solve(A, b)` 75.7 ms against 6.24 s |
| D27, D28: `sin`, `cos`, `exp`, `sinh`... of linear arguments in PARI | `integrate` of x^k e^(-x) sin x 528 us against 6.45 s |
| D29: elliptic curves through PARI | points over F_1009 41.9 us against 776 ms (SymPy enumerates) |
| A program with symbols that does not print | starts without SymPy: 0.11 s |

## Done (2026-11-30)

| Change | Effect |
| --- | --- |
| D32, phases 1 and 2: polynomials and fractions printed from PARI, without SymPy | `sym x; print((x + 1)^5)` from 0.62 to 0.09 s |
| D32, phase 3: `sin`, `exp`… built and printed without SymPy | `sym x; print(sin(x)^2)` from 0.66 to 0.10 s |

## Done (2026-12-02)

| Change | Effect |
| --- | --- |
| The predefined symbols `_x`, `_y`… made only for code that names them (they start PARI) | a program of plain numbers from 97.9 to 63 ms, ×2.81 against Python: the startup target is met |
| The PARI name table read by its four short columns; note and summary parsed on demand | reading it from 4.1 to 1.5 ms; a program that calls PARI from 94.9 to 87.9 ms, ×3.93 |
| `pathlib` imported only to show an error (it was loaded by `er2.session` and the PARI backend) | 2.7 ms less: a program that calls PARI 86.8 ms (×3.74), plain numbers 56.7 ms (×2.44) |

## Done (2026-12-03, 0.9.2)

Measured on the same machine before and after each change (the machine was loaded, so the
figures are ratios of runs made side by side, not `benchmarks/run.py` rows).

| Change | Effect |
| --- | --- |
| PERF-002: the dispatch of a matrix of rational functions no longer asks SymPy about plain numbers and symbols | choosing the backend for `det` of a 10x10 matrix with one symbol from 575 to 40 us (30x30: 5.1 to 0.3 ms) |
| PERF-001: a matrix over Q reaches PARI as one GP text | 10x10 from 151 to 127 us |
| PERF-003: `kernel` asks PARI for the echelonized basis | 20x20 of rank 10 from 5.2 to 2.0 ms |
| PERF-004: `dedekind_psi`, `piltz_tau`, `unitary_sigma`, `jordan_totient` in one GP call each | two to four times faster for small `n` (`dedekind_psi(720720, 3)` from 22.7 to 5.3 us) |
| PERF-005: `factor` and `gcd` mod p read the symbol once and build the factors directly | degree 12 mod 7 from 434 to 218 us |

## Open, in order

1. ~~**Printing a symbolic value loads SymPy**~~ (measured 2026-11-29; done in D32, 2026-11-30). `RationalFunction` and
   `ElementaryFunction` print and give their LaTeX through their SymPy form, so `sym x` and
   `print(x^2 + 1)` take 0.62 s instead of 0.11 s, almost all of it importing SymPy. Writing
   the text and the LaTeX from PARI's object would keep such programs without SymPy; it must
   print exactly what ER2 prints now (term order with several symbols), which the tests check.
2. **Startup with SymPy.** About 400 ms is importing SymPy itself; ER2 loads it only when a
   program needs it.
3. **Startup with PARI** (2026-12-02). A program that calls PARI (`phi`, `factor`) takes 95 ms,
   ×4.24 against Python: about 20 ms is importing cypari2 and starting PARI, which such a program
   needs. What is left is ER2's own modules loaded before the first PARI call. The name table
   now costs 1.5 ms, `pathlib` is no longer loaded (×3.74); the rest is spread over many small
   imports, and `inspect` (about 3 ms) comes from cypari2 itself.
   **PARI 2.19 starts slower** (2026-12-08, median of 21 interleaved runs on the same
   machine). Python 3.12 with PARI 2.17: `python -c pass` 21 ms, `import cypari2` 54, and
   `Pari(maxprime=65536)` 59; `er2` of `print(1)` 67 and of `print(phi(1000))` 88. Python 3.14
   with PARI 2.19 (cypari2 2.2.9): 23, 57, **83**; 64 and **117**. Starting PARI went from 5
   to 26 ms, and `maxprime` no longer changes it: 0, 1000, 65536 and 500000 all take 25 ms in
   the process, where 2.17 takes 3.6 ms up to 65536 and 21 ms at 500000. cypari2's start is
   the same code in both versions, so the time is in PARI's own initialization, out of ER2's
   reach; the small table stays, since it is what makes 2.17 fast. ER2's own share
   (`print(1)` against Python, about 42 ms) did not change.
   **Profiled** (2026-12-08, `perf`, flat profile of `Pari(maxprime=65536)`): in 2.19, GMP
   takes 23 % of the process (about 15 ms; `__gmpn_mul_basecase` alone 12 %), under
   `zv_prod_Z`, `gen_product`, `PRIMES_interval` and `initprimetable`; in 2.17 GMP does not
   show. It is the product of the primes that PARI keeps for trial division (`prodprimes`):
   2.17 builds it up to the prime limit (94 041 bits with `maxprime=65536`, the primes below
   65 536), 2.19 up to the new `factorlimit` default, 2^20, whatever the prime limit (1 510 926
   bits). cypari2 starts PARI in `Pari()` and has no argument for `factorlimit`, so it cannot
   be lowered before the product is built; setting it afterwards (`default(factorlimit, ...)`)
   costs nothing but comes too late. The fix is upstream: build the product lazily, on the
   first `factor` that needs it (PARI), or let `Pari()` take `factorlimit` (cypari2).
   **Reported upstream** (2026-12-09):
   [sagemath/cypari2#246](https://github.com/sagemath/cypari2/issues/246) asks for a
   `factorlimit` argument to `Pari()`, or to report it to PARI if it belongs there. Measured
   again that day (`Pari()` only, median of fresh processes): with `maxprime` 1000, 65 536 and
   262 144, PARI 2.17.2 takes 3.7, 3.8 and 11.1 ms and PARI 2.19.1 26.0, 25.4 and 25.1 ms; at
   2^20 both take about 48 ms. Below 2^20 a smaller `maxprime` no longer helps; above it the
   prime table still costs. When cypari2 takes `factorlimit`, ER2 can pass it with `maxprime`
   and win back about 20 ms of every start (`er2/backends/pari_backend/_start.py`).

## Measured and left as they are

- **`resultant` of multivariate polynomials, PARI 2.19** (2026-12-11, the user). The benchmark
  "resultant in x" went from 0.036 to 0.325 ms between `3a0714b` and `7bf828c`; `git bisect`
  points at `3a1df42`, the move to PARI 2.19 (D42). It is PARI's own `polresultant`: on the
  same bivariate inputs PARI 2.17.2 takes 0.015 ms and PARI 2.19.1 0.25 ms, with equal results.
  Ducos' subresultants (`flag=2`) bring 2.19 back to 0.018 ms, but they are 12-41 times slower
  on univariate polynomials with large coefficients (degree 120, 64-bit coefficients: 157 ms
  against 13) and 25 % slower on bivariate ones of higher degree, so the default stays. ER2 is
  still 62 times faster than SymPy here (20 ms).
- **Matrix conversion, SymPy to PARI** (2026-11-26). A 10x10 integer matrix takes 61 us: 17 us
  reading SymPy's entries, 15 us writing the GP text, 29 us for GP to read it. The fastest route
  cypari2 offers from Python (each entry converted with `integer_to_gen`, then `PARI.matrix`)
  takes 45 us, so the gain left is small and not worth a second code path. Going lower needs
  C (Cython) or a shared integer matrix type such as python-flint's. Measured again on
  2026-12-03: packing the entries into one integer, which PARI reads without parsing, and
  unpacking it with a GP loop takes 44 us against 50 us for the text; not worth it either.
- **`phi`, `sigma` and other one-call functions** (2026-12-03). About 5 us over cypari2 per
  call, spread over the dispatch layers (the public function, the table, the conversions), none
  more than 1 us. Nothing large is left to remove.
- **Benchmarks in CI** (2026-11-26): the `benchmarks` job of `ci.yml` runs `--quick` and puts
  the report in the job summary. It reports and never blocks a pull request.
- **SymEngine** (2026-11-26). Much faster than SymPy where it has the function (five
  derivatives of `sin(x)*exp(x^2)`: 68 us against about 50 ms; a symbolic 8x8 `det`: 0.34 ms
  against 3.3 ms; import 105 ms against 330 ms), but 30 of the 51 SymPy names ER2 uses are
  missing (`integrate`, `limit`, `solve`, `simplify`, `factor`, `groebner`, `Poly`…). It cannot
  replace SymPy; ER2 stays on SymPy for now.
- **Loading PARI on first use** (D24, 2026-11-26, the user). A program without PARI starts in
  about 56 ms instead of 85 (fastest of 15 runs, same machine). A program that uses PARI pays
  about 4-5 ms more than before (85 to 89 ms, 40 runs each): the start itself is the same work,
  and turning the garbage collector off during it did not explain the difference. About 5 %,
  within the acceptance rule above; left as it is.
- **mypyc** (2026-11-27). It cannot compile `er2/runtime/numbers.py`: an internal error on
  `class Rational(Fraction)`. Compiling only the arithmetic (`_add` and `_number`, called from a
  Python method, since a compiled function does not bind as a method) made `a + b` slower: 0.94
  times `Fraction`, against 0.72 for the same function in Python. Without type annotations
  mypyc has nothing to specialise, and the call into the extension costs more than it saves.
  ER2 stays pure Python.
- **SymPy's core compiled with Cython** (2026-11-27, at the user's request). The 37 modules of
  `sympy/core` (SymPy 1.14.0) compile in three minutes, but only with `annotation_typing=False`:
  otherwise Cython enforces SymPy's annotations and the first `x - 1` fails. Compiled, against
  the same SymPy as pure Python, with the cache cleared before each call: building an
  expression 0-18 % faster, `expand((x + y + 1)^12)` 13-27 %, five derivatives 7-10 %, `series`
  5-8 %, `factor(x^20 - 1)` about 10 %, `integrate` unchanged, and `import sympy` no faster
  (about 420 ms either way). 9 of SymPy's 1963 core tests fail compiled (`test_Rational_new`,
  `test_rewrite_Add`, `test_var`, ...). A gain this size does not pay for shipping a patched,
  compiled SymPy for every platform and Python version, with tests SymPy itself fails; ER2
  keeps the SymPy wheel from PyPI.
