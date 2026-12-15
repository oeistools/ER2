# ER2 — Project plan

This plan orders the work into milestones. Each milestone has concrete tasks and acceptance
criteria. It holds what is ahead: 1.0 (M8), the backlogs with open items, 2.0 and the risks.
The finished milestones M0–M7, the backlogs that are done and the decision schedule are in
[docs/HISTORY.md](docs/HISTORY.md) (moved there 2026-12-07). The design lives in
[ARCHITECTURE.md](ARCHITECTURE.md); the decisions, one file each, in
[docs/decisions/](docs/decisions/README.md).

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

M0–M7, the point releases and two of the backlogs are told in [docs/HISTORY.md](docs/HISTORY.md).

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
   `tests/language/test_stability.py` pins the surface, so adding or removing a public name fails the
   suite until it is done on purpose. Checked by simulating an added name.
4. ✅ **Documentation site (`site/`, Quarto → GitHub Pages).** The prose pages include
   `docs/*.md` with `{{< include >}}` rather than copying them, so the site and the repository
   cannot drift. `site/index.qmd` **executes real ER2 on the er2 kernel as it renders**, which is
   the point: the site that documents ER2 is built by ER2. All six pages render, every cell is
   labelled `er2` and none `python` (D9 holds here too).
   `site/doc-links.lua` rewrites the included documents' repository-relative links to site pages
   or to GitHub — the documents stay correct on GitHub and the site gets working links.
   `.github/workflows/pages.yml` renders and deploys on every push to `main`.
   `tests/docs/test_site.py` guards the wiring, including that every relative link in an included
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
   reports `build_type: workflow`, and all six pages of <https://mathopentools.github.io/ER2/> return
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
   `tests/release/test_release.py` guards the permissions, the ordering and the smoke test's expected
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
8. ✅ **0.11.0 prepared and on PyPI (2026-12-08).** PARI 2.19 on Python 3.13 and later (D42), `integrate`
   with irrational quadratic factors on PARI (D41), faster FLINT dispatch and the reorganized
   documents and tests, cut under **[0.11.0]**; `pyproject.toml` and `CITATION.cff` say
   0.11.0, dated 2026-12-08. Checked as `docs/RELEASING.md` asks. CI on Python 3.12 caught
   a test that asked for the PARI 2.19 functions on PARI 2.17; fixed in `f05538b`, which CI
   and the *Release* rehearsal passed. The maintainer tagged `v0.11.0` on `f05538b`; the
   maintainer approved the `pypi` deployment: on PyPI and a GitHub release the same day.
   After it: `make check-312` joined the release checklist, and PARI 2.19's slower start was
   profiled (product of primes up to `factorlimit`; docs/PERFORMANCE_ROADMAP.md, item 3).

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
   public API (the `PRELUDE_NAMES` of `tests/language/test_stability.py`) is annotated: the marker is a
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
   command does not load SymPy (`tests/language/test_cli.py` checks both). The bug-report template and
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
    `tests/properties/test_properties.py`: `factor(n)` multiplies back to `n` with prime factors, `phi` is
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
    **Done 2026-11-27 (the user's choice):** [ER2-VSCODE](https://github.com/MathOpenTools/ER2-VSCODE),
    a sibling repository. Python's grammar plus the ER2 rules (`sym`, `^` as power, `^^`, `5r`),
    injected so they apply inside brackets too and never in strings or comments; grammar tests
    with vscode-tmgrammar-test; CI builds the `.vsix`. Not on the Marketplace yet.

16. ✅ **Performance targets** (from an outside review of 2026-11-25). **The user's goal
    (2026-11-25): ER2 faster than Python, and not much slower than PARI/GP.** First step done
    the same day: rational `+ - * /` build the result directly with `fractions`' own algorithms
    (`a + b` from ×3.1 to ×1.8 of `Fraction`, `tests/runtime/test_rational_fast_path.py` checks the results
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
9. ✅ **Regenerate `docs/BENCHMARKS.md`** after these changes (`make bench`). Done 2026-12-07
   (`1439812`): the number theory rows had measured the deprecated `Integer` class, not plain
   `int`s (`phi` 8.2 against 2.7 µs); the header says whether python-flint was installed, and
   COMPARISON.md gives the figures for PARI alone and with FLINT.


## 2.0 — Deep CPython integration (long term)

Only once the syntax is stable: a fork of CPython with native `sym` and `^` in the PEG grammar.
Revisit this only if the preparser shows real limits.

Ideas for 2.0 from the review of 2026-12-02, not planned work: an intermediate representation of
ER2's own between the language and the backends (fewer conversions, room for other engines); a
common protocol for the mathematical values (`to_pari`, `to_sympy`, `latex`…); and FLINT or NumPy
as backends where they are measured to help.

---

## Risks

| Risk                                                           | Impact                  | Mitigation                                                                              |
| -------------------------------------------------------------- | ----------------------- | --------------------------------------------------------------------------------------- |
| `Integer` literals slow down numeric loops                   | Performance             | M4 benchmarks; an`int` subclass keeps the fast paths; raw literals as an escape hatch |
| Libraries reject ER2 numbers (`isinstance(n, int)`)          | Ecosystem compatibility | D6 spike before writing code; compat tests                                              |
| A cypari2 wheel is missing for a new Python version            | Installation            | Pin the supported Python versions in CI; cypari2 can build from source                  |
| The`functions_basic` struct layout changes in a PARI upgrade | Table generator breaks  | The script checks the layout and fails loudly; re-check after each cypari2 bump         |
| Pasted Python code that uses`^` as XOR                       | Silent wrong results    | Preparser warning; document the difference; keep such code in`.py` modules            |
| Changes in the ipykernel or Quarto APIs                        | Notebook support breaks | Notebook tests in CI                                                                    |
