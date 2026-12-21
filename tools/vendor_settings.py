#!/usr/bin/env python3
"""Vendor the brick-settings module (ADR 0011) into a brick, with its own pin.

Usage::

    python tools/vendor_settings.py --into <brick root> --package <pkg> [--commit <sha>]
    python tools/vendor_settings.py --into <brick root> --package <pkg> --check

It copies ``tools/brick_settings.py`` from the git objects of a Spec commit (default ``HEAD``),
never from the working tree, to ``src/<pkg>/_brick_settings.py``, written in binary mode, and
writes ``src/<pkg>/_brick_settings.PIN``: the Spec repository, the full commit SHA and the git
blob ID of the file. The pin is independent of the fixtures pin (``tests/spec_fixtures/PIN.toml``,
``vendor.py``), so re-vendoring the module never forces a fixture re-pin.

``--check`` changes nothing: it compares the copy with its PIN and the PIN with the Spec at the
pinned commit, names each difference and exits 1 on any. Exit codes: 0 success, 1 differs,
2 usage or environment error. Standard library only.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from vendor import SPEC_REPOSITORY, VendorError, _git, git_blob_id, resolve_commit

SOURCE = "tools/brick_settings.py"
"""The reference module in the Spec."""


def destination(root: Path, package: str) -> tuple[Path, Path]:
    """Return the vendored module's path and its PIN's path in a brick."""
    folder = root / "src" / package
    return folder / "_brick_settings.py", folder / "_brick_settings.PIN"


def render_pin(commit: str, blob: str) -> str:
    """Return the text of a ``_brick_settings.PIN`` file."""
    return (
        "# The vendored ADR 0011 module: do not edit; regenerate with "
        "MorphoBricks-Spec tools/vendor_settings.py.\n"
        f'repository = "{SPEC_REPOSITORY}"\n'
        f'commit = "{commit}"\n'
        f'source = "{SOURCE}"\n'
        f'blob = "{blob}"\n'
    )


def parse_pin(text: str) -> dict[str, str]:
    """Return the ``key = "value"`` lines of a PIN file."""
    out = {}
    for line in text.splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            out[key.strip()] = value.strip().strip('"')
    return out


def vendor_file(spec: Path, commit: str, source: str, module: Path, pin: Path, render) -> str:
    """Copy ``source`` at ``commit`` to ``module`` and write ``pin`` with ``render(sha, blob)``.

    Shared by every single-file vendor tool (``vendor_changelog.py`` too); return the blob ID.
    """
    sha = resolve_commit(spec, commit)
    data = _git(spec, "show", f"{sha}:{source}")
    blob = git_blob_id(data)
    if blob != _git(spec, "rev-parse", f"{sha}:{source}").decode("ascii").strip():
        raise VendorError("the bytes read do not hash to the Spec's blob ID")
    if not module.parent.is_dir():
        raise VendorError(f"{module.parent} is not a folder of the brick")
    module.write_bytes(data)
    pin.write_bytes(render(sha, blob).encode("utf-8"))
    return blob


def check_file(spec: Path, source: str, module: Path, pin: Path, render) -> list[str]:
    """Return every difference between a vendored file, its PIN and ``source`` in the Spec."""
    if not module.is_file() or not pin.is_file():
        return [f"missing {module.name} or {pin.name} in {module.parent}"]
    fields = parse_pin(pin.read_text(encoding="utf-8"))
    problems = []
    data = module.read_bytes().replace(b"\r\n", b"\n")
    if git_blob_id(data) != fields.get("blob"):
        problems.append(f"{module.name} differs from the blob its PIN records")
    try:
        sha = resolve_commit(spec, fields.get("commit", ""))
        expected = _git(spec, "rev-parse", f"{sha}:{source}").decode("ascii").strip()
    except VendorError as error:
        return [*problems, f"the pinned commit is not in the Spec checkout: {error}"]
    if expected != fields.get("blob"):
        problems.append(f"the PIN's blob is not the Spec's {source} at {sha}")
    if pin.read_text(encoding="utf-8") != render(sha, expected):
        problems.append(f"{pin.name} is not what the Spec's vendor tool writes")
    return problems


def vendor(spec: Path, root: Path, package: str, commit: str) -> tuple[Path, str]:
    """Write the module and its PIN into ``root``; return the module's path and the blob ID."""
    module, pin = destination(root, package)
    if not module.parent.is_dir():
        raise VendorError(f"{module.parent} is not a package folder of the brick")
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
