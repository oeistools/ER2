<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/MathOpenTools/ER2/main/assets/er2-logo-dark.svg">
    <img alt="ER2 — Mathematical Python" src="https://raw.githubusercontent.com/MathOpenTools/ER2/main/assets/er2-logo.svg" width="400">
  </picture>
</h1>

[![PyPI](https://img.shields.io/pypi/v/er2?label=PyPI)](https://pypi.org/project/er2/)
[![CI](https://github.com/MathOpenTools/ER2/actions/workflows/ci.yml/badge.svg)](https://github.com/MathOpenTools/ER2/actions/workflows/ci.yml)
[![Python](https://img.shields.io/pypi/pyversions/er2)](https://pypi.org/project/er2/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/MathOpenTools/ER2/blob/main/LICENSE)
[![ER2 — mathematical Python](https://raw.githubusercontent.com/MathOpenTools/ER2/main/assets/er2-badge.svg)](https://mathopentools.github.io/ER2/)

**ER2** is Python with mathematics built in: symbolic syntax, exact arithmetic by default, and
computational number theory powered by [PARI/GP](https://pari.math.u-bordeaux.fr/).

It is named after the Hungarian mathematician **Paul Erdős**. In Spanish, "Erdős" sounds like
"ER-dos", which is where *ER2* comes from.

## Why ER2?

- **Write mathematics as mathematics.** `x^2` is a power, `1/3` is exactly one third, and
  `sym x` declares a symbol. There are no imports and no `Rational(1, 3)`.
- **Two engines, one language.** ER2 sends each computation to the right backend. PARI/GP, one of
  the fastest number theory systems, computes integers, primes and modular arithmetic, and also
  the algebra of symbols: polynomials, rational functions and `sin`, `cos`, `exp`… of linear
  arguments live in PARI in canonical form (`sin(x)^2 + cos(x)^2` is `1` as soon as it is
  written), tens to thousands of times faster than SymPy. SymPy covers the rest of calculus and
  simplification.
- **It is still Python.** All Python syntax works, every library imports as usual, and ER2 runs in
  Jupyter and Quarto with LaTeX output.

## Quick start

ER2 is on PyPI as [`er2`](https://pypi.org/project/er2/). It needs Python ≥ 3.13. PARI 2.19
comes inside the cypari2 wheel, so there is nothing else to install. (0.11 was the last version
for Python 3.12, with PARI 2.17 there.)

| Platform | Status |
|----------|--------|
| Linux | ✅ Supported, and tested in CI |
| macOS | ✅ Supported, Apple Silicon and Intel, and tested in CI |
| Windows | ❌ Not supported yet: cypari2 has no Windows build, in progress upstream in [cypari2#186](https://github.com/sagemath/cypari2/pull/186) (WSL works, as Linux) |

```bash
pip install er2                 # or: uv tool install er2
pip install "er2[sympy]"        # with SymPy, for simplify, general integrals, pi, log…
pip install "er2[flint]"        # with FLINT: faster factor, gcd, det, rank, charpoly
pip install "er2[jupyter]"      # with the Jupyter kernel
pip install "er2[oeis]"         # with access to the OEIS
```

`pip install er2` brings PARI only (through cypari2): number theory, exact arithmetic,
polynomials, rational functions, power series, matrices, exact `sqrt` and `I`, and `sin`/`exp`…
of linear arguments all work without SymPy, and so do `solve`, `integrate`, `limit` and
`simplify` of rational functions. What only SymPy does (`simplify` of other expressions, Gröbner
bases, `pi`, `log`, general integrals and limits…) needs
the `er2[sympy]` extra, and says so if it is missing. A program never chooses an engine: ER2
takes the faster one that can answer each call, and they all give the same answer, so the
[basic examples](https://github.com/MathOpenTools/ER2/tree/main/examples/basics) print the same
whatever is installed.

Save this as `hello.er2` and run `er2 hello.er2`:

```python
print("Hello from ER2")
print(2^10, 1/3 + 1/6)      # ^ is power; division is exact
sym x
print(expand((x + 1)^3))    # symbolic algebra
print(isprime(2^127 - 1))   # number theory, by PARI
```

```text
Hello from ER2
1024 1/2
x^3 + 3*x^2 + 3*x + 1
True
```

Then try the REPL (`er2`) or open a notebook: see [Jupyter and Quarto](#jupyter-and-quarto).
`er2 --show-python hello.er2` shows the Python that ER2 generates, and `er2 --trace-backend
hello.er2` runs it showing on stderr which backend (PARI or SymPy) computed each call;
`er2 --check-backends hello.er2` computes each call with the other backends too and reports any
disagreement. To work on ER2 itself, clone
the repository instead: see [Development](#development).

## A taste of ER2

```python
import numpy as np            # any Python library, imported as usual

sym x                         # declare a symbol
f = x^2 + 2*x + 1             # ^ means power

print(factor(f))              # (x + 1)^2
print(diff(f, x))             # 2*x + 2
print(latex(f))               # x^{2} + 2 x + 1  (any expression → LaTeX)

print(1/3)                    # 1/3, exact and not 0.333...
print(isprime(2^521 - 1))     # True  (PARI)
print(phi(123456789))         # 82260072
print(factor(2^127 - 1))      # 2^127 - 1 is prime
print(factor(360))            # 2^3 * 3^2 * 5

for k in range(1, 20):        # ordinary Python
    if isprime(k):
        print(k)

np.zeros(2^3)                 # ER2 numbers pass straight into libraries
```

## Examples

Each program runs with `uv run er2 examples/<name>.er2`, and its expected output is checked by the
test suite.

| Example | What it shows |
|---------|---------------|
| [hello.er2](https://github.com/MathOpenTools/ER2/blob/main/examples/hello.er2) | The smallest tour: power, exact division, algebra, a primality test |
| [syntax.er2](https://github.com/MathOpenTools/ER2/blob/main/examples/syntax.er2) | Every ER2 syntax difference from Python: `^`, `^^`, exact literals, `sym`, `5r` |
| [factorization.er2](https://github.com/MathOpenTools/ER2/blob/main/examples/factorization.er2) | One `factor` for integers, rationals and polynomials; partial factorizations |
| [mvp.er2](https://github.com/MathOpenTools/ER2/blob/main/examples/mvp.er2) | The MVP program: CAS and number theory together |
| [demo.qmd](https://github.com/MathOpenTools/ER2/blob/main/examples/demo.qmd) | A Quarto tour with rendered math, including the OEIS (`make render`) |
| [mvp.ipynb](https://github.com/MathOpenTools/ER2/blob/main/examples/mvp.ipynb) | The MVP as a Jupyter notebook |

## Documentation

The documentation site is at **<https://mathopentools.github.io/ER2/>**, built by Quarto and executed by ER2 itself.

| If you want to… | Read |
|-----------------|------|
| **Use ER2** | This README, the [examples](#examples), and [docs/PARI_FUNCTIONS.md](https://github.com/MathOpenTools/ER2/blob/main/docs/PARI_FUNCTIONS.md) (every PARI function and its ER2 name) |
| **Decide whether ER2 fits** | [docs/COMPARISON.md](https://github.com/MathOpenTools/ER2/blob/main/docs/COMPARISON.md): what ER2 gives over Python, SymPy, SageMath and PARI/GP, the measured costs, and where it stops |
| **Know exactly what the language is** | [docs/LANGUAGE.md](https://github.com/MathOpenTools/ER2/blob/main/docs/LANGUAGE.md): the normative specification — the differences from Python, precedence, the number model, and what is stable before 1.0 |
| **Understand the design** | [ARCHITECTURE.md](https://github.com/MathOpenTools/ER2/blob/main/ARCHITECTURE.md): the compatibility contract and the components; [the design decisions](https://github.com/MathOpenTools/ER2/blob/main/docs/decisions/README.md), D1–D44, one file each |
| **Follow the project** | [PLAN.md](https://github.com/MathOpenTools/ER2/blob/main/PLAN.md) (what is ahead) and [HISTORY.md](https://github.com/MathOpenTools/ER2/blob/main/docs/HISTORY.md) (the finished milestones), [CHANGELOG.md](https://github.com/MathOpenTools/ER2/blob/main/CHANGELOG.md) (releases and versioning policy), [docs/BENCHMARKS.md](https://github.com/MathOpenTools/ER2/blob/main/docs/BENCHMARKS.md) |
| **Contribute** | [docs/OVERVIEW.md](https://github.com/MathOpenTools/ER2/blob/main/docs/OVERVIEW.md) (the pipeline and the modules in two pages), then [CONTRIBUTING.md](https://github.com/MathOpenTools/ER2/blob/main/CONTRIBUTING.md): setup, tests, rules for each part of the code, good first contributions |

Contributions written with AI assistants follow the same rules as any other ([CONTRIBUTING.md](https://github.com/MathOpenTools/ER2/blob/main/CONTRIBUTING.md)).

## Algebra (0.5)

Matrices over Z, Q and rational functions are ER2's own `Matrix`, computed by PARI: they print,
index and fail as SymPy's `Matrix`, and need no SymPy (D34). Other entries give SymPy's.

```python
sym x, y

det(Matrix([[2, 1], [1, 3]]))        # 5, computed by PARI
kernel(Matrix([[1, 2], [2, 4]]))     # [Matrix([[1], [-1/2]])]
smith_form(Matrix([[2, 4], [6, 8]])) # Matrix([[2, 0], [0, 4]]), as SymPy's

factor(x^8 - x, modulus=2)           # x*(x + 1)*(x^3 + x + 1)*(x^3 + x^2 + 1)
isirreducible(x^2 + x + 1, modulus=2)   # True

a = GF(9).gen()                      # the finite field with 9 elements
a^4, a.order(), minpoly(a)           # 2, 8, x^2 + x + 2

resultant(x^2 + 1, x^3 - 2, x)       # 5
discriminant(x^3 + x + 1)            # -31

G = groebner([x^2 + y^2 - 1, x - y], x, y)
list(G)                              # [x - y, 2*y^2 - 1]
reduce(x^2 + y^2, G)                 # 1, the normal form

K = NumberField(x^2 + 5)             # Q(sqrt(-5))
K.discriminant, K.class_number()     # -20, 2
K.factor(2)                          # [((2, x + 1), 2)]: 2 ramifies
K.factor(3)                          # 3 splits into two primes
```

`resultant` follows the standard sign convention, which is PARI's, so
`resultant(f, g)` and `resultant(g, f)` differ in sign when both degrees are odd
([D16](https://github.com/MathOpenTools/ER2/blob/main/docs/decisions/D16-sign-of-resultant.md)). A class number is only as good as the GRH unless you ask for
`certify=True`.

## Symbolic core and more (0.9)

Values built from symbols live in PARI, in canonical form: identities hold as soon as they are
written, and algebra and calculus run tens to thousands of times faster than SymPy, with SymPy's
answers ([docs/LANGUAGE.md](https://github.com/MathOpenTools/ER2/blob/main/docs/LANGUAGE.md) §6.2).

```python
sym x, n

(x + 1)^2                        # x^2 + 2*x + 1
sin(x)^2 + cos(x)^2              # 1, decided when built
sin(x)^2                         # 1/2 - cos(2*x)/2
diff(tan(x), x)                  # 2/(cos(2*x) + 1)
integrate(x*exp(x), x)           # (x - 1)*exp(x)
series(tan(x), x, 0, 6)          # x + x^3/3 + 2*x^5/15 + O(x^6)

interpolate([1, 4, 9], x)        # x^2
summation(x^3, (x, 1, n))        # n^4/4 + n^3/2 + n^2/4
nroots(x^2 - 2, n=5)             # [-1.4142, 1.4142]
apart(1/((x - 1)*(2*x + 1)), x)  # -2/(3*(2*x + 1)) + 1/(3*(x - 1))
factor(x^4 - 10*x^2 + 1, extension=sqrt(2))
                                 # (x^2 - 2*sqrt(2)*x - 1)*(x^2 + 2*sqrt(2)*x - 1)

E = EllipticCurve(-1, 1)         # y^2 = x^3 - x + 1
E.conductor(), E.rank()          # 92, 1
E.reduce(7).order(), E.ap(7)     # 12, -4
EllipticCurve(0, 1).torsion_points()
                                 # [O, (-1, 0), (0, 1), (0, -1), (2, 3), (2, -3)]

piltz_tau(12, 3), dedekind_psi(10, 2), carmichael(15)   # 18, 130, 4

@multiplicative                  # your own arithmetic function, from p^e
def psi2(p, e):
    return p^(2*e - 2) * (p^2 + 1)
psi2(10)                         # 130
```

## Without SymPy, and faster (0.10)

`pip install er2` is PARI alone, and the symbolic core needs nothing else: every line below
prints the same with or without SymPy installed (D34–D40). When both engines can answer a call,
ER2 takes the faster ([docs/ROUTES.md](https://github.com/MathOpenTools/ER2/blob/main/docs/ROUTES.md)).

```python
sym x, y

integrate(1/(x^2 - 1), x)               # log(x - 1)/2 - log(x + 1)/2
integrate(1/(x^2 + 2*x + 5), x)         # atan(x/2 + 1/2)/2
solve([x + y - 3, x - y - 1], [x, y])   # {x: 2, y: 1}
solve(x^2 - 2*x - 1, x)                 # [1 - sqrt(2), 1 + sqrt(2)]
limit((2*x^2 + 1)/(x^2 - x), x, oo)     # 2
series(exp(x)/(1 - x), x, 0, 4)         # 1 + 2*x + 5*x^2/2 + 8*x^3/3 + O(x^4)
(1 + sqrt(2))^5, 1/(1 + I)              # 41 + 29*sqrt(2), 1/2 - I/2
Matrix([[1, x], [x, 1]]).det()          # 1 - x^2
phi(range(1, 11))                       # [1, 1, 2, 2, 4, 2, 6, 4, 6, 4], one PARI call
```

`pip install "er2[sympy]"` adds the rest of symbolic computation (`pi`, `log`, general integrals,
Gröbner bases…), and `pip install "er2[flint]"` makes polynomial `factor` and `gcd` and integer
`det`, `rank` and `charpoly` 2 to 9 times faster.
[docs/UPGRADING.md](https://github.com/MathOpenTools/ER2/blob/main/docs/UPGRADING.md) lists what
changes from 0.9.

## Python compatibility

ER2 is a superset of Python and follows the same model as SageMath:

- **All Python syntax works**: classes, decorators, generators, `async`, `match`, f-strings, type hints, and the rest.
- **The whole ecosystem is available** through normal `import`: NumPy, SciPy, pandas, Matplotlib, and so on.
- **Only `.er2` sources are translated.** Your `.py` modules and installed libraries run as ordinary Python and are never modified.
- **Inside `.er2` files there are only a few deliberate differences**:

  | Construct   | Python        | ER2                           |
  |-------------|---------------|-------------------------------|
  | `a ^ b`     | XOR           | power                         |
  | `a ^^ b`    | syntax error  | XOR                           |
  | `1/3`       | `0.333…`      | exact rational `1/3`          |
  | `sym x, y`  | syntax error  | declares symbols `x`, `y`     |
  | `5r`        | syntax error  | `5` (deprecated)              |

## Jupyter and Quarto

ER2 runs in notebooks and in Quarto documents:

- **ER2 kernel**: run `er2 kernel install`, then pick "ER2" in Jupyter. In Quarto, set `jupyter: er2` in the front matter. If Quarto or your editor reports `Jupyter kernel 'er2' not found`, it is only looking inside the project's virtual environment: run `er2 kernel install --sys-prefix` as well. In VS Code, the Quarto **Preview** button uses the system Python unless `QUARTO_PYTHON` is set. Add `"terminal.integrated.env.linux": {"QUARTO_PYTHON": "${workspaceFolder}/.venv/bin/python"}` to `.vscode/settings.json`.
- **Any Python kernel**: add `%load_ext er2` in the first cell.
- **`` ```{er2} `` cells in Quarto**: with the [ER2-ENGINE](https://github.com/MathOpenTools/ER2-ENGINE)
  extension (`quarto add MathOpenTools/ER2-ENGINE`, then `engine: er2` in the front matter), cells
  are written `` ```{er2} `` and highlighted as ER2. Without it, Quarto does not execute them,
  so cells stay `` ```{python} `` (docs/LANGUAGE.md §10 R2).
- **LaTeX everywhere**: expressions render as math. `show(f)` displays one, and
  `` `{python} latex(f)` `` puts inline math in Quarto text.

````markdown
---
title: "Mersenne primes"
jupyter: er2
---

```{python}
[p for p in range(2, 130) if isprime(2^p - 1)]
```
````

## Ecosystem

ER2 is the language; three sibling repositories of the
[MathOpenTools](https://github.com/MathOpenTools?q=er2) organization (topic `er2`) work with it:

| Repository | What it is | Install |
|---|---|---|
| [ER2](https://github.com/MathOpenTools/ER2) | The language: preparser, runtime, PARI and SymPy backends, the `er2` kernel | `pip install er2` |
| [ER2-ENGINE](https://github.com/MathOpenTools/ER2-ENGINE) | Quarto engine: `` ```{er2} `` cells with `engine: er2` (LANGUAGE.md §10 R2, D31; [the two ways to use Quarto](https://github.com/MathOpenTools/ER2/blob/main/docs/QUARTO.md)) | `quarto add MathOpenTools/ER2-ENGINE` |
| [ER2-VSCODE](https://github.com/MathOpenTools/ER2-VSCODE) | VS Code language support: highlighting of `.er2` files | the `.vsix` of its repository |
| [PARI-GP-ENGINE](https://github.com/MathOpenTools/PARI-GP-ENGINE) | The same Quarto engine for PARI/GP code, ER2-ENGINE's sibling | `quarto add MathOpenTools/PARI-GP-ENGINE` |

Each is versioned and released on its own (PyPI, Quarto, VS Code), and follows ER2's
[docs/LANGUAGE.md](https://github.com/MathOpenTools/ER2/blob/main/docs/LANGUAGE.md) as the
definition of the language.

## How it works

ER2 does not introduce a new interpreter. It has three parts:

```mermaid
flowchart LR
    PROG[".er2 program<br/>REPL · notebook"] --> DIS{"dispatch<br/>for each call: the arguments<br/>and the engines installed"}
    DIS --> PARI["<b>PARI</b> · always<br/>number theory · polynomials<br/>series · matrices<br/>sin, exp… of linear arguments"]
    DIS -. "er2[flint]" .-> FLINT["<b>FLINT</b> · optional<br/>factor · gcd · resultant<br/>det · rank · charpoly · minpoly<br/>kernel · rref · solve · A*B<br/>isprime, proven<br/>phi · sigma · mu below 2^64"]
    DIS -. "er2[sympy]" .-> SYMPY["<b>SymPy</b> · optional<br/>simplify · general integrals<br/>and limits · pi, E, log<br/>solve with radicals · Gröbner"]
    DIS --> OWN["<b>ER2 itself</b><br/>exact numbers<br/>sqrt and I · printing, LaTeX"]
    PARI --> ANS["one answer<br/>as ER2 values"]
    FLINT --> ANS
    SYMPY --> ANS
    OWN --> ANS
```

The preparser turns `.er2` source into plain Python, which CPython runs; ER2's runtime holds the
types, the printing and the dispatch, which sends each call to the fastest engine that gives the
same answer. PARI is always there; FLINT and SymPy are optional extras, and a program never names
an engine ([docs/ROUTES.md](https://github.com/MathOpenTools/ER2/blob/main/docs/ROUTES.md) times the
choices).

1. **Preparser.** A token-level, source-to-source translation from `.er2` to Python.
2. **Runtime.** The `er2` package provides the mathematical types and the functions (`factor`, `diff`, `phi`, …).
3. **Backends.** PARI, through [cypari2](https://github.com/sagemath/cypari2), computes number theory and the symbolic values ER2 keeps in canonical form (rational functions, and `sin`, `cos`, `exp`… of linear arguments); [SymPy](https://www.sympy.org/), optional (`er2[sympy]`), handles the rest of symbolic computation. ER2 chooses the faster backend automatically and both give the same answer, so `factor` works on both polynomials and integers.

## Status and roadmap

**Version 0.11.0, early development** (on PyPI since 2026-12-08). Milestones M1–M7 are done (M3 was the MVP). Algebra
(matrices, finite fields, `F_p`, resultants, Gröbner bases, `NumberField`), series (power,
Dirichlet, Euler products) and the language specification are all in.
[docs/LANGUAGE.md](https://github.com/MathOpenTools/ER2/blob/main/docs/LANGUAGE.md) now defines the language normatively, and
[CHANGELOG.md](https://github.com/MathOpenTools/ER2/blob/main/CHANGELOG.md) says what is stable, what is still experimental, and what has
changed. ER2 is [on PyPI](https://pypi.org/project/er2/), the
[documentation site](https://mathopentools.github.io/ER2/) is live, and
[docs/STABILITY.md](https://github.com/MathOpenTools/ER2/blob/main/docs/STABILITY.md) sets the
stability policy. What remains is 1.0 itself, which freezes the syntax and the public API.

| Version | Focus | Status |
|---------|-------|--------|
| 0.1 | Preparser: `sym`, `^`, `_x`, exact integers and rationals; Jupyter kernel, `%load_ext er2`, Quarto | ✅ |
| 0.2 | CAS on SymPy: `expand`, `factor`, `simplify`, `diff`, `integrate`, `limit`, `solve`, `series` | ✅ |
| 0.3 | Number theory on PARI: primality, factorization, `phi`, `sigma`, `mu`, … (the MVP) | ✅ |
| 0.4 | Automatic backend selection, PARI types (`Mod`, `Qfb`, series), benchmarks, the OEIS | ✅ |
| 0.5 | Algebra: matrices, finite fields, resultants, Gröbner bases, number fields | ✅ |
| 0.6 | Series: power, Dirichlet, Euler products | ✅ |
| 0.7 | The language specification, `docs/LANGUAGE.md`; first PyPI release | ✅ |
| 0.8 | Speed: integers are plain `int`, PARI loads on demand, faster rationals and matrices; better REPL and errors | ✅ |
| 0.9 | Symbolic core on PARI: rational functions, `sin`/`cos`/`exp`… of linear arguments in canonical form, `solve` and linear systems (D25–D28); elliptic curves; arithmetic functions and the user's GP functions (D29, D30) | ✅ |
| 0.10 | SymPy optional (`er2[sympy]`), ER2 types for what PARI returns (`Matrix`, `Real`, `PowerSeries`, exact `sqrt` and `I`), the faster engine per call, FLINT as an optional engine (`er2[flint]`), `oo` of its own; `series`, `limit`, `apart`, `simplify`, `solve` (linear systems too) and `integrate` of rational functions on PARI, with `log` and `atan` (D34–D40) | ✅ |
| 0.11 | PARI 2.19 and its new functions on Python 3.13 and later (D42), `integrate` with irrational quadratic factors without SymPy (D41), faster FLINT dispatch | ✅ |
| 1.0 | Frozen syntax and public API (documentation site and stability policy done) | in progress |

Beyond the table, every PARI function is available as `pari.<name>`, and PARI's sums and integrals
take Python functions (`pari.sum(lambda n: 1/n^2, 1, 10)`). Your own GP functions too: put `.gp`
files in `~/.config/er2/gp/` (or in the directories of `ER2_GP_PATH`) and ER2 reads them when
PARI starts, so `jordantot(n,k)=...` in a file is `pari.jordantot(10, 2)`. Deeper CPython
integration comes only after the syntax is stable.

**The `.gp` files run as code.** ER2 reads every `*.gp` in `$XDG_CONFIG_HOME/er2/gp/` (by default
`~/.config/er2/gp/`) and in each directory of `ER2_GP_PATH` (separated like `PATH`), in name
order, the first time a program uses PARI, in every program, the REPL and every notebook. Each
file runs as GP code with your permissions, so keep there only files you wrote or trust, and do
not add a directory others can write to `ER2_GP_PATH`. To run without them, set `ER2_NO_USER_GP=1`
(`ER2_NO_USER_GP=1 er2 program.er2`, or in the environment of a notebook server). A file PARI
cannot read gives a warning naming it, and the others are still read.

## Development

```bash
make install                    # uv sync + the ER2 kernel inside .venv
make test-fast                  # the tests without Jupyter and Quarto
make check                      # ruff, mypy and all tests, as in CI
make install-global             # the `er2` command for your user, editable (uv tool)
make preview FILE=my_doc.qmd    # live Quarto preview with the ER2 kernel
```

`make` lists every target. `make install-global` puts `er2` in `~/.local/bin`. It is an editable
install, so it follows changes to the code, and it registers the ER2 kernel for your user.

We keep dependencies deliberately minimal: `cypari2` at runtime, plus `sympy`, `ipykernel` and
`oeis-tools` as the optional `er2[sympy]`, `er2[jupyter]` and `er2[oeis]` extras. Development
uses `pytest`, `ruff` and `sympy`. The code follows [PEP 8](https://peps.python.org/pep-0008/).

## Contributing

ER2 is maintained by **Enrique Pérez Herrero** ([energycode.org@gmail.com](mailto:energycode.org@gmail.com)).

Contributions are welcome, from a bug report with a three-line example to a new feature.
[CONTRIBUTING.md](https://github.com/MathOpenTools/ER2/blob/main/CONTRIBUTING.md) explains how to set up, what a pull request needs, and where to
start if you are new to the project.

## Citation

If you use ER2 in your work, please cite it. The metadata is in [CITATION.cff](https://github.com/MathOpenTools/ER2/blob/main/CITATION.cff), and
GitHub shows it through **"Cite this repository"**. Please also cite
PARI/GP and SymPy, which ER2 builds on ([References](#references)).

## References

ER2 builds on PARI/GP and SymPy, and its `Real` ports mpmath's rounding and printing; cite
them as their authors ask ([PARI/GP FAQ](https://pari.math.u-bordeaux.fr/faq.html),
[SymPy: citing](https://docs.sympy.org/latest/citing.html), [mpmath](https://mpmath.org/)). The BibTeX entries are in
[docs/references.bib](https://github.com/MathOpenTools/ER2/blob/main/docs/references.bib).

- The PARI Group, *PARI/GP version 2.19.1*, Univ. Bordeaux, 2026,
  <http://pari.math.u-bordeaux.fr/>.
- Meurer A, Smith CP, Paprocki M, Čertík O, Kirpichev SB, Rocklin M, Kumar A, Ivanov S,
  Moore JK, Singh S, Rathnayake T, Vig S, Granger BE, Muller RP, Bonazzi F, Gupta H, Vats S,
  Johansson F, Pedregosa F, Curry MJ, Terrel AR, Roučka Š, Saboo A, Fernando I, Kulal S,
  Cimrman R, Scopatz A. (2017) SymPy: symbolic computing in Python. *PeerJ Computer Science*
  3:e103 <https://doi.org/10.7717/peerj-cs.103>
- The mpmath development team. *mpmath: a Python library for arbitrary-precision
  floating-point arithmetic (version 1.3.0)*, 2023. <http://mpmath.org/>.

## License

MathOpenTools. (c) 2026 Enrique Pérez Herrero.
[MIT](https://github.com/MathOpenTools/ER2/blob/main/LICENSE)
