# Call graph and outputs

| Brick | Revision | Files | Functions + methods | Classes | Scopes in the package | Edges inside | Cross-brick edges out | Unresolved share | Keys | Codes | Files written |
|---|---|---|---|---|---|---|---|---|---|---|---|
| morphobricks-preprocessing | `a097a9df0318` | 1116 | 14929 | 780 | 8041 | 58754 | 635 | 34% | 604 | 293 | 16 |
| morphobricks-normalization | `b535df67868d` | 136 | 1913 | 66 | 704 | 5749 | 0 | 32% | 75 | 7 | 1 |
| CellPatcher | `db031462f6f4` | 230 | 3095 | 104 | 908 | 8792 | 639 | 30% | 149 | 22 | 6 |
| MorphoEmbed | `910851729c6d` | 137 | 1534 | 63 | 722 | 5102 | 197 | 28% | 326 | 5 | 7 |
| MorphoObjects | `f489bb9c35a9` | 114 | 1282 | 74 | 526 | 3940 | 302 | 31% | 158 | 2 | 7 |
| MorphoRelate | `532ed6120ee8` | 493 | 5953 | 230 | 2058 | 20872 | 507 | 27% | 248 | 1 | 4 |
| MorphoFeature | `e7827036536a` | 345 | 4229 | 272 | 1832 | 15347 | 682 | 28% | 337 | 14 | 30 |
| fiberfeatures | `b9e09dd3a67b` | 288 | 3994 | 107 | 1796 | 13128 | 980 | 23% | 679 | 31 | 10 |
| MorphoCoverage | `046dee967fa8` | 637 | 8997 | 348 | 5171 | 31067 | 57 | 30% | 1101 | 7 | 34 |

## Cross-brick edges (4016)

An edge from a scope of the importing brick to a scope of the home brick it reads.

| Importer | Home | Edges |
|---|---|---|
| fiberfeatures | morphobricks-preprocessing | 747 |
| morphobricks-preprocessing | morphobricks-normalization | 616 |
| CellPatcher | morphobricks-preprocessing | 505 |
| MorphoRelate | morphobricks-preprocessing | 446 |
| MorphoFeature | morphobricks-preprocessing | 431 |
| MorphoObjects | morphobricks-preprocessing | 283 |
| fiberfeatures | CellPatcher | 162 |
| CellPatcher | morphobricks-normalization | 128 |
| MorphoEmbed | morphobricks-preprocessing | 126 |
| MorphoFeature | CellPatcher | 111 |
| MorphoFeature | MorphoCoverage | 70 |
| MorphoCoverage | morphobricks-preprocessing | 53 |
| MorphoEmbed | CellPatcher | 37 |
| fiberfeatures | morphobricks-normalization | 31 |
| MorphoFeature | MorphoRelate | 30 |
| MorphoEmbed | morphobricks-normalization | 26 |
| MorphoRelate | CellPatcher | 26 |
| MorphoFeature | morphobricks-normalization | 25 |
| MorphoRelate | morphobricks-normalization | 21 |
| fiberfeatures | MorphoFeature | 19 |
| fiberfeatures | MorphoCoverage | 17 |
| MorphoObjects | morphobricks-normalization | 12 |
| MorphoRelate | MorphoCoverage | 11 |
| MorphoEmbed | MorphoFeature | 8 |
| morphobricks-preprocessing | fiberfeatures | 7 |
| CellPatcher | MorphoFeature | 6 |
| MorphoFeature | MorphoEmbed | 6 |
| MorphoFeature | fiberfeatures | 5 |
| MorphoObjects | MorphoFeature | 4 |
| morphobricks-preprocessing | CellPatcher | 4 |
| morphobricks-preprocessing | MorphoFeature | 4 |
| MorphoCoverage | MorphoFeature | 3 |
| MorphoFeature | MorphoObjects | 3 |
| MorphoObjects | CellPatcher | 3 |
| MorphoRelate | MorphoFeature | 3 |
| fiberfeatures | plugins | 3 |
| plugins | MorphoEmbed | 3 |
| plugins | MorphoObjects | 3 |
| plugins | MorphoRelate | 3 |
| plugins | fiberfeatures | 3 |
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
| CellPatcher | src | 337 |
| CellPatcher | tests | 302 |
| MorphoCoverage | tests | 34 |
| MorphoCoverage | src | 23 |
| MorphoEmbed | tests | 114 |
| MorphoEmbed | src | 80 |
| MorphoEmbed | tools | 3 |
| MorphoFeature | tests | 425 |
| MorphoFeature | src | 204 |
| MorphoFeature | tools | 36 |
| MorphoFeature | notebooks | 17 |
| MorphoObjects | tests | 233 |
| MorphoObjects | src | 68 |
| MorphoObjects | tools | 1 |
| MorphoRelate | tests | 254 |
| MorphoRelate | src | 229 |
| MorphoRelate | tools | 24 |
| fiberfeatures | tests | 520 |
| fiberfeatures | src | 415 |
| fiberfeatures | tools | 25 |
| fiberfeatures | docs | 10 |
| fiberfeatures | notebooks | 10 |
| morphobricks-preprocessing | src | 332 |
| morphobricks-preprocessing | tests | 299 |
| morphobricks-preprocessing | tools | 4 |
| plugins | plugins | 17 |

Most-read scopes across bricks (top 15):

| Scope | Brick | Read by other bricks' scopes |
|---|---|---|
| `morphobricks_preprocessing.run_inputs:RunInputs` | morphobricks-preprocessing | 247 |
| `morphobricks_preprocessing.run_inputs:RunInputs.open` | morphobricks-preprocessing | 179 |
| `morphobricks_preprocessing.run_inputs:RunInputs.fovs` | morphobricks-preprocessing | 110 |
| `morphobricks_preprocessing.entry_errors:EntryError` | morphobricks-preprocessing | 96 |
| `cellpatcher.config:CellPatcherConfig` | CellPatcher | 92 |
| `morphobricks_preprocessing.run_inputs_error:RunInputsError` | morphobricks-preprocessing | 78 |
| `morphobricks_preprocessing.run_inputs:Fov` | morphobricks-preprocessing | 74 |
| `morphobricks_preprocessing.run_inputs_request:MaskRequest` | morphobricks-preprocessing | 74 |
| `morphobricks_preprocessing.testing_described:CleanRun` | morphobricks-preprocessing | 73 |
| `morphobricks_preprocessing.entry_errors:InvalidSetting` | morphobricks-preprocessing | 72 |
| `morphobricks_normalization.table_format:OUTPUT_FILENAME` | morphobricks-normalization | 57 |
| `morphobricks_normalization.records:PlaneRecord` | morphobricks-normalization | 52 |
| `morphobricks_preprocessing.entry_publish:ENTRY_FILENAME` | morphobricks-preprocessing | 49 |
| `morphobricks_normalization.parquet_io:read_plane_histograms` | morphobricks-normalization | 44 |
| `morphobricks_preprocessing.entry_errors:entry_setting_invalid` | morphobricks-preprocessing | 42 |

## Reference outcomes

`internal`/`cross-brick`: resolved to a scope. `external`: standard library or third party. `local`: a local variable. `weak`: `obj.method` on an object of unknown class (split by whether a method of that name exists in the bricks: only those could be missing edges). `unknown`: a bare name bound nowhere the reader can see (star import, `__getattr__`, `globals()`). The unresolved share is (weak with a known method name + unknown) / (internal + cross-brick + those).

| Brick | internal | cross-brick | external | local | weak, method exists | weak, no such method | unknown |
|---|---|---|---|---|---|---|---|
| morphobricks-preprocessing | 45407 | 583 | 49267 | 59683 | 22487 | 19442 | 1471 |
| morphobricks-normalization | 5121 | 0 | 9547 | 8499 | 2234 | 2246 | 117 |
| CellPatcher | 7835 | 576 | 12149 | 12945 | 3487 | 4062 | 114 |
| MorphoEmbed | 4483 | 128 | 7875 | 7057 | 1678 | 2207 | 73 |
| MorphoObjects | 3326 | 284 | 7049 | 6220 | 1531 | 1645 | 96 |
| MorphoRelate | 17227 | 453 | 30530 | 26281 | 5976 | 5750 | 436 |
| MorphoFeature | 12750 | 545 | 20375 | 18306 | 5078 | 4381 | 210 |
| fiberfeatures | 11674 | 911 | 19377 | 20003 | 3364 | 4129 | 336 |
| MorphoCoverage | 25936 | 52 | 39396 | 46459 | 10264 | 10144 | 1038 |

## Dynamic edges (`--dynamic`)

What becomes of GR2's unresolved references (weak with a known method name + unknown). `typed`: a method or property of the bricks (an edge). `own data`: a field of a class of the bricks, no method. `external`: an object from outside the bricks. `module names`: bound in a module's body. `guessed`: only one method has that name (an edge, `low`). After = (guessed + left) / the same references. `chained`: attributes read on a call or an item (`f().x`), which GR2 does not count at all.

| Brick | Code | References | Unresolved before | after | typed | own data | external | module names | guessed | left | chained | chained, left |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| morphobricks-preprocessing | all | 69948 | 34.2% | 3.1% | 3478 | 9289 | 7586 | 1125 | 37 | 2126 | 4445 | 515 |
| morphobricks-preprocessing | package | 28083 | 32.1% | 2.6% | 1143 | 4263 | 2514 | 360 | 21 | 700 | 799 | 67 |
| morphobricks-normalization | all | 7472 | 31.5% | 2.8% | 145 | 892 | 993 | 45 | 5 | 205 | 433 | 55 |
| morphobricks-normalization | package | 1675 | 29.4% | 2.8% | 46 | 221 | 151 | 18 | 0 | 46 | 57 | 3 |
| CellPatcher | all | 12012 | 30.0% | 4.0% | 156 | 1276 | 1588 | 18 | 2 | 474 | 690 | 98 |
| CellPatcher | package | 2872 | 31.3% | 5.1% | 40 | 362 | 340 | 6 | 2 | 146 | 86 | 20 |
| MorphoEmbed | all | 6362 | 27.5% | 5.2% | 101 | 359 | 888 | 27 | 9 | 321 | 441 | 107 |
| MorphoEmbed | package | 1899 | 26.6% | 6.5% | 24 | 104 | 244 | 8 | 5 | 119 | 102 | 34 |
| MorphoObjects | all | 5237 | 31.1% | 3.7% | 30 | 437 | 871 | 37 | 1 | 193 | 413 | 70 |
| MorphoObjects | package | 1407 | 25.4% | 3.5% | 4 | 142 | 149 | 4 | 1 | 48 | 25 | 7 |
| MorphoRelate | all | 24092 | 26.6% | 1.8% | 323 | 2083 | 3158 | 167 | 3 | 425 | 1759 | 134 |
| MorphoRelate | package | 7161 | 25.1% | 1.3% | 118 | 842 | 716 | 15 | 0 | 90 | 103 | 5 |
| MorphoFeature | all | 18583 | 28.5% | 4.6% | 436 | 1927 | 1866 | 85 | 43 | 817 | 1298 | 210 |
| MorphoFeature | package | 5950 | 33.0% | 6.5% | 140 | 774 | 649 | 15 | 10 | 375 | 178 | 43 |
| fiberfeatures | all | 16285 | 22.7% | 2.2% | 122 | 818 | 2069 | 139 | 3 | 362 | 1043 | 190 |
| fiberfeatures | package | 4808 | 26.6% | 2.4% | 32 | 343 | 727 | 24 | 0 | 116 | 168 | 21 |
| MorphoCoverage | all | 37290 | 30.3% | 4.2% | 935 | 3089 | 4694 | 823 | 59 | 1512 | 2567 | 371 |
| MorphoCoverage | package | 17471 | 29.9% | 5.3% | 207 | 1291 | 2214 | 556 | 44 | 890 | 470 | 83 |

Names computed at run time (no edge): computed getattr on a module or class 370, computed import_module 46.

| Edge | All | From package code |
|---|---|---|
| dynamic: beside (high) | 16567 | 0 |
| dynamic: callable_arg (medium) | 36 | 6 |
| dynamic: callback (high) | 2 | 2 |
| dynamic: callback (medium) | 886 | 61 |
| dynamic: dispatch (medium) | 6 | 0 |
| dynamic: dunder (high) | 153 | 83 |
| dynamic: entry_point (high) | 17 | 0 |
| dynamic: file_read (high) | 9 | 9 |
| dynamic: file_read (medium) | 3 | 3 |
| dynamic: fixture (high) | 4155 | 0 |
| dynamic: framework_hook (high) | 59 | 20 |
| dynamic: getattr (high) | 11 | 6 |
| dynamic: getattr (medium) | 4 | 0 |
| dynamic: higher_order (high) | 1 | 1 |
| dynamic: import_module (high) | 46 | 0 |
| dynamic: import_string (high) | 22 | 6 |
| dynamic: module_name (high) | 1424 | 602 |
| dynamic: name_only (low) | 164 | 87 |
| dynamic: override (medium) | 232 | 195 |
| dynamic: plugin_loader (high) | 5 | 1 |
| dynamic: property (high) | 2343 | 555 |
| dynamic: property (medium) | 279 | 94 |
| dynamic: super (high) | 90 | 36 |
| dynamic: typed (high) | 4402 | 1125 |
| dynamic: typed (medium) | 284 | 121 |
| label on a static edge: callable_arg (medium) | 800 | 266 |
| label on a static edge: callback (high) | 203 | 170 |
| label on a static edge: callback (medium) | 461 | 100 |
| label on a static edge: dispatch (medium) | 509 | 77 |
| label on a static edge: executor (high) | 61 | 22 |
| label on a static edge: higher_order (high) | 194 | 141 |
| label on a static edge: import_string (high) | 2 | 0 |
| label on a static edge: module_name (high) | 47 | 0 |
