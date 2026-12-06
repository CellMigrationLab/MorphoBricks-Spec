# External review: MorphoBricks-Spec and shared gates

Date: 6 December 2026. Review baseline: [Spec 28db7a0](https://github.com/CellMigrationLab/MorphoBricks-Spec/tree/28db7a090a257ec49ed0277d4f7ed91d0015544b).

## Scope, evidence and status

This is a handover of the external review of ADRs 0001–0014, proposed ADR 0015, shared gates G1–G10 and proposed G11–G14. It is an audit ledger, not a normative amendment or an owner decision. The normative experiment-v1.md wins over ADR text. All references are to the baseline unless another ref is explicitly named. In the tables, ADR numbers abbreviate the corresponding files in docs/adr/; gates.py and scan.py mean tools/gates/gates.py and tools/gates/scan.py.

Source files and PR metadata were retrieved through GitHub. Direct checkout from the execution environment failed (Could not resolve host: github.com). Consequently, the gate defects below are source-supported counterexamples or inspection findings, NOT executed failing tests. Reproduce each before fixing it; close false alarms with evidence. No claim is made that this review is exhaustive.

- python -m pytest tools: NOT RUN; exact pytest summary unavailable.
- python tools/gates/gates.py --help: NOT RUN.
- Connector-based Markdown relative-link scan: executed, 19 documents, 503 relative inline links, one missing target, no missing anchors detected within scan batches. Some cross-batch anchors were checked separately against headings; this was not exhaustive. External URLs and reference-style links were not checked.
- The reusable Python link checker in #97: written but NOT RUN.
- No gate scanner modifications, new gates or brick vendored files were committed by this review.
- [Draft PR #97](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/97) contains the editorial fixes and link checker (original commit 2ca9479db626c16977ec30607054bcbafbebeede). Validate these changes too.

## 1. Repository and integration state at review

| PR | Head at review | Action |
|---|---|---|
| [#95](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/95) | 09eb219 | Merge with merge commit preserving ad5430e ancestry, because bricks already pin that commit. Recheck exact heads and pins. |
| [#96](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/96) | 7c0ebc8 | Separate editorial changes from proposed S10; reconcile overlap with #97. |
| [#91](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/91) | 58d8f38 | ADR 0015 remains proposed; resolve inspection and mask policy issues below. |
| [#90](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/90) | 9123799 | Rebase; diverged, one commit ahead and 16 behind 28db7a0. Three-dot diff modifies three documents, not explicit deletions of ADR 0014 or tools/gates. Avoid losing later additions when resolving conflicts. |

Verify #95's changes since ad5430e rather than relying on its description. Use [the #95 comparison](https://github.com/CellMigrationLab/MorphoBricks-Spec/compare/28db7a0...09eb219) and [the #90 comparison](https://github.com/CellMigrationLab/MorphoBricks-Spec/compare/28db7a0...9123799). Re-read current branch heads before any edits; do not overwrite concurrent work.

## 2. Task 1: specification validation

### 2.1 ADR statuses and conformance

| ADR | Finding / evidence at 28db7a0 | Action |
|---|---|---|
| 0001 | Accepted; subsequent volume decision should be more prominent in amendments (0001:3–16; experiment-v1.md:59). | Add cross-reference to 0010; overlaps #96. |
| 0002 | AR12 still identifies contract version 4, while later text mandates version 5 (0002:86,431–433; 0010:255). | Distinguish unreleased v4 design from the operative v5 transition. |
| 0003 | Partially superseded; implementation paragraph still describes v5 pending v6 release (0003:3–11). | Corrected in #97; verify. |
| 0004 | Accepted; EW11 explicitly not implemented; device identity amended in original row (0004:3–18,55–57). | Retain status; consolidate operative EW9/EW11. |
| 0005 | Status describes transition to {4}; BM10 says v4 never ships (0005:3–8,110). | Header corrected in #97; consolidate remaining historical examples. |
| 0006 | Accepted; status refers to an implementation draft (0006:3–13). | Verify actual release implementation before updating status. |
| 0007 | Header says not implemented, but A-series records v0.10.0 implementation (0007:13,848–853). | Corrected in #97. |
| 0008 | Header says not implemented; normalization v0.10.0 documents v6 reader/writer and includes tests (0008:5–12; normalization tag v0.10.0 docs/contract.md:379–388, tests/test_plane_histograms_v6.py:90–139). | Corrected in #97; not evidence of every consumer passing conformance. |
| 0009 | Accepted, not implemented; physical scenarios not incorporated into central plan as stated (0009:3–13,1423–1425; conformance-plan.md:123–124). | Cross-reference added in #97; verify all obligations. |
| 0010 | Accepted; historical revisions say Proposed in present tense (0010:3–7,15–17,31–33). | Clarified in #97. |
| 0011 | Accepted; older partial implementation inventory precedes as-built amendment (0011:3–20). | Verify all releases before updating. |
| 0012 | Accepted, explicitly not implemented; amendments refer to integration (0012:3–14). | Verify per FP rule, not just status by inference. |
| 0013 | Proposed despite both owner questions answered (0013:3–8,74–77). | Remains proposed until accepted. |
| 0014 | Accepted, including S9, with per-brick migration (0014:3–15,263–280). | S10 remains separately proposed. |
| 0015 | Proposed at #91 head 58d8f38:0015:3–12. | Do not activate its defaults or refusal code until accepted. |

Other contradictions:
- conformance-plan.md:154 requires refusal of old run-manifest versions, contrary to amended ADR 0002:84–85 and ADR 0007 RUN_FOLDER_VERSION. Corrected in #97. Retain the distinction between supported old data and old resolver requests/reuse.
- conformance-plan.md:3–4 claims nothing described has been implemented or run, contradicted by 0007:848–849. Corrected in #97; the plan is not execution evidence.
- conformance-plan.md:147,150–151: historical resolver v1 and later versions coexist; distinguish baseline obligations from the current contract.
- roadmap.md:262: stage gate G3 references v5 histogram exit criteria although v6 supersedes the format (0008:5–12).
- 0009:1423–1425; conformance-plan.md:123–124: central plan omits explicit links to consumer manifest physical scenarios. #97 adds references to ADR 0009 and 0010 scenario tables. Verify coverage, avoid duplicate assertions.
- Exhaustive README-index reconciliation and release-by-release implementation status are still outstanding. Do not treat this table as certification of all remaining status statements.

### 2.2 Consolidation

| ADR(s) | Recommended action | Evidence |
|---|---|---|
| 0001 + 0010 | Rules-in-force table: original description rules plus volume scope; keep both historical ADRs. | 0010:3–5; experiment-v1.md:59,853 |
| 0002 + 0010 | Rules-in-force table for resolver versions, compatibility, scope digest and Z selection. | 0002:84–86,424–433 |
| 0003 + 0008 | Mark format-specific HV2/HV4 clauses superseded; HV1/HV3 and canonical channel naming survive. | 0003:3–6; 0008:19–26 |
| 0004 + 0008 + 0012 | Rules-in-force table: histogram reference digest, execution identity, fit ownership. | 0004:3–18,55–57 |
| 0005 | Rules-in-force table, especially BM10 version transitions. | 0005:110,299–300,769 |
| 0006 | Leave as is; distinct fast-layout contract. | 0006:3–13 |
| 0007 R and A series | Fold accepted amendments into one operative section, retaining history and stable references. Original choices terminology, CLI, declarations and defaults rules are otherwise confusing. | 0007:738–766,848–923 |
| 0007 T series | Leave separately proposed. | 0007:32–33,925 |
| 0009 | Rules-in-force table for accepted rules and implementation prerequisites. | 0009:3–22 |
| 0011 + 0013 | Fold settings section convention into 0011 after formal acceptance of 0013. | 0013:34–39,52–62 |
| 0012 | Leave as is; distinct fit/patch ownership contract. | 0012:15–20,107 |
| 0014 | Rules-in-force table separating obligations, implemented static checks and limits. | 0014:95–176 |

Do not silently remove or rewrite accepted decisions. Use explicit supersession markers and retain stable links.

### 2.3 Identifiers and links

G1/G2/G3 are both stage gates (roadmap.md:173,233,262) and mechanical gates (0014:100–115); G4 is also a MorphoFeature scenario group (0002:86 vs 0014:117–125). #96 identifies additional ADR 0004 golden cases (7c0ebc8:0014:276–278). Prefer qualified references (ADR0014.G4, ROADMAP.G3, ADR0002.AR12) over renumbering history.

ENTRY_CHOICE_MISSING and ENTRY_CHOICE_INVALID were replaced by ENTRY_SETTING_MISSING and ENTRY_SETTING_INVALID before shipping (0007:747). This is a supersession, not two live meanings. An exhaustive error-code collision audit is outstanding.

Broken path: docs/adr/0010-experiment-v1-volumes.md:1049 links to adr/0010-experiment-v1-volumes.md relative to docs/adr/, yielding nonexistent docs/adr/adr/. #97 fixes this and adds tools/check_doc_links.py. Run the new checker; test its handling of relative paths, duplicate headings, Markdown syntax and unresolved anchors. Its scope is relative inline links, not a comprehensive external link checker.

### 2.4 ADR 0015 vs ADR 0014

Do not accept #91 unchanged. Evidence for proposed ADR 0015 is at #91 head 58d8f38.

| Finding | Evidence | Recommended change |
|---|---|---|
| Inspection is specified at entry level, not explicitly shared orchestration. | 0015:41; 0014:71–81 | All routes call one orchestration, writing inspection from actual measured data. |
| Blanket exclusion of inspection from direct-route comparison. | 0015:59–60; 0014:89–93,163–170 | Compare inspection for identical settings; define exceptions narrowly. |
| Deterministic output underdefined. | 0015:41,88–89 | Define geometry, interpolation, colour mapping, overlay order, metadata and reproducibility. Do not guess missing values. |
| Thumbnail code owner unspecified. | 0015:41–42,64–69; 0014:178–182 | One owner for reusable thumbnail/rendering/window assembly. Preprocessing is a candidate, not an accepted decision; bricks own scientific transforms. |
| affects_values false is not currently sufficient for inspection because written bytes change. | 0015:42; 0007:85,316 | Owner must explicitly distinguish scientific identity from auxiliary output policy or revise RE7/RE10. |
| inspection default is not currently in the accepted closed list. | 0015:42; 0007:346–359 | Add only on acceptance. |
| Automatic generation risks bypassing declaration. | 0015:44,94–96; 0005:115 | Preserve BM15 until explicitly amended: producer writes, user declares, mask step validates, then read. |
| ENTRY_MASK_OTHER_RULE is proposed. | 0015:44–48 | Keep out of accepted code catalogue until acceptance. |
| IC1 cannot establish completeness against only files that happen to be written. | 0015:76–79,92–93 | Declare independent expected inspection inventory and check it. |

Suggested architecture: Python API, CLI and notebook -> shared orchestration -> scientific core -> scientific outputs plus one inspection writer -> one publication and complete output inventory/hashes. For identical input/settings, compare inspection across routes. Reuse across changed inspection settings is a separate policy choice. If accepted, reuse may preserve original inspection, but do not conflate this with route equivalence.

### 2.5 Text vs tool: G1–G10

| Gate | Accepted rule | Source | Gap |
|---|---|---|---|
| G1 | Every gate in check and CI; missing/skipped fails. | 0014:100–102; gates.py:390–415,731–778 | Runner's JUnit option is optional; CI wiring must be checked separately. |
| G2 | Shrink-only baseline; loosening requires decision. | 0014:104–111; gates.py:475–498,562–665 | Several metadata and register-change gaps. |
| G3 | Register canonical mathematics and edge rules. | 0014:113–115; gates.py:198–240 | Checks declared entries, not completeness. |
| G4 | Statistics primitives restricted to homes. | 0014:117–125; scan.py:203–272 | Heuristic call/alias resolution. |
| G5 | AST similarity and text clone detection. | 0014:127–130; scan.py:278–399 | Both exist; edge cases below. |
| G6 | One assignment per constant. | 0014:132–139; scan.py:405–469 | Canonical-module exemption misses repeat assignment. |
| G7 | Genuine fast-variant comparison incl. edge cases. | 0014:141–142; gates.py:260–311 | Names and words are proxies. |
| G8 | Dependency direction between layers. | 0014:144–150; gates.py:172–192; scan.py:488–548 | Unclassified modules and dynamic import gaps. |
| G9 | Thin wrappers and executed notebooks. | 0014:152–161; gates.py:421–459; scan.py:554–650 | CLI scan depends on register; notebook execution separate. |
| G10 | Compare routes, fixtures, refusals and outputs. | 0014:163–170; gates.py:317–379 | Test presence is not equivalence. |

Strongest concrete evidence: the clean toy test at tools/test_gates.py:143–150 merely asserts main and run, calling neither and comparing nothing. It is used by the clean-brick test at :203–204. #96's G10 clarification also needs correction: route rows currently require only existing tests, while refusal rows use name reachability; neither proves calls or comparison.

## 3. Task 2: gate audit ledger

All items start OPEN / NOT REPRODUCED. The priority is a triage recommendation, not proof of severity or actual occurrence in a brick. Use the original F identifiers to report outcomes. Confirm at current main after #95; record already-fixed, reproduced, intended limitation, not reproducible or owner decision needed. Where the accepted rule requires a static check and the case is reproducible, add a failing regression before changing code; include a positive test. Do not turn limitations into new accepted rules.

| ID | Gate | Priority | Source-supported counterexample or limitation | Source |
|---|---|---|---|---|
| F01 | G1 | P1 | Baseline write/lower commands can return success despite problems from all_findings; test non-baselinable failures. | gates.py:753–763 |
| F02 | G1 | P1 | JUnit report is optional. Verify actual CI invocation rather than requiring it unconditionally in local check. | gates.py:739,769–770 |
| F03 | G2 | P1 | Baseline reader/compare do not enforce documented file/function metadata. | gates.py:475–498 |
| F04 | G2 | P0 | Multiple renamed entries can claim one historical entry; no one-to-one mapping. | gates.py:654–658 |
| F05 | G2 | P1 | Changes to constant value/home are not checked as register loosenings; distinguish scientific changes from harmless relocations. | gates.py:584–588 |
| F06 | G2 | P1 | Changes to route_callables not checked for loosening. | gates.py:597–614 |
| F07 | G3 | P1 | Arbitrary top-level assignment can satisfy math definition; distinguish legitimate callable aliases from non-functions. | gates.py:198–226 |
| F08 | G3 | P2 | Empty register does not establish absence of canonical mathematics; completeness may remain review obligation. | gates.py:221–226 |
| F09 | G4 | P1 | Positional ddof missed by keyword-only detection; confirm supported NumPy signatures before fixing. | scan.py:207–211 |
| F10 | G4 | P2 | Arbitrarily named random generator can evade name heuristic. | scan.py:217–219,235–248 |
| F11 | G4 | P2 | Non-statistical ttest_* may be flagged. ADR names this family; clarify intended scope rather than weaken it silently. | scan.py:208–209; 0014:121–123 |
| F12 | G5 | P2 | Hash candidates not verified for token equality before reporting. | scan.py:385–399 |
| F13 | G5 | P2 | AST body scanner uses brick.units only, not notebook cells; _normalised_bodies would not give notebook functions separate identities. | gates.py:446–447; scan.py:305–318 |
| F14 | G6 | P0 | Second assignment to a constant in its home skipped. | scan.py:454–457 |
| F15 | G6 | P1 | Aliased import of a canonical constant not recognised. | scan.py:452–453 |
| F16 | G6 | P0 | Imported values rather than identities: one constant can mask another with same numeric value. | scan.py:452–463 |
| F17 | G6 | P1 | _bound_names walks attribute/subscript targets and can mistake the receiver/index for a variable binding. | scan.py:431–441 |
| F18 | G7 | P0 | Names of both functions without calls satisfy candidate discovery. | gates.py:274–285 |
| F19 | G7 | P0 | Edge-case words in names/strings can satisfy coverage without constructing inputs. | gates.py:260–271,302–306 |
| F20 | G7 | P0 | Any same-named check_fast_variant call can satisfy shared check, independent of import origin and correct arguments. | gates.py:288–306 |
| F21 | G8 | P0 | Unclassified modules/targets can escape layer checking; check companion code_rules and CI coverage before declaring end-to-end defect. | scan.py:534–544; gates.py:172–192 |
| F22 | G8 | P1 | Aliased importlib.import_module call can evade dynamic-import detection. | scan.py:494–499 |
| F23 | G8 | P1 | Unrelated function named import_module mistaken for Python dynamic import. | scan.py:494–499 |
| F24 | G9 | P1 | Notebook public-named core import accepted; reconcile S5 wording allowing a core call with G8 public orchestration rule. | scan.py:554–575; gates.py:448–450; 0014:85,150 |
| F25 | G9 | P0 | Unregistered CLI command can evade scanning; compare declared entry points and actual command patterns. | gates.py:421–433 |
| F26 | G9 | P1 | All CLI raise statements exempt, even potential scientific refusal; distinguish forwarding/exit conversion from new refusal. | scan.py:645–649 |
| F27 | G10 | P0 | Route test need not invoke any route. | gates.py:358–364; test_gates.py:148–149 |
| F28 | G10 | P0 | Refusal test need not assert registered code. | gates.py:365–378 |
| F29 | G10 | P0 | Reference to callable counted as reaching route, even without call. | gates.py:326–334 |
| F30 | G10 | P1 | Only one same-file helper traversal level; valid nested helpers may be refused. | gates.py:337–347 |
| F31 | G10 | P1 | Python public API not automatically enumerated as a shipped route. Need explicit route inventory; do not guess public APIs. | gates.py:317–323 |

### Suggested first red/green regression batch

| Gate | Bad case | Good case |
|---|---|---|
| G2 | Two renamed entries claim one old entry. | One actual rename retaining old size. |
| G6 | ALPHA = 0.05 then ALPHA = 0.10 in its home. | One canonical assignment. |
| G6 | Imported constant masks unimported same-value constant. | Properly imported constant, including alias; explicit handling of ambiguous literals. |
| G7 | Both function names and edge-case words but no comparison. | Actual shared helper invoked on both registered functions. |
| G8 | Unclassified module imports orchestration (if not already rejected by companion checks). | Correctly classified valid dependency. |
| G8 | Forbidden aliased importlib.import_module. | Unrelated ordinary function named import_module. |
| G10 | assert main and run. | Actual route execution and result comparison. |
| G10 | Test of wrong refusal code. | Exact registered code asserted on applicable routes. |

Avoid attempting a general Python interpreter/type analyser. AST checks are evidence of recognisable test/architecture patterns, not proof of runtime scientific correctness. Keep the known limits explicit in ADR 0014/README.

## 4. Proposed S10 (G11–G14): design corrections before implementation

S10 at #96 head 7c0ebc8:0014:253–278 is proposed, not accepted. The owner asked for proposed implementations only if the design is sound; do not activate unaccepted rules as mandatory checks.

### G11 — Closed list of automatically applied defaults

The proposal conflates ordinary configuration defaults and defaults applied silently by an entry. ADR 0007 R2 (751–766) and ADR 0011 (21–24,70–93) explicitly allow defaults.toml as documentation, form hints and in-memory fallback; entry must not silently apply these. Provider manifest defaults must agree with defaults file (conformance-plan.md:158). Restrict automatically applied entry defaults, not all TOML defaults.

Verified closed-list entries at ADR 0007:352–356:

~~~toml
schema = 1

[defaults.execution_route]
type = "string"
value = "whole_plane"
source = "ADR 0007:352; ADR 0004 EW7/EW10"

[defaults.scoring_unit]
type = "string"
value = "repeat_group"
source = "ADR 0007:353; ADR 0002 AR6"

[defaults.device]
type = "string"
allowed_defaults = ["cpu", "cuda"]
scope = "notebook_only"
source = "ADR 0007:354; ADR 0002 AR9"

[defaults.fov_subset]
type = "fov_subset"
value = "all"
source = "ADR 0007:355; ADR 0002 AR12"

[defaults.keep_border_objects]
type = "boolean"
value = false
source = "ADR 0007:356; ADR 0012 FP9"
~~~

This is a proposed representation, not a committed data file. Confirm current entry_settings.json schema and how spec-default scope is declared before implementing. E5 still needs functional tests that omit required settings despite defaults.toml hints. Static declarations cannot prove execution respects them.

### G12 — Shared common keys

ADR 0013 is proposed (0013:3–8,36–39,74–77); placement under common cannot yet be enforced as an accepted universal rule. ADR 0011:92 defines common as settings shared within the brick, not necessarily every brick. Do not require irrelevant settings in normalization, MorphoCoverage or other bricks.

| Key | Verified constraints | Open question |
|---|---|---|
| device | cpu/cuda; identity includes device (0002:83; 0004:55). | No universal entry default. Notebook default is scoped. |
| keep_border_objects | boolean, false; one border rule in preprocessing (0007:356; 0012:107). | Which bricks must declare it explicitly? |
| channel_ids | Shared placement proposed (0013:38–39). | Exact uniform type, default and allowed-value contract not established by that row. |

Read both defaults.toml and entry_settings.json; the former holds help/unit/default, the latter type/allowed/required/affects_values (0011:90; 0007:855–863). The provider manifest is a distinct declaration; do not confuse it with entry metadata. Do not invent missing fields or values. Await owner acceptance of any newly standardised shared key constraints.

### G13 — Refusal code catalogue

Derive the code catalogue from accepted ADR tables, verify exhaustiveness and include precise source citations. Verified subset:

| Code | Source |
|---|---|
| RUN_FOLDER_NOT_A_RUN | 0007:219 |
| RUN_FOLDER_STOPPED | 0007:220 |
| RUN_FOLDER_REPORT_UNREADABLE | 0007:221 |
| RUN_FOLDER_VERSION | 0007:224 |
| RUN_FOLDER_STALE | 0007:225 |
| RUN_FOLDER_CONTENT_NOT_RECORDED | 0007:226 |
| RUN_FOLDER_MOVED | 0007:227 |
| RUN_FOLDER_UNRECORDED | 0007:228 |
| RUN_FOLDER_BUSY | 0007:229 |
| RUN_FOLDER_LAYOUT | 0007:230 |
| ENTRY_SETTING_MISSING | 0007:747 |
| ENTRY_SETTING_INVALID | 0007:747 |
| ENTRY_OUTPUT_PLACE | 0007:290 |
| ENTRY_OUTPUT_EXISTS | 0007:291 |
| ENTRY_OUTPUT_INCOMPLETE | 0007:292 |
| ENTRY_IDENTITY_UNCERTAIN | 0007:293 |

Historical ENTRY_CHOICE_MISSING/INVALID are superseded (0007:747). ENTRY_MASK_OTHER_RULE is proposed, not accepted (#91 I4). Scope of S10 is ENTRY_* and RUN_FOLDER_*; other namespaces are not implicitly covered. Exact-string AST scan misses constructed codes and can mistake documentation mentions for usage. Decide a static recognisable pattern for definitions/constructor use and references; distinguish propagation and docstrings. Require registration of applicable codes, not every code in every brick. Do not invent codes; list unknowns and ask owner.

### G14 — Genuine route comparison

Existing clean toy test demonstrates the defect. Do not accept arbitrary same-name helper calls or discarded route_differences results. Proposed minimum recognisable evidence:
- genuine shared helper import and invocation;
- comparison covers declared route outputs;
- assertion helper or asserted-empty route_differences, not a discarded result;
- register of excluded output patterns with a reason; ratchet changes to exclusions;
- tests ran and passed in the JUnit report.

No static scan can prove two routes received the same scientific input or compare every output. Real functional tests remain essential (0014:89–93,163–170,233–236; gates.py:350–379; test_gates.py:148–149). Compare inspection for identical settings if ADR 0015 is accepted. Ensure neither helper overrides nor volatility configuration silently exclude scientific data.

### Implementation requirements once S10 is resolved

Keep G11–G14 in tools/gates/ (not vendored copies), standard-library/static/offline, never import the brick, with source-cited data files, positive and negative tests in existing test style, normal Finding/baseline ratchet integration, register-template and README updates, and S10 text matching actual detection limits. Do not silently relax accepted rules. New rules remain proposals for owner acceptance. Malformed input and unavailable required checks should be clearly distinguished from baselinable debt.

No additional numbered gate recommended. Run-folder immutability (ADR 0007 RE9; #96 S10 7c0ebc8:0014:266–268) belongs in a functional before/after route test, not a static gate. No specific historical defect was independently verified for another numbered gate.

## 5. Implementation handover checklist

- [ ] Read current main and #90/#91/#95/#96/#97 diffs/heads; check no concurrent work is duplicated. Preserve ad5430e ancestry if merging #95; owner controls merges.
- [ ] Run baseline python -m pytest tools and python tools/gates/gates.py --help; record exact output and skipped counts. Run the link checker, test the checker itself and reconcile #97 with #96. Complete README/status, code-ID and anchor audit; record unresolved items.
- [ ] Work through F01–F31 in priority order, beginning with F04/F14/F16/F18–F21/F25/F27–F29. Reproduce each; write failing tests first, then fixes and accepts. Recheck #95 and companion code_rules/notebooks/equivalence before claiming defects.
- [ ] Keep a separate gate-fix PR based on main (reconcile #95); avoid changing scientific behaviour, document any rule ambiguities or rejected false alarms.
- [ ] Revise proposed S10 with above distinctions and actual static declaration schemas. Present missing fields/defaults/types and owner decisions; implement the sound subset as a separate reviewable PR against main, not as silently accepted rules.
- [ ] Run full pytest tools and gate help after each batch; quote exact summary, including failures/skips. Do not claim a skipped or unrun test passed.
- [ ] Update tools/gates/README.md, tools/brick_templates/gates_register.toml and ADR 0014 only to match tested changes. Keep the original semantics and explicit static limitations.
- [ ] Report new findings/debt and re-pin instructions for all nine bricks. Never edit their vendored gates by hand. Re-pin after the Spec merge and preserve baseline reasons (S9:197–216).

The nine bricks: morphobricks-preprocessing, morphobricks-normalization, CellPatcher, MorphoObjects, MorphoEmbed, MorphoRelate, fiberfeatures, MorphoCoverage, MorphoFeature. Editorial #97 alone does not require gate re-pin (0014:197–202). No brick pin was modified or independently audited during this review.

## 6. Owner decisions

1. Formally accept ADR 0013? Recommended yes, subject to precise applicable key definitions.
2. Accept revised S10 only after G11 default semantics, G12 declaration inputs/applicability and G14 comparison evidence are clarified.
3. For inspection, explicitly separate scientific identity from auxiliary output policy; decide reuse when inspection settings differ.
4. Require deterministic inspection in same-settings route equivalence; define rendering parameters and output inventory.
5. Assign common thumbnail implementation owner; preprocessing is a candidate, not a ruling.
6. Retain BM15 declaration/validation before mask consumption unless intentionally amended.
7. Decide mask purpose vocabulary/location, full-resolution output scope, format and inspection default before extending the accepted catalogues.

## 7. Recommended sequence

Merge #95 with ancestry preserved; reconcile #96 and #97 editorial changes; rebase #90 without losing later decisions; tighten existing gates via test-first fixes; revise/implement S10 in a separate proposed change; resolve #91 before accepting it. The highest-risk issue is not missing new gates but passing existing gates without the actual scientific/architectural evidence, especially G6/G7/G8/G10.

This handover records evidence, not completed implementation. Do not turn proposals or historical observations into accepted contracts. Update the ledger with reproductions, exact test summaries and links to the resulting PRs.
