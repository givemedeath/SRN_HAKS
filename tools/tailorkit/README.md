# Tailor Toolkit (tools/tailorkit)

For the nine reviewed puffer and blazer builds, see [production staging](../../docs/tailorkit/coat-production.md).

## Overview
The `tools/tailorkit` package builds clothes procedurally from the body itself rather than from a generated reference
image: each garment part is the body's own part stood off its skin, shaped to armorkit's seam contract, draped as cloth in
Blender when one is given, painted procedurally and gated as armorkit gates a bake. Its pilot is the street vendor
(4020, `docs/armorkit/looks/street-vendor.json`). It imports armorkit's foundation (registry, seam contract, split,
bake gates, texture and export, head envelopes, client checks) and adds nothing to it; armorkit does not import it.

## Workflow

For coat comparisons use the [Blender 5.2.1 baseline](../../docs/tailorkit/coat-baseline.md).
`python -m tools.tailorkit.coat_baseline` verifies or rebuilds both outfits and their coats against the pinned resources.

### Offline coat review

Add `--sheet` to `jacket` to draw `OUTPUT/review.png` after the build gates pass. Keep the review outside
`resources/` so the five publishable files are identical with or without a sheet. For example, with the
[baseline inputs and runtime](../../docs/tailorkit/coat-baseline.md#reproduce-or-verify) in a preview shell,
run the following with four threads.

```powershell
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '4'
& $python -B -m tools.tailorkit jacket .tmp/review/pmh0/coat5010 --sheet `
    --body pmh0 --body-pack srn_body --xatlas (Join-Path $tools 'xatlas-0.0.11') `
    --donor "$inputs/donor/ascii/pmh0_robe221.mdl" --animations "$inputs/animations" `
    --kind blazer --model office --number 5010 --open --over-number 5010 `
    --over "$inputs/base/pmh0/office/resources"
```

The sheet pairs front and left views of all nine ArmorKit review poses. Each label gives the clip, time
and percentage of jacket vertices inside the sampled body parts. The command also returns the per-clip
fractions in `inside`. The review substitutes the compiled under-outfit parts used by `robe.worn_under`
when supplied. It omits the upper arms and forearms hidden by the robe, and excludes hands and feet
from the count. Missing poses fail the requested review.
Use the sheet to inspect shape and intersections. Material appearance and motion still need client review.
The normal `armorkit robe review` path retains its whole-chain stretch scan.

### Coat iteration timings

Two serial `coat_baseline --profile` runs on Human male over the same verified 5.2.1 outfits gave the
following seconds before (main `41a49c7af`) and after the spreading and texel changes. Both runs
matched all ten pinned resource hashes. The wall times include process startup. Function times are
cumulative cProfile seconds across all calls. The sheet was off.

| Coat | Wall time | Spreading | Texel interpolation | Grain |
|---|---:|---:|---:|---:|
| Closed puffer 4020 | 96.5 → 57.3 | 30.54 → 0.39 | 9.81 → 2.99 | 19.18 → 18.29 |
| Blazer 5010 | 96.2 → 81.1 | 15.53 → 0.38 | 9.31 → 3.05 | 25.83 → 30.49 |

Spreading computes each texel's first fill pass by Manhattan distance, follows the original neighbour
priority through ties and copies each layer once. A jacket now interpolates its ten marks and occlusion
from one set of face corners and weights. Grain and fit are unchanged. Their timings illustrate why
a single pair of profiles can locate a bottleneck but cannot predict the saving on every run.

### Outfit workflow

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
   body, write the ledger of the builds (`ledger`; it refuses a robe's bake that hides other body parts than its
   registered part lists, since the game hides what the part lists), then publish with armorkit: `python -m tools.armorkit publish
   REGISTRY --bake OUTPUT --bake OUTPUT/4021 ... --stock FOLDER --record street-vendor=LEDGER --look
   docs/armorkit/looks/street-vendor.json`, `--trial ROOT --build` first for the client check, and a `PROVENANCE.md`
   entry before the real one; a republish brings that entry up to date too, the commit its builds record (`bake.json`,
   `build.commit`) named in it. `publish` refuses parts that are published already, so a republish of rebuilt bodies
   first takes the publication's own files out of the working tree (`git revert -n <publication commit>`, then
   `git checkout HEAD --` the files written by hand in that commit: `hakbuilder.json`, the docs, this file), runs
   `registry` and `publish` again (`--trial` into a new folder first), and ends with `git revert --quit` and a commit;
   what then differs from the last publication is what the rebuild changed (the office worker's Trolls, 2026-12-18). A variant (the dirty apron, the apron alone, the splash apron) is a bake of its own at its number, `OUTPUT/<number>/`
   (`[tailor.py:write_variant]`). Before a build is written, every end is held to the seam contract as armorkit's gate
   reads it (`[tailor.py:held_to_contract]`, `[tailor.py:reached]`), and faces the compiler would drop are left out
   (`[tailor.py:collapsed]`). *The street vendor (4020-4023) and its puffer jacket (robe 4020, 4021) are published on all twenty bodies
   (2026-12-09): the outfit in `srn_vendor`, the jacket in `srn_robe`; so is the bartender (4010, `srn_vendor`), built from its design
   document, with `--model bartender` to `ledger` and `registry`. The office worker (5010, `--design office`, `--model office`; its
   own pack `srn_office`) is published on all twenty bodies the same way (2026-12-17): a dress shirt and tie, dress trousers, derby shoes, a
   dress belt alone on the belt slot and its own badge lanyard on the neck slot; with them a blazer on the robe slot (robe 5010,
   `jacket --kind blazer --model office --open`, in `srn_robe`) and the belt with a shoulder bag (belt 5011, the design's
   variant `shoulder bag`).*

## Interface
- `[__main__.py:main]` - Command line: `python -m tools.tailorkit build OUTPUT --design street-vendor [--number 4020] --body pmh0 --body-pack srn_body --body-textures srn_body_tex --xatlas FOLDER [--nwn-root GAME --pack srn_parts --pack srn_robe --pack srn_vendor] [--blender BLENDER]` builds the outfit on one body, writes its parts (compiled with `--nwn-root`; the belt and neck parts are skins and ship as ASCII) and `OUTPUT/bake.json`, and exits 1 when a gate fails. Each build's record (`bake.json`) also says how it was built (`[tailor.py:built]`: commit, a digest of the kit's code, the body model's hash, options), and the variant is written beside it as `OUTPUT/<number>/`. `python -m tools.tailorkit ledger LEDGER --bake OUTPUT --bake OUTPUT/4021 ...` writes the ledger of the builds (`[tailor.py:ledger]`) that armorkit's `publish --record street-vendor=LEDGER` pins, and `python -m tools.tailorkit registry REGISTRY [--model street-vendor]` the registry its `publish REGISTRY` takes (`[register.py:registered]`). Look at it in the client with armorkit's `poses` command (`--look docs/armorkit/looks/street-vendor.json`, `--poses`/`--views` for a short run).
- `[design.py:load]` / `[design.py:validate]` - An outfit's design document, read, checked and filled with its kinds' defaults (`DEFAULTS`); `[design.py:digest]` is recorded in each build.
- `[tailor.py:run]` - Clothes cut from the body itself (pilot: the street vendor 4020): the work shirt (its hood, `[tailor.py:hood]`, left off since 2026-12-07), the protective sleeves cut from the forearm below the elbow and the gloves (`[tailor.py:arms]`, skin-tight at the wrist), trousers and work boots (`[boot.py:Last]`: the shoe pushed onto a last with a toe box, on a slab sole of its own), each part the body's own stood off its skin and brought to the seam contract, the trouser legs then let fall as cloth in Blender when one is given (`[drape.py:drape]`, `run(blender=...)`; Blender's results are kept in `.tmp/tailorkit-drape` by their inputs' hash, so a rebuild that changes nothing draped skips it); on the belt slot the bib apron (`[bib.py:made]`, one skin weighted to the chest, the pelvis and both thighs so it follows the legs) together with the utility belt and its pouches, sauce bottles (`[utility.py:made]`, rigid) and towel (a danglymesh hung over the hip, its lower three quarters swinging: `[utility.py:hang]`, `[bib.py:towel_held]`), one texture and six shared channels (`[bib.py:write_belt]`), shipped as ASCII, with its variants at the next numbers: the apron dirty (4021), alone without the utility belt (4022) and coated, splash-resistant, alone (4023, `coated`; its blueprint colours it black over the look's colours); the apron's bib and skirt are closed under a waistband tied behind in a bow (`[bib.py:waistband]`); on the neck slot the work cap alone (`[cap.py:made]`, a skin on the head bone, shaped on the race's head envelope drawn in to a head's size, `SNUG`: hair may clip through). Each part uses every colour channel its own materials justify (user, 2026-12-05).
- `[boot.py:Last]` / `[boot.py:slab]` - The work boot: the foot pushed onto a last with a toe box, on a slab sole of its own with a welt, arch and toe spring. A kind of shoe is the same last with some measures its own (`boot.STYLES`: the derby shoe, lower, on a thin sole).
- Dress clothes (the office worker, 5010): a `dress shirt` has its sleeves set in (`[tailor.py:shirt]` `set_in`: only what the chest hides is drawn on deeper, so the sleeve's top keeps the arm's round), its shoulders carried out over the sleeves' heads (`[tailor.py:yoked]`, the shoulders' ends held to the contract again after it), a collar, a button strip, a patch pocket and a necktie hung on its front (`[tailor.py:necktie]`); `dress trousers` have a pressed crease, slant front pockets fitted to what of the hips faces forward (`POCKET_IN`) and welt pockets behind; dark cloth on the neutral grey row is drawn with its grain and wear at `tailor.EVEN` of their strength. Without an apron the shirt's hem and the trousers' seat are seen, so their lines are evened (`[tailor.py:tidied]`, `[tailor.py:one_line]`) and each thigh's top drawn in under the seat (`[tailor.py:drawn_under]`). A body part with a lining inside it (the Human and Elf female's pelvis) is read by `[tailor.py:wound]` and cut from its skin alone (`[tailor.py:unlined]`, its holes closed: `loops(touching=True)`). The belt slot holds a dress belt alone (`[utility.py:made]` `dress`, `[bib.py:write_strap]`: a skin on the pelvis's bone) and the neck slot the outfit's own badge lanyard (`tools.armorkit.lanyard`, laid over the shirt and tie). On a Troll each dress shirt's sleeve is cut as a tube (`[tailor.py:sleeves_slimmed]`, `SLIM`: no ring of it wider than 0.215 of the upper arm's length, after the cloth fell and before the seams are held): his upper arm is a barrel 27 cm across, and cloth 1.5 cm off it all round read as a balloon. The cut is by the shirt's kind and the race: the other races' sleeves are left, and so are the work shirts on a Troll, published as built.
- Long sleeves (2026-12-22): a shirt whose `sleeve` is `to` 1.0 and `end` `long`, with `shirt sleeves` on the forearms (`[tailor.py:unbuilt_settings]` asks for all three together). The upper arm's part is then the whole arm, no skin left on it, its end at the elbow an over end of the contract's (`[tailor.py:shirt]`); the forearm's is the body's forearm cut as cloth (`[tailor.py:long_sleeves]`, `fitted`), its top drawn out under the upper sleeve as a shin's is under the thigh, its wrist closed on the hand, the body's own or a glove; its cuff is drawn on it, `buttoned` or `elastic`, and a reflective `band` if asked (`[tailor.py:paint_sleeve]`). Gloves also go on bare forearms, each cuff drawn in under the forearm's own skin.
- Uniforms and street clothes (2026-12-22), new kinds beside the published ones, whose settings and output they leave as they were (`docs/tailorkit/coat-baseline-v1.json` pins the street vendor's and the office worker's designs): a `uniform shirt` is the work shirt's cut with a `zip` or buttons, a pocket on either side or `both`, shoulder patches, a `name` tape, a `badge` and a `hi-vis` vest drawn over it (`[tailor.py:paint]`, `VESTS`: the vest in the second leather, drawn bright whatever the shirt, its reflective bands in the second cloth); a `tee` is a jersey with a ribbed neck and a `hoodie` a zipped fleece with its hood, a pouch pocket and drawstrings, either under a `cut-off` if asked, a sleeveless jacket hanging open, studded, a gang's patch and rockers on its back in the second metal; `uniform trousers` are work trousers with or without `cargo` pockets, reflective `bands` round the shins (the first leather), strapped `knee_pads` (the second leather) and a cook's `check`; `street trousers` add a `stripe` down each leg (a leg's first leather, the pelvis's second: `tailor.TRIM_LEG`), a `bandana` round the right thigh (the first cloth) and a wallet `chain` (`[tailor.py:paint_trousers]`); `sneakers` are a third shoe on the work boot's last (`boot.STYLES`).
- Shoulders: every shirt kind but the work shirt has its sleeves set in and its shoulders carried out over them (`tailor.YOKED`, `[tailor.py:yoked]`), as the dress shirt's were made to be; the work shirt's published builds keep theirs.
- Sized to the wearer: on the kinds added on 2026-12-22 (`tailor.SIZED`) a vest's armholes and bands, a back patch, a pocket, a name tape, a badge and a pouch are scaled by the wearer's shoulder span and torso height against the Human male's (`tailor.BUILD`); the work shirt and the dress shirt keep their measures, their builds being published.
- No cloth in a metal channel: the client draws a metal channel as metal, near black under a dark sky, so reflective tape, a vest and a stripe are in cloth or leather channels and only studs, snaps, zips, badges and a lit patch are metal (client, 2026-12-22).
- Glow (user, 2026-12-22: "let's not be afraid to add glow to parts of outfits when and where appropriate"): a design's `glow` names a colour and, by fitted part, the channel that is lit (`[design.py:validate]`: `{"colour": [1.0, 0.18, 0.72], "channels": {"chest": "cloth2", "leg": "metal2"}}`). What the part draws in that channel is written as an illumination map, `<model>i.tga`, bound as the material's `texture5` (`[tailor.py:laid_part]`, `[tailor.py:write_part]`); armorkit's `publish` carries every map a material names. The lit colour is the build's, not the wearer's: an item's colour for that channel should be near it.
- `[drape.py:drape]` - Garment parts let fall as cloth in Blender (`drape_blender.py`), each over its own body part, held at its joint planes; results kept in `.tmp/tailorkit-drape` by their inputs' hash.
- `[bib.py:made]` / `[bib.py:write_belt]` - The bib apron, a skin weighted to the chest, pelvis and thighs, written with the utility belt (`[utility.py:made]`) on the belt slot: one texture, six shared channels (`BELT_CHANNELS`); the towel a danglymesh (`[bib.py:towel_held]`), except over a leather apron (the bartender), where the belt, its knot and the towel are weighted as the apron under them.
- `[jacket.py:write]` - The puffer jacket on the robe slot (robe 4020; `python -m tools.tailorkit jacket OUTPUT --number 4020 --body pmh0 --body-pack srn_body --xatlas FOLDER --donor pmh0_robe221.mdl --over VENDOR_BUILD/resources --animations STOCK_ANIMATIONS`): SWLOR's robe 221 read with its weights and A-posed (`[jacket.py:base]`, sleeves cut finer for the rig, `[jacket.py:refined]`), fitted by armorkit's robe rig over the vendor's shirt and trousers (`robe.rig`), squared off with a straight hem (`[jacket.py:boxed]`) run straight round (`[jacket.py:levelled]`), its sleeves drawn up so the cuffs end at the wrists (`[jacket.py:cuffed]`), rebuilt in rows that follow its baffles, every stitch line and crest an edge (`[jacket.py:rowed]`, its points laid back on the fitted surface, `[jacket.py:on_surface]`; about 7,000 triangles on the slim bodies), puffed into baffles (`[jacket.py:puffed]`), rested standing as the body's idle holds its arms (`[jacket.py:stood]`, the base game's animations) and parted at the armholes, each sleeve on its arm alone and the trunk on the torso alone, outside the sleeves' tops (the model's supermodel is the body's robe overlay), the trunk cut at each shoulder joint and each sleeve rebuilt above its first whole ring as the body's own upper arm is built, ending in a ball centred on the shoulder joint that stays where it is however the arm turns; the trunk's armhole is drawn in onto that ball, clear of the shirt, and closed behind it by a panel on the shirt's shoulder (`BALL`, `ARMHOLE_IN`); below its ball each sleeve is set round its own arm's bones to the middle of the forearm, round, evened along the arm and clear of the arm under it (`[jacket.py:sleeve_centred]`, `CENTRED`: the donor's sleeve stood 4 to 7 cm out of its arm's line and bent in a wave at the elbow), and where it begins inside the elbow's bend the rings above bend on with it (`[jacket.py:apart]`, `[jacket.py:unposed]`: the arms raised roll the upper arms 144 degrees, and blended sleeves came out thin and twisted), and painted (`[jacket.py:paint]`: nylon shell, knit collar, cuffs and hem, zip). It hides the arms; the shirt is drawn under it. With `--open` it is worn open (robe 4021: `[jacket.py:opened_front]` cuts its front in a V with straight edges, `[jacket.py:lined_front]` lines the fronts' walls and joins the lining at each edge, half a zip down each). Its bake goes to the ledger beside the outfit's (`OUTPUT` = `VENDOR_BUILD/robe`).
- `[jacket.py:paint_blazer]` - A blazer (`jacket --kind blazer`, `jacket.KINDS`; the office worker's, robe 5010) is the puffer's coat cut another way: no baffles (it stands off what is worn evenly), its stand collar laid down so the shirt's shows over it (`[jacket.py:collar_flat]`), its fronts hanging apart as an unbuttoned jacket's (`KINDS['blazer']['open']`), painted as the dress trousers' wool with notched lapels, two buttons and their holes, flap pockets, a chest welt, a back seam and vent and cuff buttons; its lining, behind the fronts alone, in the second cloth and its buttons in the first leather. Without rows to hide them, the creases the fit leaves where the arms' share of the trunk is rested to hanging are pressed out last (`[jacket.py:trunk_pressed]`, the lining carried with the outside; nothing round an armhole is held, neither what `apart` closed in there nor the armhole's rim, since held they left a comb of ridges and a saw-toothed rim beside the sleeve), and below the waist its trunk follows the hips, not the chest (`[jacket.py:skirted]`), so its hem stays on the seat sitting. The puffer has neither (`KINDS`). On a Troll its trunk is closed in all round (`[jacket.py:closed_in]`, `FITTED`) to 3 cm outside the shirt and trousers, hanging plumb below whatever holds it out above: sized round the chest's depth the donor's back stood 15 to 18 cm behind his shirt. Not let into the hollows under the shoulder blades (a dent at the waist), nor spanned straight to the pelvis' lowest reach (the hem clung to the seat and stood in spikes). The map of what is worn is read round its angle alone: read round its height too, the pelvis' lowest rows stood in its top ones and held the trunk out by the neck (test: `test_what_stands_out_at_the_foot_of_what_is_worn_does_not_hold_the_trunk_out_from_the_top`). The shoulder balls stay the body's own.
- `[bag.py:made]` / `[bag.py:write]` - The shoulder bag (the office worker's belt 5011): a canvas messenger bag on the right hip, its webbing strap over the right shoulder, on the belt slot with the dress belt, all one skin (the bag on the pelvis, the strap on the chest above the waist). The strap lies as a taut one does: the convex outline of what a plane through the shoulder's top and the bag's two ends cuts from what is worn and from the right sleeve (`[bag.py:strap_path]`), crossing the shoulder three quarters of the way out to its joint (`SHOULDER`), flat on the cloth where it lies on it (`FLAT`) and bent round an arc where a free run leaves it (`BEND`). It is an accessory: nothing is fitted to keep the arm out of the bag, which hangs where the hand does (Human male idle 1.3 cm in its outer face, female 3 cm; walking, through it). A design asks for it as a belt variant with `bag` (only of an outfit without an apron).
- `[cap.py:made]` / `[cap.py:write]` - The work cap, a ballcap skinned to the head bone in the neck part beside the body's neck, sized from armorkit's head envelope (`SNUG`, `GROWN`).

## Tests
`python -m unittest tools.tailorkit.test_apron tools.tailorkit.test_bag tools.tailorkit.test_boot_drape tools.tailorkit.test_cap tools.tailorkit.test_coat_baseline tools.tailorkit.test_design tools.tailorkit.test_jacket tools.tailorkit.test_record tools.tailorkit.test_shirt tools.tailorkit.test_uniform`
