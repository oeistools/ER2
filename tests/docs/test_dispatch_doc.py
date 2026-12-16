# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""``docs/DISPATCH.md`` is generated from the dispatch table (D33a).

The file lists every implementation of every operation; it must not
drift from ``er2/dispatch``.  When this fails, run
``make sync-dispatch``.
"""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _tool():
    """Import ``tools/dispatch_table.py`` by path."""
    path = ROOT / "tools" / "dispatch_table.py"
    spec = importlib.util.spec_from_file_location("dispatch_table", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_dispatch_doc_is_up_to_date():
    tool = _tool()
    assert tool.DOC_PATH.read_text(encoding="utf-8") == tool.render(), (
        "docs/DISPATCH.md is stale: run `make sync-dispatch`"
    )
