# D44 — PARI 2.19's new functions: `isregularprime`, and no bit setters

**✅ Resolved 2026-12-09 (the maintainer).** PARI 2.19 added 34 functions,
all exposed as `pari.<name>` under their PARI names, which follow PEP 8
([D10](D10-exposure-of-pari-functions.md)). Two changes:

- **`isregularprime(p)` joins the prelude.** PARI's `primeisregular`
  tells regular primes (OEIS A007703) from irregular ones (A000928), a
  direct use in integer sequences. It takes the `is…` form of the other
  predicates (`isprime`, `issquare`) and, like them, returns a Python
  `bool` where PARI returns 0 or 1. `pari.isregularprime` is the same
  function; `pari.primeisregular` does not exist, as `pari.eulerphi`
  does not (ER2 names, not PARI names).
- **`bitset`, `bitclear` and `bitflip` are not exposed** (status
  `python`). In GP they change `x` in place; an ER2 integer is a Python
  `int`, which cannot change, so through cypari2 they returned `None`
  and did nothing. Python already does it: `x | (1 << n)`,
  `x & ~(1 << n)` and `x ^ (1 << n)`.

The other 30 (`elljacobi`, `thetanull`, `alg…`, `ell…`, `hyperell…`,
`genus2charpoly`, `galoisorder`, `idealfromgens`, `matmodhnf`) stay as
`pari.<name>`: they work on PARI structures (`nf`, `al`, `ell`) that
already live there.

Rejected: keeping PARI's name `primeisregular` at the top level, and
leaving the bit setters in `pari` with a warning.

Checked by `tests/backends/test_pari_backend.py` (`test_regular_primes`,
`test_bit_setters_are_not_exposed`), `tests/language/test_stability.py`
and `tests/language/test_latex_coverage.py`.
