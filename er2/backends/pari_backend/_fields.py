# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Finite fields (D13) and number fields (D14)."""

from er2 import _lazy
from er2.runtime.finite_field import FiniteField

from ._input import _GP_FF_COEFFICIENTS, _GP_FF_FIELD, to_pari, variable
from ._start import PARI, _gp, register

register(globals())  # PARI and the GP functions, once PARI starts


# Finite fields (M5, D13).  An ER2 element carries its coefficients, so
# every operation rebuilds the PARI generator: no PARI object outlives the
# call that made it (M4).


def prime_power(q):
    """Return ``(p, k)`` with ``q = p^k``, or raise ``ValueError``."""
    if isinstance(q, bool) or not isinstance(q, int) or q < 2:
        raise ValueError(f"{q} is not a prime power")
    k = int(PARI.isprimepower(q))
    if k == 0:
        raise ValueError(f"{q} is not a prime power")
    return int(PARI.sqrtnint(q, k)), int(k)


def ff_modulus(p, k, name):
    """Return the coefficients of PARI's ``ffinit(p, k)``, constant first.

    The defining polynomial is PARI's choice (D13): ER2 needs no table of
    Conway polynomials, so field elements may print differently from
    SageMath's.
    """
    modulus = PARI.lift(PARI.ffinit(int(p), int(k), variable(name)))
    return [int(c) for c in PARI.Vecrev(modulus)]


def _ff_generator(field):
    """Return the PARI generator (``t_FFELT``) of an ER2 finite field."""
    coefficients = [int(c) for c in field.modulus_coefficients()]
    variables = variable(field.name)
    modulus = PARI.Polrev(coefficients, variables) * PARI.Mod(
        1, int(field.characteristic)
    )
    return PARI.ffgen(modulus)


def ff_element(element):
    """Return an ER2 finite field element as a PARI ``t_FFELT``."""
    generator = _ff_generator(element.parent)
    result = generator * 0
    for coefficient in reversed(element.coefficients()):
        result = result * generator + int(coefficient)
    return result


def ff_coefficients(obj):
    """Return the coefficients of a PARI ``t_FFELT``, constant first."""
    return [int(c) for c in _GP_FF_COEFFICIENTS(obj)]


def _finite_field(obj):
    """Return the ER2 field of a PARI ``t_FFELT``."""
    p, modulus, name = _GP_FF_FIELD(obj)
    coefficients = [int(c) for c in modulus]
    return FiniteField(int(p), len(coefficients) - 1, str(name), coefficients)


def ff_polynomial(name, element, var):
    """Return ``minpoly`` or ``charpoly`` of a field element over ``F_p``.

    The coefficients are lifted to integers in ``[0, p)``, so the result
    is an ordinary SymPy polynomial.
    """
    var = _lazy.sympy().Symbol("x") if var is None else var
    function = getattr(PARI, name)
    return from_pari(
        PARI.lift(function(ff_element(element), variable(var.name)))
    )


def ff_minpoly(element, var):
    """Return the minimal polynomial of a finite field element."""
    return ff_polynomial("minpoly", element, var)


def ff_charpoly(element, var):
    """Return the characteristic polynomial of a finite field element."""
    return ff_polynomial("charpoly", element, var)


def ff_lift(name, element):
    """Return ``trace`` or ``norm`` of a field element, as an integer."""
    function = getattr(PARI, name)
    return int(PARI.lift(function(ff_element(element))))


# Number fields (M5, D14).  Every PARI structure is read out inside the
# call that built it and returned as plain Python data, so no ``nf`` or
# ``bnf`` outlives it (M4) and ``pari.set_stack`` can never invalidate a
# cached field.  ``nfinit`` is cheap; ``bnfinit`` is the expensive one and
# the caller caches what it returns.

_GP_NF = _gp("_GP_NF", "(n) -> [poldegree(n.pol), n.disc]")
_GP_NF_ZK = _gp("_GP_NF_ZK", "(n) -> n.zk")
_GP_BNF = _gp("_GP_BNF", "(b) -> [b.no, b.cyc, b.fu, b.tu[1]]")
_GP_PRID = _gp("_GP_PRID", "(P) -> [P.p, P.e, P.f, P.gen[2]]")


def number_field(polynomial):
    """Return ``(degree, discriminant, integral_basis)`` of ``Q[x]/(f)``.

    The basis elements come back as ``Mod`` objects (``t_POLMOD``).
    ``polynomial`` must be monic over Z: PARI silently presents a
    non-monic one by a different polynomial, which would no longer match
    the field's own elements.
    """
    nf = PARI.nfinit(to_pari(polynomial))
    degree, discriminant = _GP_NF(nf)
    modulus = to_pari(polynomial)
    basis = [from_pari(PARI.Mod(b, modulus)) for b in _GP_NF_ZK(nf)]
    return from_pari(degree), from_pari(discriminant), basis


def number_field_class_group(polynomial, certify=False):
    """Return ``(class_number, invariants, units, torsion_order)``.

    ``bnfinit`` can take minutes on a large field; Ctrl-C interrupts it
    (D7).  Its results assume the GRH unless ``certify`` is true, which
    runs ``bnfcertify`` on the same structure.
    """
    bnf = PARI.bnfinit(to_pari(polynomial), 1)
    if certify and not PARI.bnfcertify(bnf):
        raise ValueError("bnfcertify() could not certify this field")
    number, invariants, units, torsion = _GP_BNF(bnf)
    return (
        from_pari(number),
        [from_pari(c) for c in invariants],
        [from_pari(u) for u in units],
        from_pari(torsion),
    )


def prime_ideals(polynomial, p):
    """Return ``(p, e, f, alpha)`` for each prime ideal above ``p``.

    ``alpha`` is the second generator of PARI's two-element form, as a
    ``Mod``: the ideal is ``(p, alpha)``.
    """
    nf = PARI.nfinit(to_pari(polynomial))
    out = []
    for prime in PARI.idealprimedec(nf, int(p)):
        rational, e, f, generator = _GP_PRID(prime)
        alpha = from_pari(PARI.nfbasistoalg(nf, generator))
        out.append((from_pari(rational), from_pari(e), from_pari(f), alpha))
    return out


# Last: these modules import this one, and the names are
# used only when called.
from ._output import from_pari  # noqa: E402
