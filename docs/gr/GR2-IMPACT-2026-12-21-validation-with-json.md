# History validation

100 merged pull requests. Truth sources: `registers,csv,json` (definition-version changes, columns of regenerated golden tables whose values changed, keys of golden JSON whose leaves changed); precision counts predictions inside the universe of names those files hold. Depth = how many caller steps from a changed scope. A dash: nothing to count (no truth, or no prediction in the universe).

## Totals

| Depth | TP | FP | FN | Precision (micro) | Recall (micro) | Precision (macro) | Recall (macro) | PRs with every changed output predicted | PRs with any hit |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 770 | 1110 | 3745 | 41% | 17% | 55% | 26% | 11 | 53 |
| 1 | 1005 | 1678 | 3510 | 38% | 22% | 52% | 30% | 12 | 59 |
| 2 | 1055 | 1799 | 3460 | 37% | 23% | 52% | 32% | 12 | 61 |
| 3 | 1079 | 1853 | 3436 | 37% | 24% | 53% | 33% | 12 | 63 |
| all | 1094 | 1887 | 3421 | 37% | 24% | 53% | 33% | 12 | 66 |

Localization (changed outputs -> their producers -> every scope those reach): 3123 of 7689 changed scopes found (41%); 66 of 100 pull requests have at least one.

## Per pull request

| Brick | PR | Changed scopes | Truth (changed / universe) | d=0 P / R | d=1 P / R | d=2 P / R | all P / R | Affected scopes (all) | Localization | Missed (depth all) |
|---|---|---|---|---|---|---|---|---|---|---|
| fiberfeatures | #365 | 8 | 20 / 138 | 18% / 100% | 18% / 100% | 17% / 100% | 17% / 100% | 1016 | 4/8 |  |
| fiberfeatures | #364 | 15 | 139 / 304 | – / 0% | 33% / 9% | 33% / 9% | 32% / 9% | 556 | 11/15 | `analysis_mask_id`, `bundle_dominant_fraction`, `bundle_evidence_mean`, `bundle_evidence_q10`, `bundle_evidence_q50` (+121) |
| fiberfeatures | #357 | 33 | 25 / 138 | 22% / 100% | 22% / 100% | 22% / 100% | 22% / 100% | 1154 | 12/33 |  |
| fiberfeatures | #356 | 13 | 113 / 188 | 78% / 88% | 78% / 88% | 70% / 88% | 70% / 88% | 992 | 8/13 | `bundle_dominant_fraction`, `bundle_mesh_ratio_mean`, `cell_table_sha256`, `center_bundle_mean`, `center_mesh_mean` (+9) |
| fiberfeatures | #352 | 4 | 0 / 138 | 0% / – | 0% / – | 0% / – | 0% / – | 847 | 0/4 |  |
| fiberfeatures | #333 | 129 | 69 / 192 | 16% / 32% | 18% / 39% | 20% / 44% | 20% / 44% | 1396 | 74/118 | `analytic_peak`, `axis`, `bend`, `bend_left`, `bend_mean` (+34) |
| fiberfeatures | #331 | 65 | 10 / 123 | 9% / 100% | 8% / 100% | 8% / 100% | 8% / 100% | 1271 | 18/58 |  |
| fiberfeatures | #326 | 3 | 0 / 113 | 0% / – | 0% / – | 0% / – | 0% / – | 700 | 0/3 |  |
| fiberfeatures | #314 | 15 | 8 / 8 | 100% / 100% | 100% / 100% | 100% / 100% | 100% / 100% | 137 | 8/15 |  |
| fiberfeatures | #297 | 2 | 5 / 113 | 6% / 100% | 6% / 100% | 6% / 100% | 6% / 100% | 252 | 1/2 |  |
| fiberfeatures | #294 | 6 | 2 / 113 | 20% / 100% | 2% / 100% | 2% / 100% | 2% / 100% | 671 | 3/6 |  |
| fiberfeatures | #293 | 61 | 113 / 113 | 100% / 94% | 100% / 94% | 100% / 94% | 100% / 94% | 500 | 36/55 | `high_bundle_fraction`, `high_curvature_fraction`, `high_mesh_fraction`, `high_persistence_fraction`, `isotropic_dominant_fraction` (+2) |
| fiberfeatures | #273 | 193 | 1 / 200 | 2% / 100% | 2% / 100% | 2% / 100% | 2% / 100% | 538 | 1/59 |  |
| fiberfeatures | #257 | 290 | 26 / 26 | 100% / 88% | 100% / 88% | 100% / 88% | 100% / 88% | 1034 | 137/282 | `c`, `rgb_preset`, `t` |
| fiberfeatures | #241 | 77 | 200 / 200 | 100% / 20% | 100% / 97% | 100% / 97% | 100% / 97% | 881 | 55/75 | `c`, `pixel_category_category_1_fraction`, `pixel_category_category_2_fraction`, `pixel_category_no_ridge_fraction`, `pixel_category_undefined_alignment_fraction` (+1) |
| fiberfeatures | #199 | 4 | 3 / 113 | 30% / 100% | 30% / 100% | 30% / 100% | 20% / 100% | 226 | 1/4 |  |
| fiberfeatures | #127 | 53 | 9 / 157 | 0% / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 414 | 0/44 | `names`, `pixel_category_bundles_fraction`, `pixel_category_coarse_weak_fraction`, `pixel_category_finest_weak_fraction`, `pixel_category_network_1_fraction` (+4) |
| fiberfeatures | #117 | 60 | 1 / 113 | 1% / 100% | 1% / 100% | 1% / 100% | 1% / 100% | 472 | 7/57 |  |
| fiberfeatures | #116 | 52 | 1 / 62 | 0% / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 228 | 0/36 | `mask_source` |
| fiberfeatures | #70 | 29 | 24 / 62 | 50% / 12% | 50% / 12% | 50% / 12% | 50% / 12% | 184 | 7/21 | `binary_mask_policy`, `case_sensitive`, `enabled`, `export_values`, `image_type` (+16) |
| morphobricks-preprocessing | #612 | 43 | 1 / 20 | 33% / 100% | 33% / 100% | 20% / 100% | 14% / 100% | 2076 | 7/43 |  |
| morphobricks-preprocessing | #605 | 49 | 19 / 19 | 100% / 10% | 100% / 21% | 100% / 26% | 100% / 26% | 1269 | 3/49 | `action`, `canonical_sha256`, `cellpatcher`, `channels`, `csv_sha256` (+9) |
| morphobricks-preprocessing | #260 | 142 | 36 / 44 | 100% / 8% | 82% / 50% | 82% / 50% | 82% / 50% | 988 | 33/104 | `channel_names_trimmed`, `inventory_sha256`, `library_version`, `min_central_bins`, `min_images` (+13) |
| morphobricks-normalization | #140 | 24 | 18 / 18 | – / 0% | – / 0% | – / 0% | – / 0% | 92 | 0/22 | `applied`, `case`, `changed`, `commit`, `dump_sha256` (+13) |
| morphobricks-normalization | #138 | 20 | 24 / 24 | – / 0% | – / 0% | – / 0% | – / 0% | 428 | 0/18 | `after`, `after_offset`, `after_scale`, `applied`, `before` (+19) |
| morphobricks-normalization | #137 | 27 | 17 / 17 | – / 0% | – / 0% | – / 0% | – / 0% | 567 | 0/27 | `after`, `after_offset`, `after_scale`, `after_value`, `base_commit` (+12) |
| morphobricks-normalization | #125 | 125 | 552 / 552 | 100% / 2% | 100% / 2% | 100% / 2% | 100% / 2% | 330 | 5/92 | `Histogram_BinningMax_ACTIN`, `Histogram_BinningMax_DNA`, `Histogram_BinningMin_ACTIN`, `Histogram_BinningMin_DNA`, `Histogram_Count_ACTIN_00000` (+534) |
| morphobricks-normalization | #104 | 19 | 199 / 199 | – / 0% | – / 0% | – / 0% | – / 0% | 308 | 0/17 | `base_commit`, `float32_120x97_k0`, `float32_120x97_k1`, `float32_120x97_k2`, `float32_120x97_k3` (+194) |
| morphobricks-normalization | #102 | 22 | 9 / 9 | – / 0% | – / 0% | – / 0% | – / 0% | 66 | 0/21 | `first`, `numpy`, `produced_by`, `region_white`, `second` (+4) |
| morphobricks-normalization | #98 | 10 | 35 / 40 | 81% / 60% | 81% / 60% | 81% / 60% | 81% / 60% | 109 | 8/10 | `dtype`, `exclusion`, `image`, `mask`, `measures` (+9) |
| morphobricks-normalization | #88 | 10 | 544 / 544 | 100% / 2% | 100% / 2% | 100% / 2% | 100% / 2% | 227 | 8/8 | `binning_max`, `binning_min`, `c`, `error`, `exact` (+527) |
| morphobricks-normalization | #8 | 43 | 544 / 544 | 100% / 2% | 100% / 2% | 100% / 2% | 100% / 2% | 142 | 22/42 | `binning_max`, `binning_min`, `c`, `error`, `exact` (+527) |
| CellPatcher | #155 | 112 | 19 / 19 | 100% / 53% | 100% / 53% | 100% / 53% | 100% / 53% | 949 | 37/108 | `empty_region`, `error`, `object_touches_image_border`, `parent_id`, `patch_id` (+4) |
| CellPatcher | #151 | 5 | 0 / 0 | – / – | – / – | – / – | – / – | 274 | 0/4 |  |
| CellPatcher | #127 | 6 | 0 / 0 | – / – | – / – | – / – | – / – | 776 | 0/6 |  |
| CellPatcher | #117 | 91 | 0 / 0 | – / – | – / – | – / – | – / – | 978 | 0/74 |  |
| CellPatcher | #101 | 33 | 6 / 6 | – / 0% | – / 0% | 100% / 17% | 100% / 17% | 809 | 6/31 | `description`, `dtype`, `name`, `note`, `policy` |
| MorphoEmbed | #80 | 160 | 12 / 101 | 80% / 33% | 80% / 33% | 80% / 33% | 80% / 33% | 498 | 1/143 | `subcell_vitb16_bg_mae`, `subcell_vitb16_bg_vit`, `subcell_vitb16_rbg_mae`, `subcell_vitb16_rbg_vit`, `subcell_vitb16_rybg_mae` (+3) |
| MorphoEmbed | #79 | 50 | 2 / 89 | – / 0% | – / 0% | 100% / 50% | 100% / 50% | 376 | 13/49 | `unidino_vits16` |
| MorphoEmbed | #78 | 31 | 1 / 87 | – / 0% | – / 0% | – / 0% | – / 0% | 340 | 0/30 | `morphem_vits16_chammi75` |
| MorphoEmbed | #42 | 3 | 86 / 86 | – / 0% | – / 0% | – / 0% | – / 0% | 23 | 0/3 | `beit3_base_patch16_224_in22k_ft_in1k`, `beit3_base_patch16_224_pt`, `beit_base_patch16_224_in22k_ft_in22k`, `beit_base_patch16_224_in22k_ft_in22k_in1k`, `beit_large_patch16_224_in22k_ft_in22k` (+81) |
| MorphoEmbed | #4 | 97 | 86 / 86 | – / 0% | – / 0% | – / 0% | – / 0% | 235 | 0/94 | `beit3_base_patch16_224_in22k_ft_in1k`, `beit3_base_patch16_224_pt`, `beit_base_patch16_224_in22k_ft_in22k`, `beit_base_patch16_224_in22k_ft_in22k_in1k`, `beit_large_patch16_224_in22k_ft_in22k` (+81) |
| MorphoEmbed | #1 | 107 | 2 / 2 | – / 0% | – / 0% | – / 0% | – / 0% | 208 | 0/107 | `dinov2_vitb14_reg4`, `dinov2_vits14_reg4` |
| MorphoObjects | #61 | 3 | 14 / 44 | – / 0% | – / 0% | – / 0% | – / 0% | 110 | 0/3 | `integrated_intensity`, `integrated_intensity_edge`, `lower_quartile_intensity`, `mad_intensity`, `max_intensity` (+9) |
| MorphoObjects | #58 | 88 | 44 / 44 | 100% / 36% | 100% / 36% | 100% / 52% | 100% / 52% | 258 | 7/88 | `convex_area`, `eccentricity`, `lower_quartile_intensity`, `mad_intensity`, `major_axis_length` (+16) |
| MorphoObjects | #8 | 60 | 43 / 75 | 90% / 40% | 90% / 44% | 90% / 44% | 90% / 44% | 156 | 53/58 | `Field`, `MeasureObjectIntensity`, `MeasureObjectSizeShape`, `Objects`, `calculate_advanced` (+19) |
| MorphoObjects | #5 | 116 | 47 / 56 | 89% / 53% | 90% / 60% | 90% / 60% | 90% / 60% | 188 | 95/107 | `Blobs`, `MeasureObjectSizeShape`, `Shapes`, `calculate_advanced`, `calculate_zernikes` (+14) |
| MorphoObjects | #2 | 122 | 31 / 31 | 100% / 26% | 100% / 26% | 100% / 26% | 100% / 26% | 177 | 101/122 | `Cells`, `MeasureObjectIntensity`, `MeasureObjectSizeShape`, `MitoInstances`, `Nuclei` (+18) |
| MorphoRelate | #297 | 2 | 2 / 6 | – / 0% | – / 0% | – / 0% | – / 0% | 4 | 0/2 | `masks_fit_image`, `masks_why` |
| MorphoRelate | #290 | 8 | 1 / 1 | – / 0% | – / 0% | – / 0% | – / 0% | 206 | 0/8 | `recorded_from` |
| MorphoRelate | #243 | 53 | 6 / 6 | 100% / 17% | 100% / 17% | 100% / 17% | 100% / 17% | 996 | 14/50 | `description`, `dtype`, `mask`, `note`, `policy` |
| MorphoRelate | #219 | 51 | 0 / 0 | – / – | – / – | – / – | – / – | 1095 | 0/48 |  |
| MorphoRelate | #218 | 84 | 8 / 15 | – / 0% | – / 0% | – / 0% | 100% / 12% | 605 | 67/74 | `column`, `dataset`, `n`, `numpy`, `python` (+2) |
| MorphoRelate | #214 | 18 | 1 / 5 | – / 0% | 100% / 100% | 50% / 100% | 50% / 100% | 804 | 4/17 |  |
| MorphoRelate | #211 | 292 | 3 / 15 | – / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 1128 | 0/139 | `python`, `recorded_from`, `value` |
| MorphoRelate | #199 | 40 | 0 / 0 | – / – | – / – | – / – | – / – | 1331 | 0/40 |  |
| MorphoRelate | #194 | 5 | 4 / 4 | – / 0% | – / 0% | – / 0% | – / 0% | 14 | 0/5 | `condition_is_standin`, `dataset`, `source_condition`, `why` |
| MorphoRelate | #186 | 41 | 0 / 1 | – / – | – / – | – / – | – / – | 826 | 0/41 |  |
| MorphoRelate | #182 | 258 | 0 / 1 | – / – | – / – | – / – | – / – | 1077 | 0/255 |  |
| MorphoRelate | #172 | 121 | 41 / 43 | 83% / 12% | 86% / 15% | 86% / 15% | 86% / 15% | 781 | 113/121 | `Cells`, `Cells_er`, `Cells_er_reg`, `Cells_reg`, `Cytoplasm` (+30) |
| MorphoRelate | #168 | 40 | 53 / 77 | 0% / 0% | 60% / 6% | 60% / 17% | 60% / 17% | 965 | 37/38 | `MeasureColocalization`, `MeasureObjectIntensity`, `MeasureObjectIntensityDistribution`, `MeasureObjectSizeShape`, `analysis` (+39) |
| MorphoRelate | #167 | 79 | 29 / 62 | 0% / 0% | 60% / 10% | 56% / 17% | 56% / 17% | 1132 | 58/77 | `MeasureColocalization`, `MeasureObjectIntensity`, `MeasureObjectIntensityDistribution`, `MeasureObjectSizeShape`, `arrays_sha256` (+19) |
| MorphoRelate | #166 | 57 | 22 / 72 | 100% / 9% | 56% / 23% | 50% / 23% | 50% / 23% | 958 | 44/50 | `MeasureColocalization`, `MeasureObjectIntensity`, `MeasureObjectIntensityDistribution`, `MeasureObjectSizeShape`, `border` (+12) |
| MorphoRelate | #165 | 40 | 35 / 74 | 100% / 3% | 50% / 3% | 25% / 9% | 25% / 9% | 673 | 25/32 | `assessed`, `cluster`, `cluster_size`, `clusters`, `column` (+27) |
| MorphoRelate | #163 | 59 | 0 / 0 | – / – | – / – | – / – | – / – | 817 | 0/55 |  |
| MorphoRelate | #159 | 7 | 30 / 52 | – / 0% | – / 0% | – / 0% | 43% / 10% | 560 | 7/7 | `Cells_pmask`, `Cells_pmask_reg`, `Cells_reg`, `Cytoplasm_pmask`, `Cytoplasm_pmask_reg` (+22) |
| MorphoRelate | #158 | 46 | 2 / 11 | – / 0% | – / 0% | – / 0% | – / 0% | 867 | 0/45 | `default_keys`, `recorded_from` |
| MorphoRelate | #156 | 12 | 0 / 1 | – / – | – / – | – / – | – / – | 648 | 0/12 |  |
| MorphoFeature | #297 | 224 | 39 / 79 | 68% / 38% | 71% / 51% | 61% / 51% | 63% / 56% | 1379 | 47/170 | `bounds`, `cellpatcher`, `commit`, `empty_region`, `extent` (+12) |
| MorphoFeature | #270 | 102 | 4 / 6 | – / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 767 | 0/83 | `commit`, `git_blob`, `ref`, `sha256` |
| MorphoFeature | #255 | 38 | 4 / 44 | – / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 495 | 0/37 | `cellpatcher`, `commit`, `morphorelate_version`, `ref` |
| MorphoFeature | #242 | 4 | 4 / 44 | – / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 505 | 0/4 | `cellpatcher`, `commit`, `morphorelate_version`, `ref` |
| MorphoFeature | #236 | 253 | 40 / 40 | 100% / 12% | 100% / 15% | 100% / 15% | 100% / 15% | 1301 | 87/225 | `Eosin__Cells__linearity_mean`, `Eosin__Cells__ridge_support_mean`, `Eosin__tiles__linearity_mean`, `Eosin__tiles__ridge_support_mean`, `Hematoxylin__Cells__linearity_mean` (+29) |
| MorphoFeature | #221 | 24 | 6 / 47 | 0% / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 650 | 0/24 | `cellpatcher`, `commit`, `git_blob`, `morphorelate_version`, `ref` (+1) |
| MorphoFeature | #219 | 22 | 6 / 8 | – / 0% | – / 0% | – / 0% | 100% / 17% | 723 | 4/21 | `cellpatcher`, `commit`, `git_blob`, `ref`, `sha256` |
| MorphoFeature | #207 | 69 | 13 / 53 | 33% / 8% | 20% / 8% | 27% / 23% | 27% / 23% | 544 | 3/47 | `cellpatcher`, `commit`, `description`, `dtype`, `git_blob` (+5) |
| MorphoFeature | #201 | 23 | 7 / 48 | 0% / 0% | 0% / 0% | 0% / 0% | 8% / 14% | 876 | 2/22 | `cellpatcher`, `commit`, `git_blob`, `morphorelate_version`, `ref` (+1) |
| MorphoFeature | #161 | 8 | 5 / 44 | – / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 55 | 0/6 | `cellpatcher`, `commit`, `morphorelate_version`, `repository`, `tag` |
| MorphoFeature | #124 | 137 | 6 / 6 | 100% / 17% | 100% / 17% | 100% / 17% | 100% / 17% | 257 | 7/137 | `git_blob`, `path`, `ref`, `repository`, `sha256` |
| MorphoFeature | #6 | 131 | 29 / 29 | 100% / 34% | 100% / 34% | 100% / 34% | 100% / 34% | 250 | 14/131 | `calibrated`, `calibration_mode`, `channel`, `channel_a`, `channel_b` (+14) |
| MorphoCoverage | #735 | 22 | 13 / 13 | 100% / 8% | 100% / 8% | 100% / 8% | 100% / 8% | 1114 | 20/21 | `coverage_log`, `delta`, `n_treated`, `permutation_log`, `s_control` (+7) |
| MorphoCoverage | #713 | 18 | 3 / 17 | 50% / 33% | 50% / 33% | 50% / 33% | 11% / 33% | 1829 | 5/18 | `absent`, `results` |
| MorphoCoverage | #685 | 32 | 88 / 185 | 0% / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 1008 | 0/28 | `anyio`, `argcomplete`, `ast_serialize`, `attrs`, `beautifulsoup4` (+83) |
| MorphoCoverage | #681 | 107 | 70 / 152 | 8% / 3% | 10% / 4% | 10% / 4% | 10% / 4% | 1060 | 67/99 | `allowance_changes_p`, `asttokens`, `attrs`, `cell_observed_sums`, `comm` (+62) |
| MorphoCoverage | #680 | 80 | 153 / 153 | 100% / 3% | 100% / 5% | 100% / 12% | 100% / 21% | 1838 | 47/80 | `BLIS_NUM_THREADS`, `MKL_NUM_THREADS`, `NUMEXPR_NUM_THREADS`, `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` (+116) |
| MorphoCoverage | #679 | 13 | 138 / 138 | – / 0% | 100% / 6% | 100% / 11% | 100% / 21% | 538 | 11/12 | `BLIS_NUM_THREADS`, `MKL_NUM_THREADS`, `NUMEXPR_NUM_THREADS`, `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` (+104) |
| MorphoCoverage | #669 | 44 | 17 / 17 | – / 0% | 100% / 12% | 100% / 18% | 100% / 18% | 1094 | 28/39 | `after`, `before`, `column`, `dataset`, `datasets` (+9) |
| MorphoCoverage | #632 | 39 | 50 / 52 | 100% / 14% | 100% / 14% | 100% / 14% | 100% / 14% | 177 | 34/39 | `Cells__area`, `THBS5_SiCol6a1`, `THBS5_SiNC`, `VEC_SiCol6a1`, `VEC_SiNC` (+38) |
| MorphoCoverage | #630 | 97 | 15 / 41 | 67% / 40% | 55% / 40% | 55% / 40% | 55% / 40% | 914 | 39/92 | `DrugA`, `DrugB`, `DrugC`, `cellpatcher`, `morphofeature_commit` (+4) |
| MorphoCoverage | #625 | 62 | 10 / 19 | 20% / 10% | 20% / 10% | 20% / 10% | 20% / 10% | 626 | 47/59 | `absent`, `at`, `checks`, `error`, `match` (+4) |
| MorphoCoverage | #619 | 4 | 10 / 19 | 0% / 0% | 0% / 0% | 0% / 0% | 25% / 10% | 289 | 4/4 | `absent`, `at`, `checks`, `error`, `match` (+4) |
| MorphoCoverage | #406 | 87 | 4 / 49 | 12% / 25% | 8% / 25% | 8% / 50% | 5% / 50% | 1468 | 6/78 | `null_rate`, `uninformative` |
| MorphoCoverage | #380 | 420 | 55 / 130 | 29% / 42% | 33% / 51% | 32% / 51% | 32% / 51% | 2673 | 297/394 | `DINO1`, `absent`, `area`, `at`, `checks` (+22) |
| MorphoCoverage | #379 | 197 | 16 / 104 | 13% / 50% | 11% / 50% | 13% / 62% | 13% / 62% | 1465 | 138/185 | `absent`, `checks`, `dataset`, `full`, `results` (+1) |
| MorphoCoverage | #378 | 576 | 127 / 183 | 62% / 44% | 63% / 46% | 60% / 49% | 59% / 50% | 2546 | 426/541 | `DINO1`, `DINO2`, `absent`, `area`, `at` (+59) |
| MorphoCoverage | #376 | 471 | 10 / 10 | 100% / 40% | 100% / 40% | 100% / 40% | 100% / 40% | 2202 | 134/447 | `design`, `package`, `se`, `shift`, `size_weighted` (+1) |
| MorphoCoverage | #66 | 17 | 39 / 39 | 100% / 8% | 100% / 8% | 100% / 8% | 100% / 10% | 1167 | 6/17 | `bundle_evidence_mean`, `entropy_mean`, `image_file`, `image_path`, `linearity_mean` (+30) |
| MorphoCoverage | #53 | 217 | 38 / 233 | 14% / 37% | 12% / 40% | 11% / 40% | 11% / 40% | 1540 | 184/211 | `balanced`, `balanced_norm`, `d_pooled`, `d_pooled_norm`, `delta` (+18) |
| MorphoCoverage | #52 | 568 | 3 / 25 | 14% / 100% | 14% / 100% | 14% / 100% | 13% / 100% | 1753 | 43/533 |  |
| MorphoCoverage | #51 | 408 | 96 / 206 | 49% / 88% | 47% / 88% | 47% / 88% | 45% / 88% | 1600 | 272/381 | `IQR`, `SD`, `candidate`, `candidates`, `development_effort` (+7) |
