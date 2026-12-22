"""Run a brick's tests and record which function really called which (GR3's runtime trace).

    python tools/record_calls.py BRICK_DIR --python VENV/bin/python --out ../calls.json [-- PYTEST_ARGUMENTS]

``--python`` is an environment with the brick, its test dependencies and Python 3.12 or later. The record is read by
``impact_graph.py ... --dynamic --calls ../calls.json``, which adds the calls as edges of their own kind.

Unlike every other tool here, this one **runs the brick's code**: use it on a checkout you trust, and on a copy, since
tests may write into it; the copy's folder may have any name. The record names functions and tests of the brick and of
every brick installed beside it, so one made with a private brick installed stays out of public repositories.

Exit code: 0, or 1 when tests failed (the record is written and good either way); 3 when pytest did not finish
(interrupted, or an error of its own: the record is written, marked incomplete); 2 on unusable input, and then nothing
is written.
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
from graph.trees import WorkTree, head_revision  # noqa: E402
from public_imports import find_packages  # noqa: E402


def _ask(command: list[str], cwd: Path) -> str:
    try:
        done = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)
    except OSError:
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def _run(command: list[str], cwd: Path, env: dict[str, str]) -> int:
    """Ctrl-C reaches pytest too: wait for it to end, and keep what was recorded."""
    with subprocess.Popen(command, cwd=cwd, env=env) as process:
        while True:
            try:
                return process.wait()
            except KeyboardInterrupt:
                continue


def record(root: Path, python: str, arguments: list[str]) -> dict:
    version = _ask([python, "-c", "import sys; print(*sys.version_info[:3], sep='.')"], root)
    if tuple(int(n) for n in version.split(".") if n) < (3, 12):
        raise SystemExit(f"--python {python}: Python 3.12 or later is needed, this is {version or 'no Python'}")
    if not find_packages(root):
        raise SystemExit(f"{root}: no package in src/ or at the top")
    revision, changed = head_revision(root), _ask(["git", "status", "--porcelain"], root)  # before the tests write
    before = WorkTree(root).files()
    with tempfile.TemporaryDirectory() as folder:
        path = os.pathsep.join(p for p in (str(HERE / "call_recorder"), os.environ.get("PYTHONPATH")) if p)
        env = {**os.environ, "PYTHONPATH": path, "MORPHOBRICKS_CALLS": folder,
               "MORPHOBRICKS_CALLS_OF": os.pathsep.join([str(root), *sorted({*LAYERS, *find_packages(root)})])}
        status = _run([python, "-m", "pytest", *arguments], root, env)
        found = pairs(Path(folder), root, before)
    return {"schema": SCHEMA, "brick": root.name, "revision": revision, "uncommitted": bool(changed),
            "python": version, "pytest": {"arguments": arguments, "exit": status}, **found}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("brick")
    parser.add_argument("--python", default=sys.executable, help="the brick's environment (default: this Python)")
    parser.add_argument("--out", required=True)
    parser.epilog = "What follows -- is passed to pytest."
    argv = sys.argv[1:] if argv is None else argv
    own = argv.index("--") if "--" in argv else len(argv)  # argparse before Python 3.13 does not split here
    args, arguments = parser.parse_args(argv[:own]), argv[own + 1:]
    root, out = Path(args.brick).resolve(), Path(args.out)
    try:
        if not root.is_dir():
            raise SystemExit(f"{args.brick}: not a folder")
        if out.exists() or not out.resolve().parent.is_dir():
            raise SystemExit(f"--out {out}: " + ("exists; remove it or choose another name" if out.exists() else
                                                 "its folder does not exist"))
        found = record(root, os.path.abspath(args.python), arguments)
        if not found["calls"]:
            raise SystemExit("no call was recorded: does this environment have pytest and the brick?")
        if not any(n.partition(":")[0].partition(".")[0] in found["packages"] for n in found["calls"]):
            raise SystemExit("the tests called nothing in this checkout's package: is another copy of it installed?")
    except SystemExit as exc:
        print(exc.code, file=sys.stderr)
        return 2
    out.write_text(json.dumps(found, indent=0) + "\n", encoding="utf-8")
    status = found["pytest"]["exit"]
    print(f"{sum(map(len, found['calls'].values()))} calls recorded in {out}", file=sys.stderr)
    for warn, text in ((found["installed"], "the tests ran an installed copy of the brick, not (only) this checkout"),
                       (found["uncommitted"], "the checkout has uncommitted changes"),
                       (status not in (0, 1), f"pytest did not finish (exit code {status}): the record is incomplete")):
        if warn:
            print(f"warning: {text}", file=sys.stderr)
    return status if status in (0, 1) else 3


if __name__ == "__main__":
    raise SystemExit(main())
