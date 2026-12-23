#!/usr/bin/env python3
"""Record the speed and memory of a brick's workloads, and compare two records.

Owned by MorphoBricks-Spec and vendored into each brick as ``tools/benchmark_tool.py`` by the
Spec's ``tools/vendor_benchmark.py``, pinned in ``tools/benchmark_tool.PIN``. Never edit a brick's
copy: fix the Spec, then re-vendor. Standard library only, Python 3.11 or newer::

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
measured. Records hold no path, user name or machine name.

Exit codes of ``record``: 0 done, 1 a workload failed, 2 usage error. Of ``compare``: 0 done,
1 enforced and a workload is over budget, changed, failed, missing or undecided, 2 usage error or
nothing can be compared.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime
import decimal
import enum
import gc
import getpass
import hashlib
import importlib
import importlib.metadata
import importlib.util
import json
import math
import os
import platform
import re
import statistics
import subprocess
import sys
import tempfile
import time
import tomllib
import traceback
import tracemalloc
import uuid
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
"""The repository root: the vendored file sits in ``<root>/tools/``."""
SCHEMA = 1
TABLE = "[tool.morphobricks.benchmark]"
METRICS = {"wall": "time", "traced": "traced memory", "rss": "process memory"}
MIN_ROUNDS = 4
"""Fewer rounds cannot tell a change from noise: with 4 against 4 identical rounds, the two sides
are fully apart by chance in 2 of 70 orders (3%), with 5 against 5 in 2 of 252 (0.8%)."""
THREADS = (
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMBA_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
)  # fmt: skip
PART_DEPTH = 3


class BenchmarkError(Exception):
    """A usage, declaration or record problem (exit code 2)."""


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
    if not isinstance(config.workloads, dict) or not config.workloads:
        raise BenchmarkError(f"{TABLE} declares no workloads")
    for name, definition in config.workloads.items():
        if not isinstance(definition, dict) or not isinstance(definition.get("make"), str):
            raise BenchmarkError(f"workload {name!r} must be a table with make = \"function\"")
    return config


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
    return float(value) if math.isfinite(value) and value > 0 else None


# --- nothing personal in a record or a message -------------------------------------------


def _personal() -> list[tuple[str, str]]:
    """Return this computer's user and machine names with what replaces them, longest first."""
    users = {os.environ.get(key) for key in ("USER", "USERNAME", "LOGNAME")}
    try:
        users |= {getpass.getuser(), Path.home().name}
    except (OSError, KeyError, ImportError, RuntimeError):  # no such account, no home folder
        pass
    nodes = {platform.node(), os.environ.get("COMPUTERNAME"), os.environ.get("HOSTNAME")}
    nodes |= {node.split(".")[0] for node in nodes if node}
    found = [(name, "<machine>") for name in nodes if name]
    found += [(name, "<user>") for name in users if name]
    return sorted(found, key=lambda pair: -len(pair[0]))


_START = r"(?:[A-Za-z]:[\\/]|\\\\|/)"
_QUOTED = re.compile(rf"(['\"`]){_START}[^'\"`\n]*?([^'\"`\n\\/]*)[\\/]*\1")
_BARE = re.compile(rf"(?<![\w.\\/>]){_START}(?:[^\s'\"`:;,()<>|\\/]+[\\/]+)*")


def scrub(text: str, folders: Sequence[Path] = ()) -> str:
    """Return ``text`` without folders, user names and machine names; file names stay.

    A quoted absolute path is cut to its last part, then ``folders``, the home and the temporary
    folder are removed (they may hold spaces), then the folders of any other absolute path.
    """
    text = _QUOTED.sub(r"\1\2\1", text)
    known = {str(folder) for folder in (*folders, ROOT, tempfile.gettempdir(), sys.prefix)}
    try:
        known.add(str(Path.home()))
    except RuntimeError:  # no home folder
        pass
    for folder in sorted(known, key=len, reverse=True):
        if len(folder) > 3:  # never "/" or "C:\"
            text = text.replace(folder, "<folder>")
    text = _BARE.sub("", text)
    for name, instead in _personal():
        # A short name only as a whole word: "al" must not change "equal".
        pattern = re.escape(name) if len(name) > 3 else rf"(?<!\w){re.escape(name)}(?!\w)"
        text = re.sub(pattern, instead, text, flags=re.IGNORECASE)
    return text


# --- the results: a digest that is the same for the same values --------------------------


def digest(value: object) -> str:
    """Return the SHA-256 of a result, exact to the last bit, with every NaN alike.

    Numbers, text, arrays, tables, dataclasses, mappings (in their order), sequences, sets, dates
    and enum members. A ``Path`` stands for the content of that file or folder. Anything else is
    refused: its text could hold a memory address, and would differ on every run.
    """
    kind, pieces = _pieces(value)
    sha = hashlib.sha256(kind.encode())
    for piece in pieces:
        sha.update(b"%d:" % len(piece))
        sha.update(piece)
    return sha.hexdigest()


def _all(values: object) -> list[bytes]:
    """Return the digests of several values."""
    return [digest(value).encode() for value in values]  # type: ignore[attr-defined]


def _pieces(value: object) -> tuple[str, list[bytes]]:
    """Return the kind of a value and the bytes that define it."""
    name = type(value).__name__
    library = _library_pieces(value)
    if library is not None:
        return library
    if isinstance(value, enum.Enum):
        return f"enum {name}", [value.name.encode() if value.name else repr(value.value).encode()]
    if isinstance(value, float):
        return "float", [value.hex().encode()]
    if isinstance(value, bytes | bytearray):
        return "bytes", [bytes(value)]
    plain = (int, str, complex, datetime.date, datetime.time, datetime.timedelta, decimal.Decimal)
    if value is None or isinstance(value, plain):
        return name, [repr(value).encode("utf-8", "surrogatepass")]
    if isinstance(value, Path):
        return _file_pieces(value)
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        fields = [field.name for field in dataclasses.fields(value)]
        return f"dataclass {name}", _all([fields, *(getattr(value, field) for field in fields)])
    if isinstance(value, Mapping):
        return "mapping", _all(part for item in value.items() for part in item)
    if isinstance(value, list | tuple):
        return "sequence", _all(value)
    if isinstance(value, set | frozenset):
        return "set", sorted(_all(value))
    raise TypeError(
        f"no digest for a result of type {type(value).__module__}.{type(value).__qualname__}: "
        "let the workload return numbers, arrays, tables or the written files"
    )


def _library_pieces(value: object) -> tuple[str, list[bytes]] | None:
    """Return the pieces of a NumPy or pandas value, None for another one.

    Neither is imported here: a value of theirs exists only when the workload imported them.
    """
    pd, np = sys.modules.get("pandas"), sys.modules.get("numpy")
    if pd is not None:
        if isinstance(value, pd.DataFrame):
            children = _children(value) or []
            return "table", _all(part for child in children for part in child)
        if isinstance(value, pd.Series | pd.Index):
            return "column", _all([str(value.dtype), value.to_numpy()])
        if value is pd.NA:
            return "missing", []
    if np is None or not isinstance(value, np.ndarray | np.generic):
        return None
    if isinstance(value, np.ma.MaskedArray):
        return "masked array", _all([np.ma.getmaskarray(value), value.filled()])
    array = np.asarray(value)
    layout = array.dtype.str if array.dtype.names is None else repr(array.dtype.descr)
    head = f"array {layout} {array.shape}"
    if array.dtype.hasobject or array.dtype.kind == "T":
        return head, _all(array.ravel().tolist())
    if array.dtype.kind == "f" and np.isnan(array).any():
        array = np.where(np.isnan(array), np.array(np.nan, array.dtype), array).astype(array.dtype)
    return head, [array.tobytes()]


def _file_pieces(path: Path) -> tuple[str, list[bytes]]:
    """Return the content of a file, or the names and contents below a folder."""
    if not path.is_dir():
        return "file", [hashlib.sha256(path.read_bytes()).digest()]
    files = sorted(item for item in path.rglob("*") if item.is_file())
    return "folder", _all(
        part for item in files for part in (item.relative_to(path).as_posix(), item)
    )


def _children(value: object) -> list[tuple[str, object]] | None:
    """Return the named parts of a mapping, dataclass or table, None for another value."""
    pd = sys.modules.get("pandas")
    if pd is not None and isinstance(value, pd.DataFrame):
        columns = [
            (str(name), value.iloc[:, place].reset_index(drop=True))
            for place, name in enumerate(value.columns)
        ]
        return [("[index]", value.index), *columns]
    if isinstance(value, Mapping):
        return [(key if isinstance(key, str) else repr(key), item) for key, item in value.items()]
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return [(field.name, getattr(value, field.name)) for field in dataclasses.fields(value)]
    return None


def result_parts(value: object) -> dict[str, str]:
    """Return a digest per named part (``table.column``), so that a change can be named."""
    found: dict[str, str] = {}

    def add(name: str, item: object, depth: int) -> None:
        children = _children(item) if depth else None
        if not children:
            name = scrub(name or "result")
            used = sum(1 for other in found if other == name or other.startswith(f"{name}#"))
            found[f"{name}#{used + 1}" if used else name] = digest(item)
            return
        for key, child in children:
            add(f"{name}.{key}" if name else key, child, depth - 1)

    add("", value, PART_DEPTH)
    return found


def changed_parts(old: Mapping[str, str], new: Mapping[str, str]) -> list[str]:
    """Return the parts whose values, presence or order differ."""
    found = [name for name in old if name in new and old[name] != new[name]]
    found += [f"{name} (gone)" for name in old if name not in new]
    found += [f"{name} (added)" for name in new if name not in old]
    if not found and list(old) != list(new):
        found.append("(the order of the parts)")
    return found


# --- one process: measure one workload ---------------------------------------------------


def peak_rss(status: Path = Path("/proc/self/status")) -> int | None:
    """Return this process's own peak resident memory in bytes, None where it is not known.

    Linux: ``VmHWM``, because ``ru_maxrss`` there can carry the peak of the starting process.
    macOS: ``ru_maxrss``. Windows: ``PeakWorkingSetSize``.
    """
    if sys.platform == "win32":
        return _windows_peak()
    if sys.platform == "darwin":
        import resource

        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    try:
        found = re.search(r"^VmHWM:\s+(\d+) kB", status.read_text(encoding="ascii"), re.MULTILINE)
    except (OSError, UnicodeDecodeError):
        return None
    return int(found[1]) * 1024 if found else None


def _windows_peak() -> int | None:
    """Return the peak working set of this process (Windows), None when the call fails."""
    import ctypes
    from ctypes import wintypes

    sizes = (
        "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
        "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage",
        "PeakPagefileUsage",
    )  # fmt: skip

    class Counters(ctypes.Structure):
        """``PROCESS_MEMORY_COUNTERS``."""

        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in sizes
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined]
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE  # pointer-sized: must be declared
    read = kernel32.K32GetProcessMemoryInfo
    read.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    read.restype = wintypes.BOOL
    counters = Counters(cb=ctypes.sizeof(Counters))
    if not read(kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        return None
    return counters.PeakWorkingSetSize or None


def _processor() -> str:
    """Return the processor's model name, as the system gives it."""
    try:
        if sys.platform == "darwin":
            command = ["/usr/sbin/sysctl", "-n", "machdep.cpu.brand_string"]
            done = subprocess.run(command, capture_output=True, text=True, check=True)
            return done.stdout.strip()
        text = Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace")
    except (OSError, subprocess.CalledProcessError):
        return platform.processor() or platform.machine()
    found = re.search(r"^model name\s*:\s*(.+)$", text, re.MULTILINE)
    return found[1].strip() if found else platform.processor() or platform.machine()


def _version(name: str) -> str | None:
    """Return an installed distribution's version, None when it is not installed."""
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def environment(libraries: Sequence[str]) -> dict[str, object]:
    """Return everything that must be equal before two records are compared."""
    usable = getattr(os, "sched_getaffinity", None)
    return {
        "system": scrub(platform.platform()),
        "machine": platform.machine(),
        "processor": scrub(_processor()),
        "cpus": os.cpu_count(),
        "usable_cpus": len(usable(0)) if usable else None,
        "python": f"{platform.python_implementation()} {platform.python_version()}",
        **{f"library {name}": _version(name) for name in libraries},
        **{name: os.environ.get(name) for name in THREADS},
    }


def _build(config: Config, name: str, checkout: Path) -> Callable[[], object]:
    """Import the package from ``checkout`` only, build the inputs and return the call."""
    package = importlib.import_module(config.package)
    folder = (checkout / config.source).resolve()
    if not package.__file__ or not Path(package.__file__).resolve().is_relative_to(folder):
        raise BenchmarkError(f"{config.package} was not imported from the measured checkout")
    path = ROOT / config.module
    spec = importlib.util.spec_from_file_location("_benchmark_workloads", path)
    if spec is None or spec.loader is None or not path.is_file():
        raise BenchmarkError(f"{config.module} is not a Python file of this repository")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses defined there look their module up
    spec.loader.exec_module(module)
    keys = {k: v for k, v in config.workloads[name].items() if k not in ("make", "version")}
    call = getattr(module, config.workloads[name]["make"])(**keys)
    if not callable(call):
        raise BenchmarkError("the make function must return the call to measure")
    return call


def measure(call: Callable[[], object], repeats: int) -> dict[str, object]:
    """Measure ``call`` in this process and return its times, peaks and result digests.

    The digests are computed after the timed calls and after the process peak is read, so that
    neither contains them. A call that gives other results the second time is refused.
    """
    call()
    seconds = []
    result = None
    for _ in range(repeats):
        result = None  # freed before the clock starts
        gc.collect()
        start = time.perf_counter()
        result = call()
        seconds.append(time.perf_counter() - start)
    rss = peak_rss()
    parts = result_parts(result)
    result = None
    gc.collect()
    tracemalloc.start()
    try:
        result = call()
        traced = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    unstable = changed_parts(parts, result_parts(result))
    if unstable:
        raise BenchmarkError(f"other results from one call to the next: {_some(unstable)}")
    return {"wall": seconds, "traced": traced, "rss": rss, "results": parts}


def _child(name: str, checkout: Path, repeats: int, out: Path) -> int:
    """Measure one workload and write its report, or the scrubbed reason of its failure."""
    report: dict[str, object]
    try:
        config = load_config(ROOT)
        report = measure(_build(config, name, checkout), repeats)
        report["environment"] = environment(config.libraries)
    except KeyboardInterrupt:
        raise
    except BaseException as error:  # noqa: BLE001 - reported, whatever the workload raised
        frames = traceback.extract_tb(error.__traceback__)
        where = f" ({Path(frames[-1].filename).name}:{frames[-1].lineno})" if frames else ""
        text = " ".join(str(error).split())
        text = scrub(f"{type(error).__name__}: {text}", [checkout])[:500]
        report = {"error": text + scrub(where)}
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
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "report.json"
        command = [sys.executable, str(Path(__file__).resolve()), "_measure", name]
        command += [str(checkout), str(repeats), str(out)]
        try:
            done = subprocess.run(
                command, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE, timeout=timeout, check=False,
            )  # fmt: skip
        except subprocess.TimeoutExpired:
            return {"error": f"stopped after {timeout:g} s"}
        if done.returncode == 0 and out.is_file():
            return json.loads(out.read_text(encoding="utf-8"))
    lines = done.stderr.decode("utf-8", "replace").strip().splitlines()
    last = ": " + scrub(lines[-1], [checkout])[:500] if lines else ""
    return {"error": f"the process ended with status {done.returncode}{last}"}


def _load() -> float | None:
    """Return the machine's load of the last minute, None where the system has none (Windows)."""
    return round(os.getloadavg()[0], 1) if hasattr(os, "getloadavg") else None


def record(
    config: Config, checkouts: Sequence[Path], names: Sequence[str], rounds: int, repeats: int,
    timeout: float = 3600.0,
) -> list[dict]:  # fmt: skip
    """Measure the named workloads in every checkout, the order alternating; return the records."""
    session = uuid.uuid4().hex
    source = (ROOT / config.module).read_bytes().replace(b"\r\n", b"\n")
    records = [
        {
            "schema": SCHEMA,
            "session": session,
            "commit": commit_of(checkout),
            "workload_file": hashlib.sha256(source).hexdigest(),
            "environment": None,
            "load": [_load()],
            "workloads": {},
        }
        for checkout in checkouts
    ]
    for name in names:
        definition = {
            key: scrub(value) if isinstance(value, str) else value
            for key, value in {"version": 1, **config.workloads[name]}.items()
        }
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
            changed = _some(changed_parts(case["results"], results))
            report = {"error": f"other results from one process to the next: {changed}"}
    if "error" in report:
        case.pop("results", None)
        case["rounds"] = []
        case["error"] = report["error"]
    else:
        case["rounds"].append(report)


def _some(names: Sequence[str], most: int = 5) -> str:
    """Return the first names of a list and how many more there are."""
    more = f" and {len(names) - most} more" if len(names) > most else ""
    return ", ".join(names[:most]) + more


def _summary(case: Mapping) -> str:
    """Return one workload's result in a few words."""
    if "error" in case:
        return f"FAILED: {case['error']}"
    shown = []
    for metric in METRICS:
        values = _values(case, metric)
        text = "not measured"
        if values:
            middle = statistics.median(values)
            text = f"{middle:.4g} s" if metric == "wall" else f"{middle / 2**20:.1f} MiB"
        shown.append(f"{METRICS[metric]} {text}")
    return ", ".join(shown)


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


def judge(old: Sequence[float], new: Sequence[float], budget: float | None) -> dict[str, object]:
    """Compare one metric's rounds: ratio, noise, verdict, and whether a budget is broken.

    ``problem`` is what enforcement refuses: over budget, or a budget that cannot be decided
    (not measured, too few rounds, or over budget with overlapping rounds).
    """
    if not old or not new:
        return {"ratio": None, "verdict": "not measured", "problem": budget and "not measured"}
    before, after = statistics.median(old), statistics.median(new)
    ratio = after / before
    noise = max((max(old) - min(old)) / before, (max(new) - min(new)) / after)
    over = budget is not None and ratio > budget
    problem: str | None = None
    if min(len(old), len(new)) < MIN_ROUNDS:
        verdict = "too few rounds to tell"
        problem = f"fewer than {MIN_ROUNDS} rounds" if budget is not None else None
    elif max(old) < min(new):
        verdict = "higher"
        problem = f"over budget ({budget:g})" if over else None
    elif max(new) < min(old):
        verdict = "lower"
    else:
        verdict = "no change beyond noise"
        problem = f"over budget ({budget:g}) but within the noise: undecided" if over else None
    return {"ratio": ratio, "noise": noise, "verdict": verdict, "problem": problem}


def refusals(old: Mapping, new: Mapping) -> list[str]:
    """Return why two records cannot be compared at all (empty: they can)."""
    for title, side in (("old", old), ("new", new)):
        if not side["workloads"]:
            return [f"the {title} record is empty"]
        if all("error" in case for case in side["workloads"].values()):
            return [f"every workload failed in the {title} record"]
        if not side["environment"]:
            return [f"the {title} record names no environment"]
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
    names = list(dict.fromkeys(only or [*present, *(config.workloads if enforce else ())]))
    refused, changed, broken, lines = [], [], [], []
    for name in names:
        before, after = old["workloads"].get(name), new["workloads"].get(name)
        reason = incomparable(before, after)
        if reason:
            refused.append(f"{name}: {reason}")
            continue
        parts = changed_parts(before["results"], after["results"])
        if parts:
            changed.append(f"{name}: {_some(parts)}")
        lines.append(name + (" (RESULTS CHANGED)" if parts else ""))
        for metric, title in METRICS.items():
            values = (_values(before, metric), _values(after, metric))
            found = judge(*values, config.budgets.get(metric))
            lines.append(f"  {title:15} {_row(found)}")
            if found["problem"]:
                broken.append(f"{name}: {title} {found['problem']}")
    _print_list("RESULTS CHANGED, look at these before any time", changed)
    _print_list("NOT COMPARED", refused)
    _print_list("BUDGETS", broken)
    if not lines:
        print("No workload could be compared.")
        return 2
    print("\nnew / old (noise: the widest spread of the rounds)\n" + "\n".join(lines))
    failed = bool(changed or refused or broken)
    if failed and not enforce:
        print("\nThis is a report, not a failure: budgets are not enforced.")
    return int(failed and enforce)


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
    except (ValueError, OSError) as error:
        raise BenchmarkError(f"{path.name} cannot be read ({type(error).__name__})") from None
    if not isinstance(found, dict) or found.get("schema") != SCHEMA:
        raise BenchmarkError(f"{path.name} is not a record of schema {SCHEMA}")
    missing = {"session", "commit", "workload_file", "environment", "workloads"} - set(found)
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
    if len(folders) > 2 or len(set(outs)) < len(outs):
        raise BenchmarkError("one or two checkouts, each with its own record file")
    if arguments.rounds < 1 or arguments.repeats < 1 or not arguments.timeout > 0:
        raise BenchmarkError("--rounds and --repeats are at least 1, --timeout is above 0")
    if not all(folder.is_dir() for folder in folders):
        raise BenchmarkError("a checkout is not a folder")
    if not all(out.parent.is_dir() for out in outs):
        raise BenchmarkError("the folder of a record does not exist")
    if not (ROOT / config.module).is_file():
        raise BenchmarkError(f"{config.module} is not a file of this repository")
    names = [name for name in config.workloads if not arguments.only or name in arguments.only]
    records = record(config, folders, names, arguments.rounds, arguments.repeats, arguments.timeout)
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
        except (KeyError, TypeError, AttributeError) as error:
            reason = f"a record is damaged ({type(error).__name__})"
            raise BenchmarkError(reason) from error
    except (BenchmarkError, OSError, tomllib.TOMLDecodeError) as error:
        print(f"benchmark_tool.py: {scrub(str(error))}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
