# Proposal: exponentials and hyperbolic functions in PARI (D28)

| | |
| --- | --- |
| Status | **Accepted** by the maintainer on 2026-11-29, all five as proposed: D28a (1), D28b (1) one type `ElementaryFunction` (the rename of `TrigFunction`), D28c (1) exponential form, D28d as D27, D28e (1) constants out of scope. **Steps 1–3 done** (2026-11-29): `er2/runtime/elementary.py` (renamed from `trig.py`), `er2/backends/pari_elementary.py`, `tests/runtime/test_elementary.py`; LANGUAGE.md §6.2 R6; on by default with D27's switch, now `elementary_core` |
| Follows | D27 (trigonometric expressions through Euler's formula), [TRIG_PROPOSAL.md](TRIG_PROPOSAL.md) |
| Measurements | `uv run python tools/exp_costs.py` (PARI 2.17.2, cypari2 2.2.4, SymPy 1.14.0) |

## 1. The idea

D27 writes `sin` and `cos` with `z = e^(ix)`. The same move with `w = e^x` covers the real
exponential and the hyperbolic functions:

```text
exp(kx) = w^k        sinh x = (w - 1/w)/2        cosh x = (w + 1/w)/2        tanh x = sinh x / cosh x
```

A rational expression in `exp`, `sinh`, `cosh`, `tanh` (and `coth`, `sech`, `csch`) of arguments
linear in the symbols is a rational function in `w` over Q, which PARI computes in canonical form:
`cosh(x)^2 - sinh(x)^2` is `1` as soon as it is built. `x`, `e^x` and `e^(ix)` are algebraically
independent, so one value can hold all three (`x^2 e^(-x) sin(3x)`, a damped oscillation) as a
rational function in `x`, `w_x` and `z_x`. Derivatives follow (`d/dx w = w`), and the
antiderivative of `p(x) e^(kx)` is closed form by parts, as in D27.

## 2. What the measurements say

Computation only, with SymPy's cache cleared before each call; the conversion to SymPy for
printing comes on top (in D27 it made the end-to-end gain about ten times smaller than the
computation's). Measured while the test suite was running, so absolute times are noisy.

| Job | SymPy | SymPy time | PARI (w form) | × |
| --- | --- | ---: | ---: | ---: |
| identity cosh^2 x - sinh^2 x = 1 | `simplify` | 72 ms | 16 µs | 4 500 |
| identity tanh 2x = 2 tanh x / (1 + tanh^2 x) | `simplify` | 355 ms | 74 µs | 4 800 |
| expand (e^x + sinh 2x)^6 | `expand(rewrite(exp))` | 59 ms | 14 µs | 4 200 |
| integrate x^3 e^(2x) cosh x | `integrate` | 1.2 s | 54 µs | 22 000 |

## 3. Scope

**In:** `exp`, `sinh`, `cosh`, `tanh`, `coth`, `sech`, `csch` of arguments linear in the symbols
with rational coefficients, combined with rational functions and D27's trigonometric values by
`+ - * /` and integer powers.

**Out, to SymPy:** constants in the argument (`exp(x + 1)` = `e * exp(x)`, see D28e), non-linear
arguments (`exp(x^2)`), `exp(I*x)` written with SymPy's `I` (it is `cos x + i sin x`, already
covered by D27 without `I`), `log`, the inverse hyperbolic functions, floats.

## 4. Decisions for the maintainer

| ID | Question | Options | Proposal |
| --- | --- | --- | --- |
| D28a | Widen D25 again for this fragment? | (1) Yes, as D27 did. (2) No | (1) |
| D28b | The type | (1) One type for D27 and D28 together, so `e^(-x) sin x` is one value; `TrigFunction` (not released yet) renamed to `ElementaryFunction`. (2) A second type, `ExpFunction`, and mixed values become SymPy | (1): mixed values are the common case (damped oscillations, solutions of linear ODEs) |
| D28c | The printed normal form of the `w` part | (1) **Exponentials**: `sum c_k exp(kx)` (`cosh(x)^2` prints `exp(2*x)/4 + 1/2 + exp(-2*x)/4`). (2) **Hyperbolic**: pairs `w^k, w^-k` as `cosh(kx)`, `sinh(kx)` (`exp(x)` would print `sinh(x) + cosh(x)`) | (1): it is unique, it keeps `exp(x)` as written, and it is SymPy's `rewrite(exp)` |
| D28d | "Same answer" and `integrate` | The same as D27d and D27f: equality of value; antiderivatives up to a constant | As D27 |
| D28e | Constants in the argument (`exp(x + 1)`) | (1) Out, to SymPy. (2) `e` as one more independent variable | (1) now, as D27e |

What programs would notice: `cosh(x)^2` prints in exponentials; `exp(x)` of an ER2 symbol is no
longer a SymPy `exp` object (it compares equal and SymPy accepts it); `integrate` up to a constant.

## 5. Steps, if accepted

As D26 and D27, each merged only with `make check` green:

1. The type (or the rename of D28b), `exp`/`sinh`/`cosh`/`tanh`… of linear arguments, the
   printed form of D28c, mixed with D27's values; random tests by value against SymPy.
2. `diff`, `integrate` (polynomial times exponential times trigonometric, by parts), `series`,
   `subs`, `simplify`/`expand`.
3. Benchmarks, LANGUAGE.md, the switch on by default.
