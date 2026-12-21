# GR3: dynamic call edges (21 December 2026)

**Status: draft, report only. Not a gate.** Roadmap item GR3 (graph-based strategy GR1–GR6,
`MorphoFeature` `docs/restart/ROADMAP-2026-12-19.md`, branch `claude/restart-doc`). It feeds GR2 (static
call graph and output → producer links), and through it GR4 (roles), GR5 (Spec tool and gate) and GR6
(roll-out and function index).

## What it does

A static scan links `f → g` when `f`'s body contains `g(...)`. Many functions of the bricks are never
called that way: they are handed to something that calls them later. Without those edges they look
dead, and a change to them looks harmless. [`tools/graph/dynamic_edges.py`](../../tools/graph/dynamic_edges.py)
(standard library only; reads source with `ast`, imports and runs nothing) finds them in every `.py` file and
notebook code cell of the bricks it is given, plus `pyproject.toml`, `setup.py` and the JSON package data.

```bash
python tools/graph/dynamic_edges.py ../morphobricks-preprocessing ../MorphoFeature ... --format jsonl
```

All bricks given are indexed together, so an edge into another brick's package resolves (for example a
MorphoFeature widget callback that is a normalization function, or the provider entry points).
`--format json` adds the kind table and unparsed files, `--format markdown` writes the per-brick report,
`--package-only` keeps edges whose site is in the brick's package (no tests, tools, notebooks, `app/`).

## Edge format (for GR2)

One JSON object per edge (`jsonl`: one per line):

| field | meaning |
|---|---|
| `brick` | the brick whose file holds the site |
| `caller`, `callee` | GR2's node ids `module:qualname`: `module` is the import name inside a package and `Brick/relative/path.py` (or `.ipynb`) for any other file; `qualname` is the dotted path of definitions (`Class.method`, `outer.inner`); module-level code is `<module>` |
| `kind` | the mechanism (table below) |
| `site` | `path:line` relative to the brick root (`x.ipynb:cell3:12` in notebooks) |
| `confidence` | `high`: called by that mechanism whenever the site runs; `medium`: a heuristic (dispatch table, override, callable passed to an unknown function); `low`: a guess (unresolved callee, `module:*` wildcard, property matched by name only) |
| `via` | the call, decorator, table or hook that carries the edge |
| `resolved` | false when `callee` is text as written or a wildcard, not a node of the bricks |

Synthetic callers stand for what is outside the code: `entrypoint:<group>` (`entrypoint:morphofeature.providers`,
`entrypoint:console_scripts`, `entrypoint:morphobricks.consumers`), `dynamic-import:*` (any `import_module` of a
computed name), `framework:<name>` (`framework:pytest`, `framework:python-data-model`,
`framework:logging.Handler`, `framework:torch.nn.Module`, `framework:module-attribute`). One site gives one
edge per callee: when two rules match, the stronger kind is kept (`PRIORITY`).

**How GR2 merges.** Add every edge as an edge `caller → callee` of GR2's graph (same node ids); add the synthetic nodes as roots (or, for impact, as pass-through nodes). The plugin
chain then needs no special case: `plugin_loader` edges go from the function that calls
`entry_points(group=G)` to `entrypoint:G`, and `entry_point` edges go from `entrypoint:G` to each brick's
declared target, so `morphofeature.<loader> → entrypoint:morphofeature.providers →
fiberfeatures.morphofeature_provider:create_provider` is an ordinary path. Hook strings work the same way:
`morphofeature.request_checks:import_hook` (computed `import_module`) → `dynamic-import:*` →
`fiberfeatures.morphofeature_checks:check_call` (from `morphofeature_provider.json`). For dead-code use,
keep `low` out or count it separately; for impact, keep all.

**Alignment with GR2** (branch `claude/gr2-impact-graph`, commit 218f0d4, read when it appeared on
21 December; none of its files are touched here). The node ids are GR2's (`tools/graph/build.py`): same
`module:qualname`, `Brick/path:qualname` outside packages, nested functions as `outer.inner`, `<module>`
for module code, folder name as brick. GR2's edges are `src -> dst -> kind` with kinds `call`, `load` (a
name used as a value) and `init`. Its `load` edges already reach many callbacks and table entries but as
*reads*; GR3 gives the same pairs a mechanism and a confidence (`callback`, `executor`, `dispatch` ... are
strong references, as GR2's section "What GR3 (dynamic edges) must add", item 2, asks), and adds the edges
GR2 cannot see: `getattr`, hook strings, entry points and their loaders, fixtures, tests as roots, `@property`
reads, overrides, framework hooks, dunders beyond `INIT_METHODS`, decorator application. To merge: for each
GR3 edge whose `caller` and `callee` are GR2 nodes, set `edges[caller][callee] = kind` unless GR2 already has
`call`; add the synthetic nodes. GR2's items 1 (typing the remaining weak references), 4 (names built at run
time beyond f-string prefixes) and 5–6 (value-level truth, precision) are not done here.

## Kinds

| kind | what makes the call | confidence |
|---|---|---|
| `callback` | `on_click`, `observe`, `events.register`, `atexit.register`, `signal.signal`, `add_done_callback`, `callback=`/`on_*=` keywords; lambdas resolved to the calls inside them; `partial` unwrapped | high |
| `executor` | `submit`, `Pool.map`/`imap`/`starmap`, `apply_async`, `run_in_executor`, `Thread`/`Process`(`target=`) | high |
| `higher_order` | `map`, `filter`, `sorted(key=)`, `functools.partial`, `field(default_factory=)`, `reduce`, `scipy.optimize.*` | high |
| `callable_arg` | a function of the bricks passed as an argument to any other call | medium |
| `dispatch` | function stored in a dict/list/tuple literal; edges go from every function that reads the table (module-level, class-level via `self.TABLE`, imported, or local) to every entry | medium |
| `getattr` | `getattr(module_or_class, "name")` (high), an f-string or `+` prefix (`getattr(self, f"_visit_{k}")`: every matching member, medium), any other name (`module:*`, low); `getattr(import_module("m"), "f")` | high / medium / low |
| `import_module` | `importlib.import_module("m")` (high) or of a computed name (→ `dynamic-import:*`, low) | high / low |
| `import_string` | a `"package.module:function"` string that resolves, in Python constants or package JSON (provider hooks) | high |
| `entry_point` | `[project.scripts]`, `[project.entry-points.*]`, `setup.py` `entry_points` | high |
| `plugin_loader` | `entry_points(group=G)` with `G` a literal or a constant (also imported) | high |
| `registry` | a decorator of the bricks that stores the function; `@singledispatch_function.register` | high |
| `decorator` | a decorator of the bricks wrapping a function (decorator → decorated), and its application (scope → decorator) | medium / high |
| `property` | `@property`/`cached_property` read on `self`, a class of the bricks, or (low) any value when the name is compound and belongs to one property only | high / low |
| `override` | a method overriding a base-class method of the bricks (virtual dispatch: base → override) | medium |
| `framework_hook` | module `__getattr__`/`__dir__`, `logging.Handler.emit`/`Filter.filter`, `ast.NodeVisitor.visit_*`, `json.JSONEncoder.default`, `torch.nn.Module.forward`, `conftest.py` `pytest_*`, `@atexit.register`, traitlets `@observe` (table `FRAMEWORK_BASES`) | high |
| `dunder` | special methods (`__len__`, `__call__`, `__enter__`, `__post_init__` ...; not `__init__`/`__new__`) | high |
| `fixture` | a pytest fixture injected by parameter name (`conftest.py` in the folder and its parents, the same file, `name=`), and `usefixtures` | high |
| `root` | tests collected by pytest (`test_*` functions, `Test*` methods) | high |
| `reference` | a function referenced without a call (assigned, returned, stored, compared) | medium |

## Results on the nine bricks at `main` (21 December 2026)

Commits: CellPatcher 6e60b97, MorphoCoverage 96270f0, MorphoEmbed 8cd5c5d, MorphoFeature b9d775f,
MorphoObjects f313114, MorphoRelate ce2eeba, fiberfeatures eb402bc, morphobricks-normalization 906edc7,
morphobricks-preprocessing e1d9b45. Every file parsed;
the run takes about a minute.

The full count table (all sites and package-only, per kind and brick) with three examples per kind and
brick is [GR3-dynamic-edges-2026-12-21-report.md](GR3-dynamic-edges-2026-12-21-report.md); the package-only
edges themselves (the input GR2 can test its merge on) are
[GR3-dynamic-edges-2026-12-21-package.jsonl](GR3-dynamic-edges-2026-12-21-package.jsonl).

| brick | all edges | tests: `root` + `fixture` | package edges | package edges by kind (largest first) | unresolved |
|---|---:|---:|---:|---|---:|
| CellPatcher | 1710 | 1452 | 106 | property 28, dunder 25, callback 12, higher_order 10, override 8, getattr 8, callable_arg 4, framework_hook 4, reference 3, decorator 2, dispatch 2 | 17 |
| MorphoCoverage | 4614 | 3389 | 624 | property 248, override 127, dunder 73, callable_arg 38, reference 37, higher_order 37, decorator 37, dispatch 18, getattr 5, framework_hook 2, executor 2 | 31 |
| MorphoEmbed | 745 | 567 | 60 | property 43, dispatch 7, import_module 2, import_string 2, callable_arg 2, framework_hook 1, higher_order 1, getattr 1, dunder 1 | 8 |
| MorphoFeature | 2298 | 1655 | 182 | property 39, dunder 34, callable_arg 26, reference 19, dispatch 17, higher_order 12, getattr 11, executor 10, callback 8, override 2, framework_hook 2, plugin_loader 1, import_module 1 | 20 |
| MorphoObjects | 548 | 452 | 17 | property 7, dunder 5, getattr 2, dispatch 2, higher_order 1 | 12 |
| MorphoRelate | 3843 | 2896 | 333 | property 91, callable_arg 84, dispatch 54, higher_order 40, dunder 20, getattr 17, reference 15, callback 8, executor 3, import_string 1 | 42 |
| fiberfeatures | 2355 | 1799 | 60 | property 13, callable_arg 12, reference 12, dunder 4, higher_order 4, callback 3, import_string 3, framework_hook 2, getattr 2, decorator 2, import_module 1, override 1, executor 1 | 21 |
| morphobricks-normalization | 963 | 775 | 69 | property 34, dunder 11, higher_order 8, override 7, callable_arg 3, getattr 3, reference 2, dispatch 1 | 20 |
| morphobricks-preprocessing | 10497 | 8211 | 779 | property 232, callback 156, higher_order 95, callable_arg 87, dunder 74, reference 65, dispatch 19, decorator 18, override 13, getattr 11, executor 6, framework_hook 3 | 55 |
| **all** | 27573 | 21196 | 2230 | property 735, callable_arg 256, dunder 247, higher_order 208, callback 187, override 158, reference 153, dispatch 120, getattr 60, decorator 59, executor 22, framework_hook 14, import_string 6, import_module 4, plugin_loader 1 | 226 |

Confidence over all 27573 edges: high 22439, medium 3978, low 1156.

**Does it remove false "dead" functions?** A crude baseline, independent of GR2: package functions and
methods (dunders excluded) whose name is never called (`name(...)` or `x.name(...)`) anywhere in the nine
bricks, tests included. Those are what a name-based static graph would call dead. GR3 gives an incoming edge
to most of them:

| brick | never called by name | reached by a GR3 edge | still unreached |
|---|---:|---:|---:|
| CellPatcher | 25 | 13 | 12 |
| MorphoCoverage | 111 | 87 | 24 |
| MorphoEmbed | 15 | 14 | 1 |
| MorphoFeature | 31 | 20 | 11 |
| MorphoObjects | 7 | 4 | 3 |
| MorphoRelate | 90 | 78 | 12 |
| fiberfeatures | 19 | 14 | 5 |
| morphobricks-normalization | 16 | 12 | 4 |
| morphobricks-preprocessing | 188 | 135 | 53 |
| **all** | 502 | 377 (75%) | 125 |

Kinds of the incoming edges of those 377 (a function can have several): property 142, dispatch 61, callable_arg 56, reference 47, higher_order 32, override 28, executor 12, callback 6, framework_hook 5, decorator 3.

The rest is either dead code or one of the blind spots below (mostly properties read on values of unknown
type whose name is too common to match safely, and methods reached only through duck typing).

**Checked against GR2's graph.** GR2's builder (`tools/impact_graph.py graph --full-json`, commit 218f0d4)
was run on the same nine checkouts. Every endpoint of a GR3 edge that is not a synthetic node or an unresolved
text is a GR2 node: 37 514 of 37 514. Of the 27 573 GR3 edges, GR2 already has 3 396 pairs as `load` (a name
used as a value) and 345 as `call`; GR3 gives those a mechanism and a confidence. The other 23 832 pairs are
new to GR2: 16 990 `root` and 4 173 `fixture` (test entries), and 2 669 in package and tool code, by kind:
`dispatch` 881 (GR2 reaches table *constants*; GR3 links the reader to each entry), `property` 509, `dunder` 345,
`reference` 215, `callable_arg` 159, `override` 158, `getattr` 110, `import_module` 89, `higher_order` 77,
`decorator` 50, `import_string` 24, `framework_hook` 23, `entry_point` 17, `plugin_loader` 7, `callback` 3,
`executor` 2.

**Hand check.** 30 random package edges of the heuristic kinds (`callable_arg`, `reference`, `dispatch`,
`higher_order`, `getattr`, `decorator`, `override`) were read against the source: all 30 were real
references; the `getattr` wildcards (`getattr(self, name)` over dataclass fields) are correct but tell
little, which is why they are `low`. An earlier version that matched properties by bare name produced
16 500 edges, mostly false (`.value` on widgets, `.size` on arrays); only compound names used by one
property and no other member of the bricks are kept now (930 edges).

## Known blind spots

1. **Values of unknown type.** `run.mask_axes`, `obj.method` where `run`/`obj` is a parameter, a return
   value or an instance attribute: no type inference (type hints are not read). Properties are matched by
   name only when the name is compound and unique; other properties and duck-typed methods stay unlinked.
   This is GR3's roadmap item "type hints where unknown clusters", and the runtime trace (`graph-trace`).
2. **Over-approximation.** A dispatch table links its reader to *every* entry; `dynamic-import:*` links
   every computed `import_module` to *every* hook string; a `getattr` prefix links to every matching member.
   Right for impact, too generous for "which function runs".
3. **Dynamic names beyond the patterns.** `globals()[name]`, `vars(obj)[name]`, `operator.methodcaller`/
   `attrgetter`, `eval`/`exec` of code text (about 200 `exec(...)` sites, mostly tests running notebook cells
   and documented code blocks: that code is not linked to the functions it calls), `pickle` by qualified
   name, `monkeypatch.setattr("pkg.mod.f", ...)` strings (83 sites).
4. **Registries built at run time.** Tables filled in loops or comprehensions, by `dict(zip(...))`,
   `.update(...)` later, or returned by a function; `__init_subclass__` and metaclass registries (none in the
   bricks today).
5. **Framework knowledge is a list.** Only the callback, executor and higher-order names in the module's
   tables and the bases in `FRAMEWORK_BASES` are known; any other library that calls back gives a
   `callable_arg` (medium) at best, and a method a third-party base calls by name is unlinked unless listed.
   Numba/CUDA kernel launches (`kernel[grid](...)`) and `@vectorize`/`@stencil` are not modelled.
6. **Overrides only within the bricks.** Abstract bases and protocols from outside, mixin order (the MRO is
   approximated depth-first) and structural typing are not linked.
7. **pytest.** Built-in and plugin fixtures (`tmp_path`, `monkeypatch`) have no node; `request.getfixturevalue("x")`
   (10 sites), `indirect` parametrisation and fixture overriding across conftest levels are approximated
   (the nearest definition wins).
8. **Where the code is.** Hook strings must be `module:attr` with a module of the bricks; dotted strings without
   a colon, TOML/YAML settings, `setup.cfg` entry points and code in `docs/*.md` are not read.
   Notebook cells that are not valid Python (after replacing magics and shell escapes) are skipped.
9. **Resolution.** Star imports, `sys.path` tricks and conditional imports (last binding wins) can hide or
   misplace a target; a module-level name rebound after its `def` still resolves to the `def`.
10. **Counts include vendored code.** Each brick's `tools/gates/` copy is counted in that brick (outside
    `pkg`).

## What is not done (rest of GR3)

Reading the tool's edges inside GR2's `Graph` (a `--dynamic EDGES.jsonl` option of `tools/impact_graph.py`,
GR2's file, left to that branch); the runtime trace for preprocessing, MorphoFeature and MorphoCoverage; reading type hints to resolve the
"unknown" receivers; resolving documented code through its imports; and the GR3 done criterion ("unknown"
under 5% per brick, hand check of each dead list) — that needs GR2's graph to measure. This module is the
static half GR2 can merge now.
