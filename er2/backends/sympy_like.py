# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
r"""A small model of SymPy expressions, to print them without SymPy (D32).

An ``ElementaryFunction`` prints as the SymPy expression its linearized
form builds (``exp(x)/2 + exp(-x)/2``, ``x^2*sin(x) + x*cos(x)``).
Importing SymPy to print it costs about 0.45 s, so this module builds
the same expression from a handful of node types (numbers, symbols,
integer powers, sums, products, ``exp``, ``sin``, ``cos``; ``log``,
``atan`` and square roots of integers for ``integrate``, D39) with the same
automatic simplifications, and prints it as SymPy's ``StrPrinter`` (with
ER2's ``^``) and ``LatexPrinter`` do.  The rules are ported from SymPy
(BSD licence):

- ``sort_key`` from ``Expr.sort_key`` and the ``class_key`` values;
- the order of terms from ``Expr.as_ordered_terms`` (``as_terms`` and
  ``decompose_power``: ``exp(2*x)`` is ``exp(x)`` squared there) and
  of factors from ``Mul.as_ordered_factors``;
- ``could_extract_minus_sign`` (``sin(-x + y)`` is ``-sin(x - y)``);
- ``Mul.flatten``: a rational times a sum, alone, is distributed;
  ``1/exp(x)`` is ``exp(-x)``;
- ``StrPrinter._print_Add``/``_print_Mul``, and ``LatexPrinter``'s.

Only what the linearized form of an ``ElementaryFunction`` produces is
modelled; ``latex`` returns ``None`` for anything else (a symbol whose
name SymPy translates, a power of a function), and the caller uses
SymPy.  The tests compare both printers with SymPy on random values.
"""

from __future__ import annotations

import math
import re
from fractions import Fraction

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any

_PREC_ADD, _PREC_MUL, _PREC_POW, _PREC_ATOM = 40, 50, 60, 1000
# SymPy's ``Function.class_key``: atan is not in its table (10000)
_FUNCTION_KEYS = {"exp": 10, "log": 11, "sin": 20, "cos": 21, "atan": 10000}
_PLAIN_LATEX_NAME = re.compile(r"[A-Za-z]")


class Unsupported(Exception):  # noqa: N818 (a signal, not an error)
    """Raised for what only SymPy can print."""


# -- nodes ------------------------------------------------------------------


class Node:
    """Base of the expression nodes: arithmetic as SymPy evaluates it."""

    __slots__ = ()

    def __add__(self, other: Any) -> Node:
        """Return ``self + other``."""
        return add(self, as_node(other))

    __radd__ = __add__

    def __mul__(self, other: Any) -> Node:
        """Return ``self * other``."""
        return mul(self, as_node(other))

    __rmul__ = __mul__

    def __neg__(self) -> Node:
        """Return ``-self``."""
        return mul(Num(-1), self)

    def __truediv__(self, other: Any) -> Node:
        """Return ``self / other``."""
        return mul(self, invert(as_node(other)))

    def __rtruediv__(self, other: Any) -> Node:
        """Return ``other / self``."""
        return mul(as_node(other), invert(self))

    def __eq__(self, other: object) -> bool:
        """Compare structurally, or with a number."""
        if isinstance(other, (int, Fraction)):
            return isinstance(self, Num) and self.value == other
        return type(self) is type(other) and self._key() == other._key()

    def __hash__(self) -> int:
        """Hash consistently with ``__eq__``."""
        return hash((type(self).__name__, self._key()))

    def _key(self) -> tuple:
        raise NotImplementedError


class Num(Node):
    """A rational number."""

    __slots__ = ("value",)

    def __init__(self, value: Any) -> None:
        self.value = Fraction(value)

    def _key(self) -> tuple:
        return (self.value,)


class Sym(Node):
    """A symbol."""

    __slots__ = ("name",)

    def __init__(self, name: str) -> None:
        self.name = name

    def _key(self) -> tuple:
        return (self.name,)


class Pow(Node):
    """``base^k``, ``k`` an integer other than 0 and 1."""

    __slots__ = ("base", "exp")

    def __init__(self, base: Node, exp: int) -> None:
        self.base, self.exp = base, exp

    def _key(self) -> tuple:
        return (self.base, self.exp)


class Root(Node):
    """``sqrt(n)``, ``n > 1`` a squarefree integer: a number (D39)."""

    __slots__ = ("n",)

    def __init__(self, n: int) -> None:
        self.n = n

    def _key(self) -> tuple:
        return (self.n,)


class Fn(Node):
    """``exp``, ``sin``, ``cos``, ``log`` or ``atan`` of an argument."""

    __slots__ = ("name", "arg")

    def __init__(self, name: str, arg: Node) -> None:
        self.name, self.arg = name, arg

    def _key(self) -> tuple:
        return (self.name, self.arg)


class Mul(Node):
    """``coeff * factors``: no numbers among the factors."""

    __slots__ = ("coeff", "factors")

    def __init__(self, coeff: Fraction, factors: tuple[Node, ...]) -> None:
        self.coeff, self.factors = coeff, factors

    def _key(self) -> tuple:
        return (self.coeff, frozenset(self.factors))


class Add(Node):
    """A sum of at least two terms."""

    __slots__ = ("terms",)

    def __init__(self, terms: tuple[Node, ...]) -> None:
        self.terms = terms

    def _key(self) -> tuple:
        return (frozenset(self.terms),)


def as_node(value: Any) -> Node:
    """Return ``value`` (a node, an int or a Fraction) as a node."""
    if isinstance(value, Node):
        return value
    if isinstance(value, (int, Fraction)):
        return Num(value)
    raise TypeError(f"not an expression node: {value!r}")


# -- construction, as SymPy evaluates it ------------------------------------


def _coeff_rest(node):
    """Return ``(coefficient, factors)`` of a node seen as a product."""
    if isinstance(node, Num):
        return node.value, ()
    if isinstance(node, Mul):
        return node.coeff, node.factors
    return Fraction(1), (node,)


def _base_exp(node):
    if isinstance(node, Pow):
        return node.base, node.exp
    return node, 1


def _power(base, k):
    if k == 1:
        return base
    if isinstance(base, Fn) and base.name == "exp":
        return Fn("exp", mul(Num(k), base.arg))  # exp(x)^-1 is exp(-x)
    return Pow(base, k)


def mul(*items: Node) -> Node:
    """Return the product, flattened and combined as ``Mul`` does."""
    coeff = Fraction(1)
    powers: dict[Node, int] = {}
    for item in items:
        c, factors = _coeff_rest(item)
        coeff *= c
        for factor in factors:
            base, k = _base_exp(factor)
            powers[base] = powers.get(base, 0) + k
    if coeff == 0:
        return Num(0)
    for base in [b for b in powers if isinstance(b, Root)]:
        # sqrt(3)^k: 3^(k//2), times sqrt(3) when k is odd
        k = powers.pop(base)
        coeff *= Fraction(base.n) ** (k // 2)
        if k % 2:
            powers[base] = 1
    factors = tuple(_power(b, k) for b, k in powers.items() if k)
    if not factors:
        return Num(coeff)
    if len(factors) == 1 and coeff == 1:
        return factors[0]
    if len(factors) == 1 and isinstance(factors[0], Add):
        # Mul(Rational, Add) is distributed: 2*(x + 1) is 2*x + 2
        return add(*(mul(Num(coeff), t) for t in factors[0].terms))
    return Mul(coeff, factors)


def add(*items: Node) -> Node:
    """Return the sum, flattened with like terms collected."""
    collected: dict[frozenset, list] = {}
    for item in items:
        for term in item.terms if isinstance(item, Add) else (item,):
            c, factors = _coeff_rest(term)
            entry = collected.setdefault(frozenset(factors), [factors, 0])
            entry[1] += c
    terms = tuple(
        mul(Num(c), *factors) for factors, c in collected.values() if c
    )
    if not terms:
        return Num(0)
    return terms[0] if len(terms) == 1 else Add(terms)


def invert(node: Node) -> Node:
    """Return ``1/node``, as ``Pow(node, -1)`` evaluates."""
    if isinstance(node, Num):
        return Num(1 / node.value)
    if isinstance(node, Mul):
        return mul(
            Num(1 / node.coeff), *(invert(f) for f in node.factors)
        )  # fmt: skip
    base, k = _base_exp(node)
    return _power(base, -k)


def function(name: str, arg: Node) -> Node:
    """Return ``name(arg)`` with SymPy's automatic simplifications."""
    if arg == 0:
        return Num(1) if name in ("exp", "cos") else Num(0)
    if arg == 0 and name == "atan":
        return Num(0)
    if name in ("sin", "cos", "atan") and could_extract_minus_sign(arg):
        inner = Fn(name, -arg)
        return inner if name == "cos" else -inner
    return Fn(name, arg)


# -- SymPy's sort keys and orders -------------------------------------------

_NUMBER_CLASS = (1, 0, "Number")


def _class_key(node):
    if isinstance(node, Num):
        return _NUMBER_CLASS
    if isinstance(node, Sym):
        return (2, 0, "Symbol")
    if isinstance(node, Mul):
        return (3, 0, "Mul")
    if isinstance(node, Add):
        return (3, 1, "Add")
    if isinstance(node, Pow):
        return (3, 2, "Pow")
    return (4, _FUNCTION_KEYS[node.name], node.name)


def _number_key(value):
    return (_NUMBER_CLASS, (0, ()), (), value)


_ONE_KEY = _number_key(Fraction(1))


def sort_key(node: Node) -> tuple:
    """Return SymPy's ``default_sort_key`` of ``node``."""
    if isinstance(node, Num):
        return _number_key(node.value)
    coeff, factors = _coeff_rest(node)
    expr = factors[0] if len(factors) == 1 else Mul(Fraction(1), factors)
    exp_key = _ONE_KEY
    if isinstance(expr, Pow):
        exp_key = _number_key(Fraction(expr.exp))
        expr = expr.base
    args: tuple[Any, ...]
    if isinstance(expr, Root):  # Pow(n, 1/2): the base is an atom
        return (
            _NUMBER_CLASS,
            (1, (str(expr.n),)),
            _number_key(Fraction(1, 2)),
            coeff,
        )
    if isinstance(expr, Sym):
        args = (expr.name,)
    elif isinstance(expr, Add):
        args = tuple(sort_key(t) for t in ordered_terms(expr))
    elif isinstance(expr, Mul):
        args = tuple(sort_key(f) for f in ordered_factors(expr))
    elif isinstance(expr, Fn):
        args = (sort_key(expr.arg),)
    else:
        raise TypeError(f"no sort key for {expr!r}")
    return _class_key(expr), (len(args), args), exp_key, coeff


def ordered_factors(node: Mul) -> list[Node]:
    """Return the factors as ``Mul.as_ordered_factors``, number first."""
    factors = sorted(node.factors, key=sort_key)
    return ([Num(node.coeff)] if node.coeff != 1 else []) + factors


def _decompose(factor):
    """Return ``(base, exponent)`` as SymPy's ``decompose_power``."""
    if isinstance(factor, Pow):
        return factor.base, factor.exp
    if isinstance(factor, Fn) and factor.name == "exp":
        c, rest = _coeff_rest(factor.arg)
        tail = rest[0] if len(rest) == 1 else Mul(Fraction(1), rest)
        if c == -1:
            return Fn("exp", tail), -1
        if c != 1:
            return Fn("exp", mul(Num(Fraction(1, c.denominator)), tail)), (
                c.numerator
            )
    return factor, 1


def _numeric(node):
    """Return the float value of a number node (``sqrt(2)/4 + 1/2``)."""
    if isinstance(node, Num):
        return float(node.value)
    if isinstance(node, Root):
        return math.sqrt(node.n)
    if isinstance(node, Mul):
        values = [_numeric(f) for f in node.factors]
        if None in values:
            return None
        return float(node.coeff) * math.prod(values)
    if isinstance(node, Add):
        values = [_numeric(t) for t in node.terms]
        return None if None in values else sum(values)
    return None


def ordered_terms(node: Add) -> list[Node]:
    """Return the terms as ``Expr.as_ordered_terms`` (``order=None``)."""
    terms = node.terms
    if len(terms) == 2:  # Add(Number, Mul(Number, expr)): 1 - x^2
        numbers = [t for t in terms if isinstance(t, Num)]
        others = [t for t in terms if not isinstance(t, Num)]
        if (
            len(numbers) == 1
            and isinstance(others[0], Mul)
            and len(others[0].factors) == 1
            and others[0].coeff != 1
            and numbers[0].value > 0
            and others[0].coeff < 0
        ):
            return [numbers[0], others[0]]
    rows = []
    gens = set()
    for term in terms:
        coeff, factors = _coeff_rest(term)
        coeff = float(coeff)
        powers = {}
        for factor in factors:
            value = _numeric(factor)
            if value is not None:  # a number: in the coefficient (as_terms)
                coeff *= value
                continue
            base, k = _decompose(factor)
            powers[base] = k
            gens.add(base)
        rows.append((term, coeff, powers))
    ordered = sorted(gens, key=sort_key)

    def key(row):
        _, coeff, powers = row
        monom = tuple(-powers.get(g, 0) for g in ordered)
        return monom, (), ((False, 0.0), (coeff, 0.0))

    return [row[0] for row in sorted(rows, key=key)]


def could_extract_minus_sign(node: Node) -> bool:
    """Return SymPy's ``could_extract_minus_sign``."""
    if isinstance(node, Num):
        return node.value < 0
    if isinstance(node, Mul):
        return node.coeff < 0
    if isinstance(node, Add):
        negative = sum(could_extract_minus_sign(t) for t in node.terms)
        positive = len(node.terms) - negative
        if positive != negative:
            return negative > positive
        return sort_key(node) < sort_key(-node)
    return False


# -- the str printer (ER2's: ^ for powers) ----------------------------------


def _precedence(node):
    if isinstance(node, Num):
        v = node.value
        if v < 0:
            return _PREC_ADD
        return _PREC_ATOM if v.denominator == 1 else _PREC_MUL
    if isinstance(node, Add):
        return _PREC_ADD
    if isinstance(node, Mul):
        return _PREC_ADD if node.coeff < 0 else _PREC_MUL
    if isinstance(node, Pow):
        return _PREC_POW
    return _PREC_ATOM  # symbols; functions bind tighter than anything


def _paren(node, level):
    out = text(node)
    return f"({out})" if _precedence(node) <= level else out


def text(node: Node) -> str:
    """Return ``node`` as ER2 prints the SymPy expression."""
    if isinstance(node, Num):
        v = node.value
        return str(v.numerator) if v.denominator == 1 else str(v)
    if isinstance(node, Sym):
        return node.name
    if isinstance(node, Root):
        return f"sqrt({node.n})"
    if isinstance(node, Fn):
        return f"{node.name}({text(node.arg)})"
    if isinstance(node, Pow):
        if node.exp == -1:
            return f"1/{_paren(node.base, _PREC_POW)}"
        base = _paren(node.base, _PREC_POW)
        return f"{base}^{_paren(Num(node.exp), _PREC_POW)}"
    if isinstance(node, Add):
        parts = []
        for term in ordered_terms(node):
            t = text(term)
            if t.startswith("-"):
                parts += ["-", t[1:]]
            else:
                parts += ["+", t]
        sign = parts.pop(0)
        return ("" if sign == "+" else sign) + " ".join(parts)
    return _mul_text(node)


def _mul_text(node):
    sign = ""
    if node.coeff < 0:
        sign, node = "-", Mul(-node.coeff, node.factors)
    above, below = [], []
    for item in ordered_factors(node):
        if isinstance(item, Pow) and item.exp < 0:
            below.append(
                item.base if item.exp == -1 else Pow(item.base, -item.exp)
            )
        elif isinstance(item, Num):
            if item.value.numerator != 1:
                above.append(Num(item.value.numerator))
            if item.value.denominator != 1:
                below.append(Num(item.value.denominator))
        else:
            above.append(item)
    a = [_paren(x, _PREC_MUL) for x in above] or ["1"]
    b = [_paren(x, _PREC_MUL) for x in below]
    if not b:
        return sign + "*".join(a)
    if len(b) == 1:
        return sign + "*".join(a) + "/" + b[0]
    return sign + "*".join(a) + "/(" + "*".join(b) + ")"


# -- the LaTeX printer ------------------------------------------------------


def latex(node: Node) -> str | None:
    """Return the LaTeX SymPy writes for ``node``, or ``None``."""
    try:
        return _latex(node)
    except Unsupported:
        return None


def _latex(node):
    if isinstance(node, Num):
        v = node.value
        if v.denominator == 1:
            return str(v.numerator)
        sign = "- " if v < 0 else ""
        return rf"{sign}\frac{{{abs(v.numerator)}}}{{{v.denominator}}}"
    if isinstance(node, Sym):
        if not _PLAIN_LATEX_NAME.fullmatch(node.name):
            raise Unsupported(node.name)
        return node.name
    if isinstance(node, Root):
        return rf"\sqrt{{{node.n}}}"
    if isinstance(node, Fn):
        if node.name == "exp":
            return f"e^{{{_latex(node.arg)}}}"
        if node.name == "atan":
            return (
                rf"\operatorname{{atan}}{{\left({_latex(node.arg)} \right)}}"
            )
        return rf"\{node.name}{{\left({_latex(node.arg)} \right)}}"
    if isinstance(node, Pow):
        if isinstance(node.base, Add) and node.exp > 0:
            # a power of a sum: (x + 1)^2 (apart's and factor's factors)
            return rf"\left({_latex(node.base)}\right)^{{{node.exp}}}"
        if not isinstance(node.base, (Sym, Add)):
            raise Unsupported("power of a function or a product")
        if node.exp < 0:
            return rf"\frac{{1}}{{{_latex(_power(node.base, -node.exp))}}}"
        return f"{_latex(node.base)}^{{{node.exp}}}"
    if isinstance(node, Add):
        out = ""
        for i, term in enumerate(ordered_terms(node)):
            if i and could_extract_minus_sign(term):
                out += " - "
                term = -term
            elif i:
                out += " + "
            out += _latex(term)
        return out
    return _mul_latex(node)


def _convert(node):
    """``convert`` of ``LatexPrinter._print_Mul``: factors with spaces."""
    if not isinstance(node, Mul):
        return _latex(node)
    out = []
    factors = ordered_factors(node)
    for i, factor in enumerate(factors):
        tex = _latex(factor)
        if isinstance(factor, Add):
            tex = rf"\left({tex}\right)"
        out.append(tex)
    return " ".join(out)


def _mul_latex(node):
    tex = ""
    if node.coeff < 0:
        node, tex = Mul(-node.coeff, node.factors), "- "
    numer, denom = [], []
    if node.coeff.numerator != 1:
        numer.append(Num(node.coeff.numerator))
    if node.coeff.denominator != 1:
        denom.append(Num(node.coeff.denominator))
    for factor in node.factors:
        if isinstance(factor, Pow) and factor.exp < 0:
            denom.append(invert(factor))
        else:
            numer.append(factor)
    if not denom:
        return tex + _convert(node)
    # ``fraction(expr, exact=True)`` multiplies without evaluating
    top, bottom = _unevaluated(numer), _unevaluated(denom)
    return tex + rf"\frac{{{_convert(top)}}}{{{_convert(bottom)}}}"


def _unevaluated(items):
    """Return ``Mul(*items, evaluate=False)``: no distribution."""
    if not items:
        return Num(1)
    if len(items) == 1:
        return items[0]
    numbers = [i.value for i in items if isinstance(i, Num)]
    others = tuple(i for i in items if not isinstance(i, Num))
    coeff = Fraction(1)
    for value in numbers:
        coeff *= value
    if not others:
        return Num(coeff)
    return Mul(coeff, others) if (coeff != 1 or len(others) > 1) else others[0]
