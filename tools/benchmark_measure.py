"""One process of the shared benchmark tool: measure a call, digest its results, name nobody.

Owned by MorphoBricks-Spec and vendored into each brick beside ``tools/benchmark_tool.py``, the
command, by the Spec's ``tools/vendor_benchmark.py``; pinned in ``tools/benchmark_measure.PIN``.
Never edit a brick's copy: fix the Spec, then re-vendor. Standard library only.
"""

from __future__ import annotations

import dataclasses
import datetime
import decimal
import enum
import gc
import getpass
import hashlib
import importlib.metadata
import os
import platform
import re
import signal
import subprocess
import sys
import time
import tracemalloc
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import NoReturn

ROOT = Path(__file__).resolve().parents[1]
"""The repository root: the vendored file sits in ``<root>/tools/``."""
THREADS = (
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMBA_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
)  # fmt: skip
PLAIN = (int, str, complex, datetime.date, datetime.time, datetime.timedelta, decimal.Decimal)
"""Types whose ``repr`` is exact and the same on every run."""
PART_DEPTH = 3
"""How deep the results are taken apart into named parts."""


class BenchmarkError(Exception):
    """A usage, declaration or record problem (exit code 2)."""


# --- nothing personal in a record or a message -------------------------------------------


def _account() -> str:
    """Return the account's name, "" when the system knows none."""
    try:
        return getpass.getuser()
    except (OSError, KeyError, ImportError):
        return ""


def _personal() -> list[tuple[str, str]]:
    """Return this computer's user and machine names with what replaces them, longest first."""
    users = {os.environ.get(key) for key in ("USER", "USERNAME", "LOGNAME")}
    users |= {_account(), Path(os.path.expanduser("~")).name}
    nodes = {platform.node(), os.environ.get("COMPUTERNAME"), os.environ.get("HOSTNAME")}
    nodes |= {node.split(".")[0] for node in nodes if node}
    found = [(name, "<machine>") for name in nodes if name]
    found += [(name, "<user>") for name in users if name]
    return sorted(found, key=lambda pair: -len(pair[0]))


def without_names(text: str) -> str:
    """Return ``text`` with this computer's user and machine names replaced."""
    for name, instead in _personal():
        # A short name only as a whole word: "al" must not change "equal".
        pattern = re.escape(name) if len(name) > 3 else rf"(?<!\w){re.escape(name)}(?!\w)"
        text = re.sub(pattern, instead, text, flags=re.IGNORECASE)
    return text


def scrub(text: str) -> str:
    """Return the first line of a message, cut at the first word with a slash or backslash.

    Where a path ends cannot be known (it may hold spaces and quotes), so nothing after its start
    is kept.
    """
    line = (text.strip().splitlines() or [""])[0]
    return without_names(re.sub(r"\S*[\\/].*", "<path>", line))[:500]


def holds_path(text: str) -> bool:
    """Return whether ``text`` holds an absolute path, a home folder or a file address."""
    return bool(re.search(r"(?:^|[^\w.])(?:~?[\\/]|[A-Za-z]:[\\/]|file:)", text))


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
    return (
        _library_pieces(value)
        or _plain_pieces(value)
        or _container_pieces(value)
        or _refuse_type(value)
    )


def _refuse_type(value: object) -> NoReturn:
    """Raise TypeError: the text of an unknown value could differ on every run."""
    raise TypeError(
        f"no digest for a result of type {type(value).__module__}.{type(value).__qualname__}: "
        "let the workload return numbers, arrays, tables or the written files"
    )


def _plain_pieces(value: object) -> tuple[str, list[bytes]] | None:
    """Return the pieces of a single value or a path, None for another one."""
    name = type(value).__name__
    if isinstance(value, enum.Enum):
        return f"enum {name}", [(value.name or repr(value.value)).encode()]
    if isinstance(value, float):
        return "float", [value.hex().encode()]
    if isinstance(value, bytes | bytearray):
        return "bytes", [bytes(value)]
    if value is None or isinstance(value, PLAIN):
        return name, [repr(value).encode("utf-8", "surrogatepass")]
    return _file_pieces(value) if isinstance(value, Path) else None


def _container_pieces(value: object) -> tuple[str, list[bytes]] | None:
    """Return the pieces of a dataclass, mapping, sequence or set, None for another value."""
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        fields = [field.name for field in dataclasses.fields(value)]
        parts = [fields, *(getattr(value, field) for field in fields)]
        return f"dataclass {type(value).__name__}", _all(parts)
    if isinstance(value, Mapping):
        return "mapping", _all(part for item in value.items() for part in item)
    if isinstance(value, tuple) and hasattr(value, "_fields"):
        return f"named tuple {type(value).__name__}", _all([value._fields, *value])
    if isinstance(value, list | tuple):
        return "sequence", _all(value)
    if isinstance(value, set | frozenset):
        return "set", sorted(_all(value))
    return None


def _library_pieces(value: object) -> tuple[str, list[bytes]] | None:
    """Return the pieces of a NumPy or pandas value, None for another one.

    Neither is imported here: a value of theirs exists only when the workload imported them.
    """
    pd = sys.modules.get("pandas")
    if pd is not None:
        if isinstance(value, pd.DataFrame):
            children = _children(value) or []
            return "table", _all(part for child in children for part in child)
        if isinstance(value, pd.Series):
            return "column", _all([value.name, str(value.dtype), value.index, value.to_numpy()])
        if isinstance(value, pd.Index):
            return "index", _all([list(value.names), str(value.dtype), value.to_numpy()])
        if value is pd.NA:
            return "missing", []
    return _array_pieces(value)


def _array_pieces(value: object) -> tuple[str, list[bytes]] | None:
    """Return the pieces of a NumPy array or number, None for another value."""
    np = sys.modules.get("numpy")
    if np is None or not isinstance(value, np.ndarray | np.generic):
        return None
    if isinstance(value, np.ma.MaskedArray):
        return "masked array", _all([np.ma.getmaskarray(value), value.filled()])
    array = np.asarray(value)
    head = f"array {array.dtype.str} {array.shape}"
    if array.dtype.names is not None:
        return head, _all([list(array.dtype.names), *(array[name] for name in array.dtype.names)])
    if array.dtype.kind == "c":  # its two halves, so that every NaN is alike there too
        return head, _all([array.real, array.imag])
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


def _key(key: object) -> str:
    """Return a key as part of a name: ``a``, but ``'a.b'`` and ``[1]``, so that none are alike."""
    if isinstance(key, str):
        return key if re.fullmatch(r"[^.#'\"\[\]]+", key) else repr(str(key))
    return f"[{key!r}]"


def _children(value: object) -> list[tuple[str, object]] | None:
    """Return the named parts of a mapping, dataclass, named tuple or table, else None."""
    pd = sys.modules.get("pandas")
    if pd is not None and isinstance(value, pd.DataFrame):
        columns = [
            (_key(name), value.iloc[:, place].reset_index(drop=True))
            for place, name in enumerate(value.columns)
        ]
        return [("[index]", (value.index, list(value.columns.names))), *columns]
    if isinstance(value, Mapping):
        return [(_key(key), item) for key, item in value.items()]
    if isinstance(value, tuple) and hasattr(value, "_fields"):
        return list(zip(value._fields, value, strict=True))
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return [(field.name, getattr(value, field.name)) for field in dataclasses.fields(value)]
    return None


def is_empty(value: object) -> bool:
    """Return whether a result holds nothing to check: None, no rows, or only empty parts."""
    if hasattr(value, "shape"):
        return 0 in value.shape
    if isinstance(value, Path):
        return value.is_dir() and not any(value.iterdir())
    children = _children(value)
    if children is not None:
        return all(is_empty(child) for _, child in children)
    if isinstance(value, list | tuple | set | frozenset):
        return all(is_empty(item) for item in value)
    return value is None or (isinstance(value, str | bytes) and not value)


def result_parts(value: object) -> dict[str, str]:
    """Return a digest per named part (``table.column``), so that a change can be named.

    The digest covers the part's full name: a name that is shortened here still counts.
    """
    found: dict[str, str] = {}

    def add(name: str, item: object, depth: int) -> None:
        """Add ``item``, or its named parts down to ``depth`` levels."""
        children = _children(item) if depth else None
        for key, child in children or []:
            add(f"{name}.{key}" if name else key, child, depth - 1)
        if children:
            return
        shown = "<path>" if holds_path(name) else without_names(name or "result")
        unique, count = shown, 1
        while unique in found:
            count += 1
            unique = f"{shown}#{count}"
        found[unique] = digest((name, item))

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


def some(names: Sequence[str], most: int = 5) -> str:
    """Return the first names of a list and how many more there are."""
    more = f" and {len(names) - most} more" if len(names) > most else ""
    return ", ".join(names[:most]) + more


# --- one process: start it, stop it, measure in it ---------------------------------------


def run_group(
    command: Sequence[str], env: Mapping[str, str], log: Path, timeout: float
) -> int | None:
    """Run ``command`` in its own process group; return its status, None when stopped.

    Whatever ends the wait (the end of the command, the time limit, Ctrl-C, SIGTERM or SIGHUP to
    this process), nothing of the group is left running. On Windows a worker that outlives a
    finished command is not found.
    """
    received: list[int] = []
    process: subprocess.Popen | None = None

    def ended(number: int, _frame: object) -> None:
        """Leave the wait through its clean-up; before the start, only remember the signal."""
        received.append(number)
        if process is not None and len(received) == 1:
            raise SystemExit(128 + number)

    signals = [getattr(signal, name, None) for name in ("SIGTERM", "SIGHUP")]
    # A signal that is ignored (nohup) stays ignored.
    before = {
        n: signal.getsignal(n) for n in signals if n and signal.getsignal(n) != signal.SIG_IGN
    }
    try:
        for number in before:
            signal.signal(number, ended)
        with log.open("wb") as stderr:  # a file: a worker that stays cannot keep a pipe open
            process = subprocess.Popen(
                command, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=stderr, start_new_session=True,
            )  # fmt: skip
        if received:
            raise SystemExit(128 + received[0])
        return process.wait(timeout)
    except subprocess.TimeoutExpired:
        return None
    finally:
        if process is not None:
            _end_group(process)
        for number, handler in before.items():
            signal.signal(number, handler)


def _end_group(process: subprocess.Popen) -> None:
    """Stop what is left of the group of ``process``, which this tool started."""
    running = process.returncode is None
    if sys.platform == "win32":
        if running:
            stop = ["taskkill", "/F", "/T", "/PID", str(process.pid)]
            subprocess.run(stop, capture_output=True, check=False)
    else:
        try:
            # After a normal end, helpers of multiprocessing get a second to finish by themselves.
            # The group's number stays taken as long as it has a member.
            for _ in range(0 if running else 20):
                os.killpg(process.pid, 0)
                time.sleep(0.05)
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):  # macOS: PermissionError when all have ended
            return
        finally:
            process.wait()
    process.wait()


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
        "system": without_names(platform.platform()),
        "machine": platform.machine(),
        "processor": without_names(_processor()),
        "cpus": os.cpu_count(),
        "usable_cpus": len(usable(0)) if usable else None,
        "python": f"{platform.python_implementation()} {platform.python_version()}",
        **{f"library {name}": _version(name) for name in libraries},
        **{name: os.environ.get(name) for name in THREADS},
    }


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
    if is_empty(result):
        raise BenchmarkError("the call returned nothing, so its results cannot be checked")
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
        raise BenchmarkError(f"other results from one call to the next: {some(unstable)}")
    return {"wall": seconds, "traced": traced, "rss": rss, "results": parts}
