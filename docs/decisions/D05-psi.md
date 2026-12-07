# D5 — `psi`

**✅ Resolved (2026-09-19): no bare `psi`.** Dedekind ψ is `dedekind_psi(n)`
(prelude) and PARI's `psi` is `pari.digamma`. The name `psi` is ambiguous: PARI and
`scipy.special.psi` use it for digamma, and the draft used it for an arithmetic function.
