# Proposal: SymPy as an optional engine (D34)

| | |
| --- | --- |
| Status | **Accepted** 2026-12-05: D34a–D34e as proposed (§4). Done: all six steps of §5 |
| Follows | The idea of 2026-11-27 (a symbolic core of ER2's own on PARI, SymPy an optional engine), after D25–D32 put that core in place |
| Measurements | ER2 0.9.2 wheel on Python 3.14; PARI 2.17.2, cypari2 2.2.9, SymPy 1.14.0 |

## 1. Why

Since 0.9, values built from symbols live in PARI (D26–D28) and print without SymPy (D32). SymPy
is still a hard dependency: 45 MB installed (with mpmath, 49 MB; cypari2 is 13 MB) and about
0.33 s to import. The idea of 2026-11-27 ends with SymPy as an *optional* engine: installed for
what only it can do (`limit`, Gröbner bases, general simplification), and not needed for number
theory, exact arithmetic, polynomials, rational functions and elementary functions of linear
arguments.

## 2. What the code and the measurements say

ER2 0.9.2 was installed without SymPy (`pip install --no-deps er2 cypari2`), and the 17 example
programs of the repository were run. **4 run** (`hello`, `01_mersenne`, `02_factorization`,
`04_moebius`); **13 fail** with `ModuleNotFoundError: sympy`. The causes, from the tracebacks:

| Cause | Where | Examples it stops |
| --- | --- | --- |
| The prelude imports SymPy when a program names one of its values (`pi`, `Matrix`, `sqrt`, `log`, `oo`…) | `er2/prelude.py`, `SYMPY_NAMES` | `03_totient` (`pi`), `06_calculus`, `07_matrix`, `factorization`, `algebra` |
| A PARI polynomial comes back as a SymPy expression (`factor`, `series` of a polynomial) | `pari_backend/_output.py`, `_polynomial` | `05_algebra`, `09_power_series`, `syntax`, `mvp`, `series` |
| A PARI real comes back as `sympy.Float` | `pari_backend/_output.py`, `_real` | `number_theory` (`pari.zeta(2)`) |
| `GF(q).modulus()` and `NumberField` build or check a SymPy polynomial | `runtime/finite_field.py`, `runtime/number_field.py` | `08_finite_field`, `10_number_field` |

Of the 69 operations in [DISPATCH.md](DISPATCH.md), only **5** have no implementation but
SymPy's: `echelon_form`, `generating_function`, `groebner`, `limit` and `reduce`. The rest
already have a PARI or ER2 route for some or all of their arguments. What ties ER2 to SymPy is
not the operations but **four types**: the matrix (`Matrix` is SymPy's), the real number, the
polynomial that PARI returns, and the constants and functions outside the D27–D28 fragment
(`pi`, `E`, `I`, `oo`, `sqrt`, `log`).

## 3. The proposal

SymPy becomes the extra `er2[sympy]`; `pip install er2` installs ER2 and cypari2 only. Without
SymPy, everything in the PARI fragment works and gives the same answer as with it (LANGUAGE.md
§7 R2); the rest raises one clear error:

```text
ImportError: limit() needs SymPy: pip install "er2[sympy]"
```

To get there, ER2 needs its own form for the four types of §2:

1. **Polynomials from PARI** come back as `RationalFunction` values (D26), which already print
   and compute without SymPy. `factor` of a rational function returns a `FactoredForm`: a
   `RationalFunction` that prints and typesets its factors exactly as SymPy's factored form does
   today, and computes as its value (step 2a). A power series of a polynomial needs a series
   type of ER2's own (step 2b): a `RationalFunction` cannot carry the `O(x^n)` term.
2. **Reals** come back as an ER2 `Real`, a PARI `t_REAL` read into plain Python data (digits,
   exponent, precision), printed as SymPy prints its `Float` today, so output does not change.
3. **Matrices** over Z, Q and rational functions are an ER2 `Matrix` with plain Python entries,
   computed by PARI (`det`, `kernel`, `solve`, `hermite_form`…). Other entries (`sqrt(2)`,
   `sin(x^2)`) need SymPy, as now.
4. **Constants and functions outside the fragment** (`pi`, `E`, `I`, `oo`, `sqrt`, `log`) stay
   SymPy's: without SymPy, naming one gives the error above. `float(pi)` alone would be easy,
   but `6/pi^2` must stay exact (D21), and exact constants are outside D27–D28 (D28e).

## 4. Decisions for the maintainer

| ID | Question | Options | Proposal |
| --- | --- | --- | --- |
| D34a | Make SymPy optional? | (1) Yes, the extra `er2[sympy]`, as §3. (2) No: SymPy stays required, and ER2 only avoids importing it where it can | (1), when steps 1–4 of §5 are done; until then nothing changes for users |
| D34b | When does the install change | (1) 1.0, with the freeze. (2) A 0.x release, listed under **Changed** | (2): it changes no program, only what `pip install er2` brings |
| D34c | Reals without SymPy | (1) An ER2 `Real` over PARI's digits, printed as now. (2) Python `float` (loses precision). (3) `mpmath.mpf` (a dependency again) | (1): the precision asked (`n` digits) must survive |
| D34d | Matrices without SymPy | (1) An ER2 `Matrix` for Z, Q and rational functions; SymPy's for the rest. (2) Matrices keep needing SymPy | (1): linear algebra over Q is in PARI already (D12) |
| D34e | `pi`, `E`, `I`, `oo`, `sqrt`, `log` without SymPy | (1) Clear error naming the extra. (2) ER2 exact constants (a new type, outside D28e) | (1) |

## 5. Steps, if accepted

1. A CI job that installs the wheel without SymPy and runs the examples that must work, with
   the list growing step by step; and the error of §3 for every SymPy name.
2. Polynomials from PARI. (a) `factor` returns a `FactoredForm` (done: `mvp` and `syntax` now
   run without SymPy; `tests/runtime/test_factored_form.py` compares it with SymPy's factored form on
   random input). (b) An ER2 power series type, `PowerSeries`, for `series` (done: `09_power_series` runs
   without SymPy; `tests/runtime/test_power_series.py` compares it with SymPy's series on random
   input).
   `05_algebra` also calls `solve`, which stays SymPy's.
3. `Real` (D34c). Done: `er2/runtime/real.py`; `tests/runtime/test_real.py` compares it with SymPy's
   `Float` on random input (digits, LaTeX, rounding of every operation, powers, `==`, hash).
4. `GF(q).modulus()` and `NumberField` without SymPy. Done: every polynomial over Q that
   PARI returns is a `RationalFunction` (what §3.1 asked of step 2); `NumberField` validates
   on PARI; `factor(f, modulus=p)` runs on PARI. 9 of the 14 `.er2` examples run without
   SymPy; the rest use `pi`, `I`, `oo` (D34e), `Matrix` (step 5) or `solve`.
5. `Matrix` (D34d), the largest step. Done: `er2/runtime/matrix.py`; `tests/runtime/test_matrix.py`
   compares it with SymPy's `Matrix` on random input (text, LaTeX, arithmetic, `det`, `inv`,
   `rank`, `nullspace`, `rref`, indexing, errors). `07_matrix` runs without SymPy: 10 of the 14
   `.er2` examples.
6. `pyproject.toml`: SymPy to the extra (D34a, D34b); README, LANGUAGE.md and CHANGELOG. Done:
   `pip install er2` brings cypari2 only. The maintainer added (2026-12-05) that with SymPy
   installed ER2 must still take the faster engine for each call: LANGUAGE.md §7 R7, and
   `benchmarks/routes.py`, which times every route with a SymPy alternative against it (114
   cases). It found `charpoly` over Q slower than SymPy's (now ×20 faster, from an integer
   matrix); the only cases left where SymPy is faster are primality *proofs* of large primes,
   kept by the maintainer's decision.
