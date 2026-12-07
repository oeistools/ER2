# D37 — Batch evaluation, python-flint, the user's GP files

**✅ Resolved 2026-12-05 (the
proposal as written).** `docs/BATCH_FLINT_PROPOSAL.md` measured them. The maintainer accepted:
(a) arithmetic functions accept a `range` and return a list computed in one GP call (×8–9 over
a loop), with no new name; (b) python-flint (×1.4–18 over PARI, raw) is prototyped first for
`factor` and `det` with ER2's conversions, and decided on its end-to-end figures; (c)
`ER2_NO_USER_GP=1` skips the user's `.gp` files. Done the same day: (a) in `pari_backend._table._batch`, one GP
`vector` per function, read back as text (×6–7 over a loop, `tests/dispatch/test_batch.py`); (c) in
`load_user_gp`. (b) Prototyped the same day (`det` ×4, `factor` over Z ×3–9.5, end to end) and
accepted by the maintainer: `er2/backends/flint_backend.py`, the extra `er2[flint]`; `det` of an
ER2 matrix over Z is a table route, `factor` of an ER2 polynomial over Z a route for ER2 values
tried before `pari_rational` (`_route.FLINT`); `tests/dispatch/test_flint.py` compares both with PARI. Extended on 2026-12-06,
measured end to end: `rank` and `charpoly` over Z, `factor` over Q, `gcd` over Z; FLINT's
`inverse` (slower from 10x10) and `det` over Q (×1.1–1.3) stay PARI's. Then `minpoly`, `kernel`, `rref`,
`smith_form`, `factor` modulo a prime, `resultant`, `discriminant`, and `isprime` below 2^64
(a proof there); `hermite_form` stays PARI's (another convention). Then the arithmetic functions
and `factor(n)` of 1 <= n < 2^64, where FLINT's factorization is certain; products and
`solve(A, b)` over Q; the kernel's echelon basis by FLINT's `rref`. At equal speed PARI is preferred,
the more mature engine (the maintainer, 2026-12-06): FLINT takes a call only where it is at
least ×1.3 faster, so the arithmetic functions go to it from 10^6 (`flint_arithmetic`).
