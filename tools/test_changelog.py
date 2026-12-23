"""The shared changelog tool, its vendoring tool and its brick templates.

Run with ``python -I -m pytest tools`` from a Spec git checkout (the vendoring tests read git
objects). Standard library only.
"""

from __future__ import annotations

import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import changelog as cl  # noqa: E402
import vendor_changelog as vc  # noqa: E402

OLD = "# Changelog\n\nIntro.\n\n## Unreleased\n\n- pending\n\n## v1.0.0 (2026-01-01)\n\n- old\n"
BRICKS = {
    # brick: (heading, date_format, the heading assemble writes for 1.2.0 on 2026-12-05)
    "CellPatcher, normalization, preprocessing": (
        "## v{version} ({date})", "%Y-%m-%d", "## v1.2.0 (2026-12-05)"),
    "MorphoEmbed, MorphoObjects, MorphoRelate, fiberfeatures": (
        "## {version} — {date}", "%Y-%m-%d", "## 1.2.0 — 2026-12-05"),
    "MorphoFeature": ("## v{version} — {date}", "%-d %B %Y", "## v1.2.0 — 5 December 2026"),
    "MorphoCoverage": ("## {version} - {date}", "%Y-%m-%d", "## 1.2.0 - 2026-12-05"),
}


class Repo:
    """A temporary repository with a changelog, a fragment folder and a pyproject table."""

    def __init__(self, table: str = "", changelog: str | None = OLD) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.folder = self.root / "changelog.d"
        self.folder.mkdir()
        (self.folder / "README.md").write_text("# fragments\n", encoding="utf-8")
        self.log = self.root / "CHANGELOG.md"
        if changelog is not None:
            self.log.write_text(changelog, encoding="utf-8")
        if table:
            text = f"[project]\nname = 'x'\n\n[tool.morphobricks.changelog]\n{table}\n"
            (self.root / "pyproject.toml").write_text(text, encoding="utf-8")

    def add(self, name: str, text: str = "- entry\n") -> Path:
        """Write one fragment."""
        path = self.folder / name
        path.write_text(text, encoding="utf-8")
        return path

    def text(self) -> str:
        """Return the changelog."""
        return self.log.read_text(encoding="utf-8")

    def remove(self) -> None:
        """Delete the repository."""
        shutil.rmtree(self.root)


class AssembleTest(unittest.TestCase):
    def repo(self, table: str = "", changelog: str | None = OLD) -> Repo:
        repo = Repo(table, changelog)
        self.addCleanup(repo.remove)
        return repo

    def test_fragments_become_a_section_below_unreleased_and_are_deleted(self) -> None:
        repo = self.repo()
        repo.add("b.fixed.md", "- fix b\n")
        repo.add("a.fixed.md", "- fix a\n")
        repo.add("c.added.md", "- add c\n")
        repo.add(".gitkeep", "")
        cl.assemble(repo.root, "v1.0.1", "2026-12-21")
        self.assertEqual(repo.text(), (
            "# Changelog\n\nIntro.\n\n## Unreleased\n\n- pending\n\n## v1.0.1 (2026-12-21)\n\n"
            "### Added\n\n- add c\n\n### Fixed\n\n- fix a\n- fix b\n\n"
            "## v1.0.0 (2026-01-01)\n\n- old\n"))
        self.assertEqual(sorted(p.name for p in repo.folder.iterdir()), [".gitkeep", "README.md"])

    def test_each_brick_heading(self) -> None:
        for brick, (heading, date_format, expected) in BRICKS.items():
            with self.subTest(brick):
                repo = self.repo(f'heading = "{heading}"\ndate_format = "{date_format}"')
                repo.add("a.changed.md")
                new = cl.assemble(repo.root, "1.2.0", "2026-12-05")
                self.assertEqual(new.splitlines()[0], expected)
                self.assertIn(expected + "\n\n### Changed\n\n- entry\n\n## v1.0.0", repo.text())

    def test_the_intro_paragraph_and_the_tag_suffix(self) -> None:
        repo = self.repo('heading = "## {version} - {date}"\ntag_suffix = " (the owner tags it)"')
        repo.add("a.fixed.md")
        cl.assemble(repo.root, "1.3.0", "2026-12-10", intro="\nPatch release: one fix.\n\n")
        self.assertIn(
            "## 1.3.0 - 2026-12-10 (the owner tags it)\n\nPatch release: one fix.\n\n"
            "### Fixed\n\n- entry\n\n## v1.0.0", repo.text())

    def test_a_heading_without_a_date_and_a_suffix_apart_read_back(self) -> None:
        repo = self.repo('heading = "## [{version}]"\ntag_suffix = " foo"')
        repo.add("a.fixed.md")
        cl.assemble(repo.root, "1.3.0", "2026-12-10")
        self.assertIn("## [1.3.0] foo\n", repo.text())
        repo.add("b.fixed.md")
        with self.assertRaisesRegex(ValueError, "1.3.0"):
            cl.assemble(repo.root, "1.3.0", "2026-12-10")

    def test_the_brick_s_kinds_and_their_order(self) -> None:
        repo = self.repo('kinds = ["breaking", "added", "fixed"]')
        repo.add("a.fixed.md", "- f\n")
        repo.add("a.breaking.md", "- b\n")
        new = cl.assemble(repo.root, "2.0.0", "2026-12-21")
        self.assertEqual(
            new, "## v2.0.0 (2026-12-21)\n\n### Breaking\n\n- b\n\n### Fixed\n\n- f\n\n")
        repo.add("a.removed.md")
        with self.assertRaisesRegex(ValueError, r"<branch-or-PR>\.<breaking\|added\|fixed>\.md"):
            cl.check(repo.root)

    def test_refused_fragments_write_nothing(self) -> None:
        for name, text, message in [
            ("x.fixes.md", "- x\n", "a fragment is"), ("x.md", "- x\n", "a fragment is"),
            ("x.fixed.txt", "- x\n", "a fragment is"), ("x.fixed.md", " \n", "is empty"),
            ("x.fixed.md", "- x\n\n## v0.9.0 (2025-01-01)\n", "is a heading"),
            ("x.fixed.md", "- x\n\n### Added\n", "is a heading"),
            ("x.fixed.md", "- x\n\n```\ncode\n", "never closed"),
        ]:
            with self.subTest(name):
                repo = self.repo()
                good, bad = repo.add("ok.added.md"), repo.add(name, text)
                with self.assertRaisesRegex(ValueError, message):
                    cl.assemble(repo.root, "1.0.1", "2026-12-21")
                self.assertEqual(repo.text(), OLD)
                self.assertTrue(good.exists() and bad.exists())

    def test_a_released_version_is_refused_but_a_longer_one_is_not(self) -> None:
        repo = self.repo(changelog="# Changelog\n\n## 1.0.1 - 2026-01-01\n\n- old\n")
        repo.add("a.added.md")
        with self.assertRaisesRegex(ValueError, "already has a 1.0.1 section"):
            cl.assemble(repo.root, "1.0.1", "2026-12-21")
        cl.assemble(repo.root, "1.0.10", "2026-12-21")
        self.assertTrue(repo.text().startswith("# Changelog\n\n## v1.0.10 (2026-12-21)\n"))

    def test_a_missing_changelog_is_created_and_a_bare_one_appended_to(self) -> None:
        repo = self.repo(changelog=None)
        repo.add("a.added.md")
        cl.assemble(repo.root, "1.0.0", "2026-12-21")
        self.assertEqual(
            repo.text(), "# Changelog\n\n## v1.0.0 (2026-12-21)\n\n### Added\n\n- entry\n\n")
        repo = self.repo(changelog="# Changelog\nNo release yet.")
        repo.add("a.added.md")
        cl.assemble(repo.root, "1.0.0", "2026-12-21")
        self.assertTrue(repo.text().startswith("# Changelog\nNo release yet.\n\n## v1.0.0 ("))

    def test_bad_arguments_are_refused(self) -> None:
        repo = self.repo()
        with self.assertRaisesRegex(ValueError, "no fragments"):
            cl.assemble(repo.root, "1.0.1", "2026-12-21")
        repo.add("a.added.md")
        for version, date, message in [
            ("1.0.1", "21.12.2026", "YYYY-MM-DD"), ("1.0.1", "2026-13-01", "month"),
            ("next", "2026-12-21", "is like 1.2.3"), ("1abc", "2026-12-21", "is like 1.2.3"),
            ("1..2", "2026-12-21", "is like 1.2.3"), ("1.0.1\n", "2026-12-21", "is like 1.2.3"),
            ("0.9.9", "2026-12-21", "older than CHANGELOG.md's newest, 1.0.0"),
            ("1.0.0rc1", "2026-12-21", "older than"),
            ("1.0", "2026-12-21", "already has a 1.0 section"),
        ]:
            with self.subTest(version=version, date=date):
                with self.assertRaisesRegex(ValueError, message):
                    cl.assemble(repo.root, version, date)
        self.assertEqual(repo.text(), OLD)

    def test_bad_configuration_is_refused(self) -> None:
        for table, message in [
            ('headng = "## {version}"', "unknown keys: headng"),
            ('heading = "# {version}"', "starts with '## '"),
            ('heading = "## {date}"', "holds {version}"),
            ('heading = "## {version} {when}"', "not \\['version', 'when'\\]"),
            ('heading = "## Release {version}"', "starts with '## ', then"),
            ('heading = "## {version}.final"', "starts with '## ', then"),
            ('tag_suffix = "\\n## 9.9.9"', "are one line"),
            ('heading = "## v{version}"\ntag_suffix = "foo"', "does not read back"),
            ('heading = "## v{version}{date}"', "does not read back"),
            ('heading = "## v{version} {}"', "may use {version} and {date} only"),
            ("kinds = []", "non-empty"), ('kinds = ["Added"]', "lower-case"),
            ('kinds = "added"', "must be a list"), ("file = 3", "file must be a string"),
        ]:
            with self.subTest(table):
                repo = self.repo(table)
                with self.assertRaisesRegex(ValueError, message):
                    cl.check(repo.root)

    def test_headings_in_code_and_fences_in_fragments_are_not_sections(self) -> None:
        log = "# Changelog\n\n```\n## v1.1.0 (example)\n```\n\n## v1.0.0 (2026-01-01)\n\n- old\n"
        repo = self.repo(changelog=log)
        repo.add("a.fixed.md", "- see:\n\n  ```toml\n# a comment\n  ```\n- `#1`, #2\n")
        cl.assemble(repo.root, "1.1.0", "2026-12-21")
        self.assertIn("(example)\n```\n\n## v1.1.0 (2026-12-21)\n\n### Fixed\n", repo.text())
        self.assertEqual([v for _, v in cl.released(repo.text())], ["1.1.0", "1.0.0"])
        repo = self.repo(changelog="# Changelog\n\n```\n## v1.0.0 (example)\n")
        repo.add("a.fixed.md")
        with self.assertRaisesRegex(ValueError, "CHANGELOG.md: a code block is never closed"):
            cl.assemble(repo.root, "1.1.0", "2026-12-21")

    def test_the_intro_may_not_open_a_section(self) -> None:
        repo = self.repo()
        repo.add("a.fixed.md")
        with self.assertRaisesRegex(ValueError, "the intro: '## 0.1.0' is a heading"):
            cl.assemble(repo.root, "1.1.0", "2026-12-21", intro="Text.\n\n## 0.1.0\n")
        self.assertEqual(repo.text(), OLD)

    def test_versions_are_ordered(self) -> None:
        ordered = ["0.9", "1.0a1", "1.0b1", "1.0rc1", "1.0rc2", "1.0", "1.0.1", "1.0.10"]
        self.assertEqual(sorted(reversed(ordered), key=cl.version_key), ordered)
        self.assertEqual(cl.version_key("1.0"), cl.version_key("1.0.0"))

    def test_a_linked_fragment_is_refused(self) -> None:
        repo = self.repo()
        outside = repo.root / "outside.txt"
        outside.write_text("- not a fragment\n", encoding="utf-8")
        try:
            (repo.folder / "a.fixed.md").symlink_to(outside)
        except OSError as exc:  # Windows without the right to make links
            self.skipTest(str(exc))
        with self.assertRaisesRegex(ValueError, "not a link"):
            cl.check(repo.root)

    def test_a_failed_write_leaves_the_changelog_and_the_fragments(self) -> None:
        repo = self.repo()
        fragment = repo.add("a.fixed.md")
        repo.log.chmod(0o640)
        mode = repo.log.stat().st_mode
        write = Path.write_text

        def half(path: Path, text: str, **options: object) -> int:
            write(path, text[:5], **options)
            raise OSError("disk full")

        for target, name, effect in [(Path, "write_text", half), (cl.os, "replace", OSError("no"))]:
            with self.subTest(name), mock.patch.object(target, name, autospec=name == "write_text",
                                                       side_effect=effect):
                with self.assertRaises(OSError):
                    cl.assemble(repo.root, "1.0.1", "2026-12-21")
            self.assertEqual(repo.text(), OLD)
            self.assertTrue(fragment.exists())
            names = sorted(p.name for p in repo.root.iterdir())
            self.assertEqual(names, ["CHANGELOG.md", "changelog.d"])
        cl.assemble(repo.root, "1.0.1", "2026-12-21")
        self.assertEqual(repo.log.stat().st_mode, mode)

    def test_an_interrupted_deletion_names_what_the_changelog_holds(self) -> None:
        repo = self.repo()
        for name in "abc":
            repo.add(f"{name}.fixed.md", f"- fix {name}\n")
        unlink = Path.unlink

        def busy(path: Path, **options: object) -> None:
            if path.name == "b.fixed.md":
                raise OSError("busy")
            unlink(path, **options)

        with mock.patch.object(Path, "unlink", autospec=True, side_effect=busy):
            with self.assertRaisesRegex(ValueError, r"is written; delete .*: b.fixed.md \(busy\)$"):
                cl.assemble(repo.root, "1.0.1", "2026-12-21")
        repo.add("new.fixed.md", "- fix\n")  # part of an assembled line, but not itself released
        written = repo.text()
        with self.assertRaisesRegex(ValueError, "1.0.1 section; it holds b.fixed.md \\(an"):
            cl.assemble(repo.root, "1.0.1", "2026-12-21")
        self.assertEqual(repo.text(), written)
        left = sorted(p.name for p in repo.folder.iterdir())
        self.assertEqual(left, ["README.md", "b.fixed.md", "new.fixed.md"])

    def test_file_and_dir_are_configurable(self) -> None:
        repo = self.repo('file = "docs/HISTORY.md"\ndir = "news"')
        (repo.root / "news").mkdir()
        (repo.root / "docs").mkdir()
        (repo.root / "news" / "a.added.md").write_text("- a\n", encoding="utf-8")
        cl.assemble(repo.root, "1.0.0", "2026-12-21")
        self.assertIn("### Added\n\n- a\n", (repo.root / "docs" / "HISTORY.md").read_text("utf-8"))

    def test_dates_are_the_same_on_every_platform(self) -> None:
        self.assertEqual(cl.format_date("2026-03-07", "%-d %B %Y"), "7 March 2026")
        self.assertEqual(
            cl.format_date("2026-03-07", "%d %b %Y, %-m/%-d, 100%%"), "07 Mar 2026, 3/7, 100%")


class CommandLineTest(unittest.TestCase):
    def run_main(self, *argv: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cl.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_check_assemble_and_exit_codes(self) -> None:
        repo = Repo()
        self.addCleanup(repo.remove)
        root = str(repo.root)
        self.assertEqual(self.run_main("--root", root, "check"), (0, "no fragments\n", ""))
        repo.add("pr-1.fixed.md")
        repo.add("pr-1.added.md")
        self.assertEqual(
            self.run_main("--root", root, "check")[1],
            "added: pr-1.added.md\nfixed: pr-1.fixed.md\n",
        )
        intro = repo.root / "intro.txt"
        intro.write_text("Minor release.\n", encoding="utf-8")
        code, out, _ = self.run_main(
            "--root", root, "assemble", "1.1.0", "2026-12-21", "--intro-file", str(intro))
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("## v1.1.0 (2026-12-21)\n\nMinor release.\n\n### Added\n"))
        code, _, err = self.run_main("--root", root, "assemble", "1.2.0", "2026-12-21")
        self.assertEqual((code, err), (1, f"error: no fragments in {repo.folder}\n"))


class VendorChangelogTest(unittest.TestCase):
    """``vendor_changelog.py`` and ``brick_templates/test_changelog_pin.py`` against a brick."""

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        (self.root / "tools").mkdir()
        (self.root / "tests").mkdir()
        shutil.copytree(TOOLS / "brick_templates" / "changelog.d", self.root / "changelog.d")
        self.spec = TOOLS.parent

    def template(self) -> dict:
        """Install the pin-test template in the brick; return its namespace."""
        test = self.root / "tests" / "test_changelog_pin.py"
        shutil.copy(TOOLS / "brick_templates" / "test_changelog_pin.py", test)
        namespace = {"__file__": str(test), "__name__": "pin_test"}
        exec(compile(test.read_text("utf-8"), str(test), "exec"), namespace)
        return namespace

    def test_vendor_check_and_the_template_kill_a_tampered_copy(self) -> None:
        module, blob = vc.vendor(self.spec, self.root, "HEAD")
        self.assertEqual(module, self.root / "tools" / "changelog.py")
        self.assertEqual(vc.check(self.spec, self.root), [])
        self.assertEqual(vc.main(["--into", str(self.root), "--check"]), 0)
        pin = (self.root / "tools" / "changelog.PIN").read_text("utf-8")
        self.assertIn(f'blob = "{blob}"\n', pin)
        self.assertIn('source = "tools/changelog.py"\n', pin)
        tests = self.template()
        tests["test_the_vendored_changelog_tool_is_the_pinned_copy"]()  # passes
        tests["test_the_configuration_and_the_fragments_are_accepted"]()  # passes
        module.write_bytes(module.read_bytes().replace(b"KINDS = (", b"KINDS = ('x', ", 1))
        self.assertIn("differs from the blob", " ".join(vc.check(self.spec, self.root)))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(vc.main(["--into", str(self.root), "--check"]), 1)
        with self.assertRaisesRegex(AssertionError, "re-vendor, never edit"):
            tests["test_the_vendored_changelog_tool_is_the_pinned_copy"]()

    def test_a_tampered_pin_or_a_missing_copy_is_named(self) -> None:
        vc.vendor(self.spec, self.root, "HEAD")
        pin = self.root / "tools" / "changelog.PIN"
        pin.write_text(pin.read_text("utf-8").replace("# The", "# the"), encoding="utf-8")
        self.assertEqual(
            vc.check(self.spec, self.root),
            ["changelog.PIN is not what the Spec's vendor tool writes"],
        )
        text = pin.read_text("utf-8").replace('commit = "', 'commit = "0')
        pin.write_text(text, encoding="utf-8")
        self.assertIn("not in the Spec checkout", " ".join(vc.check(self.spec, self.root)))
        (self.root / "tools" / "changelog.py").unlink()
        missing = f"missing changelog.py or changelog.PIN in {self.root / 'tools'}"
        self.assertEqual(vc.check(self.spec, self.root), [missing])

    def test_crlf_checkouts_still_match(self) -> None:
        module, _ = vc.vendor(self.spec, self.root, "HEAD")
        module.write_bytes(module.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(vc.check(self.spec, self.root), [])
        self.template()["test_the_vendored_changelog_tool_is_the_pinned_copy"]()

    def test_the_template_refuses_a_misnamed_fragment(self) -> None:
        vc.vendor(self.spec, self.root, "HEAD")
        (self.root / "changelog.d" / "oops.md").write_text("- x\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "a fragment is"):
            self.template()["test_the_configuration_and_the_fragments_are_accepted"]()

    def test_a_brick_without_a_tools_folder_is_an_error(self) -> None:
        (self.root / "tools").rmdir()
        with self.assertRaises(vc.VendorError):
            vc.vendor(self.spec, self.root, "HEAD")


if __name__ == "__main__":
    unittest.main()
