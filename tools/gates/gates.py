#!/usr/bin/env python3
"""Run the MorphoBricks-Spec ADR 0014 gates (S7, G1-G10) on a brick.

Shared by every brick (ADR 0014 S9): vendored byte for byte into each brick's ``tools/gates/`` by
the Spec's ``tools/vendor_gates.py``. Never edit a brick's copy; fix the Spec and re-pin.

Usage, from the brick's root::

    python tools/gates/gates.py                             # every gate against the baseline
    python tools/gates/gates.py --check-against origin/main # also G2: no baseline entry new or grown
    python tools/gates/gates.py --test-report report.xml    # also G1: the gate tests ran and passed
    python tools/gates/gates.py --lower-baseline            # lower entries to the code; never add one
    python tools/gates/gates.py --write-baseline --reason "owner decision of ..."  # regeneration

What the brick keeps (everything else is this shared tool):

- ``tools/gates_register.toml``: the register (G3) and the gates' configuration; see
  ``tools/gates/README.md`` for its format;
- ``tools/gates_baseline.json``: the known exceptions, each with its file, function, size and a
  one-line reason (G2), shrink only;
- ``[tool.morphobricks.code-rules.layers]`` in ``pyproject.toml``: each module's layer (G8);
- the route-equivalence tests the register names (S6, G10).

G1: every gate runs; a gate that cannot run (a missing file, an unreadable register, a source that
does not parse, a threshold weaker than the ADR's, an unknown base branch) fails, it never skips.
Exit codes: 0 no problem, 1 a problem, 2 usage error.

Standard library only, Python 3.11 or newer.
"""

from __future__ import annotations

import argparse
import ast
import fnmatch
import json
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ElementTree
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # ``python -I`` does not add the script's folder

import notebooks  # noqa: E402
import scan  # noqa: E402
from scan import Finding, Limits, Unit  # noqa: E402

DEFAULT_REGISTER = "tools/gates_register.toml"
DEFAULT_BASELINE = "tools/gates_baseline.json"
BASELINE_SCHEMA = 1
EDGE_CASES = {"constant": ("constant",), "missing": ("nan", "missing"), "tied": ("tie", "tied", "degenerate")}
"""G7: the words a test of a fast variant names its edge cases with (S2: constant, missing, tied)."""


class GateError(Exception):
    """A gate cannot run (G1: it fails, it never skips)."""


@dataclass
class Brick:
    """A brick as the gates see it: its root, register, configuration and parsed sources."""

    root: Path
    register_name: str
    register: dict
    package: str
    baseline: Path
    other_baselines: list[str]
    limits: Limits
    units: list[Unit] = field(default_factory=list)
    cells: list[Unit] = field(default_factory=list)
    tests: list[Unit] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)

    def relative(self, path: Path) -> str:
        """Return ``path`` relative to the brick's root, in POSIX form."""
        return path.relative_to(self.root).as_posix()


# --- reading the brick -------------------------------------------------------------------


def load(root: Path, register_path: str = DEFAULT_REGISTER) -> Brick:
    """Read the brick's register and sources; raise :class:`GateError` when that is impossible."""
    path = root / register_path
    if not path.is_file():
        raise GateError(f"G1: no register at {register_path}; the gates cannot run, so they fail")
    try:
        register = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise GateError(f"G1: {register_path} is not valid TOML: {error}") from error
    config = register.get("brick", {})
    if "package" not in config:
        raise GateError(f"G1: {register_path} has no [brick] package")
    limits = Limits(**register.get("limits", {}))
    weaker = limits.weaker_than_adr()
    if weaker:
        raise GateError("G1: a brick may tighten a gate, never loosen it: " + "; ".join(weaker))
    brick = Brick(root, register_path, register, config["package"], root / config.get("baseline", DEFAULT_BASELINE),
                  list(config.get("other_baselines", [])), limits)
    source = root / config.get("source", "src") / brick.package
    if not source.is_dir():
        raise GateError(f"G1: the package folder {brick.relative(source)} does not exist")
    for file in sorted(source.rglob("*.py")):
        parts = file.relative_to(source.parent).with_suffix("").parts
        is_package = parts[-1] == "__init__"
        module = ".".join(parts[:-1] if is_package else parts)
        _parse(brick, brick.units, brick.relative(file), file.read_text(encoding="utf-8"), module, is_package)
    for pattern in config.get("notebooks", ["notebooks/**/*.ipynb"]):
        for notebook in sorted(root.glob(pattern)):
            if ".ipynb_checkpoints" not in notebook.parts:
                _read_notebook(brick, notebook)
    for pattern in config.get("tests", ["tests/**/test_*.py"]):
        for test in sorted(root.glob(pattern)):
            _parse(brick, brick.tests, brick.relative(test), test.read_text(encoding="utf-8"))
    return brick


def _parse(brick: Brick, into: list[Unit], name: str, text: str, module: str | None = None,
           is_package: bool = False) -> None:
    """Parse one source into ``into``; a source that does not parse is a problem (G1)."""
    try:
        into.append(Unit(name, text, module, is_package))
    except SyntaxError as error:
        brick.problems.append(f"G1: {name} does not parse ({error.msg}, line {error.lineno}); the gates cannot read it")


def _cell_title(source: str, index: int) -> str:
    """Return a cell's ``# @title`` (its stable name), else its position among the code cells."""
    for line in source.splitlines():
        if line.strip().startswith("# @title"):
            return line.strip().removeprefix("# @title").strip()
    return f"code cell {index}"


def _read_notebook(brick: Brick, path: Path) -> None:
    """Add every code cell, named ``<notebook>#<title>``; IPython magics and shell lines are blanked."""
    try:
        cells = [cell for cell in json.loads(path.read_text(encoding="utf-8"))["cells"] if cell["cell_type"] == "code"]
    except (json.JSONDecodeError, KeyError) as error:
        brick.problems.append(f"G1: {brick.relative(path)} is not a readable notebook ({error})")
        return
    for index, cell in enumerate(cells):
        source = "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]
        code = "\n".join("" if line.lstrip().startswith(("%", "!")) else line for line in source.splitlines())
        _parse(brick, brick.cells, f"{brick.relative(path)}#{_cell_title(source, index)}", code + "\n")


def layers(brick: Brick) -> dict[str, str]:
    """Return each module's layer: ``pyproject.toml``'s, with the register's wrappers and the root as API."""
    pyproject = brick.root / "pyproject.toml"
    if not pyproject.is_file():
        raise GateError("G1: no pyproject.toml; G8 cannot read the layers")
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    declared = dict(data.get("tool", {}).get("morphobricks", {}).get("code-rules", {}).get("layers", {}))
    if not declared:
        raise GateError("G1: pyproject.toml declares no [tool.morphobricks.code-rules.layers]; G8 cannot run")
    declared = {(name if name.startswith(brick.package) else f"{brick.package}.{name}"): layer
                for name, layer in declared.items()}
    wrappers = brick.register.get("wrappers", {})
    wrapper_layers = set(wrappers.get("layers", []))
    for module, layer in list(declared.items()):
        if layer in wrapper_layers:
            declared[module] = "wrapper"
    for module in wrappers.get("modules", []):
        declared[module] = "wrapper"
    declared[brick.package] = "api"
    return declared


# --- G3: the register --------------------------------------------------------------------


def _defined(units: Sequence[Unit], module: str, name: str) -> ast.AST | None:
    """Return the top-level definition or assignment of ``name`` in ``module``, else None."""
    for unit in units:
        if unit.module != module:
            continue
        for node in unit.tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == name:
                return node
            targets = node.targets if isinstance(node, ast.Assign) else [getattr(node, "target", None)]
            if isinstance(node, (ast.Assign, ast.AnnAssign)) and any(
                    isinstance(t, ast.Name) and t.id == name for t in targets):
                return node
    return None


def register_problems(brick: Brick) -> list[str]:
    """G3: return the register's entries their home module does not define (or not with the value).

    An entry whose home is outside the package (``scipy``, ``torch``, another brick) is a reference
    the brick calls or tests against, and is not checked here. These problems are never baselined.
    """
    problems = []
    modules = {unit.module for unit in brick.units}
    for entry in brick.register.get("math", []):
        for item in [entry, *entry.get("fast_variants", [])]:
            if item["home"].split(".")[0] != brick.package:
                continue
            if _defined(brick.units, item["home"], item["name"]) is None:
                problems.append(f"G3 register: {item['home']} defines no {item['name']}")
    for constant in brick.register.get("constants", []):
        node = _defined(brick.units, constant["home"], constant["name"])
        value = getattr(node, "value", None)
        if node is None or scan.literal_value(value) != float(constant["value"]):
            problems.append(f"G3 register: {constant['home']} does not assign {constant['name']} = {constant['value']}")
        if constant.get("scan_value", True) is False and not str(constant.get("why", "")).strip():
            problems.append(f"G3 register: {constant['name']} turns its literal scan off without a 'why'")
    for module in brick.register.get("primitives", {}).get("homes", {}):
        if module not in modules:
            problems.append(f"G3 register: the primitives' home {module} is not a module of the package")
    for module in brick.register.get("wrappers", {}).get("modules", []):
        if module not in modules:
            problems.append(f"G3 register: the wrapper {module} is not a module of the package")
    return problems


# --- G7: fast variants -------------------------------------------------------------------


def _test_functions(tests: Sequence[Unit]) -> dict[str, ast.FunctionDef | ast.AsyncFunctionDef]:
    """Return every test function, keyed ``<file>::<name>`` (methods of test classes as ``<Class>::<name>``)."""
    found = {}
    for unit in tests:
        for node in unit.tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
                found[f"{unit.name}::{node.name}"] = node
            elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
                for inner in node.body:
                    if isinstance(inner, (ast.FunctionDef, ast.AsyncFunctionDef)) and inner.name.startswith("test"):
                        found[f"{unit.name}::{node.name}::{inner.name}"] = inner
    return found


def _names(node: ast.AST) -> set[str]:
    """Return every identifier and attribute name used in ``node``."""
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)} | {
        n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)}


def variant_tests(brick: Brick) -> list[tuple[dict, dict, dict[str, ast.AST]]]:
    """Return ``(canonical entry, fast variant, {test key: test})``: the tests that call both (G7)."""
    functions = _test_functions(brick.tests)
    return [(entry, variant, {key: node for key, node in functions.items()
                              if {entry["name"], variant["name"]} <= _names(node)})
            for entry in brick.register.get("math", []) for variant in entry.get("fast_variants", [])]


def _shared_check(test: ast.AST) -> bool:
    """Return whether a test calls the shared ``check_fast_variant`` on every S2 case (no ``cases=``)."""
    return any(isinstance(node, ast.Call) and scan.dotted(node.func, {}).rsplit(".", 1)[-1] == "check_fast_variant"
               and not any(keyword.arg == "cases" for keyword in node.keywords) for node in ast.walk(test))


def fast_variant_findings(brick: Brick) -> list[Finding]:
    """G7: return each fast variant without a test that calls it and its canonical function on every edge case.

    A test covers the edge cases when it names them (constant, missing or NaN, tied), or when it
    calls the shared ``fast_variants.check_fast_variant`` without narrowing its ``cases``.
    """
    findings = []
    for entry, variant, tests in variant_tests(brick):
        text = " ".join(ast.unparse(node).lower() for node in tests.values())
        missing = [case for case, words in EDGE_CASES.items() if not any(word in text for word in words)]
        if any(_shared_check(node) for node in tests.values()):
            missing = []
        if not tests:
            missing = ["random data", *EDGE_CASES]
        if missing:
            what = f"{variant['home']}.{variant['name']} ~ {entry['home']}.{entry['name']}"
            findings.append(Finding("G7", brick.register_name, "<fast variants>", what, len(missing),
                                    f"{what}: no equivalence test on {missing}"))
    return findings


# --- G10: routes -------------------------------------------------------------------------


def documented_routes(brick: Brick) -> set[str]:
    """Return the routes the brick ships: its console scripts, entry points and notebooks."""
    data = tomllib.loads((brick.root / "pyproject.toml").read_text(encoding="utf-8")).get("project", {})
    routes = {f"script:{name}" for name in data.get("scripts", {})}
    for group, entries in data.get("entry-points", {}).items():
        routes |= {f"entry-point:{group}:{name}" for name in entries}
    return routes | {f"notebook:{cell.name.split('#')[0]}" for cell in brick.cells}


def _names_with_helpers(test: ast.AST, tests: Sequence[Unit], file: str) -> set[str]:
    """Return the names a test uses, with those of the module-level helpers of its file it calls."""
    names = _names(test)
    helpers = {node.name: node for unit in tests if unit.name == file for node in unit.tree.body
               if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for name in list(names):
        if name in helpers and not name.startswith("test"):
            names |= _names(helpers[name])
    return names


def route_findings(brick: Brick) -> list[Finding]:
    """G10: return each shipped route without its row, each row without a test, each refusal untested."""
    functions = _test_functions(brick.tests)
    rows = {route["name"]: route for route in brick.register.get("routes", [])}
    where = brick.register_name
    findings = [Finding("G10", where, "<routes>", f"route {name} not registered", 1,
                        f"{name}: a shipped route the register omits (add its row and its test)")
                for name in sorted(documented_routes(brick) - {r.get("ships", r["name"]) for r in rows.values()})]
    for name, route in sorted(rows.items()):
        unknown = [test for test in route.get("tests", []) if test not in functions]
        if unknown:
            brick.problems.append(f"G10 register: route {name} names tests that do not exist: {unknown}")
        if not [test for test in route.get("tests", []) if test in functions]:
            findings.append(Finding("G10", where, "<routes>", f"route {name} untested", 1,
                                    f"{name}: no route-equivalence test"))
    callables = brick.register.get("route_callables", {})
    for refusal in brick.register.get("refusals", []):
        reached: set[str] = set()
        for test in refusal.get("tests", []):
            if test not in functions:
                brick.problems.append(f"G10 register: refusal {refusal['code']} names a test that does not exist: {test}")
                continue
            names = _names_with_helpers(functions[test], brick.tests, test.split("::")[0])
            reached |= {route for route, name in callables.items() if name in names}
        missing = sorted(set(refusal["applies_to"]) - reached)
        if missing:
            what = f"refusal {refusal['code']} {refusal.get('rule', '')}".rstrip()
            findings.append(Finding("G10", where, "<refusals>", what, len(missing),
                                    f"{what}: no test refuses it on {missing}"))
    return findings


def gate_tests(brick: Brick) -> set[str]:
    """Return every test the gates rely on (routes, refusals, fast variants): G1 requires each to pass."""
    named = {test for route in brick.register.get("routes", []) for test in route.get("tests", [])}
    named |= {test for refusal in brick.register.get("refusals", []) for test in refusal.get("tests", [])}
    named |= {key for _, _, tests in variant_tests(brick) for key in tests}
    return named


def test_report_problems(brick: Brick, report: Path) -> list[str]:
    """G1: return each test the register names that did not run and pass in a JUnit XML report.

    ``pytest --junitxml=report.xml`` writes one; a skipped, failed or missing test fails the gate.
    """
    if not report.is_file():
        return [f"G1: no test report at {report}; the gates cannot prove the route tests ran"]
    outcomes: dict[str, str] = {}
    for case in ElementTree.parse(report).getroot().iter("testcase"):
        parts = case.get("classname", "").split(".")
        name = case.get("name", "").split("[")[0]
        for split in range(len(parts), 0, -1):  # ``tests.test_x.TestClass`` -> ``tests/test_x.py::TestClass``
            file = "/".join(parts[:split]) + ".py"
            if (brick.root / file).is_file():
                key = "::".join([file, *parts[split:], name])
                break
        else:
            continue
        status = "passed"
        for child in case:
            if child.tag in {"skipped", "failure", "error"}:
                status = child.tag
        if outcomes.get(key, "passed") == "passed":
            outcomes[key] = status
    return [f"G1: the gate test {test} {outcomes.get(test, 'did not run')}"
            for test in sorted(gate_tests(brick)) if outcomes.get(test) != "passed"]


# --- all gates ---------------------------------------------------------------------------


def _commands(brick: Brick) -> list[tuple[Unit, str]]:
    """Return ``(module, function)`` of every CLI command the register names (``fnmatch`` patterns)."""
    patterns = brick.register.get("wrappers", {}).get("commands", [])
    found = []
    for unit in brick.units:
        for node in unit.tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and any(
                    fnmatch.fnmatchcase(f"{unit.module}.{node.name}", pattern) for pattern in patterns):
                found.append((unit, node.name))
    for pattern in patterns:
        if not any(fnmatch.fnmatchcase(f"{unit.module}.{name}", pattern) for unit, name in found):
            brick.problems.append(f"G9 register: the command pattern {pattern!r} matches no function")
    return found


def all_findings(brick: Brick) -> tuple[list[Finding], list[str]]:
    """Return every gate's findings and the problems that are never baselined (G1, G3, register errors)."""
    register, limits = brick.register, brick.limits
    primitives, wrappers = register.get("primitives", {}), register.get("wrappers", {})
    layer_of = layers(brick)
    findings: list[Finding] = []
    for unit in brick.units:
        findings += scan.primitive_calls(unit, primitives.get("extra", []), primitives.get("homes", {}))
        findings += scan.constant_uses(unit, register.get("constants", []))
        findings += scan.layer_imports(unit, layer_of, brick.package)
    findings += scan.body_clones(brick.units, limits)
    findings += scan.token_clones([*brick.units, *brick.cells], limits)
    allowed_imports = [brick.package, *wrappers.get("display_imports", [])]
    for cell in brick.cells:
        findings += scan.thin_cell(cell, allowed_imports, wrappers.get("display_calls", []), brick.package, limits)
    commands = _commands(brick)
    for unit, command in commands:
        findings += scan.thin_command(unit, command, wrappers.get("forbidden_imports", []), limits)
    for unit in {id(unit): unit for unit, _ in commands}.values():
        findings += scan.forbidden_imports(unit, wrappers.get("forbidden_imports", []))
    findings += fast_variant_findings(brick) + route_findings(brick)
    notebook_problems = notebooks.plan(brick.root, register)[1]  # G9: every notebook run or excluded with a why
    return merged(findings), [*brick.problems, *register_problems(brick), *notebook_problems]


def merged(findings: Iterable[Finding]) -> list[Finding]:
    """Return one finding per key, the largest size kept (two scans may report one place)."""
    current: dict[str, Finding] = {}
    for finding in findings:
        known = current.get(finding.key)
        if known is None or finding.size > known.size:
            current[finding.key] = finding
    return sorted(current.values(), key=lambda finding: finding.key)


# --- G2: the baseline --------------------------------------------------------------------


def read_baseline(path: Path) -> dict[str, dict]:
    """Return a baseline's entries; a missing or malformed baseline fails (G1)."""
    if not path.is_file():
        raise GateError(f"G1: no baseline at {path.name}; an empty one is {{\"schema\": 1, \"entries\": {{}}}}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != BASELINE_SCHEMA or not isinstance(data.get("entries"), dict):
        raise GateError(f"G1: {path.name} is not a schema-{BASELINE_SCHEMA} gates baseline")
    return data["entries"]


def compare(findings: Iterable[Finding], baseline: Mapping[str, Mapping]) -> list[str]:
    """Return what breaks the baseline: new or grown findings, entries that can shrink, entries without a reason."""
    current = {finding.key: finding for finding in findings}
    problems = [f"G2 {key}: the baseline entry has no one-line reason" for key, entry in sorted(baseline.items())
                if not str(entry.get("reason", "")).strip()]
    for key, finding in current.items():
        allowed = int(baseline.get(key, {}).get("size", 0))
        if finding.size > allowed:
            problems.append(f"{finding.detail}" + (f" (baseline {allowed})" if allowed else " (new)"))
    for key, entry in sorted(baseline.items()):
        size = current[key].size if key in current else 0
        if size < int(entry["size"]):
            problems.append(f"G2 {key}: fixed or smaller ({size} < {entry['size']}); lower it with --lower-baseline")
    return problems


def _at(root: Path, ref: str, path: str) -> str | None:
    """Return ``path`` as it is at ``ref`` (None when absent there); fail when ``ref`` is unknown (G1)."""
    exists = subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"], cwd=root,
                            capture_output=True, text=True, check=False)
    if exists.returncode != 0:
        raise GateError(f"G2: the base {ref!r} is not available here (fetch it); the gate cannot run, so it fails")
    shown = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=root, capture_output=True, text=True, check=False)
    return shown.stdout if shown.returncode == 0 else None


def _sizes(text: str) -> dict[str, int]:
    """Return a baseline's sizes by key: this tool's entries, or any nested mapping of counts."""
    data = json.loads(text)
    if isinstance(data, dict) and data.get("schema") == BASELINE_SCHEMA and "entries" in data:
        return {key: int(entry["size"]) for key, entry in data["entries"].items()}
    flat: dict[str, int] = {}

    def walk(value: object, prefix: str) -> None:
        if isinstance(value, dict):
            for key, inner in value.items():
                walk(inner, f"{prefix} {key}".strip())
        elif isinstance(value, list):
            flat[prefix] = len(value)
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            flat[prefix] = int(value)

    walk(data, "")
    return flat


def grown_against(brick: Brick, ref: str) -> tuple[list[str], list[str]]:
    """G2: return ``(problems, notes)``: the entries of every baseline that are new or larger than on ``ref``."""
    problems, notes = [], []
    for path in [brick.relative(brick.baseline), *brick.other_baselines]:
        if not (brick.root / path).is_file():
            problems.append(f"G1: the baseline {path} the register names does not exist")
            continue
        before = _at(brick.root, ref, path)
        if before is None:
            notes.append(f"G2: {path} does not exist at {ref}; this change introduces it")
            continue
        old, new = _sizes(before), _sizes((brick.root / path).read_text(encoding="utf-8"))
        problems += [f"G2 {path}: {key} is new or grew ({old.get(key, 0)} -> {size}); raising a baseline needs "
                     "the owner's recorded decision, quoted in the commit" for key, size in sorted(new.items())
                     if size > old.get(key, 0)]
    return problems, notes


def _write(path: Path, entries: Mapping[str, Mapping]) -> None:
    """Write a baseline (sorted, one stable layout, so diffs show only what changed)."""
    text = json.dumps({"schema": BASELINE_SCHEMA, "entries": dict(sorted(entries.items()))}, indent=1,
                      ensure_ascii=False, sort_keys=True)
    path.write_text(text + "\n", encoding="utf-8")


def lower_baseline(brick: Brick, findings: Iterable[Finding]) -> int:
    """Lower each entry to the current size and drop the fixed ones; never add or raise one. Return the drop."""
    baseline = read_baseline(brick.baseline)
    current = {finding.key: finding.size for finding in findings}
    lowered = {key: {**entry, "size": min(int(entry["size"]), current[key])}
               for key, entry in baseline.items() if key in current}
    _write(brick.baseline, lowered)
    return sum(int(e["size"]) for e in baseline.values()) - sum(int(e["size"]) for e in lowered.values())


def write_baseline(brick: Brick, findings: Iterable[Finding], reason: str) -> int:
    """Regenerate the baseline from the findings, keeping each known entry's reason. Return its entries.

    This is the explicit regeneration of ADR 0014 G2: the first baseline of a brick (its audit), or a
    raise the owner decided. ``--check-against`` still refuses every new or grown entry, so the
    owner's decision must be quoted in the commit.
    """
    known = read_baseline(brick.baseline) if brick.baseline.is_file() else {}
    entries = {finding.key: {"gate": finding.gate, "file": finding.file, "function": finding.function,
                             "what": finding.what, "size": finding.size,
                             "reason": str(known.get(finding.key, {}).get("reason") or reason)}
               for finding in findings}
    _write(brick.baseline, entries)
    return len(entries)


# --- command line ------------------------------------------------------------------------


def run(argv: Sequence[str]) -> int:
    """Run the gates and return the exit code."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2],
                        help="the brick's root (default: two folders above this file)")
    parser.add_argument("--register", default=DEFAULT_REGISTER, help=f"default {DEFAULT_REGISTER}")
    parser.add_argument("--check-against", metavar="REF", help="G2: refuse baseline entries new or grown since REF")
    parser.add_argument("--test-report", type=Path, metavar="XML",
                        help="G1: a JUnit XML report in which every gate test must have passed")
    parser.add_argument("--lower-baseline", action="store_true", help="lower the baseline to the code; never add")
    parser.add_argument("--write-baseline", action="store_true", help="regenerate the baseline (needs --reason)")
    parser.add_argument("--reason", help="the reason recorded for new entries of --write-baseline")
    parser.add_argument("--list", action="store_true", help="print every finding, baselined or not")
    args = parser.parse_args(argv)
    if args.write_baseline and not (args.reason or "").strip():
        parser.error("--write-baseline needs --reason (the audit or the owner's decision it records)")
    try:
        brick = load(args.root.resolve(), args.register)
        findings, problems = all_findings(brick)
        if args.list:
            for finding in findings:
                print(f"{finding.key} [{finding.size}]")
        if args.write_baseline:
            print(f"Baseline written: {brick.relative(brick.baseline)} "
                  f"({write_baseline(brick, findings, args.reason)} entries)")
            return 0
        if args.lower_baseline:
            print(f"Baseline lowered by {lower_baseline(brick, findings)}: {brick.relative(brick.baseline)}")
            return 0
        problems += compare(findings, read_baseline(brick.baseline))
        notes: list[str] = []
        if args.check_against:
            grown, notes = grown_against(brick, args.check_against)
            problems += grown
        if args.test_report:
            problems += test_report_problems(brick, args.test_report)
    except GateError as error:
        print(error)
        print("ADR 0014 gates: FAILED (a gate could not run)")
        return 1
    for line in [*notes, *problems]:
        print(line)
    print(f"ADR 0014 gates: {len(findings)} findings, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
