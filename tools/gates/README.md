# The shared ADR 0014 gates

**Do not edit this folder in a brick.** It is a byte-exact, pinned copy of
[MorphoBricks-Spec](https://github.com/CellMigrationLab/MorphoBricks-Spec) `tools/gates/`, written by the
Spec's `tools/vendor_gates.py` with its pin in `tools/gates.PIN` ([ADR 0014](https://github.com/CellMigrationLab/MorphoBricks-Spec/blob/main/docs/adr/0014-single-route.md)
S9). A defect or a new need is fixed in the Spec, then every brick re-pins.

| File | What |
|---|---|
| `scan.py` | The source scanners: G4 primitives, G5 duplicates, G6 constants, G8 layers, G9 thin wrappers |
| `gates.py` | The runner: reads the brick, checks G3, G7 and G10, applies the baseline rules (G2) and G1 |

Standard library only, Python 3.11 or newer.

## In a brick

What the brick keeps, beside this folder:

- `tools/gates_register.toml`: the register of its canonical math (G3) and the gates' configuration;
  template: the Spec's `tools/brick_templates/gates_register.toml`;
- `tools/gates_baseline.json`: the known exceptions (G2), `{"schema": 1, "entries": {}}` when there are none;
- `[tool.morphobricks.code-rules.layers]` in `pyproject.toml`: each module's layer (G8), as for `code_rules.py`;
- its route-equivalence tests (S6, G10), named in the register;
- `tests/test_gates_pin.py`: the offline pin test (the Spec's `tools/brick_templates/test_gates_pin.py`).

Commands, from the brick's root:

```bash
python tools/gates/gates.py
```

```bash
python tools/gates/gates.py --check-against origin/main --test-report report.xml
```

- with no option: every gate against the baseline. Exit 1 on any problem, including a gate that cannot run (G1);
- `--check-against REF`: G2, every baseline (this one and `other_baselines`) compared with `REF`'s; a new or
  grown entry fails. A `REF` that is not available fails;
- `--test-report XML`: G1, every test the gates rely on (route rows, refusals, fast-variant tests) passed in a
  JUnit report (`pytest --junitxml=report.xml`); skipped, failed or absent fails;
- `--lower-baseline`: lower entries to the code and drop fixed ones; it never adds or raises an entry;
- `--write-baseline --reason TEXT`: the explicit regeneration of G2 (a brick's first baseline, its audit, or a
  raise the owner decided). Known entries keep their reason; `--check-against` still refuses the new ones, so
  the owner's decision is quoted in the commit;
- `--list`: print every finding, baselined or not.

Wiring (G1): `tools/check.py` runs `python tools/gates/gates.py`; CI on every pull request runs it with
`--check-against origin/${{ github.base_ref }}` (fetch the base first) and `--test-report` on the test run's
report, and checks the copy with `python spec/tools/vendor_gates.py --into . --check`. A failing gate blocks the
merge.

## The baseline

```json
{"schema": 1, "entries": {
  "G6 src/pkg/reader.py::check literal ALPHA": {
    "gate": "G6", "file": "src/pkg/reader.py", "function": "check", "what": "literal ALPHA",
    "size": 1, "reason": "audit of 5 December 2026: existing code; to shrink"}}}
```

A key holds no line number, so it stays stable while unrelated code moves. `size` is a count, a number of
statements, tokens or lines. An entry fails when the code exceeds it, and also when the code is below it (lower
it with `--lower-baseline`), so the baseline always equals the code.

## The register

| Table | Read by | Fields |
|---|---|---|
| `[brick]` | all | `package` (required); `source`, `notebooks`, `tests`, `baseline`, `other_baselines` |
| `[limits]` | G5, G9 | only stricter than ADR 0014: `min_body_statements` (6), `similarity` (0.85), `min_clone_tokens` (50), `max_cell_lines` (15), `max_command_statements` (25); a weaker value fails |
| `[[math]]` | G3, G7 | `name`, `home`, `what`, `edge_rules`, `fast_variants = [{name, home}]` |
| `[[constants]]` | G3, G6 | `name`, `home`, `value`; `scan_value = false` with `why` stops the literal scan of a common value (a second assignment is still refused) |
| `[primitives]` | G4 | `extra` (the brick's primitives); `[primitives.homes]` module = primitives it may call, `"*"` for all |
| `[wrappers]` | G8, G9 | `modules`, `layers` (code-rules layers that are wrappers), `commands` (fnmatch over `module.function`), `forbidden_imports`, `display_imports`, `display_calls` |
| `[route_callables]` | G10 | route name = the function a test calls to run it |
| `[[routes]]` | G10 | `name`, `ships` (`script:<name>`, `entry-point:<group>:<name>`, `notebook:<path>`), `tests` |
| `[[refusals]]` | G10 | `code`, `rule`, `applies_to` (route names), `tests` |

## What each gate checks

- **G3:** each math entry and fast variant whose home is in the package is defined there; each constant is
  assigned there with its value; every module and wrapper the register names exists. Never baselined.
- **G4:** calls of `scipy.stats`, `ttest_*`, `false_discovery_control`, `var`/`std` with `ddof`, the median of
  absolute deviations, the log of a ratio of means, permutation and resampling draws of a random generator, and
  `argsort` of random keys, plus the brick's `extra`, outside the homes named for them. Imports are followed
  through aliases (`from scipy import stats as st`).
- **G5:** function bodies of 6 statements or more whose node sequence (names and literals removed) is equal or
  at least 0.85 similar; text clones of 50 tokens or more between two functions or notebook cells.
- **G6:** a registered constant's name assigned outside its home; its value as a function default, a comparison
  operand or a keyword argument in a module that does not import it. Plot and widget geometry keywords
  (`alpha`, `figsize`, `width`...) are not scanned.
- **G7:** each fast variant has a test that names it and its canonical function and covers constant, missing
  (NaN) and tied values.
- **G8:** core (`pure`, `io`) importing orchestration (`orchestration`, `ui`), the package root or a wrapper;
  orchestration importing a wrapper; a wrapper importing a core module or a private name. What a layer does
  inside itself (a pure module doing I/O) is `code_rules.py`'s.
- **G9:** notebook cells with `def`, `class`, `lambda`, loops, comprehensions, `raise`, imports outside the
  package, the standard library and the display helpers, numerical calls, or more than 15 code lines; CLI
  commands of more than 25 statements or with definitions or loops, and their modules' forbidden imports.
- **G10:** each shipped route has its register row and a test; each declared refusal is reached by a test on
  every route that applies it; a test the register names exists. With `--test-report`, each passed.

What the gates do not catch is in ADR 0014 S7: two formulas that compute one quantity with different
primitives. Review still checks new math against the register.
