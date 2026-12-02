# Proposal: what the dispatcher shows and checks (D33)

| | |
| --- | --- |
| Status | **Proposed** 2026-12-02; waits for the maintainer's decisions D33a–D33d (§4) |
| Follows | The idea of 2026-11-27 (separate *what* is computed from *who* computes it: one operation, several implementations chosen by capability and speed, and a way to compare their results) |
| Measurements | `er2/dispatch/` at `da2d81f`; PARI 2.17.2, cypari2 2.2.4, SymPy 1.14.0 |

## 1. Why

The idea asks for three things. ER2 already has the first: a public function is an *operation*,
and `er2/dispatch/_table.py` lists, for each, the implementations that can compute it (PARI,
SymPy or ER2's own Python), each behind a predicate on the arguments; the first that accepts
runs. The backend cannot be observed from the language (LANGUAGE.md §7 R2, STABILITY N4), so
which one runs is free to change, and `er2 --trace-backend` shows it.

The other two are missing:

- **Which implementations exist** is only in the code. To know that `factor` has five, or why
  `det` goes to PARI from 4×4 on, one reads `_table.py` and the predicates.
- **"Same answer from both backends"** is a project rule checked only by the tests, on the
  inputs the tests choose. A user with a doubtful result cannot ask ER2 to compute it the other
  way and compare.

## 2. What the code and the measurements say

- `TABLE` has 69 operations; 16 have more than one implementation (`factor` 5, `solve` and
  `minpoly` 4, `det`, `charpoly`, `isirreducible` and `gcd` 3). In 10, the last one is SymPy
  accepting anything, so for those every call has a second implementation that could check it.
- ER2 values (`RationalFunction`, `ElementaryFunction`) take another route before the table:
  13 operations go to `pari_rational` and 6 to `pari_elementary` (`_route.py`); when PARI's
  version declines, the call goes on to the table in SymPy form. That SymPy form is the
  natural second opinion for these values.
- Choosing costs 2.4 µs (`implementation("factor", (2^61 - 1,))`); a whole dispatched call,
  wrapper included, adds 5.6 µs to PARI's 16.5 µs. Measured crossovers are already in the
  predicates (`_RATIONAL_DET_SIZE = 4`).
- Out of scope here: a rule object or a cost model to replace the ordered list. The review of
  2026-12-02 left it out because there is no measured problem, and this proposal does not
  change how the choice is made.

## 3. The proposal

1. **A generated list of the implementations.** `docs/DISPATCH.md`, written by `make
   sync-dispatch` from `TABLE` and the two routes (as `docs/PARI_FUNCTIONS.md` is from the CSV):
   for each operation, its implementations in order, the backend of each and the predicate's
   docstring. A test fails when the file is stale. Nothing changes at run time.
2. **`er2 --check-backends FILE.er2`**, a diagnostic beside `--trace-backend` and built on the
   same hook (`_route._trace`; zero cost when off). For each dispatched call it also runs every
   other implementation that accepts the arguments, and, for ER2 values, the SymPy form; it
   compares the results and prints to stderr each disagreement (operation, arguments, both
   results) and a count at the end. The program's own output is the normal one. Comparing:
   exact values by `==` after converting both to SymPy, and by `simplify(a - b) == 0` when that
   fails; floating-point results (`nroots`) to the precision asked; a result that has no common
   form (a `Factorization` against SymPy's dict) is normalized per operation, or counted as
   "not compared" and never as agreement.
3. **No change to the language or to the table's form.** Both are tools; their output format
   is not stable API, like `--trace-backend`'s.

## 4. Decisions for the maintainer

| ID | Question | Options | Proposal |
| --- | --- | --- | --- |
| D33a | Generate `docs/DISPATCH.md` from the table? | (1) Yes, with a staleness test. (2) No: the code is enough | (1) |
| D33b | Add `er2 --check-backends`? | (1) Yes, as §3.2. (2) Only from Python (`er2._check`), no CLI option. (3) No: the tests are enough | (1): the user with a doubtful result is who needs it |
| D33c | What counts as agreement | (1) As §3.2: `==`, then `simplify(a - b) == 0`, numbers to the precision asked; "not compared" reported apart. (2) Only `==` | (1): forms differ (expanded against factored) where values agree |
| D33d | Move the routes for ER2 values into `TABLE` | (1) Not now: they run before conversion to SymPy, and one list would make every predicate test ER2 types first. (2) Yes, one mechanism | (1); revisit if a third ER2 type appears |

## 5. Steps, if accepted

1. `tools/dispatch_table.py` and `make sync-dispatch`: `docs/DISPATCH.md`, its test, a link
   from `docs/OVERVIEW.md`.
2. `er2/_check.py` and `--check-backends`: the comparison of §3.2 with tests that plant a wrong
   implementation and expect it reported; a run over `examples/` with no disagreement.
3. CHANGELOG, `docs/LANGUAGE.md` §7 (a tool, not the language) and the PLAN.
