"""Switches for features that are not the default yet.

``rational_core`` (D26, ARCHITECTURE.md §6): when true, ``sym x`` and the
predefined symbols ``_x, _y, ...`` are ER2 ``Symbol`` objects, so values
built from them with ``+ - * /`` and integer powers are
``RationalFunction`` objects computed by PARI.  It is off by default
until it becomes the default before 1.0.  The environment variable
``ER2_RATIONAL_CORE=1`` turns it on when ER2 starts (the test suite uses
it to run everything both ways).
"""

import os

rational_core = os.environ.get("ER2_RATIONAL_CORE", "") == "1"


class ER2PerformanceWarning(UserWarning):
    """A slow path was taken (e.g. a SymPy method on a RationalFunction)."""
