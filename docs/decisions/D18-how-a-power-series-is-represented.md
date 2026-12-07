# D18 — How a power series is represented

**✅ Resolved (2026-09-20): a SymPy expression with
an `O()` term. No new type.** `series(exp(x), x, 0, 5)` already returns
`1 + x + x^2/2 + x^3/6 + x^4/24 + O(x^5)`, which prints in ER2 notation, satisfies §3.6 through
SymPy's own LaTeX, and converts to PARI's `t_SER` and back (`_series_to_pari`, `_series`). A
`PowerSeries` class would add a type to §1.4's budget and buy nothing that is missing. What is
missing is a few functions — `coefficient`, `series_reverse`, `hadamard`, `laplace` — and those
are names, not a type. Dispatch may still route the *arithmetic* to PARI (M6 task 2); that is
invisible to the user, which is the point. Rejected: a `PowerSeries` type, and a Laurent or
p-adic series type, which nothing in M6 needs.
