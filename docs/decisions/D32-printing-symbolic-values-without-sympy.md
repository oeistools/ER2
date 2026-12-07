# D32 — Printing symbolic values without SymPy

**✅ Resolved (2026-11-30, the user).** Printing a
`RationalFunction` went through its SymPy form, so `sym x; print(x^2 + 1)` took 0.62 s instead
of 0.11 s, nearly all of it importing SymPy (PERFORMANCE_ROADMAP, open item 1). Importing only
SymPy's printer does not help: `import sympy.printing.str` runs `sympy/__init__` and loads 419
modules (0.46 s, the same as `import sympy`), and the printer walks SymPy trees anyway. Copying
its code would mean copying much of SymPy's core. ER2 instead writes the text and the LaTeX
from the PARI object itself (`er2/backends/pari_printing.py`), following SymPy's rules (terms
in lex order of the symbols by name, `2*x/5`, `x^{2}`), and the tests compare the output with
SymPy's on random input, as for every PARI route (§3.4). Anything it cannot print yet goes
through SymPy as before. Phase 1: polynomials; phase 2: fractions, normalized as SymPy's
`cancel` leaves them (integer coefficients without a common factor, the denominator's leading
coefficient positive in the order SymPy's rings give the symbols: x, y, z, then p…w, then a…o);
both done on 2026-11-30. Phase 3, `ElementaryFunction` (also 2026-11-30): its linearized form
is built by the same code as the SymPy form, with a builder of nodes from
`er2/backends/sympy_like.py`, a small port of SymPy's expressions (sort keys, `as_ordered_terms`,
`could_extract_minus_sign`, `Mul.flatten`'s distribution, the str and LaTeX printers) limited to
what that form contains. The prelude no longer loads SymPy for ER2's own `sin`, `exp`… and
`_x`.
