"""Per-file facts for the dynamic edges (GR3): what each scope binds, hands over and registers.

GR2's facts (:mod:`graph.facts`) keep every name a scope reads. They do not say what a local
variable holds, so ``obj.method()`` stays a *weak* reference, nor what is done with a function
that is named but not called. This module reads the rest from the same file, for the same scopes
(same ``qual``: a function, method, class body, module constant or ``<module>``):

- ``env``: every binding of every local name, as an unresolved expression (``x = make()``,
  ``for x in rows``, ``with open_run() as x``, ``x: K``);
- ``params``, ``returns``, ``yields``: annotations and returned expressions;
- ``chains``: attribute reads GR2 has no name for (``make().run()``, ``rows[0].area``);
- ``marks``: the mechanisms (a callback registration, an executor, a dispatch table entry, a
  ``getattr`` by name, a hook string, an entry-point group...), each with its line;
- per class, the expressions its attributes are set to.

An *expression* is a small JSON list (table in :func:`expr`), so the facts are cached by the file's
git blob id in GR2's cache, and one file's facts never depend on another file. Resolving them needs
the whole graph: :mod:`graph.dynamic_edges`. Standard library only; nothing is imported or run.
"""

from __future__ import annotations

import ast
import re

from .facts import WRITE_CALLS, _const_names, _direct_parent_def, _dotted, _top, parse

DYNAMIC_FACTS_VERSION = 3
"""Bump when these facts change shape or meaning: the cache keys include it."""

MAX_BINDINGS = 12
MAX_ELEMENTS = 40

CALLBACK_CALLS = frozenset({
    "on_click", "on_submit", "observe", "unobserve", "on_trait_change", "on_msg", "on_change", "on_event",
    "on_displayed", "add_done_callback", "connect", "add_listener", "add_handler", "subscribe", "bind",
    "trace_add", "after", "after_idle", "call_soon", "call_later", "call_soon_threadsafe", "register",
    "signal", "addFilter", "add_callback", "add_event_listener", "interact", "interactive",
    "interact_manual"})
"""Called names whose callable arguments an event source calls later."""
EXECUTOR_CALLS = frozenset({"submit", "apply_async", "map_async", "starmap_async", "imap", "imap_unordered",
                            "run_in_executor", "to_thread", "start_new_thread", "delayed"})
EXECUTOR_RECEIVER = re.compile(r"(pool|executor|client|workers?)$", re.IGNORECASE)
"""``x.map(f)`` is an executor call when ``x`` is named like one."""
THREAD_CLASSES = frozenset({"Thread", "Process", "Timer", "Pool", "ThreadPoolExecutor", "ProcessPoolExecutor"})
HIGHER_ORDER_CALLS = frozenset({
    "map", "filter", "sorted", "sort", "min", "max", "partial", "partialmethod", "reduce", "starmap",
    "filterfalse", "takewhile", "dropwhile", "groupby", "accumulate", "defaultdict", "vectorize",
    "apply_along_axis", "generic_filter", "apply", "applymap", "pipe", "agg", "aggregate", "transform",
    "field", "minimize", "minimize_scalar", "curve_fit", "least_squares", "brentq", "root_scalar", "quad"})
CALLABLE_KEYWORDS = re.compile(
    r"^(key|default_factory|factory|callbacks?|func|function|fn|hook|handler|target|initializer|on_[a-z_]+|"
    r"progress|reporter|loader|reader|writer|transform|predicate|cmp|type)$")
HOOK_STRING = re.compile(r"^([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*):([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)$")
"""``package.module:function`` or ``package.module:Class.method`` (entry-point syntax)."""


# ------------------------------------------------------------------------ expressions


def expr(node: ast.AST | None) -> list:
    """An expression as a JSON list; a value the graph cannot follow is ``["?"]``.

    ``["n", name]``, ``["a", e, attr]``, ``["c", f, [args], {kw: e}]``, ``["s", e, index, key]``
    (subscript), ``["l", [elements]]`` (list, set, comprehension), ``["t", [elements]]`` (tuple),
    ``["d", [keys], [values], {text key: place in values}]`` (no places in a table with ``**``),
    ``["u", [alternatives]]``, ``["b", left, right]`` (operator; ``["o",
    ...]`` for ``|``), ``["L", body]`` (lambda), ``["x"]`` (a literal: number, text, comparison),
    ``["0"]`` (None), ``["q", text]`` (text that may be a quoted annotation), ``["*", e]``.
    Built on use: ``["i", e]`` (an element of e), ``["k", e, n]`` (component n), ``["w", e]`` (what
    ``with e`` gives), ``["T", annotation]``, ``["p", call, n]`` (argument n of a lambda handed to call).
    """
    if isinstance(node, ast.Name):
        return ["n", node.id]
    if isinstance(node, ast.Attribute):
        return ["a", expr(node.value), node.attr]
    if isinstance(node, ast.Call):
        return ["c", expr(node.func), [expr(a) for a in node.args],
                {k.arg: expr(k.value) for k in node.keywords if k.arg}]
    if isinstance(node, ast.Constant):
        if node.value is None:
            return ["0"]
        if isinstance(node.value, str) and len(node.value) < 120 and re.match(r"^[A-Za-z_]", node.value):
            return ["q", node.value]
        return ["x"]
    if isinstance(node, ast.JoinedStr | ast.Compare | ast.UnaryOp | ast.FormattedValue):
        return ["x"]
    if isinstance(node, ast.BoolOp):
        return ["u", [expr(v) for v in node.values]]
    if isinstance(node, ast.IfExp):
        return ["u", [expr(node.body), expr(node.orelse)]]
    if isinstance(node, ast.BinOp):
        return ["o" if isinstance(node.op, ast.BitOr) else "b", expr(node.left), expr(node.right)]
    if isinstance(node, ast.Subscript):
        index = node.slice
        key = index.value if isinstance(index, ast.Constant) and isinstance(index.value, int | str) else None
        return ["s", expr(node.value), ["l", []] if isinstance(index, ast.Slice) else expr(index), key]
    if isinstance(node, ast.List | ast.Set):
        return ["l", _some(node.elts)]
    if isinstance(node, ast.Tuple):
        return ["t", [expr(e) for e in node.elts[:MAX_ELEMENTS]]]
    if isinstance(node, ast.Dict):
        pairs = [(k, v) for k, v in zip(node.keys, node.values) if k is not None]
        values = _some([v for _, v in pairs])
        places = {k.value: values.index(expr(v)) for k, v in pairs[:MAX_ELEMENTS]
                  if isinstance(k, ast.Constant) and isinstance(k.value, str)} if len(pairs) == len(node.keys) else {}
        return ["d", _some([k for k, _ in pairs]), values, places]
    if isinstance(node, ast.ListComp | ast.SetComp | ast.GeneratorExp):
        return ["l", [expr(node.elt)]]
    if isinstance(node, ast.DictComp):
        return ["d", [expr(node.key)], [expr(node.value)]]
    if isinstance(node, ast.Starred):
        return ["*", expr(node.value)]
    if isinstance(node, ast.NamedExpr | ast.Await):
        return expr(node.value)
    if isinstance(node, ast.Lambda):
        return ["L", expr(node.body)]
    return ["?"]


def _some(nodes: list[ast.AST]) -> list:
    out: list = []
    for node in nodes[:MAX_ELEMENTS]:
        e = expr(node)
        if e not in out:
            out.append(e)
    return out


# ------------------------------------------------------------------------ one scope


def _params(args: ast.arguments) -> list[tuple[ast.arg, str]]:
    out = [(a, "") for a in (*args.posonlyargs, *args.args)]
    if args.vararg:
        out.append((args.vararg, "*"))
    out += [(a, "k") for a in args.kwonlyargs]
    if args.kwarg:
        out.append((args.kwarg, "**"))
    return out


class _Reader(ast.NodeVisitor):
    """Bindings, returns, chains and mechanisms of one scope, not descending into nested defs."""

    def __init__(self, root: ast.AST) -> None:
        self.root = root
        self.env: dict[str, list] = {}
        self.fields: dict[str, list] = {}
        self.returns: list = []
        self.yields: list = []
        self.chains: dict[str, tuple[list, int]] = {}
        self.marks: list = []
        self.narrow: dict[str, list] = {}
        self.calls: list = []
        self.self_name = ""
        self.writes = False
        self.guards: dict[str, list] = {}
        self.within: dict[str, list] = {}

    # -- bindings
    def bind(self, target: ast.AST, value: list) -> None:
        if isinstance(target, ast.Name):
            known = self.env.setdefault(target.id, [])
            if len(known) > MAX_BINDINGS:
                return
            if value not in known:
                known.append(value if len(known) < MAX_BINDINGS else ["?"])
        elif isinstance(target, ast.Tuple | ast.List):
            for n, item in enumerate(target.elts):
                if isinstance(item, ast.Starred):
                    self.bind(item.value, ["l", [["i", value]]])
                    break
                self.bind(item, ["k", value, n])
        elif isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) \
                and self.self_name and target.value.id == self.self_name:
            known = self.fields.setdefault(target.attr, [])
            if value not in known and len(known) < MAX_BINDINGS:
                known.append(value)
        elif isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name | ast.Attribute):
            self.fill(target.value, ["d", [expr(target.slice)], [value]])

    def fill(self, target: ast.AST, value: list) -> None:
        """``rows.append(x)``: only for a list the scope made, so a parameter's type stays the parameter's."""
        if isinstance(target, ast.Attribute) or target.id in self.env:
            self.bind(target, value)

    def visit_Assign(self, node):
        value = expr(node.value)
        for target in node.targets:
            self.bind(target, value)
        self.table(node.value)
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        self.bind(node.target, ["T", expr(node.annotation)])
        if node.value is not None:
            self.table(node.value)
            self.visit(node.target)
            self.visit(node.value)

    def visit_NamedExpr(self, node):
        self.bind(node.target, expr(node.value))
        self.generic_visit(node)

    def visit_For(self, node):
        self.bind(node.target, ["i", expr(node.iter)])
        self.generic_visit(node)

    visit_AsyncFor = visit_For

    def visit_comprehension(self, node):
        self.bind(node.target, ["i", expr(node.iter)])
        self.generic_visit(node)

    def visit_With(self, node):
        for item in node.items:
            if item.optional_vars is not None:
                self.bind(item.optional_vars, ["w", expr(item.context_expr)])
        self.generic_visit(node)

    visit_AsyncWith = visit_With

    def visit_ExceptHandler(self, node):
        if node.name:
            kinds = node.type.elts if isinstance(node.type, ast.Tuple) else [node.type] if node.type else []
            for k in kinds:
                self.bind(ast.Name(id=node.name), ["T", expr(k)])
        self.generic_visit(node)

    def visit_Import(self, node):
        return

    visit_ImportFrom = visit_Import

    def visit_Return(self, node):
        if node.value is not None:
            value = expr(node.value)
            if value not in self.returns:
                self.returns.append(value)
        self.generic_visit(node)

    def visit_Yield(self, node):
        self.yields.append(expr(node.value) if node.value is not None else ["0"])
        self.generic_visit(node)

    def visit_YieldFrom(self, node):
        self.yields.append(["i", expr(node.value)])
        self.generic_visit(node)

    # -- isinstance branches
    def _assume(self, test: ast.AST) -> None:
        """What ``isinstance(x, K)``, alone or in an ``and``, says of ``x``."""
        for part in test.values if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.And) else [test]:
            if isinstance(part, ast.Call) and _last(part.func) == "isinstance" and len(part.args) == 2 \
                    and isinstance(part.args[0], ast.Name):
                self.guards[part.args[0].id] = expr(part.args[1])

    def _under(self, test: ast.AST, nodes) -> None:
        known = dict(self.guards)
        self._assume(test)
        for node in nodes:
            self.visit(node)
        self.guards = known

    def visit_BoolOp(self, node):
        known = dict(self.guards)
        for part in node.values:
            self.visit(part)
            if isinstance(node.op, ast.And):
                self._assume(part)
        self.guards = known

    def visit_If(self, node):
        self.visit(node.test)
        self._under(node.test, node.body)
        for stmt in node.orelse:
            self.visit(stmt)

    def visit_IfExp(self, node):
        self.visit(node.test)
        self._under(node.test, [node.body])
        self.visit(node.orelse)

    # -- structure
    def _def(self, node):
        if node is not self.root:
            for d in node.decorator_list:
                self.visit(d)
            args = getattr(node, "args", None)
            for d in (*args.defaults, *args.kw_defaults) if args is not None else ():
                if d is not None:
                    self.visit(d)
            return
        for stmt in node.body:
            self.visit(stmt)

    visit_FunctionDef = visit_AsyncFunctionDef = visit_ClassDef = _def

    def visit_Lambda(self, node):
        for a, _ in _params(node.args):
            self.env.setdefault(a.arg, [["?"]])
        self.generic_visit(node)

    def visit_Attribute(self, node):
        if _dotted(node) is None and isinstance(node.ctx, ast.Load):
            e = expr(node)
            self.chains.setdefault(repr(e), (e, node.lineno))
        elif isinstance(node.ctx, ast.Load):
            dotted = _dotted(node)
            guard, known = self.guards.get(dotted.partition(".")[0]), self.within.setdefault(dotted, [])
            if guard not in known:
                known.append(guard)
        inner = node.value
        while isinstance(inner, ast.Attribute):  # the chain is kept whole
            inner = inner.value
        self.visit(inner)

    def visit_Expr(self, node):
        if not isinstance(node.value, ast.Constant):
            self.generic_visit(node)

    def visit_Constant(self, node):
        if isinstance(node.value, str) and HOOK_STRING.match(node.value):
            self.marks.append(["import_string", "high", "hook string", node.value, node.lineno])

    # -- mechanisms
    def mark(self, kind: str, via: str, node: ast.AST, line: int, depth: int = 0) -> None:
        """``node`` is handed over: record the functions it names (lambdas, partials, lists opened)."""
        strong = kind in ("callback", "executor", "higher_order")
        if isinstance(node, ast.Name | ast.Attribute):
            if _dotted(node):
                self.marks.append([kind, "high" if strong else "medium", via, expr(node), line])
        elif isinstance(node, ast.Lambda) and strong:
            for inner in ast.walk(node.body):
                if isinstance(inner, ast.Call) and _dotted(inner.func):
                    self.marks.append([kind, "high", f"{via} (lambda)", expr(inner.func), line])
        elif isinstance(node, ast.Call) and _last(node.func) in ("partial", "partialmethod") and node.args \
                and depth < 3:
            self.mark(kind if strong else "higher_order", f"{via} (partial)", node.args[0], line, depth + 1)
        elif isinstance(node, ast.List | ast.Tuple | ast.Set) and strong and depth < 3:
            for item in node.elts:
                self.mark(kind, via, item, line, depth + 1)

    def table(self, value: ast.AST) -> None:
        """The functions of a table literal (``{"a": f}``, ``[("a", f)]``, ``dict(a=f)``)."""
        if isinstance(value, ast.Call) and _last(value.func) in ("dict", "MappingProxyType"):
            for k in value.keywords:
                self.mark("dispatch", "table", k.value, k.value.lineno)
            if value.args:
                self.table(value.args[0])
            return
        items = value.values if isinstance(value, ast.Dict) else value.elts if isinstance(
            value, ast.List | ast.Tuple | ast.Set) else ()
        for item in items:
            for part in item.elts if isinstance(item, ast.Tuple | ast.List) else (item,):
                if isinstance(part, ast.Name | ast.Attribute):
                    self.mark("dispatch", "table", part, part.lineno)

    def visit_Call(self, node):
        name, line = _last(node.func), node.lineno
        text = _dotted(node.func) or name
        if name in WRITE_CALLS:  # also ``(folder / "x.json").write_text(...)``, which has no dotted name
            self.writes = True
        if name == "isinstance" and len(node.args) == 2 and isinstance(node.args[0], ast.Name):
            self.narrow.setdefault(node.args[0].id, []).append(expr(node.args[1]))
        elif name == "getattr" and isinstance(node.func, ast.Name) and len(node.args) >= 2:
            attr, how = node.args[1], ["any", ""]
            if isinstance(attr, ast.Constant) and isinstance(attr.value, str):
                how = ["name", attr.value]
            else:
                first = attr.values[0] if isinstance(attr, ast.JoinedStr) and attr.values else (
                    attr.left if isinstance(attr, ast.BinOp) and isinstance(attr.op, ast.Add) else None)
                if isinstance(first, ast.Constant) and isinstance(first.value, str) and first.value:
                    how = ["prefix", first.value]
            self.marks.append(["getattr", "", how, expr(node.args[0]), line])
        elif name in ("import_module", "__import__") and node.args:
            first = node.args[0]
            literal = first.value if isinstance(first, ast.Constant) and isinstance(first.value, str) else None
            self.marks.append(["import_module", "high" if literal else "low", name, literal, line])
        elif name in ("entry_points", "select"):
            group = next((k.value for k in node.keywords if k.arg == "group"), None)
            if group is not None:
                self.marks.append(["plugin_loader", "high", text, group.value if isinstance(
                    group, ast.Constant) else expr(group), line])
        elif name in ("append", "add", "insert", "extend") and node.args and isinstance(
                node.func, ast.Attribute) and isinstance(node.func.value, ast.Name | ast.Attribute):
            item = expr(node.args[-1])
            self.fill(node.func.value, ["l", [["i", item] if name == "extend" else item]])
        self._handed(node, name, text, line)
        dotted = _dotted(node.func)
        if dotted and (node.args or node.keywords):
            self.calls.append([dotted, [expr(a) for a in node.args],
                               {k.arg: expr(k.value) for k in node.keywords if k.arg}])
        self.generic_visit(node)

    def _handed(self, node: ast.Call, name: str, text: str, line: int) -> None:
        kind = "callable_arg"
        receiver = _dotted(node.func.value) if isinstance(node.func, ast.Attribute) else None
        if name in ("getattr", "hasattr", "isinstance", "issubclass", "setattr", "type", "import_module"):
            return
        if name in CALLBACK_CALLS and (name != "register" or receiver):
            kind = "callback"
        elif name in EXECUTOR_CALLS or (name in ("map", "starmap", "apply") and receiver
                                        and EXECUTOR_RECEIVER.search(receiver)):
            kind = "executor"
        elif name in HIGHER_ORDER_CALLS:
            kind = "higher_order"
        for arg in node.args:
            self.mark(kind, text, arg, line)
            if isinstance(arg, ast.Lambda):
                self._lambda(arg, node)
        for k in node.keywords:
            if k.arg is None:
                continue
            how = kind
            if name in THREAD_CLASSES and k.arg in ("target", "initializer"):
                how = "executor"
            elif kind == "callable_arg" and CALLABLE_KEYWORDS.match(k.arg):
                how = "callback" if k.arg.startswith(("on_", "callback")) else "higher_order"
            self.mark(how, f"{text}({k.arg}=)", k.value, line)
            if isinstance(k.value, ast.Lambda):
                self._lambda(k.value, node)

    def _lambda(self, node: ast.Lambda, call: ast.Call) -> None:
        shell = ["c", expr(call.func), [expr(a) for a in call.args if not isinstance(a, ast.Lambda)], {}]
        for n, (a, _) in enumerate(_params(node.args)):
            known = self.env.setdefault(a.arg, [])
            value = ["p", shell, n]
            if value not in known and len(known) < MAX_BINDINGS:
                known.append(value)


def _last(node: ast.AST) -> str:
    return node.attr if isinstance(node, ast.Attribute) else node.id if isinstance(node, ast.Name) else ""


# ------------------------------------------------------------------------ one file


def _record(reader: _Reader, line: int) -> dict:
    out = {"line": line, "env": reader.env, "returns": reader.returns, "yields": reader.yields,
           "chains": [list(c) for c in reader.chains.values()], "marks": reader.marks,
           "narrow": reader.narrow, "calls": reader.calls, "writes": reader.writes,
           "within": {k: v for k, v in reader.within.items() if None not in v}}
    return {k: v for k, v in out.items() if v}


def _read(node: ast.AST, self_name: str = "") -> _Reader:
    reader = _Reader(node)
    reader.self_name = self_name
    reader.visit(node)
    return reader


def _function(node, in_class: bool) -> tuple[dict, _Reader]:
    decorators = [_dotted(d.func if isinstance(d, ast.Call) else d) or "" for d in node.decorator_list]
    params = _params(node.args)
    bound = in_class and params and "staticmethod" not in decorators
    reader = _read(node, params[0][0].arg if bound else "")
    record = _record(reader, node.lineno)
    record["params"] = [[a.arg, star, expr(a.annotation) if a.annotation is not None else None]
                        for a, star in params]
    if bound:
        record["self"] = [params[0][0].arg, "cls" if "classmethod" in decorators else "self"]
    if node.returns is not None:
        record["ann"] = expr(node.returns)
    defaults = {}
    positional = [*node.args.posonlyargs, *node.args.args]
    for a, d in [*zip(positional[len(positional) - len(node.args.defaults):], node.args.defaults),
                 *zip(node.args.kwonlyargs, node.args.kw_defaults)]:
        if d is not None and not (isinstance(d, ast.Constant) and d.value is None):
            defaults[a.arg] = expr(d)
    if defaults:
        record["defaults"] = defaults
    if decorators:
        record["decorators"] = decorators
    cases = {}
    for d in node.decorator_list:
        if isinstance(d, ast.Call) and _last(d.func) == "parametrize" and len(d.args) >= 2:
            names = d.args[0]
            names = names.value.split(",") if isinstance(names, ast.Constant) and isinstance(
                names.value, str) else [getattr(e, "value", "") for e in getattr(names, "elts", [])]
            for n, name in enumerate(names):
                each = ["i", expr(d.args[1])]
                cases[str(name).strip()] = each if len(names) == 1 else ["k", each, n]
        elif isinstance(d, ast.Call) and _last(d.func) == "usefixtures":
            record["usefixtures"] = [a.value for a in d.args if isinstance(a, ast.Constant)]
        elif isinstance(d, ast.Call) and _last(d.func) == "fixture":
            name = next((k.value for k in d.keywords if k.arg == "name"), None)
            if isinstance(name, ast.Constant):
                record["fixture_name"] = name.value
    if cases:
        record["cases"] = cases
    containers = _stored_in(node)
    if containers:
        record["stores"] = containers
    return record, reader


def _stored_in(node: ast.AST) -> list[str]:
    """The containers a function puts a function parameter in: ``REGISTRY[name] = function``."""
    params = {a.arg for inner in ast.walk(node) if isinstance(
        inner, ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda) for a, _ in _params(inner.args)}
    out = []
    for inner in ast.walk(node):
        if isinstance(inner, ast.Assign) and isinstance(inner.value, ast.Name) and inner.value.id in params:
            out += [_dotted(t.value) for t in inner.targets if isinstance(t, ast.Subscript)]
        elif isinstance(inner, ast.Call) and isinstance(inner.func, ast.Attribute) and inner.func.attr in (
                "append", "add", "register", "setdefault", "insert"):
            if any(isinstance(a, ast.Name) and a.id in params for a in inner.args):
                out.append(_dotted(inner.func.value))
    return sorted({c for c in out if c})


def dynamic_facts(source: str, module: str = "", is_package: bool = False) -> dict:
    """The dynamic facts of one file, by the scopes of :func:`graph.facts.file_facts`."""
    try:
        tree = parse(source)
    except (SyntaxError, ValueError) as exc:
        return {"version": DYNAMIC_FACTS_VERSION, "error": exc.__class__.__name__, "scopes": {}, "classes": {}}
    scopes: dict[str, dict] = {}
    classes: dict[str, dict] = {}

    def visit_def(node, prefix: str, owner: str | None) -> None:
        qual = prefix + node.name
        if isinstance(node, ast.ClassDef):
            reader = _read(node)
            scopes[qual] = _record(reader, node.lineno)
            fields = {name: [[qual, e] for e in found] for name, found in reader.env.items()}
            classes[qual] = {"fields": fields, "assigned": sorted(
                t.id for s in node.body if isinstance(s, ast.Assign) for t in s.targets if isinstance(t, ast.Name))}
            for stmt in node.body:
                if isinstance(stmt, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
                    visit_def(stmt, qual + ".", qual)
            return
        record, reader = _function(node, owner is not None)
        if not any((_dotted(d) or "").endswith((".setter", ".deleter")) for d in node.decorator_list):
            scopes[qual] = record  # else the getter of the same name says what the property gives
        if owner is not None:
            for name, found in reader.fields.items():
                classes[owner]["fields"].setdefault(name, []).extend([qual, e] for e in found)
        for sub in ast.walk(node):
            if sub is not node and isinstance(sub, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef) \
                    and _direct_parent_def(node, sub):
                visit_def(sub, qual + ".", None)

    rest: list[ast.stmt] = []
    for stmt in _top(tree.body):
        if isinstance(stmt, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            visit_def(stmt, "", None)
        elif isinstance(stmt, ast.Assign | ast.AnnAssign) and _const_names(stmt):
            if stmt.value is None:
                continue
            reader = _Reader(stmt)
            reader.table(stmt.value)
            reader.visit(stmt.value)
            record = _record(reader, stmt.lineno)
            ann = getattr(stmt, "annotation", None)
            record["value"] = [expr(stmt.value)] + ([["T", expr(ann)]] if ann is not None else [])
            for name in _const_names(stmt):
                scopes[name] = record
        else:
            rest.append(stmt)
    scopes["<module>"] = _record(_read(ast.Module(body=rest, type_ignores=[])), 1)
    # names a ``with``, ``for`` or ``try`` header binds around module-level statements that ``_top`` lifts out
    env = scopes["<module>"].setdefault("env", {})
    for stmt in ast.walk(tree) if any(isinstance(s, ast.With) for s in tree.body) else ():
        if isinstance(stmt, ast.With) and stmt in tree.body:
            for item in stmt.items:
                if isinstance(item.optional_vars, ast.Name):
                    env.setdefault(item.optional_vars.id, []).append(["w", expr(item.context_expr)])
    return {"version": DYNAMIC_FACTS_VERSION, "scopes": scopes, "classes": classes}
