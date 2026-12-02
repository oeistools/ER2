# (c) ER2 2026
"""Power series operations SymPy does not have (M6)."""

from ._input import to_pari
from ._output import from_pari
from ._start import PARI, register

register(globals())  # PARI and the GP functions, once PARI starts


# Power series operations SymPy does not have (M6 task 1).  Each is here
# because SymPy offers no equivalent, not merely a slower one: §1.4 rules
# out a second way to write what Python can already write, which is why
# there is no ``coefficient`` — ``s.coeff(x, n)`` is SymPy's and works.


def series_reverse(s):
    """Return the compositional inverse of a power series."""
    return from_pari(PARI.serreverse(to_pari(s)))


def hadamard_product(s, t):
    """Return the coefficientwise product of two power series."""
    return from_pari(PARI.serconvol(to_pari(s), to_pari(t)))


def series_laplace(s):
    """Turn an exponential generating function into an ordinary one."""
    return from_pari(PARI.serlaplace(to_pari(s)))


# Dirichlet series and Euler products (M6 tasks 3 and 4).


def euler_product_series(factor, terms):
    """Return the coefficients of a Dirichlet Euler product.

    PARI's ``direuler``: ``factor(p, x)`` gives the local factor at the
    prime ``p`` as a rational function of ``x``, which stands for
    ``p^{-s}``.  Returns plain coefficients, so no PARI object outlives
    this call (M4).
    """
    from er2.backends import pari_closures

    direuler = pari_closures.function("direuler", "Dirichlet Euler product")
    return list(direuler(factor, 2, terms))


def euler_product(factor, start, stop):
    """Return a numeric Euler product over the primes in a range.

    PARI's ``prodeuler``: a floating-point approximation of the product
    of ``factor(p)`` over the primes between ``start`` and ``stop``.
    """
    from er2.backends import pari_closures

    prodeuler = pari_closures.function("prodeuler", "Euler product")
    return prodeuler(factor, start, stop)
