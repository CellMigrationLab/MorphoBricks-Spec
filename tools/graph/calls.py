"""Real calls between functions, recorded while a brick's tests ran, as pairs of the graph's scopes.

``tools/record_calls.py`` runs the tests; ``call_recorder/sitecustomize.py`` writes what it saw by file and name.
:func:`pairs` turns that into scope ids, :func:`read` reads a record back and :func:`place` fits it to a graph.

A record is of the past. It keeps the hash of each caller's code, and a call is used only while that code is the
same, whatever the revisions say: an edited function, an unsaved edit or another installed version cannot pass for
the code in the graph. A file outside the packages is ``./tests/test_x.py``, so the folder's name does not matter.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from public_imports import find_packages  # GR1 finds the packages of a checkout the same way

from .build import _module_name
from .facts import FactCache, blob_id

SCHEMA = 2
FOLDED = re.compile(r"\.?<(?!module>)[^>]*>")
"""``f.<locals>.g`` is the scope ``f.g``; a lambda or a generator expression belongs to the scope it is in."""
LEFT_OUT = ("caller changed since", "not in the graph", "brick not given", "file not identified")


def scope_name(qualname: str) -> str:
    return FOLDED.sub("", qualname).strip(".") or "<module>"


def code_of(facts: dict) -> dict[str, str]:
    """scope -> hash of its code. The module's body stands for the whole file: the graph keeps ``X = f()`` as the
    scope ``X``, while a recorded call of ``f`` comes from the module."""
    found = {s["qual"]: s["hash"] for s in facts["scopes"]}
    whole = "|".join(sorted(f"{q} {h}" for q, h in found.items()))
    return found | {"<module>": hashlib.sha1(whole.encode()).hexdigest()[:16]}


def pairs(folder: Path, root: Path) -> dict:
    """``calls`` (caller -> callee -> ``direct``, or ``through`` when Python code from outside the bricks always stood
    between them), ``code`` (caller -> hash), whether the brick itself was an installed copy, and what was lost."""
    packages = {name: path.relative_to(root).as_posix() for name, path in find_packages(root).items()}
    installed, modules, lost = False, {}, set()

    def module_of(file: str) -> str | None:
        if "/site-packages/" in file:
            rel = file.rpartition("/site-packages/")[2]
            package = rel.partition("/")[0]
            return _module_name(rel, {package: package})[0]
        rel = Path(file).relative_to(root).as_posix()
        return _module_name(rel, packages)[0] or f"./{rel}"

    calls: dict[str, dict[str, str]] = defaultdict(dict)
    callers: dict[str, set[str]] = defaultdict(set)  # module -> its files (more than one: two versions ran)
    for path in sorted(folder.glob("*.tsv")):
        for row in path.read_text(encoding="utf-8", errors="replace").splitlines():
            parts = row.split("\t")
            if len(parts) != 6 or parts[0] != "C":
                continue  # a line that a killed process cut short
            _, direct, *ends = parts
            for file in (ends[0], ends[2]):
                if file not in modules:
                    modules[file] = module_of(file)
                    installed |= "/site-packages/" in file and (modules[file] or "").partition(".")[0] in packages
            caller, callee = modules[ends[0]], modules[ends[2]]
            if not caller or not callee:
                lost.add(tuple(ends))
                continue
            callers[caller].add(ends[0])
            src, dst = f"{caller}:{scope_name(ends[1])}", f"{callee}:{scope_name(ends[3])}"
            if src != dst and (direct == "1" or dst not in calls[src]):
                calls[src][dst] = "direct" if direct == "1" else "through"
    hashes: dict[str, dict[str, str]] = {}
    cache = FactCache()
    for module, files in callers.items():
        found = [code_of(cache.get(blob_id(data := Path(f).read_bytes()), module, False, lambda d=data: d))
                 for f in files]
        hashes[module] = {q: h for q, h in found[0].items() if all(other.get(q) == h for other in found)}
    kept = {src: dict(sorted(to.items())) for src, to in sorted(calls.items()) if to}
    return {"packages": sorted(packages), "installed": installed, "not_identified": len(lost), "calls": kept,
            "code": {src: hashes[src.rpartition(":")[0]].get(src.rpartition(":")[2], "") for src in kept}}


def read(path) -> dict:
    """One record, checked."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data["schema"] != SCHEMA:
            raise ValueError(f"schema {data['schema']}, not {SCHEMA}")
        for key, kind in (("brick", str), ("packages", list), ("revision", str), ("uncommitted", bool),
                          ("installed", bool), ("pytest", dict), ("not_identified", int), ("code", dict),
                          ("calls", dict)):
            if not isinstance(data[key], kind):
                raise ValueError(f"{key} is not a {kind.__name__}")
        if not all(isinstance(to, dict) for to in data["calls"].values()):
            raise ValueError("calls is not a table of tables")
        return data | {"file": Path(path).name}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise SystemExit(f"{path}: not a record of calls ({exc.__class__.__name__}: {exc})") from exc


def place(records: list[dict], graph) -> tuple[dict[str, dict[str, str]], list[dict]]:
    """The calls of the records that hold in this graph, and per record where it comes from and what was left out."""
    calls: dict[str, dict[str, str]] = defaultdict(dict)
    notes = []
    owner = {key.partition(".")[0]: m.brick for key, m in graph.modules.items() if m.importable}
    code: dict[str, dict[str, str]] = {}
    for record in records:
        brick = next((owner[p] for p in record["packages"] if p in owner), None)

        def here(nid: str) -> str | None:
            """The scope's id in this graph; None when its brick was not given."""
            if nid.startswith("./"):
                return f"{brick}/{nid[2:]}" if brick else None
            return nid if nid.partition(":")[0].partition(".")[0] in owner else None

        count = Counter({"file not identified": record["not_identified"]})
        for source, found in record["calls"].items():
            src = here(source)
            key, _, qual = (src or "").rpartition(":")
            if src in graph.nodes and key not in code:
                code[key] = code_of(graph.modules[key].facts)
            same = src in graph.nodes and code[key].get(qual) == record["code"].get(source)
            for target, how in found.items():
                dst = here(target)
                why = ("brick not given" if src is None or dst is None else
                       "not in the graph" if src not in graph.nodes else
                       "caller changed since" if not same else
                       "not in the graph" if dst not in graph.nodes else "used")
                count[why] += 1
                if why == "used" and calls[src].get(dst) != "direct":
                    calls[src][dst] = how
        notes.append({"file": record["file"], "brick": brick or record["brick"], "revision": record["revision"],
                      "now": graph.heads.get(brick, ""), "uncommitted": record["uncommitted"],
                      "installed": record["installed"], "exit": record["pytest"].get("exit"),
                      "calls": sum(count.values()), "used": count["used"], **{k: count[k] for k in LEFT_OUT}})
    return {src: to for src, to in calls.items() if to}, notes
