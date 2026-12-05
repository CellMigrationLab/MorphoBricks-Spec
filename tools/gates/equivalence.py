"""What "identical" means between two routes of a brick (MorphoBricks-Spec ADR 0014 S6, G10).

Shared by every brick (ADR 0014 S9), vendored with the gates. A brick's route-equivalence test
runs its own routes (Python, CLI, notebook, provider) on the same input, collects what each
wrote or refused, and calls :func:`assert_routes_identical`. This module decides whether the
outputs are the same, so that the definition is one piece of code in every brick:

- **tables** (``pandas.DataFrame``, or ``.parquet``/``.csv``/``.tsv`` files read as tables):
  the same columns in the same order, the same dtypes, the same index, the same missing cells
  and bit-identical values (NaN equals NaN; ``-0.0`` differs from ``0.0``);
- **refusals** (:class:`Refusal`, from :func:`refusal_of`): the same code;
- **records** (JSON, JSON Lines, TOML): equal after removing the volatile fields;
- **every other file** (reports, settings, text): byte for byte, after replacing the run roots.

Only the fields a brick lists as volatile are removed (G10: timestamps, durations, absolute
paths): :data:`VOLATILE_KEYS` by default, plus the brick's own patterns, and the run roots,
which are replaced by ``<ROOT>`` in every string and text file. Nothing else is ignored.

``pandas`` is imported only when a table is compared. Standard library otherwise.
"""

from __future__ import annotations

import json
import math
import re
import tomllib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

VOLATILE_KEYS = (r"(^|_)(time|timestamp|datetime|date)($|_)", r"(^|_)(created|written|started|finished)(_at)?$",
                 r"(^|_)(duration|elapsed)($|_)", r"_seconds$")
"""Record keys whose values change from one run to the next (G10's timestamps and durations)."""
TABLE_SUFFIXES = (".parquet", ".csv", ".tsv")
RECORD_SUFFIXES = (".json", ".jsonl", ".toml")
ROOT_MARK = "<ROOT>"


@dataclass(frozen=True)
class Refusal:
    """A route's refusal, by its code (the same code on every route is the G10 requirement)."""

    code: str

    def __str__(self) -> str:
        return f"refusal {self.code}"


def refusal_of(run: Callable[[], object]) -> Refusal | object:
    """Run a route; return its :class:`Refusal` when it raises, else what it returned.

    The code is the exception's ``code`` attribute (the MorphoBricks error convention), else
    the first ``UPPER_CASE`` word of its message, else its class name.
    """
    try:
        return run()
    except Exception as error:  # noqa: BLE001 - every refusal is compared, whatever its class
        code = getattr(error, "code", None)
        if not code:
            found = re.search(r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b", str(error))
            code = found.group() if found else type(error).__name__
        return Refusal(str(code))


@dataclass(frozen=True)
class Volatile:
    """What a brick removes before comparing: record keys (regular expressions) and run roots."""

    keys: Sequence[str] = VOLATILE_KEYS
    roots: Sequence[str | Path] = ()
    files: Sequence[str] = ()
    """Glob patterns (relative to an output folder) of files left out entirely, such as logs."""
    _pattern: re.Pattern = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_pattern", re.compile("|".join(f"(?:{key})" for key in self.keys) or r"(?!)"))

    def with_roots(self, *roots: str | Path) -> Volatile:
        """Return a copy that also replaces these run roots."""
        return Volatile(self.keys, (*self.roots, *roots), self.files)

    def key(self, name: str) -> bool:
        """Return whether a record key is volatile."""
        return bool(self._pattern.search(name.lower()))

    def text(self, value: str) -> str:
        """Return a text with every run root (as given, resolved, and in POSIX form) replaced."""
        forms = set()
        for root in self.roots:
            path = Path(root)
            forms |= {str(root), str(path), path.as_posix(), str(path.resolve()), path.resolve().as_posix()}
        for form in sorted((f for f in forms if f and f != "."), key=len, reverse=True):
            value = value.replace(form, ROOT_MARK)
        return value

    def record(self, value: Any) -> Any:
        """Return a JSON-like value with volatile keys removed and run roots replaced."""
        if isinstance(value, Mapping):
            return {k: self.record(v) for k, v in value.items() if not self.key(str(k))}
        if isinstance(value, (list, tuple)):
            return [self.record(v) for v in value]
        if isinstance(value, str):
            return self.text(value)
        return value


# --- reading a route's output folder -----------------------------------------------------


def read_output(folder: Path, volatile: Volatile = Volatile()) -> dict[str, Any]:
    """Return everything a route wrote under ``folder``, by relative path, ready to compare.

    Tables are read as ``pandas.DataFrame`` (CSV and TSV with every column as text, so that no
    type inference hides a difference); records are parsed and cleaned of volatile fields; every
    other file is kept as bytes, with the run roots replaced when it is UTF-8 text.
    """
    volatile = volatile.with_roots(folder)
    found: dict[str, Any] = {}
    for path in sorted(p for p in Path(folder).rglob("*") if p.is_file()):
        name = path.relative_to(folder).as_posix()
        if any(path.relative_to(folder).match(pattern) for pattern in volatile.files):
            continue
        found[name] = _read(path, volatile)
    return found


def _read(path: Path, volatile: Volatile) -> Any:
    """Return one file's comparable content (see :func:`read_output`)."""
    suffix = path.suffix.lower()
    if suffix in TABLE_SUFFIXES:
        import pandas as pd

        if suffix == ".parquet":
            return pd.read_parquet(path)
        return pd.read_csv(path, sep="\t" if suffix == ".tsv" else ",", dtype=str, keep_default_na=False)
    if suffix == ".json":
        return volatile.record(json.loads(path.read_text(encoding="utf-8")))
    if suffix == ".jsonl":
        return [volatile.record(json.loads(line)) for line in path.read_text(encoding="utf-8").splitlines() if line]
    if suffix == ".toml":
        return volatile.record(tomllib.loads(path.read_text(encoding="utf-8")))
    data = path.read_bytes()
    try:
        return volatile.text(data.decode("utf-8")).encode("utf-8")
    except UnicodeDecodeError:
        return data


# --- comparing ---------------------------------------------------------------------------


def table_differences(first: Any, second: Any, name: str) -> list[str]:
    """Return how two tables differ: columns, dtypes, index, missing cells, values (bit for bit)."""
    import numpy as np
    import pandas as pd

    if list(first.columns) != list(second.columns):
        return [f"{name}: columns differ: {list(first.columns)} != {list(second.columns)}"]
    problems = []
    if not first.index.equals(second.index):
        problems.append(f"{name}: the index differs")
    for column in first.columns:
        a, b = first[column], second[column]
        if a.dtype != b.dtype:
            problems.append(f"{name}.{column}: dtype {a.dtype} != {b.dtype}")
            continue
        missing_a, missing_b = a.isna().to_numpy(), b.isna().to_numpy()
        if len(a) != len(b) or not np.array_equal(missing_a, missing_b):
            problems.append(f"{name}.{column}: missing cells differ")
            continue
        if pd.api.types.is_float_dtype(a.dtype) or pd.api.types.is_complex_dtype(a.dtype):
            left, right = a.to_numpy()[~missing_a], b.to_numpy()[~missing_b]
            same = left.tobytes() == right.tobytes()  # bit-identical: -0.0 != 0.0
        else:
            same = bool((a[~missing_a].to_numpy() == b[~missing_b].to_numpy()).all())
        if not same:
            problems.append(f"{name}.{column}: values differ")
    return problems


def _is_table(value: Any) -> bool:
    """Return whether ``value`` is a pandas table (without importing pandas when it is not)."""
    return type(value).__name__ == "DataFrame" and type(value).__module__.startswith("pandas")


def value_differences(first: Any, second: Any, name: str) -> list[str]:
    """Return how two outputs of the same name differ (empty when identical)."""
    if _is_table(first) or _is_table(second):
        if not (_is_table(first) and _is_table(second)):
            return [f"{name}: a table on one route only"]
        return table_differences(first, second, name)
    if isinstance(first, Refusal) or isinstance(second, Refusal):
        return [] if first == second else [f"{name}: {_short(first)} != {_short(second)}"]
    if isinstance(first, bytes) or isinstance(second, bytes):
        return [] if first == second else [f"{name}: the bytes differ ({_first_difference(first, second)})"]
    if _equal(first, second):
        return []
    return [f"{name}: {_short(first)} != {_short(second)}"]


def _equal(first: Any, second: Any) -> bool:
    """Return whether two JSON-like values are equal, NaN equal to NaN, types compared."""
    if type(first) is not type(second):
        return False
    if isinstance(first, float):
        return (math.isnan(first) and math.isnan(second)) or (first == second and
                                                              math.copysign(1, first) == math.copysign(1, second))
    if isinstance(first, Mapping):
        return first.keys() == second.keys() and all(_equal(first[k], second[k]) for k in first)
    if isinstance(first, (list, tuple)):
        return len(first) == len(second) and all(_equal(a, b) for a, b in zip(first, second))
    return first == second


def _short(value: Any) -> str:
    """Return a value for a message, cut to a readable length."""
    text = repr(value)
    return text if len(text) <= 120 else text[:117] + "..."


def _first_difference(first: Any, second: Any) -> str:
    """Return where two byte strings first differ."""
    if not (isinstance(first, bytes) and isinstance(second, bytes)):
        return "bytes on one route only"
    index = next((i for i, (a, b) in enumerate(zip(first, second)) if a != b), min(len(first), len(second)))
    return f"first difference at byte {index}; lengths {len(first)} and {len(second)}"


def route_differences(outputs: Mapping[str, Mapping[str, Any] | Refusal | Any]) -> list[str]:
    """Return every difference between the routes' outputs, each route compared with the first.

    ``outputs`` maps a route name to what it gave: a mapping of output names to values (as
    :func:`read_output` returns), a :class:`Refusal`, or any other value.
    """
    routes = list(outputs)
    if len(routes) < 2:
        return [f"G10 needs at least two routes to compare, got {routes}"]
    reference, problems = routes[0], []
    for route in routes[1:]:
        first, second = outputs[reference], outputs[route]
        label = f"{reference} vs {route}"
        if isinstance(first, Mapping) and isinstance(second, Mapping):
            only = sorted(set(first) ^ set(second))
            if only:
                problems.append(f"{label}: written by one route only: {only}")
            for name in sorted(set(first) & set(second)):
                problems += [f"{label}: {p}" for p in value_differences(first[name], second[name], name)]
        else:
            problems += [f"{label}: {p}" for p in value_differences(first, second, "output")]
    return problems


def assert_routes_identical(outputs: Mapping[str, Any]) -> None:
    """Fail (``AssertionError``) with every difference unless every route gave the same output."""
    problems = route_differences(outputs)
    if problems:
        raise AssertionError("the routes differ (ADR 0014 G10):\n" + "\n".join(problems))


def assert_same_refusal(runs: Mapping[str, Callable[[], object]], code: str | None = None) -> None:
    """Run each route; fail unless every one refuses, with the same code (and ``code`` when given)."""
    found = {route: refusal_of(run) for route, run in runs.items()}
    problems = [f"{route}: did not refuse ({_short(value)})" for route, value in found.items()
                if not isinstance(value, Refusal)]
    if code is not None:
        problems += [f"{route}: {value} instead of {code}" for route, value in found.items()
                     if isinstance(value, Refusal) and value.code != code]
    problems += route_differences(found) if not problems else []
    if problems:
        raise AssertionError("the routes refuse differently (ADR 0014 G10):\n" + "\n".join(problems))

