"""``fixtures/README.md`` lists every fixture once and nothing else (Spec issue 72).

``tools/audit/refval.py fixtures .`` compares each file with the verdict its row states; this checks that no
file, row or folder escapes that comparison. Run with ``python -I -m pytest tools``. Standard library only.
"""

from __future__ import annotations

import re
import unittest
from collections import Counter
from pathlib import Path

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
KINDS = {"valid": "toml", "invalid": "toml", "transitions": "toml", "records": "jsonl", "expected": "csv"}
"""Each folder of fixtures and the suffix of its files."""


def problems(readme: str, files: set[str]) -> list[str]:
    """Return what is wrong between the catalogue's text and the fixture files (relative posix paths)."""
    rows = Counter(re.findall(r"^\| \[`[^`]+`\]\(([^)#]+)\) \|", readme, re.M))
    found = [f"listed {n} times: {path}" for path, n in sorted(rows.items()) if n > 1]
    found += [f"listed, no such file: {path}" for path in sorted(set(rows) - files)]
    for path in sorted(files):
        folder, _, name = path.rpartition("/")
        if KINDS.get(folder) != name.rpartition(".")[2]:
            found.append(f"not a fixture of a known folder: {path}")
        elif path not in rows:
            found.append(f"not listed: {path}")
    found += [f"the row's name is not its file: {name} -> {path}"
              for name, path in re.findall(r"^\| \[`([^`]+)`\]\(([^)#]+)\) \|", readme, re.M)
              if name not in (Path(path).name, Path(path).stem)]
    return found


class FixtureIndex(unittest.TestCase):
    def test_every_fixture_is_listed_once(self) -> None:
        files = {path.relative_to(FIXTURES).as_posix() for path in FIXTURES.rglob("*") if path.is_file()}
        self.assertGreater(len(files), 200)
        self.assertEqual(problems((FIXTURES / "README.md").read_text(encoding="utf-8"), files - {"README.md"}), [])

    def test_each_fault_is_named(self) -> None:
        row, files = "| [`v01_a`](valid/v01_a.toml) | x |\n", {"valid/v01_a.toml"}
        self.assertEqual(problems(row, files), [])
        for readme, held, message in (
                (row * 2, files, "listed 2 times: valid/v01_a.toml"),
                (row, set(), "listed, no such file: valid/v01_a.toml"),
                ("", files, "not listed: valid/v01_a.toml"),
                (row, files | {"valid/v01_a.txt"}, "not a fixture of a known folder: valid/v01_a.txt"),
                (row, files | {"new/n01.toml"}, "not a fixture of a known folder: new/n01.toml"),
                (row.replace("`v01_a`", "`v02_a`"), files, "the row's name is not its file: v02_a -> valid/v01_a.toml")):
            with self.subTest(message):
                self.assertEqual(problems(readme, held), [message])


if __name__ == "__main__":
    unittest.main()
