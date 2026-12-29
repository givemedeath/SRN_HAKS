# Names and blueprints of the imported placeables

An imported row of `srn_2da/placeables.2da` came with its author's label and no blueprint. `library.json` says, for
each row that has been named, what it is called, the palette category it stands in and the blueprint a builder paints
it with. `categories.json` is the category tree (user, 2026-11-25: names, blueprints and a better arrangement than the
Modern Mod's). `python -B -m tools.envkit library --game <game folder>` writes

- the label of the row, `[mdrn]` (or the entry's `prefix`) and the name
- `srn_placeable/<blueprint>.utp`: scenery, static, not usable, as an envkit blueprint is
- `srn_placeable/placeablepalstd.itp`: the game's own palette, envkit's blueprints and these

A row's number and model never change. Change a name or a category in `library.json` and run the command again. A row
imported later is named by adding an entry. `library-written.json` lists the blueprints the command last wrote: remove
an entry and the next run deletes its `.utp` from `srn_placeable` (the row and its label stay, as placed objects name
the row). `srn_placeable` holds the library's blueprints only: the pack test fails while the list and the library
disagree, and on any `.utp` there that no entry names.

## Where the names come from

`library.json` holds 4,067 entries in total: 4,007 `[mdrn]` rows plus 60 `[lpat]` rows. It held 4,226 `[mdrn]` rows until
219 were taken out (Props taken out, below), and the counts that follow are of those. Some 3,420 of the 4,226 `[mdrn]`
names are those of the blueprints in the d20 Modern update module (`_mdrn_pl_*.utp`, its palette
categories used as a hint only), with spelling put right and names that stood twice numbered. A picture sheet of 112
rows taken at random matched their names, and so did the 400 or so pieces looked at for the srx02 rooms. The rest were
looked at and named here. The 745 `[mdrn]` rows
with no blueprint in that module were named from their labels and from a picture of each piece (user, 2026-11-25), so every
`[mdrn]` row has a name and a blueprint. 22310 and 22314 share one model: both are the blue dome awning.

A blueprint is named as its model, with `_` for `-`; `mdrn_<row>` where that name is the game's, envkit's or another
row's.

## Props taken out

218 imported pieces (220 rows) that have no place in Shadowrun's 2070 were taken out of the packs (user, 2026-12-29: "they can
stay if they fit the setting ok enough", then "Draft it" for the 173 of the Fallout, Star Wars and film groups, and "Yes to both"
for 45 more found among the rest): starships and space stations, hovering speeders, cars and sleds, giant walkers, characters and
aliens, space-fantasy guns, billboards for films, and pieces that show another world's brand or emblem. `withdrawn.json` lists
each with its rows and why.

- Their rows of `srn_2da/placeables.2da` are blank (`****`) and stay so: no other row moved, and a blank row's number is not given
  to another piece. An area that placed one would show nothing there.
- Their models, walkmeshes and blueprints are gone from `srn_placeable`, and so is each picture and material that no other
  model, material or table of any pack names, from `srn_placeable` and `srn_plc_pbr`. A picture another piece draws stays.
- The import records (`docs/imports/`) and the material lists (`docs/pbr/`, `enlarged.json`, `redraw.json`, `materials.json`) say
  what was done at the time and still name them. A material list run again must leave them out.
- The pack test (`library.wrong`) fails if a withdrawn row is filled or a withdrawn model is back in a placeable pack.

## Walkmeshes changed since the import

A placeable's `.pwk` keeps people out of it, and the engine's own sight test stopped at each one tried that stands up from the
ground. Most imported cars have flat ones, so a runner can shoot over a car. Three junked cars, rows 1225 (`car_sm_r`), 1227
(`car_blk_dmg`) and 6019 (`jr_car_blk_dmg`), had their whole model instead, so nobody could shoot over a wreck 1.3 metres high.
Theirs is now an outline drawn tight round the old walkmesh seen from above, flat on the ground (user, 2026-12-22: "Yes, fix
the wrecks"). It fills the same box to a tenth of a millimetre, and closes the notches the old one left open, so nobody steps
over `car_sm_r`'s loose wheels any more. Models, names and rows are as they were.
`docs/imports/mdrnee_placeable-manifest.json` keeps the hashes of the files as imported.

On the pinned server (8193.37.17) `LineOfSightObject` was blocked past all three before and is clear now, and people sent across
them walk around them. Other vehicles still have walkmeshes that stand up, and have not been tried: the junked 1224, 1226, 1230,
6020, 6021 and 6022, the jeeps 1051 to 1054 and 6041 to 6044, and the flatbeds 20877 to 20880.

## The categories

Nine branches, Shadowrun City (envkit's, with city pieces added), Furniture, Interior, Technology, Containers,
Structure, Vehicles, Weapons and Bodies, Nature. They took the place of Modern Exterior, Interior and Space and
Futuristic Interior and Exterior, whose category numbers (155 to 207) most of them reuse: a module's own blueprint that
named one of those now shows under the new category of that number.

Lady Patricia's 60 alchemy and occult props (rows 22918–22977) are entries too, under Shadowrun Interior > Magic and
Occult (id 234, added 2026-12-01). An entry's `prefix` keeps their `[lpat]` label lead in place of `[mdrn]`. Their
archive hashes, row assignments, and `lpx_` texture-copy provenance are recorded in `docs/placeables/lpat-import.json`.

## Pictures made anew

The rooms draw old placeables at eye level, so the pictures too coarse for that were made anew, first those of the rooms,
then every one a named placeable draws (user, 2026-11-25), and the screens that showed a real desktop, program or maker's
name were redrawn for the 2070s.
- `redraw.json`: what the local Qwen edit model drew, on the layout each picture had (`tilekit redraw --bindings`). A
  `blank` box is filled before the model sees it, so an old screen or logo is not copied. A redraw that came back in other
  colours has `recolour` (the old picture's broad colours), one whose sides no longer met has `join` (`pictures.py`); nine
  whose pattern changed are enlarged instead.
- `materials.json`: the size each goes into its pack at, and the pictures enlarged only (`tilekit enlarge`): atlases of
  small parts, where a redraw would move the parts. `left` says which weak ones stay and why.
- `enlarged.json`: the rest of the weak pictures, enlarged on shared sheets (`tilekit enlarge --sheets`, `sheets.py`), and
  under `left` those that are not touched (a material of the same name, fine enough, made for this project already) and
  why. 83 whose grain the enlargement smoothed away were redrawn instead (user, 2026-11-25: "fix the remaining weak
  ones"); they moved to `redraw.json` and `materials.json`. A picture a tile pack holds under the same name (17: `srn_door`,
  `srn_t_shp02`, `srn_t_udp1`, `srn_t_zsf01`) is the same picture there, so the enlargement goes into each pack that has it
  and the tiles are sharper too; the spec's `packs` lists them.
- `screens.json`: the twenty device pictures with a screen in them, and `screen-pictures.json`: what those screens show,
  each drawn alone by the Qwen model from a blank picture (`tilekit screens --draw`) and laid into its device (`tilekit
  screens`). Screens drawn in code, and device pictures redrawn whole, were tried first and were not good enough.
- `screen-motion.json`: what moves on the lit screens (user: animate all the display screens if possible). `tilekit motion`
  writes a material of the picture's own name beside it, and `srn_screen_fs.shd` moves what the still picture shows: an
  interface's cells and scan bar, a trace's sweep, a broadcast's drift and tears, a map's rings, a menu's chosen row.
  Envkit props move the blue and green light of their illumination map (`srn_screenp_fs.shd`); amber, white and red are lamps.
  One with green lamps beside its screen is listed under `blue`, and its blue light alone moves (the Wuxing cargo scanner).
  Both fragment shaders include the shared helper `srn_placeable/srn_screen.shd`.
  A flipbook of each would not fit the pack. Dark screens (`monitor`, `monitor2`) are off and stay still;
  `udp2_p_tv`, the wall television, was off too until 2026-12-08 (user: "Our displays should all be animated") and
  shows a broadcast now (`screens.json`). A prop whose display is of another colour is listed under `pulsing` and all
  of its light moves (the DJ booth's pink waveform); `tilekit motion` refuses a prop none of whose light would move.
- The game plays a flipbook (`proceduretype cycle` in its TXI) only from a TGA; eight were DDS and stood still, so they are
  TGAs now. Two are television screens, made of eight of the contents (`rooms.flipbook`): `display`, whose televisions
  show it upside down, so each frame is turned over, and `fxpa_screen`. Both play when the placeable is switched on.
- `review.json`: a client review of the changed placeables (`tilekit review`; a group's `state` 4 switches it on).
- They go in as plain DDS pictures under their own names, so every placeable that uses one is changed, not only the rooms.
  A standard DDS holds its bottom row first, as the game reads it: a viewer shows it upside down.

`python -B -m tools.tilekit material --spec docs/placeables/<list>.json --out <folder> --enlarged <folder> --redrawn
<folder> ...` makes them again; `tools/tilekit/texels.py` finds the weak ones.
