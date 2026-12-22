"""Self-tests of the recorded calls: ``record_calls.py``, ``call_recorder/``, ``graph/calls.py`` and ``--calls``.

A small brick's tests are really run and recorded, so these need Python 3.12 or later. Run with
``python -I -m pytest tools/test_record_calls.py``.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import textwrap
import threading
import unittest
import unittest.mock
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import impact_graph  # noqa: E402
import record_calls  # noqa: E402
from graph.build import build  # noqa: E402
from graph.calls import code_of, pairs, read, scope_name  # noqa: E402
from graph.facts import file_facts  # noqa: E402
from graph.impact import blind_spots  # noqa: E402
from graph.report import records_section  # noqa: E402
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
M, T = "maker.shapes:", "./tests/test_shapes.py:"
GIT = ("git", "-c", "user.name=t", "-c", "user.email=t@example.invalid")


@unittest.skipUnless(hasattr(sys, "monitoring"), "recording needs Python 3.12")
class Recorded(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp()).resolve()
        cls.addClassCleanup(shutil.rmtree, cls.tmp)
        cls.brick = cls.tmp / "a-copy"  # the folder's name says nothing
        for rel, text in FILES.items():
            path = cls.brick / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(text), encoding="utf-8")
        cls.file = cls.tmp / "calls.json"
        cls.status = cls.record("--out", cls.file, "--", "-q", "-p", "no:cacheprovider")[0]
        cls.data = json.loads(cls.file.read_text(encoding="utf-8"))
        cls.calls = cls.data["calls"]
        cls.graph = build([WorkTree(cls.brick)], dynamic=True, records=[read(cls.file)])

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
        note, = self.graph.record_notes
        self.assertEqual(note["used"], sum(map(len, self.calls.values())))
        self.assertEqual((note["used"], note["brick"], note["exit"]), (note["calls"], "a-copy", 1))
        self.assertIn("a-copy/tests/test_shapes.py:table", self.graph.dynamic["a-copy/tests/test_shapes.py:test_all"]
                      | self.graph.edges["a-copy/tests/test_shapes.py:test_all"])

    def test_a_reference_is_settled_by_the_call_it_made(self):
        plain = build([WorkTree(self.brick)], dynamic=True)
        for src, dst in ((M + "uses_a_closure", M + "closes.inner"),):
            self.assertNotIn(dst, plain.edges[src])
            self.assertEqual(self.graph.edges[src][dst], "dynamic:recorded")
            self.assertEqual(self.graph.dynamic[src][dst].confidence, "high")
        self.assertEqual(self.graph.left[M + "never_run"], {"grow": 1})  # no call, no claim
        for src, found in plain.edges.items():  # nothing the graph had is lost or renamed
            self.assertEqual({d: self.graph.edges[src].get(d) for d in found}, dict(found))
        counts = self.graph.dynamic_summary()["unresolved"]["a-copy"]["calls"]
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
        self.assertIn("calls used. Left out: none.", page)
        self.assertIn("The tree is at an unknown revision", page)
        self.assertNotIn("Recorded calls (`--calls`)", run("--dynamic")[1])
        self.assertEqual(run("--calls", self.file)[0], 2)
        bad = self.tmp / "bad.json"
        for text in ("{", "[]", '{"schema": 1, "calls": {}}', '{"schema": 2, "calls": {"a": 3}}'):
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
        with unittest.mock.patch.object(record_calls, "_run", side_effect=AssertionError("the tests were run")):
            self.assertIn("exists", self.record("--out", self.file)[1])
            self.assertIn("its folder does not exist", self.record("--out", self.tmp / "missing/calls.json")[1])

    def test_a_run_that_used_another_copy_of_the_brick_is_refused(self):
        out = self.tmp / "other.json"
        with unittest.mock.patch.object(record_calls, "record", return_value={
                "packages": ["maker"], "calls": {T + "test_all": {T + "table": "direct"}}}):
            self.assertIn("another copy", self.record("--out", out)[1])
        self.assertFalse(out.exists())

    def test_a_test_may_delete_the_module_it_wrote(self):
        out, extra = self.tmp / "gone.json", self.brick / "tests/test_gone.py"
        extra.write_text(textwrap.dedent("""
            import importlib.util
            from pathlib import Path

            def test_gone():
                file = Path(__file__).with_name("written.py")
                file.write_text("def back(f):\\n    return f()\\n")
                spec = importlib.util.spec_from_file_location("written", file)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                file.unlink()
                assert module.back(lambda: helper()) == 1
                space = {"helper": helper}
                text = "def cell():\\n    return helper()\\ncell()"
                exec(compile(text, str(file.with_name("cell.py")), "exec"), space)

            def helper():
                return 1
        """))
        try:
            status, err = self.record("--out", out, "--", "-q", "-p", "no:cacheprovider", "tests/test_gone.py",
                                      "tests/test_shapes.py")
        finally:
            extra.unlink()
        self.assertEqual(status, 1, err)  # test_shapes.py has a failing test
        found = read(out)
        self.assertEqual(found["calls"]["./tests/cell.py:cell"], {"./tests/test_gone.py:helper": "direct"})
        self.assertEqual(found["code"]["./tests/cell.py:cell"], "")
        self.assertTrue(found["code"][T + "test_all"])

    def test_an_interrupted_run_is_kept_and_marked(self):
        out = self.tmp / "partial.json"
        stop = self.brick / "conftest.py"
        stop.write_text("def pytest_runtest_teardown(item):\n    raise KeyboardInterrupt\n")
        try:
            status, err = self.record("--out", out, "--", "-q", "-p", "no:cacheprovider")
        finally:
            stop.unlink()
        self.assertEqual(status, 3)
        self.assertIn("incomplete", err)
        graph = build([WorkTree(self.brick)], dynamic=True, records=[read(out)])
        self.assertIn("was not complete", "\n".join(records_section(graph.record_notes)))

    def test_ctrl_c_waits_for_pytest(self):
        code = "import signal, time; signal.signal(signal.SIGINT, signal.SIG_IGN); time.sleep(0.6)"
        timer = threading.Timer(0.3, os.kill, (os.getpid(), signal.SIGINT))
        timer.start()
        self.assertEqual(record_calls._run([sys.executable, "-c", code], self.tmp, dict(os.environ)), 0)
        timer.join()


class Reading(unittest.TestCase):
    """Records written by hand, on bricks written for one question each."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name).resolve()
        self.root = self.tmp / "maker"

    def put(self, text: str, rel: str = "src/maker/__init__.py") -> None:
        (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
        (self.root / rel).write_text(text, encoding="utf-8")

    def record(self, calls: dict, **more) -> dict:
        """A record of the brick as it is now."""
        code = {}
        for src in calls:
            key, _, qual = src.rpartition(":")
            rel = key[2:] if key.startswith("./") else "src/" + "/".join(key.split(".")) + "/__init__.py"
            code[src] = code_of(file_facts((self.root / rel).read_text(), key)).get(qual, "")
        return {"schema": 2, "brick": "x", "packages": ["maker"], "revision": "", "uncommitted": False,
                "installed": False, "not_identified": 0, "pytest": {"exit": 0, "arguments": []}, "code": code,
                "calls": calls, "file": "calls.json"} | more

    def graph(self, *records):
        return build([WorkTree(self.root)], dynamic=True, records=list(records))

    def git(self, *args) -> str:
        return subprocess.run([*GIT, *args], cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()

    def callers(self, *args) -> tuple[dict, str]:
        out, page = self.tmp / "lost.json", self.tmp / "lost.md"
        self.assertEqual(impact_graph.main(["callers", str(self.root), "--base", "HEAD~1", "--json", str(out),
                                            "--markdown", str(page), *map(str, args)]), 0)
        return json.loads(out.read_text()), page.read_text()

    def test_a_record_never_hides_a_lost_last_caller(self):
        self.put("def helper():\n    return 1\n\ndef f():\n    return helper()\n\ndef apply(g):\n    return g()\n")
        self.git("init", "-q")
        self.git("add", "."), self.git("commit", "-qm", "1")
        old = self.git("rev-parse", "HEAD")
        data = self.record({"maker:f": {"maker:helper": "direct"}, "maker:apply": {"maker:helper": "direct"}},
                           revision=old)
        file = self.tmp / "calls.json"
        file.write_text(json.dumps(data))
        self.put((self.root / "src/maker/__init__.py").read_text().replace("return helper()", "return 1"))
        self.git("commit", "-qam", "2")
        for dynamic in ((), ("--dynamic",)):
            with self.subTest(dynamic):
                plain, _ = self.callers(*dynamic)
                found, page = self.callers(*dynamic, "--calls", file)
                self.assertEqual(set(plain["lost_last_caller"]), {"maker:helper"})
                row = found["lost_last_caller"]["maker:helper"]
                self.assertEqual(row["used_by"], ["maker:f"])
                self.assertEqual(row["recorded"], ["maker:apply"])  # not f, whose code changed
                self.assertIn("called by `maker:apply`", page)
                self.assertIn(f"recorded at {old[:12]}): 1 of 2 calls used. Left out: 1 caller changed since.", page)
                self.assertIn(f"The tree is at {self.git('rev-parse', 'HEAD')[:12]}, not at the record's", page)

    def test_a_changed_caller_gives_no_edge_and_the_record_of_this_code_does(self):
        text = "def helper():\n    return 1\n\ndef f(x):\n    return x()\n\nX = f(helper)\n"
        self.put(text)
        data = self.record({"maker:f": {"maker:helper": "direct"}, "maker:<module>": {"maker:f": "direct"}})
        for change, used in (("", 2), ("\n\ndef other():\n    'Doc.'\n", 1), ("\nY = 2\n", 1)):
            with self.subTest(change):  # another scope of the file changes the module's code, not f's
                self.put(text + change)
                self.assertEqual(self.graph(data).record_notes[0]["used"], used)
        self.put(text.replace("return x()", "return x"))
        graph = self.graph(data)
        self.assertNotIn("maker:helper", graph.edges["maker:f"])
        self.assertEqual(graph.record_notes[0]["caller changed since"], 2)

    def test_a_reference_seen_calling_one_class_may_still_mean_another(self):
        self.put("class A:\n    def advance(self): ...\n\nclass B:\n    def advance(self): ...\n\n"
                 "def m(x):\n    return x.advance()\n")
        plain, graph = self.graph(), self.graph(self.record({"maker:m": {"maker:B.advance": "direct"}}))
        self.assertEqual(graph.edges["maker:m"], {"maker:B.advance": "dynamic:recorded"})
        shares = [g.dynamic_summary()["unresolved"]["maker"]["package"] for g in (plain, graph)]
        self.assertEqual([(s["recorded"], s["left"], s["references"]) for s in shares],
                         [(0, 1, shares[0]["references"]), (1, 0, shares[0]["references"])])
        seeds = {"maker:A.advance": "modified"}
        for g in (plain, graph):  # A may come another time: the name stays among those to look at
            self.assertEqual(blind_spots(g, seeds, dict.fromkeys(seeds, 0))["unresolved"]["advance"]["scopes"],
                             ["maker:m"])

    def test_a_guess_is_still_made_beside_a_recorded_call(self):
        self.put("class A:\n    def move_on(self): ...\n\ndef move_on():\n    return 1\n\n"
                 "def m(x):\n    return x.move_on()\n")
        graph = self.graph(self.record({"maker:m": {"maker:move_on": "direct"}}))
        self.assertEqual(graph.edges["maker:m"], {"maker:A.move_on": "dynamic:name_only",
                                                  "maker:move_on": "dynamic:recorded"})

    def test_every_call_that_is_not_used_is_counted(self):
        self.put("def f():\n    return 1\n\ndef g():\n    return 2\n")
        self.put("def test_f(): ...\n", "tests/test_a.py")
        data = self.record({"maker:f": {"maker:g": "direct", "maker:gone": "direct", "owner:read": "through"},
                            "./tests/test_a.py:test_f": {"maker:f": "direct", "./tests/test_a.py:gone": "direct"}},
                           not_identified=3)
        graph = self.graph(data)
        note, = graph.record_notes
        self.assertEqual({k: note[k] for k in ("calls", "used", "not in the graph", "brick not given",
                                               "file not identified")},
                         {"calls": 8, "used": 2, "not in the graph": 2, "brick not given": 1, "file not identified": 3})
        self.assertIn("maker:f", graph.edges["maker/tests/test_a.py:test_f"])
        other = self.graph(data | {"packages": ["owner"]}).record_notes[0]
        self.assertEqual((other["brick"], other["brick not given"]), ("x", 3))

    def test_through_other_code_is_no_answer_and_a_stand_in_settles_nothing(self):
        self.put("class A:\n    def go(self): ...\n\nclass B:\n    def go(self): ...\n\n"
                 "def f(x):\n    return x.go()\n")
        self.put("class Spy:\n    def go(self): ...\n\ndef test_f():\n    pass\n", "tests/test_a.py")
        graph = self.graph(self.record({"maker:f": {"maker:B.go": "through"}}))
        self.assertEqual(graph.dynamic["maker:f"]["maker:B.go"].confidence, "medium")
        self.assertEqual(graph.dynamic_summary()["unresolved"]["maker"]["package"]["recorded"], 0)
        spy = "./tests/test_a.py:Spy.go"
        graph = self.graph(self.record({"maker:f": {spy: "direct"}, "./tests/test_a.py:test_f": {spy: "direct"}}))
        self.assertEqual((graph.left["maker:f"], graph.edges["maker:f"]), ({"go": 1}, {}))
        self.assertEqual(graph.edges["maker/tests/test_a.py:test_f"],
                         {"maker/tests/test_a.py:Spy.go": "dynamic:recorded"})
        self.assertEqual(graph.dynamic_summary()["unresolved"]["maker"]["calls"],
                         {"recorded direct, missing": 1, "recorded, a test's stand-in": 1})

    def test_an_installed_brick_a_cut_line_and_a_file_that_is_no_module(self):
        self.put("def f():\n    return 1\n")
        site = self.tmp / "venv/lib/python3.12/site-packages"
        for rel in ("owner/io.py", "maker/__init__.py"):
            (site / rel).parent.mkdir(parents=True)
            (site / rel).write_text("def f():\n    return 2\n")
        here, there = f"{self.root}/src/maker/__init__.py", f"{site}/maker/__init__.py"

        def raw(*rows):
            (self.tmp / "raw").mkdir(exist_ok=True)
            (self.tmp / "raw/1.tsv").write_text("\n".join("\t".join(["C", *row]) for row in rows) + "\nC\t1\tcut")
            return pairs(self.tmp / "raw", self.root)

        call = (here, "f", f"{site}/owner/io.py", "read")
        found = raw(("0", *call), ("1", *call), ("0", *call), ("1", here, "f", f"{site}/owner/not-a-name.py", "g"))
        self.assertEqual(found["calls"], {"maker:f": {"owner.io:read": "direct"}})
        self.assertEqual((found["installed"], found["not_identified"], found["packages"]), (False, 1, ["maker"]))
        installed = raw(("1", there, "f", f"{site}/owner/io.py", "read"))
        self.assertTrue(installed["installed"])
        self.assertNotEqual(installed["code"], found["code"])  # its code, not the checkout's
        self.assertEqual(raw(("1", *call), ("1", there, *call[1:]))["code"], {"maker:f": ""})  # two versions: neither

    def test_a_file_that_changed_or_went_while_the_tests_ran_has_no_code(self):
        self.put("def f():\n    return 1\n")
        self.put("def f():\n    return 1\n", "src/maker/same.py")
        before = WorkTree(self.root).files()
        self.put("def f():\n    return 2\n")
        self.put("def f():\n    return 3\n", "src/maker/new.py")
        (self.tmp / "raw").mkdir()
        to = f"{self.root}/src/maker/same.py"
        (self.tmp / "raw/1.tsv").write_text("".join(
            f"C\t1\t{self.root}/{file}\tf\t{to}\tg\n" for file in ("src/maker/__init__.py", "src/maker/same.py",
                                                                "src/maker/new.py", "src/maker/gone.py", "cell.py")))
        found = pairs(self.tmp / "raw", self.root, before)
        self.assertEqual(len(found["calls"]), 5)
        self.assertEqual([src for src, code in found["code"].items() if code], ["maker.same:f"])

    def test_a_name_defined_twice_has_the_code_of_both(self):
        text = ("def helper():\n    return 1\n\nclass A:\n    @property\n    def x(self):\n        return helper()\n"
                "    @x.setter\n    def x(self, v):\n        self.v = v\n")
        self.put(text)
        data = self.record({"maker:A.x": {"maker:helper": "direct"}})
        self.assertEqual(self.graph(data).record_notes[0]["used"], 1)
        for old, new in (("return helper()", "return 1"), ("self.v = v", "self.w = v")):
            self.put(text.replace(old, new))
            self.assertEqual(self.graph(data).record_notes[0]["caller changed since"], 1)

    def test_a_damaged_record_is_refused(self):
        self.put("def f():\n    return 1\n")
        file, good = self.tmp / "calls.json", self.record({"maker:f": {"maker:g": "direct"}})
        file.write_text(json.dumps(good))
        self.assertEqual(read(file)["calls"], good["calls"])
        for damage in ({"packages": [["maker"]]}, {"calls": {"maker:f": {"maker:g": 3}}},
                       {"calls": {"maker:f": {"maker:g": "zzz"}}}, {"calls": {"maker:f": {"maker:g": []}}},
                       {"not_identified": -5}, {"code": {"maker:f": 1}}, {"pytest": {}},
                       {"pytest": {"exit": "0", "arguments": []}}, {"pytest": {"exit": 0, "arguments": [1]}}):
            with self.subTest(damage):
                file.write_text(json.dumps(good | damage))
                with self.assertRaisesRegex(SystemExit, "not a record of calls"):
                    read(file)

    def test_the_report_gives_the_arguments_of_pytest(self):
        self.put("def f():\n    return 1\n")
        for given, shown in ((["-x", "-k", "fast"], "arguments: `-x -k fast`."), ([], "arguments: none.")):
            notes = self.graph(self.record({}, pytest={"exit": 0, "arguments": given})).record_notes
            self.assertIn(shown, "\n".join(records_section(notes)))

    def test_uncommitted_changes_are_marked(self):
        self.put("def f():\n    return 1\n")
        self.git("init", "-q")
        self.git("add", "."), self.git("commit", "-qm", "1")
        with unittest.mock.patch.object(record_calls, "_run", return_value=0), \
                unittest.mock.patch.object(record_calls, "_ask", wraps=record_calls._ask) as ask:
            ask.side_effect = lambda c, cwd: "3.12.0" if c[0] == "py" else unittest.mock.DEFAULT
            clean = record_calls.record(self.root, "py", [])
            self.put("def f():\n    return 2\n")
            dirty = record_calls.record(self.root, "py", [])
        self.assertEqual((clean["uncommitted"], dirty["uncommitted"]), (False, True))
        self.assertEqual(clean["revision"], self.git("rev-parse", "HEAD"))
        lines = "\n".join(records_section(self.graph(self.record({}, uncommitted=True, installed=True)).record_notes))
        self.assertIn("Recorded with uncommitted changes", lines)
        self.assertIn("an installed copy of the brick", lines)


if __name__ == "__main__":
    unittest.main()
