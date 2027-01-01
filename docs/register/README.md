# Decision register

The register is the **single place for the rules in force** in MorphoBricks. The ADRs in `docs/adr/` are the frozen archive of the reasons: their decisions are not rewritten when a rule changes (dated amendment notes and pointers only), and agents read the register, not the ADRs; an ADR is opened only for the reasoning behind a row.

Built on 21 Dec 2026 from the 17 ADRs at Spec `9612e51` and every owner answer of 18-21 Dec (including the clean-up answers R1-R21 of 21 Dec afternoon). It is contract text; under owner answer P1 (21 Dec) Claude may merge it after an independent review says MERGE and the Spec tests pass.

## Files

- One file per category (table below). Each has a **Current** table (status `current`, `open`, `experimental`, `done`) and a **Superseded** table at the bottom.
- [`ADR-POINTERS.md`](ADR-POINTERS.md): for every ADR section whose rule is superseded or trimmed, one line to the register ID.
- [`OPEN-QUESTIONS.md`](OPEN-QUESTIONS.md): what the owner's answers do not settle, with a recommended default.

## Columns

`ID | Was | Rule | Status | Source | Superseded by | Enforced by | Notes`

- **ID**: category prefix + number, stable from this version on (`CAL-004`). Numbers are not reused.
- **Was**: the draft IDs from the four group tables (A1 = ADR 0001-0006, A2 = ADR 0007-0011, A3 = ADR 0012-0017, OW = owner answers). Several IDs on one row mean the rows state the same rule and were merged into one; a blank `Was` means a new row created by an owner answer.
- **Rule**: the rule in one or two lines. Where a row names an exact message text, the generated code registry (COD-028) is authoritative.
- **Source**: ADR number, section and line (at `9612e51`), or the owner answer and date (`owner 21 Dec, R<n>`; `H:<line>` is the owner-answer handoff file). Merged rows list every source. The handoff files are in MorphoFeature (private); lines are read at these commits, which are on its branch `claude/restart-doc`, not on `main`:
  - `H:<line>`: `docs/restart/HANDOFF-2026-12-18-CLOUD-QUESTIONS.md` at `1e95af26`;
  - `H07:<line>`: `docs/restart/HANDOFF-2026-12-07.md` at `00ee4b63`;
  - `DR` and `DA`: `docs/restart/DECISIONS-REVIEW-2026-12-21.md` and `docs/restart/DUPLICATION-AUDIT-2026-12-21.md` at `1e95af26`.
- **Superseded by**: the register ID of the winning row (superseded rows only).
- **Enforced by**: a code symbol or test. Required for rules that change a computed value, a refusal or a cross-brick format; others say `review`. Blank means the row has not been checked for this yet (no gate until that pass is done).
- **Notes**: scope, what is not implemented, what the row replaced.

## Status

- `current`: in force. "Not implemented" in Notes means accepted but not built yet; the rule still stands.
- `experimental`: shipped but marked experimental by the owner (fiberfeatures bend/splay, optimizer); not a release blocker.
- `open`: an item the owner has not decided, or a gate whose state is unverified. It binds nothing until answered.
- `done`: a one-off instruction or authorisation that has been carried out (one pull request, one release). It binds nothing any more; skip it.
- `superseded`: replaced by the row named in `Superseded by`; kept only for traceability. Trimmed material (R4 consumer-discovery hardening, R11 EW11 details) is one `superseded` row each, noted "archived as not adopted".

Reading rules: the owner's newer answer wins over ADR text; where a row says "in CI" read "in the local gate" (the venue since 20 Dec, GAT rows).

## How a rule changes

1. An owner answer (in chat or the handoff file) decides the change.
2. The register row is updated or added: `Source` cites the answer (`owner <date>, <id>`), the replaced row becomes `superseded` with `Superseded by`.
3. The ADR gets a pointer line in `ADR-POINTERS.md` (and, later, a one-line pointer in the ADR itself). Nothing in the ADR is rewritten.
4. Spec PRs that change gate behaviour, ADRs and contracts (this register included) are owner-merged; Claude merges mechanical pin refreshes (GAT-process rows).

## Counts

| Category | Prefix | Current | Open | Experimental | Done | Superseded | Rows |
|---|---|---|---|---|---|---|---|
| [Consumer manifest](consumer-manifest.md) | MAN | 40 | 3 | 0 | 1 | 3 | 47 |
| [Calibration and pixels](calibration-pixels.md) | CAL | 20 | 2 | 0 | 0 | 6 | 28 |
| [Volumes and Z](volumes-z.md) | VOL | 32 | 1 | 0 | 0 | 2 | 35 |
| [Settings and --set](settings-set.md) | SET | 61 | 0 | 0 | 0 | 3 | 64 |
| [Masks and inspection](masks-inspection.md) | MSK | 65 | 3 | 0 | 0 | 8 | 76 |
| [Run folder and manifest](run-folder-manifest.md) | RUN | 67 | 1 | 0 | 0 | 3 | 71 |
| [Histograms and normalization](histograms-normalization.md) | NRM | 36 | 0 | 0 | 0 | 4 | 40 |
| [Release and pins](release-pins.md) | REL | 20 | 0 | 0 | 3 | 14 | 37 |
| [Gates and process](gates-process.md) | GAT | 46 | 1 | 0 | 1 | 1 | 49 |
| [Codes and messages](codes-messages.md) | COD | 33 | 0 | 3 | 0 | 4 | 40 |
| [Optimizer and coverage](optimizer-coverage.md) | OPT | 29 | 0 | 3 | 0 | 2 | 34 |
| [Docs](docs.md) | DOC | 30 | 0 | 0 | 0 | 6 | 36 |
| [Experiment description and IDs](experiment-ids.md) | EXP | 49 | 0 | 0 | 0 | 3 | 52 |
| [Resolver contract](resolver-contract.md) | RES | 20 | 0 | 0 | 0 | 4 | 24 |
| **Total** | | **548** | **11** | **6** | **5** | **63** | **633** |


## Owner answers of 21 Dec applied (where to find them)

- R1 resolver version range: RES-020. R2 G2 trailers: GAT-047. R3 gate-PR merges: GAT-046.
- R4 consumer discovery trimmed: MAN-044, MAN-047. R5 message texts in the code registry: COD-028.
- R6 batched figure review and mechanical docs PRs: DOC-028, DOC-026. R7 doc rules dropped: DOC-027, DOC-029.
- R8 ADR 0016 parts accepted: DOC-005, DOC-006, DOC-007, DOC-010, DOC-011, DOC-019, DOC-020.
- R9 context_bounds in preprocessing: CAL-022. R10 window_histograms.csv by CellPatcher: RUN-058. R11 EW11 trimmed: NRM-036, NRM-040. R12 BM15 identity: MSK-066.
- R13 MorphoFeature manifest ships, snapshot by file hash: MAN-028. R14 one code-identity rule: MSK-066, RUN-031, RUN-036. R15 tag check: DOC-029, REL-012. R16 inactive gates count as run: DOC-018. R17 P-1 to P-3 met, historical: MAN-045, CAL-024. R18 D-B migration policy dropped: DOC-033, DOC-034. R19 reason codes in the registry: COD-028. R20 tiled route trimmed: MSK-065, MSK-074. R21 pyarrow check as one queued script: REL-009.
- P1 (21 Dec) Claude merges Spec drafts #144-#148 after independent review MERGE + Spec tests: GAT-046. P2 WAVE1 tags after full validation, P3 re-pins and their local-gate merges: REL-014, REL-013, GAT-042. P4 Claude may push the OpticalFlow3D re-pin branch and open the PR: GAT-041.
- 22 Dec, ST-Q1 to ST-Q7 (review of these tables): GAT-042; REL-013; RUN-048, RUN-054; SET-060; CAL-008, CAL-022, RES-020, SET-055, VOL-004, VOL-031; DOC-030 and the status `done`; DOC-029, REL-012. Replay takes no default (Spec #153): SET-059, superseded on 27 Dec by SET-064 (no replay).
- Applied without asking: see the rows citing "applied without asking" in Source.

## Open rows and open questions

[`OPEN-QUESTIONS.md`](OPEN-QUESTIONS.md) lists the questions waiting for the owner, each with a default. Those of 21 Dec (R13-R19) are answered and applied. The rows with status `open` (11 of them) are undecided or unbuilt items (for example a later PP2 question, the time-lapse mask layout); they bind nothing. The questions file also lists a few cost candidates for a later batch.

The table under [Counts](#counts) is the current number of rows. When the register was first built (21 Dec), 677 draft rows (256 + 197 + 118 + 106) became 625 register rows; the difference is rows merged into another row (same rule stated twice, or an owner answer restating an ADR rule). Every input ID appears in exactly one `Was` cell.
