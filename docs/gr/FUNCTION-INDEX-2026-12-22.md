# The function index: search before you write (22 December 2026)

**Report only. Not a gate.** Goal 3 of the [roadmap](../roadmap.md) asks for a list of all functions that agents search before they write code. It is
read from the same graph as [GR2](GR2-IMPACT-2026-12-21.md), with the roles of [GR4](GR4-ROLES-2026-12-22.md).

## Use it in two steps

**Update your clones first** (`git pull` in each brick): the index shows the files on your disk, not the bricks' `main`.

```bash
# 1. before writing: words of the task, not a guessed name; try two wordings
python tools/function_index.py find "read the pixel size of a field" ~/bricks/*

# 2. after drafting, before the pull request: what does the draft look like?
python tools/function_index.py twins draft.py ~/bricks/*
```

`find` also takes `--public`, `--brick NAME`, `--role compute` (or `files`, `settings`, `show`, `pass`), `--top` and `--json`. `list` gives the whole index.

- `twins FILE` on a file inside a brick leaves out that whole file, so a copy in the same file is not reported. Name the function instead: `twins module:name`.
- A package file that does not parse is not in the index; one line on stderr names it.

## Summary

- **Step 1 finds the existing function in the first ten about half of the time** on the first wording, and in two thirds on the second. A search that finds nothing is
  no proof that nothing exists.
- **Step 2 finds copies, also renamed ones, and misses rewritten ones.** With both steps, 27 of 32 past duplicates would have been noticed.
- **The index is not committed anywhere.** It is made from the files on disk when someone searches: always current, no daily commit,
  and a private brick's names never leave the computer that has its checkout.

## What a row holds

Name, brick, module, kind, file and line; `private`, `public` or `undeclared` (GR1's rule: a name without underscore that the brick does not list in `__all__` is
undeclared); the first docstring line, or `(no docstring)`; inputs and output in short; the role, with both candidates when GR4 is unsure; how many functions use it, and
which other bricks do.

| Brick | Rows | Modules | Classes | Functions | Methods | Public | Undeclared | Private | No docstring | Used by another brick |
|---|---|---|---|---|---|---|---|---|---|---|
| CellPatcher | 730 | 59 | 74 | 425 | 172 | 165 | 379 | 186 | 144 | 29 |
| fiberfeatures | 1,275 | 105 | 71 | 1,008 | 91 | 111 | 651 | 513 | 101 | 0 |
| normalization | 490 | 47 | 42 | 314 | 87 | 134 | 179 | 177 | 57 | 76 |
| preprocessing | 6,355 | 491 | 661 | 3,392 | 1,811 | 507 | 3,324 | 2,524 | 549 | 139 |
| MorphoCoverage | 4,207 | 317 | 250 | 3,042 | 598 | 151 | 1,029 | 3,027 | 314 | 6 |
| MorphoEmbed | 484 | 51 | 31 | 370 | 32 | 48 | 242 | 194 | 6 | 0 |
| MorphoFeature | 1,435 | 111 | 150 | 814 | 360 | 184 | 762 | 489 | 48 | 0 |
| MorphoObjects | 320 | 36 | 43 | 206 | 35 | 27 | 159 | 134 | 4 | 0 |
| MorphoRelate | 1,533 | 141 | 120 | 1,122 | 150 | 27 | 865 | 641 | 32 | 1 |
| **All** | 16,829 | 1,358 | 1,442 | 10,693 | 3,336 | 1,354 | 7,590 | 7,885 | 1,255 | 251 |

"Used by another brick" counts package code only, not tests or notebooks.

## Test: would it have found the function that already existed?

A case is a function that was written although one like it existed. For each, an AI reader saw only the body of the copy, without its name and docstring, and wrote
two queries as if it had not been written yet. It did not know what the existing function is called. The copy itself was taken out of the index. A case counts
when the existing function is in the first ten results.

**First set, 32 cases.** 21 between bricks: the 19 of the [topology study](TOPOLOGY-2026-12-21.md) plus `sha256_file` and `output_files`, also named there. 11 from an earlier
clean-up inside MorphoCoverage (commit `69d9ede`). The tool was frozen before the queries were run.

**Second set, 19 cases.** After the first run the search was improved (more synonyms, such as checksum for SHA-256, and more of the docstring). So 19 new cases were
taken for a fair figure: 30 random pairs of look-alikes between bricks, kept when reading showed them to be the same function. Tool frozen again.

| | First query: top 1 | top 3 | top 5 | **top 10** | Either query: top 10 | `twins` on the draft | Query or `twins` |
|---|---|---|---|---|---|---|---|
| First set, blind | 9 | 13 | 15 | **18 of 32 (56%)** | 22 (69%) | 21 (66%) | **27 (84%)** |
| – between bricks | 5 | 8 | 10 | 11 of 21 | 13 | 11 | 16 |
| – inside MorphoCoverage | 4 | 5 | 5 | 7 of 11 | 9 | 10 | 11 |
| **Second set, blind, improved search** | 3 | 6 | 6 | **10 of 19 (53%)** | 13 (68%) | not a fair test | – |
| First set, improved search (no longer blind) | 13 | 13 | 16 | 21 of 32 | 24 | – | – |

- The improvement helped the cases it was made on (18 to 21) and shows no gain on new ones. Expect half on the first query, not two thirds.
- `twins` finds all 19 of the second set, but those were found with the same comparison, so that says nothing.
- The five that neither step found, blind: `read_calibration`, `fov_calibration`, `_squared`, `to_cyx` and `output_files`. The calibration helpers (F2, F3) and the projection (F5) are
  the duplicates that mattered most. They were rewritten with other words and other code. For those, knowing which brick owns the subject remains the only way.
- Judging and query writing were done by AI readers, not people.

## Where it lives, and why

| Option | Stays current | Private names | Cost | |
|---|---|---|---|---|
| A file committed in each brick | only with a commit for every code change | stay in the brick | MorphoCoverage does this: its index is 2.3 MB and 183 commits changed it since 10 October. No search across bricks | no |
| One file in this repository | needs a job that reads nine repositories | **would publish five private bricks** | – | no |
| **Made on demand from the checkouts** | always: it reads the files as they are | stay on the computer that has the checkout | first run about 2 minutes for nine bricks, then 2 s, or 8 s after a change; `twins` 41 s the first time, then 15 s | **chosen** |

- Facts are kept by file content in `~/.cache/morphobricks/graph`, outside every repository (about 180 MB for nine bricks). It can be deleted at any time.
- `list --output FILE` and `--cache FOLDER` refuse a place inside a git checkout, unless it is the checkout of the only brick listed. So a private index cannot land in this repository or in another
  brick by accident. The printed results can: do not paste private names into a public issue or pull request.
- An agent sees only the bricks it has checkouts of. Without access to a private brick it cannot find what is there.
- Nothing to vendor and nothing to change in a brick. MorphoCoverage's own index and its test keep working; whether to retire them is for GR6.

## Built on what was there

| Addition | Adapted from |
|---|---|
| Docstring and signature in the facts | `_scope_record` in `tools/graph/facts.py`; `first_line` and `signature` of MorphoCoverage's `tools/function_index.py` |
| Rows | `topology.reverse`, `roles.roles`, GR1's `is_private`, `public_api` and `_in_declared_module` |
| Word search | `lexical`, `words`, `stem` and `SYNONYMS` of MorphoCoverage's `tools/search.py`, without its optional embedding model (a dependency) |
| Look-alikes | `units_of`, `twin_groups`' keys, `near_twins`, `formula_groups` and `operation_twins` of `tools/graph/duplicates.py`. `near_twins` gained `only`, to compare one function with all |
| Cache | `FactCache` |

## Reproduce

Same revisions as [GR4](GR4-ROLES-2026-12-22.md#reproduce). The second set was drawn with seed 20261224. The cases and queries quote private code and are not in this repository.
Tests: `tools/test_function_index.py`.
