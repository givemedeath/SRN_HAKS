# srx01: 1 m height step, permanent 10% ramp tiles and 3 m raises

2026-12-07. `srx01` keeps its resref. Its height step (`Transition`) is now **1 m**, so a ramp tile rises 1 m over
10 m: a 10% grade. 260 ramp tiles and 7 groups are added. The Toolset's raise tool lifts ground at most three steps, so
a raise is now **3 m**: the source sets' 15 m cliffs, stairs, raised streets and the fences and walls along them are
rebuilt 3 m high. The old tiles and groups keep their numbers.

## What changed in the set

| | Before | After |
|---|---|---|
| `Transition` | 15 | 1 |
| Tiles | 0–1625 | 0–1625 keep their numbers, then ramps 1626–1885 |
| Groups | 0–212 | 0–212 keep their numbers, then ramp groups 213–219 |
| Raised tiles (18) | one 15 m step, source models | 3 steps (3 m), rebuilt models `srx01_h<tile>` |
| Retired raised tiles (9) | one 15 m step | 15 steps, off the palette |
| Primary rules 600–603 (raised Concrete next to a join) | height 1 | height 3 |
| Edge table, raised rows (`Concrete+`) | Height 1 | Height 3 (16 rows); the cliff edge piece rebuilt as `srx01_hz14_01` |

The set is written by the merge (`tilekit merge`, `docs/tilesets/srx01/merge.json`: `transition`, `heightScale` 3,
`ramps`, `raises`). `dgt04`, `udp1` and `fcx01` keep their own 15 m step and models. The SET keeps CRLF line ends
throughout.

**Tile numbers:** `numbers.json` records each ramp as `["ramp", model]`, after the join tiles. A rerun keeps every
number. A recorded ramp that is no longer built is refused, as joins are.

## 3 m raises

`tilekit raises` rebuilds the raised tiles from `docs/tilesets/srx01/raises.json` into `srn_t_srx01` (ASCII sources in
`sources/srn_t_srx01/`, walkmeshes beside the compiled models). Each point of the source model moves:

- on top of the raise: down 12 m, so a fence, wall, rail or parapet up there keeps its size;
- on the low ground (up to 6 m): where it is, so a fence or wall running up to the cliff keeps its height;
- on a cliff face or a stair: squeezed from 15 m into 3 m. A stair's treads snap to 0.2 m risers, and a face's
  texture keeps its density where it runs with height.

| Tiles | What | At 3 m |
|---|---|---|
| 1–4 | cliffs and cliff corners | a 3 m retaining wall |
| 50, 291, 292 (Stairway) | the stair up a cliff, three tiles | 3 m over 30 m (14% at most, 28% onto the top landing), 0.2 m risers |
| 74, 266 (Street_Raise) | the road up to a raised street | 5% at most |
| 22, 23, 301, 302, 425, 426 | chain and board fences over a cliff | fence below and on top keep their height |
| 293, 294 | brick walls over a cliff | the same |
| 262 | the tall wall (Wall_2) on a cliff | squeezed whole below the top; 9 m above the raise as before |

**Painting:** the Toolset places only tiles whose corners differ by one step, so it cannot paint these 3 m tiles
(2026-12-07; `ramp-validation.md`). Their groups (Stairway, Street_Raise) are off the palette. The game shows and walks
them, so tools that write the area file lay them (SRN_SPRAWLER), or a builder sets the tiles in the area file. The
raise tool never picks them, since it lifts ground one step at a time. In the stock Toolset, raised ground is sloped
ground: the raise tool lifts Concrete one 1 m step and rings it with ramps, up to three steps (user decision,
2026-12-08: sloped ground only for now).

**Retired:** the overpass ends (267, 268), the transit tunnel entrance (277, 278) and the arcology edges, corner and
gates (429–433). A 3 m raise leaves no room under an overpass deck or for a train, and the arcology pieces are 10 m
buildings. They keep their 15 m corners, so the raise tool never lays them, and their groups are off the palette; an
area that lays them still loads.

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


## How heights are kept

| What | Where it is measured | Effect of the change |
|---|---|---|
| A tile | Tile_Height × Transition metres up | ×3 Tile_Height under a 1 m step: a legacy raise becomes 3 m |
| Model geometry, walkmesh, door hooks | the tile's own frame | rebuilt 3 m high with the tile |
| Creatures, placeables, doors, triggers, waypoints, sounds, start point | absolute metres (`.git`, `.ifo`) | not moved: on raised ground they stand 12 m too high per legacy step |
| Area transitions | absolute metres (`.git` triggers and doors) | the same |

So a legacy area keeps its shape when every `Tile_Height` is multiplied by 3. Flat ground at `Tile_Height` 0, the
common case, is unchanged. Raised ground is 3 m up instead of 15 m, and what was placed on it must be moved down by
hand:

```
python -B -m tools.tilekit heights <.are, .mod or folders> --out <folder>
```

The tool never changes the originals. It writes a copy of every area it is given into `--out`: migrated, or as it was
when it is left alone. It also writes `migration-report.json` there. Before writing anything it refuses:

- an `--out` that is an input's own folder;
- two areas with the same file name (their copies would overwrite each other);
- a missing path, or one that is no .are, .mod or folder.

An `--out` folder inside a folder being migrated is skipped, so a second run does not read the first run's copies.
The report has, for each area:

- the heights before and after;
- the legacy raised tiles the area lays;
- `manual`, for an area with raised ground: its objects there need moving (flag 2);
- `review`, for an area laying a retired tile (flag 1), whether migrated or left alone.

The report's `limitations` list the flags that hold for every area.

An area is left alone when any of these holds:

- it lays a ramp (a tile numbered 1626 or above);
- it has a tile 3 or more steps up (a legacy area raised three legacy steps reads so too: migrate it by hand);
- it uses another tileset.

No hand-built area lays the legacy raised features (user, 2026-12-07). The 30 modules the Toolset saved in the srx01
check of 2026-11-24 (archive `srx01-toolset-check-2026-11-24-v1`, 564 areas) lay them only at `Tile_Height` 0.

## Legacy raised tiles, groups and edges (inventory)

| Tile | Model | Corners (now, BL, BR, TL, TR) | Now |
|---|---|---|---|
| 1 | dgt04_a01_01 | 0, 3, 3, 3 | srx01_h0001 |
| 2 | dgt04_a02_01 | 0, 3, 0, 3 | srx01_h0002 |
| 3 | dgt04_a03_01 | 3, 0, 0, 3 | srx01_h0003 |
| 4 | dgt04_a04_01 | 0, 0, 3, 0 | srx01_h0004 |
| 22, 23, 301, 302 | chain fences | 0, 3, 0, 3 | srx01_h0022 … |
| 425, 426 | board fences | 0, 3, 0, 3 | srx01_h0425, srx01_h0426 |
| 262 | dgw01_d36_01 (wall) | 0, 3, 0, 3 | srx01_h0262 |
| 293, 294 | rdt01 walls | 0, 3, 0, 3 | srx01_h0293, srx01_h0294 |
| 50, 291, 292 | Stairway (group 0) | 0, 3, 0, 3 | srx01_h0050, srx01_h0291, srx01_h0292 |
| 74, 266 | Street_Raise (group 7) | 0, 3, 0, 3 | srx01_h0074, srx01_h0266 |
| 267, 268 | overpass ends | 0, 15, 0, 15 | retired |
| 277, 278 | Transit_Tunnel_Entrance (group 18) | 0, 15, 0, 15 | retired, off the palette |
| 429–433 | arcology edges and gates (groups 52–56) | 0, 15, 0, 15 (431: 0, 0, 15, 0) | retired, off the palette |

**Edges:** 16 rows of `srn_2da/srx01_edge.2da` have a raised corner (`Concrete+`); their Height is 3. The row from a
raised corner down to a low one names the rebuilt cliff edge `srx01_hz14_01`.

## Flagged for manual review

1. **Retired tiles in an area** (267, 268, 277, 278, 429–433): they no longer match their neighbours. The report lists
   them under `review`; replace them. Two archived areas lay 430 or 432.
2. **Objects on raised ground** in a migrated area stand 12 m too high per legacy step. The report marks such an area
   `manual`.
3. **Higher ground:** one raise is 3 m. A taller rise is a run of raises, each a cliff or stair over 3 m, or ramps.
   In the Toolset a raise is painted as ramps only; the 3 m cliffs and stairs are laid in the area file.
4. **Ramps on the area's border:** the border's edge pieces are laid level at the tile's height, so beside a ramp's
   raised side a wedge of sky shows under the edge (NWN:EE, 2026-12-07, `ramp-validation.md`). Keep ramps one tile in
   from the border; the catalog lists it under `unsupported`.
