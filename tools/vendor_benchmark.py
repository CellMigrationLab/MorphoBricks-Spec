#!/usr/bin/env python3
"""Vendor the shared benchmark tool into a brick, with its own pin.

Usage::

    python tools/vendor_benchmark.py --into <brick root> [--commit <sha>]
    python tools/vendor_benchmark.py --into <brick root> --check

It copies ``tools/benchmark_tool.py`` (the command) and ``tools/benchmark_measure.py`` (what one
measuring process does) from the git objects of a Spec commit (default ``HEAD``), never from the
working tree, to the same paths in the brick, written in binary mode. Beside each it writes a
``.PIN`` file: the Spec repository, the full commit SHA and the git blob ID of the file. These pins
are independent of every other pin: re-vendoring the tool never forces another to move.
The brick's own part is its workload file and the ``[tool.morphobricks.benchmark]`` table of its
``pyproject.toml`` (``docs/vendoring.md``, "The benchmark tool").

``--check`` changes nothing: it compares the copy with its PIN and the PIN with the Spec at the
pinned commit, names each difference and exits 1 on any. Exit codes: 0 success, 1 differs,
2 usage or environment error. Standard library only.
"""

from __future__ import annotations

import argparse
import sys
from functools import partial
from pathlib import Path

from vendor import SPEC_REPOSITORY, VendorError, resolve_commit
from vendor_settings import check_file, parse_pin, vendor_file

SOURCES = ("tools/benchmark_tool.py", "tools/benchmark_measure.py")
"""The files of the reference tool, in the Spec and in every brick."""


def destination(root: Path, source: str) -> tuple[Path, Path]:
    """Return a vendored file's path and its PIN's path in a brick."""
    return root / source, (root / source).with_suffix(".PIN")


def render_pin(source: str, commit: str, blob: str) -> str:
    """Return the text of the PIN file of ``source``."""
    return (
        "# The vendored benchmark tool: do not edit; regenerate with "
        "MorphoBricks-Spec tools/vendor_benchmark.py.\n"
        f'repository = "{SPEC_REPOSITORY}"\n'
        f'commit = "{commit}"\n'
        f'source = "{source}"\n'
        f'blob = "{blob}"\n'
    )


def vendor(spec: Path, root: Path, commit: str) -> dict[Path, str]:
    """Write both files and their PINs into ``root``; return each file's path and blob ID."""
    if not (root / "tools").is_dir():
        raise VendorError(f"{root / 'tools'} is not the tools folder of a brick")
    sha = resolve_commit(spec, commit)  # once: both files are of the same commit
    written = {}
    for source in SOURCES:
        module, pin = destination(root, source)
        written[module] = vendor_file(spec, sha, source, module, pin, partial(render_pin, source))
    return written


def check(spec: Path, root: Path) -> list[str]:
    """Return every difference between the brick's copies, their PINs and the Spec."""
    problems = []
    commits = set()
    for source in SOURCES:
        module, pin = destination(root, source)
        problems += check_file(spec, source, module, pin, partial(render_pin, source))
        if pin.is_file():
            commits.add(parse_pin(pin.read_text(encoding="utf-8")).get("commit"))
    if len(commits) > 1:
        problems.append("the two files are pinned to different Spec commits: re-vendor")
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
        for module, blob in vendor(spec, args.into, args.commit).items():
            print(f"wrote {module} (blob {blob})")
        return 0
    except VendorError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
