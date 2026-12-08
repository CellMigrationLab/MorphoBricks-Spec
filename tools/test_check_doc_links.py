"""Self-tests of ``tools/check_doc_links.py`` (added by the external audit of 6 December 2026, PR #97)."""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_doc_links  # noqa: E402


class DocLinks(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="links_")).resolve()
        self.addCleanup(shutil.rmtree, self.root, True)

    def write(self, name: str, text: str) -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def issues(self, *paths: Path) -> list[str]:
        return check_doc_links.check(self.root, list(paths))[1]

    def test_relative_paths_resolve_from_the_linking_file(self) -> None:
        self.write("docs/adr/0001-a.md", "# A\n")
        good = self.write("docs/adr/0002-b.md", "[a](0001-a.md) [up](../../README.md)\n")
        self.write("README.md", "# R\n")
        self.assertEqual(self.issues(good), [])
        bad = self.write("docs/adr/0003-c.md", "[a](adr/0001-a.md)\n")  # the defect fixed in ADR 0010
        self.assertEqual(self.issues(bad), ["docs/adr/0003-c.md:1: missing target adr/0001-a.md"])

    def test_anchors_follow_github_slugs_with_repeated_headings(self) -> None:
        self.write("a.md", "# Status\n## S10. Four more gates, and the `gates` as built\n## Notes\n## Notes\n"
                           '<a id="kept-name"></a>\n')
        links = self.write("b.md", "[x](a.md#status) [y](a.md#s10-four-more-gates-and-the-gates-as-built) "
                                   "[z](a.md#notes-1) [k](a.md#kept-name)\n")
        self.assertEqual(self.issues(links), [])
        missing = self.write("c.md", "[x](a.md#notes-2) [y](#nowhere)\n# Here\n")
        self.assertEqual(self.issues(missing), ["c.md:1: missing anchor a.md#notes-2", "c.md:1: missing anchor #nowhere"])

    def test_fenced_and_inline_code_and_external_links_are_not_links(self) -> None:
        text = "```\n[a](missing.md)\n```\nUse `[a](missing.md)` literally. [w](https://example.org/x.md) ![i](img.png)\n"
        self.assertEqual(self.issues(self.write("a.md", text)), [])

    def test_list_nested_fences_root_relative_and_angle_links(self) -> None:
        self.write("docs/usage.md", "# U\n")
        self.write("docs/my guide.md", "# G\n")
        text = ("1. Run:\n\n    ```python\n    handlers[0](RUN)\n    ```\n\n"
                "[u](/docs/usage.md) [g](<docs/my guide.md>) [m](/missing.md)\n")
        self.assertEqual(self.issues(self.write("README.md", text)), ["README.md:7: missing target /missing.md"])

    def test_a_link_outside_the_repository_is_missing(self) -> None:
        self.assertEqual(self.issues(self.write("a.md", "[x](../../outside.md)\n")),
                         ["a.md:1: missing target ../../outside.md"])

    def test_every_markdown_document_is_checked_but_fixtures(self) -> None:
        self.write("README.md", "# R\n")
        self.write("docs/design/one.md", "# D\n")
        self.write("docs/audits/two.md", "# A\n")
        self.write("fixtures/README.md", "# F\n")
        self.write("fixtures/valid/notes.md", "# F\n")
        names = [p.relative_to(self.root).as_posix() for p in check_doc_links.documents(self.root)]
        self.assertEqual(names, ["README.md", "docs/audits/two.md", "docs/design/one.md", "fixtures/README.md"])


if __name__ == "__main__":
    unittest.main()
