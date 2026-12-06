# ADR 0015: inspection outputs and generated masks

- **Status:** **Proposed** (4 December 2026), not accepted; **revised 6 December 2026** after the external audit
  (`docs/audits/spec-and-gates-review-2026-12-06.md` §2.4, Spec PR #97). It follows the owner's proposal and audit of
  4 December 2026: bricks save what they transform or generate so that users can inspect it and catch issues, and a
  segmentation used for measurement is saved at full resolution and registered. The owner chose the order: this Spec
  rule first, then fiberfeatures and preprocessing's `tissue-mask` implement it. **Effective, if accepted,** as
  [Migration](#migration) says; nothing changes in v0.10.0.
- **Amends, if accepted:** [ADR 0007](0007-run-folder-entry.md) (what an output holds; the record's `outputs` list; the
  closed list of Spec defaults gains `inspection` only on acceptance; RE7/RE10 only as the owner decides,
  [question 3](#open-questions-for-the-owner)), [ADR 0011](0011-brick-settings.md) (one more `[common]` key in every
  brick), [ADR 0014](0014-single-route.md) S6/G10 (the route comparison includes `inspection/`),
  [ADR 0005](0005-binary-masks.md) BM12 (a registered mask records a `purpose`; the tissue mask is written compressed).
  **BM15 is not amended:** a generated mask is still read only after the user declares it and the mask step checks it.
  No fixture, golden or validator changes (`python -I tools/audit/refval.py fixtures .` unchanged), unless open
  question 1 puts `purpose` in the description.
- **Base:** MorphoBricks-Spec `main` `28db7a0` (first written on `5aad8d3`; the rebase changes no rule this ADR cites).
- **Revision of 6 December 2026.** The audit found that the first text put inspection in the entry rather than in the
  shared orchestration, excluded it from the route comparison, left rendering undefined, named no owner for the
  rendering code, called `inspection` an execution setting although it changes written bytes (RE7), added a default
  ADR 0007's closed list does not hold, let an entry generate and read a mask before declaration (BM15), and let IC1
  check completeness against only the files written. I1–I4 and IC1–IC6 below answer each point; what needs the owner
  is in [Open questions](#open-questions-for-the-owner).

## Context

The audit of 4 December 2026, checked against the bricks' code at their release tags (preprocessing v0.10.0,
normalization v0.10.0, fiberfeatures v0.9.0, MorphoRelate v0.8.0, MorphoEmbed v0.8.0, CellPatcher v0.10.0):

| # | Finding | Evidence (at the tag) |
|---|---|---|
| F1 | **Only preprocessing generates segmentation masks.** `tissue-mask` (BM15) writes a full-resolution `uint8` TIFF per image to `<masks folder>/<mask ID>/…/<position>.tif` with its line of `mask_lineage.jsonl`. An existing output is reused only when it is the same computation (both code identities verified, lines equal but for the content digest and fractions, file digest unchanged); anything else is refused, never overwritten | `he_tissue_mask.py:1-42, 339-347`; `mask_lineage.py:321` |
| F2 | **Rules.** v0.10.0 knows `he_tissue_v1` only (provisional). `he_tissue_v2` exists on `integration/v0.10.1` (`9d052c2`, unreleased), also provisional | `he_tissue_rule.py:97`; `9d052c2:he_tissue_rule.py:130` |
| F3 | **The tissue mask is written uncompressed** (`tifffile.imwrite` with no `compression`), at v0.10.0 and at `9d052c2`. *Correction to the audit, which assumed compression* | `mask_lineage.py:321` |
| F4 | **Cellpose, from the preprocessing notebook,** writes its masks with `compression="zlib"` and records them in `<masks>/<type>/segmentation_record.json` (not `mask_lineage.jsonl`); notebook cell 5 registers them | `segmentation_handoff.py:318-319`; `segmentation_record.py:42, 486-487` |
| F5 | **normalization is a library** (no entry, ADR 0012): the RGB → stain map is computed by fiberfeatures through `stain.to_scalar` and never saved | fiberfeatures `rgb_input.py:1-20, 54-62` |
| F6 | **fiberfeatures' entry** writes `features.csv`, `patches.csv`, `status.csv`, `settings_used.toml` and the record; no fibre map, pixel-category class image or cell zone. `export_fibre_maps` (maps, analysis masks, class images as zlib TIFF, for MorphoRelate) is Python-only and not reachable from the entry or CLI | `entry.py:1-9`; `map_export.py:1-27, 253, 533` |
| F7 | **fiberfeatures' radial zones** (cell periphery and centre) are computed and measured, never saved. *Verified from the feature catalogue and glossary only, not from the zone geometry code* | `glossary.py:323`; `morphofeature_catalogue.py:82-83` |
| F8 | **MorphoRelate's rings** (`nucleus`, `ring`, `expanded_nucleus`) are built per FOV and never saved: MorphoRelate's source has no image writer | `measure_rings.py:1-8` |
| F9 | **MorphoEmbed's crops** come from one CellPatcher call per mask and are delivered lazily to the model; none is written | `provider_crops.py:1-15`; `entry_output.py:1-17` |
| F10 | **CellPatcher's entry writes the patches** (TIFF) and their positions (`positions.csv`, `patches.csv`); what is not saved is a view of the patch grid on its FOV. *Correction to the audit's "patch grids not saved"* | `export.py:184, 240`; `positions.py:24` |

So a user can open the masks preprocessing generates, but not the stain map, normalised channel, fibre map, zone, ring,
crop or grid a brick actually measured. A wrong stain preset, an empty region, a ring that eats the neighbour or a
patch grid off the tissue is visible only as odd numbers.

## Decisions proposed

**Architecture.** Python API, CLI and notebook call the brick's one orchestration (ADR 0014 S3); it calls the
scientific core, which returns the scientific outputs **and** the images, masks and regions it actually measured; one
inspection writer renders those; the orchestration publishes both with one complete `outputs` list and their SHA-256
(ADR 0007). No route renders on its own, and nothing is re-read or recomputed for display.

| # | Decision | Rejected alternative |
|---|---|---|
| I1 | **The shared orchestration writes inspection outputs**, from the arrays the run measured (never re-read or recomputed). `<output>/inspection/<image key>/`, one folder per image key (the FOV key of the run, plus `t`/`z` when the brick measures planes), holds thumbnails of: the input as read; each transformed image the brick measured (stain map, normalised channel, fibre map); each mask and derived region it used, as an overlay on the input; and the patch grid. Beside them, `inspection.json` (canonical JSON) names, for each file, its `source` (the image or mask ID and plane), its `transform` (the brick's name for it, with the settings it depends on) and its `colour_scale`: `"measured"` with its limits, or `"display_only"` with the limits used for display. The files are in the record's `outputs` with their SHA-256 (ADR 0007's completeness check unchanged). **Large images:** a thumbnail is built from execution windows or the image's own pyramid level, never by reading a plane whole ([ADR 0004](0004-execution-windows.md)) | Inspection written by each route's entry (a notebook or the Python API would show something else, or nothing; ADR 0014 S3/S4); a separate `inspect` command (a second pass, and what it shows may not be what was measured) |
| I1a | **Expected inventory.** Each brick **declares**, in a static file read without running it ([question 4](#open-questions-for-the-owner)), the transforms and regions it reports and the settings under which each is written. IC1 checks the written `inspection/` against that declaration, not against `inspection.json`, so a missing thumbnail is a failure, not a smaller list | Checking only the files written (a brick that writes none would pass) |
| I1b | **Deterministic rendering.** Two runs with the same input and settings write byte-identical inspection files. The rendering is fixed in one place, by its owner (I1c): output geometry (the longest-side limit and how the size is rounded), downsampling and its interpolation, colour mapping and limits for each `colour_scale`, overlay colours, opacity and drawing order, bit depth, and the file metadata (no time, host or path; a fixed encoder setting). **The values are not chosen here** ([question 2](#open-questions-for-the-owner)): until the owner fixes them, nothing is implemented | Leaving them to each brick (two bricks would show the same mask differently; byte comparison impossible) |
| I1c | **One owner of the rendering code** (thumbnails, overlays, window or pyramid assembly), which every brick calls; bricks own only their scientific transforms (ADR 0014 S8). Preprocessing is a **candidate**, as the brick that reads images and windows ([question 6](#open-questions-for-the-owner)); not decided here | A copy in each brick (ADR 0014 S8, G5) |
| I2 | **One setting, the same in every brick:** `[common] inspection = "thumbnails" \| "none" \| "full"` ([ADR 0011](0011-brick-settings.md)). `"full"` also writes the transformed images and derived regions at full resolution: compressed OME-TIFF (deflate), or OME-Zarr for an OME-Zarr run, under `inspection/<image key>/full/`. **Default** `"thumbnails"`, entered into ADR 0007's closed list of Spec defaults **only when this ADR is accepted** (until then no brick may apply it: proposed gate G11). **Identity:** RE7 allows `affects_values: false` only for a setting that leaves *every* output byte unchanged, which `inspection` does not; whether inspection files are auxiliary outputs outside the scientific identity, or `inspection` is a choice in the identity, is [question 3](#open-questions-for-the-owner) | A per-brick key or name; full resolution by default (storage, [Costs](#costs-and-limits)); declaring `affects_values: false` without amending RE7 |
| I3 | **A segmentation used as a measurement input is a registered mask:** full resolution, compressed (TIFF deflate; OME-Zarr labels for an OME-Zarr run), with lineage and a recorded **`purpose`** from a closed list (proposed: `tissue_region`, `cells`, `nuclei`, `fibres`; question 1), produced by preprocessing or by a producer preprocessing runs (Cellpose, `tissue-mask`). A brick's entry never writes into the preprocessing run folder or the masks folder (ADR 0007). Regions derived from a registered mask (zones, rings, class images, patch grids, crops) are **not** segmentations: they are inspection outputs (I1, I2) | Each brick saving its own segmentation in its output (a later brick cannot find or reuse it; ADR 0005 BM15 already rejected a mask built inside each consuming brick) |
| I4 | **Which mask is used**, in this order: (a) the mask named in the settings (for example fiberfeatures' `run.region_mask`); else (b) an existing **declared** registered mask of the needed purpose, and the run says which (record and log); else (c) the entry refuses before any pixel is read, naming preprocessing's producer and the declare-and-rerun step. **BM15 holds:** the producer writes, the user declares, the mask step checks, and only then does a brick read the mask; a brick never generates and reads a mask in one run. A registered mask of the same purpose made by **another rule** is never substituted silently: the entry refuses before any pixel is read, with the proposed code `ENTRY_MASK_OTHER_RULE`. Reuse of a generated mask is by identity: the same rule record and the same source digest (F1's comparator) | Using the newest mask of the purpose (a v1 and a v2 tissue mask give different features with no trace); generating and reading in one run (bypasses BM15's declaration) |

**Proposed code, not in ADR 0007's catalogue until acceptance** (the proposed gate G13 refuses it until then):

`ENTRY_MASK_OTHER_RULE: the run needs a {purpose} mask; {mask_id} was made by {rule} and this run would make it with
{wanted_rule}. Name the mask in the settings ({key} = "{mask_id}") to use it, or generate a new mask with
{wanted_rule} under another mask ID. Nothing was read or written.`

## Costs and limits

- **Storage.** Thumbnails: a few hundred kB per image key and brick. `"full"` is about the size of the measured
  channels again, per transformed image: off by default.
- **Time.** One windowed downsampling per shown image, from data the run already holds; no second pass. A pyramid
  level, when the image has one, costs a small read.
- **One more setting** in every brick, with the same name and values.
- **Route equivalence.** With the same input and settings, every route writes the same `inspection/`, and the S6 test
  (G10) compares it byte for byte with the other outputs. No blanket exception: an inspection file may be listed as
  volatile only with a reason, like any other (proposed G14 `[[excluded_outputs]]`).
- **Reuse is a separate question from route equivalence.** A thumbnail is for looking, not measuring: `colour_scale`
  says which. Whether an output written with one `inspection` may be reused for a request with another (keeping the
  inspection it was written with, and saying so) depends on question 3; it never makes two routes with equal settings
  write different files.

## Migration

1. **fiberfeatures** (next patch or minor) and **preprocessing `tissue-mask`** (v0.10.1 or the next minor) first,
   once questions 2, 3 and 6 are answered: fiberfeatures writes I1/I2 for the input, the stain map, the analysis region,
   class images and zones, and its `"full"` reuses `map_export`'s writer; `tissue-mask` writes deflate-compressed TIFF
   (F3), records `purpose = "tissue_region"` and follows I4's comparator.
2. **CellPatcher, MorphoRelate, MorphoEmbed** and **MorphoObjects** (not in the audit) at their next minor.
3. **MorphoCoverage** reads no image (ADR 0007) and writes no `inspection/`. **MorphoFeature** renders nothing itself:
   its providers' orchestrations write their own inspection; whether a MorphoFeature run asks for it and where the
   files go in its run folder is [question 7](#open-questions-for-the-owner).
4. Preprocessing's Cellpose writer records `purpose` (`cells` or `nuclei`) in `segmentation_record.json`.

## Conformance rows to add

| # | What the test checks |
|---|---|
| IC1 | With `inspection = "thumbnails"`: one folder per image key; the written files equal the brick's **declared** inventory (I1a) for its settings, nothing missing and nothing extra; every file named in `inspection.json` with `source`, `transform` and `colour_scale`; every file in the record's `outputs`; every thumbnail within the size limit (I1b) |
| IC2 | Determinism and routes: two runs with the same input and settings write byte-identical `inspection/`; the S6 route test compares it across routes (I1b) |
| IC3 | A large image: a spy on the reader shows thumbnails built from windows or a pyramid level, never a whole-plane read |
| IC4 | `"none"` writes no `inspection/`; `"full"` writes compressed OME-TIFF (OME-Zarr for an OME-Zarr run) whose pixels equal what was measured |
| IC5 | A generated mask: full resolution, compressed, with lineage and a `purpose` from the list; the entry's output and the run folder are unchanged by it; no brick reads it before declaration and the mask step (BM15) |
| IC6 | I4 order: a named mask wins; else an existing declared mask of the purpose is used and named in the record; else a refusal before any pixel read; a mask of the same purpose by another rule is `ENTRY_MASK_OTHER_RULE` before any pixel read; an equal rule record and source digest reuses |

## Open questions for the owner

1. **The purpose list** and where it lives: the lineage or producer record only, or also the description (a mask's
   `purpose` in `morphobricks.toml`, an experiment-v1 change with fixtures)? A user-supplied mask (QuPath, a manual one)
   has no producer record.
2. **Rendering values (I1b):** longest-side limit (1024 px was proposed), size rounding, downsampling and
   interpolation, PNG 8-bit or 16-bit for single channels, colour maps and limits, overlay colours, opacity and order,
   one image per channel or a composite, encoder settings.
3. **Inspection and identity (I2):** amend RE7/RE10 to separate auxiliary inspection outputs from the scientific
   identity (so `inspection` may be `affects_values: false` and an output may be reused across it), or treat
   `inspection` as a choice in the identity (no amendment; a change of it refuses reuse)?
4. **Where a brick declares its inventory (I1a):** its `entry_settings.json`, its provider manifest, or a new file?
5. **Does `"full"` include fibre maps** (every map, as `export_fibre_maps` writes them), or only the stain map, regions
   and class images?
6. **Owner of the rendering code (I1c):** preprocessing, normalization or another brick?
7. **MorphoFeature runs:** do they request providers' inspection, and where in a MorphoFeature run folder does it go?
