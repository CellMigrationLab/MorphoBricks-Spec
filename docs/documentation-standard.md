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
| Get started | Direct link to `docs/usage.md`; identify available routes without inventing interfaces. |
| Limitations | Scientific caveats, unsupported inputs and capabilities. |
| Documentation | Link to further local documentation and shared MorphoBricks documentation where available. |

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
| Installation | Installation of a documented release or development revision; link to detailed installation guidance if needed. |
| Prepare your inputs | Required data and how to prepare it; link to authoritative preparation guidance. |
| Your first analysis | Complete standard standalone analysis, with a Python route where supported; other supported interfaces may link to equivalent workflows. |
| Change the settings | Discover and modify actual TOML settings or public parameters. If the task has no configurable settings, state that explicitly. |
| Check that it worked | Find outputs; assess execution, exclusions, scientific validity and QC. |
| If something does not work | Common errors/refusals and corrective actions. |

The recommended title is “How to use [package name]”; the mechanical check requires one non-empty title, not a particular title string. Use subheadings for separate supported routes. Keep specialist workflows in their existing pages for now. A direct, explicitly named link to a prerequisite or canonical example is allowed. Do not make a user navigate a chain of unrelated pages. Do not make MorphoFeature a dependency of standalone workflows that do not need it. Never invent interfaces, settings or input information.

## Initial editorial standard

Start from the scientific question. Introduce terminology before using it. Write concise paragraphs, meaningful headings, practical complete workflows and explicit scientific limitations. Use British English in prose; preserve exact software identifiers and package names. Keep the primary reading path short, with suggested prose targets of 800 words for the README and 1,800 for usage (not blocking limits; no word counter in this draft). Preserve essential warnings where decisions are made. Link to the authoritative deeper explanation rather than duplicate it. Do not edit numerical or scientific facts as a structural migration; flag contradictions for owner review. Preserve code blocks and executable markers byte-for-byte, old anchors, generated reference sources, tests and provenance.

## What the draft enforces

- Both fixed files exist, are readable UTF-8 and are within the repository root.
- Exactly one non-empty top-level ATX title precedes the level-2 sections.
- Each required level-2 heading exists once, with exact spelling/case and in the specified order. Supplemental level-2 headings follow the required sections.
- Required sections contain something other than whitespace, headings, comments, a separator or a bare common placeholder.
- The application section contains explanatory text and at least one visible standalone Markdown image with non-blank alt text and a non-empty local asset.
- Get started contains a direct, plain inline Markdown link to the entry guide, rather than a code sample, image or comment.

The scanner deliberately supports literal column-zero ATX headings, not HTML or Setext headings. It handles ordinary fenced code, HTML comments and selected raw HTML containers; it is not a full CommonMark/GFM parser or rendered-site validator. An apparent link in arbitrary Markdown can still require review. The non-empty check is only a minimum structural check: it does not prove complete, meaningful or accurate explanations. It does not execute examples, infer capabilities, check arbitrary links, check image contents or enforce scientific correctness. It does not enforce length budgets or the advanced guide, documentation hub or llms.txt. A future site may import and validate the same source pages separately.

## Run the draft

Python 3.11 or newer, standard library only. From MorphoBricks-Spec:

```bash
python -I -m unittest discover -s tools -p test_documentation.py -v
python tools/gates/documentation.py /path/to/brick
```

The command returns 0 if both files pass, 1 for findings, and argparse's 2 for invalid invocation. It does not change files, access the network, import the analysed brick or skip missing pages. Findings have stable keys independent of source line numbers. The [checker](../tools/gates/documentation.py) and [tests](../tools/test_documentation.py) are a draft, not active mandatory gates.

## Adoption

Follow [ADR 0016](adr/0016-federated-documentation.md#migration-and-acceptance). The draft Issue fields map directly to `scan.Finding(gate, file, function, what, size, detail)` (section to function, rule to what). Adapt within the existing runner rather than create a separate baseline implementation. Determine which findings may be baselined and how the migration is activated, with G1/G2 protection. Pilot FiberFeatures and preserve its existing advanced pages, anchors, executable blocks, generated references and tests. Do not silently enable D1/D2 on all bricks before migration.
