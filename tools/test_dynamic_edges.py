"""Self-tests of ``--dynamic`` and ``--areas`` (GR3: ``graph/dynamic_facts.py``, ``graph/dynamic_edges.py``).

Every test builds small bricks (fixture packages) in a throwaway folder and links them with GR2's own
builder; none reads a real brick. Run with ``python -I -m pytest tools/test_dynamic_edges.py``.
"""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import impact_graph  # noqa: E402
from graph.build import build  # noqa: E402
from graph.dynamic_edges import KINDS, PREFIX, edge_rows  # noqa: E402
from graph.dynamic_facts import dynamic_facts  # noqa: E402
from graph.facts import FactCache, file_facts  # noqa: E402
from graph.impact import affected, changed_scopes  # noqa: E402
from graph.trees import WorkTree  # noqa: E402

HOST = {
    "pyproject.toml": """\
        [project]
        name = "host"

        [project.scripts]
        host = "host.cli:main"
        """,
    "src/host/__init__.py": """\
        from .cli import main
        FIRST, SECOND = "a", "b"

        def __getattr__(name):
            from .cli import lazy_one
            return lazy_one
        """,
    "src/host/cli.py": """\
        def main():
            return 0

        def lazy_one():
            return 1
        """,
    "src/host/loader.py": """\
        from importlib import import_module
        from importlib.metadata import entry_points

        GROUP = "toy.providers"
        MANIFEST = "provider.json"
        RECORD = "record.json"

        def load_all():
            return [e.load() for e in entry_points(group=GROUP)]

        def import_hook(declared):
            return import_module(declared)

        def read_manifest(folder):
            return (folder / MANIFEST).read_text()

        def unrelated(thing):
            return thing.edge_count

        def read_record(folder):
            return (folder / RECORD).read_text()
        """,
}

PLUGIN = {
    "pyproject.toml": """\
        [project]
        name = "plugin"

        [project.entry-points."toy.providers"]
        plugin = "plugin.provider:create_provider"
        """,
    "setup.py": """\
        from setuptools import setup
        setup(name="plugin", entry_points={"console_scripts": ["plug = plugin.registry:one"]})
        """,
    "src/plugin/__init__.py": "",
    "src/plugin/provider.json": '{"check": {"function": "plugin.checks:check_call"}, "other": "not.a:thing"}\n',
    "src/plugin/provider.py": """\
        \"\"\"Hooks are "plugin.checks:check_call" strings.\"\"\"

        def create_provider():
            return "plugin.checks:Checker.run"

        def only_a_docstring():
            "plugin.checks:check_call"

        def write_record(folder):
            (folder / "record.json").write_text("{}")
        """,
    "src/plugin/checks.py": """\
        def check_call(request):
            return True

        class Checker:
            def run(self):
                return 1
        """,
    "src/plugin/shapes.py": """\
        import logging
        from collections.abc import Iterator
        from contextlib import contextmanager
        from dataclasses import dataclass
        from typing import TYPE_CHECKING, TypeVar

        import torch

        if TYPE_CHECKING:
            from plugin.checks import Checker

        Made = TypeVar("Made")


        class Shape:
            sides: int = 0

            def area(self):
                return 0

            @property
            def edge_count(self):
                return 4

            @property
            def owner(self) -> "Shape":
                return self

            @owner.setter
            def owner(self, value):
                self.kept_owner = value

            def write_text(self):
                return 1

            def widest(self):
                return 1

            def kept_owner(self):
                return 1

            def twice_named(self):
                return 1

            @classmethod
            def make(cls):
                return cls()

            def copy(self: Made) -> Made:
                return self

            def __len__(self):
                return 1

            def name(self):
                return "shape"


        class Square(Shape):
            def area(self):
                return super().area() + 1


        class Mixin:
            def shown(self):
                return self.drawn()


        class Drawing(Mixin):
            def drawn(self):
                return 1

            def twice_named(self):
                return 2


        class Quiet(logging.Filter):
            def filter(self, record):
                return False


        class Net(torch.nn.Module):
            def forward(self, x):
                return x


        @dataclass
        class Box:
            shape: Shape
            checker: "Checker | None" = None


        def make_shape():
            return Shape()


        def make_boxes() -> list[Box]:
            return []


        @contextmanager
        def opened() -> Iterator[Shape]:
            yield Shape()
        """,
    "src/plugin/uses.py": """\
        import copy
        from concurrent.futures import ThreadPoolExecutor

        import host
        from host import FIRST

        from plugin.shapes import Box, Shape, Square, make_boxes, make_shape, opened


        def constructed():
            return Shape().area()

        def annotated(box: Box | None):
            return box.shape.area()

        def quoted(box: Box):
            return box.checker.run()

        def returned():
            return make_shape().area()

        def looped():
            return [b.shape.edge_count for b in make_boxes()]

        def unpacked():
            for _, box in enumerate(make_boxes()):
                return box.shape.area()

        def within():
            with opened() as shape:
                return shape.area()

        def mapped():
            found = {}
            found["a"] = Square()
            return found["a"].area()

        def appended():
            rows = []
            rows.append(Square())
            return rows[0].area()

        def narrowed(thing):
            if isinstance(thing, Square):
                return thing.area()

        def handed(thing):
            return thing.area()

        def hands():
            return handed(Square())

        def generic():
            return Shape.make().copy().area()

        def copied(shape: Shape):
            return copy.copy(shape).area()

        def futures():
            with ThreadPoolExecutor() as pool:
                return pool.submit(make_shape).result().area()

        def ranked(boxes: list[Box]):
            return sorted(boxes, key=lambda b: b.shape.area())

        def filtered(boxes: list[Box]):
            return list(filter(lambda b: b.shape.area(), boxes))

        def through_a_property(shape: Shape):
            return shape.owner.area()

        def told(shape: Shape = Square(), shapes: dict[str, Shape] = None):
            shapes["new"] = Square()
            return shape.area(), shapes["old"].area()

        def tells():
            return told(Square(), {})

        def not_ours(text: str, rows: dict):
            return text.name(), rows.copy(), open("x").name

        def own_data(shape: Shape):
            return shape.sides

        def guessed(thing):
            return thing.edge_count

        def not_guessed(thing):
            return (thing.area(), thing.name(), thing.widest(), thing.kept_owner(), thing.twice_named(),
                    thing.write_text())

        def bound():
            return FIRST

        def lazily():
            return host.lazy_one()
        """,
    "src/plugin/registry.py": """\
        from functools import partial, singledispatch
        import atexit

        import plugin.checks as checks
        import plugin.shapes as shapes

        REGISTRY = {}


        def register(name):
            def wrap(function):
                REGISTRY[name] = function
                return function
            return wrap


        @register("one")
        def one():
            return 1


        @singledispatch
        def show(value):
            return str(value)


        @show.register
        def _show_int(value: int):
            return value


        def _visit_a():
            return 1


        TABLE = {"a": _visit_a}
        atexit.register(_visit_a)


        class Visitor:
            def visit(self, kind):
                return getattr(self, f"on_{kind}")()

            def on_a(self):
                return 1

            def other(self):
                return partial(self.on_a), getattr(self, "on_a"), getattr(self, "missing", None)


        def by_name(name):
            return getattr(checks, "check_call"), getattr(shapes, name)


        def pooled(pool):
            return pool.submit(one)
        """,
    "tests/conftest.py": """\
        import pytest

        from plugin.shapes import Shape


        @pytest.fixture
        def shape():
            return Shape()


        @pytest.fixture(name="renamed")
        def _renamed():
            yield Shape()
        """,
    "tests/helpers.py": """\
        from plugin.shapes import Shape

        def build_one():
            return Shape()
        """,
    "tests/test_plugin.py": """\
        import pytest
        from helpers import build_one

        from plugin.shapes import Square


        def test_fixture(shape, tmp_path):
            assert shape.area()


        def test_renamed(renamed):
            assert renamed.edge_count


        def test_helper():
            assert build_one().area()


        @pytest.mark.parametrize("made, expected", [(Square(), 1)])
        def test_cases(made, expected):
            assert made.area() == expected
        """,
    "notebooks/demo.ipynb": json.dumps({"cells": [
        {"cell_type": "code", "source": ["from plugin.shapes import make_shape\n", "s = make_shape()\n"]},
        {"cell_type": "code", "source": ["s.area()\n"]}]}),
}


def write_tree(root: Path, files: dict[str, str]) -> Path:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(text), encoding="utf-8")
    return root


SHAPE, SQUARE, USES = "plugin.shapes:Shape", "plugin.shapes:Square", "plugin.uses:"


class Bricks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.tmp)
        cls.dirs = [write_tree(cls.tmp / "host", HOST), write_tree(cls.tmp / "plugin", PLUGIN)]
        cls.static = build([WorkTree(d) for d in cls.dirs])
        cls.graph = build([WorkTree(d) for d in cls.dirs], dynamic=True)

    def edge(self, src: str, dst: str, kind: str, confidence: str | None = None):
        found = self.graph.dynamic[src].get(dst)
        self.assertIsNotNone(found, f"{src} -> {dst}: {dict(self.graph.dynamic[src])}")
        self.assertEqual(found.kind, kind)
        self.assertEqual(self.graph.edges[src][dst], PREFIX + kind)
        if confidence:
            self.assertEqual(found.confidence, confidence)
        return found

    def no_edge(self, src: str, dst: str):
        self.assertNotIn(dst, self.graph.edges[src])


class Typed(Bricks):
    def test_the_class_follows_from_the_bindings(self):
        for name in ("constructed", "annotated", "returned", "unpacked", "within", "generic", "copied",
                     "futures", "ranked", "filtered", "through_a_property"):
            with self.subTest(name):
                self.edge(USES + name, f"{SHAPE}.area", "typed", "high")
        for name in ("mapped", "appended"):
            with self.subTest(name):
                self.edge(USES + name, f"{SQUARE}.area", "typed")
        self.edge(USES + "quoted", "plugin.checks:Checker.run", "typed", "high")

    def test_isinstance_and_the_callers_arguments_give_a_parameters_class(self):
        self.edge(USES + "narrowed", f"{SQUARE}.area", "typed", "medium")
        self.edge(USES + "handed", f"{SQUARE}.area", "typed")
        self.no_edge(USES + "handed", f"{SHAPE}.area")

    def test_an_annotation_is_believed_over_what_is_passed_or_stored(self):
        self.assertIn(f"{SHAPE}.area", self.graph.edges[USES + "told"])
        self.no_edge(USES + "told", f"{SQUARE}.area")

    def test_a_property_read_is_an_edge_and_a_field_is_not(self):
        self.edge(USES + "looped", f"{SHAPE}.edge_count", "property", "high")
        self.assertFalse(self.graph.dynamic[USES + "own_data"])

    def test_a_method_of_something_outside_the_bricks_is_no_edge(self):
        self.assertFalse(self.graph.dynamic[USES + "not_ours"])

    def test_a_unique_compound_name_is_a_low_guess_and_a_common_one_is_none(self):
        self.edge(USES + "guessed", f"{SHAPE}.edge_count", "name_only", "low")
        self.assertFalse(self.graph.dynamic[USES + "not_guessed"])
        self.assertFalse(self.graph.dynamic["host.loader:unrelated"])  # host imports nothing of plugin

    def test_a_mixin_reads_what_its_subclasses_define(self):
        self.edge("plugin.shapes:Mixin.shown", "plugin.shapes:Drawing.drawn", "typed")

    def test_notebook_names_live_across_cells(self):
        self.edge("plugin/notebooks/demo.ipynb:<module>", f"{SHAPE}.area", "typed")


class Mechanisms(Bricks):
    def test_overrides_super_and_special_methods(self):
        self.edge(f"{SHAPE}.area", f"{SQUARE}.area", "override", "medium")
        self.edge(f"{SQUARE}.area", f"{SHAPE}.area", "super")
        self.edge(SHAPE, f"{SHAPE}.__len__", "dunder")

    def test_framework_hooks(self):
        self.edge("plugin.shapes:Quiet", "plugin.shapes:Quiet.filter", "framework_hook")
        self.edge("plugin.shapes:Net", "plugin.shapes:Net.forward", "framework_hook")
        self.edge(USES + "lazily", "host:__getattr__", "framework_hook")

    def test_a_name_a_module_unpacks(self):
        self.edge(USES + "bound", "host:<module>", "module_name")

    def test_registries(self):
        self.edge("plugin.registry:REGISTRY", "plugin.registry:one", "registry")
        self.edge("plugin.registry:show", "plugin.registry:_show_int", "registry")

    def test_getattr_by_name_and_by_prefix(self):
        self.edge("plugin.registry:by_name", "plugin.checks:check_call", "getattr", "high")
        self.edge("plugin.registry:Visitor.visit", "plugin.registry:Visitor.on_a", "getattr", "medium")
        self.no_edge("plugin.registry:Visitor.visit", "plugin.registry:Visitor.other")
        self.assertEqual(self.graph.dynamic_stats["plugin"]["computed getattr on a module or class"], 1)

    def test_a_function_handed_over_is_a_label_on_the_static_edge(self):
        for src, dst, kind in (("pooled", "one", "executor"), ("TABLE", "_visit_a", "dispatch"),
                               ("<module>", "_visit_a", "callback"),
                               ("Visitor.other", "Visitor.on_a", "higher_order")):
            src, dst = f"plugin.registry:{src}", f"plugin.registry:{dst}"
            with self.subTest(kind):
                self.assertEqual(self.graph.mechanisms[src][dst].kind, kind)
                self.assertEqual(self.graph.edges[src][dst], self.static.edges[src][dst])
                self.assertNotIn(dst, self.graph.dynamic[src])

    def test_the_plugin_chain_crosses_the_bricks(self):
        self.edge("host.loader:load_all", "entrypoint:toy.providers", "plugin_loader")
        self.edge("entrypoint:toy.providers", "plugin.provider:create_provider", "entry_point")
        self.edge("entrypoint:console_scripts", "host.cli:main", "entry_point")
        self.edge("entrypoint:console_scripts", "plugin.registry:one", "entry_point")
        self.assertIn("host.loader:load_all", affected(self.graph, ["plugin.provider:create_provider"]))

    def test_hook_strings(self):
        self.edge("plugin.provider:create_provider", "plugin.checks:Checker.run", "import_string")
        self.edge("plugin/src/plugin/provider.json:<file>", "plugin.checks:check_call", "import_string")
        self.assertFalse(self.graph.dynamic["plugin.provider:<module>"])  # its docstring
        self.assertFalse(self.graph.dynamic["plugin.provider:only_a_docstring"])
        self.assertEqual(self.graph.dynamic_stats["host"]["computed import_module"], 1)

    def test_a_file_of_another_brick_links_to_it_or_to_its_writer(self):
        self.edge("host.loader:MANIFEST", "plugin/src/plugin/provider.json:<file>", "file_read", "high")
        self.edge("host.loader:RECORD", "plugin.provider:write_record", "file_read", "medium")
        self.assertIn("host.loader:read_manifest", affected(self.graph, ["plugin.checks:check_call"]))

    def test_fixtures_and_files_beside_a_test(self):
        test = "plugin/tests/test_plugin.py:"
        self.edge(test + "test_fixture", "plugin/tests/conftest.py:shape", "fixture")
        self.edge(test + "test_renamed", "plugin/tests/conftest.py:_renamed", "fixture")
        self.edge(test + "test_helper", "plugin/tests/helpers.py:build_one", "beside")
        self.edge(test + "test_fixture", f"{SHAPE}.area", "typed")
        self.edge(test + "test_renamed", f"{SHAPE}.edge_count", "property")
        self.edge(test + "test_helper", f"{SHAPE}.area", "typed")
        self.edge(test + "test_cases", f"{SQUARE}.area", "typed")


class OneGraph(Bricks):
    def test_without_the_flag_nothing_changes(self):
        self.assertFalse(self.static.dynamic or self.static.mechanisms or self.static.dynamic_stats)
        self.assertNotIn("dynamic", self.static.to_json())

    def test_every_static_edge_is_kept_as_it_was_and_every_other_edge_is_labelled(self):
        for src, found in self.static.edges.items():
            for dst, kind in found.items():
                self.assertEqual(self.graph.edges[src][dst], kind)
        for src, found in self.graph.edges.items():
            for dst, kind in found.items():
                if kind.startswith(PREFIX):
                    self.assertIn(kind[len(PREFIX):], KINDS)
                    self.assertNotIn(dst, self.static.edges.get(src, {}))
                self.assertIn(dst, self.graph.nodes)
        self.assertLessEqual(set(self.static.nodes), set(self.graph.nodes))

    def test_the_facts_use_gr2s_scopes(self):
        for source in (*HOST.values(), *PLUGIN.values()):
            text = textwrap.dedent(source)
            quals = {s["qual"] for s in file_facts(text, "m")["scopes"]}
            self.assertEqual(set(dynamic_facts(text)["scopes"]), quals)

    def test_rows_say_origin_kind_confidence_and_site(self):
        rows = edge_rows(self.graph)
        self.assertEqual({r["origin"] for r in rows}, {"static", "dynamic"})
        row = next(r for r in rows if r["caller"] == "plugin/tests/test_plugin.py:test_fixture"
                   and r["kind"] == "fixture")
        self.assertEqual((row["site"], row["confidence"]), ("tests/test_plugin.py:7", "high"))

    def test_the_unresolved_share_counts_guesses_as_unresolved(self):
        s = self.graph.dynamic_summary()["unresolved"]["plugin"]["package"]
        self.assertGreater(s["before"], s["after"])
        self.assertEqual(s["guessed by name"], 1)
        self.assertEqual(s["left"], 6)  # not_guessed (five methods, and write_text)
        self.assertAlmostEqual(s["after"], 7 / s["references"], places=3)

    def test_both_kinds_of_facts_share_the_cache_without_mixing(self):
        folder = self.tmp / "cache"
        trees = [WorkTree(d) for d in self.dirs]
        first = FactCache(folder)
        build(trees, first, dynamic=True)
        again = FactCache(folder)
        graph = build(trees, again, dynamic=True)
        self.assertEqual(again.misses, 0)
        self.assertEqual(graph.edges, self.graph.edges)
        static = FactCache(folder)
        self.assertEqual(build(trees, static).edges, self.static.edges)
        self.assertEqual(static.misses, 0)


class Command(unittest.TestCase):
    """``impact`` on a git repository: a change in an override, in a test and in a notebook."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.tmp)
        cls.repo = write_tree(cls.tmp / "plugin", PLUGIN)
        cls.host = write_tree(cls.tmp / "host", HOST)
        for args in (("init", "-q", "-b", "main"), ("add", "."), ("commit", "-qm", "base")):
            cls.git(*args)
        cls.edit("src/plugin/shapes.py", "return super().area() + 1", "return super().area() + 2")
        cls.edit("src/plugin/provider.json", '"other"', '"another"')
        cls.edit("tests/helpers.py", "return Shape()", "return Shape().copy()")
        cls.edit("notebooks/demo.ipynb", "s.area()", "s.area() + 1")

    @classmethod
    def git(cls, *args):
        subprocess.run(["git", "-C", str(cls.repo), "-c", "user.name=t", "-c", "user.email=t@example.org", *args],
                       check=True, capture_output=True)

    @classmethod
    def edit(cls, rel, old, new):
        path = cls.repo / rel
        text = path.read_text(encoding="utf-8")
        assert old in text
        path.write_text(text.replace(old, new), encoding="utf-8")

    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            status = impact_graph.main([str(a) for a in args])
        return status, out.getvalue(), err.getvalue()

    def impact(self, *args):
        target = self.tmp / "impact.json"
        status, out, _ = self.run_main("impact", self.repo, "--base", "main", "--with", self.host,
                                       "--json", target, *args)
        self.assertEqual(status, 0)
        return json.loads(target.read_text(encoding="utf-8")), out

    def test_dynamic_edges_carry_the_impact_and_are_named(self):
        without, _ = self.impact()
        self.assertEqual(set(without["changed"]), {f"{SQUARE}.area"})
        self.assertNotIn(USES + "constructed", without["affected"])
        found, page = self.impact("--dynamic")
        self.assertEqual(found["reached_through"][f"{SHAPE}.area"],
                         {"scope": f"{SQUARE}.area", "edge": "dynamic:override"})
        self.assertIn(USES + "constructed", found["affected"])
        self.assertIn("dynamic:typed", page)
        self.assertLess(set(without["affected"]), set(found["affected"]))

    def test_a_changed_file_reaches_the_brick_that_reads_it(self):
        found, _ = self.impact("--dynamic")
        self.assertEqual(found["changed"]["plugin/src/plugin/provider.json:<file>"], "modified")
        self.assertIn("host.loader:read_manifest", found["affected"])

    def test_areas_count_changes_in_tests_and_notebooks(self):
        found, page = self.impact("--areas", "src,tests,notebooks")
        self.assertEqual(set(found["changed"]), {f"{SQUARE}.area", "plugin/tests/helpers.py:build_one",
                                                 "plugin/notebooks/demo.ipynb:<module>"})
        self.assertIn("Changes counted in: src, tests, notebooks.", page)
        only, _ = self.impact("--areas", "tests", "--dynamic")
        self.assertEqual(set(only["changed"]), {"plugin/tests/helpers.py:build_one"})
        self.assertIn("plugin/tests/test_plugin.py:test_helper", only["affected"])

    def test_an_unknown_area_is_refused(self):
        status, _, err = self.run_main("impact", self.repo, "--base", "main", "--areas", "src,test")
        self.assertEqual(status, 2)
        self.assertIn("choose from", err)

    def test_the_graph_report_and_json(self):
        target, full = self.tmp / "g.json", self.tmp / "full.json"
        status, _, _ = self.run_main("graph", self.repo, self.host, "--dynamic", "--json", target,
                                     "--full-json", full, "--markdown", self.tmp / "g.md")
        self.assertEqual(status, 0)
        page = (self.tmp / "g.md").read_text(encoding="utf-8")
        self.assertIn("## Dynamic edges", page)
        self.assertIn("| dynamic: override (medium) |", page)
        self.assertIn("unresolved", json.loads(target.read_text(encoding="utf-8"))["dynamic"])
        data = json.loads(full.read_text(encoding="utf-8"))
        self.assertTrue({"origin", "kind", "confidence", "via", "site"} <= set(data["dynamic"][0]))


class Areas(Bricks):
    def test_the_default_is_the_package(self):
        other = write_tree(self.tmp / "later" / "plugin", PLUGIN)
        write_tree(other, {"tests/helpers.py": "def build_one():\n    return 2\n"})
        later = build([WorkTree(other)])
        self.assertEqual(changed_scopes(self.static, later, "plugin"), {})
        self.assertEqual(changed_scopes(self.static, later, "plugin", ("tests",)),
                         {"plugin/tests/helpers.py:build_one": "modified"})

    def test_a_data_file_of_an_area_counts_with_it(self):
        files = {**PLUGIN, "tests/test_golden.py": "def test_golden():\n    assert open('golden.csv')\n"}
        graphs = [build([WorkTree(write_tree(self.tmp / name / "plugin", {**files, "tests/golden.csv": text}))])
                  for name, text in (("old", "a\n1\n"), ("new", "a\n2\n"))]
        self.assertEqual(changed_scopes(*graphs, "plugin"), {})
        self.assertEqual(changed_scopes(*graphs, "plugin", ("tests",)),
                         {"plugin/tests/test_golden.py:test_golden": "data file tests/golden.csv"})


if __name__ == "__main__":
    unittest.main()
