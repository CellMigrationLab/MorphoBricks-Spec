# GR3: dynamic call edges in GR2's graph (21 December 2026)

**Report only. Not a gate.** Roadmap item GR3 (`MorphoFeature` `docs/restart/ROADMAP-2026-12-19.md`, branch
`claude/restart-doc`). It extends GR2 ([GR2-IMPACT-2026-12-21.md](GR2-IMPACT-2026-12-21.md)).

GR2 links `f -> g` when it can resolve the name `f` reads. It cannot when the name hangs on an object
(`run.masks()`), or when something else makes the call (a plugin loader, pytest, an override, a hook string).
`--dynamic` adds those edges. Without it, every command gives what it gave before.

```bash
python tools/impact_graph.py graph    BRICK... --dynamic
python tools/impact_graph.py impact   BRICK --base main --with OTHER... --dynamic
python tools/impact_graph.py validate BRICK... --dynamic
python tools/impact_graph.py impact   BRICK --base main --areas src,tests,tools,notebooks
```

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
| `super`, `override` | `super().m()`; a base method to the methods that override it | high; medium |
| `dunder`, `framework_hook` | a class to its special methods; to the methods a framework calls (`logging.Filter.filter`, `torch.nn.Module.forward`, module `__getattr__`) | high |
| `callback`, `executor`, `higher_order` | a function given to `on_click`, `atexit.register`...; to a pool or thread; to `map`, `sorted(key=)`, `partial` | high |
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

The aim is under 5%. The measure is GR2's: (weak references whose method name exists + unknown names) over
(resolved + those). Same references before and after; guesses (`name_only`) count as **unresolved**.

| Brick | All code: before | after | Package only: before | after |
|---|---|---|---|---|
| morphobricks-preprocessing | 34.3% | 3.2% | 32.2% | 2.7% |
| morphobricks-normalization | 31.4% | 3.1% | 29.4% | 2.9% |
| CellPatcher | 29.9% | 4.1% | 31.3% | **5.4%** |
| MorphoEmbed | 27.6% | **5.5%** | 26.7% | **6.9%** |
| MorphoObjects | 30.9% | 3.9% | 25.3% | 3.6% |
| MorphoRelate | 26.6% | 1.9% | 25.1% | 1.4% |
| MorphoFeature | 28.4% | 4.8% | 33.0% | **6.7%** |
| fiberfeatures | 22.8% | 2.4% | 26.7% | 2.8% |
| MorphoCoverage | 30.2% | 4.3% | 29.8% | **5.4%** |

**Over all code, eight of nine bricks meet the aim; over package code, five of nine.** Bold is above it.

Read the drop with care:

- **Most of it is not new edges.** Of about 58,000 unresolved references, some 20,000 turn out to be plain fields of
  the bricks' classes and 23,000 objects from outside (numpy, pandas, `str`, `Path`). Those were never missing edges.
  About 5,700 are methods or properties of the bricks: those are the real gain.
- **"Outside" and "field" can be wrong**, and a wrong one hides a missing edge. In random samples 1 of 45 "outside"
  verdicts was wrong (its cause is fixed) and none of 35 "field" verdicts. In a subset picked because it looked
  suspicious (228 references), about 8 of 45 were wrong and not all of those are fixed.
- **GR2's measure does not count `f().x` or `rows[0].x`.** There are about 13,000; 12,000 are now settled and 1,750
  are not.

What remains (about 6,800 references, 161 of them guessed), and why reading source cannot settle it:

- untyped parameters, `object` and `Mapping` records passed through several layers (most of MorphoFeature and
  MorphoCoverage);
- values from torch and pandas that arrive through untyped parameters (most of MorphoEmbed);
- names that exist only after a notebook cell or documented block is `exec`-uted (tests);
- attributes of a caught generic exception (`error.code`);
- names computed at run time: 363 `getattr` on a module or class, 46 `import_module`. They get no edge and are counted
  in the report.

Annotating those parameters, or a run-time trace, would be the next step; more static rules would mostly guess.

## Are the edges right?

30,136 dynamic edges on the nine bricks, 2,921 from package code; the full table is in
[GR3-DYNAMIC-EDGES-2026-12-21-graph.md](GR3-DYNAMIC-EDGES-2026-12-21-graph.md). Each sampled edge was read against the
source by the author of the code, not by a second reader.

| Sample | False |
|---|---|
| 20 random edges, all code | 0 of 20 |
| 20 random edges, package code | 0 of 20 |
| `file_read`, all of them | 0 of 12 |
| `name_only`, random (judged from the line and the object's name only) | 0 of 25 |

Zero of 40 random edges still allows a true rate of up to about 7% (95%). The samples also shaped the rules: a first
version linked files that a brick writes itself (`report.html`, `settings_used.toml`) to another brick writing the same
name, mostly wrongly, and 2 of 8 `name_only` guesses were false. Both rules were narrowed, then sampled again. The
random edges are mostly fixtures and test helpers, which are easy; the package sample is the harder test.

An edge that is right is not a call that always happens: an `override` edge says it can.

## Does it find more on history?

*Pending: the run on GR2's 100 pull requests is queued.*

## A real change

Preprocessing #780 stopped at a callback in GR2. With `--dynamic`:

| | static | `--dynamic` |
|---|---|---|
| Affected scopes | 2,060 | 7,161 |
| of them in packages | 148 | 476 |
| Affected outputs | 35, all in preprocessing | 191, in seven bricks |

Everything found without the flag is still found. It now reaches MorphoFeature, CellPatcher and fiberfeatures, but
five times as many outputs are named; how many of them really changed was not checked. Use it to ask "what could this touch", with
`--depth` or `reached_through` to narrow it, not as a list of what changed.

## Run time and memory

*Pending: same queued job.*

## Two follow-ups from GR2's review

- **`impact --areas`**: changes in the named folders count as changes (default `src`, as before). With `tests`,
  `tools` or `notebooks`, a data file of that folder counts too, through the scopes that read it.
- **A brick that reads another brick's files** (`file_read`, with `--dynamic`): MorphoFeature's `MANIFEST_FILE` is linked
  to the four `morphofeature_provider.json`, and through their hook strings to the functions they name;
  preprocessing's `FILENAME` to the five `morphobricks_consumer.toml`; MorphoCoverage to the writers of
  `coverage.json` (MorphoFeature) and `morphobricks_entry.json` (preprocessing). A file that several bricks write, or
  whose name is built at run time, is not linked.

## Limits

- Inference ignores order: a variable has every class it is given anywhere in the function.
- A wrong annotation is believed.
- The callback, executor and framework names are lists; a library that is not in them gives `callable_arg` at best.
- `monkeypatch.setattr("pkg.mod.f", ...)`, `globals()[name]` and `pickle` by name give no edge.
- Each brick's vendored `tools/gates/` is counted in that brick.
- A bare `getattr(self, name)` over many fields is counted, not linked.
