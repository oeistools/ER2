# ER2's documentation

What each document is for, grouped by how far it binds. The
[documentation site](https://mathopentools.github.io/ER2/) publishes the guides
and the reference; everything is also readable here.

## Rules

What ER2 promises and how it is built. A change that contradicts one of
these needs a decision of the maintainer first.

| Document | What it holds |
| --- | --- |
| [LANGUAGE.md](LANGUAGE.md) | The language specification: syntax, numbers, `sym`, the prelude; every rule mapped to tests |
| [STABILITY.md](STABILITY.md) | The public API, what 1.0 freezes and how a name is deprecated |
| [decisions/](decisions/README.md) | The design decisions D1–D44, one file each |
| [../ARCHITECTURE.md](../ARCHITECTURE.md) | The design: the compatibility contract, the components, dispatch, printing, backends |
| [BACKENDS.md](BACKENDS.md) | The backend contract: what an implementation must do, how one is chosen and checked |
| [../CONTRIBUTING.md](../CONTRIBUTING.md) | How to contribute: tests, style, commits |

## Reference

What ER2 has and does today. The ones marked *generated* are written by a
script; edit the script or its source, not the file.

| Document | What it holds |
| --- | --- |
| [API.md](API.md) | Every public function and type, from the docstrings (*generated*, `make sync-api`) |
| [TYPES.md](TYPES.md) | ER2's values and their types: what each operation returns |
| [PARI_FUNCTIONS.md](PARI_FUNCTIONS.md) | Every PARI function and its ER2 name (*generated*, `make sync-pari`) |
| [DISPATCH.md](DISPATCH.md) | Which implementations compute each operation (*generated*, `make sync-dispatch`) |
| [ROUTES.md](ROUTES.md) | The faster engine for each call, timed (*generated*, `make routes`) |
| [BENCHMARKS.md](BENCHMARKS.md) | ER2 against Python, cypari2 and SymPy (*generated*, `make bench`) |
| [PERFORMANCE.md](PERFORMANCE.md) | The benchmarks over time, one graph per section (*generated*, `benchmarks/history.py`) |

## Guides

| Document | For |
| --- | --- |
| [OVERVIEW.md](OVERVIEW.md) | Contributors: ER2 in two pages, module by module |
| [QUARTO.md](QUARTO.md) | Writers: ER2 in Quarto documents and articles |
| [UPGRADING.md](UPGRADING.md) | Users of 0.9: what changes in 0.10 |
| [ECOSYSTEM.md](ECOSYSTEM.md) | Anyone using ER2 with Quarto, VS Code or the OEIS: the related projects and the versions that go together |
| [COMPARISON.md](COMPARISON.md) | Anyone choosing: ER2 against Python, SymPy, SageMath and PARI/GP |
| [RELEASING.md](RELEASING.md) | The maintainer: how a release is cut |

## Proposals

How each large change was argued before it was made: the options, the
measurements, the choice. All of them are accepted; the decision they led
to is what binds, and it is in [decisions/](decisions/README.md).

| Document | Decision |
| --- | --- |
| [EXPRESSIONS_PROPOSAL.md](EXPRESSIONS_PROPOSAL.md) | D26: symbolic values over PARI |
| [TRIG_PROPOSAL.md](TRIG_PROPOSAL.md) | D27: trigonometric expressions through Euler's formula |
| [EXP_PROPOSAL.md](EXP_PROPOSAL.md) | D28: exponentials and hyperbolic functions |
| [ELLIPTIC_PROPOSAL.md](ELLIPTIC_PROPOSAL.md) | D29: elliptic curves |
| [DISPATCH_PROPOSAL.md](DISPATCH_PROPOSAL.md) | D33: what the dispatcher shows and checks |
| [SYMPY_OPTIONAL_PROPOSAL.md](SYMPY_OPTIONAL_PROPOSAL.md) | D34: SymPy as an optional engine |
| [SYMPY_TO_PARI_PROPOSAL.md](SYMPY_TO_PARI_PROPOSAL.md) | D35: what only SymPy did and PARI does better |
| [NATIVE_VALUES_PROPOSAL.md](NATIVE_VALUES_PROPOSAL.md) | D36: fewer SymPy-only values |
| [BATCH_FLINT_PROPOSAL.md](BATCH_FLINT_PROPOSAL.md) | D37: batch evaluation, python-flint, the user's GP files |

## Studies and plans

| Document | What it holds |
| --- | --- |
| [PARI_SYMBOLIC.md](PARI_SYMBOLIC.md) | How far native PARI/GP goes in symbolic algebra, against SymPy |
| [PERFORMANCE_ROADMAP.md](PERFORMANCE_ROADMAP.md) | Where ER2's time goes and what could be made faster |
| [../PLAN.md](../PLAN.md) | What is ahead: 1.0 (M8), the open backlogs, the risks |
| [HISTORY.md](HISTORY.md) | The finished milestones M0–M7 and the backlogs that are done |
| [../CHANGELOG.md](../CHANGELOG.md) | What each release changed |
