# D1 — `^` as power

**✅ Resolved (2026-09-18, Sage model, §1.1).** In `.er2` sources `^` means
power and `^^` means XOR; `.py` modules are never affected.
Precedence: translating to `**` inherits Python's (`-x^2` = `-(x^2)`, `2^3^2` = `2^(3^2)`),
which is the mathematical one. Document it.
