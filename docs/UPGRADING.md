# Upgrading to ER2 0.10

ER2 0.10 makes SymPy optional (D34) and gives ER2 its own types for what PARI returns. A
program's printed output does not change: every new type prints and typesets as the SymPy value
it replaces, and compares equal to it. What can change is the installation, and the *type* of
some results for code that inspects them from Python.

## 1. Installation

`pip install er2` no longer installs SymPy. Without it, number theory, exact arithmetic,
polynomials and rational functions, power series, matrices over Z, Q and Q(x), exact `sqrt` and
`I`, and `sin`, `cos`, `exp`… of linear arguments all work. What needs SymPy stops at once and
says so:

```text
ModuleNotFoundError: `pi` needs SymPy, which is not installed: pip install "er2[sympy]"
```

**What to do:** if your programs use `pi`, `E`, `log`, `simplify` of anything but a rational
function, integrals or limits of anything but rational functions and `sin`, `exp`… of linear
arguments, `solve` beyond square roots and linear systems, or Gröbner bases, install the extra:

```bash
pip install "er2[sympy]"
```

Existing environments keep the SymPy they have; only new installations change.

## 2. Result types

These results were SymPy objects and are now ER2 values. Each prints the same, compares equal
to the SymPy value (`==`), and converts to it with `sympy.sympify(value)`:

| Result | Was | Is now |
| --- | --- | --- |
| A matrix from PARI (`inverse`, `kernel`, `solve(A, b)`, `hermite_form`…), and `Matrix(...)` over Z, Q, Q(x) | `sympy.Matrix` | `er2.runtime.matrix.Matrix` |
| A PARI real (`pari.zeta(2)`) | `sympy.Float` | `er2.runtime.real.Real` |
| A polynomial PARI returns (`charpoly`, `minpoly`, `GF(q).modulus()`) | a SymPy expression | `RationalFunction` |
| `factor` of a polynomial or rational function | a SymPy product | `FactoredForm`, the function itself, printed factored |
| `series` of a rational or elementary function at 0, `generating_function` | a SymPy `Add` with `O` | `PowerSeries` |
| `sqrt` of a rational number, `I` | SymPy's | `QuadraticNumber` (`a + b*sqrt(d)`) |
| The real roots from `nroots` of an ER2 polynomial | `sympy.Float` | `Real` |

**What to do:**

- Code that tests types (`isinstance(m, sympy.MatrixBase)`) should test the value instead, or
  convert first: `sympy.sympify(m)` is SymPy's matrix, `sympy.Matrix(m.tolist())` too.
- SymPy methods that an ER2 type does not define still work: they run on the SymPy form, with a
  one-time `er2.config.ER2PerformanceWarning`. To silence it:

  ```python
  import warnings
  from er2.config import ER2PerformanceWarning

  warnings.filterwarnings("ignore", category=ER2PerformanceWarning)
  ```

- A `PowerSeries` multiplies at once (`s*t` is a series), where SymPy waited for `expand`.
- A `Matrix` is mutable and unhashable, as SymPy's.

## 3. Answers that may look different

Both are documented exceptions to "the same answer whichever engine" (LANGUAGE.md §7 R3):

- `integrate` of a rational function over Q now runs on PARI. The antiderivative is SymPy's up to
  a constant, and its rational part is one fraction: `integrate(1/x^2 + 3*x^2, x)` is
  `(x^4 - 1)/x`, where SymPy writes `x^3 - 1/x`.
- Only without SymPy (D40): `simplify` of a rational function returns it in lowest terms,
  `(3*x + 5)/(2*x^2 + 2)`, where SymPy may choose another form, `(3*x + 5)/(2*(x^2 + 1))`.
  With SymPy installed it is SymPy's, as in 0.9.
- `nroots` of a polynomial with a repeated root gives it exactly (`-3.00000000000000`), where
  SymPy's could drift (`-3.00000000000002`).

## 4. New in 0.10

`apart` (partial fractions), PARI routes for `series`, `limit` and `integrate` (with `log` and
`atan` terms, a `LogarithmicFunction`, D39), `solve` of linear systems written as equations,
exact `sqrt` and `I`, ER2's own `oo` (D38), and the faster engine for each call when SymPy is installed ([ROUTES.md](ROUTES.md)). The
full list is in the [changelog](../CHANGELOG.md).
