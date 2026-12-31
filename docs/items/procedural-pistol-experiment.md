# Procedural pistol experiment

Asked for on 2026-12-23 ("Let's try procedurally generating a new pistol with moving parts during firing animation").
One pistol, the "Shrike" (working name, an original design), built from numbers in code, with a slide, barrel, hammer
and trigger that move while it fires, and a spent case that is a real model. The Shrike stays a private build. The
second gun, the Hammerli 620S, is published in `srn_weapon` (see below).

## Result

**The route works.** In the client, on Human male and female, a real attack fires the gun: the slide runs back, the gold
barrel shows, the port opens, the case leaves through it, and the slide closes again. Burst, full auto and the
right-hand gun of the two-pistol clip do the same at their own shot times.

| Checked in the client (2026-12-23, compiled model) | Outcome |
|---|---|
| Real attack with the mapped pistol clip, male and female | slide, flash and case seen in single frames |
| Burst (`fire_pstb`) and full auto (`fire_pstt`), male | the slide cycles shot after shot; cases leave the port |
| Two pistols (`fire_dpst`), female, right hand only | fires and throws its case |
| Shot broken off with the slide back, then a taunt (earlier texture, same motion) | slide is home |
| From about 5 m | the shot reads, the slide's movement hardly does |
| Shot broken off by clearing the actions only | not settled: the test loop went on playing |

The movement lasts an eighth of a second, so in normal play it is a detail for close cameras. The flash stays where it
was fired while the gun kicks up (it is the published guns' flash emitter), and in a fast burst it can hang below the muzzle for a frame.

## Second gun: a catalogue pistol from its picture

After the Shrike's film the user wrote "that looks really good. Can you bring the pistol into visual parity with the
reference image and capture another video?", then "pick an unfinished pistol from the catalog and match that visual".
The brief had kept waiting catalogue designs out of the experiment; this lifts that for one design. The pick is the
**Hammerli 620S** (`sr4-hammerli-620s-bc108e405c`): unmade, with a slide, and drawn exactly side-on. No geometry was
submitted for it and the shared ledger is unchanged.

After its film the user wrote "approve the look, publish it to srn_weapon" (2026-12-23). It is published as
`wbwsl_b_053` with the texture `srbc108e40_053`, the blueprint `srbc108e40_3` and the case model `srn_shell_pst`. The
published model decodes line for line like the filmed one, apart from the texture's name.

`tools/itemkit/procgun_traced.py` holds its outlines in the picture's own pixels, and **the picture itself is the
texture**: each surface reads it at its own place, moved 2.4 mm inward where it turns away from the side. There is no
bake, so shape and texture take under a minute. In the client the side view matches the picture closely in outline,
metal and wear.

- **Size.** 31.5 cm long. Grip midpoint thickness 34.0 mm (standard 34.02) and width 72.5 mm (standard 72.6).
- **Moving parts.** The silver rear section is the slide (37 mm travel); the barrel with the dark breech block follows
  4 mm; the trigger turns. The picture shows no hammer, so there is none. The slide opens a gap behind the front housing
  and the case leaves there. The picture does not say which parts move: this split is my reading of it.
- **Triangles.** 8,894 in four nodes (frame 7,126, slide 656, barrel 920, trigger 192). The grip and the round pins take most.
- **Tone.** Bright metal in the texture is darkened by up to a fifth, because the test area's daylight lifted it that
  much above the picture. Other areas light it differently.
- **Limits.** Both sides show the right side's details, mirrored. Top, front and back are not in the picture: the flat
  top is plain brushed steel and the ends carry the colour of the edge beside them. A picture drawn at an angle cannot
  be used this way.

## How it works

| Piece | Where |
|---|---|
| Shapes, UVs, texture bake, studio pictures (Blender) | `tools/itemkit/procgun_blender.py` |
| The Hammerli's outlines, parts and texture places (Blender) | `tools/itemkit/procgun_traced.py` |
| Native frame, ASCII model, motion keys, case model, icon, grip measure | `tools/itemkit/procgun.py` |
| Client fixture that films a held gun frame by frame | `tools/itemkit/moving_gun_fixture.py` |
| Tests | `tools/itemkit/test_procgun.py` |

- **Motion.** A held gun plays its own clip of the name the body's mapped clip has (`firearm-fx-pilot.md`). The moving
  parts are nodes of their own with position and orientation keys in those clips. Nothing on the body changes.
- **Timing.** Every fire clip's keys follow its own `detonate` times: the slide leaves 8 ms before the flash, is fully
  back 18 ms after it and home at 125 ms. Shots closer than 150 ms use a quicker cycle that is home at 46 ms. The
  hammer falls before the flash and the slide cocks it again. The trigger is held through a burst.
- **Quiet clips are keyed at rest**, so a shot that is broken off closes the slide.
- **Texture.** The colours, edge wear, dirt and lettering are baked from the same code, so a changed dimension needs no
  repainting. The lettering, panel lines and grip stippling are painted, not built.

## The spent case

The user asked for "an actual low poly shell casing model of size appropriate for the size of the gun". The emitter's
`chunkName` names a model, and the client throws that instead of a sprite, as the stock game does with the debris of a
broken chest (`plc_chunk_*`). `srn_shell_pst` has 160 triangles, is 12.4 mm wide (the gun's bore) and 29 mm long.
`sizeStart` 1 shows it at its modelled size.

**The published guns throw their casings from the wrong place.** The casing emitter taken from the old mod has `xSize`
89 and `ySize` 40. That is the rectangle, in centimetres, in which a particle starts at a random place, so a casing can
appear up to 45 cm from the port. The Colt (`wbwsl_b_051`), Ingram (`wbwsl_m_023`) and AK-98 (`wbwxh_t_015`) in
`srn_weapon` have it (read 2026-12-23). The Shrike uses 0 and its case leaves the port. The published guns are not
changed here.

## Measured

| | Shrike | A generated pistol of waves 13 and 14 |
|---|---|---|
| Triangles | 8,520 in five nodes, 36 for the shadow, 160 for the case | about 15,000 in one node |
| Compiled model | 1.0 MB (211 clips) | not measured |
| Texture | one 2048 px picture | one 2048 px picture |
| Geometry submissions | none | from the shared ledger, at most 10 per design |
| Change of a dimension | edit a number, about 3 minutes to bake it | a new submission or a mesh repair |

The first design took far longer than a later one would: the shape code, the bake, the motion keys and the client
fixture were all written for it. That time was not measured.

Grip against `colt-l36-approved-firearm-grip-v1`: midpoint thickness 33.98 mm (standard 34.02), visible width 71.4 mm
(standard 72.6).

## Limits

- Every design needs its own shape code. The slide, barrel, grip and frame functions take dimensions, so a pistol of
  the same family is mostly new numbers, but a revolver or a curved, organic frame is new work.
- The surfaces are clean and flat. A generated mesh carries more incidental detail.
- The gun cannot tell when it is empty, so the slide never locks open.
- Two pistols: the right-hand gun is keyed. The left hand uses separate stand-in parts, which this experiment did not make.
- Slowing a clip slows the parts and not the case: particles run on real time.

## Recreating the published guns

User, 2026-12-23: "We will replace all firearms creation using the new procgen process and will need to recreate all our
existing published guns using it". Counted that day from `approved-weapons-v1.json`: 53 firearms, of which the Hammerli
is done, so **52 to recreate**: 36 on the pistol base item (61) and 16 long guns on the crossbow base item (6). The two
crossbows are not firearms and are left out.

Their pictures, judged by eye on one sheet and not measured:

- 48 are side-on or nearly so and can be traced. Some show a little of the muzzle face and need a check.
- 3 are clearly drawn at an angle and need a side-on picture first: SA Retiarius, Ares S-III Super Squirt, Aztechnology
  Striker.
- The Colt L36 is not in the catalogue handoff; its picture has to be found or made. It also has two finishes.

What does not exist yet:

- **Shotgun clips for real pump guns**: see Long guns.
- **Several guns of one kind.** Each design is still its own outline table and shape code. Straight slide pistols are
  alike enough to share the slide, barrel and trigger code.

The casings that start up to 45 cm from the port go away with each recreated gun.

### Replacing a published gun

`publish.py --replace` puts a package in the place of a published gun. The model, icon and texture change under their
old names. The blueprint stays byte for byte (`procgun package` copies the published one) and so do the hidden parts, so
SR_NWN needs no change. DDS and TXI files of a replaced picture leave with it, and so do its
material (`.mtr`) and the maps only that reads: the game takes them before the new picture (Predator IV, Security 600). The record keeps the old hashes under the
item's `replacements`. The Hammerli was the first, for its chamber. A shared file such as `srn_chrome.tga` changes only when
every published gun that uses it is in the same run. Each package needs a fixture film of its own (`fixture/`).

Replaced on 2026-12-23 ("approve the look, replace all eleven in srn_weapon"): Ares Viper Slivergun, Ares Light Fire 70,
Beretta 101T, Colt Government 2066, Colt Manhunter, Fichetti Executive Action, HK Urban Fighter, Savalette Guardian,
Steyr TMP, Streetline Special, and the Hammerli 620S with the redrawn chrome.

Replaced later on 2026-12-23 ("approve the look, replace all twenty in srn_weapon"): Ares Predator IV, Fichetti
Security 600, Browning Ultra-Power, Ruger Thunderbolt, FN 5-7C, Seco LD-120, Fichetti Tiffani Needler, Morrissey Elan
and Ares Crusader; and nine of the first eleven again, seated higher in the hand (the Beretta 101T and the Savalette
Guardian already sat right and stay). On 2026-12-24 the Needler got its gas puff back ("approve the look, replace the
Needler and push to PR 310").

Replaced on 2026-12-24 ("Approve and replace"): the revolvers Ruger Super Warhawk, Cavalier Deputy, Colt Asp, Taurus
Multi-6 and Nitama NeMax.

Replaced later on 2026-12-24 ("Approve, test overnight"): Ingram Smartgun X, HK MP-5 TX, Ceska Black Scorpion, Remington
Roomsweeper, Yamaha Pulsar, Defiance EX Shocker, Raecor Sting, Walther Palm Pistol and Yamaha Sakura Fubuki. The Ingram
left the effects table of `firearm_fx_pilot.py`; `combat_clip_pilot.BEFORE_CODE` keeps the old one, which the SMG clips
were measured on. Left: three one-hand guns (Colt L36, SA Retiarius, Ares Super Squirt) and 16 long guns, all traced since
(see Long guns), none replaced.

### Long guns

`procgun.model` takes a top part of the crossbow class (`t_017`), its hidden parts, the rifle clips `fire_rfl`, `fire_rfla`,
`fire_rflb` and `fire_rflt`, the shotgun clip `fire_sg`, and rifle and shotgun cases. The guns are in
`tools/itemkit/traced_long.py`. Their lengths are the published guns', found by laying the picture over the model's side
outline. `traced_pistols.hold` measures how far the fore-end misses the left palm; past 14 mm the build stops unless the
entry says in `held` what the hand holds instead (the AS-7's drum, the Uzi IV's barrel, the Striker's tube).

- **Pump guns** (`pumpStroke`: Remington 990, Defiance T-250). The fore-end, part `pump`, goes with the left hand of
  `fire_sg`: forward at the shot, back at .90 of the clip, when the hull flies. That clip was solved on the AK-98 at first; since
  body contract 1.12.0-rc.3 it is solved on these fore-ends (`PUMP_HOLD`, see "Pump clips"). The Roomsweeper is a pump gun too
  (user, 2026-12-24) and has clips of its own.
- **What a gun fires** (`fires`): flash and case, `flash only`, `gas`, `shock`, `jet` (Super Squirt: splashes and streams of
  droplets while it fires), `rocket` (Striker: fire at the mouth and out of the back, smoke behind; `breech` is the
  column of its back end), `laser` (Ares Redline: a red beam and a glow at the mouth) or `wave` (Fichetti Pain Inducer: pale
  rings that widen as they leave). The numbers are read from the published models; no published gun was a laser or a
  microwave weapon, so those two are our own.
- **Pictures.** A picture drawn at an angle gives a warped side. Seven published guns and six of the catalogue have a
  clean side drawn by the local Qwen edit model from the published model's flat side view and the catalogue picture (user, 2026-12-24:
  "these look a bit warped", "you can use local Qwen for redraws"). The Striker's drawing had no trigger; one is painted in.
  The Ares Redline is shown at an angle only: its side face is warped flat by four points of the slide, and the front face
  that the turned picture shows is cut away.

Mistakes found in the first builds, each with a test: a hollow that cuts through a sloped edge (Remington 990), a slide's
hollow that comes out of its top where that falls away before the muzzle (Colt L36, `traced_pistols.dip`), and a white line round some
catalogue pictures that showed on the gun (`procgun.rim`).

### The bright chamber

User, 2026-12-23: "Add chrome accents inside the chamber that become exposed during firing or something along those lines
to make it more apparent at game distance too". The open slide used to show a dark gap. A traced gun now names `chrome`
bars that lie inside the closed slide's hollow; `procgun.model` makes them one node with the shared picture `srn_chrome`
that lights itself (`SHINE`). After a lone shot the slide stays open until .11 s and is home at .19 s, before .045 and
.125 s; bursts and full auto keep their timing. Compared in the client from 5 m: painted chrome alone showed, lighting
itself made it clearer, the longer opening helped most. Check for every gun that nothing bright shows at rest.

The first picture was mostly light and glowed at .55, so in daylight it came out as white paint (user, 2026-12-23: "the
chrome parts look white"). Metal reads by contrast: the picture is now steel grey with a dark horizon and one thin bright
streak, the glow is .35, and top faces show the picture's upper half instead of its lightest band. Filmed beside it: a
glow of .15 looked much the same, and a reflection map (`envmaptexture`) put green patches on the metal.

### Recreating a published pistol

`tools/itemkit/traced_pistols.py` holds the guns: for each, rough areas over its catalogue picture that only separate
the slide from the frame, the grip, the guard and so on. The outer edge is the picture's own. The size, the place in the
hand and the thicknesses are measured on the published gun, so the new one replaces it at the same size with a level bore.

    python -m tools.itemkit.traced_pistols GUN PICTURE MASK OUT [--left]     (diffuse.png and trace.json)
    blender -b --python-exit-code 1 --python tools/itemkit/procgun_traced.py -- OUT [POSE:VIEW ...]

- `hand` is not simply the published gun's place. The first eleven kept it and several rode so low that the male thumb
  covered the slide (user, 2026-12-23: "are they sitting too low in the male hands?"). One place serves both Human
  bodies, and the male thumb web reaches 87 mm over the hand's origin, the female 64. `seat` measures the frame tail's
  underside; it must lie 73 to 82 mm up (Beretta 101T, Savalette Guardian and Predator IV already did). To raise a gun,
  move `hand` down along the grip's own axis, so the grip stays centred in the palm. The tracer refuses other seats.
- A slide with an ejection port moves over a barrel hood that stays; one that ends at a fixed front opens a gap there.
  A gun whose picture shows no port (Light Fire 70) gets one along its own lines, closed at rest by the same picture.
- Behind the port and under the slide's nose the barrel is bright. The worker prints `CHROME SEEN`: the share of the
  bright surface nothing covers, seen from all round, with the slide closed and open. Closed it must be near nothing.
- A picture up to .80 times as high as it is long fits on the texture sheet over the plain squares. A gun drawn off the
  level is turned first (Browning Ultra-Power, 2.6 degrees), picture and mask alike.
- `extras` stay with the frame; one named `slide ...` moves with the slide (the Security 600's rod). A knob drawn on a
  sight moves with that sight.
- Where the slide reaches lower than its chamber, give `floorRow`, or the dark floor hangs into the trigger guard. Where
  it uncovers a gap between two slanted edges, a chrome rail fills it (`under`, Morrissey Elan). `reach` lets the frame's
  plates run further under a grip whose slanted top leaves pinholes.
- Look at what the published gun fires before replacing it. `'fires': 'gas'` gives the pale puff of the Fichetti Tiffani
  Needler, with no flash and no cases; without it a gun gets the flash and throws `srn_shell_pst`. The published
  Morrissey Elan threw none because its picture shows no port; the recreated one has a port, and throws them.
- `'fires': 'flash only'` gives the flash and throws no case, as the published revolvers do.
- Trace the outer hammer as a part only where the picture shows one; the closing slide pushes it down and back.

### Revolvers

A gun with a `cylinder` in `traced_pistols.py` goes through `procgun_traced.revolver` instead: a frame with a window, in it a
round (or six-sided, Nitama NeMax) cylinder with flutes, chambers, bullets and case heads. All six sixths of the cylinder
read the same piece of the picture, so it looks the same after a sixth of a turn. That is what lets it jump back to 0
after each shot instead of adding up turns over a clip.

- The hammer goes back before a shot and falls on it. After the shot it comes back while the cylinder turns by one
  chamber: over .22 s after a lone shot, so it can be seen, and between the shots of a burst.
- The chrome is six ribs fixed under the lands. At rest the lands cover them (`CHROME SEEN` closed 0); the turning
  cylinder carries its flutes over them and they shine through.
- A revolver has no slide or frame tail. `tail` is the hump at the top of the grip's back; it goes 73 to 82 mm over the hand's origin.
- `root` is the part of the hammer that the frame hides, down to its pin; without it a cocked hammer floats.
- Where the picture lights one land more than the next, a `face` with a 1 or -1 mirrors half of it, or a line shows between the sixths.

### Guns whose housing stands still

A gun with `areas` in `traced_pistols.py` has no slide with a barrel under it: machine pistols, a pump shotgun, tasers,
bundled barrels. `traced_pistols.standing` cuts the picture into its `areas`, each a plate of its own thickness on the
`frame` or on the part that moves (`slide`), and what is left is the `body`. `procgun_traced.housed` builds them.

- What moves: the cocking strap (Ingram), the bolt in its window (MP-5, Scorpion), the pump and the bolt (Roomsweeper),
  the rear slide (Palm Pistol), the barrel sleeves (Sting, Fubuki). A negative `stroke` moves forward: the tasers' noses.
- `rods` are steel rods inside the housing that come out with a nose moving forward (Protector). The picture shows none.
- `hollows` make room for a moving part, `windows` open the body behind one that lies `over` it, and `chrome` is what it
  uncovers. A hollow under a `slope` needs its corners cut as far as the slope goes in, or it comes through the side.
- A pair of half thicknesses makes two side plates, for a wire stock on both sides. `whole` keeps such a wire in one
  piece where it passes the barrel.
- `pitch` turns the gun muzzle-down in the hand. The machine pistols are fired from the hip with the hand some 10 degrees
  higher than a pistol's; without it they shoot upwards. It also rakes an upright grip to follow the hand.
- The Fubuki has two groups: its barrels (`barrel`, `barrelBack`) snap back first, then block, shutter and handguard follow.
- A test pack must not hold the published gun's DDS or MTR: the game shows those in place of a new TGA, whichever HAK comes
  first. `moving_gun_fixture` refuses such a pack. The same files must leave `srn_weapon` when the gun is replaced.
- What the grip's outline misses goes to the grip; as part of the body it stood beside the grip as thin fins.
- `'fires': 'shock'` is the published tasers' lightning. `'case': 'shotgun'` throws `srn_shell_sg`, a red hull with a brass
  head. `'clips': 'fire_smg'` gives the machine pistols' clips, and a part like `'m_023'` is a middle part.
- A picture more than .79 times as high as long (Sting) is drawn smaller on its texture, to leave the plain squares free.

## Moving slides on existing pistols

The motion half carries over as it is: `procgun.key_nodes` needs only the parts' nodes and pivots. The geometry half is
the work. A generated pistol is one shell without a slide, an ejection port or a barrel inside. Its slide has to be cut
off along a plane, both cuts closed, and a barrel, a port and a breech built for what the open slide uncovers, on a
texture that has no picture of them. This was not tried. It looks practical for pistols with a straight, separate-looking
slide and not worth it for revolvers or guns with a closed top.

## Rebuild

One command builds any of the code-drawn guns from what the repository holds (user, 2026-12-30: "get these into the repo after PR 334
merges"):

    python -m tools.itemkit.gun_build OUT GUN... --blender BLENDER40 --compiler BLENDER52 --addon NEVERBLENDER --old OLD_ASSETS

It traces the gun's picture (`sources/srn_weapon/firearm-pictures`), builds the mesh in Blender 4.0, writes the ASCII models and icons, and
compiles them with NeverBlender in Blender 5.2. `OUT/converted/resources` then holds all the guns of the build and is the folder that
`moving_gun_fixture --gun` films; `OUT/ready/GUN` holds one gun's files alone and is the folder that `procgun package` packs. `--until trace` needs no Blender. NEVERBLENDER is the add-on
folder with its bundled cleanmodels; the shared tool root's older copy has none.

Checked 2026-12-30: all 143 guns built this way and compared with `srn_weapon`. 74 models are the published bytes. The other 69 are older:
the tool has since given every gun the 15 `ready_psg` clips, and it cuts the inside of the Beretta 101T, Light Fire 70, Guardian, Steyr TMP
and Panther a little differently, at the same outer size. No clip that both versions have differs. The guns' own surfaces are the published ones; only the colour filled in around them changed. A rebuilt older gun is
therefore a new version: film it before it replaces the published one.

The Shrike below is not in it: it was the first trial and has no picture.

By hand, step by step, for the Shrike and the first Hammerli:

`procgun sheets`, then `procgun_blender bake`, `procgun_blender show`, `procgun model`, `procgun icon`, and
`tools/phenotypes/native_compile.py` for the two models. The design's numbers are the `DESIGN` tables in the two files.
Start Blender with `--python-exit-code 1`: without it a worker that failed exits 0 and the next step uses the old parts.
The Hammerli: `procgun skin PICTURE MASK OUT` (its `detail` picture and foreground mask from the catalogue handoff
folder), `procgun_traced`, then `procgun model --design OUT/design.json`, `icon` and the compiler. `--old` needs the old
mod's asset folder for the flash and casing emitters. To publish, give the model its published texture name (`--name`),
then `procgun package` and `publish.py`, which reads the package like any firearm's. `--effects` is not needed: the
emitters and clips are in the model already.

The Shrike used private part 053 and is in the ignored `output/procgun/gun-final` of the experiment's worktree, filmed
in `shot-6`. The approved Hammerli is `ham-2`, filmed in `ham-shot-2`; its published package is `ham-package-1`.

## Lessons for client films

- A target 2 m away makes the shooter back out of the picture. `moving_gun_fixture` puts it at 10 m, unkillable and rooted.
- Frames are saved on other threads: saving 700 of them between two views took longer than the gap.
- Two sessions can start a client in the same second, each having seen none. The fixture now looks again after its
  start and closes its own.
- Without the checkout's `baseitems.2da` a part number past the stock range shows the loot bag in the hand.
- A combat round lasts six seconds: an `attack` view held for less may show no shot at all. Hold it 6.6 seconds.
- An `attack` view throws the stock ammunition the module loads: a black sling stone or a crossbow bolt shows for a frame or
  two. It is not part of the gun; a `loop` view has none.
- A full-auto `loop` that starts right after a gun change leaves one spent case hanging in the air behind the shooter, for
  the views after it too. A published gun did the same, and two full-auto `attack` views right after a gun change left
  none (tested 2026-12-30). Put a short `idle` view with the new gun before its loop: the one loop filmed so left none.

### Only the right side opens (2026-12-24)

User, on the first long-gun films: "moving parts may be on the wrong side of the recording and shell ejection". The parts
were cut through the whole gun, so the port, the bolt and a raised handle showed on the left too, while the case flies to
the right. In `procgun_traced.housed` the left half of a `slide bolt`, `slide rod` or `slide handle` now stands with the
frame and keeps that side shut, and a raised handle is on the right alone. `{'both': True}` keeps an area moving on both
sides (the MP5's cocking handle). Pumps, sliding barrels and pistol slides move whole, as before. The one-hand guns
replaced on 2026-12-24 were built before this rule; the Roomsweeper, MP5 and Scorpion were replaced again with it.

### Pump clips

`pump_clips.py` wrote the body pack's animation file with the hand on a real fore-end: `fire_sg` and `ready_sg`
refitted for the Remington 990 and the T-250 (same names, so SR_NWN needs no change), and `fire_psg` and `ready_psg` for
the Roomsweeper, which SR_NWN must map. The Roomsweeper's model pumps only in `fire_psg` (`pumpClip`). They are in
`srn_body` since contract 1.12.0-rc.3 (`docs/phenomorpher/README.md`).

### Compiling

User: "models can be bulk compiled/decompiled with blender 5.2 and neverblender". Fourteen gun models took 22 seconds that
way, without the game client, and came out at the client compiler's file sizes.

User on the AK-97 film and the pump guns' new clips, 2026-12-24: "Approve both". The other 13 long guns, the Colt L36, the
SA Retiarius, the Ares S-III Super Squirt, the first 16 unpublished catalogue guns and the rebuilt MP5, Scorpion and Ingram
were filmed the same evening. User: "Yes to all but i think the roomsweeper
needs to be scaled up slightly in size". It is a tenth larger (.3381 m; pump travel kept at 36 mm), with its clips solved again. All
are in `srn_weapon`; the Colt's second finish (`sr_cl36_2`, part 052) is the same model with a cooler picture. The Uzi IV and the HK-227X are held in the `fire_smg*` clips, as the
published ones are: in the rifle clip the left hand would stand in front of the Uzi's muzzle.

### Catalogue group 3 (2026-12-28)

Cavalier SafeGuard, Defiance Protector, Fichetti Pain Inducer and Ares Redline (parts 071, 072, 073 and 075), the first guns
with `laser` and `wave`, filmed on Human male and female. Seen in the first film and corrected: the rings' picture
is a sheet of four, so a grid of one drew all four for each ring, and the glow of both effects hung in the air after the
recoil (`procgun.GLOW`). User: "approve the look, add all four to srn_weapon".

### Catalogue group 4 (built from 2026-12-29)

User: "do a larger set for group 4 and show me a video of group 4 firing when it's ready". Seventeen guns. One-hand, in
`traced_catalog.py`: ArmTech MGL-6 (078), Grapple Gun (079), Shiawase Blazer (081), Aztechnology F3a (082), Micro Flare Launcher
(083) and Ingram Warrior-10 (`m_025`, held in the `fire_smg*` clips like the published Ingram). In both hands, in
`traced_catalog_long.py`: AK-97 Carbine (`t_048`), FN P93 Praetor (`t_055`), Ingram SuperMach 100 (`t_056`), Colt Cobra TZ-110 and
TZ-115 (`t_057`, `t_058`), Colt M24A3 (`t_059`), Beretta Model 70 (`t_065`), HK Urban Combat (`t_066`), SCK Model 100
(`t_067`), Sandler TMP (`t_068`) and Ares Executive Protector (`t_069`).

- `slivers` names a thin strip of the housing left beside a magazine or a guard: it would be built as thick as the housing, in
  the picture's dark rim. The roof over a bolt is named too and is meant to be there.
- `bolted` writes the keys of a gun whose bolt lies in a window: the bolt's cover, the space it goes back into and the
  bright chamber.
- A `round` area is a bottle, a circle at every row (the Blazer's tank). `reel` is a part that turns about its own axle
  with the slide's keys (the Grapple Gun's wheel, whose hook goes out and comes back).
- `fires`: `flame` is a stream of fire that burns for a quarter of a second up to the last shot, while the gun is
  aimed (later the kick lifts the gun, and in the client the fire followed it into the sky); `flare` a red star that
  flies off along the bore and leaves smoke.
- The catalogue draws the flare launcher at an angle and without a grip. Its side view is that picture straightened in
  code, with a pistol grip, trigger and guard added. The F3a is the hand gun alone, without the tanks on the back.
- `kind` is the weapon's word in the item's text (`flamethrower`, `grenade launcher`; empty when the name says it). A one-hand gun
  without it is called a pistol; `package` refuses one that fires something else and has none.
- The Praetor and the Sandler are too short for the rifle hold. The long guns' parts also carry the `fire_smgs`, `fire_smgb`
  and `fire_smgt` clips (`firearm_fx_pilot.EXTRA_CLIPS`), and these two are to be fired in those.

The user saw the film of all seventeen on 2026-12-29. Asked "Do you approve the look of all 17 group 4 guns and want me to add them
to `srn_weapon`, or should I change some first (tell me which)?": "Approved". All seventeen are in `srn_weapon`.

### Catalogue group 5 (built from 2026-12-29)

User: "Start the next group", in answer to the offer to build six assault rifles and the HK XM30 and Steyr AUG-CSL families
as one group, and "show me the video of group 5 firing when it's ready". Fourteen guns, all held in both hands and fired in the rifle clips, in
`traced_catalog_long.py`: Colt M22A3 (`t_049`), Colt M23 (`t_075`), HK G12A3z (`t_076`), Sernopal vz 88V (`t_077`), Ares HVAR
(`t_078`), Nitama Optimum II (`t_079`), HK XM30 (`t_085`), its Carbine (`t_086`), Light Machine Gun (`t_087`), Shotgun
(`t_088`) and Sniper (`t_089`), and Steyr AUG-CSL Assault Rifle (`t_095`), Light Machine Gun (`t_096`) and Rifle (`t_097`).

- The catalogue draws the HVAR at an angle: its side view is that picture straightened in code. Both its barrels run
  back with the bolt.
- A raised handle that moves lies over its own picture on the housing, so a second handle stayed behind in every shot. With
  `slot` in its options the housing has a dark slot there. The published FN P93 Praetor and Ingram SuperMach 100 still
  show the painted one.
- A grip starts where it is 90 px wide. One with a narrow neck (M23, HVAR) began too low and hung under a gap:
  `gripWide` gives the width its first row must have.
- A picture with a white rim gets its mask cut 4 px smaller, or the rim lights up along the gun's edges.
- SafeGuard, Protector and Redline of group 3 were called pistols in their item texts, and the Pain Inducer too. Their designs
  now have a `kind`., and their texts are written again.
- The foregrips of the AUG-CSL Assault Rifle and Rifle lay behind the left fist at 86 cm. They are built 94 cm long.

The user saw the film of all fourteen on 2026-12-29. Asked "do you approve the look of all 14 guns and want me to add them to `srn_weapon`, or
should I change some first (tell me which)?": "Approve all 14". All fourteen are in `srn_weapon`.

## Guns worked by hand, and a turning drum (catalogue group 6)

A design's `worked` says what the shooter does after a single shot. The clips' shot falls at .5 s and the times are in
`procgun.BY_HAND`. A burst leaves no time for it, so there a bolt runs by itself and a lever or barrels stay shut.

- `bolt`: the part `slide` turns about the bore by `boltTurn` degrees, opens, shuts and turns back. Its raised handle is on
  the right only, with a ball from `balls` (part, column, row, radius in pixels, distance from the middle in mm).
- `lever`: the part `lever` turns about the point `lever` by `leverDrop` degrees while the bolt opens.
- `break`: the part `barrel` slides forward by `barrelBack` (negative) and its muzzle drops by `barrelDrop` (negative) about `hinge`.
- The case flies when the breech is open, not at the shot, as with a pump gun (`racked`).
- `reelTurn`: a part `reel` turns by that many degrees after every shot and jumps back. Its face must look the same after the
  turn: the Auto-Assault 16's drum has six arms and turns by 60. In a clip that loops, the last turn ends before the
  next round's first shot. Keys that run back or past the clip's end are refused (the drum's did in full auto until 2026-12-29).
- A rifle with a wooden stock has its `receiver` as a part of its own, because the housing takes one half width only.
- `gripIn` names the area a wooden stock's grip belongs to, so that both are one piece. A handle's `slot` may name the area it
  lies on (`'stock'`); `True` still means the housing.

### Catalogue group 6 (built from 2026-12-29)

User: "Merge once green and start the next group", then "show me the video of group 6 firing when it's ready". Thirteen guns, all held
in both hands and fired in the rifle clips, in `traced_catalog_long.py`. Six shotguns: Franchi SPAS-22 (`t_098`), Mossberg AM-CMDT
(`t_099`), PJSS Model 55 (`t_105`), Auto-Assault 16 (`t_106`), Street Sweeper (`t_107`) and Boyd & Richards Desperado (`t_108`). Four
sport rifles: Remington 750 (`t_109`), Remington 950 (`t_115`), Mannlicher Wildhüter (`t_116`) and PJSS Elephant Rifle (`t_117`).
Three sniper rifles: Barrett Model 121 (`t_118`), HK PSG Enforcer (`t_119`) and Walther MA-2100 (`t_125`).

- The left palm lies about 245 mm ahead of the right hand, whatever the gun. Where it held the receiver the gun was too long:
  a shorter one brings the palm onto the fore-end. The Model 55, Elephant Rifle and Desperado are 7 to 11 % shorter for that.
- The hands stay on the gun in the rifle clips: bolts, lever and barrels move by themselves.
- `t_125` raises the part limit of base item 6 from 100 to 125, so `srn_2da` ships with `srn_weapon`.
- With their files the weapon paths no longer fit on one Windows command line; the release manifest asks git for the whole tree.

The user saw the film of all thirteen on 2026-12-29. Asked "Do you approve the look of all 13 guns and want them added to
`srn_weapon`?": "Approve all 13". All thirteen are in `srn_weapon`.

## Pictures ship compressed (2026-12-29)

A 2048 px TGA is 12 MiB. With group 6 `srn_weapon` held 1,927 MiB, over the 1,900 MiB that `tools/Test-Repository.ps1` allows.
The user chose "Compress them" over a second pack. `python -m tools.itemkit.compress_pictures --archive NEW_FOLDER --nwn-root DIR` turns
the code-built guns' own pictures into BioWare DDS files (DXT1 with a mip chain, 2.7 MiB) and removes the TGAs from the pack.

- Run it after every `publish`, which adds TGAs. `publish` refuses a run that would overfill the pack.
- The record keeps each original's name, hash and size under `compressedFrom`. The originals of the first 117 are in the archive
  `firearm-pictures-tga-2026-12-29-v1`. Icons, shared pictures and the generated weapons' pictures stay TGAs.
- The format stores the bottom row first. Each DDS is decoded and compared with its original (worst mean difference 1.5 of 255).
- `srn_weapon` went to 838 MiB; with group 7 it held 878 MiB, with group 8 it held 916 MiB, with the five guns that were on hold it holds 931 MiB.

## A hanging belt that moves (catalogue group 7)

A design's `belt` lays the rounds of a belt on both sides of the gun as a part `belt`. It goes up by one round after every shot and
jumps back, which does not show because the rounds look alike.

- `x`: columns of the case's back, its neck and the bullet's tip. `rows`: first and last round's row and their number. `radius` in
  pixels, `out` in mm from the middle.
- `bed` (columns, rows, half width): the dark well the belt hangs in, cut into the areas named in `in`.
- The first round goes up behind a thicker part (a feed cover). One more round than the picture shows waits under the last, behind
  the box's lid; `spare: 0` leaves it out where nothing covers it. `test_long_guns` checks both covers for every design.

### Catalogue group 7 (built from 2026-12-30)

User: "once merged, start the next group". Ten guns, held in both hands and fired in the rifle clips, in `traced_catalog_long.py`:
Ruhrmetall SF20 (`t_126`), Stoner-Ares M202 (`t_127`), SA Nemesis LMG (`t_128`), FN MAG-5 (`t_129`), Ares Vigorous Assault Cannon
(`t_130`), Stoner-Ares M107 (`t_131`), RPK HMG (`t_132`), Ultimax HMG-2 (`t_133`), Ultimax MMG (`t_134`) and Ares Thunderstruck Gauss
Rifle (`t_135`). `t_135` raises the part limit of base item 6 from 125 to 135.

- The catalogue shows five of them at an angle. The local image model redrew those from the side, without the tripods and the sling.
- The HMG-2's redraw had the ammunition box where the left hand goes. It now hangs right in front of the trigger, as in the catalogue.
- On the Thunderstruck the battery loses the front face that the angle showed, and the lamp sits ahead of the left hand. Its wheel
  turns by a third after every shot, and it throws no case.
- The film of 2026-12-30 shows each gun close up at half speed and in combat, on both Human bodies. Asked "Do you approve the look
  of all ten guns and want me to add them to `srn_weapon`, or should I change any of them first?", the user answered: "Approve all ten".
  All ten are in `srn_weapon`. Their original pictures are in the archive `firearm-pictures-tga-2026-12-30-v1`.

### Catalogue group 8, the last (built from 2026-12-30)

User: "once merged, start the next group". Ten guns, held in both hands and fired in the rifle clips, in `traced_catalog_long.py`:
SA Retiarius Net Gun Large (`t_136`), Ares Screech Sonic Rifle (`t_137`), Ares MP Laser 3 (`t_138`), AquaDyne Harpoon Gun (`t_139`),
M79B1 LAW (`t_140`), Ares Antioch-2 (`t_141`), Enfield GL-67 (`t_142`), Phalanx Vogeljager (`t_143`), Arbelast II MAW (`t_144`) and
Mitsubishi Yakusoku MRL (`t_145`). `t_145` raises the part limit of base item 6 from 135 to 145.

- `drum: (a, b, row, radius, n)` lays `n` tubes about the bore between columns `a` and `b`; `face: (row, a, b)` is the picture's row
  that faces the viewer, from which every tube takes its look. The drum turns on by one tube a shot (GL-67: nine tubes, 40 degrees).
- `buried` refuses a design whose support palm lies more than 20 mm deep in a part wider than the hand. In the first film the
  Retiarius Large's left hand was inside the barrel. The right hand now holds the middle of the grip, not its top.
- The stock smoke sheet `fxpa_smoke01` is four by four pictures. `rocket` read it as eight by four, as the Striker of weapon wave 12
  did, which cut every puff in half and left straight edges in the air. The published Striker is replaced; only its smoke changed.
- `skin` no longer takes the colour of a black slot close under the edge for the edge itself (the Antioch-2's top rail).
- The film of 2026-12-30 shows each gun close up at half speed and in combat, on both Human bodies. The four corrected guns were
  filmed again, the Striker was not. Asked "Do you approve the look of all ten guns and want me to add them to `srn_weapon`, with or
  without the Striker's smoke fix, or should I change some first (tell me which)?", the user answered: "Yes and fix the smoke". All
  ten are in `srn_weapon`. The original pictures are in the archive `firearm-pictures-tga-2026-12-30-v2`.

### The guns that were on hold (built from 2026-12-30)

User: "complete the on hold guns now". Only the Desert Strike has a labelled drawing of its own in the book (Arsenal):

- **Ares Desert Strike** (`t_149`): one sniper rifle. The text and the drawing on page 28 and the table on page 27 say Desert Strike; only the
  table on page 176 says Desert Fox. The first version was made from the text alone (skeleton stock, pistol grip, slotted handguard) and
  approved after the user was told, wrongly, that the book has no drawing of it. The review of PR 334 found this. User: "Redraw it". The
  second version follows the drawing (one-piece thumbhole stock, slim fore-end, small magazine, scope, muzzle brake) in the first one's
  tan. Asked "Do you approve the new Desert Strike's look, and want me to replace the old one in `srn_weapon` and push it to PR 334 once
  the tests pass?", the user answered: "Approve, replace it and push to PR 334". The next review found its trigger enclosed by the stock (see
  `whole` below). Asked "Do you want me to replace the Ares Desert Strike in `srn_weapon` with this repaired version and push it to PR 334
  once the full suite passes, or leave it as it is for now?", the user answered: "Replace and push".
- **Colt Cobra TZ-118** (`t_146`): the TZ-115 of the same family without its laser.
- **GE Vindicator Minigun** (`t_148`): the text gives only "six barrels" and "batteries". Page 30 shows a minigun without a name beside the
  rules for miniguns. Our own design.
- **Steyr AUG-CSL Submachine Gun** (`t_147`): the family's assault rifle with a short barrel and a long magazine.
- **Collapsible Heavy Pistol** (`84`): a table row beside the PSK-3, with other numbers. A folding pistol of our own design, not the PSK-3's.
- **LMG**: the book lists this name only among the HK XM30's kinds. It is the published HK XM30 Light Machine Gun and gets no model of its own.

Their side views were put together from parts of the other guns' pictures and redrawn by the local image model; the second Desert Strike's
is the book's drawing itself, cut out, tinted and redrawn. `traced_pistols` now prints what the catalogue says about a gun's drawing before
it traces the gun: read that page first.

- A sixth value in `drum` is a bore (mm): the ring's tubes are then barrels, open in front. The Vindicator's six turn on by one a shot between
  two clamps, which stand still. Its front grip hangs clear of the barrels.
- A bolt that lies in the top edge of a housing needs a housing without `slope`: a sloped edge is thinner than the bolt's channel, which then
  shows as a gap behind the bolt.
- A `whole` area also takes the trigger that shows through its guard: give it a `holes` outline round the opening. Without one a fixed copy of
  the second Desert Strike's trigger stood round the moving one.
- The core between turning barrels is dark and lies no higher than where the barrels touch. A bright one that stood out glinted between them
  as a broken line.
- `t_149` raises the part limit of base item 6 from 145 to 149. The four long guns fire in the rifle clips; the TZ-118 also has the
  submachine gun clips for its bursts.
- The film of 2026-12-30 shows each gun close up at half speed and in combat, on both Human bodies. Asked "Do you approve the look of all
  five guns and want me to add them to `srn_weapon`, or should I change any of them first?", the user answered: "Approve all five".
  All five are in `srn_weapon`. Their original pictures are in the archive `firearm-pictures-tga-2026-12-30-v3`.
  The second Desert Strike's is in `firearm-pictures-tga-2026-12-30-v4`; the repair did not change it (`-v5` holds it again).
