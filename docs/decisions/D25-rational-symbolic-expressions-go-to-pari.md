# D25 — Rational symbolic expressions go to PARI

**✅ Resolved (2026-11-29, the user).** From the
study in [docs/PARI_SYMBOLIC.md](../PARI_SYMBOLIC.md): a value built only from declared
symbols, numbers and `+ - * /` and `^` with integer exponents is a polynomial or rational
function, and its operations (`diff`, `factor`, `gcd`, `resultant`, matrices, series…) go to
PARI, which is 3 to 50 000 times faster there. Anything with a transcendental head (`sin`,
`exp`, `log`…) stays a SymPy expression and goes to SymPy; it must **never** become a PARI
series, which would change a program's meaning silently. The "same answer from both backends"
rule applies: each routed operation gets a test comparing it with SymPy on random input.
PARI variables are created in a fixed order per program and printed in ER2's own order. Not
implemented yet: it is the next step of "separate intention from execution" in the dispatcher
(TODO), and no public name or result changes.
