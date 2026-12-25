# Jointed weapons

Weapons with swinging parts, first made in weapon wave 8 (2026-12-10): Nunchaku (longsword row, part 241), and the
Monofilament Whip, Kusarigama and Weighted Chain (whip row, parts 031, 041 and 051).

- **Motion.** A weapon model plays its own clips when they are named like the body's, as the stock Whip does.
  `tools/itemkit/chain_motion.py` samples the Human male's hand through each body clip, simulates the chain and writes
  the joints' turns. Every other body uses the same clips, and so does the left hand: a chain held in the off hand
  swings with the right hand's motion. A clip that starts on the ground starts its chain where the clip before it left
  it (`chain_motion.BEFORE`).
- **The whip's line** is reeled into the handle except during a blow (`jointed.retract`; user, 2026-12-10). Every body
  clip needs an entry, or the line shows fully out in it. A new body clip therefore needs a rebuilt whip
  (`test_jointed.py` compares the packed whip with `srn_body`).
- **The line's glow** (yellow; user, 2026-12-10) is a self-lit core plus crossed additive ribbons, all skinned to the
  line's bones. The ribbons reach 15 mm, so that they fit inside the handle when reeled in. They cannot be faded by an
  alpha key: the compiler check refuses clip keys other than position and orientation.
- **Both ends of a chain hang.** The weighted chain's loose end behind the fist is a second short chain
  (`clips_text` takes several).
- **Geometry.** Links, sticks and line are built in code; sickle, weights and whip handle are cut from the approved
  generated shell (`jointed_cut.py`). `jointed_wave8.py` lists the steps and rebuilds the ASCII models.
- **Build inputs.** `output/itemkit/wave8-build` in the weapon wave 8 worktree (not tracked): the donors and shells,
  the Human animation models (`anim`) and `srn_weapon/wwhip_m_021.mdl` as ASCII (`stock`). Keep it when that worktree is retired.
- **Compiling.** Use `neverblender_mdl.compile_folder`: the command-line compiler rejects the whip's skin node.
- **Shadows.** Closed hulls, one per piece. A hooked piece needs `jointed.shadow_cells`: a single hull fills the hook in
  and the client draws a dark wedge there.
- **Whip row.** Base item 111 asks for exotic proficiency (feat 44); a creature without it silently does not equip it.
- **Publishing** takes the run folders `jointed_wave8 package` writes. It grants no approval.
- **New body clips.** `srn_weapon/wwhip_m_031.mdl` must hold every clip of `srn_body` by name, or its line shows fully out in
  the one it lacks (`test_jointed` checks). Decompile it, copy a clip in which the line is reeled in under the new name, compile
  with `neverblender_mdl.compile_folder`, and compare the rest number by number. Done 2026-12-24 for `fire_psg`/`ready_psg`.
