# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Calling the chosen backend, and the PARI route for ER2 values."""

import sys

from er2 import _lazy

from ._table import implementation

# er2._trace while ``er2 --trace-backend`` runs, else None
_trace = None


def _call(name, *args, **kwargs):
    if _trace is not None:
        return _trace.call(
            name, lambda: implementation(name, args, kwargs), args, kwargs
        )
    return implementation(name, args, kwargs)(*args, **kwargs)


def _variable(x):
    """Return ``x``, or the symbol ``x`` when it is ``None``.

    ER2's own ``x`` (D26), so that ``charpoly(A)`` needs no SymPy; with
    the rational core switched off, SymPy's.
    """
    if x is not None:
        return x
    from er2 import config

    if config.rational_core:
        from er2.runtime.rational import symbol

        return symbol("x")
    return _lazy.sympy().Symbol("x")


# ER2 rational functions (D26, step 2).  Every public function goes
# through ``_accepting_rational``: a call whose arguments are
# RationalFunction values and exact numbers runs on PARI when
# ``pari_rational`` has the operation; any other call gets those values
# in their SymPy form, as before.  Programs that never create one pay a
# dictionary lookup (the rational module is not even imported).

RATIONAL = {
    "expand": "unchanged",
    "cancel": "unchanged",
    "collect": "collect",
    "series": "series",
    "solve": "solve",
    "interpolate": "interpolate",
    "summation": "summation",
    "diff": "diff",
    "gcd": "gcd",
    "lcm": "lcm",
    "resultant": "resultant",
    "discriminant": "discriminant",
    "factor": "factor",
    "nroots": "nroots",
    "generating_function": "generating_function",
    "limit": "limit",
    "apart": "apart",
    "integrate": "integrate",
}
# ER2 trigonometric values (D27, step 2): the same, with ``pari_elementary``
TRIG = {
    "expand": "unchanged",
    "cancel": "unchanged",
    "simplify": "unchanged",
    "diff": "diff",
    "integrate": "integrate",
    "series": "series",
    "limit": "limit",
}
# ER2 values that the optional FLINT engine computes faster (D37b); its
# function returns NotImplemented for what it does not take, and the
# call goes on to ``pari_rational``.
FLINT = {
    "factor": "factor",
    "gcd": "gcd",
    "resultant": "resultant",
    "discriminant": "discriminant",
}
# the routed functions whose options PARI's version handles itself
_RATIONAL_OPTIONS = {
    "series",
    "factor",
    "nroots",
    "generating_function",
    "limit",
}
_RATIONAL_MODULE = "er2.runtime.rational"
_ELEMENTARY_MODULE = "er2.runtime.elementary"
_LOGARITHMIC_MODULE = "er2.runtime.logarithmic"


def _er2_types():
    """Return the ER2 symbolic types loaded so far (D26, D27)."""
    kinds = (sys.modules[_RATIONAL_MODULE].RationalFunction,)
    trig = sys.modules.get(_ELEMENTARY_MODULE)
    return kinds if trig is None else (*kinds, trig.ElementaryFunction)


def _to_sympy(value):
    """Return ER2 symbolic values (also in lists) in SymPy form."""
    if isinstance(value, _er2_types()):
        return value._sympy_()
    if isinstance(value, (list, tuple)):
        return type(value)(_to_sympy(v) for v in value)
    return value


def _rational_argument(value):
    """Whether ``value`` may go to ``pari_rational``: also limits, points."""
    from er2.backends import pari_rational

    if isinstance(value, (list, tuple)):
        return all(map(_rational_argument, value))
    return (
        pari_rational.is_rational(value)
        or pari_rational.is_symbol(value)
        or pari_rational._infinity(value) != 0  # a limit at oo (D35b)
    )


def _pari_route(name, args, kwargs):
    """Return the PARI result for an ER2 call, or NotImplemented."""
    if kwargs and name not in _RATIONAL_OPTIONS:
        return NotImplemented
    trig = sys.modules.get(_ELEMENTARY_MODULE)
    if trig is not None and any(
        isinstance(a, trig.ElementaryFunction) for a in args
    ):
        from er2.backends import pari_elementary

        target = TRIG.get(name)
        if target is None or not all(map(pari_elementary.accepts, args)):
            return NotImplemented
        function = getattr(pari_elementary, target)
        if _trace is not None:
            return _trace.routed(name, function, args, kwargs)
        return function(*args, **kwargs)
    target = RATIONAL.get(name)
    if target is None:
        return NotImplemented
    if name in FLINT:  # D37b: FLINT first when installed, else PARI
        from er2.backends import flint_backend

        if flint_backend.available():
            function = getattr(flint_backend, FLINT[name])
            result = (
                _trace.routed(name, function, args, kwargs)
                if _trace is not None
                else function(*args, **kwargs)
            )
            if result is not NotImplemented:
                return result
    from er2.backends import pari_rational

    kind = sys.modules[_RATIONAL_MODULE].RationalFunction
    if any(
        isinstance(a, kind)
        or (
            name == "solve"  # a system: solve([x + y - 3, ...], [x, y])
            and isinstance(a, (list, tuple))
            and any(isinstance(e, kind) for e in a)
        )
        for a in args
    ) and all(
        _rational_argument(a)
        or (name == "limit" and isinstance(a, str))  # the direction
        for a in args
    ):
        function = getattr(pari_rational, target)
        if _trace is not None:
            return _trace.routed(name, function, args, kwargs)
        return function(*args, **kwargs)
    return NotImplemented


# functions that leave an exact number as it is: no engine needed
_IDENTITY_ON_NUMBERS = {"expand", "cancel", "simplify", "together"}


def _exact_number(value):
    from fractions import Fraction

    return not isinstance(value, bool) and isinstance(value, (int, Fraction))


def _accepting_rational(name, function):
    """Wrap a public function so it takes ER2 symbolic values."""
    identity = name in _IDENTITY_ON_NUMBERS

    def wrapper(*args, **kwargs):
        try:
            if (
                identity
                and len(args) == 1
                and not kwargs
                and _exact_number(args[0])
            ):
                from er2.runtime.numbers import normalize

                # expand(1/2) is 1/2, with or without SymPy
                value = args[0]
                return (
                    int(value) if isinstance(value, int) else normalize(value)
                )
            if (
                name == "diff"
                and args
                and _LOGARITHMIC_MODULE in sys.modules
                and isinstance(
                    args[0],
                    sys.modules[_LOGARITHMIC_MODULE].LogarithmicFunction,
                )
            ):
                return args[0].diff(*args[1:], **kwargs)  # D39, on PARI
            if (
                name == "simplify"
                and len(args) == 1
                and not kwargs
                and _RATIONAL_MODULE in sys.modules
                and isinstance(
                    args[0], sys.modules[_RATIONAL_MODULE].RationalFunction
                )
                and not _lazy.sympy_installed()
            ):
                return args[0]  # D40: lowest terms, without SymPy
            if _RATIONAL_MODULE not in sys.modules or (
                not kwargs and all(type(a) is int for a in args)
            ):
                return function(*args, **kwargs)
            kinds = (*_er2_types(), list, tuple)
            values = (*args, *kwargs.values())
            if not any(isinstance(a, kinds) for a in values):
                return function(*args, **kwargs)
            # NotImplemented: a case PARI's version leaves to SymPy
            result = _pari_route(name, args, kwargs)
            if result is not NotImplemented:
                return result
            return function(
                *(_to_sympy(a) for a in args),
                **{k: _to_sympy(v) for k, v in kwargs.items()},
            )
        except ModuleNotFoundError as error:
            # without SymPy (D34): name the function the user called
            if error.name == "sympy" and not str(error).startswith("`"):
                raise _lazy.missing(f"`{name}()`") from None
            raise

    wrapper.__name__ = wrapper.__qualname__ = function.__name__
    wrapper.__doc__ = function.__doc__
    wrapper.__wrapped__ = function
    return wrapper
