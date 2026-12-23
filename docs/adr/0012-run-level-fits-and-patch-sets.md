# ADR 0012: run-level fits and patch sets belong to the bricks that own their data

- **Status:** **Accepted** by the owner on 30 November 2026 ("accept both ADRs and merge"), proposed the same day. It
  encodes the owner's decision D2 of that day ([below](#owner-decisions-of-30-november-2026)); the owner's
  [answers](#owner-answers-of-30-november-2026) to its six questions added FP9 (the border rule). Not implemented: the brick
  PRs follow ([order](#order-of-the-prs-one-wave-d3)). Still to be given by the owner: where the 27-FOV dataset lives (answer 5).
  Amended on 1 December 2026 by owner decisions 1, 6 and 7 ([#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858)): the fit memo key gains `scope_digest`
  ([ADR 0002](0002-shared-request-resolver.md) AR12), `fit_scaling` reads histogram schema 6 only
  ([ADR 0008](0008-plane-histograms-v6.md) PQ7), and CellPatcher writes the patch catalogue (FP4;
  [ADR 0004](0004-execution-windows.md) open point 1).
  Amended the same day by owner decisions 9, 11 and 12 ([#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301871279)): the wave opens with a normalization release that
  implements histogram schema 6, so fits are version 6 only within this wave; CellPatcher writes the patch catalogue into its export folder, with `window_histograms.csv` beside it.
  Amended on 2 December 2026 by the owner decision of that day ([ADR 0007 A7](0007-run-folder-entry.md#a7-morphofeature)): one
  border rule per run through MorphoFeature (FP9).
  Amended on 19 December 2026 by an owner decision ([release order](#amendment-19-december-2026-owner-morphocoverage-releases-before-fiberfeatures)):
  MorphoCoverage is released before fiberfeatures, not last.
  *Amended 21 Dec 2026, owner answers of 21 Dec midday ([release mechanics](#amendment-21-december-2026-owner-release-mechanics)):*
  pins name tags directly, each brick is tagged when its re-pin passes the local gate, one package ledger,
  Stable 2 defined by it, no W0-W5 names, and MorphoFeature waits for fiberfeatures only if it pins it.
  *Stale status line (owner answers of 21 Dec afternoon):* "Not implemented" above is out of date: the brick
  PRs of the wave are merged on the bricks' `main` branches. Answer 5 is given: the 27-FOV dataset is the testkit's
  `formin_subset27/` (run by `gate.py e2e`).
- **Amends:** [ADR 0004](0004-execution-windows.md) EW7 (the `run` scope's fits belong to the bricks that own their
  data, FP2, FP3, FP5); nothing else normative of experiment-v1 or ADRs 0001–0006 or 0008; it adds one item to ADR 0011's migration
  row 2 (CellPatcher's `exclude_border` → `keep_border_objects`, FP9). It is the companion of the
  [revision of ADR 0007 of 30 November 2026](0007-run-folder-entry.md#revision-of-30-november-2026), which gives
  MorphoObjects and MorphoEmbed their own entry (D1): MorphoEmbed alone needs exactly the fits this ADR moves. It adds one
  row to the [conformance plan](../conformance-plan.md) §4 ("Run-level fits and patch sets"). No fixture, golden or
  validator changes (`python -I tools/audit/refval.py fixtures .` unchanged).
- **Base:** MorphoBricks-Spec `main` `ce7c0c7`. Does not touch ADR 0009 or ADR 0010 (draft PRs, under separate review).

## Evidence: commits read

Evidence is `path:line` at these commits (read on 30 November 2026). `PP` is morphobricks-preprocessing, `MF` MorphoFeature,
`CP` CellPatcher, `NO` morphobricks-normalization, `ME` MorphoEmbed.

| Repository | Commit | What it is |
|---|---|---|
| morphobricks-preprocessing | `614d52eba4b6f992c024af03000a5b931fd89eed` | `main`, 7 commits after `v0.9.1` |
| morphobricks-normalization | `a58ced4925d8c5fdfd66f72259ab61af88458d56` | `main` = tag `v0.9.0` |
| CellPatcher | `eed15cdfa18be91a30327b28ddb3b7389494ed88` | `main`, 2 commits after `v0.9.1` |
| MorphoFeature | `863f62e2c8af146afb181f51b883b7f9e40cd172` | `main` (0.7.0) |
| MorphoEmbed | `a996560ce2b3dd3f11bf35042588c8f2254cc3b9` | `main` (0.7.1) |
| MorphoObjects | `b6dfd0bcae540c4b3f67b99478ffa15cc42a102e` | `main` (0.7.1) |

Dependency order at these commits: normalization ← preprocessing (pins NO `v0.9.0`, PP `pyproject.toml:36`) ← CellPatcher
(pins PP `v0.9.1`, CP `setup.py:27-28`) ← MorphoObjects, MorphoEmbed and MorphoFeature (each pins PP `v0.9.1` and CP `v0.9.1`
as core dependencies: MorphoObjects `pyproject.toml:20-22`, ME `pyproject.toml:24-26`, MF `pyproject.toml:29-31`). So
every piece below moves **down** the dependency graph, to a brick its callers already depend on; no new dependency edge.

## Context

### What is computed more than once today

| Piece | Computed in | Evidence |
|---|---|---|
| **Biological-repeat groups** of a run (`(condition, biological_repeat)` folder pair → repeat group, from the published description's `Fov.repeat_group`) | CellPatcher, with its refusals `missing_repeat_group` and `repeat_group_conflict` | CP `src/cellpatcher/normalization.py:129-177` |
| | MorphoFeature, which calls CellPatcher's function and **rewords** its refusals, then merges the groups of several runs | MF `src/morphofeature/repeat_groups.py:66-100` (`RepeatGroups.from_run`), `148-157` (`_reworded`), `160-213` (`fov_repeat_groups`) |
| | preprocessing, as the writer of the pairing: `DesignTable.repeat_groups()`, used by its own run step before the description is published | PP `src/morphobricks_preprocessing/design.py:181-187`; `run/steps.py:121` |
| **Run-level scaling fit** (read the run's plane histograms, group them by scope, fit each group with normalization) | CellPatcher: `Normalizer` groups the table's rows with normalization's `scope_groups` and fits each group with normalization's `fit`; `group_parameters` shows them before a run; `fit_settings` converts its configuration | CP `normalization.py:207-218` (`fit_settings`), `260-292` (`group_parameters`), `324-357` (`for_config`), `514-538` (`_ensure_index`, `_group_key`, `_group_parameters`) |
| | MorphoFeature: the same grouping (`scope_groups`) but its own pooling loop (`PooledHistogram` and one normalization method function per channel), its own binning checks of the saved table, and its own image route | MF `src/morphofeature/scaling.py:117-323`; `histogram_fit.py:1-233` (all of it) |
| **Run-level crop extent** (largest interior bounding-box side per object set over the run) | MorphoFeature, on CellPatcher's `object_sides` | MF `src/morphofeature/object_extent.py:1-102`; CP `src/cellpatcher/object_geometry.py:135-152` |
| **Border rule** (which objects touch the image border, and removing them) | CellPatcher's `border_labels`, and a second, inline edge test in its cell scan | CP `object_geometry.py:122-132`; `strategies/cell.py:162-163` |
| | MorphoFeature applies it with `keep_border_objects` (default `false`) at assembly, on CellPatcher's `border_labels` | MF `src/morphofeature/assembly.py:159-172`; `run_config.py:143`; `patch_calls.py:58-71` |
| **Patch-set cutting** (named patch sets: grid, random, cell, whole FOV; descriptors only, no pixels) | MorphoFeature, configuring CellPatcher and checking every region it returns | MF `src/morphofeature/patch_sets.py:1-577`; the fitted side of a `cell` set, MF `patch_workflow.py:275-285` |

The preprocessing function of the same name at PP `src/morphobricks_preprocessing/repeat_tags.py:94-106` is **not** a
pairing: it groups the units to tag channels by biological repeat and channel count. It is not a duplicate and stays
(see [modelling choice 6](#modelling-choices-for-the-owners-review)).

MorphoFeature's own rules already say these pieces are not its own: "Keep reader, normalization and patch algorithms
**outside** this tree" (MF `AGENTS.md:201`), and its patch-set module says "MorphoFeature never computes geometry" (MF
`patch_sets.py:4`). normalization's first rule says it stays a pure library: "No widgets, notebooks, command line or
folder walking" (NO `AGENTS.md:132-134`).

### Why it blocks D1

MorphoEmbed's defaults need both fits: the normalization scope `biological_repeat` (ME `defaults.toml:29-30`;
`morphofeature_provider.json:5729-5745`) and the crop mode `run_scale` (ME `defaults.toml:34-35`;
`morphofeature_provider.json:5827-5840`). Its manifest declares both as fitted by MorphoFeature: `scaling` by
`repeat_scaling`, configured by `normalization`, and `crop_extent` by `max_object_extent`
(`morphofeature_provider.json:5846-5858`); its crop module says the extent is "fitted by MorphoFeature over every FOV of the
run" (ME `src/morphoembed/provider_crop_scale.py:5-7`). A standalone MorphoEmbed run with its own defaults is therefore
impossible today without copying MorphoFeature's code, which would make a fourth copy. MorphoObjects declares no fitted
parameter (no `fitted_parameters` in its `morphofeature_provider.json`) and needs none of this.

## Owner decisions of 30 November 2026

Accepted inputs, not reopened here (D1 and D3 are encoded in the [ADR 0007 revision](0007-run-folder-entry.md#revision-of-30-november-2026)):

- **D1.** Every analysis brick runs on its own on a validated run folder (Python function and CLI), and also through
  MorphoFeature.
- **D2.** Run-level fits and patching move out of MorphoFeature into the bricks that own the data:
  - the run-level normalization (scaling) fit goes to **preprocessing**, which calls normalization's `fit` for the
    arithmetic; **normalization stays a pure library**;
  - biological-repeat groups come from **one source, `RunInputs`**; CellPatcher's own run-level fit (`fit_settings`,
    `group_parameters`) is a duplicate to replace;
  - patch-set cutting from a run folder and the run-level crop extent go to **CellPatcher**;
  - MorphoFeature keeps orchestration: freezing one fitted value into every request and recording it (its D43 rule), the
    brick cache, workers, windowed execution, and parsing its run file's `patch_sets:`;
  - outputs stay byte-identical, or identical within a stated tolerance where thread counts differ.
- **D3.** One release wave: ADR 0011 settings, the ADR 0007 entries and these moves ship together; preprocessing's next
  release (**v0.10.0**) carries the new shared pieces, and the other bricks re-pin to it.

## Decisions

| # | Decision | Rejected alternative | Evidence |
|---|---|---|---|
| FP1 | **One source of repeat groups: `RunInputs.repeat_groups()`** in preprocessing, built from the published description's `Fov.repeat_group`, with the two refusals built by preprocessing (`missing_repeat_group`, `repeat_group_conflict`, codes unchanged). CellPatcher's function and MorphoFeature's `from_run` are removed; MorphoFeature keeps only what is not one run (groups given for FOVs in memory; merging several runs) | Keeping CellPatcher's as "the one implementation" (MF `repeat_groups.py:15-16` calls it that): the run's own pairing belongs to the run's reader, and MorphoFeature then rewords it (`_reworded`), against ADR 0005's propagation rule | CP `normalization.py:129-177`; MF `repeat_groups.py:66-100, 148-157`; PP `run_inputs.py:178` (`Fov.repeat_group`) |
| FP2 | **One run-level scaling fit: `morphobricks_preprocessing.fit_scaling`**, on an opened run, with normalization's `NormalizationSettings`, grouping with normalization's `scope_groups` and fitting each group with normalization's `fit`, from the run's saved plane histograms by default or, when asked, from the images. It returns a `ScalingFit` with its record ([functions](#new-public-functions)) | The fit in normalization (it would read a run folder: against its rule 1, NO `AGENTS.md:132`); the fit staying in MorphoFeature (a standalone MorphoEmbed would copy it) | MF `scaling.py:117-323`, `histogram_fit.py`; CP `normalization.py:514-538` |
| FP3 | **The crop extent in CellPatcher**, as `max_object_extent` (over planes given by the caller) and `fit_max_object_extent` (over a run folder), on its own `object_sides`, the record's keys unchanged | Keeping it in MorphoFeature on CellPatcher's geometry (MorphoEmbed alone could not fit it) | MF `object_extent.py:31-102`; CP `object_geometry.py:135-152` |
| FP4 | **Patch sets in CellPatcher**: the set (`PatchSet`), its descriptors (`PatchDescriptor`), the per-plane cut (`cut_patch_set`, `cut_sets`), the fitted side of a `cell` set (`fit_patch_side`) and a run-folder cut (`cut_run_patch_sets`). MorphoFeature keeps the parsing of its run file's `patch_sets:` (the keys, the set names and their refusals), which builds CellPatcher's `PatchSet`, and the request-level use checks. *Amended 1 December 2026 (owner decision 7, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858)): CellPatcher writes the patch catalogue ([ADR 0004](0004-execution-windows.md) EW3) into its export folder, with `window_histograms.csv` beside it (owner decision 12, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301871279); clarified the same day, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7302883526)), and MorphoFeature reads it; this closes ADR 0004 open point 1* | Keeping the cut in MorphoFeature (a provider brick alone could not cut a patch set; MorphoFeature computes geometry against its own rule, MF `AGENTS.md:201`) | MF `patch_sets.py:90-577`, `patch_workflow.py:275-285`, `run_config.py:253` |
| FP5 | **MorphoFeature keeps orchestration:** which parameters a provider declares as fitted, configuring a fit from a request parameter (D67), freezing **one** value into every request of a provider and recording it (`supplied` kept as given, D43; some requests only refused), the fit memo across trials (D73), the brick cache, workers, windowed execution, the run file. It calls FP1-FP4 for the computation | Moving the freezing and the record too (they are MorphoFeature's run semantics, and a brick alone freezes into its one request set without them) | MF `fits.py:1-15, 193-330` |
| FP6 | **A brick alone uses the same functions.** MorphoEmbed's entry (ADR 0007 revision) calls `fit_scaling` when its normalization scope is `biological_repeat` or `fov`, and `fit_max_object_extent` when its crop mode is `run_scale`, freezes the values into its own requests and records each fit's `record()` under the same keys as MorphoFeature; a value given in its settings file is kept and recorded `supplied` | A MorphoEmbed-specific fit (a fourth copy) | ME `defaults.toml:29-37`; `morphofeature_provider.json:5846-5858` |
| FP7 | **One refusal family for fits, `FIT_*`, built by preprocessing** (CellPatcher imports the constructors it raises), passed on with the same code and the same `str()` by every caller (ADR 0005 propagation rule): MorphoFeature names the provider in the refusal's `subjects`, no longer as a prefix of the message | Each brick's own wording (MorphoFeature prefixes the provider ID today, MF `fits.py:323-324`, and rewords CellPatcher's repeat-group refusals, `repeat_groups.py:148-157`) | [refusals](#refusals) |
| FP9 | **One border rule, in preprocessing** (owner decision of 30 November 2026, ADR 0007 Q12): `border_labels` (with its label check `_checked_mask`) moves from CellPatcher to preprocessing; every brick that removes border objects (CellPatcher's cell scan, MorphoFeature's assembly, MorphoObjects' and MorphoEmbed's own entries) calls it, under the one setting `keep_border_objects`, default `false`, a Spec default ([ADR 0007](0007-run-folder-entry.md#spec-defaults-closed-list)). CellPatcher's `object_boxes` and `object_sides` keep computing boxes, on preprocessing's test. *Amended 2 December 2026 (owner decision of 2 December 2026, [ADR 0007 A7](0007-run-folder-entry.md#a7-morphofeature)): one border rule per run through MorphoFeature: a brick's `common.keep_border_objects` is accepted when it equals MorphoFeature's run-level `keep_border_objects`, is not passed to the provider, and is refused when it differs* | Each brick its own edge test (CellPatcher has two today); the rule left in CellPatcher (preprocessing is the lowest brick every caller has; the owner chose preprocessing) | CP `object_geometry.py:73-82, 122-132`; `strategies/cell.py:162-163`; MF `assembly.py:159-172` |
| FP8 | **Byte identity is the acceptance gate of every move** ([acceptance tests](#acceptance-tests-byte-identity)): each brick PR that removes a copy shows its outputs byte-identical to the pinned "before" commits, or identical within the stated tolerance where only a thread count differs | Accepting "numerically close" for the fits (they are single-threaded float64 arithmetic on the same histograms: there is no reason for any difference) | MF `AGENTS.md:425-429` (predeclared tolerances only where exact equality is not possible) |

## What moves where

| From | What | To | Kept in the source |
|---|---|---|---|
| CellPatcher `normalization.py:129-177` | `repeat_groups(statistics)` and its two refusals | preprocessing `RunInputs.repeat_groups()` | nothing; callers (`normalization.py:350`, `file_runs.py:373, 381`) call `inputs.repeat_groups()` |
| MorphoFeature `repeat_groups.py:66-100, 148-157` | `RepeatGroups.from_run`, `_reworded` | preprocessing `RunInputs.repeat_groups()` | `RepeatGroups` (given groups for FOVs in memory, `memo_key`, `record`, `require`), `fov_repeat_groups` and `_merged` for FOVs of several runs |
| MorphoFeature `histogram_fit.py:1-233` | the saved-table route: `PlaneHistograms` (reading, binning checks), `_planes_of`, `fit_scaling_from_histograms`, `fit_scaling_from_verified_histograms` | preprocessing `fit_scaling(source="plane_histograms")` | nothing (the file goes) |
| MorphoFeature `scaling.py:117-323` | `fit_repeat_scaling` (image route), `fit_planes`, `_fov_path`, `_repeat_group_paths`, `fit_groups` | preprocessing `fit_scaling` and `ScalingFit.by_repeat_name` / `by_fov` | `repeat_scaling_settings` (`52-103`) and `_ordered_pair` (`106-114`): a request's `normalization` parameter → `NormalizationSettings` (D67) |
| CellPatcher `normalization.py:207-218, 260-292, 514-538` | `fit_settings`, `group_parameters`, `Normalizer._ensure_index`, `_group_key`, `_group_parameters` | preprocessing `fit_scaling`; normalization `NormalizationSettings.from_dict` (NO `settings.py:244`) | `Normalizer` keeps applying parameters to patches; `group_parameters` becomes a view of `ScalingFit.groups` for the notebook (CP `notebook_session.py:264-293`) |
| MorphoFeature `object_extent.py:1-102` | `fit_max_object_extent`, `_sides` | CellPatcher `max_object_extent`, `fit_max_object_extent` | nothing (the file goes) |
| MorphoFeature `patch_sets.py:90-198, 299-541` (less `check_uses`) and `544-577` | `PlaneRefusal`, `EmptyRegion`, `PatchSet`, `PatchDescriptor`, `_mask_fraction`, `_config`, `_descriptor`, `_check_plane`, `object_mask_refusal`, `_empty`, `cut_patch_set`, `cut_sets` | CellPatcher (same names, public) | `_positive`, `_check_set_name`, `_check_mask_fields`, `read_patch_set`, `read_patch_sets`, `check_uses`, `_fraction_mask` (the run-file keys, set names and request uses), and a plane adapter (FOV input → `PatchPlane`) |
| CellPatcher `object_geometry.py:73-82, 122-132`; `strategies/cell.py:162-163` | `_checked_mask`, `border_labels`; the inline edge test of the cell scan | preprocessing `border_labels` | `object_boxes`, `object_sides` (calling preprocessing's label check); CellPatcher's `cell.exclude_border` setting is read as `keep_border_objects` (inverted) during the ADR 0011 migration |
| MorphoFeature `patch_workflow.py:275-285` | the `side: fitted` loop of a `cell` set | CellPatcher `fit_patch_side` | the call |

normalization changes nothing: `fit` (NO `fitting.py:88`), `scope_groups` (`scopes.py:90`), `group_key`, `group_name`
(`scopes.py:38, 85`) and `NormalizationSettings.from_dict` (`settings.py:244`) are what the moved code calls.

## New public functions

No function name carries a brick name (ADR 0011, "Names carry no brick name"); the package is the namespace.

### preprocessing (v0.10.0)

```python
RunInputs.repeat_groups() -> RepeatGroups
# RepeatGroups(groups: Mapping[tuple[str, str], str], repeats_digest: str)
#   .record() -> {"source": "experiment_description", "repeats_digest": ..., "groups": {"cond/rep": group, ...}}

border_labels(labels: ArrayLike, name: str = "the mask") -> frozenset[int]   # moved from CellPatcher (FP9)

fit_scaling(
    inputs: RunInputs,                 # an opened, validated run (RunInputs.open)
    settings: NormalizationSettings,   # normalization's; scope "biological_repeat" or "fov"
    channels: Sequence[str],           # canonical channel IDs
    *,
    fovs: Sequence[FovKey] | None = None,      # the request's resolved fov_scope (ADR 0002 AR12); None: every FOV
    source: str = "plane_histograms",          # or "images": recompute each plane's histogram through read_plane
) -> ScalingFit
```

- **Inputs read.** `source="plane_histograms"`: the run's histogram table through `RunInputs.histograms()` (schema 6
  Parquet only, within this wave, whose normalization release implements version 6; a schema 5 table is refused with a
  message to recompute it, ADR 0008 PQ7; *amended 1 December 2026, owner decision 6, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858), and owner decisions 9
  and 11, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301871279)*), checked by `RunInputs.open`; each image's recorded fingerprint is
  checked again, and the content once when the run verified content (MF `histogram_fit.py:16-17`, `fits.py:183-190`).
  Every histogram a fit uses must have the binning the image route computes (MF `histogram_fit.py:9-14`), checked when the
  fit reads it, never when the table is opened. `source="images"`: each plane read once through `RunInputs.read_plane`
  and histogrammed with normalization's histogram code, the same as the run itself. Groups: `inputs.repeat_groups()` for
  the `biological_repeat` scope; the FOV's four key fields for `fov`.
- **Arithmetic.** normalization's `scope_groups(records, settings, repeat_groups)` then `fit(group_records, settings)` per
  group, exactly CellPatcher's route (CP `normalization.py:514-538`). Nothing else computes a value.
- **Output.** `ScalingFit` (frozen):
  - `settings` (`NormalizationSettings`), `channels`, `source`, `fovs` (the FOV keys fitted);
  - `groups: Mapping[str, GroupFit]`, keyed by normalization's `group_name`, each with the normalization `Parameters`
    (channels by ID), `n_fovs`, `n_planes` and its member FOV keys;
  - `record() -> dict`: `fit` (`"repeat_scaling"`), `settings` (`NormalizationSettings.to_dict()`), `inputs` (the
    channels), `n_fovs`, `n_planes`, `histogram_source`, `plane_histograms` (file and `content_sha256`, schema
    version) when read from the table, `repeat_groups` (`RepeatGroups.record()`) for the biological-repeat scope, and the
    `scope_digest` of `fovs` (ADR 0002 AR12). The keys are MorphoFeature's record keys today (MF `fits.py:219-235`), so
    MorphoFeature's run manifest does not change;
  - `by_repeat_name(clip) -> dict` and `by_fov(clip) -> dict`: the plain-data `scaling` parameter that providers read
    today (MF `scaling.py:220-235, 312-322`: per repeat name or FOV path, per channel `method`, `offset`, `scale`, `clip`,
    `n_fovs`, `n_planes`). `clip` is the request's, applied by the provider after `apply` (normalization never clips, its
    N19).
- **Refusals:** [below](#refusals).

### CellPatcher (next release, re-pinned to preprocessing v0.10.0)

```python
max_object_extent(
    planes: Iterable[tuple[str, ArrayLike]],     # (plane text, object mask), read one at a time by the caller
    object_set: str,
    *, refusal: Callable[[ArrayLike], str | None] | None = None,
) -> CropExtent
fit_max_object_extent(
    inputs: RunInputs, object_sets: Sequence[str],
    *, fovs: Sequence[FovKey] | None = None, binary_mask_policy: str | None = None,
) -> dict[str, CropExtent]                       # masks read through RunInputs.read_objects
# CropExtent.record() -> {"extent", "plane", "label_id", "n_objects", "n_planes"[, "skipped"]}   (MF object_extent.py:94-101)

PatchSet, PatchDescriptor, PatchPlane, PlaneRefusal, EmptyRegion          # MF patch_sets.py:90-198
cut_patch_set(patch_set, plane: PatchPlane, *, fraction_masks=(), side=None) -> dict[str, tuple[PatchDescriptor, ...]]
cut_sets(sets, plane, fractions, sides) -> tuple[dict, dict[str, str], list[str]]
object_mask_refusal(mask) -> str | None
fit_patch_side(planes: Iterable[PatchPlane], patch_set: PatchSet) -> tuple[int, dict[str, str]]   # side, planes skipped
cut_run_patch_sets(inputs: RunInputs, sets: Sequence[PatchSet], *, fovs=None) -> Iterator[PlaneCut]
```

- `PatchPlane` is what a cut reads of one plane: the FOV key fields, `t`, `z`, the Y/X shape and the masks it names
  (arrays or CellPatcher's `WindowedMask`, never read whole: MF `patch_sets.py:446-453`). MorphoFeature builds it from
  its FOV input; `cut_run_patch_sets` builds it from `RunInputs`.
- The behaviour is MorphoFeature's today, unchanged: the modes, the layer-0 plane refusals (`mask_missing`,
  `side_exceeds_fov`, `sampling_exhausted`, `label_out_of_range`), an empty sampling region passed on as `empty_region`
  (Spec ADR 0005 BM8), `min_mask_fraction` forwarded only when set (MF `patch_sets.py:42-46`), every returned region checked
  against the plane (`_check_plane`), `patch_id` never parsed.
- `cellpatcher_version` and `check_cellpatcher` (MF `patch_sets.py:228-236, 299-303`) go: inside CellPatcher there is
  nothing to check.

### MorphoFeature (kept, changed)

- `fits.FITS` (MF `fits.py:129-135`) maps `repeat_scaling` to `fit_scaling` and `max_object_extent` to CellPatcher's
  `max_object_extent`; `FitContext` keeps choosing the source (`fit_from_histograms`) and the given groups of FOVs in
  memory; the record is unchanged. *The memo key (MF `fits.py:236-245`) gains `scope_digest` ([ADR 0002](0002-shared-request-resolver.md)
  AR12; amended 1 December 2026, owner decision 1, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858)): existing cache entries become misses.*
- `run_config.py:253` parses `patch_sets:` into CellPatcher's `PatchSet`.

## Refusals

Each code has one constructor in preprocessing, returning a `FitError` (a `ValueError` with `code`, `message`, `fix` and
`subjects`); CellPatcher imports the one it raises. Messages are as proposed, fixed by the acceptance; each ends with what to do.

| Code | When | Raised by | Today |
|---|---|---|---|
| `missing_repeat_group` | a FOV the fit uses has no repeat group in the published description | `RunInputs.repeat_groups()` | CP `normalization.py:150-161`; MF `repeat_groups.py:150-155` (reworded) |
| `repeat_group_conflict` | the images of one condition and repeat folder have two repeat groups | `RunInputs.repeat_groups()` | CP `normalization.py:162-176` |
| `FIT_HISTOGRAM_BINNING` | a plane histogram the fit uses has another binning than the image route computes (bin count, or a range other than min-max unless exact) | `fit_scaling` | MF `histogram_fit.py:9-14, 86-102` (no code) |
| `FIT_HISTOGRAM_MISSING` | a FOV plane has no entry, or no histogram for a fitted channel, or its source order disagrees with the resolver's C index | `fit_scaling` | MF `histogram_fit.py:17-23` (no code) |
| `FIT_GROUP_UNDEFINED` | a group with no finite pixels, or zero spread for the method (normalization contract §7) | `fit_scaling` | CP `normalization.py:525-538` (a problem string), MF (normalization's error, wrapped) |
| `A_SCOPE_INCOMPLETE` | a channel only some planes of a group have, unless `partial_channels="planes_with_channel"` | normalization's `ChannelScopeIncompleteError`, passed on | CP `normalization.py:532-535` |
| `FIT_REPEAT_NAME_AMBIGUOUS` | `by_repeat_name` on groups that put two repeat folders of one name in different groups (providers look scaling up by repeat name) | `ScalingFit.by_repeat_name` | MF `scaling.py:224-234` (no code) |
| `FIT_NO_OBJECT` | an object set with no interior object in the planes fitted (the extent is undefined) | CellPatcher `max_object_extent` | MF `object_extent.py:88-93` (no code) |
| `label_out_of_range` | an object mask CellPatcher cannot store (int32) | CellPatcher's `LabelRangeError`, unchanged | CP `errors.py:48`; MF `patch_sets.py:532-533` |

The plane-level refusals of a patch cut stay layer-0 reasons recorded per plane, not errors of the run (MF
`patch_sets.py:483-489`). A missing provider option or an unsupported scope (`plane`, `patch`: computed by the provider, no
fit) is the caller's: MorphoFeature records it `not_needed` (MF `fits.py:203-204`) and never calls the fit.

## Per-brick removal list

Line counts are of the functions and classes named (from the module's syntax tree at the commits above), not of the
module docstrings and imports, which shrink with them.

| Repository | Removed | Lines | Tests that move with them |
|---|---|---|---|
| MorphoFeature | `histogram_fit.py` (whole file) | 233 | `tests/test_histogram_fit.py` (395) → preprocessing |
| | `scaling.py`: `fit_repeat_scaling` 117-189, `fit_planes` 192-235, `_fov_path` 238-240, `_repeat_group_paths` 243-285, `fit_groups` 288-323 | 199 of 323 | the fit cases of `tests/test_scaling.py` (225) → preprocessing |
| | `repeat_groups.py`: `RepeatGroups.from_run` 66-100, `_reworded` 148-157 | 45 of 244 | the run cases of `tests/test_repeat_groups.py` (378) → preprocessing |
| | `object_extent.py` (whole file) | 102 | `tests/test_object_extent.py` (104) → CellPatcher |
| | `patch_sets.py`: moved 90-198, 306-313, 316-352, 355-372, 375-398, 401-417, 420-425, 456-541, 544-577; removed 228-236, 299-303 | 348 of 577 | `tests/test_patch_set_construction.py` (122) and the cut cases of `tests/test_patch_workflow.py` (538) → CellPatcher |
| | `patch_workflow.py:275-285` (fitted side) | 11 | `tests/test_fitted_side.py` (53) → CellPatcher |
| | **MorphoFeature total** | **938** | |
| CellPatcher | `normalization.py`: `repeat_groups` 129-177, `fit_settings` 207-218, `Normalizer._ensure_index` / `_group_key` / `_group_parameters` 514-538, and `group_parameters` 260-292 reduced to a view of `ScalingFit` | about 115 | the repeat-group and group-parameter cases of `tests/test_normalization.py` → preprocessing |
| | `object_geometry.py`: `_checked_mask` 73-82, `border_labels` 122-132 (moved); `strategies/cell.py:162-163` (inline edge test, replaced by a call) | about 23 | the border cases of its geometry tests → preprocessing |
| preprocessing | nothing; `design.py:181` stays the writer of the pairing; `repeat_tags.py:94` is not a pairing | 0 | |
| normalization | nothing | 0 | |
| MorphoEmbed | nothing removed; `provider_crop_scale.py:5-7` and its manifest's `fitted_parameters` text say "fitted by the run's entry (MorphoFeature or MorphoEmbed alone)" | 0 | |

## Acceptance tests (byte identity)

"Before" is the commits above (MorphoFeature `863f62e` on preprocessing `v0.9.1`, CellPatcher `v0.9.1`, normalization
`v0.8.0`, as MorphoFeature pins them). Each "before" output is written once at those commits and kept as a list of SHA-256
per file (or, for in-memory values, the canonical JSON: sorted keys, UTF-8, `repr` floats) in the test data of the brick
whose PR removes the copy. "Byte-identical" excludes only the fields that name code (versions, `RECORD` digests, commits),
timestamps and absolute paths.

| # | Piece | Where the test lives | Assertion |
|---|---|---|---|
| T1 | Repeat groups | preprocessing; CellPatcher; MorphoFeature | On runs from Spec fixtures `v01`, `v03` (differently named folders in one repeat), `v30` (one name, two repeats) and the 27-FOV run: `RunInputs.repeat_groups().groups` equals CellPatcher's `repeat_groups(statistics)` and MorphoFeature's `RepeatGroups.from_run(...).groups` before; `record()` equals MorphoFeature's `record()` byte for byte; a FOV without a group and a folder in two groups give `missing_repeat_group` and `repeat_group_conflict` with the paths of before |
| T2 | Scaling, from the table | preprocessing; MorphoFeature; CellPatcher | For each method (`percentile`, `minmax`, `zscore`, `robust_zscore`) and scope (`biological_repeat`, `fov`; CellPatcher also `per_time_point`): MorphoFeature's frozen `scaling` value and its fit record are byte-identical (canonical JSON) to before; CellPatcher's `group_parameters` rows and every normalization column of `patches.csv` are byte-identical to before |
| T3 | Scaling, from the images | preprocessing; MorphoFeature | `source="images"` gives the T2 values byte for byte, and equals MorphoFeature's `fit_from_histograms: false` before |
| T4 | Crop extent | CellPatcher; MorphoFeature | On masks with interior objects, objects touching the border, a plane refused by `object_mask_refusal` and an object set without interior object: `CropExtent.record()` equals MorphoFeature's `fit_max_object_extent` before, key for key, `skipped` included; the last case gives `FIT_NO_OBJECT` |
| T5 | Patch sets | CellPatcher; MorphoFeature | Every `PatchDescriptor.plain()` and CellPatcher's patch catalogue file, which MorphoFeature reads (owner decision 7 of 1 December 2026), byte-identical to before for: `grid` with and without `include_partial`; `random` with `seed_scope` `position` and `plane`, a sampling mask, `min_mask_fraction` unset, `0` and `0.5`, an empty sampling region (`empty_region`), an exhausted sampling (`sampling_exhausted`); `cell` with a numeric and a `fitted` side; `whole_fov` with `squares` |
| T6 | End to end, through MorphoFeature | MorphoFeature (release gate) | The **27-FOV end-to-end run** (one run file with every installed provider and patch sets): every file under the output's `features/`, `objects/`, `patches/` and `coverage/` byte-identical to before, and `run_manifest.json` equal outside the excluded fields; MorphoFeature's `tests/test_cross_brick_e2e.py` passes unchanged |
| T8 | Border rule | preprocessing; CellPatcher; MorphoFeature | `border_labels` equals CellPatcher's before on masks with objects on each edge and corner, an empty mask and a label above int32 (its refusal unchanged); CellPatcher's cell patches with `exclude_border` true and false, and MorphoFeature's tables and `objects_not_measured` with `keep_border_objects` false and true, byte-identical to before |
| T7 | MorphoEmbed alone vs through MorphoFeature | MorphoEmbed | On the 27-FOV run and on `v01` with the same settings: the fitted `scaling` and `crop_extent` records byte-identical; the embedding table byte-identical at the same thread setting; where only the thread count differs, the same rows, keys, columns and order exactly, and every value within the stated tolerance ([owner answer 4](#owner-answers-of-30-november-2026)) |

T8 and the fits are deterministic; the fits themselves are single-threaded float64 arithmetic in normalization, so T1-T5 admit no tolerance. Only T7 (a
model forward pass) may differ by thread count.

## Order of the PRs (one wave, D3)

1. **Spec:** this PR (ADR 0007 revision and ADR 0012), accepted by the owner.
2. **preprocessing:** one PR with `RunInputs.repeat_groups`, `fit_scaling`, `ScalingFit`, the `FIT_*` constructors (T1-T3
   in its own suite), beside the ADR 0007 J2-0 pieces. Merged, not yet tagged.
3. **CellPatcher:** one PR that pins preprocessing's merged commit, adds `max_object_extent`, `fit_max_object_extent`, the
   patch-set API and `cut_run_patch_sets` (T4, T5 on its own tests and MorphoFeature's moved tests), and replaces its
   repeat groups and group fit with preprocessing's (T1, T2 on `patches.csv`). Its ADR 0007 entry and ADR 0011 settings
   follow in its own PR(s) of the wave.
4. **MorphoFeature:** one PR that pins both, deletes the 938 lines above, passes T1-T6, and drops its `--brick` (never
   built; [ADR 0007 revision](0007-run-folder-entry.md#revision-of-30-november-2026)). Its ADR 0007 entry and ADR 0011
   settings follow in the wave.
5. **MorphoEmbed:** its entry with FP6 (T7). MorphoObjects, MorphoRelate and fiberfeatures entries need none of this ADR
   and can go any time after step 2.
6. **Release, in dependency order:** *first a normalization release that implements histogram schema 6
   ([ADR 0008](0008-plane-histograms-v6.md)), which every brick, preprocessing v0.10.0 included, pins (amended 1 December 2026, owner
   decision 9, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301871279))*; then preprocessing **v0.10.0**, then CellPatcher, then MorphoObjects, MorphoEmbed, MorphoRelate and fiberfeatures, then
   MorphoFeature, then MorphoCoverage *(MorphoCoverage moved: [amendment of 19 December 2026](#amendment-19-december-2026-owner-morphocoverage-releases-before-fiberfeatures))*. Each brick replaces its commit pin by the tag in its release commit
   (in its `pyproject.toml` or `setup.py`). *(Pins superseded on 21 Dec 2026: [release mechanics](#amendment-21-december-2026-owner-release-mechanics).)*

## Modelling choices for the owner's review

1. **`fit_scaling` takes normalization's `NormalizationSettings`,** not a brick's settings section: one type, already
   shared (ADR 0011 scope words `biological_repeat | fov | plane | patch`). CellPatcher's `image` scope is read as `fov`
   (ADR 0011, migration step 1).
2. **One arithmetic route,** normalization's `fit` per group, as CellPatcher does; MorphoFeature's own pooling loop
   (`PooledHistogram` and a method function per channel, MF `scaling.py:312-314`) goes. T2 shows whether both give the same
   bits; a difference stops the wave ([owner answer 1](#owner-answers-of-30-november-2026)).
3. **The parameter format providers read** (`by_repeat_name`, `by_fov`) moves with the fit, so MorphoFeature and
   MorphoEmbed alone produce it with one function.
4. **`FIT_*` constructors in preprocessing,** also for CellPatcher's `FIT_NO_OBJECT`: one family, one place, as ADR 0007
   puts `RUN_FOLDER_*`.
5. **The repeat-group codes keep their lower-case names** (`missing_repeat_group`, `repeat_group_conflict`): shipped and
   matched by code in CellPatcher and MorphoFeature (MF `repeat_groups.py:37-38`).
6. **`repeat_tags.repeat_groups` stays** (PP `repeat_tags.py:94`): it groups units for channel tagging, not repeats for a
   fit. Renaming it (for example `units_by_repeat`) is an optional preprocessing-internal change.
7. **`cut_run_patch_sets` is added** although no brick needs it at step 3, so that a provider brick alone (MorphoEmbed's
   patch requests, MorphoObjects' patch provider) can cut a named patch set from a run folder without MorphoFeature.

## Owner answers of 30 November 2026

| # | Answer |
|---|---|
| 1 | If T2 finds a difference, stop and bring it to the owner before any brick release; no tolerance for a fit |
| 2 | Keep the image route, as `fit_scaling(source="images")` in preprocessing |
| 3 | Keep the fit of FOVs held in memory in MorphoFeature, as a thin call of normalization |
| 4 | T7 tolerance: every float32 value within `1e-5 × max(1, abs(reference))`; rows, keys, columns, order and object counts exact |
| 5 | The 27-FOV run is a release gate (T6, T7), its "before" SHA-256 list committed in MorphoFeature's test data, identified by its `run_manifest.json` SHA-256. **Still needed from the owner: where the dataset lives** |
| 6 | MorphoFeature drops the provider prefix and names the provider in `subjects` (FP7) |
| ADR 0007 Q12 | The border rule: FP9 |

## Open questions for the owner

*Questions 1-6 were answered on 30 November 2026; see [Owner answers](#owner-answers-of-30-november-2026). The questions, with their recommendations and alternatives, are in git history.*

## Amendment (19 December 2026, owner): MorphoCoverage releases before fiberfeatures

*Owner decision of 19 December 2026. It changes step 6 of the [order of the PRs](#order-of-the-prs-one-wave-d3) only.*

- **Reason.** MorphoCoverage v0.4.0 adds a public settings-score module, which fiberfeatures' optimizer redesign calls
  (plan: MorphoFeature `docs/restart/PLAN-2026-12-19-OPTIMIZER.md`, branch `claude/restart-doc`). fiberfeatures cannot pin a
  release that does not exist yet, so MorphoCoverage must be tagged first. The dependency itself is already approved:
  [ADR 0014](0014-single-route.md) S8 (cross-brick reuse; fiberfeatures already depends on MorphoCoverage's
  `feature_discovery`), and fiberfeatures pins MorphoCoverage by commit.
- **New order of step 6.** The normalization release implementing histogram schema 6, then preprocessing **v0.10.0**, then
  CellPatcher, then MorphoObjects, MorphoEmbed and MorphoRelate, then **MorphoCoverage v0.4.0**, then fiberfeatures, then
  MorphoFeature. Each brick still replaces its commit pin by the tag in its release commit, so fiberfeatures pins the
  MorphoCoverage tag. *(Superseded on 21 Dec 2026: pins name tags directly, and MorphoFeature follows fiberfeatures
  only if it pins it; [release mechanics](#amendment-21-december-2026-owner-release-mechanics).)*
- **Does not change.** Which bricks are released and the order of all others among themselves; MorphoFeature still follows
  fiberfeatures; the direction of the dependency (fiberfeatures on MorphoCoverage, never the reverse); S8's rule that the
  owning brick exports the function as public API under its own API-change rules; steps 1-5; FP1-FP9, the acceptance tests
  and the release gates. No fixture, golden or validator changes.

## Amendment (21 December 2026, owner): release mechanics

*Amended 21 Dec 2026, owner answers of 21 Dec midday (decisions review: release order, "pin tags directly",
G2 trailers) and afternoon (R2). It changes how pins and tags move in step 6 of the
[order of the PRs](#order-of-the-prs-one-wave-d3) and in the
[amendment of 19 December 2026](#amendment-19-december-2026-owner-morphocoverage-releases-before-fiberfeatures).*

- **Pins name tags directly.** A brick pins an upstream brick by its tag; there is no commit pin swapped for the
  tag later. A brick re-pins only after the upstream tag exists.
- **Tag each brick when its re-pin passes the local gate** ([ADR 0014](0014-single-route.md) G1 as amended
  21 December 2026), not in one coordinated wave.
- **One package ledger.** The release schedule is one table: brick, tag, pins. **Stable 2** is the set of rows
  at the preprocessing Stable 2 tag. The names W0-W5 are dropped.
- **MorphoFeature waits for fiberfeatures only if it pins fiberfeatures.** This replaces "MorphoFeature still
  follows fiberfeatures" in the amendment of 19 December 2026.
- **Owner-decision trailers** ([ADR 0014](0014-single-route.md) G2) are needed only when a change alters a
  computed result or a refusal (R2).
- **Does not change.** A brick is still tagged after every brick it pins; MorphoCoverage before fiberfeatures,
  since fiberfeatures pins it; FP1-FP9, the acceptance tests and the release gates. No fixture, golden or
  validator changes.
