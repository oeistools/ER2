# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""The dispatch table: ``(predicate, implementation)`` pairs per name."""

from collections.abc import Callable

from er2.backends import pari_backend
from er2.runtime import matrix as matrix_runtime

from ._predicates import (
    _SympyBackend,
    anything,
    elementary_series,
    exact_sequence,
    extension_univariate,
    number,
    power_series,
    rational_univariate,
    rational_univariate_digits,
    series_product,
    symbolic,
    sympy_backend,
    truncated_series,
)
from ._predicates_flint import (
    _flint_backend,
    flint_arithmetic,
    flint_charpoly,
    flint_integer_any_matrix,
    flint_integer_matrix,
    flint_linear_system,
    flint_minpoly,
    flint_one_positive,
    flint_prime_test,
    flint_rational_matrix,
    flint_smith,
)
from ._predicates_matrix import (
    _pari_rational,
    er2_matrix,
    finite_field_element,
    integer_matrix,
    linear_system,
    matrix,
    modular_polynomials,
    polynomial_mod,
    rational_function_matrix,
    rational_function_system,
    rational_linear_system,
    rational_matrix,
    rational_polynomials,
    square_er2_matrix,
    square_rational_matrix,
)


def _elementary_series(expr, x, x0, n, dir):  # noqa: A002 (SymPy's name)
    """PARI's series of an elementary SymPy expression, or SymPy's (D35a).

    PARI answers when every coefficient comes out rational; otherwise
    (``log(x)``, ``sqrt(2 + x)``) SymPy does, with the same arguments.
    """
    (symbol,) = expr.free_symbols if x is None else (x,)
    result = pari_backend.elementary_series(expr, symbol, n)
    if result is not None:
        return result
    return sympy_backend("series").resolve()(expr, x, x0, n, dir)


def flint_backend_arithmetic():
    """Return FLINT's arithmetic routes: ER2 name -> ``flint_backend`` name."""
    from er2.backends import flint_backend

    return flint_backend.ARITHMETIC


def _flint_solve(matrix, rhs):
    """FLINT's ``solve(A, b)``; a singular ``A`` gets PARI's error (D37b)."""
    from er2.backends import flint_backend

    try:
        return flint_backend.solve_linear(matrix, rhs)
    except ZeroDivisionError:
        return pari_backend.solve_linear(matrix, rhs)  # raises its error


_flint_solve.__module__ = "er2.backends.flint_backend"


def _flint(name):
    """Return ``flint_backend.<name>``, imported when first called (D37b)."""

    def call(*args, **kwargs):
        return getattr(_flint_backend(), name)(*args, **kwargs)

    call.__name__ = call.__qualname__ = name
    call.__module__ = "er2.backends.flint_backend"
    return call


def _unchanged(value):
    """Return ``value``: it is already in canonical form."""
    return value


TABLE: dict[str, list[tuple[Callable[..., object], object]]] = {
    "expand": [
        (power_series, _unchanged),
        (series_product, pari_backend.expand_series),
        (anything, sympy_backend("expand")),
    ],
    "factor": [
        (modular_polynomials, pari_backend.factor_polynomial_mod),
        (rational_univariate, pari_backend.factor_polynomial),
        (extension_univariate, pari_backend.factor_extension),
        (symbolic, sympy_backend("factor")),
        (number, pari_backend.factor),
    ],
    "simplify": [(anything, sympy_backend("simplify"))],
    "collect": [(anything, sympy_backend("collect"))],
    "cancel": [(anything, sympy_backend("cancel"))],
    "diff": [(anything, sympy_backend("diff"))],
    "integrate": [(anything, sympy_backend("integrate"))],
    "apart": [(anything, sympy_backend("apart"))],
    "limit": [(anything, sympy_backend("limit"))],
    "interpolate": [(anything, sympy_backend("interpolate"))],
    "summation": [(anything, sympy_backend("summation"))],
    "nroots": [
        (rational_univariate_digits, pari_backend.nroots),
        (anything, sympy_backend("nroots")),
    ],
    "solve": [
        (flint_linear_system, _flint_solve),
        (rational_linear_system, pari_backend.solve_linear),
        (rational_function_system, _pari_rational("solve_linear")),
        (linear_system, sympy_backend("solve_linear")),
        (anything, sympy_backend("solve")),
    ],
    "series": [
        (elementary_series, _elementary_series),
        (anything, sympy_backend("series")),
    ],
    # Exact: PARI's ``n!`` for integers, SymPy for symbols (``factorial``
    # in PARI returns a real number).
    "factorial": [
        (number, pari_backend.factorial),
        (anything, sympy_backend("factorial")),
    ],
    "dedekind_psi": [(anything, pari_backend.dedekind_psi)],
    "piltz_tau": [(anything, pari_backend.piltz_tau)],
    "liouville": [(anything, pari_backend.liouville)],
    "carmichael": [(anything, pari_backend.carmichael)],
    "unitary_sigma": [(anything, pari_backend.unitary_sigma)],
    "jordan_totient": [(anything, pari_backend.jordan_totient)],
    "radical": [(anything, pari_backend.radical)],
    # Linear algebra (M5, D12): PARI over Q, SymPy for other entries.  An
    # ER2 Matrix over Q(x, y, ...) goes to PARI too (D34 step 5).
    "det": [
        (flint_integer_matrix, _flint("det")),
        (square_rational_matrix, pari_backend.det),
        (rational_function_matrix, _pari_rational("det")),
        (matrix, sympy_backend("det")),
    ],
    "inverse": [
        (square_rational_matrix, pari_backend.inverse),
        (square_er2_matrix, pari_backend.inverse),
        (matrix, sympy_backend("inverse")),
    ],
    "rank": [
        (flint_integer_any_matrix, _flint("rank")),
        (rational_matrix, pari_backend.rank),
        (er2_matrix, pari_backend.rank),
        (matrix, sympy_backend("rank")),
    ],
    "kernel": [
        (flint_rational_matrix, _flint("kernel")),
        (rational_matrix, pari_backend.kernel),
        (er2_matrix, pari_backend.kernel),
        (matrix, sympy_backend("kernel")),
    ],
    "charpoly": [
        (flint_charpoly, _flint("charpoly")),
        (finite_field_element, pari_backend.ff_charpoly),
        (square_rational_matrix, pari_backend.charpoly),
        (square_er2_matrix, pari_backend.charpoly),
        (matrix, sympy_backend("charpoly")),
    ],
    "minpoly": [
        (finite_field_element, pari_backend.ff_minpoly),
        (flint_minpoly, _flint("minpoly")),
        (square_rational_matrix, pari_backend.minpoly),
        (polynomial_mod, pari_backend.minpoly),
        (anything, sympy_backend("minimal_polynomial")),
    ],
    "isirreducible": [
        (modular_polynomials, pari_backend.isirreducible),
        (rational_univariate, pari_backend.isirreducible),
        (anything, sympy_backend("isirreducible")),
    ],
    # Resultants (M5, task 5): PARI over Q, SymPy for symbolic
    # coefficients.  Both follow the standard sign (ARCHITECTURE §3.4).
    "resultant": [
        (rational_polynomials, pari_backend.resultant),
        (anything, sympy_backend("resultant")),
    ],
    "discriminant": [
        (rational_polynomials, pari_backend.discriminant),
        (anything, sympy_backend("discriminant")),
    ],
    # Gröbner bases (M5, task 6): SymPy only, PARI has none.
    "groebner": [(anything, sympy_backend("groebner"))],
    "reduce": [(anything, sympy_backend("reduce_polynomial"))],
    "echelon_form": [
        (er2_matrix, matrix_runtime.echelon_form),
        (matrix, sympy_backend("echelon_form")),
    ],
    "hadamard_product": [
        (truncated_series, pari_backend.hadamard_product),
    ],
    "generating_function": [
        (exact_sequence, _pari_rational("generating_function")),
        (anything, sympy_backend("generating_function")),
    ],
    "series_reverse": [
        (truncated_series, pari_backend.series_reverse),
    ],
    "series_laplace": [
        (truncated_series, pari_backend.series_laplace),
    ],
    # FLINT for ER2 matrices over Z (×2–3, the same matrix as PARI's)
    "hermite_form": [
        (flint_smith, _flint("hermite_form")),
        (integer_matrix, pari_backend.hermite_form),
    ],
    "smith_form": [
        (flint_smith, _flint("smith_form")),
        (integer_matrix, pari_backend.smith_form),
    ],
}
# The other PARI prelude functions; gcd and lcm of expressions use SymPy.
for _name, _function in pari_backend.PRELUDE.items():
    if _name not in TABLE:
        TABLE[_name] = [(anything, _function)]
for _name in ("gcd", "lcm"):
    TABLE[_name].insert(0, (symbolic, sympy_backend(_name)))
TABLE["gcd"].insert(0, (modular_polynomials, pari_backend.gcd_mod))
# FLINT's proof where it is faster than PARI's: below 2^80, from 2^360 (D37b)
TABLE["isprime"].insert(0, (flint_prime_test, _flint("isprime")))


# FLINT for arithmetic functions of 1 <= n < 2^64, where its factorization
# is certain: ×7–55 over PARI's proven one on random n near 10^18
for _name, _target in flint_backend_arithmetic().items():
    if _name == "factor":  # ×2 over PARI at every size (10^3 included)
        _accepts = flint_one_positive
    else:
        _accepts = flint_arithmetic
    TABLE[_name].insert(0, (_accepts, _flint(_target)))


def implementation(name, args, kwargs=None):
    """Return the implementation of ``name`` for these arguments."""
    kwargs = kwargs or {}
    for accepts, function in TABLE[name]:
        if accepts(args, kwargs):
            if isinstance(function, _SympyBackend):
                return function.resolve()
            return function
    kind = type(args[0]).__name__ if args else "no"
    raise TypeError(f"{name}() does not support {kind} arguments")
