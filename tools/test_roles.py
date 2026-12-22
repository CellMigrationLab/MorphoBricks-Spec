"""Self-tests of GR4: ``tools/graph/roles.py``, the ``work`` facts it reads, and ``topology.py roles``.

Every test builds small bricks (fixture packages) in a throwaway folder; none reads a real brick.
Run with ``python -I -m pytest tools`` or ``python -I -m unittest discover -s tools``.
"""

from __future__ import annotations

import json
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import topology as cli  # noqa: E402
from graph import roles  # noqa: E402
from graph.build import build  # noqa: E402
from graph.facts import file_facts  # noqa: E402
from graph.trees import WorkTree  # noqa: E402

TOY = {
    "pyproject.toml": """\
        [project]
        name = "toy"
        [project.scripts]
        toy = "toy.cli:main"
        [project.entry-points."home.providers"]
        toy = "toy.provider:Provider"
        [tool.morphobricks.code-rules.layers]
        "toy.mixed" = "pure"
        """,
    "src/toy/__init__.py": "",
    "src/toy/maths.py": """\
        import numpy as np


        def spread(values):
            centre = np.median(values)
            return 1.4826 * np.median(np.abs(values - centre))


        def score(values):
            return inner(values) / np.std(values)


        def inner(values):
            return np.mean(values) - np.min(values)


        def shaped(values):
            return np.asarray(values).reshape(-1)


        def joined(output, name, REPORT_FILENAME):
            return [output / name, output / REPORT_FILENAME, output / "a.csv"]
        """,
    "src/toy/mixed.py": """\
        import json

        import numpy as np


        def load(path):
            with open(path) as handle:
                return json.load(handle)


        def mean_of(path):
            data = json.loads(path.read_text())
            return np.mean(data) * 2.0 - np.std(data)
        """,
    "src/toy/plots.py": """\
        def draw(ax, xs, ys):
            low, high = ax.get_xlim()
            pad = 0.1 * (high - low) / 2 - 0.5 * low
            ax.scatter(xs, ys)
            ax.annotate("top", (low - pad, high + pad))
            ax.set_title("Everything")
            ax.set_xlim(low - pad, high + pad)
        """,
    "src/toy/settings.py": """\
        def read_settings(given):
            settings = dict(given)
            settings.setdefault("device", "cpu")
            return settings


        def options(parser):
            parser.add_argument("--device")
            parser.add_argument("--seed")
            return parser
        """,
    "src/toy/steps.py": """\
        from .maths import score, spread
        from .mixed import load
        from .settings import read_settings


        def run(path, given):
            settings = read_settings(given)
            data = load(path)
            first = spread(data)
            return first, score(data), settings


        def guided(path):
            return spread(load(path))


        def ask(client, given):
            client.fetch(given)
            client.fetch(given)
            return client.fetch(given)


        class Client:
            def fetch(self, what):
                return what
        """,
    "src/toy/cli.py": """\
        from .steps import run


        def main():
            return run("a", {})
        """,
    "src/toy/provider.py": """\
        from .steps import guided


        class Provider:
            def run_fov(self, path):
                return guided(path)
        """,
}


class Toy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.root = Path(cls.folder.name) / "Toy"
        for name, text in TOY.items():
            path = cls.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(text), encoding="utf-8")
        cls.graph = build([WorkTree(cls.root)])
        cls.found = roles.roles(cls.graph)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def role(self, name: str) -> roles.Role:
        return self.found["toy." + name]

    def test_each_role(self):
        for name, main in (("maths:spread", "compute"), ("mixed:load", "files"), ("plots:draw", "show"),
                           ("settings:options", "settings"), ("steps:run", "pass"), ("cli:main", "pass")):
            self.assertEqual(self.role(name).main, main, (name, self.role(name)))

    def test_two_close_roles_are_named_instead_of_guessed(self):
        role = self.role("settings:read_settings")
        self.assertEqual((role.main, role.near), ("unsure", "settings or compute"))

    def test_maths_is_new_values_not_reshaping_or_paths(self):
        self.assertTrue(self.role("maths:spread").maths)
        self.assertFalse(self.role("maths:shaped").maths)
        self.assertFalse(self.role("maths:joined").maths)

    def test_the_evidence_names_what_is_called_outside_the_bricks(self):
        self.assertIn("numpy.median", self.role("maths:spread").evidence["maths"])
        self.assertIn("json.load", self.role("mixed:load").evidence["files"])

    def test_calls_that_are_not_resolved_leave_it_unsure(self):
        role = self.role("steps:ask")
        self.assertEqual(role.main, "unsure")
        self.assertIn("pass", role.near)

    def test_a_module_mixes_when_one_function_computes_and_one_touches_files(self):
        modules = {m.module: m for m in roles.modules(self.graph, self.found, {"toy.mixed": "pure"})}
        self.assertTrue(modules["toy.mixed"].mixes)
        self.assertEqual(modules["toy.mixed"].both, ["toy.mixed:mean_of"])
        self.assertEqual(modules["toy.mixed"].layer, "pure")
        self.assertFalse(modules["toy.maths"].mixes)

    def test_several_routes_are_listed_only_where_the_paths_share_no_function(self):
        starts = roles.entries(self.graph, {"Toy": (self.root / "pyproject.toml").read_text(encoding="utf-8")})
        self.assertEqual(starts["cli"], ["toy.cli:main"])
        self.assertIn("toy.provider:Provider.run_fov", starts["provider"])
        rows = {r["id"]: r for r in roles.several_routes(self.graph, self.found, starts)}
        self.assertEqual(list(rows), ["toy.maths:spread"])  # score and inner: the command line only
        self.assertEqual(rows["toy.maths:spread"]["called_by"], ["toy.steps:guided", "toy.steps:run"])

    def test_the_command_and_its_counts_name_no_function(self):
        out = self.root.parent / "out.json"
        self.assertEqual(cli.main(["roles", str(self.root), "--json", str(out)]), 0)
        data = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(data["counts"]["Toy"]["modules that mix"], 1)
        self.assertEqual(data["declared pure, touch files"], {"toy.mixed": ["toy.mixed:load", "toy.mixed:mean_of"]})
        self.assertEqual(cli.main(["roles", str(self.root), "--counts", "--json", str(out)]), 0)
        self.assertNotIn("toy.", out.read_text(encoding="utf-8"))


class MeetingPoints(unittest.TestCase):
    def test_a_diamond_meets_at_its_top_and_a_cycle_ends(self):
        dom = roles.meeting_points({"a": {"b", "c"}, "b": {"d"}, "c": {"d"}, "d": {"e"}, "e": {"d"}}, ["a"])
        self.assertEqual((dom["d"], dom["e"], dom["a"]), ("a", "d", ""))

    def test_two_starts_share_nothing(self):
        dom = roles.meeting_points({"a": {"x"}, "b": {"x"}, "x": {"y"}}, ["a", "b"])
        self.assertEqual((dom["x"], dom["y"]), ("", "x"))


class Work(unittest.TestCase):
    def work(self, text: str) -> dict:
        facts = file_facts(textwrap.dedent(text), "m")
        return next(s for s in facts["scopes"] if s["qual"] == "f")["work"]

    def test_indexes_texts_and_paths_are_not_arithmetic(self):
        self.assertEqual(self.work("def f(i, folder, n):\n    return i + 1, 'a' * n, folder / n, f'{n}' + n")["maths"], 0)
        self.assertEqual(self.work("def f(a, b):\n    b *= 2\n    return (a - b) / a ** 2")["maths"], 4)

    def test_a_refusal_does_not_count(self):
        work = self.work("""\
            def f(a):
                if a:
                    raise ValueError(text("many words are said in here", a - 2))
                return g(a).mean()
            """)
        self.assertEqual(work["calls"], {"g": 1})
        self.assertEqual(work["chained"], {"mean": 1})
        self.assertEqual((work["words"], work["logic"]), (0, 0))


if __name__ == "__main__":
    unittest.main()
