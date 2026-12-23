# Experiment description and IDs (EXP)

Rules in force for this category. Read `README.md` first for the columns and statuses. `Was` lists the draft IDs (A1 = ADR 0001-0006, A2 = ADR 0007-0011, A3 = ADR 0012-0017, OW = owner answers) that this row carries, so earlier references stay traceable; several `Was` IDs on one row mean the rows were merged.

### Current

| ID | Was | Rule | Status | Source | Superseded by | Enforced by | Notes |
|---|---|---|---|---|---|---|---|
| EXP-001 | EXP-A1-01 | `morphobricks.toml` is TOML read by a strict parser and semantic validator; duplicate keys, unknown fields and implicit conversions are refused. | current | 0001 dec 1 L98 |  |  | YAML and strict JSON rejected (L472-497). |
| EXP-002 | EXP-A1-02 | Confirmed IDs (conditions, channels, repeats, technical repeats) are immutable; an attempted change is `R_CONFIRMED_ID_CHANGED`; a mistyped ID is fixed only by a recorded re-confirmation. | current | 0001 D5 L151; dec 2 L100-102; FR1 L223 |  |  |  |
| EXP-003 | EXP-A1-04 | Channel aliases are user-confirmed only (canonical token, optional display label, confirmed header evidence); never inferred from pixels, embeddings or name similarity. | current | 0001 dec 3 L103; L527-528 |  |  |  |
| EXP-004 | EXP-A1-05 | A header name matches a channel's `header_names` exactly, case-sensitively, after NFC of both sides, with no trimming; anything else needs a confirmed alias. | current | 0001 D9 L155; AQ7 L201; L542-543 |  |  | Applied unchanged by fast mode (0006 L39). |
| EXP-005 | EXP-A1-06 | The technical repeat (condition × source repeat × technical repeat, the leaf folder) is the homogeneous imaging unit; its ordered channel list maps C0, C1, … to canonical IDs; units may differ and never create biological repeats. | current | 0001 Consequences L125-127 |  |  |  |
| EXP-006 | EXP-A1-07 | Units of one image type with different channel lists are processed per unit; units of different image types are refused (`R_HETEROGENEOUS_LAYOUT_NOT_ENABLED`). | current | 0001 dec 4 L104-108; rules table L40; 0006 L181-187 |  |  | Decision 4's own text still says "refuses until Stage 3"; only the rules table carries the Stage 3 amendment. |
| EXP-007 | EXP-A1-08 | No per-FOV overrides: a divergent FOV blocks its unit with FOV/path/C-index evidence; remedies are exclusion or re-export. | current | 0001 dec 9 L116; L499-504 |  |  |  |
| EXP-008 | EXP-A1-09 | The description has no brick routing; analysis requests own channel/mask selection and roles. | current | 0001 dec 10 L117; L506-510 |  |  |  |
| EXP-009 | EXP-A1-10 | No Spec runtime package; preprocessing is the reference reader and runs the fixtures. | current | 0001 dec 11 L118; L531-533 |  |  |  |
| EXP-010 | EXP-A1-11 | The canonical repeat ID is the downstream `repeat_group`; the source folder label is provenance and is never parsed. | current | 0001 Consequences L128-129; AQ5 L199 |  |  |  |
| EXP-011 | EXP-A1-12 | The FOV key keeps the source labels (`condition`, `biological_repeat`, `technical_repeat`, `position_id`); canonical IDs `repeat_group`, `condition_id`, `technical_repeat_id` are added beside it, never in its place. | current | 0001 AQ5 L199; FR1 L223; SQ8 L250; 0002 Consequences L552-553 |  |  |  |
| EXP-012 | EXP-A1-13 | `position_id` stays the image file stem; no other ID is derived from folder or file names. | current | 0002 AR10(3) L113; AR11(2) L114 |  |  |  |
| EXP-013 | EXP-A1-14 | `experiment`, `roles` and a boolean `control` are not v1 fields; "is a control" is derived from `condition.reference`. | current | 0001 Consequences L132-133 |  |  |  |
| EXP-014 | EXP-A1-15 | `target` and `treatment_key` are optional and descriptive only: never used for grouping, joins, pairing or cache keys; omitted from every digest. | current | 0001 D1 L147; Q4 L170 |  |  |  |
| EXP-015 | EXP-A1-16 | One reserved list (MorphoRelate compartment names plus its reserved column names, case-folded) applies to channel IDs, mask IDs and `used_ids.channels` (`E_ID_RESERVED`). | current | 0001 D2 L148; AQ4 L198; UR1 L294 |  |  | A `used_ids.masks` list would need a new `schema_version` (L296-298). |
| EXP-016 | EXP-A1-17 | A declared but unused channel is the warning `W_UNUSED_CHANNEL`; the file stays valid. | current | 0001 D3 L149 |  |  |  |
| EXP-017 | EXP-A1-18 | A repeat ID equal to another repeat's source folder name is refused (`E_REPEAT_ID_SHADOWS_SOURCE`). | current | 0001 D4 L150 |  |  |  |
| EXP-018 | EXP-A1-19 | `display_name` is mutable and display-only: it never substitutes for an ID (identity, joins, pairing, cache keys, references), and changing it invalidates nothing. | current | 0001 D5 L151; A4 L180 |  |  |  |
| EXP-019 | EXP-A1-20 | `display_name` is unique per kind after `NFC(casefold(NFC(x)))` (`E_DISPLAY_NAME_COLLISION`); names are stored as typed. | current | 0001 D5 L151; Q2 L168 |  |  |  |
| EXP-020 | EXP-A1-21 | Identities are NFC: a reader refuses a non-NFC identity (`E_ID_NOT_NFC`) and never normalizes; the writer writes NFC; a non-NFC folder label is `R_FOLDER_NOT_NFC`. | current | 0001 D7 L153; Q3 L169 |  |  | `E_ID_NFC_COLLISION` no longer exists. |
| EXP-021 | EXP-A1-22 | IDs are never repaired, re-cased, padded, renumbered or auto-allocated; a malformed ID is refused with its code. | current | 0001 A2 L178; L512-523 |  |  |  |
| EXP-022 | EXP-A1-23 | Drafts are internal to preprocessing; `RunInputs` reads only confirmed, published descriptions and refuses drafts (`A_DRAFT_REFUSED`). | current | 0001 D11 L157 |  |  |  |
| EXP-023 | EXP-A1-24 | `used_ids` is append-only per kind (conditions, channels, repeats, technical repeats); every declared ID is listed; reuse (`R_USED_ID_REUSED`) and dropping (`R_USED_ID_DROPPED`) are refused; the guarantee covers one output folder's lineage. | current | 0001 Q1 L167; FR1 L223 |  |  |  |
| EXP-024 | EXP-A1-25 | Publication proceeds only if the SHA-256 of the currently published file equals the draft's recorded base (`R_PUBLISHED_FILE_CHANGED`; no base: `R_DRAFT_BASE_MISSING`). | current | 0001 A1 L177 |  |  |  |
| EXP-025 | EXP-A1-26 | `confirmed_on` is a user fact: never defaulted from the clock; kept byte-identical unless N35 reopens (`R_CONFIRMED_ON_CHANGED`). | current | 0001 A3 L179; L211-214 |  |  |  |
| EXP-026 | EXP-A1-27 | N35 comparability reopens only on a channel, layout or grouping change (an added member is a grouping change; `rgb_header_override` is part of the layout); new FOVs with the same layout are reported and recorded and reopen nothing. | current | 0001 dec 7 L114; D6 L152; AQ1 L195; RH1 L398-399 |  |  |  |
| EXP-027 | EXP-A1-28 | A changed `image_count` alone reopens nothing; a new `confirmed_on` beside only a count change is `R_CONFIRMED_ON_CHANGED`. | current | 0001 C3 L267; RR3 L304 |  |  |  |
| EXP-028 | EXP-A1-29 | Adding a member folder is allowed and is not an ID change; removing or reassigning members (or a channel's positions or aliases) needs a recorded confirmation; a renamed folder is a removal plus a new pending folder. | current | 0001 AQ1 L195; L238-239 |  |  |  |
| EXP-029 | EXP-A1-30 | A case-only ID correction needs a new, non-colliding ID with a recorded re-confirmation; the retired spelling stays in `used_ids`. | current | 0001 AQ2 L196 |  |  |  |
| EXP-030 | EXP-A1-31 | Conditions and technical repeats have canonical IDs with a required `source_folder` (exact label); folder labels are never restricted by reserved or forbidden lists; one folder, one ID (`E_SOURCE_FOLDER_REUSED`, `E_SOURCE_FOLDER_CONFLICT`); `source_folder` is in the conditions and repeats digests. | current | 0001 FR1 L223; L228-231 |  |  |  |
| EXP-031 | EXP-A1-32 | Forbidden names (§4.7) apply to ID keys as well as field names. | current | 0001 AQ13(a) L207 |  |  |  |
| EXP-032 | EXP-A1-33 | `source_folder = "single"` means no folder level; the ID is `single` iff the folder is `single`, and such a condition is the only one (`E_SINGLE_MISUSE`); when a folder label is not an allowed ID, no ID is proposed or derived and the user names it. | current | 0001 SQ6 L248 |  |  |  |
| EXP-033 | EXP-A1-34 | The bytes of one section digest are the section's table blocks as the canonical writer emits them, each followed by one blank line, descriptive fields omitted; an empty section is the empty byte string. | current | 0001 C2 L266 |  | `refval.section_digests` | §9.1 only implies the blank line. |
| EXP-034 | EXP-A1-35 | No `x-` extension namespace; any new field needs a new `schema_version`; unknown fields stay `E_UNKNOWN_FIELD`. | current | 0001 L534-537 |  |  |  |
| EXP-035 | EXP-A1-36 | RGB is a declared per-unit image type (`image_type = "rgb"`), channels fixed `R`, `G`, `B` in that order with no aliases, checked against header metadata and never inferred from pixels. | current | 0001 AQ6 L200 |  |  |  |
| EXP-036 | EXP-A1-38 | `rgb_header_override` is a per-unit key accepted only for exactly three interleaved samples; recorded as declared RGB with the header overridden; never inferred; homogeneity uses the effective type; on OME-Zarr it is accepted, unused and recorded; declared key and per-image use are recorded separately. | current | 0001 RH1 L384-396 |  |  |  |
| EXP-037 | EXP-A1-39 | Every published repeat has one `confirmed_on`, carried by every derived row; a legacy `experiment_design.csv` is never migrated into a draft description. | current | 0002 AR10(9) L113 |  |  | Replaces FR2 and AQ12 (EXP-052). |
| EXP-038 | EXP-A1-41 | Fast mode (`channel_layout`) is the writer default for a new description (notebook, `describe --fast`); the strict per-unit mode stays; no reader supplies the table, and its absence means strict. | current | 0006 FC1 L37; L59-60 |  |  |  |
| EXP-039 | EXP-A1-42 | `channel_layout` is a top-level table: `channels` (ordered, ≥ 1, entry i is Ci), optional `image_type` (`rgb` only), required `confirmed_on`; its list follows every unit-list rule. | current | 0006 FC2 L38; L56-58, L64-65 |  |  |  |
| EXP-040 | EXP-A1-43 | Every unit of a fast-mode file carries `channels_from` = `experiment` or `unit` (missing: `E_MISSING_FIELD`); the key is refused in a strict file (`E_FAST_MARKER_WITHOUT_LAYOUT`). | current | 0006 L61; L257-258; choice 3 L290-291 |  |  |  |
| EXP-041 | EXP-A1-44 | A unit with `channels_from = "experiment"` keeps its materialised `channels` list, which must equal `channel_layout.channels` and image type (`E_FAST_LAYOUT_MISMATCH`). | current | 0006 L63-64; L72-88 |  | `tools/audit/refval.py`; `tools/test_spec_consistency.py` |  |
| EXP-042 | EXP-A1-45 | In fast mode, images whose header names match the list (D9/AQ7 or a saved alias) are accepted without per-unit confirmation; images without header names, or an empty name at Ci, follow the list. | current | 0006 FC3 L39; L119-121 |  |  |  |
| EXP-043 | EXP-A1-46 | Fast-mode contradictions (image type, channel count, header order, header names) are checked from header metadata only, before any pixel read, every kind per image, and reported as one `R_FAST_LAYOUT_CONTRADICTION` listing every image with the fix "tag those units on their own, then re-run"; nothing is reordered, dropped or guessed. | current | 0006 FC4 L40; L99-121; L141-147 |  |  | Image checks are scenarios P37-P40. |
| EXP-044 | EXP-A1-47 | `rgb_header_override` stays per unit: never a field of `channel_layout` (`E_UNKNOWN_FIELD`), never copied between units. | current | 0006 L172-174 |  |  |  |
| EXP-045 | EXP-A1-48 | New FOVs of a fast unit are checked against `channel_layout` at every reconciliation and run; a new unit is drafted with `channels_from = "experiment"`; the draft never sets `unit` itself. | current | 0006 L192-198 |  |  |  |
| EXP-046 | EXP-A1-49 | Switching modes (adopting or giving up fast mode, moving a unit) is a user action published as a new file; a strict file is never converted; a switch alone reopens no N35; changing the experiment list or type reopens the following repeats and moved positions are changed entities; `channel_layout.confirmed_on` stays byte-identical unless the list or type changes. | current | 0006 L208-216 |  |  |  |
| EXP-047 | EXP-A1-50 | Fast mode is an amendment of v1, not `schema_version` 2; earlier readers refuse its keys as `E_UNKNOWN_FIELD`. | current | 0006 L220-235 |  |  |  |
| EXP-048 | EXP-A1-51 | `channel_layout` is in no section digest; `channels_from` is omitted from every digest and from the N35 layout comparison. | current | 0006 L242-246; choice 5 L295-296 |  |  |  |
| EXP-049 | EXP-A1-52 | A writer validates the whole candidate model before it writes anything. | current | 0006 L272-275 |  | `tools/test_spec_consistency.py` |  |

### Superseded

Kept for traceability; none of these is a rule in force.

| ID | Was | Rule | Status | Source | Superseded by | Enforced by | Notes |
|---|---|---|---|---|---|---|---|
| EXP-050 | EXP-A1-03 | Repeat IDs may be renamed by explicit recorded migrations. | superseded | 0001 dec 2 L101-102 | EXP-002 (D5) |  |  |
| EXP-051 | EXP-A1-37 | RGB is refused (D8). | superseded | 0001 D8 L154 | EXP-035 (AQ6) |  |  |
| EXP-052 | EXP-A1-40 | Legacy `experiment_design.csv` migration and legacy `confirmed_on` dates (FR2, AQ12). | superseded | 0001 AQ12 L206; FR2 L224 | EXP-037 (AR10(9)) |  |  |
