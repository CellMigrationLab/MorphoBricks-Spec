"""Self-tests of ``tools/topology.py``, ``tools/graph/topology.py`` and ``tools/graph/duplicates.py``.

Every test builds small bricks (fixture packages) in a throwaway folder; none reads a real brick.
Run with ``python -I -m pytest tools`` or ``python -I -m unittest discover -s tools``.
"""

from __future__ import annotations

import ast
import io
import json
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import topology as cli  # noqa: E402
from graph import copies, duplicates, topology  # noqa: E402

LOW = {
    "src/morphobricks_normalization/__init__.py": "from .maths import spread\n",
    "src/morphobricks_normalization/maths.py": """\
        import numpy as np

        SCALE = 1.4826


        def spread(values):
            \"\"\"The robust SD.\"\"\"
            centre = np.median(values)
            return SCALE * np.median(np.abs(values - centre), axis=0)


        def shifted(values, low, high):
            clipped = np.clip(values, low, high)
            return (clipped - low) / (high - low + 1e-8)
        """,
}
HIGH = {
    "src/cellpatcher/__init__.py": """\
        from typing import TYPE_CHECKING

        from . import work

        if TYPE_CHECKING:
            import torch
        """,
    "src/cellpatcher/work.py": """\
        import numpy as np
        import pandas

        from morphobricks_normalization.maths import spread
        from . import other

        SCALE = 1.4826022


        def my_spread(data: np.ndarray) -> float:
            middle = np.median(data)
            return SCALE * np.median(np.abs(data - middle), axis=0)


        def shifted(x, a, b):
            c = np.clip(x, a, b)
            return (c - a) / (b - a + 1e-6)


        def entry(x):
            return spread(x) + other.helper(x)


        def forgotten_function(x):
            return x


        class Base:
            def run(self):
                \"\"\"To be written by a subclass.\"\"\"
                raise NotImplementedError
        """,
    "src/cellpatcher/other.py": """\
        from . import work


        def helper(x):
            import torch

            return work.my_spread(x)
        """,
}


def write(root: Path, files: dict[str, str]) -> str:
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(text), encoding="utf-8")
    return str(root)


def function(text: str) -> ast.AST:
    return ast.parse(textwrap.dedent(text)).body[0]


class Shapes(unittest.TestCase):
    def test_local_names_docstrings_and_annotations_do_not_count(self):
        a = function("def f(a: int) -> int:\n    'doc'\n    b = a + 1\n    return g(b)\n")
        b = function("def h(x):\n    y = x + 1\n    return g(y)\n")
        self.assertEqual(duplicates.function_shape(a), duplicates.function_shape(b))

    def test_what_is_called_and_the_constants_count(self):
        base = duplicates.function_shape(function("def f(a):\n    return np.mean(a) + 1\n"))
        self.assertNotEqual(base, duplicates.function_shape(function("def f(a):\n    return np.median(a) + 1\n")))
        other = function("def f(a):\n    return np.mean(a) + 2\n")
        self.assertNotEqual(base, duplicates.function_shape(other))
        self.assertEqual(duplicates.function_shape(function("def f(a):\n    return np.mean(a) + 1\n"), False),
                         duplicates.function_shape(other, False))

    def test_a_formula_in_a_nested_function_is_one_place(self):
        text = textwrap.dedent("""\
            def outer(a, b, c):
                def inner(a, b, c):
                    return np.sqrt((a - b) ** 2 + (b - c) ** 2 + (a - c) ** 2) / (a + b + c)
                return inner(a, b, c)
            """)
        units = duplicates.units_of(text, "B", "src/b/m.py", "b.m")
        self.assertEqual({u.qual.rsplit(".", 1)[-1] for u in units}, {"outer", "inner"})
        self.assertEqual(duplicates.formula_groups(units), [])


class Imports(unittest.TestCase):
    def edges(self, modules):
        return topology.import_edges({k: (textwrap.dedent(v), p) for k, (v, p) in modules.items()})

    def test_relative_and_lazy_imports(self):
        edges = self.edges({"a": ("from . import b\n", True), "a.b": ("def f():\n    from .c import x\n", False),
                            "a.c": ("import numpy.linalg\n", False)})
        self.assertEqual({(e.source, e.target, e.lazy) for e in edges},
                         {("a", "a.b", False), ("a.b", "a.c", True), ("a.c", "numpy", False)})

    def test_only_an_import_against_the_order_is_upward(self):
        edges = self.edges({"morphobricks_normalization": ("import cellpatcher\n", True),
                            "cellpatcher": ("import morphobricks_normalization\nimport numpy\n", True)})
        self.assertEqual([(e.source, e.target) for e in topology.upward(edges)],
                         [("morphobricks_normalization", "cellpatcher")])

    def test_an_import_between_two_bricks_of_one_layer_is_upward(self):
        edges = self.edges({"morphoobjects": ("import morphorelate\n", True),
                            "morphorelate": ("import morphoobjects\n", True)})
        self.assertEqual({(e.source, e.target) for e in topology.upward(edges)},
                         {("morphoobjects", "morphorelate"), ("morphorelate", "morphoobjects")})

    def test_cycles_with_and_without_lazy_imports(self):
        modules = {"p": ("", True), "p.a": ("from . import b\n", False), "p.b": ("from . import c\n", False),
                   "p.c": ("def f():\n    from . import a\n", False)}
        edges = self.edges(modules)
        self.assertEqual(topology.cycles(edges, set(modules)), [])
        self.assertEqual(topology.cycles(edges, set(modules), lazy=True), [["p.a", "p.b", "p.c"]])

    def test_heavy_packages_follow_parents_and_skip_lazy_imports(self):
        modules = {"p": ("import torch\n", True), "p.a": ("def f():\n    import pandas\n", False),
                   "q": ("from p.a import f\n", True)}
        found = topology.heavy_at_import(self.edges(modules), set(modules), "q")
        self.assertEqual(found, {"torch": ["q", "p.a", "p", "torch"]})


class Ranks(unittest.TestCase):
    EDGES = {"a": {"c"}, "b": {"c"}, "c": {"d"}}

    def test_dependents_are_transitive(self):
        self.assertEqual([topology.dependents(self.EDGES, n) for n in "abcd"], [0, 0, 2, 3])
        self.assertEqual(topology.dependents({"a": {"b"}, "b": {"a"}}, "a"), 1)

    def test_pagerank_sums_to_one_and_favours_the_shared_code(self):
        rank = topology.pagerank(self.EDGES)
        self.assertAlmostEqual(sum(rank.values()), 1)
        self.assertEqual(sorted(rank, key=rank.get)[-1], "d")
        self.assertEqual(topology.pagerank({}), {})

    def test_a_scope_shares_its_rank_between_the_scopes_it_uses(self):
        rank = topology.pagerank({"a": {"b", "c"}})
        self.assertAlmostEqual(sum(rank.values()), 1)
        self.assertAlmostEqual(rank["b"], rank["c"])
        self.assertGreater(rank["b"], rank["a"])
        one = topology.pagerank({"a": {"b"}, "c": {"b"}})
        self.assertAlmostEqual(sum(one.values()), 1)

    def test_reports_are_read_by_file_and_function(self):
        cover = {"files": {"/x/src/p/a.py": {"functions": {
            "": {"summary": {"percent_covered": 0}}, "K.f": {"summary": {"percent_covered": 75}}}}}}
        self.assertEqual(topology.coverage_of(cover), {("src/p/a.py", "K.f"): 0.25})
        ruff = [{"filename": "/x/src/p/a.py", "message": "`f` is too complex (18 > 10)"},
                {"filename": "/x/tests/a.py", "message": "`f` is too complex (30 > 10)"}]
        self.assertEqual(topology.complexity_of(ruff), {("src/p/a.py", "f"): 18})

    def test_stubs(self):
        self.assertEqual(topology.stubs("def f():\n    'd'\n    raise NotImplementedError\n\ndef g():\n    raise E\n"),
                         {1})


class Command(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.bricks = [write(self.root / "low", LOW), write(self.root / "high", HIGH)]

    def run_cli(self, *args) -> dict:
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(cli.main([*args]), 0)
        return json.loads(out.getvalue())

    def test_duplicates(self):
        found = self.run_cli("duplicates", *self.bricks, "--across", "--minimum", "10")
        self.assertEqual(len(found["exact twins"]), 1)
        self.assertIn("my_spread", " ".join(found["exact twins"][0]))
        names = {p.split()[-1] for g in found["twins but for a constant"] for p in g}
        self.assertEqual(names, {"spread", "my_spread", "shifted"})
        self.assertEqual(len(found["constants of one name in several bricks"]["SCALE"]), 2)

    def test_across_leaves_out_a_twin_inside_one_brick(self):
        body = "def {}(values):\n    return sum(abs(v - 3) for v in values) / (1 + len(values))\n"
        write(self.root / "low", {"src/morphobricks_normalization/a.py": body.format("first"),
                                  "src/morphobricks_normalization/b.py": body.format("second")})
        everywhere = self.run_cli("duplicates", *self.bricks, "--minimum", "10")
        self.assertIn("first", json.dumps(everywhere["exact twins"]))
        across = self.run_cli("duplicates", *self.bricks, "--across", "--minimum", "10")
        self.assertNotIn("first", json.dumps(across))

    def test_a_vendored_copy_is_not_reported(self):
        for brick in self.bricks:
            path = next(Path(brick).glob("src/*")) / "_brick_settings.py"
            path.write_text("def f(a, b):\n    return [x + 1 for x in a if x not in b and x > 2]\n", encoding="utf-8")
        found = self.run_cli("duplicates", *self.bricks, "--minimum", "5")
        self.assertNotIn("_brick_settings", json.dumps(found))

    def test_imports(self):
        found = self.run_cli("imports", *self.bricks)
        self.assertEqual(found["against the brick order"], [])
        self.assertEqual(found["cycles at import time"], [["cellpatcher.other", "cellpatcher.work"]])
        self.assertEqual(found["heavy packages loaded by import"],
                         {"cellpatcher": {"pandas": "cellpatcher -> cellpatcher.work -> pandas"},
                          "morphobricks_normalization": {}})

    def test_risk(self):
        report = self.root / "reports" / "high" / "abc"
        report.mkdir(parents=True)
        functions = {n: {"summary": {"percent_covered": 50}} for n in ("my_spread", "Base.run", "forgotten_function")}
        (report / "coverage.json").write_text(json.dumps(
            {"files": {"src/cellpatcher/work.py": {"functions": functions}}}), encoding="utf-8")
        (report / "complexity.json").write_text(json.dumps(
            [{"filename": "src/cellpatcher/work.py", "message": "`my_spread` is too complex (12 > 10)"}]),
            encoding="utf-8")
        found = self.run_cli("risk", *self.bricks, "--reports", str(self.root / "reports"))
        self.assertEqual(found["reports read"], {"high": "abc"})
        self.assertEqual(found["risk"][0]["id"], "cellpatcher.work:my_spread")
        self.assertEqual((found["risk"][0]["complexity"], found["risk"][0]["dependents"]), (12, 2))
        self.assertNotIn("cellpatcher.work:Base.run", {r["id"] for r in found["risk"]})
        self.assertTrue(any("forgotten_function" in line for line in found["nothing refers to"]))

    def test_a_folder_without_a_package_is_refused(self):
        with self.assertRaises(SystemExit):
            cli.main(["imports", str(self.root)])


BODY = """\
def {name}(values, low):
    kept = [v for v in values if v > low]
    total = sum(kept)
    return total / {number} if kept else None
"""


class Copies(unittest.TestCase):
    """ADR 0018 check 4: functions written again in another brick, against each brick's own list."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.bricks = {}
        for package in topology.LAYERS:  # every brick, each with a function of its own
            self.bricks[package] = Path(write(self.root / package.upper(), {f"src/{package}/__init__.py": "",
                                                                            f"src/{package}/m.py": "X = 1\n"}))

    def put(self, package, name="mean_above", number=3, extra=""):
        (self.bricks[package] / f"src/{package}/m.py").write_text(BODY.format(name=name, number=number) + extra,
                                                                 encoding="utf-8")

    def run_cli(self, *args, bricks=None, code=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(cli.main(["copies", *map(str, bricks or self.bricks.values()), *map(str, args)]), code)
        return out.getvalue() + err.getvalue()

    def data(self, *args, **more):
        path = self.root / "out.json"
        self.run_cli("--json", path, *args, **more)
        return json.loads(path.read_text(encoding="utf-8"))

    def entries(self, package):
        return json.loads((self.bricks[package] / "tools/copies.json").read_text(encoding="utf-8"))["entries"]

    def test_the_home_owns_the_code_and_the_others_hold_copies(self):
        self.put("morphobricks_normalization")
        self.put("cellpatcher", "renamed")
        found = self.data()
        self.assertEqual(found["families"], 1)
        self.assertEqual(found["counts"]["MORPHOBRICKS_NORMALIZATION"]["copies"], 0)
        self.assertEqual(found["counts"]["CELLPATCHER"]["not listed"], 1)
        self.assertEqual(found["not listed"], [["MORPHOBRICKS_NORMALIZATION/src/morphobricks_normalization/m.py:1 mean_above",
                                                "CELLPATCHER/src/cellpatcher/m.py:1 renamed (copy)"]])

    def test_without_a_home_every_brick_holds_a_copy(self):
        self.put("cellpatcher")  # the lowest of the two, and no home for shared code
        self.put("morphofeature")
        counts = self.data()["counts"]
        self.assertEqual((counts["CELLPATCHER"]["copies"], counts["MORPHOFEATURE"]["copies"]), (1, 1))
        self.assertIn("the Spec, preprocessing or normalization", self.run_cli())

    def test_normalization_owns_what_both_homes_hold(self):
        for package in ("morphobricks_normalization", "morphobricks_preprocessing", "cellpatcher"):
            self.put(package)
        counts = self.data()["counts"]
        self.assertEqual([counts[b.upper()]["copies"] for b in (*copies.HOMES, "cellpatcher")], [0, 1, 1])

    def test_pairs_with_a_common_member_are_one_family(self):
        longer = "\n\ndef other(a):\n    return a\n"
        for package in ("morphobricks_normalization", "cellpatcher", "morphofeature"):
            self.put(package, extra=longer)
        self.assertEqual(self.data()["families"], 1)

    def test_a_one_statement_helper_and_a_twin_inside_one_brick_are_left_out(self):
        line = 'def f(a, b):\n    "Doc."\n    return [x + 1 for x in a if x not in b and x > 2 and x < 100 and x != 7]\n'
        for package in ("cellpatcher", "morphofeature"):
            (self.bricks[package] / f"src/{package}/m.py").write_text(line, encoding="utf-8")
        self.put("morphoembed", extra="\n\n" + BODY.format(name="again", number=3))
        self.assertEqual(self.data()["families"], 0)

    def test_a_listed_copy_is_not_reported_and_a_new_one_is(self):
        self.put("morphobricks_normalization")
        self.put("morphofeature")
        out = self.run_cli("--start-list", self.bricks["morphofeature"], "--reason", "to remove in GR6")
        self.assertIn("list started with 1 entries", out)
        self.assertEqual(self.entries("morphofeature"), {"src/morphofeature/m.py::mean_above": {
            "with": ["MORPHOBRICKS_NORMALIZATION"], "reason": "to remove in GR6"}})
        found = self.data()
        self.assertEqual((found["not listed"], found["listed"]), ([], 1))
        self.put("morphoembed")
        found = self.data()
        self.assertEqual(found["counts"]["MORPHOEMBED"]["not listed"], 1)
        self.assertEqual(found["counts"]["MORPHOFEATURE"]["not listed"], 0)

    def test_a_list_only_shrinks(self):
        self.put("morphobricks_normalization")
        self.put("morphofeature")
        brick = self.bricks["morphofeature"]
        self.run_cli("--start-list", brick, "--reason", "x")
        self.put("morphofeature", extra="\n\n" + BODY.format(name="second", number=3))
        self.assertIn("only shrinks", self.run_cli("--start-list", brick, "--reason", "x", code=2))
        self.run_cli("--lower-list", brick)
        self.assertEqual(list(self.entries("morphofeature")), ["src/morphofeature/m.py::mean_above"])  # none added
        (brick / "src/morphofeature/m.py").write_text("X = 1\n", encoding="utf-8")
        self.assertEqual(self.data()["to drop"], {"MORPHOFEATURE": ["src/morphofeature/m.py::mean_above"]})
        self.assertIn("1 entries dropped", self.run_cli("--lower-list", brick))
        self.assertEqual(self.entries("morphofeature"), {})

    def test_a_public_brick_s_list_names_no_private_brick(self):
        for package in ("morphocoverage", "cellpatcher", "morphofeature"):
            self.put(package)
        self.run_cli("--start-list", self.bricks["cellpatcher"], "--reason", "x")
        self.run_cli("--start-list", self.bricks["morphofeature"], "--reason", "x")
        self.assertEqual(next(iter(self.entries("cellpatcher").values()))["with"], ["MORPHOCOVERAGE", "a private brick"])
        self.assertNotIn("MORPHOFEATURE", (self.bricks["cellpatcher"] / "tools/copies.json").read_text())
        self.assertEqual(next(iter(self.entries("morphofeature").values()))["with"], ["CELLPATCHER", "MORPHOCOVERAGE"])

    def test_counts_name_no_function(self):
        self.put("cellpatcher")
        self.put("morphofeature")
        for text in (self.run_cli("--counts"), json.dumps(self.data("--counts"))):
            self.assertNotIn("mean_above", text)
        self.assertIn("mean_above", self.run_cli())

    def test_without_every_brick_nothing_is_dropped_or_written(self):
        self.put("morphobricks_normalization")
        self.put("morphofeature")
        brick = self.bricks["morphofeature"]
        self.run_cli("--start-list", brick, "--reason", "x")
        some = [self.bricks["cellpatcher"], brick]
        self.assertIsNone(self.data(bricks=some)["counts"]["MORPHOFEATURE"]["to drop"])
        self.assertIn("missing", self.run_cli("--lower-list", brick, bricks=some, code=2))
        self.assertEqual(len(self.entries("morphofeature")), 1)

    def test_unusable_input_exits_2(self):
        self.run_cli(bricks=[self.bricks["cellpatcher"]], code=2)
        self.run_cli("--start-list", self.bricks["cellpatcher"], code=2)  # no reason
        path = self.bricks["cellpatcher"] / "tools/copies.json"
        path.parent.mkdir(exist_ok=True)
        for text in ("{", '{"schema": 1, "entries": {"a": {"reason": " "}}}', '{"schema": 2, "entries": {}}', "[]"):
            path.write_text(text, encoding="utf-8")
            with self.subTest(text):
                self.assertIn("copies.json", self.run_cli(code=2))


if __name__ == "__main__":
    unittest.main()
