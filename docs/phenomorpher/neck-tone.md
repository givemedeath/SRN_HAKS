# Neck skin at the chest's shade

**Status:** candidate 1.12.0-rc.2. The user asked for the fix on 2026-12-23 and accepted the appearance the same day.
The contract stays a release candidate because the [R23 Large bodies](large-bodies-r23.md) in it await production approval.

All twenty bodies share two neck textures, one per sex. Both were darker than the chest they join, and in the game the
neck stood out from the shoulders:

| Sex | Neck before | Chest | Neck now |
|---|---|---|---|
| Male | 119 | 145 | 145 |
| Female | 99 | 128 | 128 |

Skin shades (0 to 255, median of the texture). On most skin rows a lower shade is also redder.

**Why it spread:** headkit pins a new head's face to the neck texture's median shade (runbook row 154), so every head took
over the darker neck and the step moved to the collar.

## What changed

- **Necks:** `neck001.plt` of all twenty bodies. The median moves to the chest's, the soft shading stays within four shades,
  and the padding and the dark slit at the male nape are filled from the skin beside them.
- **Heads:** the skin of all 118 published heads is lifted by the same step
  ([library review](../heads/library-review-v1/README.md)).
- **Unchanged:** every model, rig, UV map, chest and other texture. The armorkit seam contract is not affected.

## Client check

Six private tours on 2026-12-23 showed 17 heads on the Human, Orc and Dwarf male and the Human, Elf and Troll female Fit
bodies (the Human male tour stopped at its time limit after two heads). Face, neck and chest have one tone and the slit at
the nape is gone. The Large bodies share the same neck textures; a second
check on 2026-12-23 toured them for all five races and both sexes, and face, neck and chest match there too.

![Six heads before and after, three-quarter and rear](neck-tone/client.jpg)

## Guards

- `python tools/heads/neck_tone.py check` compares all twenty bodies; `test_neck_tone.py` runs it on the published pack.
- `head_setup` refuses a workspace `bodySkinReferences` neck whose shade is not the published body's. Copy the new
  `srn_body` necks into existing head workspaces before the next batch.
- A head set up earlier holds its own copy in `inputs/body-skin.plt`. Rewriting its manifest and `publish_library.py stage`
  refuse an old one: copy the new neck there, update its SHA-256 under `inputs.bodySkin` in the head's `overrides.json`,
  write the manifest again and rerun the palette stage. `stage` reads the shade from the palette receipt behind the
  reviewed texture, so replacing the copy alone is not enough.

## Neck-slot pieces

Three published pieces carry their own copy of the neck skin in their tint texture: the badge lanyard (`neck2000`,
`srn_parts`), the vendor's cap (`neck4020`, `srn_vendor`) and the office lanyard (`neck5010`, `srn_office`). The new skin was
laid into them on 2026-12-23 with `python -m tools.armorkit neck-skin`: 42 files for 60 pieces, 119 to 145 on men and 99 to 128
on women. The pieces' own texels, models and maps are unchanged. No other pack holds a copy of the old skin.

After any later change to a `neck001.plt`, run that command again. `test_neck_skin.py` fails until it is run.

A client run on 2026-12-23 showed a Human man and woman wearing each piece on a bare body: face, neck and chest have one tone.
Rows: lanyard 2000, office lanyard 5010, cap 4020.

![Man and woman wearing the three neck pieces](neck-tone/neck-pieces.jpg)

## Garment necks

The female necks 002 to 007 in `srn_armor` name the body's `neck001` texture and follow by themselves. The male necks 003, 005
and 006 have a collar with bare skin above it (two fifths of the neck) and named the base game's textures, whose skin is at
87 and 88 against the body's 145. In the client that showed as a darker, redder band on the Orc and a sliver under the Human jaw.

Since 2026-12-23 `srn_armor` carries its own `pmh0_neck003`, `005` and `006.plt`. Only the skin texels differ from the base
game's: their median is the body neck's and the painted muscles are flattened to within 4 shades. Collar texels and channels are
the base game's. Only neck models draw these textures, the base game's Human and race necks among them, so Human men get the
fix too.

Run `python tools/heads/neck_tone.py garments` after a change to the male `neck001.plt`; `test_neck_tone.py` fails until then.
After an `armor-publish`, which starts from an empty pack, run it with `--stock` and a folder of the base game's three files.

![Before and after](neck-tone/garment-necks.jpg)

Left as they are:

- 002 names a base-game texture too (skin at 69), but the client drew the body's bare neck for it on the Human, Orc and Dwarf.
- 004 has no skin in its texture.
- 063 (skin at 101) and the female 099 (70) belong to stock outfits whose chest and arms are painted in the same dark, blotched
  or shaded skin. Worn alone on a bare body they do look darker.
