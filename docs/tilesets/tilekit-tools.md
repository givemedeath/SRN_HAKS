# Tilekit's commands and modules

All CLI subcommands of `python -B -m tools.tilekit <command>` (`--help` lists each command's arguments). They came out
of the Modern Exterior restyle (dgt04, `docs/tilesets/dgt04/`) and subsequent `srx01`/`srx02` consolidations, and read
a tile's ASCII source in `sources/<pack>/` where the pack ships a compiled model.

## Core and restyle commands (`tools/tilekit/__main__.py`)

| Command | What it does |
| --- | --- |
| `inventory` | Writes a tileset's `inventory.json`, `textures.csv`, and `walkmesh.json` baseline (`--tileset`, `--out`) |
| `walkmesh` | Compares a tileset's walkmeshes against a `walkmesh.json` baseline; exits 1 on any drift |
| `review` | Builds a review module on the built packs (with optional `--overlay`) and captures views in the game client |
| `walk` | Sends a Human and a Troll across tiles' suspect floor edges, both ways, and lists routes that bend or stop short |
| `material` | Builds restyled textures (material files + DDS maps) from a material spec into an overlay folder |
| `enlarge` | Enlarges `doubled` textures in a material spec using the shared ComfyUI upscaling model (`--sheets` packs small pictures) |
| `bake` | Estimates relief (normal maps) for `baked` textures in a material spec using the shared ComfyUI geometry model |
| `screens` | Composites 2070s computer screens into device textures (`--draw` generates screen contents via Qwen) |
| `motion` | Writes animated screen materials from `docs/placeables/screen-motion.json` |
| `redraw` | Redraws textures in a redraw spec via `--codex` or local Qwen (`--bindings`) on their original layout |
| `finish` | Applies recorded finishes from a redraw spec over redrawn pictures for `material --redrawn` |
| `retexture` | Points a tileset's tiles at their own copies of shared textures and sets listed meshes white |
| `lamps` | Moves tile lamps from source lights (drawn as fire) to main lights (`ml1`/`ml2`), and fixes lamp node names |
| `shadows` | Sets `shadow 0` on small trims and flat panels so they stop casting wedge shadows |
| `blink` | Adds blinking indicator lamp panes over fixture lights in model copies |
| `daylight` | Makes lit panes clear by day and full by night (`--materials` writes day materials; `--lights-on` enables tile loops) |
| `ceilings` | Adds ceilings over open-sky interior floors from a ceilings spec |
| `roomlights` | Switches room light fittings via `AnimLoop3` (`--materials` writes unlit materials; `--loops-on` enables `AnimLoop3`) |
| `base` | Copies a base-game tileset into a new pack under a new name (`--minimaps` generates area-map pictures) |
| `unique` | Gives every node in an adopted pack's ASCII sources a unique single-word name (then run `compile`) |
| `apply` | Moves an approved review overlay (materials, maps, and changed models) into the packs (compiling when `--blender`/`--addon` are given) |
| `compile` | Compiles ASCII tile models (`sources/<pack>/`) into packs with NeverBlender (`--adopt` moves a pack's ASCII sources; `--check` verifies hashes) |
| `merge` | Builds a merged `.set`, `.itp` palette, and `_edge.2da` from a merge spec (`--check` verifies against the lock) |
| `joins` | Builds join/adapter tiles where merged families meet (`--check` verifies against the lock; then run `compile`) |
| `ramps` | Builds one-step ramp tiles of a merged set from flat donors (`docs/tilesets/<set>/ramps.json`; `--check` verifies against the lock; then `compile`, `merge`, `ramp-catalog`). srx01: 1 m step, 10% grade (`docs/tilesets/srx01/height-migration.md`) |
| `raises` | Rebuilds a merged set's legacy raised tiles for its lower raise (`docs/tilesets/<set>/raises.json`: srx01's 15 m cliffs, stairs, raised streets, fences and walls at 3 m; `--check` verifies against the lock; then `compile`, `merge`) |
| `ramp-catalog` | Writes the machine-readable ramp catalog (`ramp-catalog.json`: by base tile and BL, BR, TL, TR corner mask; `--check` says whether it is out of date) |
| `heights` | Migrates saved areas of a set whose height step shrank: every `Tile_Height` × scale (srx01: 3), copies and `migration-report.json` into `--out`, originals untouched; flags objects on raised ground and retired tiles |
| `terrain` | Copies building terrains under new names and writes descriptive palette names into an overlay |
| `detail` | Adds kit pieces from a placement spec into tile model copies (cutting blocking roof clutter / obstacles into the walkmesh) |
| `remesh` | Replaces visible meshes of listed tiles with rebuilt ones (`--joins` / `--add` for crowns), keeping walkmesh, hooks, and lamps |
| `count` | Reports faces, rendered mesh nodes, and materials per tile against `--faces`, `--nodes`, `--materials` budgets |
| `doors` | Inventories `srn_door` models (`doors.json`, `doors.csv`): family, kind, faces, textures, table rows, and tile hooks |
| `crown` | Generates tower crown rebuilds (parapet, cornice, set-back screen) for `remesh --joins` |

## Working tools (`tools/tilekit/commands.py` and standalone CLIs)

| Command | What it does | Origin / stage |
| --- | --- | --- |
| `repair` | Reports broken animation blocks; `--write` puts the ASCII sources right (then run `compile`) | Release 2, compiled models |
| `propose` | Proposes a family's kit pieces from a family spec, each tile checked by `detail` | dgt04, batches 1 to 5 |
| `openings` | Measures the doorway at every door hook; lists faces drawn with black materials | Universal door set, glass |
| `family-review` | Captures tiles apart, painted blocks, streets, whole towers or door hooks in the client | Every batch review |
| `perf` | Frame rates and load times over a family review spec's areas | Release 2, stage 0 baseline |
| `rank` | Building tiles by how plain their own geometry is | Remesh and crown candidates |
| `shared` | Models outside the tileset that name its restyled textures | Release 1, shared textures |
| `placements` | Wall pieces of applied specs that run into their tile's own geometry | dgt04, batches 2 to 4 |
| `sketch` | Tile models drawn from the top, front and side, without the game | Crowns, doors |
| `rooms` | Rooms of a merged interior set, unfurnished and furnished, as tiles of their own (srx02; `tools/tilekit/rooms.py` has the spec, `walls.py` the rooms drawn here, `ceilings.py` their lamps and beams; a new piece's front goes into `fronts.json` after it is looked at, and `budgets.json` gives a piece fewer triangles than `rooms.MOST` (2,500; a small piece set many times over) or more, up to `rooms.MORE` (10,000; a detailed one that breaks up when reduced); a room's tile draws at most `rooms.FACES` (49,600) triangles); a spec's `effects` are emitters (`effects.py`: candle flame, fire, embers, motes, glimmer); every doorway drawn 2 m wide or less gets a generic door hook, and a piece rests on furniture, hangs on its wall or hangs from the ceiling) | srx02, stage 5 |
| `door_names` | Standalone CLI (`python -B -m tools.tilekit.door_names`): names each door of the Toolset's appearance list, "<category>: <door>", from `docs/tilesets/doors/names.json` (TLK strings and the `genericdoors.2da` Name column) | srx02, doors |
| `props` | Every kit piece rendered in Blender (four threads), by day and night | Kit rework |

## Supporting modules (`tools/tilekit/`)

- `doorset.py` — generates the ten universal generic doors (`srn_dr_*`) in code and updates `genericdoors.2da`.
- `texels.py` — measures texel density across room tiles to flag overly coarse surfaces.
- `drawn.py` — redraws small atlas textures region by region in code when image-model redraws cannot preserve layout.
- `strip.py` — separates room shell geometry from baked furniture in furnished interior tiles.
- `floors.py` — detects floor walkmesh faults (T-junctions, gaps, doubled/degenerate faces, short sides) walked by `walk`.
- `kit.py` — procedural detail-kit pieces and their shared atlas texture.
- `placer.py` — proposes kit-piece placements from a tile's windows, walkable roofs, and street kerbs.
- `pictures.py` — reads textures from packs and computes picture metrics used across restyle tools.
- `sheets.py` — packs multiple small textures onto sheets for batched ComfyUI upscaling (`enlarge --sheets`).
- `reduce_blender.py` — Blender worker script that decimates prop meshes to target triangle budgets while preserving UVs.
- `props_blender.py` — Blender worker script for offline day/night renders of kit pieces (`props`).
- `client_settings.py` — shared NWN:EE `settings.tml` overrides (frame-rate caps, keyholing off) used by all client runs.
- `geometry.py` — ASCII `.mdl` geometry helpers for adding or rebuilding meshes without disturbing walkmeshes.
- `cuts.py` — cuts blocking roof-clutter and street-obstacle footprints out of walkable `.wok` / `aabb` meshes.
- `merged.py` — resolves merged tilesets (`docs/tilesets/<set>/merge.json`) and their source pack sets.
- `walls.py`, `effects.py`, `family.py`, `audit.py` — procedural room shells, particle emitters, family placement proposals, and restyle audits backing `rooms`, `propose`, `rank`, `shared`, and `placements`.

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
