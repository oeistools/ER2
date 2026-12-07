# D27 — Trigonometric expressions in PARI through Euler's formula

**✅ Resolved (2026-11-29, the
user, all five as proposed in [docs/TRIG_PROPOSAL.md](../TRIG_PROPOSAL.md)).** With `z = e^(ix)`,
rational expressions in `sin`, `cos`, `tan` of arguments linear in the symbols are rational
functions in `z` over Q(i), which PARI computes in canonical form: identities are decided
exactly, 200–4 500 times faster than SymPy's `trigsimp`/`fu` (`tools/trig_costs.py`). (a) D25
is widened for this fragment only: `sin`, `cos`, `tan` (`cot`, `sec`, `csc`) of arguments linear
in the symbols with rational coefficients, with `+ - * /` and integer powers; everything else
stays as D25 says. (b) The value is a new type, `TrigFunction`, over a live PARI object (as
D26c). (c) Its normal form is linearized: `sum a_k cos(kx) + b_k sin(kx)` (`sin(x)^2` prints
`1/2 - cos(2*x)/2`), numerator and denominator separately for quotients. (d) "Same answer" is
equality of value with SymPy, a language rule beside LANGUAGE.md §6.2 R5. (e) Constants in the
argument (`sin(x + 1)`) stay in SymPy for now. (f) Decided the same day for step 2:
`integrate` returns the termwise antiderivative, with no constant added; it may differ from
SymPy's by a constant (`∫ sin x cos x dx` is `-cos(2*x)/4`, SymPy's `sin(x)^2/2`). Tests check
that its derivative is the integrand. It is the second exception to LANGUAGE.md §7 R3, after
D21. Step 3 (2026-11-29, the user): `trig_core` is on by default from the next release
(LANGUAGE.md §6.2 R6); `ER2_TRIG_CORE=0` brings SymPy's `sin`, `cos`, `tan` back. D28b renamed
the type `ElementaryFunction` and the switch `elementary_core` (`ER2_ELEMENTARY_CORE`) before
the first release.
