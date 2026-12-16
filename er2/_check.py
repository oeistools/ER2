# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""``er2 --check-backends``: compute each call another way and compare.

A diagnostic, like ``er2 --trace-backend`` and built on the same hook
(``er2.dispatch._route._trace``): nothing changes until ``enable``
runs.  For each dispatched call, every other implementation in the
table whose predicate accepts the same arguments is run too; for a
call that an ER2 value (``RationalFunction``, ``ElementaryFunction``)
sends to PARI, the second opinion is the same call with the values in
SymPy form.  Each disagreement is printed to stderr; the program's own
output is unchanged.  The format may change in any release.

Agreement (D33c): ``==`` after converting both results to SymPy; then
``simplify(a - b) == 0``; numbers with a floating-point part to the
precision asked (``n`` digits, 15 by default).  Lists may agree in any
order.  A result with no common form, or another implementation that
raises, is counted as "not compared", never as agreement.
"""

import sys
from typing import Any

__all__ = ["disable", "enable", "summary"]

_state: dict[str, Any] = {"stream": None, "busy": False}
_counts = {"agree": 0, "disagree": 0, "not compared": 0}
_NOT_COMPARED = object()


def _where(function):
    """Return ``backend module.name`` for a report line."""
    from er2 import _trace

    module = getattr(function, "__module__", "?")
    name = getattr(function, "__qualname__", repr(function))
    return f"{_trace._backend(function)} {module}.{name}"


def _alternatives(name, args, kwargs, chosen):
    """Return the other implementations that accept these arguments."""
    from er2.dispatch._predicates import _SympyBackend
    from er2.dispatch._table import TABLE

    found = []
    for accepts, function in TABLE.get(name, ()):
        try:
            if not accepts(args, kwargs):
                continue
        except Exception:  # a predicate that cannot judge: skip it
            continue
        if isinstance(function, _SympyBackend):
            function = function.resolve()
        if function is not chosen and function not in found:
            found.append(function)
    return found


def _normalized(name, value):
    """Put a raw result in the form the public function returns.

    A public function may post-process what the table returns (``kernel``
    echelonizes its basis), so raw results are compared in that form.
    """
    if name == "kernel" and isinstance(value, list):
        from er2.dispatch._matrices import _echelon_basis

        return _echelon_basis(value)
    return value


def _comparable(value):
    """Return ``value`` in a form the comparison understands."""
    from er2.dispatch._route import _er2_types
    from er2.runtime.factorization import Factorization

    if isinstance(value, Factorization):
        return (value.unit, tuple(value))
    if isinstance(value, (list, tuple)):
        return [_comparable(v) for v in value]
    if isinstance(value, dict):
        return {_comparable(k): _comparable(v) for k, v in value.items()}
    if "er2.runtime.rational" in sys.modules and isinstance(
        value, _er2_types()
    ):
        return value._sympy_()
    return value


def _same(a, b, digits):
    """Whether two comparable results agree; ``_NOT_COMPARED`` if unknown."""
    if isinstance(a, list) and isinstance(b, list):
        return _same_lists(a, b, digits)
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            return _same_lists(sorted(a, key=str), sorted(b, key=str), digits)
        return _all(_same(a[k], b[k], digits) for k in a)
    try:
        if a == b:
            return True
    except Exception:
        pass
    return _same_values(a, b, digits)


def _all(results):
    """Combine answers: False wins, then not compared, then True."""
    results = list(results)
    if False in results:
        return False
    return _NOT_COMPARED if _NOT_COMPARED in results else True


def _same_lists(a, b, digits):
    """Whether two lists agree element by element, in any order."""
    if len(a) != len(b):
        return False
    in_order = _all(_same(x, y, digits) for x, y in zip(a, b, strict=True))
    if in_order is not False:
        return in_order
    left = list(b)
    for x in a:
        match = next(
            (i for i, y in enumerate(left) if _same(x, y, digits) is True),
            None,
        )
        if match is None:
            return False
        left.pop(match)
    return True


def _same_values(a, b, digits):
    """Compare two values in SymPy form (``simplify``, or numerically)."""
    from er2 import _lazy

    sympy = _lazy.sympy()
    try:
        a, b = sympy.sympify(a), sympy.sympify(b)
        difference = a - b
    except Exception:
        return _NOT_COMPARED
    try:
        if a.has(sympy.Float) or b.has(sympy.Float):
            size = abs(sympy.N(difference, digits + 5))
            scale = max(abs(sympy.N(a, digits + 5)), 1)
            return bool(size <= scale * sympy.Rational(10) ** (2 - digits))
        if isinstance(difference, sympy.MatrixBase):
            return bool(sympy.simplify(difference).is_zero_matrix)
        return bool(sympy.simplify(difference) == 0)
    except Exception:
        return _NOT_COMPARED


def _compare(name, args, kwargs, result, function, other, run_other):
    """Run the second opinion, compare, and report a disagreement."""
    _state["busy"] = True  # calls made inside are not checked again
    try:
        second = run_other()
        agree = _same(
            _comparable(_normalized(name, result)),
            _comparable(_normalized(name, second)),
            kwargs.get("n", 15),
        )
    except Exception:
        agree = _NOT_COMPARED
    finally:
        _state["busy"] = False
    if agree is _NOT_COMPARED:
        _counts["not compared"] += 1
        return
    _counts["agree" if agree else "disagree"] += 1
    if not agree:
        call = ", ".join(
            [repr(a) for a in args] + [f"{k}={v!r}" for k, v in kwargs.items()]
        )
        print(
            f"er2 check: {name}({call}) disagrees:\n"
            f"  {_where(function)}: {result!r}\n"
            f"  {other}: {second!r}",
            file=_state["stream"],
        )


def call(name, choose, args, kwargs):
    """Run a dispatched call, then every other implementation that fits."""
    function = choose()
    result = function(*args, **kwargs)
    if _state["busy"] or _state["stream"] is None:
        return result
    for alternative in _alternatives(name, args, kwargs, function):
        _compare(
            name,
            args,
            kwargs,
            result,
            function,
            _where(alternative),
            lambda f=alternative: f(*args, **kwargs),
        )
    return result


def routed(name, function, args, kwargs):
    """Run a call on an ER2 value, then the same call in SymPy form."""
    result = function(*args, **kwargs)
    if _state["busy"] or _state["stream"] is None:
        return result
    from er2.dispatch import FUNCTIONS
    from er2.dispatch._route import _to_sympy

    public = FUNCTIONS[name].__wrapped__
    _compare(
        name,
        args,
        kwargs,
        result,
        function,
        "the SymPy form",
        lambda: public(
            *(_to_sympy(a) for a in args),
            **{k: _to_sympy(v) for k, v in kwargs.items()},
        ),
    )
    return result


def summary():
    """Return the counts line printed at the end of a checked run."""
    return (
        f"er2 check: {_counts['agree']} agreed, "
        f"{_counts['disagree']} disagreed, "
        f"{_counts['not compared']} not compared"
    )


def enable(stream=None):
    """Start checking dispatched calls, reporting to ``stream``."""
    from er2.dispatch import _route

    _state["stream"] = sys.stderr if stream is None else stream
    for key in _counts:
        _counts[key] = 0
    _route._trace = sys.modules[__name__]


def disable():
    """Stop checking; return the number of disagreements."""
    from er2.dispatch import _route

    _route._trace = None
    _state["stream"] = None
    return _counts["disagree"]
