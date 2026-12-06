# Tilekit's working tools

The commands a restyle uses beside `inventory`, `material`, `detail` and `apply`. They came out of the Modern Exterior
restyle (dgt04), whose specs are in `docs/tilesets/dgt04/`. Run each as `python -B -m tools.tilekit <command>`; `--help`
lists its arguments. They read a tile's ASCII source where the pack ships a compiled model.

| Command | What it does | dgt04 stage |
| --- | --- | --- |
| `repair` | Reports broken animation blocks; `--write` puts the ASCII sources right (then run `compile`) | Release 2, compiled models |
| `propose` | Proposes a family's kit pieces from a family spec, each tile checked by `detail` | Batches 1 to 5 |
| `openings` | Measures the doorway at every door hook; lists faces drawn with black materials | Universal door set, glass |
| `family-review` | Captures tiles apart, painted blocks, streets, whole towers or door hooks in the client | Every batch review |
| `perf` | Frame rates and load times over a family review spec's areas | Release 2, stage 0 baseline |
| `rank` | Building tiles by how plain their own geometry is | Remesh and crown candidates |
| `shared` | Models outside the tileset that name its restyled textures | Release 1, shared textures |
| `placements` | Wall pieces of applied specs that run into their tile's own geometry | Batches 2 to 4, after the new guard |
| `sketch` | Tile models drawn from the top, front and side, without the game | Crowns, doors |
| `rooms` | Rooms of a merged interior set, unfurnished and furnished, as tiles of their own (srx02; `tools/tilekit/rooms.py` has the spec, `walls.py` the rooms drawn here, `ceilings.py` their lamps and beams; a new piece's front goes into `fronts.json` after it is looked at, and `budgets.json` gives a piece fewer triangles than `rooms.MOST` (2,500; a small piece set many times over) or more, up to `rooms.MORE` (10,000; a detailed one that breaks up when reduced); a room's tile draws at most `rooms.FACES` (49,600) triangles); a spec's `effects` are emitters (`effects.py`: candle flame, fire, embers, motes, glimmer); every doorway drawn 2 m wide or less gets a generic door hook, and a piece rests on furniture, hangs on its wall or hangs from the ceiling) | srx02, stage 5 |
| `door_names` | `python -B -m tools.tilekit.door_names`: names each door of the Toolset's appearance list, "<category>: <door>", from `docs/tilesets/doors/names.json` (TLK strings and the `genericdoors.2da` Name column) | srx02, doors |
| `props` | Every kit piece rendered in Blender (four threads), by day and night | Kit rework |
| `walk` | Sends a Human and a Troll across tiles' suspect floor edges, both ways, and lists the routes that bend or stop short | Walkmesh repairs (srx01, srx02) |

## Specs

- **Family spec** (`propose`): described in `tools/tilekit/family.py`. dgt04's are `family-slums.json`,
  `family-highrise.json`, `family-batch3.json`, `family-batch4.json` and `family-streets.json`. The proposal is a start:
  the committed `detail-*.json` have hand changes made after it. A tile that already has kit pieces in the repository is
  refused, so a proposal for an applied batch starts from a copy of the packs before it.
- **Family review spec** (`family-review`, `perf`): described in `tools/tilekit/family_review.py`. Examples:
  `family-review.json` and, for `perf`, `family-perf.json` (the stage 0 areas). Files a spec names are looked for beside it.
- **Openings file**: what `openings --out` writes; a `doors` layout reads it.

## Client runs

- `family-review` and `review` limit the frame rate (60 in front, 30 behind), turn keyholing off and lay areas with
  `FogClipDist` 9999. They wait for another client to close.
- At most 24 views are taken, evenly through those asked for; `--views` names them, `--most` or `--all` takes more. The
  labels left out are told.
- A `review` grid or shared tileset lays a tile of a group with its whole group, as the Toolset does: a group's model
  can reach over its other tiles' cells (the udp1 hospital's lot spans twelve), and a plain tile laid there instead
  draws its ground through it, which looks like flicker. A row widens to its widest group. A grid too large for one area
  goes on in `tkg2…`, a shared tileset's in `tk<set>2…`. Each band holds tiles or groups of one height, so each has plain ground on both sides, and a view
  ends where a group would cross its edge. A grid lays every group, also one whose tiles all belong to others.
- A block's `groups` names a group by `name`; where the set gives several groups one name (tbx78's three `room2x1`),
  the review refuses the name and the spec gives `section` (`GROUP11`) instead.
- Interiors: a `review` block's `eye` takes views from inside a room at eye level (1.7 m, level or tilted up), so
  ceilings are seen. A view from above shows the top of a ceiling.
- `perf` sets every limiter to one cap (200 at most) with vsync off, and refuses to start while a client is running.
  Read the rates off `counters.png`; a rate at the cap means at least that. Load times are in `perf.json`.
- `--no-run` (`family-review`) builds the module only.
- `walk` holds every limiter at 200, seen or not, so the walkers keep time.

## Walking a walkmesh repair

`walk` finds the crossings on the tiles' `.wok` files: across each edge `test_floor_edges` would flag, and with `--sides`
over each side into a tile of the set whose floor is level there. It lays each tile twice in one area, sends the
walkers there and judges every crossing from their logged positions: bent when the route strays more than 0.15 m from
the straight line, short when the walker stops more than 0.15 m from its goal. Exit 1 when any is.

1. Before the repair, build the packs and walk the tiles, keeping the plan: `walk --tileset udp1 --tiles udp1_a16_01
   --sides --plan <folder>/plan.json --game <install> --built output --out <folder>/before --name walkbefore`. A faulty
   `.wok` can be walked from an overlay folder instead of the packs (`--overlay`).
2. Repair, rebuild the packs and walk the same plan again: `walk --tileset udp1 --plan <folder>/plan.json ... --out
   <folder>/after --name walkafter`. The repaired edges are no longer flagged, so the plan made before is the one to walk.
3. Compare `bent`, `short` and `missing` in the two `walk.json` files. The routes, the module and the client log stay
   in `--out`; record the counts in `docs/tilesets/walkmesh-repairs.md`.

A walker that the game did not make as asked (`unmade`) or a leg it never reached (`missing`) is a failed walk, not a
straight one: look at the tile in the captures before trusting the counts.
