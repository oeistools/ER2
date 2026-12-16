# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""``docs/API.md`` is generated from the docstrings and the dispatch table.

The reference must not drift from the code: when this fails, run
``make sync-api``.
"""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _tool():
    """Import ``tools/api_reference.py`` by path."""
    path = ROOT / "tools" / "api_reference.py"
    spec = importlib.util.spec_from_file_location("api_reference", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_api_doc_is_up_to_date():
    tool = _tool()
    assert tool.DOC_PATH.read_text(encoding="utf-8") == tool.render(), (
        "docs/API.md is stale: run `make sync-api`"
    )


def test_every_public_function_has_a_docstring():
    assert "*(no docstring)*" not in _tool().render()
