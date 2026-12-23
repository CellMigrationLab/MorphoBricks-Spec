"""Runs a script and times every call of a brick's functions (started by ``tools/time_calls.py``).

    python timed.py SETTINGS.json SCRIPT [ARGUMENTS]

Standard library only: it runs in the brick's environment. Each call keeps its parent, its start, its seconds, the
memory held before and after, and a fingerprint of what went in and what came out. The time spent on fingerprints is
taken off every call that was open meanwhile.

A fingerprint lives as long as the run. It is of the **values** of numbers, texts, arrays, containers and dataclasses.
Any other object is itself: the same object is the same input, whatever changed inside it. An array or dataclass given again is not read again
either, so a change made in place shows only in the result, which is always read. What cannot be told apart is never
called equal.
"""

import dataclasses
import hashlib
import itertools
import json
import re
import runpy
import sys
import threading
import time
import weakref

MOST_CALLS = 200_000
WORTH = 1.0, 20  # a function is only timed once its fingerprints took this many seconds and times its own
MOST_ITEMS = 1_000
_GENERATOR, _OPTIMIZED = 0x20 | 0x80 | 0x200, 0x1  # code flags


class Fingerprints:
    """Texts that are equal only for equal values (module docstring)."""

    def __init__(self):
        self.known, self.serial = {}, itertools.count()

    def _remembered(self, value) -> str | None:
        found = self.known.get(id(value))
        return found[1] if found is not None and found[0]() is value else None

    def _remember(self, value, text: str) -> str:
        try:
            self.known[id(value)] = (weakref.ref(value), text)
        except TypeError:  # an object without weak references: its id may be used again
            pass
        return text

    def _itself(self, value) -> str:
        """The same text for the same living object; a new one each time when that cannot be known."""
        return self._remembered(value) or self._remember(value, f"{type(value).__qualname__}#{next(self.serial)}")

    def of(self, value, fresh: bool = False, depth: int = 0) -> str:
        """``fresh`` reads the values again; without it an array or dataclass seen before keeps its text."""
        if value is None or isinstance(value, (bool, int, float, complex, str, bytes)):
            text = repr(value)
            return text if len(text) < 200 else hashlib.sha256(text.encode()).hexdigest()

        def each(values) -> list[str]:
            return [self.of(v, fresh, depth + 1) for v in values]

        small = depth <= 6 and isinstance(value, (tuple, list, set, frozenset, dict)) and len(value) <= MOST_ITEMS
        if small and isinstance(value, dict):
            return f"dict({','.join(map(':'.join, zip(each(value), each(value.values()), strict=True)))})"
        if small:
            parts = each(value)
            return f"{type(value).__name__}({','.join(sorted(parts) if isinstance(value, (set, frozenset)) else parts)})"
        if not fresh and (text := self._remembered(value)):
            return text
        if all(hasattr(value, name) for name in ("tobytes", "dtype", "shape")):  # an array, NumPy not imported here
            if "O" not in str(value.dtype) and "object" not in str(value.dtype):
                return self._remember(value, f"{value.dtype}{value.shape}{hash(value.tobytes())}")
        elif depth <= 6 and dataclasses.is_dataclass(value) and not isinstance(value, type):
            parts = each(getattr(value, f.name, None) for f in dataclasses.fields(value))
            return self._remember(value, f"{type(value).__qualname__}({hash(','.join(parts))})")
        return self._itself(value)


class Recorder:
    """The open calls of every thread and the finished ones."""

    def __init__(self, inside: str, under: list | None, memory: bool):
        self.inside, self.under, self.memory = re.compile(inside), under, memory
        self.known, self.prints, self.lock = {}, Fingerprints(), threading.Lock()
        self.local, self.calls, self.functions, self.cost = threading.local(), [], {}, {}
        self.lost = self.elsewhere = self.active = 0  # active: open calls of ``under``, over all threads
        if memory:
            import tracemalloc

            self.held = lambda: tracemalloc.get_traced_memory()[0]
            tracemalloc.start()
        else:
            self.held = lambda: None

    def ours(self, code) -> bool:
        found = self.known.get(code)
        if found is None:
            found = self.known[code] = bool(
                self.inside.match(code.co_filename) and code.co_flags & _OPTIMIZED and not code.co_flags & _GENERATOR
                and code.co_name[0] != "<" and code.co_name not in ("__del__", "__annotate__"))
        return found

    def _state(self):
        if not hasattr(self.local, "open"):
            self.local.open, self.local.spent, self.local.busy = [], 0.0, False
        return self.local

    def started(self, code, _offset):
        if not self.ours(code):
            return sys.monitoring.DISABLE
        begin, state = time.perf_counter(), self._state()
        if state.busy:  # a property of the brick, read for a fingerprint
            return None
        if not state.open and self.under and not (
                code.co_qualname == self.under[1] and code.co_filename.endswith(tuple(self.under[0]))):
            if self.active:  # another thread is inside ``under`` now; this call may be its work
                with self.lock:
                    self.elsewhere += 1
            return None
        number = self.functions.setdefault(code, len(self.functions))
        cost = self.cost.setdefault(number, [0.0, 0.0])  # seconds of its fingerprints, its own seconds
        given = None
        if cost[0] < WORTH[0] or cost[0] < WORTH[1] * cost[1]:
            names = code.co_argcount + code.co_kwonlyargcount + bool(code.co_flags & 4) + bool(code.co_flags & 8)
            local, state.busy = sys._getframe(1).f_locals, True
            try:
                given = ";".join(self.prints.of(local[n]) if n in local else "?" for n in code.co_varnames[:names])
            finally:
                state.busy = False
        with self.lock:
            self.active += not state.open
            place = len(self.calls)
            if place < MOST_CALLS:
                self.calls.append(None)
            else:
                place, self.lost = -1, self.lost + 1
        held, now = self.held(), time.perf_counter()
        state.spent += now - begin
        cost[0] += now - begin
        parent = state.open[-1][0] if state.open else -1
        state.open.append((place, code, number, parent, now, state.spent, given, held))
        return None

    def ended(self, code, result, raised: bool) -> None:
        now, state = time.perf_counter(), self._state()
        if state.busy or not state.open or state.open[-1][1] is not code:
            return
        place, _, number, parent, start, spent, given, held = state.open.pop()
        seconds, after, came = now - start - (state.spent - spent), self.held(), None
        if not state.open:
            with self.lock:
                self.active -= 1
        if given is not None and not raised:
            state.busy = True
            try:
                came = self.prints.of(result, fresh=True)
            finally:
                state.busy = False
        same = None if came is None else hashlib.sha256(f"{given}>{came}".encode()).hexdigest()[:16]
        if place >= 0:
            self.calls[place] = [parent, number, start - spent, max(seconds, 0.0), same, held, after]
        took = time.perf_counter() - now
        state.spent += took
        self.cost[number][0] += took
        self.cost[number][1] += seconds

    def attach(self) -> None:
        monitoring = sys.monitoring
        events, tool = monitoring.events, next(n for n in (4, 3) if monitoring.get_tool(n) is None)
        monitoring.use_tool_id(tool, "morphobricks times")

        def returned(code, _offset, value):
            if not self.ours(code):
                return monitoring.DISABLE
            self.ended(code, value, False)
            return None

        def unwound(code, _offset, _error):
            if self.ours(code):
                self.ended(code, None, True)

        monitoring.register_callback(tool, events.PY_START, self.started)
        monitoring.register_callback(tool, events.PY_RETURN, returned)
        monitoring.register_callback(tool, events.PY_UNWIND, unwound)
        monitoring.set_events(tool, events.PY_START | events.PY_RETURN | events.PY_UNWIND)
        self.stop = lambda: monitoring.set_events(tool, 0)


def main() -> None:
    settings, script, *arguments = sys.argv[1:]
    with open(settings, encoding="utf-8") as file:
        asked = json.load(file)
    sys.argv, sys.path[0] = [script, *arguments], asked["folder"]
    recorder = Recorder(asked["inside"], asked["under"], asked["memory"])
    recorder.attach()
    try:
        runpy.run_path(script, run_name="__main__")
    finally:
        recorder.stop()
        functions = [[code.co_filename, code.co_qualname] for code in recorder.functions]
        with open(asked["out"], "w", encoding="utf-8") as file:
            json.dump({"functions": functions, "calls": recorder.calls, "lost": recorder.lost, "elsewhere": recorder.elsewhere,
                       "only_timed": [n for n, c in recorder.cost.items()
                                      if c[0] >= WORTH[0] and c[0] >= WORTH[1] * c[1]]}, file)


if __name__ == "__main__":
    main()
