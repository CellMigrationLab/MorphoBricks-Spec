# History validation

100 merged pull requests. Truth sources: `registers,csv,json` (definition-version changes; columns of regenerated golden tables whose values changed; keys of golden JSON whose leaves changed); precision counts predictions inside the universe of names those files hold. Depth = how many caller steps from a changed scope. A dash: nothing to count (no truth, or no prediction in the universe). Constants of documentation modules (`(^|_)(glossary|catalogue|catalog)(_|$)`) are neither seeds nor producers.

## Totals

| Depth | TP | FP | FN | Precision (micro) | Recall (micro) | Precision (macro) | Recall (macro) | PRs with every changed output predicted | PRs with any hit |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 435 | 506 | 4080 | 46% | 10% | 57% | 16% | 5 | 42 |
| 1 | 589 | 718 | 3926 | 45% | 13% | 54% | 20% | 6 | 50 |
| 2 | 663 | 856 | 3852 | 44% | 15% | 52% | 24% | 7 | 55 |
| 3 | 693 | 920 | 3822 | 43% | 15% | 52% | 24% | 7 | 56 |
| all | 713 | 957 | 3802 | 43% | 16% | 53% | 25% | 7 | 61 |

Localization (changed outputs -> their producers -> every scope those reach): 2623 of 7468 changed scopes found (35%); 61 of 99 pull requests have at least one.

## Per pull request

| Brick | PR | Changed scopes | Truth (changed / universe) | d=0 P / R | d=1 P / R | d=2 P / R | all P / R | Affected scopes (all) | Localization | Missed (depth all) |
|---|---|---|---|---|---|---|---|---|---|---|
| fiberfeatures | #365 | 6 | 20 / 138 | – / 0% | 67% / 50% | 67% / 50% | 40% / 50% | 892 | 2/6 | `nematic_combined_bend_mean`, `nematic_combined_bend_q10`, `nematic_combined_bend_q50`, `nematic_combined_bend_q90`, `nematic_combined_bend_std` (+5) |
| fiberfeatures | #364 | 15 | 139 / 304 | – / 0% | 44% / 9% | 44% / 9% | 43% / 9% | 556 | 11/15 | `analysis_mask_id`, `binary_mask_policy`, `bundle_dominant_fraction`, `bundle_evidence_mean`, `bundle_evidence_q10` (+122) |
| fiberfeatures | #357 | 29 | 25 / 138 | 38% / 40% | 38% / 40% | 32% / 40% | 29% / 40% | 929 | 8/29 | `nematic_combined_bend_mean`, `nematic_combined_bend_q10`, `nematic_combined_bend_q50`, `nematic_combined_bend_q90`, `nematic_combined_bend_std` (+10) |
| fiberfeatures | #356 | 12 | 113 / 188 | 86% / 17% | 86% / 17% | 79% / 17% | 81% / 22% | 861 | 5/12 | `bundle_dominant_fraction`, `bundle_evidence`, `bundle_evidence_mean`, `bundle_evidence_q90`, `bundle_evidence_std` (+83) |
| fiberfeatures | #352 | 2 | 0 / 138 | – / – | – / – | 0% / – | 0% / – | 606 | 0/2 |  |
| fiberfeatures | #333 | 118 | 69 / 192 | 12% / 7% | 16% / 14% | 21% / 20% | 21% / 20% | 1387 | 50/107 | `analytic_peak`, `axis`, `bend`, `bend_left`, `bend_mean` (+50) |
| fiberfeatures | #331 | 59 | 10 / 123 | 29% / 100% | 21% / 100% | 19% / 100% | 19% / 100% | 1240 | 7/52 |  |
| fiberfeatures | #326 | 1 | 0 / 113 | – / – | – / – | 0% / – | 0% / – | 483 | 0/1 |  |
| fiberfeatures | #314 | 15 | 8 / 8 | – / 0% | – / 0% | – / 0% | – / 0% | 137 | 0/15 | `biological_repeat`, `channel_id`, `condition`, `condition_id`, `position_id` (+3) |
| fiberfeatures | #297 | 1 | 5 / 113 | – / 0% | – / 0% | – / 0% | – / 0% | 7 | 0/1 | `bundle_map_mean`, `bundle_map_q10`, `bundle_map_q50`, `bundle_map_q90`, `bundle_map_std` |
| fiberfeatures | #294 | 3 | 2 / 113 | – / 0% | – / 0% | 10% / 100% | 7% / 100% | 475 | 1/3 |  |
| fiberfeatures | #293 | 30 | 113 / 113 | – / 0% | 100% / 8% | 100% / 8% | 100% / 8% | 360 | 7/26 | `bundle_dominant_fraction`, `bundle_evidence_mean`, `bundle_evidence_q10`, `bundle_evidence_q50`, `bundle_evidence_q90` (+99) |
| fiberfeatures | #273 | 193 | 1 / 200 | 4% / 100% | 4% / 100% | 4% / 100% | 4% / 100% | 538 | 4/59 |  |
| fiberfeatures | #257 | 289 | 26 / 26 | 100% / 19% | 100% / 35% | 100% / 35% | 100% / 42% | 985 | 135/281 | `analysis_mask_id`, `biological_repeat`, `c`, `channel`, `description_sha256` (+10) |
| fiberfeatures | #241 | 77 | 200 / 200 | 100% / 17% | 100% / 44% | 100% / 52% | 100% / 52% | 881 | 54/75 | `biological_repeat`, `bundle_evidence_mean`, `bundle_evidence_q10`, `bundle_evidence_q50`, `bundle_evidence_q90` (+91) |
| fiberfeatures | #199 | 0 | 3 / 113 | – / 0% | – / 0% | – / 0% | – / 0% | 0 | 0/0 | `channel_colocalized_alignment`, `channel_neighborhood_alignment`, `nematic_order` |
| fiberfeatures | #127 | 52 | 9 / 157 | – / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 413 | 0/43 | `names`, `pixel_category_bundles_fraction`, `pixel_category_coarse_weak_fraction`, `pixel_category_finest_weak_fraction`, `pixel_category_network_1_fraction` (+4) |
| fiberfeatures | #117 | 59 | 1 / 113 | 4% / 100% | 3% / 100% | 3% / 100% | 3% / 100% | 447 | 7/56 |  |
| fiberfeatures | #116 | 52 | 1 / 62 | 0% / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 228 | 0/36 | `mask_source` |
| fiberfeatures | #70 | 29 | 24 / 62 | 50% / 12% | 50% / 12% | 50% / 12% | 50% / 12% | 184 | 5/21 | `binary_mask_policy`, `case_sensitive`, `enabled`, `export_values`, `image_type` (+16) |
| morphobricks-preprocessing | #612 | 43 | 1 / 20 | 33% / 100% | 33% / 100% | 20% / 100% | 14% / 100% | 2076 | 7/43 |  |
| morphobricks-preprocessing | #605 | 49 | 19 / 19 | 100% / 10% | 100% / 21% | 100% / 26% | 100% / 26% | 1269 | 3/49 | `action`, `canonical_sha256`, `cellpatcher`, `channels`, `csv_sha256` (+9) |
| morphobricks-preprocessing | #260 | 142 | 36 / 44 | 100% / 8% | 78% / 39% | 78% / 39% | 78% / 39% | 988 | 33/104 | `biological_repeat`, `channel_names_trimmed`, `condition`, `folder`, `inventory_sha256` (+17) |
| morphobricks-normalization | #140 | 24 | 18 / 18 | – / 0% | – / 0% | – / 0% | – / 0% | 92 | 0/22 | `applied`, `case`, `changed`, `commit`, `dump_sha256` (+13) |
| morphobricks-normalization | #138 | 20 | 24 / 24 | – / 0% | – / 0% | – / 0% | – / 0% | 428 | 0/18 | `after`, `after_offset`, `after_scale`, `applied`, `before` (+19) |
| morphobricks-normalization | #137 | 27 | 17 / 17 | – / 0% | – / 0% | – / 0% | – / 0% | 567 | 0/27 | `after`, `after_offset`, `after_scale`, `after_value`, `base_commit` (+12) |
| morphobricks-normalization | #125 | 125 | 552 / 552 | 100% / 2% | 100% / 2% | 100% / 2% | 100% / 2% | 330 | 5/92 | `Histogram_BinningMax_ACTIN`, `Histogram_BinningMax_DNA`, `Histogram_BinningMin_ACTIN`, `Histogram_BinningMin_DNA`, `Histogram_Count_ACTIN_00000` (+534) |
| morphobricks-normalization | #104 | 19 | 199 / 199 | – / 0% | – / 0% | – / 0% | – / 0% | 308 | 0/17 | `base_commit`, `float32_120x97_k0`, `float32_120x97_k1`, `float32_120x97_k2`, `float32_120x97_k3` (+194) |
| morphobricks-normalization | #102 | 22 | 9 / 9 | – / 0% | – / 0% | – / 0% | – / 0% | 66 | 0/21 | `first`, `numpy`, `produced_by`, `region_white`, `second` (+4) |
| morphobricks-normalization | #98 | 10 | 35 / 40 | 81% / 60% | 81% / 60% | 81% / 60% | 81% / 60% | 109 | 8/10 | `dtype`, `exclusion`, `image`, `mask`, `measures` (+9) |
| morphobricks-normalization | #88 | 10 | 544 / 544 | – / 0% | – / 0% | – / 0% | – / 0% | 227 | 0/8 | `bin_count`, `binning_max`, `binning_min`, `biological_repeat`, `bit_depth` (+539) |
| morphobricks-normalization | #8 | 43 | 544 / 544 | – / 0% | – / 0% | – / 0% | – / 0% | 142 | 0/42 | `bin_count`, `binning_max`, `binning_min`, `biological_repeat`, `bit_depth` (+539) |
| CellPatcher | #155 | 112 | 19 / 19 | 100% / 47% | 100% / 47% | 100% / 47% | 100% / 47% | 949 | 35/108 | `empty_region`, `error`, `mode`, `object_touches_image_border`, `parent_id` (+5) |
| CellPatcher | #151 | 5 | 0 / 0 | – / – | – / – | – / – | – / – | 274 | 0/4 |  |
| CellPatcher | #127 | 6 | 0 / 0 | – / – | – / – | – / – | – / – | 776 | 0/6 |  |
| CellPatcher | #117 | 91 | 0 / 0 | – / – | – / – | – / – | – / – | 978 | 0/74 |  |
| CellPatcher | #101 | 33 | 6 / 6 | – / 0% | – / 0% | 100% / 17% | 100% / 17% | 809 | 6/31 | `description`, `dtype`, `name`, `note`, `policy` |
| MorphoEmbed | #80 | 157 | 12 / 101 | 80% / 33% | 80% / 33% | 80% / 33% | 80% / 33% | 495 | 1/141 | `subcell_vitb16_bg_mae`, `subcell_vitb16_bg_vit`, `subcell_vitb16_rbg_mae`, `subcell_vitb16_rbg_vit`, `subcell_vitb16_rybg_mae` (+3) |
| MorphoEmbed | #79 | 47 | 2 / 89 | – / 0% | – / 0% | 100% / 50% | 100% / 50% | 374 | 13/47 | `unidino_vits16` |
| MorphoEmbed | #78 | 28 | 1 / 87 | – / 0% | – / 0% | – / 0% | – / 0% | 337 | 0/28 | `morphem_vits16_chammi75` |
| MorphoEmbed | #42 | 3 | 86 / 86 | – / 0% | – / 0% | – / 0% | – / 0% | 23 | 0/3 | `beit3_base_patch16_224_in22k_ft_in1k`, `beit3_base_patch16_224_pt`, `beit_base_patch16_224_in22k_ft_in22k`, `beit_base_patch16_224_in22k_ft_in22k_in1k`, `beit_large_patch16_224_in22k_ft_in22k` (+81) |
| MorphoEmbed | #4 | 94 | 86 / 86 | – / 0% | – / 0% | – / 0% | – / 0% | 232 | 0/92 | `beit3_base_patch16_224_in22k_ft_in1k`, `beit3_base_patch16_224_pt`, `beit_base_patch16_224_in22k_ft_in22k`, `beit_base_patch16_224_in22k_ft_in22k_in1k`, `beit_large_patch16_224_in22k_ft_in22k` (+81) |
| MorphoEmbed | #1 | 107 | 2 / 2 | – / 0% | – / 0% | – / 0% | – / 0% | 208 | 0/107 | `dinov2_vitb14_reg4`, `dinov2_vits14_reg4` |
| MorphoObjects | #61 | 3 | 14 / 44 | – / 0% | – / 0% | – / 0% | – / 0% | 110 | 0/3 | `integrated_intensity`, `integrated_intensity_edge`, `lower_quartile_intensity`, `mad_intensity`, `max_intensity` (+9) |
| MorphoObjects | #58 | 88 | 44 / 44 | 100% / 36% | 100% / 36% | 100% / 52% | 100% / 52% | 258 | 6/88 | `convex_area`, `eccentricity`, `lower_quartile_intensity`, `mad_intensity`, `major_axis_length` (+16) |
| MorphoObjects | #8 | 60 | 43 / 75 | 90% / 40% | 90% / 40% | 90% / 40% | 90% / 40% | 156 | 28/58 | `Field`, `MeasureObjectIntensity`, `MeasureObjectSizeShape`, `Objects`, `calculate_advanced` (+21) |
| MorphoObjects | #5 | 116 | 47 / 56 | 89% / 51% | 90% / 60% | 90% / 60% | 90% / 60% | 188 | 59/107 | `Blobs`, `MeasureObjectSizeShape`, `Shapes`, `calculate_advanced`, `calculate_zernikes` (+14) |
| MorphoObjects | #2 | 122 | 31 / 31 | 100% / 26% | 100% / 26% | 100% / 26% | 100% / 26% | 177 | 46/122 | `Cells`, `MeasureObjectIntensity`, `MeasureObjectSizeShape`, `MitoInstances`, `Nuclei` (+18) |
| MorphoRelate | #297 | 2 | 2 / 6 | – / 0% | – / 0% | – / 0% | – / 0% | 4 | 0/2 | `masks_fit_image`, `masks_why` |
| MorphoRelate | #290 | 8 | 1 / 1 | – / 0% | – / 0% | – / 0% | – / 0% | 206 | 0/8 | `recorded_from` |
| MorphoRelate | #243 | 53 | 6 / 6 | 100% / 17% | 100% / 17% | 100% / 17% | 100% / 17% | 996 | 14/50 | `description`, `dtype`, `mask`, `note`, `policy` |
| MorphoRelate | #219 | 17 | 0 / 0 | – / – | – / – | – / – | – / – | 1095 | 0/14 |  |
| MorphoRelate | #218 | 84 | 8 / 15 | – / 0% | – / 0% | – / 0% | 100% / 12% | 605 | 67/74 | `column`, `dataset`, `n`, `numpy`, `python` (+2) |
| MorphoRelate | #214 | 15 | 1 / 5 | – / 0% | 100% / 100% | 50% / 100% | 50% / 100% | 593 | 1/14 |  |
| MorphoRelate | #211 | 292 | 3 / 15 | – / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 1128 | 0/139 | `python`, `recorded_from`, `value` |
| MorphoRelate | #199 | 39 | 0 / 0 | – / – | – / – | – / – | – / – | 1111 | 0/39 |  |
| MorphoRelate | #194 | 5 | 4 / 4 | – / 0% | – / 0% | – / 0% | – / 0% | 14 | 0/5 | `condition_is_standin`, `dataset`, `source_condition`, `why` |
| MorphoRelate | #186 | 40 | 0 / 1 | – / – | – / – | – / – | – / – | 825 | 0/40 |  |
| MorphoRelate | #182 | 258 | 0 / 1 | – / – | – / – | – / – | – / – | 1077 | 0/255 |  |
| MorphoRelate | #172 | 95 | 41 / 43 | 80% / 10% | 80% / 10% | 80% / 10% | 80% / 10% | 778 | 87/95 | `Cells`, `Cells_er`, `Cells_er_reg`, `Cells_reg`, `Cytoplasm` (+32) |
| MorphoRelate | #168 | 31 | 53 / 77 | – / 0% | 100% / 4% | 73% / 15% | 75% / 17% | 856 | 28/29 | `MeasureColocalization`, `MeasureObjectIntensity`, `MeasureObjectIntensityDistribution`, `MeasureObjectSizeShape`, `analysis` (+39) |
| MorphoRelate | #167 | 72 | 29 / 62 | 0% / 0% | 67% / 7% | 71% / 17% | 71% / 17% | 1128 | 52/70 | `MeasureColocalization`, `MeasureObjectIntensity`, `MeasureObjectIntensityDistribution`, `MeasureObjectSizeShape`, `arrays_sha256` (+19) |
| MorphoRelate | #166 | 43 | 22 / 72 | 100% / 4% | 50% / 18% | 50% / 18% | 50% / 18% | 840 | 14/36 | `MeasureColocalization`, `MeasureObjectIntensity`, `MeasureObjectIntensityDistribution`, `MeasureObjectSizeShape`, `border` (+13) |
| MorphoRelate | #165 | 26 | 35 / 74 | – / 0% | 0% / 0% | 25% / 9% | 25% / 9% | 630 | 6/22 | `assessed`, `cluster`, `cluster_size`, `clusters`, `column` (+27) |
| MorphoRelate | #163 | 42 | 0 / 0 | – / – | – / – | – / – | – / – | 713 | 0/38 |  |
| MorphoRelate | #159 | 1 | 30 / 52 | – / 0% | – / 0% | – / 0% | 50% / 10% | 560 | 1/1 | `Cells_pmask`, `Cells_pmask_reg`, `Cells_reg`, `Cytoplasm_pmask`, `Cytoplasm_pmask_reg` (+22) |
| MorphoRelate | #158 | 36 | 2 / 11 | – / 0% | – / 0% | – / 0% | – / 0% | 802 | 0/35 | `default_keys`, `recorded_from` |
| MorphoRelate | #156 | 12 | 0 / 1 | – / – | – / – | – / – | – / – | 648 | 0/12 |  |
| MorphoFeature | #297 | 224 | 39 / 79 | 57% / 20% | 71% / 44% | 61% / 49% | 65% / 56% | 1379 | 43/170 | `bounds`, `cellpatcher`, `commit`, `empty_region`, `extent` (+12) |
| MorphoFeature | #270 | 102 | 4 / 6 | – / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 767 | 0/83 | `commit`, `git_blob`, `ref`, `sha256` |
| MorphoFeature | #255 | 38 | 4 / 44 | – / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 495 | 0/37 | `cellpatcher`, `commit`, `morphorelate_version`, `ref` |
| MorphoFeature | #242 | 4 | 4 / 44 | – / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 505 | 0/4 | `cellpatcher`, `commit`, `morphorelate_version`, `ref` |
| MorphoFeature | #236 | 253 | 40 / 40 | 100% / 12% | 100% / 15% | 100% / 15% | 100% / 15% | 1301 | 84/225 | `Eosin__Cells__linearity_mean`, `Eosin__Cells__ridge_support_mean`, `Eosin__tiles__linearity_mean`, `Eosin__tiles__ridge_support_mean`, `Hematoxylin__Cells__linearity_mean` (+29) |
| MorphoFeature | #221 | 24 | 6 / 47 | 0% / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 650 | 0/24 | `cellpatcher`, `commit`, `git_blob`, `morphorelate_version`, `ref` (+1) |
| MorphoFeature | #219 | 22 | 6 / 8 | – / 0% | – / 0% | – / 0% | 100% / 17% | 723 | 4/21 | `cellpatcher`, `commit`, `git_blob`, `ref`, `sha256` |
| MorphoFeature | #207 | 69 | 13 / 53 | 0% / 0% | 0% / 0% | 20% / 15% | 20% / 15% | 544 | 1/47 | `cellpatcher`, `commit`, `description`, `dtype`, `git_blob` (+6) |
| MorphoFeature | #201 | 23 | 7 / 48 | 0% / 0% | 0% / 0% | 0% / 0% | 10% / 14% | 876 | 2/22 | `cellpatcher`, `commit`, `git_blob`, `morphorelate_version`, `ref` (+1) |
| MorphoFeature | #161 | 8 | 5 / 44 | – / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 55 | 0/6 | `cellpatcher`, `commit`, `morphorelate_version`, `repository`, `tag` |
| MorphoFeature | #124 | 137 | 6 / 6 | 100% / 17% | 100% / 17% | 100% / 17% | 100% / 17% | 257 | 7/137 | `git_blob`, `path`, `ref`, `repository`, `sha256` |
| MorphoFeature | #6 | 131 | 29 / 29 | 100% / 3% | 100% / 3% | 100% / 3% | 100% / 3% | 250 | 1/131 | `calibrated`, `calibration_mode`, `channel`, `channel_a`, `channel_b` (+23) |
| MorphoCoverage | #735 | 22 | 13 / 13 | 100% / 8% | 100% / 8% | 100% / 8% | 100% / 8% | 1114 | 8/21 | `coverage_log`, `delta`, `n_treated`, `permutation_log`, `s_control` (+7) |
| MorphoCoverage | #713 | 17 | 3 / 17 | 50% / 33% | 50% / 33% | 50% / 33% | 12% / 33% | 1811 | 5/17 | `absent`, `results` |
| MorphoCoverage | #685 | 32 | 88 / 185 | 0% / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 1008 | 0/28 | `anyio`, `argcomplete`, `ast_serialize`, `attrs`, `beautifulsoup4` (+83) |
| MorphoCoverage | #681 | 107 | 70 / 152 | 9% / 3% | 10% / 4% | 10% / 4% | 10% / 4% | 1060 | 67/99 | `allowance_changes_p`, `asttokens`, `attrs`, `cell_observed_sums`, `comm` (+62) |
| MorphoCoverage | #680 | 80 | 153 / 153 | 100% / 2% | 100% / 4% | 100% / 12% | 100% / 21% | 1838 | 47/80 | `BLIS_NUM_THREADS`, `MKL_NUM_THREADS`, `NUMEXPR_NUM_THREADS`, `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` (+116) |
| MorphoCoverage | #679 | 13 | 138 / 138 | – / 0% | 100% / 6% | 100% / 11% | 100% / 21% | 538 | 11/12 | `BLIS_NUM_THREADS`, `MKL_NUM_THREADS`, `NUMEXPR_NUM_THREADS`, `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` (+104) |
| MorphoCoverage | #669 | 44 | 17 / 17 | – / 0% | 100% / 12% | 100% / 18% | 100% / 18% | 1094 | 28/39 | `after`, `before`, `column`, `dataset`, `datasets` (+9) |
| MorphoCoverage | #632 | 39 | 50 / 52 | 100% / 14% | 100% / 14% | 100% / 14% | 100% / 14% | 177 | 34/39 | `Cells__area`, `THBS5_SiCol6a1`, `THBS5_SiNC`, `VEC_SiCol6a1`, `VEC_SiNC` (+38) |
| MorphoCoverage | #630 | 97 | 15 / 41 | 57% / 27% | 50% / 27% | 50% / 27% | 50% / 27% | 914 | 39/92 | `DrugA`, `DrugB`, `DrugC`, `cellpatcher`, `morphofeature_commit` (+6) |
| MorphoCoverage | #625 | 62 | 10 / 19 | 20% / 10% | 20% / 10% | 20% / 10% | 20% / 10% | 626 | 47/59 | `absent`, `at`, `checks`, `error`, `match` (+4) |
| MorphoCoverage | #619 | 4 | 10 / 19 | 0% / 0% | 0% / 0% | 0% / 0% | 25% / 10% | 289 | 4/4 | `absent`, `at`, `checks`, `error`, `match` (+4) |
| MorphoCoverage | #406 | 87 | 4 / 49 | 20% / 25% | 10% / 25% | 9% / 50% | 5% / 50% | 1468 | 6/78 | `null_rate`, `uninformative` |
| MorphoCoverage | #380 | 418 | 55 / 130 | 30% / 40% | 34% / 49% | 33% / 51% | 33% / 51% | 2662 | 267/392 | `DINO1`, `absent`, `area`, `at`, `checks` (+22) |
| MorphoCoverage | #379 | 196 | 16 / 104 | 15% / 50% | 11% / 50% | 13% / 62% | 13% / 62% | 1454 | 138/184 | `absent`, `checks`, `dataset`, `full`, `results` (+1) |
| MorphoCoverage | #378 | 575 | 127 / 183 | 66% / 43% | 68% / 46% | 63% / 49% | 61% / 50% | 2535 | 424/540 | `DINO1`, `DINO2`, `absent`, `area`, `at` (+59) |
| MorphoCoverage | #376 | 469 | 10 / 10 | 100% / 40% | 100% / 40% | 100% / 40% | 100% / 40% | 2190 | 134/445 | `design`, `package`, `se`, `shift`, `size_weighted` (+1) |
| MorphoCoverage | #66 | 17 | 39 / 39 | – / 0% | – / 0% | – / 0% | 100% / 5% | 1167 | 4/17 | `biological_repeat`, `bundle_evidence_mean`, `entropy_mean`, `image_file`, `image_path` (+32) |
| MorphoCoverage | #53 | 217 | 38 / 233 | 14% / 34% | 12% / 37% | 11% / 37% | 11% / 37% | 1540 | 96/211 | `balanced`, `balanced_norm`, `biological_repeat`, `d_pooled`, `d_pooled_norm` (+19) |
| MorphoCoverage | #52 | 568 | 3 / 25 | 14% / 100% | 14% / 100% | 14% / 100% | 14% / 100% | 1753 | 43/533 |  |
| MorphoCoverage | #51 | 408 | 96 / 206 | 48% / 86% | 47% / 86% | 47% / 86% | 45% / 86% | 1600 | 263/381 | `IQR`, `SD`, `candidate`, `candidates`, `development_effort` (+8) |
