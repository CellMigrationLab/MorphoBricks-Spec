"""Self-tests of the shared ADR 0014 helpers vendored with the gates (S9).

``equivalence.py`` (S6, G10), ``fast_variants.py`` (S2, G7), ``notebooks.py`` (G9) and
``code_rules.py``. Run with ``python -I -m pytest tools``. They need ``numpy``, ``pandas``,
``nbclient``, ``nbformat`` and ``ipykernel`` (``tools/requirements.txt``): without them this
module fails to import; it is never skipped.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import nbformat
import numpy as np
import pandas as pd

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS / "gates"))

import code_rules  # noqa: E402
import equivalence as eq  # noqa: E402
import fast_variants as fv  # noqa: E402
import notebooks  # noqa: E402
import scan  # noqa: E402


class Temporary(unittest.TestCase):
    """A throwaway folder per test."""

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="gates_shared_"))
        self.addCleanup(shutil.rmtree, self.root, True)

    def write(self, name: str, data: str | bytes) -> Path:
        """Write a file under the folder."""
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return path


class Equivalence(Temporary):
    """S6, G10: what identical means."""

    TABLE = pd.DataFrame({"fov": ["a", "b"], "area": [1.0, np.nan], "count": [1, 2]})

    def test_identical_tables_pass_and_each_kind_of_difference_is_named(self) -> None:
        self.assertEqual(eq.route_differences({"python": {"t": self.TABLE}, "cli": {"t": self.TABLE.copy()}}), [])
        cases = {
            "values": (self.TABLE, self.TABLE.assign(count=[1, 3])),
            "dtype": (self.TABLE, self.TABLE.assign(count=[1.0, 2.0])),
            "missing": (self.TABLE, self.TABLE.assign(area=[1.0, 2.0])),
            "columns": (self.TABLE, self.TABLE[["area", "fov", "count"]]),
            "signed zero": (self.TABLE.assign(area=[0.0, np.nan]), self.TABLE.assign(area=[-0.0, np.nan])),
        }
        for kind, (first, second) in cases.items():
            problems = eq.route_differences({"python": {"t": first}, "cli": {"t": second}})
            self.assertEqual(len(problems), 1, (kind, problems))

    def test_volatile_keys_and_run_roots_are_removed_and_nothing_else(self) -> None:
        for route, (stamp, extra) in {"python": ("2026-12-05T10:00", 1), "cli": ("2026-12-05T11:30", 1)}.items():
            folder = self.root / route
            self.write(f"{route}/run.json", json.dumps({"written_at": stamp, "duration_seconds": extra * 3.0,
                                                        "output": str(folder / "x.csv"), "n": 2}))
            self.write(f"{route}/report.html", f"<p>{folder}/x.csv</p>")
            self.write(f"{route}/table.csv", "a,b\n1,2\n")
        outputs = {route: eq.read_output(self.root / route) for route in ("python", "cli")}
        self.assertEqual(eq.route_differences(outputs), [])
        self.write("cli/run.json", json.dumps({"written_at": "x", "output": str(self.root / "cli/x.csv"), "n": 3}))
        outputs["cli"] = eq.read_output(self.root / "cli")
        self.assertEqual(eq.route_differences(outputs), [
            "python vs cli: run.json: {'written_at': '<volatile>', 'duration_seconds': '<volatile>', 'output': "
            "'<ROOT>/x.csv', 'n': 2} != {'written_at': '<volatile>', 'output': '<ROOT>/x.csv', 'n': 3}"])

    def test_a_volatile_key_is_masked_so_a_missing_field_still_differs(self) -> None:
        first = {"r": eq.Volatile().record({"checked_at": "a", "n": 1})}
        second = {"r": eq.Volatile().record({"n": 1})}
        self.assertEqual(len(eq.route_differences({"a": first, "b": second})), 1)
        for setting in ("per_time_point", "max_compute_seconds", "audit_date", "time_to_sustained"):
            self.assertFalse(eq.Volatile().key(setting), setting)
        for stamp in ("written_at", "generated_on", "duration_seconds", "mtime_ns", "timestamp"):
            self.assertTrue(eq.Volatile().key(stamp), stamp)

    def test_timestamps_in_text_and_hidden_files(self) -> None:
        self.write("a/report.html", "<p>made 2026-12-05 10:01 UTC</p>")
        self.write("b/report.html", "<p>made 2026-12-05 10:02 UTC</p>")
        self.write("b/.lock", "pid 12")
        self.assertEqual(eq.route_differences({"a": eq.read_output(self.root / "a"),
                                               "b": eq.read_output(self.root / "b")}), [])

    def test_nothing_to_compare_fails_and_a_brick_comparison_replaces_one_output(self) -> None:
        self.assertEqual(eq.route_differences({"a": {}, "b": {}}),
                         ["G10: every route's output is empty; the comparison would pass on nothing"])
        empty = pd.DataFrame({"x": pd.Series([], dtype=float)})
        self.assertEqual(len(eq.route_differences({"a": {"t": empty}, "b": {"t": empty}})), 1)
        loose = {"t": lambda a, b, name: [] if np.allclose(a["x"], b["x"]) else [f"{name} differs"]}
        tables = {"a": {"t": pd.DataFrame({"x": [1.0]})}, "b": {"t": pd.DataFrame({"x": [1.0 + 1e-12]})}}
        self.assertEqual(len(eq.route_differences(tables)), 1)
        self.assertEqual(eq.route_differences(tables, compare=loose), [])

    def test_a_cli_exit_is_a_refusal_with_the_printed_code(self) -> None:
        def main(argv):
            print("error: E_EMPTY: nothing to do")
            return 2

        def argparse_main(argv):
            raise SystemExit(2)

        self.assertEqual(eq.cli_refusal(main, ["x"]), eq.Refusal("E_EMPTY"))
        self.assertEqual(eq.refusal_of(lambda: argparse_main([])), eq.Refusal("SystemExit"))
        self.assertIsNone(eq.refusal_of(lambda: (_ for _ in ()).throw(SystemExit(0))))

    def test_csv_tables_are_read_as_text_so_no_inference_hides_a_difference(self) -> None:
        self.write("a/t.csv", "x\n1.0\n")
        self.write("b/t.csv", "x\n1\n")
        problems = eq.route_differences({"a": eq.read_output(self.root / "a"), "b": eq.read_output(self.root / "b")})
        self.assertEqual(problems, ["a vs b: t.csv.x: 1 values differ ('1.0' != '1' at row 0)"])

    def test_types_index_form_csv_layout_and_scientific_time_fields_are_compared(self) -> None:
        def problems(first, second):
            return eq.route_differences({"a": {"t": first}, "b": {"t": second}})

        objects = pd.DataFrame({"x": pd.Series([1, None, 0.0], dtype=object)})
        self.assertEqual(problems(objects, objects.copy()), [])
        for other in ([True, None, 0.0], [1, np.nan, 0.0], [1, None, -0.0]):
            self.assertEqual(len(problems(objects, pd.DataFrame({"x": pd.Series(other, dtype=object)}))), 1, other)
        table = pd.DataFrame({"x": [1.0, 2.0]})
        self.assertEqual(len(problems(table, table.set_axis([0.0, 1.0]))), 1)
        self.assertEqual(len(problems(table, table.rename_axis("fov"))), 1)
        arrays = pd.DataFrame({"counts": [np.array([1, 2]), np.array([3])]})
        self.assertEqual(problems(arrays, arrays.copy()), [])
        self.assertEqual(len(problems(arrays, pd.DataFrame({"counts": [np.array([1, 2]), np.array([4])]}))), 1)
        self.assertEqual(len(problems(arrays, pd.DataFrame({"counts": [np.array([1, 2]), np.array([3.0])]}))), 1)
        twice = pd.DataFrame([[1, 2]], columns=["x", "x"])
        self.assertEqual(problems(twice, twice.copy()), [])
        self.assertEqual(len(problems(twice, pd.DataFrame([[1, 3]], columns=["x", "x"]))), 1)
        self.write("a/t.csv", "x\r\n1\r\n")
        self.write("b/t.csv", "x\n1\n")
        self.assertEqual(len(eq.route_differences({"a": eq.read_output(self.root / "a"),
                                                   "b": eq.read_output(self.root / "b")})), 1)
        self.write("a/t.csv", f"path\n{self.root / 'a'}/x.tif\n")
        self.write("b/t.csv", f"path\n{self.root / 'b'}/x.tif\n")
        self.assertEqual(eq.route_differences({"a": eq.read_output(self.root / "a"),
                                               "b": eq.read_output(self.root / "b")}), [])
        for key in ("time_interval_s", "exposure_time", "frame_time", "track_duration", "pixel_dwell_seconds",
                    "date_of_birth", "acquired_at", "cut_at", "saturates_at", "spread_is_zero_at"):
            self.assertFalse(eq.Volatile().key(key), key)
        for key in ("written_at", "duration_seconds", "elapsed", "timestamp", "run_duration_s", "started_at",
                    "created_at", "saved_at", "checked_at", "finished_at"):
            self.assertTrue(eq.Volatile().key(key), key)

    def test_a_date_alone_is_compared_and_a_date_with_a_time_is_masked(self) -> None:
        volatile = eq.Volatile()
        self.assertEqual(volatile.record({"audit_date": "2026-12-07", "note": "at 2026-12-07T10:01:02Z"}),
                         {"audit_date": "2026-12-07", "note": "at <time>"})

    def test_a_file_on_one_route_only_and_a_listed_volatile_file(self) -> None:
        self.write("a/out.txt", "same")
        self.write("b/out.txt", "same")
        self.write("b/run.log", "only here")
        outputs = {"a": eq.read_output(self.root / "a"), "b": eq.read_output(self.root / "b")}
        self.assertEqual(eq.route_differences(outputs), ["a vs b: written by one route only: ['run.log']"])
        quiet = eq.Volatile(files=["*.log"])
        outputs = {"a": eq.read_output(self.root / "a", quiet), "b": eq.read_output(self.root / "b", quiet)}
        self.assertEqual(eq.route_differences(outputs), [])

    def test_refusals_are_compared_by_code(self) -> None:
        class Refused(Exception):
            code = "E_EMPTY"

        def python() -> None:
            raise Refused("empty")

        def cli() -> None:  # a code read from the message, as a CLI reports it
            raise ValueError("error: E_EMPTY: the table is empty")

        def other() -> None:
            raise ValueError("E_OTHER: something else")

        eq.assert_same_refusal({"python": python, "cli": cli}, code="E_EMPTY")
        with self.assertRaises(AssertionError):
            eq.assert_same_refusal({"python": python, "cli": lambda: 1})
        with self.assertRaises(AssertionError):
            eq.assert_same_refusal({"python": python, "cli": other})

    def test_one_route_is_not_a_comparison(self) -> None:
        with self.assertRaises(AssertionError):
            eq.assert_routes_identical({"python": {}})


def canonical_sd(values: np.ndarray) -> float:
    """The canonical SD of a toy brick: NaN when fewer than two values are present."""
    present = values[~np.isnan(values)]
    return float(np.std(present, ddof=1)) if present.size > 1 else float("nan")


class FastVariants(unittest.TestCase):
    """S2, G7: a fast variant equals its canonical function on random, constant, missing, tied values."""

    def test_the_inputs_hold_every_case_of_s2_and_reproduce(self) -> None:
        cases = fv.edge_cases(32, seed=4)
        self.assertEqual(set(cases), set(fv.CASES))
        self.assertTrue(np.all(cases["constant"] == cases["constant"][0]))
        self.assertTrue(np.isnan(cases["missing"]).any() and not np.isnan(cases["missing"]).all())
        self.assertLess(np.unique(cases["tied"]).size, 32)
        self.assertTrue(np.array_equal(cases["random"], fv.edge_cases(32, seed=4)["random"]))

    def test_an_equivalent_variant_passes(self) -> None:
        def fast_sd(values: np.ndarray) -> float:
            present = values[~np.isnan(values)]
            return float(np.std(present, ddof=1)) if present.size > 1 else float("nan")

        with np.errstate(all="ignore"):
            fv.check_fast_variant(canonical_sd, fast_sd, shapes=(64, (8, 8)))

    def test_a_variant_that_drops_infinities_is_caught_on_the_infinite_case(self) -> None:
        def finite_sd(values: np.ndarray) -> float:
            present = values[np.isfinite(values)]
            return float(np.std(present, ddof=1)) if present.size > 1 else float("nan")

        with np.errstate(all="ignore"), self.assertRaises(AssertionError) as raised:
            fv.check_fast_variant(canonical_sd, finite_sd)
        self.assertIn("infinite", str(raised.exception))
        self.assertNotIn("random", str(raised.exception))

    def test_integer_pixels_and_fresh_inputs(self) -> None:
        cases = fv.edge_cases((4, 5), seed=0, dtype="uint16")
        self.assertEqual(set(cases), set(fv.INTEGER_CASES))
        self.assertEqual(cases["extreme"].dtype, np.uint16)
        self.assertEqual(cases["empty"].shape, (0, 5))

        def in_place(values: np.ndarray) -> int:
            values += 1  # changes its input: the fast function must still get the original
            return int(values.sum())

        def plain(values: np.ndarray) -> int:
            return int((values + 1).sum())

        with np.errstate(all="ignore"):
            fv.check_fast_variant(in_place, plain, dtypes=("int64",))

    def test_a_variant_with_another_edge_rule_fails_on_that_case(self) -> None:
        def zero_sd(values: np.ndarray) -> float:  # a different missing-value rule: 0 instead of NaN
            present = values[~np.isnan(values)]
            return float(np.std(present, ddof=1)) if present.size > 1 else 0.0

        with self.assertRaises(AssertionError) as raised:
            fv.check_fast_variant(canonical_sd, zero_sd)
        self.assertIn("all_missing", str(raised.exception))
        self.assertNotIn("random", str(raised.exception))

    def test_a_refusal_must_be_the_same_refusal(self) -> None:
        def strict(values: np.ndarray) -> float:
            if np.isnan(values).any():
                raise ValueError("missing")
            return float(values.sum())

        def lenient(values: np.ndarray) -> float:
            return float(np.nansum(values))

        with self.assertRaises(AssertionError) as raised:
            fv.check_fast_variant(strict, lenient)
        self.assertIn("canonical refusal", str(raised.exception))
        fv.check_fast_variant(strict, strict)

    def test_a_dtype_change_is_a_difference(self) -> None:
        self.assertEqual(fv.differences(np.ones(3), np.ones(3, dtype="float32")), ["output: dtype float64 != float32"])
        self.assertEqual(fv.differences({"a": (np.nan, 1.0)}, {"a": (np.nan, 1.0)}), [])

    def test_signed_zero_and_the_output_type_are_differences(self) -> None:
        self.assertEqual(len(fv.differences(np.array([0.0]), np.array([-0.0]))), 1)
        self.assertEqual(len(fv.differences(np.zeros(2), [0.0, 0.0])), 1)
        self.assertEqual(len(fv.differences(np.float64(1.0), 1.0)), 1)

    def test_a_canonical_function_that_sorts_its_input_cannot_hide_a_wrong_fast_one(self) -> None:
        def median(x):
            x.sort()
            return float(x[len(x) // 2]) if len(x) else float("nan")

        def wrong(x):  # assumes sorted input
            return float(x[len(x) // 2]) if len(x) else float("nan")

        with self.assertRaises(AssertionError):
            fv.check_fast_variant(median, wrong, cases=["random"])


class Notebooks(Temporary):
    """G9: every notebook executed, a replacement that stops matching fails, exclusions need a why."""

    def notebook(self, name: str, *cells: str) -> Path:
        """Write a notebook of these code cells."""
        document = nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell(cell) for cell in cells])
        return self.write(name, nbformat.writes(document))

    def test_a_clean_notebook_runs_with_its_replacements_and_injected_cells(self) -> None:
        path = self.notebook("notebooks/a.ipynb", "# @title Settings\nN = 1000\n", "assert N == 2 and EXTRA == 3\n")
        executed = notebooks.run_notebook(path, replace={"N = 1000": "N = 2"},
                                          inject=[{"after": "Settings", "source": "EXTRA = 3"}])
        self.assertEqual(notebooks.error_outputs(executed), [])
        self.assertIn("N = 1000", path.read_text())  # the file itself is never changed

    def test_a_failing_cell_and_a_stale_replacement_fail(self) -> None:
        path = self.notebook("notebooks/a.ipynb", "raise ValueError('E_BROKEN')\n")
        with self.assertRaises(notebooks.NotebookError) as raised:
            notebooks.run_notebook(path)
        self.assertIn("E_BROKEN", str(raised.exception))
        with self.assertRaises(notebooks.NotebookError):
            notebooks.run_notebook(path, replace={"N = 1000": "N = 2"})

    def test_pip_is_refused_and_the_checkout_stays_untouched(self) -> None:
        pip = self.notebook("notebooks/pip.ipynb", "import subprocess, sys\n"
                                                  "subprocess.run([sys.executable, '-m', 'pip', 'install', 'x'])\n")
        with self.assertRaises(notebooks.NotebookError) as raised:
            notebooks.run_notebook(pip, root=self.root)
        self.assertIn("PipRefused", str(raised.exception))
        writes = self.notebook("notebooks/w.ipynb", "open('out.txt', 'w').write('x')\n")
        with self.assertRaises(notebooks.NotebookError) as raised:
            notebooks.run_notebook(writes, root=self.root)
        self.assertIn("wrote into the checkout", str(raised.exception))
        isolated = self.notebook("notebooks/ok.ipynb", "import os, pathlib\n"
                                 "pathlib.Path(os.environ['MORPHOBRICKS_NOTEBOOK_WORK'], 'out.txt').write_text('x')\n"
                                 "assert pathlib.Path.cwd().name == 'notebooks'\n"
                                 f"assert ROOT == {str(self.root.resolve())!r}\n")
        notebooks.run_notebook(isolated, root=self.root, inject=[{"after": "first", "source": "ROOT = '{root}'"}])
        in_work = self.notebook("notebooks/in_work.ipynb", "import os, pathlib\n"
                                "assert pathlib.Path.cwd() == pathlib.Path(os.environ['MORPHOBRICKS_NOTEBOOK_WORK']).resolve()\n"
                                "open('out.txt', 'w').write('x')\n")
        notebooks.run_notebook(in_work, root=self.root, cwd="{work}")

    def test_nbclient_skip_tags_are_refused_unless_allowed(self) -> None:
        document = nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell("raise ValueError('x')")])
        document.cells[0].metadata["tags"] = ["raises-exception"]
        path = self.write("notebooks/t.ipynb", nbformat.writes(document))
        with self.assertRaises(notebooks.NotebookError) as raised:
            notebooks.run_notebook(path, root=self.root)
        self.assertIn("raises-exception", str(raised.exception))
        notebooks.run_notebook(path, root=self.root, allow_tags=["raises-exception"])

    def test_the_command_runs_every_notebook_and_an_exclusion_needs_a_why(self) -> None:
        self.notebook("notebooks/ok.ipynb", "x = 1\n")
        self.notebook("notebooks/gpu.ipynb", "raise RuntimeError('no GPU')\n")
        register = '[brick]\npackage = "toy"\n\n[[notebooks.excluded]]\npath = "notebooks/gpu.ipynb"\nwhy = "{}"\n'
        self.write("tools/gates_register.toml", register.format("needs a GPU"))
        self.assertEqual(notebooks.main(["--root", str(self.root)]), 0)
        self.write("tools/gates_register.toml", register.format(""))
        self.assertEqual(notebooks.plan(self.root, {"brick": {}, "notebooks": {"excluded": [
            {"path": "notebooks/gpu.ipynb", "why": ""}]}})[1],
            ["G9 register: notebooks/gpu.ipynb is excluded from execution without a 'why'"])
        self.write("tools/gates_register.toml", '[brick]\npackage = "toy"\n')
        self.assertEqual(notebooks.main(["--root", str(self.root)]), 1)


class CloneSizes(unittest.TestCase):
    """G5: the size of a clone is the same on every Python (Spec issue 103)."""

    def words(self, source: str) -> list[str]:
        return [word for word, _ in scan.code_tokens(source)]

    def test_an_f_string_is_one_token_that_holds_its_source(self) -> None:
        for literal in ('f"a{b}c"', "f'{x!r:>{width}}'", "rf'\\d{n}'", 'f"{{}}"', 'f""', "f\"{f'{x}'}\"",
                        'f"""a\n{b}\n  c"""', 'f"é{b}é"'):
            with self.subTest(literal):
                self.assertEqual(self.words(f"y = g({literal}, 1)"), ["y", "=", "g", "(", literal, ",", "1", ")"])

    def test_the_lines_and_the_neighbours_stay(self) -> None:
        source = 'def f(b):\n    f"""bare {b}\n    text"""\n    return f"{b}" f"{b}x" "y"  # end\n'
        self.assertEqual(scan.code_tokens(source),
                         [("def", 1), ("f", 1), ("(", 1), ("b", 1), (")", 1), (":", 1),
                          ("return", 4), ('f"{b}"', 4), ('f"{b}x"', 4), ('"y"', 4)])

    def test_the_size_of_a_clone_full_of_f_strings_is_fixed(self) -> None:
        body = "".join(f'    lines.append(f"{{name}}: {{value{i}:.2f}} of {{total}}")\n' for i in range(12))
        units = [scan.Unit(f"{name}.py", source) for name, source in
                 (("one", f"def first(lines):\n{body}"), ("two", f"def second(names):\n{body}"))]
        self.assertEqual([finding.size for finding in scan.token_clones(units)], [74])


class CodeRules(unittest.TestCase):
    """The shared code rules, now owned here: each rule refuses its case and accepts the clean one."""

    def test_size_parameters_and_suppress(self) -> None:
        clean = "def f(a, b):\n    return a + b\n"
        self.assertEqual(code_rules.check_source(clean, "m.py"), [])
        long = "def f():\n" + "    x = 1\n" * 61
        many = "def g(a, b, c, d, e, f, g, h, i):\n    return a\n"
        hidden = "import contextlib\nwith contextlib.suppress(ValueError):\n    pass\n"
        self.assertEqual([p.split(": ", 1)[1] for p in code_rules.check_source(long + many + hidden, "m.py")],
                         ["61 executable lines (max 60)", "9 parameters (max 8)",
                          "contextlib.suppress hides exceptions; handle them explicitly"])
        method = "class C:\n    def m(self, a, b, c, d, e, f, g, h):\n        return a\n"
        self.assertEqual(code_rules.check_source(method, "m.py"), [])
        self.assertEqual(code_rules.check_source("x = 1\n" * 601, "m.py"), ["m.py: 601 lines (max 600)"])
        self.assertTrue(code_rules.check_source("from contextlib import suppress\n", "m.py"))
        documented = 'def f() -> None:\n    """Doc.\n\n    More.\n    """\n' + "    x = 1\n" * 60
        self.assertEqual(code_rules.check_source(documented, "m.py"), [])  # a docstring is not executable

    def test_identical_bodies_import_cycles_and_private_docstrings(self) -> None:
        body = "def {}(x):\n    y = x + 1\n    z = y * 2\n    return z\n"
        self.assertEqual(len(code_rules.duplicate_bodies([("a.py", body.format("f")), ("b.py", body.format("g"))])), 1)
        with tempfile.TemporaryDirectory() as folder:
            package = Path(folder) / "toy"
            package.mkdir()
            (package / "__init__.py").write_text("")
            (package / "a.py").write_text("from toy.b import x\n")
            (package / "b.py").write_text("from toy.a import y\n")
            self.assertTrue(code_rules.import_cycles(package))
            (package / "b.py").write_text("x = 1\n")
            self.assertEqual(code_rules.import_cycles(package), [])
        private = "def _helper(x):\n" + "    x += 1\n" * 11 + "    return x\n"
        self.assertEqual(len(code_rules.missing_private_docstrings(private, "m.py")), 1)
        documented = private.replace("def _helper(x):\n", 'def _helper(x):\n    """Add."""\n')
        self.assertEqual(code_rules.missing_private_docstrings(documented, "m.py"), [])

    def test_only_the_suppress_of_contextlib_is_flagged(self) -> None:
        for safe in ("obj.suppress()\n", "logger.suppress = 1\n", "import contextlib\nobj.suppress()\n"):
            self.assertEqual(code_rules.check_source(safe, "m.py"), [], safe)
        for hidden in ("import contextlib as c\nc.suppress(OSError)\n",
                       "def f():\n    import contextlib\n    contextlib.suppress(OSError)\n",
                       "from contextlib import suppress as s\n"):
            self.assertEqual(len(code_rules.check_source(hidden, "m.py")), 1, hidden)

    def test_only_imports_that_run_on_import_make_a_cycle(self) -> None:
        guard = "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    "
        safe = ("def f():\n    from toy.b import y\n", "class C:\n    def m(self):\n        import toy.b\n",
                guard + "from toy.b import y\n", "import typing\nif typing.TYPE_CHECKING:\n    import toy.b\n")
        cycles = ("try:\n    import toy.b\nexcept ImportError:\n    pass\n", "class C:\n    from toy.b import y\n",
                  guard + "pass\nelse:\n    from toy.b import y\n", "if not TYPE_CHECKING:\n    import toy.b\n")
        with tempfile.TemporaryDirectory() as folder:
            package = Path(folder) / "toy"
            package.mkdir()
            (package / "b.py").write_text("from toy.a import x\n")
            for text in (*safe, *cycles):
                (package / "a.py").write_text(text)
                self.assertEqual(bool(code_rules.import_cycles(package)), text in cycles, text)

    def test_the_documented_limits_of_suppress_and_cycles(self) -> None:
        """Known misses, written in the docstrings of ``code_rules.py``: update both together."""
        for missed in ("import contextlib\nc = contextlib\nc.suppress(OSError)\n",
                       "import other\nother.contextlib.suppress(OSError)\n",
                       "import importlib\nimportlib.import_module('contextlib').suppress(OSError)\n"):
            self.assertEqual(code_rules.check_source(missed, "m.py"), [], missed)
        with tempfile.TemporaryDirectory() as folder:
            package = Path(folder) / "toy"
            package.mkdir()
            (package / "__init__.py").write_text("")
            (package / "a.py").write_text("def f():\n    from toy.b import y\nf()\nx = 1\n")
            (package / "b.py").write_text("from toy.a import x\ny = 1\n")
            self.assertEqual(code_rules.import_cycles(package), [])
            run = subprocess.run([sys.executable, "-c", "import toy.a"], cwd=folder,
                                 capture_output=True, text=True)
            self.assertIn("ImportError", run.stderr)

    def test_layers_and_reserved_names(self) -> None:
        self.assertEqual(code_rules.layer_problems("import os\nopen('x')\n", "m.py", "pure"),
                         ["m.py: pure module imports os", "m.py: pure module calls open()"])
        self.assertEqual(code_rules.layer_problems("import scipy\n", "m.py", "ui"), ["m.py: UI module imports scipy"])
        self.assertEqual(code_rules.layer_problems("x = 1\n", "m.py", None)[0][:22], "m.py: no layer declare")
        copied = "def object_sides(mask):\n    return mask\n"
        self.assertEqual(len(code_rules.reserved_name_problems(copied, "m.py", "morphorelate")), 1)
        self.assertEqual(code_rules.reserved_name_problems(copied, "m.py", "cellpatcher"), [])

    def test_the_baseline_only_shrinks(self) -> None:
        problems = ["src/m.py:12 f: 70 executable lines (max 60)"]
        noqa = code_rules.noqa_counts([("m.py", "x = 1  # noqa: C901\n")])
        baseline = code_rules.shrunk_baseline(problems, noqa, {
            "problems": {"src/m.py f: # executable lines (max #)": 80}, "noqa": {"C901": 2}})
        self.assertEqual(baseline["problems"], {"src/m.py f: # executable lines (max #)": 70})
        self.assertEqual(code_rules.compare_with_baseline(problems, noqa, baseline), [])
        grown = ["src/m.py:30 f: 75 executable lines (max 60)"]
        self.assertEqual(code_rules.compare_with_baseline(grown, noqa, baseline),
                         ["grew from 70 to 75: src/m.py f: # executable lines (max #)"])
        self.assertTrue(code_rules.compare_with_baseline([], noqa, baseline))
        new = [*problems, "src/m.py:3 g: 9 parameters (max 8)"]
        self.assertEqual(code_rules.compare_with_baseline(new, noqa, baseline),
                         ["new violation: src/m.py g: # parameters (max #)"])
        self.assertEqual(code_rules.shrunk_baseline(new, noqa, baseline)["problems"], baseline["problems"])
        self.assertTrue(all("baseline can shrink" in p for p in code_rules.compare_with_baseline([], noqa, baseline)))

    def test_noqa_is_counted_per_code_and_per_file(self) -> None:
        mark = "# " + "noqa"  # built, so this file is not itself counted
        line = [("a.py", f"x = 1  {mark}: ANN001, E501\ndef f():  {mark}:C901,PLR0915\n")]
        self.assertEqual(code_rules.noqa_counts(line), {"C901": 1, "PLR0913": 0, "PLR0915": 1, "ANN": 1})
        whole_file = [("a.py", "# ruff: " + "noqa: ANN001, PLR0913\n")]
        self.assertEqual(code_rules.noqa_counts(whole_file), {"C901": 0, "PLR0913": 1, "PLR0915": 0, "ANN": 1})
        grown = code_rules.compare_with_baseline([], {**code_rules.noqa_counts(line), "ANN": 2},
                                                 {"problems": {}, "noqa": code_rules.noqa_counts(line)})
        self.assertEqual(grown, [f"{mark}: ANN grew from 1 to 2"])

    def test_line_numbers_are_never_a_baseline_size(self) -> None:
        key = code_rules.baseline_key
        duplicate = "identical bodies: tests/a.py:36 helper, tests/b.py:20 helper"
        self.assertEqual(key(duplicate), key(duplicate.replace(":36", ":90")))
        self.assertEqual(key(duplicate)[1], 0)
        self.assertEqual(key("import cycle: p.v2 -> p.c -> p.v2")[1], 0)
        self.assertEqual(key("p.py:3 f_v2: 70 executable lines (max 60)")[1], 70)
        self.assertEqual(key("p.py:3 _h: private function of 13 lines without a docstring")[1], 13)


if __name__ == "__main__":
    unittest.main()
