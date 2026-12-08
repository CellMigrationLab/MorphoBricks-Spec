# ADR 0016: federated documentation for people and analysis agents

- **Status:** Proposed, 8 December 2026. Owner requested a joint documentation strategy, a compact primary reading path, standalone usability, LLM-friendly documentation and initial README/entry-guide gates, including an application figure. Acceptance and rollout are separate decisions.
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

The target navigation is the same in every brick: **What it does; How to use it; How it works; Results and interpretation; Reference**. The first round standardises the root README and a single practical entry guide. It also classifies existing detailed user material as advanced and establishes its migration destination, without imposing an unsafe bulk physical move.

| Source path | Purpose | Phase |
| --- | --- | --- |
| README.md | Scientific overview, applications with figure, inputs, outputs, entry guide, limitations, documentation links | First: D1 |
| docs/usage.md | Complete basic standalone analysis and result checks | First: D2 |
| docs/README.md | Compact navigation | Later |
| docs/methods.md | Accessible scientific explanation | Later |
| docs/results.md | Measurements, units, interpretation and QC | Later |
| docs/reference.md | Exact settings, interfaces and output contracts, linking to generated references | Later |
| docs/advanced/README.md | Optional index of deeper user documentation | Later |
| docs/developer/README.md | Development, implementation and maintenance | Later |
| llms.txt | Discovery index for analysis agents | Later |

Only D1 and D2 are first-wave mechanical gates. Small bricks may combine later destinations when justified. Existing detailed user guides, specialist workflows, CLI instructions, full catalogues, mathematical methods, validation and examples belong in the advanced layer. Establish `docs/advanced/README.md` as its index during a brick's migration when such material exists. Move existing detailed pages to `docs/advanced/` by default, preserving content and recording old-to-new paths and anchors. If a move would break generated references, executable examples, scientific definition hashes, incoming links or other contracts, keep the canonical file at its existing path temporarily and list it in the advanced index with the reason. Do not copy the same detailed page into both locations. Historical decisions, superseded designs and maintainer material remain separate. Advanced documentation is current and maintained.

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

Only D1 and D2 are implemented in this proposal. D1 requires the literal README structure, a representative scientific application figure with accompanying text and a direct local link to the entry guide. D2 requires the literal entry-guide structure, including an explicit tagged GitHub pip installation of the brick, a Python example, a link to a user-facing notebook where available, result checks and troubleshooting. Both require non-empty sections, one title and predictable ordering. Optional level-2 sections follow required ones; subsections are allowed. The application figure is a repository-local asset with alt text, not a CI badge or logo. Shell examples in the two essential pages are restricted to the canonical tagged MorphoBricks pip installs. CLI workflows, development installation, special environment setup and CLI reference are advanced material, not removed functionality. See the [documentation standard](../documentation-standard.md) for precise check conventions and limitations.

The draft [checker](../../tools/gates/documentation.py) uses the standard library, reads source Markdown offline, and produces stable findings. [Unit tests](../../tools/test_documentation.py) cover accept/refuse fixtures. It does not determine scientific accuracy, completeness or figure relevance; those are reviewed. It checks release-tag syntax and static package identity, not remote tag existence or compatibility; it checks Python syntax and presence of a call, not execution; it checks notebook link targets and existing notebook route declarations, not notebook correctness. It recognises a restricted portable Markdown convention, not all rendered Markdown. Do not conflate source checks with website validation.

The central implementation will follow ADR 0014 S9. On approval, integrate D1/D2 with the existing runner, register and G1/G2 baseline protections; migrate one brick at a time, require checks locally and in CI after adoption, with no silent skip or permanent opt-out. Any baselined exceptions require the same explicit owner approval and shrink-only behaviour. The draft is callable independently and is not wired into the existing gates or CI by this PR. No new checks for advanced guides, prose length, vocabulary, arbitrary links, settings/features, full route discovery, notebook synchronisation or executable-example execution are imposed now.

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
2. Pilot D1/D2 on FiberFeatures using its existing illustrative figures, guides, generated references and example tests. Move existing detailed material into the advanced layer by default, keeping protected paths indexed until a safe physical migration is possible. Move CLI guides to advanced. Record findings and the migration/anchor map. Review the actual text with the owner.
3. In a separate MorphoFeature change, establish the five common pages and cross-links. Do not create links to unpublished targets. Review shared terminology and version policy before removing repeated explanations.
4. After the pilot is accepted, integrate and vendor the gate using the existing machinery and migrate the remaining bricks individually. Preserve unrelated work and verify the full local and CI checks. Owner review precedes merging each migration.
5. Deferred until after the coordinated release (see D-G): in a separate notebook change, inventory and canonicalise preprocessing and MorphoCoverage shared cells, define bindings and release pins, and implement/pilot the shared composition check described in D-G.
6. Extend the standard to the later navigation destinations and LLM discovery only when the initial reading path works. Consider more mechanical checks from existing declarations and tests rather than introducing a new independent documentation model.
7. Plan and implement the combined website separately.

## Consequences and alternatives

A consistent two-page entry path is immediately useful and cheap to verify. Moving detailed material into an indexed advanced layer while retaining protected source paths limits disruption. Shared ownership prevents divergent definitions while retaining critical local warnings. The cost is a short local summary and a cross-reference where concepts recur. A versioned site needs a source registry, link rewriting and publication checks, but can be implemented without rewriting the scientific docs.

Rejected for now: a new shared-docs repository; a central copy of every manual; requiring every brick to implement the same interfaces; migrating all advanced pages at once; a full D1-D12 linter in the first phase; subjective LLM grading as a blocking gate; and immediately building a website.

## Verification of this proposal

The updated draft checker and its tests were run locally on 8 December 2026 with `python -I -m unittest discover -s tools -p test_documentation.py -v`: 50 synthetic tests passed, including tagged installations, Python examples and notebook links. Their uploaded Git blobs are checked against the tested bytes. No full Spec suite, complete-brick conformance run, gate runner integration, notebook synchronisation implementation, website build or rollout is claimed. The scanner's limitations are documented in the companion standard.
