"""Self-tests of the recorded calls: ``record_calls.py``, ``call_recorder/``, ``graph/calls.py`` and ``--calls``.

A small brick's tests are really run and recorded, so these need Python 3.12 or later. Run with
``python -I -m pytest tools/test_record_calls.py``.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import impact_graph  # noqa: E402
import record_calls  # noqa: E402
from graph.build import build  # noqa: E402
from graph.calls import load, pairs, scope_name  # noqa: E402
from graph.trees import WorkTree  # noqa: E402

FILES = {
    "src/maker/__init__.py": "",
    "src/maker/shapes.py": """\
        import json
        import subprocess
        import sys
        import threading


        class Big:
            def __init__(self):
                self.kept = 1

            def grow(self):
                return helper()

            def __del__(self):
                helper()


        class Small(Big):
            def grow(self):
                return 2


        def helper():
            return 1


        def by_static_name():
            return helper()


        def grown(thing):
            return thing.grow()


        def makes():
            return Small()


        def ranked(rows):
            return sorted(rows, key=weight)


        def weight(row):
            return row


        def written():
            return json.dumps(object(), default=named)


        def named(thing):
            return "thing"


        def closes():
            def inner():
                return helper()
            return inner


        def uses_a_closure():
            return closes()()


        def folded():
            return [f() for f in [lambda: helper()]], list(helper() for _ in range(2))


        def in_a_thread():
            worker = threading.Thread(target=helper)
            worker.start()
            worker.join()


        def in_a_subprocess():
            subprocess.run([sys.executable, "-c", "from maker.shapes import grown, Big; grown(Big())"], check=True)


        def never_run(thing):
            return thing.grow()
        """,
    "tests/test_shapes.py": """\
        import os
        import sys

        sys.path.insert(0, "src")
        os.environ["PYTHONPATH"] += os.pathsep + os.path.abspath("src")
        from maker import shapes


        def table():
            return {"small": shapes.makes()}


        def test_all():
            assert shapes.grown(table()["small"]) == 2
            shapes.by_static_name(), shapes.ranked([2, 1]), shapes.uses_a_closure(), shapes.folded()
            shapes.written(), shapes.in_a_thread(), shapes.in_a_subprocess()


        def test_fails():
            assert shapes.weight(1) == 2
        """,
}
M, T = "maker.shapes:", "maker/tests/test_shapes.py:"


@unittest.skipUnless(hasattr(sys, "monitoring"), "recording needs Python 3.12")
class Recorded(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp()).resolve()
        cls.addClassCleanup(shutil.rmtree, cls.tmp)
        cls.brick = cls.tmp / "maker"
        for rel, text in FILES.items():
            path = cls.brick / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(text), encoding="utf-8")
        cls.file = cls.tmp / "calls.json"
        cls.status = cls.record("--out", cls.file, "--", "-q", "-p", "no:cacheprovider")[0]
        cls.data = json.loads(cls.file.read_text(encoding="utf-8"))
        cls.calls = cls.data["calls"]
        cls.graph = build([WorkTree(cls.brick)], dynamic=True, calls=load([cls.file]))

    @classmethod
    def record(cls, *args):
        err = io.StringIO()
        saved = os.dup(1)  # pytest's own output
        with open(os.devnull, "w") as nowhere, redirect_stderr(err):
            os.dup2(nowhere.fileno(), 1)
            try:
                status = record_calls.main([str(cls.brick), *map(str, args)])
            finally:
                os.dup2(saved, 1)
                os.close(saved)
        return status, err.getvalue()

    def test_a_failed_test_gives_its_exit_code_and_keeps_the_record(self):
        self.assertEqual((self.status, self.data["pytest"]["exit"]), (1, 1))
        self.assertEqual(self.calls[T + "test_fails"], {M + "weight": "direct"})

    def test_direct_calls_and_calls_through_other_code(self):
        self.assertEqual(self.calls[M + "by_static_name"], {M + "helper": "direct"})
        self.assertEqual(self.calls[M + "written"], {M + "named": "through"})
        self.assertEqual(self.calls[M + "ranked"], {M + "weight": "direct"})  # ``sorted`` is not Python code
        self.assertEqual(self.calls[M + "makes"], {M + "Big.__init__": "direct"})

    def test_nested_functions_have_the_graphs_names_and_lambdas_belong_to_their_scope(self):
        self.assertEqual(self.calls[M + "uses_a_closure"], {M + "closes": "direct", M + "closes.inner": "direct"})
        self.assertEqual(self.calls[M + "closes.inner"], {M + "helper": "direct"})
        self.assertEqual(self.calls[M + "folded"], {M + "helper": "direct"})
        for qualname, scope in (("<module>", "<module>"), ("f.<locals>.<lambda>", "f"), ("<lambda>", "<module>"),
                                ("C.m.<locals>.g.<locals>.<genexpr>", "C.m.g")):
            self.assertEqual(scope_name(qualname), scope)

    def test_a_subprocess_records_too_and_a_thread_has_no_caller(self):
        self.assertEqual(set(self.calls[M + "grown"]), {M + "Small.grow", M + "Big.grow"})  # Big: subprocess only
        self.assertNotIn(M + "in_a_thread", self.calls)

    def test_a_finalizer_is_no_call_of_whoever_was_running(self):
        self.assertNotIn("__del__", " ".join(d for to in self.calls.values() for d in to))

    def test_every_recorded_scope_is_in_the_graph(self):
        self.assertEqual({n for src, to in self.calls.items() for n in (src, *to)} - set(self.graph.nodes), set())

    def test_a_reference_is_settled_by_the_call_it_made(self):
        plain = build([WorkTree(self.brick)], dynamic=True)
        for src, dst in ((M + "uses_a_closure", M + "closes.inner"),):
            self.assertNotIn(dst, plain.edges[src])
            self.assertEqual(self.graph.edges[src][dst], "dynamic:recorded")
            self.assertEqual(self.graph.dynamic[src][dst].confidence, "high")
        self.assertEqual(self.graph.left[M + "never_run"], {"grow": 1})  # no call, no claim
        for src, found in plain.edges.items():  # nothing the graph had is lost or renamed
            self.assertEqual({d: self.graph.edges[src].get(d) for d in found}, dict(found))
        counts = self.graph.dynamic_summary()["unresolved"]["maker"]["calls"]
        self.assertEqual(sum(counts.values()), sum(map(len, self.calls.values())))
        self.assertGreater(counts["recorded direct, static"], 0)

    def test_the_command_reads_the_record(self):
        def run(*args):
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                return impact_graph.main(["graph", str(self.brick), *map(str, args)]), out.getvalue() + err.getvalue()

        status, page = run("--dynamic", "--calls", self.file)
        self.assertEqual(status, 0)
        self.assertIn("Recorded calls (`--calls`)", page)
        self.assertNotIn("Recorded calls (`--calls`)", run("--dynamic")[1])
        self.assertEqual(run("--calls", self.file)[0], 2)
        bad = self.tmp / "bad.json"
        for text in ("{", "[]", '{"schema": 2, "calls": {}}', '{"schema": 1, "calls": {"a": 3}}'):
            bad.write_text(text, encoding="utf-8")
            with self.subTest(text):
                status, page = run("--dynamic", "--calls", bad)
                self.assertEqual(status, 2)
                self.assertIn("not a record of calls", page)

    def test_unusable_input_exits_2(self):
        out = self.tmp / "none.json"
        self.assertEqual(self.record("--out", out, "--python", self.tmp / "missing")[0], 2)
        self.assertEqual(record_calls.main([str(self.tmp / "nowhere"), "--out", str(out)]), 2)
        self.assertIn("no call was recorded", self.record("--out", out, "--", "-q", "--version")[1])
        self.assertFalse(out.exists())


class Reading(unittest.TestCase):
    def test_a_stale_call_is_counted_and_a_weak_one_explained(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "maker"
            (root / "src/maker").mkdir(parents=True)
            (root / "src/maker/__init__.py").write_text(
                "class A:\n    def go(self): ...\n\nclass B:\n    def go(self): ...\n\ndef f(x):\n    return x.go()\n")
            calls = {"maker:f": {"maker:B.go": "direct", "maker:gone": "direct"}}
            before, after = (build([WorkTree(root)], dynamic=True, calls=c) for c in (None, calls))
            self.assertEqual((before.left["maker:f"], after.left["maker:f"]), ({"go": 1}, {}))
            self.assertEqual(after.edges["maker:f"], {"maker:B.go": "dynamic:recorded"})
            found = after.dynamic_summary()["unresolved"]["maker"]
            self.assertEqual((found["package"]["recorded"], found["package"]["left"]), (1, 0))
            self.assertEqual(found["package"]["references"], before.dynamic_summary()["unresolved"]["maker"]["package"][
                "references"])
            self.assertEqual(found["calls"], {"recorded direct, missing": 1, "recorded, not in the graph": 1})
            through = build([WorkTree(root)], dynamic=True, calls={"maker:f": {"maker:B.go": "through"}})
            self.assertEqual(through.left["maker:f"], {"go": 1})  # other code made that call, not ``x.go()``
            self.assertEqual(through.dynamic["maker:f"]["maker:B.go"].confidence, "medium")

    def test_a_tests_stand_in_settles_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "maker"
            for rel, text in (("src/maker/__init__.py",
                               "class A:\n    def go(self): ...\n\ndef f(x):\n    return x.go()\n"),
                              ("tests/test_a.py", "class Spy:\n    def go(self): ...\n\ndef test_f():\n    pass\n")):
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text(text)
            spy = "maker/tests/test_a.py:Spy.go"
            graph = build([WorkTree(root)], dynamic=True, calls={
                "maker:f": {spy: "direct"}, "maker/tests/test_a.py:test_f": {spy: "direct"}})
            self.assertEqual((graph.left["maker:f"], graph.edges["maker:f"]), ({"go": 1}, {}))
            self.assertEqual(graph.edges["maker/tests/test_a.py:test_f"], {spy: "dynamic:recorded"})
            self.assertEqual(graph.dynamic_summary()["unresolved"]["maker"]["calls"],
                             {"recorded direct, missing": 1, "recorded, a test's stand-in": 1})

    def test_a_brick_installed_beside_and_a_cut_line(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "maker"
            (root / "src/maker").mkdir(parents=True)
            (root / "src/maker/__init__.py").write_text("")
            other = f"{folder}/venv/lib/python3.12/site-packages/owner/io.py"
            call = f"{root}/src/maker/__init__.py\tf\t{other}\tread"
            rows = [f"C\t0\t{call}", f"C\t1\t{call}", f"C\t0\t{call}", "C\t1\tcut"]
            (Path(folder) / "raw").mkdir()
            (Path(folder) / "raw/1.tsv").write_text("\n".join(rows))
            self.assertEqual(pairs(Path(folder) / "raw", root), {"maker:f": {"owner.io:read": "direct"}})


if __name__ == "__main__":
    unittest.main()
