"""Run a brick's tests and record which function really called which (GR3's runtime trace).

    python tools/record_calls.py BRICK_DIR --python VENV/bin/python --out calls.json [-- PYTEST_ARGUMENTS]

``--python`` is an environment with the brick, its test dependencies and Python 3.12 or later. The record is read by
``impact_graph.py ... --dynamic --calls calls.json``, which adds the calls as edges of their own kind.

Unlike every other tool here, this one **runs the brick's code**: use it on a checkout you trust, and on a copy, since
tests may write into it. The record names functions and tests of the brick, so a private brick's record stays out of
other repositories. Exit code: that of the tests (a failed test does not spoil the record), or 2 on unusable input.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from graph.calls import SCHEMA, pairs  # noqa: E402
from graph.topology import LAYERS  # noqa: E402


def _ask(command: list[str], cwd: Path) -> str:
    try:
        done = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)
    except OSError:
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def record(root: Path, python: str, arguments: list[str]) -> tuple[dict, int]:
    """(the record, the exit code of pytest)."""
    version = _ask([python, "-c", "import sys; print(*sys.version_info[:3], sep='.')"], root)
    if tuple(int(n) for n in version.split(".") if n) < (3, 12):
        raise SystemExit(f"--python {python}: Python 3.12 or later is needed, this is {version or 'no Python'}")
    with tempfile.TemporaryDirectory() as folder:
        path = os.pathsep.join(p for p in (str(HERE / "call_recorder"), os.environ.get("PYTHONPATH")) if p)
        env = {**os.environ, "PYTHONPATH": path, "MORPHOBRICKS_CALLS": folder,
               "MORPHOBRICKS_CALLS_OF": os.pathsep.join([str(root), *LAYERS])}
        status = subprocess.run([python, "-m", "pytest", *arguments], cwd=root, env=env, check=False).returncode
        calls = pairs(Path(folder), root)
    return {"schema": SCHEMA, "brick": root.name, "revision": _ask(["git", "rev-parse", "HEAD"], root),
            "python": version, "pytest": {"arguments": arguments, "exit": status}, "calls": calls}, status


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("brick")
    parser.add_argument("--python", default=sys.executable, help="the brick's environment (default: this Python)")
    parser.add_argument("--out", required=True)
    parser.epilog = "What follows -- is passed to pytest."
    argv = sys.argv[1:] if argv is None else argv
    own = argv.index("--") if "--" in argv else len(argv)  # argparse before Python 3.13 does not split here
    args, arguments = parser.parse_args(argv[:own]), argv[own + 1:]
    root = Path(args.brick).resolve()
    try:
        if not root.is_dir():
            raise SystemExit(f"{args.brick}: not a folder")
        found, status = record(root, os.path.abspath(args.python), arguments)
        if not found["calls"]:
            raise SystemExit("no call was recorded: does this environment have pytest and the brick?")
    except SystemExit as exc:
        print(exc.code, file=sys.stderr)
        return 2
    Path(args.out).write_text(json.dumps(found, indent=0) + "\n", encoding="utf-8")
    print(f"{sum(map(len, found['calls'].values()))} calls recorded in {args.out}", file=sys.stderr)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
