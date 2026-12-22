"""Search the functions of the bricks before writing a new one.

    # functions that do X: words of the task, not a guessed name
    python tools/function_index.py find "read the pixel size of a field" BRICK_DIR [BRICK_DIR ...]
           [--brick NAME] [--role compute|files|settings|show|pass] [--public] [--top 10] [--json]

    # what looks like the function you just drafted: a file, or module:name of an existing function
    # (a FILE that lies inside a brick given is left out whole: a copy in that same file is not reported;
    # to look for one, name the function as module:name)
    python tools/function_index.py twins draft.py BRICK_DIR [BRICK_DIR ...]

    # the whole list
    python tools/function_index.py list BRICK_DIR [BRICK_DIR ...] [--output index.jsonl] [--counts]

Run it on checkouts of every brick you can read (``~/bricks/*``). The index is made from the files as they
are now and is not committed anywhere; the facts are cached by file content in ``~/.cache/morphobricks/graph``
(``--cache``), outside every repository. The output names functions of every brick given: a private brick's names do not
belong in a public issue, commit or pull request. ``--output`` and ``--cache`` therefore refuse a place inside a git
checkout, unless it is the checkout of the only brick listed.

Files of the bricks that do not parse are left out and named on stderr.

Exit 0, or 2 on unusable input. Report only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from graph import duplicates, index, roles, search  # noqa: E402
from public_imports import UsageError, find_packages  # noqa: E402


def default_cache() -> Path:
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "morphobricks" / "graph"


def line(row: dict) -> str:
    """One row for a reader."""
    used = f"used {row['users']}x" + (f", also by {', '.join(row['bricks'])}" if row["bricks"] else "")
    return (f"{row['id']}{row['signature'][:110]}\n    {row['summary'] or '(no docstring)'}\n"
            f"    {row['brick']}/{row['at']} | {row['access']} | {row['role'] or row['kind']} | {used}")


def cmd_find(args, folders: list[Path]) -> str:
    rows = index.index(folders, args.cache)
    # ranked against every row, filtered afterwards: a filter does not change how rare a word is
    found = [r for _, r in search.lexical(args.query, rows)
             if (not args.brick or r["brick"] in args.brick) and (not args.public or r["access"] == "public")
             and (not args.role or args.role in r["role"].split(" or "))]
    if args.json:
        return json.dumps(found[: args.top], indent=1, ensure_ascii=False)
    return "\n".join([f"{len(found)} of {len(rows)} rows match {args.query!r}", *map(line, found[: args.top])])


def cmd_twins(args, folders: list[Path]) -> str:
    others = index.units(folders, args.cache)
    draft = Path(args.query)
    if draft.is_file():
        chosen = duplicates.units_of(draft.read_text(encoding="utf-8"), "", draft.name, "draft")
        inside = {u.id for u in others
                  if any((f / u.file).resolve() == draft.resolve() for f in folders if f.resolve().name == u.brick)}
        others = [u for u in others if u.id not in inside]
    else:
        chosen = [u for u in others if u.id == args.query]
    if not chosen:
        raise UsageError(f"{args.query}: neither a Python file with a function nor module:name of the bricks given")
    found = sorted(index.twins(chosen, others), key=lambda t: (-t[1], t[2], t[3].id))
    lines = [f"{mine}: {how} ({share:.0%}) as {o.id}  {o.brick}/{o.file}:{o.line}" for how, share, mine, o in found]
    return "\n".join([f"{len(chosen)} functions compared with {len(others)}; {len(found)} look alike", *lines[: args.top]])


def check_place(place: Path, folders: list[Path]) -> None:
    """Refuse a file or folder inside a git checkout, unless it is the only brick listed."""
    home = next((p for p in (place.resolve(), *place.resolve().parents) if (p / ".git").exists()), None)
    if home is not None and [f.resolve() for f in folders] != [home]:
        raise UsageError(f"{place}: inside a git checkout that is not the only brick listed; what is read from a "
                         "private brick stays out of other repositories")


def cmd_list(args, folders: list[Path]) -> str:
    if args.output:
        check_place(args.output, folders)
    rows = index.index(folders, args.cache)
    if args.counts:
        kinds = {r["brick"]: Counter() for r in rows}
        for r in rows:
            kinds[r["brick"]].update([r["kind"], r["access"], *([] if r["summary"] else ["no docstring"]),
                                      *(["used by another brick"] if r["bricks"] else [])])
        return json.dumps(kinds, indent=1)
    text = "\n".join(json.dumps(r, ensure_ascii=False) for r in rows)
    if not args.output:
        return text
    args.output.write_text(text + "\n", encoding="utf-8")
    return f"{len(rows)} rows written to {args.output}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, run in (("find", cmd_find), ("twins", cmd_twins), ("list", cmd_list)):
        sub = commands.add_parser(name)
        if name != "list":
            sub.add_argument("query", help="words of the task" if name == "find" else
                             "a Python file, or module:name of an existing function; a file inside a brick is left out "
                             "whole, so a copy in that same file is not reported (use module:name)")
            sub.add_argument("--top", type=int, default=10)
        sub.add_argument("bricks", nargs="+", type=Path)
        sub.add_argument("--cache", type=Path, default=default_cache())
        sub.set_defaults(run=run)
        if name == "find":
            sub.add_argument("--brick", action="append")
            sub.add_argument("--role", choices=[r for r in roles.ROLES if r != "unsure"])
            sub.add_argument("--public", action="store_true", help="only what a brick declares public")
            sub.add_argument("--json", action="store_true")
        if name == "list":
            sub.add_argument("--output", type=Path)
            sub.add_argument("--counts", action="store_true", help="numbers per brick only: names no function")
    args = parser.parse_args(argv)
    try:
        print(answer(args))
    except UsageError as problem:
        print(problem, file=sys.stderr)
        return 2
    return 0


def answer(args) -> str:
    folders = [f for f in args.bricks if f.is_dir() and find_packages(f)]
    for skipped in set(args.bricks) - set(folders):
        print(f"{skipped}: no package, skipped", file=sys.stderr)
    if not folders:
        raise UsageError("no brick to read")
    check_place(args.cache, folders)
    return args.run(args, folders)


if __name__ == "__main__":
    sys.exit(main())
