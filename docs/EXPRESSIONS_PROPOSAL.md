# Proposal: how ER2 represents symbolic values (`er2-expr`)

| | |
| --- | --- |
| Status | **Accepted** by the maintainer on 2026-11-29 (D26a–D26d as proposed; ARCHITECTURE §6, D26). **Step 1 done** (2026-11-29): `er2/runtime/rational.py`, `er2.config`; with the switch on, 3 tests fail, all expected (canonical form in one golden output, `sym x` is not a SymPy `Symbol`, the step-1 wrapper of the prelude functions). **Step 2a done** (2026-11-29): `er2/backends/pari_rational.py` and `dispatch._accepting_rational`; with the switch on, 2 tests fail, both expected. **Step 2b done** (2026-11-29): `collect`, `series`, `det` (from 4×4: the SymPy entries cost 0.5 ms each to convert, so SymPy wins below), the methods `.subs`, `.diff`, `.expand`, `.coeff`, `.as_numer_denom`, `.free_symbols`, and `to_pari` takes the PARI object as it is (so `Mod` and every PARI route skip SymPy); `NumberField` still keeps the SymPy form it stores (M4); same 2 expected failures. **Step 3 done** (2026-11-29): the maintainer accepted the canonical form and turned the switch on by default (LANGUAGE.md §6.2 R5, CHANGELOG "Changed"); benchmarks in `docs/BENCHMARKS.md` |
| Follows | D25 (rational expressions go to PARI), [PARI_SYMBOLIC.md](PARI_SYMBOLIC.md) |
| Measurements | `uv run python tools/expr_costs.py` (PARI 2.17.2, cypari2 2.2.4, SymPy 1.14.0) |

## 1. The question

Today every symbolic value is a SymPy `Expr`: `sym x` makes a SymPy `Symbol`, `x^2 + 1` is a SymPy
`Add`, and the dispatcher converts to PARI only for a few big operations (univariate `factor`,
matrices over Q, `resultant`, series). D25 wants the whole *rational fragment* — symbols, numbers,
`+ - * /` and integer powers — to be handled by PARI, which is 3 to 50 000 times faster there. For
that, ER2 needs to decide **what a rational expression is while it lives in a program**.

The answer has to keep ER2's rules: Python compatibility, notebooks and LaTeX, the same answer from
both backends, `docs/STABILITY.md`, and "conversions only at the backend boundary".

## 2. What the measurements say

Microseconds per call. SymPy caches results, so its `expand` of a repeated input looks free.

| Operation | SymPy | PARI | SymPy → PARI | PARI → SymPy |
| --- | ---: | ---: | ---: | ---: |
| `diff` of `(x^5 + y)/(x^2 - y)` | 93 | 5 | 1 600 | 150 |
| `gcd` of two bivariate polynomials | 1 570 | 62 | 3 050 | 150 |
| `expand((x + y + 1)^12)` (91 terms) | 4 (cached) | 0 | 3 400 | 1 270 |

| Keeping the 91-term polynomial as… | Cost to reach PARI | Cost to come back |
| --- | ---: | ---: |
| a SymPy expression | 3 400 | 1 270 |
| plain Python data (`{(i, j): coefficient}`) | 520 (as GP text) | 97 |
| a live PARI object | 0 | 0 (`deriv`: 2 µs) |

Two conclusions:
1. **Converting SymPy ↔ PARI on every call loses.** The conversion (1–3 ms) costs more than SymPy
   doing small operations itself. ARCHITECTURE §2.1 already learnt this for matrices: the time is in
   the conversion, not in PARI. Converting per call only pays for big jobs (determinants, series,
   factoring), which ER2 already routes.
2. **A live PARI object survives** `pari.set_stack` and `allocatemem`: cypari2 moves it off the
   stack. The reason for the M4 rule "no PARI object outlives its call" (§3.7) is narrower:
   an object created *inside a Python callback* run by PARI cannot be kept.

## 3. The options

**A. SymPy everywhere, convert per call** (today). No visible change. Routing more operations to
PARI would make small ones *slower* (§2), so D25 could only apply to big jobs.

**B. An ER2 type with plain Python data.** `RationalFunction` stores a numerator and a denominator
as `{exponents: coefficient}` over a fixed tuple of variables, with ER2 `Integer`/`Rational`
coefficients. `+ - *` are done in Python; `gcd`, `factor`, `diff`, `resultant`, … go to PARI through
GP text (≈ 0.5 ms in, 0.1 ms out). It keeps the M4 rule and is truly independent of both engines,
but every PARI call still pays about 0.6 ms, and Python arithmetic on large polynomials is slow.

**C. An ER2 type over a live PARI object.** The same public type as B, but it holds PARI's `t_POL`
or `t_RFRAC`: operations cost what PARI costs (microseconds). It needs the M4 rule relaxed for this
type only, with its limits pinned by tests (never created inside a callback; pickled and copied as
GP text; no PARI object ever handed to the user). The type's API mentions neither PARI nor SymPy,
so the storage could later change to B or to D without changing programs.

**D. ER2's own expression tree**, with SymPy optional (the later task "núcleo simbólico propio",
13 points). It covers transcendental expressions too, and is a project in itself. C would be its
rational layer: the leaves of a future tree.

| | A | B | C | D |
| --- | --- | --- | --- | --- |
| Speed in the rational fragment | SymPy's, or worse | ≈ 0.6 ms per PARI call | PARI's | depends on the tree |
| Visible change for programs | none | new type | new type | new types |
| M4 rule | kept | kept | relaxed for one type | — |
| Work | none | medium | medium | very large |

## 4. Recommendation: C, as the first layer of D

One new public type, **`RationalFunction`** (polynomials included), over a live PARI object, for
values built only from symbols, numbers, `+ - * /` and integer powers. Everything else stays a SymPy
`Expr`. In detail:

- **Promotion, one way only.** `RationalFunction` op `RationalFunction` stays a `RationalFunction`.
  Mixing with anything else (`sin(x)`, `sqrt(2)`, a float, a non-integer power, a SymPy object)
  becomes a SymPy `Expr` through `_sympy_()`, so every SymPy function keeps accepting ER2 values.
  It never becomes a PARI series (D25).
- **Symbols.** `sym x` makes a `Symbol`, which is a `RationalFunction` of degree 1. Each name gets
  its PARI variable once per process (the `varhigher` rule of §3.7 for reserved names). PARI's
  variable priority, which nests multivariate polynomials, is never visible.
- **Output.** Printing and LaTeX go through the SymPy form, so every existing golden output stays
  the same; that conversion happens only when something is shown.
- **Same answer.** Every routed operation (`expand`, `factor`, `gcd`, `lcm`, `cancel`, `together`,
  `collect`, `diff`, `subs`, `resultant`, `discriminant`, `series`, matrices) gets a property test
  against SymPy on random input, as `factor` and the matrices have today.
- **Equality and hashing** compare canonical forms; `==` with a SymPy expression compares after
  converting to SymPy.
- **SymPy methods** that programs call on expressions today (`.subs`, `.diff`, `.expand`,
  `.free_symbols`, `.as_numer_denom`, `.coeff`) exist on `RationalFunction` with the same results;
  any other attribute falls back to the SymPy form, with a one-time `ER2PerformanceWarning` naming
  the method.

**Steps**, each one merged only with `make check` green and the benchmarks recorded:
1. The type, arithmetic, printing, LaTeX, pickling, behind a switch (`er2.config.rational_core`,
   off by default).
2. Routing of the operations above, each with its comparison test.
3. Benchmarks in `docs/BENCHMARKS.md`; the switch becomes the default before 1.0, with a changelog
   entry that says what changes for programs that test `isinstance(v, sympy.Expr)`.

If D26c (relaxing M4) is refused, the same plan works with B; only the speed changes.

## 5. Decisions for the maintainer

| ID | Question | Proposal |
| --- | --- | --- |
| D26a | Representation of the rational fragment | C: `RationalFunction` over a live PARI object (B if D26c is refused) |
| D26b | What `sym x` returns | An ER2 `Symbol` (a `RationalFunction`); SymPy objects only after promotion |
| D26c | Relax the M4 rule for this one type | Yes, with the limits of §3 pinned by tests |
| D26d | How it arrives | Behind a switch first; default before 1.0, with a changelog entry |
