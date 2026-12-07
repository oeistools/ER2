# D2 — Exact by default

**✅ Resolved for integers (2026-09-18, Sage model, §1.1).** Every integer
literal in `.er2` sources becomes an ER2 `Integer`, so `1/3` is rational. **D2b — decimal literals ✅ Resolved (2026-09-18): `0.1` stays a Python `float`**. Exactness applies to
integers and their quotients (`1/10` is exact).
