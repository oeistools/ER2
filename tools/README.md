# Tools

Scripts for maintaining ER2; none of them is part of the package. Run each
one from the repository's root with `uv run python tools/<name>.py`, or
through its `make` target.

## Generators

They write a file of the repository from the code or from PARI. A test
fails when the file they write is stale, so run them after the change
that makes it stale.

| Script | Writes | Run by |
| --- | --- | --- |
| `sync_pari_functions.py` | `er2/data/pari_functions.csv` and `docs/PARI_FUNCTIONS.md`, from the libpari bundled with cypari2 | `make sync-pari`; CI checks the table is current |
| `dispatch_table.py` | `docs/DISPATCH.md`, from the dispatch table | `make sync-dispatch`; `tests/docs/test_dispatch_doc.py` |
| `api_reference.py` | `docs/API.md`, from the docstrings and the dispatch table | `make sync-api`; `tests/docs/test_api_doc.py` |
| `make_logo.py` | the logo, the dark logo and the icon in `assets/` | `make logo` (needs fonttools) |

The benchmarks have their own scripts in `benchmarks/`: `run.py`
(`docs/BENCHMARKS.md`, `make bench`), `routes.py` (`docs/ROUTES.md`,
`make routes`) and `history.py` (`docs/PERFORMANCE.md`).

## Studies

One-off measurements behind a proposal or a design choice. They write
nothing; their output is quoted in the document named, with the versions
of PARI and SymPy it was measured with. Run one again to check a figure
before changing the decision it supports.

| Script | Measures | For |
| --- | --- | --- |
| `pari_symbolic.py` | How far native PARI/GP goes in symbolic algebra, against SymPy | `docs/PARI_SYMBOLIC.md` |
| `pari_candidates.py` | Where else PARI beats SymPy: candidates for the dispatcher (2026-11-29) | the survey `docs/ELLIPTIC_PROPOSAL.md` (D29) follows |
| `expr_costs.py` | What it costs to keep symbolic values in each representation | `docs/EXPRESSIONS_PROPOSAL.md` (D26) |
| `trig_costs.py` | Trigonometric expressions through Euler's formula | `docs/TRIG_PROPOSAL.md` (D27) |
| `exp_costs.py` | Exponentials and hyperbolic functions in PARI | `docs/EXP_PROPOSAL.md` (D28) |
| `elliptic_costs.py` | Elliptic curves in PARI and in SymPy | `docs/ELLIPTIC_PROPOSAL.md` (D29) |
| `rounding_check.py` | Whether SymPy's `nroots` gives correctly rounded values | ARCHITECTURE.md §3.4 |
