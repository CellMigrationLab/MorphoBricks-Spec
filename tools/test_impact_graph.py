"""Self-tests of ``tools/graph`` and ``tools/impact_graph.py`` (GR2: call graph, outputs, impact).

Every test builds small bricks (fixture packages) in a throwaway folder, some as git repositories
with a merged pull request; none reads a real brick. Run with ``python -I -m pytest tools`` or
``python -I -m unittest discover -s tools``.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import impact_graph  # noqa: E402
from graph import history  # noqa: E402
from graph.build import build  # noqa: E402
from graph.facts import FactCache, blob_id, file_facts  # noqa: E402
from graph.impact import affected, affected_outputs, changed_scopes, producers_closure  # noqa: E402
from graph.trees import GitTree, WorkTree  # noqa: E402

HOME = {
    "src/home/__init__.py": """\
        from .api import run, Settings
        from . import codes

        __all__ = ["run", "Settings", "codes"]
        """,
    "src/home/api.py": """\
        from .codes import BAD_INPUT
        from .tables import write_table


        class Settings:
            def __init__(self, scale):
                self.scale = scale

            def doubled(self):
                return self.helper() * 2

            def helper(self):
                return self.scale

            def scale_of(self):
                return self.scale


        def run(path, values):
            \"\"\"Run the brick.\"\"\"
            if not values:
                raise ValueError(BAD_INPUT)
            rows = [measure(v) for v in values]
            write_table(path, rows)
            return rows


        def check(v, warning):
            from .codes import LINK_LOOP
            from . import codes
            return [warning(LINK_LOOP, "a loop"), warning(code="named_code"), getattr(codes, "BAD_INPUT"),
                    "SELF_NAMED"]


        def measure(v):
            def inner(x):
                return x + 1
            return {"area": inner(v), f"{'stat'}_q10": v}
        """,
    "src/home/codes.py": """\
        BAD_INPUT = "HOME_BAD_INPUT"
        LINK_LOOP = "link_loop"
        NOT_A_CODE = "plain words"
        SELF_NAMED = "SELF_NAMED"
        TABLE_COLUMNS = ("area", "perimeter")
        """,
    "src/home/tables.py": """\
        import csv

        from .codes import TABLE_COLUMNS


        def write_table(path, rows):
            with open(path / "features.csv", "w") as fh:
                w = csv.DictWriter(fh, fieldnames=list(TABLE_COLUMNS))
                w.writerows(rows)
        """,
    "src/home/defaults.toml": "scale = 1\n",
    "src/home/config.py": """\
        from importlib.resources import files


        def defaults():
            return (files("home") / "defaults.toml").read_text()
        """,
    "tests/test_api.py": """\
        from home import run


        def test_run(tmp_path):
            assert run(tmp_path, [1]) != [{"from_test": 1}]
        """,
}

USER = {
    "src/user/__init__.py": "__all__ = []\n",
    "src/user/entry.py": """\
        import home
        from home import api as home_api
        from home.api import Settings


        def go(path):
            s = Settings(2)
            home_api.measure(1)
            return home.run(path, [s.doubled()])


        def untouched():
            return 1


        class Holder:
            later: Settings

            def __init__(self):
                self.now = Settings(1)

            def use(self):
                return self.now.helper() + self.later.doubled() + self.unknown.helper()


        def typed(settings: "Settings | None", other):
            other.doubled()
            made = make()
            return settings.helper() + made.scale_of()


        def make() -> Settings:
            return Settings(3)
        """,
    "notebooks/demo.ipynb": json.dumps({"cells": [
        {"cell_type": "code", "source": ["%pip install user\n", "from user.entry import go\n", "go('.')\n"]},
        {"cell_type": "markdown", "source": ["# text"]},
        {"cell_type": "code", "source": ["this is not python"]},
    ]}),
}


def write_tree(root: Path, files: dict[str, str]) -> Path:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(text), encoding="utf-8")
    return root


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t",
                           *args], check=True, capture_output=True, text=True).stdout


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.home = write_tree(self.tmp / "Home", HOME)
        self.user = write_tree(self.tmp / "User", USER)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def graph(self, *dirs):
        return build([WorkTree(d) for d in (dirs or (self.home, self.user))], FactCache())


class TestFacts(unittest.TestCase):
    def test_docstring_and_formatting_do_not_change_the_hash(self):
        a = file_facts('def f(x):\n    """Doc."""\n    return x + 1\n', "m")
        b = file_facts('def f(x):\n\n    # comment\n    """Other doc."""\n    return (x + 1)\n', "m")
        c = file_facts("def f(x):\n    return x + 2\n", "m")
        h = lambda facts: next(s["hash"] for s in facts["scopes"] if s["qual"] == "f")  # noqa: E731
        self.assertEqual(h(a), h(b))
        self.assertNotEqual(h(a), h(c))

    def test_nested_body_is_not_part_of_the_parent_hash(self):
        a = file_facts("def f():\n    def g():\n        return 1\n    return g()\n", "m")
        b = file_facts("def f():\n    def g():\n        return 2\n    return g()\n", "m")
        get = lambda facts, q: next(s["hash"] for s in facts["scopes"] if s["qual"] == q)  # noqa: E731
        self.assertEqual(get(a, "f"), get(b, "f"))
        self.assertNotEqual(get(a, "f.g"), get(b, "f.g"))

    def test_outputs_keys_codes_files(self):
        facts = file_facts(textwrap.dedent("""\
            def f(df, row):
                \"\"\"Writes RESULT_DOC_ONLY and doc.csv: a docstring is not an output.\"\"\"
                row["written"] = 1
                df = df.assign(assigned=2)
                out = dict(kw=3)
                rec = {"displayed": 4, f"{df}_mean": 5}
                raise ValueError("ENTRY_SETTING_INVALID")
                df.to_csv("result.csv")
            """), "m")
        scope = next(s for s in facts["scopes"] if s["qual"] == "f")
        self.assertEqual(set(scope["keys"]), {"written", "assigned", "kw", "displayed", "{}_mean"})
        self.assertEqual(scope["codes"], ["ENTRY_SETTING_INVALID"])
        self.assertEqual(scope["files"], ["result.csv"])
        self.assertTrue(scope["writes"])

    def test_a_name_added_together_is_one_name(self):
        """``"result_" + "score"`` is the output ``result_score``: neither part is one."""
        facts = file_facts(textwrap.dedent("""\
            NAMES = ["mean_" + "area", "plain"]


            def f(row, stat, n):
                row["result_" + "score"] = 1
                row["result_" + stat] = 2
                row["a" + f"_{stat}" + "_b"] = 3
                raise ValueError("RUN_" + "BUSY")
                open("features" + ".csv", "w")
                return n + 1, "RUN_" + stat
            """), "m")
        scope = {s["qual"]: s for s in facts["scopes"]}
        self.assertEqual(scope["f"]["keys"], ["a_{}_b", "result_score", "result_{}"])
        self.assertEqual((scope["f"]["codes"], scope["f"]["files"]), (["RUN_BUSY"], ["features.csv"]))
        self.assertEqual(scope["NAMES"]["strings"], ["mean_area", "plain"])
        self.assertEqual(scope["f"]["unnamed"], 0)

    def test_a_name_made_at_run_time_is_counted(self):
        facts = file_facts('def f(row, a, b):\n    row["%s_x" % a] = 1\n    row["{}_x".format(a)] = 2\n'
                           '    row[f"{a}{b}"] = 3\n    row[a] = 4\n    row[0] = 5\n    return {**row}\n', "m")
        self.assertEqual(next(s["unnamed"] for s in facts["scopes"] if s["qual"] == "f"), 3)

    def test_reading_is_not_writing(self):
        for src in ('def f(p):\n    return open(p / "in.json").read()\n',
                    'def f(p):\n    return open(p / "in.json", "r").read()\n'):
            facts = file_facts(src, "m")
            self.assertFalse(next(s for s in facts["scopes"] if s["qual"] == "f")["writes"])
        facts = file_facts('def f(p):\n    open(p, mode="a").write("x")\n', "m")
        self.assertTrue(next(s for s in facts["scopes"] if s["qual"] == "f")["writes"])

    def test_a_whole_code_string_anywhere_is_a_code(self):
        facts = file_facts('def f():\n    return {"code": "RUN_FOLDER_BUSY", "note": "Not_A_Code"}\n', "m")
        self.assertEqual(next(s for s in facts["scopes"] if s["qual"] == "f")["codes"], ["RUN_FOLDER_BUSY"])

    def test_relative_import_resolution(self):
        facts = file_facts("from . import a\nfrom ..b import c\n", "pkg.sub.mod")
        self.assertEqual(facts["imports"], {"a": "pkg.sub.a", "c": "pkg.b.c"})
        facts = file_facts("from .x import y\n", "pkg.sub", is_package=True)
        self.assertEqual(facts["imports"], {"y": "pkg.sub.x.y"})

    def test_all_is_not_behaviour(self):
        get = lambda src: next(s["hash"] for s in file_facts(src, "m")["scopes"] if s["qual"] == "<module>")  # noqa: E731
        self.assertEqual(get('__all__ = ["a"]\nx()\n'), get('__all__ = ["a", "b"]\n__all__ += ["c"]\nx()\n'))
        self.assertNotEqual(get("x()\n"), get("y()\n"))

    def test_syntax_error_gives_empty_facts(self):
        self.assertEqual(file_facts("def (:\n", "m")["scopes"], [])

    def test_large_code_files_are_hashed(self):
        import graph.trees as trees
        root = write_tree(Path(tempfile.mkdtemp()), {"src/p/big.py": "X = 1\n" * 10, "src/p/big.bin": "x" * 50})
        try:
            old, trees.MAX_HASHED_BYTES = trees.MAX_HASHED_BYTES, 10
            files = WorkTree(root).files()
        finally:
            trees.MAX_HASHED_BYTES = old
            shutil.rmtree(root, ignore_errors=True)
        self.assertEqual(files["src/p/big.py"], blob_id(b"X = 1\n" * 10))
        self.assertEqual(files["src/p/big.bin"], "size:50")

    def test_cache_by_blob(self):
        folder = Path(tempfile.mkdtemp())
        try:
            data = b"def f():\n    return 1\n"
            cache = FactCache(folder)
            cache.get(blob_id(data), "m", False, lambda: data)
            again = FactCache(folder)
            again.get(blob_id(data), "m", False, lambda: self.fail("read again"))
            self.assertEqual((again.hits, again.misses), (1, 0))
            self.assertEqual(blob_id(b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")
        finally:
            shutil.rmtree(folder)


class TestGraph(Base):
    def test_edges_inside_a_brick(self):
        g = self.graph()
        e = g.edges
        self.assertEqual(e["home.api:run"]["home.api:measure"], "call")
        self.assertEqual(e["home.api:run"]["home.tables:write_table"], "call")
        self.assertEqual(e["home.api:run"]["home.codes:BAD_INPUT"], "load")
        self.assertEqual(e["home.api:measure"]["home.api:measure.inner"], "call")
        self.assertEqual(e["home.api:Settings.doubled"]["home.api:Settings.helper"], "call")
        self.assertEqual(e["home.api:Settings"]["home.api:Settings.__init__"], "init")
        self.assertIn("home.api:run", e["Home/tests/test_api.py:test_run"])

    def test_edges_across_bricks_follow_reexports(self):
        g = self.graph()
        e = g.edges["user.entry:go"]
        self.assertEqual(e["home.api:run"], "call")  # home.run -> home/__init__ -> home.api.run
        self.assertEqual(e["home.api:Settings"], "call")
        self.assertEqual(e["home.api:measure"], "call")  # module alias home_api.measure
        self.assertEqual(e["home.api:Settings.doubled"], "call")  # s = Settings(2): s's class is known
        typed = g.edges["user.entry:typed"]
        # settings: "Settings | None"; made = make() with ``def make() -> Settings``
        self.assertEqual(typed, {"home.api:Settings.helper": "call", "home.api:Settings.scale_of": "call",
                                 "user.entry:make": "call"})
        self.assertIn("doubled", g.weak["user.entry:typed"])  # other's class is not known statically
        # attributes: ``self.now = Settings(1)`` in a method, ``later: Settings`` in the class body
        self.assertEqual(g.edges["user.entry:Holder.use"], {"home.api:Settings.helper": "call",
                                                            "home.api:Settings.doubled": "call"})
        s = g.summary()
        self.assertEqual(s["User"]["cross_brick_edges_out"], 11)  # go 4, typed 2, make 1, Holder 4
        self.assertEqual(s["Home"]["cross_brick_edges_out"], 0)

    def test_notebook_cells_are_callers(self):
        g = self.graph()
        self.assertIn("user.entry:go", g.edges["User/notebooks/demo.ipynb:<module>"])
        self.assertEqual(g.nodes["User/notebooks/demo.ipynb:<module>"].area, "notebooks")

    def test_outputs_and_producers(self):
        out = self.graph().outputs()
        self.assertIn("home.api:measure", out["key:area"]["producers"])
        self.assertIn("home.api:measure", out["key:{}_q10"]["producers"])
        self.assertEqual(out["code:HOME_BAD_INPUT"]["producers"], {"home.api:run": "constant BAD_INPUT"})
        self.assertIn("home.tables:write_table", out["file:features.csv"]["producers"])
        # a string or constant passed as the code of an issue/error/warning call is a code
        self.assertEqual(out["code:link_loop"]["producers"], {"home.api:check": "constant LINK_LOOP"})
        self.assertIn("home.api:check", out["code:named_code"]["producers"])
        self.assertNotIn("code:plain words", out)
        self.assertNotIn("code:BAD_INPUT", out)  # the name of a constant holding another string
        self.assertIn("home.api:check", out["code:SELF_NAMED"]["producers"])  # CODE = "CODE" is a code
        # a constant named *_COLUMNS lists keys its readers write
        self.assertEqual(out["key:perimeter"]["producers"], {"home.tables:write_table": "constant TABLE_COLUMNS"})
        # tests produce nothing
        self.assertNotIn("key:from_test", out)
        self.assertFalse(any(p.startswith("Home/tests") for v in out.values() for p in v["producers"]))

    def test_documentation_constants_are_not_producers(self):
        write_tree(self.home, {
            "src/home/glossary.py": 'GLOSSARY = {"area": "the area", "E_GLOSSED": "a code"}\n',
            "src/home/feature_catalogue.py": 'FEATURES = ("perimeter", "catalogued")\nE_ONLY = "E_CATALOGUED"\n',
            "src/home/describe.py": """\
                import csv

                from .glossary import GLOSSARY
                from .feature_catalogue import E_ONLY, FEATURES


                def describe(name, fh):
                    csv.DictWriter(fh, fieldnames=list(FEATURES)).writerow({})
                    return GLOSSARY[name], E_ONLY
                """,
        })
        g = self.graph()
        self.assertTrue(g.is_doc("home.glossary:GLOSSARY"))
        self.assertFalse(g.is_doc("home.codes:BAD_INPUT"))
        out = g.outputs()
        self.assertNotIn("code:E_GLOSSED", out)
        self.assertNotIn("key:catalogued", out)  # written as a header, but from a catalogue
        self.assertNotIn("code:E_CATALOGUED", out)
        self.assertFalse(any(p.startswith(("home.glossary", "home.feature_catalogue"))
                             for v in out.values() for p in v["producers"]))
        # with no documentation modules, a scope that writes a catalogue constant produces its strings again
        kept = build([WorkTree(self.home)], FactCache(), doc_modules=None).outputs()
        self.assertNotIn("home.glossary:GLOSSARY", kept["key:area"]["producers"])  # a constant writes nothing
        self.assertIn("home.describe:describe", kept["key:catalogued"]["producers"])
        self.assertIn("home.describe:describe", kept["code:E_CATALOGUED"]["producers"])

    def test_declaration_sets_are_not_outputs(self):
        write_tree(self.home, {"src/home/checks.py": """\
            PHYSICAL_CODES = frozenset({"R_UNIT_NOT_FOUND", "R_OTHER"})
            ENTRY_KEYS = ("matching", "patches")


            def physical_check(code):
                return code in PHYSICAL_CODES


            def entry_of(d):
                return {k: d[k] for k in ENTRY_KEYS}
            """})
        out = self.graph().outputs()
        self.assertNotIn("code:R_UNIT_NOT_FOUND", out)  # a set it tests against, not a code it raises
        self.assertNotIn("key:matching", out)  # read keys, not a header it writes
        self.assertNotIn("key:patches", out)

    def test_a_constant_writes_nothing_itself(self):
        write_tree(self.home, {
            "src/home/spelling.py": """\
                from .codes import BAD_INPUT

                PYTHON = {"patches": "patch", "lookup": BAD_INPUT}
                SUB_TABLES = {"matching": ("match", "on")}
                """,
            "src/home/definitions.py": 'DEFINITION_VERSIONS = {"area": (1, "a"), "registered_only": (1, "r")}\n',
        })
        g = self.graph()
        out = g.outputs()
        # a constant's own dict keys (a spelling map, a sub-table layout) are not keys anyone writes
        self.assertNotIn("key:patches", out)
        self.assertNotIn("key:matching", out)
        self.assertNotIn("key:lookup", out)
        # a constant that holds another code constant does not raise it: only run() does
        self.assertEqual(out["code:HOME_BAD_INPUT"]["producers"], {"home.api:run": "constant BAD_INPUT"})
        # the definition register is the exception: its keys are the features it versions
        self.assertTrue(g.is_register("home.definitions:DEFINITION_VERSIONS"))
        self.assertFalse(g.is_register("home.spelling:PYTHON"))
        self.assertEqual(out["key:registered_only"]["producers"], {"home.definitions:DEFINITION_VERSIONS": "register"})
        self.assertIn("home.definitions:DEFINITION_VERSIONS", out["key:area"]["producers"])

    def test_unresolved_and_cross_brick_counts(self):
        stats = self.graph().ref_stats
        # User's 11 references into Home: 6 through imports, 5 through a typed local, parameter,
        # attribute or return annotation (``s.doubled()``, ``self.now.helper()``, ...)
        self.assertEqual((stats["User"]["cross-brick"], stats["User"]["internal"]), (11, 2))
        self.assertEqual(stats["Home"]["cross-brick"], 0)  # Home imports nothing from User

    def test_cli_graph(self):
        md = self.tmp / "g.md"
        js = self.tmp / "g.json"
        with redirect_stderr(io.StringIO()):
            code = impact_graph.main(["graph", str(self.home), str(self.user),
                                      "--markdown", str(md), "--json", str(js)])
        self.assertEqual(code, 0)
        data = json.loads(js.read_text())
        self.assertEqual(data["cross_brick_edges"], 11)
        self.assertIn("| User | Home | 11 |", md.read_text())

    def test_cli_doc_modules_reach_graph_and_impact(self):
        write_tree(self.home, {
            "src/home/glossary.py": 'COLUMNS = ("glossed",)\n',
            "src/home/describe.py": """\
                import csv

                from .glossary import COLUMNS


                def describe(fh):
                    csv.DictWriter(fh, fieldnames=list(COLUMNS)).writerow({})
                """,
        })

        def outputs(*extra):
            js = self.tmp / "g.json"
            with redirect_stderr(io.StringIO()):
                self.assertEqual(impact_graph.main(["graph", str(self.home), "--json", str(js), *extra]), 0)
            return json.loads(js.read_text())["outputs"]

        self.assertNotIn("key:glossed", outputs())
        self.assertIn("key:glossed", outputs("--doc-modules", ""))
        git(self.home, "init", "-q", "-b", "main")
        git(self.home, "add", "-A")
        git(self.home, "commit", "-q", "-m", "start")
        (self.home / "src/home/glossary.py").write_text('COLUMNS = ("glossed", "more")\n')

        def changed(*extra):
            js = self.tmp / "i.json"
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(impact_graph.main(["impact", str(self.home), "--base", "main", "--json", str(js),
                                                    *extra]), 0)
            return json.loads(js.read_text())["changed"]

        self.assertEqual(changed(), {})  # a glossary edit seeds nothing
        self.assertEqual(changed("--doc-modules", ""), {"home.glossary:COLUMNS": "modified"})

    def test_cli_writes_no_cache_unless_asked(self):
        home = self.tmp / "home_dir"
        home.mkdir()
        saved = {k: os.environ.get(k) for k in ("HOME", "XDG_CACHE_HOME")}
        os.environ["HOME"] = str(home)
        os.environ["XDG_CACHE_HOME"] = str(home / ".cache")
        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(impact_graph.main(["graph", str(self.home)]), 0)
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        self.assertEqual(list(home.rglob("*")), [])  # nothing under the home folder
        self.assertIsNone(impact_graph._cache(None).folder)
        folder = self.tmp / "facts"
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(impact_graph.main(["graph", str(self.home), "--cache", str(folder)]), 0)
        self.assertTrue(any(folder.rglob("*.json")))

    def test_cli_unusable_input(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(impact_graph.main(["graph", str(self.tmp / "missing")]), 2)


class TestIncompleteInput(Base):
    """An input that is not whole stops the run or is named; it never passes for a whole one (#174)."""

    def test_a_missing_git_object_stops_the_run(self):
        git(self.home, "init", "-q", "-b", "main")
        git(self.home, "add", "-A")
        git(self.home, "commit", "-q", "-m", "start")
        blob = git(self.home, "rev-parse", "HEAD:src/home/api.py").strip()
        (self.home / ".git/objects" / blob[:2] / blob[2:]).unlink()
        cache = self.tmp / "cache"
        err = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(err):
            code = impact_graph.main(["graph", str(self.home), "--rev", "main", "--cache", str(cache)])
        self.assertEqual(code, 2)
        self.assertIn("src/home/api.py", err.getvalue())
        self.assertFalse([f for f in cache.rglob("*") if blob in f.name or f.is_file() and blob in f.read_text()])

    def test_a_file_edited_while_the_folder_is_read_stops_the_run(self):
        tree = WorkTree(self.home)
        listed = tree.files()
        api = self.home / "src/home/api.py"
        api.write_text(api.read_text() + "\nX = 1\n")
        with self.assertRaisesRegex(SystemExit, "edited while"):
            tree.read("src/home/api.py", listed["src/home/api.py"])
        api.unlink()
        with self.assertRaisesRegex(SystemExit, "run it again"):
            tree.read("src/home/api.py", listed["src/home/api.py"])

    def test_the_second_of_two_folders_is_left_out_and_named(self):
        renamed = shutil.copytree(self.home, self.tmp / "Copy")
        same_name = write_tree(self.tmp / "elsewhere/Home", {"src/other/__init__.py": "def only_here():\n    return 1\n"})
        graph = self.graph(self.home, renamed, same_name)
        self.assertEqual(graph.bricks, ["Home"])
        self.assertEqual(len(graph.not_used), 2)
        self.assertIn("package home", graph.not_used[0])
        self.assertIn("a folder named Home", graph.not_used[1])
        self.assertFalse([n for n in graph.nodes if "only_here" in n])
        err = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(err):
            self.assertEqual(impact_graph.main(["graph", str(self.home), str(renamed)]), 0)
        self.assertEqual(err.getvalue().count("not read: "), 1)


class TestDefinedTwice(Base):
    """A property's getter and setter have one name: an edit of either is a change (#176)."""

    PROPERTY = """\
        from .api import run


        class Box:
            @property
            def size(self):
                import json
                return {"getter_key": run(1, json)}

            @size.setter
            def size(self, value):
                self.saved = {"setter_key": value}
        """

    def test_an_edit_of_either_is_a_change(self):
        path = self.home / "src/home/box.py"
        write_tree(self.home, {"src/home/box.py": self.PROPERTY})
        before = self.graph(self.home)
        whole = path.read_text()
        for old, new in (("run(1", "run(2"), (": value}", ": [value]}")):
            path.write_text(whole.replace(old, new))
            self.assertEqual(changed_scopes(before, self.graph(self.home), "Home"), {"home.box:Box.size": "modified"})

    def test_both_write_and_both_call(self):
        write_tree(self.home, {"src/home/box.py": self.PROPERTY})
        graph = self.graph(self.home)
        self.assertEqual(graph.nodes["home.box:Box.size"].keys, ["getter_key", "setter_key"])
        self.assertIn("home.api:run", graph.edges["home.box:Box.size"])

    def test_the_getter_s_own_names_are_not_the_setter_s(self):
        """The getter's local import is resolved in the getter."""
        write_tree(self.home, {"src/home/box.py": """\
            class Box:
                @property
                def size(self):
                    from .api import measure
                    return measure(1)

                @size.setter
                def size(self, value):
                    self.saved = value
            """})
        self.assertIn("home.api:measure", self.graph(self.home).edges["home.box:Box.size"])


class TestImpact(Base):
    def edit(self, rel: str, old: str, new: str) -> None:
        path = self.home / rel
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new))

    def test_change_reaches_callers_and_outputs_across_bricks(self):
        base = self.graph()
        self.edit("src/home/api.py", "return x + 1", "return x + 2")
        head = self.graph()
        changes = changed_scopes(base, head, "Home")
        self.assertEqual(changes, {"home.api:measure.inner": "modified"})
        dist = affected(head, changes)
        self.assertEqual(dist["home.api:measure"], 1)
        self.assertEqual(dist["home.api:run"], 2)
        self.assertEqual(dist["user.entry:go"], 2)  # go calls measure directly
        self.assertNotIn("user.entry:untouched", dist)
        outs = affected_outputs(head, dist)
        self.assertEqual(outs["key:area"]["distance"], 1)
        self.assertNotIn("file:features.csv", outs)  # write_table does not read the changed code
        self.assertEqual(set(affected(head, changes, max_depth=1)), {"home.api:measure.inner", "home.api:measure"})

    def test_docstring_change_is_no_change(self):
        base = self.graph()
        self.edit("src/home/api.py", '"""Run the brick."""', '"""Run the brick, documented better."""')
        self.assertEqual(changed_scopes(base, self.graph(), "Home"), {})

    def test_constant_change(self):
        base = self.graph()
        self.edit("src/home/codes.py", '"HOME_BAD_INPUT"', '"HOME_INPUT_BAD"')
        head = self.graph()
        changes = changed_scopes(base, head, "Home")
        self.assertEqual(changes, {"home.codes:BAD_INPUT": "modified"})
        self.assertIn("code:HOME_INPUT_BAD", affected_outputs(head, affected(head, changes)))

    def test_documentation_change_seeds_nothing(self):
        write_tree(self.home, {"src/home/glossary.py": 'GLOSSARY = {"area": "the area"}\n'})
        base = self.graph()
        write_tree(self.home, {"src/home/glossary.py": 'GLOSSARY = {"area": "the area, in px"}\n'})
        self.assertEqual(changed_scopes(base, self.graph(), "Home"), {})

    def test_data_file_change(self):
        base = self.graph()
        (self.home / "src/home/defaults.toml").write_text("scale = 2\n")
        head = self.graph()
        self.assertEqual(changed_scopes(base, head, "Home"),
                         {"home.config:defaults": "data file src/home/defaults.toml"})

    def test_added_and_removed(self):
        base = self.graph()
        self.edit("src/home/tables.py", "def write_table(", "def write_rows(")
        changes = changed_scopes(base, self.graph(), "Home")
        self.assertEqual(changes["home.tables:write_rows"], "added")
        self.assertEqual(changes["home.tables:write_table"], "removed")

    def test_producers_closure(self):
        g = self.graph()
        reach = producers_closure(g, ["home.api:run"])
        self.assertIn("home.api:measure.inner", reach)
        self.assertNotIn("user.entry:go", reach)


class TestHistory(Base):
    """A brick as a git repository with one merged pull request that regenerated a golden file."""

    def setUp(self) -> None:
        super().setUp()
        repo = self.home
        write_tree(repo, {
            "tests/fixtures/expected.csv": "area,perimeter,stat_q10,run/path\n2,5,1,a\n",
            "src/home/definitions.py": 'UNIT = "px"\nDEFINITION_VERSIONS = {"area": (1, "a"), "perimeter": (1, "p")}\n',
        })
        git(repo, "init", "-q", "-b", "main")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "start")
        git(repo, "checkout", "-q", "-b", "change")
        api = repo / "src/home/api.py"
        api.write_text(api.read_text().replace("return x + 1", "return x + 10"))
        (repo / "tests/fixtures/expected.csv").write_text("area,perimeter,stat_q10,run/path\n11,5,1,b\n")
        (repo / "src/home/definitions.py").write_text(
            'UNIT = "pixel"\nDEFINITION_VERSIONS = {"area": (2, "b"), "perimeter": (1, "p")}\n')
        git(repo, "commit", "-q", "-am", "area counts differently")
        git(repo, "checkout", "-q", "main")
        git(repo, "merge", "-q", "--no-ff", "change", "-m", "Merge pull request #7 from org/change")
        self.repo = repo

    def test_merged_prs_and_truth(self):
        prs = history.merged_prs(self.repo, "main")
        self.assertEqual([p["pr"] for p in prs], [7])
        t = history.truth(self.repo, prs[0]["base"], prs[0]["head"])
        self.assertEqual(t["changed"], ["area"])
        self.assertEqual(t["universe"], ["area", "perimeter", "stat_q10"])  # "run/path" is data, not a name
        self.assertEqual(history.candidates(self.repo, branch="main"), prs)

    def test_git_tree_reads_a_revision(self):
        tree = GitTree(self.repo, "main~1")
        files = tree.files()
        self.assertIn("src/home/api.py", files)
        self.assertIn(b"x + 1", tree.read("src/home/api.py", files["src/home/api.py"]))
        tree.close()

    def test_validate_pr(self):
        pr = history.merged_prs(self.repo, "main")[0]
        result = history.validate_pr(self.repo, pr, FactCache(), "Home")
        d0, d1 = result["depths"]["0"], result["depths"]["1"]
        # the register's record seeds nothing; the rest of its module (UNIT) is code and does
        self.assertEqual(result["changed_by_reason"], {"modified": 2})
        self.assertEqual((d0["tp"], d0["fp"], d0["fn"]), (0, 0, 1))  # inner writes no key
        self.assertEqual((d1["tp"], d1["fn"]), (1, 0))  # measure writes "area" and "{}_q10"
        self.assertEqual(d1["predicted_in_universe"], 2)  # stat_q10 predicted, not changed: a false positive
        self.assertEqual(result["localization"]["found"], 1)

    def test_cli_validate_and_impact(self):
        md = self.tmp / "v.md"
        with redirect_stderr(io.StringIO()):
            self.assertEqual(impact_graph.main(["validate", str(self.repo), "--branch", "main", "--markdown", str(md)]), 0)
        self.assertIn("| Home | #7 |", md.read_text())
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            self.assertEqual(impact_graph.main(["impact", str(self.repo), "--base", "main~1", "--head", "main",
                                                "--with", str(self.user)]), 0)
        self.assertIn("`home.api:measure.inner` (modified)", out.getvalue())
        self.assertIn("User: ", out.getvalue())

    def test_cli_impact_starts_at_the_merge_base_and_lists_removed_outputs(self):
        repo = self.repo
        git(repo, "checkout", "-q", "-b", "topic")
        api = repo / "src/home/api.py"
        api.write_text(api.read_text().replace('"area": inner(v), ', ""))
        (repo / "src/home/tables.py").write_text("def write_table(path, rows):\n    return None\n")
        git(repo, "commit", "-q", "-am", "drop a column")
        git(repo, "checkout", "-q", "main")
        write_tree(repo, {"src/home/later.py": 'def later():\n    return {"later_key": 1}\n'})
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "main moves on")
        git(repo, "checkout", "-q", "topic")
        for extra in ([], ["--head", "topic"]):
            js = self.tmp / "i.json"
            out = io.StringIO()
            with redirect_stdout(out), redirect_stderr(io.StringIO()):
                self.assertEqual(impact_graph.main(["impact", str(repo), "--base", "main", "--json", str(js), *extra]), 0)
            data = json.loads(js.read_text())
            self.assertEqual(data["changed"], {"home.api:measure": "modified", "home.tables:write_table": "modified"})
            self.assertEqual(data["outputs_removed"], {"file:features.csv": ["home.tables:write_table"],
                                                       "key:area": ["home.api:measure", "home.tables:write_table"],
                                                       "key:perimeter": ["home.tables:write_table"]})
            # both columns are still in the definition register, which writes nothing
            self.assertIn("- `key:perimeter` (was: `home.tables:write_table`)", out.getvalue())
        with redirect_stderr(io.StringIO()):
            self.assertEqual(impact_graph.main(["impact", str(repo), "--base", "no-such-rev"]), 2)

    def test_an_output_named_at_run_time_is_to_check_not_gone(self):
        repo = self.repo
        api = repo / "src/home/api.py"
        api.write_text(api.read_text().replace('{"area": inner(v), f"{\'stat\'}_q10": v}',
                                               '{"are" + v: inner(v), f"{v}{v}": v}'))
        (repo / "src/home/tables.py").write_text("def write_table(path, rows):\n    return None\n")
        js, out = self.tmp / "i.json", io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            self.assertEqual(impact_graph.main(["impact", str(repo), "--base", "main", "--json", str(js)]), 0)
        self.assertEqual(json.loads(js.read_text())["outputs_removed_maybe"], {"key:area": ["key:are{}"]})
        self.assertIn("perhaps written as `key:are{}`", out.getvalue())
        self.assertIn("Output names not found any more: check", out.getvalue())
        self.assertNotIn("no longer written", out.getvalue())
        self.assertIn("name is made at run time, so not listed: 1, in `home.api:measure`", out.getvalue())

    def test_a_brick_reached_by_a_name_alone_is_said(self):
        other = write_tree(self.tmp / "Third", {"src/third/__init__.py": """\
            from home import run


            def show(x):
                run(1, 2)
                return x.scale_of()
            """})
        api = self.repo / "src/home/api.py"
        api.write_text(api.read_text().replace("def scale_of(self):\n        return self.scale",
                                               "def scale_of(self):\n        return self.scale + 1"))
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            self.assertEqual(impact_graph.main(["impact", str(self.repo), "--base", "main", "--with", str(other),
                                                "--dynamic"]), 0)
        self.assertIn("- `third:show` reads something named like `home.api:Settings.scale_of`", out.getvalue())

    def test_removed_scope_reaches_its_callers(self):
        repo = self.repo
        api = repo / "src/home/api.py"
        api.write_text(api.read_text().replace("    def helper(self):\n        return self.scale\n", ""))
        js = self.tmp / "i.json"
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(impact_graph.main(["impact", str(repo), "--base", "main", "--json", str(js)]), 0)
        data = json.loads(js.read_text())
        self.assertEqual(data["changed"], {"home.api:Settings": "modified", "home.api:Settings.helper": "removed"})
        self.assertEqual(data["affected"]["home.api:Settings.doubled"], 0)

    def test_cli_validate_warns_on_unknown_prs(self):
        err = io.StringIO()
        with redirect_stderr(err), redirect_stdout(io.StringIO()):
            code = impact_graph.main(["validate", str(self.repo), "--branch", "main", "--prs", "Home:7,Home:99,Nope:1"])
        self.assertEqual(code, 0)
        self.assertIn("Home #99 is not a merge", err.getvalue())
        self.assertIn("brick 'Nope'", err.getvalue())
        self.assertNotIn("Home #7 is not", err.getvalue())

    def test_default_branch_is_the_remote(self):
        self.assertEqual(history.DEFAULT_BRANCH, "origin/main")
        with self.assertRaises(subprocess.CalledProcessError):  # no remote here: no silent local fallback
            history.merged_prs(self.repo)

    def test_matching(self):
        self.assertEqual(history.covered(["nematic_bend"], ["nematic_bend_q10", "nematic_bendx", "nematic_bend"]),
                         {"nematic_bend_q10", "nematic_bend"})
        self.assertEqual(history.covered(["{}_q10"], ["a_q10", "q10", "a_q50"]), {"a_q10"})

    def test_golden_change_csv(self):
        changed, every = history.golden_change(b"a,b,c\n1,2,3\n", b"a,b,d\n1,5,3\n", "t.csv")
        self.assertEqual(changed, {"b", "c", "d"})  # b's value, c removed, d added; a unchanged
        self.assertEqual(every, {"a", "b", "c", "d"})
        changed, _ = history.golden_change(b"a\tb\n1\t2\n", b"a\tb\n1\t2\n", "t.tsv")
        self.assertEqual(changed, set())

    def test_golden_change_csv_with_two_columns_of_one_name(self):
        for new in (b"a,b,a\n9,2,3\n", b"a,b,a\n1,2,9\n", b"a,b\n1,2\n"):
            self.assertEqual(history.golden_change(b"a,b,a\n1,2,3\n", new, "t.csv"), ({"a"}, {"a", "b"}))

    def test_a_key_that_appears_with_null_is_a_change(self):
        self.assertEqual(history.golden_change(b'{"a": 1}', b'{"a": 1, "b": null}', "t.json"), ({"b"}, {"a", "b"}))
        self.assertEqual(history.golden_change(b'{"a": 1, "b": null}', b'{"a": 1}', "t.json"), ({"b"}, {"a", "b"}))

    def test_a_squashed_commit_is_not_a_merge(self):
        (self.repo / "src/home/codes.py").write_text("BAD_INPUT = 'X'\n")
        git(self.repo, "commit", "-q", "-am", "Merge pull request #8 from org/squashed")
        self.assertEqual([p["pr"] for p in history.merged_prs(self.repo, "main")], [7])

    def test_truth_kinds(self):
        pr = history.merged_prs(self.repo, "main")[0]
        self.assertEqual(history.truth(self.repo, pr["base"], pr["head"], ("csv",))["changed"], ["area"])
        only_registers = history.truth(self.repo, pr["base"], pr["head"], ("registers",))
        self.assertEqual(only_registers["universe"], ["area", "perimeter"])
        self.assertEqual(history.truth(self.repo, pr["base"], pr["head"], ("json",))["changed"], [])

    def test_golden_change_json(self):
        changed, every = history.golden_change(b'{"a": {"x": 1, "y": [1, 2]}, "b": 2}',
                                               b'{"a": {"x": 1, "y": [1, 3]}, "c": 2}', "f.json")
        self.assertEqual(changed, {"y", "b", "c"})
        self.assertEqual(every, {"x", "y", "b", "c"})


class LostCallers(unittest.TestCase):
    """ADR 0018 check 3: a warning when a change takes away a function's last caller."""

    FILES = {
        "src/pkg/__init__.py": "from .units import check_unit\n__all__ = ['check_unit']\n",
        "src/pkg/units.py": """\
            def check_unit(x):
                return x

            def never_called():
                return 1

            def loop(n):
                return loop(n - 1) if n else 0

            class Thing:
                def method(self):
                    return 1
            """,
        "src/pkg/run.py": """\
            from .units import Thing, check_unit, loop

            def run(x):
                thing = Thing()
                thing.method()
                loop(3)
                return check_unit(x)
            """,
        "tests/test_units.py": """\
            from pkg.units import check_unit

            def test_it():
                assert check_unit(1) == 1
            """,
    }

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.repo = write_tree(self.tmp / "Brick", self.FILES)
        self.git("init", "-q", "-b", "main")
        self.commit()

    def git(self, *args: str) -> None:
        subprocess.run(["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                       check=True, capture_output=True)

    def commit(self) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")

    def lost(self, *extra: str) -> dict:
        out = self.tmp / "out.json"
        with redirect_stdout(io.StringIO()) as text:
            code = impact_graph.main(["callers", str(self.repo), "--base", "main", "--json", str(out), *extra])
        self.assertEqual(code, 0)  # it warns, it never blocks
        self.text = text.getvalue()
        return json.loads(out.read_text())["lost_last_caller"]

    def rewrite(self, body: str) -> None:
        (self.repo / "src/pkg/run.py").write_text(textwrap.dedent(body), encoding="utf-8")

    def test_nothing_changed_means_no_warning(self) -> None:
        self.assertEqual(self.lost(), {})  # never_called had no caller before either
        self.assertIn("0 function(s) lost their last caller", self.text)

    def test_a_lost_last_caller_is_reported_with_who_used_it(self) -> None:
        self.rewrite("def run(x):\n    return x\n")
        lost = self.lost()
        # its test, its export and its own recursion do not count; the method is left out
        self.assertEqual(sorted(lost), ["pkg.units:check_unit", "pkg.units:loop"])
        self.assertEqual(lost["pkg.units:check_unit"],
                         {"file": "src/pkg/units.py", "line": 1, "used_by": ["pkg.run:run"]})
        self.assertIn("src/pkg/units.py:1", self.text)

    def test_two_revisions_read_from_git(self) -> None:
        self.git("switch", "-q", "-c", "change")
        self.rewrite("from .units import loop\n\ndef run(x):\n    return loop(x)\n")
        self.commit()
        self.assertEqual(sorted(self.lost("--head", "change")), ["pkg.units:check_unit"])

    def test_another_caller_keeps_it(self) -> None:
        self.rewrite("from .units import check_unit, loop\n\ndef other(x):\n    return check_unit(loop(x))\n")
        self.assertEqual(self.lost(), {})

    def test_a_removed_function_is_not_reported(self) -> None:
        self.rewrite("def run(x):\n    return x\n")
        (self.repo / "src/pkg/units.py").write_text("X = 1\n", encoding="utf-8")
        (self.repo / "src/pkg/__init__.py").write_text("", encoding="utf-8")
        self.assertEqual(self.lost(), {})

    def test_a_caller_in_another_brick_counts_when_it_is_given(self) -> None:
        other = write_tree(self.tmp / "Other", {
            "src/other/__init__.py": "", "src/other/use.py":
            "from pkg.units import check_unit\n\ndef go():\n    return check_unit(1)\n"})
        self.rewrite("from .units import loop\n\ndef run(x):\n    return loop(x)\n")
        self.assertEqual(sorted(self.lost()), ["pkg.units:check_unit"])
        self.assertEqual(self.lost("--with", str(other)), {})

    def test_a_file_that_no_longer_parses_is_named(self) -> None:
        self.rewrite("def run(x:\n")
        self.lost()
        self.assertIn("Not read (does not parse)", self.text)

    def test_a_file_that_never_parsed_is_named(self) -> None:
        """It may hold the last caller, whenever it stopped parsing."""
        (self.repo / "src/pkg/old.py").write_text("def broken(:\n", encoding="utf-8")
        self.commit()
        self.rewrite("def run(x):\n    return x\n")
        self.assertIn("pkg.units:check_unit", self.lost())
        self.assertIn("src/pkg/old.py", self.text)

    def test_an_unknown_revision_exits_2(self) -> None:
        for extra in (["--base", "nowhere"], ["--base", "main", "--head", "nowhere"]):
            with redirect_stderr(io.StringIO()):
                self.assertEqual(impact_graph.main(["callers", str(self.repo), *extra]), 2)


if __name__ == "__main__":
    unittest.main()
