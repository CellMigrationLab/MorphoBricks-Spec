# Open questions

Contradictions or ambiguities in the current set that the owner's answers (R1-R12 and the applied-without-asking items) do not settle. Each line: rule IDs, the clash, a recommended default. Nothing here was guessed into the register; the rows involved carry the conservative reading.

1. MAN-047, MAN-029, MAN-031, MAN-022: R4 archived P-4, but MorphoFeature's consumer manifest still 'waits for P-4' and its derived `rgb_support` snapshot was verified by the dropped metadata reader. Recommended default: Ship the MorphoFeature manifest when its brick work is done; P-4 no longer blocks; verify the snapshot by plain file hash.
2. MSK-079, RUN-031, RUN-032, RUN-037, RUN-039, MSK-075: R12 simplified BM15 identity (version + commit, no RECORD re-hash, clean editable reusable) but the entry run record (ADR 0007) still re-hashes the installed RECORD on every run and treats editable installs as uncertain: two code-identity rules. Recommended default: Keep as is; propose aligning the entry identity to the R12 rule as a separate owner question.
3. DOC-031, REL-012, DOC-020: R7 dropped the Upcoming-release line, but S11 audits 'the commit to be tagged with tags fetched' and the D1/D2 checker still requires the tag, so a README naming a not-yet-created tag fails. Recommended default: The checker accepts `vX.Y.Z` equal to the package version without requiring the tag to exist at the release commit; S11 then runs on the tagged commit.
4. GAT-021, DOC-020: 'A gate that cannot run fails' (G1) vs D1/D2 vendored inactive and exit 0 until `adopted = true` (S10); a clash once they join `gates.py` (Spec #110). Recommended default: Inactive-until-adopted counts as run (exit 0 with a notice); removing `adopted` is a loosening whose PR says so.
5. MAN-021, CAL-009: Prerequisite gates P-1/P-3 are written as pending in ADR 0009, but the calibration record, run manifest v6 and Z6 consumer manifests shipped; both rows are `open` until checked. Recommended default: Treat as met and mark them historical once the shipped code is checked against P-1 to P-3.
6. DOC-009, DOC-011: ADR 0016 D-B migration policy (details move to docs/advanced with a migration report; do not rewrite all docs now) was never in the R8 list; D-B layout itself is in force. Recommended default: Keep both as current, as part of D-B.
7. COD-028, COD-027: The generated code registry says nothing about the lower-case reason codes (`few_repeats_per_arm`, `no_variance`, `provider_option_missing`, `missing_repeat_group`...), which have no code constants in the same family. Recommended default: Include them in the generated registry.

## Cost candidates for a later owner batch (not contradictions)

Rules that cost work without protecting a computed result and that the 21 Dec answers did not touch. The register keeps them current.

- REL-009: Every release of four bricks runs under two pyarrow versions; with no CI it is a manual queue job per release. Default: Run it as one queued script at releases only (as for the reference-reproduction gate).
- MSK-037, MSK-038, MSK-046: Tiled mask route (TM1-TM10, about 10 rows) is accepted but unimplemented and binds code that does not exist, like EW11 did. Default: Trim to intent as for R11 (ask first).
- RES-012, RES-018: AR12 `fov_subset` / `scope_digest` rules (8 rows) are accepted but unimplemented in every brick. Default: Keep; revisit when the first brick builds it.
- NRM-023, VOL-018: Every consumer must call `require_plane_statistics` and never read tables by path; enforced only by proposed conformance rows P64, P81, P94. Default: Keep; name the enforcing test when the conformance rows are built.
- SET-016, SET-025: Per-brick settings conformance tests 2-5 and the field-by-field declaration test are required but unnamed. Default: Name them in the GR gate that checks every current rule names a test.
