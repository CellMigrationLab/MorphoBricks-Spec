# History validation

100 merged pull requests. Truth sources: `registers,csv` (definition-version changes, columns of regenerated golden tables whose values changed, keys of golden JSON whose leaves changed); precision counts predictions inside the universe of names those files hold. Depth = how many caller steps from a changed scope. A dash: nothing to count (no truth, or no prediction in the universe).

## Totals

| Depth | TP | FP | FN | Precision (micro) | Recall (micro) | Precision (macro) | Recall (macro) | PRs with every changed output predicted | PRs with any hit |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 604 | 1010 | 2467 | 37% | 20% | 55% | 40% | 10 | 34 |
| 1 | 792 | 1525 | 2279 | 34% | 26% | 55% | 46% | 11 | 39 |
| 2 | 813 | 1616 | 2258 | 34% | 26% | 54% | 49% | 11 | 40 |
| 3 | 814 | 1660 | 2257 | 33% | 26% | 55% | 49% | 11 | 41 |
| all | 818 | 1673 | 2253 | 33% | 27% | 56% | 50% | 11 | 42 |

Localization (changed outputs -> their producers -> every scope those reach): 2310 of 7689 changed scopes found (30%); 42 of 100 pull requests have at least one.

## Per pull request

| Brick | PR | Changed scopes | Truth (changed / universe) | d=0 P / R | d=1 P / R | d=2 P / R | all P / R | Affected scopes (all) | Localization | Missed (depth all) |
|---|---|---|---|---|---|---|---|---|---|---|
| fiberfeatures | #365 | 8 | 20 / 138 | 18% / 100% | 18% / 100% | 17% / 100% | 17% / 100% | 1016 | 4/8 |  |
| fiberfeatures | #364 | 15 | 130 / 209 | – / 0% | 33% / 9% | 33% / 9% | 33% / 9% | 556 | 11/15 | `analysis_mask_id`, `bundle_dominant_fraction`, `bundle_evidence_mean`, `bundle_evidence_q10`, `bundle_evidence_q50` (+113) |
| fiberfeatures | #357 | 33 | 25 / 138 | 22% / 100% | 22% / 100% | 22% / 100% | 22% / 100% | 1154 | 12/33 |  |
| fiberfeatures | #356 | 13 | 90 / 159 | 75% / 86% | 75% / 86% | 66% / 86% | 66% / 86% | 992 | 8/13 | `bundle_dominant_fraction`, `bundle_mesh_ratio_mean`, `center_bundle_mean`, `center_mesh_mean`, `center_persistence_mean` (+8) |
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
| fiberfeatures | #127 | 53 | 8 / 151 | 0% / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 414 | 0/44 | `pixel_category_bundles_fraction`, `pixel_category_coarse_weak_fraction`, `pixel_category_finest_weak_fraction`, `pixel_category_network_1_fraction`, `pixel_category_network_2_fraction` (+3) |
| fiberfeatures | #117 | 60 | 1 / 113 | 1% / 100% | 1% / 100% | 1% / 100% | 1% / 100% | 472 | 7/57 |  |
| fiberfeatures | #116 | 52 | 0 / 0 | – / – | – / – | – / – | – / – | 228 | 0/36 |  |
| fiberfeatures | #70 | 29 | 0 / 0 | – / – | – / – | – / – | – / – | 184 | 0/21 |  |
| morphobricks-preprocessing | #612 | 43 | 0 / 0 | – / – | – / – | – / – | – / – | 2076 | 0/43 |  |
| morphobricks-preprocessing | #605 | 49 | 0 / 0 | – / – | – / – | – / – | – / – | 1269 | 0/49 |  |
| morphobricks-preprocessing | #260 | 142 | 0 / 0 | – / – | – / – | – / – | – / – | 988 | 0/104 |  |
| morphobricks-normalization | #140 | 24 | 0 / 0 | – / – | – / – | – / – | – / – | 92 | 0/22 |  |
| morphobricks-normalization | #138 | 20 | 0 / 0 | – / – | – / – | – / – | – / – | 428 | 0/18 |  |
| morphobricks-normalization | #137 | 27 | 0 / 0 | – / – | – / – | – / – | – / – | 567 | 0/27 |  |
| morphobricks-normalization | #125 | 125 | 552 / 552 | 100% / 2% | 100% / 2% | 100% / 2% | 100% / 2% | 330 | 5/92 | `Histogram_BinningMax_ACTIN`, `Histogram_BinningMax_DNA`, `Histogram_BinningMin_ACTIN`, `Histogram_BinningMin_DNA`, `Histogram_Count_ACTIN_00000` (+534) |
| morphobricks-normalization | #104 | 19 | 0 / 0 | – / – | – / – | – / – | – / – | 308 | 0/17 |  |
| morphobricks-normalization | #102 | 22 | 0 / 0 | – / – | – / – | – / – | – / – | 66 | 0/21 |  |
| morphobricks-normalization | #98 | 10 | 0 / 0 | – / – | – / – | – / – | – / – | 109 | 0/10 |  |
| morphobricks-normalization | #88 | 10 | 532 / 532 | 100% / 2% | 100% / 2% | 100% / 2% | 100% / 2% | 227 | 8/8 | `binning_max`, `binning_min`, `c`, `histogram_bin_00000`, `histogram_bin_00001` (+515) |
| morphobricks-normalization | #8 | 43 | 532 / 532 | 100% / 2% | 100% / 2% | 100% / 2% | 100% / 2% | 142 | 22/42 | `binning_max`, `binning_min`, `c`, `histogram_bin_00000`, `histogram_bin_00001` (+515) |
| CellPatcher | #155 | 112 | 0 / 0 | – / – | – / – | – / – | – / – | 949 | 0/108 |  |
| CellPatcher | #151 | 5 | 0 / 0 | – / – | – / – | – / – | – / – | 274 | 0/4 |  |
| CellPatcher | #127 | 6 | 0 / 0 | – / – | – / – | – / – | – / – | 776 | 0/6 |  |
| CellPatcher | #117 | 91 | 0 / 0 | – / – | – / – | – / – | – / – | 978 | 0/74 |  |
| CellPatcher | #101 | 33 | 0 / 0 | – / – | – / – | – / – | – / – | 809 | 0/31 |  |
| MorphoEmbed | #80 | 160 | 12 / 101 | 80% / 33% | 80% / 33% | 80% / 33% | 80% / 33% | 498 | 1/143 | `subcell_vitb16_bg_mae`, `subcell_vitb16_bg_vit`, `subcell_vitb16_rbg_mae`, `subcell_vitb16_rbg_vit`, `subcell_vitb16_rybg_mae` (+3) |
| MorphoEmbed | #79 | 50 | 2 / 89 | – / 0% | – / 0% | 100% / 50% | 100% / 50% | 376 | 13/49 | `unidino_vits16` |
| MorphoEmbed | #78 | 31 | 1 / 87 | – / 0% | – / 0% | – / 0% | – / 0% | 340 | 0/30 | `morphem_vits16_chammi75` |
| MorphoEmbed | #42 | 3 | 86 / 86 | – / 0% | – / 0% | – / 0% | – / 0% | 23 | 0/3 | `beit3_base_patch16_224_in22k_ft_in1k`, `beit3_base_patch16_224_pt`, `beit_base_patch16_224_in22k_ft_in22k`, `beit_base_patch16_224_in22k_ft_in22k_in1k`, `beit_large_patch16_224_in22k_ft_in22k` (+81) |
| MorphoEmbed | #4 | 97 | 86 / 86 | – / 0% | – / 0% | – / 0% | – / 0% | 235 | 0/94 | `beit3_base_patch16_224_in22k_ft_in1k`, `beit3_base_patch16_224_pt`, `beit_base_patch16_224_in22k_ft_in22k`, `beit_base_patch16_224_in22k_ft_in22k_in1k`, `beit_large_patch16_224_in22k_ft_in22k` (+81) |
| MorphoEmbed | #1 | 107 | 2 / 2 | – / 0% | – / 0% | – / 0% | – / 0% | 208 | 0/107 | `dinov2_vitb14_reg4`, `dinov2_vits14_reg4` |
| MorphoObjects | #61 | 3 | 14 / 44 | – / 0% | – / 0% | – / 0% | – / 0% | 110 | 0/3 | `integrated_intensity`, `integrated_intensity_edge`, `lower_quartile_intensity`, `mad_intensity`, `max_intensity` (+9) |
| MorphoObjects | #58 | 88 | 44 / 44 | 100% / 36% | 100% / 36% | 100% / 52% | 100% / 52% | 258 | 7/88 | `convex_area`, `eccentricity`, `lower_quartile_intensity`, `mad_intensity`, `major_axis_length` (+16) |
| MorphoObjects | #8 | 60 | 23 / 50 | 90% / 74% | 90% / 83% | 90% / 83% | 90% / 83% | 156 | 53/58 | `channel`, `feature`, `module`, `value` |
| MorphoObjects | #5 | 116 | 28 / 33 | 89% / 86% | 89% / 89% | 89% / 89% | 89% / 89% | 188 | 95/107 | `feature`, `module`, `value` |
| MorphoObjects | #2 | 122 | 11 / 11 | 100% / 55% | 100% / 55% | 100% / 55% | 100% / 55% | 177 | 101/122 | `feature`, `integrated_intensity`, `mean_intensity`, `module`, `value` |
| MorphoRelate | #297 | 2 | 0 / 0 | – / – | – / – | – / – | – / – | 4 | 0/2 |  |
| MorphoRelate | #290 | 8 | 0 / 0 | – / – | – / – | – / – | – / – | 206 | 0/8 |  |
| MorphoRelate | #243 | 53 | 0 / 0 | – / – | – / – | – / – | – / – | 996 | 0/50 |  |
| MorphoRelate | #219 | 51 | 0 / 0 | – / – | – / – | – / – | – / – | 1095 | 0/48 |  |
| MorphoRelate | #218 | 84 | 5 / 5 | – / 0% | – / 0% | – / 0% | 100% / 20% | 605 | 67/74 | `column`, `dataset`, `n`, `reason` |
| MorphoRelate | #214 | 18 | 1 / 5 | – / 0% | 100% / 100% | 50% / 100% | 50% / 100% | 804 | 4/17 |  |
| MorphoRelate | #211 | 292 | 1 / 4 | – / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 1128 | 0/139 | `value` |
| MorphoRelate | #199 | 40 | 0 / 0 | – / – | – / – | – / – | – / – | 1331 | 0/40 |  |
| MorphoRelate | #194 | 5 | 0 / 0 | – / – | – / – | – / – | – / – | 14 | 0/5 |  |
| MorphoRelate | #186 | 41 | 0 / 0 | – / – | – / – | – / – | – / – | 826 | 0/41 |  |
| MorphoRelate | #182 | 258 | 0 / 0 | – / – | – / – | – / – | – / – | 1077 | 0/255 |  |
| MorphoRelate | #172 | 121 | 0 / 0 | – / – | – / – | – / – | – / – | 781 | 0/121 |  |
| MorphoRelate | #168 | 40 | 43 / 46 | – / 0% | 100% / 7% | 100% / 16% | 100% / 16% | 965 | 37/38 | `analysis`, `cells`, `cells_complete`, `cluster`, `cluster_size` (+31) |
| MorphoRelate | #167 | 79 | 11 / 11 | – / 0% | 100% / 27% | 100% / 27% | 100% / 27% | 1132 | 58/77 | `column`, `dataset`, `feature`, `mode`, `module` (+3) |
| MorphoRelate | #166 | 57 | 11 / 26 | – / 0% | 75% / 27% | 75% / 27% | 75% / 27% | 958 | 24/50 | `column`, `dataset`, `max_undefined_rate`, `median_undefined_rate`, `n` (+3) |
| MorphoRelate | #165 | 40 | 27 / 60 | 100% / 4% | 50% / 4% | 27% / 11% | 27% / 11% | 673 | 25/32 | `assessed`, `cluster`, `cluster_size`, `clusters`, `column` (+19) |
| MorphoRelate | #163 | 59 | 0 / 0 | – / – | – / – | – / – | – / – | 817 | 0/55 |  |
| MorphoRelate | #159 | 7 | 11 / 11 | – / 0% | – / 0% | – / 0% | 100% / 27% | 560 | 7/7 | `column`, `dataset`, `feature`, `mode`, `module` (+3) |
| MorphoRelate | #158 | 46 | 0 / 0 | – / – | – / – | – / – | – / – | 867 | 0/45 |  |
| MorphoRelate | #156 | 12 | 0 / 0 | – / – | – / – | – / – | – / – | 648 | 0/12 |  |
| MorphoFeature | #297 | 224 | 0 / 0 | – / – | – / – | – / – | – / – | 1379 | 0/170 |  |
| MorphoFeature | #270 | 102 | 0 / 0 | – / – | – / – | – / – | – / – | 767 | 0/83 |  |
| MorphoFeature | #255 | 38 | 0 / 0 | – / – | – / – | – / – | – / – | 495 | 0/37 |  |
| MorphoFeature | #242 | 4 | 0 / 0 | – / – | – / – | – / – | – / – | 505 | 0/4 |  |
| MorphoFeature | #236 | 253 | 0 / 0 | – / – | – / – | – / – | – / – | 1301 | 0/225 |  |
| MorphoFeature | #221 | 24 | 0 / 0 | – / – | – / – | – / – | – / – | 650 | 0/24 |  |
| MorphoFeature | #219 | 22 | 0 / 0 | – / – | – / – | – / – | – / – | 723 | 0/21 |  |
| MorphoFeature | #207 | 69 | 0 / 0 | – / – | – / – | – / – | – / – | 544 | 0/47 |  |
| MorphoFeature | #201 | 23 | 0 / 0 | – / – | – / – | – / – | – / – | 876 | 0/22 |  |
| MorphoFeature | #161 | 8 | 0 / 0 | – / – | – / – | – / – | – / – | 55 | 0/6 |  |
| MorphoFeature | #124 | 137 | 0 / 0 | – / – | – / – | – / – | – / – | 257 | 0/137 |  |
| MorphoFeature | #6 | 131 | 0 / 0 | – / – | – / – | – / – | – / – | 250 | 0/131 |  |
| MorphoCoverage | #735 | 22 | 13 / 13 | 100% / 8% | 100% / 8% | 100% / 8% | 100% / 8% | 1114 | 20/21 | `coverage_log`, `delta`, `n_treated`, `permutation_log`, `s_control` (+7) |
| MorphoCoverage | #713 | 18 | 0 / 0 | – / – | – / – | – / – | – / – | 1829 | 0/18 |  |
| MorphoCoverage | #685 | 32 | 0 / 0 | – / – | – / – | – / – | – / – | 1008 | 0/28 |  |
| MorphoCoverage | #681 | 107 | 0 / 0 | – / – | – / – | – / – | – / – | 1060 | 0/99 |  |
| MorphoCoverage | #680 | 80 | 0 / 0 | – / – | – / – | – / – | – / – | 1838 | 0/80 |  |
| MorphoCoverage | #679 | 13 | 0 / 0 | – / – | – / – | – / – | – / – | 538 | 0/12 |  |
| MorphoCoverage | #669 | 44 | 0 / 0 | – / – | – / – | – / – | – / – | 1094 | 0/39 |  |
| MorphoCoverage | #632 | 39 | 16 / 16 | 100% / 12% | 100% / 12% | 100% / 12% | 100% / 12% | 177 | 2/39 | `Cells__area`, `biological_repeat`, `condition`, `condition_id`, `detail` (+9) |
| MorphoCoverage | #630 | 97 | 0 / 0 | – / – | – / – | – / – | – / – | 914 | 0/92 |  |
| MorphoCoverage | #625 | 62 | 0 / 0 | – / – | – / – | – / – | – / – | 626 | 0/59 |  |
| MorphoCoverage | #619 | 4 | 0 / 0 | – / – | – / – | – / – | – / – | 289 | 0/4 |  |
| MorphoCoverage | #406 | 87 | 4 / 49 | 12% / 25% | 8% / 25% | 8% / 50% | 5% / 50% | 1468 | 6/78 | `null_rate`, `uninformative` |
| MorphoCoverage | #380 | 420 | 31 / 83 | 29% / 52% | 30% / 55% | 29% / 55% | 28% / 55% | 2673 | 287/394 | `area`, `d0`, `d1`, `d2`, `d3` (+9) |
| MorphoCoverage | #379 | 197 | 7 / 62 | 6% / 43% | 6% / 43% | 9% / 71% | 9% / 71% | 1465 | 49/185 | `dataset`, `scope` |
| MorphoCoverage | #378 | 576 | 68 / 123 | 44% / 38% | 45% / 40% | 41% / 41% | 39% / 41% | 2546 | 404/541 | `area`, `batch`, `between_share`, `between_wells`, `count` (+35) |
| MorphoCoverage | #376 | 471 | 10 / 10 | 100% / 40% | 100% / 40% | 100% / 40% | 100% / 40% | 2202 | 134/447 | `design`, `package`, `se`, `shift`, `size_weighted` (+1) |
| MorphoCoverage | #66 | 17 | 39 / 39 | 100% / 8% | 100% / 8% | 100% / 8% | 100% / 10% | 1167 | 6/17 | `bundle_evidence_mean`, `entropy_mean`, `image_file`, `image_path`, `linearity_mean` (+30) |
| MorphoCoverage | #53 | 217 | 38 / 233 | 14% / 37% | 12% / 40% | 11% / 40% | 11% / 40% | 1540 | 184/211 | `balanced`, `balanced_norm`, `d_pooled`, `d_pooled_norm`, `delta` (+18) |
| MorphoCoverage | #52 | 568 | 3 / 25 | 14% / 100% | 14% / 100% | 14% / 100% | 13% / 100% | 1753 | 43/533 |  |
| MorphoCoverage | #51 | 408 | 96 / 206 | 49% / 88% | 47% / 88% | 47% / 88% | 45% / 88% | 1600 | 272/381 | `IQR`, `SD`, `candidate`, `candidates`, `development_effort` (+7) |
