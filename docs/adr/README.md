# Architecture decision records (ADRs)

The ADRs are the archive of the reasons behind the rules. For the rules in force, read the
[decision register](../register/README.md): where an ADR and the register differ, the register is right,
and [ADR-POINTERS](../register/ADR-POINTERS.md) names the sections that were replaced. Amendments and
their dates are at the top of each ADR.

| ADR | Decides | State |
|---|---|---|
| [0001](0001-experiment-description-v1.md) | The experiment description, `morphobricks.toml` | accepted |
| [0002](0002-shared-request-resolver.md) | One resolver of channels, masks and repeats, in preprocessing | accepted |
| [0003](0003-plane-histograms-v5.md) | Histogram table, version 5 | partly replaced by 0008 |
| [0004](0004-execution-windows.md) | Reading large images in windows; the patch catalogue | accepted |
| [0005](0005-binary-masks.md) | One policy for binary masks | accepted |
| [0006](0006-fast-channel-layout.md) | One channel list for the whole experiment (fast mode, the default) | accepted |
| [0007](0007-run-folder-entry.md) | One way to run each brick on a run folder; refusals, output names, table files | accepted |
| [0008](0008-plane-histograms-v6.md) | Histogram table, version 6 (Parquet) | accepted |
| [0009](0009-consumer-manifest.md) | A brick declares which images it can read; preprocessing checks it early | accepted |
| [0010](0010-experiment-v1-volumes.md) | Z-stacks without projection | accepted |
| [0011](0011-brick-settings.md) | One way to read, edit, save and pass settings | accepted |
| [0012](0012-run-level-fits-and-patch-sets.md) | Which brick owns the scaling fit, the patch sets and the border rule | accepted |
| [0013](0013-one-entry-settings-section.md) | One `[entry]` section for the settings of a brick's own run | accepted |
| [0014](0014-single-route.md) | Each calculation once, one orchestration, and the gates that check it | accepted |
| [0015](0015-inspection-outputs-and-generated-masks.md) | Inspection pictures, and masks that a brick makes | accepted |
| [0016](0016-federated-documentation.md) | Where documentation lives and what the first pages hold | proposed; the accepted parts are in the [register](../register/docs.md) |
| [0017](0017-unpaired-design.md) | The unpaired design in MorphoCoverage | accepted |
| [0018](0018-graph-checks.md) | Which findings of the call graph become checks | accepted |

**Rule IDs** (RE, BM, VZ, G, T, I, ...) are local to their ADR, and some letters are reused: the gates G1-G15
of ADR 0014 are not the stage gates G1-G3 of the roadmap. Cite a rule with its ADR: "ADR 0007 A7",
"ADR 0014 G4".
