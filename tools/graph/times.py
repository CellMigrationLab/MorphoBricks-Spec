"""Timed calls of one run as a tree of the graph's scopes, and what in it was done more than once.

``call_recorder/timed.py`` writes the calls; :func:`tree` names them as the graph does, so a line here and a node of
``impact_graph.py`` are the same function. :func:`repeated`, :func:`busiest` and :func:`timeline` are the three views.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from public_imports import find_packages

from .build import _module_name
from .calls import scope_name

MIB = 2**20


def names(functions: list[list[str]], root: Path) -> list[str]:
    """The scope ids (``module:function``) of files and qualified names."""
    packages = {name: path.relative_to(root).as_posix() for name, path in find_packages(root).items()}
    found = []
    for file, qualname in functions:
        if "/site-packages/" in file:
            rel = file.rpartition("/site-packages/")[2]
            package = rel.partition("/")[0]
            module = _module_name(rel, {package: package})[0]
        else:
            rel = Path(file).relative_to(root).as_posix()
            module = _module_name(rel, packages)[0]
        found.append(f"{module or './' + rel}:{scope_name(qualname)}")
    return found


def tree(raw: dict, root: Path, each: bool = False) -> list[dict]:
    """The finished calls in the order they started. ``repeat``: an earlier call of the function had the same input and
    the same result, with ``each`` below the same outermost call. ``inside``: a call around it is a repeat too, so that
    seconds are counted once."""
    ids = names(raw["functions"], root)
    place, calls = {}, []
    for number, row in enumerate(raw["calls"]):
        if row is None:
            continue  # still open when the script ended
        parent, function, start, seconds, same, before, after = row
        up = place.get(parent)
        place[number] = len(calls)
        calls.append({"function": ids[function], "parent": up, "depth": 0 if up is None else calls[up]["depth"] + 1,
                      "start": start, "seconds": seconds, "own": seconds, "same": same,
                      "held": None if before is None else [before / MIB, after / MIB]})
        if up is not None:
            calls[up]["own"] -= seconds
    seen = set()
    for number, call in enumerate(calls):
        call["top"] = number if call["parent"] is None else calls[call["parent"]]["top"]
        key = (call["function"], call["same"], call["top"] if each else None)
        call["repeat"] = call["same"] is not None and key in seen
        seen.add(key)
        up = call["parent"]
        call["inside"] = up is not None and (calls[up]["repeat"] or calls[up]["inside"])
    first = min((c["start"] for c in calls), default=0.0)
    for call in calls:
        call["start"] -= first
    return calls


def total(calls: list[dict]) -> float:
    return sum(c["seconds"] for c in calls if c["parent"] is None)


def repeated(calls: list[dict]) -> list[dict]:
    """Per function: the seconds of its repeats, how often it ran and on how many inputs, and who asked."""
    groups = defaultdict(list)
    for call in calls:
        groups[call["function"]].append(call)
    found = []
    for function, group in groups.items():
        again = [c for c in group if c["repeat"] and not c["inside"]]
        if again:
            callers = Counter("the script" if c["parent"] is None else calls[c["parent"]]["function"]
                              for c in group)
            found.append({"function": function, "seconds": sum(c["seconds"] for c in again), "repeats": len(again),
                          "calls": len(group), "callers": dict(callers.most_common())})
    return sorted(found, key=lambda row: -row["seconds"])


def busiest(calls: list[dict]) -> list[dict]:
    """Per function: its own seconds (without the functions of the bricks it called), and its calls."""
    own, count = Counter(), Counter()
    for call in calls:
        own[call["function"]] += call["own"]
        count[call["function"]] += 1
    return [{"function": f, "own": s, "calls": count[f]} for f, s in own.most_common()]


def report(calls: list[dict], least: float, depth: int, top: int) -> str:
    """The three views as text; calls and rows shorter than ``least`` seconds are left out."""
    whole = total(calls)

    def share(seconds: float) -> str:
        return f"{seconds:8.3f} s {100 * seconds / whole if whole else 0:4.0f}%"

    again = [r for r in repeated(calls) if r["seconds"] >= least][:top]
    lines = [f"{len(calls)} calls, {whole:.3f} s", "", "DONE MORE THAN ONCE (same input, same result; seconds of "
             "the repeats)"]
    for r in again:
        by = ", ".join(f"{name} {n}x" for name, n in list(r["callers"].items())[:4])
        lines.append(f"{share(r['seconds'])}  {r['function']}  {r['repeats']} of {r['calls']} calls <- {by}")
    lines += [] if again else ["  nothing above the limit"]
    lines += ["", "OWN TIME (without the functions it called)"]
    lines += [f"{share(r['own'])}  {r['function']}  {r['calls']}x" for r in busiest(calls)[:top] if r["own"] >= least]
    lines += ["", "IN ORDER (start, seconds" + (", MiB held before > after" if calls and calls[0]["held"] else "")
              + "; = marks a repeat)"]
    for c in calls:
        if c["seconds"] >= least and c["depth"] <= depth:
            held = f" {c['held'][0]:6.0f} > {c['held'][1]:<6.0f}" if c["held"] else ""
            lines.append(f"{c['start']:8.3f} {c['seconds']:8.3f}{held} {'=' if c['repeat'] else ' '} "
                         f"{'  ' * c['depth']}{c['function']}")
    return "\n".join(lines)
