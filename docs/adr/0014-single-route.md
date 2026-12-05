# ADR 0014: one core per brick, one orchestration, thin routes

- **Status:** **Accepted** (owner decision of 5 December 2026), after the gates were made mechanical
  ([S7](#s7-gates)). Requested by the owner on 5 December 2026 after an audit of MorphoCoverage against the owner's
  standard (quoted in [Context](#context)). **Effective for new code at once.** Existing code migrates brick by brick
  ([Migration](#migration)); until a brick's gates are in place, its `AGENTS.md` records which gates are still missing.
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

## Decision proposed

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

A notebook cell sets parameters, calls one orchestration or core function, or shows a result. Logic needed by a notebook
moves into the package first. A notebook is tested by executing it (or by a test that calls the same functions with the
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

**G2. Baselines only shrink.** A gate that allows known exceptions reads them from a checked-in baseline:

- each entry names its file, function and a one-line reason;
- the gate compares the baseline with the base branch's (`--check-against origin/main` or equivalent) and refuses any
  new or grown entry;
- raising a baseline, loosening a threshold or disabling a gate needs the owner's recorded decision, quoted in the
  commit;
- a gate that edits its own baseline in a normal run is refused; regeneration is an explicit command.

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
- a function default, comparison or keyword argument whose literal equals a registered constant's value, in a module
  that does not import that constant.

Strings, comments and plot geometry are not scanned.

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
A new route without its row in this test is refused.

A brick documents its gate commands and its register in its `AGENTS.md`.

**What the gates do not catch.** Two formulas that compute the same quantity with different primitives (for example a
hand-written sum of squares instead of `np.var`) can pass G4 and G5. Review still checks new math against the register,
and the S6 test catches such a copy only when the two routes reach it.

### S8. Cross-brick reuse

When two bricks need the same math, the owning brick exports it as a public function and the other depends on it
(as fiberfeatures depends on MorphoCoverage's `feature_discovery`), rather than copying it. The owning brick is the one
whose scientific scope the math belongs to; a new public function follows that brick's API-change rules.

## Rule owners

| Rule | Owned by | Enforced in |
|---|---|---|
| Gate minimums G1, G2 | this Spec | each brick's CI |
| S1 layers | each brick | G8 layer gate, G9 thin-wrapper gate |
| S2 math once, S8 reuse | the brick whose scope the math belongs to | G3 register, G4 primitive calls, G5 duplicates, G6 constants, G7 fast variants |
| S3, S4 one orchestration, same steps | each brick | G10 route-equivalence gate |
| S5 thin notebooks | each brick | G9 thin-wrapper gate, notebook execution in CI |
| Cross-brick routes | this Spec | [ADR 0002](0002-shared-request-resolver.md) AR4, [ADR 0007](0007-run-folder-entry.md) RE12 |

## Migration

- Each brick audits itself against S1-S8 and records its findings in an issue.
- Each brick adds the gates G1-G10. For existing code, the first baseline is the audit's list of findings, and it
  only shrinks from then on (G2).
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
