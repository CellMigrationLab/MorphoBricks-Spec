# ADR 0016: federated documentation for people and analysis agents

- **Status:** Proposed, 8 December 2026. Owner requested a joint documentation strategy, a compact primary reading path, standalone usability, LLM-friendly documentation and initial README/entry-guide gates, including an application figure. After the review of this PR, the owner approved the D1/D2 rules S1-S7, S9 and S10 (8 December 2026, D-E) and the real-data figure rule S8 (decision 84) and deferred D-G until after the coordinated release. Acceptance and rollout are separate decisions. On 15 December 2026 the owner decided that D1 and D2 block a release (D-E, S11, in force). On the same day they accepted the clarification of what a user notebook is (S6). The rest of this ADR stays proposed.
- **Applies to:** morphobricks-preprocessing, morphobricks-normalization, CellPatcher, MorphoObjects, MorphoRelate, fiberfeatures, MorphoEmbed, MorphoFeature and MorphoCoverage. MorphoBricks-Spec owns the standard; it is not itself an analysis brick subject to D1/D2.
- **Base:** Spec main `cfc6990568609a46cdc3501e762e4ed07c22e420`.
- **Companion:** [Proposed documentation standard](../documentation-standard.md) specifies the literal initial headings, figure convention and check behaviour. [ADR 0014 S9](0014-single-route.md#s9-one-gate-tool-shared-by-every-brick) supplies the central ownership and vendoring model. No scientific contract, implementation, default, output or supported route is amended by this ADR.

## Context

The bricks explain many of the same experiment concepts independently. Their documentation varies from concise READMEs to extensive guides, scientific catalogues and technical records. Long navigation trees obstruct a new biologist, but the detail is valuable for specialists and LLM agents. Rewriting or moving all the existing files at once risks breaking tested examples, generated references, anchors and scientific definition hashes.

A shared website should ultimately let a reader navigate the ecosystem as one manual without transferring ownership of each brick's material to a separate repository. The website is a presentation of the source documentation, not a second manual. A reader who uses only one brick must still be able to work directly from that repository.

Precedents inspected on 8 December 2026:

- [FiberFeatures developer documentation](https://github.com/CellMigrationLab/fiberfeatures/blob/7de7a10d4ae089a60e0613f0238401a9851195c2/docs/developer/README.md): generated settings and feature references, executable examples and definition hashes.
- [NucleiSky README](https://github.com/CellMigrationLab/NucleiSky/blob/bd02f1015ff8524cc119bd70113180530a80ceae/README.md) and [documentation index](https://github.com/CellMigrationLab/NucleiSky/blob/bd02f1015ff8524cc119bd70113180530a80ceae/docs/index.md): scientific illustrations, route selection and explicit QC and calibration warnings.
- [LabConstrictor README](https://github.com/CellMigrationLab/LabConstrictor/blob/f66360ccd72e6e5b81a3bb13f3bff8addc91fbcd/README.md) and [LabConstrictor-Site source ownership](https://github.com/CellMigrationLab/LabConstrictor-Site/blob/c19e09c3c006824aca93f173c5ca0fe9cfe6a0cf/README.md): edit a guide in the repository that owns it; assemble and validate the site at build time. Its [critical-guide checker](https://github.com/CellMigrationLab/LabConstrictor-Site/blob/c19e09c3c006824aca93f173c5ca0fe9cfe6a0cf/scripts/lcsite/guide_shape.py) motivates the labels “Before you start”, “Check that it worked” and “If something does not work”. Its [LLM index generator](https://github.com/CellMigrationLab/LabConstrictor-Site/blob/c19e09c3c006824aca93f173c5ca0fe9cfe6a0cf/scripts/lcsite/llms.py) is a precedent, not a dependency.

## Proposed decisions

### D-A. Source ownership and standalone use

There is no new repository at this stage. MorphoFeature hosts the common user documentation under `docs/morphobricks/`, separate from its own orchestration documentation. MorphoBricks-Spec owns the documentation standard and normative technical contracts. Every brick owns its methods, usage, settings, outputs, limitations, scientific figures and validation evidence.

A user need not install MorphoFeature to use another brick independently within that brick's actual capabilities. Document dependencies, supported interfaces and integration-only capabilities explicitly. A pure library is not required to provide a CLI, folder entry or notebook. The documentation must not claim that accepted but unimplemented ADRs are released functionality.

Explain shared concepts once, briefly introduce them locally when a reader needs them and link to their authoritative explanation. Retain essential prerequisites and safety/scientific warnings at the point of decision. Do not copy entire settings tables, scientific formulae or output contracts into the common guide.

| Owner | User-facing subject |
| --- | --- |
| MorphoFeature, shared documentation | Ecosystem navigation, general workflows, shared terminology, reproducibility concepts |
| Preprocessing | Experiment preparation, identities, axes, channels, calibration records, masks and validated runs |
| Normalization | Intensity transformation methods, statistics, scopes and scientific consequences |
| CellPatcher | Patch geometry, selection, sampling and extraction |
| MorphoObjects | Intrinsic shape and intensity measurements |
| MorphoRelate | Relationships, compartments and colocalization |
| FiberFeatures | Fibre organisation, orientation and spatial measurements |
| MorphoEmbed | Learned representations, model inputs and interpretation |
| MorphoFeature, package documentation | Orchestration, combined analysis and integrated outputs |
| MorphoCoverage | Sampling adequacy, statistics and coverage |
| MorphoBricks-Spec | Normative contracts and standards; not a second user manual |

Shared glossary definitions must agree with the applicable Spec and current release. Brick-specific definitions remain owned by their scientific registry or catalogue. An ownership conflict is reported, not settled by silently modifying the contract.

### D-B. Essential reading path and advanced material

Every brick has the same layout (owner decision of 8 December 2026, S9; release brief Phase 4). The first round standardises the root README and a single practical entry guide, and moves the detailed user material into one indexed advanced layer, without an unsafe bulk physical move.

| Source path | Purpose | Phase |
| --- | --- | --- |
| `README.md` | Scientific overview, applications with figure, inputs, outputs, entry guide, limitations, documentation links | Migration: D1 |
| `docs/usage.md` | Complete basic standalone analysis and result checks | Migration: D2 |
| `notebooks/` | The user notebooks, and any other notebook, each classified in the register (D-E, S6) | Migration: D2 reads the register |
| `docs/advanced/README.md` | Index of the detailed user documentation: guides, the CLI and its reference, settings and feature catalogues, methods, validation | Migration, when such material exists |
| `docs/advanced/` | The detailed user pages the index lists | Migration |
| `docs/developer/` | Development, implementation and maintenance (with a `README.md` index) | Migration, when such material exists |
| `llms.txt` | Discovery index for analysis agents | Later |

Only D1 and D2 are mechanical gates. Create no empty directory and no template or placeholder page: a brick with no advanced material (normalization today) has no `docs/advanced/`. When `docs/advanced/README.md` exists, the README's **Documentation** section links it (D1). Existing detailed user guides, specialist workflows, CLI instructions, full catalogues, mathematical methods, validation and examples belong in `docs/advanced/`; development and maintenance material belongs in `docs/developer/`. Move existing detailed pages to `docs/advanced/` by default, preserving content and recording old-to-new paths and anchors in the migration report.

**Retained canonical paths.** If a move would break generated references, executable examples, scientific definition hashes, incoming links or protected anchors, the page stays at its existing path. `docs/advanced/README.md` then links it at that path, in the same list as the moved pages, with a one-line reason (for example "kept at `docs/guides/cells.md`: `tests/test_guide_examples.py` runs its blocks by path"). There is no copy and no stub or redirect page; D1's link check (S5) keeps those links resolving.

**Protected anchors.** An anchor that a generator, a test or another repository links (for example fiberfeatures' generated references link `docs/README.md#analysis-guides` and `#index`) is listed in the brick's register, `[documentation] protected_anchors = ["docs/README.md#analysis-guides", ...]`; D2 fails when one no longer resolves. A page that holds such an anchor is not rewritten without keeping it. When a level-2 README section is demoted to make room for the required ones, keep its heading text: GitHub's slug does not depend on the level, so the anchor survives. Historical decisions, superseded designs and maintainer records stay apart from the user documentation (for example in `docs/archive/`). Advanced documentation is current and maintained.

Do not rewrite all documentation in this phase. Inventory existing material, preserve it, establish the compact primary route and let the owner edit the scientific prose afterwards. Preserve executable code blocks and markers, generated references, stable links and anchors, exact API/settings/feature names, units, tolerances and provenance. Record discrepancies for review. Never edit generated files by hand or alter scientific definitions to make an editorial change pass. The newly required tagged installation and Python-first example may need deliberate changes to existing examples: make those changes explicitly, verify them against the documented release, and retain the original valid CLI examples in advanced documentation.

### D-C. Shared user documentation

Proposed MorphoFeature source layout (not created by this PR):

- `docs/morphobricks/README.md`: ecosystem overview, which brick to choose, independent and combined analyses.
- `docs/morphobricks/getting-started.md`: select, install, prepare, configure, validate, execute, inspect; link to exact brick workflows.
- `docs/morphobricks/preparing-your-data.md`: experimental design, identities, axes, channels, masks, calibration, preprocessing and normalization concepts; link to the owners.
- `docs/morphobricks/understanding-results.md`: observations, identities, units, applicability, missingness, exclusions, QC, provenance and downstream analysis. Cells, patches and fields are not automatically independent biological replicates.
- `docs/morphobricks/concepts.md`: concise glossary with stable anchors grounded in the applicable Spec.

The source of the documentation is accessible as Markdown independently of any website or installation. Cross-references to version-sensitive behaviour name a compatible release or exact revision; label development links as such. Avoid linking to a not-yet-published path. Keep the local guide navigable even without the shared site.

### D-D. Agentic image analysis

Humans and agents use the same documentation and public interfaces. The primary guide must enable a reader to choose the tool, check supported inputs and missing information, install, configure, validate, run, find outputs and assess results. Explain what decisions require user confirmation and which defaults are legitimate. An agent must not invent axes, calibration, channel or mask identities, silently substitute inputs, or treat a successful exit as proof of biological validity.

Later add a concise root `llms.txt` per brick and an ecosystem index in MorphoFeature, preferably generated from authoritative navigation. Index essential and advanced guidance and existing structured resources (settings declarations, consumer/provider manifests where implemented, feature registries, output contracts, structured refusals and run records). Do not duplicate their scientific content, require a new metadata schema or imply every resource exists in every release. Keep `AGENTS.md` for maintainers separate from documentation for analysis agents. No separate agent-specific scientific implementation.

### D-E. Initial mechanical gates, D1 and D2

Only D1 and D2 are implemented in this proposal. D1 requires the literal README structure, a representative scientific application figure with accompanying text and a direct local link to the entry guide. D2 requires the literal entry-guide structure, including an explicit tagged GitHub pip installation of the brick, a Python example, the notebook link or the absence statement, result checks and troubleshooting. Both require non-empty sections, one title and predictable ordering. Optional level-2 sections follow required ones; subsections are allowed. The application figure is a repository-local asset with alt text, not a CI badge or logo. Shell examples in the two essential pages are restricted to the canonical tagged MorphoBricks pip installs and, in the entry guide only, a MorphoBricks brick's console commands (S3, owner decision of 11 December 2026). Development installation, special environment setup, CLI reference and other shell commands are advanced material, not removed functionality.

The owner approved these rules on 8 December 2026 (review of this PR, S1-S7, S9, S10; S8 by decision 84). Each rule but S8, which is reviewed, is checked by the draft and has positive and negative tests:

- **S1, install tag.** In **Installation**, the brick's own install names the tag `vX.Y.Z` where `X.Y.Z` equals the package version (static `[project].version`, or the literal `version=` of a legacy `setup.py`). D2 reads the brick's existing tags with `git tag` in the checkout. Either `vX.Y.Z` is one of them, or **Installation** contains, on its own line in visible prose, exactly `Upcoming release: vX.Y.Z is not tagged yet.`, and `X.Y.Z` is newer than every existing `v` tag. The line is refused once the tag exists. It therefore stays in the commit that is tagged and is removed in the first commit after the tag (owner decision of 15 December 2026; this sentence said "in the release commit" before, which the check cannot accept: without the tag and without the line, D2 fails). A checkout with no `vX.Y.Z` tag, or where `git tag` cannot run, fails rather than skips: the CI job must fetch tags (`fetch-depth: 0` or `git fetch --tags`). The same holds for every other install of the brick that names a version, wherever it appears in `README.md` or `docs/usage.md` (a `git+https://` or `git+ssh://git@` requirement `github.com/CellMigrationLab/<brick>@<tag>`, organisation in any case, `www.` included; a `github.com/CellMigrationLab/<brick>/archive/refs/tags/<tag>.zip` URL, or the same archive from `codeload.github.com`; or a `<brick>==X.Y.Z`, `~=`, `>=` or (on an `add` line) `@X.Y.Z` pin on a `pip install`, `uv pip install`, `uv add`, `pipx install`, `poetry add`, `pixi add` or `pdm add` line), in any fence, inline code or prose: never an invented tag. An install of another brick is checked for its form only.
- **S2, Python example.** The first `python` fence of **Your first analysis** has the marker `<!-- usage: first-analysis -->` on the line directly above it (the convention of fiberfeatures' `tests/doc_blocks.py`). It parses; it imports the brick's package (the register's `[brick] package`, else the distribution name with `_`); and it calls a name of that package's literal `__all__`, read statically from `<source>/<package>/__init__.py`, as `from package import name` then `name(...)` or `import package` then `package.name(...)`. It imports no `subprocess` and refers to no `subprocess.*`, `os.system`, `os.popen`, `os.exec*`, `os.spawn*` or `get_ipython`, after resolving imports and aliases (`from os import system`, `import os as o`, `__import__("os")`). The brick's own tests must find the marked block in `docs/usage.md` and run it on a fixture, substituting only the input and output paths; the migration adds that test, and the brick's test suite in its CI enforces it, not a Spec gate. D2 checks only what it can see statically: the marker, the import and the public call, not execution.
- **S3, fences.** Every fenced block in the two pages has a language label, including fences inside `<details>` and other Markdown-bearing HTML containers and inside blockquotes, nested ones included (`> ```bash`, `>> ```bash`). The shell restriction applies to every shell fence: `bash`, `sh`, `shell`, `zsh`, `fish`, `pwsh`, `powershell`, `cmd`, `bat` and `console` alike. In a `console`, `shell-session` or `shellsession` fence a leading prompt (`$ `, `> `, `PS> `, `% `) is removed and, when the fence uses prompts, unprompted lines are output and ignored, so `$ python -m pip install "<requirement>"` followed by its output passes and `$ <brick> run ...` fails. An unprompted line that starts with a command word, exactly as written (`python`, `pip`, `uv`, `conda`, `git`, `cd`..., a brick's name or one of the brick's `[project.scripts]`; `Python 3.11 detected` is output), and not followed by a version (`<brick> 0.9.0 installed` is output), is a command written without its prompt, not output, and is checked. A `text` block is left to review.
  - **S3 amendment, brick commands.** Owner decision of 11 December 2026 ("Allow CLI in usage.md"): in `docs/usage.md`, a shell line may also run a MorphoBricks brick's console command, so that each example can be shown both as Python and as the command line (for example `fiberfeatures check`, `fiberfeatures run`, `morphobricks-preprocessing describe`). D2 accepts a line whose first word, exactly as written, is one of the brick's own `[project.scripts]` or a console script that a brick declares (`BRICK_COMMANDS`: `cellpatcher`, `fiberfeatures`, `morphobricks-preprocessing`, `morphocoverage`, `morphoembed`, `morphofeature`, `morphoobjects`, `morphorelate`, read from each brick's `main` on 11 December 2026; normalization declares none), so `morphobricks-preprocessing` may appear in fiberfeatures' guide. The line holds no `;`, `&`, `|`, backtick, `$` (expansion or substitution), `<` or `>` (redirection or process substitution) once its `<placeholder>` words (`<run folder>`, `<input>`) are removed; a line ending in `\` continues the command, and its continuation is checked with it. Python stays first: the marked Python example of **Your first analysis** (S2) is still required, and the command line is its alternative, never its replacement; by convention each form sits in its own collapsed `<details>` section, which review checks, not D2. Every other shell line stays refused in both pages: `git clone`, `cd`, `pip install -e`, an untagged install, `python -m <brick>`, a path such as `./<script>`, another tool's command. `README.md` keeps the original restriction.
- **S4, non-empty.** A required section holds at least one line of prose with at least three words, outside code, comments and HTML. Words in inline code do not count. A line that starts with `TODO`, `TBD`, `FIXME`, `WIP`, `XXX`, "placeholder" or "coming soon", a line that starts, after markup, with `TODO`, `TBD` or `FIXME` in any case (`todo:`, `**TODO**`, `[TODO]`), a line holding a bracketed or bold marker (`[TODO]`, `(TBD)`, `**FIXME**`), a lone punctuation mark, and an HTML-only line do not count, and neither do fenced or indented (four-space) code alone.
- **S5, links.** Every relative inline link and image in the two pages resolves inside the repository, and a `#anchor` into a Markdown file names one of its headings (GitHub slug) or `<a id>` anchors. The rules are those of `tools/check_doc_links.py`, now shared from `tools/gates/doc_links.py` so that bricks receive them. Fences indented inside list items are code; a root-relative link (`/docs/usage.md`) resolves against the repository root; an angle-bracket destination (`<docs/my guide.md>`) is unwrapped. External URLs are not fetched.
- **S6, notebooks.** The brick's register classifies every `.ipynb` under `notebooks/` exactly once, in `[documentation] user_notebooks` or `other_notebooks` (repository-relative paths; either list may be empty). A user notebook exists under `notebooks/` and has a code cell; a verification, benchmark or probe notebook is an other notebook. A user notebook is one intended to perform a legitimate scientific task (single-image exploration, quality control, a standard analysis, parameter optimisation); it need not analyse a complete dataset. `other_notebooks` is reserved for internal tests, development probes, benchmarks and regression verification. This clarification was accepted by the owner on 15 December 2026. It replaces FiberFeatures decision 98 (8 December 2026), which listed single-image notebook 01 under `other_notebooks` because it is not a dataset analysis. When `user_notebooks` is not empty, **Your first analysis** links at least one of them, links no other notebook, and does not state an absence. When it is empty, the section states exactly `No user-facing notebook is available.` and links no notebook. Link paths are normalised (`./`, `..`, `#fragment`) before they are classified, and a link to a notebook outside `notebooks/` is never a user notebook. A brick without a register, or without both lists, fails. The notebook-link requirement allows this absence statement (owner-approved S6).
- **S7, install flags.** The only index flag allowed is the PyTorch CPU wheel index, in exactly this one-line form: `python -m pip install --extra-index-url https://download.pytorch.org/whl/cpu "<requirement>"`. Another index (for example `/whl/cu121`), `--index-url`, the flag after the requirement and a continued line are refused; GPU and special setup belong in the advanced documentation.
- **S9, layout.** D1 requires the **Documentation** link to `docs/advanced/README.md` when that file exists, and D2 requires every `[documentation] protected_anchors` entry to resolve (D-B). An entry names a non-empty anchor of a Markdown (`.md`) file; `file.md#` or an anchor of another file type is refused, never skipped.
- **S8, real-data figures.** Approved by the owner (decision 84). The application figures of normalization, preprocessing, MorphoCoverage, MorphoEmbed, MorphoFeature and MorphoRelate are made from real microscopy data, and the owner reviews each one. A synthetic or misleading figure is never presented as real data. D1 checks only that the figure exists (a local image with alt text); S8 is reviewed, not checked.
- **Known limits.** S2 is a static check: dynamic shell-outs (`getattr(os, "system")`, `exec`, `sys.modules`, `asyncio` subprocesses, `pty`) are not caught; the brick's own test run of the example is the backstop. A CLI command inside `<pre>` (or another literal HTML container) is not checked by the shell restriction; review covers it. In a prompted `console` fence, an unprompted command that starts with a word D2 does not know as a command (another tool's name) is read as output. S1 holds an install that names a version: a `<brick>==X.Y.Z` line with no install command (a `text` fence that lists requirements) and a branch or commit reference that does not start with a digit (`@main`, `@abc1234`) in prose are not checked; in a shell fence they fail the shell restriction anyway. A commit reference that starts with a digit (`@2f1eaaa`, `codeload.github.com/.../zip/2f1eaaa`) is read as a version and refused as a wrong tag. (Spec issue 111.)

**S10, activation.** The gates keep the names D1 and D2. They are vendored into every brick with the rest of `tools/gates/` (ADR 0014 S9), but are inactive there: `python -I tools/gates/documentation.py` prints that they are inactive and exits 0 until the brick's `tools/gates_register.toml` opts in with

```toml
[documentation]
adopted = true
user_notebooks = ["notebooks/Example/Example.ipynb"]
other_notebooks = []
protected_anchors = []  # optional
```

A brick opts in in its migration PR: it adds this table and runs `python -I tools/gates/documentation.py` in the CI job that runs its gates, with tags fetched. `adopted` is `true` or absent; any other value, an unknown key or a list that is not a list of strings is a finding, so a typo never switches the gates off. `--audit` checks a brick that has not opted in. D1/D2 findings cannot be baselined: the checker has no baseline file or option, and when it joins `gates.py` it joins the never-baselined problems (like G1 and G3), and removing `adopted = true` becomes a register loosening that G2 refuses. That runner integration waits for Spec #110, which changes `gates.py`; it is not part of this PR. No brick is opted in by this PR.

**S11, release (owner decision of 15 December 2026, in force).** D1 and D2 block a release: a brick's version is not tagged while either fails. They are checked on the commit to be tagged, with its tags fetched, by `python -I tools/gates/documentation.py --audit .`, which also checks a brick that has not opted in (S10). An exit status other than 0 blocks the tag. The upcoming-release line of S1 passes, as S1 says. This decision does not make D1/D2 blocking for every pull request; whether a brick's pull requests run them is still S10's opt-in.

The draft [checker](../../tools/gates/documentation.py) uses the standard library and the local `git`, reads source Markdown offline, and produces stable findings. [Unit tests](../../tools/test_documentation.py) cover accept/refuse fixtures. It does not determine scientific accuracy, completeness or figure relevance; those are reviewed. It does not check release compatibility, execute the example, or prove that a notebook is correct. It recognises a restricted portable Markdown convention, not all rendered Markdown. Do not conflate source checks with website validation. No checks for advanced guides beyond their index link, prose length, vocabulary, settings/features, notebook synchronisation or example execution are imposed now.

### D-F. Future website

When the shared and per-brick essential documents are reviewed, build a unified site following LabConstrictor-Site's federated pattern. No new website or repository now; the future site host and build tooling remain to be decided.

1. Keep a central navigation/source registry (brick, repository, source path, compatible release/commit, title and destination URL). For a stable site, lock exact compatible revisions, including the shared MorphoFeature pages and Spec links; a separately labelled development preview may follow branches. Record the source revision of every imported page.
2. Fetch source-owned Markdown and associated images at build time; keep original attribution, licence, alt text and source links. Do not publish private or unlicensed content without permission. A build must not execute imported analysis code or trust instructions embedded in imported content.
3. Rewrite relative links and asset paths to site destinations where imported, and to the appropriate revision on GitHub otherwise. Preserve stable anchors and redirects for moved addresses. Build searchable navigation: ecosystem overview, shared workflow, each brick's essential pages, then advanced/reference/developer destinations.
4. Generate the site's LLM discovery index and search index from the same navigation and versions; avoid a hand-maintained duplicate manual. The static site may use MkDocs or another suitable generator.
5. Check missing sources, link/anchor/asset integrity, revision consistency and rendered critical-guide headings in a separate build job. Fail required-page builds visibly and retain the last successful deployment on failure. Keep the local D1/D2 checker network-free.

Publication is not a prerequisite for standalone package documentation. Each repository stays the source of truth; edit at the source, not in generated site pages.

### D-G. Consistent notebooks and owner-maintained shared cells (deferred until after the coordinated release)

**Deferred.** Owner decision of 8 December 2026 (release brief, Phase 3): nothing in this section is implemented before the coordinated release. It records the planned design; it is not a requirement on any brick or notebook today.

The same operation must be presented consistently wherever it appears. Extend ADR 0014's one-core, one-orchestration and thin-wrapper principles to notebook composition. Do not make a new scientific pipeline in a notebook or duplicate a shared workflow in different bricks.

#### User-facing notebook structure

Use the same sequence, names, descriptions and visual conventions where the steps apply:

1. Install or check the pinned compatible release set in the active environment.
2. Connect storage (optional; e.g. Google Drive in Colab).
3. Prepare the experiment or select an existing validated preprocessing run (when the analysis consumes an experiment).
4. Select the brick's settings and preview/check the inputs where supported.
5. Run the brick's public orchestration.
6. Inspect results, refusals, exclusions and quality-control outputs.
7. Generate a MorphoCoverage report when the output is eligible and the user requests it.

A direct-array notebook or a library-only workflow need not acquire folder handling, preprocessing or reporting merely to conform. Document supported steps; distinguish a step that is not applicable from one not yet implemented. Every user-facing notebook is linked from the relevant documentation and follows the supported Python route. Avoid shell/CLI calls in analysis cells; installation/bootstrap is a separately reviewed shared environment operation, not a second analysis route.

#### Ownership and composition

| Shared operation | Source owner | Consumer responsibility |
| --- | --- | --- |
| Run the experiment-preparation workflow | morphobricks-preprocessing | Include the same maintained preprocessing cell(s) and accompanying instructions when preparing a raw experiment; call the owner's public API. |
| Select and validate an existing preprocessing run | morphobricks-preprocessing | Include the same maintained selection/check component when consuming an existing run. Do not rerun preprocessing merely to satisfy the layout. |
| Report on extracted feature data | MorphoCoverage | Include the same maintained report-configuration, execution and display/export cells. A brick provides its own explicitly validated handoff, not a private implementation of the report. |
| Package-specific analysis and preview | the analysing brick | Bind inputs, settings and results to the common interfaces; implement analysis in the owning package, not the shared cell. |
| Common notebook conventions and synchronisation/check tooling | MorphoBricks-Spec | Adopt the shared tooling; environment/bootstrap and storage cell ownership to be assigned after inventory. |

Use the same source cell for the same operation, not a manually edited look-alike. A reusable cell is a thin presentation/parameter-binding layer calling the owner's public orchestration or approved display API. If a current owner cell embeds substantial logic, migrate that logic into its package before sharing it widely. The source owner maintains the cell code and the matching instructions. A consumer passes its paths, dataset or report configuration in separate explicitly defined inputs; it must not patch the shared cell to change its defaults. If genuinely different operations require different components, give them different stable roles rather than pretending they are identical.

For report handoff, preserve the declared observation unit, feature columns, identities, confirmed repeat grouping, and the complete acquired-FOV table (including fields without measured objects) as required by the applicable MorphoCoverage contract. Do not infer the biological replicate, silently choose a readout/control, fabricate fields or impute missing measurements. The owner defines the supported handoff and configuration; report construction, checks and export belong to MorphoCoverage. A notebook that has no eligible report output does not pretend to support one.

#### Synchronise at build/release time, not by executing moving remote code

MorphoFeature already provides a concrete precedent: [tests/test_e2e_notebook_file.py at cc72e383](https://github.com/CellMigrationLab/MorphoFeature/blob/cc72e383059687820fba35f736185d361f4acffb/tests/test_e2e_notebook_file.py) checks copied MorphoCoverage cells against pinned vendored source notebooks and source hashes. It also checks a mirrored preprocessing start cell; a mirrored or adapted cell is a migration target, not proof of byte-identical sharing. The [coverage report test](https://github.com/CellMigrationLab/MorphoFeature/blob/cc72e383059687820fba35f736185d361f4acffb/tests/test_notebook_coverage_report.py) illustrates why the pinned coverage release and confirmed repeat grouping matter.

Generalise this approach:

- Give shared cell roles stable IDs in their owning source, independent of notebook cell index or displayed ordinal. Include the relevant Markdown instructions in the same versioned component.
- Keep a source lock for each reused component: owner repository, release tag, resolved commit, source path, stable cell ID and source digest. Agree the small lock/register format and reuse the existing notebook metadata and vendoring mechanisms where possible.
- A single shared synchronisation command assembles or updates notebook cells from those pinned owner sources. The consumer keeps generated cells and source records, plus only its own binding/analysis cells. Local checking is read-only and offline against verified source copies; CI additionally checks source identity against the locked revision and detects mismatches. Compare the shared cell sources and their instructions, not just titles.
- A release must update to the approved compatible owner versions and regenerate the shared cells in one reviewable change. Refuse a missing required role, duplicate role, modified shared source, mismatched source pin or incompatible declared release set. An older released notebook remains reproducible; an upgrade to a new owner release is explicit. Never fetch and execute an unpinned `main` notebook or silently upgrade an installed notebook's analysis code during use.
- Execute representative notebook routes on the existing fixtures and check parity with the public Python workflow, including failures, records, result tables and coverage report handoff. Reuse ADR 0014's route-equivalence and notebook execution requirements. A digest match alone does not establish a correct report.

#### Rollout and proposed gate

Inventory all notebooks, distinguish real user workflows from verification/benchmark notebooks, and identify copied, adapted or missing preprocessing and coverage cells. Start with the existing MorphoFeature end-to-end notebook as evidence and FiberFeatures as the documentation pilot. Establish the canonical source components with preprocessing and MorphoCoverage maintainers, define their stable binding contracts, then add a shared notebook-composition gate in Spec (working label N1, not yet implemented). Pilot it before vendoring across the bricks. It must not be possible to evade the gate by dropping a required role from a consumer register without an approved decision. Reuse the existing G1/G2 protections and vendoring approach after the rule and inventory are approved. Do not change notebooks, add speculative public APIs or activate N1 in the D1/D2 documentation PR.

## Migration and acceptance

1. Review this ADR and its companion standard. Confirm exact headings/path/figure, tagged installation, Python-first and notebook-link requirements, and the rollout mechanism; do not activate gates by implication.
2. Pilot D1/D2 on FiberFeatures (opt in through its register, D-E S10) using its existing illustrative figures, guides, generated references and example tests. Move existing detailed material into the advanced layer by default, keeping protected paths indexed until a safe physical migration is possible. Move CLI guides to advanced. Record findings and the migration/anchor map. Review the actual text with the owner.
3. In a separate MorphoFeature change, establish the five common pages and cross-links. Do not create links to unpublished targets. Review shared terminology and version policy before removing repeated explanations.
4. After the pilot is accepted, migrate the remaining bricks individually. The gates reach every brick with its next `tools/gates/` re-pin, inactive; each brick opts in through its register in its own migration PR (D-E, S10). Preserve unrelated work and verify the full local and CI checks. Owner review precedes merging each migration.
5. Deferred until after the coordinated release (see D-G): in a separate notebook change, inventory and canonicalise preprocessing and MorphoCoverage shared cells, define bindings and release pins, and implement/pilot the shared composition check described in D-G.
6. Extend the standard to `llms.txt` and LLM discovery only when the initial reading path works. Consider more mechanical checks from existing declarations and tests rather than introducing a new independent documentation model.
7. Plan and implement the combined website separately.

## Consequences and alternatives

A consistent two-page entry path is immediately useful and cheap to verify. Moving detailed material into an indexed advanced layer while retaining protected source paths limits disruption. Shared ownership prevents divergent definitions while retaining critical local warnings. The cost is a short local summary and a cross-reference where concepts recur. A versioned site needs a source registry, link rewriting and publication checks, but can be implemented without rewriting the scientific docs.

Rejected for now: a new shared-docs repository; a central copy of every manual; requiring every brick to implement the same interfaces; migrating all advanced pages at once; a full D1-D12 linter in the first phase; subjective LLM grading as a blocking gate; and immediately building a website.

## Verification of this proposal

On 8 December 2026, after the review fixes and S1-S7, S9 and S10: `python -I -m unittest discover -s tools -p test_documentation.py -v` runs 75 tests (50 before the review; 8 regression tests for the review's defects, and positive and negative tests for each approved rule), and the full Spec suite (`python -m pytest tools`, `python -m unittest discover tools`) runs 339 tests. The re-review of that state added one regression test for each of its findings (S1 everywhere, S2 aliases, S3 `<details>` and shell languages, S4, S5, S6, S9), and its re-check four more (console sessions, S4 placeholder words, S1 install forms, blockquote fences): 87 documentation tests and 352 Spec tests; on the bricks' `main`, the only new audit finding is normalization's README install of the untagged v0.11.0 (S1 everywhere), all passing. `tools/check_doc_links.py` reports no broken link. Run with `--audit` on the nine bricks' current `main`, D1/D2 report only real documentation gaps: no brick has `docs/usage.md` yet, and every README lacks some required sections or has CLI and development shell lines or earlier level-2 sections. No fence is unlabelled and no local link or image is broken in any README. A probe that adds a minimal `docs/usage.md` and `[documentation]` table to each brick's copy passes D2 for eight bricks; normalization fails S1 because its version 0.11.0 is not tagged yet, which is the case the "Upcoming release" line exists for. No gate runner integration, notebook synchronisation, website build or rollout is claimed. The scanner's limitations are documented in the companion standard.
