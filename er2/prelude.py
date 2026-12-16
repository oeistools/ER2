# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""The initial namespace of every ER2 program (ARCHITECTURE.md §3.3).

The helpers named in ``er2.preparser`` (``__er2_int__``, ``__er2_sym__``)
are what generated code calls; they use reserved dunder names so that
user code such as ``from sympy import *`` can never shadow them.

The SymPy values (``pi``, ``sin``, ``_x``, ...) need SymPy, which takes
about 0.3 s to import.  Given a program's code, ``namespace`` includes
them only if the program uses them (``er2._lazy``).
"""

from __future__ import annotations

import dis
import types

from er2 import _lazy, config, dispatch, oeis, preparser
from er2.backends.pari_backend import pari
from er2.printing import latex, show
from er2.runtime.arithmetic import (
    dirichlet_convolution,
    moebius_transform,
    multiplicative,
)
from er2.runtime.dirichlet import DirichletSeries
from er2.runtime.elliptic import EllipticCurve
from er2.runtime.factorization import Factorization
from er2.runtime.finite_field import GF
from er2.runtime.infinity import oo
from er2.runtime.matrix import Matrix
from er2.runtime.modular import Mod
from er2.runtime.number_field import NumberField
from er2.runtime.numbers import (
    Integer,
    Rational,
    exact_div,
    exact_pow,
    literal,
)
from er2.runtime.qfb import Qfb
from er2.runtime.quadratic import I, sqrt

TYPE_CHECKING = False
if TYPE_CHECKING:  # annotations only: ``typing`` costs startup
    from typing import Any

# Public functions (CAS and number theory); they choose their backend in
# ``er2.dispatch``.
FUNCTIONS = tuple(dispatch.FUNCTIONS)

# SymPy constants and elementary functions, exposed as they are.
SYMPY_NAMES = (
    "pi",
    "E",
    "exp",
    "log",
    "sin",
    "cos",
    "tan",
    "cot",
    "sec",
    "csc",
    "sinh",
    "cosh",
    "tanh",
    "coth",
    "sech",
    "csch",
    "asin",
    "acos",
    "atan",
    "acot",
    "asec",
    "acsc",
    "Eq",
)

# Predefined symbols (D3): ``_x`` is the symbol ``x``, and so on.
PREDEFINED_SYMBOLS = ("x", "y", "z", "n", "k", "p")
_PREDEFINED_NAMES = {f"_{name}" for name in PREDEFINED_SYMBOLS}


# Names through which code can reach globals it does not name.
_DYNAMIC_NAMES = {"eval", "exec", "globals", "vars", "locals", "__import__"}


def symbols(names: str) -> tuple[Any, ...]:
    """Return a tuple of symbols for the comma-separated ``names``.

    SymPy symbols, or ER2 ``Symbol`` objects when ``er2.config``'s
    ``rational_core`` is on (D26).
    """
    if config.rational_core:
        from er2.runtime import rational

        parts = [p.strip() for p in names.replace(" ", ",").split(",")]
        return tuple(rational.symbol(p) for p in parts if p)
    result = _lazy.sympy().symbols(names, seq=True)
    return tuple(result)


ELEMENTARY_NAMES = (
    "sin", "cos", "tan", "cot", "sec", "csc",
    "exp", "sinh", "cosh", "tanh", "coth", "sech", "csch",
)  # fmt: skip


def _elementary_core() -> bool:
    return config.elementary_core and config.rational_core


def sympy_names() -> set[str]:
    """Return the prelude names whose values are SymPy objects.

    With ER2's own symbolic core (D26–D28), ``_x`` and ``sin``, ``exp``…
    are ER2's, so using them does not load SymPy.
    """
    names = set(SYMPY_NAMES)
    if _elementary_core():
        names -= set(ELEMENTARY_NAMES)
    if not config.rational_core:
        names |= {f"_{name}" for name in PREDEFINED_SYMBOLS}
    return names


def _uses(code: types.CodeType, wanted: set[str]) -> bool:
    """Whether compiled ``code`` (or a function in it) names ``wanted``."""
    pending = [code]
    while pending:
        current = pending.pop()
        if wanted & set(current.co_names):
            return True
        pending.extend(
            c for c in current.co_consts if isinstance(c, types.CodeType)
        )
    return False


def _names(code: types.CodeType) -> set[str]:
    """Return every global name that compiled ``code`` (or a function) uses."""
    found: set[str] = set()
    pending = [code]
    while pending:
        current = pending.pop()
        found.update(current.co_names)
        pending.extend(
            c for c in current.co_consts if isinstance(c, types.CodeType)
        )
    return found


_LOAD_OPS = {"LOAD_NAME", "LOAD_GLOBAL", "LOAD_FROM_DICT_OR_GLOBALS"}


def _loaded_names(code: types.CodeType) -> set[str]:
    """Return the global names ``code`` reads (not ``pari.log``)."""
    found: set[str] = set()
    pending = [code]
    while pending:
        current = pending.pop()
        found.update(
            str(i.argval)
            for i in dis.get_instructions(current)
            if i.opname in _LOAD_OPS
        )
        pending.extend(
            c for c in current.co_consts if isinstance(c, types.CodeType)
        )
    return found


def needs_sympy(code: types.CodeType) -> bool:
    """Whether compiled ``code`` may use a SymPy value of the prelude."""
    return _uses(code, sympy_names() | _DYNAMIC_NAMES)


def namespace(code: types.CodeType | None = None) -> dict[str, Any]:
    """Return a fresh dict with the ER2 prelude.

    With ``code`` (a compiled program), the SymPy values are included only
    if ``needs_sympy(code)``; without it, they always are.
    """
    ns = {
        preparser.INTEGER: literal,
        preparser.DIV: exact_div,
        preparser.POW: exact_pow,
        preparser.SYMBOLS: symbols,
        "Integer": Integer,
        "Rational": Rational,
        "GF": GF,
        "NumberField": NumberField,
        "EllipticCurve": EllipticCurve,
        "DirichletSeries": DirichletSeries,
        "Mod": Mod,
        "Matrix": Matrix,
        "I": I,
        "oo": oo,
        "sqrt": sqrt,
        "Factorization": Factorization,
        "Qfb": Qfb,
        "pari": pari,
        "oeis": oeis,
        "symbols": symbols,
        "latex": latex,
        "multiplicative": multiplicative,
        "dirichlet_convolution": dirichlet_convolution,
        "moebius_transform": moebius_transform,
        "show": show,
    }
    ns.update(dispatch.FUNCTIONS)
    if config.rational_core and (
        code is None or _uses(code, _PREDEFINED_NAMES | _DYNAMIC_NAMES)
    ):
        # Making a symbol starts PARI: only for code that names one, so a
        # program of plain numbers starts without it (D24)
        from er2.runtime import rational

        for name in PREDEFINED_SYMBOLS:
            ns[f"_{name}"] = rational.symbol(name)
    if code is None or needs_sympy(code):
        sympy = _sympy_for(code)
        if sympy is not None:
            for name in SYMPY_NAMES:
                ns[name] = getattr(sympy, name)
            if not config.rational_core:
                for name in PREDEFINED_SYMBOLS:
                    ns[f"_{name}"] = sympy.Symbol(name)
    if _elementary_core() and (
        code is None or _uses(code, set(ELEMENTARY_NAMES) | _DYNAMIC_NAMES)
    ):
        # ER2's own sin, exp... (D27, D28): no SymPy needed (D32)
        from er2.runtime import elementary

        ns.update(
            {name: getattr(elementary, name) for name in ELEMENTARY_NAMES}
        )
    return ns


def _sympy_for(code: types.CodeType | None) -> Any:
    """Return SymPy for the prelude, or None where it can be done without.

    Without SymPy installed (D34), a program that names one of its values
    (``pi``, ``sqrt``…) stops at once with an error naming them; the
    REPL, the kernel and a program that only uses ``eval`` start without
    those names.
    """
    try:
        return _lazy.sympy()
    except ModuleNotFoundError as error:
        if error.name != "sympy" or code is None:
            if code is None:
                return None
            raise
        used = sorted(_loaded_names(code) & sympy_names())
        if not used:
            return None
        raise _lazy.missing(", ".join(f"`{n}`" for n in used)) from None


def inject(
    target: dict[str, Any], code: types.CodeType | None = None
) -> dict[str, Any]:
    """Add the prelude to the ``target`` dict without overwriting names.

    ``code`` is the compiled program that will run in ``target``, if
    known; see ``namespace``.
    """
    for name, value in namespace(code).items():
        target.setdefault(name, value)
    return target
