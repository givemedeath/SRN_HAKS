# Pilot set: corporate security

> **Historical pilot brief (written 2026-11-10).** The Phase 1 tooling (`repose.py`, `bake.py`, `texture.py`,
> `refit.py`, `bodies.py`, `accessory.py`, `brassard.py`, `logo.py`, `publish.py`, and related modules) is now
> implemented. From this pilot set, Facility Security `6020`, duty belt `6020` (not `6010`), and logo brassard
> `1000` are published in `docs/armorkit/parts-registry.json` and `srn_parts/`; Patrol `6010` and Site Guard `6030`
> were not published. `neck 1000` was taken by the on-hold respirator (`tools/armorkit/briefs/respirator-fullface.json`)
> rather than a balaclava, and the only published neck part is badge lanyard `2000`. Eleven corporation logos
> (including all five corporations below) are committed in `tools/armorkit/logos/` and compiled into
> `srn_parts/srn_logos.tga`. The text below is preserved as the Phase 1 design and iteration record.

Phase 1 of the [armorkit plan](plan.md). This is the brief (pipeline step 1) for the pilot and the order the
work is taken in. Written 2026-11-10 when Phase 1 started (at that time only `tools/armorkit/split.py` and
`export.py` existed and no model was built yet). The concept is the
"Corporate Security: Facility & Patrol Uniforms" sheet in the SRN concept art folder. Choices marked
*proposed* were made while drafting and are open to the user's correction.

## What the concept shows

The sheet has four uniform levels. To keep them apart from the seam tiers 0–3 of the plan, they are called
levels here.

| Level | Concept name | What it wears | In the pilot |
|---|---|---|---|
| 1 | Patrol | Short-sleeved shirt with bare forearms, light plate carrier, gloves, duty belt, cargo trousers, boots, cap | Yes |
| 2 | Facility Security | The same shirt and trousers, a carrier with a row of pouches, knee pads and shin guards | Yes |
| 3 | Site Guard | Long sleeves, armored carrier, shoulder, upper-arm and forearm guards, the same knee and shin guards, helmet | Yes, built first, without the helmet |
| 4 | Internal Response | Full armor | No: heavy kits are deferred |

Five corporations wear the same uniform in their own colours with their own logo: Ares, Renraku,
Saeder-Krupp, Wuxing and Mitsuhama.

The first draft of this brief had Facility Security in long sleeves and built it first. That was a misreading
of the small figures; a closer crop shows bare forearms on levels 1 and 2. Site Guard is the level with no
exposed skin, so it is built first (*proposed*).

## Sets and numbers

Security family, block 6000, group 0 (`corpsec`). One set per level, so the tens digit is the level
(*proposed*). Units are left for variants.

| Slot | 6010 Patrol | 6020 Facility | 6030 Site Guard |
|---|---|---|---|
| Chest (male and female cut) | Shirt and light carrier, tier 1 | Shirt and pouch carrier, tier 2 | Armored carrier, tier 2 |
| Bicep | Short sleeve over skin, tier 1 | Uses 6010 | Long sleeve with upper-arm guard, tier 2 |
| Forearm | Bare (body part) | Bare (body part) | Sleeve with forearm guard, tier 2 |
| Hand | Glove, tier 0 | Uses 6010 | Uses 6010 |
| Pelvis, thigh | Cargo trousers, tier 1 | Uses 6010 | Uses 6010 |
| Shin | Trouser leg, tier 1 | Knee pad and shin guard, tier 1 at the knee, tier 2 at the ankle | Uses 6020 |
| Foot | Duty boot, tier 1 | Uses 6010 | Uses 6010 |
| Belt | Duty belt with holster and pouches | Uses 6010 | Uses 6010 |
| Shoulder | none | none | Shoulder guard carrying the logo badge |

"Uses 6010" means no part is made: a recipe in SR_NWN names the Patrol part in that slot. That keeps the
pilot to the parts that differ (*proposed*; the alternative is every level complete in every slot).

A part declares a tier at each of its joints; the table gives one where all its ends are the same. Two under
ends are set low so that every recipe above mixes cleanly, the over end at least the under end's tier
(*proposed*). The 6020 shin goes under the tier 1 trouser thigh, so it is tier 1 at the knee, its knee pad
starts below the seam, and only its ankle end is tier 2. The glove's one end, the wrist, goes under a bare
forearm on levels 1 and 2, so the glove is tier 0, skin-tight.

Standalone pieces (1000–2999), usable with any outfit:

| Slot | Number | Piece |
|---|---|---|
| Shoulder | 1000 | Brassard: a cloth band with the logo badge, for levels 1 and 2 |
| Neck (headgear band) | 1000 | Balaclava, skinned, face covered (*proposed* over the respirator: simpler shape for the first skinned piece) |

Not in the pilot: the cap and sunglasses (they show the face, against decision 6), the helmet (helmet slot,
Phase 3), the back harness, the wrist display and the carried weapons.

## Colour and logos

| Channel | Use |
|---|---|
| Cloth 1 | Uniform base |
| Cloth 2 | Corporation accent: piping, panels, guard stripes |
| Leather 1 | Belts, straps, boots |
| Leather 2 | Gloves, pouches |
| Metal 1 | Armor plates |
| Metal 2 | Buckles and hardware |

As built on 2026-11-11 the Site Guard's reference shows three materials, one of each kind, so each has both
of its kind's channels and they are told apart by garment: cloth 1 the shirt, cloth 2 the trousers, leather 1
the carrier, leather 2 gloves and boots, metal 1 the shoulder and arm guards, metal 2 the knee and shin guards.
Its materials and their kinds are in `tools/armorkit/briefs/corpsec-siteguard-male.json`.

Rebuilt later that day from a second brief (`corpsec-siteguard-male-2.json`, geometry attempt 3 of 5): the plates
are asked for in a clear sky blue, 58 from the cloth in the image where the first were 17, and every strap that
holds a guard or pad on is tan webbing, the gear's material. In the first image the straps were a grey-blue
between cloth and plates and had no material of their own. Leather 2 now takes everything of leather on the
limbs, so all the straps are coloured with the gloves and boots.

The second mesh first built with its upper sleeves on the chest part: the cut that parts a sleeve from the
torso stopped 2 cm short of the shoulder plane behind each shoulder, and the forearms lifted out of sleeves
that stayed put. The cut now reaches 10 cm above the shoulder joint, and a build whose sleeve stays joined to
the torso is refused.

In the client the crotch then showed two flat plain patches with a black hole above them, and the seat a hole
when the body sat or crouched. The game stands a body with its thighs turned out, which opens the cut between
the legs at the front; the patches were the thighs' flat inner walls and the hole the pelvis, open on both hip
planes. The pelvis is now closed on both planes and repeats a strip of the trousers along the crotch, just
under the thighs. A cap keeps the materials its rim shows without their streaks, so the knee between the two
halves of its pad is the pad, and the thighs' inner walls are drawn as the trousers they close.

The knee and elbow pads are cut in two on their joint planes, and sitting, the upper half of a knee pad lay
along the top of the thigh with trousers showing between the halves. Giving the whole pad to the shin or the
forearm was tried and taken back: it swung off the thigh at any bend and stood out behind a bent elbow. The
shin's and the forearm's caps now carry the pad's rim round the joint's hinge, in the pad's material, so the
gap a bend opens between the two halves is filled out to their cut edges.

A polishing round followed a review of the build in the client (eleven poses, four views each). The arm
plates were grey in the middle with a rim of their colour: a plate that catches the light is paler and less
coloured, and was read as cloth; a highlight is now still its material. Piping and flecks of the plates'
colour on the sleeves, four texels across or less, are drawn as the sleeve. What the split makes (closings,
caps) is drawn at the cloth's lit shade, not its middle shade, and a cap is lit as the surface it rounds off:
the tops of the thighs stood out of the seat as darker flat patches, standing and in every crouch. A thigh's
cap starts a little inside its rim, the crotch strip ends in a point, and flat closings carry no relief.

A second round took up what that one left, with walking, running and unarmed combat added to the captures
(fifteen actors, four views each). The reference draws a grey tab in a frame of the plates' colour under each
shoulder pad. At 12,000 faces the frame was a band one to three faces wide: part of it joined the pad and
went to the shoulder part as a strip hanging down the arm, and the pad was cut out along the teeth of its
outline, which left the chest's edge round the armhole ragged under a lifted arm. A line of metal too narrow
to be a plate is now trim and is given to the cloth it lies on, before the outfit is cut; and a plate is
drawn on its own faces and nowhere else, which took the specks a pad left on the sleeve under its edge and
the blots and tails along the elbow plates' outlines. The walk showed the tops of the thighs again: flat pale patches in the crotch at every step, the
thigh's cap on the leg swinging forward and the pelvis's lid in front of the leg swinging back. A thigh's cap,
its inner wall and the pelvis's lids are now shaded as the cloth round them, vertex by vertex. Left as they
are: the reference's elbow guard is two plates with a strap between them, and a bent arm shows the sleeve
between the two as a wedge; a plate's outline now runs along face edges where its colour ran past them,
in short straight runs; and where a thigh's top leaves the pelvis its outline against the trousers' folds is
jagged.

A third round took the armpits. Three things showed there. On top of each shoulder, under the pad, the fit
had set a few vertices of the cloth 3 to 6 cm out sideways (`repose.fit` measured the body ring by ring
about the chest's bone, and a ring at the top of a shoulder holds its full width): the faces round them
stood up as spikes when the arm lifted the pad. The upper arm's cap, two wings beside the pad, came through
the chest in front of the pad and behind it as slivers while the body stood; it now starts a fifth inside
its rim. And the closings in the armpit were drawn at the cloth's lit shade, pale in the crease; they now
take their edge's shade. In the client the spikes were gone and one thing was left: a pale strip in front
of each armpit as the figure stood. It is what closes the sleeve at the shoulder, its closings and its
cap. The pose the outfit is cut in hides most of it, and the game's idle stance turns the arm a few degrees
out of that pose, which lifts the sleeve's rim off the chest's edge on one side. Drawing the cap in farther
did not close that gap, nor did setting it under the chest's surface; the upper arm's closings are now
drawn in the armhole's shadow, and in the client the strip reads as the crease it lies in while the figure
stands. With the arm lifted the same faces show in the armpit as dark shards, where they were grey.

A correction to that account, found when the bake was made a tracked command (`tools/armorkit/bake.py`):
this paragraph first said the strip was the top of the sleeve, its cap, and that the cap was darkened with
the closings. The bake that was looked at in the client darkened the closings only; a later line of the
bake script had taken the cap out of them, and it was drawn as read, its rim's colours carried to its
pole. Measured offline at six degrees, up to 9 cm2 of the closings and up to 10 of the cap show. The marked
capture that pointed to the cap drew caps at shade 0 and closings at 255, and the client draws the top of
the shade range black as well, so it may not have told the two apart. The tracked bake keeps what was
seen; the cap darkened with the closings has not been tried in the client. Left as it is: with the arm lifted, the chest's
armhole is closed by a dome under the pad over a flat fan in the armpit, with a step between the two; the
sleeve's closed inner side shows under a lifted arm as a flat face; and the fan shows behind the sleeve as
a dark wedge. The accent and
hardware uses in the table need materials of their own in a reference (two of a kind) and are not built.

Each corporation is a palette over these channels plus one cell of the logo strip. *(Historical note: at drafting
time the five logos were not yet in the repository; 11 logos including all five corporations are now in
`tools/armorkit/logos/` and compiled into `srn_parts/srn_logos.tga` via `tools/armorkit/logo.py`.)*

## Models to generate

Each is one generated model with its own references and at most five geometry submissions.

| Model | Covers |
|---|---|
| Human male Site Guard outfit | 6030 chest, bicep, forearm, shoulder; 6020 shin; 6010 hand, pelvis, thigh, foot. One model gives a whole covered body |
| Human male Patrol top and lower leg | 6010 chest, bicep with its exposed skin, shin |
| Human male Facility carrier | 6020 chest |
| Human female torso, one per level | The three female chest cuts |
| Duty belt | 6010 belt |
| Balaclava | Neck 1000 |

The brassard is a simple band and is authored by hand.

## Order of work

Nothing beyond step 3 is built for a later model until the user has seen the Human male Site Guard outfit in
the client, as the plan requires.

1. This brief.
2. References for the Human male Site Guard outfit: garment only, headless, rest stance, a clay image for
   geometry and a colour image for appearance. User review.
3. Split and fit tooling written against the seam contract. It takes the Xenomech kit's method, not its code
   or its recipe per outfit, and uses tint textures in place of the kit's tint shaders. *(At drafting time only
   `split.py` and `export.py` existed; reading a source, fitting, materials, refit, bodies, accessories, logos,
   and publication are now implemented in `tools/armorkit/`.)*
4. Generate, split, fit, write materials, compile. Offline gates.
5. Human male Site Guard outfit in the client: standing, idle and motion. User review.
6. The remaining male models, then the female chest cuts. User review.
7. Race versions with shape factors for the 18 other bodies, the checks section 19 of the spike record left
   open (other slots, Large male), gates, and a sampled client review on the hardest bodies. User review.
8. Belt, brassard and balaclava; the shared logo material, shader and strip; the headgear fit per race.
9. Publish to `srn_parts` with the registry and the SR_NWN handoff.

## Reference images

The user chose the Codex app's image generation, run through its command line under the user's login
(2026-11-10). It has a usage limit, which was reached that day before the first image. Prompts, inputs and
each call are kept with the model's working files under `output/armorkit/corpsec-pilot/`, outside the
repository.
