# D28 — Exponentials and hyperbolic functions in PARI

**✅ Resolved (2026-11-29, the user, all
five as proposed in [docs/EXP_PROPOSAL.md](../EXP_PROPOSAL.md)).** D27's move with `w = e^x`: `exp`,
`sinh`, `cosh`, `tanh`… of linear arguments are rational functions in `w`, decided in canonical
form by PARI, 4 000–22 000 times faster than SymPy in computation (`tools/exp_costs.py`). (a) D25
is widened for `exp`, `sinh`, `cosh`, `tanh`, `coth`, `sech`, `csch` of linear arguments. (b) One
type with D27's values, `ElementaryFunction` (`TrigFunction` renamed before its first release), so
`e^(-x) sin x` is one value. (c) The `w` part prints as exponentials, `sum c_k exp(kx)`
(`cosh(x)^2` is `exp(2*x)/4 + 1/2 + exp(-2*x)/4`). (d) "Same answer" and `integrate` as D27d and
D27f. (e) `exp(x + 1)` stays in SymPy for now.
