# Spec #118 preparation: the data-flow gate tried on preprocessing

- **Date:** 15 December 2026.
- **Status:** evidence for the owner's decision. **Nothing is adopted.** No brick has Flow IDs and no gate is
  turned on. This document proposes nothing on its own: the owner's decisions are the
  [open questions](#open-questions-for-the-owner) at the end.
- **Update (22 December 2026):** superseded in part. Flow IDs were dropped in favour of the call-graph tools
  GR1 to GR5 (`docs/gr/`), and the open questions below were answered by the owner's goal 3 in
  the [roadmap](../roadmap.md). The numbers are those of 15 December.
- **Issue:** [Spec #118](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/118), its body and its two
  comments (9 December: the dead ends become findings of the shrink-only baseline; 11 December: role tags).
- **Plan item:** 24 of the 14 December roadmap backlog: show how the gate would work on one brick (preprocessing), as a
  read-only audit.
- **Spec base:** `main` at `777f87a`.
- **Brick audited:** `morphobricks-preprocessing` `main` at `b3f760c1`, read from a `git archive` copy. Nothing was
  written into the brick.
- **Consumers read:** the `main` branch of CellPatcher (`1a8a088`), MorphoCoverage (`6dcfc01`), MorphoEmbed
  (`28d3e72`), MorphoFeature (`c8cd963`), MorphoObjects (`7c3f8d8`), MorphoRelate (`63f635d`), fiberfeatures
  (`3890cc1`) and normalization (`8e9ba0c`). Only their `.py` files and notebooks were read.

## Summary

| Question | Answer on preprocessing |
|---|---|
| How many functions, methods and classes? | 4,950, plus 75 defined inside another function: 5,025 in all, in 429 modules |
| How many are reached by nothing that ships? | **116** (2.3%), about 2,200 lines |
| Of these, real dead code | **15**, about 110 lines |
| Of these, read only by tests | **56** shipped functions read only by preprocessing's own tests, plus **23** in the four `testing*` modules that other bricks' tests import |
| Of these, public API that nothing calls | **16** (about 390 lines): exported by the package, but no route, document or other brick uses them |
| Of these, maintainer tools only | **1** |
| Of these, false positives | **5** (4%): methods that Python's logging or IPython call by name |
| Kept alive only by a "weak" read (`obj.name(...)`) | 1,170 (24% of what is reached): the gate cannot say whether these are used |
| Role-tag findings | 1 maths function calls an `io` function (a false positive), 0 orchestration functions compute maths, 2 registered formulas are used only by other bricks |
| Flow IDs inline in the code | 5,025 IDs; 487 functions need a new docstring; 3,172 docstring summaries would go over 100 characters; 16 files would go over the 600-line limit |
| Runtime | 6 seconds for the whole analysis (standard library only, 190 MB of memory), see [Runtime](#runtime) |

**Short answer:** the dead-end list is small, real and cheap to compute. On this brick, Flow IDs written in the code
cost much more than they bring. The role tags find almost nothing that G4 and G8 do not already catch.

## How the audit was run

A throwaway script (about 800 lines, standard library `ast` only, kept outside the brick) built the map as #118
describes it.

1. **Nodes.** Every function, method and class of `src/morphobricks_preprocessing`, and one node for each module body.
2. **Reads.** A function reads the names its code uses. Calls, callbacks and names passed as arguments count. Imports
   are followed through re-exports. A module body reads what it names at top level, such as a dispatch table. Importing
   a module reads its body, but an `import` line or an `__all__` entry alone is not a read: in #118's evidence, names
   kept only in `__all__` were dead.
3. **Strong and weak reads.**
   - `self.name`, `cls.name` and `super().name` are strong reads of every method of that name in the class's
     inheritance family. The family is the classes linked by inheritance inside the package.
   - `module.name` and `Class.name` are strong reads.
   - Any other `obj.name`, and `getattr(obj, "name")` with a literal name, is a **weak** read of every method of that
     name, as #118 describes.
   - Dotted strings that start with the package name are strong reads. This covers `mock.patch("pkg.mod.f")` and the
     notebook's `importlib.import_module("morphobricks_preprocessing.notebook_ui")`.
4. **Entries** (what ships):
   - the console script `morphobricks-preprocessing` and `python -m`;
   - the three notebooks;
   - the register's Python route callable (`plan_preprocessing`);
   - the 22 Python code blocks of `README.md` and `docs/` (archive excluded);
   - the source files (not tests or tools) of the eight other bricks.
5. **Separate entries**, kept apart so that each dead end can be placed in one category:
   - the public API: the package root's `__all__`, and the `__all__` of the two modules the root exports, `workflow`
     and `settings`;
   - preprocessing's `tools/` and `experiments/`;
   - its tests;
   - the other bricks' tests and tools.

Each node is then placed in the first category that reaches it. In order: strong reads from what ships, then weak
reads from it, then the public API, then tools, then tests, and last "nothing".

## The dead-end count

The table counts top-level functions, methods and classes. A class counts once; its methods count on their own rows.
Line counts do not count a method twice when its class is also listed.

| Category | Count | Lines | What to do with it |
|---|---:|---:|---|
| Real dead code: no reader at all, or only an `__all__` entry or a string with the same name | 15 | ~110 | Remove |
| Shipped code read only by preprocessing's tests | 56 | ~1,030 | Remove, wire it in, or baseline it with a reason |
| Test-support modules (`testing`, `testing_described`, `testing_folder_states`, `testing_spy`) that other bricks' tests import | 23 | ~610 | Declare them as test support, so the gate does not count them |
| Public API that no route, document or other brick calls | 16 | ~390 | Owner: is the public API an entry? |
| Maintainer tools only | 1 | 30 | Declare the tool, or remove |
| False positives: framework hooks | 5 | 30 | A short allow-list of hook names |
| **Total** | **116** | **~2,200** | |

### Real dead code (15)

Nine of these have no reader at all:

- `axes.AxisReview.only_axis_errors`;
- `consumer_discovery.with_reason`;
- `notebook_cellpose_channels.ChannelPicker.current_plan`;
- `notebook_description._DescriptionCard._references_answered`;
- `planes.XycPlane.histograms_with_checks` and `planes.Plane.histogram_with_check`. Only the first calls the second;
- `run_labels.recorded_labels` and `run_labels.labels_from_description`. They are kept only in `__all__`, and only
  the first calls the second;
- `segmentation_cellpose_model.weights_file`. It is kept only in two `__all__` lists.

Six more are kept alive only because a string somewhere has the same text as their name:

- `window_map.map_windows`. The constant `THREAD_PREFIX = "map_windows"` names it, and its only caller,
  `iter_windows`, is read only by tests;
- `run_labels.RunLabels.order`;
- `physical_unit.Layout.named`;
- `run_inputs_semantic.SemanticInputs.images_without_header_channel_names`;
- `channel_identity_model.ChannelIdentityReport.finding`;
- `description_removal.RemovalQuestion.answer`.

#118's rules read only `mock.patch` strings and dispatch tables, not every string, so it would list these six as dead
ends too. On inspection, none of the six has a caller in shipped code.

### Shipped code read only by tests (56, sample)

- **Staged work, waiting for its wiring.** The `InspectionWriter` class (234 lines), `inspection_reduce.reduce_array`,
  `reduce_class_windows` and `reduce_class_array`, `inspection_render.render_overlay`, and
  `inspection_output.reuse_note`. This is ADR 0015's shared inspection writer. Its module docstring calls it "the one
  writer every brick's orchestration calls", and it was merged with B2 (`f17814c7`). On `main`, no preprocessing route
  and no other brick calls it yet; the roadmap's B3 and A4 are still open. A dead end here means "not wired yet",
  not "forgotten", and a baseline reason would say so.
- **An embedding API that nobody embeds.** `PreprocessingNotebook.folder_step` (93 lines) and `axis_step` (49 lines).
  Their docstrings say another brick can embed these steps. 26 and 23 test files call them. The shipped notebook uses
  `steps()` instead, and no other brick's source calls them.
- **Readers and helpers that no shipped code calls.**
  - `description_file.read_description`;
  - `fingerprint.confirm_axes`;
  - `header_preview.header_channels` (43 lines);
  - `run.draft_file.load_draft`;
  - `run.execution.read_execution`;
  - `manifest_files.file_entry_for`;
  - `windows.window_plan`;
  - `preview.mask_thumbnail`.
- **Small properties that only tests read,** about 15 of them:
  - `Draft.publishable`;
  - `RunResult.report_path`;
  - `IntensityReport.high_percentile`;
  - `MaskReport.hierarchy_cycles`;
  - `ModelChoice.builtin`, and others.

These are the case #118 was written for: every current gate passes them, because their tests pass.

### Public API that nothing calls (16)

These functions are exported by the package root or by `workflow`. No route, document code block or other brick
calls them:

- `sources.check_sources` (99 lines);
- `masks.read.read_mask_file` (59 lines);
- `run.preflight.sample_planes`;
- `segmentation_handoff.segmentation_input`;
- `run_inputs_image.LazyImage`;
- `physical_sizes.read_physical_sizes`;
- `planes.read_sample_plane`;
- `dataset.default_repeat_groups`;
- `zarr_input.zarr_available`;
- `metadata.inspect_experiment`;
- `run_inputs_error.RgbNotSupportedError`;
- and the private helpers that only these call.

Whether they are dead depends on a rule the Spec does not have yet: does an exported name count as an entry
([question 3](#open-questions-for-the-owner))?

### False positives (5, and 33 more that one rule removes)

- **Framework hooks (5).** Python's logging calls `emit` on three `logging.Handler` subclasses. IPython calls
  `ShownFirst._ipython_display_` and `CellStop._render_traceback_`. Nothing in the package calls them by name. A short
  list of hook names, like the rule that keeps `__dunder__` methods alive, removes them.
- **Mixins (33, already removed above).** A first version of the script resolved `self.name()` only to the class's
  own method and its bases. It listed 33 notebook methods as dead. They are not: `PreprocessingNotebook` combines
  21 mixin classes, and a method in one mixin calls `self._show_check()` or `super()._todo()` that another
  mixin defines. The rule in step 3 (the whole inheritance family) removes all 33.
- **Dynamic dispatch, registries and `getattr`.** No false positive on this brick. The notebook's
  `import_module("...notebook_ui")` needed the dotted-string rule of step 3.
- **The other direction: what the gate cannot see.** 1,170 functions are reached only through at least one weak read.
  356 of them have a name that two or more methods share, so another class's method may be what keeps them alive.
  A random sample of 12 of the 1,170 all had a real caller. The gate cannot prove this, so a weak reach
  hides dead code rather than raising a false alarm. #118 accepts this ("a method can look alive only because another
  class has a method of the same name").

**False-positive rate:** 5 of 116 (4%) with the family rule and no hook list, and 0 with a hook list. Without the
family rule the list would have 33 more false positives: 38 of 149 (26%).

## The proposed Flow ID scheme

### What #118 proposes

#118 adds `(Flow RG-012)` at the end of the docstring's first line, or a one-line docstring when there is none. Each
file has a fixed prefix, and numbers are never reused, so an ID survives a move or a rename.

The IDs exist so that the map, reviews, ADR traceability tables and audit findings can name a function by a short,
stable ID instead of a line number.

### What it would cost on preprocessing

| Cost | Measured |
|---|---|
| IDs to write | 5,025: 4,950 top-level and 75 nested, against the roadmap's estimate of about 4,700 |
| Functions with no docstring, which need a new one | 487, of which 70 are nested |
| Docstring summaries that would go over the 100-character line limit with ` (Flow PR.RUNI-012)` added | 3,172 of 4,538 (70%). With a short tag like ` (Flow RI-012)`: 2,463. Even 9 characters: 1,348 |
| Files at or under 600 lines today that would go over 600 | 16, if each new docstring and each summary too long for one line adds a line. 17 if every definition gains one comment line |
| Parent functions pushed over 60 executable lines by nested IDs (#118's `code_rules` caveat) | 0. 69 functions have nested definitions, and none is near the limit |

The line-length cost is the largest, and wrapping the summary does not fix it. Ruff runs pydocstyle with the `numpy`
convention:

- D205 requires a blank line right after the summary, so the summary cannot continue on a second line;
- D400 requires the summary to end with a period, so the tag cannot simply come after the period.

So each of those 3,172 summaries would have to be rewritten shorter, by hand or by a script whose wording someone
then reviews. That is a large diff in the brick's most-read text, for no change in behaviour.

### Three ways to write the IDs

The worked example uses three real functions:

- `border_rule.border_labels`: registered maths, called by six other bricks;
- `channel_identity.channel_offsets`: registered maths, its home module;
- `run_labels.recorded_labels`: a dead end.

The prefix scheme in every option is `<brick>.<file>-<number>`, such as `PR.BRD-001`. The brick code (`PR` for
preprocessing) is needed because the IDs are cited across bricks: `border_labels` is imported by CellPatcher,
fiberfeatures, MorphoEmbed, MorphoFeature, MorphoObjects and MorphoRelate. The file code is assigned once, when the
first ID is written, and stays when a function moves.

**Option A: #118 as written (in the docstring).** Because of D400, the tag goes before the closing period.

```diff
--- a/src/morphobricks_preprocessing/border_rule.py
+++ b/src/morphobricks_preprocessing/border_rule.py
@@ -41,2 +41,2 @@
 def border_labels(labels: ArrayLike, name: str = "the mask") -> frozenset[int]:
-    """Return the non-zero labels with at least one pixel on the image border.
+    """Return the non-zero labels with at least one pixel on the image border (Flow PR.BRD-002).
--- a/src/morphobricks_preprocessing/channel_identity.py
+++ b/src/morphobricks_preprocessing/channel_identity.py
@@ -176,2 +176,2 @@
 def channel_offsets(summaries: Iterable[ImageSummary]) -> dict[tuple[str, str], float]:
-    """Return the offset added before the log, per pixel type and channel.
+    """Return the offset added before the log, per pixel type and channel (Flow PR.CHI-004).
--- a/src/morphobricks_preprocessing/run_labels.py
+++ b/src/morphobricks_preprocessing/run_labels.py
@@ -64,2 +64,2 @@
 def recorded_labels(output_folder: str | os.PathLike) -> RunLabels:
-    """Return the IDs of the run recorded in ``output_folder``, or :data:`NO_LABELS`.
+    """Return the run IDs recorded in ``output_folder``, or NO_LABELS (Flow PR.RLB-002).
```

The first two lines still fit in 100 characters (96 and 92). The third would be 103 characters, so its summary had to
be reworded: the cross-reference to `NO_LABELS` was dropped. The rest of that docstring still explains it. The tag
also goes on `recorded_labels`, although the gate lists it as a dead end.

**Option B: a comment line above the definition.** This is #118's JavaScript form, used for Python too.

```diff
--- a/src/morphobricks_preprocessing/border_rule.py
+++ b/src/morphobricks_preprocessing/border_rule.py
@@ -40,2 +40,3 @@

+# Flow PR.BRD-002
 def border_labels(labels: ArrayLike, name: str = "the mask") -> frozenset[int]:
--- a/src/morphobricks_preprocessing/run_labels.py
+++ b/src/morphobricks_preprocessing/run_labels.py
@@ -63,2 +63,3 @@

+# Flow PR.RLB-002
 def recorded_labels(output_folder: str | os.PathLike) -> RunLabels:
```

Docstrings and lint are untouched, and a comment is not an executable line for `code_rules`. The costs are one
line per definition (5,025 lines; 17 files over 600 lines) and an ID that sits apart from the text it names.

**Option C: no ID in the code; a registry file the gate keeps.** The map names a function by `module:qualname`, which
is how G2's baseline keys already name it (`G6 src/pkg/reader.py::check literal ALPHA`, with no line number). A file
in the brick, `tools/flow_ids.toml`, maps each stable ID to its current place:

```toml
# Written by gates.py --flow-ids; never edited by hand. A move or rename goes through --rename (as for G2).
[ids]
"PR.BRD-002" = "morphobricks_preprocessing.border_rule:border_labels"
"PR.CHI-004" = "morphobricks_preprocessing.channel_identity:channel_offsets"
"PR.RLB-002" = "morphobricks_preprocessing.run_labels:recorded_labels"
```

No source line changes. The existing `--rename OLD=NEW` command moves an ID when code moves, as it already moves
baseline entries. A function that disappears keeps its ID retired in the file, so an ID is never reused. An audit
cites `PR.BRD-002`, and the map shows where that function lives today. The cost: a reviewer does not see the ID while
reading the function, and a move that skips `--rename` gets a new ID. The gate can report that as "ID retired, new
ID added in the same change".

**Suggestion for the owner:** use option C, or no IDs at all (`module:qualname`, as G2 does), until an ADR table or
an audit actually needs to cite functions across renames. Option A's 3,172 rewritten summaries are the costliest part
of #118 on this brick, and they are not needed to find dead ends.

## The role-tag findings

The 11 December comment proposes a role tag for each function. By default a function takes its module's layer from
`pyproject.toml` (preprocessing: 1,527 `pure`, 1,613 `io`, 335 `orchestration`, 1,459 `ui`). A function registered in
`[[math]]` takes the tag `math` (16 functions). The comment proposes four checks; here is what each finds on
preprocessing, using strong reads only.

1. **Dead ends.** See above.
2. **Call direction** ("`math` never calls `io`, `ui` or `orchestration`; orchestration computes no maths").
   - **One `math` → `io` call:** `recorded_sizes.header_sizes` builds a `physical_sizes.PhysicalSizes` record. That
     module is tagged `io`, but building the record reads no file. **False positive.**
   - **Orchestration that computes: 0 real findings.**
     - `he_tissue_array._computed` calls `numpy.moveaxis` and `numpy.ascontiguousarray` (array layout, not maths).
     - `window_map.map_plan` calls `numpy.prod` of a shape.
     - The other four calls are in the `testing*` modules, which build test data.
   - **Not proposed by the comment, but measured:** 29 `pure` functions make 38 calls to a function in an `io`
     module. Nearly all
     of them call a helper that does no I/O but sits in an `io` module: `planes.format_bytes`,
     `shell_words.quote_word`, `metadata.named_axes`. A few come from family dispatch, such as error classes that run
     `super().__init__`. This shows the cost of module-level tags: a function-level check needs a tag override on
     each such helper, or moving the helpers. G8 already checks imports between layers and found nothing here.
3. **One core, one orchestration, thin routes.** For every formula that both the CLI and the notebook reach, at least
   one orchestration function is shared by both paths, so the check would pass. It is weak as built: following module
   imports gives some formulas about 200 orchestration "ancestors". A real check needs a call-only graph. That is more
   code, not more evidence.
4. **Formula coverage** (each registered formula is reached by a shipped route).
   - **11 of 16** are reached by strong reads from both the CLI and the notebook.
   - **3** are reached only through weak reads: `histogram_metrics`, `BlockSums` and `label_binary`.
   - **2** are reached by no preprocessing route at all: `masks.check_object_set` and `border_rule.border_labels`.
     They are shared maths that preprocessing owns for other bricks (ADR 0014 S8), and six other bricks call
     `border_labels`. As written, check 4 would flag correct code, unless a use by another brick counts as a route
     ([question 9](#open-questions-for-the-owner)).

**What the role tags add on this brick:** no real finding that G4 (primitive calls outside their homes) and G8 (layer
imports) do not already give. Their cost is a tag vocabulary, overrides wherever a module mixes roles, and false
positives wherever a module's layer is coarser than its functions.

## Cost and benefit

### Benefit

On preprocessing:

- 15 dead functions (about 110 lines);
- 56 shipped functions (about 1,030 lines) that only tests read, including a 93-line and a 49-line notebook method;
- 16 exported functions (about 390 lines) that nothing calls.

No current gate (G1 to G14, `code_rules`) reports any of them. This matches #118's first run on AIC-Turku-database
(37 dead functions, about 470 lines). The list is also a review aid: the staged ADR 0015 code shows up as "not wired
yet", which a reviewer can check against the plan.

### False-positive rate

- 4% (5 of 116) before a hook list, and 0% after it, on this brick.
- The mixin rule (inheritance family) is necessary. Without it, the rate is 26%.
- Bricks with plugin entry points (MorphoFeature providers) or registries will need declared entries. #118 says so,
  and this brick did not exercise it.

### Maintenance burden

- **One-off:**
  - declare the entries in the register: CLI, notebooks, routes, test-support modules, public-API policy;
  - write a first baseline of the dead ends with reasons;
  - or remove the 15 real ones first.
- **Ongoing:**
  - a new function must be reached by an entry in the same change, or carry a baseline entry with a reason;
  - a move or rename runs `--rename`, as G2 already requires.
- **Flow IDs:** inline IDs (options A and B) add an ID to every new function forever, and option A also limits the
  wording of every summary. Option C adds nothing to the code.
- **Consumers:** the hard part. A brick's CI cannot see the other bricks' sources: ADR 0014 S10 gates read static
  files only, offline. Without consumer reads, everything preprocessing exports only for other bricks becomes a dead
  end, such as `RunInputs`, `border_labels` and the `testing*` modules. See
  [question 5](#open-questions-for-the-owner).

### Runtime

The whole analysis takes 6 seconds on one core (5.9 s of CPU), with 190 MB of memory, standard library only. It
parses and links 429 modules (about 112,000 lines), the brick's tests and tools, the three notebooks and 22 document
code blocks, and reads the eight consumer bricks. Most of the time is parsing. This is small next to the brick's test
suite. The measured run, through the machine queue, is recorded in [Reproducing](#reproducing).

### How it fits ADR 0014's gates

ADR 0014 now has G1 to G14 (S10 added G11 to G14 on 6 December 2026). The draft documentation gates are D1 and D2. So
#118's gate would be **G15**.

| Gate | Fit |
|---|---|
| G1 (runs in check and CI, a gate that cannot run fails) | Same: `gates.py` would run G15 with the others |
| G2 (baselines only shrink) | The 9 December comment's shape: one `G15 file::function dead end` entry per finding, in `gates_baseline.json`. `--rename`, `--lower-baseline` and `Owner-decision:` trailers work unchanged |
| G3 (register) | The entries table would join the register. Check 4 (formula coverage) reads `[[math]]` |
| G4, G8 (primitives, layers) | Already cover what role-tag check 2 would find on this brick |
| G5 (duplicates) | Complements it: G5 finds code written twice, G15 code used zero times |
| G9 (thin wrappers, notebooks) | Its notebook parsing gives the notebook entries. The notebook's `import_module` strings must be followed |
| G10 (routes) | `[route_callables]` and `[[routes]]` are already the route entries |
| G14 (route tests compare) | Unaffected |
| `code_rules` | #118's nested-docstring caveat does not matter here (0 functions affected). It matters only for option A |

## Open questions for the owner

1. **Accept #118's dead-end gate (G15)**, with findings in the G2 baseline as in the 9 December comment? Or keep it as
   an audit tool that is run by hand?
2. **Roadmap question 5: before or after Stable 2?**
   - The preprocessing roadmap disagrees with itself. The Stable 2 goal says preprocessing "passes the Spec's
     data-flow gate once the Spec adopts it". The status table says "Proposal; after the coordinated release". The
     order says workstream E (E1 to E5) is blocked until the Spec adopts #118.
   - **Evidence for "after":** a new gate means a Spec change and a re-pin of every brick. The 11 December comment
     itself places it after the coordinated release (Spec #120). Questions 3 to 7 need answers first.
   - **Evidence that part of it can come before:** removing the 15 real dead functions needs no gate. Neither does
     deciding what to do with the 56 test-only ones. Either can be an ordinary Stable 2 cleanup PR.
   - **The owner chooses:**
     - (a) all after Stable 2, and drop "passes the data-flow gate" from the Stable 2 goal;
     - (b) the gate after, with a one-off cleanup in Stable 2;
     - (c) the gate in Stable 2.
3. **Is the public API an entry?** If yes, the 16 exported but unused functions pass, and so does any future export.
   If no, they are findings, and each must be used, documented in a code block, or baselined.
4. **Test-support code shipped in the package.** Other bricks' tests use the `testing*` modules (23 definitions) and
   the notebook embedding steps (`folder_step`, `axis_step`). Should they be declared entries, moved out of the
   package, or count as dead ends?
5. **How does a brick's offline CI know what other bricks use?** Options:
   - the Spec regenerates a list of each brick's imports from the other bricks at every re-pin;
   - each brick declares the names it provides to others in its register;
   - the gate runs only in the Spec, across all bricks.
6. **Flow IDs:** option A (#118 as written; 5,025 IDs, about 3,172 summaries rewritten), option B (a comment line),
   option C (a registry file, no code change), or none (`module:qualname`, as G2)?
7. **Weak reads:** accept that 1,170 functions (24%) cannot be checked without type inference, and that a weak reach
   counts as alive?
8. **Role tags:** adopt any of the four checks? On this brick they found no real problem that G4 and G8 miss. If yes,
   is a `pure` function calling a helper in an `io` module a finding (38 here)?
9. **Formula coverage:** does another brick's use count as a route for shared maths (ADR 0014 S8), such as
   `border_labels` and `check_object_set`?
10. **Hooks and staged work:** a Spec list of framework hook names (logging `emit`, IPython `_ipython_display_`,
    `_render_traceback_`)? And may staged work, such as ADR 0015's inspection code before B3, be baselined with the
    reason "not wired yet"?

## Reproducing

The script and its output are not committed: they were a one-off, read-only audit. To repeat it:

1. Take a `git archive` of the brick at `b3f760c1`, and of the `.py` and `.ipynb` files of the eight consumers at the
   commits above.
2. Parse the package with `ast` and build the reads and entries of [How the audit was run](#how-the-audit-was-run).
3. Classify every node in the order given there.

Measured run, through the machine queue (job `spec118-flowmap`, 15 December 2026): 6.0 s wall clock, 5.9 s of
CPU and 187 MB peak memory under `/usr/bin/time -v`, with Python 3.14. It gave the same lists as the development runs.

If the owner accepts G15, the implementation belongs in `tools/gates/` with a refuse-and-accept test for each rule
(ADR 0014 S9), not in this script.
