# D42 — Two PARI versions: 2.19 and 2.17

**Replaced by [D43](D43-python-313-and-one-pari.md) (2026-12-09):** ER2 0.12
leaves Python 3.12 and PARI 2.17.

**✅ Resolved 2026-12-08 (the maintainer).** cypari2 2.2.6 and later bundle
PARI 2.19 and need Python 3.13; on Python 3.12 cypari2 stays at 2.2.4, with
PARI 2.17. `uv.lock` had pinned 2.2.4 everywhere, so CI had never run the
PARI a new install gets on 3.13 and 3.14. With 2.2.9 (PARI 2.19.1) the whole
suite passed unchanged. PARI 2.19 renumbered its help sections (24 for
functions, from 17), added 36 functions and dropped three (`listcreate`,
`listkill`, `trap`, which ER2 never exposed).

The maintainer chose to keep Python 3.12 and to generate the PARI table from
PARI 2.19: `tools/sync_pari_functions.py` knows the help sections of both
versions, and the CI job that checks the table runs on Python 3.14. The 34
new functions ER2 exposes as `pari.<name>` carry the note "PARI 2.19 or
later (Python 3.13 or later)"; with PARI 2.17, `pari.<name>` raises an
`AttributeError` that says so and names the PARI it runs. Rejected: leaving
Python 3.12 now (as cypari2 did), and keeping the table at PARI 2.17 until
then. `tests/dispatch/test_pari_functions.py`.
