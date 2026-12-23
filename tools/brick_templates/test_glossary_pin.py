"""The vendored glossary tool is the pinned copy, and the glossary page matches this brick's code.

Copy this file to the brick's ``tests/`` unchanged. Regenerate ``tools/glossary_tool.py`` with the
Spec's ``tools/vendor_glossary.py``; never edit it by hand (fix the Spec, then re-pin). The tool's
behaviour is tested once, in the Spec (``tools/test_glossary_tool.py``); this brick's part is its
``features()`` file, its page and its ``[tool.morphobricks.glossary]`` table in ``pyproject.toml``.
CI may also run ``python spec/tools/vendor_glossary.py --into . --check`` against the Spec.
"""

from __future__ import annotations

import hashlib
import importlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"


def _pin() -> dict[str, str]:
    """Return the ``key = "value"`` lines of ``tools/glossary_tool.PIN``."""
    text = (TOOLS / "glossary_tool.PIN").read_text(encoding="utf-8")
    pairs = (line.split("=", 1) for line in text.splitlines() if "=" in line and line[0] != "#")
    return {key.strip(): value.strip().strip('"') for key, value in pairs}


def test_the_vendored_glossary_tool_is_the_pinned_copy() -> None:
    """Any changed byte fails; line endings are compared as committed (LF)."""
    data = (TOOLS / "glossary_tool.py").read_bytes().replace(b"\r\n", b"\n")
    blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    pin = _pin()
    assert len(pin["commit"]) == 40, "the PIN must record the full Spec commit SHA"
    assert blob == pin["blob"], "tools/glossary_tool.py differs from its pin: re-vendor, never edit"


def test_the_glossary_page_matches_the_code(monkeypatch: pytest.MonkeyPatch) -> None:
    """A changed feature is named; ``python tools/glossary_tool.py write`` updates the page."""
    monkeypatch.syspath_prepend(str(TOOLS))
    problems = importlib.import_module("glossary_tool").check(ROOT)
    assert not problems, "\n".join(problems)
