# D24 — PARI is loaded on first use

**✅ Resolved (2026-11-26, the user).** `pari_backend` imports
without cypari2: `PARI` and the fixed GP functions are placeholders that call `start()` on first
use, which imports cypari2, starts PARI (stack, precision) and replaces them in the module by
the real objects, so later calls cost nothing extra. A program with only integers, rationals or
SymPy starts in about 68 ms instead of 90.
