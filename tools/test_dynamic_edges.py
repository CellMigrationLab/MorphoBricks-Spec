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
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import impact_graph  # noqa: E402
from graph import build as build_mod  # noqa: E402
from graph.build import build  # noqa: E402
from graph.dynamic_edges import KINDS, MAX_DEPTH, PREFIX, declared_entry_points, edge_rows  # noqa: E402
from graph.dynamic_facts import dynamic_facts  # noqa: E402
from graph.facts import FactCache, file_facts  # noqa: E402
from graph.impact import COMMON_REFERENCES, affected, blind_spots, changed_scopes, producers_closure  # noqa: E402
from graph.report import _not_followed  # noqa: E402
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
        self.edge(USES + "narrowed", f"{SQUARE}.area", "typed", "high")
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
        self.assertIn("## This answer may be incomplete", page)
        self.assertIn("computed getattr on a module or class 1", page)
        self.assertIn("## This answer may be incomplete", self.impact()[1])
        self.assertIn("not counted without `--dynamic`", self.impact()[1])
        self.assertIn("area", without["not_followed"]["unresolved"])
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


OWNER = {
    "src/owner/__init__.py": "",
    "src/owner/execution.py": """\
        from importlib import metadata
        from typing import Protocol


        class Runner(Protocol):
            label: str

            def run_fov(self, fov): ...

            def close(self): ...


        class Same(Protocol):
            label: str

            def run_fov(self, fov): ...

            def close(self): ...


        class Bare(Protocol):
            only_data: int


        class Named(Protocol):
            title: str

            def start(self): ...


        def execute(runner: Runner, fov):
            return runner.run_fov(fov)


        def loaded():
            for entry in metadata.entry_points().select(group="toy.runners"):
                entry.load().run_fov(entry.name)
        """,
}

MAKER = {
    "pyproject.toml": """\
        [project.entry-points."toy.runners"]
        maker = "maker.runners:Whole"
        """,
    "src/maker/__init__.py": "",
    "src/maker/runners.py": """\
        from owner.execution import Named


        class Base:
            def close(self):
                return 0


        class Whole(Base):
            label = "whole"

            def run_fov(self, fov):
                return measure(fov)


        class NoLabel(Base):
            def run_fov(self, fov):
                return 1


        class OtherWords(Base):
            label = "x"

            def run_fov(self, name):
                return 1


        class AnyWords(Base):
            label = "x"

            def run_fov(self, **given):
                return 1


        class NoClose:
            label = "x"

            def run_fov(self, fov):
                return 2


        class Starts:
            def start(self):
                return 0


        class Declared(Starts, Named):
            'Says it is a Named, whose title it has, and takes the method from Starts.'


        def measure(fov):
            return fov
        """,
    "src/maker/flow.py": """\
        import pickle
        from typing import cast

        from .shapes import Big, Caller, Small


        def analyze(rows, on_result=None):
            for row in rows:
                on_result(row)


        def write_row(row):
            return row


        def export(rows):
            analyze(rows, on_result=write_row)


        def through_a_variable():
            step = write_row
            return step(1)


        def makes_what_it_is_given(kind):
            return kind()


        def gives_a_class():
            return makes_what_it_is_given(Small)


        def makes_by_variable():
            kind = Big
            return kind()


        def branches(thing: object):
            if isinstance(thing, Big):
                return thing.grow()
            if thing is not None and isinstance(thing, Small):
                return lambda: thing.shrink()
            return isinstance(thing, Small) and thing.settle()


        def not_a_branch(thing: object):
            if isinstance(thing, Big):
                pass
            return thing.grow()


        def takes(thing):
            return thing.grow()


        def gives_text():
            return takes("text")


        def gives_big():
            return takes(Big())


        def called():
            return Caller()()


        def called_by_name():
            caller = Caller()
            return caller()


        def casts(value):
            return cast(Big, value).grow()


        def unpickled(path):
            return pickle.load(path).grow()


        def sure_last(either: Big | Small):
            return either.settle(), Big().settle()


        def computed(name):
            return getattr(Big, name)
        """,
    "src/maker/shapes.py": """\
        class Big:
            def grow(self):
                return 1

            def settle(self):
                return 1


        class Small(Big):
            def grow(self):
                return 2

            def shrink(self):
                return 3


        class Caller:
            def __call__(self):
                return 4
        """,
}

FIRST = """\
    def first(n):
        return second(n) if n else Big()
"""
SECOND = """\
    def second(n):
        return first(n) if n else Other()
"""
CYCLE = """\
    class Big:
        def grow(self):
            return 1

    class Other:
        def grow(self):
            return 2

    def uses_first():
        return first(1).grow()

    def uses_second():
        return second(1).grow()
"""

RULES = """\
import copy
import enum
import logging
from collections import defaultdict
from collections.abc import AsyncIterator, Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from typing import Self, TypeVar, cast

import pytest


class Big:
    def grow(self):
        return 1

    def chain(self) -> Self:
        return vars(self)["kept"]


class Small:
    def grow(self):
        return 2


class Failed(Exception):
    def explain(self):
        return "why"


class Kind(enum.Enum):
    ONE = 1

    def told(self):
        return 1


class Box:
    def __enter__(self):
        return Big()

    def __iter__(self):
        yield Big()

    def __getitem__(self, n):
        return Big()

    def __call__(self):
        return Big()


class Shelf:
    def __getitem__(self, n):
        return Big()


class Open:
    def __getattr__(self, name):
        return name


class Log(logging.Handler):
    pass


class Plain:
    pass


Alias = Big | None
TABLE = {"big": Big(), "small": Small(), "again": Big()}
PAIRS = {"big": (1, Big()), "small": (2, Small())}
TYPED: Mapping[str, object] = {"small": Small(), "big": Big()}
MERGED = {"big": Big(), **TABLE, "small": Small()}


def _numbered():
    yield Big()


"""
FOUND = {  # function -> its code; every one calls ``Big.grow`` and nothing else
    "namespace": ("", "SimpleNamespace(big=Big()).big.grow()"),
    "default_dict": ("", "defaultdict(Big)['a'].grow()"),
    "default_list": ("", "next(iter([Big()])).grow()"),
    "smallest": ("", "min(Big(), Big()).grow()"),
    "zipped": ("", "[b.grow() for _, b in zip([1], [Big()])]"),
    "class_of": ("", "type(Big())().grow()"),
    "class_given": ("kind: type[Big]", "kind().grow()"),
    "maker_given": ("make: Callable[[int], Big]", "make(1).grow()"),
    "item": ("", "Shelf()[0].grow()"),
    "looped": ("", "[b.grow() for b in Box()]"),
    "called": ("", "Box()().grow()"),
    "itself": ("", "Big().chain().grow()"),
    "alias": ("big: Alias", "big.grow()"),
    "default": ("big=Big()", "big.grow()"),
    "got": ("rows: dict[str, Big]", "rows.get('a').grow()"),
    "values": ("rows: dict[str, Big]", "[b.grow() for b in rows.values()]"),
    "items": ("rows: dict[str, Big]", "[b.grow() for _, b in rows.items()]"),
    "made_dict": ("", "dict(a=Big())['a'].grow()"),
    "pooled": ("", "[b.grow() for b in ThreadPoolExecutor().map(Big, [1])]"),
    "by_name": ("", "getattr(SimpleNamespace(big=Big()), 'big').grow()"),
    "sorted_in_place": ("rows: list[Big]", "rows.sort(key=lambda r: r.grow())"),
    "generated": ("", "[b.grow() for b in _numbered()]"),
    "cast_from": ("small: Small", "cast(Big, small).grow()"),
    "assigned_inside": ("", "(big := Big()).grow()"),
    "guarded_by_an_unknown_class": ("big=Big(), kind=None", "isinstance(big, kind) and big.grow()"),
    "picked": ("", "TABLE['big'].grow()"),
    "picked_with_get": ("", "TABLE.get('big').grow()"),
    "picked_from_a_pair": ("", "PAIRS['big'][1].grow()"),
    "picked_from_an_annotated_table": ("", "TYPED['big'].grow()"),
}
LEFT = {  # each keeps one unresolved reference, and gets no edge to ``grow``
    "attribute_the_class_lacks": ("plain: Plain", "plain.grow()"),
    "own_getattr": ("thing: Open", "thing.grow()"),
    "generic_exception": ("error: Exception", "error.explain()"),
}
RULES += "".join(f"\ndef {name}({args}):\n    return {body}\n" for name, (args, body) in {**FOUND, **LEFT}.items())
RULES += """
def entered():
    with Box() as big:
        return big.grow()


def raised():
    with pytest.raises(Failed) as caught:
        entered()
    return caught.value.explain()


def member():
    return Kind.ONE.told()


async def made():
    return Big()


async def awaited():
    return (await made()).grow()


async def looped_async(rows: AsyncIterator[Big]):
    async for big in rows:
        big.grow()


def unpacked():
    number, big = PAIRS["big"]
    return big.grow()


def any_entry(key):
    return TABLE[key].grow()


def merged():
    return MERGED["big"].grow()


def added_later():
    table = {"small": Small()}
    table["big"] = Big()
    return table["big"].grow()


def entry_of_a_filled_table():
    table = {"small": Small()}
    table["big"] = Big()
    return table["small"].grow()


class Left(Big):
    pass


class Right:
    def grow(self):
        return 3


class Both(Left, Right):
    pass


def both(given=Both()):
    return given.grow()


class Registry:
    known = {}


KNOWN = {}


def listed(name):
    def keep(function):
        KNOWN[name] = function
        return function
    return keep


def kept_on_a_class(name):
    def keep(function):
        Registry.known[name] = function
        return function
    return keep


@listed("one")
def in_a_table():
    return 1


@kept_on_a_class("two")
def on_a_class():
    return 2


def outside(log: Log):
    return log.grow()


def lost():
    return gone(1), gone.grow


def mixed(thing: object):
    before = thing.grow
    if isinstance(thing, Big):
        return thing.grow(), before


class Told:
    def grow(self): ...
"""

RUN, FLOW, BIG = "maker.runners:Whole.run_fov", "maker.flow:", "maker.shapes:Big"


class Review(Bricks):
    """What the independent review of the first version found."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.tmp)
        cls.dirs = [write_tree(cls.tmp / "owner", OWNER), write_tree(cls.tmp / "maker", MAKER)]
        cls.static = build([WorkTree(d) for d in cls.dirs])
        cls.graph = build([WorkTree(d) for d in cls.dirs], dynamic=True)

    def one(self, name: str, files: dict[str, str]):
        return build([WorkTree(write_tree(self.tmp / name / "maker", files))], dynamic=True)

    def test_each_inference_rule(self):
        graph = self.one("rules", {"src/maker/__init__.py": "", "src/maker/rules.py": RULES})
        self.assertEqual(graph.unparsed(), [])
        def ends(name):
            return {dst.partition(":")[2] for dst in graph.edges[f"maker.rules:{name}"]
                    if dst.endswith((".grow", ".explain", ".told"))}
        for name in (*FOUND, "entered", "mixed", "awaited", "looped_async", "unpacked", "both"):
            with self.subTest(name):
                self.assertEqual(ends(name), {"Big.grow"})
        self.assertEqual(ends("raised"), {"Failed.explain"})
        self.assertEqual(ends("member"), {"Kind.told"})
        for name in LEFT:
            with self.subTest(name):
                self.assertEqual(ends(name), set())
                self.assertEqual(sum(graph.left[f"maker.rules:{name}"].values()), 1)
        self.assertEqual(graph.left["maker.rules:outside"], {})  # logging.Handler may have it
        self.assertEqual(graph.left["maker.rules:lost"], {"gone": 1, "grow": 1})  # each counted once
        for name in ("any_entry", "merged", "added_later"):  # the key says nothing sure: every value counts
            with self.subTest(name):
                self.assertEqual(ends(name), {"Big.grow", "Small.grow"})
        self.assertIn("Small.grow", ends("entry_of_a_filled_table"))
        registered = {src: set(found) for src, found in graph.dynamic.items()
                      if any(e.kind == "registry" for e in found.values())}
        self.assertEqual(registered, {"maker.rules:KNOWN": {"maker.rules:in_a_table"}})

    def test_a_chain_too_deep_to_follow_is_unknown(self):
        """``big`` is a Big or the far end of the chain: were that nothing instead of unknown, it would be sure."""
        for steps, confidence in ((3, "high"), (MAX_DEPTH + 5, "medium")):
            names = "".join(f"    x{n} = x{n + 1}\n" for n in range(steps))
            text = f"class Big:\n    def grow(self): ...\n\ndef deep(big=Big()):\n    big = x0\n{names}" \
                   f"    x{steps} = None\n    return big.grow()\n"
            graph = self.one(f"deep{steps}", {"src/maker/__init__.py": "", "src/maker/deep.py": text})
            with self.subTest(steps):
                self.assertEqual(graph.dynamic["maker.deep:deep"]["maker.deep:Big.grow"].confidence, confidence)

    def test_functions_handed_over_are_opened_three_levels_deep(self):
        def marks(text):
            return [m[2] for m in dynamic_facts(text)["scopes"]["<module>"].get("marks", ())
                    if m[3] == ["n", "step"]]

        for levels, found in ((3, 1), (4, 0)):
            with self.subTest(levels):
                text = "partial(" * levels + "step" + ")" * levels
                self.assertEqual(marks(f"button.on_click({text})\n").count(
                    "button.on_click" + " (partial)" * levels), found)
                self.assertEqual(len(marks(f"button.on_click({'[' * levels}step{']' * levels})\n")), found)

    def test_a_protocols_method_reaches_the_classes_that_fit_it(self):
        self.edge("owner.execution:Runner.run_fov", RUN, "override", "medium")
        self.edge("owner.execution:Runner.run_fov", "maker.runners:AnyWords.run_fov", "override", "medium")
        self.edge("owner.execution:Runner.close", "maker.runners:Base.close", "override", "medium")
        self.edge("owner.execution:Named.start", "maker.runners:Starts.start", "override", "medium")
        reached = affected(self.graph, ["maker.runners:measure"])
        self.assertIn("owner.execution:execute", reached)
        self.assertNotIn("owner.execution:execute", affected(self.static, ["maker.runners:measure"]))

    def test_a_class_that_lacks_a_member_of_the_protocol_does_not_fit(self):
        for name in ("NoLabel", "NoClose", "OtherWords"):
            self.no_edge("owner.execution:Runner.run_fov", f"maker.runners:{name}.run_fov")
        self.no_edge("owner.execution:Runner.run_fov", "owner.execution:Same.run_fov")  # a Protocol itself

    def test_a_call_of_a_parameter_or_a_variable_reaches_what_it_holds(self):
        self.edge(FLOW + "analyze", FLOW + "write_row", "callback", "medium")
        self.assertIn(FLOW + "analyze", affected(self.graph, [FLOW + "write_row"]))
        self.assertIn(FLOW + "write_row", self.graph.edges[FLOW + "through_a_variable"])
        self.assertIn(BIG, self.graph.edges[FLOW + "makes_by_variable"])
        self.edge(FLOW + "makes_what_it_is_given", "maker.shapes:Small", "callback", "medium")

    def test_isinstance_holds_in_its_branch_only(self):
        self.edge(FLOW + "branches", f"{BIG}.grow", "typed", "high")
        self.no_edge(FLOW + "branches", "maker.shapes:Small.grow")
        self.edge(FLOW + "branches", "maker.shapes:Small.shrink", "typed", "high")
        self.edge(FLOW + "branches", f"{BIG}.settle", "typed", "high")
        self.edge(FLOW + "not_a_branch", f"{BIG}.grow", "typed", "medium")

    def test_every_caller_counts_for_a_parameter(self):
        self.edge(FLOW + "takes", f"{BIG}.grow", "typed", "medium")

    def test_a_called_instance(self):
        self.edge(FLOW + "called_by_name", "maker.shapes:Caller.__call__", "typed")

    def test_cast_is_believed_and_an_unpickled_object_is_unknown(self):
        self.edge(FLOW + "casts", f"{BIG}.grow", "typed", "high")
        self.assertFalse(self.graph.dynamic[FLOW + "unpickled"])
        self.assertEqual(self.graph.left[FLOW + "unpickled"], {"grow": 1})

    def test_the_surest_mechanism_names_the_edge(self):
        self.edge(FLOW + "sure_last", f"{BIG}.settle", "typed", "high")

    def test_a_loaded_plugin_is_unresolved_and_its_entry_is_not(self):
        self.assertEqual(self.graph.left["owner.execution:loaded"], {"run_fov": 1})

    def test_producers_reach_their_callees_through_dynamic_edges(self):
        self.assertIn("maker.runners:measure", producers_closure(self.graph, ["owner.execution:execute"]))
        self.assertNotIn("maker.runners:measure", producers_closure(self.static, ["owner.execution:execute"]))

    def test_values_that_depend_on_each_other_do_not_depend_on_the_order(self):
        for n, order in enumerate((FIRST + SECOND, SECOND + FIRST)):
            for m, text in enumerate((CYCLE + order, order + CYCLE)):
                graph = self.one(f"cycle{n}{m}", {"src/maker/__init__.py": "", "src/maker/loop.py": text})
                for user in ("uses_first", "uses_second"):
                    with self.subTest(order=n, place=m, user=user):
                        self.assertEqual(set(graph.dynamic[f"maker.loop:{user}"]),
                                         {"maker.loop:Big.grow", "maker.loop:Other.grow"})

    def test_a_site_is_a_line_of_the_callers_file(self):
        rows = {(r["caller"], r["callee"]): r["site"] for r in edge_rows(self.graph)}
        self.assertEqual(rows["owner.execution:Runner.run_fov", RUN], "src/owner/execution.py:8")
        self.assertEqual(rows[f"{BIG}.grow", "maker.shapes:Small.grow"], "src/maker/shapes.py:2")

    def test_a_changed_entry_point_is_a_change(self):
        files = {**MAKER, "pyproject.toml": MAKER["pyproject.toml"].replace("Whole", "NoClose")}
        later = write_tree(self.tmp / "later" / "maker", files)
        gone = write_tree(self.tmp / "gone" / "maker", {k: v for k, v in MAKER.items() if k != "pyproject.toml"})
        for tree, why in ((later, "modified"), (gone, "modified")):
            head = build([WorkTree(self.dirs[0]), WorkTree(tree)], dynamic=True)
            changed = changed_scopes(self.graph, head, "maker")
            self.assertEqual(changed, {"entrypoint:toy.runners": why})
            self.assertIn("owner.execution:loaded", affected(head, changed))
        self.assertEqual(changed_scopes(self.graph, head, "maker", ("tests",)), {})
        self.assertEqual(changed_scopes(self.graph, self.graph, "maker"), {})

    def test_malformed_declarations_are_left_out(self):
        for n, (project, setup) in enumerate((
                ("[project", "setup(entry_points="), ("project = 3", "a\0b"),
                ("[project]\nscripts = 3\nentry-points = 4", "setup(entry_points={'g': 3, 'h': [3, 'x'], 'i': None})"),
                ("[project.entry-points]\ng = 'x'\n[project.scripts]\na = 1", "setup(entry_points={[]: 1})"))):
            with self.subTest(n):
                self.assertEqual(declared_entry_points({"pyproject.toml": project, "setup.py": setup}), [])
                graph = self.one(f"bad{n}", {"pyproject.toml": project, "setup.py": setup,
                                             "src/maker/__init__.py": ""})
                self.assertEqual([k for k in graph.nodes if k.startswith("entrypoint:")], [])

    def test_a_setup_file_python_cannot_encode_is_left_out(self):
        self.assertEqual(declared_entry_points({"setup.py": "'\\ud800'".encode().decode("unicode_escape")}), [])

    def test_a_byte_order_mark_does_not_hide_a_file_and_an_unreadable_one_is_named(self):
        folder = write_tree(self.tmp / "marks" / "maker", {"src/maker/__init__.py": "", "src/maker/bad.py": "def f(:\n",
                                                           "notebooks/n.ipynb": "not json"})
        (folder / "src/maker/marked.py").write_bytes(b"\xef\xbb\xbfdef marked():\n    return 1\n")
        (folder / "src/maker/latin.py").write_bytes(b"x = '\xe9'\n")
        for dynamic in (False, True):
            graph = build([WorkTree(folder)], dynamic=dynamic)
            self.assertIn("maker.marked:marked", graph.nodes)
            self.assertEqual(blind_spots(graph, {}, {})["files_not_parsed"], graph.unparsed())
            self.assertEqual([f.partition(" ")[0] for f in graph.unparsed()],
                             ["maker/notebooks/n.ipynb", "maker/src/maker/bad.py", "maker/src/maker/latin.py"])

    def test_blind_spots_name_what_the_impact_may_miss(self):
        seeds = {f"{BIG}.grow": "modified"}
        found = blind_spots(self.graph, seeds, affected(self.graph, seeds))
        self.assertEqual(found["unresolved"], {"grow": {"matches": "changed", "common": False, "references": 1,
                                                        "scopes": [FLOW + "unpickled"]}})
        self.assertEqual(found["computed_names"], {"computed getattr on a module or class": 1})
        self.assertEqual(found["files_not_parsed"], [])
        self.assertNotIn(FLOW + "unpickled", str(blind_spots(self.graph, seeds, {f"{BIG}.grow": 0,
                                                                                 FLOW + "unpickled": 1})["unresolved"]))
        static = blind_spots(self.static, seeds, affected(self.static, seeds))
        self.assertIsNone(static["computed_names"])
        self.assertNotIn("name", self.static.left["owner.execution:loaded"])  # no method has that name
        self.assertIn(FLOW + "takes", static["unresolved"]["grow"]["scopes"])
        self.assertEqual(blind_spots(self.static, {}, {f"{BIG}.grow": 1})["unresolved"]["grow"]["matches"], "affected")

    def test_a_common_name_is_counted_apart_and_comes_last(self):
        users = "".join(f"def use{n}(x):\n    return x.many()\n" for n in range(COMMON_REFERENCES + 1))
        graph = self.one("common", {"src/maker/__init__.py": "", "src/maker/m.py": "class Big:\n" + "".join(
            f"    def {name}(self): ...\n" for name in ("get", "many", "grow")) + users
            + "def once(x):\n    return x.get(), x.grow()\n"})
        seeds = {f"maker.m:Big.{name}": "modified" for name in ("get", "many", "grow")}
        gaps = blind_spots(graph, seeds, dict.fromkeys(seeds, 0))
        self.assertEqual([(name, e["common"]) for name, e in gaps["unresolved"].items()],
                         [("grow", False), ("get", True), ("many", True)])
        page = "\n".join(_not_followed(gaps))
        self.assertIn("**1 names to look at** (1 references)", page)
        self.assertIn(f"- 2 common names ({COMMON_REFERENCES + 2} references)", page)

    def test_the_cache_follows_both_versions_and_two_writers_do_not_meet(self):
        folder, trees = self.tmp / "versions", [WorkTree(d) for d in self.dirs]
        build(trees, FactCache(folder), dynamic=True)
        kept = build_mod.FACTS_VERSION
        build_mod.FACTS_VERSION = kept + 1
        try:
            again = FactCache(folder)
            build(trees, again, dynamic=True)
        finally:
            build_mod.FACTS_VERSION = kept
        self.assertGreater(again.misses, 0)
        written = []
        with mock.patch.object(Path, "replace", lambda path, target: written.append(path.name)):
            for pid in (1, 2):
                with mock.patch("os.getpid", lambda pid=pid: pid):
                    FactCache(self.tmp / "same").get("0" * 40, "m", False, lambda: b"x = 1")
        self.assertEqual(len(set(written)), 2)


if __name__ == "__main__":
    unittest.main()
