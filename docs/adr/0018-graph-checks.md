# ADR 0018: which findings of the call graph become checks (GR5)

- **Status:** **Accepted** (owner decision of 22 December 2026), with the default answer to each of the [four questions](#owner-questions-answered-22-december-2026).
  **Nothing blocks yet**: the two warnings are built first, report only; G15 is in `tools/gates/` ([ADR 0014 S11](0014-single-route.md#s11-one-more-gate-private-names-of-other-bricks))
  and blocks in a brick from its next re-pin.
- **Amends:** [ADR 0014](0014-single-route.md): one more gate, G15, and three reports that run from this repository. The note in ADR 0014 and the register rows
  come with G15; this pull request changes no other accepted text, gate, contract or register row.
- **Base:** MorphoBricks-Spec `main` `d3fd002`. Measured on `main` of the nine bricks on 22 December 2026 (revisions [below](#how-it-was-measured)).
- **Builds on:** [GR1](../gr/GR1-SURVEY-2026-12-21.md), [GR2](../gr/GR2-IMPACT-2026-12-21.md), [GR3](../gr/GR3-DYNAMIC-EDGES-2026-12-21.md), the
  [topology study](../gr/TOPOLOGY-2026-12-21.md), GR4 ([pull request 164](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/164)) and the function index
  ([pull request 166](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/166)).

## Decision in one minute

Start with four checks. One blocks, two warn, one reports.

| | Check | Level | A past mistake it would have caught |
|---|---|---|---|
| **1** | A brick imports a private name of another brick | **Block** (new gate G15) | preprocessing used private helpers of normalization (nine places) through three re-pins. They got public names only after GR1 listed them |
| **2** | A new version of a brick removes a name that another brick imports | **Warn**, before the release | CellPatcher v0.10.0 removed `border_labels` and `normalization.repeat_groups` while MorphoFeature's package still imported both. It came out during the re-pin, after the release |
| **3** | A pull request takes away the last caller of a function | **Warn**, on the pull request | fiberfeatures `dc7d123` (5 December): the documented check `check_unit_column` lost its last caller. Two wells with the same image name were averaged together until today's fix |
| **4** | A function is written again in another brick | **Report**, once per batch | 9 of the 19 known copies, among them the memory limit read twice (F9) and the library list (F6) |

Five other candidates do **not** become checks: undeclared names, the whole list of unreached functions, changed output without a version change, modules that mix maths and files, and
several routes to one calculation. The reasons are [below](#the-candidates-that-do-not-become-checks).

**What these four would not have caught.** The break that started GR1, `RunInputs.records` becoming private, was an attribute of an object, not an import, so check 1 and check 2
both miss it. Rewritten copies, such as the calibration readers (F3) that carried the near-square mistake (F2) along, are missed by check 4.

## Every candidate, measured

"False alarm" means: true as stated, but nothing a reader would act on.

| Candidate | Findings today | False alarms in what was read | Time | Verdict |
|---|---|---|---|---|
| **1. Private import between bricks** | 5, all in tests | 0 of 5 | 20 s for nine bricks | **Block** |
| **2. Import broken by a new version** | 0 in packages; 6 in scripts kept as evidence | 1 of 60 past re-pins fired, and it was real. The 6 scripts are false alarms, so only `src/` counts | 14 s for nine bricks | **Warn** |
| **3. Last caller taken away** | per pull request | 1 of 40 random past pull requests fired: a public reader kept for Python users, so a false alarm. `dc7d123` gave 2, both real | 1 to 10 s; about a minute with all nine bricks | **Warn** |
| **4. New copy between bricks** | 57 groups | 7 of 57: 4 look alike by chance, 3 are thin wrappers kept on purpose. About 10 more are real but one line long | 16 s | **Report** |
| 5. Name used but not declared public | 711 uses, 258 in packages | not wrong, but nothing is broken | 20 s | No check |
| 6. Function nobody calls | 113; 24 when methods are left out | 12 of 24 | 30 s | No check; list on request |
| 7. Function only tests call | 328; 174 without methods | read in part only; most are public functions offered to Python users | 30 s | No check |
| 8. Output changed without a version change | per pull request | fired on 6 of 36 pull requests that recorded no change; whether their values moved is not known. It **misses 69 of 100** that did change one | under 10 s | No check |
| 9. Maths and files in one function | 32 | 32 of 32: offsets, sizes, timings, figure layout | 8 s | No check |
| 10. Several routes to one calculation | 63 | 25 of 25: healthy shared helpers | 8 s | No check |

Per brick today:

| Brick | 1. Private | 2. Broken, in `src/` | 4. Copies (groups it is in) | 5. Undeclared (in `src/`) | 6. Nobody calls (functions) | 7. Only tests call (functions) |
|---|---|---|---|---|---|---|
| CellPatcher | 3 | 0 | 4 | 179 (121) | 6 (0) | 32 (19) |
| fiberfeatures | 0 | 0 | 17 | 86 (22) | 5 (2) | 19 (17) |
| normalization | 0 | 0 | 3 | 0 (0) | 1 (0) | 23 (19) |
| preprocessing | 0 | 0 | 24 | 105 (65) | 66 (6) | 131 (43) |
| MorphoCoverage | 0 | 0 | 20 | 5 (0) | 19 (7) | 56 (24) |
| MorphoEmbed | 0 | 0 | 14 | 10 (2) | 0 (0) | 8 (6) |
| MorphoFeature | 2 | 0 | 7 | 117 (12) | 6 (1) | 28 (18) |
| MorphoObjects | 0 | 0 | 14 | 30 (2) | 1 (0) | 8 (8) |
| MorphoRelate | 0 | 0 | 22 | 63 (34) | 9 (8) | 23 (20) |
| **All** | **5** | **0** | **57** | **711 (258)** | **113 (24)** | **328 (174)** |

Candidates 3 and 8 look at a change, so they have no list for today; 9 and 10 are per brick in GR4's report. A copy lies in two or more bricks, so that column adds up to more than 57.

## The four checks

### 1. Private import between bricks: block (gate G15)

- **Refuses** an import, attribute or entry point that reaches a name of another brick starting with one underscore. GR1's rule, unchanged.
- **Why it can block:** the rule is exact, there are 5 cases, and the home brick can always give the name a public home.
- **Exception:** the existing baseline (`tools/gates_baseline.json`), key `G15 file::function name`, with a reason. It only shrinks (G2), and a new entry needs an
  `Owner-decision:` trailer naming it. The 5 of today are the first entries.
- **Needs no other checkout:** the name itself says it is private. The gate only has to know the nine package names.

### 2. Import broken by a new version: warn

- **Reports** every name a brick's `src/` imports from another brick that the new version no longer has.
- **When:** before a brick is released, with the release candidate and the `main` of the bricks that use it. That is when a name can still be kept or renamed with notice.
- **Exception:** none needed. The release pull request quotes the result; a name removed on purpose is listed there with what replaces it.
- **Does not see:** changed arguments, a changed meaning, attributes of objects. The consumers' own test suites remain the real proof.

### 3. Last caller taken away: warn

- **Reports** a module-level function that something other than tests called before the pull request, and nothing but tests calls after it.
- **Why the change and not the whole list:** the list (candidate 6) is half false alarms. The moment a caller disappears is rare, and the author still knows why.
- **Exception:** one line in the pull request ("kept for Python users"). No list to maintain.
- **Methods are left out**: calls on objects are where the graph is weakest (GR3).

### 4. New copy between bricks: report

- **Reports** functions with the same or nearly the same code in two bricks (`topology.py duplicates --across`: `exact` and `near`), against a reviewed list that only shrinks. Gate G5 looks inside
  one brick only.
- **When:** once per batch, since it needs all bricks. For one pull request, `function_index.py twins` asks the same about one draft.
- **Exception:** an entry in that list with a reason ("thin wrapper of the vendored module"). **Names of private bricks must not reach a public repository**, so the list lives with the
  brick that holds the copy, and a public brick writes "a private brick" for the other side.
- **Why not more:** it finds half of the known copies, and removing one is a change in two bricks with a release between them.

## The candidates that do not become checks

- **Undeclared names (5).** 711 uses is too many to start with. The owner first has to say which modules are public; GR1's survey holds the proposal. A shrink-only count could follow.
- **Unreached functions (6, 7).** 12 of the 24 are false alarms: 5 public functions offered to users and 7 fast kernels reached by a computed name. The test on preprocessing in
  [#129](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/129) had 4% false alarms, but with a hand-kept list of entries and Flow IDs, which goal 3 excludes. Good for a clean-up round (GR6).
- **Changed output without a version change (8).** With one level of callers, the prediction sees 31 of 100 recorded changes. A check that misses two of three gives false comfort. The definition tests in
  fiberfeatures and MorphoRelate, which compare a recorded hash, are the better tool; the other providers could copy them.
- **Mixing (9) and several routes (10).** Every finding that was read was harmless. S1 and S3 stay with G8, G10 and review.

## How it fits the gates that exist

- **Check 1 is a normal gate.** One new file in [`tools/gates/`](../../tools/gates/README.md), run by `gates.py`, with a case it must refuse and a case it must accept in `tools/test_gates.py`. The code is
  GR1's: the shared part of `tools/public_imports.py` moves there and the tool imports it back, so there is one implementation (S9). The baseline, the trailers and `--check-against` work as
  they are.
- **Vendoring and pin check do not change.** The bricks get G15 with `vendor_gates.py`, and `tools/gates.PIN` and its test cover the new file like the others. Its cost is one re-pin in nine bricks, so it
  should ride with a re-pin that happens anyway.
- **Checks 2 to 4 are not vendored.** They need several bricks or the history, and the graph code is more than 4,600 lines that still change. They run from a checkout of this repository, beside
  `impact_graph.py`, as commands that end with exit 0.
- **No new mechanism:** no new register, no Flow IDs, no tags, no bot, no new dependency.

**Order:** (a) check 3 as a command and check 2 as an option of `public_imports.py`, both report only; (b) G15 in the Spec with its tests; (c) G15 in the bricks at their next re-pin; (d) check 4's reviewed lists. Each step is a pull request
of its own, and (b) and (c) are merged by the owner.

## What remains of GR3, and can GR4 and GR5 live with it?

**Not met:** less than 5% unresolved references in every brick. In package code, four bricks are above it: CellPatcher 5.1%, MorphoCoverage 5.3%, MorphoEmbed 6.5%, MorphoFeature 6.5%. Over all code only MorphoEmbed is, at 5.2%.
What is left are calls on objects whose class the source does not tell. Also open in [#158](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/158): ten tests, two wrong or missing kinds of edge, and
a record of real calls while the test suites run.

**Yes, both can live with it:**

- **GR4** judges a function mostly by its own code. An unresolved call can only make it less sure, and then it says `unsure`.
- **Checks 1, 2 and 4** do not use the graph's edges at all.
- **Check 3** does, but only for module-level functions, which are called by name. The unresolved references are nearly all methods. A missed edge gives a false warning, not a block.
- **Candidates 6, 7 and 8 could not:** a missing edge turns a used method into a "dead" one, or hides a changed output. That is one more reason to leave them out.

So GR3 need not be finished first. The record of real calls is worth doing before anyone deletes code from the unreached list (GR6), and before any output check is tried again.

## Owner questions, answered 22 December 2026

The owner chose the default each time.

1. **May a private import between bricks block (check 1)?** **Yes**, with today's 5 cases in the baseline, at the next re-pin of the gates that happens anyway.
2. **A release that removes a name another brick still imports (check 2): warn or stop?** **Warn.** The release pull request must quote the result. Look again after two releases.
3. **A function that loses its last caller (check 3): warn on the pull request?** **Yes, warn only**; the author answers in one line.
4. **Copies between bricks (check 4)?** **A report per batch, nothing is stopped**, against a list that may only shrink, kept in the brick that holds the copy. One-line helpers are left out.
5. **Where does code that several bricks share live?** (owner, 24 December 2026) **In the Spec, preprocessing or normalization**.
   - Every brick already installs normalization and preprocessing, so a function moved there leaves the bricks; code vendored from the Spec stays in each brick as a pinned file.
   - `topology.py copies` therefore names an owner only when normalization or preprocessing holds the function. In every other family each brick holds a copy.

## How it was measured

Revisions: CellPatcher `2605bd5`, fiberfeatures `66a1a18`, normalization `b535df6`, preprocessing `e9c3dda`, MorphoCoverage `a1cb3b3`, MorphoEmbed `9108517`, MorphoFeature `5caf05b`, MorphoObjects `f489bb9`,
MorphoRelate `c56d9b3`. The reading was done by an AI session, not by a person. No brick's test suite was run.

- **1, 5:** `python tools/public_imports.py BRICK...`. All 5 private uses read. GR1's survey had 8; three are gone since.
- **2:** 60 past re-pins of seven bricks (the most recent ones in each history; the search stopped after a minute per brick), each brick as it was before the re-pin, against the old and the new version. Only `src/` was
  compared. CellPatcher's own re-pins were not reached in that time. Private imports were present in `src/` at 6 of the 60.
- **3:** a throwaway script on GR2's graph (no `--dynamic`), before and after ten random merged pull requests each in CellPatcher, MorphoRelate, MorphoCoverage and fiberfeatures (seed 20261226), and `dc7d123`.
- **4:** `python tools/topology.py duplicates BRICK... --across`, the `exact` and `near` lists. The doubtful groups were read in the source; the others were judged by their names, their code being the same.
- **6, 7:** the graph with `--dynamic`; special methods and the vendored settings module left out. All 24 functions nobody calls were looked up by name in source, tests, notebooks and documentation.
- **8:** misses from the 100 pull requests of GR2's validation, one level of callers (31 with at least one changed output found). Firing: 12 random merged pull requests with no recorded change in each of fiberfeatures, MorphoObjects and MorphoEmbed (seed 20261227);
  MorphoRelate keeps its register elsewhere and was left out.
- **9, 10:** GR4's report.
