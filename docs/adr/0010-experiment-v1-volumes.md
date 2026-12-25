# ADR 0010: experiment-v1 volumes (Z-stacks described and handed off without projection)

- **Status:** **Accepted** by the owner on 3 December 2026 ("accept the ADR"), after ADR 0009;
  its normative text is written into the normative files and the resolver version 5 reference
  rules and goldens are updated in the same change (VC16). Proposed on 24 November 2026.
  Implemented as a draft in CellMigrationLab/morphobricks-preprocessing#617 (owner request of
  2 December 2026), not merged: it lands only after ADR 0009's P-2 is implemented in MorphoFeature. *Amended 21 Dec 2026, owner answers of 21 Dec afternoon (stale status line):* draft #617 is not
  merged and is superseded; its record and hand-off parts (run manifest 7 with the extended `pixel_sizes`,
  `checks` and `W_AXIS_UNCALIBRATED`; resolver contract 5 with `z_indices`; `RunInputs.check_consumer`) are on
  preprocessing `main`, released from v0.11.0. What remains for Z-stacks is tracked in the preprocessing
  roadmap (PP4). The owner decisions it encodes
  (preprocessing#438, owner comments of 23 and 24 November 2026, the order decided for this
  work, and the owner decisions of 26 November 2026) are recorded below as accepted inputs and are not reopened. What this ADR adds is their
  encoding: what a described volume is, its Z calibration, how a volume is recorded in a run,
  which existing refusals change and in which order, what stays refused, and the versioning
  impact. Everything that is a choice, not an owner decision, is listed under
  [modelling choices](#modelling-choices-for-the-owners-review) with its alternatives; the
  questions left for the owner are under [open questions](#open-questions-for-the-owner).
  **Revised** with the owner decisions of 26 November 2026 (VZ8-VZ12 below): the five open questions
  of the first draft are answered, VZ3 is narrowed and VZ5 is replaced (see
  [decision history](#decision-history)). At that revision the status was **Proposed**. **Revised again** with the
  owner's answers of 26 November 2026 to the eight questions that revision raised (VZ13-VZ20 below):
  ADR 0009 was amended on its own branch (O9 three `volume_support` values, O10
  `requires_calibration`), the recorded calibration code is one `W_AXIS_UNCALIBRATED` naming the
  axis, and no question is open.
  **Revised a third time (30 November 2026)** after the review of 30 November 2026 on the PR
  (verdict "accept after listed fixes"; [revision](#revision-after-the-review-of-30-november-2026)):
  rebased on Spec `main` `ce7c0c7` (ADR 0011 accepted), every cited line re-read, and the two
  blockers (B1 statistics under ADR 0011's normalization scopes; B2 the default `z = 0` of
  `read_plane`) and nine important points (I1-I9) answered. Nothing an owner decided is changed;
  what the revision chose is added to the [modelling choices](#modelling-choices-for-the-owners-review)
  (12-16) for the owner's tick.
  **Owner answers of 30 November 2026** (VZ21-VZ27 below) settle every choice that revision left
  open; no question is open.
  **Owner answers of 2 December 2026 (VZ30-VZ35)**, given on the draft implementation
  (morphobricks-preprocessing PR 617), settled the questions it raised; at that revision the status was
  **Proposed** and no earlier decision is reversed (VZ31 clarifies VZ4, VZ8 and VZ19).
- **External review (VZ7, VZ22): held on 30 November 2026** on revision `93ba104`
  ([the review, verbatim on the PR](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/57#issuecomment-7270052638)). Verdict "accept after listed fixes", seven blockers
  (B1-B7), fourteen important points (I1-I14), eight minor points (M1-M8), 28 proposed scenarios,
  no challenge to any owner decision. **Revised a fourth time** to answer every finding
  ([responses](#external-review-of-30-november-2026--responses)); the two interface choices the
  review left to the owner are VZ28 and VZ29. The new rules are collected under
  [the volume run contract](#the-volume-run-contract-vc1-vc16-external-review) (VC1-VC16).
- **Is** prerequisite **P-1** of [ADR 0009](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/55)
  (consumer manifest, draft PR #55, branch `claude/adr-0009-consumer-manifest`; current cross-references
  are to its revision `793ccae`, which holds P-3 and VZ27's combined bump; history: first read at
  `d2dfbcc`, its O9 and O10 amendment made for this ADR at `35cb15d`): "the #438 normative amendment of experiment-v1 §1
  (separate, not written here) ... which volumes may be described, how §8's homogeneity reads `Z`,
  and that histograms, normalization and QC are recorded as not computed for them". It is the gate
  for morphobricks-preprocessing#438.
- **Order (owner decision of 24 November 2026, #438):** Stable 1, then ADR 0009 accepted, then
  this amendment, then #438. This ADR is therefore not offered for acceptance before ADR 0009 is
  accepted, and #438's first step MUST NOT land before both this ADR and ADR 0009's P-2
  (MorphoFeature's Z and mixed runtime guard) are accepted and P-2 is implemented.
- **Amends, on acceptance:** [`experiment-v1.md`](../experiment-v1.md) §1 (the 2-D-only scope
  sentence), §4.5 (one paragraph: masks of volumes), §4.7 (the "belongs to" text of the `axes`
  row; the forbidden names do **not** change), §7 (an amendment of v1, no new version), §8 (the
  reading of `R_UNIT_NOT_HOMOGENEOUS` for `Z`; one recorded calibration warning
  `W_AXIS_UNCALIBRATED` with its axis, which records and never refuses (VZ12, VZ17, VZ18); one recorded warning
  `W_MIXED_PLANES_AND_VOLUMES`); [ADR 0002](0002-shared-request-resolver.md) AR3
  (the next resolver contract version: a `plane` request on a volume is served only for the Z
  indices it names explicitly, never by expanding Z; one new resolver code `A_Z_INDEX_NOT_IN_IMAGE`);
  [ADR 0008](0008-plane-histograms-v6.md) (a volume has no row; no table version change); the
  [conformance plan](../conformance-plan.md) §4 row "Volume" and new scenarios; the
  [roadmap](../roadmap.md) §4 bullet on `shared`/`axes`, §5 bullet on 3-D and §9 sentence on
  3-D. The replacement text of every one of them is given verbatim
  [below](#proposed-normative-text); it is written into the normative files only on acceptance.
  No fixture, golden or validator changes in this PR. The one tool change is the consistency test's
  list of codes a proposed ADR may name before acceptance (`tools/test_spec_consistency.py`,
  `PROPOSED_CODES`: `A_Z_INDEX_NOT_IN_IMAGE`, allowed in this file only until acceptance moves it to
  the resolver codes).
- **Base:** MorphoBricks-Spec `main` `ce7c0c7` (merged into this branch; first drafted on
  `232fb38`). Evidence re-read on 30 November 2026 at morphobricks-preprocessing `main`
  `614d52eba4b6f992c024af03000a5b931fd89eed` (after `declare-masks`, preprocessing issue 587, and
  the ADR 0011 settings, `50a0f76`; first read at `b683c7c`), MorphoFeature `main`
  `863f62e2c8af146afb181f51b883b7f9e40cd172` and morphobricks-normalization `main` `a58ced4`. Line
  numbers below are at those commits.
- **Why a new ADR file.** Like ADR 0006: an amendment of experiment-v1 with its own decision set,
  refusal and record, that also touches the resolver contract (ADR 0002) and the histogram table
  (ADR 0008). It changes no accepted decision of ADR 0001, 0002, 0005, 0006 or 0008.

## Context

experiment-v1 §1 says: "v1 analyses 2-D planes only. A Z stack is projected by a recorded
preprocessing step (preprocessing #176) before it is described; the file has no Z, axes or
shared-plane field." §4.7 forbids `axes`, `shared`, `plane_scope`, `z` and `projection` with the
reason "v1 is 2-D only". There are two Z gates in preprocessing today (re-checked at `614d52e`):

1. **The description step.** `check_metadata(files, allow_z=False)` (`metadata.py:391-433`, through
   `_check_counts` at `:572-578` and `header_depth_slices` at `:566-569`) and the role-based check of
   the axis review (`axis_review.py:368-382`) both call `size_checks.z_stack_issues`
   (`size_checks.py:46-80`), which refuses every image with more than one depth slice as
   `z_stack_not_supported`. The notebook's projection card (`notebook_projection.py:1-24`) offers
   recorded 2-D copies; the option *Keep the 3-D stacks for 3-D-capable tools* is shown greyed
   out. `conversion_plan.py:150-151` drops the Z error only when a projection is planned.
2. **The hand-off.** `RunInputs.resolve_request` (`run_inputs_resolve.py:132`) calls
   `volume_refusals` (`run_inputs_request.py:557-598`): a `volume` request without
   `Capabilities.volume_support` is `A_VOLUME_NOT_SUPPORTED`, and so is a `binary_mask_policy` on a
   position with more than one Z plane, with or without the capability (ADR 0005 BM5). They are
   appended after the mask and RGB refusals (`run_inputs_resolve.py:120-132`). A `plane`
   request on a Z-stack is **not** refused: `plane_selections` (`run_inputs_request.py:478-482`)
   returns one selection per `(t, z)`, so a volume would be served as separate planes.
   `RESOLVER_VERSION = 3` in the code (`run_inputs_request.py:61`); the Spec's current contract is
   version 4 (ADR 0002 AR12, accepted, not yet in this code).

Further facts at `614d52e` (and at normalization `a58ced4`, MorphoFeature `863f62e`) shape the
encoding:

- **The Z and T counts of a run's image come from its histogram rows.** `_fov`
  (`run_inputs.py:569-596`) sets `z_count = max(zs) + 1` (`:595`) with
  `zs = {r.z for r in rows} or {0}` (`:580`). An image with **no** histogram row gets
  `z_count = 1` silently. The manifest's `FileEntry` (`manifest_files.py:38-117`) records `axes`,
  `singleton_roles`, `plane_count` and `pixel_sizes`, but no per-role size. Disabling histograms
  for volumes (CM5 / #438) without changing this would turn every volume into a one-plane image
  without a word. Every reader of `Fov.z_count` inherits it, among them the segmentation hand-off's
  2-D guard (`segmentation_handoff.py:555-557`) and the tissue-mask card (`notebook_tissue_mask.py:59-60`).
- **Direct reads outside the resolver.** `RunInputs.read_plane(fov, z=0, t=0, ...)`
  (`run_inputs.py:332-333`) has a default `z = 0`: called without `z` on a Z-stack it returns the
  first slice. `read_image` (`:370-376`) calls `read_plane(fov)` and returns a lazy
  `(T, Z, C, Y, X)` array of the whole image to any caller. `read_window` already requires `t` and
  `z` as keywords (`run_inputs_window.py:65-71`). `read_mask` takes `z = None`
  (`run_inputs_mask.py:68-69`), but the reader **refuses** an omitted `z` on a mask with several Z
  planes ("say which one to read", `masks/read.py:128-134`) and returns a 2-D `YX` plane only
  (`:95-96`): there is no whole-volume mask read today. `read_objects(selection, mask_id, t, z)`
  (`run_inputs_mask.py:89-140`) checks the coordinate and the mask use, but not that `(t, z)` is
  one of `selection.planes`.
- **Acquisition sizes come from statistics rows.** Besides `z_count` and `t_count`, `_fov` sets
  `c_count = rows[0].channel_count if rows else len(entry.channel_names) or 1` and
  `plane_ids = tuple(r.plane_id for r in rows)` (`run_inputs.py:580-597`); `FileEntry.plane_count`
  is "Number of rows the file has in the table" (`manifest_files.py:57-58`). The identity check
  refuses a FOV whose `c_count` differs from its unit's channels (`run_inputs_semantic.py:158-187`).
- **The statistics artifacts are mandatory.** `RunInputs.open` always resolves and checks the
  histogram table (`run_inputs.py:276-278`); ADR 0008 requires both table digests always; the v6
  reference validator refuses a table with no row (`tools/plane_histograms_v6.py:232-233`), and
  normalization refuses to write or read one (`csv_io.py:241-243`, `:345-349`). Staging names a
  file from `records[0]` (`run/staging.py:113-138`). The QC table is read by path
  (`image_qc_table.py:167-183`); `RunInputs.records` is a public attribute (`run_inputs.py:199-221`).
- **The calibration codec is shared.** `RecordedSize`'s `sizes_to_data`/`sizes_from_data` also write
  and read the conversion record (`conversion_record.py:194`, `:220`) and the projection record
  (`projection_record.py:303-316`), both at their own versions.
- **Statistics are read table-wide.** `RunInputs.histograms()` (`run_inputs.py:378`) returns every
  row of the table; there is no per-image request a volume could be refused on. The normalization
  brick reads the table by path (`csv_io.py:284-298`), not through `RunInputs`.
- **Normalization scopes (ADR 0011, accepted 29 November 2026).** The shared scope words are
  `biological_repeat | fov | plane | patch`, default `biological_repeat` (ADR 0011, migration row 1
  and owner decision 4). In normalization, `biological_repeat`, `fov` ("all Z and T planes of one
  image") and `plane` ("one Z and T of one image") group rows of the plane-histogram table
  (`scopes.py:76-81`, `settings.py:105-107`); `patch` is not fitted from the table: "Fit patch
  parameters from the patch's own pixels" (`scopes.py:69-75`). fiberfeatures chooses its settings
  section by calibration (`section_by = "calibration_unit"`: `pixels` or `um`, ADR 0011).
- **The run manifest has no list of checks.** `RunManifest.to_dict` (`manifest.py:246-307`) records
  settings, mapping, files, masks, the intensity-check settings, `image_qc`, the projection and
  links, but no list of issues or warnings; warnings are shown in the run report only.
- **Z calibration already has a home outside the description.** `calibration.py:1-29`: for X, Y
  and Z a size comes from the header (`header`), from `calibration.csv` (`stated`), or is stated as
  deliberately uncalibrated (`pixels`); an axis with none is uncalibrated; a Z size is kept only for
  images that have the `Z` role, whatever its size (`fit_to_roles`, `:365-`). Each image's entry
  records `pixel_sizes`, one `{role, value, unit, source}` per role `X`, `Y`, `Z`, `T`, with `source`
  `header`, `stated`, `pixels` or `null` (nothing gives a size) and `unit` an OME-NGFF name such as
  `"micrometer"` (`recorded_sizes.py:20-55`, `manifest_files.py:117,222`). `RunInputs.pixel_sizes`
  (`run_inputs.py:322-330`) returns them; MorphoFeature reads them through `fov_calibration`
  (MorphoFeature `calibration.py:125-163`). Nothing is guessed. No issue code names an
  uncalibrated axis today. experiment-v1 §1 and §4.7 keep calibration out of `morphobricks.toml`.
- **Masks already carry Z.** A mask's axes may include `Z` and `T` (`masks/model.py:28`,
  `masks/stated.py:27`); the masks of one image must have the image's depth slices and time points,
  and a 2-D mask is never shared by the planes of its image (`masks/checks.py:41-51` and `:226-`,
  owner decision of 5 November 2026). The mask step scans a Z mask one plane at a time and never
  matches objects across planes (`mask_scan.py:41-44`). Segmentation hand-off and the tissue-mask
  card refuse Z or T stacks (above); a projection is refused while masks have depth slices
  (`projection_masks.py`, `projection_issues.py:95-`). `declare-masks` (`mask_declare.py`,
  preprocessing issue 587) is a second route that republishes `morphobricks.toml`: it writes mask
  declarations only, and its masks pass the same mask checks.
- **MorphoFeature.** It has no consumer manifest and no `volume_support`; `run_config._planes`
  (`run_config.py:451-456`) expands every `(t, z)` of an image into planes. ADR 0009's P-2 is not
  implemented.

## Decisions

### Owner decisions (recorded as accepted inputs; not reopened by this ADR)

From morphobricks-preprocessing#438 (issue body and owner comments of 23 November 2026, and the
owner comment of 24 November 2026), and the instructions for this amendment:

| # | Decision | Source |
|---|---|---|
| VZ1 | **The Z gate moves from the description step to the hand-off.** A Z-stack can be described, tagged and calibrated as a stack; projection stays an explicit, recorded choice with no default, offered beside keeping the stacks. The hand-off is the one hard gate | #438 title and proposal; comment 2 ("lift the description-step refusal; describe, tag and calibrate volumes; write masks; hand volumes only to consumers that declare `volume_support`") |
| VZ2 | **Histograms, normalization and QC metrics are disabled for volumes at first** (per volume later). The run records "not computed: volume"; never an empty table, zeros, or a per-plane result passed off as the volume's. The notebook says so where the step would run. A consumer that asks `RunInputs` for them on a volume gets a **coded refusal**, never missing data treated as absent, never a fallback to raw or per-plane values. 2-D images in the same run are unaffected | #438 comment 2 (replaces comment 1's per-volume plan for the first step); ADR 0009 CM5 |
| VZ3 | **A Z run only goes to volume-capable bricks.** Nothing splits a volume into slices for a plane-only consumer. *Narrowed by VZ11 (26 November 2026): nothing splits a volume **implicitly**; a plane request that names its Z indices explicitly is served and recorded* | #438 comments 2 and 3; ADR 0009 CM5 |
| VZ4 | **Mixed 2-D/3-D runs:** refused by MorphoFeature (and any consumer that needs one unit per run); **only warned** in preprocessing, which can publish such a description; the warning names the counts of each kind, says MorphoFeature will refuse the run as it stands (split, or project the stacks), and is **recorded in the run's checks**, not only shown | #438 comments 4 and 5; ADR 0009 CM5 |
| VZ5 | ~~**Z calibration is mandatory for a described volume and never guessed**~~ *Replaced by VZ12 (26 November 2026): never guessed; when unknown it is recorded as unknown with a code, and it blocks neither `describe` nor publication* | #438 "Tests": "A Z stack is described and published without projection, and its Z calibration is mandatory and never guessed" |
| VZ6 | **Order:** Stable 1, then ADR 0009 accepted, then this amendment, then #438 | #438 comment of 24 November 2026 |
| VZ7 | **This design gets an external review round** (ChatGPT) before acceptance | owner practice for important designs |

### Owner decisions of 26 November 2026 (recorded, accepted; not reopened by this ADR)

They answer the five open questions of the first draft (one per decision) and are encoded below
where marked with their ID.

| # | Decision | Answers |
|---|---|---|
| VZ8 | **Volumes and plane images mixed in one unit** (a biological repeat or a condition): preprocessing **warns** and records the warning in the run report (`W_MIXED_PLANES_AND_VOLUMES`); it does **not** refuse, and `R_UNIT_NOT_HOMOGENEOUS` is not raised for Z extent. MorphoFeature still refuses every mixed plane/volume run for now (ADR 0009 P-2) | open question 1, modelling choice 7 |
| VZ9 | **X and Y calibration of a volume: the same rule as for a plane image.** Never guessed: the user enters it, or it is recorded as unknown with a coded reason. Nothing stricter is required of a volume | open question 2, modelling choice 4 |
| VZ10 | **Volume (3-D) label masks are accepted in the first Z release**, with the same identity checks as 2-D masks: a mask is paired with its image by recorded identity (FOV key, mask ID, file), and an object is identified by FOV key, mask ID, time point and value, never by its numeric label alone | open question 3, modelling choice 5 |
| VZ11 | **Plane requests on a volume are allowed when the consumer asks explicitly** ("if the consumer asks, they can have it"). Preprocessing records what is available: volume or plane, Z count, and the calibration of each axis, unknowns included. It can optionally read what each consumer accepts (its declared requirements, [ADR 0009](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/55)'s consumer manifest), so that a mismatch fails early, at `describe` or at the hand-off, not late. A plane request MUST be explicit and recorded (the Z index or indices); it is never an implicit projection and never a silent expansion of Z into planes. **This reverses the owner decision of 23 November 2026** ("no per-plane opt-in; `run_config._planes` stops expanding Z"; #438 comment 3) for explicit requests only | open question 4, modelling choice 8 |
| VZ12 | **An uncalibrated Z (`R_VOLUME_Z_UNCALIBRATED`) does not block `describe`.** The run records "Z step unknown" with that code. A consumer that needs a Z step refuses early through its declared requirements. The user can enter the step; it is never guessed. *Code renamed and merged by VZ17 and VZ18: `W_AXIS_UNCALIBRATED` with `axis = "z"`* | open question 5, modelling choice 3 |

### Owner answers of 26 November 2026 to the second round (VZ13-VZ20; recorded, accepted)

They answer the eight questions the first revision raised (its Q1-Q8), in that order.

| # | Answer | Encoded |
|---|---|---|
| VZ13 | **ADR 0009's `volume_support` takes three values:** `none`, `planes` (accepts explicit `z_indices` of volumes) and `volumes` (whole volumes). ADR 0009 is amended on its own PR (O9) and CM5 routes Z runs by them | ADR 0009 O9 at `35cb15d`; [plane requests](#plane-requests-on-a-volume-vz11), [interactions](#interactions) |
| VZ14 | **Calibration needs are added to consumer-manifest v1** (`requires_calibration`, for example `["x", "y", "z"]`). Preprocessing checks them at `describe` and at the hand-off and refuses early, naming the consumer. This revises ADR 0009 CM4, recorded there | ADR 0009 O10 at `35cb15d` (kind `calibration` of `R_CONSUMER_DIMENSIONS_NOT_ALLOWED`) |
| VZ15 | **MorphoFeature:** P-2 stays for now. Later MorphoFeature may serve volumes through explicit `z_indices`, by its own reviewed change | [prerequisites](#prerequisites-and-order) |
| VZ16 | **ADR 0005 BM5 is kept:** a binary-mask conversion on a position with Z > 1 is refused, also for an explicit plane request | [plane requests](#plane-requests-on-a-volume-vz11), P65 |
| VZ17 | **Rename `R_VOLUME_Z_UNCALIBRATED` to `W_VOLUME_Z_UNCALIBRATED`** | Subsumed by VZ18 (below) |
| VZ18 | **One reason code for any unknown axis**, written on every image record (planes and volumes), naming the axis (for example `W_AXIS_UNCALIBRATED` with `axis` x, y or z); check whether the per-axis volume code is still needed, prefer one code | **One code, `W_AXIS_UNCALIBRATED`.** A per-axis volume code is not needed: `W_VOLUME_Z_UNCALIBRATED` would say exactly what `W_AXIS_UNCALIBRATED` with `axis = "z"` says on a volume's record (a plane image has no Z step to lack), so VZ17's name is never introduced |
| VZ19 | **The mixed planes/volumes warning applies at run, condition, biological-repeat and imaging-unit level** and lists each place that mixes them. Confirmed | [the mixed-run warning](#how-a-volume-is-recorded-in-a-run) (unchanged) |
| VZ20 | **An unknown Z step never blocks anything in preprocessing:** not `describe`, not the run, not publication. Only a consumer that declares the need (VZ14) refuses, early and by name. Confirmed | [Z calibration](#what-a-described-volume-is) |

### Owner answers of 30 November 2026 to the third revision (VZ21-VZ27; recorded, accepted)

They answer the questions the revision after the review of 30 November 2026 left for the owner
(modelling choices 10 and 12-16, VZ7, and the review's minor points M1, M2 and M5).

| # | Answer | Encoded |
|---|---|---|
| VZ21 | **`patch`-scope normalization of a volume's explicit planes is refused** in the first Z release, like every other scope (modelling choice 12) | [statistics table](#how-a-volume-is-recorded-in-a-run), P64 |
| VZ22 | **VZ7's external review is held before acceptance**, not waived | Status |
| VZ23 | **Modelling choices 13-16 accepted as written:** one calibration record (`pixel_sizes` extended); the statistics entry points; the direct-read refusals; `z_indices` inside `fov_scope` and `scope_digest` | As written |
| VZ24 | **`W_AXIS_UNCALIBRATED` is written for `pixels` as well as `unknown`** (modelling choice 10, review M7) | As written |
| VZ25 | **The per-image field is named `image_kind`** (`"plane"` or `"volume"`), not `spatial_unit` (review M1) | Throughout |
| VZ26 | **`plane_statistics` is the enumeration `"computed" \| "not_computed_volume"`** (review M2) | Throughout |
| VZ27 | **One combined version bump:** ADR 0008, ADR 0009 and this ADR share one run-manifest version when they land in one release, and AR12 and this ADR share one resolver version when implemented in one wave (review M5) | [versioning](#versioning-and-compatibility) |

### Owner answers of 30 November 2026 to the external review (VZ28, VZ29; recorded, accepted)

| # | Answer | Encoded |
|---|---|---|
| VZ28 | **A whole volume label mask is read by a separate method, `read_mask_volume`**; `read_mask` keeps refusing an omitted `z` on a multi-plane mask (external review B3, its preferred option) | VC9 |
| VZ29 | **A run whose included images are all volumes publishes no histogram table and no QC table**; the manifest records explicitly that they were not computed, and ADR 0008 is amended for this state (external review B1, its preferred option). The table schema stays version 6 | VC1 |

### Owner answers of 2 December 2026 on the draft implementation (VZ30-VZ35; recorded, accepted)

They answer the questions of the draft implementation (morphobricks-preprocessing PR 617). None
reverses an earlier decision.

| # | Answer | Encoded |
|---|---|---|
| VZ30 | **`W_AXIS_UNCALIBRATED` is one run-level warning.** One object in `checks` and one warning in the run report list the axes and how many images lack each; each image's `pixel_sizes` still records `unknown` or `pixels` with the `reason`. Amends VZ18's "once per axis" | [the run's checks](#how-a-volume-is-recorded-in-a-run), VC5 |
| VZ31 | **Mixed plane/volume runs: preprocessing checks and informs, never refuses** (a clarification of VZ4, VZ8 and VZ19, not a reversal). The mix is checked at every point preprocessing can: as soon as the roles are confirmed (the axis review: the notebook's Axes step and its keep-or-project card, `check` on the command line), and at the run. The warning `W_MIXED_PLANES_AND_VOLUMES` gives the counts of plane images and volumes, each place that mixes them (VZ19), what it means downstream (bricks that need one kind per run, such as MorphoFeature, refuse it) and the fix (split into two experiments, or project the stacks); it is recorded in the run's `checks` and shown again in the run summary. Consumers that need one kind refuse (ADR 0009 `mixed_volumes`, P-2) | [the mixed-run warning](#how-a-volume-is-recorded-in-a-run) |
| VZ32 | **The keep-or-project choice is recorded.** The run manifest records `z_handling`: `null` (no Z-stack to choose for), `"kept"` (volumes kept, without projection) or `{"projected": <method>}` (a run on projected copies). Keeping is an explicit choice with no default: a run with volumes needs it (notebook *Keep the 3-D stacks*, command line `run --keep-z-stacks`, `RunMode(keep_z_stacks=True)`), given or recorded by the earlier run; without it the run stops before any read (`z_stacks_not_chosen`, a preprocessing issue code) | [How a volume is recorded](#how-a-volume-is-recorded-in-a-run), VC3, VC15 |
| VZ33 | **The `VOLUME_STATISTICS_NOT_COMPUTED` message names what is not computed in words**: "Plane histograms are", "Normalization is", "QC metrics are not computed for volumes" | VC6 |
| VZ34 | **VC11 is implemented on the confirmed roles, as written**, so a plain stack confirmed `ZYX` joins a unit of `YX` images | VC11 (unchanged) |
| VZ35 | **Accepted as built:** modelling choices 17-20; ADR 0002 AR12 implemented in the same wave (resolver contract version 3 to 5, VZ27); `convert` without `--project` keeps volumes as named-axis copies; `RunInputs.check_consumer` is public (a consumer's own guard of its `volume_support`, `mixed_volume_support` and `requires_calibration`, VC10). *Amended 21 Dec 2026, owner answer D2: it is every consumer's runtime dimension guard, with the one code `R_CONSUMER_DIMENSIONS_NOT_ALLOWED` (VC10)* | Modelling choices, VC10, the refusal table |
| VZ36 | **First volume consumers (owner answer of 2 December 2026, before acceptance).** fiberfeatures takes full 3-D volumes: it declares `volume_support = "volumes"` (ADR 0009) and its own whole-run guards, in its own reviewed change in the resolver-version-5 wave. The 3-D optical-flow brick (guijacquemet/LabConstrictor-OpticalFlow3D, to become a MorphoBricks consumer) supports volumes the same way once it consumes preprocessing runs. Both work on stored values: no plane statistics, normalization or QC metric of a volume is computed or applied (VC6, unchanged). Replaces "no consumer declares `volume_support` in Stage 2" | Roadmap §5, §6, §9 (normative text) |
| VZ37 | **Resolver version 3 to 5, as built (owner choice of 3 December 2026, at acceptance).** v0.10.0 shipped resolver contract version 3; AR12 and this ADR ship together in version 5 (VZ27, VZ35) and version 4 is never released. This supersedes decision 2 of 1 December 2026 (MorphoBricks-Spec #66, "the v0.10.0 wave ships the accepted v4"); ADR 0007's status and ADR 0005 BM10 say so | ADR 0005 BM10, ADR 0007 status, VZ27 |

### What a described volume is

- **Definition.** An included image is a **volume** when its **confirmed** `Z` role has size > 1.
  The size of that role is the image's **Z extent** (`z_count`). An image without a `Z` role, or
  whose `Z` role has size 1, is a **plane image**, exactly as today (ADR 0002 AR3: a one-slice
  volume is a plane). Header letters are evidence only; the confirmed roles decide (contract §2,
  `axis_review.py`). A volume with a `T` role of size > 1 is one volume per time point.
- **Nothing in `morphobricks.toml`.** The description stays free of Z, axes, shared planes and
  projection: the five forbidden names of §4.7 stay forbidden, and no field is added. Whether an
  image is a volume is a fact of the image and its confirmed roles, recorded in the run manifest,
  like its channel count and pixel size; it is never a statement in the description that could
  disagree with the image ([rejected alternatives](#rejected-alternatives)). A description of a volume
  experiment is therefore byte-for-byte the same kind of file as a 2-D one (`v01` serves both).
- **Z calibration (VZ12, replacing VZ5).** A volume's Z step is a length when its source is
  `header` or `stated` (`calibration.csv`), with a supported length unit and a finite value > 0 (the
  existing unit rule, `length_units.py`). Otherwise it is **recorded, never guessed**: with no source
  (none in the header, none stated, or a header step in an unsupported unit) the run records the Z
  step as `unknown` with the reason code `W_AXIS_UNCALIBRATED`, `axis = "z"` (VZ18); a Z stated as
  `pixels` (the user's deliberate statement) is recorded as `pixels` with the same code, since it
  gives no length either. Neither blocks `describe`, the run or publication, nor anything else in
  preprocessing (VZ20). The user can enter the step at any
  time (`calibration.csv`), which is a re-run, never an edit of a recorded value. A consumer that
  needs a Z step refuses early through its declared requirements (`requires_calibration` with `z`,
  ADR 0009 O10, checked at `describe --consumer` and at the run, naming the consumer; VZ14) and, on
  every route, through its own runtime guard; it
  never reads an unknown step as 1, as the X step, or as zero. The Z step is never taken from X or Y,
  from another image, from a projection's metadata (already excluded by `fit_to_roles`), or from a
  default. Different Z steps between images are allowed and recorded per image (today's warning
  `different_pixel_sizes` stays a warning).
- **A plane image has no Z step to lack (I3).** On an image whose `z_count` is 1 (no `Z` role, or a
  one-slice `Z`), the `Z` size is recorded as today (a one-slice `Z` keeps its header or stated size,
  `fit_to_roles`), but it never carries `W_AXIS_UNCALIBRATED` and never appears in that warning: the
  code is written for `z` on volumes only, as ADR 0009's `requires_calibration` applies `z` to
  volumes only.
- **X and Y calibration (VZ9).** The same rule as for a plane image, nothing stricter: from the header
  or stated, or stated as `pixels`, or, with neither, recorded as `unknown` with the same one code,
  `W_AXIS_UNCALIBRATED` with `axis = "x"` or `"y"` (VZ18), on plane images and volumes alike. Never
  guessed, never copied from Z or from another image.
- **Where calibration is shown and recorded.** The notebook shows every unknown step on the Axes
  step's calibration card as soon as the roles are confirmed, so the user meets it early; `describe`
  is never blocked by it (calibration is not part of the description, §1). The run manifest records,
  per image and per role, the value and unit, the source (`header`, `stated`, `pixels` or
  `unknown`) and the reason code (`W_AXIS_UNCALIBRATED` or `null`), in the **one** existing record
  `pixel_sizes`, extended ([below](#how-a-volume-is-recorded-in-a-run)); there is no second
  calibration record. Absent stays absent: an unknown step is never written as 0, 1, NaN or an
  empty string.

### How a volume is recorded in a run

All of it in the run manifest (`run_manifest.json`), never in `morphobricks.toml`:

- **Per image, the confirmed sizes.** Every image entry records `z_count` and `t_count`, the sizes of
  its confirmed `Z` and `T` roles (1 for an absent role), and `image_kind`: `"plane"` (z_count = 1)
  or `"volume"` (z_count > 1). Both are written from the confirmed roles at the run and are
  **required** in the new manifest version. `RunInputs.fovs()` reads `Fov.z_count` and `Fov.t_count`
  from these fields, **never** from histogram rows; the `or {0}` default of `_fov` is removed. The
  entry also records `shape`, `c_count`, `plane_count` (physical planes) and `statistics_rows`, so
  that no acquisition size depends on statistics (VC2), and every field is checked against the
  others by the writer and the reader (VC3).
- **Per image, the calibration of each axis: `pixel_sizes`, extended (VZ9, VZ11, VZ12; I2).** The
  existing record stays the **one** calibration record; no `calibration` field is added beside it.
  In the new manifest version each entry of `pixel_sizes` is
  `{"role", "value", "unit", "source", "reason"}`, one per role `X`, `Y`, `Z`, `T` in that order
  (as today), the field set closed and every key required:
  - `role`, `value` and `unit` keep today's meaning and vocabulary: `unit` is an OME-NGFF name
    (`"micrometer"`, `"second"`), `value` a positive finite number for `header` and `stated` and
    `null` otherwise (never 0 or 1);
  - `source` is `header`, `stated`, `pixels` or **`unknown`**. `unknown` replaces today's `null`
    source (nothing gives a size), so that "no size" is written, not left implicit; a `null` source
    is refused in the new version;
  - `reason` is `W_AXIS_UNCALIBRATED` for an `X` or `Y` entry whose source is `unknown` or `pixels`
    (every image) and for a `Z` entry whose source is `unknown` or `pixels` on a volume
    (`z_count` > 1); it is `null` for every other entry, including `Z` on a plane image (I3) and
    `T` (a time step is not a space axis and is outside this code).
  ADR 0009's `requires_calibration` names the roles in lower case (`x`, `y`, `z`); `x` is the entry
  with `role = "X"`, and so on. `RunInputs.pixel_sizes(fov)` keeps returning this record by role,
  `reason` included, and is the one place consumers read calibration from. This is the record
  that lets a consumer's declared requirements be checked early, and its own guard late, without
  reading a header again. **ADR 0009's `requires_calibration` takes effect only once this record is
  implemented** (its prerequisite P-3, at ADR 0009 `6199ff3`); no interim reading of today's record
  is defined, and a `null` source is never read as `unknown`. The `unknown` source and the `reason`
  key do not depend on volumes, so they may be implemented before #438, in the combined manifest
  version (VZ27), which brings ADR 0009's P-3 forward for `x` and `y`.
- **Per image, what was not computed (VZ2).** Every image entry records `plane_statistics`:
  `"computed"` for a plane image, `"not_computed_volume"` for a volume. It covers the three
  products the owner named: plane histograms (ADR 0008), the normalization fits made from them, and
  the QC metrics (#365, `image_qc*.py`), and the normalization of a volume under **every** scope
  word of ADR 0011 (below). The histogram table and the QC table hold **no row** for a volume;
  `RunInputs` cross-checks the tables against the manifest, row by row (VC3), and refuses a
  corrupted or hand-edited run folder, never repairing it. A run of volumes only writes no table at
  all and says so (VC1).
- **Statistics of a volume under each normalization scope of ADR 0011 (VZ2; B1).** A volume and the
  explicit `z_indices` planes of a volume get **no** normalization in the first Z release, whatever
  the scope word; nothing fitted on other images is applied to them:

  | Scope (ADR 0011) | Plane images | A volume, or its explicit `z_indices` planes |
  |---|---|---|
  | `biological_repeat` (default) | Fitted over the repeat's **plane images** only, in the order of VC7; the fit record's `statistics_not_computed` lists every volume it left out | `VOLUME_STATISTICS_NOT_COMPUTED`. The repeat's fit is **never** applied to a volume or to its planes. A repeat with no plane image has no fit; a request for it is `VOLUME_STATISTICS_NOT_COMPUTED` naming its volumes, never an empty fit |
  | `fov` | As today | `VOLUME_STATISTICS_NOT_COMPUTED` |
  | `plane` | As today | `VOLUME_STATISTICS_NOT_COMPUTED` (a volume's planes have no row) |
  | `patch` | As today (fitted from the patch's own pixels) | `VOLUME_STATISTICS_NOT_COMPUTED` in the first Z release, although `patch` reads no table: it is normalization of a volume, which VZ2 disables at first ([modelling choice 12](#modelling-choices-for-the-owners-review)) |

- **A coded refusal, and where it is raised (VZ2; B1).** `VOLUME_STATISTICS_NOT_COMPUTED` is a
  RunInputs code with one constructor (like ADR 0005's codes), naming every volume concerned (FOV
  key, path, `z_count`) and the reason ("not computed: volume; per-volume statistics are not
  implemented yet"). It is never an empty result, zeros, the per-plane values of the volume's
  slices, or a fit of other images. It is raised at these entry points, and only these serve
  statistics to a consumer:
  - `RunInputs.histograms(fovs=None)`: with `fovs` (FOVs or image paths), the rows of those images;
    any volume among them is refused. With no argument on a run with **no** volume, every row, as
    today; on a run with **any** volume, refused, naming every volume, so a caller that iterates
    the whole table never meets an absent volume silently: it names the plane images it wants.
  - `RunInputs.require_plane_statistics(fovs)`: the check alone; it raises for any volume among
    `fovs` and returns nothing otherwise. Every consumer calls it **before** fitting (from rows or
    pixels, any scope), loading, applying or reusing a normalization, and before computing, reading
    or reusing a QC metric, with the FOVs concerned (VC6).
  - `RunInputs.image_qc(fovs=None)`: the QC rows, with the semantics of `histograms` (VC6).
  - `RunInputs.records` becomes internal; arguments, the exception and its message are in VC6.
  A consumer obtains plane-histogram rows only from `RunInputs.histograms(...)`. Reading the table
  by path to fit a normalization for an analysis (normalization's `csv_io.read_plane_histograms`
  alone has no manifest, so it cannot see a volume) is outside the contract; each consumer's
  conformance proves it goes through `RunInputs` (P64). A request on a run that mixes plane images
  and volumes that names plane images only is served as today.
- **The run's checks: a new manifest key `checks` (VZ4, VZ8, VZ12, VZ18, VZ19; I1).** Today the run
  manifest has no list of issues. The new version adds a **required** top-level key `checks`: a list
  (empty when nothing applies), sorted by `code` then `axis` (`null` first), of objects with exactly
  these keys, all required:

  | Key | `W_MIXED_PLANES_AND_VOLUMES` | `W_AXIS_UNCALIBRATED` |
  |---|---|---|
  | `code` | `"W_MIXED_PLANES_AND_VOLUMES"` | `"W_AXIS_UNCALIBRATED"` |
  | `axis` | `null` | `null`: one run-level object (VZ30) |
  | `counts` | `{"planes": n, "volumes": m}` over the included images | `{"x": n, "y": m, "z": k}`, one key per axis that any image lacks: how many images lack it |
  | `images` | every included image, plane images and volumes | every included image with at least one entry carrying the code, once |
  | `places` | every condition, biological repeat and imaging unit holding both kinds, then `{"level": "run", "key": []}` | `[]` |

  Each image is `{"fov_key": [condition, biological_repeat, technical_repeat, position_id], "path",
  "z_count", "source"}` (`source` `null`: the per-axis sources are the image's `pixel_sizes`, VZ30), sorted by `fov_key` then `path`. Each place is
  `{"level": "condition" | "biological_repeat" | "imaging_unit" | "run", "key": [...]}` with the
  canonical IDs (`[condition ID]`, `[repeat group]`, `[condition ID, repeat group, technical repeat
  ID]`, `[]`), sorted by level in that order, then key. The texts (the fix, "MorphoFeature
  refuses this run as it stands: split it into two experiments, or project the stacks") are the run
  report's, not the manifest's. Unknown or missing keys are refused (P68).
- **The mixed-run warning (VZ4, VZ8, VZ19).** When the included images of a run are not all of one
  kind, preprocessing records `W_MIXED_PLANES_AND_VOLUMES` in `checks` and in the run report: the
  counts of each kind, every volume (FOV key, path, `z_count`) and every plane image (FOV key,
  path), sorted by FOV key then path, then every condition, biological repeat and imaging unit that
  itself holds both kinds (VZ8: a mix inside one unit is warned, never refused), and the text
  "MorphoFeature refuses this run as it stands: split it into two experiments, or project the
  stacks". It never blocks publication and never disappears because a consumer was or was not
  checked (ADR 0009, "#438 and ADR 0005").
- **The calibration warning (VZ12, VZ18, VZ20, VZ30).** When any included image has an entry
  carrying `W_AXIS_UNCALIBRATED`, `checks` and the run report give it **once per run**: the axes and
  how many images lack each, every such image once (FOV key, path, `z_count`; the per-axis source is
  in its `pixel_sizes`), and the fix (state the step in `calibration.csv` and run again). A `Z` on a plane image never appears in it (I3). It is a
  warning, not a refusal: it never blocks anything in preprocessing, on any route that publishes
  the description or the run (the notebook, `describe`, `run`, and `declare-masks`). A chosen
  consumer whose `requires_calibration` lists the axis refuses it as ADR 0009's kind `calibration`.
- **The keep-or-project choice (VZ32).** A required top-level key `z_handling`: `null` when no
  included image is a volume and the images are not projected copies, `"kept"` when the run holds
  volumes (which it runs only on the user's explicit choice to keep them), `{"projected": <method>}`
  for a run on projected copies (the method of `projection`). Derived from the entries and
  `projection`, and refused when it disagrees with them.
- **The projection record is unchanged.** A projected run keeps conversion record version 4 and
  `RunInputs.projection`; its images are planes. The conversion and projection records keep their
  own calibration codec (`null` source, no `reason`); only the run manifest's `pixel_sizes` changes
  (VC4). The projected image files and their conversion records stay valid; what is refused is a run
  manifest of an older version, which a re-run regenerates (M5).

### Plane requests on a volume (VZ11)

- **The request.** The resolver `Request` gains `z_indices`: `None` (the default) or a non-empty,
  strictly increasing tuple of integers ≥ 0, the Z positions the consumer asks for, applied to every
  volume the request covers. It is only valid with `planes = "plane"`; with `volume`, or empty,
  repeated, unsorted, negative or non-integer, it is a malformed request (`ValueError`), not a
  refusal (ADR 0002's rule for malformed requests).
- **Served only when explicit.** On a position whose `z_count` > 1, a `plane` request with
  `z_indices` selects exactly `(t, z)` for every `t` and every listed `z`, nothing else. A `plane`
  request **without** `z_indices` on such a position is refused (`A_VOLUME_NOT_SUPPORTED`, rule (b)
  [below](#refusals-and-warnings-that-change-and-their-precedence)): Z is never expanded into planes silently, and no
  plane is chosen for the consumer (no "middle slice", no first slice, no projection). On a plane
  image (`z_count` = 1), `z_indices` must be exactly `(0,)` or `None`; any other index is refused as
  below, never ignored.
- **An index the image does not have.** A listed `z` ≥ the `z_count` of a covered position is
  `A_Z_INDEX_NOT_IN_IMAGE` (a resolver-contract code, **new**), one refusal per such position (FOV
  key, path, `z_count`, the indices it lacks), sorted by path; nothing is selected (a refused request
  has no selection). It is never clipped to the image, never wrapped and never answered for the
  positions that do have it only.
- **Capabilities.** An explicit plane request needs no `Capabilities.volume_support`: it reads
  planes; it is the consumer's own, recorded choice (VZ11). Whether a consumer may make one is its
  declaration in ADR 0009's consumer manifest (O9, VZ13): `volume_support = "none"` takes no `Z` > 1
  image in any form and is refused before the hand-off; `"planes"` takes volumes only as explicit
  `z_indices` planes and opens `RunInputs` with `Capabilities.volume_support = false`, so a whole
  `volume` request is refused (rule (a)); `"volumes"` maps to `Capabilities.volume_support = true` and
  may make both. ADR 0005 BM5 is kept (VZ16): a `binary_mask_policy` on a position with more than one
  Z plane is refused also for an explicit plane request.
- **Covered positions.** The positions a request covers are those of its `fov_subset` (every image
  of the run when it is `None`, ADR 0002 AR12); rule (b) and `A_Z_INDEX_NOT_IN_IMAGE` look at those
  only.
- **The record and the identity (I4).** The request's `z_indices` is recorded inside AR12's
  `Provenance.fov_scope`, as one more key after `excluded` and before `scope_digest`:
  `z_indices`, `null` when the request has none, otherwise the list of the requested indices in
  increasing order. `scope_digest` becomes the SHA-256 of the canonical JSON (ADR 0004 EW11) of
  `{"fov_subset": <mode>, "fovs": <the sorted list>, "z_indices": <null or the list>}`, always with
  the three keys. Every consumer already writes `fov_scope` unchanged into its run record and keys
  every output and cache entry, and every pooled product, by `scope_digest` (AR12 "Identity"), so
  `z_indices` enters every identity without a new rule: a cache entry or an output made with other
  `z_indices` is not reused or appended to. AR12's "one scope per analysis" applies as it stands:
  every `resolve_request` call of one analysis passes the same `z_indices`, and the consumer checks
  the digests are equal before any read; different `z_indices` within one analysis is a consumer
  defect, refused there. Each `FovSelection` keeps its `(t, z)` list as today. Since the digest's
  input changes, a version-4 digest is never compared with one of the next version (they are
  different resolver versions, refused by ADR 0005 BM10 before any reuse). A per-plane output of a
  volume therefore always names the Z it came from and is never presented as the volume's result.
  Histograms, normalization and QC of a volume stay not computed for these planes too (VZ2, table
  above): an explicit plane request reads pixels, it does not create statistics.
- **Objects read through explicit planes (VZ10; I7).** An object of a volume mask is one 3-D object,
  identified by FOV key, mask ID, time point and value. A request with several `z_indices` reads it
  once per listed plane, so a per-plane output has **one row per object per plane read**. Such rows
  are keyed by (FOV key, mask ID, `t`, `z`, value), never by the 3-D identity alone; the 3-D
  identity (FOV key, mask ID, `t`, value) is written beside it as its own column, repeated on each of
  the object's rows, and no consumer merges, sums or averages those rows into a value of the 3-D
  object (that would be a volume measurement made from planes). On a plane image `z` is 0.
- **Direct reads outside the resolver (B2).** The resolver is not the only way to read pixels, so the
  rule "no plane is chosen for the consumer" also binds `RunInputs`' direct reads:
  - `RunInputs.read_plane(fov, z=None, t=0, ...)`: `z` has **no default index**. On an image whose
    `z_count` > 1, a call without `z` is refused with `RunInputsError` naming the image, its
    `z_count` and the fix (pass `z`, or request planes through the resolver with `z_indices`); it
    never reads slice 0. On a plane image a missing `z` reads `z = 0`, as today. (A default `t` on a
    time-lapse is today's behaviour and is not changed by this ADR.)
  - `RunInputs.read_image(fov, *, volume=False)`: the one whole-image read. On a volume it is
    refused with `RunInputsError` unless the caller passes `volume=True`, which states that it
    reads a whole volume (a consumer whose `volume_support` is not `volumes` never passes it; its
    own guard, P-2 for MorphoFeature, refuses before). It reads its first plane with an explicit
    `z = 0` internally.
  - `read_window` (keywords `t` and `z` required) is unchanged. `read_mask` is unchanged too: an
    omitted `z` on a mask with several Z planes **stays refused** (it never reads the whole volume
    implicitly); the whole-volume mask read is the new `read_mask_volume` (VC9, VZ28).
  - Reads made **on behalf of a resolved selection** are bound to it (VC8).

### The volume run contract (VC1-VC16, external review)

The external review of 30 November 2026 showed that "a volume has no statistics" reaches further than
the histogram rows: the artifacts, the acquisition sizes, the manifest's validation, the calibration
codec, the mask reads and the moment a statistic is computed all assumed that every image has rows.
The principle of this section is the review's: **describing an acquisition never depends on having
measured its pixels.** A volume with no statistics is a fully identified, calibrated where possible,
readable acquisition; its absent statistics and its restricted routes are explicit, enforced and
recorded. Every rule here is checked by the writer and by the reader alike: a required field is not
enough if an inconsistent value is accepted.

**VC1. Two publication states for the statistics artifacts (B1, VZ29).** The new manifest version has
a required top-level key `statistics_artifacts`, exactly one of:

| State | When | Histogram table | QC table |
|---|---|---|---|
| `{"state": "computed"}` | At least one included image is a plane image | Written and recorded as ADR 0008 requires (`histogram_table_sha256`, `histogram_table_content_sha256`), holding the plane images' rows only | Written and recorded in `image_qc` as today, plane images only |
| `{"state": "not_computed", "reason": "all_volumes"}` | Every included image is a volume | **Not written.** `histogram_table_sha256` and `histogram_table_content_sha256` are present and `null`; no `plane_histograms.parquet` exists in the output | **Not written.** `image_qc` is present and `null`; no QC table exists |

- The state is derived from the image entries; the reader refuses a manifest whose state disagrees
  with them, a `computed` state with a `null` digest, or a `not_computed` state with a digest, a
  table file or a QC file present (`ManifestFormatError`). `RunInputs.open` resolves and checks the
  table only in the `computed` state. A table with no row is never written and never accepted,
  as today (the v6 validator and the normalization reader are unchanged).
- **Staging and resume.** A volume is staged by a record that names its file and staging key, with
  `image_kind = "volume"` and no rows file and no QC file; its name never comes from `records[0]`.
  Resume reuses it by the same staging key. A plane image is staged as today.
- **Stale artifacts.** Before publication, under the output folder's lock, a histogram table, QC
  table or staged rows file left by an earlier run that the new run does not write is removed, so a
  re-run whose images became volumes never leaves statistics of the old run beside the new manifest
  (P99).
- In both states `RunInputs.histograms(...)` and `RunInputs.image_qc(...)` refuse every volume with
  `VOLUME_STATISTICS_NOT_COMPUTED` (VC6); in the `not_computed` state every call is refused that way.

**VC2. Acquisition sizes never come from statistics (B2).** Each image entry records, in the new
version, its `shape` (one integer per letter of `axes`, in that order, the sizes the image was read
with) besides `axes` and the confirmed `roles`. From them, never from histogram rows:
- `z_count`, `t_count` are the sizes of the confirmed `Z` and `T` roles (1 for an absent role), and
  `c_count` (a **new required** field) is the number of channels the image is read with: the size of
  its confirmed `C` role (1 when absent), or, for an image of an RGB unit, the three samples of RH1.
  `Fov.c_count` reads `c_count`; the identity check against the unit's channel IDs
  (`run_inputs_semantic.py:158-187`) compares that number, so an unnamed three-channel volume is a
  three-channel image (P74).
- `plane_count` is **redefined** as the physical number of XYC planes, `t_count × z_count`. The number
  of histogram rows is the new required field `statistics_rows`: `t_count` for a plane image, 0 for a
  volume.
- `Fov.plane_ids` stays the identities of the image's **statistics rows** only: empty for a volume.
  It is never used to infer an acquisition size or whether an image can be read; readers use
  `z_count`, `t_count`, `c_count`. #438's implementing PR lists every reader of `Fov.plane_ids`,
  `Fov.c_count`, `FileEntry.plane_count` and the rows in preprocessing (internal direct reads
  included) and in each consumer, and moves each to these fields.

**VC3. Manifest invariants, enforced by the writer and the reader (B5).** A manifest that breaks one is
refused (`ManifestFormatError`) before any pixel or statistic is served:

| Field | Invariant |
|---|---|
| `shape` | One positive integer (never a boolean) per letter of `axes` |
| `z_count`, `t_count`, `c_count` | Positive integers, not booleans; equal to the sizes `shape` and `roles` give (VC2); exactly 1 for an absent role |
| `image_kind` | `"volume"` exactly when `z_count > 1`, else `"plane"` |
| `plane_statistics` | `"not_computed_volume"` exactly for a volume, `"computed"` exactly for a plane image (this release) |
| `plane_count`, `statistics_rows` | `t_count × z_count`; `t_count` for a plane image, 0 for a volume |
| Histogram rows of a plane image | Exactly one row for each `t` in `0 … t_count − 1` at `z = 0`, with the image's channels; no duplicate, no out-of-range coordinate |
| Histogram rows of a volume | None |
| Rows of the table | Every row names an included image of the manifest; none other |
| QC rows | For a plane image, complete coverage of its planes and channels as the QC table defines it; none for a volume |
| `statistics_artifacts` | As VC1 |
| `z_handling` | As VZ32: `"kept"` exactly when an included image is a volume, `{"projected": method}` exactly for projected copies, `null` otherwise |
| `pixel_sizes` | As VC4 |
| `checks` | Equal to the record recomputed from the entries (VC5) |

**VC4. The calibration record and its codecs (B6, I6).** The extended `pixel_sizes` is a codec of the
**new run-manifest version only**. The conversion record (version 4) and the projection record keep
their own codec byte for byte: their `null` source and their field set without `reason` are
unchanged, and an existing conversion record stays readable (P97). An in-memory type may be shared;
the serialized contracts are separate functions, each tested against its own goldens. Each entry of
the new codec satisfies exactly one row of this matrix, checked when written and when read:

| `source` | `value` | `unit` (X, Y, Z) | `unit` (T) |
|---|---|---|---|
| `header` | positive finite number, not a boolean | a supported length unit (`length_units.py`) | a supported time unit |
| `stated` | positive finite number, not a boolean | a supported length unit | not allowed (a time step is never stated) |
| `pixels` | `null` | `null` | not allowed |
| `unknown` | `null` | `null` | `null` |

- `reason` is derived, never chosen: `W_AXIS_UNCALIBRATED` for `X` and `Y` whose source is `pixels`
  or `unknown`, and for `Z` when, in addition, the image is a volume; `null` otherwise, and always
  `null` for `T`. A role the image lacks has `source = "unknown"`, `value` and `unit` `null`, and
  `reason = null` (an absent `Z` is not an uncalibrated `Z`; X and Y are never absent).
- The writer refuses a contradictory combination; it never repairs it. A reader refuses an entry
  whose unit is not of its axis's family (a `Z` in `"second"`), so a source-based early check
  (ADR 0009 `requires_calibration`) never passes an axis with a wrong-dimension unit (P86). A real
  step of exactly 1 µm is a valid value; 1 is never a fallback (P87).

**VC5. `checks` is a derived record (I9).** `checks` is computed deterministically from the included
image entries (`image_kind`, `pixel_sizes`) and the description's canonical identities; the reader
recomputes it and refuses a manifest whose `checks` differs in any way. In particular: exactly one
`W_MIXED_PLANES_AND_VOLUMES` object when the run holds both kinds and none otherwise; exactly one
`W_AXIS_UNCALIBRATED` object when at least one entry carries the reason (VZ30); no duplicate object
or image; `counts`, `source`, `fov_key` and `path` equal to the entries'; `places` complete and in the
stated order. `fov_key` holds the **source labels** (experiment-v1 §3.4, as `Fov.key`); `places`
holds **canonical** IDs.

**VC6. Statistics are guarded before they are computed, read or reused (B7, I3, I4).**
- **When.** A consumer calls `RunInputs.require_plane_statistics(fovs)`, with the FOVs of the
  selection concerned, **before** any of: fitting normalization parameters (from histogram rows or
  from pixels, at every scope, `patch` included); loading or looking up a stored fit or a cached
  result that holds one; applying a normalization; computing, reading or reusing a QC metric. A
  refusal after the computation is not a refusal (P94). The check stays at the consumer boundary:
  normalization has no run manifest.
- **The QC accessor.** `RunInputs.image_qc(fovs=None)` is the one way a consumer reads QC rows, with
  the semantics of `histograms`: with `fovs`, the rows of those plane images, a volume among them
  refused; without, every row on a run with no volume, refused on a run with any volume; refused in
  VC1's `not_computed` state. The table's recorded digest is checked as today, and its coverage by
  VC3. Reading the QC table by path is outside the contract for consumers, like the histogram table.
- **Arguments** of `histograms(fovs)`, `image_qc(fovs)` and `require_plane_statistics(fovs)`: an
  iterable of `Fov` or image paths, each an included image of the run; empty is `ValueError`; a FOV
  named twice is `ValueError`; an unknown one is `RunInputsError` naming it. Rows are returned in
  table order.
- **`RunInputs.records` becomes internal** (`_records`). Consumers read rows only through
  `histograms(fovs)`; #438's PR and each consumer's migration PR remove every external use. This
  binds conformant brick code; it is not a sandbox against code reading files.
- **The refusal.** `VOLUME_STATISTICS_NOT_COMPUTED` is raised as
  `VolumeStatisticsNotComputedError(RunInputsError)`, with `code`, `what` (`"histograms"`,
  `"normalization"` or `"qc"`) and `volumes` (each `(fov_key, path, z_count)`, sorted by `fov_key`
  then path), built by one constructor,
  `morphobricks_preprocessing.run_inputs_statistics.refuse_volume_statistics(volumes, what)`, with this
  message (at most ten listed):

  ```text
  {Subject} not computed for volumes; this request names {k} volume(s):
    - ('ctrl', 'rep1', 'single', 'stack0'): stack0.tif, 5 Z planes
    ... and {m} more
  Per-volume statistics are not implemented yet (not computed: volume). Name plane images only, or
  analyse these volumes without {noun} (VOLUME_STATISTICS_NOT_COMPUTED).
  ```

  `{Subject}` and `{noun}` by `what` (VZ33): `histograms` "Plane histograms are" / "plane histograms";
  `normalization` "Normalization is" / "normalization"; `qc` "QC metrics are" / "QC metrics".

**VC7. Who is in a pooled fit (I5).** A fit's population is decided in this order, and the fit record
says who left at which step: (1) the request's AR12 FOV subset; (2) the canonical repeat group (or the
FOV, plane or patch of the scope); (3) the time point, when `per_time_point` is set; (4) **volumes
leave the population**; (5) the existing channel-availability and pooling rules. The fit record gains
the field `statistics_not_computed`: the FOV keys removed at step 4, sorted, beside AR12's excluded
keys (step 1), which stay in `fov_scope`. A requested group that holds volume data but no eligible
plane-image row (a repeat of volumes only, or a time point that only a volume reaches) is refused with
`VOLUME_STATISTICS_NOT_COMPUTED`, never treated as an absent group and never given another group's fit
(P92, P93).

**VC8. Reads made for a resolved selection stay inside it (B4).** Every `RunInputs` method that takes a
`FovSelection` (`read_objects`, and any later one) checks, before any pixel is read, that the
selection's image is an image of this run and that the requested `(t, z)` is one of
`selection.planes`; otherwise `RunInputsError` naming the selection, the coordinate and the allowed
planes. A consumer that reads with the coordinate-based methods (`read_plane`, `read_window`,
`read_mask`, `read_mask_window`, `read_mask_volume`) on behalf of a resolved request passes only
coordinates of the selection's `planes` (or, for a `volume` selection, its `t`); each consumer's
conformance proves it (P81).

**VC9. The whole-volume mask read (B3, VZ28).** `RunInputs.read_mask_volume(fov, mask_type, *, t=None,
memory_limit=DEFAULT_MEMORY_LIMIT)` returns the mask's whole Z at one time point as a `(Z, Y, X)` array
with `Z` the image's `z_count` (1 for a plane image):
- the mask is found by the recorded pairing and its fingerprint checked, as `read_mask`;
- `t` is required when the mask has more than one time point (an omitted `t` is refused, as an
  omitted `z` is by `read_mask`), and must be `0` or omitted otherwise;
- values are checked over the whole volume as `read_mask` checks one plane (labels in 0 to the int32
  limit, `check_labels`; BM11's file-wide binary rule); the dtype is `read_mask`'s; labels are kept
  as stored, never relabelled;
- the working memory is checked before any pixel is read, as `read_plane` does (a refusal names the
  need and the limit);
- no conversion: a `binary` mask is never labelled here (BM5).
`read_mask` keeps refusing an omitted `z` on a multi-plane mask. A consumer whose `volume_support`
is not `volumes` never calls `read_mask_volume` or `read_image(..., volume=True)`; its own guard
refuses first (P96).

**VC10. Direct reads, consumer policy and anisotropy (I1, I2, I7).**
- **Provenance.** The coordinate-based reads are pixel-access primitives, not an analysis hand-off.
  A consumer that produces an analysis output from them outside the resolver records the same
  provenance the resolver would: the FOV keys, and per output row its `t` and `z`, and the scope it
  read; an output that cannot say which planes it came from is non-conformant.
- **Consumer policy is the consumer's.** The resolver sees one boolean: `none` and `planes` both open
  `RunInputs` with `Capabilities.volume_support = false`, so only the consumer's own guard tells them
  apart. A `none` consumer refuses every volume before **any** read, resolver or direct (P95); a
  `planes` consumer never makes a whole-volume read (P96). Preprocessing gives every consumer one
  guard for it (VZ35): `RunInputs.check_consumer(consumer, *, volume_support, mixed_volume_support,
  requires_calibration)` refuses the run as `R_CONSUMER_DIMENSIONS_NOT_ALLOWED` (kinds `volume`,
  `mixed_volumes`, `calibration`, read from `Fov.z_count` and `pixel_sizes`), and
  `capabilities_for(volume_support)` gives the resolver's boolean.
  *Amended 21 Dec 2026, owner answer D2:* this call is **every** consumer's runtime dimension guard,
  with the single code `R_CONSUMER_DIMENSIONS_NOT_ALLOWED`; a brick's own code for the same purpose (for
  example a brick-raised `A_VOLUME_NOT_SUPPORTED`) is retired, each brick switching at its re-pin to
  preprocessing v0.11.3. The resolver's own refusals keep their codes: `A_VOLUME_NOT_SUPPORTED` raised by
  preprocessing, including the conversion of a binary mask on a Z-stack (ADR 0005 BM5), is unchanged.
- **Anisotropy.** `requires_calibration` asserts that the steps exist, not that they are equal,
  isotropic or usable by the consumer's algorithm. A consumer that takes volumes supports the
  recorded X, Y and Z steps as they are, or refuses the calibrations it cannot use; it never collapses
  them into one scalar size. A consumer that reads explicit XY planes uses the X and Y steps for its
  calibration-dependent settings (ADR 0011 `section_by`), and still enforces what it declared.
- **Square pixels.** *Amended 21 Dec 2026, owner answers D4 (21 Dec morning) and B2 (21 Dec midday).*
  An image's pixels are square when its X and Y steps satisfy |x − y| ≤ 1e-3 × max(x, y). Inside this
  tolerance a consumer computes at the exact per-axis sizes and records both; it never replaces them
  by their mean or by any single size. Outside it, each consumer applies its own non-square policy.
  One shared reader in preprocessing decides it, and the bricks call that reader instead of their own
  copies (preprocessing implements it in its own pull request). This replaces MorphoFeature's
  averaging of near-square sizes to their mean (owner decision of 27 November 2026, #278).

**VC11. Unit homogeneity, as an algorithm (I8).** For `R_UNIT_NOT_HOMOGENEOUS`, each image's roles are
first confirmed as today (the axis review's confirmations of missing roles and its refusals of
ambiguous or contradictory mappings are unchanged and come first). Then, per imaging unit, the
compared description of an image is: its confirmed roles **other than `Z` and `T`**, with their
meaning; its channel count and effective image type; and its header names at each C index. A `Z` or
`T` role of any size, and its absence, are left out of the comparison. Nothing else is exempted:
different channel semantics, image types or storage of the other roles are still refused.

**VC12. Mask-scan evidence says it is per plane (I10).** For a mask type with Z > 1, every persisted
record of the mask step (the report's per-type summary and pairwise evidence) carries
`evidence_scope = "per_plane"` (`"image"` otherwise), and its counts read as label occurrences per
plane; the notebook says so. They inform the user's confirmation and are never exported or shown as a
count of 3-D objects or a 3-D relationship.

**VC13. `z_indices`, exactly (I13).**
- **Type.** A `tuple` (a list or other sequence is `ValueError`) of `int` with `type(i) is int`: a
  `bool` is refused, a NumPy integer is refused (the caller converts it with `int(...)`), a float is
  refused. Non-empty, strictly increasing, each ≥ 0. The provenance stores the tuple as given and
  writes it as a JSON list of integers.
- **Precedence.** A malformed request is `ValueError` before anything is classified or read. Then
  AR12's rule holds unchanged: an unknown key of `fov_subset` gives `A_FOV_NOT_IN_RUN` and **no other
  refusal**, `fov_scope = None` (so no `A_Z_INDEX_NOT_IN_IMAGE` for positions whose identity is not
  resolved, P80). Then the refusals of the [table](#refusals-and-warnings-that-change-and-their-precedence).
- **The refusal record.** `A_Z_INDEX_NOT_IN_IMAGE` is built by one constructor,
  `morphobricks_preprocessing.run_inputs_request.z_index_refusals(z_indices, z_counts) -> tuple[Refusal, ...]`,
  one `Refusal("A_Z_INDEX_NOT_IN_IMAGE", "z_indices", message, (path,))` per covered position that
  lacks an index, sorted by path, with exactly this message:

  ```text
  {path} has {z_count} Z plane(s) (0 to {z_count - 1}); the request names Z {missing}, which it does
  not have. Nothing was selected or read. Name Z indices every covered image has, or narrow the
  request with fov_subset (A_Z_INDEX_NOT_IN_IMAGE).
  ```

**VC14. The full-resolution frame (I14).** `z_count`, `t_count`, `c_count`, `shape`, `pixel_sizes`,
mask pairing, `z_indices` and every coordinate of a selection refer to the **full-resolution level 0**
of an OME-Zarr image (as preprocessing reads today: `zarr_input.py`, `physical_sizes.py:392-413`,
`run_inputs_window.py:93-94`). Other resolution levels are not described, not read and not handed off
in this release.

**VC15. One manifest version is one schema (I12).** A published run-manifest version names exactly one
closed field set, and is never extended after a release. VZ27's combined bump therefore means: the
release that introduces the new version writes **every** field of ADRs 0008, 0009 and 0010 at once
(`image_kind`, `z_count`, `t_count`, `c_count`, `shape`, `plane_count`, `statistics_rows`,
`plane_statistics`, the extended `pixel_sizes`, `checks`, `statistics_artifacts`, `z_handling`
(VZ32), `consumer_check`,
the two table digests), even while the description-step Z gate is still closed (every image then is a
plane image). A field added by a later release takes a further version.
*Scope (13 December 2026, owner decision in chat, recorded in [#126](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/126)):* VZ27's
combined bump introduced run-manifest version 6 (the next integer after `"5"`), and VC15 holds for
every version after 6. Version 6 itself has one recorded exception: the optional key `ignored_masks`,
added after version 6's release by preprocessing v0.10.1 (accepted 3 December 2026, tagged 10 December
2026). That is the last additive change to version 6; a reader of version 6 treats `ignored_masks` as
optional, and any further field takes a new version.
*Corrected 22 December 2026 (owner, ST-Q3):* the bump was not combined. Version 6 is ADR 0008 plus `ignored_masks`;
version 7 adds the ADR 0009 and 0010 fields ([RUN-054](../register/run-folder-manifest.md)).

**VC16. The resolver version everywhere (I11).** Resolver contract version 5 is written into ADR 0005's
BM10 and fixture F13 as well as ADR 0002 ([normative text](#proposed-normative-text)), and on
acceptance the AR12 reference rules (`tools/fov_scope_spec.py`) and their goldens
(`tools/test_fov_scope_spec.py`: the closed `fov_scope` record with `z_indices`, and the new
`scope_digest` values) are updated in the same Spec PR.

### Refusals and warnings that change, and their precedence

*Amended 21 Dec 2026, owner answers of 21 Dec midday (one registry generated from the code) and R19 (21 Dec afternoon (2)):*
the warning codes of this section and the lower-case reason codes (for example `few_repeats_per_arm`, `no_variance`,
`provider_option_missing`, `missing_repeat_group`) are in the one registry generated from the code, with a gate that every
code is documented; the hand-written lists of codes are replaced by it.

Refusals block; warnings and recorded reasons are written to the run manifest's `checks` and the run
report and never block. The table says which each code is.

| Code (owner) | Kind | Today | After this ADR |
|---|---|---|---|
| `z_stack_not_supported` (preprocessing issue code; experiment-v1 §1's projection rule) | refusal, **removed** | Error at header check and axis review; Z-stack never described | **Removed as a refusal.** No replacement at the description step; `convert` without `--project` makes named-axis copies of volumes (VZ35). The run needs the explicit, recorded choice to keep volumes (`z_stacks_not_chosen` without it, VZ32). Projection stays an offered, recorded choice with no default, beside *Keep the 3-D stacks* (now enabled). `allow_z` loses its purpose (implementation detail of #438) |
| `R_UNIT_NOT_HOMOGENEOUS` (§8) | refusal, unchanged | "interpreted axes" may differ in a unit; T counts never compared (§1) | Unchanged code and precedence; its §8 row is amended (I5, [normative text](#proposed-normative-text)). For `Z`, as for `T`, it compares the role's **meaning**, never its size; an absent `Z` role and a `Z` of size 1 read the same. A unit whose images differ only in Z extent, plane images included, is **not** refused: it is the recorded warning `W_MIXED_PLANES_AND_VOLUMES` (VZ8) |
| `W_MIXED_PLANES_AND_VOLUMES` (§8 preprocessing warning, **new**) | warning | n/a | Checked early, as soon as the roles are confirmed (axis review: notebook Axes step and keep-or-project card, `check`), and at the run; recorded in the manifest's `checks` and the run report, and shown in the run summary, when the run, or any condition, biological repeat or imaging unit of it, holds both kinds (VZ4, VZ8, VZ19, VZ31); gives counts, places, what it means downstream and the fix; never blocks |
| `W_AXIS_UNCALIBRATED` (§8 preprocessing warning, **new**; replaces the first revision's `R_VOLUME_Z_UNCALIBRATED`, VZ17, VZ18) | warning | Preprocessing at `614d52e` reports an uncalibrated axis in words, with no code (`calibration.py:1-9`) | The one code for any space axis without a length (`unknown` or `pixels`): `x` and `y` on every image, `z` on volumes only (I3): per entry as the `reason` of `pixel_sizes`, and once per run in `checks` and the report, with the axes, how many images lack each, every such image and the fix (VZ30). Blocks nothing in preprocessing (VZ20). A consumer that needs the axis refuses on it: early by `requires_calibration` (ADR 0009 O10, kind `calibration`, naming the consumer) and at run time by its own guard |
| `A_VOLUME_NOT_SUPPORTED` (resolver contract, ADR 0002 AR3) | refusal | (a) a `volume` request without `volume_support`; (c) a `binary_mask_policy` on a Z>1 position (BM5) | (a) and (c) unchanged ((c) also for an explicit plane request). **(b) new:** a `plane` request **without `z_indices`** that covers a position whose `z_count` > 1 is refused, one refusal per such position (sorted by path), with or without `volume_support`: Z is never expanded into planes implicitly (VZ11). A `plane` request **with** `z_indices` is not refused by (b). Order in the result: (a), then (b), then (c), each as listed, appended after the mask and RGB refusals as today (`run_inputs_resolve.py:120-132`); all that apply are reported; a refused request has no selection (unchanged). Resolver contract: the next version ([versioning](#versioning-and-compatibility)) |
| `A_Z_INDEX_NOT_IN_IMAGE` (resolver contract, **new**) | refusal | n/a | A `plane` request's `z_indices` names a Z position that a covered image does not have ([above](#plane-requests-on-a-volume-vz11)); one refusal per such position, after `A_VOLUME_NOT_SUPPORTED` in the result; never clipped or partly served; never reported with `A_FOV_NOT_IN_RUN` (AR12's sole refusal); constructor and message in VC13 |
| `VOLUME_STATISTICS_NOT_COMPUTED` (RunInputs, **new**) | refusal (of a request) | n/a | A request for histograms, normalization (any ADR 0011 scope) or QC metrics of a volume or of its explicit planes, at `RunInputs.histograms`, `RunInputs.image_qc` and `RunInputs.require_plane_statistics`, before anything is computed or reused; every call on a run of volumes only; constructor and message in VC6 |
| ADR 0009 `R_CONSUMER_DIMENSIONS_NOT_ALLOWED`, kinds `volume`, `mixed_volumes` and `calibration` | refusal | `volume`, `mixed_volumes` unreachable (gate 1); `calibration` did not exist | `volume` (for `volume_support = "none"`) and `mixed_volumes` reachable once #438 lands; `calibration` (ADR 0009 O10, VZ14) for an axis the consumer's `requires_calibration` lists. Met at axis confirmation (ADR 0009 phase 1), at `describe --consumer` and at the run's re-check, so a mismatch fails at describe or before the hand-off, never late (VZ11, VZ14) |

**Precedence summary.** Description-time (`E_*`, `R_*` of §8 with today's order) is unchanged: no
Z rule is added there, and no calibration rule blocks it (VZ12). At run publication nothing new
refuses in preprocessing's own rules: `W_MIXED_PLANES_AND_VOLUMES` and `W_AXIS_UNCALIBRATED` are recorded in the
manifest's `checks`. At the hand-off the resolver reports (a), (b), (c) of `A_VOLUME_NOT_SUPPORTED`, then
`A_Z_INDEX_NOT_IN_IMAGE`, after the other applicable `A_*` refusals as today. `RunInputs`' direct reads
refuse a volume read without an explicit `z` or `volume=True` (B2). A consumer's own guard
(ADR 0009 P-2 for MorphoFeature: every Z > 1 image and every mixed run refused before any provider
runs) stays, and is the final guard on routes that do not use the resolver; so is a consumer's own
refusal of an unknown Z step it needs.

### What stays refused

- **A 2-D mask for a volume.** The masks of an image keep the image's Z and T
  (`masks/checks.py:41-51`); a 2-D mask is never shared by the slices of a volume (owner decision of 5
  November 2026). Unchanged.
- **Converting a binary mask of a volume** (`binary_mask_policy` on Z > 1): `A_VOLUME_NOT_SUPPORTED`,
  ADR 0005 BM5, unchanged; the shared labeller labels 2-D planes only.
- **Segmentation hand-off and the tissue-mask card on a volume** (`segmentation_handoff.py:555-557`,
  `notebook_tissue_mask.py:59-60`): unchanged, preprocessing's own refusals. Both read `Fov.z_count`,
  so both depend on the manifest's `z_count` (above), never on histogram rows.
- **Projection while masks have depth slices** (`projection_masks.py`): unchanged.
- **Histograms, normalization and QC metrics of a volume:** not computed, recorded, refused on
  request (VZ2), for every normalization scope and for explicit planes too (table above).
- **An implicit plane selection of a volume**, for any consumer: a `plane` request without
  `z_indices` (VZ11, (b) above), and a direct `read_plane` on a volume without `z` (B2). Nothing
  projects, picks a slice or expands Z on the consumer's behalf.
- **The five forbidden names** (`axes`, `shared`, `plane_scope`, `z`, `projection`) in
  `morphobricks.toml`: still `E_FORBIDDEN_FIELD` (`i21` unchanged).

**Masks of a volume (VZ10).** Volume (3-D) label masks are accepted in the first Z release, with the
identity checks of 2-D masks: a mask is paired with its image by the recorded identity of the run
manifest (FOV key, mask ID, file), never by file order, numeric label or name similarity, and the
mask's Z and T extents must equal its image's (`masks/checks.py:41-51`, `:226-`). Its declared
`representation` holds over the whole volume: in an `instances` mask one value is **one 3-D object**
of that FOV, identified by FOV key, mask ID, time point and value (never by the value alone, never
per slice, and never joined with a value of another mask or FOV); `binary` keeps {0, v} over all its
planes (BM11, already file-wide); a `parent_labels` value is one group over the volume. The mask
step's per-plane evidence (pieces per plane, `mask_scan.py:41-44`) is shown as per-plane evidence
only and is never presented as 3-D connectivity; the representation stays a user confirmation
(§4.5). An explicit plane request reads the mask's planes at the same `z_indices`; an object's
identity stays the 3-D one (the value names one object across the planes read), and per-plane rows
are keyed with `z` ([objects read through explicit planes](#plane-requests-on-a-volume-vz11)). No mask field is
added: a mask's Z comes from its file and is checked against its image.

### Versioning and compatibility

- **`morphobricks.toml`: amendment of v1, `schema_version` stays 1.** No field, type, enumeration or
  ID rule changes; §1's scope sentence and §4.7's reason text do. Every file valid before is valid
  after with the same meaning. A reader pinned to an earlier Spec commit (preprocessing) still refuses
  Z-stacks at its own description step, so it never publishes or runs a description over volumes; a
  description written under this amendment carries no trace of Z, so an older reader cannot misread
  a field. A reader states which rule it implements by the Spec commit it pins (conformance plan §1).
- **Run manifest: a new version, one combined bump (VZ27).** The changes of ADR 0008, ADR 0009 and
  this ADR that land in the same preprocessing release share **one** new run-manifest version (the
  next integer after `"5"`, today's `MANIFEST_VERSION`), so a run folder is re-run once, not once
  per ADR; an ADR that lands in a later release takes the next integer then. The implementing PR
  states the number. One published version is one schema, never extended later (VC15; version 6's one recorded exception is in VC15's scope note). New
  **required** fields per image: `z_count`, `t_count`, `c_count`, `shape`, `image_kind`,
  `plane_statistics`, `statistics_rows`, and `plane_count` redefined (VC2); each `pixel_sizes`
  entry gains the required key `reason` and writes `source = "unknown"` in place of `null`, with the
  matrix of VC4; new required top-level keys `checks` (VC5) and `statistics_artifacts` (VC1). Read
  strictly (closed field set, unknown or missing refused) and checked field against field (VC3). Older run-manifest versions (5 and later, [#125](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/125)) stay readable (ADR 0002 AR11 (7) as amended by owner
  decision 10 of 1 December 2026, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301871279)):
  an older manifest is read as it was written, never upgraded, and no reader ever infers `z_count` from histogram rows;
  a preprocessing that does not know the new version refuses it (`RUN_FOLDER_VERSION`). This is the guard that keeps any consumer pinned to an older preprocessing from meeting a
  volume run. *Amended 25 December 2026, owner: only the current run-manifest version is read.*
- **Resolver contract: the next version, version 5, bumped together with AR12 when possible
  (VZ27).** If AR12 (version 4) and this ADR are implemented in the same wave, the code goes from
  version 3 to version 5 directly and every consumer re-pins once to `frozenset({5})`; version 4 is
  then never released. Otherwise version 5 follows version 4. Rule (b)
  changes what a `plane` request without `z_indices` selects (nothing, for a volume), the request
  gains `z_indices`, `fov_scope` records it and `scope_digest` covers it (I4), and
  `A_Z_INDEX_NOT_IN_IMAGE` is new, so a consumer
  pinned to the previous version must not accept the new resolver. Consumers accept **exactly** the new version (ADR 0005
  BM10), in every consumer at once.
- **Histogram table (ADR 0008): no version change.** Version 6 already has one row per plane; a
  volume has none; a run of volumes only writes no table and its manifest records that (VC1;
  ADR 0008 amended below). A table with no row stays invalid. The cross-check against the manifest is `RunInputs`', not the normalization
  reader's; consumers get rows only through `RunInputs.histograms(...)` (B1), so the normalization
  reader needs no manifest and no change.
- **ADR 0007 identity.** The run-folder identity includes the manifest's SHA-256, so the new fields
  change it; nothing is reused across the version change.
- **AR10.** Nothing is converted: an older run folder is refused, not upgraded; a projected run stays
  as it is.
- **`RunInputs` API (B1, B2; external review).** Changed or new with the new manifest version, in
  the same preprocessing release as #438's first step: `histograms(fovs=None)` (refuses the whole
  table on a run with a volume), `image_qc(fovs=None)` (new), `require_plane_statistics(fovs)` (new),
  `read_plane(fov, z=None, ...)` (no default index on a volume), `read_image(fov, *, volume=False)`
  (whole volume only when stated), `read_mask_volume(fov, mask_type, *, t=None, ...)` (new, VC9),
  `read_objects` (bound to its selection, VC8), and `records` (internal, VC6). On a run with no
  volume every existing call behaves as today, except that `records` is no longer public.
- **Conversion record version 4 and the projection record:** unchanged, including their calibration
  codec (VC4).

### Interactions

- **ADR 0009 (consumer manifest).** This ADR is its P-1. It makes the `volume` and
  `mixed_volumes` kinds reachable, names the mixed-run warning those rules refer to
  (`W_MIXED_PLANES_AND_VOLUMES`), and keeps projection the only conversion fix, offered only where
  the planner accepts it (ADR 0009 "Fixes offered"). ADR 0009's P-2 (MorphoFeature refuses every
  Z > 1 image and every mixed run on every route) is still required before #438 lands and is not
  relaxed by VZ11 (VZ8, VZ15).
- **Consumer-declared requirements (ADR 0009; VZ11, VZ12).** The owner's "preprocessing can
  optionally read what each consumer accepts" **is** ADR 0009's consumer manifest: when the user
  picks a consumer, its `[dimensions]` are checked against what this ADR records (volume or plane,
  `z_count`, the mix), at axis confirmation, at `describe --consumer` and at the run, so a mismatch
  fails early; with *No consumer check* nothing is read and the consumer's own guard refuses at the
  hand-off (ADR 0009 O1, O5). ADR 0009 was amended for this ADR (O9, O10 at `35cb15d`): a consumer
  that takes **explicit planes of a volume** but not whole volumes declares
  `volume_support = "planes"` (VZ13), and a consumer that **needs a step** lists the axis in
  `requires_calibration` (VZ14, revising ADR 0009 CM4); the early check reads this ADR's
  calibration record, the extended `pixel_sizes` (`x` is the entry with `role = "X"`, and so on;
  ADR 0009's "ADR 0010's per-image `calibration`" means this record), and refuses as kind
  `calibration`, naming the consumer. The rule takes effect only once this record is implemented
  (ADR 0009 P-3); until then ADR 0009 makes a consumer with a non-empty `requires_calibration`
  unavailable rather than read today's record (I2). Each consumer still guards both itself,
  on every route, from `z_count` and `pixel_sizes` as `RunInputs` gives them.
- **ADR 0002 AR3.** "3-D stays open, enabled later ... under its own ADR; nothing enables it now."
  This ADR enables **describing and handing off** volumes, not any consumer's 3-D analysis: no
  consumer declares `volume_support` because of it (the fiberfeatures direct route, MorphoObjects,
  MorphoFeature #157 each decide that in their own reviewed change). A one-slice volume still selects
  exactly what a plane request selects. AR3's "a selection is one plane or one Z-volume" holds: an
  explicit plane request (VZ11) yields plane selections, each naming its `(t, z)`.
- **ADR 0005 BM5.** Unchanged and restated above; it also applies to an explicit plane request on a
  volume (VZ16).
- **ADR 0006 (fast mode).** Channels are independent of Z: the header checks of fast mode compare
  channel count, names and image type per image, never Z. Unchanged.
- **ADR 0001 AQ6, RH1, RC1 (RGB).** An RGB volume is a volume of the declared image type: it goes only
  to a consumer that declares `rgb_support` and a `volume_support` of `"planes"` or `"volumes"`
  (ADR 0009 O9; [choice 9](#modelling-choices-for-the-owners-review)). RH1's three-sample rule is per image and
  independent of Z.
- **ADR 0008.** A volume has no row (above).
- **ADR 0011 (brick settings), normalization scopes (B1).** Every scope word gives a volume and its
  explicit planes `VOLUME_STATISTICS_NOT_COMPUTED` in the first Z release (table above);
  ADR 0011's default `biological_repeat` fits a mixed repeat over its plane images only and is
  never applied to its volumes. A brick's settings file cannot opt a volume into normalization:
  the scope word chooses the group, not whether a volume is normalized.
- **ADR 0011, settings sections chosen by calibration (I6).** A brick whose manifest declares
  `section_by = "calibration_unit"` (fiberfeatures: `pixels` or `um`) chooses a FOV's section from
  its `pixel_sizes`: `um` when every space axis the brick uses has a length (`header` or
  `stated`), `pixels` only when those axes are **stated** as `pixels` (the user's deliberate
  statement). An axis whose source is `unknown` selects **no** section: the brick refuses the FOV,
  naming the image and the axis (its own code; early, by `requires_calibration`, when its consumer
  manifest lists the axis), and never reads `unknown` as `pixels`. A FOV whose axes mix a length
  and `pixels` is refused the same way. MorphoFeature, which compiles the settings and passes the
  set values, applies the same choice, since both go through `request_parameters` (ADR 0011).
  *Amended 21 Dec 2026, owner answer B1:* this is the reading of ADR 0009 O10 for such a brick: an axis
  stated as `pixels` is satisfied through the `[pixels]` section, only `unknown` axes and partly
  calibrated runs (a length mixed with `pixels`) are refused, and the units are stated in every output
  ([ADR 0009 O10 note](0009-consumer-manifest.md#owner-answers-of-26-november-2026-o9-o10-recorded-accepted-not-reopened-by-this-adr)).

## Proposed normative text

Written into the normative files on acceptance (3 December 2026); the files now hold it.

**experiment-v1 §1**, replacing the paragraph "v1 analyses 2-D planes only. ... the number of time
points.":

> v1 describes 2-D images and Z-stacks (volumes). An included image is a **volume** when its confirmed
> `Z` role has size > 1; otherwise it is a plane image. Whether an image is a volume is a fact of the
> image and its confirmed roles, recorded in the run manifest; the file has no Z, axes, shared-plane or
> projection field (§4.7). A volume's Z step, like every pixel size, comes from its header or is
> stated in `calibration.csv`; it is never guessed. Any space axis of any image without a length is
> recorded as unknown (or `pixels`) with the warning `W_AXIS_UNCALIBRATED` naming the axis (§8), which
> blocks nothing in preprocessing; a consumer that declares it needs the axis refuses (consumer
> manifest, ADR 0009). Projecting a Z-stack to 2-D is an explicit, recorded preprocessing choice, never a default.
> Histograms, normalization (under every scope) and QC metrics are not computed for a volume or for
> its planes, which the run records per image (`plane_statistics = "not_computed_volume"`, ADR 0010). A whole volume is handed only to a consumer that declares
> `volume_support = "volumes"`; planes of a volume are handed only for Z indices the consumer names explicitly
> in its request, which is recorded, and never by an implicit expansion of Z or a projection (ADR 0002
> resolver contract). Time-lapses (T > 1) are allowed: the file has no T field. The homogeneity of an
> imaging unit (§8, `R_UNIT_NOT_HOMOGENEOUS`) compares what each axis means, never the number of time
> points or of depth slices.

**experiment-v1 §4.5**, a paragraph after "Mask files, pairing, completeness and fingerprints stay
in the run manifest.":

> A mask of a volume has the volume's depth slices (a 2-D mask is never shared by the slices of an
> image) and is paired with it by recorded identity, as a mask of a plane image is. Its
> `representation` holds over the whole volume: an `instances` value is one 3-D object of that FOV,
> mask and time point, never identified by its value alone; a `parent_labels` value is one group over the volume; the `binary` rule is
> already over all planes. A per-request conversion (§4.5c) of a mask with more than one depth slice
> is refused (`A_VOLUME_NOT_SUPPORTED`, ADR 0005 BM5).

**experiment-v1 §4.7**, the first row's "Belongs to": "Image/manifest records: Z, axes and
projection are facts of the images and of preprocessing's recorded conversions, never of this file
(preprocessing #173, #176; ADR 0010)".

**experiment-v1 §7**, a bullet: "**Amendment of v1 (ADR 0010).** Volumes may be described (§1). No
field, type or enumeration changes, so every file valid before stays valid with the same meaning; a
preprocessing release pinned to an earlier Spec commit refuses Z-stacks before describing them, and
every other reader (a validator of `morphobricks.toml`, a consumer) is kept from a volume run by the
run-manifest version, which it does not accept."

**experiment-v1 §8**, one paragraph after the precedence paragraphs (no row in the `R_*` refusal
table: both codes below record and never refuse):

> **Volumes: recorded, not refused (ADR 0010).** (1) A run whose included images are not all plane
> images or all volumes, or any condition, biological repeat or imaging unit of which holds both
> kinds, is not refused by preprocessing: it records the warning `W_MIXED_PLANES_AND_VOLUMES` in the
> run manifest's `checks` and in the run report, with the counts of each kind, every image of each kind (FOV key, path, and
> depth slices for a volume) and every condition, repeat and unit that holds both, and the
> description can be published. `R_UNIT_NOT_HOMOGENEOUS` does not compare the number of depth slices;
> an absent `Z` role reads as one slice. A consumer that needs one kind per run refuses it itself.
> (2) A space axis (`x`, `y`, or `z` of a volume) of any included image whose size has no source
> (none in the header or `calibration.csv`, or a unit that is not a supported length) or is stated as
> `pixels` is recorded with the warning `W_AXIS_UNCALIBRATED` and the axis, per image (the `reason` of
> its recorded pixel size) and once per run in the run manifest's `checks` and in the run report,
> with the axes and how many images lack each, every such image (FOV key, path, depth slices) and
> the fix (state the step in `calibration.csv` and run again). It blocks nothing in preprocessing:
> not `describe`, the run or publication; the step is never guessed, and is never written as 0, 1 or
> another axis's size. A chosen consumer whose manifest requires the axis refuses
> (`R_CONSUMER_DIMENSIONS_NOT_ALLOWED`, kind `calibration`). The `z` of a plane image (one depth slice
> or none) is never recorded with this warning.

**experiment-v1 §8, the `R_UNIT_NOT_HOMOGENEOUS` row**, its "Meaning" cell replaced by: "FOVs of one
unit differ in channel count, image type (the effective type after a valid header override, §4.4b),
interpreted axes or header names at one C index; the message names FOV, path and C index. The number
of time points and of depth slices is never compared: an absent `T` or `Z` role reads as one, so a
unit mixing plane images and volumes is not refused here (the warning `W_MIXED_PLANES_AND_VOLUMES`,
below; ADR 0010)".

**ADR 0002**, a section after "Resolver contract version 4":

> ### Resolver contract version 5: volumes (ADR 0010)
>
> ADR 0010 lets preprocessing describe and hand off Z-stacks (volumes: images whose confirmed `Z` role
> has size > 1). The contract gains one request field, one refusal rule, one code and one record
> key, so it is version 5 (`RESOLVER_VERSION = 5`); everything above stands.
>
> **Input.** `Request.z_indices: tuple[int, ...] | None = None`: the Z positions the consumer asks
> for, applied to every position the request covers (the positions of its `fov_subset`). A tuple is
> non-empty and strictly increasing, of integers ≥ 0. With `planes = "volume"`, or empty,
> repeated, unsorted, negative or non-integer, the request is malformed (`ValueError`), never a
> refusal.
>
> **Selections.** A `plane` request with `z_indices` selects exactly `(t, z)` for every `t` of a
> covered position and every listed `z`; on a position with one Z plane, `z_indices` must be
> `(0,)`. A `plane` request without `z_indices` selects one plane per `t` of a position with one Z
> plane, as before. A `volume` request is unchanged.
>
> **Refusals.** `A_VOLUME_NOT_SUPPORTED` has three rules, reported in this order, each as listed,
> after the mask and RGB refusals: (a) a `volume` request without `Capabilities.volume_support`
> (one refusal); (b) a `plane` request **without** `z_indices` covering a position with more than
> one Z plane, with or without `volume_support` (one refusal per such position, sorted by path): Z
> is never expanded into planes implicitly and no plane is chosen for the consumer; (c) a
> `binary_mask_policy` on a position with more than one Z plane, for a `plane` request (with or
> without `z_indices`) or a `volume` request (ADR 0005 BM5). Then **`A_Z_INDEX_NOT_IN_IMAGE`** (new):
> a listed `z` ≥ the Z count of a covered position, one refusal per such position (FOV key, path, Z
> count, the indices it lacks), sorted by path; never clipped, wrapped or served for the positions
> that have it only. All that apply are reported; a refused request has no selection.
>
> **Record and identity.** `Provenance.fov_scope` gains the key `z_indices` (after `excluded`, before
> `scope_digest`): `null` when the request has none, else the list of indices in increasing order.
> `scope_digest` is the SHA-256 of the canonical JSON of
> `{"fov_subset": <mode>, "fovs": <the sorted list>, "z_indices": <null or the list>}`; the AR12
> identity rules (cache reuse, resume and append, pooled products, one scope per analysis) apply to
> it unchanged, so `z_indices` is part of every output and cache identity.
>
> **Versions.** `RESOLVER_VERSION = 5`; every consumer's `SUPPORTED_RESOLVER_VERSIONS` becomes
> `frozenset({5})` in the same wave, checked as ADR 0005 BM10 states; a resolver of version 4 is
> `RESOLVER_VERSION_UNSUPPORTED`.

**ADR 0008**, a paragraph after the decision table (PQ1-PQ9), which also amends "What the run
manifest records" (B1 of the external review, VZ29): "A volume (ADR 0010: an image whose confirmed
`Z` role has size > 1) has **no** row in the table, and the manifest records it as
`plane_statistics = "not_computed_volume"`; the table version does not change. A run with at least one
plane image writes the table, holding the plane images' rows only, with **both** digests, as above. A
run whose included images are **all** volumes writes **no** table: its manifest records
`statistics_artifacts = {"state": "not_computed", "reason": "all_volumes"}` and the two digest fields
present and `null`, and no table file exists; this is the only case in which the digests are absent,
and a table with no row stays invalid (`no_rows`). `RunInputs` refuses a run folder whose rows do not
cover exactly the planes of its plane images, or whose artifacts disagree with that state (ADR 0010
VC1, VC3)."

**ADR 0005**, the status's amendment list gains: "**Amended** by ADR 0010 (resolver contract version
5, volumes): the supported set of BM10 becomes `{5}` in that wave, checked the same way, and F13 then
reads (a) 4, (b) 6, (c) 5, with the cache entry written under version 5; when AR12 and ADR 0010 are
implemented in one wave, version 4 is never released and (a) also covers 3." BM10's parenthesis
"(2 or 4 while the set is `{3}`; 3 or 5 once it is `{4}`)" becomes "(any version other than the
current one: 3 or 4, or a later one, once the set is `{5}`)".

**Roadmap §4**, the bullet "Do not reintroduce `shared` or `axes` fields ..." replaced by: "Do not
introduce `shared`, `axes`, `z` or `projection` fields in `morphobricks.toml`: volumes are a fact of
the images, recorded in the run manifest (ADR 0010)."

**Roadmap §5**, the bullet "3-D (a Z-volume selection) is the fiberfeatures direct route's only, under a
future ADR; `volume_support` is not declared in Stage 2." replaced by: "Volumes are described and handed
off by ADR 0010; a consumer takes them only by declaring `volume_support` (`planes` or `volumes`,
ADR 0009) in its own reviewed change. fiberfeatures declares `volumes` in the resolver-version-5 wave, and the 3-D optical-flow brick once it consumes preprocessing runs (VZ36)."

**Roadmap §9**, the sentence beginning "**3-D: fiberfeatures direct only, under a future ADR**" replaced
by: "**3-D: volumes are described and handed off by [ADR 0010](0010-experiment-v1-volumes.md)**
(owner decisions of 23-26 November 2026): the resolver refuses a whole volume unless a consumer
declares `volume_support`, and serves planes of a volume only for explicitly requested Z indices;
histograms, normalization and QC are not computed for volumes; fiberfeatures takes volumes
(`volume_support = "volumes"`, VZ36), the 3-D optical-flow brick will, and MorphoFeature refuses every volume (ADR 0009 P-2)." In the same paragraph,
the sentence "Future 3-D mask/plane semantics need a separate versioned decision aligned with
preprocessing and MorphoFeature; do not anticipate them with contradictory v1 fields." is replaced by:
"3-D mask and plane semantics are ADR 0010's (volume label masks, one 3-D object per FOV, mask, time
point and value; explicit Z planes); 3-D measurement by a consumer is that consumer's own reviewed
change."

**Roadmap §6**, the fiberfeatures row's "the only 3-D (volume) route, under a future ADR" replaced by:
"full 3-D volumes by declaring `volume_support = "volumes"` in its own reviewed change, in the resolver-version-5 wave (ADR 0009, ADR 0010 VZ36)".

**Conformance plan §4, row "Histogram table v6"**, the words "one row per plane" read: "one row per
plane of each plane image; a volume (ADR 0010) has no row, and a run whose images are all volumes has
no table (ADR 0010 VC1)".

**Conformance plan §4, row "Volume"**, replaced by: "A `volume` request is `A_VOLUME_NOT_SUPPORTED`
unless the consumer declares `volume_support`; a `plane` request without `z_indices` covering a
position with more than one Z plane is `A_VOLUME_NOT_SUPPORTED` with or without it; a `plane` request
with `z_indices` selects exactly those Z of every `t` and records them, and an index an image lacks is
`A_Z_INDEX_NOT_IN_IMAGE`; with the capability, a one-slice volume selects exactly what the plane
request selects (`v01`); a volume is selected as every Z of one `t`; `z_indices` is recorded in
`fov_scope` and covered by `scope_digest`; `RunInputs.read_plane` without `z` and `read_image` without
`volume=True` refuse a volume, and statistics of a volume are `VOLUME_STATISTICS_NOT_COMPUTED` under
every normalization scope, refused before any fit, application, QC or reuse; `read_objects` refuses a
coordinate outside its selection; `read_mask_volume` is the only whole-volume mask read; a run of
volumes only publishes no statistics table and opens. Each consumer's declared capabilities are
tested, the negative routes of `none` and `planes` included; P59-P70 and P73-P100 (ADR 0010)."

## Rejected alternatives

- **A Z field in `morphobricks.toml`** (a unit key such as `volume = true`, or `z` per unit): a second
  statement of a fact the image already gives, which could disagree with it and would need its own
  contradiction refusal; it breaks §1 and §4.7's rule that the file holds no axes; and it would make the
  amendment a new field (readers pinned earlier would refuse it). Z is recorded where axes are.
- **Keeping gate 1 and adding an opt-out** (`allow_z` for 3-D tools): two ways to describe one
  experiment, and the description step would still decide something the hand-off decides (VZ1).
- **Per-plane histograms for volumes in the first step:** the owner chose "disabled" (VZ2); a per-plane
  result would be passed off as the volume's.
- **Serving a volume as planes implicitly** (today's `plane_selections`, one selection per `(t, z)`;
  MorphoFeature's `run_config._planes`), a default slice, or a projection chosen for the consumer:
  refused by VZ3 and VZ11. *History:* the owner's decision of 23 November 2026 (#438 comment 3) also
  rejected any per-plane opt-in; the owner's decision of 26 November 2026 (VZ11) reverses that for an
  **explicit, recorded** request of Z indices ([decision history](#decision-history)).
- **Always refusing a plane request on a volume** (the first draft's rule (b), with or without
  `volume_support`): superseded by VZ11.
- **Refusing a mixed description in preprocessing,** in a run or inside one unit: the owner chose a
  warning (VZ4, VZ8).
- **A volume-only Z code** (`R_VOLUME_Z_UNCALIBRATED`, then `W_VOLUME_Z_UNCALIBRATED`, VZ17):
  replaced by the one code `W_AXIS_UNCALIBRATED` with its axis (VZ18).
- **Refusing a volume with no Z step** (the first draft's `R_VOLUME_Z_UNCALIBRATED` refusal at run
  publication, from VZ5), or requiring X and Y in a length unit for volumes: replaced by VZ12 and VZ9
  (recorded as unknown with a code; the consumer that needs it refuses).
- **Refusing volume masks in the first step:** the owner accepted them (VZ10).
- **Inferring Z extent from histogram rows** (today's `_fov`): wrong as soon as volumes have no rows.

## Proposed fixtures and conformance

**No new TOML fixture.** The description of a volume experiment has no field that differs from a 2-D
one, so a single-file fixture cannot express any rule here; `v01` (and `v08` for masks) serve as the
descriptions of the scenarios below. `i21`'s header comment "(v1 is 2-D only; ...)" is reworded on
acceptance to "a mask has its image's axes" (comment only; the expected code is unchanged). The
fixture counts do not change.

Scenarios for the conformance plan §3 (P41-P58 and P71-P72 are proposed by ADR 0009, so these are P59-P70 and, after the external review, P73-P100; several can be parameterized unit tests over a few generated TIFF and OME-Zarr trees):

| # | Setup | Expected |
|---|---|---|
| P59 | `v01` with ZYX TIFF stacks (Z = 5), X, Y and Z steps all in the header (µm), so every image is a volume and every axis calibrated (M2) | Described, tagged and published without projection; run manifest: every image `z_count = 5`, `t_count = 1`, `image_kind = "volume"`, `plane_statistics = "not_computed_volume"`, `pixel_sizes` with the `Z` entry's source `header` and `reason` `null`; `checks` is `[]` (all volumes, all calibrated); `statistics_artifacts = {"state": "not_computed", "reason": "all_volumes"}`, both table digests and `image_qc` `null`, and no table or QC file in the output (VC1); `RunInputs.open` succeeds on the published run and every image reads `c_count`, `shape`, `plane_count = 5`, `statistics_rows = 0`; `RunInputs.fovs()` gives `z_count = 5` from the manifest; the notebook names "not computed: volume" at the Run step |
| P60 | As P59, (a) no Z step anywhere; (b) Z stated as `pixels`; (c) Z stated in `calibration.csv` (µm); (d) header Z step in an unsupported unit; (e) no X/Y size anywhere, Z in the header; (f) a fiberfeatures-like test brick that reads explicit XY planes of volumes (its manifest `volume_support = "planes"`), uses only X and Y, and chooses its section with `section_by = "calibration_unit"` (ADR 0011), on (e), then on X/Y stated as `pixels` with Z in the header (M3) | `describe` and the run succeed in every case (VZ12, VZ9). (a), (d): `Z` entry `source = "unknown"`, `value` and `unit` `null`, `reason = "W_AXIS_UNCALIBRATED"`; (b): `source = "pixels"`, same reason; (a), (b), (d) also list one `checks` object `{code: "W_AXIS_UNCALIBRATED", axis: "z"}` with every volume, and the report gives the fix; (c) source `stated`, reason `null`; (e) `X` and `Y` `unknown` with `W_AXIS_UNCALIBRATED`, exactly as for a plane image (a plane-image run without X/Y sizes records the same). A step is never copied from X, Y or another image, and never written as 0 or 1. (f) on (e): the brick refuses each FOV naming the image and axes `x`, `y` (never the `pixels` section); with X/Y stated as `pixels`: the `pixels` section |
| P61 | `v01` with `CTRL` volumes (Z = 5) and `DrugA` planes; and a variant with both kinds in one imaging unit, one biological repeat and one condition | Published; `checks` holds one `W_MIXED_PLANES_AND_VOLUMES` object with `counts`, every image (`fov_key`, `path`, `z_count`, `source = null`) and, in the variant, `places` listing that condition, repeat and imaging unit, then the run; the report gives the same with the text; no `R_UNIT_NOT_HOMOGENEOUS` for Z extent (VZ8); plane images have histograms and QC, volumes none |
| P62 | Resolver on P59's run: (a) `plane` request without `z_indices`, without `volume_support`; (b) the same with it; (c) `volume` without it; (d) `volume` with it; (e) `plane` with `z_indices = (0, 2)`, without `volume_support`; (f) `plane` with `z_indices = (5,)`; (g) `volume` with `z_indices`, and `z_indices = ()` or `(2, 0)`; (h) direct reads: `read_plane(fov)`, `read_plane(fov, z=2)`, `read_image(fov)`, `read_image(fov, volume=True)` | (a) and (b) `A_VOLUME_NOT_SUPPORTED` per position, no selection; (c) `A_VOLUME_NOT_SUPPORTED` (rule a); (d) one selection per `t` with every Z; (e) one selection per position with `(0, 0)` and `(0, 2)` only, `fov_scope.z_indices = [0, 2]`, and a `scope_digest` different from (e) with `(0,)` and from a `None` request; (f) `A_Z_INDEX_NOT_IN_IMAGE` per position naming `z_count = 5`, no selection; (g) `ValueError` (malformed), nothing read; (h) `read_plane(fov)` and `read_image(fov)` refused (`RunInputsError` naming the image and `z_count`), no pixel read; `read_plane(fov, z=2)` returns slice 2; `read_image(fov, volume=True)` the whole volume. On a plane image `read_plane(fov)` and `read_image(fov)` behave as today |
| P63 | Resolver on P61's run: `volume` with `volume_support`; `plane` without `z_indices`; `plane` with `z_indices = (0,)`; `plane` with `z_indices = (3,)` | `volume`: volumes as every Z, plane images as one-slice volumes (AR3); `plane` without `z_indices`: refused for every volume position, listed by path, no selection; `(0,)`: every image's Z 0, recorded; `(3,)`: `A_Z_INDEX_NOT_IN_IMAGE` for every plane image, listed by path, no selection (never served for the volumes only) |
| P64 | `RunInputs` on P61's run and on its variant: (a) `histograms()`; (b) `histograms(plane images)`; (c) `histograms(a volume)`; (d) a normalization fit at each ADR 0011 scope (`biological_repeat`, `fov`, `plane`, `patch`) for plane images and for a volume's `z_indices = (1,)` planes; (e) `require_plane_statistics` before applying the variant's mixed-repeat fit to a volume; (f) a repeat holding only volumes; (g) `image_qc()` and `image_qc(fovs)` for every image; (h) each consumer's conformance: it obtains rows only through `RunInputs.histograms` | (a) refused, naming every volume; (b) their rows; (c) `VOLUME_STATISTICS_NOT_COMPUTED` naming it; (d) plane images: as today, the `biological_repeat` fit of the mixed repeat over its plane images only, naming the volumes left out; the volume's planes: `VOLUME_STATISTICS_NOT_COMPUTED` at every scope, `patch` included; (e) refused, the repeat's fit never applied; (f) no fit, a request is `VOLUME_STATISTICS_NOT_COMPUTED` naming the volumes, never an empty fit; (g) plane images their QC, volumes refused; (h) holds. Never empty, zero or per-slice values |
| P65 | `v08` on P59's stacks: (a) `Nuclei` masks with Z = 5; (b) 2-D masks; (c) `TumorRegion` as objects with `binary_mask_policy`, as a `volume` request and as a `plane` request with `z_indices = (1,)`; (d) two FOVs whose `Nuclei` masks both hold value 7; (e) a per-plane measurement of `Nuclei` with `z_indices = (1, 2)`, one object present on both planes | (a) accepted (VZ10), paired by recorded identity, `instances` values read per FOV, mask and time point over the volume; (b) refused by the mask check (Z differs); (c) `A_VOLUME_NOT_SUPPORTED` in both forms (BM5, F09 unchanged); (d) two objects, never joined by the value; (e) two rows, keyed (FOV key, `Nuclei`, `t`, 1, value) and (…, 2, value), both carrying the same 3-D identity column; no duplicate key, no merged row; an object absent from a read plane has no row for that plane, never a zero measurement (M4) |
| P66 | Projection on P59's stacks; and a conversion record version 4 written before this ADR (projection with the stack's Z step known, with it unknown, and with a stated step) | Still offered, with no default method, beside *Keep the 3-D stacks*; the copy and its conversion record version 4 as today; the projected run is all planes. The old record is read unchanged and written back byte for byte (its `null` source, no `reason`); only the new run manifest uses the extended `pixel_sizes` (VC4, B6) |
| P67 | A T-only time-lapse (T = 10, no Z) and a one-slice Z (Z = 1) with no Z step anywhere | Unchanged from today: plane images, histograms and QC per plane, no Z calibration required: the one-slice image's `Z` entry has `source = "unknown"` and `reason = null`, and `checks` holds no `W_AXIS_UNCALIBRATED` with `axis = "z"` |
| P68 | Versions and closed records | A run manifest of the previous version is refused by `RunInputs` with the fix; a manifest without `checks`, with `checks` not a list, with any object of the list missing a key or holding an unknown one (each object checked on its own, M1), with a `pixel_sizes` entry without `reason`, with a `null` source, or with an unknown key, is refused; a `Z` entry with `reason = "W_AXIS_UNCALIBRATED"` on an image with `z_count = 1` is refused; a consumer pinned to the previous resolver version refuses the new one before any read; a run folder whose histogram table has a row for a volume (or none for a plane image) is refused |
| P69 | A chosen consumer (ADR 0009) on P59's and P61's runs: `volume_support = "none"`; `"planes"` and `"volumes"` with `mixed_volume_support = false` | `none`: refused early, at axis confirmation and at `describe --consumer` (ADR 0009 P45); `planes`/`volumes` on P61: `mixed_volumes` (P46); on P59 both pass, and the hand-off routes as ADR 0009 P71. Never first at the hand-off. With *No consumer check* the consumer's own guard refuses at the hand-off |
| P70 | A test consumer with `requires_calibration = ["z"]` (ADR 0009 O10), on P60 (a) and (c); then (a) with *No consumer check* | (a) refused early, at axis confirmation, at `describe --consumer` and at the run's re-check, as `R_CONSUMER_DIMENSIONS_NOT_ALLOWED` kind `calibration`, naming the consumer and every volume with its z source; nothing published. (c) passes. With *No consumer check*: published with `W_AXIS_UNCALIBRATED`; the consumer's own guard refuses at the hand-off before any computation (ADR 0009 P72) |
| P73 | Every image a volume (P59), then the run opened and every statistics call made | Published; `RunInputs.open` succeeds; no table or QC file; `histograms()`, `histograms(fovs)`, `image_qc()` and `require_plane_statistics` refuse with `VOLUME_STATISTICS_NOT_COMPUTED` naming every volume; pixels and masks read normally (VC1) |
| P74 | A three-channel CZYX volume (Z = 5) whose header names no channel, tagged with three channel IDs | `c_count = 3`, `z_count = 5`, `t_count = 1` from `shape` and roles; the identity check passes; every channel reads (VC2) |
| P75 | A volume with Z = 5, T = 3 and a distinct value in every `(t, z)`; its label mask of the same sizes | `volume` request: three selections, each with every Z; `plane` with `z_indices = (1, 3)`: exactly six planes; image and mask values agree at every coordinate read |
| P76 | An ImageJ stack whose pages could be Z or T | Refused until the roles are confirmed (axis review, unchanged); never a guessed reading |
| P77 | An OME-Zarr multiscale volume (Z = 20 at level 0, 5 at a lower level, scales per level) | Described with level 0's sizes and steps; no other level is read or handed off (VC14) |
| P78 | Two covered volumes with Z = 3 and Z = 7; `z_indices = (4,)`; then the same with `fov_subset` naming only the Z = 7 volume | First: `A_Z_INDEX_NOT_IN_IMAGE` for the Z = 3 volume, no selection; second: served and recorded |
| P79 | `z_indices = (True,)`, `(1.0,)`, `(-1,)`, `(1, 1)`, `[1]`, `(numpy.int64(1),)` | `ValueError` each, before anything is classified or read (VC13) |
| P80 | `fov_subset` with an unknown key and `z_indices` an index some image lacks | `A_FOV_NOT_IN_RUN` alone, `fov_scope = None`, no `A_Z_INDEX_NOT_IN_IMAGE` (VC13) |
| P81 | Resolve `z_indices = (1,)`, then `read_objects(selection, "Nuclei", t=0, z=4)`; and each consumer's reads made for a resolved request | Refused with `RunInputsError` before any mask pixel is read; each consumer passes only coordinates of `selection.planes` (VC8) |
| P82 | A volume label mask: `read_mask_volume(fov, "Nuclei")`; `read_mask(fov, "Nuclei")` without `z`; a T > 1 mask without `t`; a memory limit below the need | `(Z, Y, X)` labels as stored; `read_mask` without `z` refused; omitted `t` refused; memory refused before any read (VC9) |
| P83 | One label value in several Z planes, masks, FOVs and time points | One 3-D object only for the same FOV, mask, `t` and value; per-plane rows keyed with `z` |
| P84 | A `binary` volume mask with value 3 on one plane and 7 on another | `R_MASK_CONTRADICTS_REPRESENTATION` (BM11, file-wide), never accepted plane by plane |
| P85 | Anisotropic volumes (X 0.10, Y 0.15, Z 0.70 µm), fluorescence and RGB | Steps recorded as they are; channels mapped as declared; no conversion, projection or single scalar size anywhere (VC10) |
| P86 | `pixel_sizes` entries: `Z` with `unit = "second"`; `X` `header` with `value = null`; `pixels` with a value; `reason` disagreeing with the matrix | Each manifest refused; none passes a `requires_calibration` check (VC4) |
| P87 | A measured step of exactly 1 µm on one image, none on another | 1 µm kept as `header`; the other `unknown`, `null`, with its reason; never 1 (VC4) |
| P88 | Manifests with `z_count` disagreeing with `shape`, `t_count = 0`, `z_count = true`, an absent role with count 2, `image_kind` or `plane_statistics` disagreeing with `z_count` | Each refused before any pixel or statistic is served (VC3) |
| P89 | A T = 10 plane image with rows only at `t = 0`; a duplicated row; a row at `t = 12`; a row naming no image of the manifest | Each refused; no pooled fit (VC3) |
| P90 | QC rows missing for a plane image; a QC row for a volume | Run refused, never read as "no QC failure" (VC3, VC6) |
| P91 | A mixed run with `checks = []`; with two mixed-warning objects; with counts or places that disagree with the entries | Each refused (VC5) |
| P92 | A mixed repeat (plane images A, B; volume C), request `fov_subset` = A, C, `biological_repeat` scope | The fit uses A only; `fov_scope.excluded` lists B, `statistics_not_computed` lists C (VC7) |
| P93 | `per_time_point` on a repeat with a T = 2 plane image and a T = 10 volume, at `t = 7`; and `pooling = "conditions"` | `VOLUME_STATISTICS_NOT_COMPUTED` for `t = 7`, never a borrowed fit or a missing group (VC7) |
| P94 | A patch of a volume's explicit plane; spies on normalization fitting, fit loading, application, cache lookup and QC computation | The refusal comes before every spied call; none is called (VC6) |
| P95 | A `volume_support = "none"` test consumer, a volume run published with *No consumer check*; it tries a `z_indices` request, `read_plane`, `read_window`, `read_mask` | Its own guard refuses before every route; no pixel read (VC10) |
| P96 | A `volume_support = "planes"` test consumer tries `read_image(fov, volume=True)` and `read_mask_volume` | Its own guard refuses; no pixel read (VC9, VC10) |
| P97 | A conversion record version 4 from before this ADR, with an unknown and with a stated original Z step | Read and written back unchanged; the new run manifest uses the new codec (VC4) |
| P98 | Calibration added, changed or removed after publication | The old run refused (`run_inputs.py:521-529`, unchanged); a re-run records the new `pixel_sizes`, `checks` and identity |
| P99 | A plane-image run, then the same output folder re-run after its images became volumes | No old table, QC file or staged rows remain or are read; the manifest is VC1's `not_computed` state (VC1) |
| P100 | Two `resolve_request` calls of one analysis with the same `fov_subset` and different `z_indices`; then reuse of an output made with other `z_indices` | Different `scope_digest`s; the consumer refuses the analysis and the reuse before any read |

MorphoFeature's own rows (P-2: every Z > 1 image and every mixed run refused on every route) are
ADR 0009's P49.

## Prerequisites and order

Unchanged by the decisions of 26 November 2026, restated with what each now carries:

- **P-1: this amendment of experiment-v1's 2-D scope** (§1, §4.5, §4.7, §7, §8 above). It is
  ADR 0009's P-1 and is offered for acceptance only after ADR 0009 is accepted (VZ6).
- **P-2: MorphoFeature's Z and mixed runtime guard** (ADR 0009 P-2). MorphoFeature refuses, on every
  route, every run with a `Z` > 1 image and every run mixing plane images and volumes, before any
  provider runs (VZ8: "MorphoFeature still refuses mixed plane/volume runs for now"). VZ11 does not
  relax it (VZ15): MorphoFeature's manifest keeps `volume_support = "none"`; it may later serve
  volumes through explicit `z_indices` (`"planes"`) only by its own reviewed change.
- **Preprocessing #438: the Z gate moves to the `RunInputs` hand-off.** The description-step
  refusal (`z_stack_not_supported`) is lifted only after P-1 is accepted and P-2 is implemented. The
  hand-off then is the one hard gate (VZ1): `RunInputs` reads `z_count`, `t_count`, `image_kind`,
  the extended `pixel_sizes`, `plane_statistics` and `checks` from the new run-manifest version; its
  statistics entry points and direct reads refuse volumes as above (B1, B2); and the resolver's next
  contract version applies rule (b), `z_indices` (recorded and in `scope_digest`) and
  `A_Z_INDEX_NOT_IN_IMAGE`. #438's first step lands with all of them, never with the description
  gate lifted and the hand-off unchanged (today's `plane_selections` would serve a volume as planes,
  `_fov` would read `z_count = 1`, `read_plane(fov)` would return slice 0, and `histograms()` would
  silently omit volumes). Consumers that apply a normalization or QC (CellPatcher, MorphoEmbed,
  MorphoFeature, fiberfeatures) call `require_plane_statistics` before any fit, application, QC or
  reuse in the same wave as the resolver version, stop using `RunInputs.records`, bind their reads to
  their selections, and fiberfeatures' calibration-chosen section refuses `unknown` (I6). #438's
  first step also implements VC1-VC16: the artifact states, the acquisition fields, the manifest
  invariants, the separate calibration codecs, `image_qc`, `read_mask_volume`, the `z_indices` and
  refusal rules, and the mask step's `evidence_scope`; and the combined manifest release writes every
  field at once (VC15).

## Consequences

- **Users** can describe, tag, calibrate and publish Z-stacks without projecting them; a missing Z
  (or X, Y) step no longer stops `describe` or the run: it is shown at the Axes step and recorded as
  unknown with its code, and can be stated later (VZ9, VZ12). A run or unit that mixes volumes and
  planes is warned about and recorded, not refused (VZ8).
- **Consumers** must read a volume's calibration from the record and refuse an unknown step they
  need themselves; nothing fills it in for them. A consumer that wants single planes of a volume
  names the Z indices in its request, and its outputs carry them (VZ11). A consumer that sends a
  `plane` request without `z_indices` on a volume is refused instead of silently receiving every
  slice, which changes today's behaviour of `plane_selections`. A consumer never normalizes a volume
  or its planes under any scope, never applies a fit of other images to them, and reads histogram
  rows only through `RunInputs.histograms(...)`; per-plane object rows of a volume carry `z` in
  their key.
- **MorphoFeature** keeps refusing every volume and every mixed run (P-2); nothing in this ADR makes
  it 3-D.
- **Early failure** for consumer mismatches comes from ADR 0009's consumer manifest when a consumer
  is picked, including an "explicit planes only" consumer (`volume_support = "planes"`) and a
  declared calibration need (`requires_calibration`); with *No consumer check* only the consumer's own
  guard refuses, at the hand-off.
- **Versions:** a new run-manifest version (new per-image fields, `pixel_sizes` with `reason` and
  `unknown`, the `checks` key), resolver-contract version 5 and a new resolver code, and four
  `RunInputs` API changes; no `morphobricks.toml` version change and no histogram-table version
  change. Every run folder made
  before is refused by the new reader and must be re-run (AR10).
- **Mixed runs and explicit planes (M4).** One `z_indices` tuple applies to every image the request
  covers, and a plane image has only `z = 0`: a `planes` consumer that wants Z indices above 0 of
  the volumes of a mixed run names those volumes in `fov_subset` (P63 `(3,)` is refused, never
  served for the volumes only).
- **A run of volumes only** publishes and opens with no histogram or QC table, saying so (VC1). Every
  acquisition size of every image is recorded from its shape and roles, never from statistics (VC2).
- **Volume masks** (VZ10) are in scope from the first Z release, so the mask identity rules (pairing
  by recorded identity, objects by FOV, mask, time point and value) must be implemented for 3-D masks
  in the same release; 2-D masks on volumes and BM5 conversions stay refused.

## Modelling choices for the owner's review

None of these is an owner decision; each may be amended. Choices 3, 4, 5, 7 and 8 of the first draft
are now owner decisions (VZ12, VZ9, VZ10, VZ8, VZ11) and are kept here, marked, for traceability.

1. **No Z field in `morphobricks.toml`** (volume-ness from the confirmed roles, recorded in the run
   manifest). *Alternative:* a per-unit declaration `volume = true` checked against the images (a new
   field and a new contradiction code; see [rejected alternatives](#rejected-alternatives)).
2. **Amendment of v1, not `schema_version = 2`.** *Alternative:* a new schema version, so that a file
   itself says it may describe volumes; it would change no byte of the file except the version and
   force every reader to accept two versions or refuse every existing file (AR10).
3. *Resolved by VZ12:* an unknown Z step blocks neither `describe` nor the run; it is recorded with
   `W_AXIS_UNCALIBRATED` (VZ18; first revision: `R_VOLUME_Z_UNCALIBRATED`). (First draft: a refusal at run publication.)
4. *Resolved by VZ9:* X and Y of a volume follow the plane rule. (First draft alternative: require
   all three axes in a length unit.)
5. *Resolved by VZ10:* volume masks accepted, read over the whole volume, with the 2-D identity
   checks.
6. **One field `plane_statistics` per image covering histograms, normalization and QC together**, value
   `"not_computed_volume"` (enumeration `"computed" | "not_computed_volume"`, VZ26); a pooled fit names the volumes it left out. *Alternatives:* one status per
   product (more fields, the same information while all three are disabled together); a run-level
   list of volumes instead of a per-image field.
7. *Resolved by VZ8:* a mix inside one unit is warned and recorded, never refused.
8. *Resolved by VZ11, encoded as:* an explicit request field `z_indices` (one tuple for the whole
   request, strictly increasing), served only with `planes = "plane"`, needing no `volume_support`,
   with a new code `A_Z_INDEX_NOT_IN_IMAGE` for an index an image lacks. *Alternatives of the
   encoding:* indices per FOV (a request would have to name every FOV); require `volume_support` for
   an explicit plane request (narrower than "if the consumer asks, they can have it"); serve only the
   positions that have the index (a silent subset, rejected).
9. **RGB volumes are allowed** and need `rgb_support` and, in the consumer manifest,
   `volume_support` `"planes"` or `"volumes"` (at the resolver, a whole-volume request needs
   `Capabilities.volume_support = true`; an explicit plane request of an RGB volume `rgb_support`
   only). *Alternative:* refuse RGB volumes in the
   first step.
10. **Names:** `W_AXIS_UNCALIBRATED` with `axis` `x`, `y`, `z` (the owner's example, VZ18; it is
    written for `pixels` as well as `unknown` (confirmed by VZ24), since neither gives a length, and the `source` says
    which; *alternative:* only for `unknown`, leaving a deliberate `pixels` statement without a
    code),
    `W_MIXED_PLANES_AND_VOLUMES` (a preprocessing warning code in §8, which lists no warning in its
    `R_*` table today), `VOLUME_STATISTICS_NOT_COMPUTED` (a RunInputs code, not an experiment-v1 or
    resolver code), `A_Z_INDEX_NOT_IN_IMAGE` (a resolver-contract code), the request field
    `z_indices`, the manifest fields `z_count`, `t_count`, `image_kind`, `plane_statistics`,
    `checks`, and the `pixel_sizes` key `reason`. *Alternatives:* a lower-case preprocessing issue code for the warning
    (`mixed_planes_and_volumes`), or the RunInputs refusal as a resolver-contract code.
11. **Z extent and calibration are not compared between images** (different extents and steps are
    allowed and recorded; today's `different_plane_counts` and `different_pixel_sizes` stay warnings).
    *Alternative:* refuse a run whose volumes differ in Z step.
12. *Resolved by VZ21:* **`patch`-scope normalization of a volume's explicit planes is refused in the first Z release**
    (B1), although it is fitted from the patch's own pixels and reads no table: VZ2 disables
    normalization of volumes "at first", and a patch of a volume's plane is part of a volume.
    *Alternative:* allow it, since no statistic of other images is applied, recording `z` with the
    patch; it would be the first normalization of volume data and is the owner's call.
13. *Accepted by VZ23:* **One calibration record: `pixel_sizes`, extended** with `reason` and an explicit `unknown`
    source (I2), not a second `calibration` field. *Alternatives:* a new `calibration` field that
    replaces `pixel_sizes` (renames every consumer's read for no information gained), or one derived
    beside it (two records that can disagree).
14. *Accepted by VZ23:* **Statistics are refused at named `RunInputs` entry points** (`histograms(fovs)`, the whole
    table refused on a run with a volume, `require_plane_statistics`), and consumers read rows only
    through them (B1). *Alternatives:* `histograms()` returning the plane rows silently (a volume
    would be missing data treated as absent, against VZ2); a manifest check inside the normalization
    reader (normalization is below preprocessing and has no manifest).
15. *Accepted by VZ23:* **Direct reads: `read_plane` without `z` and `read_image` without `volume=True` refuse a volume**
    (B2). *Alternatives:* keep `z = 0` as default (a silent first slice); remove `read_image` for
    volumes altogether (a `volumes` consumer would lose its one whole-volume read).
16. *Accepted by VZ23:* **`z_indices` inside `fov_scope` and `scope_digest`** (I4), reusing AR12's record, digest and
    identity rules. *Alternative:* a separate `z_digest` beside `scope_digest` (a second identity key
    every consumer must carry and compare).
17. *Accepted by VZ35:* **Field names and shapes added after the external review:** `statistics_artifacts` (`state`,
    `reason`), `shape`, `c_count`, `statistics_rows`, `plane_count` redefined as physical planes
    (VC1, VC2); `image_qc(fovs)`, `require_plane_statistics`, `read_mask_volume`,
    `VolumeStatisticsNotComputedError` and its module `run_inputs_statistics`, `z_index_refusals`,
    the fit record's `statistics_not_computed`, the mask step's `evidence_scope`. *Alternatives:*
    keep `plane_count` as the row count and add `physical_planes` (keeps a name whose meaning the
    review found ambiguous); record per-role sizes as a mapping instead of `shape` (a second
    statement of the axes).
18. *Accepted by VZ35:* **`RunInputs.records` becomes internal** (VC6). *Alternative:* keep it public and document it as
    plane images only (a silent omission of volumes, against VZ2).
19. *Accepted by VZ35:* **`z_indices` refuses NumPy integers** (VC13), so the recorded value is always a native `int`.
    *Alternative:* accept and convert them (one more conversion rule every caller must know).
20. *Accepted by VZ35:* **Homogeneity leaves out `Z` and `T` entirely** (VC11), size and presence. *Alternative:* compare
    `T` presence (today's rule compares interpreted axes; a unit mixing time-lapses and still images
    would then be refused).

## Decision history

- **23 November 2026** (#438 comments 2-5): describe volumes, gate at the hand-off (VZ1); statistics
  disabled for volumes (VZ2); a Z run only to volume-capable bricks, **no per-plane opt-in, and
  MorphoFeature's `run_config._planes` stops expanding Z** (VZ3); mixed runs warned in preprocessing,
  refused by MorphoFeature (VZ4).
- **24 November 2026**: order Stable 1, ADR 0009, this amendment, #438 (VZ6). Z calibration
  mandatory (VZ5) was taken from #438's "Tests" section. The first draft encoded VZ5 as a refusal at run publication and VZ3 as
  "a `plane` request on a volume is always refused", and left five questions open.
- **26 November 2026** (VZ8-VZ12): the five questions answered. **VZ11 reverses the 23 November
  decision against a per-plane opt-in**: a plane request on a volume is allowed when the consumer
  names the Z indices explicitly, and is recorded; what stays from VZ3 is that Z is never expanded
  into planes implicitly and never projected for the consumer. **VZ12 replaces VZ5**: an unknown Z
  step is recorded with `R_VOLUME_Z_UNCALIBRATED` and blocks neither `describe` nor the run; the
  consumer that needs it refuses. MorphoFeature's P-2 guard is unchanged.
- **26 November 2026, second round** (VZ13-VZ20): ADR 0009 amended on its own branch (O9: three
  `volume_support` values with CM5 routing; O10: `requires_calibration`, revising CM4); P-2 kept;
  BM5 kept for explicit planes; the Z code renamed to `W_VOLUME_Z_UNCALIBRATED` (VZ17) and then
  merged into one code for any axis, `W_AXIS_UNCALIBRATED` (VZ18); the four-level mixed warning
  and "an unknown step never blocks preprocessing" confirmed (VZ19, VZ20).
- **30 November 2026** (review on the PR; no owner decision changed): rebased on `ce7c0c7`
  (ADR 0011 accepted), evidence re-read at preprocessing `614d52e`; the two blockers and nine
  important points answered ([revision](#revision-after-the-review-of-30-november-2026)); modelling
  choices 12-16 added for the owner's tick; VZ7's external review recorded as not yet held.
- **30 November 2026, owner answers** (VZ21-VZ27): `patch` refused for volumes; VZ7's review held,
  not waived; choices 13-16 accepted; `W_AXIS_UNCALIBRATED` kept for `pixels`; `image_kind` and the
  enumeration `not_computed_volume`; one combined manifest and resolver bump. Review points M4 and
  M6 applied as wording (Consequences, the §7 bullet); M3 and M8 were already applied by the
  revision.
- **30 November 2026, external review (VZ7, VZ22)** of `93ba104`: "accept after listed fixes", B1-B7,
  I1-I14, M1-M8, P73-P100, no challenge to an owner decision ([verbatim](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/57#issuecomment-7270052638)). Owner answers VZ28
  (`read_mask_volume`) and VZ29 (no statistics tables for a run of volumes only). The fourth revision
  adds VC1-VC16, P73-P100 and modelling choices 17-20.

- **2 December 2026, owner answers on the draft implementation** (VZ30-VZ35): one run-level
  `W_AXIS_UNCALIBRATED`; mixed runs checked early and warned with counts, places, downstream meaning
  and fix, never refused (a clarification of VZ4, VZ8, VZ19); the keep-or-project choice recorded
  as `z_handling`; the VC6 wording; VC11 on the confirmed roles; choices 17-20, AR12 in the same
  wave, `convert` of volumes and `RunInputs.check_consumer` accepted.

## Open questions for the owner

None. The five questions of the first draft were answered by VZ8-VZ12 and the eight questions of
the first revision by VZ13-VZ20 (26 November 2026). The one choice made in encoding them is VZ18's:
one code, `W_AXIS_UNCALIBRATED`, with no separate volume Z code (modelling choice 10 also lists
writing it for `pixels`, confirmed by VZ24). The revision of 30 November 2026 added modelling
choices 12-16; the owner answered them, and the review's minor points M1, M2 and M5, the same day
(VZ21-VZ27). Before acceptance: ADR 0009 accepted (VZ6) and VZ7's external review held and linked
here (VZ22): done on 30 November 2026 ([the review](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/57#issuecomment-7270052638)), answered by the fourth revision
(VZ28, VZ29 and VC1-VC16). Modelling choices 17-20 are the fourth revision's, accepted by VZ35 (2 December 2026).

## Revision after the review of 30 November 2026

The review on the PR (verdict "accept after listed fixes") found two blockers and nine important
points. Each is answered here. The minor points were settled afterwards: M1, M2, M5, M7 by the
owner (VZ25, VZ26, VZ27, VZ24); M3 (refusal position, covered positions) and M8 (the `README.md`
conflict) by this revision; M4 and M6 as wording (Consequences; the §7 bullet).

| # | Finding | Answer |
|---|---|---|
| B1 | ADR 0011's scope words (`biological_repeat` default, `fov`, `plane`, `patch`) left VZ2 open: a mixed repeat's fit could be applied to a volume's explicit planes, a repeat of volumes only gave an absent group, `patch` was undecided, and no `RunInputs` entry point could raise `VOLUME_STATISTICS_NOT_COMPUTED` (`histograms()` is table-wide; normalization reads the table by path) | A table per scope word (all refused for a volume and its planes; `patch` too, choice 12); the fit of other images never applied; named entry points `histograms(fovs)` (whole table refused on a run with a volume) and `require_plane_statistics`; rows only through `RunInputs` (P64) |
| B2 | `RunInputs.read_plane(fov)` defaulted to `z = 0`; `read_image` handed any caller a whole volume | `read_plane` without `z` and `read_image` without `volume=True` refuse a volume (choice 15; P62 (h)) |
| I1 | "The run's checks" did not exist in `run_manifest.json` | A required top-level key `checks` with an exact closed shape (P61, P68) |
| I2 | A new `calibration` field duplicated `pixel_sizes`; ADR 0009's `x`/`y` rules need a record before #438 | `pixel_sizes` extended (`reason`, `unknown`), the one record (choice 13); ADR 0009 applies `requires_calibration` only once it is implemented (its P-3), with no interim reading |
| I3 | A `z` entry on one-slice images contradicted §8, VZ18 and ADR 0009 | `W_AXIS_UNCALIBRATED` for `z` on volumes only; pinned in P67 and P68 |
| I4 | The identity of `z_indices` was unspecified | `fov_scope.z_indices` and `scope_digest` over it, AR12's rules unchanged (choice 16; P62 (e)) |
| I5 | Replacement text not verbatim for ADR 0002, ADR 0008, the roadmap and the §8 row | All written out [above](#proposed-normative-text), resolver contract version 5 |
| I6 | ADR 0011's `section_by = "calibration_unit"` could read `unknown` as `pixels` | `unknown` selects no section and is refused; `pixels` only when stated (Interactions; P60 (f)) |
| I7 | Per-plane rows of one 3-D object shared one key | Rows keyed with `z`, the 3-D identity a separate column, never merged (P65 (e)) |
| I8 | VZ7's external review was not recorded | Recorded as not yet held; acceptance waits for it or its waiver (status) |
| I9 | Stale line citations | Every citation re-read at preprocessing `614d52e`, MorphoFeature `863f62e`, normalization `a58ced4` (Context) |

## External review of 30 November 2026 — responses

The external review ([verbatim on the PR](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/57#issuecomment-7270052638)) read revision `93ba104`. Every blocker was checked
against preprocessing `614d52e`, normalization `a58ced4` and the Spec at `ce7c0c7`, and holds. No owner
decision is reopened; the review raised no challenge to one. Its two interface questions are VZ28 and
VZ29.

| # | Finding | Answer |
|---|---|---|
| B1 | A run of volumes only had no valid histogram artifact (ADR 0008 requires both digests; a table with no row is invalid; staging names files from `records[0]`) | VC1 (VZ29): `statistics_artifacts`, no table and `null` digests for volumes only, staging by record, stale artifacts removed; ADR 0008 amended; P59, P73, P99 |
| B2 | `c_count`, `plane_ids` and `plane_count` still came from rows | VC2: `shape`, `c_count`, `plane_count` physical, `statistics_rows`, `plane_ids` statistics only; P74 |
| B3 | `read_mask` with `z = None` refuses a multi-plane mask; no whole-volume mask read existed | VC9 (VZ28): `read_mask_volume`; the false sentence corrected; P82 |
| B4 | `read_objects` did not check `(t, z)` against `selection.planes` | VC8; P81 |
| B5 | Required fields did not prove that counts and rows describe one acquisition | VC3: the invariant table, writer and reader; P88-P90 |
| B6 | The calibration codec is shared with conversion record v4 and the projection record | VC4: separate codecs, v4 unchanged; P66, P97 |
| B7 | The guard ran before applying, not before computing | VC6: before fitting, loading, applying, QC and reuse; P94 |
| I1 | Direct reads carried no provenance obligation | VC10 |
| I2 | `none` and `planes` are one boolean to the resolver | VC10; P95, P96 |
| I3 | No QC accessor | VC6: `image_qc(fovs)`; P64 (g), P90 |
| I4 | `RunInputs.records` was public | VC6: internal; choice 18 |
| I5 | Fit population with AR12 subsets and time points | VC7: the order, `statistics_not_computed`, empty groups refused; P92, P93 |
| I6 | No source/value/unit matrix | VC4; P86, P87 |
| I7 | Anisotropy versus `requires_calibration` | VC10; P85 |
| I8 | Homogeneity comparison not an algorithm | VC11; choice 20 |
| I9 | `checks` checked for shape only | VC5; P91 |
| I10 | Mask-scan counts not dimension-qualified | VC12 |
| I11 | BM10 and F13 still said version 4 | VC16; ADR 0005 amendment in the normative text |
| I12 | A published manifest version could be extended | VC15 |
| I13 | `z_indices` types and the refusal record | VC13; P79, P80 |
| I14 | OME-Zarr resolution level | VC14; P77 |
| M1 | `checks` is a list | P68 |
| M2 | P59 needed X/Y calibrated | P59 |
| M3 | P60 (f) setup | P60 (f) |
| M4 | Objects absent from a read plane | P65 (e) |
| M5 | "Older run folders refused" versus "projected run stays" | Projection-record bullet |
| M6 | Roadmap §6 and §9 | Normative text: roadmap §6 and the §9 sentence on 3-D masks |
| M7 | Old ADR 0009 SHAs as current references | Status: current references to `793ccae`, older SHAs as history |
| M8 | Conformance-plan v6 row | Normative text: the v6 row |
