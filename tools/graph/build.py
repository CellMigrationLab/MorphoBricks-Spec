"""The call graph of one or more bricks, and the link from every output to the code that writes it.

Nodes are the scopes of :mod:`graph.facts` (``module:qualname``; files outside the package, such
as tests and notebooks, are named ``Brick/path:qualname``). An edge ``a -> b`` means scope ``a``
reads ``b``: calls it (``call``) or names it without calling it (``load``: a callback, a dispatch
table entry, a constant, a class), or contains it (``init``: a class reaches its ``__init__``,
``__post_init__``, ``__new__`` and ``__call__``, so a caller of ``Klass(...)`` depends on them).
Edges cross bricks when one brick imports another's names: the resolver follows ``import`` and
``from ... import`` through re-exports (``pkg/__init__.py``) to the defining module, in any brick
given.

What is not resolved is counted, not guessed: ``obj.method()`` on an object whose class is not
known statically is a *weak* reference to every method of that name (kept apart; GR3 decides
which become edges); a name in no brick is *external* (standard library, third-party).
"""

from __future__ import annotations

import ast
import builtins
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace
from pathlib import Path

from public_imports import cell_source, find_packages  # GR1: same package layout, same notebook reading

from .dynamic_edges import DynamicEdge, Linker, edge_rows, read_data
from .dynamic_facts import DYNAMIC_FACTS_VERSION, dynamic_facts
from .facts import CODE_RE, FACTS_VERSION, FactCache, _key_ok

INIT_METHODS = ("__init__", "__post_init__", "__new__", "__call__")
BUILTINS = frozenset(dir(builtins))
DOC_MODULES = re.compile(r"(^|_)(glossary|catalogue|catalog)(_|$)")
"""Modules whose constants document outputs (glossaries, feature catalogues, definition texts).
Their constants name every feature they describe, so they would both seed a change and produce the
very names a definition bump records (a circular hit). They are neither seeds nor producers;
``--doc-modules`` changes the pattern (an empty pattern keeps them, for a sensitivity run)."""


@dataclass
class Node:
    id: str
    brick: str
    area: str
    """``src`` (the package), ``tests``, ``tools``, ``notebooks``, ``docs``, ``scripts``, ``other``."""
    file: str
    qual: str
    kind: str
    line: int
    end: int
    hash: str
    keys: list[str] = field(default_factory=list)
    codes: list[str] = field(default_factory=list)
    files: list[str] = field(default_factory=list)
    writes: bool = False
    strings: list[str] = field(default_factory=list)
    work: dict = field(default_factory=dict)
    """What the scope does itself, counted (:mod:`graph.facts`); :mod:`graph.roles` reads it."""
    doc: str = ""
    more: str = ""
    signature: str = ""
    unnamed: int = 0
    """Keys the scope writes whose name is made at run time."""

    def joined(self, later: Node) -> Node:
        """One node for a name defined twice (a property's getter and setter, the branches of a ``try``): it
        changes when any definition does and writes what each of them writes; the rest is the later one's."""
        return replace(later, hash=f"{self.hash}+{later.hash}", writes=self.writes or later.writes,
                       unnamed=self.unnamed + later.unnamed,
                       **{k: sorted({*getattr(self, k), *getattr(later, k)}) for k in ("keys", "codes", "files")})


@dataclass
class Module:
    key: str
    """Dotted name for package modules; ``Brick/path`` otherwise."""
    brick: str
    file: str
    area: str
    importable: bool
    facts: dict


REGISTER_RECORD = "DEFINITION_VERSIONS"


def is_register_file(path: str) -> bool:
    """A brick's definition register: ``src/.../*definitions.py``, ``definition_versions.py`` or ``definitions.json``."""
    name = path.rsplit("/", 1)[-1]
    return path.startswith("src/") and (name.endswith("definitions.py") or name == "definitions.json"
                                        or name == "definition_versions.py")


class Graph:
    def __init__(self, doc_modules: re.Pattern | None = DOC_MODULES, dynamic: bool = False,
                 records: list[dict] | None = None) -> None:
        self.doc_modules = doc_modules
        self.with_dynamic = dynamic
        self.records = records or []  # recorded calls (graph.calls), read with ``dynamic`` only
        self.record_notes: list[dict] = []
        self.heads: dict[str, str] = {}  # brick -> the commit read, or checked out where it was read
        self.dynamic: dict[str, dict[str, DynamicEdge]] = defaultdict(dict)  # edges GR3 adds (--dynamic)
        self.mechanisms: dict[str, dict[str, DynamicEdge]] = defaultdict(dict)  # GR3's labels on static edges
        self.dynamic_stats: dict[str, dict[str, int]] = {}
        self.called: dict[str, list[tuple[str, str, int]]] = defaultdict(list)
        """src -> (outcome, what is called, how often): the external names too, which are no edges."""
        self.left: dict[str, Counter] = defaultdict(Counter)  # src -> name -> references no edge stands for
        self._dynamic_facts: dict[str, dict] = {}
        self._dynamic_data: dict[str, dict] = {}
        self.nodes: dict[str, Node] = {}
        self.edges: dict[str, dict[str, str]] = defaultdict(dict)  # src -> dst -> kind
        self.modules: dict[str, Module] = {}
        self.weak: dict[str, Counter] = defaultdict(Counter)  # src -> method name -> count
        self.ref_stats: dict[str, Counter] = defaultdict(Counter)  # brick -> outcome -> count
        self.bricks: list[str] = []
        self.not_used: list[str] = []  # folders left out: their name or package was read already
        self._packages: dict[str, str] = {}  # package -> the brick it was read from
        self.revisions: dict[str, str] = {}
        self.data_files: dict[str, dict[str, str]] = {}  # brick -> path -> blob (non-Python files)
        self._methods: dict[str, list[str]] = defaultdict(list)
        self.code_edges: dict[str, set[str]] = defaultdict(set)  # src -> constants it passes as a code
        self.key_edges: dict[str, set[str]] = defaultdict(set)  # src -> constants it writes as a header

    # ------------------------------------------------------------------ building

    def add_brick(self, tree, cache: FactCache) -> None:
        files = tree.files()
        name = tree.name
        packages = {pkg: path.as_posix() for pkg, path in find_packages(Path(""), files).items()}
        twice = sorted(p for p in packages if p in self._packages)
        if name in self.bricks or twice:
            why = f"a folder named {name} was" if name in self.bricks else (
                f"its package {twice[0]} was read from {self._packages[twice[0]]}, which was")
            self.not_used.append(f"{tree.folder} ({why} given first)")
            return
        self._packages.update(dict.fromkeys(packages, name))
        self.bricks.append(name)
        self.revisions[name] = tree.label
        self.heads[name] = tree.rev
        wanted = [(rel, blob) for rel, blob in files.items() if rel.endswith((".py", ".ipynb"))]
        tree.prefetch([b for _, b in wanted if b])
        self.data_files[name] = {rel: blob for rel, blob in files.items()
                                 if not rel.endswith((".py", ".ipynb"))}
        if self.with_dynamic:
            self._dynamic_data[name] = read_data(tree, files)
        for rel, blob in wanted:
            dotted, is_pkg = _module_name(rel, packages)
            key = dotted or f"{name}/{rel}"
            area = _area(rel, packages)
            if rel.endswith(".ipynb"):
                args = (blob, key, False, lambda rel=rel, blob=blob: _notebook_source(tree.read(rel, blob)))
            else:
                args = (blob, dotted or "", is_pkg, lambda rel=rel, blob=blob: tree.read(rel, blob))
            facts = cache.get(*args)
            self.modules[key] = Module(key, name, rel, area, bool(dotted), facts)
            if self.with_dynamic:
                self._dynamic_facts[key] = cache.get(*args, dynamic_facts, f"dynamic {DYNAMIC_FACTS_VERSION}.{FACTS_VERSION}")
            for scope in facts["scopes"]:
                nid = f"{key}:{scope['qual']}"
                node = Node(nid, name, area, rel, scope["qual"], scope["kind"], scope["line"],
                            scope["end"], scope["hash"], scope["keys"], scope["codes"],
                            scope["files"], scope["writes"], scope.get("strings", []), scope["work"],
                            scope["doc"], scope["more"], scope["signature"], scope["unnamed"])
                self.nodes[nid] = self.nodes[nid].joined(node) if nid in self.nodes else node
                if scope["kind"] == "method":
                    self._methods[scope["qual"].rsplit(".", 1)[-1]].append(nid)

    def link(self) -> None:
        """Resolve every reference of every scope into edges."""
        self._dotted = {m.key: m for m in self.modules.values() if m.importable}
        for mod in self.modules.values():
            scopes = {s["qual"]: s for s in mod.facts["scopes"]}
            for scope in mod.facts["scopes"]:
                src = f"{mod.key}:{scope['qual']}"
                stats = self.ref_stats[mod.brick]
                if scope["kind"] == "class":
                    for meth in INIT_METHODS:
                        target = f"{mod.key}:{scope['qual']}.{meth}"
                        if target in self.nodes:
                            self.edges[src][target] = "init"
                for refs, into in (("code_refs", self.code_edges), ("key_refs", self.key_edges)):
                    for dotted in scope.get(refs, []):
                        outcome, target = self._resolve_ref(mod, scopes, scope, dotted)
                        if outcome in ("internal", "cross-brick") and self.nodes[target].kind == "constant":
                            into[src].add(target)
                self.called[src] += [("weak", name, n) for name, n in scope["work"]["chained"].items()]
                for dotted, how in scope["refs"]:
                    outcome, target = self._resolve_ref(mod, scopes, scope, dotted)
                    stats[outcome] += 1
                    if outcome == "unknown" and not self.with_dynamic:
                        self.left[src][target.rpartition(".")[2]] += 1
                    if times := scope["work"]["calls"].get(dotted):
                        self.called[src].append((outcome, target, times))
                    if outcome == "weak":
                        self.weak[src][target] += 1
                    elif outcome in ("internal", "cross-brick") and target != src:
                        if self.edges[src].get(target) != "call":
                            self.edges[src][target] = how
        if self.with_dynamic:
            from .calls import place
            calls, self.record_notes = place(self.records, self)
            linker = Linker(self, self._dynamic_facts, self._dynamic_data, calls)
            linker.link()
            self.dynamic_stats = {brick: linker.stats(brick) for brick in self.bricks}
        else:
            for src, names in self.weak.items():
                self.left[src].update({name: n for name, n in names.items() if name in self._methods})

    # ------------------------------------------------------------------ resolution

    def _resolve_ref(self, mod: Module, scopes: dict, scope: dict, dotted: str) -> tuple[str, str]:
        parts = dotted.split(".")
        head, rest = parts[0], parts[1:]
        qual = scope["qual"]
        # enclosing function scopes, innermost first: nested defs, then imports, then locals
        chain = qual.split(".")
        for i in range(len(chain), 0, -1):
            enclosing = scopes.get(".".join(chain[:i]))
            if i == len(chain) and "kind" in scope:  # of a name defined twice, ``scopes`` keeps the last only
                enclosing = scope
            if enclosing is None or enclosing["kind"] in ("class", "constant", "module"):
                continue
            if head in enclosing["nested"]:
                return self._finish(mod, f"{mod.key}:{'.'.join(chain[:i])}.{head}", rest)
            if head in enclosing["imports"]:
                return self._resolve_dotted(enclosing["imports"][head], rest, mod.brick)
            if head in ("self", "cls") and enclosing["kind"] == "method" and rest:
                klass = ".".join(chain[: i - 1]) if i > 1 else ""
                found = self._method(mod, klass, rest[0])
                if found:
                    return self._finish(mod, found, rest[1:], method=True)
                if len(rest) > 1:  # ``self.x.m()``: x's type from the class's attributes
                    attr_type = self._attr_type(mod, klass, rest[0])
                    if attr_type:
                        outcome, target = self._typed(attr_type[0], {}, {"types": {"x": attr_type[1]},
                                                                         "imports": {}}, "x", rest[1:])
                        if outcome:
                            return self._outcome(mod, target)
                return "weak", rest[-1]
            if head in enclosing.get("types", {}) and rest:
                outcome, target = self._typed(mod, scopes, enclosing, head, rest)
                if outcome:
                    return outcome, target
            if head in enclosing["locals"]:
                return ("weak", rest[-1]) if rest else ("local", "")
        facts = mod.facts
        if head in facts["defs"]:
            return self._finish(mod, f"{mod.key}:{head}", rest)
        if head in facts["imports"]:
            return self._resolve_dotted(facts["imports"][head], rest, mod.brick)
        for star, target in facts["imports"].items():
            if star.startswith("*"):
                outcome, node = self._resolve_dotted(target, [head, *rest], mod.brick)
                if outcome in ("internal", "cross-brick"):
                    return outcome, node
        if not mod.importable:
            # a test or tool imports a sibling helper by bare name (``from run_fixtures import x``)
            pass
        if head in BUILTINS:
            return "external", ".".join(parts)
        return ("weak", rest[-1]) if rest else ("unknown", head)

    def _typed(self, mod: Module, scopes: dict, scope: dict, head: str, rest: list[str]) -> tuple[str, str]:
        """``x.m`` where ``x = K(...)`` or ``x: K`` in the scope: ``K.m`` if K is a class the graph has."""
        type_name = scope["types"][head]
        first, _, more = type_name.partition(".")
        if first in scope["imports"]:  # imported inside the function
            outcome, target = self._resolve_dotted(scope["imports"][first], more.split(".") if more else [],
                                                   mod.brick)
        else:
            outcome, target = self._resolve_ref(mod, scopes, {"qual": "<module>", "kind": "module"}, type_name)
        if outcome in ("internal", "cross-brick") and self.nodes[target].kind in ("function", "method"):
            # ``x = make(...)`` with ``def make(...) -> K``: x is a K
            fmod = self.modules[target.rpartition(":")[0]]
            fscope = next((sc for sc in fmod.facts["scopes"] if sc["qual"] == self.nodes[target].qual), None)
            if fscope and fscope.get("returns"):
                outcome, target = self._resolve_ref(fmod, {}, {"qual": "<module>", "kind": "module"},
                                                    fscope["returns"])
        if outcome not in ("internal", "cross-brick") or self.nodes[target].kind != "class":
            return "", ""
        kmod, _, kqual = target.rpartition(":")
        found = self._method(self.modules[kmod], kqual, rest[0])
        if not found:
            return "", ""
        return self._finish(mod, found, rest[1:], method=True)

    def _finish(self, mod: Module, nid: str, rest: list[str], method: bool = False) -> tuple[str, str]:
        """``nid`` is a scope; ``rest`` attributes on it (a class method, a nested name)."""
        node = self.nodes.get(nid)
        if node is None:
            return "unknown", nid
        if rest and node.kind == "class":
            found = self._method(self.modules[nid.rsplit(":", 1)[0]], node.qual, rest[0])
            if found:
                nid, rest = found, rest[1:]
        # ``CONST.attr`` and ``f.attr`` (``f.cache_clear``): the constant or the function is what is read
        return self._outcome(mod, nid)

    def _outcome(self, mod: Module, nid: str) -> tuple[str, str]:
        return ("internal" if self.nodes[nid].brick == mod.brick else "cross-brick"), nid

    def _attr_type(self, mod: Module, klass: str, attr: str, seen: set | None = None):
        """(module, dotted type) of ``klass``'s attribute ``attr``, searching base classes."""
        seen = seen or set()
        if (mod.key, klass) in seen:
            return None
        seen.add((mod.key, klass))
        info = mod.facts["classes"].get(klass)
        if not info:
            return None
        if attr in info.get("attrs", {}):
            return mod, info["attrs"][attr]
        for base in info["bases"]:
            bparts = base.split(".")
            if bparts[0] in mod.facts["defs"]:
                found = self._attr_type(mod, base, attr, seen)
            elif bparts[0] in mod.facts["imports"]:
                outcome, target = self._resolve_dotted(mod.facts["imports"][bparts[0]], bparts[1:], mod.brick)
                if outcome not in ("internal", "cross-brick"):
                    continue
                bmod, _, bqual = target.rpartition(":")
                found = self._attr_type(self.modules[bmod], bqual, attr, seen)
            else:
                continue
            if found:
                return found
        return None

    def _method(self, mod: Module, klass: str, name: str, seen: set | None = None) -> str | None:
        """``klass.name`` in ``mod`` or in a base class the resolver can reach."""
        seen = seen or set()
        if (mod.key, klass) in seen:
            return None
        seen.add((mod.key, klass))
        nid = f"{mod.key}:{klass}.{name}"
        if nid in self.nodes:
            return nid
        info = mod.facts["classes"].get(klass)
        if not info:
            return None
        for base in info["bases"]:
            bparts = base.split(".")
            if bparts[0] in mod.facts["defs"]:
                found = self._method(mod, ".".join(bparts), name, seen)
            elif bparts[0] in mod.facts["imports"]:
                outcome, target = self._resolve_dotted(mod.facts["imports"][bparts[0]], bparts[1:], mod.brick)
                if outcome not in ("internal", "cross-brick"):
                    continue
                bmod, _, bqual = target.rpartition(":")
                found = self._method(self.modules[bmod], bqual, name, seen)
            else:
                continue
            if found:
                return found
        return None

    def _resolve_dotted(self, target: str, rest: list[str], brick: str, depth: int = 0) -> tuple[str, str]:
        parts = [p for p in target.split(".") if p] + list(rest)
        if not parts:
            return "unknown", target
        i = len(parts)
        while i > 0 and ".".join(parts[:i]) not in self._dotted:
            i -= 1
        if i == 0:
            return "external", ".".join(parts)
        mod = self._dotted[".".join(parts[:i])]
        remaining = parts[i:]
        if not remaining:
            nid = f"{mod.key}:<module>"
            return ("internal" if mod.brick == brick else "cross-brick"), nid
        name = remaining[0]
        facts = mod.facts
        if name in facts["defs"]:
            outcome, nid = self._finish(mod, f"{mod.key}:{name}", remaining[1:])
            if outcome in ("internal", "cross-brick"):
                return ("internal" if self.nodes[nid].brick == brick else "cross-brick"), nid
            return outcome, nid
        if name in facts["imports"] and depth < 20:
            return self._resolve_dotted(facts["imports"][name], remaining[1:], brick, depth + 1)
        if depth < 20:
            for star, starget in facts["imports"].items():
                if star.startswith("*"):
                    outcome, nid = self._resolve_dotted(starget, remaining, brick, depth + 1)
                    if outcome in ("internal", "cross-brick"):
                        return outcome, nid
        return "unknown", ".".join(parts)

    # ------------------------------------------------------------------ queries

    def unparsed(self, area: str = "") -> list[str]:
        """The files that do not parse (or are not text), of one ``area`` or all: none of their code is in the graph."""
        return sorted(unparsed_name(m.brick, m.file, m.facts) for m in self.modules.values()
                      if "error" in m.facts and area in ("", m.area))

    def is_register(self, nid: str) -> bool:
        """The ``DEFINITION_VERSIONS`` record of a brick's definition register: its keys name features."""
        node = self.nodes[nid]
        return node.kind == "constant" and node.qual == REGISTER_RECORD and is_register_file(node.file)

    def is_doc(self, nid: str) -> bool:
        """A constant of a documentation module (glossary, catalogue): neither a seed nor a producer."""
        node = self.nodes[nid]
        if self.doc_modules is None or node.kind != "constant" or node.area != "src":
            return False
        module = nid.rsplit(":", 1)[0].rsplit(".", 1)[-1]
        return bool(self.doc_modules.search(module))

    def callers(self) -> dict[str, dict[str, str]]:
        rev: dict[str, dict[str, str]] = defaultdict(dict)
        for src, dsts in self.edges.items():
            for dst, kind in dsts.items():
                rev[dst][src] = kind
        return rev

    def outputs(self) -> dict[str, dict]:
        """``kind:name`` -> producers: the src scopes that write it (directly or via a constant).

        Kinds: ``key`` (a table column or record field), ``code`` (a refusal or warning code),
        ``file`` (a file name the scope writes; a name it only reads is not an output).
        """
        # a WORD_WORD string that names a constant holding something else (``getattr(m, "EFFECT_CAP")``,
        # a register row) is a name, not a code; ``CODE = "CODE"`` stays a code
        named = defaultdict(set)
        for n in self.nodes.values():
            if n.kind == "constant":
                named[n.qual].update(n.strings)
        out: dict[str, dict] = defaultdict(lambda: {"producers": {}, "brick": "", "bricks": set()})
        for node in self.nodes.values():
            if node.area != "src":
                continue
            if node.kind == "constant":
                # a constant writes nothing: its dict keys and strings (a spelling map, a set of codes, a
                # sub-table layout) become outputs only through a scope that writes them (below). The one
                # exception is a definition register, whose keys are the features it versions.
                for k in node.keys if self.is_register(node.id) else ():
                    entry = out[f"key:{k}"]
                    entry["producers"].setdefault(node.id, "register")
                    entry["brick"] = entry["brick"] or node.brick
                    entry["bricks"].add(node.brick)
                continue
            items = [("key", k, "literal") for k in node.keys]
            items += [("code", c, "literal") for c in node.codes]
            writes = node.writes or any(self.nodes[d].writes for d in self.edges.get(node.id, {}))
            if writes:
                how = "literal" if node.writes else "literal, written by a callee"
                items += [("file", f, how) for f in node.files]
            # through a constant the scope reads: only what the scope *writes* with it
            for dst, kind in self.edges.get(node.id, {}).items():
                target = self.nodes[dst]
                if target.kind != "constant" or target.area != "src" or self.is_doc(dst):
                    continue
                single = len(target.strings) == 1
                passed_as_code = dst in self.code_edges.get(node.id, ())
                written_header = dst in self.key_edges.get(node.id, ())
                for s in target.strings:
                    if single and (CODE_RE.match(s) or passed_as_code):
                        items.append(("code", s, "constant " + target.qual))
                    elif writes and s in target.files:
                        items.append(("file", s, "constant " + target.qual))
                    elif written_header and _key_ok(s):
                        items.append(("key", s, "constant " + target.qual))
            for kind, name, how in items:
                if kind == "code" and name in named and name not in named[name]:
                    continue
                entry = out[f"{kind}:{name}"]
                entry["producers"].setdefault(node.id, how)
                entry["brick"] = entry["brick"] or node.brick
                entry["bricks"].add(node.brick)
        return dict(out)

    def summary(self) -> dict:
        per: dict[str, dict] = {}
        outputs = self.outputs()
        for brick in self.bricks:
            nodes = [n for n in self.nodes.values() if n.brick == brick]
            kinds = Counter(n.kind for n in nodes if n.kind in ("function", "method", "class"))
            src_nodes = [n for n in nodes if n.area == "src"]
            internal = cross_out = 0
            for n in nodes:
                for dst in self.edges.get(n.id, {}):
                    if self.nodes[dst].brick == brick:
                        internal += 1
                    else:
                        cross_out += 1
            stats = Counter(self.ref_stats[brick])
            weak_known = sum(c for n in nodes for m, c in self.weak.get(n.id, {}).items() if m in self._methods)
            stats["weak (a method of that name exists)"] = weak_known
            stats["weak (no such method in the bricks)"] = stats["weak"] - weak_known
            resolvable = stats["internal"] + stats["cross-brick"] + weak_known + stats["unknown"]
            per[brick] = {
                "revision": self.revisions.get(brick, ""),
                "files": len({n.file for n in nodes}),
                "scopes": len(nodes),
                "functions": kinds["function"] + kinds["method"],
                "classes": kinds["class"],
                "src_scopes": len(src_nodes),
                "edges": internal,
                "cross_brick_edges_out": cross_out,
                "refs": dict(stats),
                "unresolved_share": round((weak_known + stats["unknown"]) / resolvable, 3)
                if resolvable else 0.0,
                "outputs": dict(Counter(k.split(":", 1)[0] for k, v in outputs.items() if brick in v["bricks"])),
            }
        return per

    def dynamic_summary(self) -> dict:
        """What ``--dynamic`` adds: per brick the unresolved share before and after, and the edges by kind."""
        share = {}
        for brick in self.bricks:
            s, share[brick] = self.dynamic_stats[brick], {}
            for scope, prefix in (("brick", ""), ("package", "package ")):
                n = {k: s.get(prefix + k, 0) for k in (
                    "static", *(f"{a} {b}" for a in ("weak", "unknown", "chain") for b in (
                        "typed", "data", "external", "local", "module_name", "name_only", "recorded", "left")))}
                gap = sum(v for k, v in n.items() if k.startswith(("weak", "unknown")))
                total = n["static"] + gap
                left, guess = n["weak left"] + n["unknown left"], n["weak name_only"]
                chains = sum(v for k, v in n.items() if k.startswith("chain"))
                share[brick][scope] = {
                    "references": total, "before": round(gap / total, 4) if total else 0.0,
                    "after": round((left + guess) / total, 4) if total else 0.0,
                    "typed": n["weak typed"], "own data": n["weak data"], "external": n["weak external"],
                    "module names": n["unknown module_name"],
                    "recorded": n["weak recorded"] + n["unknown recorded"], "guessed by name": guess, "left": left,
                    "chained receivers": chains, "chained left": n["chain left"] + n["chain name_only"]}
            share[brick]["computed"] = {k: v for k, v in s.items() if k.startswith("computed")}
            share[brick]["calls"] = {k: v for k, v in s.items() if k.startswith("recorded")}
        kinds: dict[str, Counter] = defaultdict(Counter)
        for origin, table in (("dynamic", self.dynamic), ("label on a static edge", self.mechanisms)):
            for src, found in table.items():
                for e in found.values():
                    kinds[f"{origin}: {e.kind} ({e.confidence})"]["all"] += 1
                    kinds[f"{origin}: {e.kind} ({e.confidence})"]["package"] += self.nodes[src].area == "src"
        return {"unresolved": share, "edges": {k: dict(v) for k, v in sorted(kinds.items())}}

    def to_json(self) -> dict:
        return {
            **({"dynamic": edge_rows(self)} if self.with_dynamic else {}),
            "bricks": self.bricks,
            "revisions": self.revisions,
            "nodes": {nid: {k: v for k, v in vars(n).items() if k not in ("id", "work", "doc", "more", "signature")
                             and v not in ([], "", False)}
                      for nid, n in sorted(self.nodes.items())},
            "edges": {src: dict(sorted(d.items())) for src, d in sorted(self.edges.items()) if d},
            "outputs": {k: {"bricks": sorted(v["bricks"]), "producers": dict(sorted(v["producers"].items()))}
                        for k, v in sorted(self.outputs().items())},
        }


def _module_name(rel: str, packages: dict[str, str]) -> tuple[str | None, bool]:
    if not rel.endswith(".py"):
        return None, False
    for pkg, folder in packages.items():
        if rel.startswith(folder + "/"):
            parts = [pkg, *rel[len(folder) + 1:-3].split("/")]
            if not all(p.isidentifier() for p in parts):
                return None, False
            if parts[-1] == "__init__":
                return ".".join(parts[:-1]), True
            return ".".join(parts), False
    return None, False


def _area(rel: str, packages: dict[str, str]) -> str:
    if any(rel.startswith(folder + "/") for folder in packages.values()):
        return "src"
    head = rel.split("/", 1)[0] if "/" in rel else ""
    if head in ("tests", "test"):
        return "tests"
    if head in ("tools", "notebooks", "docs", "scripts", "benchmarks", "examples"):
        return head
    if rel.endswith(".ipynb"):
        return "notebooks"
    return "other"


def _notebook_source(data: bytes) -> bytes:
    try:
        cells = json.loads(data.decode("utf-8-sig")).get("cells", [])
    except (ValueError, UnicodeDecodeError, AttributeError):
        return b"("  # recorded as a file that does not parse
    chunks = []
    for cell in cells:
        if isinstance(cell, dict) and cell.get("cell_type") == "code":
            text = cell_source(cell)
            try:
                ast.parse(text)
            except SyntaxError:
                continue  # a cell that does not parse is left out, as GR1 does
            chunks.append(text)
    return "\n\n".join(chunks).encode("utf-8")


def unparsed_name(brick: str, file: str, facts: dict) -> str:
    return f"{brick}/{file} ({facts['error']})"


def warn_unparsed(files: list[str]) -> None:
    """One line on stderr that names the files left out (:meth:`Graph.unparsed`); nothing when there are none."""
    if files:
        print(f"{len(files)} file(s) that do not parse are left out: {', '.join(files)}", file=sys.stderr)


def warn_not_used(folders: list[str]) -> None:
    """One line on stderr for each folder left out (:attr:`Graph.not_used`)."""
    for folder in folders:
        print(f"not read: {folder}", file=sys.stderr)


def build(trees, cache: FactCache | None = None, doc_modules: re.Pattern | None = DOC_MODULES,
          dynamic: bool = False, records: list[dict] | None = None) -> Graph:
    """The linked graph of ``trees``; ``dynamic`` adds GR3's edges (:mod:`graph.dynamic_edges`), with those of
    ``records`` of calls (:mod:`graph.calls`)."""
    graph = Graph(doc_modules, dynamic, records)
    cache = cache or FactCache()
    for tree in trees:
        graph.add_brick(tree, cache)
    graph.link()
    return graph
