# Replacing the remaining weapons with code-built ones

User, 2026-12-31, after the pilot's A/B sheets (katana, vibro sword, tomahawk, mace, sickle): "the new procedural ones
look quite a bit better. Start planning replacement of the remaining weapons with procedurally generated variants. Make
sure to show the a/b comparisons for each set as they are completed for review."

All firearms are done (`procedural-pistol-experiment.md`). **48 published weapons are left**, counted from
`approved-weapons-v1.json`: 44 melee and thrown weapons, a shield, a bow and two crossbows. Nothing published changes
until the user has approved the look of its set.

## Sets

An asterisk marks a weapon the pilot already built.

| Set | Weapons | What is new in it |
|---|---|---|
| 1. Swords (9) | Katana*, Vibro Sword*, Nodachi, Claymore, Sword, Monofilament Sword, Rapier, Cougar Longsword, Cougar Longblade | the rapier's basket of bent bars |
| 2. Knives (9) | Knife, Ceramic Knife, Survival Knife, Vibro Knife, Cougar Knife, Victorinox Memory Blade, Kris, Sai, Katar | wavy blade, open katar frame |
| 3. Clubs and batons (9) | Mace*, Club, Baseball Bat, Extendable Baton, Stun Baton, AZ-150, Jupiter Taser Club, Tonfa, Rattan Stick | mostly round shapes; the quickest set |
| 4. Axes and long shafts (8) | Tomahawk*, Combat Axe, Macauitl, Pole Arm, Spear, Staff, Stun Staff, Telescopic Staff | stone teeth, large axe heads |
| 5. Thrown and shield (5) | Throwing Knife, Shuriken, Boomerang, Harpoon/Javelin, Riot Shield | the projectile copy of the throwing knife, a curved clear shield |
| 6. Chains and whips (5) | Nunchaku, Kusarigama, Weighted Chain, Whip, Monofilament Whip | swinging parts: the published joints and clips stay, only the shapes on them change |
| 7. Bow and crossbows (3) | Bow, Light Crossbow, Heavy Crossbow | strings that move; the crossbow pictures are drawn at an angle and need new side views |

The pilot's sickle is the design the published Kusarigama uses, so it goes into set 6 and is not a weapon of its own.

## Pictures

Every weapon but the two crossbows has a catalogue picture that can be traced: a flat view on a transparent
background, 2048 px. Slanted ones are turned level first. The three Cougar blades are published from the user's own
pictures, not from the catalogue's; the Longblade and Longsword originals are in the shared tool root under
`itemkit-assets/cougar-fineblade-*`, and the Knife's was not found: its
side picture is the published knife seen straight from the side. The shield's picture is its inner face and does not show how much it
curves; that comes from the published model.

## Steps for each set

1. **Build** each weapon from its picture, at a real weapon's length (see Sizes).
2. **Show the A/B sheets**: published against new, same light, cameras and texture memory, with triangle counts.
   Fix what the user names.
3. **Compile and look in the game** on Human male and female: grip in the hand, idle and an attack.
4. **Replace on the user's word** under the published names, so that no item in SR_NWN has to change. New icons, tests
   and pack build come with it. One pull request per set, opened when the user asks.

   `melee_build OUT WEAPON... --blender ... --addon ... --package` writes OUT/packages/WEAPON, an archive with the new models, picture, icons
   and the published blueprint; `publish --replace ITEM=OUT/packages/WEAPON` puts it in. The old picture's material and maps leave with it.

Kept as they are: names, slots, blueprints, stats and sounds.

**Place in the hand** (user, 2026-12-31: "Positioning in relation to hands needs review"). Copied from the published models one by one, the
guards began 1 to 19 cm above the hand. `melee_build.HOLD` now places them all by one rule, measured on the Human fists: they reach 5.7 cm
below to 6.6 cm above the hand's point (male) and 4.4 to 4.6 cm (female), so a guard starts 6.6 to 9 cm above it. On a two-handed weapon the
left fist's middle is 7 to 15 cm behind the right one's, so its grip reaches at least 20 cm back. A cross grip (katar, tonfa) is centred on the
fist. In the pole stance the left hand is 63 to 73 cm further towards the tip (measured in the stock clips on 2026-12-31): a staff's middle lies
between the two hands, its grip reaches under both (the Stun Staff's and the Telescopic Staff's are longer than drawn for that), and a spear's or
pole arm's head begins beyond the left one. Every new weapon is filmed close in both Human hands before its set is shown.

**Sizes** (user, 2026-12-31: "review the sizes of all the final assembled melee weapons first", "Shrink both" of the Knife and the Survival
Knife, then "size and scaling still needs review and adjustments. many look too large"). The first builds kept the published lengths, which are
the base game's: daggers of 57 to 61 cm, longswords of 111 to 116. `melee_build.SIZE` now gives every weapon the length of a real one on the
1.80 m Human, 5 to 38 % less than published. The short ones are a little longer than life, because the game's fist is 12 cm wide. A grip is at least
11.5 cm long and ends 7 cm behind the hand's point (`GRIP`, `BACK`), so that some of it shows; it is stretched where the size alone would not do.
Grips are therefore thinner than `cougar-approved-grip-v1`, the Cougar Knife's own too: the user saw them in the hand and
answered "Sizes are right" on 2026-12-31, for all 27.
The bat is also thinner than its picture, and the katar's blade shorter, because its frame has to clear the fist.

**What sets 5 and 6 keep from the published models.** The text files in `sources/srn_weapon/melee-rigs` are the published models without the
meshes built here. They hold the joints and every clip of the chains and whips, the glowing line of the Monofilament Whip, the two points
where a blow lands on the shield, and the turning node, clips and trail of the Throwing Knife's flying copy (`wthax_001`, the game's own thrown-axe
projectile). A chain is one model, the middle part; the two empty parts beside it and the icons stay as published.

**The shield on the arm.** The game hangs it on the left forearm, which runs along z. Measured on both Human bodies on 2026-12-31: the forearm
is 10 to 11 cm wide at the strap, and the fists' middles are 16 and 21 cm behind the hook. The grip stands between the two, the strap goes round
the larger arm, and nothing of the handle reaches through the clear pane (a test holds both).

## Progress

| Set | State |
|---|---|
| 1. Swords | all nine built, A/B sheets made 2026-12-31; look approved the same day ("Approve all nine"), sizes too ("Sizes are right"); in `srn_weapon` in place of the published nine ("Replace the swords") |
| 2. Knives | all nine built, A/B sheets made 2026-12-31, sizes approved with set 1's; look approved and in `srn_weapon` the same day ("Approve and replace") |
| 3. Clubs and batons | all nine built, A/B sheets made 2026-12-31, sizes approved with set 1's; look approved and in `srn_weapon` the same day ("Approve and replace") |
| 4. Axes and long shafts | all eight built 2026-12-31 (`melee_shafts.py`), at real lengths from the start, A/B sheets made the same day; look and sizes approved and in `srn_weapon` the same day ("Yes", to "Approve the look and sizes of set 4, and replace all eight?") |
| 5. Thrown and shield | all five built 2026-12-31 (`melee_thrown.py`, `melee_shield.py`), A/B sheets and both Human hands in the game shown the same day; look and sizes approved ("Yes", to "Do you approve the looks and sizes of all ten weapons, and should I replace the published ones in `srn_weapon` with them?"); in `srn_weapon` the same day, after the Throwing Knife was seen in flight |
| 6. Chains and whips | all five built 2026-12-31 (`melee_chains.py`), A/B sheets, hands and blows in the game shown the same day; look and sizes approved with set 5's; in `srn_weapon` the same day. New motion for seven blows of the Whip (`whip_motion.py`), which stood up at the sky in the base game's own clips (user: "the whip stretches up to the sky", then "Change the blow", 2026-12-31 and 2027-01-01). The game plays a weapon's clip about 0.035 s behind the body's, so the blows are searched and tested at every delay up to 0.07 s. Filmed beside the current motion and in `srn_weapon` 2027-01-01. The same motion was tried on the Monofilament Whip, and the user kept its clips: "keep the monofilament whip on it's old clips" (2027-01-01) |
| 7. Bow and crossbows | not started |

## What the published ones measure

Read from the compiled models on 2026-12-31. Triangles are the visible ones.

| | Published | New |
|---|---|---|
| Swords | 5,000-22,200 | 1,470-6,040 (all nine) |
| Knives | 4,900-9,500 | 1,570-3,580 (all nine) |
| Clubs and batons | 6,000-22,500 | 770-5,140 (all nine) |
| Axes and long shafts | 10,000-22,300 | 770-5,860 (all eight) |
| Thrown weapons and the shield | 4,200-10,000 | 1,040-3,470 (all five) |
| Chains and whips | 2,300-11,400 | 1,860-4,060 (all five) |

## Known weak points

- Both sides show the same picture, mirrored; the top and the ends are not in the picture and get plain material.
- Small raised detail (lashing, wire wrap) is painted, where some generated meshes have it modelled.
- Each new kind of shape needs its own measurements in code.

## Not in the plan

Designs that were never published (garrotes, slingshot, blowgun, bolas, cyber blades and others) and those on hold
(Monofilament Chainsaw, Sap, Gun Cane, Bottle). They can follow if the user asks.
