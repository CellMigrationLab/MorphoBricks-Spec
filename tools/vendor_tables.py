#!/usr/bin/env python3
"""Vendor the table module (ADR 0007 A15) into a brick, with its own pin.

Usage::

    python tools/vendor_tables.py --into <brick root> --package <pkg> [--commit <sha>]
    python tools/vendor_tables.py --into <brick root> --package <pkg> --check

It copies ``tools/brick_tables.py`` from the git objects of a Spec commit (default ``HEAD``),
never from the working tree, to ``src/<pkg>/_brick_tables.py``, written in binary mode, and
writes ``src/<pkg>/_brick_tables.PIN``: the Spec repository, the full commit SHA and the git
blob ID of the file. The pin is independent of the fixtures pin (``tests/spec_fixtures/PIN.toml``,
``vendor.py``), so re-vendoring the module never forces a fixture re-pin. The package must hold the
settings module of the same Spec commit, whose atomic writer the table module uses.

``--check`` changes nothing: it compares the copy with its PIN and the PIN with the Spec at the
pinned commit, names each difference and exits 1 on any. Exit codes: 0 success, 1 differs,
2 usage or environment error. Standard library only.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from vendor import SPEC_REPOSITORY, VendorError, _git, git_blob_id, resolve_commit
from vendor_settings import SOURCE as SETTINGS
from vendor_settings import check_file, vendor_file
from vendor_settings import destination as settings_destination

SOURCE = "tools/brick_tables.py"
"""The reference module in the Spec."""


def destination(root: Path, package: str) -> tuple[Path, Path]:
    """Return the vendored module's path and its PIN's path in a brick."""
    folder = root / "src" / package
    return folder / "_brick_tables.py", folder / "_brick_tables.PIN"


def render_pin(commit: str, blob: str) -> str:
    """Return the text of a ``_brick_tables.PIN`` file."""
    return (
        "# The vendored ADR 0007 A15 module: do not edit; regenerate with "
        "MorphoBricks-Spec tools/vendor_tables.py.\n"
        f'repository = "{SPEC_REPOSITORY}"\n'
        f'commit = "{commit}"\n'
        f'source = "{SOURCE}"\n'
        f'blob = "{blob}"\n'
    )


def vendor(spec: Path, root: Path, package: str, commit: str) -> tuple[Path, str]:
    """Write the module and its PIN into ``root``; return the module's path and the blob ID."""
    module, pin = destination(root, package)
    if not module.parent.is_dir():
        raise VendorError(f"{module.parent} is not a package folder of the brick")
    sha = resolve_commit(spec, commit)
    settings, _ = settings_destination(root, package)
    needed = _git(spec, "rev-parse", f"{sha}:{SETTINGS}").decode("ascii").strip()
    held = settings.read_bytes().replace(b"\r\n", b"\n") if settings.is_file() else b""
    if git_blob_id(held) != needed:
        raise VendorError(
            f"{settings} is not the settings module this writer was tested with (blob "
            f"{needed[:7]}); run first: python tools/vendor_settings.py --into {root} "
            f"--package {package} --commit {sha}"
        )
    return module, vendor_file(spec, commit, SOURCE, module, pin, render_pin)


def check(spec: Path, root: Path, package: str) -> list[str]:
    """Return every difference between the brick's copy, its PIN and the Spec."""
    return check_file(spec, SOURCE, *destination(root, package), render_pin)


def main(argv: list[str] | None = None) -> int:
    """Run the command line; return the exit code."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--into", required=True, type=Path, help="the brick repository root")
    parser.add_argument("--package", required=True, help="the brick's package name under src/")
    parser.add_argument("--commit", default="HEAD", help="the Spec commit (default HEAD)")
    parser.add_argument("--check", action="store_true", help="compare only; change nothing")
    args = parser.parse_args(argv)
    spec = Path(__file__).resolve().parent.parent
    try:
        if args.check:
            problems = check(spec, args.into, args.package)
            for problem in problems:
                print(problem)
            return 1 if problems else 0
        module, blob = vendor(spec, args.into, args.package, args.commit)
        print(f"wrote {module} (blob {blob})")
        return 0
    except VendorError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
