"""Writes the calls between functions of the bricks while a program runs (``tools/record_calls.py``).

Python imports a ``sitecustomize`` module at start, from any folder of ``PYTHONPATH``: that is how every worker
and subprocess of a test run records too. It does nothing unless ``MORPHOBRICKS_CALLS`` names an existing folder.

Each new pair is written at once, so a process that is killed keeps what it saw. A line is
``C <direct 1/0> <caller file> <caller name> <file> <name>`` or ``L <file> <line>``, separated by tabs. Direct
means that no Python code from outside the bricks stood between the two (``sorted`` and the like are not seen).
"""

import os
import re
import sys


def _start(folder: str, roots: str) -> None:
    root, *packages = roots.split(os.pathsep)
    inside = re.compile(rf"{re.escape(root)}/(?!.*/site-packages/)|.*/site-packages/(?:{'|'.join(packages)})/")
    monitoring, optimized = sys.monitoring, 0x1  # CO_OPTIMIZED: a function's code, not a module's or class's body
    events, disable, frame = monitoring.events, monitoring.DISABLE, sys._getframe
    out = os.open(os.path.join(folder, f"{os.getpid()}-{os.urandom(4).hex()}.tsv"),
                  os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    known, seen = {}, set()

    def ours(code) -> bool:
        found = known.get(code)
        if found is None:
            found = known[code] = bool(inside.match(code.co_filename))
        return found

    def write(*parts) -> None:
        try:
            os.write(out, ("\t".join(map(str, parts)) + "\n").encode("utf-8", "replace"))
        except OSError:  # a program may close files it did not open
            pass

    def started(code, offset):
        if not ours(code) or not code.co_flags & optimized or code.co_name[0] == "<" or code.co_name == "__del__":
            return disable
        caller, direct = frame(1).f_back, 1
        while caller is not None and not ours(caller.f_code):
            caller, direct = caller.f_back, 0
        if caller is not None:
            pair = (caller.f_code, code, direct)
            if pair not in seen:
                seen.add(pair)
                write("C", direct, caller.f_code.co_filename, caller.f_code.co_qualname, code.co_filename,
                      code.co_qualname)
        return None

    def line(code, number):
        if ours(code):
            write("L", code.co_filename, number)
        return disable

    tool = next(n for n in (4, 3) if monitoring.get_tool(n) is None)
    monitoring.use_tool_id(tool, "morphobricks calls")
    monitoring.register_callback(tool, events.PY_START, started)
    monitoring.register_callback(tool, events.LINE, line)
    monitoring.set_events(tool, events.PY_START | events.LINE)


if os.path.isdir(os.environ.get("MORPHOBRICKS_CALLS", "")) and hasattr(sys, "monitoring"):
    _start(os.environ["MORPHOBRICKS_CALLS"], os.environ["MORPHOBRICKS_CALLS_OF"])
