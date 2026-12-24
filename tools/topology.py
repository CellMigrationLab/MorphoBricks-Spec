"""Topology of the bricks: code written twice, import structure, and what is risky to change.

Standard library only; it reads checkouts and never imports or runs a brick. Everything it prints is
a list of candidates for a reader (``docs/gr/TOPOLOGY-2026-12-21.md`` is one such reading).

Commands::

    # functions, formulas and constants written more than once
    python tools/topology.py duplicates BRICK_DIR [BRICK_DIR ...] [--across] [--json F]

    # functions written again in another brick, against each brick's own list (ADR 0018, check 4; once per batch)
    python tools/topology.py copies BRICK_DIR BRICK_DIR [...] [--counts] [--json F]
        [--start-list BRICK_DIR --reason TEXT | --lower-list BRICK_DIR]

    # imports against the brick order, import cycles, heavy packages loaded by `import <brick>`
    python tools/topology.py imports BRICK_DIR [BRICK_DIR ...] [--json F]

    # most depended-on functions, functions nothing refers to, and risk (with --reports)
    python tools/topology.py risk BRICK_DIR [BRICK_DIR ...] [--reports FOLDER] [--cache FOLDER] [--json F]

    # GR4: what each function and module does, modules that mix maths and files, calculations with two routes
    python tools/topology.py roles BRICK_DIR [BRICK_DIR ...] [--dynamic] [--cache FOLDER] [--counts] [--json F]

``roles`` and ``copies`` name functions of every brick given: keep the output of a private brick out of a public
place, or use ``--counts``, which names none.
``--reports`` is a folder ``<brick>/<commit>/{coverage,complexity}.json`` (coverage.py and ruff C901).
Report-only: exit 0, or 2 on unusable input. Not a gate (GR5 is owner-merged).
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from graph import copies, duplicates, roles, topology  # noqa: E402
from graph.build import build, warn_not_used, warn_unparsed  # noqa: E402
from graph.facts import FactCache  # noqa: E402
from graph.trees import WorkTree  # noqa: E402

VENDORED = ("_brick_settings.py", "_brick_tables.py")
"""Byte-exact copies of Spec files, checked by a pin test in each brick: duplicates by design."""


def package_files(folder: str) -> list[tuple[str, str, str, bool]]:
    """(relative path, source, dotted module, is ``__init__``) of the package files of a brick."""
    root, out = Path(folder), []
    if not (root / "src").is_dir():
        raise SystemExit(f"{folder}: no src folder")
    for path in sorted((root / "src").rglob("*.py")):
        parts = path.relative_to(root / "src").with_suffix("").parts
        package = parts[-1] == "__init__"
        out.append((path.relative_to(root).as_posix(), path.read_text(encoding="utf-8"),
                    ".".join(parts[:-1] if package else parts), package))
    return out


def _place(unit) -> str:
    return f"{unit.brick}/{unit.file}:{unit.line} {unit.qual}"


def _own_files(folders: list[str]):
    """(brick, relative path, source, module) of every package file that is not a vendored copy."""
    for folder in folders:
        brick = Path(folder).resolve().name
        for rel, source, module, _ in package_files(folder):
            if rel.rsplit("/", 1)[-1] not in VENDORED:
                yield brick, rel, source, module


def cmd_duplicates(args) -> dict:
    units, constants = [], []
    for brick, rel, source, module in _own_files(args.bricks):
        units += duplicates.units_of(source, brick, rel, module)
        constants += duplicates.numeric_constants(source, brick, rel)

    def kept(group) -> bool:
        return not args.across or len({u.brick for u in group}) > 1

    exact = [g for g in duplicates.twin_groups(units, "exact", args.minimum) if kept(g)]
    loose = [g for g in duplicates.twin_groups(units, "loose", args.minimum) if kept(g)]
    near = [(s, a, b) for s, a, b in duplicates.near_twins(units, 60, args.share) if kept((a, b))]
    formulas = [g for g in duplicates.formula_groups(units) if kept([u for u, *_ in g])]
    by_name: dict = {}
    for constant in constants:
        by_name.setdefault(constant.name.strip("_"), []).append(constant)
    drift = {n: g for n, g in by_name.items() if len({c.brick for c in g}) > 1}
    return {
        "not found": "a copy written with another shape and other names: an empty list does not mean there is none",
        "functions read": len(units),
        "exact twins": [[_place(u) for u in g] for g in exact],
        "twins but for a constant": [[_place(u) for u in g] for g in loose],
        "near twins": [[round(s, 2), _place(a), _place(b)] for s, a, b in near],
        "same formula": [[f"{u.brick}/{u.file}:{line} {text}" for u, line, _, text in g] for g in formulas],
        "constants of one name in several bricks": {
            n: [f"{c.brick}/{c.file}:{c.line} = {c.value}" for c in g] for n, g in sorted(drift.items())},
    }


def cmd_copies(args) -> dict:
    """ADR 0018 check 4: the functions written again in another brick, against each brick's list."""
    roots = {Path(folder).resolve().name: Path(folder) for folder in args.bricks}
    if len(roots) < 2 or len(roots) < len(args.bricks):
        raise SystemExit("copies: give two bricks or more, each once")
    units, packages = [], set()
    for brick, rel, source, module in _own_files(args.bricks):
        units += duplicates.units_of(source, brick, rel, module)
        packages.add(module.split(".")[0])
    missing = sorted(set(topology.LAYERS) - packages)
    found = copies.families(units)
    held = {brick: copies.copies_of(found, brick) for brick in roots}
    changed = ""
    if args.start_list or args.lower_list:
        brick = Path(args.start_list or args.lower_list).resolve().name
        if brick not in roots:
            raise SystemExit(f"copies: {brick} is not one of the bricks given")
        if missing:
            raise SystemExit(f"copies: a list is written with every brick at hand; missing: {', '.join(missing)}")
        if args.start_list:
            changed = f"{brick}: list started with {copies.start(roots[brick], held[brick], args.reason or '')} entries"
        else:
            changed = f"{brick}: {copies.lower(roots[brick], held[brick])} entries dropped"
    lists = {brick: copies.read_list(root) for brick, root in roots.items()}
    new = {(b, k) for b, keys in held.items() for k in keys if k not in (lists[b] or {})}
    # without every brick at hand, an entry may be a copy of a brick that was not read
    gone = {} if missing else {b: sorted(set(lists[b] or {}) - set(held[b])) for b in roots}
    counts = {b: {"copies": len(held[b]), "not listed": sum(x == b for x, _ in new),
                  "to drop": None if missing else len(gone[b]), "has a list": lists[b] is not None} for b in roots}
    result = {"counts": counts, "families": len(found), "bricks not read": missing}
    if changed:
        result["list"] = changed
    if args.counts:
        return result
    return result | {
        "not listed": [[f"{_place(u)}{' (copy)' if (u.brick, copies.key(u)) in new else ''}" for u in f.members]
                       for f in found if any((u.brick, copies.key(u)) in new for u in f.copies)],
        "listed": sum(all((u.brick, copies.key(u)) not in new for u in f.copies) for f in found),
        "to drop": {b: keys for b, keys in gone.items() if keys}}


def copies_text(result: dict) -> str:
    """The report of ``copies`` as Markdown."""
    out = [f"{result['families']} functions are written in more than one brick.", "",
           "| Brick | Copies it holds | Not in its list | To drop from its list |", "|---|---:|---:|---:|"]
    for brick, row in sorted(result["counts"].items()):
        out.append(f"| {brick} | {row['copies']} | {row['not listed']}{'' if row['has a list'] else ' (no list yet)'} "
                   f"| {'?' if row['to drop'] is None else row['to drop']} |")
    if result["bricks not read"]:
        out += ["", f"Not read: {', '.join(result['bricks not read'])}; copies shared with them are not seen."]
    if result.get("list"):
        out += ["", result["list"]]
    if result.get("not listed"):
        out += ["", "**Not listed.** Use the function that is not marked as a copy; when all are, move one to its "
                    "home: the Spec, preprocessing or normalization:", ""]
        out += [f"- {'; '.join(f'`{place}`' for place in family)}" for family in result["not listed"]]
    if result.get("to drop"):
        out += ["", "**No longer a copy** (removed, or changed so much that the two now differ: look, then drop with "
                    "`--lower-list`):", ""]
        out += [f"- {brick}: `{k}`" for brick, keys in sorted(result["to drop"].items()) for k in keys]
    return "\n".join(out) + "\n"


def cmd_imports(args) -> dict:
    modules = {module: (source, package) for folder in args.bricks
               for _, source, module, package in package_files(folder)}
    edges, names = topology.import_edges(modules), set(modules)
    tops = sorted({m.split(".")[0] for m in modules})
    return {
        "against the brick order": [f"{e.source}:{e.line} -> {e.target}{' (lazy)' if e.lazy else ''}"
                                    for e in topology.upward(edges)],
        "cycles at import time": topology.cycles(edges, names),
        "cycles with lazy imports": topology.cycles(edges, names, lazy=True),
        "heavy packages loaded by import": {
            top: {p: " -> ".join(c) for p, c in sorted(topology.heavy_at_import(edges, names, top).items())}
            for top in tops},
    }


def read_reports(folder: str | None, bricks: list[str]) -> tuple[dict, dict, dict]:
    untested, complexity, commits = {}, {}, {}
    for brick in bricks if folder else ():
        found = sorted((p for p in (Path(folder) / brick).glob("*/coverage.json")), key=lambda p: p.stat().st_mtime)
        if found:
            commits[brick] = found[-1].parent.name
            untested[brick] = topology.coverage_of(json.loads(found[-1].read_text(encoding="utf-8")))
            hard = found[-1].with_name("complexity.json")
            complexity[brick] = topology.complexity_of(
                json.loads(hard.read_text(encoding="utf-8"))) if hard.exists() else {}
    return untested, complexity, commits


def cmd_risk(args) -> dict:
    trees = [WorkTree(Path(folder)) for folder in args.bricks]
    graph = build(trees, FactCache(Path(args.cache)) if args.cache else FactCache())
    warn_unparsed(graph.unparsed())
    warn_not_used(graph.not_used)
    edges = topology.src_edges(graph)
    back, rank = topology.reverse(edges), topology.pagerank(edges)
    functions = {n.id for n in graph.nodes.values() if n.kind in ("function", "method", "class")}
    texts = {}
    for tree in trees:
        for rel in tree.files():
            if rel.endswith((".py", ".ipynb", ".toml", ".cfg", ".json", ".md")):
                texts[f"{tree.name}/{rel}"] = tree.read(rel).decode("utf-8", "replace")
    untested, complexity, commits = read_reports(args.reports, graph.bricks)
    stubs = frozenset((tree.name, rel, line) for tree, folder in zip(trees, args.bricks)
                      for rel, source, _, _ in package_files(folder) for line in topology.stubs(source))
    top = sorted((n for n in rank if n in functions), key=lambda n: (-rank[n], n))[: args.top]
    return {
        "most depended on": [{"scope": n, "at": f"{graph.nodes[n].file}:{graph.nodes[n].line}",
                              "dependents": topology.dependents(back, n), "pagerank": round(rank[n], 5)}
                             for n in top],
        "nothing refers to": [f"{graph.nodes[n].file}:{graph.nodes[n].line} {n}"
                              for n in topology.unreached(graph, texts)],
        "reports read": commits,
        "risk": [vars(r) | {"at": f"{graph.nodes[r.id].file}:{graph.nodes[r.id].line}"}
                 for r in topology.risk(graph, edges, untested, complexity, stubs)[: args.top]],
    }


def _projects(folders: list[str]) -> dict[str, str]:
    """Brick name -> the text of its ``pyproject.toml`` (empty when it has none)."""
    paths = {Path(folder).resolve().name: Path(folder) / "pyproject.toml" for folder in folders}
    return {brick: path.read_text(encoding="utf-8") if path.is_file() else "" for brick, path in paths.items()}


def cmd_roles(args) -> dict:
    graph = build([WorkTree(Path(folder)) for folder in args.bricks],
                  FactCache(Path(args.cache)) if args.cache else FactCache(), dynamic=args.dynamic)
    warn_unparsed(graph.unparsed())
    warn_not_used(graph.not_used)
    projects, layers = _projects(args.bricks), {}
    for text in projects.values():
        rules = tomllib.loads(text).get("tool", {}).get("morphobricks", {}).get("code-rules", {})
        layers.update(rules.get("layers", {}))
    found = {i: r for i, r in roles.roles(graph).items()
             if graph.nodes[i].file.rsplit("/", 1)[-1] not in VENDORED}
    modules = roles.modules(graph, found, layers)
    several = roles.several_routes(graph, found, roles.entries(graph, projects))
    counts = {}
    for brick in graph.bricks:
        ids = [i for i in found if graph.nodes[i].brick == brick]
        own = [m for m in modules if m.brick == brick]
        counts[brick] = {
            "functions": len(ids), **{r: sum(found[i].main == r for i in ids) for r in roles.ROLES},
            "maths": sum(found[i].maths for i in ids), "touch files": sum(found[i].files for i in ids),
            "do both": sum(len(m.both) for m in own), "modules": len(own),
            "modules that mix": sum(m.mixes for m in own),
            "declared pure, touch files": sum(m.layer == "pure" and bool(m.files) for m in own),
            "calculations with several routes": sum(graph.nodes[r["id"]].brick == brick for r in several)}
    if args.counts:
        return {"counts": counts}
    return {
        "counts": counts,
        "modules that mix": [{"module": m.module, "layer": m.layer, "maths": m.maths, "files": m.files, "both": m.both}
                             for m in modules if m.mixes],
        "declared pure, touch files": {m.module: m.files for m in modules if m.layer == "pure" and m.files},
        "calculations with several routes": several,
        "functions": {i: {"role": r.main, **({"between": r.near} if r.near else {}), "maths": r.maths,
                          "files": r.files, "evidence": r.evidence} for i, r in sorted(found.items())},
        "modules": {m.module: {"layer": m.layer, **m.counts} for m in modules},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, run in (("duplicates", cmd_duplicates), ("copies", cmd_copies), ("imports", cmd_imports), ("risk", cmd_risk),
                      ("roles", cmd_roles)):
        sub = commands.add_parser(name)
        sub.add_argument("bricks", nargs="+")
        sub.add_argument("--json")
        sub.set_defaults(run=run)
        if name == "duplicates":
            sub.add_argument("--across", action="store_true", help="only groups that span bricks")
            sub.add_argument("--minimum", type=int, default=25, help="smallest function, in syntax tokens")
            sub.add_argument("--share", type=float, default=0.6, help="least shared part of a near twin")
        if name == "copies":
            sub.add_argument("--counts", action="store_true", help="numbers per brick only: names no function")
            write = sub.add_mutually_exclusive_group()
            write.add_argument("--start-list", metavar="BRICK_DIR", help=f"write this brick's first {copies.LIST}")
            write.add_argument("--lower-list", metavar="BRICK_DIR", help="drop its entries that are no longer copies")
            sub.add_argument("--reason", help="why the entries of --start-list stay")
        if name == "roles":
            sub.add_argument("--dynamic", action="store_true", help="add GR3's edges (slower, sees more routes)")
            sub.add_argument("--cache")
            sub.add_argument("--counts", action="store_true", help="numbers per brick only: names no function")
        if name == "risk":
            sub.add_argument("--reports")
            sub.add_argument("--cache")
            sub.add_argument("--top", type=int, default=40)
    args = parser.parse_args(argv)
    try:
        result = args.run(args)
    except copies.ListError as exc:
        print(exc, file=sys.stderr)
        return 2
    except SystemExit as exc:
        if args.run is not cmd_copies or not isinstance(exc.code, str):
            raise
        print(exc.code, file=sys.stderr)
        return 2
    if args.run is cmd_copies and not args.json:
        sys.stdout.write(copies_text(result))
        return 0
    text = json.dumps(result, indent=1, ensure_ascii=False) + "\n"
    if args.json:
        Path(args.json).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
