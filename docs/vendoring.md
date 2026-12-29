# Vendoring the Spec's test material into a brick

Owner decisions (2026-11-09):

- A brick gets the Spec's test material as a **pinned copy** made by one shared tool,
  [`tools/vendor.py`](../tools/vendor.py). The copy is a test fixture, not a runtime dependency.
- CI **fails** if a brick's copy differs from the Spec at its pinned commit.
- A weekly job **opens an issue** (it never blocks) when the pin is behind Spec main on files
  that matter.
- The Spec keeps the table of which brick pins which commit: [pins.md](pins.md).

The reference implementation is `tests/spec_fixtures/` of morphobricks-preprocessing; the tool
reproduces its `PIN.toml` format and hashing exactly. Principles: [conformance plan](conformance-plan.md) section 1.

## What is copied

`vendor.py` copies this standard set, laid out as in the Spec, into `tests/spec_fixtures/`:

| Spec path | Pinned by |
|---|---|
| `fixtures/` | git tree ID (`git rev-parse <commit>:fixtures`) |
| `docs/experiment-v1.md`, `tools/audit/refval.py`, `tools/audit/refrecords.py` | git blob IDs (`git rev-parse <commit>:<path>`) |

It also writes `PIN.toml` (the full commit SHA and those hashes), a `README.md` ("do not edit;
regenerate with vendor.py") and `.gitattributes` (`* -text`, so git never rewrites line endings).
`vendor.py` manages the **whole destination folder**, `README.md` included: it writes the same
generic README for every brick and `--check` compares it byte for byte, like `PIN.toml` and
`.gitattributes`. morphobricks-preprocessing's folder, once the exception, now carries the generic
README too and passes `--check` (preprocessing `main` `2051257` and `integration/v0.10.1`
`bdbaa85`, read on 8 December 2026; Spec issue #65).
Content comes from git objects of the commit (never the working tree) and is written in binary
mode: copies are byte-exact on every platform.

## Re-pinning a brick

1. In a Spec checkout at the commit you want, run
   `python tools/vendor.py --into <brick root> [--commit <full sha>] [--dest tests/spec_fixtures]`
   (default commit: `HEAD`). The tool replaces the previous copy; files it does not manage in
   the destination make it stop.
2. Run the brick's tests. When the Spec changed text or fixtures, the brick's code and tests
   change in the same pull request.
3. Open a **reviewed** pull request in the brick. Never edit the copy by hand.
4. Update the row in [pins.md](pins.md) (commit, date, PR link).

## The hard check (CI fails)

Two layers:

- **Offline pin test.** Copy [`tools/brick_templates/test_spec_pin.py`](../tools/brick_templates/test_spec_pin.py)
  to `tests/test_spec_pin.py`. It hashes the copy like git (blob = sha1 of `blob <len>\0` + bytes,
  `fixtures/` as a git tree) and fails on one changed, added or missing byte. A skipped pin test must be
  treated as a failure by the brick's gate.
- **Against the Spec.** The offline test trusts `PIN.toml`. To also prove `PIN.toml` is what the Spec says at
  that commit, run `vendor.py --check` in CI. It changes nothing, exits 1 and names each difference:
an edited, missing or extra file, a symbolic link, a `PIN.toml`, `README.md` or `.gitattributes`
that is not byte for byte what `vendor.py` writes, and a pinned commit that is not in the Spec
checkout (fetch the full history, as below):

```yaml
- uses: actions/checkout@v4
  with: { repository: CellMigrationLab/MorphoBricks-Spec, path: spec, fetch-depth: 0 }
- run: python spec/tools/vendor.py --into . --check   # add --dest if not tests/spec_fixtures
```

## The weekly warning (never blocks)

Copy [`tools/brick_templates/spec-freshness.yml`](../tools/brick_templates/spec-freshness.yml) to
`.github/workflows/`. Each Monday (and on demand) it compares, for every path named in `PIN.toml`,
the git hash at the pin with the hash at Spec main. If any differ it opens or updates one issue,
**"Spec pin is behind MorphoBricks-Spec main"**, listing the changed paths and commits. Docs-only
Spec changes outside the pinned paths do not trigger it. The step uses `continue-on-error` and
only needs `issues: write`. It does not close the issue; close it after re-pinning (a closed issue
is not reused: the next run that finds the pin behind opens a new one).

**Private Spec.** The Spec is public today (checked 2026-11-09 without credentials), so the
default `GITHUB_TOKEN` can check it out. The workflow token only reads the brick's own repository
for a private Spec. In that case add a read-only token for the Spec as the brick's repository
secret `SPEC_READ_TOKEN`; the workflow uses it when it exists. The same applies to the
`--check` snippet above (`token: ${{ secrets.SPEC_READ_TOKEN }}`). Without it the weekly job's
checkout fails, the compare step is skipped, and the run shows a `spec-freshness` warning
annotation; the job stays green and blocks nothing. `--check` in the brick's regular CI fails then,
by design: it cannot prove the copy.

## Tests of the tooling

`python -I -m pytest tools` (or `python -I -m unittest discover -s tools`) runs
[`tools/test_vendor.py`](../tools/test_vendor.py).
The other test modules under `tools/` run with it. All of them are standard library only except
`tools/test_plane_histograms_v6.py` (ADR 0008, accepted 19 November 2026), which needs `pyarrow`: install
[`tools/requirements.txt`](../tools/requirements.txt) first (`pip install -r tools/requirements.txt`).
Without it that module fails to import; it is never skipped. No brick reads that file.

## The settings module (ADR 0011): runtime code, its own pin
One exception to "a test fixture, never a runtime dependency": the brick-settings module of
[ADR 0011](adr/0011-brick-settings.md) is vendored into the package, as
`src/<pkg>/_brick_settings.py`, so that every brick loads, modifies and saves settings with the
same code. Its pin is separate from the fixtures pin, so neither forces the other to move.

- **Vendor:** `python tools/vendor_settings.py --into <brick root> --package <pkg> [--commit <sha>]`
  writes the module and `src/<pkg>/_brick_settings.PIN` (repository, full commit, git blob ID).
- **Offline check:** copy [`tools/brick_templates/test_brick_settings_pin.py`](../tools/brick_templates/test_brick_settings_pin.py)
  to `tests/` and set `PACKAGE`. It fails on any byte changed (CRLF compared as LF).
- **Against the Spec:** `python spec/tools/vendor_settings.py --into . --package <pkg> --check`.
- **In the brick's `pyproject.toml`:** the layer `"<pkg>._brick_settings" = "io"`. The file
  already fits a line length of 100 and the shared code rules.

## The table module (ADR 0007 A15): runtime code, its own pin

How a program writes a table, as Parquet or as CSV, is one module too (owner, 23 December 2026: it lives in one shared
place). [`tools/brick_tables.py`](../tools/brick_tables.py) is tested once in the Spec
([`tools/test_brick_tables.py`](../tools/test_brick_tables.py)) and vendored into the package as
`src/<pkg>/_brick_tables.py`, beside `_brick_settings.py`, whose atomic writer it uses. It is for the
programs that write the tables of an entry output; the plane histograms keep their own exact format (ADR 0008).

- **Vendor:** `python tools/vendor_tables.py --into <brick root> --package <pkg> [--commit <sha>]`
  writes the module and `src/<pkg>/_brick_tables.PIN` (repository, full commit, git blob ID). It refuses a package
  that does not hold the settings module of the same Spec commit, and names the command to run first.
- **Offline check:** copy [`tools/brick_templates/test_brick_tables_pin.py`](../tools/brick_templates/test_brick_tables_pin.py)
  to `tests/` and set `PACKAGE`. It fails on any byte changed (CRLF compared as LF).
- **Against the Spec:** `python spec/tools/vendor_tables.py --into . --package <pkg> --check`.
- **In the brick's `pyproject.toml`:** the layer `"<pkg>._brick_tables" = "io"`, `_brick_tables.PIN` in the package
  data where the settings PIN is listed, and `pandas>=2.2.2` (the oldest that works with
  NumPy 2) and `pyarrow>=18`. Both are imported only when a table is written.

```python
from ._brick_tables import require_pyarrow, write_table

if table_format == "parquet":
    require_pyarrow()  # before the measurement, not after it
written = write_table(table, folder / f"features.{table_format}", {"label_id": "int64", "area": "float64"})
written.name, written.format, written.sha256, written.rows  # for the run's record
```

- **The format** is the file's extension, `.parquet` or `.csv`. Another one is refused.
- **Declare the types** (`string`, `int64`, `float64`, `float32`, `bool`) of every column that can be empty or whose type
  can change with the data. Text needs no declaration, and a category counts
  as its values. A declared column that the table does not have is refused.
- **Refused in both formats,** with the column named: a float that may be a rounded integer, an integer beyond 64 bits, a value of another kind than
  declared, a float of another width than declared, an undeclared date, period or complex number, and text that is not Unicode.
- **The CSV** has `\n` line ends on every system, pandas' shortest round-trip floats, and an empty cell for a missing value, NaN or an empty text. A
  declaration changes one thing: an integer is written whole (`2`, not `2.0`).
- **`empty_text_as_null=False`** keeps an empty text apart from a missing one in Parquet; a CSV column that holds both
  is then refused.
- **Reading back** is not in the module: one program does it, with a record of its own.

## The ADR 0014 gates: a tool, its own pin

The gates of [ADR 0014](adr/0014-single-route.md) S7 are one tool shared by every brick (S9). Like the settings
module, it is code, not a fixture, with a pin of its own: re-pinning it never forces a fixture or settings re-pin.

- **Vendor:** `python tools/vendor_gates.py --into <brick root> [--commit <sha>]` writes the folder
  `tools/gates/` (from the git objects of the commit, in binary mode) and `tools/gates.PIN` (repository, full
  commit, git tree ID of the folder). A file of the brick's own in `tools/gates/` stops it; files a newer Spec
  dropped are removed.
- **Offline check:** copy [`tools/brick_templates/test_gates_pin.py`](../tools/brick_templates/test_gates_pin.py)
  to `tests/`. It fails on any changed, added or missing byte (`__pycache__` ignored, CRLF compared as LF).
- **Against the Spec:** `python spec/tools/vendor_gates.py --into . --check`.
- **The brick's own files:** `tools/gates_register.toml` (from
  [`tools/brick_templates/gates_register.toml`](../tools/brick_templates/gates_register.toml)) and
  `tools/gates_baseline.json`. Their formats and the commands are in [`tools/gates/README.md`](../tools/gates/README.md).
- **Running it:** `python tools/gates/gates.py` in the brick's check command; in CI on every pull request
  `python tools/gates/gates.py --check-against origin/<base> --test-report <JUnit XML of the test run>` and
  `python tools/gates/notebooks.py`.
- **The folder also holds** the shared helpers for the brick's tests (`equivalence.py`, `fast_variants.py`) and
  `code_rules.py`, which replaces the brick's own `tools/code_rules.py` and its SHA-256 test.

## The changelog tool: one tool, its own pin

Every brick keeps its changelog the same way (owner decision of 21 December 2026: reuse, don't
reimplement). The tool is [`tools/changelog.py`](../tools/changelog.py), tested once in the Spec
([`tools/test_changelog.py`](../tools/test_changelog.py)); a brick holds a byte-exact copy with a
pin of its own, separate from the fixtures, settings and gates pins. What differs between bricks
is configuration, never code.

- **Vendor:** `python tools/vendor_changelog.py --into <brick root> [--commit <sha>]` writes
  `tools/changelog.py` (from the git objects of the commit, in binary mode) and
  `tools/changelog.PIN` (repository, full commit, `source`, git blob ID). It overwrites a
  brick's own earlier `tools/changelog.py`.
- **Offline check:** copy [`tools/brick_templates/test_changelog_pin.py`](../tools/brick_templates/test_changelog_pin.py)
  to `tests/` unchanged. It fails on any byte changed (CRLF compared as LF), and runs
  `changelog.py check` on the brick, so a bad configuration table or a misnamed or empty
  fragment fails the brick's tests. It replaces the brick's own changelog test.
- **Against the Spec:** add `python spec/tools/vendor_changelog.py --into . --check` as a step of
  the brick's existing job that checks out the Spec (`gates-pin` or `spec-pin`).
- **The weekly warning:** [`spec-freshness.yml`](../tools/brick_templates/spec-freshness.yml) also
  compares `tools/changelog.PIN` with Spec main (skipped when the brick has no such file).
- **The brick's own files:** `changelog.d/README.md` (from
  [`tools/brick_templates/changelog.d/README.md`](../tools/brick_templates/changelog.d/README.md)), the
  `[tool.morphobricks.changelog]` table below, and one line in its `AGENTS.md` pointing to
  `changelog.d/README.md`.

### Configuration

In the brick's `pyproject.toml`. Every key is optional; an unknown key is refused.

| Key | Default | Meaning |
|---|---|---|
| `heading` | `"## v{version} ({date})"` | The release heading; `{version}` (required, without a leading `v`) and `{date}` only. |
| `date_format` | `"%Y-%m-%d"` | `strftime` codes; `%-d` and `%-m` mean no leading zero, and month names are English, on every platform. |
| `file` | `"CHANGELOG.md"` | The changelog, relative to the repository root. |
| `dir` | `"changelog.d"` | The fragment folder. |
| `kinds` | `["added", "changed", "fixed", "removed"]` | The fragment kinds, in the order of their `### Kind` subsections. |
| `tag_suffix` | `""` | Text appended to the heading, such as `" (the owner tags it)"`. A heading its version cannot be read back from (`"## v{version}"` with the suffix `"foo"`) is refused. |

Each brick's values, as its `CHANGELOG.md` headings read on 21 December 2026:

| Brick | `heading` | `date_format` |
|---|---|---|
| CellPatcher, morphobricks-normalization, morphobricks-preprocessing | `"## v{version} ({date})"` | default |
| MorphoEmbed, MorphoObjects, MorphoRelate, fiberfeatures | `"## {version} — {date}"` | default |
| MorphoFeature | `"## v{version} — {date}"` | `"%-d %B %Y"` |
| MorphoCoverage | `"## {version} - {date}"` | default |

For example, MorphoFeature:

```toml
[tool.morphobricks.changelog]
heading = "## v{version} — {date}"
date_format = "%-d %B %Y"
```

### Fragment rules

- A pull request never edits the changelog. It adds its own fragment to `changelog.d/`, named
  after its branch or number, with one file per kind of change it makes:
  `changelog.d/<branch-or-PR>.<kind>.md`, holding the Markdown list items (`- ...`) as they
  should read. Concurrent pull requests then never conflict on the changelog.
- Only the release pull request assembles:
  `python tools/changelog.py assemble VERSION YYYY-MM-DD [--intro "..." | --intro-file PATH]`
  writes the heading, the optional intro paragraph and one subsection per kind that has
  fragments (fragments in name order) above the newest released section, below an
  `## Unreleased` section, which is kept, and deletes the fragments. It refuses a version the
  changelog already has or that is older than its newest, and writes nothing when any fragment is
  refused. The changelog is replaced whole; when the deletion of the fragments is interrupted, the
  tool names those the changelog already holds, to delete by hand.
- `python tools/changelog.py check` lists the fragments and refuses a misnamed or empty one, a
  link, and one with a heading of level 1 to 3 or a code fence left open (either would change the
  sections around it); the pin test runs it.
- The configured `heading` starts with `## `, then `{version}`, `v{version}` or `[{version}`: a
  heading the tool could not find again would let a release be written twice.

## The text scan: one tool, its own pin

The sentences of a brick's report live in its text bank, a folder of TOML files. The tool,
[`tools/text_outside_bank.py`](../tools/text_outside_bank.py), lists the sentences still written in
Python. It leaves out docstrings, errors, warnings, the help of a command and examples of code. A
baseline holds how many each module still has, and that number can only fall. The tool is tested once
in the Spec ([`tools/test_text_outside_bank.py`](../tools/test_text_outside_bank.py)).

- **Vendor:** `python tools/vendor_changelog.py --tool text_outside_bank --into <brick root> [--commit <sha>]`
  writes `tools/text_outside_bank.py` and `tools/text_outside_bank.PIN`. The same command with `--check`
  compares the copy with its pin and with the Spec.
- **Configure:** add the table below to `pyproject.toml`. A missing table, a missing required key and an
  unknown key are refused.
- **Record the baseline:** `python tools/text_outside_bank.py --tighten`, once, and again after moving
  sentences to the text bank.
- **Offline check:** copy [`tools/brick_templates/test_text_bank_pin.py`](../tools/brick_templates/test_text_bank_pin.py)
  to `tests/` unchanged. It fails on any byte changed in the tool, on a module with more sentences than
  its baseline, and on a baseline that was not lowered.

```toml
[tool.morphobricks.text-bank]
package = "src/morphocoverage"
texts = "src/morphocoverage/report_text"
```

| Key | Default | Meaning |
|---|---|---|
| `package` | required | The folder whose Python files are read. |
| `texts` | required | The text bank, named in the messages. |
| `baseline` | `"tools/baselines/text_outside.json"` | The number of sentences of each module. |
| `min_words` | `6` | A string with fewer words is not a sentence. |
| `skip` | `[]` | Modules to leave out, as patterns of their path in the package, such as `"checks/*.py"`. |

Without an argument the tool prints the number in each module; with names, the sentences of the modules
whose path holds one of them.

## The benchmark tool: one tool, its own pins

Speed and memory are recorded and compared the same way in every brick (owner decision of
23 December 2026, issue #178). The tool is two files, tested once in the Spec
([`tools/test_benchmark_tool.py`](../tools/test_benchmark_tool.py)): the command
[`tools/benchmark_tool.py`](../tools/benchmark_tool.py), and
[`tools/benchmark_measure.py`](../tools/benchmark_measure.py), which it runs in each measuring
process. A brick holds byte-exact copies with pins of their own. Only the workloads and the budget numbers belong to
the brick. It is not a gate: no brick has to adopt it, and no check times anything.

- **Vendor:** `python tools/vendor_benchmark.py --into <brick root> [--commit <sha>]` writes
  both files, each with a `.PIN` beside it (repository, full commit, `source`, git blob ID).
  `--check` compares the copies with their pins and with the Spec.
- **Offline check:** copy [`tools/brick_templates/test_benchmark_pin.py`](../tools/brick_templates/test_benchmark_pin.py)
  to `tests/` unchanged. It fails on any byte changed and on a declaration the tool refuses. It
  measures nothing.
- **The brick's own files:** a workload file and a table in `pyproject.toml`, both below. Leave the
  two vendored files out of the brick's formatter; they pass the shared code rules.

### Declare the workloads

```toml
[tool.morphobricks.benchmark]
package = "my_brick"
libraries = ["numpy", "pandas"]

[tool.morphobricks.benchmark.budgets]
wall = 1.25
traced = 1.05
rss = 1.10

[tool.morphobricks.benchmark.workloads]
"cells/small" = { make = "cells", version = 1, size = 512 }
```

| Key | Default | Meaning |
|---|---|---|
| `package` | required | The package to import; it must come from the measured checkout, or the workload fails. |
| `source` | `"src"` | The folder of a checkout that holds the package. |
| `module` | `"tools/benchmark_workloads.py"` | The brick's file with the `make` functions. |
| `libraries` | `[]` | Distributions whose versions must be equal in two compared records. |
| `enforce` | `false` | `true` makes `compare` fail. Only for one designated stable machine. |
| `budgets` | none | Largest accepted new / old for `wall` (time), `traced` and `rss`. A metric without a budget is shown, never refused. |
| `workloads` | required | One table per workload: `make`, optional `version`, and the arguments of the function. |

`make` names a function in the workload file. It builds the inputs and returns the call to measure:

```python
def cells(size):
    mask = build_mask(size)
    return lambda: my_brick.measure(mask)
```

The call returns its results as numbers, text, arrays, tables, dataclasses, mappings or sequences;
a workload that returns nothing, or only empty parts, fails. A `Path` stands for the content of the
written file or folder. The tool keeps one digest per named part, such as `cells.area`, so that a
changed column is named. Results that differ from one call to the next, such as a time stamp, make
the workload fail: leave them out. Raise `version` when the inputs change and no key does; records
of different definitions are not compared.

A workload's table is copied into the record as declared, so an absolute path in it is refused. An
error message is cut at the first word with a slash or backslash. User and machine names are replaced.

### Record and compare

```bash
python tools/benchmark_tool.py record --checkout ../main old.json --checkout . new.json
python tools/benchmark_tool.py compare old.json new.json
```

- **`record`** measures one checkout, or two in alternating order, always with the workloads of the
  repository the tool is in. Each of `--rounds` (default 5) starts a fresh process, which makes one
  untimed call, `--repeats` (default 3) timed calls and one traced call. Keep the records outside the
  repository, or ignore them in git. Worker processes that a workload leaves running are stopped after
  each round (not on Windows), and all of them when the tool itself is stopped.
- **`compare`** names changed results first, then workloads that could not be compared, then budgets,
  then every ratio. Paste its text into the pull request.
- **Noise.** One round gives one number: the median of its timed calls. A metric is `higher` or
  `lower` only when all rounds of one record lie above all rounds of the other. Two equal versions
  meet this by chance in 0.8% of comparisons with 5 rounds each, and in 3% with 4. Fewer than 4
  rounds decide nothing. Over many workloads a few chance results are expected: record again before
  you believe a small one.
- **How noisy is this machine?** Give the same checkout twice, with two record files.
- **Environments.** Records are refused when the system, processor, number of CPUs, Python, thread
  settings or a listed library differ. Records do not name the machine, so two machines of the same
  model look alike. `compare` says when the two records were made separately.
- **Enforcement** (`enforce = true` or `--enforce`) returns 1 for a workload that is over budget, has
  changed results, failed, is missing (also when it is declared and in neither record), has fewer
  than 4 rounds, or lacks a metric that has a budget or that the other record holds.
- **Too noisy to tell** has its own code, 3, under enforcement: nothing is wrong, but the noise is
  wider than a budget allows, or a ratio over budget lies within it. Repeat on a quiet machine.
- **Always 2**, enforced or not: an empty record, a record in which every workload failed, different
  environments, records of different versions of this tool, a damaged record, or no workload in common.

### What is not measured

- Memory of a GPU, and of worker processes: both memory metrics are of the one measured process.
- `traced` sees Python objects and NumPy arrays, not what another C library allocates.
- `rss` is the peak of the whole process: imports and inputs count too. It is read on Linux, macOS
  and Windows. On another system it is recorded as not measured.
- The first call, with its compilation and cold caches, is made but not timed.
- The machine's load is recorded only on Linux and macOS.
- The Windows and macOS branches were not run on those systems when this was written.

## The glossary tool: one tool, its own pin

A brick's page of features is written from its code, and a test fails when the two differ. The tool,
[`tools/glossary_tool.py`](../tools/glossary_tool.py), is tested once in the Spec
([`tools/test_glossary_tool.py`](../tools/test_glossary_tool.py)); a brick holds a byte-exact copy with
its own pin. It is documentation only: it sets no way to declare a feature, no list of families or
units, and no names. Those, the science and the wording stay in the brick.

**Which bricks:** a brick that lists its features in code and has no generator of its own. A brick that already
generates its pages keeps its generator. It changes only when this tool gives a page at least as good, which first
needs, where the brick has them:

- parts that belong to no single feature: status counts, conventions, caveats, open questions;
- tables built from several features, such as a crosswalk to CellProfiler names;
- several pages with links between them, instead of one page.

- **Vendor:** `python tools/vendor_glossary.py --into <brick root> [--commit <sha>]` writes
  `tools/glossary_tool.py` and `tools/glossary_tool.PIN`. `--check` compares the copy with its pin and
  with the Spec.
- **Offline check:** copy [`tools/brick_templates/test_glossary_pin.py`](../tools/brick_templates/test_glossary_pin.py)
  to `tests/` unchanged. It fails on any byte changed in the tool and on a page that differs from the
  code, and names the features that differ.
- **The brick's own files:** the function below, the generated page and a table in `pyproject.toml`.

```toml
[tool.morphobricks.glossary]
module = "tools/glossary_features.py"
page = "docs/advanced/feature-glossary.md"
title = "Feature glossary"
intro = "Every feature this brick measures today."
```

| Key | Default | Meaning |
|---|---|---|
| `module` | required | The brick's Python file with the function `features()`. |
| `page` | required | The Markdown page to write. |
| `title` | required | The page's title. |
| `intro` | none | Markdown under the title, without headings. |
| `index_columns` | none | Labels of `extra` texts that the index table shows too. |

`features()` returns a list with one mapping per feature, read from the brick's own declarations:

```python
def features():
    return [
        {
            "key": feature.key,
            "column": feature.column,
            "family": feature.family,
            "definition": feature.definition,
            "formula": feature.formula,
            "unit": unit_text(feature),
            "undefined_when": feature.undefined_when,
        }
        for feature in my_brick.declared_features()
    ]
```

- **Required:** the seven fields above, the formula included: a catalogue without formulas cannot use the tool until its
  features have one. `undefined_when` is one text or a list of texts. A missing or
  empty field and a repeated key are refused; the message names every one of them.
- **Optional:** `cellprofiler`, `status`, and `extra`, a mapping of label to text for anything else.
- **Texts** are one line each and are written as given. The key, `column` and `formula` are shown as code.
  The others are Markdown; a word in angle brackets, such as `<region>`, stays visible.
- **The unit** is finished text from the brick. The tool works out nothing.
- **Which features:** the page holds what the function returns, in that order, grouped by family. A
  feature that is declared but not measured is left out by the brick, or gets a `status` that says so.

Then, where the brick can be imported:

```bash
python tools/glossary_tool.py write
python tools/glossary_tool.py check
```

`check` returns 0 when the page matches, 1 when it differs, and 2 when a feature or the table is refused or the
brick's code fails, for example on an import.
