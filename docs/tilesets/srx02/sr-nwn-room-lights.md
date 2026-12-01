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

Plain NWScript cannot change a tile's animation loops: `nwscript.nss` has `SetTileMainLightColor`,
`SetTileSourceLightColor` and `RecomputeStaticLighting`, but no tile loop call. SR_NWN does not use Anvil (its
`NwArea.SetTiles` was the first idea here, written 2026-11-27); a live loop switch needs SR_NWN's own host to set the
tile's third loop in the server's area and send it to the clients in the area. Until that is proven, rooms switch by
their lights alone (below).

**What works in NWScript today, the light switch:**

1. **Remember the lights.** Before the first switch-off, remember each tile's main and source light colours, in
   locals on the switch or the area:
   - `GetTileMainLight1Color`, `GetTileMainLight2Color`, `GetTileSourceLight1Color`, `GetTileSourceLight2Color`;
   - each takes the location at the tile's centre: x = 10·column + 5, y = 10·row + 5.
2. **Set the lights.**
   - Off: `SetTileMainLightColor(tile, TILE_MAIN_LIGHT_COLOR_BLACK, TILE_MAIN_LIGHT_COLOR_BLACK)`, and the same for
     source lights.
   - On: the remembered colours.
3. **Recompute once.** Call `RecomputeStaticLighting(area)` once after all of the room's tiles.

The fittings then keep the look they were painted with: a room painted lit shows lit lamps in the dark. A room meant
to start dark is set in the Toolset (third loop off, black main lights).

**With a host that can set the loop,** the same switch also sets each tile's AnimationLoop3 (0 off, 1 on), keeping its
tile id, orientation, height and other two loops, before the one recompute.

**A room's tiles.** These are the tiles inside its walls: a prefab room is one palette group, and its tiles are the
group's rows × columns from where it was painted. The simplest record is a light switch placeable with locals for the
room's first and last column and row.

## To prove before relying on it

- That the host's loop change shows the switch to players already in the area, without a re-enter or a visible
  rebuild of the tile.
- That the lighting recompute after the switch is quick enough for a light switch, in a room and in a large area.
- Until both hold, the switch is the lights-only one above.
