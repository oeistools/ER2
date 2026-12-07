# D20 — Scope of M6

**✅ Resolved (2026-09-20): power series, generating functions, Dirichlet
series and Euler products; no L-functions.** PARI's `lfun` family (L-functions of Dirichlet
characters, elliptic curves and number fields) is a milestone's worth of API on its own, and
nothing else in M6 depends on it. Modular forms and p-adic series are out for the same reason.
Generating functions are in, and are the task that joins `er2.oeis` (0.4.2) to the series
machinery, which is what makes M6 worth a user's attention.
