# Planned: release-based current contracts and traceable enforcement

**Status: PLANNED — after the next coordinated MorphoBricks release. Non-normative.**

This is a work plan for owner review, not an accepted ADR, a new contract, a gate
activation, or a request to start a migration now. The existing accepted Spec
at its applicable pinned revision remains authoritative. Nothing here changes
a scientific definition, schema, public interface, compatibility rule, release
requirement or existing enforcement obligation.

## Why

The ADR-based Spec has accumulated multiple generations of decisions and
amendments. Developers and analysis agents should be able to read a compact
description of the rules in force, find their implementation owners, and
identify exactly how those rules are verified, without reconstructing the
decision history. Git, reviewed PRs and immutable release tags should preserve
that history. The lab has no external user base yet, so we can establish a good
baseline, but should stop making broad architectural changes without a bounded,
demonstrated benefit.

Evidence: [6 December audit](../audits/spec-and-gates-review-2026-12-06.md),
[ADR 0014](../adr/0014-single-route.md), and the [proposed documentation and
notebook work (PR #107)](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/107).
The current Spec base inspected for this plan is
`cfc6990568609a46cdc3501e762e4ed07c22e420`. Re-audit the actual release revisions
before beginning; this plan is not a conformance claim.

## 1. Release first; scope freeze now

Complete the next coordinated release using its existing agreed scope.
Fix demonstrated scientific correctness, data integrity and release-blocking
gate/test defects. Record the actual compatible brick versions, commit pins
and evidence of tests run. Do not make every accepted but unimplemented ADR
a new release blocker.

Do not start a fleet-wide documentation rewrite, operation-tag migration,
new gate family, notebook-cell synchronisation system or website build as
part of this release. Existing agreed work and current mandatory gates
remain in force. PR #107 remains a separate proposal.

**Start condition:** the next coordinated release is tagged and its compatible
set and test evidence reviewed by the owner; the owner then explicitly
authorises the Spec consolidation. There is no automatic start or implied
approval by merging this planning note.

## 2. First post-release project: Spec-only consolidation

Preserve the exact released ADR-based baseline in Git, with an immutable
historical reference if needed. Do not create a release tag for an unfinished
proposal. Reorganise the current normative material by topic, keeping
existing schema paths and compatibility obligations wherever practical.

Suggested primary topics (final paths to be decided in the consolidation PR):

| Topic | Main source ADRs |
| --- | --- |
| Architecture, ownership and gates | 0014, 0012 |
| Experiment description, identities and calibration | 0001, 0006, 0010 |
| Inputs, resolver and consumer capabilities | 0002, 0009, 0010 |
| Masks and derived masks | 0005, 0015 |
| Settings and entry declarations | 0007, 0011, 0013 |
| Computation, histograms, normalization, fits and patches | 0003, 0004, 0008, 0012 |
| Execution, records, outputs, integrity and coverage handoff | 0007, 0008, 0015 |
| Documentation and notebooks | 0016, only to the extent approved |

Keep one authoritative normative definition per rule. Remove superseded
text and historical discussions from the primary reading path; retain Git
history and durable redirects or mappings where old links and tooling
depend on them. A supported older data format remains a current compatibility
obligation, not historical clutter.

Inventory every accepted operative clause at the frozen source revisions.
Map its previous ADR and rule ID to exactly one current rule (or an explicit
set of successor rules); identify superseded clauses with their replacement
and obtain explicit owner approval for any retirement or substantive change.
Do not resolve ambiguities by guessing. Keep unresolved proposals separate
from normative requirements. Distinguish accepted target contracts, the
contract version each released brick implements, and demonstrated conformance.

## 3. Stable rule identifiers and enforcement traceability

Assign globally unique, permanent rule IDs (for example `SET-001`).
Keep normative prose in the topic documents and a minimal machine-readable
index of rule IDs, owner, applicability, canonical location, and required
verification method. Do not maintain a second copy of the normative prose.

Generate a rule-to-gate/test matrix from the index and source annotations.
Distinguish static gates, runtime conformance, numerical comparisons,
cross-brick tests, release checks and manual review. A rule may have no
mechanical gate; the matrix must say why and specify its review evidence.
An annotation or a discovered test does not mean that the rule is enforced
or that its test passed. Report implementation, runner integration and
verified execution separately.

Extend the existing Spec consistency checks and gate infrastructure rather
than introducing a competing enforcement system. Eventually verify unique
IDs, valid references, coverage of required verification, generated output
freshness, and protection against silent deletion or relaxation of rules.
Existing G1-G14, baselines and scientific tests stay in force.

A candidate source convention (not yet a requirement):

```python
def resolve_settings(...):
    """Resolve and validate entry settings.

    Rules: SET-001, SET-002
    """
```

Gate and test docstrings may refer to the same rule IDs and to their gate ID.
Use an AST-based scanner without importing or executing the analysed package.
Require evidence that registered checks actually run; tags alone are not proof.

## 4. Planned operation annotations: one bounded pilot, not a bulk edit

Rule identifiers answer which contract applies. Operation identifiers answer
what a function does. Give canonical scientific computations and workflow
orchestrations stable operation IDs independent of file or function names.

Illustrative conventions:

```text
Operation: math.cohen-d-pooled
Role: canonical
Rules: ARCH-001

Operation: math.cohen-d-pooled
Role: variant
Variant: vectorized
Rules: ARCH-001

Operation: workflow.patch-extraction.run-folder
Role: orchestration
Rules: ARCH-002

Operation: workflow.patch-extraction.run-folder
Role: wrapper
Interface: cli
Rules: ARCH-003
```

Names, roles and syntax above are examples, not assigned IDs. Reuse existing
feature identifiers, G3 registers, primitive homes, constants, layer rules,
route tests and fast-variant evidence. Keep one canonical owner per operation;
approved variants require equivalence tests; wrappers delegate to the
declared orchestration. A second owner is an error. Tags cannot detect
an untagged or falsely renamed duplicate, so retain G4/G5 and scientific
review. Constants remain in appropriate structured declarations.

Pilot math annotations in MorphoCoverage because its existing register
already describes canonical computations and edge rules; pilot orchestration
in one appropriate brick only after the rule convention is reviewed.
Generate inventories from annotated source and check them against the
existing registers before considering removal of any redundant information.
No annotation-only migration across all nine bricks. Adopt progressively
with scoped work, and only if the pilot demonstrates a concrete benefit.

## 5. Release and adoption model

After owner review, release the reorganised Spec independently as an immutable
versioned snapshot of its contracts, fixtures and enforcement tooling.
A brick explicitly pins a compatible Spec revision; acceptance of a contract
does not by itself prove a brick implements it. Record the compatible
ecosystem release set and evidence at release time. Prefer the smallest
machine-readable release record that meets the need; reuse existing pins,
vendoring and CI checks. A future generated conformance view must not present
a baseline exception, missing test or unverified declaration as a pass.

The planned D1/D2 documentation work in PR #107, executable documentation
checks, shared notebook components, and candidate release/output gates
remain separately scoped proposals. Prioritise repairs to demonstrated
weaknesses in existing checks. Do not introduce every suggested gate just
because the plan mentions it.

## Acceptance and stopping point

The first consolidation PR is complete when:

- every operative rule is mapped, with no silent loss or changed behaviour;
- the topic documents have clear authority and a concise entry point;
- the rule registry and generated enforcement matrix agree with the
  actual code, with unknown/unverified evidence labelled honestly;
- existing Spec, fixture and vendoring checks pass, and the migration's
  links and historical references are preserved;
- the owner has reviewed the rule mapping and all proposed substantive
  changes.

Stop for owner review before releasing the new Spec, re-pinning bricks,
adding operation annotations, or activating new mandatory checks. No scientific
runtime changes are part of the consolidation. The subsequent pilot has its
own acceptance criteria and requires explicit approval.

After the pilot, prioritise using MorphoBricks on real lab microscopy
datasets. Broad architectural changes should be exceptional, justified by
a concrete problem and an explicit, bounded migration. Do not continue
refactoring solely to increase the number of rules or gates.
