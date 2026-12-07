# D3 — Predefined `_x`

**✅ Resolved (2026-09-18): keep `_x, _y, _z, _n, _k, _p`; users may shadow them.** The `_` prefix means "private" in Python, and `_` is the last result
in the REPL. Low but real risk. If the user assigns `_n = 5`, the symbol is shadowed (normal
Python behavior, acceptable).
