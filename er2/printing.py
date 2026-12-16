# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Plain-text and LaTeX output (ARCHITECTURE.md §3.6, D11).

* ``ER2StrPrinter`` prints SymPy expressions in ER2 notation (``x^2``).
  ``install()`` makes it SymPy's default for the current process; the ER2
  entry points call it, a plain ``import er2`` does not (D11).
* ``latex(obj)`` returns the LaTeX of any mathematical object as a
  ``Tex`` string, which renders as math in Jupyter and Quarto.
* ``show(*objs)`` renders objects as math in notebooks and prints them
  as ER2 text in a terminal.
"""

from __future__ import annotations

import functools
import sys
from fractions import Fraction

from er2 import _lazy

TYPE_CHECKING = False
if TYPE_CHECKING:  # annotations only: ``typing`` costs startup
    from typing import Any

__all__ = ["Tex", "install", "latex", "show", "uninstall"]


@functools.cache
def _printer_class():
    """Return ``ER2StrPrinter``, built when SymPy is first needed."""
    sympy = _lazy.sympy()
    from sympy.printing.precedence import precedence
    from sympy.printing.str import StrPrinter

    class ER2StrPrinter(StrPrinter):
        """SymPy's ``StrPrinter`` with ``^`` for powers."""

        def _print_Pow(self, expr, rational=False):  # noqa: N802 (SymPy API)
            """Print a power as ``base^exp`` (SymPy prints ``base**exp``)."""
            prec = precedence(expr)
            if expr.exp is sympy.S.Half and not rational:
                return f"sqrt({self._print(expr.base)})"
            if expr.is_commutative:
                if -expr.exp is sympy.S.Half and not rational:
                    return f"1/sqrt({self._print(expr.base)})"
                if expr.exp is -sympy.S.One:
                    base = self.parenthesize(expr.base, prec, strict=False)
                    return f"1/{base}"
            base = self.parenthesize(expr.base, prec, strict=False)
            exp = self.parenthesize(expr.exp, prec, strict=False)
            return f"{base}^{exp}"

        def _print_Poly(self, expr):  # noqa: N802 (SymPy API)
            """Print a polynomial with ``^`` for its generators' powers.

            SymPy's method prints coefficients and generators through
            ``self._print`` and writes ``**`` only between a generator and
            its exponent, so replacing ``**`` changes exactly those.
            """
            return super()._print_Poly(expr).replace("**", "^")

    return ER2StrPrinter


def __getattr__(name: str) -> type:
    """Build ``ER2StrPrinter`` on first access (it needs SymPy)."""
    if name == "ER2StrPrinter":
        return _printer_class()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def er2_str(expr: Any, **settings: Any) -> str:
    """Return ``expr`` as a string in ER2 notation."""
    return _printer_class()(settings).doprint(expr)


_original_sstr = None


def install() -> None:
    """Make ER2 notation SymPy's default ``str``/``repr`` in this process.

    If SymPy is not imported yet, this happens as soon as it is (D11): a
    program that never uses SymPy never loads it.
    """
    _lazy.when_sympy_loaded(_install_now)


def _install_now():
    global _original_sstr
    import sympy.printing.str as sympy_str

    if _original_sstr is None:
        _original_sstr = sympy_str.sstr
        sympy_str.sstr = er2_str


def uninstall() -> None:
    """Restore SymPy's own printer (undo ``install``)."""
    global _original_sstr
    _lazy.cancel(_install_now)
    if _original_sstr is not None:
        import sympy.printing.str as sympy_str

        sympy_str.sstr = _original_sstr
        _original_sstr = None


class Tex(str):
    """A LaTeX string (without ``$``) that renders as math in notebooks.

    It is an ordinary ``str``, so it can be written to files or used in
    f-strings and Matplotlib labels.  Jupyter and Quarto render it through
    ``_repr_latex_``; Quarto inline expressions (`` `{python} latex(f)` ``)
    render it through ``_repr_markdown_``.
    """

    display: bool

    def __new__(cls, body: str, display: bool = False) -> Tex:
        """Create a ``Tex`` from the LaTeX ``body``."""
        self = super().__new__(cls, body)
        self.display = display
        return self

    def _delimited(self) -> str:
        return f"$${self}$$" if self.display else f"${self}$"

    def _repr_latex_(self) -> str:
        return self._delimited()

    def _repr_markdown_(self) -> str:
        return self._delimited()


def latex(obj: Any, *, display: bool = False, **options: Any) -> Tex:
    """Return the LaTeX of ``obj`` as a ``Tex``.

    ``display=True`` renders it as display math (``$$...$$``) in
    notebooks.  ``options`` are passed to SymPy's LaTeX printer.
    """
    return Tex(_latex(obj, options), display=display)


@functools.singledispatch
def _latex(obj, options):
    r"""Return the LaTeX body of ``obj`` (fallback: ``\texttt{repr}``).

    ER2 types implement SymPy's printer protocol (a ``_latex(printer)``
    method), so their LaTeX is also correct inside SymPy containers.
    """
    if _lazy.is_sympy(obj):
        return _lazy.sympy().latex(obj, **options)
    if callable(getattr(obj, "_latex", None)):
        # ER2 types: ER2's printer for their parts, SymPy only if a part
        # is a SymPy object (their LaTeX must not load SymPy by itself).
        return obj._latex(_PartPrinter(options))
    rich = getattr(obj, "_repr_latex_", None)
    if callable(rich):
        body = rich()
        if isinstance(body, str):
            return _strip_math(body)
    return r"\texttt{%s}" % _escape(repr(obj))


class _PartPrinter:
    """The printer ER2 types get in ``_latex(printer)``: ``latex`` again."""

    def __init__(self, options):
        self.options = options

    def _print(self, obj):
        return _latex(obj, self.options)


@_latex.register(bool)
def _(obj, options):
    return r"\text{%s}" % obj


@_latex.register(int)
def _(obj, options):
    return str(int(obj))


@_latex.register(Fraction)
def _(obj, options):
    # SymPy's form, without loading SymPy: \frac{1}{3}, - \frac{2}{5}.
    if obj.denominator == 1:
        return str(obj.numerator)
    sign = "- " if obj < 0 else ""
    return r"%s\frac{%d}{%d}" % (sign, abs(obj.numerator), obj.denominator)


@_latex.register(float)
def _(obj, options):
    sympy = _lazy.sympy()
    return sympy.latex(sympy.Float(obj))


@_latex.register(complex)
def _(obj, options):
    sympy = _lazy.sympy()
    return sympy.latex(sympy.sympify(obj))


@_latex.register(str)
def _(obj, options):
    if isinstance(obj, Tex):
        return str(obj)
    return r"\text{%s}" % _escape(obj)


@_latex.register(list)
@_latex.register(tuple)
def _(obj, options):
    items = r",\ ".join(_latex(item, options) for item in obj)
    if isinstance(obj, tuple):
        return r"\left( %s\right)" % items
    return r"\left[ %s\right]" % items


@_latex.register(set)
@_latex.register(frozenset)
def _(obj, options):
    items = sorted((_latex(item, options) for item in obj))
    return r"\left\{%s\right\}" % r", ".join(items)


@_latex.register(dict)
def _(obj, options):
    items = r", \ ".join(
        f"{_latex(k, options)} : {_latex(v, options)}" for k, v in obj.items()
    )
    return r"\left\{ %s\right\}" % items


def _strip_math(body):
    r"""Remove ``$``/``$$`` delimiters and ``\displaystyle``."""
    body = body.strip()
    for delim in ("$$", "$"):
        if body.startswith(delim) and body.endswith(delim):
            body = body[len(delim) : -len(delim)].strip()
            break
    return body.removeprefix(r"\displaystyle").strip()


def _escape(text):
    """Escape LaTeX special characters in ``text``."""
    table = {
        "\\": r"\textbackslash{}",
        "{": r"\{",
        "}": r"\}",
        "$": r"\$",
        "&": r"\&",
        "#": r"\#",
        "%": r"\%",
        "_": r"\_",
        "^": r"\^{}",
        "~": r"\~{}",
    }
    return "".join(table.get(ch, ch) for ch in text)


def show(*objs: Any) -> None:
    """Render ``objs`` as display math in notebooks, else print them."""
    display = _notebook_display()
    for obj in objs:
        if display is None:
            print(obj)
        else:
            display(latex(obj, display=True))


def _notebook_display():
    """Return IPython's ``display`` inside a kernel, else ``None``."""
    ipython = sys.modules.get("IPython")
    if ipython is None:
        return None
    shell = ipython.get_ipython()
    if shell is None or not hasattr(shell, "kernel"):
        return None
    from IPython.display import display

    return display
