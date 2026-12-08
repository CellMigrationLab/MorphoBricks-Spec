"""Gates G11-G14 (ADR 0014 amendment S10, accepted by the owner on 6 December 2026).

Shared by every brick (ADR 0014 S9) and vendored with the other gates; ``gates.all_findings`` adds
their findings, which a brick baselines like any other (G2).

- G11 :func:`default_findings`: an ``entry_settings.json`` ``default`` only from the Spec's closed
  list (ADR 0007 RE5/E5), with its ``spec`` citation, name, type and value (``spec_defaults.toml``).
- G12 :func:`shared_key_findings`: a shared setting a brick declares has the type, identity flag,
  ``required`` and (no) default the Spec gives it (``shared_keys.toml``), and is declared in
  ``[common]`` (ADR 0013, accepted 6 December 2026).
- G13 :func:`refusal_code_findings`: every ``ENTRY_*`` / ``RUN_FOLDER_*`` code written in the package
  or the register is one the accepted ADRs define (``refusal_codes.toml``); a superseded code is named.
- G14 :func:`comparison_findings`: each route row has a test that compares through the shared
  ``equivalence`` helpers (``assert_routes_identical``, or ``route_differences`` asserted empty, never
  an assertion that requires a difference or one whose failure is expected),
  and every output a ``Volatile(files=...)`` leaves out is in the register with a ``why``.

What these static checks cannot prove (S10): that a route test fed the routes the same input, that
the entry applies only the declared defaults at run time, or a code built at run time
(``f"ENTRY_{x}"``). Functional tests remain the evidence for those.

Standard library only, Python 3.11 or newer.
"""

from __future__ import annotations

import ast
import json
import re
import tomllib
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

import scan
from scan import Finding, Unit

HERE = Path(__file__).resolve().parent
CODE = re.compile(r"^(ENTRY|RUN_FOLDER)_[A-Z0-9_]*[A-Z0-9]$")
"""A string that is, as a whole, a refusal code of the namespaces G13 covers."""
COMPARE = "equivalence.assert_routes_identical"
DIFFERENCES = "equivalence.route_differences"


def _data(name: str) -> dict:
    """Return one of the gates' Spec data files."""
    return tomllib.loads((HERE / name).read_text(encoding="utf-8"))


def entry_declarations(root: Path, units: Iterable[Unit], source: str) -> dict[str, dict]:
    """Return each ``entry_settings.json`` of the package, by its path relative to the brick."""
    found = {}
    for path in sorted((root / source).rglob("entry_settings.json")):
        found[path.relative_to(root).as_posix()] = json.loads(path.read_text(encoding="utf-8"))
    return found


# --- G11 -----------------------------------------------------------------------------------


def default_findings(declarations: Mapping[str, Mapping[str, Mapping]]) -> list[Finding]:
    """G11: return each declared default that is not a closed-list row with its citation, name, type and value."""
    rows = _data("spec_defaults.toml")["defaults"]
    findings = []
    for file, settings in sorted(declarations.items()):
        for key, field in sorted(settings.items()):
            if not isinstance(field, Mapping) or "default" not in field:
                continue
            name, problems = key.rsplit(".", 1)[-1], []
            row = rows.get(name)
            if row is None:
                problems.append(f"{name} is not in the Spec's closed list of defaults")
            elif row.get("scope") == "notebook_only":
                problems.append(f"{name} has a default only in the notebook card ({row['source']})")
            else:
                if field.get("type") != row["type"]:
                    problems.append(f"type {field.get('type')!r} is not the closed list's {row['type']!r}")
                if field["default"] != row["value"] or type(field["default"]) is not type(row["value"]):
                    problems.append(f"default {field['default']!r} is not the closed list's {row['value']!r}")
            if not str(field.get("spec", "")).strip():
                problems.append("the default has no spec citation")
            findings += [Finding("G11", file, key, "default", 1, f"{file}: {key}: {problem}") for problem in problems[:1]]
    return findings


# --- G12 -----------------------------------------------------------------------------------


def shared_key_findings(declarations: Mapping[str, Mapping[str, Mapping]]) -> list[Finding]:
    """G12: return each shared setting declared outside ``[common]``, or against the Spec's constraints."""
    keys = _data("shared_keys.toml")["keys"]
    findings = []
    for file, settings in sorted(declarations.items()):
        for key, field in sorted(settings.items()):
            name = key.rsplit(".", 1)[-1]
            rule = keys.get(name)
            if rule is None or not isinstance(field, Mapping):
                continue
            if key != f"common.{name}":
                findings.append(Finding("G12", file, key, "section", 1,
                                        f"{file}: {key}: a shared setting goes in [common], as common.{name} (ADR 0013)"))
            if field.get("type") != rule["type"]:
                findings.append(Finding("G12", file, key, "type", 1,
                                        f"{file}: {key}: type {field.get('type')!r}, the Spec's is {rule['type']!r}"))
            if "affects_values" in rule and field.get("affects_values", True) != rule["affects_values"]:
                findings.append(Finding("G12", file, key, "affects_values", 1,
                                        f"{file}: {key}: affects_values must be {rule['affects_values']} ({rule['source']})"))
            if "required" in rule and field.get("required") != rule["required"]:
                findings.append(Finding("G12", file, key, "required", 1,
                                        f"{file}: {key}: required must be {rule['required']!r} ({rule['source']})"))
            if rule.get("default") is False and "default" in field:
                findings.append(Finding("G12", file, key, "default", 1,
                                        f"{file}: {key}: has no default ({rule['source']})"))
    return findings


# --- G13 -----------------------------------------------------------------------------------


def refusal_code_findings(units: Iterable[Unit], register: Mapping, register_name: str) -> list[Finding]:
    """G13: return the codes the package or the register writes that no accepted ADR defines.

    A code is a string constant that is, as a whole, ``ENTRY_...`` or ``RUN_FOLDER_...``; a
    docstring or a message that mentions one is not, nor a name the module binds or imports (``__all__``). A
    code built at run time is not seen.
    """
    catalogue = _data("refusal_codes.toml")
    codes, superseded = catalogue["codes"], catalogue["superseded"]

    def problem(code: str) -> str | None:
        if code in codes:
            return None
        if code in superseded:
            return f"superseded code {code} (now {superseded[code]})"
        return f"unknown code {code}"

    findings: dict[str, Finding] = {}
    for unit in units:
        names = {name for node in ast.walk(unit.tree) for name in scan._bound_names(node)}
        names |= {node.name for node in ast.walk(unit.tree) if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        names |= {(alias.asname or alias.name).split(".")[0] for node in ast.walk(unit.tree)
                  if isinstance(node, (ast.Import, ast.ImportFrom)) for alias in node.names}
        for node in ast.walk(unit.tree):  # a module's own name in ``__all__`` is a name, not a code
            if (isinstance(node, ast.Constant) and isinstance(node.value, str) and CODE.match(node.value)
                    and node.value not in names):
                what = problem(node.value)
                if what:
                    key = f"{unit.name}::{what}"
                    found = findings.get(key)
                    findings[key] = Finding("G13", unit.name, "<codes>", what, (found.size if found else 0) + 1,
                                            f"{unit.name}: {what}: not in the Spec's catalogue (tools/gates/refusal_codes.toml)")
    for refusal in register.get("refusals", []):
        what = problem(refusal["code"]) if CODE.match(refusal["code"]) else None
        if what:
            findings[f"{register_name}::{what}"] = Finding("G13", register_name, "<refusals>", what, 1,
                                                           f"{register_name}: [[refusals]] {what}")
    return sorted(findings.values(), key=lambda finding: finding.key)


# --- G14 -----------------------------------------------------------------------------------


def _is(node: ast.AST, aliases: Mapping[str, str], name: str) -> bool:
    """Return whether a call target is ``name`` (a shared helper), read through the imports."""
    called = scan.dotted(node, aliases)
    return called == name or called.endswith("." + name)


NEUTRALISERS = frozenset({"raises", "assertRaises", "assertRaisesRegex", "suppress"})
"""G14: a context (or a call, ``pytest.raises(E, f, x)``) that turns a failed assertion into a pass when
it expects an ``AssertionError``; a comparison under it requires a difference."""
CAUGHT = frozenset({"AssertionError", "Exception", "BaseException"})
"""The exception names that catch an ``AssertionError``. A name the gate cannot resolve counts as one."""
EMPTY_CHECKS = frozenset({"assertFalse"})
EQUAL_CHECKS = frozenset({"assertEqual", "assertListEqual", "assertSequenceEqual"})
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


class _Reader:
    """What G14 reads of one route test: the functions, assignments and imports of the nodes G10 follows."""

    def __init__(self, nodes: Sequence[ast.AST], aliases: Mapping[str, str]) -> None:
        self.aliases = aliases
        self.functions = {node.name: node for node in nodes if isinstance(node, FUNCTIONS)}
        self.values: dict[str, list[ast.AST]] = {}
        self.tables: dict[str, ast.AST] = {}
        for node in nodes:
            if isinstance(node, (ast.Assign, ast.AnnAssign)) and not isinstance(node, FUNCTIONS):
                for name in scan._bound_names(node):
                    self.tables[name] = node
            for inner in ast.walk(node):
                if isinstance(inner, ast.Assign) and len(inner.targets) == 1 and isinstance(inner.targets[0], ast.Name):
                    self.values.setdefault(inner.targets[0].id, []).append(inner.value)

    def _last(self, node: ast.AST) -> str:
        return scan.dotted(node, self.aliases).rsplit(".", 1)[-1]

    def exceptions(self, node: ast.AST | None, depth: int = 0) -> set[str]:
        """Return the exception names an ``except`` clause or a ``raises`` argument stands for; ``?`` if unknown."""
        if node is None:
            return {"BaseException"}
        if depth > 8:
            return {"?"}
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            return set().union(*(self.exceptions(e, depth + 1) for e in node.elts)) if node.elts else set()
        if isinstance(node, ast.Starred):
            return self.exceptions(node.value, depth + 1)
        if isinstance(node, ast.Name) and node.id in self.values:
            return set().union(*(self.exceptions(v, depth + 1) for v in self.values[node.id]))
        if isinstance(node, (ast.Name, ast.Attribute)):
            return {self._last(node)}
        return {"?"}

    def catches(self, nodes: Iterable[ast.AST | None]) -> bool:
        """Return whether these exception expressions catch an ``AssertionError`` (an unknown one does)."""
        return any(self.exceptions(node) & (CAUGHT | {"?"}) for node in nodes)

    def expects_failure(self, call: ast.AST) -> bool:
        """Return whether a call is ``pytest.raises`` / ``assertRaises`` / ``suppress`` of an ``AssertionError``."""
        if not (isinstance(call, ast.Call) and self._last(call.func) in NEUTRALISERS):
            return False
        if self._last(call.func) == "suppress":
            given = [*call.args]
        else:
            given = call.args[:1] + [k.value for k in call.keywords if k.arg in {"expected_exception", "exception"}]
        return self.catches(given) if given else True

    def live(self, root: ast.AST) -> tuple[list[ast.AST], dict[str, ast.AST]]:
        """Return the nodes of a function that run with their failures reported, and its nested definitions.

        Not followed: the body under an expected or swallowed ``AssertionError`` (``with pytest.raises``,
        ``suppress``, an ``except`` that catches it, a ``finally`` that returns, breaks or continues), the
        arguments of ``pytest.raises(E, f, ...)``, a branch whose condition is a constant that excludes it, a
        lambda, and a nested function or class (followed only when the live code names it).
        """
        found: list[ast.AST] = []
        nested: dict[str, ast.AST] = {}

        def swallowing(statements: list[ast.stmt]) -> bool:
            stack = list(statements)
            while stack:
                node = stack.pop()
                if isinstance(node, (ast.Return, ast.Break, ast.Continue)):
                    return True
                if not isinstance(node, (*FUNCTIONS, ast.ClassDef, ast.Lambda)):
                    stack.extend(ast.iter_child_nodes(node))
            return False

        def visit(node: ast.AST) -> None:
            found.append(node)
            if isinstance(node, ast.Lambda):
                return
            if node is not root and isinstance(node, (*FUNCTIONS, ast.ClassDef)):
                nested[node.name] = node
                return
            if isinstance(node, (ast.With, ast.AsyncWith)):
                for item in node.items:
                    visit(item.context_expr)
                if not any(self.expects_failure(item.context_expr) for item in node.items):
                    for statement in node.body:
                        visit(statement)
                return
            if isinstance(node, ast.Try) or type(node).__name__ == "TryStar":
                if not (self.catches([h.type for h in node.handlers]) and node.handlers) and not swallowing(node.finalbody):
                    for statement in node.body:
                        visit(statement)
                for part in [*node.handlers, *node.orelse, *node.finalbody]:
                    visit(part)
                return
            if isinstance(node, (ast.If, ast.While, ast.IfExp)) and isinstance(node.test, ast.Constant):
                taken = node.body if node.test.value else node.orelse
                for part in taken if isinstance(taken, list) else [taken]:
                    visit(part)
                return
            if isinstance(node, ast.Call) and self.expects_failure(node):
                visit(node.func)
                return
            for child in ast.iter_child_nodes(node):
                visit(child)

        for statement in getattr(root, "body", [root]):
            visit(statement)
        return found, nested

    def differences(self, node: ast.AST, named: set[str]) -> bool:
        """Return whether a node is a ``route_differences(...)`` result: the call, or a name bound once to it."""
        return ((isinstance(node, ast.Call) and _is(node.func, self.aliases, DIFFERENCES))
                or (isinstance(node, ast.Name) and node.id in named))

    def no_difference(self, test: ast.AST, named: set[str]) -> bool:
        """Return whether an ``assert``'s test is true exactly when the differences are empty.

        ``not D``, ``D == []`` (either side), ``len(D) == 0`` (either side); ``D`` the call or a name bound
        once to it. ``assert D`` requires a difference; ``D is not None`` or ``... or True`` asserts nothing.
        """
        def counted(node: ast.AST) -> bool:
            return (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "len"
                    and len(node.args) == 1 and not node.keywords and self.differences(node.args[0], named))

        if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
            return self.differences(test.operand, named)
        if isinstance(test, ast.Compare) and len(test.ops) == 1 and isinstance(test.ops[0], ast.Eq):
            for one, other in ((test.left, test.comparators[0]), (test.comparators[0], test.left)):
                if self.differences(one, named) and isinstance(other, ast.List) and not other.elts:
                    return True
                if counted(one) and isinstance(other, ast.Constant) and type(other.value) is int and other.value == 0:
                    return True
        return False

    def unittest_no_difference(self, call: ast.Call, named: set[str]) -> bool:
        """Return whether a call is ``self.assertFalse(D)`` or ``self.assertEqual(D, [])`` (either order)."""
        if not isinstance(call.func, ast.Attribute) or call.keywords:
            return False
        if call.func.attr in EMPTY_CHECKS and len(call.args) >= 1:
            return self.differences(call.args[0], named)
        if call.func.attr in EQUAL_CHECKS and len(call.args) >= 2:
            first, second = call.args[:2]
            return any(self.differences(one, named) and isinstance(other, ast.List) and not other.elts
                       for one, other in ((first, second), (second, first)))
        return False

    def compares_in(self, function: ast.AST, nodes: list[ast.AST]) -> bool:
        """Return whether a function's live nodes assert that the routes agree."""
        stores: dict[str, list[ast.AST]] = {}
        for node in ast.walk(function):
            if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
                stores.setdefault(node.id, []).append(node)
        named = {inner.targets[0].id for inner in ast.walk(function)
                 if isinstance(inner, ast.Assign) and len(inner.targets) == 1 and isinstance(inner.targets[0], ast.Name)
                 and len(stores.get(inner.targets[0].id, [])) == 1 and self.differences(inner.value, set())}
        asserted = {id(n) for inner in nodes if isinstance(inner, ast.Assert) for n in ast.walk(inner.test)}
        for inner in nodes:
            if isinstance(inner, ast.Call) and _is(inner.func, self.aliases, COMPARE) and id(inner) not in asserted:
                return True
            if isinstance(inner, ast.Assert) and self.no_difference(inner.test, named):
                return True
            if isinstance(inner, ast.Call) and self.unittest_no_difference(inner, named):
                return True
        return False


def compares(nodes: Sequence[ast.AST], aliases: Mapping[str, str]) -> bool:
    """Return whether a route test asserts that the routes agree, through the shared helpers.

    ``assert_routes_identical(...)`` asserts itself; ``route_differences(...)`` counts only when asserted
    empty (``assert not D``, ``assert D == []``, ``assert len(D) == 0``, ``self.assertFalse(D)``,
    ``self.assertEqual(D, [])``; ``D`` the call or a name bound once to it). Only code that runs with its
    failure reported counts: from the test (and its fixtures of the file), the helpers and nested functions
    its live code names, never code under an expected or swallowed ``AssertionError``, a constant-false
    branch or a lambda (Spec issue 109). A static check: it does not prove the routes had the same input.
    """
    reader = _Reader(nodes, aliases)
    roots = [f for name, f in reader.functions.items() if name.startswith("test")] or list(reader.functions.values())
    todo = list(roots)
    for root in roots:
        todo += [reader.functions[a.arg] for a in root.args.args if a.arg in reader.functions]  # fixtures
    seen: set[int] = set()
    while todo:
        function = todo.pop()
        if id(function) in seen:
            continue
        seen.add(id(function))
        found, nested = reader.live(function)
        named_here = set()
        index = 0
        while index < len(found):  # a nested function the live code names runs with it
            node = found[index]
            index += 1
            if isinstance(node, ast.Name) and node.id in nested and node.id not in named_here:
                named_here.add(node.id)
                more, inner = reader.live(nested[node.id])
                found += more
                nested.update(inner)
        if reader.compares_in(function, found):
            return True
        for node in found:
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                if node.id in reader.functions:
                    todo.append(reader.functions[node.id])
                elif node.id in reader.tables:  # ``ROUTES = {"cli": _cli}``: the helpers a table lists
                    todo += [reader.functions[n.id] for n in ast.walk(reader.tables[node.id])
                             if isinstance(n, ast.Name) and n.id in reader.functions]
    return False


def excluded_outputs(nodes: Iterable[ast.AST], aliases: Mapping[str, str]) -> tuple[set[str], bool]:
    """Return ``(patterns, readable)``: the ``Volatile(files=...)`` patterns these nodes give, and
    whether every one is a literal (a computed pattern cannot be checked against the register)."""
    patterns, readable = set(), True
    for node in nodes:
        for call in ast.walk(node):
            if not (isinstance(call, ast.Call) and _is(call.func, aliases, "equivalence.Volatile")):
                continue
            given = [k.value for k in call.keywords if k.arg == "files"] + call.args[2:3]
            for value in given:
                if isinstance(value, (ast.List, ast.Tuple, ast.Set)) and all(
                        isinstance(e, ast.Constant) and isinstance(e.value, str) for e in value.elts):
                    patterns |= {e.value for e in value.elts}
                else:
                    readable = False
    return patterns, readable


def comparison_findings(rows: Iterable[Mapping], register: Mapping, register_name: str,
                        reached: Mapping[str, tuple[list[ast.AST], Mapping[str, str]]]) -> list[Finding]:
    """G14: return each route row no test of which compares, and each output left out without a ``why``.

    ``reached`` maps a test key to the nodes it runs (itself, the helpers, fixtures and tables of
    its file G10 follows) and its file's imports.
    """
    declared = {entry["pattern"]: entry for entry in register.get("excluded_outputs", [])}
    findings = []
    for row in rows:
        tests = [reached[test] for test in row.get("tests", []) if test in reached]
        if not any(compares(nodes, aliases) for nodes, aliases in tests):
            findings.append(Finding("G14", register_name, "<routes>", f"route {row['name']} not compared", 1,
                                    f"{row['name']}: no test of the row compares the routes through equivalence"))
        for nodes, aliases in tests:
            patterns, readable = excluded_outputs(nodes, aliases)
            if not readable:
                findings.append(Finding("G14", register_name, "<routes>", f"route {row['name']} exclusion unreadable", 1,
                                        f"{row['name']}: a Volatile(files=...) pattern is computed; give it literally"))
            for pattern in sorted(patterns):
                if not str(declared.get(pattern, {}).get("why", "")).strip():
                    findings.append(Finding("G14", register_name, "<routes>", f"route {row['name']} excludes {pattern}", 1,
                                            f"{row['name']}: leaves {pattern!r} out of the comparison without an "
                                            "[[excluded_outputs]] row and its why"))
    return findings
