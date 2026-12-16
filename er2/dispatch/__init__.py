# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Public mathematical functions and their backends (ARCHITECTURE.md §3.4).

This is the only place that knows which backend computes what.  Each
entry of ``TABLE`` is a list of ``(predicate, implementation)`` pairs; a
public function calls the first implementation whose predicate accepts
its positional arguments.

``FUNCTIONS`` maps every public name to its function; the prelude
exposes them all.
"""

__all__ = ["FUNCTIONS", "TABLE", "implementation"]

from er2.backends import pari_backend

from . import _algebra, _matrices, _numbers, _series

# isort: off
# In this order: each module imports the ones before it.
from ._predicates import (  # noqa: F401
    _SympyBackend,
    anything,
    extension_univariate,
    matrix_domain,
    number,
    rational_univariate,
    rational_univariate_digits,
    series_product,
    symbolic,
    sympy_backend,
    truncated_series,
)
from ._predicates_matrix import (  # noqa: F401
    _RATIONAL_DET_SIZE,
    _matrix_of,
    _pari_rational,
    _rational_function_entry,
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
    square_rational_matrix,
)
from ._table import (  # noqa: F401
    TABLE,
    implementation,
)
from ._route import (  # noqa: F401
    _ELEMENTARY_MODULE,
    _RATIONAL_MODULE,
    _RATIONAL_OPTIONS,
    RATIONAL,
    TRIG,
    _accepting_rational,
    _call,
    _er2_types,
    _pari_route,
    _rational_argument,
    _to_sympy,
    _trace,
    _variable,
)
from ._algebra import (  # noqa: F401
    _modulus,
    _polynomial_variable,
    apart,
    cancel,
    collect,
    diff,
    discriminant,
    expand,
    factor,
    groebner,
    integrate,
    interpolate,
    isirreducible,
    limit,
    nroots,
    reduce,
    resultant,
    series,
    simplify,
    solve,
    summation,
)
from ._numbers import (  # noqa: F401
    carmichael,
    dedekind_psi,
    factorial,
    jordan_totient,
    liouville,
    piltz_tau,
    radical,
    unitary_sigma,
)
from ._matrices import (  # noqa: F401
    charpoly,
    det,
    echelon_form,
    hermite_form,
    inverse,
    kernel,
    minpoly,
    rank,
    smith_form,
)
from ._series import (  # noqa: F401
    generating_function,
    hadamard_product,
    series_laplace,
    series_reverse,
)
# isort: on

_SUBMODULES = (_algebra, _matrices, _numbers, _series)


def _public(name):
    """Return the dispatching public function for a PARI prelude row."""
    source = pari_backend.PRELUDE[name]

    def function(*args, **kwargs):
        return _call(name, *args, **kwargs)

    function.__name__ = function.__qualname__ = name
    function.__doc__ = source.__doc__
    return function


FUNCTIONS = {
    function.__name__: function
    for function in (
        expand,
        factor,
        simplify,
        collect,
        cancel,
        diff,
        integrate,
        limit,
        apart,
        interpolate,
        summation,
        nroots,
        solve,
        generating_function,
        series,
        series_laplace,
        series_reverse,
        factorial,
        dedekind_psi,
        piltz_tau,
        liouville,
        carmichael,
        unitary_sigma,
        jordan_totient,
        radical,
        det,
        inverse,
        rank,
        kernel,
        charpoly,
        minpoly,
        resultant,
        discriminant,
        groebner,
        reduce,
        echelon_form,
        hadamard_product,
        hermite_form,
        smith_form,
        isirreducible,
    )
}
for _name in TABLE:
    if _name not in FUNCTIONS:
        FUNCTIONS[_name] = _public(_name)


for _name, _function in list(FUNCTIONS.items()):
    FUNCTIONS[_name] = _accepting_rational(_name, _function)
    # also where the function lives, for calls from its own module
    for _module in (globals(), *(m.__dict__ for m in _SUBMODULES)):
        if _module.get(_name) is _function:
            _module[_name] = FUNCTIONS[_name]
