# D11 — `x^2` in `print()`

**✅ Resolved (2026-09-18): only in ER2 sessions.** SymPy results
are plain SymPy objects, so `print(f)` uses SymPy's printer. The ER2 entry points (CLI, REPL,
`er2` kernel, `%load_ext er2`) call `er2.printing.install()`, which makes ER2's printer SymPy's
default for that process. The change can be undone with `uninstall()`. A plain `import er2` from
Python changes nothing. Side effect, accepted: inside an ER2 session, SymPy objects created by
libraries also print as `x^2`. `sympify("x^2")` still reads that correctly.
