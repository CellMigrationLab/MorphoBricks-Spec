#!/usr/bin/env python3
"""Vendor the shared changelog tool, or the text scan, into a brick, with its own pin.

Usage::

    python tools/vendor_changelog.py --into <brick root> [--commit <sha>]
    python tools/vendor_changelog.py --into <brick root> --check
    python tools/vendor_changelog.py --tool text_outside_bank --into <brick root> [--check]

It copies ``tools/changelog.py`` from the git objects of a Spec commit (default ``HEAD``), never
from the working tree, to the brick's ``tools/changelog.py``, written in binary mode, and writes
``tools/changelog.PIN``: the Spec repository, the full commit SHA and the git blob ID of the
file. The pin is independent of the fixtures pin (``PIN.toml``), the settings pin
(``_brick_settings.PIN``) and the gates pin (``tools/gates.PIN``): re-vendoring one never forces
another to move. The brick's own part is configuration, in ``pyproject.toml``
``[tool.morphobricks.changelog]`` (``docs/vendoring.md``, "The changelog tool").
``--tool text_outside_bank`` does the same for ``tools/text_outside_bank.py`` (same page, "The text
scan"), with a pin of its own.

``--check`` changes nothing: it compares the copy with its PIN and the PIN with the Spec at the
pinned commit, names each difference and exits 1 on any. Exit codes: 0 success, 1 differs,
2 usage or environment error. Standard library only.
"""

from __future__ import annotations

import argparse
import sys
from functools import partial
from pathlib import Path

from vendor import SPEC_REPOSITORY, VendorError
from vendor_settings import check_file, vendor_file

TOOLS = {
    "changelog": ("changelog tool", ""),
    "text_outside_bank": ("text scan", " --tool text_outside_bank"),
}
"""Each tool's file name in ``tools/``: how its PIN calls it, and the argument that vendors it."""


def destination(root: Path, tool: str = "changelog") -> tuple[Path, Path]:
    """Return the vendored tool's path and its PIN's path in a brick."""
    folder = root / "tools"
    return folder / f"{tool}.py", folder / f"{tool}.PIN"


def render_pin(tool: str, commit: str, blob: str) -> str:
    """Return the text of the PIN file of ``tool``."""
    label, argument = TOOLS[tool]
    return (
        f"# The vendored {label}: do not edit; regenerate with "
        f"MorphoBricks-Spec tools/vendor_changelog.py{argument}.\n"
        f'repository = "{SPEC_REPOSITORY}"\n'
        f'commit = "{commit}"\n'
        f'source = "tools/{tool}.py"\n'
        f'blob = "{blob}"\n'
    )


def vendor(spec: Path, root: Path, commit: str, tool: str = "changelog") -> tuple[Path, str]:
    """Write the tool and its PIN into ``root``; return the tool's path and the blob ID."""
    module, pin = destination(root, tool)
    if not module.parent.is_dir():
        raise VendorError(f"{module.parent} is not the tools folder of a brick")
    render = partial(render_pin, tool)
    return module, vendor_file(spec, commit, f"tools/{tool}.py", module, pin, render)


def check(spec: Path, root: Path, tool: str = "changelog") -> list[str]:
    """Return every difference between the brick's copy, its PIN and the Spec."""
    render = partial(render_pin, tool)
    return check_file(spec, f"tools/{tool}.py", *destination(root, tool), render)


def main(argv: list[str] | None = None) -> int:
    """Run the command line; return the exit code."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--into", required=True, type=Path, help="the brick repository root")
    parser.add_argument("--tool", default="changelog", choices=TOOLS, help="default: changelog")
    parser.add_argument("--commit", default="HEAD", help="the Spec commit (default HEAD)")
    parser.add_argument("--check", action="store_true", help="compare only; change nothing")
    args = parser.parse_args(argv)
    spec = Path(__file__).resolve().parent.parent
    try:
        if args.check:
            problems = check(spec, args.into, args.tool)
            for problem in problems:
                print(problem)
            return 1 if problems else 0
        module, blob = vendor(spec, args.into, args.commit, args.tool)
        print(f"wrote {module} (blob {blob})")
        return 0
    except VendorError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
