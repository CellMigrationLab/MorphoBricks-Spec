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
        if name == docs.GUIDE and heading == "Installation":
            body = '```bash\npython -m pip install "fiberfeatures @ git+https://github.com/CellMigrationLab/fiberfeatures.git@v0.9.0"\n```'
        if name == docs.GUIDE and heading == "Your first analysis":
            body = "```python\nimport fiberfeatures\nfiberfeatures.run_folder(\"RUN\")\n```\n\nNo user-facing notebook is available."
        chunks.append(f"## {heading}\n\n{body}")
    return "\n\n".join(chunks) + "\n"


class DocumentationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.write("pyproject.toml", '[project]\nname = "fiberfeatures"\n')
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


    def test_release_install_extras_and_case(self):
        text = page(docs.GUIDE).replace('fiberfeatures @', 'fiberfeatures[notebook,zarr] @')
        self.write(docs.GUIDE, text)
        self.assertEqual(self.keys(), set())

    def test_unpinned_or_noncanonical_install_fails(self):
        original = 'python -m pip install "fiberfeatures @ git+https://github.com/CellMigrationLab/fiberfeatures.git@v0.9.0"'
        for bad in (original.replace('@v0.9.0', ''), original.replace('@v0.9.0', '@main'),
                    original.replace('@v0.9.0', '@' + 'a' * 40),
                    original.replace('/CellMigrationLab/', '/other/'),
                    original.replace('/fiberfeatures.git', '/MorphoObjects.git'),
                    'pip install fiberfeatures', 'python -m pip install fiberfeatures==0.9.0',
                    'python -m pip install -e .'):
            with self.subTest(bad=bad):
                self.write(docs.GUIDE, page(docs.GUIDE).replace(original, bad))
                self.assertIn('D2 docs/usage.md::Installation tagged-install', self.keys())
                self.assertIn('D2 docs/usage.md::Installation shell-example', self.keys())

    def test_other_brick_install_does_not_replace_own(self):
        self.write(docs.GUIDE, page(docs.GUIDE).replace('fiberfeatures @ git+', 'morphoobjects @ git+').replace('/fiberfeatures.git', '/MorphoObjects.git'))
        self.assertIn('D2 docs/usage.md::Installation tagged-install', self.keys())
        self.assertNotIn('D2 docs/usage.md::Installation shell-example', self.keys())

    def test_legacy_setup_py_name(self):
        self.write('pyproject.toml', '[tool.ruff]\nline-length = 120\n')
        self.write('setup.py', 'from setuptools import setup\nsetup(name="fiberfeatures")\n')
        self.assertEqual(self.keys(), set())

    def test_cli_shell_example_belongs_in_advanced(self):
        for file in docs.REQUIRED:
            with self.subTest(file=file):
                self.write(file, page(file) + '\n```bash\nfiberfeatures run RUN --settings settings.toml\n```\n')
                self.assertTrue(any(key.startswith(f'{docs.GATES[file]} {file}::') and key.endswith('shell-example') for key in self.keys()))
                self.write(file, page(file))

    def test_python_example_is_required(self):
        for bad in ('```text\nimport fiberfeatures\n```', '```python\n# example\n```',
                    '```python\nimport fiberfeatures\n```', '```python\ncall(\n```'):
            with self.subTest(bad=bad):
                original = '```python\nimport fiberfeatures\nfiberfeatures.run_folder("RUN")\n```'
                self.write(docs.GUIDE, page(docs.GUIDE).replace(original, bad))
                self.assertIn('D2 docs/usage.md::Your first analysis python-example', self.keys())

    def test_local_notebook_link(self):
        self.write('notebooks/example.ipynb', '{"cells": [{"cell_type": "code", "source": ["pass"]}]}')
        self.write('tools/gates_register.toml', '[[routes]]\nships = "notebook:notebooks/example.ipynb"\n')
        self.write(docs.GUIDE, page(docs.GUIDE).replace('No user-facing notebook is available.', '[Open notebook](../notebooks/example.ipynb)'))
        self.assertEqual(self.keys(), set())

    def test_declared_notebook_cannot_be_omitted(self):
        self.write('tools/gates_register.toml', '[[routes]]\nships = "notebook:notebooks/example.ipynb"\n')
        self.assertIn('D2 docs/usage.md::Your first analysis notebook-link', self.keys())

    def test_invalid_notebook_links_fail(self):
        for link in ('[Open notebook](../notebooks/missing.ipynb)', '[Open notebook](https://example.com/abc.ipynb)',
                     '[Open notebook](../notebooks/../../outside.ipynb)', '[Open notebook](../notebooks/bad.ipynb)'):
            with self.subTest(link=link):
                self.write('notebooks/bad.ipynb', '{"cells": []}')
                self.write(docs.GUIDE, page(docs.GUIDE).replace('No user-facing notebook is available.', link))
                self.assertIn('D2 docs/usage.md::Your first analysis notebook-link', self.keys())

    def test_notebook_link_and_absence_conflict(self):
        self.write('notebooks/example.ipynb', '{"cells": [{"cell_type": "code"}]}')
        self.write(docs.GUIDE, page(docs.GUIDE).replace('No user-facing notebook is available.', 'No user-facing notebook is available.\n\n[Open notebook](../notebooks/example.ipynb)'))
        self.assertIn('D2 docs/usage.md::Your first analysis notebook-link', self.keys())

    def test_invalid_route_register_fails(self):
        self.write('tools/gates_register.toml', 'routes = "invalid"\n')
        self.assertIn('D2 docs/usage.md::Your first analysis notebook-register', self.keys())

    # Regression tests from the review of PR #107 (8 December 2026).
    def test_isolated_mode_runs(self):
        import subprocess
        script = Path(__file__).resolve().parent / "gates" / "documentation.py"
        result = subprocess.run([sys.executable, "-I", str(script), str(self.root)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_utf8_bom_passes(self):
        path = self.root / docs.README
        path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
        self.assertEqual(self.keys(), set())

    def test_python_example_in_list_item_passes(self):
        original = '```python\nimport fiberfeatures\nfiberfeatures.run_folder("RUN")\n```'
        nested = '1. Run it:\n\n   ```python\n   import fiberfeatures\n   fiberfeatures.run_folder("RUN")\n   ```'
        self.write(docs.GUIDE, page(docs.GUIDE).replace(original, nested))
        self.assertEqual(self.keys(), set())

    def test_html_block_cannot_supply_heading(self):
        for tag in ("p", "center", "blockquote"):
            with self.subTest(tag=tag):
                text = page(docs.README).replace("## Limitations\n\nA real explanation.", f"<{tag}>\n## Limitations\nRaw HTML.\n</{tag}>")
                self.write(docs.README, text)
                self.assertIn("D1 README.md::Limitations missing-section", self.keys())

    def test_html_block_ends_at_blank_line(self):
        text = page(docs.README).replace("## Limitations", '<p align="center">Intro</p>\n\n## Limitations')
        self.write(docs.README, text)
        self.assertEqual(self.keys(), set())

    def test_link_must_name_a_declared_notebook(self):
        self.write('notebooks/example.ipynb', '{"cells": [{"cell_type": "code", "source": ["pass"]}]}')
        self.write('notebooks/scratch.ipynb', '{"cells": [{"cell_type": "code", "source": ["pass"]}]}')
        self.write('tools/gates_register.toml', '[[routes]]\nships = "notebook:notebooks/example.ipynb"\n')
        self.write(docs.GUIDE, page(docs.GUIDE).replace('No user-facing notebook is available.', '[Open notebook](../notebooks/scratch.ipynb)'))
        self.assertIn('D2 docs/usage.md::Your first analysis notebook-link', self.keys())

    def test_setup_py_without_pyproject(self):
        (self.root / 'pyproject.toml').unlink()
        self.write('setup.py', 'from setuptools import setup\nsetup(name="fiberfeatures")\n')
        self.assertEqual(self.keys(), set())

    def test_install_outside_installation_does_not_count(self):
        text = page(docs.GUIDE)
        install = text[text.index("```bash"):text.index("```\n", text.index("```bash") + 3) + 3]
        text = text.replace(install, "See below.").replace("## Before you start\n\nA real explanation.", "## Before you start\n\n" + install)
        self.write(docs.GUIDE, text)
        self.assertIn('D2 docs/usage.md::Installation tagged-install', self.keys())


if __name__ == "__main__":
    unittest.main()
