"""Run a script and show where a brick spends its time, what it does twice, and in which order.

Needs Python 3.12 or later in the brick's environment (``--python``).

    python tools/time_calls.py BRICK_DIR --python VENV/bin/python [--under PACKAGE.MODULE:FUNCTION] [--memory]
        [--least SECONDS] [--depth N] [--top N] [--json FILE] -- SCRIPT.py [ARGUMENTS]

The call graph of ``impact_graph.py`` says who may call whom; this puts the seconds of one real run on it. The names are
the graph's (``module:function``). Three views:

- **done more than once**: calls of a function whose input *and* result equal an earlier call's. Doing it once and
  passing the result on would save about that many seconds;
- **own time**: what a function takes without the functions of the bricks it calls;
- **in order**: every call as it happened, with ``--memory`` also the memory held before and after it. This is where a
  better order shows: what is built early and used late, and what is held beside something large.

``SCRIPT.py`` is any program that uses the brick, best a small one that builds or reads one typical input.
``--under PACKAGE.MODULE:FUNCTION`` leaves out what happens outside that function, and looks for repeats
within each of its calls: a script that measures one field three times has not wasted two. ``--python`` is an
environment with the brick; the checkout's own ``src`` comes first in it.

What it does not see: the same calculation written out in two functions, or inside a loop of one; work done in other
processes; with ``--under``, work that function hands to other threads (a warning says how many calls ran there
meanwhile, and their time looks like that of the function that waited); the inside of NumPy, pandas and the like (their time belongs to the function that called them). Generators
count for the function that uses them. An array changed in place and given again counts as the same input, so a
function that returns nothing is then wrongly called a repeat. A repeat is a candidate: keeping the result takes memory. Times include the
recorder's small cost per call and, with ``--memory``, that of tracing; confirm a gain without this tool.

Like ``record_calls.py`` it **runs the code** it is given. Its output names functions of the bricks installed: made with
a private brick, it stays out of public places.

Report only. Exit 0, 1 when the script failed (nothing is reported), 2 on unusable input.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from graph.times import report, tree  # noqa: E402
from graph.topology import LAYERS  # noqa: E402
from public_imports import find_packages  # noqa: E402


def _under(text: str | None) -> list | None:
    """``package.module:function`` as the ends its file's path may have and a qualified name."""
    if text is None:
        return None
    module, _, function = text.partition(":")
    if not module or not function:
        raise SystemExit(f"--under {text}: write PACKAGE.MODULE:FUNCTION")
    path = "/" + module.replace(".", "/")
    return [[path + ".py", path + "/__init__.py"], function]


def run(root: Path, python: str, command: list[str], under: str | None = None, memory: bool = False) -> dict | None:
    """The raw calls of one run, None when the script failed."""
    packages = find_packages(root)
    if not packages:
        raise SystemExit(f"{root}: no package in src/ or at the top")
    try:
        test = subprocess.run([python, "-c", "import sys; print('%d.%d' % sys.version_info[:2])"], check=False,
                              capture_output=True, text=True)
        version = tuple(map(int, test.stdout.split(".")))
    except (OSError, ValueError):
        raise SystemExit(f"--python {python}: this is not a Python that runs") from None
    if version < (3, 12):
        raise SystemExit(f"time_calls.py needs Python 3.12 or later; {python} is Python {test.stdout.strip()}. "
                         "Name a newer environment that has the brick with --python")
    ours = "|".join(re.escape(name) for name in sorted({*LAYERS, *packages}))
    inside = rf"{re.escape(str(root))}/(?!.*/site-packages/)|.*/site-packages/(?:{ours})/"
    script = Path(command[0]).resolve()
    folders = dict.fromkeys(str(path.parent) for path in packages.values())
    path = os.pathsep.join([*folders, *filter(None, [os.environ.get("PYTHONPATH")])])
    with tempfile.TemporaryDirectory() as folder:
        settings, out = Path(folder) / "settings.json", Path(folder) / "calls.json"
        settings.write_text(json.dumps({"inside": inside, "under": _under(under), "memory": memory,
                                        "folder": str(script.parent), "out": str(out)}), encoding="utf-8")
        done = subprocess.run([python, str(HERE / "call_recorder" / "timed.py"), str(settings), str(script),
                               *command[1:]], env={**os.environ, "PYTHONPATH": path}, check=False)
        if done.returncode or not out.is_file():
            return None
        return json.loads(out.read_text(encoding="utf-8"))


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("brick")
    parser.add_argument("--python", default=sys.executable, help="the brick's environment (default: this Python)")
    parser.add_argument("--under", metavar="PACKAGE.MODULE:FUNCTION", help="only what this function does")
    parser.add_argument("--memory", action="store_true", help="also the memory held; slower")
    parser.add_argument("--least", type=float, default=0.02, help="leave out what takes fewer seconds (0.02)")
    parser.add_argument("--depth", type=int, default=6, help="how deep the ordered view goes (6)")
    parser.add_argument("--top", type=int, default=20, help="rows of the first two views (20)")
    parser.add_argument("--json", type=Path, help="write every call to this file")
    parser.epilog = "What follows -- is the script and its arguments."
    return parser


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    split = argv.index("--") if "--" in argv else len(argv)
    args, command = _parser().parse_args(argv[:split]), argv[split + 1:]
    root = Path(args.brick).resolve()
    try:
        if not command or not Path(command[0]).is_file():
            raise SystemExit("name a script after --")
        raw = run(root, os.path.abspath(args.python), command, args.under, args.memory)
        if raw is None:
            print("the script failed: nothing is reported", file=sys.stderr)
            return 1
        calls = tree(raw, root, each=args.under is not None)
        if not calls:
            raise SystemExit("no call of a brick's function was seen" + (f" under {args.under}" if args.under else ""))
    except SystemExit as exc:
        print(exc.code, file=sys.stderr)
        return 2
    print(report(calls, args.least, args.depth, args.top))
    if raw["only_timed"]:
        print(f"note: {len(raw['only_timed'])} short functions with large input were timed, not checked for repeats",
              file=sys.stderr)
    if raw["elsewhere"]:
        print(f"warning: {raw['elsewhere']} calls ran in other threads while {args.under} ran, and are not in this "
              "report; if it started them, their time looks like its own. Run without --under to see them",
              file=sys.stderr)
    if raw["lost"]:
        print(f"warning: {raw['lost']} more calls were not kept; use --under or a smaller input", file=sys.stderr)
    if args.json:
        args.json.write_text(json.dumps(calls) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
