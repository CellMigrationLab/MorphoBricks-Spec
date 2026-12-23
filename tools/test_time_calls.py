"""Self-tests of the timed calls: ``time_calls.py``, ``call_recorder/timed.py`` and ``graph/times.py``.

Small scripts are really run and timed, so these need Python 3.12 or later. Run with
``python -I -m pytest tools/test_time_calls.py``.
"""

from __future__ import annotations

import io
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "call_recorder"))

import time_calls  # noqa: E402
import timed  # noqa: E402
from graph.times import busiest, repeated, report, total, tree  # noqa: E402

BRICK = """\
    import time
    from dataclasses import dataclass


    @dataclass(frozen=True)
    class Mask:
        size: int


    class Store:
        def __init__(self):
            self.n = 0

        def read(self):
            time.sleep(0.02)
            self.n += 1
            return self.n


    def group(mask):
        time.sleep(0.05)
        return [mask.size] * 3


    def shape(mask):
        return len(group(mask))


    def channel(mask, number):
        return sum(group(mask)) * number


    def rows(n):
        for i in range(n):
            yield group(Mask(i))


    def broken():
        raise ValueError("no")


    def measure(size):
        try:
            broken()
        except ValueError:
            pass
        return shape(Mask(size)), [channel(Mask(size), c) for c in (1, 2)]
"""


@unittest.skipIf(sys.version_info < (3, 12), "time_calls.py needs Python 3.12 or later")
class TimeCalls(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / "a brick"
        (self.root / "src/maker").mkdir(parents=True)
        (self.root / "src/maker/__init__.py").write_text("")
        (self.root / "src/maker/work.py").write_text(textwrap.dedent(BRICK))

    def calls(self, script: str, **options) -> list[dict]:
        path = self.root / "script.py"
        path.write_text(textwrap.dedent(script))
        raw = time_calls.run(self.root, sys.executable, [str(path)], **options)
        self.assertIsNotNone(raw)
        return [c for c in tree(raw, self.root) if c["function"].startswith("maker.")]

    def test_repeats_order_and_own_time(self):
        calls = self.calls("from maker.work import measure\nmeasure(4)\n")
        self.assertEqual([c["function"].partition(":")[2] for c in calls],
                         ["measure", "broken", "shape", "group", "channel", "group", "channel", "group"])
        self.assertEqual([c["depth"] for c in calls], [0, 1, 1, 2, 1, 2, 1, 2])
        (row,) = repeated(calls)
        self.assertEqual((row["function"], row["repeats"], row["calls"]), ("maker.work:group", 2, 3))
        self.assertEqual(row["callers"], {"maker.work:channel": 2, "maker.work:shape": 1})
        self.assertGreaterEqual(row["seconds"], 0.1)
        self.assertEqual(busiest(calls)[0]["function"], "maker.work:group")
        self.assertAlmostEqual(sum(r["own"] for r in busiest(calls)), total(calls), places=6)

    def test_another_input_or_result_is_no_repeat(self):
        calls = self.calls("""\
            from maker.work import Mask, Store, group
            group(Mask(1)); group(Mask(2))
            store = Store()
            store.read(); store.read()  # the same object, another result
            """)
        self.assertEqual(repeated(calls), [])

    def test_a_repeat_inside_a_repeat_counts_once(self):
        calls = self.calls("from maker.work import measure\nmeasure(4)\nmeasure(4)\n")
        found = {r["function"].partition(":")[2]: r["repeats"] for r in repeated(calls)}
        self.assertEqual(found, {"measure": 1, "group": 2})
        self.assertLessEqual(sum(r["seconds"] for r in repeated(calls)), total(calls))

    def test_each_call_under_a_function_stands_alone(self):
        path = self.root / "s.py"
        path.write_text("from maker.work import measure\nmeasure(4)\nmeasure(4)\n")
        raw = time_calls.run(self.root, sys.executable, [str(path)], under="maker.work:measure")
        (row,) = repeated(tree(raw, self.root, each=True))
        self.assertEqual((row["function"], row["repeats"]), ("maker.work:group", 4))

    def test_under_and_memory(self):
        calls = self.calls("""\
            from maker.work import Mask, channel, group
            group(Mask(9))
            channel(Mask(1), 2)
            """, under="maker.work:channel", memory=True)
        self.assertEqual([c["function"] for c in calls], ["maker.work:channel", "maker.work:group"])
        self.assertTrue(all(len(c["held"]) == 2 for c in calls))
        self.assertIn("MiB held", report(calls, 0.0, 5, 5))

    def test_a_generator_counts_for_its_user(self):
        calls = self.calls("from maker.work import rows\nlist(rows(2))\n")
        self.assertEqual([c["function"] for c in calls], ["maker.work:group"] * 2)
        self.assertEqual([c["parent"] for c in calls], [None, None])

    def test_threads_keep_their_own_tree(self):
        calls = self.calls("""\
            import threading
            from maker.work import measure
            threads = [threading.Thread(target=measure, args=(n,)) for n in (1, 2, 3)]
            [t.start() for t in threads]; [t.join() for t in threads]
            """)
        self.assertEqual(sum(c["depth"] == 0 for c in calls), 3)
        self.assertEqual(len(calls), 24)

    THREADS = """\
        import threading
        import maker.work as work
        def measure_threads():
            threads = [threading.Thread(target=work.shape, args=(work.Mask(n),)) for n in (1, 2)]
            [t.start() for t in threads]; [t.join() for t in threads]
        """

    def test_under_warns_of_other_threads(self):
        (self.root / "src/maker/pool.py").write_text(textwrap.dedent(self.THREADS))
        script = self.root / "s.py"
        script.write_text("from maker.pool import measure_threads\nfrom maker.work import Mask, shape\n"
                          "shape(Mask(5))\nmeasure_threads()\nshape(Mask(6))\n")
        status, out, err = self.command(self.root, "--under", "maker.pool:measure_threads", "--", script)
        self.assertEqual(status, 0)
        self.assertNotIn("maker.work:group", out)
        self.assertIn("4 calls ran in other threads", err)  # not those before and after
        status, out, err = self.command(self.root, "--", script)
        self.assertIn("maker.work:group", out)
        self.assertEqual(err, "")

    def test_no_warning_without_threads(self):
        script = self.root / "s.py"
        script.write_text("from maker.work import Mask, shape\nshape(Mask(5))\nshape(Mask(6))\n")
        self.assertEqual(self.command(self.root, "--under", "maker.work:shape", "--", script)[2], "")

    def test_an_unusable_python_is_explained(self):
        script, old = self.root / "s.py", self.root / "python"
        script.write_text("")
        old.write_text("#!/bin/sh\necho 3.11\n")
        old.chmod(0o755)
        status, _, err = self.command(self.root, "--python", old, "--", script)
        self.assertEqual(status, 2)
        self.assertIn("needs Python 3.12 or later", err)
        self.assertIn("is Python 3.11", err)
        status, _, err = self.command(self.root, "--python", self.root / "none", "--", script)
        self.assertEqual(status, 2)
        self.assertIn("not a Python that runs", err)

    def command(self, *arguments) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            status = time_calls.main([str(a) for a in arguments])
        return status, out.getvalue(), err.getvalue()

    def test_command(self):
        script = self.root / "s.py"
        script.write_text("import sys\nfrom maker.work import measure\nmeasure(int(sys.argv[1]))\n")
        status, out, _ = self.command(self.root, "--json", self.root / "c.json", "--", script, "4")
        self.assertEqual(status, 0)
        self.assertIn("maker.work:group  2 of 3 calls <- maker.work:channel 2x, maker.work:shape 1x", out)
        self.assertTrue((self.root / "c.json").is_file())
        self.assertEqual(self.command(self.root, "--", script)[0], 1)  # the script fails
        for wrong in ((self.root,), (self.root, "--", self.root / "none.py"),
                      (self.root, "--under", "maker.work", "--", script, "4"),
                      (self.root, "--under", "maker.work:none", "--", script, "4"),
                      (self.root / "src/maker", "--", script, "4")):
            self.assertEqual(self.command(*wrong)[0], 2, wrong)


class Array:
    """What a fingerprint needs of an array, without NumPy."""

    def __init__(self, data: bytes, dtype: str = "uint8"):
        self.data, self.dtype, self.shape = data, dtype, (len(data),)

    def tobytes(self) -> bytes:
        return self.data


class Fingerprint(unittest.TestCase):
    def test_values(self):
        of = timed.Fingerprints().of
        self.assertEqual(of(Array(b"abc")), of(Array(b"abc")))
        for a, b in ((Array(b"abc"), Array(b"abd")), (Array(b"abc"), Array(b"abc", "int8")), (1, 1.0), (1, True),
                     ([1], (1,)), ("1", 1), ({"a": 1}, {"a": 2})):
            self.assertNotEqual(of(a), of(b))

    def test_a_change_in_place_shows_when_read_again(self):
        of, array = timed.Fingerprints().of, Array(b"abc")
        first = of(array)
        array.data = b"abd"
        self.assertEqual(of(array), first)
        self.assertNotEqual(of(array, fresh=True), first)

    def test_other_objects_are_themselves(self):
        of, one, two = timed.Fingerprints().of, unittest.TestCase(), unittest.TestCase()
        self.assertEqual(of(one), of(one))
        self.assertNotEqual(of(one), of(two))
        self.assertNotEqual(of(object()), of(object()))
        self.assertNotEqual(of(Array(b"abc", "object")), of(Array(b"abc", "object")))


if __name__ == "__main__":
    unittest.main()
