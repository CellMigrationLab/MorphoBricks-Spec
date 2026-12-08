"""ADR 0011: the reference brick-settings module. Run with ``python -I -m pytest tools``.

The defaults file below mixes the shapes of the two bricks that first shipped settings files on
29 November 2026: per-model sections (MorphoEmbed) and per-unit sections with c04 (fiberfeatures).
"""

from __future__ import annotations

import importlib.util
import json
import os
import stat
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
        allowed = {"copy", "json", "math", "os", "stat", "tempfile", "threading", "tomllib"}
        allowed |= {"collections"}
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

    def test_ruff_format_leaves_the_module_unchanged(self) -> None:
        """A brick's ``ruff format`` must not rewrite the vendored, byte-identical copy."""
        import shutil
        import subprocess

        ruff = shutil.which("ruff")
        if ruff is None:
            self.skipTest("ruff is not installed")
        module = Path(__file__).resolve().parent / "brick_settings.py"
        done = subprocess.run(
            [ruff, "format", "--check", "--line-length", "100", "--isolated", str(module)],
            capture_output=True,
            text=True,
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


if __name__ == "__main__":
    unittest.main()
