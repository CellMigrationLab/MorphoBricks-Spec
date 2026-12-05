#!/usr/bin/env python3
"""Vendor the shared ADR 0014 gates (``tools/gates/``) into a brick, with their own pin.

Usage::

    python tools/vendor_gates.py --into <brick root> [--commit <sha>]
    python tools/vendor_gates.py --into <brick root> --check

It copies every file of ``tools/gates/`` from the git objects of a Spec commit (default ``HEAD``),
never from the working tree, to the brick's ``tools/gates/``, written in binary mode, and writes
``tools/gates.PIN``: the Spec repository, the full commit SHA and the git tree ID of the folder.
The pin is independent of the fixtures pin (``vendor.py``) and the settings pin
(``vendor_settings.py``): re-vendoring the gates never forces another re-pin (ADR 0014 S9).

The brick's copy holds only the vendored files; Python's ``__pycache__`` folders are ignored.
A file of the brick's own in the folder makes the tool stop: the brick's register and baseline
live beside it, in ``tools/gates_register.toml`` and ``tools/gates_baseline.json``.

``--check`` changes nothing: it compares the copy with its PIN and the PIN with the Spec at the
pinned commit, names each difference and exits 1 on any. Exit codes: 0 success, 1 differs,
2 usage or environment error. Standard library only.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from vendor import SPEC_REPOSITORY, VendorError, _git, resolve_commit, tree_id_from_blobs

SOURCE = "tools/gates"
"""The shared gates' folder, in the Spec and in every brick."""
IGNORED = "__pycache__"


def destination(root: Path) -> tuple[Path, Path]:
    """Return the vendored folder's path and its PIN's path in a brick."""
    return root / SOURCE, root / "tools" / "gates.PIN"


def render_pin(commit: str, tree: str) -> str:
    """Return the text of ``tools/gates.PIN``."""
    return (
        "# The vendored ADR 0014 gates: do not edit tools/gates/; regenerate with "
        "MorphoBricks-Spec tools/vendor_gates.py.\n"
        f'repository = "{SPEC_REPOSITORY}"\n'
        f'commit = "{commit}"\n'
        f'source = "{SOURCE}"\n'
        f'tree = "{tree}"\n'
    )


def parse_pin(text: str) -> dict[str, str]:
    """Return the ``key = "value"`` lines of a PIN file."""
    out = {}
    for line in text.splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            out[key.strip()] = value.strip().strip('"')
    return out


def spec_gates(spec: Path, sha: str) -> dict[str, bytes]:
    """Return ``{path inside tools/gates: bytes}`` at ``sha``; only plain files are allowed."""
    files: dict[str, bytes] = {}
    listing = _git(spec, "ls-tree", "-r", "-z", "--full-tree", sha, "--", SOURCE)
    if not listing:
        raise VendorError(f"{SOURCE} does not exist in {sha}")
    for entry in listing.split(b"\0"):
        if not entry:
            continue
        meta, _, raw = entry.partition(b"\t")
        mode, kind, _ = meta.decode("ascii").split()
        name = raw.decode("utf-8")
        if kind != "blob" or mode != "100644":
            raise VendorError(f"{name} in {sha} has mode {mode} ({kind}); only plain files")
        files[name.removeprefix(SOURCE + "/")] = _git(spec, "show", f"{sha}:{name}")
    return files


def brick_files(folder: Path) -> dict[str, bytes]:
    """Return the brick's copy as ``{relative path: bytes}`` (``__pycache__`` ignored, CRLF read as LF)."""
    return {path.relative_to(folder).as_posix(): path.read_bytes().replace(b"\r\n", b"\n")
            for path in sorted(folder.rglob("*")) if path.is_file() and IGNORED not in path.parts}


def vendor(spec: Path, root: Path, commit: str) -> tuple[Path, str]:
    """Write the gates and their PIN into ``root``; return the folder and its tree ID."""
    sha = resolve_commit(spec, commit)
    files = spec_gates(spec, sha)
    tree = tree_id_from_blobs(files)
    if tree != _git(spec, "rev-parse", f"{sha}:{SOURCE}").decode("ascii").strip():
        raise VendorError("the bytes read do not hash to the Spec's tree ID")
    folder, pin = destination(root)
    if not (root / "pyproject.toml").is_file():
        raise VendorError(f"{root} is not a brick root (no pyproject.toml)")
    if folder.is_dir():
        old_pin = parse_pin(pin.read_text(encoding="utf-8")) if pin.is_file() else {}
        managed = set(spec_gates(spec, old_pin["commit"])) if old_pin.get("commit") else set()
        foreign = sorted(set(brick_files(folder)) - managed - set(files))
        if foreign:
            raise VendorError(f"{folder} holds files the Spec does not manage: {foreign}; move them out first")
        for name in managed - set(files):
            (folder / name).unlink(missing_ok=True)
    for name, data in files.items():
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    pin.write_bytes(render_pin(sha, tree).encode("utf-8"))
    return folder, tree


def check(spec: Path, root: Path) -> list[str]:
    """Return every difference between the brick's copy, its PIN and the Spec."""
    folder, pin = destination(root)
    if not folder.is_dir() or not pin.is_file():
        return [f"missing {SOURCE}/ or {pin.name} in {root}"]
    fields = parse_pin(pin.read_text(encoding="utf-8"))
    problems = []
    if tree_id_from_blobs(brick_files(folder)) != fields.get("tree"):
        problems.append(f"{SOURCE}/ differs from the tree its PIN records (edited, added or missing file)")
    try:
        sha = resolve_commit(spec, fields.get("commit", ""))
        expected = _git(spec, "rev-parse", f"{sha}:{SOURCE}").decode("ascii").strip()
    except VendorError as error:
        return [*problems, f"the pinned commit is not in the Spec checkout: {error}"]
    if expected != fields.get("tree"):
        problems.append(f"the PIN's tree is not the Spec's {SOURCE} at {sha}")
    if pin.read_text(encoding="utf-8") != render_pin(sha, expected):
        problems.append(f"{pin.name} is not what vendor_gates.py writes")
    return problems


def main(argv: list[str] | None = None) -> int:
    """Run the command line; return the exit code."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--into", required=True, type=Path, help="the brick repository root")
    parser.add_argument("--commit", default="HEAD", help="the Spec commit (default HEAD)")
    parser.add_argument("--check", action="store_true", help="compare only; change nothing")
    args = parser.parse_args(argv)
    spec = Path(__file__).resolve().parent.parent
    try:
        if args.check:
            problems = check(spec, args.into)
            for problem in problems:
                print(problem)
            return 1 if problems else 0
        folder, tree = vendor(spec, args.into, args.commit)
        print(f"wrote {folder} (tree {tree})")
        return 0
    except VendorError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
