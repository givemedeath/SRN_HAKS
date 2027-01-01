# Side pictures of the code-built melee weapons

Two files each: `NAME.png`, the weapon's own reference picture turned level on black, and `NAME-mask.png`, white where
the weapon is. `tools/itemkit/melee_swords.py`, `melee_knives.py`, `melee_clubs.py`, `melee_shafts.py`, `melee_thrown.py`,
`melee_shield.py` and `melee_chains.py` read the outline from the mask and use the picture as the
texture.

- `cougarshort` and `cougarsword` are the user's own pictures of the Cougar Fineblade Longblade and Longsword.
- `cougarknife` is the published Cougar Knife seen straight from the side; its original picture was not found.
- `tonfa` is stored upside down (handle up, long end to the right), as it is held.
- `chainweight` is the weight on the ends of the Kusarigama and the Weighted Chain, `monowhiptip` the tip of the Monofilament
  Whip's line, and `whip` that weapon's grip alone; its thong is braided in code from a piece of the same picture.
- The others are the approved catalogue references (`docs/items/sr4-catalog`).

Build the game files with `python -m tools.itemkit.melee_build OUT` (see its help).
