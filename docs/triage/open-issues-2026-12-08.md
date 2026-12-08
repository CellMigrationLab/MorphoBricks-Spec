# Open Spec issues: triage before the coordinated release (8 December 2026)

Phase 2 of the release brief: every open issue of this repository classified as a **blocker** for the
coordinated release, a **small correction** that can land before it, or **deferred**. This is read-only:
no issue was closed, labelled or commented on, and nothing here changes a rule.

- **Base:** `main` at [`3e0c276`](https://github.com/CellMigrationLab/MorphoBricks-Spec/commit/3e0c2766a2d294d3eb6131e3052eaf1f25724dff).
  It includes [#107](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/107), merged as `3e8ee98` (ADR 0016, the D1/D2 documentation gates),
  and [#110](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/110), merged as `3e0c276` (the G14/G10/G1 repairs of #109).
- **Scope:** 28 open issues. Left out: #108 (future architecture, deferred by the owner), and #111 and #112
  (low residuals of #107 and #110, already filed).
- **Method:** each issue's body and comments were read, including any "Scope reduced" or "Scope revised"
  comments and "Parked" notes. Each claim was then checked against the files on `main` and against `git log`.
  Issue numbers are in this repository unless another repository is named.
- **Effort:** XS means under an hour; S, under a day; M, a few days; L, a week or more, or many repositories.

## Summary

| Class | Issues |
|---|---|
| **Blocker** | #109 (remaining items), #103 (narrow part) |
| **Small correction** | #61 (Spec part), #65 (residual); both fixed in [#115](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/115) (open) |
| **Already fixed, can be closed** (no code change) | #1, #11, #14, #42, #56 |
| **Deferred** | #2, #36, #39, #64, #66, #67, #68, #69, #70, #71, #72, #74, #76, #77, #78, #79, #80, #86, #87 |

- **Fixed in part by #110:** #109, where the G14, G10 and G1 code is fixed (`f589b2a`, `7255342`, `550fbec`,
  merged in `3e0c276`). Also #65, where the Spec-side scope is fixed (`579ef91`, merged in `3e0c276`).
- **Fixed by #107:** none of these issues. ADR 0016 D-G covers the same ground as #67, #78 and #87, but
  the owner deferred D-G until after the release.
- **Fixed before #107 and #110:** #1, #11, #14, #42 and #56 were fixed by earlier PRs and are still open.
  See the table below.
- **Duplicate:** #39 is the same finding as #72 F1, "the Spec has no CI". #68 says it subsumes #64, and
  #62, which is already closed. #76's ADR 0004/ADR 0007 contradiction is the same as #66's owner decision 2,
  and that decision is already resolved (see #76).
- **Would need an approved rule changed:** #36, #61 (full proposal), #64 (full proposal), #67, #68, #69, #70,
  #71, #76, #77 and #86. Details are in the [last section](#issues-that-would-need-an-approved-rule-changed).
  None of the issues classified as blocker or small correction needs one.
- **Update of 8 December 2026:** [#115](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/115) (open)
  fixes the #65 residual, the Spec part of #61 and the narrow part of #103 (gate interpreter 3.11). Owner decision: the #61 change is **not re-vendored
  during the coordinated release**, so the bricks keep settings blob `e191968` (see #61 and #109 below).

## Blockers

| # | Title (short) | Reason | Files | Effort |
|---|---|---|---|---|
| [109](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/109) | Repair G10/G14 and verify gates before the release | **#110 fixed the gate code** (`3e0c276`). The release-evidence, pin and status items in the same issue are still open: (1) Fresh G1 reports per brick on the exact release candidates. MorphoRelate (JUMP Target2 test skipped without its dataset) and MorphoEmbed (notebook test skipped without `MORPHOEMBED_WEIGHTS_DIR`; owner decision: local run with the weights, MorphoEmbed PR 88) still fail as before. (2) Two real gaps found by the new G10: the preprocessing `notebook` row (`ffb880b`) and the fiberfeatures `provider` row (`38dc947`). (3) The gate pins are split: `cfc6990` in preprocessing and normalization, `3ea85e5` elsewhere, none in MorphoObjects PR 93 (`docs/pins.md` § The gates). All bricks need re-pinning to one revision at or after `3e0c276`. That re-pin covers the gates only: once #115 merges, the settings module stays at blob `e191968` and `vendor_settings.py` is not run (owner decision, #61). (4) Status statements and the fixture-pin table in `docs/pins.md` (rows read 29 Nov and 12–13 Nov) are still to be refreshed against the release tags. | `docs/pins.md`; ADR status lines; each brick's `tools/gates.PIN` and register; brick release PRs | M (most of it is cross-brick coordination; Spec-side text: S) |
| [103](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/103) | G5 clone sizes depend on the Python version | Not fixed on `main`. Nothing on `main` names the Python version that gate checks run under: `tools/gates/README.md` and the gate scripts say "Python 3.11 or newer". #109 requires gate checks "under the agreed Python version rather than expand the clone baseline". **Blocker only in its narrow part:** record the agreed interpreter (3.11, as CI and CellPatcher#159's baseline use) where the release evidence is defined. A run on a different minor version could then be refused or flagged; that is optional. The full fix, version-independent G5 sizes with a fixed-size f-string test, means regenerating every brick's G2 baseline at a re-pin. That fits after the release.  **Narrow part fixed in [#115](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/115) (open, `d3981be`):** 3.11 is recorded as the gate interpreter. normalization's gates job runs 3.12 (same verdict at `29b26b8`) and should move to 3.11 at its next re-pin. | `tools/gates/README.md`, `docs/pins.md` (narrow, #115); `tools/gates/scan.py`, `tools/test_gates.py` (full fix) | narrow: done; M (full fix, plus nine re-baselines) |

## Small corrections (can land before the release)

| # | Title (short) | Reason | Files | Effort |
|---|---|---|---|---|
| [61](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/61) | Shared I/O primitives | **Spec part fixed in [#115](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/115) (open, `b8d46f4`).** The owner reduced the scope to a bug fix (comments of 30 Nov, item A8). On `main`, `save_settings` uses `tempfile.mkstemp` and then `os.replace` (`tools/brick_settings.py:309-312`), so every saved settings file ends up 0600. #115 adds preprocessing's rule: an existing file keeps its mode, a new file gets `0666 & ~umask`. **The re-vendor is deferred.** Vendored into preprocessing (`integration/v0.10.1`), the new helpers duplicate its `_io.py`, and its pinned gates report 4 new G5 problems; normalization `29b26b8` and MorphoCoverage `dd1b082` are unchanged, and the six private bricks were not checked. Growing the baseline is ruled out, so the owner decided (8 December 2026) that every brick keeps blob `e191968` through the release; #115 records this in `docs/pins.md`. After the release: remove preprocessing's duplicate, then re-vendor into the nine bricks. The shared module, its ADR and the one-route §2.4 change stay parked. The normalization `csv_io.py` half belongs to that brick. | `tools/brick_settings.py`, `tools/test_brick_settings.py`, `docs/pins.md` (#115); after the release, preprocessing `_io.py` and `vendor_settings.py` into nine bricks | done (Spec); S–M after the release |
| [65](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/65) | Vendoring drift | **Its reduced scope was fixed by #110** (`579ef91`, merged in `3e0c276`): the `pins.md` settings rows and the ADR 0011 status line now say "all nine bricks vendor the module on `main`, every copy the same blob". That covers the MorphoEmbed re-vendor too. **The remaining stale item is fixed in [#115](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/115) (open, `52b8110`).** `docs/pins.md` and `docs/vendoring.md` no longer say that preprocessing must not run `vendor.py --check`. Its `tests/spec_fixtures` carries the generic README and passes `vendor.py --check` on `main` (`2051257`) and `integration/v0.10.1` (`bdbaa85`). The issue can be closed once #115 merges. | `docs/pins.md`, `docs/vendoring.md` (#115) | done |

## Already fixed, can be closed

These issues were fixed by PRs merged before #107 and #110, but are still open. No code change is needed;
the owner can close them.

| # | Title (short) | Fixed by | Evidence on `main` | Effort |
|---|---|---|---|---|
| [1](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/1) | RFC: experiment schema v1 | [#3](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/3) (`8e8ac25`) and later | ADR 0001 is Accepted and implemented by preprocessing. `docs/experiment-v1.md` holds the result: TOML, no mask `axes`/`shared`, stable repeat IDs, and every other point the addendum left open. The later stages are tracked in `docs/roadmap.md`. | close only |
| [11](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/11) | Reserved names and `used_ids.channels` | [#12](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/12) (`48514c0`, merged `b197ac1`) | Owner decision UR1 in `docs/experiment-v1.md` §4.9 and the `E_ID_RESERVED` row. Fixtures `i135_used_id_channel_reserved`, `v37_used_ids_reserved_near_misses`. | close only |
| [14](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/14) | refval does not validate records | [#16](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/16) (`9facb54`, merged `1bed024`), then RF1–RF6 (`bd9524c`) | `tools/audit/refrecords.py`; 37 goldens in `fixtures/records/` (`ri01`–`ri31`, `rv01`–`rv06`), checked by `refval.py fixtures`. They cover every case the issue lists. | close only |
| [42](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/42) | One binary-mask policy | [#43](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/43) (ADR 0005, merged `bf68d30`) and the per-brick PRs | ADR 0005 names #42 as its tracking issue. Status: "implemented for resolver v3, confirmed by audit, 1 December 2026; every BM1-BM15 decision has code and a named test". The AR12 part ships with resolver contract 5 (ADR 0010), so it is tracked there. | close only |
| [56](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/56) | ADR 0010: experiment-v1 volumes | [#57](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/57) (merged `5aad8d3`) | `docs/adr/0010-experiment-v1-volumes.md`, Accepted by the owner on 3 December 2026. The issue asked for the ADR; implementing it (preprocessing#438) is tracked in the brick. | close only |

## Deferred

| # | Title (short) | Reason | Files | Effort |
|---|---|---|---|---|
| [2](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/2) | Whole-slide tiling umbrella | Design umbrella. `docs/design/one-route.md` is "proposed, not normative", and the umbrella spans five bricks and the QuPath bridge. Nothing in it is needed for the release. | `docs/design/one-route.md`, future ADRs | L |
| [36](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/36) | Declared `stain` for RGB units | Proposal with open points (enumeration, scope, modality on unit or channel, `stain_vectors`/`white`). Its header-override part is **already done** as RH1 (`rgb_header_override`, [#37](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/37), merged `b635b7d`; fixtures v40, i140, i141). The rest adds schema keys. **Needs an approved rule changed** (see below). | `docs/experiment-v1.md` §4.4b, ADR 0001, fixtures, `refval.py` | M |
| [39](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/39) | No CI in this repository | Still true: there is no `.github/`. **Duplicate of #72 F1**, which the owner parked ("later"). #109 rules out new gate families before the release. Tests keep running locally and in the bricks' `spec-pin` jobs. | `.github/workflows/` (new) | S |
| [64](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/64) | Column-name rules copied in each provider | The reduced scope touches no Spec file. It is brick-side: import `CHANNEL_ID_PATTERN` from `morphobricks_normalization.channels` with `fullmatch` in preprocessing, MorphoEmbed and fiberfeatures. That change is stricter and goes together with morphobricks-normalization#122, which the owner held for the next release wave (it renames fixture channel IDs in 21 preprocessing and 4 CellPatcher tests). #68 subsumes the full proposal. | none in the Spec (brick `src/` and tests) | S per brick, plus the fixture renames |
| [66](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/66) | Tracking: redundancy audit | A tracking issue, not a unit of work. It still lists four open owner decisions (preprocessing#592, MorphoEmbed#84, MorphoCoverage#660, fiberfeatures#245). Decisions 1–13 of 1 December are already recorded in the ADRs ([#83](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/83), merged `a86653b`). | none | n/a |
| [67](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/67) | Ecosystem lockfile and bootstrap cell | Parked ("later") on 30 Nov. Its notebook part covers the same ground as ADR 0016 D-G, which the owner deferred until after the release. **Needs an approved rule changed** (see below). | `pins/` (new), `tools/` (new) | L |
| [68](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/68) | ADR: feature declarations v1 | Parked ("later"). A new contract across four providers. **Needs an approved rule changed** (see below). | new ADR, schema, fixtures | L |
| [69](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/69) | ADR: refusal-code registry | Parked ("later"). `tools/gates/refusal_codes.toml` now exists for the gates, but there is still no general registry, no single record shape and no ecosystem-wide propagation rule. **Needs an approved rule changed** (see below). | new ADR, `tools/` | L |
| [70](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/70) | identity-v1 and units-v1 | Parked ("later"). Needs an owner decision on case-folded versus exact reserved names (#66 decision 4). **Needs an approved rule changed** (see below). | new `docs/identity-v1.md`, `docs/units-v1.md`, `docs/experiment-v1.md` §3.2, ADR 0011 | L |
| [71](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/71) | ADR 0011 amendment: defaults as only source | Parked ("later"). Part of the finding is out of date: all nine bricks now vendor the settings module (`docs/pins.md`). The amendment itself is new policy. **Needs an approved rule changed** (see below). | ADR 0011, `tools/brick_settings.py` | M |
| [72](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/72) | Spec CI and reusable workflows | Parked ("later"). Adds new shared workflows and tooling; #109 rules this out before the release. #39 is a duplicate of F1. | `.github/workflows/`, `tools/` | L |
| [74](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/74) | One docs layout for all bricks | The reduced scope touches no Spec file: six broken links and stale lines in brick AGENTS, ROADMAP and plan files. The broader proposal is in part covered by ADR 0016 (#107), whose S5 link rule applies only to the README and the entry guide. No release impact. | brick docs only | S (brick-side) |
| [76](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/76) | provenance-v1 and device identity | Parked ("later"). **The contradiction in the title is already resolved:** owner decision 3 of 1 December (device is identity, thread count is not) is recorded in ADR 0004 EW9 and ADR 0007 RE7/E6 ([#83](https://github.com/CellMigrationLab/MorphoBricks-Spec/pull/83), merged `a86653b`). The provenance-v1 block is new. **Needs an approved rule changed** (see below). | new ADR, ADR 0007 | L |
| [77](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/77) | ADR: execution contract | Parked ("later"). The one real bug it cites is in fiberfeatures (fiberfeatures#251). **Needs an approved rule changed** (see below). | new ADR, `docs/design/one-route.md` §7.5 | L |
| [78](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/78) | Notebook conventions page | Parked ("later"). Covers the same ground as ADR 0016 D-G (shared notebook cells), which the owner deferred until after the release. | new docs page | M |
| [79](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/79) | Ecosystem dependency constraints | Parked ("later"). Today's installs resolve. The release dependency conflict is tracked in MorphoObjects PR 93 (#109, "related release dependencies"), not here. | brick `pyproject.toml` files | M |
| [80](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/80) | Declared public APIs and import rules | Parked ("later"). Source layering holds; nothing in it blocks the release. | new docs page, brick API-surface tests | M |
| [86](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/86) | Entry output tables in Parquet | Owner decision of 2 Dec: "CSV in v0.10.0, Parquet in the next minor". ADR 0013 lists it as a follow-up. **Needs an approved rule changed** (see below). | ADR 0007, ADR 0013 | M |
| [87](https://github.com/CellMigrationLab/MorphoBricks-Spec/issues/87) | Notebook entry cards for every brick | Owner decision of 2 Dec: "v0.10.0 ships without the cards"; listed as an ADR 0013 follow-up. Covers the same ground as ADR 0016 D-G (deferred). The work is in the bricks. | brick notebooks | S per brick |

## Issues that would need an approved rule changed

None of these is a blocker or a small correction, and none should start before the release.

| # | Rule it would change |
|---|---|
| 36 | `docs/experiment-v1.md` §4.4b ("the spec gives RGB no scientific meaning") and ADR 0001: new `stain` / `modality` / `polarizer` keys, new error codes, the `repeats` digest. |
| 61 (full proposal) | `docs/design/one-route.md` §2 principle 4, and ADR 0011's "the one exception" for a vendored runtime module. The reduced bug fix changes no rule. |
| 64 (full proposal) | A new Spec naming contract; the reserved-name rules of `docs/experiment-v1.md` §3.2. The reduced brick-side scope changes no rule. |
| 67 | one-route §2.4 (a further vendored runtime module), plus a new ecosystem lock. |
| 68 | A new feature-declaration contract, a closed family list and units in the hash. Touches ADR 0011 and one-route §2.4. |
| 69 | ADRs 0002, 0005, 0007 and 0012 ("wrap, never reword" generalised); ADR 0012 `FitError` field names. |
| 70 | `docs/experiment-v1.md` §3.2 (reserved-name case rule), ADR 0011 (settings units are free text), and a new identity contract. |
| 71 | ADR 0011 (defaults source, settings units, shared names). |
| 76 | ADR 0007 run record (`morphobricks_entry.json`), one-route §2.4. |
| 77 | ADR 0004 EW9 and `docs/design/one-route.md` §7.5 (execution lane, thread caps, memory units). |
| 86 | ADR 0007 / ADR 0013 entry output format (CSV today, by owner decision of 2 Dec). |
