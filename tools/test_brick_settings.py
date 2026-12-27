"""ADR 0011: the reference brick-settings module. Run with ``python -I -m pytest tools``.

The defaults file below mixes the shapes of the two bricks that first shipped settings files on
29 November 2026: per-model sections (MorphoEmbed) and per-unit sections with c04 (fiberfeatures).
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_SPEC = importlib.util.spec_from_file_location(
    "brick_settings", Path(__file__).resolve().parent / "brick_settings.py"
)
bs = importlib.util.module_from_spec(_SPEC)
sys.modules["brick_settings"] = bs  # a dataclass needs its module registered
_SPEC.loader.exec_module(bs)

DEFAULTS = """
settings_version = 1

[common.device]
default = "cpu"
unit = ""
help = "Compute device: cpu or cuda."

[common.batch_size]
default = 16
unit = "1"
help = "Crops per batch."

[common.nematic_sigma]
unit = "length_unit"
help = "Smoothing of the local nematic order; off when absent."

[common.cellpatcher]
default = {apply_mask = false, mask_fill_value = 0}
unit = ""
help = "CellPatcher crop settings."

[cell_dino_vitl16_hpa_sc.model_channels]
default = {}
unit = ""
help = "Your channel for each model channel (free-form mapping)."

[cell_dino_vitl16_hpa_sc.cellpatcher]
default = {apply_mask = true, mask_fill_value = 0}
unit = ""
help = "The model was trained on masked cells."

[um.scales]
default = [0.5, 1.0]
unit = "um"
help = "Ridge scales (owner decision c04, 29 Nov 2026)."
"""


class BrickSettingsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.defaults = bs.read_defaults(bs.tomllib.loads(DEFAULTS))
        self.tmp = Path(tempfile.mkdtemp())

    def test_defaults_are_read_with_unit_help_and_off_settings(self) -> None:
        entry = self.defaults["common"]["batch_size"]
        self.assertEqual((entry.default, entry.unit, entry.has_default), (16, "1", True))
        self.assertFalse(self.defaults["common"]["nematic_sigma"].has_default)
        settings = bs.default_settings(self.defaults)
        self.assertNotIn("nematic_sigma", settings["common"])
        self.assertEqual(settings["um"]["scales"], [0.5, 1.0])

    def test_a_partial_file_merges_and_request_parameters_overlay_the_section(self) -> None:
        path = self.tmp / "mine.toml"
        path.write_text(
            'settings_version = 1\n[common]\ndevice = "cuda"\nnematic_sigma = 2.0\n'
            "[cell_dino_vitl16_hpa_sc]\n"
            'model_channels = {nucleus = "Dapi", protein = "VECAD"}\n'
            "cellpatcher = {mask_fill_value = 1}\n",
            encoding="utf-8",
        )
        settings = bs.load_settings(path, self.defaults, sections=[])
        params = bs.request_parameters(settings, "cell_dino_vitl16_hpa_sc")
        self.assertEqual(params["device"], "cuda")
        self.assertEqual(params["batch_size"], 16)
        self.assertEqual(params["nematic_sigma"], 2.0)
        self.assertEqual(params["cellpatcher"], {"apply_mask": True, "mask_fill_value": 1})
        self.assertEqual(params["model_channels"], {"nucleus": "Dapi", "protein": "VECAD"})
        self.assertNotIn("um", settings)  # only common and the sections the file sets

    def test_load_modify_run_the_three_verbs(self) -> None:
        settings = bs.load_settings({}, self.defaults, sections=[])  # load: the defaults
        changed = bs.update_settings(  # modify
            settings,
            {"common": {"device": "cuda"}, "um": {"scales": [0.75, 1.5]}},
            self.defaults,
        )
        self.assertEqual(settings["common"]["device"], "cpu")  # the input is not changed
        self.assertEqual(bs.request_parameters(changed, "um")["scales"], [0.75, 1.5])  # run
        self.assertEqual(bs.request_parameters(changed, "um")["device"], "cuda")
        with self.assertRaisesRegex(bs.SettingsError, "common.devise is not a setting"):
            bs.update_settings(changed, {"common": {"devise": "x"}}, self.defaults)

    def test_set_values_checks_keys_but_adds_no_default(self) -> None:
        values = bs.set_values({"common": {"device": "cuda"}}, self.defaults)
        self.assertEqual(values, {"common": {"device": "cuda"}})
        with self.assertRaisesRegex(bs.SettingsError, "common.devise is not a setting"):
            bs.set_values({"common": {"devise": "cuda"}}, self.defaults)

    def test_bytes_that_are_not_utf_8_and_a_date_in_json_are_settings_errors(self) -> None:
        folder = Path(tempfile.mkdtemp())
        (folder / "s.toml").write_bytes(b"\xff\xfe[common]")
        with self.assertRaisesRegex(bs.SettingsError, "s.toml cannot be read"):
            bs.load_settings(folder / "s.toml", self.defaults)
        with self.assertRaisesRegex(bs.SettingsError, "cannot be written"):
            bs.save_settings({"common": bs.tomllib.loads("d = 2026-01-01")}, folder / "s.json")
        self.assertFalse((folder / "s.json").exists())

    def test_a_file_with_any_line_ending_reads_the_same(self) -> None:
        path = Path(tempfile.mkdtemp()) / "s.toml"
        for end in (b"\n", b"\r\n", b"\r"):
            with self.subTest(end=end):
                path.write_bytes(end.join([b"[common]", b'device = """a', b'b"""', b""]))
                loaded = bs.load_settings(path, self.defaults, [])
                self.assertEqual(loaded["common"]["device"], "a\nb")

    def test_unknown_sections_keys_and_nested_keys_are_refused(self) -> None:
        for bad, word in [
            ({"commn": {"device": "cuda"}}, "unknown sections"),
            ({"common": {"devise": "cuda"}}, "common.devise is not a setting"),
            ({"common": {"cellpatcher": {"apply_mask_": True}}}, "not a known key"),
            ({"settings_version": 2}, "settings_version 2"),
            ({"common": "cuda"}, "must be a section"),
        ]:
            with self.subTest(bad=bad), self.assertRaisesRegex(bs.SettingsError, word):
                bs.load_settings(bad, self.defaults)

    def test_bad_defaults_files_are_refused(self) -> None:
        for bad, word in [
            ({"um": {}}, "no \\[common\\]"),
            ({"common": {"x": 3}}, "must be a table"),
            ({"common": {"x": {"default": 1, "unit": "1"}}}, "non-empty help"),
            ({"common": {"x": {"default": 1, "help": "h"}}}, "needs a unit"),
            ({"common": {"x": {"default": 1, "unit": "1", "help": "h", "min": 0}}}, "unknown keys"),
        ]:
            with self.subTest(bad=bad), self.assertRaisesRegex(bs.SettingsError, word):
                bs.read_defaults(bad)

    def test_save_then_load_round_trips_in_toml_and_json(self) -> None:
        settings = bs.load_settings(
            {"common": {"nematic_sigma": 2.0, "device": 'cu"da'}}, self.defaults
        )
        for name in ("s.toml", "s.json"):
            with self.subTest(name=name):
                path = bs.save_settings(settings, self.tmp / name)
                self.assertEqual(bs.load_settings(path, self.defaults), settings)
        self.assertEqual([p.name for p in sorted(self.tmp.iterdir())], ["s.json", "s.toml"])
        json.loads((self.tmp / "s.json").read_text(encoding="utf-8"))

    def test_values_a_file_cannot_hold_are_refused_before_writing(self) -> None:
        for value in (float("nan"), object()):
            settings = {"common": {"x": value}}
            with self.subTest(value=value), self.assertRaises(bs.SettingsError):
                bs.save_settings(settings, self.tmp / "bad.toml")
        self.assertFalse((self.tmp / "bad.toml").exists())

    def test_the_reference_module_uses_the_standard_library_only(self) -> None:
        text = (Path(__file__).resolve().parent / "brick_settings.py").read_text(encoding="utf-8")
        imports = {
            line.split()[1].split(".")[0]
            for line in text.splitlines()
            if line.startswith(("import ", "from ")) and not line.startswith("from __future__")
        }
        allowed = {"copy", "json", "math", "os", "stat", "tempfile", "tomllib"}
        allowed |= {"collections", "contextlib", "hashlib", "importlib", "re"}
        self.assertLessEqual(imports, allowed | {"dataclasses", "pathlib"})

    def test_an_explicit_none_is_kept_in_json_and_refused_in_toml(self) -> None:
        settings = bs.load_settings({"common": {"batch_size": None}}, self.defaults)
        path = bs.save_settings(settings, self.tmp / "none.json")
        self.assertIsNone(bs.load_settings(path, self.defaults)["common"]["batch_size"])
        with self.assertRaisesRegex(bs.SettingsError, "TOML has no null"):
            bs.save_settings(settings, self.tmp / "none.toml")
        self.assertFalse((self.tmp / "none.toml").exists())

    def test_every_line_fits_the_bricks_line_length(self) -> None:
        for name in ("brick_settings.py", "test_brick_settings.py"):
            path = Path(__file__).resolve().parent / name
            lines = path.read_text(encoding="utf-8").splitlines()
            long = [i + 1 for i, line in enumerate(lines) if len(line) > 100]
            self.assertEqual(long, [], f"{name}: lines over 100 characters (ruff E501 in bricks)")

    def test_the_module_follows_the_shared_code_rules(self) -> None:
        """Every brick checks its copy with ``tools/gates/code_rules.py``; no baseline lists it."""
        tools = Path(__file__).resolve().parent
        spec = importlib.util.spec_from_file_location("code_rules", tools / "gates/code_rules.py")
        rules = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rules)
        text = (tools / "brick_settings.py").read_text(encoding="utf-8")
        self.assertEqual(rules.check_source(text, "brick_settings.py"), [])
        self.assertEqual(rules.missing_private_docstrings(text, "brick_settings.py"), [])

    def test_ruff_format_leaves_the_module_unchanged(self) -> None:
        """A brick's ``ruff format`` must not rewrite the vendored, byte-identical copy."""
        ruff = shutil.which("ruff")
        if ruff is None:
            self.skipTest("ruff is not installed")
        module = Path(__file__).resolve().parent / "brick_settings.py"
        done = subprocess.run(
            [ruff, "format", "--check", "--line-length", "100", "--isolated", str(module)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


@unittest.skipUnless(os.name == "posix", "file modes are POSIX only")
class SaveSettingsModeTest(unittest.TestCase):
    """Spec issue #61 (A8): a saved file is not left owner-only by the temporary file."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.settings = {"common": {"device": "cpu"}}
        self.old_umask = os.umask(0o022)
        self.addCleanup(os.umask, self.old_umask)

    def mode(self, path: Path) -> int:
        return stat.S_IMODE(path.stat().st_mode)

    def test_a_new_file_gets_0666_without_the_umask(self) -> None:
        for umask, expected in ((0o022, 0o644), (0o077, 0o600), (0o002, 0o664)):
            os.umask(umask)
            for name in ("new.toml", "new.json"):
                with self.subTest(umask=oct(umask), name=name):
                    path = self.tmp / f"{umask:o}-{name}"
                    bs.save_settings(self.settings, path)
                    self.assertEqual(self.mode(path), expected)

    def test_a_replaced_file_keeps_its_mode(self) -> None:
        for kept in (0o600, 0o664, 0o640):
            with self.subTest(mode=oct(kept)):
                path = self.tmp / f"{kept:o}.toml"
                path.write_text("settings_version = 1\n", encoding="utf-8")
                path.chmod(kept)
                bs.save_settings(self.settings, path)
                self.assertEqual(self.mode(path), kept)
                self.assertIn("device", path.read_text(encoding="utf-8"))

    def test_the_umask_is_read_where_proc_is_missing_and_left_unchanged(self) -> None:
        os.umask(0o027)
        with mock.patch.object(bs, "open", side_effect=OSError, create=True):
            bs.save_settings(self.settings, self.tmp / "noproc.toml")
        self.assertEqual(self.mode(self.tmp / "noproc.toml"), 0o640)
        self.assertEqual(os.umask(0o027), 0o027)

    def test_the_umask_is_never_set_so_no_other_thread_sees_a_change(self) -> None:
        """Spec issue #116: ``os.umask`` changes the whole process, whatever lock is held."""
        os.umask(0o027)
        no_proc = mock.patch.object(bs, "open", side_effect=OSError, create=True)
        with no_proc, mock.patch.object(bs.os, "umask", side_effect=AssertionError("set")):
            bs.save_settings(self.settings, self.tmp / "noproc.toml")
        self.assertEqual(self.mode(self.tmp / "noproc.toml"), 0o640)

    def test_the_umask_is_read_on_the_disk_of_the_file_not_the_temporary_folders(self) -> None:
        """A temporary folder on a mount showing every file as 0777 gave a file all can write."""
        os.umask(0o022)
        mount, target = self.tmp / "mount", self.tmp / "target"
        mount.mkdir()
        target.mkdir()
        real_open = os.open

        def open_on_mount(path, flags, mode=0o777, **options) -> int:
            fd = real_open(path, flags, mode, **options)
            if flags & os.O_CREAT and Path(path).is_relative_to(mount):
                os.fchmod(fd, 0o777)
            return fd

        with (
            mock.patch.object(bs, "open", side_effect=OSError, create=True),
            mock.patch.object(bs.tempfile, "tempdir", str(mount)),
            mock.patch.object(bs.os, "open", open_on_mount),
        ):
            bs.save_settings(self.settings, target / "new.toml")
        self.assertEqual(self.mode(target / "new.toml"), 0o644)
        self.assertEqual([p.name for p in target.iterdir()], ["new.toml"])

    def test_a_system_that_shows_no_umask_gives_an_owner_only_file(self) -> None:
        no_proc = mock.patch.object(bs, "open", side_effect=OSError, create=True)
        no_folder = mock.patch.object(bs.tempfile, "TemporaryDirectory", side_effect=OSError)
        with no_proc, no_folder:
            bs.save_settings(self.settings, self.tmp / "new.toml")
        self.assertEqual(self.mode(self.tmp / "new.toml"), 0o600)

    def test_a_refused_chmod_does_not_stop_the_file_from_being_saved(self) -> None:
        """Spec issue #116: vfat, exFAT and some network mounts refuse every ``chmod``."""
        old = self.tmp / "old.toml"
        old.write_text("settings_version = 1\n", encoding="utf-8")
        refused = mock.patch.object(bs.os, "chmod", side_effect=PermissionError("EPERM"))
        with refused:
            for path in (old, self.tmp / "new.toml"):
                bs.save_settings(self.settings, path)
        for path in (old, self.tmp / "new.toml"):
            self.assertIn("device", path.read_text(encoding="utf-8"))
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["new.toml", "old.toml"])

    def test_a_failed_replace_leaves_the_old_file_and_no_temporary_file(self) -> None:
        path = self.tmp / "keep.toml"
        path.write_text("settings_version = 1\n", encoding="utf-8")
        path.chmod(0o600)
        failing = mock.patch.object(bs.os, "replace", side_effect=OSError("disk full"))
        with failing, self.assertRaises(OSError):
            bs.save_settings(self.settings, path)
        self.assertEqual([p.name for p in self.tmp.iterdir()], ["keep.toml"])
        self.assertEqual(path.read_text(encoding="utf-8"), "settings_version = 1\n")
        self.assertEqual(self.mode(path), 0o600)


class StrictSetTest(unittest.TestCase):
    """Owner answer D1 (21 December 2026): ``--set`` is strict TOML, refused with a code."""

    def setUp(self) -> None:
        self.defaults = bs.read_defaults(bs.tomllib.loads(DEFAULTS))

    def refused(self, *items: str) -> bs.SetError:
        with self.assertRaises(bs.SetError) as caught:
            bs.parse_set(items)
        self.assertEqual(caught.exception.code, "ENTRY_SETTING_INVALID")
        self.assertTrue(str(caught.exception).startswith("ENTRY_SETTING_INVALID: "))
        self.assertIsInstance(caught.exception, bs.SettingsError)
        return caught.exception

    def test_toml_values_are_read(self) -> None:
        for item, expected in [
            ('common.mode="fov"', {"common": {"mode": "fov"}}),
            ("common.mode='fov'", {"common": {"mode": "fov"}}),
            ('common.mode = "two words"', {"common": {"mode": "two words"}}),
            ("common.batch_size=32", {"common": {"batch_size": 32}}),
            ("common.sigma=2.5", {"common": {"sigma": 2.5}}),
            ("common.on=true", {"common": {"on": True}}),
            ("um.scales=[0.75, 1.5]", {"um": {"scales": [0.75, 1.5]}}),
            (
                'common.cellpatcher={apply_mask = true, fill = "x"}',
                {"common": {"cellpatcher": {"apply_mask": True, "fill": "x"}}},
            ),
            (
                "common.cellpatcher.apply_mask=false",
                {"common": {"cellpatcher": {"apply_mask": False}}},
            ),
            ('common."odd key"=1', {"common": {"odd key": 1}}),
            ('common.x="a=b"', {"common": {"x": "a=b"}}),
            ('common."a=b"=1', {"common": {"a=b": 1}}),
            ("""common.'a=b.c'.d = "e=f" """, {"common": {"a=b.c": {"d": "e=f"}}}),
        ]:
            with self.subTest(item=item):
                self.assertEqual(bs.parse_set([item]), expected)

    def test_unquoted_text_is_refused_not_taken_as_a_string(self) -> None:
        """CellPatcher used to take ``--set common.mode=fov`` as text; that is refused now."""
        for item in ("common.mode=fov", "common.device=cuda:0", "um.unit=µm", "common.x=1.2.3"):
            with self.subTest(item=item):
                problem = self.refused(item)
                self.assertIn("is not a TOML value", str(problem))
        self.assertIn("""--set 'common.mode="fov"'""", str(self.refused("common.mode=fov")))

    def test_the_key_is_section_dot_key_and_nothing_is_guessed(self) -> None:
        for item, word in [
            ("device=1", "names no section"),  # no bare key (MorphoFeature used to accept one)
            ("common.device", "SECTION.KEY=VALUE"),
            ("=1", "SECTION.KEY=VALUE"),
            ("common..x=1", "SECTION.KEY=VALUE"),
            ("common.x=", "is not a TOML value"),
            ("common.x=1\ncommon.y=2", "more than one value"),
            ("common.x = 1\nother.y=2", "more than one value"),
            ("[common]\nx=1", "SECTION.KEY=VALUE"),  # a table header is not a key
            ('common."a=b=1', "SECTION.KEY=VALUE"),
            ("common.x=1979-05-27", "cannot be written"),
            ("common.x={a = [nan]}", "cannot be written"),
            ("common.x=inf", "cannot be written"),
        ]:
            with self.subTest(item=item):
                self.assertIn(word, str(self.refused(item)))
        # ``common.`` is never stripped: it stays a section (MorphoFeature used to drop it).
        self.assertEqual(bs.parse_set(["common.common.x=1"]), {"common": {"common": {"x": 1}}})

    def test_an_array_may_span_lines(self) -> None:
        self.assertEqual(bs.parse_set(["um.scales=[1.0,\n 2.0]"]), {"um": {"scales": [1.0, 2.0]}})

    def test_every_bad_item_is_named_and_a_key_set_twice_is_refused(self) -> None:
        problem = self.refused("common.a=x", "common.b=1", "c=2")
        self.assertEqual(len(problem.problems), 2)
        self.assertIn("common.a=x", problem.problems[0])
        self.assertIn("'c=2'", problem.problems[1])
        self.assertIn("also set", str(self.refused("common.a=1", "common.a=2")))
        self.assertIn("also set", str(self.refused("common.x={a=1}", "common.x.a=2")))
        self.assertIn("also set", str(self.refused("common.x.a=2", "common.x={a=1}")))

    def test_the_changes_are_merged_as_a_settings_file_is(self) -> None:
        settings = bs.load_settings({}, self.defaults, sections=[])
        items = ['common.device="cuda"', "common.cellpatcher.apply_mask=true"]
        changed = bs.update_settings(settings, bs.parse_set(items), self.defaults)
        self.assertEqual(changed["common"]["device"], "cuda")
        self.assertEqual(
            changed["common"]["cellpatcher"], {"apply_mask": True, "mask_fill_value": 0}
        )
        self.assertEqual(settings["common"]["device"], "cpu")
        for item in ('common.devise="cuda"', "common.cellpatcher.nope=1", "nosection.x=1"):
            with self.subTest(item=item), self.assertRaises(bs.SettingsError):
                bs.update_settings(settings, bs.parse_set([item]), self.defaults)

    def test_as_given_keeps_only_the_keys_that_were_given(self) -> None:
        """A run's record of what a person gave holds no default, inside a table neither."""
        given = {"device": "cpu", "cellpatcher": {"apply_mask": True}}
        settings = bs.load_settings({"common": given}, self.defaults, sections=[])["common"]
        self.assertIn("mask_fill_value", settings["cellpatcher"])
        self.assertEqual(bs._as_given(settings, [given]), given)
        self.assertEqual(bs._as_given(settings, [{}]), {})

    def test_a_free_form_map_takes_new_keys_after_its_first_entry(self) -> None:
        """A map with an empty default, or none, stays open; one with default keys stays closed."""
        defaults = bs.read_defaults(bs.tomllib.loads(DEFAULTS))
        defaults["common"]["scales"] = bs.Entry(None, "", "Column -> scale; off.", False)
        model = "cell_dino_vitl16_hpa_sc"
        given = {
            "common": {"scales": {"area": "ratio"}},
            model: {"model_channels": {"nucleus": "DAPI"}},
        }
        settings = bs.load_settings(given, defaults)
        items = [f'{model}.model_channels.protein="GFP"', 'common.scales.length="ratio"']
        found = bs.update_settings(settings, bs.parse_set(items), defaults)
        self.assertEqual(found[model]["model_channels"], {"nucleus": "DAPI", "protein": "GFP"})
        self.assertEqual(found["common"]["scales"], {"area": "ratio", "length": "ratio"})
        with self.assertRaisesRegex(bs.SettingsError, "cellpatcher.nope is not a known key"):
            bs.update_settings(found, bs.parse_set([f"{model}.cellpatcher.nope=1"]), defaults)


@unittest.skipUnless(os.name == "posix", "file modes are POSIX only")
class AtomicWriteTest(unittest.TestCase):
    """Owner answer D3 (21 December 2026): one atomic writer; a new file gets the umask mode."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(os.umask, os.umask(0o022))

    def mode(self, path: Path) -> int:
        return stat.S_IMODE(path.stat().st_mode)

    def test_a_new_file_gets_the_umask_mode_not_0600(self) -> None:
        def via_temp(path: Path) -> Path:
            return bs.write_via_temp(path, lambda temporary: temporary.write_bytes(b"x"))

        writers = {
            "text": lambda path: bs.write_atomic(path, "x\n"),
            "bytes": lambda path: bs.write_atomic(path, b"x", sync=True),
            "via_temp": via_temp,
        }
        for umask, expected in ((0o022, 0o644), (0o002, 0o664), (0o077, 0o600), (0o027, 0o640)):
            os.umask(umask)
            for name, write in writers.items():
                with self.subTest(umask=oct(umask), writer=name):
                    path = write(self.tmp / f"{umask:o}-{name}.dat")
                    self.assertEqual(self.mode(path), expected)
                    self.assertEqual(bs.output_mode(self.tmp / "absent"), expected)

    def test_text_is_written_as_given_and_a_replaced_file_keeps_its_mode(self) -> None:
        path = self.tmp / "table.csv"
        path.write_text("old\n", encoding="utf-8")
        path.chmod(0o640)
        bs.write_atomic(path, "a,b\r\nµ,2\r\n")
        self.assertEqual(path.read_bytes(), "a,b\r\nµ,2\r\n".encode())
        self.assertEqual(self.mode(path), 0o640)

    def test_the_temporary_file_has_the_target_suffix_in_the_same_folder(self) -> None:
        seen = []
        bs.write_via_temp(self.tmp / "t.parquet", lambda p: seen.append(p) or p.write_bytes(b"1"))
        self.assertEqual((seen[0].parent, seen[0].suffix), (self.tmp, ".parquet"))
        self.assertEqual([p.name for p in self.tmp.iterdir()], ["t.parquet"])

    def test_a_failure_leaves_the_old_file_and_no_temporary_file(self) -> None:
        path = self.tmp / "keep.txt"
        path.write_text("old\n", encoding="utf-8")

        def broken(temporary: Path) -> None:
            temporary.write_bytes(b"half")
            raise RuntimeError("writer failed")

        with self.assertRaisesRegex(RuntimeError, "writer failed"):
            bs.write_via_temp(path, broken)
        with mock.patch.object(bs.os, "replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                bs.write_atomic(path, "new\n")
            with self.assertRaises(OSError):
                bs.write_atomic(self.tmp / "new.txt", "new\n")
        self.assertEqual([p.name for p in self.tmp.iterdir()], ["keep.txt"])
        self.assertEqual(path.read_text(encoding="utf-8"), "old\n")

    def test_a_failed_folder_flush_is_raised_with_the_new_file_in_place(self) -> None:
        path = self.tmp / "keep.txt"
        path.write_text("old\n", encoding="utf-8")
        flush = bs._fsync

        def failing(target: Path) -> None:
            if target.is_dir():
                raise OSError("folder flush failed")
            flush(target)

        flushing = mock.patch.object(bs, "_fsync", failing)
        with flushing, self.assertRaisesRegex(OSError, "folder flush failed"):
            bs.write_atomic(path, "new\n", sync=True)
        self.assertEqual([p.name for p in self.tmp.iterdir()], ["keep.txt"])
        self.assertEqual(path.read_text(encoding="utf-8"), "new\n")  # as write_atomic says


class ExplainMisfitTest(unittest.TestCase):
    """``explain_misfit``: an import that fails because the installed programs do not fit.

    A folder holds an invented program (``leafcounter``), the module as vendored, and a stand-in
    preprocessing; a Python that sees no other package (``-I -S``) imports from it.
    """

    NEEDED = "81e692a98acad2f5ed05c1ab07df5aed74a3efd1"
    OLD = "79c1ea6c15663d07726541279b5478e03bc91f16"
    URL = "git+https://github.com/CellMigrationLab/morphobricks-preprocessing"
    ADVICE = (
        "The programs in this environment do not fit together: "
        "make a new environment and install them all again."
    )
    MISSING_NAME = "from morphobricks_preprocessing import new_name"

    def setUp(self) -> None:
        self.site = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.site)
        package = self.site / "leafcounter"
        package.mkdir()
        shutil.copy(Path(__file__).with_name("brick_settings.py"), package / "_brick_settings.py")

    def record(self, name: str, version: str, requires: str = "", url: dict | None = None) -> None:
        """Write the installation record of ``name``, as pip does."""
        folder = self.site / f"{name.replace('-', '_')}-{version}.dist-info"
        folder.mkdir()
        text = f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n"
        text += "Requires-Dist: numpy>=2\n"
        text += f"Requires-Dist: {requires}\n" if requires else ""
        (folder / "METADATA").write_text(text, encoding="utf-8")
        if url is not None:
            (folder / "direct_url.json").write_text(json.dumps(url), encoding="utf-8")

    def program(self, revision: str | None, extra: str = "") -> None:
        """Record ``leafcounter``, which requires preprocessing at ``revision`` (None: any)."""
        at = f"@{revision}" if revision else ""
        requires = f"morphobricks-preprocessing{extra} @ {self.URL}{at}"
        self.record("leafcounter", "1.0", requires)

    def preprocessing(self, commit: str | None = OLD, revision: str | None = None) -> None:
        """Install the stand-in preprocessing 0.11.3 from ``commit`` (None: from a folder)."""
        self.source()
        vcs = {"vcs": "git", "commit_id": commit, "requested_revision": revision or commit}
        found = {"vcs_info": vcs} if commit else {"dir_info": {"editable": True}}
        self.record("morphobricks-preprocessing", "0.11.3", url={"url": "x", **found})

    def source(self) -> None:
        """Put the stand-in preprocessing's code there, with no installation record."""
        package = self.site / "morphobricks_preprocessing"
        package.mkdir()
        (package / "__init__.py").write_text("old_name = 1\n", encoding="utf-8")
        (package / "broken.py").write_text("import absent_library\n", encoding="utf-8")

    def run_import(self, statement: str, form: str = "with") -> str:
        """Return what Python prints on stderr when ``leafcounter`` runs ``statement``."""
        guard = "from leafcounter._brick_settings import explain_misfit\n"
        if form == "with":
            code = f"{guard}with explain_misfit('leafcounter'):\n    {statement}\n"
        else:
            code = f"{guard}@explain_misfit('leafcounter')\ndef main():\n    {statement}\nmain()\n"
        (self.site / "leafcounter" / "__init__.py").write_text(code, encoding="utf-8")
        start = f"import sys; sys.path.insert(0, {str(self.site)!r}); import leafcounter"
        done = subprocess.run(
            [sys.executable, "-I", "-S", "-c", start], capture_output=True, text=True, check=False
        )
        self.assertEqual(done.returncode, 1 if done.stderr else 0)
        return done.stderr

    def assert_says(self, stderr: str, sentence: str, kind: str = "ImportError") -> None:
        """The last line is the sentence; the original error stands above it, as the cause."""
        self.assertEqual(stderr.splitlines()[-1], f"{kind}: {sentence} {self.ADVICE}")
        self.assertIn("was the direct cause of the following exception", stderr)

    def test_a_missing_name_gives_the_accepted_sentence_and_keeps_the_cause(self) -> None:
        self.program(self.NEEDED)
        self.preprocessing()
        sentence = (
            "leafcounter needs morphobricks-preprocessing at 81e692a; "
            "0.11.3 (commit 79c1ea6) is installed."
        )
        for form in ("with", "decorator"):
            with self.subTest(form=form):
                stderr = self.run_import(self.MISSING_NAME, form)
                self.assert_says(stderr, sentence)
                self.assertIn("ImportError: cannot import name 'new_name'", stderr)

    def test_a_missing_module_keeps_its_error_class(self) -> None:
        self.program(self.NEEDED, "[zarr]")
        self.preprocessing()
        stderr = self.run_import("import morphobricks_preprocessing.new_module")
        self.assert_says(
            stderr,
            "leafcounter needs morphobricks-preprocessing at 81e692a; "
            "0.11.3 (commit 79c1ea6) is installed.",
            "ModuleNotFoundError",
        )
        self.assertIn("No module named 'morphobricks_preprocessing.new_module'", stderr)

    def test_a_required_tag_is_named_as_the_tag(self) -> None:
        self.program("v0.12.0")
        self.preprocessing(revision="v0.11.3")
        self.assert_says(
            self.run_import(self.MISSING_NAME),
            "leafcounter needs morphobricks-preprocessing at v0.12.0; "
            "0.11.3 (commit 79c1ea6) is installed.",
        )

    def test_without_a_commit_only_the_version_is_said(self) -> None:
        self.program(self.NEEDED)
        self.preprocessing(commit=None)
        self.assert_says(
            self.run_import(self.MISSING_NAME),
            "leafcounter needs morphobricks-preprocessing at 81e692a; 0.11.3 is installed.",
        )

    def test_a_preprocessing_without_a_record_has_an_unknown_version(self) -> None:
        self.program(self.NEEDED)
        self.source()
        self.assert_says(
            self.run_import(self.MISSING_NAME),
            "leafcounter needs morphobricks-preprocessing at 81e692a; "
            "an unknown version is installed.",
        )

    def test_a_program_without_a_record_or_a_revision_needs_another_version(self) -> None:
        self.preprocessing()
        sentence = (
            "leafcounter needs another version of morphobricks-preprocessing; "
            "0.11.3 (commit 79c1ea6) is installed."
        )
        self.assert_says(self.run_import(self.MISSING_NAME), sentence)
        self.program(None)
        self.assert_says(self.run_import(self.MISSING_NAME), sentence)

    def test_preprocessing_not_installed(self) -> None:
        kind = "ModuleNotFoundError"
        stderr = self.run_import(self.MISSING_NAME)
        sentence = "leafcounter needs morphobricks-preprocessing; it is not installed."
        self.assert_says(stderr, sentence, kind)
        self.program(self.NEEDED)
        stderr = self.run_import(self.MISSING_NAME)
        sentence = "leafcounter needs morphobricks-preprocessing at 81e692a; it is not installed."
        self.assert_says(stderr, sentence, kind)

    def test_every_other_error_stays_as_it_is(self) -> None:
        self.program(self.NEEDED)
        self.preprocessing()
        for statement, last in {
            "import absent_library": "ModuleNotFoundError: No module named 'absent_library'",
            "import morphobricks_preprocessing.broken": (
                "ModuleNotFoundError: No module named 'absent_library'"
            ),
            "raise ImportError('no name given')": "ImportError: no name given",
            "raise ValueError('a value')": "ValueError: a value",
        }.items():
            with self.subTest(statement=statement):
                stderr = self.run_import(statement)
                self.assertEqual(stderr.splitlines()[-1], last)
                self.assertNotIn("direct cause", stderr)

    def test_nothing_is_said_when_versions_merely_differ(self) -> None:
        self.program(self.NEEDED)
        self.preprocessing()
        self.assertEqual(self.run_import("from morphobricks_preprocessing import old_name"), "")

    def test_the_required_commit_or_tag_installed_is_a_fault_in_the_code(self) -> None:
        self.program("v0.11.3")
        self.preprocessing(commit=self.NEEDED, revision="v0.11.3")
        self.assertNotIn(self.ADVICE, self.run_import(self.MISSING_NAME))
        shutil.rmtree(self.site / "leafcounter-1.0.dist-info")
        self.program(self.NEEDED)
        self.assertNotIn(self.ADVICE, self.run_import(self.MISSING_NAME))

    def test_a_program_called_by_another_is_the_one_named(self) -> None:
        self.program(self.NEEDED)
        self.preprocessing()
        inner = self.site / "stemcounter.py"
        inner.write_text(
            "from leafcounter._brick_settings import explain_misfit\n"
            f"with explain_misfit('stemcounter'):\n    {self.MISSING_NAME}\n",
            encoding="utf-8",
        )
        stderr = self.run_import("import stemcounter")
        self.assertIn("ImportError: stemcounter needs another version", stderr.splitlines()[-1])
        self.assertEqual(stderr.count(self.ADVICE), 1)


if __name__ == "__main__":
    unittest.main()
