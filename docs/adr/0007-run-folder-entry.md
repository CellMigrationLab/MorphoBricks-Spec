# ADR 0007: one entry per brick on a validated run folder

- **Status:** **Accepted** by the owner on 30 November 2026 ("accept both ADRs and merge"), with its
  [revision of 30 November 2026](#revision-of-30-november-2026) (R1-R6), which encodes the owner's decisions D1-D3 of
  that day: **every** analysis brick has its own entry, the run-level fits and patch sets move to
  [ADR 0012](0012-run-level-fits-and-patch-sets.md), the choices are the settings of [ADR 0011](0011-brick-settings.md),
  and everything ships in one release wave. **Where the revision and an earlier paragraph differ, the revision rules.**
  Earlier history: proposed after the owner request of 16 November 2026 ("an easy entry for all the bricks, so that we
  can make it as easy as possible to run on a validated folder"; MorphoFeature's roadmap track J, steps J0 and J1);
  [owner decisions of 17 November 2026](#owner-decisions-of-17-november-2026); revised after the
  [external review of 18 November 2026](#revision-after-the-external-review-of-18-november-2026); owner decision of
  19 November 2026 on [MorphoCoverage](#morphocoverage). Aligned with ADR 0002 AR12 (released in resolver contract version 5
  with ADR 0010; Spec #52). The historical migration plan is recorded in
  [R4](#r4-migration-order-replaces-re13-and-order); A1-A9 below record the v0.10.0 implementation.
  Amended on 1 December 2026 by owner decisions 2, 3 and 5 ([#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858)): the v0.10.0 wave ships resolver contract
  version 4 (RE13); the device is identity and the thread count is not (RE7, E6; ADR 0004 EW9); ADR 0011's
  migration table is the order of PRs inside the wave (RE13).
  Amended on 3 December 2026 by the owner's choice on ADR 0010 (VZ37): the v0.10.0 wave shipped resolver
  contract version 3, as built; AR12 ships with ADR 0010 in resolver contract version 5 (VZ27, VZ35), and
  version 4 is never released. Decision 2 of #66 ("the v0.10.0 wave ships the accepted v4") is superseded.
  Amended on 1 December 2026 by owner decisions 9 and 10 ([#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301871279)): the wave opens with a normalization release that
  implements histogram schema 6 (R4); older run-manifest versions stay readable (`RUN_FOLDER_VERSION`),
  versions 5 and later (bounded 13 December 2026, [#125](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/125)).
  *Amended 25 December 2026, owner: only the current run-manifest version is read.*
  Amended on 1 December 2026 by the owner decisions recorded on [#84](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/84) and [its comment](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/84#issuecomment-7303418261):
  `RUN_FOLDER_STALE` carries a `reason` from a closed list ([stale reasons](#stale-reasons)); a new code,
  `RUN_FOLDER_CONTENT_NOT_RECORDED`; a run-folder refusal raised after the open ends with its own closing
  sentence ([a refusal at read time](#a-refusal-at-read-time)).
  Amended on 2 December 2026 by the owner decision of that day, recording what the v0.10.0 wave built
  ([amendment of 2 December 2026](#amendment-of-2-december-2026-as-built-in-v0100), A1-A9): every entry's
  declaration is a static `entry_settings.json`; the sources `fitted` and `off`; one allowed value fixes only a
  setting that would be asked; exit status 3 with `execution.failed_images`; MorphoCoverage's record on a feature
  output; MorphoFeature's TOML settings and removed run-file CLI; one border rule per run through MorphoFeature; a
  user-fitted model's digest in `brick.weights`.
  Amended on 4 December 2026 by the owner decision of that day, recording what preprocessing v0.10.1 built
  ([amendment of 4 December 2026](#amendment-of-4-december-2026-the-code-identity-in-v0101), A10-A12): the
  installers `pip`, `setuptools` and `wheel` are not libraries of the code identity; a first run under an uncertain
  identity warns that its output will never be reused; the `ENTRY_IDENTITY_UNCERTAIN` fix names an uncertain library.
  An amendment of 5 December 2026 is **accepted** (owner decision of 6 December 2026; its three questions answered by the
  owner on 5 December): MorphoCoverage's entry also reads any feature table with the right keys ([T1-T13](#amendment-of-5-december-2026-proposed-morphocoverage-on-any-feature-table)).
  It is not implemented yet.
  Amended on 15 December 2026 by [ADR 0017](0017-unpaired-design.md) (accepted by the owner that day): the
  [closed list](#spec-defaults-closed-list) of Spec defaults gains `design = "paired"`.
  Amended on 16 December 2026 by the owner decision of that day (proposed 15 December, PR #137): a brick's
  `channel_ids` through MorphoFeature ([A13](#amendment-of-16-december-2026-a-bricks-channel_ids-through-morphofeature)).
  Amended on 17 December 2026 by the owner decision of that day (proposed 16 December, PR #138): `RUN_FOLDER_VERSION`
  gives a newer run and an older one their own advice ([A14](#amendment-of-16-december-2026-a-run-of-another-version-says-what-to-do)).
  An amendment of 23 December 2026 carries out the owner's decision of that day (its text is accepted when its pull
  request merges): the tables of an entry output are Parquet by default, or CSV ([A15](#amendment-of-23-december-2026-the-tables-of-an-entry-output-are-parquet)).
  Amended on 24 December 2026 (accepted, owner decision of 24 December 2026): images or masks that changed during a
  measurement are refused at its end, with a closing sentence of its own ([a refusal at the end](#a-refusal-at-the-end); register COD-040).
  Amended on 26 December 2026 (accepted, owner decision of that day): preprocessing's mask step alone makes this check.
  Amended on 26 December 2026 (accepted, owner decision of that day): in every program a setting that has a default may
  be left out of the settings, and the default is used and said ([A16](#amendment-of-26-december-2026-a-setting-that-has-a-default-may-be-left-out)). This replaces RE5
  and R2 where they say that the entry never applies a brick's default.
  Amended on 27 December 2026 (accepted, owner decision of that day): a refused command first prints the refusal as
  readable text; the JSON object is the last line of stderr ([command line](#command-line)).
- **Amends:** nothing normative of experiment-v1, ADR 0001, ADR 0002, ADR 0004 or ADR 0005. It adds
  one row to the [conformance plan](../conformance-plan.md) §4 ("Run-folder entry"). No fixture,
  golden or validator changes (`python -I tools/audit/refval.py fixtures .` unchanged): the entry
  is a runtime contract over run folders, which no description TOML carries.
- **Evidence:** the per-brick inventory (J1),
  [`docs/design/run-folder-entry-inventory.md`](../design/run-folder-entry-inventory.md), read at
  morphobricks-preprocessing `ce650e3`, CellPatcher `v0.7.1` (`c611101`), MorphoObjects `0eefed7`,
  MorphoEmbed `fc87537`, MorphoRelate `5f3a4df`, fiberfeatures `a7f57c5`, MorphoCoverage `9217840`,
  MorphoFeature `7ac7487` and its PR #236 head `e83811c`. The two stopped-run codes
  (`RUN_FOLDER_STOPPED`, `RUN_FOLDER_REPORT_UNREADABLE`) are encoded from what preprocessing
  ships since PR #324, read at preprocessing `main` `1b2adc3` (contract §9.1 "A stopped run").
- **Base:** MorphoBricks-Spec `main` `1167108`; revised on `main` `de166f3`, where [ADR 0006](0006-fast-channel-layout.md)
  (fast-mode channel layout) is merged. This ADR does not depend on it
  ([interactions](#adr-0006-fast-mode-channel-layout)). The review revision reads CellPatcher
  `v0.8.0`, MorphoRelate `v0.6.0`, fiberfeatures `v0.8.0`, preprocessing `v0.7.0` and MorphoFeature
  `main` `d277314` (its `brick_cache`).
- **Why a new ADR file.** By ADR 0002's convention a runtime contract between repositories, with
  its own version and conformance suite, gets its own file. This one rules on how every brick is
  started on a run folder; it changes no field, no resolver rule and no mask rule.

## Rules in force

Since 21 December 2026 the rules in force are in the [decision register](../register/README.md)
(DOC-030). The table that stood here was removed on 22 December 2026 (owner decision); this ADR keeps the decisions and
their reasons.

**Terms.** Since [R2](#r2-one-settings-file-the-choices-of-this-adr-are-the-settings-of-adr-0011), this ADR's "choices"
are the settings of [ADR 0011](0011-brick-settings.md): a choice is a setting; `choices_from=` and `**choices` are
`settings=`; `--choices FILE` and `--<choice> VALUE` are `--settings FILE` and `--set <section>.<key>=<TOML value>`;
`--write-choices FILE` is `<brick> settings -o FILE` (with `--run-folder RUN` for the placeholders);
`ENTRY_CHOICE_MISSING` and `ENTRY_CHOICE_INVALID` are `ENTRY_SETTING_MISSING` and `ENTRY_SETTING_INVALID`; the record's
`choices` part is its `settings` part. The declaration is the brick's `defaults.toml` plus a static `entry_settings.json`
([A1](#a1-where-the-entrys-declaration-lives)); no brick built `entry_choices.json`. "#66" and "#84" are the
MorphoBricks-Spec issues that hold the owner decisions cited in the status and in the italic notes.

Kept here because the register does not hold them in full (this ADR's text rules until it does, except where
the register says otherwise):

| Rule | In force as | Where | Status |
|---|---|---|---|
| Q7 In-memory brick defaults | Left to each brick's AR10 sweep; *since 26 December 2026* the entry uses `defaults.toml`'s default for a setting left out ([A16](#amendment-of-26-december-2026-a-setting-that-has-a-default-may-be-left-out)) | [Q7](#owner-decisions-of-17-november-2026) | in force, amended |
| R1 A provider brick's own output | One table per request kind; border objects removed by default (`keep_border_objects = false`) through preprocessing's `border_labels` | [R1](#r1-every-analysis-brick-has-its-own-entry-d1) | in force |

## Context

A **validated run folder** is a published morphobricks-preprocessing output folder: the experiment
description is published and confirmed (`morphobricks.toml`), the run wrote `run_manifest.json` and
the plane histogram table (`plane_histograms.parquet`, schema 6, [ADR 0008](0008-plane-histograms-v6.md);
`plane_histograms.csv`, schema 5, ADR 0003, until the normalization release that implements
version 6), the mask step checked the masks, and nothing recorded
has changed since. Bricks read it through `RunInputs.open` and the shared resolver (ADR 0002; at
the resolver contract version in ADR 0005 BM10's supported set).

The inventory finds seven gaps (its [gap summary](../design/run-folder-entry-inventory.md#gap-summary)):
four bricks reach a run folder with four different signatures, two (MorphoObjects, MorphoEmbed) only
through a MorphoFeature run file, and MorphoCoverage reads feature tables, not run folders; paths the
run records are typed again (CellPatcher's experiment root); settings the description holds are
declared again (MorphoRelate's channel indices, MorphoFeature's `channels`); several defaults change
values without the Spec defining them (CellPatcher patch sizes, fiberfeatures' two `analysis_mode`
defaults, MorphoEmbed normalization); preprocessing's stale-folder refusals carry no code
(`RunInputsError.code` is `None`, preprocessing `run_inputs_error.py:17-21`) and CellPatcher rewords
them; reruns overwrite, replace, make a new timestamped folder or refuse, depending on the brick; and
only MorphoRelate (`init` placeholders) and MorphoCoverage (saved answers) ask a choice once.

## Decisions

| # | Decision | Rejected alternative | Evidence |
|---|---|---|---|
| RE1 | **One entry contract, the same in every brick.** Python `<brick>.run_folder(run_folder, output=None, *, experiment_root=None, masks_root=None, check=False, choices_from=None, **choices) -> EntryResult`; CLI `<brick> run <run_folder> [--output DIR] [--choices FILE] [--<choice> VALUE ...]` and `<brick> check <run_folder> [same options]`; a notebook card "Run on a validated folder" built from the same declaration ([the contract](#the-entry-contract)). **Revised 30 November 2026:** the choices are ADR 0011 settings, given with `settings=` / `--settings` ([revision of 30 November 2026](#revision-of-30-november-2026), R2) | One wrapper package that runs every brick (a new package and pin, against ADR 0002 AR2 "no brick depends on MorphoFeature"); keeping each brick's own signature and documenting it (the gap stays) | inventory, gap 1 |
| RE2 | **Same folder in.** The run folder is the only required path. Everything the run records is taken from it: experiment and masks folders, axes, channel indices, mask pairing and representation, image type, calibration, conditions, repeats, references. Only the location of a moved experiment or masks folder may be given (`experiment_root`, `masks_root`), as `RunInputs.open` already allows; it is never part of the identity | Accepting the experiment root as an argument (CellPatcher today); letting a choice override a recorded fact (a calibration, a channel index) | inventory, gaps 2-3; preprocessing `run_inputs.py:201-244` |
| RE3 | **Reading only through `RunInputs` and the resolver.** The entry opens the folder with `RunInputs.open`, builds one resolver `Request` from the choices, checks the resolver version (ADR 0005 BM10) and reads pixels and objects only through `RunInputs` (`read_plane`, `read_mask`, `read_objects`, the window readers). MorphoCoverage reads neither images nor run folders: it takes a feature brick's output, validates its tables' structure and proceeds (owner decision of 19 November 2026, [MorphoCoverage](#morphocoverage)) | A brick reading files itself (removed by ADR 0002 and the AR10 sweeps) | ADR 0002 AR1; ADR 0005 BM10 |
| RE4 | **A folder that is not validated, or is stale, is refused before any read, with the fix named, by one code family** (`RUN_FOLDER_*`, plus the existing `A_DESCRIPTION_REQUIRED` and `A_DRAFT_REFUSED`), each built by one constructor in preprocessing and raised by `RunInputs.open` ([refusals](#refusals)) | One code per brick (CellPatcher's `preprocessing_run_refused` today); a code-less `RunInputsError` (a user cannot tell "not a run" from "stale") | inventory, gap 5; preprocessing `run_inputs_error.py:17-37` (at `ce650e3`); `RUN_FOLDER_STOPPED` and `RUN_FOLDER_REPORT_UNREADABLE` already shipped (preprocessing `1b2adc3`, `run_inputs_error.py:89-135`, `run_inputs_stopped.py:37-182`) |
| RE5 | **Defaults only where the Spec defines one.** A closed list ([Spec defaults](#spec-defaults-closed-list)); every other choice that can change a value has no default in the entry. Brick defaults stay in the bricks' in-memory APIs and are not used by the entry. **Revised 30 November 2026:** a brick's `defaults.toml` default reaches a run only when it is in the settings file the person passed (written there by `<brick> settings -o`); the entry never fills one in ([revision of 30 November 2026](#revision-of-30-november-2026), R2). *Replaced 26 December 2026 (owner decision): a setting that has a default, the Spec's or the brick's `defaults.toml`'s, may be left out; the default is used, recorded with the source `brick_default` and listed by `check`; a setting without a default is still asked ([A16](#amendment-of-26-december-2026-a-setting-that-has-a-default-may-be-left-out))* | Using each brick's documented defaults (hidden choices that change results: CellPatcher's 128-pixel tiles, MorphoEmbed's normalization) | inventory, gap 4 |
| RE6 | **Every remaining choice is asked once.** Each brick declares its choices in a static file ([declaration](#the-choice-declaration)); a call missing any is refused with one `ENTRY_CHOICE_MISSING` listing **all** of them with their allowed values from the folder; the given values are written to the output's record and can be given again from it (`--choices` with a record or a choices file). **Revised 30 November 2026:** one settings file (ADR 0011) is the choices file; `ENTRY_SETTING_MISSING` lists every missing setting ([revision of 30 November 2026](#revision-of-30-november-2026), R2) | Asking one at a time (several failed runs); notebook-only prompts (the CLI and Python ask again) | MorphoRelate `placeholders.py:1-30`; MorphoCoverage saved answers |
| RE7 | **Execution settings are not choices.** A setting a brick shows to leave every output byte unchanged (worker counts, batch size where proven) may keep its brick default; it is recorded in the execution record (ADR 0004 EW9), never in the identity. *Thread settings: amended 1 December 2026 (owner decision 3, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858); ADR 0004 EW9): the thread count is recorded in the run record but is not identity.* *Inspection: amended 6 December 2026 ([ADR 0015](0015-inspection-outputs-and-generated-masks.md) I2, owner answer 3): inspection files under `inspection/` are auxiliary outputs, outside the scientific identity; "every output byte unchanged" applies to the files outside `inspection/`, and `inspection` is declared `affects_values: false`.* | Treating thread counts as execution only (a model whose sums depend on the count would be reused across counts; *this rejection is superseded by owner decision 3 of 1 December 2026*); treating batch size as execution without a test (CUDA batch size can change bits) | ADR 0004 EW9; MorphoRelate `n_jobs`; MorphoEmbed `num_workers` |
| RE8 | **One run record per output,** `morphobricks_entry.json`, written last, listing every output file with its SHA-256, the folder identity, the brick identity, every choice with its source, the resolver provenance as is (`mask_conversions` included) and the execution record ([record](#the-run-record)) | Each brick's own record only (MorphoRelate and CellPatcher `run_config.json`, MorphoFeature `run_manifest.json`): kept, but no common check of reuse or upstream identity is possible without one shared block | inventory, gap 6 |
| RE9 | **A fixed output name next to the run folder:** `<parent>/<run folder name>__<brick_id>`, or the given `--output`. Never inside the run, experiment or masks folder, nor inside another entry output | Inside the run folder (it is preprocessing's publication; writing there makes its own checks fail); a timestamped folder per run (no reuse; unbounded folders) | preprocessing `discovery.py:43, 196` (its own `<experiment>_MorphoBricks_Preprocessing`) |
| RE10 | **Reruns reuse or refuse, by identity.** Equal and certain identity with an intact output: reused, nothing computed or written. Any difference: refused, naming what differs. Uncertain identity (an editable install, an installed file of the brick that differs from its `RECORD`, an unknown record version, an output file whose SHA-256 differs, a moved source whose content was not verified): refused. A first run under an uncertain identity computes and publishes, records `uncertain` with the reason, and is never reused. An output is never overwritten or deleted by the entry. *Amended 4 December 2026 (owner decision of 4 December 2026, [A11](#a11-a-first-run-under-an-uncertain-identity-warns)): that first run warns, once its output is written, that the output will never be reused, naming the reason and the fix* | Overwriting (CellPatcher, MorphoRelate today); reusing on a partial match | MorphoFeature `README.md:264, 590-625` |
| RE11 | **Revised 30 November 2026 (owner decision D1). Every analysis brick has its own entry, and MorphoFeature is the orchestrator with the same contract.** `morphofeature run <run_folder> --settings FILE` runs several bricks; each brick's part is checked against that brick's own declaration. MorphoObjects and MorphoEmbed get `<brick>.run_folder` and a console `run` and `check` like every other brick; the exception of 17 November (Q1) is **removed**, and `--brick` is not built ([revision of 30 November 2026](#revision-of-30-november-2026), R1). MorphoEmbed's run-level fits move to the bricks that own their data ([ADR 0012](0012-run-level-fits-and-patch-sets.md)) | `morphofeature run --brick <id>` as the entry of the provider-only bricks (the 17 November decision, superseded by D1); keeping `--brick` as a second front door beside the brick's own (two entries for one brick, one more conformance row) | owner decision D1; [ADR 0012](0012-run-level-fits-and-patch-sets.md) |
| RE12 | **Conformance tests on the Spec fixtures** in every brick: same folder in, refusal codes, outputs identical to the brick's existing route, reuse and refusal of reruns ([conformance](#conformance-tests)) | Unit tests per brick without shared fixtures (no cross-brick guarantee) | conformance plan §4 |
| RE13 | **Revised 30 November 2026 (owner decision D3). One release wave:** the ADR 0011 settings, these entries and the ADR 0012 moves ship together; preprocessing **v0.10.0** carries the shared pieces and every brick re-pins to it ([revision of 30 November 2026](#revision-of-30-november-2026), R4). *Amended 1 December 2026 ([#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858)): the wave ships resolver contract version 4 ([ADR 0002](0002-shared-request-resolver.md) AR12), and version 5 comes only after ADR 0010 ([#57](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/57)) is reviewed and accepted (owner decision 2); this row rules over [ADR 0011](0011-brick-settings.md)'s migration, whose table is the order of PRs inside this wave and whose `--settings` wording follows this ADR (owner decision 5)* | One PR and release per brick right after its ADR 0005 release (the 17 November text; superseded by D3) | owner decision D3 |

## The entry contract

### Python

```python
result = <brick>.run_folder(
    run_folder,                 # the validated run folder; the only required path
    output=None,                # default: <parent>/<run folder name>__<brick_id> (RE9)
    *,
    experiment_root=None,       # only if the experiment folder moved (RunInputs.open)
    masks_root=None,            # only if the masks folder moved
    check=False,                # True: every check and refusal, nothing computed or written
    choices_from=None,          # a choices file or an earlier output's record (RE6)
    **choices,                  # the brick's declared choices, by name
) -> EntryResult
```

`EntryResult` is `{output: Path, reused: bool, record: Mapping}`; each brick's own loader reads
the tables from `output` (CellPatcher's patch table, MorphoFeature's `load_run`, ...). A keyword not
in the brick's declaration is `ENTRY_CHOICE_INVALID`, never ignored.

### Command line

```text
<brick> run   <run_folder> [--output DIR] [--choices FILE] [--<choice> VALUE ...]
              [--experiment-root DIR] [--masks-root DIR]
<brick> check <run_folder> [same options]
<brick> run   <run_folder> --write-choices FILE
```

- A scalar or list choice is a flag named after it (`stain_preset` -> `--stain-preset`; a list is
  comma-separated). A structured choice (MorphoFeature's requests, MorphoRelate's feature
  parameters) is given only in the choices file (TOML).
- `--write-choices FILE` writes every declared choice of this folder: values already given, Spec
  defaults with their citation as a comment, and a `"<CHOOSE: ...>"` placeholder with the allowed
  values from the folder for each other one (MorphoRelate's placeholder form, `placeholders.py`). It
  runs after the folder checks (steps 1-2), refuses an existing file, and computes nothing. `run` refuses a file that still holds a placeholder
  (`ENTRY_CHOICE_MISSING`).
- Exit status, as MorphoFeature's today: `0` done or reused; `1` refused (one JSON object on stderr:
  `code`, `message`, `fix`, `subjects`), nothing written; `3` the output is written and some plane
  failed (its record says which). *Amended 2 December 2026 (owner decision of 2 December 2026,
  [A6](#a6-exit-status-3)): every brick's entry uses `3` when the output is written and some image failed,
  listed in the record's `execution.failed_images`; a reuse exits `0`.*
  *Amended 27 December 2026 (owner decision of that day): before the JSON object, every program prints the same refusal on
  stderr as text for a person, what is wrong and then how to fix it; the JSON object, unchanged, is the last line of stderr.*
- **Old forms are removed, not aliased** (ADR 0002 AR10): `morphorelate run CONFIG RUN OUTPUT_DIR`
  and `morphofeature run RUN_FILE` are refused with the new form named, never re-read.

### Notebook card "Run on a validated folder"

One card per brick notebook, the same in each, generated from the brick's declaration:

1. **Folder.** The user picks the run folder; the card runs the folder check and shows either "This
   run folder is validated: N images, M conditions, K biological repeats" or the refusal with its
   code and fix (RE4). The output path from RE9 is shown, editable.
2. **Choices.** One control per declared choice. Allowed values come from the folder (channel IDs,
   mask IDs of the right representation, time points). No control is prefilled, except a Spec
   default, shown with its citation, and the device under ADR 0002 AR9 ("the notebook's default").
3. **Check, then Run.** *Check* is `check=True`; *Run* stays disabled until it passes. A reused
   output says "Already computed with the same inputs: reused" and opens it.
4. **Save choices.** Writes the choices file of `--write-choices`, for the same run from the CLI.

### Order of the checks

Every refusal below comes **before any pixel or mask is read and before any output file is
written**. The checks stop at the first step that refuses, and that step lists every problem it
finds:

1. `run_folder` exists and is a directory holding `run_manifest.json`. A folder without one is
   refused by what its run report says (`RunInputs.open` reads the report for the brick; no brick
   reads it): the final report of a stopped `run` is `RUN_FOLDER_STOPPED`, a report that cannot be
   read is `RUN_FOLDER_REPORT_UNREADABLE` (a report of another report version is `RUN_FOLDER_VERSION` from
   preprocessing v0.10.0, [R3](#r3-open-question-8-a-run-report-of-another-version); corrected 13 December 2026,
   [#127](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/127)), and any other folder
   (no report, the report of `check`, a provisional or a `written` report) is
   `RUN_FOLDER_NOT_A_RUN`. A stopped run's issues are passed on unchanged ([a stopped
   run](#a-stopped-run)), before any brick notice. A folder that holds a manifest is never
   `RUN_FOLDER_STOPPED`, whatever its report says: its last good generation is opened at step 2.
2. `RunInputs.open(run_folder, experiment_root, masks_root)`: the description, version and stale
   checks (`RUN_FOLDER_*`, `A_DESCRIPTION_REQUIRED`, `A_DRAFT_REFUSED`). It reads the manifest, the
   histogram table, the design, the calibration, the description and the conversion record, and
   the images' and masks' fingerprints; when the run verified content it also hashes the image
   files (preprocessing `run_inputs.py:18-24, 349-377`). It decodes no pixel.
3. The choices against the declaration and the folder (`ENTRY_CHOICE_MISSING`,
   `ENTRY_CHOICE_INVALID`), all problems in one refusal. A missing **provider option** (for example
   `stain_preset` on an RGB unit) is not an `ENTRY_CHOICE_MISSING` item: the provider refuses it at
   step 5 with its own `provider_option_missing`, unchanged; the notebook card shows it among the
   missing choices before *Run* ([missing provider options](#spec-defaults-closed-list)).
4. `resolve_request(request)`, then the resolver version (`RESOLVER_VERSION_UNSUPPORTED`, ADR 0005
   BM10), then the resolver's refusals as is (`A_FOV_NOT_IN_RUN` alone, ADR 0002 AR12; else
   `A_SCOPE_INCOMPLETE`, `A_MASK_UNCHECKED`, `A_MASK_NOT_INSTANCES`, `A_RGB_NOT_SUPPORTED`,
   `A_VOLUME_NOT_SUPPORTED`).
5. The brick's own request checks and every provider artifact and identity check, **before any
   reuse decision**: the provider request-check hook (`provider_option_missing` included),
   fiberfeatures' lengths in micrometres, MorphoEmbed's weights verified against their checksum, the
   device (a named `cuda` without a GPU refused; a default one settled here, [ADR 0002](0002-shared-request-resolver.md#a-default-device-cuda-owner-decision-of-15-december-2026)), and the code identity of the record ([the run
   record](#the-run-record)). An output is never reused by a run that would have been refused.
6. The output: its place (`ENTRY_OUTPUT_PLACE`), then reuse or refusal by identity (RE10). A reuse
   returns here.
7. Compute into a staging folder inside the output's parent, write the record last inside it, then
   publish it exclusively ([publication](#publication)).

`check=True` (and `<brick> check`) runs steps 1-6 and stops. `--write-choices FILE` runs steps 1-2
first (it writes nothing for a folder that is refused), and refuses a `FILE` that already exists.

### Publication

Publication is exclusive, atomic and never overwrites. The staging folder, complete with its record,
is moved onto the output path in one rename that fails when the path exists (`renameat2` with
`RENAME_NOREPLACE` on Linux; on a platform without it, an exclusive `mkdir` of the output path as a
lock, then the move of each file into it, the record last). Of concurrent runs for one output path
exactly one publishes. Each other one removes its own staging folder and then decides as at step 6
against the published output: equal identity, reused; another identity, `ENTRY_OUTPUT_EXISTS`. An
output holds only the files its record lists, regular files and folders, no link; any other file or
any link makes it `ENTRY_OUTPUT_INCOMPLETE`.

## Refusals

### The run-folder family (built by preprocessing)

Each code has one constructor in morphobricks-preprocessing, a function returning an error that is
a `RunInputsError` with `code` set (the ADR 0005 [construction and
propagation](0005-binary-masks.md#construction-and-propagation) rules apply unchanged: bricks pass the
error on with the same code and the same `str()`, never reworded). `RunInputs.open` raises them; the
messages below are fixed by the acceptance. *Amended 1 December 2026 ([#84](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/84)): preprocessing also
raises `RUN_FOLDER_STALE` after the open, when a brick reads a file that changed since
([a refusal at read time](#a-refusal-at-read-time)).*

| Code | When | Message |
|---|---|---|
| `RUN_FOLDER_NOT_A_RUN` | the path is missing, not a directory, or holds no `run_manifest.json` and no report of a stopped run (no report, the report of `check`, a provisional or a `written` report) | `RUN_FOLDER_NOT_A_RUN: {path} is not a preprocessing run folder (no run_manifest.json). Give the output folder of a preprocessing run (by default <experiment>_MorphoBricks_Preprocessing next to the experiment), or run preprocessing first. Nothing was read or written.` |
| `RUN_FOLDER_STOPPED` | no `run_manifest.json`, and the folder's final report (`report_version` `"1"`, `step` `"run"`, `status` `"stopped"`, `provisional` false) says preprocessing stopped the run (for example fixture `v29`, `R_HETEROGENEOUS_LAYOUT_NOT_ENABLED`). **Shipped** (`RunStoppedError`, preprocessing PR #324); its `issues` are the run's error issues ([a stopped run](#a-stopped-run)) | preprocessing's text, unchanged (`run_inputs_stopped.py:164-172` at `1b2adc3`): `RUN_FOLDER_STOPPED: the preprocessing run in {output} stopped with {n} error(s) ({codes}) and published no results. First: {first error's message} Fix what the errors say and run preprocessing again. No image or mask was read.` |
| `RUN_FOLDER_REPORT_UNREADABLE` | no `run_manifest.json`, and the report cannot be read (not UTF-8, not JSON, a key given twice, `NaN`), is not of the shape report version 1 writes, says the run stopped without recording an error, or is of another `report_version`. **Shipped** (`RunReportUnreadableError`, with `path`, preprocessing PR #324); from preprocessing v0.10.0 a report of another version is `RUN_FOLDER_VERSION` instead ([R3](#r3-open-question-8-a-run-report-of-another-version)) | preprocessing's text, unchanged (`run_inputs_stopped.py:80-86, 175-182` at `1b2adc3`): `RUN_FOLDER_REPORT_UNREADABLE: {path} cannot be read as a preprocessing run report: {why}. ...` or, for another version, `RUN_FOLDER_REPORT_UNREADABLE: {path} is report version {found}; this preprocessing reads report version {expected}, ...` |
| `A_DESCRIPTION_REQUIRED` | no published description (existing, ADR 0002 AR10, AR11) | today's message, unchanged (preprocessing `required_description.py:42-47` and `FIX`) |
| `A_DRAFT_REFUSED` | an unconfirmed repeat (existing, experiment-v1 §8) | today's message, unchanged |
| `RUN_FOLDER_VERSION` | the run manifest, histogram table or conversion record is of a version this preprocessing does not read (and, from preprocessing v0.10.0, the run report, [R3](#r3-open-question-8-a-run-report-of-another-version)). *Amended 1 December 2026 (owner decision 10, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301871279)): an older run-manifest version stays readable, not refused ([ADR 0002](0002-shared-request-resolver.md) AR11 (7)); bounded 13 December 2026 to versions 5 and later; versions 1–4, which preprocessing had refused since v0.6.0, stay refused ([#125](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/125)); a version 5 histogram table is still refused (ADR 0008 PQ7)*. *Amended 17 December 2026 (owner decision): the message depends on the case ([A14](#amendment-of-16-december-2026-a-run-of-another-version-says-what-to-do))* *Amended 25 December 2026, owner: only the current run-manifest version is read.* | `RUN_FOLDER_VERSION: {path} was written by another preprocessing ({what} version {found}; this one reads {expected}). Run preprocessing {release} again into the same output folder; nothing is converted. Nothing was read or written.` |
| `RUN_FOLDER_STALE` | a file the run recorded (histogram table, design, calibration, description, conversion record, an image, a mask) changed, was added (`calibration.csv`) or is gone since the run. *Amended 1 December 2026 ([#84](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/84#issuecomment-7303418261)): the error carries the files in `paths` and how they differ in `reason` and `reasons` ([stale reasons](#stale-reasons))* | `RUN_FOLDER_STALE: {n} file(s) the run recorded changed or are gone since the run: {first 10, then ", and k more"}. Run preprocessing again (and the mask step when a mask changed). Nothing was read or written.` |
| `RUN_FOLDER_CONTENT_NOT_RECORDED` | content verification is asked (`RunInputs.open(..., verify_content=True)`) of a run whose manifest records no content SHA-256 (the run had `verify_content` off); raised before any image is checked; `paths` is the run folder. *Added 1 December 2026 ([#84](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/84#issuecomment-7303418261)); it replaces MorphoFeature's own `SOURCE_CONTENT_NOT_RECORDED`* | `RUN_FOLDER_CONTENT_NOT_RECORDED: {path} recorded no content hashes (the run had verify_content off), so its images' content cannot be checked. Run preprocessing again with verify_content on, or open it without content verification (verify_content=False or None). Nothing was read or written.` |
| `RUN_FOLDER_MOVED` | every recorded image is missing at the recorded experiment root (or every mask at the masks root) | `RUN_FOLDER_MOVED: none of the {n} images the run recorded is in {root}. If the experiment folder was moved, give where it is now (experiment_root / --experiment-root; masks_root / --masks-root for the masks folder). Nothing was read or written.` |
| `RUN_FOLDER_UNRECORDED` | images or masks added since the run (today's `UnrecordedFilesError`) | `RUN_FOLDER_UNRECORDED: {n} image(s) or mask(s) were added since the run: {first 10}. Run preprocessing again to record them, or exclude them there. Nothing was read or written.` |
| `RUN_FOLDER_BUSY` | another run kept publishing while the folder was opened | `RUN_FOLDER_BUSY: another preprocessing run kept publishing in {path} while it was opened. Run again once it has finished. Nothing was read or written.` |
| `RUN_FOLDER_LAYOUT` | the folder rules refuse the layout (an output folder inside the masks folder, a masks folder inside the experiment, ...; today's `masks_folder_issues`) | `RUN_FOLDER_LAYOUT: ` followed by the folder rule's message, unchanged |

#### Stale reasons

*Added 1 December 2026 ([#84](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/84#issuecomment-7303418261)).* `RUN_FOLDER_STALE` names the files in `paths`; `reason` says how
they differ, from this closed list:

| `reason` | The file |
|---|---|
| `added` | was recorded as absent and now exists (`calibration.csv`) |
| `content` | has a content SHA-256 other than the recorded one |
| `fingerprint` | has another size or modification time, and its content was not compared: the open did not verify content, the file is gone or unreadable, or it is a mask (a run records no mask SHA-256; preprocessing issue 609) |
| `touched` | has another size or modification time, but its content SHA-256 is the recorded one. Still refused when a run is opened: running preprocessing again records the new fingerprint. *Amended 24 December 2026: accepted [at the end](#a-refusal-at-the-end)* |

The content is compared only when the open verifies content: `verify_content=True`, or the default
`None` on a run that recorded hashes. Only the files whose fingerprint differs are hashed for it;
`verify_content=False` reads no file whole. When the files differ in different ways, `reason` is the
strongest, in the order `added`, `content`, `fingerprint`, `touched` (so `touched` means every file named
was only touched), and `reasons` maps each path to its own. Bricks pass both on unchanged, with the error.

#### A refusal at read time

*Added 1 December 2026 ([#84](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/84)).* `RunInputs.open` checks the folder once; a brick then reads the
files, and preprocessing checks each file's fingerprint again before decoding it. A file that changed
after the open is `RUN_FOLDER_STALE` at that read. By then other files may have been read (a batch
that goes on after a failed position records their results), so the closing sentence "Nothing was
read or written." would be wrong. A run-folder refusal raised after `RunInputs.open` returned ends
instead with **`The file(s) named were not read.`**; its code, `paths`, `reason` and the rest of its
text are the open's. The same constructor builds both, told whether it is the open.

#### A refusal at the end

*Added 24 December 2026. Status: **accepted** (owner decision of 24 December 2026). Register: COD-040.* A file can also change
while a program measures, after it was read. Preprocessing's mask step compares the content of each mask, as it
just read it, with the content the run recorded. *Amended 26 December 2026 (owner decision of that day):* `RunInputs.refuse_changed_content()`, which
offered this check to every program, is removed: no program called it. The rules below hold wherever such a check is made.

- **Changed or gone files** are `RUN_FOLDER_STALE`, all named together. They were read, so neither closing sentence above is
  true: the message ends instead with **`Do not use results computed from the file(s) named.`** This sentence is required in
  every program that reports such a change. The code, `paths`, `reason`, `reasons` and the rest of the text are the open's.
- **A file whose modification time changed but whose content SHA-256 is the recorded one is accepted.** A backup or a sync can
  change the time of an identical file, and the results are then right. The content must be proven: a file for which the run
  recorded no SHA-256 is still refused (`fingerprint`).
- **The open does not change:** it still refuses such a file (`touched`).

#### A stopped run

A stopped run published nothing: its refusal is only in its run report, which bricks never read.
`RunInputs.open` reads it for them, only when the folder holds no `run_manifest.json`, before
anything else of the run is read and before any image or mask is opened (preprocessing contract
§9.1 "A stopped run"). `RunStoppedError.issues` holds the stopped run's **error** issues, in the
report's order, each with its `code`, `message`, `paths` (in order) and `action` exactly as the
report records them (byte-equal when written back with the report's serialiser); warnings are not
carried. Under the ADR 0005 propagation rule a brick passes it on **unchanged**: the same object, or
its own error type with the same `code`, the same `str()` and the same issues, unsorted, untrimmed
and untranslated. It is the first thing the brick reports: no brick notice, warning or summary of
its own comes before it, and none is added to it. No brick reads the report itself.

Masks are checked by request, not by folder: an unchecked mask the choices do not use does not
refuse the folder; one they use is `A_MASK_UNCHECKED` at step 4, with the mask step named as the fix.
A missing optional extra (OME-Zarr images without `zarr`) keeps its own message; it is an install
problem, not a folder state.

### The entry family (built by preprocessing since revision R4)

Each code has one constructor in preprocessing, beside the record writer and the `RUN_FOLDER_*`
constructors (open question 11, decided 30 November 2026, [revision R4](#revision-of-30-november-2026));
every brick that reads a run folder pins preprocessing. MorphoCoverage, which reads no run folder and pins no MorphoBricks
library (owner decision of 19 November 2026), copies the texts of the codes it raises
([MorphoCoverage](#morphocoverage)). *Amended 21 Dec 2026, owner answer D5: MorphoCoverage depends on preprocessing
and imports these constructors; the copy is retired.* Messages:

| Code | When | Message |
|---|---|---|
| `ENTRY_CHOICE_MISSING` (*renamed `ENTRY_SETTING_MISSING` before anything shipped; [revision](#revision-of-30-november-2026)*) | a declared choice without a Spec default is not given, or a choices file holds a placeholder | `ENTRY_CHOICE_MISSING: {brick} needs {n} choice(s) that have no default: {name} ({allowed}); ... Give each once (Python keyword, --{flag}, or a --choices file; --write-choices writes one to fill). Nothing was read or written.` |
| `ENTRY_CHOICE_INVALID` | an unknown name; a value outside the allowed set; a value of the wrong type; a fact the run records given as a choice (a channel index, a calibration, an axis, a connectivity); a choice not applicable to this folder | one line per problem, joined: `ENTRY_CHOICE_INVALID: {name}: {reason}. {fix}` (for a recorded fact: `{name} is read from the run folder ({where}); it is not a choice. Change it in preprocessing and run it again.`) |
| `ENTRY_OUTPUT_PLACE` | the output is inside the run, experiment or masks folder, inside another entry output, or is a file | `ENTRY_OUTPUT_PLACE: {output} is inside {what} ({path}); an output is written next to the run folder. Give another --output.` |
| `ENTRY_OUTPUT_EXISTS` | the output holds a complete entry output whose identity differs | `ENTRY_OUTPUT_EXISTS: {output} already holds a {brick} output computed with other inputs: {differences}. Give another --output, or remove that folder yourself; an output is never overwritten.` |
| `ENTRY_OUTPUT_INCOMPLETE` | the output exists but has no readable record, or a listed file's SHA-256 differs, or it holds files and no record | `ENTRY_OUTPUT_INCOMPLETE: {output} is not a complete {brick} output ({reason}). Remove it yourself or give another --output; it is never overwritten or reused.` |
| `ENTRY_IDENTITY_UNCERTAIN` | an output exists and its identity, or the installed code's, cannot be established: (a) an editable install of the brick or of a library in its identity *(amended 21 Dec 2026, R14: only when its commit is dirty or unknown)*; (b) a brick or library without a `RECORD`; (c) an installed file **of the brick** whose hash differs from its `RECORD` entry (libraries are compared by name, version and `RECORD` digest, not file by file); (d) a record of an unknown entry version, or one whose own identity is `uncertain`; (e) the experiment or masks folder at another location than the output records, and an image or mask the request reads not content-verified ([a moved source](#reuse-or-refuse-re10)) | `ENTRY_IDENTITY_UNCERTAIN: the output {output} cannot be compared with this run ({reason}), so it is neither reused nor overwritten. {fix}` where `{fix}` is, for (a)-(c): `Install a released {brick} (not editable, its files as its RECORD lists them), or give another --output.`; for (d): `Give another --output.`; for (e): `Open the run folder with the experiment and masks folders at the location the output records, or give another --output.` *Amended 4 December 2026 (owner decision of 4 December 2026, [A10](#a10-the-installers-are-not-libraries-of-the-identity), [A12](#a12-the-fix-names-an-uncertain-library)): the installers `pip`, `setuptools` and `wheel` are not libraries of the identity, so their lack of a `RECORD` is not case (b) unless the brick names one itself; when the brick's own code is verified and a library is what is uncertain, the fix of (a)-(b) names that library instead of the brick* |
| `ENTRY_MASK_OTHER_RULE` | *added 6 December 2026 ([ADR 0015](0015-inspection-outputs-and-generated-masks.md) I4, accepted):* the run needs a mask of a purpose and the declared registered mask of that purpose was made by another rule than this run would use | `ENTRY_MASK_OTHER_RULE: the run needs a {purpose} mask; {mask_id} was made by {rule} and this run would make it with {wanted_rule}. Name the mask in the settings ({key} = "{mask_id}") to use it, or generate a new mask with {wanted_rule} under another mask ID. Nothing was read or written.` |

`RESOLVER_VERSION_UNSUPPORTED` (ADR 0005) and the resolver's `A_*` refusals are passed on as they
are; the entry adds no prefix and no second code.

## The choice declaration

Each brick ships one static file, `entry_choices.json`, in its package, read without importing
the brick's computing modules (discovery stays inert). For a MorphoFeature provider the same
entries sit in its provider manifest (`options` and `parameters`, extended with the fields below),
so a choice has one name on both routes (fiberfeatures' direct `RGBInputConfig.preset` becomes
`stain_preset`, the provider option's name). *Superseded by R2 (30 November 2026), and amended 2 December 2026
(owner decision of 2 December 2026, [A1](#a1-where-the-entrys-declaration-lives)): every brick with an entry, providers
included, declares its entry in a static `entry_settings.json`; the provider manifest's `parameters` are what
MorphoFeature passes to a provider, not the entry's declaration.*

| Field | Meaning |
|---|---|
| `name` | the choice's name (snake_case), the Python keyword and the CLI flag |
| `type` | `string`, `integer`, `number`, `boolean`, `list[...]`, `table` (choices file only), or `fov_subset`: either the string `"all"` or a non-empty `list[fov_key]` (choices file only), where a `fov_key` is a list of exactly four strings, `[condition, biological_repeat, technical_repeat, position_id]`, as `RunInputs.fovs()` gives the FOV key (experiment-v1 §3.4; ADR 0002 AR12). No other union type exists. *Amended 2 December 2026 (owner decision of 2 December 2026, [A3](#a3-integer-or-auto)): a setting may accept an integer or the text `"auto"`; until preprocessing has a union type, its declaration says `integer` and the brick widens it for `"auto"` alone* |
| `allowed` | a static list, or `{"from_folder": <source>}` with a source the shared reader computes from `RunInputs` without a pixel: `channel_ids`, `mask_ids` (with a `representation` filter), `time_points`, `rgb_units`, `fov_keys` (the run's FOV keys as `RunInputs.fovs()` gives them, for `fov_subset`) |
| `required` | `always`, or `{"when": <condition>}` on the folder or other choices (for example `rgb_unit`, as in the provider options of MorphoFeature PR #236) |
| `default` | allowed only with `spec`, a citation from the [closed list](#spec-defaults-closed-list); any other default is a declaration error, found by the brick's own test |
| `affects_values` | `true` for a choice (identity, RE10); `false` only for an execution setting with a test proving byte-identical outputs across its values (RE7) |
| `help` | one sentence shown in the card and in `ENTRY_CHOICE_MISSING` |

**The declaration is complete, field by field.** Every field of the brick's configuration
dataclasses, every flag of its command line and every `options` and `parameters` entry of its
provider manifest is exactly one of: a declared choice, a declared execution setting (RE7, with its
byte-identity test), or a fact the run records (refused as a choice). A test in each brick
enumerates them (`dataclasses.fields`, the parser's actions, the manifest's keys) and fails on any
field that is none of these; at run time a field the declaration does not list is
`ENTRY_CHOICE_INVALID`, never ignored. Seeds and sampling settings are choices like any other
(CellPatcher `seed`, `seed_scope`, `min_mask_fraction`; MorphoRelate `random_seed`; fiberfeatures
`sample_id_from`), and so is a compute backend that is not proven value-neutral (MorphoRelate
`analysis.backend`, Numba or NumPy: `affects_values: true` until a test shows byte-identical
outputs across backends).

A choice that has exactly one allowed value on this folder (a CPU-only brick's device, a run with
one time point) is not asked: it is recorded with source `fixed`. `"all"` is an allowed value of a
channel list: every channel ID the description gives the run's units, then checked by the resolver
like any list (`A_SCOPE_INCOMPLETE` for a channel some units lack). *Amended 2 December 2026 (owner
decision of 2 December 2026, [A4](#a4-one-allowed-value-fixes-only-a-setting-that-would-be-asked)): one allowed value
fixes only a setting that would be asked: `required` `always`, fixed; `{"when": ...}`, fixed once required; never
required, never fixed.*

Each recorded choice has a source: `given` (Python, flag or choices file), `record` (taken from an
earlier output's record), `spec_default` (with its citation), `notebook_default` (the device, ADR
0002 AR9) or `fixed`. *Amended 2 December 2026 (owner decision of 2 December 2026,
[A2](#a2-the-sources-fitted-and-off) and [A5](#a5-a-left-out-key-means-off)): two more sources, `fitted` (a value the
brick fitted, beside the value as given) and `off` (a setting off by default, left out of the settings file,
recorded as `{"value": null, "source": "off"}`); both are in the identity.* *Amended 26 December 2026 (owner decision,
[A16](#amendment-of-26-december-2026-a-setting-that-has-a-default-may-be-left-out)): one more source, `brick_default` (the default of the brick's `defaults.toml`, for a setting left out), in
the identity as a given value is; `execution_default` is its name for an execution setting (RE7), outside the identity.*

## Spec defaults (closed list)

Only these may fill a choice the user did not give. Anything else is asked. *Amended 26 December 2026 (owner decision,
[A16](#amendment-of-26-december-2026-a-setting-that-has-a-default-may-be-left-out)): these are the defaults the Spec defines, the same in every brick that declares them. Any other default is the
brick's own, in its `defaults.toml`, and also fills a setting left out. A setting without either is asked.*

| Choice | Declaration `name` and `type` | Default | Spec |
|---|---|---|---|
| execution route of a request (`whole_plane` or a windowed scope) | `execution_route`, `string` | `"whole_plane"` | ADR 0004 EW7, EW10 (windowed execution is opt-in per request; the default route is unchanged) |
| inferential unit of a score or a statistical comparison | `scoring_unit`, `string` | `"repeat_group"` | ADR 0002 AR6 |
| device, in the notebook card only (not fiberfeatures: next row) | `device`, `string` | the notebook's default (`"cpu"` or `"cuda"`) | ADR 0002 AR9 |
| device, in fiberfeatures, on every route (added 15 December 2026) | `device`, `string` | `"cuda"`; `"cpu"` without a usable GPU, with a warning and a record | [ADR 0002, default `cuda`](0002-shared-request-resolver.md#a-default-device-cuda-owner-decision-of-15-december-2026) (owner decision of 15 December 2026) |
| the images a request uses | `fov_subset`, `fov_subset` (its keys allowed from `fov_keys`) | `"all"` (the resolver's `fov_subset = None`, recorded as `all`) | ADR 0002 AR12 |
| objects touching the image border (added 30 November 2026) | `keep_border_objects`, `boolean` | `false`: removed, listed as not measured with reason `border` | owner decision of 30 November 2026 (this ADR's revision, R1; [ADR 0012](0012-run-level-fits-and-patch-sets.md) FP9) |
| inspection outputs (added 6 December 2026) | `inspection`, `string` | `"thumbnails"` | [ADR 0015](0015-inspection-outputs-and-generated-masks.md) I2 (accepted by the owner on 6 December 2026) |
| format of the tables an entry writes, in MorphoObjects, MorphoEmbed and fiberfeatures (added 23 December 2026) | `format`, `string` | `"parquet"` | [A15](#amendment-of-23-december-2026-the-tables-of-an-entry-output-are-parquet) (owner decision of 23 December 2026) |
| design of a comparison across biological repeats, in MorphoCoverage (added 15 December 2026) | `design`, `string` | `"paired"` | [ADR 0017](0017-unpaired-design.md) UD2 (accepted by the owner on 15 December 2026) |

A `default` in a declaration is valid only on a field with that `name` and `type` and that value;
any other default is a declaration error (row E5).

Not defaults, because nothing is chosen: the resolver capabilities (the brick's declaration, ADR
0002 AR3, AR8 and contract version 2); connectivity 8 (fixed, ADR 0005 BM1; a choice naming it is
`ENTRY_CHOICE_INVALID`); `parent_labels_as_area` (the resolver's record, contract version 2); the
controls of MorphoCoverage (the description's `reference`, read from the description block the feature brick exported in `coverage.json`). A missing
`binary_mask_policy` is not a default either: the binary mask used as objects is refused
(experiment-v1 §4.5c).

**Missing provider options: one precedence.** A missing `stain_preset` on an RGB unit (and any other
missing provider option) is refused by the provider with `provider_option_missing` (MorphoFeature
PR #236), passed on unchanged at step 5; it is never also an `ENTRY_CHOICE_MISSING` item, so one
missing option has one code on every route. The notebook card renders provider options from the
same declaration and shows a missing one with the other missing choices before *Run*.

## The run record

`<output>/morphobricks_entry.json`, canonical JSON (sorted keys, UTF-8, LF), written last; its
presence marks a complete output. Fields:

*Amended 21 Dec 2026, owner answer R14 (21 Dec afternoon (2)):* one code identity everywhere, as ADR 0005 BM15 (R12): the
brick's package version and commit from `dist-info`, with no per-run `RECORD` re-hash; an editable install is certain when its
commit is clean, and uncertain only when it is dirty or records no commit. The `RECORD` hashing, the per-file verification
and "an editable install ... makes the identity `uncertain`" below are superseded.

*Amended 25 December 2026, owner:* no installed file is hashed again; the brick and each library are identified by version, commit and the SHA-256 of `RECORD`. A brick replaced while Python runs is `uncertain`. An editable install is `uncertain`, whatever its commit (this replaces that point of the 21 December amendment). This supersedes case (c) of `ENTRY_IDENTITY_UNCERTAIN`, "its files as its RECORD lists them" in its fix, the same clause of RE10, and the changed-brick-file part of conformance E6. (Preprocessing `main` still prints that clause in its fix, `entry_errors.py`.)

- `entry_version` (1), `brick` (`brick_id`, distribution, version, code identity, or `uncertain`
  with the reason). The code identity is **at least as strong as MorphoFeature's `brick_cache`
  key** (`implementation_identity`, `library_identity`, `thread_identity` at MorphoFeature `main`
  `d277314`; *`thread_identity` is excluded from the identity by owner decision 3 of 1 December 2026: recorded only*): the SHA-256 of the installed `RECORD` and the Git commit when installed from Git; the
  Python version and the machine; for every library the brick may compute with (each requirement of
  its distribution, directly or through another, MorphoFeature's `RESULT_LIBRARIES`, every installed
  `nvidia-*` library), its name, installed version (and Git commit) and **the SHA-256 of its
  `RECORD` file**, as `brick_cache` records it (an absent library recorded as absent); the provider
  manifest's SHA-256 for a provider; *(the thread setting, RE7, left this list on 1 December 2026, owner decision 3)*; and the SHA-256 of every model weight
  file the run uses, verified against the brick's published checksum. **Verification on each run**
  (owner decision of 19 November 2026): **every installed file of the brick itself** is hashed and
  compared with its hash in the brick's `RECORD`; the computing libraries are checked by name,
  version and `RECORD` digest only, with **no per-file hashing of libraries** on each run. Only a
  brick file that differs from its `RECORD`, an editable install of the brick or of such a library,
  or a brick or library without a `RECORD` makes the identity `uncertain`
  (`ENTRY_IDENTITY_UNCERTAIN`). A library's name, version and `RECORD` digest are identity fields:
  one that differs from the existing output's record is **another identity**
  (`ENTRY_OUTPUT_EXISTS`, naming it), never `uncertain`. One implementation computes and checks it: preprocessing's record writer
  and checker (J2-0), which MorphoFeature's `brick_cache` key then also uses. *Amended 2 December 2026 (owner decision
  of 2 December 2026, [A8](#a8-a-user-fitted-model-in-brickweights)): a model the user fitted, with no published checksum
  (fiberfeatures' pixel-category model), has its SHA-256 in `brick.weights` like a published weight file, and the record
  names it as user-fitted; MorphoFeature's record holds one provider-manifest SHA-256 per provider
  ([A7](#a7-morphofeature));* *Amended 4 December 2026 (owner decision of 4 December 2026,
  [A10](#a10-the-installers-are-not-libraries-of-the-identity)): the installers `pip`, `setuptools` and `wheel` are
  neither listed nor followed among the requirements (no brick computes a value with them); a name the brick passes
  explicitly as a library (MorphoFeature's `RESULT_LIBRARIES`, for example) is identified whatever it is; every other
  library without a `RECORD`, or installed editable, still makes the identity `uncertain`;*
- `run_folder`: its path (information only), the SHA-256 of `run_manifest.json`, the description's
  SHA-256 and section digests, the histogram table's **`content_sha256`** (ADR 0008 PQ6; for a
  version 5 table, before the normalization release that implements version 6, its file SHA-256 (moot within the v0.10.0 wave, owner decision 11))
  in the identity, and the table's file SHA-256 as information only (`RunInputs.open` checks it for
  integrity at step 2), so a table rewritten with the same content under another `pyarrow` keeps the
  identity; `source`: for every image and mask the
  request reads, its content SHA-256 as `RunInputs.open` verified it, or `fingerprint_only` when the
  run recorded no content hash. *Amended 2 December 2026 (owner decision of 2 December 2026,
  [A9](#a9-morphocoverage-on-a-feature-output-e8)): an entry on a feature output (MorphoCoverage) records
  `run_folder.plane_histograms` as `{}` (the key stays required), the digests of the tables it read in `run_folder`
  (identity) and the feature output's own identity in `source` (information only);*
- `resolver`: `Provenance` as the resolver returned it, `mask_conversions` included, copied as is
  (ADR 0005 BM2, BM10);
- `choices`: every declared choice with its value and source; `execution`: the execution settings
  and the ADR 0004 EW9 execution record. *Amended 2 December 2026 (owner decision of 2 December 2026,
  [A2](#a2-the-sources-fitted-and-off), [A5](#a5-a-left-out-key-means-off), [A6](#a6-exit-status-3)): the `settings`
  part (R2) holds a fitted value under its own key with source `fitted` and a left-out setting as
  `{"value": null, "source": "off"}`; `execution.failed_images` lists the images that failed in an output written
  with exit status 3;*
- `locations`: `experiment_root` and `masks_root` as used (information only);
- `outputs`: every file the entry wrote, with its SHA-256; the brick's own record
  (`run_config.json`, `run_manifest.json`) is one of them;
- `identity`: the SHA-256 of the canonical JSON of `entry_version`, `brick`, `run_folder` without
  its path, `resolver` (its `fov_scope` included, so the `scope_digest` of ADR 0002 AR12 is part of
  the identity), and the choices with `affects_values: true`;
- `written_at`, the one volatile field.

### Reuse or refuse (RE10)

| The output folder | The entry |
|---|---|
| does not exist | computes and publishes it |
| holds a complete output, identity equal, every listed file's SHA-256 verified, the brick's and the record's code identities certain | **reuses** it: nothing computed, nothing written, `reused = true` |
| holds a complete output with another identity | `ENTRY_OUTPUT_EXISTS`, naming each differing field |
| holds files without a record, or a listed file differs | `ENTRY_OUTPUT_INCOMPLETE` |
| holds an output whose identity, or the installed code's, is uncertain | `ENTRY_IDENTITY_UNCERTAIN` |

A reuse also requires the recorded resolver version to be in the brick's
`SUPPORTED_RESOLVER_VERSIONS` (ADR 0005 BM10).

**A moved source.** Equal fingerprints (size, modification time) do not prove equal pixels. When
`experiment_root` or `masks_root` differs from the location recorded in the existing output's
record, the output is reused only when every image and mask the request reads was content-verified
by `RunInputs.open` and its content SHA-256 equals the recorded `source`; otherwise the identity is
`uncertain` (`ENTRY_IDENTITY_UNCERTAIN`: not reused, not overwritten). A first run at a new location
computes as usual. MorphoFeature's `TrialRunner` cache is unchanged: it
caches provider outputs inside a run and keeps its own, stricter key.

## MorphoFeature: the orchestrator

- `morphofeature run <run_folder> --choices FILE` and `morphofeature.run_folder(run_folder, ...,
  requests=..., bricks=..., masks=..., patch_sets=...)`. The choices file is today's run file
  without `preprocessing_run`, `experiment_root`, `masks_root` and `output` (the entry's arguments)
  and without `channels` and `shared_channel_layout` (read from the description; MorphoFeature
  checks them today against it, `README.md:193-199`). *Amended 2 December 2026 (owner decision of
  2 December 2026, [A7](#a7-morphofeature)): `morphofeature run|check <run_folder> --settings FILE` is the only
  command-line route (the run-file CLI is removed in v0.10.0); its settings file is TOML, not YAML.*
- Each brick's part (its parameters and options, MorphoFeature PR #236's `provider_options`) is
  checked against that brick's declaration: the same names, allowed values and Spec defaults as
  its direct entry. MorphoFeature's own choices (`fit_from_histograms`, which changes the fitted
  values, `observation_units`) follow RE5: asked, or `fixed`; `keep_border_objects` is a Spec default since R1
  (*amended 2 December 2026, owner decision of 2 December 2026, [A7](#a7-morphofeature): one border rule per run, so a
  brick's `common.keep_border_objects` is accepted only when it equals MorphoFeature's run-level value and is not passed
  to the provider*). One
  `fov_subset` for the whole run, passed unchanged to every brick's part and every resolver call
  (ADR 0002 AR12, "One scope per analysis").
- **No `--brick`** (D1, 30 November 2026): MorphoObjects and MorphoEmbed have their own entries; a
  MorphoFeature run of one provider is a settings file that names one provider, with no flag of its
  own ([revision of 30 November 2026](#revision-of-30-november-2026), R1).
- Its output is one run folder (schema 4 at PR #236) plus `morphobricks_entry.json`; the
  per-brick tables are inside it, never copied into the bricks' own entry outputs.

## MorphoCoverage

**Owner decision of 19 November 2026** ("Feature tables are feature tables. Checks should happen
before. MorphoCoverage validates the table structure and goes with it."; it replaced Q4 and Q5 of 17 November):

- **MorphoCoverage takes feature tables, not a run folder.** Its entry's one required path is a
  feature brick's output (MorphoFeature's entry output holding its export, `coverage.json` schema 3,
  with the `objects` and `fovs` tables): `morphocoverage run <feature_output>` and
  `morphocoverage.run_folder(feature_output, ...)` (the name kept for one contract). It opens no run
  folder, calls no `RunInputs.open` and **does not depend on preprocessing**. This is a stated
  exception to RE1-RE2's "the run folder is the only required path".
- **Upstream validation is the feature brick's, done before.** A stale, stopped or unvalidated run
  folder is refused by the feature brick's own entry (steps 1-2), so its output exists only for a
  validated folder. MorphoCoverage does not re-check the run folder.
- **It validates the tables' structure, then proceeds.** Its existing in-table checks stay and are
  its refusals, passed on as they are: the export's description block (`DescriptionRefused`, with
  its codes, `_described_shape.py` at MorphoCoverage `209b9be`), the pairing of conditions
  (`PairingRefused`), and one acquisition per report (the acquisition identity of MorphoCoverage
  #637, `_acquisition.py`: results of different acquisitions are never assembled). No
  `ENTRY_UPSTREAM_*` code exists: a path that is not a feature output fails these structure checks.
- *Amended 21 Dec 2026, owner answer D5 (21 Dec morning, final):* MorphoCoverage **depends on preprocessing**
  and imports its entry code (the `ENTRY_*` constructors, the record writer and checker, the code identity and
  the entry settings); its hand copy is deleted. This reverses the owner decision of 19 November 2026 on
  dependencies ("no new MorphoBricks dependency") only: MorphoCoverage still takes feature tables and opens no
  run folder. The import scan of row E8 and the texts compared in the test environment only are superseded;
  T2's branch for a missing `pyarrow` is unreachable, since `pyarrow` comes with preprocessing.
- **Its dependencies: no new MorphoBricks dependency** (owner decision of 19 November 2026). It imports neither
  normalization nor preprocessing and keeps its current dependencies (at `main` `209b9be`,
  `pyproject.toml`: matplotlib, numpy, pandas, scikit-learn, scipy, umap-learn). The `ENTRY_*`
  refusals it raises for its own choices and output carry the code and the exact text of
  preprocessing's constructors (Q11), copied into MorphoCoverage; its conformance test compares them with
  preprocessing's constructors in the test environment only, never at run time.
- **Output and record.** Its output is named `<feature output name>__morphocoverage` next to the
  feature output (RE9 applied to its input), never inside it. The choice `features_from` is gone (the
  path names the output). Its record lists the SHA-256 of each input table it read and the feature
  output's own entry identity (information), and its identity is those table digests, its code and
  its choices (RE10). *Amended 2 December 2026 (owner decision of 2 December 2026,
  [A9](#a9-morphocoverage-on-a-feature-output-e8)): the table digests go in `run_folder`, the feature output's identity
  in `source`, and `run_folder.plane_histograms` is `{}`; the export is verified against MorphoFeature's
  `run_manifest.json` digests before any value is read (`coverage_export_malformed`).* The controls come from the export's description block (`described.py`). Its
  saved `guide()` answers become its recorded choices. It writes `morphobricks_entry.json` with its
  own code (preprocessing's writer is not available to it), and its conformance test checks the
  record with preprocessing's checker in the test environment only. Its notebook card is its own, rendered from
  the same declaration format, since it does not depend on preprocessing's renderer (Q6).

## Interactions

### ADR 0002 (resolver) and ADR 0005 (binary masks)

- The entry is a front door over the existing routes, not a third route: AR2's two routes stay, and
  AR4's cross-route test is unchanged. RE12 adds that each entry's output equals its own route's.
- The resolver is the only interpreter of the description (AR1); the entry builds one `Request`
  from the choices and never classifies scope itself (AR7).
- AR12 (resolver contract version 5, with ADR 0010): the entry's `fov_subset` choice becomes `Request.fov_subset`
  unchanged (`"all"` as None); the resolver's `fov_scope` is copied as is into the record's
  `resolver` part, and its `scope_digest` is part of the entry identity (below), so an output of
  another subset is `ENTRY_OUTPUT_EXISTS`, never reused. The entry accepts the resolver versions of
  BM10's supported set (`{5}` after the AR12 and ADR 0010 wave) and checks them as BM10 and F13 state.
- The device is a choice (AR9): asked in Python and on the command line when the brick declares
  more than one device, the notebook default in the card, `cuda` without a GPU refused, recorded.
  *Amended 15 December 2026: fiberfeatures does not ask; its default is `cuda`
  ([ADR 0002](0002-shared-request-resolver.md#a-default-device-cuda-owner-decision-of-15-december-2026)).*
- BM10 applies at step 4 and to every reuse. The conversion record is copied as is. Connectivity is
  not a choice (BM1). The refusal codes of ADR 0005 keep their constructors and messages; the new
  codes follow the same construction and propagation rules.
- J2 for a brick starts after that brick's ADR 0005 release, so that the entry is written once,
  against the resolver contract version that release supports (ADR 0005 BM10's supported set).

### ADR 0004 (execution windows)

- The execution route is one of the choices with a Spec default (`whole_plane`). A windowed scope is
  allowed only for a provider that declares `windowed_execution` (EW10); otherwise it is
  `ENTRY_CHOICE_INVALID` at step 3, before any read.
- The execution record (EW9: device, precision, thread counts) is the record's `execution` part.
  The device is **also part of the identity**, as a choice (AR9), and so is a precision setting that is a
  declared choice (MorphoEmbed `tf32`). Only the other execution settings (RE7: worker counts, a
  batch size proven byte-neutral) are outside the identity, *with the thread setting (amended 1 December 2026, owner
  decision 3, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858): recorded, not identity)*. Window margins are the provider's
  (EW6), not choices.
- The patch catalogue (EW3) and window histograms (EW11) are outputs listed in the record; a
  catalogue of another format version stays refused (EW3), whatever RE10 says.

### ADR 0006 (fast-mode channel layout)

- It changes no reader (its "Readers need no change"): the entry resolves channels per unit by ID
  through the resolver whether the file is fast-mode or strict.
- With ADR 0006, `"all"` in a channel list is the description's channel IDs; for a fast-mode file
  every unit that follows the experiment list has `channel_layout.channels`, and a unit tagged on its
  own is resolved on its own. MorphoFeature's `shared_channel_layout` is then derived from the
  description, not given: the layout is shared exactly when every unit's channel-ID list (and image
  type) is equal, **whatever the units' `channels_from` markers say**. `v41` (one unit tagged on its
  own with the experiment's list) is shared; `v42` (that unit with another order) is not.
- `R_FAST_LAYOUT_CONTRADICTION` is refused by preprocessing before the description is published, so
  a folder with it never passes step 2; the entry adds no code.
- If ADR 0006 changes or is rejected, only the `"all"` sentence above changes.

### ADR 0001 and ADR 0003

No description field, identity rule or histogram rule changes. The histogram table (schema 6,
`plane_histograms.parquet`, ADR 0008, from the normalization release that implements it; schema 5
before) is one of the files `RunInputs.open` checks at step 2, and its `content_sha256` is the
entry identity's histogram digest ([the run record](#the-run-record)).

## Conformance tests

Run folders are built by preprocessing's `make_described_run` from the Spec fixtures `v01` (one
control), `v08` (binary masks), `v13` (homogeneous), `v28` (RGB units) and `v38` (parent labels), and
`v41` once ADR 0006 lands. A new preprocessing helper (J2-0) derives the folder states: no
description, a draft, an image changed after the run, every image moved, an image added, a mask
unchecked, a manifest of another version, a path that is not a run folder, a report of another
version and an unreadable report. The stopped run is preprocessing's own run of `v29`
(`R_HETEROGENEOUS_LAYOUT_NOT_ENABLED`), as preprocessing's tests build it today.

Every brick's suite, each test with a spy at the **decoder layer**: it counts every call that turns
stored bytes into pixels, whichever `RunInputs` method, window reader or mask conversion makes it.
At preprocessing `v0.7.0` these are tifffile's `TiffPage.asarray`, `TiffPage.decode` (one strip or
tile), `TiffPageSeries.asarray`, `TiffFile.asarray`, `FileHandle.read_array` (uncompressed pieces)
and `tifffile.imread`, and the indexing of a zarr array. They are reached from `read_plane`,
`read_image`, both `read_window`s (`RunWindowReader` included), `read_mask`, `read_mask_window`,
`read_objects`, and from `RunInputs.binary_to_instances` and `classes_to_binary`, which decode
through `read_mask_plane` without `read_mask` (`mask_conversion.py:250, 299`). Preprocessing ships
the spy as a test helper (J2-0), with its own test that each of those routes is counted; a format
reader added later joins the helper in the same PR. "0 reads" means 0 counted calls:

| Row | Assertion |
|---|---|
| E1 Same folder in | The entry runs with the run folder as its only path; every recorded fact in the record equals the run's (`RunInputs`), and a recorded fact given as a choice is `ENTRY_CHOICE_INVALID` |
| E2 Refusals | Each folder state gives its code (table above), with `str()` equal to the constructor's output for the same arguments, 0 reads and no output folder created; the stopped run gives `RUN_FOLDER_STOPPED` as the brick's first report (no brick notice before it), with its issues equal, in order, to the report's error issues (code, message, paths, action, compared byte for byte); the two bad reports give `RUN_FOLDER_REPORT_UNREADABLE` naming the report file; on `v08` without the policy `A_MASK_NOT_INSTANCES`; on `v28` without `stain_preset` the provider's `provider_option_missing`, unchanged and not also an `ENTRY_CHOICE_MISSING` item; the unsupported resolver versions of ADR 0005 F13 (a) and (b) give `RESOLVER_VERSION_UNSUPPORTED` and a cached output is not read; a `fov_subset` naming a key the run does not have gives `A_FOV_NOT_IN_RUN` alone, with 0 reads. *Amended 1 December 2026 ([#84](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/84#issuecomment-7303418261)): content verification asked of a run without hashes gives `RUN_FOLDER_CONTENT_NOT_RECORDED` with 0 reads; with content verified, an image changed after the run gives `RUN_FOLDER_STALE` with `reason` `content`, and an image only touched gives `touched`; an image changed between the open and its read gives `RUN_FOLDER_STALE` ending "The file(s) named were not read." ([a refusal at read time](#a-refusal-at-read-time))* |
| E3 Same outputs | With the same choices, the entry's output files are byte-identical to the brick's existing route on the same folder (CellPatcher `run_patching_condition_repeat_tree`, MorphoRelate `run` and `write_run`, MorphoFeature `run_from_config`), the volatile field excepted. fiberfeatures, whose direct route writes no file, is compared with an **independent serialised baseline**: files committed in fiberfeatures, written once from `analyze_run`'s data frames by a test-only writer that shares no code with the entry's writer. AR4's cross-route comparison of shared columns stays as it is, beside this row *(Amended 21 Dec 2026, owner answers of 21 Dec afternoon, applied without asking: the baseline against the removed routes is dropped.)* |
| E4 Asked once | A call without choices gives one `ENTRY_CHOICE_MISSING` naming every required choice with no default, neither the Spec's nor the brick's (*amended 26 December 2026, A16*; provider options excepted, E2); `--write-choices` then `--choices` reproduces E3; `choices_from=<output>` reproduces it again |
| E5 No hidden default | Every `default` of the declaration is on a field whose `name`, `type` and value are a row of the closed list, with its citation; the field-by-field inventory test passes (every configuration field, CLI flag and manifest entry declared or refused); a run given only the settings without a default records every other one as `spec_default`, `notebook_default`, `fixed`, `brick_default` or `execution_default`, and `check` lists each default used. *Amended 26 December 2026 (owner decision): the row was "No default but the Spec's"; the cases are A16a-A16g* |
| E6 Rerun | A second identical call reuses (0 reads, no write, `reused = true`); one changed choice is `ENTRY_OUTPUT_EXISTS` naming it (another `fov_subset` included: its `scope_digest` differs); so is each of: a changed version of a library in the identity, a changed `RECORD` digest of a library at the same version, a changed model weight file, another device; a changed file of the brick itself (its `RECORD` unchanged) is found by the per-run hashing (`ENTRY_IDENTITY_UNCERTAIN`), and the run hashes no library file one by one (a spy on the hashing counts only the brick's files); a changed output file, an extra file or a link in the output is `ENTRY_OUTPUT_INCOMPLETE`; an editable install, an installed file of the brick that differs from its `RECORD` hash, and a moved experiment folder whose content was not verified are `ENTRY_IDENTITY_UNCERTAIN`; a moved, content-verified folder with equal content is reused; changed image content is refused at step 2 (`RUN_FOLDER_STALE`, `reason` `content`); provider checks run before reuse (a missing weight file refuses even when an equal output exists); two concurrent calls for one output publish exactly one output, the other reuses or refuses, and no staging folder is left. *Amended 1 December 2026 (owner decision 3, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858); ADR 0004 EW9): another thread setting left this list; the thread count is recorded in the run record but is not identity.* *Amended 4 December 2026 (owner decision of 4 December 2026, [A10-A12](#amendment-of-4-december-2026-the-code-identity-in-v0101)): with `setuptools` installed without a `RECORD` (as conda installs it), a second identical call reuses, and the record's libraries list none of `pip`, `setuptools` and `wheel` unless the brick passes it as a library, in which case it is identified (and, without a `RECORD`, uncertain); another library of the identity without a `RECORD`, or editable, gives a first run that writes its output and warns with the reason and the fix, then `ENTRY_IDENTITY_UNCERTAIN` on the next call, whose fix names that library when the brick is a released install.* |
| E7 Orchestrator | MorphoFeature checks each brick's settings against that brick's declaration (one wrong name or value refused per brick, before any read). **Revised 30 November 2026:** MorphoObjects' and MorphoEmbed's own entries meet E1-E6; E3 for each compares its tables with the same provider's tables in a MorphoFeature run with the same settings ([revision of 30 November 2026](#revision-of-30-november-2026), R1), and MorphoEmbed's fitted values are byte-identical on both routes ([ADR 0012](0012-run-level-fits-and-patch-sets.md) T7). *Amended 16 December 2026 (owner decision, A13): rows [A13a-A13f](#amendment-of-16-december-2026-a-bricks-channel_ids-through-morphofeature)* |
| E8 Coverage | *Amended 21 Dec 2026, owner answer D5: the import scan and the test-environment-only text comparison below are superseded; MorphoCoverage depends on preprocessing and imports its entry code ([MorphoCoverage](#morphocoverage)).* MorphoCoverage given a feature output computes from its tables alone: it imports no normalization or preprocessing module (an import scan of its package and its declared dependencies unchanged) and opens no run folder; the `ENTRY_*` texts it raises equal preprocessing's constructors (Q11) (in its test environment only); a malformed export, a description block that does not fit the tables, or results of two acquisitions are refused with its own codes before anything is computed; a run folder given in place of a feature output is refused by the same structure checks; E4-E6 apply to its own output. *Amended 2 December 2026 (owner decision of 2 December 2026, [A9](#a9-morphocoverage-on-a-feature-output-e8)): its record has `run_folder.plane_histograms` `{}` and preprocessing's `check_entry_record` accepts it; an export whose tables differ from the digests of MorphoFeature's `run_manifest.json` is `coverage_export_malformed` before any value is read* |

## Migration per brick (J2)

From the [inventory](../design/run-folder-entry-inventory.md). Each PR adds the conformance rows
above for its brick.

| Step | Repository | What it adds or removes |
|---|---|---|
| J2-0 | morphobricks-preprocessing | the `RUN_FOLDER_*` constructors, raised by `RunInputs.open` with `code` set (today's code-less refusals; `RUN_FOLDER_STOPPED` and `RUN_FOLDER_REPORT_UNREADABLE` are already shipped, PR #324, and keep their text); the shared choice reader (`from_folder` sources); the record writer and checker, with the code identity of [the run record](#the-run-record) (one implementation for every brick that depends on preprocessing, MorphoFeature's `brick_cache` included; MorphoCoverage writes the same record schema with its own code, tested against this checker); the notebook card renderer, which reads only the static declarations; the folder-state test helper |
| J2-0 | morphobricks-normalization | *Withdrawn by Q11 (30 November 2026): the `ENTRY_*` constructors are in preprocessing, and normalization needs no release in the wave ([revision of 30 November 2026](#revision-of-30-november-2026), R4).* *Amended 1 December 2026 (owner decision 9, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301871279)): normalization has a release in the wave; it opens the wave and implements histogram schema 6 (ADR 0008). The `ENTRY_*` constructors stay in preprocessing.* |
| J2 | CellPatcher | `cellpatcher.run_folder`, a `cellpatcher` console script, the card in its notebook; the experiment root taken from the run (no positional path); one call for every tree depth; `entry_choices.json` (mode, patch and tile sizes, number of patches, overlap, `seed`, `seed_scope`, `min_mask_fraction`, object set, `binary_mask_policy`, `t_policy`, normalization, export format), with no brick default used by the entry; RunInputs refusals passed on, not reworded (`run_open.py:211-260`); RE9 and RE10 instead of writing into an existing folder |
| J2 | MorphoObjects | its settings declared in the provider manifest and its `defaults.toml` (object sets, intensity pairs, features, observation unit). **Revised 30 November 2026:** `morphoobjects.run_folder` and a `morphoobjects` console script (`run`, `check`, `settings`); no fit needed ([revision of 30 November 2026](#revision-of-30-november-2026), R1) |
| J2 | MorphoEmbed | the same (model, normalization scope and method, crop mode, input size, `tf32`, device; `weights_dir` as a location, outside the identity; the model's verified checksum inside it). **Revised 30 November 2026:** `morphoembed.run_folder` and `run` / `check` added to its console script; its run-level fits through preprocessing's `fit_scaling` and CellPatcher's `fit_max_object_extent` ([ADR 0012](0012-run-level-fits-and-patch-sets.md) FP6) |
| J2 | MorphoRelate | `morphorelate run <run_folder>` and `morphorelate.run_folder`; the configuration becomes the choices file, `init` becomes `--write-choices`, `inspect` becomes `check`; the restated channel indices and the Z placeholder go (the resolver gives the indices; Z-stacks are refused upstream); `analysis.backend` and `random_seed` are choices; RE9 and RE10 instead of replacing an earlier output |
| J2 | fiberfeatures | `fiberfeatures.run_folder`, a `fiberfeatures` console script, file outputs (features, patches, status) with the record; one `analysis_mode` with no default; `sample_id_from` a choice with no default; `preset` renamed `stain_preset`; the length unit read from the run, the lengths asked on a calibrated run; the device asked *(amended 15 December 2026: default `cuda`, not asked)*; channels explicit (`"all"` allowed) |
| J2 | MorphoFeature | `morphofeature run <run_folder> --settings FILE`, `morphofeature.run_folder`; the run-file keys that the folder gives leave the settings; `fit_from_histograms` asked; checks of every brick's declaration. **Revised 30 November 2026:** no `--brick`; the fits and patch sets of [ADR 0012](0012-run-level-fits-and-patch-sets.md) called, not computed |
| J2 | MorphoCoverage | a `morphocoverage` console script with `run <feature_output>` (no run folder, no preprocessing dependency; owner decision of 19 November 2026); its structure checks as they are; no new MorphoBricks dependency (owner decision of 19 November 2026), the `ENTRY_*` texts copied and tested against preprocessing's constructors (Q11); the saved answers as recorded choices |

**Order.** *Superseded by the one-wave order of the [revision of 30 November 2026](#revision-of-30-november-2026), R4; the order of 19 November is in git history.*

## Modelling choices for the owner's review

1. **The codes.** `RUN_FOLDER_*` for folder states, `ENTRY_*` for the entry; snake-case runtime
   codes outside experiment-v1 §8, like `RESOLVER_VERSION_UNSUPPORTED`. The two description codes
   keep their `A_*` names.
2. **Where the constructors live.** Folder codes and entry codes in preprocessing (`RunInputs.open`
   raises the folder codes; the entry codes since Q11, revision R4).
3. **The output name** `<run folder name>__<brick_id>`: one rule that does not parse the run
   folder's name.
4. **`check` as part of the contract,** because MorphoFeature (`check`) and MorphoRelate (`inspect`)
   have it and it is the notebook card's step 3.
5. **The record as a new file** beside each brick's own record, so one checker serves every brick
   that depends on preprocessing; MorphoCoverage writes the same record schema with its own code and
   meets the checker in its tests only.
6. **`"all"` as an explicit channel value,** not a default.

## Owner decisions of 17 November 2026

The owner accepted the recommendation of each of open questions 1-7; the external review of
18 November 2026 agreed with all of them and refined three. Q1, Q4 and Q5 were superseded later, as marked:

| # | Decision | Refinement by the review, applied in this text |
|---|---|---|
| Q1 | *Superseded by owner decision D1 (30 November 2026): MorphoObjects and MorphoEmbed have their own entry ([R1](#r1-every-analysis-brick-has-its-own-entry-d1)).* | n/a |
| Q2 | No brick default in the entry (*amended 26 December 2026: a brick default is used and said, A16*); optional, versioned named recipes | none |
| Q3 | One output per brick and run folder, under the fixed name | Exclusive publication ([publication](#publication)) |
| Q4 | *Superseded on 19 November 2026: MorphoCoverage gets no new MorphoBricks dependency ([MorphoCoverage](#morphocoverage)).* | n/a |
| Q5 | *Superseded on 19 November 2026: MorphoCoverage takes a feature brick's output ([MorphoCoverage](#morphocoverage)).* | n/a |
| Q6 | One notebook-card renderer, in preprocessing | It reads only the static declaration; MorphoCoverage, which does not depend on preprocessing, renders its own card from the same declaration format |
| Q7 | Brick defaults in the in-memory APIs are left to each brick's AR10 sweep | The entry never inherits them (RE5). *Amended 26 December 2026: it uses `defaults.toml`'s default for a setting left out (A16)* |

Questions 8-13 were decided on 30 November 2026 ([R6](#r6-owner-answers-of-30-november-2026)).

**Owner decision of 19 November 2026 (reuse verification).** On each run the entry hashes every
installed file of the brick itself against the brick's `RECORD`, and checks each computing library
(torch, numpy, `nvidia-*`, ...) by name, version and the SHA-256 of its `RECORD` file, as
MorphoFeature's `brick_cache` does; it does not hash library files one by one
([the run record](#the-run-record); RE10; E6).

## Revision after the external review of 18 November 2026

*The review (MERGE AFTER FIXES) kept the architecture; its ten blockers are fixed in the sections above (blocker 4, MorphoCoverage, answered differently by the owner on 19 November 2026; blocker 10, the J2 order, superseded by R4). The blocker table is in git history.*

## Revision of 30 November 2026

**Accepted by the owner on 30 November 2026, with this revision.** This revision encodes the owner's decisions of 30 November 2026,
reconciles this ADR with the accepted [ADR 0011](0011-brick-settings.md), answers open
question 8, replaces the migration order, and corrects the current state. Its companion,
[ADR 0012](0012-run-level-fits-and-patch-sets.md) (accepted 30 November 2026), moves the run-level fits and the patch
sets. Where this section and an earlier paragraph of this ADR differ, this section rules.

**Owner decisions of 30 November 2026** (accepted inputs, not reopened):

- **D1.** Every analysis brick runs on its own on a validated run folder (Python function and CLI),
  and also through MorphoFeature. This removes RE11's exception: MorphoObjects and MorphoEmbed get
  their own `run_folder` and console `run` and `check`.
- **D2.** Run-level fits and patching move out of MorphoFeature into the bricks that own the data;
  normalization stays a pure library; repeat groups come from `RunInputs`; outputs stay
  byte-identical, or identical within a stated tolerance where thread counts differ. Encoded in
  [ADR 0012](0012-run-level-fits-and-patch-sets.md).
- **D3.** One release wave: ADR 0011 settings, these entries and the ADR 0012 moves ship together;
  preprocessing v0.10.0 carries the new shared pieces, and the other bricks re-pin to it.

### R1. Every analysis brick has its own entry (D1)

- **RE11 is revised** (table above). The analysis bricks with an entry of their own are CellPatcher,
  MorphoObjects, MorphoEmbed, MorphoRelate and fiberfeatures; MorphoFeature runs several of them;
  MorphoCoverage keeps its entry on a feature output (unchanged, [MorphoCoverage](#morphocoverage)).
- **MorphoObjects:** `morphoobjects.run_folder(...)` and a new `morphoobjects` console script with
  `run`, `check` and `settings` (it has no console script today). It needs no run-level fit: its
  manifest declares no fitted parameter. It measures each FOV with its own `measure_fov`
  (MorphoObjects `src/morphoobjects/measure.py:182`), on planes and objects read through `RunInputs`.
- **MorphoEmbed:** `morphoembed.run_folder(...)`; `run` and `check` join the commands its console
  script already has. Its defaults (normalization scope `biological_repeat`, crop mode `run_scale`)
  need the two run-level fits, which it calls from preprocessing and CellPatcher
  ([ADR 0012](0012-run-level-fits-and-patch-sets.md) FP6), freezing them into its own requests and
  recording them under the same keys as MorphoFeature.
- **MorphoFeature's `--brick` is not built** (open question 9, decided): it existed only as
  the entry of the two provider-only bricks; with D1 it would be a second front door for one brick,
  with its own output name and one more conformance row (E7) to keep. A MorphoFeature run of one
  provider stays possible as a settings file that names one provider; it is MorphoFeature's output,
  named `<run folder>__morphofeature`, not the brick's.
- **What a provider brick's own entry writes** (open question 12, **decided by the owner on
  30 November 2026**: "this should be a setting that is user defined. default is to remove the object
  touching the edges. The code that remove the object touching the edges should not be duplicated
  and instead moved to preprocessing"). One table per request kind (objects, patches), one row per
  object or patch, with the FOV key fields and the label or `patch_id` as the resolver and CellPatcher
  give them, and the brick's feature columns. **Objects touching the image border** follow one
  setting, `keep_border_objects` (boolean), the same name in every brick that measures or cuts
  objects and in MorphoFeature (its run-file key today, MorphoFeature
  `src/morphofeature/run_config.py:143`); its default `false` (border objects removed and listed as
  not measured, reason `border`) is a Spec default ([closed list](#spec-defaults-closed-list)). The
  rule has one implementation, preprocessing's `border_labels`, moved from CellPatcher
  ([ADR 0012](0012-run-level-fits-and-patch-sets.md) FP9); no brick tests the edge itself. The other
  assembly rules of MorphoFeature (observation units, the joins across providers) stay MorphoFeature's.
  **E3 for these two bricks** compares the brick's table with the same provider's columns in a
  MorphoFeature run with the same settings: the same rows, keys and values, byte for byte at the same
  thread setting.

### R2. One settings file: the choices of this ADR are the settings of ADR 0011

Decided (open question 10): **one file.** The file a person edits, saves, passes to a brick's
entry and gets back in the output is ADR 0011's settings file (`<pkg>.settings`, TOML, `[common]` and
the brick's own sections). Reasons:

1. **One user story.** ADR 0011's "load, modify, run" and this ADR's "asked once, given again from
   the record" are the same act; two files would hold the same keys under two names (the
   `preset` / `stain_preset` gap the inventory found), with two writers (`--write-choices`,
   `settings -o`) and two records.
2. **One reader, already vendored.** `set_values` of `tools/brick_settings.py` returns exactly the
   values a file sets, checked against the brick's defaults, with no default added: what this ADR's
   RE5 asks of the entry and what ADR 0011 already makes MorphoFeature pass (its decision 9).
3. **Nothing to migrate.** No brick has built `entry_choices.json`, `--choices` or
   `--write-choices`; MorphoRelate's `<CHOOSE: …>` placeholders already live in its settings
   (ADR 0011 migration step 5).

R2 adds to ADR 0011 (the `--run-folder` option of `settings -o`, the `entry_settings.json` fields, `--set`) and changes nothing it decided.

**What changes in this ADR's text** (each earlier occurrence reads as below):

| This ADR said | It now means |
|---|---|
| a choice | a setting: a key of the brick's settings (`[common]` or a section), or one of the Spec's closed-list keys |
| `choices_from=`, `**choices` (Python) | `settings=`: a settings file, an earlier entry output (its `settings_used.toml`) or a mapping from `<pkg>.settings.load_settings` / `update_settings`. No keyword per setting: the modify step is ADR 0011's `update_settings` |
| `--choices FILE`, `--<choice> VALUE` (CLI) | `--settings FILE` (or an earlier output), and `--set <section>.<key>=<TOML value>`, repeatable, for a change on the command line |
| `--write-choices FILE` | `<brick> settings -o FILE` (ADR 0011), and with `--run-folder RUN` it also writes each required setting that has no default as a `"<CHOOSE: …>"` placeholder listing the allowed values from that folder (steps 1-2 run first; an existing `FILE` is refused) |
| `entry_choices.json` (the declaration) | the brick's `defaults.toml` (`default`, `unit`, `help`; ADR 0011, unchanged) plus, for the fields it does not hold (`type`, `allowed` with `from_folder`, `required`, `affects_values`), the provider manifest's `parameters` for a provider and a static `entry_settings.json` keyed `<section>.<key>` for CellPatcher and MorphoRelate; a brick test keeps both key sets equal. *Amended 2 December 2026 (owner decision of 2 December 2026, [A1](#a1-where-the-entrys-declaration-lives)); as built in v0.10.0 it reads:* the brick's `defaults.toml` (`default`, `unit`, `help`; ADR 0011, unchanged) plus a static `entry_settings.json` keyed `<section>.<key>` for the fields it does not hold (`type`, `allowed` with `from_folder`, `required`, `affects_values`), in every brick with an entry, read with preprocessing's `read_declaration`, which refuses unequal key sets |
| `ENTRY_CHOICE_MISSING`, `ENTRY_CHOICE_INVALID` | `ENTRY_SETTING_MISSING`, `ENTRY_SETTING_INVALID` (renamed before anything shipped; open question 13). A structure refusal of `brick_settings` (`SettingsError`: unknown section or key, another `settings_version`) is an `ENTRY_SETTING_INVALID` item with its message as the reason |
| the record's `choices` part | its `settings` part: every key with its value and source; the effective settings are also written as `settings_used.toml` in the output and listed in `outputs` (ADR 0011's record, one file per brick) |
| MorphoFeature's choices file | its run file without paths (as before), whose `bricks: <provider>:` may name a settings file (ADR 0011); `morphofeature run <run_folder> --settings FILE`. *Amended 2 December 2026 (owner decision of 2 December 2026, [A7](#a7-morphofeature)): the run-file CLI is removed in v0.10.0; `morphofeature run\|check <run_folder> --settings FILE` is the only command-line route, and the settings file is TOML* |

*The next paragraph and E5's addition after it were replaced on 26 December 2026 by the owner's decision of that day
([A16](#amendment-of-26-december-2026-a-setting-that-has-a-default-may-be-left-out)): a setting that has a default may be left out. They stay for the reasons they gave.*

**How RE5 coexists with the bricks' `defaults.toml`.** A `defaults.toml` default is documentation,
a form hint and the brick's in-memory fallback (ADR 0011, its "Amends"). **The entry never applies
it:** a value reaches an entry run only from what the person passed (a settings file, which may be a
file `<brick> settings -o` wrote with every default written out, or a mapping they built with
`load_settings`), from an earlier output's settings, from the Spec's [closed list](#spec-defaults-closed-list)
(`spec_default`), as the notebook's device (`notebook_default`), or `fixed` (one allowed value). A
required setting given by none of these is an `ENTRY_SETTING_MISSING` item, **even when
`defaults.toml` declares a default**. So RE5's "no default unless the Spec defines one" and ADR
0011's "everything a run uses is in the file the person saw" are one rule: nothing the person did not
see reaches the run. The record's source of a value from a file is `given`, with `equals_default`
(information only) when it equals the declared default. The named recipes of decided question 2 are
settings files shipped as package data (`<brick> settings -o FILE --recipe grid_128_v1`).

E4 and E5 read accordingly: E4's "`--write-choices` then `--choices`" is "`settings -o --run-folder`,
filled, then `--settings`"; E5 adds that a run given no settings file is `ENTRY_SETTING_MISSING` for
every required setting without a Spec default, `defaults.toml` notwithstanding.

### R3. Open question 8: a run report of another version

Decided (question 8, as proposed): **move the report's unknown version to
`RUN_FOLDER_VERSION` in preprocessing v0.10.0**, the release of the wave that introduces
`RUN_FOLDER_VERSION` for the run manifest, the histogram table and the conversion record. From then
on one rule holds, "a file of another version is `RUN_FOLDER_VERSION`, whatever the file" (*amended 1 December 2026, owner
decision 10: an older run-manifest version, 5 and later ([#125](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/125)), stays readable*; *amended 25 December 2026, owner: only the current run-manifest version is read*), and
`RUN_FOLDER_REPORT_UNREADABLE` keeps only a report that cannot be read or is malformed. This is the
17 November recommendation ("together, in one later preprocessing PR"); D3 makes that later PR the
wave's preprocessing PR, so there is no second change to the shipped refusal. Its cost: preprocessing
`RunReportUnreadableError` stops covering the version case (preprocessing
`src/morphobricks_preprocessing/run_inputs_error.py:183-200`, `run_inputs_stopped.py:76-86`), and the
two bricks that match the shipped codes add `RUN_FOLDER_VERSION` in the same wave (MorphoFeature
`src/morphofeature/notebook_handoff.py:48`, `fov_files.py:95-101`; CellPatcher
`src/cellpatcher/run_open.py:228-233`). Alternative: keep `RUN_FOLDER_REPORT_UNREADABLE` for the
report's version for good (two codes for "another version").

### R4. Migration order (replaces RE13 and "Order")

**Current state (30 November 2026).** Nothing of this ADR is built: no brick has `run_folder`, an
`ENTRY_*` code, `morphobricks_entry.json`, `entry_choices.json` or a `--choices` option at the
commits of R5. Two `RUN_FOLDER_*` codes exist, both in preprocessing:
`RunStoppedError` (`RUN_FOLDER_STOPPED`) and `RunReportUnreadableError`
(`RUN_FOLDER_REPORT_UNREADABLE`), `run_inputs_error.py:157-200`. The other folder states of
`RunInputs.open` (not a run, stale, moved, unrecorded, busy, another version) still carry
`code = None`; refusals added since the inventory carry lower-case codes of their own
(`masks_folder_not_found`, `masks_folder_unreadable`, `manifest_section_digest_mismatch`,
`manifest_channel_coverage_mismatch`, `manifest_unit_record_mismatch`, `run_inputs_error.py:102-154`),
which J2-0 keeps as they are, beside the family, as it keeps `A_DESCRIPTION_REQUIRED`. ADR 0011 is
partly shipped: preprocessing, normalization, MorphoEmbed and MorphoRelate vendor `_brick_settings.py`
and ship a `defaults.toml`, fiberfeatures ships a `defaults.toml`, and MorphoEmbed and MorphoRelate
have a `settings` command (R5); CellPatcher, MorphoObjects, MorphoCoverage and MorphoFeature have
neither. preprocessing has a
verified code identity (`code_identity.py`, ADR 0005 BM15), which the J2-0 record writer reuses.

| Step | Repository | What |
|---|---|---|
| 0 | MorphoBricks-Spec | This revision and ADR 0012, accepted |
| 1 | morphobricks-preprocessing | **One PR, the shared pieces of the wave:** the `RUN_FOLDER_*` constructors raised by `RunInputs.open` (Q8 as R3); the `ENTRY_*` constructors (moved here from normalization, open question 11, decided); the entry settings reader (`from_folder` sources, placeholders, `set_values`); the record writer and checker on `code_identity.py`; the notebook card renderer; the folder-state helper and the decoder spy; and ADR 0012's `RunInputs.repeat_groups`, `fit_scaling`, `ScalingFit`, `FIT_*` constructors and `border_labels` (FP9). Merged; tagged v0.10.0 at step 6 |
| 2 | CellPatcher | ADR 0012's moves (crop extent, patch sets, repeat groups and group fit from preprocessing); its entry; its ADR 0011 settings. Pins step 1's commit |
| 3 | MorphoObjects, MorphoEmbed, MorphoRelate, fiberfeatures | each its entry and ADR 0011 settings, in any order after step 1 (MorphoEmbed and MorphoObjects after step 2, which they pin) |
| 4 | MorphoFeature | after every provider of step 3: its entry and settings; the ADR 0012 removals; no `--brick` |
| 5 | MorphoCoverage | its entry on a feature output (unchanged plan); the `ENTRY_*` texts copied and tested against preprocessing's constructors (open question 11) |
| 6 | release | in dependency order: *first a normalization release that implements histogram schema 6 ([ADR 0008](0008-plane-histograms-v6.md)), which every brick, preprocessing v0.10.0 included, pins (amended 1 December 2026, owner decision 9, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301871279))*; preprocessing v0.10.0, CellPatcher, the bricks of step 3, MorphoFeature, MorphoCoverage. Each brick replaces its commit pin by the tag in its release commit |

### R5. Current state corrected since the inventory of 19 November 2026

Read on 30 November 2026 at preprocessing `614d52e`, normalization `a58ced4` (= `v0.9.0`),
CellPatcher `eed15cd`, MorphoObjects `b6dfd0b`, MorphoEmbed `a996560`, MorphoRelate `de6f2d1`,
fiberfeatures `b5bd269`, MorphoCoverage `5c5f582`, MorphoFeature `863f62e`. Paths are in each
repository.

| Brick | Now | Evidence |
|---|---|---|
| preprocessing (0.9.1+) | `RUN_FOLDER_STOPPED` and `RUN_FOLDER_REPORT_UNREADABLE` shipped; the other folder states code-less; new lower-case codes; `_brick_settings.py` vendored, `defaults.toml`; `code_identity.py` | `src/morphobricks_preprocessing/run_inputs_error.py:102-200`; `code_identity.py:1-20` |
| CellPatcher (0.9.1+) | **no CLI** (no console script in `setup.py`); `run_patching_condition_repeat_tree` and `run_patching_pipeline` as before | `setup.py`; `src/cellpatcher/__init__.py:1-10` |
| MorphoObjects (0.7.1) | no CLI, no run-folder function; `measure_fov` on arrays; a MorphoFeature provider only | `pyproject.toml:36-37` (provider entry point only); `src/morphoobjects/measure.py:182`; `provider.py:178, 278` |
| MorphoEmbed (0.7.1) | its CLI has `verify`, `report`, `models`, `describe`, `settings`, `access`, `obtain`: **no `run`**; ADR 0011 `settings` shipped | `src/morphoembed/cli.py:41-76`; `settings.py`; `defaults.toml` |
| MorphoRelate (0.7.2) | CLI `init RUN --out PROJECT`, `inspect CONFIG RUN`, `run CONFIG RUN OUTPUT_DIR` and `settings -o FILE` | `src/morphorelate/cli.py:128-133, 145-149, 162-165, 184-190` |
| fiberfeatures (0.8.3) | `analyze_run(preprocessing_run, analysis_mode="ecm", *, channel_ids=None, sample_id_from="fov", **options)` **returns data frames** and writes no file; **no CLI** (only the provider entry point) | `src/fiberfeatures/batch.py:647-654`; `pyproject.toml:67-68` |
| MorphoCoverage | **only** `python -m morphocoverage.workflows OBJECTS [FOVS] [--folder RESULTS] [--n-jobs N]`; no console script | `src/morphocoverage/workflows/__main__.py:17-27`; `pyproject.toml` |
| MorphoFeature (0.7.0) | `morphofeature check|run RUN_FILE`; the run-level fits and patch sets of [ADR 0012](0012-run-level-fits-and-patch-sets.md) | `src/morphofeature/cli.py:390`; `fits.py`, `patch_sets.py` |

The [inventory](../design/run-folder-entry-inventory.md) stays as dated evidence of 16-19 November.

### R6. Owner answers of 30 November 2026

The owner answered open questions 8-13 the same day; the owner then accepted this ADR, with this revision, as a whole ("accept both ADRs and merge").

| # | Answer |
|---|---|
| Q8 | The report's unknown version moves to `RUN_FOLDER_VERSION` in preprocessing v0.10.0 (R3) |
| Q9 | `--brick` is not built (R1) |
| Q10 | One file: ADR 0011's settings file, mapped as in R2 |
| Q11 | The `ENTRY_*` constructors live in preprocessing; normalization needs no release in the wave (R4). *Amended 1 December 2026 (owner decision 9): the wave opens with a normalization release (R4)* |
| Q12 | Border objects follow the setting `keep_border_objects`, default `false` (a Spec default); the rule's code moves to preprocessing and is not duplicated (R1; ADR 0012 FP9). Not the recommendation offered (keep every object with a `touches_border` column) |
| Q13 | `ENTRY_SETTING_MISSING` and `ENTRY_SETTING_INVALID` |

## Amendment of 2 December 2026: as built in v0.10.0

**Owner decision of 2 December 2026.** The v0.10.0 wave built the entries of this ADR across preprocessing and the
bricks, and the owner settled the details below that day. This section records them; it is **effective in v0.10.0**.
Each row it changes carries an italic note that points here; no earlier clause is removed. Where this section and an
earlier paragraph differ, this section rules. The settings sections each entry uses are recorded in
[ADR 0011](0011-brick-settings.md#amendment-of-2-december-2026-as-built-in-v0100); a proposal to give them one name in
the next minor is [ADR 0013](0013-one-entry-settings-section.md) (**accepted** 6 December 2026, effective at each brick's next minor).

### A1. Where the entry's declaration lives

R2 said the fields `defaults.toml` does not hold (`type`, `allowed` / `from_folder`, `required`, `affects_values`) come
from the provider manifest's `parameters` for a provider, and from a static `entry_settings.json` for CellPatcher and
MorphoRelate. **As built, every brick with an entry uses a static `entry_settings.json`**, keyed `<section>.<key>`,
read by preprocessing's `read_declaration` together with `defaults.toml`. This covers MorphoObjects, MorphoEmbed and
fiberfeatures, which are also providers. `read_declaration` refuses a declaration whose key set differs from
`defaults.toml`'s. The provider manifest's `parameters` stay what MorphoFeature passes to a provider; they are not the
entry's declaration. R2's row for `entry_choices.json` reads accordingly.

### A2. The sources `fitted` and `off`

A fitted value is recorded with the source **`fitted`**. CellPatcher's `cell.patch_size = "auto"`, for example, records
`"auto"` as given and the fitted side as `cell.patch_size_fitted` with source `fitted`, which is in the identity.
The list of sources is `given`, `record`, `spec_default`, `notebook_default`, `fixed`, `fitted` and `off` ([A5](#a5-a-left-out-key-means-off)).
preprocessing adds `off` and `fitted` to its `SOURCES` in the next minor; in v0.10.0 MorphoRelate and CellPatcher record
them, and preprocessing's record check accepts them.

### A3. Integer or `"auto"`

A setting may accept an integer or the text `"auto"`. Until preprocessing has a union type, the declaration says
`integer`, and the brick widens it for `"auto"` alone; any other text is `ENTRY_SETTING_INVALID`.

### A4. One allowed value fixes only a setting that would be asked

The rule "a choice that has exactly one allowed value on this folder is recorded with source `fixed`" applies only to a
setting that would be asked (preprocessing `c9f8891`):

| `required` | One allowed value on this folder |
|---|---|
| `always` | fixed |
| `{"when": ...}` | fixed once the condition makes it required |
| never required | never fixed |

### A5. A left-out key means off

A setting that is off by default and has no value (TOML has no null), such as MorphoRelate's `features`, is left out of
the settings file. The record states it as `{"value": null, "source": "off"}`, and it counts in the identity.

### A6. Exit status 3

Every brick's entry exits `3` when its output is written and some image failed; the record lists those images in
`execution.failed_images`. A reuse exits `0`. Exit `0` (done or reused) and `1` (refused, nothing written) are unchanged.

### A7. MorphoFeature

- **The run-file CLI is removed in v0.10.0.** `morphofeature run|check <run_folder> --settings FILE` is the only
  command-line route.
- **Its own settings file is TOML**, like every brick's (it was YAML).
- **The output always holds `settings_used.json`**, and also `settings_used.toml` when TOML can hold every value (TOML has
  no null).
- **The record identity holds one provider-manifest digest per provider**, so `ENTRY_OUTPUT_EXISTS` names the provider.
- **One border rule per run.** A brick's `common.keep_border_objects` is accepted when it equals MorphoFeature's run-level
  `keep_border_objects`, is not passed to the provider, and is refused when it differs. The rule
  itself stays preprocessing's `border_labels` ([ADR 0012](0012-run-level-fits-and-patch-sets.md) FP9).
- **What it passes to a provider:** only `common` and the request's section (by `section_by`); see
  [ADR 0011](0011-brick-settings.md#amendment-of-2-december-2026-as-built-in-v0100).
- *Amended 16 December 2026 (owner decision): a brick's `common.channel_ids` ([A13](#amendment-of-16-december-2026-a-bricks-channel_ids-through-morphofeature)).*

### A8. A user-fitted model in `brick.weights`

A model the user fitted, with no published checksum (fiberfeatures' pixel-category model, for example), has its SHA-256 in
the record's `brick.weights`, like a published weight file, and the record names it as user-fitted.

### A9. MorphoCoverage on a feature output (E8)

An entry on a feature output records `run_folder.plane_histograms` as `{}`; preprocessing's `check_entry_record` accepts it,
and the key stays required. The digests of the tables read go in `run_folder` (identity); the feature output's own
identity goes in `source` (information only). The entry verifies the export against MorphoFeature's `run_manifest.json`
digests before reading a value; a mismatch is `coverage_export_malformed`.

## Amendment of 4 December 2026: the code identity in v0.10.1

**Owner decision of 4 December 2026.** In the clean-environment test of the v0.10.0 wave (3 December 2026), no entry
output written in a conda environment was ever reused: conda installs `setuptools` as an `.egg-info` with no `RECORD`,
the identity's closure (every requirement of the brick, every extra included) reached it, so every record was
`uncertain` (case (b)) and every rerun and check was refused with `ENTRY_IDENTITY_UNCERTAIN: ... (setuptools: RECORD
missing)`, with a fix that told the user to reinstall a brick that was already a released install. preprocessing
v0.10.1 ([morphobricks-preprocessing#621](https://github.com/CellMigrationLab/morphobricks-preprocessing/pull/621),
branch `integration/v0.10.1` at `9d052c2`; its contract §21.2 and §21.4 and plan §12 question 93) fixed it as below,
and the owner decided that day to amend this ADR to match. This section is **effective in preprocessing v0.10.1**. Each
clause it changes carries an italic note that points here; no earlier clause is removed. Where this section and an
earlier paragraph differ, this section rules. It applies to every writer of a run record, MorphoCoverage's own
included ([MorphoCoverage](#morphocoverage)), and the `ENTRY_*` texts MorphoCoverage copies follow A12.

### A10. The installers are not libraries of the identity

The libraries of [the run record](#the-run-record)'s `brick` are the libraries the brick may compute with. The
installers **`pip`, `setuptools` and `wheel`** install and build distributions; no brick computes a value with them. They
are **neither listed nor followed** in the requirement closure (preprocessing `entry_identity.INSTALL_TOOLS`): a library
reached only through one of them is not reached. A name a brick passes explicitly as a library (MorphoFeature's
`RESULT_LIBRARIES`, for example) is still identified, whatever it is, and is uncertain without a `RECORD`. **Case (b)
is unchanged** for every other library: one without a `RECORD`, or installed editable (case (a)), still makes the identity
`uncertain`.

Rejected: identifying an `.egg-info` by name and version (it would contradict case (b) for every library); dropping
extras from the closure (the identity would be weaker than MorphoFeature's `brick_cache` key, which takes every extra,
and would not remove `setuptools`, which some libraries require with no extra, torch on Python 3.12 among them).

A record written by v0.10.0 that lists one of the installers is another identity under v0.10.1 (`ENTRY_OUTPUT_EXISTS`,
naming it), never `uncertain` on that account; upgrading preprocessing changes every brick's identity anyway, since
preprocessing is one of its libraries.

### A11. A first run under an uncertain identity warns

RE10 publishes such an output and never reuses it. Once its record is written, the entry says so, instead of leaving the
next run to fail unexplained (preprocessing: `write_entry_record` warns with `EntryIdentityWarning`, text from
`identity_warning`):

`The output {output} is written, but its code identity is uncertain ({reason}), so it will never be reused: a later run or check with this output is refused with ENTRY_IDENTITY_UNCERTAIN. {fix}`

where `{fix}` is the fix of A12, and `The output {output}` reads `This output` when the path is not yet known (the record
is written in the staging folder). The output is written and the exit status is unchanged.

### A12. The fix names an uncertain library

When the brick itself is a released install whose files match its `RECORD` and a **library** of its identity is what is
uncertain, the fix of `ENTRY_IDENTITY_UNCERTAIN` cases (a)-(b) names that library, its version and why, and says that
the brick needs no change, instead of telling the user to install a released brick (preprocessing
`entry_errors.uncertain_code_fix`, with the library from `entry_identity.uncertain_library`, the first uncertain library
in name order). With `{pinned}` = `{name}=={version}`, or `{name}` (and no ` {version}` after it in the text) when no version is known:

- no `RECORD`: `The library {name} {version} is installed without a RECORD file (conda and setup.py installs write none), so its files cannot be identified; {brick} itself needs no change. Reinstall {name} with pip (pip install --force-reinstall --no-deps "{pinned}"), or give another --output.`
- editable: `The library {name} is an editable install; {brick} itself needs no change. Install a released {name} (pip install --force-reinstall --no-deps "{pinned}"), or give another --output.`

Both force the reinstall: pip leaves an installed version that already satisfies the pin, an editable one included, as it
is. When the brick's own code is uncertain (editable, without a `RECORD`, or a file that differs from it), its reason
comes first and the fix stays `Install a released {brick} (not editable, its files as its RECORD lists them), or give
another --output.`

## Amendment of 5 December 2026 (proposed): MorphoCoverage on any feature table

*Proposed 5 December 2026. **Accepted** by the owner on 6 December 2026 ("Accept and implement"). **State (owner
decision 37 of 7 December 2026):** T1-T12 are implemented in MorphoCoverage v0.3.0; **T13 is partial** until
fiberfeatures writes the FOV table `fovs.csv` (Q-T3) and T13's conformance round trip (`fiberfeatures run`'s
`features.csv` through `morphocoverage run`, with `table.fovs = "fovs.csv"`) runs end to end; until then
MorphoCoverage's own tests and comparison artifacts stand in for it, and its CHANGELOG says so.
**State of 12 December 2026:** T13 is implemented on fiberfeatures main (unreleased). `fiberfeatures run` writes
`fovs.csv`, and its tests run the round trip end to end: `morphocoverage run` on `features.csv` with
`table.fovs = "fovs.csv"` and `table.select` on the channel gives the same reports as `report` in Python. As built,
`fovs.csv` has one row per field *and channel*, because `features.csv` is long by channel and `table.select` filters
both tables. A field and channel whose images (every time point) are all processed or valid-empty is kept, so a
valid-empty field counts as a field with no observations. Failed and excluded images are left out, counted in the
run record and on the console. A time-lapse table is not compared in MorphoCoverage yet: how the frames of one field
count is open, as on MorphoFeature's export.
It amends [MorphoCoverage](#morphocoverage) and [A9](#a9-morphocoverage-on-a-feature-output-e8); every other part of this ADR is
unchanged. The heading keeps the word "proposed" so that existing links to it stay valid.*

**Owner request (5 December 2026):** "morphocoverage should work on any table that has the right keys"; "We need to
relax morphocoverage. It needs to be compatible with a broad range of format. One small function to check the table and
another one to load it would likely do the trick."

**Context.** MorphoCoverage's library already takes any table with the right keys: `validate_input_tables`,
`check_tables`, `scan_design`, `report` and `feature_discovery` read an observation table and a FOV table in the format
of its `docs/common/data_format.md`. Only the entry does not: `morphocoverage run` reads MorphoFeature's export alone
(`coverage/<set>/coverage.json` schema 3, verified against `run_manifest.json`) and refuses a table
(`coverage_export_missing`). So a feature brick's own output, such as `fiberfeatures run`'s `features.csv`, reaches the
report only through Python code, and the only command-line alternative would be a second copy of MorphoFeature's
exporter in every brick. This amendment lets the entry read a table, by the rules the library already applies.

### T1. One entry, two inputs

`morphocoverage run|check <input>` and `morphocoverage.run_folder(input, ...)` take either:

- a **feature output** (unchanged: MorphoFeature's run folder with its export, verified as in [A9](#a9-morphocoverage-on-a-feature-output-e8)); or
- a **feature table**: one file of observations, with an optional FOV table ([T5](#t5-the-fov-table)).

The input kind is what the path is: a folder holding `coverage/<set>/coverage.json` is a feature output; a file is a
feature table. Nothing else is accepted, and no file's content is read to decide (`coverage_input_missing`, naming both
kinds).

### T2. Formats

CSV (`.csv`, comma), TSV (`.tsv`, `.tab`) and Parquet (`.parquet`). The format is the extension, or
`table.format` when given; the delimiter is never sniffed. Parquet needs `pyarrow`, which MorphoCoverage does not
declare: without it the table is refused with the install line, never read another way. *Amended 21 Dec 2026, owner
answer D5: MorphoCoverage depends on preprocessing, which brings `pyarrow`, so this refusal is unreachable.* An unknown extension (`.xlsx`
included, owner answer Q-T2) is refused, naming the accepted ones. Identity columns are read as text (MorphoCoverage #659), so `01` stays `01`.

### T3. The keys

The keys are MorphoCoverage's data format, unchanged: a field identifier (`position_id`, `image_file` or `fov_id`),
`condition`, `biological_repeat`, `repeat_group` (by which repeats are paired; required as the format requires it),
`technical_repeat` when present, and the feature columns named in the settings (`common` features, as the guided
answers name them). A table is accepted when it meets the format, whatever brick or software wrote it. A table is
one object set, so `common.object_set` is not asked for it (`ENTRY_SETTING_INVALID` when given).

### T4. Other column names, mapped explicitly

A table whose columns carry other names is mapped in the settings, never guessed:

```toml
[table.columns]
condition = "Treatment"
biological_repeat = "Replicate"
position_id = "ImageNumber"
```

Each mapped column is renamed before validation, and the mapping is recorded. The validator's near-miss rule stays: a
column that looks like a key and is not mapped is refused, and its fix now also offers the `[table.columns]` line. This
mapping is what makes the entry work with tables from many tools without guessing any key.

### T5. The FOV table

`table.fovs` names a second file, one row per acquired field, fields without observations included, in the same
formats. Without it, the FOV table is rebuilt from the observations (`fov_table_from_observations`, as the library
does), with its warning; the record holds `fovs_from_observations = true`, and the report says that fields without
observations cannot be counted.

### T6. Rows of several channels or planes

A column that splits one field into several rows (`channel`, `z`, `t`) is never ignored (the near-miss rule). The
settings say what it is: `table.group_cols = ["channel"]` analyses each value apart (the library's `group_cols`), or
`table.select = {channel = "collagen"}` keeps the rows of one value. The choice is recorded.

### T7. A feature column with no value

A named feature column that holds no value in any row is dropped and listed in the record and the report, as
MorphoFeature's exporter removes and lists it (owner answer [Q-T1](#owner-answers-of-5-december-2026)); a column with some
values keeps every value, missing ones included (no imputation).

### T8. Two functions

MorphoCoverage adds two public functions; neither adds a rule of its own. Both read the file(s) (T2), map the columns
(T4), apply `table.select` (T6) and drop the empty feature columns (T7); then:

- `check_table(path, settings=None, *, fovs=None) -> DataCheck` runs the existing `check_tables` and returns every
  problem with its fix, without raising for bad data. `morphocoverage check <table>` calls it.
- `load_table(path, settings=None, *, fovs=None) -> LoadedTable` returns the observation and FOV tables, the feature
  columns, the SHA-256 of each file read and what was mapped, selected and dropped; it raises
  `coverage_tables_refused` with every problem `check_table` finds. The entry and every workflow take its tables.

The export reader may later read each exported table through `load_table`, so that one loader serves both inputs; that
is not required by this amendment.

### T9. Record and identity

The input identity is the SHA-256 of each file read, with the `[table]` settings among the recorded choices
(RE10). *Amended 16 December 2026: those settings are in `[entry]` ([ADR 0013](0013-one-entry-settings-section.md#amendment-of-16-december-2026-the-placements-of-this-release)).* `run_folder` holds those digests and `plane_histograms` `{}`, as in A9; `source` holds the table's path
(information only). A table has no producer manifest, so no digest is verified against one: its provenance is the
user's, and the record says so (`input_kind = "feature_table"`).

### T10. The control, and the output

The control is `common.control` in the settings (a table has no description block to suggest it); without one, the
questions that need a control say "not applicable: no control is declared", as the report already does. The output is
`<table stem>__morphocoverage` next to the table (RE9 applied to its input).

### T11. Refusals

Two new codes of the same family: `coverage_input_missing` (the path is neither a feature output nor a file) and
`coverage_table_unreadable` (an unknown extension, a missing `pyarrow`, a file that cannot be parsed, a mapped column
that is not there). A table that fails the data format is `coverage_tables_refused`, with the validator's problems,
unchanged.

### T12. What does not change

MorphoCoverage still imports neither preprocessing nor normalization and adds no dependency. The feature-output route,
its verification against `run_manifest.json` and its codes are unchanged. E8 reads "given a feature output **or a feature
table**".

### T13. Conformance and migration

- **Conformance (E8, amended):** `fiberfeatures run`'s `features.csv` from a run folder of `v01`, through
  `morphocoverage run` with `table.select` on its channel, equals `report` on the same tables in Python; a table from
  another tool through `[table.columns]`; and each T11 refusal before anything is computed or written.
- **Migration:** a MorphoCoverage minor release (the two functions and the entry's table input); fiberfeatures writes
  `fovs.csv` (owner answer Q-T3) and its "Comparing conditions" page names `morphocoverage run features.csv` with
  `table.fovs = "fovs.csv"`. MorphoFeature and preprocessing are unchanged.

### Owner answers of 5 December 2026

- **Q-T1. A feature column with no value:** dropped and listed ("Drop and list it"), as [T7](#t7-a-feature-column-with-no-value) says.
- **Q-T2. Excel files:** out of scope ("No, save as CSV"): no `.xlsx` reader and no new dependency; an `.xlsx` path is
  `coverage_table_unreadable`, whose fix says to save the sheet as CSV.
- **Q-T3. A FOV table from fiberfeatures:** yes ("write fovs.csv"): `fiberfeatures run` writes `fovs.csv`, one row per
  processed or valid-empty field, failed and excluded images left out, so fields without observations count; `table.fovs`
  names it. A fiberfeatures change, listed in [T13](#t13-conformance-and-migration).

## Amendment of 16 December 2026: a brick's `channel_ids` through MorphoFeature

***Accepted** by the owner on 16 December 2026 (proposed 15 December 2026, [PR #137](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/137)).
The owner's decision: a tool measures only the channels it is asked for, and says so. MorphoFeature implements this section;
the bricks' own changes (`channel_ids` in `[common]`, `channels` renamed) are [ADR 0013's amendment of 16 December 2026](0013-one-entry-settings-section.md#amendment-of-16-december-2026-the-placements-of-this-release).*

**The problem.** [ADR 0013](0013-one-entry-settings-section.md) puts `channel_ids` in a brick's `[common]`, and its owner
answer 2 says that MorphoFeature passes the shared keys to providers with the rest of `common`. No provider declares
`channel_ids`: through MorphoFeature each request names its channels. [ADR 0011](0011-brick-settings.md#through-morphofeature)
item 2 refuses a key the provider's manifest does not declare. So a settings file made for a brick alone, with its channels
in `[common]`, is refused by MorphoFeature, and one file can no longer serve both. The only exception today is
`keep_border_objects` ([A7](#a7-morphofeature)), whose rule does not change.

**What MorphoFeature does today.** ADR 0011's amendment of 2 December 2026 says that a key of a section other than `common` and
the request's is left out when it is undeclared and at its default, and that any other value is refused. MorphoFeature
differs: as released (v0.9.0), it leaves out every key of such a section, whatever its value, and lists it in `not_passed`. A
fiberfeatures file with `[run] channel_ids = ["DNA"]` is therefore accepted today, with no message when the requests use
other channels.

### A13. A brick's `channel_ids` through MorphoFeature

- **The requests name the channels.** A brick's `common.channel_ids` is the choice of the brick's own entry. MorphoFeature
  accepts it, does not pass it to the provider, and lists it in `not_passed`.
- **A difference is said.** When it differs from the channels of that brick's requests, `check` and `run` each say so once
  for the brick, in plain words, with both lists. For example: `fiberfeatures: its settings name the channels DNA and COL1,
  but this run's requests use DNA. The requests decide, so only DNA is used.` It is not a refusal, and no value changes.
- **What is compared.** The set of channel IDs the file names, with the set of channel IDs that all of the brick's
  requests read, object and patch requests together. The order does not count. `"all"`, where a brick's entry accepts it,
  means **every channel of the run**.
- **A provider that declares `channel_ids`** as a parameter receives it like any other declared key of `common`.
- **The old section names, until the bricks have moved** (ADR 0013, Migration):
  - A key of a brick's old entry section (`[run]`, `[objects]`, `[input]`, `[output]`) is left out and listed in `not_passed`,
    whatever its value, as MorphoFeature does today. For these sections this replaces ADR 0011's "any other value is refused". A `device`
    there is the exception: it is never ignored ([ADR 0002](0002-shared-request-resolver.md) AR9).
  - A `channel_ids` in an old section (fiberfeatures' `[run]`) follows the first three rules above: a difference is said.
    A channel list under another name (`channels` in MorphoObjects, MorphoEmbed and MorphoRelate, before their move) is only
    listed. These three bricks rename it `channel_ids` and put it in `[common]` with their move (owner decision of
    16 December 2026, [ADR 0013](0013-one-entry-settings-section.md#amendment-of-16-december-2026-the-placements-of-this-release)).
  - This ends for a brick with the release that moves its keys: the old section is then unknown and refused. When every brick has
    moved, ADR 0013's last migration step applies, and MorphoFeature refuses every section that is not `common`, the
    request's or `entry`.

### Alternative considered: refuse a different list

MorphoFeature could refuse a brick's `common.channel_ids` that differs from its requests' channels, as it does for
`keep_border_objects`. Nothing written in a file would then go unused, but a file made for the brick alone would often have to be edited
before MorphoFeature accepts it. Rejected by the owner on 16 December 2026.

**Why A13.** A request may use fewer channels on purpose, for example one feature on
one channel of three, so a difference is often not a mistake. `keep_border_objects` is different: it is one setting of the
whole run, so two values contradict each other. The cost of A13 is that a person may miss the message; `not_passed` in the
run record still lists the key.

### Conformance of A13 (rows of E7)

| Row | Assertion |
|---|---|
| A13a Accepted | A brick's file with `common.channel_ids` equal to its requests' channels is accepted; the key is in `not_passed`, the provider does not receive it, nothing is said, and the tables are byte-identical to those of the same run without the key |
| A13b A difference | With another list: the same tables, and one message for the brick in `check` and one in `run`, naming the file's channels and the channels used. With object and patch requests of the brick there is still one message |
| A13c What is compared | The same channels in another order: nothing is said. `"all"`: nothing is said when the brick's requests use every channel of the run, otherwise the message names every channel of the run as the file's |
| A13d A provider that declares it | It receives `channel_ids`, and the key is not in `not_passed` |
| A13e An old section | `[run] channel_ids` before the brick's move: as A13a and A13b. Another key there, not at its default: accepted and listed. After the brick's move: the section is refused as unknown |
| A13f Unchanged | Any other undeclared key of `common`, not at its default, is refused and named; `keep_border_objects` as in A7 |

### Owner decision of 16 December 2026

The question was: when a brick's settings file names other channels than the requests of the MorphoFeature run, use the
requests' channels and say so (A13), or refuse the file until both agree (the alternative)? **Answer: A13.** A tool measures only
the channels asked for, and says so.

## Amendment of 16 December 2026: a run of another version says what to do

***Accepted** by the owner on 17 December 2026 (proposed 16 December 2026, [PR #138](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/138)).
Its messages replace the fixed message of `RUN_FOLDER_VERSION` in the [run-folder family](#the-run-folder-family-built-by-preprocessing).*

**The problem.** `RUN_FOLDER_VERSION` has one message for every other version: "Run preprocessing {release} again into the
same output folder". For a run that is **newer** than the installed preprocessing this is harmful: whoever follows it
replaces the newer run with an older one. For an **older** run it is right, but it leaves out that the next run may take
nothing from the old one.

**What a released version does** (run on 16 December 2026: preprocessing v0.10.1 with its pinned normalization, on copies of
two real runs of manifest version 7, which is not released yet):

- `RunInputs.open` says:
  `RUN_FOLDER_VERSION: {path} was written by another preprocessing (run manifest version 7; this one reads 6). Run preprocessing 0.10.1 again into the same output folder; nothing is converted. Nothing was read or written.`
- `morphobricks-preprocessing run` into that folder then succeeds. It replaces the version 7 run with a version 6 one and
  ends with exit status 0. Its only words on it are "All rows were computed because the earlier run manifest could not be
  read." and a traceback that ends with the same advice.
- On made-up runs, with the preprocessing in development: after a run of manifest version 8 or 4, the run that follows reads
  an excluded image again, goes back from 64 to 65536 bins and has no masks folder, unless each is stated again. After a
  version 5 run, whose manifest can still be read and only its histogram table cannot, all three are kept.
  *Amended 25 December 2026, owner: only the current run-manifest version is read.*

### A14. The messages of `RUN_FOLDER_VERSION`

The code, its constructor, `paths`, `reason` and the order of the checks do not change. `{what}` is the file: `run manifest`,
`histogram table`, `conversion record` or `run report`. `{release}` is the installed preprocessing.

**Newer** means that `{found}` is a whole number, written as text, above every version this preprocessing reads of that file.
Every other value is **not newer**: a lower number, and one that is not a version at all.

| Case | Message |
|---|---|
| Newer, any file | `RUN_FOLDER_VERSION: {path} was written by a newer preprocessing ({what} version {found}; this one, {release}, reads {expected}). Update first: install the current release of the MorphoBricks tool you are using, which brings its own preprocessing. Do not run preprocessing {release} into this folder: it would replace the newer run. Nothing was read or written.` |
| Not newer: run manifest or run report | `RUN_FOLDER_VERSION: {path} was written by another preprocessing ({what} version {found}; this one reads {expected}). Run preprocessing {release} again into the same output folder; nothing is converted. The experiment description (morphobricks.toml) is kept. Give everything else again: the axes, the excluded images, the masks folder and any setting you changed. Nothing was read or written.` |
| Not newer: histogram table | `RUN_FOLDER_VERSION: {path} was written by another preprocessing ({what} version {found}; this one reads {expected}). Run preprocessing {release} again into the same output folder; nothing is converted. The experiment description (morphobricks.toml) and the settings of the old run are kept. Nothing was read or written.` |
| Not newer: conversion record | `RUN_FOLDER_VERSION: {path} was written by another preprocessing ({what} version {found}; this one reads {expected}). Convert the original images again into a new folder, then run preprocessing {release} on that folder. Nothing was read or written.` |

- **"Install the current release of the tool you are using"**, not "update preprocessing": most people meet this message in an
  analysis brick, and each brick pins its own preprocessing. Updating preprocessing alone would break that pin.
- **The conversion record** has its own row because running again does not help there: preprocessing refuses the folder of
  copies (`conversion_record_unreadable`) and says to convert again. Today's message contradicts it.
- Bricks pass the message on unchanged, as before.

**Q-A14. Should the run itself refuse? Owner answer: yes** (Q15 of 16 December 2026, details 17 December 2026;
[preprocessing roadmap, owner decision 9](https://github.com/CellMigrationLab/morphobricks-preprocessing/blob/main/docs/developer/roadmap.md#owner-decisions)).
The message helps only who opens the folder; without this, `run` replaces a newer run without asking.

- `run`, its plan and the mask step refuse an output folder whose run manifest is newer, before anything is read or
  written, not even the lock.
- **Newer** is the `manifest_version` only, as defined above. A later preprocessing release recorded in the manifest, with
  the same `manifest_version`, is not newer.
- The refusal is `RUN_FOLDER_VERSION` with the first message above (newer, any file), not an issue of its own.
- Commands that do not replace a run (`check`, `describe`, `declare-masks`, `calibrate`, `tissue-mask`, `convert`) are
  unchanged. The readers (`RunInputs.open` and the bricks) get no new refusal; in #747 they kept today's
  `RUN_FOLDER_VERSION` message, so only the refusal of `run` and the mask step gave the first message above. The readers'
  A14 messages came in a later change, preprocessing [#754](https://github.com/CellMigrationLab/morphobricks-preprocessing/pull/754)
  (Fixes #751; merged 18 December 2026 as `9596aa6`, on `main` after the v0.11.0 tag, so in the next release).
- Implementation: preprocessing PR [#747](https://github.com/CellMigrationLab/morphobricks-preprocessing/pull/747) (merged 18 December 2026 as `fb4d392`; in preprocessing v0.11.0).

### Releases already published

v0.10.0 and v0.10.1 keep the old advice. v0.10.1 replaces a newer run, as tried above. The amendment protects from the next release on: that
release, meeting a later one.

Can manifest version 7 prevent it in the installed ones? Not properly:

- The only part of the old message that the run can change is `{found}`, which is printed as it is written. With
  `"manifest_version": "7, newer than this preprocessing: update it and do NOT run it again here"`, v0.10.1 does print that
  text (tried), but the old advice still follows it, and `run` still replaces the run. The version would no longer be a version
  for any reader. *Not proposed.*
- Another file name for the manifest would only change the message to `RUN_FOLDER_NOT_A_RUN`, "run preprocessing first", and a
  run would still write its tables into the folder (read in the code, not tried). *Not proposed.*

What helps is to say it where people upgrade: the release notes of the wave, and each brick's page on updating, say to update
every tool together and not to run an older notebook into an existing output folder.

### What each repository must change

Read at the releases of the v0.10 wave and on main, 16 December 2026 (not run).

| Repository | The text or its test today | Change |
|---|---|---|
| morphobricks-preprocessing | the constructor `run_folder_errors.run_folder_version`; tests `test_run_folder_errors.py`, `test_manifest_version.py`, `test_convert_integrity.py`, `test_run_inputs_stopped.py`; contract §21 | the messages, one test for each row and one for Q-A14 (Q-A14: preprocessing PR #747) |
| MorphoFeature | `tests/test_earlier_runs_refused.py` compares with preprocessing's text, then looks for "this one reads 6", "nothing is converted" and "Run preprocessing {release} again" on a version 4 manifest | the versions read; the rest stays true. Its own sentence for a changed pin (`run_verification.read_versions`) agrees with A14 |
| CellPatcher | the notebook and `docs/advanced/normalization.md` explain the code; the notebook says "a run written by an older preprocessing version" and to run preprocessing | both cases in the notebook. Its tests check the code and that the text is unchanged |
| fiberfeatures | `docs/advanced/results/outputs-and-quality-control.md`: "Recreate the run with a compatible preprocessing version" | both cases. Its test checks code, `reason` and `paths` only |
| MorphoEmbed | `docs/advanced/reference/refusals.md`: "Run manifest too old; regenerate preprocessing output" | both cases. Its test checks the code only |
| MorphoRelate | `docs/advanced/overview.md` and `getting_started.md`: run preprocessing again for a run of v0.5.1 or earlier, which is right | none needed. Its tests check the code only |
| MorphoObjects | its test checks the code only | none |
| MorphoCoverage | does not open a run folder | none |

Each brick changes in the pull request that moves its preprocessing pin. The vendored `refusal_codes.toml` does not change: it
holds the code, not the text.

### Conformance (rows of E2)

| Row | Case | Expected |
|---|---|---|
| A14a | A run manifest one version above the highest read | The first message; `code`, `paths` and `reason` as today |
| A14b | A run manifest below the lowest read; and one whose version is not a whole number | The second message. After running again as it says, the description is byte-identical |
| A14c | A readable version 5 manifest with its version 5 table | The third message. After running again with nothing stated, exclusions, bins and masks are kept *Amended 25 December 2026, owner: a version 5 manifest is no longer read, so this case no longer exists.* |
| A14d | A conversion record and a run report, one version above and one below | The first message for each above; the fourth and the second below |
| A14e | `run`, its plan and the mask step into the folder of A14a (Q-A14) | Refused before anything is read; every file in the folder is byte-identical |
| A14f | Each brick that opens a run folder, given A14a | The same code and the same `str()` |

## Amendment of 23 December 2026: the tables of an entry output are Parquet

*Owner decision of 23 December 2026 ([#188](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/188#issuecomment-8005543600)):
"the tables of an entry output are Parquet by default, with a setting that writes CSV instead". It completes the decision of
2 December 2026 ("CSV in v0.10.0, Parquet in the next minor", [#86](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/86)).
The owner accepts this text by merging its pull request.*

**The problem.** Three entries (MorphoObjects, MorphoEmbed, fiberfeatures) write their tables as CSV only. A CSV keeps no
types: `01` can come back as `1`, and an empty column has none. The plane histograms
([ADR 0008](0008-plane-histograms-v6.md)) are Parquet already; the entries of MorphoFeature and MorphoRelate ask for the
format (`format`: `"parquet"` or `"csv"`).

### A15. The format

1. **Which tables.** Every table that the entry of MorphoObjects, MorphoEmbed or fiberfeatures writes into its output, the
   lists of what was not measured included. The other files (`settings_used.toml`, the JSON records) do not change.
2. **The setting.** `format` in `[entry]`, the name and values that MorphoFeature and MorphoRelate already have:
   `"parquet"`, a Spec default ([closed list](#spec-defaults-closed-list)), or `"csv"`. It applies to every table of the
   output, which never holds both formats. It is identity (`affects_values: true`): the other format in the same folder is
   `ENTRY_OUTPUT_EXISTS`. MorphoFeature and MorphoRelate keep asking for it, as today.
3. **The same content.** Both formats hold the same tables under the same names (`.parquet` or `.csv`), with the same
   columns, rows, order and values, and no index column. A missing value, an undefined one (NaN) and an empty text are null in
   Parquet and an empty cell in CSV.
4. **Types in Parquet.** Identifiers, statuses and reasons are `string`; planes, time points, labels and counts are `int64`;
   measured values keep their floating-point type. They do not depend on the data: a table without rows, or a column without
   a value, has the same types. The CSV is written as today.
   *Added 24 December 2026 (owner answer):* names such as `01` are text. Excel and a plain `pandas.read_csv` turn them into 1:
   use Parquet, or read these columns as text, e.g. `dtype={"condition": str, "biological_repeat": str, "technical_repeat": str, "position_id": str}`.
5. **The record** says which format was written: `settings` holds `entry.format` with its source, and `outputs` names each
   file with its extension and its SHA-256, which reuse still verifies (RE10). There is no second digest: unlike the
   histogram table's (ADR 0008 PQ6), the content of these tables is not part of an entry's identity.
6. **Readers accept either format,** by the extension. MorphoCoverage already does (T2). It keeps the SHA-256 of a table's
   file in its own identity (A9, T9), so the same table in the other format, or written by another `pyarrow`, is another
   input there: refused as different, never reused wrongly.
7. **`pyarrow>=18`** is declared by each brick that writes these tables (ADR 0008 PQ8) and imported only when one is
   written or read. An entry never falls back to CSV by itself.

*The code:* one shared module, [`tools/brick_tables.py`](../../tools/brick_tables.py), writes these tables in both formats; a
brick vendors it ([vendoring.md](../vendoring.md#the-table-module-adr-0007-a15-runtime-code-its-own-pin)).

**Unchanged.** CellPatcher's export (`patches.csv`, `images.csv`, `positions.csv`), which other tools read with the patches;
`window_histograms.csv` (ADR 0004 EW11); `calibration.csv` and `experiment_design.csv`; the tables MorphoCoverage writes.
No refusal code changes.

### Migration of A15

- Gate G11 accepts a default only from its copy of the closed list, `tools/gates/spec_defaults.toml`. The row for `format` goes
  there first, in its own change, and each brick takes the gates again before it declares the setting.
- Each of the three bricks changes in its next release, on its own.
- An output written before is not converted. The new release is another code identity, so the same command into the same
  folder is `ENTRY_OUTPUT_EXISTS`, as for every release, and the old folder stays as it is.
- **What a user notices,** said in each brick's changelog and on its page on outputs:
  - the tables end in `.parquet`, and a spreadsheet does not open them;
  - a script that names a `.csv` file needs the new name, or `format = "csv"` in `[entry]` (on the command line,
    `--set 'entry.format="csv"'`), which gives the files of before.
- A page or notebook that names one of these files names the `.parquet` one. For fiberfeatures with MorphoCoverage (T13):
  `morphocoverage run features.parquet` with `table.fovs = "fovs.parquet"`.

### Conformance of A15 (rows of E3, E6 and E8)

| Row | Case | Expected |
|---|---|---|
| A15a | E3 for these tables, in both formats | CSV: byte-identical, as today. Parquet: read back, the tables of both routes have equal column names, order, types, rows and values, bit for bit; the files' bytes are not compared, because they depend on the `pyarrow` version |
| A15b | A run with no object, one with no failed image, and a measured column with no value | The types of item 4 |
| A15c | A condition or repeat named `01`, a label above 2^53, a NaN | `01` as text, the exact integer, null |
| A15d | E6: a second identical call; the other `format`; then one table with a changed byte | Reused; `ENTRY_OUTPUT_EXISTS` naming `entry.format`; refused as today |
| A15e | E8 on `features.parquet` and `fovs.parquet`, and on the CSV files | The same report as in Python |
| A15f | The same run in both formats | Read back, the same tables, columns, rows and values |
| A15g | No `format` given; `format = "xlsx"` | Parquet, recorded as `spec_default`; `ENTRY_SETTING_INVALID` |

## Amendment of 26 December 2026: a setting that has a default may be left out

*Accepted: owner decision of 26 December 2026 ("Yes, all programs"). It replaces RE5 and R2 on this point, in every program.*

**The problem.** RE5 and R2 asked for every required setting, also for one with a default in the brick's `defaults.toml`. A
person who wrote only what they had to choose got a refusal that listed settings they had no reason to change: more than 20 in
the programs with many settings. The rule was there so that "nothing the person did not see reaches the run". Saying each
default that is used reaches the same aim, and a short file shows better what the person did choose.

### A16. The rule

1. **A setting that has a default may be left out**, in every program (but for item 11): the Spec's default
   ([closed list](#spec-defaults-closed-list)), else that of the brick's `defaults.toml`. The default is then used. It counts
   like a given value for the conditions of other settings (`{"when": ...}`).
2. **A setting without a default is the person's choice and is asked as before:** the channels, the masks and the like. No
   default is added to such a setting to make files shorter; a new default is an owner decision. A default that is not among
   the values this folder allows is not used: the setting is asked.
3. **It is recorded as a default.** The record's source is `brick_default` (`execution_default` for an execution setting,
   RE7; `spec_default` as before). In `settings_used.toml` its line ends with the comment `# default`; the file is otherwise
   an ordinary settings file.
4. **`check` lists every default used,** in a few lines: one paragraph per section, a long list or table by its size.
   preprocessing has the one function for this list and the one for the file; no program writes its own.
5. **The identity holds values, not sources.** A short file and a full file with the same values give the same tables, the
   same identity, and reuse each other's output (RE10).
6. **Refused as before:** an unknown name, a value that is not allowed, a recorded fact, a `"<CHOOSE: ...>"` left in the file
   (it says that the person has still to choose, whatever the default).
7. **The order** in which a value is taken: given, an earlier output's record, the Spec's default, the notebook's device, the
   one allowed value (`fixed`), the brick's default.
8. **The device.** A device that nobody named and whose declared default is `cpu` is `cpu`, as
   [ADR 0002](0002-shared-request-resolver.md#a-default-device-cuda-owner-decision-of-15-december-2026) says; a default
   `cuda` follows that ADR. Neither is ever switched silently.
9. **Through MorphoFeature** ([ADR 0011](0011-brick-settings.md#through-morphofeature)) a brick's settings may be left out in
   the same way. MorphoFeature passes only the values set, the brick applies its own default, and MorphoFeature's `check` and
   record list these defaults too. Item 5 holds for MorphoFeature's own settings; a brick's part is in the identity as
   it was given, so its short and its full form are two outputs with the same tables.
10. **preprocessing's own settings file** already works so: a key left out takes the earlier run's value where the run
    records one, else its default. `run --settings FILE` prints the defaults used. The run manifest holds the values and not
    whether they were given: every program's identity starts from it, so a mark there would make a short and a full file two
    different runs.
11. **A few settings must be given although they have a default** (owner decision of 26 December 2026, "keep asking"): those
    whose usual value fits one study and could mislead in another. The brick marks each in its declaration (`must_give`).
    When the run needs such a setting and nobody gave it, it is refused with `ENTRY_SETTING_MISSING`, which names it and shows its default as the usual value, a suggestion. This is the same in
    every route: the brick alone, through MorphoFeature and live. When the run does not need it, item 1 holds.

`<brick> settings -o FILE` still writes every default out, and a full file works as before. Gate G11 does not change: the
`default` field of `entry_settings.json` stays for the closed list, and a brick's own default stands in `defaults.toml`.

### Conformance of A16 (rows of E4 and E5)

| Row | Case | Expected |
|---|---|---|
| A16a | A file with only the settings that have no default | The run is done; every other setting is recorded with the source of item 3 |
| A16b | The full file with the same values, into the same output | Reused; the tables of two separate outputs are byte-identical |
| A16c | A setting without a default left out; a `"<CHOOSE: ...>"` left on a setting that has one | `ENTRY_SETTING_MISSING` naming it, and no setting that has a default beside it |
| A16d | A misspelled name | `ENTRY_SETTING_INVALID` naming it; its default is not used in silence |
| A16e | A default that makes another setting required | That setting is asked |
| A16f | `check` on A16a, and on a file that gives everything | Every default used, by section; no list |
| A16g | `settings_used.toml` of A16a given as the settings | The same identity |
| A16h | A setting of item 11 left out: where the run needs it; where it does not | `ENTRY_SETTING_MISSING` naming it, with its usual value; its default is used, as in A16a |

## Open questions for the owner

*Questions 1-7 were decided on 17 November 2026 ([owner decisions](#owner-decisions-of-17-november-2026); Q1 later superseded by D1, Q4 and Q5 by the decision of 19 November 2026 on [MorphoCoverage](#morphocoverage)); questions 8-13 on 30 November 2026 ([R6](#r6-owner-answers-of-30-november-2026)). The questions, with their recommendations and alternatives, are in git history.*
