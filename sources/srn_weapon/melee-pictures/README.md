# Side pictures of the code-built melee weapons

Two files each: `NAME.png`, the weapon's own reference picture turned level on black, and `NAME-mask.png`, white where
the weapon is. `tools/itemkit/melee_swords.py`, `melee_knives.py`, `melee_clubs.py` and `melee_shafts.py` read the outline from the mask and use the picture as the
texture.

- `cougarshort` and `cougarsword` are the user's own pictures of the Cougar Fineblade Longblade and Longsword.
- `cougarknife` is the published Cougar Knife seen straight from the side; its original picture was not found.
- `tonfa` is stored upside down (handle up, long end to the right), as it is held.
- The others are the approved catalogue references (`docs/items/sr4-catalog`).

Build the game files with `python -m tools.itemkit.melee_build OUT` (see its help).
