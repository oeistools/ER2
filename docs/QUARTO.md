# ER2 in Quarto

ER2 runs in [Quarto](https://quarto.org) documents in two ways. Both are
supported, and a document picks one in its front matter.

| | The ER2 kernel | ER2-ENGINE |
| --- | --- | --- |
| Front matter | `jupyter: er2` | `engine: er2` |
| Cells | ` ```{python} ` (D9) | ` ```{er2} ` (D31) |
| Runs through | Jupyter, with ER2's kernel | the `er2` command, no Jupyter |
| Install | `er2 kernel install` | `quarto add MathOpenTools/ER2-ENGINE` |
| Mix with other languages | yes | one engine per document |
| Lives in | this repository | [ER2-ENGINE](https://github.com/MathOpenTools/ER2-ENGINE) |

Both show cells as ER2 and highlight them with ER2's syntax definition.

## The ER2 kernel

The Jupyter kernel is part of ER2, so it needs nothing else:

```bash
er2 kernel install          # once, for your user
quarto render paper.qmd
```

with `jupyter: er2` in the document and ` ```{python} ` cells. Quarto
decides from the block's language whether to execute it, before any
kernel is asked, so ` ```{er2} ` blocks are never executed this way
(ARCHITECTURE.md, D9). `examples/er2-cells.lua` and `examples/er2.xml`
show the cells as ER2 anyway: see `examples/_quarto.yml`.

## ER2-ENGINE

[ER2-ENGINE](https://github.com/MathOpenTools/ER2-ENGINE) is a Quarto engine
extension that runs ` ```{er2} ` cells with the `er2` command, one session
per document, and needs Quarto 1.9 or newer:

```bash
quarto add MathOpenTools/ER2-ENGINE
```

```` markdown
---
engine: er2
---

```{er2}
sym x
factor(x^2 - 1), phi(2^61 - 1), 1/3
```
````

It uses the Python behind the `er2` command on `PATH`, so documents run
in whatever environment ER2 is installed in. Its own documentation, at
<https://mathopentools.github.io/ER2-ENGINE/>, covers the cell options,
figures and inline code.

## Compatibility

The engine and ER2 are released separately: ER2 on PyPI, the engine as a
Quarto extension. Each engine release is tested with one ER2 release, and
this repository's CI renders the engine's examples with every commit of
ER2 (the `engine` job), so a change here that breaks the engine is seen
before a release.

| ER2-ENGINE | Tested with ER2 | Quarto |
| --- | --- | --- |
| 0.2.0 (2026-11-30) | 0.9.0 | 1.9 or newer |
| unreleased | 0.9.2 (its CI); 0.10.0, ER2's `main`, with and without `er2[sympy]` (its CI) | 1.9 or newer |

The engine's README keeps the full table, Python included.

Two rules keep them apart. The ER2 language (the `.er2` syntax and what
it computes) is defined here, in [LANGUAGE.md](LANGUAGE.md); the Quarto
options of ` ```{er2} ` cells are defined by the engine. Neither
repository copies the other's code.
