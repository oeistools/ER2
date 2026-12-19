# Changelog

All notable changes to ER2 are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/). [PLAN.md](PLAN.md) has the full detail of
each milestone, and [docs/decisions/](docs/decisions/README.md) has the design decisions (D1–D42).

## Versioning policy

ER2 follows [Semantic Versioning](https://semver.org/) with the usual rule for 0.x releases:

| Version | Meaning |
|---------|---------|
| **0.x** (now) | Early development. A minor release (0.4 → 0.5) may change the public API. Each such change is listed here under **Changed** or **Removed**. |
| **0.x.y** | Additions and fixes only: no intended breaking change. |
| **1.0** | The language is stable (PLAN.md, M8): the syntax and the public API freeze, and change afterwards only through the deprecation policy. The normative specification is [docs/LANGUAGE.md](docs/LANGUAGE.md), shipped in 0.7. |

What is stable already, and what is not:

- **Stable:** the ER2 syntax in the §3 table of [docs/LANGUAGE.md](docs/LANGUAGE.md) (`^`, `^^`,
  exact integer literals, `sym`, `5r`). Any change to it requires updating that table and a
  changelog entry.
  Python compatibility (all Python syntax, any library through `import`) is a hard requirement.
- **Stable in intent, may still change before 1.0:** the curated prelude (`factor`, `phi`,
  `isprime`, `Mod`, …), `latex()` and `show()`, and the `er2` command.
- **Experimental:** `pari.<name>` (it follows PARI's own API and the PARI table), the `oeis`
  module, and the printed form of results (`repr`, LaTeX), which may improve between releases.

## [Unreleased]

### Added

- `isregularprime(p)` in the prelude (D44): PARI 2.19's `primeisregular`,
  returning `True` or `False` like `isprime`. Irregular primes are OEIS
  A000928.

### Changed

- The two modules that had grown past about 300 lines are split again,
  with no change to the imports: the FLINT predicates go from
  `dispatch/_predicates_matrix.py` to `_predicates_flint.py`, and the
  matrix conversions from `pari_backend/_input.py` to `_input_matrix.py`.
- REUSE 3.3: SPDX headers (MIT; MathOpenTools as organization, Enrique
  Pérez Herrero as copyright holder) in every file that takes comments,
  `REUSE.toml` for the rest (the OEIS b-files of the tests under
  CC BY-SA 4.0) and the licence texts in `LICENSES/`; `make lint` and CI
  run `reuse lint`.
- The GitHub organization is now MathOpenTools (was oeistools): links, install
  commands and the documentation site (`mathopentools.github.io`) use the new
  name. Old GitHub links redirect; old documentation links do not.
- `collect` of a rational function by one variable is 2-3x faster again: the
  coefficients in the other variables go straight to SymPy instead of through
  a `RationalFunction` (a regression since 0.10.0's D34 step 4).
- `hermite_form` of an ER2 `Matrix` over Z runs in FLINT when it is
  installed (×2–3), giving the same matrix as PARI's `mathnf`.

### Removed

- `pari.bitset`, `pari.bitclear` and `pari.bitflip` (D44): in GP they change
  `x` in place, which an ER2 integer cannot do, so they returned `None`. Use
  `x | (1 << n)`, `x & ~(1 << n)` and `x ^ (1 << n)`.

- Python 3.12, and with it PARI 2.17 (D43): ER2 needs Python 3.13 or later
  and `cypari2>=2.2.9`, which bundles PARI 2.19. ER2 0.11 stays installable
  on Python 3.12. `pari.<name>` no longer checks for an older PARI.

## [0.11.0] — 2026-12-08

PARI 2.19 on Python 3.13 and later, with its 34 new functions as
`pari.<name>` (D42); `integrate` of rational functions with irrational
quadratic factors without SymPy (D41); faster dispatch of the calls that
FLINT answers. The language and the public API do not change. The
repository's documents and tests are reorganized: the decisions are one
file each in `docs/decisions/`, and the finished milestones are in
`docs/HISTORY.md`.

### Added

- PARI 2.19, which cypari2 2.2.6 and later bundle (they need Python 3.13):
  the PARI table (`er2/data/pari_functions.csv`, `docs/PARI_FUNCTIONS.md`)
  is generated from it, with its new help sections and 34 new functions
  as `pari.<name>` (`elljacobi`, `hyperellisisom`, `primeisregular`,
  `thetanull`…). On Python 3.12, where cypari2 stays at 2.2.4 with PARI
  2.17, those raise an `AttributeError` that says they need PARI 2.19.
  The whole test suite passes with both. `tools/sync_pari_functions.py`
  knows both versions' help sections (D42).

- `integrate` of a rational function whose denominator has a quadratic
  factor with real irrational roots runs on PARI too (D41):
  `integrate(1/(x^2 - 2), x)` is `sqrt(2)*log(x - sqrt(2))/4 -
  sqrt(2)*log(x + sqrt(2))/4`, without SymPy, SymPy's antiderivative up
  to a constant. Only factors of degree 3 or more still need SymPy.

### Changed

- A call that FLINT answers costs less to dispatch: the predicates and
  the FLINT wrappers find `er2.backends.flint_backend` in `sys.modules`
  instead of running an `import` statement on every call, and `diff`'s
  check for a `LogarithmicFunction` runs only for `diff`. `phi(n)` with
  n near 1.2·10^8 goes from 3.5 to 2.6 µs (FLINT itself takes 0.6).
- `docs/README.md` sorts the documents by how far they bind (rules,
  reference, guides, accepted proposals, studies and plans);
  `tools/README.md` says what each script writes or measures and who
  runs it; `docs/ECOSYSTEM.md` lists the related projects (ER2-ENGINE,
  ER2-VSCODE, oeis-tools, PARI-GP-ENGINE), what each needs from the
  others and which versions go together; `docs/BACKENDS.md` gathers the backend contract (LANGUAGE.md
  §7 with where each rule lives in the code and which test holds it,
  and the steps to add an implementation); `SECURITY.md` says how to report a vulnerability privately
  and what ER2 trusts (the user's GP files, `pari.raw`).
- `benchmarks/run.py` times number theory on plain `int`s, as an ER2
  program has them since D22, instead of the deprecated `Integer` class,
  which takes a slower path (`phi` 8.2 against 2.7 µs); its header says
  whether python-flint was installed. `docs/COMPARISON.md` gives the
  figures for PARI alone and with FLINT.
- ARCHITECTURE.md §3.7 describes the backends as they are in 0.10: SymPy
  optional, FLINT, and the PARI modules for ER2's symbolic values.
- The repository's documents and tests are reorganized; nothing in the
  package changes. The design decisions D1–D42, which were §6 of
  ARCHITECTURE.md, are one file each in `docs/decisions/`, with an
  index. PLAN.md keeps what is ahead (M8, the open backlogs, 2.0, the
  risks); the finished milestones M0–M7, the backlogs that are done and
  the decision schedule moved to `docs/HISTORY.md`, unedited. The 49
  test modules at the top of `tests/` moved into folders by component:
  `runtime/`, `dispatch/`, `language/`, `docs/`, `properties/` and
  `release/`, next to the ones that were already there.

### Fixed

- The performance warning of a `LogarithmicFunction` named
  `RationalFunction`.
- `examples/algebra.qmd` said that a symbolic matrix goes to SymPy; it is
  ER2's `Matrix`, over rational functions, computed by PARI.

## [0.10.0] — 2026-12-06

Upgrading from 0.9: [docs/UPGRADING.md](docs/UPGRADING.md). New documentation: the API
reference generated from the docstrings ([docs/API.md](docs/API.md), `make sync-api`) and a
guide to ER2's values and types ([docs/TYPES.md](docs/TYPES.md)), both on the site.

SymPy becomes optional (D34): `pip install er2` brings PARI only, and ER2 has its own types for
what PARI returns (`Matrix`, `Real`, `PowerSeries`, `FactoredForm`, `PartialFractions`, and `I`
and `sqrt` as exact quadratic numbers). With SymPy installed, each call takes the faster engine
(LANGUAGE.md §7 R7, `docs/ROUTES.md`); `series`, `limit`, `apart`, `generating_function` and
`integrate` of rational functions moved to PARI (D35, D36).

### Added

- `examples/basics/`: five programs for everyday mathematics that print the same with PARI
  alone, with FLINT, with SymPy or with both; `tests/examples/test_engines.py` runs each in the
  four installations. Get started explains that a program never chooses an engine.
- `charpoly(A)` and `minpoly(A)` without a variable, and `solve` of a polynomial with rational
  roots, need no SymPy: the default `x` is ER2's, and the roots of `solve` are ER2 numbers
  (irrational ones are exact quadratic numbers, ordered as SymPy orders them).
- An optional engine, FLINT (D37b): with `pip install "er2[flint]"` (python-flint), these
  run on FLINT with PARI's answers, end to end: `det` (×4), `rank` (×2–4.4), `charpoly`
  (×1.9–7.4), `smith_form` (×2.6–4.2) of an ER2 matrix over Z; `minpoly` (×4–250), `kernel`
  (×11–46) and `rref` (×16–23) over Q; `factor` of an ER2 polynomial over Q (×3–9.5) and modulo
  a prime (×2.9–4.6), `gcd` (×2–2.8), `resultant` and `discriminant` (×1.7–2.8) over Z; and
  `isprime`, a proof at every size, where it is faster than PARI's: below 2^80 (×50–120 from
  2^64, ×2 over a range) and from 2^360 (×1.3–2, ECPP); in between they tie and PARI keeps it; `factor(n)`, `phi`, `sigma`,
  `mu`, `numdiv`, `omega`, `bigomega` and `issquarefree` of 1 <= n < 2^64, where FLINT's
  factorization is certain (×2–4.5 on numbers near 10^18, more for `mu`; the functions from
  10^6, where FLINT is clearly faster: at equal speed ER2 prefers PARI, the more mature engine); the product of two
  matrices over Q (×3) and `solve(A, b)` over Q (×4.6, a singular matrix still raising PARI's
  error). Without it nothing changes.
  `er2 --trace-backend` names it. The README and Get started show the engines in a diagram.
  A program called `flint.er2` beside the one that runs does not break it: ER2 then
  runs on PARI.
- The arithmetic functions of the prelude accept a `range` (D37a): `phi(range(1, 10001))` is
  the list of values, computed in one GP call, ×6–7 faster than a loop; extra arguments too
  (`sigma(range(1, 100), 2)`).
- `ER2_NO_USER_GP=1` in the environment runs without the user's `.gp` files (D37c).
- `I` and `sqrt` are ER2's own (D36b, D36c); a `QuadraticNumber` hashes as its SymPy form,
  importing SymPy when it is installed, so its hash never changes once SymPy loads: `sqrt` of a rational number is
  exact (`sqrt(8)` is `2*sqrt(2)`, `sqrt(-2)` is `sqrt(2)*I`) and `I` is
  the Gaussian unit, both `QuadraticNumber` values `a + b*sqrt(d)` that
  add, multiply, divide, compare and print as SymPy's, ×20–50 faster
  (`(1 + sqrt(2))^10` in a few microseconds) and without SymPy. Other
  values (`sqrt(2) + sqrt(3)`, `x + I`, `sqrt(x)`) are SymPy's, as before;
  a PARI complex number with rational parts comes back as one.
- `solve` of a linear system written as equations, `solve([x + y - 3, x - y - 1], [x, y])`, runs
  on PARI when the solution is unique (coefficients may hold other symbols): `{x: 2, y: 1}`,
  SymPy's answer in SymPy's key order, ×7–9 faster end to end and with no SymPy. A system with no
  solution or infinitely many, or not linear, still goes to SymPy.
- `oo` is ER2's own (D38): `limit(f, x, oo)` and infinite limits need no SymPy. It prints,
  typesets and compares as SymPy's `oo`, equals it, and computes `oo + 1`, `-2*oo`, `1/oo`,
  `oo^2` itself; indeterminate forms (`oo - oo`) give SymPy's `nan`. A limit with a direction,
  `limit(1/x, x, 0, "-")`, no longer needs SymPy either.
- Without SymPy, `simplify(f)` of an ER2 rational function returns it, in
  lowest terms (D40); with SymPy it is SymPy's `simplify`, as before,
  whose form may be another (`(3*x + 5)/(2*(x^2 + 1))`).
- `integrate(f, x)` of an ER2 rational function over Q whose denominator
  factors have degree ≤ 2 runs on PARI (D36a): `apart`, then `log` and
  `atan` terms and Hermite's reduction, ×5–15 faster than SymPy end to
  end. It is SymPy's antiderivative up to a constant (LANGUAGE.md §7 R3);
  without `log` or `atan` terms it is an ER2 rational function, and with
  them a `LogarithmicFunction` (D39): both need no SymPy. The new type
  prints and typesets as SymPy's expression, adds and scales exactly and
  differentiates back on PARI (×44–50 over SymPy end to end); `subs`,
  `evalf` and other operations use SymPy.
- `apart(f, x)`, the partial fraction decomposition (D35d). For a rational
  function over Q in one variable it is computed by PARI (factor the
  denominator, split it with Bézout) and returns `PartialFractions`: the
  function itself for arithmetic, printed and typeset as SymPy's `apart`,
  ×190 faster and without SymPy. Other input goes to SymPy's `apart`.
- D34, SymPy as an optional engine (`docs/SYMPY_OPTIONAL_PROPOSAL.md`), step 1. Without SymPy
  installed, what needs it now says so and how to install it: `` `pi` needs SymPy, which is not
  installed: pip install "er2[sympy]" `` (naming the prelude names the program uses, or the
  function called), instead of a bare `ModuleNotFoundError`. The extra `er2[sympy]` exists; SymPy
  stays a required dependency until the last step. CI installs the wheel without SymPy and runs
  the examples that already work without it.

- Random tests (`make fuzz` for a long run): identities on random input
  (`tests/test_fuzz_properties.py`: a factorization multiplies back, `det(A*B)`, Cayley–Hamilton,
  `rank + len(kernel)`, Smith form, `A*inverse(A)`, the arithmetic functions from the factors…,
  with the integers at the edges where the engine changes, 10^6 and 2^64), each checked equal
  with FLINT and without it; and random `.er2` programs run with PARI alone, without FLINT,
  without SymPy and with everything (`tests/test_fuzz_programs.py`), which must print the same
  or, without SymPy, stop the statement with its "needs SymPy" error.

### Changed

- **SymPy is optional** (D34 step 6): `pip install er2` installs ER2 and cypari2 only, and
  `pip install "er2[sympy]"` adds SymPy. Without it, number theory, exact arithmetic,
  polynomials, rational functions, power series, matrices and elementary functions of linear
  arguments work and give the same answers; what needs SymPy (`limit`, `simplify`, `pi`,
  `sqrt`…) says so and names the extra. With SymPy installed, ER2 takes the faster engine for
  each call (LANGUAGE.md §7 R7), audited by `benchmarks/routes.py`.
- `nroots` of an ER2 polynomial runs on PARI (D34): its real roots are ER2
  `Real` values, so a polynomial with only real roots needs no SymPy;
  complex roots are SymPy's `a + b*I`, as before. A repeated root comes out
  exact, where `sympy.nroots` gives -3.00000000000002 for -3.
- `series` at 0 of an expression built from rational functions and `exp`,
  `log`, `sqrt`, the trigonometric and hyperbolic functions and their
  inverses is computed by PARI and returns a `PowerSeries` (D35a): the
  same terms, text and LaTeX as SymPy's series, in 0.1 ms instead of
  30–370 ms. When a coefficient would not be rational (`log(x)`,
  `sqrt(2 + x)`), SymPy answers, as before.
- `limit` of an ER2 rational function at a rational point or at `oo`/`-oo`,
  and of an ER2 elementary value at 0 (`sin(x)/x`), runs on PARI from the
  Laurent expansion there (D35b): SymPy's answer and direction rules,
  0.04 ms against SymPy's 19 ms on a new input (×4 when SymPy's cache
  already holds the answer), and a finite limit needs no SymPy.
- `generating_function` of exact numbers is built in PARI and returns a
  `PowerSeries` (D35c): it prints and typesets as before, needs no SymPy
  and is ×1.5–2 faster. With symbolic terms it is SymPy's, as before.
- Less overhead over PARI: `factor(f, modulus=p)` runs in one GP call and
  orders the factors' terms only when printed (212 µs to 81 µs at degree
  12; PARI's `factormod` alone is 30 µs), `factor` over Q orders them
  lazily too, a matrix is written for PARI with `str()` in C, and an
  integer argument goes to PARI without conversion (`phi` 13.7 µs to
  12.5 µs, PARI 9.4 µs).
- `isprime` of an integer above 47 with a prime factor up to 47 answers
  False at once (one gcd in C) instead of calling PARI: composites take
  1.8–2.8 µs instead of 4.4 µs. Primes still get PARI's proof.
- `charpoly` of a matrix over Q is computed from an integer matrix: ×20 faster at 20x20, and
  faster than SymPy's.
- `factor` of a rational function runs on PARI (D34 step 2a) and returns a `FactoredForm`: it
  prints and typesets as before, and computes as its value, so `factor(2*x^2 - 2) + 2` is
  `2*x^2`. `mvp.er2` and `syntax.er2` now run without SymPy.
- `series` of a rational or elementary function around 0, and every PARI result that is a
  power series with rational coefficients (`series_reverse`, `hadamard_product`…), is a
  `PowerSeries` (D34 step 2b): it prints and typesets as SymPy's series, and its arithmetic is
  PARI's and eager, so `s*t` and `s^2` are series at once where SymPy waited for `expand`.
  `coeff`, `removeO`, `diff` and `expand` are native; other SymPy methods run on the SymPy form.
  `09_power_series.er2` runs without SymPy. `series` of a polynomial or Laurent polynomial
  now runs on PARI too, and gives the value itself, without `O`, when it is exact, as SymPy.

- A PARI real (`pari.zeta(2)`, `pari.factorial(5)`) is an ER2 `Real` (D34 step 3), not a
  SymPy `Float`: the same digits, precision, rounding, LaTeX and `==`, without loading SymPy.
  An exact zero from arithmetic is the integer `0`, as in SymPy. SymPy's other `Float`
  methods run on the SymPy form.

- A polynomial or rational function over Q that PARI returns (`charpoly`, `minpoly`, the
  generators of prime ideals, `Mod(x, x^2 + 5)`…) is an ER2 `RationalFunction` (D26), not a
  SymPy expression (D34 step 4): it prints the same and compares equal to SymPy's.
  `GF(q).modulus()`, `NumberField(f).polynomial` and `.variable` are ER2 values, and
  `NumberField` checks its polynomial on PARI. `factor(f, modulus=p)` of an ER2 polynomial
  runs on PARI, in SymPy's form. `08_finite_field.er2` and `10_number_field.er2` run without
  SymPy (9 of the 14 example programs).
- `Matrix` over Z, Q and rational functions is ER2's own (D34 step 5), and so is every
  matrix PARI returns (`inverse`, `kernel`, `hermite_form`, `solve`…): it prints, typesets,
  indexes, compares and fails as SymPy's `Matrix`, with SymPy's exceptions, and needs no
  SymPy. `det`, `inv`, `rank`, `nullspace`, `rref`, `trace`, `dot`, `row_join`, `hstack`… are
  native; SymPy's other methods run on the SymPy form. Other entries (`sqrt(2)`, floats) give
  SymPy's `Matrix`, as before; with one on either side, the result is SymPy's. A matrix of
  rational functions goes to PARI at any size. `07_matrix.er2` runs without SymPy (10 of the
  14 example programs). Against SymPy's `Matrix`, on random matrices up to 30x30 over Q: `str`
  ×15, building ×6, products ×2–9, `nullspace` ×2–4, `det` of rational functions ×5–10,
  `inverse` ×4–10; `inverse` and `kernel` over Q as before (PARI's time). `rref` over Q runs
  on PARI.
- `subs` of an ER2 polynomial with SymPy's symbol of the same name (no assumptions) runs on
  PARI.

### Fixed

- Without SymPy, a program that used `pari.log` or `pari.sqrt` was stopped as if it named
  SymPy's `log` or `sqrt` (D34 step 1): only global names count now.
- LaTeX of `1/x` alone in a value printed without SymPy (D32) was `\frac{1}{x^{1}}`.
- Highlighting in Quarto (`examples/er2.xml`): inside brackets (`f(3r)`, `[x^^2]`) none of ER2's
  rules applied, because Pandoc's Python definition reads brackets in contexts of its own; the
  file opens its own now. It also highlights the prelude's `oo`, `I`, `pi` and `E` as constants,
  as Python's `True` (not after a dot: `pari.pi`), the same rule as ER2-VSCODE's.
- Without SymPy, an expression that is a number needed it: `expand(1/2)`, `cancel`,
  `simplify`, `series(c, x, 0, n)`, `collect(c, x)`, `integrate(c, x)` (now `c*x`) and
  `solve(c, x)` (now `[]`), also when it cancels to one (`integrate((x + 1)/(x + 1), x)`).
  Found by the new random tests.
- Without SymPy, `solve` with irrational roots needed it to put them in SymPy's order: ER2
  computes that order itself now (`quadratic.sort_key`, the same as SymPy's on 20 000 random
  lists), so `solve(x^2 - 2, x)` is `[-sqrt(2), sqrt(2)]` with PARI alone.

### Documentation

- `docs/COMPARISON.md`: the SymPy and PARI/GP sections become advantages and disadvantages,
  with the measured figures of BENCHMARKS.md and ROUTES.md (SymPy optional, D35 routes).
- `docs/ROUTES.md` (`make routes`): how ER2 picks the faster engine, how it is measured, the
  exception for primality proofs, and the timings of 114 routes against SymPy's.
- ARCHITECTURE (dispatch table, D12), README, OVERVIEW, COMPARISON and the `algebra`, `demo`
  and `series` examples describe the D34 types (`Matrix`, `PowerSeries`, `FactoredForm`).
- README: **References**, citing PARI/GP and SymPy as their authors ask, with the BibTeX in
  `docs/references.bib`; `CITATION.cff` lists all SymPy authors.

## [0.9.2] — 2026-12-03

### Added

- `docs/QUARTO.md`, also a page of the site: the two ways to run ER2 in Quarto (the kernel with
  `{python}` cells, ER2-ENGINE with `{er2}` cells), side by side, and which ER2-ENGINE release
  was tested with which ER2. CI renders ER2-ENGINE's examples with every commit (the `engine`
  job), so a change that breaks the engine fails here.
- `er2 --check-backends FILE.er2` (D33b): runs the program as usual and, for each call that ER2
  dispatches, also computes it with every other implementation that accepts the arguments (and
  an ER2 rational or trigonometric value in its SymPy form), printing to stderr each
  disagreement and a count at the end. Results agree when equal, when their difference
  simplifies to zero, or, with floating point, to the precision asked; a result with no common
  form is counted as "not compared" (D33c). Results that the public function post-processes are
  compared as it returns them (`kernel` bases, echelonized). Exit code 1 when a run that succeeded found a
  disagreement. All the examples run with none.
- `docs/DISPATCH.md` (D33a), generated by `make sync-dispatch`: for each operation, the
  implementations that can compute it, in the order they are tried, with their backend and
  when each applies. A test fails when it is stale.
- `er2 --trace-backend FILE.er2`, a debugging aid: for each call that ER2 dispatches it prints to
  stderr the backend that ran it (PARI, SymPy or ER2's own Python) and how long choosing it, the
  PARI conversions and the computation took. Routing stays out of the language (LANGUAGE.md §7
  R2), and the format of these lines may change in any release.
- The ER2 badge, `assets/er2-badge.svg` ("ER2 · mathematical Python",
  flat, in the rust colour), linked to the documentation, for the README
  of ER2 and of the projects that use it (`assets/README.md` has the
  Markdown to copy), also as `assets/er2-badge.png` for READMEs that refuse SVG. It replaces
  the documentation badge here.

### Changed

- `factor` and `gcd` of polynomials modulo a prime spend half as long converting: a degree-12
  polynomial is factored mod 7 in about half the time.
- `dedekind_psi`, `piltz_tau`, `unitary_sigma` and `jordan_totient` make one PARI call instead
  of looping over the factorization in Python: two to four times faster for small `n`.
- `kernel` of a rational matrix asks PARI for the echelonized basis instead of echelonizing it
  in Python: a 20x20 matrix of rank 10 takes 2.0 ms instead of 5.2 ms. The basis is the same.
- Choosing the backend for a matrix of rational functions no longer asks SymPy about entries
  that are plain numbers or symbols: `det` of a 10x10 matrix with one symbol takes 40 us to
  dispatch instead of 575 us (30x30: 0.3 ms, was 5.1 ms).
- A matrix over Q reaches PARI as one GP text (`[1/2, 2/3; ...]`, numbers checked to be `int`
  first, as for integer matrices, D23) instead of one PARI division per entry: 127 us for
  10x10, was 151 us.
- The two largest modules are now packages, split by area: `er2/backends/pari_backend/` (10
  modules) and `er2/dispatch/` (8). Each re-exports every name it had, so no import changes.
  The benchmarks before and after agree (geometric mean of the changes ×1.01, within noise).
- A program of plain numbers no longer starts PARI: the predefined symbols `_x`, `_y`… are
  made only when the program names them (or uses `eval`, `exec`…). `er2` on such a program
  starts in 63 ms instead of 98 ms, under three times Python's own start.
- The PARI backend reads only the four short columns of its name table at import; a row's
  note and summary are parsed when a docstring or a GP closure needs them. A program that
  calls PARI (`phi`, `factor`) starts in 87 ms instead of 95 ms; `pathlib` is no longer
  imported at startup, only to show an error.

### Fixed

- On Python 3.12 and 3.13 every program loaded `pathlib` at startup (about 3 ms), through
  `importlib.abc`; the hook that notices `import sympy` no longer needs it. This was the one test
  that failed in CI on those versions.
- `er2 --trace-backend` named the PARI route for matrices and systems of rational functions
  (`det`, `solve`) "ER2"; it now names `PARI` and the `er2.backends.pari_rational` function.

## [0.9.1] — 2026-12-01

### Added

- `er2.config.display_math` (`ER2_DISPLAY_MATH=0` to turn it off): Jupyter and Quarto show a
  `RationalFunction` or `ElementaryFunction` value as display math (`$$...$$`), as they show a
  SymPy expression, or, when off, as inline math like ER2's other objects. On by default, so a
  polynomial looks as it did before 0.9, when it was a SymPy expression. `latex(f)` is not
  affected.

### Changed

- The documentation says that ER2 is not thread-safe (`docs/STABILITY.md`, N9) and that a `.gp`
  file of the user's GP functions runs as PARI code, so it must be trusted (README).
- ER2 needs cypari2 2.2.3 or later (it said 2.2). Older cypari2 releases bundle PARI 2.15, with
  which some results come out with the opposite sign and some PARI functions are missing; CI now
  tests the lowest versions `pyproject.toml` allows.
- The README shows five badges (PyPI, CI, Python, licence, documentation) instead of thirteen:
  no badges for the project name, the release and Pages workflows, the technologies or the
  development tools, which the text already explains.
- A `RationalFunction` (a polynomial or a fraction of two) is printed, and its LaTeX written,
  from its PARI object instead of its SymPy form (D32, phases 1 and 2): a program with symbols
  that only prints such values no longer loads SymPy, so `sym x; print((x + 1)^5)` takes about
  0.09 s instead of 0.62 s. The output is SymPy's, character for character, `cancel`'s
  normalization included (compared on 20000 random polynomials and 15000 fractions). The LaTeX
  of names SymPy translates (`alpha`, `x1`) still goes through SymPy.
- `ElementaryFunction` values (`sin`, `cos`, `exp`… of linear arguments) are printed without
  SymPy too (D32, phase 3), through a small model of SymPy's expressions
  (`er2/backends/sympy_like.py`: its sort keys, term and factor order and printers), equal to
  SymPy's output on 1800 random values. And a program that uses ER2's own `sin`, `exp`… or
  the symbols `_x`… no longer loads SymPy for them when it starts: `sym x; print(sin(x)^2)`
  takes about 0.10 s instead of 0.66 s.
- Benchmark tables print a ratio under 0.1 with two significant figures (`×0.00054`), not
  `×0.00`, so the rows where PARI is thousands of times faster than SymPy keep their value
  (`docs/BENCHMARKS.md` from the next run, `docs/PERFORMANCE.md` now).

### Fixed

- An integer or rational to a non-integer rational power (`7^(1/2)`, `8^(2/3)`) ran into an
  infinite recursion (`RecursionError`) instead of giving the float Python gives (LANGUAGE.md §3.7
  R3): `Rational.__rpow__` handed itself back to `Fraction`, which, the exponent being a subclass,
  called it again. Found rendering ER2-ENGINE examples.

- The warning "'^' is a power in ER2; use '^^' for XOR" (LANGUAGE.md §2.4 R4) looked for `&`, `|`,
  `<<`, `>>`, `~` and hex or binary literals in the text of the line, so a `"|"` inside a string
  raised it (`print(x^2, "|", y)`). It now looks at the tokens: strings and comments never count.

### Documentation

- The README shows what 0.9 added (the symbolic core, elliptic curves, `interpolate`,
  `summation`, `nroots`, `factor(…, extension=…)`, the arithmetic functions, `@multiplicative`)
  and the user's GP directory; the start page of the site points to it.
- [ER2-ENGINE](https://github.com/MathOpenTools/ER2-ENGINE), the Quarto engine extension that runs
  `` ```{er2} `` cells, is cited in the README, on the site and in LANGUAGE.md §10 R2 as the one
  exception to `` ```{python} `` cells (D31).
- `docs/PERFORMANCE_ROADMAP.md` records what 0.9 gained and the open item it showed: printing a
  symbolic value still loads SymPy (0.62 s instead of 0.11 s for `print(x^2 + 1)`). The README
  says 0.9.0 is on PyPI.

## [0.9.0] — 2026-11-29

**The symbolic core on PARI** (D25–D30). Values built from symbols — rational functions, and
`sin`, `cos`, `exp`… of linear arguments — live in PARI in canonical form, so identities are
decided as they are built and their algebra and calculus run 10 to 16 000 times faster than
SymPy end to end, with SymPy's answers (or, for elementary functions, the same values). New:
`interpolate`, `summation`, `nroots`, `factor(f, extension=…)` on PARI; elliptic curves over Q
and F_p; arithmetic functions PARI lacks and the user's own GP functions. Prepares 1.0 too
(decided 2026-11-27, PLAN.md M8 task 3): what 1.0 would freeze was reviewed, and two things that
changed meaning with D22 are deprecated instead of frozen.

### Changed

- **`exp` and the hyperbolic functions of linear arguments are computed by PARI too** (D28,
  [docs/EXP_PROPOSAL.md](docs/EXP_PROPOSAL.md), decided 2026-11-29), in one type with the
  trigonometric values: `ElementaryFunction`, the new name of `TrigFunction` (unreleased), so
  `exp(-x)*sin(x)` is one value. `cosh(x)^2 - sinh(x)^2` is `1` when built, values print in
  exponentials (`cosh(x)` is `exp(x)/2 + exp(-x)/2`), and `diff`, `integrate` (polynomials times
  exponentials times sines, up to a constant), `series` and `.subs` run on PARI. `sinh`, `cosh`,
  `tanh`, `coth`, `sech`, `csch` join the prelude. The switch is now `er2.config.elementary_core`
  (`ER2_ELEMENTARY_CORE=0`); `exp(x + 1)` and `exp(x^2)` stay SymPy (LANGUAGE.md §6.2 R6). End to
  end against SymPy: deciding `cosh^2 - sinh^2 = 1` ×250 (`simplify`), integrating
  `x^k e^(-x) sin x` ×16 000 (docs/BENCHMARKS.md).

- **`sin`, `cos` and `tan` of linear arguments are computed by PARI, in normal form** (D27 step 3,
  decided 2026-11-29). `sin(x)^2` now *is* `1/2 - cos(2*x)/2` and prints so, and identities are
  decided when built (`sin(x)^2 + cos(x)^2` is `1`); LANGUAGE.md §6.2 R6. What programs may
  notice: these values are `ElementaryFunction` objects, not `sympy.Expr` (they compare equal in value
  and every SymPy function accepts them); they print linearized; and `integrate` may give an
  antiderivative that differs from SymPy's by a constant (D27f, §7 R3). `ER2_ELEMENTARY_CORE=0` (or
  `er2.config.elementary_core = False`) restores SymPy's `sin`, `cos`, `tan`. Speed, end to end against
  SymPy: deciding an identity ×900 against `trigsimp`, `integrate` ×2800, `diff` ×180, `series`
  ×27 (docs/BENCHMARKS.md).
- **`sym x` gives an ER2 `Symbol`, and rational expressions are computed by PARI in canonical
  form** (D26 step 3, decided 2026-11-29). `(t + u)^2` now *is* `t^2 + 2*t*u + u^2` and prints
  so; `factor` gives `(t + u)^2` (LANGUAGE.md §6.2 R5). What programs may notice:
  `isinstance(v, sympy.Symbol)` and `isinstance(v, sympy.Expr)` are False for these values (they
  compare equal to SymPy's and every SymPy function accepts them); SymPy methods that
  `RationalFunction` does not define still work, on the SymPy form, with a one-time
  `ER2PerformanceWarning`; and a printed value is its expanded form. `ER2_RATIONAL_CORE=0` (or
  `er2.config.rational_core = False`) restores SymPy symbols. Speed, end to end against SymPy:
  `f + g` of rational functions ×2000, `gcd` ×200, `factor` ×40, `det` of a 4×4 polynomial
  matrix ×80 (docs/BENCHMARKS.md).

### Added

- **Arithmetic functions PARI lacks** (D30): `piltz_tau(n, k)` for any integer `k` (`tau_k`, the
  ordered `k`-factorizations; "frozen" Piltz functions for `k <= 0`, `tau_-1 = mu`),
  `dedekind_psi(n, k)` (the generalized `psi_k = J_2k / J_k`; `k = 1` as before), `liouville`,
  `carmichael` and `unitary_sigma`, from PARI's factorization and checked against the OEIS.
  `@multiplicative` makes an arithmetic function from its value at `p^e`;
  `dirichlet_convolution` and `moebius_transform` combine them. (Added to these notes after the
  release: they were in 0.9.0 but missing here.)
- **The user's own GP functions** (D30): every `*.gp` in `~/.config/er2/gp/` and in the directories
  of `ER2_GP_PATH` is read when PARI starts, and its functions are `pari.<name>` with ER2's
  conversions. A file PARI cannot read gives a warning naming it.

- **`EllipticCurve`** in the prelude, over Q, on PARI's `ellinit` (D29,
  [docs/ELLIPTIC_PROPOSAL.md](docs/ELLIPTIC_PROPOSAL.md), step 1): `EllipticCurve([a1, a2, a3, a4,
  a6])` or `EllipticCurve(a4, a6)`, printed as its equation; discriminant, j-invariant,
  conductor, minimal model, torsion points, `rank()` (only when proven; otherwise `ValueError`
  with the bounds), `rank_bounds()`, `analytic_rank()`; points `E(x, y)` and `E.zero` with `+`,
  `-`, `n*P`, `order()` and `height()`. It holds plain data (the a-invariants). Discriminant,
  j-invariant and torsion points are SymPy's answers, except that **SymPy's `torsion_points` is
  wrong for curves in general Weierstrass form** (points of infinite order listed, torsion points
  missed; [sympy#31417](https://github.com/sympy/sympy/issues/31417)); ER2 gives the correct ones
  (ELLIPTIC_PROPOSAL.md §5). Over F_p (step 2):
  `EllipticCurve(a4, a6, modulus=p)` with `order()` (the order of the group, `#E(F_p)`; SymPy's
  `order` counts the affine points only, one fewer), `group_structure()`, `points()` and the group
  law; over Q, `reduce(p)`, `ap(p)`, `count_points(p)` and `lseries(s)`.

- **`nroots`** in the prelude, as SymPy's. A univariate polynomial over Q goes to PARI's
  `polroots`, computed with 40 extra digits and rounded to nearest: the same values as SymPy,
  digit for digit, in the same order (ARCHITECTURE §3.4, `tools/rounding_check.py`), ×10–14 end
  to end for degree 29. With repeated roots, where SymPy raises `NoConvergence`, ER2 answers.

- **`factor(f, extension=alpha)` on PARI** (`nffactor`) for a univariate polynomial over Q and one
  algebraic `alpha` (`sqrt(2)`, `I`, `cbrt(3)`, `sqrt(2) + sqrt(3)`…), written exactly as SymPy
  writes it (random comparison tests): ×12–18 end to end from degree 7 to 27. Several
  generators and other options stay with SymPy.

- **`interpolate` and `summation`** in the prelude, as SymPy's. With rational points and with a
  polynomial summand they run on PARI (`polinterpolate`, `sumformal`) with SymPy's answer, which
  is unique: the polynomial through 20 points ×940, `summation(k^12, (k, 1, n))` ×550 end to end.
  Anything else (symbolic points, `1/k`) goes to SymPy.

- **Trigonometric expressions in PARI** (D27,
  [docs/TRIG_PROPOSAL.md](docs/TRIG_PROPOSAL.md), step 1). With `er2.config.elementary_core = True` (or
  `ER2_ELEMENTARY_CORE=1`), `sin`, `cos` and `tan` of an argument linear in the symbols, with rational
  coefficients, give `ElementaryFunction` values: rational functions in `e^(ix)` over Q(i), held by PARI
  through Euler's formula and always in canonical form. Identities are decided as the value is
  built (`sin(x)^2 + cos(x)^2` is `1`, ×770 against `trigsimp` end to end), and values print
  linearized (`sin(x)^2` is `1/2 - cos(2*x)/2`; `sin(x)^5*cos(x)^4` in sines of multiples of `x`,
  which `fu` does not reach). `sin(x + 1)`, `sin(x^2)` and anything else stay SymPy. Step 2:
  `diff` (×120), `integrate` of trigonometric polynomials times polynomials (×540; the
  antiderivative may differ from SymPy's by a constant, D27f), `series` around 0 (×27), `.subs`
  by 0 or by linear combinations of symbols (×20) run on PARI; `expand`, `simplify`, `cancel` and
  `.trigsimp` return the value, already in normal form.
- **`cot`, `sec`, `csc` in the prelude**, computed by PARI like `sin`, `cos`, `tan` (D27):
  `1 + cot(x)^2 - csc(x)^2` is `0` when built. **`asin`, `acos`, `atan`, `acot`, `asec`, `acsc`**
  too, as SymPy gives them: they are not rational in `e^(ix)`, so PARI has nothing to add.

- **Experimental, off by default: rational functions computed by PARI** (D25, D26,
  [docs/EXPRESSIONS_PROPOSAL.md](docs/EXPRESSIONS_PROPOSAL.md), step 1). With
  `er2.config.rational_core = True` (or `ER2_RATIONAL_CORE=1`), `sym x` gives an ER2 `Symbol`, and
  values built with `+ - * /` and integer powers are `RationalFunction` objects held by PARI, in
  canonical form (`(x + 1)^2` prints `x^2 + 2*x + 1`). `sin(x)`, floats and non-integer powers turn
  them into SymPy expressions; SymPy methods fall back to the SymPy form with an
  `ER2PerformanceWarning`. Kept PARI objects are copied to PARI's stack before PARI takes them
apart, so every route still works after `pari.set_stack` (found with D27). Step 2a: `expand`, `cancel`, `diff`, `gcd`, `lcm`, `resultant`,
  `discriminant` and `factor` of these values run on PARI, with SymPy's results (random
  comparison tests): from ×2.5 (`factor`) to ×80 (`resultant`) end to end; every other function
  gets their SymPy form. Step 2b: `collect` (×10), `series` around 0 (×240 at `n = 20`), the
  methods `.subs`, `.diff`, `.expand`, `.coeff` (×5), `.as_numer_denom` (×5) and
  `.free_symbols`, and `det` of square matrices of rational functions from 4×4 up (×50 at 4×4,
  ×400 at 6×6; below that SymPy is faster) run on PARI with SymPy's results. `Mod` and every
  PARI-backed function take these values without converting them to SymPy. `solve(f, x)` of a
  rational function in one variable runs on PARI when every irreducible factor has degree 1 or 2
  (×80–90), with SymPy's list: the same roots, in the same order, with ER2 numbers.
  `solve(A, b)` of a square system whose entries are rational functions runs on PARI from 2×2
  (×20 at 2×2; a 4×4 system in two variables takes 0.2 s against SymPy's 147 s), with every entry
  of the solution in lowest terms.

### Deprecated

- **`5r`**: since D22 every integer is an `int`, so the raw literal changes nothing. It now warns (`FutureWarning` at its line: write `5`), and 1.0 removes it (LANGUAGE.md §3.4 R4).
- **`Integer` in the prelude**: a program that uses it without importing it gets a `FutureWarning`; 1.0 removes it from the prelude, and `from er2 import Integer` keeps working (LANGUAGE.md §5.1 R4, R5).

### Changed

- `docs/STABILITY.md` names the stable Python API (S8): the top-level `er2` and the classes of `er2.runtime`; `er2.prelude`, `er2.session` and the other modules stay internal, even where they have type hints. Deprecations warn with `FutureWarning`, which Python shows, rather than `DeprecationWarning`, which it hides outside `__main__`.
- `phi`, `mu` and `bigomega` are final names (they were marked *draft* in the PARI table).
- The test suite turns `FutureWarning` into an error, so a test that uses a deprecated feature has to say so.

### Added

- The classes of `er2.runtime` are annotated too (`Mod`, `Factorization`, `GF` and its elements, `NumberField`, `PrimeIdeal`, `Qfb`, `DirichletSeries`), and the README has a badge with the latest GitHub release beside PyPI's.

## [0.8.0] — 2026-11-27

Speed and usability, measured against Python, SymPy and PARI/GP ([docs/PERFORMANCE.md](docs/PERFORMANCE.md)). **Breaking:** integers are plain `int` (D22), so `type(5)` is `int`; everything else is compatible.

### Changed

- **Integers are plain Python `int` and run at Python's speed (D22).** `/` and `**` are made
  exact when ER2 code is compiled (`1/3` is still `1/3`, `2^-1` is `1/2`), instead of every
  literal being an `Integer`: a numeric loop goes from 13.8 times Python's time to the same time.
  `type(5)` is now `int`; `/` is exact also on integers that came from Python (`len(x)/2` is
  `3/2`); `5r` is still accepted and changes nothing; a `.py` module that receives an ER2
  integer uses Python's `/`. `Integer` is still available for code that builds one.
- The workflows use actions that run on Node 24 (`upload-artifact` v7, `download-artifact` v8, `configure-pages` v6, `upload-pages-artifact` v5, `deploy-pages` v5); Node 20 is no longer supported on GitHub's runners.
- PARI is loaded only when a program uses it (D24): a program with only integers, rationals or SymPy starts in about 68 ms instead of 90 (×2.7 of Python, under the ×3 target); `pari.raw` starts it on demand.
- **Polynomials reach PARI faster**: an expanded polynomial in one variable is read straight from
  its terms instead of through SymPy's `Poly` (degree 12: 221 to 84 us), which speeds up
  `factor` over Q and modulo p (degree 12 mod 7: from 20 to 14 times a bare PARI call).
- **New benchmark group**: the SymPy <-> PARI conversions alone, each against the PARI
  computation it serves.
- **Matrix results come back faster**: an integer or rational matrix from PARI is read from its
  text in one step instead of entry by entry (`hermite_form` of a 10x10 integer matrix: about
  half the time).
- **`kernel` of an invertible matrix is faster**: the empty result no longer goes through SymPy's
  general matrix constructor.
- **Integer matrix calls are faster** (`det`, `kernel`, `hermite_form`, `smith_form` over Z): the matrix
  reaches PARI in one step instead of entry by entry.
- **ER2 programs start faster**: 93 ms instead of 145 ms for a program without symbols. PARI starts
  with a smaller table of small primes (no result changes, and factoring is no slower), the
  version is read only when asked for, and the REPL's modules load only for the REPL.
- **`factor(f, modulus=p)` is about 2 times faster**: the polynomial is converted once per call
  instead of four times (degree 12: from 53 to 20 times the time of a bare PARI call).
- The site no longer loads Google Fonts.

### Added

- **Type hints** (`er2/py.typed`): what Python code imports from ER2 (`er2.preparse`, `latex`, `show`, `Rational`, `er2.prelude.namespace`, `er2.session.run_file`, ...) is annotated, so mypy and editors read it; the results of the mathematical functions are `Any`, because they depend on the arguments. CI type-checks `tests/typing/usage.py` against the built wheel with `mypy --strict`. No startup cost: `typing` is never imported at run time.
- The REPL keeps its history between sessions (`~/.local/state/er2/history`), completes names with Tab, and shows a function's help with `name?`.
- Syntax highlighting for `.er2` files in VS Code, in the sibling repository [ER2-VSCODE](https://github.com/MathOpenTools/ER2-VSCODE).
- Property-based tests (`tests/test_properties.py`, with Hypothesis as a development dependency only): factorization, `phi`, `mu`, exact division and powers, `Mod`, polynomial factorization and determinants checked on generated input.
- CI builds the wheel and runs it in a clean environment on Python 3.12, 3.13 and 3.14 on every push; the release workflow does the same on all three versions (it tested 3.12 only).
- The site's *PARI reference* can be searched: by PARI or ER2 name or by a word of the description, optionally only what ER2 exposes; `reference.html?find=eulerphi` links to a search.
- `docs/OVERVIEW.md`: ER2 in two pages for contributors (the pipeline, which module does what, where a change goes), linked from CONTRIBUTING and the README.
- `docs/COMPARISON.md` (site page *Compared*, linked from the README): ER2 against Python, SymPy, SageMath and PARI/GP, with what ER2 gives over each, what each is for, the measured costs and where ER2 stops.
- *Ten programs in ER2* (`examples/ten/`): Mersenne primes, factorization, `phi`, `mu`, algebra, calculus, a matrix, finite fields, power series and a number field, each golden-tested.
- *Get started* has a table of the same lines in Python and in ER2, with what each prints.
- Rational `**` with an integer exponent, unary `-`, `abs`, `//` and `%` take the same direct route as `+ - * /`: `**`, `-` and `abs` now run in about half the time of `fractions.Fraction`, `//` from 2.5 to 1.6 times (same results, checked on random input).
- CI runs the quick benchmarks on every push and pull request and shows the report in the job summary; a timing never fails the build.
- Startup is about 6 ms shorter: `typing` is no longer imported (explicit `singledispatch` registrations), and the PARI function table is read with `csv.reader` and its signatures without `inspect`.
- Rational `+ - * /` are faster again: `a + b` from about 1.7 to 1.2 times `fractions.Fraction`, `a * b / (a - b)` from 1.55 to 1.1 (the result is built from its two slots, the operand read inline; same results).
- The REPL and the Jupyter kernel import SymPy in the background as soon as they open, so the first symbolic command does not wait for it (about 330 ms); programs run from a file are unchanged.
- `kernel` of a rational matrix is about 40 % faster: the echelon basis is computed on fractions and the columns are read straight from PARI (same basis as before, checked against SymPy's `rref` on random input).
- **Faster rational arithmetic**: `+ - * /` between rationals and integers are about 1.7 times
  faster (same results as `fractions.Fraction`, checked on random input).
- **Performance history**: `make bench-record NOTE="…"` keeps every benchmark run in
  `benchmarks/history/` (all the times, the commit and the machine) and redraws
  `docs/PERFORMANCE.md`, one graph per section of ER2 against its reference, run after run; it
  is also the site's new *Performance* page.
- **Speed baseline for improvements**: `make bench-baseline` saves the benchmark times in
  `benchmarks/baseline.json` and `make bench-compare` measures again and shows the change of each
  one. New benchmark groups: calculus and series, and exact rationals and large integers.
- **`er2 --info`**: the versions of ER2, Python, the platform, SymPy, cypari2 and libpari in
  one place, for bug reports (the issue template asks for it). It does not load SymPy.
- **macOS is supported**, on Apple Silicon and Intel: CI now runs the whole test suite on both
  as well as on Linux, for Python 3.12–3.14, and the package declares
  `Operating System :: MacOS`.
- The release workflow can be run by hand (`gh workflow run release.yml`) as a rehearsal: it checks and builds but never publishes.
- **Releases through a trusted publisher (M8).** Pushing a tag `vX.Y.Z` starts
  `.github/workflows/release.yml`. It checks the tag against the version and that the commit
  is on `main`, runs the suite, builds, and runs the built wheel in a clean environment. It then
  waits for a maintainer to approve the upload to PyPI. No token is stored anywhere: PyPI trusts
  that workflow in that environment and nothing else. The manual route in
  [docs/RELEASING.md](docs/RELEASING.md) remains as the fallback, and `tests/test_release.py`
  checks that only the approved job can publish.

### Fixed

- `docs/PARI_FUNCTIONS.md` showed only 59 of the 126 functions of "Programming in GP": the TeX quotes in `kill`'s description opened inline code; the generator now escapes backticks.
- The site's home and *Get started* pages described integer literals as `Integer` and `5r` as the way to get a plain `int`; since D22 every integer is an `int` and only `/` and `**` are exact.
- Error messages of `er2 file.er2` and of the REPL show only the program: a syntax error has no ER2 frames (as `python file.py`); an unclosed bracket or string is reported where it opens ("'(' was never closed"); a runtime error stops at the user's last line, without ER2, SymPy or cypari2 frames; PARI argument errors use the ER2 name (`phi()`, not `eulerphi()`); `factor(f, modulus=n)` with `n` not prime says so instead of SymPy's "zero divisor".
- `%unload_ext er2` now undoes everything `%load_ext er2` did: it also removes the `.er2`
  importer and the exact `/` and `**`, so `1/2` is Python's `0.5` again.
- `inverse` and `solve_linear` report a singular matrix as `NonInvertibleMatrixError` only when
  it is one; other PARI errors (wrong dimensions, types) are a `ValueError` with PARI's message.
- The README's logo and five of its badges used relative paths, which are dead on the PyPI
  project page, since the README is the PyPI description. They are now absolute, and
  `tests/test_release.py` fails if a relative link comes back.
- `examples/er2.xml` was not well-formed XML: its header comment contained `--`, which XML
  forbids. Pandoc accepted it, so highlighting worked, but a strict XML parser rejected it,
  and so did any tool that read the file other than Pandoc. `tests/test_site.py` now parses it.
- The package declared `Operating System :: OS Independent`, but cypari2 has no Windows build,
  so ER2 cannot be installed on Windows (WSL works). The classifiers now declare Linux and
  macOS, the two platforms CI tests, and the README's Quick start has a platform table.

## [0.7.0] — 2026-09-21

The first release prepared for PyPI, and the one that makes ER2 a *specified* language rather
than an implemented one. It carries the whole of M5 (algebra), M6 (series) and M7 (the language
specification), which had accumulated unreleased since 0.4.2.

### Added
- **Packaging for PyPI (M8).** `pip install er2`, with `er2[jupyter]` and `er2[oeis]`. Keywords,
  classifiers and `Documentation`/`Changelog` URLs; the README's links are absolute, because the
  README is the PyPI description and PyPI does not resolve relative paths. The upload itself is
  run by the maintainer, following [docs/RELEASING.md](docs/RELEASING.md) — nothing in the
  repository publishes anything.
- **A stability and deprecation policy, [docs/STABILITY.md](docs/STABILITY.md) (M8).** What is
  stable — the language, the number model, the prelude names, the predefined symbols, the `er2`
  command, `.er2` imports — and what is deliberately not: `pari.<name>`, `er2.oeis`, printed
  forms, backend routing, everything private, performance. Deprecation is concrete: announce,
  warn, wait two minor releases and six months, remove only in a major. A mathematically wrong
  answer is the one exception: that is a bug, not an API. `tests/test_stability.py` pins the
  public surface, so a name cannot appear or vanish unnoticed.
- **A documentation site, [`site/`](site/) (M8)**, Quarto to GitHub Pages. Its prose pages
  *include* `docs/*.md` instead of copying them, so the site cannot drift from the repository,
  and its home page **executes ER2 on the er2 kernel while it renders** — the site that documents
  ER2 is built by ER2. `site/doc-links.lua` rewrites the included documents' relative links so
  they work both on GitHub and on the site, and `tests/test_site.py` fails if a new link is left
  unmapped. Published by `.github/workflows/pages.yml`.
- **The language specification, [docs/LANGUAGE.md](docs/LANGUAGE.md) (M7, 0.7).** One normative
  document defines ER2: what is preparsed, the two-pass translation and its error and
  line-number rules, the exhaustive table of differences from Python, precedence and
  associativity, the `Integer`/`Rational` model and where conversion stops, symbols and the
  prelude, dispatch, the three conversion boundaries, printing and LaTeX, notebooks, and what is
  stable before 1.0. Every rule carries an identifier, and Appendix B maps each one to the test
  that would fail if it changed. `tests/test_language_spec.py` pins the rules that had no test
  of their own — precedence, symbol semantics, the conversion boundary — and fails if the table
  of differences grows or if a cited test disappears.
- **Scientific interoperability, tested across the stack (M7, 0.7).**
  `tests/compat/test_scientific.py` now covers all four libraries the README names — NumPy,
  Matplotlib, pandas and SciPy — in 16 tests. `Integer` subclasses `int`, so every library gives
  it a real integer dtype. `Rational` is not a machine number, and the stack splits on it: NumPy
  and pandas keep it in an object array, pandas keeping the arithmetic exact (`1/2 + 1/3` sums to
  `5/6`), while SciPy's ufuncs reject it with `TypeError`, having no object fallback. The escape
  hatch stays explicit, `float(...)`. pandas and SciPy joined the dev group for this; neither is
  a runtime dependency.
- **Quarto documents show their cells as ER2 (0.6.1)**, with real ER2 syntax highlighting:
  `examples/er2.xml` is a KDE syntax definition that states the LANGUAGE.md §3 table — `sym`, `5r`
  literals, `^^` — and includes Python's rules, so Python's half stays Pandoc's own.
  `examples/er2-cells.lua` renames the displayed language, and `examples/_quarto.yml` turns both
  on for every example in one place. Cells are still written `` ```{python} ``, which is what
  Quarto executes: an `` ```{er2} `` block is **not executed at all**, silently, whatever the
  kernelspec says (D9, ARCHITECTURE §1.2).
- **Series (M6, 0.6)**, with decisions D18–D21:
  - **Power series stay ordinary expressions** with an `O()` term (D18) — no new type to learn.
    What was missing were three operations SymPy does not have at all: `series_reverse` (the
    compositional inverse), `hadamard_product` (coefficientwise) and `series_laplace` (an
    exponential generating function read as an ordinary one).
  - **`expand` of a product of power series now goes to PARI**, 3 to 13 times faster depending
    on the precision (11 ms → 3.4 ms at six terms, 612 ms → 46 ms at eighty). `expand` is the
    hook because SymPy leaves `s * t` unevaluated, so it is already what a user types; there is
    no backend to choose.
  - **`expand` of a *quotient* of series (D21)**, which `sympy.expand` cannot do at all — it
    leaves nested fractions. ER2 returns the series, the same one `sympy.series` gives for the
    equivalent expression. This is the one deliberate place ER2's answer differs from
    `sympy.expand`, and a test pins the premise so it can be revisited.
  - **`DirichletSeries` (D19)**: `*` and `/` are Dirichlet convolution and division, `+` and `-`
    are coefficientwise, indexing starts at 1 as the mathematics does, and it renders as
    mathematics. `DirichletSeries.zeta(n)` and `.moebius(n)`; `DirichletSeries.euler(f, n)`
    builds a series from its Euler product.
  - **`generating_function(sequence, x, n)`**, ordinary or exponential, for anything iterable —
    including an `OEISSequence`, which joins `er2.oeis` (0.4.2) to the series machinery.
  - `examples/series.qmd` is the M6 acceptance, rendered in CI; `tests/examples/series.er2` is
    the golden program.
- **Two more stated goals** (ARCHITECTURE §1.4 and §1.5), both asked for on 2026-09-20.
  §1.4, *learnable in an afternoon by a Python programmer*, makes the LANGUAGE.md §3 table the whole of
  what has to be learned and names what that rules out — a second way to write what Python
  already writes, names that need translating from PARI, a backend the user has to choose.
  §1.5, *faster than SymPy and close to PARI*, is stated as two separate comparisons because
  they are two different promises, and §2.1 records which one is met where.
- **ARCHITECTURE §2 now has a Mermaid diagram** of the components, with the previous ASCII
  drawing kept below it for readers without Mermaid, and a structural test
  (`tests/test_architecture_diagram.py`) so a broken diagram fails the suite rather than
  rendering as an error box on GitHub. Its colours are the logo's.
- **ARCHITECTURE §2.1, "Where the time goes"**: the three costs of a public call — choosing a
  backend, converting the arguments, computing — measured separately, because conflating them
  hides the fact that conversion is roughly 80% of a matrix call and the backend under 15%.
- **Writing scientific articles in ER2** is now a stated goal (ARCHITECTURE §1.3):
  `examples/article.qmd` is a small real paper whose numbers, table and figure are computed by the
  document that states them, rendered to HTML and PDF and checked in CI. Matplotlib joined the
  dev dependencies for the figure.
- The M5 acceptance: `examples/algebra.qmd` and the extended golden program
  `tests/examples/algebra.er2`, run in the CLI, in Quarto and through both Jupyter routes.
- Number fields (M5, D14): `NumberField(x^2 + 5)` in the prelude, with `degree`, `discriminant`
  (the field's, not the polynomial's), `integral_basis()`, `class_number()`, `class_group()`,
  `units()`, `roots_of_unity()` and `factor(p)` into `PrimeIdeal`s. Elements are `Mod` objects
  with a polynomial modulus, so arithmetic already works. `bnfinit` runs once per field and only
  its results are cached, never a PARI structure, so `pari.set_stack()` cannot invalidate a
  field. Class groups and units assume the GRH unless `certify=True`.
- A logo and an icon in [assets/](assets/), with the brand notes in `assets/README.md`: the
  wordmark is `ER` beside a tile reading `^2`, the line you would actually type in an `.er2`
  source. The tile is the icon, so the icon is the second half of the name. The letterforms are
  Exo 2 ExtraBold (SIL OFL) stored as outlines, so nothing depends on an installed font, and the
  README picks the light or dark version from the reader's colour scheme. The files are
  generated by `tools/make_logo.py` (`make logo`), which documents every design decision;
  `--check` reports whether the committed files still match.
- Gröbner bases (M5): `groebner(F, *gens, order="lex")` through SymPy (PARI has none), returning
  a `GroebnerBasis` that prints in ER2 notation, and `reduce(f, G)`, the remainder of `f` modulo
  `G` — its normal form when `G` is a Gröbner basis, so `reduce(f, G) == 0` tests membership of
  the ideal (D17). Note that `f in G` is Python's list membership, not the ideal.
- Resultants and discriminants (M5): `resultant(f, g, x)` and `discriminant(f, x)`, computed by
  PARI for polynomials over Q and by SymPy for symbolic coefficients. The variable may be left
  out when the arguments have a single variable between them. ER2 uses the standard sign
  convention, PARI's (D16): `resultant(x - 1, x^3 - 8, x)` is `-7`, where `sympy.resultant`
  answers `7`.
- Polynomials over a prime field (M5): `factor(f, modulus=p)` and `gcd(f, g, modulus=p)` are
  computed by PARI, ×3–6 faster than SymPy, with the same result, and
  `isirreducible(f)` is new (over Q or with `modulus=p`). `domain=GF(p)` works too; over `GF(p^k)`
  ER2 has no polynomials yet and says so.
- Finite fields (M5): `GF(9)`, `GF(3, 2)` and `GF(9, "t")`, with arithmetic, `order`, `trace`,
  `norm`, `minpoly`, `charpoly`, `sqrt`, `log`, `primitive_element()` and `elements()`. Computed
  by PARI; `pari.<name>` results of type `t_FFELT` now come back as ER2 elements.
- Linear algebra (M5): `Matrix` in the prelude, and `det`, `inverse`, `rank`, `kernel`,
  `charpoly`, `minpoly`, `echelon_form`, `hermite_form`, `smith_form` and `solve(A, b)`. Matrices
  over Q are computed by PARI and the others by SymPy, with the same results.
- `jordan_totient(n, k)`: Jordan's totient J_k (GP: `sumdiv(n, d, d^k*moebius(n/d))`).
- `radical(n)`: the product of the distinct primes of `n` (GP: `factorback(factorint(n)[, 1])`).
- Example gallery: `examples/hello.er2`, `examples/syntax.er2` and `examples/factorization.er2`,
  checked by the golden tests.
- `CONTRIBUTING.md`, this changelog, and GitHub issue templates.
- The M5 (0.5, Algebra) plan, with decisions D12–D17.

### Changed
- **ER2 is now faster than SymPy on every benchmark that reaches PARI**, which it was not
  before: `factor` at degree 4 was ×1.23 *slower*, and `hermite_form` at 10×10 ×3.3 slower.
  Matrix calls are 3–6× faster and polynomial calls 2–3× faster, with no change to any result.
  In both cases the cost was the conversion around PARI, not PARI: a `factor` call spent three
  quarters of its conversion inside `sympy.together`, splitting a polynomial into a numerator
  and a denominator in order to find that the denominator is 1. A univariate polynomial over Q
  now goes straight to PARI's `Pol`.
- **Matrix calls in particular**, with no change to any result. Choosing a backend
  for a 10×10 matrix cost 135 µs — ten times the PARI call it was deciding about — because the
  predicate scanned every entry to ask whether they were rational. SymPy already records the
  answer in the matrix's domain, so the question is now settled in constant time (1.5 µs), and
  the conversions read entries out of that same representation instead of building a
  `sympy.Integer` for each one. `det` on a 10×10 went from 728 µs to 112 µs and `smith_form`
  from 865 µs to 257 µs.
  `hermite_form` was ×3.3 slower than SymPy's at 10×10 and is now ×1.4 faster, which closes the
  size threshold that §3.4 had listed as open work.
  ARCHITECTURE §2.1 has the measurements and the two rules they produced.
- The preparser is much faster on large files (a 16,000-line file: 22.6 s → 1.1 s).
- Requires `oeis-tools` ≥ 0.2.1, so `OEISSequence.bibtex()` works.

### Fixed
- The Matplotlib guard in `tests/compat/test_scientific.py` was a module-level `importorskip` in
  the *middle* of the file, which aborts the import and takes every test with it: with Matplotlib
  absent the file collected **zero** tests, including the six that only need NumPy. Each library
  now has its own fixture, verified by blocking each of the three in turn.
- A `sympy.expand` in the power-series conversion did nothing in every univariate case and cost
  250 µs, two thirds of that conversion.
- `hermite_form` of a matrix with no columns returned a 0×0 matrix, losing the row count, where
  SymPy's `hermite_normal_form` keeps the shape: PARI writes every empty matrix as `[;]`, so the
  shape cannot survive the round trip and the function now keeps it itself.
- Ctrl-C during an ER2 program (D7) made `er2 file.er2` exit with code 1, like any other error.
  It now ends the way `python file.py` does — killed by SIGINT, which a shell reports as 130 — so
  an interrupted run can be told apart from a failed one.
- `divmod(7, 1/3)` and `divmod(2, 7.5)` raised `TypeError`.
- `math.floor`, `math.ceil`, `math.trunc`, `round`, `divmod` of a `Rational` and reflected shifts
  (`3r << n`) returned plain `int`/`Fraction` instead of `Integer`/`Rational`.
- The ER2 Jupyter kernel reported version `0.0.1`.

## [0.4.2] — 2026-09-19

### Added
- The `oeis` module in the prelude: `oeis.sequence`, `search`, `identify`, `check` and
  `write_bfile`, built on [oeis-tools](https://github.com/MathOpenTools/oeis-tools) (optional extra
  `er2[oeis]`).
- ER2 types (`Mod`, `Qfb`, `Factorization`, `OEISSequence`) format their own LaTeX, so it does not
  load SymPy.

## [0.4.1] — 2026-09-19

### Added
- Raw literals: `5r` is a plain Python `int` (a new row in the §1.1 table).
- A `Makefile` for the common tasks, and a CI job that runs the Jupyter, HTML and PDF tests.

### Changed
- SymPy loads only when a program needs it: a number theory program starts in 0.16 s, not 0.40 s.
- `factorial(n)` of an integer uses PARI's exact `n!`.
- The version has a single source, `pyproject.toml`.

### Fixed
- `f"{2^3=}"` printed the preparsed Python text; it now prints `2^3=8`.
- `er2 file.er2` did not put the file's directory on `sys.path`.

## [0.4.0] — 2026-09-19

### Added
- Automatic backend choice for `factor`: univariate polynomials over Q go to PARI (×1.2–14 faster
  from degree 9).
- PARI ↔ SymPy conversions for polynomials, rational functions, series, reals, complex numbers and
  matrices; `Mod` with polynomial moduli; `Qfb` binary quadratic forms.
- 26 PARI functions that take Python callables (`pari.sum(lambda n: 1/n^2, 1, 10)`).
- Benchmarks in [docs/BENCHMARKS.md](docs/BENCHMARKS.md).

### Changed
- `Integer` arithmetic is 1.4–1.6× faster.

### Fixed
- `case 0:` patterns never matched, because the preparser wrapped their literals.
- Notebook tracebacks showed ER2's internal frames.

## [0.3.0] — 2026-09-19 (MVP)

### Added
- Number theory on PARI: `factor` of integers and rationals (with `limit=` for partial
  factorizations), `isprime`, `phi`, `sigma`, `mu`, `bigomega`, `dedekind_psi`, `Mod`, and the
  rest of the curated prelude.
- Every other PARI function as `pari.<name>`, from the table `er2/data/pari_functions.csv`.

## [0.2.0] — 2026-09-19

### Added
- The CAS on SymPy: `expand`, `factor`, `simplify`, `collect`, `cancel`, `diff`, `integrate`,
  `limit`, `solve`, `series`, and the constants and functions `pi`, `E`, `I`, `oo`, `sqrt`, `exp`,
  `log`, `sin`, `cos`, `tan`, `Eq`.

## [0.1.0] — 2026-09-18

### Added
- The preparser: `^` as power, `^^` as XOR, exact integer literals, `sym`.
- `Integer` and `Rational`, `latex()` and `show()`.
- The `er2` command (programs, `--show-python`, the REPL), `.er2` imports, the ER2 Jupyter
  kernel, `%load_ext er2`, and Quarto support.
