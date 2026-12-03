# ADR 0013: one settings section for each brick's entry keys

- **Status:** **Proposed** (2 December 2026), not accepted. It follows the owner decisions of 2 December 2026 that
  recorded how the v0.10.0 wave placed each entry's keys ([ADR 0011 amendment of 2 December
  2026](0011-brick-settings.md#amendment-of-2-december-2026-as-built-in-v0100)). **Effective, if accepted, at the next
  minor after v0.10.0**; v0.10.0 ships as that amendment records. Its two open questions were answered by the owner on
  2 December 2026 ([owner answers](#owner-answers-of-2-december-2026)): the name is `entry`, and the shared keys go in
  `[common]`. The ADR itself is not yet accepted.
- **Amends, if accepted:** [ADR 0011](0011-brick-settings.md) (the sections of a settings file; "Through MorphoFeature",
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

## Decision proposed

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

- the old section names are refused with a message naming the new key (settings files are short, and `settings -o`
  rewrites them);
- `entry_settings.json` keys change to `entry.<key>`;
- the records' `settings` part changes accordingly, so earlier outputs are not reused across the change (a new brick
  version is not reused anyway);
- MorphoFeature drops its "undeclared and at its default" tolerance for sections other than `common`, the request's
  section and `entry`, and never passes `entry` to a provider.

## Alternative

**Keep each brick's own section (v0.10.0 as built).** It needs no migration, but MorphoFeature keeps a tolerance rule
instead of a name, and a person reads a different layout in each brick's settings file. Which of the two is rejected is
the owner's decision.

## Owner answers of 2 December 2026

| # | Question | Answer |
|---|---|---|
| 1 | The name: `entry` or `run` | **`entry`**. MorphoEmbed and fiberfeatures, whose entry keys are in `[run]` in v0.10.0, move them to `[entry]` like every other brick |
| 2 | Shared keys that several entries use (`channel_ids`, `device`, `keep_border_objects`): `[entry]` or `[common]` | **`[common]`**. MorphoFeature passes them to providers with the rest of `common`; `keep_border_objects` stays under the one border rule per run ([ADR 0007 A7](0007-run-folder-entry.md#a7-morphofeature)) |

No question is open. The ADR's acceptance is the owner's next step.

## Follow-ups tracked with this proposal

- Parquet entry outputs, [CellMigrationLab/MorphoBricks-Spec#86](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/86);
- notebook entry cards, [CellMigrationLab/MorphoBricks-Spec#87](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/87).
