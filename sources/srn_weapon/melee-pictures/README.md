# Side pictures of the code-built melee weapons

Two files each: `NAME.png`, the weapon's own reference picture turned level on black, and `NAME-mask.png`, white where
the weapon is. `tools/itemkit/melee_swords.py` and `melee_knives.py` read the outline from the mask and use the picture as the
texture.

- `cougarshort` and `cougarsword` are the user's own pictures of the Cougar Fineblade Longblade and Longsword.
- `cougarknife` is the published Cougar Knife seen straight from the side; its original picture was not found.
- The others are the approved catalogue references (`docs/items/sr4-catalog`).

Build the game files with `python -m tools.itemkit.melee_build OUT` (see its help).
