"""Structure of the bricks read from GR2's graph and from the syntax trees (standard library only).

What each function answers:

- :func:`import_edges`: which modules import which, at import time or lazily (inside a function);
- :func:`upward`: package imports that go against the brick order (:data:`LAYERS`);
- :func:`cycles`: groups of modules that import each other, with or without the lazy imports;
- :func:`heavy_at_import`: which heavy packages ``import <module>`` loads, and by which path;
- :func:`dependents` and :func:`pagerank`: how much of the package code rests on a function;
- :func:`unreached`: functions nothing refers to, by the graph and by name (dead-code candidates);
- :func:`risk`: how much rests on a function x its complexity x its untested share.

GR2 does not resolve ``obj.method()`` on an object of unknown class, so reach and rank are lower
bounds. Every result is a candidate for a reader, never proof.
"""

from __future__ import annotations

import ast
import re
from collections import Counter, defaultdict
from dataclasses import dataclass

LAYERS = {
    "morphobricks_normalization": 0, "morphobricks_preprocessing": 1, "cellpatcher": 2, "morphocoverage": 2,
    "morphoobjects": 3, "morphorelate": 3, "morphoembed": 3, "fiberfeatures": 3, "morphofeature": 4,
}
"""The pin order of the bricks: a package may import only packages of a lower number."""

HEAVY = frozenset({"torch", "ipywidgets", "pandas", "dask", "zarr", "cellpose", "skimage", "matplotlib", "plotly",
                   "numba", "sklearn", "scipy", "pyarrow", "tifffile", "IPython"})


@dataclass(frozen=True)
class ImportEdge:
    source: str
    target: str
    """A dotted module name, or the top name of an external package."""
    line: int
    lazy: bool
    """Inside a function, or under ``if TYPE_CHECKING``: not run by ``import``."""


def _type_checking(test: ast.AST) -> bool:
    return "TYPE_CHECKING" in ast.dump(test)


def import_edges(modules: dict[str, tuple[str, bool]]) -> list[ImportEdge]:
    """Every import of ``modules`` (dotted name -> (source, is a package ``__init__``))."""
    out: list[ImportEdge] = []

    def known(name: str) -> str:
        """The longest prefix of ``name`` that is a module given, else its top package."""
        parts = name.split(".")
        for size in range(len(parts), 0, -1):
            if ".".join(parts[:size]) in modules:
                return ".".join(parts[:size])
        return parts[0]

    def add(module: str, name: str, line: int, lazy: bool) -> None:
        target = known(name)
        if target != module:
            out.append(ImportEdge(module, target, line, lazy))

    def walk(module: str, package: str, node: ast.AST, lazy: bool) -> None:
        if isinstance(node, ast.Import):
            for alias in node.names:
                add(module, alias.name, node.lineno, lazy)
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parents = package.split(".")
                parents = parents[: len(parents) - node.level + 1]
                base = ".".join([*parents, *([base] if base else [])])
            for alias in node.names:
                add(module, f"{base}.{alias.name}", node.lineno, lazy)
        elif isinstance(node, ast.If) and _type_checking(node.test):
            for child in node.body:
                walk(module, package, child, True)
            for child in node.orelse:
                walk(module, package, child, lazy)
        else:
            inside = lazy or isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))
            for child in ast.iter_child_nodes(node):
                walk(module, package, child, inside)

    for name, (source, is_package) in modules.items():
        walk(name, name if is_package else name.rpartition(".")[0], ast.parse(source), False)
    return out


def upward(edges: list[ImportEdge], layers: dict[str, int] = LAYERS) -> list[ImportEdge]:
    """Imports of another brick that is not lower in ``layers``."""
    out = []
    for edge in edges:
        a, b = edge.source.split(".")[0], edge.target.split(".")[0]
        if a != b and a in layers and b in layers and layers[b] >= layers[a]:
            out.append(edge)
    return out


def _components(graph: dict[str, set[str]]) -> list[list[str]]:
    """Strongly connected components of more than one node (Tarjan, without recursion)."""
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on: set[str] = set()
    out: list[list[str]] = []
    for root in sorted(graph):
        if root in index:
            continue
        work = [(root, iter(sorted(graph[root])))]
        index[root] = low[root] = len(index)
        stack.append(root)
        on.add(root)
        while work:
            node, children = work[-1]
            for child in children:
                if child not in index:
                    index[child] = low[child] = len(index)
                    stack.append(child)
                    on.add(child)
                    work.append((child, iter(sorted(graph.get(child, ())))))
                    break
                if child in on:
                    low[node] = min(low[node], index[child])
            else:
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[node])
                if low[node] == index[node]:
                    found = []
                    while True:
                        top = stack.pop()
                        on.discard(top)
                        found.append(top)
                        if top == node:
                            break
                    if len(found) > 1:
                        out.append(sorted(found))
    return sorted(out, key=lambda c: (-len(c), c))


def cycles(edges: list[ImportEdge], modules: set[str], lazy: bool = False) -> list[list[str]]:
    """Modules that import each other; ``lazy`` also counts the imports inside functions."""
    graph: dict[str, set[str]] = {m: set() for m in modules}
    for edge in edges:
        if edge.target in modules and (lazy or not edge.lazy):
            graph[edge.source].add(edge.target)
    return _components(graph)


def heavy_at_import(edges: list[ImportEdge], modules: set[str], start: str,
                    heavy: frozenset[str] = HEAVY) -> dict[str, list[str]]:
    """Heavy package -> the shortest chain of modules by which ``import start`` loads it.

    Importing ``a.b.c`` also runs ``a`` and ``a.b``: these are followed too.
    """
    direct: dict[str, set[str]] = defaultdict(set)
    for edge in edges:
        if not edge.lazy:
            direct[edge.source].add(edge.target)
    seen, queue, found = {start: [start]}, [start], {}
    while queue:
        module = queue.pop(0)
        nexts = sorted(direct[module])
        parts = module.split(".")
        nexts += [".".join(parts[:size]) for size in range(1, len(parts))]
        for target in nexts:
            chain = [*seen[module], target]
            if target in modules:
                if target not in seen:
                    seen[target] = chain
                    queue.append(target)
            elif target in heavy and target not in found:
                found[target] = chain
    return found


# ------------------------------------------------------------------ the call graph


def src_edges(graph) -> dict[str, set[str]]:
    """GR2's edges between scopes of the packages (tests, tools and notebooks left out)."""
    return {a: {b for b in targets if graph.nodes[b].area == "src"}
            for a, targets in graph.edges.items() if graph.nodes[a].area == "src"}


def reached(edges: dict[str, set[str]], starts: list[str]) -> set[str]:
    """``starts`` and every scope they reach, directly or through others."""
    seen, stack = set(starts), list(starts)
    while stack:
        for target in edges.get(stack.pop(), ()):
            if target not in seen:
                seen.add(target)
                stack.append(target)
    return seen


def dependents(edges: dict[str, set[str]], node: str) -> int:
    """How many scopes reach ``node`` directly or through others."""
    return len(reached(edges if isinstance(edges, _Reversed) else reverse(edges), [node])) - 1


class _Reversed(dict):
    """Callers by callee (:func:`reverse`)."""


def reverse(edges: dict[str, set[str]]) -> dict[str, set[str]]:
    back = _Reversed()
    for source, targets in edges.items():
        for target in targets:
            back.setdefault(target, set()).add(source)
    return back


def pagerank(edges: dict[str, set[str]], rounds: int = 40, damping: float = 0.85) -> dict[str, float]:
    """The PageRank of every scope: high when much-used code uses it. Sums to 1."""
    nodes = sorted(set(edges) | {t for targets in edges.values() for t in targets})
    if not nodes:
        return {}
    rank = dict.fromkeys(nodes, 1 / len(nodes))
    for _ in range(rounds):
        loose = sum(rank[n] for n in nodes if not edges.get(n))
        fresh = dict.fromkeys(nodes, (1 - damping + damping * loose) / len(nodes))
        for source, targets in edges.items():
            for target in targets:
                fresh[target] += damping * rank[source] / len(targets)
        rank = fresh
    return rank


def unreached(graph, texts: dict[str, str]) -> list[str]:
    """Package functions that no scope refers to and whose name appears nowhere else in ``texts``.

    ``texts`` is every file of the bricks (path -> text). The second condition removes the methods
    GR2 cannot resolve, names given as strings, and ``__all__`` entries.
    """
    back = graph.callers()
    words = Counter(w for text in texts.values() for w in re.findall(r"[A-Za-z_]\w*", text))
    out = []
    for node in graph.nodes.values():
        name = node.qual.rsplit(".", 1)[-1]
        if (node.area == "src" and node.kind in ("function", "method") and not name.startswith("__")
                and not back.get(node.id) and words[name] <= 1):
            out.append(node.id)
    return sorted(out)


@dataclass(frozen=True)
class Risk:
    id: str
    dependents: int
    complexity: int
    untested: float
    score: float


def coverage_of(report: dict) -> dict[tuple[str, str], float]:
    """(file, function) -> untested share of its statements, from a coverage.py JSON report."""
    out = {}
    for file, entry in report.get("files", {}).items():
        file = file[file.find("src/"):] if "src/" in file else file
        for name, function in entry.get("functions", {}).items():
            if name:
                out[file, name] = 1 - function["summary"]["percent_covered"] / 100
    return out


def complexity_of(findings: list[dict]) -> dict[tuple[str, str], int]:
    """(file, bare function name) -> complexity, from ``ruff --select C901 --output-format json``."""
    out: dict[tuple[str, str], int] = {}
    for finding in findings:
        match = re.match(r"`(.+?)` is too complex \((\d+)", finding.get("message", ""))
        file = finding["filename"]
        if match and "src/" in file:
            key = file[file.find("src/"):], match[1]
            out[key] = max(int(match[2]), out.get(key, 0))
    return out


def stubs(source: str) -> set[int]:
    """The first lines of the functions that only raise ``NotImplementedError``: no test can cover them."""
    out = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and isinstance(node.body[-1], ast.Raise):
            if len(node.body) <= 2 and "NotImplementedError" in ast.dump(node.body[-1]):
                out.add(node.lineno)
    return out


def risk(graph, edges: dict[str, set[str]], untested: dict[str, dict], complexity: dict[str, dict],
         left_out: frozenset[tuple[str, str, int]] = frozenset()) -> list[Risk]:
    """Functions by ``dependents x complexity x untested share``; bricks without a report are left out.

    A function ruff did not report (complexity at or below its threshold) counts as 1. ``left_out``
    holds the (brick, file, line) of the functions not to rank (:func:`stubs`).
    """
    back, out = reverse(edges), []
    for node in graph.nodes.values():
        if node.area != "src" or node.kind not in ("function", "method") or node.brick not in untested:
            continue
        if (node.brick, node.file, node.line) in left_out:
            continue
        share = untested[node.brick].get((node.file, node.qual))
        if not share:
            continue
        reach = dependents(back, node.id)
        hard = complexity.get(node.brick, {}).get((node.file, node.qual.rsplit(".", 1)[-1]), 1)
        out.append(Risk(node.id, reach, hard, round(share, 3), round(reach * hard * share, 1)))
    return sorted(out, key=lambda r: (-r.score, r.id))
