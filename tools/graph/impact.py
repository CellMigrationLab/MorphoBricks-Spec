"""Change impact: which scopes a change touches, which scopes read them, and which outputs they write.

A change is read from two graphs of the same brick (base and head): a scope whose hash differs
(docstrings and formatting do not count), a scope added or removed, a module constant whose value
changed (constants are scopes), and a data file of the package (``defaults.toml``, a lookup
table) whose bytes changed, which touches every scope that names the file. The impact is every
scope that reaches a changed one along the graph's edges, followed backwards (its callers, their
callers...), with its distance; an output is affected when one of its producers is.
"""

from __future__ import annotations

import re
from collections import Counter, deque
from pathlib import PurePosixPath

from .build import Graph
from .dynamic_edges import GROUP_KIND, PREFIX, STANDARD_NAMES

FOLLOW = ("call", "load", "init")
"""The static kinds followed; the edges ``--dynamic`` added (``dynamic:<kind>``) are always followed."""
AREAS = ("src", "tests", "tools", "notebooks", "docs", "scripts", "benchmarks", "examples", "other")
COMMON_REFERENCES = 20
"""A name left unresolved more often than this says little about any one function."""


def _followed(kind: str, follow=FOLLOW) -> bool:
    return kind in follow or kind.startswith(PREFIX)


def changed_scopes(base: Graph, head: Graph, brick: str, areas=("src",)) -> dict[str, str]:
    """Scope id -> why it counts as changed (``modified``, ``added``, ``removed``, ``data file X``).

    Constants of documentation modules (``Graph.is_doc``: glossaries, catalogues) are left out: they
    describe outputs, they do not compute them. ``areas`` (``--areas``) says which folders' scopes count:
    the package by default; with ``tests``, ``tools`` or ``notebooks`` a change there is a change too.
    """
    def counts(node) -> bool:
        # an entry-point group belongs to no brick; only the changed brick's declarations can differ
        return node.brick == brick and node.area in areas or node.kind == GROUP_KIND and "src" in areas

    out: dict[str, str] = {}
    for nid, node in head.nodes.items():
        if not counts(node) or head.is_doc(nid):
            continue
        old = base.nodes.get(nid)
        if old is None:
            out[nid] = "added"
        elif old.hash != node.hash:
            out[nid] = "modified"
    for nid, node in base.nodes.items():
        if counts(node) and nid not in head.nodes and not base.is_doc(nid):
            out[nid] = "removed"
    old_data = base.data_files.get(brick, {})
    new_data = head.data_files.get(brick, {})
    packages = {n.file.split("/")[0] for n in head.nodes.values() if n.brick == brick and n.area == "src"}
    for rel in sorted(set(old_data) | set(new_data)):
        if old_data.get(rel) == new_data.get(rel) or rel.split("/")[0] not in packages | {"src", *areas}:
            continue
        name = PurePosixPath(rel).name
        for nid, node in head.nodes.items():
            if node.brick == brick and node.area in areas and not head.is_doc(nid) and any(
                    f == name or f.endswith("/" + name) for f in node.files + node.strings):
                out.setdefault(nid, f"data file {rel}")
    return out


def lost_callers(base: Graph, head: Graph, brick: str) -> dict[str, list[str]]:
    """Module-level functions of ``brick``'s package that lost their last caller -> who used them at ``base``.

    A caller is any scope outside ``tests`` other than the function itself, in every brick of the graph. Only
    functions present in both graphs under the same module and name count; methods are left out, because a call on
    an object is where the graph is weakest (ADR 0018, check 3).
    """
    def used_by(graph: Graph, callers: dict, nid: str) -> list[str]:
        return sorted(c for c in callers.get(nid, ()) if c != nid and graph.nodes[c].area != "tests")

    before, after = base.callers(), head.callers()
    out = {}
    for nid, node in sorted(head.nodes.items()):
        if (node.brick == brick and node.area == "src" and node.kind == "function" and "." not in node.qual
                and nid in base.nodes and not used_by(head, after, nid)):
            users = used_by(base, before, nid)
            if users:
                out[nid] = users
    return out


def affected(graph: Graph, seeds, max_depth: int | None = None, follow=FOLLOW,
             steps: dict[str, tuple[str, str]] | None = None) -> dict[str, int]:
    """Scope id -> distance from the nearest changed scope (0 for the changed ones).

    ``steps``, when given, receives for each scope reached the scope it reaches a change through, and the
    kind of that edge."""
    callers = graph.callers()
    dist: dict[str, int] = {}
    queue: deque[str] = deque()
    for nid in seeds:
        if nid in graph.nodes:
            dist[nid] = 0
            queue.append(nid)
    while queue:
        nid = queue.popleft()
        if max_depth is not None and dist[nid] >= max_depth:
            continue
        for caller, kind in callers.get(nid, {}).items():
            if caller not in dist and _followed(kind, follow):
                dist[caller] = dist[nid] + 1
                if steps is not None:
                    steps[caller] = (nid, kind)
                queue.append(caller)
    return dist


def blind_spots(graph: Graph, changed, dist: dict[str, int]) -> dict:
    """What the graph could not follow and might extend an impact: the unresolved references, in scopes
    the impact did not reach, whose name is that of a changed or affected function or method; the names
    computed at run time (counted with ``--dynamic`` only, else None); the keys that affected scopes write under a
    name made at run time; the files that do not parse and the folders left out."""
    names: dict[str, str] = {}
    for nid in dist:
        node = graph.nodes[nid]
        if node.kind in ("function", "method"):
            name = node.qual.rpartition(".")[2]
            if nid in changed or name not in names:
                names[name] = "changed" if nid in changed else "affected"
    found: dict[str, dict] = {}
    for src, left in graph.left.items():
        for name, n in left.items():
            if name in names and src not in dist:
                entry = found.setdefault(name, {"matches": names[name], "references": 0, "scopes": []})
                entry["references"] += n
                entry["scopes"].append(src)
    computed = Counter()
    for stats in graph.dynamic_stats.values():
        computed.update({k: v for k, v in stats.items() if k.startswith("computed")})
    for name, entry in found.items():
        entry["common"] = name in STANDARD_NAMES or entry["references"] > COMMON_REFERENCES
    order = sorted(found.items(), key=lambda kv: (kv[1]["common"], kv[1]["matches"] != "changed", kv[1]["references"], kv[0]))
    return {"unresolved": {name: {**entry, "scopes": sorted(entry["scopes"])} for name, entry in order},
            "computed_names": dict(sorted(computed.items())) if graph.with_dynamic else None,
            "output_names_made_at_run_time": {n: graph.nodes[n].unnamed for n in sorted(dist)
                                              if graph.nodes[n].area == "src" and graph.nodes[n].unnamed},
            "files_not_parsed": graph.unparsed(), "folders_not_read": graph.not_used}


def affected_outputs(graph: Graph, dist: dict[str, int], outputs: dict | None = None) -> dict[str, dict]:
    """``kind:name`` -> {distance, producers reached}, for every output a reached scope writes."""
    outputs = outputs if outputs is not None else graph.outputs()
    out: dict[str, dict] = {}
    for key, entry in outputs.items():
        hit = {p: dist[p] for p in entry["producers"] if p in dist}
        if hit:
            out[key] = {"distance": min(hit.values()), "brick": ", ".join(sorted({p.brick for p in
                                                                             (graph.nodes[h] for h in hit)})),
                        "producers": dict(sorted(hit.items(), key=lambda kv: (kv[1], kv[0])))}
    return out


def writers(graph: Graph, outputs: dict) -> dict[str, list[str]]:
    """``kind:name`` -> the scopes that write it. The definition register names a feature, it writes nothing."""
    found = {k: sorted(p for p in v["producers"] if not graph.is_register(p)) for k, v in outputs.items()}
    return {k: scopes for k, scopes in found.items() if scopes}


def possible_names(gone, outputs) -> dict[str, list[str]]:
    """An output no literal names any more -> the patterns of the same kind that could still make its name."""
    patterns = [(k, re.compile(".*".join(map(re.escape, k.split("{}"))))) for k in outputs if "{}" in k]
    found = {key: sorted(k for k, rx in patterns if rx.fullmatch(key)) for key in gone}
    return {key: names for key, names in found.items() if names}


def guesses_across(graph: Graph, steps: dict[str, tuple[str, str]]) -> dict[str, str]:
    """The scopes an impact reached from another brick by a method's name alone -> the scope they were reached from."""
    return {n: to for n, (to, _) in sorted(steps.items()) if graph.nodes[n].brick != graph.nodes[to].brick
            and (edge := graph.dynamic.get(n, {}).get(to)) is not None and edge.confidence == "low"}


def producers_closure(graph: Graph, producers, max_depth: int | None = None) -> dict[str, int]:
    """The scopes an output's producers reach (their callees...): where a change can come from."""
    dist: dict[str, int] = {}
    queue: deque[str] = deque()
    for nid in producers:
        if nid in graph.nodes:
            dist[nid] = 0
            queue.append(nid)
    while queue:
        nid = queue.popleft()
        if max_depth is not None and dist[nid] >= max_depth:
            continue
        for callee, kind in graph.edges.get(nid, {}).items():
            if callee not in dist and _followed(kind):
                dist[callee] = dist[nid] + 1
                queue.append(callee)
    return dist
