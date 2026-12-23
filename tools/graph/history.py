"""Validation on history: for merged pull requests that changed an output, did the graph predict it?

**What changed (the truth)** is read from what each pull request recorded itself, never from the
graph:

- a **definition register** (``DEFINITION_VERSIONS = {...}`` in a ``*definitions.py``, or a
  ``definitions.json`` with ``{"definitions": {key: {"version": n}}}``): the features whose
  version was raised, added or removed;
- a **regenerated golden file** under ``tests/`` or ``data/`` (``.csv``, ``.tsv``, ``.json``; the
  vendored ``spec_fixtures`` excluded): the CSV columns that were added, removed or whose values
  changed, and the JSON keys whose leaf values changed.

The *universe* is every key those same files hold at either revision: the outputs whose change the
pull request would have had to record. A key the graph predicts outside it cannot be checked
(nothing records it), so precision counts only predictions inside it.

**What the graph predicts**: the scopes the pull request changed (``impact.changed_scopes``), the
scopes that reach them up to a depth, and the keys those scopes write; a key ``k`` covers a
truth name ``t`` when ``t == k``, when ``k`` is an f-string pattern that matches ``t``, or when
``t`` starts with ``k + "_"`` (a feature family: map ``nematic_bend`` -> ``nematic_bend_q10``).

**Localization** goes the other way: from the changed outputs to their producers and every scope
those reach (callees); the share of the pull request's changed scopes inside that set says whether
an agent starting from an output would have found the code that was changed.
"""

from __future__ import annotations

import ast
import csv
import io
import json
import re
import subprocess
from pathlib import Path

from .build import DOC_MODULES, build, is_register_file
from .facts import FactCache
from .impact import affected, affected_outputs, changed_scopes, producers_closure
from .trees import GitTree

DEPTHS = (0, 1, 2, 3, None)
GOLDEN_RE = re.compile(r"^(tests|data)/.+\.(csv|tsv|json)$")
GOLDEN_EXCLUDE = ("spec_fixtures", "/gates", "coverage_screen", "environment.json")
MAX_GOLDEN_BYTES = 5_000_000
MERGE_RE = re.compile(r"^Merge pull request #(\d+)")


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True
                          ).stdout.decode("utf-8", "replace")


def show(repo: Path, rev: str, path: str) -> bytes | None:
    done = subprocess.run(["git", "-C", str(repo), "show", f"{rev}:{path}"], capture_output=True)
    return done.stdout if done.returncode == 0 else None


DEFAULT_BRANCH = "origin/main"
"""The remote's ``main``: a local ``main`` may be stale or missing in a fresh clone."""


def merged_prs(repo: Path, branch: str = DEFAULT_BRANCH, limit: int = 200) -> list[dict]:
    """First-parent merge commits of ``branch``, newest first."""
    out = []
    for line in git(repo, "log", "--first-parent", f"-{limit}", "--format=%H %P\t%s", branch).splitlines():
        shas, _, subject = line.partition("\t")
        parts = shas.split()
        m = MERGE_RE.match(subject)
        if m and len(parts) >= 3:
            out.append({"pr": int(m.group(1)), "head": parts[0], "base": parts[1], "title": subject})
    return out


# ------------------------------------------------------------------------ the truth


def _definition_versions(data: bytes | None, path: str) -> dict[str, object] | None:
    if data is None:
        return {}
    text = data.decode("utf-8", "replace")
    if path.endswith(".json"):
        try:
            defs = json.loads(text).get("definitions")
        except (ValueError, AttributeError):
            return None
        if not isinstance(defs, dict):
            return None
        return {k: (v.get("version") if isinstance(v, dict) else v) for k, v in defs.items()}
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    for stmt in tree.body:
        targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target] if isinstance(
            stmt, ast.AnnAssign) else []
        if not any(isinstance(t, ast.Name) and t.id == "DEFINITION_VERSIONS" for t in targets):
            continue
        value = stmt.value
        while isinstance(value, ast.Call) and value.args:
            value = value.args[0]
        if isinstance(value, ast.Dict):
            out = {}
            for k, v in zip(value.keys, value.values):
                if isinstance(k, ast.Constant) and isinstance(k.value, str):
                    first = v.elts[0] if isinstance(v, ast.Tuple) and v.elts else v
                    out[k.value] = first.value if isinstance(first, ast.Constant) else ast.dump(first)
            return out
    return None


_is_register = is_register_file


def _csv_columns(data: bytes, delimiter: str) -> dict[tuple[str, int], list[str]]:
    """``(name, which one of that name)`` -> values: a file may name two columns alike."""
    rows = list(csv.reader(io.StringIO(data.decode("utf-8", "replace")), delimiter=delimiter))
    if not rows:
        return {}
    header = rows[0]
    return {(h, header[:i].count(h)): [r[i] if i < len(r) else "" for r in rows[1:]]
            for i, h in enumerate(header) if h}


_ABSENT = object()


def _moved(a: dict, b: dict) -> set:
    """The keys whose value differs, and those only one side has: ``None`` is a value too."""
    return {k for k in {*a, *b} if a.get(k, _ABSENT) != b.get(k, _ABSENT)}


def _json_leaves(value, path=()) -> dict[tuple, object]:
    out: dict[tuple, object] = {}
    if isinstance(value, dict):
        for k, v in value.items():
            out.update(_json_leaves(v, path + (str(k),)))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            out.update(_json_leaves(v, path + (i,)))
    else:
        out[path] = value
    return out


def _last_key(path: tuple) -> str | None:
    for p in reversed(path):
        if isinstance(p, str):
            return p
    return None


def golden_change(old: bytes | None, new: bytes | None, path: str) -> tuple[set[str], set[str]]:
    """(changed names, all names) of one golden file between two revisions."""
    if path.endswith((".csv", ".tsv")):
        delim = "\t" if path.endswith(".tsv") else ","
        a = _csv_columns(old, delim) if old else {}
        b = _csv_columns(new, delim) if new else {}
        return {name for name, _ in _moved(a, b)}, {name for name, _ in {*a, *b}}
    try:
        a = _json_leaves(json.loads(old)) if old else {}
        b = _json_leaves(json.loads(new)) if new else {}
    except ValueError:
        return set(), set()
    changed = {_last_key(p) for p in _moved(a, b)}
    every = {_last_key(p) for p in set(a) | set(b)}
    return {c for c in changed if c}, {c for c in every if c}


TRUTH_KINDS = ("registers", "csv", "json")
DEFAULT_TRUTH = ("registers", "csv")
"""JSON goldens are opt-in: they mix output fields with provenance (``commit``, package versions),
configuration and data used as keys (paths, condition names); CSV headers are output columns."""
NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
"""A truth name is an identifier: a column or field, not a path, sentence or number used as a key."""


def truth(repo: Path, base: str, head: str, kinds=DEFAULT_TRUTH) -> dict:
    """The outputs a merged pull request recorded as changed, and the universe it could record."""
    changed: set[str] = set()
    universe: set[str] = set()
    sources: list[str] = []
    for path in git(repo, "diff", "--name-only", base, head).splitlines():
        if _is_register(path) and "registers" in kinds:
            a = _definition_versions(show(repo, base, path), path)
            b = _definition_versions(show(repo, head, path), path)
            if a is None or b is None:
                continue
            moved = _moved(a, b)
            if moved:
                sources.append(f"{path} ({len(moved)} definition(s))")
            changed |= moved
            universe |= set(a) | set(b)
        elif GOLDEN_RE.match(path) and not any(x in path for x in GOLDEN_EXCLUDE) and (
                ("json" if path.endswith(".json") else "csv") in kinds):
            old, new = show(repo, base, path), show(repo, head, path)
            if max(len(old or b""), len(new or b"")) > MAX_GOLDEN_BYTES:
                continue
            c, every = golden_change(old, new, path)
            c = {x for x in c if NAME_RE.match(x)}
            every = {x for x in every if NAME_RE.match(x)}
            if c:
                sources.append(f"{path} ({len(c)} key(s))")
            changed |= c
            universe |= every
    return {"changed": sorted(changed), "universe": sorted(universe), "sources": sources}


# ------------------------------------------------------------------------ matching


def _matcher(key: str):
    if "{}" in key:
        rx = re.compile("^" + ".+".join(re.escape(p) for p in key.split("{}")) + "$")
        return rx.match
    prefix = key + "_"
    return lambda t: t == key or t.startswith(prefix)


def covered(predicted_keys, names) -> set[str]:
    """The names some predicted key covers (equal, pattern, or feature-family prefix)."""
    matchers = [_matcher(k) for k in predicted_keys]
    return {t for t in names if any(m(t) for m in matchers)}


def _ratio(a: int, b: int) -> float | None:
    return round(a / b, 3) if b else None


# ------------------------------------------------------------------------ one pull request


def validate_pr(repo: Path, pr: dict, cache: FactCache, name: str | None = None,
                kinds=DEFAULT_TRUTH, doc_modules=DOC_MODULES, dynamic: bool = False) -> dict:
    t = truth(repo, pr["base"], pr["head"], kinds)
    base_tree = GitTree(repo, pr["base"], name)
    try:
        head_tree = GitTree(repo, pr["head"], name)
        try:
            base_g = build([base_tree], cache, doc_modules, dynamic)
            head_g = build([head_tree], cache, doc_modules, dynamic)
        finally:
            head_tree.close()
    finally:
        base_tree.close()
    brick = head_tree.name
    changes = changed_scopes(base_g, head_g, brick)
    # the register's record is the record of the change, not code that makes it: it seeds nothing
    # (the rest of a register module, such as a unit constant, is code and does)
    def record(nid: str) -> bool:
        return (head_g if nid in head_g.nodes else base_g).is_register(nid)

    changes = {n: why for n, why in changes.items()
               if not record(n) and not (why.startswith("data file ") and _is_register(why[len("data file "):]))}
    seeds = [n for n, why in changes.items() if why != "removed"]
    # a removed scope's callers at base that survive are where it still has an effect
    removed = [n for n, why in changes.items() if why == "removed"]
    base_callers = base_g.callers()
    for nid in removed:
        seeds += [c for c in base_callers.get(nid, {}) if c in head_g.nodes]
    outputs = head_g.outputs()
    keys_out = {k.split(":", 1)[1]: v for k, v in outputs.items() if k.startswith("key:")}
    truth_set, universe = set(t["changed"]), set(t["universe"])
    rows = {}
    for depth in DEPTHS:
        dist = affected(head_g, seeds, depth)
        hit = affected_outputs(head_g, dist, outputs)
        pred_keys = {k.split(":", 1)[1] for k in hit if k.startswith("key:")}
        pred_in_universe = covered(pred_keys, universe)
        tp = pred_in_universe & truth_set
        rows["all" if depth is None else str(depth)] = {
            "affected_scopes": len(dist),
            "predicted_outputs": len(hit),
            "predicted_in_universe": len(pred_in_universe),
            "tp": len(tp), "fp": len(pred_in_universe - truth_set), "fn": len(truth_set - tp),
            "precision": _ratio(len(tp), len(pred_in_universe)),
            "recall": _ratio(len(tp), len(truth_set)),
            "missed": sorted(truth_set - tp)[:12],
        }
    # localization: from the changed outputs to the code
    producers = {p for k, v in keys_out.items() if covered([k], truth_set) for p in v["producers"]}
    reach = producers_closure(head_g, producers)
    changed_src = [n for n, why in changes.items() if why in ("modified", "added")]
    found = [n for n in changed_src if n in reach]
    return {
        "brick": brick, "pr": pr["pr"], "title": pr["title"], "base": pr["base"][:10], "head": pr["head"][:10],
        "truth": t, "changed_scopes": len(changes),
        "changed_by_reason": _count(changes.values()),
        "depths": rows,
        "localization": {
            "producers": len(producers), "reach": len(reach), "changed": len(changed_src),
            "found": len(found), "recall": _ratio(len(found), len(changed_src)),
        },
    }


def _count(values) -> dict[str, int]:
    out: dict[str, int] = {}
    for v in values:
        k = "data file" if v.startswith("data file") else v
        out[k] = out.get(k, 0) + 1
    return out


def candidates(repo: Path, limit: int = 200, branch: str = DEFAULT_BRANCH) -> list[dict]:
    """Merged pull requests that changed a ``src/`` Python file and recorded a changed output."""
    out = []
    for pr in merged_prs(repo, branch, limit):
        names = git(repo, "diff", "--name-only", pr["base"], pr["head"]).splitlines()
        if not any(n.startswith("src/") and n.endswith(".py") for n in names):
            continue
        if not any(_is_register(n) or (GOLDEN_RE.match(n) and not any(x in n for x in GOLDEN_EXCLUDE))
                   for n in names):
            continue
        out.append(pr)
    return out


def aggregate(results: list[dict]) -> dict:
    out = {}
    for depth in [("all" if d is None else str(d)) for d in DEPTHS]:
        tp = sum(r["depths"][depth]["tp"] for r in results)
        fp = sum(r["depths"][depth]["fp"] for r in results)
        fn = sum(r["depths"][depth]["fn"] for r in results)
        recalls = [r["depths"][depth]["recall"] for r in results if r["depths"][depth]["recall"] is not None]
        precs = [r["depths"][depth]["precision"] for r in results if r["depths"][depth]["precision"] is not None]
        out[depth] = {
            "tp": tp, "fp": fp, "fn": fn,
            "precision_micro": _ratio(tp, tp + fp), "recall_micro": _ratio(tp, tp + fn),
            "precision_macro": round(sum(precs) / len(precs), 3) if precs else None,
            "recall_macro": round(sum(recalls) / len(recalls), 3) if recalls else None,
            "prs_with_full_recall": sum(1 for r in recalls if r == 1.0),
            "prs_with_any_hit": sum(1 for r in results if r["depths"][depth]["tp"] > 0),
        }
    loc = [r["localization"] for r in results if r["localization"]["changed"]]
    out["localization"] = {
        "found": sum(x["found"] for x in loc), "changed": sum(x["changed"] for x in loc),
        "recall_micro": _ratio(sum(x["found"] for x in loc), sum(x["changed"] for x in loc)),
        "prs_with_a_changed_scope_found": sum(1 for x in loc if x["found"]),
        "prs": len(loc),
    }
    return out
