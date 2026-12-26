# ADR 0014: one core per brick, one orchestration, thin routes

- **Status:** **Accepted** (owner decision of 5 December 2026), after the gates were made mechanical
  ([S7](#s7-gates)). Requested by the owner on 5 December 2026 after an audit of MorphoCoverage against the owner's
  standard (quoted in [Context](#context)). **Effective for new code at once.** Existing code migrates brick by brick
  ([Migration](#migration)); until a brick's gates are in place, its `AGENTS.md` records which gates are still missing.
  **Amendment S9 of 5 December 2026: accepted (owner decision of 5 December 2026), requested by the owner the same day: [S9](#s9-one-gate-tool-shared-by-every-brick).**
  The gates G1-G10 are implemented once, in this Spec (`tools/gates/`), and vendored into every brick as a pinned
  copy, instead of each brick writing its own. Requested after a review found two independent implementations
  (preprocessing PRs #631 and #632, fiberfeatures branch `claude/sleepy-keller-etp4ba`) that already disagreed on G4,
  G6, G8 and on the register and baseline formats. Extended the same day at the owner's request with four shared
  helpers in the same folder: the route-equivalence comparison, the fast-variant check, `code_rules.py` and the
  notebook runner.
  **Amendment S10 of 6 December 2026: accepted (owner decision of 6 December 2026): [S10](#s10-four-more-gates).** Four
  more gates (G11-G14), revised after the external audit of 6 December 2026 (PR #97, §4), implemented in
  `tools/gates/entry_gates.py` and enforced like G1-G10; each brick baselines what it holds at its next re-pin.
  **Amendment of 7 December 2026 (owner decision 26 of 7 December 2026; Spec issue #105 and ledger row L36):**
  G6 compares a literal's type as well as its value (an `int` never restates a `float` constant) and no longer scans
  a widget's `step`; an `Owner-decision:` trailer admits only the items it names in backticks (G2); an `_at` record
  key is volatile only when it names an event of the run (G10). Bricks re-pin the tool (S9).
  **Amendment S11 of 22 December 2026: accepted (owner decision of 22 December 2026, [ADR 0018](0018-graph-checks.md)):
  [S11](#s11-one-more-gate-private-names-of-other-bricks).** One more gate, G15, in `tools/gates/cross_brick.py`; each
  brick baselines what it holds at its next re-pin.
- **Applies to:** every brick (CellPatcher, MorphoObjects, MorphoEmbed, MorphoRelate, fiberfeatures, MorphoCoverage,
  MorphoFeature, preprocessing, normalization).
- **Complements:** [ADR 0002](0002-shared-request-resolver.md) AR2 and AR4 (two routes kept; cross-route conformance between
  a brick's direct route and the MorphoFeature route) and [ADR 0007](0007-run-folder-entry.md) RE12 (each entry's output
  equals its own route's). Those rules compare routes **across** bricks. This ADR states the layering **inside** a brick,
  which no ADR covers today. No fixture, golden or validator changes.
- **Base:** MorphoBricks-Spec `main` `5aad8d3`.

## Context

The owner's standard for every brick (5 December 2026):

1. A robust Python core of modular functions. The math is computed once and not duplicated.
2. A robust Python orchestration that calls these functions. Orchestrations are not duplicated between routes.
3. The CLI and the notebooks are thin wrappers that call the orchestrations.
4. The steps that process data are the same from a notebook, the CLI and Python.

An audit of MorphoCoverage (`0bf1588`, 5 December 2026) found the core mostly single (`statistics.py`,
`_repeat_statistics.py`) but with exceptions that two routes could turn into different numbers:

| Finding | Kind |
|---|---|
| A "Cohen's d" with an unweighted SD beside the canonical pooled one | Math twice, different formula |
| Three permutation engines for the same \|d\|, each with its own zero-spread and tie rule | Math three times, different edge rules |
| A second copy of the log-scale rule; a second control-normalisation guard; an inline robust SD | Math twice |
| `MIN_REPEATS`, `D_CAP` and α = 0.05 defined in several modules | Constants twice |
| The report written by two functions (entry and guided session), with different archives | Orchestration twice |
| The page's maps built without the repeat pairing the figures use | Orchestration twice, different inputs |
| Detected order and stage columns dropped on the guided route | Routes take different steps |
| The Python API without the scan and data-check refusals the CLI applies | Routes take different steps |
| Notebook cells carrying their own logic | Wrapper not thin |

fiberfeatures had copied MorphoCoverage's statistics (removed on 5 December 2026, −2035 source lines). Neither brick's
review gates caught these, because no rule said where math and orchestration may live.

## Decision

### S1. Three layers in every brick

| Layer | Contains | May not contain |
|---|---|---|
| **Core** | Pure functions: the numerical algorithms, validations and refusals, each in one place, with typed inputs and outputs | File-system walking, settings parsing, printing, progress, plotting choices |
| **Orchestration** | Functions that take a request (settings, paths, tables) and run the core in a fixed order: read, check, compute, record, write | Numerical formulas, statistics, thresholds of its own |
| **Wrappers** | The CLI, notebooks, a GUI or a provider adapter: parse arguments or widgets, call **one** orchestration function, show its result | Data processing, computation, refusals of their own, defaults that differ from the orchestration's |

### S2. Math once

Each formula, statistic, edge rule (zero spread, ties, undefined values) and scientific constant has **one** canonical
implementation. Every other use calls it or imports it. A faster equivalent (vectorised, batched, GPU) is allowed only
when:

- it shares the canonical function's edge rules through a common helper, not a copy; and
- a test compares it to the canonical function on random data and on the edge cases (constant, missing, tied values).

A function that computes a different quantity has a different name; it does not reuse a canonical name ("Cohen's d")
for another formula.

### S3. One orchestration per task

Each task (run on a folder, write a report, fit, export) has **one** orchestration function. Two routes that perform the
same task call it; they do not each write their own version. A route that needs one more step adds it as an option of the
shared function, recorded in its output.

### S4. Same steps, same defaults

The Python API, the CLI and the notebooks run the **same** steps with the **same** defaults: the same checks and
refusals, the same integrity records, the same optional blocks on or off. A route that skips a step does it through an
explicit, recorded option, never through a different default.

### S5. Thin notebooks

A notebook cell sets parameters, calls one orchestration function, or shows a result. Logic needed by a notebook
moves into the package first. *Amended 6 December 2026 (owner decision, audit F24): the text first read "one
orchestration or core function", which contradicted G8 ("a wrapper uses only the public orchestration API"). A cell
imports the package root, orchestration and display modules, never a core (`pure` or `io`) module; G9 refuses such an
import. The package root is the brick's public API and is not resolved further: what it re-exports is the brick's
decision.* A notebook is tested by executing it (or by a test that calls the same functions with the
same parameters).

### S6. Route-equivalence test

Each brick with more than one route keeps a test that runs the same input through each route (Python, CLI and, where it
exists, the guided or notebook route) and requires the outputs to be identical: tables, refusals, records, and
byte-identical reports where the content is deterministic. This is the within-brick counterpart of AR4 and RE12.

### S7. Gates

The gates are mechanical, so they do not depend on review. Each brick meets **every** minimum below. A brick may use
stricter tools, never weaker ones.

**G1. Where the gates run.** Every gate runs in the brick's check command **and** in CI on every pull request, and it
blocks the merge. A gate that cannot run (a missing tool or file) **fails**; it does not skip. A skipped route or
equivalence test counts as a failure in CI.
*Amended 21 Dec 2026 (owner answers of 21 Dec afternoon, text alignment):* where CI cannot run, the venue is
the **local gate**: an independent review, the brick's full test suite run locally at the pull request's head,
and its lint and rules (these gates) run locally. The rules are unchanged: every gate must pass, a gate that
cannot run fails (except a gate inactive until adopted, next note), and a skipped route or equivalence test is a failure.
*Amended 21 Dec 2026, owner answer R16 (21 Dec afternoon (2)):* a gate that is inactive until a brick adopts it (the D1/D2
documentation gates, [ADR 0016](0016-federated-documentation.md) S10) counts as run: it exits 0 with a notice. This is the
only exception to "a gate that cannot run fails". Removing `adopted` is a loosening, which the pull request states.

**G2. Baselines only shrink.** A gate that allows known exceptions reads them from a checked-in baseline:

- each entry names its file, function and a one-line reason;
- the gate compares the baseline with the base branch's (`--check-against origin/main` or equivalent) and refuses any
  new or grown entry;
- raising a baseline, loosening a threshold or disabling a gate needs the owner's recorded decision, quoted in the
  commit as an `Owner-decision:` trailer that **names each item it admits** in backticks: a baseline entry by its
  key, every entry of a baseline the change introduces (a first baseline only) by that baseline's
  path, a register change by the subject the gate prints for it (for example `` Owner-decision: `[[constants]] literal scan turned off: HIGH` decision 26 of
  7 December 2026 ``). An item no trailer names is refused; a trailer that names nothing (free text) admits
  nothing (amendment of 7 December 2026, L36);
- a gate that edits its own baseline in a normal run is refused; regeneration is an explicit command.

*Amended 21 Dec 2026, owner answers C4 (21 Dec midday) and R2 (21 Dec afternoon):* an `Owner-decision:` trailer
is needed only when a change alters a computed result or a refusal. A change that alters neither (a constant,
a route-table row, a gate loosening that changes no computed result or refusal) needs no trailer; the pull
request body states the choice. The gate tool (`tools/gates/gates.py`) follows in its own change; until then
it still asks for the trailer.

**G3. Register of canonical math.** Each brick keeps a machine-readable register (for example MorphoCoverage's
`function_index`) of its canonical math: each formula, statistic, edge rule and scientific constant, with its home
module and the fast variants tied to it. The gates below read it.

**G4. Primitive-call gate.** Clone detectors miss a formula re-derived in different code, as most of the audit's
findings were. So the numerical primitives that implement statistics may be called **only** from the home modules
named in the register:

- the default list is `scipy.stats` tests and distributions, `false_discovery_control`, `ttest_*`, `np.var`/`np.std`
  with `ddof`, `np.median` of absolute deviations, `np.log` of ratios of means, permutation draws (`rng.permutation`,
  `rng.random` used as permutation keys) and bootstrap draws (`rng.choice`, `rng.integers` used as resampling indices);
- each brick extends the list with its own primitives;
- a call elsewhere is refused unless it is in the baseline (G2).

**G5. Duplicate gate.** The function bodies are parsed (AST), and identifiers and literals are normalised. Any pair of
bodies of 6 statements or more that are equal after normalisation, or whose token similarity is 0.85 or more, is
refused unless it is in the baseline. A text clone detector (for example jscpd, minimum 50 tokens) runs as well over
the code and the notebooks.

**G6. Constants gate.** Each scientific constant (α, minimum repeats, effect caps, permutation counts, tolerances) is
assigned once, in its home module. The gate reads the AST, not the text. It refuses:

- a second assignment of a registered constant's name;
- a function default, comparison or keyword argument whose literal equals a registered constant's value, of the same
  type, in a module that does not import that constant. An `int` literal never matches a `float` constant, nor the
  reverse: `len(groups) < 2` is not a copy of `HIGH = 2.0` (amendment of 7 December 2026, Spec issue #105). The
  register states the type the home module assigns (`value = 2.0`, not `value = 2`, for `HIGH = 2.0`).

Strings, comments, plot geometry and a widget's `step` are not scanned.

**G7. Fast-variant gate.** Every fast variant in the register names its canonical function. The gate refuses a variant
unless a test calls both, on random data and on the edge cases of S2: constant, missing and tied values.

**G8. Layer gate.** Import contracts (for example `import-linter`) refuse:

- core importing orchestration or wrappers;
- orchestration importing wrappers;
- wrappers importing a private module (`_name`) or a core module directly.

A wrapper uses only the public orchestration API.

**G9. Thin-wrapper gate.** For each CLI command and notebook code cell, the AST is checked. The gate refuses:

- `def`, `class` or `lambda`;
- loops or comprehensions over data;
- imports other than the brick's public API, the standard library and the display helpers listed in the brick's
  `AGENTS.md`;
- numerical calls (G4's list, plus `numpy`, `pandas` or `scipy` computations other than display);
- a CLI command body of more than 25 statements, or a notebook cell of more than 15 lines.

Every notebook is also executed in CI.

**G10. Route-equivalence gate.** The S6 test runs:

- on the Spec fixtures and on one input that each declared refusal is expected to reject;
- for every route the brick documents.

It compares the tables (values, dtypes, missingness), the refusal codes, the records (settings, input identity) and the
report files byte for byte, after removing only the fields listed as volatile (timestamps, durations, absolute paths).
A timestamp is the run's own (`written_at`, `started_at`; a date with a time of day); a time of the data
(`acquired_at`) or a date alone is compared.
A new route without its row in this test is refused.

A brick documents its gate commands and its register in its `AGENTS.md`.

**What the gates do not catch.** Two formulas that compute the same quantity with different primitives (for example a
hand-written sum of squares instead of `np.var`) can pass G4 and G5. Review still checks new math against the register,
and the S6 test catches such a copy only when the two routes reach it.

### S8. Cross-brick reuse

When two bricks need the same math, the owning brick exports it as a public function and the other depends on it
(as fiberfeatures depends on MorphoCoverage's `feature_discovery`), rather than copying it. The owning brick is the one
whose scientific scope the math belongs to; a new public function follows that brick's API-change rules.

### S9. One gate tool, shared by every brick

*Amendment of 5 December 2026, **accepted** (owner decision of 5 December 2026).* S2 applied to the gates themselves: a gate is a rule, and a rule
implemented twice drifts. Two bricks had already implemented G4-G9 separately, and the two disagreed (the log of
any ratio against the log of a ratio of means in G4; aliased imports followed or not; homes per primitive or per
module; incompatible register and baseline files). A brick passing "G4" would not have meant the same thing in
two bricks.

- **One implementation, in this Spec.** The gates G1-G10 are implemented once, in
  [`tools/gates/`](../../tools/gates/README.md) (`scan.py`: the scanners of G4, G5, G6, G8, G9; `gates.py`: G3,
  G7, G10, the baseline rules of G2 and the failure rules of G1). Standard library only. The Spec's own tests
  ([`tools/test_gates.py`](../../tools/test_gates.py)) hold, for each gate, a case it must refuse and a case it
  must accept.
- **Vendored, never edited.** Each brick holds a byte-identical copy in `tools/gates/`, written by
  [`tools/vendor_gates.py`](../../tools/vendor_gates.py) with its pin in `tools/gates.PIN` (the Spec commit and the
  folder's git tree ID), as the fixtures (`vendor.py`) and the settings module (`vendor_settings.py`) are. The
  brick's offline test ([template](../../tools/brick_templates/test_gates_pin.py)) and
  `vendor_gates.py --check` in CI fail on any changed byte. The pin is its own: re-pinning the gates never forces a
  fixture or settings re-pin.
- **What stays in the brick.** Only what is the brick's own: the register `tools/gates_register.toml` (G3, and
  the gates' configuration: package, wrappers, commands, routes, refusals, notebooks); the baseline
  `tools/gates_baseline.json` (G2); the layer of each module in `pyproject.toml` (the `code_rules.py` layers, read
  by G8); and the route-equivalence and fast-variant tests themselves (S6, S2), since only the brick can run its
  routes and its functions. Those tests use the shared helpers below; the brick's own `tools/code_rules.py` and its
  own output-comparison, fast-variant and notebook-running code go. The formats are those of
  `tools/gates/README.md`, the same in every brick.
- **Stricter, never weaker.** A brick tightens a threshold in the register's `[limits]`; the tool fails on a value
  weaker than S7's (G1). A brick that wants a check S7 does not require adds it in its own tools, beside the copy,
  never in it. A check every brick needs goes to the Spec.
- **A defect is fixed in the Spec.** A brick that finds a gate defect opens a Spec issue; the fix lands in the
  Spec with a refuse-and-accept test, then bricks re-pin. A re-pin whose stricter gate finds existing code is the
  one case where a baseline may grow without a new owner decision: the re-pin's commit quotes the Spec commit and
  the Spec pull request that changed the gate, whose merge was the owner's decision.
- **G1 made mechanical for skips.** `gates.py --test-report <JUnit XML>` fails when a test the gates rely on (each
  route row, each refusal, each fast variant's test) is skipped, failed or absent from the run, so "a skipped
  route or equivalence test counts as a failure in CI" no longer depends on review.
- **Baseline entries** are keyed without line numbers and record the gate, file, function, what, size and a
  one-line reason (G2). `--lower-baseline` only lowers; `--write-baseline --reason` is the explicit regeneration,
  and `--check-against` still refuses every new or grown entry (this baseline and the brick's other baselines,
  such as `code_rules_baseline.json`) and every loosening of the register against the base (a raised limit, a
  new primitive home, a dropped constant, route, refusal, baseline or wrapper rule). The owner's recorded
  decision is quoted in the commit as an `Owner-decision: ...` trailer that names, in backticks, each item it
  admits (G2); each admitted item is printed with the decision.

**The shared helpers (owner request of 5 December 2026).** The same reasoning applies to checks each brick had
written for itself; they are vendored with the gates, in the same folder and under the same pin:

1. **The S6/G10 output comparison** ([`tools/gates/equivalence.py`](../../tools/gates/equivalence.py)). G10 defines
   what "identical" means; each route test had carried its own scrubbing and comparison (preprocessing's `_scrub`
   and `VOLATILE`, CellPatcher's `_same_run_config`, MorphoRelate's and fiberfeatures' frame checks). Now one
   definition: tables with the same columns, dtypes, index and missing cells and bit-identical values (CSV read as
   text, so no type inference hides a difference); records equal after removing only the volatile keys the brick
   lists (default: timestamps and durations) and replacing the run roots; every other file byte for byte;
   refusals by code. The brick keeps running its routes and choosing its volatile fields.
2. **The S2/G7 fast-variant check** ([`tools/gates/fast_variants.py`](../../tools/gates/fast_variants.py)). One
   generator of random, constant, missing, tied and all-missing inputs from fixed seeds, and one comparison of a
   fast variant with its canonical function (structure, dtype, NaN equal to NaN, exact unless the test states a
   tolerance; the same refusal when the canonical function refuses). G7 accepts a test that calls it on every case.
3. **`code_rules.py`** ([`tools/gates/code_rules.py`](../../tools/gates/code_rules.py)). It was byte-identical in
   eight bricks, kept so by a SHA-256 test in each, with no repository owning its canonical copy. The Spec owns it
   now; its rules are unchanged (only its docstring says where it comes from). A brick imports it from
   `tools/gates/`, and the gates' pin test replaces its SHA-256 test.
4. **Notebook execution (G9)** ([`tools/gates/notebooks.py`](../../tools/gates/notebooks.py)). One runner executes
   every notebook of a brick in a fresh kernel and fails on any error output. The register declares speed-up
   replacements (each must still match, so one that stops applying fails), injected cells, and the notebooks CI
   cannot run, each with a `why`; a notebook neither run nor excluded with a reason fails the gates.

### S10. Four more gates

**Accepted (owner decision of 6 December 2026).** First drafted in Spec PR #96, then revised after the external audit of
6 December 2026 (`docs/audits/spec-and-gates-review-2026-12-06.md` §4), which found that the draft mixed defaults the
entry applies with documentation defaults, enforced a section rule ADR 0013 had not yet made, and would have counted any
call named like a shared helper. Each gate below enforces only a rule an **accepted** ADR states, reads static files
only (standard library, offline, never importing the brick), and reads its rule from a Spec data file in
`tools/gates/` that cites the ADR row of each entry. They are enforced like G1-G10: each brick baselines what it holds
at its next re-pin (G2) and the baseline only shrinks.

| Gate | Rule (accepted) | What it reads | What it refuses |
|---|---|---|---|
| **G11. Entry defaults from the closed list** | [ADR 0007](0007-run-folder-entry.md) RE5, the declaration's `default` field and row E5 | Each `entry_settings.json` of the package, against `spec_defaults.toml` (ADR 0007's closed list) | A `default` whose setting is not a closed-list row, has another type or value (a boolean `false`, not `0`), has no `spec` citation, or is the device (its default belongs to the notebook card only, AR9; *amended 15 December 2026, owner decision: but in fiberfeatures, where it is `"cuda"`, [ADR 0002](0002-shared-request-resolver.md#a-default-device-cuda-owner-decision-of-15-december-2026)*). A default in the brick's defaults TOML (ADR 0011) is not read: it is the brick's own. *Amended 26 December 2026 (ADR 0007 A16): the entry uses that default too for a setting left out, and says so; what this gate reads and refuses does not change* |
| **G12. Shared settings keep their constraints** | [ADR 0002](0002-shared-request-resolver.md) AR9, [ADR 0004](0004-execution-windows.md) EW9 as amended by owner decision 3 of 1 December 2026, ADR 0007 R1, [ADR 0013](0013-one-entry-settings-section.md) (accepted 6 December 2026), owner decision 2 below | The same declarations, against `shared_keys.toml` | A shared key (`device`, `keep_border_objects`, `channel_ids`) declared outside `[common]` (ADR 0013); a `device` with another type or with `affects_values: false` (the device is identity); a `keep_border_objects` that is not a boolean; a `channel_ids` that is not `list[string]`, not `required: "always"`, not identity, or has a `default`. A brick that does not use a key need not declare it |
| **G13. Refusal codes from the catalogue** | ADR 0007's `RUN_FOLDER_*` and `ENTRY_*` tables and R2 | Every string constant of the package that is, as a whole, an `ENTRY_...` or `RUN_FOLDER_...` code (not a docstring, not a name the module binds, as in `__all__`), and the register's `[[refusals]]`, against `refusal_codes.toml` | A code no accepted ADR defines, and a superseded one (`ENTRY_CHOICE_*`, named with its replacement). It does not require every code in every brick: `[[refusals]]` lists the codes that apply to the brick's routes (G10) |
| **G14. Route tests compare** | S6, G10; S9 helper 1 | The tests of each `[[routes]]` row, with the helpers, fixtures and tables of their file G10 follows | A row none of whose tests calls `equivalence.assert_routes_identical` or asserts `equivalence.route_differences(...)` empty (a discarded result compares nothing); an output a `Volatile(files=...)` leaves out without an `[[excluded_outputs]]` row (`pattern`, `why`); a pattern computed at run time. Adding an `[[excluded_outputs]]` row is a loosening (G2) |

**What these checks cannot prove.** That a route test gave the routes the same input and compared every output it
should; that the entry applies only the declared defaults at run time (row E5 stays a functional test); a code built
at run time (`f"ENTRY_{x}"`). Each gate recognises the forms written here; anything else is review's.

**Owner decisions of 6 December 2026.** (1) S10 is accepted as written above. (2) `channel_ids` is a list of canonical
channel IDs (`list[string]`), required (`required: "always"`), never defaulted (no guessed channels) and part of the
identity (`affects_values: true`). (3) G14 recognises the shared comparison only: a brick's own comparison (CellPatcher's
byte comparison of patches among them) moves to `equivalence` (S8). (4) ADR 0013 is accepted, so G12 checks that a shared
key is declared in `[common]`.

### S11. One more gate: private names of other bricks

**Accepted (owner decision of 22 December 2026,** [ADR 0018](0018-graph-checks.md) **check 1).** Enforced like G1-G14.

| Gate | Rule (accepted) | What it reads | What it refuses |
|---|---|---|---|
| **G15. No private name of another brick** | S8; ADR 0018, check 1 | Every Python file of the brick that git tracks (package, tests, tools; not `tools/gates/` or the register's `exclude`), its notebooks, and `pyproject.toml`'s entry points | An import, an attribute, a `getattr` or an `import_module` with a constant name, or an entry point for another brick, whose path has a part starting with one underscore. The brick that owns the name gives it a public one. A brick's own private names and those of other packages are not its concern |

**What it cannot see.** `y = x` and then `y._name`; members of a call's result or of an object; a path inside a string
(`monkeypatch.setattr("pkg._x", ...)`); a name built at run time. A public name that changes or goes is not its concern either
(ADR 0018, check 2).

## Rule owners

| Rule | Owned by | Enforced in |
|---|---|---|
| Gate minimums G1, G2 | this Spec | each brick's CI |
| The gate tool G1-G10 ([S9](#s9-one-gate-tool-shared-by-every-brick)) | this Spec (`tools/gates/`) | each brick's check command and CI, through its pinned copy |
| The register, the baseline, the route-equivalence tests | each brick | the shared gate tool |
| S1 layers | each brick | G8 layer gate, G9 thin-wrapper gate |
| S2 math once, S8 reuse | the brick whose scope the math belongs to | G3 register, G4 primitive calls, G5 duplicates, G6 constants, G7 fast variants |
| S3, S4 one orchestration, same steps | each brick | G10 route-equivalence gate |
| S5 thin notebooks | each brick | G9 thin-wrapper gate, notebook execution in CI |
| Cross-brick routes | this Spec | [ADR 0002](0002-shared-request-resolver.md) AR4, [ADR 0007](0007-run-folder-entry.md) RE12 |

## Migration

- Each brick audits itself against S1-S8 and records its findings in an issue.
- Each brick adds the gates G1-G10 by vendoring the shared tool ([S9](#s9-one-gate-tool-shared-by-every-brick)),
  writing its register and wiring the tool into its check command and CI. For existing code, the first baseline is
  the audit's list of findings (`--write-baseline --reason`), and it only shrinks from then on (G2).
- The bricks that started their own gate code (preprocessing PRs #631 and #632; fiberfeatures branch
  `claude/sleepy-keller-etp4ba`; MorphoCoverage's older `tools/` checks that cover parts of G2, G3, G5 and G8) move
  to the shared tool: their registers and baselines are converted, keeping every entry's reason, and their own gate
  scripts are removed. A finding the shared tool reports that the brick's script did not is a finding, baselined
  with the audit's reason, not a reason to keep the brick's script.
- A fix that changes numbers (a duplicated formula replaced by the canonical one, a unified edge rule) is a
  numerical change: it needs the owner's decision, a CHANGELOG entry and a new minor version, and its consumers are
  re-pinned at the release.
- A fix that changes only structure must leave every output identical; the S6 test is the evidence.
- MorphoCoverage is the first brick migrated (owner decisions of 5 December 2026); its table reader
  ([ADR 0007 amendment of 5 December 2026](0007-run-folder-entry.md)) is added after the migration, as one more input
  of the same orchestration.

## Consequences

- One place to review, test and fix each formula; two routes cannot drift apart.
- Faster variants stay possible, with a test that ties them to the canonical function.
- Some public behaviour changes once per brick (the Python API gaining the CLI's refusals; values corrected to the
  canonical formula), recorded in each CHANGELOG.

## Alternatives rejected

- **Per-brick rules only (`AGENTS.md`).** The duplicates found were in bricks whose rules already discouraged them; a
  shared rule with gates and a route test makes them reviewable across bricks.
- **Retiring routes** (one entry only). Rejected by AR2; the problem is duplication between routes, not their number.
