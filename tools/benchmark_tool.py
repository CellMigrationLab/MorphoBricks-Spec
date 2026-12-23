#!/usr/bin/env python3
"""Record the speed and memory of a brick's workloads, and compare two records.

Owned by MorphoBricks-Spec and vendored into each brick as ``tools/benchmark_tool.py`` by the
Spec's ``tools/vendor_benchmark.py``, with ``tools/benchmark_measure.py``, each pinned in a
``.PIN`` file. Never edit a brick's copy: fix the Spec, then re-vendor. Standard library only,
Python 3.11 or newer::

    python tools/benchmark_tool.py record --checkout . new.json
    python tools/benchmark_tool.py record --checkout ../main old.json --checkout . new.json
    python tools/benchmark_tool.py compare old.json new.json [--enforce]

A brick declares its workloads and budgets in ``pyproject.toml``::

    [tool.morphobricks.benchmark]
    package = "my_brick"                      # must be imported from the measured checkout
    source = "src"                            # optional: the import folder of a checkout
    module = "tools/benchmark_workloads.py"   # optional: the file holding the functions below
    libraries = ["numpy"]                     # optional: versions two records must share
    enforce = false                           # optional: true makes compare fail

    [tool.morphobricks.benchmark.budgets]     # largest accepted new / old; each one optional
    wall = 1.25
    traced = 1.05
    rss = 1.10

    [tool.morphobricks.benchmark.workloads]
    "cells/small" = { make = "cells", version = 1, size = 512 }

``make`` names a function of the module. It gets the other keys (not ``version``) as keyword
arguments, builds the inputs, and returns the call to measure, which takes no argument and returns
its results. Raise ``version`` when the inputs change and no key does.

``record`` runs each workload in ``--rounds`` fresh processes: one untimed call, ``--repeats``
timed calls, the process's peak memory, then one call under ``tracemalloc``. With two checkouts
the order alternates from round to round. All checkouts run the workloads of this repository.
``compare`` reports changed results before any time. It calls a difference a change only when the
rounds of the two records do not overlap. ``docs/vendoring.md`` in the Spec says what is not
measured. A message is cut where a path starts, and user and machine names are replaced; the
workload's own definition is copied as declared, and may hold no absolute path.

Exit codes of ``record``: 0 done, 1 a workload failed, 2 usage error. Of ``compare``: 0 done,
1 enforced and a workload is over budget, changed, failed, missing or has too few rounds, 2 usage
error or nothing can be compared, 3 enforced and otherwise good, but too noisy to tell.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.util
import json
import math
import os
import statistics
import subprocess
import sys
import tempfile
import tomllib
import traceback
import uuid
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from types import TracebackType
from typing import NamedTuple

from benchmark_measure import (
    ROOT,
    BenchmarkError,
    changed_parts,
    environment,
    holds_path,
    measure,
    run_group,
    scrub,
    some,
    without_names,
)

SCHEMA = 1
TABLE = "[tool.morphobricks.benchmark]"
TOO_NOISY = 3
"""The exit code when enforcement finds nothing wrong but the noise hides a budget."""
METRICS = {"wall": "time", "traced": "traced memory", "rss": "process memory"}
MIN_ROUNDS = 4
"""Fewer rounds cannot tell a change from noise: with 4 against 4 identical rounds, the two sides
are fully apart by chance in 2 of 70 orders (3%), with 5 against 5 in 2 of 252 (0.8%)."""


# --- the brick's declaration -------------------------------------------------------------


class Config(NamedTuple):
    """A brick's ``[tool.morphobricks.benchmark]`` table, defaults filled in."""

    package: str
    workloads: dict[str, dict]
    budgets: dict[str, float] = {}
    source: str = "src"
    module: str = "tools/benchmark_workloads.py"
    libraries: tuple[str, ...] = ()
    enforce: bool = False


def load_config(root: Path) -> Config:
    """Return the declaration in ``root/pyproject.toml``; refuse a missing or a bad one."""
    path = root / "pyproject.toml"
    tool = tomllib.loads(path.read_text(encoding="utf-8")).get("tool", {}) if path.is_file() else {}
    table = tool.get("morphobricks", {}).get("benchmark")
    if table is None:
        raise BenchmarkError(f"pyproject.toml has no {TABLE} table")
    unknown = sorted(set(table) - set(Config._fields))
    if unknown:
        raise BenchmarkError(f"{TABLE} has unknown keys: {', '.join(unknown)}")
    for key in ("package", "source", "module"):
        value = table.get(key, Config._field_defaults.get(key))
        if not isinstance(value, str) or not value:
            raise BenchmarkError(f"{TABLE} {key} must be a string")
    libraries = table.get("libraries", [])
    if not isinstance(libraries, list) or not all(isinstance(name, str) for name in libraries):
        raise BenchmarkError(f"{TABLE} libraries must be a list of distribution names")
    config = Config(**{"workloads": {}, **table, "libraries": tuple(libraries)})
    _check_budgets(config)
    _check_workloads(config)
    return config


def _check_workloads(config: Config) -> None:
    """Refuse a workload without a function, or with a value a record may not hold."""
    if not isinstance(config.workloads, dict) or not config.workloads:
        raise BenchmarkError(f"{TABLE} declares no workloads")
    for name, definition in config.workloads.items():
        if not isinstance(definition, dict) or not isinstance(definition.get("make"), str):
            raise BenchmarkError(f'workload {name!r} must be a table with make = "function"')
        try:
            text = json.dumps(definition)
        except TypeError:
            raise BenchmarkError(f"workload {name!r} may not hold a date or a time") from None
        if holds_path(text):
            raise BenchmarkError(f"workload {name!r} may not hold an absolute path")


def _check_budgets(config: Config) -> None:
    """Refuse a budget that is not a positive number, and enforcement that is not decidable."""
    if not isinstance(config.enforce, bool):
        raise BenchmarkError(f"{TABLE} enforce must be true or false")
    if not isinstance(config.budgets, dict) or set(config.budgets) - set(METRICS):
        raise BenchmarkError(f"{TABLE} budgets may name only {', '.join(METRICS)}")
    for name, value in config.budgets.items():
        if _number(value) is None:
            raise BenchmarkError(f"{TABLE} budgets.{name} must be a positive number")
    if config.enforce and not config.budgets:
        raise BenchmarkError(f"{TABLE} enforce = true needs at least one budget")


def _number(value: object) -> float | None:
    """Return a finite positive number, None for anything else (so NaN never passes a budget)."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    try:
        return float(value) if math.isfinite(value) and value > 0 else None
    except OverflowError:  # an integer too large for a float
        return None


def _build(config: Config, name: str, checkout: Path) -> Callable[[], object]:
    """Import the package from ``checkout`` only, build the inputs and return the call."""
    package = importlib.import_module(config.package)
    folder = (checkout / config.source).resolve()
    if not package.__file__ or not Path(package.__file__).resolve().is_relative_to(folder):
        raise BenchmarkError(f"{config.package} was not imported from the measured checkout")
    path = ROOT / config.module
    spec = importlib.util.spec_from_file_location("_benchmark_workloads", path)
    if spec is None or spec.loader is None or not path.is_file():
        raise BenchmarkError("the workload module is not a Python file")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses defined there look their module up
    spec.loader.exec_module(module)
    keys = {k: v for k, v in config.workloads[name].items() if k not in ("make", "version")}
    call = getattr(module, config.workloads[name]["make"])(**keys)
    if not callable(call):
        raise BenchmarkError("the make function must return the call to measure")
    return call


def _child(name: str, checkout: Path, repeats: int, out: Path) -> int:
    """Measure one workload and write its report, or the scrubbed reason of its failure."""

    def failed(kind: type, error: BaseException, trace: TracebackType | None) -> None:
        """Write what the workload raised (the interpreter calls this, then exits with 1)."""
        frames = traceback.extract_tb(trace)
        where = f" ({Path(frames[-1].filename).name}:{frames[-1].lineno})" if frames else ""
        text = scrub(f"{kind.__name__}: {str(error).strip()}") + without_names(where)
        out.write_text(json.dumps({"error": text}), encoding="utf-8")

    sys.excepthook = failed
    config = load_config(ROOT)
    report = measure(_build(config, name, checkout), repeats)
    report["environment"] = environment(config.libraries)
    out.write_text(json.dumps(report), encoding="utf-8")
    return 0


# --- record ------------------------------------------------------------------------------


def _git(checkout: Path, *arguments: str) -> str | None:
    """Return the output of a git command in ``checkout``, None when it fails."""
    try:
        done = subprocess.run(
            ["git", "-C", str(checkout), *arguments], capture_output=True, text=True, check=True
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return done.stdout.strip()


def commit_of(checkout: Path) -> dict[str, object]:
    """Return the commit of a checkout and whether files differ from it (None: not known)."""
    if _git(checkout, "rev-parse", "--show-prefix") != "":  # no git, or a folder inside another one
        return {"sha": None, "dirty": None}
    status = _git(checkout, "status", "--porcelain")
    return {
        "sha": _git(checkout, "rev-parse", "HEAD"),
        "dirty": None if status is None else bool(status),
    }


def run_once(config: Config, name: str, checkout: Path, repeats: int, timeout: float) -> dict:
    """Measure one workload once in a fresh process; return its report or ``{"error": ...}``."""
    paths = [str(checkout / config.source), os.environ.get("PYTHONPATH")]
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, paths))}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        out, log = Path(folder) / "report.json", Path(folder) / "stderr.txt"
        command = [sys.executable, str(Path(__file__).resolve()), "_measure", name]
        status = run_group([*command, str(checkout), str(repeats), str(out)], env, log, timeout)
        if status is None:
            return {"error": f"stopped after {timeout:g} s"}
        report = json.loads(out.read_text(encoding="utf-8")) if out.is_file() else {}
        if "error" in report or (report and status == 0):
            return report
        lines = log.read_text(encoding="utf-8", errors="replace").strip().splitlines()
    last = f": {scrub(lines[-1])}" if lines else ""
    return {"error": f"the process ended with status {status}{last}"}


def _sha(*paths: Path) -> str:
    """Return one hash of the files, line endings read as LF."""
    texts = [path.read_bytes().replace(b"\r\n", b"\n") for path in paths]
    return hashlib.sha256(b"\0".join(texts)).hexdigest()


def _load() -> float | None:
    """Return the machine's load of the last minute, None where the system has none (Windows)."""
    return round(os.getloadavg()[0], 1) if hasattr(os, "getloadavg") else None


def record(
    config: Config, checkouts: Sequence[Path], names: Sequence[str], rounds: int, repeats: int,
    timeout: float = 3600.0,
) -> list[dict]:  # fmt: skip
    """Measure the named workloads in every checkout, the order alternating; return the records."""
    session = uuid.uuid4().hex
    here = Path(__file__).resolve()
    records = [
        {
            "schema": SCHEMA,
            "session": session,
            "commit": commit_of(checkout),
            "tool": _sha(here, here.with_name("benchmark_measure.py")),
            "workload_file": _sha(ROOT / config.module),
            "environment": None,
            "load": [_load()],
            "workloads": {},
        }
        for checkout in checkouts
    ]
    for name in names:
        definition = {"version": 1, **config.workloads[name]}
        for found in records:
            found["workloads"][name] = {"definition": definition, "rounds": []}
        for turn in range(rounds):
            sides = list(zip(checkouts, records, strict=True))
            for checkout, found in sides if turn % 2 == 0 else reversed(sides):
                case = found["workloads"][name]
                if "error" not in case:
                    _add_round(found, case, run_once(config, name, checkout, repeats, timeout))
        for place, found in enumerate(records, 1):
            side = f" [{place}]" if len(records) > 1 else ""
            line = f"{name}{side}: {_summary(found['workloads'][name])}"
            print(line, file=sys.stderr, flush=True)
    for found in records:
        found["load"].append(_load())
    return records


def _add_round(found: dict, case: dict, report: dict) -> None:
    """Add one process's report to a workload, or the reason why the workload failed."""
    now = report.pop("environment", None)
    results = report.pop("results", None)
    if "error" not in report:
        found["environment"] = found["environment"] or now
        if now != found["environment"]:
            report = {"error": "the environment changed during the recording"}
        elif changed_parts(case.setdefault("results", results), results):
            changed = some(changed_parts(case["results"], results))
            report = {"error": f"other results from one process to the next: {changed}"}
    if "error" in report:
        case.pop("results", None)
        case["rounds"] = []
        case["error"] = report["error"]
    else:
        case["rounds"].append(report)


def _summary(case: Mapping) -> str:
    """Return one workload's time, or why it failed."""
    if "error" in case:
        return f"FAILED: {case['error']}"
    return f"{statistics.median(_values(case, 'wall') or [0]):.4g} s"


# --- compare -----------------------------------------------------------------------------


def _values(case: Mapping, metric: str) -> list[float]:
    """Return one number per round (the median of its timed calls); [] when one is missing."""
    found = []
    for one in case["rounds"]:
        value = one.get(metric)
        if metric == "wall":
            calls = [_number(call) for call in value or [None]]
            value = None if None in calls else statistics.median(calls)
        found.append(_number(value))
    return [] if None in found else found


def _unmeasured(old: bool, new: bool, budget: float | None) -> dict[str, object]:
    """Return the verdict on a metric that at least one record lacks (``old``, ``new``: has it)."""
    verdict = "not measured"
    if old or new:
        verdict += f" in the {'new' if old else 'old'} record"
    needed = old or new or budget is not None
    problem = verdict if needed else None
    return {"ratio": None, "verdict": verdict, "problem": problem, "noisy": False}


def judge(old: Sequence[float], new: Sequence[float], budget: float | None) -> dict[str, object]:
    """Compare one metric's rounds: ratio, noise, verdict, and whether a budget is broken.

    ``problem`` is what enforcement refuses: over budget, too few rounds or a budgeted metric that
    was not measured, or, with or without a budget, a metric that only one of the records holds.
    ``noisy`` says that the noise hides whether the budget is kept.
    """
    if not old or not new:
        return _unmeasured(bool(old), bool(new), budget)
    before, after = statistics.median(old), statistics.median(new)
    ratio = after / before
    noise = max((max(old) - min(old)) / before, (max(new) - min(new)) / after)
    problem: str | None = None
    noisy = False
    if min(len(old), len(new)) < MIN_ROUNDS:
        verdict = "too few rounds to tell"
        problem = f"fewer than {MIN_ROUNDS} rounds" if budget is not None else None
    elif max(new) < min(old):
        verdict = "lower"
    else:
        higher = max(old) < min(new)
        verdict = "higher" if higher else "no change beyond noise"
        if budget is not None and higher and ratio > budget:
            problem = f"over budget ({budget:g})"
        elif budget is not None:
            noisy = ratio > budget or noise > budget - 1
    return {"ratio": ratio, "noise": noise, "verdict": verdict, "problem": problem, "noisy": noisy}


def refusals(old: Mapping, new: Mapping) -> list[str]:
    """Return why two records cannot be compared at all (empty: they can)."""
    for title, side in (("old", old), ("new", new)):
        if not side["workloads"]:
            return [f"the {title} record is empty"]
        if all("error" in case for case in side["workloads"].values()):
            return [f"every workload failed in the {title} record"]
        if not side["environment"]:
            return [f"the {title} record names no environment"]
    if old["tool"] != new["tool"]:
        return ["they were made by different versions of this tool: record both again"]
    before, after = old["environment"], new["environment"]
    return [
        f"{key}: {before.get(key)!r} against {after.get(key)!r}"
        for key in dict.fromkeys([*before, *after])
        if key not in before or key not in after or before[key] != after[key]
    ]


def incomparable(old: Mapping | None, new: Mapping | None) -> str:
    """Return why one workload's two results cannot be compared ("" when they can)."""
    if old is None and new is None:
        return "declared, but in neither record"
    if old is None or new is None:
        return f"missing in the {'old' if old is None else 'new'} record"
    for title, side in (("old", old), ("new", new)):
        if "error" in side:
            return f"failed in the {title} record: {side['error']}"
        if not side.get("rounds") or not side.get("results"):
            return f"no measurement in the {title} record"
    before, after = old["definition"], new["definition"]
    other = [key for key in {**before, **after} if before.get(key) != after.get(key)]
    return f"another workload: {', '.join(other)} differs" if other else ""


def _title(name: str, side: Mapping) -> str:
    """Return the line that says which commit a record measured, and how busy the machine was."""
    commit = side["commit"]
    state = {True: " with uncommitted changes", None: " (state not known)"}.get(commit["dirty"], "")
    load = [f"{value:g}" for value in side.get("load", []) if value is not None]
    busy = f", load {' to '.join(load)}" if load else ""
    return f"{name}: {commit['sha'] or 'no commit'}{state}{busy}"


def compare(
    old: Mapping, new: Mapping, config: Config, enforce: bool, only: Sequence[str] = ()
) -> int:
    """Print the comparison of two records and return the exit code."""
    problems = refusals(old, new)
    if problems:
        print("These records cannot be compared:\n  " + "\n  ".join(problems))
        return 2
    print(_title("old", old) + "\n" + _title("new", new))
    if old["session"] != new["session"]:
        print("Recorded separately: a machine that became slower in between looks like a change.")
    if old["workload_file"] != new["workload_file"]:
        print("The workload file differs between the records: check that the inputs are the same.")
    present = [*old["workloads"], *new["workloads"]]
    names = dict.fromkeys(only or [*present, *(config.workloads if enforce else ())])
    found = Findings([], [], [], [], [])
    for name in names:
        _compare_workload(
            name, old["workloads"].get(name), new["workloads"].get(name), config, found
        )
    _print_list("RESULTS CHANGED, look at these before any time", found.changed)
    _print_list("NOT COMPARED", found.refused)
    _print_list("BUDGETS", found.broken)
    _print_list("TOO NOISY TO TELL: repeat on a quiet machine", found.noisy)
    if not found.lines:
        print("No workload could be compared.")
        return 2
    print("\nnew / old (noise: the widest spread of the rounds)\n" + "\n".join(found.lines))
    failed = bool(found.changed or found.refused or found.broken)
    if not enforce:
        print("\nThis is a report: budgets are not enforced.")
        return 0
    return 1 if failed else TOO_NOISY if found.noisy else 0


class Findings(NamedTuple):
    """What a comparison found, as lines of text."""

    changed: list[str]
    refused: list[str]
    broken: list[str]
    noisy: list[str]
    lines: list[str]


def _compare_workload(
    name: str, old: Mapping | None, new: Mapping | None, config: Config, found: Findings
) -> None:
    """Add one workload's changed results, refusal, budgets and ratios to ``found``."""
    reason = incomparable(old, new)
    if reason or old is None or new is None:
        found.refused.append(f"{name}: {reason}")
        return
    parts = changed_parts(old["results"], new["results"])
    if parts:
        found.changed.append(f"{name}: {some(parts)}")
    found.lines.append(name + (" (RESULTS CHANGED)" if parts else ""))
    for metric, title in METRICS.items():
        judged = judge(_values(old, metric), _values(new, metric), config.budgets.get(metric))
        found.lines.append(f"  {title:15} {_row(judged)}")
        if judged["problem"]:
            found.broken.append(f"{name}: {title} {judged['problem']}")
        if judged["noisy"]:
            found.noisy.append(f"{name}: {title}")


def _row(found: Mapping) -> str:
    """Return one metric's ratio, verdict and noise."""
    if found["ratio"] is None:
        return found["verdict"]
    return f"{found['ratio']:6.3f}  {found['verdict']} (noise {found['noise']:.1%})"


def _print_list(title: str, entries: Sequence[str]) -> None:
    """Print a titled list when it holds something."""
    if entries:
        print(f"\n{title} ({len(entries)})\n  " + "\n  ".join(entries))


def read_record(path: Path) -> dict:
    """Return a record; refuse a file of another kind or another schema."""
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError, RecursionError) as error:
        raise BenchmarkError(f"{path.name} cannot be read ({type(error).__name__})") from None
    if not isinstance(found, dict) or found.get("schema") != SCHEMA:
        raise BenchmarkError(f"{path.name} is not a record of schema {SCHEMA}")
    missing = {"session", "commit", "tool", "workload_file", "environment", "workloads"} - set(
        found
    )
    if missing:
        raise BenchmarkError(f"{path.name} is not a whole record: no {', '.join(sorted(missing))}")
    return found


# --- command line ------------------------------------------------------------------------


def _parser() -> argparse.ArgumentParser:
    """Return the command line."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("record", help="measure the workloads and write JSON records")
    one.add_argument("--checkout", nargs=2, action="append", required=True, type=Path,
                     metavar=("FOLDER", "RECORD"), help="what to measure and where to write it; "
                     "give it twice to alternate two checkouts")  # fmt: skip
    one.add_argument("--rounds", type=int, default=5, help="fresh processes per workload")
    one.add_argument("--repeats", type=int, default=3, help="timed calls in each process")
    one.add_argument("--timeout", type=float, default=3600.0, help="seconds for one process")
    two = commands.add_parser("compare", help="compare two records")
    two.add_argument("old", type=Path)
    two.add_argument("new", type=Path)
    two.add_argument("--enforce", action="store_true", help="fail, whatever pyproject.toml says")
    for command in (one, two):
        command.add_argument("--only", nargs="+", default=[], metavar="ID", help="these workloads")
    return parser


def _record_command(config: Config, arguments: argparse.Namespace) -> int:
    """Check the arguments before any measuring, record, and write the files."""
    folders = [folder.resolve() for folder, _ in arguments.checkout]
    outs = [out.resolve() for _, out in arguments.checkout]
    limits = (arguments.rounds, arguments.repeats, arguments.timeout)
    for bad, reason in (
        (len(folders) > 2, "one or two checkouts at a time"),
        (len(set(outs)) < len(outs), "each checkout needs its own record file"),
        (min(limits[:2]) < 1, "--rounds and --repeats are at least 1"),
        (not limits[2] > 0, "--timeout is above 0"),
        (not all(map(Path.is_dir, folders)), "a checkout is not a folder"),
        (not all(out.parent.is_dir() for out in outs), "the folder of a record does not exist"),
        (not (ROOT / config.module).is_file(), f"{config.module} is not a file of this repository"),
    ):
        if bad:
            raise BenchmarkError(reason)
    names = [name for name in config.workloads if not arguments.only or name in arguments.only]
    records = record(config, folders, names, *limits)
    for out, found in zip(outs, records, strict=True):
        out.write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8")
    return int(any("error" in case for found in records for case in found["workloads"].values()))


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line; return the exit code."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["_measure"]:  # one fresh process of record
        name, checkout, repeats, out = argv[1:]
        return _child(name, Path(checkout), int(repeats), Path(out))
    arguments = _parser().parse_args(argv)
    try:
        config = load_config(ROOT)
        unknown = sorted(set(arguments.only) - set(config.workloads))
        if unknown:
            raise BenchmarkError(f"not a declared workload: {', '.join(unknown)}")
        if arguments.command == "record":
            return _record_command(config, arguments)
        enforce = arguments.enforce or config.enforce
        if enforce and not config.budgets:
            raise BenchmarkError("enforcement needs at least one budget")
        old, new = read_record(arguments.old), read_record(arguments.new)
        try:
            return compare(old, new, config, enforce, arguments.only)
        except (LookupError, TypeError, AttributeError, ValueError, ArithmeticError) as error:
            reason = f"a record is damaged ({type(error).__name__})"
            raise BenchmarkError(reason) from error
    except BenchmarkError as error:  # its text is written here and names no folder
        print(f"benchmark_tool.py: {without_names(str(error))}", file=sys.stderr)
        return 2
    except (OSError, tomllib.TOMLDecodeError) as error:
        print(f"benchmark_tool.py: {scrub(str(error))}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
