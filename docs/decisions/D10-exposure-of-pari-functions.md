# D10 — Exposure of PARI functions

**✅ Resolved (2026-09-19): curated prelude plus `pari.`**
Only the curated `prelude` rows (31) are top-level names. Every `prelude` and `namespace` row
(977) is reachable as `pari.<er2_name>`, with ER2 conversions applied. Exposing ~1,000
top-level names would shadow user variables and library imports, which conflicts with §1.1.
