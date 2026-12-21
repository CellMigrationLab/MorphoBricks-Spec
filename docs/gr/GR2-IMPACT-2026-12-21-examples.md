# Impact of `79c1ea6c1566`..`7556aea2f8fd` in morphobricks-preprocessing

Changed scopes: 22; scopes that reach them: 2067 (CellPatcher: 73, MorphoCoverage: 2, MorphoFeature: 58, MorphoObjects: 9, MorphoRelate: 46, fiberfeatures: 91, morphobricks-preprocessing: 1788); outputs affected: 37.

## Changed

- `morphobricks_preprocessing.links:FOLLOWED_CODES` (added)
- `morphobricks_preprocessing.links:LinkGuard` (modified)
- `morphobricks_preprocessing.links:LinkGuard.__init__` (modified)
- `morphobricks_preprocessing.links:LinkGuard._below_mount` (added)
- `morphobricks_preprocessing.links:LinkGuard._mount_issues` (modified)
- `morphobricks_preprocessing.links:LinkGuard.claim` (modified)
- `morphobricks_preprocessing.links:LinkGuard.issues` (modified)
- `morphobricks_preprocessing.links:LinkGuard.real` (modified)
- `morphobricks_preprocessing.links:refuse_links` (modified)
- `morphobricks_preprocessing.projection_issues:masks_3d_issue` (modified)
- `morphobricks_preprocessing.report_page_source:_page_from` (modified)
- `morphobricks_preprocessing.report_page_source:_unchanged` (modified)
- `morphobricks_preprocessing.report_page_source:mask_page` (modified)
- `morphobricks_preprocessing.report_page_source:recorded_page_inputs` (modified)
- `morphobricks_preprocessing.run.report_step:refresh_page` (modified)
- `morphobricks_preprocessing.run.report_step:write_run_page` (modified)
- `morphobricks_preprocessing.run_inputs:RunInputs._check_files` (modified)
- `morphobricks_preprocessing.run_inputs_stopped:followed_links` (added)
- `morphobricks_preprocessing.segmentation_handoff:_paired` (modified)
- `morphobricks_preprocessing.unrecorded:_folder_mask_paths` (modified)
- `morphobricks_preprocessing.unrecorded:listed_masks` (modified)
- `morphobricks_preprocessing.unrecorded:unrecorded_files` (modified)

## Outputs affected (nearest first)

| Output | Brick | Distance | Nearest producers |
|---|---|---|---|
| `code:hard_linked_file` | morphobricks-preprocessing | 0 | `morphobricks_preprocessing.links:LinkGuard._mount_issues` |
| `code:link_loop` | morphobricks-preprocessing | 0 | `morphobricks_preprocessing.links:LinkGuard.issues` |
| `code:link_outside_folder` | morphobricks-preprocessing | 0 | `morphobricks_preprocessing.links:LinkGuard.issues` |
| `code:linked_twice` | morphobricks-preprocessing | 0 | `morphobricks_preprocessing.links:LinkGuard.issues` |
| `code:mounted_folder` | morphobricks-preprocessing | 0 | `morphobricks_preprocessing.links:LinkGuard._mount_issues` |
| `code:projection_masks_3d` | morphobricks-preprocessing | 0 | `morphobricks_preprocessing.projection_issues:masks_3d_issue` |
| `code:store_unreadable` | morphobricks-preprocessing | 0 | `morphobricks_preprocessing.links:LinkGuard.issues` |
| `code:ambiguous_mask` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.masks.files:_folder_masks` |
| `code:experiment_not_found` | morphobricks-preprocessing | 2 | `morphobricks_preprocessing.discovery:discover_experiment` |
| `code:masks_unusable` | morphobricks-preprocessing | 2 | `morphobricks_preprocessing.dataset_masks:check_mask_step` |
| `code:no_masks_found` | morphobricks-preprocessing | 2 | `morphobricks_preprocessing.dataset_masks:check_mask_step` |
| `file:.ome.tif` | morphobricks-preprocessing | 3 | `morphobricks_preprocessing.testing:make_clean_run` |
| `file:{}.ome.tif` | morphobricks-preprocessing | 3 | `morphobricks_preprocessing.testing:make_clean_run` |
| `file:{}.tif` | morphobricks-preprocessing | 3 | `morphobricks_preprocessing.testing:make_clean_run` |
| `key:PhysicalSizeX` | morphobricks-preprocessing | 3 | `morphobricks_preprocessing.testing:make_clean_run` |
| `key:PhysicalSizeY` | morphobricks-preprocessing | 3 | `morphobricks_preprocessing.testing:make_clean_run` |
| `key:axes` | morphobricks-preprocessing | 3 | `morphobricks_preprocessing.testing:make_clean_run` |
| `key:design` | morphobricks-preprocessing | 3 | `morphobricks_preprocessing.testing:make_clean_run` |
| `key:pixel_size` | morphobricks-preprocessing | 3 | `morphobricks_preprocessing.testing:make_clean_run` |
| `key:shape` | morphobricks-preprocessing | 3 | `morphobricks_preprocessing.testing:make_clean_run` |
| `key:check` | morphobricks-preprocessing | 4 | `morphobricks_preprocessing.cli:main` |
| `key:masks` | morphobricks-preprocessing | 4 | `morphobricks_preprocessing.cli:main` |
| `key:mode` | morphobricks-preprocessing | 4 | `morphobricks_preprocessing.dataset_run:preprocess_dataset` |
| `key:run` | morphobricks-preprocessing | 4 | `morphobricks_preprocessing.cli:main` |
| `code:R_HETEROGENEOUS_LAYOUT_NOT_ENABLED` | morphobricks-preprocessing | 5 | `morphobricks_preprocessing.consumer_describe:describe_gate` |
| `key:created_masks_folder` | morphobricks-preprocessing | 5 | `morphobricks_preprocessing.dataset_tissue:generate_tissue_masks` |
| `key:describe` | morphobricks-preprocessing | 5 | `morphobricks_preprocessing.cli:_STANDALONE` |
| `key:images` | morphobricks-preprocessing | 5 | `morphobricks_preprocessing.dataset_tissue:generate_tissue_masks` |
| `key:mask_id` | morphobricks-preprocessing | 5 | `morphobricks_preprocessing.dataset_tissue:generate_tissue_masks` |
| `key:masks_folder` | morphobricks-preprocessing | 5 | `morphobricks_preprocessing.dataset_tissue:generate_tissue_masks`, `morphobricks_preprocessing.notebook_cellpose_form:CellposeNotebook.open_form` |
| `key:output_folder` | morphobricks-preprocessing | 5 | `morphobricks_preprocessing.dataset_tissue:generate_tissue_masks` |
| `key:rule` | morphobricks-preprocessing | 5 | `morphobricks_preprocessing.dataset_tissue:generate_tissue_masks` |
| `key:settings` | morphobricks-preprocessing | 5 | `morphobricks_preprocessing.cli:_STANDALONE` |
| `key:overwrite` | morphobricks-preprocessing | 6 | `morphobricks_preprocessing.notebook_cellpose_form:CellposeNotebook.segment_form` |
| `key:preview_image` | morphobricks-preprocessing | 6 | `morphobricks_preprocessing.notebook_cellpose_form:CellposeNotebook.preview_form` |
| `key:preview_time_point` | morphobricks-preprocessing | 6 | `morphobricks_preprocessing.notebook_cellpose_form:CellposeNotebook.preview_form` |
| `key:run_folder` | morphobricks-preprocessing | 6 | `morphobricks_preprocessing.notebook_cellpose_form:CellposeNotebook.open_form` |

# Impact of `8e9ba0cfc418`..`eaa3e081b413` in morphobricks-normalization

Changed scopes: 30; scopes that reach them: 5997 (CellPatcher: 808, MorphoCoverage: 2, MorphoEmbed: 84, MorphoFeature: 560, MorphoObjects: 97, MorphoRelate: 961, fiberfeatures: 659, morphobricks-normalization: 102, morphobricks-preprocessing: 2724); outputs affected: 398.

## Changed

- `morphobricks_normalization.check_texts:FEW_REPEATS` (added)
- `morphobricks_normalization.check_texts:NOT_ABOVE_0` (added)
- `morphobricks_normalization.check_texts:OVERFLOW` (added)
- `morphobricks_normalization.check_texts:SHIFT_ACTION` (modified)
- `morphobricks_normalization.check_texts:few_repeats` (modified)
- `morphobricks_normalization.check_texts:overflowing_repeat_gaps` (removed)
- `morphobricks_normalization.check_texts:overflowing_repeats` (removed)
- `morphobricks_normalization.check_texts:repeat_shift` (modified)
- `morphobricks_normalization.check_texts:unmeasured_repeats` (added)
- `morphobricks_normalization.check_texts:zero_spread_repeats` (removed)
- `morphobricks_normalization.checks:MIN_REPEATS_JUDGED` (removed)
- `morphobricks_normalization.checks:_channel_ids` (removed)
- `morphobricks_normalization.checks:_image_outliers` (modified)
- `morphobricks_normalization.checks:_repeat_shifts` (modified)
- `morphobricks_normalization.checks:_repeat_values` (removed)
- `morphobricks_normalization.checks:_value` (removed)
- `morphobricks_normalization.intensity_settings:IntensityCheckSettings` (modified)
- `morphobricks_normalization.intensity_settings:IntensityCheckSettings.__post_init__` (modified)
- `morphobricks_normalization.intensity_settings:IntensityCheckSettings.to_dict` (modified)
- `morphobricks_normalization.intensity_settings:_KEYS` (modified)
- `morphobricks_normalization.repeat_comparison:<module>` (added)
- `morphobricks_normalization.repeat_comparison:MIN_REPEATS_JUDGED` (added)
- `morphobricks_normalization.repeat_comparison:ROUNDING` (added)
- `morphobricks_normalization.repeat_comparison:RepeatComparison` (added)
- `morphobricks_normalization.repeat_comparison:RepeatComparison.reaches` (added)
- `morphobricks_normalization.repeat_comparison:_comparison` (added)
- `morphobricks_normalization.repeat_comparison:_repeat_values` (added)
- `morphobricks_normalization.repeat_comparison:channel_ids` (added)
- `morphobricks_normalization.repeat_comparison:compare_repeats` (added)
- `morphobricks_normalization.repeat_comparison:summary_value` (added)

## Outputs affected (nearest first)

| Output | Brick | Distance | Nearest producers |
|---|---|---|---|
| `code:info` | morphobricks-normalization | 0 | `morphobricks_normalization.check_texts:few_repeats`, `morphobricks_normalization.check_texts:unmeasured_repeats` |
| `code:warning` | morphobricks-normalization | 0 | `morphobricks_normalization.check_texts:repeat_shift`, `morphobricks_normalization.checks:_outlier` |
| `key:library_version` | morphobricks-normalization, morphobricks-preprocessing | 0 | `morphobricks_normalization.intensity_settings:IntensityCheckSettings.to_dict`, `morphobricks_normalization.intensity_settings:IntensityCheckSettings.from_dict`, `morphobricks_preprocessing.manifest_closed:normalization_misfit` |
| `key:min_images` | morphobricks-normalization, morphobricks-preprocessing | 0 | `morphobricks_normalization.intensity_settings:IntensityCheckSettings.to_dict`, `morphobricks_normalization.intensity_settings:IntensityCheckSettings.from_dict`, `morphobricks_preprocessing.manifest_closed:normalization_misfit` |
| `key:outlier_limit` | morphobricks-normalization, morphobricks-preprocessing | 0 | `morphobricks_normalization.intensity_settings:IntensityCheckSettings.to_dict`, `morphobricks_normalization.intensity_settings:IntensityCheckSettings.from_dict`, `morphobricks_preprocessing.manifest_closed:normalization_misfit` |
| `key:repeat_fold_limit` | morphobricks-normalization, morphobricks-preprocessing | 0 | `morphobricks_normalization.intensity_settings:IntensityCheckSettings.to_dict`, `morphobricks_normalization.intensity_settings:IntensityCheckSettings.from_dict`, `morphobricks_preprocessing.manifest_closed:normalization_misfit` |
| `key:saturation_limit` | morphobricks-normalization, morphobricks-preprocessing | 0 | `morphobricks_normalization.intensity_settings:IntensityCheckSettings.to_dict`, `morphobricks_normalization.intensity_settings:IntensityCheckSettings.from_dict`, `morphobricks_preprocessing.manifest_closed:normalization_misfit` |
| `key:axes` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `morphobricks_preprocessing.he_tissue_mask:_planned`, `morphobricks_preprocessing.he_tissue_route:_tiled_mask` |
| `key:axis_mapping` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict` |
| `key:bin_count` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `morphobricks_preprocessing.settings:run_arguments`, `morphobricks_preprocessing.notebook_run_settings:_RunSettingsFile._widget_settings` |
| `key:biological_repeat` | fiberfeatures, morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `fiberfeatures.run_reading:_fov_rows`, `fiberfeatures.run_reading:build_metadata_from_run` |
| `key:calibration_sha256` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict` |
| `key:central_bins` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest_closed:normalization_misfit` |
| `key:central_percentiles` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest_closed:normalization_misfit` |
| `key:channel` | CellPatcher, fiberfeatures, morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest_closed:normalization_misfit`, `fiberfeatures.run_reading:_fov_rows`, `fiberfeatures.run_reading:build_metadata_from_run` |
| `key:channel_identity` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict` |
| `key:channels_from_rgb_samples` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict` |
| `key:checks` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict` |
| `key:condition` | fiberfeatures, morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `fiberfeatures.batch:analyze_metadata`, `fiberfeatures.run_reading:_fov_rows` |
| `key:conversion_record_sha256` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict` |
| `key:dtype` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `morphobricks_preprocessing.he_tissue_mask:_planned`, `morphobricks_preprocessing.he_tissue_route:_tiled_mask` |
| `key:exclude` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `morphobricks_preprocessing.notebook_prefill:_Prefill._observe_intent`, `morphobricks_preprocessing.notebook_prefill:_Prefill._show_inputs` |
| `key:experiment_design_sha256` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict` |
| `key:experiment_root` | CellPatcher, MorphoFeature, MorphoRelate, fiberfeatures, morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `fiberfeatures.entry:_plan`, `morphorelate.entry:_record` |
| `key:files` | MorphoRelate, morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `morphorelate.io.outputs:_stage` |
| `key:folder` | MorphoFeature, morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `morphofeature.run_config:run_fovs` |
| `key:histogram` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `morphobricks_preprocessing.manifest_closed:normalization_misfit` |
| `key:histogram_range` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest_closed:normalization_misfit`, `morphobricks_preprocessing.notebook_prefill:_Prefill._observe_intent`, `morphobricks_preprocessing.notebook_prefill:_Prefill._recommended_ticked` |
| `key:histogram_settings` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.settings:run_arguments` |
| `key:histogram_table_content_sha256` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict` |
| `key:histogram_table_sha256` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict` |
| `key:image_type` | CellPatcher, morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `morphobricks_preprocessing.he_tissue_mask:_planned`, `cellpatcher.file_runs:fov_metadata` |
| `key:intensity_checks` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `morphobricks_preprocessing.manifest_closed:normalization_misfit` |
| `key:intensity_settings` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.settings:run_arguments` |
| `key:labels` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict` |
| `key:manifest_version` | CellPatcher, morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `cellpatcher.normalization:normalization_inputs`, `morphobricks_preprocessing.testing_folder_states:derive_state` |
| `key:masks` | MorphoFeature, MorphoRelate, fiberfeatures, morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `fiberfeatures.optimize:optimize_parameters`, `fiberfeatures.windowed_run:analyze_run_in_windows` |
| `key:memory_limit` | MorphoFeature, morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `morphobricks_preprocessing.settings:run_arguments`, `morphobricks_preprocessing.notebook_prefill:_Prefill._observe_intent` |
| `key:min_central_bins` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest_closed:normalization_misfit`, `morphobricks_preprocessing.notebook_prefill:_Prefill._recommended_ticked` |
| `key:missing_as_singleton` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict` |
| `key:mode` | CellPatcher, morphobricks-preprocessing | 1 | `morphobricks_preprocessing.settings:run_arguments`, `morphobricks_preprocessing.dataset_run:preprocess_dataset`, `morphobricks_preprocessing.notebook_run_settings:_RunSettingsFile._widget_settings` |
| `key:narrow_histogram_ranges` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `morphobricks_preprocessing.manifest_closed:normalization_misfit` |
| `key:outside_robust_count` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest_closed:normalization_misfit` |
| `key:plane_id` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest_closed:normalization_misfit` |
| `key:relative_path` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest_closed:normalization_misfit` |
| `key:robust_central_bins` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest_closed:normalization_misfit` |
| `key:robust_limits` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest_closed:normalization_misfit` |
| `key:robust_quantiles` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest_closed:normalization_misfit`, `morphobricks_preprocessing.run_request:_check_effective`, `morphobricks_preprocessing.cli_run:_run_request` |
| `key:roles` | MorphoRelate, morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `morphorelate.io.outputs:feature_manifest` |
| `key:schema_version` | CellPatcher, MorphoRelate, morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `cellpatcher.normalization:normalization_inputs`, `morphorelate.io.outputs:feature_manifest` |
| `key:settings` | MorphoEmbed, MorphoFeature, morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `morphoembed.entry_fits:_extent`, `morphobricks_preprocessing.cli:_STANDALONE` |
| `key:small_copies` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict` |
| `key:statistics_artifacts` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict` |
| `key:technical_repeat` | CellPatcher, fiberfeatures, morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `fiberfeatures.run_reading:_fov_rows`, `fiberfeatures.run_reading:build_metadata_from_run` |
| `key:verify_content` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `morphobricks_preprocessing.notebook_prefill:_Prefill._observe_intent`, `morphobricks_preprocessing.notebook_prefill:_Prefill._show_inputs` |
| `key:versions` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict` |
| `key:written_at` | MorphoRelate, morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict`, `morphorelate.io.outputs:run_record` |
| `key:z_handling` | morphobricks-preprocessing | 1 | `morphobricks_preprocessing.manifest:RunManifest.to_dict` |
| `code:normalization_does_not_fit` | morphobricks-preprocessing | 2 | `morphobricks_preprocessing.run.reuse:_normalization_issues` |
| `file:experiment_design.csv` | MorphoFeature, morphobricks-preprocessing | 2 | `morphobricks_preprocessing.run.outputs:write_generation`, `morphofeature.notebook_handoff:open_handoff` |

(338 more in the JSON.)
