"""GR3: the calls GR2's static scan cannot see, added to GR2's graph (``impact_graph.py --dynamic``).

GR2 links a scope to every name it reads and counts the rest: ``obj.method()`` on an object of
unknown class is a *weak* reference. This module works on that same graph (its nodes, its resolver,
its cache; there is no second index) and adds edges of three sorts:

- **typed**: the class of ``obj`` follows from the bindings of :mod:`graph.dynamic_facts`
  (annotations, constructors, return values, containers, ``with``, ``for``, ``isinstance``, pytest
  fixtures, the arguments call sites pass), so ``obj.method`` is a known method or property;
- **mechanisms**: overrides, special methods, framework hooks, registries, entry points and their
  loaders, hook strings, ``getattr`` by name, fixtures, files one brick reads and another writes;
- **guesses** (``low``): the receiver stays unknown but one method of the bricks has that name.

Every edge has an origin. GR2's edges keep their kinds (``call``, ``load``, ``init``: *static*); an
edge added here has the kind ``dynamic:<kind>`` (:data:`KINDS`), so no static edge is ever replaced.
``Graph.dynamic[src][dst]`` holds its confidence, line and carrier. A function that is handed over
(``pool.submit(f)``, a dispatch table entry) is already a static ``load`` edge from the scope that
names it: there the mechanism is a *label* on the static edge (``Graph.mechanisms``), not a new edge.

What stays unresolved is counted by reason, never guessed silently (:func:`Linker.stats`).
"""

from __future__ import annotations

import ast
import builtins
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from public_imports import entry_point_groups  # GR1 reads the same declarations

from .dynamic_facts import HOOK_STRING

PREFIX = "dynamic:"
KINDS = {
    "typed": "a method called or named on an object whose class was inferred",
    "property": "a property read on an object whose class was inferred (or on self)",
    "super": "super().method()",
    "override": "a base class's method -> the method that overrides it (virtual dispatch)",
    "dunder": "a class -> a special method the language calls (__len__, __enter__, __eq__ ...)",
    "framework_hook": "a class or module -> a method or function its framework calls by name",
    "callback": "a function registered with an event source (on_click, observe, atexit.register ...)",
    "executor": "a function run by a thread, process or executor",
    "higher_order": "a function passed to one that calls it (map, sorted(key=), partial, default_factory)",
    "callable_arg": "a function of the bricks passed to any other call",
    "dispatch": "a function in a table (dict, list, tuple)",
    "registry": "a table or singledispatch function -> a function a decorator registers in it",
    "getattr": "getattr(module_or_object, name): a constant name, or every member with an f-string's prefix",
    "import_module": "import_module of a constant name",
    "import_string": "a 'package.module:function' string in the code or in a package data file",
    "plugin_loader": "a function that loads an entry-point group -> the group",
    "entry_point": "an entry-point group -> the object a brick declares in it",
    "fixture": "a test or fixture -> the pytest fixture it names as a parameter",
    "beside": "a test, tool or notebook -> a scope of a file it imports from its own folder",
    "module_name": "a name a module binds in a tuple, a loop or a with -> that module's body",
    "file_read": "a scope that names a file only another brick ships or writes -> that file or its writer",
    "recorded": "a call the brick's own tests made (tools/record_calls.py), which nothing else explains",
    "name_only": "a method of unknown receiver whose compound name only one method of the bricks has",
}
"""Every dynamic kind. ``via`` on an edge names the call, table, class or file that carries it."""

FRAMEWORK_BASES: dict[str, tuple[frozenset[str], tuple[str, ...]]] = {
    "logging.Filter": (frozenset({"filter"}), ()),
    "logging.Handler": (frozenset({"emit", "flush", "close", "handle", "handleError", "format"}), ()),
    "logging.StreamHandler": (frozenset({"emit", "flush", "close", "handle", "format"}), ()),
    "logging.Formatter": (frozenset({"format", "formatTime", "formatException", "formatStack"}), ()),
    "logging.LoggerAdapter": (frozenset({"process"}), ()),
    "ast.NodeVisitor": (frozenset({"generic_visit", "visit"}), ("visit_",)),
    "ast.NodeTransformer": (frozenset({"generic_visit", "visit"}), ("visit_",)),
    "json.JSONEncoder": (frozenset({"default", "encode", "iterencode"}), ()),
    "threading.Thread": (frozenset({"run"}), ()),
    "multiprocessing.Process": (frozenset({"run"}), ()),
    "html.parser.HTMLParser": (frozenset(), ("handle_",)),
    "argparse.HelpFormatter": (frozenset(), ("_",)),
    "argparse.ArgumentParser": (frozenset({"error", "exit", "print_help", "format_help"}), ()),
    "unittest.TestCase": (frozenset({"setUp", "tearDown", "setUpClass", "tearDownClass"}), ("test",)),
    "enum.Enum": (frozenset({"_missing_", "_generate_next_value_"}), ()),
    "string.Formatter": (frozenset({"get_value", "format_field", "convert_field"}), ()),
    "traitlets.HasTraits": (frozenset(), ("_observe_", "_validate_", "_default_")),
    "torch.nn.Module": (frozenset({"forward", "extra_repr", "reset_parameters"}), ()),
    "torch.autograd.Function": (frozenset({"forward", "backward"}), ()),
}
"""A base class from outside the bricks -> the methods (and name prefixes) it calls itself."""

CONSTRUCTORS = ("__init__", "__post_init__", "__new__", "__call__")
SEQUENCES = frozenset({
    "list", "set", "frozenset", "tuple", "List", "Set", "FrozenSet", "Sequence", "MutableSequence", "Iterable",
    "Iterator", "Collection", "Container", "Generator", "AbstractSet", "MutableSet", "deque", "Deque", "KeysView",
    "ValuesView", "Reversible", "AsyncIterable", "AsyncIterator", "AsyncGenerator"})
MAPPINGS = frozenset({"dict", "Dict", "Mapping", "MutableMapping", "defaultdict", "OrderedDict", "DefaultDict",
                      "MappingProxyType", "Counter", "ChainMap"})
UNKNOWN_CALLS = frozenset({
    "getattr", "vars", "globals", "locals", "eval", "exec", "__import__", "importlib.import_module",
    "importlib.util.module_from_spec", "runpy.run_path", "pickle.load", "pickle.loads", "joblib.load",
    "copy.replace", "object", "inspect.getattr_static", "importlib.metadata.EntryPoint.load"})
"""External calls that can give back an object of the bricks the reader cannot name."""
SAME_AS_ARGUMENT = frozenset({"copy.copy", "copy.deepcopy", "dataclasses.replace", "functools.partial",
                              "functools.wraps", "weakref.proxy", "contextlib.closing"})
TO_SEQUENCE = frozenset({"list", "set", "frozenset", "tuple", "sorted", "reversed", "iter", "filter",
                         "itertools.chain", "collections.deque", "itertools.islice", "tqdm.tqdm",
                         "tqdm.auto.tqdm", "concurrent.futures.as_completed"})
RUNS_A_FUNCTION = frozenset({"map", "imap", "imap_unordered", "starmap", "submit"})
"""``pool.map(f, items)`` gives what ``f`` gives, whatever ``pool`` is."""
DATA_SUFFIXES = (".json", ".jsonl", ".toml", ".csv", ".tsv", ".parquet", ".yaml", ".yml")
"""The files :meth:`Linker._files` follows from one brick to another (not pages and pictures)."""
MAX_NESTING = 4
MAX_DEPTH = 70
MAX_CALL_SITES = 40
MAX_ROUNDS = 12
"""How often a cycle of inferred values is recomputed; it settles in two or three rounds."""
ENTRY_POINT = "importlib.metadata.EntryPoint"
GROUP_KIND = "entry-point group"

NO_CYCLE = sys.maxsize
UNKNOWN = ("?",)
EXTERNAL = ("E", "")
Types = frozenset
NOTHING: Types = frozenset()
ANY: Types = frozenset({UNKNOWN})
OUT: Types = frozenset({EXTERNAL})


@dataclass(frozen=True)
class DynamicEdge:
    kind: str
    confidence: str
    """``high``: this mechanism makes the call; ``medium``: one of several possible classes, or a
    heuristic; ``low``: matched by name only."""
    via: str
    line: int


def _raised(name: str) -> type | None:
    """The built-in exception class of that name."""
    found = getattr(builtins, name, None)
    return found if isinstance(found, type) and issubclass(found, BaseException) else None


def _nesting(types: Types) -> int:
    depth = 0
    for t in types:
        for part in t[1:]:
            if isinstance(part, frozenset):
                depth = max(depth, 1 + _nesting(part))
            elif isinstance(part, tuple):
                depth = max([depth, *(1 + _nesting(p) for p in part if isinstance(p, frozenset))])
    return depth


def _list(types: Types) -> Types:
    return frozenset({("L", types if _nesting(types) < MAX_NESTING else ANY)})


class Linker:
    """Adds the dynamic edges to a linked :class:`graph.build.Graph`.

    Types are tuples: ``("I", class)`` an instance, ``("C", class)`` the class, ``("F", function)``,
    ``("M", module)``, ``("E", name)`` something from outside the bricks, ``("L", types)`` a sequence,
    ``("T", (types, ...))`` a tuple, ``("D", keys, values)`` a mapping
    (a literal's has a fourth part, ``((text key, types), ...)``), ``("W", types)`` a context
    manager giving those, ``("R", types)`` a callable returning those, ``("S", ((name, types), ...))`` a
    namespace, ``("?",)`` unknown. A value's types are a set: every binding of a name counts.
    """

    def __init__(self, graph, facts: dict[str, dict], data: dict[str, dict], calls: dict | None = None) -> None:
        self.g = graph
        self.facts = facts
        self.data = data  # brick -> {"projects": {file: text}, "files": {rel: (blob, text)}}
        self.static = {key: {s["qual"]: s for s in m.facts["scopes"]} for key, m in graph.modules.items()}
        self.calls = calls or {}  # caller -> callee -> "direct" or "through" (graph.calls)
        self.memo: dict = {}
        self.busy: dict[tuple, int] = {}  # values being computed -> their depth
        self.partial: dict[tuple, Types] = {}  # inside an open cycle: the last round's values
        self.round: dict[tuple, tuple[Types, int]] = {}  # and this round's, with the depth they hang on
        self.low = NO_CYCLE
        self.changes = 0
        self.depth = 0
        self.counts: dict[str, Counter] = defaultdict(Counter)
        self.sites: dict[str, list] = defaultdict(list)
        self.fixtures: dict[str, dict[str, str]] = {}
        self.imports: dict[str, set[str]] = defaultdict(set)
        self.children: dict[str, list[str]] = defaultdict(list)
        self.by_file: dict[tuple[str, str], list[str]] = defaultdict(list)
        for key, m in graph.modules.items():
            if not m.importable and key.endswith(".py"):
                self.by_file[(m.brick, key.rpartition("/")[2][:-3])].append(key)
        self.fields = Counter(name for f in facts.values() for c in f["classes"].values() for name in c["fields"])

    # ------------------------------------------------------------------ edges

    def add(self, src: str, dst: str, kind: str, confidence: str, via: str, line: int = 0) -> None:
        """A new edge; or, when GR2 has the pair, the mechanism's label on GR2's edge."""
        g = self.g
        if src == dst or src not in g.nodes or dst not in g.nodes:
            return
        edge = DynamicEdge(kind, confidence, via, line)
        have = g.edges.get(src, {}).get(dst)
        if have is not None and not have.startswith(PREFIX):
            if kind not in ("typed", "property", "super", "name_only", "beside"):
                g.mechanisms[src].setdefault(dst, edge)
            return
        rank = {"high": 0, "medium": 1, "low": 2}
        old = g.dynamic[src].get(dst)
        if old is None or rank[confidence] < rank[old.confidence]:
            g.dynamic[src][dst] = edge
            g.edges[src][dst] = PREFIX + kind

    def link(self) -> None:
        limit = sys.getrecursionlimit()
        sys.setrecursionlimit(max(limit, 20000))
        try:
            self._data_nodes()
            self._find_fixtures()
            self._call_sites()
            for mod in self.g.modules.values():
                for scope in mod.facts["scopes"]:
                    self._references(mod, scope)
                    self._marks(mod, scope)
                self._classes(mod)
                self._decorated(mod)
            self._protocols()
            self._entry_points()
            self._files()
            self._recorded()
        finally:
            sys.setrecursionlimit(limit)

    # ------------------------------------------------------------------ names and values

    def _scope(self, key: str, qual: str) -> dict:
        return self.facts.get(key, {}).get("scopes", {}).get(qual, {})

    def _once(self, key: tuple, compute) -> Types:
        """Memoised. Values that depend on each other are recomputed together until none changes, and only
        then stored: a value read halfway through a cycle would depend on where the cycle was entered."""
        if key in self.memo:
            return self.memo[key]
        if key in self.busy:
            self.low = min(self.low, self.busy[key])
            return self.partial.get(key, NOTHING)
        if key in self.round:
            found, low = self.round[key]
            self.low = min(self.low, low)
            return found
        if self.depth > MAX_DEPTH:
            return ANY
        outer, start, here = self.low, len(self.round), self.depth
        self.busy[key] = here
        self.depth += 1
        try:
            for _ in range(MAX_ROUNDS):
                self.low, before = NO_CYCLE, self.changes
                found, low = frozenset(compute()), self.low
                if low == NO_CYCLE:
                    break
                if self.partial.get(key, NOTHING) != found:
                    self.partial[key] = found
                    self.changes += 1
                if low < here or self.changes == before:
                    break
                for inner in list(self.round)[start:]:
                    del self.round[inner]
        finally:
            del self.busy[key]
            self.depth -= 1
        self.low = min(outer, low) if low < here else outer
        if low < here:  # part of a cycle that is still open
            self.round[key] = (found, low)
            return found
        for inner in list(self.round)[start:]:
            self.memo[inner] = self.round.pop(inner)[0]
        self.memo[key] = found
        return found

    def node_type(self, nid: str) -> Types:
        """What a node of the graph is as a value."""
        node = self.g.nodes.get(nid)
        if node is None:
            return ANY
        if node.kind == "class":
            return frozenset({("C", nid)})
        if node.kind in ("function", "method"):
            return frozenset({("F", nid)})
        key, _, qual = nid.rpartition(":")
        if node.kind == "module":
            return frozenset({("M", key)})
        if node.kind == "constant":
            return self._once(("const", nid), lambda: self._any(key, qual, self._scope(key, qual).get("value", [])))
        return ANY

    def _any(self, key: str, qual: str, expressions) -> Types:
        out: set = set()
        for e in expressions:
            out |= self.value(key, qual, e)
        return frozenset(out)

    def dotted(self, key: str, target: str, rest: tuple = ()) -> Types:
        """An imported name: a scope of the bricks, a name a module binds, or something external."""
        g = self.g
        outcome, nid = g._resolve_dotted(target, list(rest), g.modules[key].brick)
        if outcome in ("internal", "cross-brick"):
            return self.node_type(nid)
        if outcome == "external":
            beside = self.beside(key, target)
            if beside is not None:
                types = frozenset({("M", beside[0])})
                for part in (*beside[1], *rest):
                    types = self.read(types, part)[0]
                return types
            return frozenset({("E", ".".join([target, *rest]))})
        return self.lazy(".".join([target, *rest]))[0]

    def beside(self, key: str, target: str) -> tuple[str, tuple] | None:
        """A test's or tool's import of a file next to it (``from run_fixtures import x``), which GR2 takes
        for a third-party package: (module, the rest of the name). The file's folder first, then the brick's
        root, then the only file of that name outside the package."""
        mod = self.g.modules[key]
        parts = target.split(".")
        if mod.importable or not parts[0] or parts[0] in sys.stdlib_module_names:
            return None
        folder = mod.file.rpartition("/")[0]
        for n in range(len(parts), 0, -1):
            path = "/".join(parts[:n])
            for base in (f"{folder}/" if folder else "", ""):
                for tail in (".py", "/__init__.py"):
                    found = f"{mod.brick}/{base}{path}{tail}"
                    if found in self.g.modules:
                        return found, tuple(parts[n:])
        same = self.by_file.get((mod.brick, parts[0]), [])
        return (same[0], tuple(parts[1:])) if len(same) == 1 else None

    def lazy(self, name: str) -> tuple[Types, str | None]:
        """``module.name`` GR2 does not know: bound in the module's body, or by its ``__getattr__``."""
        module, _, attr = name.rpartition(".")
        mod = self.g._dotted.get(module) or self.g.modules.get(module)
        if mod is None:
            return ANY, None
        if attr in self._scope(mod.key, "<module>").get("env", {}):
            return self.name(mod.key, "<module>", attr), f"{mod.key}:<module>"
        if "__getattr__" in mod.facts["defs"]:
            imports = self.static[mod.key]["__getattr__"]["imports"]
            found = self.dotted(mod.key, imports[attr]) if attr in imports else ANY
            return found, f"{mod.key}:__getattr__"
        if attr in ("__file__", "__name__", "__doc__", "__path__", "__version__"):
            return OUT, None
        return ANY, None

    def name(self, key: str, qual: str, name: str) -> Types:
        return self._once(("name", key, qual, name), lambda: self._name(key, qual, name))

    def _name(self, key: str, qual: str, name: str) -> Types:
        g, scopes, mod = self.g, self.static[key], self.g.modules[key]
        chain = qual.split(".")
        for i in range(len(chain), 0, -1):
            here = ".".join(chain[:i])
            static, facts = scopes.get(here), self._scope(key, here)
            if static is None:
                continue
            if static["kind"] in ("class", "constant", "module"):
                if i == len(chain) and name in facts.get("env", {}) and here != "<module>":
                    return self._any(key, here, facts["env"][name])
                continue
            if name in static["nested"]:
                return self.node_type(f"{key}:{here}.{name}")
            if name in static["imports"]:
                return self.dotted(key, static["imports"][name])
            bound = facts.get("env", {}).get(name)
            params = {p[0]: p for p in facts.get("params", [])}
            if name in params or bound:
                out: set = set()
                if name in params:
                    out |= self._param(key, here, params[name], facts)
                if bound:
                    out |= self._any(key, here, bound)
                for ann in facts.get("narrow", {}).get(name, []):
                    out |= {t for t in self.annotation(key, here, ann) if t[0] == "I"}
                return frozenset(out)
            if name in static["locals"]:
                return ANY
        facts = mod.facts
        if name in facts["defs"]:
            return self.node_type(f"{key}:{name}")
        if name in facts["imports"]:
            return self.dotted(key, facts["imports"][name])
        env = self._scope(key, "<module>").get("env", {})
        if name in env:
            return self._any(key, "<module>", env[name])
        for star, target in facts["imports"].items():
            if star.startswith("*"):
                outcome, nid = g._resolve_dotted(target, [name], mod.brick)
                if outcome in ("internal", "cross-brick"):
                    return self.node_type(nid)
        if name in BUILTIN_NAMES:
            return frozenset({("E", name)})
        return ANY

    def _param(self, key: str, qual: str, param: list, facts: dict) -> Types:
        name, star, ann = param
        if facts.get("self", [None])[0] == name:
            klass = f"{key}:{qual.rpartition('.')[0]}"
            return frozenset({("C" if facts["self"][1] == "cls" else "I", klass)})
        found = self.annotation(key, qual, ann) if ann is not None else NOTHING
        if star == "*":
            return _list(found or ANY)
        if star == "**":
            return frozenset({("D", OUT, found or ANY)})
        if found and UNKNOWN not in found:
            return found
        out = set(found)
        if name in facts.get("cases", {}):
            return self.value(key, "<module>", facts["cases"][name])
        fixture = self.fixture(key, qual, name)
        if fixture is not None:
            return self.returned(fixture) if fixture else OUT
        for skey, squal, e in self.sites.get(f"{key}:{qual}|{name}", ()):
            out |= self.value(skey, squal, e)
        if name in facts.get("defaults", {}):
            out |= self.value(key, qual.rpartition(".")[0] or "<module>", facts["defaults"][name])
        return frozenset(out) or ANY

    def returned(self, nid: str) -> Types:
        """What calling a function gives (a fixture: what it returns or yields)."""
        return self._once(("ret", nid), lambda: self._returned(nid))

    def _returned(self, nid: str) -> Types:
        key, _, qual = nid.rpartition(":")
        facts = self._scope(key, qual)
        decorators = {d.rpartition(".")[2] for d in facts.get("decorators", [])}
        out = self.annotation(key, qual, facts["ann"]) if "ann" in facts else NOTHING
        if "contextmanager" in decorators or "fixture" in decorators:
            if out and UNKNOWN not in out and facts.get("yields"):
                out = self.elements(out)
            if not out or UNKNOWN in out:
                out = self._any(key, qual, facts.get("yields") or facts.get("returns", [])) or OUT
            return frozenset({("W", out)}) if "contextmanager" in decorators else out
        if out and UNKNOWN not in out:
            return out
        if facts.get("yields"):
            return _list(self._any(key, qual, facts["yields"]))
        found = self._any(key, qual, facts.get("returns", []))
        if not facts.get("returns"):
            return OUT  # returns None
        return found or ANY

    # -- annotations

    def annotation(self, key: str, qual: str, e: list) -> Types:
        op = e[0]
        if op == "0" or op == "x":
            return NOTHING if op == "0" else OUT
        if op == "q":
            try:
                from .dynamic_facts import expr
                return self.annotation(key, qual, expr(ast.parse(e[1], mode="eval").body))
            except SyntaxError:
                return ANY
        if op == "o" or op == "u":
            out: set = set()
            for part in e[1:] if op == "o" else e[1]:
                out |= self.annotation(key, qual, part)
            return frozenset(out)
        if op == "t" or op == "l":
            return frozenset(t for part in e[1] for t in self.annotation(key, qual, part))
        if op == "s":
            base = self._ann_name(key, qual, e[1])
            args = e[2][1] if e[2][0] == "t" else [e[2]]
            return self._generic(key, qual, base, args, e)
        if op in ("n", "a"):
            return self._generic(key, qual, self._ann_name(key, qual, e), None, e)
        return ANY

    def _ann_name(self, key: str, qual: str, e: list):
        """The class (or external name) an annotation names; a constant is not one (alias, TypeVar)."""
        if self._constant(key, qual, e):
            return ANY
        types = self.value(key, qual, e)
        return min((t for t in types if t[0] in ("C", "E")), default=types)

    def _generic(self, key: str, qual: str, base, args: list | None, e: list) -> Types:
        if isinstance(base, tuple) and base[0] == "C":
            return frozenset({("I", base[1])})
        if not isinstance(base, tuple):
            alias = self._alias(key, qual, e)
            return alias if alias is not None else ANY
        last = base[1].rpartition(".")[2]
        inner = [self.annotation(key, qual, a) for a in args or []]
        if last in ("Optional", "Annotated", "Final", "ClassVar", "Required", "NotRequired", "Union", "ReadOnly"):
            if last != "Union":
                inner = inner[:1]
            return frozenset(t for i in inner for t in i) or ANY
        if last == "tuple" or last == "Tuple":
            if args is None:
                return _list(ANY)
            if len(args) == 2 and args[1] in (["x"], ["?"]):
                return _list(inner[0])
            return frozenset({("T", tuple(inner))})
        if last in SEQUENCES or last in ("AbstractContextManager", "ContextManager"):
            found = inner[0] if inner else ANY
            return _list(found) if last in SEQUENCES else frozenset({("W", found)})
        if last in MAPPINGS:
            return frozenset({("D", inner[0] if inner else ANY, inner[1] if len(inner) > 1 else ANY)})
        if last == "Callable":
            return frozenset({("R", inner[-1])}) if inner else ANY
        if last in ("type", "Type") and inner:
            return frozenset(("C", t[1]) if t[0] == "I" else t for t in inner[0])
        if last in ("Any", "object", "ModuleType", "TypeVar", "Self", "Protocol", "Generic"):
            if last == "Self" and "." in qual:
                return frozenset({("I", f"{key}:{qual.rpartition('.')[0]}")})
            return ANY
        return frozenset({("E", base[1])})

    def _constant(self, key: str, qual: str, e: list) -> str | None:
        if e[0] != "n":
            return None
        outcome, nid = self.g._resolve_ref(self.g.modules[key], self.static[key], {"qual": qual}, e[1])
        known = outcome in ("internal", "cross-brick") and self.g.nodes[nid].kind == "constant"
        return nid if known else None

    def _alias(self, key: str, qual: str, e: list) -> Types | None:
        """``PathLike = str | Path`` used as an annotation: read the constant's value as one."""
        nid = self._constant(key, qual, e)
        if nid is None:
            return None
        akey, _, aqual = nid.rpartition(":")
        values = self._scope(akey, aqual).get("value", [])
        if not values or values[0][0] not in ("o", "s", "n", "a"):
            return None
        return self._once(("alias", nid), lambda: self.annotation(akey, aqual, values[0]))

    # -- expressions

    def value(self, key: str, qual: str, e: list) -> Types:
        op = e[0]
        if op in ("x", "q"):
            return OUT
        if op == "0":
            return NOTHING
        if op == "n":
            return self.name(key, qual, e[1])
        if op == "T":
            return self.annotation(key, qual, e[1])
        if op == "a":
            return self.read(self.value(key, qual, e[1]), e[2])[0]
        if op == "c":
            return self.call(key, qual, e)
        if op == "s":
            return self.item(self.value(key, qual, e[1]), e[3])
        if op == "l":
            return _list(frozenset(t for i in e[1] for t in (
                self.elements(self.value(key, qual, i[1])) if i[0] == "*" else self.value(key, qual, i))))
        if op == "t":
            parts = tuple(self.value(key, qual, i) for i in e[1])
            if any(i[0] == "*" for i in e[1]):
                return _list(frozenset(t for p in parts for t in p))
            return frozenset({("T", parts)}) if _nesting(frozenset({("T", parts)})) <= MAX_NESTING else _list(ANY)
        if op == "d":
            keys, each = self._any(key, qual, e[1]), [self.value(key, qual, v) for v in e[2]]
            values = frozenset(t for types in each for t in types)
            if _nesting(values) >= MAX_NESTING:
                return frozenset({("D", keys, ANY)})
            entries = tuple(sorted((k, each[n]) for k, n in e[3].items())) if len(e) > 3 else ()
            return frozenset({("D", keys, values, entries) if entries else ("D", keys, values)})
        if op == "u":
            return self._any(key, qual, e[1])
        if op in ("b", "o"):
            sides = self.value(key, qual, e[1]) | self.value(key, qual, e[2])
            kept = frozenset(t for t in sides if t[0] in ("L", "D", "?"))
            return kept or OUT
        if op == "i":
            return self.elements(self.value(key, qual, e[1]))
        if op == "*":
            return self.value(key, qual, e[1])
        if op == "k":
            return self.item(self.value(key, qual, e[1]), e[2])
        if op == "w":
            return self.entered(self.value(key, qual, e[1]))
        if op == "L":
            return frozenset({("R", self.value(key, qual, e[1]))})
        if op == "p":
            return self._lambda_argument(key, qual, e)
        return ANY

    def _lambda_argument(self, key: str, qual: str, e: list) -> Types:
        """What ``sorted(rows, key=lambda r: ...)`` passes to the lambda."""
        _, call, n = e
        last = call[1][-1] if call[1][0] in ("n", "a") else ""
        if last in ("sorted", "min", "max", "filter", "map", "groupby") and call[2]:
            index = n if last == "map" else 0
            return self.elements(self.value(key, qual, call[2][min(index, len(call[2]) - 1)]))
        if last == "sort" and call[1][0] == "a":
            return self.elements(self.value(key, qual, call[1][1]))
        function = self.value(key, qual, call[1])
        return OUT if function and all(t[0] == "E" for t in function) else ANY

    def elements(self, types: Types) -> Types:
        out: set = set()
        for t in types:
            if t[0] == "L":
                out |= t[1]
            elif t[0] == "T":
                out |= {x for part in t[1] for x in part}
            elif t[0] == "D":
                out |= t[1]
            elif t[0] == "I":
                found = self.method(t[1], "__iter__")
                out |= self._once(("iter", t[1]), lambda f=found: self.elements(self.returned(f))) if found else (
                    OUT if self.outside(t[1]) else ANY)
            elif t[0] == "C":
                out.add(("I", t[1]))  # the members of an Enum
            else:
                out.add(EXTERNAL if t[0] == "E" else UNKNOWN)
        return frozenset(out) or ANY

    def item(self, types: Types, key) -> Types:
        out: set = set()
        for t in types:
            if t[0] == "T" and isinstance(key, int) and -len(t[1]) <= key < len(t[1]):
                out |= t[1][key]
            elif t[0] == "D":  # a key the literal does not have may have been added since: any value
                out |= dict(t[3]).get(key, t[2]) if len(t) > 3 else t[2]
            elif t[0] in ("L", "T"):
                out |= self.elements(frozenset({t}))
            elif t[0] == "I":
                found = self.method(t[1], "__getitem__")
                if found:
                    out |= self.returned(found)
                else:  # a NamedTuple's fields, or a container class from outside
                    out |= self.elements(frozenset({t})) if self.method(t[1], "__iter__") else OUT
            elif t[0] == "C":
                out.add(("I", t[1]))
            else:
                out.add(EXTERNAL if t[0] == "E" else UNKNOWN)
        return frozenset(out) or ANY

    def entered(self, types: Types) -> Types:
        out: set = set()
        for t in types:
            if t[0] == "W":
                out |= t[1]
            elif t[0] == "I":
                found = self.method(t[1], "__enter__")
                out |= self.returned(found) if found else {t}
            else:
                out.add(EXTERNAL if t[0] == "E" else UNKNOWN)
        return frozenset(out) or ANY

    def call(self, key: str, qual: str, e: list) -> Types:
        _, function, args, keywords = e
        if function == ["n", "super"]:
            for i in range(qual.count(".") + 1, 0, -1):
                here = ".".join(qual.split(".")[:i])
                if self.static[key].get(here, {}).get("kind") == "method":
                    return frozenset({("P", f"{key}:{here.rpartition('.')[0]}")})
            return ANY
        out: set = set()
        for t in self.value(key, qual, function) or ANY:
            if t[0] == "C":
                out.add(("I", t[1]))
            elif t[0] == "F":
                out |= self.returned(t[1])
            elif t[0] == "R":
                out |= t[1]
            elif t[0] == "I":
                found = self.method(t[1], "__call__")
                out |= self.returned(found) if found else (OUT if self.outside(t[1]) else ANY)
            elif t[0] == "B":
                out |= self._container_call(key, qual, t, args)
            elif t[0] == "E":
                out |= self._external_call(key, qual, t[1], args, keywords)
            else:
                out.add(UNKNOWN)
        return frozenset(out)

    def _container_call(self, key: str, qual: str, bound: tuple, args: list) -> Types:
        _, owner, name = bound
        if owner[0] == "D":
            if name in ("get", "pop", "setdefault"):
                extra = self.value(key, qual, args[1]) if len(args) > 1 else NOTHING
                known = dict(owner[3]) if len(owner) > 3 and args and args[0][0] == "q" else {}
                return (known.get(args[0][1] if known else "", owner[2]) | extra) or ANY
            if name == "values":
                return _list(owner[2])
            if name == "keys":
                return _list(owner[1])
            if name in ("items", "popitem"):
                pair = frozenset({("T", (owner[1], owner[2]))})
                return _list(pair) if name == "items" else pair
        if name in ("pop", "popleft") and owner[0] == "L":
            return owner[1] or ANY
        if name in ("copy", "union", "intersection", "difference", "symmetric_difference", "__copy__",
                    "select"):
            return frozenset({owner})
        return OUT

    def _external_call(self, key: str, qual: str, name: str, args: list, keywords: dict) -> Types:
        def arg(n: int) -> Types:
            return self.value(key, qual, args[n]) if len(args) > n else NOTHING

        last = name.rpartition(".")[2]
        if name in ("typing.cast", "cast") and args:
            return self.annotation(key, qual, args[0])
        if name == "getattr" and len(args) >= 2 and args[1][0] == "q":
            found = self.read(arg(0), args[1][1])[0]
            return found | arg(2)
        if last in ("import_module", "importorskip") and args and args[0][0] == "q":
            return self.dotted(key, args[0][1])
        if name == "importlib.metadata.entry_points":
            return _list(frozenset({("E", ENTRY_POINT)}))
        if name == ENTRY_POINT:
            return frozenset({("E", ENTRY_POINT)})
        if name in UNKNOWN_CALLS:
            return ANY
        if name in SAME_AS_ARGUMENT:
            return arg(0) or ANY
        if name in TO_SEQUENCE:
            index = 1 if name == "filter" else 0
            return _list(self.elements(arg(index)) if len(args) > index else NOTHING)
        if name in ("next", "min", "max"):
            found = self.elements(arg(0)) if len(args) == 1 or name == "next" else arg(0) | arg(1)
            return found | (arg(1) if name == "next" else NOTHING)
        if name == "dict":
            return arg(0) or frozenset({("D", OUT, frozenset(
                t for e in keywords.values() for t in self.value(key, qual, e)))})
        if name == "collections.defaultdict":
            made = arg(0)
            return frozenset({("D", NOTHING, frozenset(
                x for t in made for x in ([("I", t[1])] if t[0] == "C" else [("L", NOTHING)] if t == ("E", "list")
                                          else t[1] if t[0] == "R" else [EXTERNAL])))})
        if name == "enumerate":
            return _list(frozenset({("T", (OUT, self.elements(arg(0))))}))
        if name in ("zip", "itertools.product", "itertools.zip_longest"):
            return _list(frozenset({("T", tuple(self.elements(arg(n)) for n in range(len(args))))}))
        if name in ("type",) and len(args) == 1:
            return frozenset(("C", t[1]) if t[0] == "I" else EXTERNAL if t[0] != "?" else t for t in arg(0))
        if last in RUNS_A_FUNCTION - {"submit"} and args:
            return _list(self._result_of(arg(0)))
        if last == "submit" and args:
            return frozenset({("S", (("result", frozenset({("R", self._result_of(arg(0)))})),))})
        if last == "SimpleNamespace":
            return frozenset({("S", tuple(sorted((k, self.value(key, qual, e)) for k, e in keywords.items())))})
        if name in ("pytest.raises", "pytest.warns") and args:
            kinds = args[0][1] if args[0][0] == "t" else [args[0]]
            raised = frozenset(t for k in kinds for t in self.annotation(key, qual, k))
            return frozenset({("W", frozenset({("S", (("value", raised or ANY),))}))})
        if last == "nullcontext":
            return frozenset({("W", arg(0) or OUT)})
        return OUT

    def _result_of(self, functions: Types) -> Types:
        out: set = set()
        for t in functions:
            out |= (self.returned(t[1]) if t[0] == "F" else {("I", t[1])} if t[0] == "C" else
                    t[1] if t[0] == "R" else {EXTERNAL if t[0] == "E" else UNKNOWN})
        return frozenset(out) or ANY

    # -- attributes

    def method(self, class_id: str, name: str) -> str | None:
        """``class.name`` in the class or its bases (also those a test imports from a file beside it)."""
        nodes = self.g.nodes
        return next((nid for cid in self.mro(class_id)[0]
                     if (nid := f"{cid}.{name}") in nodes and nodes[nid].kind == "method"), None)

    def mro(self, class_id: str) -> tuple[list[str], list[str]]:
        """The class and its bases inside the bricks, and the dotted names of those outside."""
        key = ("mro", class_id)
        if key not in self.memo:
            inside, outside, todo = [], [], [class_id]
            while todo:
                cid = todo.pop(0)
                if cid in inside:
                    continue
                inside.append(cid)
                ckey, _, qual = cid.rpartition(":")
                mod, bases = self.g.modules[ckey], []
                for base in mod.facts["classes"].get(qual, {}).get("bases", []):
                    outcome, nid = self.g._resolve_ref(mod, self.static[ckey], {"qual": "<module>"}, base)
                    if outcome == "external":
                        nid = self._imported(mod, self.static[ckey]["<module>"], base) or ""
                    if nid in self.g.nodes and self.g.nodes[nid].kind == "class":
                        bases.append(nid)
                    elif base != "object":
                        head, _, rest = base.partition(".")
                        full = mod.facts["imports"].get(head, head)
                        outside.append(f"{full}.{rest}" if rest else full)
                todo[:0] = bases  # depth first, as GR2's resolver
            self.memo[key] = (inside, outside)
        return self.memo[key]

    def outside(self, class_id: str) -> bool:
        """Does the class inherit from something outside the bricks (its methods are then not all known)?"""
        return bool(self.mro(class_id)[1])

    def below(self, class_id: str, name: str) -> tuple[set[str], Types] | None:
        """``self.name`` in a mixin: what the classes that inherit from it define."""
        if not self.children:
            for key, mod in self.g.modules.items():
                for qual in mod.facts["classes"]:
                    for base in self.mro(f"{key}:{qual}")[0][1:]:
                        self.children[base].append(f"{key}:{qual}")
        found, types = set(), NOTHING
        for cid in self.children.get(class_id, ()):
            nid = self.method(cid, name)
            if nid:
                found.add(nid)
                types |= self._member_type(nid)
            elif (known := self.field(cid, name)) is not None:
                types |= known or ANY
        return (found, types) if found or types else None

    def _member_type(self, nid: str) -> Types:
        """What reading a method gives: itself, or a property's value."""
        return self.returned(nid) if self.is_property(nid) else frozenset({("F", nid)})

    def is_property(self, nid: str) -> bool:
        key, _, qual = nid.rpartition(":")
        return any(d.rpartition(".")[2] in ("property", "cached_property")
                   for d in self._scope(key, qual).get("decorators", ()))

    def member(self, key: str, name: str) -> str | None:
        """The scope a module's name is: its own, or one it imports."""
        mod = self.g.modules[key]
        if mod.importable:
            outcome, nid = self.g._resolve_dotted(key, [name], mod.brick)
            return nid if outcome in ("internal", "cross-brick") else None
        if name in mod.facts["defs"]:
            return f"{key}:{name}"
        for t in self.dotted(key, mod.facts["imports"][name]) if name in mod.facts["imports"] else ():
            if t[0] in ("C", "F"):
                return t[1]
            if t[0] == "M":
                return f"{t[1]}:<module>"
        return None

    def field(self, class_id: str, name: str) -> Types | None:
        """The types a class's attribute is given; None when no class of the bricks sets it."""
        for cid in self.mro(class_id)[0]:
            key, found = cid.rpartition(":")[0], self._fields(cid).get(name)
            if found:
                return self._once(("field", cid, name), lambda: frozenset(
                    t for squal, e in found for t in self.value(key, squal, e)))
        return None

    def read(self, types: Types, name: str) -> tuple[Types, set[str], Counter]:
        """``x.name``: its types, the methods or properties of the bricks it reads, and what x was."""
        out: set = set()
        targets: set[str] = set()
        how: Counter = Counter()
        for t in types or ANY:
            kind = t[0]
            if kind in ("I", "C", "P"):
                found = None
                for cid in self.mro(t[1])[0][1:] if kind == "P" else [t[1]]:
                    found = self.method(cid, name)
                    if found:
                        break
                if found:
                    targets.add(found)
                    how["found"] += 1
                    out |= self._member_type(found)
                    continue
                known = self.field(t[1], name)
                if known is not None:
                    how["data"] += 1
                    enum = kind == "C" and any("Enum" in b or "Flag" in b for b in self.mro(t[1])[1])
                    out |= {("I", t[1])} if enum else known or ANY
                elif self.outside(t[1]) or name.startswith("__"):
                    how["external"] += 1
                    out.add(EXTERNAL)
                elif below := self.below(t[1], name):
                    how["found" if below[0] else "data"] += 1
                    targets |= below[0]
                    out |= below[1]
                else:
                    how["unknown"] += 1  # no such attribute on that class: the class was inferred wrongly
                    out.add(UNKNOWN)
            elif kind == "M":
                nid = self.member(t[1], name)
                if nid is not None:
                    how["found"] += 1
                    targets.add(nid)
                    out |= self.node_type(nid)
                else:
                    found_types, carrier = self.lazy(f"{t[1]}.{name}")
                    if carrier:
                        targets.add(carrier)
                    how["found" if carrier else "unknown"] += 1
                    out |= found_types
            elif kind == "E" and _raised(t[1]) and not hasattr(_raised(t[1]), name):
                how["unknown"] += 1  # ``error: Exception`` may be one of the bricks' own exceptions
                out.add(UNKNOWN)
            elif kind == "E":
                how["external"] += 1
                full = f"{t[1]}.{name}" if t[1] and t[1].count(".") < 4 else ""
                out.add(("E", full or (f".{name}" if name in RUNS_A_FUNCTION else "")))
            elif kind in ("L", "D", "T"):
                how["external"] += 1
                out.add(("B", t, name))
            elif kind == "S":
                known = dict(t[1]).get(name)
                how["data" if known is not None else "unknown"] += 1
                out |= known or ANY
            elif kind in ("F", "R", "W", "B"):
                how["external"] += 1
                out.add(EXTERNAL)
            else:
                how["unknown"] += 1
                out.add(UNKNOWN)
        return frozenset(out), targets, how

    # ------------------------------------------------------------------ references

    def _call_sites(self) -> None:
        """The arguments each function without annotations is called with, where GR2 resolved the call."""
        g = self.g
        for key, mod in g.modules.items():
            scopes = self.static[key]
            for qual, facts in self.facts.get(key, {}).get("scopes", {}).items():
                static = scopes.get(qual)
                if static is None:
                    continue
                for dotted, args, keywords in facts.get("calls", ()):
                    outcome, nid = g._resolve_ref(mod, scopes, static, dotted)
                    if outcome == "external":
                        nid = self._imported(mod, static, dotted) or ""
                    elif outcome not in ("internal", "cross-brick"):
                        continue
                    if not nid:
                        continue
                    if g.nodes[nid].kind == "class":
                        nid = self.method(nid, "__init__") or ""
                    if not nid or g.nodes[nid].kind not in ("function", "method"):
                        continue
                    tkey, _, tqual = nid.rpartition(":")
                    target = self._scope(tkey, tqual)
                    params = target.get("params", [])[1 if "self" in target else 0:]
                    pairs = [(p, a) for p, a in zip([p for p in params if not p[1]], args)]
                    names = {p[0]: p for p in params}
                    pairs += [(names[k], v) for k, v in keywords.items() if k in names]
                    for param, e in pairs:
                        if param[2] is None and not param[1].startswith("*") and e[0] != "*":
                            known = self.sites[f"{nid}|{param[0]}"]
                            if len(known) < MAX_CALL_SITES and (key, qual, e) not in known:
                                known.append((key, qual, e))

    def _imported(self, mod, scope: dict, dotted: str) -> str | None:
        """The scope a name imported from a file beside this one is (GR2: external)."""
        head, *rest = dotted.split(".")
        target = scope["imports"].get(head) or mod.facts["imports"].get(head)
        found = self.beside(mod.key, target) if target else None
        if found is None:
            return None
        types, last = frozenset({("M", found[0])}), f"{found[0]}:<module>"
        for part in (*found[1], *rest):
            types, targets, _ = self.read(types, part)
            if len(targets) != 1:
                break
            last = next(iter(targets))
        return last

    def _references(self, mod, scope: dict) -> None:
        """Resolve what GR2 left weak or unknown in one scope."""
        g, key, qual = self.g, mod.key, scope["qual"]
        src = f"{key}:{qual}"
        facts = self._scope(key, qual)
        line = facts.get("line", scope["line"])
        for dotted, how in scope["refs"]:
            outcome, target = g._resolve_ref(mod, self.static[key], scope, dotted)
            parts = dotted.split(".")
            if outcome in ("internal", "cross-brick"):
                self._count(mod, "static")
            if outcome == "external" and not mod.importable:
                found = self._imported(mod, scope, dotted)
                if found:
                    self._count(mod, "import beside")
                    self.add(src, found, "beside", "high", dotted, line)
            if outcome == "unknown":
                became = self._unknown(mod, scope, src, dotted, target, line)
                if became == "left" and self._was_called(src, parts[-1], dotted, line):
                    became = "recorded"
                self._count(mod, "unknown " + became)
                if became == "left":
                    g.left[src][parts[-1]] += 1
                continue
            if len(parts) == 1:
                if outcome == "local" and how == "call":
                    for t in sorted(self.name(key, qual, parts[0]), key=str):
                        found = self.method(t[1], "__call__") if t[0] == "I" else None
                        if found:
                            self.add(src, found, "typed", "medium", dotted, line)
                        elif t[0] in ("F", "C"):  # ``on_result(row)``: what its callers hand over
                            self.add(src, t[1], "callback", "medium", dotted, line)
                continue
            weak = outcome == "weak" and target in g._methods
            if not weak and not any(p in g._methods for p in parts[1:]):
                continue
            types, last = self._narrowed(key, qual, dotted) or self.name(key, qual, parts[0]), Counter()
            for n, part in enumerate(parts[1:], start=2):
                owner = types
                types, targets, last = self.read(types, part)
                if part in g._methods or owner and any(t[0] == "M" for t in owner):
                    self._reach(src, targets, last, ".".join(parts[:n]), line)
            if weak:
                self._count(mod, "weak " + self._settle(src, last, parts[-1], dotted, line))
        for e, at in facts.get("chains", ()):
            names = []
            while e[0] == "a":
                names.append(e[2])
                e = e[1]
            is_super = e[0] == "c" and e[1] == ["n", "super"]
            types, last = self.value(key, qual, e), Counter()
            for part in reversed(names):
                types, targets, last = self.read(types, part)
                if part in g._methods:
                    self._reach(src, targets, last, f"(...).{part}", at, "super" if is_super else None)
            if names[0] in g._methods:
                self._count(mod, "chain " + self._settle(src, last, names[0], f"(...).{names[0]}", at))

    def _narrowed(self, key: str, qual: str, dotted: str) -> Types:
        """The classes of ``x`` where every ``x.m`` of the scope sits under ``if isinstance(x, K)``."""
        guards = self._scope(key, qual).get("within", {}).get(dotted, [])
        found = frozenset(t for g in guards for t in self.annotation(key, qual, g))
        return NOTHING if UNKNOWN in found else found

    def _count(self, mod, what: str) -> None:
        self.counts[mod.brick][what] += 1
        if mod.area == "src":
            self.counts[mod.brick]["package " + what] += 1

    def _reach(self, src: str, targets: set[str], how: Counter, via: str, line: int, kind: str | None = None) -> None:
        confidence = "high" if sum(how.values()) == 1 and len(targets) == 1 else "medium"
        for nid in sorted(targets):
            module = self.g.nodes[nid].kind == "module"
            self.add(src, nid, kind or ("property" if self.is_property(nid) else "module_name" if module else "typed"),
                     confidence, via, line)

    def _settle(self, src: str, how: Counter, name: str, via: str, line: int) -> str:
        """The outcome of one weak reference: found, not of the bricks, guessed by name, or left."""
        if how["found"]:
            return "typed"
        if not how["unknown"] and how:
            return "data" if how["data"] else "external"
        if self._was_called(src, name, via, line):
            return "recorded"
        methods = self.g._methods[name]
        if len(methods) == 1 and "_" in name.strip("_") and not self.fields[name] and name not in STANDARD_NAMES \
                and self.g.nodes[methods[0]].area == "src" \
                and self.g.nodes[methods[0]].brick in self._reads(self.g.nodes[src].brick):
            self.add(src, methods[0], "name_only", "low", via, line)
            return "name_only"
        self.g.left[src][name] += 1
        return "left"

    def _was_called(self, src: str, name: str, via: str, line: int) -> bool:
        """Did the scope call a function of that name while the tests ran? Then the reference is that call."""
        found = [dst for dst, how in self.calls.get(src, {}).items()
                 if how == "direct" and dst in self.g.nodes and not self._stand_in(src, dst)
                 and re.split(r"[.:]", dst)[-1] == name]
        for dst in found:
            self.add(src, dst, "recorded", "high", via, line)
        return bool(found)

    def _stand_in(self, src: str, dst: str) -> bool:
        """Code outside the tests that calls into them met a test's stand-in (a spy, a fake): no call it makes in use."""
        return self.g.nodes[dst].area == "tests" != self.g.nodes[src].area

    def _recorded(self) -> None:
        """The recorded calls that no reference explains, and how the record and the graph agree."""
        g = self.g
        for src, found in self.calls.items():
            for dst, how in found.items():
                if src not in g.nodes or dst not in g.nodes:
                    if (brick := self._brick_of(src)) in g.bricks:
                        self.counts[brick]["recorded, not in the graph"] += 1
                    continue
                brick = g.nodes[src].brick
                if self._stand_in(src, dst):
                    self.counts[brick]["recorded, a test's stand-in"] += 1
                    continue
                have = g.edges[src].get(dst)
                if have is None and dst.rpartition(".")[2] in CONSTRUCTORS and any(
                        dst in (self.method(c, dst.rpartition(".")[2]) for c in [to])
                        for to in g.edges[src] if g.nodes[to].kind == "class"):
                    have = "init"  # the scope calls the class, and the class has the edge to its constructor
                if have is None:
                    self.add(src, dst, "recorded", "high" if how == "direct" else "medium", f"tests, {how}",
                             g.nodes[src].line)
                kind = "missing" if have in (None, PREFIX + "recorded") else (
                    "dynamic" if have.startswith(PREFIX) else "static")
                self.counts[brick][f"recorded {how}, {kind}"] += 1

    def _brick_of(self, nid: str) -> str:
        key = nid.rpartition(":")[0]
        mod = self.g.modules.get(key) or self.g.modules.get(key.partition(".")[0])
        return mod.brick if mod else key.partition("/")[0]

    def _reads(self, brick: str) -> set[str]:
        """The brick itself and the bricks its code imports from."""
        if not self.imports:
            for src, found in self.g.edges.items():
                self.imports[self.g.nodes[src].brick] |= {self.g.nodes[d].brick for d in found}
        return self.imports[brick] | {brick}

    def _unknown(self, mod, scope: dict, src: str, dotted: str, target: str, line: int) -> str:
        """A bare name GR2 found nowhere: bound by the scope itself, by a module body, or by the runtime."""
        key, head = mod.key, dotted.split(".")[0]
        if head in ("__file__", "__name__", "__doc__", "__path__", "__spec__", "__class__", "__annotations__"):
            return "external"
        if scope["kind"] in ("class", "constant", "module") and (
                head in self._scope(key, scope["qual"]).get("env", {}) or head in scope["locals"]):
            return "local"
        if head in self._scope(key, "<module>").get("env", {}):
            self.add(src, f"{key}:<module>", "module_name", "high", dotted, line)
            return "module_name"
        if "." in target:
            _, carrier = self.lazy(target)
            if carrier:
                self.add(src, carrier, "module_name" if carrier.endswith("<module>") else "framework_hook",
                         "high", dotted, line)
                return "module_name"
        return "left"

    # ------------------------------------------------------------------ mechanisms

    def _marks(self, mod, scope: dict) -> None:
        g, key, qual = self.g, mod.key, scope["qual"]
        src = f"{key}:{qual}"
        for kind, confidence, via, e, line in self._scope(key, qual).get("marks", ()):
            if kind == "import_string":
                found = self.hook(e)
                if found:
                    self.add(src, found, kind, confidence, f"'{e}'", line)
            elif kind == "import_module":
                if e is None:
                    self.counts[mod.brick]["computed import_module"] += 1
                elif e in g._dotted:
                    self.add(src, f"{e}:<module>", kind, confidence, via, line)
            elif kind == "plugin_loader":
                group = e if isinstance(e, str) else self.text(key, qual, e)
                if group is None:
                    self.counts[mod.brick]["computed entry-point group"] += 1
                else:
                    self.add(src, self.group(group), kind, confidence, via, line)
            elif kind == "getattr":
                self._getattr(mod, src, self.value(key, qual, e), via, line)
            else:
                strong = kind in ("callback", "executor", "higher_order")
                for t in self.value(key, qual, e):
                    if t[0] == "F" or (strong and t[0] == "C"):
                        self.add(src, t[1], kind, confidence, via, line)

    def _getattr(self, mod, src: str, owner: Types, how: list, line: int) -> None:
        way, text = how
        if way == "name":
            _, targets, _ = self.read(owner, text)
            for nid in sorted(targets):
                self.add(src, nid, "getattr", "high", f"getattr {text!r}", line)
        elif way == "prefix":
            for t in owner:
                for nid in self.members(t):
                    if nid.rpartition(":")[2].rpartition(".")[2].startswith(text):
                        self.add(src, nid, "getattr", "medium", f"getattr prefix {text!r}", line)
        elif any(t[0] in ("M", "C", "I") for t in owner):
            self.counts[mod.brick]["computed getattr on a module or class"] += 1

    def members(self, t: tuple) -> list[str]:
        if t[0] == "M":
            return [f"{t[1]}:{name}" for name in self.g.modules[t[1]].facts["defs"]]
        if t[0] not in ("I", "C"):
            return []
        out = []
        for cid in self.mro(t[1])[0]:
            key, _, qual = cid.rpartition(":")
            info = self.g.modules[key].facts["classes"].get(qual, {})
            out += [f"{cid}.{m}" for m in info.get("methods", [])]
        return out

    def text(self, key: str, qual: str, e: list) -> str | None:
        """The text of a constant (``GROUP``), through imports."""
        if e[0] == "q":
            return e[1]
        if e[0] not in ("n", "a"):
            return None
        names = []
        while e[0] == "a":
            names.append(e[2])
            e = e[1]
        if e[0] != "n":
            return None
        outcome, nid = self.g._resolve_ref(self.g.modules[key], self.static[key], self.static[key][qual],
                                           ".".join([e[1], *reversed(names)]))
        node = self.g.nodes.get(nid)
        return node.strings[0] if outcome in ("internal", "cross-brick") and node and len(node.strings) == 1 else None

    def hook(self, text: str) -> str | None:
        """The scope a ``package.module:Class.method`` string names."""
        match = HOOK_STRING.match(text)
        if not match or match.group(1) not in self.g._dotted:
            return None
        outcome, nid = self.g._resolve_dotted(match.group(1), match.group(2).split("."), "")
        return nid if outcome in ("internal", "cross-brick") and self.g.nodes[nid].kind != "constant" else None

    def _classes(self, mod) -> None:
        """Overrides, special methods and framework hooks of a file's classes."""
        for qual, info in mod.facts["classes"].items():
            cid = f"{mod.key}:{qual}"
            bases, outside = self.mro(cid)
            for name in dict.fromkeys(info["methods"]):
                nid = f"{cid}.{name}"
                if nid not in self.g.nodes or self.g.nodes[nid].kind != "method":
                    continue
                line = self.g.nodes[nid].line
                if name not in CONSTRUCTORS:
                    if name.startswith("__") and name.endswith("__"):
                        self.add(cid, nid, "dunder", "high", name, line)
                    found = next((f for b in bases[1:] if (f := self.method(b, name)) and f != nid), None)
                    if found:
                        self.add(found, nid, "override", "medium", "virtual dispatch", self.g.nodes[found].line)
                for base in outside:
                    names, prefixes = FRAMEWORK_BASES.get(base, (frozenset(), ()))
                    if name in names or (prefixes and name.startswith(prefixes)):
                        self.add(cid, nid, "framework_hook", "high", f"{base}.{name}", line)

    def _protocols(self) -> None:
        """A ``Protocol``'s methods to those of the package classes that fit it. Nothing says so in the
        classes themselves: MorphoFeature's ``Provider.run_fov`` is what every provider defines."""
        g = self.g
        classes = {f"{key}:{qual}": info for key, mod in g.modules.items() if mod.area == "src"
                   for qual, info in mod.facts["classes"].items()}
        protocols = {cid for cid, info in classes.items()
                     if any(b.rpartition(".")[2] == "Protocol" for b in info["bases"])}
        for proto in sorted(protocols):
            inside = [c for c in self.mro(proto)[0] if c in protocols]
            wanted = {m: found for c in inside for m in classes[c]["methods"] if (found := self.method(proto, m))}
            data = {name for c in inside for name in self._fields(c)} - set(wanted)
            if not wanted:
                continue
            for cid in classes:
                if cid in protocols:
                    continue
                fits = {name: self.method(cid, name) for name in wanted}
                if all(nid and self._takes(nid, wanted[name]) for name, nid in fits.items()) and all(
                        self.method(cid, name) or self.field(cid, name) is not None for name in data):
                    for name, nid in fits.items():
                        self.add(wanted[name], nid, "override", "medium", f"fits {proto.rpartition(':')[2]}",
                                 g.nodes[wanted[name]].line)

    def _takes(self, nid: str, declared: str) -> bool:
        """Does a method take the parameters another declares? (A name in common is no contract: a progress
        display's ``phase(label)`` is not a sink's ``phase(name)``.)"""
        def params(of: str) -> dict[str, str]:
            key, _, qual = of.rpartition(":")
            facts = self._scope(key, qual)
            return {name.lstrip("_"): star for name, star, _ in facts.get("params", [])[1 if "self" in facts else 0:]}

        own = params(nid)
        return "**" in own.values() or all(
            star.startswith("*") or name in own for name, star in params(declared).items())

    def _fields(self, class_id: str) -> dict:
        key, _, qual = class_id.rpartition(":")
        return self.facts.get(key, {}).get("classes", {}).get(qual, {}).get("fields", {})

    def _decorated(self, mod) -> None:
        """Registries: the table a decorator stores the function in; ``@f.register``."""
        g = self.g
        for qual, facts in self.facts.get(mod.key, {}).get("scopes", {}).items():
            nid = f"{mod.key}:{qual}"
            for text in facts.get("decorators", ()):
                scope = {"qual": qual.rpartition(".")[0] or "<module>"}
                base = text[:-len(".register")] if text.endswith(".register") else text
                outcome, found = g._resolve_ref(mod, self.static[mod.key], scope, base)
                if outcome not in ("internal", "cross-brick") or g.nodes[found].kind not in ("function", "method"):
                    continue
                if base != text:
                    self.add(found, nid, "registry", "high", f"@{text}", g.nodes[found].line)
                    continue
                dkey, _, dqual = found.rpartition(":")
                for table in self._scope(dkey, dqual).get("stores", ()):
                    where, tid = g._resolve_ref(g.modules[dkey], self.static[dkey], self.static[dkey][dqual], table)
                    if where in ("internal", "cross-brick") and g.nodes[tid].kind == "constant":
                        self.add(tid, nid, "registry", "high", f"@{text}", g.nodes[tid].line)

    # -- pytest

    def _find_fixtures(self) -> None:
        for key, mod in self.g.modules.items():
            own = {}
            for qual, facts in self.facts.get(key, {}).get("scopes", {}).items():
                if any(d in ("pytest.fixture", "fixture") for d in facts.get("decorators", ())):
                    own[facts.get("fixture_name", qual.rpartition(".")[2])] = f"{key}:{qual}"
            if own:
                self.fixtures[f"{mod.brick}/{mod.file}"] = own

    def fixture(self, key: str, qual: str, name: str) -> str | None:
        """The fixture a test's or fixture's parameter names; "" for one from outside; None: not a test."""
        mod = self.g.modules[key]
        facts = self._scope(key, qual)
        file = mod.file.rpartition("/")[2]
        is_fixture = any(d in ("pytest.fixture", "fixture") for d in facts.get("decorators", ()))
        if not is_fixture and not (qual.rpartition(".")[2].startswith("test") and file.startswith("test")):
            return None
        path = f"{mod.brick}/{mod.file}"
        found = self.fixtures.get(path, {}).get(name)
        while not found and "/" in path:
            path = path.rpartition("/")[0]
            found = self.fixtures.get(f"{path}/conftest.py", {}).get(name)
        return found or ("" if name in PYTEST_FIXTURES else None)

    def _fixture_edges(self, mod) -> None:
        for qual, facts in self.facts.get(mod.key, {}).get("scopes", {}).items():
            names = [p[0] for p in facts.get("params", []) if p[0] not in facts.get("cases", {})]
            for name in names + facts.get("usefixtures", []):
                found = self.fixture(mod.key, qual, name)
                if found:
                    self.add(f"{mod.key}:{qual}", found, "fixture", "high", f"parameter {name}", facts["line"])

    # -- entry points and files

    def group(self, name: str) -> str:
        """The node that stands for an entry-point group."""
        return self._node(f"entrypoint:{name}", "plugins", "plugins", "", GROUP_KIND, "")

    def _node(self, nid: str, brick: str, area: str, file: str, kind: str, digest: str) -> str:
        from .build import Node
        if nid not in self.g.nodes:
            self.g.nodes[nid] = Node(nid, brick, area, file, nid.partition(":")[2], kind, 1, 1, digest)
        return nid

    def _data_nodes(self) -> None:
        """A node for each package data file that holds hook strings (a provider's manifest)."""
        for brick, data in self.data.items():
            for rel, (blob, text) in data["files"].items():
                hooks = {v: n for n, row in enumerate(text.splitlines(), start=1)
                         for v in re.findall(r'"([^"\\]+)"', row) if HOOK_STRING.match(v)}
                found = {self.hook(v): (v, n) for v, n in hooks.items() if self.hook(v)}
                if found:
                    nid = self._file_node(brick, rel, blob)
                    for target, (value, line) in found.items():
                        self.add(nid, target, "import_string", "high", f"'{value}'", line)

    def _file_node(self, brick: str, rel: str, blob: str) -> str:
        return self._node(f"{brick}/{rel}:<file>", brick, "src", rel, "data", blob)

    def _entry_points(self) -> None:
        for mod in self.g.modules.values():
            self._fixture_edges(mod)
        declared: dict[str, list] = defaultdict(list)
        for brick, data in self.data.items():
            for group, name, target in declared_entry_points(data["projects"]):
                declared[group].append([brick, name, target])
                module, _, attr = target.partition(":")
                attr = attr.split("[")[0].strip()
                found = self.hook(f"{module.strip()}:{attr}") if attr else (
                    f"{module.strip()}:<module>" if module.strip() in self.g._dotted else None)
                if found:
                    self.add(self.group(group), found, "entry_point", "high", f"{brick} {name}")
                else:
                    self.counts[brick]["entry point outside the bricks"] += 1
        for group, rows in declared.items():  # so a declaration that changes is a change of its group
            self.g.nodes[self.group(group)].hash = hashlib.sha1(json.dumps(sorted(rows)).encode()).hexdigest()[:16]

    def _files(self) -> None:
        """A brick's code that names a data file it neither ships nor writes, and another brick does."""
        g = self.g
        callers = g.callers()

        def writes(nid: str, steps: int = 2) -> bool:
            key, _, qual = nid.rpartition(":")
            return g.nodes[nid].writes or self._scope(key, qual).get("writes", False) or (
                steps > 0 and any(writes(n, steps - 1) for n in g.edges.get(nid, ())))

        shipped, written, own = defaultdict(dict), defaultdict(dict), defaultdict(set)
        for brick, files in g.data_files.items():
            for rel, blob in files.items():
                if rel.startswith("src/"):
                    shipped[rel.rpartition("/")[2]].setdefault(brick, (rel, blob))
        for node in list(g.nodes.values()):
            if node.kind in ("constant", "data") or not writes(node.id, 0) or node.area not in ("src", "tools"):
                continue
            named = set(node.files) | {f for d in g.edges.get(node.id, {}) if g.nodes[d].kind == "constant"
                                       for f in g.nodes[d].files if len(g.nodes[d].strings) == 1}
            for f in named:
                name = f.rpartition("/")[2]
                if "{}" not in name:
                    written[name].setdefault(node.brick, []).append(node.id)
        for name, bricks in (*shipped.items(), *written.items()):
            own[name] |= set(bricks)
        for node in [n for n in g.nodes.values() if n.area == "src" and n.kind != "data"]:
            for f in node.files:
                name = f.rpartition("/")[2]
                if not name.endswith(DATA_SUFFIXES) or "{}" in name or node.brick in own[name]:
                    continue
                for brick, (rel, blob) in shipped.get(name, {}).items():
                    nid = self._file_node(brick, rel, blob)
                    self.add(node.id, nid, "file_read", "high", name, node.line)
                    for writer in written.get(name, {}).get(brick, []):
                        self.add(nid, writer, "file_read", "medium", f"writes {name}", 1)
                if name in shipped or len(written.get(name, {})) != 1 or writes(node.id) or any(
                        writes(c) for c in callers.get(node.id, ())):
                    continue  # shipped, written by several bricks, or this brick's own output of that name
                for writer in next(iter(written[name].values())):
                    self.add(node.id, writer, "file_read", "medium", name, node.line)

    def stats(self, brick: str) -> dict[str, int]:
        return dict(sorted(self.counts[brick].items()))


BUILTIN_NAMES = frozenset(dir(builtins))
STANDARD_NAMES = frozenset(name for kind in (str, bytes, dict, list, set, int, float, Path, BaseException)
                           for name in dir(kind))
"""Attributes of the everyday standard types: never matched to a method by name alone."""
PYTEST_FIXTURES = frozenset({
    "tmp_path", "tmp_path_factory", "tmpdir", "tmpdir_factory", "monkeypatch", "capsys", "capfd", "caplog",
    "recwarn", "pytestconfig", "record_property", "doctest_namespace", "capsysbinary", "cache"})


def declared_entry_points(projects: dict[str, str]) -> list[tuple[str, str, str]]:
    """(group, name, target) of every script and entry point ``pyproject.toml`` and ``setup.py`` declare."""
    out = [(group, name, target) for group, found in entry_point_groups(projects.get("pyproject.toml", "")).items()
           for name, target in found.items()]
    try:
        tree = ast.parse(projects.get("setup.py", ""))
    except (SyntaxError, ValueError):
        return out
    for node in ast.walk(tree):
        if isinstance(node, ast.keyword) and node.arg == "entry_points":
            try:
                value = ast.literal_eval(node.value)
            except (ValueError, TypeError, SyntaxError):
                continue
            for group, specs in value.items() if isinstance(value, dict) else ():
                for spec in specs.splitlines() if isinstance(specs, str) else specs if isinstance(
                        specs, list | tuple) else ():
                    name, _, target = spec.partition("=") if isinstance(spec, str) else ("", "", "")
                    if not target.strip():
                        continue
                    out.append((group, name.strip(), target.strip()))
    return out


def read_data(tree, files: dict[str, str]) -> dict:
    """The declaration files and JSON package data of one brick."""
    def text(rel: str) -> str:
        return tree.read(rel, files[rel]).decode("utf-8-sig", "replace")

    return {"projects": {rel: text(rel) for rel in ("pyproject.toml", "setup.py") if rel in files},
            "files": {rel: (files[rel], text(rel)) for rel in files if rel.startswith("src/")
                      and rel.endswith(".json")}}


def edge_rows(graph) -> list[dict]:
    """Every dynamic edge and every labelled static one, as flat rows (the ``--full-json`` list)."""
    rows = []
    for origin, table in (("dynamic", graph.dynamic), ("static", graph.mechanisms)):
        for src, found in table.items():
            node = graph.nodes[src]
            for dst, e in found.items():
                rows.append({"brick": node.brick, "caller": src, "callee": dst, "origin": origin, "kind": e.kind,
                             "confidence": e.confidence, "via": e.via, "site": f"{node.file}:{e.line}"})
    return sorted(rows, key=lambda r: (r["brick"], r["caller"], r["callee"]))
