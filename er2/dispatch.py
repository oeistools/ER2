# (c) ER2 2026
"""Public mathematical functions and their backends (ARCHITECTURE.md §3.4).

This is the only place that knows which backend computes what.  Each
entry of ``TABLE`` is a list of ``(predicate, implementation)`` pairs; a
public function calls the first implementation whose predicate accepts
its positional arguments.

``FUNCTIONS`` maps every public name to its function; the prelude
exposes them all.
"""

import sys
from collections.abc import Callable
from fractions import Fraction

from er2 import _lazy, _sympy_internals
from er2.backends import pari_backend
from er2.runtime.finite_field import FiniteField, FiniteFieldElement
from er2.runtime.modular import Mod

__all__ = ["FUNCTIONS", "TABLE", "implementation"]


class _SympyBackend:
    """A SymPy backend function, imported on first use (``er2._lazy``)."""

    __slots__ = ("name",)

    def __init__(self, name):
        self.name = name

    def resolve(self):
        from er2.backends import sympy_backend

        return getattr(sympy_backend, self.name)


def symbolic(args, kwargs):
    """Whether an argument is a symbolic (non-numeric) SymPy object."""
    return any(_lazy.is_symbolic(arg) for arg in args)


def rational_univariate_digits(args, kwargs):
    """Whether ``nroots(f, n=...)`` has a polynomial over Q, no options."""
    n = kwargs.get("n", 15)
    return (
        len(args) == 1
        and set(kwargs) <= {"n"}
        and isinstance(n, int)
        and not isinstance(n, bool)
        and n >= 1
        and _lazy.sympy_loaded()
        and pari_backend.is_rational_univariate(args[0])
    )


def extension_univariate(args, kwargs):
    """Whether ``factor(f, extension=alpha)`` is over Q(alpha), f over Q.

    One algebraic, irrational ``alpha`` (or a list of one); several
    generators, or any other option, stay with SymPy.
    """
    if len(args) != 1 or set(kwargs) != {"extension"}:
        return False
    if not _lazy.sympy_loaded():
        return False
    sympy = sys.modules["sympy"]
    alpha = kwargs["extension"]
    if isinstance(alpha, (list, tuple)):
        if len(alpha) != 1:
            return False
        alpha = alpha[0]
    alpha = sympy.sympify(alpha)
    return (
        not alpha.free_symbols
        and not alpha.is_Rational
        and bool(alpha.is_algebraic)
        and pari_backend.is_rational_univariate(args[0])
    )


def number(args, kwargs):
    """Whether the first argument is an exact number."""
    if not args:
        return False
    if isinstance(args[0], (int, Fraction)):
        return True
    return _lazy.sympy_loaded() and isinstance(
        args[0], sys.modules["sympy"].Rational
    )


def anything(args, kwargs):
    """Accept any arguments."""
    return True


def rational_univariate(args, kwargs):
    """Whether ``args`` is one univariate polynomial over Q, no options.

    PARI factors these 2-25x faster than SymPy (docs/BENCHMARKS.md);
    ``modulus=`` and ``extension=`` have their own routes.
    """
    return (
        len(args) == 1
        and not kwargs
        and _lazy.sympy_loaded()
        and pari_backend.is_rational_univariate(args[0])
    )


def matrix_domain(matrix, names):
    """Whether SymPy already knows the entries lie in one of ``names``.

    A SymPy ``Matrix`` keeps its entries in a ``DomainMatrix`` tagged
    with a domain, so ``is_ZZ`` or ``is_QQ`` answers "every entry is
    rational" in constant time instead of scanning n^2 entries — which
    is most of what dispatch costs on a matrix call (ARCHITECTURE §2.1).

    The converse does not hold: setting an entry of an ``EXRAW`` matrix
    back to an integer leaves the domain ``EXRAW``.  A domain that is
    not in ``names`` therefore proves nothing, and the caller scans.
    That is also why reading the private ``_rep`` is safe here: should
    SymPy rename it, this returns False and the scan still gives the
    right answer, only slower (``er2._sympy_internals``).
    """
    domain = _sympy_internals.matrix_domain(matrix)
    return domain is not None and any(getattr(domain, n) for n in names)


def series_product(args, kwargs):
    """Whether ``expand`` was given arithmetic on truncated series.

    Only ``Mul`` and ``Pow`` are worth intercepting: SymPy evaluates
    ``Add`` eagerly, so ``s + t`` is already a series by the time it
    arrives, while ``s * t`` is still an unevaluated product (M6, §2.1).
    The series must be univariate and around 0, which is what PARI's
    ``t_SER`` can represent.
    """
    if len(args) != 1 or kwargs or not _lazy.sympy_loaded():
        return False
    sympy = sys.modules["sympy"]
    expr = args[0]
    if not isinstance(expr, sympy.Expr) or not (expr.is_Mul or expr.is_Pow):
        return False
    orders = expr.atoms(sympy.Order)
    if not orders or len(expr.free_symbols) != 1:
        return False
    variables = {v for order in orders for v in order.variables}
    points = {p for order in orders for p in order.point}
    return len(variables) == 1 and points == {sympy.S.Zero}


def truncated_series(args, kwargs):
    """Whether every argument is a univariate series around 0.

    These operations exist only in PARI (M6 task 1), so the predicate
    guards the conversion rather than choosing between backends.
    """
    if not args or kwargs or not _lazy.sympy_loaded():
        return False
    sympy = sys.modules["sympy"]
    for expr in args:
        if not isinstance(expr, sympy.Expr):
            return False
        order = expr.getO()
        if order is None or len(order.variables) != 1:
            return False
        if any(point != 0 for point in order.point):
            return False
        if len(expr.free_symbols) != 1:
            return False
    return True


def _matrix_of(args, entry_test=None, domains=()):
    """Whether ``args[0]`` is a SymPy matrix whose entries pass the test.

    ``matrix.flat()`` rather than ``for e in matrix``: SymPy's
    ``__iter__`` costs about twice as much per entry.
    """
    if not args or not _lazy.sympy_loaded():
        return False
    matrix = args[0]
    if not isinstance(matrix, sys.modules["sympy"].MatrixBase):
        return False
    if entry_test is None or matrix_domain(matrix, domains):
        return True
    return all(map(entry_test, matrix.flat()))


def matrix(args, kwargs):
    """Whether the first argument is a matrix."""
    return _matrix_of(args)


def rational_matrix(args, kwargs):
    """Whether the first argument is a matrix over Q (PARI's domain)."""
    return _matrix_of(args, lambda e: e.is_Rational, ("is_ZZ", "is_QQ"))


def square_rational_matrix(args, kwargs):
    """Whether the first argument is a square matrix over Q.

    Shape first: it is O(1), while the entry scan is O(n^2).
    """
    if not args or not _lazy.sympy_loaded():
        return False
    return getattr(args[0], "is_square", False) and rational_matrix(
        args, kwargs
    )


def _rational_function_entry(entry):
    """Whether a SymPy entry is a rational function over Q."""
    return all(a.is_Symbol or a.is_Rational for a in entry.atoms()) and (
        entry.is_rational_function()
    )


_RATIONAL_DET_SIZE = 4  # measured crossover (rational_function_matrix)


def rational_function_matrix(args, kwargs):
    """Whether ``args[0]`` is a square matrix of rational functions over Q.

    Only with ``er2.config.rational_core`` (D26), and from 4x4: the
    time is in converting the SymPy entries (0.5 ms each), so SymPy wins
    at 3x3 (0.4 ms against 5 ms), PARI from 4x4 (9 ms against 0.5 s for
    polynomials in two variables; 22 ms against 9 s at 6x6).
    """
    from er2 import config

    matrix = args[0] if args else None
    return (
        config.rational_core
        and not kwargs
        and getattr(matrix, "is_square", False)
        and matrix.rows >= _RATIONAL_DET_SIZE
        and _matrix_of(args, _rational_function_entry)
    )


def rational_function_system(args, kwargs):
    """Whether ``args`` is ``(A, b)`` over Q(x, y, ...), A square.

    Only with ``er2.config.rational_core`` (D26).  PARI wins from 2x2:
    10 ms against 220 ms for polynomials in two variables, 0.2 s against
    147 s at 4x4 (SymPy's fraction-free elimination grows the entries).
    """
    from er2 import config

    return (
        config.rational_core
        and linear_system(args, kwargs)
        and getattr(args[0], "is_square", False)
        and args[0].rows >= 2
        and _matrix_of(args, _rational_function_entry)
        and _matrix_of(args[1:], _rational_function_entry)
    )


def _pari_rational(name):
    """Return ``pari_rational.<name>``, imported when first called."""

    def call(*args, **kwargs):
        from er2.backends import pari_rational

        return getattr(pari_rational, name)(*args, **kwargs)

    call.__name__ = name
    return call


def integer_matrix(args, kwargs):
    """Whether the first argument is a matrix over Z."""
    return _matrix_of(args, lambda e: e.is_Integer, ("is_ZZ",))


def linear_system(args, kwargs):
    """Whether ``args`` is ``(A, b)``, two matrices: ``solve(A, b)``.

    ``b`` must be a ``Matrix``: with a list, ``solve`` keeps SymPy's
    meaning (``solve([x + y - 1, x - y], [x, y])``).
    """
    return len(args) == 2 and not kwargs and _matrix_of(args[1:])


def rational_linear_system(args, kwargs):
    """Whether ``args`` is a square regular-sized linear system over Q."""
    return (
        linear_system(args, kwargs)
        and square_rational_matrix(args, kwargs)
        and _matrix_of(args[1:], lambda e: e.is_Rational)
    )


def modular_polynomials(args, kwargs):
    """Whether ``args`` are polynomials over Z and ``kwargs`` is ``modulus=p``.

    That is the case PARI's ``factormod`` handles, ×40 faster than SymPy
    at degree 49.
    """
    modulus = kwargs.get("modulus")
    if list(kwargs) != ["modulus"] or not args:
        return False
    if isinstance(modulus, bool) or not isinstance(modulus, int):
        return False
    if modulus < 2 or not _lazy.sympy_loaded():
        return False
    return pari_backend.is_prime_number(modulus) and all(
        pari_backend.is_modular_polynomial(arg, modulus) for arg in args
    )


def rational_polynomials(args, kwargs):
    """Whether every argument but the last is a polynomial over Q.

    ``resultant`` and ``discriminant`` pass ``(f, g, x)`` and ``(f, x)``,
    with the variable resolved; PARI takes the polynomials in ``x``
    alone, and symbolic coefficients stay with SymPy.
    """
    if not _lazy.sympy_loaded():
        return False
    *polynomials, var = args
    return all(
        pari_backend.is_rational_polynomial(p, var) for p in polynomials
    )


def finite_field_element(args, kwargs):
    """Whether the first argument is an element of a finite field."""
    return bool(args) and isinstance(args[0], FiniteFieldElement)


def polynomial_mod(args, kwargs):
    """Whether the first argument is a ``Mod`` with a polynomial modulus."""
    return bool(args) and isinstance(args[0], Mod) and args[0].is_polynomial


sympy_backend = _SympyBackend  # TABLE entries: sympy_backend("factor")

TABLE: dict[str, list[tuple[Callable[..., object], object]]] = {
    "expand": [
        (series_product, pari_backend.expand_series),
        (anything, sympy_backend("expand")),
    ],
    "factor": [
        (modular_polynomials, pari_backend.factor_polynomial_mod),
        (rational_univariate, pari_backend.factor_polynomial),
        (extension_univariate, pari_backend.factor_extension),
        (symbolic, sympy_backend("factor")),
        (number, pari_backend.factor),
    ],
    "simplify": [(anything, sympy_backend("simplify"))],
    "collect": [(anything, sympy_backend("collect"))],
    "cancel": [(anything, sympy_backend("cancel"))],
    "diff": [(anything, sympy_backend("diff"))],
    "integrate": [(anything, sympy_backend("integrate"))],
    "limit": [(anything, sympy_backend("limit"))],
    "interpolate": [(anything, sympy_backend("interpolate"))],
    "summation": [(anything, sympy_backend("summation"))],
    "nroots": [
        (rational_univariate_digits, pari_backend.nroots),
        (anything, sympy_backend("nroots")),
    ],
    "solve": [
        (rational_linear_system, pari_backend.solve_linear),
        (rational_function_system, _pari_rational("solve_linear")),
        (linear_system, sympy_backend("solve_linear")),
        (anything, sympy_backend("solve")),
    ],
    "series": [(anything, sympy_backend("series"))],
    # Exact: PARI's ``n!`` for integers, SymPy for symbols (``factorial``
    # in PARI returns a real number).
    "factorial": [
        (number, pari_backend.factorial),
        (anything, sympy_backend("factorial")),
    ],
    "dedekind_psi": [(anything, pari_backend.dedekind_psi)],
    "piltz_tau": [(anything, pari_backend.piltz_tau)],
    "liouville": [(anything, pari_backend.liouville)],
    "carmichael": [(anything, pari_backend.carmichael)],
    "unitary_sigma": [(anything, pari_backend.unitary_sigma)],
    "jordan_totient": [(anything, pari_backend.jordan_totient)],
    "radical": [(anything, pari_backend.radical)],
    # Linear algebra (M5, D12): PARI over Q, SymPy for other entries.
    "det": [
        (square_rational_matrix, pari_backend.det),
        (rational_function_matrix, _pari_rational("det")),
        (matrix, sympy_backend("det")),
    ],
    "inverse": [
        (square_rational_matrix, pari_backend.inverse),
        (matrix, sympy_backend("inverse")),
    ],
    "rank": [
        (rational_matrix, pari_backend.rank),
        (matrix, sympy_backend("rank")),
    ],
    "kernel": [
        (rational_matrix, pari_backend.kernel),
        (matrix, sympy_backend("kernel")),
    ],
    "charpoly": [
        (finite_field_element, pari_backend.ff_charpoly),
        (square_rational_matrix, pari_backend.charpoly),
        (matrix, sympy_backend("charpoly")),
    ],
    "minpoly": [
        (finite_field_element, pari_backend.ff_minpoly),
        (square_rational_matrix, pari_backend.minpoly),
        (polynomial_mod, pari_backend.minpoly),
        (anything, sympy_backend("minimal_polynomial")),
    ],
    "isirreducible": [
        (modular_polynomials, pari_backend.isirreducible),
        (rational_univariate, pari_backend.isirreducible),
        (anything, sympy_backend("isirreducible")),
    ],
    # Resultants (M5, task 5): PARI over Q, SymPy for symbolic
    # coefficients.  Both follow the standard sign (ARCHITECTURE §3.4).
    "resultant": [
        (rational_polynomials, pari_backend.resultant),
        (anything, sympy_backend("resultant")),
    ],
    "discriminant": [
        (rational_polynomials, pari_backend.discriminant),
        (anything, sympy_backend("discriminant")),
    ],
    # Gröbner bases (M5, task 6): SymPy only, PARI has none.
    "groebner": [(anything, sympy_backend("groebner"))],
    "reduce": [(anything, sympy_backend("reduce_polynomial"))],
    "echelon_form": [(matrix, sympy_backend("echelon_form"))],
    "hadamard_product": [
        (truncated_series, pari_backend.hadamard_product),
    ],
    "generating_function": [
        (anything, sympy_backend("generating_function")),
    ],
    "series_reverse": [
        (truncated_series, pari_backend.series_reverse),
    ],
    "series_laplace": [
        (truncated_series, pari_backend.series_laplace),
    ],
    "hermite_form": [(integer_matrix, pari_backend.hermite_form)],
    "smith_form": [(integer_matrix, pari_backend.smith_form)],
}
# The other PARI prelude functions; gcd and lcm of expressions use SymPy.
for _name, _function in pari_backend.PRELUDE.items():
    if _name not in TABLE:
        TABLE[_name] = [(anything, _function)]
for _name in ("gcd", "lcm"):
    TABLE[_name].insert(0, (symbolic, sympy_backend(_name)))
TABLE["gcd"].insert(0, (modular_polynomials, pari_backend.gcd_mod))


def implementation(name, args, kwargs=None):
    """Return the implementation of ``name`` for these arguments."""
    kwargs = kwargs or {}
    for accepts, function in TABLE[name]:
        if accepts(args, kwargs):
            if isinstance(function, _SympyBackend):
                return function.resolve()
            return function
    kind = type(args[0]).__name__ if args else "no"
    raise TypeError(f"{name}() does not support {kind} arguments")


# er2._trace while ``er2 --trace-backend`` runs, else None
_trace = None


def _call(name, *args, **kwargs):
    if _trace is not None:
        return _trace.call(
            name, lambda: implementation(name, args, kwargs), args, kwargs
        )
    return implementation(name, args, kwargs)(*args, **kwargs)


def expand(expr, *args, **kwargs):
    """Expand products and powers: ``(x + 1)^2`` gives ``x^2 + 2*x + 1``."""
    return _call("expand", expr, *args, **kwargs)


def factor(obj, *args, **kwargs):
    """Factor an integer, a rational number, or an expression.

    ``factor(12)`` gives ``2^2 * 3`` (PARI); ``factor(x^2 - 1)`` gives
    ``(x - 1)*(x + 1)`` (SymPy).  For numbers, ``limit=B`` gives a
    partial factorization by trial division up to ``B`` (D7).
    ``modulus=p`` (or ``domain=GF(p)``) factors over the field ``F_p``.
    """
    return _call("factor", obj, *args, **_modulus(kwargs))


def isirreducible(obj, **options):
    """Whether a polynomial is irreducible.

    Over Q by default; ``modulus=p`` (or ``domain=GF(p)``) asks over the
    field ``F_p``: ``isirreducible(x^2 + x + 1, modulus=2)`` is true.
    A constant polynomial is not irreducible (PARI's convention).
    """
    return _call("isirreducible", obj, **_modulus(options))


def _modulus(options):
    """Turn ``domain=GF(p)`` into ``modulus=p``, PARI's own option.

    Polynomials over ``GF(p^k)`` with ``k > 1`` need coefficients that are
    field elements, which no ER2 polynomial type has yet; PARI's
    ``pari.factormod`` factors them.
    """
    domain = options.get("domain")
    if not isinstance(domain, FiniteField):
        modulus = options.get("modulus")
        if (
            isinstance(modulus, int)
            and not isinstance(modulus, bool)
            and not pari_backend.is_prime_number(modulus)
        ):
            # SymPy would fail deep inside with "zero divisor"
            raise ValueError(
                f"modulus={modulus} is not a prime: factoring is over "
                "the field F_p, so the modulus must be prime"
            )
        return options
    if domain.degree > 1:
        raise NotImplementedError(
            f"ER2 has no polynomials over {domain!r} yet; "
            "pari.raw.factormod gives PARI's own factorization"
        )
    options = dict(options)
    del options["domain"]
    options["modulus"] = int(domain.characteristic)
    return options


def simplify(expr, *args, **kwargs):
    """Return the simplest form of ``expr`` that SymPy finds."""
    return _call("simplify", expr, *args, **kwargs)


def collect(expr, syms, *args, **kwargs):
    """Collect the terms of ``expr`` by powers of ``syms``."""
    return _call("collect", expr, syms, *args, **kwargs)


def cancel(expr, *args, **kwargs):
    """Write a rational function as ``p/q`` in lowest terms."""
    return _call("cancel", expr, *args, **kwargs)


def diff(expr, *symbols, **kwargs):
    """Differentiate: ``diff(f, x)``, ``diff(f, x, 2)``, ``diff(f, x, y)``."""
    return _call("diff", expr, *symbols, **kwargs)


def integrate(expr, *limits, **kwargs):
    """Integrate: ``integrate(f, x)`` or ``integrate(f, (x, a, b))``."""
    return _call("integrate", expr, *limits, **kwargs)


def interpolate(data, x):
    """Return the polynomial in ``x`` through ``data``.

    ``data`` is a list of points ``(x_k, y_k)``, or of values ``y_k`` at
    ``x = 1, 2, ...``, as SymPy's ``interpolate``.  Rational points go to
    PARI's ``polinterpolate``.
    """
    return _call("interpolate", data, x)


def summation(f, *limits):
    """Return ``sum(f, k = a..b)``: ``summation(f, (k, a, b))``.

    A polynomial in ``k`` is summed in closed form by PARI's
    ``sumformal``; anything else by SymPy.
    """
    return _call("summation", f, *limits)


def nroots(f, n=15, maxsteps=50, cleanup=True):
    """Return the numerical roots of a polynomial, with ``n`` digits.

    A univariate polynomial over Q goes to PARI's ``polroots``, with
    SymPy's answer: the same correctly rounded values, in the same order
    (ARCHITECTURE §3.4).  Anything else, or other options, SymPy's.
    """
    if maxsteps == 50 and cleanup is True:
        return _call("nroots", f, n=n)
    return _call("nroots", f, n=n, maxsteps=maxsteps, cleanup=cleanup)


def limit(expr, var, point, dir="+"):  # noqa: A002 (SymPy's name)
    """Return the limit of ``expr`` as ``var`` tends to ``point``."""
    return _call("limit", expr, var, point, dir=dir)


def solve(expr, *symbols, **kwargs):
    """Solve ``expr = 0`` (or an ``Eq``, or a list of them).

    ``solve(A, b)`` with two matrices solves the linear system
    ``A * v = b`` and returns ``v``.
    """
    return _call("solve", expr, *symbols, **kwargs)


def series(expr, x=None, x0=0, n=6, dir="+"):  # noqa: A002 (SymPy's name)
    """Return the power series of ``expr`` around ``x = x0``.

    The series is truncated with an ``O((x - x0)^n)`` term.
    """
    return _call("series", expr, x, x0, n, dir)


def factorial(n):
    """Return ``n!`` exactly; ``factorial(x)`` stays symbolic."""
    return _call("factorial", n)


def dedekind_psi(n, k=1):
    """Dedekind psi ``psi_k(n) = n^k * prod(1 + 1/p^k)`` over ``p | n``.

    ``k = 1`` is Dedekind's psi; ``psi_k = J_2k / J_k`` generalizes it.
    ER2 has no ``psi``: PARI's and SciPy's ``psi`` is the digamma
    function, available as ``pari.digamma`` (D5).
    """
    return _call("dedekind_psi", n, k)


def piltz_tau(n, k):
    """Piltz ``tau_k(n)``: ordered ``k``-factorizations; any integer ``k``.

    ``tau_k(p^e) = binomial(e + k - 1, e)``; ``tau_2`` is ``numdiv``,
    ``tau_-1`` is ``mu`` ("frozen" Piltz functions for ``k <= 0``).
    """
    return _call("piltz_tau", n, k)


def liouville(n):
    """Liouville's ``lambda(n) = (-1)^Omega(n)``."""
    return _call("liouville", n)


def carmichael(n):
    """Carmichael's ``lambda(n)``: the exponent of ``(Z/nZ)^*``."""
    return _call("carmichael", n)


def unitary_sigma(n, k=1):
    """Sum of the ``k``-th powers of the unitary divisors of ``n``."""
    return _call("unitary_sigma", n, k)


def jordan_totient(n, k):
    """Jordan's totient ``J_k(n)``: ``n^k * prod(1 - 1/p^k)`` over ``p | n``.

    ``jordan_totient(n, 1)`` is Euler's totient ``phi(n)`` (PARI
    ``eulerphi``).  GP has no built-in; this is
    ``sumdiv(n, d, d^k * moebius(n/d))``.
    """
    return _call("jordan_totient", n, k)


def radical(n):
    """Return ``rad(n)``, the product of the distinct primes of ``n``.

    GP has no built-in; this is ``factorback(factorint(n)[, 1])``.
    """
    return _call("radical", n)


def det(matrix):
    """Return the determinant of a square matrix.

    Rational matrices use PARI; symbolic ones use SymPy.
    """
    return _call("det", matrix)


def inverse(matrix):
    """Return the inverse of a square matrix.

    Raises ``NonInvertibleMatrixError`` (a ``ValueError``) if it is
    singular.
    """
    return _call("inverse", matrix)


def rank(matrix):
    """Return the rank of a matrix."""
    return _call("rank", matrix)


def kernel(matrix):
    """Return a basis of the right kernel ``{v : matrix * v = 0}``.

    The basis vectors are column matrices, in reduced echelon form (as
    Sage's echelonized basis): the same basis whichever backend computes
    it.  An invertible matrix has the empty list as its kernel basis.
    """
    vectors = _call("kernel", matrix)
    if not vectors:
        return []
    rational = _rational_echelon(vectors)
    if rational is not None:
        return rational
    sympy = _lazy.sympy()
    echelon = sympy.Matrix.hstack(*vectors).T.rref()[0]
    return [echelon[i, :].T for i in range(len(vectors))]


def _rational_echelon(vectors):
    """Return ``vectors`` in reduced echelon form, if all are rational.

    None if any vector is not over Z or Q.  Gauss-Jordan on
    ``Fraction`` rows takes half the time of SymPy's ``rref`` for a
    kernel basis (one or a few vectors), and gives the same basis.
    """
    sympy = _lazy.sympy()
    rows = []
    for v in vectors:
        rep = _sympy_internals.domain_matrix(v)
        domain = getattr(rep, "domain", None)
        if domain is None or not (domain.is_ZZ or domain.is_QQ):
            return None
        rows.append(
            [
                Fraction(int(x.numerator), int(x.denominator))
                for x in rep.to_list_flat()
            ]
        )
    done = 0
    for col in range(len(rows[0])):
        pivot = next((i for i in range(done, len(rows)) if rows[i][col]), None)
        if pivot is None:
            continue
        rows[done], rows[pivot] = rows[pivot], rows[done]
        head = rows[done][col]
        rows[done] = [x / head for x in rows[done]]
        for i, row in enumerate(rows):
            if i != done and row[col]:
                f = row[col]
                rows[i] = [a - f * b for a, b in zip(row, rows[done])]
        done += 1
        if done == len(rows):
            break
    qq = sympy.QQ
    return [
        pari_backend._domain_matrix(
            [qq(x.numerator, x.denominator) for x in row], len(row), 1, qq
        )
        for row in rows
    ]


def charpoly(matrix, x=None):
    """Return the characteristic polynomial ``det(x*I - matrix)`` in ``x``.

    ``x`` is the symbol ``x`` unless given.
    """
    return _call("charpoly", matrix, _variable(x))


def minpoly(obj, x=None):
    """Return the minimal polynomial of ``obj`` in ``x``.

    ``obj`` is a square matrix over Q, an algebraic number such as
    ``sqrt(2) + 1``, or a ``Mod`` with a polynomial modulus.  ``x`` is
    the symbol ``x`` unless given.
    """
    if matrix((obj,), {}) and not square_rational_matrix((obj,), {}):
        raise TypeError("minpoly() needs a square matrix over Q")
    return _call("minpoly", obj, _variable(x))


def resultant(f, g, x=None):
    """Return the resultant of ``f`` and ``g`` with respect to ``x``.

    It is zero exactly when ``f`` and ``g`` have a common root:
    ``resultant(x^2 + 1, x^3 - 2, x)`` is ``5``.  ``x`` may be left out
    when ``f`` and ``g`` have a single variable between them.

    ER2 follows the standard definition, ``Res(f, g) = lc(f)^deg(g) *
    prod g(a)`` over the roots ``a`` of ``f``, which is PARI's.  It is
    not symmetric: ``resultant(f, g) = (-1)^(deg f * deg g) *
    resultant(g, f)``, and it differs in sign from ``sympy.resultant``
    when ``deg f < deg g`` and both degrees are odd (ARCHITECTURE §3.4).
    """
    return _call("resultant", f, g, _polynomial_variable((f, g), x))


def discriminant(f, x=None):
    """Return the discriminant of ``f`` with respect to ``x``.

    ``discriminant(x^3 + x + 1)`` is ``-31``.  It is zero exactly when
    ``f`` has a repeated root.  ``x`` may be left out when ``f`` has a
    single variable.
    """
    return _call("discriminant", f, _polynomial_variable((f,), x))


def _polynomial_variable(polynomials, x):
    """Return ``x``, or the single variable of ``polynomials``."""
    if x is not None:
        return x
    symbols = set()
    for polynomial in polynomials:
        symbols |= getattr(polynomial, "free_symbols", set())
    if len(symbols) != 1:
        raise TypeError("the variable is needed: resultant(f, g, x)")
    return symbols.pop()


def groebner(seq, *gens, order="lex", **options):
    """Return a Gröbner basis of the ideal generated by ``seq``.

    ``groebner([x^2 + y^2 - 1, x - y], x, y)`` gives
    ``[x - y, 2*y^2 - 1]``.  The monomial order is ``"lex"`` unless
    given; ``"grlex"`` and ``"grevlex"`` are the other usual ones.

    The result is SymPy's ``GroebnerBasis``, a sequence of the basis
    polynomials.  Beware that ``f in G`` is Python's list membership,
    which asks whether ``f`` is one of those polynomials; membership of
    the *ideal* is ``reduce(f, G) == 0``, or SymPy's ``G.contains(f)``.
    """
    return _call("groebner", seq, *gens, order=order, **options)


def reduce(f, basis, *gens, **options):  # noqa: A001 (the mathematical name)
    """Return the remainder of ``f`` modulo ``basis``.

    ``reduce(x^2 + y^2, G)`` is ``1`` for the basis above.  Modulo a
    Gröbner basis the remainder is the normal form of ``f``: it is zero
    exactly when ``f`` belongs to the ideal, and it does not depend on
    the order of the basis.  Modulo a plain list of polynomials the
    remainder is whatever division by them in that order leaves.

    This is not ``functools.reduce``; import that one to use it.
    """
    return _call("reduce", f, basis, *gens, **options)


def echelon_form(matrix):
    """Return the reduced row echelon form of a matrix."""
    return _call("echelon_form", matrix)


def generating_function(sequence, x=None, n=None, exponential=False):
    """Return the truncated generating function of a sequence.

    ``sequence`` is anything iterable — a list, or an ``OEISSequence``
    from ``er2.oeis``, whose terms are taken in order from its offset::

        generating_function(oeis.sequence("A000045"), x, 10)

    gives ``x + x^2 + 2*x^3 + ... + O(x^10)``.  ``n`` truncates the
    sequence; without it every available term is used.  With
    ``exponential=True`` the result is the exponential generating
    function, ``sum a_k x^k / k!``.
    """
    terms = list(sequence)
    if n is not None:
        terms = terms[:n]
    if not terms:
        raise ValueError("a generating function needs at least one term")
    return _call(
        "generating_function", terms, _variable(x), exponential=exponential
    )


def series_reverse(s):
    """Return the compositional inverse of the power series ``s``.

    The series ``t`` with ``s(t(x)) = x``.  ``s`` must have no constant
    term and a non-zero linear one.  SymPy has no equivalent, so this
    is PARI's ``serreverse`` (M6).
    """
    return _call("series_reverse", s)


def hadamard_product(s, t):
    """Return the coefficientwise product of two power series.

    The series whose ``x^n`` coefficient is the product of those of
    ``s`` and ``t`` (PARI's ``serconvol``).
    """
    return _call("hadamard_product", s, t)


def series_laplace(s):
    """Turn an exponential generating function into an ordinary one.

    ``sum a_n x^n / n!`` becomes ``sum a_n x^n`` (PARI's ``serlaplace``),
    which is how an EGF is read as an OGF.
    """
    return _call("series_laplace", s)


def hermite_form(matrix):
    """Return the Hermite normal form of an integer matrix (PARI ``mathnf``).

    It is upper triangular, and its columns are a basis of the lattice
    spanned by the columns of ``matrix``.
    """
    return _call("hermite_form", matrix)


def smith_form(matrix):
    """Return the Smith normal form of an integer matrix.

    A diagonal matrix of the same shape with ``d_1 | d_2 | ...`` on the
    diagonal (PARI ``matsnf``).
    """
    return _call("smith_form", matrix)


def _variable(x):
    """Return ``x``, or the symbol ``x`` when it is ``None``."""
    return _lazy.sympy().Symbol("x") if x is None else x


def _public(name):
    """Return the dispatching public function for a PARI prelude row."""
    source = pari_backend.PRELUDE[name]

    def function(*args, **kwargs):
        return _call(name, *args, **kwargs)

    function.__name__ = function.__qualname__ = name
    function.__doc__ = source.__doc__
    return function


FUNCTIONS = {
    function.__name__: function
    for function in (
        expand,
        factor,
        simplify,
        collect,
        cancel,
        diff,
        integrate,
        limit,
        interpolate,
        summation,
        nroots,
        solve,
        generating_function,
        series,
        series_laplace,
        series_reverse,
        factorial,
        dedekind_psi,
        piltz_tau,
        liouville,
        carmichael,
        unitary_sigma,
        jordan_totient,
        radical,
        det,
        inverse,
        rank,
        kernel,
        charpoly,
        minpoly,
        resultant,
        discriminant,
        groebner,
        reduce,
        echelon_form,
        hadamard_product,
        hermite_form,
        smith_form,
        isirreducible,
    )
}
for _name in TABLE:
    if _name not in FUNCTIONS:
        FUNCTIONS[_name] = _public(_name)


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
}
# ER2 trigonometric values (D27, step 2): the same, with ``pari_elementary``
TRIG = {
    "expand": "unchanged",
    "cancel": "unchanged",
    "simplify": "unchanged",
    "diff": "diff",
    "integrate": "integrate",
    "series": "series",
}
# the routed functions whose options PARI's version handles itself
_RATIONAL_OPTIONS = {"series"}
_RATIONAL_MODULE = "er2.runtime.rational"
_ELEMENTARY_MODULE = "er2.runtime.elementary"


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
    return pari_rational.is_rational(value) or pari_rational.is_symbol(value)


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
    from er2.backends import pari_rational

    kind = sys.modules[_RATIONAL_MODULE].RationalFunction
    if any(isinstance(a, kind) for a in args) and all(
        map(_rational_argument, args)
    ):
        function = getattr(pari_rational, target)
        if _trace is not None:
            return _trace.routed(name, function, args, kwargs)
        return function(*args, **kwargs)
    return NotImplemented


def _accepting_rational(name, function):
    """Wrap a public function so it takes ER2 symbolic values."""

    def wrapper(*args, **kwargs):
        if _RATIONAL_MODULE not in sys.modules:
            return function(*args, **kwargs)
        kinds = (*_er2_types(), list, tuple)
        if not any(isinstance(a, kinds) for a in (*args, *kwargs.values())):
            return function(*args, **kwargs)
        # NotImplemented: a case PARI's version leaves to SymPy
        result = _pari_route(name, args, kwargs)
        if result is not NotImplemented:
            return result
        return function(
            *(_to_sympy(a) for a in args),
            **{k: _to_sympy(v) for k, v in kwargs.items()},
        )

    wrapper.__name__ = wrapper.__qualname__ = function.__name__
    wrapper.__doc__ = function.__doc__
    wrapper.__wrapped__ = function
    return wrapper


for _name, _function in list(FUNCTIONS.items()):
    FUNCTIONS[_name] = _accepting_rational(_name, _function)
    if globals().get(_name) is _function:
        globals()[_name] = FUNCTIONS[_name]
