# D31 — `` ```{er2} `` cells with ER2-ENGINE

**✅ Resolved (2026-11-29, the user).** D9 keeps
Quarto cells `` ```{python} ``, because Quarto never executes a block whose language has no
engine. [ER2-ENGINE](https://github.com/MathOpenTools/ER2-ENGINE), a sibling repository (a Quarto
engine extension, like PARI-GP-ENGINE for GP), is that engine: with `engine: er2` in the front
matter, `` ```{er2} `` cells run with ER2, one session per document. LANGUAGE.md §10 R2 now
names it as the one exception, and the README and the site cite it. D9 stands for the kernel
routes.
