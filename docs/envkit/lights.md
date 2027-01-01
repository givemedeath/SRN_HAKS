# Putting envkit lights out by script

Every model `tools/envkit` makes with lit parts (a sign, a screen, a shop window) ships with what a script needs
to put those lights out and bring them back. This page is the standard those files follow and how to use them
from NWScript. It is written for the projects that script against these packs (SR_NWN, SRN_NWN).

## What ships with a lit model

For a model whose material is `<name>`:

| Resource | What it is |
| --- | --- |
| `<name>.mtr` | the model's material, with its glow map in slot 5 |
| `<name>_i.dds` | the glow map: the model's own colour where it is lit, black elsewhere |
| `<name>_o.mtr` | the lights-out material: the same maps without the glow map |
| `<name>_o.dds` | a 16-pixel black texture; it gives `<name>_o` a texture of its own name, and stands in for the glow map |
| `<name>_h.mtr`, `.dds`, `.txi` | the halo, where the model has one: the light drawn round a sign, added to what is behind it |
| `ek_off.mtr`, `.dds`, `.txi` | the dark halo: one black additive sheet shared by every model, in `srn_envprop` only, which a module loads with `srn_envbuild` |

`<name>` is the model's own name for a placeable (`ek_ss_vending`). For a tile group it is the name the tiles
share, without the `_t00` that numbers them (`ek_ss_shack`). A group made of several models (a building in
pieces, a yard's fence and booth placed with it) has a material for each: its own, and `<group>p1`, `<group>p2`
and so on for the models placed in it, each with its own set of these files where it is lit.

A large building's picture is cut into several files (since 2027-01-01), so its model shows several materials: `<name>`, and
`<name>q2`, `<name>q3` and so on for the other pieces. Each piece with something lit on it has its own set of these files; the
halo is the first's. This holds for placeables as well as tile groups.

The files are in the model's pack: `srn_envprop` for placeables (`srn_envbuild` for buildings since 2026-12-30), `srn_t_common` for tile groups. A model with
no lit parts has none of them.

## Which models have lights

`docs/additions/catalog.json` says so. The entry of a lit placeable or tile group has a `lights` object with the
names to use:

```json
"lights": {"lit": "ek_ss_vending", "out": "ek_ss_vending_o", "glow": "ek_ss_vending_i", "halo": "ek_ss_vending_h", "dark": "ek_off"}
```

`halo` and `dark` are absent for a model without a halo. A group or placeable with more than one lit material has a list of
these objects, one for each, and a blackout of it swaps each: a script reads `lights` as one object or as a list. Repository verification holds the catalog and the packs
together: a model with a glow map and no `lights`, or `lights` whose files are missing, fails it.

## One object: `ReplaceObjectTexture`

For one placed object, leaving every other copy of the model lit:

```c
// Puts the lights of one envkit placeable out, or back on. sName is its `lit` name, its model's (call once for each where
// `lights` is a list); bHalo whether that one has a halo.
void EkLights(object oThing, string sName, int bOn, int bHalo = TRUE)
{
    ReplaceObjectTexture(oThing, sName, bOn ? "" : sName + "_o");
    if (bHalo) ReplaceObjectTexture(oThing, sName + "_h", bOn ? "" : "ek_off");
}
```

- The object must not be static. A static placeable is scenery no script can reach. The blueprints of lit models,
  and of those with a fire or a cast light, are made not static for this reason; a builder who ticks Static on one
  gives up this call for it. (Four desks of the furnishings had kept static blueprints from before they were lit,
  and were made again on 2026-12-18; `envkit packed` holds a blueprint to its game set in this since.)
- It does not work on tiles: a tile is not an object.
- The replacement has to be a material, which is why `<name>_o` exists. Replacing the glow map by its own name
  with this call changes nothing.

## Light cast round a placeable

A glow map lights only the model's own faces. A placeable whose game set gives it a `light` (`{"colour": <row of
lightcolor.2da>, "at": [x, y, z]}`, metres from the object's origin) also lights the ground and characters round it,
as a lamp post does. The light is a node of the model, `<name>_l0`, at that place and in that colour, and the model
has four animations that switch it: `on`, `off2on`, `on2off` and `off`. Its row of `placeables.2da` names no light
(`LightColor` is `****`). The catalog entry of such a model says so:

```json
"cast": "ek_rf_light_l0"
```

Put the cast light out, and back on, with the model's animation, and the lit faces with `EkLights` above:

```c
AssignCommand(oThing, PlayAnimation(bOn ? ANIMATION_PLACEABLE_ACTIVATE : ANIMATION_PLACEABLE_DEACTIVATE));
```

- `SetPlaceableIllumination` does not reach it, and does nothing for these models: it switches a light a row names,
  and their rows name none. A script written for the earlier standard (below) must change to the call above.
- The object must not be static for a script to switch it. A static copy still casts its light, and the light turns
  with it however it is placed, so a prop no script will switch may be made static.
- The game draws no flare at the light.
- A model holds one light, at one lamp of the prop; its other lamps only glow. (A model with two nodes works, as
  told below; the game sets state one.)

Sixty-three models cast a light (2026-12-17): the rail yard's light tower, the Chop Shop clinic's surgical light, the
Iron Sight Arms gunsmith bench and shooting booths, the Ares Depot watch booth, vehicle gate and drone dock, the
Saeder-Krupp security booth, eight lamp-bar signs, and the desks, benches and booths of the later sheets. Every
catalog entry with `cast` is one.

The light's colour is its row of the game's `lightcolor.2da` with its brightest part at 1, its multiplier that
brightest part (0.6 for DimWhite, 2 for BrightWhite), and its radius 12. Those were measured in the client by night
against the light a row casts, a copy of the check-in desk lit each way side by side (2026-12-17): for DimWhite the
ground lit above three levels of brightness came to 0.17, 0.059 and 0.022 of the view from the node and 0.18, 0.067
and 0.024 from the row's light with its flare in view; for BrightWhite 0.29, 0.12 and 0.019 against 0.27, 0.12 and
0.030. A radius of 5 or 8 lit about half as much ground. The copy with the node was put out and lit again by the
call above in both runs, from a model compiled by the pinned compiler.

### Why a node, and what the rows did before

Until 2026-12-17 the light was named in the model's row of `placeables.2da` (`LightColor`, `LightOffsetX`, `Y`, `Z`)
and switched with `SetPlaceableIllumination(oThing, bOn); RecomputeStaticLighting(GetArea(oThing));`. Two things
were wrong with that. The game draws a star-shaped flare where such a light stands. And a static placeable casts
it from where the offset lies unturned: the check-in desk placed static and turned half round had its flare and its
pool of light over the far end of the desk from its lamp, while the copy beside it placed not static had them at
the lamp (client, 2026-12-16, a static and a not static copy side by side at bearing π, and a quarter round). A
light node lights on a static copy and on one that is not, turns with both, and has no flare (same day, with the
node 2.5 m off the model's middle to tell). The user chose the node for every light-casting prop on 2026-12-17.

`envkit game` writes the node for a model converted now. `envkit relight` gave it to the sixty-three models already
in the pack without their sources: each compiled model decompiled, given the node and the animations, compiled
again and read back, and refused unless every mesh came out with the triangles, the picture and the settings it
had. It also cleared the rows' lights and wrote `cast` into the catalog. `envkit packed` holds the three together:
a row of the kit that names a light, a model without its node, or an entry without `cast` is reported.

Checked in the client on 2026-12-17 by night, from the pack's files after `envkit relight`: the light tower, the
Ares watch booth, a lamp-bar sign and the burn barrel lit the ground, went dark with the call above (the barrel's
flames with its light) and came back; a static copy of the light tower turned half round and a static surgical
light turned a quarter round kept their light at their lamps, and no flare was drawn at any. `envkit check lights`
on the furnishings set showed the same of its five: lit, out and on again.

Two more things were tried the same night (user: "test these"; fixture ntwa), in a module of two areas:

- **A light put out while nobody is there stays out for whoever comes in.** With the player sent to a second area,
  the call above put out the check-in desk's light in the first (the module's log has the player in the second area
  at that moment); sent back, the player found the desk dark and its ground unlit, and the call lit it again. So a
  script need not put a light out again when a player enters. This was one player leaving and coming back, for whom
  the client loads the area afresh, not a second player joining.
- **A model may hold more than one light node.** A copy of the desk with two nodes, 2.5 m to either side, each keyed
  in the four animations, lit the ground on both sides; one call put both out and one brought both back. A game set
  still states one `light` for a prop, so no shipped model has two: this is what a later change to the sets could
  rely on.

## A fire

A placeable whose game set states a `fire` (the Ghost Riders burn barrel `ek_gr_fire`) has flames the game draws,
and the model has the four animations the stock flame has, so a script puts the fire out and lights it as it does
a brazier:

```c
AssignCommand(oThing, PlayAnimation(bOn ? ANIMATION_PLACEABLE_ACTIVATE : ANIMATION_PLACEABLE_DEACTIVATE));
```

The same animations key the barrel's cast light, a node of its model as above, so the one call puts out the flames
and the light together.

- Such a model has no lit parts, no `<name>_o` and no `lights` in the catalog: there is nothing to swap. With a
  glow map as well, a script that swapped the lights-out material in and played the animation in one go left the
  flame burning, though each call alone did its work, so a game set with both is refused.
- Its bed of embers (`<name>_e`) is a picture of its own that glows at every hour and is left glowing when the
  fire is out, as embers are. The ember barrel `ek_gr_embers` is the same model with no fire and no light.
- The object must not be static, as above.

Checked in the client on 2026-11-16 by night, from the converted files: the barrel burning and the ground lit
orange, both gone with the calls then in use and the embers still glowing, and back again; then from the pack's files
with `envkit check lights`, which stands a model with a fire among the lit props. Checked again on 2026-12-17 with
its light a node and the one call above.

## Everything a player sees: `SetTextureOverride`

For tiles, for static scenery, or for a blackout of every copy at once:

```c
// Puts out, or back on, the lights of every copy of an envkit model that oPC sees: tiles and static
// placeables as well as the rest. OBJECT_INVALID as oPC means every player then in the game.
void EkBlackout(string sName, int bOn, object oPC = OBJECT_INVALID, int bHalo = TRUE)
{
    SetTextureOverride(sName + "_i", bOn ? "" : sName + "_o", oPC);
    if (bHalo) SetTextureOverride(sName + "_h", bOn ? "" : "ek_off", oPC);
}
```

- This call swaps textures by name and knows nothing of materials, so it overrides the glow map and the halo
  sheet with dark textures. Do not override `<name>` itself with `<name>_o` here: the whole model is then drawn
  in that 16-pixel black.
- It is per player, not per object or per area: every copy of the model that player sees goes dark, wherever it
  stands. For one building among several of the same model there is no call; use a different model.
- The game's script header says `OBJECT_INVALID` applies the override to all active players, so one who joins
  afterwards is not covered: apply it again when a player enters.
- An override outlasts an area change: a player who leaves the area and comes back finds the lights still out,
  until a script puts them on again. This holds for both forms, one player and `OBJECT_INVALID`.

## Tiles by day and night

A tile's halo is already tied to the hour: the game plays the tile's `day` and `night` animations, which fade
the halo sheets out by day and in by night. The glow map itself shows at every hour. A script is only needed to
put the lights out against that, as in a power cut.

## What was checked, and how

In the game client on 2026-11-11, from the files in the packs, at night:

- `ReplaceObjectTexture` on the three lit Stuffer Shack placeables, not static: lights out, and on again.
- `ReplaceObjectTexture` on two vending machines side by side, one static and one not: the one that was not
  static went dark and the static one stayed lit, though `GetObjectByTag` found both.
- `SetTextureOverride` for one player, on the Stuffer Shack tile group and on a static vending machine beside it:
  glow and halo out with the rest of each model unchanged, and on again.
- `SetTextureOverride` for every player (`OBJECT_INVALID`), on the tile group: the same.
- `SetTextureOverride` of the tile's material name with its lights-out material: the building drew black.
- `SetTextureOverride` on the tile group, for one player and then for every player, with the player sent to a
  second area and back: the lights were still out on return, and came on again when the override was cleared.

## For those who make models

Nothing is done by hand. `tools/envkit` writes the whole set for any model whose game set names `lit` parts
(`convert.skin`), `envkit placeables` and `envkit install` copy it into the packs and write `lights` into the
catalog, and `ek_off` goes into `srn_envprop` whichever command meets it first. `convert.lights_script` and
`convert.blackout_script` write the same calls as the functions above, for test fixtures. A `light` in a game set is
written as the model's light node by `envkit game` (`convert.light_lines`), and `envkit placeables` gives its row no
light and its catalog entry `cast`.
