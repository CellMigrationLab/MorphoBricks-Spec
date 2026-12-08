"""Draft D1/D2 entry content checks, offline and limited to explicit Markdown conventions."""

from __future__ import annotations

import ast
import json
import re
import tomllib
from pathlib import Path
from urllib.parse import unquote

BRICKS = frozenset({
    "morphobricks-preprocessing", "morphobricks-normalization", "cellpatcher",
    "morphoobjects", "morphorelate", "fiberfeatures", "morphoembed",
    "morphofeature", "morphocoverage",
})
SHELL = frozenset({"bash", "sh", "shell", "console", "zsh", "shell-session", "powershell", "cmd"})
INSTALL = re.compile(
    r"python -m pip install ([\"'])([A-Za-z0-9_.-]+)(?:\[[A-Za-z0-9_,.-]+\])?"
    r" @ git\+https://github\.com/CellMigrationLab/([A-Za-z0-9_.-]+)\.git"
    r"@v[0-9]+\.[0-9]+\.[0-9]+\1"
)
NOTEBOOK = re.compile(r"(?<![!\\])\[[^\]\n]+\]\((\.\./notebooks/[^\s()<>]+\.ipynb)\)")
NO_NOTEBOOK = "No user-facing notebook is available."
Block = tuple[str, str, list[str]]
Problem = tuple[str, str, str, int]


def name(value: str) -> str:
    """Normalize a distribution/repository name without executing package code."""
    return re.sub(r"[-_.]+", "-", value).lower()


def project_name(root: Path) -> str | None:
    """Read the static project name; support CellPatcher's legacy literal setup.py name."""
    try:
        pyproject = root / "pyproject.toml"
        data = tomllib.loads(pyproject.read_text(encoding="utf-8")) if pyproject.is_file() else {}
        value = data.get("project", {}).get("name")
        if isinstance(value, str):
            return name(value)
        tree = ast.parse((root / "setup.py").read_text(encoding="utf-8"))
        values = {name(kw.value.value) for node in ast.walk(tree) if isinstance(node, ast.Call)
                  and ((isinstance(node.func, ast.Name) and node.func.id == "setup")
                       or (isinstance(node.func, ast.Attribute) and node.func.attr == "setup"))
                  for kw in node.keywords if kw.arg == "name" and isinstance(kw.value, ast.Constant)
                  and isinstance(kw.value.value, str)}
        return next(iter(values)) if len(values) == 1 else None
    except (OSError, ValueError, SyntaxError):
        return None


def installed_brick(line: str) -> str | None:
    """Accept only the canonical single-line release-tag install for a known brick."""
    match = INSTALL.fullmatch(line.strip())
    if match is None:
        return None
    package, repo = name(match[2]), name(match[3])
    return package if package == repo and package in BRICKS else None


def python_example(block: Block) -> bool:
    """Check syntax and presence of an actual statement, not execution or scientific validity."""
    if block[0] != "Your first analysis" or block[1] != "python":
        return False
    try:
        tree = ast.parse("\n".join(block[2]))
    except (SyntaxError, ValueError):
        return False
    return any(isinstance(node, ast.Call) for node in ast.walk(tree))


def notebook_exists(root: Path, link: str) -> bool:
    """A guide link must resolve to a non-empty local notebook containing a code cell."""
    try:
        target = unquote(link, errors="strict")
        if any(c in target for c in (":", "?", "#", "\\", "\x00")):
            return False
        path = (root / "docs" / target).resolve()
        if not path.is_relative_to((root / "notebooks").resolve()) or not path.is_relative_to(root):
            return False
        data = json.loads(path.read_text(encoding="utf-8"))
        return isinstance(data, dict) and any(isinstance(c, dict) and c.get("cell_type") == "code"
                                             for c in data.get("cells", []))
    except (OSError, ValueError, RuntimeError, TypeError):
        return False


def declared_notebooks(root: Path) -> set[str]:
    """Return the declared notebook routes; do not infer a user route from arbitrary test notebooks."""
    register = root / "tools/gates_register.toml"
    if not register.exists():
        return set()
    data = tomllib.loads(register.read_text(encoding="utf-8"))
    routes = data.get("routes", [])
    if not isinstance(routes, list) or not all(isinstance(row, dict) for row in routes):
        raise ValueError("routes must be a list of tables")
    return {str(row["ships"]).removeprefix("notebook:") for row in routes
            if str(row.get("ships", "")).startswith("notebook:")}


def content_findings(root: Path, file: str, blocks: list[Block], prose: list[str]) -> list[Problem]:
    """Check canonical installs, Python-first examples and notebook discovery."""
    problems: list[Problem] = []
    installs: set[str] = set()
    bad_shell: dict[str, int] = {}
    for section, language, lines in blocks:
        if language not in SHELL:
            continue
        for line in lines:
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            package = installed_brick(line)
            if package is None:
                bad_shell[section] = bad_shell.get(section, 0) + 1
            elif section == "Installation":
                installs.add(package)
    for section, count in sorted(bad_shell.items()):
        problems.append((section, "shell-example", f"{count} noncanonical shell line(s): keep only tagged brick pip installs; move CLI and development commands to advanced documentation.", count))
    if file != "docs/usage.md":
        return problems
    project = project_name(root)
    if project not in BRICKS or project not in installs:
        problems.append(("Installation", "tagged-install", "Include the current brick's tagged GitHub pip install in a shell fence; package identity must match static packaging metadata.", 1))
    if not any(python_example(block) for block in blocks):
        problems.append(("Your first analysis", "python-example", "Include a non-empty, syntactically valid python fenced example; CLI examples belong in advanced documentation.", 1))
    links = [match[1] for line in prose for match in NOTEBOOK.finditer(line)]
    absent = any(line.strip() == NO_NOTEBOOK for line in prose)
    try:
        declared = declared_notebooks(root)
    except (OSError, ValueError, TypeError) as exc:
        problems.append(("Your first analysis", "notebook-register", f"Cannot inspect existing notebook routes: {exc}", 1))
        declared = {"<unreadable register>"}
    # When routes are declared, the link must name one of them, not any notebook with a code cell.
    linked = any(notebook_exists(root, link) and (not declared or unquote(link).removeprefix("../") in declared)
                 for link in links)
    if (not linked and (not absent or declared)) or (linked and absent):
        problems.append(("Your first analysis", "notebook-link", "Link directly to a local user notebook, or state 'No user-facing notebook is available.' only when no notebook route is declared.", 1))
    return problems
