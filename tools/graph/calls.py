"""Real calls between functions, recorded while a brick's tests ran, as pairs of the graph's scopes.

``tools/record_calls.py`` runs the tests; ``call_recorder/sitecustomize.py`` writes what it saw by file and name.
This module turns that into the graph's ids (:func:`pairs`) and reads a record back (:func:`load`).
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

from public_imports import find_packages  # GR1 finds the packages of a checkout the same way

from .build import _module_name

SCHEMA = 1
FOLDED = re.compile(r"\.?<(?!module>)[^>]*>")
"""``f.<locals>.g`` is the scope ``f.g``; a lambda or a generator expression belongs to the scope it is in."""


def scope_name(qualname: str) -> str:
    return FOLDED.sub("", qualname).strip(".") or "<module>"


def _module_of(root: Path, packages: dict[str, str]):
    """file -> the graph's module id: in the brick, or in a brick installed beside it; None elsewhere."""
    def find(file: str) -> str | None:
        if "/site-packages/" in file:
            rel = file.rpartition("/site-packages/")[2]
            package = rel.partition("/")[0]
            return _module_name(rel, {package: package})[0]
        rel = Path(file).relative_to(root).as_posix()
        return _module_name(rel, packages)[0] or f"{root.name}/{rel}"

    return find


def pairs(folder: Path, root: Path) -> dict[str, dict[str, str]]:
    """caller -> callee -> ``direct``, or ``through`` when Python code from outside the
    bricks always stood between them."""
    packages = {name: path.relative_to(root).as_posix() for name, path in find_packages(root).items()}
    module_of = _module_of(root, packages)
    modules: dict[str, str | None] = {}
    found: dict[str, dict[str, str]] = defaultdict(dict)
    for path in sorted(folder.glob("*.tsv")):
        for row in path.read_text(encoding="utf-8", errors="replace").splitlines():
            parts = row.split("\t")
            if len(parts) != 6 or parts[0] != "C":
                continue  # a line another process cut short
            _, direct, *ends = parts
            for file in (ends[0], ends[2]):
                if file not in modules:
                    modules[file] = module_of(file)
            caller, callee = modules[ends[0]], modules[ends[2]]
            if caller and callee:
                src, dst = f"{caller}:{scope_name(ends[1])}", f"{callee}:{scope_name(ends[3])}"
                if src != dst and (direct == "1" or dst not in found[src]):
                    found[src][dst] = "direct" if direct == "1" else "through"
    return {src: dict(sorted(to.items())) for src, to in sorted(found.items()) if to}


def load(paths) -> dict[str, dict[str, str]]:
    """The calls of several records together."""
    out: dict[str, dict[str, str]] = defaultdict(dict)
    for path in paths:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            if data["schema"] != SCHEMA:
                raise ValueError(f"schema {data['schema']}, not {SCHEMA}")
            for src, to in data["calls"].items():
                for dst, how in to.items():
                    if out[src].get(dst) != "direct":
                        out[src][dst] = how
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            raise SystemExit(f"{path}: not a record of calls ({exc.__class__.__name__}: {exc})") from exc
    return dict(out)
