"""Golden cases of the request's scope (resolver contract version 5): the recorded FOV subset
(ADR 0002 AR12, version 4) and the explicit Z indices (ADR 0010, version 5).

Run with ``python -I -m pytest tools``. morphobricks-preprocessing's ``Request.fov_subset`` and
``Request.z_indices`` checks, its ``A_FOV_NOT_IN_RUN`` refusal and ``Provenance.fov_scope``
reproduce these values exactly (the record key for key, the messages and the digests character for
character). Since version 5 the ``scope_digest`` JSON always holds ``z_indices`` (``null`` without
it), so every digest differs from version 4's; the version 4 example record of ADR 0002 is kept as
written there and checked against :data:`DIGEST_R001_V4`. The run is the
MorphoFeature G4 tree ``s07_missing_optional`` reduced to its keys: PAXILLIN in every image of
R001 and in no image of R002. The keys are those of the tree that MorphoFeature's
``adversarial/generate.py`` writes at commit ``952c4be`` (draft PR #240; ``img{index}.tif``, two
images per unit, units without a technical-repeat folder), read with ``RunInputs.fovs()`` of
preprocessing v0.7.0 on 19 November 2026. If #240 changes the tree's keys, this run, its digests
and ADR 0002's example record change with it in one Spec PR.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import unittest
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "fov_scope_spec", Path(__file__).resolve().parent / "fov_scope_spec.py"
)
f = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(f)

RUN = tuple(
    ((condition, source, "single", f"img{i}"), group)
    for group, source in (("R001", "rep1"), ("R002", "rep2"))
    for condition in ("CTRL", "DrugA")
    for i in (0, 1)
)
R001 = tuple(key for key, group in RUN if group == "R001")
R002 = tuple(key for key, group in RUN if group == "R002")

DIGEST_ALL = "6abee0acfce069537439028c3c174b071836280a4c7d33be7cbcd800f6140266"
DIGEST_R001 = "a9df10f08baac7adaeb40154f376dda74904c8ecc0190e35d9a7017f8ecea450"
DIGEST_EVERY_KEY_EXPLICIT = "b29634b05d981f8c1cf5186eada9f59e387733675359c8238a2547e8d58732b9"
DIGEST_ALL_Z13 = "8549fd210058471c88a562168fcee093d2f5828fec5c81b89f7dadbf2aa0214c"
DIGEST_R001_Z13 = "50a4852c0a2f1b8897dd0d9f6c8a824b0afc39a016000d955c218bc8cf2e7d82"
DIGEST_R001_V4 = "df6472408c96f35ba7fc4ebe0aff8925a5901716099470376a5cc3100635c69d"
"""The version 4 digest of the R001 subset (no ``z_indices`` key), as ADR 0002's v4 example."""


class Record(unittest.TestCase):
    def test_absent_subset_is_all_and_recorded_explicitly(self) -> None:
        record = f.fov_scope(RUN, None)
        self.assertEqual(tuple(record), f.RECORD_KEYS)
        self.assertEqual(record["fov_subset"], "all")
        self.assertEqual((record["selected"], record["run_images"]), (8, 8))
        self.assertEqual(record["fovs"], sorted(list(k) for k, _ in RUN))
        self.assertEqual(record["excluded"], [])
        self.assertEqual(
            record["repeats"],
            [
                {"repeat_group": "R001", "selected": 4, "run_images": 4},
                {"repeat_group": "R002", "selected": 4, "run_images": 4},
            ],
        )
        self.assertEqual(record["selected_biological_repeats"], 2)
        self.assertIsNone(record["z_indices"])
        self.assertEqual(record["scope_digest"], DIGEST_ALL)

    def test_explicit_subset_records_included_excluded_and_biological_n(self) -> None:
        record = f.fov_scope(RUN, R001)
        self.assertEqual(record["fov_subset"], "explicit")
        self.assertEqual((record["selected"], record["run_images"]), (4, 8))
        self.assertEqual(record["fovs"], [list(k) for k in sorted(R001)])
        self.assertEqual(record["excluded"], [list(k) for k in sorted(R002)])
        self.assertEqual(
            record["repeats"],
            [
                {"repeat_group": "R001", "selected": 4, "run_images": 4},
                {"repeat_group": "R002", "selected": 0, "run_images": 4},
            ],
        )
        self.assertEqual(record["selected_biological_repeats"], 1)
        self.assertIsNone(record["z_indices"])
        self.assertEqual(record["scope_digest"], DIGEST_R001)

    def test_selected_repeats_is_not_a_comparison_n(self) -> None:
        """One image of each condition in R001 and only CTRL in R002: both repeats have a chosen
        image (2), but a CTRL-DrugA comparison has one repeat with both conditions (ADR 0002 AR12,
        "Biological N"); the record never states that N."""
        subset = (("CTRL", "rep1", "single", "img0"), ("DrugA", "rep1", "single", "img0"),
                  ("CTRL", "rep2", "single", "img0"))
        record = f.fov_scope(RUN, subset)
        self.assertEqual(record["selected_biological_repeats"], 2)
        self.assertNotIn("biological_n", record)

    def test_digest_is_the_canonical_json_hash_and_ignores_request_order(self) -> None:
        text = (
            '{"fov_subset":"explicit","fovs":[["CTRL","rep1","single","img0"],'
            '["CTRL","rep1","single","img1"],["DrugA","rep1","single","img0"],'
            '["DrugA","rep1","single","img1"]],"z_indices":null}'
        )
        self.assertEqual(hashlib.sha256(text.encode()).hexdigest(), DIGEST_R001)
        self.assertEqual(f.fov_scope(RUN, tuple(reversed(R001)))["scope_digest"], DIGEST_R001)

    def test_every_key_named_is_not_the_same_identity_as_all(self) -> None:
        record = f.fov_scope(RUN, tuple(k for k, _ in RUN))
        self.assertEqual(record["fovs"], f.fov_scope(RUN, None)["fovs"])
        self.assertEqual(record["scope_digest"], DIGEST_EVERY_KEY_EXPLICIT)
        self.assertNotEqual(DIGEST_EVERY_KEY_EXPLICIT, DIGEST_ALL)


class ZIndices(unittest.TestCase):
    """Resolver contract version 5 (ADR 0010): ``z_indices`` recorded and covered by the digest."""

    def test_recorded_between_excluded_and_digest(self) -> None:
        record = f.fov_scope(RUN, R001, (1, 3))
        self.assertEqual(tuple(record), f.RECORD_KEYS)
        self.assertEqual(f.RECORD_KEYS[-3:], ("excluded", "z_indices", "scope_digest"))
        self.assertEqual(record["z_indices"], [1, 3])
        self.assertEqual(record["fovs"], f.fov_scope(RUN, R001)["fovs"])
        self.assertEqual(record["scope_digest"], DIGEST_R001_Z13)
        self.assertEqual(f.fov_scope(RUN, None, (1, 3))["scope_digest"], DIGEST_ALL_Z13)

    def test_z_indices_change_the_identity(self) -> None:
        self.assertNotEqual(DIGEST_R001_Z13, DIGEST_R001)
        self.assertNotEqual(DIGEST_ALL_Z13, DIGEST_ALL)
        self.assertNotEqual(f.fov_scope(RUN, R001, (1,))["scope_digest"], DIGEST_R001_Z13)

    def test_digest_is_the_canonical_json_hash(self) -> None:
        text = (
            '{"fov_subset":"explicit","fovs":[["CTRL","rep1","single","img0"],'
            '["CTRL","rep1","single","img1"],["DrugA","rep1","single","img0"],'
            '["DrugA","rep1","single","img1"]],"z_indices":[1,3]}'
        )
        self.assertEqual(hashlib.sha256(text.encode()).hexdigest(), DIGEST_R001_Z13)

    def test_version_4_digest_had_no_z_indices_key(self) -> None:
        text = (
            '{"fov_subset":"explicit","fovs":[["CTRL","rep1","single","img0"],'
            '["CTRL","rep1","single","img1"],["DrugA","rep1","single","img0"],'
            '["DrugA","rep1","single","img1"]]}'
        )
        self.assertEqual(hashlib.sha256(text.encode()).hexdigest(), DIGEST_R001_V4)
        self.assertNotEqual(DIGEST_R001_V4, DIGEST_R001)

    def test_malformed_refused_with_exact_messages(self) -> None:
        type_message = (
            "z_indices must be None or a tuple of int (type int exactly: not bool, not a NumPy "
            "integer, not float), not {!r}"
        )
        cases = (
            ((), "plane", "z_indices is empty; name at least one Z index, or leave it unset"),
            ([1, 3], "plane", type_message.format([1, 3])),
            ((True,), "plane", type_message.format((True,))),
            ((1.0,), "plane", type_message.format((1.0,))),
            (("1",), "plane", type_message.format(("1",))),
            ((-1, 2), "plane", "z_indices must be 0 or more, not (-1, 2)"),
            ((1, 1), "plane", "z_indices must be strictly increasing (no repeat), not (1, 1)"),
            ((3, 1), "plane", "z_indices must be strictly increasing (no repeat), not (3, 1)"),
            (
                (1,),
                "volume",
                (
                    "z_indices names planes of a volume: it is only valid with planes='plane', "
                    "not 'volume'"
                ),
            ),
        )
        for z_indices, planes, message in cases:
            with self.subTest(z_indices=z_indices, planes=planes):
                with self.assertRaises(ValueError) as raised:
                    f.check_z_indices(z_indices, planes)
                self.assertEqual(str(raised.exception), message)
                with self.assertRaises(ValueError) as raised:
                    f.fov_scope(RUN, R001, z_indices, planes=planes)
                self.assertEqual(str(raised.exception), message)

    def test_none_and_valid_accepted(self) -> None:
        for z_indices in (None, (0,), (0, 2, 5)):
            with self.subTest(z_indices=z_indices):
                f.check_z_indices(z_indices, "plane")
        f.check_z_indices(None, "volume")


class Malformed(unittest.TestCase):
    def test_shapes_refused_as_value_error(self) -> None:
        for subset in (
            (),  # empty
            (0, 1),  # positions
            ("CTRL/rep1/single/img0.tif",),  # a path
            [R001[0]],  # a list
            (R001[0][:3],),  # a key of three parts
            ((1, "rep1", "single", "img0"),),  # a part that is not str
            (R001[0], R001[0]),  # twice
        ):
            with self.subTest(subset=subset), self.assertRaises(ValueError):
                f.fov_scope(RUN, subset)

    def test_empty_message(self) -> None:
        with self.assertRaises(ValueError) as raised:
            f.check_subset(())
        self.assertEqual(
            str(raised.exception),
            "fov_subset is empty; name at least one FOV by its key, or leave it unset (None) to "
            "use every image of the run",
        )


class NotInRun(unittest.TestCase):
    def test_unknown_key_refused_with_code_and_fix(self) -> None:
        wrong_case = ("ctrl", "rep1", "single", "img0")  # never case-folded
        with self.assertRaises(f.FovNotInRun) as raised:
            f.fov_scope(RUN, (R001[0], wrong_case))
        self.assertEqual(raised.exception.code, "A_FOV_NOT_IN_RUN")
        self.assertEqual(raised.exception.unknown, (wrong_case,))
        self.assertEqual(
            str(raised.exception),
            "The requested FOV subset names 1 FOV(s) that this run does not have:\n"
            "  - ('ctrl', 'rep1', 'single', 'img0')\n"
            "Nothing was selected or read. Name each FOV by its key (condition, "
            "biological_repeat, technical_repeat, position_id) exactly as RunInputs.fovs() lists "
            "it, or leave fov_subset unset to use all 8 images of the run (A_FOV_NOT_IN_RUN).",
        )

    def test_more_than_ten_unknown_are_counted(self) -> None:
        unknown = tuple(("CTRL", "rep9", "single", f"img{i:02d}") for i in range(12))
        message = f.refusal_message(unknown, 8)
        self.assertEqual(
            message,
            "The requested FOV subset names 12 FOV(s) that this run does not have:\n"
            + "".join(f"  - ('CTRL', 'rep9', 'single', 'img{i:02d}')\n" for i in range(10))
            + "  ... and 2 more\n"
            "Nothing was selected or read. Name each FOV by its key (condition, "
            "biological_repeat, technical_repeat, position_id) exactly as RunInputs.fovs() lists "
            "it, or leave fov_subset unset to use all 8 images of the run (A_FOV_NOT_IN_RUN).",
        )


class AdrText(unittest.TestCase):
    """The normative text of ADR 0002 AR12 states what the reference rules compute."""

    ADR = (Path(__file__).resolve().parent.parent / "docs" / "adr" / "0002-shared-request-resolver.md")

    def setUp(self) -> None:
        text = self.ADR.read_text(encoding="utf-8")
        start = text.index("### Resolver contract version 4")
        self.section = text[start : text.index("\n### ", start + 1)]
        start = text.index("### Resolver contract version 5")
        self.v5 = text[start : text.index("\n### ", start + 1)]

    def test_version_and_code(self) -> None:
        self.assertIn(f"`RESOLVER_VERSION = {f.RESOLVER_VERSION}`", self.v5)
        self.assertIn(f.CODE, self.section)

    def test_record_keys_in_order(self) -> None:
        """Version 4's table, with the key version 5 adds after ``excluded``."""
        rows = list(re.findall(r"^\| `([a-z_]+)` \|", self.section, re.M))
        rows.insert(rows.index("excluded") + 1, "z_indices")
        self.assertEqual(tuple(rows), f.RECORD_KEYS)
        flat = " ".join(self.v5.split())
        self.assertIn(
            "`Provenance.fov_scope` gains the key `z_indices` (after `excluded`, before "
            "`scope_digest`)",
            flat,
        )
        self.assertIn('"z_indices": <null or the list>}`', flat)

    def test_example_record_is_the_golden(self) -> None:
        """Version 4's example is the version 5 record without ``z_indices``, with v4's digest."""
        example = re.search(r"```json\n(.*?)\n```", self.section, re.S).group(1)
        record = f.fov_scope(RUN, R001)
        del record["z_indices"]
        record["scope_digest"] = DIGEST_R001_V4
        self.assertEqual(json.loads(example), record)

    def test_messages_are_stated_verbatim(self) -> None:
        flat = " ".join(self.section.split())
        tail = f.refusal_message((("x", "x", "x", "x"),), 8).split("\n")[-1]
        self.assertIn(" ".join(tail.replace("all 8 images", "all {n} images").split()), flat)
        with self.assertRaises(ValueError) as raised:
            f.check_subset(())
        self.assertIn(str(raised.exception), flat)


if __name__ == "__main__":
    unittest.main()
