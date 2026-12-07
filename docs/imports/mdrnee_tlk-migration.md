# MDRNEE TLK migration

> **Current-state note (historical import report):** This report records the initial `mdrnee_tile.hak` TLK migration (IDs 0–10 across the original 16 staged 2DAs). Subsequent changes on disk supersede parts of the consumer summary below:
> - `srn_t_srt04` (`srt04`) was retired in PR #118; `srn_2da/doortypes.2da` now uses ID 10 (`16777226`, `Glass Window`) on row 117 (`GlassWindow`, keyed to `DGT04`) and row 266 (`SRX_GlassWindow`, keyed to `SRX01`).
> - `srn_2da/genericdoors.2da` now has **0** occurrences of IDs 5–9 (`16777221`–`16777225`), because generic doors were renamed with category-prefixed TLK entries by `tools/tilekit/door_names.py`.
> - `srn_2da/` now holds 37 files (up from 16) and `srn_tlk/allocations.json` holds 370 entries (up from 0–10).

The merged MDRNEE 2DAs now reference the repository's shared `srn.tlk`, not offsets in the
legacy `mdrnee_tlk.tlk`. The source TLK SHA-256 is
`18620A3D984410024C79BDA7647A100A0F23A1D14713B602CE37DEFC95361D0F`.

## Landed entries

| SRN ID | Game strref | Text | Consumer |
|---:|---:|---|---|
| 0 | 16777216 | Modern City Day | `ambientsound.2da` |
| 1 | 16777217 | Modern Office | `ambientsound.2da` |
| 2 | 16777218 | Modern Computer Room | `ambientsound.2da` |
| 3 | 16777219 | Modern War | `ambientsound.2da` |
| 4 | 16777220 | Modern Gang War | `ambientsound.2da` |
| 5 | 16777221 | Bay Door/GarageDoor | `genericdoors.2da` *(at import; 0 current refs after `door_names.py`)* |
| 6 | 16777222 | Sliding Glass Doors | `genericdoors.2da` *(at import; 0 current refs after `door_names.py`)* |
| 7 | 16777223 | Elevator Doors | `genericdoors.2da` *(at import; 0 current refs after `door_names.py`)* |
| 8 | 16777224 | Wood Glass Reflect | `genericdoors.2da` *(at import; 0 current refs after `door_names.py`)* |
| 9 | 16777225 | Manhole | `genericdoors.2da` *(at import; 0 current refs after `door_names.py`)* |
| 10 | 16777226 | Glass Window | `doortypes.2da` (originally `srt04`, retired in PR #118; now row 117 `DGT04` and row 266 `SRX01`) |

The first ten texts are exact source-TLK migrations. Source `doortypes.2da` row 117 used
`1678190`, which is below the custom-TLK range and beyond the installed EE base talk table.
Its `GlassWindow` label and `t_door12` model provide the evidence for the synthesized
Glass Window repair.

## Coverage and deduplication

All 16 staged 2DAs at the time of import were scanned after regeneration (the repository now has 37 files in `srn_2da/` and 370 entries in `srn_tlk/allocations.json`). At that snapshot, the three consuming tables contained 33
custom-range cell occurrences, all resolving to active IDs 0-10; no legacy custom refs or
suspicious seven-digit substitutes remained. `ambientmusic.2da` uses literal display strings,
`skyboxes.2da` does not add custom refs, and the edge tables contain no string-ref columns.
Imported `doortypes.2da` values other than row 117 resolve to the EE base talk table.

`tools/Import-Tlk.ps1` deduplicates the complete normalized TLK payload. If another import
requests a new key for an existing payload, it records that key as a validated alias on the
canonical allocation instead of creating another ID. Both primary keys and aliases resolve during
2DA rewriting. Existing-key payload or owner conflicts are rejected.

Machine-readable source-to-target mappings are in `mdrnee_tlk-migration.json`; exact table,
replacement-count, and canonical-key evidence is in `mdrnee_tile-string-ref-remaps.json`.
