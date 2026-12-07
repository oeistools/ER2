# ER2 compared with Python, SymPy, SageMath and PARI/GP

A technical comparison: what each system is for, what ER2 takes from it, and where ER2 stops.
The figures come from `benchmarks/run.py` ([BENCHMARKS.md](BENCHMARKS.md)), measured on one
machine; ratios are ER2's time divided by the other system's. Figures are for PARI alone (`pip
install er2`) unless they say *with FLINT* (`er2[flint]`, D37b), which BENCHMARKS.md has installed.

## What ER2 gives over each

- **Over Python alone:** exact mathematics without asking for it (`1/3` is one third,
  `2^-1` is `1/2`), mathematical notation in and out (`x^2`, `sym x`; results print as
  `x^2 + 1` and `2^3 * 3^2 * 5`), and number theory, algebra and calculus without an import.
  Integer code keeps Python's speed (×1.0).
- **Over SymPy:** `x^2` instead of `x**2` and `sym x` instead of `symbols("x")`, PARI's
  number theory, and PARI chosen automatically where it is faster, with SymPy's answer: a 20x20
  integer determinant in a hundredth of SymPy's time, a series of `log` or `atan` in a
  three-hundredth. SymPy itself is optional (`er2[sympy]`), for what only it does.
- **Over PARI/GP:** Python instead of GP, so every Python library (NumPy, pandas, Matplotlib)
  and Jupyter work, and PARI and symbolic algebra in the same program. On integers the cost
  over calling PARI directly is small (`isprime` ×1.0, `factor` ×1.1), and with FLINT
  `phi`, `sigma` and `factor(n)` below 2^64 are as fast as cypari2 or faster.
- **Over SageMath:** `pip install er2`, with PARI inside the cypari2 wheel; a language whose
  difference from Python is one table, learnt in an afternoon; and a program without PARI or
  symbols starts in about 60 ms.
- **Only in ER2:** Python, SymPy and PARI as one language, with the engine chosen for each call;
  and documents (Quarto, Jupyter) written in ER2, where every result has a LaTeX form.

Where it does not win: GP alone is faster on matrices and polynomials (×1.6 to ×8 here, the price
of converting); SageMath covers far more mathematics (groups, algebraic geometry,
combinatorics); and ER2 adds no algorithms of its own.

## In one table

| | Python | SymPy | SageMath | PARI/GP | ER2 |
| --- | --- | --- | --- | --- | --- |
| What it is | a general language | a CAS, as a Python library | a distribution of many mathematical systems behind a Python language | a C library for number theory, and the GP language | Python with mathematical syntax, on SymPy and PARI |
| Language | Python | Python | Python, preparsed | GP | Python, preparsed (`.er2` files only) |
| `1/3` | `0.333…` | `Rational(1, 3)` if asked | `1/3` | `1/3` | `1/3` |
| `2^10` | `8` (XOR) | `8` (XOR) | `1024` | `1024` | `1024` |
| Symbols | — | `symbols("x")` | `var("x")` | any unbound name | `sym x` |
| Installs with | — | `pip` | its own distribution | a system package or source | `pip install er2` (PARI comes in the cypari2 wheel; SymPy is the extra `er2[sympy]`) |
| Own algorithms | — | all of its own | its own and those of the systems it bundles | all of its own | none: SymPy's and PARI's |

## Python

Python is the base: every Python program is an ER2 program, and an `.er2` file can import any
Python library. Inside `.er2` files only the differences in [LANGUAGE.md](LANGUAGE.md) §3 apply
(`^`, `^^`, exact `/` and `**`, `sym`, `5r`, the text echoed by `f"{a^2=}"`); `.py` files are
never changed.

Speed: integer code runs at Python's speed (the numeric loop is ×1.00, D22), because ER2 integers
are Python `int`s. Exact rationals cost about what `fractions.Fraction` costs (`a + b` ×1.2,
`a * b / (a - b)` ×1.1). An ER2 program that uses neither PARI nor SymPy starts in about 60 ms,
roughly three times `python -c pass`.

## SymPy

ER2 is not a rival to SymPy but a layer on it: SymPy is the optional engine `er2[sympy]` (D34),
used for what only it does, while values built from symbols live in PARI, in canonical form:
rational functions (D26) and `sin`, `cos`, `tan`, `exp`, `sinh`, `cosh`… of linear arguments
(D27, D28). When both engines can answer a call, ER2 takes the faster one and must give SymPy's
answer (LANGUAGE.md §7 R2, R7): every such route is tested against SymPy on random input, and
[ROUTES.md](ROUTES.md) times each one against SymPy's.

### Advantages

**Speed where PARI has the algorithm.** End to end, conversions included:

| Operation | ER2 against SymPy |
| --- | --- |
| `det`, 20x20 over Z | ×110 faster (0.5 ms against 56 ms) |
| `factor(n)`, a semiprime near 10^18 | ×50; ×200 with FLINT |
| `factor`, a polynomial of degree 60 | ×26 |
| `series` of `log(1 + 3x + x^2)`, `atan(x + 2x^2)`, `sin(x)/x`… (D35a) | ×300–960 |
| `series` of a rational function | ×900–15 000 |
| `apart`, partial fractions (D35d) | ×190 |
| `limit` of a rational function (D35b) | ×4 with SymPy's cache warm, about ×500 on a new input |
| `integrate x^k e^(-x) sin x` (D27, D28) | ×10 000 |
| `integrate` of a rational function, with `log` and `atan` terms (D36a, D39) | ×44–50 |
| `solve` of a linear system written as equations, 2 to 6 unknowns | ×7–9 |
| `phi`, `sigma` | ×13; ×30–40 with FLINT |

**Number theory SymPy lacks.** Elliptic curves, number fields and their class groups, finite
fields `GF(q)`, Dirichlet series and Euler products, `series_reverse`, `hadamard_product` and
`series_laplace`, and about a thousand PARI functions as `pari.<name>`.

**A language, not only a library.** `x^2` is a power, integers are exact (`1/3` is one third),
`sym x` declares a symbol, and results print as mathematics (`x^2 + 1`, not `x**2 + 1`), in
`.er2` programs, the REPL, Jupyter and Quarto, with all of Python still there.

**Lighter.** `pip install er2` brings cypari2 (13 MB) and not SymPy (45 MB); a program with
symbols starts in about 0.1 s, where importing SymPy takes about 0.3 s more.

**Canonical forms and stronger answers.** Rational functions are always in lowest terms, power
series multiply at once, and identities are decided as values are built (`sin(x)^2 + cos(x)^2`
is `1`, where SymPy needs `simplify` or `trigsimp`). `isprime` and `factor` *prove* primality
(PARI's APRCL), where SymPy runs BPSW; `nroots` gives a repeated root exactly, where SymPy's
drifts (`-3.00000000000002`) or does not converge. Where SymPy is wrong, ER2 does not copy it:
SymPy's elliptic-curve `torsion_points` misses torsion points and lists points of infinite order
on curves in general Weierstrass form; ER2's uses PARI's `elltors` (D29).

### Disadvantages

**Far less of its own.** General integration, `simplify` (beyond rational functions),
differential equations, `solve` with radicals beyond square roots, assumptions, general limits, symbolic matrices, code generation and plotting are
SymPy's: ER2 hands them to SymPy, so they need `er2[sympy]` and run at SymPy's speed (calculus
rows ×0.9–1.0) plus a conversion. Anything SymPy cannot do, ER2 cannot do either, and
`import sympy` gives the rest of SymPy unchanged.

**More types to know.** `RationalFunction`, `FactoredForm`, `PartialFractions`, `PowerSeries`,
`Real`, ER2's `Matrix` and `ElementaryFunction` print like SymPy and convert with `sympify`, but
are not SymPy objects; SymPy methods they do not define run on the SymPy form, with an
`ER2PerformanceWarning`.

**A few documented differences.** Series arithmetic is eager where SymPy waits for `expand`;
`expand` of a quotient of series gives a series where SymPy does not answer (D21); `integrate` of
an elementary value may differ from SymPy's antiderivative by a constant (D27f); and `isprime`
of a large prime is slower, because it proves (about 2 ms at 31 digits against SymPy's 0.1 ms).

**A preparsing step, a smaller project.** The syntax needs `.er2` files, `%load_ext er2` or the
`er2` kernel (from plain Python, ER2's functions work, its syntax does not). ER2 is 0.x with one
maintainer; SymPy has many years of use, a large community and its documentation. And ER2 runs on
Linux and macOS only, where SymPy runs everywhere Python does.

## SageMath

SageMath is ER2's model (ARCHITECTURE §1.1): its preparser introduced `^` as power, `^^` as XOR,
exact integer literals and the `5r` raw literal, and ER2 follows those conventions. SageMath is
far larger: it bundles PARI, GAP, Maxima, FLINT, Singular and many other systems, has its own
types for rings, fields, groups and much more, and covers areas ER2 does not touch (group theory,
algebraic geometry, combinatorics, coding theory, elliptic curves beyond what PARI exposes).

ER2 is the small end of that idea: two backends, a `pip` install, and a language whose whole
difference from Python is one table, so that a Python programmer can learn it in an afternoon
(ARCHITECTURE §1.4). If a problem needs what only SageMath bundles, SageMath is the tool.

## PARI/GP

PARI is ER2's engine for number theory, polynomials, power series and linear algebra, called
through cypari2; GP, PARI's own language, is not involved. ER2 runs PARI's algorithms, so on the
mathematics itself the two give the same answers: what ER2 adds is around them, and what it
costs is the conversion between PARI and Python values.

### Advantages

**Python instead of GP.** One language for the mathematics and the rest of the program: every
Python library (NumPy, pandas, Matplotlib, SciPy) takes ER2 values, and Jupyter, Quarto and
`latex()` turn results into documents (GP's output is text).

**Symbolic algebra in the same program.** GP has polynomials and series but no general CAS; ER2
adds SymPy's calculus and simplification, and its own canonical elementary functions
(`sin(x)^2` is `1/2 - cos(2*x)/2`, integrated termwise) on top of PARI.

**Python's names and output.** ER2 functions follow PEP 8 and mathematical habit (`phi` for
`eulerphi`, `mu` for `moebius`, `dedekind_psi`, D5, D8), results print as mathematics (`x^2 + 1`,
`2^3 * 3^2 * 5`) and every PARI function is still reachable by its own name as `pari.<name>`.
The user's GP functions load too: a `.gp` file in `~/.config/er2/gp/` is `pari.<its name>`.

**The engine chosen per call.** Where SymPy is the faster or the only engine, ER2 uses it, with
the same answer; a GP user writes that choice by hand, or cannot make it.

**Installed with `pip`.** The cypari2 wheel bundles PARI; nothing to compile.

### Disadvantages

**The price of converting.** Every call writes its arguments for PARI and reads the result back
as ER2 values. Measured against cypari2 itself:

| Operation | ER2 against PARI |
| --- | --- |
| `isprime(2^127 - 1)`, proven | ×1.02 |
| `factor(n)`, a semiprime near 10^18 | ×1.10; with FLINT ×0.32, three times faster |
| `phi(n)`, `sigma(n)`, n near 1.2·10^8 | ×2.3 (6.7 µs against 2.9 µs); with FLINT ×0.84–0.97 |
| `det`, `kernel`, `hermite_form`, `smith_form` at 20x20 over Z | ×1.6–2.6 |
| the same at 10x10 | ×2.5–8 |
| `factor` mod 7, degree 12 / 48 | ×8 / ×1.9 |

On large inputs PARI's time dominates and the ratio tends to 1; on many small calls GP alone is
the faster tool.

**Not every PARI type comes back.** Integers, rationals, reals, complex numbers, `Mod`,
polynomials and rational functions, series, vectors and matrices, finite field elements and
quadratic forms convert; others (`t_PADIC`, closures) raise an error naming `pari.raw`, which
returns cypari2's raw object.

**Less of GP's environment.** GP's online help (`?factor`), its debugger, `parfor` and the other
parallel loops, and its decades of scripts and packages stay on the GP side; ER2 reaches PARI's
functions, not GP's environment. GP also runs on Windows; ER2 does not yet (cypari2 has no
Windows build; WSL works).

## What ER2 does not do

- **New algorithms.** ER2 has none of its own: it chooses between SymPy and PARI and converts.
- **Numerical computing.** Floats behave as in Python; for arrays and numerical methods, import
  NumPy and SciPy (ER2 values work with them, LANGUAGE.md §5.4).
- **Windows**, natively: cypari2 has no Windows build yet (WSL works).
- **A frozen language.** ER2 is 0.x: the syntax and the public API are fixed only at 1.0
  ([STABILITY.md](STABILITY.md)).
