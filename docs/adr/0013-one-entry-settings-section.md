# ADR 0013: one settings section for each brick's entry keys

- **Status:** **Accepted** (owner decision of 6 December 2026). Proposed on 2 December 2026, following the owner
  decisions of that day that recorded how the v0.10.0 wave placed each entry's keys ([ADR 0011 amendment of 2 December
  2026](0011-brick-settings.md#amendment-of-2-december-2026-as-built-in-v0100)). **Effective at each brick's next minor
  after v0.10.0**; v0.10.0 ships as that amendment records. *Amended 21 Dec 2026 (stale status line, owner
  answers of 21 Dec afternoon): "next minor after v0.10.0" is superseded by the [amendment of 16 December
  2026](#amendment-of-16-december-2026-the-placements-of-this-release): all six bricks move their keys
  together, each in its release of the coordinated release.* Its two questions were answered by the owner on
  2 December 2026 ([owner answers](#owner-answers-of-2-december-2026)): the name is `entry`, and the shared keys go in
  `[common]`. [ADR 0014](0014-single-route.md) G12 checks the shared keys' section.
  Amended on 16 December 2026 by the owner decisions of that day ([amendment](#amendment-of-16-december-2026-the-placements-of-this-release)):
  all six bricks move their keys in this release; `channels` is renamed `channel_ids`; the placements of CellPatcher,
  MorphoEmbed and MorphoCoverage are settled.
  *Amended 21 Dec 2026, owner answer D1:* `--set` takes strict TOML everywhere, with `ENTRY_SETTING_INVALID` and no `common.`
  stripping ([ADR 0011](0011-brick-settings.md)); D3 (umask mode for atomic writes) is stated there too.
- **Amends:** [ADR 0011](0011-brick-settings.md) (the sections of a settings file; "Through MorphoFeature",
  item 2) and [ADR 0007](0007-run-folder-entry.md) (R2's declaration keys, [A1](0007-run-folder-entry.md#a1-where-the-entrys-declaration-lives);
  MorphoFeature's passing rule, [A7](0007-run-folder-entry.md#a7-morphofeature)). No fixture, golden or validator changes
  (`python -I tools/audit/refval.py fixtures .` unchanged): settings files are not description TOML.
- **Base:** MorphoBricks-Spec `main` `a86653b`.

## Context

ADR 0011 names `common` (what every request of a brick shares) and each brick's own sections (a model, a unit, a mode).
ADR 0007's entries added keys that are neither: how to run on a folder (which channels, which object set, where to write,
which features). In v0.10.0 each brick put them in a section of its choosing, five conventions for one idea:

| Brick | Entry keys in (v0.10.0) |
|---|---|
| CellPatcher | its mode sections and `[cell]` |
| MorphoObjects | `[objects]` |
| MorphoEmbed | `[run]` |
| fiberfeatures | `[run]` |
| MorphoRelate | `[input]`, `[output]` |
| MorphoCoverage | `[common]` (with `[objective]`, `[rare]`, `[calibration]` settable) |

MorphoFeature passes a provider only `common` and the request's section (by `section_by`). To tell an entry's keys from a
provider's without per-brick knowledge, it relies today on "undeclared and at its default": a key of another section that
is undeclared and at its default is left out, and any other value is refused.

## Decision

Each brick's entry-only keys (the ones that are neither shared request parameters nor a model, unit or mode section) go in
**one section with a fixed name, `[entry]`, in every brick** (the name decided by the owner on 2 December 2026, answer 1).
Keys that several entries use (`channel_ids`, `device`, `keep_border_objects`) are not entry-only: they go in `[common]`
(answer 2).

Reasons:

1. **One rule for MorphoFeature.** It passes a provider only `common` and the request's section, and it needs to know
   which keys are the entry's without per-brick knowledge. Today it relies on "undeclared and at its default"; one fixed
   name makes that rule explicit.
2. **One rule for people.** The settings file of every brick reads the same way:
   - `[common]` is what every request shares;
   - the brick's own sections are its model, unit or mode;
   - `[entry]` is how to run on a folder.
3. **Five conventions today** ([context](#context)) for one idea.

## Migration

Each brick moves its entry keys to `[entry]` in the same minor:

- an old section name is refused like any unknown name, with the known names (settings files are short, and
  `settings -o` rewrites them) *(amended 25 December 2026, owner)*;
- `entry_settings.json` keys change to `entry.<key>`;
- the records' `settings` part changes accordingly, so earlier outputs are not reused across the change (a new brick
  version is not reused anyway);
- MorphoFeature drops its "undeclared and at its default" tolerance for sections other than `common`, the request's
  section and `entry`, and never passes `entry` to a provider.

## Alternative

**Keep each brick's own section (v0.10.0 as built).** It needs no migration, but MorphoFeature keeps a tolerance rule
instead of a name, and a person reads a different layout in each brick's settings file. Rejected by the owner on
6 December 2026, with this ADR's acceptance.

## Owner answers of 2 December 2026

| # | Question | Answer |
|---|---|---|
| 1 | The name: `entry` or `run` | **`entry`**. MorphoEmbed and fiberfeatures, whose entry keys are in `[run]` in v0.10.0, move them to `[entry]` like every other brick |
| 2 | Shared keys that several entries use (`channel_ids`, `device`, `keep_border_objects`): `[entry]` or `[common]` | **`[common]`**. MorphoFeature passes them to providers with the rest of `common`; `keep_border_objects` stays under the one border rule per run ([ADR 0007 A7](0007-run-folder-entry.md#a7-morphofeature)). *Amended 16 December 2026 (owner decision): `channel_ids` is passed only to a provider that declares it; the requests name the channels ([ADR 0007 A13](0007-run-folder-entry.md#amendment-of-16-december-2026-a-bricks-channel_ids-through-morphofeature))* |

No question is open. Accepted by the owner on 6 December 2026.

## Amendment of 16 December 2026: the placements of this release

*Owner decisions of 16 December 2026 (recorded with [PR #137](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/137)).*

- **When.** All six bricks with an entry move their keys in this release, together. The [migration](#migration) applies to
  each as written.
- **`channels` is `channel_ids`.** MorphoObjects, MorphoEmbed and MorphoRelate rename their setting `channels` to
  `channel_ids`, and put it in `[common]`. The old name is refused like any unknown name, with the known names, like the old sections *(amended 25 December 2026, owner)*.
  Renamed, it falls under [ADR 0014](0014-single-route.md) G12: `common.channel_ids` is `list[string]`, `required: "always"`,
  identity, and has no `default`. MorphoObjects' `objects.channels` is already `required: "always"`; MorphoEmbed's
  `run.channels` and MorphoRelate's `input.channels` are not, and must become so with the move.
- **Through MorphoFeature,** a brick's `common.channel_ids` follows [ADR 0007 A13](0007-run-folder-entry.md#amendment-of-16-december-2026-a-bricks-channel_ids-through-morphofeature):
  the requests name the channels, and a difference is said.

| Brick | To `[common]` | To `[entry]` | Stays |
|---|---|---|---|
| CellPatcher | `keep_border_objects` (from `[cell]`) | `object_set`, `mask_id`, `binary_mask_policy` (from `[cell]`): the choice of objects is an entry key, not part of the mode | its mode sections, with their other keys |
| MorphoObjects | `keep_border_objects`, and `channels` as `channel_ids` (from `[objects]`) | every other key of `[objects]` | `device` in `[common]` |
| MorphoEmbed | `keep_border_objects`, `channels` as `channel_ids`, `scaling`, `crop_extent` (from `[run]`) | every other key of `[run]` | `device` in `[common]`; its model sections |
| fiberfeatures | `channel_ids`, `device`, `keep_border_objects` (from `[run]`) | every other key of `[run]` | its unit sections |
| MorphoRelate | `channels` as `channel_ids` (from `[input]`) | every other key of `[input]` and `[output]` | its analysis keys in `[common]` |
| MorphoCoverage | none moves | every key of `[common]` and `[table]` (`design` of [ADR 0017](0017-unpaired-design.md) included) | a shared name (`channel_ids`, `device`, `keep_border_objects`) in `[common]`; `[objective]`, `[rare]`, `[calibration]` |

MorphoEmbed's `scaling` and `crop_extent` go to `[common]` because its provider declares them as parameters: they are not
entry-only, and MorphoFeature passes them with the rest of `common`. A value a person writes there is a value
**supplied** for a fitted parameter: `common` reaches every request of the brick, so each request has it, MorphoFeature
fits nothing for it, and records it `supplied` ([ADR 0012](0012-run-level-fits-and-patch-sets.md) FP5, D43), as the brick
alone does (FP6). Neither key has a default, so a file with every default written out supplies nothing and the fit runs.
A value supplied for some requests of the brick only (a request's own `scaling`, beside a `[common]` without one) stays
refused by FP5. A `[common]` value and a different value in one request may coexist (owner, 16 December 2026): the
request's value wins, as for any parameter, and the run summary names the override. MorphoCoverage is no MorphoFeature provider and has one
command, so nearly every key is an entry key by this ADR's definition.

## Follow-ups tracked with this proposal

- Parquet entry outputs, [CellMigrationLab/MorphoBricks-Spec#86](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/86): stated in
  [ADR 0007 A15](0007-run-folder-entry.md#amendment-of-23-december-2026-the-tables-of-an-entry-output-are-parquet) (23 December 2026): `format` in
  `[entry]`, `"parquet"` or `"csv"`;
- notebook entry cards, [CellMigrationLab/MorphoBricks-Spec#87](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/87).
