# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Number theory: factorization and arithmetic functions."""

from er2.runtime.factorization import Factorization

from ._input import _GP_FACTORIAL, to_pari
from ._start import PARI, _gp, register

register(globals())  # PARI and the GP functions, once PARI starts


def _factor_rows(matrix):
    """Yield the ``(factor, exponent)`` rows of a PARI factorization."""
    for i in range(int(PARI.matsize(matrix)[0])):
        yield matrix[i, 0], int(matrix[i, 1])


def _positive_integer(n, function):
    """Return ``n`` in PARI, or raise if it is not a positive integer."""
    n = to_pari(n)
    if n.type() != "t_INT" or n <= 0:
        raise ValueError(f"{function}() needs a positive integer")
    return n


def _call(pari_name, *args, **kwargs):
    function = getattr(PARI, pari_name)
    # cypari2 converts a Python int itself, in C: no to_pari for it
    args = [arg if type(arg) is int else to_pari(arg) for arg in args]
    kwargs = {key: to_pari(value) for key, value in kwargs.items()}
    return from_pari(function(*args, **kwargs))


def factor(n, limit=None):
    """Factor an integer or a rational number with PARI.

    ``limit=B`` gives a partial factorization: only primes up to ``B``
    are found by trial division, and factors that may be composite are
    listed in ``unfactored`` (D7).  A full factorization can take very
    long for large numbers; Ctrl-C interrupts it.
    """
    n = to_pari(n)
    if limit is None:
        matrix = PARI.factor(n)
    else:
        matrix = PARI.factor(n, to_pari(limit))
    pairs = [(int(p), e) for p, e in _factor_rows(matrix)]
    unit = 1
    if pairs and pairs[0][0] == -1:
        unit = -1
        pairs.pop(0)
    unfactored = ()
    if limit is not None:
        unfactored = [p for p, _ in pairs if not PARI.ispseudoprime(p)]
    return Factorization(pairs, unit=unit, unfactored=unfactored)


def factorial(n):
    """Return ``n!`` exactly (GP's ``n!``; PARI's ``factorial`` is real)."""
    if isinstance(n, bool) or int(n) != n or n < 0:
        raise ValueError("factorial() needs a nonnegative integer")
    return from_pari(_GP_FACTORIAL(int(n)))


def _order(k, function):
    """Return ``k`` as a nonnegative PARI integer, or raise."""
    k = to_pari(k)
    if k.type() != "t_INT" or k < 0:
        raise ValueError(f"{function}() needs a nonnegative integer k")
    return k


# Multiplicative functions as one GP call each (PERF-004): the loop
# over PARI's factorization in Python took 2-4 times as long.
_GP_DEDEKIND_PSI = _gp(
    "_GP_DEDEKIND_PSI",
    "(n, k) -> my(f = factor(n));"
    " prod(i = 1, #f~, f[i, 1]^((f[i, 2] - 1) * k) * (f[i, 1]^k + 1))",
)
_GP_PILTZ_TAU = _gp(
    "_GP_PILTZ_TAU",
    "(n, k) -> my(e = factor(n)[, 2]);"
    " prod(i = 1, #e, binomial(e[i] + k - 1, e[i]))",
)
_GP_UNITARY_SIGMA = _gp(
    "_GP_UNITARY_SIGMA",
    "(n, k) -> my(f = factor(n)); prod(i = 1, #f~, 1 + f[i, 1]^(f[i, 2] * k))",
)
_GP_JORDAN_TOTIENT = _gp(
    "_GP_JORDAN_TOTIENT",
    "(n, k) -> my(p = factor(n)[, 1]); n^k * prod(i = 1, #p, 1 - 1 / p[i]^k)",
)


def dedekind_psi(n, k=1):
    """Dedekind psi ``psi_k(n) = n^k * prod(1 + 1/p^k)`` over ``p | n``.

    ``k = 1`` is Dedekind's psi (A001615); ``psi_k = J_2k / J_k``, the
    generalized psi (A065958, A065959, A065960 for k = 2, 3, 4).  ``psi``
    is not used as a name, because PARI's ``psi`` is the digamma
    function (``pari.digamma``), as is SciPy's (D5).
    """
    n, k = _positive_integer(n, "dedekind_psi"), _order(k, "dedekind_psi")
    return from_pari(_GP_DEDEKIND_PSI(n, k))


def piltz_tau(n, k):
    """Piltz divisor function ``tau_k(n)``, for any integer ``k``.

    For ``k >= 1``, the number of ordered factorizations of ``n`` into
    ``k`` factors (``tau_2`` is ``numdiv``; A007425, A007426 for k = 3,
    4).  It is multiplicative, with ``tau_k(p^e) = binomial(e + k - 1, e)``,
    which also defines it for ``k <= 0``: ``tau_0`` is the indicator of
    1 and ``tau_-1`` is ``mu`` ("frozen" Piltz functions, A007427,
    A007428 for k = -2, -3), and ``tau_a * tau_b = tau_(a + b)``
    (Dirichlet convolution).
    """
    n, k = _positive_integer(n, "piltz_tau"), to_pari(k)
    if k.type() != "t_INT":
        raise ValueError("piltz_tau() needs an integer k")
    return from_pari(_GP_PILTZ_TAU(n, k))


def liouville(n):
    """Liouville's ``lambda(n) = (-1)^Omega(n)`` (A008836)."""
    n = _positive_integer(n, "liouville")
    return -1 if int(PARI.bigomega(n)) % 2 else 1


def carmichael(n):
    """Carmichael's ``lambda(n)``, the exponent of ``(Z/nZ)^*`` (A002322).

    The lcm of the cyclic factors of PARI's ``znstar(n)``.
    """
    n = _positive_integer(n, "carmichael")
    return from_pari(PARI.lcm(PARI.znstar(n)[1]) if n > 2 else PARI(1))


def unitary_sigma(n, k=1):
    """Unitary divisor sum ``sigma*_k(n) = prod(1 + p^(e k))`` (A034448).

    The sum of the ``k``-th powers of the unitary divisors ``d`` of ``n``
    (``gcd(d, n/d) = 1``); ``k = 0`` counts them, ``2^omega(n)``.
    """
    n, k = _positive_integer(n, "unitary_sigma"), _order(k, "unitary_sigma")
    return from_pari(_GP_UNITARY_SIGMA(n, k))


def jordan_totient(n, k):
    """Jordan's totient ``J_k(n) = n^k * prod(1 - 1/p^k)`` over ``p | n``.

    ``J_k(n)`` counts the ``k``-tuples in ``[1, n]`` whose gcd with ``n``
    is 1.  ``J_1`` is Euler's totient ``phi`` (PARI ``eulerphi``), and
    ``J_2(n) / phi(n)`` is ``dedekind_psi(n)``.
    """
    n, k = _positive_integer(n, "jordan_totient"), _order(k, "jordan_totient")
    return from_pari(_GP_JORDAN_TOTIENT(n, k))


def radical(n):
    """Return ``rad(n)``, the product of the distinct primes of ``n``.

    GP: ``factorback(factorint(n)[, 1])``.
    """
    n = _positive_integer(n, "radical")
    return from_pari(PARI.factorback(PARI.factor(n)[0]))


# Last: these modules import this one, and the names are
# used only when called.
from ._output import from_pari  # noqa: E402
