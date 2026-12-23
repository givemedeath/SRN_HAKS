# Procedural pistol experiment

Asked for on 2026-12-23 ("Let's try procedurally generating a new pistol with moving parts during firing animation").
One pistol, the "Shrike" (working name, an original design), built from numbers in code, with a slide, barrel, hammer
and trigger that move while it fires, and a spent case that is a real model. It is a private build. Nothing is
published, and the look is not approved.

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
submitted for it and the shared ledger is unchanged. It is a private build; its look is not approved and nothing is
published.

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
  be used this way, and most of the unmade pistols look drawn at an angle (judged by eye from the wave 15 sheet).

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

## Moving slides on existing pistols

The motion half carries over as it is: `procgun.key_nodes` needs only the parts' nodes and pivots. The geometry half is
the work. A generated pistol is one shell without a slide, an ejection port or a barrel inside. Its slide has to be cut
off along a plane, both cuts closed, and a barrel, a port and a breech built for what the open slide uncovers, on a
texture that has no picture of them. This was not tried. It looks practical for pistols with a straight, separate-looking
slide and not worth it for revolvers or guns with a closed top.

## Rebuild

`procgun sheets`, then `procgun_blender bake`, `procgun_blender show`, `procgun model`, `procgun icon`, and
`tools/phenotypes/native_compile.py` for the two models. The design's numbers are the `DESIGN` tables in the two files.
The Hammerli: `procgun skin PICTURE MASK OUT` (its `detail` picture and foreground mask from the catalogue handoff
folder), `procgun_traced`, then `procgun model --design OUT/design.json`, `icon` and the compiler. `--old` needs the old mod's asset folder for the flash and casing emitters. The private build used part 053 and is in the ignored
`output/procgun/gun-final` of the experiment's worktree, with the film frames in `shot-6`; the Hammerli is `ham-2`, filmed in `ham-shot-2`.

## Lessons for client films

- A target 2 m away makes the shooter back out of the picture. `moving_gun_fixture` puts it at 10 m, unkillable and rooted.
- Frames are saved on other threads: saving 700 of them between two views took longer than the gap.
- Two sessions can start a client in the same second, each having seen none. The fixture now looks again after its
  start and closes its own.
- Without the checkout's `baseitems.2da` a part number past the stock range shows the loot bag in the hand.
