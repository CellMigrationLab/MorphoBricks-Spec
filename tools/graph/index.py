"""The function index: every module, class and function of the bricks given, read from GR2's graph.

One row each: ``id`` (``module:name``), ``brick``, ``module``, ``name``, ``kind``, ``at`` (file and line),
``access``, ``summary`` (first line of the docstring, ``""`` when missing), ``more`` (its next words), ``signature``, ``role`` (GR4),
``users`` (how many package scopes use it), ``used_by`` (the first of them) and ``bricks`` (the other bricks among them).

``access`` follows GR1: ``private`` when a part of the path starts with an underscore, ``public`` when the
brick declares it (its package's ``__all__``, or the ``__all__`` of a declared module), else ``undeclared``.

The index is made when it is asked for and never committed: ``docs/gr/FUNCTION-INDEX-2026-12-22.md``.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import public_imports

from . import duplicates, roles, topology
from .build import build, unparsed_name, warn_not_used, warn_unparsed
from .facts import FACTS_VERSION, FactCache, parse
from .trees import WorkTree

VENDORED = ("_brick_settings.py", "_brick_tables.py")
UNITS_VERSION = f"units 2.{FACTS_VERSION}"


def _access(brick: public_imports.Brick, module: str, name: str) -> str:
    parts = [*module.split("."), *(name.split(".") if name != "<module>" else ())]
    if any(public_imports.is_private(p) for p in parts):
        return "private"
    first, package = name.split(".")[0], module.split(".")[0]
    declared = brick.public_api(package) or frozenset()
    if name == "<module>":
        return "public" if module == package or module.partition(".")[2].split(".")[0] in declared else "undeclared"
    inside = public_imports._Resolver._in_declared_module(brick, module, first)
    return "public" if first in declared or inside else "undeclared"


def rows_of(graph, folders: list[Path]) -> list[dict]:
    """The rows of a linked graph; ``folders`` are the bricks' checkouts."""
    bricks = {Path(f).resolve().name: Path(f).resolve() for f in folders}
    homes = {n: public_imports.Brick(n, root, public_imports.find_packages(root)) for n, root in bricks.items()}
    found = roles.roles(graph)
    back = topology.reverse({a: set(b) for a, b in graph.edges.items() if graph.nodes[a].area == "src"})
    out = []
    for node in graph.nodes.values():
        if node.area != "src" or node.kind == "constant" or node.file.rsplit("/", 1)[-1] in VENDORED:
            continue
        module = node.id.rpartition(":")[0]
        users = sorted(back.get(node.id, set()) - {node.id})
        role = found.get(node.id)
        out.append({
            "id": node.id, "brick": node.brick, "module": module, "name": node.qual, "kind": node.kind,
            "at": f"{node.file}:{node.line}", "access": _access(homes[node.brick], module, node.qual),
            "summary": node.doc, "more": node.more, "signature": node.signature,
            "role": "" if role is None else role.near or role.main,
            "users": len(users), "used_by": users[:8],
            "bricks": sorted({graph.nodes[u].brick for u in users} - {node.brick})})
    return out


def _key(trees: list[WorkTree]) -> str:
    """Changes with any file of the bricks and with the code of this package."""
    files = [(tree.name, rel, blob) for tree in trees for rel, blob in tree.files().items()]
    code = [p.read_text(encoding="utf-8") for p in sorted(Path(__file__).parent.glob("*.py"))]
    return hashlib.sha1(json.dumps([sorted(files), code]).encode()).hexdigest()[:16]


def index(folders: list[Path], cache: Path | None = None) -> list[dict]:
    """The rows of the bricks as they are on disk; ``cache`` keeps the facts of each file and the last index.

    Package files that do not parse are named on stderr, also when the last index is used again."""
    trees = [WorkTree(Path(f)) for f in folders]
    kept = cache / "index" / f"{_key(trees)}.json" if cache else None
    if kept and kept.is_file():
        last = json.loads(kept.read_text(encoding="utf-8"))
        warn_unparsed(last["unparsed"])
        return last["rows"]
    graph = build(trees, FactCache(cache) if cache else FactCache())
    rows, unparsed = rows_of(graph, folders), graph.unparsed("src")
    warn_unparsed(unparsed)
    warn_not_used(graph.not_used)
    if kept:
        kept.parent.mkdir(parents=True, exist_ok=True)
        for old in sorted(kept.parent.glob("*.json"), key=lambda p: p.stat().st_mtime)[:-4]:
            old.unlink(missing_ok=True)  # an index is a few megabytes and is made again in seconds
        kept.write_text(json.dumps({"rows": rows, "unparsed": unparsed}), encoding="utf-8")
    return rows


# ------------------------------------------------------------------ near-duplicates


def units(folders: list[Path], cache: Path | None = None) -> list[duplicates.Unit]:
    """Every package function as :mod:`graph.duplicates` compares it, kept in the same cache by blob.

    Files that do not parse are named on stderr, as :func:`index` does."""
    facts, out, unparsed = FactCache(cache) if cache else FactCache(), [], []
    for folder in folders:
        tree = WorkTree(Path(folder))
        files = tree.files()
        packages = {pkg: path.as_posix() for pkg, path in public_imports.find_packages(Path(""), files).items()}
        for rel, blob in files.items():
            top = next((p for p in packages.values() if rel.startswith(p + "/")), None)
            if not rel.endswith(".py") or top is None or rel.rsplit("/", 1)[-1] in VENDORED:
                continue
            base = top.rpartition("/")[0]
            module = rel[len(base) + 1 if base else 0:-3].removesuffix("/__init__").replace("/", ".")
            read = facts.get(blob, module, rel.endswith("/__init__.py"), lambda rel=rel, blob=blob: tree.read(rel, blob),
                             _unit_facts, UNITS_VERSION)
            if "error" in read:
                unparsed.append(unparsed_name(tree.name, rel, read))
            out += [duplicates.Unit(**{**u, "brick": tree.name, "file": rel, "ops": frozenset(u["ops"]),
                                       "formulas": [tuple(f) for f in u["formulas"]]}) for u in read["units"]]
    warn_unparsed(sorted(unparsed))
    return out


def _unit_facts(source: str, module: str, is_package: bool) -> dict:
    try:
        parse(source)
    except (SyntaxError, ValueError) as exc:  # as facts.file_facts, so both routes name the same files
        return {"error": exc.__class__.__name__, "units": []}
    return {"units": [{**vars(u), "ops": sorted(u.ops)} for u in duplicates.units_of(source, "", "", module)]}


def twins(chosen: list[duplicates.Unit], others: list[duplicates.Unit]) -> list[tuple[str, float, str, duplicates.Unit]]:
    """What the functions ``chosen`` look like among ``others``: (how, share, chosen function, the other one)."""
    ids = frozenset(u.id for u in chosen)
    everything = [*chosen, *(u for u in others if u.id not in ids)]
    found: dict[tuple[str, str], tuple[str, float, str, duplicates.Unit]] = {}

    def add(how: str, share: float, a: duplicates.Unit, b: duplicates.Unit) -> None:
        if (a.id in ids) == (b.id in ids):
            return
        mine, other = (a, b) if a.id in ids else (b, a)
        found.setdefault((mine.id, other.id), (how, share, mine.id, other))

    for key, how in (("exact", "same code"), ("loose", "same but for a constant")):
        for unit in chosen:
            for other in everything:
                if unit.size >= 15 and getattr(unit, key) == getattr(other, key):
                    add(how, 1.0, unit, other)
    for share, a, b in duplicates.near_twins(everything, 25, 0.4, only=ids):
        add("similar code", share, a, b)
    for group in duplicates.formula_groups(everything):
        for a, *_ in group:
            for b, *_ in group:
                if a.id in ids:
                    add("same formula", 1.0, a, b)
    for share, a, b in duplicates.operation_twins(everything):
        add("same rare operations", share, a, b)
    return list(found.values())
