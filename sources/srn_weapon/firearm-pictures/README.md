# Side pictures of the code-built firearms

One pair for each gun that `tools/itemkit/traced_pistols.py` knows, and for the Hammerli 620S: `GUN.png` is the gun seen
exactly from its right side, `GUN-mask.png` is white where the gun is. The picture is both the outline that is cut into
parts and the texture, so a gun cannot be built again without it.

    python -m tools.itemkit.gun_build OUT GUN... --blender BLENDER40 --compiler BLENDER52 --addon NEVERBLENDER --old OLD_ASSETS

The pictures were made by image models for this project: the detail pictures of `docs/items/sr4-catalog/images`,
cleaned, straightened, mirrored or drawn again as side views. None is a page or a scan of a rule book. The Ares Desert
Strike's (`desert`) was drawn again over the book's own small drawing (Arsenal, page 28), as the user asked, so its shape
follows that drawing.

A changed picture changes the gun: build it, film it, and ask before it replaces the published one.
