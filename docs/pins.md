# Which brick pins which Spec commit

Owner decision of 2026-11-09: a brick gets the Spec's test material as a **pinned copy** made by
[`tools/vendor.py`](../tools/vendor.py), never as a runtime dependency. This table records which
brick pins which Spec commit. Workflow: [vendoring.md](vendoring.md).

**File set.** "Standard" means what `vendor.py` copies: `fixtures/`, `docs/experiment-v1.md`,
`tools/audit/refval.py` and `tools/audit/refrecords.py`, plus `PIN.toml`, `README.md` and
`.gitattributes`.

**README.** `vendor.py` manages the whole destination folder, `README.md` included, and writes a
generic one. morphobricks-preprocessing's copy, once the exception, now has it too and passes
`vendor.py --check` ([vendoring.md](vendoring.md)).

Update a row in the same Spec pull request (or a follow-up) whenever a brick's re-pin merges.

| Brick | Pinned Spec commit | Date | PR | File set |
|---|---|---|---|---|
| morphobricks-preprocessing | [`232fb38`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/232fb38880cc487510532d99dc71d46a27005f23) | read 2026-12-21 | not traced (corrected from the brick's `tests/spec_fixtures/PIN.toml` on `main`, ADR 0011 audit) | Standard |
| morphobricks-normalization | [`1167108`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/1167108ffb5b71f5d8f4fb9ef685988e328a78ba) | read 2026-12-21 | not traced (corrected from the brick's `tests/spec_fixtures/PIN.toml` on `main`, ADR 0011 audit) | Standard |
| MorphoFeature | [`69a58b3`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/69a58b3e2f89b318364c4c1252c54caf676fb6bb) | 2026-11-13 | [MorphoFeature #219](https://github.com/CellMigrationLab/MorphoFeature/pull/219) (merged as `b83cc9a`; W3: preprocessing `v0.5.2`, normalization `v0.5.0`, CellPatcher `v0.5.0`; providers at their W3 merge commits; was `cc9820f`) | Standard (P24 `rgb_support` and PL1 `parent_labels_support` read from provider manifests, absent is unsupported; a `parent_labels` mask never an object set, refused by the resolver; a provider patch region or CellPatcher sampling mask read as its area, `parent_labels_as_area` recorded with the mask ID and shown; channels by canonical ID per image, Spec `v04`; P25 `repeat_group`; P27 `binary_mask_policy`) |
| fiberfeatures | [`cfc6990`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/cfc6990568609a46cdc3501e762e4ed07c22e420) | read 2026-12-21 | not traced (read from `tests/spec_fixtures/PIN.toml` on `main`; was `69a58b3` from fiberfeatures #211) | Standard (PL1 `parent_labels`: no `parent_labels_support` declared; objects refused by the resolver, never CellPatcher's cells; the direct route's analysis-mask region read as its area, `parent_labels_as_area` shown and recorded; channels by canonical ID per image, Spec `v04`) |
| MorphoCoverage | [`b4b1008`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/b4b10087bf1da4bc192c73c274a53812f7668f4f) | read 2026-12-21 | not traced (corrected from the brick's `tests/spec_fixtures/PIN.toml` on `main`, ADR 0011 audit) | Standard |
| MorphoRelate | [`69a58b3`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/69a58b3e2f89b318364c4c1252c54caf676fb6bb) | 2026-11-13 | [MorphoRelate #246](https://github.com/CellMigrationLab/MorphoRelate/pull/246) (merged as `eb9af6b`; MR-3 on W3: preprocessing `v0.5.2`, CellPatcher `v0.5.0`, normalization `v0.5.0`; was `cc9820f` from MorphoRelate #239) | Standard (PL1 `parent_labels`: the direct route declares `parent_labels_support`, a structure mask read as its groups from the described run with the in-memory route's values, which is removed; objects refused by the resolver; the provider manifest declares none; channels by canonical ID per image, Spec `v04`) |
| MorphoObjects | [`69a58b3`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/69a58b3e2f89b318364c4c1252c54caf676fb6bb) | 2026-11-12 | [MorphoObjects #76](https://github.com/CellMigrationLab/MorphoObjects/pull/76) (merged as `edd1b40`; W3: preprocessing `v0.5.2`, CellPatcher `v0.5.0`, normalization `v0.5.0` through them; was `cc9820f` from MorphoObjects #70) | Standard (PL1 `parent_labels`: no `parent_labels_support` declared; objects refused by the resolver, a patch region read as its area; MorphoObjects reads no run itself) |
| MorphoEmbed | [`69a58b3`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/69a58b3e2f89b318364c4c1252c54caf676fb6bb) | 2026-11-13 | [MorphoEmbed #64](https://github.com/CellMigrationLab/MorphoEmbed/pull/64) (merged as `c9aa6be`; W3: preprocessing `v0.5.2`, CellPatcher `v0.5.0`, normalization `v0.5.0` declared there, D-h; was `cc9820f` from MorphoEmbed #56) | Standard (PL1 `parent_labels`: no `parent_labels_support` declared; objects refused by the resolver, a patch region read as its area; channels and scaling by canonical ID, Spec `v04`; MorphoEmbed reads no run itself) |
| CellPatcher | [`69a58b3`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/69a58b3e2f89b318364c4c1252c54caf676fb6bb) | 2026-11-12 | [CellPatcher #104](https://github.com/CellMigrationLab/CellPatcher/pull/104) (merged as `63e8f5e`; W3: preprocessing `v0.5.2`, normalization `v0.5.0`; was `b4b1008` from CellPatcher #99, `6d22761` from #97) | Standard (P32 `condition_id`/`technical_repeat_id` and P25 tests; P27; PL1 `parent_labels`: objects refused, random-mode area `parent_labels_as_area`) |

## The settings module (ADR 0011)
The vendored runtime module `src/<pkg>/_brick_settings.py` has its own pin, `src/<pkg>/_brick_settings.PIN`, written by [`tools/vendor_settings.py`](../tools/vendor_settings.py) and independent of the fixtures pin above. Read from each brick's `main` on 21 December 2026; update the line when a brick re-pins.

All nine bricks pin `c466e26` (blob `8f4ea7e`): the one strict `--set` parser, the replay of a run's record into a
new folder and the one atomic writer (owner answers D1, D3, iu-S2;
[ADR 0011 amendment](adr/0011-brick-settings.md#amendment-of-21-december-2026-strict---set-replay-and-one-atomic-writer)).

**After that pin (fixes from the external review `ju`, accepted by the owner on 22 December 2026):** the module changed after blob `8f4ea7e` (the replay
checks, `--set` keys and values; no name or signature changed). No brick calls the replay yet,
so each brick re-vendors with its next pull request; none is needed for this alone. The module now reads a settings
file with `Path.read_bytes`: a brick test that patches `Path.read_text` must patch `read_bytes` in that pull request
(morphobricks-preprocessing `tests/test_run_settings_intent.py`: `test_the_settings_file_is_read_once` and
`test_a_file_replaced_while_it_is_read_is_not_applied_unchecked`).

## The gates (ADR 0014 S9)

The shared gates `tools/gates/` have their own pin, `tools/gates.PIN`, written by
[`tools/vendor_gates.py`](../tools/vendor_gates.py). A coordinated release pins every participating brick to
one gate revision, and its gate runs use Python 3.11 ([the gate interpreter](../tools/gates/README.md), Spec
issue #103). Read from each brick's `main` on 21 December 2026:

| Brick | Gates pinned at | Tree |
|---|---|---|
| morphobricks-preprocessing | `666be63` | `275652d` |
| morphobricks-normalization | `f67d9d4` | `54ce5a6` |
| CellPatcher | `f67d9d4` | `54ce5a6` |
| MorphoFeature | `f67d9d4` | `54ce5a6` |
| fiberfeatures | `9ae7ae2` | `ce80b0d` |
| MorphoObjects | `f67d9d4` | `54ce5a6` |
| MorphoRelate | `f67d9d4` | `54ce5a6` |
| MorphoEmbed | `f67d9d4` | `54ce5a6` |
| MorphoCoverage | `9ae7ae2` | `ce80b0d` |

The documentation checker (`documentation.py`, `documentation_usage.py`) changed after these pins, on 22 December 2026:
it no longer needs the tag to exist and refuses the `Upcoming release` line ([DOC-029](register/docs.md)). Every brick
needs this revision before its next release commit, whose version is not tagged yet.

## The changelog tool

The shared changelog tool `tools/changelog.py` has its own pin, `tools/changelog.PIN`, written by
[`tools/vendor_changelog.py`](../tools/vendor_changelog.py) ([vendoring.md](vendoring.md#the-changelog-tool-one-tool-its-own-pin)).
Read on 21 December 2026; add a row when a brick's adoption pull request merges.

| Brick | `main` | PR |
|---|---|---|
| morphobricks-preprocessing | `c466e26` (blob `034cdbe`) | on `main` |

## The benchmark tool

The shared benchmark tool, `tools/benchmark_tool.py` and `tools/benchmark_measure.py`, has its own pins beside the files, written by
[`tools/vendor_benchmark.py`](../tools/vendor_benchmark.py) ([vendoring.md](vendoring.md#the-benchmark-tool-one-tool-its-own-pins)).
No brick holds it yet (23 December 2026); add a table with the brick's row when an adoption pull request merges.

## The glossary tool

The shared glossary tool `tools/glossary_tool.py` has its own pin, `tools/glossary_tool.PIN`, written by
[`tools/vendor_glossary.py`](../tools/vendor_glossary.py) ([vendoring.md](vendoring.md#the-glossary-tool-one-tool-its-own-pin)).
No brick holds it yet (23 December 2026); add a table with the brick's row when an adoption pull request merges.
