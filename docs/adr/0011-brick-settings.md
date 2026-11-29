# ADR 0011: one way to read, edit, save and pass settings, alone and through MorphoFeature

- **Status:** **Proposed.** It encodes the owner's decisions of 29 November 2026 ([below](#owner-decisions-of-29-november-2026)).
  Not implemented in any brick yet. Two bricks shipped a first version the same day, in different shapes:
  - MorphoEmbed `main` `cf9c769` (from its PR 80): `morphoembed.settings`, JSON with a `_common` section;
  - fiberfeatures PR 238 (open): `fiberfeatures.settings`, TOML with `[common.<key>]` tables.

  This ADR makes them one contract.
- **Amends:** nothing normative of experiment-v1 or ADRs 0001–0008. Once accepted, it adds one row to the
  [conformance plan](../conformance-plan.md) §4 ("Brick settings").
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
| **Run** | The brick's entry on a validated run folder (ADR 0007: `<brick>.run_folder`, `<brick> run <run_folder>`) with these settings | `morphofeature run` with `settings:` naming the file: each request gets its brick's values through the same `request_parameters` |

The NucleiSky correspondence:
- MorphoFeature's compiled file is NucleiSky's `MATCHER_CONFIG`, with one section per brick instead of one per matcher.
- Each brick's `common` is NucleiSky's `_common`.
- A brick's own sub-sections (a model, a length unit, a mode) are chosen per request (the model) or per FOV (the calibration's unit), as NucleiSky picks the matcher's section.

The compiled file writes every default out, so everything a run uses is in the file the person saw and could edit. MorphoFeature never fills in a value that is in no file (owner decision, 29 November 2026).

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
   - Section `common` is required: what every request of the brick shares. Other sections are the brick's own: a model (MorphoEmbed), a length unit (fiberfeatures `pixels` and `um`), a mode (CellPatcher `cell`, `grid`).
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
| `request_parameters(settings, section=None)` | The flat parameters of one request: `common` overlaid with `section` |
| `save_settings(settings, path)` | Writes the whole effective settings (TOML, or JSON by suffix), atomically; read back before writing |

How `load_settings` merges and refuses:
- mappings merge key by key;
- an unknown section, key or nested key is refused, naming it;
- a mapping whose default is empty (a channel map) is free-form;
- a `settings_version` other than 1 is refused.

The module checks **structure only**. The brick's configuration object still validates every value: types, ranges, units against calibration.

Each brick wraps the module in its own public `<package>.settings` with brick-specific selectors, as MorphoEmbed's `load_settings(path, model_ids)` and fiberfeatures' `load_settings(source, length_unit=...)` already do. Each brick offers `<brick> settings [selectors] -o FILE` on its command line where it has one.

### Vendoring
- **The copy is pinned like the Spec fixtures** ([vendoring](../vendoring.md)): a brick test compares the git blob ID of `_brick_settings.py` with the one recorded for its pinned Spec commit, and fails on any byte changed.
- **The copy is runtime code, not a test fixture.** This is the one exception to "the copy is a test fixture, not a runtime dependency", made because it avoids a new package. The other way would have been a new dependency edge: preprocessing is not below normalization, and CellPatcher and MorphoCoverage depend on neither. That would have bound every settings change to a release-and-re-pin wave.
- **Changing it is a Spec PR.** Every brick then re-vendors it in its next pin.

### Through MorphoFeature
1. **Manifests.** A manifest's `parameters.<name>` may declare `default`, `unit` and `help` (MorphoFeature PR 292). A brick test keeps them equal to its defaults file.
2. **Run file.** `bricks: <provider>:` may name a settings file, `settings: path`, besides or instead of inline values:
   - inline values override the file;
   - MorphoFeature reads the brick's defaults file from the installed package without importing the brick, as it reads manifests;
   - it gives each request `request_parameters(settings, <the request's section>)`. The manifest declares which section a request uses: `settings.section_by: feature` (MorphoEmbed: the model) or `parameter:<name>` (fiberfeatures: `length_unit`).
3. **Record.** The run records the effective settings file of every brick (`settings_used/<provider>.toml`). A rerun from it gives the same parameters.
4. **Compiler.** `morphofeature settings --write FILE` writes one file for all installed providers, in pipeline order, from their defaults files. The notebook form is built from the same tables: one tab per brick, one widget per key, the help as the tooltip, the unit beside the box.

A brick run alone with a settings file and the same brick run by MorphoFeature with that file get the same parameters, because both go through `request_parameters` of the same module.

## Migration (one PR per brick, in this order)
1. **MorphoFeature PR 292** (manifest `default`, `unit` and `help`): already open.
2. **fiberfeatures PR 238**: already follows the defaults-file shape. Follow-up: vendor `_brick_settings.py`, add `request_parameters`, then declare the manifest defaults.
3. **MorphoEmbed:**
   - rename `_common` to `common`;
   - write TOML (keep reading JSON);
   - move help and units into a defaults file;
   - vendor the module, keeping `request_parameters`.
4. **CellPatcher:** keep `save_default_config` / `load_config` as aliases; sections `common`, `cell`, `grid`, `random`.
5. **MorphoRelate:** `load_config` reads the settings file; `init` writes one.
6. **normalization** (`NormalizationSettings`) and **preprocessing** (the Cellpose `Settings`).
7. **MorphoFeature:** the run file's `settings:`, the record, the compiler, then the form from manifests (removes `notebook_fibres.py`'s copied defaults).

One shared vocabulary goes in with step 3: normalisation scope `biological_repeat | fov | plane | patch`, default `biological_repeat` (owner decision of 29 November 2026).

## Conformance
- **In the Spec:** `tools/test_brick_settings.py` covers:
  - defaults with unit, help and off-by-default settings;
  - a partial merge, including nested and free-form mappings;
  - `request_parameters`;
  - refusals of unknown sections, keys and nested keys, of another version, and of malformed defaults files;
  - save → load round-trips in TOML and JSON;
  - unwritable values refused before writing;
  - the standard library only.
- **In each brick:**
  1. the vendored copy is byte-identical;
  2. the defaults file equals the configuration dataclass;
  3. the manifest equals the defaults file;
  4. `request_parameters` of a saved effective file reproduces the brick's own parameters.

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

## Open questions
1. ~~The shared section's name.~~ **Decided 29 November 2026: `common`.** MorphoEmbed renames its `_common` (migration step 3).
2. How long JSON settings files stay readable: proposed, until every brick has migrated.
