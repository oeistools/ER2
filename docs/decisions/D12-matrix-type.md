# D12 — Matrix type

**✅ Resolved (2026-09-19): SymPy's `Matrix`.** `Matrix` is SymPy's `Matrix` (no ER2 class), like SymPy
expressions today. `det`, `rank`, `kernel`, `hermite_form`, `smith_form`, … are `dispatch`
functions: integer or rational entries go to PARI and come back as SymPy matrices; symbolic
entries stay in SymPy. Pro: one type, works with every SymPy function and library. Accepted
cost: building a `Matrix` loads SymPy, even for integer-only linear algebra. Rejected: an ER2
`Matrix` class backed by PARI's `t_MAT`, which would be a second matrix type users must convert
between. *Revised by D34d (2026-12-05):* `Matrix` over Z, Q and rational functions is ER2's
own, so linear algebra needs no SymPy; it mixes with SymPy's matrices, which stay for other
entries.
