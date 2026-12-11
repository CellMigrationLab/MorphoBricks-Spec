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
The vendored runtime module `src/<pkg>/_brick_settings.py` has its own pin, `src/<pkg>/_brick_settings.PIN`, written by [`tools/vendor_settings.py`](../tools/vendor_settings.py) and independent of the fixtures pin above. Rows read from each release candidate (see the gates table below) on 9 December 2026; update a row when a brick re-pins:

| Brick | Settings module pinned at | PR |
|---|---|---|
| morphobricks-preprocessing | `ce7c0c7` (blob `e191968`) | on the candidate |
| morphobricks-normalization | `ce7c0c7` (blob `e191968`) | on the candidate |
| CellPatcher | `ce7c0c7` (blob `e191968`) | on the candidate |
| MorphoFeature | `ce7c0c7` (blob `e191968`) | on the candidate |
| fiberfeatures | `ce7c0c7` (blob `e191968`) | on the candidate |
| MorphoObjects | `ce7c0c7` (blob `e191968`) | on the candidate |
| MorphoRelate | `ce7c0c7` (blob `e191968`) | on the candidate |
| MorphoEmbed | `ce7c0c7` (blob `e191968`) | on the candidate |
| MorphoCoverage | `a86653b` (blob `e191968`, the same bytes) | on the candidate |

**Not re-vendored in the coordinated release** (owner decision of 8 December 2026). The Spec's
`tools/brick_settings.py` changed after blob `e191968`: `save_settings` now keeps a file's mode
instead of leaving it at 0600 (Spec issue #61). Vendored into preprocessing, the new helpers
duplicate its `_io.py` writer, so G5 reports 4 new problems there. The release keeps blob
`e191968` in every brick, and `vendor_settings.py` is not run for it: its default is `HEAD`. The
re-vendor follows the release, together with the removal of preprocessing's duplicate.

## The gates (ADR 0014 S9)

The shared gates `tools/gates/` have their own pin, `tools/gates.PIN`, written by
[`tools/vendor_gates.py`](../tools/vendor_gates.py). Read from the release candidates themselves on
9 December 2026 (Spec issue 109), not from their `main` branches: a coordinated release pins every
participating brick to one gate revision, and its gate runs use Python 3.11
([the gate interpreter](../tools/gates/README.md), Spec issue #103).

| Brick | Release candidate | Candidate head | `tools/gates.PIN` commit | Settings module pin (blob) | Gates vs Spec `main` |
|---|---|---|---|---|---|
| morphobricks-preprocessing | `integration/v0.10.1` (PR 623) | `7d9b8fd` | `3e0c276` | `ce7c0c7` (`e191968`) | lags |
| morphobricks-normalization | `main` | `4a7f9f1` | `3e0c276` | `ce7c0c7` (`e191968`) | lags |
| CellPatcher | `main` | `012b737` | `3e0c276` | `ce7c0c7` (`e191968`) | lags |
| MorphoFeature | `main` | `1a1361a` | `3e0c276` | `ce7c0c7` (`e191968`) | lags |
| MorphoRelate | `main` | `1168fa5` | `3e0c276` | `ce7c0c7` (`e191968`) | lags |
| MorphoCoverage | `main` | `c7b8367` | `3e0c276` | `a86653b` (`e191968`) | lags |
| MorphoObjects | PR 93 (`claude/cool-euler-3w12b3`) | `01cf36b` | `3e0c276` | `ce7c0c7` (`e191968`) | lags |
| MorphoEmbed | PR 88 (`claude/confident-hopper-ibfg8l`) | `3ac35ed` | `3e0c276` | `ce7c0c7` (`e191968`) | lags |
| fiberfeatures | PR 273 (`claude/sleepy-keller-etp4ba`) | `72b0129` | `3e0c276` | `ce7c0c7` (`e191968`) | lags |

Every candidate pins the same gates commit,
[`3e0c276`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/3e0c2766a2d294d3eb6131e3052eaf1f25724dff),
with the same `tree = 0e3710e70736547f4b32bc1b6b9876af2ba5cabf`, and the same settings blob `e191968`.
Spec `main` (`f67d9d4`) has a newer `tools/gates/` tree (`54ce5a6`): `README.md`, `documentation.py`,
`documentation_usage.py`, `entry_gates.py` and `gates.py` changed after `3e0c276`. **All nine candidates
lag**; none pins `f67d9d4`. Whether the release re-vendors them or ships on `3e0c276` is for the owner to
decide; `vendor_gates.py --check` passes on every candidate against its own pin, so the lag is a choice of
revision, not a damaged copy. The fixtures pins above were checked against each candidate's
`tests/spec_fixtures/PIN.toml` and are unchanged.

The earlier rows of this table (`cfc6990`, `3ea85e5`, tags `spec-2026-12-08` and `spec-2026-12-06.1`) are
superseded: they were read on 8 December 2026, before the candidates re-pinned to `3e0c276`.
normalization's `gates` job ran on Python 3.12 at `29b26b8`; its gates report 0 findings on 3.11, 3.12
and 3.13 alike, so the verdict is unchanged, but the job should move to 3.11 at its next re-pin. The
private bricks' workflows were not read.
