# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""``er2 --trace-backend``: which backend ran each dispatched call.

A debugging aid only.  Routing stays unobservable to programs
(LANGUAGE.md §7 R2, STABILITY N4): the trace goes to stderr, and its
format may change in any release.

For each call that goes through ``er2.dispatch`` one line is printed
when the call returns: the public name, the backend (PARI, SymPy or
ER2's own Python), the implementation, and how long choosing it, the
PARI conversions (``to_pari``, ``from_pari``) and the rest of the
computation took.  A call made inside another one prints first, and
its time is part of the outer call's too.

Nothing is wrapped until ``enable`` runs, so ER2 pays one test of a
global per dispatched call when tracing is off.
"""

import sys
import time
from typing import Any

__all__ = ["disable", "enable"]

_CONVERTERS = ("to_pari", "from_pari")
_state: dict[str, Any] = {"stream": None, "saved": []}
# One [conversion seconds] cell per traced call that is running
_frames: list[list[float]] = []
_converting = [0]  # depth: a conversion that recurses counts once


def _timed_converter(function):
    """Wrap a converter so its time goes to the innermost traced call."""

    def converter(obj):
        if _converting[0] or not _frames:
            return function(obj)
        _converting[0] += 1
        start = time.perf_counter()
        try:
            return function(obj)
        finally:
            _frames[-1][0] += time.perf_counter() - start
            _converting[0] -= 1

    converter.__wrapped__ = function
    converter.__name__ = converter.__qualname__ = function.__name__
    converter.__doc__ = function.__doc__
    return converter


def _backend(function):
    """Name the backend that ``function`` belongs to."""
    module = getattr(function, "__module__", "") or ""
    if module.startswith("er2.backends.pari") or module.startswith("cypari2"):
        return "PARI"
    if module.startswith("er2.backends.sympy") or module.startswith("sympy"):
        return "SymPy"
    if module.startswith("er2.backends.flint") or module.startswith("flint"):
        return "FLINT"
    return "ER2"


def call(name, choose, args, kwargs):
    """Run a dispatched call and print its trace line.

    ``choose()`` returns the implementation; it is timed apart from the
    call itself.
    """
    start = time.perf_counter()
    function = choose()
    chosen = time.perf_counter()
    _frames.append([0.0])
    try:
        return function(*args, **kwargs)
    finally:
        end = time.perf_counter()
        convert = _frames.pop()[0]
        _report(
            name, function, chosen - start, convert, end - chosen - convert
        )


def routed(name, function, args, kwargs):
    """Trace a call that the ER2 symbolic types send to ``function``."""
    return call(name, lambda: function, args, kwargs)


def _report(name, function, choose, convert, compute):
    stream = _state["stream"]
    if stream is None:
        return
    where = (
        f"{getattr(function, '__module__', '?')}."
        f"{getattr(function, '__qualname__', function)}"
    )

    def ms(seconds):
        return f"{seconds * 1000:.3f} ms"

    print(
        f"er2 trace: {name} -> {_backend(function)} ({where}): "
        f"dispatch {ms(choose)}, convert {ms(convert)}, "
        f"compute {ms(compute)}",
        file=stream,
    )


def enable(stream=None):
    """Start tracing dispatched calls to ``stream`` (stderr by default)."""
    from er2.backends import pari_backend, pari_closures
    from er2.dispatch import _route

    _state["stream"] = sys.stderr if stream is None else stream
    if _route._trace is None:
        # every module that calls a converter by its global name
        modules = [pari_closures, pari_backend] + [
            m
            for name, m in sorted(sys.modules.items())
            if name.startswith(pari_backend.__name__ + ".")
        ]
        for module in modules:
            for attr in _CONVERTERS:
                original = getattr(module, attr, None)
                if original is None:
                    continue
                _state["saved"].append((module, attr, original))
                setattr(module, attr, _timed_converter(original))
        _route._trace = sys.modules[__name__]


def disable():
    """Stop tracing and put the converters back."""
    from er2.dispatch import _route

    _route._trace = None
    _state["stream"] = None
    while _state["saved"]:
        module, attr, original = _state["saved"].pop()
        setattr(module, attr, original)
