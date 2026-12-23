"""Code written more than once: twins of functions, of formulas and of numeric constants.

GR2's graph links code that *calls* each other; two copies of the same maths are, by definition,
not linked. This module finds them from the syntax tree alone (standard library, nothing imported):

- **exact twins**: functions whose bodies are the same once docstrings, annotations and local names are
  dropped (:func:`function_shape`). The names of what is *called* stay (``np.median`` is not
  ``np.mean``), and so do the constants. ``constants=False`` gives the looser key under which two copies
  that differ only in a number or a text still meet: the drift candidates;
- **near twins**: functions that share most of their 5-token shingles (:func:`near_twins`);
- **formula twins**: arithmetic or numpy expressions of a minimum size with the same shape in
  different functions (:func:`formulas`), operands of ``+`` and ``*`` in any order;
- **operation twins**: functions of different modules that call the same *rare* set of numeric
  operations, whatever their structure (:func:`operation_twins`): a rewritten copy;
- **numeric constants**: module-level numbers by name and by value (:func:`numeric_constants`).

Every result is a candidate for a reader, never proof: two functions can share a shape and mean
different things, and a copy rewritten with other operations, or with another shape and other names, is
not found.
"""

from __future__ import annotations

import ast
import hashlib
import math
from collections import Counter, defaultdict
from dataclasses import dataclass, field

NUMERIC_ROOTS = frozenset({"np", "numpy", "scipy", "ndi", "ndimage", "math", "torch", "F", "cv2", "skimage",
                           "stats", "xp", "cp", "nb", "numba", "linalg", "signal", "fft", "measure", "filters",
                           "morphology", "kornia"})
PLUMBING = frozenset({"asarray", "array", "ascontiguousarray", "float32", "float64", "int64", "int32", "uint8",
                      "uint16", "bool_", "ndarray", "zeros", "empty", "ones", "zeros_like", "empty_like",
                      "ones_like", "full", "arange", "integer", "floating", "dtype", "issubdtype", "shape",
                      "nan", "inf", "newaxis", "iinfo", "finfo", "errstate", "pi", "stack", "concatenate",
                      "isfinite", "where", "any", "all", "sum", "max", "min", "abs", "generic", "number",
                      "result_type", "no_grad", "inference_mode", "Tensor", "tensor", "device", "from_numpy",
                      "ceil", "floor", "isnan", "nonzero", "unique", "sqrt", "round", "rint", "as_tensor"})
"""Numeric names too common to say that two functions compute the same thing."""


@dataclass
class Unit:
    """One function or method of a brick's package."""

    id: str
    brick: str
    file: str
    line: int
    end: int
    qual: str
    exact: str = ""
    loose: str = ""
    size: int = 0
    tokens: list[str] = field(default_factory=list)
    ops: frozenset[str] = frozenset()
    formulas: list[tuple[str, int, int, str]] = field(default_factory=list)
    """``(shape hash, line, number of nodes, source text)``."""
    one_statement: bool = False
    """The body, docstring aside, is one statement without a block of its own (a ``return``, an assignment)."""


def _strip(fn: ast.AST) -> list[ast.stmt]:
    body = list(fn.body)
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
            and isinstance(body[0].value.value, str):
        body = body[1:]
    return body


def _bound_names(fn: ast.AST) -> set[str]:
    """Names the function binds itself: arguments, assignments, loop variables."""
    args = fn.args
    names = {a.arg for a in [*args.posonlyargs, *args.args, *args.kwonlyargs]}
    names |= {a.arg for a in (args.vararg, args.kwarg) if a}
    for node in ast.walk(fn):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names.add(node.id)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            names.add(node.name)
    return names


class _Tokens:
    """The tree as a token list: local names numbered by first use, annotations left out."""

    def __init__(self, local: set[str] | None, constants: bool, commutative: bool = False) -> None:
        self.local, self.constants, self.commutative = local, constants, commutative
        self.seen: dict[str, str] = {}
        self.out: list[str] = []

    def name(self, text: str) -> str:
        if self.local is not None and text not in self.local:
            return text
        return self.seen.setdefault(text, f"v{len(self.seen)}")

    def visit(self, node) -> None:
        if isinstance(node, list):
            self.out.append("[")
            for item in node:
                self.visit(item)
            self.out.append("]")
        elif isinstance(node, ast.Name):
            self.out.append(self.name(node.id))
        elif isinstance(node, ast.arg):
            self.out.append(self.name(node.arg))
        elif isinstance(node, ast.Constant):
            self.out.append(repr(node.value) if self.constants else type(node.value).__name__)
        elif isinstance(node, ast.JoinedStr) and not self.constants:
            self.out.append("str")
        elif isinstance(node, ast.AnnAssign):
            self.out.append("Assign")
            self.visit([node.target])
            self.visit(node.value)
        elif self.commutative and isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mult)):
            kind = type(node.op)
            terms: list[ast.AST] = []
            stack = [node]
            while stack:
                item = stack.pop()
                if isinstance(item, ast.BinOp) and isinstance(item.op, kind):
                    stack += [item.right, item.left]
                else:
                    terms.append(item)
            self.out.append(kind.__name__)
            for term in sorted(terms, key=_blind):
                self.visit(term)
            self.out.append(")")
        elif isinstance(node, ast.AST):
            self.out.append(type(node).__name__)
            for name, value in ast.iter_fields(node):
                if name in ("annotation", "returns", "ctx", "type_comment", "kind", "type_params", "decorator_list"):
                    continue
                if isinstance(value, (ast.AST, list)):
                    self.visit(value)
                elif value is not None:
                    self.out.append(str(value))
        elif node is not None:
            self.out.append(str(node))


def _blind(node: ast.AST) -> str:
    """A sort key that does not see names, so ``a*b`` and ``b*a`` order alike."""
    tok = _Tokens(None, True)
    tok.name = lambda text: "v"  # type: ignore[method-assign]
    tok.visit(node)
    return " ".join(tok.out)


def _digest(tokens: list[str]) -> str:
    return hashlib.sha1("\x00".join(tokens).encode()).hexdigest()[:16]


def function_shape(fn: ast.AST, constants: bool = True) -> list[str]:
    tok = _Tokens(_bound_names(fn), constants)
    tok.visit([a for a in [*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs]
               if a.arg not in ("self", "cls")])
    tok.visit(_strip(fn))
    return tok.out


def _root(node: ast.AST) -> str | None:
    while isinstance(node, ast.Attribute):
        node = node.value
    return node.id if isinstance(node, ast.Name) else None


def _numeric(node: ast.AST) -> bool:
    if isinstance(node, ast.BinOp) and not isinstance(node.op, (ast.BitOr, ast.BitAnd, ast.Mod)):
        return True
    return isinstance(node, ast.Call) and _root(node.func) in NUMERIC_ROOTS


def formulas(fn: ast.AST, source: str, minimum: int = 14) -> list[tuple[str, int, int, str]]:
    """The largest numeric expressions of a function with at least ``minimum`` syntax nodes and two operators."""
    found = []

    def walk(node: ast.AST) -> None:
        if isinstance(node, ast.expr) and _numeric(node):
            nodes = sum(1 for n in ast.walk(node) if isinstance(n, (ast.expr, ast.operator)))
            ops = sum(1 for n in ast.walk(node) if isinstance(n, (ast.BinOp, ast.Call)))
            text = any(isinstance(n, ast.Constant) and isinstance(n.value, str) for n in ast.walk(node))
            if nodes >= minimum and ops >= 3 and not text:
                tok = _Tokens(None, True, commutative=True)
                # what is called keeps its name; every other name is a variable
                called = {n.func.id for n in ast.walk(node)
                          if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
                roots = {n.id for n in ast.walk(node) if isinstance(n, ast.Name) and n.id in NUMERIC_ROOTS}
                tok.local = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)} - called - roots
                tok.visit(node)
                found.append((_digest(tok.out), node.lineno, nodes,
                              " ".join((ast.get_source_segment(source, node) or "").split())))
        for child in ast.iter_child_nodes(node):
            if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                walk(child)

    for stmt in _strip(fn):
        walk(stmt)
    return found


def operations(fn: ast.AST) -> frozenset[str]:
    """Numeric functions called or named (last part of the name), without :data:`PLUMBING`."""
    out = set()
    for node in ast.walk(fn):
        if isinstance(node, ast.Attribute) and _root(node) in NUMERIC_ROOTS and node.attr not in PLUMBING:
            out.add(node.attr)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.MatMult):
            out.add("@")
    return frozenset(out - {"random", "ndimage", "functional", "linalg", "fft", "stats"})


def units_of(source: str, brick: str, file: str, module: str) -> list[Unit]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    out: list[Unit] = []

    def walk(node: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                qual = prefix + child.name
                tokens = function_shape(child)
                out.append(Unit(f"{module}:{qual}", brick, file, child.lineno, child.end_lineno or child.lineno,
                                qual, _digest(tokens), _digest(function_shape(child, False)), len(tokens),
                                tokens, operations(child), formulas(child, source),
                                len(body := _strip(child)) <= 1 and not any(hasattr(s, "body") for s in body)))
                walk(child, qual + ".")
            elif isinstance(child, ast.ClassDef):
                walk(child, f"{prefix}{child.name}.")
            else:
                walk(child, prefix)

    walk(tree, "")
    return out


def twin_groups(units: list[Unit], key: str, minimum: int) -> list[list[Unit]]:
    """Units with the same ``exact`` or ``loose`` key and at least ``minimum`` tokens, largest first."""
    groups: dict[str, list[Unit]] = defaultdict(list)
    for unit in units:
        if unit.size >= minimum:
            groups[getattr(unit, key)].append(unit)
    found = [sorted(g, key=lambda u: u.id) for g in groups.values() if len(g) > 1]
    return sorted(found, key=lambda g: (-g[0].size * (len(g) - 1), g[0].id))


def near_twins(units: list[Unit], minimum: int = 60, share: float = 0.6, width: int = 5,
               common: int = 40, only: frozenset[str] | None = None) -> list[tuple[float, Unit, Unit]]:
    """Pairs whose token shingles overlap by at least ``share`` (Jaccard), exact twins left out.

    ``only`` keeps the pairs with one of these unit ids (one function against all, much faster).

    A shingle found in more than ``common`` functions does not open a pair (it is boilerplate) but still
    counts in the ratio.
    """
    chosen = [u for u in units if u.size >= minimum]
    sets = [frozenset(hash(tuple(u.tokens[i:i + width])) for i in range(len(u.tokens) - width + 1))
            for u in chosen]
    index: dict[int, list[int]] = defaultdict(list)
    for i, shingles in enumerate(sets):
        for s in shingles:
            index[s].append(i)
    shared: Counter = Counter()
    for holders in index.values():
        if 1 < len(holders) <= common and (only is None or any(chosen[i].id in only for i in holders)):
            for a in range(len(holders)):
                for b in range(a + 1, len(holders)):
                    shared[(holders[a], holders[b])] += 1
    out = []
    for (a, b), n in shared.items():
        small, large = sorted((len(sets[a]), len(sets[b])))
        if only is not None and chosen[a].id not in only and chosen[b].id not in only:
            continue
        if small < share * large or n < 0.25 * small or chosen[a].exact == chosen[b].exact:
            continue
        ratio = len(sets[a] & sets[b]) / len(sets[a] | sets[b])
        if ratio >= share and not _nested(chosen[a], chosen[b]):
            out.append((round(ratio, 3), chosen[a], chosen[b]))
    return sorted(out, key=lambda t: (-t[0] * min(t[1].size, t[2].size), t[1].id, t[2].id))


def _nested(a: Unit, b: Unit) -> bool:
    return a.file == b.file and a.brick == b.brick and (a.line <= b.line <= a.end or b.line <= a.line <= b.end)


def formula_groups(units: list[Unit]) -> list[list[tuple[Unit, int, int, str]]]:
    """The same formula in different functions; a formula inside a larger one already reported is left out."""
    groups: dict[str, list[tuple[Unit, int, int, str]]] = defaultdict(list)
    for unit in units:
        for shape, line, nodes, text in unit.formulas:
            groups[shape].append((unit, line, nodes, text))
    out, seen = [], set()
    for group in sorted(groups.values(), key=lambda g: -g[0][2]):
        # a nested function's formula is seen from its outer function too: one place, the inner one kept
        inner = {(u.brick, u.file, line): (u, line, nodes, text)
                 for u, line, nodes, text in sorted(group, key=lambda t: t[0].line)}
        group = list(inner.values())
        places = frozenset((u.brick, u.file, line) for u, line, _, _ in group)
        if len({u.id for u, *_ in group}) < 2 or places in seen:
            continue
        seen.add(places)
        out.append(sorted(group, key=lambda t: (t[0].id, t[1])))
    return out


def operation_twins(units: list[Unit], share: float = 0.6, weight: float = 9.0) -> list[tuple[float, Unit, Unit]]:
    """Pairs of functions in different modules with the same rare numeric operations (IDF-weighted Jaccard)."""
    chosen = [u for u in units if len(u.ops) >= 2]
    count = Counter(op for u in chosen for op in u.ops)
    idf = {op: math.log(1 + len(chosen) / n) for op, n in count.items()}
    index: dict[str, list[int]] = defaultdict(list)
    for i, u in enumerate(chosen):
        for op in u.ops:
            index[op].append(i)
    pairs: set[tuple[int, int]] = set()
    for holders in index.values():
        if len(holders) <= 40:
            pairs.update((a, b) for i, a in enumerate(holders) for b in holders[i + 1:])
    out = []
    for a, b in pairs:
        ua, ub = chosen[a], chosen[b]
        if (ua.brick, ua.file) == (ub.brick, ub.file):
            continue
        both = sum(idf[o] for o in ua.ops & ub.ops)
        ratio = both / sum(idf[o] for o in ua.ops | ub.ops)
        if ratio >= share and both >= weight:
            out.append((round(ratio, 3), ua, ub))
    return sorted(out, key=lambda t: (-t[0] * sum(idf[o] for o in t[1].ops & t[2].ops), t[1].id, t[2].id))


@dataclass(frozen=True)
class Constant:
    brick: str
    file: str
    line: int
    name: str
    value: float


def _number(node: ast.AST) -> float | None:
    """The value of a numeric literal expression (``1e-3``, ``-1``, ``2**16 - 1``, ``64 * 1024``)."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        value = _number(node.operand)
        return None if value is None else -value
    if isinstance(node, ast.BinOp):
        a, b = _number(node.left), _number(node.right)
        if a is None or b is None or (isinstance(node.op, ast.Pow) and abs(b) > 64):
            return None
        try:
            return {ast.Add: lambda: a + b, ast.Sub: lambda: a - b, ast.Mult: lambda: a * b,
                    ast.Div: lambda: a / b, ast.Pow: lambda: a ** b,
                    ast.LShift: lambda: int(a) << int(b)}[type(node.op)]()
        except (KeyError, ZeroDivisionError, OverflowError, ValueError):
            return None
    return None


def numeric_constants(source: str, brick: str, file: str) -> list[Constant]:
    """Module-level ``NAME = number``."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    out = []
    for stmt in tree.body:
        targets = stmt.targets if isinstance(stmt, ast.Assign) else \
            [stmt.target] if isinstance(stmt, ast.AnnAssign) and stmt.value else []
        for target in targets:
            if isinstance(target, ast.Name):
                value = _number(stmt.value)
                if value is not None:
                    out.append(Constant(brick, file, stmt.lineno, target.id, value))
    return out
