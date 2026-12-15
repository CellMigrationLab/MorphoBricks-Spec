# MorphoBricks documentation standard — initial D1/D2 proposal

**Proposed, 8 December 2026.** See [ADR 0016](adr/0016-federated-documentation.md) for the architecture, ownership, standalone and agentic requirements, and future website. Only the two entry pages are within the initial mechanical gate scope. MorphoBricks-Spec is the owner, not a brick subject to these checks.

## D1 — README

The root `README.md` has exactly one non-empty column-zero ATX level-1 title, followed by these literal level-2 sections, once each and in order.

| Required heading | Editorial requirement |
| --- | --- |
| What it does | Scientific purpose, intended users and implemented capabilities. |
| What can you use it for? | Concrete scientific questions and applications, with explanatory text and a representative scientific figure. |
| Supported inputs | Exact relevant inputs, accepted representations and dimensionality; state conditions. |
| What you get | Main results and what they represent. |
| Get started | Direct link to `docs/usage.md`; introduce Python and link the notebook where available. CLI instructions belong in the entry guide (as the alternative to each Python example) or the advanced documentation. |
| Limitations | Scientific caveats, unsupported inputs and capabilities. |
| Documentation | Link to further local documentation, the advanced index `docs/advanced/README.md` when present (checked), and shared MorphoBricks documentation where available. |

A short introductory description, badges and figures may precede the required sections. Additional level-2 sections (Citation, Licence, Contributing) follow the required sections. Use level-3 or deeper headings for subdivisions. The application figure must appear in **What can you use it for?**, with explanatory text. A representative illustration of the input, analysis and results helps the reader decide whether the package is relevant. For normalization, preprocessing, MorphoCoverage, MorphoEmbed, MorphoFeature and MorphoRelate the figure is made from real microscopy data and reviewed by the owner (ADR 0016 S8, decision 84); a synthetic or misleading figure is never presented as real.

Use a standalone inline Markdown image, for example:

```markdown
![Segmented cells and their morphology measurements](docs/images/application.svg)
```

The example path is illustrative, not a required filename. The asset must be non-empty, within the brick repository and have a browser-compatible extension: png, jpg, jpeg, webp, svg, gif or avif. Alt text must not be blank; write descriptive alt text and preferably a short explanatory caption. Remote URLs, linked badges, HTML-only images and images outside the section do not satisfy the gate. A logo or badge is not a scientific figure; review scientific relevance manually. The checker verifies markup, extension, containment and file presence/size, not image decoding or relevance.

Use a direct relative inline link in **Get started**, for example `[Read the entry guide](docs/usage.md)` (a leading `./` is allowed). A website-only link is not a substitute.

## D2 — Entry guide

`docs/usage.md` has one non-empty column-zero ATX level-1 title, followed by these literal level-2 sections, once each and in order.

| Required heading | Editorial requirement |
| --- | --- |
| Before you start | What the reader needs; supported interfaces, inputs, prerequisites and explicit decisions. |
| Installation | Exact pip installation from this brick's GitHub repository at a release tag, as specified below. |
| Prepare your inputs | Required data and how to prepare it; link to authoritative preparation guidance. |
| Your first analysis | A complete standard standalone Python example and direct local link to the user notebook where available. |
| Change the settings | Discover and modify actual TOML settings or public parameters. If the task has no configurable settings, state that explicitly. |
| Check that it worked | Find outputs; assess execution, exclusions, scientific validity and QC. Holds the subsection **Understand and use your results** (below). |
| If something does not work | Common errors/refusals and corrective actions. |

**Understand and use your results.** For the coordinated release, **Check that it worked** holds a level-3 subsection with exactly this title. It explains what the principal outputs mean, how to recognise a meaningful result (and an incorrect one, not only a failed run), which outputs address the common scientific questions, the important limitations, and the appropriate downstream analysis. This is an editorial requirement, reviewed and not checked. After the coordinated release it becomes a mandatory level-2 heading of D2 (see [Planned after the coordinated release](#planned-after-the-coordinated-release)).

The recommended title is “How to use [package name]”; the mechanical check requires one non-empty title, not a particular title string. Use subheadings for Python and notebook use. Each example may be shown both as Python and as the brick's command line, each form in its own collapsed `<details>` section, Python first (S3, owner decision of 11 December 2026). Keep specialist workflows and CLI reference in advanced documentation. A direct, explicitly named link to a prerequisite is allowed, but the main Python example must appear in this guide. Do not make a user navigate a chain of unrelated pages. Do not make MorphoFeature a dependency of standalone workflows that do not need it. Never invent interfaces, settings or input information.


### Installation is a tagged GitHub pip command

Use the actual distribution name, repository name and a verified compatible release tag. The canonical one-line form, in a fenced shell block in **Installation**, is:

```bash
python -m pip install "fiberfeatures @ git+https://github.com/CellMigrationLab/fiberfeatures.git@v0.9.0"
```

This example illustrates the syntax; a brick must choose the tag that matches its documented behaviour and tested dependency set, not blindly reuse this tag. Extras are permitted inside the quoted requirement, for example `fiberfeatures[notebook]`. Use `python -m pip` to install into the intended Python interpreter. Do not use a bare PyPI package, an untagged repository, a moving branch, or a development SHA as the primary user installation. If the required compatible release is not available, record a release blocker; do not invent a tag. Development installation, private-repository access instructions and special dependency/GPU setup may be explained in advanced documentation, with necessary prerequisites linked locally. Never include a token or credential in an example.

The draft recognises stable `vMAJOR.MINOR.PATCH` tags, one quoted direct GitHub requirement per shell line, with optional extras. It verifies the named repository and distribution match after name normalisation and that at least one command in **Installation** installs the current brick (from static `pyproject.toml` metadata or a literal legacy `setup.py` name). The brick's tag must equal its package version and exist among the checkout's `git tag` tags; a version that is not tagged yet needs the exact visible line `Upcoming release: vX.Y.Z is not tagged yet.` in **Installation**, and must be newer than every existing tag ([ADR 0016 D-E, S1](adr/0016-federated-documentation.md#d-e-initial-mechanical-gates-d1-and-d2)). Without tags D2 fails, so CI fetches them. The only index flag allowed is `--extra-index-url https://download.pytorch.org/whl/cpu`, right after `install` on the same line (S7). Canonical pins must be coordinated with the notebook and dependency pins. No special-case guessed version.

### Python first, notebooks directly linked, CLI advanced

Show the first analysis in a fenced `python` code block, with actual public imports, explicit inputs/settings and the call that runs the analysis. Put `<!-- usage: first-analysis -->` on the line directly above it: the brick's own tests find that block and run it on a fixture. The block imports the brick's package and calls a name of its `__all__`; D2 checks that statically (S2). Continue through checking the outputs. Do not substitute `subprocess` or shell magics for the Python route. If a required public API is missing, record an implementation blocker instead of inventing an API or promoting a CLI example into the essential guide. Retain all supported interfaces; the CLI remains supported where implemented. The entry guide may show a brick's console command beside each Python example, never instead of it; the CLI reference and specialist settings workflows belong to the advanced layer.

In **Your first analysis**, link the actual user-facing notebook by a direct, relative Markdown link, for example `[Open the analysis notebook](../notebooks/Example.ipynb)`. Add a release-pinned Colab or app link if relevant, not instead of the local source link. Do not use a verification/benchmark notebook to imply a normal user workflow exists. A user-facing notebook is one intended to perform a legitimate scientific task: single-image exploration, quality control, a standard analysis and parameter optimisation are all user tasks, and a notebook need not analyse a complete dataset to be user-facing. `other_notebooks` is reserved for internal tests, development probes, benchmarks and regression verification. (Accepted by the owner on 15 December 2026; it replaces FiberFeatures decision 98 of 8 December 2026, which classified single-image notebook 01 as an other notebook because it is not a dataset analysis.) The brick's register lists every notebook under `notebooks/` once, in `[documentation] user_notebooks` or `other_notebooks`; the guide links only user notebooks (S6). If the user list is empty, write exactly `No user-facing notebook is available.` (normalization and library-only bricks may legitimately lack one); document the gap rather than create a placeholder.

Every fence in the two essential pages has a language label (S3). All shell fences use the canonical tagged-install form or, in the entry guide only, a MorphoBricks brick's console command (first word one of the brick's own `[project.scripts]` or a console script a brick declares; no `;`, `&`, `|`, backtick, `$`, `<` or `>` outside a `<placeholder>`; a `\` continuation is checked with its command); the draft refuses other non-comment shell lines, such as `git clone`, `cd` and `pip install -e .`. External dependencies and special setup that cannot be handled by the normal package installation belong in a clearly linked advanced installation guide. Fences inside `<details>` and blockquotes are checked like any other. `bash`, `sh`, `shell`, `zsh`, `fish`, `pwsh`, `powershell`, `cmd`, `bat` and `console` fences are all shell fences; a `console` session's prompts are removed and its output lines ignored. A `text` block is left to review.

### Advanced material and shared notebooks

During migration, classify the existing detailed user documentation as advanced. Create its index at `docs/advanced/README.md`, and move the detailed pages, including CLI tutorials and reference, into `docs/advanced/` where safe; development and maintenance material goes to `docs/developer/`. Create no empty directory or template page. For generated references, protected links and executable examples, keep the page at its path and link it from the index with a one-line reason; list the anchors that generators, tests or other repositories use in `[documentation] protected_anchors` (S9, [ADR 0016 D-B](adr/0016-federated-documentation.md#d-b-essential-reading-path-and-advanced-material)). Keep a demoted heading's text, so its anchor survives. Do not duplicate entire pages or discard information. Archive superseded material separately. When `docs/advanced/README.md` exists, the README's **Documentation** links it.

Use consistent notebook stages, source-owner-maintained preprocessing and MorphoCoverage report cells, explicit inputs and compatible tagged dependencies as specified in [ADR 0016 D-G](adr/0016-federated-documentation.md#d-g-consistent-notebooks-and-owner-maintained-shared-cells-deferred-until-after-the-coordinated-release). The synchronisation mechanism and notebook-composition gate are deferred until after the coordinated release; no claim that the current notebooks already satisfy them.

## Initial editorial standard

Start from the scientific question. Write concise paragraphs, meaningful headings, practical complete workflows and explicit scientific limitations. Use British English in prose; preserve exact software identifiers and package names. Keep the primary reading path short, with suggested prose targets of 800 words for the README and 1,800 for usage: these are flexible, and completeness and readability take precedence over word count (no word counter in this draft). Preserve essential warnings where decisions are made. Link to the authoritative deeper explanation rather than duplicate it. Do not edit numerical or scientific facts as a structural migration; flag contradictions for owner review. Preserve code blocks and executable markers byte-for-byte, old anchors, generated reference sources, tests and provenance when moving them. Changes needed for tagged installation or Python-first examples must be separately reviewed and verified; do not silently rewrite tested code.

The two essential pages also follow these requirements (reviewed, not checked):

- The README starts from scientific questions, not implementation details.
- Introduce scientific terminology before using it, and explain what a measurement means before introducing its variable name.
- The basic guide takes the reader from input preparation to scientifically interpretable results.
- Show actual representative outputs of the documented analysis, computed with the documented software and settings.
- Explain how to recognise an incorrect result, not just a failed execution.
- Explain how to use the results downstream.
- Minimise the number of pages a newcomer must visit to complete a standard analysis.
- Keep internal decision numbers, implementation modules, error codes, definition hashes and maintenance instructions out of the basic documentation; they belong in the advanced or developer layers.
- Use British English in prose.

## Scientific editorial rules

These rules apply to prose, examples, figures, captions and notebooks. They are editorial requirements, reviewed by people; no automated scientific-reasoning gate implements them.

- Each cell is a unique biological individual, not a replicate.
- Biological reproducibility requires independent biological repeats.
- The field of view is the spatial sampling unit; cells and patches are observations within fields of view.
- Repeated time points are repeated measurements, not biological replicates.
- Technical repeats and additional fields of view do not increase the number of biological repeats.
- Never write "sample cells" when describing microscopy acquisition: fields of view are acquired, and the cells within them are measured.
- Per-cell p-values describe differences between the observed distributions, not biological reproducibility.
- Mathematical image descriptors are not automatically biological ground truth. Do not describe a descriptor as measuring a biological quantity unless that interpretation has been established.
- Undefined, excluded, unavailable and censored measurements are never interpreted as zero.
- Parameters selected to maximise the separation of conditions require evaluation on independent data.
- Successful execution is not evidence of scientific validity.

## Release readiness of the documentation

Development documentation and published release documentation differ. On a development branch, a version that is not tagged yet is allowed with the exact line `Upcoming release: vX.Y.Z is not tagged yet.` (S1). Before a version is tagged, the commit to be tagged passes D1/D2 (S11), and its documentation has:

- installation commands that name the tag about to be created, `vX.Y.Z`;
- consistent installation instructions in the README, the entry guide, the advanced installation page, the notebooks' index and the notebooks' installation cells;
- dependency pins compatible with the coordinated release set;
- notebook installation references that match the release tag;
- executable documentation examples that run (the brick's tests);
- working local and cross-repository documentation links;
- no upcoming-release instruction other than the S1 line, and no obsolete version note.

The tag is created only after this list holds, never to satisfy it. Once it exists, check that the installation tag resolves and that the S1 line is gone: D2 refuses the line from then on.

## What the draft enforces

- Both fixed files exist, are readable UTF-8 (a BOM is allowed) and are within the repository root.
- Exactly one non-empty top-level ATX title precedes the level-2 sections.
- Each required level-2 heading exists once, with exact spelling/case and in the specified order. Supplemental level-2 headings follow the required sections.
- Each required section holds a line of prose with at least three words that is not a placeholder, a lone mark or HTML only; code alone does not count (S4).
- The application section contains explanatory text and at least one visible standalone Markdown image with non-blank alt text and a non-empty local asset.
- Get started contains a direct, plain inline Markdown link to the entry guide, rather than a code sample, image or comment.
- Documentation links `docs/advanced/README.md` when it exists (S9).
- Every fence is labelled (S3); every relative link and image resolves, anchors included (S5).
- Installation contains a canonical tagged GitHub pip command for the brick's own distribution whose tag equals the package version and exists, or is marked as the upcoming release (S1); every other install of the brick that names a version, anywhere in either page, names the same tag; with no noncanonical commands in shell fences in either essential page (the entry guide may also run the brick's console commands, S3) and no index flag but the PyTorch CPU one (S7).
- Your first analysis has a marked `python` block that imports the brick and calls a name of its `__all__`, without shelling out (S2).
- The register classifies every notebook; Your first analysis links a user notebook, or states the absence when there is none (S6).
- Every `[documentation] protected_anchors` entry resolves; the `[documentation]` table is well formed (S9, S10).

The scanner deliberately supports literal column-zero ATX headings, not HTML or Setext headings. It handles ordinary fenced code, HTML comments and selected raw HTML containers; it is not a full CommonMark/GFM parser or rendered-site validator. The non-empty check is a minimum structural check: it does not prove complete, meaningful or accurate explanations. It does not execute the example (the brick's tests do), verify release compatibility, prove that a notebook is correct, infer capabilities, fetch external links, check image contents or enforce scientific correctness. It checks explicitly labelled shell fences, not all possible ways CLI instructions can be disguised. Two known conservative limits: an indented code block holding a line of three or more backticks is read as an opening fence and hides the rest of the page (F2), and a notebook link on an indented list-continuation line is not seen (F3); write such content in a fenced block or as an unindented line. Review these limits rather than treating a passing gate as a complete scientific audit. It does not enforce length budgets or the advanced guide, documentation hub or llms.txt. A future site may import and validate the same source pages separately.

## A failing D1 or D2 blocks the release

Owner decision of 15 December 2026, in force: a brick's version is not tagged while D1 or D2 fails on the commit to be tagged ([ADR 0016 D-E, S11](adr/0016-federated-documentation.md#d-e-initial-mechanical-gates-d1-and-d2)). Before tagging, run the audit below in the brick, with its tags fetched. This does not make D1/D2 blocking for every pull request.

## Run the draft

Python 3.11 or newer, standard library and `git`. From MorphoBricks-Spec:

```bash
python -I -m unittest discover -s tools -p test_documentation.py -v
python tools/gates/documentation.py --audit /path/to/brick
```

The command returns 0 if both files pass, 1 for findings, and argparse's 2 for invalid invocation. Without `--audit`, in a brick whose register has no `[documentation] adopted = true`, it prints that D1/D2 are inactive and returns 0 (S10). It does not change files, access the network, import the analysed brick or skip missing pages. Findings have stable keys independent of source line numbers. The [checker](../tools/gates/documentation.py), [entry content checks](../tools/gates/documentation_usage.py) and [tests](../tools/test_documentation.py) are a draft; they are mandatory before a release tag (S11), not on every pull request.

## Adoption

Follow [ADR 0016](adr/0016-federated-documentation.md#migration-and-acceptance). The draft Issue fields map directly to `scan.Finding(gate, file, function, what, size, detail)` (section to function, rule to what). Adapt within the existing runner rather than create a separate baseline implementation. D1/D2 findings are never baselined, and a brick activates them by opting in through its register ([ADR 0016 D-E, S10](adr/0016-federated-documentation.md#d-e-initial-mechanical-gates-d1-and-d2)). Pilot FiberFeatures, move CLI material and existing detailed user pages into the indexed advanced layer where safe, and preserve anchors, executable blocks, generated references and tests. Do not silently enable D1/D2 on all bricks before migration.

## Planned after the coordinated release

D1/D2 stay as they are for the coordinated release: offline, deterministic and owned by Spec. These improvements are recorded for later implementation:

- Allow narrowly defined environment creation, activation and verification commands (`python -m venv`, its activation, an import check) in **Installation**.
- Make **Understand and use your results** a mandatory D2 heading.
- Check cross-repository documentation links at the ecosystem level.
- Implement the shared notebook composition mechanism already planned in [ADR 0016 D-G](adr/0016-federated-documentation.md#d-g-consistent-notebooks-and-owner-maintained-shared-cells-deferred-until-after-the-coordinated-release).
