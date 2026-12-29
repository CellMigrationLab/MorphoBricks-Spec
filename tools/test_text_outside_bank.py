"""The shared scan for sentences outside the text bank, its vendoring and its brick template.

Run with ``python -I -m pytest tools`` from a Spec git checkout (the vendoring test reads git
objects). Standard library only.
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import text_outside_bank as tb  # noqa: E402
import vendor_changelog as vc  # noqa: E402

TABLE = '[tool.morphobricks.text-bank]\npackage = "src/toy"\ntexts = "src/toy/report_text"\n'
SAID = 'A = "This first sentence is shown to the reader"\n'
MORE = 'B = "This second sentence is shown to the reader"\n'
SOURCE = '''
"""A docstring of more than six words is not a sentence."""
def f(n):
    """Nor is this one of a function here."""
    warnings.warn("a warning with more than six words in it")
    parser.add_argument("--n", help="the help of a command has many words too")
    if n:
        raise ValueError(f"an error of {n} with more than six words")
    code = "import pandas as pd from this and that place"
    return f"This sentence of {n} cells is shown to the reader", "a short label"
'''


class TextOutsideBankTest(unittest.TestCase):
    """The tool, and the pin test of a brick, on a toy brick."""

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        for folder in ("src/toy/report_text", "src/toy/checks", "tools", "tests"):
            (self.root / folder).mkdir(parents=True)
        self.write("pyproject.toml", TABLE)
        self.write("src/toy/page.py", SAID)
        self.write("src/toy/checks/names.py", SAID + MORE)
        self.baseline = self.root / "tools" / "baselines" / "text_outside.json"

    def write(self, name: str, text: str) -> None:
        (self.root / name).write_text(text, encoding="utf-8")

    def run_main(self, *argv: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = tb.main(list(argv), self.root)
        return code, out.getvalue(), err.getvalue()

    def test_docstrings_errors_help_and_code_are_left_out(self) -> None:
        found = [(10, "This sentence of {} cells is shown to the reader")]
        self.assertEqual(tb.sentences(SOURCE, 6), found)
        self.assertEqual(tb.sentences(SOURCE, 10), [])

    def test_counts_and_sentences_are_printed(self) -> None:
        counts = (
            "   2 checks/names.py\n   1 page.py\n3 sentences outside the text bank, in 2 modules\n"
        )
        self.assertEqual(self.run_main(), (0, counts, ""))
        self.assertFalse(self.baseline.exists())
        shown = "page.py\n  1: This first sentence is shown to the reader\n"
        self.assertEqual(self.run_main("page"), (0, shown, ""))

    def test_the_baseline_can_only_fall(self) -> None:
        with self.assertRaisesRegex(ValueError, "--tighten"):
            tb.check(self.root)
        self.assertEqual(self.run_main("--tighten"), (0, "", ""))
        self.assertEqual(
            json.loads(self.baseline.read_text()), {"checks/names.py": 2, "page.py": 1}
        )
        self.assertEqual(tb.check(self.root), [])

        self.write("src/toy/page.py", SAID + MORE)
        self.write("src/toy/new.py", SAID)
        more = [
            "new.py: 1 sentences, 0 allowed: write new text in src/toy/report_text/",
            "page.py: 2 sentences, 1 allowed: write new text in src/toy/report_text/",
        ]
        self.assertEqual(tb.check(self.root), more)
        self.assertEqual(self.run_main("--tighten"), (1, "\n".join(more) + "\n", ""))
        self.assertEqual(
            json.loads(self.baseline.read_text()), {"checks/names.py": 2, "page.py": 1}
        )

        (self.root / "src/toy/new.py").unlink()
        self.write("src/toy/page.py", "")
        self.assertIn("page.py: 0 sentences, 1 recorded: run", " ".join(tb.check(self.root)))
        self.assertEqual(self.run_main("--tighten")[0], 0)
        self.assertEqual(json.loads(self.baseline.read_text()), {"checks/names.py": 2})
        self.assertEqual(tb.check(self.root), [])

    def test_the_optional_keys_are_used(self) -> None:
        self.write(
            "pyproject.toml", TABLE + 'skip = ["checks/*.py"]\nmin_words = 8\nbaseline = "b.json"\n'
        )
        self.assertEqual(self.run_main("--tighten")[0], 0)
        self.assertEqual(json.loads((self.root / "b.json").read_text()), {"page.py": 1})

    def test_a_table_that_cannot_be_used_is_refused(self) -> None:
        refused = {
            "": "pyproject.toml has no [tool.morphobricks.text-bank] table",
            TABLE.replace("texts", "text"): "has unknown keys: text",
            TABLE.splitlines()[0]: "needs the keys: package, texts",
            TABLE.replace('"src/toy"', "1"): "package must be a string",
            TABLE.replace('"src/toy"', '"src/other"'): "package: src/other is not a folder",
            TABLE + "min_words = 0": "min_words must be a whole number, 1 or more",
            TABLE + 'skip = "a.py"': "skip must be a list of strings",
        }
        for table, message in refused.items():
            with self.subTest(message=message):
                self.write("pyproject.toml", table)
                code, out, err = self.run_main()
                self.assertEqual((code, out, err.count("\n")), (1, "", 1))
                self.assertIn(message, err)

    def test_the_brick_template_accepts_the_pinned_copy_only(self) -> None:
        module, _ = vc.vendor(TOOLS.parent, self.root, "HEAD", "text_outside_bank")
        self.assertEqual(module, self.root / "tools" / "text_outside_bank.py")
        into = ["--tool", "text_outside_bank", "--into", str(self.root), "--check"]
        self.assertEqual(vc.main(into), 0)
        test = self.root / "tests" / "test_text_bank_pin.py"
        shutil.copy(TOOLS / "brick_templates" / test.name, test)
        tests = {"__file__": str(test), "__name__": "pin_test"}
        exec(compile(test.read_text("utf-8"), str(test), "exec"), tests)
        self.run_main("--tighten")
        tests["test_the_vendored_text_scan_is_the_pinned_copy"]()  # passes
        tests["test_no_module_gains_a_sentence_outside_the_text_bank"]()  # passes
        self.write("src/toy/page.py", SAID + MORE)
        with self.assertRaisesRegex(AssertionError, "page.py: 2 sentences, 1 allowed"):
            tests["test_no_module_gains_a_sentence_outside_the_text_bank"]()
        module.write_bytes(module.read_bytes() + b"\n")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(vc.main(into), 1)
        with self.assertRaisesRegex(AssertionError, "re-vendor, never edit"):
            tests["test_the_vendored_text_scan_is_the_pinned_copy"]()


if __name__ == "__main__":
    unittest.main()
