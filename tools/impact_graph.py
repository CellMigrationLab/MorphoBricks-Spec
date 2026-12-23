"""GR2: the call graph of the bricks, the outputs each function writes, and what a change affects.

Standard library only; it reads checkouts and git history and never imports or runs a brick.
Facts are cached per file by git blob id. With ``--cache FOLDER`` the cache is kept on disk, so a
second run, or a run on a nearby revision, re-reads only the files that changed; without it nothing
is written outside the reports asked for. Reading a revision of a blob-less clone fetches its
missing blobs into that brick's own ``.git`` (as git's lazy fetch would; no ref or file changes).

Commands::

    # graph sizes, cross-brick edges and outputs of the bricks given (working trees, or --rev)
    python tools/impact_graph.py graph BRICK_DIR [BRICK_DIR ...] [--markdown F] [--json F] [--full-json F]

    # what a change (BASE..HEAD of one brick) affects, in that brick and in the other bricks given
    python tools/impact_graph.py impact BRICK_DIR --base REV [--head REV] [--with BRICK_DIR ...] [--depth N]

    # functions that BASE..HEAD of one brick leaves without a caller (a warning, ADR 0018 check 3)
    python tools/impact_graph.py callers BRICK_DIR --base REV [--head REV] [--with BRICK_DIR ...]

    # validation on merged pull requests that recorded a changed output
    python tools/impact_graph.py validate BRICK_DIR [...] [--branch origin/main] [--per-brick N] [--prs BRICK:PR,...]
        [--markdown F] [--json F]

``--dynamic`` (any command) adds GR3's edges: methods of objects whose class is inferred, overrides,
registries, entry points, fixtures... Every edge says what it is: ``call``, ``load`` and ``init`` are
static, ``dynamic:<kind>`` is not (``graph/dynamic_edges.py``, ``docs/gr/GR3-DYNAMIC-EDGES-2026-12-21.md``).
``--calls FILE...`` adds the calls a brick's tests really made (``tools/record_calls.py``).
``impact --areas src,tests,tools,notebooks`` counts changes outside the package too.

Report-only (exit 0, or 2 on unusable input). Not a gate: ``callers`` warns, and nothing here blocks (ADR 0018).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from graph import history, report  # noqa: E402
from graph import build as build_mod  # noqa: E402
from graph.build import build  # noqa: E402
from graph.calls import place, read  # noqa: E402
from graph.facts import FactCache  # noqa: E402
from graph.impact import (AREAS, affected, affected_outputs, blind_spots, changed_scopes, guesses_across,  # noqa: E402
                          lost_callers, possible_names, writers)
from graph.trees import GitTree, WorkTree, merge_base  # noqa: E402


def _cache(arg: str | None) -> FactCache:
    """On disk only when ``--cache`` names a folder; otherwise in memory (nothing is written)."""
    return FactCache(Path(arg)) if arg else FactCache()


def _records(args) -> list[dict]:
    if args.calls and not args.dynamic and args.func is not cmd_callers:
        raise SystemExit("--calls adds edges of --dynamic: give both")
    return [read(path) for path in args.calls or ()]


def _doc_modules(arg: str):
    return re.compile(arg) if arg else None


def _trees(dirs: list[str], rev: str | None):
    out = []
    for d in dirs:
        path = Path(d)
        if not path.is_dir():
            raise SystemExit(f"{d}: not a folder")
        out.append(GitTree(path, rev) if rev else WorkTree(path))
    return out


def _write(path: str | None, text: str) -> None:
    if path:
        Path(path).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)


def cmd_graph(args) -> int:
    cache = _cache(args.cache)
    graph = build(_trees(args.bricks, args.rev), cache, _doc_modules(args.doc_modules), args.dynamic,
                  _records(args))
    build_mod.warn_unparsed(graph.unparsed())
    build_mod.warn_not_used(graph.not_used)
    if args.markdown or not args.json:
        _write(args.markdown, report.graph_markdown(graph))
    if args.json:
        data = {"summary": graph.summary(), **({"dynamic": graph.dynamic_summary()} if args.dynamic else {}),
                "cross_brick_edges": sum(1 for s, d in graph.edges.items() for t in d
                                         if graph.nodes[s].brick != graph.nodes[t].brick),
                "outputs": {k: {"bricks": sorted(v["bricks"]), "producers": sorted(v["producers"])}
                            for k, v in sorted(graph.outputs().items())}}
        Path(args.json).write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    if args.full_json:
        Path(args.full_json).write_text(json.dumps(graph.to_json(), separators=(",", ":")), encoding="utf-8")
    print(f"cache: {cache.hits} hits, {cache.misses} files parsed", file=sys.stderr)
    return 0


def cmd_impact(args) -> int:
    cache = _cache(args.cache)
    repo = Path(args.brick)
    others = [WorkTree(Path(d)) for d in args.with_]
    # from the merge base, so what ``--base origin/main`` gained since the branch left it is not "removed"
    base_tree = GitTree(repo, merge_base(repo, args.base, args.head or "HEAD"))
    head_tree = GitTree(repo, args.head) if args.head else WorkTree(repo)
    doc, records = _doc_modules(args.doc_modules), _records(args)
    areas = tuple(dict.fromkeys(a.strip() for a in args.areas.split(",") if a.strip()))
    if not areas or set(areas) - set(AREAS):
        raise SystemExit(f"--areas {args.areas!r}: choose from {', '.join(AREAS)}")
    base = build([base_tree, *others], cache, doc, args.dynamic, records)
    head = build([head_tree, *others], cache, doc, args.dynamic, records)
    brick = head_tree.name
    changes = changed_scopes(base, head, brick, areas)
    seeds = [n for n, why in changes.items() if why != "removed"]
    callers = base.callers()
    seeds += [c for n, why in changes.items() if why == "removed" for c in callers.get(n, {}) if c in head.nodes]
    steps: dict = {}
    dist = affected(head, seeds, args.depth, steps=steps)
    head_outputs = head.outputs()
    outs = affected_outputs(head, dist, head_outputs)
    before, after = writers(base, base.outputs()), writers(head, head_outputs)
    gone = {k: before[k] for k in sorted(before) if k not in after}
    result = {"brick": brick, "base": base_tree.label, "head": head_tree.label, "changed": changes,
              "areas": list(areas), "dynamic": args.dynamic,
              "reached_through": {n: {"scope": to, "edge": kind} for n, (to, kind) in sorted(steps.items())},
              "affected_count": len(dist),
              "affected_by_brick": dict(Counter(head.nodes[n].brick for n in dist)),
              "affected": dict(sorted(dist.items(), key=lambda kv: (kv[1], kv[0]))), "outputs": outs,
              "outputs_removed": gone, "outputs_removed_maybe": possible_names(gone, after),
              "guessed_across_bricks": guesses_across(head, steps), "not_followed": blind_spots(head, changes, dist), "records": head.record_notes}
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    _write(args.markdown, report.impact_markdown(result))
    return 0


def cmd_callers(args) -> int:
    """Warn of each function that lost its last caller; always exit 0 (ADR 0018, check 3)."""
    cache = _cache(args.cache)
    repo = Path(args.brick)
    others = _trees(args.with_, None)
    try:
        base_tree = GitTree(repo, merge_base(repo, args.base, args.head or "HEAD"))
        head_tree = GitTree(repo, args.head) if args.head else WorkTree(repo)
    except subprocess.CalledProcessError as exc:
        raise SystemExit(f"{repo}: {exc.stderr.decode('utf-8', 'replace').strip()}") from exc
    doc, records = _doc_modules(args.doc_modules), _records(args)
    base = build([base_tree, *others], cache, doc, args.dynamic)
    head = build([head_tree, *others], cache, doc, args.dynamic)
    lost = lost_callers(base, head, head_tree.name)
    # a record never keeps a function "called": it is of the past, and only says where to look
    recorded, notes = place(records, head)
    seen = {n: sorted(src for src, to in recorded.items() if n in to and head.nodes[src].area != "tests") for n in lost}
    result = {"brick": head_tree.name, "base": base_tree.label, "head": head_tree.label,
              "with": [b for b in head.bricks if b != head_tree.name], "dynamic": args.dynamic, "unparsed": head.unparsed(),
              "folders_not_read": head.not_used, "records": notes,
              "lost_last_caller": {n: {"file": head.nodes[n].file, "line": head.nodes[n].line, "used_by": users,
                                       **({"recorded": seen[n]} if seen[n] else {})}
                                   for n, users in lost.items()}}
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    _write(args.markdown, report.callers_markdown(result))
    return 0


def cmd_validate(args) -> int:
    cache = _cache(args.cache)
    chosen: dict[str, set[int]] = {}
    for item in args.prs or []:
        for part in item.split(","):
            brick, _, num = part.partition(":")
            if not num.isdigit():
                raise SystemExit(f"--prs {part!r}: expected BRICK:NUMBER")
            chosen.setdefault(brick, set()).add(int(num))
    names = {Path(d).resolve().name for d in args.bricks}
    for brick in sorted(set(chosen) - names):
        print(f"warning: --prs names brick {brick!r}, which is not among the bricks given "
              f"({', '.join(sorted(names))})", file=sys.stderr)
    results = []
    for d in args.bricks:
        repo = Path(d)
        name = repo.resolve().name
        if chosen:
            if name not in chosen:
                continue
            prs = [p for p in history.merged_prs(repo, args.branch, args.limit) if p["pr"] in chosen[name]]
            for missing in sorted(chosen[name] - {p["pr"] for p in prs}):
                print(f"warning: {name} #{missing} is not a merge in the last {args.limit} first-parent "
                      f"commits of {args.branch}", file=sys.stderr)
        else:
            prs = history.candidates(repo, args.limit, args.branch)[: args.per_brick]
        for pr in prs:
            print(f"{name} #{pr['pr']}", file=sys.stderr)
            results.append(history.validate_pr(repo, pr, cache, name, tuple(args.truth.split(",")),
                                               _doc_modules(args.doc_modules), args.dynamic))
    agg = history.aggregate(results)
    if args.json:
        Path(args.json).write_text(json.dumps({"aggregate": agg, "results": results}, indent=1) + "\n",
                                   encoding="utf-8")
    _write(args.markdown, report.validation_markdown(results, agg, args.truth, args.doc_modules, args.dynamic))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p):
        p.add_argument("--cache", help="facts cache folder, kept between runs (default: in memory only)")
        p.add_argument("--doc-modules", default=build_mod.DOC_MODULES.pattern,
                       help="regex on a module's last name: its constants are documentation (glossaries, "
                            "catalogues), neither seeds nor producers; '' keeps them (default %(default)r)")
        p.add_argument("--dynamic", action="store_true",
                       help="add the dynamic edges (methods on inferred classes, overrides, plugins, fixtures...), "
                            "each labelled with its kind")
        p.add_argument("--markdown", help="write the Markdown report here (default: standard output)")
        p.add_argument("--json", help="write the JSON report here")

    def recorded(p):
        p.add_argument("--calls", nargs="+", metavar="FILE",
                       help="calls recorded while tests ran (tools/record_calls.py): with --dynamic, edges of the kind "
                            "dynamic:recorded; for callers, only a note on where to look")

    g = sub.add_parser("graph", help="graph sizes, cross-brick edges and outputs")
    g.add_argument("bricks", nargs="+")
    g.add_argument("--rev", help="read this git revision of every brick instead of the working tree")
    g.add_argument("--full-json", help="write every node, edge and output link here")
    common(g)
    recorded(g)
    g.set_defaults(func=cmd_graph)

    i = sub.add_parser("impact", help="what BASE..HEAD of one brick affects")
    i.add_argument("brick")
    i.add_argument("--base", required=True, help="compared from its merge base with the head (as a pull request is)")
    i.add_argument("--head", help="default: the working tree")
    i.add_argument("--with", dest="with_", nargs="*", default=[], help="other bricks (working trees)")
    i.add_argument("--depth", type=int, default=None, help="caller steps to follow (default: all)")
    i.add_argument("--areas", default="src",
                   help=f"folders whose changed scopes count, comma-separated, of {','.join(AREAS)} (default src)")
    common(i)
    recorded(i)
    i.set_defaults(func=cmd_impact)

    c = sub.add_parser("callers", help="functions that BASE..HEAD of one brick leaves without a caller")
    c.add_argument("brick")
    c.add_argument("--base", required=True, help="compared from its merge base with the head (as a pull request is)")
    c.add_argument("--head", help="default: the working tree")
    c.add_argument("--with", dest="with_", nargs="*", default=[], help="other bricks that may call it (working trees)")
    common(c)
    recorded(c)
    c.set_defaults(func=cmd_callers)

    v = sub.add_parser("validate", help="validation on merged pull requests")
    v.add_argument("bricks", nargs="+")
    v.add_argument("--branch", default=history.DEFAULT_BRANCH,
                   help="branch whose merges are read (default %(default)s; run git fetch first)")
    v.add_argument("--limit", type=int, default=200, help="first-parent commits of --branch to look at, per brick")
    v.add_argument("--per-brick", type=int, default=20, help="newest candidate pull requests per brick")
    v.add_argument("--prs", nargs="*", help="exactly these: BRICK:PR[,BRICK:PR...] (BRICK = folder name)")
    v.add_argument("--truth", default=",".join(history.DEFAULT_TRUTH),
                   help=f"truth sources, comma-separated, of {','.join(history.TRUTH_KINDS)} "
                        f"(default {','.join(history.DEFAULT_TRUTH)})")
    common(v)
    v.set_defaults(func=cmd_validate)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except SystemExit as exc:
        if isinstance(exc.code, str):
            print(exc.code, file=sys.stderr)
            return 2
        raise


if __name__ == "__main__":
    raise SystemExit(main())
