# D26 — `RationalFunction` over a live PARI object

**✅ Resolved (2026-11-29, the user, all four
as proposed in [docs/EXPRESSIONS_PROPOSAL.md](../EXPRESSIONS_PROPOSAL.md)).** (a) The rational
fragment of D25 is an ER2 type, `RationalFunction`, that holds PARI's `t_POL`/`t_RFRAC`, because
converting SymPy ↔ PARI on every call costs more than SymPy itself (1–3 ms). (b) `sym x` makes an
ER2 `Symbol`, a `RationalFunction` of degree 1; values become SymPy expressions only when
something outside the fragment enters (`sin`, `sqrt`, a float, a non-integer power). (c) The M4
rule is relaxed for this type only: a live PARI object survives `set_stack` and `allocatemem`
(cypari2 moves it off the stack); the hazard that remains, an object made inside a Python
callback that PARI runs, is pinned by tests. (d) It arrives behind `er2.config.rational_core`,
off by default, and becomes the default before 1.0. Step 1 (2026-11-29): the type, arithmetic,
printing, LaTeX and pickling; the dispatcher still receives SymPy expressions. Step 2
(2026-11-29): the operations of the fragment run on PARI with SymPy's results. **Step 3
(2026-11-29, the user): canonical form is accepted** — `(x + 1)^2` is and prints
`x^2 + 2*x + 1`, `factor` gives the factored form (LANGUAGE.md §6.2 R5) — **and the switch is
on by default from the next release**; `ER2_RATIONAL_CORE=0` brings SymPy symbols back. The
measurements are in `docs/BENCHMARKS.md` ("Rational functions in PARI").
