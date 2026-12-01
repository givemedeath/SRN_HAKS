# Room lights in srx02: instructions for SR_NWN

Release C (2026-11-27, user: "script driven switching is probably best for interiors"). This is for whoever writes
the room light switch in SR_NWN. Nothing here is wired in SR_NWN yet, and the live switch has not been tried in the
client.

## What the tiles do

- Every light fitting of the interior families, and of the prefab rooms, has two looks:
  - an unlit copy, which stands in place;
  - the lit fitting, which rests 60 m under the tile.
- The tile's **third animation loop** (`animloop03`) lifts the lit fitting home and parks the unlit copy.
  - The fitting is lit while the tile's AnimLoop3 is on.
  - It is unlit while AnimLoop3 is off.
- The fittings switched are listed in `docs/tilesets/srx02/lights.json`.
  - These are room lamps and ceiling panels: the office's glow-map ceiling, the facility's lights and strips, Modern
    Interior's lamps, and the prefab rooms' lamps.
  - Screens, jukeboxes and devices stay lit; their glow lights nothing anyway.
  - Built by `tilekit roomlights`, the rooms build and the merge.
- The set file has AnimLoop3=1 for every switched tile, so a newly painted room is lit.
  - In the Toolset a builder can turn a tile's third loop off in the area to make a room that starts dark.
- A fitting's glow lights nothing. A room's light comes from its tiles' **main lights** (MainLight1/2 in the set file,
  coloured per tile in the area). Switching a room means switching both: the loop for the look, and the main lights
  for the light.

## Switching a room live

SR_NWN does not use Anvil; it uses NWNX directly (user, 2026-12-01). Anvil's `NwArea.SetTiles`, the first idea here,
has a counterpart in plain NWScript, the game's own `SetTileJson` (`nwscript.nss` of the installed game, read
2026-12-01; the 2026-11-27 finding that NWScript had no tile loop call was wrong). Use it:

- `SetTileJson(oArea, jTiles, SETTILE_FLAG_RECOMPUTE_LIGHTING)` changes several tiles at once and "will also update the
  tiles for all players in the area". Each object of `jTiles` takes `index` (row · width + column), `tileid`,
  `orientation`, `height` and `animloop3` (1 on, 0 off). `animloop1` and `animloop2` left out keep their current
  value; `tileid`, `orientation` and `height` left out become 0, so give each its own from `GetTileID`,
  `GetTileOrientation` and `GetTileHeight` at the tile's centre.
- `SetTileAnimationLoops(locTile, b1, b2, b3)` sets one tile's three loops, but the game has no call to read a loop, so
  the other two would need NWNX's `NWNX_Area_GetTileAnimationLoop`.
- Not `NWNX_Area_SetTileAnimationLoop`: its own note says clients must re-enter the area to see it.

The switch, in order:

1. **Remember the lights.** Before the first switch-off, remember each tile's main and source light colours, in
   locals on the switch or the area:
   - `GetTileMainLight1Color`, `GetTileMainLight2Color`, `GetTileSourceLight1Color`, `GetTileSourceLight2Color`;
   - these, and `SetTileMainLightColor` and `SetTileSourceLightColor`, take the tile's grid coordinate as the
     location's vector: x = column, y = row (`nwscript.nss`); `GetTileID`, `GetTileOrientation` and `GetTileHeight`
     take a world position, the tile's centre: x = 10·column + 5, y = 10·row + 5.
2. **Set the lights.**
   - Off: `SetTileMainLightColor(tile, TILE_MAIN_LIGHT_COLOR_BLACK, TILE_MAIN_LIGHT_COLOR_BLACK)`, and the same for
     source lights.
   - On: the remembered colours.
3. **Set the loop and recompute.** One `SetTileJson` over the room's tiles with `animloop3` 0 or 1 and
   `SETTILE_FLAG_RECOMPUTE_LIGHTING`, after the lights, so the one recompute takes both.

A room meant to start dark is set in the Toolset (third loop off, black main lights).

**A room's tiles.** These are the tiles inside its walls: a prefab room is one palette group, and its tiles are the
group's rows × columns from where it was painted. The simplest record is a light switch placeable with locals for the
room's first and last column and row.

## To prove before relying on it

- That `SetTileJson` with only `animloop3` changed shows the switch to players already in the area, without a
  re-enter or a visible rebuild of the tile.
- That `GetTileID`, `GetTileOrientation` and `GetTileHeight` take the tile's centre in metres, as written above
  (`nwscript.nss` says only "the tile at location locTile"); if they take the grid coordinate, as the light calls do,
  use that.
- That `SetTileJson` keeps the tiles' light colours. If it puts back the set file's, set the lights after it instead
  and call `RecomputeStaticLighting(area)` once.
- That the lighting recompute after the switch is quick enough for a light switch, in a room and in a large area.
- If either fails, the switch sets the lights only, and the fittings keep the look they were painted with.
