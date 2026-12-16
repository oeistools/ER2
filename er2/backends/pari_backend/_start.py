# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Starting PARI on first use, its settings and the user's GP files."""

import glob
import os
import re
import warnings

from er2 import _lazy

# os.path, not pathlib: pathlib costs 2.7 ms of startup (PERFORMANCE_ROADMAP)
TABLE_PATH = os.path.join(
    os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
    ),
    "data",
    "pari_functions.csv",
)


class _SympyOnDemand:
    """``sympy.X`` imports SymPy on first use (``er2._lazy``).

    Number theory never needs SymPy; only conversions of SymPy objects and
    of PARI polynomials, series and reals do.
    """

    def __getattr__(self, name):
        return getattr(_lazy.sympy(), name)


sympy = _SympyOnDemand()


class _NotStartedError(Exception):
    """Stands for ``cypari2.PariError`` until PARI starts."""


class _Pending:
    """A PARI object not made yet; PARI starts on its first use.

    PARI is loaded only when a program uses it (D24, user 2026-11-26):
    importing cypari2 and starting PARI is about a third of ER2's start,
    and a program that only computes with ``int`` or SymPy never needs
    it.  ``PARI`` and the fixed GP functions below are ``_Pending``
    until then; ``start()`` replaces them, in this module, by the real
    objects, so once PARI runs nothing goes through this class.
    """

    __slots__ = ("_name",)

    def __init__(self, name):
        self._name = name

    def _real(self):
        start()
        return _STARTED[self._name]

    def __call__(self, *args, **kwargs):
        return self._real()(*args, **kwargs)

    def __getattr__(self, name):
        return getattr(self._real(), name)

    def __repr__(self):
        return f"<PARI {self._name}, not started yet>"


_STARTED: dict[str, object] = {}  # name -> real object, once PARI runs
_GP_TEXT: dict[
    str, str
] = {}  # module name -> its fixed GP text, compiled at start
PARI = _Pending("PARI")
PariError = _NotStartedError
# No object is a PARI object before PARI starts: ``isinstance(x, _Gen)``
# stays cheap and False until then.
_Gen = type("_NoGen", (), {})
_NO_GEN = _Gen
# The namespaces of the modules of this package: ``start()`` puts the
# real PARI objects in each, so they read them as plain globals.
_HOMES: list[dict] = []


def register(namespace):
    """Have ``start()`` put the real PARI objects in ``namespace``."""
    _HOMES.append(namespace)


register(globals())


def pari_started():
    """Whether PARI has been started (by a computation that needed it)."""
    return bool(_STARTED)


def start():
    """Import cypari2 and start PARI, if not done yet."""
    if _STARTED:
        return
    import cypari2

    # PARI precomputes a table of small primes when it starts: up to
    # 500000 by default, which is 20 of the 24 ms the start takes.  Up to
    # 65536 it takes 4 ms, and nothing gets slower: factoring numbers
    # whose primes lie between the two limits is in fact faster (250 us
    # against 680 us), and no result changes (2026-11-26, measured;
    # ARCHITECTURE §2.1).  PARI 2.19 (Python 3.13+) takes 25 ms whatever
    # the limit: it multiplies the primes up to factorlimit (2^20), which
    # Pari() cannot lower before it starts (2026-12-08, profiled;
    # docs/PERFORMANCE_ROADMAP.md, open item 3).
    real = cypari2.Pari(maxprime=65536)
    _STARTED["PARI"] = real
    for name, text in _GP_TEXT.items():
        _STARTED[name] = real(text)
    for home in _HOMES:
        for name, value in _STARTED.items():
            # a _Pending one, unless a test replaced it
            if isinstance(home.get(name), _Pending):
                home[name] = value
        if home.get("PariError") is _NotStartedError:
            home["PariError"] = cypari2.PariError
        if home.get("_Gen") is _NO_GEN:
            home["_Gen"] = cypari2.gen.Gen
    _GP_INFINITY.update({1: real("+oo"), -1: real("-oo")})
    set_stack(max_size=DEFAULT_STACK_MAX)
    set_precision(DEFAULT_PRECISION)
    load_user_gp()


# The user's own GP functions (D30): every ``*.gp`` in ``~/.config/er2/gp``
# (``$XDG_CONFIG_HOME/er2/gp``) and in the directories of ``ER2_GP_PATH``
# (separated by ``os.pathsep``) is read when PARI starts, so programs that
# never use PARI pay nothing.  Their functions are ``pari.<name>``, with
# ER2's conversions; they are not stable API (STABILITY.md N1).
USER_FUNCTIONS: dict[str, object] = {}  # name -> the .gp file that defines it
_GP_DEFINITION = re.compile(r"^\s*([A-Za-z]\w*)\s*\([^()]*\)\s*=(?!=)", re.M)


def user_gp_directories():
    """Return the directories ER2 reads GP functions from, in order."""
    config = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config"
    )
    directories = [os.path.join(config, "er2", "gp")]
    extra = os.environ.get("ER2_GP_PATH", "")
    directories += [d for d in extra.split(os.pathsep) if d]
    return directories


def load_user_gp():
    """Read the user's ``.gp`` files with PARI's ``read`` (D30).

    Files are read in name order, directory by directory.  A file that
    PARI cannot read gives a warning naming it, and the others are still
    read.  ``ER2_NO_USER_GP=1`` in the environment skips them all (D37c).
    Returns ``USER_FUNCTIONS``.
    """
    if os.environ.get("ER2_NO_USER_GP", "") not in ("", "0"):
        return USER_FUNCTIONS  # D37c: run without the user's files
    for directory in user_gp_directories():
        for path in sorted(glob.glob(os.path.join(directory, "*.gp"))):
            try:
                PARI.read(path)
            except PariError as error:
                warnings.warn(
                    f"ER2 could not read the GP file {path}: {error}",
                    RuntimeWarning,
                    stacklevel=2,
                )
                continue
            with open(path, encoding="utf-8", errors="replace") as f:
                for name in _GP_DEFINITION.findall(f.read()):
                    USER_FUNCTIONS[name] = path
    return USER_FUNCTIONS


def _user_function(name):
    """Return ER2's function for the user's GP function ``name``."""

    def function(*args):
        start()
        closure = PARI(name)  # an identifier defined by the user's file
        return from_pari(closure(*[to_pari(a) for a in args]))

    function.__name__ = function.__qualname__ = name
    function.__doc__ = (
        f"The user's GP function {name}, from {USER_FUNCTIONS[name]} (D30)."
    )
    return function


def _gp(name, text):
    """Return the fixed GP function ``text``, compiled when PARI starts."""
    _GP_TEXT[name] = text
    return _Pending(name)


# PARI's default maximum stack is only ~8 MB.  The maximum is reserved
# address space; the stack grows into it only when a computation needs it.
DEFAULT_STACK_MAX = 2**30


def set_stack(size=None, max_size=None):
    """Set the PARI stack size and its maximum, in bytes.

    This clears the PARI stack, so call it before a computation, not
    during one.  ``None`` keeps the current value.
    """
    size = PARI.stacksize() if size is None else size
    max_size = PARI.stacksizemax() if max_size is None else max_size
    PARI.allocatemem(size, max(size, max_size), silent=True)


def set_precision(digits):
    """Set the precision of real results, in decimal digits."""
    PARI.set_real_precision(digits)


# cypari2 lowers PARI's real precision to 15 digits (a Python float); ER2
# uses GP's default, 38 digits.  cypari2 methods do not read this default,
# so ``_function`` passes it to every method that takes ``precision``.
DEFAULT_PRECISION = 38


_GP_INFINITY: dict[int, object] = {}  # filled when PARI starts


# Last: these modules import this one, and the names are
# used only when called.
from ._input import to_pari  # noqa: E402
from ._output import from_pari  # noqa: E402
