# GR3: dynamic call edges in GR2's graph (21 December 2026)

**Report only. Not a gate.** Roadmap item GR3 (`MorphoFeature` `docs/restart/ROADMAP-2026-12-19.md`, branch
`claude/restart-doc`). It extends GR2 ([GR2-IMPACT-2026-12-21.md](GR2-IMPACT-2026-12-21.md)).

GR2 links `f -> g` when it can resolve the name `f` reads. It cannot when the name hangs on an object
(`run.masks()`), or when something else makes the call (a plugin loader, pytest, an override, a hook string).
`--dynamic` adds those edges. Without it, the graph and its numbers are what they
were; `impact` gains one section, on what it may be missing.

```bash
python tools/impact_graph.py graph    BRICK... --dynamic
python tools/impact_graph.py impact   BRICK --base main --with OTHER... --dynamic
python tools/impact_graph.py validate BRICK... --dynamic
python tools/impact_graph.py impact   BRICK --base main --areas src,tests,tools,notebooks
```

## Is it worth its cost?

**Not as the default for every pull request. Yes on demand, and in a nightly or batch run.**

- On GR2's 100 past pull requests it finds 3 more changed outputs (474 instead of 471, of 3,071), for 15 more wrong ones.
  Recall stays about 15%, measured against recorded changes only.
- It selects 28% more tests: 43% of them instead of 34%. Whether any of those extra tests would have failed is not known.
- A run on one brick takes about 18 s instead of 4 s; on nine bricks 74 s and 1.5 GB instead of 10 s and 0.5 GB.
- What it adds is between bricks, which history cannot show: without it, only 30 of the 1,659 functions under
  the providers' `run_fov` reach MorphoFeature's package; with it, all do. Use it before changing something another brick calls, loads or reads.

## One graph

- Same nodes, same resolver, same cache as GR2. [`dynamic_facts.py`](../../tools/graph/dynamic_facts.py) reads one
  file into facts, stored in GR2's cache by blob; [`dynamic_edges.py`](../../tools/graph/dynamic_edges.py) works on
  GR2's linked graph and adds edges to it. The first draft of this work had its own index, resolver and command; it
  is gone.
- Every edge says what it is: GR2's kinds (`call`, `load`, `init`) are static, `dynamic:<kind>` is dynamic. A static
  edge is never replaced. When a dynamic mechanism explains a pair GR2 already has (a function handed to
  `pool.submit`), the pair keeps its static kind and gets a label beside it.
- `graph --full-json` lists each edge with `origin`, `kind`, `confidence`, `via` and `site`. `impact --json` gives
  `reached_through`: for each affected scope, the scope and the edge it was reached by.
- Standard library only; reads source, imports and runs nothing.

## Kinds

| Kind | What makes the edge | Confidence |
|---|---|---|
| `typed`, `property` | a method or property on an object whose class is inferred: constructor, annotation, return value, `with`, loop, container, `isinstance`, or the arguments its callers pass | high; medium when several classes fit |
| `super`, `override` | `super().m()`; a base method to those that override it, and a `Protocol`'s method to the package classes that fit it | high; medium |
| `dunder`, `framework_hook` | a class to its special methods; to the methods a framework calls (`logging.Filter.filter`, `torch.nn.Module.forward`, module `__getattr__`) | high |
| `callback`, `executor`, `higher_order` | a function given to `on_click`, `atexit.register`...; to a pool or thread; to `map`, `sorted(key=)`, `partial` | high |
| `callback`, on the calling side | a function or class called through a parameter, a variable or a table (`on_result(row)`) | medium |
| `callable_arg`, `dispatch` | a function passed to any other call; stored in a table | medium |
| `registry` | a decorator that stores the function (none in the nine bricks today) | high |
| `getattr` | `getattr(x, "name")`; `getattr(x, f"on_{kind}")` gives every member with that prefix | high; medium |
| `import_module`, `import_string` | `import_module("m")`; a `"module:function"` string in code or package JSON | high |
| `entry_point`, `plugin_loader` | `pyproject.toml`/`setup.py` entry points; the code that loads a group, through a node `entrypoint:<group>` | high |
| `fixture`, `beside` | a pytest fixture; a test or tool that imports a file of its own folder | high |
| `module_name` | a name bound in a module's body by unpacking or a loop, linked to that body | high |
| `file_read` | a data file another brick ships (high), or that exactly one other brick writes (medium) | high; medium |
| `name_only` | a guess: one method in the bricks has that compound name, and the reader's brick imports from its brick | low |

## The unresolved share

**GR2's done criterion, under 5% in every brick, is not met.** MorphoEmbed is above it over all code, and four bricks
are above it over package code. The measure is GR2's: (weak references whose method name exists + unknown names) over
(resolved + those). Same references before and after; guesses (`name_only`) count as **unresolved**.

| Brick | All code: before | after | Package only: before | after |
|---|---|---|---|---|
| CellPatcher | 30.0% | 4.0% | 31.3% | **5.1%** |
| MorphoCoverage | 30.3% | 4.2% | 29.9% | **5.3%** |
| MorphoEmbed | 27.5% | **5.2%** | 26.6% | **6.5%** |
| MorphoFeature | 28.5% | 4.6% | 33.0% | **6.5%** |
| MorphoObjects | 31.1% | 3.7% | 25.4% | 3.5% |
| MorphoRelate | 26.6% | 1.8% | 25.1% | 1.3% |
| fiberfeatures | 22.7% | 2.2% | 26.6% | 2.4% |
| morphobricks-normalization | 31.5% | 2.8% | 29.4% | 2.8% |
| morphobricks-preprocessing | 34.2% | 3.1% | 32.1% | 2.6% |

Bold is 5% or more.

Read the drop with care:

- **Most of it is not new edges.** Of 58,672 unresolved references, 20,170 turn out to be plain fields of the
  bricks' classes and 23,713 objects from outside (numpy, pandas, `str`, `Path`). Those were never missing edges.
  5,726 are methods or properties of the bricks: those are the real gain.
- **"Outside" and "field" can be wrong**, and a wrong one hides a missing edge. In random samples of the first version, 1
  of 45 "outside" verdicts was wrong (its cause is fixed) and none of 35 "field" verdicts. In a subset picked because
  it looked suspicious (228 references), about 8 of 45 were wrong, and not all of those are fixed. They were drawn
  (seeds 7, 7 and 11) from a temporary log of every verdict that is no longer in the code, so they cannot be redrawn.
- **GR2's measure does not count `f().x` or `rows[0].x`.** There are 13,089; 1,750 of them stay unresolved.

What remains (6,597 references, 162 of them guessed), and why reading source cannot settle it:

- untyped parameters, `object` and `Mapping` records passed through several layers (most of MorphoFeature and
  MorphoCoverage);
- values from torch and pandas that arrive through untyped parameters (most of MorphoEmbed);
- names that exist only after a notebook cell or documented block is `exec`-uted (tests);
- attributes of a caught generic exception (`error.code`), and what a loaded plugin returns;
- names computed at run time: 370 getattr on a module or class, 46 import_module. They get no edge and are counted in the report.

## Are the edges right?

31,200 dynamic edges on the nine bricks, 3,013 from package code; the full table is in
[GR3-DYNAMIC-EDGES-2026-12-21-graph.md](GR3-DYNAMIC-EDGES-2026-12-21-graph.md). Each sampled edge was read against the
source.

| Sample (Python's `random.seed`, over the edges sorted by name) | Read by | False |
|---|---|---|
| 42 random edges of the first version | the independent review | 0 of 42 |
| `typed` and `property` edges, first version | the independent review | 1 of 22, since fixed |
| calls through a parameter or variable, this version | the independent review | 1 of 42 |
| edges from a `Protocol`, all of them, this version | the independent review | 0 of 23 |
| 20 random edges, all code (1221), first version | the author | 0 of 20 |
| 20 random edges, package code (1222), first version | the author | 0 of 20 |
| calls through a parameter or variable, all code (2212) | the author | 0 of 20 |
| the same, package code (2213) | the author | 0 of 20 |
| edges from a `Protocol`, all of them, most judged from the names of both classes | the author | 0 of 23 |
| `file_read`, all of them | the author | 0 of 12 |
| `name_only`, 25 (2026), judged from the line and the object's name only | the author | 0 of 25 |

The one still false: `counting` in MorphoFeature's `tests/test_trials.py` (`_counting_scaling`) is linked to
`morphofeature.fits:crop_extents`, because unpacking `FITS["repeat_scaling"]` loses the key.

Zero of 42 still allows a true rate of up to about 7% (95%), and 1 of 42 up to about 13%. The samples also shaped the rules, so the later ones flatter
them: a first `file_read` linked files a brick writes itself, 2 of 8 `name_only` guesses were false, and one of 24
`Protocol` edges was a class that only shared a method name. Each rule was narrowed and read again. Most random edges are
fixtures and test helpers, which are easy; the package samples are the harder test.

An edge that is right is not a call that always happens: an `override` edge says it can.

The edges do not depend on the order the bricks are given in: all 31,038 at the older revisions below are the same with the
list reversed. Values
that depend on each other (two functions that call each other) are computed together until they settle.

## Does it find more on history?

A little. GR2's 100 pull requests, all depths:

| | static | `--dynamic` |
|---|---|---|
| Changed outputs found | 471 | 474 |
| Wrongly predicted | 759 | 774 |
| Missed | 2,600 | 2,597 |
| Recall (micro, macro) | 15.3%, 35.3% | 15.4%, 36.4% |
| Precision (micro, macro) | 38.3%, 56.5% | 38.0%, 56.6% |
| Pull requests with any hit | 37 | 37 |
| Changed scopes found back from the changed outputs | 1,605 of 7,468 | 1,717 of 7,483 |

No output found without the flag is lost, at any depth. The three new ones are in MorphoCoverage (#406 and #53). GR2's
misses are mostly names built at run time and constants followed as data, which these edges do not address. The median
pull request reaches 15% more scopes. The static column is the same as GR2's report; the dynamic run is in
[GR3-DYNAMIC-EDGES-2026-12-21-validation.md](GR3-DYNAMIC-EDGES-2026-12-21-validation.md).

`validate` builds one brick at a time, as in GR2. It says nothing about edges between bricks: a provider's `run_fov`
reaching MorphoFeature is checked by a test and by the count below, not by history.

### What it costs in tests

Test functions reached on the same 100 pull requests, one brick at a time (a test selected twice counts twice):

| Brick | Pull requests | Tests, static | Tests, `--dynamic` | of |
|---|---|---|---|---|
| CellPatcher | 5 | 2,897 (50%) | 3,155 (55%) | 5,776 |
| MorphoCoverage | 20 | 16,629 (37%) | 21,932 (49%) | 44,487 |
| MorphoEmbed | 6 | 692 (49%) | 894 (63%) | 1,408 |
| MorphoFeature | 12 | 4,213 (44%) | 5,188 (54%) | 9,562 |
| MorphoObjects | 5 | 352 (55%) | 467 (73%) | 640 |
| MorphoRelate | 20 | 8,728 (24%) | 10,928 (30%) | 36,700 |
| fiberfeatures | 20 | 7,586 (36%) | 9,210 (43%) | 21,185 |
| morphobricks-normalization | 9 | 1,539 (33%) | 1,597 (35%) | 4,620 |
| morphobricks-preprocessing | 3 | 3,118 (29%) | 5,028 (47%) | 10,734 |
| all | 100 | 45,754 (34%) | 58,399 (43%) | 135,112 |

92 pull requests select more tests, and none goes from no test to some. By test file it is 52% against 60%. The extra
tests were not run, so this does not say that the static choice misses a failure, nor that it is safe. The counts come
from a throwaway script on these graphs, not from a command of the tool; both columns follow the same graph, with and
without its dynamic edges. A few totals differ slightly from `validate`, which builds the static graph by itself.

## Across bricks: the providers

MorphoFeature calls each provider through a `Protocol` that no provider inherits from. In this version, `Provider.run_fov`
reaches the class in each provider brick that has its members and takes its parameters. All 1,659 functions under the four
`run_fov` (MorphoEmbed 205, MorphoObjects 179, MorphoRelate 947, fiberfeatures 328) then reach MorphoFeature: 613 of its
scopes, 43 of them in the package.

With static edges only, 30 of the 1,659 already reached MorphoFeature's package (36 of its scopes). All 30 are in
MorphoRelate (`config`, `config_values`, `config_rings`, `math.backends`, `registry._spec`), through `brick_backend`. 1,057
reached some scope of MorphoFeature, mostly outside the package: MorphoEmbed 28, MorphoObjects 154, MorphoRelate 875,
fiberfeatures 0. No `run_fov` itself reached any.

## A real change

Preprocessing #780 stopped at a callback in GR2. With `--dynamic`:

| | static | `--dynamic` |
|---|---|---|
| Affected scopes | 2,060 | 7,225 |
| of them in packages | 148 | 483 |
| Affected outputs | 35, all in preprocessing | 192, in seven bricks |
| Unresolved references that might add to it | 2,133 | 1,469 |

Everything found without the flag is still found. It now reaches MorphoFeature, CellPatcher and fiberfeatures, but five
times as many outputs are named; how many of them really changed was not checked. Use it to ask "what could this touch",
with `--depth` or `reached_through` to narrow it, not as a list of what changed.

Base `79c1ea6c1566`, head `7556aea2f8fd`. The other bricks were working trees at normalization 1bdeb81, CellPatcher
f652e56, MorphoEmbed 21e456f, MorphoObjects 6d73065, MorphoRelate a36958e, MorphoFeature b9d775f, fiberfeatures eb402bc
and MorphoCoverage c1aea67, older than the revisions of the other tables.

## What an impact does not know

`impact` now ends its summary with "This answer may be incomplete", with or without `--dynamic`, and the JSON has the full
lists (`not_followed`):

- the names to look at: a changed or affected function has that name, and a scope that was not reached reads it on an
  object the graph could not follow. Common names are counted apart and listed last: Python's own types have them, or
  they are left unresolved more than 20 times. For preprocessing #780 that is 35 names to look at and 9 common ones
  (`get` alone has 1,312 of the 1,806 references);
- how many names are computed at run time (counted with `--dynamic` only);
- files that do not parse, whose code is not in the graph. A byte-order mark no longer hides a file.

A notebook cell that does not parse is still left out without a word, as in GR1's reader.

## Run time and memory

All nine bricks, one process, on a laptop that was busy with other jobs, so the times are upper bounds.

| | static | `--dynamic` |
|---|---|---|
| `graph`, empty cache | 125 s, 266 MB | 228 s, 958 MB |
| `graph`, filled cache | 11 s, 385 MB | 169 s, 1.3 GB (57 to 74 s when less busy) |
| `validate`, 100 pull requests | 584 s, 606 MB | 1,556 s, 2.4 GB |

The static times are from the version before the review.

One `impact` (preprocessing #780, filled cache, a busy laptop): on its brick alone 4.0 s static and 18.4 s dynamic (0.5 GB);
with the eight other bricks 9.5 s and 73.8 s (1.5 GB).

## Two follow-ups from GR2's review

- **`impact --areas`**: changes in the named folders count as changes (default `src`, as before). With `tests`,
  `tools` or `notebooks`, a data file of that folder counts too, through the scopes that read it.
- **A brick that reads another brick's files** (`file_read`, with `--dynamic`): MorphoFeature's `MANIFEST_FILE` is linked
  to the four `morphofeature_provider.json`, and through their hook strings to the functions they name;
  preprocessing's `FILENAME` to the five `morphobricks_consumer.toml`; MorphoCoverage to the writers of
  `coverage.json` (MorphoFeature) and `morphobricks_entry.json` (preprocessing). A file that several bricks write, or
  whose name is built at run time, is not linked.

With `--dynamic`, an entry point added, removed or changed in `pyproject.toml` or `setup.py` is a change too: it seeds the
group's node, which the code that loads the group reads.

## Still open

From GR2's list of what GR3 must add:

- the runtime trace (item 1): done on 22 December 2026, see [the real calls](GR3-CALLS-2026-12-22.md);
- **keys through constants** (item 4): a constant followed through a list or a loop into the table that is written;
- **names built at run time** (item 5): a `produced_by` field, or data files read as sources of names;
- **value-level truth for preprocessing** (item 6);
- **precision** (item 7): stopping at helpers whose result reaches no output, or weighing outputs by distance.

From the roadmap: the hand check of each brick's list of dead functions was not done.

## After the review (22 December 2026, issue #158)

- `async for x in rows` over an `AsyncIterator[A]`, `AsyncIterable[A]` or `AsyncGenerator[A, ...]` gives `A`. No brick
  uses one today.
- `TABLE["key"]` gives that entry of a table written as a literal, also when it is unpacked and with `.get("key")`. A
  computed key, a key added later and a table with `**` still give every value. On the nine bricks this removes three
  wrong edges of 34,302 and changes no other.
- A class that inherits a `Protocol` and takes the method from another base is now linked: the check that left it out
  removed a real call. No edge of the nine bricks depends on it.
- The nine other changes of the code that no test noticed now fail one each.

## Limits

- **Two walks of base classes.** GR2's resolver has its own (`_method`, `_attr_type`); the linker's (`mro`) also follows
  bases imported from a file beside a test. Files are parsed once, and GR1's reader of entry points is reused.
- Inference ignores order: a variable has every class it is given anywhere in the function. The exception is
  `if isinstance(x, K):`, whose class holds in its branch only.
- A `Protocol` fits by its members and its parameter names, not by its types. Two unrelated classes with the same
  members would be linked. `Protocol[T]` is not seen, because GR2's facts drop subscripted bases.
- A wrong annotation is believed.
- The callback, executor and framework names are lists; a library that is not in them gives `callable_arg` at best.
- `monkeypatch.setattr("pkg.mod.f", ...)`, `globals()[name]` and `pickle` by name give no edge.
- **Vendored copies are not linked to their source**: a change in the Spec's `tools/gates/` does not reach the copies in
  the bricks. Each brick's copy is counted in that brick.
- A bare `getattr(self, name)` over many fields is counted, not linked.

## How to redo each table

`BRICKS` is the nine clones in the order of the table; revisions are those of the graph report unless a section says
otherwise.

The bricks moved during the work. The author's samples, the reversed-order check and the counts for the providers are at
older revisions: morphobricks-preprocessing 4ee3e39, morphobricks-normalization 8fe8d4f, CellPatcher afe1d95, MorphoEmbed 97c1d15, MorphoObjects fa06549, MorphoRelate 21382ce, MorphoFeature 8109c83, fiberfeatures 0d8c557, MorphoCoverage 522e4af.
`--rev` takes one name for all bricks, so check these out, or tag them, first.

```bash
# unresolved share, edge counts, run time (cold: empty folder; warm: the same command again)
python tools/impact_graph.py graph BRICKS --rev origin/main --dynamic --cache DIR --markdown graph.md --json graph.json
# history: the pull requests are the "Brick | PR" columns of the two validation reports
python tools/impact_graph.py validate BRICKS --limit 400 --prs BRICK:N,BRICK:N,... --cache DIR             # static
python tools/impact_graph.py validate BRICKS --limit 400 --prs BRICK:N,BRICK:N,... --cache DIR --dynamic
# preprocessing #780
python tools/impact_graph.py impact morphobricks-preprocessing --base 79c1ea6c1566 --head 7556aea2f8fd \
    --with OTHER_EIGHT [--dynamic] --json impact.json
# the edges the samples are drawn from: the list "dynamic", origin "dynamic"
python tools/impact_graph.py graph BRICKS --rev origin/main --dynamic --full-json full.json
```
