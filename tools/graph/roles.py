"""GR4: what each function and module does, inferred from its code and from what it calls.

No tag is written by hand. :mod:`graph.facts` counts what a scope does itself (``work``), GR2's resolver
says what every called name is (a scope of the bricks, or ``numpy.median``), and :func:`judge` turns the
two into one main role and the traits below. A role is a function's *own* work: a call of another function
of the bricks counts as ``pass``.

- ``compute``: works out a result (numbers, tables, text, checks) and touches nothing outside;
- ``files``: reads, writes, lists or deletes files, or asks the system it runs on;
- ``settings``: defines, reads, checks or records the user's settings;
- ``show``: draws, prints, or builds a widget, a page or a report;
- ``pass``: calls other functions of the bricks and hands their results on;
- ``unsure``: two roles are too close, or the calls that would decide are not resolved.

Traits are kept beside the role, because a function can do two things: ``maths`` (numerical work, narrower
than ``compute``) and ``files``. The mixing report reads the traits, not the role.

The error rates on functions judged by hand are in ``docs/gr/GR4-ROLES-2026-12-22.md``. The I/O and display
lists start from ``gates/code_rules.py`` (its layer check), so there is one list of each.
"""

from __future__ import annotations

import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from public_imports import entry_point_groups  # GR1: the same reading of ``pyproject.toml``

sys.path.append(str(Path(__file__).resolve().parents[1] / "gates"))  # the folder is no package: its files import by name

from code_rules import IO_CALLS, IO_MODULES, UI_MODULES  # noqa: E402

from .duplicates import NUMERIC_ROOTS, PLUMBING  # noqa: E402
from .facts import WRITE_CALLS  # noqa: E402
from .topology import reverse  # noqa: E402

ROLES = ("compute", "files", "settings", "show", "pass", "unsure")

FILE_METHODS = (IO_CALLS - {"print"}) | WRITE_CALLS | {
    "exists", "is_file", "is_dir", "is_symlink", "lstat", "touch", "symlink_to", "samefile",
    "is_junction", "is_mount", "fsync", "read_table", "fetchall", "rmtree", "write"}
"""Methods that touch the disk whatever object they are called on (``rename`` is left out: tables have it too)."""
FILE_ROOTS = (IO_MODULES - {"numcodecs"}) | {
    "glob", "io", "sqlite3", "zipfile", "tarfile", "urllib", "requests", "fcntl", "msvcrt", "psutil", "platform",
    "threadpoolctl", "pynvml", "importlib.metadata", "importlib.resources", "ctypes"}
FILE_NAMES = frozenset({"open", "json.load", "json.dump", "tomllib.load", "numpy.load", "numpy.save", "numpy.savez",
                        "numpy.savez_compressed", "numpy.memmap", "torch.load", "torch.save", "pathlib.Path.home",
                        "pathlib.Path.cwd", "pandas.read_csv", "pandas.read_parquet", "pandas.read_json",
                        "PIL.Image.open", "pyarrow.parquet.read_table", "pyarrow.parquet.write_table"})
NOT_FILES = frozenset({
    "os.fspath", "os.PathLike", "os.path.join", "os.path.basename", "os.path.dirname", "os.path.splitext",
    "os.path.normpath", "os.path.commonpath", "os.path.normcase", "os.path.relpath", "os.fsencode", "os.fsdecode",
    "os.path.abspath", "io.StringIO", "io.BytesIO", "subprocess.CalledProcessError",
    "stat.S_ISREG", "stat.S_ISDIR", "stat.S_ISLNK"})
SHOW_ROOTS = UI_MODULES | {"plotly", "seaborn", "rich"}
SHOW_METHODS = frozenset({
    "annotate", "set_xlim", "set_ylim", "set_title", "set_xlabel", "set_ylabel", "set_xticks", "set_yticks",
    "set_xticklabels", "set_yticklabels", "set_axis_off", "add_subplot", "add_axes", "subplots", "scatter", "plot",
    "axhline", "axvline", "axvspan", "axhspan", "errorbar", "imshow", "legend", "tick_params", "set_path_effects",
    "set_visible", "tight_layout", "savefig", "add_trace", "update_layout", "barh", "bar", "fill_between", "hlines",
    "vlines", "add_patch", "set_facecolor", "clear_output", "display"})
SHOW_NAMES = frozenset({"print", "input", "html.escape"})
MATHS_ROOTS = (NUMERIC_ROOTS - {"measure", "filters", "morphology", "stats", "signal"}) | {"statistics", "sklearn"}
NOT_MATHS = (PLUMBING - {"sum", "max", "min", "abs", "sqrt", "unique", "where", "nonzero", "round", "rint", "ceil",
                         "floor"}) | {
    "random", "default_rng", "seed", "reshape", "ravel", "transpose", "moveaxis", "squeeze", "expand_dims",
    "broadcast_to", "atleast_1d", "array_equal", "isinf", "isscalar", "vstack", "hstack", "issparse", "view",
    "can_cast", "promote_types", "min_scalar_type", "ndim", "size", "is_available", "device_count", "frombuffer",
    "copyto", "full_like", "split", "array_split", "fromiter", "repeat", "tile", "take", "flatnonzero", "Generator",
    "isclose", "allclose", "is_tensor", "set_num_threads", "get_num_threads", "memory_allocated", "empty_cache",
    "synchronize", "bool", "str_", "object_", "datetime64", "timedelta64"}
"""Numeric names that make, reshape, copy or inspect an array: no new values."""
MATHS_METHODS = frozenset({
    "mean", "std", "var", "median", "quantile", "cumsum", "cumprod", "dot", "prod", "corr", "cov", "matmul", "argmax",
    "argmin", "argsort", "clip", "diff", "rank", "sqrt", "exp", "log", "bincount", "permutation", "shuffle", "rolling"})
SOFT_METHODS = frozenset({"sum", "max", "min", "abs", "round", "pow"})
"""Numerical on an array, plain bookkeeping on a list: half as strong."""
SETTINGS_NAME = re.compile(r"(^|_)(settings?|configs?|options?|defaults?|argparser|argument_parser|preset)(_|$)", re.I)
SETTINGS_CLASS = re.compile(r"(Settings?|Config|Options|Preset|Defaults)$")
SHOW_NAME = re.compile(r"(^|_)(text|html|report|card|plot|plots|figure|figures|draw|render|show|print|page|widget|banner)"
                       r"(_|$)", re.I)
PLAIN_METHODS = frozenset(m for kind in (dict, list, str, set, tuple, bytes) for m in dir(kind)) | {
    "to_dict", "tolist", "astype", "copy", "to_numpy", "item", "reset_index", "groupby", "notna", "isna", "all", "any"}
"""Methods of Python's containers and of tables: a brick method of the same name is unlikely to be meant."""
MARGIN = 0.4
"""A second role whose weight is within this share of the first leaves the function ``unsure``."""


@dataclass
class Role:
    """What one function does, and the evidence."""

    main: str
    maths: bool = False
    files: bool = False
    near: str = ""
    """The role that came second when ``main`` is ``unsure`` (the first one before it: ``a or b``)."""
    evidence: dict[str, list[str]] = field(default_factory=dict)
    weights: dict[str, float] = field(default_factory=dict)


def outside(name: str) -> str | None:
    """The role of a call that leaves the bricks (``numpy.median``), or None when it says nothing."""
    root, last = name.split(".")[0], name.rsplit(".", 1)[-1]
    if name in NOT_FILES or name.startswith("urllib.parse.") or last[:1].isupper() and root in FILE_ROOTS:
        return None
    if name in SHOW_NAMES or root in SHOW_ROOTS:
        return "show"
    if name in FILE_NAMES or root in FILE_ROOTS or ".".join(name.split(".")[:2]) in FILE_ROOTS:
        return "files"
    if root == "argparse":
        return "settings"
    if root in MATHS_ROOTS and last not in NOT_MATHS and not last[:1].isupper():
        return "files" if last in FILE_METHODS else "maths"
    return "soft maths" if name in SOFT_METHODS else None


def method(name: str) -> str | None:
    """The role of a method called on an object of unknown class, by its name alone."""
    if name in FILE_METHODS:
        return "files"
    if name in SHOW_METHODS:
        return "show"
    if name == "add_argument":
        return "settings"
    return "maths" if name in MATHS_METHODS else "soft maths" if name in SOFT_METHODS else None


def _evidence(graph, nid: str) -> tuple[Counter, dict[str, list[str]]]:
    """How often the scope calls something of each role, and the names."""
    node, count, names = graph.nodes[nid], Counter(), defaultdict(list)
    methods = {t.rsplit(".", 1)[-1]: t for t, kind in graph.edges.get(nid, {}).items()
               if kind in ("dynamic:typed", "dynamic:property") and graph.nodes[t].kind == "method"}
    for outcome, target, times in graph.called.get(nid, ()):
        if outcome in ("internal", "cross-brick"):
            kind = graph.nodes[target].kind
            role = "pass" if kind in ("function", "method") else "make" if kind == "class" else None
        elif outcome == "external":
            role = outside(target)
        elif target in methods:
            role, target = "pass", methods[target]
        else:
            role = method(target) if outcome == "weak" else None
            if role is None and outcome == "weak" and target in graph._methods and target not in PLAIN_METHODS:
                role = "unresolved"
        if role:
            count[role] += times
            names[role].append(target)
    if node.work.get("html"):
        names["show"].append("HTML text")
    return count, names


def _settings(node) -> bool:
    """The function is named for the settings, or is a method of a settings class or module."""
    *owner, name = node.qual.split(".")
    module = node.file.rsplit("/", 1)[-1].removesuffix(".py")
    return bool(SETTINGS_NAME.search(name) or any(SETTINGS_CLASS.search(o) for o in owner)
                or SETTINGS_NAME.search(module))


def _shows(node) -> bool:
    """The function, or its module, is named for a text, a page or a figure."""
    module = node.file.rsplit("/", 1)[-1].removesuffix(".py")
    return bool(SHOW_NAME.search(node.qual.rsplit(".", 1)[-1]) or SHOW_NAME.search(module))


def judge(graph, nid: str) -> Role:
    """The role of one function or method of the graph."""
    node = graph.nodes[nid]
    work, (count, names) = node.work, _evidence(graph, nid)
    maths = 2 * count["maths"] + work.get("maths", 0) + 0.5 * (count["soft maths"] + work.get("adds", 0))
    size = max(work.get("statements", 0) - 1, 1)  # the ``def`` itself is not counted; one return at least
    words, logic = work.get("words", 0), work.get("logic", 0)
    weights = {
        "files": 3.5 * count["files"],
        "show": 2.0 * count["show"] + min(work.get("html", 0), 6) + (words / 12 if words >= 30 else 0) + (
            1.0 + 0.5 * size if _shows(node) and (words or work.get("html") or count["show"] or count["pass"]) else 0),
        "settings": 2.0 * count["settings"] + (1.0 + 0.6 * size + 0.5 * logic if _settings(node) else 0),
        "pass": 1.3 * count["pass"],
    }
    # what is left of the statements once the calls above are taken out is the function's own logic
    others = sum(count[r] for r in ("files", "show", "settings", "pass"))
    weights["compute"] = maths + 0.5 * max(size - others, 0) + 0.5 * logic + (0 if others else 1)
    if count["show"] >= 3:  # what is drawn needs its places worked out: arithmetic of a drawing is not its purpose
        weights["compute"] = min(weights["compute"], 0.5 * weights["show"])
    ranked = sorted(weights, key=lambda r: (-weights[r], ROLES.index(r)))
    first, second = ranked[:2]
    role = Role(first, maths >= 2, bool(count["files"]), evidence=dict(names),
                weights={k: round(v, 1) for k, v in weights.items() if v})
    unknown = 1.3 * count["unresolved"]
    if weights[second] > (1 - MARGIN) * weights[first] or (first != "pass" and weights["pass"] + unknown > weights[first]
                                                           and unknown > weights["pass"]):
        role.main, role.near = "unsure", f"{first} or {second if weights[second] else 'pass'}"
    return role


def roles(graph, areas: tuple[str, ...] = ("src",)) -> dict[str, Role]:
    """The role of every function and method of the packages."""
    return {n.id: judge(graph, n.id) for n in graph.nodes.values()
            if n.area in areas and n.kind in ("function", "method")}


# ------------------------------------------------------------------ modules


@dataclass
class ModuleRole:
    """The functions of one module, by what they do."""

    module: str
    brick: str
    file: str
    layer: str
    """The layer ``pyproject.toml`` declares for it (ADR 0014 G8), or ``""``."""
    counts: dict[str, int]
    maths: list[str]
    files: list[str]
    both: list[str]
    """Functions that do numerical work and touch files themselves."""

    @property
    def mixes(self) -> bool:
        return bool(self.maths and self.files)


def modules(graph, found: dict[str, Role], layers: dict[str, str] | None = None) -> list[ModuleRole]:
    """Every package module with at least one function; ``layers`` is module -> declared layer."""
    grouped = defaultdict(list)
    for nid in found:
        grouped[nid.rpartition(":")[0]].append(nid)
    out = []
    for key, ids in sorted(grouped.items()):
        node = graph.nodes[ids[0]]
        out.append(ModuleRole(
            key, node.brick, node.file, (layers or {}).get(key, ""), dict(Counter(found[i].main for i in ids)),
            sorted(i for i in ids if found[i].maths), sorted(i for i in ids if found[i].files),
            sorted(i for i in ids if found[i].maths and found[i].files)))
    return out


# ------------------------------------------------------------------ routes


def entries(graph, projects: dict[str, str]) -> dict[str, list[str]]:
    """Route kind -> the scopes it starts at: ``cli`` (console scripts), ``provider`` (the other entry
    points), ``notebook`` (the notebooks' code). ``projects`` is brick -> text of its ``pyproject.toml``.

    The Python API is not a route here: everything public would start one.
    """
    out: dict[str, list[str]] = {"cli": [], "provider": [], "notebook": []}
    for brick, text in projects.items():
        for group, targets in entry_point_groups(text).items():
            for target in targets.values():
                outcome, nid = graph._resolve_dotted(target.split("[")[0].strip().replace(":", "."), [], brick)
                if outcome in ("internal", "cross-brick"):
                    into = out["cli" if group in ("console_scripts", "gui_scripts") else "provider"]
                    into.append(nid)
                    if graph.nodes[nid].kind == "class":  # its methods are called by who loads it
                        into += [n for n in graph.nodes if n.startswith(nid + ".") and graph.nodes[n].kind == "method"]
    out["notebook"] = [n.id for n in graph.nodes.values() if n.area == "notebooks" and n.kind != "constant"
                       and n.file.endswith(".ipynb")]
    return {kind: sorted(set(ids)) for kind, ids in out.items()}


def _reached(edges: dict[str, set[str]], starts: list[str]) -> set[str]:
    seen, stack = set(starts), list(starts)
    while stack:
        for target in edges.get(stack.pop(), ()):
            if target not in seen:
                seen.add(target)
                stack.append(target)
    return seen


def meeting_points(edges: dict[str, set[str]], starts: list[str]) -> dict[str, str]:
    """Scope -> the last scope every path from ``starts`` to it goes through (its immediate dominator),
    ``""`` when the paths share none (Cooper, Harvey and Kennedy's algorithm)."""
    order, seen = [], {""}
    graph = {**edges, "": set(starts)}
    stack = [("", iter(sorted(graph[""])))]
    while stack:
        node, children = stack[-1]
        for child in children:
            if child not in seen:
                seen.add(child)
                stack.append((child, iter(sorted(graph.get(child, ())))))
                break
        else:
            order.append(node)
            stack.pop()
    number = {n: i for i, n in enumerate(order)}
    before = defaultdict(list)
    for node in order:
        for child in graph.get(node, ()):
            before[child].append(node)
    dom = {"": ""}
    changed = True
    while changed:
        changed = False
        for node in reversed(order[:-1]):
            new = None
            for p in before[node]:
                if p in dom:
                    a, b = p, p if new is None else new
                    while a != b:
                        while number[a] < number[b]:
                            a = dom[a]
                        while number[b] < number[a]:
                            b = dom[b]
                    new = a
            if new is not None and dom.get(node) != new:
                dom[node], changed = new, True
    return dom


def several_routes(graph, found: dict[str, Role], starts: dict[str, list[str]]) -> list[dict]:
    """Calculations that two kinds of route reach without passing one common function first.

    A calculation that only the function above it uses is not listed: the paths meet there. Shared helpers
    are listed too, and are what reuse looks like; a reader looks at ``called_by``: two orchestrations that
    do one task are the finding (ADR 0014 S3), one helper used twice is not.
    """
    edges = {a: {b for b in targets if graph.nodes[b].area == "src"} for a, targets in graph.edges.items()
             if graph.nodes[a].area in ("src", "notebooks")}
    reached = {kind: _reached(edges, ids) for kind, ids in starts.items()}
    dom = meeting_points(edges, [i for ids in starts.values() for i in ids])
    back = reverse(edges)
    out = []
    for nid, role in found.items():
        kinds = [k for k, seen in reached.items() if nid in seen]
        if role.maths and len(kinds) > 1 and dom.get(nid) == "":
            out.append({"id": nid, "routes": kinds, "called_by": sorted(back.get(nid, ()))})
    return sorted(out, key=lambda r: (-len(r["routes"]), r["id"]))
