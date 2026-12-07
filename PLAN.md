# ER2 — Project plan

This plan orders the work into milestones. Each milestone has concrete tasks and acceptance
criteria. The design lives in [ARCHITECTURE.md](ARCHITECTURE.md); the decisions it references
(D1–D15) are in ARCHITECTURE.md §6.

There are no calendar dates. A milestone is done when its acceptance criteria pass, and not
before.

## Rules that apply to every milestone

These come from the hard requirements in ARCHITECTURE.md §1.1, §1.2 and §6.1.

- **Python compatibility.** `tests/compat/` stays green. The semantic differences are only those
  in the [docs/LANGUAGE.md](docs/LANGUAGE.md) §3 table.
- **Notebooks.** Every user-facing feature works in `er2 file.er2`, in Jupyter (the `er2` kernel
  and `%load_ext er2`), and in Quarto.
- **PEP 8.** `uv run ruff format` and `uv run ruff check` are clean.
- **Minimal dependencies.** A new dependency needs a written reason in ARCHITECTURE.md §8.
- **Tests with the code.** No feature is merged without tests. Expected mathematical values come
  from cypari2's PARI or from SymPy, and are hard-coded in the tests.
- **English only** in code, docs and commits.

## Status overview

| Milestone | Focus                                         | Status      |
| --------- | --------------------------------------------- | ----------- |
| M0        | Foundations                                   | ✅ done     |
| M1 (0.1)  | Preparser, number types, CLI, Jupyter, Quarto | ✅ done     |
| M2 (0.2)  | CAS on SymPy                                  | ✅ done     |
| M3 (0.3)  | Number theory on PARI →**MVP**         | ✅ done     |
| M4 (0.4)  | Backend selection, PARI types, benchmarks     | ✅ done     |
| M5 (0.5)  | Algebra                                       | ✅ done     |
| 0.5.1     | Scientific articles (§1.3)                     | ✅ done     |
| 0.5.2     | Learnability and speed (§1.4, §1.5)            | ✅ done     |
| M6 (0.6)  | Series                                        | ✅ done     |
| 0.6.1     | ER2 cells and highlighting in Quarto (D9)     | ✅ done     |
| M7 (0.7)  | Language specification                        | ✅ done     |
| M8 (1.0)  | Stable language and release                   | in progress |
| Backlog   | From a review of 0.7.0 (16 items)             | 15 done; 5 waits on cypari2 |
| Backlog   | From a review of the code (9 items)           | ✅ done     |
| Backlog   | From a second review (3 items)                | 3 done      |
| — (2.0)  | Deep CPython integration                      | long term   |

---

## M0 — Foundations

**Done:**

- [X] Idea draft translated to English (`draft/ER2_idea_summary.md`, kept locally, not in the repository)
- [X] ARCHITECTURE.md, CLAUDE.md, README.md, MIT LICENSE, .gitignore, CITATION.cff
- [X] Local git repository
- [X] `uv` environment: sympy, cypari2 (bundled PARI 2.17.2), pytest, ruff
- [X] Python compatibility model chosen: SageMath model (D1 resolved, D2 resolved for integers)
- [X] Prototype showing that an IPython input transformer works in Jupyter and Quarto (§1.2)
- [X] PARI → ER2 function table: [er2/data/pari_functions.csv](er2/data/pari_functions.csv),
  with its generator and [docs/PARI_FUNCTIONS.md](docs/PARI_FUNCTIONS.md)

**Remaining:**

- [X] GitHub repository: [oeistools/ER2](https://github.com/oeistools/ER2)
- [X] CI with GitHub Actions ([.github/workflows/ci.yml](.github/workflows/ci.yml)): ruff,
  pytest on Python 3.12–3.14, and a check that the PARI table is in sync. Quarto tests will be
  skipped when Quarto is not installed.
- [X] First tests: integrity of the PARI → ER2 table ([tests/test_pari_functions.py](tests/test_pari_functions.py))
- [X] README badges
- [X] Decisions for M1 settled: D2b, D3, D4, D6 (after the spike), D9

**Acceptance:** CI is green (⚠️ not checked yet: the repository is private and `gh` is not
logged in, so look at the Actions tab), and D3, D4, D6, D9 and
D2b are recorded in ARCHITECTURE.md §6.

---

## M1 — 0.1: Preparser, number types, entry points

Goal: ER2 syntax runs everywhere, even before the mathematics is complete.

**Tasks:**

1. ✅ **D6 spike** (done in M0; result: `Integer(int)`). Prototype `class Integer(int)` against the §1.1 contract: `range`, indexing,
   `hash`, `json`, `math`, and NumPy (`np.zeros(n)`, `np.array([n])` dtype). NumPy is used only in
   the spike environment. Then decide D6.
2. `er2/preparser.py`, built on `tokenize`:
   - `sym x, y` → symbol assignment (soft keyword, D4)
   - `^` → `**`, `^^` → `^`, `^=` → `**=`, `^^=` → `^=`
   - integer literals → `Integer(...)`
   - strings, comments and f-strings left untouched; line numbers preserved
   - XOR heuristic warning (§1.1, point 7)
3. `er2/runtime/`: `Integer` and `Rational` (exact `/`), meeting the §1.1 contract.
4. `er2/prelude.py`: the initial namespace, including `_x, _y, _z, _n, _k, _p` (D3).
5. `er2/printing.py`: `x^2` notation and `__repr__`; `latex()`, `Tex` and `show()`
   (ARCHITECTURE §3.6), with `_repr_latex_` on every ER2 type.
6. CLI (`er2/__main__.py`): `er2 file.er2`, `er2 --show-python file.er2`, and the `er2` REPL.
7. `er2/importer.py`: `.er2` imports through a `FileFinder` path hook, so `.py` still wins and
   `__init__.er2` packages work.
8. Notebooks: `er2/session.py` (`%load_ext er2`), and `er2/kernel.py` with
   `er2 kernel install`. The kernel also preparses `user_expressions`, which is how Quarto evaluates inline code. Add the optional extra `er2[jupyter] = ipykernel`.
9. Tests:
   - `tests/preparser/`: input/output pairs, including `^` and `sym` inside strings and comments
   - `tests/compat/`: plain Python snippets behave identically; stdlib imports work from `.er2`
   - notebook tests: execute a notebook through both routes (`nbclient` in the dev group, justified
     in §8); render a `.qmd` when Quarto is available

**Status: ✅ done (2026-09-18).** There are 115 tests. They cover the preparser, the numbers, printing
and LaTeX, the CLI, the REPL, imports, the compat suite, both notebook routes, and a real Quarto
render (with `gfm` output; the HTML rendering was checked in the prototype).

Found and fixed while building M1:
- Quarto runs `%reset` before rendering, which wiped the prelude. The prelude is now restored
  before every cell.
- A meta-path finder cannot see `.er2` packages. The importer now uses a path hook.
- Tracebacks showed ER2's internal frames and the preparsed code. They now show the user's ER2
  source.

Known limitations, carried forward:
- IPython's column highlighting in notebook tracebacks may be misaligned (M4).
- `f"{2^3=}"` echoes the preparsed text `2**__er2_int__(3)=`.
- The integer literal escape hatch (`5r`, §1.1 point 6) is not implemented; add it when needed.
- Literals are wrapped at every evaluation; hoisting constants is an M4 optimization.

**Acceptance:**

- `print(2^10)`, `print(1/3)`, `print(5 ^^ 3)` and `sym x; print(x^2 + 1)` give `1024`, `1/3`,
  `6` and `x^2 + 1` in the CLI, the REPL, Jupyter (both routes) and Quarto.
- `latex(1/3)` gives `\frac{1}{3}`, and `` `{python} latex(x^2)` `` renders as inline math in
  Quarto HTML with the `er2` kernel.
- An error on line N of a `.er2` file or cell is reported at line N.
- `tests/compat/` passes.

---

## M2 — 0.2: CAS on SymPy

**Tasks:**

1. `er2/backends/sympy_backend.py`: `expand`, `factor` (on `Expr`), `simplify`, `collect`,
   `cancel`, `diff`, `integrate`, `limit`, `solve`, `series`.
2. `er2/dispatch.py`: a single dispatch table, with only the SymPy backend at this point.
3. Conversion boundary: `to_sympy` and `from_sympy`. ER2 `Integer` and `Rational` interoperate with
   SymPy expressions.
4. Polynomials: `factor(x^4 - 1)`, and multivariate polynomials.
5. `latex()` for every symbolic type, with golden LaTeX tests. A test walks the runtime's
   public types and fails if any of them falls back to `\texttt`. Check rendering in Jupyter and
   in Quarto HTML and PDF.

**Status: ✅ done (2026-09-19).** There are 177 tests. New ones cover the conversion boundary, every CAS
function (values checked against SymPy 1.14), the dispatch table, golden LaTeX for the symbolic
types, the first half of the MVP in the CLI and in both notebook routes, and Quarto renders to
HTML and PDF (the PDF test is skipped without a TeX installation).

Done while building M2:
- The public functions return exact numbers as ER2 `Integer`/`Rational`
  (`integrate(f, (x, 0, 1))` is the ER2 `7/3`). Symbolic results stay SymPy objects (D11).
- The prelude also exposes SymPy's `pi, E, I, oo, sqrt, exp, log, sin, cos, tan, Eq`, because
  `integrate`, `limit` and `series` are hardly usable without them (ARCHITECTURE §3.3).
- `Integer` and `Rational` now define `_repr_latex_` (M1 gap), so a cell ending in `1/3`
  renders as math.
- `Poly` prints with `^` (SymPy's `_print_Poly` hard-codes `**`).
- `factor` of a number raises `TypeError` until the PARI backend exists (M3).

**Acceptance:** the first half of the MVP (ARCHITECTURE.md §5) prints the expected output in all
environments: `x^2 + 2*x + 1`, `x^2 + 2*x + 1`, `(x + 1)^2`.

---

## M3 — 0.3: Number theory on PARI → MVP

**Tasks:**

1. Settle **D5** (`psi`), **D7** (policy for expensive factorizations), **D8** (`bigomega`) and
   **D10** (prelude vs `pari.` namespace).
2. `er2/backends/pari_backend.py`: a single `cypari2.Pari()` instance, a configurable stack, and
   `to_pari` / `from_pari`.
3. Load `er2/data/pari_functions.csv`: build the prelude from the `prelude` rows and the `pari`
   namespace from the `namespace` rows. Add a test that every `prelude` and `namespace` row
   resolves to a callable.
4. Dispatch `factor` by type: integers go to PARI and expressions go to SymPy. Add a
   `Factorization` type that prints `2^3 * 3^2` (LaTeX `2^{3} \cdot 3^{2}`).
5. Exact `factorial`, since PARI's version returns a real.
6. Add `examples/mvp.er2`, `examples/mvp.ipynb` and `examples/mvp.qmd`, plus golden tests.

**Status: ✅ done (2026-09-19).** There are 268 tests. They cover the PARI conversion boundary, factorizations
(full, negative, rational, partial), the predicates, `Mod` (checked against PARI), `Factorization`,
every `prelude`/`namespace` row as a callable, golden LaTeX for every public function, the golden
programs `examples/mvp.er2` and `tests/examples/number_theory.er2`, `examples/mvp.ipynb` through
both routes, and `examples/mvp.qmd` in Quarto.

Done while building M3:
- D5, D7, D8 and D10 are resolved (ARCHITECTURE §6).
- **`Mod` was moved up from M4.** Four curated prelude functions (`znprimroot`, `znorder`,
  `znlog`, `chinese`) take or return residues. `Mod` is a pure-Python type with PARI's semantics
  (mixed moduli reduce to the gcd).
- `factorial` is exact through SymPy, so `factorial(x)` stays symbolic. `pari.factorial` is still
  PARI's real-valued function.
- **PARI setup.** The maximum stack was raised from ~8 MB to 1 GiB (reserved, not allocated), and
  real precision was set to GP's 38 digits (cypari2 uses 15). `pari.set_stack` and
  `pari.set_precision` change them.
- `dispatch` entries are now predicates over all the arguments, so `gcd(4, x)` goes to SymPy.
- Ruff excludes `examples/*.ipynb`, because it cannot parse ER2 syntax (§6.1).

Known limitations, carried forward:
- `from_pari` raises `TypeError` for `t_POLMOD`, `t_SER`, `t_QFB`, `t_PADIC` and other types
  (M4). `pari.raw` gives raw PARI objects.
- `to_pari` does not convert SymPy polynomials yet (M4, `Pol`).
- The 30 `wrapper` rows (`sum`, `intnum`, `prodeuler`, …) are not exposed yet.

**Acceptance: MVP.** The full program in ARCHITECTURE.md §5 gives the expected output in the CLI,
Jupyter (both routes) and Quarto. Values are checked against cypari2:
`phi(123456789) = 82260072`, `sigma(123456789) = 178422816`, `isprime(2^521 - 1) = True`.

---

## M4 — 0.4: Backend selection, PARI types, benchmarks

**Tasks:**

1. Automatic backend selection beyond `factor` of integers: univariate polynomials over Q go to
   PARI when that is faster.
2. PARI types exposed with ER2 semantics: `Pol` (including SymPy → PARI), `Ser`, `Qfb`, `POLMOD`,
   and vectors and matrices. (`Mod` came in M3.)
3. The `wrapper` functions that take GP closures (`sum`, `intnum`, `prodeuler`, `direuler`, …),
   accepting Python callables.
4. Benchmarks comparing ER2, raw cypari2 and SymPy, with the ER2 overhead reported.
5. Performance of `Integer` literals in numeric loops (D2 risk).
6. Notebook tracebacks (carried from M1).

Decisions taken with the user (2026-09-19): PARI types map to native ER2/SymPy objects, not a
generic wrapper; `Integer` stays pure Python for now; every univariate polynomial over Q is
factored by PARI.

**Status: ✅ done (2026-09-19).** There are 309 tests.

Done:
- **`factor` backend choice.** A univariate polynomial over Q with no options goes to PARI and
  comes back in SymPy's exact form. It gives the same expression as `sympy.factor` (checked on
  248 random polynomials) and is ×1.2–14 faster from degree 9 upward.
- **PARI ↔ SymPy conversions** in both directions: polynomials, rational functions, series
  (`t_SER` ↔ `p + O(x^n)`), exact reals (SymPy `Float` with its precision), complex numbers,
  matrices, `oo`. GP-reserved names such as `sigma` get their own PARI variable.
- **PARI types.** `Mod` takes polynomial moduli (`Mod(x, x^2 + 1)`, PARI's `t_POLMOD`), and there
  is a new `Qfb(a, b, c)` with composition, powers and `reduce()`, both computed by PARI.
- **26 functions take Python callables** (`er2/backends/pari_closures.py`), from `pari.sum`
  through `pari.forqfvec`. The other 4 former `wrapper` rows became `python`: `O` (use SymPy's
  `O` or `series()`), `Str`, `eval`, `intfuncinit`.
- **Benchmarks.** `benchmarks/run.py` writes [docs/BENCHMARKS.md](docs/BENCHMARKS.md), and a test
  runs it with `--quick`. ER2 adds about 2 µs per call over raw cypari2, and it is 16–50× faster
  than SymPy on number theory once SymPy's result cache is taken out of the comparison.
- **`Integer`.** The specialized operators and the literal cache make it 1.4–1.6× faster. A
  tight loop is about ×13 slower than `int` (it was ×19); the rest is the pure-Python floor
  (D6, ARCHITECTURE §6).
- **Notebook tracebacks** end at the user's line: ER2's internal frames are hidden, as in the CLI.
  The column-highlighting issue from M1 does not show up: current IPython highlights no columns,
  even for plain Python cells.

Found and fixed:
- **`match`/`case`.** The preparser wrapped the literals of `case` patterns, turning `case 0:`
  into a class pattern that never matched a plain `int`. Pattern literals are now left alone.
- **PARI objects kept between calls.** A PARI object created inside a callback lives on PARI's
  temporary stack, so no PARI object is cached between calls any more (variables, GP lambdas).
- **Quarto and the `.venv`.** Quarto started from an editor may only see the `.venv` kernels, so
  the ER2 kernel can also be installed there: `er2 kernel install --sys-prefix`.

Known limitations, carried forward:
- `t_PADIC`, `t_FFELT` and the structures of number fields and elliptic curves have no ER2 type
  yet (M5).
- `f"{2^3=}"` and the `5r` suffix: fixed in 0.4.1.
- Automatic backend choice covers `factor` only; polynomial `gcd` and resultants could follow.

## 0.4.1 — Quick wins

**Status: ✅ done (2026-09-19).** There are 325 tests.

- **Version.** 0.4.1, with `pyproject.toml` as the only source: `er2.__version__` and
  `er2 --version` read the package metadata, and a test checks that CITATION.cff matches.
- **Lazy SymPy** (user decision): a number theory program starts in 0.16 s instead of 0.40 s
  (ARCHITECTURE §3.3).
- **`5r` raw literals** (user decision; a new row in the §1.1 table): `5r` is a plain Python `int`.
- **`f"{2^3=}"`** now prints `2^3=8`; before, it echoed the preparsed Python text. Checked against
  Python's own output on 13 cases.
- **`factorial(n)`** of an integer uses PARI's exact `n!`, so it no longer loads SymPy.
- **CI** has a Quarto job, with Quarto and TinyTeX, that runs the notebook, HTML and PDF tests.
  `ER2_REQUIRE_QUARTO` makes them fail there instead of being skipped.
- **Found and fixed:** `er2 file.er2` did not put the file's directory on `sys.path`, as
  `python file.py` does, so a program could not import an `.er2` module next to it unless it was
  run from that directory.
- **A `Makefile`** for the common tasks, and VS Code notes for Quarto previews.

Still open: the M0 check that CI is green. `gh` is not logged in on this machine, so look at the
Actions tab after the next push.

## 0.4.2 — OEIS (brought forward from M6)

**Status: ✅ done (2026-09-19).** Decisions taken with the user: reuse
[oeis-tools](https://github.com/oeistools/oeis-tools) through the optional extra `er2[oeis]`, and
put `oeis` in the prelude.

- `oeis.sequence`, `search`, `identify` (by terms or by a function), `check` against the b-file,
  and `write_bfile` (ARCHITECTURE §10).
- **Tests.** 11 offline tests on recorded OEIS responses, and one live test
  (`ER2_NETWORK_TESTS=1`), which passes against oeis.org.
- **ER2 types format their own LaTeX** (`Mod`, `Qfb`, `Factorization`, `OEISSequence`), without
  SymPy's printer, so their LaTeX does not load SymPy.
- **Requires oeis-tools ≥ 0.2.1**, the first release with `Sequence.get_bibtex`, which
  `OEISSequence.bibtex()` uses.

## M5 — 0.5: Algebra

Matrices, finite fields, polynomials over them, resultants, Gröbner bases and algebraic numbers.
The backend is chosen per feature in `er2/dispatch.py`: PARI for exact linear algebra over Z and
Q, finite fields and number fields; SymPy for symbolic entries and Gröbner bases (PARI has none).

Starting point: every PARI function M5 needs (`matdet`, `matker`, `mathnf`, `matsnf`, `charpoly`,
`ffgen`, `ffinit`, `fforder`, `factormod`, `polresultant`, `poldisc`, `nfinit`, `bnfinit`,
`idealfactor`, …) is already reachable as `pari.<name>`, and `to_pari`/`from_pari` convert
matrices. What is missing is ER2 types, backend choice, and conversions: `from_pari` does not
handle `t_FFELT`, and it turns `nf`/`bnf` structures into plain lists.

**Tasks:**

1. ✅ Settle **D12** (matrix type), **D13** (finite-field syntax), **D14** (number-field API)
   and **D15** (scope of 0.5), ARCHITECTURE §6. Done 2026-09-19: SymPy `Matrix` with PARI
   dispatch; `GF(q)` with generator `a` and `ffinit`; a `NumberField` class with a cached `bnf`;
   all of M5 in 0.5, with number fields allowed to slip to 0.5.1.
2. ✅ **Linear algebra.** `det`, `inverse`, `rank`, `kernel` (null space), `charpoly`, `minpoly`,
   `echelon_form`, `hermite_form`, `smith_form`, `solve` for linear systems. Matrices with integer
   or rational entries go to PARI; symbolic entries go to SymPy. Both give the same results.
   Done 2026-09-19 (ARCHITECTURE §3.4): `Matrix` is in the prelude; 87 tests, including PARI
   against SymPy on 40 random matrices and the normal forms against SymPy's on 40 more.
   `minpoly` also takes algebraic numbers (SymPy) and polynomial `Mod`s (PARI).
3. ✅ **Finite fields.** `GF(p)` and `GF(p^k)` (D13): elements with `+ - * / ^`, `==`,
   `order`, `minpoly`, `charpoly`, `trace`, `norm`, `sqrt`, `log`, and a primitive element.
   Computed by PARI (`t_FFELT`); `from_pari` returns the ER2 element type. `Mod` stays the type of
   `Z/nZ` residues; `GF(p)(a)` and `Mod(a, p)` interoperate.
   Done 2026-09-19: `GF` is in the prelude, with `FiniteField` (order, characteristic, degree,
   `modulus()`, `gen()`, `primitive_element()`, `elements()`) and `FiniteFieldElement`. 15 tests,
   including all of the arithmetic against PARI on every element of GF(7), GF(9) and GF(2^5).
4. ✅ **Polynomials over finite fields.** `factor(f, modulus=p)` and `factor(f, domain=GF(q))` (PARI
   `factormod`), `isirreducible`, `gcd`, and `ffinit` as a way to build extensions.
   Done 2026-09-19: `factor` and `gcd` with `modulus=p` go to PARI and give what SymPy gives
   (checked on 400 random polynomials); `isirreducible` is new, over Q and over `F_p`; `GF(p, k)`
   already builds extensions with `ffinit`. **Not done:** polynomials over `GF(p^k)`, `k > 1`,
   which need a polynomial type whose coefficients are field elements. `factor(f, domain=GF(9))`
   raises `NotImplementedError` and points to `pari.raw.factormod`. Proposed for 0.5.1 (D15).
5. ✅ **Resultants and discriminants.** `resultant(f, g, x)`, `discriminant(f, x)`: PARI for
   polynomials over Q, SymPy for symbolic coefficients.
   Done 2026-09-20: both are in the prelude, the variable may be left out when the arguments
   have a single variable between them, and 20 tests compare the two backends on 200 random
   polynomials over Q and 40 with symbolic coefficients. **D16** was needed: `sympy.resultant`
   drops the sign of reordering its arguments, so ER2 follows the standard definition (PARI's)
   and corrects the SymPy route — the first place where "the PARI route returns what SymPy
   returns" could not be kept as written (ARCHITECTURE §3.4, §6).
6. ✅ **Gröbner bases.** `groebner(F, *gens, order="lex")` through SymPy, returning SymPy's
   `GroebnerBasis` printed with ER2's printer; `reduce` of a polynomial modulo a basis.
   Done 2026-09-20: both are in the prelude, 10 tests. **D17**: `reduce(f, G)` returns the
   remainder (the normal form), not SymPy's `([quotients], remainder)`. Found while testing:
   `f in G` is Python's list membership, not membership of the ideal — SymPy's `GroebnerBasis`
   has `__iter__` and no `__contains__` — so the docstrings point at `reduce(f, G) == 0`.
7. ✅ **Number fields** (D14). Build from an irreducible polynomial over Q: degree,
   discriminant, integral basis, class number and class group, fundamental units, ideal
   factorization of a rational prime, elements as `Mod(poly, x^2 + 5)` (`t_POLMOD`, from M4).
   `bnfinit` is computed once per field and cached; heavy calls follow the D7 policy (Ctrl-C).
   Done 2026-09-20: `NumberField` and `PrimeIdeal`, 18 tests. D14 and the M4 rule "no PARI object
   outlives the call that made it" collided over the cached `bnf`; resolved by extracting
   everything to plain Python data in the one `bnfinit` call, which a test enforces by clearing
   PARI's stack and checking the field still works (ARCHITECTURE §3.4). Found while testing:
   `bnfinit` is randomised, so a fundamental unit comes back as one of several equivalent
   representatives. Non-monic polynomials are rejected: PARI would silently present the field by
   a different polynomial.
8. ✅ **Printing and LaTeX** (hard requirement, ARCHITECTURE §3.6): every new type has `latex()`,
   `_repr_latex_` and a golden LaTeX test, with no SymPy import for PARI-only types.
   Done 2026-09-20: satisfied as each type landed; `tests/test_latex_coverage.py` fails if a
   runtime class or prelude function is missing a sample, and `tests/test_lazy_sympy.py` proves
   the PARI-only types (`Mod`, `Qfb`, `Factorization`, `GF`) format LaTeX without SymPy.
9. ✅ **Tables and docs.** Update `er2/data/pari_functions.csv` for the rows that gain an ER2 name
   (`matdet` → `det`, `polresultant` → `resultant`, …) and regenerate `docs/PARI_FUNCTIONS.md`.
   Add an algebra section to the README and `examples/demo.qmd`.
   Done 2026-09-20: 16 rows now name their ER2 equivalent. **Deviation:** the equivalent went in
   the `note` column, not `er2_name`. For a `namespace` row `er2_name` is what `pari.<name>` is
   called, so renaming would have moved `pari.matdet` to `pari.det` — away from the name a PARI
   user knows — and this file only renames a namespace row for PEP 8 (`factormodDDF`). The README
   and `examples/demo.qmd` have algebra sections; the demo was rendered with Quarto and every
   output checked.
10. ✅ **Benchmarks.** Add determinant, kernel, HNF/SNF and `factor` over GF(p) to
    `benchmarks/run.py` (ER2 vs raw cypari2 vs SymPy) and regenerate `docs/BENCHMARKS.md`.
    Done 2026-09-20. The numbers corrected a documented claim: `factor(f, modulus=p)` was said to
    be ×40 faster than SymPy at degree 49, which is the *raw PARI* ratio; end to end ER2 is
    ×2–10, because converting to and from SymPy's form costs more than the factoring.
    `hermite_form` was ×3.3 **slower** than SymPy at 10×10; 0.5.2 made it ×1.4 faster by cutting
    the conversion cost, so no size threshold was needed (ARCHITECTURE §2.1, §3.4).

**Tests.** Expected values from cypari2 and SymPy, hard-coded. The PARI and SymPy routes of task 2
agree on random integer matrices (like the 248-polynomial check for `factor` in M4). Finite-field
arithmetic is checked against PARI on all elements of small fields (GF(7), GF(9), GF(2^5)). No
class-group computation above degree 4 or discriminant 10^6 in the suite (D7).

**Acceptance: ✅ met (2026-09-20).** `tests/examples/algebra.er2` (golden output checked in the
CLI), `examples/algebra.qmd` (rendered by Quarto), and the same program through both Jupyter
routes — `test_algebra_notebook` and `test_algebra_quarto` in `tests/notebooks/`. The golden
output was checked to be reproducible across runs, which matters because `bnfinit` is randomised;
nothing in it depends on a fundamental unit's representative. It shows:

- `det`, `kernel` and `smith_form` of an integer matrix, and `det` of a symbolic matrix;
- arithmetic in GF(9) and `factor(x^8 - x, modulus=2)`;
- `resultant(x^2 + 1, x^3 - 2, x) = 5` and the discriminant of `x^3 + x + 1` (= -31);
- a Gröbner basis of `[x^2 + y^2 - 1, x - y]` in lex order;
- the class number of Q(√-5) (= 2) and the factorization of 2 and 3 in it.

`tests/compat/` stays green, and `import er2` still does not load SymPy for number-only programs
(`tests/test_lazy_sympy.py`).

## 0.5.1 — Scientific articles

Goal stated by the user on 2026-09-20 and recorded as ARCHITECTURE §1.3: **a paper should be
writable in ER2**, with its numbers, formulas and figures produced by the document that states
them. Nothing here is a new subsystem — Quarto, `latex()`, exact arithmetic and the OEIS BibTeX
already exist — but only a whole article exercises them together, and nothing does that today.

**Tasks:**

1. ✅ **Figures.** `tests/compat/test_scientific.py` now covers Matplotlib: ER2 `Integer` and
   `Rational` as coordinates, a `Tex` string as a label, and saving a figure. Matplotlib joined
   the `dev` group (user decision, 2026-09-20): the *kernel's* interpreter needs it, so
   `uv run --with matplotlib quarto render` does not help. It brings NumPy with it, so the
   scientific tests now run in the ordinary test job and the separate CI job was removed.
2. ✅ **`examples/article.qmd`**: *Mertens' third theorem, computed* — abstract, a numbered and
   cross-referenced equation, a computed table, a figure, citations and a bibliography
   (`examples/article.bib`). Six numbers in the prose come from the computation, including the
   exact rational product for `x = 50`. Renders to HTML and to PDF.
3. ✅ **A test that renders it**: `test_article_renders`, parametrised over HTML and PDF, in the
   Quarto CI job. It asserts the six computed values, exactly one figure image of real size, the
   cross-references and the bibliography — not merely that the render exited 0.
4. ✅ **Citing the tools.** The article cites ER2, PARI/GP, SymPy and Mertens' 1874 paper.

**Acceptance: ✅ met (2026-09-20).** Found while building it, and now guarded: writing the exact
rational product past `x = 10^4` is quadratic in the digits (3500 digits at `10^4`, and the render
hung at `10^6`), so the article keeps the exact value for the small case and accumulates in
floating point for the table — and says why. And `matplotlib.use("Agg")` in a Quarto cell makes
`plt.show()` draw **nothing** while the render still succeeds, which is why the test asserts the
image exists rather than trusting the exit code.

**Deliberately out of scope:** a journal template, `.docx` or `.tex` export, and any wrapper
around Matplotlib. Quarto already does templates and export, and a plotting API is a different
project.

## 0.5.2 — Learnability and speed

Three things the user asked for on 2026-09-20, all of them about ER2's stated goals rather than
its feature list: **ER2 must be easy to learn for a Python programmer**, **it must be faster than
SymPy**, **using PARI through it must cost little beyond a small dispatch charge**, and the
architecture document should show the components as a diagram.

The first and the last are writing. The middle two turned out not to be, because the
measurements did not support them.

**Tasks:**

1. ✅ **ARCHITECTURE §1.4, learnable in an afternoon.** The §1.1 table — five differences — plus
   the function names is the whole of what has to be learned, and the section names the four
   things that goal rules out. The measure is that the language's reference stays short.
2. ✅ **ARCHITECTURE §1.5, the speed goal**, stated as two separate comparisons (against SymPy,
   the user's alternative; against cypari2, the tax ER2 charges) because they are different
   promises and conflating them is how a misleading number gets published.
3. ✅ **A Mermaid diagram of the components** in §2, with the ASCII version kept below it and a
   structural test so it cannot silently break; there is no JavaScript toolchain here to render
   it, so the test checks what actually breaks: `subgraph`/`end` balance, edges to undeclared
   nodes, `class` without `classDef`. Each guard was checked against a deliberately broken copy.
4. ✅ **ARCHITECTURE §2.1, where the time goes.** Choosing a backend, converting, and computing
   measured apart. For a 10×10 `det`: 1.5 µs, 100 µs, 13 µs.
5. ✅ **Made the goal true for matrices.** Measuring first showed the promise was not met:
   choosing a backend for a 10×10 matrix cost 135 µs, ten times the PARI call it was deciding
   about, because the predicate scanned all n² entries. SymPy already stores the answer in the
   matrix's domain, so the question is now O(1), and both conversions read that representation
   directly instead of going through `sympy.Integer`. Matrix calls are 3–6× faster;
   `docs/BENCHMARKS.md` has a new "Dispatch overhead" section so the claim stays checkable.
6. ✅ **And for polynomials.** Writing §1.5 caught a claim that was simply false: `factor` at
   degree 4 was ×1.23 *slower* than SymPy, so "faster than SymPy" did not hold at the low end.
   The same bug class again — `to_pari` called `sympy.together` to split a rational function
   into numerator and denominator, which for a polynomial is three quarters of the conversion
   spent learning that the denominator is 1. A univariate polynomial over Q now goes straight to
   PARI's `Pol`, one call instead of one per term, and the predicate no longer walks the
   expression twice.

**Acceptance: ✅ met (2026-09-20).** Every linear algebra operation is now faster than SymPy at
both sizes measured, which was not true before: `hermite_form` at 10×10 was ×3.3 *slower* and is
now ×1.4 faster.

Two findings worth keeping:

- **The recorded fix was the wrong fix.** §3.4 proposed a size threshold in dispatch, to stop
  sending small matrices to PARI. That would have treated a symptom: PARI was never what was
  slow. Making the conversion cheap removed the need for the threshold entirely. Before adding a
  rule about *when* to use a backend, check whether the backend is what is slow.
- **A predicate that scans is a predicate that costs.** Dispatch runs before any work is done, so
  anything proportional to the data belongs in the backend, not in the choice of backend.

**Found while measuring, and fixed:** `hermite_form` of a matrix with no columns returned a 0×0,
losing the row count, where SymPy keeps the shape — PARI writes every empty matrix as `[;]`.

**Still open:** `PARI.matrix` is now most of the conversion cost (~80 µs of 100 µs at 10×10) and
is cypari2's, not ours. And the predicate and the converter each build a `sympy.Poly` of the same
expression, so that work is done twice; passing the `Poly` from one to the other would cross the
boundary dispatch exists to keep, so it needs a design decision rather than a patch.

## M6 — 0.6: Series

Power series, generating functions, Dirichlet series and Euler products. (The OEIS module came
early, in 0.4.2.)

**What is already there, and what this milestone is therefore about.** Every PARI capability M6
needs already works through `pari.<name>` — checked on 2026-09-20: `Ser`, `serreverse`,
`serconvol`, `serlaplace`, `dirmul`, `dirdiv`, `direuler`, `prodeuler`, `prodeulerrat`, `sumalt`,
and `t_SER` converts in both directions. `series(exp(x), x, 0, 5)` has worked since M2.
So M6 adds almost no capability. It is an **API design milestone**: turning a PARI namespace a
user must already know PARI to navigate into a curated one they do not (§1.4). Where that
distinction is not worth a name, M6 should add nothing and say so.

**Decisions taken before starting (user, 2026-09-20):** D18, D19, D20 below.

**Tasks:**

1. ✅ **Power series stay SymPy expressions (D18).** Three functions added, and each had to earn
   its name: `series_reverse`, `hadamard_product` and `series_laplace` (the EGF-to-OGF bridge).
   **`coefficient(s, n)` was dropped**: SymPy's `s.coeff(x, n)` already does it, and §1.4 rules
   out a second way to write what Python can already write. Applying that rule to our own plan
   is the point of having it.
2. ✅ **Series arithmetic goes to PARI where it pays — and it pays everywhere.** Measuring first
   found two traps of its own: SymPy leaves `s * t` *unevaluated*, so the first benchmark
   measured nothing, and SymPy caches, so the second measured a cache hit. With distinct inputs,
   `sympy.expand` of a product of series costs 11 ms at six terms and 612 ms at eighty, against
   3.4 ms and 46 ms through PARI. The hook is **`expand`**, which the user already types — no
   backend to choose (§1.4). Only `Mul` and `Pow` are intercepted, since SymPy evaluates `Add`.
   Also fixed a `sympy.expand` in the series conversion that was a no-op costing 250 µs, two
   thirds of that conversion; the first guard broke Laurent series and an existing test caught it.
3. ✅ **A `DirichletSeries` type (D19)** with `*` and `/` (PARI `dirmul`, `dirdiv`), `+` and `-`
   coefficientwise, indexing from 1, `latex()` and `_repr_latex_`. Operations truncate to the
   shorter operand. Coefficients are plain ER2 numbers, so no PARI object outlives the call (M4),
   and a test checks it.
4. ✅ **Euler products.** Formal: `DirichletSeries.euler(f, n)` over `direuler`. Numeric:
   `pari_backend.euler_product` over `prodeuler`. Ruff caught a real API bug here — the callback
   was documented as `(p, X)`, which would have made *users* write non-PEP 8 code, against §6.1.
5. ✅ **Generating functions, tied to `er2.oeis`.** `generating_function(seq, x, n)` takes
   anything iterable, and an `OEISSequence` iterates over its terms, so neither side needed code
   about the other. The test derives `x/(1 - x - x^2)` from `oeis.sequence("A000045")` by
   multiplying it out rather than asserting it.
6. ✅ **Named series as classmethods, not prelude names**: `DirichletSeries.zeta(n)` and
   `.moebius(n)`. Discoverable from the type without spending §1.4's budget on top-level names.
7. ✅ **Golden LaTeX samples** for `DirichletSeries`, `generating_function`, `series_reverse`,
   `series_laplace` and `hadamard_product`. Both coverage tests fired on schedule while adding
   them, which is what they are for.

**Acceptance: ✅ met (2026-09-20).** `examples/series.qmd` renders with the `er2` kernel and is
checked by `test_series_quarto`; `tests/examples/series.er2` is the golden program.

Two things worth keeping:

- **An acceptance test can pass vacuously.** The first version asserted that the quotient's
  series *appears* in the render — but the document prints `expand(s/t)` and
  `series(exp(x)*(1 - x))` one after the other, so the line appears even with the division
  removed. Mutating the document proved it passed when it should not. It now asserts the line
  appears **twice**, which is the actual claim: the two routes agree.
- **D21 came out of writing the tests**, not out of planning. Multiplication, powers and mixed
  precisions agree with `sympy.expand` exactly; division does not, because SymPy declines to do
  it. That needed the user's decision, not a silent choice.

**Deliberately out of scope (D20):** L-functions (PARI's `lfun` family), modular forms, and
p-adic series. `lfun` is large enough to deserve its own milestone, and nothing in M6 needs it.

## 0.6.1 — ER2 cells and highlighting in Quarto

The user asked for `` ```{er2} `` blocks instead of `` ```{python} `` (2026-09-20). The premise
turned out to be false, and chasing it produced something better, so both are recorded here.

**What was found.** `` ```{er2} `` **does not execute** on Quarto 1.9.38, whatever the kernelspec
declares — the block is copied into the output as literal text and the render still exits 0, so
the failure is silent. Converting `examples/series.qmd` to it fails outright
(`NameError: name 'latex' is not defined`), because the inline `{python}` expressions still run
while the cells never do. Quarto's own developer notes confirm why: a block's language is claimed
by an **engine**, and there is no language-to-kernelspec mapping. ARCHITECTURE §1.2 has the
measurements.

**Tasks:**

1. ✅ **Correct the record.** §1.2 claimed Quarto accepted `` ```{er2} `` cells. It does not, on
   the version the note says was tested. The claim is replaced by the retest, and D9 is
   reaffirmed with its reason.
2. ✅ **`examples/er2-cells.lua`** renames the displayed language of every executable Python
   block to `er2` and marks the cell div. No per-cell marker: in a document with `jupyter: er2`
   every executable Python block *is* ER2.
3. ✅ **`examples/er2.xml`**, a KDE syntax definition, so `er2` is really highlighted. It states
   only the §1.1 table and includes Python's rules with `IncludeRules context="##Python"`, so
   Python's half is Pandoc's own and cannot drift. Roughly 25 lines.
4. ✅ **`examples/_quarto.yml`** turns both on for every example in four lines, once, so no
   document's front matter carries them.
5. ✅ **A test that fails if any of the three stops working**
   (`test_cells_are_displayed_as_er2`), checked by mutation: removing the syntax definition, the
   filter, or `sym` from the keyword list each makes it fail.

**Acceptance: ✅ met (2026-09-20).** All five examples render with every cell shown as `er2`,
none left as `python`, `sym` highlighted as an ER2 keyword, and their computed output unchanged.

Three things worth keeping:

- **A Lua filter cannot make a block execute**, only relabel it: Quarto runs filters after the
  kernel, which a logging filter showed by 20 log lines. A filter that relabels an unexecuted
  block produces the worst outcome — a block that looks like a cell which printed nothing.
- **The first fix made the source worse.** Putting the machinery in each document's front matter
  traded five lines per file for a feature that belongs in one place; the user said so, and
  `_quarto.yml` fixed it. Optimising the output at the author's expense is a bad trade.
- **`er2.xml` is reusable.** It is the same artefact a VS Code or Kate extension needs, and it
  belongs beside `docs/LANGUAGE.md` in M7 rather than in `examples/` for ever.

**Deliberately not done:** a Quarto **engine extension**, which is the only way to make
`` ```{er2} `` execute. `quarto create extension engine` scaffolds one, but since Jupyter must do
the executing it would be a reimplementation of Quarto's Jupyter engine (the bundled
`julia-engine` is ~1,300 lines against an API at version 0.1.0), installed per project, and it
would lose the editor tooling D9 chose `python` for.

## M7 — 0.7: Language specification

The point of this milestone is the transition from *inventing* syntax to *specifying* it.
Everything ER2 does is currently described across `ARCHITECTURE.md`, the README and the tests;
`docs/LANGUAGE.md` turns that into one normative document, so that 1.0 has something to freeze.

**Tasks:**

1. ✅ **`docs/LANGUAGE.md` (2026-09-21).** Covers what is preparsed and what is not; the two-pass
   translation, with its error, warning and line-number rules; the exhaustive table of
   differences from Python; precedence and associativity, including the one place a Python
   reader's intuition is wrong (`^` at level 14, `^^` at level 8); the `Integer`/`Rational`
   model and the boundary where conversion stops; symbols and the prelude; dispatch; the three
   conversion boundaries; printing and LaTeX; notebooks; Python compatibility; stability before
   1.0. Appendix A gives the grammar of the additions, Appendix B maps every rule to its test.
   Each rule has an identifier (`§3.5 R1`) so a test can cite it.
2. ✅ **The table is normative and lives in one place (2026-09-21).** `docs/LANGUAGE.md` §3 owns
   it; `ARCHITECTURE.md` §1.1 point 4 now links to it and no longer restates it.
   `test_architecture_points_at_the_specification` fails if the table comes back.
3. ✅ **Scientific interoperability, tested (completed 2026-09-21).** The README promises that
   ER2 numbers pass into NumPy, SciPy, pandas and Matplotlib, and nothing in `tests/` imported
   any of them. `tests/compat/test_scientific.py` now covers all four, 16 tests. NumPy and
   Matplotlib were done 2026-09-20; pandas and SciPy on 2026-09-21, which meant adding both to
   the dev group (NumPy needs no entry — all three require it).

   The asymmetry NumPy turned up runs through the whole stack, and each library answers it
   differently: `Integer` subclasses `int`, so **every** library gives it a real integer dtype;
   `Rational` is not a machine number, so NumPy and pandas keep it in an **object array** — and
   pandas keeps the arithmetic exact, `1/2 + 1/3` summing to `5/6` — while **SciPy's ufuncs
   reject it outright with `TypeError`**, having no object fallback. The escape hatch is the
   documented one, `float(...)`. ARCHITECTURE §1.1 point 5 states it.

   Two corrections to what this task previously claimed. Matplotlib was **already** covered, not
   pending. And these tests have no CI job of their own: they run in the ordinary `test` job,
   because the libraries are in the dev group that `uv sync --locked` installs.

   Found and fixed while writing it: the Matplotlib guard was a module-level `importorskip` in
   the *middle* of the file, which aborts the import and takes every test with it — with
   Matplotlib blocked, the file collected **zero** tests, including the six that only need NumPy.
   Each library is now guarded by its own fixture, verified by blocking each of the three in
   turn.
4. ✅ **Every difference in the specification has a test that would fail if it changed.**
   `tests/test_language_spec.py` (2026-09-21) adds the rules that had no test of their own:
   precedence and associativity of `^` and `^^` at the value level, the closure rule and the
   boundary where it stops (`sum([1, 2])` is an `Integer`, `len(lst)` is an `int`), symbol
   semantics, that the prelude never shadows a user name, and that a traceback points at the ER2
   line. Two tests guard the specification itself: the §3 table must keep exactly its eight rows,
   and every test Appendix B cites must exist.

   The acceptance is made executable by the `COVERAGE` table in that file, which maps each of the
   **85 rules** to the test file that exercises it. Three tests keep it honest: every rule the
   document defines must have an entry, every entry must name a file that exists, and the only
   rules allowed to have none are the five of §12 — the stability policy, which promises how the
   project will behave rather than stating what the language does. A rule added to the
   specification without deciding how it is checked fails the suite.

**Acceptance: ✅ met (2026-09-21).** `docs/LANGUAGE.md` states the translation algorithm in
enough detail to reimplement it — the two passes and their order, the token-adjacency rules for
`^^` and `5r`, the four conditions that make `sym` a statement, the `case`-pattern exclusion, the
error and line-number rules — with the grammar of the additions in Appendix A. All 85 rules are
mapped to tests, and the mapping is enforced by the suite rather than by review.

## M8 — 1.0: Stable language and release

Decided with the user on 2026-09-21: **0.7 is cut and released first**, and 1.0 follows once the
site and the policy have been in the wild. 1.0 means freezing, and freezing an API that has never
been installed by anyone would be a guess.

**Tasks:**

1. ✅ **0.7.0 cut (2026-09-21).** The version had sat at 0.4.2 while M5, M6 and M7 accumulated
   under **Unreleased**; 0.7.0 consolidates all three. PyPI metadata added (keywords, classifiers,
   `Documentation`/`Changelog` URLs; no `License ::` classifier, which PEP 639 forbids beside the
   SPDX `license` field). The README's 19 relative links became absolute, because the README *is*
   the PyPI description and PyPI does not resolve relative paths — they would have been 19 dead
   links on the project page.
2. ✅ **The release is prepared, not published** (user's decision). `docs/RELEASING.md` is the
   checklist; `make dist` builds. The upload is run by the maintainer, because it is irreversible:
   a version can be yanked but never replaced, and the name is claimed for good. Verified here:
   `twine check` passes on both artifacts, and the wheel installs into a clean 3.12 venv and runs
   ER2 with PARI and SymPy. The name `er2` was free on PyPI on 2026-09-21.
3. ✅ **Stability policy (`docs/STABILITY.md`).** What is stable (the language, the number model,
   the 87 prelude names, the predefined symbols, the `er2` command, `.er2` imports) and what is
   not (`pari.<name>`, `er2.oeis`, printed forms, backend routing, everything private,
   performance). The deprecation process is concrete: announce, warn with `DeprecationWarning`,
   wait two minor releases and six months, remove only in a major — with one exception, a
   mathematically *wrong* answer, which is a bug and not an API.
   `tests/test_stability.py` pins the surface, so adding or removing a public name fails the
   suite until it is done on purpose. Checked by simulating an added name.
4. ✅ **Documentation site (`site/`, Quarto → GitHub Pages).** The prose pages include
   `docs/*.md` with `{{< include >}}` rather than copying them, so the site and the repository
   cannot drift. `site/index.qmd` **executes real ER2 on the er2 kernel as it renders**, which is
   the point: the site that documents ER2 is built by ER2. All six pages render, every cell is
   labelled `er2` and none `python` (D9 holds here too).
   `site/doc-links.lua` rewrites the included documents' repository-relative links to site pages
   or to GitHub — the documents stay correct on GitHub and the site gets working links.
   `.github/workflows/pages.yml` renders and deploys on every push to `main`.
   `tests/test_site.py` guards the wiring, including that every relative link in an included
   document is one the filter knows.

**Remaining for 1.0**, in order. Only item 3, the freeze, is still open:

1. ✅ **0.7.0 published, 2026-09-26.** The maintainer pushed the tag `v0.7.0` (on `19f26e5`,
   `main`) and the trusted-publisher workflow (task 4) uploaded it: *Check and build* and
   *Upload to PyPI* both succeeded, in 1 min 27 s. The GitHub release "ER2 first release" is
   attached to the tag. **Verified from PyPI the same day**: `er2` 0.7.0 is the only version,
   and `uv run --isolated --with er2==0.7.0 er2 t.er2` runs a program that factors a
   polynomial, calls PARI (`phi`) and prints an exact `Rational`. **Found while checking**: the
   `pypi` environment on GitHub has *no* required reviewer (`protection_rules: []`), so the
   upload started 3 s after the build with nobody approving it. Nothing went wrong this time,
   but the approval that task 4 and `docs/RELEASING.md` describe does not exist yet — see
   item 5.
2. ✅ **Pages enablement, fixed 2026-09-22.** The first run of the workflow failed with
   `Get Pages site failed ... Not Found`: Pages was not switched on for the repository. Rather
   than leave a manual click as a prerequisite, `actions/configure-pages` now gets
   `enablement: true` and turns Pages on itself on the first run — the `pages: write` permission
   the workflow already declares is what allows it. The repository is public, so Pages is free;
   the earlier note here about needing a paid plan applied only to private repositories and was
   misleading. **Verified live on 2026-09-22**: the `update pages` run succeeded, the repository
   reports `build_type: workflow`, and all six pages of <https://oeistools.github.io/ER2/> return
   200, with the index's executed cells labelled `er2` and free of tracebacks. The
   `Documentation` URL in `pyproject.toml` and the site link in `README.md` now resolve.
3. **Freeze**, and say so in `docs/STABILITY.md` (it is written as in force at 1.0) and in the
   `CHANGELOG.md` versioning table.
   **Review before freezing (2026-11-27).** Freezing is for good, so what 1.0 would freeze was
   read against the code. Five points need the user's decision; the rest of `docs/STABILITY.md`
   (S1–S7, N1–N6) matches the code as it is:
   - **`5r`** has changed nothing since D22 (every integer is an `int`). Frozen, it stays as
     dead syntax forever; deprecated in 0.9, it can go before 1.0.
   - **`Integer`** is in the prelude and in LANGUAGE.md §5.1 only for code written before D22.
     Frozen, it is a public type no ER2 code makes; alternatively it leaves the prelude (it
     stays importable from `er2`).
   - **Draft names**: `phi`, `mu` and `bigomega` are still marked *draft name* in
     `er2/data/pari_functions.csv`. 1.0 makes them final.
   - **The Python API.** STABILITY N5 calls `er2.prelude`, `er2.session` and `er2.preparser`
     private, but 0.8.0's type hints (`py.typed`) present `er2.prelude.namespace` and
     `er2.session.run_file` as what Python code imports. Either the public Python API is the
     top-level `er2` (`preparse`, `latex`, `show`, `Integer`, `Rational`) plus `er2.runtime`, or
     those functions become stable too.
   - **Real users.** The condition for 1.0 was that 0.7.0 had been used. On 2026-11-27 the
     repository has 2 stars, no forks and no issues: no outside feedback yet.
   **Decided the same day (the user):** `5r` deprecated in 0.9 and removed in 1.0; `Integer`
   deprecated in the prelude and removed from it in 1.0 (still `from er2 import Integer`); the
   stable Python API is `er2` plus `er2.runtime` (STABILITY S8); `phi`, `mu`, `bigomega` final;
   1.0 waits for users. **Done:** both deprecations warn (`FutureWarning`, LANGUAGE.md §3.4 R4,
   §5.1 R4–R5, tests in `tests/preparser/test_preparser.py`), STABILITY S1, S3, S8 and §4, and
   the CSV notes. Left for 1.0: delete `5r` from the preparser and `Integer` from the prelude.
4. ✅ **Trusted-publisher workflow, decided and added 2026-09-22** (user's decision: yes).
   `.github/workflows/release.yml` runs on a `v*` tag. The `build` job has no publishing rights.
   It checks that the tag matches `pyproject.toml` and that the commit is on `main`, runs ruff
   and the suite, builds, runs `twine check`, and runs the wheel in a clean 3.12 venv against
   the expected output. The `publish` job is the only one with `id-token: write`. It runs in the
   `pypi` environment, whose required reviewer is the human step, and uploads with
   `pypa/gh-action-pypi-publish`, with no token. `actionlint` is clean, and
   `tests/test_release.py` guards the permissions, the ordering and the smoke test's expected
   output; planting a regression in either was checked to fail it. What is left is the
   maintainer's one-time setup (`docs/RELEASING.md`): the pending publisher on PyPI and the
   `pypi` environment on GitHub. Until both exist, a pushed tag builds and then fails at the
   upload, harmlessly.
   Both were set up before 2026-09-26, when this workflow published 0.7.0 (item 1).
5. ✅ **The `pypi` environment has a required reviewer, 2026-09-26.** Set by the maintainer and
   checked through the API: `protection_rules` holds a `required_reviewers` rule, so an upload
   now waits for approval as task 4 intended. Not set, and optional: a deployment-tag rule
   `v*` (the workflow already runs only on `v*` tags from `main`), and administrators may
   still bypass the approval.
6. ✅ **0.8.0 prepared, not published (2026-11-27).** The speed work (D22–D24, faster rationals
   and matrices), the better REPL and error messages, and the documentation of the last weeks
   are cut under **[0.8.0]** in the changelog; `pyproject.toml` and `CITATION.cff` say 0.8.0.
   Checked as `docs/RELEASING.md` asks: `make check` (833 pass), `make dist`, `twine check`, and
   the wheel run in a clean 3.12 venv. No tag and no upload: the user decided not to publish to
   PyPI for now. Publishing is then steps 8–9 of the checklist, by the maintainer.
   **Tagged the same day (the user's choice):** `v0.8.0` and a GitHub release with the wheel and
   sdist; the tag's *Release* run passed its checks and waits at the `pypi` approval, which
   is the only step left to publish.
7. ✅ **0.10.0 prepared (2026-12-06), on PyPI (2026-12-07).** SymPy optional (D34), calculus on PARI
   (D35, D36), FLINT and batch evaluation (D37), `oo` (D38), `log`/`atan` antiderivatives
   (D39) and `simplify` (D40) without SymPy, cut under **[0.10.0]**; `pyproject.toml` and
   `CITATION.cff` say 0.10.0, dated 2026-12-06 (`1913e93`). Checked as `docs/RELEASING.md`
   asks: `make check` (2693 pass, no warnings), `make dist`, `twine check`, the wheel and the
   sdist in clean 3.12 venvs without SymPy, the wheel with `[sympy,flint]` on 3.14, and the
   *Release* workflow rehearsed on `main` (green, stopped before the upload). No tag: the
   maintainer tags `v0.10.0` and approves the `pypi` deployment. Published 2026-12-07: the
   maintainer tagged `1913e93`, and the *Release* workflow built and uploaded it.

**State at the end of 2026-09-21** (all of it committed, nothing in flight): 768 tests pass and
3 skip, ruff is clean, `dist/` holds the built 0.7.0 sdist and wheel ready to upload, and
`uv.lock` is in sync — its only change is the version, because pandas and SciPy had already
entered the lock with M7. `uv sync --locked` resolves on 3.12, 3.13 and 3.14, so the CI matrix
is safe now that the tests import pandas and SciPy. The tracked tree was reviewed file by file:
114 files, nothing surplus, no generated artefact committed. `make clean` now also clears
`site/_site` and `site/.quarto`, which it did not know about.

**Acceptance:** `pip install er2` works from PyPI, the site is live, `docs/STABILITY.md` is in
force, and the syntax and public API are frozen.

## Backlog — from a review of the repository (2026-09-26)

An outside review of the repository listed 21 suggestions; each was checked against the code
before it went here. None is scheduled yet, and none may change the language: anything that
would touch the LANGUAGE.md §3 table needs the user's decision, and 1.0 waits for real users of
0.7.0 anyway (M8). Fixed on the spot: the package claimed `Operating System :: OS Independent`,
but cypari2 has no Windows build and CI tests Linux only, so the classifiers now declare Linux
and the README has a platform table (CHANGELOG, Unreleased).

**Release and packaging**

1. ✅ **Run the release smoke test on 3.12, 3.13 and 3.14.** `release.yml` installs the built wheel
   in a clean venv on 3.12 only; CI tests the source on all three, but not the artefact users get.
   **Done 2026-11-27:** `release.yml` runs the built wheel on 3.12, 3.13 and 3.14, and a new
   `wheel` job in `ci.yml` builds and runs it on all three on every push, so a file left out
   of the wheel shows before a release. Checked locally first: green on the three.
2. ✅ **`er2/py.typed`**, so type checkers read ER2's annotations. Only after checking that the
   public API (the `PRELUDE_NAMES` of `tests/test_stability.py`) is annotated: the marker is a
   promise that the hints are worth reading.
   **Checked 2026-11-27:** none of the 67 public functions is annotated (two return
   annotations in all of `er2/`), so the marker waits. Annotating dispatch functions honestly
   means unions of ER2 values and SymPy expressions; worth doing only if users ask for it.
   **Done 2026-11-27 (the user's choice), for what a type checker can see:** the prelude's
   functions are made at import time (`dispatch.FUNCTIONS`, `_public`) and reach ER2 programs
   through the namespace, so no checker sees them; what Python code imports is annotated
   (`er2.preparse`, `latex`, `show`, `Tex`, `Rational`, `exact_div`, `compile_er2`, `prelude`,
   `session`, `importer`). Results that depend on the arguments are `Any`, not invented unions.
   The annotations are never evaluated (`from __future__ import annotations`, a
   `TYPE_CHECKING = False` block), so startup is unchanged. `tests/typing/usage.py` pins the
   types with `assert_type`; the `wheel` job of CI checks it with `mypy --strict` against the
   installed wheel. **The runtime classes too, after 0.8.0 (the user's choice):** `Mod`,
   `Factorization`, `GF` and `FiniteFieldElement`, `NumberField`, `PrimeIdeal`, `Qfb`,
   `DirichletSeries`, pinned in the same file. Not annotated: `dispatch` and the backends.
3. ✅ **Test macOS in CI**, so the README's platform table can move macOS from *experimental*
   to *supported* and `pyproject.toml` can declare `Operating System :: MacOS`. cypari2 has
   macOS wheels (x86-64 and arm64); what is missing is ER2's own run on them.
   **Done 2026-09-26:** the `test` job of `ci.yml` runs on `macos-latest` too, for 3.12–3.14.
   The first run (`44d8fb2`) was green on all three, on a macOS 26 arm64 image, with the same
   766 passed and 12 skipped as Ubuntu, so no test is skipped for being on macOS. The README
   now lists *macOS (Apple Silicon)* as supported and `pyproject.toml` declares
   `Operating System :: MacOS`. Intel was first left untested on the belief that GitHub had
   no Intel runners left; it does (`macos-15-intel`, a standard runner, free for public
   repositories), so the matrix now includes it. Its first run (`9d2f0a8`) was green on
   3.12–3.14, again 766 passed and 12 skipped, so the README lists macOS as supported on
   both, in one row.
4. ✅ **`er2 --info`** for bug reports: the versions of ER2, Python, SymPy, cypari2 and libpari in
   one place. `er2 --version` already exists and prints ER2's alone.
   **Done 2026-11-25:** also the platform; SymPy's version comes from its metadata, so the
   command does not load SymPy (`tests/test_cli.py` checks both). The bug-report template and
   CONTRIBUTING now ask for `er2 --info`.
5. **Windows.** Not supported today (README, platform table), because `cypari2` has no Windows
   wheel. PARI is not the
   obstacle, and neither is `cysignals` any more: 1.12.6 ships `win_amd64` and `win_arm64`
   wheels. ER2 itself needs no Windows wheel, since its own wheel is pure Python
   (`py3-none-any`); only the PARI extension does. Two routes:
   - **Upstream (preferred, chosen by the user 2026-09-26):** Windows wheels for cypari2
     itself. ER2 changes nothing and keeps one PARI (2.17) everywhere. The work exists as a
     **draft PR, [cypari2#186](https://github.com/sagemath/cypari2/pull/186)** "Make it
     compile on Windows" (tobiasdiez), stalled: last commit 2025-10-01, now conflicting with
     `main`, whose build system changed since (#188, merged 2026-01). State as of 2026-09-26:
     it compiles with MSVC (the `#define long long long` clash solved as CyPari does), but
     crashes at run time, because on Windows PARI builds only as a *static* library, so each
     Cython extension embeds its own uninitialised copy; a shared `libpari` DLL is the open
     problem, raised on the PARI mailing list. Its CI: Linux and macOS green, all four Windows
     jobs red. ER2's part is to follow it, and to offer ER2's suite as a downstream test once
     a Windows wheel exists; the fix itself is C/MSVC work in PARI and cypari2.
   - **CyPari** (`cypari` 2.5.6, SnapPy's stand-alone fork, `win_amd64` for CPython 3.9–3.14),
     chosen by platform marker (`cypari; sys_platform == 'win32'`). **Measured on Linux,
     2026-09-26**, by running the suite with a stand-in `cypari2` that re-exports
     `cypari._pari`: **751 passed, 3 failed, 3 skipped**, no crash (notebooks not run). It
     needed one bridge: 42 functions ER2 binds are not methods of CyPari's `Pari` (4 in the
     prelude: `ispower`, `isprimepower`, `issquare`, `sqrtint`), and CyPari's `Gen` methods
     of those names return other conventions (`ispower(10)` is `(1, 10)`, not `0`); calling
     GP for a missing name (`pari("ispower")`) gives GP's, as cypari2 does. What remains:
     13 functions do not exist in its PARI 2.15.4 (`polfromroots`, `qfcvp`, `ellisisom`, …;
     all `pari.<name>`, none in the prelude), and `pari.factorial(5)` returns the integer
     `120` where cypari2 returns the real `120.000…`. Loading cypari and cypari2 in one
     process aborts, so they must never be installed together.
   Costs of the CyPari route, each the user's decision: a second runtime dependency (CLAUDE.md
   allows `sympy` and `cypari2`), an older PARI on one platform with a list of known
   differences to maintain, and a Windows CI job (`windows-latest`), without which Windows
   would only move from *not supported* to *untested*.

**The REPL and errors**

6. ✅ **A better REPL.** `er2` is a `code.InteractiveConsole` (`er2/session.py`) and does not
   import `readline`, so history and line editing should be checked first; then help (`?`) and
   timing. Keep it Python's console underneath, not a new one.
   **Done 2026-11-27 (the user's choice), still `code.InteractiveConsole`:** on a terminal,
   readline with Tab completion of the program's names and a history kept in
   `$XDG_STATE_HOME/er2/history` (`~/.local/state/er2/history`); `name?` prints the signature
   and the docstring (REPL only, as in IPython; never in `.er2` files). Timing is left to
   Jupyter's `%time`, rather than a REPL-only syntax. Tested on a real terminal (pty).
7. ✅ **ER2-specific error messages**, with the ER2 source line and a caret. `ER2Warning` exists in
   the preparser; the question is where Python's own `SyntaxError` reaches the user unexplained,
   which needs measuring before designing.
   **Done 2026-11-26 (user's choice), for `er2 file.er2` and the REPL:** measured on typical mistakes, then
   (1) a syntax error shows only the program's line and caret, as `python file.py` does (it
   showed `preparser.py` and `ast.py` frames); (2) an unclosed bracket or string gets Python's
   own message on the line where it opens ("'(' was never closed") instead of "unexpected
   EOF" on the last line; (3) a runtime error stops at the user's last frame, without ER2's
   runtime, SymPy, cypari2 or the standard library under it; (4) PARI's `TypeError`s use the
   ER2 name (`phi()`, not `eulerphi()`); (5) `factor(f, modulus=n)` with `n` not prime is a
   `ValueError` that says so (it was SymPy's "zero divisor"). Tests:
   `test_error_messages_show_only_the_program`.

**Documentation**

8. ✅ **"ER2 for a Python programmer" as one table**: `1/3`, `2^100`, `sym x`, `factor(360)`,
   side by side in Python and ER2. It is the §3 table seen from the user's side (§1.4).
   **Done 2026-11-27:** *Python and ER2 side by side* in `site/start.qmd` (each row checked by
   running it in both); the start page and the home page no longer describe integers as
   `Integer` and `5r` as the plain `int` (outdated since D22).
9. ✅ **ER2 compared with Python, SymPy, SageMath and PARI/GP**: a technical page, not marketing,
   stating what each one is for and where ER2 stops.
   **Done 2026-11-27:** `docs/COMPARISON.md`, the site page *Compared*; its figures come from
   `docs/BENCHMARKS.md`.
10. ✅ **"Ten programs in ER2"**: Mersenne primes, factorization, `phi`, `mu`, algebra, calculus,
   a matrix, a finite field, a series, the OEIS; golden-tested like `tests/examples/`.
   **Done 2026-11-27:** `examples/ten/` (`01_mersenne.er2` … `10_number_field.er2`, with a
   `README.md`), outputs in `tests/examples/ten/`. The OEIS program became a number field
   (Q(sqrt(-5))): OEIS functions need the network and `er2[oeis]`, and tests never use the
   network.
11. ✅ **A short architecture overview** (one or two pages, the pipeline diagram of ARCHITECTURE §2)
   for new contributors, pointing to ARCHITECTURE.md for the decisions.
   **Done 2026-11-27:** `docs/OVERVIEW.md` (pipeline, module map, where a change goes, the rules),
   linked from CONTRIBUTING and the README; ARCHITECTURE §2's diagram updated for D22 and D24.
12. ✅ **A searchable function reference.** `docs/PARI_FUNCTIONS.md` is generated and large; the
    site could offer it by topic, without editing the generated file.
    **Done 2026-11-27:** the site's *PARI reference* has a search box (every word must match a
    name or the description; "only what ER2 exposes" hides the `python` rows; empty topics are
    hidden; `?find=eulerphi` links to a search), on top of the included generated file. It
    showed that `kill`'s description (TeX quotes, ``undefined'') had cut "Programming in GP" to
    59 of its 126 rows: the generator now escapes backticks.

**Tests and tooling**

13. ✅ **Property-based tests** of mathematical invariants (`factor` reconstructs `n`,
    `expand(factor(f)) == expand(f)`). Hypothesis would be a new dev dependency, which needs the
    user's agreement (minimal dependencies, CLAUDE.md).
    **Done 2026-11-27 (the user agreed):** `hypothesis` in the dev group only, and
    `tests/test_properties.py`: `factor(n)` multiplies back to `n` with prime factors, `phi` is
    multiplicative, the divisor sums of `mu` and `phi`, exact `/` and `**` against `Fraction`,
    `Mod` as a ring homomorphism, `factor(f)` expands back to `f`, and `det(A*B) = det(A)*det(B)`.
    Inputs stay small (numbers below 10^12, degree 6, 3x3) so no case is slow (D7): 3 s in all.
14. ✅ **Benchmark regression in CI**, from `benchmarks/run.py`, allowing for the noise of shared
    runners (§1.5: only end-to-end figures count).
    **First step done 2026-11-25 (user: «tests that rate the speed of different calculations
    as a reference for the improvements»):** `make bench-baseline` saves every time in
    `benchmarks/baseline.json` (with machine and versions) and `make bench-compare` measures
    again and prints `now / baseline` per benchmark and its geometric mean. Two new groups:
    calculus and series (`expand`, `diff`, `integrate`, `series`, `limit` against SymPy) and
    exact rationals and large integers (against `fractions.Fraction` and `int`). The baseline
    is this laptop's: compare on the same machine. **Done 2026-11-26:** the `benchmarks` job of
    `ci.yml` runs `--quick` and writes the report to the job summary; it never fails a build.
15. ✅ **Editor support**: a TextMate grammar for `.er2` (VS Code), from the same rules as
    `examples/er2.xml`. Probably a sibling repository, as ER2-ENGINE is for Quarto.
    **Done 2026-11-27 (the user's choice):** [ER2-VSCODE](https://github.com/oeistools/ER2-VSCODE),
    a sibling repository. Python's grammar plus the ER2 rules (`sym`, `^` as power, `^^`, `5r`),
    injected so they apply inside brackets too and never in strings or comments; grammar tests
    with vscode-tmgrammar-test; CI builds the `.vsix`. Not on the Marketplace yet.

16. ✅ **Performance targets** (from an outside review of 2026-11-25). **The user's goal
    (2026-11-25): ER2 faster than Python, and not much slower than PARI/GP.** First step done
    the same day: rational `+ - * /` build the result directly with `fractions`' own algorithms
    (`a + b` from ×3.1 to ×1.8 of `Fraction`, `tests/test_rational_fast_path.py` checks the results
    are identical). Next:
    lower the startup cost (×5.87 without SymPy, ×21.80 with it), the cost of
    elementary `Integer` operations (`a + b` ×8.22, the numeric loop ×13.78) and the
    SymPy ↔ PARI conversions — never at the cost of exactness or of Python compatibility.
    Each change is measured with `make bench-compare` against item 14's baseline.
    **Status 2026-11-26** (targets and history: `docs/PERFORMANCE_ROADMAP.md`,
    `docs/PERFORMANCE.md`): integers ×1.0 of Python (D22), rationals ×1.1–1.2 of `Fraction`,
    number theory ×1.0–1.9 of cypari2, matrices and polynomials ×2–6 of cypari2 at size 20 /
    degree 48 (D23), REPL and kernel preload SymPy. Open: startup without symbols is ×3.6–4 of
    Python (target 3); what is left is mostly importing cypari2, only saved by loading PARI on
    first use (on hold).
    **Done 2026-11-27:** PARI loads on first use (D24): startup without PARI ×2.7 of Python,
    under the target of 3; rationals ×1.0–1.2 of `Fraction` (`**`, `-`, `abs` faster than it);
    `kernel` of a 10x10 matrix ×9.8 (was ×14.9). Measured and rejected: gmpy2, SymEngine,
    mypyc and a Cython-compiled SymPy (`docs/PERFORMANCE_ROADMAP.md`).

**Not taken, and why**

- *Publish 0.7.0, create the GitHub release, fix the README's "not on PyPI yet", add
  `er2 --version`*: done.
- *Differential testing of PARI against SymPy*: already a rule (CLAUDE.md, "Same answer from
  both backends"), with random-input tests for `factor` and linear algebra.
- *Test on Windows* as proposed: nothing to test while cypari2 has no Windows build; Windows
  support itself is item 5.
- *Make `_x` the preferred symbol syntax*: a language change (LANGUAGE.md §3), not a backlog
  item. Only on the user's decision.
- *A "mathematical API" layer between ER2 and its backends*: it exists; it is `er2/dispatch/`
  and the rule that the backend is unobservable (ARCHITECTURE §3).

## Backlog — from an outside review of the code (2026-12-01)

An outside review of `main` at `ce5e332` proposed five improvement milestones. Checked against the
repository, nine items are kept; the rest were already done (benchmarks in CI with
`continue-on-error` on purpose, item 14; property-based and PARI/SymPy differential tests, item 13
and a project rule; performance work, item 16 and 2.0). Upper bounds on the dependencies were
rejected: in a library they break users' installs, and the lock file already makes development
reproducible. CodeQL was rejected too: little to find in a mathematics library.

1. ✅ **Type-check ER2 itself.** Done 2026-12-01: the 33 errors are fixed, without changing
   behaviour, and `make typecheck` (`[tool.mypy]` in `pyproject.toml`) runs in `make check` and in
   CI's lint job. Before, CI only checked that an outside program can use ER2's annotations
   (`py.typed`). `--strict` (1585 errors) is not a goal.
2. ✅ **Test the minimum dependency versions.** Done 2026-12-01: the CI job *Minimum dependency
   versions* installs the lower bounds of `pyproject.toml` over the locked environment. It found
   that cypari2 2.2.0–2.2.2 (PARI 2.15.4) fail 13 tests, so the bound is now `cypari2>=2.2.3`.
3. ✅ **Dependabot and pinned actions.** Done 2026-12-01: `.github/dependabot.yml` updates GitHub
   Actions and `uv` (pyproject.toml and uv.lock) weekly, and the five actions of `release.yml`,
   which publishes to PyPI, are pinned by commit SHA with their version in a comment.
   **Removed 2026-12-03** (the maintainer): Dependabot's pull requests made the bot appear
   among the contributors. Security alerts stay on; actions (pinned by SHA in `release.yml`)
   and `uv.lock` are updated by hand, in commits of the maintainer.
4. ✅ **Threads.** Done 2026-12-01: `docs/STABILITY.md` N9. The PARI state is global and nothing locks it. Document that ER2 is not
   thread-safe, as cypari2 is not, rather than adding locks.
5. ✅ **Trusted `.gp` files.** Done 2026-12-01: the README, beside the GP functions. Say in the documentation that a `.gp` file loaded by ER2 runs as code in
   PARI, so it must come from a trusted source.
6. ✅ **Coverage.** Done 2026-12-01: `make coverage` (`pytest-cov` through `uv run --with`, not a
   new dependency) lists, per file, the lines no test runs. 89 % overall on 2026-12-01; the
   lowest, `__main__.py`, `session.py` and `kernel.py`, are run by their tests in a subprocess,
   which the measurement does not follow. No minimum percentage.
7. ✅ **One module for private interfaces.** Done 2026-12-01: `er2/_sympy_internals.py` holds
   SymPy's `Matrix._rep` (three call sites) and `_keep_coeff` (four), each with its fallback.
   `Fraction`'s internals stay in `er2/runtime/numbers.py`: they are the hot path of rational
   arithmetic, where one more call costs time.
8. ✅ **Split the two largest modules.** Done 2026-12-02: `er2/backends/pari_backend/` (10
   modules) and `er2/dispatch/` (8 modules), none over 330 lines; each package re-exports every
   name, so no import changed. Benchmarks before and after: see the CHANGELOG. `backends/pari_backend.py` (60 KB) and `dispatch.py` (36 KB)
   become packages by area, without changing the public API or the imports, with the benchmarks
   run before and after.
9. ✅ **`pip-audit` in CI** for the published dependencies. Done 2026-12-01: the *Dependency
   audit* job checks the runtime dependencies at the versions `uv.lock` pins.

## Backlog — from a second outside review (2026-12-02)

Kept from a review of the code and the benchmarks. Already in place or decided, and so left
out: splitting the two largest modules (the review of 2026-12-01, item 8), property-based and
PARI/SymPy differential tests (items 13 above and a project rule), removing `5r` and `Integer`
from the prelude in 1.0 (M8, decided 2026-11-27), faster matrix conversion (measured and left
as it is, PERFORMANCE_ROADMAP), and a rule object for the dispatch table (no measured problem).

1. ✅ **Startup misses its target.** Done 2026-12-02: the predefined symbols `_x`… started PARI
   in every program; made only for code that names them, a program of plain numbers takes 63 ms
   (×2.81, was 97.9 ms, ×3.95). A program that calls PARI stays at ×4.24 (PERFORMANCE_ROADMAP,
   *Open* 3).
2. ✅ **`er2 --trace-backend`** (done 2026-12-02, `er2/_trace.py`), a diagnostic option: for each dispatched call, which backend ran
   it (PARI or SymPy) and how long the conversions and the computation took. A debugging aid
   only: routing stays outside the language (LANGUAGE.md §7 R2, STABILITY N4).
3. ✅ **Test the sdist too** (done 2026-12-02: the `wheel` job of CI and the release build). CI and the release workflow install the wheel only; install the
   `.tar.gz` in a clean environment as well and run ER2 on it.
4. ✅ **D33: what the dispatcher shows and checks** (done 2026-12-03,
   `docs/DISPATCH_PROPOSAL.md`): `docs/DISPATCH.md` generated from the table, and `er2
   --check-backends`, which compares every implementation that accepts a call. All the
   examples run with no disagreement.

## Backlog — from a third outside review (2026-12-03)

A review of the conversions, the dispatch and the matrix code, with proposals PERF-001 to
PERF-008. Measured before acting (2026-12-03, Python 3.14):

1. ✅ **CI failed on Python 3.12 and 3.13** since 2026-12-02: `importlib.abc` loads `pathlib`
   there, so `test_running_a_program_does_not_load_pathlib` failed. `_lazy` no longer imports it.
2. ✅ **PERF-002, dispatch of symbolic matrices.** The review blamed the scan of the entries;
   measured, the place of the symbol changes nothing: the time was `atoms()` and
   `is_rational_function()` on every number. Numbers and symbols now answer at once: `det`
   dispatch 575 → 40 us at 10x10, 5.1 → 0.3 ms at 30x30.
3. ✅ **PERF-001, Q matrices to PARI** as one GP text: 151 → 127 us at 10x10 (the review
   expected more; the rest is reading SymPy's entries). Tested against entry-by-entry
   conversion with signs, 30-digit numerators, 25-digit denominators and empty shapes.
4. ✅ **Edge cases of the review's risk table**, run through `er2 --check-backends`: empty
   matrices (0x0, 0xn, nx0), negative fractions, large denominators, rank-deficient matrices.
   No disagreement once kernel bases are compared echelonized, as `kernel()` returns them (the
   check compared raw bases; fixed).
5. ✅ **PERF-003, kernel without the second echelon pass.** The Python pass was 60-80 % of
   `kernel()`. PARI now returns the echelon basis (`M[, c]^-1 * M`, with `c` the pivot columns
   from `matindexrank`, checked to be the leftmost ones; otherwise the old pass runs): 10x10
   rank 6, 725 -> 473 us; 20x20 rank 10, 5.2 -> 2.0 ms. Same basis on 300 random matrices.
6. ✅ **PERF-004, number-theory functions in one GP call** (`dedekind_psi`, `piltz_tau`,
   `unitary_sigma`, `jordan_totient`). One GP closure each instead of a Python loop over
   `factor(n)`: 2-4 times faster for n = 720720 (e.g. 22.7 -> 5.3 us), 1.3-2 times for 15-20
   digit numbers, where factoring dominates. Same values for n < 200, k from -3 to 5.
7. ✅ **PERF-005, polynomial conversions.** The worst ratio to cypari2 in BENCHMARKS.md was
   `factor` mod 7 at degree 12 (×17). Three costs: `free_symbols` of a sum, recomputed on
   every access (read once now, the symbol handed to `factor_polynomial_mod`); the factors
   rebuilt with `c * x**i` (now `Mul`/`Pow` directly, the same expression, ×3 faster); and a
   SymPy `>` in `_term`. 434 -> 218 us under the same load; same answers as SymPy on 373
   random polynomials. Measured and left as they are: integer matrices to PARI (10x10: 50 us,
   of which 41 us is GP reading the text; packing the entries into one integer gave 44 us
   with a GP loop, not worth it) and `phi`/`sigma` (about 5 us over PARI, spread over the
   dispatch layers). **PERF-006 to PERF-008** (a selective cache, compiled numeric
   evaluation, a native backend): not planned until a benchmark shows the need.
8. ✅ **ER2-ENGINE in this repository's docs** (accepted by the maintainer, done 2026-12-03):
   `docs/QUARTO.md` and the site's Quarto page (the docs folder is flat, so not
   `docs/integrations/`), with the compatibility table, and the `engine` job of CI, which
   renders the engine's examples with each commit. The engine stays in its own repository.
9. **Regenerate `docs/BENCHMARKS.md`** after these changes (`make bench`).


## 2.0 — Deep CPython integration (long term)

Only once the syntax is stable: a fork of CPython with native `sym` and `^` in the PEG grammar.
Revisit this only if the preparser shows real limits.

Ideas for 2.0 from the review of 2026-12-02, not planned work: an intermediate representation of
ER2's own between the language and the backends (fewer conversions, room for other engines); a
common protocol for the mathematical values (`to_pari`, `to_sympy`, `latex`…); and FLINT or NumPy
as backends where they are measured to help.

---

## Decision schedule

| ID  | Topic                                  | Needed by | Status                                              |
| --- | -------------------------------------- | --------- | --------------------------------------------------- |
| D1  | `^` as power                         | —        | ✅ resolved (Sage model)                            |
| D2  | exact integer literals                 | —        | ✅ resolved (Sage model)                            |
| D2b | decimal literals | M1 | ✅ resolved: Python `float` |
| D3  | predefined `_x` symbols | M1 | ✅ resolved: keep, shadowable |
| D4  | `sym` as a soft keyword | M1 | ✅ resolved: start of statement only |
| D6  | canonical integer type | M1 | ✅ resolved: `Integer(int)` (spike) |
| D9  | kernelspec language | M1 | ✅ resolved: `python` |
| D11 | `x^2` in `print()` | M1 | ✅ resolved: only in ER2 sessions |
| D5  | `psi`: Dedekind or digamma           | M3        | ✅ resolved: `dedekind_psi` + `pari.digamma`, no `psi` |
| D7  | expensive factorizations               | M3        | ✅ resolved: full + Ctrl-C + `limit=`              |
| D8  | `Omega` → `bigomega`              | M3        | ✅ resolved: `bigomega`                            |
| D10 | exposure of PARI functions             | M3        | ✅ resolved: curated prelude plus `pari.`          |
| D12 | matrix type                            | M5        | ✅ resolved: SymPy `Matrix`, backend in `dispatch`; revised by D34d: ER2 `Matrix` over Z, Q, Q(x) |
| D13 | finite-field syntax                    | M5        | ✅ resolved: `GF(9)`, generator `a`, `ffinit`       |
| D14 | number-field API                       | M5        | ✅ resolved: `NumberField` class, cached `bnf`     |
| D15 | scope of 0.5                           | M5        | ✅ resolved: all of M5; number fields may slip to 0.5.1 |
| D16 | sign of `resultant`                  | M5        | ✅ resolved: the standard definition (PARI), not SymPy's |
| D17 | reduction modulo a basis             | M5        | ✅ resolved: `reduce(f, G)` returns the remainder |
| D18 | representation of a power series     | M6        | ✅ resolved: a SymPy expression with `O()`, no new type |
| D19 | representation of a Dirichlet series | M6        | ✅ resolved: a `DirichletSeries` type, not a bare list |
| D20 | scope of M6                          | M6        | ✅ resolved: series, generating functions, Dirichlet and Euler; no L-functions |
| D21 | `expand` of a quotient of series     | M6        | ✅ resolved: PARI divides; ER2's `expand` beats SymPy's here |
| D33 | what the dispatcher shows and checks | 0.9.x     | ✅ resolved: generated `docs/DISPATCH.md`, `er2 --check-backends` |

## Risks

| Risk                                                           | Impact                  | Mitigation                                                                              |
| -------------------------------------------------------------- | ----------------------- | --------------------------------------------------------------------------------------- |
| `Integer` literals slow down numeric loops                   | Performance             | M4 benchmarks; an`int` subclass keeps the fast paths; raw literals as an escape hatch |
| Libraries reject ER2 numbers (`isinstance(n, int)`)          | Ecosystem compatibility | D6 spike before writing code; compat tests                                              |
| A cypari2 wheel is missing for a new Python version            | Installation            | Pin the supported Python versions in CI; cypari2 can build from source                  |
| The`functions_basic` struct layout changes in a PARI upgrade | Table generator breaks  | The script checks the layout and fails loudly; re-check after each cypari2 bump         |
| Pasted Python code that uses`^` as XOR                       | Silent wrong results    | Preparser warning; document the difference; keep such code in`.py` modules            |
| Changes in the ipykernel or Quarto APIs                        | Notebook support breaks | Notebook tests in CI                                                                    |
