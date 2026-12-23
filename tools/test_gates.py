"""Self-tests of the shared ADR 0014 gates (``tools/gates/``).

Run with ``python -I -m pytest tools`` or ``python -I -m unittest discover -s tools``. Every test
builds a small brick in a throwaway folder (some with git); none reads the network or a real brick.
Each gate has a case it must refuse and a case it must accept.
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

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(TOOLS / "gates"))

import cross_brick  # noqa: E402
import entry_gates  # noqa: E402
import gates  # noqa: E402
import scan  # noqa: E402

PYPROJECT = """\
[project]
name = "toy"
version = "0"

[project.scripts]
toy = "toy.cli:main"

[tool.morphobricks.code-rules.layers]
"toy.stats" = "pure"
"toy.reader" = "io"
"toy.flow" = "orchestration"
"toy.cli" = "ui"
"toy._helpers" = "pure"
"toy.sub" = "orchestration"
"toy.sub.inner" = "pure"
"""

REGISTER = """\
[brick]
package = "toy"

[[math]]
name = "cohens_d"
home = "toy.stats"
what = "Cohen's d with the pooled SD"

[[constants]]
name = "ALPHA"
home = "toy.stats"
value = 0.05

[primitives]
extra = []

[primitives.homes]
"toy.stats" = ["*"]

[wrappers]
layers = ["ui"]
commands = ["toy.cli.main"]
forbidden_imports = ["numpy"]
display_imports = []
display_calls = []

[route_callables]
python = "run"
cli = "main"

[[routes]]
name = "cli"
ships = "script:toy"
tests = ["tests/test_routes.py::test_cli_equals_python"]

[[routes]]
name = "notebook"
ships = "notebook:notebooks/demo.ipynb"
tests = ["tests/test_routes.py::test_cli_equals_python"]

[[refusals]]
code = "E_EMPTY"
rule = "empty table"
applies_to = ["python", "cli"]
tests = ["tests/test_routes.py::test_cli_equals_python"]
"""

CLEAN = {
    "src/toy/__init__.py": "from toy.flow import run\n",
    "src/toy/stats.py": '''\
        import numpy as np
        from scipy import stats

        ALPHA = 0.05


        def cohens_d(a, b):
            """Return Cohen's d."""
            return (np.mean(a) - np.mean(b)) / np.std(np.r_[a, b], ddof=1)


        def p_value(a, b):
            """Return the t-test p-value."""
            return stats.ttest_ind(a, b).pvalue
        ''',
    "src/toy/reader.py": '''\
        def read(path):
            """Return the file's text."""
            with open(path) as handle:
                return handle.read()
        ''',
    "src/toy/flow.py": '''\
        from toy.reader import read
        from toy.stats import ALPHA, cohens_d


        def run(path, alpha=ALPHA):
            """Read, check and compute."""
            text = read(path)
            if not text:
                raise ValueError("E_EMPTY")
            return cohens_d([1.0], [2.0]) < alpha
        ''',
    "src/toy/cli.py": '''\
        import sys

        from toy.flow import run


        def main(argv=None):
            """Run the command line."""
            print(run((argv or sys.argv)[1]))
        ''',
    "src/toy/_helpers.py": "VALUE = 1\n",
    "src/toy/sub/__init__.py": "from .inner import thing\n",
    "src/toy/sub/inner.py": "def thing():\n    return 1\n",
    "tests/test_routes.py": '''\
        import pytest
        from equivalence import assert_routes_identical
        from notebooks import run_notebook

        from toy import run
        from toy.cli import main


        def test_cli_equals_python(tmp_path):
            path = tmp_path / "x.txt"
            path.write_text("x")
            assert_routes_identical({"cli": main(["toy", str(path)]), "python": run(str(path)),
                                     "notebook": run_notebook("notebooks/demo.ipynb")})
            path.write_text("")
            for route in (lambda: run(str(path)), lambda: main(["toy", str(path)])):
                with pytest.raises(ValueError, match="E_EMPTY"):
                    route()
        ''',
}


def notebook(*cells: str) -> str:
    """Return a notebook holding these code cells."""
    return json.dumps({"cells": [{"cell_type": "code", "source": cell} for cell in cells], "metadata": {},
                       "nbformat": 4, "nbformat_minor": 5})


class Toy(unittest.TestCase):
    """A clean toy brick in a temporary folder: every gate passes on it as written."""

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="gates_"))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.write("pyproject.toml", PYPROJECT)
        self.write("tools/gates_register.toml", REGISTER)
        self.write("tools/gates_baseline.json", '{"schema": 1, "entries": {}}\n')
        self.write("notebooks/demo.ipynb", notebook("# @title Run\nimport toy\n%matplotlib inline\nresult = toy.run('x')\n"))
        for name, text in CLEAN.items():
            self.write(name, textwrap.dedent(text))

    def write(self, name: str, text: str) -> None:
        """Write a file of the toy brick."""
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def append(self, name: str, text: str) -> None:
        """Append code to a file of the toy brick."""
        path = self.root / name
        path.write_text(path.read_text(encoding="utf-8") + textwrap.dedent(text), encoding="utf-8")

    def findings(self) -> tuple[list[scan.Finding], list[str]]:
        """Return the gates' findings and problems on the toy brick."""
        return gates.all_findings(gates.load(self.root))

    def keys(self, gate: str) -> list[str]:
        """Return the keys of one gate's findings."""
        return [finding.key for finding in self.findings()[0] if finding.gate == gate]

    def run_gates(self, *argv: str) -> tuple[int, str]:
        """Run the command line on the toy brick; return its exit code and output."""
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            try:
                code = gates.run(["--root", str(self.root), *argv])
            except SystemExit as stop:  # argparse refuses a usage error
                code = int(stop.code or 0)
        return code, out.getvalue()


class CleanBrick(Toy):
    def test_the_clean_toy_passes_every_gate(self) -> None:
        code, out = self.run_gates()
        self.assertEqual(code, 0, out)
        self.assertIn("0 findings, 0 problems", out)


class PrimitiveGate(Toy):
    """G4."""

    def test_a_statistic_outside_its_home_is_refused_through_an_alias(self) -> None:
        self.append("src/toy/flow.py", """
            import scipy.stats as st


            def p_again(a, b):
                return st.mannwhitneyu(a, b).pvalue
            """)
        self.assertEqual(self.keys("G4"), ["G4 src/toy/flow.py::p_again calls scipy.stats.mannwhitneyu"])

    def test_permutation_keys_and_a_log_of_means_are_refused_but_other_logs_pass(self) -> None:
        self.append("src/toy/flow.py", """
            import numpy as np


            def shuffle(rng, values):
                return values[np.argsort(rng.random(len(values)))]


            def log_fold(a, b):
                return np.log(np.mean(a) / np.mean(b))


            def log_area(width, height):
                return np.log(width / height)
            """)
        self.assertEqual(self.keys("G4"), ["G4 src/toy/flow.py::log_fold calls log of a ratio of means",
                                           "G4 src/toy/flow.py::shuffle calls permutation keys"])

    def test_a_brick_primitive_is_refused_outside_the_homes_named_for_it(self) -> None:
        register = REGISTER.replace('extra = []', 'extra = ["percentile"]').replace(
            '"toy.stats" = ["*"]', '"toy.stats" = ["*"]\n"toy.reader" = ["percentile"]')
        self.write("tools/gates_register.toml", register)
        self.append("src/toy/reader.py", "\n\ndef low(values):\n    return np.percentile(values, 1)\n")
        self.append("src/toy/flow.py", "\n\ndef high(values):\n    return np.percentile(values, 99)\n")
        self.assertEqual(self.keys("G4"), ["G4 src/toy/flow.py::high calls percentile"])


class DuplicateGate(Toy):
    """G5."""

    BODY = """

        def {name}({a}, {b}):
            total = 0
            for item in {a}:
                if item > {b}:
                    total += item
                else:
                    total -= {k}
            return total
        """

    def test_a_body_equal_after_renaming_is_refused(self) -> None:
        self.append("src/toy/flow.py", self.BODY.format(name="first", a="xs", b="limit", k=1))
        self.append("src/toy/reader.py", self.BODY.format(name="second", a="values", b="cut", k=7))
        self.assertIn("G5 src/toy/flow.py::first body ~ src/toy/reader.py::second", self.keys("G5"))

    def test_short_bodies_are_not_compared(self) -> None:
        self.append("src/toy/flow.py", "\n\ndef one(x):\n    return x + 1\n")
        self.append("src/toy/reader.py", "\n\ndef two(y):\n    return y + 2\n")
        self.assertEqual(self.keys("G5"), [])

    def test_a_text_clone_between_a_cell_and_the_code_is_refused(self) -> None:
        line = "values = [alpha + beta * gamma for alpha, beta, gamma in zip(a_list, b_list, c_list)]\n"
        self.append("src/toy/flow.py", "\n\ndef copied(a_list, b_list, c_list):\n" + "".join(
            "    " + line for _ in range(3)) + "    return values\n")
        self.write("notebooks/demo.ipynb", notebook("# @title Copy\n" + line * 3))
        clones = [key for key in self.keys("G5") if "clone" in key]
        self.assertIn("G5 notebooks/demo.ipynb::#Copy clone ~ src/toy/flow.py::copied", clones)


class ConstantGate(Toy):
    """G6."""

    def test_a_second_assignment_and_an_unimported_literal_are_refused(self) -> None:
        self.append("src/toy/reader.py", "\n\nALPHA = 0.05\n\n\ndef check(p):\n    return p < 0.05\n")
        self.assertEqual(self.keys("G6"), ["G6 src/toy/reader.py::<module> assigns ALPHA",
                                           "G6 src/toy/reader.py::check literal ALPHA"])

    def test_plot_geometry_and_an_imported_constant_pass(self) -> None:
        self.append("src/toy/flow.py", "\n\ndef draw(ax):\n    ax.plot([0], alpha=0.05)\n    return 0.05 > 1\n")
        self.assertEqual(self.keys("G6"), [])

    def test_a_constant_with_its_scan_off_is_still_refused_when_assigned_twice(self) -> None:
        register = REGISTER.replace("value = 0.05\n", 'value = 0.05\nscan_value = false\nwhy = "too common"\n')
        self.write("tools/gates_register.toml", register)
        self.append("src/toy/reader.py", "\n\nALPHA = 0.05\n\n\ndef check(p):\n    return p < 0.05\n")
        self.assertEqual(self.keys("G6"), ["G6 src/toy/reader.py::<module> assigns ALPHA"])


class LayerGate(Toy):
    """G8."""

    def test_core_importing_orchestration_is_refused(self) -> None:
        self.append("src/toy/stats.py", "\nfrom toy.flow import run\n")
        self.assertEqual(self.keys("G8"), ["G8 src/toy/stats.py::<imports> imports toy.flow"])

    def test_a_wrapper_importing_the_core_or_a_private_name_is_refused(self) -> None:
        self.append("src/toy/cli.py", "\nfrom toy.stats import cohens_d\nfrom toy.flow import _hidden\n")
        self.assertEqual(self.keys("G8"), ["G8 src/toy/cli.py::<imports> imports toy.flow._hidden",
                                           "G8 src/toy/cli.py::<imports> imports toy.stats"])

    def test_a_wrapper_may_import_a_private_part_of_another_wrapper(self) -> None:
        self.write("pyproject.toml", PYPROJECT + '"toy.cli_parts" = "ui"\n')
        self.write("src/toy/cli_parts.py", "class _Card:\n    pass\n")
        self.append("src/toy/cli.py", "\nfrom toy.cli_parts import _Card\n")
        self.assertEqual(self.keys("G8"), [])

    def test_the_core_may_use_io_and_relative_imports_resolve_in_a_subpackage(self) -> None:
        self.append("src/toy/stats.py", "\nfrom toy.reader import read\n")
        self.append("src/toy/sub/__init__.py", "from ..cli import main\n")
        self.assertEqual(self.keys("G8"), ["G8 src/toy/sub/__init__.py::<imports> imports toy.cli"])


class ThinWrapperGate(Toy):
    """G9."""

    def test_a_cell_with_logic_or_too_many_lines_is_refused(self) -> None:
        long_cell = "# @title Long\nimport numpy as np\n" + "x = 1\n" * 16 + "for i in range(3):\n    pass\n"
        self.write("notebooks/demo.ipynb", notebook(long_cell))
        self.assertEqual(self.keys("G9"), ["G9 notebooks/demo.ipynb::#Long imports numpy",
                                           "G9 notebooks/demo.ipynb::#Long lines",
                                           "G9 notebooks/demo.ipynb::#Long loop"])

    def test_a_long_command_and_its_forbidden_import_are_refused(self) -> None:
        body = "".join(f"    x{i} = {i}\n" for i in range(26))
        self.append("src/toy/cli.py", f"\nimport numpy\n\n\ndef main(argv=None):\n{body}")
        self.assertEqual(self.keys("G9"), ["G9 src/toy/cli.py::<imports> imports numpy",
                                           "G9 src/toy/cli.py::main statements"])

    def test_a_command_pattern_that_matches_nothing_is_a_problem(self) -> None:
        self.write("tools/gates_register.toml", REGISTER.replace('"toy.cli.main"', '"toy.cli.*_command"'))
        self.assertIn("G9 register: the command pattern 'toy.cli.*_command' matches no function", self.findings()[1])


class RegisterGate(Toy):
    """G3 and G7."""

    def test_a_constant_its_home_does_not_assign_is_a_problem(self) -> None:
        self.write("tools/gates_register.toml", REGISTER.replace("value = 0.05", "value = 0.01"))
        self.assertIn("G3 register: toy.stats does not assign ALPHA = 0.01", self.findings()[1])

    def test_turning_a_scan_off_needs_a_why(self) -> None:
        self.write("tools/gates_register.toml", REGISTER.replace("value = 0.05\n", "value = 0.05\nscan_value = false\n"))
        self.assertIn("G3 register: ALPHA turns its literal scan off without a 'why'", self.findings()[1])

    def test_a_fast_variant_needs_a_test_on_every_edge_case(self) -> None:
        register = REGISTER.replace('what = "Cohen\'s d with the pooled SD"',
                                    'what = "d"\nfast_variants = [{ name = "fast_d", home = "toy.stats" }]')
        self.write("tools/gates_register.toml", register)
        self.append("src/toy/stats.py", "\n\ndef fast_d(a, b):\n    return cohens_d(a, b)\n")
        self.assertEqual([f.size for f in self.findings()[0] if f.gate == "G7"], [4])
        self.write("tests/test_fast.py", "import numpy as np\n\n\ndef test_fast():\n"
                                         "    np.testing.assert_allclose(fast_d(np.ones(3)), cohens_d(np.ones(3)),"
                                         " equal_nan=True)\n")
        self.assertEqual(len(self.keys("G7")), 1)  # one input of its own: not the S2 cases

    def test_the_shared_check_covers_the_edge_cases_unless_narrowed(self) -> None:
        register = REGISTER.replace('what = "Cohen\'s d with the pooled SD"',
                                    'what = "d"\nfast_variants = [{ name = "fast_d", home = "toy.stats" }]')
        self.write("tools/gates_register.toml", register)
        self.append("src/toy/stats.py", "\n\ndef fast_d(a, b):\n    return cohens_d(a, b)\n")
        self.write("tests/test_fast.py", "from fast_variants import check_fast_variant\n\n\n"
                                         "def test_fast():\n    check_fast_variant(cohens_d, fast_d)\n")
        self.assertEqual(self.keys("G7"), [])
        self.write("tests/test_fast.py", "def test_fast():\n    check_fast_variant(cohens_d, fast_d, cases=['random'])\n")
        self.assertEqual(len(self.keys("G7")), 1)

    def test_an_unexplained_notebook_exclusion_is_a_problem(self) -> None:
        self.write("tools/gates_register.toml", REGISTER + '\n[[notebooks.excluded]]\npath = "notebooks/demo.ipynb"\n')
        self.assertIn("G9 register: notebooks/demo.ipynb is excluded from execution without a 'why'", self.findings()[1])


class RouteGate(Toy):
    """G10."""

    def test_a_shipped_route_without_its_row_is_refused(self) -> None:
        self.write("pyproject.toml", PYPROJECT.replace('toy = "toy.cli:main"', 'toy = "toy.cli:main"\ntoy2 = "toy.cli:main"'))
        self.assertIn("G10 tools/gates_register.toml::<routes> route script:toy2 not registered", self.keys("G10"))

    def test_a_notebook_is_a_route(self) -> None:
        self.write("notebooks/other.ipynb", notebook("import toy\n"))
        self.assertIn("G10 tools/gates_register.toml::<routes> route notebook:notebooks/other.ipynb not registered",
                      self.keys("G10"))

    def test_a_refusal_untested_on_a_route_is_refused(self) -> None:
        self.write("tests/test_routes.py", "from toy import run\n\n\ndef test_cli_equals_python():\n"
                                           "    assert run('x') == 'E_EMPTY'\n")
        # a Python-only test runs neither the CLI nor the notebook row (Spec issue 109)
        self.assertEqual(self.keys("G10"), ["G10 tools/gates_register.toml::<refusals> refusal E_EMPTY empty table",
                                            "G10 tools/gates_register.toml::<routes> route cli untested",
                                            "G10 tools/gates_register.toml::<routes> route notebook untested"])
        self.assertEqual(self.findings()[0][0].size, 1)  # tested on python, not on cli

    def test_naming_a_test_that_does_not_exist_is_a_problem(self) -> None:
        self.write("tests/test_routes.py", "def test_other():\n    pass\n")
        problems = self.findings()[1]
        self.assertTrue(any("names tests that do not exist" in p for p in problems), problems)


class RunRules(Toy):
    """G1 and G2."""

    def test_a_missing_register_fails(self) -> None:
        (self.root / "tools/gates_register.toml").unlink()
        code, out = self.run_gates()
        self.assertEqual(code, 1)
        self.assertIn("no register", out)

    def test_a_looser_threshold_fails_and_a_stricter_one_is_used(self) -> None:
        self.write("tools/gates_register.toml", REGISTER + "\n[limits]\nmax_cell_lines = 40\n")
        code, out = self.run_gates()
        self.assertEqual(code, 1)
        self.assertIn("never loosen", out)
        self.write("tools/gates_register.toml", REGISTER + "\n[limits]\nmax_cell_lines = 1\n")
        self.assertEqual(self.keys("G9"), ["G9 notebooks/demo.ipynb::#Run lines"])

    def test_a_source_that_does_not_parse_fails(self) -> None:
        self.append("src/toy/flow.py", "\ndef broken(:\n")
        code, out = self.run_gates()
        self.assertEqual(code, 1)
        self.assertIn("does not parse", out)

    def test_a_new_finding_fails_and_a_baselined_one_passes_until_it_shrinks(self) -> None:
        self.append("src/toy/reader.py", "\n\ndef check(p):\n    return p < 0.05\n")
        self.assertEqual(self.run_gates()[0], 1)
        self.assertEqual(self.run_gates("--write-baseline")[0], 2)  # argparse: --reason is required
        self.assertEqual(self.run_gates("--write-baseline", "--reason", "audit of 5 December 2026")[0], 0)
        entry = json.loads((self.root / "tools/gates_baseline.json").read_text())["entries"]
        self.assertEqual(entry["G6 src/toy/reader.py::check literal ALPHA"],
                         {"gate": "G6", "file": "src/toy/reader.py", "function": "check", "what": "literal ALPHA",
                          "size": 1, "reason": "audit of 5 December 2026"})
        self.assertEqual(self.run_gates()[0], 0)
        self.write("src/toy/reader.py", textwrap.dedent(CLEAN["src/toy/reader.py"]))
        code, out = self.run_gates()
        self.assertEqual(code, 1)
        self.assertIn("lower it with --lower-baseline", out)
        self.assertEqual(self.run_gates("--lower-baseline")[0], 0)
        self.assertEqual(json.loads((self.root / "tools/gates_baseline.json").read_text())["entries"], {})

    def test_an_entry_without_a_reason_fails(self) -> None:
        self.append("src/toy/reader.py", "\n\ndef check(p):\n    return p < 0.05\n")
        self.run_gates("--write-baseline", "--reason", "x")
        path = self.root / "tools/gates_baseline.json"
        path.write_text(path.read_text().replace('"reason": "x"', '"reason": " "'))
        self.assertIn("has no one-line reason", self.run_gates()[1])

    def test_check_against_refuses_a_grown_entry_and_an_unknown_base(self) -> None:
        git = ["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run([*git, "init", "-q"], check=True)
        self.append("src/toy/reader.py", "\n\ndef check(p):\n    return p < 0.05\n")
        self.run_gates("--write-baseline", "--reason", "audit")
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "-qm", "base"], check=True)
        self.assertEqual(self.run_gates("--check-against", "HEAD")[0], 0)
        self.append("src/toy/reader.py", "\n\ndef again(p):\n    return p > 0.05\n")
        self.run_gates("--write-baseline", "--reason", "raised")
        code, out = self.run_gates("--check-against", "HEAD")
        self.assertEqual(code, 1)
        self.assertIn("is new or grew (0 -> 1)", out)
        code, out = self.run_gates("--check-against", "no-such-branch")
        self.assertEqual(code, 1)
        self.assertIn("is not available here", out)

    def test_a_skipped_route_test_fails_with_a_test_report(self) -> None:
        report = self.root / "report.xml"
        case = ('<testsuite tests="1" failures="0" errors="0" skipped="0">'  # counts, as pytest writes (issue 109)
                '<testcase classname="tests.test_routes" name="test_cli_equals_python">{}</testcase></testsuite>')
        report.write_text(case.format(""))
        self.assertEqual(self.run_gates("--test-report", str(report))[0], 0)
        report.write_text(case.format('<skipped message="no data"/>'))
        code, out = self.run_gates("--test-report", str(report))
        self.assertEqual(code, 1)
        self.assertIn("test_cli_equals_python skipped", out)
        code, out = self.run_gates("--test-report", str(self.root / "missing.xml"))
        self.assertEqual(code, 1)



class Vendoring(unittest.TestCase):
    """``tools/vendor_gates.py`` and the brick's offline pin test."""

    def setUp(self) -> None:
        import vendor_gates

        self.vendor_gates = vendor_gates
        self.temp = Path(tempfile.mkdtemp(prefix="vendor_gates_"))
        self.addCleanup(shutil.rmtree, self.temp, True)
        self.spec, self.brick = self.temp / "spec", self.temp / "brick"
        self.git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(self.spec)]
        (self.spec / "tools").mkdir(parents=True)
        shutil.copytree(TOOLS / "gates", self.spec / "tools" / "gates", ignore=shutil.ignore_patterns("__pycache__"))
        subprocess.run([*self.git, "init", "-q"], check=True)
        self.sha = self.commit("gates")
        self.brick.mkdir()
        (self.brick / "pyproject.toml").write_text("[project]\nname = 'b'\n")

    def commit(self, message: str) -> str:
        """Commit the throwaway Spec; return the commit."""
        subprocess.run([*self.git, "add", "-A"], check=True)
        subprocess.run([*self.git, "commit", "-qm", message], check=True)
        return subprocess.run([*self.git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()

    def test_a_vendored_copy_checks_clean_and_any_edit_fails(self) -> None:
        self.vendor_gates.vendor(self.spec, self.brick, self.sha)
        self.assertEqual(self.vendor_gates.check(self.spec, self.brick), [])
        (self.brick / "tools/gates/__pycache__").mkdir()
        (self.brick / "tools/gates/__pycache__/scan.pyc").write_bytes(b"x")
        self.assertEqual(self.vendor_gates.check(self.spec, self.brick), [])
        with (self.brick / "tools/gates/scan.py").open("a") as handle:
            handle.write("# edited\n")
        self.assertEqual(len(self.vendor_gates.check(self.spec, self.brick)), 1)

    def test_the_brick_template_pin_test_agrees_with_the_tool(self) -> None:
        self.vendor_gates.vendor(self.spec, self.brick, self.sha)
        (self.brick / "tests").mkdir()
        shutil.copy(TOOLS / "brick_templates" / "test_gates_pin.py", self.brick / "tests")
        spec = __import__("importlib.util").util.spec_from_file_location("pin", self.brick / "tests/test_gates_pin.py")
        module = __import__("importlib.util").util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.test_the_vendored_gates_are_the_pinned_copy()
        (self.brick / "tools/gates/extra.py").write_text("x = 1\n")
        with self.assertRaises(AssertionError):
            module.test_the_vendored_gates_are_the_pinned_copy()

    def test_a_re_pin_replaces_the_copy_and_a_foreign_file_stops_it(self) -> None:
        self.vendor_gates.vendor(self.spec, self.brick, self.sha)
        (self.spec / "tools/gates/README.md").unlink()
        newer = self.commit("drop the README")
        self.vendor_gates.vendor(self.spec, self.brick, newer)
        self.assertFalse((self.brick / "tools/gates/README.md").exists())
        self.assertEqual(self.vendor_gates.check(self.spec, self.brick), [])
        (self.brick / "tools/gates/mine.py").write_text("x = 1\n")
        with self.assertRaises(self.vendor_gates.VendorError):
            self.vendor_gates.vendor(self.spec, self.brick, newer)


class ReviewRegressions(Toy):
    """The defects the audit of the shared gates reproduced (Spec PR 93), each refused now."""

    def git(self, *argv: str) -> None:
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@t", *argv],
                       check=True, capture_output=True)

    def commit_base(self) -> None:
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-qm", "base")

    def test_g4_reads_draws_and_statistics_through_every_import_form(self) -> None:
        self.append("src/toy/flow.py", """
            import numpy as np
            import numpy.random as npr
            from numpy.random import choice
            from scipy.stats import *


            def a(x, gen):
                return npr.permutation(x), choice(x, size=10), gen.permutation(x), np.log2(np.mean(x) / np.mean(x))
            """)
        self.assertEqual(self.keys("G4"), [
            "G4 src/toy/flow.py::<module> calls scipy.stats.* (a star import hides which primitives are called)",
            "G4 src/toy/flow.py::a calls log of a ratio of means",
            "G4 src/toy/flow.py::a calls permutation draw",
            "G4 src/toy/flow.py::a calls resampling draw"])

    def test_g6_scans_alpha_and_size_keywords_and_every_binding(self) -> None:
        self.append("src/toy/reader.py", "\n\ndef fdr(p):\n    return multipletests(p, alpha=0.05)\n\n\n"
                                         "ALPHA, BETA = 0.05, 2\n")
        self.assertEqual(self.keys("G6"), ["G6 src/toy/reader.py::<module> assigns ALPHA",
                                           "G6 src/toy/reader.py::fdr literal ALPHA"])

    def test_g8_lets_orchestration_import_the_root_and_reads_import_module(self) -> None:
        self.append("src/toy/flow.py", "\nfrom toy import run as again\n")
        self.append("src/toy/stats.py", "\nimport importlib\nflow = importlib.import_module('toy.flow')\n")
        self.assertEqual(self.keys("G8"), ["G8 src/toy/stats.py::<imports> imports toy.flow"])

    def test_g9_refuses_a_private_import_in_a_cell_and_a_computing_command(self) -> None:
        self.write("notebooks/demo.ipynb", notebook("# @title Run\nfrom toy._helpers import VALUE\nimport toy\n"))
        self.append("src/toy/cli.py", "\nimport torch\n\n\ndef main(argv=None):\n    return torch.mean(argv)\n")
        self.assertEqual(self.keys("G9"), ["G9 notebooks/demo.ipynb::#Run imports the private module toy._helpers",
                                           "G9 src/toy/cli.py::main calls torch.mean"])

    def test_g9_cell_titles_are_unique_and_colab_forms_and_cell_magics_are_read(self) -> None:
        self.write("notebooks/demo.ipynb", notebook("#@title Run { display-mode: 'form' }\nimport toy\n",
                                                    "# @title Run\nimport toy\n", "%%bash\nls -la | wc -l\n"))
        findings, problems = self.findings()
        self.assertEqual(problems, [])
        self.assertEqual([f.key for f in findings if f.gate == "G9"],
                         ["G9 notebooks/demo.ipynb::#Run title not unique"])

    def test_a_shell_line_alone_in_a_block_is_read(self) -> None:
        self.write("notebooks/demo.ipynb", notebook("# @title Setup\nimport sys\n\nif 'google.colab' in sys.modules:\n"
                                                    "    !git clone -q https://example.org/toy\n"
                                                    "    %pip install -q toy\n"))
        findings, problems = self.findings()
        self.assertEqual(problems, [])

    def test_g10_an_attribute_named_like_a_route_callable_reaches_nothing(self) -> None:
        self.write("tests/test_routes.py", "import subprocess\nfrom toy.cli import main\n\n\n"
                                           "def test_cli_equals_python():\n    subprocess.run(['toy'])\n"
                                           "    assert main(['toy']) != 'E_EMPTY'\n")
        found = [f for f in self.findings()[0] if f.gate == "G10"]
        self.assertEqual([(f.key, f.size) for f in found],
                         [("G10 tools/gates_register.toml::<refusals> refusal E_EMPTY empty table", 1),
                          ("G10 tools/gates_register.toml::<routes> route notebook untested", 1)])  # issue 109

    def test_a_non_finite_limit_fails(self) -> None:
        self.write("tools/gates_register.toml", REGISTER + "\n[limits]\nsimilarity = nan\n")
        code, out = self.run_gates()
        self.assertEqual(code, 1)
        self.assertIn("not a finite positive number", out)

    def test_excluded_fixtures_are_not_read(self) -> None:
        self.write("tests/data/test_broken.py", "def broken(:\n")
        self.write("tools/gates_register.toml", REGISTER.replace('package = "toy"',
                                                                 'package = "toy"\nexclude = ["tests/data/*"]'))
        self.assertEqual(self.findings()[1], [])

    def test_g2_a_renamed_baseline_a_new_zero_size_entry_and_a_loosened_register_fail(self) -> None:
        self.write("tools/other.json", '{"problems": {}}')
        self.write("tools/gates_register.toml", REGISTER.replace(
            'package = "toy"', 'package = "toy"\nother_baselines = ["tools/other.json"]'))
        self.commit_base()
        self.write("tools/other.json", '{"problems": {"identical bodies f and g": 0}}')
        code, out = self.run_gates("--check-against", "HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("identical bodies f and g is new", out)
        self.write("tools/other.json", '{"problems": {}}')
        self.append("src/toy/reader.py", "\n\ndef check(p):\n    return p < 0.05\n")
        register = REGISTER.replace('package = "toy"', 'package = "toy"\nbaseline = "tools/b2.json"\n'
                                    'other_baselines = ["tools/other.json"]')
        self.write("tools/gates_register.toml", register.replace('"toy.stats" = ["*"]',
                                                                 '"toy.stats" = ["*"]\n"toy.flow" = ["*"]'))
        self.run_gates("--write-baseline", "--reason", "x")
        code, out = self.run_gates("--check-against", "HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("G6 src/toy/reader.py::check literal ALPHA is new", out)
        self.assertIn("[primitives.homes] toy.flow: *", out)
        self.git("add", "-A")
        self.git("commit", "-qm", "raise\n\nOwner-decision: `G6 src/toy/reader.py::check literal ALPHA` "
                 "`[primitives.homes] toy.flow: *` the owner, 5 December 2026, issue 1")
        code, out = self.run_gates("--check-against", "HEAD~1")
        self.assertEqual(code, 0, out)
        self.assertIn("admitted by the owner's decision: `G6 src/toy/reader.py::check literal ALPHA` "
                      "`[primitives.homes] toy.flow: *` the owner, 5 December 2026, issue 1", out)

    def test_g2_reads_the_base_of_a_brick_in_a_subfolder(self) -> None:
        brick = self.root
        self.root = brick / "inner"
        shutil.copytree(brick, self.root, ignore=shutil.ignore_patterns("inner"))
        self.root = brick
        self.commit_base()
        self.root = brick / "inner"
        self.append("src/toy/reader.py", "\n\ndef check(p):\n    return p < 0.05\n")
        self.run_gates("--write-baseline", "--reason", "x")
        code, out = self.run_gates("--check-against", "HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("is new or grew (0 -> 1)", out)

    def test_rename_moves_an_entry_and_check_against_follows_it(self) -> None:
        self.append("src/toy/reader.py", "\n\ndef check(p):\n    return p < 0.05\n")
        self.run_gates("--write-baseline", "--reason", "audit")
        self.commit_base()
        path = self.root / "src/toy/reader.py"
        path.write_text(path.read_text().replace("def check(", "def verify("))
        code, out = self.run_gates("--rename", "src/toy/reader.py::check=src/toy/reader.py::verify",
                                   "--check-against", "HEAD")
        self.assertEqual(code, 0, out)
        entries = json.loads((self.root / "tools/gates_baseline.json").read_text())["entries"]
        self.assertEqual(entries["G6 src/toy/reader.py::verify literal ALPHA"]["renamed_from"],
                         "G6 src/toy/reader.py::check literal ALPHA")


class ExternalAuditRegressions(Toy):
    """The defects of the external audit of 6 December 2026 (docs/audits/spec-and-gates-review-2026-12-06.md),
    by its finding IDs: each reproduced by a test that failed before its fix, with the case the gate must accept."""

    FAST_REGISTER = REGISTER.replace('what = "Cohen\'s d with the pooled SD"',
                                     'what = "d"\nfast_variants = [{ name = "fast_d", home = "toy.stats" }]')

    def git(self, *argv: str) -> None:
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@t", *argv],
                       check=True, capture_output=True)

    def commit_base(self) -> None:
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-qm", "base")

    # --- G2 ---------------------------------------------------------------------------------

    def test_f04_two_renamed_entries_cannot_both_claim_one_old_entry(self) -> None:
        self.append("src/toy/reader.py", "\n\ndef check(p):\n    return p < 0.05\n")
        self.run_gates("--write-baseline", "--reason", "audit")
        self.commit_base()
        source = self.root / "src/toy/reader.py"
        source.write_text(source.read_text().replace("def check(p):\n    return p < 0.05\n",
                                                     "def one(p):\n    return p < 0.05\n\n\n"
                                                     "def two(p):\n    return p > 0.05\n"))
        path = self.root / "tools/gates_baseline.json"
        old_key = "G6 src/toy/reader.py::check literal ALPHA"
        entry = json.loads(path.read_text())["entries"][old_key]
        entries = {f"G6 src/toy/reader.py::{name} literal ALPHA": {**entry, "function": name, "renamed_from": old_key}
                   for name in ("one", "two")}
        gates._write(path, entries)
        code, out = self.run_gates("--check-against", "HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("G6 src/toy/reader.py::two literal ALPHA is new or grew (0 -> 1)", out)
        gates._write(path, {k: v for k, v in entries.items() if "::one" in k})  # one real rename passes
        source.write_text(source.read_text().replace("def two(p):\n    return p > 0.05\n", ""))
        self.assertEqual(self.run_gates("--check-against", "HEAD")[0], 0)

    # --- G6 ---------------------------------------------------------------------------------

    def test_f14_a_second_assignment_in_the_home_module_is_refused(self) -> None:
        self.append("src/toy/stats.py", "\nALPHA = 0.10\n")
        self.assertEqual(self.keys("G6"), ["G6 src/toy/stats.py::<module> assigns ALPHA"])

    def test_f16_importing_one_constant_does_not_hide_another_of_the_same_value(self) -> None:
        self.write("tools/gates_register.toml", REGISTER + '\n[[constants]]\nname = "Q_MAX"\nhome = "toy.stats"\n'
                                                          'value = 0.05\n')
        self.append("src/toy/stats.py", "\nQ_MAX = 0.05\n")
        self.append("src/toy/reader.py", "\nfrom toy.stats import ALPHA\n\n\ndef check(p):\n    return p < 0.05\n")
        self.assertEqual(self.keys("G6"), ["G6 src/toy/reader.py::check literal Q_MAX"])

    def test_f15_an_aliased_or_module_import_of_the_constant_counts_as_importing_it(self) -> None:
        self.append("src/toy/reader.py", "\nfrom toy.stats import ALPHA as A\n\n\ndef check(p):\n    return p < 0.05\n")
        self.assertEqual(self.keys("G6"), [])
        self.write("src/toy/reader.py", "from toy import stats\n\n\ndef check(p, a=stats.ALPHA):\n"
                                        "    return p < 0.05\n")
        self.assertEqual(self.keys("G6"), [])

    def test_f17_an_attribute_or_item_target_does_not_bind_the_constant_s_name(self) -> None:
        self.append("src/toy/reader.py", "\n\ndef store(table, ALPHA_ROW):\n    table.ALPHA = 1\n"
                                         "    table[ALPHA_ROW] = 2\n")
        self.write("tools/gates_register.toml", REGISTER.replace('name = "ALPHA"', 'name = "ALPHA"')
                   + '\n[[constants]]\nname = "ALPHA_ROW"\nhome = "toy.stats"\nvalue = 3\n')
        self.append("src/toy/stats.py", "\nALPHA_ROW = 3\n")
        self.assertEqual(self.keys("G6"), [])
        self.append("src/toy/reader.py", "\nALPHA_ROW = 3\n")
        self.assertEqual(self.keys("G6"), ["G6 src/toy/reader.py::<module> assigns ALPHA_ROW"])

    # --- G7 ---------------------------------------------------------------------------------

    def fast_brick(self, test: str) -> list[scan.Finding]:
        self.write("tools/gates_register.toml", self.FAST_REGISTER)
        self.append("src/toy/stats.py", "\n\ndef fast_d(a, b):\n    return cohens_d(a, b)\n")
        self.write("tests/test_fast.py", textwrap.dedent(test))
        return [f for f in self.findings()[0] if f.gate == "G7"]

    def test_f18_f19_naming_both_functions_and_the_cases_is_not_a_test_of_them(self) -> None:
        found = self.fast_brick("""\
            def test_fast_d_equals_cohens_d_on_random_constant_nan_and_tied():
                assert fast_d and cohens_d
            """)
        self.assertEqual([f.size for f in found], [4])

    def test_f20_a_local_check_fast_variant_or_the_wrong_functions_is_not_the_shared_check(self) -> None:
        found = self.fast_brick("""\
            def check_fast_variant(*args):
                pass


            def test_fast():
                check_fast_variant(cohens_d, fast_d)
            """)
        self.assertEqual([f.size for f in found], [4])
        found = self.fast_brick("""\
            from fast_variants import check_fast_variant


            def test_fast():
                check_fast_variant(cohens_d, cohens_d)
                fast_d
            """)
        self.assertEqual([f.size for f in found], [4])

    def test_f20_the_shared_check_on_both_functions_covers_the_cases_it_runs(self) -> None:
        self.assertEqual(self.fast_brick("""\
            import fast_variants as fv
            from toy.stats import cohens_d, fast_d


            def test_fast():
                fv.check_fast_variant(cohens_d, fast=fast_d)
            """), [])
        self.assertEqual(self.fast_brick("""\
            from fast_variants import check_fast_variant


            def test_some():
                check_fast_variant(cohens_d, fast_d, cases=["random", "constant"])


            def test_others():
                check_fast_variant(cohens_d, fast_d, cases=("missing", "tied"))
            """), [])
        found = self.fast_brick("""\
            from fast_variants import check_fast_variant


            def test_fast():
                check_fast_variant(cohens_d, fast_d, cases=["random"])
            """)
        self.assertEqual([f.size for f in found], [3])

    # --- G8 ---------------------------------------------------------------------------------

    def test_f21_a_module_without_a_layer_is_a_finding(self) -> None:
        self.write("src/toy/extra.py", "from toy.flow import run\n")
        self.assertEqual(self.keys("G8"), ["G8 src/toy/extra.py::<imports> no layer"])

    def test_f22_f23_import_module_is_read_through_its_alias_and_only_from_importlib(self) -> None:
        self.append("src/toy/stats.py", "\nfrom importlib import import_module as load\nflow = load('toy.flow')\n")
        self.assertEqual(self.keys("G8"), ["G8 src/toy/stats.py::<imports> imports toy.flow"])
        self.write("src/toy/stats.py", textwrap.dedent(CLEAN["src/toy/stats.py"])
                   + "\n\ndef import_module(name):\n    return name\n\n\nFLOW = import_module('toy.flow')\n")
        self.assertEqual(self.keys("G8"), [])

    # --- G9 ---------------------------------------------------------------------------------

    def test_f25_a_console_script_the_register_omits_is_still_scanned(self) -> None:
        self.write("pyproject.toml", PYPROJECT.replace('toy = "toy.cli:main"', 'toy = "toy.cli:main"\n'
                                                                               'toy-extra = "toy.cli:extra"'))
        self.append("src/toy/cli.py", "\n\ndef extra():\n    for item in range(3):\n        print(item)\n")
        self.assertEqual(self.keys("G9"), ["G9 src/toy/cli.py::extra loop"])

    # --- G10 --------------------------------------------------------------------------------

    def test_f27_f29_a_route_test_that_calls_no_route_is_untested(self) -> None:
        self.write("tests/test_routes.py", "from toy import run\nfrom toy.cli import main\n\n\n"
                                           "def test_cli_equals_python():\n    assert main and run\n"
                                           "    assert 'E_EMPTY'\n")
        self.assertEqual(self.keys("G10"), [
            "G10 tools/gates_register.toml::<refusals> refusal E_EMPTY empty table",
            "G10 tools/gates_register.toml::<routes> route cli untested",
            "G10 tools/gates_register.toml::<routes> route notebook untested"])

    def test_f28_a_refusal_test_must_name_the_registered_code(self) -> None:
        self.write("tests/test_routes.py", textwrap.dedent(CLEAN["tests/test_routes.py"]).replace("E_EMPTY", "E_OTHER"))
        self.assertEqual(self.keys("G10"), ["G10 tools/gates_register.toml::<refusals> refusal E_EMPTY empty table"])

    def test_f27_a_notebook_route_may_name_its_steps_class_or_the_notebook(self) -> None:
        self.append("src/toy/flow.py", "\n\nclass DemoSteps:\n    pass\n")
        self.write("tests/test_notebook.py", "from toy.flow import DemoSteps\n\n\ndef test_the_steps():\n"
                                             "    assert DemoSteps()\n")
        register = REGISTER.replace('ships = "notebook:notebooks/demo.ipynb"\ntests = ["tests/test_routes.py::test_cli_equals_python"]',
                                    'ships = "notebook:notebooks/demo.ipynb"\ntests = ["tests/test_notebook.py::test_the_steps"]')
        self.write("tools/gates_register.toml", register)
        self.assertIn("G10 tools/gates_register.toml::<routes> route notebook untested", self.keys("G10"))
        self.write("tools/gates_register.toml", register.replace('tests = ["tests/test_notebook.py::test_the_steps"]',
                                                                 'tests = ["tests/test_notebook.py::test_the_steps"]\n'
                                                                 'callables = ["DemoSteps"]'))
        self.assertEqual(self.keys("G10"), [])
        self.write("tools/gates_register.toml", register)
        self.write("tests/test_notebook.py", "import pytest\n\n\n@pytest.fixture\ndef book():\n"
                                             "    return 'notebooks/demo.ipynb'\n\n\ndef test_the_steps(book):\n"
                                             "    assert book\n")
        self.assertEqual(self.keys("G10"), [])

    def test_f27_a_dispatch_table_of_route_helpers_is_followed(self) -> None:
        self.write("tests/test_routes.py", textwrap.dedent("""\
            from notebooks import run_notebook
            from toy import run
            from toy.cli import main


            def _python(path):
                return run(path)


            def _cli(path):
                return main(["toy", path])


            def _notebook(path):
                return run_notebook("notebooks/demo.ipynb")


            ROUTES = {"python": _python, "cli": _cli, "notebook": _notebook}


            def test_cli_equals_python(tmp_path):
                results = [route(str(tmp_path)) for route in ROUTES.values()]
                assert results[0] == results[1] == results[2] != "E_EMPTY"
            """))
        self.assertEqual(self.keys("G10"), [])
        self.write("tests/test_routes.py", "from toy import run\nfrom toy.cli import main\n\n\nROUTES = [run, main]\n\n\n"
                                           "def test_cli_equals_python():\n    assert 'E_EMPTY'\n")
        self.assertEqual(len(self.keys("G10")), 3)  # the table is never read by the test

    def test_f06_a_changed_route_callable_or_a_row_callable_is_a_loosening(self) -> None:
        self.commit_base()
        self.write("tools/gates_register.toml", REGISTER.replace('cli = "main"', 'cli = "run"').replace(
            'ships = "script:toy"\n', 'ships = "script:toy"\ncallables = ["run"]\n'))
        code, out = self.run_gates("--check-against", "HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("[route_callables] cli: 'main' -> 'run'", out)
        self.assertIn("[[routes]] callables: cli: run", out)

    # --- P1 and P2 ---------------------------------------------------------------------------

    def test_f01_a_baseline_command_fails_while_a_problem_that_is_never_baselined_remains(self) -> None:
        self.write("tools/gates_register.toml", REGISTER.replace("value = 0.05", "value = 0.01"))
        code, out = self.run_gates("--write-baseline", "--reason", "audit")
        self.assertEqual(code, 1, out)
        self.assertIn("G3 register: toy.stats does not assign ALPHA = 0.01", out)
        self.assertEqual(self.run_gates("--lower-baseline")[0], 1)
        self.write("tools/gates_register.toml", REGISTER)
        self.assertEqual(self.run_gates("--lower-baseline")[0], 0)

    def test_f03_a_baseline_entry_must_name_its_file_and_function(self) -> None:
        self.append("src/toy/reader.py", "\n\ndef check(p):\n    return p < 0.05\n")
        self.run_gates("--write-baseline", "--reason", "audit")
        path = self.root / "tools/gates_baseline.json"
        path.write_text(path.read_text().replace('"function": "check"', '"function": ""'))
        code, out = self.run_gates()
        self.assertEqual(code, 1, out)
        self.assertIn("the baseline entry names no function", out)

    def test_f05_a_constant_s_value_changed_or_a_math_entry_removed_is_a_loosening(self) -> None:
        self.commit_base()
        self.write("src/toy/stats.py", textwrap.dedent(CLEAN["src/toy/stats.py"]).replace("ALPHA = 0.05", "ALPHA = 0.1"))
        self.write("tools/gates_register.toml", REGISTER.replace("value = 0.05", "value = 0.1"))
        code, out = self.run_gates("--check-against", "HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("[[constants]] ALPHA value 0.05 -> 0.1", out)
        self.write("tools/gates_register.toml", REGISTER.replace("[[math]]\nname = \"cohens_d\"\nhome = \"toy.stats\"\n"
                                                                 "what = \"Cohen's d with the pooled SD\"\n", ""))
        self.write("src/toy/stats.py", textwrap.dedent(CLEAN["src/toy/stats.py"]))
        code, out = self.run_gates("--check-against", "HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("[[math]] removed: toy.stats.cohens_d", out)

    def test_f07_a_math_entry_needs_a_function_not_a_value(self) -> None:
        self.write("src/toy/stats.py", textwrap.dedent(CLEAN["src/toy/stats.py"]).replace(
            "def cohens_d(a, b):", "cohens_d = None\n\n\ndef _d(a, b):"))
        self.assertIn("G3 register: toy.stats defines no cohens_d", self.findings()[1])
        self.write("src/toy/stats.py", textwrap.dedent(CLEAN["src/toy/stats.py"]).replace(
            "def cohens_d(a, b):", "def _d(a, b):") + "\n\ncohens_d = _d\n")
        self.assertEqual(self.findings()[1], [])

    def test_f09_a_positional_ddof_is_a_primitive(self) -> None:
        self.append("src/toy/flow.py", "\nimport numpy as np\n\n\ndef spread(x):\n    return np.std(x, None, None, None, 1)\n")
        self.assertEqual(self.keys("G4"), ["G4 src/toy/flow.py::spread calls std with ddof"])

    def test_f10_a_generator_is_known_by_what_made_it_not_only_by_its_name(self) -> None:
        self.append("src/toy/flow.py", "\nimport numpy as np\n\n\ndef draw(x):\n    g = np.random.default_rng(0)\n"
                                       "    return g.permutation(x)\n\n\ndef pick(menu):\n    return menu.choice('a')\n")
        self.assertEqual(self.keys("G4"), ["G4 src/toy/flow.py::draw calls permutation draw"])

    def test_f12_a_hash_collision_is_not_a_clone(self) -> None:
        units = [scan.Unit("a.py", " + ".join(f"a{i}" for i in range(60)) + "\n", "toy.a"),
                 scan.Unit("b.py", " + ".join(f"b{i}" for i in range(60)) + "\n", "toy.b")]
        scan.hash = lambda value: 1  # every window collides; ``scan`` reads ``hash`` before the builtin
        try:
            self.assertEqual(scan.token_clones(units), [])
        finally:
            del scan.hash
        same = [scan.Unit(name, units[0].text, f"toy.{name[0]}") for name in ("a.py", "b.py")]
        self.assertEqual(len(scan.token_clones(same)), 1)

    def test_f26_a_command_s_own_refusal_is_refused_but_exits_and_re_raises_pass(self) -> None:
        self.append("src/toy/cli.py", textwrap.dedent("""
            def main(argv=None):
                try:
                    return run(argv[1])
                except ValueError as error:
                    raise SystemExit(str(error)) from error
                except KeyError:
                    raise
            """))
        self.assertEqual(self.keys("G9"), [])
        self.append("src/toy/cli.py", textwrap.dedent("""
            def main(argv=None):
                if not argv:
                    raise ValueError("E_NO_ARGUMENTS")
                return run(argv[1])
            """))
        self.assertEqual(self.keys("G9"), ["G9 src/toy/cli.py::main own refusal (raise)"])

    def test_f24_a_notebook_cell_imports_orchestration_not_the_core(self) -> None:
        # Owner decision of 6 December 2026: S5's cell calls one orchestration function (G8's rule).
        self.write("notebooks/demo.ipynb", notebook("# @title Run\nfrom toy.stats import mean\n"
                                                    "import toy.sub.inner\nfrom toy.flow import run\n"))
        self.assertEqual(self.keys("G9"), ["G9 notebooks/demo.ipynb::#Run imports the core module toy.stats",
                                           "G9 notebooks/demo.ipynb::#Run imports the core module toy.sub.inner"])

    def test_f30_helpers_are_followed_to_any_depth_in_the_test_file(self) -> None:
        self.write("tests/test_routes.py", textwrap.dedent("""\
            from toy import run
            from toy.cli import main


            def _inner(path):
                return main(["toy", path]), run(path)


            def _outer(path):
                return _inner(path)


            def test_cli_equals_python():
                assert _outer("notebooks/demo.ipynb")
                assert "E_EMPTY"
            """))
        self.assertEqual(self.keys("G10"), [])


class EntryGates(Toy):
    """G11-G14 (ADR 0014 amendment S10, accepted 6 December 2026)."""

    def entry(self) -> list[str]:
        return [f.key for f in gates.entry_findings(gates.load(self.root))]

    def settings(self, settings: dict) -> None:
        self.write("src/toy/entry_settings.json", json.dumps(settings))

    def test_g11_a_default_must_be_a_closed_list_row_with_its_citation(self) -> None:
        self.settings({
            "run.keep_border_objects": {"type": "boolean", "default": False, "spec": "ADR 0007 R1"},
            "run.fov_subset": {"type": "fov_subset", "default": "all", "spec": "ADR 0002 AR12"},
            "run.threshold": {"type": "number", "default": 0.5, "spec": "lab practice"},
            "run.execution_route": {"type": "string", "default": "patch_window", "spec": "ADR 0004"},
            "run.device": {"type": "string", "default": "cpu", "spec": "ADR 0002 AR9"},
            "run.scoring_unit": {"type": "string", "default": "repeat_group"},
            "run.mode": {"type": "string", "allowed": ["a", "b"]},
        })
        self.assertEqual([k for k in self.entry() if k.startswith("G11")], [
            "G11 src/toy/entry_settings.json::run.device default",
            "G11 src/toy/entry_settings.json::run.execution_route default",
            "G11 src/toy/entry_settings.json::run.scoring_unit default",
            "G11 src/toy/entry_settings.json::run.threshold default"])

    def test_g11_a_boolean_default_is_not_the_number_zero(self) -> None:
        self.settings({"run.keep_border_objects": {"type": "boolean", "default": 0, "spec": "ADR 0007 R1"}})
        self.assertEqual([k for k in self.entry() if k.startswith("G11")],
                         ["G11 src/toy/entry_settings.json::run.keep_border_objects default"])

    def test_g11_the_device_has_a_default_in_fiberfeatures_only(self) -> None:
        """Owner decision of 15 December 2026 (ADR 0002, default device cuda)."""
        good = {"type": "string", "default": "cuda", "spec": "ADR 0002 AR9"}

        def refused(file: str, field: dict) -> bool:
            return bool(entry_gates.default_findings({file: {"run.device": field}}))

        ours = "src/fiberfeatures/entry_settings.json"
        self.assertFalse(refused(ours, good))
        self.assertTrue(refused("src/toy/entry_settings.json", good))
        self.assertTrue(refused("src/fiberfeatures_tools/entry_settings.json", good))
        self.assertTrue(refused("src/fiberfeatures/toy/entry_settings.json", good))
        self.assertTrue(refused("src/morphoembed/entry_settings.json", good))
        self.assertTrue(refused(ours, {**good, "default": "cpu"}))
        self.assertTrue(refused(ours, {**good, "type": "boolean"}))
        self.assertTrue(refused(ours, {**good, "spec": ""}))

    def test_g12_a_shared_key_keeps_its_type_and_the_device_is_identity(self) -> None:
        self.settings({"common.device": {"type": "string", "affects_values": False},
                       "common.keep_border_objects": {"type": "string"},
                       "run.workers": {"type": "integer", "affects_values": False}})
        self.assertEqual([k for k in self.entry() if k.startswith("G12")], [
            "G12 src/toy/entry_settings.json::common.device affects_values",
            "G12 src/toy/entry_settings.json::common.keep_border_objects type"])
        self.settings({"common.device": {"type": "string"}, "common.keep_border_objects": {"type": "boolean"}})
        self.assertEqual([k for k in self.entry() if k.startswith("G12")], [])

    def test_g12_a_shared_key_goes_in_common(self) -> None:
        # ADR 0013, accepted 6 December 2026: shared keys in [common].
        self.settings({"objects.keep_border_objects": {"type": "boolean"}, "run.device": {"type": "string"}})
        self.assertEqual([k for k in self.entry() if k.startswith("G12")], [
            "G12 src/toy/entry_settings.json::objects.keep_border_objects section",
            "G12 src/toy/entry_settings.json::run.device section"])

    def test_g12_channel_ids_are_a_required_list_with_no_default(self) -> None:
        # Owner decision of 6 December 2026: list[string], required always, never defaulted, identity.
        self.settings({"common.channel_ids": {"type": "string", "default": ["c1"], "affects_values": False}})
        self.assertEqual([k for k in self.entry() if k.startswith("G12")], [
            "G12 src/toy/entry_settings.json::common.channel_ids affects_values",
            "G12 src/toy/entry_settings.json::common.channel_ids default",
            "G12 src/toy/entry_settings.json::common.channel_ids required",
            "G12 src/toy/entry_settings.json::common.channel_ids type"])
        self.settings({"common.channel_ids": {"type": "list[string]", "required": "always",
                                              "allowed": {"from_folder": "channel_ids"}}})
        self.assertEqual([k for k in self.entry() if k.startswith("G12")], [])

    def test_g13_codes_must_be_in_the_catalogue_and_a_superseded_one_is_named(self) -> None:
        self.append("src/toy/flow.py", textwrap.dedent('''
            CODES = ("ENTRY_SETTING_INVALID", "ENTRY_CHOICE_MISSING", "ENTRY_MADE_UP", "ENTRY_MADE_UP")


            def explain():
                """Refuse with ENTRY_OTHER_THING, as a docstring may say."""
                return "the code is ENTRY_SETTING_MISSING"
            '''))
        self.write("tools/gates_register.toml", REGISTER.replace('code = "E_EMPTY"', 'code = "RUN_FOLDER_GONE"'))
        found = {f.key: f.size for f in gates.entry_findings(gates.load(self.root)) if f.gate == "G13"}
        self.assertEqual(found, {
            "G13 src/toy/flow.py::<codes> superseded code ENTRY_CHOICE_MISSING (now ENTRY_SETTING_MISSING)": 1,
            "G13 src/toy/flow.py::<codes> unknown code ENTRY_MADE_UP": 2,
            "G13 tools/gates_register.toml::<refusals> unknown code RUN_FOLDER_GONE": 1})

    def test_g13_a_module_s_own_name_in_all_is_not_a_code(self) -> None:
        self.append("src/toy/flow.py", '\nENTRY_SETTINGS_PATH = "x.json"\n__all__ = ["ENTRY_SETTINGS_PATH", "run"]\n')
        self.assertEqual([k for k in self.entry() if k.startswith("G13")], [])

    def test_g13_an_imported_name_in_all_is_not_a_code(self) -> None:
        # preprocessing re-exports ENTRY_CODES and RUN_FOLDER_CODES from its root.
        self.append("src/toy/flow.py", '\nfrom toy.stats import ENTRY_CODES as RUN_FOLDER_CODES\nimport toy.stats as ENTRY_X\n'
                                       '__all__ = ["RUN_FOLDER_CODES", "ENTRY_X"]\n')
        self.assertEqual([k for k in self.entry() if k.startswith("G13")], [])

    def test_g14_a_route_test_must_compare_through_the_shared_helpers(self) -> None:
        self.assertEqual([k for k in self.entry() if k.startswith("G14")], [])  # the toy compares
        self.write("tests/test_routes.py", "from toy import run\nfrom toy.cli import main\n\n\n"
                                           "def test_cli_equals_python():\n    assert main(['toy', 'x']) == run('x')\n")
        self.assertEqual([k for k in self.entry() if k.startswith("G14")], [
            "G14 tools/gates_register.toml::<routes> route cli not compared",
            "G14 tools/gates_register.toml::<routes> route notebook not compared"])
        self.write("tests/test_routes.py", textwrap.dedent("""\
            from equivalence import Volatile, read_output, route_differences
            from toy import run
            from toy.cli import main


            def test_cli_equals_python(tmp_path):
                volatile = Volatile(files=["*.log"])
                outputs = {name: (route(str(tmp_path)), read_output(tmp_path, volatile)) for name, route in
                           {"python": run, "cli": main}.items()}
                route_differences(outputs)  # discarded: compares nothing
                assert "E_EMPTY"
            """))
        self.assertEqual([k for k in self.entry() if k.startswith("G14")], [
            "G14 tools/gates_register.toml::<routes> route cli excludes *.log",
            "G14 tools/gates_register.toml::<routes> route cli not compared",
            "G14 tools/gates_register.toml::<routes> route notebook excludes *.log",
            "G14 tools/gates_register.toml::<routes> route notebook not compared"])
        self.write("tests/test_routes.py", self.root.joinpath("tests/test_routes.py").read_text().replace(
            "    route_differences(outputs)  # discarded: compares nothing", "    assert not route_differences(outputs)"))
        self.write("tools/gates_register.toml", REGISTER + '\n[[excluded_outputs]]\npattern = "*.log"\n'
                                                          'why = "the log holds timings"\n')
        self.assertEqual([k for k in self.entry() if k.startswith("G14")], [])

    def test_entry_gates_are_enforced_and_baselined(self) -> None:
        self.settings({"run.threshold": {"type": "number", "default": 0.5, "spec": "lab practice"}})
        code, out = self.run_gates()
        self.assertEqual(code, 1, out)
        self.assertIn("src/toy/entry_settings.json: run.threshold: threshold is not in", out)
        self.assertEqual(self.run_gates("--write-baseline", "--reason", "debt before S10")[0], 0)
        self.assertEqual(self.run_gates()[0], 0)



class CrossBrickGate(Toy):
    """G15 (ADR 0018): no private name of another brick."""

    def g15(self) -> list[str]:
        return self.keys("G15")

    def test_a_private_import_in_the_package_is_refused(self) -> None:
        self.append("src/toy/flow.py", "\n\ndef cut(x):\n    from cellpatcher.patch_sets import _config\n    return _config(x)\n")
        self.assertEqual(self.g15(), ["G15 src/toy/flow.py::cut cellpatcher.patch_sets._config"])
        self.assertEqual(self.run_gates()[0], 1)

    def test_every_form_of_use_is_refused(self) -> None:
        for code, path in {
            "import cellpatcher._core\n": "cellpatcher._core",
            "import cellpatcher as cp\ncp.patch_sets._config()\n": "cellpatcher.patch_sets._config",
            "from cellpatcher import patch_sets\npatch_sets._config = None\n": "cellpatcher.patch_sets._config",
            "from cellpatcher import Patch\nPatch._cache.clear()\n": "cellpatcher.Patch._cache",
            "import cellpatcher\ngetattr(cellpatcher, '_config')\n": "cellpatcher._config",
            "import importlib\nimportlib.import_module('cellpatcher._core')\n": "cellpatcher._core",
        }.items():
            with self.subTest(code):
                self.write("tests/helper.py", code)  # not a test file: G15 reads every Python file of the brick
                self.assertEqual(self.g15(), [f"G15 tests/helper.py::<module> {path}"])

    def test_public_names_and_the_brick_s_own_private_names_pass(self) -> None:
        self.write("tests/helper.py", """\
            import importlib
            import cellpatcher
            import numpy._core
            from cellpatcher import __version__, patch_sets
            from toy import _helpers
            importlib.import_module("toy._helpers")
            importlib.import_module("numpy._core")
            patch_sets.cut(_helpers._x)

            def f(patch_sets):
                return patch_sets._mine
            """)
        self.assertEqual(self.g15(), [])

    def test_the_uses_of_one_function_are_one_finding_with_their_count(self) -> None:
        self.write("tests/helper.py", "import cellpatcher as cp\n\ndef f():\n    cp._a()\n    cp._a()\n")
        sizes = {f.key: f.size for f in self.findings()[0] if f.gate == "G15"}
        self.assertEqual(sizes, {"G15 tests/helper.py::f cellpatcher._a": 2})

    def test_a_notebook_cell_is_named_by_its_title(self) -> None:
        self.write("notebooks/demo.ipynb", notebook("# @title Load\nfrom cellpatcher import _config\n"))
        self.assertEqual(self.g15(), ["G15 notebooks/demo.ipynb::#Load cellpatcher._config"])

    def test_an_entry_point_that_hands_out_a_private_name_is_refused(self) -> None:
        for target, expected in {"toy.flow:_hook": 1, "toy.flow:run": 0}.items():
            for group, factor in {"morphofeature.providers": 1, "other.plugins": 0}.items():
                with self.subTest(target=target, group=group):
                    self.write("pyproject.toml", PYPROJECT + f'\n[project.entry-points."{group}"]\na = "{target}"\n')
                    self.assertEqual(len(self.g15()), expected * factor)

    def test_the_vendored_gates_and_excluded_fixtures_are_not_read(self) -> None:
        self.write("tools/gates/x.py", "from cellpatcher import _config\n")
        self.write("tests/data/x.py", "from cellpatcher import _config\n")
        self.write("tools/gates_register.toml", REGISTER.replace('package = "toy"\n',
                                                                 'package = "toy"\nexclude = ["tests/data/*"]\n'))
        self.assertEqual(self.g15(), [])

    def test_a_file_that_does_not_parse_fails(self) -> None:
        self.write("tests/helper.py", "def broken(:\n")
        self.assertTrue(any("tests/helper.py does not parse" in p for p in self.findings()[1]))

    def test_a_baselined_use_passes_and_a_second_one_does_not(self) -> None:
        self.write("tests/helper.py", "from cellpatcher import _config\n")
        self.run_gates("--write-baseline", "--reason", "ADR 0018")
        self.assertEqual(self.run_gates()[0], 0)
        self.append("tests/helper.py", "from cellpatcher import _other\n")
        self.assertEqual(self.run_gates()[0], 1)

    def test_the_spec_tool_reads_uses_with_the_gate_s_functions(self) -> None:
        import public_imports
        self.assertIs(public_imports.uses_in_tree, cross_brick.uses_in_tree)


class Issue105LiteralTypes(Toy):
    """Spec issue 105: G6 compares a literal's type as well as its value; a widget's ``step`` is not scanned."""

    def setUp(self) -> None:
        super().setUp()
        self.write("tools/gates_register.toml", REGISTER.replace(
            "[primitives]\n", '[[constants]]\nname = "HIGH"\nhome = "toy.stats"\nvalue = 2.0\n\n'
                              '[[constants]]\nname = "MIN_REPEATS"\nhome = "toy.stats"\nvalue = 3\n\n[primitives]\n'))
        self.append("src/toy/stats.py", "\nHIGH = 2.0\nMIN_REPEATS = 3\n")

    def test_an_int_literal_does_not_match_a_float_constant(self) -> None:
        self.append("src/toy/reader.py", "\n\ndef groups(x):\n    return len(x) < 2 or x.count(2) == 2\n")
        self.assertEqual(self.keys("G6"), [])

    def test_a_float_literal_still_matches_a_float_constant_as_default_keyword_and_operand(self) -> None:
        self.append("src/toy/reader.py", "\n\ndef high(x, threshold=2.0):\n    return x > 2.0\n\n\n"
                                         "def call(f, x):\n    return f(x, threshold=2.0), f(x, high=-2.0)\n")
        self.assertEqual(self.keys("G6"), ["G6 src/toy/reader.py::call literal HIGH",
                                           "G6 src/toy/reader.py::high literal HIGH"])
        self.assertEqual({f.key: f.size for f in self.findings()[0] if f.gate == "G6"},
                         {"G6 src/toy/reader.py::call literal HIGH": 1, "G6 src/toy/reader.py::high literal HIGH": 2})

    def test_an_int_constant_matches_an_int_literal_and_not_a_float_one(self) -> None:
        self.append("src/toy/reader.py", "\n\ndef enough(x):\n    return len(x) >= 3\n\n\n"
                                         "def ratio(x):\n    return x > 3.0\n")
        self.assertEqual(self.keys("G6"), ["G6 src/toy/reader.py::enough literal MIN_REPEATS"])

    def test_a_widget_step_is_not_scanned_but_its_value_min_and_max_are(self) -> None:
        self.append("src/toy/flow.py", "\n\ndef slider(widgets):\n    return widgets.FloatSlider(step=0.05)\n")
        self.assertEqual(self.keys("G6"), [])
        self.append("src/toy/reader.py", "\n\ndef other(widgets):\n    return widgets.FloatSlider(max=0.05)\n")
        self.assertEqual(self.keys("G6"), ["G6 src/toy/reader.py::other literal ALPHA"])

    def test_the_register_states_the_type_its_home_assigns(self) -> None:
        self.write("tools/gates_register.toml", gates.Path(self.root / "tools/gates_register.toml").read_text()
                   .replace("value = 2.0", "value = 2"))
        self.assertIn("G3 register: toy.stats does not assign HIGH = 2 (it assigns 2.0: an int and a float are "
                      "different values)", self.findings()[1])

    def test_literal_numbers_keep_their_type(self) -> None:
        import ast
        number = lambda text: scan.literal_number(ast.parse(text, mode="eval").body)  # noqa: E731
        self.assertEqual([number("2"), number("-2.0"), number("True"), number("'2'")], [2, -2.0, None, None])
        self.assertIs(type(number("2")), int)
        self.assertTrue(scan.same_number(2.0, 2.0))
        self.assertFalse(scan.same_number(2, 2.0))
        self.assertFalse(scan.same_number(2.0, 2))
        self.assertEqual(scan.literal_value(ast.parse("2", mode="eval").body), 2.0)  # the float form is kept


class Issue109GateRepairs(Toy):
    """Spec issue 109: G14 refuses an assertion that requires differences, G10 binds a row's evidence to
    its own route, and G1 counts a gate test only when the report shows it ran and passed."""

    ROUTE_TEST = textwrap.dedent("""\
        import pytest
        from equivalence import assert_routes_identical, route_differences

        from toy import run
        from toy.cli import main


        def test_cli_equals_python():
            outputs = {{"cli": main(["toy", "notebooks/demo.ipynb"]), "python": run("x")}}
            {}
            for route in (lambda: run(""), lambda: main(["toy", ""])):
                with pytest.raises(ValueError, match="E_EMPTY"):
                    route()
        """)

    def compared(self, statement: str) -> bool:
        """Return whether G14 counts the toy's route test when its comparison is ``statement``."""
        self.write("tests/test_routes.py", self.ROUTE_TEST.format(statement))
        keys = [finding.key for finding in gates.entry_findings(gates.load(self.root)) if finding.gate == "G14"]
        return "G14 tools/gates_register.toml::<routes> route cli not compared" not in keys

    # --- G14 --------------------------------------------------------------------------------

    def test_g14_an_assertion_that_requires_differences_is_not_a_comparison(self) -> None:
        for statement in ("assert route_differences(outputs)",
                          "assert route_differences(outputs) != []",
                          "assert len(route_differences(outputs)) > 0",
                          "assert len(route_differences(outputs)) == 1",
                          "assert not not route_differences(outputs)",
                          "assert route_differences(outputs) == ['a vs b: differ']"):
            with self.subTest(statement):
                self.assertFalse(self.compared(statement))

    def test_g14_an_unrelated_assertion_on_the_differences_is_not_a_comparison(self) -> None:
        for statement in ("assert route_differences(outputs) is not None",
                          "assert isinstance(route_differences(outputs), list)",
                          "assert route_differences(outputs) or True",
                          "assert not route_differences(outputs) or True",
                          "assert [] == [] or route_differences(outputs) == []"):
            with self.subTest(statement):
                self.assertFalse(self.compared(statement))

    def test_g14_an_inverted_shared_assertion_is_not_a_comparison(self) -> None:
        for statement in ("with pytest.raises(AssertionError):\n    assert_routes_identical(outputs)",
                          "with pytest.raises(AssertionError, match='differ'):\n    assert_routes_identical(outputs)",
                          "pytest.raises(AssertionError, assert_routes_identical, outputs)",
                          "assert assert_routes_identical(outputs)",
                          "assert not assert_routes_identical"):
            with self.subTest(statement):
                self.assertFalse(self.compared(statement.replace("\n", "\n    ")))

    def test_g14_an_assertion_of_no_difference_is_a_comparison(self) -> None:
        for statement in ("assert_routes_identical(outputs)",
                          "assert not route_differences(outputs)",
                          "assert not route_differences(outputs), 'the routes differ'",
                          "assert route_differences(outputs) == []",
                          "assert [] == route_differences(outputs)",
                          "assert len(route_differences(outputs)) == 0"):
            with self.subTest(statement):
                self.assertTrue(self.compared(statement))

    # --- G10 --------------------------------------------------------------------------------

    def test_g10_a_python_only_test_does_not_run_the_cli_or_the_notebook_row(self) -> None:
        self.write("tests/test_routes.py", textwrap.dedent("""\
            import pytest
            from equivalence import assert_routes_identical

            from toy import run


            def test_cli_equals_python():
                assert_routes_identical({"python": run("x"), "again": run("x")})
                with pytest.raises(ValueError, match="E_EMPTY"):
                    run("")
            """))
        self.assertEqual(self.keys("G10"), [
            "G10 tools/gates_register.toml::<refusals> refusal E_EMPTY empty table",
            "G10 tools/gates_register.toml::<routes> route cli untested",
            "G10 tools/gates_register.toml::<routes> route notebook untested"])

    def test_g10_a_cli_test_runs_the_cli_row_not_the_notebook_row(self) -> None:
        self.write("tests/test_routes.py", textwrap.dedent(CLEAN["tests/test_routes.py"]).replace(
            "notebooks/demo.ipynb", "x.txt"))
        self.assertEqual(self.keys("G10"), ["G10 tools/gates_register.toml::<routes> route notebook untested"])

    def test_g10_an_entry_point_row_is_run_and_refused_through_its_own_target(self) -> None:
        self.write("pyproject.toml", PYPROJECT + '\n[project.entry-points."toy.providers"]\ntoy = "toy.flow:provide"\n')
        self.append("src/toy/flow.py", "\n\ndef provide(path):\n    return run(path)\n")
        register = REGISTER.replace(
            "[[refusals]]", '[[routes]]\nname = "provider"\nships = "entry-point:toy.providers:toy"\n'
                            'tests = ["tests/test_provider.py::test_the_provider"]\n\n[[refusals]]').replace(
            'applies_to = ["python", "cli"]\ntests = ["tests/test_routes.py::test_cli_equals_python"]',
            'applies_to = ["python", "cli", "provider"]\n'
            'tests = ["tests/test_routes.py::test_cli_equals_python", "tests/test_provider.py::test_the_provider"]')
        self.write("tools/gates_register.toml", register)
        python_only = "import pytest\nfrom toy import run\n\n\ndef test_the_provider():\n    assert run('x')\n" \
                      "    with pytest.raises(ValueError, match='E_EMPTY'):\n        run('')\n"
        self.write("tests/test_provider.py", python_only)
        self.assertEqual([(f.key, f.size) for f in self.findings()[0] if f.gate == "G10"], [
            ("G10 tools/gates_register.toml::<refusals> refusal E_EMPTY empty table", 1),
            ("G10 tools/gates_register.toml::<routes> route provider untested", 1)])
        self.write("tests/test_provider.py", python_only.replace("from toy import run", "from toy.flow import provide")
                   .replace("run(", "provide("))
        self.assertEqual(self.keys("G10"), [])

    def test_g10_a_legitimate_multi_route_test_and_a_notebook_fixture_still_run_their_rows(self) -> None:
        self.assertEqual(self.keys("G10"), [])  # the toy's test runs the CLI, the API and names the notebook
        self.write("tests/test_routes.py", textwrap.dedent("""\
            import pytest
            from equivalence import assert_routes_identical

            from toy import run
            from toy.cli import main


            @pytest.fixture
            def book():
                return "notebooks/demo.ipynb"


            def test_cli_equals_python(book):
                assert_routes_identical({"cli": main(["toy", book]), "python": run(book)})
                for route in (lambda: run(""), lambda: main(["toy", ""])):
                    with pytest.raises(ValueError, match="E_EMPTY"):
                        route()
            """))
        self.assertEqual(self.keys("G10"), [])

    # --- G1 ---------------------------------------------------------------------------------

    def report(self, suite: str, case: str = "", name: str = "test_cli_equals_python") -> tuple[int, str]:
        """Run the gates with a one-test JUnit report; return the exit code and output."""
        path = self.root / "report.xml"
        path.write_text(f'<testsuites><testsuite {suite}><testcase classname="tests.test_routes" '
                        f'name="{name}">{case}</testcase></testsuite></testsuites>')
        return self.run_gates("--test-report", str(path))

    def test_g1_a_test_listed_by_a_run_that_ran_nothing_does_not_pass(self) -> None:
        # ``pytest --setup-only`` or ``--setup-plan`` lists every test without an outcome and counts no pass
        code, out = self.report('name="pytest" errors="0" failures="0" skipped="0" tests="0"')
        self.assertEqual(code, 1, out)
        self.assertIn("test_cli_equals_python did not run", out)
        code, out = self.report('name="pytest" errors="1" failures="0" skipped="0" tests="1"')
        self.assertEqual(code, 1, out)
        code, out = self.report('name="pytest" errors="0" failures="0" skipped="0" tests="1"')
        self.assertEqual(code, 0, out)

    def test_g1_an_xfailed_a_skipped_a_failed_or_a_deselected_test_does_not_pass(self) -> None:
        for case, outcome in (('<skipped type="pytest.xfail" message=""/>', "xfailed"),
                              ('<skipped type="pytest.skip" message="no data"/>', "skipped"),
                              ('<failure message="[XPASS(strict)] "/>', "failure"),
                              ('<error message="failed on teardown"/>', "error")):
            with self.subTest(case):
                code, out = self.report('errors="0" failures="0" skipped="1" tests="1"', case)
                self.assertEqual(code, 1, out)
                self.assertIn(f"test_cli_equals_python {outcome}", out)
        code, out = self.report('errors="0" failures="0" skipped="0" tests="1"', name="test_other")  # deselected
        self.assertEqual(code, 1, out)
        self.assertIn("test_cli_equals_python did not run", out)


class Issue109Review(Toy):
    """Spec issue 109, review of PR 110: the bypasses G14 still counted, the forms it refused, G10's
    subprocess routes and G1's suites without counts."""

    HEAD = textwrap.dedent("""\
        import contextlib
        import subprocess
        import sys

        import pytest
        from equivalence import assert_routes_identical, route_differences
        from pytest import raises as R

        from toy import run
        from toy.cli import main

        ERR = (AssertionError,)


        def _check(o):
            assert_routes_identical(o)


        """)
    REFUSE = textwrap.indent(textwrap.dedent("""\
            for route in (lambda: run(""), lambda: main(["toy", ""])):
                with pytest.raises(ValueError, match="E_EMPTY"):
                    route()
        """), "    ")  # inside the test (review of 7255342)

    def g14(self, body: str, extra: str = "") -> bool:
        """Return whether G14 counts the toy's route test whose comparison is ``body`` (test-level code)."""
        test = ("def test_cli_equals_python():\n"
                '    outputs = {"cli": main(["toy", "notebooks/demo.ipynb"]), "python": run("x")}\n'
                + textwrap.indent(textwrap.dedent(body).strip("\n"), "    ") + "\n" + self.REFUSE)
        self.write("tests/test_routes.py", self.HEAD + extra + test)
        keys = [finding.key for finding in gates.entry_findings(gates.load(self.root)) if finding.gate == "G14"]
        return "G14 tools/gates_register.toml::<routes> route cli not compared" not in keys

    # --- G14: bypasses -------------------------------------------------------------------------

    def test_g14_an_expected_failure_however_written_is_not_a_comparison(self) -> None:
        for body in ("with pytest.raises(expected_exception=AssertionError):\n    assert_routes_identical(outputs)",
                     "with R(AssertionError):\n    assert_routes_identical(outputs)",
                     "with contextlib.suppress(*[AssertionError]):\n    assert_routes_identical(outputs)",
                     "with contextlib.suppress(*ERR):\n    assert_routes_identical(outputs)",
                     "try:\n    assert_routes_identical(outputs)\nexcept ERR:\n    pass",
                     "LOCAL = (ValueError, AssertionError)\ntry:\n    assert_routes_identical(outputs)\nexcept LOCAL:\n    pass",
                     "for _ in [0]:\n    try:\n        assert_routes_identical(outputs)\n    finally:\n        break",
                     "pytest.raises(AssertionError, _check, outputs)",
                     "with pytest.raises(AssertionError):\n    _check(outputs)",
                     "with pytest.raises(AssertionError):\n    assert not route_differences(outputs)"):
            with self.subTest(body):
                self.assertFalse(self.g14(body))
        self.assertFalse(self.g14("", extra="def _swallow(o):\n    try:\n        assert_routes_identical(o)\n"
                                            "    finally:\n        return\n\n\n") or self.g14("_swallow(outputs)", extra=(
                                      "def _swallow(o):\n    try:\n        assert_routes_identical(o)\n"
                                      "    finally:\n        return\n\n\n")))

    def test_g14_code_that_never_runs_is_not_a_comparison(self) -> None:
        for body in ("if False:\n    assert_routes_identical(outputs)",
                     "if 0:\n    assert not route_differences(outputs)",
                     "if True:\n    pass\nelse:\n    assert_routes_identical(outputs)",
                     "while False:\n    assert_routes_identical(outputs)",
                     "check = lambda: assert_routes_identical(outputs)",
                     "def check():\n    assert_routes_identical(outputs)",
                     "d = route_differences(outputs)\nd = []\nassert not d"):
            with self.subTest(body):
                self.assertFalse(self.g14(body))

    # --- G14: legitimate forms -----------------------------------------------------------------

    def test_g14_a_named_result_unittest_assertions_and_called_helpers_compare(self) -> None:
        for body in ("d = route_differences(outputs)\nassert not d",
                     "d = route_differences(outputs)\nassert d == []",
                     "differences = route_differences(outputs)\nassert len(differences) == 0, differences",
                     "_check(outputs)",
                     "def check():\n    assert_routes_identical(outputs)\ncheck()",
                     "with pytest.raises(ValueError):\n    run('')\nassert_routes_identical(outputs)",
                     "if True:\n    assert_routes_identical(outputs)"):
            with self.subTest(body):
                self.assertTrue(self.g14(body))
        self.write("tests/test_routes.py", self.HEAD + textwrap.dedent("""\
            import unittest


            class TestRoutes(unittest.TestCase):
                def test_cli_equals_python(self):
                    outputs = {"cli": main(["toy", "notebooks/demo.ipynb"]), "python": run("x")}
                    self.assertFalse(route_differences(outputs))
                    self.assertEqual(route_differences(outputs), [])
                    for route in (lambda: run(""), lambda: main(["toy", ""])):
                        with pytest.raises(ValueError, match="E_EMPTY"):
                            route()
            """))
        self.write("tools/gates_register.toml", REGISTER.replace("tests/test_routes.py::test_cli_equals_python",
                                                                 "tests/test_routes.py::TestRoutes::test_cli_equals_python"))
        self.assertEqual([k for k in gates.entry_findings(gates.load(self.root)) if k.gate == "G14"], [])
        self.write("tests/test_routes.py", self.root.joinpath("tests/test_routes.py").read_text().replace(
            "self.assertFalse(route_differences(outputs))\n", "self.assertTrue(route_differences(outputs))\n").replace(
            "self.assertEqual(route_differences(outputs), [])", "self.assertNotEqual(route_differences(outputs), [])"))
        self.assertEqual(len([k for k in gates.entry_findings(gates.load(self.root)) if k.gate == "G14"]), 2)

    # --- review of 7255342 ----------------------------------------------------------------------

    def test_g14_code_after_a_terminal_statement_is_not_a_comparison(self) -> None:
        for body in ("return\nassert_routes_identical(outputs)",
                     "raise SystemExit(0)\nassert_routes_identical(outputs)",
                     "pytest.skip('x')\nassert_routes_identical(outputs)",
                     "pytest.xfail('x')\nassert not route_differences(outputs)",
                     "pytest.fail('x')\nassert_routes_identical(outputs)",
                     "pytest.exit('x')\nassert_routes_identical(outputs)",
                     "while True:\n    break\n    assert_routes_identical(outputs)",
                     "for _ in [0]:\n    continue\n    assert_routes_identical(outputs)",
                     "if outputs:\n    return\n    assert_routes_identical(outputs)"):
            with self.subTest(body):
                self.assertFalse(self.g14(body))
        for body in ("for _ in [0]:\n    assert_routes_identical(outputs)\n    break",
                     "if not outputs:\n    return\nassert_routes_identical(outputs)"):
            with self.subTest(body):
                self.assertTrue(self.g14(body))

    def test_g14_a_context_manager_held_in_a_name_is_read(self) -> None:
        self.assertFalse(self.g14("cm = pytest.raises(AssertionError)\nwith cm:\n    assert_routes_identical(outputs)"))
        self.assertFalse(self.g14("cm = R(AssertionError)\nwith cm as caught:\n    assert_routes_identical(outputs)"))
        self.assertTrue(self.g14("cm = contextlib.nullcontext()\nwith cm:\n    assert_routes_identical(outputs)"))

    def test_g14_a_function_counts_only_when_it_runs(self) -> None:
        generator = "def _gen(o):\n    yield\n    assert_routes_identical(o)\n\n\n"
        for body in ("def check():\n    assert_routes_identical(outputs)\ncheck",
                     "def check():\n    assert_routes_identical(outputs)\nunused = [check]",
                     "_ = _check", "hs = [_check]", "_gen(outputs)",
                     "def gen():\n    yield\n    assert_routes_identical(outputs)\ngen()"):
            with self.subTest(body):
                self.assertFalse(self.g14(body, extra=generator))
        for body in ("def check():\n    assert_routes_identical(outputs)\ncheck()",
                     "def check(o):\n    assert_routes_identical(o)\nlist(map(check, [outputs]))",
                     "_check(outputs)", "list(_gen(outputs))", "for _ in _gen(outputs):\n    pass"):
            with self.subTest(body):
                self.assertTrue(self.g14(body, extra=generator))

    def test_g14_a_condition_that_folds_to_a_constant_is_read(self) -> None:
        for body in ("if not True:\n    assert_routes_identical(outputs)",
                     "if 1 == 2:\n    assert_routes_identical(outputs)",
                     "if False or 0:\n    assert_routes_identical(outputs)",
                     "while not 1:\n    assert_routes_identical(outputs)",
                     "if 'a' in ():\n    assert_routes_identical(outputs)"):
            with self.subTest(body):
                self.assertFalse(self.g14(body))
        for body in ("if not False:\n    assert_routes_identical(outputs)",
                     "if 1 == 1 and True:\n    assert_routes_identical(outputs)"):
            with self.subTest(body):
                self.assertTrue(self.g14(body))

    def test_g14_a_failure_raised_again_is_still_reported(self) -> None:
        for body in ("try:\n    assert_routes_identical(outputs)\nexcept AssertionError as e:\n"
                     "    raise RuntimeError('ctx') from e",
                     "try:\n    assert_routes_identical(outputs)\nexcept AssertionError:\n    raise",
                     "try:\n    assert_routes_identical(outputs)\nexcept AssertionError as e:\n"
                     "    pytest.fail(str(e))"):
            with self.subTest(body):
                self.assertTrue(self.g14(body))
        for body in ("try:\n    assert_routes_identical(outputs)\nexcept AssertionError:\n    if False:\n        raise",
                     "try:\n    assert_routes_identical(outputs)\nexcept AssertionError:\n    return\n    raise",
                     "try:\n    assert_routes_identical(outputs)\nexcept AssertionError:\n    pytest.skip('differ')",
                     "try:\n    assert_routes_identical(outputs)\nexcept AssertionError:\n    pass\n"
                     "except Exception:\n    raise"):
            with self.subTest(body):
                self.assertFalse(self.g14(body))

    def test_g14_an_annotated_named_result_counts_like_a_plain_one(self) -> None:
        self.assertTrue(self.g14("d: list = route_differences(outputs)\nassert not d"))
        self.assertFalse(self.g14("d: list = route_differences(outputs)\nd = []\nassert not d"))

    # --- G10: a CLI run in a subprocess --------------------------------------------------------

    def test_g10_a_subprocess_of_the_declared_script_or_module_runs_the_cli_row(self) -> None:
        def cli_untested(call: str) -> bool:
            self.write("tests/test_routes.py", self.HEAD + (
                "def test_cli_equals_python():\n"
                '    outputs = {"cli": ' + call + ', "python": run("notebooks/demo.ipynb")}\n'
                "    assert_routes_identical(outputs)\n" + self.REFUSE.replace('lambda: main(["toy", ""])',
                                                                            "lambda: " + call.replace("'x'", "''"))))
            return "G10 tools/gates_register.toml::<routes> route cli untested" in self.keys("G10")

        for call in ("subprocess.run(['toy', 'x'])", "subprocess.check_output(['toy', 'x'], text=True)",
                     "subprocess.run(args=['toy', 'x'])",
                     "subprocess.run([sys.executable, '-m', 'toy.cli', 'x'])"):
            with self.subTest(call):
                self.assertFalse(cli_untested(call))
                self.assertEqual(self.keys("G10"), [])  # the refusal too: the loop runs the subprocess with ''
        # the refusal on the CLI comes only from a test that starts the CLI and names the code
        self.write("tests/test_routes.py", self.HEAD + (
            "def test_cli_equals_python():\n"
            '    outputs = {"cli": subprocess.run(["toy", "x"]), "python": run("notebooks/demo.ipynb")}\n'
            "    assert_routes_identical(outputs)\n"
            '    with pytest.raises(ValueError, match="E_EMPTY"):\n        run("")\n'))
        self.write("tests/test_other.py", "import subprocess\n\n\ndef test_other():\n    subprocess.run(['toy', ''])\n")
        self.write("tools/gates_register.toml", REGISTER.replace(
            'applies_to = ["python", "cli"]\ntests = ["tests/test_routes.py::test_cli_equals_python"]',
            'applies_to = ["python", "cli"]\ntests = ["tests/test_other.py::test_other"]'))
        self.assertEqual([(f.key, f.size) for f in self.findings()[0] if f.gate == "G10"],
                         [("G10 tools/gates_register.toml::<refusals> refusal E_EMPTY empty table", 2)])
        for call in ("subprocess.run(['other', 'x'])", "subprocess.run([sys.executable, '-m', 'toy.flow', 'x'])",
                     "len(['toy', 'x'])", "subprocess.run('toy x', shell=True)"):
            with self.subTest(call):
                self.assertTrue(cli_untested(call))

    # --- G1: a suite must count what it ran ----------------------------------------------------

    def test_g1_a_suite_without_counts_proves_nothing(self) -> None:
        path = self.root / "report.xml"
        case = '<testcase classname="tests.test_routes" name="test_cli_equals_python"/>'
        for report in (f"<testsuite>{case}</testsuite>",
                       f'<testsuites><testsuite tests="1" failures="0" errors="0" skipped="0"><testcase classname="x" '
                       f'name="y"/></testsuite><testsuite>{case}</testsuite></testsuites>',
                       f'<testsuite tests="one">{case}</testsuite>', f"<testsuites>{case}</testsuites>"):
            with self.subTest(report):
                path.write_text(report)
                code, out = self.run_gates("--test-report", str(path))
                self.assertEqual(code, 1, out)
                self.assertIn("test_cli_equals_python did not run", out)
        path.write_text(f'<testsuites><testsuite tests="1" failures="0" errors="0" skipped="0">{case}</testsuite>'
                        f'</testsuites>')
        self.assertEqual(self.run_gates("--test-report", str(path))[0], 0)


class Issue112Residuals(Toy):
    """Spec issue 112, the low residuals the final review of PR 110 left in G14."""

    HEAD, REFUSE, g14 = Issue109Review.HEAD, Issue109Review.REFUSE, Issue109Review.g14

    def test_g14_a_lazy_hand_off_counts_only_when_the_wrapper_runs(self) -> None:
        extra = "import functools\n\n\n"
        for body in ("map(_check, [outputs])", "filter(_check, [outputs])", "functools.partial(_check, outputs)",
                     "p = functools.partial(_check, outputs)", "m = map(_check, [outputs])",
                     "def check(o):\n    assert_routes_identical(o)\nmap(check, [outputs])",
                     "[map(_check, [outputs])]"):
            with self.subTest(body):
                self.assertFalse(self.g14(body, extra=extra))
        for body in ("list(map(_check, [outputs]))", "functools.partial(_check, outputs)()",
                     "p = functools.partial(_check, outputs)\np()", "m = map(_check, [outputs])\nlist(m)",
                     "for _ in filter(_check, [outputs]):\n    pass", "print(*map(_check, [outputs]))",
                     "list(map(functools.partial(_check), [outputs]))"):
            with self.subTest(body):
                self.assertTrue(self.g14(body, extra=extra))

    def test_g14_next_runs_a_generator_to_its_first_yield_only(self) -> None:
        extra = ("def _late(o):\n    yield\n    assert_routes_identical(o)\n\n\n"
                 "def _early(o):\n    assert_routes_identical(o)\n    yield\n\n\n")
        for body in ("next(_late(outputs))",
                     "def gen():\n    yield\n    assert_routes_identical(outputs)\nnext(gen())",
                     "def gen():\n    if outputs:\n        yield\n        assert_routes_identical(outputs)\nnext(gen())"):
            with self.subTest(body):
                self.assertFalse(self.g14(body, extra=extra))
        for body in ("next(_early(outputs))", "list(_late(outputs))",
                     "def gen():\n    assert_routes_identical(outputs)\n    yield\nnext(gen())",
                     "next(_late(outputs))\nlist(_late(outputs))"):
            with self.subTest(body):
                self.assertTrue(self.g14(body, extra=extra))

    def test_g14_a_compound_statement_whose_every_path_ends_is_terminal(self) -> None:
        after = "\nassert_routes_identical(outputs)"
        for body in ("if True:\n    return", "if outputs:\n    return\nelse:\n    return",
                     "if outputs:\n    return\nelif run:\n    raise ValueError\nelse:\n    pytest.skip('x')",
                     "with contextlib.nullcontext():\n    return", "try:\n    return\nfinally:\n    pass",
                     "for _ in [0]:\n    return", "try:\n    run('x')\nfinally:\n    return",
                     "try:\n    return\nexcept ValueError:\n    raise", "while True:\n    pass",
                     "for _ in outputs:\n    pass\nelse:\n    return", "while 1:\n    if outputs:\n        return",
                     "if outputs:\n    with contextlib.nullcontext():\n        return\nelse:\n    return"):
            with self.subTest(body):
                self.assertFalse(self.g14(body + after))
        for body in ("if outputs:\n    return\nelse:\n    pass", "for _ in []:\n    return",
                     "for _ in outputs:\n    return", "for _ in [0]:\n    if outputs:\n        break\n    return",
                     "for _ in [0]:\n    continue", "while outputs:\n    return",
                     "while True:\n    if outputs:\n        break",
                     "while True:\n    for _ in [0]:\n        break\n    else:\n        break",
                     "try:\n    return\nexcept Exception:\n    pass",
                     "with pytest.raises(ValueError):\n    run('')\n    return",
                     "with contextlib.suppress(ValueError):\n    run('')\n    return",
                     "with contextlib.nullcontext():\n    raise ValueError"):
            with self.subTest(body):
                self.assertTrue(self.g14(body + after))

    def test_g14_a_context_bound_by_walrus_tuple_or_attribute_is_read(self) -> None:
        compare = "\n    assert_routes_identical(outputs)"
        for body in ("with (cm := pytest.raises(AssertionError)):",
                     "cm, other = pytest.raises(AssertionError), 1\nwith cm:",
                     "[cm] = [R(AssertionError)]\nwith cm:",
                     "a = b = pytest.raises(AssertionError)\nwith b:",
                     "(cm := pytest.raises(AssertionError))\nwith cm:",
                     "err, other = AssertionError, ValueError\nwith pytest.raises(err):"):
            with self.subTest(body):
                self.assertFalse(self.g14(body + compare))
        for body in ("with (cm := contextlib.nullcontext()):", "cm, other = contextlib.nullcontext(), 1\nwith cm:",
                     "other, cm = pytest.raises(AssertionError), contextlib.nullcontext()\nwith cm:"):
            with self.subTest(body):
                self.assertTrue(self.g14(body + compare))

    def test_g14_a_class_attribute_context_is_read(self) -> None:
        self.write("tools/gates_register.toml", REGISTER.replace("tests/test_routes.py::test_cli_equals_python",
                                                                 "tests/test_routes.py::TestRoutes::test_cli_equals_python"))

        def counted(setup: str, context: str) -> bool:
            self.write("tests/test_routes.py", self.HEAD + "import unittest\n\n\nclass TestRoutes(unittest.TestCase):\n"
                       + textwrap.indent(setup, "    ") + textwrap.indent(textwrap.dedent(f"""\
                def test_cli_equals_python(self):
                    outputs = {{"cli": main(["toy", "notebooks/demo.ipynb"]), "python": run("x")}}
                    with {context}:
                        assert_routes_identical(outputs)
                    for route in (lambda: run(""), lambda: main(["toy", ""])):
                        with pytest.raises(ValueError, match="E_EMPTY"):
                            route()
                """), "    "))
            return not [f for f in gates.entry_findings(gates.load(self.root)) if f.gate == "G14"]

        raises = "pytest.raises(AssertionError)"
        for setup, context in ((f"cm = {raises}\n", "self.cm"), (f"cm = {raises}\n", "TestRoutes.cm"),
                               (f"def setUp(self):\n    self.cm = {raises}\n", "self.cm"),
                               ("ERR = AssertionError\n", "pytest.raises(self.ERR)")):
            with self.subTest(context=context, setup=setup):
                self.assertFalse(counted(setup, context))
        for setup, context in (("cm = contextlib.nullcontext()\n", "self.cm"),
                               ("ERR = ValueError\n", "contextlib.suppress(self.ERR)")):
            with self.subTest(context=context, setup=setup):
                self.assertTrue(counted(setup, context))

    def test_g14_a_function_run_through_a_loop_over_a_literal_compares(self) -> None:
        for body in ("def check(o):\n    assert_routes_identical(o)\nfor f in [check]:\n    f(outputs)",
                     "def check(o):\n    assert_routes_identical(o)\nfor f in (check,):\n    f(outputs)",
                     "def check(o):\n    assert_routes_identical(o)\nfor f in [run, check]:\n    f(outputs)"):
            with self.subTest(body):
                self.assertTrue(self.g14(body))
        for body in ("def check(o):\n    assert_routes_identical(o)\nfor f in [check]:\n    pass",
                     "def check(o):\n    assert_routes_identical(o)\nfor f in [check]:\n    break\n    f(outputs)",
                     "for f in [_check]:\n    g = f"):
            with self.subTest(body):
                self.assertFalse(self.g14(body))

    # --- independent review of PR 114 ---------------------------------------------------------

    def test_g14_a_lazy_wrapper_kept_or_passed_on_still_runs(self) -> None:
        extra = ("import functools\nfrom multiprocessing.pool import ThreadPool\n\n\n"
                 "def _make(o):\n    return functools.partial(_check, o)\n\n\n"
                 "def _runner(callback):\n    callback()\n\n\n")
        for body in ("c = _make(outputs)\nc()", "_runner(callback=functools.partial(_check, outputs))",
                     "checks = {'cli': functools.partial(_check, outputs)}\nchecks['cli']()",
                     "checks = [functools.partial(_check, outputs)]\nfor c in checks:\n    c()",
                     "[c() for c in [functools.partial(_check, outputs)]]",
                     "a, b = functools.partial(_check, outputs), functools.partial(_check, outputs)\na()\nb()",
                     "ThreadPool(1).map(_check, [outputs])"):
            with self.subTest(body):
                self.assertTrue(self.g14(body, extra=extra))
        for body in ("map(_check, [outputs])", "(m := map(_check, [outputs]))", "map(functools.partial(_check), [outputs])"):
            with self.subTest(body):
                self.assertFalse(self.g14(body, extra=extra))

    def test_g14_class_context_does_not_reach_the_excluded_outputs(self) -> None:
        self.write("tools/gates_register.toml", REGISTER.replace("tests/test_routes.py::test_cli_equals_python",
                                                                 "tests/test_routes.py::TestRoutes::test_cli_equals_python"))
        for setup in ("PATTERNS = ['*.log']\nVOL = Volatile(files=PATTERNS)\n",
                      "def setUp(self):\n    self.vol = Volatile(files=['*.log'])\n"):
            with self.subTest(setup):
                self.write("tests/test_routes.py", self.HEAD + "import unittest\n\nfrom equivalence import Volatile\n\n\n"
                           "class TestRoutes(unittest.TestCase):\n" + textwrap.indent(setup, "    ") + textwrap.indent(
                               "def test_cli_equals_python(self):\n"
                               '    outputs = {"cli": main(["toy", "notebooks/demo.ipynb"]), "python": run("x")}\n'
                               "    assert_routes_identical(outputs)\n" + self.REFUSE, "    "))
                self.assertEqual([f.key for f in gates.entry_findings(gates.load(self.root)) if f.gate == "G14"], [])

    def test_g14_a_for_over_a_literal_that_may_continue_is_not_terminal(self) -> None:
        for body in ("for name in ['cli']:\n    if name not in outputs:\n        continue\n    raise ValueError",
                     "for name in ['cli']:\n    if name not in outputs:\n        continue\n    return"):
            with self.subTest(body):
                self.assertTrue(self.g14(body + "\nassert_routes_identical(outputs)"))

    def test_g14_a_nested_generator_run_by_next_then_in_full_is_followed_in_full(self) -> None:
        self.assertTrue(self.g14("def gen():\n    yield\n    assert_routes_identical(outputs)\n"
                                 "def chk():\n    list(gen())\nnext(gen())\nchk()"))

    def test_g14_an_attribute_bound_both_ways_is_not_a_neutraliser(self) -> None:
        self.write("tools/gates_register.toml", REGISTER.replace("tests/test_routes.py::test_cli_equals_python",
                                                                 "tests/test_routes.py::TestRoutes::test_cli_equals_python"))
        self.write("tests/test_routes.py", self.HEAD + "import unittest\n\n\nclass TestRoutes(unittest.TestCase):\n"
                   + textwrap.indent("def setUp(self):\n    self.cm = pytest.raises(AssertionError)\n\n"
                                     "def test_cli_equals_python(self):\n"
                                     '    outputs = {"cli": main(["toy", "notebooks/demo.ipynb"]), "python": run("x")}\n'
                                     "    self.cm = contextlib.nullcontext()\n"
                                     "    with self.cm:\n        assert_routes_identical(outputs)\n" + self.REFUSE, "    "))
        self.assertEqual([f.key for f in gates.entry_findings(gates.load(self.root)) if f.gate == "G14"], [])

    # --- second review of PR 114 --------------------------------------------------------------

    def test_g14_starred_unpacking_runs_a_lazy_wrapper(self) -> None:
        for body in ("[*map(_check, [outputs])]", "{*map(_check, [outputs])}", "r = (*map(_check, [outputs]),)",
                     "(*filter(_check, [outputs]),)", "map(print, *map(_check, [outputs]))"):
            with self.subTest(body):
                self.assertTrue(self.g14(body))
        for body in ("[map(_check, [outputs])]", "r = (map(_check, [outputs]),)"):
            with self.subTest(body):
                self.assertFalse(self.g14(body))

    def test_g14_class_context_binds_attributes_not_bare_names(self) -> None:
        self.write("tools/gates_register.toml", REGISTER.replace("tests/test_routes.py::test_cli_equals_python",
                                                                 "tests/test_routes.py::TestRoutes::test_cli_equals_python"))

        def counted(setup: str, body: str) -> bool:
            self.write("tests/test_routes.py", self.HEAD + "import unittest\n\n\nclass TestRoutes(unittest.TestCase):\n"
                       + textwrap.indent(setup + "\ndef test_cli_equals_python(self):\n"
                                         '    outputs = {"cli": main(["toy", "notebooks/demo.ipynb"]), "python": run("x")}\n'
                                         + textwrap.indent(body, "    ") + "\n" + self.REFUSE, "    "))
            return not [f for f in gates.entry_findings(gates.load(self.root)) if f.gate == "G14"]

        local = "cm = contextlib.nullcontext()\nwith cm:\n    assert_routes_identical(outputs)"
        for setup in ("cm = pytest.raises(AssertionError)\n",
                      "def setUp(self):\n    cm = contextlib.suppress(AssertionError)\n    self.x = cm\n"):
            with self.subTest(setup):
                self.assertTrue(counted(setup, local))
        with self.subTest("self.cm from the class body still read"):
            self.assertFalse(counted("cm = pytest.raises(AssertionError)\n",
                                     "with self.cm:\n    assert_routes_identical(outputs)"))


class Issue112Rest(Toy):
    """Spec issue 112, the last forms: a lazy wrapper in an unpacked literal never runs, and a context
    a test's class binds is read however it is written."""

    HEAD, REFUSE, g14 = Issue109Review.HEAD, Issue109Review.REFUSE, Issue109Review.g14
    RAISES, NULL = "pytest.raises(AssertionError)", "contextlib.nullcontext()"

    def test_g14_unpacking_a_literal_does_not_run_the_wrapper_in_it(self) -> None:
        partial = "functools.partial(_check, outputs)"
        extra = "import functools\n\n\n"
        for body in ("(*[map(_check, [outputs])],)", f"[*[{partial}]]", "[*(filter(_check, [outputs]),)]",
                     "r = [*[map(_check, [outputs])]]"):
            with self.subTest(body):
                self.assertFalse(self.g14(body, extra=extra))
        for body in ("(*[*map(_check, [outputs])],)", "[*(m := map(_check, [outputs]))]", "print(*[map(_check, [outputs])])",
                     f"r = [*[{partial}]]\nr[0]()", f"for c in [*[{partial}]]:\n    c()"):
            with self.subTest(body):
                self.assertTrue(self.g14(body, extra=extra))

    def counted(self, setup: str, context: str, before: str = "", bases: str = "unittest.TestCase", first: str = "") -> bool:
        """Return whether G14 counts a test method that compares under ``with context``. ``setup`` is class-level
        code, ``before`` module-level code and ``first`` the test's first statements."""
        self.write("tools/gates_register.toml", REGISTER.replace("tests/test_routes.py::test_cli_equals_python",
                                                                 "tests/test_routes.py::TestRoutes::test_cli_equals_python"))
        body = ('outputs = {"cli": main(["toy", "notebooks/demo.ipynb"]), "python": run("x")}\n'
                f"{first}with {context}:\n    assert_routes_identical(outputs)\n")
        self.write("tests/test_routes.py", self.HEAD + "import unittest\n\n\n" + before + f"class TestRoutes({bases}):\n"
                   + textwrap.indent(setup + "def test_cli_equals_python(self):\n" + textwrap.indent(body, "    ")
                                     + self.REFUSE, "    "))
        return not [f for f in gates.entry_findings(gates.load(self.root)) if f.gate == "G14"]

    def both(self, setup: str, context: str, **more: str) -> None:
        """The setup with ``raises`` is no comparison; the same with a harmless context is one."""
        with self.subTest(setup=setup, context=context, **more):
            for given, counts in ((self.RAISES, False), (self.NULL, True)):
                self.assertIs(self.counted(setup.replace("CM", given), context,
                                           **{k: v.replace("CM", given) for k, v in more.items()}), counts, given)

    def test_g14_a_class_context_is_read_however_it_is_written(self) -> None:
        for context in ("type(self).cm", "self.__class__.cm"):
            self.both("cm = CM\n", context)
        for target in ("TestRoutes.cm", "cls.cm"):
            self.both(f"@classmethod\ndef setUpClass(cls):\n    {target} = CM\n", "self.cm")
        self.both("def setUp(self):\n    type(self).cm = CM\n", "self.cm")
        self.both("def setUp(self):\n    c = CM\n    self.cm = c\n", "self.cm")
        self.both("def setUp(self):\n    c = CM\n    d = c\n    self.cm = d\n", "self.cm")
        self.both("cm, other = CM, 1\n", "self.cm")
        self.both("c = CM\ncm = c\n", "self.cm")
        self.assertFalse(self.counted("def setUp(self):\n    e = AssertionError\n    self.cm = pytest.raises(e)\n", "self.cm"))

    def test_g14_a_base_class_of_the_file_binds_a_context(self) -> None:
        base = "class Base(unittest.TestCase):\n"
        for inside in ("    cm = CM\n", "    def setUp(self):\n        self.cm = CM\n"):
            self.both("", "self.cm", before=base + inside + "\n\n", bases="Base")
            self.both("", "self.cm", before=base + inside + "\n\nclass Middle(Base):\n    pass\n\n\n", bases="Middle")

    def test_g14_a_harmless_binding_beside_a_base_class_s_is_not_refused(self) -> None:
        def base(given: str, more: str = "") -> str:
            return f"class Base(unittest.TestCase):\n    cm = {given}\n{more}\n\n"

        self.assertFalse(self.counted(f"cm = {self.RAISES}\n", "self.cm", base(self.NULL), "Base"))
        self.assertFalse(self.counted(f"def setUp(self):\n    self.cm = {self.RAISES}\n", "self.cm", base(self.NULL), "Base"))
        helper = f"    def quiet(self):\n        self.cm = {self.NULL}\n"
        for setup, more, first in ((f"cm = {self.NULL}\n", "", ""), (f"def setUp(self):\n    self.cm = {self.NULL}\n", "", ""),
                                   (textwrap.dedent(helper), "", "self.quiet()\n"), ("", helper, "self.quiet()\n"),
                                   ("", "", f"self.cm = {self.NULL}\n")):
            with self.subTest(setup=setup, more=more, first=first):
                self.assertTrue(self.counted(setup, "self.cm", base(self.RAISES, more), "Base", first))
        with self.subTest("a base class's set-up method binds the instance, after the class's own attribute"):
            quiet = f"class Base(unittest.TestCase):\n    def setUp(self):\n        self.cm = {self.NULL}\n\n\n"
            self.assertTrue(self.counted("", "self.cm", quiet, "Base", f"TestRoutes.cm = {self.RAISES}\n"))
            self.assertFalse(self.counted("", "self.cm", quiet, "Base", f"self.cm = {self.RAISES}\n"))
        with self.subTest("a base from elsewhere may bind it first"):
            self.assertTrue(self.counted("", "self.cm", "from toy import Mixin\n\n\n" + base(self.RAISES), "Mixin, Base"))

    def test_g14_a_class_binding_does_not_outvote_the_instances(self) -> None:
        own = f"def setUp(self):\n    self.cm = {self.RAISES}\n"
        for target in ("TestRoutes.cm", "type(self).cm", "self.__class__.cm"):
            with self.subTest(target):  # ``self.cm`` still raises
                self.assertFalse(self.counted(f"{own}    {target} = {self.NULL}\n", "self.cm"))
                self.assertFalse(self.counted(own, "self.cm", first=f"{target} = {self.NULL}\n"))
        self.assertFalse(self.counted(f"cm, other = {self.NULL}, 1\n{own}", "self.cm"))
        with self.subTest("a harmless binding through the class is not refused"):
            self.assertTrue(self.counted(f"c = {self.RAISES}\ncm = c\ndef setUp(self):\n    type(self).cm = {self.NULL}\n", "self.cm"))
        for context in ("type(self).cm", "self.__class__.cm"):
            with self.subTest(context):  # the class's own attribute, not the instance's
                self.assertTrue(self.counted(f"cm = {self.NULL}\n{own}", context))
                self.assertFalse(self.counted(f"cm = {self.RAISES}\n{own.replace(self.RAISES, self.NULL)}", context))

    def test_g14_base_classes_that_disagree_are_not_refused(self) -> None:
        def diamond(top: str, right: str) -> str:
            return (f"class Top(unittest.TestCase):\n    cm = {top}\n\n\nclass Left(Top):\n    pass\n\n\n"
                    f"class Right(Top):\n    cm = {right}\n\n\n")

        self.assertTrue(self.counted("", "self.cm", diamond(self.RAISES, self.NULL), "Left, Right"))
        self.assertFalse(self.counted("", "self.cm", diamond(self.RAISES, self.RAISES), "Left, Right"))

    def test_g14_a_method_s_own_names_are_not_the_test_s(self) -> None:
        helper = "def use(self, c):\n    self.cm = c\n"
        self.assertTrue(self.counted(helper, "self.cm", first=f"c = {self.RAISES}\nself.use({self.NULL})\n"))
        twice = f"def setUp(self):\n    c = {self.RAISES}\n    c = {self.NULL}\n    type(self).cm = c\n"
        self.assertTrue(self.counted(twice, "self.cm", first=f"c = {self.RAISES}\n"))

    def test_g14_another_class_s_attribute_is_not_the_tests(self) -> None:
        self.assertTrue(self.counted(f"def setUp(self):\n    Other.cm = {self.RAISES}\n", "self.cm",
                                     "class Other:\n    pass\n\n\n"))


class ChatGPTccReview(Toy):
    """ChatGPT review cc of Spec PRs 107/110/114/115: code that cannot run, or whose failure is swallowed,
    is neither a G14 comparison nor a G10 route run; a module is run only after the interpreter."""

    HEAD, REFUSE, g14 = Issue109Review.HEAD, Issue109Review.REFUSE, Issue109Review.g14

    def test_g14_a_comparison_that_cannot_run_or_report_does_not_count(self) -> None:
        compare = "assert_routes_identical(outputs)"
        for body in (f"try:\n    pass\nexcept ValueError:\n    {compare}",  # no handler can run
                     f"try:\n    raise ValueError('x')\nexcept ValueError:\n    {compare}\nfinally:\n    return",
                     f"try:\n    run('x')\nexcept ValueError:\n    pass\nelse:\n    {compare}\nfinally:\n    return",
                     f"try:\n    raise ValueError('x')\nexcept ValueError:\n    pass\nelse:\n    {compare}",
                     f"for _ in []:\n    {compare}", f"for _ in ():\n    {compare}",
                     f"False and {compare}", f"True or {compare}", f"outputs and False and {compare}",
                     f"if outputs and False:\n    {compare}", f"if outputs or True:\n    return\n{compare}"):
            with self.subTest(body):
                self.assertFalse(self.g14(body))
        for body in (f"try:\n    raise ValueError('x')\nexcept ValueError:\n    {compare}",
                     f"try:\n    run('x')\nexcept ValueError:\n    {compare}",
                     f"try:\n    run('x')\nfinally:\n    {compare}",
                     f"try:\n    run('x')\nexcept ValueError:\n    pass\nelse:\n    {compare}",
                     f"for _ in [0]:\n    {compare}", f"outputs and {compare}", f"True and {compare}",
                     f"False or {compare}", f"if outputs or False:\n    {compare}"):
            with self.subTest(body):
                self.assertTrue(self.g14(body))

    def cli_untested(self, call: str, before: str = "") -> bool:
        """Return whether G10 finds the CLI row untested when its test starts the CLI with ``call``
        (after ``before``, test-level code) and its refusal loop runs ``call`` with an empty path."""
        refuse = self.REFUSE.replace('lambda: main(["toy", ""])', "lambda: " + call.replace("'x'", "''"))
        self.write("tests/test_routes.py", self.HEAD + "def test_cli_equals_python():\n"
                   + textwrap.indent(textwrap.dedent(before), "    ")
                   + '    outputs = {"cli": ' + call + ', "python": run("notebooks/demo.ipynb")}\n'
                   "    assert_routes_identical(outputs)\n" + refuse)
        return "G10 tools/gates_register.toml::<routes> route cli untested" in self.keys("G10")

    def test_g10_a_module_runs_only_as_the_interpreters_first_option(self) -> None:
        for call in ("subprocess.run([sys.executable, '-c', 'pass', '-m', 'toy.cli', 'x'], check=True)",
                     "subprocess.run(['echo', '-m', 'toy.cli', 'x'])",
                     "subprocess.run([sys.executable, 'script.py', '-m', 'toy.cli', 'x'])",
                     "subprocess.run([sys.executable, '-X', '-m', 'toy.cli', 'x'])"):
            with self.subTest(call):
                self.assertTrue(self.cli_untested(call))
        for call in ("subprocess.run([sys.executable, '-m', 'toy.cli', 'x'])",
                     "subprocess.run([sys.executable, '-I', '-m', 'toy.cli', 'x'])",
                     "subprocess.run([sys.executable, '-X', 'dev', '-W', 'error', '-m', 'toy.cli', 'x'])",
                     "subprocess.run(['python3', '-m', 'toy.cli', 'x'])", "subprocess.run(['toy', 'x'])"):
            with self.subTest(call):
                self.assertFalse(self.cli_untested(call))

    def test_g10_code_that_cannot_run_runs_no_route(self) -> None:
        dead = "None"  # the CLI row's only run is in code that never runs
        for before in ("if False:\n    main(['toy', 'x'])\n", "if False:\n    subprocess.run(['toy', 'x'])\n",
                       "for _ in []:\n    main(['toy', 'x'])\n", "False and main(['toy', 'x'])\n",
                       "try:\n    pass\nexcept ValueError:\n    main(['toy', 'x'])\n"):
            with self.subTest(before):
                self.assertTrue(self.cli_untested(dead, before))
        # a refusal code given in a parametrize decorator is read (the decorator is not dead code)
        self.write("tests/test_routes.py", self.HEAD + (
            '@pytest.mark.parametrize("code", ["E_EMPTY"])\n'
            "def test_cli_equals_python(code):\n"
            '    outputs = {"cli": main(["toy", "x"]), "python": run("notebooks/demo.ipynb")}\n'
            "    assert_routes_identical(outputs)\n"
            "    for route in (lambda: run(\"\"), lambda: main([\"toy\", \"\"])):\n"
            "        with pytest.raises(ValueError, match=code):\n            route()\n"))
        self.assertEqual(self.keys("G10"), [])
        for before in ("if outputs is None:\n    main(['toy', 'x'])\n",
                       "with pytest.raises(ValueError):\n    main(['toy', 'x'])\n",
                       "try:\n    main(['toy', 'x'])\nexcept AssertionError:\n    pass\n",
                       "check = lambda: main(['toy', 'x'])\ncheck()\n"):
            with self.subTest(before):
                self.assertFalse(self.cli_untested(dead, before))


class ScopedOwnerDecisions(ReviewRegressions):
    """L36: an ``Owner-decision:`` trailer admits only the items it quotes in backticks."""

    def loosen(self) -> None:
        """Commit the base, then add two baseline entries and two register loosenings in the working tree."""
        stricter = REGISTER.replace("[primitives]\nextra = []\n",
                                    "[primitives]\nextra = []\n\n[limits]\nsimilarity = 0.8\n")
        self.write("tools/gates_register.toml", stricter)
        self.commit_base()
        self.append("src/toy/reader.py", "\n\ndef check(p):\n    return p < 0.05\n\n\ndef other(p):\n"
                                         "    return p > 0.05\n")
        self.run_gates("--write-baseline", "--reason", "x")
        self.write("tools/gates_register.toml", stricter.replace(
            '"toy.stats" = ["*"]', '"toy.stats" = ["*"]\n"toy.flow" = ["*"]').replace("0.8", "0.85"))

    def commit(self, *trailers: str) -> tuple[int, str]:
        self.git("add", "-A")
        self.git("commit", "-qm", "\n\n".join(["change", "\n".join(trailers)]) if trailers else "change")
        return self.run_gates("--check-against", "HEAD~1")

    def test_one_trailer_admits_only_its_named_entry(self) -> None:
        self.write("tools/gates_register.toml", REGISTER)
        self.commit_base()
        self.append("src/toy/reader.py", "\n\ndef check(p):\n    return p < 0.05\n\n\ndef other(p):\n"
                                         "    return p > 0.05\n")
        self.run_gates("--write-baseline", "--reason", "x")
        code, out = self.commit("Owner-decision: `G6 src/toy/reader.py::check literal ALPHA` decision 1")
        self.assertEqual(code, 1, out)
        self.assertIn("G6 src/toy/reader.py::check literal ALPHA is new or grew (0 -> 1) (admitted by the owner's "
                      "decision: `G6 src/toy/reader.py::check literal ALPHA` decision 1)", out)
        self.assertIn("G6 src/toy/reader.py::other literal ALPHA is new or grew (0 -> 1); this needs the owner's "
                      "recorded decision: a commit since HEAD~1 with the trailer "
                      "'Owner-decision: `G6 src/toy/reader.py::other literal ALPHA` <the decision>'", out)
        self.assertIn("1 problems", out)

    def test_an_unnamed_loosening_is_refused_and_free_text_admits_nothing(self) -> None:
        self.loosen()
        code, out = self.commit("Owner-decision: the owner accepts everything, 7 December 2026")
        self.assertEqual(code, 1, out)
        self.assertIn("G2 register: [limits] similarity 0.8 -> 0.85; this needs", out)
        self.assertIn("G2 register: [primitives.homes] toy.flow: *; this needs", out)
        self.assertIn("G2: the trailer 'Owner-decision: the owner accepts everything, 7 December 2026' admits "
                      "nothing: it quotes no subject in backticks", out)
        self.assertIn("4 problems", out)

    def test_several_trailers_and_a_baseline_path_admit_what_they_name(self) -> None:
        self.loosen()
        code, out = self.commit("Owner-decision: `[limits] similarity` decision 2",
                                "Owner-decision: `[primitives.homes]   toy.flow: *` "
                                "`G6 src/toy/reader.py::check literal ALPHA` `G6 src/toy/reader.py::other literal ALPHA` decision 3",
                                "Owner-decision: `[[constants]] removed: BETA` decision 4")
        self.assertEqual(code, 0, out)
        self.assertIn("[limits] similarity 0.8 -> 0.85 (admitted by the owner's decision: `[limits] similarity` "
                      "decision 2)", out)
        self.assertIn("G6 src/toy/reader.py::other literal ALPHA is new or grew (0 -> 1) (admitted by the owner's "
                      "decision: `[primitives.homes]   toy.flow: *` `G6 src/toy/reader.py::check literal ALPHA` `G6 src/toy/reader.py::other literal ALPHA` "
                      "decision 3)", out)
        self.assertIn("G2: the trailer 'Owner-decision: `[[constants]] removed: BETA` decision 4' admits nothing: "
                      "it names nothing raised here ([[constants]] removed: BETA)", out)

    def test_a_baseline_path_does_not_admit_growth_of_an_existing_baseline(self) -> None:
        self.write("tools/gates_register.toml", REGISTER)
        self.append("src/toy/reader.py", "\n\ndef check(p):\n    return p < 0.05\n")
        self.run_gates("--write-baseline", "--reason", "x")
        self.commit_base()
        self.append("src/toy/reader.py", "\n\ndef other(p):\n    return p > 0.05\n")
        self.run_gates("--write-baseline", "--reason", "x")
        code, out = self.commit("Owner-decision: `tools/gates_baseline.json` decision 5")
        self.assertEqual(code, 1, out)
        self.assertIn("G6 src/toy/reader.py::other literal ALPHA is new or grew (0 -> 1); this needs", out)
        self.assertIn("admits nothing", out)

    def test_trailers_in_every_commit_of_the_range_count(self) -> None:
        self.loosen()
        self.git("add", "-A")
        self.git("commit", "-qm", "first\n\nOwner-decision: `[limits] similarity` decision 2")
        self.assertEqual(self.run_gates("--check-against", "HEAD~1")[0], 1)  # the rest is not admitted yet
        self.append("src/toy/flow.py", "\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "second\n\nOwner-decision: `[primitives.homes] toy.flow: *` "
                 "`G6 src/toy/reader.py::check literal ALPHA` `G6 src/toy/reader.py::other literal ALPHA` decision 3")
        code, out = self.run_gates("--check-against", "HEAD~2")
        self.assertEqual(code, 0, out)
        self.assertIn("(admitted by the owner's decision: `[limits] similarity` decision 2)", out)

    def test_each_register_item_has_its_own_subject(self) -> None:
        old = {"constants": [{"name": "A", "value": 2}, {"name": "B", "value": 1}],
               "math": [{"name": "f", "home": "m", "fast_variants": [{"name": "g"}]}]}
        new = {"constants": [{"name": "A", "value": 2.0}], "math": [{"name": "f", "home": "m"}]}
        self.assertEqual(gates.register_loosening_items(old, new), [
            ("[[constants]] removed: B", "[[constants]] removed: B"),
            ("[[constants]] value: A", "[[constants]] A value 2 -> 2.0"),
            ("[[math]] fast variant removed: f~g", "[[math]] fast variant removed: f~g")])
        self.assertEqual(gates.decision_subjects("`a  b` free `c` text ``"), {"a b", "c"})


if __name__ == "__main__":
    unittest.main()
