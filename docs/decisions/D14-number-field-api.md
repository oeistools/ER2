# D14 — Number-field API

**✅ Resolved (2026-09-19): a `NumberField` class.** A `NumberField(x^2 + 5)` class that runs `nfinit`
at once and `bnfinit` lazily on the first class-group or unit query, then caches it. Methods:
`degree`, `discriminant`, `integral_basis`, `class_number`, `class_group`, `units`,
`factor(p)` (prime ideals). Elements are `Mod(poly, modulus)` (`t_POLMOD`). `bnfinit` can take
minutes, so it follows D7 (Ctrl-C). Its results depend on GRH unless certified with
`bnfcertify`, which is a `certify=True` option. Rejected: plain functions
(`class_number(x^2 + 5)`), which would recompute `bnfinit` on every call.
