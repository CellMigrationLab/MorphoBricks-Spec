"""ADR 0011 vendoring: ``vendor_settings.py`` and the brick template ``test_brick_settings_pin.py``.

Run with ``python -I -m pytest tools`` from a Spec git checkout (the tool reads git objects).
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import vendor_settings as vs  # noqa: E402


class VendorSettingsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        (self.root / "src" / "brick").mkdir(parents=True)
        (self.root / "tests").mkdir()
        self.spec = TOOLS.parent

    def test_vendor_then_check_then_the_template_test(self) -> None:
        module, blob = vs.vendor(self.spec, self.root, "brick", "HEAD")
        self.assertEqual(vs.check(self.spec, self.root, "brick"), [])
        template = (TOOLS / "brick_templates" / "test_brick_settings_pin.py").read_text("utf-8")
        test = self.root / "tests" / "test_brick_settings_pin.py"
        test.write_text(template.replace('"CHANGE_ME"', '"brick"'), encoding="utf-8")
        namespace = {"__file__": str(test), "__name__": "pin_test"}
        exec(compile(test.read_text("utf-8"), str(test), "exec"), namespace)
        namespace["test_the_vendored_settings_module_is_the_pinned_copy"]()  # passes
        module.write_bytes(module.read_bytes() + b"# edited\n")
        self.assertIn("differs from the blob", " ".join(vs.check(self.spec, self.root, "brick")))
        with self.assertRaises(AssertionError):
            namespace["test_the_vendored_settings_module_is_the_pinned_copy"]()

    def test_crlf_checkouts_still_match(self) -> None:
        module, _ = vs.vendor(self.spec, self.root, "brick", "HEAD")
        module.write_bytes(module.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(vs.check(self.spec, self.root, "brick"), [])

    def test_a_missing_package_folder_is_an_error(self) -> None:
        with self.assertRaises(vs.VendorError):
            vs.vendor(self.spec, self.root, "nope", "HEAD")


if __name__ == "__main__":
    unittest.main()
