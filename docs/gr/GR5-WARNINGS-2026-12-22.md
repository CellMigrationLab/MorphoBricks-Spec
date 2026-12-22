# GR5, first step: two warnings

ADR 0018 ([pull request 167](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/167), accepted 22 December 2026) starts with two warnings. Both read code and git history only, never run a brick,
and end with exit 0 whatever they find (2 when the input cannot be used). Neither is a gate, and no brick vendors them.

## A function lost its last caller (check 3)

On a pull request, from a checkout of the Spec:

```bash
python tools/impact_graph.py callers BRICK --base origin/main
```

It lists each module-level function of the package that something other than a test used before the change, and nothing uses after it, with who used it. The author calls it again, removes it, or
says in one line why it stays. `--with OTHER_BRICK ...` also counts callers in other bricks: use it when the brick has users.

**Not seen:** methods; a function that was moved or renamed; a function whose only caller is itself unused; calls by a computed name (`--dynamic` adds some).

## A release removes a name another brick uses (check 2)

Before a release, with the released brick first and up-to-date checkouts of the others:

```bash
python tools/public_imports.py RELEASED_BRICK OTHER_BRICK ... --removed-since LAST_TAG
```

It lists each name the other bricks' packages use that the last release had and this one does not. The release pull request quotes the result (`--format markdown`).

**Not seen:** changed arguments, a changed meaning, attributes of objects, and the other bricks' tests and notebooks. Their own test suites remain the proof.

## Tried on the past

| Case | Result | Time |
|---|---|---|
| fiberfeatures `dc7d123` (5 December) | 2 functions, among them `check_unit_column`, the documented check that nothing called any more | 5 s; 65 s with the eight other bricks, first run |
| The 12 latest merges that changed `src/` in each of CellPatcher, MorphoCoverage, preprocessing and MorphoRelate | no warning in 48 | 48 in under 80 s |
| CellPatcher v0.10.0 against v0.9.1, with MorphoFeature as it was before its re-pin | both names that broke: `border_labels` and `normalization.repeat_groups` | 3 s |
| CellPatcher, normalization, preprocessing and MorphoCoverage today, each against its latest tag, with the eight other bricks | no name removed | 14 s for one |

What was adapted: `callers` reads the graph of GR2 (`Graph.callers`) through a new `lost_callers` in `tools/graph/impact.py`; `--removed-since` reuses GR1's `scan_brick` and its name resolution.
