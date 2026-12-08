# srx01 ramps and 1 m step: validation report

2026-12-07, NWN:EE and the Aurora Toolset (Enhanced Edition) on the built `srn_t_srx01` hak (`output/srn_t_srx01.hak`).
The change itself is described in `height-migration.md`; the ramp catalog is `ramp-catalog.json`.

## Summary

| Check | Result |
|---|---|
| Ramps walked in NWN:EE, up and back down | Pass: Concrete, both arterial lanes (Human and Troll), Asphalt, Plaza, a corner-ramp hill |
| Ground height along the ramps | Pass: within 5 mm of the 0 → 1 → 0 m profile on every column |
| Grade | Pass: 10.5–10.7% over 1 m windows (10% plus logging noise) |
| Street joins | Pass: both arterial lanes keep their kerbs, lane marks and lamps continuous across the ramp |
| Legacy raised feature after migration (×15) | Pass: same heights at every probe as the unmigrated area on the old set |
| Door alignment (Subway entrance, type 58) | Pass: the walker reaches the hook at 12.0 m on both sets |
| Toolset: paint, save, reopen a new ramp | Pass: the arterial ramp group and the Asphalt ramp |
| Toolset: open, save, reopen a migrated legacy raised feature | Pass: the Stairway area, unchanged stair and cliff tiles |
| Toolset: paint a **new** legacy raised feature | **Fails**: flagged, see below |
| Ramps on the area's outer ring | **Unsupported**: a sky wedge shows under the border edge |

## NWN:EE: the ramps

The check area is made by `tools/tilekit/ramp_check.py` (`layout`, `walkers`, `verdict`). Rows 0–9 lay six columns
that climb a ramp (mask 0011) at row 3, run 1 m up over rows 4 and 5, and come down a ramp (mask 1100) at row 6. The
arterial columns are the two lanes of Road, Straight 2, A and B rows alternating as their groups lay them. A one-step
hill of four corner ramps (masks 1000, 0100, 0010, 0001 in the tile's frame) stands at rows 7 and 8.

Each walker goes to the south end, across to the north end (up and down), then back (up and down again):

| Walker | Legs reached | Highest (m) | Worst height error (m) | Steepest grade |
|---|---|---|---|---|
| concrete.human | 3/3 | 1.00 | 0.005 | 0.107 |
| art-w.human (lamp/plain lane west) | 3/3 | 1.00 | 0.005 | 0.107 |
| art-w.troll | 3/3 | 1.00 | 0.005 | 0.107 |
| art-e.human | 3/3 | 1.00 | 0.005 | 0.105 |
| asphalt.human (local street, collector) | 3/3 | 1.00 | 0.005 | 0.105 |
| plaza.human (pedestrian) | 3/3 | 1.00 | 0.005 | 0.105 |
| hill.human | 3/3 | 0.99 | — | — |

The art-w walkers stop up to 0.66 m short of one end, at the lamp post's footprint on the kerb, as on the flat
donor tiles. Their heights still follow the ramp.

![Arterial ramp from the side](ramp-validation/arterial-side.jpg)
![Arterial ramp looking up the grade](ramp-validation/arterial-up.jpg)
![Corner-ramp hill](ramp-validation/hill.jpg)

## NWN:EE: a legacy raised feature, migrated

Rows 10–16 of the check area are a legacy plateau as a pre-change area holds it: one 15 m step up (`Tile_Height` 1),
cliff tiles on its south and west faces, the Stairway group up the west face, the Subway entrance (door hook type 58)
on top and an Arcology edge (430). The rows are written with the legacy heights and migrated by
`heights.migrate_area` (`Tile_Height` × 15). Doors are placed in metres where the Toolset places them, and are not
migrated.

As a control, the same unmigrated area was run on the old `srx01.set` (15 m step, from `ac744fed1~1`) over the new
hak. Every probe matched:

| Probe | Old set, Tile_Height 1 | New set, Tile_Height 15 |
|---|---|---|
| Ground west of the plateau | 0.0 | 0.0 |
| Plateau top (two walks) | 15.0 | 15.0 |
| Cliff top along the edge | 15.0 | 15.0 |
| Stairway, bottom → top → bottom | 1.2 → 15.2 → 1.2 | 1.2 → 15.2 → 1.2 |
| Stairway from the street | 0.0 → 15.2 | 0.0 → 15.2 |
| Subway entrance door hook | 12.0 (15 − 3) | 12.0 |

The stair walkers sent from far below in the ramp check (`stair.*`, 25 m short) do not move on the old set either: a
long-path limit of the walker, not the migration.

![Legacy Stairway](ramp-validation/legacy-stair.jpg)
![Legacy Subway entrance](ramp-validation/legacy-subway.jpg)

**Arcology 430:** its window door floats above the geometry, which reaches 10 m, not 15 (flag 1 in
`height-migration.md`). It does the same on the old set.

![Arcology 430](ramp-validation/legacy-430.jpg)

## NWN:EE: the border

Ramps laid on the area's outermost ring show a wedge of sky beside their raised side: the border's edge pieces stand
level at the tile's height. Keep ramps one tile in from the border (catalog `unsupported`, flag 4).

## Archived areas

`tilekit heights` ran over the 30 modules the Toolset saved in the srx01 check of 2026-11-24 (archive
`srx01-toolset-check-2026-11-24-v1`): 564 areas. Every legacy raised feature there is laid at `Tile_Height` 0, so
each migrates to the same bytes of tile heights. Two areas are flagged for review in the report, for laying 430
(module 53) and 432 (module 55).

## Aurora Toolset

The Toolset ran on the built haks in an isolated user folder.

1. **A new arterial ramp:** the group Street_Ramp2_A_N (213) painted whole: tiles 1879 and 1881, both lanes in one
   placement. The Toolset fitted Concrete ramps round it (1627–1651) to meet the raised side. Saved, closed and
   reopened: the tiles were the same, and the status bar named `srx01_r0067c`.
2. **A new street ramp:** the Asphalt ramp (r0633c, 1875) laid from the palette; the Toolset fitted the neighbouring
   Asphalt ramps (1864–1871).
3. **A migrated legacy raised feature:** an archived area with the Stairway and cliff tiles, migrated by
   `tilekit heights`, opened and drew as before. A Concrete ramp (1637) was added to force a save. After saving and
   reopening, the stair and cliff tiles had the same IDs, turns and heights as before the save, and the ramp was kept.
4. **Painting a new legacy raised feature fails.** Painting the Stairway group under the 1 m step makes the Toolset raise the terrain towards it with 1 m ramps. Over a 7 × 8 block it reached
   3 m and never placed the stair. Existing raised features load, save and walk correctly; new ones cannot be painted
   (`height-migration.md`, flag 3).

The palette shows all seven ramp groups.

## Where the evidence is

The screenshots above are copies of the client captures. The full run folders (module, logs, `walk.json`, probes) were
kept in the session scratchpad and are not in the repository.
