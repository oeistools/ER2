# (c) ER2 2026
# ER2 development tasks.  Run `make` or `make help` to list them.
#
# Quarto runs its Jupyter bridge on QUARTO_PYTHON, which needs nbformat,
# nbclient and PyYAML: the project's .venv has them (dev group).

VENV_PYTHON := $(CURDIR)/.venv/bin/python
# The user-wide install goes to the usual places even when make runs in a
# sandbox that redefines XDG_DATA_HOME (such as VS Code installed as a snap).
USER_ENV := env -u XDG_DATA_HOME UV_TOOL_DIR=$(HOME)/.local/share/uv/tools \
	UV_TOOL_BIN_DIR=$(HOME)/.local/bin
QUARTO := QUARTO_PYTHON=$(VENV_PYTHON) quarto
FILE ?= examples/demo.qmd

.DEFAULT_GOAL := help
.PHONY: fuzz coverage typecheck bench-baseline bench-compare bench-record help \
	install install-global uninstall-global test test-fast lint format \
	check check-312 render preview site site-preview dist bench sync-pari sync-dispatch sync-api routes clean

help:  ## List the available targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*## "} {printf "  make %-17s %s\n", $$1, $$2}'
	@echo "  (render and preview take FILE=path.qmd; default $(FILE))"

install:  ## Create .venv and register the ER2 kernel in it (for Quarto)
	uv sync
	uv run er2 kernel install --sys-prefix

install-global:  ## Install the `er2` command for your user (editable)
	$(USER_ENV) uv tool install --editable '.[jupyter,oeis]' --force
	$(USER_ENV) $(HOME)/.local/bin/er2 kernel install

uninstall-global:  ## Remove the user-wide `er2` command
	$(USER_ENV) uv tool uninstall er2

test:  ## Run all tests (notebooks and Quarto included)
	uv run pytest -q

test-fast:  ## Run the tests without Jupyter and Quarto
	uv run pytest -q --ignore=tests/notebooks

lint:  ## Check PEP 8 (ruff format --check and ruff check)
	uv run ruff format --check
	uv run ruff check

coverage:  ## Test coverage per file, listing the lines no test runs
	uv run --with pytest-cov pytest -q --cov=er2 \
		--cov-report=term-missing:skip-covered

typecheck:  ## Type-check ER2's own code with mypy (not --strict)
	uv run --with mypy mypy

format:  ## Format the code with ruff
	uv run ruff format
	uv run ruff check --fix

fuzz:  ## Random tests, long: 1000 examples a property, 40 programs
	ER2_FUZZ=1 uv run pytest -q tests/properties/test_fuzz_properties.py tests/properties/test_fuzz_programs.py

check: lint typecheck test  ## Lint, type-check and test: what CI runs

check-312:  ## The full suite on Python 3.12 (PARI 2.17) in .venv-312
	UV_PROJECT_ENVIRONMENT=.venv-312 uv run --locked --python 3.12 pytest -q

render:  ## Render a Quarto document with the ER2 kernel (FILE=...)
	$(QUARTO) render $(FILE) --execute-daemon-restart

preview:  ## Live preview of a Quarto document (FILE=...)
	$(QUARTO) preview $(FILE) --execute-daemon-restart

site:  ## Render the documentation site into site/_site
	$(QUARTO) render site --execute-daemon-restart

site-preview:  ## Live preview of the documentation site
	$(QUARTO) preview site --execute-daemon-restart

dist:  ## Build the sdist and wheel into dist/ (does not publish)
	rm -rf dist
	uv build
	@echo
	@echo "Built. To publish (docs/RELEASING.md):  uv publish"

bench:  ## Run the benchmarks and update docs/BENCHMARKS.md
	uv run python benchmarks/run.py --write

bench-baseline:  ## Save the benchmark times as benchmarks/baseline.json
	uv run python benchmarks/run.py --json benchmarks/baseline.json --write

bench-compare:  ## Measure again and compare with benchmarks/baseline.json
	uv run python benchmarks/run.py --compare benchmarks/baseline.json

bench-record:  ## Keep a run and redraw docs/PERFORMANCE.md (NOTE="…")
	uv run python benchmarks/run.py --record --note "$(NOTE)" --write
	uv run python benchmarks/history.py

sync-pari:  ## Regenerate docs/PARI_FUNCTIONS.md from the PARI table
	uv run python tools/sync_pari_functions.py

sync-dispatch:  ## Regenerate docs/DISPATCH.md from the dispatch table
	uv run python tools/dispatch_table.py

sync-api:  ## Regenerate docs/API.md from the docstrings and the dispatch table
	uv run python tools/api_reference.py

routes:  ## Time each route against SymPy's and rewrite docs/ROUTES.md
	uv run python benchmarks/routes.py --write || true

logo:  ## Regenerate the logo and icon in assets/
	uv run --with fonttools python tools/make_logo.py

clean:  ## Remove caches and Quarto output
	rm -rf .pytest_cache .ruff_cache .quarto examples/.quarto site/.quarto
	rm -rf examples/*.html examples/*_files examples/*.quarto_ipynb
	rm -rf site/_site site/*.quarto_ipynb
	find . -name __pycache__ -type d -not -path './.venv/*' -prune \
		-exec rm -rf {} +
