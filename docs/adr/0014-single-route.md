# ADR 0014: one core per brick, one orchestration, thin routes

- **Status:** **Proposed** (5 December 2026), not accepted. Requested by the owner on 5 December 2026 after an audit of
  MorphoCoverage against the owner's standard (quoted in [Context](#context)).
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

Each brick runs, in its check command:

- a **duplicate gate** (the brick's own tool, for example MorphoCoverage `tools/duplicates.py` or a jscpd/AST scan) whose
  baseline may only shrink;
- a **layer gate** that refuses imports from the wrong direction (core importing orchestration or wrappers;
  orchestration importing wrappers);
- a check that each scientific constant is defined once (a search for its literal value outside its home module).

A brick documents its gate commands in its `AGENTS.md`.

### S8. Cross-brick reuse

When two bricks need the same math, the owning brick exports it as a public function and the other depends on it
(as fiberfeatures depends on MorphoCoverage's `feature_discovery`), rather than copying it. The owning brick is the one
whose scientific scope the math belongs to; a new public function follows that brick's API-change rules.

## Rule owners

| Rule | Owned by | Enforced in |
|---|---|---|
| S1 layers, S7 layer gate | each brick | its `AGENTS.md` and check command |
| S2 math once, S8 reuse | the brick whose scope the math belongs to | duplicate gate; equivalence tests for fast variants |
| S3, S4 one orchestration, same steps | each brick | S6 route-equivalence test |
| S5 thin notebooks | each brick | notebook execution test |
| Cross-brick routes | this Spec | [ADR 0002](0002-shared-request-resolver.md) AR4, [ADR 0007](0007-run-folder-entry.md) RE12 |

## Migration

- Each brick audits itself against S1-S8 and records its findings in an issue.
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
