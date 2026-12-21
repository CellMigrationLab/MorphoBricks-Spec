# Open questions

None. The seven questions raised with the first version of this register were answered by the owner on 21 Dec (R13-R19) and applied; the two cost items were decided (R20, R21).


## Cost candidates for a later owner batch (not contradictions)

Rules that cost work without protecting a computed result and that no owner answer has touched. The register keeps them current.

- RES-012, RES-018: AR12 `fov_subset` / `scope_digest` rules (8 rows) are accepted but unimplemented in every brick. Default: Keep; revisit when the first brick builds it.
- NRM-023, VOL-018: Every consumer must call `require_plane_statistics` and never read tables by path; enforced only by proposed conformance rows P64, P81, P94. Default: Keep; name the enforcing test when the conformance rows are built.
- SET-016, SET-025: Per-brick settings conformance tests 2-5 and the field-by-field declaration test are required but unnamed. Default: Name them in the GR gate that checks every current rule names a test.
