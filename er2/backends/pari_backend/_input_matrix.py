# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Matrices to PARI: GP text over Z and Q (D23), else entry by entry."""

from er2 import _sympy_internals

from ._input import to_pari
from ._start import PARI, register

register(globals())  # PARI, once PARI starts


def _int_matrix(rows, cols, entries):
    """Build a PARI integer matrix from GP text: ``[1,2;3,4]``.

    The one place where GP parses text made from values (D23): passing
    the entries one by one costs 88 us for a 10x10 matrix, the text 39 us.
    It is safe because every entry is checked to be exactly an ``int``,
    whose text is digits and a sign; anything else raises before GP sees
    it.  A single row is written ``Mat([...])``, since ``[...]`` alone is a
    vector in GP.
    """
    # the same check as ``all(type(v) is int ...)``, done in C
    if not set(map(type, entries)) <= {int}:
        raise TypeError("_int_matrix() takes Python ints only")
    if len(entries) != rows * cols or not rows or not cols:
        raise ValueError("_int_matrix() needs rows * cols entries")
    # str() of the rows writes the digits in C: "[[1, 2], [3, 4]]" becomes
    # "1, 2;3, 4" (a third of the time of joining entry by entry)
    grid = [entries[i * cols : (i + 1) * cols] for i in range(rows)]
    text = str(grid)[2:-2].replace("], [", ";")
    return PARI(f"Mat([{text}])" if rows == 1 else f"[{text}]")


def _rational_matrix(rows, cols, pairs):
    """Build a PARI matrix over Q from ``(numerator, denominator)`` ints.

    The same GP text as ``_int_matrix``, with ``n/d`` entries: one call
    instead of a PARI division per entry.  Safe for the same reason:
    both numbers are checked to be exactly ``int`` before GP sees them.
    """
    if not set(map(type, (v for pair in pairs for v in pair))) <= {int}:
        raise TypeError("_rational_matrix() takes Python ints only")
    if any(d <= 0 for _, d in pairs):
        raise ValueError("_rational_matrix() needs positive denominators")
    entries = [str(n) if d == 1 else f"{n}/{d}" for n, d in pairs]
    if len(entries) != rows * cols or not rows or not cols:
        raise ValueError("_rational_matrix() needs rows * cols entries")
    text = ";".join(
        ",".join(entries[i * cols : (i + 1) * cols]) for i in range(rows)
    )
    return PARI(f"Mat([{text}])" if rows == 1 else f"[{text}]")


def _er2_matrix_to_pari(obj):
    """Convert an ER2 ``Matrix``: GP text over Z or Q, else entry by entry."""
    rows, cols, flat = obj._r, obj._c, obj._flat
    if rows and cols:
        kind = obj._kind()
        if kind == "ZZ":
            return _int_matrix(rows, cols, [int(e) for e in flat])
        if kind == "QQ":
            pairs = [(int(e.numerator), int(e.denominator)) for e in flat]
            return _rational_matrix(rows, cols, pairs)
    return PARI.matrix(rows, cols, [to_pari(e) for e in flat])


def _matrix_to_pari(obj):
    """Convert a SymPy matrix.

    A matrix over Z or Q — the only kind dispatch sends to PARI — is
    read out of SymPy's ``DomainMatrix`` as plain integers or fractions,
    which costs about a tenth of what ``flat()`` costs, because it never
    builds the ``sympy.Integer`` objects in between.  Conversion is most
    of ER2's time on a matrix call (ARCHITECTURE §2.1), so this is where
    that time is.  Any other matrix takes the general route.
    """
    rep = _sympy_internals.domain_matrix(obj)
    domain = getattr(rep, "domain", None)
    if domain is not None and domain.is_ZZ:
        entries = [int(v) for v in rep.to_list_flat()]
        if obj.rows and obj.cols:
            return _int_matrix(obj.rows, obj.cols, entries)
    elif domain is not None and domain.is_QQ:
        entries = [
            (int(v.numerator), int(v.denominator)) for v in rep.to_list_flat()
        ]
        if obj.rows and obj.cols:
            return _rational_matrix(obj.rows, obj.cols, entries)
        entries = [PARI(n) / d for n, d in entries]
    else:
        entries = [to_pari(entry) for entry in obj.flat()]
    return PARI.matrix(obj.rows, obj.cols, entries)
