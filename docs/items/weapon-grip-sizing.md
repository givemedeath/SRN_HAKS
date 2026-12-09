# Weapon grip sizing reference

Use **cougar-approved-grip-v1** as the default hand-contact sizing reference for
future melee weapons. Firearms are governed by **colt-l36-approved-firearm-grip-v1**
in [firearm-grip-standard-v1.json](firearm-grip-standard-v1.json) (enforced by
`tools/itemkit/firearm_grip.py`). The user approved the latest Cougar's grip size on 2026-10-22.
The portable measurements and source hashes are in
[weapon-grip-standard-v1.json](weapon-grip-standard-v1.json).

Measure the usable grip, then size the weapon from that grip. Do not infer scale
from overall weapon length, blade width, guard, pommel or generated image framing.
Keep the verified native hand origin and attachment axes. Map each new design's
axes to the reference before comparing measurements.

The reference usable length is **0.1831918 native units**. Its central cross-section
is **0.0486066387 wide by 0.0295819642 deep**. The JSON includes five sections along
the usable grip to distinguish its natural taper from a full-part bounding box.
The complete Cougar grip part includes additional hardware and is longer than
the usable hand-contact region; its full bounds are not the length target.

For each future weapon:

1. Record usable grip endpoints and transverse sections in the asset manifest;
   reference `cougar-approved-grip-v1` and its exact JSON hash in the fitting evidence.
2. Fit the usable length and hand placement, then compare the grip's face width
   and depth against this reference. Use the measured dimensions, rather than
   repeating the Cougar's historical 0.8/1/0.64 scale on a different source mesh.
3. Record the resulting fit and actual grip dimensions in the family/fitting
   profile. Apply corresponding transforms to donor, working mesh and shadows.
   Preserve each design's intended blade/barrel/stock proportions and openings.
4. Inspect the actual grip in the native hand on both supported Human bodies
   before acceptance. Intentional sizing departures need explicit review.

A round one-hand grip (a club or baton) may keep its section round: the
`usable-length-round` fit scales both transverse axes equally so the midpoint
diameter equals the reference face width. Its depth then exceeds the reference
(the wave-1 Club is +65%), which is an intentional departure: it needs a review
bound to the exact measurement and the hand-fit inspection on both Human bodies.
A thin stick that would come out too thick at the face width (the wave-6 Rattan
Stick at 4.8-5.3 cm) takes `roundBasis: "depth"`: the diameter then equals the
reference depth (about 3.0 cm) and the face width departs instead.

A grip that runs across the weapon (a katar's crossbar, a tonfa's side handle) is
sized by the weapon's chosen overall length with one uniform scale
(`side-grip-uniform`); its own section is measured and reviewed against the
reference like any other departure. See `item-generation-toolkit.md`.

This is a sizing reference, not a requirement to copy the Cougar's grip shape.
Two-handed weapons or unusual grip mechanisms still need their own contact and
native contracts. Firearm packaging is implemented in `tools/itemkit/firearm_package.py`
(`firearm-inputs`, `firearm-prepare`, `firearm-native`, `firearm-fixture`), with eight
firearms published in `srn_weapon/`. Grip approval does not establish the full client validation matrix
or authorize production promotion.
