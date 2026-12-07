# D7 — Expensive factorizations

**✅ Resolved (2026-09-19): full factorization, Ctrl-C and
`limit=`.** `factor(n)` always factors completely. Ctrl-C interrupts it; this was checked, and
cypari2 stops within about a second and raises `KeyboardInterrupt`. `factor(n, limit=B)` gives a partial
factorization by trial division up to `B`. Factors that may be composite are listed in
`Factorization.unfactored`, and `is_complete` is `False`. There are no timeouts. Tests avoid slow
factorizations.
