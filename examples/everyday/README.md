# Everyday ER2

Five short programs for everyday mathematics. None of them says which engine computes what, or
configures anything: ER2 chooses PARI, FLINT or SymPy for each call by itself, and they all give
the same answer. These programs print exactly the same with PARI alone (`pip install er2`), with
FLINT (`er2[flint]`), with SymPy (`er2[sympy]`) or with both; a test runs each one in those four
installations (`tests/examples/test_engines.py`).

| Program | What it shows |
| --- | --- |
| [01_exact_numbers.er2](01_exact_numbers.er2) | Exact fractions and big integers, `sqrt` and `I` exact, a float only when asked |
| [02_polynomials.er2](02_polynomials.er2) | `factor`, `expand`, `gcd`, `apart`, `diff`, `integrate`, `solve`, `discriminant` |
| [03_series_and_limits.er2](03_series_and_limits.er2) | `series`, `limit` and `generating_function`, exactly |
| [04_linear_algebra.er2](04_linear_algebra.er2) | `det`, the inverse, `solve`, `charpoly`, `kernel`, `rref`, a matrix of polynomials |
| [05_number_theory.er2](05_number_theory.er2) | `factor`, `isprime`, `phi`, `sigma`, `mu`; a function of a whole `range` at once; `Mod` |

Run one with `er2 examples/everyday/02_polynomials.er2`. To see which engine computed each call,
`er2 --trace-backend examples/everyday/02_polynomials.er2`; to check that the others agree,
`er2 --check-backends …`. Neither changes the output.
