"""The function index and its search (``tools/function_index.py``) on two toy bricks.

    python -m unittest tools/test_function_index.py
"""

from __future__ import annotations

import ast
import contextlib
import io
import json
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import function_index as cli  # noqa: E402
from graph import index, search  # noqa: E402
from graph.facts import signature  # noqa: E402

HOME = {
    "src/home/__init__.py": '__all__ = ["spread", "tables"]\nfrom .maths import spread\n',
    "src/home/maths.py": '''\
        """Statistics of pixel values."""
        import numpy as np


        def spread(values, scale: float = 1.4826) -> float:
            """Return the robust spread (MAD) of values.

            Scaled to a normal distribution.
            """
            centre = np.median(values)
            return scale * np.median(np.abs(values - centre))


        def _hidden(values):
            return spread(values)
        ''',
    "src/home/tables.py": '''\
        import hashlib

        __all__ = ["file_sha256"]


        def file_sha256(path):
            """SHA-256 of a file, read in blocks."""
            digest = hashlib.sha256()
            with open(path, "rb") as stream:
                for block in iter(lambda: stream.read(65536), b""):
                    digest.update(block)
            return digest.hexdigest()


        def undeclared(path):
            return file_sha256(path)
        ''',
}
USER = {
    "src/user/__init__.py": "",
    "src/user/steps.py": '''\
        from home import spread


        def run(values):
            """Measure one field."""
            return spread(values)
        ''',
}
DRAFT = '''\
import numpy as np


def robust(numbers, factor=1.4826):
    middle = np.median(numbers)
    return factor * np.median(np.abs(numbers - middle))
'''


def write(root: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(text), encoding="utf-8")
    return root


class FunctionIndex(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.home, self.user = write(self.root / "home", HOME), write(self.root / "user", USER)
        self.cache = self.root / "cache"

    def rows(self) -> dict[str, dict]:
        return {r["id"]: r for r in index.index([self.home, self.user], self.cache)}

    def call(self, *args) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cli.main([*map(str, args), *([] if "--cache" in args else ["--cache", str(self.cache)])])
        return code, out.getvalue()

    def test_a_row_says_what_it_does_takes_returns_and_who_uses_it(self):
        row = self.rows()["home.maths:spread"]
        self.assertEqual(row["summary"], "Return the robust spread (MAD) of values.")
        self.assertEqual(row["signature"], "(values, scale=1.4826) -> float")
        self.assertEqual((row["role"], row["access"]), ("compute", "public"))
        self.assertEqual((row["users"], row["bricks"]), (2, ["user"]))

    def test_a_missing_docstring_is_marked(self):
        self.assertEqual(self.rows()["home.maths:_hidden"]["summary"], "")
        self.assertIn("(no docstring)", self.call("find", "hidden", self.home)[1])

    def test_public_is_what_the_brick_declares(self):
        rows = self.rows()
        self.assertEqual(rows["home.tables:file_sha256"]["access"], "public")
        self.assertEqual(rows["home.tables:undeclared"]["access"], "undeclared")
        self.assertEqual(rows["home.maths:_hidden"]["access"], "private")

    def test_other_words_find_it(self):
        rows = list(self.rows().values())
        for query, first in (("checksum of a file", "home.tables:file_sha256"),
                             ("median absolute deviation", "home.maths:spread")):
            self.assertEqual(search.lexical(query, rows)[0][1]["id"], first, query)

    def test_the_index_follows_the_files_without_a_commit(self):
        self.assertIn("home.maths:spread", self.rows())
        path = self.home / "src/home/maths.py"
        path.write_text(path.read_text(encoding="utf-8") + "\n\ndef added():\n    return 1\n", encoding="utf-8")
        self.assertIn("home.maths:added", self.rows())

    def test_filters(self):
        self.assertNotIn("undeclared", self.call("find", "file sha256", self.home, "--public")[1])
        self.assertNotIn("home.maths:spread", self.call("find", "spread", self.home, "--role", "files")[1])

    def test_a_draft_is_compared_with_what_exists(self):
        draft = self.root / "draft.py"
        draft.write_text(DRAFT, encoding="utf-8")
        code, text = self.call("twins", draft, self.home, self.user)
        self.assertEqual(code, 0)
        self.assertIn("draft:robust: same code (100%) as home.maths:spread", text)

    def test_an_existing_function_is_not_its_own_twin(self):
        self.assertIn("0 look alike", self.call("twins", "home.maths:spread", self.home)[1])
        self.assertEqual(self.call("twins", "home.maths:nothing", self.home)[0], 2)

    def test_an_index_stays_out_of_other_repositories(self):
        for folder in (self.home, self.user):
            (folder / ".git").mkdir()
        inside = self.home / "docs.jsonl"
        self.assertEqual(self.call("list", self.home, self.user, "--output", inside)[0], 2)
        self.assertEqual(self.call("list", self.user, "--output", inside)[0], 2)
        self.assertFalse(inside.exists())
        self.assertEqual(self.call("list", self.home, "--output", inside)[0], 0)
        self.assertEqual(self.call("list", self.home, self.user, "--output", self.root / "all.jsonl")[0], 0)
        self.assertEqual({json.loads(line)["brick"] for line in inside.read_text().splitlines()}, {"home"})

    def test_the_cache_stays_out_of_other_repositories(self):
        (self.home / ".git").mkdir()
        for place in (self.home, self.home / "cache"):
            for command in (["find", "spread"], ["list"]):
                code, text = self.call(*command, self.home, self.user, "--cache", place)
                self.assertEqual((code, "inside a git checkout" in text), (2, True))
        self.assertFalse((self.home / "cache").exists())
        self.assertEqual(self.call("list", self.home, "--cache", self.home / "cache")[0], 0)

    def test_files_that_do_not_parse_are_named(self):
        (self.home / "src/home/broken.py").write_text("def f(:\n", encoding="utf-8")
        (self.home / "src/home/bytes.py").write_bytes(b"x = '\xff'\n")
        for command in (["find", "spread"], ["find", "spread"], ["twins", "home.maths:spread"], ["list", "--counts"]):
            code, text = self.call(*command, self.home, self.user)  # the second find reads the kept index
            self.assertEqual(code, 0)
            named = [line for line in text.splitlines() if "do not parse" in line]
            self.assertEqual(len(named), 1, command)
            self.assertIn("home/src/home/broken.py (SyntaxError)", named[0])
            self.assertIn("home/src/home/bytes.py", named[0])
        self.assertNotIn("do not parse", self.call("find", "spread", self.user)[1])

    def test_a_copy_in_the_same_file_needs_the_function_by_name(self):
        path = self.home / "src/home/maths.py"
        path.write_text(path.read_text(encoding="utf-8") + "\n\n" + DRAFT.partition("\n\n\n")[2], encoding="utf-8")
        self.assertIn("0 look alike", self.call("twins", path, self.home)[1])
        self.assertIn("as home.maths:robust", self.call("twins", "home.maths:spread", self.home)[1])

    def test_counts_name_no_function(self):
        self.assertNotIn("spread", self.call("list", self.home, "--counts")[1])


class Signature(unittest.TestCase):
    def test_inputs_and_output_in_short(self):
        for source, text in (("def f(self, a, b: int = 2, *, c, d=None, **e) -> int: ...", "(a, b=2, *, c, d=None, **e) -> int"),
                             ("def f(self=1): ...", "()"), ("def f(*a, b): ...", "(*a, b)"),
                             ("class K:\n    x: int\n    y: str = ''\n", "(x, y)"), ("def f(a, /, b=1): ...", "(a, b=1)")):
            self.assertEqual(signature(ast.parse(source).body[0]), text)


if __name__ == "__main__":
    unittest.main()
