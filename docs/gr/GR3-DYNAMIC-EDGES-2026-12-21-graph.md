# Call graph and outputs

| Brick | Revision | Files | Functions + methods | Classes | Scopes in the package | Edges inside | Cross-brick edges out | Unresolved share | Keys | Codes | Files written |
|---|---|---|---|---|---|---|---|---|---|---|---|
| morphobricks-preprocessing | `4ee3e39875d0` | 1113 | 14894 | 780 | 8033 | 58225 | 635 | 34% | 604 | 293 | 16 |
| morphobricks-normalization | `8fe8d4ff1d97` | 134 | 1895 | 65 | 704 | 5697 | 0 | 31% | 75 | 7 | 1 |
| CellPatcher | `afe1d95a30d9` | 228 | 3077 | 103 | 908 | 8709 | 630 | 30% | 149 | 22 | 6 |
| MorphoEmbed | `97c1d159c208` | 137 | 1528 | 63 | 720 | 5064 | 186 | 28% | 326 | 5 | 8 |
| MorphoObjects | `fa06549f00ba` | 112 | 1258 | 73 | 525 | 3870 | 293 | 31% | 158 | 2 | 7 |
| MorphoRelate | `21382ceff7b6` | 491 | 5921 | 229 | 2053 | 20683 | 497 | 27% | 248 | 1 | 4 |
| MorphoFeature | `8109c830dc64` | 343 | 4193 | 271 | 1827 | 15213 | 652 | 28% | 337 | 14 | 30 |
| fiberfeatures | `0d8c557aa486` | 284 | 3942 | 107 | 1787 | 12805 | 962 | 23% | 676 | 31 | 10 |
| MorphoCoverage | `522e4af46447` | 630 | 8841 | 339 | 5105 | 30434 | 57 | 30% | 1096 | 7 | 34 |

## Cross-brick edges (3929)

An edge from a scope of the importing brick to a scope of the home brick it reads.

| Importer | Home | Edges |
|---|---|---|
| fiberfeatures | morphobricks-preprocessing | 733 |
| morphobricks-preprocessing | morphobricks-normalization | 616 |
| CellPatcher | morphobricks-preprocessing | 496 |
| MorphoRelate | morphobricks-preprocessing | 436 |
| MorphoFeature | morphobricks-preprocessing | 408 |
| MorphoObjects | morphobricks-preprocessing | 274 |
| fiberfeatures | CellPatcher | 159 |
| CellPatcher | morphobricks-normalization | 128 |
| MorphoEmbed | morphobricks-preprocessing | 122 |
| MorphoFeature | CellPatcher | 109 |
| MorphoFeature | MorphoCoverage | 70 |
| MorphoCoverage | morphobricks-preprocessing | 53 |
| MorphoEmbed | CellPatcher | 32 |
| fiberfeatures | morphobricks-normalization | 31 |
| MorphoFeature | MorphoRelate | 29 |
| MorphoRelate | CellPatcher | 26 |
| MorphoEmbed | morphobricks-normalization | 25 |
| MorphoFeature | morphobricks-normalization | 25 |
| MorphoRelate | morphobricks-normalization | 21 |
| fiberfeatures | MorphoFeature | 18 |
| fiberfeatures | MorphoCoverage | 17 |
| MorphoObjects | morphobricks-normalization | 12 |
| MorphoRelate | MorphoCoverage | 11 |
| MorphoEmbed | MorphoFeature | 7 |
| morphobricks-preprocessing | fiberfeatures | 7 |
| CellPatcher | MorphoFeature | 6 |
| MorphoFeature | MorphoEmbed | 5 |
| MorphoObjects | MorphoFeature | 4 |
| morphobricks-preprocessing | CellPatcher | 4 |
| morphobricks-preprocessing | MorphoFeature | 4 |
| MorphoCoverage | MorphoFeature | 3 |
| MorphoFeature | fiberfeatures | 3 |
| MorphoObjects | CellPatcher | 3 |
| MorphoRelate | MorphoFeature | 3 |
| fiberfeatures | plugins | 3 |
| plugins | MorphoEmbed | 3 |
| plugins | MorphoObjects | 3 |
| plugins | MorphoRelate | 3 |
| plugins | fiberfeatures | 3 |
| MorphoFeature | MorphoObjects | 2 |
| plugins | CellPatcher | 2 |
| MorphoCoverage | morphobricks-normalization | 1 |
| MorphoFeature | plugins | 1 |
| fiberfeatures | MorphoObjects | 1 |
| morphobricks-preprocessing | MorphoEmbed | 1 |
| morphobricks-preprocessing | MorphoObjects | 1 |
| morphobricks-preprocessing | MorphoRelate | 1 |
| morphobricks-preprocessing | plugins | 1 |
| plugins | MorphoCoverage | 1 |
| plugins | MorphoFeature | 1 |
| plugins | morphobricks-preprocessing | 1 |

By the importer's folder:

| Importer | Folder | Edges |
|---|---|---|
| CellPatcher | src | 336 |
| CellPatcher | tests | 294 |
| MorphoCoverage | tests | 34 |
| MorphoCoverage | src | 23 |
| MorphoEmbed | tests | 103 |
| MorphoEmbed | src | 80 |
| MorphoEmbed | tools | 3 |
| MorphoFeature | tests | 400 |
| MorphoFeature | src | 200 |
| MorphoFeature | tools | 35 |
| MorphoFeature | notebooks | 17 |
| MorphoObjects | tests | 224 |
| MorphoObjects | src | 68 |
| MorphoObjects | tools | 1 |
| MorphoRelate | tests | 248 |
| MorphoRelate | src | 225 |
| MorphoRelate | tools | 24 |
| fiberfeatures | tests | 508 |
| fiberfeatures | src | 411 |
| fiberfeatures | tools | 23 |
| fiberfeatures | docs | 10 |
| fiberfeatures | notebooks | 10 |
| morphobricks-preprocessing | src | 332 |
| morphobricks-preprocessing | tests | 299 |
| morphobricks-preprocessing | tools | 4 |
| plugins | plugins | 17 |

Most-read scopes across bricks (top 15):

| Scope | Brick | Read by other bricks' scopes |
|---|---|---|
| `morphobricks_preprocessing.run_inputs:RunInputs` | morphobricks-preprocessing | 244 |
| `morphobricks_preprocessing.run_inputs:RunInputs.open` | morphobricks-preprocessing | 177 |
| `morphobricks_preprocessing.run_inputs:RunInputs.fovs` | morphobricks-preprocessing | 98 |
| `morphobricks_preprocessing.entry_errors:EntryError` | morphobricks-preprocessing | 96 |
| `cellpatcher.config:CellPatcherConfig` | CellPatcher | 92 |
| `morphobricks_preprocessing.run_inputs_error:RunInputsError` | morphobricks-preprocessing | 78 |
| `morphobricks_preprocessing.run_inputs:Fov` | morphobricks-preprocessing | 73 |
| `morphobricks_preprocessing.run_inputs_request:MaskRequest` | morphobricks-preprocessing | 73 |
| `morphobricks_preprocessing.testing_described:CleanRun` | morphobricks-preprocessing | 73 |
| `morphobricks_preprocessing.entry_errors:InvalidSetting` | morphobricks-preprocessing | 71 |
| `morphobricks_normalization.table_format:OUTPUT_FILENAME` | morphobricks-normalization | 57 |
| `morphobricks_normalization.records:PlaneRecord` | morphobricks-normalization | 52 |
| `morphobricks_preprocessing.entry_publish:ENTRY_FILENAME` | morphobricks-preprocessing | 49 |
| `morphobricks_normalization.parquet_io:read_plane_histograms` | morphobricks-normalization | 44 |
| `morphobricks_preprocessing.entry_errors:entry_setting_invalid` | morphobricks-preprocessing | 42 |

## Reference outcomes

`internal`/`cross-brick`: resolved to a scope. `external`: standard library or third party. `local`: a local variable. `weak`: `obj.method` on an object of unknown class (split by whether a method of that name exists in the bricks: only those could be missing edges). `unknown`: a bare name bound nowhere the reader can see (star import, `__getattr__`, `globals()`). The unresolved share is (weak with a known method name + unknown) / (internal + cross-brick + those).

| Brick | internal | cross-brick | external | local | weak, method exists | weak, no such method | unknown |
|---|---|---|---|---|---|---|---|
| morphobricks-preprocessing | 45301 | 583 | 49144 | 59520 | 22455 | 19406 | 1463 |
| morphobricks-normalization | 5081 | 0 | 9446 | 8406 | 2207 | 2199 | 115 |
| CellPatcher | 7795 | 576 | 12048 | 12852 | 3460 | 4015 | 112 |
| MorphoEmbed | 4465 | 128 | 7847 | 7037 | 1675 | 2204 | 73 |
| MorphoObjects | 3276 | 279 | 6899 | 6081 | 1496 | 1588 | 93 |
| MorphoRelate | 17151 | 449 | 30363 | 26134 | 5937 | 5689 | 434 |
| MorphoFeature | 12674 | 540 | 20206 | 18123 | 5030 | 4316 | 206 |
| fiberfeatures | 11478 | 906 | 19117 | 19656 | 3329 | 4082 | 324 |
| MorphoCoverage | 25469 | 52 | 38802 | 45725 | 10036 | 9893 | 1012 |

## Dynamic edges (`--dynamic`)

What becomes of GR2's unresolved references (weak with a known method name + unknown). `typed`: a method or property of the bricks (an edge). `own data`: a field of a class of the bricks, no method. `external`: an object from outside the bricks. `module names`: bound in a module's body. `guessed`: only one method has that name (an edge, `low`). After = (guessed + left) / the same references. `chained`: attributes read on a call or an item (`f().x`), which GR2 does not count at all.

| Brick | Code | References | Unresolved before | after | typed | own data | external | module names | guessed | left | chained | chained, left |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| morphobricks-preprocessing | all | 69802 | 34.3% | 3.2% | 3470 | 9278 | 7522 | 1117 | 36 | 2178 | 4441 | 513 |
| morphobricks-preprocessing | package | 28061 | 32.2% | 2.7% | 1143 | 4262 | 2483 | 360 | 21 | 730 | 800 | 67 |
| morphobricks-normalization | all | 7403 | 31.4% | 3.1% | 145 | 890 | 949 | 45 | 5 | 224 | 426 | 55 |
| morphobricks-normalization | package | 1675 | 29.4% | 2.9% | 46 | 221 | 148 | 18 | 0 | 49 | 57 | 3 |
| CellPatcher | all | 11943 | 29.9% | 4.1% | 156 | 1268 | 1551 | 18 | 2 | 492 | 683 | 98 |
| CellPatcher | package | 2872 | 31.3% | 5.4% | 40 | 357 | 338 | 6 | 2 | 153 | 86 | 20 |
| MorphoEmbed | all | 6341 | 27.6% | 5.5% | 101 | 358 | 870 | 27 | 9 | 337 | 441 | 107 |
| MorphoEmbed | package | 1895 | 26.7% | 6.9% | 24 | 104 | 237 | 8 | 5 | 126 | 102 | 34 |
| MorphoObjects | all | 5144 | 30.9% | 3.9% | 30 | 434 | 831 | 37 | 1 | 200 | 404 | 70 |
| MorphoObjects | package | 1404 | 25.3% | 3.6% | 4 | 142 | 146 | 4 | 1 | 49 | 25 | 7 |
| MorphoRelate | all | 23971 | 26.6% | 1.9% | 322 | 2075 | 3109 | 167 | 3 | 444 | 1751 | 134 |
| MorphoRelate | package | 7146 | 25.1% | 1.4% | 118 | 839 | 708 | 15 | 0 | 100 | 102 | 5 |
| MorphoFeature | all | 18450 | 28.4% | 4.8% | 436 | 1915 | 1810 | 84 | 43 | 837 | 1290 | 210 |
| MorphoFeature | package | 5918 | 33.0% | 6.7% | 140 | 767 | 634 | 14 | 10 | 385 | 177 | 43 |
| fiberfeatures | all | 16037 | 22.8% | 2.4% | 117 | 810 | 2021 | 128 | 3 | 388 | 1027 | 186 |
| fiberfeatures | package | 4780 | 26.7% | 2.8% | 32 | 341 | 707 | 24 | 0 | 134 | 168 | 21 |
| MorphoCoverage | all | 36569 | 30.2% | 4.3% | 911 | 3006 | 4570 | 800 | 59 | 1515 | 2526 | 361 |
| MorphoCoverage | package | 17234 | 29.8% | 5.4% | 206 | 1262 | 2177 | 543 | 44 | 893 | 464 | 80 |

Names computed at run time (no edge): computed getattr on a module or class 363, computed import_module 46.

| Edge | All | From package code |
|---|---|---|
| dynamic: beside (high) | 16516 | 0 |
| dynamic: callable_arg (medium) | 35 | 6 |
| dynamic: callback (high) | 2 | 2 |
| dynamic: dispatch (medium) | 5 | 0 |
| dynamic: dunder (high) | 151 | 83 |
| dynamic: entry_point (high) | 17 | 0 |
| dynamic: file_read (high) | 9 | 9 |
| dynamic: file_read (medium) | 3 | 3 |
| dynamic: fixture (high) | 4118 | 0 |
| dynamic: framework_hook (high) | 59 | 20 |
| dynamic: getattr (high) | 12 | 7 |
| dynamic: getattr (medium) | 4 | 0 |
| dynamic: higher_order (high) | 1 | 1 |
| dynamic: import_module (high) | 45 | 0 |
| dynamic: import_string (high) | 22 | 6 |
| dynamic: module_name (high) | 1397 | 594 |
| dynamic: name_only (low) | 163 | 87 |
| dynamic: override (medium) | 209 | 172 |
| dynamic: plugin_loader (high) | 5 | 1 |
| dynamic: property (high) | 2325 | 554 |
| dynamic: property (medium) | 279 | 94 |
| dynamic: super (high) | 90 | 36 |
| dynamic: typed (high) | 4373 | 1110 |
| dynamic: typed (medium) | 296 | 136 |
| label on a static edge: callable_arg (medium) | 805 | 266 |
| label on a static edge: callback (high) | 202 | 169 |
| label on a static edge: dispatch (medium) | 541 | 78 |
| label on a static edge: executor (high) | 60 | 22 |
| label on a static edge: higher_order (high) | 197 | 144 |
| label on a static edge: import_string (high) | 2 | 0 |
| label on a static edge: module_name (high) | 47 | 0 |
