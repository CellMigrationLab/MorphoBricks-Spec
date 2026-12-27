# ADR 0011: one way to read, edit, save and pass settings, alone and through MorphoFeature

- **Status:** **Accepted** by the owner on 29 November 2026 ("Accept and merge"), as revised after that day's
  adversarial audit ([revision](#revision-after-the-adversarial-audit-of-29-november-2026); [owner decisions](#owner-decisions-of-29-november-2026)).
  Extended by [ADR 0007 revision R2](0007-run-folder-entry.md#revision-of-30-november-2026) (30 November 2026):
  `settings -o --run-folder`, `--set`, `entry_settings.json`, `ENTRY_SETTING_*`. Implemented: on 8 December 2026
  all nine bricks vendor the module on `main`, every copy the same blob ([pins](../pins.md#the-settings-module-adr-0011));
  see the [migration](#migration-one-pr-per-brick-no-release-until-all-of-wave-1-is-in-owner-decision).
  It made one contract of two first versions shipped that day: MorphoEmbed `main` `cf9c769` (PR 80; JSON, `_common`)
  and fiberfeatures PR 238 (TOML, `[common.<key>]`).
  Amended on 1 December 2026 by owner decisions 4 and 5 ([#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858)): readers for old data stay, and old setting names
  and aliases are removed before 1.0 (ADR 0002 AR10); the [migration](#migration-one-pr-per-brick-no-release-until-all-of-wave-1-is-in-owner-decision)
  table is the order of PRs inside [ADR 0007](0007-run-folder-entry.md) RE13's one wave, and `--settings` follows ADR 0007.
  Amended the same day by owner decision 9 ([#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301871279)): the migration table is reordered to ADR 0007 R4's order.
  Clarified the same day ([#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7302883526)): row 8, MorphoFeature, comes after the other bricks, and MorphoCoverage follows.
  Amended on 2 December 2026 by the owner decision of that day, recording what the v0.10.0 wave built
  ([amendment of 2 December 2026](#amendment-of-2-december-2026-as-built-in-v0100)): the section each brick's entry
  keys landed in, what MorphoFeature passes to a provider, MorphoRelate's `[input]`/`[output]` as settings sections
  (row 5), and MorphoFeature's TOML settings file (row 8). A proposal to give the entry keys one section name in the
  next minor is [ADR 0013](0013-one-entry-settings-section.md) (**accepted** 6 December 2026, effective at each brick's next minor).
  Amended on 21 December 2026 by the owner answers D1, D3 and iu-S2 ([amendment of 21 December 2026](#amendment-of-21-december-2026-strict---set-replay-and-one-atomic-writer)):
  `--set` is strict TOML with one parser in the module, `--set` replays a run's checked record into a new output folder,
  and the module holds the one atomic writer (new files get the umask mode).
  Amended on 25 December 2026 by the owner's answer of that day ([amendment of 25 December 2026](#amendment-of-25-december-2026-programs-that-do-not-fit-together)):
  the module says in a plain sentence that the installed programs do not fit together.
  Amended on 26 December 2026 by the owner decision of that day: a setting that has a default may be left out in every program;
  the default is used, recorded and listed ([ADR 0007 A16](0007-run-folder-entry.md#amendment-of-26-december-2026-a-setting-that-has-a-default-may-be-left-out)).
  Amended on 27 December 2026 by the owner decision of that day ([amendment of 27 December 2026](#amendment-of-27-december-2026-a-finished-output-is-not-replayed)):
  the replay of a run's record (iu-S2) is removed; for other settings a person writes a settings file.
- **Amends:** nothing normative of experiment-v1 or ADRs 0001–0008. It is **consistent with [ADR 0007](0007-run-folder-entry.md)
  RE5/E5**: the entry applies defaults only where the Spec defines one. A default declared under this ADR (manifest or defaults
  file) is documentation, a form hint and the brick's own fallback, and it is **never applied by MorphoFeature**: MorphoFeature
  passes only the values a settings file or the run file sets ([through MorphoFeature](#through-morphofeature)). *Amended 26
  December 2026: a brick's entry uses the declared default of a setting left out, and says so; MorphoFeature still passes only
  the values set, and lists the defaults the brick then uses.* It adds one row
  to the [conformance plan](../conformance-plan.md) §4 ("Brick settings").
- **Reference implementation:** [`tools/brick_settings.py`](../../tools/brick_settings.py),
  standard library only, with its tests in [`tools/test_brick_settings.py`](../../tools/test_brick_settings.py).

## The user story: load, modify, run
The owner's scenario (29 November 2026), which every part of this ADR must serve:

> Each brick declares its settings. Its own run can load them, modify them, then run.
> MorphoFeature checks what is installed, merges all the possible settings, which are loaded,
> modified, then run. As NucleiSky has different matchers, here we have different bricks.

**Three verbs, the same everywhere.** A brick manages them on its own; MorphoFeature offers the same three as the orchestrator when several bricks run together.

| Verb | One brick (`<package>.settings`) | Several bricks (`morphofeature.settings`) |
|---|---|---|
| **Load** | `load_settings(path=None)`: the brick's defaults, or a file merged onto them | `load_settings(path=None)`: one section per **installed** brick, compiled from their defaults files (without importing them), or a file merged onto that |
| **Modify** | `update_settings(settings, changes)`, or edit the file `save_settings` wrote | The same, with changes under each brick's section: `{"fiberfeatures": {"um": {"scales": [0.75, 1.5]}}}` |
| **Run** | The brick's entry on a validated run folder (ADR 0007: `<brick>.run_folder`, `<brick> run <run_folder>`) with these settings | `morphofeature run <run_folder> --settings FILE` ([ADR 0007](0007-run-folder-entry.md) RE11, R2; *aligned 1 December 2026, owner decision 5, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858)*): each request gets its brick's values through the same `request_parameters` |

The NucleiSky correspondence:
- MorphoFeature's compiled file is NucleiSky's `MATCHER_CONFIG`, with one section per brick instead of one per matcher.
- Each brick's `common` is NucleiSky's `_common`.
- A brick's own sub-sections (a model, a length unit, a mode) are chosen per request (the model) or per FOV (the calibration's unit), as NucleiSky picks the matcher's section.

The compiled file writes every default out, so everything a run uses is in the file the person saw and could edit. MorphoFeature never fills in a value that is in no file (owner decision, 29 November 2026). *Amended 15 December 2026: except the device, settled and passed by name ([ADR 0002](0002-shared-request-resolver.md#a-default-device-cuda-owner-decision-of-15-december-2026)).* *Amended 26 December 2026: a value in no file is the brick's default, applied by the brick; MorphoFeature's `check` and record list it ([ADR 0007 A16](0007-run-folder-entry.md#amendment-of-26-december-2026-a-setting-that-has-a-default-may-be-left-out)).*

## Context
On 29 November 2026 a survey of every brick's `main` found six ways of keeping defaults:
- a dataclass with `to_dict` only (fiberfeatures);
- constants read through `parameters.get(k, default)` (MorphoEmbed before PR 80);
- a TOML/JSON `load_config` plus an `init` draft (MorphoRelate);
- JSON `save_default_config` / `load_config` / `apply_overrides` (CellPatcher);
- `to_dict` / `from_dict` (normalization);
- none (preprocessing's Cellpose settings).

MorphoFeature's manifest schema refused `default` and `unit`. So MorphoFeature copied some brick defaults by hand (`notebook_fibres.py` copies fiberfeatures' pixel defaults) and hid the rest in prose.

The owner asked for one strategy, the same for a brick run on its own and through MorphoFeature, modelled on the lab's NucleiSky:
- one defaults dictionary with a common section and one section per mode;
- a loader that deep-merges a partial user file onto the defaults;
- the effective settings written next to the results.

## Decision

### Two files
1. **The defaults file**: brick package data, for example `src/<package>/defaults.toml`. It is the brick's single source of defaults.

   ```toml
   settings_version = 1

   [common.device]
   default = "cpu"
   unit = ""
   help = "Compute device: cpu or cuda."

   [um.scales]
   default = [0.5, 1.0]
   unit = "um"
   help = "Ridge scales in micrometres (owner decision c04, 29 Nov 2026)."

   [common.nematic_sigma]   # no default: off unless set
   unit = "length_unit"
   help = "Smoothing of the local nematic order."
   ```

   - One table per setting, `[<section>.<key>]`, holding exactly `help` (non-empty), `unit` (a string) and, unless the setting is off by default, `default`.
   - `unit` is free text. `"1"` means dimensionless. `""` is for text, switches and structured values. There is no fixed list (owner decision on MorphoFeature PR 292).
   - Section `common` is required: what every request of the brick shares. Other sections are the brick's own: a model (MorphoEmbed), a length unit (fiberfeatures `pixels` and `um`), a mode (CellPatcher `cell`, `grid`). *Amended 2 December 2026 (owner decision of 2 December 2026): in v0.10.0 each entry's own keys are in a section of the brick's choosing ([table](#amendment-of-2-december-2026-as-built-in-v0100)).*
   - A test in the brick keeps the file equal to its configuration dataclass's field defaults, so there is one source.

2. **A settings file**: what a person edits, writes, shares and archives.

   ```toml
   settings_version = 1

   [common]
   device = "cuda"

   [cell_dino_vitl16_hpa_sc]
   model_channels = {nucleus = "Dapi", microtubules = "Actin", protein = "VECAD", er = "pMLC"}
   ```

   - Plain `key = value` lines under `[common]` and any section. It may keep only what it changes.
   - **TOML** (owner decision). JSON is read by suffix during the migration, because MorphoEmbed's first version writes JSON.

### One module, the same in every brick
Each brick vendors [`tools/brick_settings.py`](../../tools/brick_settings.py) byte for byte as `src/<package>/_brick_settings.py`. It exposes:

| Function | Does |
|---|---|
| `read_defaults(source)` | Reads a defaults file into `{section: {key: Entry(default, unit, help, has_default)}}`; refuses a malformed one |
| `default_settings(defaults, sections=None)` | The settings at their defaults; a setting off by default is left out |
| `load_settings(source, defaults, sections=None)` | Merges a settings file or mapping onto the defaults (see below) |
| `update_settings(settings, changes, defaults)` | The "modify" step: changes merged into loaded settings, with the same refusals as loading |
| `set_values(source, defaults)` | Only the values a file sets, checked like loading, with no default added: what MorphoFeature passes |
| `request_parameters(settings, section=None)` | The flat parameters of one request: `common` overlaid with `section` |
| `save_settings(settings, path)` | Writes the whole effective settings (TOML, or JSON by suffix), atomically; read back before writing |
| `parse_set(items)` | *Added 21 December 2026 (D1):* the one `--set SECTION.KEY=VALUE` parser, strict TOML; `SetError`, code `ENTRY_SETTING_INVALID`. *Amended 27 December 2026: `apply_set` is removed; `update_settings` merges the changes* |
| `replay_settings`, `write_replay` | *Added 21 December 2026 (iu-S2), removed 27 December 2026 ([amendment](#amendment-of-27-december-2026-a-finished-output-is-not-replayed))* |
| `write_atomic(path, data)`, `write_via_temp(path, writer)`, `output_mode(path)` | *Added 21 December 2026 (D3):* the one atomic writer; a new file gets `0666` without the umask, a replaced file keeps its mode |
| `explain_misfit(program)` | *Added 25 December 2026:* around a program's imports (`with`) or on a function (decorator): an `ImportError` from preprocessing gets a plain sentence when the installed programs do not fit together |

How `load_settings` merges and refuses:
- mappings merge key by key;
- an unknown section, key or nested key is refused, naming it;
- a mapping whose default is empty (a channel map) is free-form;
- a `settings_version` other than 1 is refused.

The module checks **structure only**. The brick's configuration object still validates every value: types, ranges, units against calibration.

**Names carry no brick name**: every brick exposes the same names (`load_settings`, `update_settings`, `save_settings`, `request_parameters`), and the package is the namespace (`fiberfeatures.settings.load_settings`, `morphoembed.settings.load_settings`), so MorphoFeature, notebooks and declared tools treat every brick the same way, as NucleiSky treats every matcher (owner question, 29 November 2026). A notebook using several bricks imports by module: `from fiberfeatures import settings as fibre_settings`. Each brick wraps the module in its own public `<package>.settings` with brick-specific selectors, as MorphoEmbed's `load_settings(path, model_ids)` and fiberfeatures' `load_settings(source, length_unit=...)` already do. Each brick offers `<brick> settings [selectors] -o FILE` on its command line where it has one.

### Vendoring
- **The copy has its own pin**, independent of the fixtures pin (`tests/spec_fixtures/PIN.toml`), so re-vendoring the module never forces a fixture re-pin:
  - [`tools/vendor_settings.py`](../../tools/vendor_settings.py) `--into <brick root> --package <pkg> [--commit SHA]` copies `tools/brick_settings.py` from the git objects of a Spec commit to `src/<pkg>/_brick_settings.py`, and writes `src/<pkg>/_brick_settings.PIN` (the commit and the git blob ID);
  - the brick copies [`tools/brick_templates/test_brick_settings_pin.py`](../../tools/brick_templates/test_brick_settings_pin.py), which hashes the copy like git (CRLF normalised to LF) and fails on any byte changed;
  - `vendor_settings.py --check` proves the PIN is what the Spec holds at that commit.
- **Each brick declares the copy's layer** as `"<pkg>._brick_settings" = "io"` (it reads and writes files). The copy fits a line length of 100 and passes the shared code rules (Spec test).
- **The copy is runtime code, not a test fixture.** This is the one exception to "the copy is a test fixture, not a runtime dependency", made because it avoids a new package. The other way would have been a new dependency edge: preprocessing is not below normalization, and CellPatcher and MorphoCoverage depend on neither. That would have bound every settings change to a release-and-re-pin wave.
- **Changing it is a Spec PR.** Every brick then re-vendors it in its next pin.

### Through MorphoFeature
1. **Manifests.** A manifest's `parameters.<name>` may declare `default`, `unit` and `help` (MorphoFeature PR 292), **declaration only**. A brick test keeps them equal to its defaults file. A setting whose default depends on the unit (fiberfeatures' lengths) declares no manifest default and stays required with a physical calibration.
2. **Run file.** `bricks: <provider>:` may name a settings file, `settings: path`, besides or instead of inline values:
   - **only set values are passed:** the values the file and the inline block set. MorphoFeature never fills in a declared default that is in no file (owner decision; ADR 0007 RE5). *Amended 15 December 2026: except the device, settled and passed by name ([ADR 0002](0002-shared-request-resolver.md#a-default-device-cuda-owner-decision-of-15-december-2026)).* `morphofeature settings --write` writes every default out (a default `cuda` as a comment, ADR 0002), so a run from a compiled file passes all of them but that device, visibly. *Amended 26 December 2026: a setting left out is the brick's default, applied by the brick, listed by `check` and in the record ([ADR 0007 A16](0007-run-folder-entry.md#amendment-of-26-december-2026-a-setting-that-has-a-default-may-be-left-out));*
   - **declared keys only:** a key the manifest does not declare is refused, named, before any read. A brick run alone may accept more keys (its own output paths, for example); a brick declares in its manifest every key a pipeline user should set. *Amended 2 December 2026 (owner decision of 2 December 2026, [amendment](#amendment-of-2-december-2026-as-built-in-v0100)): MorphoFeature passes a provider only `common` and the request's section; a key of any other section that is undeclared and at its default is left out, and any other value is refused;* *Amended 16 December 2026 (owner decision): except `common.channel_ids`, and the old entry sections until each brick has moved ([ADR 0007 A13](0007-run-folder-entry.md#amendment-of-16-december-2026-a-bricks-channel_ids-through-morphofeature));*
   - inline values override the file;
   - MorphoFeature reads the brick's defaults file from the installed package without importing the brick (`find_spec`, as it finds manifests);
   - the manifest's `settings` block names the file and how a request's section is chosen: `{"defaults": "defaults.toml", "section_by": "feature" | "calibration_unit" | null}`. MorphoEmbed uses `feature` (the model ID). fiberfeatures uses `calibration_unit`: each FOV's calibration picks `pixels` or `um`, and `length_unit` is not a setting in the file. The brick alone chooses it the same way;
   - each request gets `request_parameters(settings, <its section>)`, restricted to the set values above.
3. **Record.** The run records the effective settings file of every brick (`settings_used/<provider>.toml`). A rerun from it gives the same parameters. *Amended 2 December 2026 (owner decision of 2 December 2026, [ADR 0007 A7](0007-run-folder-entry.md#a7-morphofeature)): MorphoFeature's own settings file is TOML (it was YAML); its output always holds `settings_used.json`, and also `settings_used.toml` when TOML can hold every value (TOML has no null).*
4. **Compiler.** `morphofeature settings --write FILE` writes one file for all installed providers, in pipeline order, from their defaults files. The notebook form is built from the same tables: one tab per brick, one widget per key, the help as the tooltip, the unit beside the box.

A brick run alone with a settings file and the same brick run by MorphoFeature with that file get the same parameters, because both go through `request_parameters` of the same module.

## Migration (one PR per brick; no release until all of wave 1 is in, owner decision)
Already in `main`: MorphoFeature PR 292 (manifest `default`, `unit` and `help`) and fiberfeatures PR 238 (the defaults-file shape). Neither MorphoEmbed's nor fiberfeatures' first settings file is released, so both change freely: no aliases.

*Amended 1 December 2026 (owner decision 5, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858)): [ADR 0007](0007-run-folder-entry.md) RE13 (D3) rules. One wave carries the ADR 0011 settings, the run-folder entries and the ADR 0012 moves, with preprocessing v0.10.0; this table is the order of the PRs inside that wave, and its "Released" column is superseded by that wave.* *Amended 1 December 2026 (owner decision 9, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301871279)): the rows are in ADR 0007 R4's order; the wave opens with a normalization release that implements histogram schema 6 ([ADR 0008](0008-plane-histograms-v6.md)), which every brick pins. Rows keep their numbers, which other ADRs cite.*

| Row | Brick | What changes | Released |
|---|---|---|---|
| 1 | normalization | `NormalizationSettings` defaults file. Scope words `biological_repeat \| fov \| plane \| patch`, default `biological_repeat`: `plane` is new code, and `image` stays readable as `fov` | **first** (minor) |
| 6 | preprocessing | The Cellpose `Settings` and the notebook's widget defaults | after 1 |
| 2 | CellPatcher | Sections `common` (filters, export, extraction, normalization, matching sub-tables), `cell`, `grid`, `random`, `whole_fov`; `mode` is the selector. Scope words as in 1 (`normalization.py`). Package data in `setup.py`. `save_default_config` / `load_config` / `save_config_for_mode` stay as wrappers. `run_config.json` is a run record, out of scope. `cell.exclude_border` becomes `keep_border_objects` (inverted; [ADR 0012](0012-run-level-fits-and-patch-sets.md) FP9) | after 1 |
| 3 | MorphoEmbed | Top-level sections, one per model (lifted from `models:`); `common`; TOML (JSON read). A **generated, committed** `defaults.toml` for the 101 models, tested equal to `models.json`. `model_channels` is free-form; `cellpatcher` and `normalization` deep-merge | wave 1 |
| 4 | fiberfeatures | Sections chosen by calibration (`section_by: calibration_unit`), `length_unit` out of the file; the vendored module; `request_parameters` | wave 1 |
| 5 | MorphoRelate | Only `[analysis]` (`AnalysisConfig`) becomes the settings section. `[input]`/`[output]` stay its project file, and `run_config.json` stays readable. `<CHOOSE:…>` keeps meaning required. *Amended 2 December 2026 (owner decision of 2 December 2026): the project-file CLI is removed in v0.10.0, and `[input]` and `[output]` are settings sections of the entry ([amendment](#amendment-of-2-december-2026-as-built-in-v0100))* | wave 1 |
| 7 | MorphoObjects, MorphoCoverage | Manifest help (MorphoObjects); `ObjectiveConfig` and `CalibrationSettings` (MorphoCoverage, later, after row 8) | wave 1 / later |
| 8 | MorphoFeature | Vendor the module; `settings:` in the run file; the record; the compiler; the form from manifests (removes the copied brick defaults in `notebook_fibres.py`, `notebook_choices.py` and `notebook_form.py`). *Amended 2 December 2026 (owner decision of 2 December 2026, [ADR 0007 A7](0007-run-folder-entry.md#a7-morphofeature)): its own settings file is TOML, like every brick's (it was YAML); the run-file CLI is removed in v0.10.0, and `morphofeature run\|check <run_folder> --settings FILE` is the only command-line route* | after the other bricks; MorphoCoverage follows (owner clarification of 1 December 2026, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7302883526)) |

Percentile copies (normalization `DEFAULT_PERCENTILE`, CellPatcher, MorphoEmbed's static manifest) stay, held equal by tests. MorphoFeature's `normalization_scope` check accepts `image` and `fov` during the transition. Old files stay readable indefinitely; only writing old shapes stops. *Amended 1 December 2026 (owner decision 4, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858); [ADR 0002](0002-shared-request-resolver.md) AR10): readers for old data stay, so existing runs remain readable; old setting names and aliases (such as `image` read as `fov`, row 1) are removed before 1.0.*

## Amendment of 2 December 2026: as built in v0.10.0

**Owner decision of 2 December 2026**, effective in v0.10.0. The [user story](#the-user-story-load-modify-run) names
`common` and each brick's own sections (a model, a unit, a mode). Each entry's own keys ([ADR 0007](0007-run-folder-entry.md))
landed in a section of the brick's choosing:

| Brick | Entry keys in |
|---|---|
| CellPatcher | its mode sections and `[cell]` |
| MorphoObjects | `[objects]` |
| MorphoEmbed | `[run]` |
| fiberfeatures | `[run]` |
| MorphoRelate | `[input]`, `[output]` |
| MorphoCoverage | `[common]` (with `[objective]`, `[rare]`, `[calibration]` settable) |

- **What MorphoFeature passes a provider:** only `common` and the request's section (by `section_by`). A key of any other
  section that is undeclared and at its default is left out; any other value is refused. *MorphoFeature as built differs
  (it leaves out and lists every key of such a section); [ADR 0007 A13](0007-run-folder-entry.md#amendment-of-16-december-2026-a-bricks-channel_ids-through-morphofeature),
  accepted 16 December 2026, makes that the rule for the old entry sections until each brick has moved.*
- **MorphoRelate (row 5).** Row 5 said that only `[analysis]` becomes settings and that `[input]`/`[output]` stay its
  project file. As built, the project-file CLI is removed in v0.10.0, and `[input]`/`[output]` are settings sections of
  the entry.
- **MorphoFeature (row 8).** Its own settings file is TOML, like every brick's (it was YAML). The rest of what the wave
  built for MorphoFeature (the removed run-file CLI, `settings_used.json` and `settings_used.toml`, one provider-manifest
  digest per provider, one border rule per run) is in [ADR 0007 A7](0007-run-folder-entry.md#a7-morphofeature).

Five conventions for one idea is what [ADR 0013](0013-one-entry-settings-section.md) (**accepted** 6 December 2026, effective at each brick's next minor) replaces, in the
next minor, by one `[entry]` section.

## Amendment of 21 December 2026: strict `--set`, replay, and one atomic writer

**Owner answers D1, D3 and iu-S2 of 21 December 2026**, after the duplication audit of that day found seven
`--set` parsers with five behaviours and more than fourteen atomic writers, some leaving files `0600`.
They take effect in each brick when it re-vendors the module (the WAVE1 re-pin); the bricks then delete their own copies.

- **D1, strict `--set`.** `--set SECTION.KEY=VALUE` is a TOML dotted key of at least two parts, on one line, and one TOML
  value, which may span lines where TOML allows it (an array). Deeper parts of the key name nested keys, merged like a
  settings file; the value is a quoted string, number, boolean, array or inline table. Text that is not TOML is refused with
  `ENTRY_SETTING_INVALID`, never taken as a string; no `common.` is stripped and no bare key is given a section; a key set
  twice is refused. Every bad item is named in one refusal. One implementation, `parse_set` / `apply_set` in this module;
  `SetError` carries the code.
  **Behaviour change for CellPatcher users:** `--set common.mode=fov` without quotes stops working; quote the text:
  `--set 'common.mode="fov"'` (the refusal shows this form). MorphoFeature users: a bare `--set key=value` and a dropped
  leading `common.` stop working; write `SECTION.KEY`.
- **iu-S2, `--set` replays a run.** *Removed 27 December 2026 ([amendment](#amendment-of-27-december-2026-a-finished-output-is-not-replayed)).* `--set` never edits the file a person edits and never overwrites a run. It replays
  the parent run's checked settings record (`settings_used.toml`, else `settings_used.json`), with the overrides on top,
  into a **new** output folder (an existing one is refused), whose `settings_replay.json` records the parent run, the
  record's name and SHA-256, the `--set` items and the changes they made (`replay_settings`, `write_replay`).
  The settings are the recorded ones: a setting with a default that neither the record nor `--set` holds is refused
  by name, never given today's default. *(Accepted by the owner on 22 December 2026.)* A key inside a setting that is a table is not refused, because it may not apply
  (`percentiles` with `method = "minmax"`): the table is passed as recorded, plus `--set`, and the brick resolves it as
  in any settings file, so a nested key added in a later version gets that version's default. Two record files must
  agree; an output inside the parent run is refused.
- **D3, one atomic writer.** `write_atomic` (text or bytes) and `write_via_temp` (a writer that takes a path, such as
  Parquet) write a temporary file in the same folder and replace the target; on a failure to write or replace, the old
  file stays and no temporary file remains (with `sync`, a failed flush of the folder is raised after the replace, with
  the new file in place). A new file gets the process umask mode (`0666` without the umask, as a plain `open()`), not
  the temporary file's `0600`; a replaced file keeps its mode. `save_settings` uses it.

## Amendment of 25 December 2026: programs that do not fit together

**Owner's answer of 25 December 2026.** With a preprocessing that is too old, a program stops with a bare `ImportError`
that says nothing about versions. The explanation cannot live in preprocessing, because the too old one would not have it;
so it is one function of this module, `explain_misfit`, which every program already carries:

> cellpatcher needs morphobricks-preprocessing at 81e692a; 0.11.3 (commit 79c1ea6) is installed. The programs in this
> environment do not fit together: make a new environment and install them all again.

- **When.** Only for an `ImportError` or `ModuleNotFoundError` that names `morphobricks_preprocessing`, one of its modules,
  or a name missing in it. Every other error passes unchanged, also one that preprocessing's own imports raise. Nothing is
  said when versions merely differ, nor when the commit or tag the program requires is the one installed: the fault is
  then in the code, not in the environment.
- **What is raised.** An error of the same class, with the original error as its cause. When one program calls another,
  the sentence names the program whose import failed, once.
- **What the program needs** is read from its own installation record (`Requires-Dist`), so no second list of versions is
  kept: the commit (7 characters), or the tag when the requirement names a tag. Without a record (a source folder) or
  without a revision it reads "needs another version of morphobricks-preprocessing".
- **What is installed** is preprocessing's own record: its version, with the commit when it was installed from git; "an
  unknown version" when it has no record; "it is not installed" when Python does not find it.
- **Use.** `with explain_misfit("<package>"):` around the imports that load preprocessing when the program starts, and
  `@explain_misfit("<package>")` on the functions that load it later. Each brick adds it, with a test, at its next
  re-vendoring.

## Amendment of 27 December 2026: a finished output is not replayed

**Owner decision of 27 December 2026**, before the release: the replay of iu-S2 is removed. No program called it, and no
guide showed it.

- **Removed from the module:** `replay_settings`, `write_replay`, `Replay`, `REPLAY_RECORD`, `REPLAY_VERSION`, and
  `apply_set`, which only the replay called. No program writes or reads `settings_replay.json`.
- **Checks that go with it,** because only the replay made them: the parent run holds a settings record; its two record
  files agree, in type too; the record holds every setting that has a default; the output folder is new and not inside the
  parent run; a replay record is never replaced.
- **What a person does instead:** write a settings file (`<brick> settings -o FILE`, or a copy of the finished output's
  `settings_used.toml`), change it, and run with `--settings FILE` and a new output folder.
- **What stays:** `parse_set` and `--set` on an ordinary run; an earlier output given as `--settings`, with its recorded
  settings; the reuse of a finished output when nothing changed, and the refusal to write over one that differs
  ([ADR 0007](0007-run-folder-entry.md) RE10); every record of settings and versions. No value, default or record changes.
- **Order.** The Spec first, with a merge commit, because each brick's pin names the Spec commit; then the bricks, in any
  order.

## Conformance
- **In the Spec:** `tools/test_brick_settings.py` covers:
  - defaults with unit, help and off-by-default settings;
  - a partial merge, including nested and free-form mappings;
  - `request_parameters`;
  - refusals of unknown sections, keys and nested keys, of another version, and of malformed defaults files;
  - `update_settings` (the modify step);
  - save → load round-trips in TOML and JSON, and an explicit None kept in JSON and refused in TOML;
  - unwritable values refused before writing;
  - strict `--set` (quoted and unquoted strings, `common.mode=fov` refused, arrays, inline tables, dotted keys, a key
    set twice), and the atomic writer's mode (equal to the umask's) and its failure path (21 December 2026; the replay
    and its tests removed 27 December 2026);
  - `explain_misfit`: each sentence, the cause kept, and every other error unchanged (25 December 2026);
  - lines within 100 characters, and the standard library only.
- **The vendoring tool:** `tools/test_vendor_settings.py`.
- **In each brick:**
  1. the vendored copy is byte-identical to its PIN (the template test);
  2. the defaults file equals the configuration dataclass (one source; the copies are held equal by tests);
  3. every manifest `default` equals the defaults file;
  4. load, save, load again, then `request_parameters`: the same parameters as the brick computes alone;
  5. through MorphoFeature: the same parameters as the brick alone with the same file, an undeclared key refused, and a default that is in no file not passed. *Amended 16 December 2026 (owner decision): `common.channel_ids` is the exception ([ADR 0007 A13](0007-run-folder-entry.md#amendment-of-16-december-2026-a-bricks-channel_ids-through-morphofeature)).*

## Alternatives considered
- **The machinery in preprocessing:** rejected. normalization is below preprocessing, CellPatcher and MorphoCoverage do not depend on it, and its releases are the heaviest.
- **The machinery in normalization:** workable, since it is a real import and almost every brick has it. Rejected by the owner (29 Nov) for release coupling.
- **A new `morphobricks-settings` package:** cleanest import, but one more repository to release and pin.
- **A graph file as the settings format:** rejected (owner decision). The pipeline graph is generated from the manifests, for provenance and caching; people edit one layered file.

## Owner decisions of 29 November 2026
1. Manifests may declare `default`, `unit` and `help`, kept equal to the brick's defaults by a test.
2. Defaults files are TOML.
3. fiberfeatures adopts c04 (scales 0.5/1.0 µm, `sigma_in` 0.26 µm, denoise 0.2 µm) as its micrometre default.
4. The shared normalisation scope words are `biological_repeat | fov | plane | patch`, default `biological_repeat`.
5. The pipeline graph is generated only.
6. A shared strategy for all bricks, the same alone and through MorphoFeature. The contract lives in the Spec; the machinery is a vendored copy.
7. The shared section is named `common`.
8. **Migrate every brick first, then one release wave** ("Neither yet": no release of MorphoEmbed or fiberfeatures before the migration).
9. **MorphoFeature passes only set values;** declared defaults are never injected (keeps PR 292 and ADR 0007). *Since 26 December 2026 the defaults the bricks then apply are listed (ADR 0007 A16).*
10. **The user story is load, modify, run:** the same three verbs for a brick alone and for MorphoFeature over the installed bricks.

## Open questions
*Q1 (the shared section's name: `common`) and Q2 (JSON files stay readable indefinitely; only writing them stops) are decided; see [Owner decisions](#owner-decisions-of-29-november-2026) and [Migration](#migration-one-pr-per-brick-no-release-until-all-of-wave-1-is-in-owner-decision). The questions are in git history.*

## Revision after the adversarial audit of 29 November 2026
*The audit's four blockers and ten important points are answered in the sections above (Through MorphoFeature, Vendoring, Migration, Conformance); the point-by-point list is in git history.* One answer is stated only here: MorphoFeature's `families.py` is not settings and stays as it is.
