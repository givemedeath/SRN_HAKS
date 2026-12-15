# Tailor Toolkit (tools/tailorkit)

## Overview
The `tools/tailorkit` package builds clothes procedurally from the body itself rather than from a generated reference
image: each garment part is the body's own part stood off its skin, shaped to armorkit's seam contract, draped as cloth in
Blender when one is given, painted procedurally and gated as armorkit gates a bake. Its pilot is the street vendor
(4020, `docs/armorkit/looks/street-vendor.json`). It imports armorkit's foundation (registry, seam contract, split,
bake gates, texture and export, head envelopes, client checks) and adds nothing to it; armorkit does not import it.

## Workflow
TailorKit turns a concept sheet into a finished, procedurally built outfit registered with armorkit (user, 2026-12-05):

1. **Concept sheet to design.** Read the sheet's garments, materials and colours into the outfit's look
   (`docs/armorkit/looks/<model>.json`: per-part colour channels and blueprints) and its design document
   (`docs/tailorkit/designs/<model>.json`, `[design.py:load]`: its garments, their kinds and settings, and its
   variants), which the user approves before it is built. A setting no builder has yet is refused
   (`[tailor.py:unbuilt_settings]`).
2. **Build** each garment on the Human bodies (`build`), gated as armorkit gates a bake.
3. **Check in the client** with armorkit's `poses` (`--look`, short runs with `--poses`/`--views`, `walking`/`running`
   for what swings), and iterate.
4. **Register with armorkit.** The outfit's registry parts are kept with the kit
   (`outfits/<model>.parts.json`: slot, number, tiers and channels on all twenty bodies; no colours, since a built outfit
   is `drawn` and suggests none). `registry REGISTRY` writes the repository's registry with them added
   (`[register.py:registered]`): armorkit's `publish` reads the repository's own registry as what is already published
   and writes the new one in its place, so they never go into `docs/armorkit/parts-registry.json` by hand. Build every
   body, write the ledger of the builds (`ledger`), then publish with armorkit: `python -m tools.armorkit publish
   REGISTRY --bake OUTPUT --bake OUTPUT/4021 ... --stock FOLDER --record street-vendor=LEDGER --look
   docs/armorkit/looks/street-vendor.json`, `--trial ROOT --build` first for the client check, and a `PROVENANCE.md`
   entry before the real one. A variant (the dirty apron, the apron alone, the splash apron) is a bake of its own at its number, `OUTPUT/<number>/`
   (`[tailor.py:write_variant]`). Before a build is written, every end is held to the seam contract as armorkit's gate
   reads it (`[tailor.py:held_to_contract]`, `[tailor.py:reached]`), and faces the compiler would drop are left out
   (`[tailor.py:collapsed]`). *The street vendor (4020-4023) and its puffer jacket (robe 4020, 4021) are published on all twenty bodies
   (2026-12-09): the outfit in `srn_vendor`, the jacket in `srn_robe`; so is the bartender (4010, `srn_vendor`), built from its design
   document, with `--model bartender` to `ledger` and `registry`.*

## Interface
- `[__main__.py:main]` - Command line: `python -m tools.tailorkit build OUTPUT --design street-vendor [--number 4020] --body pmh0 --body-pack srn_body --body-textures srn_body_tex --xatlas FOLDER [--nwn-root GAME --pack srn_parts --pack srn_robe --pack srn_vendor] [--blender BLENDER]` builds the outfit on one body, writes its parts (compiled with `--nwn-root`; the belt and neck parts are skins and ship as ASCII) and `OUTPUT/bake.json`, and exits 1 when a gate fails. Each build's record (`bake.json`) also says how it was built (`[tailor.py:built]`: commit, a digest of the kit's code, the body model's hash, options), and the variant is written beside it as `OUTPUT/<number>/`. `python -m tools.tailorkit ledger LEDGER --bake OUTPUT --bake OUTPUT/4021 ...` writes the ledger of the builds (`[tailor.py:ledger]`) that armorkit's `publish --record street-vendor=LEDGER` pins, and `python -m tools.tailorkit registry REGISTRY [--model street-vendor]` the registry its `publish REGISTRY` takes (`[register.py:registered]`). Look at it in the client with armorkit's `poses` command (`--look docs/armorkit/looks/street-vendor.json`, `--poses`/`--views` for a short run).
- `[design.py:load]` / `[design.py:validate]` - An outfit's design document, read, checked and filled with its kinds' defaults (`DEFAULTS`); `[design.py:digest]` is recorded in each build.
- `[tailor.py:run]` - Clothes cut from the body itself (pilot: the street vendor 4020): the work shirt (its hood, `[tailor.py:hood]`, left off since 2026-12-07), the protective sleeves cut from the forearm below the elbow and the gloves (`[tailor.py:arms]`, skin-tight at the wrist), trousers and work boots (`[boot.py:Last]`: the shoe pushed onto a last with a toe box, on a slab sole of its own), each part the body's own stood off its skin and brought to the seam contract, the trouser legs then let fall as cloth in Blender when one is given (`[drape.py:drape]`, `run(blender=...)`; Blender's results are kept in `.tmp/tailorkit-drape` by their inputs' hash, so a rebuild that changes nothing draped skips it); on the belt slot the bib apron (`[bib.py:made]`, one skin weighted to the chest, the pelvis and both thighs so it follows the legs) together with the utility belt and its pouches, sauce bottles (`[utility.py:made]`, rigid) and towel (a danglymesh hung over the hip, its lower three quarters swinging: `[utility.py:hang]`, `[bib.py:towel_held]`), one texture and six shared channels (`[bib.py:write_belt]`), shipped as ASCII, with its variants at the next numbers: the apron dirty (4021), alone without the utility belt (4022) and coated, splash-resistant, alone (4023, `coated`; its blueprint colours it black over the look's colours); the apron's bib and skirt are closed under a waistband tied behind in a bow (`[bib.py:waistband]`); on the neck slot the work cap alone (`[cap.py:made]`, a skin on the head bone, shaped on the race's head envelope drawn in to a head's size, `SNUG`: hair may clip through). Each part uses every colour channel its own materials justify (user, 2026-12-05).
- `[boot.py:Last]` / `[boot.py:slab]` - The work boot: the foot pushed onto a last with a toe box, on a slab sole of its own with a welt, arch and toe spring.
- `[drape.py:drape]` - Garment parts let fall as cloth in Blender (`drape_blender.py`), each over its own body part, held at its joint planes; results kept in `.tmp/tailorkit-drape` by their inputs' hash.
- `[bib.py:made]` / `[bib.py:write_belt]` - The bib apron, a skin weighted to the chest, pelvis and thighs, written with the utility belt (`[utility.py:made]`) on the belt slot: one texture, six shared channels (`BELT_CHANNELS`); the towel a danglymesh (`[bib.py:towel_held]`), except over a leather apron (the bartender), where the belt, its knot and the towel are weighted as the apron under them.
- `[jacket.py:write]` - The puffer jacket on the robe slot (robe 4020; `python -m tools.tailorkit jacket OUTPUT --number 4020 --body pmh0 --body-pack srn_body --xatlas FOLDER --donor pmh0_robe221.mdl --over VENDOR_BUILD/resources --animations STOCK_ANIMATIONS`): SWLOR's robe 221 read with its weights and A-posed (`[jacket.py:base]`, sleeves cut finer for the rig, `[jacket.py:refined]`), fitted by armorkit's robe rig over the vendor's shirt and trousers (`robe.rig`), squared off with a straight hem (`[jacket.py:boxed]`) run straight round (`[jacket.py:levelled]`), its sleeves drawn up so the cuffs end at the wrists (`[jacket.py:cuffed]`), rebuilt in rows that follow its baffles, every stitch line and crest an edge (`[jacket.py:rowed]`, its points laid back on the fitted surface, `[jacket.py:on_surface]`; about 7,000 triangles on the slim bodies), puffed into baffles (`[jacket.py:puffed]`), rested standing as the body's idle holds its arms (`[jacket.py:stood]`, the base game's animations) and parted at the armholes, each sleeve on its arm alone and the trunk on the torso alone, outside the sleeves' tops (the model's supermodel is the body's robe overlay), the armholes closed by panels on the shirt's shoulders and each sleeve rebuilt above its first whole ring as a tube centred on the sleeve into the shoulder, its top drawn in wherever a base-game clip would carry it out of the trunk (`[jacket.py:tops_in]`) (`[jacket.py:apart]`, `[jacket.py:unposed]`: the arms raised roll the upper arms 144 degrees, and blended sleeves came out thin and twisted), and painted (`[jacket.py:paint]`: nylon shell, knit collar, cuffs and hem, zip). It hides the arms; the shirt is drawn under it. With `--open` it is worn open (robe 4021: `[jacket.py:opened_front]` cuts its front in a V with straight edges, `[jacket.py:lined_front]` lines the fronts' walls and joins the lining at each edge, half a zip down each). Its bake goes to the ledger beside the outfit's (`OUTPUT` = `VENDOR_BUILD/robe`).
- `[cap.py:made]` / `[cap.py:write]` - The work cap, a ballcap skinned to the head bone in the neck part beside the body's neck, sized from armorkit's head envelope (`SNUG`, `GROWN`).

## Tests
`python -m unittest tools.tailorkit.test_apron tools.tailorkit.test_boot_drape tools.tailorkit.test_cap tools.tailorkit.test_design tools.tailorkit.test_jacket tools.tailorkit.test_record`
