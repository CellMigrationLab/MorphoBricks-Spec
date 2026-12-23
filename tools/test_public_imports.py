"""Self-tests of ``tools/public_imports.py`` (GR1: cross-brick imports go through public API).

Every test builds small bricks (fixture packages) in a throwaway folder; none reads a real brick.
Run with ``python -I -m pytest tools`` or ``python -I -m unittest discover -s tools``.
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

sys.path.insert(0, str(Path(__file__).resolve().parent))

import public_imports  # noqa: E402

HOME_INIT = """\
from .api import run, Settings
from . import entry_errors

__all__ = ["run", "Settings", "entry_errors", "make"]

def make():
    return 1
"""

API = """\
class Settings:
    _cache = None
    public_member = 1

def run():
    return 1

def helper():
    return 2

def _hidden():
    return 3
"""


class Fixture(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="gr1_")).resolve()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.write("home/src/homepkg/__init__.py", HOME_INIT)
        self.write("home/src/homepkg/api.py", API)
        self.write("home/src/homepkg/entry_errors.py",
                   "__all__ = ['InvalidSetting']\nclass InvalidSetting(Exception):\n    pass\n"
                   "def entry_setting_invalid():\n    pass\n")
        self.write("home/src/homepkg/_private_mod.py", "def tool():\n    pass\n")
        self.write("home/src/homepkg/sub/__init__.py", "")
        self.write("home/src/homepkg/sub/deep.py", "VALUE = 1\n")
        self.write("user/src/userpkg/__init__.py", "__all__ = []\n")

    def write(self, name: str, text: str) -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(text), encoding="utf-8")
        return path

    def user(self, text: str, name: str = "src/userpkg/mod.py") -> None:
        self.write(f"user/{name}", text)

    def uses(self) -> list[public_imports.Use]:
        uses, errors, _ = public_imports.check([self.root / "home", self.root / "user"])
        self.assertEqual(errors, [])
        return uses

    def targets(self, **flags) -> list[str]:
        return [u.target for u in self.uses()
                if all(getattr(u, key) == value for key, value in flags.items())]

    def run_main(self, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = public_imports.main([str(self.root / "home"), str(self.root / "user"), *args])
        return code, out.getvalue(), err.getvalue()


class PrivateNames(Fixture):
    def test_public_top_level_import_passes(self) -> None:
        self.user("from homepkg import run, Settings\n")
        uses = self.uses()
        self.assertEqual([(u.target, u.private, u.in_all) for u in uses],
                         [("homepkg.Settings", False, True), ("homepkg.run", False, True)])
        self.assertEqual(self.run_main()[0], 0)

    def test_private_name_fails(self) -> None:
        self.user("from homepkg.api import _hidden\n")
        self.assertEqual(self.targets(private=True), ["homepkg.api._hidden"])
        code, out, _ = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("PRIVATE user/src/userpkg/mod.py:1: homepkg.api._hidden", out)

    def test_private_module_fails(self) -> None:
        self.user("from homepkg._private_mod import tool\nimport homepkg._private_mod as pm\n"
                  "from homepkg import _private_mod\n")
        self.assertEqual(self.targets(private=True),
                         ["homepkg._private_mod.tool", "homepkg._private_mod", "homepkg._private_mod"])

    def test_private_attribute_of_an_imported_module_fails(self) -> None:
        self.user("import homepkg.api as api\n\napi._hidden()\napi.run()\n")
        self.assertEqual(self.targets(private=True), ["homepkg.api._hidden"])
        self.assertEqual(self.targets(kind="attribute"), ["homepkg.api._hidden", "homepkg.api.run"])

    def test_attribute_chain_through_submodules(self) -> None:
        self.user("import homepkg\n\nhomepkg.sub.deep.VALUE\nhomepkg.api._hidden\n")
        uses = self.uses()
        self.assertEqual([(u.kind, u.module, u.name) for u in uses if u.kind == "attribute"],
                         [("attribute", "homepkg.sub.deep", "VALUE"), ("attribute", "homepkg.api", "_hidden")])

    def test_monkeypatching_a_private_function_fails(self) -> None:
        self.user("import homepkg.api as m\n\ndef test(x):\n    m._hidden = x\n", "tests/test_a.py")
        self.assertEqual(self.targets(private=True), ["homepkg.api._hidden"])

    def test_private_member_of_an_imported_class_fails(self) -> None:
        self.user("from homepkg import Settings\n\nSettings._cache\nSettings.public_member\n")
        self.assertEqual(self.targets(private=True), ["homepkg.Settings._cache"])
        self.assertEqual(self.targets(kind="member"), ["homepkg.Settings._cache"])

    def test_a_private_part_deeper_in_a_chain_is_found(self) -> None:
        self.user("import homepkg\nfrom homepkg import Settings\n\nhomepkg.Settings.a._deep\n"
                  "Settings.a.b._deep\nhomepkg._private_mod\n")
        self.assertEqual(self.targets(private=True), [
            "homepkg.Settings.a._deep", "homepkg.Settings.a.b._deep", "homepkg._private_mod"])

    def test_getattr_with_a_constant_name_is_an_attribute(self) -> None:
        self.user("import homepkg.api as api\n\ngetattr(api, '_hidden')\ngetattr(api, 'run')\n"
                  "getattr(api, name)\ngetattr(api.Settings, '_cache', None)\n")
        self.assertEqual(self.targets(private=True),
                         ["homepkg.api._hidden", "homepkg.api.Settings._cache"])
        self.assertEqual(len(self.targets(kind="attribute")), 3)

    def test_a_parameter_with_the_module_s_name_is_not_the_module(self) -> None:
        self.user("import homepkg.api as api\n\ndef f(api):\n    return api._hidden\n\n"
                  "g = lambda *api: api._hidden\n\ndef h(x=api._hidden):\n    return x\n")
        self.assertEqual([u.line for u in self.uses() if u.private], ["8"])  # the default value

    def test_dunder_is_not_private(self) -> None:
        self.write("home/src/homepkg/__init__.py", HOME_INIT + "__version__ = '1'\n")
        self.user("from homepkg import __version__\n")
        (use,) = self.uses()
        self.assertEqual((use.private, use.in_all), (False, None))

    def test_import_module_with_a_constant(self) -> None:
        self.user("import importlib\nimportlib.import_module('homepkg._private_mod')\n")
        self.assertEqual(self.targets(kind="import_module", private=True), ["homepkg._private_mod"])

    def test_import_module_by_another_name_and_a_function_that_is_not_it(self) -> None:
        self.user("from importlib import import_module as load\nload('homepkg._private_mod')\n")
        self.user("def import_module(name):\n    return name\nimport_module('homepkg._private_mod')\n",
                  "tests/test_a.py")
        (use,) = self.uses()
        self.assertEqual((use.file, use.private), ("src/userpkg/mod.py", True))

    def test_notebook_cells_are_read_with_magics(self) -> None:
        cells = [{"cell_type": "markdown", "source": ["from homepkg.api import _hidden"]},
                 {"cell_type": "code", "source": ["if True:\n", "    !pip install x\n",
                                                  "%matplotlib inline\n", "from homepkg.api import _hidden\n"]}]
        self.user(json.dumps({"cells": cells}), "notebooks/a.ipynb")
        (use,) = self.uses()
        self.assertEqual((use.file, use.line, use.private), ("notebooks/a.ipynb", "cell 2, line 4", True))

    def test_own_package_and_relative_imports_are_not_cross_brick(self) -> None:
        self.user("from userpkg import _x\nfrom . import _y\nfrom ._z import w\nfrom .homepkg import _v\n"
                  "import importlib\nimportlib.import_module('userpkg._w')\n")
        self.write("user/src/userpkg/homepkg/__init__.py", "_v = 1\n")
        self.write("home/src/homepkg/other.py", "from homepkg.api import _hidden\n")
        self.assertEqual(self.uses(), [])

    def test_unknown_packages_are_ignored(self) -> None:
        self.user("import numpy._core\nfrom os import _exit\n")
        self.assertEqual(self.uses(), [])

    def test_entry_point_hook_with_a_private_target_fails(self) -> None:
        self.write("user/pyproject.toml", '[project]\nname = "user"\n\n'
                   '[project.entry-points."homepkg.providers"]\nuser = "userpkg._prov:create"\n'
                   '[project.scripts]\nuser = "userpkg._cli:main"\n')
        self.write("user/src/userpkg/_prov.py", "def create():\n    pass\n")
        (use,) = self.uses()
        self.assertEqual((use.importer, use.home, use.kind, use.target, use.private, use.in_all, use.line),
                         ("home", "user", "entry-point", "userpkg._prov.create", True, None, "5"))

    def test_entry_point_hook_with_a_public_target_passes(self) -> None:
        self.write("user/pyproject.toml", '[project]\nname = "user"\n\n'
                   '[project.entry-points."homepkg.providers"]\nuser = "userpkg.prov:create"\n')
        self.write("user/src/userpkg/prov.py", "def create():\n    pass\n")
        (use,) = self.uses()
        self.assertEqual((use.private, use.resolved), (False, True))


class DeclaredApi(Fixture):
    def test_submodule_name_missing_from_all_is_reported_not_failed(self) -> None:
        self.user("from homepkg.api import helper, run\nfrom homepkg.entry_errors import entry_setting_invalid\n")
        self.assertEqual(self.targets(in_all=False),
                         ["homepkg.api.helper", "homepkg.entry_errors.entry_setting_invalid"])
        code, out, _ = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("NOT-IN-__all__ home: helper  (from homepkg.api) x1", out)
        self.assertEqual(public_imports.missing_from_all(self.uses())["home"]["helper  (from homepkg.api)"], 1)

    def test_a_name_of_a_declared_public_submodule_is_declared(self) -> None:
        self.write("home/src/homepkg/api.py", "__all__ = ['helper']\n" + API)
        self.write("home/src/homepkg/sub/deep.py", "__all__ = ['VALUE']\nVALUE = 1\n")
        self.write("home/src/homepkg/__init__.py", HOME_INIT.replace('"make"]', '"make", "sub"]'))
        self.user("from homepkg.entry_errors import InvalidSetting, entry_setting_invalid\n"
                  "from homepkg.api import helper\nfrom homepkg.sub.deep import VALUE\n")
        self.assertEqual([(u.target, u.in_all) for u in self.uses()],
                         [("homepkg.entry_errors.InvalidSetting", True),
                          ("homepkg.entry_errors.entry_setting_invalid", False),
                          ("homepkg.api.helper", False),  # api is not in the package's __all__
                          ("homepkg.sub.deep.VALUE", False)])  # only a direct submodule

    def test_submodule_listed_in_all_is_declared(self) -> None:
        self.user("from homepkg import entry_errors, sub\nimport homepkg.sub.deep\n")
        self.assertEqual([(u.target, u.in_all) for u in self.uses()],
                         [("homepkg.entry_errors", True), ("homepkg.sub", False),
                          ("homepkg.sub.deep", False)])

    def test_only_a_direct_submodule_can_be_declared(self) -> None:
        self.write("home/src/homepkg/__init__.py", "from . import sub\n__all__ = ['sub', 'deep']\n")
        self.user("from homepkg import sub\nimport homepkg.sub.deep\n")
        self.assertEqual([(u.target, u.in_all) for u in self.uses()],
                         [("homepkg.sub", True), ("homepkg.sub.deep", False)])

    def test_star_import_respects_all(self) -> None:
        self.user("from homepkg import *\n")
        self.assertEqual([(u.target, u.in_all, u.private) for u in self.uses()], [("homepkg.*", True, False)])

    def test_all_built_with_augmented_assignment_and_extend(self) -> None:
        self.write("home/src/homepkg/__init__.py",
                   "__all__ = ['a']\n__all__ += ['b']\n__all__.extend(['c'])\n__all__.append('d')\n"
                   "a = b = c = d = e = 1\n")
        self.user("from homepkg import a, b, c, d, e\n")
        self.assertEqual(self.targets(in_all=False), ["homepkg.e"])

    def test_all_extended_dynamically_is_unknown(self) -> None:
        self.write("home/src/homepkg/__init__.py", "NAMES = ['b']\n__all__ = ['a']\n__all__ += NAMES\na = b = 1\n")
        self.user("from homepkg import a, b\n")
        self.assertEqual([u.in_all for u in self.uses()], [None, None])

    def test_dynamic_all_is_unknown_and_noted(self) -> None:
        self.write("home/src/homepkg/__init__.py", "__all__ = sorted(['a'])\na = 1\n")
        self.user("from homepkg import a\n")
        (use,) = self.uses()
        self.assertIsNone(use.in_all)
        notes = public_imports.check([self.root / "home", self.root / "user"])[2]
        self.assertIn("home: package homepkg has no static __all__; 'in __all__' is unknown for its names",
                      notes)

    def test_unresolved_name_is_reported(self) -> None:
        self.user("from homepkg.api import gone\nfrom homepkg import entry_errors\n")
        self.assertEqual(self.targets(resolved=False), ["homepkg.api.gone"])
        code, out, _ = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("UNRESOLVED user/src/userpkg/mod.py:1: homepkg.api.gone (home)", out)

    def test_module_getattr_makes_names_unknown(self) -> None:
        self.write("home/src/homepkg/__init__.py", "__all__ = ['lazy']\ndef __getattr__(n):\n    return 1\n")
        self.user("from homepkg import lazy\n")
        (use,) = self.uses()
        self.assertEqual((use.in_all, use.resolved), (True, None))


class Reports(Fixture):
    def test_markdown_has_pair_counts_and_rows(self) -> None:
        self.user("from homepkg.api import _hidden, helper, run\n")
        code, out, _ = self.run_main("--format", "markdown")
        self.assertEqual(code, 1)
        self.assertIn("| user | home | 3 | 1 | 1 | 1 |", out)
        self.assertIn("| user:`src/userpkg/mod.py:1` | from | `homepkg.api._hidden` | home | **yes** | **no** | yes |",
                      out)

    def test_markdown_lists_the_files_it_could_not_read(self) -> None:
        self.user("def broken(:\n")
        code, out, _ = self.run_main("--format", "markdown")
        self.assertEqual(code, 1)
        self.assertIn("- **Error:** user/src/userpkg/mod.py: does not parse (SyntaxError)\n", out)

    def test_json_lists_every_use(self) -> None:
        self.user("from homepkg import run\n")
        code, out, _ = self.run_main("--format", "json")
        data = json.loads(out)
        self.assertEqual((code, data["schema"], data["uses"][0]["target"]), (0, 1, "homepkg.run"))

    def test_unparsable_python_fails(self) -> None:
        self.user("def broken(:\n")
        code, out, _ = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("ERROR user/src/userpkg/mod.py: does not parse", out)

    def test_flat_layout_and_skipped_folders(self) -> None:
        self.write("flat/flatpkg/__init__.py", "__all__ = []\n")
        self.write("flat/tests/__init__.py", "")
        self.write("flat/.venv/lib/x.py", "from homepkg.api import _hidden\n")
        self.write("flat/build/x.py", "from homepkg.api import _hidden\n")
        uses, errors, _ = public_imports.check([self.root / "home", self.root / "flat"])
        self.assertEqual((uses, errors), ([], []))

    def test_unusable_input_exits_2(self) -> None:
        (self.root / "empty").mkdir()
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(public_imports.main([str(self.root / "home"), str(self.root / "empty")]), 2)
            self.assertEqual(public_imports.main([str(self.root / "home")]), 2)
        self.assertIn("no package", err.getvalue())
        self.assertIn("at least two bricks", err.getvalue())

    def test_one_package_in_two_bricks_exits_2(self) -> None:
        self.write("copy/src/homepkg/__init__.py", "")
        with redirect_stderr(io.StringIO()):
            self.assertEqual(public_imports.main([str(self.root / "home"), str(self.root / "copy")]), 2)


class RemovedSince(Fixture):
    """ADR 0018 check 2: a warning when a release removes a name another brick's package uses."""

    def setUp(self) -> None:
        super().setUp()
        for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@example.invalid",
                                                     "commit", "-q", "-m", "x"], ["tag", "v1"]):
            subprocess.run(["git", "-C", str(self.root / "home"), *args], check=True, capture_output=True)

    def removed(self, *args: str) -> str:
        code, out, _ = self.run_main("--removed-since", "v1", *args)
        self.assertEqual(code, 0)  # it warns, it never blocks
        return out

    def test_a_removed_name_is_reported_and_a_kept_one_is_not(self) -> None:
        self.user("from homepkg.api import helper, run\n")
        self.write("home/src/homepkg/api.py", API.replace("def helper():", "def renamed():"))
        out = self.removed()
        self.assertIn("REMOVED homepkg.api.helper: used by user/src/userpkg/mod.py:1", out)
        self.assertNotIn("REMOVED homepkg.api.run", out)
        self.assertIn("| `homepkg.api.helper` | user:`src/userpkg/mod.py:1` |", self.removed("--format", "markdown"))
        self.assertEqual([u["target"] for u in json.loads(self.removed("--format", "json"))["removed"]],
                         ["homepkg.api.helper"])

    def test_nothing_removed(self) -> None:
        self.user("from homepkg.api import helper, _hidden\n")  # private, but still there
        self.assertNotIn("REMOVED", self.removed())

    def test_a_name_that_was_already_missing_is_not_news(self) -> None:
        self.user("from homepkg.api import never_there\n")
        self.assertNotIn("REMOVED", self.removed())

    def test_a_removed_module_and_a_removed_package(self) -> None:
        self.user("from homepkg.sub.deep import VALUE\nimport homepkg\n")
        (self.root / "home/src/homepkg/sub/deep.py").unlink()
        out = self.removed()
        self.assertIn("homepkg.sub.deep", out)
        self.assertNotIn("mod.py:2", out)
        (self.root / "home/src/homepkg").rename(self.root / "home/src/newpkg")
        self.assertIn("mod.py:2", self.removed())

    def test_the_user_s_tests_do_not_count(self) -> None:
        self.user("from homepkg.api import helper\n", "tests/test_x.py")
        self.write("home/src/homepkg/api.py", API.replace("def helper():", "def renamed():"))
        self.assertNotIn("REMOVED", self.removed())

    def test_a_file_that_does_not_parse_is_named(self) -> None:
        self.user("def broken(:\n")
        self.assertIn("ERROR user/src/userpkg/mod.py", self.removed())

    def test_an_unknown_revision_exits_2(self) -> None:
        code, _, err = self.run_main("--removed-since", "v9")
        self.assertEqual(code, 2)
        self.assertIn("v9", err)


class FindPackages(unittest.TestCase):
    def test_a_file_list_follows_the_folder_rule(self):
        files = ["src/home/__init__.py", "src/home/sub/__init__.py", "src/1bad/__init__.py",
                 "tests/__init__.py", "home/__init__.py", "README.md"]
        root = Path("brick")
        self.assertEqual(public_imports.find_packages(root, files), {"home": root / "src/home"})
        # no src/ package: the root-level rule, which skips tests/, docs/ and the like
        self.assertEqual(public_imports.find_packages(root, ["tests/__init__.py", "pkg/__init__.py"]),
                         {"pkg": root / "pkg"})
        self.assertEqual(public_imports.find_packages(root, ["README.md"]), {})


if __name__ == "__main__":
    unittest.main()
