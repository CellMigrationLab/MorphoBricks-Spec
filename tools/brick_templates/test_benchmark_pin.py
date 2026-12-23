"""The vendored benchmark tool is the pinned copy, and this brick's declaration is accepted.

Copy this file to the brick's ``tests/`` unchanged. Regenerate ``tools/benchmark_tool.py`` with
the Spec's ``tools/vendor_benchmark.py``; never edit it by hand (fix the Spec, then re-pin). The
tool's behaviour is tested once, in the Spec (``tools/test_benchmark_tool.py``); this brick's part
is its workload file and its ``[tool.morphobricks.benchmark]`` table in ``pyproject.toml``. Nothing
is timed here. CI may also run ``python spec/tools/vendor_benchmark.py --into . --check``.
"""

from __future__ import annotations

import ast
import hashlib
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "benchmark_tool.py"


def _pin() -> dict[str, str]:
    """Return the ``key = "value"`` lines of ``tools/benchmark_tool.PIN``."""
    text = (ROOT / "tools" / "benchmark_tool.PIN").read_text(encoding="utf-8")
    pairs = (line.split("=", 1) for line in text.splitlines() if "=" in line and line[0] != "#")
    return {key.strip(): value.strip().strip('"') for key, value in pairs}


def test_the_vendored_benchmark_tool_is_the_pinned_copy() -> None:
    """Any changed byte fails; line endings are compared as committed (LF)."""
    data = TOOL.read_bytes().replace(b"\r\n", b"\n")
    blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    pin = _pin()
    assert len(pin["commit"]) == 40, "the PIN must record the full Spec commit SHA"
    assert blob == pin["blob"], "benchmark_tool.py differs from its pin: re-vendor, never edit"


def test_the_declaration_is_accepted() -> None:
    """The brick's table loads, and every workload names a function of the workload file."""
    spec = importlib.util.spec_from_file_location("brick_benchmark_tool", TOOL)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    config = tool.load_config(ROOT)  # raises BenchmarkError for a bad table
    body = ast.parse((ROOT / config.module).read_text(encoding="utf-8")).body
    functions = {node.name for node in body if isinstance(node, ast.FunctionDef)}
    named = {definition["make"] for definition in config.workloads.values()}
    assert named <= functions, f"not in {config.module}: {sorted(named - functions)}"
