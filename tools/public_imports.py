"""GR1: every import of another brick goes through that brick's public, declared API.

Given checkouts of two or more bricks, this tool finds every place where one brick uses a name of
another brick's package and reports, for each use:

- **private**: a component of the imported path (module, name or class member) starts with an
  underscore (``_name``; dunder names such as ``__version__`` are not private). A private use
  **fails** the check (exit 1): the home brick may rename it at any time, and a re-pin breaks;
- **not in ``__all__``**: the name is not declared public by the home brick: it is neither in the
  package's top-level ``__all__`` (its public API, ADR 0014 S5) nor in the ``__all__`` of a
  submodule that the top-level ``__all__`` itself lists (a declared public namespace, for example
  ``pkg.entry_errors``). Reported, never failing (yet);
- **unresolved**: the name is not bound in the module it is imported from (static reading). Reported,
  never failing: the import is already broken, or the module builds the name in a way the AST does
  not show.

A use is any of: ``import pkg.mod [as x]``, ``from pkg.mod import name``, an attribute chain on a
name bound to another brick's module (``x.sub.name``) or object (``Klass._member``, private members
only), the same through ``getattr(x, "name")`` with a constant string,
``importlib.import_module("pkg.mod")`` with a constant string, and an entry point of a brick's ``pyproject.toml`` (a hook another brick calls by path: its target may not be private).
``.py`` files and the code cells of ``.ipynb`` notebooks are read, in every folder of the brick
(source, tests, tools, notebooks); relative imports and a brick's use of its own package are not
cross-brick. Standard library only; nothing is imported or executed.

The counts are what this static reading finds, a lower bound and not proof that there is no other
use. Not followed: a name assigned from another (``y = x``), names a star import binds, members of
a call's result or an instance (``K()._x``), a name imported in one notebook cell and used in
another, and any name built at run time.

Not a gate yet: no brick runs it, and wiring it into a brick's checks is an owner decision
(``docs/gr/GR1-SURVEY-2026-12-21.md``). Usage::

    python tools/public_imports.py BRICK_DIR BRICK_DIR [...] [--format text|markdown|json]

``--removed-since REV`` asks another question, before a release (ADR 0018, check 2): which names do the
other bricks' packages use that the **first** brick had at REV (its last release) and no longer has?
A warning: it lists them and exits 0::

    python tools/public_imports.py RELEASED_BRICK USER_BRICK [...] --removed-since v0.10.0

It does not see changed arguments, a changed meaning or attributes of objects; the users' own tests do.

Exit status: 0 no private use, 1 a private use or a ``.py`` file that does not parse, 2 the input
is unusable (fewer than two bricks, a folder without a package).
"""

from __future__ import annotations

import argparse
import ast
import io
import json
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass, field
from pathlib import Path

SKIP_DIRS = frozenset(
    {".git", ".hg", ".tox", ".nox", ".venv", "venv", "env", "build", "dist", "node_modules",
     "__pycache__", ".ipynb_checkpoints", "site-packages", ".mypy_cache", ".pytest_cache",
     ".ruff_cache"}
)
"""Folders never read: tool caches, virtual environments and build outputs."""

NOT_PACKAGES = frozenset({"tests", "test", "tools", "docs", "notebooks", "scripts", "benchmarks",
                          "examples"})
"""Top-level folders of a flat (no ``src/``) layout that are never the brick's package."""


class UsageError(Exception):
    """The input cannot be checked (exit 2)."""


def is_private(part: str) -> bool:
    """``_x`` and ``__x`` are private; a dunder (``__x__``) is not."""
    return part.startswith("_") and not (part.startswith("__") and part.endswith("__") and len(part) > 4)


# ---------------------------------------------------------------- the home brick's modules


@dataclass
class ModuleInfo:
    path: Path
    exports: frozenset[str] | None
    """Static ``__all__``; None when the module has none or builds it dynamically."""
    bound: frozenset[str] | None
    """Names bound at module level; None when a star import or ``__getattr__`` hides them."""


def _literal_strings(node: ast.AST) -> list[str] | None:
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        out = []
        for elt in node.elts:
            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                out.append(elt.value)
            else:
                return None
        return out
    return None


def _top_level(body: list[ast.stmt]) -> Iterator[ast.stmt]:
    """Module-level statements, including those inside ``if``/``try``/``with`` blocks."""
    for stmt in body:
        yield stmt
        if isinstance(stmt, ast.If):
            yield from _top_level(stmt.body)
            yield from _top_level(stmt.orelse)
        elif isinstance(stmt, ast.Try | ast.TryStar):
            yield from _top_level(stmt.body)
            for handler in stmt.handlers:
                yield from _top_level(handler.body)
            yield from _top_level(stmt.orelse)
            yield from _top_level(stmt.finalbody)
        elif isinstance(stmt, ast.With):
            yield from _top_level(stmt.body)


def _target_names(target: ast.AST) -> Iterator[str]:
    if isinstance(target, ast.Name):
        yield target.id
    elif isinstance(target, (ast.Tuple, ast.List)):
        for elt in target.elts:
            yield from _target_names(elt)
    elif isinstance(target, ast.Starred):
        yield from _target_names(target.value)


def read_module(path: Path) -> ModuleInfo:
    """``__all__`` and the module-level names of one file, read without importing it."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (SyntaxError, UnicodeDecodeError, ValueError):
        return ModuleInfo(path, None, None)
    exports: list[str] | None = None
    dynamic = False
    bound: set[str] = set()
    opaque = False
    for stmt in _top_level(tree.body):
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bound.add(stmt.name)
            if stmt.name == "__getattr__":
                opaque = True
        elif isinstance(stmt, ast.Import):
            for alias in stmt.names:
                bound.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(stmt, ast.ImportFrom):
            for alias in stmt.names:
                if alias.name == "*":
                    opaque = True
                else:
                    bound.add(alias.asname or alias.name)
        elif isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
            names = [n for t in targets for n in _target_names(t)]
            bound.update(names)
            if "__all__" in names and stmt.value is not None:
                values = _literal_strings(stmt.value)
                if values is None:
                    dynamic = True
                elif isinstance(stmt, ast.AugAssign):
                    exports = (exports or []) + values
                else:
                    exports = values
        elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
            func = stmt.value.func
            if (isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name)
                    and func.value.id == "__all__" and func.attr in ("extend", "append")):
                arg = stmt.value.args[0] if stmt.value.args else None
                if func.attr == "append" and isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    exports = (exports or []) + [arg.value]
                elif func.attr == "extend" and arg is not None and _literal_strings(arg) is not None:
                    exports = (exports or []) + _literal_strings(arg)
                else:
                    dynamic = True
    return ModuleInfo(
        path,
        None if dynamic or exports is None else frozenset(exports),
        None if opaque else frozenset(bound),
    )


@dataclass
class Brick:
    name: str
    root: Path
    packages: dict[str, Path]
    """Top-level import name -> package folder."""
    modules: dict[str, Path] = field(default_factory=dict)
    """Dotted module name -> file (a package's ``__init__.py``)."""
    _info: dict[str, ModuleInfo] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        for pkg, folder in self.packages.items():
            for path in sorted(folder.rglob("*.py")):
                rel = path.relative_to(folder)
                if any(part in SKIP_DIRS for part in rel.parts):
                    continue
                parts = [pkg, *rel.with_suffix("").parts]
                if parts[-1] == "__init__":
                    parts.pop()
                self.modules[".".join(parts)] = path

    def is_module(self, dotted: str) -> bool:
        return dotted in self.modules

    def info(self, dotted: str) -> ModuleInfo | None:
        if dotted not in self.modules:
            return None
        if dotted not in self._info:
            self._info[dotted] = read_module(self.modules[dotted])
        return self._info[dotted]

    def public_api(self, package: str) -> frozenset[str] | None:
        """The top-level ``__all__`` of one of the brick's packages."""
        info = self.info(package)
        return info.exports if info else None


def find_packages(root: Path, files: Iterable[str] | None = None) -> dict[str, Path]:
    """The brick's import packages: ``src/<pkg>/__init__.py``, else ``<pkg>/__init__.py``.

    ``files`` (POSIX paths relative to ``root``) replaces reading the folder, so the same rule
    applies to a git revision listed with ``git ls-tree`` (GR2's ``tools/graph``).
    """
    if files is None:
        files = [f"{base}{child.name}/__init__.py" for base in ("src/", "")
                 if (root / base).is_dir() for child in (root / base).iterdir()
                 if child.is_dir() and (child / "__init__.py").is_file()]
    inits = sorted(rel for rel in files if rel.endswith("/__init__.py"))
    for base in ("src/", ""):
        found: dict[str, Path] = {}
        for rel in inits:
            if not rel.startswith(base):
                continue
            parts = rel[len(base):].split("/")
            if (len(parts) == 2 and parts[0].isidentifier() and parts[0] not in SKIP_DIRS
                    and not (base == "" and parts[0] in NOT_PACKAGES)):
                found[parts[0]] = root / (base + parts[0])
        if found:
            return found
    return {}


def load_bricks(roots: Iterable[Path]) -> list[Brick]:
    bricks: list[Brick] = []
    owner: dict[str, str] = {}
    for root in roots:
        root = root.resolve()
        if not root.is_dir():
            raise UsageError(f"{root}: not a folder")
        packages = find_packages(root)
        if not packages:
            raise UsageError(f"{root}: no package (src/<pkg>/__init__.py or <pkg>/__init__.py)")
        brick = Brick(root.name, root, packages)
        for pkg in packages:
            if pkg in owner:
                raise UsageError(f"package {pkg!r} is in both {owner[pkg]} and {brick.name}")
            owner[pkg] = brick.name
        bricks.append(brick)
    if len(bricks) < 2:
        raise UsageError("give at least two bricks: a cross-brick check needs an importer and a home")
    names = [b.name for b in bricks]
    if len(set(names)) != len(names):
        raise UsageError(f"two bricks have the same folder name: {sorted(names)}")
    return bricks


# ---------------------------------------------------------------- the uses


@dataclass(frozen=True)
class Use:
    importer: str
    """The brick whose file holds the use."""
    file: str
    """Path relative to the importer's root (POSIX)."""
    line: str
    """Line number; ``cell N, line M`` in a notebook."""
    home: str
    """The brick that owns the imported package."""
    module: str
    """The deepest module of the home brick the path resolves to."""
    name: str
    """The name used from ``module`` (``Klass.member`` for a member); empty for a module itself."""
    kind: str
    """``import``, ``from``, ``attribute``, ``member``, ``import_module`` or ``entry-point``."""
    private: bool
    in_all: bool | None
    """The top-level name is in the home package's ``__all__``; None: not applicable or unknown."""
    resolved: bool | None
    """The name is bound in ``module``; None when it cannot be read statically."""

    @property
    def target(self) -> str:
        return f"{self.module}.{self.name}" if self.name else self.module

    @property
    def where(self) -> str:
        """The importer's area: the first folder of the file (``src``, ``tests``, ``notebooks``...)."""
        head = self.file.split("/", 1)[0]
        return head if "/" in self.file else "."


class _Resolver:
    def __init__(self, bricks: list[Brick]) -> None:
        self.bricks = bricks
        self.by_package = {pkg: b for b in bricks for pkg in b.packages}

    def home(self, dotted: str) -> Brick | None:
        return self.by_package.get(dotted.split(".", 1)[0])

    def use(self, importer: Brick, file: str, line: str, dotted: str, kind: str,
            members: tuple[str, ...] = ()) -> Use | None:
        """Resolve ``dotted`` (a module path, maybe ending in a name) plus attribute ``members``."""
        home = self.home(dotted)
        if home is None or home is importer:
            return None
        parts = dotted.split(".") + list(members)
        module = parts[0]
        i = 1
        while i < len(parts) and home.is_module(f"{module}.{parts[i]}"):
            module = f"{module}.{parts[i]}"
            i += 1
        rest = parts[i:]
        if kind == "attribute" and not rest and not any(map(is_private, members)):
            return None  # ``x.sub`` alone: the ``import`` of the module was already recorded
        name = rest[0] if rest else ""
        # of an attribute chain, only private members are a contract question: the name alone, else
        # up to the first private one
        deep = min(1, len(rest) - 1) if kind not in ("attribute", "member") else next(
            (n for n, part in enumerate(rest) if n and is_private(part)), 0)
        member = ".".join(rest[1 : deep + 1])
        package = parts[0]
        private = any(is_private(p) for p in [*module.split("."), name, *member.split(".")] if p)
        api = home.public_api(package)
        if module == package and not name:
            in_all: bool | None = None  # the package itself is the public API
        elif kind == "entry-point":
            in_all = None  # a hook is reached by its path; ``__all__`` does not apply
        elif api is None or (name and name.split(".")[0].startswith("__")):
            in_all = None  # no static ``__all__``, or a dunder (``__version__``): not an API name
        elif module == package:
            in_all = name == "*" or name in api
        elif name:
            in_all = name.split(".")[0] in api or self._in_declared_module(home, module, name)
        else:  # a submodule itself: public only as a name of the package's ``__all__``
            in_all = module.count(".") == 1 and module.split(".")[1] in api
        resolved: bool | None = None
        if name and name != "*":
            info = home.info(module)
            if info is not None and info.bound is not None:
                resolved = name in info.bound or home.is_module(f"{module}.{name}")
        full_name = f"{name}.{member}" if member else name
        return Use(importer.name, file, line, home.name, module, full_name, kind, private, in_all,
                   resolved)


    @staticmethod
    def _in_declared_module(home: Brick, module: str, name: str) -> bool:
        """``pkg.sub.name`` where ``sub`` is in the package's ``__all__`` and ``name`` in ``sub``'s."""
        package, _, sub = module.partition(".")
        api = home.public_api(package) or frozenset()
        info = home.info(module)
        return ("." not in sub and sub in api and info is not None and info.exports is not None
                and name.split(".")[0] in info.exports)


def _parents(tree: ast.AST) -> dict[ast.AST, ast.AST]:
    parent: dict[ast.AST, ast.AST] = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parent[child] = node
    return parent


def _attribute(node: ast.AST) -> tuple[ast.AST, str] | None:
    """The object and name of ``x.name`` or ``getattr(x, "name")``; None for anything else."""
    if isinstance(node, ast.Attribute):
        return node.value, node.attr
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "getattr"
            and len(node.args) > 1 and isinstance(node.args[1], ast.Constant)
            and isinstance(node.args[1].value, str)):
        return node.args[0], node.args[1].value
    return None


def _chain(node: ast.AST) -> tuple[str, list[str]] | None:
    attrs: list[str] = []
    cur = node
    while (step := _attribute(cur)) is not None:
        cur, attr = step
        attrs.append(attr)
    if isinstance(cur, ast.Name):
        return cur.id, attrs[::-1]
    return None


def _is_parameter(name: str, node: ast.AST, parent: dict[ast.AST, ast.AST]) -> bool:
    """``name`` at ``node`` is a parameter of an enclosing function, not the imported name."""
    child, scope = node, parent.get(node)
    while scope is not None:
        if isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            body = scope.body if isinstance(scope.body, list) else [scope.body]
            a = scope.args
            names = {arg.arg for arg in (*a.posonlyargs, *a.args, *a.kwonlyargs, a.vararg, a.kwarg)
                     if arg is not None}
            if name in names and child in body:  # a default or a decorator is outside the scope
                return True
        child, scope = scope, parent.get(scope)
    return False


def _import_calls(tree: ast.AST) -> set[str]:
    """The names that call ``importlib.import_module`` in this file."""
    out = {"__import__", "import_module"}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "importlib":
            out |= {a.asname for a in node.names if a.name == "import_module" and a.asname}
    own = {node.name for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
    return out - own


def uses_in_tree(tree: ast.AST, resolver: _Resolver, importer: Brick, file: str,
                 line_of=str) -> list[Use]:
    """Every cross-brick use in one parsed file (or notebook cell)."""
    out: list[Use] = []
    modules: dict[str, str] = {}  # local name -> another brick's module
    objects: dict[str, str] = {}  # local name -> another brick's ``module.name``
    import_calls = _import_calls(tree)

    def add(use: Use | None) -> None:
        if use is not None:
            out.append(use)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if resolver.home(alias.name) in (None, importer):
                    continue
                add(resolver.use(importer, file, line_of(node.lineno), alias.name, "import"))
                if alias.asname:
                    modules[alias.asname] = alias.name
                else:
                    top = alias.name.split(".")[0]
                    modules[top] = top
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            home = resolver.home(node.module)
            if home in (None, importer):
                continue
            for alias in node.names:
                add(resolver.use(importer, file, line_of(node.lineno), f"{node.module}.{alias.name}"
                                 if alias.name != "*" else node.module, "from",
                                 ("*",) if alias.name == "*" else ()))
                if alias.name == "*":
                    continue
                local = alias.asname or alias.name
                dotted = f"{node.module}.{alias.name}"
                if home.is_module(dotted):
                    modules[local] = dotted
                else:
                    objects[local] = dotted
        elif isinstance(node, ast.Call):
            func = node.func
            called = (func.attr == "import_module" if isinstance(func, ast.Attribute) else
                      isinstance(func, ast.Name) and func.id in import_calls)
            if (called and node.args
                    and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
                add(resolver.use(importer, file, line_of(node.lineno), node.args[0].value,
                                 "import_module"))

    if modules or objects:
        parent = _parents(tree)
        for node in ast.walk(tree):
            outer = _attribute(parent[node]) if node in parent else None
            if _attribute(node) is None or (outer is not None and outer[0] is node):
                continue  # not a chain, or read as part of the longer one
            chain = _chain(node)
            if chain is None or _is_parameter(chain[0], node, parent):
                continue
            base, attrs = chain
            if base in modules:
                add(resolver.use(importer, file, line_of(node.lineno), modules[base], "attribute",
                                 tuple(attrs)))
            elif base in objects and any(map(is_private, attrs)):
                module, _, name = objects[base].rpartition(".")
                add(resolver.use(importer, file, line_of(node.lineno), module, "member",
                                 (name, *attrs)))
    return out


# ---------------------------------------------------------------- reading a brick


def _files(root: Path, suffix: str, folders: Iterable[Path] | None = None) -> Iterator[Path]:
    for path in sorted(p for folder in folders or [root] for p in folder.rglob(f"*{suffix}")):
        if not any(part in SKIP_DIRS for part in path.relative_to(root).parts[:-1]):
            yield path


def cell_source(cell: dict) -> str:
    source = cell.get("source", "")
    text = "".join(source) if isinstance(source, list) else str(source)
    # IPython magics and shell lines are not Python: each becomes ``pass`` at its indentation,
    # keeping the line numbers and the block it sits in.
    return "\n".join(line[: len(line) - len(line.lstrip())] + "pass"
                     if line.lstrip().startswith(("%", "!")) else line
                     for line in text.splitlines())


def scan_brick(brick: Brick, resolver: _Resolver, folders: Iterable[Path] | None = None,
               ) -> tuple[list[Use], list[str], list[str]]:
    """The brick's uses, the ``.py`` files that do not parse (errors) and notes (warnings).

    ``folders`` (inside the brick) limits what is read; the default is the whole checkout.
    """
    uses: list[Use] = []
    errors: list[str] = []
    notes: list[str] = []
    for path in _files(brick.root, ".py", folders):
        rel = path.relative_to(brick.root).as_posix()
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
        except (SyntaxError, UnicodeDecodeError, ValueError) as exc:
            errors.append(f"{brick.name}/{rel}: does not parse ({exc.__class__.__name__})")
            continue
        uses += uses_in_tree(tree, resolver, brick, rel)
    for path in _files(brick.root, ".ipynb", folders):
        rel = path.relative_to(brick.root).as_posix()
        try:
            cells = json.loads(path.read_text(encoding="utf-8")).get("cells", [])
        except (json.JSONDecodeError, UnicodeDecodeError, AttributeError):
            notes.append(f"{brick.name}/{rel}: not a readable notebook")
            continue
        for n, cell in enumerate(cells, 1):
            if cell.get("cell_type") != "code":
                continue
            try:
                tree = ast.parse(cell_source(cell), filename=f"{rel}#cell{n}")
            except SyntaxError:
                notes.append(f"{brick.name}/{rel}: cell {n} does not parse; not read")
                continue
            uses += uses_in_tree(tree, resolver, brick, rel,
                                 line_of=lambda ln, n=n: f"cell {n}, line {ln}")
    uses += entry_point_uses(brick, resolver)
    return uses, errors, notes


def entry_point_groups(text: str) -> dict[str, dict[str, str]]:
    """Group -> name -> target, as a ``pyproject.toml`` declares them (scripts are the group
    ``console_scripts``). What is malformed is left out."""
    try:
        project = tomllib.loads(text).get("project", {})
    except tomllib.TOMLDecodeError:
        return {}
    if not isinstance(project, dict):
        return {}
    more = project.get("entry-points")
    groups = {"console_scripts": project.get("scripts"), "gui_scripts": project.get("gui-scripts"),
              **(more if isinstance(more, dict) else {})}
    return {group: {name: target for name, target in found.items() if isinstance(target, str)}
            for group, found in groups.items() if isinstance(found, dict)}


def entry_point_uses(brick: Brick, resolver: _Resolver) -> list[Use]:
    """Hooks a brick declares for another brick (a group named after another brick's package).

    The group's owner calls the hook by its path, so the path is a cross-brick contract: the
    importer is the group's owner, the home the declaring brick.
    """
    path = brick.root / "pyproject.toml"
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    out: list[Use] = []
    lines = text.splitlines()
    for group, entries in sorted(entry_point_groups(text).items()):
        caller = resolver.home(group)
        if caller is None or caller is brick:
            continue
        for key, value in sorted(entries.items()):
            target = str(value).split("[", 1)[0].strip()
            module, _, attr = target.partition(":")
            dotted = f"{module}.{attr}" if attr else module
            line = next((str(i) for i, text in enumerate(lines, 1)
                         if text.split("=", 1)[0].strip().strip('"') == key and target in text), "?")
            use = resolver.use(caller, "", line, dotted, "entry-point")
            if use is None:  # the hook points outside the declaring brick: not a contract of its own
                continue
            out.append(Use(caller.name, f"(declared by {brick.name}) pyproject.toml", line,
                           brick.name, use.module, use.name, "entry-point", use.private, None,
                           use.resolved))
    return out


def check(roots: Iterable[Path]) -> tuple[list[Use], list[str], list[str]]:
    bricks = load_bricks(roots)
    resolver = _Resolver(bricks)
    uses: list[Use] = []
    errors: list[str] = []
    notes: list[str] = []
    for brick in bricks:
        u, e, n = scan_brick(brick, resolver)
        uses += u
        errors += e
        notes += n
    for brick in bricks:
        for pkg in brick.packages:
            if brick.public_api(pkg) is None:
                notes.append(f"{brick.name}: package {pkg} has no static __all__; "
                             "'in __all__' is unknown for its names")
    uses.sort(key=lambda u: (u.importer, u.home, u.file, _line_key(u.line), u.target))
    return uses, errors, notes


def _line_key(line: str) -> tuple[int, ...]:
    return tuple(int(t) for t in line.replace(",", " ").split() if t.isdigit()) or (0,)


# ---------------------------------------------------------------- before a release


def _export(repo: Path, rev: str, folder: Path) -> Path:
    """The Python files of ``repo`` at ``rev``, in ``folder/<repo's name>``."""
    done = subprocess.run(["git", "-C", str(repo), "archive", rev, "--", ":(glob)**/*.py"], capture_output=True)
    if done.returncode:
        raise UsageError(f"{repo}: cannot read revision {rev!r}: {done.stderr.decode('utf-8', 'replace').strip()}")
    out = folder / repo.name
    with tarfile.open(fileobj=io.BytesIO(done.stdout)) as archive:
        archive.extractall(out, filter="data")
    return out


def removed_names(home: Path, users: Iterable[Path], since: str) -> tuple[list[Use], list[str]]:
    """Uses in the packages of ``users`` that ``home`` answered at revision ``since`` and no longer does, and errors.

    Only package code is read: a user's tests, tools and notebooks are left out (ADR 0018, check 2).
    """
    home, users = home.resolve(), [u.resolve() for u in users]

    def of_home(root: Path) -> tuple[dict[tuple, Use], list[str]]:
        bricks = load_bricks([root, *users])
        resolver = _Resolver(bricks)
        found: dict[tuple, Use] = {}
        errors: list[str] = []
        for brick in bricks:
            uses, unparsed, _ = scan_brick(brick, resolver, brick.packages.values())
            errors += unparsed
            found |= {(u.importer, u.file, u.line, u.target): u for u in uses
                      if u.home == home.name and u.resolved is not False}
        return found, errors

    with tempfile.TemporaryDirectory(prefix="public_imports_") as tmp:
        before, _ = of_home(_export(home, since, Path(tmp)))
    after, errors = of_home(home)
    return [u for key, u in before.items() if key not in after], errors


def report_removed(uses: list[Use], errors: list[str], home: str, since: str, fmt: str) -> str:
    if fmt == "json":
        return json.dumps({"schema": 1, "home": home, "since": since, "errors": errors,
                           "removed": [asdict(u) | {"target": u.target} for u in uses]}, indent=1) + "\n"
    names = len({u.target for u in uses})
    total = f"{names} name(s) of {home} used by another brick's package are gone since {since} ({len(uses)} use(s))"
    if fmt == "markdown":
        rows = [f"| `{u.target}` | {u.importer}:`{u.file}:{u.line}` |" for u in uses]
        table = ["", "| Removed name | Used by |", "|---|---|", *rows] if rows else []
        return "\n".join([total + ".", *table, *[f"- **Error:** {e}" for e in errors]]) + "\n"
    return "\n".join([*[f"REMOVED {u.target}: used by {u.importer}/{u.file}:{u.line}" for u in uses],
                      *[f"ERROR {e}" for e in errors], total]) + "\n"


# ---------------------------------------------------------------- reports


def missing_from_all(uses: list[Use]) -> dict[str, Counter[str]]:
    """Per home brick: each top-level name used by another brick but not in ``__all__``, with its count."""
    out: dict[str, Counter[str]] = {}
    for u in uses:
        if u.in_all is False and not u.private:
            key = u.name.split(".")[0] if u.name else u.module.split(".", 1)[1]
            out.setdefault(u.home, Counter())[f"{key}  (from {u.module})"] += 1
    return out


def _flag(value: bool | None, yes: str = "yes", no: str = "no") -> str:
    return "?" if value is None else yes if value else no


def report_text(uses: list[Use], errors: list[str], notes: list[str]) -> str:
    lines: list[str] = []
    private = [u for u in uses if u.private]
    for u in private:
        lines.append(f"PRIVATE {u.importer}/{u.file}:{u.line}: {u.target} ({u.home}, {u.kind})")
    for e in errors:
        lines.append(f"ERROR {e}")
    missing = missing_from_all(uses)
    for home in sorted(missing):
        for key, count in sorted(missing[home].items()):
            lines.append(f"NOT-IN-__all__ {home}: {key} x{count}")
    for u in uses:
        if u.resolved is False:
            lines.append(f"UNRESOLVED {u.importer}/{u.file}:{u.line}: {u.target} ({u.home})")
    for n in notes:
        lines.append(f"NOTE {n}")
    lines.append(f"{len(uses)} cross-brick uses; {len(private)} private; "
                 f"{sum(u.in_all is False and not u.private for u in uses)} not in __all__ "
                 f"({sum(len(c) for c in missing.values())} distinct names); "
                 f"{sum(u.resolved is False for u in uses)} unresolved")
    return "\n".join(lines) + "\n"


def pair_counts(uses: list[Use]) -> list[tuple[str, str, int, int, int, int]]:
    """(importer, home, uses, private, not in __all__, distinct names not in __all__)."""
    rows: dict[tuple[str, str], list] = {}
    for u in uses:
        row = rows.setdefault((u.importer, u.home), [0, 0, 0, set()])
        row[0] += 1
        row[1] += u.private
        if u.in_all is False and not u.private:
            row[2] += 1
            row[3].add(u.name.split(".")[0] or u.module)
    return [(i, h, a, b, c, len(d)) for (i, h), (a, b, c, d) in sorted(rows.items())]


def report_markdown(uses: list[Use], errors: list[str], notes: list[str]) -> str:
    out = ["| Importer | Home | Uses | Private | Not declared | Distinct names not declared |",
           "|---|---|---:|---:|---:|---:|"]
    for row in pair_counts(uses):
        out.append("| {} | {} | {} | {} | {} | {} |".format(*row))
    out += ["", "| Importer file:line | Kind | Imported | Home | Private | Declared (`__all__`) | Resolved |",
            "|---|---|---|---|---|---|---|"]
    for u in uses:
        out.append(f"| {u.importer}:`{u.file}:{u.line}` | {u.kind} | `{u.target}` | {u.home} | "
                   f"{_flag(u.private, '**yes**')} | {_flag(u.in_all, 'yes', '**no**')} | "
                   f"{_flag(u.resolved, 'yes', '**no**')} |")
    out += [""] * bool(errors or notes)
    out += [f"- **Error:** {e}" for e in errors] + [f"- Note: {n}" for n in notes]
    return "\n".join(out) + "\n"


def report_json(uses: list[Use], errors: list[str], notes: list[str]) -> str:
    return json.dumps({"schema": 1, "uses": [asdict(u) | {"target": u.target} for u in uses],
                       "errors": errors, "notes": notes}, indent=1) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    parser.add_argument("bricks", nargs="+", type=Path, help="brick checkouts (two or more)")
    parser.add_argument("--format", choices=("text", "markdown", "json"), default="text")
    parser.add_argument("--removed-since", metavar="REV",
                        help="warn of names the first brick had at this git revision, no longer has, and another "
                             "brick's package uses (exit 0)")
    args = parser.parse_args(argv)
    try:
        if args.removed_since:
            if len(args.bricks) < 2:
                raise UsageError("give the released brick first, then the bricks that use it")
            gone, errors = removed_names(args.bricks[0], args.bricks[1:], args.removed_since)
            sys.stdout.write(report_removed(gone, errors, args.bricks[0].resolve().name, args.removed_since,
                                            args.format))
            return 0
        uses, errors, notes = check(args.bricks)
    except UsageError as exc:
        print(f"public_imports: {exc}", file=sys.stderr)
        return 2
    if args.format == "markdown":
        sys.stdout.write(report_markdown(uses, errors, notes))
    elif args.format == "json":
        sys.stdout.write(report_json(uses, errors, notes))
    else:
        sys.stdout.write(report_text(uses, errors, notes))
    return 1 if errors or any(u.private for u in uses) else 0


if __name__ == "__main__":
    sys.exit(main())
