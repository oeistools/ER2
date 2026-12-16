# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
r"""Rational functions over Q, computed by PARI (D25, D26).

A ``RationalFunction`` is a value built only from symbols, exact numbers,
``+ - * /`` and integer powers: a polynomial or a quotient of polynomials
in any number of variables.  It holds PARI's ``t_POL`` or ``t_RFRAC``,
so its arithmetic costs what PARI's costs, and it is always in canonical
form: expanded, over a common denominator, in lowest terms
(``(x + 1)^2`` is ``x^2 + 2*x + 1``).  A result that has no variable left
is an ER2 number (``x - x`` is ``0``).

Anything outside that fragment (``sin(x)``, ``sqrt(2)``, a float, a
power with a non-integer exponent, a SymPy object) makes the value a
SymPy expression; it never becomes a PARI series, which would change its
meaning (D25).  SymPy functions accept these values through
``_sympy_()``, and the SymPy methods this type does not define fall back
to the SymPy form with a one-time ``ER2PerformanceWarning``.

This is the one ER2 type that keeps a PARI object alive (D26c, relaxing
the M4 rule): cypari2 moves a kept object off PARI's stack, so it
survives ``set_stack``.  A value made inside a Python callback that PARI
runs (``pari.sum(f, ...)``) cannot keep one, so it keeps its SymPy form
and rebuilds the PARI object the first time it is used outside.
Printing and LaTeX go through the SymPy form, built once per value.
"""

from __future__ import annotations

import warnings
from fractions import Fraction

from er2 import _lazy, config
from er2.config import ER2PerformanceWarning
from er2.printing import latex

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any

__all__ = [
    "FactoredForm",
    "PartialFractions",
    "RationalFunction",
    "Symbol",
    "symbol",
]

# PARI types of a result: numbers become ER2 numbers, these two stay
_NUMBER_TYPES = {"t_INT", "t_FRAC"}
_VALUE_TYPES = {"t_POL", "t_RFRAC"}
# PARI's messages for a division by zero
_DIVISION_ERRORS = ("division by", "impossible inverse", "zero denominator")


_WARNED: set[str] = set()


def _warn_slow(name, stacklevel=3):
    """Warn once per method name that it runs on the SymPy form."""
    if name not in _WARNED:
        _WARNED.add(name)
        warnings.warn(
            f"RationalFunction.{name} runs on the SymPy form, which is "
            "slower; it may become native in a later version",
            ER2PerformanceWarning,
            stacklevel=stacklevel,
        )


_STARTED: list[
    Any
] = []  # the PARI backend once started: every operation needs it


def _backend():
    """Return the PARI backend, started (imported lazily, once)."""
    if _STARTED:
        return _STARTED[0]
    from er2.backends import pari_backend

    pari_backend.start()
    _STARTED.append(pari_backend)
    return pari_backend


def _new(cls, gen):
    """Make a value of ``cls`` that holds ``gen`` (or its SymPy form)."""
    value = cls.__new__(cls)
    value._gen, value._sympy = None, None
    backend = _backend()
    if backend.in_callback():
        # made inside a callback PARI runs: its PARI object lives on the
        # temporary stack and cannot be kept (D26c); keep the SymPy form
        value._sympy = backend.from_pari(gen)
    else:
        value._gen = gen
    return value


def _wrap(gen):
    """Return a PARI result as a RationalFunction or an ER2 number."""
    gen = _backend().PARI.simplify(gen)  # a constant polynomial is a number
    kind = str(gen.type())
    if kind in _NUMBER_TYPES:
        from er2.runtime.numbers import normalize

        return normalize(
            Fraction(int(gen.numerator()), int(gen.denominator()))
        )
    if kind not in _VALUE_TYPES:
        raise TypeError(f"not a rational function: PARI type {kind}")
    return _new(RationalFunction, gen)


def _operand(other):
    """Return ``other`` as a PARI object, or None if it leaves the type."""
    if isinstance(other, RationalFunction):
        return other._pari()
    if isinstance(other, bool):
        return None
    if isinstance(other, int):
        return _backend().PARI(int(other))
    if isinstance(other, Fraction):
        return _backend().PARI(other.numerator) / other.denominator
    return None


def _leaves(other):
    """Whether ``other`` turns a RationalFunction into a SymPy value."""
    if isinstance(other, float) or type(other).__name__ in (
        "Real",
        "QuadraticNumber",
        "Infinity",
    ):
        return True  # a float, a Real (D34), sqrt(2), I (D36), oo (D38)
    return _lazy.sympy_loaded() and isinstance(other, _lazy.sympy().Basic)


def _pari_call(operation, *args):
    """Run a PARI operation; a division by zero is ZeroDivisionError."""
    try:
        return _wrap(operation(*args))
    except Exception as err:
        if any(text in str(err) for text in _DIVISION_ERRORS):
            raise ZeroDivisionError(str(err)) from None
        raise


def _binary(name, operation):
    """Build an arithmetic operator: PARI, or SymPy if it leaves the type."""

    def method(self, other):
        g = _operand(other)
        if g is not None:
            return _pari_call(operation, self._pari(), g)
        if _leaves(other):
            return operation(self._sympy_(), _lazy.sympy().sympify(other))
        return NotImplemented

    method.__name__ = name
    method.__doc__ = f"``{name}`` in PARI; in SymPy if it leaves the type."
    return method


class RationalFunction:
    """A polynomial or rational function over Q (see the module docstring)."""

    __slots__ = ("_gen", "_sympy")
    _gen: Any
    _sympy: Any

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Refuse direct creation: values come from symbols and arithmetic."""
        raise TypeError(
            "RationalFunction values are built from symbols: sym x"
        )

    # -- arithmetic ---------------------------------------------------

    __add__ = _binary("__add__", lambda a, b: a + b)
    __radd__ = _binary("__radd__", lambda a, b: b + a)
    __sub__ = _binary("__sub__", lambda a, b: a - b)
    __rsub__ = _binary("__rsub__", lambda a, b: b - a)
    __mul__ = _binary("__mul__", lambda a, b: a * b)
    __rmul__ = _binary("__rmul__", lambda a, b: b * a)
    __truediv__ = _binary("__truediv__", lambda a, b: a / b)
    __rtruediv__ = _binary("__rtruediv__", lambda a, b: b / a)

    def __neg__(self) -> RationalFunction:
        """Return ``-self``."""
        return _wrap(-self._pari())

    def __pos__(self) -> RationalFunction:
        """Return ``self``."""
        return self

    def __pow__(self, exponent: Any) -> Any:
        """Integer powers in PARI; any other exponent gives SymPy."""
        if isinstance(exponent, int) and not isinstance(exponent, bool):
            return _pari_call(lambda a: a ** int(exponent), self._pari())
        if isinstance(exponent, Fraction) or _leaves(exponent):
            sympy = _lazy.sympy()
            return self._sympy_() ** sympy.sympify(exponent)
        return NotImplemented

    def __rpow__(self, base: Any) -> Any:
        """Return ``base^self``, a SymPy expression (``2^x``)."""
        sympy = _lazy.sympy()
        return sympy.sympify(base) ** self._sympy_()

    # -- comparison and hashing ---------------------------------------

    def __eq__(self, other: object) -> bool:
        """Compare as rational functions (canonical forms)."""
        g = _operand(other)
        if g is not None:
            return bool(self._pari() == g)
        if _leaves(other):
            return self._sympy_() == other
        return NotImplemented

    def __hash__(self) -> int:
        """Hash as the SymPy form, which compares equal to it.

        Without SymPy installed no SymPy form can exist, so the hash of
        the text is enough (D34).
        """
        try:
            return hash(self._sympy_())
        except ModuleNotFoundError as error:
            if error.name != "sympy":
                raise
            return hash((RationalFunction, repr(self)))

    def __bool__(self) -> bool:
        """Return True: zero is the number 0, never a RationalFunction."""
        return True

    # -- the two forms --------------------------------------------------

    def _pari(self) -> Any:
        """Return the PARI object (rebuilt if made inside a callback)."""
        if self._gen is not None:
            return self._gen
        backend = _backend()
        gen = backend.to_pari(self._sympy)
        if not backend.in_callback():
            self._gen = gen
        return gen

    def _sympy_(self) -> Any:
        """Return the SymPy form (built once, used to print and fall back)."""
        if self._sympy is None:
            from er2.backends.pari_backend import _output

            expr = _output.sympy_form(self._gen)
            sympy = _lazy.sympy()
            # PARI nests multivariate polynomials (x*(3*y - 3) + 2) and
            # keeps (x^2 + 1)/y as x^2/y + 1/y: SymPy's own form is the
            # expanded polynomial, or one fraction of two of them
            if expr.as_numer_denom()[1] != 1:
                expr = sympy.cancel(expr)
            else:
                expr = sympy.expand(expr)
            self._sympy = expr
        return self._sympy

    # -- SymPy's methods, native (D26 step 2b) -------------------------

    def _fallback(self, name, *args, **kwargs):
        """Call the SymPy method ``name`` on the SymPy form (slow path)."""
        _warn_slow(name, stacklevel=4)  # the caller of the method
        return getattr(self._sympy_(), name)(*args, **kwargs)

    def subs(self, *args: Any, **kwargs: Any) -> Any:
        """Substitute, as SymPy's ``subs``: ``f.subs(x, 2)``, ``{x: y}``.

        In PARI when every old value is a symbol, every new one is a
        rational function or an exact number, and no new value contains
        an old symbol (so the order of the substitutions cannot matter).
        A substitution that divides by zero gives SymPy's answer
        (``zoo`` or ``nan``), not an error.
        """
        pairs = _substitutions(args) if not kwargs else None
        if pairs is not None:
            subst = _backend().PARI.subst

            def substitute(g):
                for var, value in pairs:
                    g = subst(g, var, value)
                return g

            try:
                return _pari_call(substitute, self._pari())
            except ZeroDivisionError:
                pass
        return self._fallback("subs", *args, **kwargs)

    def diff(self, *symbols: Any, **kwargs: Any) -> Any:
        """Differentiate: ``f.diff(x)``, ``f.diff(x, 2)``, ``f.diff(x, y)``."""
        if kwargs:
            return self._fallback("diff", *symbols, **kwargs)
        from er2.backends import pari_rational

        return pari_rational.diff(self, *symbols)

    def simplify(self, *args: Any, **kwargs: Any) -> Any:
        """Return SymPy's ``simplify``; without SymPy, ``self`` (D40).

        The value is always in lowest terms; SymPy's form may be
        another, shorter one (``(3*x + 5)/(2*(x^2 + 1))``), equal in
        value.
        """
        if not args and not kwargs and not _lazy.sympy_installed():
            return self
        return self._fallback("simplify", *args, **kwargs)

    def expand(self, *args: Any, **kwargs: Any) -> Any:
        """Return ``self``: it is always expanded (options go to SymPy)."""
        if args or kwargs:
            return self._fallback("expand", *args, **kwargs)
        return self

    @property
    def free_symbols(self) -> set[Any]:
        """The SymPy symbols that occur in ``self``, as SymPy gives them."""
        sympy = _lazy.sympy()
        return {
            sympy.Symbol(str(v))
            for v in _backend().PARI.variables(self._pari())
        }

    def as_numer_denom(self) -> tuple[Any, Any]:
        """Return ``(p, q)`` with ``self = p/q``, as SymPy writes them."""
        from er2.backends import pari_rational

        p, q = pari_rational.numerator_denominator(self)
        return _wrap(p), _wrap(q)

    def coeff(self, x: Any, n: Any = 1, right: bool = False) -> Any:
        """Return the coefficient of ``x^n``, as SymPy's ``coeff``."""
        from er2.backends import pari_rational

        if (
            not right
            and isinstance(x, Symbol)
            and isinstance(n, int)
            and not isinstance(n, bool)
            and n >= 0
            and pari_rational.is_polynomial(self)
        ):
            g = _backend().PARI.polcoef(self._pari() + 0, int(n), x._pari())
            return _wrap(g)
        return self._fallback("coeff", x, n, right=right)

    def __getattr__(self, name: str) -> Any:
        """Fall back to the SymPy form for the methods not defined here."""
        if name.startswith("_") or name == "name":
            # protocol probes (IPython's _repr_*_, copy, pickle...) and our
            # own slots: never the SymPy fallback
            raise AttributeError(name)
        _warn_slow(name)
        return getattr(self._sympy_(), name)

    # -- output ---------------------------------------------------------

    def __repr__(self) -> str:
        """Return mathematical notation, as ER2 prints SymPy expressions.

        A polynomial is printed from its PARI object (D32), without
        loading SymPy; anything else through its SymPy form.
        """
        if self._gen is not None:
            from er2.backends import pari_printing

            text = pari_printing.text(self._gen)
            if text is not None:
                return text
        from er2.printing import er2_str

        return er2_str(self._sympy_())

    __str__ = __repr__

    def _latex(self, printer: Any) -> str:
        """Return the LaTeX, as SymPy writes it (its printer protocol).

        With ER2's own ``latex()`` and no options, a polynomial is
        written from its PARI object (D32); otherwise SymPy's printer
        writes the SymPy form.
        """
        if self._gen is not None and getattr(printer, "options", None) == {}:
            from er2.backends import pari_printing

            tex = pari_printing.latex(self._gen)
            if tex is not None:
                return tex
        return printer._print(self._sympy_())

    def _repr_latex_(self) -> str:
        """Render as math in Jupyter and Quarto (``config.display_math``)."""
        return latex(self, display=config.display_math)._repr_latex_()

    # -- copying and pickling -------------------------------------------

    def __copy__(self) -> RationalFunction:
        """Return ``self``: values are immutable."""
        return self

    def __deepcopy__(self, memo: Any) -> RationalFunction:
        """Return ``self``: values are immutable."""
        return self

    def __reduce__(self) -> tuple[Any, ...]:
        """Pickle as the SymPy form, rebuilt in PARI when loaded."""
        return (_from_sympy, (self._sympy_(),))


class Symbol(RationalFunction):
    """A symbol: the rational function ``x`` (``sym x``)."""

    __slots__ = ("name",)

    def __reduce__(self) -> tuple[Any, ...]:
        """Pickle as its name."""
        return (symbol, (self.name,))


class FactoredForm(RationalFunction):
    """What ``factor`` returns for a rational function: ``(x - 1)*(x + 1)``.

    Its value is the rational function itself, in canonical form (D26),
    so arithmetic, comparison and every function treat it as that
    value; only its text, its LaTeX and its SymPy form are the factored
    product, written as SymPy's ``factor`` writes it (D34).  The factors
    are kept as plain data: ``(coefficient, ((name, k), ...))`` terms of
    each factor, with its exponent, negative in the denominator.
    """

    __slots__ = ("_raw", "_terms", "_unit")
    _raw: tuple[tuple[Any, int], ...]
    _terms: tuple[tuple[tuple[Any, ...], int], ...] | None
    _unit: Fraction

    @property
    def _factors(self) -> tuple[tuple[tuple[Any, ...], int], ...]:
        """The factors as ``(terms, exponent)``, computed when first printed.

        ``factor`` keeps PARI's polynomials (``_raw``) and orders their
        terms as SymPy prints them only here: that ordering was most of a
        call's time (×7 for ``factor(f, modulus=7)`` at degree 12).
        """
        if self._terms is None:
            from er2.backends import pari_printing

            terms = []
            for p, k in self._raw:
                if not isinstance(p, tuple):
                    p = pari_printing.polynomial_terms(p)
                    if p is None:
                        raise TypeError("a factor is not a polynomial over Q")
                terms.append((tuple(p), k))
            self._terms = tuple(terms)
        return self._terms

    def _node(self) -> Any:
        """Return the product as a ``sympy_like`` node."""
        from er2.backends import sympy_like as sl

        factors = []
        for terms, k in self._factors:
            items = []
            for c, monomial in terms:
                powers = [
                    sl.Sym(n) if e == 1 else sl.Pow(sl.Sym(n), e)
                    for n, e in monomial
                ]
                items.append(sl.mul(sl.Num(c), *powers))
            base = items[0] if len(items) == 1 else sl.add(*items)
            factors.append(base if k == 1 else sl.Pow(base, k))
        # sympy's _keep_coeff: the unit in front, never distributed
        if len(factors) == 1 and self._unit == 1:
            return factors[0]
        return sl.Mul(self._unit, tuple(factors))

    def _sympy_(self) -> Any:
        """Return SymPy's factored product, as ``sympy.factor`` gives it."""
        if self._sympy is None:
            from er2._sympy_internals import keep_coeff

            sympy = _lazy.sympy()
            factors = []
            for terms, k in self._factors:
                poly = sympy.Add(
                    *(
                        sympy.Rational(c.numerator, c.denominator)
                        * sympy.Mul(
                            *(sympy.Symbol(n) ** e for n, e in monomial)
                        )
                        for c, monomial in terms
                    )
                )
                factors.append(poly**k)
            unit = sympy.Rational(self._unit.numerator, self._unit.denominator)
            self._sympy = keep_coeff(unit, sympy.Mul(*factors))
        return self._sympy

    def __repr__(self) -> str:
        """Return the factored product, as ER2 prints SymPy's."""
        from er2.backends import sympy_like

        try:
            return sympy_like.text(self._node())
        except sympy_like.Unsupported:
            from er2.printing import er2_str

            return er2_str(self._sympy_())

    __str__ = __repr__

    def _latex(self, printer: Any) -> str:
        """Return the LaTeX of the factored product, as SymPy writes it."""
        if getattr(printer, "options", None) == {}:
            from er2.backends import sympy_like

            try:
                tex = sympy_like.latex(self._node())
            except sympy_like.Unsupported:
                tex = None
            if tex is not None:
                return tex
        return printer._print(self._sympy_())


class PartialFractions(RationalFunction):
    """What ``apart`` returns: ``1/(3*(x - 1)) - 2/(3*(2*x + 1))``.

    As ``FactoredForm``, its value is the rational function itself (D26)
    and only its text, LaTeX and SymPy form are the partial fractions,
    written as SymPy's ``apart`` writes them (D35d).  The parts are plain
    data: the polynomial part's terms, and ``(coefficient, numerator
    terms, factor terms, k)`` for each fraction ``c*P/g^k``.
    """

    __slots__ = ("_fractions", "_polynomial")
    _polynomial: tuple[Any, ...]
    _fractions: tuple[tuple[Any, ...], ...]

    @staticmethod
    def _poly_node(terms):
        from er2.backends import sympy_like as sl

        items = []
        for c, monomial in terms:
            powers = [
                sl.Sym(n) if e == 1 else sl.Pow(sl.Sym(n), e)
                for n, e in monomial
            ]
            items.append(sl.mul(sl.Num(c), *powers))
        return items[0] if len(items) == 1 else sl.add(*items)

    def _node(self) -> Any:
        """Return the sum of the parts as a ``sympy_like`` node."""
        from er2.backends import sympy_like as sl

        items = []
        if self._polynomial:
            items.append(self._poly_node(self._polynomial))
        for c, numerator, factor, k in self._fractions:
            g = self._poly_node(factor)
            items.append(
                sl.mul(sl.Num(c), self._poly_node(numerator), sl.Pow(g, -k))
            )
        return items[0] if len(items) == 1 else sl.add(*items)

    @staticmethod
    def _sympy_poly(terms):
        sympy = _lazy.sympy()
        return sympy.Add(
            *(
                sympy.Rational(c.numerator, c.denominator)
                * sympy.Mul(*(sympy.Symbol(n) ** e for n, e in monomial))
                for c, monomial in terms
            )
        )

    def _sympy_(self) -> Any:
        """Return SymPy's partial fractions, as ``sympy.apart`` gives them."""
        if self._sympy is None:
            sympy = _lazy.sympy()
            items = [self._sympy_poly(self._polynomial)]
            for c, numerator, factor, k in self._fractions:
                # one Mul: c*P alone would distribute c over P's terms
                items.append(
                    sympy.Mul(
                        sympy.Rational(c.numerator, c.denominator),
                        self._sympy_poly(numerator),
                        self._sympy_poly(factor) ** -k,
                    )
                )
            self._sympy = sympy.Add(*items)
        return self._sympy

    def __repr__(self) -> str:
        """Return the partial fractions, as ER2 prints SymPy's."""
        from er2.backends import sympy_like

        try:
            return sympy_like.text(self._node())
        except sympy_like.Unsupported:
            from er2.printing import er2_str

            return er2_str(self._sympy_())

    __str__ = __repr__

    def _latex(self, printer: Any) -> str:
        """Return the LaTeX of the partial fractions, as SymPy writes it."""
        if getattr(printer, "options", None) == {}:
            from er2.backends import sympy_like

            try:
                tex = sympy_like.latex(self._node())
            except sympy_like.Unsupported:
                tex = None
            if tex is not None:
                return tex
        return printer._print(self._sympy_())


def partial_fractions(
    value: RationalFunction,
    polynomial: list[Any],
    fractions: list[tuple[Any, ...]],
) -> Any:
    """Return ``value`` as ``PartialFractions`` (D35d), or ``value`` itself.

    ``value`` holds the rational function; ``polynomial`` is the terms
    of its polynomial part and ``fractions`` the ``(c, numerator, factor,
    k)`` parts, terms as ``pari_printing.polynomial_terms`` gives them.
    A single fraction ``1/g^k`` or a polynomial is returned as it is.
    """
    if not fractions or (
        not polynomial
        and len(fractions) == 1
        and fractions[0][0] == 1
        and len(fractions[0][1]) == 1
    ):
        return value
    result = _new(PartialFractions, value._pari())
    result._polynomial = tuple(polynomial)
    result._fractions = tuple(
        (c, tuple(n), tuple(g), int(k)) for c, n, g, k in fractions
    )
    return result


def factored(
    value: RationalFunction,
    unit: Fraction,
    factors: list[tuple[list[Any], int]],
) -> Any:
    """Return ``value`` as a ``FactoredForm``, or ``value`` if not factored.

    ``value`` holds the product; ``factors`` are ``(factor, exponent)``,
    each factor a PARI polynomial over Q (its terms are ordered only
    when printed) or its terms as ``pari_printing.polynomial_terms``
    gives them.  A value
    with one factor to the first power and unit 1 is returned as it is.
    """
    # SymPy distributes a unit of ±1 over a single factor:
    # -(2*x + 3) is -2*x - 3.
    if unit in (1, -1) and len(factors) == 1 and factors[0][1] == 1:
        return value
    result = _new(FactoredForm, value._pari())
    result._unit = unit
    result._raw = tuple(
        (tuple(t) if isinstance(t, list) else t, int(k)) for t, k in factors
    )
    result._terms = None
    return result


def symbol(name: str) -> Symbol:
    """Return the ER2 symbol called ``name``."""
    value = _new(Symbol, _backend().variable(name))
    value.name = name
    return value


def _substitutions(args):
    """Return ``subs`` arguments as PARI pairs, or None for SymPy's route.

    None unless every old value is a symbol (ER2's, or SymPy's of the
    same name), every new one is in the rational fragment, and no new
    value contains an old symbol.
    """
    if len(args) == 2:
        items = [tuple(args)]
    elif len(args) == 1 and isinstance(args[0], dict):
        items = list(args[0].items())
    elif len(args) == 1 and isinstance(args[0], (list, tuple)):
        items = list(args[0])
        if not all(
            isinstance(i, (list, tuple)) and len(i) == 2 for i in items
        ):
            return None
    else:
        return None
    pairs, old = [], set()
    for var, value in items:
        if (
            _lazy.is_sympy(var)
            and var.is_Symbol
            and var == _lazy.sympy().Symbol(var.name)  # no assumptions
        ):
            var = symbol(var.name)  # a polynomial PARI returned (D34)
        if _lazy.is_sympy(value) and value.is_Rational:
            value = Fraction(int(value.p), int(value.q))
        if not isinstance(var, Symbol):
            return None
        g = _operand(value)
        if g is None:
            return None
        pairs.append((var._pari(), g))
        old.add(var.name)
    PARI = _backend().PARI  # noqa: N806 (PARI's name)
    for _, g in pairs:
        if old & {str(v) for v in PARI.variables(g)}:
            return None
    return pairs


def _from_sympy(expr: Any) -> Any:
    """Rebuild a pickled value from its SymPy form."""
    return _wrap(_backend().to_pari(expr))
