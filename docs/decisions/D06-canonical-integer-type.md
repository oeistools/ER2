# D6 — Canonical integer type

**✅ Resolved (2026-09-18): `class Integer(int)` (candidate A).** `sympy.Integer` vs `gmpy2.mpz` vs a custom class. Affects the
cost of converting to PARI and to SymPy, and ecosystem compatibility (§1.1): with the Sage model
every literal is an `Integer`, so libraries that check `isinstance(n, int)` would reject it.
Proposal to evaluate: `class Integer(int)` (a real `int` subclass whose `/` returns `Rational`),
converted to SymPy/PARI only at the backend boundary. Verify behavior with NumPy before deciding.

**Spike results (2026-09-18, Python 3.14, NumPy, SymPy 1.14, cypari2 2.2.4):**

| Check | A `Integer(int)` | B `sympy.Integer` | C `gmpy2.mpz` |
|---|---|---|---|
| `isinstance(n, int)` | yes | **no** | **no** |
| `range(n)`, `lst[n]`, `hash`, `math.sqrt(n)` | yes | yes | yes |
| `json.dumps(n)` | yes | **TypeError** | **TypeError** |
| `f"{n:03d}"` | yes | **TypeError** | yes |
| `np.zeros(n)` | yes | yes | yes |
| `np.array([n]).dtype` | `int64` | **`object`** | `int64` |
| `n / 3` | `5/3` (exact) | `5/3` (exact) | **`1.666…`** |
| `type(n + 1)` | `Integer` | `Integer` | `mpz` |
| SymPy `x**n`, `pari(n)`, `pari.eulerphi(n)` | yes | yes | yes |
| loop cost vs `int` (pure-Python prototype) | ×8.9 | ×36 | ×4 |

A is the only candidate that meets the whole §1.1 contract. Its overhead comes from the
pure-Python operator wrappers, and a C/Cython implementation can reduce it later. Large-number
work is not affected, because it runs inside PARI.

**M4 (2026-09-19): pure-Python optimization, measured.** The operators now call the `int` slot
and wrap the result directly, with no generic `normalize`. Literals are created once, in a
cache: `__er2_int__` is the `__getitem__` of a dict of `Integer`s. `a + b` went from 390 to
about 280 ns, against 34 ns for `int`. A tight numeric loop is about ×13 slower than plain
`int` (it was ×19). Method dispatch plus constructing the subclass (about 230 ns) is the floor
for any pure-Python `int` subclass, so a compiled `Integer` (Cython or C) is the next step if
that matters. It would need a compiled build and platform wheels, and it stays deferred
(user decision, 2026-09-19). Loops over `range(n)` use plain `int`s, and heavy arithmetic runs
in PARI. Current numbers are in docs/BENCHMARKS.md.
