# D43 — Python 3.13 or later, and one PARI (2.19)

**✅ Resolved 2026-12-09 (the maintainer).** ER2 0.12 leaves Python 3.12, as
cypari2 did: 2.2.6 and later bundle PARI 2.19 and need Python 3.13. ER2 needs
`cypari2>=2.2.9` and `requires-python >=3.13`, so every install runs the PARI
its table is generated from. 2.2.9 is the first that works: 2.2.6 has no Linux
wheels, and with 2.2.7 and 2.2.8 `PARI.denominator` raises `SystemError` in
`new_gen` (measured 2026-12-09). This replaces the two-version arrangement of
[D42](D42-two-pari-versions.md): the `AttributeError` that named the PARI a
3.12 install ran, the tests for PARI 2.17 and `make check-312` are gone, and
CI tests 3.13 and 3.14. The table keeps the note "PARI 2.19 or later" on the
functions 2.19 added, as their history.

Why now and not at 1.0: ER2 has no users who depend on 3.12 yet, and one
PARI means fewer cases in the table, the tests and the documentation before
the language is frozen. Python 3.12 has security support until 2028-10;
ER2 0.11 stays installable there. Rejected: keeping 3.12 until 1.0, and
keeping it while it has security support.
