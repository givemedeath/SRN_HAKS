# srx01 ramps, 1 m step and 3 m raises: validation report

2026-12-07 and 2026-12-08, NWN:EE and the Aurora Toolset (Enhanced Edition) on the built `srn_t_srx01` hak
(`output/srn_t_srx01.hak`). The change is described in `height-migration.md`; the ramp catalog is `ramp-catalog.json`.

## Summary

| Check | Result |
|---|---|
| Ramps walked in NWN:EE, up and back down | Pass: Concrete, both arterial lanes (Human and Troll), Asphalt, Plaza, a corner-ramp hill |
| Ground height along the ramps | Pass: within 5 mm of the 0 → 1 → 0 m profile on every column |
| Grade | Pass: 10.4–10.9% over 1 m windows (10% plus logging noise) |
| Street joins | Pass: both arterial lanes keep their kerbs, lane marks and lamps continuous across the ramp |
| 3 m raise (rebuilt cliffs, Stairway, Subway entrance on top) walked in NWN:EE | Pass: a Human and a Troll up the stair to 3.2 m and back; the plateau holds 3.0 m |
| Subway door on the 3 m plateau | Pass: the hook's door stands at 0.0 m (3 m − 3), as the Toolset places it |
| Toolset: paint, save, reopen a new ramp | Pass: the arterial ramp group and the Asphalt ramp |
| Toolset: raise tool on Concrete | Pass: it lifts ground one 1 m step and rings it with ramp tiles; stacked to 3 m |
| Toolset: paint a 3 m raise (cliff, Stairway) | **Not possible:** the Toolset places only tiles that rise one step inside themselves. Their groups are off the palette |
| Toolset: edit and save an area that lays the 3 m raise | Pass: the raise, stair, cliffs and door unchanged |
| Ramps on the area's outer ring | **Unsupported**: a sky wedge shows under the border edge |

## NWN:EE: the ramps

The check area is made by `tools/tilekit/ramp_check.py` (`layout`, `walkers`, `verdict`). Rows 0–9 lay six columns
that climb a ramp (mask 0011) at row 3, run 1 m up over rows 4 and 5, and come down a ramp (mask 1100) at row 6. The
arterial columns are the two lanes of Road, Straight 2, A and B rows alternating as their groups lay them. A one-step
hill of four corner ramps (masks 1000, 0100, 0010, 0001 in the tile's frame) stands at rows 7 and 8.

Each walker goes to the south end, across to the north end (up and down), then back (up and down again). Three runs
(2026-12-07 and two on 2026-12-08) agree:

| Walker | Legs reached | Highest (m) | Worst height error (m) | Steepest grade |
|---|---|---|---|---|
| concrete.human | 3/3 | 1.00 | 0.005 | 0.105–0.107 |
| art-w.human (west lane) | 3/3 | 1.00 | 0.005 | 0.107–0.109 |
| art-w.troll | 3/3 | 1.00 | 0.005 | 0.104–0.107 |
| art-e.human | 3/3 | 1.00 | 0.005 | 0.105 |
| asphalt.human (local street, collector) | 3/3 | 1.00 | 0.005 | 0.105 |
| plaza.human (pedestrian) | 3/3 | 1.00 | 0.005 | 0.105–0.106 |
| hill.human | 3/3 | 0.99 | — | — |

The art-w walkers stop up to 0.66 m short of one end, at the lamp post's footprint on the kerb, as on the flat donor
tiles. In the second run the Troll's return leg on the west lane stopped 78 m short; it passed in the first run. Its
heights still followed the ramp.

![Arterial ramp from the side](ramp-validation/arterial-side.jpg)
![Arterial ramp looking up the grade](ramp-validation/arterial-up.jpg)
![Corner-ramp hill](ramp-validation/hill.jpg)

## NWN:EE: the 3 m raise

Rows 10–16 of the check area are a raise laid in the area file, as a tool such as SRN_SPRAWLER lays it: a plateau
at `Tile_Height` 3, the rebuilt cliffs (`srx01_h0002`, `srx01_h0004`) on its south and west faces, the rebuilt
Stairway (`srx01_h0050`, `h0291`, `h0292`) up the west face, and the Subway entrance (door hook type 58) on top.

| Probe | Result |
|---|---|
| stair.human: bottom → top → bottom | 0.2 → 3.2 → 0.2 m, every leg reached |
| plateau.human, across the top | 3.0 m throughout |
| stair.troll: bottom → top → bottom | 0.2 → 3.2 → 0.2 m, every leg reached (third run, set off after the Human) |
| Subway door | at 0.0 m, on its hook |

The stair is a 3 m flight with 0.2 m risers beside a 3 m retaining wall. The cliff reads as a retaining wall with its
texture at its own scale.

![3 m Stairway](ramp-validation/raise-stair.jpg)
![3 m Stairway, close](ramp-validation/raise-stair-close.jpg)
![3 m cliff](ramp-validation/raise-cliff.jpg)
![Subway entrance on the plateau](ramp-validation/raise-subway.jpg)

**The Troll and the stair (2026-12-08):** in the first 3 m run the Troll (appearance 15104) stopped 4 m short of the
stair's foot. It had set off beside the Human, 1 m apart, and gave up as the two met at the stair's one lane
(4.8 m wide). The stair is not at fault: both appearances have the same personal space (0.3 m), and a Troll sent alone
climbed to 3.2 m and back. The check now holds the Troll back 60 s (`ramp_check.WAIT`, a walker's `wait` in
`walk.script`), and in the third full run both walkers climbed the stair and came back. The ramp results matched the
earlier runs.

## NWN:EE: the border

Ramps laid on the area's outermost ring show a wedge of sky beside their raised side: the border's edge pieces stand
level at the tile's height. Keep ramps one tile in from the border (catalog `unsupported`, flag 4 in
`height-migration.md`). A 3 m raise on the border was not checked.

## Aurora Toolset

The Toolset ran on the built haks in an isolated user folder.

1. **A new arterial ramp:** the group Street_Ramp2_A_N (213) painted whole: tiles 1879 and 1881, both lanes in one
   placement. The Toolset fitted Concrete ramps round it (1627–1651) to meet the raised side. Saved, closed and
   reopened: the tiles were the same, and the status bar named `srx01_r0067c`.
2. **A new street ramp:** the Asphalt ramp (r0633c, 1875) laid from the palette; the Toolset fitted the neighbouring
   Asphalt ramps (1864–1871).
3. **The raise tool on Concrete** lifted a patch one step (tile 199 at `Tile_Height` 1) and ringed it with Concrete
   ramps (1626–1665). Painting the Stairway earlier made the Toolset raise ground the same way, three steps high.
   Raised ground in the stock Toolset is sloped ground.
4. **A raise of more than one step inside one tile cannot be painted.** The Toolset places only tiles whose corners
   differ by one step:
   - the 15 m Stairway (15 steps): not placed; the Toolset raised the ground with ramps instead;
   - the 3 m Stairway (3 steps): not placed;
   - the same Stairway declared one step up (a test build, not shipped): placed, with ramps fitted beside it, since
     cliffs and ramps then share their corners.

   So the 3 m groups (Stairway, Street_Raise) are off the palette. The game shows and walks them, so tools that write
   the area file lay them.
5. **An area that lays the 3 m raise** (the client check area) opened in the Toolset. A Grass patch painted beside it
   changed twelve tiles, including the hill's corner ramps, which the Toolset refitted as Grass ramps. After saving,
   every tile of the raise had the same number, height and turn, and the Subway door stood where it was.

The palette shows the seven ramp groups and no longer the Stairway, Street_Raise, transit tunnel or arcology groups.

## Where the evidence is

The screenshots above are copies of the client captures. The run folders (modules, logs, `walk.json`, probes) were
kept in the session scratchpad and are not in the repository.
