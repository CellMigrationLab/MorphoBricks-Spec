# Open questions

The seven questions raised with the first version of this register were answered by the owner on 21 Dec (R13-R19) and applied; the two cost items were decided (R20, R21).

## RGB embeddings (22 Dec 2026)

The owner's rule (MAN-033) is "one image is one embedding". It leaves these points open. A default is a proposal, not a rule, except JT-Q2, which is applied until the owner says otherwise.

| ID | Question | Default |
|---|---|---|
| RGB-1 | What is the column of an RGB embedding called? | `RGB__{object_set}__{model_id}_{i}`, for example `RGB__Cells__dinov2_vits14_reg4_000`. Changed on 22 Dec from `R__G__B__...`, which could never come out of MorphoFeature: it hands an RGB image over as one stack under one token of letters and digits, and refuses a request that names `R`, `G` or `B`. The token may not also be the name of a channel of the run (`provider_option_channel`), so there a fluorescence channel may not be called `RGB` (MorphoFeature `docs/advanced/contracts/provider-api.md`, "An RGB unit as one input") |
| RGB-2 | A model that takes one grey channel, or microscopy stains, gets an RGB image | Refuse, as today (`A_RGB_NOT_SUPPORTED`). No conversion to grey |
| RGB-3 | Some microscopy models read a fixed set of channels together and give one embedding for all. The rule asks for one per channel | Keep them as they are, for users who choose such a model. They never take RGB |
| RGB-4 | A colour photo is stored as three separate channels, or its unit is not declared `rgb` | The declared type decides: three channels are three images. The user declares `image_type = "rgb"` (with `rgb_header_override` where the header differs); never guessed from names or pixels |
| RGB-5 | A request names only one or two of `R`, `G`, `B` | Refuse and ask for all three: a part of an RGB image is not an image |
| RGB-6 | Before the model, are the three colours scaled together or each on its own? | Together, with one range: separate ranges change the colours. Done and measured in MorphoEmbed #121: every colour is divided by 255 |
| RGB-7 | Preprocessing's early check (`describe --consumer`) does not know whether a request will be mask-only, so it refuses an RGB image for a consumer with `rgb_support = false` | Keep it. For mask-only work, describe the experiment without choosing a consumer |
| JT-Q2 | May a request that uses only masks run on an RGB image, for a consumer with `rgb_support = false`? | Yes: it reads no colour. Standing default, already applied in MAN-026 and MAN-032; the owner did not answer it separately |


## Cost candidates for a later owner batch (not contradictions)

Rules that cost work without protecting a computed result and that no owner answer has touched. The register keeps them current.

- RES-012, RES-018: AR12 `fov_subset` / `scope_digest` rules (8 rows) are implemented in preprocessing (v0.11.0) and used by one brick, MorphoEmbed. Default: Keep.
- NRM-023, VOL-018: Every consumer must call `require_plane_statistics` and never read tables by path; enforced only by proposed conformance rows P64, P81, P94. Default: Keep; name the enforcing test when the conformance rows are built.
- SET-016, SET-025: Per-brick settings conformance tests 2-5 and the field-by-field declaration test are required but unnamed. Default: Name them in the GR gate that checks every current rule names a test.
