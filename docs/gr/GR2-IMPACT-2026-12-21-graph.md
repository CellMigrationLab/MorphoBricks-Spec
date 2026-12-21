# Call graph and outputs

| Brick | Revision | Files | Functions + methods | Classes | Scopes in the package | Edges inside | Cross-brick edges out | Unresolved share | Keys | Codes | Files written |
|---|---|---|---|---|---|---|---|---|---|---|---|
| fiberfeatures | `eb402bc986e9` | 271 | 3754 | 98 | 1674 | 10818 | 889 | 23% | 628 | 29 | 8 |
| morphobricks-preprocessing | `57533f2d4062` | 1093 | 14691 | 766 | 7930 | 44437 | 577 | 34% | 591 | 290 | 15 |
| morphobricks-normalization | `906edc790563` | 132 | 1882 | 63 | 688 | 4974 | 0 | 31% | 69 | 7 | 0 |
| CellPatcher | `3268069898c4` | 227 | 3064 | 101 | 888 | 7720 | 575 | 30% | 143 | 21 | 5 |
| MorphoEmbed | `8cd5c5d717ba` | 135 | 1504 | 61 | 698 | 4174 | 128 | 28% | 320 | 4 | 7 |
| MorphoObjects | `f3131149e4f7` | 109 | 1223 | 68 | 506 | 3112 | 276 | 31% | 152 | 1 | 6 |
| MorphoRelate | `ce2eeba3e7fa` | 489 | 5908 | 227 | 2034 | 16718 | 447 | 27% | 242 | 0 | 3 |
| MorphoFeature | `b9d775f85ea7` | 342 | 4158 | 269 | 1808 | 12475 | 534 | 28% | 331 | 13 | 29 |
| MorphoCoverage | `96270f0d6a2f` | 631 | 8868 | 338 | 5157 | 25145 | 4 | 30% | 1109 | 11 | 34 |

## Cross-brick edges (3430)

An edge from a scope of the importing brick to a scope of the home brick it reads.

| Importer | Home | Edges |
|---|---|---|
| fiberfeatures | morphobricks-preprocessing | 679 |
| morphobricks-preprocessing | morphobricks-normalization | 564 |
| CellPatcher | morphobricks-preprocessing | 461 |
| MorphoRelate | morphobricks-preprocessing | 390 |
| MorphoFeature | morphobricks-preprocessing | 337 |
| MorphoObjects | morphobricks-preprocessing | 258 |
| fiberfeatures | CellPatcher | 159 |
| CellPatcher | morphobricks-normalization | 109 |
| MorphoFeature | CellPatcher | 90 |
| MorphoEmbed | morphobricks-preprocessing | 71 |
| MorphoFeature | MorphoCoverage | 52 |
| fiberfeatures | morphobricks-normalization | 31 |
| MorphoEmbed | CellPatcher | 30 |
| MorphoFeature | MorphoRelate | 26 |
| MorphoRelate | CellPatcher | 26 |
| MorphoFeature | morphobricks-normalization | 24 |
| MorphoRelate | morphobricks-normalization | 21 |
| MorphoEmbed | morphobricks-normalization | 20 |
| fiberfeatures | MorphoCoverage | 13 |
| MorphoObjects | morphobricks-normalization | 12 |
| MorphoEmbed | MorphoFeature | 7 |
| MorphoRelate | MorphoCoverage | 7 |
| fiberfeatures | MorphoFeature | 7 |
| morphobricks-preprocessing | fiberfeatures | 6 |
| CellPatcher | MorphoFeature | 5 |
| morphobricks-preprocessing | MorphoFeature | 4 |
| MorphoObjects | CellPatcher | 3 |
| MorphoObjects | MorphoFeature | 3 |
| MorphoRelate | MorphoFeature | 3 |
| morphobricks-preprocessing | CellPatcher | 3 |
| MorphoCoverage | MorphoFeature | 2 |
| MorphoFeature | MorphoEmbed | 2 |
| MorphoFeature | fiberfeatures | 2 |
| MorphoCoverage | morphobricks-normalization | 1 |
| MorphoCoverage | morphobricks-preprocessing | 1 |
| MorphoFeature | MorphoObjects | 1 |

By the importer's folder:

| Importer | Folder | Edges |
|---|---|---|
| CellPatcher | src | 317 |
| CellPatcher | tests | 258 |
| MorphoCoverage | tests | 4 |
| MorphoEmbed | src | 76 |
| MorphoEmbed | tests | 49 |
| MorphoEmbed | tools | 3 |
| MorphoFeature | tests | 328 |
| MorphoFeature | src | 161 |
| MorphoFeature | tools | 34 |
| MorphoFeature | notebooks | 11 |
| MorphoObjects | tests | 209 |
| MorphoObjects | src | 67 |
| MorphoRelate | src | 215 |
| MorphoRelate | tests | 213 |
| MorphoRelate | tools | 19 |
| fiberfeatures | tests | 462 |
| fiberfeatures | src | 391 |
| fiberfeatures | tools | 18 |
| fiberfeatures | notebooks | 10 |
| fiberfeatures | docs | 8 |
| morphobricks-preprocessing | src | 306 |
| morphobricks-preprocessing | tests | 267 |
| morphobricks-preprocessing | tools | 4 |

Most-read scopes across bricks (top 15):

| Scope | Brick | Read by other bricks' scopes |
|---|---|---|
| `morphobricks_preprocessing.run_inputs:RunInputs` | morphobricks-preprocessing | 229 |
| `morphobricks_preprocessing.run_inputs:RunInputs.open` | morphobricks-preprocessing | 161 |
| `cellpatcher.config:CellPatcherConfig` | CellPatcher | 92 |
| `morphobricks_preprocessing.entry_errors:EntryError` | morphobricks-preprocessing | 85 |
| `morphobricks_preprocessing.run_inputs_error:RunInputsError` | morphobricks-preprocessing | 78 |
| `morphobricks_preprocessing.run_inputs_request:MaskRequest` | morphobricks-preprocessing | 73 |
| `morphobricks_preprocessing.run_inputs:Fov` | morphobricks-preprocessing | 72 |
| `morphobricks_preprocessing.testing_described:CleanRun` | morphobricks-preprocessing | 72 |
| `morphobricks_preprocessing.entry_errors:InvalidSetting` | morphobricks-preprocessing | 71 |
| `morphobricks_preprocessing.run_inputs:RunInputs.fovs` | morphobricks-preprocessing | 70 |
| `morphobricks_normalization.table_format:OUTPUT_FILENAME` | morphobricks-normalization | 56 |
| `morphobricks_normalization.records:PlaneRecord` | morphobricks-normalization | 52 |
| `morphobricks_normalization.parquet_io:read_plane_histograms` | morphobricks-normalization | 43 |
| `morphobricks_preprocessing.entry_errors:entry_setting_invalid` | morphobricks-preprocessing | 42 |
| `morphobricks_normalization.histogram:compute_plane_histogram` | morphobricks-normalization | 41 |

## Reference outcomes

`internal`/`cross-brick`: resolved to a scope. `external`: standard library or third party. `local`: a local variable. `weak`: `obj.method` on an object of unknown class (split by whether a method of that name exists in the bricks: only those could be missing edges). `unknown`: a bare name bound nowhere the reader can see (star import, `__getattr__`, `globals()`). The unresolved share is (weak with a known method name + unknown) / (internal + cross-brick + those).

| Brick | internal | cross-brick | external | local | weak, method exists | weak, no such method | unknown |
|---|---|---|---|---|---|---|---|
| fiberfeatures | 10973 | 892 | 18161 | 18626 | 3162 | 3831 | 318 |
| morphobricks-preprocessing | 44653 | 581 | 48452 | 58617 | 22215 | 19138 | 1414 |
| morphobricks-normalization | 5047 | 0 | 9377 | 8343 | 2199 | 2185 | 113 |
| CellPatcher | 7759 | 576 | 11971 | 12793 | 3452 | 4001 | 112 |
| MorphoEmbed | 4404 | 128 | 7737 | 6946 | 1663 | 2189 | 73 |
| MorphoObjects | 3183 | 277 | 6652 | 5845 | 1445 | 1531 | 91 |
| MorphoRelate | 17117 | 450 | 30284 | 26078 | 5926 | 5676 | 434 |
| MorphoFeature | 12581 | 540 | 20057 | 17994 | 5004 | 4286 | 206 |
| MorphoCoverage | 25549 | 4 | 38931 | 45802 | 10031 | 9950 | 1011 |
