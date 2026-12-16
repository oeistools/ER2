# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Text and LaTeX of PARI rational functions in SymPy's form (D32).

Printing a ``RationalFunction`` through its SymPy form imports SymPy,
which costs about 0.45 s, so ``sym x; print(x^2 + 1)`` took 0.62 s
instead of 0.11 s.  Here the PARI object is printed directly, with the
rules SymPy follows (``sympy/printing/str.py`` and ``latex.py``,
``PolyElement.cancel`` in ``sympy/polys/rings.py``; BSD licence):

- a polynomial is printed expanded, its terms in lex order of the
  symbols sorted by name, highest first, the constant last;
- a rational coefficient ``p/q`` as ``p*x/q`` (``2*x/5``, ``x/2``);
- the sign of a term outside it: ``x^2 - 3*x``, not ``x^2 + -3*x``;
- with exactly two terms, a negative one in a single symbol and a
  positive constant, the constant first: ``1 - x^2``, ``3 - y`` (but
  ``-x*y + 1`` and ``-x^2 + x + 1``);
- a fraction is ``N/D`` as SymPy's ``cancel`` leaves it: integer
  coefficients, no common factor (integer content included), and the
  leading coefficient of ``D`` positive; then printed as SymPy prints
  that product: ``(x + 1)/(2*y)``, ``-2/(3*x)``, ``(1 - x)/(x + 1)``.

The tests compare the output with SymPy's on random input, as for every
PARI route.  Anything else (a series, a float coefficient, a LaTeX name
SymPy would translate, such as ``alpha`` or ``x1``) returns ``None``, and
the caller prints through SymPy as before.
"""

from __future__ import annotations

import math
import re
from fractions import Fraction

from er2.backends.pari_backend import PARI

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any

_NUMBERS = {"t_INT", "t_FRAC"}
_PLAIN_LATEX_NAME = re.compile(r"[A-Za-z]")  # one letter: x, y, X

# The order SymPy's polynomial rings give their generators
# (``_sort_gens`` in sympy/polys/polyutils.py): x, y, z, then p...w, then
# a...o, then any other name; ``cancel`` makes the leading coefficient
# of the denominator positive in that order, not in the order it prints.
_GENS_ORDER = {
    **{c: 301 + i for i, c in enumerate("abcdefghijklmno")},
    **{c: 216 + i for i, c in enumerate("pqrstuvw")},
    "x": 124, "y": 125, "z": 126,
}  # fmt: skip
_NAME_INDEX = re.compile(r"^(.*?)(\d*)$")


# -- terms ------------------------------------------------------------------


def _collect(gen, exponents, out):
    """Add the terms of ``gen`` to ``out`` as {exponents: coefficient}.

    ``exponents`` is the tuple of ``(name, k)`` of the variables above
    ``gen`` in PARI's nesting.  Return False if a coefficient is not a
    rational number.
    """
    kind = str(gen.type())
    if kind in _NUMBERS:
        coefficient = Fraction(int(gen.numerator()), int(gen.denominator()))
        if coefficient:
            out[exponents] = coefficient
        return True
    if kind != "t_POL":
        return False
    name = str(PARI.variable(gen))
    for k, part in enumerate(PARI.Vecrev(gen)):
        here = (*exponents, (name, k)) if k else exponents
        if not _collect(part, here, out):
            return False
    return True


def _lex_terms(gen):
    """Return the terms of a polynomial over Q, lex order, or ``None``.

    Each term is ``(coefficient, ((name, k), ...))`` with the names in
    order and ``k >= 1``; the first is the leading term in SymPy's lex
    order of the symbols sorted by name.
    """
    found = {}
    if not _collect(gen, (), found):
        return None
    names = sorted({name for key in found for name, _ in key})

    def degrees(key):
        powers = dict(key)
        return tuple(powers.get(name, 0) for name in names)

    ordered = sorted(found, key=degrees, reverse=True)
    return [(found[key], tuple(sorted(key))) for key in ordered]


def _add_order(terms):
    """Return ``terms`` in the order SymPy prints a sum (``1 - x^2``)."""
    if (
        len(terms) == 2
        and terms[0][0] < 0
        and len(terms[0][1]) == 1  # one symbol: 1 - x^2, but -x*y + 1
        and not terms[1][1]
        and terms[1][0] > 0
    ):
        return terms[::-1]
    return terms


def polynomial_terms(gen: Any) -> list[tuple[Fraction, tuple]] | None:
    """Return the terms of a polynomial over Q in SymPy's print order.

    ``None`` if ``gen`` is not a polynomial over Q (a rational function,
    a series, a float coefficient).
    """
    terms = _lex_terms(gen)
    return None if terms is None else _add_order(terms)


def _gen_key(name):
    """Return SymPy's sort key of a generator called ``name``."""
    stem, index = _NAME_INDEX.match(name).groups()
    return (_GENS_ORDER.get(stem, 1000), stem, int(index) if index else 0)


def _leading_coefficient(terms):
    """Return the leading coefficient in the order of SymPy's rings."""
    names = sorted({n for _, m in terms for n, _ in m}, key=_gen_key)

    def degrees(term):
        powers = dict(term[1])
        return tuple(powers.get(name, 0) for name in names)

    return max(terms, key=degrees)[0]


def _content(terms):
    """Return the positive rational content of a polynomial's terms."""
    numerators = denominators = 0
    for c, _ in terms:
        numerators = math.gcd(numerators, c.numerator)
        denominators = math.lcm(denominators or 1, c.denominator)
    return Fraction(numerators, denominators)


def _fraction(gen):
    """Return ``(N, D)`` as SymPy's ``cancel`` leaves ``gen``, or ``None``.

    ``N`` and ``D`` are lists of lex terms with integer coefficients and
    no common factor; the leading coefficient of ``D`` is positive.
    PARI keeps ``(x^2 + 1)/y`` as a polynomial in ``x`` with coefficients
    in ``y``, so the denominator is the lcm of those with respect to
    each variable.
    """
    kind = str(gen.type())
    if kind not in ("t_POL", "t_RFRAC"):
        return None
    d = PARI(1)
    for var in PARI.variables(gen):
        d = PARI.lcm(d, PARI.denominator(gen, var))
    n = PARI.simplify(gen * d)
    common = PARI.gcd(n, d)  # the lcm may share a factor with n
    n, d = PARI.simplify(n / common), PARI.simplify(d / common)
    n_terms, d_terms = _lex_terms(n), _lex_terms(d)
    if n_terms is None or d_terms is None:
        return None
    # integer coefficients, integer content gcd 1: N = a*n1, D = b*d1,
    # with n1, d1 primitive and a/b = content(n)/content(d) in lowest terms
    ratio = _content(n_terms) / _content(d_terms)
    n_scale = ratio.numerator / _content(n_terms)
    d_scale = ratio.denominator / _content(d_terms)
    n_terms = [(c * n_scale, m) for c, m in n_terms]
    d_terms = [(c * d_scale, m) for c, m in d_terms]
    if _leading_coefficient(d_terms) < 0:  # SymPy: the LC of D positive
        n_terms = [(-c, m) for c, m in n_terms]
        d_terms = [(-c, m) for c, m in d_terms]
    return n_terms, d_terms


# -- text -------------------------------------------------------------------


def _join(parts):
    """Join signed terms as SymPy does: ``a + b - c``."""
    if not parts:
        return "0"
    text = parts[0]
    for part in parts[1:]:
        if part.startswith("-"):
            text += " - " + part[1:].lstrip()
        else:
            text += " + " + part
    return text


def _powers_text(monomial):
    return "*".join(name if k == 1 else f"{name}^{k}" for name, k in monomial)


def _sum_text(terms):
    """Return a polynomial as SymPy prints it: ``x^3/3 - 2*x/5``."""
    parts = []
    for coefficient, monomial in _add_order(terms):
        p, q = coefficient.numerator, coefficient.denominator
        sign = "-" if p < 0 else ""
        p = abs(p)
        powers = _powers_text(monomial)
        if not powers:
            body = str(p) if q == 1 else f"{p}/{q}"
        else:
            body = powers if p == 1 else f"{p}*{powers}"
            if q != 1:
                body += f"/{q}"
        parts.append(sign + body)
    return _join(parts)


def _split(terms):
    """Return ``(coefficient, factor)`` of a polynomial as a SymPy Mul.

    A single term ``c*x*y`` is the number ``c`` and its monomial; a sum
    keeps its coefficients (``(3*x + 6)/(2*y)``): coefficient 1.
    """
    if len(terms) == 1:
        return terms[0][0], ("monomial", terms[0][1])
    return Fraction(1), ("sum", terms)


def _fraction_text(n_terms, d_terms):
    """Return ``N/D`` as SymPy's ``StrPrinter`` prints the product."""
    c_n, top = _split(n_terms)
    c_d, bottom = _split(d_terms)
    c = c_n / c_d
    if c == 1 and top == ("monomial", ()) and bottom[0] == "monomial":
        (name, k), *others = bottom[1]
        if not others and k > 1:  # a bare power: SymPy prints y^(-2)
            return f"{name}^(-{k})"
    sign = "-" if c < 0 else ""
    c = abs(c)
    above = [str(c.numerator)] if c.numerator != 1 else []
    below = [str(c.denominator)] if c.denominator != 1 else []
    if top[0] == "sum":
        above.append(f"({_sum_text(top[1])})")
    elif top[1]:
        above.append(_powers_text(top[1]))
    if bottom[0] == "sum":
        below.append(f"({_sum_text(bottom[1])})")
    else:
        below += [name if k == 1 else f"{name}^{k}" for name, k in bottom[1]]
    numerator = "*".join(above) or "1"
    if len(below) == 1:
        return f"{sign}{numerator}/{below[0]}"
    return f"{sign}{numerator}/({'*'.join(below)})"


def text(gen: Any) -> str | None:
    """Return ``gen`` in ER2 notation (``x^2 + 2*x/5``), or ``None``."""
    terms = _lex_terms(gen)
    if terms is not None:
        return _sum_text(terms)
    parts = _fraction(gen)
    if parts is None:
        return None
    n_terms, d_terms = parts
    if not d_terms[0][1]:  # a number: a polynomial after all
        d = d_terms[0][0]
        return _sum_text([(c / d, m) for c, m in n_terms])
    return _fraction_text(n_terms, d_terms)


def _sum_node(terms):
    from er2.backends import sympy_like as sl

    items = [
        sl.mul(
            sl.Num(c),
            *(
                sl.Sym(n) if k == 1 else sl.Pow(sl.Sym(n), k)
                for n, k in monomial
            ),
        )
        for c, monomial in terms
    ]
    return sl.add(*items) if items else sl.Num(0)


def node(gen: Any) -> Any:
    """Return ``gen`` as a ``sympy_like`` node (D39), or ``None``.

    The expression ``text`` prints: an expanded polynomial, or the
    product ``c*N/D`` SymPy's ``cancel`` leaves.
    """
    from er2.backends import sympy_like as sl

    terms = _lex_terms(gen)
    if terms is not None:
        return _sum_node(terms)
    parts = _fraction(gen)
    if parts is None:
        return None
    n_terms, d_terms = parts
    if not d_terms[0][1]:
        d = d_terms[0][0]
        return _sum_node([(c / d, m) for c, m in n_terms])
    c_n, top = _split(n_terms)
    c_d, bottom = _split(d_terms)

    def factor(part):
        if part[0] == "sum":
            return _sum_node(part[1])
        return _sum_node([(Fraction(1), part[1])])

    return sl.mul(sl.Num(c_n / c_d), factor(top), sl.invert(factor(bottom)))


# -- LaTeX ------------------------------------------------------------------


def _plain_names(*term_lists):
    return all(
        _PLAIN_LATEX_NAME.fullmatch(name)
        for terms in term_lists
        for _, monomial in terms
        for name, _ in monomial
    )


def _powers_latex(monomial):
    return " ".join(
        name if k == 1 else f"{name}^{{{k}}}" for name, k in monomial
    )


def _sum_latex(terms):
    r"""Return a polynomial as SymPy's ``latex``: ``\frac{x^{3}}{3} - x``."""
    parts = []
    for coefficient, monomial in _add_order(terms):
        p, q = coefficient.numerator, coefficient.denominator
        sign = "- " if p < 0 else ""
        p = abs(p)
        powers = _powers_latex(monomial)
        if not powers and q == 1:
            parts.append(f"-{p}" if sign else str(p))  # -3, not - 3
            continue
        if not powers:
            body = rf"\frac{{{p}}}{{{q}}}"
        else:
            numerator = powers if p == 1 else f"{p} {powers}"
            body = numerator if q == 1 else rf"\frac{{{numerator}}}{{{q}}}"
        parts.append(sign + body)
    return _join(parts)


def _fraction_latex(n_terms, d_terms):
    r"""Return ``N/D`` as SymPy's ``latex``: ``\frac{x + 1}{2 y}``."""
    c_n, top = _split(n_terms)
    c_d, bottom = _split(d_terms)
    c = c_n / c_d
    sign = "- " if c < 0 else ""
    c = abs(c)
    above = [str(c.numerator)] if c.numerator != 1 else []
    below = [str(c.denominator)] if c.denominator != 1 else []
    if top[0] == "sum":
        above.append(_sum_latex(top[1]))
    elif top[1]:
        above.append(_powers_latex(top[1]))
    if bottom[0] == "sum":
        below.append(_sum_latex(bottom[1]))
    else:
        below.append(_powers_latex(bottom[1]))
    numerator = " ".join(above) or "1"
    return rf"{sign}\frac{{{numerator}}}{{{' '.join(below)}}}"


def latex(gen: Any) -> str | None:
    r"""Return the LaTeX of ``gen`` as SymPy writes it, or ``None``.

    ``x^{2} + \frac{2 x}{5}``; ``None`` also when a symbol's name is not
    a single letter, since SymPy translates names (``alpha`` is
    ``\alpha``, ``x1`` is ``x_{1}``).
    """
    terms = _lex_terms(gen)
    if terms is not None:
        return _sum_latex(terms) if _plain_names(terms) else None
    parts = _fraction(gen)
    if parts is None or not _plain_names(*parts):
        return None
    n_terms, d_terms = parts
    if not d_terms[0][1]:
        d = d_terms[0][0]
        return _sum_latex([(c / d, m) for c, m in n_terms])
    return _fraction_latex(n_terms, d_terms)
