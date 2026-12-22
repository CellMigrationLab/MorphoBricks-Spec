# MorphoBricks roadmap: ecosystem goals and experiment metadata

**Status:** Proposed architecture and staged implementation plan, 5 November 2026; Stage 0 (specification, fixtures, audits) is done and ADR 0001 is accepted, Stages 1 to 3 have since been implemented across the bricks (Gate G3 declared by the owner on 17 November 2026, §5) and Stage 4 has not started (19 December 2026); the ecosystem goals and their order are §0. Stage 2's architecture (one shared request resolver in preprocessing, both routes kept) was decided on 10 November 2026 ([ADR 0002](adr/0002-shared-request-resolver.md)). No implementation or runtime verification is implied by this document.  
**Tracking:** [RFC #1](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/1); [Claude feasibility audit](audits/rfc1-feasibility-2026-11-05.md); [Claude addendum](audits/rfc1-feasibility-2026-11-05.md#addendum-after-chatgpts-response-5-november-2026).  
**Release policy:** Documentation/specification work may proceed now; changes to existing bricks are deferred until after their first release tags. No part of this initiative is a blocker for those tags.

## 0. Ecosystem goals (owner, 19 December 2026)

This section is the **single top-level roadmap** of MorphoBricks: the goals, their order across
the repositories and where each stands. It replaces, as the top-level order, the MorphoBricks
sequence of 1 November 2026 (MorphoFeature `docs/developer/roadmap.md`), the schedule in
MorphoFeature's [`morphobricks-roadmap.md`](https://github.com/CellMigrationLab/MorphoFeature/blob/main/docs/developer/morphobricks-roadmap.md)
(which stays the MorphoCoverage REPORT/OPTIMISE/LIVE track) and preprocessing's Stable 2 list as
the cross-repository order. Each brick's own roadmap holds only that brick's items and links
here for the goals it serves; cross-repository text is not repeated there. Sections 1 to 9 below
are the experiment-metadata plan (Stages 0 to 4); goal 5 continues its Stage 4 (S4.2).

| # | Goal (owner's words, shortened) | What it means | Repositories (owner first) | Tracking |
|---|---|---|---|---|
| 1 | Preprocessing blocks only if a consumer indicates what it cannot consume; otherwise it reports and registers | Nothing is refused at description for preprocessing's own sake: Z-stacks, mixed runs and unusual inputs are described, recorded and reported. A refusal comes only from a named consumer's manifest ([ADR 0009](adr/0009-consumer-manifest.md), [ADR 0010](adr/0010-experiment-v1-volumes.md)) or from a data-integrity failure. Work: v0.11.1 fixes; the Z-stack plan (Z1–Z8: plane read check, volumes written, the Z gate opened with a keep-or-project choice, report, notebook, other bricks' manifests and guards, public test data, documentation); an audit of every remaining refusal that is neither. Ends in preprocessing Stable 2 | preprocessing; every consumer for its manifest | [preprocessing roadmap](https://github.com/CellMigrationLab/morphobricks-preprocessing/blob/main/docs/developer/roadmap.md), preprocessing #763, #617 |
| 2 | fiberfeatures: new bend/splay maths in 2-D and 3-D; pixel classifier, scale recommendation and settings optimizer fully tested; 3-D implemented but experimental | Bend/splay: per-scale gradients in 2-D (#357), its 3-D counterpart, the rest of #341. Pixel classifier: a full test plan (pixel categories, models, known-answer images). Scale recommendation: `suggest_scales` (coverage, clusters #361, nematic) fully tested. Settings optimizer: the redesign of 19 December 2026 (C0 default score; C1 the score in MorphoCoverage; C2 the fiberfeatures optimizer; C3, MorphoFeature's general optimizer, after the releases). 3-D labelled experimental, not validated. Then the reference regeneration, the reproduction gate (#137) and the fiberfeatures release | fiberfeatures; MorphoCoverage (C1); MorphoFeature (C3) | [fiberfeatures developer README, Roadmap](https://github.com/CellMigrationLab/fiberfeatures/blob/main/docs/developer/README.md#roadmap), fiberfeatures #341, #357, #361, #137 |
| 3 | Implement the graph-based gate from the Spec and clean up | A call graph per brick and across the bricks, **built from the code**: no Flow IDs and no hand-written role tags. Six steps. GR1: every name another brick imports is public. GR2: which outputs a change affects. GR3: precision, with dynamic edges. GR4: what each module does (computes, or reads and writes), inferred. GR5: one Spec tool with tests and an ADR; dead ends and cross-brick contracts become findings. GR6: every brick, then clean-up PRs (consolidation audits, unused code). GR5 also generates a **function index** that agents search before they write code (no re-implementation) | Spec, then every brick | Spec [#118](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/118) (replaced as written by GR5), #129 |
| 4 | MorphoCoverage: bugs and speed | Triage the open issues; fix result-changing bugs first; profile the slow paths (permutation and shuffle tests, report build) and speed them up without changing results | MorphoCoverage | [MorphoCoverage open work](https://github.com/CellMigrationLab/MorphoCoverage/blob/main/docs/developer/common/open_work.md) |
| 5 | Smart microscopy: images acquired one at a time, fed into MorphoCoverage live | The pipeline end to end when FOVs arrive one by one: preprocessing registering a growing run, features per new FOV, MorphoCoverage's live mode (`workflows/live.py`, sequential and stopping rules). Continues S4.2 (progressive processing) below | preprocessing, MorphoFeature, MorphoCoverage | §5 Stage 4 S4.2; MorphoFeature roadmap, LIVE track |
| 6 | Skeleton-based features in MorphoRelate | Fibre-network features (coverage, branches, curvature, fractal dimension, porosity, pore size; whole field and in windows around cells): definitions, units, validation on known-answer images | MorphoRelate; fiberfeatures and MorphoFeature for the hand-off | MorphoRelate #235, #236, #237, #248, #249, #161; fiberfeatures #173, #209; MorphoFeature #181 |
| 7 | Check MorphoObjects against [cp_measure](https://github.com/afermg/cp_measure) | Compare MorphoObjects' measurements with cp_measure (CellProfiler measurements as a library): feature coverage, definitions, values on shared test images; document and fix differences | MorphoObjects | [MorphoObjects roadmap](https://github.com/CellMigrationLab/MorphoObjects/blob/main/ROADMAP.md) |

**Where the work stands (22 December 2026).**

| Goal | Work packages | Done or in progress | Next |
|---|---|---|---|
| 1 | PP1–PP4 | v0.11.1 to v0.11.3 tagged; the remaining refusals reviewed one by one (register MAN-031 to MAN-042); the Z-stack pull requests are written and reviewed, not merged | the real-volume test ([VOL-026](register/volumes-z.md)), then the Z-stack set, then preprocessing v0.12.0 (Stable 2) |
| 2 | FF1–FF11, MC1–MC2 | #357 and #361 merged; the settings score is in MorphoCoverage v0.4.0; the fiberfeatures release is being prepared, with bend/splay and the settings search marked experimental ([REL-019](register/release-pins.md)) | the reference and #137, then fiberfeatures 0.11.0; the rest of #341 and of the search after it |
| 3 | GR1–GR6 | the tools for GR1, GR2, the dynamic edges of GR3, GR4 and the function index (`tools/function_index.py`) are in this repository, report only ([`docs/gr/`](gr/)); the [topology study](gr/TOPOLOGY-2026-12-21.md) with its clean-up steps | its clean-up steps; the rest of GR3, then GR5, then GR6 on every brick |
| 4 | MC3–MC4 | v0.4.0 tagged | the remaining open work |
| 5 | LIVE1–LIVE2 | the first defaults decided (22 December) | work starts after the releases |
| 6 | MR1–MR2 | — | the plan is discussed with the owner first; nothing starts before |
| 7 | MO1–MO2 | the comparison with cp_measure is written (MorphoObjects #117) | the owner's decisions of 22 December, below |

**Goal 7, decided on 22 December 2026.** MorphoObjects gains the radial distribution (12 columns), Hu and normalized
moments (20) and the filled area (1), **included by default**, not opt-in. Texture and granularity stay out: they need a
rescaled intensity. `orientation` at exactly 45 degrees is corrected and so differs from CellProfiler there; on
non-square pixels the eccentricity uses both pixel sizes, and the perimeter keeps the mean size. The definition versions
of the changed measurements go up.

**Priority order (owner, 19 December 2026; releases as amended on 21 and 22 December).**

1. **Finish the ongoing work.** Nothing new starts while an open item can be finished.
2. **Finish preprocessing so that it unblocks downstream analysis (goal 1):** the Z-stack set after the real-volume
   test, then preprocessing Stable 2 (v0.12.0). Bricks re-pin after the tag exists
   ([REL-013](register/release-pins.md)).
3. **The call graph, sooner rather than later (goal 3, GR1 to GR6),** with the function index as a main deliverable. GR1 and
   GR2 may run before Stable 2; GR3 to GR6 follow it. GR6 starts with preprocessing, right after Stable 2, while its
   code is stable, then covers every brick. A session searches the graphs, and later the index, before it implements
   anything.
4. **Then the remaining goals,** in package order: the rest of fiberfeatures goal 2, MorphoCoverage goal 4 (MC3, MC4),
   live (goal 5, LIVE1–LIVE2), MorphoRelate skeletons (goal 6, MR1–MR2), MorphoObjects against cp_measure (goal 7,
   MO1–MO2), and the kept items beyond the goals. Read-only studies and the fiberfeatures packages may take a slot
   that the first three priorities cannot fill.

**Two warnings and one report to run (owner, 22 December 2026).** They never block; how to run them and what they miss:
[the warnings](gr/GR5-WARNINGS-2026-12-22.md), [the report](gr/GR5-COPIES-2026-12-22.md).

- **On a brick's pull request that changes `src/`:** `impact_graph.py callers` lists the functions that lost their last
  caller. The author answers each one in the pull request.
- **On a brick's release pull request:** `public_imports.py --removed-since LAST_TAG` lists the names other bricks still
  use that the release removes. The release pull request quotes the result.
- **Once per batch, with every brick checked out:** `topology.py copies` lists the functions written again in another
  brick that are not in that brick's reviewed list.

Each brick is tagged when its re-pin passes the local gate, without named release waves
([REL-015](register/release-pins.md)). The work packages (PP, FF, MC, GR, LIVE, MR, MO; what each needs, where it is
done and what can run in parallel) are the owner's work order of 19 December 2026; brick roadmaps name the packages they
hold instead of repeating them.

**Beyond the seven goals (owner, 19 December 2026 review).** The owner reviewed every open
roadmap item outside the goals, item by item. Kept items stay in each brick's roadmap under
"Beyond the seven goals" and are placed as follows: clean-up and redundancy items with GR6;
performance items with MC4 and with per-brick performance packages after GR6; live items with
LIVE1 and LIVE2; pixel categories vNext and fiberfeatures #301 with FF6; MorphoRelate's
fibre-map reader and class export with MR2; MorphoObjects' cortex
features with MO2 (texture and granularity stay out, 22 December); the rest as per-brick packages after the releases, ordered by the owner.
In this repository: Stage 4 S4.1 (mask authoring and applicability), after the releases. Runs that mix
RGB and fluorescence stay refused until their own work after Stable 2 ([MAN-034](register/consumer-manifest.md)).

**Not planned (owner, 19 December 2026):** Spec S4.3 (cross-brick regression) with Gate G4; the
§9 optional items (LabChronicle import, image-based channel anomaly check, OME-TIFF/OME-Zarr
export); MorphoObjects' open decisions O4, O5
and O11 and the SHAPE-10..15 and PHENOPLOT-A..D research backlog; MorphoObjects #34 (closed as
superseded); MorphoRelate's `exported_patches` pixel source (#6, D76); MorphoRelate's
"specifications to settle" (the columns of Spec #70).

## 1. Objective and non-goals

Preprocessing discovers the actual dataset, asks the user to confirm experiment semantics once, writes a strict versioned experiment description, and exposes validated semantic identities to downstream bricks. A user must be able to start from an image folder without manually preparing metadata.

The experiment description captures **conditions, canonical channels, biological-repeat pairing, technical-repeat acquisition layouts and mask semantics**. It does not contain file inventory, calibration duplicates, FOV exclusions, processing recipes, feature requests, provider routing, normalization methods, statistical contrasts, FDR families, or Optuna settings.

Keep the spec repository lightweight: normative documents, fixtures, conformance tests and compatibility decisions. Do not introduce a separately versioned runtime package in Stage 0. Preprocessing is the initial reference reader and validator; downstream bricks use a validated RunInputs contract rather than independently parsing the file.

## 2. Decisions to freeze before implementation

| Decision | Proposed resolution | Verification / open question | Status |
|---|---|---|---|
| Format | **TOML** (`morphobricks.toml`) with strict parser and semantic validator | Owner confirmation; duplicate keys, implicit conversions and unknown fields must refuse | **Accepted** 2026-11-06 ([ADR 0001](adr/0001-experiment-description-v1.md)) |
| Biological-repeat identity | Canonical, stable, user-confirmed ID; for trivial same-name pairing default to existing source folder name | IDs are immutable once confirmed (no renames); friendly names are `display_name`; a mistyped ID is fixed only by a recorded re-confirmation | **Accepted** 2026-11-06, refined (ADR D5) ([ADR 0001](adr/0001-experiment-description-v1.md)) |
| Imaging unit | `condition × source biological repeat × technical repeat` | Each unit has one ordered canonical channel list; FOVs in a unit must conform | Accepted with scope ([ADR 0001](adr/0001-experiment-description-v1.md)) |
| Heterogeneity | Supported in **normative v1** across imaging units | Stage 1 runtime may refuse until Stage 3 coordinated enablement | **Accepted** 2026-11-06, scope ([ADR 0001](adr/0001-experiment-description-v1.md)) |
| Channel names | Stable canonical token plus optional display label and confirmed header evidence | Header name and canonical token need not be identical; never infer from pixels | **Accepted** 2026-11-06, aliases ([ADR 0001](adr/0001-experiment-description-v1.md)) |
| Masks | Confirm `instances` vs `binary`; retain source type and optional source-channel provenance | Drop redundant `axes`/`shared` under merged 2-D-only preprocessing contract; revisit if scope changes | **Accepted** 2026-11-06, scope ([ADR 0001](adr/0001-experiment-description-v1.md)) |
| Calibration | Remains in authoritative `calibration.csv` | Do not copy into experiment metadata | Accepted earlier, kept ([ADR 0001](adr/0001-experiment-description-v1.md)) |
| Compatibility | Keep `experiment_design.csv` as a derived compatibility output | Define deterministic export; no migration from a legacy `experiment_design.csv` (removed 10 November 2026, [ADR 0002](adr/0002-shared-request-resolver.md) AR10 (9)) | Accepted earlier, kept ([ADR 0001](adr/0001-experiment-description-v1.md)); migration removed (ADR 0002 AR10) |
| Comparability | Preserve N35 user confirmation | Reopen only when channels, layout or grouping change; new FOVs with the same confirmed layout do not reopen it (ADR D6); log decision provenance | Accepted earlier, kept ([ADR 0001](adr/0001-experiment-description-v1.md)) |
| Histogram representation | Benchmark semantic-wide (preferred candidate) versus long/channel-keyed | Freeze only after legacy parity, pooling, missingness and pseudoreplication tests | **Accepted** 2026-11-10 after the benchmark: semantic-wide, schema version 5 ([ADR 0003](adr/0003-plane-histograms-v5.md)), then schema version 6, Parquet ([ADR 0008](adr/0008-plane-histograms-v6.md), 19 November 2026); the candidates and criteria considered are in the git history of [ADR 0001](adr/0001-experiment-description-v1.md) |
| Statistical references | Optional primary `condition.reference` edge; graph acyclic | Additional contrasts belong to MorphoCoverage | **Accepted** 2026-11-06, scope ([ADR 0001](adr/0001-experiment-description-v1.md)) |

**Stage 0 outcome (6 November 2026):** field spelling, header-alias representation (`header_names`) and the error catalogue are now normative in [experiment-v1.md](experiment-v1.md), with [fixtures](../fixtures/README.md) and a [conformance plan](conformance-plan.md). Per-mask applicability is an analysis-layer check (`A_*` codes). The eleven open questions of the Stage 0 pull request were decided on 6 November 2026 (ADR 0001, D1-D11). **Still open:** the physical histogram schema (benchmark; decided 10 November 2026, [ADR 0003](adr/0003-plane-histograms-v5.md)); the fixed-SHA consumer audit of S0.1 (TODO before Gate G0); golden `experiment_design.csv` outputs (deferred to Stage 1).

## 3. Minimal conceptual schema

The following TOML is an **illustrative candidate**, not an implemented schema. It is superseded by the normative [experiment-v1.md](experiment-v1.md) (e.g. repeats now carry `confirmed`, `confirmed_on` and per-member `image_count`):

```toml
schema = "morphobricks-experiment"
schema_version = 1

[conditions.CTRL]
display_name = "Control"

[conditions.DrugA]
display_name = "Drug A"
reference = "CTRL"
target = "SRC"
treatment_key = "saracatinib"

[channels.DNA]
display_name = "DAPI"

[channels.ACTIN]
display_name = "F-actin"

[channels.PHASE]
display_name = "Phase contrast"

[repeats.Day1.members.CTRL]
source_repeat = "rep1"

[repeats.Day1.members.CTRL.technical_repeats.acquisition_1]
channels = ["DNA", "ACTIN", "PHASE"]

[repeats.Day1.members.CTRL.technical_repeats.acquisition_2]
channels = ["ACTIN", "DNA"]

[repeats.Day1.members.DrugA]
source_repeat = "experiment_23"

[repeats.Day1.members.DrugA.technical_repeats.single]
channels = ["ACTIN", "DNA"]

[masks.Nuclei]
source_type = "nuclei"
representation = "instances"
source_channels = ["DNA"]

[masks.TumorRegion]
source_type = "tumor_region"
representation = "binary"
```

**Interpretation:** each ordered `channels` list maps source C0, C1, … to canonical semantic IDs. `Day1` is the biological-repeat ID exported downstream, even though the source folders are `rep1` and `experiment_23`. The two CTRL technical repeats belong to **one** biological replicate. Their different channel sets are legitimate and must not create additional biological replicates.

Source repeat/technical-repeat labels are exact provenance and must not be parsed for biological meaning. A missing physical technical-repeat level uses the already-established `single` convention. A canonical ID must be immutable across reconciliation unless the user explicitly approves a recorded identity migration.

## 4. Non-negotiable scientific contracts

### 4.1 Acquisition homogeneity and detectability

- All included FOVs inside one technical-repeat imaging unit must have compatible interpreted axes and the same source channel count and ordered confirmed canonical mapping.
- Different imaging units may have different channel counts/order; no global index interpretation.
- A structural/header contradiction blocks the affected unit with exact FOV/path/C-index evidence. No per-FOV channel override in v1.
- **Limit of validation:** identical-shape, unnamed images with physically swapped fluorophores cannot be reliably detected from headers. Representative preview and explicit human confirmation are required; optional image-based anomaly checks are advisory, not proof of identity.
- Compatible axes means semantics/order, **not** identical numbers of T planes. The merged preprocessing release's Z/mask limitations remain authoritative until explicitly changed.

### 4.2 Identity and replication

- Canonical `biological_repeat` is the statistical unit/group identity. Technical repeats are subsamples, not independent biological replicates.
- Use existing folder names as default canonical IDs when unambiguous to minimize identity/cache churn. Pair differently named repeats through explicit user confirmation.
- Never auto-renumber IDs, silently pair renamed folders, reuse IDs for a different biological unit, or collapse distinct biological repeats.
- Preserve original folder labels, source path, position_id and technical-repeat identity in run provenance.
- Reconcile renamed/moved folders explicitly, using available file evidence; do not infer equivalence solely from a matching name.

### 4.3 Channel applicability and partial biological repeats

For each requested canonical channel/object set and requested analysis scope, classify every imaging unit as **present**, **absent**, or **unresolved/conflicting**. At the biological-repeat level distinguish **fully represented**, **partially represented**, and **unavailable**. Record this in the run manifest and user-facing preflight.

Default behavior: refuse incomplete requested scope. An explicit user-selected eligible subset may proceed only with recorded scope and coverage (the request's `fov_subset` and the consumers' `fov_scope` record, ADR 0002 AR12); do not silently exclude FOVs, change weights, impute missing channels, or turn technical-repeat count into biological N.

Pooling, fitted normalization, CellPatcher exports, MorphoFeature features, MorphoEmbed scaling and MorphoCoverage statistics must use **canonical channel identity** and correct biological/FOV grouping, never source C index alone.

### 4.4 Mask semantics and progressive segmentation

- Confirm instance labels vs binary regions. Do not infer semantic representation or scientific role from dtype, file names or nonzero pixels.
- `source_channels` is optional provenance, not a restriction on measurement channels.
- File-level axes, pairing, masks present/absent, fingerprints and completeness remain authoritative in discovery/run manifest.
- A binary region cannot silently become a labelled object set. Brick-specific roles such as nucleus/cell/region belong to analysis requests.
- Preserve resumable mask scanning, change-during-scan detection, and explicit partial/provisional completeness.
- Do not introduce `shared`, `axes`, `z` or `projection` fields in `morphobricks.toml`: volumes are a fact of the images, recorded in the run manifest (ADR 0010).

### 4.5 Reproducibility and invalidation

- Strict parsing: reject duplicate keys, unknown fields, ambiguous identifiers, case-insensitive collisions, missing/whitespace-only identifiers, unsupported versions and invalid reference cycles.
- Validate all channel and mask identifiers against the intersection of downstream naming/reserved-name constraints.
- Write confirmed metadata atomically; retain draft state separately; pin file hash/version in run manifest.
- Full schema hash is provenance, **not** a universal cache invalidation key. Changes to controls/repeat labels must not force re-extraction of unchanged image histograms; changes to channel mapping invalidate channel-dependent products.
- Preserve N35 comparability confirmations and reopen them when relevant discovery or grouping changes.

## 5. Milestones and dependencies

### Stage 0 — specification only, before first tags

**S0.1 Owner decisions and contract freeze**
- Decide TOML, naming/alias rules, stable canonical repeat policy, mask semantics, compatibility, comparability confirmation and histogram benchmark criteria.
- Record accepted decisions and rejected alternatives in an ADR, including why no per-FOV overrides and no brick routing.
- **Done (6 November 2026):** fixed-SHA audit of the merged preprocessing mask restriction and of every consumer, with evidence and unknowns ([PR #5](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/5)); its questions Q1-Q13 are answered by the third round of owner decisions in [ADR 0001](adr/0001-experiment-description-v1.md) (AQ1-AQ13) and applied to the normative text and fixtures.

**S0.2 Normative schema**
- Write `docs/experiment-v1.md` with complete field definitions, required/optional keys, ID uniqueness/case rules, canonical/source identity and reference DAG semantics.
- Define versioning, migration, round-trip preservation, strict errors and how to handle unsupported schema versions.
- Define validation boundaries: syntax/semantics in the spec, physical file checks in preprocessing, scientific applicability in analysis layer.

**S0.3 Fixtures and conformance plan**
- Add valid/invalid TOML fixtures for single/multiple controls; paired different folder names; multiple technical repeats with differing layouts; swapped channel order; extra/missing channel; invalid within-unit divergence; instance/binary masks; partial masks; reference chains/cycles; rename/reconciliation; aliases; duplicate keys; case collisions.
- Incorporate the ten adversarial tests from RFC #1 discussion.
- Document expected pass/refuse diagnostics and exact provenance. No implementation claim until executable tests exist.

**Gate G0:** owner decisions recorded; normative schema and fixture catalogue reviewed; no runtime changes.

G0 checklist (6 November 2026; ADR 0001 is Accepted and the matrix audit was merged in PR #6): decisions recorded (ADR 0001, four rounds); schema reviewed; fixtures conform to the text (reference-validator cross-check, [fixtures/README.md](../fixtures/README.md)); consumer audit done (PR #5); no runtime changes.

### Stage 1 — additive preprocessing authoring, after first tags

**S1.1 Discovery and UI**
- Reuse current `LeafFolder` identity (condition × source biological repeat × technical repeat).
- Scan headers, channel count, interpreted axes, calibration availability and masks with phase-aware progress.
- Detect intra-unit discrepancies before prompting for channel identity; show safe bounded-memory representative previews with C index, FOV, T/Z and header labels.
- Let user confirm canonical channels, repeat pairing, condition references and mask semantics; allow batch confirmation only for verified equivalent layouts.

**S1.2 Draft, confirmation and reconciliation**
- No initial TOML required. Generate draft, load previous confirmed TOML when present, classify unchanged/new/removed/conflicting.
- Keep stable canonical repeat IDs; explicitly resolve renames, moved files and new technical repeats.
- Preserve N35 repeat comparability confirmation, including when it must be reopened.
- Publish atomically; record exact spec hash and provenance; never silently rewrite confirmed semantics.

**S1.3 Compatibility and semantic RunInputs**
- Produce existing `experiment_design.csv` as a deterministic derived compatibility output.
- Expose canonical channel availability/index, canonical/source repeat identity, condition reference graph and mask semantics through RunInputs.
- Keep legacy homogeneous datasets numerically and structurally identical; **explicitly refuse heterogeneous processing at this stage** with a precise reason, even though the TOML schema can represent it.

**Gate G1:** notebook starts with raw folders; confirmed file reloads/reconciles; legacy exports/identities/caches are preserved; heterogeneous run refusal is explicit and tested.

### Stage 2 — downstream semantic adapters

**Architecture (owner, 10 November 2026, [ADR 0002](adr/0002-shared-request-resolver.md)):** one
shared request resolver in preprocessing, both routes kept. `RunInputs.resolve_request(...)` is the
only interpreter of an experiment description for a run; every consumer below **consumes the
resolver** and interprets nothing itself. Direct brick runs and the MorphoFeature route both stay;
no brick depends on MorphoFeature. Each two-route brick proves cross-route conformance on the
shared 2-D capabilities ([conformance plan §4](conformance-plan.md#4-later-stages-obligations-recorded-not-planned-in-detail)).

**No backward compatibility before the first pipeline release (owner policy, 10 November 2026, [ADR 0002](adr/0002-shared-request-resolver.md) AR10).** Obsolete compatibility code is removed wherever that simplifies, and old versions are refused, not converted. The first concrete item: a published description (`morphobricks.toml`) is required for every run. Dropped, closed list of the concrete items: undescribed runs; `experiment_design.csv` as an input to grouping; IDs derived from folder or file names (`position_id` stays the image file stem, AR11); MorphoFeature's BY_NAME grouping and interim 0/1 mask labelling; CellPatcher's empty-ID path; the v0.4.0 parity framing (the legacy-parity gate rows and the tests that only compare with v0.4.0; science parity tests stay as goldens, AR11); version migrations (old versions are refused, never converted); MorphoFeature's `WAVE_1` strict expected-failure markers; the migration of a legacy `experiment_design.csv` into a draft description (amendment of 10 November 2026, AR10 (9)). The owner's rulings on these removals are ADR 0002 AR11. Beyond the list, any aspect kept only for compatibility goes where that simplifies (old manifest, draft and histogram version readers, deprecated aliases and parameters, shims, fallback readers, legacy notebook paths, old CLI flags), as one obsolete-code sweep PR per repository after the v0.5.0 tag, driven by an inventory, keeping the science tests. Every consumer refuses a run without a published description, naming the fix (run the notebook or `describe`). The science rules are unchanged. The removal starts right after the owner tags preprocessing v0.5.0, as the first change of v0.5.1 with the resolver; v0.5.0 ships as reviewed. *Amended 1 December 2026 (owner decision 4, [#66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66#issuecomment-7301648858); ADR 0002 AR10): existing readers for old data are kept, so existing runs remain readable; old setting names and aliases are removed before 1.0; plane histogram schema 5 is the exception ([ADR 0008](adr/0008-plane-histograms-v6.md) PQ7).*

**S2.0 Preprocessing request resolver (v0.5.1; resolver contract version 1)**
- `RunInputs.resolve_request(request)`: channels by canonical ID per FOV; scope classification (present / absent per image, full / partial / unavailable per biological repeat); the declared image type against the consumer's `rgb_support`; the declared mask representation against the requested role and the explicit `binary_mask_policy`; a plane or a Z-volume selection, volumes refused unless the consumer declares `volume_support`; the explicit device recorded.
- Returns an immutable per-FOV selection plus every applicable refusal (`A_SCOPE_INCOMPLETE` "k of n", `A_MASK_UNCHECKED`, `A_MASK_NOT_INSTANCES`, `A_RGB_NOT_SUPPORTED`, `A_VOLUME_NOT_SUPPORTED`; a run without a published description: `A_DESCRIPTION_REQUIRED` alone) and provenance; a refused request selects nothing. `A_VOLUME_NOT_SUPPORTED` and `A_DESCRIPTION_REQUIRED` are resolver-contract codes (ADR 0002), not experiment-v1 §8 codes.
- Imports no brick, CellPatcher or provider module; runs no kernel; reads no pixel; writes nothing; never guesses. Its own conformance suite runs on the Spec fixtures through `RunInputs`.
- Ships in preprocessing v0.5.1 with `Fov.image_type`, the partial-mask test helper and the lab-tool links input, and nothing else besides the AR10 removals, which are the first change of v0.5.1.
- **Resolver contract version 2** (ADR 0001 PL1, 11 November 2026; ADR 0002): `parent_labels` masks are described (experiment-v1 §4.5b); `Capabilities` gains `parent_labels_support`; in the role `region` a consumer without it gets the mask as an area with the recorded marker `conversion = "parent_labels_as_area"`, and as objects the mask is `A_MASK_NOT_INSTANCES`. No code is added. Preprocessing ships it with its describe, mask-step and `RunInputs` support for the value, after its Spec re-pin.
- **Resolver contract version 4** (ADR 0002 AR12, owner decision of 17 November 2026): `Request.fov_subset`, the user's explicit list of FOV keys (None = every image, recorded as `all`); every classification runs over the chosen images, so a subset without the images that lack a requested channel is complete; a key the run does not have is `A_FOV_NOT_IN_RUN`; every consumer records `fov_scope` (chosen and excluded keys, per-repeat counts, `scope_digest`), and the digest is part of every output and cache identity. Consumers accept exactly `{4}`.

**S2.1 MorphoFeature**
- Consume the resolver: the per-FOV `ChannelCatalogue` comes from the selection's channel indices; the global run-level channel mapping assumption is removed.
- Separate confirmed canonical channel ID from raw header label.
- Preserve provider feature-request semantics; the resolver's refusals stop a run before any provider computes (no subset unless the user selects and records one).
- **Decide** provider capability (`rgb_support`, devices, the provider API) and **record** the resolver's scope classification and the explicit device in the run manifest; the resolver only classifies (ADR 0002 AR7).
- Apply a recorded `binary_mask_policy` with preprocessing's `RunInputs.read_objects`, the one shared labeller (ADR 0005 BM2, BM6); the automatic 0/1-mask relabelling is removed (ADR 0002 AR10, AR11).
- Take repeat grouping (`repeat_group`) from the description through the resolver only: remove BY_NAME grouping and `experiment_design.csv` as a grouping input (ADR 0002 AR10, AR11); no compatibility path.
- Provider API v3 only: v2 is removed and the providers' `patches`, `calibration` and `context` arguments are required (ADR 0002 AR11).

**S2.2 MorphoRelate**
- Provider route continues receiving named channel planes and explicit analysis mask roles.
- Direct preprocessing-run mode consumes the resolver: channel indices per FOV from the selection, not one global `{name:index}` mapping; the mask representation and the recorded `binary_mask_policy` from the selection, applied with CellPatcher's labeller.
- Preserve explicit array-input mappings for independent in-memory runs.
- Cross-route conformance test against the MorphoFeature route on the shared 2-D capabilities (ADR 0002 AR4); direct-only: the whole-FOV table and one time point per run.

**S2.3 FiberFeatures**
- Provider route remains named-channel based.
- Direct preprocessing-run reader consumes the resolver: canonical channel IDs and per-FOV indices from the selection instead of raw header names; the recorded `binary_mask_policy` applied with CellPatcher's labeller.
- The statistics rule (ADR 0002 AR6, fiberfeatures #195): inferential outputs name the biological unit (`repeat_group`); FOV and position scores are labelled exploratory; the default scoring unit changes with a release note.
- The device is explicit and recorded (ADR 0002 AR9): the automatic CUDA selection is replaced by a `cpu` / `cuda` choice, `cuda` refused without a GPU. *Amended 15 December 2026: the default is `cuda`; when nobody named a device and no GPU is usable, the CPU is used, with a warning and a record ([ADR 0002](adr/0002-shared-request-resolver.md#a-default-device-cuda-owner-decision-of-15-december-2026)).*
- Cross-route conformance test against the MorphoFeature route on the shared 2-D capabilities (ADR 0002 AR4); direct-only: the 137-column table against the provider's 9, the statistics and Optuna layer.
- Volumes are described and handed off by ADR 0010; a consumer takes them only by declaring `volume_support` (`planes` or `volumes`, ADR 0009) in its own reviewed change. fiberfeatures declares `volumes` (full 3-D) in the resolver-version-5 wave, and the 3-D optical-flow brick once it consumes preprocessing runs (ADR 0010 VZ36).
- Verify FOV-aware and technical-repeat-aware grouping and metadata exports.

**S2.4 MorphoObjects and MorphoEmbed**
- No independent experiment parser in providers; verify named channels and valid instance object sets.
- MorphoEmbed fitted normalization must group by canonical biological-repeat ID; test mixed technical-repeat membership and partial channel presence.

**S2.5 MorphoCoverage**
- Export/prefill canonical biological repeats, condition references/reference chains, target/treatment key and source provenance.
- Keep contrast selection, normalization strategy, readouts, FDR and stopping rules inside MorphoCoverage.
- Preserve correct pairing when source folder repeat labels differ across conditions.
- The old `repeat` column alias is removed, in its own reviewed PR (ADR 0002 AR11).

**S2.6 CellPatcher**
- Audit and adapt every channel-selection/patch-export path that assumes one source C index has the same meaning across FOVs; consume the resolver (every run is described, ADR 0002 AR10), and read `repeat_group` through it, not from the derived `experiment_design.csv` (AR11).
- The one shared labeller for a recorded `binary_mask_policy` is preprocessing's `RunInputs.read_objects` (ADR 0005 BM2, BM6): the routes call it, the resolver returns the decision.
- Preserve patch-set, FOV, t/z, position_id, object_set and provider API v3 identity contracts.

**Gate G2:** all relevant consumers accept semantic identity through the resolver without independently interpreting experiment TOML; no legacy or undescribed parity is required (ADR 0002 AR10), and every consumer refuses a run without a published description, naming the fix (run the notebook or `describe`); explicit missing-channel refusals pass; each two-route brick's cross-route conformance test passes on the shared 2-D capabilities with the device recorded; the mask rule and the statistics rule are tested.

### Stage 3 — coordinated heterogeneous-channel enablement

**S3.1 Histogram contract benchmark** (done; decided by the owner on 10 November 2026, [ADR 0003](adr/0003-plane-histograms-v5.md))
- Evaluated **semantic-wide one-row-per-plane** (the preferred candidate) against **long one-row-per-plane-channel** on storage size, parser complexity, deterministic serialization, per-plane identity, pooling and grouping, absent channels, resume/parallel parity and N41/N42 behaviour. Both passed every correctness criterion; they differ in shape, not in science.
- Decision, `plane_histograms.csv` **schema version 5 is WIDE** (ADR 0003 HV1): one row per plane, per-channel columns by canonical channel ID, one presence column `channels` (no `failed_channels` column; the header lists every channel ID of the description, sorted); an absent channel is blank, never a zero/NaN histogram, and a value there is refused; absent is not failed.
- **N41 kept; N42's channel-token rule amended for all per-channel tables** (HV2): the token is the canonical channel ID, the reader takes the IDs from `Histogram_ValidPixelCount_<ID>` and the bin index from the last `_NNNNN`; N43 is replaced by per-row presence. The same ID-token rule applies to **all** per-channel tables: the N46/N47 parameter columns, CellPatcher's patch columns and the summary columns, changed in S3.2 and S3.3.
- **A failed channel measurement fails the whole file** (HV3), meaning `plane_histograms.csv` only: that table is not written and the run reports the plane and the channel; other run outputs follow their own rules.
- **Version 4 is a hard cut** (HV4): a version 5 reader refuses version 4, naming version 5 and how to recompute; no converter (ADR 0002 AR10).

**S3.2 Normalization migration**
- Fit/select/transform by canonical channel, not C index; preserve FOV/plane/biological repeat sampling units.
- Audit all histogram readers/writers, fitted parameters, caching, scaling, global/repeat pooling, and missing-channel error paths.
- Verify numeric outputs on described fixtures with documented tolerances (no comparison against v0.4.0 or legacy datasets, ADR 0002 AR10).
- Implement histogram table v5 (reader, writer, ID-named columns) and the ID naming of the fitted-parameter columns (N46/N47) (ADR 0003).
- Implementation note, not a Spec decision: how old installs word their refusal of a version 5 file (the benchmark proposed a last 0.3.x patch release naming version 5).

**S3.3 Preprocessing and CellPatcher migration**
- Replace experiment-global channel-count/name refusals with per-imaging-unit validation only when all downstream consumers are ready.
- Status (owner decision of 11 November 2026, recorded in preprocessing `docs/plan.md` item 79): preprocessing `main` processes units with different channel lists of one image type, checked per unit; `R_HETEROGENEOUS_LAYOUT_NOT_ENABLED` refuses only units of different image types (`v29`), pending a further owner decision (experiment-v1 §8, conformance P04). CellPatcher followed in its roadmap item G1 (v0.7.0; CellPatcher's own numbering, not this roadmap's gate G1).
- Name CellPatcher's patch columns and the summary columns by canonical channel ID (ADR 0003 HV2).
- Ensure patch extraction/export never selects the wrong semantic channel after a source order swap.
- Record per-unit and per-repeat channel coverage; scope partial repeats explicitly.

**S3.4 End-to-end adversarial suite**
- Mixed source order, mixed counts, missing optional channels, partial technical-repeat coverage, serial/parallel/resume, corrupted headers, single discrepant FOV, cache reuse, direct/provider parity.
- Verify biological N remains biological N and technical-repeat weights are never silently changed.

**Gate G3:** a verification and release gate, not a code switch: the capability (different channel lists of one image type, checked per unit) was enabled in S3.3 (owner decision of 11 November 2026); units of different image types stay refused (`R_HETEROGENEOUS_LAYOUT_NOT_ENABLED`, experiment-v1 §8). G3 holds when the histogram table v5 row (v6 from normalization v0.10.0, [ADR 0008](adr/0008-plane-histograms-v6.md); the gate was declared on v5) of [conformance plan §4](conformance-plan.md#4-later-stages-obligations-recorded-not-planned-in-detail) passes; no wrong-channel measurements, no silent data loss/imputation, no pseudoreplication, full provenance (no legacy parity gate, ADR 0002 AR10).
- Status: **declared by the owner on 17 November 2026** on the release set normalization v0.7.1, preprocessing v0.7.0, CellPatcher v0.8.0, MorphoObjects, MorphoEmbed and MorphoRelate v0.6.0, fiberfeatures v0.8.0 and MorphoFeature v0.5.0, with the MorphoFeature G4 suite passing on that set (17 of 17, 0 skipped; MorphoFeature PR #240 at `952c4be`).

### Stage 4 — progressive masks and final scientific regression

**S4.1 Mask authoring and applicability**
- Confirm semantic representation and optional source provenance; preserve existing authoritative mask-file inventory and merged 2-D restrictions.
- Validate object-set compatibility for MorphoObjects/MorphoEmbed and binary/instance roles for MorphoRelate.

**S4.2 Progressive processing** (ecosystem goal 5, §0)
- Support growing FOV/mask inventories with exact snapshot completeness, resumable relationship scan and no changed-file races.
- Reconcile metadata and provenance without unnecessarily recomputing unrelated pixel work.

S4.3 (cross-brick regression, release notes and migration guide) and Gate G4: not planned
(owner, 19 December 2026; §0).

## 6. Cross-repository ownership matrix

Ownership as of 10 November 2026. Later ADRs move some of it: [ADR 0005](adr/0005-binary-masks.md) (the shared labeller is preprocessing's `read_objects`), [ADR 0007](adr/0007-run-folder-entry.md) (preprocessing owns the record writer and the `RUN_FOLDER_*` and `ENTRY_*` codes) and [ADR 0012](adr/0012-run-level-fits-and-patch-sets.md) (run-level fits, the border rule and patch sets).

| Repository | Responsibilities | Must not do |
|---|---|---|
| MorphoBricks-Spec | Normative schema, ADRs, fixtures, conformance contract | Image IO, duplicate runtime engine |
| morphobricks-preprocessing | Discover/preview/confirm/reconcile; reference validator; RunInputs; **the request resolver** (`resolve_request`: channels by ID per FOV, scope classification, mask-representation, RGB and volume refusals, provenance; ADR 0002); provenance | Guess channel biology; silently reassign IDs; label or convert masks; run a kernel; choose a device; decide a provider's capability; import a brick |
| morphobricks-normalization | Canonical channel-aware histogram/fits/transform; preserve plane/FOV sampling | Pool by C index across heterogeneous units |
| CellPatcher | Canonical channel-aware patch selection/export; patch/FOV identity; **the one shared labeller** for a recorded `binary_mask_policy` (ADR 0002 AR5) | Infer axes/channels or invent missing patches; label a binary mask as objects without the recorded policy |
| MorphoFeature | Per-FOV catalogue **from the resolver's selection**; **decides** provider capability (`rgb_support`, devices) and **records** scope and device in the run manifest; provider orchestration, shared fits, caching, exports | Require global channel list for preprocessing runs; interpret the description itself; be a dependency of any brick |
| MorphoRelate | Named provider inputs; direct run **consuming the resolver**; analysis roles; cross-route conformance test; explicit device | Parse schema separately or assume global C mapping; label masks with its own rule |
| MorphoObjects | Consume named arrays and valid object sets | Own experiment schema/channel mapping |
| fiberfeatures | Named provider inputs; direct run **consuming the resolver**; statistics naming the biological unit (FOV scores exploratory); explicit device; cross-route conformance test; full 3-D volumes by declaring `volume_support = "volumes"` in its own reviewed change, in the resolver-version-5 wave (ADR 0009, ADR 0010 VZ36) | Use raw header names as canonical identities; score FOVs or position stems as biological N; select a device implicitly, other than by its declared default (ADR 0002) |
| MorphoEmbed | Named channel/object-set provider; biological-repeat-aware fits | Treat technical repeats as biological replicates |
| MorphoCoverage | Condition/repeat/control metadata and explicit statistical choices | Infer missing replicates or silently rebalance |

## 7. Acceptance test matrix

**Schema/identity:** strict parse, duplicate keys, unknown fields, invalid tokens/case collisions, reference cycles, stable IDs after new/renamed folders, immutable IDs and display-name collisions, recorded ID re-confirmation, source-name pairing.

**Acquisition:** same channels different order across units, extra channel in one unit, missing channel elsewhere, one discrepant FOV within unit refused, header alias accepted only after confirmation, undetectable swaps documented as validation limit.

**Scientific replication:** one biological repeat with two differently acquired technical repeats remains N=1; unequal FOV/technical-repeat counts reported; partial channel availability reported as full/partial/unavailable; no silent changes in weighting.

**Masks:** instances versus binary, missing/in-progress masks, mask source provenance, forbidden 2-D shared/Z behavior, direct/provider object-set refusal for incompatible representation.

**Compatibility:** none is kept for undescribed or old-version inputs (ADR 0002 AR10: refused, never converted; *amended 1 December 2026, owner decision 4: existing readers for old data are kept; plane histogram schema 5 is the exception, [ADR 0008](adr/0008-plane-histograms-v6.md) PQ7*); tested: the derived `experiment_design.csv` as an output, N35 confirmation, calibration.csv authority, existing FOV/position_id/patch-set identity, metadata-only cache reuse, channel-mapping cache invalidation.

**Execution:** deterministic serial/parallel/resume, no missing/failed measurement treated as biology, exact manifest schema hash, no silent fallback or imputation, actionable errors with paths and identity.

## 8. Work tracking and change control

- Keep RFC #1 as the architectural decision thread; this document is the detailed implementation roadmap.
- Before each stage, open scoped implementation issues in the owning repositories with fixed-SHA evidence, precise acceptance tests and migration/compatibility expectations. Do not open implementation PRs before the first tags.
- Record each decision in an ADR and update fixtures first when a normative behavior changes.
- Do not silently change a published schema field or reinterpret an existing ID; use explicit version/migration rules.
- Stage completion requires code/tests review and runtime verification. Static inspection alone cannot establish numerical parity, performance, or scientific reproducibility.

## 9. Deferred work

Not planned (owner, 19 December 2026; §0): the optional LabChronicle import/prefill, image-based channel anomaly detection and harmonized OME-TIFF/OME-Zarr export once listed here.

3-D mask and plane semantics are ADR 0010's (volume label masks, one 3-D object per FOV, mask, time point and value; explicit Z planes); 3-D measurement by a consumer is that consumer's own reviewed change. **3-D: volumes are described and handed off by [ADR 0010](adr/0010-experiment-v1-volumes.md)** (owner decisions of 23-26 November 2026): the resolver refuses a whole volume unless a consumer declares `volume_support`, and serves planes of a volume only for explicitly requested Z indices; histograms, normalization and QC are not computed for volumes; fiberfeatures takes volumes (`volume_support = "volumes"`, ADR 0010 VZ36), the 3-D optical-flow brick will, and MorphoFeature refuses every volume (ADR 0009 P-2).
