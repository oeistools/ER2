# (c) ER2 2026
"""The table of PARI functions: the prelude and pari.<name>."""

import csv
import functools
import math

from ._input import to_pari
from ._numbers import _call, factor
from ._output import from_pari
from ._start import (
    PARI,
    TABLE_PATH,
    USER_FUNCTIONS,
    _user_function,
    register,
    set_precision,
    set_stack,
    start,
)

register(globals())  # PARI and the GP functions, once PARI starts


# Prelude predicates that return a Python bool.  ``ispower`` and
# ``isprimepower`` return an exponent, as in PARI (0 when false).
_BOOLEAN = {"isprime", "ispseudoprime", "issquare", "issquarefree"}


# D37a: f(range(a, b, s)) is a list computed in one GP call, vector(m, i,
# f(a + (i - 1)*s, ...)) — ×8–9 faster than calling f for each number.
# The GP text is built from the PARI table's fixed names only, once per
# function and number of extra arguments.
_BATCH: dict[tuple[str, int], object] = {}


def _batch(pari_name, numbers, extra):
    """Return ``[f(n, *extra) for n in numbers]`` from one GP call."""
    key = (pari_name, len(extra))
    closure = _BATCH.get(key)
    if closure is None:
        names = [f"e{i}" for i in range(len(extra))]
        tail = "".join(f", {n}" for n in names)
        body = f"{pari_name}(a + (i - 1) * s{tail})"
        closure = PARI(f"(a, s, m{tail}) -> vector(m, i, {body})")
        _BATCH[key] = closure
    m = len(numbers)
    if not m:
        return []
    args = [to_pari(e) if type(e) is not int else e for e in extra]
    result = closure(numbers.start, numbers.step, m, *args)
    try:
        # integers: read the text of the whole vector at once, in C
        return list(map(int, str(result)[1:-1].split(",")))
    except ValueError:
        return from_pari(result)


def _function(row):
    """Return the ER2 function for a row of the PARI table."""
    pari_name, er2_name = row["pari_name"], row["er2_name"]
    call = functools.partial(_call, pari_name)
    convert = bool if er2_name in _BOOLEAN else _same
    takes = []  # whether it takes ``precision``: known once PARI runs

    def function(*args, **kwargs):
        if not takes:
            method = getattr(PARI, pari_name)
            takes.append("precision" in _parameters(method))
        if takes[0] and "precision" not in kwargs:
            kwargs["precision"] = PARI.get_real_precision_bits()
        if args and type(args[0]) is range and not kwargs:
            # D37a: one GP call for the whole range
            return [convert(v) for v in _batch(pari_name, args[0], args[1:])]
        try:
            return convert(call(*args, **kwargs))
        except TypeError as error:
            # cypari2 names the PARI function: "eulerphi() takes ..."
            text = str(error)
            if er2_name == pari_name or not text.startswith(pari_name):
                raise
            raise TypeError(er2_name + text[len(pari_name) :]) from None

    function.__name__ = function.__qualname__ = er2_name
    function.__doc__ = (
        f"{_summary(row)}\n\nPARI function ``{pari_name}``."
        if _summary(row)
        else f"PARI function ``{pari_name}``."
    )
    return function


def _same(value):
    return value


def _parameters(method):
    # cypari2 methods are Cython functions with a ``__code__``: reading
    # its argument names spares importing ``inspect`` at startup (2 ms)
    code = getattr(method, "__code__", None)
    if code is not None:
        return code.co_varnames[: code.co_argcount + code.co_kwonlyargcount]
    import inspect

    try:
        return inspect.signature(method).parameters
    except (TypeError, ValueError):
        return {}


def _read_table():
    """Read the PARI table's first four columns; the text ones on demand.

    ``pari_name``, ``section``, ``er2_name`` and ``status`` never hold
    a comma or a quote, so a plain split reads them; ``note`` and
    ``summary`` (quoted, with commas) stay as the rest of the line and
    are parsed by ``_summary`` only for the rows that need it. Startup
    reads about 1200 rows, of which a few dozen need their summary.
    """
    with open(TABLE_PATH, encoding="utf-8") as fh:
        text = fh.read()
    lines = text.splitlines()
    rows = []
    for line in lines[1:]:
        pari_name, section, er2_name, status, rest = line.split(",", 4)
        rows.append(
            {
                "pari_name": pari_name,
                "section": section,
                "er2_name": er2_name,
                "status": status,
                "_rest": rest,
            }
        )
    return rows


def _summary(row):
    """Return the ``summary`` column of a row of ``_read_table``."""
    if "summary" not in row:
        note, summary = next(csv.reader([row["_rest"]]))
        row["note"], row["summary"] = note, summary
    return row["summary"]


# The note of the functions PARI 2.19 added: with an older PARI they are
# in the table but not in cypari2 (Python 3.12 keeps PARI 2.17).
_NEWER_PARI = "PARI 2.19 or later"
_TABLE = _read_table()
# Every GP function and constant: GP reserves these names (``variable``).
_GP_NAMES = frozenset(row["pari_name"] for row in _TABLE)
_ALL_ROWS = [
    row
    for row in _TABLE
    if row["status"] in ("prelude", "namespace", "wrapper")
]
# The rows that cypari2 methods implement directly.
_ROWS = [row for row in _ALL_ROWS if row["status"] != "wrapper"]

# Top-level ER2 functions (the ``prelude`` rows); ``factor`` has its own.
PRELUDE = {
    row["er2_name"]: _function(row)
    for row in _ROWS
    if row["status"] == "prelude"
}
PRELUDE["factor"] = factor

# The product of the primes up to 47.  ``isprime`` of an int above 47 that
# shares a factor with it is False at once: one gcd in C (0.1 us) instead
# of the call to PARI (4 us).  Most integers have a small factor (above
# 80 % of them), and primes and the rest still go to PARI's proof
# (benchmarks/routes.py; SymPy's isprime wins on composites only by doing
# the same, and is slower on primes).
_PRIMORIAL_47 = 614889782588491410


def _isprime_filter(prove):
    """Wrap PARI's ``isprime`` with the small-factor test."""

    def isprime(n, *args, **kwargs):
        if (
            type(n) is int
            and n > 47
            and not args
            and not kwargs
            and math.gcd(n, _PRIMORIAL_47) != 1
        ):
            return False
        return prove(n, *args, **kwargs)

    isprime.__name__ = isprime.__qualname__ = "isprime"
    isprime.__doc__ = prove.__doc__
    return isprime


PRELUDE["isprime"] = _isprime_filter(PRELUDE["isprime"])


class PariNamespace:
    """PARI functions by their ER2 names: ``pari.eulerphi`` is ``phi``.

    Every function converts its arguments and results (ER2 numbers in and
    out).  Functions that take a GP expression in GP take a Python
    function instead: ``pari.sum(lambda n: 1/n^2, 1, 10)``.  ``pari.raw``
    is the cypari2 instance itself, for the rare cases that need raw PARI
    objects.
    """

    def __init__(self, rows):
        """Index the ``prelude``, ``namespace`` and ``wrapper`` rows."""
        self._rows = {row["er2_name"]: row for row in rows}
        self.set_stack = set_stack
        self.set_precision = set_precision

    @property
    def raw(self):
        """The cypari2 instance (PARI starts if it has not yet)."""
        start()
        return PARI

    def __getattr__(self, name):
        """Return the ER2 function for ``name`` (created on first use)."""
        row = self.__dict__.get("_rows", {}).get(name)
        if row is None:
            if name.startswith("_"):
                raise AttributeError(name)
            start()  # reads the user's GP files (D30)
            if name in USER_FUNCTIONS:
                function = _user_function(name)
                setattr(self, name, function)
                return function
            raise AttributeError(f"PARI has no ER2 function {name!r}")
        if _summary(row) is not None and row["note"].startswith(_NEWER_PARI):
            start()
            if not hasattr(PARI, row["pari_name"]):
                # Python 3.12 keeps cypari2 2.2.4, with PARI 2.17
                version = ".".join(str(int(v)) for v in PARI.version())
                raise AttributeError(
                    f"pari.{name} needs {row['note']}; this ER2 runs "
                    f"PARI {version}"
                )
        if row["status"] == "wrapper":
            from er2.backends import pari_closures

            function = pari_closures.function(name, _summary(row))
        else:
            function = PRELUDE.get(name) or _function(row)
        setattr(self, name, function)
        return function

    def __dir__(self):
        """List the available functions."""
        return sorted(
            {*self._rows, *USER_FUNCTIONS, "raw", "set_precision", "set_stack"}
        )

    def __repr__(self):
        """Return a short description."""
        return f"<PARI functions ({len(self._rows)}), use dir(pari)>"


pari = PariNamespace(_ALL_ROWS)
