# ADR 0002: one shared request resolver in preprocessing, both routes kept

- **Status:** Accepted (owner, 10 November 2026: the architecture AR1-AR9 with its audit, the
  no-compatibility policy AR10 and the rulings AR11; the first draft's three questions were answered
  the same day, [below](#owner-answers-10-november-2026)). Amended on 11 November 2026 for
  parent-label masks (resolver contract version 2,
  [below](#resolver-contract-version-2-parent-label-masks-11-november-2026); ADR 0001 PL1). AR5 is
  amended by [ADR 0005](0005-binary-masks.md) (accepted, 15 November 2026): one helper in
  preprocessing applies the conversion, 8-connected and fixed, and the resolver records it (resolver
  contract version 3, [below](#resolver-contract-version-3-the-conversion-record-adr-0005)).
  Amended on 17 November 2026 for the recorded FOV subset (owner decision AR12, G4 scenario A04;
  resolver contract version 4,
  [below](#resolver-contract-version-4-the-recorded-fov-subset-17-november-2026); it amends ADR 0005
  BM10's supported set and fixture F13): the decision is the owner's; its encoding (field name,
  record keys, code name, message, digest) is proposed for review in the PR that adds it.
  Implementation: the resolver lives in morphobricks-preprocessing (first implemented on
  `claude/resolve-request` for v0.5.1; the consumers' pins are in [pins.md](../pins.md)).
  Specification only: no description fixture, golden or validator changes
  (`python -I tools/audit/refval.py fixtures .` unchanged); AR12 adds the reference rules
  `tools/fov_scope_spec.py` and their golden cases (`python -I -m pytest tools`).
  Amended on 1 December 2026 by owner decisions 1, 2 and 4 ([#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858)): AR12's `scope_digest` is part of
  the fit cache key (decision 1); the v0.10.0 wave ships contract version 4 (decision 2; **superseded** by [ADR 0010](0010-experiment-v1-volumes.md) VZ37: v0.10.0 shipped version 3, and AR12 ships in version 5, so version 4 is never released); AR10 keeps
  readers for old data and removes old setting names and aliases before 1.0 (decision 4).
  Amended the same day by owner decision 10 ([#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301871279)): older run-manifest versions stay readable (AR11 (7)).
  Bounded on 13 December 2026 (owner decision in chat, recorded in [#125](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/125)): "older" means run-manifest versions 5 and later. Versions 1–4 are refused with `RUN_FOLDER_VERSION`: when decision 10 was made, versions 1–4 were already refused, since preprocessing has read only version 5 from v0.6.0 (`READ_VERSIONS = (MANIFEST_VERSION,)`), so the decision never covered them.
  Amended the same day by owner decision 13 ([#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7302883526)): resolver-contract-3 run records stay readable but are not reused (AR12).
  *Amended 21 Dec 2026, owner answer R1:* consumers accept any resolver contract version at or above their
  minimum within the same contract major; versions are numbered MAJOR.MINOR from now on and preprocessing
  raises the major only for a breaking change. The exact supported sets stated below (`{3}`, `{4}`, `{5}`)
  are superseded; version 4 was never released ([ADR 0005 BM10](0005-binary-masks.md#resolver-version-check-bm10)).
  Contract version 5 (AR12 with ADR 0010) is implemented on preprocessing `main`, released from v0.11.0;
  draft preprocessing#617 is superseded (owner answers of 21 Dec afternoon, stale status line).
  *Amended 21 Dec 2026, owner answer R19:* the lower-case reason codes are included in the one registry generated from
  the code ([ADR 0010](0010-experiment-v1-volumes.md#refusals-and-warnings-that-change-and-their-precedence)).
- **Tracking:** [roadmap §5 Stage 2 and §6](../roadmap.md);
  [conformance plan §4](../conformance-plan.md); [ADR 0001](0001-experiment-description-v1.md)
  (the description and its gates; this ADR changes no rule of it, and AR10 supersedes RC1's
  clause on undescribed runs, see Consequences);
  evidence: MorphoFeature `docs/restart/designs/architecture-evidence-2026-11-10.md` and
  `chatgpt-answers/batch37-answer-2026-11-09.md` on branch `claude/restart-doc` (not in this
  repository).
- **Why a second ADR file, not a section of ADR 0001.** Every decision so far is a section of
  ADR 0001 because every one of them rules on the experiment description v1 (its fields, its
  physical scenarios, the scope of its gates). This decision rules on something else: a
  **runtime contract between repositories** (who interprets a description for a run, who labels,
  who decides capability, how two routes are proven equal), with its own version number and
  conformance suite. It therefore gets its own file, numbered next, and ADR 0001 keeps a one-line
  pointer so its decision index stays complete. The decision tables keep ADR 0001's format
  (accepted decision, rejected alternative, Spec section, fixtures or scenarios).

## Rules in force (consolidated 6 December 2026)

*Since 21 Dec 2026 the rules in force are in the [decision register](../register/README.md) (DOC-030). The table below is kept as it stood.*

A reading aid, added on 6 December 2026 (owner decision on the external audit's §2.2). It says which
text rules each decision today; it decides nothing. The decision text below is unchanged and remains
the record; where this table and that text seem to differ, the text the table points to rules, and
the difference is a defect to report.

| Rule | In force as | Where | Status |
| --- | --- | --- | --- |
| AR1 | `RunInputs.resolve_request` in preprocessing is the only interpreter of a description for a run; it reads no pixel, labels nothing, writes nothing. | [AR1](#decisions-owner-10-november-2026-all-accepted) | in force |
| AR2 | Direct routes and the MorphoFeature route are both kept; no brick depends on MorphoFeature. | [AR2](#decisions-owner-10-november-2026-all-accepted); [ADR 0007](0007-run-folder-entry.md) (the entry is not a third route); [ADR 0014](0014-single-route.md#alternatives-rejected) | in force |
| AR3 | A selection is one plane or one Z-volume; a `volume` request needs `volume_support`; a `plane` request on a volume is served only for explicit `z_indices`, never by expanding Z; `A_Z_INDEX_NOT_IN_IMAGE` for an index an image lacks. MorphoFeature stays 2-D. | [AR3](#decisions-owner-10-november-2026-all-accepted), [contract version 5](#resolver-contract-version-5-volumes-adr-0010); [ADR 0010 plane requests](0010-experiment-v1-volumes.md#plane-requests-on-a-volume-vz11), [interactions](0010-experiment-v1-volumes.md#interactions) | amended by ADR 0010 (contract version 5; not implemented) |
| AR4 | Cross-route conformance on the shared 2-D capabilities, as defined in conformance §4. | [AR4](#decisions-owner-10-november-2026-all-accepted) | in force |
| AR5 | A `binary` mask as objects needs the recorded `binary_mask_policy`; preprocessing's `RunInputs.read_objects` applies it, 8-connected, and the resolver records the conversion. | [AR5](#decisions-owner-10-november-2026-all-accepted), [contract version 3](#resolver-contract-version-3-the-conversion-record-adr-0005); [ADR 0005](0005-binary-masks.md#decisions) (BM1, BM2, BM6) | amended by ADR 0005 |
| AR6-AR7 | Inferential outputs name the biological unit (`repeat_group`); the resolver classifies, MorphoFeature decides provider capability and records scope and device. | [AR6, AR7](#decisions-owner-10-november-2026-all-accepted); [ADR 0017](0017-unpaired-design.md) (under MorphoCoverage's declared unpaired design the unit is still `repeat_group`, counted on each side) | in force; AR6 amended by ADR 0017 (accepted 15 December 2026, not yet implemented) |
| AR8 | The resolver contract carries a version number (`RESOLVER_VERSION`) and its own conformance suite. | [AR8](#decisions-owner-10-november-2026-all-accepted) | in force (versions in the rows below) |
| AR9 | The device (`cpu` or `cuda`) is explicit and recorded; `cuda` named without a usable GPU is refused. A declared default `cuda` becomes `cpu` without a usable GPU, with a warning and a record. A provider manifest whose `device` parameter names a device outside its `devices` is refused at discovery. | [AR9](#decisions-owner-10-november-2026-all-accepted), [device declarations](#provider-manifests-a-device-parameter-that-contradicts-devices-owner-decision-of-15-december-2026), [default `cuda`](#a-default-device-cuda-owner-decision-of-15-december-2026) | in force; device declarations added by owner decision of 15 December 2026 (implemented in MorphoFeature #359, not yet in a release); default `cuda` added the same day (not implemented yet) |
| AR10 | No backward compatibility before the first pipeline release; every run needs a published description (`A_DESCRIPTION_REQUIRED`); old versions are refused, never converted; but readers for old data stay, and old setting names and aliases are removed before 1.0; plane histogram schema 5 is the exception. | [AR10](#decisions-owner-10-november-2026-all-accepted) (its amendment); [ADR 0008](0008-plane-histograms-v6.md) PQ7; [ADR 0011](0011-brick-settings.md) | amended by owner decision 4 of 1 December 2026 (#66) |
| AR11 | Rulings (1)-(8) stand; (7): older run-manifest versions (versions 5 and later; versions 1–4, already refused when decision 10 was made, stay refused with `RUN_FOLDER_VERSION`: owner, 13 December 2026, [#125](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/125)) stay readable, but runs with version 5 histogram tables need them recomputed. ADR 0010's versioning section and ADR 0009 follow it (aligned 6 December 2026). | [AR11](#decisions-owner-10-november-2026-all-accepted) (its amendment); [ADR 0010 versioning](0010-experiment-v1-volumes.md#versioning-and-compatibility) | amended by owner decision 10 of 1 December 2026 (#66); bounded 13 December 2026 (#125) |
| AR12 | `Request.fov_subset` is explicit and recorded as `fov_scope`; `scope_digest` (with `z_indices` from version 5) is part of every output and cache identity, the fit cache key included; contract-3 run records stay readable but are not reused. | [AR12](#decisions-owner-10-november-2026-all-accepted), [contract version 4](#resolver-contract-version-4-the-recorded-fov-subset-17-november-2026), [contract version 5](#resolver-contract-version-5-volumes-adr-0010); [ADR 0010 VZ37](0010-experiment-v1-volumes.md#owner-answers-of-2-december-2026-on-the-draft-implementation-vz30-vz35-recorded-accepted) | amended by owner decisions 1 and 13 of 1 December 2026 (#66) and by ADR 0010 (ships in version 5); not implemented. *Amended 21 Dec 2026 (stale status line): implemented in contract version 5, released from preprocessing v0.11.0* |
| Contract version 1 | Base request, output and rules; "a mask ID twice" replaced by version 3's rule; a channel ID twice stays malformed. | [version 1](#the-resolver-contract-version-1-normative-for-the-consumers) | amended by versions 2 and 3 |
| Contract version 2 | `parent_labels_support`; `parent_labels_as_area` in `region`; `A_MASK_NOT_INSTANCES` as objects. | [version 2](#resolver-contract-version-2-parent-label-masks-11-november-2026) | in force |
| Contract version 3 | `mask_conversions` record, conversion on Z > 1 refused, one entry per mask use; consumers accept exactly `{3}`, refusing any other version with `RESOLVER_VERSION_UNSUPPORTED`. The version implemented today. *Amended 21 Dec 2026, owner answer R1: the exact set is superseded (minimum within the same major, [ADR 0005 BM10](0005-binary-masks.md#resolver-version-check-bm10)); version 5 is the one released* | [version 3](#resolver-contract-version-3-the-conversion-record-adr-0005); [ADR 0005 BM10](0005-binary-masks.md#resolver-version-check-bm10) | in force |
| Contract version 4 | Its rules (the FOV subset) ship in version 5; the v0.10.0 wave shipped version 3. | [version 4](#resolver-contract-version-4-the-recorded-fov-subset-17-november-2026); [ADR 0010 VZ37](0010-experiment-v1-volumes.md#owner-answers-of-2-december-2026-on-the-draft-implementation-vz30-vz35-recorded-accepted) | never released (VZ37 supersedes owner decision 2 of 1 December 2026) |
| Contract version 5 | AR12's FOV subset plus `z_indices`, rule (b) of `A_VOLUME_NOT_SUPPORTED`, `A_Z_INDEX_NOT_IN_IMAGE`; `scope_digest` covers `z_indices`; consumers move from `{3}` to exactly `{5}` in one wave. *Amended 21 Dec 2026, owner answer R1: consumers accept 5 (5.0) and any later version of major 5 at or above their minimum.* | [version 5](#resolver-contract-version-5-volumes-adr-0010); [ADR 0010 versioning](0010-experiment-v1-volumes.md#versioning-and-compatibility), [VZ37](0010-experiment-v1-volumes.md#owner-answers-of-2-december-2026-on-the-draft-implementation-vz30-vz35-recorded-accepted) | not implemented (accepted 3 December 2026; preprocessing#617 is a draft, not merged). *Amended 21 Dec 2026 (stale status line): implemented on preprocessing `main`, released from v0.11.0; #617 superseded* |
| Consequences | Stand, except the 3-D bullet: ADR 0010 adds the `z_indices` field and the `A_Z_INDEX_NOT_IN_IMAGE` code. | [consequences](#consequences); [ADR 0010](0010-experiment-v1-volumes.md) | superseded in part by ADR 0010 (the 3-D bullet) |
| Owner answers 1-3 | Resolver-contract codes live in this ADR, not experiment-v1 §8; mask roles `objects` and `region`; `device` in the request, spelling checked by the resolver. | [owner answers](#owner-answers-10-november-2026) | in force |

## Context

Four entry points read a described experiment for a run today: MorphoFeature (the orchestrator),
the direct runners of MorphoRelate and fiberfeatures, and CellPatcher. Each would have to
implement the Stage 2 rules (channels by canonical ID per FOV, scope classification, the mask
representation against the request, RGB capability, the `A_*` refusals) on its own. The evidence
report of 9-10 November 2026 **measured** the alternatives (ChatGPT batch 37's options A-E):

- the only numerical cross-route discrepancy found is a **policy** difference: a disconnected
  0/1 mask gives 1 object through the fiberfeatures and MorphoRelate direct runs and 2 objects
  through MorphoFeature with the same provider (MorphoFeature #200);
- with instance masks the routes agree to the last digit on single planes and on a T=2
  time-lapse, but differ in **shape**: fiberfeatures direct gives 137 columns against the
  provider's 9, with statistics and Optuna; MorphoRelate direct gives a whole-FOV table and
  measures one time point per run; fiberfeatures direct picks CUDA automatically while the
  provider defaults to CPU;
- the direct Z-volume code of fiberfeatures is unreachable (preprocessing refuses Z-stacks), so
  both routes are 2-D today;
- making MorphoFeature a dependency of every brick (options B/C) costs 2.0 MB and no new
  third-party package, so bytes cannot decide; it costs a fourth git-URL pin per brick on the
  repository that is Stage 2's critical path, and removes the direct runners' outputs;
- a ~150-line `resolve_request` sketch in preprocessing handled `v08` and `v13` with no brick,
  CellPatcher or provider import;
- fiberfeatures' default scoring unit (`sample_id` = file stem) merges technical repeats that
  share a stem and scores N = 3 per condition from one biological repeat (fiberfeatures #195).

A provisional decision of 9 November 2026 ("one adapter via MorphoFeature") was withdrawn after
an adversarial self-audit; the owner decided on 10 November 2026 as recorded below.

## Decisions (owner, 10 November 2026; all accepted)

| # | Accepted decision | Rejected alternative | Spec | Fixtures / scenarios |
|---|---|---|---|---|
| AR1 | **One resolver.** `RunInputs.resolve_request(...)` in morphobricks-preprocessing is the only interpreter of an experiment description for a run, on every route. It resolves channels by canonical ID **per FOV**, classifies scope availability and coverage (full / partial / unavailable per biological repeat), checks the declared image type against the consumer's RGB capability and the declared mask representation against the requested use, and returns an **immutable per-FOV selection plus refusals and provenance**. It imports no brick, CellPatcher or provider module, runs no kernel, reads no pixel, writes nothing and never guesses | (A) one adapter per consumer (four copies of the rules, no cross-route guarantee); (B/C) one adapter inside MorphoFeature with every brick depending on it (a fourth pin per brick on the critical path, the direct runners' extra outputs lost, a release cycle between the provider API and the bricks' `[run]` pins); (D) a new shared run library (one more package and release cycle, a three-way pin lockstep) | roadmap §6, S2.0-S2.3; conformance §4 | `v01`, `v08`, `v09`, `v13`, `v28` through `RunInputs` (conformance §4 "Resolver") |
| AR2 | **Both routes kept.** Direct runs (`fiberfeatures`, `morphorelate run`, CellPatcher) **and** the MorphoFeature route stay. No brick depends on MorphoFeature. MorphoFeature orchestrates multi-brick runs, shared fits, caching, exports and keeps the provider capability checks | Retiring the direct runners (removes 128 fiberfeatures columns, its statistics and Optuna layer and notebooks, MorphoRelate's whole-FOV table and project workflow); thin direct wrappers around MorphoFeature (same loss, plus the pin coupling) | roadmap §6 | conformance §4 "Cross-route" |
| AR3 | **3-D stays open, enabled later.** A selection is **one plane or one Z-volume**. A consumer capability flag `volume_support` **refuses** a volume request by default (`A_VOLUME_NOT_SUPPORTED`, a resolver-contract code). 3-D is for the fiberfeatures direct route only and is enabled later under its own ADR; nothing enables it now. MorphoFeature stays 2-D. A one-slice volume reads exactly what the plane selection reads | A plane-only selection type (would need a breaking change of the resolver contract for 3-D); enabling volumes now (preprocessing refuses Z-stacks, `z_stack_not_supported`; whether the fiberfeatures direct route uses fitted normalization is unknown) | roadmap §9; conformance §4 "Volume" | a plane and a volume request on `v01` (refused by default; accepted with the flag and equal to the plane selection) |
| AR4 | **Mandatory cross-route conformance** for every brick with two routes (fiberfeatures, MorphoRelate), on the **shared 2-D capabilities**. The comparison is defined exactly in conformance §4 ("Cross-route"): the same object set, FOV, plane and time point; the shared columns, values, units, missingness and refusals identical; an explicit list of direct-only capabilities that the test does **not** compare (fiberfeatures: the 137-column table against the provider's 9, its statistics and Optuna; MorphoRelate: the whole-FOV table, and its direct run measuring one time point per run). The **device** is explicit and recorded on both routes; the test fixes the device or states a tolerance | A "same outputs" claim without a definition (direct and provider shapes differ, so it is false as stated); comparing only numbers (misses the refusals and the missingness) | conformance §4 "Cross-route" | the 0/1 two-blob mask, an instance mask with labels 1 and 7, a T=2 time-lapse (the evidence report's fixtures, to be checked into each brick) |
| AR5 | **One mask rule.** A `binary` mask used as an object set is refused (`A_MASK_NOT_INSTANCES`) unless the request records the explicit P27 `binary_mask_policy` (ADR 0001 AQ9, experiment-v1 §4.5c). The resolver **returns the policy decision** (it cannot import CellPatcher, which depends on preprocessing) and **each route applies it with CellPatcher's labeller**, the one shared labeller: two call sites (MorphoFeature; the direct runners), each with a test, and the cross-route conformance test proves equal objects. MorphoFeature's automatic #180 relabelling is removed (AR10, AR11). Fixes MorphoFeature #200. *Amended by [ADR 0005](0005-binary-masks.md) (BM1, BM2, BM6): the one labeller is preprocessing's `RunInputs.read_objects`, called at the read, not each route calling CellPatcher's labeller; its connectivity is 8 and is not a parameter anywhere; the resolver records `{mask_id, conversion, connectivity, labeller}` and every brick copies it as is* | Preprocessing's mask step labelling once on disk (a larger change to the mask step, and a labelled copy of every mask); each route keeping its own labeller (the 1-vs-2-objects discrepancy stays) | conformance §4 "Mask rule"; experiment-v1 §4.5c unchanged | `v08` (P27 a/b/c) through the resolver, plus the two-blob 0/1 mask on both routes |
| AR6 | **One statistics rule.** Inferential outputs name the **biological unit** (the canonical repeat, `repeat_group`); FOV-level and position-level scores are labelled **exploratory**. Fixes fiberfeatures #195: its default scoring unit changes (with a release note; the Optuna results of existing studies change) | Keeping `sample_id` (position stem) as the default unit (merges technical repeats that share a stem, scores N = FOVs); relying on MorphoFeature's route to avoid the statistics (the direct route keeps them) | conformance §4 "Statistics rule"; roadmap §6 | the two-wells-of-one-repeat fixture of the evidence report (§3.5) |
| AR7 | **Ownership split.** The resolver **classifies** (what exists: present / absent per image, full / partial / unavailable per repeat). MorphoFeature **decides** provider capability (`rgb_support`, devices, the provider API) and **records** the scope and the device in the run manifest. The bricks own their kernels and their direct-run tables | The resolver deciding capability (it would import provider manifests); MorphoFeature re-classifying scope (a second copy of the rules) | roadmap §6 | conformance §4 "Resolver", "Scope record" |
| AR8 | **Versioned resolver contract.** The resolver has a small contract with a **version number** (`RESOLVER_VERSION`, 1 at first) and its own conformance suite driven by the Spec fixtures through `RunInputs`. Preprocessing **v0.5.1** = `Fov.image_type`, the partial-mask test helper, the lab-tool links input (`--lab-links` JSON, as decided) and the resolver, plus the AR10 removals (the first change of v0.5.1), **only** | Shipping the resolver in v0.5.0 (the release candidate is under review; preprocessing is the release bottleneck); an unversioned method (a consumer could not state which rules it was tested against) | conformance §4 "Resolver" | the resolver suite (`test_spec_resolve_request.py` in preprocessing) |
| AR9 | **Explicit device, recorded.** The user, or the notebook's default, chooses `cpu` or `cuda`; `cuda` without a GPU is **refused**, never switched silently (*amended 15 December 2026: a `cuda` that comes from a declared default, not from the user, [below](#a-default-device-cuda-owner-decision-of-15-december-2026)*); the device is recorded in the provenance on both routes (the resolver carries it in the request it records; the consumer refuses). fiberfeatures replaces its automatic CUDA selection in an early PR | An implicit device per route (fiberfeatures direct auto-selects CUDA, the provider defaults to CPU: no conformance test can cover a GPU machine, and "no implicit CPU/GPU fallback" is a MorphoFeature rule) | conformance §4 "Device" | the cross-route test fixes the device, or states a tolerance for a CPU-vs-GPU comparison |
| AR10 | **No backward compatibility before the first pipeline release: obsolete compatibility code is removed wherever that simplifies, and old versions are refused, not converted** (owner policy, 10 November 2026, broadened the same day: nobody uses the current code and the first pipeline is still being built, so go clean). The first concrete item: a published experiment description (`morphobricks.toml`) is **required** for every run, on every route. **Dropped, closed list of the concrete items:** (1) undescribed runs; (2) the legacy `experiment_design.csv` route as an input to grouping (the derived CSV stays an output, written by preprocessing); (3) IDs derived from folder or file names (`position_id` excepted: it stays the image file stem, AR11 (2)); (4) MorphoFeature's BY_NAME grouping and its interim 0/1 mask labelling (#180); (5) CellPatcher's empty-ID path for undescribed runs (D47 stays only as the `instances` rule: an `instances` mask holding 0 and 1 is one object); (6) the v0.4.0 parity framing: the legacy-parity gate rows and the tests that only compare with v0.4.0 (parity tests that check science stay as science goldens, AR11 (8)); (7) version migrations: an old version is refused, never converted; (8) MorphoFeature's `WAVE_1` strict expected-failure markers; (9) *(amendment of 10 November 2026, owner decision)* the one-way migration of a legacy `experiment_design.csv` found in an output folder into a draft description (experiment-v1 §7; it supersedes ADR 0001 AQ12 and FR2): a description is made only from discovery and the user's answers, and the derived `experiment_design.csv` stays an output that nothing reads back. **General rule beyond the list:** before the first pipeline release there is no backward compatibility: any code kept only for compatibility (old manifest/draft/histogram version readers and migrations, deprecated aliases or parameters, shims, fallback readers, legacy notebook paths, old CLI flags) is removed wherever that simplifies the code. Each removal is its own reviewed PR that keeps the science tests (one obsolete-code sweep PR per repository after the v0.5.0 tag, driven by an inventory; what a sweep removes is decided from its inventory, not by this ADR). **Unchanged:** no guessing, no silent fallback, explicit refusals. **Every consumer refuses a run without a published description** (`A_DESCRIPTION_REQUIRED`, a resolver-contract code like `A_VOLUME_NOT_SUPPORTED`, confirmed by the owner in AR11), naming the fix: run the notebook or `describe`. **Timing:** the removal starts right **after** the owner tags preprocessing v0.5.0, as the first change of v0.5.1 together with the resolver; v0.5.0 ships as reviewed. *Amended 1 December 2026 (owner decision 4, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858); [ADR 0011](0011-brick-settings.md)): readers for old data stay, so existing runs remain readable; old setting names and aliases are removed before 1.0. Existing readers for old data are kept; their removal (item (7), the general rule's old version readers) is superseded. Plane histogram schema 5 is the explicit exception ([ADR 0008](0008-plane-histograms-v6.md) PQ7, owner decision 6)* | Keeping the undescribed path or other compatibility code beside the resolver (two interpretations of a run, a parity burden on code nobody uses); converting old versions (a migration guesses what the old data meant) | roadmap §5 Stage 2, Gate G2, §6; conformance §4 | none removed: no fixture exists only for an undescribed run (`v13`, `v33`, `v34` are described); for (9) no fixture or golden is removed (`v13` and its golden test the derived output) and P30 is amended to the derived output only |
| AR11 | **Owner rulings of 10 November 2026 on the AR10 removal (normative, closed list).** (1) **`A_DESCRIPTION_REQUIRED` is the confirmed code** for a run without a published description: a resolver-contract code defined by this ADR (like `A_VOLUME_NOT_SUPPORTED`), not an experiment-v1 §8 code. (2) **`position_id` stays the image file stem**; no Spec change (the FOV key of experiment-v1 §3.4 already combines it with the condition, biological-repeat and technical-repeat labels). (3) **CellPatcher and MorphoFeature read `repeat_group` from the published description through the resolver**, not from the derived `experiment_design.csv`; the derived CSV stays an output only and neither of them reads it back (AR10 (2)). (4) **MorphoFeature's automatic 0/1 connected-component labelling is removed** (not switched off). Only the explicit P27 `binary_mask_policy` labels a `binary` mask, applied by the one shared labeller (AR5; MorphoFeature #200). (5) **Provider API v2 is removed.** MorphoFeature supports provider API v3 only and the providers' `patches`, `calibration` and `context` arguments are required. (6) **The old `repeat` column alias is removed everywhere**, MorphoCoverage included (in its own reviewed PR). (7) **After the preprocessing clean-up (PP-C), preprocessing reads only the current run-manifest version**; an older one is refused. *Amended 1 December 2026 (owner decision 10, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301871279)): owner decision 4 applies to run manifests too, so older run-manifest versions (5 and later, bounded 13 December 2026, [#125](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/125)) stay readable ([ADR 0007](0007-run-folder-entry.md) `RUN_FOLDER_VERSION` amended); runs with version 5 histogram tables still need their histograms recomputed (owner decision 6, [ADR 0008](0008-plane-histograms-v6.md) PQ7).* (8) **Parity tests are kept as science goldens without the version framing**; tests of only an old version or of a removed feature are deleted. **Not in this list:** the owner's other answers of the same day rule on single repositories' sweeps (for example `.template_sync`, CellPatcher's config version, MorphoRelate's D83 guard, normalization's old-version messages); they are not Spec rules and this ADR does not record them | Leaving the code name open (a consumer could not test for it); a position identified by its stem alone (merges technical repeats that share a stem, fiberfeatures #195); consumers reading the derived CSV back (a second source of `repeat_group` beside the description); keeping the 0/1 labelling "off" (code and tests nobody can use, a second labeller); keeping provider API v2 or the `repeat` alias beside the current form (two shapes to test, no current caller); readers of older manifest versions (a migration guesses what the old data meant) *superseded by owner decision 10 of 1 December 2026*; keeping the v0.4.0 framing on parity tests, or deleting their science checks with it | roadmap §5 Stage 2, S2.1, §6; conformance §4 "Description required", "Mask rule"; experiment-v1 unchanged | none new: the rulings are tested by the consumers' own suites (a run without `morphobricks.toml`; no provider API v2 path; no `repeat` alias; an older manifest refused); `v08` and the two-blob mask cover (4) |
| AR12 | **The chosen FOV subset is an explicit, recorded request field** (owner decision of 17 November 2026, G4 scenario A04, MorphoFeature G4 suite question Q3). The resolver `Request` gains `fov_subset`: None (every image of the run, as before, **recorded** as `"all"`) or a non-empty tuple of FOV keys (`condition`, `biological_repeat`, `technical_repeat`, `position_id`, experiment-v1 §3.4), never positions, paths or a rule. Every classification runs over the chosen images only, so a subset that leaves out exactly the images lacking a requested channel makes the scope complete (experiment-v1 §8 "selects and records an eligible subset"); the resolver never builds or proposes that subset. A key the run does not have is `A_FOV_NOT_IN_RUN` (a resolver-contract code), before anything is read; an empty, repeated or ill-shaped subset is a malformed request (`ValueError`). The resolver returns the `fov_scope` record (included and excluded keys, per-repeat counts, `scope_digest`); every consumer copies it as is into its run record, and `scope_digest` is part of every output and cache identity. Resolver contract **version 4** ([below](#resolver-contract-version-4-the-recorded-fov-subset-17-november-2026)). *Confirmed 1 December 2026 (owner decision 1, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858)): `scope_digest` is part of the fit cache key; [ADR 0012](0012-run-level-fits-and-patch-sets.md)'s "memo key ... unchanged" is amended, and existing cache entries become misses.* *Amended 1 December 2026 (owner decision 13, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7302883526); [ADR 0005](0005-binary-masks.md) BM10): run records written under resolver contract 3 stay readable but are not reused; any new computation or cache reuse needs a contract-4 request, so nothing is reused across contract versions* | Inferring the subset from channel presence (a flag such as "only images with the channel": the resolver would choose the images, and a later run with one more image would silently differ); naming FOVs by index or path (indices move when the run grows; a path is not the identity of §3.4); leaving an absent subset unrecorded (a reviewer cannot tell "all" from "not recorded"); the same contract version (a consumer pinned to `{3}` would accept a resolver whose scope record it does not write) | experiment-v1 §8 (`A_SCOPE_INCOMPLETE`); roadmap §4.3, S2.0; conformance §4 "FOV subset" | `v05`, `v17` (conformance §4 "FOV subset"); golden record and message in `tools/test_fov_scope_spec.py` |

### The resolver contract, version 1 (normative for the consumers)

Inputs (a `Request`): canonical channel IDs; masks by **mask ID** with a role (`objects` or
`region`) and, for a `binary` mask used as objects, the explicit `binary_mask_policy`
(`connected_components`); the planes (`plane` or `volume`); the consumer's `Capabilities`
(`rgb_support`, `volume_support`; both false by default); the explicit `device` (`cpu` or
`cuda`).

Output (a `ResolvedRequest`, immutable and picklable):

- one `FovSelection` per position when nothing refuses: the unchanged FOV key; `repeat_group`,
  `condition_id`, `technical_repeat_id`; the unit's declared `image_type`; the C index of
  **every requested channel in that image**; each mask as the consumer reads it (`mask_id`,
  `source_type`, `representation`, `role`, `check_status`, `conversion` = the recorded policy or
  none); the planes to read (one `(t, z)` per plane selection, or every Z of one `t` for a
  volume);
- the refusals, **all** that apply, each with its code, subject, message and files:
  `A_SCOPE_INCOMPLETE` ("present in k of n acquisitions", k may be 0, one rule for channels and
  masks; an undeclared mask ID is 0 of n), `A_MASK_UNCHECKED` ("k of n files"),
  `A_MASK_NOT_INSTANCES`, `A_RGB_NOT_SUPPORTED`, `A_VOLUME_NOT_SUPPORTED`; a run without a
  published description has no selection at all and one refusal, `A_DESCRIPTION_REQUIRED`;
- a refused request has **no selections**: no subset is taken for the user (experiment-v1 §8);
- the coverage of every biological repeat per channel and mask (full / partial / unavailable),
  given whether or not the request is refused, for the orchestrator's scope record;
- the provenance: the resolver version, the description's SHA-256 and section digests as the run
  manifest recorded them, and the request (its device included).

Rules: the resolver reads the run manifest, the published description (checked against the
run's SHA-256) and the mask step's status file only; it never reads a pixel, labels, converts,
chooses a device or imports a brick, CellPatcher or provider module (a test scans its modules).
A malformed request (an ID twice; an unknown role, policy, plane kind or device; a policy on a
mask that is not `binary` or in a `region` role) is a programming error (`ValueError`), not a
refusal. *For mask IDs, "an ID twice" is superseded by contract version 3
([below](#resolver-contract-version-3-the-conversion-record-adr-0005)): a mask ID may repeat, and only
its `objects` requests with two different conversions are malformed; a channel ID twice stays
malformed.* A run without a published description is refused by the resolver with `A_DESCRIPTION_REQUIRED`,
naming the fix (run the notebook or `describe`); there is no header-name path (AR10).

Codes: `A_VOLUME_NOT_SUPPORTED` and `A_DESCRIPTION_REQUIRED` are defined by this contract, not by
experiment-v1 §8, whose `A_*` list is unchanged (owner answer 1 below; AR11 (1)). Every other
code is ADR 0001's.

### Resolver contract version 2: parent-label masks (11 November 2026)

ADR 0001 PL1 (owner decisions of 11 November 2026) adds `parent_labels` to the description's
`representation` (experiment-v1 §4.5b). The contract gains one input and one output value, so it
is version 2 (`RESOLVER_VERSION = 2`, AR8); everything else above stands, and no code is added.

- **Input.** `Capabilities` gains `parent_labels_support` (false by default), beside
  `rgb_support` and `volume_support`. MorphoFeature reads it from a provider manifest's
  `parent_labels_support` key; a direct runner passes its own declaration (AR7).
- **Region.** A `parent_labels` mask in the role `region` is selected with
  `representation = "parent_labels"` and `conversion` none when the consumer declares
  `parent_labels_support`, and with `conversion = "parent_labels_as_area"` when it does not: that
  consumer reads every non-zero pixel as inside and 0 as outside, records the marker in its run
  provenance or output and shows it to the user. The resolver never splits or relabels the mask
  and reads no pixel of it.
- **Objects.** In the role `objects` it is `A_MASK_NOT_INSTANCES`, with or without the
  capability. A `binary_mask_policy` on it is a malformed request (`ValueError`), as for any mask
  that is not `binary`.

### Resolver contract version 3: the conversion record (ADR 0005)

[ADR 0005](0005-binary-masks.md) (accepted, 15 November 2026) adds one output, one refusal and one
request rule, so the contract is version 3 (`RESOLVER_VERSION = 3`); everything above stands, and no
`A_*` code is added.

- **Output.** `Provenance.mask_conversions`: one record `{mask_id, conversion, connectivity,
  labeller}` per mask of the request whose selection has a `conversion`, in request order
  (`connected_components`: `connectivity` 8, `labeller` `morphobricks_preprocessing.RunInputs.read_objects`;
  `parent_labels_as_area`: both null). Every consumer copies the list as is into its run record under
  `mask_conversions`.
- **Refusal.** A `binary_mask_policy` on a position whose images have more than one Z plane is
  `A_VOLUME_NOT_SUPPORTED`, for a `plane` or a `volume` request, with or without `volume_support`.
- **Request.** A mask request is identified by `(mask_id, role)`, and a mask ID may appear in any
  number of `MaskRequest`s: a consumer sends **one entry per use** (each object set, each region or
  fraction use) without merging them, so that the resolver, not the consumer, validates them together.
  Entries of one `(mask_id, role)` with the same conversion collapse into one `MaskSelection`; one mask
  ID can therefore be `objects` (converted or not) and `region` in the same request, with one
  `MaskSelection` per role. The version-1 "a mask ID is requested twice" `ValueError` is replaced by
  one: the same mask ID as `objects` with two different conversions (a policy and none count as two).
  Coverage and the mask refusals are computed once per mask ID. A mask ID has at most one conversion
  record ([ADR 0005, uses of one mask](0005-binary-masks.md#uses-of-one-mask-in-one-run-bm2-bm5)).
- **Application.** The resolver still reads no pixel and labels nothing; `RunInputs.read_objects`
  (a reading module, not a resolver module) applies the recorded conversion, replacing AR5's "each
  route applies it with CellPatcher's labeller".
- **Consumers check the version.** Each consumer accepts exactly the versions it lists
  (`SUPPORTED_RESOLVER_VERSIONS = {3}` in this wave; `{4}` from contract version 4, AR12), checked on `Provenance.resolver_version` before
  any pixel read, output or cache reuse, and refuses any other with `RESOLVER_VERSION_UNSUPPORTED`,
  built by normalization's one constructor `contracts.refuse_resolver_version`
  ([ADR 0005](0005-binary-masks.md#resolver-version-check-bm10)); never `>= 3`.

### Resolver contract version 4: the recorded FOV subset (17 November 2026)

*Never released ([ADR 0010](0010-experiment-v1-volumes.md) VZ37): these rules ship as part of resolver contract version 5.*

AR12 (owner decision of 17 November 2026, G4 scenario A04: a unit lacks an optional channel and
the user processes only the images that have it). experiment-v1 §8 has said since 6 November 2026
that `A_SCOPE_INCOMPLETE` is refused "unless the user selects and records an eligible subset", but
no contract carried the selection and no brick recorded it. The contract gains one request field,
one output record, one refusal and one identity rule, so it is version 4 (`RESOLVER_VERSION = 4`);
everything above stands. The reference rules are `tools/fov_scope_spec.py`, with golden cases in
`tools/test_fov_scope_spec.py`.

**Input.** `Request.fov_subset: tuple[FovKey, ...] | None = None`, where a `FovKey` is the
unchanged FOV key of experiment-v1 §3.4, `(condition, biological_repeat, technical_repeat,
position_id)`, four `str` holding the source labels and the file stem exactly as
`RunInputs.fovs()` gives them in `Fov.key` (and `FovSelection.key`).

- **None means every image of the run**, as in versions 1 to 3. It is not an unstated default: the
  resolver records it as `fov_subset = "all"` with the full list of keys (below).
- **A tuple names the images to use, and only those.** The keys are compared exactly: no case
  folding, trimming, NFC normalization, prefix or glob, and never the canonical IDs
  (`condition_id`, `repeat_group`) in place of the source labels. Order in the request does not
  matter; the record is sorted.
- **The subset is never inferred.** The resolver never builds, proposes, completes or shrinks a
  subset: not from channel or mask presence, not from a refusal's `files`, not from an image
  count. A consumer may show the user the images a refusal names, but the keys it sends are the
  user's explicit list (a notebook selection or a run-file entry), and no consumer offers an
  option that computes the list from presence (such as "only the images with PAXILLIN"). The
  normalization brick's `partial_channels = "planes_with_channel"` opt-in is a pooling rule for a
  fit, not a subset of images, and is unchanged.
- **Malformed** (a `ValueError` from `check_request`, before anything is classified, like a channel
  ID named twice): a value that is not None or a tuple; an entry that is not a tuple of exactly
  four `str` (an integer position, a path string, a list, a key of three parts); an **empty
  tuple**, with exactly the message `fov_subset is empty; name at least one FOV by its key, or leave
  it unset (None) to use every image of the run`; a key named twice.
- The subset is a request field, never a description field: `fovs` stays `E_FORBIDDEN_FIELD` in
  `morphobricks.toml` (experiment-v1 §4.7, `i20`).

**Refusal: a FOV the run does not have.** When one or more keys of `fov_subset` are not keys of
`RunInputs.fovs()`, the result has **no selection, this one refusal and no other**, empty coverage
and `Provenance.fov_scope = None`: the scope the other refusals would describe is not the one the
user named, so they are not computed (the same reason a run without a description has only
`A_DESCRIPTION_REQUIRED`). The code is `A_FOV_NOT_IN_RUN`, a resolver-contract code like
`A_VOLUME_NOT_SUPPORTED`, not an experiment-v1 §8 code. One constructor,
`morphobricks_preprocessing.run_inputs_request.subset_refusal(unknown, run_images) -> Refusal | None`,
with the error class `FovNotInRunError(RunInputsError)`, builds it as
`Refusal("A_FOV_NOT_IN_RUN", "fov_subset", message, ())` with exactly this message (the unknown
keys sorted, each as its Python `repr`, at most ten listed):

```text
The requested FOV subset names {k} FOV(s) that this run does not have:
  - ('ctrl', 'rep1', 'single', 'img0')
  ... and {m} more
Nothing was selected or read. Name each FOV by its key (condition, biological_repeat, technical_repeat, position_id) exactly as RunInputs.fovs() lists it, or leave fov_subset unset to use all {n} images of the run (A_FOV_NOT_IN_RUN).
```

(the `... and {m} more` line only when more than ten are unknown; `{n}` is the run's image count).
Like every resolver refusal it reaches the consumer before any pixel read, output or cache lookup,
and is propagated unchanged ([ADR 0005, construction and propagation](0005-binary-masks.md#construction-and-propagation)).
`FovNotInRunError` carries the code `A_FOV_NOT_IN_RUN` and its `str()` is that message; no second
message is built for it. A consumer validates the subset **once per analysis, before resolving any
provider's request**, and passes this refusal on verbatim: the same code and the same text, not
prefixed with a provider's name, not joined with other refusals and not followed by hints (at
MorphoFeature `main` `d277314`, `channel_selection._refusal` prefixes and joins every provider's
refusals: it must not handle this one).

**Classification over the subset.** When every key is known, the resolver resolves the request
exactly as it would on a run that had only the chosen images: `A_SCOPE_INCOMPLETE` counts the
chosen images ("present in k of n images", `n` = the subset's size), `A_MASK_UNCHECKED` the chosen
images' mask files, `A_RGB_NOT_SUPPORTED` and `A_VOLUME_NOT_SUPPORTED` the chosen positions; the
selections are one per chosen position, in `RunInputs.fovs()` order; the refusals are all that
apply, as before. Images outside the subset are neither classified nor decoded. The folder is
still validated whole: `RunInputs.open` checks the recorded fingerprint (and content hash, when the
run recorded one) of every image and mask of the run, chosen or not, so a changed, missing or added
excluded image still refuses the run (its stale-folder refusal) before any resolution; the subset
narrows what is classified and read, never what is validated.

- **A04 answered: a subset that leaves out every image lacking a requested channel (or mask) makes
  the scope complete, and the request is accepted.** That is what experiment-v1 §8 calls selecting
  and recording an eligible subset. A subset that still holds an image without it is
  `A_SCOPE_INCOMPLETE` over the subset, naming those images; no further subset is taken.
- **Coverage describes the scope.** `ResolvedRequest.coverage` classifies each biological repeat
  that has at least one chosen image, over its chosen images (full, partial or unavailable, as
  before). A repeat with no chosen image has no coverage row (it is not "full" over zero images);
  it is in `fov_scope.repeats` with `selected = 0`.
- **Biological N follows the record, per comparison.** The subset may leave out whole repeats or
  part of one; that is the user's recorded choice, never the resolver's. The record gives
  `selected_biological_repeats`, the number of repeats with a chosen image: it is **not** the
  inferential N of a comparison. For a comparison (a condition against its reference, a paired
  test) N is the number of biological repeats in which every compared condition has a chosen
  image, the reference's included; it is computed per comparison by the analysis that makes it
  (MorphoCoverage counts the repeats the conditions share) and is never read from
  `selected_biological_repeats`. Technical repeats are never re-weighted, and a repeat with
  `0 < selected < run_images` is reported with both counts by every consumer that reports N
  (MorphoCoverage included). experiment-v1 §8's "never drop FOVs ... or change biological N" binds
  the bricks: none of them drops an image the request chose or changes N beyond what the record
  shows.
- `A_SCOPE_INCOMPLETE`'s fix sentence names the field. Without a subset: `No subset is taken: name
  the images to use in the request's fov_subset (by FOV key), or complete the data
  (A_SCOPE_INCOMPLETE).`; with one, the count reads `present in k of n images of the requested FOV
  subset` and the sentence `No further subset is taken: change fov_subset, or complete the data
  (A_SCOPE_INCOMPLETE).` The code, the counts, `subject` and `files` are otherwise unchanged.

**Output: `Provenance.fov_scope`.** Given for every request whose keys are all known, accepted or
refused (None only with `A_FOV_NOT_IN_RUN`). Its `as_record()` has exactly these keys, in this
order, all always present:

| Key | Type | Value |
| --- | --- | --- |
| `fov_subset` | text | `all` (the request had none) or `explicit` |
| `selected` | integer | the number of chosen images |
| `run_images` | integer | the number of images of the run (`len(RunInputs.fovs())`) |
| `repeats` | list | one object `{repeat_group, selected, run_images}` per biological repeat **of the run**, sorted by `repeat_group`; a repeat the subset leaves out has `selected = 0` |
| `selected_biological_repeats` | integer | the number of biological repeats with `selected > 0`; not the inferential N of a comparison (below) |
| `fovs` | list | every chosen key as a list of four strings, sorted (code point order of the tuple); for `all`, every key of the run |
| `excluded` | list | every key of the run not chosen, sorted the same way; empty for `all` |
| `scope_digest` | text | lowercase hex SHA-256 of the canonical JSON ([ADR 0004 EW11](0004-execution-windows.md#canonical-json-hashes-and-parameter-cells)) of `{"fov_subset": <mode>, "fovs": <the sorted list>}` |

```json
{"fov_subset": "explicit", "selected": 4, "run_images": 8, "repeats": [{"repeat_group": "R001", "selected": 4, "run_images": 4}, {"repeat_group": "R002", "selected": 0, "run_images": 4}], "selected_biological_repeats": 1, "fovs": [["CTRL", "rep1", "single", "img0"], ["CTRL", "rep1", "single", "img1"], ["DrugA", "rep1", "single", "img0"], ["DrugA", "rep1", "single", "img1"]], "excluded": [["CTRL", "rep2", "single", "img0"], ["CTRL", "rep2", "single", "img1"], ["DrugA", "rep2", "single", "img0"], ["DrugA", "rep2", "single", "img1"]], "scope_digest": "df6472408c96f35ba7fc4ebe0aff8925a5901716099470376a5cc3100635c69d"}
```

The record lists keys, not paths; a key names exactly one image of a run, and `FovSelection` keeps
both. `Provenance.request` still carries the request as given, `fov_subset` included.

**The run record.** Every consumer that calls `resolve_request` (CellPatcher, MorphoRelate,
fiberfeatures, MorphoFeature) writes `fov_scope` in its run record, beside `mask_conversions` and
under that key (MorphoFeature's run manifest, the `run_config.json` of MorphoRelate and
CellPatcher, fiberfeatures' run record): the resolver's record, with no key added, renamed, dropped
or converted, for `all` as for `explicit`. A rerun is the same scope exactly when it sends the same
`fov_subset`; a reviewer reads the included and excluded images from the record without opening
the request.

**One scope per analysis.** An analysis has one `fov_subset`. A consumer that calls
`resolve_request` more than once for one analysis (MorphoFeature: once per provider's channels, for
the patch catalogue and for the masks) passes the same `fov_subset`, unchanged, to every call, and
checks that every returned `fov_scope.scope_digest` is equal before any pixel read, output or cache
lookup. A difference is a consumer defect, refused there (never a user choice): the analysis stops,
naming both digests, and nothing is read or written. The run record holds the one `fov_scope`.

**Identity.** `scope_digest` is part of the identity of every output and cache entry built from a
resolved request:

- a cache entry (MorphoFeature's `TrialRunner` included) is reused only when its recorded
  `scope_digest` equals the request's, besides the existing conditions (the resolver version in the
  supported set, ADR 0005 BM10); otherwise it is not read;
- resuming or appending into an existing output whose run record holds another `scope_digest` is
  refused before any read, by the consumer's existing identity refusal, its message naming both
  digests and both `fov_subset` modes;
- a product pooled over images (a fitted normalization, a scaling fitted over a repeat or the run)
  is fitted over the chosen images only and keyed with the `scope_digest`.

`all` and an explicit list of every key of the run select the same images today but are different
identities (different digests): the first follows the run when images are added, the second does not.

**Versions.** `RESOLVER_VERSION = 4`; every consumer's `SUPPORTED_RESOLVER_VERSIONS` becomes
`frozenset({4})` in the same wave, checked as ADR 0005 BM10 states (never `>= 4`); a resolver of *(exact set superseded on 21 Dec 2026, owner answer R1; version 4 was never released)*
version 3 is `RESOLVER_VERSION_UNSUPPORTED`. **Why a version for an optional field.** AR8 numbers
the contract so that a consumer states which rules it was tested against, and version 2 already
counted an optional input with a default (`parent_labels_support`). Here more than the input
changes: what `A_SCOPE_INCOMPLETE` and `coverage` count, a new record every consumer must write
and a new identity key. Without the bump a consumer still pinned to `{3}` would accept a version-4
resolver and write a run record without `fov_scope`, so a reviewer could not tell "all images"
from "not recorded", and its cache would ignore the scope. The exact-set check of BM10 makes each
consumer adopt the record deliberately, and AR10 (no backward compatibility before the first
pipeline release) means the bump costs one constant per consumer and no compatibility path.

**Tests** (conformance §4 "FOV subset"): the preprocessing suite reproduces the golden record,
digests and messages of `tools/test_fov_scope_spec.py`; each consumer shows the record copied as
is, the refusal with zero reads (a spy `RunInputs`, as in ADR 0005), and no cache reuse across two
`scope_digest`s. Besides:

- **On the generated `s07` tree.** The reference run of `tools/test_fov_scope_spec.py` is MorphoFeature's
  G4 tree `s07_missing_optional` reduced to its keys, as MorphoFeature's `adversarial/generate.py`
  writes it at commit `952c4be` (draft PR #240): position IDs `img0` and `img1`, technical repeat
  `single`. That tree was built and read with preprocessing v0.7.0 on 19 November 2026 and gives
  exactly the reference keys and repeat groups. If #240 changes the tree's keys before or after it
  merges, the reference run, its three digests and the example record above change with it in one
  Spec PR. A conformance test builds that tree, reads
  `RunInputs.fovs()` and asserts that the actual keys and repeat groups equal the reference `RUN`,
  so the golden cannot drift from the tree. The consumer's reported N (`selected_biological_repeats`
  and, where it reports one, a comparison's N) is checked separately from the record; the test is
  run once with a deliberately wrong N and must fail.
- **One scope per analysis.** MorphoFeature's run with several providers, a patch catalogue and
  masks shows the same `scope_digest` at every `resolve_request` boundary, and a forced difference
  stops it before any read.
- **Verbatim refusal.** `A_FOV_NOT_IN_RUN` reaches the user with the constructor's exact text, with
  no provider prefix, hint or other refusal.
- **One wave.** Every consumer moves to `{4}` in the same wave (BM10's exact set); a mixed install
  is refused by the version check, never run.
  *Amended 1 December 2026 (owner decision 2, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858)): that wave is the v0.10.0 wave
  ([ADR 0007](0007-run-folder-entry.md) RE13); version 5 comes only after ADR 0010 ([#57](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/57)) is reviewed and accepted.*

**Migration checklist.** Every path that counts, decides or pools over the analysis's images takes
the chosen images only, and the identity of every product pooled over images carries
`scope_digest`. At the commits read, these paths at least (each brick's J2/AR12 PR searches again for
`fovs()` and adds any other it finds):

| Repository (commit) | Path | What changes |
| --- | --- | --- |
| morphobricks-preprocessing (`377e5c3`) | `run_inputs_resolve.py:108-117` (`self.fovs()`, per-channel present/missing) and `122-139` (the full list passed to the mask, RGB and volume checks and to `_selections`) | classification and selections over the subset; `fov_scope` built here |
| CellPatcher (`f078ec3`) | `file_runs.py`: `FileRun.fovs` (L122-124), `layout`/`image_layout`/`mask_layout` (L127-140), `open_file_run` (L243), the normalization statistics preflight (L354-378), `leaves` (L408), `validate_image_and_mask_folders` (L579), the fitted rows | the chosen images only; fitted rows keyed with `scope_digest` |
| CellPatcher (`f078ec3`) | `run_open.py:471-519` (the image-type check over `inputs.fovs()`) | over the chosen images |
| CellPatcher (`f078ec3`) | `normalization.py:147` (the repeat groups of the normalization pooling) | pooled over the chosen images, keyed with `scope_digest` |
| MorphoRelate (`4048925`) | `io/run_source.py:307-322` (`inputs.fovs()`, spacing and layouts) | over the chosen images |
| MorphoRelate (`4048925`) | `project.py:166` (`init`: the configuration's values decided from the run's images) | decided from the chosen images when a subset is given |
| fiberfeatures (`20a749a`) | `run_reading.py:276-285` (rows per FOV, shared sample IDs); `run_request.py:112-121` (`run_channel_ids`) | over the chosen images |
| MorphoFeature (`d277314`) | `run_config.py:412-426` (declared channels, RGB units) and `498-505` (images and FOV inputs); `channel_selection.py:115-125` (common IDs, RGB units, the catalogue) and `183` (the refusal's channel and coverage hints) | over the chosen images; one subset for every resolver call |
| MorphoFeature (`d277314`) | `missing_masks.py:124` (the images checked for a missing mask); `provider_options.py:539` (whether the run has an RGB unit, which decides `stain_preset`) | over the chosen images |
| MorphoFeature (`d277314`) | `fits.py:236-242`, the pooled-fit memo key | gains `scope_digest`, so a fit over another subset is never reused |

Not listed, because they describe the whole run before any subset is chosen or only look up keys
already given, and decide nothing about the analysis: MorphoFeature `notebook_steps.py:152, 187`
(the form's run summary and per-image table, where the user picks the subset) and `fov_ids.py:238`
(finds the given keys across runs); CellPatcher `notebook_session.py:148` (refuses a run with no
image); MorphoRelate `project.py:304` (`init`'s report of the run's image count); fiberfeatures
`run_request.py:172` (recognises a header name given in place of a channel ID, to refuse it).

### Resolver contract version 5: volumes (ADR 0010)

ADR 0010 lets preprocessing describe and hand off Z-stacks (volumes: images whose confirmed `Z` role
has size > 1). The contract gains one request field, one refusal rule, one code and one record
key, so it is version 5 (`RESOLVER_VERSION = 5`); everything above stands.

**Input.** `Request.z_indices: tuple[int, ...] | None = None`: the Z positions the consumer asks
for, applied to every position the request covers (the positions of its `fov_subset`). A tuple is
non-empty and strictly increasing, of integers ≥ 0. With `planes = "volume"`, or empty,
repeated, unsorted, negative or non-integer, the request is malformed (`ValueError`), never a
refusal.

**Selections.** A `plane` request with `z_indices` selects exactly `(t, z)` for every `t` of a
covered position and every listed `z`; on a position with one Z plane, `z_indices` must be
`(0,)`. A `plane` request without `z_indices` selects one plane per `t` of a position with one Z
plane, as before. A `volume` request is unchanged.

**Refusals.** `A_VOLUME_NOT_SUPPORTED` has three rules, reported in this order, each as listed,
after the mask and RGB refusals: (a) a `volume` request without `Capabilities.volume_support`
(one refusal); (b) a `plane` request **without** `z_indices` covering a position with more than
one Z plane, with or without `volume_support` (one refusal per such position, sorted by path): Z
is never expanded into planes implicitly and no plane is chosen for the consumer; (c) a
`binary_mask_policy` on a position with more than one Z plane, for a `plane` request (with or
without `z_indices`) or a `volume` request (ADR 0005 BM5). Then **`A_Z_INDEX_NOT_IN_IMAGE`** (new):
a listed `z` ≥ the Z count of a covered position, one refusal per such position (FOV key, path, Z
count, the indices it lacks), sorted by path; never clipped, wrapped or served for the positions
that have it only. All that apply are reported; a refused request has no selection.

**Record and identity.** `Provenance.fov_scope` gains the key `z_indices` (after `excluded`, before
`scope_digest`): `null` when the request has none, else the list of indices in increasing order.
`scope_digest` is the SHA-256 of the canonical JSON of
`{"fov_subset": <mode>, "fovs": <the sorted list>, "z_indices": <null or the list>}`; the AR12
identity rules (cache reuse, resume and append, pooled products, one scope per analysis) apply to
it unchanged, so `z_indices` is part of every output and cache identity.

**Versions.** `RESOLVER_VERSION = 5`; every consumer's `SUPPORTED_RESOLVER_VERSIONS` becomes
`frozenset({5})` in the same wave, checked as ADR 0005 BM10 states; a resolver of version 4 is
`RESOLVER_VERSION_UNSUPPORTED`. *Amended 21 Dec 2026, owner answer R1: the exact set `{5}` is superseded by "at or above
the consumer's minimum within the same major" ([ADR 0005 BM10](0005-binary-masks.md#resolver-version-check-bm10)).*

### Provider manifests: a `device` parameter that contradicts `devices` (owner decision of 15 December 2026)

Owner decision in chat, 15 December 2026, on
[MorphoFeature #351](https://github.com/CellMigrationLab/MorphoFeature/issues/351), question 1; implemented in
MorphoFeature on 15 December 2026
([#359](https://github.com/CellMigrationLab/MorphoFeature/pull/359), not yet in a release). A provider manifest lists the devices it computes on in `devices`, and may declare a request parameter named
`device` in `parameters`. When the two contradict each other, the provider is **refused when it is discovered**, never
read as one or the other.

| Declaration of `parameters.device` | Verdict |
|---|---|
| a `default` that is not in `devices` (`devices: ["cpu"]` with `default: "cuda"`; a selector such as `"auto"`) | refused |
| an `enum` with at least one value that is not in `devices` (`"auto"` included), even when the `default` is in `devices` | refused |
| every `enum` value and the `default`, where given, in `devices` (an `enum` may leave out a device of `devices`) | accepted |
| more than one device in `devices`, and no `device` parameter or one without `default` (with an `enum` or `required` too) | refused (question 2, below) |
| one device in `devices`, and no `device` parameter or one without `default` | accepted |

- **The error is a manifest error**, the one a `rgb_support` that is not a boolean gives
  ([experiment-v1 §4.4b](../experiment-v1.md), conformance P24 (d)); in MorphoFeature, a `ProviderError`. The Spec has no
  code for manifest errors and this rule adds none. The message names `device`, the values that are not in `devices`,
  and `devices`.
- **Effect:** as for any manifest error. The provider is listed as refused with that message and cannot be used; it is
  not imported, and the other providers are unaffected.
- **A default is required with more than one device** (#351, question 2; owner decision in chat, 15 December 2026;
  MorphoFeature [#361](https://github.com/CellMigrationLab/MorphoFeature/pull/361)): the device of a request that names
  none is the declared default, and is never guessed. The message names `devices`, `device` and `default`.

### A default device `cuda` (owner decision of 15 December 2026)

Owner decision in chat, 15 December 2026: fiberfeatures' default device is the GPU, and on a computer without one the
CPU is used "and say so". It amends AR9 for a device **nobody named**; a device the user names keeps AR9 unchanged.

| The device | A usable GPU | Device used |
|---|---|---|
| named `cpu` | either | `cpu` |
| named `cuda` | yes | `cuda` |
| named `cuda` | no | **refused**, as before: never switched |
| not named, declared default `cuda` | yes | `cuda` |
| not named, declared default `cuda` | no | `cpu`, with a warning before the run starts |
| not named, declared default `cpu` | either | `cpu` |

- **Named** means chosen by the user on any route: Python, a flag, a settings file or the notebook card. A device taken
  from an earlier output's record counts as named. A default that a tool only shows is not named: the notebook card
  offers `default (cuda, or cpu without a usable GPU)` and gives no device while the user leaves it there, and a settings
  file written with the defaults holds the device as a comment, never as a value. A device that stands in a settings
  file is named, whoever wrote it. In a brick whose declared default is `cuda`, a public function whose `device` is left
  out (`None`) names none: the function the user called settles it, warns when the default is replaced, states the
  device used in what it returns or writes, and gives that device by name to everything it calls. Its signature never
  has a device name as its default, since it could not be told from a named one. A provider's `run_fov` is not such a
  function: its caller is MorphoFeature, which settles (below).
- **Usable** means that the brick's own compute library can run on the GPU (for a torch brick,
  `torch.cuda.is_available()`), not that a GPU is installed.
- **A route that cannot compute on the GPU** (MorphoFeature's window units, until its CUDA lane exists) counts as having
  no usable GPU: a device nobody named is `cpu` there, with the warning and the record giving that reason; a named
  `cuda` is refused.
- **Settled once for each provider and route of a run, before anything else reads it.** The device is fixed when
  the run is planned, before any cache key, run identity or fit is made, and does not change during the run. A GPU that fails or runs out of memory later is an
  error, never a move to the CPU.
- **What is keyed and recorded is the device used**, never the default as declared. When the default was replaced, the
  record also holds the declared default and the reason. Outputs of the two devices therefore never share a cache entry
  or an identity, and a run repeated on a computer without a GPU does not reuse or overwrite the GPU output.
  In an entry's record the setting has the device used as its value and the source `spec_default`;
  `execution.device_default` holds `{"declared": "cuda", "reason": "..."}` when the default was replaced. These two facts
  are not identity.
- **Through MorphoFeature**, the same rule applies to a request that names no device. A provider with both devices
  and the declared default `cuda` declares in its manifest a function that says whether its library can use the GPU
  (`"device_check": {"function": "<module>:<function>", "version": 1}`, returning `{"cuda": true}` or
  `{"cuda": false, "reason": "..."}`); without it the provider is refused at discovery. A provider that lists
  only `cuda` has nothing to be replaced with: without a usable GPU its request is refused. MorphoFeature calls it once per
  run, in the planning process, only when a request names no device, then settles the device before it keys the request
  and gives it to the provider by name. A provider never replaces a device it was given; one that receives no device uses
  its declared default and refuses without a usable GPU: only the caller can key and record a replacement.
- **Order of the releases.** preprocessing's shared entry (its list of defaults, the card, the settings template) and
  MorphoFeature (`device_check`) come before, or together with, the fiberfeatures release that declares the default.
- **Who uses it.** Only fiberfeatures has the default `cuda`. Another brick takes it by its own owner decision.
- **The two devices are compared** on real images before a release and whenever device code changes, not at every change
  (same owner decision).

### Consequences

- The roadmap's ownership matrix (§6) and S2.1-S2.3 are amended: every consumer **consumes the
  resolver** instead of interpreting the description; a new S2.0 names the resolver itself. The
  conformance plan's Stage 2 obligations gain the resolver suite, the cross-route comparison, the
  mask rule, the statistics rule, `volume_support` and the explicit device.
- `rgb_support` (ADR 0001 RC1) is unchanged: the resolver takes the capability as a boolean from
  the consumer; MorphoFeature reads provider manifests, the direct runners read their own.
- The FOV key keeps the source labels everywhere (experiment-v1 §3.4): the selection adds the
  canonical IDs beside it and never replaces them.
- AR10 supersedes owner answer 5 of 8 November 2026: MorphoFeature's #180 relabelling of 0/1
  masks is **removed** (not only off) with the undescribed route, and CellPatcher's empty-ID path
  for undescribed runs is removed; no run is undescribed. Version migrations are not provided, nor is the migration of a legacy
  `experiment_design.csv` (AR10 (9)).
- AR10 supersedes the clause of ADR 0001 RC1 that undescribed RGB runs "keep working as today,
  with a warning" (repeated as brick behaviour in experiment-v1 §4.4b, whose text was amended on
  10 November 2026 to match): no run is undescribed, and a run without a published description is refused with
  `A_DESCRIPTION_REQUIRED` before any capability is checked.
- AR11 records the owner rulings of 10 November 2026 that bind the consumers (the confirmed code
  name, `position_id` = the file stem, `repeat_group` from the description, the 0/1 labelling
  removed, provider API v3 only, no `repeat` alias, one manifest version in preprocessing, parity
  tests kept as science goldens). The sweeps' repository-level choices are not Spec rules.
- AR12 (contract version 4) makes experiment-v1 §8's "selects and records an eligible subset"
  concrete: the subset is `Request.fov_subset`, by FOV key, recorded by every consumer as
  `fov_scope` and part of every output and cache identity. A04 of the G4 adversarial suite tests it.
- 3-D: "fiberfeatures direct only, under a future ADR" is recorded in roadmap §9. No 3-D field,
  code or fixture is added now.

### Owner answers (10 November 2026)

The first draft asked three questions; the owner answered them as follows.

1. **Where `A_VOLUME_NOT_SUPPORTED` lives:** in the resolver contract only (this ADR), not in
   experiment-v1 §8; a capability nothing declares needs no Spec text change.
2. **Mask role names:** `objects` and `region`. MorphoRelate's `nucleus` / `cell` / `region`
   analysis roles stay brick-level, mapped onto them, so the resolver never learns a brick's
   vocabulary.
3. **The device in the request:** `device` stays in the resolver's request so the provenance
   record has one shape on both routes; the resolver checks only the spelling (`cpu`, `cuda`) and
   the consumer refuses `cuda` without a GPU.
