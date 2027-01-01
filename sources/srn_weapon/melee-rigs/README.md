# What the code-built melee weapons keep from the published models

ASCII models, the published ones without the meshes that `tools/itemkit` builds anew. `melee_build` puts the new meshes in.

- `nunchaku`, `kusarigama`, `chain`, `whip`, `monowhip`: the joints and all clips of the middle part; `monowhip` also has the
  glowing line and its halo.
- `whip` is no longer the published motion in seven blows, in which the base game's thong stood up at the sky or went through the
  floor. `tools/itemkit/whip_motion.py` made those; `whip-hands.json` is the hand's path through them, for the test.
  `monowhip` keeps its published clips (user, 2027-01-01).
- `throwknife-flying`: the turning node's clips and the trail of `wthax_001`, the projectile the game throws.
- `riotshield`: the two points where a blow lands.

They were written on 2026-12-31 from the models in `srn_weapon`. The game does not read them.
