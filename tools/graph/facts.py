"""Per-file facts: what one Python file defines, names, and writes, read without importing it.

A *scope* is a unit of code the graph links: a function or method (``f``, ``Klass.m``, nested
``f.inner``), a class body (``Klass``: decorators, bases, class attributes), a module-level
constant (``NAME = ...``: its value can name functions, as a dispatch table does) and the rest of
the module body (``<module>``, with ``if __name__ == "__main__":``). For each scope the facts are:

- ``hash``: SHA-1 of the scope's AST with docstrings removed and positions dropped, so a
  comment, docstring or formatting change is not a change; a method's body is not part of its
  class's hash, and a nested function's body is not part of its parent's;
- ``refs``: every dotted name the scope reads, unresolved (``f``, ``mod.sub.f``, ``self.m``), with
  whether it is called (``call``) or only read (``load``: a callback, a constant, a class);
- ``outputs``: the names the scope writes: record/table **keys** (``{"k": v}``, ``row["k"] = v``,
  ``dict(k=v)``, ``.assign(k=v)``, ``.setdefault("k")``, ``columns=[...]``), refusal/warning
  **codes** (a whole string ``WORD_WORD``), and **file** names (``"features.csv"``, f-strings as
  patterns ``{}_maps.npz``, texts added together as one: ``"result_" + "score"``), each with
  ``written`` when the scope also calls a writer (``to_csv``, ``write_text``, ``json.dump``,
  ``open(..., "w")``...); ``unnamed`` counts the keys whose name is made at run time;
- ``work``: what GR4 (:mod:`graph.roles`) judges a role by: how often each name is called, methods
  called on an expression (``f(x).mean()``), arithmetic, statements, decisions, words of prose and HTML. What a
  ``raise`` or a warning says is left out;
- ``doc``, ``more`` and ``signature``: the first line of the docstring, its next words, and what goes in and
  comes out in short.

The facts of a file depend on its bytes only, so they are cached by the file's git blob id
(:func:`blob_id`): the same id for a working tree file and for ``git ls-tree`` of any revision.
Standard library only.
"""

from __future__ import annotations

import ast
import functools
import hashlib
import json
import os
import re
import threading
from pathlib import Path

FACTS_VERSION = 14
"""Bump when the facts change shape or meaning: the cache keys include it."""

KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{1,80}$")
CODE_RE = re.compile(r"^[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+$")
FILE_RE = re.compile(
    r"^[\w.\-{}/]*[\w{}]\.(?:csv|tsv|json|jsonl|parquet|tif|tiff|png|jpg|jpeg|svg|pdf|html|md|txt|"
    r"toml|yaml|yml|npy|npz|zarr|h5|hdf5|log|zip|pt|pkl)$",
    re.IGNORECASE,
)
WRITE_CALLS = frozenset({
    "to_csv", "to_parquet", "to_json", "to_excel", "to_feather", "to_hdf", "to_zarr", "write_text",
    "write_bytes", "dump", "imwrite", "imsave", "savez", "savez_compressed", "savefig", "write_table",
    "atomic_write", "atomic_write_text", "atomic_write_bytes", "atomic_write_json", "write_json",
    "write_csv", "write_table_atomic", "writerow", "writerows", "write_parquet", "to_netcdf",
})
"""Called names that write a file. ``np.save`` and ``open(..., "w")`` are recognised separately."""
CODE_CALL_RE = re.compile(r"^(error|warning|warn|issue|refuse|refusal|\w*_issue|\w*Issue|\w*Error|\w*Refusal|"
                          r"\w*Warning)$")
"""Calls whose first argument (or ``code=``) is a code: ``warning(LINK_OUTSIDE, ...)``, ``SetupError("X")``."""
KEY_CALLS = frozenset({"dict", "assign", "update"})
"""Calls whose keyword arguments are keys written (``dict(k=v)``, ``df.assign(k=v)``)."""


PATH_NAME_RE = re.compile(r"(path|root|folder|dir|directory|parent|base|home|cwd|file|filename|output|dest|destination)s?$",
                          re.IGNORECASE)
"""A name that holds a path or a file's name: ``output / REPORT_FILENAME`` is not a division."""
HTML_RE = re.compile(r"</?[a-z][a-z0-9]*[\s>/]")
MATHS_OPS = (ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow, ast.MatMult)
LOGIC = (ast.Compare, ast.BoolOp, ast.IfExp, ast.comprehension, ast.Dict, ast.JoinedStr)
"""Expressions that make or decide something in the scope itself."""
NOT_NUMBERS = (ast.JoinedStr, ast.List, ast.Tuple, ast.Dict, ast.Set, ast.ListComp, ast.SetComp)


@functools.lru_cache(maxsize=1)
def parse(source: str) -> ast.Module:
    """The tree of one file; the last one is kept, so the two fact readers parse a file once. Do not edit it."""
    return ast.parse(source)


def blob_id(data: bytes) -> str:
    """The git blob id of ``data`` (``git hash-object``)."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def _strip_docstring(body: list[ast.stmt]) -> list[ast.stmt]:
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
            and isinstance(body[0].value.value, str):
        return body[1:]
    return body


def _is_docstring(node: ast.AST, parent: ast.AST | None) -> bool:
    return (isinstance(parent, ast.Expr) and isinstance(node, ast.Constant)
            and isinstance(node.value, str))


class _Hasher(ast.NodeTransformer):
    """Removes docstrings and the bodies of nested defs (hashed as scopes of their own)."""

    def __init__(self, root: ast.AST) -> None:
        self.root = root

    def _body(self, node):
        node.body = _strip_docstring(node.body) or [ast.Pass()]
        return node

    def visit_FunctionDef(self, node):
        if node is not self.root:
            return ast.Name(id=f"<def {node.name}>", ctx=ast.Load())  # signature lives in the nested hash
        self.generic_visit(node)
        return self._body(node)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        if node is not self.root:
            return ast.Name(id=f"<class {node.name}>", ctx=ast.Load())
        self.generic_visit(node)
        return self._body(node)


def scope_hash(node: ast.AST) -> str:
    import copy

    clone = copy.deepcopy(node)
    clone = _Hasher(clone).visit(clone)
    return hashlib.sha1(ast.dump(clone, include_attributes=False).encode()).hexdigest()[:16]


def _dotted(node: ast.AST) -> str | None:
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return None


def _annotation_type(node: ast.AST) -> str | None:
    """``K``, ``mod.K``, ``"K"``, ``K | None``, ``Optional[K]`` -> the dotted class; else None."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        try:
            node = ast.parse(node.value, mode="eval").body
        except SyntaxError:
            return None
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        sides = [x for x in (node.left, node.right) if not (isinstance(x, ast.Constant) and x.value is None)]
        return _annotation_type(sides[0]) if len(sides) == 1 else None
    if isinstance(node, ast.Subscript) and _dotted(node.value) in ("Optional", "typing.Optional"):
        return _annotation_type(node.slice)
    dotted = _dotted(node)
    if dotted and dotted.rsplit(".", 1)[-1][:1].isupper():
        return dotted
    return None


def _pattern(node: ast.JoinedStr) -> str | None:
    """``f"{x}_q10"`` -> ``{}_q10``; None if no literal part."""
    out = []
    for part in node.values:
        if isinstance(part, ast.Constant) and isinstance(part.value, str):
            out.append(part.value.replace("{", "").replace("}", ""))
        else:
            out.append("{}")
    text = "".join(out)
    return text if text.replace("{}", "") else None


def _terms(node: ast.AST) -> list[ast.AST]:
    """``a + b + c`` as its parts, in order; any other expression is its own one part."""
    parts, stack = [], [node]
    while stack:
        item = stack.pop()
        if isinstance(item, ast.BinOp) and isinstance(item.op, ast.Add):
            stack += [item.right, item.left]
        else:
            parts.append(item)
    return parts


def _is_text(node: ast.AST) -> bool:
    return isinstance(node, ast.JoinedStr) or isinstance(node, ast.Constant) and isinstance(node.value, str)


def _string_of(node: ast.AST) -> str | None:
    """A text the source gives: a literal, an f-string's pattern, or texts added together (``"a_" + x`` -> ``a_{}``)."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return _pattern(node)
    if isinstance(node, ast.BinOp) and any(map(_is_text, terms := _terms(node))):
        return _pattern(ast.JoinedStr(values=[v for t in terms for v in (t.values if isinstance(t, ast.JoinedStr) else [t])]))
    return None


def _strings_in(value: ast.AST) -> set[str]:
    """The texts of a constant's value; of texts added together only the whole, not its parts."""
    found, stack = set(), [value]
    while stack:
        node = stack.pop()
        if text := _string_of(node):
            found.add(text)
        if text and isinstance(node, ast.BinOp):
            stack += [t for t in _terms(node) if not _is_text(t)]
        else:
            stack.extend(ast.iter_child_nodes(node))
    return found


def _builds_text(node: ast.AST) -> bool:
    """The expression makes a text at run time: an f-string, a sum with a text, ``"..." % x``, ``"...".format(x)``."""
    if isinstance(node, ast.BinOp):
        return isinstance(node.op, ast.Mod) and _is_text(node.left) or any(map(_is_text, _terms(node)))
    return isinstance(node, ast.JoinedStr) or (
        isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and _is_text(node.func.value)
        and node.func.attr in ("format", "join"))


def _key_ok(text: str) -> bool:
    if "{}" in text:
        literal = text.replace("{}", "")
        return len(literal.strip("_")) >= 3 and bool(re.fullmatch(r"[A-Za-z0-9_{}]+", text))
    return bool(KEY_RE.match(text)) and not CODE_RE.match(text)


class _ScopeReader(ast.NodeVisitor):
    """Collects refs, locals and outputs of one scope, not descending into nested defs."""

    def __init__(self, root: ast.AST) -> None:
        self.root = root
        self.refs: dict[str, str] = {}  # dotted -> "call" | "load" (call wins)
        self.locals: set[str] = set()
        self.nested: set[str] = set()
        self.imports: dict[str, str] = {}
        self.keys: set[str] = set()
        self.codes: set[str] = set()
        self.files: set[str] = set()
        self.unnamed = 0  # keys written whose name is made at run time and shows no usable pattern
        self.writes = False
        self.types: dict[str, str] = {}  # local name -> dotted class (``x = K(...)``, ``x: K``)
        self.code_refs: set[str] = set()  # names passed as a code (``warning(LINK_OUTSIDE, ...)``)
        self.key_refs: set[str] = set()  # constants written as a header (``columns=``, ``fieldnames=``)
        self.calls: dict[str, int] = {}  # dotted -> how often it is called, outside ``raise``
        self.chained: dict[str, int] = {}  # method called on an expression (``f(x).mean()``) -> times
        self.maths = self.adds = self.statements = self.words = self.html = self.logic = 0
        self._message = 0  # inside a ``raise`` or a warning
        self._parent: dict[ast.AST, ast.AST] = {}
        self.paths: set[str] = set()  # names divided by a text somewhere in the scope, so paths
        for node in ast.walk(root):
            for child in ast.iter_child_nodes(node):
                self._parent[child] = node
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div) and _string_of(node.right):
                self.paths.add(_dotted(node.left) or "")
            elif isinstance(node, ast.arg) and node.annotation is not None and "Path" in ast.dump(node.annotation):
                self.paths.add(node.arg)
            elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) and _dotted(node.value.func) == "Path":
                self.paths.update(t.id for t in node.targets if isinstance(t, ast.Name))

    # -- structure
    def _nested_def(self, node) -> None:
        if node is self.root:
            args = getattr(node, "args", None)
            if args is not None:
                for a in (*args.posonlyargs, *args.args, *args.kwonlyargs, args.vararg, args.kwarg):
                    if a is not None:
                        self.visit_arg(a)
                for d in (*args.defaults, *args.kw_defaults):
                    if d is not None:
                        self.visit(d)
            for dec in node.decorator_list:
                self.visit(dec)
            if isinstance(node, ast.ClassDef):
                for b in (*node.bases, *node.keywords):
                    self.visit(b)
            for stmt in node.body:
                self.visit(stmt)
            if getattr(node, "returns", None) is not None:
                self.visit(node.returns)
            return
        self.nested.add(node.name)
        self.locals.add(node.name)
        # decorators and defaults run in this scope
        for dec in node.decorator_list:
            self.visit(dec)
        args = getattr(node, "args", None)
        if args is not None:
            for d in (*args.defaults, *args.kw_defaults):
                if d is not None:
                    self.visit(d)

    visit_FunctionDef = visit_AsyncFunctionDef = visit_ClassDef = _nested_def

    def visit_Lambda(self, node):
        for a in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs):
            self.locals.add(a.arg)
        self.generic_visit(node)

    def visit_Import(self, node):
        for alias in node.names:
            local = alias.asname or alias.name.split(".")[0]
            self.imports[local] = alias.name if alias.asname else local

    def visit_ImportFrom(self, node):
        self.imports.update(_from_import(node, self._module, self._is_package))

    # -- names
    def _add_ref(self, dotted: str, kind: str) -> None:
        if self.refs.get(dotted) != "call":
            self.refs[dotted] = kind

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Store | ast.Del):
            self.locals.add(node.id)
        else:
            self._add_ref(node.id, "load")

    def visit_Attribute(self, node):
        dotted = _dotted(node)
        parent = self._parent.get(node)
        if dotted is not None:
            if isinstance(node.ctx, ast.Load) and not isinstance(parent, ast.Attribute):
                self._add_ref(dotted, "load")
            if isinstance(node.ctx, ast.Load):
                return  # the chain is recorded whole; its base name is part of it
        self.generic_visit(node)

    def visit_arg(self, node):
        self.locals.add(node.arg)
        if node.annotation is not None:
            t = _annotation_type(node.annotation)
            if t and node.arg not in ("self", "cls"):
                self.types.setdefault(node.arg, t)
            self.visit(node.annotation)

    def visit_Assign(self, node):
        if len(node.targets) == 1 and isinstance(node.value, ast.Call):
            t = _dotted(node.value.func)
            target = node.targets[0]
            name = target.id if isinstance(target, ast.Name) else (
                "self." + target.attr if isinstance(target, ast.Attribute)
                and isinstance(target.value, ast.Name) and target.value.id == "self" else None)
            if t and name:
                # a second, different type makes the name unknown again
                self.types[name] = t if self.types.get(name, t) == t else ""
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        target = node.target
        name = target.id if isinstance(target, ast.Name) else (
            "self." + target.attr if isinstance(target, ast.Attribute)
            and isinstance(target.value, ast.Name) and target.value.id == "self" else None)
        t = _annotation_type(node.annotation)
        if t and name:
            self.types.setdefault(name, t)
        self.generic_visit(node)

    def visit_ExceptHandler(self, node):
        if node.name:
            self.locals.add(node.name)
        self.generic_visit(node)

    def visit_comprehension(self, node):
        self.generic_visit(node)

    # -- work
    def visit(self, node):
        if isinstance(node, ast.stmt) and node is not self.root:
            self.statements += 1
        self.logic += isinstance(node, LOGIC) and not self._message
        return super().visit(node)

    def visit_Raise(self, node):
        self._message += 1
        self.generic_visit(node)
        self._message -= 1

    def _arithmetic(self, op: ast.operator, left: ast.AST, right: ast.AST) -> None:
        """One operation on numbers; an index or a counter (``i + 1``), text and paths do not count."""
        sides = (left, right)
        if any(isinstance(s, NOT_NUMBERS) or (isinstance(s, ast.Constant) and isinstance(s.value, str | bytes))
               for s in sides) or (isinstance(op, ast.Add | ast.Sub)
                                   and any(isinstance(s, ast.Constant) and s.value == 1 for s in sides)):
            return
        if isinstance(op, ast.Div) and (_dotted(left) in self.paths or any(
                PATH_NAME_RE.search((_dotted(s) or "").rsplit(".", 1)[-1]) for s in sides)):
            return
        if isinstance(op, MATHS_OPS):
            self.maths += 1
        elif isinstance(op, ast.Add):  # numbers, or two texts or lists: not known here
            self.adds += 1

    def visit_BinOp(self, node):
        self._arithmetic(node.op, node.left, node.right)
        parent = self._parent.get(node)
        if not (isinstance(parent, ast.BinOp) and isinstance(parent.op, ast.Add)) and (text := _string_of(node)):
            self._literal(text)  # the whole of texts added together, once
        self.generic_visit(node)

    def visit_AugAssign(self, node):
        self._arithmetic(node.op, node.target, node.value)
        self.generic_visit(node)

    # -- calls and outputs
    def _key(self, node: ast.AST | None) -> None:
        """``node`` is the name of a key the scope writes."""
        text = _string_of(node) if node is not None else None
        if text and _key_ok(text):
            self.keys.add(text)
        elif node is not None and _builds_text(node):
            self.unnamed += 1

    def visit_Call(self, node):
        dotted = _dotted(node.func)
        warns = (dotted or "").rsplit(".", 1)[-1] in ("warn", "warning")
        self._message += warns
        if not self._message or warns:
            if dotted is not None:
                self.calls[dotted] = self.calls.get(dotted, 0) + 1
            elif isinstance(node.func, ast.Attribute):
                self.chained[node.func.attr] = self.chained.get(node.func.attr, 0) + 1
        self._call(node, dotted)
        self._message -= warns

    def _call(self, node, dotted: str | None) -> None:
        if dotted is not None:
            self._add_ref(dotted, "call")
            last = dotted.rsplit(".", 1)[-1]
            if last in WRITE_CALLS or dotted in ("np.save", "numpy.save", "tifffile.imwrite"):
                self.writes = True
            if last == "open" or dotted == "open":
                mode = node.args[1] if len(node.args) > 1 else next(
                    (k.value for k in node.keywords if k.arg == "mode"), None)
                if isinstance(mode, ast.Constant) and isinstance(mode.value, str) \
                        and set(mode.value) & set("wax"):
                    self.writes = True
            code_arg = next((k.value for k in node.keywords if k.arg == "code"), None)
            if code_arg is None and node.args and CODE_CALL_RE.match(last):
                code_arg = node.args[0]
            if code_arg is not None:
                if isinstance(code_arg, ast.Constant) and isinstance(code_arg.value, str) \
                        and KEY_RE.match(code_arg.value):
                    self.codes.add(code_arg.value)
                elif _dotted(code_arg) and _dotted(code_arg).rsplit(".", 1)[-1].isupper():
                    self.code_refs.add(_dotted(code_arg))
            if last in KEY_CALLS:
                for kw in node.keywords:
                    if kw.arg and _key_ok(kw.arg):
                        self.keys.add(kw.arg)
            if last == "setdefault" and node.args:
                self._key(node.args[0])
            if last == "insert" and len(node.args) >= 2:
                self._key(node.args[1])
            header_values = [kw.value for kw in node.keywords if kw.arg in ("columns", "fieldnames")]
            if last in ("writerow", "reindex") and node.args:
                header_values.append(node.args[0])
            for value in header_values:
                if isinstance(value, ast.List | ast.Tuple):
                    for elt in value.elts:
                        self._key(elt)
                # a constant written as a header (``columns=list(TABLE_COLUMNS)``) lists keys written
                for sub in ast.walk(value):
                    name = _dotted(sub) if isinstance(sub, ast.Name | ast.Attribute) else None
                    if name and name.rsplit(".", 1)[-1].isupper():
                        self.key_refs.add(name)
        else:
            self.visit(node.func)
        for a in node.args:
            self.visit(a)
        for kw in node.keywords:
            self.visit(kw.value)

    def visit_Dict(self, node):
        for k in node.keys:
            self._key(k)
        self.generic_visit(node)

    def visit_Subscript(self, node):
        if isinstance(node.ctx, ast.Store):
            self._key(node.slice)
        self.generic_visit(node)

    def visit_Constant(self, node):
        if not isinstance(node.value, str) or _is_docstring(node, self._parent.get(node)):
            return
        self._literal(node.value)
        self._prose(node.value)

    def _prose(self, text: str) -> None:
        if not self._message:
            words = len(re.findall(r"[A-Za-z]{2,}", text))
            self.words += words if " " in text and words >= 2 else 0
            self.html += len(HTML_RE.findall(text))

    def visit_JoinedStr(self, node):
        p = _pattern(node)
        if p:
            self._literal(p)
        self.generic_visit(node)

    def _literal(self, text: str) -> None:
        if CODE_RE.match(text):
            self.codes.add(text)
        elif FILE_RE.match(text):
            self.files.add(text)

    _module = ""
    _is_package = False


def _from_import(node: ast.ImportFrom, module: str, is_package: bool) -> dict[str, str]:
    """Local name -> absolute dotted target of a ``from ... import`` (relative ones resolved)."""
    if node.level:
        base = module.split(".") if module else []
        if not is_package:
            base = base[:-1]
        if node.level > 1:
            base = base[: len(base) - (node.level - 1)] if node.level - 1 <= len(base) else []
        prefix = ".".join(base + ([node.module] if node.module else []))
    else:
        prefix = node.module or ""
    out = {}
    for alias in node.names:
        if alias.name == "*":
            out["*" + prefix] = prefix
            continue
        out[alias.asname or alias.name] = f"{prefix}.{alias.name}" if prefix else alias.name
    return out


def _read_scope(node: ast.AST, module: str, is_package: bool) -> _ScopeReader:
    reader = _ScopeReader(node)
    reader._module = module
    reader._is_package = is_package
    reader.visit(node)
    return reader


def first_line(node: ast.AST) -> str:
    """The first line of the docstring, ``""`` without one."""
    if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef | ast.Module):
        return ""
    text = (ast.get_docstring(node) or "").strip()
    return text.splitlines()[0].strip() if text else ""


def rest_of_docstring(node: ast.AST, limit: int = 60) -> str:
    """The next words of the docstring after its first line, for the search only."""
    if not first_line(node):
        return ""
    return " ".join(" ".join((ast.get_docstring(node) or "").strip().splitlines()[1:]).split()[:limit])


def signature(node: ast.AST) -> str:
    """Inputs and output in short: ``(values, weights=None) -> float``; a class gives its annotated fields."""
    if isinstance(node, ast.ClassDef):
        return "(" + ", ".join(s.target.id for s in node.body
                               if isinstance(s, ast.AnnAssign) and isinstance(s.target, ast.Name)) + ")"
    if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
        return ""
    args = node.args
    kept = [*args.posonlyargs, *args.args]
    if kept and kept[0].arg in ("self", "cls"):
        kept = kept[1:]
    first = [None] * max(len(kept) - len(args.defaults), 0) + list(args.defaults)[-len(kept):] if kept else []
    given = [*zip(kept, first), *([("*" + args.vararg.arg, None)] if args.vararg else ["*"] if args.kwonlyargs else []),
             *zip(args.kwonlyargs, args.kw_defaults), *([("**" + args.kwarg.arg, None)] if args.kwarg else [])]
    names = [g if isinstance(g, str) else getattr(g[0], "arg", g[0]) + (f"={ast.unparse(g[1])}" if g[1] else "")
             for g in given]
    return f"({', '.join(names)})" + (f" -> {ast.unparse(node.returns)}" if node.returns is not None else "")


def _scope_record(qual: str, kind: str, node: ast.AST, reader: _ScopeReader, h: str) -> dict:
    returns = getattr(node, "returns", None)
    return {
        "returns": _annotation_type(returns) if returns is not None else None,
        "qual": qual,
        "kind": kind,
        "line": getattr(node, "lineno", 1),
        "end": getattr(node, "end_lineno", getattr(node, "lineno", 1)),
        "hash": h,
        "refs": sorted(reader.refs.items()),
        "locals": sorted(reader.locals - reader.nested),
        "types": {k: v for k, v in sorted(reader.types.items()) if v},
        "nested": sorted(reader.nested),
        "imports": dict(sorted(reader.imports.items())),
        "keys": sorted(reader.keys),
        "codes": sorted(reader.codes),
        "code_refs": sorted(reader.code_refs),
        "key_refs": sorted(reader.key_refs),
        "unnamed": reader.unnamed,
        "files": sorted(reader.files),
        "writes": reader.writes,
        "work": {"calls": dict(sorted(reader.calls.items())), "chained": dict(sorted(reader.chained.items())),
                 "maths": reader.maths, "adds": reader.adds, "statements": reader.statements, "logic": reader.logic,
                 "words": reader.words, "html": reader.html},
        "doc": first_line(node),
        "more": rest_of_docstring(node),
        "signature": signature(node),
    }


def file_facts(source: str, module: str, is_package: bool = False) -> dict:
    """The facts of one file. ``module`` is its dotted name ('' for a file that is not importable)."""
    try:
        tree = parse(source)
    except (SyntaxError, ValueError) as exc:
        return {"version": FACTS_VERSION, "error": exc.__class__.__name__, "scopes": [],
                "imports": {}, "defs": {}, "classes": {}}
    scopes: list[dict] = []
    imports: dict[str, str] = {}
    defs: dict[str, str] = {}
    classes: dict[str, dict] = {}
    module_stmts: list[ast.stmt] = []

    def visit_def(node, prefix: str, in_class: str | None) -> None:
        qual = f"{prefix}{node.name}"
        if isinstance(node, ast.ClassDef):
            reader = _read_scope(node, module, is_package)
            scopes.append(_scope_record(qual, "class", node, reader, scope_hash(node)))
            bases = [b for b in (_dotted(x) for x in node.bases) if b]
            methods = []
            # attribute types: class-body annotations (dataclass fields) and ``self.x = K(...)``
            attrs = {k: v for k, v in reader.types.items() if v and "." not in k}
            start = len(scopes)
            for stmt in node.body:
                if isinstance(stmt, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
                    methods.append(stmt.name)
                    visit_def(stmt, qual + ".", qual)
            for scope in scopes[start:]:
                for k, v in scope.get("types", {}).items():
                    if k.startswith("self."):
                        attrs.setdefault(k[5:], v)
            classes[qual] = {"bases": bases, "methods": methods, "attrs": dict(sorted(attrs.items()))}
            return
        reader = _read_scope(node, module, is_package)
        scopes.append(_scope_record(qual, "method" if in_class else "function", node, reader,
                                    scope_hash(node)))
        for sub in ast.walk(node):
            if sub is not node and isinstance(sub, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
                # direct nested defs only; deeper ones are reached from their own parent
                if _direct_parent_def(node, sub):
                    visit_def(sub, qual + ".", None)

    for stmt in _top(tree.body):
        if isinstance(stmt, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            defs[stmt.name] = "class" if isinstance(stmt, ast.ClassDef) else "function"
            visit_def(stmt, "", None)
        elif isinstance(stmt, ast.Import):
            for alias in stmt.names:
                local = alias.asname or alias.name.split(".")[0]
                imports[local] = alias.name if alias.asname else local
        elif isinstance(stmt, ast.ImportFrom):
            imports.update(_from_import(stmt, module, is_package))
        elif isinstance(stmt, ast.Assign | ast.AnnAssign) and _const_names(stmt):
            names = _const_names(stmt)
            value = stmt.value
            if value is None:
                continue
            reader = _read_scope(ast.Expression(body=value), module, is_package)
            h = hashlib.sha1(ast.dump(value, include_attributes=False).encode()).hexdigest()[:16]
            strings = sorted(_strings_in(value))
            for name in names:
                defs.setdefault(name, "constant")
                rec = _scope_record(name, "constant", stmt, reader, h)
                rec["strings"] = strings
                scopes.append(rec)
        else:
            module_stmts.append(stmt)
    body = ast.Module(body=[s for s in module_stmts
                            if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))
                            and not _assigns_all(s)],  # ``__all__`` is a declaration, not behaviour
                      type_ignores=[])
    reader = _read_scope(body, module, is_package)
    scopes.append(_scope_record("<module>", "module", tree, reader,
                                hashlib.sha1(ast.dump(body, include_attributes=False).encode())
                                .hexdigest()[:16]))
    return {"version": FACTS_VERSION, "scopes": scopes, "imports": imports, "defs": defs,
            "classes": classes}


def _direct_parent_def(root: ast.AST, target: ast.AST) -> bool:
    """``target`` is defined in ``root``'s body, not inside another def nested in it."""
    stack = list(ast.iter_child_nodes(root))
    while stack:
        node = stack.pop()
        if node is target:
            return True
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef | ast.Lambda):
            continue
        stack.extend(ast.iter_child_nodes(node))
    return False


def _top(body: list[ast.stmt]):
    """Module-level statements, flattening ``if``/``try``/``with`` blocks (not ``__main__``)."""
    for stmt in body:
        if isinstance(stmt, ast.If) and not _is_main(stmt):
            yield from _top(stmt.body)
            yield from _top(stmt.orelse)
        elif isinstance(stmt, ast.Try | ast.TryStar):
            yield from _top(stmt.body)
            for h in stmt.handlers:
                yield from _top(h.body)
            yield from _top(stmt.orelse)
            yield from _top(stmt.finalbody)
        elif isinstance(stmt, ast.With):
            yield from _top(stmt.body)
        else:
            yield stmt


def _is_main(stmt: ast.If) -> bool:
    t = stmt.test
    return (isinstance(t, ast.Compare) and isinstance(t.left, ast.Name) and t.left.id == "__name__")


def _assigns_all(stmt: ast.stmt) -> bool:
    targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target] if isinstance(
        stmt, ast.AugAssign | ast.AnnAssign) else []
    if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
        func = stmt.value.func
        return isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) and func.value.id == "__all__"
    return any(isinstance(t, ast.Name) and t.id == "__all__" for t in targets)


def _const_names(stmt) -> list[str]:
    targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
    names = [t.id for t in targets if isinstance(t, ast.Name)]
    return [n for n in names if n != "__all__" and len(targets) == len(names)]


class FactCache:
    """Facts by (blob id, module, package flag), in memory and optionally on disk (one JSON per blob)."""

    def __init__(self, folder: Path | None = None) -> None:
        self.folder = folder
        self.memory: dict[str, dict] = {}
        self.hits = 0
        self.misses = 0
        if folder is not None:
            folder.mkdir(parents=True, exist_ok=True)

    def _key(self, blob: str, module: str, is_package: bool, version) -> str:
        tag = hashlib.sha1(f"{version}|{module}|{int(is_package)}".encode()).hexdigest()[:10]
        return f"{blob}-{tag}"

    def get(self, blob: str, module: str, is_package: bool, read, facts_of=None, version=FACTS_VERSION) -> dict:
        """The facts of one blob; ``facts_of`` (default :func:`file_facts`) and its ``version`` name which."""
        key = self._key(blob, module, is_package, version)
        if key in self.memory:
            self.hits += 1
            return self.memory[key]
        path = self.folder / key[:2] / f"{key}.json" if self.folder else None
        if path is not None and path.is_file():
            try:
                facts = json.loads(path.read_text(encoding="utf-8"))
                self.hits += 1
                self.memory[key] = facts
                return facts
            except (json.JSONDecodeError, OSError):
                pass
        self.misses += 1
        data = read()
        try:
            text = data.decode("utf-8-sig")  # a byte-order mark is legal in Python source
        except UnicodeDecodeError:
            text = "\0"  # not readable: recorded as a file that does not parse, not as an empty one
        facts = (facts_of or file_facts)(text, module, is_package)
        self.memory[key] = facts
        if path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(f".{os.getpid()}-{threading.get_ident()}.tmp")  # runs may share the folder
            tmp.write_text(json.dumps(facts, separators=(",", ":")), encoding="utf-8")
            tmp.replace(path)
        return facts
