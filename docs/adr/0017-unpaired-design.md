# ADR 0017: a declared unpaired design in MorphoCoverage

- **Status:** **Accepted** (15 December 2026, owner decision in chat, with the recommended choice of each of the nine
  [owner questions](#owner-questions-answered-15-december-2026)); **not yet implemented** in MorphoCoverage. Drafted on 12 December 2026, it writes down the owner decision of
  12 December 2026 on [MorphoCoverage #708](https://github.com/CellMigrationLab/MorphoCoverage/issues/708) (option A):
  an explicit unpaired design, that is a design setting and an unpaired test of the biological-repeat means. The
  same decision answered #708's question 5: the exploratory screen runs, labelled exploratory. The owner asked for
  this Spec amendment before any MorphoCoverage code.
- **Amends:** [experiment-v1](../experiment-v1.md) §3.4 (what "biological N" counts under the unpaired design), §5
  (what `W_REFERENCE_UNPAIRED` means to MorphoCoverage) and §7 (amendment note); [ADR 0002](0002-shared-request-resolver.md)
  AR6 (the biological unit of an unpaired comparison); the [`experiment` block of `coverage.json`](../coverage-experiment-block.md)
  §4 ("Not a refusal"); [ADR 0007](0007-run-folder-entry.md)'s closed list of Spec defaults (one row, `design`;
  [question 7](#owner-questions-answered-15-december-2026)). No field of `morphobricks.toml` changes: no fixture, golden or validator changes
  (`python -I tools/audit/refval.py fixtures .` unchanged).
- **Base:** MorphoBricks-Spec `main` `4d0b71c`; MorphoCoverage `main` `037b60b` (after #709, #712 and #713).
- **Tracking:** MorphoCoverage #708 (gap audit of 12 December 2026 and the owner decision on it); merged groundwork
  MorphoCoverage #709 (option B: the unpaired design is named in question 9 and in the check), #712 (no Cohen's d
  across repeats when nothing is paired; question 6 with one paired repeat) and #713 (the exploratory screen runs
  on an unpaired design, owner question 5).

## Context

**The current contract is paired only.** experiment-v1 §3.4 says grouping and pairing use `repeat_group`, and
MorphoCoverage tests a condition across biological repeats with one test: the paired t-test on the per-repeat
contrasts (`_repeat_statistics.paired_t`, `ttest_1samp` on the per-repeat log ratios or differences). A condition is
compared only with the control **of the same biological repeat**. There is no Welch test, no `ttest_ind` and no
Mann-Whitney test in MorphoCoverage, and no design setting (gap audit, MorphoCoverage `8019a9c`).

**The common histology design pairs nothing.** In a tissue microarray each condition comes from different patients.
A patient is a biological repeat, and its cores are its fields of view. No patient holds both a condition and its
control, so experiment-v1 §5 warns `W_REFERENCE_UNPAIRED` ("A condition and its reference share no repeat") and every
contrast row is `NO_CONTROL`. After #709, #712 and #713, MorphoCoverage:

- names the design in question 9 and in the check, with the code `W_REFERENCE_UNPAIRED`;
- runs the exploratory image-level screen, labelled exploratory (decision 68's screen; owner question 5);
- reports the values per biological repeat as descriptive only (`figures/<readout>_repeats.csv`);
- gives no Cohen's d between conditions imaged in different repeats.

So a valid unpaired experiment still has **no inferential result**. The owner decided on 12 December 2026 to add one,
declared and never inferred.

**What stays fixed.** Cells are unique individuals, not replicates. The field of view is the sampling unit inside a
biological repeat. Biological repeats carry reproducibility. The unpaired design changes which repeats are compared
with which, not what a replicate is.

## Decisions (accepted 15 December 2026)

| # | Decision | Rejected alternative |
|---|---|---|
| UD1 | **One setting, `design`, closed list `"paired"` and `"unpaired"`.** It is a MorphoCoverage setting: `Setup(design=...)` in Python, `design = "..."` in `[entry]` of the settings file ([ADR 0011](0011-brick-settings.md), [ADR 0013](0013-one-entry-settings-section.md); *amended 16 December 2026: `[common]` before, moved to `[entry]` by [ADR 0013's amendment of that day](0013-one-entry-settings-section.md#amendment-of-16-december-2026-the-placements-of-this-release)*). It is not a field of `morphobricks.toml`: experiment-v1 §1 keeps statistics out of the description, and the description already records the membership facts (which conditions each repeat holds) the design is checked against. A value outside the list is refused with `ENTRY_SETTING_INVALID` (ADR 0007), naming the two values | A field in `morphobricks.toml` (statistics in the description, against §1 and §4.7; a schema amendment with fixtures and a validator); a third value `"auto"` (an inferred design, which the owner excluded); the word `"independent"` of the gap audit ([question 1](#owner-questions-answered-15-december-2026)) |
| UD2 | **The default stays `"paired"`, and the unpaired design is never inferred.** A run that does not give `design` is a paired run with exactly today's outputs. MorphoCoverage never switches to the unpaired test because the data pair nothing, because `W_REFERENCE_UNPAIRED` is raised, or because `repeat_group` is absent. Under `"paired"`, a run whose data pair nothing behaves as after #713 (the screen, labelled exploratory, and `W_REFERENCE_UNPAIRED`); its check adds one line: if the biological repeats are different individuals for each condition, declare `design = "unpaired"` | Switching to the unpaired test when nothing is paired (a silent design change; the same table would get a different test depending on which folders were included) |
| UD3 | **The test: Welch's t-test on the per-repeat means.** For each condition and its own control (each `own_control` row), one value per biological repeat (`repeat_group`) and side, the **repeat mean**: the same per-repeat mean the paired test uses today, so the two designs differ only in the test ([question 4](#owner-questions-answered-15-december-2026)). The scale is chosen by the one existing rule (`log_scale`: the log of the repeat means when every observation of the feature is positive or the feature is declared `"ratio"`, else the means themselves). Welch's two-sample t-test, two-sided, unequal variances, Welch-Satterthwaite degrees of freedom, with **n = the number of biological repeats on each side** | A test on the cells or the fields (pseudo-replication: they are not replicates); Student's t with pooled variance (assumes equal variances between arms of 3 patients, which cannot be checked); an exact permutation or Mann-Whitney test as the primary test (with 3 repeats a side its smallest two-sided p is 0.1, so it can never reach 0.05; [question 2](#owner-questions-answered-15-december-2026)); a mixed model (not adopted for the paired design either) |
| UD4 | **At least 3 biological repeats on each side.** With fewer on either side the row is **not assessed**, code `few_repeats_per_arm`, with the two counts; the per-repeat values are still reported, descriptive only. 3 matches the paired test's minimum ([question 3](#owner-questions-answered-15-december-2026)). When both sides have no variance (every repeat mean equal on each side), no p is given: `no_variance`, as for the paired test | 2 a side (Welch has 1 or 2 degrees of freedom, and its interval is unusable); 4 a side (what a permutation test would need, 4 vs 4 gives 0.029) |
| UD5 | **What is reported.** For each assessed row: n per side; the effect on the test's scale, the difference of the side means of the repeat means (a **fold change** `exp(mean(log A) − mean(log C))`, the ratio of geometric means, on the log scale; a **mean difference** otherwise); its **Welch 95% confidence interval**, back-transformed for a fold change; the Welch t, its degrees of freedom and p; q by Benjamini-Hochberg within the sub-experiment, the family the paired design uses. The per-repeat means of both sides stay in `figures/<readout>_repeats.csv`. The report names the design and the test in question 9 ("unpaired design, declared: Welch's t on the means of n = 4 and 5 biological repeats") and in the settings record (`design = "unpaired"`) | A standardised effect (Cohen's d or Hedges' g) on the repeat means as the effect size ([question 5](#owner-questions-answered-15-december-2026)): with 3 repeats a side its SD is very uncertain; a Cohen's d over the cells of different repeats (#712 removed it: the difference between the repeats is in it) |
| UD6 | **What is refused.** Under `"unpaired"`, a biological repeat that holds both a condition and its own control breaks the independence of the two sides: the row is refused, code `unpaired_repeat_in_both_arms`, naming each such `repeat_group`, never tested with that repeat dropped or counted twice ([question 6](#owner-questions-answered-15-december-2026)). A FOV table without `repeat_group` cannot count repeats: the Welch test is refused, `unpaired_without_repeat_group`, never run on folder labels; the screen still runs as decision 68's. The secondary contrast rows that need a control in the same repeat (`across_normalised`) are not assessed, `needs_paired_design`; `vs_master_raw` rows are tested by UD3 like the main rows ([question 8](#owner-questions-answered-15-december-2026)) | Dropping the shared repeats and testing the rest (silent); falling back to the paired test when some repeats are shared (a design decided by the data); refusing the whole report instead of the row |
| UD7 | **How it differs from paired.** Paired: one contrast per repeat (condition against its own repeat's control), one-sample t on those contrasts, n = repeats holding both. Unpaired: one mean per repeat and side, two-sample Welch t, n = repeats on each side; the variance between repeats is in the comparison, so it needs larger effects or more repeats than a paired test on the same number of repeats. In both, a FOV or a cell is never a replicate: a repeat contributes one value per side, however many fields or cells it holds. Analyses that read "the control of the same repeat" (normalisation to the control, unusual observations, the positive control, question 10, the influence in question 6) are reported **not assessed under the unpaired design**, with that reason, in the first release ([question 8](#owner-questions-answered-15-december-2026)) | A pooled control for those analyses in the first release (each needs its own definition and validation) |
| UD8 | **The exploratory screen runs, labelled exploratory** (owner decision of 12 December 2026, #708 question 5), under both designs, as #713 built it. Under `"unpaired"`, `feature_discovery.csv`'s `evidence_level` is `reproducible` when the screen and the Welch test both give q ≤ 0.05, `exploratory` for the screen alone; `evidence_note` gives `unpaired test not assessed: <code>` (UD4, UD6) or `unpaired test not significant`. The screen's words stay decision 68's: it treats every observation as a replicate, which it is not | Leaving the screen off under the declared design (correct metadata would again give less than missing metadata) |
| UD9 | **`W_REFERENCE_UNPAIRED` is unchanged in the description.** Preprocessing still warns it: the description does not know the design. In MorphoCoverage under `"unpaired"` it is **expected**: the check and question 9 state the declared unpaired design in place of the #709 warning, and the code appears in the settings record as the design's evidence, not as a caution. Under `"paired"` it keeps the meaning of #709 and #713 | A new description warning (the description cannot know a MorphoCoverage setting) |
| UD10 | **Validation before release.** The Welch test, its interval and its minimum go in MorphoCoverage's register of canonical math (`[[math]]`, ADR 0014) before code; a simulation benchmark of the false-positive rate and the power at 3 to 8 repeats a side, with repeats that differ, is part of the implementing PR, as `data/simulations/test_choice.py` is for the paired test | Shipping without the benchmark |

## Refusals and notes

Codes MorphoCoverage gives (lower case, its own reason codes, like `few_repeats` and `no_variance`; the
settings refusal is ADR 0007's):

| Code | When | What the report says and does |
|---|---|---|
| `ENTRY_SETTING_INVALID` | `design` is not `"paired"` or `"unpaired"` | refused before any analysis; names the two values |
| `few_repeats_per_arm` | under `"unpaired"`, fewer than 3 biological repeats on either side of a row | row not assessed; both counts named; per-repeat values descriptive only |
| `no_variance` | under `"unpaired"`, both sides' repeat means each constant | no p; "not assessed across repeats", never "not significant" (as the paired test, #90) |
| `unpaired_repeat_in_both_arms` | under `"unpaired"`, a `repeat_group` holds a condition and its own control | row refused; each such repeat named; the fix: declare `"paired"` if the repeats are paired, or correct `repeat_group` |
| `unpaired_without_repeat_group` | under `"unpaired"`, the FOV table has no `repeat_group` | the Welch test refused; the exploratory screen runs (decision 68) |
| `needs_paired_design` | under `"unpaired"`, an `across_normalised` row, or an analysis listed in UD7 | not assessed, with the reason |

## Backward compatibility

- **The default is `"paired"`** (UD2). A settings file or `Setup` without `design` gives byte-identical outputs to
  MorphoCoverage before this change, except that the settings record names `design = "paired"` (the record lists
  every setting). `design = "paired"` is in ADR 0007's closed list of Spec defaults, which G11 reads from
  `tools/gates/spec_defaults.toml` ([question 7](#owner-questions-answered-15-december-2026)).
- **Never inferred, never switched:** the unpaired test runs only when the user declares `design = "unpaired"`.
- **No change to `morphobricks.toml`**, its fixtures or its codes. A description that was valid stays valid with the
  same warnings.
- **Earlier reports** of unpaired data (nothing compared, or the screen only) are not re-read or converted; a new
  report with `design = "unpaired"` gives the Welch result beside the screen.

## Owner questions, answered 15 December 2026

*The owner accepted the recommendation of each question as written (15 December 2026, in chat). The text of each
question is kept; the decision is the line marked **Decided**.*

1. **The setting's name and values.** *Recommend `design = "paired" | "unpaired"`*, the Spec's word
   (`W_REFERENCE_UNPAIRED`) and #709's; the gap audit wrote `"independent"`.
   **Decided:** `design = "paired" | "unpaired"`.
2. **The primary test.** *Recommend Welch's t on the (log) repeat means.* Alternative: an exact permutation test of
   the repeat means, which needs 4 repeats a side to reach 0.05 (3 vs 3: smallest p 0.1). One test only is
   pre-declared; giving both invites choosing the smaller p.
   **Decided:** Welch's t on the (log) repeat means.
3. **The minimum per side.** *Recommend 3*, as the paired test. 4 if the owner wants the permutation test available.
   **Decided:** 3 biological repeats on each side.
4. **The repeat mean.** *Recommend the per-repeat mean the paired test already uses* (`mean` and `control_mean` of the
   contrast rows: the mean over the repeat's observations), so the two designs differ only in the test. Alternative:
   the mean of the FOV means, which weighs each core equally and fits the FOV as the sampling unit; it would then be
   worth changing for the paired design too, as its own decision.
   **Decided:** the per-repeat mean the paired test already uses (the mean over the repeat's observations).
5. **A standardised effect.** *Recommend none in the first release*: the fold change or difference with its Welch
   interval is the effect. Alternative: Hedges' g on the repeat means, labelled with its n.
   **Decided:** none in the first release.
6. **A repeat in both arms under `"unpaired"`.** *Recommend refusing the row* (`unpaired_repeat_in_both_arms`).
   Alternative: refuse the whole report.
   **Decided:** the row is refused (`unpaired_repeat_in_both_arms`), not the whole report.
7. **`design = "paired"` as a Spec default.** *Recommend yes*: add it to ADR 0007's closed list and to
   `tools/gates/spec_defaults.toml` (G11) when this ADR is accepted, so an entry may apply it when the user gives none.
   **Decided:** yes; the row is in ADR 0007's closed list and in `tools/gates/spec_defaults.toml`.
8. **The first release's scope** (gap audit's phase 1). *Recommend*: the readout's question 9 result, its figure
   (panel A with the Welch interval), legend, Welch power in the planning text and the settings record; secondary
   `vs_master_raw` rows by Welch; `across_normalised`, normalisation to the control, unusual observations, the positive
   control, question 10 and the influence in question 6 "not assessed under the unpaired design".
   **Decided:** the scope as recommended.
9. **Several readouts.** *Recommend no change*: Benjamini-Hochberg within each sub-experiment, as the paired design.
   **Decided:** no change: Benjamini-Hochberg within each sub-experiment.
