#!/usr/bin/env python3
"""Execute every notebook of a brick, top to bottom, in a fresh kernel (MorphoBricks-Spec ADR 0014 G9).

Shared by every brick (ADR 0014 S9), vendored with the gates. G9 requires every notebook to be
executed in CI; this is the one runner, as a command and as a library for a brick's own tests.

Usage, from the brick's root::

    python tools/gates/notebooks.py                 # every notebook the register's [brick] globs find
    python tools/gates/notebooks.py --only notebooks/01_single_image.ipynb

A notebook fails on any error output, on a timeout, or when a replacement the register declares
no longer matches its source (a speed-up that silently stopped applying is a failure). A notebook
the brick ships but does not run is listed under ``[[notebooks.excluded]]`` with a ``why``;
anything else not run fails (G1). The notebook file is never changed: a copy runs, in a
temporary working folder unless ``cwd`` is given.

The register's ``[notebooks]`` table (``tools/gates_register.toml``)::

    [notebooks]
    timeout = 600                     # seconds per cell
    kernel = "python3"

    [[notebooks.run]]
    path = "notebooks/03_optimize_parameters.ipynb"
    replace = { "N_TRIALS = 25" = "N_TRIALS = 1" }   # each must match at least once
    inject = [{ after = "Settings", source = "DATA = 'tests/data'" }]  # after a cell title or index
    env = { MPLBACKEND = "Agg" }

    [[notebooks.excluded]]
    path = "notebooks/colab_gpu.ipynb"
    why = "needs a GPU; owner decision of ..."

Colab-only code stays behind ``if "google.colab" in sys.modules:`` in the notebook itself, so
the same file runs here. Requires ``nbclient``, ``nbformat`` and ``ipykernel``: without them the
runner fails, it does not skip (G1).
"""

from __future__ import annotations

import argparse
import copy
import os
import sys
import tempfile
import tomllib
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

DEFAULT_TIMEOUT = 600


class NotebookError(Exception):
    """A notebook could not be prepared or did not run cleanly."""


def _cell_title(source: str) -> str | None:
    """Return a cell's ``# @title``, else None."""
    for line in source.splitlines():
        if line.strip().startswith("# @title"):
            return line.strip().removeprefix("# @title").strip()
    return None


def prepare(notebook: Any, replace: Mapping[str, str] = {}, inject: Sequence[Mapping[str, Any]] = ()) -> Any:
    """Return a copy of a notebook with the replacements applied and the cells injected.

    Every replacement must match at least once, and every ``after`` must name a code cell (its
    ``# @title``, or its position among the code cells); otherwise :class:`NotebookError`.
    """
    import nbformat

    prepared = copy.deepcopy(notebook)
    code = [cell for cell in prepared.cells if cell.cell_type == "code"]
    for old, new in replace.items():
        hits = sum(cell.source.count(old) for cell in code)
        if not hits:
            raise NotebookError(f"the replacement {old!r} matches nothing: the notebook changed; update the register")
        for cell in code:
            cell.source = cell.source.replace(old, new)
    for item in inject:
        after = item["after"]
        matches = [cell for index, cell in enumerate(code)
                   if (isinstance(after, int) and index == after) or _cell_title(cell.source) == after]
        if len(matches) != 1:
            raise NotebookError(f"inject after {after!r}: {len(matches)} code cells match, not 1")
        added = nbformat.v4.new_code_cell(item["source"])
        added.metadata["tags"] = ["injected"]
        prepared.cells.insert(prepared.cells.index(matches[0]) + 1, added)
    return prepared


def run_notebook(path: Path, *, cwd: Path | None = None, replace: Mapping[str, str] = {},
                 inject: Sequence[Mapping[str, Any]] = (), env: Mapping[str, str] = {},
                 timeout: int = DEFAULT_TIMEOUT, kernel: str = "python3") -> Any:
    """Execute a copy of the notebook at ``path``; return it executed, or raise :class:`NotebookError`."""
    try:
        import nbclient
        import nbformat
    except ImportError as error:
        raise NotebookError(f"{error.name} is not installed; G9's notebook execution cannot run, so it fails") from error
    notebook = prepare(nbformat.read(path, as_version=4), replace, inject)
    saved = {key: os.environ.get(key) for key in env}
    os.environ.update(env)  # the kernel inherits the environment
    try:
        with tempfile.TemporaryDirectory(prefix="notebook_") as temporary:
            folder = Path(cwd) if cwd else Path(temporary)
            client = nbclient.NotebookClient(notebook, timeout=timeout, kernel_name=kernel,
                                             resources={"metadata": {"path": str(folder)}})
            try:
                client.execute()
            except nbclient.exceptions.CellExecutionError as error:
                raise NotebookError(f"{path}: a cell failed: {str(error).strip().splitlines()[-1]}") from error
            except nbclient.exceptions.CellTimeoutError as error:
                raise NotebookError(f"{path}: a cell ran longer than {timeout} s") from error
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    return notebook


def error_outputs(notebook: Any) -> list[str]:
    """Return the error outputs of an executed notebook (``ename: evalue``)."""
    return [f"{output.get('ename')}: {output.get('evalue')}" for cell in notebook.cells if cell.cell_type == "code"
            for output in cell.get("outputs", []) if output.get("output_type") == "error"]


def plan(root: Path, register: Mapping[str, Any]) -> tuple[list[tuple[Path, dict]], list[str]]:
    """Return ``(notebooks to run with their settings, problems)`` from the register (G9, G1)."""
    config, settings = register.get("brick", {}), register.get("notebooks", {})
    found = sorted({path.relative_to(root).as_posix() for pattern in config.get("notebooks", ["notebooks/**/*.ipynb"])
                    for path in root.glob(pattern) if ".ipynb_checkpoints" not in path.parts})
    runs = {item["path"]: item for item in settings.get("run", [])}
    excluded = {item["path"]: item for item in settings.get("excluded", [])}
    problems = [f"G9 register: [[notebooks.{kind}]] names {path}, which is not a notebook of the brick"
                for kind, table in (("run", runs), ("excluded", excluded)) for path in table if path not in found]
    problems += [f"G9 register: {path} is excluded from execution without a 'why'"
                 for path, item in excluded.items() if not str(item.get("why", "")).strip()]
    problems += [f"G9 register: {path} is both run and excluded" for path in set(runs) & set(excluded)]
    return [(root / path, runs.get(path, {})) for path in found if path not in excluded], problems


def main(argv: Sequence[str] | None = None) -> int:
    """Run the brick's notebooks; return the exit code."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--register", default="tools/gates_register.toml")
    parser.add_argument("--only", action="append", default=[], help="run only this notebook (repeatable)")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    path = root / args.register
    if not path.is_file():
        print(f"G1: no register at {args.register}; the notebooks cannot be run, so this fails")
        return 1
    register = tomllib.loads(path.read_text(encoding="utf-8"))
    settings = register.get("notebooks", {})
    notebooks, problems = plan(root, register)
    if args.only:
        notebooks = [(p, s) for p, s in notebooks if p.relative_to(root).as_posix() in args.only]
        problems += [f"--only {name}: not a notebook to run" for name in args.only
                     if name not in {p.relative_to(root).as_posix() for p, _ in notebooks}]
    for notebook, item in notebooks:
        name = notebook.relative_to(root).as_posix()
        try:
            run_notebook(notebook, cwd=root / item["cwd"] if "cwd" in item else None, replace=item.get("replace", {}),
                         inject=item.get("inject", []), env=item.get("env", {}),
                         timeout=int(item.get("timeout", settings.get("timeout", DEFAULT_TIMEOUT))),
                         kernel=settings.get("kernel", "python3"))
            print(f"ran {name}")
        except NotebookError as error:
            problems.append(f"G9 {name}: {error}")
    for problem in problems:
        print(problem)
    print(f"ADR 0014 G9 notebooks: {len(notebooks)} to run, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
