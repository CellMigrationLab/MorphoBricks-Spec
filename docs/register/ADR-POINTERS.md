# ADR pointers

One line per ADR section whose rule is superseded, trimmed or restated by the register: `ADR NNNN section (line) -> register ID`. The ADR files are the archive of reasons; since 21 Dec 2026 many of these sections also carry a dated amendment note. Read the register row instead of the ADR text for these sections. Lines are those of the ADRs at Spec `9612e51`.

### ADR 0001

- ADR 0001 dec 2 (repeat IDs renamed by migrations) (L100-102) -> EXP-002
- ADR 0001 D8 (RGB refused) (L154) -> EXP-035
- ADR 0001 AQ12, FR2 (legacy experiment_design.csv migration) (L206, L224) -> EXP-037
- ADR 0001 AQ8 (parent_labels deferred) (L202) -> MSK-006
- ADR 0001 D10 (binary mask with more than two values) (L156) -> MSK-002
- ADR 0001 dec 8 (2-D planes only) (L115) -> VOL-006
- ADR 0001 dec 12 (histogram representation by benchmark) (L119) -> NRM-012
- ADR 0001 RC1 (undescribed RGB runs keep working) (L358) -> RES-003
- ADR 0001 dec 4 (heterogeneous layouts refused until Stage 3) (L104-108) -> EXP-006 (stale text; per-unit lists of one image type are processed)
- ADR 0001 L30-33, 0002 L45-48, 0003 L35-38, 0004 L41-44, 0005 L55-58, and the same tables of ADRs 0007 and 0009 -> DOC-030 (removed on 22 Dec 2026, owner decision; five rows the register does not hold in full stay in ADRs 0003 (HV3), 0005 (BM4), 0007 (Q7, R1) and 0009 (modelling choices 1-29))

### ADR 0002

- ADR 0002 AR3 (3-D for fiberfeatures only, later) (L106) -> VOL-025
- ADR 0002 AR5 (each route applies the policy with CellPatcher's labeller) (L108) -> MSK-009
- ADR 0002 AR9 ("the user, or the notebook's default, chooses" a device) (L112, L507-511) -> SET-003 (a default that is only shown is not chosen)
- ADR 0002 AR10 (old-version readers removed) (L113) -> REL-002
- ADR 0002 AR11(7) (read only the current run-manifest version) (L114) -> RUN-026
- ADR 0002, 0007, 0008, 0009 and 0010, "run-manifest versions 5 and later stay readable" and ADR 0007 A14c (a readable version 5 manifest): only the current version is read (owner, 25 December 2026) -> RUN-026, RUN-055
- ADR 0002 contract v1 (a mask ID requested twice is malformed) (L147-149) -> COD-007, MSK-018
- ADR 0002 contract v3 and v4 text, status ({3}, {4}, {5} supported sets) (L22, L66-67, L203-207, L204, L364-365, L397-400, L462-464) -> RES-020 (R1)
- ADR 0002 device identity (L524-529) -> RUN-014 (device is part of a result's identity)

### ADR 0003

- ADR 0003 HV2 (bin index from the header) (L78) -> NRM-013
- ADR 0003 HV4 (version 4 hard cut) (L80) -> NRM-019

### ADR 0004

- ADR 0004 EW5 (context_bounds belongs to CellPatcher) (L76) -> CAL-022 (R9)
- ADR 0004 EW9 heading (device operational, not identity) (L80) -> RUN-014
- ADR 0004 MorphoFeature writes window_histograms.csv (L135, L605) -> RUN-058 (R10)
- ADR 0004 EW11 (window histograms, exact numeric rules) (L123-839) -> NRM-036 (R11; EW11 text still says plane_histograms.csv schema 5 (L603-604, L719, L809): the reference is the v6 Parquet table)
- ADR 0004 EW7-M3 and step-2 record (empty_sample constant output) (L432-434, L748, L856) -> NRM-005, MSK-016 (empty region gives undefined values; empty percentile sample for a fit refuses)

### ADR 0005

- ADR 0005 BM10 and BM9 table (supported resolver set {3}, {4}) (L29-35, L145, L331-350, L454) -> RES-020 (R1)
- ADR 0005 BM15 code identity from the installed RECORD; pixel_size in the retry comparator (L654, L688-740) -> MSK-066 (R12)
- ADR 0005 TM5 (context_bounds recomputed in preprocessing) (L975) -> CAL-022 (R9: this is the one implementation)
- ADR 0005 TM1-TM10 tiled route (L971-980) -> MSK-065 (R20)

### ADR 0007

- ADR 0007 MorphoCoverage has no MorphoBricks dependency; hand-copied ENTRY_* texts; E8 import scan (L566, L577-594, L684, L1196) -> REL-022 (owner D5)
- ADR 0007 RE5 and R2, "the entry never applies" a default of `defaults.toml`; "`defaults.toml` notwithstanding" -> SET-063 (owner, 26 December 2026; A16)
- ADR 0007 E3 / R1 (entry output equals the existing route) (L679, L800-802) -> RUN-042 (baseline against removed routes dropped)
- ADR 0007 message-text tables (RUN_FOLDER_*, ENTRY_*) (L288-305, L359-369) -> COD-028 (R5)
- ADR 0007 RE13 / R4 (one release wave, release order) (L164, L888-896) -> REL-015 (historical, wave shipped)
- ADR 0007 T2 (Parquet needs pyarrow, refused with install line) (L1113-1116) -> OPT-008 (pyarrow arrives through preprocessing)
- ADR 0007 reuse requires the recorded resolver version in the supported set (L522-523) -> RES-020 (R1)
- ADR 0007 entry code identity from the installed RECORD (L458-484, L467-470) -> RUN-031, MSK-066 (R14)

### ADR 0008

- ADR 0008 PQ9 / EW11 table keeps its CSV and sparse counts grammar (L66, L124-132) -> NRM-036 (R11)
- ADR 0008 release gate: two pyarrow versions (L136-151) -> REL-009 (R21: one queued script at releases)

### ADR 0009

- ADR 0009 O10 / P72 / modelling choice 17 (requires_calibration refuses pixels) (L219, L403, L1509, L1667) -> CAL-008, CAL-017 (a section_by brick meets a pixel statement through its pixels section (B1))
- ADR 0009 P-1, P-2, P-3 prerequisites (L233-286) -> MAN-018, CAL-008 (met, historical (R17))
- ADR 0009 P-4 and runtime snapshot verification (L287-316) -> MAN-028 (R13: ships, snapshot by file hash)
- ADR 0009 consumer-discovery hardening (meta_path proofs, dir_fd reads, RECORD grammar, P-4, refconsumer P41-P130) (L287-316, L580-721, L725-808, L825-839, L1407-1410) -> MAN-044 (R4)
- ADR 0009 whole-run guard refuses a mask-only request on an RGB run (l1271-1273), P122, modelling choice 29 (I11) -> MAN-026 (allowed: standing default (JT-Q2, 22 Dec))
- ADR 0009 runtime guard uses "its own" code (L1206-1252) -> MAN-026 (one code via check_consumer (D2))

### ADR 0010

- ADR 0010 VZ37, VC16, L834-842 (exactly {5}) (L255, L746-750, L834-842) -> VOL-023, RES-020 (R1)
- ADR 0010 section 8 (hand-written warning-code registry) -> COD-028 (R5)
- ADR 0010 VC10 (never collapse recorded sizes; no square-pixel text) (L685-689) -> CAL-016 (square-pixel tolerance (D4, B2))
- ADR 0010 I6 (declared pixels select the pixels section) (L905-913) -> CAL-017 (in force; ADR 0009 O10 note pending)

### ADR 0011

- ADR 0011 Two files / common section (entry keys in a section of the brick's choosing) (L92, L174-198) -> SET-024 (ADR 0013 [entry])
- ADR 0011 Migration (old names removed before 1.0) (L172) -> REL-023
- ADR 0011 Migration (percentile copies held equal by tests) (L172) -> SET-060 (the default lives in normalization)
- ADR 0011 Amendment of 21 December 2026, iu-S2 (replay with `--set`) -> SET-064 (removed 27 Dec)

### ADR 0012

- ADR 0012 D3 (one release wave) (l96-97) -> REL-015 (historical)
- ADR 0012 pin merged commit, swap for the tag (l284-300, l348-349) -> REL-013 (C3: pin tags directly)
- ADR 0012 release order (as amended 19 Dec, #141) (l296-300, l346-351) -> REL-015 (tag when the re-pin passes the local gate)
- ADR 0012 FP5 vs ADR 0013 per-request override (l107) -> SET-057 (reading stated in the row)
- ADR 0012 FP4 / catalogue and window_histograms.csv (l9-12, l106) -> RUN-058 (R10)

### ADR 0013

- ADR 0013 request value overrides [common] (l111-112) -> SET-057

### ADR 0014

- ADR 0014 G1, S9, G9 ("in CI") (l111-113, l178, l219-220, l236-238) -> GAT-021 (the local gate is the venue)
- ADR 0014 G2 (Owner-decision trailer for every loosening) (l115-126, l243-245) -> GAT-047 (R2)
- ADR 0014 S9 (merge of a gate-changing Spec PR is the owner's decision) (l234-235) -> GAT-046 (R3)
- ADR 0014 G13 (defined by an accepted ADR) (l284) -> COD-028 (generated code registry)
- ADR 0014 AGENTS.md lists gate commands and missing gates (l191) -> DOC-027 (R7)

### ADR 0016

- ADR 0016 D-B migration policy (l60-66) -> DOC-008 (R18 dropped)
- ADR 0016 S1 (Upcoming release line) (l92) -> DOC-029 (R7)
- ADR 0016 S8 (owner reviews each real-data figure) (l101) -> DOC-028 (R6)
- ADR 0016 Migration (each docs migration owner-reviewed) (l184-190) -> DOC-026 (R6)
- ADR 0016 D-A, D-C, D-D, D-F, D-G (proposed) (l24-42, l70-84, l122-180) -> DOC-005, DOC-006, DOC-007, DOC-010, DOC-011, DOC-019, DOC-020 (accepted 21 Dec, R8)

### Stale status lines in ADR headers

Read these headers as follows (the register rows are the truth):

- ADR 0009 (L7, L75) "not implemented": consumer manifests and route rows shipped 20 Dec (Z6) and consumer discovery was fixed in v0.11.1; the prerequisites P-1 to P-3 are met (MAN-045, CAL-024).
- ADR 0010 (L6-L7) "draft #617, not merged": the validated calibration record and run-manifest version 7 have shipped (RUN-054).
- ADR 0012 (l5-6) "Not implemented": the v0.10.0 wave shipped; its release order is now REL-015.
- ADR 0013 (l5-6) "next minor after v0.10.0": all six bricks moved in the v0.10.0 release (16 Dec amendment, l86).
- ADR 0016 (l3) "Proposed": D-B layout and S1 to S11 were already in force; D-A, D-C, D-D, D-F and D-G were accepted on 21 Dec (R8), so no part is only proposed.
