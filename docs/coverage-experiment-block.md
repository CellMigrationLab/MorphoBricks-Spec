> **Imported unchanged** from MorphoFeature `claude/restart-doc` (`574073e`, `docs/restart/designs/coverage-experiment-block-2026-11-12.md`) on 2026-12-01 under CellMigrationLab/MorphoBricks-Spec#73 (owner decision C1). Code in the bricks cites it as normative. Edits from here on follow the Spec's usual review. It defines the `experiment` block of `coverage.json` schema 3 (the schema ADR 0007 cites; ADR 0007 does not define the block). It absorbs #63. The body had no relative links, so none are broken. Mentions of "this branch" and of earlier plans (stage-2, 9–10 November) point into that unmerged archive branch: <https://github.com/CellMigrationLab/MorphoFeature/tree/574073e/docs/restart>.

# The `experiment` block of MorphoFeature's `coverage.json` (MF-5b)

Owner decision, 12 November 2026: "Spec the block, then MF-5b". This note fixes the format of
the `experiment` block. MorphoFeature PR MF-5b writes it, and MorphoCoverage MC-2 reads it later.
Where the MF-5b code and this note differ, the note is the contract and the code is wrong.

Sources read:

- MorphoFeature main `37fab66`: `coverage_export.py`, `patch_coverage.py`, `fov_ids.py`,
  `repeat_groups.py`; MF-5 is #206, merged as `b44a416`.
- Stage 2 plans 11-09 and 11-10 on this branch: rows MF-5, MC-1, MC-2 and §3.5. There is no
  MF-5b row; this note is that row.
- MorphoCoverage main `ba44bf7`: `_repeat_groups.py`, `_condition_ids.py`, `workflows/scan.py`,
  `metadata.py` and `tests/morphofeature_exports/`.
- MorphoBricks-Spec `69a58b3`: experiment-v1 §3.4, §4.2, §4.2a, §4.4, §4.6a, §4.7, §4.8, §5 and
  §9.3. MorphoFeature vendors `cc9820f`. The two commits are identical for every rule and fixture
  used here: `69a58b3` adds only `parent_labels`, which is a masks rule.
- preprocessing `v0.5.1`, the MorphoFeature pin: `RunInputs.description()`,
  `section_digests()`, `references()`, and the manifest entry `experiment_description`.

## 1. What MC-2 needs, and why the block exists

MC-2 (plan 11-09) has two jobs:

1. **Controls default to the description's `reference` graph.** Owner answer 1 allows the user to
   override them, and the report must state the override. Today MorphoCoverage either takes the
   controls the user declares or guesses them from the names (`workflows/scan.py`
   `_control_guess`: `ctrl`, `mock`, `dmso`...). A guess from a folder name is exactly what §3.4
   forbids once a description exists. Chains (`v10`) must be compared as chains: each condition
   against its own control, and a control against its parent.
2. **`target` and `treatment_key` are offered as suggestions only.** They prefill
   MorphoCoverage's reagent grouping (§4.2a, AQ3), which today it parses from names
   (`reagent_groups`) or reads from a `target` column. A suggestion is used only after the user
   confirms it inside MorphoCoverage.

The FOV table already carries `condition_id`, `repeat_group` and `technical_repeat_id` (MF-5).
None of these says which condition is a control or what a condition targets. MorphoCoverage
never reads the published `morphobricks.toml`: it is a preprocessing output, and MorphoCoverage
reads only MorphoFeature's export. So the description facts it needs travel in `coverage.json`.
Each fact carries its identity, so MorphoCoverage can check it against the FOV table.

## 2. Format

### 2.1 Where

The block is the key `experiment` of each **exported** `coverage.json`:

- `coverage/<object set>/coverage.json`;
- `coverage/patches/<patch set>/coverage.json`.

The block is written only when the set's FOV table carries the three described columns
(`repeat_group`, `condition_id`, `technical_repeat_id`), that is, when the FOVs come from a
preprocessing run. It is not written in two cases:

- **FOVs held in memory.** Their table carries `repeat_group` alone, and they have no
  description.
- **A record with `exported: false`.** It has no FOV table, and MorphoCoverage refuses that set
  anyway.

The key comes last in the record. Every other key, its value and its position stay exactly as
before.

### 2.2 Shape

```text
"experiment": {
  "description_sha256":         string, 64 lower-case hex
  "description_schema_version": integer
  "section_digests": {
    "conditions":               string, 64 lower-case hex
    "repeats":                  string, 64 lower-case hex
  },
  "conditions": {
    "<condition ID>": { "source_folder": string }      one entry per declared condition
  },
  "references": {
    "<condition ID>": string | null                    one entry per declared condition
  },
  "repeat_groups": {
    "<repeat ID>": {
      "<condition ID>": { "source_repeat": string }    one entry per member of the repeat
    }
  },
  "suggestions": {
    "<condition ID>": {                                one entry per declared condition
      "target":        string | null,
      "treatment_key": string | null
    }
  }
}
```

The block has exactly these keys at every level: none is added, and none is left out (a value is
`null` instead). Object keys are written in code-point order, the order Python's `sorted` gives
for `str`. Strings are copied exactly as the description holds them: no trimming, no case change
and no normalization. The record is written as before (`json.dumps(record, indent=2)` plus a final
LF; non-ASCII characters are escaped as `\uXXXX`, as for every other value in the file).

### 2.3 Fields and their source

Each field is copied from the published description that the run read, through preprocessing's
`RunInputs`. That description is re-read and checked against the SHA-256 the run recorded
(`RunInputs.description()`). No field is taken from a folder name, from `experiment_design.csv` or
from the FOV table.

| Field | Type | Source (preprocessing `RunInputs`, experiment-v1) |
|---|---|---|
| `description_sha256` | string, 64 hex | `manifest.experiment_description["sha256"]`: the SHA-256 of the exact bytes of `morphobricks.toml` (§2.6). Provenance and identity; never a cache key (§9.3) |
| `description_schema_version` | integer | `description().schema_version` (§4.1; `1`) |
| `section_digests.conditions` | string, 64 hex | `section_digests()["conditions"]` (§9.3; it leaves out `display_name`, `target` and `treatment_key`) |
| `section_digests.repeats` | string, 64 hex | `section_digests()["repeats"]` (§9.3; the key of the MF-4 fit memo) |
| `conditions.<C>` | key | each key of `description().conditions`: the condition ID (§3.1, §4.2) |
| `conditions.<C>.source_folder` | string | `conditions[C].source_folder`: the condition folder label, or `single` (§4.2, §4.6a). It equals the `condition` value of the FOV key (§3.4) |
| `references.<C>` | string or null | `conditions[C].reference` (§4.2, §5), equal to `RunInputs.references()[C]`; `null` when the condition declares none |
| `repeat_groups.<R>` | key | each key of `description().repeats`: the canonical repeat ID, which is the `repeat_group` of the FOV table (§3.4, §4.4) |
| `repeat_groups.<R>.<C>` | key | each key of `repeats[R].members`: a condition ID (§4.4) |
| `repeat_groups.<R>.<C>.source_repeat` | string | `repeats[R].members[C].source_repeat`: the biological-repeat folder label. It equals the `biological_repeat` value of the FOV key (§3.4) |
| `suggestions.<C>.target` | string or null | `conditions[C].target` (§4.2, §4.2a); `null` when absent. **Descriptive only** |
| `suggestions.<C>.treatment_key` | string or null | `conditions[C].treatment_key` (§4.2, §4.2a); `null` when absent. **Descriptive only** |

What is **not** in the block, and why:

- **Controls and comparisons as such.** The description declares only one thing about them, the
  `reference` edge of each condition (§5). "A condition is a control if and only if some
  condition references it" is a rule anyone can apply, so the block writes no derived `controls`
  list. Contrasts belong to MorphoCoverage (§5; `contrasts`, `control` and `experiment` are
  forbidden fields of the TOML file, §4.7), so the block has no comparisons list either.
- **Technical repeats, channels, masks, `display_name`, `confirmed_on`, `image_count`,
  `used_ids` and records.** MC-2 needs none of them. The FOV table already carries
  `technical_repeat_id`, and the run manifest keeps the rest.
- **The `channels` and `masks` digests.** The block copies only the `conditions` and `repeats`
  sections, so it carries only their digests.

### 2.4 Scope: the description, not the population

The block copies the description **as declared**. It has every condition and every repeat
member, including ones with no FOV in this set: a set's population can lack a FOV that failed,
or a condition the run did not process. So the block is the same for every set of one run, and
MorphoCoverage compares it with the FOV table (§4). A condition in the block with no FOV in the
table is not an error; §4 says what MorphoCoverage does with it.

### 2.5 Several preprocessing runs

The FOVs of one MorphoFeature run may come from several preprocessing runs (Python API; MF-4
`fov_repeat_groups` already pools runs whose `repeats` digests agree). The block names **one**
description, so every run must have the same `description_sha256`. Otherwise `fov_ids` refuses
with `RequestError` code `experiment_description_conflict`, naming each run folder and its
SHA-256. The refusal comes before anything is computed, as for the other `fov_ids` refusals.
Open question 2 asks the owner about this rule.

## 3. Versioning

`coverage.json` has its own `schema_version`. This change **bumps it from 2 to 3**
(`COVERAGE_SCHEMA_VERSION`, shared by the object and patch exports). Version 3 means: the
record **may** carry `experiment`, as §2.1 says. It **must** carry it when the set's FOV table
has `condition_id`. The bump applies to every record the writer produces, including records of
FOVs in memory and `exported: false` records, which have no block: one writer, one format
version. Version 2 records (MorphoFeature before MF-5b) have no block. Nothing else in the record
changes.

There is no separate version inside the block. A change to the block's shape is a new
`coverage.json` `schema_version`. `description_schema_version` gives the version of the
description the IDs come from. It is not the version of the block.

## 4. What MorphoCoverage must refuse (MC-2)

MorphoCoverage reads `coverage.json` beside the FOV table. In each case below it refuses with a
code, and it never falls back to a folder label or a guess:

1. **An unknown version.** A `coverage.json` `schema_version` above the highest it implements,
   or an `experiment.description_schema_version` other than `1`, is refused. It is never read
   "best effort".
2. **A missing block.** The FOV table has `condition_id`, but `coverage.json` is version 2 or
   has no `experiment`. MorphoCoverage must not derive controls or reagent groups from the
   folder labels or IDs. It refuses to default them and asks the user to re-export with
   MorphoFeature after MF-5b. A user who declares every control explicitly may still run: the
   default is only a default. Open question 3 covers this.
3. **A malformed block.** A missing or extra key, a wrong type, an SHA-256 or digest that is not
   64 lower-case hex digits, a `references` value that is not a key of `conditions`, a
   condition ID of `repeat_groups`, `references` or `suggestions` that is not a key of
   `conditions`, or a condition missing from `references` or `suggestions`.
4. **A block that disagrees with the FOV table.**
   - A row whose (`condition`, `condition_id`) is not (`conditions[condition_id].source_folder`,
     `condition_id`).
   - A row whose `repeat_group` is not a key of `repeat_groups`.
   - A row whose `biological_repeat` is not `repeat_groups[repeat_group][condition_id].source_repeat`.
5. **Exports of two descriptions in one analysis**, for example an object set and a patch set
   whose `description_sha256` differ.
6. **Using a suggestion that has not been confirmed.** `target` and `treatment_key` prefill an
   input that the user confirms or edits in MorphoCoverage. Only the confirmed grouping, recorded
   in MorphoCoverage's own configuration, is read by the analysis (§4.2a). A later change of the
   suggestions changes no confirmed grouping. Suggestions are never a grouping, join, pairing,
   contrast or cache key, even when two conditions carry equal values (`v27`).
7. **A control named by its folder label** (MC-1 already refuses this:
   `condition_named_by_folder_label`). A `references` value is an ID and is matched exactly
   (`ctrl` is not `CTRL`, §5).

Not a refusal:

- **The user overrides a reference.** This is allowed (owner answer 1). The report states the
  override, and names both the reference the description gives and the control the user chose.
- **A reference to a condition with no FOV in the set.** The condition is reported as "not
  compared: its control `<ID>` has no field in this export", never compared with another
  control.
- **A condition and its reference that share no repeat.** Spec warning `W_REFERENCE_UNPAIRED`:
  they are not paired, and the report says so. Amended on 15 December 2026
  ([ADR 0017](adr/0017-unpaired-design.md), accepted, not yet implemented): under the default `design = "paired"` this stays as
  written (the exploratory screen runs, labelled exploratory); under a declared `design = "unpaired"` the condition
  is compared with its reference by Welch's t on the biological-repeat means, and the report names the declared
  design. The block itself does not change: it carries no design.

## 5. Worked examples

These examples use the vendored fixtures (identical at Spec `cc9820f` and `69a58b3`), published
unchanged by preprocessing's `make_described_run`. MorphoFeature's tests add one `Cells` mask to
each description (`[masks.Cells]`, as MF-5 does). That changes `description_sha256` and the
`masks` digest, and nothing else in the block. The test values follow each block.

### 5.1 `v03_paired_different_folder_names`

The folders `CTRL/rep1` and `DrugA/experiment_23` are one repeat, `Day1`. `DrugA` references
`CTRL`. No condition carries `target` or `treatment_key`.

```json
"experiment": {
  "description_sha256": "f29492df853464fe22a87044271a6b8b0f82a962ec2df0574f097ecc9db5fdfc",
  "description_schema_version": 1,
  "section_digests": {
    "conditions": "7ffd8bb592661684146da9f4d1a85a8eb8caa3770df9b731310dac637e9f9faf",
    "repeats": "ab15dcbebbf36fd046d602acd3cc7c98f0bb64190978aa8d46612ce626b4fe7a"
  },
  "conditions": {
    "CTRL": {"source_folder": "CTRL"},
    "DrugA": {"source_folder": "DrugA"}
  },
  "references": {"CTRL": null, "DrugA": "CTRL"},
  "repeat_groups": {
    "Day1": {"CTRL": {"source_repeat": "rep1"}, "DrugA": {"source_repeat": "experiment_23"}},
    "Day2": {"CTRL": {"source_repeat": "rep2"}, "DrugA": {"source_repeat": "rep2_drug"}}
  },
  "suggestions": {
    "CTRL": {"target": null, "treatment_key": null},
    "DrugA": {"target": null, "treatment_key": null}
  }
}
```

With the `Cells` mask: `description_sha256` =
`bd5099bfe78bb13369782891caf9c97f768210674441d03e56889e12bba28eae`.

MC-2 reads this as: control `CTRL` (the default, from `references`); DrugA is compared with CTRL
in `Day1` and `Day2`; nothing is prefilled.

### 5.2 `v33_condition_folder_on_forbidden_list`

The condition folder `control` has the ID `ctrl` (§4.6a). `DrugA` references `ctrl`, and carries
`target = "SRC"` and `treatment_key = "saracatinib"`. The repeat IDs equal the folder labels.

```json
"experiment": {
  "description_sha256": "43dcf61b726c77d547c92a7a984362b7823d6b8a661f4c8291ce2369909a56e6",
  "description_schema_version": 1,
  "section_digests": {
    "conditions": "168623877b1561c8d7b44d7078c6c1b40490718b4ac8dccfdbacd42be1728b8f",
    "repeats": "b85df8248ab29f20be6415bc7e309bf9c6e27dbd53bcc5a22dc8418934ac92c9"
  },
  "conditions": {
    "DrugA": {"source_folder": "DrugA"},
    "ctrl": {"source_folder": "control"}
  },
  "references": {"DrugA": "ctrl", "ctrl": null},
  "repeat_groups": {
    "rep1": {"DrugA": {"source_repeat": "rep1"}, "ctrl": {"source_repeat": "rep1"}},
    "rep2": {"DrugA": {"source_repeat": "rep2"}, "ctrl": {"source_repeat": "rep2"}}
  },
  "suggestions": {
    "DrugA": {"target": "SRC", "treatment_key": "saracatinib"},
    "ctrl": {"target": null, "treatment_key": null}
  }
}
```

With the `Cells` mask: `description_sha256` =
`20aded4ab7ca9b8730bdf55fedf482b7b9e8a4a18cb0e3b0450315c83fcf41bd`.

The keys are in code-point order (`DrugA` before `ctrl`, since upper case sorts first). The
folder label `control` appears only as a `source_folder` value. `display_name` (`"control"`,
`"Drug A"`) is not copied. MC-2 reads this as: control `ctrl` by default (a user who types
`control` is refused with the hint `ctrl`, as in MC-1); DrugA's reagent grouping is prefilled
with target `SRC`, shown as a suggestion, and used only after the user confirms it.

### 5.3 Other fixtures in the tests

- `v30` has the same `conditions` section as `v03`, so its `conditions`, `references`,
  `suggestions` and conditions digest are the same as in §5.1. Its `repeat_groups` are
  `Day1: CTRL rep1, DrugA rep2` and `Day2: CTRL rep2, DrugA rep1`.
- `v27` (in the MorphoCoverage goldens) has `suggestions` that differ only in case (`SRC` and
  `src`). They are copied as written and grouped by nothing.

## 6. Open questions (recommendation first)

1. **Name of the key.** *Recommend: keep `experiment`*, as the plan (MF-5) and the owner's
   wording name it. The alternative, `experiment_description` (the run manifest's key), would
   avoid a clash in name with MorphoCoverage's `Setup(experiment=...)` mapping and with the TOML
   forbidden field `experiment` (§4.7). The block lives in a JSON record that the TOML rules do
   not cover, so there is no conflict of meaning.
2. **Several preprocessing runs with different description bytes.** *Recommend: refuse unless
   the `description_sha256` values are equal* (§2.5). A weaker rule, accepting equal
   `conditions` and `repeats` digests and equal suggestions, would accept files that differ only
   in `display_name` or `used_ids`, but the block could then name only one of the SHA-256s. The
   case cannot arise through the run file today: a run file has one `preprocessing_run`.
3. **A version-2 export or a block-less described export in MC-2.** *Recommend: MC-2 refuses
   only the default.* MorphoCoverage does not default controls from such an export, says why,
   and still accepts controls the user declares explicitly by ID. Re-making the export with
   MF-5b gives the default.
4. **The resolver's `coverage` and `provenance.resolver_version` in the block** (plan 11-10
   §3.5). *Recommend: not in this block.* MC-2 does not use them, and the run manifest already
   records them per request (`channel_selection.py`, `mask_selection.py`). Add them with the
   MorphoCoverage item that reads the full / partial / unavailable classification, as a further
   `coverage.json` version.
5. **`display_name` for the report.** *Recommend: not now.* §4.8 says it is display only.
   MorphoCoverage already shows the folder label beside the ID (MC-1), and the block can gain a
   `display_names` map in a later version if the owner wants friendlier report text.
6. **FOVs in memory** (MF-5 open question 2). *Recommend: no block.* A block for them would
   need a description they do not have, and inventing one from given groups is exactly the
   folder-name inference this block exists to avoid.
