"""GR3: call edges that a static import/call scan misses ("dynamic edges").

A static call graph (GR2) links ``f`` to ``g`` when ``f``'s body contains the call ``g(...)``. Many
functions in the bricks are never called that way: they are handed to something else that calls
them later (a widget, an executor, a plugin loader, a test runner, a dispatch table). Without these
edges such functions look dead and a change to them looks harmless. This module finds them, reading
the source with :mod:`ast` (nothing is imported or executed; standard library only), and writes
them in a small format that GR2 can merge into its graph.

Edge format (one JSON object per edge; ``--format jsonl`` writes one per line)::

    {"brick": "MorphoFeature",
     "caller": "morphofeature.notebook_ui:Panel.__init__",
     "callee": "morphofeature.notebook_ui:Panel._run",
     "kind": "callback",
     "site": "src/morphofeature/notebook_ui.py:120",
     "confidence": "high",
     "via": "on_click",
     "resolved": true}

- ``caller`` / ``callee`` are node ids ``module:qualname``. ``module`` is the import name for a
  file inside the brick's package (globally unique) and ``Brick/relative/path.py`` for any other
  file (``MorphoFeature/tests/test_api.py``, ``fiberfeatures/notebooks/x.ipynb``).
  ``qualname`` is the dotted path of definitions (``Class.method``, ``outer.inner`` for a nested
  function); module-level code is ``<module>``. These are GR2's node ids (``tools/graph/build.py``). A few synthetic nodes stand for callers outside the code:
  ``entrypoint:<group>`` (a plugin or script group, for example ``entrypoint:morphofeature.providers``
  or ``entrypoint:console_scripts``), ``dynamic-import:*`` (any ``import_module`` of a computed
  name: ``"module:function"`` hook strings are reached from here) and ``framework:<name>``
  (``framework:pytest``, ``framework:python-data-model``, ``framework:logging.Filter`` ...).
- ``kind`` says which mechanism makes the call (table ``KINDS``); ``via`` names the call,
  decorator, table or hook that carries it.
- ``site`` is ``path:line`` relative to the brick root (``notebook.ipynb:cell3:12`` in notebooks).
- ``confidence``: ``high`` the callee is invoked by that mechanism whenever the site runs;
  ``medium`` likely, by a heuristic (dispatch table, override, name-based fixture injection,
  a callable passed to an unknown function); ``low`` a guess: the callee could not be resolved
  (``resolved`` false: ``callee`` then holds the dotted text as written, or ``module:*`` for an
  attribute chosen at run time), or it was matched by name only (a property read on a value of
  unknown type, when only one property of the bricks has that name).

How GR2 merges: add each edge as an edge ``caller -> callee`` of GR2's graph (same node ids),
adding the synthetic nodes as roots. ``plugin_loader`` edges link the function
that calls ``entry_points(group=G)`` to ``entrypoint:G``, and ``entry_point`` edges link
``entrypoint:G`` to each brick's declared target, so a cross-brick path such as
"MorphoFeature's provider loader -> fiberfeatures.morphofeature_provider:create_provider" appears
without any special case.

Usage::

    python tools/graph/dynamic_edges.py BRICK_DIR [BRICK_DIR ...] [--format jsonl|json|markdown]
                                        [--package-only] [--out FILE]

All bricks given are indexed together, so an edge into another brick's package resolves. Exit
status: 0 always when the input is usable (this is a report, not a gate), 2 when it is not.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
import tomllib
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass, field
from pathlib import Path

FORMAT = "morphobricks-dynamic-edges"
VERSION = 1

KINDS = {
    "callback": "callable registered with an event source (on_click, observe, events.register, "
                "atexit.register, signal.signal, add_done_callback, a ``callback=``-like keyword)",
    "executor": "callable run by a thread, process or executor (submit, Pool.map, Thread(target=))",
    "higher_order": "callable passed to a function that calls it (map, filter, sorted(key=), "
                    "functools.partial, field(default_factory=), reduce)",
    "callable_arg": "a function of the bricks passed as an argument to any other call",
    "dispatch": "function stored in a dict/list/tuple literal (a dispatch table) and read by the caller",
    "getattr": "getattr(module_or_class, name): a constant name, an f-string prefix or (low) any name",
    "import_module": "importlib.import_module / __import__ of a module",
    "import_string": "a 'package.module:function' hook string (provider JSON, Python constants)",
    "entry_point": "a target declared in pyproject.toml / setup.py entry points or scripts",
    "plugin_loader": "a function that loads an entry-point group (entry_points(group=...))",
    "registry": "a decorator that stores the decorated function (a registering decorator, "
                "singledispatch .register)",
    "decorator": "a decorator of the bricks wrapping a function (decorator -> decorated: the "
                 "wrapper calls it) and its application (scope -> decorator, via '@x applied')",
    "property": "a @property (or cached_property) read as an attribute (on self, a class of the "
                "bricks, or - low - any value, when the name belongs to one property only)",
    "override": "a method overriding a method of a base class of the bricks (virtual dispatch)",
    "framework_hook": "a method or function the runtime or a framework calls by name "
                      "(module __getattr__, logging.Filter.filter, pytest_* hooks, @pytest.fixture)",
    "dunder": "a special method the Python data model calls (__len__, __call__, __enter__ ...)",
    "fixture": "a pytest fixture injected into a test or fixture by parameter name",
    "root": "a test collected by pytest (test_* functions and Test* methods)",
    "reference": "a function referenced without a call (assigned, returned, stored in an attribute)",
}
"""Every edge kind, with what it means."""

PRIORITY = {name: index for index, name in enumerate(
    ["registry", "entry_point", "plugin_loader", "callback", "executor", "higher_order", "getattr",
     "import_string", "import_module", "fixture", "property", "dispatch", "decorator",
     "framework_hook", "dunder", "root", "override", "callable_arg", "reference"])}
"""When one site yields two edges to the same callee, the kind listed first is kept."""

SKIP_DIRS = frozenset(
    {".git", ".hg", ".tox", ".nox", ".venv", "venv", "env", "build", "dist", "node_modules",
     "__pycache__", ".ipynb_checkpoints", "site-packages", ".mypy_cache", ".pytest_cache",
     ".ruff_cache"}
)
NOT_PACKAGES = frozenset({"tests", "test", "tools", "docs", "notebooks", "scripts", "benchmarks",
                          "examples", "app"})

CALLBACK_CALLS = frozenset(
    {"on_click", "on_submit", "observe", "unobserve", "on_trait_change", "on_msg", "on_change",
     "on_event", "on_displayed", "add_done_callback", "connect", "add_listener", "add_handler",
     "subscribe", "bind", "trace_add", "after", "after_idle", "call_soon", "call_later",
     "call_soon_threadsafe", "register", "signal", "addFilter", "add_callback",
     "add_event_listener", "interact", "interactive", "interact_manual", "excepthook"}
)
"""Method or function names whose callable arguments are called later by an event source."""

EXECUTOR_CALLS = frozenset(
    {"submit", "apply_async", "map_async", "starmap_async", "imap", "imap_unordered",
     "run_in_executor", "to_thread", "start_new_thread", "delayed"}
)
EXECUTOR_RECEIVER = re.compile(r"(pool|executor|client|workers?)$", re.IGNORECASE)
"""``x.map(f)`` / ``x.starmap(f)`` / ``x.apply(f)`` is an executor call when ``x`` is named like one."""

THREAD_CLASSES = frozenset({"Thread", "Process", "Timer", "Pool", "ThreadPoolExecutor",
                            "ProcessPoolExecutor"})

HIGHER_ORDER_CALLS = frozenset(
    {"map", "filter", "sorted", "sort", "min", "max", "partial", "partialmethod", "reduce",
     "starmap", "filterfalse", "takewhile", "dropwhile", "groupby", "accumulate", "defaultdict",
     "vectorize", "apply_along_axis", "generic_filter", "apply", "applymap", "pipe", "agg",
     "aggregate", "transform", "wraps", "update_wrapper", "lru_cache", "cache", "singledispatch",
     "property", "cached_property", "staticmethod", "classmethod", "field", "minimize",
     "minimize_scalar", "curve_fit", "least_squares", "brentq", "root_scalar", "quad"}
)
CALLABLE_KEYWORDS = re.compile(
    r"^(key|default_factory|factory|callback|callbacks|func|function|fn|hook|handler|target|"
    r"initializer|on_[a-z_]+|progress|reporter|loader|reader|writer|transform|predicate|cmp|"
    r"type)$"
)
"""Keyword arguments that take a callable: their value is a ``higher_order`` (or callback) edge."""

FRAMEWORK_BASES: dict[str, tuple[frozenset[str], tuple[str, ...]]] = {
    "logging.Filter": (frozenset({"filter"}), ()),
    "logging.Handler": (frozenset({"emit", "flush", "close", "handle", "handleError", "format"}), ()),
    "logging.StreamHandler": (frozenset({"emit", "flush", "close", "handle", "format"}), ()),
    "logging.FileHandler": (frozenset({"emit", "flush", "close", "handle", "format"}), ()),
    "logging.Formatter": (frozenset({"format", "formatTime", "formatException", "formatStack"}), ()),
    "logging.LoggerAdapter": (frozenset({"process"}), ()),
    "ast.NodeVisitor": (frozenset({"generic_visit", "visit"}), ("visit_",)),
    "ast.NodeTransformer": (frozenset({"generic_visit", "visit"}), ("visit_",)),
    "json.JSONEncoder": (frozenset({"default", "encode", "iterencode"}), ()),
    "json.JSONDecoder": (frozenset({"decode", "raw_decode"}), ()),
    "threading.Thread": (frozenset({"run"}), ()),
    "multiprocessing.Process": (frozenset({"run"}), ()),
    "html.parser.HTMLParser": (frozenset(), ("handle_",)),
    "argparse.Action": (frozenset(), ()),
    "argparse.HelpFormatter": (frozenset(), ("_",)),
    "unittest.TestCase": (frozenset({"setUp", "tearDown", "setUpClass", "tearDownClass",
                                     "asyncSetUp", "asyncTearDown"}), ("test",)),
    "unittest.IsolatedAsyncioTestCase": (frozenset({"asyncSetUp", "asyncTearDown", "setUp",
                                                    "tearDown"}), ("test",)),
    "enum.Enum": (frozenset({"_missing_", "_generate_next_value_"}), ()),
    "string.Formatter": (frozenset({"get_value", "format_field", "convert_field"}), ()),
    "collections.abc.Mapping": (frozenset({"keys", "items", "values", "get"}), ()),
    "collections.abc.Sequence": (frozenset({"index", "count"}), ()),
    "io.RawIOBase": (frozenset({"readinto", "write", "readable", "writable", "seekable"}), ()),
    "pickle.Pickler": (frozenset({"reducer_override", "persistent_id"}), ()),
    "traitlets.HasTraits": (frozenset(), ("_observe_", "_validate_", "_default_")),
    "ipywidgets.DOMWidget": (frozenset(), ("_observe_",)),
    "torch.nn.Module": (frozenset({"forward", "extra_repr", "reset_parameters"}), ()),
    "torch.utils.data.Dataset": (frozenset({"__getitem__", "__len__"}), ()),
    "torch.autograd.Function": (frozenset({"forward", "backward"}), ()),
}
"""A base class from outside the bricks -> the method names (and name prefixes) it calls itself."""

FRAMEWORK_CALLING_DECORATORS = {
    "pytest.fixture": "pytest", "fixture": "pytest", "pytest.hookimpl": "pytest",
    "hookimpl": "pytest", "atexit.register": "atexit", "traitlets.observe": "traitlets",
    "observe": "traitlets", "traitlets.validate": "traitlets", "validate": "traitlets",
    "traitlets.default": "traitlets",
}

HOOK_STRING = re.compile(r"^([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*):([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)$")
"""``package.module:function`` or ``package.module:Class.method`` (entry-point syntax)."""

PROPERTY_DECORATORS = frozenset({"property", "functools.cached_property", "cached_property"})
DUNDER_SKIP = frozenset({"__init__", "__new__"})
"""Constructors are reached by ``Class(...)``, which a static call graph already links."""

PYTEST_FILE = re.compile(r"^(test_.*|.*_test|conftest)\.py$")


class UsageError(Exception):
    """The input cannot be read (exit 2)."""


# ------------------------------------------------------------------------------- data model


@dataclass(frozen=True)
class Edge:
    brick: str
    caller: str
    callee: str
    kind: str
    site: str
    confidence: str
    via: str
    resolved: bool = True


@dataclass
class Module:
    """One parsed file of a brick."""

    brick: str
    name: str
    rel: str
    tree: ast.Module
    in_package: bool
    is_init: bool
    lines: list[str] | None = None
    """For notebooks: the site prefix (``x.ipynb:cellN``) of each line of the joined source."""
    defs: dict[str, str] = field(default_factory=dict)
    """qualname -> 'function' | 'method' | 'class'."""
    def_nodes: dict[str, ast.AST] = field(default_factory=dict)
    aliases: dict[str, tuple[str, str | None]] = field(default_factory=dict)
    """Local name -> (module, attribute or None) from the file's imports."""
    constants: dict[str, str] = field(default_factory=dict)
    """Module-level ``NAME = "string"``."""
    tables: dict[str, list[tuple[str, int]]] = field(default_factory=dict)
    """Dispatch table name (``TABLE`` or ``Class.TABLE``) -> [(callee id, line)]."""
    properties: set[str] = field(default_factory=set)

    def site(self, line: int) -> str:
        if self.lines is not None and 0 < line <= len(self.lines):
            return self.lines[line - 1]
        return f"{self.rel}:{line}"


@dataclass(frozen=True)
class Ref:
    """What an expression names: a module, a definition (``module:qualname``) or a table."""

    what: str  # "module" | "def" | "table" | "unknown"
    id: str
    def_kind: str = ""


# ------------------------------------------------------------------------------- reading bricks


def _iter_files(root: Path, suffixes: tuple[str, ...]) -> Iterator[Path]:
    """Files with these suffixes under ``root``, in a stable order, never entering ``SKIP_DIRS``."""
    found = []
    for folder, dirs, files in os.walk(root, followlinks=True):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        found.extend(Path(folder) / f for f in files if f.endswith(suffixes))
    yield from sorted(found)


def package_dirs(root: Path) -> list[Path]:
    """The brick's importable packages: ``src/<pkg>`` or a top-level folder with ``__init__.py``."""
    found = []
    for base in (root / "src", root):
        if base.is_dir():
            for child in sorted(base.iterdir()):
                if (child.is_dir() and (child / "__init__.py").is_file()
                        and child.name not in NOT_PACKAGES and not child.name.startswith(".")):
                    found.append(child)
        if found:
            break
    return found


def _module_name(root: Path, path: Path, packages: list[Path]) -> tuple[str, bool]:
    for package in packages:
        if path.is_relative_to(package):
            parts = list(path.relative_to(package.parent).with_suffix("").parts)
            if parts[-1] == "__init__":
                parts.pop()
            return ".".join(parts), True
    parts = list(path.relative_to(root).with_suffix("").parts)
    return ".".join(parts), False


def _notebook_source(path: Path, rel: str) -> tuple[str, list[str]] | None:
    try:
        cells = json.loads(path.read_text(encoding="utf-8")).get("cells", [])
    except (OSError, ValueError, AttributeError):
        return None
    source_lines: list[str] = []
    sites: list[str] = []
    for number, cell in enumerate(cells, start=1):
        if not isinstance(cell, dict) or cell.get("cell_type") != "code":
            continue
        text = cell.get("source", "")
        text = "".join(text) if isinstance(text, list) else str(text)
        lines = []
        for line in text.splitlines():
            stripped = line.lstrip()
            if stripped.startswith(("%", "!")):  # IPython magics and shell escapes are not Python
                line = line[: len(line) - len(stripped)] + "pass"
            lines.append(line)
        try:
            ast.parse("\n".join(lines))
        except (SyntaxError, ValueError):
            continue  # a cell that is not Python (or not complete) is left out, not the notebook
        source_lines.extend(lines)
        sites.extend(f"{rel}:cell{number}:{offset}" for offset in range(1, len(lines) + 1))
    return "\n".join(source_lines) + "\n", sites


def read_brick(root: Path) -> tuple[str, list[Module], list[str]]:
    """Parse every ``.py`` file and notebook of one brick; returns (brick, modules, unparsable)."""
    if not root.is_dir():
        raise UsageError(f"{root}: not a folder")
    brick = root.absolute().name
    packages = package_dirs(root)
    modules: list[Module] = []
    failed: list[str] = []
    for path in _iter_files(root, (".py", ".ipynb")):
        rel = path.relative_to(root).as_posix()
        name, in_package = _module_name(root, path, packages)
        lines = None
        if path.suffix == ".ipynb":
            notebook = _notebook_source(path, rel)
            if notebook is None:
                failed.append(rel)
                continue
            source, lines = notebook
            name = rel  # notebooks are not importable: the node id keeps the file name
        else:
            try:
                source = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                failed.append(rel)
                continue
        try:
            tree = ast.parse(source, filename=rel)
        except (SyntaxError, ValueError):
            failed.append(rel)
            continue
        modules.append(Module(brick, name, rel, tree, in_package, path.name == "__init__.py", lines))
    return brick, modules, failed


# ------------------------------------------------------------------------------- the index


def _body_defs(body: list[ast.stmt]) -> Iterator[ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef]:
    """Definitions of one block, including those under ``if``/``try``/``with``/loops."""
    for stmt in body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            yield stmt
        elif isinstance(stmt, (ast.If, ast.For, ast.AsyncFor, ast.While)):
            yield from _body_defs(stmt.body)
            yield from _body_defs(stmt.orelse)
        elif isinstance(stmt, (ast.Try, ast.TryStar)):
            yield from _body_defs(stmt.body)
            for handler in stmt.handlers:
                yield from _body_defs(handler.body)
            yield from _body_defs(stmt.orelse)
            yield from _body_defs(stmt.finalbody)
        elif isinstance(stmt, (ast.With, ast.AsyncWith)):
            yield from _body_defs(stmt.body)


def _nested_in_function(module: "Module", qual: str) -> bool:
    parent = qual.rpartition(".")[0]
    return bool(parent) and module.defs.get(parent) in {"function", "method"}


def _child_qual(parent_qual: str, parent_is_function: bool, name: str) -> str:
    if not parent_qual:
        return name
    return f"{parent_qual}.{name}"  # GR2's naming: nested functions as ``outer.inner``


def _decorator_text(node: ast.expr) -> str:
    node = node.func if isinstance(node, ast.Call) else node
    return dotted(node) or ""


def dotted(node: ast.AST) -> str | None:
    """``a.b.c`` for a Name/Attribute chain, else None."""
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return None


def _absolute(module: Module, level: int, target: str | None) -> str:
    if level == 0:
        return target or ""
    parts = module.name.split(".")
    base = parts if module.is_init else parts[:-1]
    if level > 1:
        base = base[: len(base) - (level - 1)]
    return ".".join([*base, *([target] if target else [])])


def index_module(module: Module) -> None:
    """Fill ``defs``, ``aliases``, ``constants`` and ``properties`` of one module."""

    def walk(body: list[ast.stmt], qual: str, is_function: bool, in_class: bool) -> None:
        for node in _body_defs(body):
            child = _child_qual(qual, is_function, node.name)
            if isinstance(node, ast.ClassDef):
                module.defs[child] = "class"
                module.def_nodes[child] = node
                walk(node.body, child, False, True)
            else:
                module.defs[child] = "method" if in_class else "function"
                module.def_nodes[child] = node
                if in_class and any(_decorator_text(d) in PROPERTY_DECORATORS or
                                    _decorator_text(d).endswith((".getter", ".setter"))
                                    for d in node.decorator_list):
                    module.properties.add(child)
                walk(node.body, child, True, False)

    walk(module.tree.body, "", False, False)
    for node in ast.walk(module.tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    module.aliases[alias.asname] = (alias.name, None)
                else:
                    top = alias.name.split(".")[0]
                    module.aliases.setdefault(top, (top, None))
        elif isinstance(node, ast.ImportFrom):
            base = _absolute(module, node.level, node.module)
            for alias in node.names:
                if alias.name != "*":
                    module.aliases[alias.asname or alias.name] = (base, alias.name)
    for stmt in module.tree.body:
        if (isinstance(stmt, ast.Assign) and isinstance(stmt.value, ast.Constant)
                and isinstance(stmt.value.value, str)):
            for target in stmt.targets:
                if isinstance(target, ast.Name):
                    module.constants[target.id] = stmt.value.value


def attribute_names(modules: Iterable[Module]) -> Counter[str]:
    """How many times each name is defined as a member: method, class-level field, ``self.x =``."""
    seen: Counter[str] = Counter()
    for module in modules:
        for qual, kind in module.defs.items():
            if kind == "method" and qual not in module.properties:
                seen[qual.rpartition(".")[2]] += 1
            elif qual in module.properties and not any(
                    _decorator_text(d).endswith((".setter", ".deleter"))
                    for d in getattr(module.def_nodes[qual], "decorator_list", [])):
                seen[qual.rpartition(".")[2]] += 1
        for node in ast.walk(module.tree):
            if isinstance(node, ast.ClassDef):
                for stmt in node.body:
                    if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                        seen[stmt.target.id] += 1
                    elif isinstance(stmt, ast.Assign):
                        for target in stmt.targets:
                            if isinstance(target, ast.Name):
                                seen[target.id] += 1
            elif (isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store)
                  and isinstance(node.value, ast.Name) and node.value.id in {"self", "cls"}):
                seen[node.attr] += 1
    return seen


class Index:
    """Every module of every brick, and name resolution across them."""

    def __init__(self, modules: Iterable[Module]):
        self.modules = list(modules)
        self.by_name: dict[str, Module] = {}
        self.local: dict[tuple[str, str], Module] = {}
        self._bases: dict[str, list[Ref]] = {}
        for module in self.modules:
            index_module(module)
            self.local[(module.brick, module.name)] = module
            if module.in_package:
                self.by_name.setdefault(module.name, module)
        named: dict[str, set[str]] = defaultdict(set)
        for module in self.modules:
            if module.in_package:
                for qual in module.properties:
                    named[qual.rpartition(".")[2]].add(f"{module.name}:{qual}")
        taken = attribute_names(self.modules)
        self.unique_properties = {
            name: next(iter(ids)) for name, ids in named.items()
            if len(ids) == 1 and "_" in name.strip("_") and taken[name] <= 1}
        """Property name -> its id, for a distinctive name (compound, with an underscore) that one
        property of the bricks has and no other attribute, field or method of the bricks uses."""

    def find_module(self, name: str, near: Module | None = None) -> Module | None:
        found = self.by_name.get(name)
        if found is None and near is not None:
            found = self.local.get((near.brick, name))
            if found is None and not near.in_package:
                folder = near.name.rpartition(".")[0]  # a sibling file of a test or tool
                found = self.local.get((near.brick, f"{folder}.{name}" if folder else name))
        return found

    def symbol(self, module_name: str, name: str, near: Module | None = None,
               depth: int = 0) -> Ref | None:
        """What ``name`` is in module ``module_name`` (follows re-exports)."""
        if depth > 8:
            return None
        module = self.find_module(module_name, near)
        submodule = self.find_module(f"{module_name}.{name}", near) if module_name else None
        if module is None:
            if submodule is not None:
                return Ref("module", submodule.name)
            return None
        if name in module.defs:
            return Ref("def", f"{module.name}:{name}", module.defs[name])
        if name in module.tables:
            return Ref("table", f"{module.name}:{name}")
        if name in module.aliases:
            target, attr = module.aliases[name]
            if attr is None:
                found = self.find_module(target, module)
                return Ref("module", found.name) if found else None
            return self.symbol(target, attr, module, depth + 1)
        if submodule is not None:
            return Ref("module", submodule.name)
        return Ref("unknown", f"{module.name}:{name}")

    def attribute(self, ref: Ref, name: str, near: Module | None = None) -> Ref | None:
        """``ref.name``: a module member, a class member (through bases) or nothing known."""
        if ref.what == "module":
            return self.symbol(ref.id, name, near)
        if ref.what == "def" and ref.def_kind == "class":
            return self.member(ref.id, name)
        return None

    def member(self, class_id: str, name: str, depth: int = 0) -> Ref | None:
        """``Class.name`` looked up in the class and its bases of the bricks (an approximate MRO)."""
        if depth > 12:
            return None
        module_name, _, qual = class_id.partition(":")
        module = self.find_module(module_name)
        if module is None:
            return None
        member = f"{qual}.{name}"
        if member in module.defs:
            return Ref("def", f"{module.name}:{member}", module.defs[member])
        if member in module.tables:
            return Ref("table", f"{module.name}:{member}")
        for base in self.bases(class_id):
            if base.what == "def":
                found = self.member(base.id, name, depth + 1)
                if found is not None:
                    return found
        return None

    def bases(self, class_id: str) -> list[Ref]:
        if class_id not in self._bases:
            self._bases[class_id] = self._read_bases(class_id)
        return self._bases[class_id]

    def _read_bases(self, class_id: str) -> list[Ref]:
        module_name, _, qual = class_id.partition(":")
        module = self.find_module(module_name)
        node = module.def_nodes.get(qual) if module else None
        if not isinstance(node, ast.ClassDef):
            return []
        out = []
        for base in node.bases:
            ref = self.expr(base, module, Scope.module_scope(module))
            if ref is not None:
                out.append(ref)
            elif (text := dotted(base)) is not None:
                out.append(Ref("unknown", qualify(text, module)))
        return out

    def expr(self, node: ast.AST, module: Module, scope: "Scope") -> Ref | None:
        """Resolve a Name/Attribute chain (or ``import_module("x")``) in a scope of a module."""
        if isinstance(node, ast.Name):
            return scope.lookup(node.id, self, module)
        if isinstance(node, ast.Attribute):
            if isinstance(node.value, ast.Name) and node.value.id in scope.self_names:
                return self.member(scope.self_names[node.value.id], node.attr)
            base = self.expr(node.value, module, scope)
            return self.attribute(base, node.attr, module) if base is not None else None
        if isinstance(node, ast.Call) and _call_name(node) in {"import_module", "__import__"}:
            name = _const_str(node.args[0]) if node.args else None
            found = self.find_module(name, module) if name else None
            return Ref("module", found.name) if found else None
        return None


def qualify(text: str, module: Module) -> str:
    """``np.mean`` -> ``numpy.mean`` using the module's imports (for external names)."""
    head, _, rest = text.partition(".")
    if head in module.aliases:
        target, attr = module.aliases[head]
        full = f"{target}.{attr}" if attr else target
        return f"{full}.{rest}" if rest else full
    return text


def _const_str(node: ast.AST) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _call_name(node: ast.Call) -> str:
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return ""


# ------------------------------------------------------------------------------- scopes


def _params(node: ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda) -> list[str]:
    args = node.args
    names = [a.arg for a in [*args.posonlyargs, *args.args, *args.kwonlyargs]]
    if args.vararg:
        names.append(args.vararg.arg)
    if args.kwarg:
        names.append(args.kwarg.arg)
    return names


def assigned_names(tree: ast.AST) -> dict[int, set[str]]:
    """For each function of a tree (by ``id``): the names stored in its own body, in one walk."""
    out: dict[int, set[str]] = {}

    def walk(node: ast.AST, owner: set[str] | None) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for part in [*child.decorator_list, *child.args.defaults,
                             *(d for d in child.args.kw_defaults if d is not None)]:
                    walk(part, owner)
                mine = out.setdefault(id(child), set())
                for stmt in child.body:
                    walk(stmt, mine)
                continue
            if isinstance(child, ast.Name) and isinstance(child.ctx, (ast.Store, ast.Del)):
                if owner is not None:
                    owner.add(child.id)
            elif isinstance(child, (ast.Global, ast.Nonlocal)) and owner is not None:
                owner.difference_update(child.names)  # rebinding a global is not a local
                continue
            walk(child, owner)

    walk(tree, None)
    return out


@dataclass
class Scope:
    kind: str  # "module" | "class" | "function"
    qual: str
    defs: dict[str, str]
    """Names of definitions made directly in this block -> their qualname."""
    params: set[str]
    self_names: dict[str, str]
    """For a method: its first parameter -> the class id (``self`` / ``cls``)."""
    parent: "Scope | None" = None
    class_id: str | None = None

    stores: set[str] = field(default_factory=set)

    @property
    def locals(self) -> set[str]:
        """Parameters and names assigned in the function."""
        return self.params | self.stores

    @staticmethod
    def module_scope(module: Module) -> "Scope":
        defs = {d.name: d.name for d in _body_defs(module.tree.body)}
        return Scope("module", "", defs, set(), {})

    def lookup(self, name: str, index: Index, module: Module) -> Ref | None:
        scope: Scope | None = self
        first = True
        while scope is not None:
            if scope.kind == "module":
                break
            if scope.kind == "function" or first:
                if name in scope.defs:
                    qual = scope.defs[name]
                    return Ref("def", f"{module.name}:{qual}", module.defs.get(qual, "function"))
                if scope.kind == "function" and name in scope.locals:
                    return None  # a local variable shadows any global of that name
            first = False
            scope = scope.parent
        if name in module.defs:
            return Ref("def", f"{module.name}:{name}", module.defs[name])
        if name in module.tables:
            return Ref("table", f"{module.name}:{name}")
        if name in module.aliases:
            target, attr = module.aliases[name]
            if attr is None:
                found = index.find_module(target, module)
                return Ref("module", found.name) if found else None
            return index.symbol(target, attr, module)
        return None


# ------------------------------------------------------------------------------- edge finder


def _registers(node: ast.AST) -> bool:
    """Does a decorator's body store a function parameter in a container (a registry)?"""
    params: set[str] = set()
    for inner in ast.walk(node):
        if isinstance(inner, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            params.update(_params(inner))
    for inner in ast.walk(node):
        if isinstance(inner, ast.Assign) and isinstance(inner.value, ast.Name) and inner.value.id in params:
            if any(isinstance(t, ast.Subscript) for t in inner.targets):
                return True
        if isinstance(inner, ast.Call) and isinstance(inner.func, ast.Attribute):
            if inner.func.attr in {"append", "add", "register", "setdefault", "insert", "extend"}:
                if any(isinstance(a, ast.Name) and a.id in params for a in inner.args):
                    return True
            if inner.func.attr == "update" and any(
                    isinstance(a, ast.Dict) and any(isinstance(v, ast.Name) and v.id in params
                                                    for v in a.values) for a in inner.args):
                return True
    return False


class Finder(ast.NodeVisitor):
    """Walk one module and collect its dynamic edges."""

    def __init__(self, index: Index, module: Module, edges: list[Edge], collect_tables: bool):
        self.index = index
        self.module = module
        self.edges = edges
        self.collect_tables = collect_tables
        self.scope = Scope.module_scope(module)
        self.consumed: set[int] = set()
        self.docstrings: set[int] = set()
        self.stores = {} if collect_tables else assigned_names(module.tree)
        self.by_name_seen: set[tuple[str, str]] = set()

    def collect(self) -> None:
        """Pass 1: only the module- and class-level dispatch tables (no full walk)."""

        def block(body: list[ast.stmt]) -> None:
            for stmt in body:
                if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
                    self._table(stmt.targets[0], stmt.value)
                elif isinstance(stmt, ast.AnnAssign) and stmt.value is not None:
                    self._table(stmt.target, stmt.value)
                elif isinstance(stmt, ast.ClassDef):
                    outer = self.scope
                    self.scope = self._enter("class", stmt, self._qual(stmt.name))
                    block(stmt.body)
                    self.scope = outer
                elif isinstance(stmt, (ast.If, ast.With, ast.Try, ast.TryStar)):
                    for part in ("body", "orelse", "finalbody"):
                        block(getattr(stmt, part, []))
                    for handler in getattr(stmt, "handlers", []):
                        block(handler.body)

        block(self.module.tree.body)

    # -- helpers

    @property
    def caller(self) -> str:
        scope = self.scope
        return f"{self.module.name}:{scope.qual or '<module>'}"

    def emit(self, kind: str, callee: str, line: int, confidence: str, via: str,
             resolved: bool = True, caller: str | None = None) -> None:
        if self.collect_tables:
            return
        self.edges.append(Edge(self.module.brick, caller or self.caller, callee, kind,
                               self.module.site(line), confidence, via, resolved))

    def resolve(self, node: ast.AST) -> Ref | None:
        return self.index.expr(node, self.module, self.scope)

    def text(self, node: ast.AST) -> str | None:
        found = dotted(node)
        return qualify(found, self.module) if found else None

    # -- scopes

    def _enter(self, kind: str, node: ast.AST, qual: str) -> Scope:
        body = getattr(node, "body", [])
        defs = {d.name: _child_qual(qual, kind == "function", d.name) for d in _body_defs(body)}
        self_names: dict[str, str] = {}
        class_id = None
        if kind == "class":
            class_id = f"{self.module.name}:{qual}"
        locals_: set[str] = set()
        if kind == "function":
            params = _params(node)
            locals_ = set(params)
            decorators = {_decorator_text(d) for d in node.decorator_list}
            if self.scope.kind == "class" and params and "staticmethod" not in decorators:
                self_names[params[0]] = self.scope.class_id or ""
            else:  # a closure inside a method still sees the method's self, unless it rebinds it
                self_names = {k: v for k, v in self.scope.self_names.items() if k not in locals_}
        scope = Scope(kind, qual, defs, locals_, self_names, self.scope, class_id,
                      self.stores.get(id(node), set()))
        return scope

    def _qual(self, name: str) -> str:
        return _child_qual(self.scope.qual, self.scope.kind == "function", name)

    def _docstring(self, body: list[ast.stmt]) -> None:
        if body and isinstance(body[0], ast.Expr) and _const_str(body[0].value) is not None:
            self.docstrings.add(id(body[0].value))

    def visit_Module(self, node: ast.Module) -> None:
        self._docstring(node.body)
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        qual = self._qual(node.name)
        self._decorators(node, qual)
        for child in [*node.bases, *node.keywords]:
            self.visit(child)
        self._docstring(node.body)
        outer, self.scope = self.scope, self._enter("class", node, qual)
        for stmt in node.body:
            self.visit(stmt)
        self.scope = outer
        if not self.collect_tables:
            self._class_hooks(node, qual)

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        qual = self._qual(node.name)
        self._decorators(node, qual)
        for default in [*node.args.defaults, *node.args.kw_defaults]:
            if default is not None:
                self.visit(default)
        self._docstring(node.body)
        in_class = self.scope.kind == "class"
        if not self.collect_tables:
            self._function_hooks(node, qual, in_class)
        outer, self.scope = self.scope, self._enter("function", node, qual)
        for stmt in node.body:
            self.visit(stmt)
        self.scope = outer

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Lambda(self, node: ast.Lambda) -> None:
        outer = self.scope
        self.scope = Scope("function", outer.qual, {}, set(_params(node)), dict(outer.self_names),
                           outer, outer.class_id)
        self.scope.qual = outer.qual  # a lambda's calls are attributed to its enclosing function
        self.visit(node.body)
        self.scope = outer

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self.visit(node.target)
        if node.value is not None:
            self._table(node.target, node.value)  # first: marks the table's entries as used
            self.visit(node.value)

    def visit_Assign(self, node: ast.Assign) -> None:
        for target in node.targets:
            self.visit(target)
        if len(node.targets) == 1:
            self._table(node.targets[0], node.value)
        self.visit(node.value)

    def visit_arg(self, node: ast.arg) -> None:
        return  # annotations are not calls

    # -- decorators and hooks

    def _decorators(self, node: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef, qual: str) -> None:
        callee = f"{self.module.name}:{qual}"
        for decorator in node.decorator_list:
            target = decorator.func if isinstance(decorator, ast.Call) else decorator
            self.consumed.add(id(target))
            if isinstance(decorator, ast.Call):
                for arg in [*decorator.args, *(k.value for k in decorator.keywords)]:
                    self.visit(arg)
            text = self.text(target) or ""
            ref = self.resolve(target)
            line = decorator.lineno
            if ref is not None and ref.what == "def" and ref.def_kind in {"function", "method"}:
                node_def = self.index.find_module(ref.id.partition(":")[0])
                definition = node_def.def_nodes.get(ref.id.partition(":")[2]) if node_def else None
                registers = definition is not None and _registers(definition)
                self.emit("registry" if registers else "decorator", callee, line,
                          "high" if registers else "medium", f"@{text}", caller=ref.id)
                if not isinstance(decorator, ast.Call):  # ``@d`` calls d; ``@d(...)`` is a call already
                    self.emit("decorator", ref.id, line, "high", f"@{text} applied")
            elif (isinstance(target, ast.Attribute) and target.attr == "register"
                  and (base := self.resolve(target.value)) is not None and base.what == "def"):
                self.emit("registry", callee, line, "high", f"@{text}", caller=base.id)
            elif text in FRAMEWORK_CALLING_DECORATORS or (
                    raw := dotted(target) or "") in FRAMEWORK_CALLING_DECORATORS:
                name = FRAMEWORK_CALLING_DECORATORS.get(text) or FRAMEWORK_CALLING_DECORATORS[raw]
                if name == "pytest" and text.endswith("fixture"):
                    continue  # fixtures are linked to their users (kind fixture) by the pytest pass
                self.emit("framework_hook", callee, line, "high", f"@{text}",
                          caller=f"framework:{name}")

    def _function_hooks(self, node: ast.FunctionDef | ast.AsyncFunctionDef, qual: str,
                        in_class: bool) -> None:
        callee = f"{self.module.name}:{qual}"
        name = node.name
        line = node.lineno
        if self.scope.kind == "module" and name in {"__getattr__", "__dir__"}:
            self.emit("framework_hook", callee, line, "high", f"module {name}",
                      caller="framework:module-attribute")
        elif in_class and name.startswith("__") and name.endswith("__") and name not in DUNDER_SKIP:
            self.emit("dunder", callee, line, "high", name, caller="framework:python-data-model")
        filename = Path(self.module.rel).name
        if PYTEST_FILE.match(filename):
            if filename == "conftest.py" and self.scope.kind == "module" and name.startswith("pytest_"):
                self.emit("framework_hook", callee, line, "high", name, caller="framework:pytest")
            elif name.startswith("test") and filename != "conftest.py" and (
                    self.scope.kind == "module" or
                    (in_class and self.scope.qual.rpartition(".")[2].startswith("Test"))):
                self.emit("root", callee, line, "high", "pytest collection", caller="framework:pytest")

    def _class_hooks(self, node: ast.ClassDef, qual: str) -> None:
        class_id = f"{self.module.name}:{qual}"
        methods = [d for d in _body_defs(node.body) if not isinstance(d, ast.ClassDef)]
        external = self._external_bases(class_id, set())
        for method in methods:
            callee = f"{class_id}.{method.name}"
            for base_text in external:
                names, prefixes = FRAMEWORK_BASES.get(base_text, (frozenset(), ()))
                if method.name in names or (prefixes and method.name.startswith(prefixes)):
                    self.emit("framework_hook", callee, method.lineno, "high",
                              f"{base_text}.{method.name}", caller=f"framework:{base_text}")
                    break
            for base in self.index.bases(class_id):
                if base.what == "def":
                    found = self.index.member(base.id, method.name)
                    if found is not None and found.what == "def" and found.id != callee:
                        self.emit("override", callee, method.lineno, "medium",
                                  "virtual dispatch", caller=found.id)

    def _external_bases(self, class_id: str, seen: set[str]) -> set[str]:
        """Dotted names of the bases from outside the bricks, through bases of the bricks."""
        if class_id in seen:
            return set()
        seen.add(class_id)
        out = set()
        for base in self.index.bases(class_id):
            if base.what == "def":
                out |= self._external_bases(base.id, seen)
            elif base.what == "unknown":
                out.add(base.id)
        return out

    # -- dispatch tables

    def _table_targets(self, value: ast.AST) -> list[tuple[str, int]]:
        elements: list[ast.AST] = []
        if isinstance(value, ast.Dict):
            elements = [v for v in value.values]
        elif isinstance(value, (ast.List, ast.Tuple, ast.Set)):
            elements = list(value.elts)
        elif isinstance(value, ast.Call) and _call_name(value) in {"dict", "MappingProxyType"}:
            elements = [k.value for k in value.keywords]
            if value.args:
                elements.extend(self._table_elements(value.args[0]))
        out = []
        for element in elements:
            if isinstance(element, (ast.Tuple, ast.List)):  # (name, function) pairs
                inner = element.elts
            else:
                inner = [element]
            for item in inner:
                ref = self.resolve(item) if isinstance(item, (ast.Name, ast.Attribute)) else None
                if ref is not None and ref.what == "def" and ref.def_kind in {"function", "method"}:
                    out.append((ref.id, getattr(item, "lineno", 0)))
                    self.consumed.add(id(item))
        return out

    def _table_elements(self, node: ast.AST) -> list[ast.AST]:
        if isinstance(node, ast.Dict):
            return list(node.values)
        if isinstance(node, (ast.List, ast.Tuple)):
            return list(node.elts)
        return []

    def _table(self, target: ast.AST, value: ast.AST) -> None:
        if not isinstance(value, (ast.Dict, ast.List, ast.Tuple, ast.Set, ast.Call)):
            return
        targets = self._table_targets(value)
        if not targets:
            return
        if self.scope.kind in {"module", "class"} and isinstance(target, ast.Name):
            name = target.id if self.scope.kind == "module" else f"{self.scope.qual}.{target.id}"
            if self.collect_tables:
                self.module.tables[name] = targets
            return
        if not self.collect_tables:  # a table built inside a function is used by that function
            for callee, line in targets:
                self.emit("dispatch", callee, line, "medium", "local table")

    def _read_table(self, ref: Ref, node: ast.AST) -> None:
        module_name, _, name = ref.id.partition(":")
        module = self.index.find_module(module_name, self.module)
        for callee, _ in (module.tables.get(name, []) if module else []):
            self.emit("dispatch", callee, node.lineno, "medium", f"table {name}")

    # -- calls and references

    def visit_Call(self, node: ast.Call) -> None:
        self.consumed.add(id(node.func))
        name = _call_name(node)
        func_text = self.text(node.func) or name
        line = node.lineno
        if name == "getattr" and isinstance(node.func, ast.Name) and len(node.args) >= 2:
            self._getattr(node)
        elif name in {"import_module", "__import__"}:
            self._import_module(node)
        elif name in {"entry_points", "select"} and not self.collect_tables:
            group = next((k.value for k in node.keywords if k.arg == "group"), None)
            if group is not None:
                value = _const_str(group)
                if value is None and isinstance(group, ast.Name):
                    value = self.module.constants.get(group.id)
                    if value is None and (ref := self.resolve(group)) is not None and ref.what == "unknown":
                        owner = self.index.find_module(ref.id.partition(":")[0])
                        value = owner.constants.get(ref.id.partition(":")[2]) if owner else None
                self.emit("plugin_loader", f"entrypoint:{value or '?'}", line,
                          "high" if value else "low", func_text, resolved=value is not None)
        kind = self._call_kind(node, name, func_text)
        for position, arg in enumerate(node.args):
            if name == "getattr" and position == 0:
                continue
            self._callable_value(arg, kind, func_text, line)
        for keyword in node.keywords:
            kw_kind = kind
            if kind == "callable_arg" and keyword.arg and CALLABLE_KEYWORDS.match(keyword.arg):
                kw_kind = "callback" if keyword.arg.startswith(("on_", "callback")) else "higher_order"
            if name in THREAD_CLASSES and keyword.arg in {"target", "initializer"}:
                kw_kind = "executor"
            self._callable_value(keyword.value, kw_kind, f"{func_text}({keyword.arg}=)" if keyword.arg
                                 else func_text, line)
        self.visit(node.func)
        for arg in node.args:
            self.visit(arg)
        for keyword in node.keywords:
            self.visit(keyword.value)

    def _call_kind(self, node: ast.Call, name: str, func_text: str) -> str:
        receiver = dotted(node.func.value) if isinstance(node.func, ast.Attribute) else None
        if name in CALLBACK_CALLS:
            if name == "register" and not isinstance(node.func, ast.Attribute):
                return "callable_arg"
            return "callback"
        if name in EXECUTOR_CALLS:
            return "executor"
        if name in {"map", "starmap", "apply", "imap"} and receiver and EXECUTOR_RECEIVER.search(
                receiver.rpartition(".")[2]):
            return "executor"
        if name in THREAD_CLASSES:
            return "callable_arg"
        if name in HIGHER_ORDER_CALLS:
            return "higher_order"
        return "callable_arg"

    def _callable_value(self, node: ast.AST, kind: str, via: str, line: int, depth: int = 0) -> None:
        if depth > 3:
            return
        strong = kind in {"callback", "executor", "higher_order"}
        if isinstance(node, (ast.Name, ast.Attribute)):
            ref = self.resolve(node)
            if ref is not None and ref.what == "def":
                if self._is_property(ref):
                    self.consumed.add(id(node))
                    self.emit("property", ref.id, line, "high", "attribute read")
                elif ref.def_kind in {"function", "method"} or (strong and ref.def_kind == "class"):
                    self.consumed.add(id(node))
                    confidence = "high" if strong else "medium"
                    self.emit(kind, ref.id, line, confidence, via)
            elif strong and isinstance(node, ast.Attribute) and ref is None and (
                    isinstance(node.value, ast.Name) and node.value.id in self.scope.self_names):
                self.emit(kind, f"{self.scope.self_names[node.value.id]}.{node.attr}", line, "low",
                          via, resolved=False)
        elif isinstance(node, ast.Lambda) and strong:
            for inner in ast.walk(node.body):
                if isinstance(inner, ast.Call):
                    lambda_scope = Scope("function", self.scope.qual, {}, set(_params(node)),
                                         dict(self.scope.self_names), self.scope, self.scope.class_id)
                    ref = self.index.expr(inner.func, self.module, lambda_scope)
                    if ref is not None and ref.what == "def":
                        self.consumed.add(id(inner.func))
                        self.emit(kind, ref.id, line, "high", f"{via} (lambda)")
        elif isinstance(node, ast.Call) and _call_name(node) in {"partial", "partialmethod"} and node.args:
            self._callable_value(node.args[0], kind if strong else "higher_order", f"{via} (partial)",
                                 line, depth + 1)
        elif isinstance(node, (ast.List, ast.Tuple, ast.Set)) and strong:
            for element in node.elts:
                self._callable_value(element, kind, via, line, depth + 1)

    def _getattr(self, node: ast.Call) -> None:
        owner_node, attr_node = node.args[0], node.args[1]
        owner = self.resolve(owner_node)
        if owner is None and isinstance(owner_node, ast.Name) and owner_node.id in self.scope.self_names:
            owner = Ref("def", self.scope.self_names[owner_node.id], "class")
        if owner is None or owner.what not in {"module", "def"}:
            return
        if owner.what == "def" and owner.def_kind != "class":
            return
        line = node.lineno
        name = _const_str(attr_node)
        if name is not None:
            ref = self.index.attribute(owner, name, self.module)
            if ref is not None and ref.what == "def":  # else a data attribute: no call
                self.emit("getattr", ref.id, line, "high", "getattr")
            return
        prefix = ""
        if isinstance(attr_node, ast.JoinedStr) and attr_node.values:
            prefix = _const_str(attr_node.values[0]) or ""
        elif isinstance(attr_node, ast.BinOp) and isinstance(attr_node.op, ast.Add):
            prefix = _const_str(attr_node.left) or ""
        candidates = self._members(owner)
        matched = [c for c in candidates if prefix and c.rpartition(":")[2].rpartition(".")[2].startswith(prefix)]
        if matched:
            for callee in matched:
                self.emit("getattr", callee, line, "medium", f"getattr prefix {prefix!r}")
        else:
            wildcard = f"{owner.id}.*" if owner.what == "def" else f"{owner.id}:*"
            self.emit("getattr", wildcard, line, "low", "getattr (computed name)", resolved=False)

    def _members(self, owner: Ref) -> list[str]:
        if owner.what == "module":
            module = self.index.find_module(owner.id, self.module)
            if module is None:
                return []
            return [f"{module.name}:{q}" for q, k in module.defs.items() if "." not in q and k != "class"]
        out: list[str] = []
        seen: set[str] = set()
        todo = [owner.id]
        while todo:
            class_id = todo.pop()
            if class_id in seen:
                continue
            seen.add(class_id)
            module_name, _, qual = class_id.partition(":")
            module = self.index.find_module(module_name)
            if module is None:
                continue
            for q, k in module.defs.items():
                if k == "method" and q.rpartition(".")[0] == qual:
                    out.append(f"{module.name}:{q}")
            todo.extend(b.id for b in self.index.bases(class_id) if b.what == "def")
        return out

    def _import_module(self, node: ast.Call) -> None:
        if not node.args:
            return
        name = _const_str(node.args[0])
        line = node.lineno
        if name is None:
            self.emit("import_module", "dynamic-import:*", line, "low", _call_name(node), resolved=False)
            return
        if node.keywords or len(node.args) > 1:
            package = next((_const_str(a) for a in node.args[1:2]), None)
            if name.startswith(".") and package:
                name = package + name if name != "." else package
        module = self.index.find_module(name, self.module)
        if module is not None:
            self.emit("import_module", f"{module.name}:<module>", line, "high", _call_name(node))

    def visit_Constant(self, node: ast.Constant) -> None:
        if isinstance(node.value, str) and id(node) not in self.docstrings:
            match = HOOK_STRING.match(node.value)
            if match:
                ref = _hook_target(self.index, match.group(1), match.group(2))
                if ref is not None:
                    self.emit("import_string", ref, node.lineno, "high",
                              f"hook string in {self.caller}", caller="dynamic-import:*")

    def _reference(self, node: ast.Name | ast.Attribute) -> None:
        if id(node) in self.consumed or not isinstance(node.ctx, ast.Load):
            return
        ref = self.resolve(node)
        if ref is None:
            target = self.index.unique_properties.get(node.attr) if isinstance(node, ast.Attribute) else None
            if target is not None and (self.caller, target) not in self.by_name_seen:
                self.by_name_seen.add((self.caller, target))  # one such guess per caller is enough
                self.emit("property", target, node.lineno, "low",
                          f"attribute .{node.attr} (receiver type unknown; only property of that name)")
            return
        if ref.what == "table":
            self.consumed.add(id(node))
            self._read_table(ref, node)
            return
        if ref.what != "def" or ref.def_kind not in {"function", "method"}:
            return
        self.consumed.add(id(node))
        if self._is_property(ref):
            self.emit("property", ref.id, node.lineno, "high", "attribute read")
        else:
            self.emit("reference", ref.id, node.lineno, "medium", "reference")

    def _is_property(self, ref: Ref) -> bool:
        module_name, _, qual = ref.id.partition(":")
        module = self.index.find_module(module_name, self.module)
        return module is not None and qual in module.properties

    def visit_Name(self, node: ast.Name) -> None:
        self._reference(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        self._reference(node)
        self.visit(node.value)


def _hook_target(index: Index, module_name: str, attr: str) -> str | None:
    module = index.find_module(module_name)
    if module is None:
        return None
    first, _, rest = attr.partition(".")
    ref = index.symbol(module.name, first)
    if ref is None or ref.what != "def":
        return None
    if rest:
        found = index.member(ref.id, rest) if ref.def_kind == "class" else None
        return found.id if found is not None and found.what == "def" else None
    return ref.id


# ------------------------------------------------------------------------------- pytest fixtures


def fixture_edges(index: Index, modules: list[Module]) -> list[Edge]:
    """Link each test and fixture to the fixtures it names as parameters (and ``usefixtures``)."""
    fixtures: dict[tuple[str, str], dict[str, str]] = defaultdict(dict)
    """(brick, folder) -> fixture name -> node id, for conftest.py files."""
    in_file: dict[int, dict[str, str]] = {}
    for module in modules:
        if not PYTEST_FILE.match(Path(module.rel).name):
            continue
        own: dict[str, str] = {}
        for qual, node in module.def_nodes.items():
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) or _nested_in_function(module, qual):
                continue
            for decorator in node.decorator_list:
                text = _decorator_text(decorator)
                if text in {"pytest.fixture", "fixture"}:
                    name = node.name
                    if isinstance(decorator, ast.Call):
                        name = next((_const_str(k.value) for k in decorator.keywords
                                     if k.arg == "name"), None) or name
                    own[name] = f"{module.name}:{qual}"
        in_file[id(module)] = own
        if Path(module.rel).name == "conftest.py":
            fixtures[(module.brick, str(Path(module.rel).parent))].update(own)
    edges = []
    for module in modules:
        if id(module) not in in_file:
            continue
        visible: dict[str, str] = {}
        folder = Path(module.rel).parent
        chain = [folder, *folder.parents]
        for directory in reversed(chain):
            visible.update(fixtures.get((module.brick, str(directory)), {}))
        visible.update(in_file[id(module)])
        for qual, node in module.def_nodes.items():
            if _nested_in_function(module, qual):
                continue
            caller = f"{module.name}:{qual}"
            names = [] if isinstance(node, ast.ClassDef) else [(p, node.lineno) for p in _params(node)]
            for decorator in node.decorator_list:
                if isinstance(decorator, ast.Call) and _decorator_text(decorator).endswith("usefixtures"):
                    names.extend((v, decorator.lineno) for a in decorator.args
                                 if (v := _const_str(a)) is not None)
            for name, line in names:
                target = visible.get(name)
                if target is not None and target != caller:
                    edges.append(Edge(module.brick, caller, target, "fixture", module.site(line),
                                      "high", f"parameter {name}"))
    return edges


# ------------------------------------------------------------------------------- entry points


def _entry_line(text: str, needle: str) -> int:
    for number, line in enumerate(text.splitlines(), start=1):
        if needle in line:
            return number
    return 1


def _entry_target(index: Index, target: str) -> tuple[str, bool]:
    module_name, _, attr = target.strip().partition(":")
    attr = attr.split("[")[0].strip()
    module_name = module_name.strip()
    if not attr:
        module = index.find_module(module_name)
        return (f"{module.name}:<module>", True) if module else (f"{module_name}:<module>", False)
    found = _hook_target(index, module_name, attr)
    return (found, True) if found else (f"{module_name}:{attr}", False)


def entry_point_edges(index: Index, root: Path, brick: str) -> list[Edge]:
    """Edges ``entrypoint:<group>`` -> target for each declared script or entry point."""
    declared: list[tuple[str, str, str, str, int]] = []  # group, name, target, file, line
    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        text = pyproject.read_text(encoding="utf-8")
        try:
            project = tomllib.loads(text).get("project", {})
        except tomllib.TOMLDecodeError:
            project = {}
        groups = {"console_scripts": project.get("scripts", {}),
                  "gui_scripts": project.get("gui-scripts", {}),
                  **project.get("entry-points", {})}
        for group, entries in groups.items():
            for name, target in (entries or {}).items():
                declared.append((group, name, target, "pyproject.toml",
                                 _entry_line(text, f"{name} = \"{target}\"")))
    setup = root / "setup.py"
    if setup.is_file():
        text = setup.read_text(encoding="utf-8")
        try:
            tree = ast.parse(text)
        except SyntaxError:
            tree = ast.Module(body=[], type_ignores=[])
        for node in ast.walk(tree):
            if isinstance(node, ast.keyword) and node.arg == "entry_points" and isinstance(node.value, ast.Dict):
                for key, value in zip(node.value.keys, node.value.values):
                    group = _const_str(key) if key is not None else None
                    items = value.elts if isinstance(value, (ast.List, ast.Tuple)) else [value]
                    for item in items:
                        spec = _const_str(item)
                        if group and spec and "=" in spec:
                            name, _, target = spec.partition("=")
                            declared.append((group, name.strip(), target.strip(), "setup.py", item.lineno))
    edges = []
    for group, name, target, filename, line in declared:
        callee, resolved = _entry_target(index, target)
        edges.append(Edge(brick, f"entrypoint:{group}", callee, "entry_point", f"{filename}:{line}",
                          "high" if resolved else "low", name, resolved))
    return edges


def data_hook_edges(index: Index, root: Path, brick: str, packages: list[Path]) -> list[Edge]:
    """``"module:function"`` strings in the JSON package data (provider declarations, hooks)."""
    edges = []
    for package in packages:
        for path in _iter_files(package, (".json",)):
            rel = path.relative_to(root).as_posix()
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            for number, line in enumerate(text.splitlines(), start=1):
                for value in re.findall(r'"([^"\\]+)"', line):
                    match = HOOK_STRING.match(value)
                    if match and (target := _hook_target(index, match.group(1), match.group(2))):
                        edges.append(Edge(brick, "dynamic-import:*", target, "import_string",
                                          f"{rel}:{number}", "high", f"hook string in {rel}"))
    return edges


# ------------------------------------------------------------------------------- driver


def dedupe(edges: Iterable[Edge]) -> list[Edge]:
    """One edge per (brick, caller, callee, site): the strongest kind (``PRIORITY``) wins."""
    best: dict[tuple[str, str, str, str], Edge] = {}
    for edge in edges:
        key = (edge.brick, edge.caller, edge.callee, edge.site)
        if key not in best or PRIORITY[edge.kind] < PRIORITY[best[key].kind]:
            best[key] = edge
    return sorted(best.values(), key=lambda e: (e.brick, e.site.split(":")[0], _line_of(e.site),
                                                e.caller, e.callee, e.kind))


def _gr2_ids(edge: Edge, outside: dict[tuple[str, str], str]) -> Edge:
    """Name nodes outside a package ``Brick/path:qualname`` (resolution used dotted paths)."""

    def node(nid: str) -> str:
        module, sep, qual = nid.rpartition(":")
        key = outside.get((edge.brick, module))
        return f"{key}{sep}{qual}" if key and sep else nid

    caller, callee = node(edge.caller), node(edge.callee)
    if (caller, callee) == (edge.caller, edge.callee):
        return edge
    return Edge(edge.brick, caller, callee, edge.kind, edge.site, edge.confidence, edge.via, edge.resolved)


def _line_of(site: str) -> int:
    tail = site.rpartition(":")[2]
    return int(tail) if tail.isdigit() else 0


def find_edges(roots: list[Path]) -> tuple[list[Edge], dict[str, list[str]], dict[str, set[str]]]:
    """All dynamic edges of the bricks; also the unparsable files and each brick's package folders."""
    read = [read_brick(root) for root in roots]
    index = Index(module for _, modules, _ in read for module in modules)
    edges: list[Edge] = []
    for module in index.modules:  # pass 1: module- and class-level dispatch tables
        Finder(index, module, edges, collect_tables=True).collect()
    for module in index.modules:  # pass 2: edges
        Finder(index, module, edges, collect_tables=False).visit(module.tree)
    for root, (brick, modules, _) in zip(roots, read):
        edges.extend(fixture_edges(index, modules))
        edges.extend(entry_point_edges(index, root, brick))
        edges.extend(data_hook_edges(index, root, brick, package_dirs(root)))
    outside = {(m.brick, m.name): f"{m.brick}/{m.rel}" for m in index.modules if not m.in_package}
    edges = [_gr2_ids(edge, outside) for edge in edges]
    failed = {brick: bad for brick, _, bad in read}
    package_files = {brick: {p.relative_to(root).as_posix() + "/" for p in package_dirs(root)}
                     for root, (brick, _, _) in zip(roots, read)}
    return dedupe(edges), failed, package_files


def in_package(edge: Edge, package_files: dict[str, set[str]]) -> bool:
    """Is the edge's site inside one of the brick's package folders (``src/pkg/``)?"""
    return any(edge.site.startswith(prefix) for prefix in package_files.get(edge.brick, set()))


def markdown(edges: list[Edge], package_files: dict[str, set[str]], failed: dict[str, list[str]],
             examples: int = 3) -> str:
    bricks = sorted({e.brick for e in edges} | set(package_files))
    kinds = [k for k in PRIORITY if any(e.kind == k for e in edges)]
    out = ["# Dynamic edges per brick", "",
           "Counts of edges by kind; `pkg` counts only edges whose site is in the brick's package "
           "(tests, tools, notebooks and `app/` excluded).", ""]
    out.append("| kind | " + " | ".join(bricks) + " | total |")
    out.append("|---|" + "---:|" * (len(bricks) + 1))
    for kind in kinds:
        cells = []
        for brick in bricks:
            all_ = sum(1 for e in edges if e.brick == brick and e.kind == kind)
            pkg = sum(1 for e in edges if e.brick == brick and e.kind == kind and in_package(e, package_files))
            cells.append(f"{all_} ({pkg} pkg)" if all_ else "0")
        out.append(f"| {kind} | " + " | ".join(cells) + f" | {sum(1 for e in edges if e.kind == kind)} |")
    totals = [sum(1 for e in edges if e.brick == b) for b in bricks]
    out.append("| **all** | " + " | ".join(str(t) for t in totals) + f" | {len(edges)} |")
    unresolved = [sum(1 for e in edges if e.brick == b and not e.resolved) for b in bricks]
    out.append("| unresolved | " + " | ".join(str(u) for u in unresolved)
               + f" | {sum(unresolved)} |")
    out += ["", "## Examples (package code first)", ""]
    for brick in bricks:
        out += [f"### {brick}", ""]
        for kind in kinds:
            chosen = sorted((e for e in edges if e.brick == brick and e.kind == kind),
                            key=lambda e: (not in_package(e, package_files), not e.resolved))[:examples]
            for edge in chosen:
                out.append(f"- `{edge.kind}` `{edge.caller}` → `{edge.callee}` ({edge.via}; "
                           f"`{edge.site}`, {edge.confidence})")
        if failed.get(brick):
            out.append(f"- not parsed: {', '.join(failed[brick])}")
        out.append("")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("bricks", nargs="+", type=Path, help="checkout folders of the bricks")
    parser.add_argument("--format", choices=["jsonl", "json", "markdown"], default="jsonl")
    parser.add_argument("--package-only", action="store_true",
                        help="keep only edges whose site is in a brick's package")
    parser.add_argument("--out", type=Path, help="write here instead of standard output")
    args = parser.parse_args(argv)
    try:
        edges, failed, package_files = find_edges(args.bricks)
    except UsageError as error:
        print(f"dynamic_edges: {error}", file=sys.stderr)
        return 2
    if args.package_only:
        edges = [e for e in edges if in_package(e, package_files)]
    if args.format == "jsonl":
        text = "".join(json.dumps(asdict(e)) + "\n" for e in edges)
    elif args.format == "json":
        text = json.dumps({"format": FORMAT, "version": VERSION, "kinds": KINDS,
                           "unparsed": failed, "edges": [asdict(e) for e in edges]}, indent=1) + "\n"
    else:
        text = markdown(edges, package_files, failed) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
