# ADR 0015: inspection outputs and generated masks

- **Status:** **Proposed** (4 December 2026), not accepted. It follows the owner's proposal and audit of 4 December
  2026: bricks save what they transform or generate so that users can inspect it and catch issues, and a segmentation
  used for measurement is saved at full resolution and registered. The owner chose the order: this Spec rule first, then
  fiberfeatures and preprocessing's `tissue-mask` implement it. **Effective, if accepted,** as [Migration](#migration)
  says; nothing changes in v0.10.0.
- **Amends, if accepted:** [ADR 0007](0007-run-folder-entry.md) (what an entry output holds; the record's `outputs`
  list; no change to its identity or to RE10, only cross-referenced), [ADR 0011](0011-brick-settings.md) (one more
  `[common]` key in every brick), [ADR 0005](0005-binary-masks.md) BM12/BM15 (a registered mask records a `purpose`;
  the tissue mask is written compressed). No fixture, golden or validator changes (`python -I tools/audit/refval.py
  fixtures .` unchanged), unless open question 1 puts `purpose` in the description.
- **Base:** MorphoBricks-Spec `main` `5aad8d3`.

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

| # | Decision | Rejected alternative |
|---|---|---|
| I1 | **Every brick's entry writes inspection outputs.** `<output>/inspection/<image key>/`, one folder per image key (the FOV key of the run, plus `t`/`z` when the brick measures planes), holds PNG thumbnails, longest side ≤ 1024 px, of: the input as read; each transformed image the brick measured (stain map, normalised channel, fibre map); each mask and derived region it used, as an overlay on the input; and the patch grid. Beside them, `inspection.json` (canonical JSON) names, for each file, its `source` (the image or mask ID and plane), its `transform` (the brick's name for it, with the settings it depends on) and its `colour_scale`: the scale the brick measured with (`"measured"`, with its limits), or `"display_only"` with the limits used for display. The files are listed in the record's `outputs` with their SHA-256 (ADR 0007's completeness check holds unchanged) and are **never part of the identity**: a change of thumbnail code or of `inspection` never prevents reuse. **Large images:** a thumbnail is built from execution windows or from the image's own pyramid level, never by reading a plane whole ([ADR 0004](0004-execution-windows.md)) | Thumbnails in the identity (a new PNG encoder would refuse every earlier output); a separate `inspect` command (a second pass over every image, and what it shows may not be what was measured) |
| I2 | **One setting, the same in every brick:** `[common] inspection = "thumbnails" \| "none" \| "full"`, default `"thumbnails"` ([ADR 0011](0011-brick-settings.md); a Spec default for ADR 0007's closed list). `"full"` also writes the transformed images and derived regions at full resolution: compressed OME-TIFF (deflate), or OME-Zarr for an OME-Zarr run, under `inspection/<image key>/full/`. `affects_values: false`: it is not identity | A per-brick key or name; full resolution by default (storage, [Costs](#costs-and-limits)) |
| I3 | **A segmentation used as a measurement input is a registered mask:** full resolution, compressed (TIFF deflate; OME-Zarr labels for an OME-Zarr run), with lineage and a recorded **`purpose`** from a closed list (proposed: `tissue_region`, `cells`, `nuclei`, `fibres`; open question 1), produced by preprocessing or by a producer preprocessing runs (Cellpose, `tissue-mask`). A brick's entry never writes into the preprocessing run folder or the masks folder (ADR 0007). Regions derived from a registered mask (zones, rings, class images, patch grids, crops) are **not** segmentations: they are inspection outputs (I1, I2) | Each brick saving its own segmentation in its output (a later brick cannot find or reuse it; ADR 0005 BM15 already rejected a mask built inside each consuming brick) |
| I4 | **Which mask is used**, in this order: (a) the mask named in the settings (for example fiberfeatures' `run.region_mask`); else (b) an existing registered mask of the needed purpose, and the run says which (record and log); else (c) a new one is generated by preprocessing's producer and registered for later bricks ([open question 5](#open-questions-for-the-owner)). A registered mask of the same purpose made by **another rule** is never substituted silently: the entry refuses before any pixel is read, `ENTRY_MASK_OTHER_RULE`, naming both and the fix. Reuse of a generated mask is by identity: the same rule record and the same source digest (F1's comparator) | Using the newest mask of the purpose (a v1 and a v2 tissue mask give different features with no trace); generating afresh in each run |

`ENTRY_MASK_OTHER_RULE: the run needs a {purpose} mask; {mask_id} was made by {rule} and this run would make it with
{wanted_rule}. Name the mask in the settings ({key} = "{mask_id}") to use it, or generate a new mask with
{wanted_rule} under another mask ID. Nothing was read or written.`

## Costs and limits

- **Storage.** Thumbnails: a few hundred kB per image key and brick (several PNGs ≤ 1024 px). `"full"` is about the
  size of the measured channels again, per transformed image: off by default.
- **Time.** One windowed downsampling per shown image, from data the run already reads; no second pass. A pyramid level,
  when the image has one, costs a small read.
- **One more setting** in every brick, with the same name and values.
- **Limits.** A thumbnail is for looking, not measuring: `colour_scale` says which. A reused output keeps the inspection
  it was written with; asking for another `inspection` on an equal identity reuses it and says so (give another
  `--output` for a new one), because an output is never added to (ADR 0007). ADR 0007 E3 (same outputs as the direct
  route) compares the files outside `inspection/`.

## Migration

1. **fiberfeatures** (next patch or minor) and **preprocessing `tissue-mask`** (v0.10.1 or the next minor) first:
   fiberfeatures writes I1/I2 for the input, the stain map, the analysis region, class images and zones, and its `"full"`
   reuses `map_export`'s writer; `tissue-mask` writes deflate-compressed TIFF (F3), records `purpose = "tissue_region"`
   and follows I4's comparator.
2. **CellPatcher, MorphoRelate, MorphoEmbed** and **MorphoObjects** (not in the audit) at their next minor.
   MorphoCoverage reads no image (ADR 0007) and writes no `inspection/`.
3. Preprocessing's Cellpose writer records `purpose` (`cells` or `nuclei`) in `segmentation_record.json`.

## Conformance rows to add

| # | What the test checks |
|---|---|
| IC1 | With `inspection = "thumbnails"`: one folder per image key; every PNG ≤ 1024 px on its longest side; every file named in `inspection.json` with `source`, `transform` and `colour_scale`; every file in the record's `outputs` |
| IC2 | Reuse: two runs differing only in `inspection` (or in the thumbnail code) have equal identity; the second reuses and says which inspection the output holds |
| IC3 | A large image: a spy on the reader shows thumbnails built from windows or a pyramid level, never a whole-plane read |
| IC4 | `"none"` writes no `inspection/`; `"full"` writes compressed OME-TIFF (OME-Zarr for an OME-Zarr run) whose pixels equal what was measured |
| IC5 | A generated mask: full resolution, compressed, with lineage and a `purpose` from the list; the entry's output and the run folder are unchanged by it |
| IC6 | I4 order: a named mask wins; else an existing mask of the purpose is used and named in the record; a mask of the same purpose by another rule is `ENTRY_MASK_OTHER_RULE` before any pixel read; an equal rule record and source digest reuses |

## Open questions for the owner

1. **The purpose list** and where it lives: the lineage or producer record only, or also the description (a mask's
   `purpose` in `morphobricks.toml`, an experiment-v1 change with fixtures)? A user-supplied mask (QuPath, a manual one)
   has no producer record.
2. **Thumbnail format:** PNG 8-bit, or 16-bit for single channels; overlay colours; one image per channel or a
   composite; the 1024 px limit.
3. **Does `"full"` include fibre maps** (every map, as `export_fibre_maps` writes them), or only the stain map, regions
   and class images?
4. **How a brick declares which transforms it reports:** a list in its `entry_settings.json`, its provider manifest, or
   `inspection.json` only (checked by IC1 against nothing)?
5. **I4 (c) and BM15:** a generated mask is read only after the user declares it and the mask step checks it
   (ADR 0005 BM15). Either the entry stops after the producer writes it, naming the declare-and-rerun step, or a mask
   generated with a frozen rule may be read before declaration. Which?
