# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Switches for features that are not the default yet.

``rational_core`` (D26, docs/decisions/): when true, ``sym x`` and the
predefined symbols ``_x, _y, ...`` are ER2 ``Symbol`` objects, so values
built from them with ``+ - * /`` and integer powers are
``RationalFunction`` objects computed by PARI.  It is on by default
since D26 step 3 (2026-11-29); ``ER2_RATIONAL_CORE=0`` turns it off when
ER2 starts, giving SymPy symbols as before (the test suite uses it to
run everything both ways).

``elementary_core`` (D27, D28, docs/decisions/): when true (it needs
``rational_core``), ``sin``, ``cos``, ``exp``, ``sinh``... of an argument
linear in the symbols give ``ElementaryFunction`` values computed by PARI
(``e^(ix)``, ``e^x``).  On by default since D27 step 3 (2026-11-29);
``ER2_ELEMENTARY_CORE=0`` turns it off when ER2 starts.

``display_math``: when true, Jupyter and Quarto show a
``RationalFunction`` or ``ElementaryFunction`` value as display math
(``$$...$$``, on its own line and full size), as they show a SymPy
expression; when false, as inline math (``$...$``), like ER2's other
objects (``Factorization``, ``GF``...).  On by default;
``ER2_DISPLAY_MATH=0`` turns it off when ER2 starts.  ``latex(f)`` is not
affected: it is inline unless ``display=True``.
"""

import os

rational_core = os.environ.get("ER2_RATIONAL_CORE", "1") != "0"
elementary_core = os.environ.get("ER2_ELEMENTARY_CORE", "1") != "0"
display_math = os.environ.get("ER2_DISPLAY_MATH", "1") != "0"


class ER2PerformanceWarning(UserWarning):
    """A slow path was taken (e.g. a SymPy method on a RationalFunction)."""
