# ER2's ecosystem

The projects around ER2, what each one needs from the others, and which
versions go together. All of them are on GitHub under
[oeistools](https://github.com/oeistools), MIT-licensed.

## The projects

| Project | What it is | Installed with |
| --- | --- | --- |
| [ER2](https://github.com/oeistools/ER2) | The language and its runtime: the preparser, the prelude, dispatch, the engines | `pip install er2` |
| [ER2-ENGINE](https://github.com/oeistools/ER2-ENGINE) | Quarto engine: `` ```{er2} `` cells run by ER2 (D31) | `quarto add oeistools/ER2-ENGINE` |
| [ER2-VSCODE](https://github.com/oeistools/ER2-VSCODE) | VS Code and Positron extension: highlighting of `.er2` files | the editor's extensions view once published; until then the `.vsix` that `make build` writes |
| [oeis-tools](https://github.com/oeistools/oeis-tools) | The OEIS client behind `er2.oeis` | `pip install "er2[oeis]"` |
| [PARI-GP-ENGINE](https://github.com/oeistools/PARI-GP-ENGINE) | Quarto engine for PARI/GP code itself, without ER2 | `quarto add oeistools/PARI-GP-ENGINE` |

## What depends on what

```text
ER2-VSCODE ──highlights──▶ .er2 files (the syntax only; no ER2 needed)

ER2-ENGINE ──runs──▶ er2 (the command)
                         │
         ┌───────────────┼──────────────────────────┬──────────────┐
         ▼               ▼                          ▼              ▼
     cypari2         SymPy (er2[sympy])    python-flint        oeis-tools
     (always)        optional, D34         (er2[flint]), D37b  (er2[oeis])
```

- **ER2** needs only cypari2, 2.2.3 or later. A new install gets the
  latest, with PARI 2.19, on Python 3.13 and later; on Python 3.12, which
  cypari2 has left, it gets 2.2.4, with PARI 2.17. ER2 works with both;
  the functions PARI 2.19 added need it. SymPy, FLINT, ipykernel and
  oeis-tools are optional extras: `er2[sympy]`,
  `er2[flint]`, `er2[jupyter]`, `er2[oeis]`. A missing extra changes
  speed, or makes the calls that need it fail with a message naming it,
  never an answer ([BACKENDS.md](BACKENDS.md), rule 6).
- **ER2-ENGINE** runs the `er2` command it finds, so documents compute
  with whatever ER2 and extras are installed there; examples that use
  SymPy need `er2[sympy]`.
- **ER2-VSCODE** depends on no ER2 release: it highlights the syntax,
  which has not changed since ER2 0.7 (LANGUAGE.md §3, stable).
- **oeis-tools** knows nothing of ER2; `er2.oeis` wraps it.

## Versions that go together

| ER2 | ER2-ENGINE | ER2-VSCODE | oeis-tools | Python | Quarto |
| --- | --- | --- | --- | --- | --- |
| 0.11.0 (2026-12-08) | `main` (tested in CI) | 0.1.0, not yet published | 0.2.1 or later | 3.12–3.14 | 1.9 or later |
| 0.10.0 (2026-12-07) | `main` (tested in CI) | 0.1.0, not yet published | 0.2.1 or later | 3.12–3.14 | 1.9 or later |
| 0.9.0 | 0.2.0 (2026-11-30) | — | 0.2.1 or later | 3.12–3.14 | 1.9 or later |

Each project tests the others where they meet:

- ER2-ENGINE's CI renders its tests with the latest ER2 on PyPI and with
  ER2's `main` branch, with and without SymPy, so the next ER2 is covered
  before it is published.
- ER2-VSCODE's CI checks its grammar against every `.er2` program of
  ER2's `main` branch (`make test-er2`).
- ER2's tests check `er2.oeis` with recorded OEIS responses, not the
  network.

## A release of ER2

ER2 is released first ([RELEASING.md](RELEASING.md)); then, once it is on
PyPI:

1. ER2-ENGINE: its CI, site and release workflow install the new version
   (`er2[sympy]==x.y.z`), and its README's compatibility table gets a row.
2. ER2-VSCODE: nothing, unless the release changes the syntax; then the
   grammar first, tested with `make test-er2`.
3. This table.
