"""The vendored benchmark tool is the pinned copy, and this brick's declaration is accepted.

Copy this file to the brick's ``tests/`` unchanged. Regenerate ``tools/benchmark_tool.py`` and
``tools/benchmark_measure.py`` with the Spec's ``tools/vendor_benchmark.py``; never edit them by
hand (fix the Spec, then re-pin). The
tool's behaviour is tested once, in the Spec (``tools/test_benchmark_tool.py``); this brick's part
is its workload file and its ``[tool.morphobricks.benchmark]`` table in ``pyproject.toml``. Nothing
is timed here. CI may also run ``python spec/tools/vendor_benchmark.py --into . --check``.
"""

from __future__ import annotations

import ast
import hashlib
import importlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"


def _pin(name: str) -> dict[str, str]:
    """Return the ``key = "value"`` lines of ``tools/<name>.PIN``."""
    text = (TOOLS / f"{name}.PIN").read_text(encoding="utf-8")
    pairs = (line.split("=", 1) for line in text.splitlines() if "=" in line and line[0] != "#")
    return {key.strip(): value.strip().strip('"') for key, value in pairs}


def test_the_vendored_benchmark_tool_is_the_pinned_copy() -> None:
    """Any changed byte fails; line endings are compared as committed (LF)."""
    commits = set()
    for name in ("benchmark_tool", "benchmark_measure"):
        data = (TOOLS / f"{name}.py").read_bytes().replace(b"\r\n", b"\n")
        blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        pin = _pin(name)
        assert len(pin["commit"]) == 40, "the PIN must record the full Spec commit SHA"
        assert blob == pin["blob"], f"{name}.py differs from its pin: re-vendor, never edit"
        commits.add(pin["commit"])
    assert len(commits) == 1, "both files come from one Spec commit"


def test_the_declaration_is_accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    """The brick's table loads, and every workload names a function of the workload file."""
    monkeypatch.syspath_prepend(str(TOOLS))
    tool = importlib.import_module("benchmark_tool")
    config = tool.load_config(ROOT)  # raises BenchmarkError for a bad table
    body = ast.parse((ROOT / config.module).read_text(encoding="utf-8")).body
    functions = {node.name for node in body if isinstance(node, ast.FunctionDef)}
    named = {definition["make"] for definition in config.workloads.values()}
    assert named <= functions, f"not in {config.module}: {sorted(named - functions)}"
