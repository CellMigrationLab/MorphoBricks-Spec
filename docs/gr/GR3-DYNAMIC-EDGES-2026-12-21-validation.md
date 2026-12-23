# History validation

100 merged pull requests, with the dynamic edges. Truth sources: `registers,csv` (definition-version changes; columns of regenerated golden tables whose values changed); precision counts predictions inside the universe of names those files hold. Depth = how many caller steps from a changed scope. A dash: nothing to count (no truth, or no prediction in the universe). Constants of documentation modules (`(^|_)(glossary|catalogue|catalog)(_|$)`) are neither seeds nor producers.

## Totals

| Depth | TP | FP | FN | Precision (micro) | Recall (micro) | Precision (macro) | Recall (macro) | PRs with every changed output predicted | PRs with any hit |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 307 | 411 | 2764 | 43% | 10% | 59% | 23% | 4 | 24 |
| 1 | 416 | 576 | 2655 | 42% | 14% | 59% | 29% | 5 | 31 |
| 2 | 457 | 688 | 2614 | 40% | 15% | 54% | 34% | 6 | 34 |
| 3 | 462 | 753 | 2609 | 38% | 15% | 53% | 34% | 6 | 34 |
| all | 474 | 774 | 2597 | 38% | 15% | 57% | 36% | 7 | 37 |

Localization (changed outputs -> their producers -> every scope those reach): 1717 of 7483 changed scopes found (23%); 37 of 99 pull requests have at least one.

## Per pull request

| Brick | PR | Changed scopes | Truth (changed / universe) | d=0 P / R | d=1 P / R | d=2 P / R | all P / R | Affected scopes (all) | Localization | Missed (depth all) |
|---|---|---|---|---|---|---|---|---|---|---|
| morphobricks-preprocessing | #612 | 43 | 0 / 0 | – / – | – / – | – / – | – / – | 3281 | 0/43 |  |
| morphobricks-preprocessing | #605 | 49 | 0 / 0 | – / – | – / – | – / – | – / – | 2042 | 0/49 |  |
| morphobricks-preprocessing | #260 | 142 | 0 / 0 | – / – | – / – | – / – | – / – | 1459 | 0/104 |  |
| morphobricks-normalization | #140 | 24 | 0 / 0 | – / – | – / – | – / – | – / – | 93 | 0/22 |  |
| morphobricks-normalization | #138 | 20 | 0 / 0 | – / – | – / – | – / – | – / – | 474 | 0/18 |  |
| morphobricks-normalization | #137 | 27 | 0 / 0 | – / – | – / – | – / – | – / – | 574 | 0/27 |  |
| morphobricks-normalization | #125 | 125 | 552 / 552 | 100% / 2% | 100% / 2% | 100% / 2% | 100% / 2% | 334 | 5/92 | `Histogram_BinningMax_ACTIN`, `Histogram_BinningMax_DNA`, `Histogram_BinningMin_ACTIN`, `Histogram_BinningMin_DNA`, `Histogram_Count_ACTIN_00000` (+534) |
| morphobricks-normalization | #104 | 19 | 0 / 0 | – / – | – / – | – / – | – / – | 351 | 0/17 |  |
| morphobricks-normalization | #102 | 22 | 0 / 0 | – / – | – / – | – / – | – / – | 67 | 0/21 |  |
| morphobricks-normalization | #98 | 10 | 0 / 0 | – / – | – / – | – / – | – / – | 109 | 0/10 |  |
| morphobricks-normalization | #88 | 10 | 532 / 532 | – / 0% | – / 0% | – / 0% | – / 0% | 228 | 0/8 | `bin_count`, `binning_max`, `binning_min`, `biological_repeat`, `bit_depth` (+527) |
| morphobricks-normalization | #8 | 43 | 532 / 532 | – / 0% | – / 0% | – / 0% | – / 0% | 144 | 0/42 | `bin_count`, `binning_max`, `binning_min`, `biological_repeat`, `bit_depth` (+527) |
| CellPatcher | #155 | 113 | 0 / 0 | – / – | – / – | – / – | – / – | 1031 | 0/109 |  |
| CellPatcher | #151 | 5 | 0 / 0 | – / – | – / – | – / – | – / – | 350 | 0/4 |  |
| CellPatcher | #127 | 6 | 0 / 0 | – / – | – / – | – / – | – / – | 881 | 0/6 |  |
| CellPatcher | #117 | 91 | 0 / 0 | – / – | – / – | – / – | – / – | 1028 | 0/74 |  |
| CellPatcher | #101 | 33 | 0 / 0 | – / – | – / – | – / – | – / – | 847 | 0/31 |  |
| MorphoEmbed | #80 | 158 | 12 / 101 | 80% / 33% | 80% / 33% | 80% / 33% | 80% / 33% | 561 | 1/142 | `subcell_vitb16_bg_mae`, `subcell_vitb16_bg_vit`, `subcell_vitb16_rbg_mae`, `subcell_vitb16_rbg_vit`, `subcell_vitb16_rybg_mae` (+3) |
| MorphoEmbed | #79 | 48 | 2 / 89 | – / 0% | – / 0% | 100% / 50% | 100% / 50% | 435 | 17/48 | `unidino_vits16` |
| MorphoEmbed | #78 | 29 | 1 / 87 | – / 0% | – / 0% | – / 0% | – / 0% | 398 | 0/29 | `morphem_vits16_chammi75` |
| MorphoEmbed | #42 | 3 | 86 / 86 | – / 0% | – / 0% | – / 0% | – / 0% | 78 | 0/3 | `beit3_base_patch16_224_in22k_ft_in1k`, `beit3_base_patch16_224_pt`, `beit_base_patch16_224_in22k_ft_in22k`, `beit_base_patch16_224_in22k_ft_in22k_in1k`, `beit_large_patch16_224_in22k_ft_in22k` (+81) |
| MorphoEmbed | #4 | 95 | 86 / 86 | – / 0% | – / 0% | – / 0% | – / 0% | 255 | 0/93 | `beit3_base_patch16_224_in22k_ft_in1k`, `beit3_base_patch16_224_pt`, `beit_base_patch16_224_in22k_ft_in22k`, `beit_base_patch16_224_in22k_ft_in22k_in1k`, `beit_large_patch16_224_in22k_ft_in22k` (+81) |
| MorphoEmbed | #1 | 108 | 2 / 2 | – / 0% | – / 0% | – / 0% | – / 0% | 216 | 0/108 | `dinov2_vitb14_reg4`, `dinov2_vits14_reg4` |
| MorphoObjects | #61 | 3 | 14 / 44 | – / 0% | – / 0% | – / 0% | – / 0% | 160 | 0/3 | `integrated_intensity`, `integrated_intensity_edge`, `lower_quartile_intensity`, `mad_intensity`, `max_intensity` (+9) |
| MorphoObjects | #58 | 88 | 44 / 44 | 100% / 36% | 100% / 36% | 100% / 52% | 100% / 52% | 305 | 6/88 | `convex_area`, `eccentricity`, `lower_quartile_intensity`, `mad_intensity`, `major_axis_length` (+16) |
| MorphoObjects | #8 | 60 | 23 / 50 | 90% / 74% | 90% / 74% | 90% / 74% | 90% / 74% | 172 | 29/58 | `channel`, `feature`, `label_id`, `module`, `object_set` (+1) |
| MorphoObjects | #5 | 116 | 28 / 33 | 88% / 82% | 89% / 89% | 89% / 89% | 89% / 89% | 203 | 59/107 | `feature`, `module`, `value` |
| MorphoObjects | #2 | 123 | 11 / 11 | 100% / 55% | 100% / 55% | 100% / 55% | 100% / 55% | 187 | 46/123 | `feature`, `integrated_intensity`, `mean_intensity`, `module`, `value` |
| MorphoRelate | #297 | 2 | 0 / 0 | – / – | – / – | – / – | – / – | 4 | 0/2 |  |
| MorphoRelate | #290 | 8 | 0 / 0 | – / – | – / – | – / – | – / – | 223 | 0/8 |  |
| MorphoRelate | #243 | 53 | 0 / 0 | – / – | – / – | – / – | – / – | 1251 | 0/50 |  |
| MorphoRelate | #219 | 17 | 0 / 0 | – / – | – / – | – / – | – / – | 1265 | 0/14 |  |
| MorphoRelate | #218 | 84 | 5 / 5 | – / 0% | – / 0% | – / 0% | 100% / 20% | 787 | 67/74 | `column`, `dataset`, `n`, `reason` |
| MorphoRelate | #214 | 15 | 1 / 5 | – / 0% | 100% / 100% | 50% / 100% | 50% / 100% | 767 | 1/14 |  |
| MorphoRelate | #211 | 292 | 1 / 4 | – / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 1292 | 0/139 | `value` |
| MorphoRelate | #199 | 39 | 0 / 0 | – / – | – / – | – / – | – / – | 1276 | 0/39 |  |
| MorphoRelate | #194 | 5 | 0 / 0 | – / – | – / – | – / – | – / – | 14 | 0/5 |  |
| MorphoRelate | #186 | 40 | 0 / 0 | – / – | – / – | – / – | – / – | 1039 | 0/40 |  |
| MorphoRelate | #182 | 258 | 0 / 0 | – / – | – / – | – / – | – / – | 1297 | 0/255 |  |
| MorphoRelate | #172 | 95 | 0 / 0 | – / – | – / – | – / – | – / – | 943 | 0/95 |  |
| MorphoRelate | #168 | 31 | 43 / 46 | – / 0% | 100% / 5% | 100% / 14% | 100% / 16% | 1003 | 29/29 | `analysis`, `cells`, `cells_complete`, `cluster`, `cluster_size` (+31) |
| MorphoRelate | #167 | 72 | 11 / 11 | – / 0% | 100% / 18% | 100% / 27% | 100% / 27% | 1217 | 52/70 | `column`, `dataset`, `feature`, `mode`, `module` (+3) |
| MorphoRelate | #166 | 43 | 11 / 26 | – / 0% | 75% / 27% | 75% / 27% | 75% / 27% | 975 | 14/36 | `column`, `dataset`, `max_undefined_rate`, `median_undefined_rate`, `n` (+3) |
| MorphoRelate | #165 | 26 | 27 / 60 | – / 0% | 0% / 0% | 27% / 11% | 27% / 11% | 762 | 6/22 | `assessed`, `cluster`, `cluster_size`, `clusters`, `column` (+19) |
| MorphoRelate | #163 | 42 | 0 / 0 | – / – | – / – | – / – | – / – | 799 | 0/38 |  |
| MorphoRelate | #159 | 1 | 11 / 11 | – / 0% | – / 0% | – / 0% | 100% / 27% | 684 | 1/1 | `column`, `dataset`, `feature`, `mode`, `module` (+3) |
| MorphoRelate | #158 | 36 | 0 / 0 | – / – | – / – | – / – | – / – | 927 | 0/35 |  |
| MorphoRelate | #156 | 12 | 0 / 0 | – / – | – / – | – / – | – / – | 765 | 0/12 |  |
| MorphoFeature | #297 | 224 | 0 / 0 | – / – | – / – | – / – | – / – | 1489 | 0/170 |  |
| MorphoFeature | #270 | 102 | 0 / 0 | – / – | – / – | – / – | – / – | 910 | 0/83 |  |
| MorphoFeature | #255 | 38 | 0 / 0 | – / – | – / – | – / – | – / – | 774 | 0/37 |  |
| MorphoFeature | #242 | 4 | 0 / 0 | – / – | – / – | – / – | – / – | 658 | 0/4 |  |
| MorphoFeature | #236 | 253 | 0 / 0 | – / – | – / – | – / – | – / – | 1395 | 0/225 |  |
| MorphoFeature | #221 | 24 | 0 / 0 | – / – | – / – | – / – | – / – | 706 | 0/24 |  |
| MorphoFeature | #219 | 22 | 0 / 0 | – / – | – / – | – / – | – / – | 782 | 0/21 |  |
| MorphoFeature | #207 | 69 | 0 / 0 | – / – | – / – | – / – | – / – | 613 | 0/47 |  |
| MorphoFeature | #201 | 23 | 0 / 0 | – / – | – / – | – / – | – / – | 930 | 0/22 |  |
| MorphoFeature | #161 | 8 | 0 / 0 | – / – | – / – | – / – | – / – | 353 | 0/6 |  |
| MorphoFeature | #124 | 137 | 0 / 0 | – / – | – / – | – / – | – / – | 283 | 0/137 |  |
| MorphoFeature | #6 | 132 | 0 / 0 | – / – | – / – | – / – | – / – | 251 | 0/132 |  |
| fiberfeatures | #365 | 6 | 20 / 138 | – / 0% | 67% / 50% | 67% / 50% | 40% / 50% | 1109 | 2/6 | `nematic_combined_bend_mean`, `nematic_combined_bend_q10`, `nematic_combined_bend_q50`, `nematic_combined_bend_q90`, `nematic_combined_bend_std` (+5) |
| fiberfeatures | #364 | 16 | 130 / 209 | – / 0% | 48% / 9% | 48% / 9% | 48% / 9% | 620 | 11/16 | `analysis_mask_id`, `bundle_dominant_fraction`, `bundle_evidence_mean`, `bundle_evidence_q10`, `bundle_evidence_q50` (+113) |
| fiberfeatures | #357 | 29 | 25 / 138 | 38% / 40% | 38% / 40% | 32% / 40% | 29% / 40% | 1143 | 8/29 | `nematic_combined_bend_mean`, `nematic_combined_bend_q10`, `nematic_combined_bend_q50`, `nematic_combined_bend_q90`, `nematic_combined_bend_std` (+10) |
| fiberfeatures | #356 | 12 | 90 / 159 | 92% / 12% | 92% / 12% | 79% / 12% | 80% / 18% | 1086 | 5/12 | `bundle_dominant_fraction`, `bundle_evidence_mean`, `bundle_evidence_q90`, `bundle_evidence_std`, `bundle_map_mean` (+69) |
| fiberfeatures | #352 | 2 | 0 / 138 | – / – | – / – | 0% / – | 0% / – | 787 | 0/2 |  |
| fiberfeatures | #333 | 119 | 69 / 192 | 12% / 7% | 16% / 14% | 21% / 20% | 21% / 20% | 1540 | 52/108 | `analytic_peak`, `axis`, `bend`, `bend_left`, `bend_mean` (+50) |
| fiberfeatures | #331 | 60 | 10 / 123 | 29% / 100% | 21% / 100% | 19% / 100% | 19% / 100% | 1380 | 7/53 |  |
| fiberfeatures | #326 | 1 | 0 / 113 | – / – | – / – | 0% / – | 0% / – | 632 | 0/1 |  |
| fiberfeatures | #314 | 15 | 8 / 8 | – / 0% | – / 0% | – / 0% | – / 0% | 149 | 0/15 | `biological_repeat`, `channel_id`, `condition`, `condition_id`, `position_id` (+3) |
| fiberfeatures | #297 | 1 | 5 / 113 | – / 0% | – / 0% | – / 0% | – / 0% | 7 | 0/1 | `bundle_map_mean`, `bundle_map_q10`, `bundle_map_q50`, `bundle_map_q90`, `bundle_map_std` |
| fiberfeatures | #294 | 3 | 2 / 113 | – / 0% | – / 0% | 10% / 100% | 7% / 100% | 608 | 1/3 |  |
| fiberfeatures | #293 | 31 | 113 / 113 | – / 0% | 100% / 8% | 100% / 8% | 100% / 8% | 470 | 7/27 | `bundle_dominant_fraction`, `bundle_evidence_mean`, `bundle_evidence_q10`, `bundle_evidence_q50`, `bundle_evidence_q90` (+99) |
| fiberfeatures | #273 | 194 | 1 / 200 | 4% / 100% | 4% / 100% | 4% / 100% | 4% / 100% | 667 | 4/60 |  |
| fiberfeatures | #257 | 289 | 26 / 26 | 100% / 19% | 100% / 35% | 100% / 35% | 100% / 42% | 1133 | 138/281 | `analysis_mask_id`, `biological_repeat`, `c`, `channel`, `description_sha256` (+10) |
| fiberfeatures | #241 | 79 | 200 / 200 | 100% / 17% | 100% / 44% | 100% / 52% | 100% / 52% | 985 | 54/77 | `biological_repeat`, `bundle_evidence_mean`, `bundle_evidence_q10`, `bundle_evidence_q50`, `bundle_evidence_q90` (+91) |
| fiberfeatures | #199 | 0 | 3 / 113 | – / 0% | – / 0% | – / 0% | – / 0% | 0 | 0/0 | `channel_colocalized_alignment`, `channel_neighborhood_alignment`, `nematic_order` |
| fiberfeatures | #127 | 52 | 8 / 151 | – / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 478 | 0/43 | `pixel_category_bundles_fraction`, `pixel_category_coarse_weak_fraction`, `pixel_category_finest_weak_fraction`, `pixel_category_network_1_fraction`, `pixel_category_network_2_fraction` (+3) |
| fiberfeatures | #117 | 59 | 1 / 113 | 4% / 100% | 3% / 100% | 3% / 100% | 3% / 100% | 495 | 7/56 |  |
| fiberfeatures | #116 | 52 | 0 / 0 | – / – | – / – | – / – | – / – | 236 | 0/36 |  |
| fiberfeatures | #70 | 29 | 0 / 0 | – / – | – / – | – / – | – / – | 232 | 0/21 |  |
| MorphoCoverage | #735 | 22 | 13 / 13 | 100% / 8% | 100% / 8% | 100% / 8% | 100% / 8% | 1925 | 8/21 | `coverage_log`, `delta`, `n_treated`, `permutation_log`, `s_control` (+7) |
| MorphoCoverage | #713 | 17 | 0 / 0 | – / – | – / – | – / – | – / – | 2365 | 0/17 |  |
| MorphoCoverage | #685 | 32 | 0 / 0 | – / – | – / – | – / – | – / – | 1793 | 0/28 |  |
| MorphoCoverage | #681 | 107 | 0 / 0 | – / – | – / – | – / – | – / – | 1765 | 0/99 |  |
| MorphoCoverage | #680 | 80 | 0 / 0 | – / – | – / – | – / – | – / – | 2371 | 0/80 |  |
| MorphoCoverage | #679 | 13 | 0 / 0 | – / – | – / – | – / – | – / – | 729 | 0/12 |  |
| MorphoCoverage | #669 | 44 | 0 / 0 | – / – | – / – | – / – | – / – | 1993 | 0/39 |  |
| MorphoCoverage | #632 | 39 | 16 / 16 | 100% / 12% | 100% / 12% | 100% / 12% | 100% / 12% | 216 | 2/39 | `Cells__area`, `biological_repeat`, `condition`, `condition_id`, `detail` (+9) |
| MorphoCoverage | #630 | 97 | 0 / 0 | – / – | – / – | – / – | – / – | 1031 | 0/92 |  |
| MorphoCoverage | #625 | 62 | 0 / 0 | – / – | – / – | – / – | – / – | 815 | 0/59 |  |
| MorphoCoverage | #619 | 4 | 0 / 0 | – / – | – / – | – / – | – / – | 458 | 0/4 |  |
| MorphoCoverage | #406 | 87 | 4 / 49 | 20% / 25% | 10% / 25% | 9% / 50% | 9% / 100% | 2010 | 7/78 |  |
| MorphoCoverage | #380 | 418 | 31 / 83 | 31% / 48% | 31% / 52% | 30% / 55% | 29% / 55% | 2867 | 96/392 | `area`, `d0`, `d1`, `d2`, `d3` (+9) |
| MorphoCoverage | #379 | 196 | 7 / 62 | 8% / 43% | 8% / 57% | 9% / 71% | 9% / 71% | 1805 | 54/184 | `dataset`, `scope` |
| MorphoCoverage | #378 | 575 | 68 / 123 | 49% / 38% | 50% / 40% | 44% / 41% | 42% / 41% | 2760 | 305/540 | `area`, `batch`, `between_share`, `between_wells`, `count` (+35) |
| MorphoCoverage | #376 | 469 | 10 / 10 | 100% / 40% | 100% / 40% | 100% / 40% | 100% / 40% | 2408 | 141/445 | `design`, `package`, `se`, `shift`, `size_weighted` (+1) |
| MorphoCoverage | #66 | 17 | 39 / 39 | – / 0% | – / 0% | – / 0% | 100% / 5% | 1343 | 12/17 | `biological_repeat`, `bundle_evidence_mean`, `entropy_mean`, `image_file`, `image_path` (+32) |
| MorphoCoverage | #53 | 217 | 38 / 233 | 14% / 34% | 12% / 37% | 11% / 37% | 11% / 40% | 1664 | 96/211 | `balanced`, `balanced_norm`, `biological_repeat`, `d_pooled`, `d_pooled_norm` (+18) |
| MorphoCoverage | #52 | 568 | 3 / 25 | 14% / 100% | 14% / 100% | 14% / 100% | 14% / 100% | 1876 | 62/533 |  |
| MorphoCoverage | #51 | 408 | 96 / 206 | 48% / 86% | 47% / 86% | 47% / 86% | 45% / 86% | 1702 | 305/381 | `IQR`, `SD`, `candidate`, `candidates`, `development_effort` (+8) |
