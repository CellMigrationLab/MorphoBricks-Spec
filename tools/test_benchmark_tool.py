"""The shared benchmark tool, its vendor tool and the brick template ``test_benchmark_pin.py``.

Run with ``python -I -m pytest tools/test_benchmark_tool.py`` from a Spec git checkout. Every
recording is of a tiny brick made here; no test depends on how fast the machine is.
"""

from __future__ import annotations

import contextlib
import dataclasses
import enum
import getpass
import io
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import benchmark_measure as bm  # noqa: E402
import benchmark_tool as bt  # noqa: E402
import vendor_benchmark as vb  # noqa: E402

TABLE = """
[tool.morphobricks.benchmark]
package = "tinybrick"
libraries = ["numpy"]
[tool.morphobricks.benchmark.budgets]
wall = 1.25
traced = 1.05
rss = 1.10
[tool.morphobricks.benchmark.workloads]
"""
WORKLOADS = '''
import os
import sys
from pathlib import Path
import tinybrick

def numbers(size):
    return lambda: {"table": {"a": tinybrick.work(size), "b": 1}}

def fails():
    raise ValueError(f"no file {Path.home() / 'my data' / 'x.tif'} in {Path(__file__).parent}")

def dies():
    print("lost at " + str(Path.home() / "secret" / "y.tif"), file=sys.stderr, flush=True)
    os._exit(7)

def leaves():
    raise SystemExit(0)

def unstable():
    calls = []
    def call():
        calls.append(0)
        return {"same": 1, "count": len(calls)}
    return call

def per_process():
    return lambda: os.getpid()

def slow():
    import time
    return lambda: time.sleep(60)

def noisy():
    print("text on standard output")
    return lambda: 1
'''


def quiet(call, *args, **keys) -> tuple[object, str]:
    """Run ``call``; return its result and everything it printed."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        found = call(*args, **keys)
    return found, out.getvalue()


def case(wall=(1.0, 1.01, 1.02, 1.03, 1.04), traced=100, rss=1000, results=None) -> dict:
    """Return one workload's result as a record holds it."""
    return {
        "definition": {"version": 1, "make": "numbers", "size": 5},
        "rounds": [{"wall": [value], "traced": traced, "rss": rss} for value in wall],
        "results": results or {"t.a": "aa", "t.b": "bb"},
    }


def record(session: str = "s", **cases: dict) -> dict:
    """Return a whole record."""
    return {
        "schema": bt.SCHEMA, "session": session, "commit": {"sha": "abc", "dirty": False},
        "workload_file": "f", "environment": {"python": "3.13", "processor": "one"},
        "load": [1.0, None], "workloads": cases,
    }  # fmt: skip


def config(**keys) -> bt.Config:
    """Return a declaration with the workload ``w`` and three budgets."""
    budgets = {"wall": 1.25, "traced": 1.05, "rss": 1.10}
    return bt.Config(**{"package": "p", "workloads": {"w": {"make": "m"}}, "budgets": budgets, **keys})


class Brick:
    """A temporary brick with the tool as it is in the working tree."""

    def __init__(self, workloads: str) -> None:
        self.root = Path(tempfile.mkdtemp()).resolve()
        (self.root / "tools").mkdir()
        for name in ("benchmark_tool.py", "benchmark_measure.py"):
            shutil.copy(TOOLS / name, self.root / "tools")
        (self.root / "tools" / "benchmark_workloads.py").write_text(WORKLOADS, encoding="utf-8")
        (self.root / "pyproject.toml").write_text(TABLE + workloads, encoding="utf-8")
        self.checkout("", "return list(range(size))")

    def checkout(self, name: str, body: str) -> Path:
        """Write a checkout of the package below the brick; return its folder."""
        folder = self.root / name if name else self.root
        (folder / "src" / "tinybrick").mkdir(parents=True)
        text = f"def work(size):\n    {body}\n"
        (folder / "src" / "tinybrick" / "__init__.py").write_text(text, encoding="utf-8")
        return folder

    def run(self, *arguments: object) -> subprocess.CompletedProcess:
        """Run the brick's copy of the tool."""
        command = [sys.executable, str(self.root / "tools" / "benchmark_tool.py")]
        command += [str(argument) for argument in arguments]
        return subprocess.run(command, capture_output=True, text=True, check=False)

    def record(self, *arguments: object, rounds: int = 1) -> tuple[int, dict, str]:
        """Record this brick into ``r.json``; return the status, the record and the messages."""
        out = self.root / "r.json"
        done = self.run("record", "--checkout", self.root, out, "--rounds", rounds,
                        "--repeats", 1, *arguments)  # fmt: skip
        return done.returncode, json.loads(out.read_text("utf-8")), done.stdout + done.stderr


class BrickTest(unittest.TestCase):
    """Real recordings, each in fresh processes."""

    def brick(self, workloads: str) -> Brick:
        """Make a brick that is removed after the test."""
        brick = Brick(workloads)
        self.addCleanup(shutil.rmtree, brick.root)
        return brick

    def assert_nothing_personal(self, text: str) -> None:
        """No folder, user name or machine name of this computer is in ``text``."""
        for word in (str(Path.home()), getpass.getuser(), platform.node(), tempfile.gettempdir()):
            self.assertNotIn(word.lower(), text.lower())

    def test_record_then_compare_with_itself(self) -> None:
        brick = self.brick('"n" = { make = "numbers", size = 50 }\n"o" = { make = "noisy" }\n')
        status, found, messages = brick.record(rounds=2)
        self.assertEqual(status, 0, messages)
        workload = found["workloads"]["n"]
        self.assertEqual(workload["definition"], {"version": 1, "make": "numbers", "size": 50})
        self.assertEqual(list(workload["results"]), ["table.a", "table.b"])
        self.assertEqual(len(workload["rounds"]), 2)
        for one in workload["rounds"]:
            self.assertGreater(one["wall"][0], 0)
            self.assertGreater(one["traced"], 0)
            if sys.platform in ("linux", "darwin", "win32"):
                self.assertGreater(one["rss"], 2**20)
        self.assertIn("library numpy", found["environment"])
        self.assertEqual(found["commit"], {"sha": None, "dirty": None})
        self.assert_nothing_personal(json.dumps(found) + messages)
        done = brick.run("compare", brick.root / "r.json", brick.root / "r.json")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("too few rounds to tell", done.stdout)
        enforced = brick.run("compare", brick.root / "r.json", brick.root / "r.json", "--enforce")
        self.assertEqual(enforced.returncode, 1)

    def test_a_failure_is_recorded_without_anything_personal(self) -> None:
        brick = self.brick(
            '"f" = { make = "fails" }\n"d" = { make = "dies" }\n"u" = { make = "unstable" }\n'
            '"x" = { make = "absent" }\n"p" = { make = "per_process" }\n"l" = { make = "leaves" }\n'
        )
        status, found, messages = brick.record(rounds=2)
        self.assertEqual(status, 1)
        errors = {name: one["error"] for name, one in found["workloads"].items()}
        self.assertIn("ValueError", errors["f"])
        self.assertIn("x.tif", errors["f"])
        self.assertIn("status 7", errors["d"])
        self.assertIn("y.tif", errors["d"])
        self.assertIn("status 0", errors["l"])
        self.assertIn("one call to the next: count", errors["u"])
        self.assertIn("absent", errors["x"])
        self.assertIn("one process to the next", errors["p"])
        self.assert_nothing_personal(json.dumps(found) + messages)
        for enforce in ([], ["--enforce"]):
            done = brick.run("compare", brick.root / "r.json", brick.root / "r.json", *enforce)
            self.assertEqual(done.returncode, 2)
            self.assertIn("every workload failed", done.stdout)

    def test_a_workload_that_never_ends_is_stopped(self) -> None:
        brick = self.brick('"s" = { make = "slow" }\n')
        status, found, _ = brick.record("--timeout", 2)
        self.assertEqual(status, 1)
        self.assertEqual(found["workloads"]["s"]["error"], "stopped after 2 s")

    def test_two_checkouts_name_the_changed_result(self) -> None:
        brick = self.brick('"n" = { make = "numbers", size = 50 }\n')
        old = brick.checkout("old", "return list(range(size))[::-1]")
        outs = brick.root / "old.json", brick.root / "new.json"
        done = brick.run("record", "--checkout", old, outs[0], "--checkout", brick.root, outs[1],
                         "--rounds", 1, "--repeats", 1)  # fmt: skip
        self.assertEqual(done.returncode, 0, done.stderr)
        found = brick.run("compare", *outs)
        self.assertEqual(found.returncode, 0)
        self.assertIn("RESULTS CHANGED", found.stdout)
        self.assertIn("n: table.a\n", found.stdout)
        self.assertNotIn("Recorded separately", found.stdout)

    def test_the_package_must_come_from_the_checkout(self) -> None:
        brick = self.brick('"n" = { make = "numbers", size = 5 }\n')
        (brick.root / "empty").mkdir()
        with mock.patch.dict(os.environ, {"PYTHONPATH": str(brick.root / "src")}):
            done = brick.run("record", "--checkout", brick.root / "empty", brick.root / "r.json",
                             "--rounds", 1)  # fmt: skip
        self.assertEqual(done.returncode, 1)
        self.assertIn("not imported from the measured checkout", done.stderr)
        self.assert_nothing_personal(done.stderr)

    def test_usage_errors_stop_before_measuring(self) -> None:
        brick = self.brick('"n" = { make = "numbers", size = 5 }\n')
        out = brick.root / "r.json"
        for arguments in (
            ["--checkout", brick.root / "absent", out],
            ["--checkout", brick.root, brick.root / "absent" / "r.json"],
            ["--checkout", brick.root, out, "--checkout", brick.root, out],
            ["--checkout", brick.root, out, "--only", "typo"],
            ["--checkout", brick.root, out, "--rounds", 0],
        ):
            done = brick.run("record", *arguments)
            self.assertEqual(done.returncode, 2, arguments)
            self.assert_nothing_personal(done.stderr)
        self.assertFalse(out.exists())


class OrderTest(unittest.TestCase):
    """The order of the processes."""

    def test_two_checkouts_alternate(self) -> None:
        seen = []

        def once(_config, name, checkout, _repeats, _timeout) -> dict:
            seen.append(checkout.name)
            return {**case()["rounds"][0], "results": {"r": "x"}, "environment": {"python": "3"}}

        sides = [Path("old"), Path("new")]
        with mock.patch.object(bt, "run_once", once), mock.patch.object(bt, "ROOT", TOOLS.parent):
            chosen = config(module="tools/benchmark_tool.py")
            records, _ = quiet(bt.record, chosen, sides, ["w"], 4, 1)
        self.assertEqual(seen, ["old", "new", "new", "old", "old", "new", "new", "old"])
        self.assertEqual(records[0]["session"], records[1]["session"])
        self.assertEqual([len(one["workloads"]["w"]["rounds"]) for one in records], [4, 4])


class CompareTest(unittest.TestCase):
    """What compare refuses, reports and fails on."""

    def compare(self, old: dict, new: dict, enforce: bool = True, **keys) -> tuple[int, str]:
        """Return the exit code and the text of a comparison."""
        return quiet(bt.compare, old, new, config(**keys), enforce)

    def test_equal_records_pass(self) -> None:
        status, text = self.compare(record(w=case()), record(w=case()))
        self.assertEqual(status, 0, text)
        self.assertIn("no change beyond noise", text)

    def test_enforced_a_failed_missing_or_other_workload_is_not_a_pass(self) -> None:
        good, other = case(), case()
        other["definition"]["size"] = 6
        failed = {"definition": good["definition"], "rounds": [], "error": "boom"}
        hollow = {**case(), "rounds": []}
        both = {"w": {"make": "m"}, "v": {"make": "m"}}
        for bad, why in ((failed, "failed in the"), (other, "size differs"), (hollow, "no measurement")):
            for old, new in ((bad, good), (good, bad)):
                pair = record(w=good, v=old), record(w=good, v=new)
                status, text = self.compare(*pair, workloads=both)
                self.assertEqual(status, 1)
                self.assertIn(why, text)
                self.assertEqual(self.compare(*pair, enforce=False, workloads=both)[0], 0)
        for old, new in ((record(w=good), record(w=good, v=good)), (record(w=good), record(w=good))):
            status, text = self.compare(old, new, workloads=both)
            self.assertEqual(status, 1)
            self.assertRegex(text, "v: (missing in|declared, but in neither)")

    def test_nothing_to_compare_is_never_a_success(self) -> None:
        failed = {"definition": case()["definition"], "rounds": [], "error": "boom"}
        for bad in (record(), record(w=failed), {**record(w=case()), "environment": None}):
            for pair in ((bad, record(w=case())), (record(w=case()), bad), (bad, bad)):
                for enforce in (True, False):
                    self.assertEqual(self.compare(*pair, enforce=enforce)[0], 2)
        status, text = self.compare(record(w=case()), record(v=case()), enforce=False)
        self.assertEqual(status, 2)
        self.assertIn("No workload could be compared", text)

    def test_another_environment_is_refused_and_named(self) -> None:
        new = record(w=case())
        new["environment"]["processor"] = "two"
        status, text = self.compare(record(w=case()), new, enforce=False)
        self.assertEqual(status, 2)
        self.assertIn("processor: 'one' against 'two'", text)
        new = record(w=case())
        new["environment"]["library numpy"] = None  # a key that only one record has
        self.assertEqual(self.compare(record(w=case()), new, enforce=False)[0], 2)

    def test_changed_results_come_first_even_when_faster(self) -> None:
        new = case(wall=(0.1,) * 5, results={"t.a": "aa", "t.b": "zz"})
        status, text = self.compare(record(w=case()), record(w=new))
        self.assertEqual(status, 1)
        self.assertLess(text.index("w: t.b"), text.index("lower"))
        self.assertIn("w (RESULTS CHANGED)", text)
        self.assertEqual(self.compare(record(w=case()), record(w=new), enforce=False)[0], 0)

    def test_budgets(self) -> None:
        slow = case(wall=(1.5, 1.51, 1.52, 1.53, 1.54))
        status, text = self.compare(record(w=case()), record(w=slow))
        self.assertEqual(status, 1)
        self.assertIn("w: time over budget (1.25)", text)
        self.assertEqual(self.compare(record(w=case()), record(w=slow), enforce=False)[0], 0)
        self.assertEqual(self.compare(record(w=slow), record(w=case()))[0], 0)  # faster
        self.assertEqual(self.compare(record(w=case()), record(w=slow), budgets={"rss": 2})[0], 0)
        for metric in ("traced", "rss"):
            bigger = case(**{metric: 5000})
            self.assertEqual(self.compare(record(w=case()), record(w=bigger))[0], 1)

    def test_enforced_two_empty_records_fail(self) -> None:
        status, text = self.compare(record(), record())
        self.assertEqual(status, 2)
        self.assertIn("record is empty", text)

    def test_enforced_a_metric_missing_from_one_record_fails(self) -> None:
        for metric, title in bt.METRICS.items():
            absent = case()
            for one in absent["rounds"]:
                del one[metric]
            for old, new, side in ((absent, case(), "old"), (case(), absent, "new")):
                for budgets in ({"wall": 1.25, "traced": 1.05, "rss": 1.10}, {}):
                    pair = record(w=old), record(w=new)
                    status, text = self.compare(*pair, budgets=budgets)
                    self.assertEqual(status, 1)
                    self.assertIn(f"w: {title} not measured in the {side} record", text)
                    self.assertEqual(self.compare(*pair, enforce=False)[0], 0)

    def test_a_metric_that_neither_record_holds_breaks_only_its_budget(self) -> None:
        pair = record(w=case(rss=None)), record(w=case(rss=None))
        self.assertEqual(self.compare(*pair)[0], 1)
        self.assertEqual(self.compare(*pair, budgets={"wall": 1.25})[0], 0)

    def test_a_value_that_is_not_a_positive_number_is_not_a_measurement(self) -> None:
        for bad in (None, math.nan, math.inf, 0, -1, "5", True):
            status, text = self.compare(record(w=case(rss=bad)), record(w=case()))
            self.assertEqual(status, 1, bad)
            self.assertIn("process memory not measured", text)

    def test_records_made_apart_and_other_inputs_are_said(self) -> None:
        new = {**record("other", w=case()), "workload_file": "g"}
        _, text = self.compare(record(w=case()), new)
        self.assertIn("Recorded separately", text)
        self.assertIn("workload file differs", text)

    def test_a_damaged_record_is_a_plain_error(self) -> None:
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        path = folder / "r.json"
        broken = record(w=case())
        del broken["workloads"]["w"]["definition"]
        with mock.patch.object(bt, "load_config", lambda _root: config()):
            for text in ("", "[]", '{"schema": 9}', '{"schema": 1}', json.dumps(broken)):
                path.write_text(text, encoding="utf-8")
                status, said = quiet(bt.main, ["compare", str(path), str(path)])
                self.assertEqual(status, 2, text)
                self.assertNotIn(str(folder), said)
            path.unlink()
            self.assertEqual(quiet(bt.main, ["compare", str(path), str(path)])[0], 2)


class NoiseTest(unittest.TestCase):
    """A difference below the noise is not called a change."""

    def test_only_rounds_that_do_not_overlap_are_a_change(self) -> None:
        old = [1.0, 1.1, 1.2, 1.3]
        self.assertEqual(bt.judge(old, [1.31, 1.4, 1.5, 1.6], None)["verdict"], "higher")
        self.assertEqual(bt.judge(old, [0.6, 0.7, 0.8, 0.9], None)["verdict"], "lower")
        close = bt.judge(old, [1.29, 1.4, 1.5, 1.6], None)
        self.assertEqual(close["verdict"], "no change beyond noise")
        self.assertAlmostEqual(close["noise"], 0.3 / 1.15)

    def test_over_budget_within_the_noise_is_undecided_not_passed(self) -> None:
        found = bt.judge([1.0, 1.0, 1.0, 9.0], [2.0, 2.0, 2.0, 2.0], 1.25)
        self.assertEqual(found["verdict"], "no change beyond noise")
        self.assertIn("undecided", found["problem"])

    def test_few_rounds_decide_nothing(self) -> None:
        found = bt.judge([1.0] * 3, [5.0] * 9, 1.25)
        self.assertEqual(found["verdict"], "too few rounds to tell")
        self.assertIn("fewer than 4 rounds", found["problem"])
        self.assertIsNone(bt.judge([1.0] * 3, [5.0] * 9, None)["problem"])


class Colour(enum.IntEnum):
    """An enum whose member equals a number."""

    RED = 1


@dataclasses.dataclass
class Pair:
    """A result with two named parts."""

    left: object
    right: object


class DigestTest(unittest.TestCase):
    """The results check."""

    def test_different_values_have_different_digests(self) -> None:
        values = [None, 0, 1, True, "1", b"1", 1.0, -0.0, 0.0, 1j, Colour.RED, [], [1], [[1]], {},
                  {"a": 1}, {"a": 1, "b": 2}, {"b": 2, "a": 1}, {1}, Pair(1, 2), Pair(2, 1),
                  ["ab", "c"], ["a", "bc"], 1.0000000000000002]  # fmt: skip
        self.assertEqual(len({bm.digest(value) for value in values}), len(values))
        self.assertEqual(bm.digest({1, 2, 3}), bm.digest({3, 2, 1}))
        self.assertEqual(bm.digest(math.nan), bm.digest(-math.nan))

    def test_a_value_without_a_stable_text_is_refused(self) -> None:
        with self.assertRaisesRegex(TypeError, "no digest for a result of type builtins.object"):
            bm.digest([object()])

    def test_a_path_stands_for_its_content(self) -> None:
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        for name, text in (("a", "1"), ("b", "1"), ("c", "2")):
            (folder / name).mkdir()
            (folder / name / "f").write_text(text, encoding="utf-8")
        a, b, c = (bm.digest(folder / name) for name in "abc")
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        self.assertEqual(bm.digest(folder / "a" / "f"), bm.digest(folder / "b" / "f"))

    def test_arrays_and_tables(self) -> None:
        try:
            import numpy as np
            import pandas as pd
        except ImportError:
            self.skipTest("NumPy and pandas are not installed")
        base = np.arange(6.0)
        other = [base.astype("f4"), base.reshape(2, 3), base + 1e-15, base.astype(object)]
        self.assertEqual(len({bm.digest(value) for value in [base, *other]}), 5)
        self.assertEqual(bm.digest(base), bm.digest(np.arange(12.0).reshape(6, 2)[:, 0] / 2))
        odd = np.array([0x7FF8000000000001, 0x7FF8000000000000], dtype="u8").view("f8")
        self.assertEqual(bm.digest(odd), bm.digest(np.array([np.nan, np.nan])))
        text = [np.array(["ab", None], dtype=object) for _ in range(2)]
        self.assertEqual(bm.digest(text[0]), bm.digest(text[1]))
        self.assertNotEqual(bm.digest(np.float64(1)), bm.digest(np.float32(1)))
        frame = pd.DataFrame({"a": [1, 2], "b": ["x", None]})
        old = bm.result_parts({"cells": frame})
        self.assertEqual(list(old), ["cells.[index]", "cells.a", "cells.b"])
        new = bm.result_parts({"cells": frame.assign(a=[1, 3])})
        self.assertEqual(bm.changed_parts(old, new), ["cells.a"])
        moved = bm.result_parts({"cells": frame.set_axis([5, 6])})
        self.assertEqual(bm.changed_parts(old, moved), ["cells.[index]"])

    def test_parts_are_named(self) -> None:
        old = bm.result_parts(Pair({"x": 1, "y": 2}, [3]))
        self.assertEqual(list(old), ["left.x", "left.y", "right"])
        self.assertEqual(list(bm.result_parts(5)), ["result"])
        new = bm.result_parts(Pair({"y": 2, "z": 1}, [3]))
        self.assertEqual(bm.changed_parts(old, new), ["left.x (gone)", "left.z (added)"])
        turned = bm.result_parts(Pair({"y": 2, "x": 1}, [3]))
        self.assertEqual(bm.changed_parts(old, turned), ["(the order of the parts)"])
        self.assertEqual(len(bm.result_parts({1: "a", "1": "b", "/x/1": "c"})), 3)


class ScrubTest(unittest.TestCase):
    """Nothing personal in a message, on any system."""

    def test_folders_and_names_are_removed(self) -> None:
        with (
            mock.patch.object(bm.getpass, "getuser", lambda: "marie"),
            mock.patch.object(bm.platform, "node", lambda: "LAB-PC-7.example.org"),
            mock.patch.object(bm.Path, "home", classmethod(lambda _cls: Path("/home/marie"))),
        ):
            for text, kept in (
                ("no file '/home/marie/my data/a b.tif' here", "no file 'a b.tif' here"),
                ("no file /home/marie/my data/a.tif", "a.tif"),
                ("at /Users/other/x/y.py:12", "y.py:12"),
                (r"no 'C:\Users\Marie\my data\a.tif'", "no 'a.tif'"),
                (r"no 'C:\\Users\\Marie\\a.tif'", "no 'a.tif'"),
                (r"at D:\lab\marie\a.tif", "a.tif"),
                ("lost lab-pc-7 for marie_data", "lost <machine> for <user>_data"),
                ("ratio new/old 3/4 stays", "ratio new/old 3/4 stays"),
            ):
                found = bm.scrub(text)
                self.assertIn(kept, found)
                self.assertNotRegex(found.lower(), r"marie|lab-pc|users|/home|other")

    def test_a_short_user_name_does_not_eat_words(self) -> None:
        with mock.patch.object(bm, "_personal", lambda: [("al", "<user>")]):
            self.assertEqual(bm.scrub("not equal for al"), "not equal for <user>")


class PeakTest(unittest.TestCase):
    """Peak memory by system; None, never a guess, where it is not known."""

    def test_by_system(self) -> None:
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        status = folder / "status"
        status.write_text("Name:\tx\nVmHWM:\t  2048 kB\n", encoding="ascii")
        with mock.patch.object(bm.sys, "platform", "linux"):
            self.assertEqual(bm.peak_rss(status), 2048 * 1024)
            self.assertIsNone(bm.peak_rss(folder / "absent"))
        with (
            mock.patch.object(bm.sys, "platform", "win32"),
            mock.patch.object(bm, "_windows_peak", lambda: 7),
        ):
            self.assertEqual(bm.peak_rss(status), 7)


class ConfigTest(unittest.TestCase):
    """The declaration."""

    def load(self, text: str) -> bt.Config:
        """Load a declaration from ``text``."""
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root)
        (root / "pyproject.toml").write_text(text, encoding="utf-8")
        return bt.load_config(root)

    def test_a_good_table(self) -> None:
        found = self.load(TABLE + '"w" = { make = "m" }\n')
        self.assertEqual((found.source, found.enforce, found.libraries), ("src", False, ("numpy",)))

    def test_a_bad_table_is_refused(self) -> None:
        good = TABLE + '"w" = { make = "m" }\n'
        for old, new in (
            ("package", "pakage"),
            ('"tinybrick"', "3"),
            ('["numpy"]', '"numpy"'),
            ("wall = 1.25", "wall = 0"),
            ("wall = 1.25", "wall = nan"),
            ("wall = 1.25", "wall = true"),
            ("wall = 1.25", "time = 1.25"),
            ('{ make = "m" }', '"m"'),
            ('"w" = { make = "m" }', ""),
            ("[tool.morphobricks.benchmark.budgets]", 'enforce = "no"\n[tool.morphobricks.benchmark.budgets]'),
            ("[tool.morphobricks.benchmark]", "[tool.other]"),
        ):
            with self.assertRaises(bt.BenchmarkError, msg=new):
                self.load(good.replace(old, new, 1))
        with self.assertRaisesRegex(bt.BenchmarkError, "needs at least one budget"):
            self.load('[tool.morphobricks.benchmark]\npackage = "p"\nenforce = true\n'
                      'workloads = { w = { make = "m" } }\n')  # fmt: skip


class VendorBenchmarkTest(unittest.TestCase):
    """``vendor_benchmark.py`` and ``brick_templates/test_benchmark_pin.py`` against a brick."""

    def setUp(self) -> None:
        self.brick = Brick('"n" = { make = "numbers", size = 5 }\n')
        self.root = self.brick.root
        self.addCleanup(shutil.rmtree, self.root)
        (self.root / "tests").mkdir()
        self.spec = TOOLS.parent

    def test_vendor_check_and_the_template_kill_a_tampered_copy(self) -> None:
        written = vb.vendor(self.spec, self.root, "HEAD")
        names = ("benchmark_tool", "benchmark_measure")
        self.assertEqual(list(written), [self.root / "tools" / f"{name}.py" for name in names])
        self.assertEqual(vb.check(self.spec, self.root), [])
        for module, blob in written.items():
            pin = module.with_suffix(".PIN").read_text("utf-8")
            self.assertIn(f'blob = "{blob}"\n', pin)
            self.assertIn(f'source = "tools/{module.name}"\n', pin)
        shutil.copy(TOOLS / "brick_templates" / "test_benchmark_pin.py", self.root / "tests")
        self.assertEqual(self.pin_test().returncode, 0, self.pin_test().stdout)
        workloads = self.root / "tools" / "benchmark_workloads.py"
        workloads.write_text("def other(): ...\n", encoding="utf-8")
        self.assertIn("not in tools/benchmark_workloads.py: ['numbers']", self.pin_test().stdout)
        for module in written:
            kept = module.read_bytes()
            module.write_bytes(kept + b"# edited\n")
            self.assertIn("differs from the blob", " ".join(vb.check(self.spec, self.root)))
            self.assertEqual(quiet(vb.main, ["--into", str(self.root), "--check"])[0], 1)
            self.assertIn(f"{module.name} differs from its pin", self.pin_test().stdout)
            module.write_bytes(kept)
        self.assertEqual(vb.check(self.spec, self.root), [])
        pin = self.root / "tools" / "benchmark_measure.PIN"
        pin.write_text(pin.read_text("utf-8").replace('commit = "', 'commit = "0'), encoding="utf-8")
        self.assertIn("different Spec commits", " ".join(vb.check(self.spec, self.root)))

    def pin_test(self) -> subprocess.CompletedProcess:
        """Run the template in the brick."""
        command = [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"]
        return subprocess.run(command, cwd=self.root, capture_output=True, text=True, check=False)

    def test_a_folder_that_is_not_a_brick_is_an_error(self) -> None:
        self.assertEqual(quiet(vb.main, ["--into", str(self.root / "absent")])[0], 2)


if __name__ == "__main__":
    unittest.main()
