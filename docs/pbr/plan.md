# PBR upfit plan

User-approved 2026-11-28. This is the copy agents follow; the reader's copy is the plan doc linked from the PR.
Later user directions supersede this file; record them here when they land.

## Goal

Give what players see a NWN:EE material (`.mtr`) with normal and roughness maps, for three goals the user named
together: one consistent look across old and new content, surfaces that respond to night lighting, and one
material standard every kit emits.

## Scope

| In scope | Models |
| --- | --- |
| Tile models used by `srx01.set` and `srx02.set`, in whatever pack they live | 2,286 |
| Placeables listed in `srn_2da/placeables.2da` (`srn_placeable`), plus unlisted models a listed one depends on | 4,721 |
| `srn_envprop` props without a material | 280 total in `docs/additions/catalog.json` (178 at plan start), most done |
| Doors (`srn_door`) and weapons (`srn_weapon`) | 273 |

Out of scope: tile packs the srx sets do not use (srx01 and srx02 replace every other tileset), unlisted
placeables nothing depends on, armorkit outfits and accessories (armorkit owns their bakes), the locked c8
bodies, heads, and stock content.

## Map standard

- One `.mtr` per texture, named like it. `renderhint NormalAndSpecMapped`; `Metallicness` set per material kind.
- `texture0` the colour map, de-lit: painted shadows and highlights removed. A de-lit texture is a new version;
  the original stays unchanged.
- `texture1` normal map and `texture3` greyscale roughness at half the colour resolution, capped at 1K. Full
  resolution only where a review asks for it. Height (`texture4`) only for relief visible at walking distance;
  glow (`texture5`) by the existing envkit rules.
- PLT textures keep their channels; the material carries only the extra maps.
- Two tiers. Generated: maps derived from the de-lit colour map by script, for background props and tile
  filler; one family-level review, no per-item look. Baked: a local image-to-normal model on the shared ComfyUI,
  reviewed per family, with Codex redraws only where it fails; for street floors and walls at eye level, doors,
  weapons and props players stand next to.

## Packs

Packs stay under 2 GiB; splits are acceptable. The pinned builder (`nwn_erf`, neverwinter.nim 2.1.2) refuses an
ERF past 2 GiB, and the client cannot read past it either.

Phase 0 probe, 2026-11-28 (`tools/pbr/pack_limit_probe.py`, NWN:EE 8193.37): a 3.84 GiB test hak loaded
without an error, and the 2DA marker at 2.3 KB read back. The markers at 2.03 GiB and 3.84 GiB came back empty,
and the client log said nothing. A pack past 2 GiB therefore loses every resource stored beyond 2 GiB, silently.
The builder stays as it is, and the 4 GiB packs the user asked for are not possible.

Split plan (user-approved 2026-11-28): a pack that would pass its limit gets a companion pack holding only its new
maps, its `.mtr` files and its de-lit colour textures, listed above the original in every module's pack list
(`srn_plc_pbr` above `srn_placeable`). The original pack does not change: its models, palette and original
colour textures stay where they are, and dropping the companion from a pack list turns the upfit off. Each
companion keeps the 1,900 MiB build margin envkit uses.

How a companion is set up (first used in the pilot):

- Register it in `hakbuilder.json` `HakList`, and declare it in `Overlays` as `{"Pack": "srn_plc_pbr", "Over":
  "srn_placeable"}`. A picture or material the two share (`.dds`, `.tga`, `.plt`, `.mtr`, `.txi`) is then an expected
  override without an `ExpectedOverrides` entry each (`tools/Test-Repository.ps1`). Any other shared file, such as a
  stray model or blueprint, still needs its own entry (user, 2026-11-29).
- Colour maps in the companion are DDS. With a TGA and a DDS of the same name, the client draws the DDS (client
  check, 2026-11-28), so a de-lit DDS replaces the base pack's TGA as well as its DDS.
- Every module lists the companion above its base pack.
- `tools/Test-Repository.ps1` refuses any pack over 1,900 MiB (files plus copies).

## Inventory

`python -m tools.pbr.inventory OUTPUT` lists the textures the in-scope models draw, which already have a material, and
what their maps add to each pack. First run, 2026-11-28, on `bfdc8937`:

- 4,771 textures: 3,731 to do, 909 with a material already, 131 only in the base game (their names would override
  stock content everywhere; decided per texture).
- The srx sets are mostly done: 896,000 of 1,008,000 m2 of their rendered tile surface already has a material from the
  srx01 and dgt04 work. 457 tile textures remain, many of them special (sky, water, glass, black fill).
- Placeables are the bulk: about 3,570 textures, all routed to `srn_plc_pbr` (about 1,400 MiB at the plan's
  resolution). `srn_placeable` stays unchanged.
- Every pack stays under its 1,900 MiB margin.

## De-lighting

A material spec's `delight` (0-1) takes the painted light and shade out of a texture before its maps are made
(`tools/tilekit/pictures.delit`). Each pixel moves by how far the broad brightness round it stands from the
texture's mean, held between half and twice. Fine detail and the mean colour stay, and empty (black or transparent)
atlas space is ignored. The pilot settles the default strength per family; 0.6 is the starting value.

## Baked relief

`tilekit bake` estimates a texture's normal map with MoGe-2 (`moge_2_vitl_normal_fp16`, already installed with
ComfyUI's own geometry nodes) on the shared ComfyUI. A spec texture with `baked: true` then takes that relief, with
`bakedDetail` (default 0.35) of the brightness-guessed fine relief laid over it (`tilekit material --baked FOLDER`).
First run, 2026-11-28, on three placeable textures: the model finds panels, frames and slats and leaves painted
patterns (camouflage, stains) flat, where the guess embosses them. It misses rivets and grain, which the detail share
restores. The bake took under a minute for all three.

## Compiled placeables

Phase 0 probe, 2026-11-28 (`tools/pbr/tangent_probe.py`): two of `srn_placeable`'s compiled-only models
(`p_x2x2cart`, `p_x1tewithpchute`) and an ASCII control (`shp_crate1_l`) were given tilekit `upscale` materials with
strong relief, and photographed in the client with and without them, in daylight. Both binaries draw the relief and
sheen with no black faces, seams or light from the wrong side, as the ASCII control does. Compiled placeables can take
materials without being compiled again.

Night run, 2026-11-29 (`tangent_probe --night`, `output/pbr/night-2`): the same three props at night, each lit in turn
by lamps front-left, front-right, west and east, with the baked materials of `bake-1` on the binaries. On both binaries
the relief and sheen move with the lamp as on the ASCII control: no black faces, no seams, no shading stuck in place
when the light changes side. One capture (parachute, east lamp) came late and showed the wrong prop; it is left out.
Under grazing light the parachute's painted camouflage edges read as raised ridges: the baked relief still embosses
some painted pattern (see Known issues). The run checks that tangents follow the light, not the sign of every bump;
a material with a known bump shape would settle that, and is not needed unless the pilot shows relief lit from the
wrong side.

## New weapons

Itemkit writes no materials today: it only keeps a new item's `.mtr` and `.dds` names free (`contracts.py`,
`firearms.py`, `shield_native.py`). `srn_weapon`'s 48 colour textures are plain TGA, no PLT, so they take the same
tilekit material as any other texture. Until itemkit gains its own step, a weapon published after the tooling lands
gets a tilekit material spec beside its publication: one entry per texture, `upscale` route, `baked` with `delight`,
built into `srn_weapon` itself (the pack has room). The spec is part of that weapon's publication evidence and its
client review. Folding this into `itemkit publish` waits for Phase 5, so no pinned itemkit code changes while
weapon jobs run. Older weapons are done in Phase 5.

## Known issues

Updated 2026-12-01, after Phase 5 and the follow-up below. The Phase 0 list it replaces is in git history.

- A companion DDS hides later edits to its base picture until it is rebuilt. `tools.pbr.check` catches it from
  `sources/srn_plc_pbr/bases.json`, which every companion build records (`check.record_bases`).
- De-lighting cannot tell baked shading from dark paint. Phase 1 built de-light 0.4/0.6/0.8 and baked-detail
  0.2/0.35/0.5 variants and kept 0.6 and 0.35; every later family used those, except doors (detail 0.25-0.35) and
  weapons (de-light 0.4). No family has its own setting.
- A `baked` texture cannot also be `redrawn`, `doubled` or `wrap: rows` (`tilekit` refuses the pair).
- Baking runs one ComfyUI job at a time on the shared GPU.
- The inventory finds a compiled model's textures by scanning for known names. A name that is also a map stem
  (`1_n`, `1_r`, `1_s`) or a common word (`default`) shows up as a texture to do; those are not textures. A texture
  reached only through a supermodel or a `.txi` can be missed.
- Stock texture names used by project models stay flat (decided per texture).
- The texture-memory gate was measured in Phase 1 as the size of the loaded HAK files. Re-measured after the
  follow-up (2026-12-01): every texture the srx01 set can draw, with its maps, is about 0.83 GiB on the GPU (418 MiB
  colour, 434 MiB maps, compressed sizes as stored), well under 3 GB.
- Phase 1 replaced the shared `glass` picture (`srn_door/glass.dds`, drawn by about 189 models: doors, tiles and
  placeables) with plain white at 64% opacity. The user chose the amber textured glass back (2026-12-01): the picture
  is restored from `1bb5e1384`; its material, TXI and maps stay. `docs/pbr/kept-pictures.json` holds its hash, and
  a test fails if a spec run puts another picture in its place.
- Weapons: each published TGA in `srn_weapon` has a de-lit DDS of the same name, which the game draws instead (a
  mean change of 2-5 of 255 levels). The TGAs and their hashes are unchanged. The user kept the DDS (2026-12-01).
- Reviews in Phase 4 were per batch (10 shots for each of 4A, 4B-4E and 4F-4G), not per family as the Phases list asks.
- Itemkit writes no materials (see New weapons).

## Guards

A confirmed mistake gets an automatic guard (user rule), recorded here.

| Mistake | Guard |
| --- | --- |
| A merge was committed and pushed with conflict markers in `tools/ci-test-durations.json` when the script resolving them failed (PR #211, 2026-11-29) | `Test-Repository.ps1` fails on a conflict marker in any tracked text file; a commit never follows a step whose result was not checked |
| The compiled-tile digest reads the companion's materials, but the tile reviews did not load the companion | `tilekit.review.HAKS` lists `srn_plc_pbr` above `srn_placeable`, loaded once `hakbuilder.json` registers it; a test fails when a pack of `compiled.BORROW` is missing from the reviews |
| An interrupted bake or enlargement left a picture without its record, which the next run refused | Both write the record first and the picture last by a rename (`material.kept_last`); a record alone is made again |
| The companion pack was initially named `srn_placeable_pbr` (17 chars), exceeding NWN's 16-char HAK resref limit (Phase 1, 2026-11-29) | Renamed to `srn_plc_pbr` (11 chars) across `hakbuilder.json`, `tools/`, and all module pack lists; `Test-Repository.ps1` enforces `srn_*` ≤ 16 chars |
| Review specs and module pack lists kept loading `srn_placeable` without `srn_plc_pbr` (24 lists, found 2026-12-01), so those reviews showed placeables without their materials | `tools/pbr/test_check.py` `PackLists` fails when any `haks` list under `docs/`, a test-module fixture, `tilekit.review.HAKS` or `envkit.toolset.HAKS` loads `srn_placeable` without the companion right above it |
| Textures were left without a material and not recorded as skipped: 17 for meshes without texture coordinates (Phase 4 counted 39 skips), the rest unexplained (found 2026-12-01) | `tools/pbr/uv_fill.py` gives such meshes coordinates; a texture left out of a phase is listed with its reason under the phase's results |
| `tools.pbr.check` passed meshes whose coordinates all sat on one point or one line, which give no tangents as none do (992 tile meshes, found by the review of PR 220) | `check.model_problems` uses `uv_fill`'s rule (`_mapped`); `tools/pbr/test_check.py` fails when a mesh with `tverts 1` passes |
| A picture the user chose to keep (the amber glass) could be replaced by running its phase's spec again (review of PR 220) | `docs/pbr/kept-pictures.json` records it by hash; `tools/pbr/test_check.py` `KeptPictures` fails when it changes |
| `Test-Repository.ps1` threw a PowerShell strict-mode `.Sum` error on an empty newly registered pack folder (Phase 1, 2026-11-29) | Guarded `$packBytes` with `$files.Count -gt 0` check before calling `Measure-Object -Property Length -Sum` |

## Phase 1 pilot results (user-approved 2026-11-29)

- **Companion pack**: `srn_plc_pbr` registered in `hakbuilder.json` (`HakList` + `Overlays` over `srn_placeable`), added above `srn_placeable` in all 9 module pack lists, and recorded in `PROVENANCE.md` and `sources/srn_plc_pbr/bases.json`. Built size: `6.44 MiB` (`srn_placeable.hak`: `1,709.47 MiB`; all packs well under 1,900 MiB).
- **`srx01` pilot family** (`docs/pbr/phase1-srx01-materials.json`): Arcology Plaza & Void Bridge — 6 textures (`floor01` [baked], `glass` [baked], `dgt04_chrome` [generated], `lab_win1` [generated], `arcology_win02` [generated], `mc_ring` [generated]; `impmodulesid5` is already the plain albedo/lamp texture for `imp_modules_id5.mtr` per `docs/tilesets/fcx01/blink.json`). Fixed missing UVs (`tverts` + `tface`) on 100 `gris3` meshes across 12 `srn_t_fcx01` `Void_Bridge` models and 34 `glass`/`dgt04_chrome` meshes across `srn_t_common`, `srn_t_dgt04`, `srn_door`, and 4 `srn_placeable` ASCII models; recompiled affected tiles (`tilekit compile --check`: 0 problems).
- **10 `srn_placeable` pilot props** (`docs/pbr/phase1-placeables-materials.json`, routed to `srn_plc_pbr`, `placeables.2da` unchanged):
  - Metal: `p_cratelrg01` (`t_cratelrg01`, baked), `p_x1x1briefcase` (`t_x1x1briefcase` / stem `t_x1briefcase`, baked), `jz_mpalet_02` (`jz_mpalet01`, generated).
  - Glass: `p_displaycase` (`t_displaycase` baked, `t_splaycaseglass` / stem `t_splaycglass` generated), `jz_alientube01` (`jz_xanal02a` baked, `jz_verre01` generated).
  - Plastic: `jz_font_01` (`jz_fontaine1`, baked), `udp-p-150` (`udp1-h5-sdg` / stem `udp1_h5_sdg`, generated).
  - Lit: `shp_light01` (`shp_metal01` baked, `shp_yellow` generated + glow), `p_vendingmach` (`t_vendingmach`, baked + glow + `_o`), `jz_sfp057` (`jz_sfp057` generated, `jz_sfp057s` generated + glow + `_o`).
- **Tuning**: Built `delight` 0.4 / 0.6 / 0.8 and `bakedDetail` 0.2 / 0.35 / 0.5 variants (`output/pbr/phase1/variants/`); working selection uses `delight: 0.6`, `bakedDetail: 0.35` with optional `metal` on `tilekit` `upscale`.
- **Client baseline vs. after** (`docs/tilesets/srx01/districts.json` 24×14 multi-district block + 10 pilot props, cap 200, VSync off, keyholing off, `FogClipDist 9999`; `output/pbr/phase1/baseline.json` and `after.json`):
  - Mean 6s FPS: **178.5 FPS** (`5.60 ms`) baseline → **180.0 FPS** (`5.56 ms`) after (**−0.8% frame time**, within the ≤ 10% gate; min 6s FPS 177 → 178).
  - Total loaded HAK footprint (all 9 packs): `2,844.57 MiB` (< 3 GB); `srn_plc_pbr.hak` adds `6.44 MiB`.
- **Client visual findings to review at gate**:
  - Compiled-only placeable tangents (`output/pbr/phase1/night-lamps/cmp-*.jpg` on `p_cratelrg01`, `jz_alientube01`, `jz_font_01`, `p_vendingmach`) respond cleanly to moving night lamps with no black faces or flipped normals.
  - `shp_light01` fluorescent bar (`shp_yellow`) glows cleanly at night; `p_displaycase`, `jz_mpalet_02`, `udp-p-150`, and `p_x1x1briefcase` read cleanly day and night.
  - **Vending machine glow fix (`aa15a5b`)**: `t_vendingmach` (`p_vendingmach`) initially used threshold-only `glow: {"above": 170}`, which caused light-painted spots on the antique housing to glow at night. Fixed by restricting glow to `glow.boxes` (`[0.02, 0.24, 0.30, 0.38]`, `gain: 1.35`, `above: 30`) on the marquee panel only; re-verified clean day and night in `output/pbr/phase1/crops/closeup-shot-04-day-vending-term.jpg` and `closeup-shot-11-night-vending-term.jpg`.
  - **Tooling note**: `tools/pbr/tangent_probe.py` passes no custom `stem` to `material.write`, so >14-char textures (`t_splaycaseglass`) fail unless shortened or swapped.

## Phase 2 results — srx01 tiles (user-approved 2026-11-30)

- **Scope audit (`srx01.set`)**: 408 tile textures total — 385 already had full PBR `.mtr` materials, 16 were intentionally skipped (7 stock-only textures, 3 solid black fills `dgt04_black` / `noir` / `gg_black`, 2 `arturo` water textures `tcn01_water01` / `tze01_water01`, 1 `cycle` walk sign `walk`, `impmodulesid5` console blink lamp texture per `docs/tilesets/fcx01/blink.json`, and 2 alpha grime/AO decals `az-msc-drtdr` / `dirtmap_003`), and the remaining 7 surfaces were built in `docs/pbr/phase2-srx01-materials.json` (`before: bb94f6758`).
- **7 materials built**:
  - `srn_t_common`: `ceiling_light` and `wall_lamp` (both `upscale` with `glow` masked to the white panel).
  - `srn_t_udp1`: `udp1-net-chr` (`over: true`, alpha), `udp1-net-wh` (`over: true`, alpha), `udp1-clr-rd`, `udp1-lght-pln`, and `udp1-msc-red`.
- **UV fixes & recompilation**: Added box-projected `tverts` + `tface` UVs to 92 missing-UV `udp1-lght-pln` meshes (84 across 25 `sources/srn_t_udp1/*.mdl` files + 8 in `srn_placeable/udp-p-33.mdl`), recompiled all affected tiles (`tilekit compile --check`: 0 problems), and updated `sources/compiled.json`.
- **Verification**: `tools.pbr.check` across all 5 `srx01` tile packs (`438 materials, 0 problems, 1 pre-existing note`), `Test-Repository.ps1 -SkipBuild` passed (36 packs), unit tests (`test_compiled`, `test_blink`, `test_check`) 38/38 passed, built HAKs well under 1,900 MiB (`srn_t_common.hak`: `844.25 MiB`, `srn_t_dgt04.hak`: `79.62 MiB`, `srn_t_udp1.hak`: `118.91 MiB`), and multi-angle day/night client review (`output/pbr/phase2/review-v2`) approved by user on 2026-11-30.

## Phase 3 results — srx02 tiles, caves and sewers (user-approved 2026-11-30)

- **Scope audit (`srx02.set`, `sxc01.set`, `sxs01.set`)**:
  - Caves (`sxc01.set`: 9 textures) and sewers (`sxs01.set`: 55 textures) already had **0** remaining in-pack non-PBR textures from `srx02` release D (PR #210).
  - `srx02.set` (689 textures total): 267 already had full PBR `.mtr` materials, 19 are stock-only, 371 live in `srn_placeable` (prefab room furniture/props → Phase 4 / `srn_plc_pbr`), 6 in `srn_door` (→ Phase 5), 1 in `srn_envprop`, 1 in `srn_t_common` (`az-msc-drtdr`, AO decal skip), and 24 in `srx02` tile packs (`srn_t_srx02`, `srn_t_udp2`, `srn_t_tfb01`, `srn_t_tbx78`, `srn_t_zsf01`): 8 intentional skips (`tfb01_black`, `tfb_black`, `tfb01_grad_l`, `tfb01_grad_r`, `tbx78_grad`, `gg2-gradient`, `tfb01_water02`, `srx02_scrnews`) and 16 remaining surfaces built in `docs/pbr/phase3-srx02-materials.json` (`before: 9171df690`).
- **16 materials built** (3 baked hero textures via MoGe-2 `tilekit bake`, `delight: 0.6`, `bakedDetail: 0.35`, + 13 `upscale`):
  - `srn_t_srx02`: `srx02_bookscr` [baked], `srx02_lampdif`, `srx02_lamphous`.
  - `srn_t_udp2`: `gg-brk-reg2` [baked], `gi-h5` [baked], `udp2_fp` (alpha), `gg2-spikes` (alpha).
  - `srn_t_tfb01`: `tfb01_barel`, `tfb01_heyalpha`, `tfb01_net`, `tfb01_wizgroove`, `tfb01_tent`, `tfb01_tree`, `tfb01_great`.
  - `srn_t_tbx78`: `tbx78_chain` (alpha).
  - `srn_t_zsf01`: `zsf01_bridge` (alpha).
- **Recompilation & verification**: All affected tiles recompiled (`tilekit compile --check`: 0 problems; `sources/compiled.json` updated), `tools.pbr.check` across all 7 `srx02`/cave/sewer packs (`162 materials, 0 problems, 2 pre-existing mirror notes`), `Test-Repository.ps1 -SkipBuild` passed (36 packs), unit tests (`test_compiled`, `test_walls`, `test_roomlights`, `test_check`) 54/54 passed, built HAKs well under 1,900 MiB (`srn_t_srx02.hak`: `139.52 MiB`, `srn_t_udp2.hak`: `45.32 MiB`, `srn_t_tfb01.hak`: `87.21 MiB`, `srn_t_tbx78.hak`: `21.96 MiB`, `srn_t_zsf01.hak`: `24.98 MiB`), and eye-level lit/night interior client review (`output/pbr/phase3/review-after`, 24 shots) approved by user on 2026-11-30.

## Phase 4 results — placeables (user-approved 2026-11-30)

- **Scope (`srn_plc_pbr` companion pack + `srn_placeable` cleanup)**: Generated PBR materials (`upscale`) in `srn_plc_pbr/` for **3,475** placeable textures (bringing `srn_plc_pbr/` to **3,492** total materials including Phase 1's pilot props), tracked with `sources/srn_plc_pbr/bases.json`:
  - **4A — Lit, Screens & Consoles** (`docs/pbr/phase4a-lit-materials.json`): 101 textures (41 with tuned glow masks); day/night client review (`output/pbr/phase4/review-4a`, 10 shots) approved by user.
  - **4B+4C — Glass, Tubes, Windows, Wet & Plumbing** (`docs/pbr/phase4bc-glass-wet-materials.json`): 146 textures (2 missing-UV skips).
  - **4D — Metal, Machines & Vehicles** (`docs/pbr/phase4d-metal-materials.json`): 283 textures (5 missing-UV skips).
  - **4E — `srx02` Prefab Room Props** (`docs/pbr/phase4e-srx02-props-materials.json`): 302 textures (3 missing-UV skips); combined 4B–4E day/night client review (`output/pbr/phase4/review-4be`, 10 shots) approved by user.
  - **4F — General Placeables** (`docs/pbr/phase4f1-materials.json` .. `phase4f4-materials.json`): 2,642 textures across 4 batches (29 missing-UV skips; dropped `m3_hds1b_n` normal-map shadow).
  - **4G — `m3_*` MDRNEE Map Shrink**: Shrunk 327 oversized full-res maps across 183 `m3_*` materials in `srn_placeable/` to `plan_limit(colour_size)` (`167.2 MiB → 41.8 MiB`, saving **125.4 MiB**) and cleared all 183 entries from `docs/pbr/check-exceptions.json` (`0` remaining). Combined 4F+4G day/night client review (`output/pbr/phase4/review-4fg`, 10 shots) approved by user on 2026-11-30.
- **Recompilation & verification**: Ran `tilekit compile` once for all of Phase 4 (`85` borrowed tiles + `sources/compiled.json` refreshed; `tilekit compile --check`: 0 problems), `tools.pbr.check --pack srn_plc_pbr` (`3,492 materials, 0 problems, 0 notes`), `tools.pbr.check --pack srn_placeable` on all shrunk `m3_*` materials (`0 problems`, 2 expected glass/mirror roughness notes), `Test-Repository.ps1 -SkipBuild` passed (36 packs), unit tests (`test_compiled`, `test_check`, `test_floor_edges`) 45/45 passed, `tools/ci_scope.py --check-catalog` passed, and built HAKs well under the 1,900 MiB ceiling (`srn_plc_pbr.hak`: `1,457.24 MiB`, `srn_placeable.hak`: `1,584.04 MiB`).

## Phase 5 results — doors and weapons (user-approved 2026-11-30)

- **Doors (`srn_door`, `docs/pbr/phase5-doors-materials.json`, `before: 65297e6fc`)**: Built **68** new PBR materials (**64** MoGe-2 baked via `tilekit bake` with `delight: 0.6` and `bakedDetail: 0.25–0.35`, plus **4** upscale for `chrome` and 3 alpha grates `gg-msc-fence`, `sjm02_grate`, `vmr01_i_fen01`; 2 solid-black skips `gg_black`, `tin01_black`; 3 glowing sci-fi doors `00cract1`, `jud_door02`, `vmp_door01`), bringing `srn_door/` to **90** total materials. Day/night client review of 8 hero doors (`output/pbr/phase5/review-doors`, 8 shots) approved by user.
- **Weapons (`srn_weapon`, `docs/pbr/phase5-weapons-materials.json`, `before: 65297e6fc`)**: Built **48** new PBR materials (**47** MoGe-2 baked with `delight: 0.4` and `bakedDetail: 0.35`, plus **1** upscale for `srnfx_casing`; 149 `i*` 2D inventory icons excluded). Original hash-pinned published `.tga` files remain untouched in `srn_weapon/` for `docs/items/approved-weapons-v1.json`, and `tools/combat_release_manifest.py` + `docs/items/combat-2a-release-manifest-v1.{json,md}` were updated to track derived weapon PBR materials alongside published textures. Interactive showroom review (`test-modules/weapon-waves` / `sw_weapon_w2`) approved by user on 2026-11-30. On 2026-12-23 the Ares Predator IV and the Fichetti Security 600 were replaced by guns built in code; their two materials and recipes left with the old pictures. On 2026-12-24 those of the Ingram Smartgun X, the HK MP-5 TX, the Yamaha Pulsar, the AK-97, the AK-98, the Defiance T-250 and both Colt L36 finishes left the same way.
- **Recompilation & verification**: Ran `tilekit compile` (`51` borrowed tiles + `sources/compiled.json` refreshed; `tilekit compile --check`: 0 problems), `tools.pbr.check --pack srn_door --pack srn_weapon` (`138 materials in 2 packs, 0 problems, 0 notes`), `Test-Repository.ps1 -SkipBuild` passed (36 packs), unit tests (`test_compiled`, `test_check`: 33/33; `test_combat_release_manifest`: 18/18), `tools/ci_scope.py --check-catalog` passed, and built HAKs well under the 1,900 MiB ceiling (`srn_door.hak`: `50.51 MiB`, `srn_weapon.hak`: `337.90 MiB`).

## Follow-up after Phase 5 (2026-12-01)

An audit of PRs 212-217 found the inventory still listing 100 textures to do (`python -m tools.pbr.inventory`).
This follow-up builds the real surfaces among them and records the rest.

- **Texture coordinates** (`tools/pbr/uv_fill.py`): 59 meshes in 22 `srn_placeable` ASCII models drew a texture with
  none, which is why Phase 4 skipped their textures. A tiling picture gets a box projection: each face along its
  nearest axis, at one scale on both axes (the texel density of the sibling meshes that draw the picture with their
  own coordinates, else the picture once across the mesh's longest side), with u turned on the faces that would
  otherwise show it mirrored (the -x, +y and -z sides), so no side is mirrored and tangents keep one handedness. An
  atlas gets, on every face, a triangle a quarter texel across at one opaque, quiet texel of its median colour, 8
  texels from the edges (an eighth of the side on a picture under 64 texels):
  the mesh keeps a plain colour of the atlas, and its faces keep an area in the picture for their tangents. Each face takes its own three coordinates, so
  faces sharing a corner do not share a render vertex and average tangents that point opposite ways (review of PR 220). A mesh
  with no area (every corner at one point, as some `cqhouse` spheres) gets one coordinate. A mesh whose coordinates all sit on one
  point (`tverts 1`, or every corner at one texel) counts as having none: each corner keeps its own coordinate, and on
  each face one moves 1e-4 off the point or line they lie on, so the colours they sample stay and its faces have an area for tangents. 42 such meshes in 23
  `srn_placeable` models were repaired this way (`jr_mod_suv`/`mod_suv` roofs, `vos_gundisplay*` glass, car, train,
  ship and ammo-box parts; review of PR 220), and 992 more in 107 tile models once `tools.pbr.check` took the same
  rule (844 `udp2_w_sid2` posts in `srn_t_udp2`, `dgt04_guard_rail` and `dgt04_chrome`, and parts in `srn_t_common`,
  `srn_t_udp1`, `srn_t_fcx01`, `srn_t_tfb01`, `srn_t_shp02` and `srn_t_sxs01`; sources recompiled). The moved corner always leaves the face winding positively in the
  picture, as box and pin faces do, and coordinates are written to nine digits so the nudge survives on tiled
  coordinates of 100 or more. `render 0` meshes are left alone, and an `animmesh` that draws the texture without
  coordinates stops the tool: its animations hold their own copies of them. Meshes are found by
  `bitmap`, `texture0` or `materialname`, as `tools.pbr.check` finds them (review of PR 220).
  - box: `cqd01_wall` (`cqhouse01`-`04`), `jr_chrome` (`jr_foodcart`), `jr_rmetal`, `jr_steel` (`jr_payphone`),
    `jr_tube` (`jr_sodafount`), `metaldark` (`payphone`), `ppred` (`pingpong`), `shp_dark` (`jukebox`), `wood2`
    (`d20_kniferack01`).
  - pin: `cqblack01` (`cqbship01`, `cqbship02`, `cqtruck02`, `cqtruck04`), `lndspdr01`-`05` (`jzc_lndspd01`-`05`),
    `outriderhull` (`plc_freighter`), `pkt_beer` (`pkt_chope02`).
- **Materials**, generated tier (`upscale`, de-light 0.6, `before: 6a3e82ec5`):
  - `docs/pbr/followup-placeables-materials.json`: 18 textures into `srn_plc_pbr`, recorded in its bases.
  - `docs/pbr/followup-zsf01-materials.json`: 10 `zsf01_*` textures into `srn_t_zsf01` (`tilekit apply`).
  - `docs/pbr/followup-shp02-materials.json`: `01clgt1a`, `01wblk3c`, `cor_engine`, `viande` into `srn_t_shp02`.
- **Left flat, with the reason**:
  - Solid fills and gradients: `black`, `blackred`, `bs_brwn`, `default`, `dgt02_black`, `dgt02_white`, `dgt04_black`,
    `ek_black`, `ek_ad_depot_w`, `ek_csc_case_g`, `gg_black`, `gg2-gradient`, `hullblue`, `is-blue`, `is-default`,
    `is-metal`, `jhb_screen`, `jr_bs_brwn`, `mdrngrate_blk`, `mid_gray`, `noir`, `panl_blk`, `shp_blk`,
    `steam_t_black`, `tbx78_grad`, `tfb01_black`, `tfb01_grad_l`, `tfb01_grad_r`, `tfb_black`, `tin01_black`, `tube`.
  - Water: `lpx_tds01water01`, `pkt_sfwater`, `tcn01_water01`, `tfb01_water02`, `tze01_water01`.
  - Screens, signs and lights, which glow or move by their own rules: `display`, `fxpa_screen`, `jz_lighti01`,
    `jz_lighti02`, `jz_txtscreen01`, `movies`, `neon`, `pkt_swscrn01`-`03`, `serverlight`, `cclight`,
    `sgp_an*01` (seven animated sprite sheets), `srx02_scrnews`, `udp2_p_tv` (a wall screen: it had a material
    while it was drawn switched off, and left the pack when it was given a broadcast, 2026-12-08), `walk`,
    `impmodulesid5`, `pub` (a lit poster), `powerc3` (an additive 2x2 cycling sheet; its follow-up material was
    removed in the review of PR 220).
  - Decals: `az-msc-drtdr`, `dirtmap_003`.
  - Envkit's own pictures, under envkit's rules: `ek_sb_power_w`, `pc2`.
  - Not textures (inventory name scan): `1_n`, `1_r`, `1_s`, `m3_hds1b_n` (a normal map a model names as its colour).

### Follow-up client run (2026-12-01)

- Look (`docs/pbr/followup-review.json`, `output/pbr/followup/review-after` and `review-glass`): the 22 UV-fixed
  models, the newly built props and the glass users, by day and night. No black faces, stretched or broken
  textures; the restored amber glass draws translucent with its ripples (helicopter rotors and canopy).
- Frame rates on the srx01 district block (`districts.json`, its buildings and two placeable groups, 19 views, cap
  200, vsync off), without and with `srn_plc_pbr`, 12-second counter: block 175.1 and 176.1 fps, props 182.3 and
  176.4 fps, all views 177.7 and 176.2 fps. Frame time +0.9% overall and +3.3% on the prop views, within the 10% gate.
  The rates sit below the cap, so they measure the client rather than the limiter.
- After the review of PR 220 changed the coordinates (one scale, no mirrored sides, pinned triangles), a night
  tangent probe (`tools.pbr.tangent_probe --night`, `output/pbr/followup/night-probe`) of `jzc_lndspd01` and
  `pkt_chope02` (pinned) and `jr_payphone` (boxed), without and with the maps, four sides each: no black, speckled or
  flipped faces.
- After each pinned face got its own coordinates: a client review of the 11 pinned models (the four `cq` ships and
  trucks, `jzc_lndspd01`-`05`, `plc_freighter`, `pkt_chope02`; groups of the follow-up review spec, day and night,
  `output/pbr/followup/review-pinned`): plain atlas colours, no black, speckled or flipped faces. The freighter's dark
  top panel is in its picture and showed the same before.
- The landspeeder canopies (`Vitre` in `jzc_lndspd01`-`05`) had no texture since their import (`bitmap NULL`, no
  coordinates) and drew plain white (user, 2026-12-01). They now draw `glass`, the amber glass the freighter's canopy
  uses, at mesh alpha 0.5, box-projected by `uv_fill` and tiled four times smaller so its ripples read as glass
  (`output/pbr/followup/review-speeders2`, `review-speeders3`).
- A review of PR 220 counted 60 `zsf01_rock3` meshes and one `wood` mesh in the zsf01 tiles without coordinates.
  The 60 (`frame_toparch_*`) are empty, with no vertices or faces, and the `wood` one is `zsf01_f05_01`'s walkmesh
  (`node aabb`): the client draws none of them, so none needs coordinates. `uv_fill` now leaves walkmeshes alone.

## Phases

Each gate is the user's approval.

0. **Pack test and tooling**, alongside current work: the client probe (done: 2 GiB holds), the split plan (done: companion packs), a map generator,
   an `.mtr` writer, and UV, tangent and budget checks (done: inventory, de-lighting, baked route, pack size and overlay checks). Gate: the tooling
   approved. After the tooling lands, new envkit, tilekit and itemkit output ships with materials.
1. **Pilot**: one srx01 outdoor street family and 10 `srn_placeable` props across metal, glass, plastic and lit,
   both tiers; record a baseline in a busy srx01 area. Gate: day and night look approved; frame time within 10%
   of baseline on the user's PC; under 3 GB of textures in that area.
2. **srx01 tiles**, outdoor families first. Gate: each family approved in the client.
3. **srx02 tiles** after srx02 release D merges (both edit the same textures), then the caves. Gate: each family.
4. **Placeables**, metal, glass, wet and lit props first. Gate: each family.
5. **Doors and weapons**, baked tier.

## Checks per family

`python -m tools.pbr.check [--repo DIR] [--pack P ...] [--only NAME ...] [--full NAME ...] [--stock DIR] [--no-models] [--json OUT]` runs the material checks below and exits 1 on a problem; a
roughness map that is mostly a mirror is only noted (glass, chrome and polished floors are meant to be). A texture a
review gave full-resolution maps is named with `--full`, `--repo` selects the repository root (default `.`), `--stock`
points to a folder of base-game textures, `--no-models` skips model UV checks, and `--json` writes the structured result
to a file. A companion's build calls `check.record_bases` for every
picture, material or TXI it writes over its base's, so a base file changed later is caught. Compiled tiles stay pinned to the
materials they were compiled with by `tilekit.compiled.check`, which now reads the companion's materials too.

A map's kind comes from its slot: texture1 relief, texture2 shine, texture3 roughness, texture4 height, texture5 glow
(user, 2026-11-29). Height and glow maps keep the shine map's size rule; a halo's glow that is its own colour picture
has no size of its own.

Map sizes follow the rule of the tool that made them (user, 2026-11-29): the plan's (half the colour picture, 64 at
least, 1K at most) for PBR work; envkit's approved one (half, 256 at least, a 4096 building's relief whole) for a
material a model envkit made draws. The additions catalog (`docs/additions/catalog.json`, `madeBy: envkit`) says
which; an `ek_` name alone does not. Envkit's lights-out and halo materials count with the material whose maps they
name.

`docs/pbr/check-exceptions.json` lists materials whose maps are known to break their rule, each with why and when it
is fixed. The check notes them instead of failing, and fails an entry once its maps keep the rule. It originally held
the 183 MDRNEE materials (PR #32, `m3_`) whose maps were at full colour size; all 183 were shrunk to the plan's rule in
Phase 4G (saving 125.4 MiB in `srn_placeable`), leaving `"sizes": {}` (0 entries).

Run over every in-scope pack (2026-11-29, 1,353 materials, models of every in-scope pack read): 117 problems left,
all in work already shipped and each fixed when its phase reaches it (user, 2026-11-29). All 117 problems were
resolved by Phase 5 (2026-11-30): `srn_t_fcx01`'s `gris3` UVs were fixed earlier, and `srn_placeable`'s 17 legacy errors (6
BioWare DDS `bg3_006*` maps + swapped `bg3_006_3.mtr` slots, `m3_bmt_v13.mtr`, `m3_medmet3.mtr`, `m3_ba_lyic.mtr`,
`m3_windows2.mtr`, and 0-byte `m3_shadow.mtr`) were fixed in the legacy cleanup pass (`tools.pbr.check` at Phase 5:
**4,989 materials in 17 packs, 0 problems**; following the 2026-12-01 follow-up that added 32 materials across
`srn_plc_pbr`, `srn_t_zsf01`, and `srn_t_shp02` and subsequent additions, the in-scope packs now hold **5,078 materials
in 18 packs**).

- `tools.pbr.check` passes for the family's materials. A model that fails stays on its colour map.
- The built pack is under its limit, measured after the build.
- Static before and after renders at the four-thread preview setting.
- A short client run at day and night, at eye level and the normal camera: keyholing off, frame limiter on,
  fog clip 9999.
- Frame time within 10% and textures under 3 GB in the busiest test area.
