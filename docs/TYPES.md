# ER2's values and their types

What an ER2 program computes with. Most programs never need this page: every value prints as
mathematics and works with `+ - * / ^`, `==` and the functions of the prelude. It matters when a
program asks for a type (`type(v)`, `isinstance`), mixes ER2 values with a library, or wonders
why a SymPy method warns. The full list of names is in the [API reference](API.md).

## Numbers

| Type | Where it comes from | Example |
| --- | --- | --- |
| `int` | every integer literal: Python's own `int` (D2) | `2^100` |
| `Rational` | exact division of integers; a `fractions.Fraction` | `1/3` |
| `Real` | a PARI real number, with its precision in bits (D34) | `pari.zeta(2)` |
| `QuadraticNumber` | `sqrt` of a rational, and `I`: `a + b*sqrt(d)` exact (D36) | `sqrt(8)`, `1 + I` |
| `Infinity` | `oo` and `-oo`: a point of `limit`, an infinite limit (D38) | `limit(1/x^2, x, 0)` |
| `Mod` | integers modulo n | `Mod(3, 7)` |
| `FiniteFieldElement` | elements of `GF(q)` | `GF(9).gen()` |
| `Factorization` | `factor(n)` of an integer | `2^3 * 3^2 * 5` |
| `float` | a float literal, as in Python | `2.5` |

An arithmetic function given a `range` returns the list of its values, computed by PARI in one
call: `phi(range(1, 10001))` is ×6–7 faster than `[phi(n) for n in range(1, 10001)]`.

Integer and rational results stay exact: `1/3 + 1/6` is `1/2`, `2^-1` is `1/2`. A float enters only
when the program writes one, and then the result is a float, as in Python.

## Symbolic values

| Type | Where it comes from | Example |
| --- | --- | --- |
| `Symbol` | `sym x` | `x` |
| `RationalFunction` | arithmetic on symbols and rational numbers, in canonical form (D26) | `x^2 + 1`, `1/(x + 1)` |
| `FactoredForm` | `factor` of a polynomial or rational function | `(x - 1)*(x + 1)` |
| `PartialFractions` | `apart` | `-1/(2*(x + 1)) + 1/(2*(x - 1))` |
| `PowerSeries` | `series` around 0, `generating_function` | `1 + x + x^2 + O(x^3)` |
| `ElementaryFunction` | `sin`, `cos`, `exp`… of linear arguments, in canonical form (D27, D28) | `sin(x)^2` is `1/2 - cos(2*x)/2` |
| `LogarithmicFunction` | `integrate` of a rational function: a rational part plus `log` and `atan` terms (D39), and pairs of conjugate logarithms for real irrational roots (D41) | `log(x - 1)/2 - log(x + 1)/2` |
| `Matrix` | `Matrix(...)` over Z, Q or Q(x), and matrices PARI returns | `Matrix([[1, 2], [3, 4]])` |

These are kept in canonical form: a rational function is always in lowest terms, identities are
decided as values are built (`sin(x)^2 + cos(x)^2` is `1`), and a series multiplies at once.
`FactoredForm` and `PartialFractions` *are* the function: `factor(x^2 - 1) + 1` is `x^2`; only
their printing shows the factors or the fractions.

## When a value leaves its type

Some operations take a value outside what its type can hold; the result is then SymPy's, with the
same value (this needs `er2[sympy]`):

- `sqrt(2) + sqrt(3)`, `x + I`, `sqrt(x)`: two different radicals, or a radical and a symbol.
- `sin(x^2)`, `log(x)`, `pi*x`: functions and constants outside the canonical fragment.
- `x * 2.5`: a float with a symbol.
- `Matrix([[sqrt(2), x]])`: entries outside Q and Q(x).

Nothing is lost: SymPy computes on, and the answer prints the same way.

## Working with SymPy and other libraries

- **To SymPy.** `sympy.sympify(v)` gives SymPy's form of any ER2 value; so does passing it to a
  SymPy function, which calls `v._sympy_()`.
- **Comparing.** Every ER2 value compares equal (`==`) to its SymPy form.
- **SymPy's methods.** A method an ER2 type does not define (`.getO()` of a series, `.evalf()` of
  a quadratic number) runs on the SymPy form and warns once with
  `er2.config.ER2PerformanceWarning`: it works, more slowly. To silence it:

  ```python
  import warnings
  from er2.config import ER2PerformanceWarning

  warnings.filterwarnings("ignore", category=ER2PerformanceWarning)
  ```

- **Numbers to libraries.** `int`, `Rational` (a `Fraction`), `Real` (`float(v)`) and
  `QuadraticNumber` (`float(v)`, `complex(v)`) convert as Python numbers do; NumPy, pandas and
  Matplotlib take them (LANGUAGE.md §5.4).
- **Copying and hashing.** Values are immutable, except `Matrix`, which is mutable and
  unhashable, as SymPy's. A value hashes as its SymPy form, since it compares equal to it: with
  SymPy installed, the first `hash` of a symbolic value or a quadratic number (putting it in a
  `set` or a `dict`) imports SymPy, about 0.3 s once.

## Without SymPy

Every type above works without SymPy installed, and so do their printing and LaTeX. What needs
SymPy is only what leaves the types (the section above) and the SymPy-only functions (`simplify`
of anything but a rational function, D40; general integrals, `pi`…): they stop with an error naming `pip install "er2[sympy]"`.
