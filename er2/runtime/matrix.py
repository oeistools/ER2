# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
r"""Matrices over Z, Q and rational functions, without SymPy (D34 step 5).

``Matrix([[2, 1], [1, 3]])`` is an ER2 ``Matrix`` when every entry is an
exact number or a ``RationalFunction`` (D26): the entries are plain ER2
values, and the linear algebra (``det``, ``inv``, ``rank``,
``nullspace``, ``solve``, powers) runs on PARI, which has it over Q and
over Q(x, y, ...) (D12).  Any other entry (``sqrt(2)``, ``sin(x)``, a
float) gives SymPy's ``Matrix``, as before (D34d).

It behaves as SymPy's mutable ``Matrix`` where programs meet it: the
constructor forms, ``str`` (``Matrix([[1, 2], [3, 4]])``), ``repr``
(the aligned table), LaTeX, indexing and slicing, item assignment,
``==``, iteration over the entries, ``+ - * @ /`` and integer powers,
``T``, ``shape``, ``tolist``, ``det``, ``inv``, ``rank``, ``nullspace``,
``rref``, ``trace``, ``dot`` and ``applyfunc``, with SymPy's exceptions
(``ShapeError``, ``NonSquareMatrixError``, ``NonInvertibleMatrixError``;
ER2's own, with those names, without SymPy).  SymPy's other methods run
on the SymPy form, with a one-time ``ER2PerformanceWarning``.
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

__all__ = ["Matrix"]

_WARNED: set[str] = set()


def _warn_slow(name, stacklevel=3):
    """Warn once per method name that it runs on the SymPy form."""
    if name not in _WARNED:
        _WARNED.add(name)
        warnings.warn(
            f"Matrix.{name} runs on the SymPy form, which is slower; it "
            "may become native in a later version",
            ER2PerformanceWarning,
            stacklevel=stacklevel,
        )


# -- SymPy's exceptions, or ER2's with the same names -----------------------


class ShapeError(ValueError):
    """Wrong matrix shape (SymPy's ``ShapeError`` when it is installed)."""


class NonSquareMatrixError(ShapeError):
    """A square matrix was needed (SymPy's, when it is installed)."""


class NonInvertibleMatrixError(ValueError):
    """A singular matrix (SymPy's, when it is installed)."""


def _error(name: str, message: str = "") -> Exception:
    """Return SymPy's matrix exception ``name``, or ER2's without SymPy."""
    try:
        _lazy.sympy()
        from sympy.matrices import exceptions
    except ModuleNotFoundError:
        return globals()[name](message)
    return getattr(exceptions, name)(message)


# -- entries ----------------------------------------------------------------


def _rational_type():
    from er2.runtime.rational import RationalFunction

    return RationalFunction


def _entry(value: Any) -> Any:
    """Return ``value`` as an ER2 entry, or None if it leaves the type."""
    from er2.runtime.numbers import normalize

    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, Fraction):
        return normalize(value)
    if isinstance(value, _rational_type()):
        return value
    if _lazy.is_sympy(value) and value.is_Rational:
        return normalize(Fraction(int(value.p), int(value.q)))
    return None


def _div(a: Any, b: Any) -> Any:
    """Return ``a / b`` exactly (``int / int`` is a fraction, not a float)."""
    from er2.runtime.numbers import normalize

    if isinstance(a, (int, Fraction)) and isinstance(b, (int, Fraction)):
        return normalize(Fraction(a) / Fraction(b))
    return a / b


def _kind_of(entries) -> str:
    """Return ``ZZ``, ``QQ`` or ``RF`` (rational functions) for entries.

    The entries are ER2's (``_entry``): ``int``, ``Rational`` or
    ``RationalFunction``; the types are compared directly, since
    ``isinstance`` on ``Fraction`` goes through the ABC machinery.
    """
    from er2.runtime.numbers import Rational

    types = set(map(type, entries))
    if types <= {int}:
        return "ZZ"
    if types <= {int, Rational}:
        return "QQ"
    return "RF"


def _parse(args):
    """Return ``(rows, cols, flat)`` for SymPy's constructor forms, or None."""
    if not args:
        return 0, 0, []
    if len(args) == 1:
        (data,) = args
        if isinstance(data, Matrix):
            return data._r, data._c, list(data._flat)
        if _is_sympy_matrix(data):
            return data.rows, data.cols, list(data)
        if not isinstance(data, (list, tuple)):
            return None
        if not data:
            return 0, 0, []
        if all(isinstance(row, (list, tuple)) for row in data):
            widths = {len(row) for row in data}
            if len(widths) != 1:
                return None  # SymPy's error
            (cols,) = widths
            return len(data), cols, [e for row in data for e in row]
        if any(isinstance(row, (list, tuple)) for row in data):
            return None
        return len(data), 1, list(data)
    if len(args) == 3:
        rows, cols, data = args
        if not all(
            isinstance(n, int) and not isinstance(n, bool) and n >= 0
            for n in (rows, cols)
        ):
            return None
        if callable(data) and not isinstance(data, (list, tuple)):
            flat = [data(i, j) for i in range(rows) for j in range(cols)]
            return rows, cols, flat
        if isinstance(data, (list, tuple)):
            flat = (
                [e for row in data for e in row]
                if data and all(isinstance(r, (list, tuple)) for r in data)
                else list(data)
            )
            if len(flat) != rows * cols:
                return None
            return rows, cols, flat
    return None


def make(rows: int, cols: int, flat: list[Any]) -> Matrix:
    """Return the ER2 matrix of ER2 entries ``flat`` (row by row)."""
    m = object.__new__(Matrix)
    m._r, m._c, m._flat = int(rows), int(cols), list(flat)
    m._k = None
    return m


def zeros(rows: int, cols: int) -> Matrix:
    """Return the ``rows x cols`` zero matrix."""
    return make(rows, cols, [0] * (rows * cols))


def eye(n: int) -> Matrix:
    """Return the ``n x n`` identity matrix."""
    return make(n, n, [int(i == j) for i in range(n) for j in range(n)])


def from_entries(rows: int, cols: int, flat: list[Any]) -> Any:
    """Return an ER2 matrix if every entry fits, else SymPy's matrix."""
    converted = [_entry(e) for e in flat]
    if any(e is None for e in converted):
        sympy = _lazy.sympy()
        return sympy.Matrix(rows, cols, [_to_sympy(e) for e in flat])
    return make(rows, cols, converted)


def from_sympy_matrix(m: Any) -> Any:
    """Return a SymPy matrix over Q as an ER2 one (else ``m`` itself)."""
    flat = [_entry(e) for e in m]
    if any(e is None for e in flat):
        return m
    return make(m.rows, m.cols, flat)


def _is_sympy_matrix(obj: Any) -> bool:
    """Whether ``obj`` is a SymPy matrix (not a ``Basic``: ``is_sympy``)."""
    import sys

    return _lazy.sympy_loaded() and isinstance(
        obj, sys.modules["sympy"].MatrixBase
    )


def _to_sympy(value):
    if _is_sympy_matrix(value):
        return value  # sympify would make it immutable
    if hasattr(value, "_sympy_"):
        return value._sympy_()
    return _lazy.sympy().sympify(value)


def _backend():
    from er2.backends import pari_backend

    pari_backend.start()
    return pari_backend


# Products up to this many entry multiplications (4x4 times 4x4) are done
# in Python: below it, the round trip to PARI costs more (measured).
_SMALL_PRODUCT = 64


# -- the type ---------------------------------------------------------------


class Matrix:
    """A matrix over Z, Q or Q(x, ...) (see the module docstring)."""

    __slots__ = ("_c", "_flat", "_k", "_r")
    # Above SymPy's matrices (10.01): with one of them on the left, SymPy
    # calls this type's reflected operator, which computes on SymPy forms
    _op_priority = 10.02
    _r: int
    _c: int
    _flat: list[Any]
    _k: str | None  # the kind, until an entry is set

    def __new__(cls, *args: Any, **kwargs: Any) -> Any:
        """Build a matrix with SymPy's constructor forms.

        ``Matrix([[1, 2], [3, 4]])``, ``Matrix([1, 2])`` (a column),
        ``Matrix(2, 2, [1, 2, 3, 4])``, ``Matrix(2, 2, lambda i, j: i + j)``,
        ``Matrix()``.  An entry outside Q and Q(x, ...), or another form,
        gives SymPy's ``Matrix``.
        """
        parsed = None if kwargs else _parse(args)
        if parsed is not None:
            rows, cols, flat = parsed
            converted = [_entry(e) for e in flat]
            if all(e is not None for e in converted):
                return make(rows, cols, converted)
        sympy = _lazy.sympy()
        from er2.backends.sympy_backend import to_sympy

        return sympy.Matrix(*to_sympy(list(args)), **kwargs)

    # -- shape and entries ----------------------------------------------

    @property
    def rows(self) -> int:
        """The number of rows."""
        return self._r

    @property
    def cols(self) -> int:
        """The number of columns."""
        return self._c

    @property
    def shape(self) -> tuple[int, int]:
        """``(rows, cols)``."""
        return self._r, self._c

    @property
    def is_square(self) -> bool:
        """Whether ``rows == cols``."""
        return self._r == self._c

    @property
    def is_Matrix(self) -> bool:  # noqa: N802 (SymPy's name)
        """True, as SymPy's matrices."""
        return True

    def _kind(self) -> str:
        """``ZZ``, ``QQ`` or ``RF``: where the entries live."""
        if self._k is None:
            self._k = _kind_of(self._flat)
        return self._k

    def tolist(self) -> list[list[Any]]:
        """Return the rows as lists."""
        c = self._c
        return [self._flat[i * c : (i + 1) * c] for i in range(self._r)]

    def flat(self) -> list[Any]:
        """Return the entries, row by row."""
        return list(self._flat)

    def __len__(self) -> int:
        """Return the number of entries."""
        return len(self._flat)

    def __iter__(self) -> Any:
        """Iterate over the entries, row by row, as SymPy's."""
        return iter(list(self._flat))

    def _index(self, k, size, flat=False):
        if isinstance(k, bool) or not isinstance(k, int):
            raise TypeError(f"invalid index {k!r}")
        if -size <= k < size:
            return k % size
        if flat:
            raise IndexError("index out of range")
        raise IndexError(f"Index out of range: a[{k}]")

    def __getitem__(self, key: Any) -> Any:
        """``m[i, j]``, ``m[k]`` (row by row), and slices of rows/columns."""
        if isinstance(key, tuple) and len(key) == 2:
            i, j = key
            if isinstance(i, slice) or isinstance(j, slice):
                rows = (
                    range(self._r)[i]
                    if isinstance(i, slice)
                    else [self._index(i, self._r)]
                )
                cols = (
                    range(self._c)[j]
                    if isinstance(j, slice)
                    else [self._index(j, self._c)]
                )
                return make(
                    len(rows),
                    len(cols),
                    [self._flat[a * self._c + b] for a in rows for b in cols],
                )
            i, j = self._index(i, self._r), self._index(j, self._c)
            return self._flat[i * self._c + j]
        if isinstance(key, slice):
            return self._flat[key]
        return self._flat[self._index(key, len(self._flat), flat=True)]

    def __setitem__(self, key: Any, value: Any) -> None:
        """``m[i, j] = v`` and ``m[k] = v``; others go to SymPy's error."""
        entry = _entry(value)
        if entry is None:
            raise TypeError(
                "an ER2 Matrix holds numbers and rational functions; "
                "build a SymPy Matrix for other entries"
            )
        if isinstance(key, tuple) and len(key) == 2:
            i, j = key
            if isinstance(i, slice) or isinstance(j, slice):
                raise TypeError("slice assignment: use SymPy's Matrix")
            k = self._index(i, self._r) * self._c + self._index(j, self._c)
        else:
            k = self._index(key, len(self._flat), flat=True)
        self._flat[k] = entry
        self._k = None

    def row(self, i: int) -> Matrix:
        """Return row ``i`` as a 1 x n matrix."""
        return self[i, :]

    def col(self, j: int) -> Matrix:
        """Return column ``j`` as an n x 1 matrix."""
        return self[:, j]

    @property
    def T(self) -> Matrix:  # noqa: N802 (SymPy's name)
        """The transpose."""
        return self.transpose()

    def transpose(self) -> Matrix:
        """Return the transpose."""
        r, c = self._r, self._c
        return make(
            c, r, [self._flat[i * c + j] for j in range(c) for i in range(r)]
        )

    def row_join(self, other: Any) -> Any:
        """Return ``self`` with the columns of ``other`` on its right."""
        if not isinstance(other, Matrix):
            return self._fallback("row_join", other)
        if self._r != other._r and self._flat and other._flat:
            raise _error(
                "ShapeError", "The matrices have incompatible number of rows."
            )
        if not self._flat:
            return other.copy()
        if not other._flat:
            return self.copy()
        a, b = self.tolist(), other.tolist()
        return make(
            self._r,
            self._c + other._c,
            [e for i in range(self._r) for e in a[i] + b[i]],
        )

    def col_join(self, other: Any) -> Any:
        """Return ``self`` with the rows of ``other`` below it."""
        if not isinstance(other, Matrix):
            return self._fallback("col_join", other)
        if self._c != other._c and self._flat and other._flat:
            raise _error(
                "ShapeError",
                "The matrices have incompatible number of columns.",
            )
        if not self._flat:
            return other.copy()
        if not other._flat:
            return self.copy()
        return make(self._r + other._r, self._c, self._flat + other._flat)

    @classmethod
    def hstack(cls, *matrices: Any) -> Any:
        """Join matrices side by side, as SymPy's ``Matrix.hstack``."""
        if not matrices:
            return zeros(0, 0)
        result = matrices[0]
        for m in matrices[1:]:
            result = result.row_join(m)
        return result.copy() if isinstance(result, Matrix) else result

    @classmethod
    def vstack(cls, *matrices: Any) -> Any:
        """Join matrices one above the other, as SymPy's ``Matrix.vstack``."""
        if not matrices:
            return zeros(0, 0)
        result = matrices[0]
        for m in matrices[1:]:
            result = result.col_join(m)
        return result.copy() if isinstance(result, Matrix) else result

    def copy(self) -> Matrix:
        """Return a copy (matrices are mutable)."""
        return make(self._r, self._c, self._flat)

    __copy__ = copy

    def __deepcopy__(self, memo: Any) -> Matrix:
        """Return a copy: the entries are immutable."""
        return self.copy()

    def __reduce__(self) -> tuple[Any, ...]:
        """Pickle as the shape and the entries."""
        return (make, (self._r, self._c, list(self._flat)))

    # -- comparison -----------------------------------------------------

    def __eq__(self, other: object) -> bool:
        """Compare as SymPy's ``==``: same shape and equal entries."""
        if isinstance(other, Matrix):
            return self.shape == other.shape and all(
                a == b for a, b in zip(self._flat, other._flat, strict=True)
            )
        if _is_sympy_matrix(other):
            return bool(self._sympy_() == other)
        return False

    def __ne__(self, other: object) -> bool:
        """Return the negation of ``==``."""
        return not self == other

    __hash__ = None  # type: ignore[assignment]  # mutable, as SymPy's

    # -- arithmetic -------------------------------------------------------

    def _sympy_op(self, other, op):
        """Run ``op`` on the SymPy form (other operand types)."""
        return op(self._sympy_(), _to_sympy(other))

    def _same_shape(self, other, sign):
        if self.shape != other.shape:
            raise _error(
                "ShapeError",
                f"Matrix size mismatch: {self.shape} {sign} {other.shape}.",
            )

    def __add__(self, other: Any) -> Any:
        """Entrywise sum of two matrices of the same shape."""
        if isinstance(other, Matrix):
            self._same_shape(other, "+")
            return make(
                self._r,
                self._c,
                [a + b for a, b in zip(self._flat, other._flat, strict=True)],
            )
        if _is_sympy_matrix(other):
            return self._sympy_op(other, lambda a, b: a + b)
        return NotImplemented

    def __radd__(self, other: Any) -> Any:
        """``other + self`` (a SymPy matrix)."""
        if _is_sympy_matrix(other):
            return self._sympy_op(other, lambda a, b: b + a)
        return NotImplemented

    def __neg__(self) -> Matrix:
        """Return ``-self``."""
        return make(self._r, self._c, [-a for a in self._flat])

    def __pos__(self) -> Matrix:
        """Return ``self``."""
        return self

    def __sub__(self, other: Any) -> Any:
        """Entrywise difference of two matrices of the same shape."""
        if isinstance(other, Matrix):
            self._same_shape(other, "+")  # SymPy: a - b is a + (-b)
            return make(
                self._r,
                self._c,
                [a - b for a, b in zip(self._flat, other._flat, strict=True)],
            )
        if _is_sympy_matrix(other):
            return self._sympy_op(other, lambda a, b: a - b)
        return NotImplemented

    def __rsub__(self, other: Any) -> Any:
        """``other - self`` (a SymPy matrix)."""
        if _is_sympy_matrix(other):
            return self._sympy_op(other, lambda a, b: b - a)
        return NotImplemented

    def _scalar(self, other, op):
        s = _entry(other)
        if s is None:
            return None
        return make(self._r, self._c, [op(a, s) for a in self._flat])

    def _matmul(self, other):
        if self._c != other._r:
            raise _error(
                "ShapeError",
                f"Matrix size mismatch: {self.shape} * {other.shape}.",
            )
        if not (self._r and self._c and other._c):
            return zeros(self._r, other._c)
        if self._r * self._c * other._c <= _SMALL_PRODUCT:
            a, b, n, k = self._flat, other._flat, self._c, other._c
            flat = []
            for i in range(self._r):
                for j in range(k):
                    total: Any = 0
                    for t in range(n):
                        total = total + a[i * n + t] * b[t * k + j]
                    flat.append(total)
            return make(self._r, k, flat)
        if "RF" not in (self._kind(), other._kind()):
            from er2.backends import flint_backend

            if flint_backend.available():  # FLINT: x2.3-2.9 over PARI
                return flint_backend.matmul(self, other)
        backend = _backend()
        return backend.from_pari(
            backend.to_pari(self) * backend.to_pari(other)
        )

    def __mul__(self, other: Any) -> Any:
        """Matrix product, or every entry times a number or polynomial."""
        if isinstance(other, Matrix):
            return self._matmul(other)
        result = self._scalar(other, lambda a, s: a * s)
        if result is not None:
            return result
        if rational_leaves(other):
            return self._sympy_op(other, lambda a, b: a * b)
        return NotImplemented

    def __rmul__(self, other: Any) -> Any:
        """Multiply every entry by a number or polynomial on the left."""
        result = self._scalar(other, lambda a, s: s * a)
        if result is not None:
            return result
        if rational_leaves(other):
            return self._sympy_op(other, lambda a, b: b * a)
        return NotImplemented

    def __matmul__(self, other: Any) -> Any:
        """Matrix product (only of matrices, as SymPy's ``@``)."""
        if isinstance(other, Matrix):
            return self._matmul(other)
        if _is_sympy_matrix(other):
            return self._sympy_op(other, lambda a, b: a @ b)
        return NotImplemented

    def __rmatmul__(self, other: Any) -> Any:
        """``other @ self`` (a SymPy matrix)."""
        if _is_sympy_matrix(other):
            return self._sympy_op(other, lambda a, b: b @ a)
        return NotImplemented

    def __truediv__(self, other: Any) -> Any:
        """Every entry divided by a nonzero number or polynomial."""
        s = _entry(other)
        if s is not None and s != 0:
            return make(self._r, self._c, [_div(a, s) for a in self._flat])
        if s is not None or rational_leaves(other):
            return self._sympy_op(other, lambda a, b: a / b)  # zoo, as SymPy
        return NotImplemented

    def __pow__(self, exponent: Any) -> Any:
        """Integer powers of a square matrix; ``m^-1`` is the inverse."""
        if isinstance(exponent, bool) or not isinstance(exponent, int):
            return self._sympy_op(exponent, lambda a, b: a**b)
        if not self.is_square:
            raise _error("NonSquareMatrixError")
        if exponent == 0:
            return eye(self._r)
        if exponent == 1:
            return self.copy()
        if not self._r:
            return self.copy()
        backend = _backend()
        try:
            return backend.from_pari(backend.to_pari(self) ** int(exponent))
        except backend.PariError as error:
            raise backend._singular_or_other(error) from None

    # -- linear algebra (PARI, through dispatch) -------------------------

    def det(self, **kwargs: Any) -> Any:
        """Return the determinant (``method=`` options go to SymPy)."""
        if kwargs:
            return self._fallback("det", **kwargs)
        if not self.is_square:
            raise _error("NonSquareMatrixError")
        if not self._r:
            return 1
        from er2 import dispatch

        return dispatch.det(self)

    def inv(self, **kwargs: Any) -> Any:
        """Return the inverse (``NonInvertibleMatrixError`` if singular)."""
        if kwargs:
            return self._fallback("inv", **kwargs)
        if not self.is_square:
            raise _error(
                "NonSquareMatrixError", "A Matrix must be square to invert."
            )
        if not self._r:
            return self.copy()
        from er2 import dispatch

        return dispatch.inverse(self)

    def rank(self, **kwargs: Any) -> int:
        """Return the rank."""
        if kwargs:
            return self._fallback("rank", **kwargs)
        if not self._flat:
            return 0
        from er2 import dispatch

        return dispatch.rank(self)

    def nullspace(self, **kwargs: Any) -> list[Matrix]:
        """Return SymPy's kernel basis: one vector per free column.

        Vector ``k`` is 1 in the ``k``-th free column of ``rref`` and 0 in
        the others (``dispatch.kernel`` gives the echelon basis instead).
        """
        if kwargs:
            return self._fallback("nullspace", **kwargs)
        reduced, pivots = self.rref()
        basis = []
        for free in range(self._c):
            if free in pivots:
                continue
            v: list[Any] = [0] * self._c
            v[free] = 1
            for i, p in enumerate(pivots):
                v[p] = _entry(-reduced._flat[i * self._c + free])
            basis.append(make(self._c, 1, v))
        return basis

    def trace(self) -> Any:
        """Return the sum of the diagonal."""
        if not self.is_square:
            raise _error("NonSquareMatrixError")
        total: Any = 0
        for i in range(self._r):
            total = total + self._flat[i * self._c + i]
        return total

    def rref(self, **kwargs: Any) -> tuple[Matrix, tuple[int, ...]]:
        """Return ``(reduced row echelon form, pivot columns)``."""
        if kwargs:
            return self._fallback("rref", **kwargs)
        if self._flat and self._kind() != "RF":
            from er2.backends import flint_backend

            if flint_backend.available():  # FLINT: x16-23 over PARI (D37b)
                return flint_backend.rref(self)
            # over Q, PARI's elimination: x12 faster at 30x30
            found = _backend().rref(self)
            if found is not None:
                top, pivots = found
                flat = top._flat if pivots else []
                flat = flat + [0] * (len(self._flat) - len(flat))
                return make(self._r, self._c, flat), pivots
        rows = [list(r) for r in self.tolist()]
        pivots = []
        done = 0
        for col in range(self._c):
            pivot = next(
                (i for i in range(done, self._r) if rows[i][col] != 0), None
            )
            if pivot is None:
                continue
            rows[done], rows[pivot] = rows[pivot], rows[done]
            head = rows[done][col]
            rows[done] = [_div(x, head) for x in rows[done]]
            for i, row in enumerate(rows):
                if i != done and row[col] != 0:
                    f = row[col]
                    rows[i] = [
                        _entry(a - f * b)
                        for a, b in zip(row, rows[done], strict=True)
                    ]
            pivots.append(col)
            done += 1
            if done == self._r:
                break
        flat = [e for r in rows for e in r]
        return make(self._r, self._c, flat), tuple(pivots)

    def dot(self, other: Any) -> Any:
        """Return the dot product of two vectors of the same length."""
        if not isinstance(other, Matrix):
            return self._fallback("dot", other)
        if (
            1 not in self.shape
            or 1 not in other.shape
            or len(self) != len(other)
        ):
            raise _error("ShapeError")
        total: Any = 0
        for a, b in zip(self._flat, other._flat, strict=True):
            total = total + a * b
        return total

    def applyfunc(self, f: Any) -> Any:
        """Return the matrix of ``f(entry)``."""
        return from_entries(self._r, self._c, [f(a) for a in self._flat])

    def subs(self, *args: Any, **kwargs: Any) -> Any:
        """Substitute in every entry (``RationalFunction.subs``)."""
        return self.applyfunc(
            lambda a: a.subs(*args, **kwargs) if hasattr(a, "subs") else a
        )

    # -- the SymPy form ---------------------------------------------------

    def _sympy_(self) -> Any:
        """Return SymPy's (mutable) ``Matrix`` with the same entries."""
        sympy = _lazy.sympy()
        return sympy.Matrix(
            self._r, self._c, [_to_sympy(a) for a in self._flat]
        )

    def _fallback(self, name, *args, **kwargs):
        _warn_slow(name, stacklevel=4)
        return getattr(self._sympy_(), name)(*args, **kwargs)

    def __getattr__(self, name: str) -> Any:
        """Fall back to SymPy's ``Matrix`` for its other methods."""
        if name.startswith("_"):
            raise AttributeError(name)
        _warn_slow(name)
        return getattr(self._sympy_(), name)

    # -- output ---------------------------------------------------------

    def __str__(self) -> str:
        """``Matrix([[1, 2], [3, 4]])``, as SymPy's ``str``."""
        if not self._flat:
            return f"Matrix({self._r}, {self._c}, [])"
        return f"Matrix({self.tolist()!r})"

    def __repr__(self) -> str:
        """Return the aligned table SymPy's ``repr`` prints."""
        if not self._flat:
            return f"Matrix({self._r}, {self._c}, [])"
        cells = [[str(a) for a in row] for row in self.tolist()]
        widths = [max(len(row[j]) for row in cells) for j in range(self._c)]
        lines = [
            "["
            + ", ".join(s.rjust(w) for s, w in zip(row, widths, strict=True))
            + "]"
            for row in cells
        ]
        table = ",\n".join(lines)
        if self._r == 1:
            return f"Matrix([{table}])"
        return f"Matrix([\n{table}])"

    def _latex(self, printer: Any) -> str:
        """Return the LaTeX SymPy writes (its printer protocol)."""
        if getattr(printer, "options", None) != {}:
            return printer._print(self._sympy_())
        lines = [
            " & ".join(printer._print(a) for a in row) for row in self.tolist()
        ]
        if self._r == 0:
            lines = []
        env = "matrix" if self._c <= 10 else "array"
        head = "{" + "c" * self._c + "}" if env == "array" else ""
        body = r"\\".join(lines)
        return rf"\left[\begin{{{env}}}{head}{body}\end{{{env}}}\right]"

    def _repr_latex_(self) -> str:
        """Render as math in Jupyter and Quarto (``config.display_math``)."""
        return latex(self, display=config.display_math)._repr_latex_()


def echelon_form(matrix: Matrix) -> Matrix:
    """Return the reduced row echelon form (``dispatch.echelon_form``)."""
    return matrix.rref()[0]


def rational_leaves(other: Any) -> bool:
    """Whether ``other`` makes a product SymPy's (a float, a SymPy value)."""
    return (
        isinstance(other, float)
        or _lazy.is_sympy(other)
        or _is_sympy_matrix(other)
        or type(other).__name__
        in ("Real", "PowerSeries", "QuadraticNumber", "Infinity")
    )
