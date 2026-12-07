# The backend contract

What an implementation of a mathematical operation must do to be one of
ER2's, whichever engine computes it, and how that is checked. The rules
are the language's ([LANGUAGE.md](LANGUAGE.md) §7, R1–R7); this document
gathers them for whoever adds or changes an implementation, with where
each one lives in the code and which test holds it.

## The engines

| Engine | Module | Installed | Loaded |
| --- | --- | --- | --- |
| PARI (cypari2) | `er2/backends/pari_backend/`, with `pari_rational`, `pari_elementary`, `pari_closures`, `pari_printing` | always | on first use (D24) |
| SymPy | `er2/backends/sympy_backend.py` | `er2[sympy]` (D34) | on first use, through `er2._lazy` |
| FLINT (python-flint) | `er2/backends/flint_backend.py` | `er2[flint]` (D37b) | on first use |
| ER2's own code | `er2/runtime/` (`Matrix`, `RationalFunction`, `PowerSeries`, `Infinity`…) and `er2/backends/sympy_like.py` (SymPy's printing order without SymPy) | always | with the type |

## The rules

1. **One name, every type** (R1). A public function is generic; the
   engine is chosen per call, never by the user.
2. **The same answer from every engine** (R2): equal results, in the same
   type and the same normal form. With SymPy as the reference wherever it
   can answer: a PARI or FLINT route returns what SymPy returns, and a test
   compares them on random input. Agreement is `==`, then
   `simplify(a - b) == 0`, and floating point to the precision asked (D33c).
3. **Exceptions are decided, not found** (R3): exactly three (D21, D27f,
   D36a, the last extended by D39 and D41), each recorded and pinned by a
   test. A new one needs the maintainer's decision.
4. **Conversions only at the boundary** (R4). The user never receives a
   `cypari2.gen`, a `flint.fmpz` or, without asking for SymPy, a SymPy
   object; the conversions are `pari_backend/_input.py` and `_output.py`.
5. **No engine object outlives its call** (R5), except the PARI object
   inside a `RationalFunction`, an `ElementaryFunction` or a
   `PowerSeries` (D26c, D27b, D34), which survives `pari.set_stack`.
6. **An optional engine changes speed, never answers** (R6). Without
   SymPy, every call PARI or ER2 computes works and gives the same answer;
   a call that needs SymPy fails at once with a `ModuleNotFoundError` that
   names the extra. Without FLINT, PARI computes what FLINT would, with the
   same answer.
7. **The faster engine, measured** (R7). A route is added or reordered
   because a measurement says so ([ROUTES.md](ROUTES.md),
   [BENCHMARKS.md](BENCHMARKS.md)). At equal speed PARI is preferred, the
   more mature engine (D37b).
8. **Engines do not know each other.** No module in `er2/backends/`
   imports another engine's module; only `er2/dispatch/` knows them all
   (ARCHITECTURE.md §3.7).

## How an engine is chosen

`er2/dispatch/_table.py` holds `TABLE`: for each public name, an ordered
list of `(predicate, implementation)` pairs. A call runs the first
implementation whose predicate accepts its arguments.

- **A predicate decides, it does not produce** (ARCHITECTURE.md §2.1): it
  looks at types and sizes and returns a `bool`. It must be cheap (it runs
  on every call) and must not load an engine: the FLINT predicates find
  `flint_backend` in `sys.modules` once it is imported, and ask
  `flint_backend.available()`, which checks without importing.
- **SymPy is the last row** where it can answer; a SymPy row resolves only
  when chosen, so a program that never reaches it never loads SymPy.
- **FLINT rows go first**, inserted by the loop at the end of the table,
  and only for the arguments where FLINT was measured faster (such as
  `phi(n)` from 10^6 to 2^64, where FLINT's factorization is certain).
- **ER2 values** (`RationalFunction`, `Matrix`…) reach PARI through
  `_pari_route` in `er2/dispatch/_route.py`, outside `TABLE` (D33d).

## How it is checked

| Check | What it holds |
| --- | --- |
| `tests/dispatch/` | The table and its predicates (`test_dispatch.py`); the route audit runs (`test_routes.py`); SymPy loaded lazily and absent (`test_lazy_sympy.py`, `test_without_sympy.py`); FLINT's rows agree with PARI (`test_flint.py`) |
| `tests/examples/test_engines.py` | The example programs print the same in four installations: everything, without FLINT, without SymPy, PARI alone |
| `tests/properties/` | Each PARI route against SymPy on random input (Hypothesis; `make fuzz` for longer runs) |
| `tests/docs/test_dispatch_doc.py` | [DISPATCH.md](DISPATCH.md), the generated list of implementations, is current |
| `er2 --check-backends` | Runs every implementation of each call of a program and reports where answers differ: R2 on the user's own input |
| `make routes`, `make bench` | The timings behind each route ([ROUTES.md](ROUTES.md), [BENCHMARKS.md](BENCHMARKS.md)) |

## Adding an implementation

1. Measure first: the new route must be faster for the arguments its
   predicate accepts, conversions included (rule 7).
2. Write the implementation in the engine's module, converting at its
   boundary (rule 4), and the predicate in `er2/dispatch/`.
3. Add the pair to `TABLE` in the right place: before the rows it beats,
   after the ones that beat it.
4. Test that it agrees with the existing route on random input (rule 2),
   and that it behaves the same with the engine absent (rule 6).
5. `make sync-dispatch` and `make routes`, and a line in the CHANGELOG.

A new engine also needs an optional extra in `pyproject.toml`, its own
row in the table above, a fourth column in `test_engines.py`'s
installations if it can be absent, and a decision of the maintainer
before any of it.
