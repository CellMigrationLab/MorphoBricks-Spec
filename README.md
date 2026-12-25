# MorphoBricks-Spec

The shared rulebook of MorphoBricks: the decisions and contracts that several bricks depend
on, written down once so that every tool reads an experiment the same way. Its main piece is
the **experiment description**, a small file called `morphobricks.toml` that says what your
imaging experiment is: which conditions you compared, which biological repeats belong together,
what each channel is, and what each mask means. This repository holds the text, the test files
and the audit tools. There is no package to install; the tools' own tests need `pyarrow` (one
module, `pip install -r tools/requirements.txt`).

## The problem it solves

Every MorphoBricks tool needs the same facts about your experiment. Which folder is the
control? Is `rep1` under `CTRL` the same day's work as `experiment_23` under `DrugA`? Is
channel 2 the collagen stain in every image, or only in some? Is this mask a set of numbered
cells, or just "inside or outside"?

Before, those answers lived in several places: a design CSV, channel names typed into each
brick, mask kinds in a manifest. Each tool asked again, or guessed. A guess about a channel or
a repeat is the kind of mistake that is invisible in the output and wrong in the statistics.

The experiment description fixes this. You answer the questions once, in the preprocessing
notebook. The answers are saved as `morphobricks.toml` next to your results. Today the
preprocessing brick reads that file; the other bricks will read it too as they reach Stage 2
(see [Status and roadmap](#status-and-roadmap)). Nothing is inferred from file names, pixel
values or header spelling: what the file does not say, no tool assumes.

## Who it is for

- **Biologists and image analysts** who run the MorphoBricks notebooks. You will meet the
  file as a set of questions in the preprocessing notebook, and you rarely need to open it.
- **Collaborators** who want to know what a MorphoBricks result was computed from. The file is
  short and readable; the example below shows all of it.
- **Developers of a brick**, who need the exact rules. Those are in the normative documents
  linked further down.

## What you actually touch

The preprocessing notebook ([morphobricks-preprocessing](https://github.com/CellMigrationLab/morphobricks-preprocessing))
checks your experiment folder, shows a picture of each image folder, and asks:

1. what each folder is (condition, biological repeat, technical repeat), with short names
   that never change once saved;
2. which condition each treatment is compared against;
3. what was imaged in each channel, tagged per acquisition with the header name as evidence;
4. whether each mask is a set of separate numbered objects, a region, or groups such as the
   mitochondria of each cell;
5. whether the folders of one biological repeat were prepared and imaged the same way.

*Check and save* restates your answers in sentences and writes `morphobricks.toml` to the
output folder. From then on, the run and every later brick read that file. When you add images
or a new repeat, the notebook compares the folder with the saved file and asks only about what
changed. Nothing is renamed, renumbered or paired on your behalf.

## An example

A two-condition experiment, one biological repeat, two channels, one mask. This is the whole
file.

```toml
schema = "morphobricks-experiment"
schema_version = 1

[conditions.CTRL]
source_folder = "CTRL"
display_name = "Control"

[conditions.TGFb]
source_folder = "TGFb"
display_name = "TGF-beta"
reference = "CTRL"

[channels.DNA]
display_name = "DAPI"
header_names = ["DAPI"]

[channels.COL1]
display_name = "Collagen I (CNA35)"
header_names = ["CNA35"]

[repeats.Day1]
confirmed = true
confirmed_on = "2026-11-06"

[repeats.Day1.members.CTRL]
source_repeat = "rep1"
image_count = 12

[repeats.Day1.members.CTRL.technical_repeats.single]
source_folder = "single"
channels = ["DNA", "COL1"]

[repeats.Day1.members.TGFb]
source_repeat = "experiment_23"
image_count = 11

[repeats.Day1.members.TGFb.technical_repeats.single]
source_folder = "single"
channels = ["DNA", "COL1"]

[masks.Cells]
source_type = "cells"
representation = "instances"
source_channels = ["DNA"]

[used_ids]
conditions = ["CTRL", "TGFb"]
channels = ["COL1", "DNA"]
repeats = ["Day1"]
technical_repeats = ["single"]
```

What each block says:

- **`schema`, `schema_version`.** Which rules the file follows. A reader that does not know
  version 1 refuses the file instead of guessing.
- **`[conditions.CTRL]`, `[conditions.TGFb]`.** Two conditions. The key (`CTRL`) is the short
  name every tool uses; `source_folder` is the folder on disk; `display_name` is what plots and
  reports show. `reference = "CTRL"` says TGF-beta is compared against the control. That is
  the only statistical statement in the file; which tests to run is decided later, in
  MorphoCoverage.
- **`[channels.DNA]`, `[channels.COL1]`.** The two stains, with the name each has in the image
  headers. A header name is evidence that you confirmed, never a match made by the software:
  `cna35` would not match `CNA35`.
- **`[repeats.Day1]`.** One biological repeat. `confirmed_on` is the day you answered "yes,
  these were prepared and imaged the same way"; it is your date, never the clock's.
- **`members.CTRL`, `members.TGFb`.** Which folder of each condition belongs to Day1. Here the
  control folder is `rep1` and the treated folder is `experiment_23`: different names, same
  biological repeat, paired by you. `image_count` records how many images you confirmed.
- **`technical_repeats.single`.** Each member has one acquisition. `single` means "no
  technical-repeat folder level". `channels = ["DNA", "COL1"]` says, in order, what channel 0
  and channel 1 of those images are. An acquisition with another order gets its own list.
- **`[masks.Cells]`.** One mask type, found in the folder `cells`. `instances` means each cell
  has its own number, so it can be used as an object set; a `binary` mask is a region and
  cannot. A third kind, `parent_labels`, gives each group one number whose pixels can be in
  several pieces (the mitochondria of one cell); a brick that declares support for it reads the
  groups, any other brick uses it as a plain area and says so. `source_channels` records that it
  was segmented from the DNA channel.
- **`[used_ids]`.** Every short name ever saved. A name that is removed stays here and is never
  given to something else, so old results can never be confused with new ones.

Once the bricks read this file (Stage 2, below), fiberfeatures measures collagen organization
in the `COL1` channel inside the `Cells` objects, and MorphoCoverage compares `TGFb` with `CTRL`
across the repeats you paired. Neither tool has to be told again which channel or which folder
is which.

The example is checked by the reference validator
(`python -I tools/audit/refval.py check morphobricks.toml`, no errors, no warnings) and
follows the fixtures [`v03`](fixtures/valid/v03_paired_different_folder_names.toml) and
[`v07`](fixtures/valid/v07_instance_masks.toml).

## Where it fits among the bricks

MorphoBricks is a set of small tools, each with one job. The experiment description is written
by the first one and read by the others.

| Brick | What it does | Relation to the description |
|---|---|---|
| [morphobricks-preprocessing](https://github.com/CellMigrationLab/morphobricks-preprocessing) | Reads the experiment folder, checks headers and axes, computes per-plane histograms, writes the run folder that every other brick reads | Asks the questions and writes `morphobricks.toml`; the only program that parses it |
| [morphobricks-normalization](https://github.com/CellMigrationLab/morphobricks-normalization) | The normalization methods and the histogram table format, as a library | Pools statistics by biological repeat |
| [CellPatcher](https://github.com/CellMigrationLab/CellPatcher) | Cell, random, grid and whole-field patches from a preprocessing run | Selects channels and masks by name |
| [MorphoFeature](https://github.com/CellMigrationLab/MorphoFeature) | Runs several feature bricks over one run and writes standard feature tables | Resolves channel and mask names per image, refuses what the description does not cover |
| [MorphoObjects](https://github.com/CellMigrationLab/MorphoObjects) | Per-object shape and single-channel intensity features | Receives named channels and object sets through MorphoFeature |
| [MorphoRelate](https://github.com/CellMigrationLab/MorphoRelate) | Relationships between channels, compartments and segmented structures | Receives named channels and mask roles |
| [MorphoEmbed](https://github.com/CellMigrationLab/MorphoEmbed) | Learned embeddings of object crops with pinned encoders | Fits its normalization per biological repeat, never per technical repeat |
| [fiberfeatures](https://github.com/CellMigrationLab/fiberfeatures) | Fiber and ECM organization at several scales | Measures channels by name, grouped by repeat |
| [MorphoCoverage](https://github.com/CellMigrationLab/MorphoCoverage) | Did you image enough fields, and do the conditions differ | Takes conditions, references and repeat pairing from the description |

Today the bricks read channel names and repeat labels from a v0.4 preprocessing run. The
third column describes what each brick takes from the description once Stage 2 (below) is
done; the roles themselves are from each brick's own README.

The file deliberately leaves things out: pixel sizes stay in `calibration.csv`, the list of
image files and their fingerprints stay in the run manifest, and which features to compute or
which statistics to run belong to the brick you ask. See
[experiment-v1 §1](docs/experiment-v1.md#1-scope).

## Status and roadmap

The work is staged; each stage has a gate that is declared only after the tests exist and run.

| Stage | What | Where it stands |
|---|---|---|
| 0: Specification | Decisions ([ADR 0001](docs/adr/0001-experiment-description-v1.md)), the normative text, 213 fixtures, a reference validator, a conformance plan | **Done** (6 to 9 November 2026). Validator: 0 mismatches |
| 1: Preprocessing writes and reads the file | Notebook questions, `describe` command, strict reader, reconciliation when folders change, `RunInputs` with canonical IDs, the derived `experiment_design.csv` | Implemented on the preprocessing `main` branch; ships as **v0.5.0**. Gate G1 is declared once every fixture and scenario of the [conformance plan](docs/conformance-plan.md) runs on the release candidate |
| 2: The bricks | MorphoFeature, MorphoRelate, fiberfeatures, MorphoObjects, MorphoEmbed, MorphoCoverage and CellPatcher take channel, mask and repeat identities from `RunInputs` instead of raw labels | Design decisions recorded (ADR 0001, 8 November 2026); the architecture decided on 10 November 2026 ([ADR 0002](docs/adr/0002-shared-request-resolver.md): one shared request resolver in preprocessing, both routes kept); a draft resolver in preprocessing; not implemented in the bricks |
| 3: Mixed layouts | Acquisitions with different channel sets or orders processed in one experiment | Started (owner decision of 11 November 2026, roadmap S3.3): preprocessing processes different channel lists of one image type, checked per unit. A described run whose acquisitions have different image types (RGB beside channel images) is still refused (`R_HETEROGENEOUS_LAYOUT_NOT_ENABLED`). Gate G3, a verification gate on the released set, was declared by the owner on 17 November 2026 ([roadmap](docs/roadmap.md)) |
| 4: Masks and progressive processing | Mask authoring (S4.1), progressive processing (S4.2) | Not started; S4.2 is ecosystem goal 5, S4.1 is kept beyond the goals; the cross-brick regression (S4.3, G4) is not planned (owner, 19 December 2026) |

The ecosystem's seven goals (owner, 19 December 2026), their order across the repositories and
where each stands are [roadmap §0](docs/roadmap.md#0-ecosystem-goals-owner-19-december-2026); each
brick's own roadmap links there. The detailed plan, with gates and acceptance tests, is [docs/roadmap.md](docs/roadmap.md).
The Stage 1 and Stage 2 rows above describe November 2026; the bricks have consumed the resolver
since the release waves of November and December 2026.
The architectural discussion is
[RFC #1](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/1).

## For developers

The documents below include normative material and explicitly labelled proposals. Read the relevant accepted rules when you write or change a reader, a
writer or a brick that consumes the description.

### Documents

- [Experiment description v1](docs/experiment-v1.md): the schema, every field and type, the
  identity rules, the error catalogue (`E_*` for the file, `R_*` for preprocessing, `A_*` for
  the analysis layer), canonical serialization, reconciliation and the derived CSV.
- [Decision register](docs/register/README.md): the single table of rules in force; the ADRs below
  are the frozen archive of reasons.
- [ADR 0001](docs/adr/0001-experiment-description-v1.md): the owner's decisions, recorded
  verbatim, with the alternatives that were rejected and why. Amended by ADRs 0005, 0006, 0008 and 0010.
- [ADR 0002](docs/adr/0002-shared-request-resolver.md) (**accepted** 10 November 2026): one shared request resolver in
  preprocessing, both routes (direct and through MorphoFeature) kept; resolver contract versions 2, 3 and 5 (version 4
  was never released, ADR 0010 VZ37). On [15 December 2026](docs/adr/0002-shared-request-resolver.md#provider-manifests-a-device-parameter-that-contradicts-devices-owner-decision-of-15-december-2026):
  a provider manifest whose `device` parameter contradicts its `devices` is refused at discovery. Bounded on 13 December 2026
  ([#125](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/125)): run-manifest versions 5 and later
  stay readable; versions 1–4 are refused (amended 25 December 2026: only the current run-manifest version is read).
- [ADR 0003](docs/adr/0003-plane-histograms-v5.md) (**accepted** 10 November 2026; **superseded in part** by ADR 0008):
  `plane_histograms.csv` schema version 5, by canonical channel ID.
- **Rule IDs** (RE, BM, VZ, G, T, I, ...) are local to their ADR, and some letters are reused (ADR 0014's gates G1-G15 are
  not the stage gates G1-G3). Cite a rule with its ADR: "ADR 0007 A7", "ADR 0014 G4".
- [Conformance plan](docs/conformance-plan.md): how preprocessing turns the fixtures into
  executable tests, the physical scenarios P01 to P35, and the exit criteria of gate G1.
- [Roadmap](docs/roadmap.md).
- [Calibration decisions of 2 November 2026](docs/decisions/calibration-decisions-2026-11-02.md):
  how the bricks apply pixel calibration (imported unchanged from MorphoFeature, #73).
- [The `experiment` block of `coverage.json` schema 3](docs/coverage-experiment-block.md): written
  by MorphoFeature, read by MorphoCoverage (imported unchanged from MorphoFeature, #73).
- [One route for every image size and type](docs/design/one-route.md): **proposed, not
  normative**. The whole-slide, multithreaded, bridge-compatible design (umbrella #2), with its
  acceptance gates.
- [ADR 0004](docs/adr/0004-execution-windows.md) (**accepted**, 14 November 2026): execution windows,
  typed coordinates and the patch catalogue, the first slice of the one-route design; reference
  conversions in `tools/execution_frames.py`. An
  [owner note of 13 December 2026](docs/adr/0004-execution-windows.md#owner-note-of-13-december-2026-aperio-svs-slides-read-the-baseline-series-only):
  for Aperio SVS slides, bricks read pixels only from the Baseline series; the Thumbnail, Label and Macro images are
  never decoded. An
  [EW7 note](docs/adr/0004-execution-windows.md#ew7-note-percentiles-inside-a-region-mask-accepted-15-december-2026)
  (**accepted** 15 December 2026, implemented in
  [fiberfeatures PR #334](https://github.com/CellMigrationLab/fiberfeatures/pull/334)): on `patch_window` with a
  region mask, percentiles are taken from the patch interior inside the mask.
- [ADR 0005](docs/adr/0005-binary-masks.md) (**accepted** 15 November 2026, implemented for resolver v3):
  one policy for binary masks: 8-connected and fixed, one labeller in preprocessing with one
  recorded conversion, one region checker, `empty_region` for an empty region, and the PR order per brick;
  amends experiment-v1 §4.5, §4.5b and §8 (a `binary` file holds values in {0, v} for one positive v).
  An [amendment of 12 December 2026](docs/adr/0005-binary-masks.md#amendment-of-12-december-2026-accepted-13-december-2026-a-tiled-exact-route-for-derived-region-masks-bm15)
  is **accepted** (13 December 2026, not yet implemented; preprocessing roadmap B4): a tiled route for the H&E tissue mask (BM15) on whole slides, byte-identical to the
  whole-plane route or refused, reading only through execution windows; rule identity and lineage unchanged.
  Amended on [15 December 2026](docs/adr/0005-binary-masks.md#owner-note-of-15-december-2026-the-purpose-of-a-bm15-line): BM15's
  lineage line ends with `purpose`; a mask type with older lines is refused and rebuilt, never migrated.
- [ADR 0006](docs/adr/0006-fast-channel-layout.md) (**accepted** 20 November 2026; owner decisions of 16 November 2026):
  fast mode, the default for a new description: one ordered channel list stated once for the
  experiment (`channel_layout`), materialised in every unit with `channels_from`; matching headers are
  trusted, and every contradicting image is listed before any pixel read
  (`R_FAST_LAYOUT_CONTRADICTION`). Amends experiment-v1 §4.3a, §4.4, §6-§10.
- [ADR 0007](docs/adr/0007-run-folder-entry.md) (**accepted** 30 November 2026, with its revision of that day; owner request of 16 November 2026):
  one entry per brick on a validated run folder (`<brick>.run_folder`, `<brick> run <run_folder>`, a
  notebook card), the `RUN_FOLDER_*` and `ENTRY_*` refusals, defaults only where the Spec defines
  one, fixed output names and reuse by identity; the per-brick inventory is
  [`docs/design/run-folder-entry-inventory.md`](docs/design/run-folder-entry-inventory.md). Amended on
  [4 December 2026](docs/adr/0007-run-folder-entry.md#amendment-of-4-december-2026-the-code-identity-in-v0101)
  (preprocessing v0.10.1): the installers `pip`, `setuptools` and `wheel` are not libraries of the code identity,
  so an output written in a conda environment is reused; an uncertain first run warns; the fix names the library.
  Corrected on 13 December 2026 ([#127](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/127)): a run
  report of another version is `RUN_FOLDER_VERSION` from preprocessing v0.10.0.
- [ADR 0008](docs/adr/0008-plane-histograms-v6.md) (**accepted**, owner decision of 19 November 2026):
  plane histograms schema version 6 as a Parquet table, `plane_histograms.parquet`: exact bins
  kept, one row per plane, the per-bin columns replaced by two list columns per channel (non-zero
  bin indices and their counts), absent = null and measured-empty = `[]`, identity by a content
  digest of the decoded table; `pyarrow>=18` required, with a release gate across `pyarrow` versions; golden tables in
  [`tools/plane_histograms_v6/`](tools/plane_histograms_v6/README.md).
- [ADR 0009](docs/adr/0009-consumer-manifest.md) (**accepted** 3 December 2026; owner decisions of 24 and 26 November 2026, answers of 30 November): a consumer manifest (`morphobricks_consumer.toml`) in which the next app declares the image dimensions (and, after ADR 0010, the calibration) it allows, checked by preprocessing in two phases before channel tagging and again before `describe` and `run` publish; absorbs preprocessing #438.
- [ADR 0010](docs/adr/0010-experiment-v1-volumes.md) (**accepted** 3 December 2026; owner decisions of 23, 24 and 26 November and 2 December 2026, preprocessing#438): the experiment-v1 amendment that lets Z-stacks (volumes) be described and handed off without projection; volume masks accepted, a mix of volumes and planes warned, an unknown calibration of any axis recorded as `W_AXIS_UNCALIBRATED` (never guessed, never blocking preprocessing; a consumer that declares the need refuses), and plane requests on a volume served only for explicitly named Z indices; prerequisite P-1 of ADR 0009, offered for acceptance after it. VC15's scope stated on 13 December 2026 ([#126](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/126)): it holds for every run-manifest version after 6; `ignored_masks` (v0.10.1) is version 6's one recorded exception.
- [ADR 0011](docs/adr/0011-brick-settings.md) (**accepted**, owner decision of 29 November 2026):
  one way to read, edit, save and pass settings, the same for a brick alone and through
  MorphoFeature. A TOML defaults file per brick (`[<section>.<key>]` with `default`, `unit`, `help`),
  plain settings files merged onto it, `request_parameters` for each request, and the reference
  module [`tools/brick_settings.py`](tools/brick_settings.py) vendored byte for byte by every brick.
- [ADR 0012](docs/adr/0012-run-level-fits-and-patch-sets.md) (**accepted** 30 November 2026, owner decision D2 of that day):
  the run-level scaling fit and the biological-repeat groups move to preprocessing (`fit_scaling`,
  `RunInputs.repeat_groups`; normalization stays a pure library), the crop extent and patch-set cutting to
  CellPatcher, the border rule (`border_labels`, `keep_border_objects` default `false`) to preprocessing;
  MorphoFeature keeps orchestration; each move gated by byte-identical outputs. Owner answers of 30 November 2026 recorded. Its companion is the
  [revision of ADR 0007 of 30 November 2026](docs/adr/0007-run-folder-entry.md#revision-of-30-november-2026)
  (**accepted**): every analysis brick gets its own entry, ADR 0007's choices become ADR 0011's settings, one
  release wave.
- [ADR 0013](docs/adr/0013-one-entry-settings-section.md) (**accepted**, owner decision of 6 December 2026; effective
  at each brick's next minor after v0.10.0): each brick's entry-only settings in one section with a fixed name, `[entry]`, in every brick,
  replacing the per-brick sections v0.10.0 ships with (recorded, with the rest of what the wave built, in the
  amendments of 2 December 2026 to [ADR 0007](docs/adr/0007-run-folder-entry.md#amendment-of-2-december-2026-as-built-in-v0100)
  and [ADR 0011](docs/adr/0011-brick-settings.md#amendment-of-2-december-2026-as-built-in-v0100)). The owner answered
  its two questions on 2 December 2026: the section is `[entry]`, and shared keys (`channel_ids`, `device`,
  `keep_border_objects`) go in `[common]`.
- [ADR 0014](docs/adr/0014-single-route.md) (**accepted**, owner decision of 5 December 2026): one core per brick, one
  orchestration per task, thin routes. Math (formulas, edge rules, constants) implemented once, faster variants tested
  against it; the Python API, CLI and notebooks run the same steps with the same defaults; a route-equivalence test,
  ten mechanical gates G1-G10 in CI
  (shrink-only baselines, a register of canonical math, primitive-call, duplicate, constants, fast-variant, layer,
  thin-wrapper and route-equivalence gates); shared math exported by its owning brick instead of copied.
  Amendment S9 (**accepted**, owner decision of 5 December 2026): the gates are one tool, [`tools/gates/`](tools/gates/README.md),
  vendored into every brick with its own pin by [`tools/vendor_gates.py`](tools/vendor_gates.py); each brick keeps
  only its register, its baseline and its route tests. The same folder holds the shared route-equivalence
  comparison, fast-variant check, notebook runner and `code_rules.py`.
  Amendment S10 (**accepted**, owner decision of 6 December 2026): four more gates, G11 entry defaults from ADR 0007's
  closed list, G12 shared settings (`device`, `keep_border_objects`, `channel_ids`) in `[common]` with their
  constraints, G13 refusal codes from the catalogue, G14 route tests that compare through `equivalence`.
- [ADR 0015](docs/adr/0015-inspection-outputs-and-generated-masks.md) (**accepted**, owner decision of 6 December
  2026): the shared orchestration writes inspection thumbnails of what the run read, transformed and measured
  (`<output>/inspection/`, compared across routes, against a declared inventory, with one rendering owner), one
  `[common] inspection` setting (`thumbnails`, the Spec default, `none`, `full`), a segmentation used for measurement is
  a registered, compressed, full-resolution mask with a `purpose`, read only after declaration (BM15, whose lineage line gains `purpose`; a converted mask, BM12, records none), and one
  order for choosing it (`ENTRY_MASK_OTHER_RULE`); inspection files are auxiliary and outside identity (ADR 0007 RE7
  amended), preprocessing owns the rendering, 8-bit PNG ≤ 1024 px.

- [ADR 0016](docs/adr/0016-federated-documentation.md) (**proposed**, 8 December 2026): source-owned user documentation, a shared hub in MorphoFeature, standalone and agentic analysis, a compact essential reading path, initial README and entry-guide gates, and a future federated website. Companion: [documentation standard](docs/documentation-standard.md). The draft gates are not active on every pull request; from 15 December 2026 (owner decision, S11) a brick's version is not tagged while D1 or D2 fails.

- [ADR 0017](docs/adr/0017-unpaired-design.md) (**accepted** 15 December 2026, not yet implemented): a declared
  unpaired design in MorphoCoverage (`design = "paired" | "unpaired"`, default `"paired"`, never inferred), Welch's
  t-test on the biological-repeat means with n = the repeats on each side, the exploratory screen still run and
  labelled exploratory; no change to `morphobricks.toml`.

- [ADR 0018](docs/adr/0018-graph-checks.md) (**accepted**, owner decision of 22 December 2026): which findings of the call graph become checks. One new
  gate (a private import between bricks), two warnings and one report; the warnings are built first, and nothing blocks until the gate is adopted.
  Beside it, report only: [times on the call graph](docs/gr/TIMED-CALLS-2026-12-23.md) show what a brick calculates twice, and where its time goes.

### Fixtures and goldens

[`fixtures/`](fixtures/README.md) holds 43 valid files, 150 invalid ones (each with the exact
set of error codes a reader must report), 20 transitions (a valid file checked against the
published file it replaces), golden `experiment_design.csv` outputs and 37 goldens for the
records file. A reader pins this repository by commit SHA and must accept or refuse every file
exactly as listed. Fixtures change first: a normative change lands here as text plus fixtures
(plus a new `schema_version` when the meaning of a field changes), then preprocessing updates
its pin.

### Reference validator

```bash
python -I tools/audit/refval.py fixtures .          # the whole catalogue
python -I tools/audit/refval.py check FILE [--json]  # one file
python -I tools/audit/refval.py transition OLD NEW   # one publication step
```

The first command prints `mismatches: 0` on a clean tree. [`tools/audit/`](tools/audit/README.md)
also holds the matrix audit (synthetic datasets run through every brick) and its recorded
results. These are audit tools: no brick may import them, and the one reference reader is
preprocessing.

### Proposing a change

Open an issue or a pull request that changes the normative text **and** the fixtures together,
and record the decision in an ADR ([ADR 0001](docs/adr/0001-experiment-description-v1.md) is
the model) with the rejected alternative and the fixtures that show it. A change that alters what an
existing field means needs a new `schema_version`; readers refuse versions they do not know.
Run `python -I tools/audit/refval.py fixtures .` before you push.

### Audits

Dated evidence, not current status: the [feasibility audit](docs/audits/rfc1-feasibility-2026-11-05.md)
(its addendum wins where they differ), the [consumer audit](docs/audits/s01-consumer-audit-2026-11-06.md),
the [LabChronicle lessons](docs/audits/labchronicle-lessons-2026-11-06.md) and the
[matrix audit](docs/audits/matrix-audit-2026-11-07.md), reproducible with the audit tools.

## Licence

MIT — see [LICENSE](LICENSE). The bricks vendor this repository's `tools/` and `fixtures/` under the same licence.
