"""Offline accept/refuse fixtures for the proposed documentation gates."""

import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent / "gates"))
import documentation as docs


def page(name: str) -> str:
    title = "Toy" if name == docs.README else "How to use Toy"
    chunks = [f"# {title}"]
    for heading in docs.REQUIRED[name]:
        body = "A real explanation."
        if name == docs.README and heading == docs.APPLICATIONS:
            body = "Measure cell morphology.\n\n![Cell segmentation and measurements](docs/images/application.svg)"
        if name == docs.README and heading == "Get started":
            body = "[Read the entry guide](docs/usage.md)."
        chunks.append(f"## {heading}\n\n{body}")
    return "\n\n".join(chunks) + "\n"


class DocumentationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in docs.REQUIRED:
            self.write(name, page(name))
        self.write("docs/images/application.svg", '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><circle cx="5" cy="5" r="3"/></svg>')

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def keys(self):
        return {issue.key for issue in docs.findings(self.root)}

    def test_complete_pages_pass(self):
        self.assertEqual(self.keys(), set())

    def test_optional_sections_and_subheadings_pass(self):
        text = page(docs.README).replace("## Supported inputs", "### Other notes\n\nUseful note.\n\n## Supported inputs")
        self.write(docs.README, text + "\n## Citation\n\nA citation.\n")
        self.assertEqual(self.keys(), set())

    def test_missing_guide_fails(self):
        (self.root / docs.GUIDE).unlink()
        self.assertIn("D2 docs/usage.md::<page> unreadable", self.keys())

    def test_missing_readme_fails(self):
        (self.root / docs.README).unlink()
        self.assertIn("D1 README.md::<page> unreadable", self.keys())

    def test_malformed_encoding_fails(self):
        (self.root / docs.GUIDE).write_bytes(b"\xff")
        self.assertIn("D2 docs/usage.md::<page> unreadable", self.keys())

    def test_missing_section_fails(self):
        self.write(docs.README, page(docs.README).replace("## Limitations", "### Limitations"))
        self.assertIn("D1 README.md::Limitations missing-section", self.keys())

    def test_case_is_canonical(self):
        self.write(docs.README, page(docs.README).replace("## What you get", "## What You Get"))
        self.assertIn("D1 README.md::What you get missing-section", self.keys())

    def test_duplicate_section_fails(self):
        self.write(docs.README, page(docs.README) + "\n## Limitations\n\nRepeated.\n")
        self.assertIn("D1 README.md::Limitations duplicate-section", self.keys())

    def test_wrong_order_fails(self):
        text = page(docs.GUIDE).replace("## Installation", "## TEMP").replace("## Before you start", "## Installation").replace("## TEMP", "## Before you start")
        self.write(docs.GUIDE, text)
        self.assertIn("D2 docs/usage.md::<page> section-order", self.keys())

    def test_optional_section_must_follow_essential_sections(self):
        self.write(docs.README, page(docs.README).replace("## Limitations", "## Architecture\n\nExtra.\n\n## Limitations"))
        self.assertIn("D1 README.md::Architecture extra-section", self.keys())

    def test_missing_title_fails(self):
        self.write(docs.GUIDE, page(docs.GUIDE).replace("# How to use Toy\n", ""))
        self.assertIn("D2 docs/usage.md::<page> title", self.keys())

    def test_empty_title_fails(self):
        self.write(docs.README, page(docs.README).replace("# Toy", "# ###"))
        self.assertIn("D1 README.md::<page> title", self.keys())

    def test_duplicate_title_fails(self):
        self.write(docs.README, page(docs.README) + "\n# Second title\n")
        self.assertIn("D1 README.md::<page> title", self.keys())

    def test_title_after_section_fails(self):
        self.write(docs.README, page(docs.README).replace("# Toy\n", "") + "\n# Toy\n")
        self.assertIn("D1 README.md::<page> title-order", self.keys())

    def test_empty_section_fails(self):
        self.write(docs.README, page(docs.README).replace("## Limitations\n\nA real explanation.", "## Limitations\n\n<!-- TODO -->\n\n### A subsection\n\nTBD"))
        self.assertIn("D1 README.md::Limitations empty-section", self.keys())

    def test_fenced_heading_is_not_section(self):
        for fence in ("```", "~~~", "````"):
            with self.subTest(fence=fence):
                text = page(docs.README).replace("## Limitations\n\nA real explanation.", f"{fence}markdown\n## Limitations\n\nNot a real section.\n{fence}")
                self.write(docs.README, text)
                self.assertIn("D1 README.md::Limitations missing-section", self.keys())

    def test_hidden_heading_is_not_section(self):
        for start, end in (("<!--", "-->"), ("<details>", "</details>")):
            with self.subTest(start=start):
                text = page(docs.README).replace("## Limitations\n\nA real explanation.", f"{start}\n## Limitations\n\nNot a real section.\n{end}")
                self.write(docs.README, text)
                self.assertIn("D1 README.md::Limitations missing-section", self.keys())

    def test_nested_raw_container_cannot_supply_heading(self):
        text = page(docs.README).replace("## Limitations\n\nA real explanation.", "<details>\n<details>\n</details>\n## Limitations\nHidden.\n</details>")
        self.write(docs.README, text)
        self.assertIn("D1 README.md::Limitations missing-section", self.keys())

    def test_comment_prefixed_heading_is_not_column_zero(self):
        self.write(docs.README, page(docs.README).replace("## Limitations", "<!-- note -->## Limitations"))
        self.assertIn("D1 README.md::Limitations missing-section", self.keys())

    def test_indented_or_quoted_heading_is_not_section(self):
        for prefix in ("    ", "> "):
            with self.subTest(prefix=prefix):
                self.write(docs.README, page(docs.README).replace("## Limitations", prefix + "## Limitations"))
                self.assertIn("D1 README.md::Limitations missing-section", self.keys())

    def test_unclosed_fence_fails(self):
        self.write(docs.GUIDE, page(docs.GUIDE) + "\n```python\nprint(1)\n")
        self.assertIn("D2 docs/usage.md::<page> unclosed-fence", self.keys())

    def test_unclosed_comment_fails(self):
        self.write(docs.GUIDE, page(docs.GUIDE) + "\n<!-- hidden\n")
        self.assertIn("D2 docs/usage.md::<page> unclosed-comment", self.keys())

    def test_inline_literal_comment_is_not_a_comment(self):
        self.write(docs.GUIDE, page(docs.GUIDE).replace("## Installation", "`<!--` is literal here.\n\n## Installation"))
        self.assertEqual(self.keys(), set())

    def test_required_guide_link(self):
        for bad in ("docs/other.md", "https://example.com/usage", "docs/usage.md#section"):
            with self.subTest(bad=bad):
                self.write(docs.README, page(docs.README).replace("docs/usage.md", bad))
                self.assertIn("D1 README.md::Get started guide-link", self.keys())

    def test_guide_link_is_not_an_image_or_code(self):
        for bad in ("![Read](docs/usage.md)", "`[Read](docs/usage.md)`", "<!-- [Read](docs/usage.md) -->", "```markdown\n[Read](docs/usage.md)\n```", "> [Read](docs/usage.md)"):
            with self.subTest(bad=bad):
                self.write(docs.README, page(docs.README).replace("[Read the entry guide](docs/usage.md).", bad))
                self.assertIn("D1 README.md::Get started guide-link", self.keys())

    def test_guide_link_wrong_section_fails(self):
        text = page(docs.README).replace("[Read the entry guide](docs/usage.md).", "See the documentation.")
        self.write(docs.README, text + "\n[Read the entry guide](docs/usage.md).\n")
        self.assertIn("D1 README.md::Get started guide-link", self.keys())

    def test_relative_dot_prefix_passes(self):
        self.write(docs.README, page(docs.README).replace("docs/usage.md", "./docs/usage.md"))
        self.assertEqual(self.keys(), set())

    def test_missing_application_heading_fails(self):
        self.write(docs.README, page(docs.README).replace(f"## {docs.APPLICATIONS}", "### Applications"))
        self.assertIn(f"D1 README.md::{docs.APPLICATIONS} missing-section", self.keys())

    def test_figure_missing_fails(self):
        self.write(docs.README, page(docs.README).replace("![Cell segmentation and measurements](docs/images/application.svg)", ""))
        self.assertIn(f"D1 README.md::{docs.APPLICATIONS} figure", self.keys())

    def test_figure_wrong_section_fails(self):
        figure = "![Cell segmentation and measurements](docs/images/application.svg)"
        self.write(docs.README, page(docs.README).replace(figure, "") + "\n" + figure + "\n")
        self.assertIn(f"D1 README.md::{docs.APPLICATIONS} figure", self.keys())

    def test_figure_missing_file_fails(self):
        (self.root / "docs/images/application.svg").unlink()
        self.assertIn(f"D1 README.md::{docs.APPLICATIONS} figure", self.keys())

    def test_empty_figure_file_fails(self):
        (self.root / "docs/images/application.svg").write_bytes(b"")
        self.assertIn(f"D1 README.md::{docs.APPLICATIONS} figure", self.keys())

    def test_non_local_or_wrong_type_figure_fails(self):
        for path in ("https://example.com/image.svg", "/docs/images/application.svg", "../outside.svg", "docs/usage.md", "docs/images/application.svg#fragment", "docs/images/application.svg?raw=1", "%2e%2e/outside.svg", "file:docs/images/application.svg"):
            with self.subTest(path=path):
                self.write(docs.README, page(docs.README).replace("docs/images/application.svg", path))
                self.assertIn(f"D1 README.md::{docs.APPLICATIONS} figure", self.keys())

    def test_alt_text_required(self):
        for label in ("", "   "):
            with self.subTest(label=label):
                self.write(docs.README, page(docs.README).replace("Cell segmentation and measurements", label))
                self.assertIn(f"D1 README.md::{docs.APPLICATIONS} figure", self.keys())

    def test_hidden_or_linked_figure_fails(self):
        figure = "![Cell segmentation and measurements](docs/images/application.svg)"
        for bad in (f"<!-- {figure} -->", f"```markdown\n{figure}\n```", f"`{figure}`", f"    {figure}", f"> {figure}", f"[{figure}](https://example.com)"):
            with self.subTest(bad=bad):
                self.write(docs.README, page(docs.README).replace(figure, bad))
                self.assertIn(f"D1 README.md::{docs.APPLICATIONS} figure", self.keys())

    def test_text_required_alongside_figure(self):
        self.write(docs.README, page(docs.README).replace("Measure cell morphology.\n\n", ""))
        self.assertIn(f"D1 README.md::{docs.APPLICATIONS} application-text", self.keys())

    def test_local_figure_dot_prefix_passes(self):
        self.write(docs.README, page(docs.README).replace("(docs/images/application.svg)", "(./docs/images/application.svg)"))
        self.assertEqual(self.keys(), set())

    def test_local_figure_percent_encoded_space_passes(self):
        path = self.root / "docs/images/application.svg"
        path.rename(path.with_name("application figure.svg"))
        self.write(docs.README, page(docs.README).replace("application.svg", "application%20figure.svg"))
        self.assertEqual(self.keys(), set())

    def test_cli_status(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(docs.main([str(self.root)]), 0)
            (self.root / docs.GUIDE).unlink()
            self.assertEqual(docs.main([str(self.root)]), 1)


if __name__ == "__main__":
    unittest.main()
