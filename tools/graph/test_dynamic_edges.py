"""Self-tests of ``tools/graph/dynamic_edges.py`` (GR3: dynamic call edges).

Every test builds small bricks (fixture packages) in a throwaway folder; none reads a real brick.
Run with ``python -I -m pytest tools/graph`` or ``python -I -m unittest discover -s tools/graph``.
"""

from __future__ import annotations

import io
import json
import shutil
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dynamic_edges as de  # noqa: E402

# ------------------------------------------------------------------ fixture bricks

HOST = {
    "pyproject.toml": """\
        [project]
        name = "host"

        [project.scripts]
        host = "host.cli:main"
        """,
    "src/host/__init__.py": """\
        from .cli import main
        PROVIDERS = "toy.providers"

        def __getattr__(name):
            raise AttributeError(name)
        """,
    "src/host/cli.py": """\
        def main():
            return 0
        """,
    "src/host/loader.py": """\
        from importlib import import_module
        from importlib.metadata import entry_points
        from host import PROVIDERS

        GROUP = "toy.providers"

        def load_all():
            return [e.load() for e in entry_points(group=GROUP)]

        def load_imported_name():
            return list(entry_points(group=PROVIDERS))

        def load_literal():
            return entry_points(group="toy.literal")

        def import_hook(declared):
            module, _, name = declared.partition(":")
            return getattr(import_module(module), name)
        """,
}

PLUGIN = {
    "pyproject.toml": """\
        [project]
        name = "plugin"

        [project.entry-points."toy.providers"]
        plugin = "plugin.provider:create_provider"

        [project.entry-points."toy.consumers"]
        plugin = "plugin"
        """,
    "src/plugin/__init__.py": "",
    "src/plugin/provider.py": """\
        \"\"\"Hooks are declared as "plugin.checks:check_call" strings (not in this docstring).\"\"\"

        REQUEST_CHECK = {"function": "plugin.checks:check_call", "version": 1}
        NOT_A_HOOK = "plugin.checks:missing_function"

        def create_provider():
            return REQUEST_CHECK


        def only_a_docstring():
            "plugin.checks:check_call"
        """,
    "src/plugin/checks.py": """\
        def check_call(request):
            return True

        class Checker:
            def run(self):
                return 1
        """,
    "src/plugin/provider.json": """\
        {"request_check": {"function": "plugin.checks:check_call"},
         "method": "plugin.checks:Checker.run",
         "other": "not.a.module:thing"}
        """,
    "src/plugin/ui.py": """\
        import atexit
        import signal
        from concurrent.futures import ThreadPoolExecutor
        from dataclasses import dataclass, field
        from functools import partial
        from threading import Thread

        from plugin.checks import check_call


        def _cleanup():
            pass


        def _on_signal(signum, frame):
            pass


        atexit.register(_cleanup)
        signal.signal(signal.SIGTERM, _on_signal)


        def _rank(item):
            return item


        def _default_items():
            return []


        def _work(item):
            return item


        @dataclass
        class Settings:
            items: list = field(default_factory=_default_items)


        class Panel:
            def __init__(self, button, slider, shell):
                button.on_click(self._run)
                slider.observe(lambda change: self._moved(change), names="value")
                shell.events.register("post_run_cell", self._after)

                def choose(_):
                    return 1

                button.on_click(choose)

            def _run(self, _):
                return 1

            def _moved(self, change):
                return change

            def _after(self, result):
                return result

            def order(self, items):
                return sorted(items, key=_rank)

            def checked(self, items):
                return list(map(check_call, items))

            def bound(self):
                return partial(_work, 1)

            def threads(self, items):
                with ThreadPoolExecutor() as pool:
                    futures = [pool.submit(_work, item) for item in items]
                    results = list(pool.map(_rank, items))
                thread = Thread(target=_cleanup)
                return futures, results, thread
        """,
    "src/plugin/tables.py": """\
        import logging

        import torch


        def _square(x):
            return x * x


        def _cube(x):
            return x ** 3


        def _unused_but_tabled(x):
            return x


        RULES = {"square": _square, "cube": _cube}
        PAIRS = [("tabled", _unused_but_tabled)]


        def apply(name, x):
            return RULES[name](x)


        def names():
            return [name for name, _ in PAIRS]


        def local_dispatch(kind, x):
            def _a(v):
                return v

            def _b(v):
                return -v

            handlers = {"a": _a, "b": _b}
            return handlers[kind](x)


        class Shapes:
            HANDLERS = {"circle": "_circle"}
            METHODS = (_square,)

            def area(self, kind):
                return [m(1) for m in self.METHODS]

            def visit(self, kind):
                return getattr(self, f"_visit_{kind}")()

            def _visit_circle(self):
                return 1

            def _visit_square(self):
                return 2

            def by_name(self, name):
                return getattr(self, name)()

            def label(self):
                return getattr(self, "colour", None)

            @property
            def size(self):
                return 3

            @property
            def edge_count(self):
                return 4

            @property
            def colour_name(self):
                return "red"

            def doubled(self):
                return self.size * 2

            def shown(self):
                return str(self.size)

            def __len__(self):
                return 1


        class Net(torch.nn.Module):
            def forward(self, x):
                return x


        class Quiet(logging.Filter):
            def filter(self, record):
                return False


        class Base:
            def run(self):
                return 0


        class Child(Base):
            def run(self):
                return 1
        """,
    "src/plugin/registry.py": """\
        from functools import singledispatch

        import plugin.tables as tables
        from host import main as host_main
        from plugin import tables as tables_alias

        REGISTRY = {}


        def register(name):
            def wrap(function):
                REGISTRY[name] = function
                return function
            return wrap


        def logged(function):
            def inner(*args):
                return function(*args)
            return inner


        @register("one")
        def one():
            return 1


        @logged
        def two():
            return 2


        @singledispatch
        def show(value):
            return str(value)


        @show.register
        def _show_int(value: int):
            return value


        def by_getattr():
            return getattr(tables, "apply")


        def by_getattr_alias(name):
            return getattr(tables_alias, name)


        def by_import():
            from importlib import import_module
            return getattr(import_module("plugin.tables"), "names")


        def shadowed():
            two = 1
            return two


        def cross(button):
            button.on_click(host_main)


        def not_dynamic(x):
            return tables.apply("square", x)


        def typed(x: tables.Shapes) -> tables.Shapes:
            return isinstance(x, tables.Shapes)


        def handed_on(run):
            return run(two)


        def unknown_receiver(shape, other):
            return shape.size, shape.edge_count, shape.colour_name, other.run


        class Named:
            def __init__(self):
                self.colour_name = "blue"
        """,
    "setup.py": """\
        from setuptools import setup
        setup(name="plugin", entry_points={"console_scripts": ["plug = plugin.registry:one"]})
        """,
    "tests/conftest.py": """\
        import pytest


        @pytest.fixture
        def checker():
            return 1


        @pytest.fixture(name="renamed")
        def _renamed_fixture():
            return 2


        def pytest_configure(config):
            pass
        """,
    "tests/test_plugin.py": """\
        import pytest


        @pytest.fixture
        def local(checker):
            return checker


        def test_uses(checker, local, renamed, tmp_path):
            assert checker


        @pytest.mark.usefixtures("checker")
        class TestGroup:
            def test_method(self):
                pass

            def helper(self):
                pass
        """,
    "notebooks/demo.ipynb": json.dumps({"cells": [
        {"cell_type": "markdown", "source": ["# demo"]},
        {"cell_type": "code", "source": ["%matplotlib inline\n", "from plugin.ui import _work\n"]},
        {"cell_type": "code", "source": ["import sys\n", "list(map(_work, [1, 2]))\n"]},
        {"cell_type": "code", "source": ["if sys:\n", "    !pip install x\n", "sorted([], key=_work)\n"]},
        {"cell_type": "code", "source": ["def broken(:\n"]},
    ]}),
}


def write(root: Path, files: dict[str, str]) -> Path:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(text), encoding="utf-8")
    return root


class Fixture(unittest.TestCase):
    """Build the two bricks once and compute their edges."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.host = write(cls.tmp / "host", HOST)
        cls.plugin = write(cls.tmp / "plugin", PLUGIN)
        cls.edges, cls.failed, cls.package_files = de.find_edges([cls.host, cls.plugin])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def find(self, kind=None, caller=None, callee=None):
        return [e for e in self.edges
                if (kind is None or e.kind == kind) and (caller is None or e.caller == caller)
                and (callee is None or e.callee == callee)]

    def assertEdge(self, kind, caller, callee, confidence=None):
        found = self.find(kind, caller, callee)
        self.assertTrue(found, f"missing {kind}: {caller} -> {callee}\n" + "\n".join(
            f"{e.kind} {e.caller} -> {e.callee}" for e in self.edges if e.callee == callee))
        if confidence:
            self.assertEqual(found[0].confidence, confidence)
        return found[0]

    def assertNoEdge(self, callee, caller=None):
        found = [e for e in self.edges if e.callee == callee and (caller is None or e.caller == caller)]
        self.assertFalse(found, found)


class Callbacks(Fixture):
    def test_widget_and_event_callbacks(self):
        init = "plugin.ui:Panel.__init__"
        edge = self.assertEdge("callback", init, "plugin.ui:Panel._run", "high")
        self.assertEqual(edge.via, "button.on_click")
        self.assertEqual(edge.site, "src/plugin/ui.py:42")
        self.assertIn("lambda", self.assertEdge("callback", init, "plugin.ui:Panel._moved").via)
        self.assertEdge("callback", init, "plugin.ui:Panel._after")
        self.assertEdge("callback", init, "plugin.ui:Panel.__init__.choose")

    def test_callback_into_another_brick_through_a_re_export(self):
        self.assertEdge("callback", "plugin.registry:cross", "host.cli:main", "high")

    def test_module_level_registrations(self):
        self.assertEdge("callback", "plugin.ui:<module>", "plugin.ui:_cleanup")
        self.assertEdge("callback", "plugin.ui:<module>", "plugin.ui:_on_signal")


class Executors(Fixture):
    def test_submit_map_and_thread_target(self):
        caller = "plugin.ui:Panel.threads"
        self.assertEqual(self.assertEdge("executor", caller, "plugin.ui:_work").via, "pool.submit")
        self.assertEdge("executor", caller, "plugin.ui:_rank")
        self.assertIn("target", self.assertEdge("executor", caller, "plugin.ui:_cleanup").via)


class HigherOrder(Fixture):
    def test_key_map_partial_and_default_factory(self):
        self.assertEdge("higher_order", "plugin.ui:Panel.order", "plugin.ui:_rank", "high")
        self.assertEdge("higher_order", "plugin.ui:Panel.checked", "plugin.checks:check_call")
        self.assertEdge("higher_order", "plugin.ui:Panel.bound", "plugin.ui:_work")
        self.assertEdge("higher_order", "plugin.ui:Settings", "plugin.ui:_default_items")

    def test_function_handed_to_an_unknown_call(self):
        self.assertEdge("callable_arg", "plugin.registry:handed_on", "plugin.registry:two", "medium")


class Dispatch(Fixture):
    def test_module_table_read_by_a_function(self):
        for target in ("_square", "_cube"):
            edge = self.assertEdge("dispatch", "plugin.tables:apply", f"plugin.tables:{target}")
            self.assertEqual(edge.via, "table RULES")
        self.assertEdge("dispatch", "plugin.tables:names", "plugin.tables:_unused_but_tabled")

    def test_table_entries_are_not_also_references_from_module_level(self):
        self.assertFalse(self.find("reference", "plugin.tables:<module>"))

    def test_local_and_class_tables(self):
        caller = "plugin.tables:local_dispatch"
        self.assertEdge("dispatch", caller, f"{caller}._a")
        self.assertEdge("dispatch", caller, f"{caller}._b")
        self.assertEdge("dispatch", "plugin.tables:Shapes.area", "plugin.tables:_square")


class Getattr(Fixture):
    def test_constant_name_on_a_module(self):
        self.assertEdge("getattr", "plugin.registry:by_getattr", "plugin.tables:apply", "high")
        self.assertEdge("getattr", "plugin.registry:by_import", "plugin.tables:names", "high")

    def test_prefix_on_self(self):
        for name in ("_visit_circle", "_visit_square"):
            self.assertEdge("getattr", "plugin.tables:Shapes.visit", f"plugin.tables:Shapes.{name}", "medium")

    def test_computed_name_is_a_low_wildcard(self):
        edge = self.assertEdge("getattr", "plugin.tables:Shapes.by_name", "plugin.tables:Shapes.*", "low")
        self.assertFalse(edge.resolved)
        self.assertEdge("getattr", "plugin.registry:by_getattr_alias", "plugin.tables:*", "low")

    def test_constant_name_of_a_data_attribute_is_no_edge(self):
        self.assertFalse(self.find(caller="plugin.tables:Shapes.label"))


class Plugins(Fixture):
    def test_entry_points_and_scripts(self):
        self.assertEdge("entry_point", "entrypoint:toy.providers", "plugin.provider:create_provider", "high")
        self.assertEdge("entry_point", "entrypoint:toy.consumers", "plugin:<module>")
        self.assertEdge("entry_point", "entrypoint:console_scripts", "host.cli:main")
        edge = self.assertEdge("entry_point", "entrypoint:console_scripts", "plugin.registry:one")
        self.assertEqual(edge.site, "setup.py:2")

    def test_plugin_loaders_resolve_the_group(self):
        self.assertEdge("plugin_loader", "host.loader:load_all", "entrypoint:toy.providers", "high")
        self.assertEdge("plugin_loader", "host.loader:load_imported_name", "entrypoint:toy.providers")
        self.assertEdge("plugin_loader", "host.loader:load_literal", "entrypoint:toy.literal")

    def test_hook_strings_in_python_and_json(self):
        python = [e for e in self.find("import_string", "dynamic-import:*", "plugin.checks:check_call")
                  if e.site.endswith(".py:3")]
        self.assertTrue(python)
        sites = {e.site for e in self.find("import_string", callee="plugin.checks:check_call")}
        self.assertIn("src/plugin/provider.json:1", sites)
        self.assertEdge("import_string", "dynamic-import:*", "plugin.checks:Checker.run")
        self.assertNoEdge("plugin.checks:missing_function")
        self.assertFalse([e for e in self.edges if e.site == "src/plugin/provider.py:1"])  # docstring
        self.assertFalse([e for e in self.edges if e.site == "src/plugin/provider.py:11"])

    def test_computed_import_feeds_the_hook_node(self):
        self.assertEdge("import_module", "host.loader:import_hook", "dynamic-import:*", "low")
        self.assertEdge("import_module", "plugin.registry:by_import", "plugin.tables:<module>", "high")


class Decorators(Fixture):
    def test_registering_and_wrapping_decorators(self):
        self.assertEdge("registry", "plugin.registry:register", "plugin.registry:one", "high")
        self.assertEdge("decorator", "plugin.registry:logged", "plugin.registry:two", "medium")
        self.assertEdge("decorator", "plugin.registry:<module>", "plugin.registry:logged", "high")
        self.assertNoEdge("plugin.registry:register", "plugin.registry:<module>")  # @register(...) is a call
        self.assertEdge("registry", "plugin.registry:show", "plugin.registry:_show_int", "high")


class Classes(Fixture):
    def test_property_read(self):
        self.assertEdge("property", "plugin.tables:Shapes.doubled", "plugin.tables:Shapes.size", "high")
        self.assertEdge("property", "plugin.tables:Shapes.shown", "plugin.tables:Shapes.size")
        self.assertFalse(self.find("callable_arg", callee="plugin.tables:Shapes.size"))

    def test_property_by_unique_name_on_an_unknown_receiver(self):
        edge = self.assertEdge("property", "plugin.registry:unknown_receiver", "plugin.tables:Shapes.edge_count", "low")
        self.assertIn("receiver type unknown", edge.via)
        self.assertNoEdge("plugin.tables:Shapes.size", "plugin.registry:unknown_receiver")  # not compound
        self.assertNoEdge("plugin.tables:Shapes.colour_name")  # also an attribute of another class
        self.assertFalse(self.find(caller="plugin.registry:unknown_receiver", callee="plugin.tables:Base.run"))

    def test_override(self):
        self.assertEdge("override", "plugin.tables:Base.run", "plugin.tables:Child.run", "medium")

    def test_framework_hooks(self):
        self.assertEdge("framework_hook", "framework:logging.Filter", "plugin.tables:Quiet.filter")
        self.assertEdge("framework_hook", "framework:torch.nn.Module", "plugin.tables:Net.forward")
        self.assertEdge("framework_hook", "framework:module-attribute", "host:__getattr__")
        self.assertEdge("dunder", "framework:python-data-model", "plugin.tables:Shapes.__len__")
        self.assertNoEdge("plugin.ui:Panel.__init__", "framework:python-data-model")


class Pytest(Fixture):
    def test_fixtures_by_parameter_name_and_usefixtures(self):
        test = "plugin/tests/test_plugin.py:test_uses"
        self.assertEdge("fixture", test, "plugin/tests/conftest.py:checker", "high")
        self.assertEdge("fixture", test, "plugin/tests/test_plugin.py:local")
        self.assertEdge("fixture", test, "plugin/tests/conftest.py:_renamed_fixture")
        self.assertEdge("fixture", "plugin/tests/test_plugin.py:local", "plugin/tests/conftest.py:checker")
        self.assertEdge("fixture", "plugin/tests/test_plugin.py:TestGroup", "plugin/tests/conftest.py:checker")

    def test_tests_and_hooks_are_roots(self):
        self.assertEdge("root", "framework:pytest", "plugin/tests/test_plugin.py:test_uses")
        self.assertEdge("root", "framework:pytest", "plugin/tests/test_plugin.py:TestGroup.test_method")
        self.assertNoEdge("plugin/tests/test_plugin.py:TestGroup.helper", "framework:pytest")
        self.assertEdge("framework_hook", "framework:pytest", "plugin/tests/conftest.py:pytest_configure")


class Negatives(Fixture):
    def test_direct_calls_annotations_isinstance_and_shadowing_are_not_edges(self):
        self.assertFalse(self.find(caller="plugin.registry:not_dynamic"))
        self.assertFalse(self.find(caller="plugin.registry:typed"))
        self.assertFalse(self.find(caller="plugin.registry:shadowed"))

    def test_every_edge_is_well_formed(self):
        for edge in self.edges:
            self.assertIn(edge.kind, de.KINDS)
            self.assertIn(edge.confidence, {"high", "medium", "low"})
            self.assertRegex(edge.site, r":\d+$")
            self.assertTrue(edge.resolved or edge.confidence == "low", edge)
        self.assertEqual(set(de.KINDS), set(de.PRIORITY))


class Notebooks(Fixture):
    def test_notebook_sites_name_the_cell(self):
        edge = self.assertEdge("higher_order", "plugin/notebooks/demo.ipynb:<module>", "plugin.ui:_work")
        self.assertEqual(edge.site, "notebooks/demo.ipynb:cell3:2")

    def test_indented_magic_and_broken_cell(self):
        sites = {e.site for e in self.find("higher_order", callee="plugin.ui:_work")}
        self.assertIn("notebooks/demo.ipynb:cell4:3", sites)
        self.assertNotIn("notebooks/demo.ipynb", self.failed["plugin"])


class Dedupe(unittest.TestCase):
    def test_strongest_kind_wins_on_one_site(self):
        weak = de.Edge("b", "m:f", "m:g", "reference", "x.py:1", "medium", "reference")
        strong = de.Edge("b", "m:f", "m:g", "callback", "x.py:1", "high", "on_click")
        self.assertEqual(de.dedupe([weak, strong]), [strong])
        self.assertEqual(de.dedupe([strong, weak]), [strong])


class Cli(Fixture):
    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            status = de.main([str(a) for a in args])
        return status, out.getvalue(), err.getvalue()

    def test_jsonl_json_and_markdown(self):
        status, out, _ = self.run_main(self.host, self.plugin)
        self.assertEqual(status, 0)
        rows = [json.loads(line) for line in out.splitlines()]
        self.assertEqual(len(rows), len(self.edges))
        self.assertEqual(set(rows[0]), {"brick", "caller", "callee", "kind", "site", "confidence",
                                        "via", "resolved"})
        status, out, _ = self.run_main(self.host, self.plugin, "--format", "json", "--package-only")
        data = json.loads(out)
        self.assertEqual((data["format"], data["version"]), (de.FORMAT, de.VERSION))
        self.assertTrue(all(e["site"].startswith("src/") for e in data["edges"]))
        self.assertIn("src/plugin/provider.json:1", {e["site"] for e in data["edges"]})
        status, out, _ = self.run_main(self.host, self.plugin, "--format", "markdown")
        self.assertIn("| callback |", out)

    def test_missing_folder_is_a_usage_error(self):
        status, _, err = self.run_main(self.tmp / "nope")
        self.assertEqual(status, 2)
        self.assertIn("not a folder", err)


if __name__ == "__main__":
    unittest.main()
