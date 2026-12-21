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
| morphobricks-preprocessing | [`232fb38`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/232fb38880cc487510532d99dc71d46a27005f23) | read 2026-11-29 | not traced (corrected from the brick's `tests/spec_fixtures/PIN.toml` on `main`, ADR 0011 audit) | Standard |
| morphobricks-normalization | [`1167108`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/1167108ffb5b71f5d8f4fb9ef685988e328a78ba) | read 2026-11-29 | not traced (corrected from the brick's `tests/spec_fixtures/PIN.toml` on `main`, ADR 0011 audit) | Standard |
| MorphoFeature | [`69a58b3`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/69a58b3e2f89b318364c4c1252c54caf676fb6bb) | 2026-11-13 | [MorphoFeature #219](https://github.com/CellMigrationLab/MorphoFeature/pull/219) (merged as `b83cc9a`; W3: preprocessing `v0.5.2`, normalization `v0.5.0`, CellPatcher `v0.5.0`; providers at their W3 merge commits; was `cc9820f`) | Standard (P24 `rgb_support` and PL1 `parent_labels_support` read from provider manifests, absent is unsupported; a `parent_labels` mask never an object set, refused by the resolver; a provider patch region or CellPatcher sampling mask read as its area, `parent_labels_as_area` recorded with the mask ID and shown; channels by canonical ID per image, Spec `v04`; P25 `repeat_group`; P27 `binary_mask_policy`) |
| fiberfeatures | [`69a58b3`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/69a58b3e2f89b318364c4c1252c54caf676fb6bb) | 2026-11-12 | [fiberfeatures #211](https://github.com/CellMigrationLab/fiberfeatures/pull/211) (merged as `47f68e8`; W3: preprocessing `v0.5.2`, CellPatcher `v0.5.0`, normalization `v0.5.0`; was `cc9820f` from fiberfeatures #201) | Standard (PL1 `parent_labels`: no `parent_labels_support` declared; objects refused by the resolver, never CellPatcher's cells; the direct route's analysis-mask region read as its area, `parent_labels_as_area` shown and recorded; channels by canonical ID per image, Spec `v04`) |
| MorphoCoverage | [`b4b1008`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/b4b10087bf1da4bc192c73c274a53812f7668f4f) | read 2026-11-29 | not traced (corrected from the brick's `tests/spec_fixtures/PIN.toml` on `main`, ADR 0011 audit) | Standard |
| MorphoRelate | [`69a58b3`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/69a58b3e2f89b318364c4c1252c54caf676fb6bb) | 2026-11-13 | [MorphoRelate #246](https://github.com/CellMigrationLab/MorphoRelate/pull/246) (merged as `eb9af6b`; MR-3 on W3: preprocessing `v0.5.2`, CellPatcher `v0.5.0`, normalization `v0.5.0`; was `cc9820f` from MorphoRelate #239) | Standard (PL1 `parent_labels`: the direct route declares `parent_labels_support`, a structure mask read as its groups from the described run with the in-memory route's values, which is removed; objects refused by the resolver; the provider manifest declares none; channels by canonical ID per image, Spec `v04`) |
| MorphoObjects | [`69a58b3`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/69a58b3e2f89b318364c4c1252c54caf676fb6bb) | 2026-11-12 | [MorphoObjects #76](https://github.com/CellMigrationLab/MorphoObjects/pull/76) (merged as `edd1b40`; W3: preprocessing `v0.5.2`, CellPatcher `v0.5.0`, normalization `v0.5.0` through them; was `cc9820f` from MorphoObjects #70) | Standard (PL1 `parent_labels`: no `parent_labels_support` declared; objects refused by the resolver, a patch region read as its area; MorphoObjects reads no run itself) |
| MorphoEmbed | [`69a58b3`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/69a58b3e2f89b318364c4c1252c54caf676fb6bb) | 2026-11-13 | [MorphoEmbed #64](https://github.com/CellMigrationLab/MorphoEmbed/pull/64) (merged as `c9aa6be`; W3: preprocessing `v0.5.2`, CellPatcher `v0.5.0`, normalization `v0.5.0` declared there, D-h; was `cc9820f` from MorphoEmbed #56) | Standard (PL1 `parent_labels`: no `parent_labels_support` declared; objects refused by the resolver, a patch region read as its area; channels and scaling by canonical ID, Spec `v04`; MorphoEmbed reads no run itself) |
| CellPatcher | [`69a58b3`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/69a58b3e2f89b318364c4c1252c54caf676fb6bb) | 2026-11-12 | [CellPatcher #104](https://github.com/CellMigrationLab/CellPatcher/pull/104) (merged as `63e8f5e`; W3: preprocessing `v0.5.2`, normalization `v0.5.0`; was `b4b1008` from CellPatcher #99, `6d22761` from #97) | Standard (P32 `condition_id`/`technical_repeat_id` and P25 tests; P27; PL1 `parent_labels`: objects refused, random-mode area `parent_labels_as_area`) |

For the unpinned bricks the last column is the Stage 2 item that will make the brick read a
Spec-defined artefact (per the 2026-11-09 survey, preprocessing is the only brick that reads one
today). The file set for each is decided in its Stage 2 PR; fill in the first four columns then.

## The settings module (ADR 0011)
The vendored runtime module `src/<pkg>/_brick_settings.py` has its own pin, `src/<pkg>/_brick_settings.PIN`, written by [`tools/vendor_settings.py`](../tools/vendor_settings.py) and independent of the fixtures pin above. Rows read from each brick's `main` on 8 December 2026; update a row when a brick re-pins:

| Brick | Settings module pinned at | PR |
|---|---|---|
| morphobricks-preprocessing | `ce7c0c7` (blob `e191968`) | on `main` |
| morphobricks-normalization | `ce7c0c7` (blob `e191968`) | on `main` |
| CellPatcher | `ce7c0c7` (blob `e191968`) | on `main` |
| MorphoFeature | `ce7c0c7` (blob `e191968`) | on `main` |
| fiberfeatures | `ce7c0c7` (blob `e191968`) | on `main` |
| MorphoObjects | `ce7c0c7` (blob `e191968`) | on `main` |
| MorphoRelate | `ce7c0c7` (blob `e191968`) | on `main` |
| MorphoEmbed | `ce7c0c7` (blob `e191968`) | on `main` |
| MorphoCoverage | `a86653b` (blob `e191968`, the same bytes) | on `main` |

**Not re-vendored in the coordinated release** (owner decision of 8 December 2026). The Spec's
`tools/brick_settings.py` changed after blob `e191968`: `save_settings` now keeps a file's mode
instead of leaving it at 0600 (Spec issue #61). Vendored into preprocessing, the new helpers
duplicate its `_io.py` writer, so G5 reports 4 new problems there. The release keeps blob
`e191968` in every brick, and `vendor_settings.py` is not run for it: its default is `HEAD`. The
re-vendor follows the release, together with the removal of preprocessing's duplicate.

**21 December 2026 (owner answers D1, D3, iu-S2; [ADR 0011 amendment](adr/0011-brick-settings.md#amendment-of-21-december-2026-strict---set-replay-and-one-atomic-writer)).**
The module gains the one strict `--set` parser, the replay of a run's record into a new folder, and the one
atomic writer (blob `8f4ea7e`). Each brick re-vendors it in the WAVE1 re-pin and deletes its own `--set` parser
and atomic writers in the same PR; update its row above then.

**Later on 21 December 2026 (fixes from the external review `ju`):** the module changed after blob `8f4ea7e` (the replay
checks, `--set` keys and values, `set_values` nested keys; no name or signature changed). No brick calls the replay yet,
so each brick re-vendors with its next pull request; none is needed for this alone.

## The gates (ADR 0014 S9)

The shared gates `tools/gates/` have their own pin, `tools/gates.PIN`, written by
[`tools/vendor_gates.py`](../tools/vendor_gates.py). Read on 8 December 2026 (Spec issue 109); a coordinated
release pins every participating brick to one gate revision, and its gate runs use Python 3.11
([the gate interpreter](../tools/gates/README.md), Spec issue #103):

| Brick | `main` | Release branch or PR |
|---|---|---|
| morphobricks-preprocessing | none | `integration/v0.10.1` (PR 623): `cfc6990` (tag `spec-2026-12-08`) |
| morphobricks-normalization | `cfc6990` (tag `spec-2026-12-08`) | PR 139: `cfc6990` |
| CellPatcher | `3ea85e5` (tag `spec-2026-12-06.1`) | none open |
| MorphoFeature | `3ea85e5` | none open |
| fiberfeatures | none | PR 273: `3ea85e5` |
| MorphoObjects | `3ea85e5` | PR 93: none (branched before the gates; needs `main` merged) |
| MorphoRelate | `3ea85e5` | none open |
| MorphoEmbed | none | PR 88: `3ea85e5` |
| MorphoCoverage | `3ea85e5` | PR 676: `3ea85e5` |

Gate jobs read on 8 December 2026: preprocessing (`integration/v0.10.1`) and MorphoCoverage run
their gates on 3.11. normalization's `gates` job runs on 3.12 (`29b26b8`). At that commit its gates
report 0 findings on 3.11, 3.12 and 3.13 alike, so the verdict is unchanged, but the job should move
to 3.11 at its next re-pin. The private bricks' workflows were not read.

## The changelog tool

The shared changelog tool `tools/changelog.py` has its own pin, `tools/changelog.PIN`, written by
[`tools/vendor_changelog.py`](../tools/vendor_changelog.py) ([vendoring.md](vendoring.md#the-changelog-tool-one-tool-its-own-pin)).
No brick vendors it yet (21 December 2026); add a row when a brick's adoption pull request merges.

| Brick | `main` | PR |
|---|---|---|
