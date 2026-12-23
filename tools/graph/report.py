"""Markdown renderings of the graph summary, an impact and the history validation."""

from __future__ import annotations

from collections import Counter

from .build import Graph
from .calls import LEFT_OUT


def _pct(x) -> str:
    return "–" if x is None else f"{100 * x:.0f}%"


def graph_markdown(graph: Graph, top: int = 15) -> str:
    summary = graph.summary()
    lines = ["# Call graph and outputs", "",
             "| Brick | Revision | Files | Functions + methods | Classes | Scopes in the package | Edges inside | "
             "Cross-brick edges out | Unresolved share | Keys | Codes | Files written |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for brick, s in summary.items():
        o = s["outputs"]
        lines.append(f"| {brick} | `{s['revision']}` | {s['files']} | {s['functions']} | {s['classes']} | "
                     f"{s['src_scopes']} | {s['edges']} | {s['cross_brick_edges_out']} | "
                     f"{_pct(s['unresolved_share'])} | {o.get('key', 0)} | {o.get('code', 0)} | {o.get('file', 0)} |")
    pairs = Counter()
    by_area = Counter()
    for src, dsts in graph.edges.items():
        a = graph.nodes[src]
        for dst in dsts:
            b = graph.nodes[dst]
            if a.brick != b.brick:
                pairs[(a.brick, b.brick)] += 1
                by_area[(a.brick, a.area)] += 1
    total = sum(pairs.values())
    lines += ["", f"## Cross-brick edges ({total})", "",
              "An edge from a scope of the importing brick to a scope of the home brick it reads.", "",
              "| Importer | Home | Edges |", "|---|---|---|"]
    for (a, b), n in sorted(pairs.items(), key=lambda kv: (-kv[1], kv[0])):
        lines.append(f"| {a} | {b} | {n} |")
    lines += ["", "By the importer's folder:", "", "| Importer | Folder | Edges |", "|---|---|---|"]
    for (a, area), n in sorted(by_area.items(), key=lambda kv: (kv[0][0], -kv[1])):
        lines.append(f"| {a} | {area} | {n} |")
    callers = graph.callers()
    fan_in = Counter()
    for dst, srcs in callers.items():
        node = graph.nodes[dst]
        n = sum(1 for s in srcs if graph.nodes[s].brick != node.brick)
        if n:
            fan_in[dst] = n
    lines += ["", f"Most-read scopes across bricks (top {top}):", "", "| Scope | Brick | Read by other bricks' scopes |",
              "|---|---|---|"]
    for nid, n in fan_in.most_common(top):
        lines.append(f"| `{nid}` | {graph.nodes[nid].brick} | {n} |")
    lines += ["", "## Reference outcomes", "",
              "`internal`/`cross-brick`: resolved to a scope. `external`: standard library or third party. "
              "`local`: a local variable. `weak`: `obj.method` on an object of unknown class (split by whether a "
              "method of that name exists in the bricks: only those could be missing edges). `unknown`: a bare name "
              "bound nowhere the reader can see (star import, `__getattr__`, `globals()`). The unresolved share is "
              "(weak with a known method name + unknown) / (internal + cross-brick + those).", "",
              "| Brick | internal | cross-brick | external | local | weak, method exists | weak, no such method | unknown |",
              "|---|---|---|---|---|---|---|---|"]
    for brick, s in summary.items():
        r = s["refs"]
        lines.append(f"| {brick} | {r.get('internal', 0)} | {r.get('cross-brick', 0)} | {r.get('external', 0)} | "
                     f"{r.get('local', 0)} | {r.get('weak (a method of that name exists)', 0)} | "
                     f"{r.get('weak (no such method in the bricks)', 0)} | {r.get('unknown', 0)} |")
    if graph.with_dynamic:
        lines += _dynamic_section(graph.dynamic_summary())
        lines += records_section(graph.record_notes)
    return "\n".join(lines) + "\n"


def _dynamic_section(found: dict) -> list[str]:
    lines = ["", "## Dynamic edges (`--dynamic`)", "",
             "What becomes of GR2's unresolved references (weak with a known method name + unknown). `typed`: a "
             "method or property of the bricks (an edge). `own data`: a field of a class of the bricks, no method. "
             "`external`: an object from outside the bricks. `module names`: bound in a module's body. `recorded`: "
             "the scope called a function of that name while the tests ran (`--calls`). `guessed`: "
             "only one method has that name (an edge, `low`). After = (guessed + left) / the same references. "
             "`chained`: attributes read on a call or an item (`f().x`), which GR2 does not count at all.", "",
             "| Brick | Code | References | Unresolved before | after | typed | own data | external | module names | "
             "recorded | guessed | left | chained | chained, left |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for brick, scopes in found["unresolved"].items():
        for name in ("brick", "package"):
            s = scopes[name]
            lines.append(f"| {brick} | {'all' if name == 'brick' else 'package'} | {s['references']} | "
                         f"{100 * s['before']:.1f}% | {100 * s['after']:.1f}% | {s['typed']} | {s['own data']} | "
                         f"{s['external']} | {s['module names']} | {s['recorded']} | {s['guessed by name']} | {s['left']} | "
                         f"{s['chained receivers']} | {s['chained left']} |")
    if calls := {b: s["calls"] for b, s in found["unresolved"].items() if s["calls"]}:
        kinds = [f"recorded {how}, {kind}" for how in ("direct", "through") for kind in ("static", "dynamic", "missing")]
        kinds.append("recorded, a test's stand-in")
        lines += ["", "Recorded calls (`--calls`), by the caller's brick. `direct`: one function of the bricks called the "
                  "other; `through`: other code stood between them. `missing`: the graph had no such edge. A test's "
                  "stand-in, called by code outside the tests, gives no edge.", "",
                  "| Brick | " + " | ".join(k.removeprefix("recorded").strip(", ") for k in kinds) + " |",
                  "|---|" + "---|" * len(kinds)]
        lines += [f"| {b} | " + " | ".join(str(n.get(k, 0)) for k in kinds) + " |" for b, n in calls.items()]
    computed = Counter()
    for scopes in found["unresolved"].values():
        computed.update(scopes["computed"])
    lines += ["", "Names computed at run time (no edge): " + (", ".join(
        f"{k} {v}" for k, v in sorted(computed.items())) or "none") + ".", "",
              "| Edge | All | From package code |", "|---|---|---|"]
    lines += [f"| {k} | {v['all']} | {v['package']} |" for k, v in found["edges"].items()]
    return lines


def records_section(notes: list[dict]) -> list[str]:
    """Where the recorded calls come from, and which were not used."""
    if not notes:
        return []
    lines = ["", "## Records of calls (`--calls`)", ""]
    for n in notes:
        at, now = n["revision"][:12] or "an unknown revision", n["now"][:12]
        lines.append(f"- `{n['file']}` ({n['brick']}, recorded at {at}): {n['used']} of {n['calls']} calls used. Left out: "
                     + (", ".join(f"{n[k]} {k}" for k in LEFT_OUT if n[k]) or "none") + ".")
        lines.append("  - pytest's arguments: " + (f"`{' '.join(n['arguments'])}`" if n["arguments"] else "none") + ".")
        warn = [f"  - **The tree is at {now or 'an unknown revision'}, not at the record's revision.**"
                ] if n["revision"] != n["now"] or not now else []
        warn += ["  - Recorded with uncommitted changes."] * n["uncommitted"]
        warn += ["  - The tests ran an installed copy of the brick, not the checkout."] * n["installed"]
        warn += [f"  - **The test run was not complete** (pytest's exit code {n['exit']})."] * (n["exit"] not in (0, 1))
        lines += warn
    return lines


def _not_followed(gaps: dict, limit: int = 20) -> list[str]:
    """What an impact may be missing."""
    names, computed, files = gaps["unresolved"], gaps["computed_names"], gaps["files_not_parsed"]
    def count(common: bool) -> tuple[int, int]:
        found = [e["references"] for e in names.values() if e["common"] is common]
        return len(found), sum(found)

    (own, own_refs), (common, common_refs) = count(False), count(True)
    lines = ["", "## This answer may be incomplete", "",
             f"- **{own} names to look at** ({own_refs} references): a changed or affected function has that name, and "
             "a scope that was not reached reads it on an object the graph could not follow.",
             f"- {common} common names ({common_refs} references): the same, but Python's own types have the name or it "
             "is read in many places, so most of these are something else."
             + (" All names are in the JSON." if len(names) > limit else ""),
             "- Names computed at run time, in all bricks given: " + (
                 "not counted without `--dynamic`" if computed is None else
                 ", ".join(f"{k} {v}" for k, v in computed.items()) or "none") + ".",
             f"- Files that do not parse, so are not in the graph: {len(files)}."]
    lines += [f"  - `{f}`" for f in files]
    if made := gaps["output_names_made_at_run_time"]:
        lines.append(f"- Outputs of affected scopes whose name is made at run time, so not listed: {sum(made.values())}, in "
                     + ", ".join(f"`{n}`" for n in list(made)[:5]) + (f" (+{len(made) - 5})" if len(made) > 5 else "") + ".")
    lines += [f"- **Folder not read:** {f}." for f in gaps["folders_not_read"]]
    if names:
        lines += ["", "| Name | Common | Same name as a | References | In |", "|---|---|---|---|---|"]
        for name, e in list(names.items())[:limit]:
            more = f" (+{len(e['scopes']) - 3})" if len(e["scopes"]) > 3 else ""
            lines.append(f"| `{name}` | {'yes' if e['common'] else 'no'} | {e['matches']} scope | {e['references']} | "
                         + ", ".join(f"`{s}`" for s in e["scopes"][:3]) + more + " |")
    return lines


def impact_markdown(result: dict, limit: int = 60) -> str:
    lines = [f"# Impact of `{result['base']}`..`{result['head']}` in {result['brick']}", "",
             f"Changed scopes: {len(result['changed'])}; scopes that reach them: {result['affected_count']} "
             f"({', '.join(f'{b}: {n}' for b, n in sorted(result['affected_by_brick'].items()))}); "
             f"outputs affected: {len(result['outputs'])}."]
    if result.get("dynamic"):
        kinds = Counter(s["edge"] for s in result["reached_through"].values())
        lines += ["", "Edges followed (the last step of each scope): "
                  + (", ".join(f"{k} {n}" for k, n in kinds.most_common()) or "none") + "."]
        if guessed := result["guessed_across_bricks"]:
            lines += ["", f"**{len(guessed)} step(s) from one brick to another rest on a method's name alone** (no other method "
                      "has it), so the two may have nothing to do with each other:", ""]
            lines += [f"- `{n}` reads something named like `{to}`" for n, to in list(guessed.items())[:10]]
            lines += [f"- ({len(guessed) - 10} more in the JSON.)"] * (len(guessed) > 10)
    if result.get("areas", ["src"]) != ["src"]:
        lines += ["", f"Changes counted in: {', '.join(result['areas'])}."]
    lines += records_section(result.get("records", []))
    lines += _not_followed(result["not_followed"])
    lines += ["", "## Changed", ""]
    for nid, why in sorted(result["changed"].items()):
        lines.append(f"- `{nid}` ({why})")
    if result.get("outputs_removed"):
        maybe = result["outputs_removed_maybe"]
        lines += ["", "## Output names not found any more: check", "",
                  "No scope writes these under a literal name now. Either the output is gone, or its name is now computed or "
                  "returned by a function, which this report cannot follow.", ""]
        lines += [f"- `{key}` (was: {', '.join(f'`{p}`' for p in prods[:3])})"
                  + (f"; perhaps written as {', '.join(f'`{k}`' for k in maybe[key][:3])}" if key in maybe else "")
                  for key, prods in result["outputs_removed"].items()]
    lines += ["", "## Outputs affected (nearest first)", "", "| Output | Brick | Distance | Nearest producers |",
              "|---|---|---|---|"]
    for key, entry in sorted(result["outputs"].items(), key=lambda kv: (kv[1]["distance"], kv[0]))[:limit]:
        prods = ", ".join(f"`{p}`" for p in list(entry["producers"])[:3])
        lines.append(f"| `{key}` | {entry['brick']} | {entry['distance']} | {prods} |")
    if len(result["outputs"]) > limit:
        lines.append(f"\n({len(result['outputs']) - limit} more in the JSON.)")
    return "\n".join(lines) + "\n"


def validation_markdown(results: list[dict], agg: dict, kinds: str = "registers,csv",
                        doc_modules: str | None = None, dynamic: bool = False) -> str:
    meaning = {"registers": "definition-version changes", "csv": "columns of regenerated golden tables whose values "
               "changed", "json": "keys of golden JSON whose leaves changed"}
    said = "; ".join(meaning.get(k, k) for k in kinds.split(","))
    lines = ["# History validation", "",
             f"{len(results)} merged pull requests{', with the dynamic edges' if dynamic else ''}. "
             f"Truth sources: `{kinds}` ({said}); "
             "precision counts predictions inside the universe of names those files hold. Depth = how many caller "
             "steps from a changed scope. A dash: nothing to count (no truth, or no prediction in the universe). "
             + (f"Constants of documentation modules (`{doc_modules}`) are neither seeds nor producers."
                if doc_modules else "Constants of glossaries and catalogues are kept as seeds and producers."), "",
             "## Totals", "", "| Depth | TP | FP | FN | Precision (micro) | Recall (micro) | Precision (macro) | "
             "Recall (macro) | PRs with every changed output predicted | PRs with any hit |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for depth in ("0", "1", "2", "3", "all"):
        a = agg[depth]
        lines.append(f"| {depth} | {a['tp']} | {a['fp']} | {a['fn']} | {_pct(a['precision_micro'])} | "
                     f"{_pct(a['recall_micro'])} | {_pct(a['precision_macro'])} | {_pct(a['recall_macro'])} | "
                     f"{a['prs_with_full_recall']} | {a['prs_with_any_hit']} |")
    loc = agg["localization"]
    lines += ["", f"Localization (changed outputs -> their producers -> every scope those reach): "
                  f"{loc['found']} of {loc['changed']} changed scopes found ({_pct(loc['recall_micro'])}); "
                  f"{loc['prs_with_a_changed_scope_found']} of {loc['prs']} pull requests have at least one.", "",
              "## Per pull request", "",
              "| Brick | PR | Changed scopes | Truth (changed / universe) | d=0 P / R | d=1 P / R | d=2 P / R | "
              "all P / R | Affected scopes (all) | Localization | Missed (depth all) |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        d = r["depths"]
        missed = ", ".join(f"`{m}`" for m in d["all"]["missed"][:5])
        if d["all"]["fn"] > 5:
            missed += f" (+{d['all']['fn'] - 5})"
        loc = r["localization"]
        lines.append(
            f"| {r['brick']} | #{r['pr']} | {r['changed_scopes']} | {len(r['truth']['changed'])} / "
            f"{len(r['truth']['universe'])} | " + " | ".join(
                f"{_pct(d[k]['precision'])} / {_pct(d[k]['recall'])}" for k in ("0", "1", "2", "all"))
            + f" | {d['all']['affected_scopes']} | {loc['found']}/{loc['changed']} | {missed} |")
    return "\n".join(lines) + "\n"


def callers_markdown(result: dict) -> str:
    """The functions that lost their last caller (``impact_graph.py callers``)."""
    lost = result["lost_last_caller"]
    out = [f"{result['brick']}, {result['base']} to {result['head']}: {len(lost)} function(s) lost their last caller."]
    if lost:
        out += ["", "| Function | Defined in | Was used by |", "|---|---|---|"]
        for nid, row in lost.items():
            used = ", ".join(f"`{u}`" for u in row["used_by"][:5])
            more = f" and {len(row['used_by']) - 5} more" if len(row["used_by"]) > 5 else ""
            out.append(f"| `{nid}` | `{row['file']}:{row['line']}` | {used}{more} |")
        for nid, row in lost.items():
            if row.get("recorded"):
                out += ["", f"A record of calls has `{nid}` called by " + ", ".join(f"`{c}`" for c in row["recorded"][:5])
                        + ". Those callers' code is unchanged, so look there first; it does not prove a call today."]
        out += ["", "For each: call it again, remove it, or say in the pull request why it stays "
                    "(for example \"kept for Python users\")."]
    others = ", ".join(result["with"]) or "none"
    out += ["", f"Other bricks read: {others}. Tests do not count as callers; methods are not checked."]
    if result["unparsed"] and lost:
        out += ["", "A file that was not read may still hold a caller:", ""]
    out += [f"- **Not read (does not parse):** `{f}`" for f in result["unparsed"]]
    out += [f"- **Folder not read:** {f}." for f in result["folders_not_read"]]
    out += records_section(result.get("records", []))
    return "\n".join(out) + "\n"
