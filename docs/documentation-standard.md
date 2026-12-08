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
| Get started | Direct link to `docs/usage.md`; introduce Python and link the notebook where available. CLI instructions belong in advanced documentation. |
| Limitations | Scientific caveats, unsupported inputs and capabilities. |
| Documentation | Link to further local documentation, the advanced index when present, and shared MorphoBricks documentation where available. |

A short introductory description, badges and figures may precede the required sections. Additional level-2 sections (Citation, Licence, Contributing) follow the required sections. Use level-3 or deeper headings for subdivisions. The application figure must appear in **What can you use it for?**, with explanatory text. A representative illustration of the input, analysis and results, ideally from real microscopy data, helps the reader decide whether the package is relevant.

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
| Check that it worked | Find outputs; assess execution, exclusions, scientific validity and QC. |
| If something does not work | Common errors/refusals and corrective actions. |

The recommended title is “How to use [package name]”; the mechanical check requires one non-empty title, not a particular title string. Use subheadings for Python and notebook use. Keep specialist workflows and CLI instructions in advanced documentation. A direct, explicitly named link to a prerequisite is allowed, but the main Python example must appear in this guide. Do not make a user navigate a chain of unrelated pages. Do not make MorphoFeature a dependency of standalone workflows that do not need it. Never invent interfaces, settings or input information.


### Installation is a tagged GitHub pip command

Use the actual distribution name, repository name and a verified compatible release tag. The canonical one-line form, in a fenced shell block in **Installation**, is:

```bash
python -m pip install "fiberfeatures @ git+https://github.com/CellMigrationLab/fiberfeatures.git@v0.9.0"
```

This example illustrates the syntax; a brick must choose the tag that matches its documented behaviour and tested dependency set, not blindly reuse this tag. Extras are permitted inside the quoted requirement, for example `fiberfeatures[notebook]`. Use `python -m pip` to install into the intended Python interpreter. Do not use a bare PyPI package, an untagged repository, a moving branch, or a development SHA as the primary user installation. If the required compatible release is not available, record a release blocker; do not invent a tag. Development installation, private-repository access instructions and special dependency/GPU setup may be explained in advanced documentation, with necessary prerequisites linked locally. Never include a token or credential in an example.

The draft recognises stable `vMAJOR.MINOR.PATCH` tags, one quoted direct GitHub requirement per shell line, with optional extras. It verifies the named repository and distribution match after name normalisation and that at least one command installs the current brick (from static `pyproject.toml` metadata or a literal legacy `setup.py` name). It does not resolve remote tags or verify their compatibility offline; validate these against the release source in CI/review. Canonical pins must be coordinated with the notebook and dependency pins. No special-case guessed version.

### Python first, notebooks directly linked, CLI advanced

Show the first analysis in a fenced `python` code block, with actual public imports, explicit inputs/settings and the call that runs the analysis. Continue through checking the outputs. Do not substitute `subprocess` or shell magics for the Python route. If a required public API is missing, record an implementation blocker instead of inventing an API or promoting a CLI example into the essential guide. Retain all supported interfaces; the CLI remains supported where implemented, but its commands, settings workflows and reference belong to the advanced layer.

In **Your first analysis**, link the actual user-facing notebook by a direct, relative Markdown link, for example `[Open the analysis notebook](../notebooks/Example.ipynb)`. Add a release-pinned Colab or app link if relevant, not instead of the local source link. Do not use a verification/benchmark notebook to imply a normal user workflow exists. If there is genuinely no user-facing notebook, write exactly `No user-facing notebook is available.` (normalization and library-only bricks may legitimately lack one); document the gap rather than create a placeholder. Existing declared notebook routes prevent this absence statement from satisfying the gate. Review the notebook inventory, especially where route declarations are not yet implemented.

All shell fences in the two essential pages use the canonical tagged-install form; the draft refuses other non-comment shell lines. External dependencies and special setup that cannot be handled by the normal package installation belong in a clearly linked advanced installation guide. This is a deliberately small source convention, not a general detector of shell commands hidden in arbitrary prose or differently marked blocks.

### Advanced material and shared notebooks

During migration, classify the existing detailed user documentation as advanced. Create its index at `docs/advanced/README.md`, and move the detailed pages, including CLI tutorials and reference, into `docs/advanced/` where safe. For generated references, protected links and executable examples, retain the original path and link from the index until a migration can preserve tests and anchors. Do not duplicate entire pages or discard information. Archive superseded material separately. The initial checker does not enforce the advanced directory.

Use consistent notebook stages, source-owner-maintained preprocessing and MorphoCoverage report cells, explicit inputs and compatible tagged dependencies as specified in [ADR 0016 D-G](adr/0016-federated-documentation.md#d-g-consistent-notebooks-and-owner-maintained-shared-cells-deferred-until-after-the-coordinated-release). The synchronisation mechanism and notebook-composition gate are deferred until after the coordinated release; no claim that the current notebooks already satisfy them.

## Initial editorial standard

Start from the scientific question. Introduce terminology before using it. Write concise paragraphs, meaningful headings, practical complete workflows and explicit scientific limitations. Use British English in prose; preserve exact software identifiers and package names. Keep the primary reading path short, with suggested prose targets of 800 words for the README and 1,800 for usage (not blocking limits; no word counter in this draft). Preserve essential warnings where decisions are made. Link to the authoritative deeper explanation rather than duplicate it. Do not edit numerical or scientific facts as a structural migration; flag contradictions for owner review. Preserve code blocks and executable markers byte-for-byte, old anchors, generated reference sources, tests and provenance when moving them. Changes needed for tagged installation or Python-first examples must be separately reviewed and verified; do not silently rewrite tested code.

## What the draft enforces

- Both fixed files exist, are readable UTF-8 and are within the repository root.
- Exactly one non-empty top-level ATX title precedes the level-2 sections.
- Each required level-2 heading exists once, with exact spelling/case and in the specified order. Supplemental level-2 headings follow the required sections.
- Required sections contain something other than whitespace, headings, comments, a separator or a bare common placeholder.
- The application section contains explanatory text and at least one visible standalone Markdown image with non-blank alt text and a non-empty local asset.
- Get started contains a direct, plain inline Markdown link to the entry guide, rather than a code sample, image or comment.
- Installation contains a canonical tagged GitHub pip command for the brick's own distribution, with no noncanonical commands in explicitly marked shell fences in either essential page.
- Your first analysis includes a syntactically valid Python fenced block containing a call.
- Your first analysis links to a local parseable notebook under `notebooks/` with a code cell, or contains the exact absence statement if no notebook route is declared. An invalid existing route register is a finding; a missing register is not proof no notebook exists.

The scanner deliberately supports literal column-zero ATX headings, not HTML or Setext headings. It handles ordinary fenced code, HTML comments and selected raw HTML containers; it is not a full CommonMark/GFM parser or rendered-site validator. An apparent link in arbitrary Markdown can still require review. The non-empty check is only a minimum structural check: it does not prove complete, meaningful or accurate explanations. It does not execute examples, establish that the call is to a public API, resolve remote release tags, verify release compatibility, prove that a notebook is user-facing or executable, infer capabilities, check arbitrary links, check image contents or enforce scientific correctness. It checks explicitly labelled shell fences, not all possible ways CLI instructions can be disguised. Two known conservative limits: an indented code block holding a line of three or more backticks is read as an opening fence and hides the rest of the page (F2), and a notebook link on an indented list-continuation line is not seen (F3); write such content in a fenced block or as an unindented line. Review these limits rather than treating a passing gate as a complete scientific audit. It does not enforce length budgets or the advanced guide, documentation hub or llms.txt. A future site may import and validate the same source pages separately.

## Run the draft

Python 3.11 or newer, standard library only. From MorphoBricks-Spec:

```bash
python -I -m unittest discover -s tools -p test_documentation.py -v
python tools/gates/documentation.py /path/to/brick
```

The command returns 0 if both files pass, 1 for findings, and argparse's 2 for invalid invocation. It does not change files, access the network, import the analysed brick or skip missing pages. Findings have stable keys independent of source line numbers. The [checker](../tools/gates/documentation.py), [entry content checks](../tools/gates/documentation_usage.py) and [tests](../tools/test_documentation.py) are a draft, not active mandatory gates.

## Adoption

Follow [ADR 0016](adr/0016-federated-documentation.md#migration-and-acceptance). The draft Issue fields map directly to `scan.Finding(gate, file, function, what, size, detail)` (section to function, rule to what). Adapt within the existing runner rather than create a separate baseline implementation. Determine which findings may be baselined and how the migration is activated, with G1/G2 protection. Pilot FiberFeatures, move CLI material and existing detailed user pages into the indexed advanced layer where safe, and preserve anchors, executable blocks, generated references and tests. Do not silently enable D1/D2 on all bricks before migration.
