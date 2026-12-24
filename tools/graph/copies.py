"""Functions written again in another brick, against each brick's reviewed list (ADR 0018, check 4).

A *family* is a set of functions with the same code (:func:`duplicates.twin_groups`, ``exact``) or nearly the same
(:func:`duplicates.near_twins`), in two bricks or more. Helpers whose body is one simple statement are left out
(owner decision of 22 December 2026). Shared code has one of three homes (owner decision of 24 December 2026): the
Spec, whose vendored files are not read here, normalization or preprocessing (:data:`HOMES`). The home that holds
the function owns it, and every other member is a copy, listed in **its own** brick. Without a home among the
members, no brick owns the code yet and each is listed.

A brick's list is ``tools/copies.json``: function -> with whom it is shared and why it stays. It only shrinks:
:func:`start` writes the first one, :func:`lower` drops what is no longer a copy, and nothing adds an entry. In a
public brick's list a private brick is never named.
"""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from . import duplicates
from .topology import LAYERS

LIST = "tools/copies.json"
SCHEMA = 1
PUBLIC = frozenset({"cellpatcher", "morphobricks_normalization", "morphobricks_preprocessing", "morphocoverage"})
"""The packages whose repository is public; a package that is not here is treated as private."""
HIDDEN = "a private brick"
HOMES = ("morphobricks_normalization", "morphobricks_preprocessing")
"""The bricks shared code may live in, the lowest of the pin order first."""


class ListError(Exception):
    """A brick's list cannot be read or written."""


def package(unit: duplicates.Unit) -> str:
    return unit.id.split(".", 1)[0].split(":", 1)[0]


def key(unit: duplicates.Unit) -> str:
    """The name of a function in its brick's list: no line number, so unrelated edits keep it."""
    return f"{unit.file}::{unit.qual}"


@dataclass
class Family:
    members: list[duplicates.Unit]
    exact: bool
    """Every member has the same code; else at least one only nearly."""

    @property
    def copies(self) -> list[duplicates.Unit]:
        """The members outside the owner (the first of :data:`HOMES` among them, if any)."""
        packages = {package(u) for u in self.members}
        owner = next((home for home in HOMES if home in packages), None)
        return [u for u in self.members if package(u) != owner]


def families(units: list[duplicates.Unit], minimum: int = 25, share: float = 0.6) -> list[Family]:
    """The families that span bricks, largest code first."""
    units = [u for u in units if not u.one_statement]
    groups = duplicates.twin_groups(units, "exact", minimum)
    groups += [[a, b] for _, a, b in duplicates.near_twins(units, 60, share)]
    parent: dict[tuple[str, str], tuple[str, str]] = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            x = parent[x]
        return x

    by_place = {(u.brick, key(u)): u for u in units}
    for group in groups:
        if len({u.brick for u in group}) > 1:
            for unit in group[1:]:
                parent[find((unit.brick, key(unit)))] = find((group[0].brick, key(group[0])))
    found = defaultdict(list)
    for place in parent:
        found[find(place)].append(by_place[place])
    out = [Family(sorted(m, key=lambda u: (LAYERS.get(package(u), len(LAYERS)), u.brick, u.file, u.line)),
                  len({u.exact for u in m}) == 1) for m in found.values()]
    return sorted(out, key=lambda f: (-f.members[0].size * (len(f.members) - 1), f.members[0].id))


def read_list(root: Path) -> dict[str, dict] | None:
    """The entries of a brick's list, or None when it has none."""
    path = root / LIST
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        entries = data["entries"]
        good = data["schema"] == SCHEMA and all(str(e["reason"]).strip() for e in entries.values())
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ListError(f"{path}: not a list of copies ({exc.__class__.__name__}: {exc})") from exc
    if not good:
        raise ListError(f"{path}: schema {SCHEMA} and a reason for every entry are required")
    return entries


def _write(root: Path, entries: dict[str, dict]) -> None:
    text = json.dumps({"schema": SCHEMA, "entries": dict(sorted(entries.items()))}, indent=1, ensure_ascii=False)
    (root / LIST).parent.mkdir(exist_ok=True)
    (root / LIST).write_text(text + "\n", encoding="utf-8")


def copies_of(found: list[Family], brick: str) -> dict[str, list[str]]:
    """The copies ``brick`` holds -> the other bricks of the family, a private one hidden from a public list."""
    out: dict[str, list[str]] = {}
    for family in found:
        for unit in family.copies:
            if unit.brick == brick:
                hide = package(unit) in PUBLIC
                others = {HIDDEN if hide and package(u) not in PUBLIC else u.brick
                          for u in family.members if u.brick != brick}
                out[key(unit)] = sorted(others)
    return out


def start(root: Path, held: dict[str, list[str]], reason: str) -> int:
    """Write a brick's first list; refused when it has one."""
    if read_list(root) is not None:
        raise ListError(f"{root / LIST} exists: a list only shrinks (use --lower-list)")
    if not reason.strip():
        raise ListError("--start-list needs --reason")
    _write(root, {k: {"with": others, "reason": reason} for k, others in held.items()})
    return len(held)


def lower(root: Path, held: dict[str, list[str]]) -> int:
    """Drop the entries that are no longer copies; never add one."""
    entries = read_list(root)
    if entries is None:
        raise ListError(f"{root / LIST} does not exist (use --start-list)")
    kept = {k: v for k, v in entries.items() if k in held}
    if len(kept) < len(entries):
        _write(root, kept)
    return len(entries) - len(kept)
