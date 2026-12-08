# srx01: 1 m height step and permanent 10% ramp tiles

2026-12-07. `srx01` keeps its resref. Its height step (`Transition`) is now **1 m**, so a ramp tile rises 1 m over
10 m: a 10% grade. 260 ramp tiles and 7 groups are added. The old tiles and groups keep their numbers.

## What changed in the set

| | Before | After |
|---|---|---|
| `Transition` | 15 | 1 |
| Tiles | 0–1625 | 0–1625 unchanged, then ramps 1626–1885 |
| Groups | 0–212 | 0–212 unchanged, then ramp groups 213–219 |
| Legacy corner heights | 0 / 1 | 0 / 15 (27 tiles) |
| Primary rules 600–603 (raised Concrete next to a join) | height 1 | height 15 |
| Edge table, raised rows (`Concrete+`) | Height 1 | Height 15 (16 rows) |

The set is written by the merge (`tilekit merge`, `docs/tilesets/srx01/merge.json`: `transition`, `heightScale`,
`ramps`). The merge multiplies the source sets' heights by 15; `dgt04`, `udp1` and `fcx01` keep their own 15 m step.
The SET keeps CRLF line ends throughout.

**Tile numbers:** `numbers.json` records each ramp as `["ramp", model]`, after the join tiles. A rerun keeps every
number. A recorded ramp that is no longer built is refused, as joins are.

## Ramp tiles

The ramps are made by `tilekit ramps` from `docs/tilesets/srx01/ramps.json`. The tool:

- bends each donor tile by the bilinear blend of its corner heights;
- cuts non-planar masks along the 2.5 m grid, so no crack opens;
- rebuilds the walkmesh from the donor's own, with every corner shared;
- lifts the lights with the ground and renames them `<model>ml1` and so on, so the tile's light colours apply;
- shades the minimap toward the low side.

The ramps ship compiled in `srn_t_srx01`, with ASCII sources in `sources/srn_t_srx01/`.

| Role | Base tiles | Masks |
|---|---|---|
| Ground | 0, 198, 199 (Concrete); 627 (Grass) | all 14 one-step masks |
| Ground joins | 575, 591, 595, 611 (Grass/Asphalt); 1612–1615 (Concrete/Asphalt); 1619–1622 (Concrete/Plaza) | all 14 |
| Pedestrian | 1373 (Plaza_Light) | all 14 (straight along a walkway: 0011, 1100, 1010, 0101) |
| Local street and collector | 633 (Asphalt; SPRAWLER lays both tiers with this tile) | all 14 (straight along a street: the same four) |
| Arterial (Road, Straight 2) | 67, 68, 69, 70 | 0011 and 1100 only: along the road |

The donors and roles come from the SRX01G prototype (SRN_HAKS `e7a298bb7`) and SRN_SPRAWLER draft PR 75
(`gradeDonors`, `terrainTilePolicy`).

**Groups:**

- Arterial: four atomic one-row groups, each laying both lanes together. A is the lamp row (67/68), B the plain row
  (69/70). Each comes rising north or rising south.
- Single tiles: one each for the Asphalt, Concrete and Plaza ramps.

Intersections, turns, driveways and the one-lane road get no ramps. The catalog lists everything unsupported.

**Catalog:** `docs/tilesets/srx01/ramp-catalog.json` (`tilekit ramp-catalog`). It is keyed by base tile, then by the
corner mask in BL, BR, TL, TR order.

**Finding for SRN_SPRAWLER PR 75:** in its own frame, Road, Straight 2 (group 6) runs north–south. Column 0 is the
west lane, and the kerbs are at x = ±5. So an arterial ramp is mask 0011 or 1100 in the tile's frame.

PR 75's `terrainTilePolicy` treats group 6 at turn 0 as east–west and joins the corners across x. Its local masks
for turn 0 would then be 1010 or 0101, which tilt the road across its lanes. srx01 does not build those.

Check `arterialGroupForMask` and the turn convention before exporting to srx01. The PR still compiles against the
SRX01G companion. srx01 now carries the ramps under stable numbers, so the companion's per-export numbers are not
needed.

## Legacy raised tiles, groups and edges (inventory)

Each tile and group below is listed with its corner heights in BL, BR, TL, TR order, then (where measured) where its
geometry and walkmesh reach.

**Cliffs and raises:**

| Tile | Model | Corners (now) | Geometry / walkmesh top |
|---|---|---|---|
| 1 | dgt04_a01_01 | 0, 15, 15, 15 | 15.45 / 15.2 |
| 2 | dgt04_a02_01 | 0, 15, 0, 15 | 15.45 / 15.2 |
| 3 | dgt04_a03_01 | 15, 0, 0, 15 | 15.45 / 15.2 |
| 4 | dgt04_a04_01 | 0, 0, 15, 0 | 15.45 / 15.2 |
| 22, 23 | dgt04_l11_01, dgt04_l12_01 (chain fence) | 0, 15, 0, 15 | walkmesh 15.2 |
| 301, 302 | dgt04_l25_01, dgt04_l26_01 (chain fence) | 0, 15, 0, 15 | walkmesh 15.2 |
| 425, 426 | dgt05_f25_90, dgt05_f25_91 (board fence) | 0, 15, 0, 15 | walkmesh 15.2 / 18.0 |
| 262 | dgw01_d36_01 (wall) | 0, 15, 0, 15 | walkmesh 24.2 |
| 293, 294 | rdt01_e15_01, rdt01_e16_01 (wall) | 0, 15, 0, 15 | walkmesh 15.2 / 19.45 |

**Groups:**

| Group | Name | Raised tiles | Corners (now) | Walkmesh top |
|---|---|---|---|---|
| 0 | Stairway | 50, 291, 292 | 0, 15, 0, 15 | 15.2, 15.2, 16.2 |
| 7 | Street_Raise | 74, 266 | 0, 15, 0, 15 | 15.2 |
| 18 | Transit_Tunnel_Entrance | 277, 278 | 0, 15, 0, 15 | 20.2 |
| — | Overpass ends (no group) | 267, 268 | 0, 15, 0, 15 | 16.45 |
| 52–56 | Arcology edges and gates | 429–433 | 0, 15, 0, 15 (431: 0, 0, 15, 0) | see the flags below |

**Edges:** 16 rows of `srn_2da/srx01_edge.2da` have a raised corner (`Concrete+`). Their Height is now 15.

Tiles 430, 432 and 433 have door hooks, in the tile's own frame:

- 430: type 266, Z 2.0;
- 432: Z 0;
- 433: Z 0.

## How heights are kept

| What | Where it is measured | Effect of the new step |
|---|---|---|
| A tile | Tile_Height × Transition metres up | ×15 Tile_Height under a 1 m step lands on the same metres |
| Model geometry, walkmesh, door hooks | the tile's own frame | none: they move with the tile |
| Creatures, placeables, doors, triggers, waypoints, sounds, start point | absolute metres (`.git`, `.ifo`) | none: they keep their metres, and so stay on their tiles |
| Area transitions | absolute metres (`.git` triggers and doors) | none: they keep their metres |

So a legacy area is migrated by multiplying every `Tile_Height` by 15 and nothing else:

```
python -B -m tools.tilekit heights <.are, .mod or folders> --out <folder>
```

The tool never changes the originals. It writes migrated copies and `migration-report.json`. That report has, for
each area:

- the heights before and after;
- the legacy raised tiles the area lays, with a `manual` note (flag 3);
- review flags (flag 1).

The report's `limitations` list the flags that hold for every area.

An area is left alone when any of these holds:

- it lays a ramp (a tile numbered 1626 or above);
- it has a tile 15 or more steps up;
- it uses another tileset.

**Verified:**

- **The 30 modules the Toolset saved in the srx01 check of 2026-11-24** (archive
  `srx01-toolset-check-2026-11-24-v1`): 564 areas. Every legacy raised feature there (Stairway, Street_Raise, cliff
  tiles 2 and 4, Arcology tiles 430 and 432) is laid at Tile_Height 0. Those areas migrate unchanged, so their base
  elevations, objects and transitions are unchanged by construction.
- **A legacy plateau at Tile_Height 1 (15 m), migrated to 15:**
  - the Stairway group on its west face, cliff tiles on its south face;
  - the Subway entrance (a door hook of type 58) on top, its door placed in metres as the Toolset places it;
  - walked in NWN:EE: see `ramp-validation.md`.

## Flagged for manual review

1. **Arcology edges and gates, tiles 429–433 (`srt04_*`).**
   - **The mismatch:** they declare one 15 m step, but their geometry and walkmesh reach 10 m (432's walkmesh 3 m).
     This predates the change. ×15 keeps exactly the legacy behaviour: the Toolset matches them to a 15 m plateau,
     and the top stands 5 m short.
   - **Two options:** declare them at 10 (which changes which neighbours the Toolset lays), or rebuild them at 15 m.
   - **Seen in the archive:** areas laying 430 or 432 are listed in the migration report's `review`. Two areas in
     the archive do.
2. **Raised tiles whose walkable top is not the 15 m ground.** These are tiles 262, 267, 268, 277, 278, 292, 294 and
   426: walls, overpass decks, the tunnel entrance and the stair top. They stand as they did; nothing to migrate.
3. **New 1 m terrain next to a legacy 15 m raise.**
   - **The gap:** no tile spans 1 m to 15 m. A legacy cliff stands on ground at its own Tile_Height and is matched
     only at multiples of 15.
   - **What to do:** a builder raising ground with ramps next to a legacy cliff lays the cliff on the ramped level
     by hand, or keeps 1 m terraces away from it.
   - **Seen in the Toolset (2026-12-07):** a **new** legacy raised group cannot be painted under the 1 m step.
     Painting the Stairway made the Toolset raise the ground towards it with 1 m ramps (3 m over a 7 × 8 block) and
     never place the stair. Areas that already lay raised features open, save and walk correctly once migrated.
   - **Needs:** a replacement raised set (stairs, cliffs, raises built for whole 1 m multiples, or declared as 15
     one-step tiles) before new 15 m features can be painted. Until then, moving or laying one is manual work on the
     area's `Tile_ID` and `Tile_Height`. The migration report gives every area that lays a legacy raised tile a
     `manual` note, and lists this under `limitations`. See `ramp-validation.md`.
4. **Ramps on the area's border.**
   - **What shows:** the border's edge pieces are laid level at the tile's height. Beside a ramp's raised side, a
     wedge of sky shows under the edge (NWN:EE, 2026-12-07, `ramp-validation.md`).
   - **The rule:** keep ramps one tile in from the border. The catalog lists it under `unsupported`.
   - **Edge table:** its raised rows (`Concrete+`) now say Height 15, the legacy raise.
