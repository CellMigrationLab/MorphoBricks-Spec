> **Imported unchanged** from MorphoFeature `claude/restart-doc` (`574073e`, `docs/restart/calibration-decisions-2026-11-02.md`) on 2026-12-01 under CellMigrationLab/MorphoBricks-Spec#73 (owner decision C1). Code in the bricks cites it as normative. Edits from here on follow the Spec's usual review. The body had no relative links, so none are broken. Mentions of "this branch" and of earlier plans (stage-2, 9–10 November) point into that unmerged archive branch: <https://github.com/CellMigrationLab/MorphoFeature/tree/574073e/docs/restart>.

# Applying pixel calibration in the bricks: decisions (owner, 2026-11-02)

The owner wants calibration applied, not just accepted. An independent read-only audit of the
first proposal found these problems, at the commits MorphoObjects `ca548cd`, preprocessing
`v0.4.0rc2`, MorphoFeature `4e6970f`, MorphoRelate `ea19bb0` and fiberfeatures `362f1ba`:
- position columns were labelled as lengths;
- integrated intensity was labelled "intensity × pixels" but has power 0;
- the patch route ignores calibration;
- units are part of the definition hash;
- the manifest's calibration fields are hard-coded;
- "Y = X" and partial calibration were not defined;
- MorphoFeature has one calibration per run, not per image;
- the mixed-unit refusal comes only after computing;
- the bricks are inconsistent (MorphoRelate scales only its rings; anisotropy tolerances of 0.1 % and 1 %; unit spellings differ; MorphoCoverage drops units).

## Decisions
1. **Square test.** The recorded Y and X sizes, in µm, must be exactly equal. If they are not,
   even by 0.1 %, refuse and ask the user to state both in `calibration.csv`. Nothing is
   approximated.
2. **Non-square pixels (Y ≠ X).**
   - Allowed: only features that are exact under non-square pixels:
     - areas (area, convex area, bounding-box area: × sY·sX);
     - equivalent diameter (from the physical area);
     - extent, solidity, Euler number;
     - every intensity statistic;
     - mass displacement (recomputed from its components).
   - Refused **before computing** (in MorphoFeature's preflight, and by the provider itself):
     perimeter and anything derived from it, Feret, axis lengths, eccentricity, orientation
     and radii.
3. **Unit spellings across all bricks:** `um`, `um^2` (and `um^k`), `pixels`, `pixel^2`,
   `degrees`, `dimensionless`, intensity units as now.
4. **CellProfiler parity:** calibrated columns keep `parity_tested` and add
   `compared_in: pixels, scaled: s^k`. The scaling is exact, so the pixel evidence carries over.
5. **Mixed runs are refused** (one unit per column), before any provider runs.
6. **MorphoFeature passes sizes already in µm**, per image, with each axis's source
   (header / stated / pixels) taken from `RunInputs.pixel_sizes`. It converts with
   preprocessing's `to_micrometers` and refuses on error. Bricks do not parse units.
7. **Positions stay in pixel indices:** centres, bounding-box corners, intensity peak and
   centre of mass. They get their own quantity kind, `position`, and are never scaled.
8. **Partial calibration is refused,** for example X known and Y unknown, or Y stated as
   `pixels`.
9. **Rule for future features:** a feature with a length parameter (structuring element,
   radius, sigma) must state that parameter physically in calibrated mode, or be refused.

## Implementation, in order
1. **MorphoObjects** (one PR after #57):
   - replace `units` with `quantity` (length / position / angle / dimensionless / intensity /
     sum) plus `length_power`; bump every definition version, keeping the unit out of the hash;
   - make definition texts unit-free;
   - fix integrated intensity (power 0) and the position columns;
   - power-0 features stay computed on the pixel grid;
   - validate and apply `calibration` on both routes (objects and patches) as one multiply
     `value × s**k` on the float64 pixel result, keeping NaN;
   - per-column `units` and a run-level `calibration` block (sY, sX in µm, per-axis source) in
     the manifest;
   - refusals for non-square pixels (outside the exact subset) and for partial calibration.
   - Tests:
     - pixel mode bit-identical to today, CellProfiler parity unchanged;
     - calibrated output = pixel × s**k, bitwise;
     - the patch route;
     - the refusals.
2. **MorphoFeature migration:**
   - build the calibration per image from `RunInputs` (in µm, with per-axis source);
   - preflight refusals: mixed runs, partial calibration, a non-square image requesting a
     feature outside the exact subset;
   - each column's unit recorded in the run folder and carried into the MorphoCoverage export.
3. **fiberfeatures, then MorphoRelate migrations:**
   - the same calibration input instead of `pixel_size_um`;
   - the same unit spellings;
   - the exact-equality square test, unless a brick computes non-square pixels natively and
     exactly (MorphoRelate does), in which case it records that;
   - MorphoRelate applies calibration to all its calls, not only rings.
4. **MorphoEmbed:** unaffected; its crop extent stays in pixels.
