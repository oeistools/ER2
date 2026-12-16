# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Load SymPy only when it is needed.

Importing SymPy takes about 0.3 s, most of an ER2 program's startup.  A
program that only uses numbers and PARI never needs it, so ER2 modules
never import it at module level; they call ``sympy()`` when they need it.

``sympy_loaded()`` is True once SymPy has been imported by anyone, ER2 or
user code.  Until then no object can be a SymPy object, so type checks
can skip it (``is_sympy``, ``is_symbolic``).  ``when_sympy_loaded(hook)``
runs ``hook`` as soon as SymPy is imported (ER2's printer is installed
this way, D11).
"""

import importlib.machinery
import sys
from collections.abc import Callable

_hooks: list[Callable[[], object]] = []


def sympy_loaded():
    """Whether SymPy has been imported (by ER2 or by user code)."""
    module = sys.modules.get("sympy")
    return module is not None and hasattr(module, "Basic")


def is_symbolic(obj):
    """Whether ``obj`` is a SymPy object other than a plain number."""
    if not sympy_loaded():
        return False  # no SymPy object can exist yet
    return isinstance(obj, sys.modules["sympy"].Basic) and not obj.is_Number


def is_sympy(obj):
    """Whether ``obj`` is a SymPy object (always False before SymPy loads)."""
    return sympy_loaded() and isinstance(obj, sys.modules["sympy"].Basic)


INSTALL = 'pip install "er2[sympy]"'


def sympy_installed():
    """Whether SymPy can be imported, without importing it."""
    import importlib.util

    try:
        return importlib.util.find_spec("sympy") is not None
    except ValueError:  # a module without a spec
        return "sympy" in sys.modules


def missing(what="This"):
    """Return the error for ``what`` needing SymPy when it is absent (D34e)."""
    verb = "need" if ", " in what else "needs"
    return ModuleNotFoundError(
        f"{what} {verb} SymPy, which is not installed: {INSTALL}",
        name="sympy",
    )


def sympy():
    """Import SymPy (if needed) and return the module.

    Without SymPy installed, raise ``missing()``: a ``ModuleNotFoundError``
    that says how to install it (D34).
    """
    try:
        import sympy as module
    except ModuleNotFoundError as error:
        if error.name != "sympy":
            raise
        raise missing() from None
    _run_hooks()
    return module


def preload():
    """Start importing SymPy in a background thread; return the thread.

    For the REPL and the Jupyter kernel: the import runs while the user
    types, so the first symbolic command does not wait for it.  A
    program run from a file never calls this, so it pays only for what
    it uses.  If the user needs SymPy before the thread is done, Python's
    import lock makes them wait for that one import, never a second.
    The thread is not a daemon: interpreter exit waits for it rather than
    stopping it in the middle of an import.
    """
    import threading

    if sympy_loaded():
        return None
    thread = threading.Thread(target=sympy, name="er2-preload-sympy")
    thread.start()
    return thread


def when_sympy_loaded(hook):
    """Run ``hook()`` now if SymPy is loaded, else right after it loads."""
    if sympy_loaded():
        hook()
        return
    if hook not in _hooks:
        _hooks.append(hook)
    if not any(isinstance(f, _SympyFinder) for f in sys.meta_path):
        sys.meta_path.insert(0, _SympyFinder())


def cancel(hook):
    """Forget a hook registered with ``when_sympy_loaded``."""
    if hook in _hooks:
        _hooks.remove(hook)


def _run_hooks():
    while _hooks:
        _hooks.pop(0)()


class _SympyFinder:
    """Run the hooks after ``import sympy``, whoever imports it.

    A plain class: ``sys.meta_path`` only needs ``find_spec``, and
    ``importlib.abc`` imports ``pathlib`` on Python 3.12 and 3.13.
    """

    def find_spec(self, name, path=None, target=None):
        """Wrap the loader of the top-level ``sympy`` package."""
        if name != "sympy":
            return None
        sys.meta_path.remove(self)
        spec = importlib.machinery.PathFinder.find_spec(name, path)
        if spec is None or spec.loader is None:
            return spec
        loader = spec.loader
        original = loader.exec_module

        def exec_module(module):
            original(module)
            _run_hooks()

        loader.exec_module = exec_module
        return spec
