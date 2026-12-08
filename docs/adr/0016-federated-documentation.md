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

The target navigation is the same in every brick: **What it does; How to use it; How it works; Results and interpretation; Reference**. The first round standardises only the root README and a single practical entry guide. It does not impose a complete directory migration.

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

The last seven entries are target destinations, not first-wave gates. Small bricks may combine later destinations when justified. Larger bricks may keep their detailed workflows, generated catalogues, methods, validation and examples as a second, advanced layer. An advanced index can link to existing paths instead of moving them. Advanced material is current and maintained; historical decisions and superseded designs are not advanced user guidance.

Do not rewrite all documentation in this phase. Inventory existing material, preserve it, establish the compact primary route and let the owner edit the scientific prose afterwards. Preserve executable code blocks and markers, generated references, stable links and anchors, exact API/settings/feature names, units, tolerances and provenance. Record discrepancies for review. Never edit generated files by hand or alter scientific definitions to make an editorial change pass.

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

Only the two rules in the [documentation standard](../documentation-standard.md) are implemented in this proposal. D1 requires the literal README structure, a representative scientific application figure with accompanying text and a direct local link to the entry guide. D2 requires the literal entry-guide structure, ending with result checks and troubleshooting. Both require non-empty sections, one title and predictable ordering. Optional level-2 sections follow required ones; subsections are allowed. The application figure is a repository-local asset with alt text, not a CI badge or logo.

The draft [checker](../../tools/gates/documentation.py) uses the standard library, reads source Markdown offline, and produces stable findings. [Unit tests](../../tools/test_documentation.py) cover accept/refuse fixtures. It does not determine scientific accuracy, completeness or figure relevance; those are reviewed. It recognises a restricted portable Markdown convention, not all rendered Markdown. Do not conflate source checks with website validation.

The central implementation will follow ADR 0014 S9. On approval, integrate D1/D2 with the existing runner, register and G1/G2 baseline protections; migrate one brick at a time, require checks locally and in CI after adoption, with no silent skip or permanent opt-out. Any baselined exceptions require the same explicit owner approval and shrink-only behaviour. The draft is callable independently and is not wired into the existing gates or CI by this PR. No new checks for advanced guides, prose length, vocabulary, arbitrary links, settings/features, route discovery or executable examples are imposed now.

### D-F. Future website

When the shared and per-brick essential documents are reviewed, build a unified site following LabConstrictor-Site's federated pattern. No new website or repository now; the future site host and build tooling remain to be decided.

1. Keep a central navigation/source registry (brick, repository, source path, compatible release/commit, title and destination URL). For a stable site, lock exact compatible revisions, including the shared MorphoFeature pages and Spec links; a separately labelled development preview may follow branches. Record the source revision of every imported page.
2. Fetch source-owned Markdown and associated images at build time; keep original attribution, licence, alt text and source links. Do not publish private or unlicensed content without permission. A build must not execute imported analysis code or trust instructions embedded in imported content.
3. Rewrite relative links and asset paths to site destinations where imported, and to the appropriate revision on GitHub otherwise. Preserve stable anchors and redirects for moved addresses. Build searchable navigation: ecosystem overview, shared workflow, each brick's essential pages, then advanced/reference/developer destinations.
4. Generate the site's LLM discovery index and search index from the same navigation and versions; avoid a hand-maintained duplicate manual. The static site may use MkDocs or another suitable generator.
5. Check missing sources, link/anchor/asset integrity, revision consistency and rendered critical-guide headings in a separate build job. Fail required-page builds visibly and retain the last successful deployment on failure. Keep the local D1/D2 checker network-free.

Publication is not a prerequisite for standalone package documentation. Each repository stays the source of truth; edit at the source, not in generated site pages.

## Migration and acceptance

1. Review this ADR and its companion standard. Confirm exact headings/path/figure requirements and the rollout mechanism; do not activate gates by implication.
2. Pilot D1/D2 on FiberFeatures using its existing illustrative figures, guides, generated references and example tests. Keep advanced content in its current paths. Record findings and the migration/anchor map. Review the actual text with the owner.
3. In a separate MorphoFeature change, establish the five common pages and cross-links. Do not create links to unpublished targets. Review shared terminology and version policy before removing repeated explanations.
4. After the pilot is accepted, integrate and vendor the gate using the existing machinery and migrate the remaining bricks individually. Preserve unrelated work and verify the full local and CI checks. Owner review precedes merging each migration.
5. Extend the standard to the later navigation destinations and LLM discovery only when the initial reading path works. Consider more mechanical checks from existing declarations and tests rather than introducing a new independent documentation model.
6. Plan and implement the combined website separately.

## Consequences and alternatives

A consistent two-page entry path is immediately useful and cheap to verify. Keeping the rest of the documentation in place limits disruption. Shared ownership prevents divergent definitions while retaining critical local warnings. The cost is a short local summary and a cross-reference where concepts recur. A versioned site needs a source registry, link rewriting and publication checks, but can be implemented without rewriting the scientific docs.

Rejected for now: a new shared-docs repository; a central copy of every manual; requiring every brick to implement the same interfaces; migrating all advanced pages at once; a full D1-D12 linter in the first phase; subjective LLM grading as a blocking gate; and immediately building a website.

## Verification of this proposal

The two draft source files were run locally on 8 December 2026 with `python -I -m unittest discover -s tools -v`: 39 synthetic tests passed. Their uploaded Git blobs are checked against the tested bytes. No full Spec suite, complete-brick conformance run, gate runner integration, website build or rollout is claimed. Gate findings are structural only; the scanner's limitations are documented in the companion standard.
