# D30 — Arithmetic functions PARI lacks, and the user's own GP functions

**✅ Resolved (2026-11-29,
the user).** PARI has no Piltz or generalized Dedekind functions, as it had no `radical` or
`jordan_totient`. (a) The prelude gains the user's research functions, from his GP scripts and
OEIS wiki pages: `piltz_tau(n, k)` for any integer `k` (`tau_k(p^e) = binomial(e + k - 1, e)`,
"frozen" for `k <= 0`) and `dedekind_psi(n, k)`, `psi_k = J_2k / J_k`; and three classic ones:
`liouville`, `carmichael`, `unitary_sigma`. All are computed from PARI's factorization and
checked against the OEIS. (b) `@multiplicative` makes a multiplicative function from its value
at `p^e`; `dirichlet_convolution` and `moebius_transform` combine them. (c) The user's GP files
are **not** loaded from his project folders; instead, every `*.gp` in `~/.config/er2/gp/`
(`$XDG_CONFIG_HOME/er2/gp`) and in the directories of `ER2_GP_PATH` is read with PARI's `read`
when PARI starts (D24: no cost for programs that do not use PARI). Its functions are
`pari.<name>`, with ER2's conversions, and are not stable API (STABILITY.md N1); names of
PARI's own table win. A file PARI cannot read gives a `RuntimeWarning` naming it. No GP text is
built from values (D23): files go to `read` by path, and functions are found by name, an
identifier taken from the file.
