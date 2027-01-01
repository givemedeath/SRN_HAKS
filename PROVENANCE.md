# Content Provenance

## Meshy head pilot review (2026-10-05)

Contributor: SRN project operator with Codex. The `docs/heads/evidence/` reference
PNGs and prompts originate from original SRN briefs and OpenAI image generation.
The donor and Human assembly/material PNGs render Meshy 7 generated heads,
attributed to [Meshy](https://www.meshy.ai/), with a separately versioned local
surface LOD, high-source normal bake, uniform fitting, hole caps and runtime
material preparation. The selected donors have no extending neck; no jaw trimming
or neck taper is applied. Exact filenames, original
and derivative hashes, task IDs and dispositions appear in
`docs/heads/evidence/manifest.json` and `docs/heads/pilot-catalog.json`.
The full origins, conditional Meshy CC BY 4.0 rights, attribution, modification
notice and stock-reference scope are in `docs/heads/evidence/NOTICE.md`.

This tooling/review batch publishes no runtime resources into `srn_head`:
the Human native candidates await client and rights acceptance, and Elf/Troll
remain donors pending approved bodies. The generated source/native banks, built
HAKs and operational receipts remain ignored. Existing custom body provenance
applies to rendered `srn_body` content. Installed stock neck/rig/palette/animation
files are local validation inputs and are not redistributed in this PR.

Exceptions must be recorded here before it merges. Record the hak category and asset filename and
contributor.

## Size exceptions

Resources are limited to 15 MiB by default. A reviewed exception uses exactly this machine-readable
form, with a repository-relative path and a non-empty reason. Remove `EXAMPLE ` when adding a real
exception:

`<!-- EXAMPLE srn-size-exception {"path":"srn_example/example.dds","reason":"Reviewed reason"} -->`

There are no content batches or size exceptions in the initial scaffold.

This import is delivered as a stack of one-component pull requests. The complete reviewed
provenance is introduced with the first content PR so every later intermediate tree passes the
repository's attribution check. Pack names and `docs/imports/` evidence below describe the complete
stack; those packs and reports appear incrementally, with the reports landing in the final
integration PR.

## Vendored model tooling

`tools/vendor/nwnmdlcomp/NWN_compDcomp.exe` and
`tools/vendor/nwnmdlcomp/nwnmdlcomp.exe` were copied byte-for-byte from
`SWLOR_NWN/SWLOR_Haks` on 2026-09-11 at the operator's request. They are unsigned 32-bit Windows
legacy utilities. Exact sizes, SHA-256 hashes, authorship visible in the embedded command-line help,
and usage restrictions are recorded in `tools/vendor/nwnmdlcomp/README.md`. Vendoring records
provenance and reproducibility; it does not assert a new license over either executable.

## Vendored texture tooling

`tools/vendor/nwn_crunch/` contains the Windows x64 distribution of NWN Crunch 0.9 downloaded
from Neverwinter Vault on 2026-09-11 at the operator's request. The source archive SHA-256 is
`53FCBC8BD7CBDC451EF9425C1D50C0916B20E37FD982A651CB36411DA146C198`.
The executable and archive hashes, source URL, and usage are recorded in
`tools/vendor/nwn_crunch/PROJECT.md`. NWN Crunch is distributed under the Zlib license.
## MDRNEE tileset import (2026-09-10)

Candidate content from `mdrnee_tile.hak` was analyzed under the `mdrnee_tile` import profile.
The verified source SHA-256 is
`B52CFAA8823826B1262AB19836D66C0DD04797AC2DD02ED9C03FE37309C59F44`.
The curated batch populates `srn_t_common`, `srn_door`, `srn_skybox`, `srn_2da`, and the tileset packs
listed below. The complete per-resource
origin, hash, disposition, dependency evidence, and recommended landing are recorded in
`docs/imports/mdrnee_tile-manifest.json`.

| Pack | Friendly tileset name |
|---|---|
| `srn_t_dgt04` | D20 Modern Exterior |
| `srn_t_fcx01` | D20 Futuristic City SW |
| `srn_t_fifi` | D20 Bunker PHoD |
| `srn_t_flow_pa` | D20 Parking Garage |
| `srn_t_nac01` | D20 ServiceDucts |
| `srn_t_net01` | D20 VirtuNet |
| `srn_t_shp02` | D20 Starship Interior SW |
| `srn_t_sjm01` | D20 SJ Metal Interior |
| `srn_t_tbx78` | D20 Modern Facility |
| `srn_t_tfb01` | D20 Modern Interior |
| `srn_t_tjsb0` | D20 Secret Base |
| `srn_t_udp1` | D20 Suburbs UDP |
| `srn_t_udp2` | D20 Office Interiors UDP |
| `srn_t_vac01` | D20 Space |
| `srn_t_vmp01` | D20 Planetscape |
| `srn_t_vmr01` | D20 Alien Ruins |
| `srn_t_zsf01` | D20 SciFi Base CQ |

Known upstream visual limitation: `zsf01_a01_01.mdl` references the texture
`zsf01_stonespdr`, but no matching TGA or DDS is present in the imported source HAK or the
inspected MDRNEE staging assets. The tileset remains usable, with the affected mesh potentially
showing the engine fallback texture. This is accepted as non-blocking until a provenance-compatible
source texture is located; no substitute texture is inferred or fabricated.

The source archive credits D20 Modern contributors including Stacy, Fuzzwolf, Goudea/Enki,
Jezira, Horred the Plague, JDA, Chandigar, CaveGnome, ChicoCQ, Tom Banjo, DrHoo,
Plush Hyena of Doom, Vanya Mia, Vahnhaunt, Yumi-Chan, Veldin, and the Dark Times team.
The exact upstream project was verified at
`https://gitea.raptio.us/Jaysyn/d20ModernEE`, commit
`c01271d3ba053ada6d75bc070c5cf1ab94ec29c6`. Its README identifies the repository as the d20
Modern EE development source, and `src/haks/mdrnee_tile/txt/credits.txt` carries the same tileset
credits. The repository has no LICENSE, LICENCE, COPYING, or equivalent file; public source
availability is therefore provenance evidence, not by itself a permission grant.

Redistribution instead rests on the operator-reviewed Neverwinter Vault permission for the
underlying D20 Modern Haks Version 2.2: **Open — free and open only when the consuming project is
also open**, with reuse in other projects allowed and contributor acknowledgement requested. The EE
repackage is attributed to Jaysyn and records curator Vanya Mia's permission. This repository is
publicly accessible and preserves the full attribution, so the curated import is permitted here
while those conditions remain true. These assets retain their upstream permission terms and are not
relicensed under the repository's default PolyForm license.

`srn_2da/doortypes.2da` is generated from the NWN:EE 89.8193.37-17 (`r1284`) base table with
the reviewed imported user/reserved rows substituted and relocated as recorded in the import
profile. `genericdoors.2da`, `skyboxes.2da`, `ambientmusic.2da`, and `ambientsound.2da`
are likewise generated baseline-preserving merges. The eleven companion edge tables retain their
source archive bytes.

The companion `mdrnee_tlk.tlk` has verified SHA-256
`18620A3D984410024C79BDA7647A100A0F23A1D14713B602CE37DEFC95361D0F`. Ten exact source
entries used by the merged ambient-sound and generic-door tables were migrated into the canonical
`srn.tlk`. The malformed D20 Shadowrun Exterior (`srt04`) GlassWindow value `1678190` is
outside both the EE base table and the custom-TLK range; it is repaired to the documented
synthesized text "Glass Window." Allocation,
deduplication, and 2DA replacement evidence is recorded in
`docs/imports/mdrnee_tlk-migration.md`,
`docs/imports/mdrnee_tlk-migration.json` and
`docs/imports/mdrnee_tile-string-ref-remaps.json`.

Ten supplemental door dependencies are recorded in
`docs/imports/mdrnee_door-dependency-manifest.json`. Four were selectively extracted from
`mdrnee_placeable.hak` with verified SHA-256
`E90B4F15EE15D8009D843C8B2EB70C77BD835FF0ED77F1534BB5EC4963B8A159`; six match committed
resources in the SWLOR HAK decomposition at `SWLOR_Haks` commit
`e349a8026ce226da1e2199295b0d9e34bc4e94f4`. They retain the provenance and permission terms of
their respective upstream content.

`t_door93.mdl` is retained as source content, but its `udp1_ohfire2` generic-door registration is
withheld because no matching `t_door93.dwk` was found. Its row remains blank to preserve all later generic-door appearance IDs. Restoring that registration requires the
original walkmesh or an engine-tested derivative; the final dependency report records this gap.

## MDRNEE audio import (2026-09-10)

`mdrnee_audio.hak` was imported under the `mdrnee_audio` profile. Its verified SHA-256 is
`012841691F5AB20EDAD8F2924DC63CC638C84CB8FD3D6A188F13388905E7742F`. All 142 BMUs land in
`srn_music`; 15 WAVs land in `srn_sound`, while `mdrnmod_barclub.wav` is explicitly excluded.
Exact hashes and the one differing EE identity
collision (`it_materialcloth.wav`) are recorded in `docs/imports/mdrnee_audio-manifest.json`.

The archive accompanies the same D20 Modern content distribution. The Neverwinter Vault project
page explicitly includes `mdrn21_music.rar` and publishes the collection as free and open when the
consuming project is also open, with reuse in other projects allowed and acknowledgement requested.
The operator accepts that project-level permission for this public, noncommercial NWN repository.
The archive contains no per-track authorship or license metadata, so this record does not separately
warrant ownership or clearance of any underlying third-party recording. The imported audio retains
the upstream D20 Modern/Vault terms and is not relicensed under the repository's default license.

On 2026-12-22 the operator decided to leave `srn_music` out of tagged releases (`tools/release-exclusions.json`,
`docs/RELEASING.md`). The pack stays in this repository.

Source: <https://www.neverwintervault.org/project/nwn1/hakpak/combined/d20-modern-haks-version-21>

## Arcology groups in Modern Exterior (2026-11-10)

D20 Shadowrun Exterior (`srt04`) differs from D20 Modern Exterior (`dgt04`) in five raised-ground tiles: an
arcology glass edge, its corner, a windowed edge and two gated openings, in the slots where Modern Exterior
has concrete walls and a stairway. Those five tile records are appended to `dgt04.set` as tiles 429-433 with
their door records, unchanged apart from terrain names spelled as Modern Exterior spells them, and offered as
five one-tile groups (`Arcology_Edge_01`, `Arcology_Edge_02_Window`, `Arcology_Corner`, `Arcology_Gate_01`,
`Arcology_Gate_02`) with matching feature entries in `dgt04palstd.itp`. They are groups so that they are
placed deliberately and never chosen at random beside the concrete walls. No existing tile or group number
in `dgt04.set` changes.

Their five models, five walkmeshes and the `arcology_torii01-03` textures move unmodified from `srn_t_srt04`
to `srn_t_common`, so that neither tileset needs the other's pack. `srn_t_srt04` keeps its own `srt04.set`
and palette and remains a supported tileset; it is not retired (it was retired the next day, see the
section after this one). `dgt05_i02_01.mdl` and `.wok`, a hospital tile both
tilesets list, moves from `srn_t_dgt04` to `srn_t_common` for the same reason: it was the one model
Shadowrun Exterior could not resolve without the Modern Exterior pack.

The windowed edge keeps its imported door type 117 (`GlassWindow`), although that `doortypes.2da` row names
`SRT04`, and no door row is added or changed. A Toolset test on 2026-11-10 showed why none is needed: when a
tile with a typed door hook is painted, the Toolset creates the hook's door itself, with the hook's door
type as its appearance, whatever tileset the row names. In a Modern Exterior area the windowed edge got a
type 117 door at its hook, and `Road_Huge_Hole` and `SubwayEntrance` got their type 58 invisible transition
doors, with no door placed by hand. The row's tileset only decides which areas list that door under
"Tileset Specific" in the door palette. The same test showed the five arcology groups in the palette, placed
three of them, and found only concrete tiles among the raised-ground tiles the Toolset chose by itself.
The other two, `Arcology_Corner` and `Arcology_Gate_02`, were placed in the Toolset on 2026-11-11: it built
the raised concrete round each, and the saved area was loaded in the game client, where both rendered with
their textures. `Arcology_Gate_02` got no door of its own, because its hook is the generic type 0, which the
Toolset leaves for the builder.
The work modifies the MDRNEE tile import under the same notice and attribution conditions.

## Shadowrun Exterior retired (`srn_t_srt04`; 2026-11-11)

The user retired D20 Shadowrun Exterior (`srt04`) on 2026-11-11. D20 Modern Exterior (`dgt04`) has held every
one of its tiles since the arcology groups were added, so the pack `srn_t_srt04` (`srt04.set` and
`srt04palstd.itp`, its only two files) is removed, with its `hakbuilder.json` entry and its area in the MDRNEE
tileset smoke module, which now has 17 areas and 24 HAKs. The last commit that holds the pack is `3122b09d`.

Tile numbers are not shared between the two sets. An area or a generator that used `srt04` moves to `dgt04`
with this map, under which all 264 `srt04` tiles name the same model as their `dgt04` tile:

| `srt04` tile | `dgt04` tile |
| --- | --- |
| 2 | 429 |
| 4 | 431 |
| 50 | 432 |
| 191 | 433 |
| 192 | 430 |
| any other tile below 191 | the same number |
| 193 and above | the number less 2 |

Only the models are the same. Under the map the two sets still differed in other tile fields when the pack was
removed (animation loops on 259 tiles, path nodes on 132, orientations on 102, minimaps on 34, and a few
visibility nodes, lights, doors and terrain corners), and in their terrain crossers, transitions and groups.
`dgt04.set` is the authority; nothing was copied across from `srt04.set` for the retirement.

`doortypes.2da` row 117 (`GlassWindow`) named `SRT04` as its tileset. Its only remaining user is `dgt04` tile
430, the windowed arcology edge, so the row now names `DGT04` and the door is listed under "Tileset Specific"
in Modern Exterior areas. The row number, model and text are unchanged.

Left as they are: the five `srt04_a0x_0y` models and walkmeshes in `srn_t_common`, which `dgt04` tiles 429-433
use; sixteen minimap images in `srn_t_dgt04` (`midg04_d35_01`, `midg04_e09_03`, `_04`, `_07`, `_09` to `_12`,
`_14`, `_16`, `_64`, `midg04_e11_05`, `midg04_f26_01` to `_04`) that only `srt04.set` named and no set names
now; the tileset's name in `srn.tlk`, whose row numbers must not move; and the `mdrnee_tile` import profile
and import records under `docs/imports`, which describe the import as it was made. Applying that profile again
would create `srn_t_srt04` again; drop it again if that is ever done. Module areas built on `srt04` do not open
without the set file and have to be moved to `dgt04` first.

## Stuffer Shack tile group (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`; 2026-11-11)

The first envkit building: a single-storey convenience store as a 2 by 2 tile group, `Stuffer_Shack`, offered
in D20 Modern Exterior (`dgt04`, on Concrete) and D20 Suburbs (`udp1`, on Asphalt). Its four tile records are
appended to each set file (`dgt04` tiles 434-437, group 57; `udp1` tiles 676-679, group 106) and the group is
listed under Groups in each palette. No existing tile or group number changes. The four tile models
(`ek_ss_shack_t00`, `_t01`, `_t10`, `_t11`, compiled), their walkmeshes, the shared material and its maps
(`ek_ss_shack` colour, `_n`, `_s`, `_r`, glow `_i`, halo `_h`) live in `srn_t_common`, so neither tileset needs the
other's pack. The ground around the building is the `pavement` texture Modern Exterior's plain tiles use, already in
`srn_t_common`.

Origin: the concept sheet `01_stuffer_shack_convenience_store.png` was supplied by the SRN project operator (an
OpenAI-generated sheet from the operator's own brief). Its building views were redrawn locally with Qwen-Image
2.1 as plain references, and the 3D model was generated from those references by the operator's Meshy account
through the pinned `meshy-cli@0.4.0`, then remeshed by Meshy to 78,889 triangles. Attribution:
[Meshy](https://www.meshy.ai/). This is the first Meshy-made model in a production pack. The operator confirmed
on 2026-11-11 that the Meshy account is on a paid plan. Meshy's published
[licence guidance](https://help.meshy.ai/en/articles/9992001-can-i-use-meshy-assets-commercially-license-copyright-explained)
says paid users own the assets they generate from inputs they are authorized to use, so the Free-plan CC BY 4.0
condition that `docs/heads/evidence/NOTICE.md` allowed for does not apply to this model; it ships under the
repository's licence, with Meshy named here as the generator. That confirmation is the operator's statement and
was not checked against the account.

Modifications, all by `tools/envkit` (SRN project operator with Claude): the model was turned to the game's
axes and scaled to 5.6 metres; its textures were recompressed (colour 4096 DXT1, the other maps 2048); a glow
map and a halo sheet were made from its own colour for the sign, windows, door and OPEN sign; the mesh was
shared out over four tiles with a ground square each; and a walkmesh was generated from its shape, in which
the building stops movement and sight, the bollards stop movement only, and the slab is walked on at its own
height. The Meshy source, the full-detail spare, the references and the client captures stay in ignored
`output/envkit/`. Checked in the game client in a Modern Exterior area and a Suburbs area on 2026-11-11, and in
the Toolset the same day: both palettes list `Stuffer Shack 2x2` under Groups, and painting it laid the four
tiles in order with no turn (south-west, south-east, north-west, north-east), as the saved areas record. In
Modern Exterior the Toolset changed no other tile; in Suburbs it repainted the twelve tiles around the group as
its own grass-to-asphalt edges and corners.

Rebuilt later on 2026-11-11 under the same tile numbers, with what the stock tiles carry. Each tile has a
32-pixel picture for the area map (`ek_ss_shack_m00` to `_m11`, drawn from the model seen from above) and two
main lights for a builder to colour. The halo sheets fade out by day and in by night through the `day`,
`night`, `day2night` and `night2day` animations. Everything above 3 metres carries `tilefade`, with a black lid
(`ek_black`) drawn only while it is hidden. The north-west tile has a door record of type 58, the invisible
transition door this tileset already uses for its subway entrance, at the storefront door. Checked in the game
client: a coloured main light lit the building and the ground round it; the halos were absent by day and
present by night; with the client's second-storey setting on, the top and the sign's halo were hidden and the
lid shown (the setting has no effect while a script holds the camera in cutscene mode). Checked in the Toolset
in Modern Exterior: painting the group made the door by itself at the storefront, facing out; a group turned a
quarter turn before painting kept its four tiles together and its door on the turned front; Tile Properties
offered both main lights; and a highrise painted on the tiles beside the group left the group as it was. The
area map itself was not looked at in the client, and the door was not checked in Suburbs.

Rebuilt once more the same day: the signs on the east and west walls and the east window now glow, each with a
halo sheet facing out from its own wall, and the bins against the front wall stop movement without stopping
sight. Checked in the game client at night from both sides, with the sight line over the bins clear.

The group's lights-out material (`ek_ss_shack_o`) was added to `srn_t_common` the same day, so that tiles carry
the same set as lit props. A tile is no object, so its lights are put out for a player with `SetTextureOverride`
on its glow map and halo sheet; `docs/envkit/lights.md` is the account of both calls and of what was checked.

The four walkmeshes were rebuilt later on 2026-11-11, with nothing else of the group changed. The building's
shape is now followed to a quarter of a metre instead of a half, on a grid whose lines fall only where the
ground changes: 272 to 358 faces a tile where there were about 840 (the stock tiles of these two tilesets have
at most 500). The ramp onto the slab is still its outermost half metre. Checked in the game client in Modern
Exterior from the built packs: a script read the surface and the ground height at 864 points along six lines
across the group, an eighth of a metre apart, and every one agreed with the walkmesh as built; a sight line
along the west side was clear 0.1 metres outside the cells the wall closes and blocked 0.2 metres inside them; walkers reached the recess of the storefront door and a spot on the slab against the west wall
and stayed there, and one sent from the north-east to the south side went round the building. The two things
left unchecked above were checked the same day. In the client, in both tilesets, the area map showed the four
pictures in place, the roof in the middle of its dark ground, north up. In the Toolset, in Suburbs, painting
the group made one door by itself, of type 58, at the storefront and facing out, as the saved area records.
(That record read right and was wrong, as the Ares Depot's showed when its door was first used; it was written
again on 2026-11-11: see the Ares Depot tile group.)
The rebuild moved each tile's first main light with the finer survey, by about 0.15 metres on three tiles and
1.2 metres on the north-east one; a coloured main light was looked at again in the client at night and lit the
ground and the walls on every side. The area map was also looked at zoomed in, at its full 32 pixels a tile.

The path nodes of the four tiles were corrected the same day, in both set files and nowhere else. They had been
written as `H` turned 180, 270, 90 and 0, taking `H` to name the corner a building closes; it names the corner
that is walked, so each tile pointed its two exits into the building. The game plans a walk of more than about
two tiles from these nodes before it looks at a walkmesh, and walkers sent to the building from four tiles away
stopped short of it, one of them ten metres off against the east wall; nearer walks, which were all that had
been checked, go by the walkmesh and were right. `tools/envkit` now works each tile's node out from its own
ground, for a group of any size, from the engine's table of path nodes as nwn.wiki gives it (checked against
the walkmeshes of the 1,091 stock tiles of the two tilesets, which also settled that a turn is counter-clockwise).
The four tiles are now `H` 0, `H` 90, `I` 270 and `I` 270. Checked in the game client in Modern Exterior: the
same three walkers from four tiles away and more each reached their spot. Checked too with two throwaway groups
made from the same model at other sizes, three tiles by three and a single tile, which are in no pack: six
walkers from the far corners of the area reached their spots beside them, and in the Toolset the larger was
listed under Groups and laid its nine tiles in order, the single one under Features, with no other tile changed.

Later the same day the rest of what a group carries was checked at those two sizes, on throwaway groups built
with lit parts, a halo, a hidden top, main lights and a door, in no pack. In the client at night both were lit
with their halos, and with the player free their tops hid under the black lid. On the single tile the sign's
glow stayed in the air over the hidden top: one halo card held the sign and the windows under it, and a card
went or stayed whole. A halo card with lights on both sides of the hiding height is now cut there, going by
where the lit parts it spreads lie (one whose lights are all on one side stays whole, as before, and a light
that reaches less than a quarter metre across the height counts on one side only). That rule changes one card
of the shack: the east-wall card of `ek_ss_shack_t01`, from 0.40 to 4.80 metres, is cut at 3.0 metres, so the
east sign's glow now hides with the
sign while the east window's stays, as seen in the client; the other three tiles were rebuilt byte for byte the
same. In the Toolset, in Modern Exterior, painting each of the two groups made one door of type 58 at its hook,
as the saved area records.

A third throwaway group, two tiles with a walled yard whose only way in is a gap 2.5 metres wide off the middle
of the side the tiles share, showed the path nodes still wrong for such ground. A side had been counted an exit
only where it was open at its middle; walkers sent into the yard stopped at its walls, one from the far corner
of the area and one from 7.5 metres away in the next tile. With that side stated as an exit all four walkers
reached their spots, so the game finds an opening wherever it is along a side. A side is now an exit where a
metre of it is open anywhere. The shack's four tiles are therefore all `A` in both set files (each tile's strip
of pavement reaches all four of its sides), and nothing else of the shack changed. Checked in the client after
the change: the three far walkers reached their spots at the shack in Modern Exterior and in Suburbs, six
reached theirs beside the three-by-three and the single tile, and four theirs in and beside the yard.

## Stuffer Shack props (`srn_placeable`, `srn_2da`; 2026-11-11)

Ten envkit props from the same concept sheet as the Stuffer Shack tile group join `srn_placeable`, each with a
row appended to `srn_2da/placeables.2da` (22740-22749, labelled `[envkit]Stuffer Shack, ...`): vending machine
`ek_ss_vending`, ATM `ek_ss_atm`, snack rack `ek_ss_snacks`, drink case `ek_ss_drinks`, security camera
`ek_ss_camera`, rooftop unit `ek_ss_hvac`, street clutter `ek_ss_clutter`, trash can `ek_ss_trash`, recycling bin
`ek_ss_recycle` and sandwich board `ek_ss_board`. No existing row changes. Each prop is a compiled model, a
box collision file, a material file and its maps (colour 1024 or 2048, the other maps at half that).

Origin: each prop was cropped from the operator's concept sheet and redrawn locally with Qwen-Image 2.1 as a
plain reference. Seven were then generated by the operator's Meshy account through the pinned
`meshy-cli@0.4.0` at 4,000 to 11,000 triangles (attribution: [Meshy](https://www.meshy.ai/); paid plan, as the
tile group's entry above records). Three, the trash can, recycling bin and sandwich board, were generated
locally with Pixal3D on Trellis 2 in ComfyUI and reduced to 5,000 to 8,000 triangles. No third-party mesh or
texture was used.

Modifications, all by `tools/envkit` (SRN project operator with Claude): each model was turned to the game's
axes and scaled to a stated height; the locally generated ones were stood upright; the sandwich board was
rebuilt as its front sheet and a half-turned copy, because the generator invented its back; textures were
recompressed. The vending machine, ATM and drink case have a glow map and a halo sheet for their lit parts,
and a second material (`<name>_o`, with the shared black halo `ek_off`) that a script swaps in with
`ReplaceObjectTexture` to put their lights out; that needs the placed object not to be static. Checked in the
game client on 2026-11-11 from the pack's files and these table rows, lights on, out and on again. The rows
had no blueprints or palette entries at that point; both were added later the same day (below).

Converted again later on 2026-11-11 under the same rows. The collision block of each prop now follows its
footprint with the empty corners cut (an eight-sided outline; a box-shaped prop keeps its box). The security
camera hangs 2.6 metres above the spot it is placed on and has no block to walk into. Halo sheets face the way
their light does. Checked in the game client from the pack's files by day and by night, lights on, out and
on again.

Each prop also has a blueprint in `srn_placeable`, named as its model (`ek_ss_vending.utp` and so on): scenery
that cannot be destroyed or used, static except for the three lit props, whose lights a script must be able to
reach. So that the Toolset offers them, the pack carries `placeablepalstd.itp`: the game's own standard
placeable palette (104,993 bytes, SHA-256 `a682f56ff787eb675946413e1abb4e14d4512bec67ddff37ec822ed2ad1b9a65`,
read from the installed game, version 89.8193.37) with these ten blueprints added under the Modern Exterior and
Modern Interior categories of the pack's `placeablepal.itp`. Every blueprint the game's palette lists is kept
under the category it had. Made by `tools/envkit` (`envkit blueprints`). Checked in the Toolset on 2026-11-11:
the Standard tab listed the blueprints under their categories, and a painted trash can and vending machine were
saved with their rows, names and static settings.

The rows, tiles and groups this project adds are listed in `docs/additions/catalog.json`.

## Ares Depot tile group (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`; 2026-11-11)

The second envkit building: a fortified corporate security depot with a guard tower, a vehicle door and a fenced
yard, 12.35 metres to the top of its masts, as a 3 by 3 tile group, `Ares_Depot`, offered in D20 Modern Exterior
(`dgt04`, on Concrete) and D20 Suburbs (`udp1`, on Asphalt). Its nine tile records are appended to each set file
(`dgt04` tiles 438-446, group 58; `udp1` tiles 680-688, group 107) and the group is listed under Groups in each
palette as `Ares Depot 3x3`. No existing tile or group number changes. The nine tile models (`ek_ad_depot_t00`
to `_t22`, compiled), their walkmeshes, area-map pictures (`ek_ad_depot_m00` to `_m22`), the shared
material and its maps (`ek_ad_depot` colour, `_n`, `_s`, `_r`, glow `_i`, halo `_h`) and the lights-out material
(`ek_ad_depot_o`) live in `srn_t_common`.

Origin: the concept sheet `02_ares_security_services_depot.png` was supplied by the SRN project operator (an
OpenAI-generated sheet from the operator's own brief). Its building views were redrawn locally with Qwen-Image
2.1 as plain references, and the 3D model was generated from those references by the operator's Meshy account
through the pinned `meshy-cli@0.4.0`, then remeshed by Meshy to 177,859 triangles under the 200,000-triangle
budget the operator set for larger buildings on 2026-11-11 (a first remesh to 88,454 triangles was set aside).
Attribution: [Meshy](https://www.meshy.ai/); paid plan, as the Stuffer Shack tile group's entry above records.
The name and emblem on the signs are those of a fictional corporation of the Shadowrun setting, as the concept
sheet drew them. Meshy added a second sign to the rear wall that the references do not show; its small
lettering was not legible and is painted over in the sign's own black, leaving the name and the emblem.

Modifications, all by `tools/envkit` (SRN project operator with Claude): the model was turned to the game's axes
and scaled; its textures were recompressed (colour 4096 DXT1, the other maps 2048); a glow map and a halo sheet
were made from its own colour for the roof sign and the tower windows; the mesh was shared out over nine tiles
(14,919 to 28,138 faces each, with the fence's sheets) with a ground square, a map picture and two main lights
each; everything above
5.2 metres carries `tilefade`; and a walkmesh was generated from its shape (442 to 826 faces a tile, where the
stock tiles of these two tilesets have at most 500). The north-east tile has a door record of type 58, the
invisible transition door, at the personnel door beside the vehicle door. The four corner tiles have path node
`A`, the four between them `I` (each open to the three sides away from the building), and the middle tile, all
building, `T`. The Meshy source, the full-detail spare, the references and the client captures stay in ignored
`output/envkit/`.

The group was first built at 9.5 metres on 2 by 2 tiles, the height at which the building filled four tiles.
That build was checked in the client and the Toolset and never published. Seen with a character at its door it
was too small: the door leaf measured about 1.6 metres against a figure of about 1.8. The operator chose 1.3
times that size on 2026-11-11, which makes the leaf about 2.1 metres by 0.98, and the 2 by 2 group was taken out
of the set files, palettes, pack and catalog and this one put in under the tile and group numbers it had freed.
Two things found on the first build stand. Its path nodes were first worked out with the kerbs between the
fence and the tile edge, half to three quarters of a metre wide, counted as ways through, and two of four
walkers sent from the far corners stopped short; a side now joins another only through ground a metre square
can stand on. And its first night look had a white wall beside the tower glowing and the tower windows dark;
the lit parts were restated, the tower windows by their colour.

Checked in the game client on 2026-11-11, as the 3 by 3 group. In a Modern Exterior area: by day from all four
sides and from above, with four walkers from the far corners of the area reaching the personnel door, the rear
and both sides, and the figure at the door standing under the top of its leaf; by night, where the roof sign
and the tower windows were lit and the rest was not; with `SetTextureOverride` as `docs/envkit/lights.md` gives
it, which put the lights and their halo out for the player and brought them back; with the player free and the
client's second-storey setting on always, where everything above 5.2 metres was hidden under the black lid; and
on the area map, which showed the nine pictures in place. In a Suburbs area by day: the same four walkers
reached their spots. Checked in the Toolset the same day, from the built packs: both palettes list
`Ares Depot 3x3` under Groups; painting it laid the nine tiles in order with no turn, as the saved areas
record, changed no other tile in Modern Exterior and repainted the sixteen tiles around it as asphalt edges and
corners in Suburbs; and in each it made one door by itself, of type 58, at the personnel door.

Checked further the same day, the group turned before painting and its door used as a transition. In the
Toolset, in Modern Exterior, the group was turned a quarter turn while it was pending (a right-click) and
painted: the saved area has the nine tiles turned together, no other tile changed, and the door moved and
turned with them. In the client, from that saved module, four walkers from the far corners reached the door,
the rear and both sides of the turned building. The door was then given an area transition to a waypoint in
the module's other area and clicked. The player walked up to it and nothing happened, and the blue plane the
game draws on a transition under the pointer stood out of the wall at a right angle. The door record was wrong
twice over, as `tools/envkit` wrote it, and the Stuffer Shack's with it: it was turned by the way the door
faces, where the set file wants that plus 90 degrees; and it lay on the door leaf, inside the ground the wall
closes, where no character can stand. With the saved door corrected by hand (turned a quarter turn, drawn 0.6
metres out of the wall) a click took the player to the other area, with the door's click script blank as the
Toolset leaves it, and a wooden door there linked back to it brought them out in front of the depot's door.
`tile.doorstep` now turns a hook and draws it out to open ground (the depot's by 0.625 metres, the shack's by
0.25), `convert.load_models` refuses a hook of any type but 58 (the user's rule of 2026-11-11, until further
notice), and both groups' door records were written again in both tilesets; their tiles came out of the
rebuild byte for byte the same.

The model's perimeter fence came back with nothing in its frames and its chain-link painted on the building
wall behind them, which showed when the fence was seen from an angle (the user, in the client, 2026-11-11).
On 2026-11-12 the fence was given its mesh and the wall was cleared, with no new generation. Six upright
sheets were hung in the frames (west, east, and the four short runs to the front and rear walls; 840 faces
over six of the nine tiles), cut into squares 0.76 metres a side that each show the whole of one wire
picture, `ek_ad_depot_w` (128 pixels, DXT5, 22 KB, drawn by `tools/envkit`), see-through between the wires.
The wires have a picture of their own because drawing them on the building's colour picture gave that an
alpha channel and doubled it, to 22 MB, over this repository's limit for one resource; it stays as it was,
11 MB with no alpha. The wall and walkway behind each run, from 1.75 to 4.3 metres up, were blurred over
0.12 metres and their relief levelled, which takes the painted mesh off and leaves a plain, soft grey
(`smooth` and `fence` in the game set; `convert.retouch`, `convert.sheets`). The tiles' walkmeshes, path
nodes, lights and door record came out the same; the area-map pictures changed slightly with the colour.
Looked at in plain software pictures of the finished model from each corner and along the east and west
sides: the sheets stand in their frames from pillar to pillar and the wall behind shows no mesh.

Checked in the game client and the Toolset on 2026-11-12, once the user let client runs go on. The fence, in a
Modern Exterior area from the rebuilt tiles: by day, each run seen close and slantwise from outside, both long
sides, all four corners and from above, shows wire mesh in its frames that the wall, the walkway and the far
fence are seen through, and no mesh on the wall behind; by night under the tiles' main lights the mesh takes
the light as the frames do. The sheets are the first tile parts here to show a picture with an alpha channel
and no material file, and the client draws them see-through as they are. The hidden top: with the client's
second-storey setting on its default (1, never) the top stays whatever the camera does; on 0 the top stays
while the player is seen clear of the building, at the door, beside it or far off, and goes under the black
lid when the building stands between the camera and the player; 2 (always) was checked on 2026-11-11. The
door, from the built packs: the Toolset, painting `Ares Depot 3x3` straight in Modern Exterior, made one door
of type 58 at the hook the set file now gives (0.625 metres out from the leaf, turned 180 degrees) and
changed no other tile; in the client, with only an area transition set on that door, the blue plane under
the pointer lay flat over the door's face, one click took the player to the waypoint in the other area, and
a wooden door there linked back brought them out standing on the step in front of the depot's door, 0.8
metres from the hook.

The first smoothing took the painted mesh off the wall's colour and relief only. The generator had put the
same mesh into the roughness and metallic maps of those texels, where it was left to catch a glancing light
(found measuring the maps in review, 2026-11-12: neighbouring texels differed by 3.8 and 4.3 of 255 there,
against 0.6 in the smoothed colour). `convert.textures` now smooths those two maps over the same texels and
reach, and the specular map is made from the smoothed metal; the differences fell to 0.3 and 0.4. Only the
group's roughness and specular maps changed in the rebuild. Seen again in the client by day and by night,
slantwise along the east and west fences: nothing looks different from the first check.

A third review on 2026-11-12 changed how the same work is done, and the group was built once more. Each
smoothed part is now worked on within its own texels and their margin instead of over the whole picture, and
parts are kept apart in the roughness and metallic maps as they were in the colour; the glow map is made from
the colour picture as retouched; the fence's sheets close the ground under them in the walk survey; and a
fence's ends, a door's measurements and the height of the ground under a door's hook are checked. For this
building none of that changes what is seen or walked: the models, walkmeshes, path nodes and door record came
out byte for byte the same, and the colour, roughness, specular, glow and halo pictures and five area-map
pictures differ slightly (the colour in 0.1 per cent of its texels, where smoothed parts meet; the glow in
0.001 per cent). Seen again in the client by day and by night from the same ten viewpoints: nothing looks
different from the checks before.

The Stuffer Shack's corrected door record, and both groups' doors in the Suburbs tileset, were checked in the
Toolset and the game client later on 2026-11-12, from the built packs. The Stuffer Shack was painted in a Modern
Exterior area, and the Stuffer Shack and the Ares Depot in a Suburbs area; the Toolset made a door of type 58
at each hook as it was painted and saved the three (the shack's 0.18 metres up, the depot's 0.32). Each door
was then given an area transition to a waypoint in front of the next and nothing else of it was changed, and
in the client a click on each door took the player on: from the shack in Modern Exterior to the shack in
Suburbs, from there to the depot, and from the depot back to the first.

## Ares Depot props (`srn_placeable`, `srn_2da`; 2026-11-11)

Fifteen envkit props from the same concept sheet as the Ares Depot tile group join `srn_placeable`, each with a
row appended to `srn_2da/placeables.2da` (22750-22764, labelled `[envkit]Ares Depot, ...`): reception desk
`ek_ad_desk`, surveillance console `ek_ad_console`, equipment lockers `ek_ad_lockers`, armory rack
`ek_ad_armory`, watch booth `ek_ad_booth`, vehicle gate `ek_ad_gate`, concrete barrier `ek_ad_barrier`,
checkpoint terminal `ek_ad_terminal`, drone dock `ek_ad_dronedk`, turret `ek_ad_turret`, gear crate
`ek_ad_crate`, pylon sign `ek_ad_pylon`, wall sign `ek_ad_sign`, rooftop unit `ek_ad_rooftop` and fence section
`ek_ad_fence`. No existing row
changes. Each prop is a compiled model, a collision file, a material file and its maps (colour 1024 or 2048, the
other maps at half that), and a blueprint named as its model, offered through the pack's `placeablepalstd.itp`
under the Modern Exterior and Modern Interior categories.

Origin: each prop was cropped from the operator's concept sheet and redrawn locally with Qwen-Image 2.1 as a
plain reference, then generated by the operator's Meshy account through the pinned `meshy-cli@0.4.0` at 1,623
to 12,051 triangles (attribution: [Meshy](https://www.meshy.ai/); paid plan, as the Stuffer Shack tile group's
entry above records). No third-party mesh or texture was used. The references for the equipment
lockers, armory rack, checkpoint terminal, drone dock and turret were drawn without the fictional corporation's
name and emblem; the other props keep what the sheet drew on them.

Modifications, all by `tools/envkit` (SRN project operator with Claude): each model was turned to the game's
axes and scaled to a stated height, and its textures were recompressed. The wall sign hangs 2.4 metres above
the spot it is placed on. Ten props (all but the lockers, barrier, crate, rooftop unit and fence) have a glow map
for their lit parts, nine of those a halo sheet as well, and a lights-out material (`<name>_o`) as
`docs/envkit/lights.md` describes; their blueprints are not static, so that a script can reach them. Three
props were retouched after the first client check. The turret came back with its barrel along the model's side
and is turned a quarter turn, so that it points to the front. The rooftop unit's colour is multiplied by 0.8:
it matched its own pale reference and stood out nearly white beside the others by day. Meshy made the fence's
chain-link mesh two solid smeared panels; its posts, rails, barbed wire and concrete base are kept, and the two
panels are redrawn by place on the model as a diamond mesh of 16 millimetre wire 90 millimetres apart, seen
through between the wires (the colour map of this one prop has an alpha channel, DXT5), with the relief map
levelled there. Its concrete base came back with a smeared red hazard marking on the right half of its front
and a fainter one on the right half of its back. On 2026-11-12 both were taken off by their tint, with no new
generation (`smooth` with `tint` in the game set: only the reddened texels change, each to the concrete about
it, and the rest of the face keeps its weathering; smoothing the whole face was tried first and left a plain
panel beside weathered ones), and the mesh's wires were given the posts' tone (88, 88, 85; at 118, 122, 126
they read lighter than the posts). The prop's colour, relief, roughness and specular maps changed and its model
did not. Seen in the client the same day from the converted files that were copied into the pack, by day, from
front and back, square and close on each half of the base. The model also came back with a hole: on the front
of the base's left half two of its faces lie over each other and leave a wedge between them open, through
which the ground showed. The same day it was closed with one face between three of the model's own vertices,
drawn with their own places on the picture (`close` in the game set; `convert.closed`); the model gained that
face and no vertex. The picture under the wedge had never been drawn on by the generator and held a broken
piece of the left hazard stripe, so that stripe was taken off by its tint as the smears were: the front of the
left half now shows two stripes where the back shows three, with a paler patch where the third was. Seen in
the client again from the same viewpoints. Left as generated: on the back the stripes are blurred at one
corner. The mesh was first
laid by each texel's x + y, which put the wires on the two faces of a panel out of step by the panel's
thickness; since 2026-11-12 it is laid along the way each panel runs, so one face's wires stand behind the
other's (only the colour map's alpha changed; seen in the client by day, square, slantwise and close, with a
barrier behind it seen through the mesh).

Checked in the game client on 2026-11-11: by day and by night with their lights on, from the converted files
that were copied into the pack; the fence, turret and rooftop unit again by day after their retouching, from
front, back and side, with a figure behind the fence seen through its mesh from both faces; and by night from
the pack's files, where `ReplaceObjectTexture` put the lights of all ten lit props out and brought them back.
Checked in the Toolset the same day, from the built packs: the Standard tab lists the fifteen blueprints under
their Modern Exterior and Modern Interior categories, and a painted fence section and turret were saved with
their rows and names, the fence static and the turret not.

The wall sign was first published dark. Its lit parts were boxed where the model stood before it was hung 2.4
metres up, so the boxes held none of it: its glow map was black and it had no halo, and the night check above,
which looked at the ten lit props together, did not catch it (found reading the glow map in review,
2026-11-12). The boxes were moved up with the model and the sign converted again: its glow map and model
changed and it gained a halo sheet (`ek_ad_sign_h`); its row, blueprint and other maps are as they were.
`tools/envkit` now refuses a lit, painted, smoothed or wire-mesh box that holds none of the model, and a set
whose box or fence lies wholly above or below its model. Checked in the game client the same day, from the
pack's files, by night beside the pylon sign: the sign's face and light bar are lit with a soft halo, go dark
with `ReplaceObjectTexture` and come back.


Four props light what stands round them since 2026-11-14 (operator, of the lamps of the older sets: "Yes"),
each by a light in its row of `placeables.2da`; no model or other file of theirs changed. The watch booth is
lit from its floodlight (lightcolor row 3, bright white), and the vehicle gate from its left post's top light,
the checkpoint terminal from its top lamp and the drone dock from under its arm (row 2, white). Since 2026-11-15 the terminal only glows again and the dock's light is row 1, dim white (operator, of the night
captures: "several of those prop lights are too bright", "cast lights should only be on things that should
actually cast light into an area in addition to glowing"). The armory rack, terminal, drone dock and wall sign
had their halo sheets remade the same day, each lit part measured on its best-lit upright side, from the
converted sources restored from the archive, and were seen by night in the game client. A row holds
one light, and the game draws a star-shaped flare where it stands: the gate's was first set between its posts,
where the star hung on the bare beam, and was moved to a post's lamp; its other post's light and the dock's
pillar lamps only glow. Checked in the game client the same day, by night: from the converted files of
2026-11-11, restored from the archive of the worktree they were made in
(`phenomorpher-worktree-output-2026-11-14-v1`) and the same byte for byte as the pack's, the ground and the
figures round each lit; and from the pack's files, where the lights of the ten lit props, these four's cast
light among them, were put out by script and brought back.
## Ares Depot reskins: Eagle Security, Knight Errant and ZDF tile groups (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`, `srn_t_srx01`; 2026-12-11)

Contributor: SRN project operator with Claude Code (`tools/envkit`). Three security companies' buildings that their
concept sheets drew as near copies of the Ares Depot are that building in each company's livery instead of three
more generated models (user decision, 2026-12-10; the three approved beside their references, 2026-12-11): the
Ares Depot's mesh and maps (the Ares Depot tile group above, Meshy from the project's own reference), with a new
colour, glow and relief picture each. `ek_es_post` is Eagle Security (group `Eagle_Security`, `Eagle Security
Precinct 3x3`), `ek_ke_post` Knight Errant (`Knight_Errant`, `Knight Errant Post 3x3`) and `ek_zd_post` the Zone
Defense Force (`ZDF_Command`, `ZDF Command Post 3x3`); each is a 3 by 3 group with the depot's footprint, walkmesh
and door hook (type 58), offered in D20 Modern Exterior (`dgt04` tiles 579-605, groups 70-72), D20 Suburbs (`udp1`
tiles 802-828, groups 118-120) and the merged `srx01` (under Security since 2026-12-22). No existing tile or group number changes.
Each model's nine compiled tiles, walkmeshes, area-map pictures, material, maps (colour and relief at 4096, shine,
roughness, glow, halo, fence wire) and lights-out material live in `srn_t_common` (39 files each).

The livery is stated in `tools/envkit/sets/ares-depot-game.json` as a `reskin` of `ek_ad_depot`
(`docs/envkit/sheet-runbook.md`, "A building in another company's livery"): the Ares red paint turned to the
company's colour where it has one, the Ares signs, tower mark, gate pillar marks and west wall panel covered by the
company's sign faces and emblem, and the faint Ares triangle on one barrier covered with the concrete of the barrier
beside it (`copy`). The nine pictures laid on
(`tools/envkit/sets/liveries/`: a main sign face, a second panel and an emblem per company) are the project's own:
the sign faces were drawn with Codex CLI's image generation from crops of the project's Eagle Security, Knight
Errant and ZDF concept sheets, and each emblem is cut from its company's main sign face. No Ares mark is left on
any of the three: the generator had modelled the Ares lettering 3 to 5 cm proud of the sign boards, which showed
through the first build's new signs in the client (user, 2026-12-11), so the four sign boards and the two pillar
plates are pressed flat in the mesh and the roughness and metal are evened out under each picture. The four sign
boards are each one clean panel besides (`board`): the generator had cut their texture into hundreds of pieces along
the Ares letters, whose outlines came back faintly at a distance under any picture (user, 2026-12-11). Those are the
only differences between these meshes and the depot's. The depot's master model was restored, hash-checked, from
the project's archive (`envkit-asset-sheets-worktree-ignored-2026-11-17-v1`).

The three reskins' relief maps (`ek_es_post_n.dds`, `ek_ke_post_n.dds`, `ek_zd_post_n.dds`) shipped at 4096 under size
exceptions (user, 2026-11-17: "Yes, full 4K normals") until 2026-12-22, when they went down to 2048 with the power
station's, so the NWSync download build takes them under its 15 MiB file limit (user, 2026-12-22: "Shrink them",
said of the power station's map and the Defiance diffuse, then "Keep all five" for these three too, which replaces
the 2026-11-17 approval of these three at full 4K). Each dropped its top mipmap level and kept every smaller level
byte for byte: 5,592,560 bytes, the same ATI2 format; the colour maps stay at 4096.

Checked: every marked surface measures flat after pressing (`convert.relief_under`: 0.2% or less of each stands
out of its plane; a decal is refused over 3%), and the signs were looked at square on and from raking angles in
`envkit view`. In the client the first build (decals only) was walked, and the pressed build captured by day and night in both tilesets (signs lit and whole by night). The last build, which lays each picture face by face to take streaks out of the lettering, was looked at in close renders only.

## Saeder-Krupp Yard tile group (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`; 2026-11-12)

The third envkit building: a grey and yellow logistics and fabrication yard with three roller-shutter loading
docks under a Saeder-Krupp sign, a DENVER FRFZ tower bay to the west, an open crane bay to the east and a
service side to the north, with a fenced yard in front, as a 3 by 3 tile group, `SK_Yard`, offered in D20
Modern Exterior (`dgt04`, on Concrete) and D20 Suburbs (`udp1`, on Asphalt). Its nine tile records are appended
to each set file (`dgt04` tiles 447-455, group 59; `udp1` tiles 689-697, group 108) and the group is listed
under Groups in each palette as `Saeder-Krupp Yard 3x3`. No existing tile or group number changes. The nine
tile models (`ek_sk_yard_t00` to `_t22`, compiled), their walkmeshes, area-map pictures (`ek_sk_yard_m00` to
`_m22`) and the materials and maps of the ten models the group shows live in `srn_t_common`: the group's own
(`ek_sk_yard`) and one for each model placed in it (`ek_sk_yardp1` to `p9`), each with its colour, `_n`, `_s`
and `_r` maps, and for the five with lit parts a glow map `_i` and a lights-out material `_o`, four of them
with a halo `_h`.

Origin: the concept sheet `05_saeder_krupp_logistics_and_fabrication_yard.png` was supplied by the SRN project
operator (an OpenAI-generated sheet from the operator's own brief). The building is five models generated by
the operator's Meshy account through the pinned `meshy-cli@0.4.0` from references redrawn locally with
Qwen-Image 2.1. A first generation of the whole building as one model was set aside: one generation carries
one 4096-pixel picture, which on a building this size gave about 47 texels a metre against about 190 on a prop.
The operator then had it made in pieces (2026-11-12): the sheet's front and rear elevations were each cut into
a west, a centre and an east section, each section redrawn as a standalone block, and each block generated from
its front and rear views. The east block came back right on both faces. The west and centre blocks came back
with faithful rears and plain fronts, and their fronts were generated again from the front views alone; each
front stands back to back with the block it mends, each one's plain wall inside the other. The five models were
remeshed by Meshy to 41,959 (centre, rear), 31,641 (centre, front), 33,739 (west, rear), 24,905 (west, front) and
43,664 (east) triangles, 175,908 together, under the 200,000-triangle budget the operator set for larger
buildings on 2026-11-11 (the centre, centre-front and east blocks were remeshed a second time from the same
generations to come within it). Attribution: [Meshy](https://www.meshy.ai/); paid plan, as the Stuffer Shack
tile group's entry above records. The name and emblem on the sign are those of a fictional corporation of the
Shadowrun setting, as the concept sheet drew them; the sheet misspelt DENVER on the tower panel, and the
reference was drawn with it spelled right.

Modifications, all by `tools/envkit` (SRN project operator with Claude): each model was turned to the game's
axes and scaled, and placed in the group (`tiles.parts` in the game set) with five fence sections, the vehicle
gate, two utility barriers, two pallet stacks and two crate sets of the yard's own props; each model's
textures were recompressed (the building's colour 4096 DXT1, the other maps 2048). The building is sized by its
doors: the centre's rear service door, where the door record is, has a leaf of about 2.15 metres, and the west
blocks are scaled so that the annex's own door is 2.0 metres, which leaves the tower bay about 2.5 metres above
the centre's parapet; the east block's crane bay is lined up with the centre front. Glow maps were made from
the models' own colour for the sign, the lamps over the docks, two pole lamps, two floodlights, the lamp over
the west annex door and the red light on a stack, and the gate's beacons are lit as on the placeable. The
three dock doors' roller shutters came back as a wavy moiré, slats finer than the picture's texels: their faces
were smoothed and drawn again with a joint every 0.12 metres, the lettering between them left as generated
(operator, 2026-11-12). A railed-off square on the crane bay's floor, under a metre from the covered vehicle
beside it, left too narrow a way into the back of the bay and was taken off the east block (operator,
2026-11-12); the floor under it stays, with four small marks of its posts' feet painted on it. Nothing else was
retouched. The meshes were shared out over nine tiles (6,044 to 65,420 faces each) with a ground square, a map
picture and two main lights each; everything above 5.0 metres carries `tilefade`; and a walkmesh was generated
from their shape (1,456 to 2,656 faces a tile, where the stock tiles of these two tilesets have at most 500),
with ground too narrow to stand on, as between the fence's sections, closed in it. Each tile's path node was chosen
from its ground for the group as a whole (`tile.path_nodes`); three are stated in the game set (`tiles.nodes`: the
south-east tile V turned 90, the apron's H turned 270, the door's N), as the walk checks in the client showed walks
need.
The crane bay's floor and the docks' apron, 0.55 metres up, are walked at their own height and climbed over
their outer half metre. The north middle tile has a door record of type 58, the invisible transition door, at the service
door. The Meshy sources, the full-detail spares, the references and the client captures stay in ignored
`output/envkit/`.

Checked in the game client on 2026-11-12, in a Modern Exterior area laid from the pack's files: by day from
all four sides, two corners, the front and from above, and at the service door; by night, where the sign, the
lamps over the docks, the pole lamps, the floodlights, the lamp over the annex door and the gate's beacons were
lit and the rest was not; and with the player free, where everything above 5.0 metres was hidden under the
black lid. Seen from the south with the player inside the fence, the client cut the fence away about the
player's line of sight, as it cuts the lid away in the free views here and in the Ares Depot's; the fence is
whole in every other view and in the models. Painted in the Toolset the same day, in a Modern Exterior area and
in a Suburbs area, the group laid its nine tiles in order with no turn, and in each area made one door by
itself, of type 58, at the service door; in the Suburbs area the Toolset also repainted the sixteen tiles
around the group. With the two Toolset-saved areas' doors chained in the client, clicking the service door in
each took the player to the other area, where the group stood at its door as painted. Painted again turned, a
quarter turn in Modern Exterior and a half turn in Suburbs, the nine tiles turned together into their places and
the door moved and turned with them, and in the client its two doors took the player across and back again.
Four walkers sent from the far corners of a 90-metre area reached the service door, the yard inside the fence
(round the fence's ends) and both sides of the building, in a Modern Exterior area by night and a Suburbs area by
day, before the bay and apron were walked at their height. Built again with them walked and the railed-off square
taken away, walkers bound for the service door, the north and east sides, the apron and the bay gave up their walks
and walked straight at their targets until the fence or the building stopped them: the engine could not follow the
routes the tiles' path nodes planned (the old nodes joined ground outside the fence to the yard round its ends, split
the door's tile in two, and joined the bay to the apron only by the apron's south side). With the nodes chosen and
stated as above, the walk check of the same day (`envkit check group --mode walk`), in both areas, sent twelve
walkers from the far corners of the area to the service door, the four sides of the building, the apron, the front,
gap and back of the bay, the bay's far corner and the ground north of the building at two places, and one from the
next tile east into the bay's far corner: all thirteen arrived. By night `SetTextureOverride`, as `docs/envkit/lights.md` gives it, for the group's own model and the four
of its parts that are lit, put out the sign's glow, the pole lamps, the floodlights and the stack light and
brought them back; the sign's white lettering stays readable unlit, as paint.

## Saeder-Krupp Yard props (`srn_placeable`, `srn_2da`; 2026-11-12)

Fourteen envkit props from the same concept sheet as the Saeder-Krupp Yard tile group join `srn_placeable`,
each with a row appended to `srn_2da/placeables.2da` (22765-22778, labelled `[envkit]Saeder-Krupp Yard, ...`):
office desk `ek_sk_desk`, loading console `ek_sk_console`, tool lockers `ek_sk_lockers`, crate set
`ek_sk_crates`, pallet stack `ek_sk_pallets`, shipping container `ek_sk_cont`, vehicle gate `ek_sk_gate`,
forklift `ek_sk_forklift`, fuel dispenser `ek_sk_fuel`, fence section `ek_sk_fence`, security booth
`ek_sk_booth`, wall sign `ek_sk_sign`, pylon sign `ek_sk_pylon` and utility barrier `ek_sk_barrier`. No existing
row changes. The sheet's rooftop unit was not made: it is the Ares Depot's (`ek_ad_rooftop`). Each prop is a
compiled model, a collision file, a material file and its maps (colour 1024 or 2048, the other maps at half
that), and a blueprint named as its model, offered through the pack's `placeablepalstd.itp` under the Modern
Exterior and Modern Interior categories.

Origin: each prop was cropped from the operator's concept sheet and redrawn locally with Qwen-Image 2.1 as a
plain reference, then generated by the operator's Meshy account through the pinned `meshy-cli@0.4.0` at 1,713
to 12,223 triangles (attribution: [Meshy](https://www.meshy.ai/); paid plan, as the Stuffer Shack tile group's
entry above records). No third-party mesh or texture was used. The references for the office desk, tool
lockers, shipping container, forklift and fuel dispenser were drawn without the fictional corporation's name
and emblem; the crate set, vehicle gate, security booth and the two signs keep the branding the sheet drew on
them. The pallet stack is the first the concept sheets make, and stands for the two other sheets that draw one.

Modifications, all by `tools/envkit` (SRN project operator with Claude): each model was turned to the game's
axes and scaled to a stated height, and its textures were recompressed. The wall sign hangs 2.4 metres above
the spot it is placed on. Seven props (the desk, console, gate, fuel dispenser, booth and the two signs) have a
glow map for their lit parts, a halo sheet and a lights-out material (`<name>_o`) as `docs/envkit/lights.md`
describes; their blueprints are not static, so that a script can reach them. Meshy made the fence's chain-link
two solid panels; its posts, rails, razor wire and concrete base are kept, and the two panels are redrawn by
place on the model as a diamond mesh of 16 millimetre wire 90 millimetres apart in the posts' tone, seen
through between the wires (the colour map of this one prop has an alpha channel, DXT5), with the relief map
levelled there. Nothing else was retouched. The shipping container came out 3.5 metres wide at 2.6 metres tall,
against 2.44 metres for a real one, and was left as generated.

Checked in the game client on 2026-11-12: by day from front, back and side with a figure for scale, from the
converted files; and by night from the pack's files, where `ReplaceObjectTexture` put the lights of the seven
lit props out and brought them back. Checked in the Toolset the same day, from the built packs: the Standard
palette lists the eight outdoor props under Modern Exterior and the six others under Modern Interior, and a
vehicle gate, wall sign, security booth, fence section, office desk and crate set painted from it were saved with
their rows, names and tags, the fence and crates static and the four lit ones not.


Two props light what stands round them since 2026-11-14 (operator, of the lamps of the older sets: "Yes"),
each by a light in its row of `placeables.2da`; no model or other file of theirs changed. The security booth
is lit from its roof floodlight (lightcolor row 3, bright white) and the loading console from its top lamp
(row 2, white). Since 2026-11-15 the console only glows again (operator: "the other terminal needs it's cast light removed
too"); its halo sheet was remade the same day and seen by night in the game client. The vehicle gate's amber beacons and lamps are warning lights and only glow: a white light set
between them hung a star-shaped flare in the air over the gate, and was taken out again. Checked in the game
client the same day, by night: from the converted files of 2026-11-12, restored from the archive of the
worktree they were made in (`phenomorpher-worktree-output-2026-11-14-v1`) and the same byte for byte as the
pack's, the ground and the figures round each lit; and from the pack's files, where the lights of the seven
lit props, these two's cast light among them, were put out by script and brought back.
## Rail Freight Depot tile group (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`; 2026-11-13)

A generic rail freight depot laid out round two tracks, as one 8 by 8 tile group, `RF_Depot`, offered in D20
Modern Exterior (`dgt04`, on Concrete) and D20 Suburbs (`udp1`, on Asphalt): a weathered warehouse with a RAIL
FREIGHT sign and its dock warehouse behind it, a control tower, an office and a service bay with a fenced yard, a
covered loading platform beside the south track, a gantry crane over the north track on its own runways, and the
two tracks themselves, which run straight through the group, cross over at both ends into a passing loop and leave
by its west and east edges on tile-row centres. Its 64 tile records are appended to each set file (`dgt04` tiles
456-519, group 60; `udp1` tiles 698-761, group 109) and the group is listed under Groups in each palette as `Rail
Freight Depot 8x8`. No existing tile or group number changes. The 64 tile models (`ek_rf_depot_t00` to `_t77`,
compiled), their walkmeshes, area-map pictures (`ek_rf_depot_m00` to `_m77`) and the materials and maps of the ten
models the group shows live in `srn_t_common`: the warehouse's own (`ek_rf_depot`) and one for each model placed in
it (`ek_rf_depotp1` to `p9`: the platform, crane, tower, dock warehouse, office, service bay, track merge, straight
track and crane runway), each with its colour, `_n`, `_s` and `_r` maps. Nothing in the group glows; its tiles
carry the usual two main lights.

Origin: the yard's concept sheet `56_denver_rail_yard.png` was supplied by the SRN project operator (an
OpenAI-generated sheet from the operator's own brief, made generic at the operator's word: no city or company names,
"words like Freight and relevant symbols are ok"). The control tower, office and service bay were generated from
views of it redrawn locally with Qwen-Image 2.1. The warehouse, its dock warehouse, the loading platform and the
gantry crane were generated from four images the operator made with ChatGPT from one shared design
(`56b_rail_freight_depot.png`), taken as references as they were. All seven were generated by the operator's Meshy
account through the pinned `meshy-cli@0.4.0`; the buildings were remeshed by Meshy, the office generated a second
time after the first came back washed out. The building, its own triangles and those of the models placed in it
that are not props, is 175,896 triangles, under the 200,000-triangle budget for larger buildings. Attribution:
[Meshy](https://www.meshy.ai/); paid plan, as the Stuffer Shack tile group's entry above records. The track is
not generated: `tools/envkit/track.py` builds it, a 10 metre straight piece and a 30 metre merge of standard-gauge
track on ballast (rails 1.435 metres apart on concrete sleepers every 0.625 metres), and paints its maps. It builds
the crane runway the same way: a 10 metre piece of two crane rails a metre apart, 0.23 metres high, each on a sole
plate clipped to one concrete ground beam (operator: "i think we need to add the crane tracks, we'll need those as
a prop anyway and the scene looks weird without it"). The runway is also a placeable of the game set, to go into
`srn_placeable` with the yard's props.

Modifications, all by `tools/envkit` (SRN project operator with Claude): each model was turned to the game's axes
and scaled, its faces seen from behind turned round (but not the back halves of sheets made of two faces back to
back, which the first builds turned onto their fronts) and its normals turned to its faces, and placed in the group
(`tiles.parts` in the game set): the tracks on the rows' centres, the merges at both ends (the east one turned half
round), the platform west of the warehouse with its edge 1.7 metres from the south track's centre (operator: its
first place, across the warehouse's dock apron, was "not working out"), the crane over the north track between the
switches with a leg either side of it, outside both tracks' corridors, and four runway pieces under each leg on the
line of the short rails the crane came back standing on. Those were taken off the crane (its `clear`: about 500
faces under each leg, none higher than 0.26 metres; its wheels, 0.22 metres up, kept and standing on the runway's
rails). The crane and its runways stand a metre further north than first laid, where its north leg's edge lay on the
middle of the line between two tiles (see the checks below). The other buildings stand clear of the tracks. The
containers, light towers and rolling stock of the sheet are props a builder places, not parts. Each model's textures
were recompressed (the warehouse's and the larger buildings' colour 4096 DXT1, the other maps 2048). Retouching is
described below. The meshes were shared out over 64 tiles (0 to 15,085 faces each) with a ground square, a map picture and
two main lights each; everything above 4.5 metres carries `tilefade`; and a walkmesh was generated from their shape
(18 to 1,914 faces a tile, where the stock tiles of these two tilesets have at most 500). The tracks and runways are
drawn but walked flat across. The loading platform's deck, 1.24 metres up, is walked at its height where its stairs
lead up to it: the walkmesh climbs the stairs, and the deck's edge is closed elsewhere (operator: "the stairs up onto
platform, and the platform itself should be walkable"). Each tile's path node was chosen from its ground for the
group as a whole (`tile.path_nodes`); three are stated in the game set (`tiles.nodes`: the tile south-east of the
warehouse, `t04`, W with no turn; the tile east of the service bay's yard, `t06`, J turned 90; the tile north of it,
`t15`, I turned 270), as the walk checks in the client showed walks need. The tile at the warehouse's
door, `t23`, has a door record of type 58, the invisible transition door. The Meshy sources, the references, the
track sources and the client captures stay in ignored `output/envkit/`. Three flaws the first build left were
retouched (operator: "Fix these", 2026-11-13): the tower's sign read "PREIGHT", and the right of its P's bowl and the
end of its middle bar were painted over in the sign's ground colour to make an F (`paint`); a slit 1.4 to 2.3 metres
up the warehouse's long east wall was filled between its own vertices (`fill`); and the crane's leg sills, which
showed gaps from outside, were filled where they were open and given backs where their faces were wound inward
(`fill`, `inside` boxes). The crane prop has the same changes. Seen again in the client by day on 2026-11-14
(`envkit check group --mode day`): the tower's sign reads FREIGHT. The rebuilt walkmeshes differ from the last
walk-checked build only in how they are cut (at most 0.4 square metres of walkable ground on any of seven tiles), so
the walk check was not run again.

Checked in the client on 2026-11-13 (`envkit check group --mode walk`, in a Modern Exterior and a Suburbs area 14
tiles across). Walkers sent from the area's far corners arrived, in both areas, outside the warehouse's door, at its
south side, on the ground north of the crane's north leg, at both ends of its south leg and in the service bay's
fenced yard, at its corner furthest round from the yard's way in, and so did the walker sent there from the next
tile south. That one had walked straight at it and stopped against the yard's fence in every run before, and earlier
runs had counted it as arrived, half a metre from its target across the fence; the check now refuses a walker with
something in the way between it and its target (`checks.walled`). Walkers sent from chosen starts showed every walk
into the yard from the south or the east, from outside the group or inside it, walked into the fence, and walks from
the north arrived. With the tile east of the yard stated J turned 90, so that walks from the south go round and come
in from the north, and the tile north of it stated without its south side, which opened only onto the metre of yard
behind its fence, all of them arrived in both areas: from the next tile south, from three tiles east, from inside
the group south-east and east of the yard, from north-east of it, and one from the south to the ground just north of
the yard. After the runways were laid and the crane's stub rails taken off, the walk to the ground beside
the crane's north leg gave up in every run in both areas, though nothing walkable had changed. Swapping the tiles'
walkmeshes back showed it was the two tiles the leg crosses: their shared side's middle, where the engine puts the
exit between them, lay on the leg's edge. A metre further north it arrived. On the platform, in the build before the
runways, a walker from the ground east of the stairs reached the deck at their head and one sent nine metres along
the deck, over a tile line, arrived; one sent twenty metres along it gave up after about eight, and ones sent onto
its far end from the ground stopped at its edge. Long walks to the deck are not planned (the check sends none).

Rebuilt the same day without turning the back halves of two-faced sheets onto their fronts, which changed the
walkmesh faces of many tiles though not the ground walked on; the walk check passed again in both areas, every walker
arriving.

Painted in the Toolset on 2026-11-14 from packs built from main after the merge (`envkit toolset prepare --size
12`: an area 8 tiles across, the size used before, leaves the 8 by 8 group no room beside the start point). In one
user folder the group went down unturned in a Modern Exterior and a Suburbs area, in another a quarter turn in
Modern Exterior and a half turn in Suburbs. Each painting laid all 64 tiles (456-519 and 698-761) with the turn
asked for, and made one door of type 58 at the warehouse's hook, its place and bearing turned with the group, as
the saved areas record (`envkit toolset saved`). Nine of the yard's props were placed from the palette beside it,
from both of its categories, the light tower among them; each kept its `placeables.2da` row, name and static
setting (the light tower not static, the rest static). In the client (`envkit check doors`) clicking each
warehouse door, in both folders, took the player to the other area's door.

## Rail Freight Yard props (`srn_placeable`, `srn_2da`; 2026-11-13)

Twenty-one envkit props of the same generic rail freight yard as the Rail Freight Depot tile group join
`srn_placeable`, each with a row appended to `srn_2da/placeables.2da` (22779-22799, labelled `[envkit]Rail Freight
Yard, ...`): loading platform `ek_rd_platform`, gantry crane `ek_rd_crane`, crane rail `ek_rf_runway`, switcher
locomotive `ek_rf_switcher`, boxcar `ek_rf_boxcar`, tank car `ek_rf_tankcar`, flatcar `ek_rf_flatcar`, loading dock
`ek_rf_dock`, transfer shed `ek_rf_shed`, walkway `ek_rf_walkway`, stair tower `ek_rf_stairs`, office module
`ek_rf_office`, 20 ft and 40 ft containers `ek_rf_cont20` and `ek_rf_cont40`, crates on pallets `ek_rf_crates`,
hazmat drums `ek_rf_drums`, cable reel `ek_rf_reel`, pipe stack `ek_rf_pipes`, pallet jack `ek_rf_jack`, light
tower `ek_rf_light` and dumpster `ek_rf_dumpster`. No existing row changes. Each prop is a compiled model, a
collision file, a material file and its maps (colour 1024 or 2048, the other maps at half that), and a blueprint
named as its model, offered through the pack's `placeablepalstd.itp` under Modern Exterior (Structures, Streets)
and Modern Interior (Containers). The loading platform, crane and crane rail are the models the depot group shows,
offered for builders to place on their own; the rest are the yard's props, which the group leaves out.

Origin: the yard's props were cropped from the operator's concept sheet `56_denver_rail_yard.png` and redrawn
locally with Qwen-Image 2.1 as plain references, generic as the operator asked (no city or company names; the
containers without the sheet's mark). The loading platform and the gantry crane were generated from two of the
operator's ChatGPT images of the depot (`56b_rail_freight_depot.png`), taken as references as they were. All but
the crane rail were generated by the operator's Meshy account through the pinned `meshy-cli@0.4.0`, at 3,594 to
12,710 triangles as shipped (attribution: [Meshy](https://www.meshy.ai/); paid plan, as the Stuffer Shack tile
group's entry above records); the boxcar a second time. No third-party mesh or texture was used. The crane rail is
not generated: `tools/envkit/track.py` builds it, as the depot's entry above says.

Modifications, all by `tools/envkit` (SRN project operator with Claude): each model was turned to the game's axes
and scaled to a stated height, its faces seen from behind turned round (but not the back halves of sheets made of
two faces back to back) and its normals turned to its faces, and its textures were recompressed. The containers
were drawn out along their length to 6.06 and 12.19 metres at 2.6 metres tall (they came back a third to a half
short), and the 20 ft container's open door end was closed with two faces between its own vertices. The crane's
short stub rails under its legs were taken off, as in the group. The faces of the dumpster, the 20 ft container and
the loading dock were given backs (`inside`), since the client showed what stood behind them through the gaps of the
dumpster's slatted lid (operator: "the dumpster has some see through spots"), a slit at the container's door end and
an opening under the back of the dock's roller door; each now shows its own inside there. Two came out the wrong
size and were set again (operator: "resize the office module and light tower"): the office module from 3.0 to 3.9
metres tall, where its walls had stood 2 metres and its doors about 1.7, and the light tower from 7.5 to 5.0 metres,
where its lamp heads had been nearly 2 metres across. The trucks of the switcher, boxcar, tank car and flatcar were
drawn in across the track (`wheels`), their wheels having stood 0.15 to 0.2 m outside the rails (operator: "fix the
wheel spacing on the rolling stock"): below the trucks' tops, each truck by the same measure, so that the backs of its
wheels stand 0.68 m either side of the car's middle as a standard-gauge wheelset's do, the bodies above as they were.
The four were lifted 0.312 m, the track's height, to stand on its rails. Further flaws were
retouched (operator: "Fix these", and "one of the posts on the walkway is misplaced from the corner too"): the stair
tower's wavy handrails were taken off (`clear`, rods along the flights and boxes on the landings) and straight steel
ones built in their place (`built` railings, coloured from the model's own steel); the walkway, which no stairs led
up to, was given a straight flight of eleven treads, a stringer each side and handrails up to its deck's south edge,
with its south railing built again round the head of the stairs, and its north-east leg, generated 1.7 metres in
from its corner, was moved out to it (`move`) and the brace left standing out past the corner taken off; the office
module's roof ridge was filled at two notches (`fill`) and its smeared window panes covered by thin built panes of
plain dark glass inside their frames, with a frame-grey mullion over the one drawn light (`built` bars; the generated
glass lies in up to four layers that share their picture with other faces, so painting it was not enough). The crane's leg sills were mended as in the group. The light tower's four lamp heads glow on
their front faces: it has a glow map for them, a halo sheet and a lights-out material (`ek_rf_light_o`) as
`docs/envkit/lights.md` describes, and its blueprint is not static, so that a script can reach it. It also lights the
ground round it (operator: "Yes, try it", on whether its lamps cast light): its row names light colour 3 (bright
white) 4.2 metres up and half a metre in front of its mast, at its lamp heads. Meshy drew
lenses on the backs of the heads too; those stay unlit. Its halo sheet was remade on 2026-11-15, each lit part measured on its
best-lit upright side, and seen by night in the game client; its light stays. The loading platform is scenery to
walk round: its collision is a block over its footprint, and the game does not stand characters on a placeable
(tried in the client on 2026-11-13 with a walkmesh of walkable deck and stairs: walkers sent onto it stopped on the
ground at its edge; see `docs/envkit/sheet-runbook.md`). The depot group's platform is walked on.

Checked in the game client on 2026-11-13, from the converted files, by day from front, back and side with a figure
for scale (the dock, container, office and light tower again after the changes above); the light tower, office and
dumpster again by night; and the light tower from the pack's files by night, its
lamps lit, put out by `ReplaceObjectTexture` and on again, and once more with its cast light (the ground round it
lit, dark when put out by `SetPlaceableIllumination` and `RecomputeStaticLighting`, and lit again). The four cars
were seen again standing on laid track, low along the rails and from the side: their wheels on the rails. A lighter or darker triangle shows on a flat side of the
boxcar seen side-on, on either side and with the car turned either way round: the area's sky reflected in its large
smooth panels, not the model (its maps are even there, and splitting its faces small did not change it). The
walkway, stair tower, office module and crane were seen again by day on 2026-11-14 after the retouching above: the
walkway's stairs and moved leg, the tower's straight rails, the office's glass and the crane's sills. Not yet
opened in the Toolset.

On 2026-11-15 the gantry crane's collision file `ek_rd_crane.pwk` was written again (operator: "the crane placeable
should NOT block walking underneath it"): a block under each of its two legs in place of one on its whole
footprint, 13.9 metres of open ground between them (`walkUnder` in the game set, `convert.standing`). The model was
converted again from its archived source and came out byte for byte as the pack holds it, as did its maps; only the
collision file changed. In the game client a walker sent to the middle under the beam stood there, and one sent
through from side to side went straight.

On 2026-11-16 every envkit placeable in the pack was measured for the same fault (clear ground under it that one
block on its footprint shuts; 101 models). The transfer shed `ek_rf_shed`, a roof on four posts, was the only other:
its collision file was written again with a block under each post (`walkUnder`). The model was converted again from
its archived source and came out byte for byte as the pack holds it, as did its maps. Signs and banners hung over
head height had no block already. In the game client the same day a walker sent to the middle under the roof stood
there, and one sent through from side to side went straight.

## Iron Sight Arms tile group (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`; 2026-11-14)

A street gun shop with an indoor range: a single-storey riveted steel shop front under an IRON SIGHT ARMS sign, with a
projecting pistol sign, and a long range wing behind it, as one 2 by 3 tile group, `Iron_Sight_Arms`, offered in D20
Modern Exterior (`dgt04`, on Concrete) and D20 Suburbs (`udp1`, on Asphalt). Its six tile records are appended to each
set file (`dgt04` tiles 520-525, group 61; `udp1` tiles 762-767, group 110) and the group is listed under Groups in
each palette as `Iron Sight Arms 2x3`. No existing tile or group number changes. The six tile models
(`ek_isa_shop_t00` to `_t21`, compiled), their walkmeshes, area-map pictures (`ek_isa_shop_m00` to `_m21`) and the
materials and maps of the two models the group shows live in `srn_t_common`: the shop (`ek_isa_shop`) and the range
wing placed in it (`ek_isa_shopp1`), each with its colour, `_n`, `_s` and `_r` maps, a glow map `_i`, a halo `_h` and
a lights-out material `_o`.

Origin: the concept sheet `59_iron_sight_arms_gun_shop.png` was supplied by the SRN project operator. The building is
two models generated by the operator's Meshy account through the pinned `meshy-cli@0.4.0` from references redrawn
locally with Qwen-Image 2.1 and enlarged to 2048 pixels with RealESRGAN x2plus before they were sent (operator,
2026-11-14: Meshy is given at least 2K). The operator had it made in pieces (2026-11-14): the shop was cut from the
sheet's three-quarter view and the range wing from its side view, each redrawn as a standalone block. The shop was
generated twice: the first redraw closed its cut side with a plain grey wall, which came back blank, and the second
keeps that side as the sheet's weathered steel with its two red stripes. The two models were remeshed by Meshy to
85,257 (shop) and 84,466 (wing) triangles, 169,723 together, under the 200,000-triangle budget for larger buildings.
Attribution: [Meshy](https://www.meshy.ai/); paid plan, as the Stuffer Shack tile group's entry above records. The
shop's name is the sheet's own invention.

Modifications, all by `tools/envkit` (SRN project operator with Claude): each model was turned to the game's axes and
scaled, and its textures were recompressed (colour 4096 DXT1, the other maps 2048). The building is sized by its door:
the shop's double door has a leaf of about 2.1 metres, and the wing is scaled so that the two roofs meet at one
height. The wing stands behind the shop, turned a quarter, its RANGE wall flush with the shop's west wall; it is
narrower than the shop, so the building is an L and the two tiles east of the wing are plain ground. The wing came
back paler and greyer than the shop and is toned lightly towards it (red 0.95, green 0.90, blue 0.86; operator,
2026-11-14). Four surfaces the generator invented are covered with a stretch of the same model's own wall, height for
height (operator, 2026-11-14: "can you copy the wall texture over it?"): the plain grey block on the wing's south end
(its face and both sides), the lettering Meshy mirrored on to the wing's east wall, and the smeared mirrored lettering
on the shop's back wall where the wing does not cover it. The block on the wing's end still stands 0.6 metres out of
the wall, as generated. Glow maps were made from the models' own colour for the shop's sign, its pistol sign, its
windows and door, the strip lights over its windows, the light on its security camera, the wing's windows on both long
walls, the lamp over its door and the two amber lamps on its roof mast, each with a halo sheet of its own just in
front of it. Nothing else was retouched. The meshes were shared out over six tiles (none to 44,482 faces each) with a
ground square, a map picture and two main lights each; nothing carries `tilefade`, the building being one storey with
its rooftop units at 6.1 metres; and a walkmesh was generated from their shape (204 to 698 faces a tile, where the
stock tiles of these two tilesets have at most 500). The shop's tile has a door record of type 58, the invisible
transition door, at the double door. The Meshy sources, the full-detail spares, the references and the client captures
stay in ignored `output/envkit/`.

Checked in the game client on 2026-11-14, in a Modern Exterior area laid from the pack's files: by day from all four
sides, two corners, the front and from above, and at the door; by night, where the sign, the pistol sign, the windows
and the lamp over the wing's door were lit, and `SetTextureOverride`, as `docs/envkit/lights.md` gives it, put them
out and brought them back; and with the player free, where nothing was hidden. The first day check showed the wing's
end block torn and streaked and the shop's back wall smeared; both were covered as above and seen again by day and by
night. The operator then saw the lit strips sitting beside their signs and windows (2026-11-14): the wing's windows
were lit 0.35 metres too high, wall and all, the sign 0.25 metres short of one end, and the windows' halo stood out at
the sign's depth. The lit parts were measured again and bounded in depth to the sign's board, the glass and the lamps,
each given halo sheets of its own, and seen again by night, lit, out and lit again. The operator next found the wing's
far wall, which carries the same window strip, dark at night (2026-11-14): it was lit, with the roof mast's lamps and
the camera's light, which a survey of the texture found unlit, and seen by night from that side. The walk check
(`envkit check group --mode walk`), in both tilesets, sent five walkers from the far corner of the area to the door
and to the four sides of the building: all arrived. Painted in the Toolset on 2026-11-14 from the built packs, in both
tilesets: straight, a quarter turn (Modern Exterior) and a half turn (Suburbs). Each saved area holds the six group
tiles and one door of appearance 58 that the Toolset made at the hook, and in the client (`envkit check doors`) each
of the four doors took the player through its area transition.

## Iron Sight Arms props (`srn_placeable`, `srn_2da`; 2026-11-14)

Eleven envkit props from the same concept sheet as the Iron Sight Arms tile group join `srn_placeable`, each with a
row appended to `srn_2da/placeables.2da` (22800-22810, labelled `[envkit]Iron Sight Arms, ...`): pistol counter
`ek_isa_counter`, rifle wall `ek_isa_gunwall`, ammo shelf `ek_isa_shelf`, gunsmith bench `ek_isa_bench`, rifle cabinet
`ek_isa_cabinet`, ammo vending machine `ek_isa_vending`, hearing and eye protection rack `ek_isa_ppe`, cleaning cart
`ek_isa_cart`, paper target `ek_isa_target`, steel target `ek_isa_gong` and shooting booths `ek_isa_booths`. No
existing row changes. Each prop is a compiled model, a collision file, a material file and its maps (colour 1024 or
2048, the other maps at half that), and a blueprint named as its model, offered through the pack's
`placeablepalstd.itp`.

Origin: each prop was cropped from the operator's concept sheet and redrawn locally with Qwen-Image 2.1 as a plain
reference, enlarged to 2048 pixels with RealESRGAN x2plus, then generated by the operator's Meshy account through the
pinned `meshy-cli@0.4.0` at 1,187 to 12,032 triangles (attribution: [Meshy](https://www.meshy.ai/); paid plan, as the
Stuffer Shack tile group's entry above records). No third-party mesh or texture was used. The rifle wall was generated
twice: from a square-on reference it came back an empty frame, and it was made again from a three-quarter reference on
a thick slab.

Modifications, all by `tools/envkit` (SRN project operator with Claude): each model was turned to the game's axes and
scaled to a stated height, and its textures were recompressed. Six props have a glow map for their lit parts and a
lights-out material (`<name>_o`) as `docs/envkit/lights.md` describes: the counter's two strip lights, the bench's
lamp, the cabinet's two strip lights, the vending machine's sign, screen and products, the rack's sign and lamps, and
the booths' lane screens and overhead lamps. Two of them also light what stands round them, by a light in their rows
of `placeables.2da` (lightcolor row 2, white): the bench from its lamp and the booths from their middle overhead lamp
(operator, 2026-11-14: "recheck the iron sights props and make sure they are good as far as lights too", lights being
"only for things that should be bright"); the counter's and cabinet's strip lights, the vending machine and the rack's
sign only glow. The booths' light stood under the middle lamp and lit the middle booth far more than the outer two; it
now stands in that lamp's housing, a little forward, and the three are lit alike (2026-11-14). The game draws a flare
where a light stands: set over the booths, for evenness, it hung a star in the air, and was moved back to the lamp.
The rifle cabinet's left door, which the generator drew dark and without its strip light, takes the picture of its
right door (operator, 2026-11-14: "only half this gun cabinet is lit"). Nothing else was retouched. Left as generated:
the rifle cabinet is a plain box of 1,187 triangles with its rifles drawn behind the mesh doors, the rifle wall is
0.37 metres deep with a plain grey back, and the vending machine and the booths carry an emblem the generator invented
on their backs.

Checked in the game client on 2026-11-14: by day from front, back and side with a figure for scale, from the converted
files; by night the same way for the six lit props; and by night from the pack's files, where the lights of the six
were put out by script and brought back. The booths' lane-screen box ran front to back and lit rust specks on their
backs and dividers; it was bounded to the screens (2026-11-14), and the booths and the cabinet were seen again by
night. The bench and the booths were seen once more by night with their cast light, the ground and the figures round
them lit (2026-11-14). Four of them (vending machine, shooting booths, ammo shelf and pistol counter, from both
palette categories) were placed from the Toolset's palette on 2026-11-14 and saved with their own rows and names, the
shelf static and the three lit props not. The booths were seen again by night on 2026-11-14 with their light where it
now stands, and the six props' lights put out and brought back once more from the pack's files.
## Chop Shop Clinic tile group (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`; 2026-11-14)

A street cyberware clinic: a single-storey concrete and steel block under a neon CHOP SHOP sign, with a display
window, a recessed double door, a roller shutter, a service door on its west side and air units on its roof, as one 2
by 2 tile group, `Chop_Shop_Clinic`, offered in D20 Modern Exterior (`dgt04`, on Concrete) and D20 Suburbs (`udp1`, on
Asphalt). Its four tile records are appended to each set file (`dgt04` tiles 526-529, group 62; `udp1` tiles 768-771,
group 111) and the group is listed under Groups in each palette as `Chop Shop Clinic 2x2`. No existing tile or group
number changes. The four tile models (`ek_csc_shop_t00` to `_t11`, compiled), their walkmeshes, area-map pictures
(`ek_csc_shop_m00` to `_m11`) and the building's material and maps live in `srn_t_common`: its colour, `_n`, `_s` and
`_r` maps, a glow map `_i`, a halo `_h` and a lights-out material `_o`.

Origin: the concept sheet `58_chop_shop_cyberware_clinic.png` was supplied by the SRN project operator. The building
is one model generated by the operator's Meshy account through the pinned `meshy-cli@0.4.0` from the sheet's
three-quarter view, redrawn locally with Qwen-Image 2.1 as a standalone block and enlarged to 2048 pixels with
RealESRGAN x2plus before it was sent, and remeshed by Meshy to 84,867 triangles. Attribution:
[Meshy](https://www.meshy.ai/); paid plan, as the Stuffer Shack tile group's entry above records. The shop's name is
the sheet's own invention.

Modifications, all by `tools/envkit` (SRN project operator with Claude): the model was turned to the game's axes and
scaled to 6.0 metres to the top of its roof units, which gives its double door a leaf of about 2.1 metres, and its
textures were recompressed (colour 4096 DXT1, the other maps 2048). A panel of smeared lettering the generator
invented on the east wall is covered with a stretch of the same wall, height for height, and a wedge left open at the
foot of the back wall is closed with two faces between its own corners, drawn in the colour of the wall beside it:
drawn with the picture between those corners they showed a streak of other walls, and were built again on 2026-11-14.
Glow maps were made from the model's own colour for the sign, the strip light over the door, the lit panels over the
shop window, the window, the doorway, the light on the security camera and the lamp over the side door, each with a
halo sheet of its own just in front of it. Nothing else was retouched: the side and back walls are plain concrete as
generated. The mesh was shared out over four tiles (2,018 to 43,114 faces each) with a ground square, a map picture
and two main lights each; nothing carries `tilefade`, the building being one storey; and a walkmesh was generated from
its shape (380 to 584 faces a tile, where the stock tiles of these two tilesets have at most 500). The front tile has
a door record of type 58, the invisible transition door, at the double door. The Meshy source, the references and the
client captures stay in ignored `output/envkit/`.

Checked in the game client on 2026-11-14, in areas laid from the pack's files: in Modern Exterior by day from all four
sides, the corners, the front, from above and at the door; by night, where the sign, the strip lights, the window, the
camera light and the side door's lamp were lit, put out by script and brought back; with the player free, near and
far; and with walkers sent to the door and to each side, none of whom stopped short; and in Suburbs by day from the
same views. The group was painted from the Toolset's palette on 2026-11-14, straight in a Modern Exterior area and
turned a quarter in a Suburbs area, and four of the sheet's props (the cross sign, the surgical light and the
cyberware case, lit, and the instrument cart, static) were placed from both palette categories; the saved module holds
the four tiles of each, a door of appearance 58 made at each hook, and the props with their own rows and names. In the
client the door of each took the player to the other. After the back wall's patch was built again the group was seen
once more from the pack's files, by day from the same views and by night, its lights put out and brought back. A
second Toolset folder, the same day, has the other two turns: the group painted turned a half in a Modern Exterior
area and straight in a Suburbs area, with the cyberware case and the cross sign (lit) and the instrument cart (static)
placed from both palette categories; the saved module holds the four tiles of each at that turn and a door of
appearance 58 made at each hook, and in the client the door of each took the player to the other.

## Chop Shop Clinic props (`srn_placeable`, `srn_2da`; 2026-11-14)

Nine envkit props from the same concept sheet as the Chop Shop Clinic tile group join `srn_placeable`, each with a row
appended to `srn_2da/placeables.2da` (22811-22819, labelled `[envkit]Chop Shop Clinic, ...`): neon cross sign
`ek_csc_cross`, hanging banner `ek_csc_banner`, cyberware case `ek_csc_case`, gurney `ek_csc_gurney`, surgical light
`ek_csc_lamp`, instrument cart `ek_csc_cart`, biohazard bin `ek_csc_bin`, medicine vending machine `ek_csc_vending`
and dumpster `ek_csc_dumpstr`. No existing row changes. Each prop is a compiled model, a collision file, a material
file and its maps (colour 1024 or 2048, the other maps at half that), and a blueprint named as its model, offered
through the pack's `placeablepalstd.itp`. The sheet's stack of cases and its bench are the Pulse Tech set's props and
were not made again.

Origin: each prop was cropped from the operator's concept sheet and redrawn locally with Qwen-Image 2.1 as a plain
reference, enlarged to 2048 pixels with RealESRGAN x2plus, then generated by the operator's Meshy account through the
pinned `meshy-cli@0.4.0` at 2,756 to 10,320 triangles (attribution: [Meshy](https://www.meshy.ai/); paid plan, as the
Stuffer Shack tile group's entry above records). No third-party mesh or texture was used.

Modifications, all by `tools/envkit` (SRN project operator with Claude): each model was turned to the game's axes and
scaled to a stated height, and its textures were recompressed. The cross sign hangs 2.4 metres up and the banner 1.9;
the bin is turned a quarter so that its symbol faces front and back. Four props have a glow map for their lit parts
and a lights-out material (`<name>_o`) as `docs/envkit/lights.md` describes: the cross sign's neon, the case's strip
lights, cybereye and knee light, the lamp's lenses, and the vending machine's cross, screen and products. The surgical
light also lights what stands round it, by a light in its row of `placeables.2da` (lightcolor row 3, bright white;
operator, 2026-11-14: "the lamp needs a light"); the other three only glow. A review of each prop from its corners,
above and below (operator, 2026-11-14: "review them thoroughly for issues") found four faults, which were mended: the
right half of the banner's caduceus and the stripes under it came back smeared on both faces of the cloth, and take
the mirror image of the clean left half and a stretch of the clean stripes; the bin showed through gaps under its rear
rim and the dumpster through the slot between its lids, and every face of each now has a back, so that they show their
own insides; and a length of the lamp's pole was wound inward and seen through from one side, and has backs too. A
second pass the same day (operator: "Can the remaining issues be fixed easily?", "Yes", "Fix the case glass too")
mended four more. The label the generator invented on both sides and the back of the vending machine is covered, each
half of it with the mirror image of the panel beside it at the same heights; a faint patch is left where the panel's
streaks stop at the label's top and bottom. The banner's copied stripes, which met the cloth's own a step out, are
taken 1.5 centimetres higher. The case's cybereye and knee light glow 1.8 times as strongly and have halo sheets
(`ek_csc_case_h`). And the case, which came back with the two bars of its slanted glass front and nothing between
them, has glass: four panes, two between the bars and one at each end, nodes of the model's own, each a pale blue-grey
sheet (`ek_csc_case_g`) added faintly to what is seen through it, as a halo is; laid over it instead, the glass hid
the halos of the lights inside the case by night. Left as generated: the lower arm of the banner's bracket is notched.

Checked in the game client on 2026-11-14: by day from front, back and side with a figure for scale, from the converted
files, the banner, bin, dumpster and lamp again after they were mended; by night the same way for the four lit props,
the ground and the figures round the lamp lit by it; and by night from the pack's files, where the lights of the four,
the lamp's cast light among them, were put out by script and brought back. After the second pass the vending machine,
the banner and the case were seen again by day from the converted files, and the case by night, its strip lights,
cybereye and knee light seen through the glass; and the four lit props' lights were put out and brought back once more
from the pack's files.

## Pulse Tech tile group (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`; 2026-11-15)

A street Matrix gear shop: a two-storey concrete and steel block under a neon PULSE TECH sign, with a shop window and
a recessed door on its front, strip-lit windows on its upper floor and both sides, and air units and aerials on its
roof, as one 2 by 2 tile group, `Pulse_Tech`, offered in D20 Modern Exterior (`dgt04`, on Concrete) and D20 Suburbs
(`udp1`, on Asphalt). Its four tile records are appended to each set file (`dgt04` tiles 530-533, group 63; `udp1`
tiles 772-775, group 112) and the group is listed under Groups in each palette as `Pulse Tech 2x2`. No existing tile
or group number changes. The four tile models (`ek_pt_shop_t00` to `_t11`, compiled), their walkmeshes, area-map
pictures (`ek_pt_shop_m00` to `_m11`) and the building's material and maps live in `srn_t_common`: its colour, `_n`,
`_s` and `_r` maps, a glow map `_i`, a halo `_h` and a lights-out material `_o`.

Origin: the concept sheet `57_pulse_tech_matrix_gear_shop.png` was supplied by the SRN project operator. The building
is one model generated by the operator's Meshy account through the pinned `meshy-cli@0.4.0` from the sheet's
three-quarter view, redrawn locally with Qwen-Image 2.1 as a standalone block and enlarged to 2048 pixels with
RealESRGAN x2plus before it was sent, and remeshed by Meshy twice; the second reduction, asked for at 120,000
triangles, is the one used. Attribution: [Meshy](https://www.meshy.ai/); paid plan, as the Stuffer Shack tile group's
entry above records. The shop's name is the sheet's own invention.

Modifications, all by `tools/envkit` (SRN project operator with Claude): the model was turned to the game's axes and
scaled to 8.25 metres to the top of its roof units, which gives its door a leaf of about 2.1 metres, and its textures
were recompressed (colour 4096 DXT1, the other maps 2048). The operator found the shop window drawn as a pale, blocky
smear (2026-11-15): the generator had laid two large faces across the pane, in front of the window's own detail, and
they were taken out; a second reduction had not removed them. A close look at every opening afterwards found the same
across the west upper window, taken out likewise, and a hole in the red band on the east wall, closed with faces
between its own rim and drawn with the band's picture beside it. Glow maps were made from the model's own colour for
the sign, the strip lights over the shop window and the door, the shop window, the doorway, the strip lights and
windows of the upper floor, and the strip lights and windows of the east and west walls, each with a halo sheet of its
own just in front of it. Nothing else was retouched: the building stands on the slab with bollards it was generated
with, and the bins and rubbish against its walls are part of the model (operator, 2026-11-15: both can stay). The mesh
(104,238 triangles) was shared out over four tiles (6,100 to 59,106 faces each) with a ground square, a map picture
and two main lights each; nothing carries `tilefade`; and a walkmesh was generated from its shape (498 to 650 faces a
tile, where the stock tiles of these two tilesets have at most 500). The front tile has a door record of type 58, the
invisible transition door, at the door. The Meshy source, the first reduction, the references and the client captures
stay in ignored `output/envkit/`.

Checked in the game client on 2026-11-15, in areas laid from the converted files: in Modern Exterior by day from all
four sides, the corners, the front, from above and at the door; by night, where the sign, the strip lights and the
windows were lit, put out by script and brought back; and with walkers sent to the door and to each side of the
building in both tilesets, none of whom stopped short. Its halo sheets were made again the same day with the
lamp-lens rule the props' entry below gives, and the group seen again by night, lit, out and lit again. Painted in the Toolset on 2026-11-15 from the built packs, in
two folders: straight in a Modern Exterior area and turned a quarter in a Suburbs area, then turned a half in Modern
Exterior and straight in Suburbs. Each saved area holds the four group tiles at that turn and one door of appearance
58 that the Toolset made at the hook, and in the client (`envkit check doors`) each of the four doors took the player
through its area transition.

## Pulse Tech props (`srn_placeable`, `srn_2da`; 2026-11-15)

Thirteen envkit props from the same concept sheet as the Pulse Tech tile group join `srn_placeable`, each with a row
appended to `srn_2da/placeables.2da` (22820-22832, labelled `[envkit]Pulse Tech, ...`): neon chip sign `ek_pt_sign`,
hanging banner `ek_pt_banner`, display counter `ek_pt_counter`, repair bench `ek_pt_workbnch`, parts cart
`ek_pt_cart`, server rack `ek_pt_rack`, case stack `ek_pt_cases`, bench `ek_pt_seats`, commlink vending machine
`ek_pt_vending`, cable reel `ek_pt_reel`, power pack `ek_pt_power`, trash can `ek_pt_bin` and drone service pad
`ek_pt_drone`. No existing row changes. Each prop is a compiled model, a collision file, a material file and its maps
(colour 1024 or 2048, the other maps at half that), and a blueprint named as its model, offered through the pack's
`placeablepalstd.itp`.

Origin: each prop was cropped from the operator's concept sheet and redrawn locally with Qwen-Image 2.1 as a plain
reference, enlarged to 2048 pixels with RealESRGAN x2plus, then generated by the operator's Meshy account through the
pinned `meshy-cli@0.4.0` at 3,064 to 10,256 triangles (attribution: [Meshy](https://www.meshy.ai/); paid plan, as the
Stuffer Shack tile group's entry above records). No third-party mesh or texture was used.

Modifications, all by `tools/envkit` (SRN project operator with Claude): each model was turned to the game's axes and
scaled to a stated height, and its textures were recompressed. The chip sign hangs 2.4 metres up and the banner 1.9;
every face of the banner has a back, so that the cloth is seen from both sides. Seven props have a glow map for their
lit parts and a lights-out material (`<name>_o`) as `docs/envkit/lights.md` describes: the sign's neon, the counter's
strip lights and commlink screens, the repair bench's lamp, oscilloscope and meter, the server rack's indicator
lights, the vending machine's emblem, screen and product window, the power pack's two displays and the drone pad's
camera eye. The repair bench also lights what stands round it, by a light in its row of `placeables.2da` at its lamp
(lightcolor row 1, dim white; operator, 2026-11-15: "Dimmer for bench lamp", after it was first given bright white);
the other six only glow. Small lit parts keep a halo sheet of their own however small they are drawn (`glow.MAIN`,
2026-11-15), measured against what the part shows on the side it lights most: the repair bench's lamp lens, which
shines mostly downward, and one of the counter's lit parts had no halo sheet until then, and were converted again
and seen by night. Nothing else was retouched.

Checked in the game client on 2026-11-15: by day from front, back and side with a figure for scale, from the converted
files; by night the same way for the seven lit props; and the repair bench once more by night with its dimmer light,
which lights the bench and the ground beside it. Ten of them were placed from the Toolset's palette on 2026-11-15,
from both palette categories, and saved with their own rows and names: the chip sign, display counter, repair bench,
vending machine, server rack and drone pad, lit and not static, and the trash can, case stack, parts cart and hanging
banner, static.

## Ghost Riders tile group (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`; 2026-11-15)

A gang's vehicle garage, drawn generic: a patched sheet-metal block with an open repair bay, a roller door and a
steel door on its front, a blank sign board under a red neon motorcycle, and pipes, tanks, a dish and aerials on its
roof, as one 3 by 2 tile group, `Motorpool`, offered in D20 Modern Exterior (`dgt04`, on Concrete) and D20 Suburbs
(`udp1`, on Asphalt). Its six tile records are appended to each set file (`dgt04` tiles 534-539, group 64; `udp1`
tiles 776-781, group 113) and the group is listed under Groups in each palette as `Motorpool Garage 3x2`. No existing
tile or group number changes. The six tile models (`ek_gr_garag_t00` to `_t12`, compiled), their walkmeshes, area-map
pictures (`ek_gr_garag_m00` to `_m12`) and the building's material and maps live in `srn_t_common`: its colour,
`_n`, `_s` and `_r` maps, a glow map `_i`, a halo `_h` and a lights-out material `_o`.

Renamed on 2026-12-02: the group was `ek_gr_garage`, and its tile models' names (`ek_gr_garage_t00` and on) were a
full 16 characters. The Toolset (v89.8193.37), saving an edited area, turned every tile of such a model into another
tile (found in a SRN_SPRAWLER export, and not seen with the same models under 15-character names). The group, its
models, walkmeshes, area-map pictures, materials and maps are now named `ek_gr_garag`; the names inside the compiled
models, walkmeshes and materials, the set files and the palettes were rewritten to match, and nothing else of them
changed. No tile or group number changed. A project that scripts the garage's lights takes its material names from
the catalog's `lights` again: `ek_gr_garag`, `ek_gr_garag_o`, `ek_gr_garag_i` and `ek_gr_garag_h`, where they were
`ek_gr_garage` and on (`docs/envkit/lights.md`). Checked in the Toolset the same day from the rebuilt packs, in the city set
(`srx01`): the group was painted from the palette and saved whole with its door; the saved module was opened again,
a placeable was added to the area and it was saved again, and its six tiles were still 534 to 539.

Origin: the concept sheet `44_ghost_riders_motorpool.png` was supplied by the SRN project operator, who had the
building made without the gang's name, murals and logos (2026-11-15); the neon motorcycle stays. The building is one
model generated by the operator's Meshy account through the pinned `meshy-cli@0.4.0` from three views of the sheet
(three-quarter, front and rear), each redrawn locally with Qwen-Image 2.1 as a standalone block without lettering and
enlarged to 2048 pixels with RealESRGAN x2plus before it was sent, and remeshed by Meshy to 120,000 triangles asked
for. Attribution: [Meshy](https://www.meshy.ai/); paid plan, as the Stuffer Shack tile group's entry above records.

Modifications, all by `tools/envkit` (SRN project operator with Claude): the model was turned to the game's axes and
scaled to 11.5 metres to the top of its aerials, which gives its steel door a leaf of about 2.1 metres, and its
textures were recompressed (colour 4096 DXT1, the other maps 2048). Its roller door came back a flat dark blue with
its slats lost; the new blank-panel check found it (`convert.blank_panels`) and it was smoothed, brought to a steel
grey and drawn again with a joint every 0.12 metres. Glow maps were made from the model's own colour for the neon
motorcycle and the strip lights over the repair bay and the roller door, each with a halo sheet of its own. Nothing
else was retouched: the building stands on the slab it was generated with, and the fence section, barrier, tyres,
drum, bollards and wheel stops round it, the sheet of metal leaning inside the bay and what stands in the bay are
part of the model. Its upper window is dark and left unlit. The mesh (104,543 triangles) was shared out over six
tiles (6,823 to 35,006 faces each) with a ground square, a map picture and two main lights each; nothing carries
`tilefade`; and a walkmesh was generated from its shape (556 to 1,110 faces a tile, where the stock tiles of these
two tilesets have at most 500). The tile under the steel door has a door record of type 58, the invisible transition
door, at the door. The repair bay's floor is not walked on: the tyres, cans and wheel stops in its mouth leave no
way in a metre wide. The Meshy sources, the references and the client captures stay in ignored `output/envkit/`.

Checked in the game client on 2026-11-15, in areas laid from the pack's tiles: in Modern Exterior by day from all
four sides, the corners, the front, from above and at the door; by night, where the neon motorcycle and the strip
lights were lit, put out by script and brought back; and with walkers sent to the door and to each side of the
building in both tilesets, none of whom stopped short.

Checked in the Toolset the same day, in two user folders of their own: both palettes list `Motorpool Garage 3x2`
under Groups, and painting it laid the six tiles and made one door of type 58 at the hook, straight in both
tilesets in the first folder and turned a quarter in Modern Exterior and a half in Suburbs in the second. In
Modern Exterior the Toolset changed no other tile; in Suburbs it repainted the fourteen tiles round the group as
asphalt edges and corners. In the game client each of the four doors, clicked, took the player to the next
(`envkit check doors`, both folders).

## Ghost Riders props (`srn_placeable`, `srn_2da`; 2026-11-15)

Fifteen envkit props from the same concept sheet as the Ghost Riders tile group join `srn_placeable`, each with a row
appended to `srn_2da/placeables.2da` (22833-22847, labelled `[envkit]Ghost Riders, ...`): repair bench `ek_gr_bench`,
parking pad `ek_gr_pad`, parts rack `ek_gr_rack`, planning table `ek_gr_table`, burn barrel `ek_gr_fire`, ember
barrel `ek_gr_embers`, motorpool sign `ek_gr_sign`, gear banner `ek_gr_banner`, tagged barrier `ek_gr_barrier`, skull
garage door `ek_gr_door`, mural wall `ek_gr_mural`, stash cases `ek_gr_cases`, fuel drums `ek_gr_drums`, fence
section `ek_gr_fence` and service locker `ek_gr_locker`. No existing row changes. Each prop is a compiled model, a
collision file, a material file and its maps (colour 1024 or 2048, the other maps at half that), and a blueprint
named as its model, offered through the pack's `placeablepalstd.itp`. The gang's name and skull are on the sign,
banner, barrier, garage door, mural wall, cases, fence and locker, which the operator had made as props of their own
so that the building stays generic (2026-11-15); the two barrels are unmarked.

Origin: each prop was cropped from the operator's concept sheet and redrawn locally with Qwen-Image 2.1 as a plain
reference, enlarged to 2048 pixels with RealESRGAN x2plus, then generated by the operator's Meshy account through the
pinned `meshy-cli@0.4.0` at 1,873 to 10,508 triangles (attribution: [Meshy](https://www.meshy.ai/); paid plan, as the
Stuffer Shack tile group's entry above records). The flames of the burn barrel are the game's own flame picture
(`fxpa_flame00`, which the base game supplies; nothing of it is in the pack). No third-party mesh or texture was
used. A burn barrel generated with flames of its own was not used (operator, 2026-11-15: "just drop the flame barrel
and copy the ember barrel and add the flames to that copy"); the sheet's floodlight mast and generator are other
sheets' props and were not made.

Modifications, all by `tools/envkit` (SRN project operator with Claude): each model was turned to the game's axes and
scaled to a stated height, and its textures were recompressed. The motorpool sign hangs 2.6 metres up and the banner
1.6; every face of the banner has a back, so that the cloth is seen from both sides. The parking pad came back a
wedge, half a metre thick at its back; its top was laid flat at 3 centimetres with its wheel stops standing on it
(`convert.levelled`), and it has no block to walk into. The two barrels are one model, a drum of charred wood: a
block was built under the wood in the colour of the model's one glowing ember and lit, a bed of embers seen between
the pieces, and the burn barrel also has a fire the game draws (an emitter node with the stock medium flame's
settings, narrowed to the drum, `convert.fire_lines`) and a light in its row of `placeables.2da` (lightcolor row 31,
orange). The fence section's right panel was redrawn as chain-link that is seen through; its left panel, a banner
the generator smeared on the front face and drew whole on the back, is left as generated. The back of the mural
wall, where the generator smeared a second mural, was smoothed to plain grey. Five props have a glow map and a
lights-out material (`<name>_o`) as `docs/envkit/lights.md` describes: the repair bench's two strip lights, the
embers of both barrels and the mural wall's two lamp lenses. The repair bench (lightcolor row 1, dim white), the
burn barrel and the mural wall (row 2, white, at its right lamp) light what stands round them; the ember barrel only
glows. Nothing else was retouched: the faint mirrored skull on the back of the garage door is the generator's.

Checked in the game client on 2026-11-15, from the converted files: by day from front, back and side with a figure
for scale, all fifteen; by night the same way for the repair bench, both barrels and the mural wall, where the
strip lights and lamps glow, the fire burns and lights the ground orange, and the lit props were put out by script
and brought back from the pack (`envkit check lights`). The machine was busy with other work and several captures
came late; each view was taken from a run that captured it in time. In the Toolset the same day the placeable
palette listed all fifteen, ten under Modern Exterior and five under Modern Interior, and ten were placed from
it and read back from the saved areas with their rows and blueprints: the burn barrel, ember barrel, mural wall and
repair bench not static, so that a script can put their lights out, and the fence section, stash cases, parking
pad, motorpool sign, parts rack and tagged barrier static.

On 2026-11-16 both barrels were built again (operator: "the embers in the barrel don't look like embers"). The block of
one glowing colour under the wood, its glow map and its lights-out material are gone. In their place each barrel has a
bed of embers of its own: a low mound under the charred wood (`convert.ember_beds`) with a picture `<name>_e` drawn
by `tools/envkit` itself (`convert.ember_picture`: dark lumps of charcoal under grey ash, the fire in the gaps between
them), shown as bright by night as by day. No third-party picture was used. The burn barrel's model also has the four
animations of the stock flame, by which a script puts its fire out and lights it again (`docs/envkit/lights.md`); its
embers glow on when the fire is out. So neither barrel has a glow map or a lights-out material any more, and neither
has `lights` in the catalog. The ember barrel's blueprint is static now, as scenery no script needs to reach; the
burn barrel's is not, for its fire. Rows, the burn barrel's blueprint and both collision files are unchanged. Checked
in the game client the same day by night, from the converted files: both beds seen from the side and from above, the fire and its light put
out by script with the embers left glowing, and lit again. The same was then seen by day, and by night from the pack's
own files beside the repair bench and the mural wall (`envkit check lights`): all three put out and on again.

## Aurora Warrens tile group (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`; 2026-11-16)

A run-down apartment block: three storeys of patched concrete with a caged stair tower at its west end, balconies,
air units, a water tank and shacks on its roof, as one 3 by 2 tile group, `Aurora_Warrens`, offered in D20 Modern
Exterior (`dgt04`, on Concrete) and D20 Suburbs (`udp1`, on Asphalt). Its six tile records are appended to each set
file (`dgt04` tiles 540-545, group 65; `udp1` tiles 782-787, group 114) and the group is listed under Groups in each
palette as `Aurora Warrens 3x2`. No existing tile or group number changes. The six tile models (`ek_aw_block_t00` to
`_t12`, compiled), their walkmeshes, area-map pictures (`ek_aw_block_m00` to `_m12`) and the building's material and
maps live in `srn_t_common`: its colour, `_n`, `_s` and `_r` maps, a glow map `_i`, a halo `_h` and a lights-out
material `_o`.

Origin: the concept sheet `24_aurora_warrens_apartment_complex.png` was supplied by the SRN project operator. The
building is one model generated by the operator's Meshy account through the pinned `meshy-cli@0.4.0` from three
pictures of it, a three-quarter view, the front and the rear, each redrawn locally with Qwen-Image 2.1 from the sheet
as a standalone block and enlarged to 2048 pixels with RealESRGAN x2plus before it was sent, and remeshed by Meshy
once, asked for at 120,000 triangles. Attribution: [Meshy](https://www.meshy.ai/); paid plan, as the Stuffer Shack
tile group's entry above records. The building carries no name or sign (operator, 2026-11-16: buildings stay generic;
the sheet's name is on a prop, the name wall).

Modifications, all by `tools/envkit` (SRN project operator with Claude): the model was turned to the game's axes and
scaled to 15.3 metres to the top of its roof, which gives its front door a leaf of about 2.1 metres, and its textures
were recompressed (colour 4096 DXT1, the other maps 2048). Glow maps were made from the model's own colour for
nineteen parts, each measured on the wall it lies in: the strip lights over the front and rear doors, the lamp by the
west door, and the lit windows of the first and second floors and of the roof shacks, front and rear, each with a
halo sheet of its own just in front of it. Nothing else was retouched. The mesh (105,520 triangles) was shared out
over six tiles (9,886 to 28,664 faces each) with a ground square, a map picture and two main lights each; nothing
carries `tilefade`; and a walkmesh was generated from its shape (1,112 to 1,672 faces a tile, where the stock tiles
of these two tilesets have at most 500). The path nodes of the three tiles the stair tower and the front door stand
in are stated in the set (`H` and `V`, turned) rather than left to be chosen. The front middle tile has a door record
of type 58, the invisible transition door, at the front door. The Meshy source, the references and the client
captures stay in ignored `output/envkit/`.

Checked in the game client on 2026-11-16, in areas laid from the converted files: in Modern Exterior by day from all
four sides, the corners, from above and at the door; by night, where the door lights and the windows were lit, put
out by script and brought back; and with walkers sent to the door and to each side of the building in both tilesets.
Those to the door, the north, the south and the east arrived. The one sent to the west side from the far north-east
corner stopped 7.5 metres short in both tilesets, under three different settings of the path nodes: its target is a
strip of the slab under the stair tower, on the line between two tiles. Walkers sent to that same spot from the west
and from the south-west corner arrived, and so did one sent from the north-east corner to the ground 1.4 metres west
of it, so the ground there is reached; only that one long walk gives up.

Painted in the Toolset on 2026-11-17 from the built packs, with the Night Bazaar gatehouse below, in two user
folders of 12-tile areas (`envkit toolset prepare --size 12`): straight in Modern Exterior and in Suburbs in the
first, turned a quarter in Modern Exterior and a half in Suburbs in the second. Both palettes list `Aurora Warrens
3x2` under Groups; each painting laid the six tiles with their turn and the Toolset made one door of appearance 58
at the hook (`envkit toolset saved`). In Suburbs it also repainted the tiles round the group as road. Six of the
props below were placed from the palette in the first folder and four in the second (entry shack, water tank, caged
stairwell and bodega kiosk of this sheet; from Structures in Modern Exterior and Furniture in Modern Interior) and
were saved with their own rows and names, the unlit ones static. In the client (`envkit check doors`, first folder)
the four doors of the two groups were found with their transitions and the player stood free at the Warrens' door.
The operator then clicked through: the Warrens' door in Modern Exterior took the player to the gatehouse's door, and
that door to the Warrens' door in Suburbs, as the log shows. The client was closed there, so the two Suburbs doors
are not logged, and the second folder's doors were not walked.

## Aurora Warrens props (`srn_placeable`, `srn_2da`; 2026-11-16)

Thirteen envkit props from the same concept sheet as the Aurora Warrens tile group join `srn_placeable`, each with a
row appended to `srn_2da/placeables.2da` (22848-22860, labelled `[envkit]Aurora Warrens, ...`): entry shack
`ek_aw_kiosk`, caged stairwell `ek_aw_stairs`, balcony segment `ek_aw_balcony`, utility generator `ek_aw_gen`, water
tank `ek_aw_tank`, rooftop shack `ek_aw_shack`, scrap barrier `ek_aw_barrier`, bodega kiosk `ek_aw_bodega`, laundry
line `ek_aw_laundry`, trash pile `ek_aw_trash`, graffiti wall `ek_aw_graffiti`, name wall `ek_aw_namewall` and crates
on pallets `ek_aw_crates`. No existing row changes. Each prop is a compiled model, a collision file, a material file
and its maps (colour 1024 or 2048, the other maps at half that), and a blueprint named as its model, offered through
the pack's `placeablepalstd.itp`.

Origin: each prop was cropped from the operator's concept sheet and redrawn locally with Qwen-Image 2.1 as a plain
reference, enlarged to 2048 pixels with RealESRGAN x2plus, then generated by the operator's Meshy account through the
pinned `meshy-cli@0.4.0` at 4,426 to 21,190 triangles (attribution: [Meshy](https://www.meshy.ai/); paid plan, as the
Stuffer Shack tile group's entry above records). No third-party mesh or texture was used. The complex's name is the
sheet's own invention and stands on the name wall alone.

Modifications, all by `tools/envkit` (SRN project operator with Claude): each model was turned to the game's axes and
scaled to a stated height, and its textures were recompressed. The entry shack, the stairwell, the water tank, the
bodega kiosk and the laundry line have a back to every face, so that they are seen from inside and through their
frames. Two props have a glow map for their lit parts and a lights-out material (`<name>_o`) as
`docs/envkit/lights.md` describes: the strip light over the entry shack's door, and the bodega kiosk's neon sign and
drinks fridge. The entry shack also lights what stands round it, by a light in its row of `placeables.2da` at its
strip light (lightcolor row 1, dim white); the bodega kiosk only glows. Nothing else was retouched. Three things are
left as generated: the back of the name wall shows the front's lettering mirrored and garbled (the wall is about two
centimetres thick, and smoothing its back by depth spoiled its front); the back of the balcony segment has a slanted
smear; and some of the stairwell's cage panels are drawn solid.

Checked in the game client on 2026-11-16: by day from front, back and side with a figure for scale, from the converted
files; and by night from the pack's files, where the lights of the entry shack and the bodega kiosk were put out by
script and brought back, the ground by the shack lit by its light.

## Night Bazaar tile group (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`; 2026-11-16)

A market gatehouse: two scrap-built towers of steel panel, stairs, catwalks and tarps either side of an open gateway,
on one slab, as one 3 by 2 tile group, `Night_Bazaar`, offered in D20 Modern Exterior (`dgt04`, on Concrete) and D20
Suburbs (`udp1`, on Asphalt). Its six tile records are appended to each set file (`dgt04` tiles 546-551, group 66;
`udp1` tiles 788-793, group 115) and the group is listed under Groups in each palette as `Night Bazaar Gatehouse
3x2`. No existing tile or group number changes. The six tile models (`ek_nb_gate_t00` to `_t12`, compiled), their
walkmeshes, area-map pictures (`ek_nb_gate_m00` to `_m12`) and the building's material and maps live in
`srn_t_common`: its colour, `_n`, `_s` and `_r` maps. Nothing on it is lit.

Origin: the concept sheet `35_front_range_night_bazaar.png` was supplied by the SRN project operator. The building is
one model generated by the operator's Meshy account through the pinned `meshy-cli@0.4.0` from three pictures of it, a
three-quarter view, the front and the rear, each redrawn locally with Qwen-Image 2.1 from the sheet as a standalone
block and enlarged to 2048 pixels with RealESRGAN x2plus before it was sent, and remeshed by Meshy once, asked for at
120,000 triangles. Attribution: [Meshy](https://www.meshy.ai/); paid plan, as the Stuffer Shack tile group's entry
above records. The building carries no name, sign or neon (operator, 2026-11-16: buildings stay generic); the
market's signs are props, below.

Modifications, all by `tools/envkit` (SRN project operator with Claude): the model was turned to the game's axes and
scaled to 13 metres to its highest point, which gives the door in its rear panel a leaf of about 2.1 metres, and its
textures were recompressed (colour 4096 DXT1, the other maps 2048). Nothing was retouched. The mesh (107,775
triangles) was shared out over six tiles (14,630 to 22,383 faces each) with a ground square, a map picture and two
main lights each; nothing carries `tilefade`; and a walkmesh was generated from its shape (986 to 1,912 faces a tile,
where the stock tiles of these two tilesets have at most 500); the slab, 0.4 metres high, is walked at its own
height. The rear middle tile has a door record of type 58, the invisible transition door, at the door. The Meshy
source, the references and the client captures stay in ignored `output/envkit/`.

Checked in the game client on 2026-11-16, in areas laid from the converted files: in Modern Exterior by day from all
four sides, the corners, from above and at the door; and with walkers in both tilesets. The one sent to the door
arrived. Those sent to the west and east sides from the far north corners stopped 7.7 and 10.8 metres short in both
tilesets: their targets are strips of the slab at the group's edge, on the line between two tiles. Walkers sent to
the same two spots from the next tile out and from the south corners arrived, and one sent from north of the group
to south of it arrived, so the ground is reached; only those two long walks give up
(`docs/envkit/sheet-runbook.md` has the row).

Painted in the Toolset on 2026-11-17 from the built packs, in the two user folders the Aurora Warrens entry above
describes: straight in Modern Exterior and in Suburbs, turned a quarter in Modern Exterior and a half in Suburbs.
Both palettes list `Night Bazaar Gatehouse 3x2` under Groups; each painting laid the six tiles with their turn and
the Toolset made one door of appearance 58 at the hook. The light string, bench, vendor stall, shutter booth and
tarped kiosk were placed from the palette and saved with their own rows and names. The gatehouse's door in
Modern Exterior was walked through in the client, as that entry says; its door in Suburbs was not.

## Night Bazaar props (`srn_placeable`, `srn_2da`; 2026-11-16)

Fourteen envkit props from the same concept sheet as the Night Bazaar tile group join `srn_placeable`, each with a
row appended to `srn_2da/placeables.2da` (22861-22874, labelled `[envkit]Night Bazaar, ...`): vendor stall
`ek_nb_stall`, tarped kiosk `ek_nb_kiosk`, cyberware neon sign `ek_nb_neon`, gateway sign `ek_nb_gatesign`, neon
panel `ek_nb_panel`, food cart `ek_nb_cart`, folding table `ek_nb_table`, case stack `ek_nb_cases`, portable
generator `ek_nb_gen`, shutter booth `ek_nb_booth`, bench `ek_nb_bench`, light string `ek_nb_lights`, pylon sign
`ek_nb_pylon` and fence segment `ek_nb_fence`. No existing row changes. Each prop is a compiled model, a collision
file, a material file and its maps (colour 1024 or 2048, the other maps at half that or less), and a blueprint named
as its model, offered through the pack's `placeablepalstd.itp`.

Origin: each prop was cropped from the operator's concept sheet and redrawn locally with Qwen-Image 2.1 as a plain
reference, enlarged to 2048 pixels with RealESRGAN x2plus, then generated by the operator's Meshy account through the
pinned `meshy-cli@0.4.0` at 3,721 to 19,472 triangles (attribution: [Meshy](https://www.meshy.ai/); paid plan, as the
Stuffer Shack tile group's entry above records). No third-party mesh or texture was used. The market's name and the
wording of its signs are the sheet's own invention.

Modifications, all by `tools/envkit` (SRN project operator with Claude): each model was turned to the game's axes and
scaled to a stated height, and its textures were recompressed. The cyberware sign hangs 2.2 metres up, the neon panel
2.0 and the gateway sign 6.0, over a gateway. The vendor stall, the tarped kiosk, the gateway sign, the food cart and
the shutter booth have a back to every face, so that they are seen from inside and through their frames. The fence
segment's two wire panels, generated as solid sheets, were drawn again as mesh (9 cm pitch) that is seen through. The
back of the pylon sign's board, where the generator had left the front's lettering mirrored and garbled, was smoothed
to its own red. Eight props have a glow map for their lit parts and a lights-out material (`<name>_o`) as
`docs/envkit/lights.md` describes: the vendor stall's hanging bulbs and two screens, the tarped kiosk's screen, the
neon of the cyberware sign, the gateway sign, the neon panel and the pylon sign's side panel, the strip light over
the shutter booth's shutter and the light string's bulbs. Three of them also light what stands round them, by a light
in their rows of `placeables.2da` (lightcolor row 1, dim white): the vendor stall at its bulbs, the shutter booth at
its strip light and the light string at its middle; the signs and the kiosk's screen only glow. Nothing else was
retouched.

Checked in the game client on 2026-11-16: by day from front, back and side with a figure for scale, from the converted
files; and by night from the pack's files, where the lights of the eight lit props were put out by script and brought
back, the ground under the stall, the booth and the light string lit by their lights.

## Shiawase Barrens Power Station tile group (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`; 2026-11-17)

A worn two-storey power station of cracked concrete on one fenced slab: an overhanging control room, a transformer
bank, a roller door lettered S-1 and one steel door stencilled UTILITY TUNNEL ACCESS - T7, as one 2 by 2 tile group,
`SB_Station`, offered in D20 Modern Exterior (`dgt04`, on Concrete) and D20 Suburbs (`udp1`, on Asphalt). Its four
tile records are appended to each set file (`dgt04` tiles 552-555, group 67; `udp1` tiles 794-797, group 116) and the
group is listed under Groups in each palette as `Shiawase Barrens Power Station 2x2`. No existing tile or group number
changes. The four tile models (`ek_sb_power_t00` to `_t11`, compiled), their walkmeshes, area-map pictures
(`ek_sb_power_m00` to `_m11`) and the building's material and maps live in `srn_t_common`: its colour, `_n`, `_s` and
`_r` maps, a glow map `_i`, a halo `_h`, a lights-out material `_o` and the fence's wire picture `_w`.

Origin: the concept sheet `60_shiawase_barrens_power_station.png` was drawn for the SRN project operator with the
Codex CLI's image generation from the project's earlier Shiawase substation sheet. The building is one model
generated by the operator's Meshy account through the pinned `meshy-cli@0.4.0` from two pictures of it, the front and
the rear, each redrawn locally with Qwen-Image 2.1 from the sheet as a standalone building without its perimeter
fence and enlarged to 2048 pixels with RealESRGAN x2plus before it was sent, and remeshed by Meshy once, asked for at
200,000 triangles (`sb-2view-a2`). Two earlier generations of it, one from the front alone and one with the fence
drawn in both views, are not used: the fence came back as open frames with its chain-link printed on the walls
behind. Attribution: [Meshy](https://www.meshy.ai/); paid plan, as the Stuffer Shack tile group's entry above
records. The Shiawase name and mark on its wall are the sheet's.

Modifications, all by `tools/envkit` (SRN project operator with Claude): the model was turned to the game's axes and
scaled to 9.55 metres, which gives its door a leaf of about 2.0 metres and its slab a width that two tiles hold, and
its textures were recompressed (colour 4096 DXT1, the relief map 4096 too, the other maps 2048). Glow maps were made from the model's own
colour for seven parts (the control room windows, the lamp over the tunnel door, the strip lamp and the red lamp at
the roller door, and three floodlights), each with a halo sheet. The perimeter fence is built, not generated: round
steel posts with domed caps, stouter at the corners and the ends of a run, round top and bottom rails, concrete gateway
posts under pointed caps, chain-link sheets hung between them, and a coil of barbed wire along the top of every run,
two strands wound opposite ways. The fence shows one picture of its own, drawn by `tools/envkit`: the wire mesh, a
column of galvanised steel, streaked and rusted at the foot, and a column of pitted concrete, each in the tone of the
model's own picture at a stated point (the first build's posts were square bars in one flat colour; operator,
2026-11-17: "the posts for the fences needs to be better than a square pole"). It has two gateways in its front, 5 metres before the roller door and 3 metres before the tunnel
door, without gate leaves. Seven faces of 0.1 square metres or more came back showing a sliver of the picture drawn out
across them, the largest a square metre of the slab at the wider gateway (operator, 2026-11-17: "what is this
smear?"): each was cut into pieces and drawn with the sound surface of its own plane beside it (`convert.relaid`); one
of 0.26 square metres low on the slab's front edge found none and is as generated. The five floodlight heads (three
on poles, two on the roof) came back with their lenses drawn dark and stayed dark at night (user, 2026-11-18: "the
tower lights on the tile group aren't lit", "those lamp heads need actual lights"): the faces of each head that look
downward were painted a warm white and lit, and each head has a light of its own in its tile (warm white, 10 metres),
lit without a builder colouring a main light, by day as well as by night. A script that puts the group's lights out
darkens the lenses and leaves these five lights on: nothing was found that puts a tile's own light out. The face of
0.26 square metres named above looks into the slab and is not seen. Nothing else was retouched. The
mesh (198,529 triangles with the fence) was shared out over
four tiles (17,689 to 84,311 faces each) with a ground square, a map picture and two main lights each; what stands
above 4.2 metres carries `tilefade`; and a walkmesh was generated from its shape (402 to 1,720 faces a tile, where
the stock tiles of these two tilesets have at most 500). The path nodes of three tiles are stated in the set: each
front tile is entered by its own gateway only (`N`), since a planned walk did not cross from tile to tile inside the
fence. The strip behind the building is fenced off and is not reached. The front east tile has a door record of type
58, the invisible transition door, at the tunnel door. The Meshy source, the references and the client captures stay
in ignored `output/envkit/`.

Checked in the game client on 2026-11-17, in areas laid from the converted files: in Modern Exterior by day from all
four sides, the corners and at the door (over two runs: the client stalled in each and some captures came late; the
view from above was late in both and is not kept); by night, where the lit parts were lit, put out by script and
brought back; and with walkers in both tilesets sent from the far corners to the door, the roller door, both halves
of the yard, a corner of it and each side of the building, and from the next tile onto the yard: all arrived. On
2026-11-18 the build as it ships, with the round fence posts, the redrawn faces and the lamp lights, was checked
again: by day and with the same walkers in both tilesets (all arrived, every view on time), and by night in Modern
Exterior, where the five lamp heads glow and light the yard and the roof round them. The round gap seen in the fence
nearest the camera in close views is the client's own: it stands at the same place on the screen in views of
different parts of the fence.

Painted in the Toolset on 2026-11-18 from the built packs, in two user folders: straight in Modern Exterior and a
quarter turn in Suburbs in the first, a half turn in Modern Exterior and straight in Suburbs in the second. Each
palette lists it under Groups; each painting laid the four tiles with their turn and the Toolset made one door of
appearance 58 at the hook. The bulkhead door, tunnel vent stack and switchgear cabinet were placed from the palette
in the first folder and saved with their rows. In the client, each folder's two doors were given transitions to each
other and clicked through: the player came out in front of the other area's door both ways, in both folders.

The power station's relief map shipped at 4096 under a size exception (user, 2026-11-17: "Yes, full 4K normals") until
2026-12-22, when it went down to 2048 so the NWSync download build takes it under its 15 MiB file limit (user,
2026-12-22: "Shrink them"). Its top mipmap level was dropped and every smaller level kept byte for byte: 5,592,560
bytes, the same ATI2 format; the colour map stays at 4096.

## Shiawase Barrens props (`srn_placeable`, `srn_2da`; 2026-11-18)

Fourteen envkit props from the same concept sheet as the Shiawase Barrens Power Station tile group join
`srn_placeable`, each with a row appended to `srn_2da/placeables.2da` (22875-22888, labelled `[envkit]Shiawase
Barrens, ...`): power transformer `ek_sb_trafo`, switchgear cabinet `ek_sb_switch`, tunnel hatch `ek_sb_hatch`, cable
drum `ek_sb_drum`, power tap pole `ek_sb_tap`, tunnel vent stack `ek_sb_vent`, cable trench cover `ek_sb_trench`,
station wall sign `ek_sb_sign`, battery bank `ek_sb_battery`, tool cart `ek_sb_cart`, bulkhead door `ek_sb_bulkhead`,
pipe run `ek_sb_pipes`, insulator stack `ek_sb_insul` and sandbag barrier `ek_sb_sandbag`. No existing row changes.
Each prop is a compiled model, a collision file, a material file and its maps (colour 1024 or 2048, the other maps at
half that or less), and a blueprint named as its model, offered through the pack's `placeablepalstd.itp`.

Origin: each prop was cropped from the operator's concept sheet and redrawn locally with Qwen-Image 2.1 as a plain
reference, enlarged to 2048 pixels with RealESRGAN x2plus, then generated by the operator's Meshy account through the
pinned `meshy-cli@0.4.0` at 2,900 to 10,162 triangles (attribution: [Meshy](https://www.meshy.ai/); paid plan, as the
Stuffer Shack tile group's entry above records; operator, 2026-11-18: "Raise the cap by 210 and do the props"). No
third-party mesh or texture was used. The station's name and the wording of its signs are the sheet's own invention.

Modifications, all by `tools/envkit` (SRN project operator with Claude): each model was turned to the game's axes and
scaled to a stated height, and its textures were recompressed. The wall sign hangs 1.6 metres up; it is one sheet,
and its back came with the front's lettering mirrored: the back half of the sheet was painted a plain steel grey and
its relief levelled, and the lettering stays as a faint stamped outline in the mesh. The switchgear cabinet came back with two wedges of its front
wound inside out, dark holes in the client, and has a back to every face. Three props have a glow map for their lit
parts and a lights-out material (`<name>_o`) as `docs/envkit/lights.md` describes: the switchgear cabinet's three
indicator panels, the battery bank's two green charge lights and its amber one, and the amber lamp over the bulkhead
door. The bulkhead door also lights what stands round it, by a light in its row of `placeables.2da` (lightcolor row
5) at its lamp; the indicators and charge lights only glow. Nothing else was retouched.

Checked in the game client on 2026-11-18: by day from front, back and side with a figure for scale, from the converted
files; and by night from the pack's files, where the lights of the three lit props were put out by script and brought
back, the ground before the bulkhead door lit by its lamp.

## Happenstance props (`srn_envprop`, `srn_2da`; 2026-11-24)

Twenty-nine envkit props from the Happenstance nightclub concept sheet's exterior join `srn_envprop` (the envkit
prop pack, as the section below records), each with a
row appended to `srn_2da/placeables.2da` (22889-22917, labelled `[envkit]Happenstance, ...`): neon sign `ek_hs_sign`,
martini neon sign `ek_hs_martini`, Casquilho Familia sign `ek_hs_familia`, entrance canopy `ek_hs_canopy`, entrance
doors `ek_hs_doors`, large and small storefront windows `ek_hs_shopwin` and `ek_hs_shopwin2`, large and small upper
windows `ek_hs_upwin` and `ek_hs_upwin2`, service door `ek_hs_svcdoor`, roll-up door `ek_hs_rolldoor`, wall light
`ek_hs_walllamp`, alley lamp `ek_hs_alleylmp`, chain bollards `ek_hs_chain`, queue stanchion `ek_hs_stanchn`, tagged
dumpster `ek_hs_dumpster`, trash bags `ek_hs_bags`, steel planter `ek_hs_planter`, utility cabinet `ek_hs_cabinet`,
electrical box `ek_hs_elecbox`, conduit bundle `ek_hs_conduit`, drainpipe `ek_hs_pipe`, twin drainpipes
`ek_hs_pipes`, wall AC unit `ek_hs_acunit`, large and small rooftop HVAC units `ek_hs_hvac` and `ek_hs_hvac2`,
turbine roof vent `ek_hs_turbine`, roof vent stack `ek_hs_ventcap` and antenna mast `ek_hs_antenna`. No existing row
changes. Each prop is a compiled model, a collision file, a material file and its maps (colour 1024 or 2048, the
other maps at half that or less), and a blueprint named as its model, offered through `srn_placeable`'s
`placeablepalstd.itp`. The sheet's building is not made: these are its props only (operator, 2026-11-24). Four more
exterior props (satellite dish, graffiti panel, curb section, sidewalk section) wait for Meshy funds, and the
sheet's interior props are not begun.

Origin: each prop was cropped from the operator's concept sheet and redrawn locally with Qwen-Image through the
shared ComfyUI as a plain reference, enlarged to 2048 pixels, then generated by the operator's Meshy account through
the pinned `meshy-cli` (attribution: [Meshy](https://www.meshy.ai/); paid plan, as the Stuffer Shack tile group's
entry above records; operator, 2026-11-24: "Raise and submit"). The martini sign's reference was drawn again and the
operator chose among the redraws. As installed the models have 1,178 to 9,210 triangles. No third-party mesh or
texture was used. The club's name and the wording of its signs are the sheet's own invention.

Modifications, all by `tools/envkit` (SRN project operator with Claude): each model was turned to the game's axes and
scaled to a stated height, and its textures were recompressed. Wall-hung props hang at a stated height (the neon sign
3.2 metres up, the upper windows 4.0, the storefront windows 0.8). Retouched:

- Entrance doors: the glass came as layers shaded in facets and ragged at the rails. Each of the four panes is a
  built bar inside its frame, coloured from the glass, which was painted one violet; the model has a back to every
  face.
- Large storefront window: the generator made it a glass box. One wall is kept and moved to the model's middle; the
  other walls, the floor, the side walls left standing across the window at both ends and a strip of glass before
  each jamb were cleared, and a frame-coloured post is built between the last pane and each jamb. Its ten panes,
  which carried dark smears, are painted and levelled to one magenta.
- Small storefront window: its six panes, on which shards were drawn, are painted one violet.
- Roll-up door: slits ran right through between its slats. A sheet is built behind them, the slats drawn as black
  streaks were smoothed and drawn again, and the model has a back to every face.
- Turbine roof vent: its top came open like a bowl and is closed with a flat lid of fourteen faces.
- Antenna mast: a stray wire running off the top of the pole was cleared.
- Casquilho Familia sign: a back to every face.

Ten props have a glow map for their lit parts and a lights-out material (`<name>_o`) as `docs/envkit/lights.md`
describes: the neon of the two neon signs, the canopy's neon bands and downlights, the glass of the entrance doors
and of the four windows, the wall light's bulb and the alley lamp. The two neon signs, the canopy and the alley lamp
also have a halo. Three light what stands round them, by a light in their rows of `placeables.2da`: the canopy and
the alley lamp (lightcolor row 2) and the wall light (row 1); the signs, doors and windows only glow.

Left as generated, and known: the drainpipe and the twin drainpipes are 0.8 metre sections, as their references were
drawn, not full runs; the turbine vent is squat with a flat top where the sheet shows a dome; the Familia sign's
back shows its lettering mirrored, and the large upper window's back a stray triangle, both hidden against a wall;
the small storefront window's panes show faint facets close up by day, and the large one's a soft sheen.

Checked in the game client on 2026-11-24: by day and by night from front, back and side with a figure for scale, from
the converted files (the four props hung at 3 metres and more were judged from copies lowered into the frame); and
by night from the pack's files, where the lights of the ten lit props were put out by script and brought back, the
ground lit by the canopy and the two lamps. Placed in the Toolset the same day from the Standard palette (Shadowrun City): the neon sign, the entrance doors, the large storefront window, the alley lamp, the tagged dumpster and the antenna mast, saved with their rows, the four lit ones not static.

## Happenstance props made locally (`srn_envprop`, `srn_2da`; 2026-12-04)

Nineteen more envkit props from the Happenstance nightclub concept sheet join `srn_envprop`, each with a row appended
to `srn_2da/placeables.2da` (22978-22996, labelled `[envkit]Happenstance, ...`). Four finish the sheet's exterior:
curb section `ek_hs_curb`, sidewalk section `ek_hs_sidewalk`, graffiti panel `ek_hs_graffiti` and satellite dish
`ek_hs_dish`. Fifteen begin its interior: beer keg `ek_hs_keg`, floor safe `ek_hs_safe`, gear case `ek_hs_gearcase`,
club chair `ek_hs_clubchr`, chesterfield sofa `ek_hs_sofa`, round, square and high-backed
bar stools `ek_hs_stool`, `ek_hs_stoolsq` and `ek_hs_stoolhi`, square and round cafe tables `ek_hs_cafesq` and
`ek_hs_caferd`, steel cafe chair `ek_hs_chairmt`, leather dining chair `ek_hs_chairup`, liquor crate `ek_hs_crate`,
coffee table `ek_hs_coffee` and cocktail table `ek_hs_cocktail`. No existing row changes. Each prop is a compiled
model, a collision file, a material file and its maps (colour 1024; the dish, the sidewalk and the graffiti panel 2048), and a blueprint named as its
model, offered through `srn_placeable`'s `placeablepalstd.itp`. The building will not be made (operator, 2026-12-04: "cancel the building").

Fourteen more follow the same day (rows 22997-23010): wall speaker `ek_hs_speaker`, keypad access panel
`ek_hs_keypad`, vent grille `ek_hs_vent`, trideo screen `ek_hs_trideo`, dartboard `ek_hs_darts`, wall sconce
`ek_hs_sconce`, cash register `ek_hs_register`, AR gaming cabinet `ek_hs_arterm`, booth bench and corner booth
`ek_hs_booth` and `ek_hs_boothcnr`, DJ booth `ek_hs_djbooth`, meeting table `ek_hs_meeting`, ceiling fan
`ek_hs_fan` and a broad-leaved planter `ek_hs_planterb`. Their origin is the same: redrawn locally from the sheet
and generated locally (the vent grille, AR cabinet, two booths, meeting table and fan, and the two cafe tables and the
cocktail table of the first nineteen, were built in code instead on 2026-12-08: see "Envkit fittings (procedural)"). Eight whose small parts matter (booth, corner booth, ceiling fan, sconce, DJ booth, meeting
table, cash register and planter) were remeshed on a finer grid (384) and reduced to 12,000-40,000 triangles, the
planter to 49,000, where the reduction stopped; the others to 3,000. Colour maps are 1024, and 2048 for the two
booths, the DJ booth and the meeting table. The booth was redrawn as a bench without its table, which every
attempt set askew. The ceiling vent is hung as a wall grille, with the depth the generator invented behind it cut
away, as is a scrap behind the trideo screen, a cylinder behind the DJ booth and a strip behind the sconce. Six
glow at night (keypad, trideo screen, register, AR cabinet, DJ booth and sconce) and the sconce casts a light.

Sixteen of the sheet's props are not made. Seven wait for Meshy, the local generator's shapes or painting falling
short (operator, 2026-12-04: "Wait for Meshy"; "the curved bar needs procedural or wait on meshy. Many of the others
still have quality issues, especially bottles and screens"; "Only the worst four"): the straight bar, the bar
corner, the pendant light, the back bar, the bottle display, the news kiosk and the slot machine. The bar end stands
as the bar corner, as the sheet set states. Eight are
dropped as kinds the packs already hold enough of (operator, 2026-12-04: "don't we have enough security cameras
already?"; "check for other unnecessary duplication while still retaining a bit of variety"): the bollard, the
security camera (the sheet's stands as the Stuffer Shack one; its trash can as Pulse Tech's), the concrete barrier, the wooden crate, the fern
planter, the pool table, the rope barrier and the trash can ("Drop trash can"; Stuffer Shack and Pulse Tech have one
each). Each of the eight was generated and reviewed before it was dropped,
except the bollard, which never came out whole. The sheet set had stated five of them, and the bar end, the `same` as
another sheet's prop from the start; they were drawn by name all the same, which `envkit reference` now refuses
without `--same`.

Origin: no paid service and no third-party mesh or texture was used. Each prop was cropped from the operator's
concept sheet and redrawn locally with Qwen-Image as a plain reference, as the earlier Happenstance props were. The
curb, the sidewalk and the graffiti panel are boxes built in code (`envkit built`, `tools/envkit/built.py`) and
painted with the faces of their references. The other sixteen were generated locally with Pixal3D on Trellis 2 in
the shared ComfyUI (`tools/envkit/local.py`), remeshed as one solid on a coarse grid and reduced to 3,000 triangles
(the steel cafe chair to 6,000, where 3,000 crossed the skins of its thin frame).

Modifications, all by `tools/envkit` (SRN project operator with Claude): each model was turned to the game's axes,
stood upright and scaled to a stated height, and its textures were recompressed. The seats are about a fifth larger
than life, so that a Human of the game sits on them (operator, 2026-12-04). The gear case's amber indicator and the
cocktail table's purple strip have a glow map and a lights-out material (`<name>_o`); neither lights what stands
round it. Left as generated, and accepted by the operator on 2026-12-04: the steel of the round cafe table and the
cocktail table is blotched with rust and pink, the leather dining chair has small white dots on its rear legs, and
the coffee table a small pale label on its apron.

Checked in the game client from the converted files, with a figure for scale: the dish and the three built props on
2026-12-03, the interior props by day on 2026-12-04, and the gear case and cocktail table by night that day; the
later props by day and their lit ones by night, also on 2026-12-04. Not checked from the pack's files, and the glows
were not put out by script.

## Talismonger and Spiritech magic props through Meshy (`srn_envprop`, `srn_2da`; 2026-12-14)

The thirteen props of the two magic sheets that waited for Meshy (section below) join `srn_envprop`, each with a row
appended to `srn_2da/placeables.2da` (23127-23139); no existing row moves or is relabelled. Six are from the
Talismonger sheet (52): warded door `ek_tm_door`, shop counter `ek_tm_counter`, display case `ek_tm_case`, sigil
panel `ek_tm_sigil`, storefront sign `ek_tm_sign` and reagent cabinet `ek_tm_reagent`. Seven are from the Spiritech
sheet (22): ritual dais `ek_st_dais`, focus case `ek_st_focus`, ward pylons `ek_st_pylons`, reception desk
`ek_st_desk`, containment chamber `ek_st_chamber`, enchanting workbench `ek_st_bench` and hermetic console
`ek_st_console`. Each is a compiled model, a collision file, a material file and its maps (colour 1024), and a
blueprint named as its model, offered through `srn_placeable`'s `placeablepalstd.itp`.

Each was generated by Meshy image-to-3D from its one 2048-pixel reference, drawn alone from the sheet on 2026-12-04,
through the pinned `meshy-cli` on 2026-12-14 at 2,000 to 8,000 triangles as `tools/envkit/sets/talismonger-meshy.json`
and `spiritech-facility-meshy.json` state (attribution: [Meshy](https://www.meshy.ai/); paid plan, as the Stuffer
Shack tile group's entry; operator, 2026-12-14: "account is topped up, submit the 13 magic props"). The warded door
and the ritual dais went under second keys: Meshy had refused their first for funds on 2026-12-04. Eleven glow at
night by the colour of their own pictures (the door's sigil, the counter's crystal ball, the case's crystals, the
sigil panel, the dais, the focus case's foci, the pylons, the desk's logo and floor strip, the chamber's crystals, the bench's crystal and
vials, the console's screens) and none casts a light; the console's screens move
(`docs/placeables/screen-motion.json`). The sizes are read from the sheets' proportions, not measured against a
character. The warded door came set in a block of stone 1.7 m deep and is drawn in to 0.6 m (`depth`); the
storefront sign hangs at 2.6 m and the sigil panel at 0.9 m (`lift`), where a wall would carry them. Review of
2026-12-15: the dais, pylons and door glow by `hue`, the violet alone and not the gilt; the door's lit box ends at
its middle, having lit a patch of its back; the counter's lit box holds the crystal ball alone; the focus case's
foci glow (a wide `reach`, being nearly white); the sign's back, which showed its lettering mirrored, is smoothed to its plain ground. The
Talismonger counter, sign and reagent cabinet sound as large wood (18), the sigil panel, dais and
pylons as stone (26), the rest as large metal (28).

## Talismonger and Spiritech magic props made locally (`srn_envprop`, `srn_2da`; 2026-12-04)

Nine envkit props from two magic concept sheets join `srn_envprop`, each with a row appended to
`srn_2da/placeables.2da` (23011-23019). Six are from the Talismonger and enchanting shop sheet (52, labelled
`[envkit]Talismonger, ...`): ritual circle `ek_tm_circle`, enchanting workbench `ek_tm_bench`, candle stands
`ek_tm_candles`, shelf unit `ek_tm_shelf`, charm rack `ek_tm_charms` and consultation table `ek_tm_table`. Three are
from the Spiritech arcane research facility sheet (22, `[envkit]Spiritech, ...`): warded door `ek_st_door`, reagent
cabinet `ek_st_reagent` and library shelf `ek_st_library`. No existing row moves or is relabelled; the sounds of
twenty-four published rows are corrected with them, as told below. Each prop is a compiled model, a
collision file, a material file and its maps (colour 1024), and a blueprint named as its model, offered through
`srn_placeable`'s `placeablepalstd.itp`.

Their origin is the Happenstance local props' own: each was redrawn alone on white from its sheet with the local
image model and generated locally on the shared ComfyUI from that one picture. The ritual circle and the warded
door were reduced to 3,000 triangles; the others were remeshed on the finer grid (384) and reduced to 15,000. A
scrap the generator left beside the candle stands is cut away. Six glow at night (the circle's runes, the
Talismonger bench's work surface, the table's crystal ball, the door's lights, the reagent jars and the library's
orb and side strips) and none casts a light. The circle lies underfoot and is walked across. The circle's first light is left out because the game drew its flare
in the air over the slab, and the circle glows without it. Seven of the candles burn with the game's own flame at
their wicks and the stands cast no light (operator, 2026-12-04: "some of those candles should be lit with a small
flame vfx"; "remove the light from the candles and keep the glow and flames"). The ritual circle sounds as stone
when struck (row 26 of `placeableobjsnds.2da`), the Talismonger shelf unit and table as large wood (18), the brass
charm rack as small metal (27), and the rest as large metal (28).

Thirteen of the two sheets' props wait for Meshy. Ten fell short locally in shape or painting (operator,
2026-12-04: "Failures + marginal"; "chamber needs meshy"): the Talismonger warded door, shop counter, display case,
sigil panel and shop sign, and the Spiritech ritual dais, focus case, ward pylons, reception desk and containment
chamber. Three were packed and taken out again before publication, their local reduction having stopped far over
the count asked for (operator, 2026-12-04: "drop them and wait on meshy to regen"): the Talismonger reagent cabinet
(44,900 triangles), the Spiritech enchanting workbench (27,600) and the hermetic console (24,900, of 3,000). Six
are not made, as kinds the packs already hold or parts of a building (operator, 2026-12-04: "The 22"): the
Talismonger service door and reagent locker, and the Spiritech service crate, pylon sign, wall sign and rooftop
unit; its access kiosk stands as the Ares Depot checkpoint terminal, as the sheet set states. Neither building is
made.

Three published floor props are walked across from the same change (operator, 2026-12-05: "make the sidewalk,
trench cover and hatch walkable"): the Happenstance sidewalk section `ek_hs_sidewalk` and the Shiawase Barrens cable
trench cover `ek_sb_trench` and tunnel hatch `ek_sb_hatch` are laid underfoot, as the ritual circle is. Only their
collision files change; each model converted again to the bytes it shipped with, the two Shiawase ones from the
generated models kept in the sheet's archive. The Happenstance curb section stays a block. A character crossing one
stands on the tile's ground, feet inside the slab, which is accepted (operator, 2026-12-05: "just let the feet clip
through").

Twenty-four published props of wood or cloth sounded as metal. The sets of twenty-three gave row 27 of
`placeableobjsnds.2da`, read as wood when they were written, and it is `metal_object_small`. Each takes the row of
its material in its set and in the table (operator, 2026-12-05: "Yes, in this PR"); no row number moves and no
model changes. The twenty-fourth, the Happenstance antenna mast `ek_hs_antenna`, a timber pole, had large metal
(28) and takes large wood (18), found by the review that followed. Small wood (17): the Happenstance round and square bar stools, square cafe table, liquor crate and
dartboard. Large wood (18): the crates on pallets of the Aurora Warrens and the Rail Freight Yard, the yard's cable
reel, the Shiawase Barrens cable drum, the Saeder-Krupp pallet stack and the Happenstance meeting table. Small cloth
(23): the Happenstance trash bags, high-backed stool and leather dining chair, and the Iron Sight Arms paper target.
Large cloth (24): the Aurora Warrens laundry line, the Chop Shop Clinic, Ghost Riders and Pulse Tech banners, and
the Happenstance sofa, club chair, booth bench and corner booth. Nine stay on row 27 as metal or hard plastic: the
Ares Depot gear crate and wall sign, the Ghost Riders scrap planning table and stash cases, the Saeder-Krupp crate
set and wall sign, the Shiawase Barrens station sign, and the Stuffer Shack camera and sandwich board.

## Envkit bar counters (procedural) (`srn_envprop`, `srn_2da`; 2026-12-08)

Thirty-two modular bar pieces join `srn_envprop`, each with a row appended to `srn_2da/placeables.2da` (23020-23051,
labelled `[envkit]Bar Counter, <Style>, ...` and `[envkit]Back Bar, <Style>, ...`). They are original work, built and
painted in code by `tools/envkit/bar.py` (`envkit bar`, seed 0): no generated model, reference picture or third-party
texture goes into them. Four styles (operator, 2026-12-07: "Club (sheet 61), Neon cyberpunk, Scrap / gang bar,
Corporate lounge") share one cross-section, and each has eight pieces: straights of 1, 2 and 3 m, an outside and an
inside corner, a rounded end, and back bars of 1 and 2 m (`ek_bar_<c|n|s|l>_<s1|s2|s3|cout|cin|end|bb1|bb2>`). The
club style follows the Happenstance nightclub concept sheet (61): steel top, dark framed panels and red light under
the top; its generated straight, corner, end and back bar were never published and are not made. No existing row
changes. Each piece is a compiled model, a collision file, a material file and a blueprint named as its model,
offered through `srn_placeable`'s `placeablepalstd.itp`; the lit styles carry a glow map and no placeable light. A
style's counters are one picture and its back bars another, so the maps (colour 1024) ship once for each, with the
1 m straight and the 1 m back bar, and the other pieces' materials name them.

A ninth counter piece, a lift-up flap, joined each style the same day (rows 23052-23055, `ek_bar_<c|n|s|l>_flap`,
`[envkit]Bar Counter, <Style>, Lift-up Flap`; user, 2026-12-08: "yes, build the flap section"): a module of counter
with the way through it open under its top, shut across it (user, 2026-12-08: "i'd rather have the flap closed"), built by the same code from the same pictures.

## Envkit fittings (procedural) (`srn_envprop`, `srn_2da`, `srn_t_srx02`; 2026-12-08)

Eight Happenstance props that were generated locally are built and painted in code instead, by
`tools/envkit/fittings.py` (`envkit fittings`, seed 0; user, 2026-12-08: "procedurally generate all of these as well",
then, of which should replace the generated ones in the pack, "All of them"): booth bench `ek_hs_booth` (2 m) and
booth corner `ek_hs_boothcnr`, vent grille `ek_hs_vent` (on a wall), ceiling fan `ek_hs_fan`, meeting table
`ek_hs_meeting`, square and round cafe tables `ek_hs_cafesq` and `ek_hs_caferd` and cocktail table `ek_hs_cocktail`.
Each keeps its name, row, label and blueprint, so what is placed in a module stays; its model, collision file and maps
are new, and its size is the builder's (the meeting table is 2.4 by 1.1 m without chairs, the cocktail table 0.72 m
across). Two pieces are new, rows 23056-23057: a 1 m bench `ek_hs_booth1` and the grille on a ceiling `ek_hs_ventc`.
They are original work: no generated model, reference picture or third-party texture goes into them. The booth
pieces share one picture set, shipped with `ek_hs_booth`, and the two grilles another, shipped with `ek_hs_vent`. The
srx02 rooms that bake the booths and tables (C03 Bar, C04 Cafe, C06 Nightclub) were laid out again to the new sizes
and rebuilt.

The AR gaming cabinet `ek_hs_arterm` followed the same day, in the same way (user, 2026-12-08: "looks like the AR
game station needs a rework too"): an upright cabinet 0.72 by 0.75 by 1.75 m with a screen lettered AR, a lit marquee
and edge trim, under its own name and row. The three rooms' counters are the built bar pieces now (user, 2026-12-08:
"get the new bars setup with the bar parts"): the neon style in the bar (C03), the lounge style as the cafe's counter
(C04) and the club style in the nightclub (C06), each with its back bar where it had one, in place of `bar_clutter`
and `mc_cntr`; the screens that hung where a back bar now stands moved along their walls. A booth table
`ek_hs_boothtbl` (row 23058, 1.4 by 0.75 m) stands between the bar's benches in place of the square cafe table (user,
2026-12-08: "the booth tables are too small"), and the nightclub's pool table moved off its wall to open floor.

The screens of these rooms move (user, 2026-12-08: "Our displays should all be animated"): the trideo screen, AR
cabinet and cash register take the moving-light shader (`docs/placeables/screen-motion.json`, `glowing`), the DJ
booth, whose waveform and strips are pink, the same shader moving all of its light (`pulsing`),
and the wall television `udp2_p_tv`, drawn switched off until now, shows the `skyline-a` broadcast of
`docs/placeables/screen-pictures.json` (drawn by the local Qwen model on 2026-11-25) and left `srn_plc_pbr`, whose
material would have stood before the moving one.

## Centennial Airport hangar, built in code (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`, `srn_envprop`, `srn_2da`; 2026-12-11)

One hangar from the Centennial Airport concept sheet (49) joins the packs twice (user, 2026-12-11: "build the tile
group and add the placeable at 2048"): as the tile group `CA_Hangar` ("Centennial Airport Hangar 2x2", model
`ek_ca_hang`, four tiles in `srn_t_common`, listed in the city and suburb tilesets and the unified set, door type 58
at its front man door) and as the placeable `ek_ca_hangx` in `srn_envprop`, with one row appended to
`srn_2da/placeables.2da` (23122, after the signs' 23059 to 23121; `[envkit]Centennial Airport, Hangar`) and a blueprint offered through
`srn_placeable`'s `placeablepalstd.itp`. No existing row or tile changes. In the unified set the group is number 69,
so each later group there moves up one: the seven ramp groups are 214 to 220, not 213 to 219, and
`docs/tilesets/srx01/ramp-catalog.json` is written again with them. Tile numbers stay: the hangar's eight tiles
follow the ramps'.

Origin: the shape is original work, built in code by `tools/envkit/shed.py` from four measures (17 by 18 m, eave
5.7 m, ridge 8.1 m; 14 triangles): no generated model goes into it. Its paint is pulled out of four pictures drawn
with OpenAI's image model through the Codex CLI from the operator's concept sheet `49_centennial_airport.png`: the
hangar's front and rear references of `centennial-airport-buildings` (`docs/envkit/reviews/2026-12-11-wide-scene-redraws.txt`
records their hashes) and two flat elevations drawn from those for the purpose, one side wall and one roof slope,
each used on both sides. Roughness is one value and the relief map is worked out from the colour. Nothing was sent
to Meshy. Both carry maps of 2048 pixels (66 a metre; user, 2026-12-11, of a 4096 group whose relief
map would have needed a size exception: "Drop").

The four pictures, by sha256: front `d2492cd0d951bb9064cdcf0bac47ef3ed012b97a00dbce1e4c67fa8099455bec` and rear
`b889643bb4cc757aa5c4d15d8184d716b454c39c75211d49cee2952e3db5bbd8` (the review file's), side `hangar-side-v2.png`
(2172 x 724) `4e283b0dccb4d81313434bd1c079f6869b4042716bdfa03542b12041f791c2a6` and roof `hangar-roof.png`
(1821 x 864) `7544bb7f600ebb410fc9179bb9299cbee4fb26e73238c1651db2843c74513bd7`. The model folder built from them
(4096 pixels, 131.2 a metre, before the game step halves its maps): `model.glb`
`2d6ab1ede438a51394a87b9ece71132ff2e4ce5f50c51d76315990a9f1c75002`, colour
`88dc853df60f4895a597a08eef327e17cb6fcb7228f64e388b599737a1618f21`, relief
`2a965bd62c08d11d78ed6e426af881b7d188b433aa1a15a768db0082cc7ac45e`; the builder gives the same again from the same
pictures (checked 2026-12-11, and for the fourth build on 2026-12-15).

The side wall was drawn again on 2026-12-15 (user: "Yes, fix hangar"): the first drawing was 12.5% too wide for its
18 by 5.7 m face and was squeezed onto it; `hangar-side-v2.png` is 5% off, inside the builder's limit of 8%. The
hashes here are the new drawing's and the fourth build's. The hangar was built and installed again from it and seen
again in the client that day: the placeable by day from the front, the rear and the side, and the group walked in
the city tileset with five walkers, none short.

The maps were made again the same day after a review: the first build left a white line of the rear picture's
background, about 4 cm wide, along the rear gable's rakes, and the builder now fills over background left under a
roof line. A third build followed for the same reason: a white band along the front wall's foot and a white fleck at
the rear peak, filled over as well. The hashes listed then were the third build's (the fourth's replace them above). Seen in the client with the third build's maps:
the placeable by day from the front, the rear and the side, beside the DocWagon wall sign of row 23059 (two
distinct models from the one table), and the group in the city tileset with five walkers, none short.

Checked in the client on 2026-12-11: the placeable by day from the front, the rear and the side, and the group in
the city tileset with walkers sent to its door and round it. Not checked: the suburb tileset, the night, the door's
transition and painting in the Toolset.

## Three flat-roofed buildings and a snowflake plaque, built in code (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`, `srn_envprop`, `srn_2da`; 2026-12-11)

Three buildings of the redrawn wide scenes join the packs twice each, as the Centennial hangar did: as a tile group
in `srn_t_common`, listed in the city and suburb tilesets and the unified set, with door type 58 at the front
entrance, and as a placeable in `srn_envprop` with a row appended to `srn_2da/placeables.2da` and a blueprint offered
through `srn_placeable`'s `placeablepalstd.itp`. They are the Centennial Airport customs and cargo building
(`CA_Customs`, `ek_ca_cust`, 3 by 2 tiles, 29 by 14.5 m, 6.2 m high; placeable `ek_ca_custx`), one wing of Union
Station (`US_Wing`, `ek_us_wing`, 3 by 2, 29 by 12 m, 9 m; `ek_us_wingx`) and the Olympic complex's athlete village
block (`OC_Apartments`, `ek_oc_apts`, 3 by 2, 27 by 12.2 m, 16.4 m; `ek_oc_aptsx`), which is labelled as a plain
apartment block and carries no emblem so that it serves other districts (user, 2026-12-11: "remove the snowflake
from the building and do that as a prop instead. That building looks reusable as high econ area apartments"). The
emblem is the placeable `ek_oc_snow`, a 1.6 m wall plaque hung 2.6 m up. The wing carries no CAS plaque (user,
2026-12-11: "remove the CAS logo from the building"). No existing row or tile changes.

Origin: the shapes are original work, built in code by `tools/envkit/shed.py` (a ridge level with the eave: a box of
ten triangles) and, for the plaque, `tools/envkit/built.py` (a panel): no generated model goes into them. Their paint
is pulled out of pictures drawn with OpenAI's image model through the Codex CLI from the operator's concept sheets
(`49_centennial_airport.png`, `26_denver_union_station_cas_hub_border_and_transit_facility.png`, `50_denver_2072_winter_olympics_sports_complex.png`) by way
of each building's front and rear references (`docs/envkit/reviews/2026-12-11-wide-scene-redraws.txt` records their
hashes): for each building a flat square-on elevation of its front wall, its rear wall, one end wall (used on both
ends) and its roof from above, and for the plaque one square-on drawing. The first builds pulled the fronts and
rears straight out of the three-quarter references and were dropped: what has depth kept its perspective (user,
2026-12-11: "there is a ton of skewing due to the angles of the reference images"). Roughness is one value and the
relief map is worked out from the colour. Nothing was sent to Meshy. The buildings carry maps of 2048 pixels, the
plaque 1024.

The pictures, by sha256. Customs and cargo: `customs-cargo-wallfront.png` (2172 x 724) `04c03469c898b1ad9d22208f36e2d81a68545efecfac8273d0d78328632ff15d`, `customs-cargo-wallrear.png` (2172 x 724) `896030c8331bf82c551ab498dacb37bc9e51ffe57bf062e706bba6b04a4ea60b`, `customs-cargo-side.png` (1942 x 809) `5919a752c9f360d8d1d9c5af301528bdd95f132ed0bd757ff7af969a3a176b78`, `customs-cargo-roof.png` (1774 x 887) `d0f31dc54b053716056f9b5800936ba7f7d48716bf2388cd7529d2cb9f7d2937`. Station wing: `station-wing-wallfront-v2.png` (2172 x 724) `2667b456d66ae33df9bb5407909034e488a332be95ef4296c5578d60b514d135`, `station-wing-wallrear-v2.png` (2172 x 724) `960036acebda06884aa609f381d811b18b89655e039d9a5b7c73de3b76e43671`, `station-wing-side.png` (1448 x 1086) `a3e44e3385938d1bbfbd110c0d0955073c4ec1aa10e78eb7c730987a1abfae08`, `station-wing-roof-v2.png` (1949 x 807) `b6a26b352872befb0743ffd4c5f42ad0794310ae9e7e674a59fb292d3bee82f2`. Apartment block: `athlete-village-wallfront.png` (1586 x 992) `19cf69ff44a698363fa1497a5ed7f4669fb50f8cd44045dfd00ffd4496b0487e`, `athlete-village-wallrear.png` (1610 x 977) `8a89230ab69881c960b5357e1110b75addc0e86d715eb9b9067992722e9cc2b4`, `athlete-village-side-v3.png` (1254 x 1254) `4fb6e16a029c06242cbdc22843286179027df9cd97ab4bb07103e6ec621a3b7e`, `athlete-village-roof-v2.png` (1808 x 870) `d225e72661942d5c86f66d23ed0bc2c0bf972f229fc272405037d10da4a7c5e3`. Plaque: `snowflake-plaque.png` (1254 x 1254) `2bb6578430f0f87474aa9a71f1522aa7eb2920448e83288ec096b7fe2ab80a26`.

Three of the pictures were drawn again on 2026-12-14 after a review: the apartment block's end wall had been drawn
square for a wall of 13 by 16.4 m and the wing's roof 1.9 to 1 for 29 by 12 m, so each was stretched onto its face
by about a quarter, and the block's roof was 8% off. The hashes above are the new drawings'; the block is built
12.2 m deep, not 13, which fits its end wall and its roof to within 7%, and the builder now refuses a square-on
picture more than 8% off its face's proportions. The wing and the block were built and installed again from them
and seen again in the client (placeable by day, group walked in the city tileset). Measured with the builder's own
rule the same day, the customs building's end wall was 13% too wide for its face: it is painted from the same drawing
without its narrow end panels (4%), and that building built, installed and seen again too. The hangar's side wall,
12.5% too wide for its 18 by 5.7 m face, was drawn again on 2026-12-15 (its own section above).

Checked in the client on 2026-12-11: each placeable by day from the front, the rear and the side (the plaque hung
over two figures), and each group in the city tileset with walkers sent to its door and round it, none short. Not
checked: the suburb tileset, the night (painted lamps and windows do not light), the doors' transitions,
painting in the Toolset, and the apartment block's roof, which at 16.4 m is above every view of those checks (the
customs and wing roofs show in theirs); its mapping and proportions are checked by the builder alone.

## Union Station hall and Nexus academy wing, built in code (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`, `srn_envprop`, `srn_2da`; 2026-12-15)

Two more buildings of the redrawn wide scenes join the packs twice each, as the hangar and the three flat-roofed
buildings did: as a tile group in `srn_t_common`, listed in the city and suburb tilesets and the unified set, with
door type 58 at the entrance, and as a placeable in `srn_envprop` with a row appended to
`srn_2da/placeables.2da` and a blueprint offered through `srn_placeable`'s `placeablepalstd.itp`. They are Union
Station's central hall (`US_Hall`, `ek_us_hall`, 3 by 2 tiles, 27.8 by 16.4 m, 13.4 m high; placeable `ek_us_hallx`),
a flat-roofed box, and one wing of the Denver Nexus academy (`DN_Wing`, `ek_dn_wing`, 2 by 3 tiles, 8.95 by 29 m,
9.5 m to the eave and 13.52 m to the ridge; placeable `ek_dn_wingx`), a gabled range with its door in a long wall.
No existing row or tile changes.

Origin: the shapes are original work, built in code by `tools/envkit/shed.py`: no generated model goes into them.
Their paint is pulled out of pictures drawn on 2026-12-15 with OpenAI's image model through the Codex CLI from the
operator's concept sheets (`26_denver_union_station_cas_hub_border_and_transit_facility.png`,
`21_denver_nexus_clandestine_data_haven.png`) by way of each building's front and rear references
(`docs/envkit/reviews/2026-12-11-wide-scene-redraws.txt` records their hashes), each a flat square-on elevation drawn
at its face's measures: for the hall its front wall, rear wall, one end wall (used on both ends) and its roof from
above; for the wing one long wall (used on both sides, mirrored on the far one), its windowed gable end, a blank
gable end and one roof slope (used on both). Roughness is one value and the relief map is worked out from the
colour. Nothing was sent to Meshy. Both carry maps of 2048 pixels.

What the builds leave out of their references: the hall's iron and glass entrance canopy, its clock pediment and the
neon UNION STATION letters over it, which stand proud of a box or rise above it (the front is drawn without them);
the wing's rear door and condenser units (both long walls show the front's entrance), and its dormers and chimneys,
which are painted flat on the slates. The roof slope's drawing came 3 to 1 for a slope of 29 by 6.1 m: its upper
part is used, ridge to below the dormers, and the gutter at its foot is not. The blank gable end is used between
its corner stones, which brings it to the windowed end's width. The wing was drawn for 9.14 by 29.6 m and is built
2% smaller, with the same proportions, to leave ground round it in three tiles; its group is given a second column
(`"least": [2, 3]`) so that the side door has ground to stand on.

The pictures, by sha256. Hall: `station-hall-wallfront.png` (1774 x 887) `677a11cf85761b146dd76b819b342aa2b14f29eed358ffbd7d21cf8f5f48cec1`, `station-hall-wallrear.png` (1774 x 887) `212f40aa1c1c2908f760a826dc68f18771fca51e07df5e8e213072b076b3d881`, `station-hall-side.png` (1374 x 1145) `0e264b4cd72a509f2a4f95f1de1e382a28e25a53ffce25b025c1a88416a7ca37`, `station-hall-roof.png` (1629 x 965) `b8ed28bced0ca41356b9ddf16e19c2dda3ea2a3a455edbb47e848ffaea3fc9d2`. Wing: `academy-wing-long.png` (2172 x 724) `d5d16f529a63bebdb9e90ce55ca0d713532d5af7946b52dfbf7873b1a302de20`, `academy-wing-gable.png` (1060 x 1484) `6ca548fd49763a44e334667ccb0f18bf63ace67f8b27cb49f3d24768cfc4e3f9`, `academy-wing-plain.png` (1055 x 1491) `b437f82cc8f24c88b3ef9aa536b5fd43d743793c815f890562742b81dd529afd`, `academy-wing-roof.png` (2172 x 724) `8525a976469da1cefc4e12437f07a317246e0615c0bbee25e7efc3c44dbedfd4`.

The builds, by sha256 of the colour map, the relief map and the model. Hall: `3b2de110e181efdf42798483b0460cae621e41ad4b863b40a7e7fdad072b8cc9`, `584af3145023ba3495144104368169f8d469702b5851d9dcc448d2e21541d876`, `12781e2b6b2f7da10d5e38b5af471b6d51d85eeeac25595b7116141f09b16ded`. Wing: `285eea06f72286d4afb613d2e038f20075b4fcc4c130a31a4bf32b68376d5151`, `813fa2c5d051f792126f60aed4b660e5e41ec2f2c166533380cad1882aec3210`, `40dd6b5864407a2ba854462a0006a48c682397ee4fbae7223f646e055c9ed480`.

Checked in the client on 2026-12-15: each placeable by day from the front, the rear and the side, a figure beside
it, and each group in the city tileset with walkers sent to its door and round it, none short. The hall placeable's
first run stalled and was run again. Not checked: the suburb tileset, the night (painted lamps and windows do not
light), the doors' transitions, painting in the Toolset, and the hall's roof, which at 13.4 m is above every view of
those checks; its mapping and proportions are checked by the builder alone.

## Twenty props built of boxes in code (`srn_envprop`, `srn_2da`; 2026-12-15)

The exam table (`ek_bk_sd_exam`) was generated instead on 2026-12-16, under the same model name and row: see
"Furnishings through Meshy" below. Nineteen of the twenty stay built of boxes.

Twenty props of the operator's concept sheets join `srn_envprop` as placeables, each with a row appended to
`srn_2da/placeables.2da` and a blueprint offered through `srn_placeable`'s `placeablepalstd.itp` (models `ek_bk_*`).
They were sorted out of the props listed for Meshy after each reference was looked at (operator, 2026-12-15: "double
check that none of them are procgen candidates first"; "do the procedural ones first"): four road barrier arms, two
scanner frames, a beam gate, three wall and rack hangings, three curtains, two sleeping pods, a stone column, a stone
bench, an exam table, an overhead lane sign and a ladder. No existing row changes.

Origin: the shapes are original work, built in code by `tools/envkit/blocks.py` (`envkit built`,
`tools/envkit/sets/blocks-built.json`): each prop is a few boxes, stated on its front elevation as the rectangles they
cover and how deep they reach. No generated model goes into them. Their paint is pulled out of pictures drawn on
2026-12-15 with OpenAI's image model through the Codex CLI, each from the prop's crop of its concept sheet: a flat
square-on front elevation of every prop, and a side elevation of the two pods and of the corner curtain's short run
(the column's front serves as its side). A face that looks forward takes its part of the front elevation, one that
looks back the same mirrored, one that looks sideways its part of the side elevation where there is one; every other
face is a plain blurred version of its box's front. Roughness is one value and the relief map is worked out from the
colour. Nothing was sent to Meshy. Maps are 1024 pixels.

What the builds leave out or change: every edge is square (chamfers, rounded caps and pipe rounds are paint only); the
beam gate is its three pedestals without the glass panes and beam between them; the lane sign's lattice posts are
solid, the white between their bars painted steel grey (`cas-lane-sign-filled.png`, made from `cas-lane-sign.png`
`64c501520053d17179219571f02a503a1a07a2756800b00cf28090a32c9b6850`); a rear face mirrors the front, so the lane sign's symbols and the pods' numbers read
mirrored from behind; each prop takes the proportions of its drawing, so its measures differ a little from its
sheet's.

The pictures, by sha256:

- `ek_bk_cas_arm` (CAS Checkpoint, Barrier Arm; `cas-checkpoint/barrier-arm`; 3.96 by 0.4 by 1.15 m, 2 boxes): `cas-barrier-arm.png` `85c11842688b622be98842b15b4db0463a8e1efa95a6de660c7294649f3dc217`
- `ek_bk_es_gate` (Eagle Security, Barrier Gate; `eagle-security/barrier-gate`; 4.2 by 0.5 by 1.2 m, 3 boxes): `eagle-barrier-gate.png` `0b23b0e2ede4cf31ae80d2bc48c4a13f5483cc3804182b7dbf19fb4d95ae42d3`
- `ek_bk_gg_arm` (GridGuide Center, Barrier Arm; `gridguide-center/barrier-arm`; 3.68 by 0.45 by 1.2 m, 2 boxes): `gridguide-barrier-arm.png` `9817a412277b826645eebf4fec7f4e44726b2d8c9335aff78204f08dd56e2425`
- `ek_bk_pcc_arm` (PCC Customs, Gate Arm; `pcc-customs/gate-arm`; 3.77 by 0.45 by 1.25 m, 2 boxes): `pcc-gate-arm.png` `2d3a9b56d6ea5130042a067090e23b277425259f5aeed377bd877281db6dcbe7`
- `ek_bk_hub_arch` (Hub Access, Scanner Arch; `hub-access/scanner-arch`; 1.36 by 0.6 by 2.4 m, 3 boxes): `hub-scanner-arch.png` `379a016ff1161af07802482ad580dc4007b4949435535f08938e5127d01267fd`
- `ek_bk_we_wand` (Weekday Eclipse, Wand Checkpoint; `weekday-eclipse/wand-checkpoint`; 1.71 by 0.6 by 2.6 m, 4 boxes): `weekday-wand-checkpoint.png` `1320a1b0b2a513fe53bed624ce35c256bc9c6a76f9c2a4a93f59113cba1aa491`
- `ek_bk_df_beam` (Draco Foundation, Beam Gate; `draco-foundation/beam-gate`; 2.53 by 0.3 by 1.1 m, 3 boxes): `draco-beam-gate.png` `a5515ca3e4e4ebeda7ea0e6da56ad1e717d8b6c9dc8eafbcc45c6fd88767c981`
- `ek_bk_ci_textl` (Casquilho Imports, Hanging Textile; `casquilho-imports/hanging-textile`; 1.07 by 0.04 by 1.6 m, 1 box): `casquilho-hanging-textile.png` `37de2225308ab6a339b740fd46dc51ab89921b04f0d14057b578fefbab4ea680`
- `ek_bk_df_paint` (Draco Foundation, Framed Painting; `draco-foundation/framed-painting`; 1.29 by 0.05 by 0.8 m, 1 box): `draco-framed-painting.png` `af74a58d5db240e2928ad446a48848001e4ab2f83311d84b8b81cfba05d78923`
- `ek_bk_kt_textl` (Koshari Trading House, Woven Textiles; `koshari-trading-house/woven-textiles`; 1.17 by 0.08 by 1.7 m, 4 boxes): `koshari-woven-textiles.png` `561863a9630aa4cccce1f89f2d3676f1bc0470086dd86eaffd061c1185f5ad36`
- `ek_bk_ch_divid` (Coffin Hotel, Privacy Divider; `coffin-hotel/privacy-divider`; 1.39 by 0.06 by 2.72 m, 4 boxes): `coffin-privacy-divider-tall27.png` `eed4fcaaed6d7a82a9e06d7dd60d957f5a177b1a5d4110941d3269a3d18513f7`, made from `coffin-privacy-divider-open.png` `50f7fb9db84fa15f84d846097b579f17733450bb770275a39c61d78d615a6ae8`, made from `coffin-privacy-divider.png` `b6816295ea1876d607b6e77fd4bd0fb0d0865421febe2e320518fc0e87791cae`
- `ek_bk_sd_curt` (Street Doc, Curtain; `street-doc/curtain-straight`; 1.85 by 0.06 by 2.84 m, 1 box): `street-doc-curtain-tall27.png` `5788540f62ef9f18c42e1baeb532c5c0f3f802e33aa57685f6428da85900eb43`, made from `street-doc-curtain-open.png` `2df25fa6f2f184dafed46c7ef4f99063122abb68e2df75778c739f1160235800`, made from `street-doc-curtain.png` `99a5a2edb9fc45bc300b9a4202120b2cf333d0d5705d0adf18adf9573d5b9e60`
- `ek_bk_sd_curtc` (Street Doc, Corner Curtain; `street-doc/curtain-corner`; 1.92 by 1.23 by 2.7 m, 2 boxes): `street-doc-curtain-corner-tall27.png` `fa3e301f449d1216996b69aca24bb81abd1d24c316f899e60956836308d96fbd` and `street-doc-curtain-corner-side-tall27.png` `784a0b2a1796fd56d3d02d4dfe970551b55f67634c27a9ad4463bf93d5c7200d`, made from `street-doc-curtain-corner-open.png` `16a89de797539ee8191d4a3dd3863d75b5d848865364547f8df75e907289b930`, made from `street-doc-curtain-corner.png` `24e59ebb74a66f9675d7045622f2dd065a7f9fc99f24d793873d7d1200333cba`, `street-doc-curtain-corner-side-open.png` `fe2f6d43e3c70a54ee0c697ec84ffc784269ef1b17461fa364fdad557215e7fa`, made from `street-doc-curtain-corner-side.png` `0d0582670236241554408c340e998d38224ff94df94be70013bfa542825d5647`
- `ek_bk_ch_pod` (Coffin Hotel, Coffin Pod; `coffin-hotel/coffin-pod`; 2.29 by 0.99 by 1.2 m, 1 box): `coffin-pod.png` `14ed8dbc4b3c953ccd1c05c64c56abea4c9ec891d1b9217520a1af6791ed7cf5`, `coffin-pod-side.png` `812bde0a75a5e86fbd89a896fddeeff789cdaee59d147bc8487801f5198979ee`
- `ek_bk_ch_bank` (Coffin Hotel, Pod Bank; `coffin-hotel/pod-bank`; 2.34 by 1.07 by 2.4 m, 1 box): `coffin-pod-bank.png` `a35605bb12a9ea2e0c32b6d788f8fffaf2310daad19bb7c9964ef1d7982c931e`, `coffin-pod-bank-side.png` `ba067bffb88f22559f4a5ba8b956b14a3e9dde057ea66619184dd786ed80c67f`
- `ek_bk_df_colmn` (Draco Foundation, Stone Column; `draco-foundation/stone-column`; 0.81 by 0.81 by 2.8 m, 3 boxes): `draco-stone-column.png` `eb23ee162dfbe4cf013913d4a6b46e11dcd82a1b38e93671cd6d3e939252da69`
- `ek_bk_kt_bench` (Koshari Trading House, Stone Bench; `koshari-trading-house/stone-bench`; 2.43 by 0.6 by 0.85 m, 4 boxes): `koshari-stone-bench.png` `8c5020d594dcda10237fad14066c16cf82bff0f522ad8a38dffbe0add2c4de48`
- `ek_bk_cas_lane` (CAS Checkpoint, Lane Sign; `cas-checkpoint/lane-sign`; 5.27 by 0.3 by 5.5 m, 3 boxes): `cas-lane-sign-filled.png` `9b9a4f9032a4f96d2ba85e6bff11728ab8c6b0e6e0713ff21e9fcba4801a2e66`
- `ek_bk_st_ladr` (Smuggling Tunnel, Ladder; `smuggling-tunnel/ladder`; 0.68 by 0.06 by 2.6 m, 10 boxes): `tunnel-ladder.png` `df6219f7839f8be94f3b2e72c4cd8d90611f7a55910b827bf6b13b1a544e789e`

Checked in the client on 2026-12-15: each placeable by day from the front, the rear and the side beside a figure, in
five runs of four; the second run's captures came late and were looked at as kept; and on 2026-12-16 the lit ones by
night from the front, with the props of the section below. The lane sign is walked under between its posts and the
scanner arch between its own (review of PR 270, 2026-12-16: each had shut its whole footprint); neither was walked
through in the client. Not checked: use in an area.

## More props built of boxes in code (`srn_envprop`, `srn_2da`; 2026-12-15)

Seventeen of the 145 were generated instead on 2026-12-16, under the same model names and rows ("Furnishings
through Meshy" below); 128 stay built of boxes and are listed here.

145 more props of the operator's concept sheets join `srn_envprop` as placeables, each with a row appended to
`srn_2da/placeables.2da` and a blueprint offered through `srn_placeable`'s `placeablepalstd.itp` (models `ek_bk_*`).
They are the flat and boxy ones among the props no sheet had made yet (operator, 2026-12-15: "Yes, build the 150"),
sorted by looking at each prop's crop of its sheet: doors and dock doors, terminals and kiosks, banners, display
cases, lockers, cabinets, shelf units, booths, cases and the like. No existing row changes.

Origin: the shapes are original work, built in code by `tools/envkit/blocks.py` (`envkit built`,
`tools/envkit/sets/blocks-built.json`), as the twenty before them: each prop is a few boxes, stated on its front
elevation as the rectangles they cover and how deep they reach. No generated model goes into them. Their paint is
pulled out of pictures drawn on 2026-12-15 with OpenAI's image model through the Codex CLI, each a flat square-on
front elevation drawn from the prop's crop of its concept sheet. A face that looks forward takes its part of the front
elevation, one that looks back the same mirrored, one that looks sideways its part of the side elevation where there
is one, one that looks up its part of the top view where there is one; every other face is a plain blurred version of
its box's front. Roughness is one value and the relief map is
worked out from the colour. Nothing was sent to Meshy. Maps are 1024 pixels.

What the builds leave out or change: every edge is square, and what stands out of a face (handles, lamps, keypads,
monitors on a desk, frames) is paint on a flat box unless it has a box of its own; glass is painted, not see-through,
so a display case, a booth window or a glass door shows its drawn inside from the front and a mirrored one from
behind; a `-filled` picture is its drawing with the white inside the prop's outline (white paint, glass) made
off-white so it counts as the prop; an `-open` picture is its drawing with the white gaps between bars, mesh or
braces cut out (alpha 0, dark colour under them), and the prop is seen through there, front and back (the cell door,
the security shutter and the billboard's truss: user, 2026-12-17, "shouldn't in between the bars be transparent?";
they had stood on white panels, review of PR 270; and, of a look through all 144 for others on the user's word the
same day, the banner plinth, the shield rack, the track barrier, the privacy divider, the two green screens, the two
curtains and the sealed gate); a `-dark` picture has them painted dark instead (the drum rack, 0.8 m deep, and the
supply shelving, where a gap is shadow); the fourteen were seen in the client from the front and behind, the lit
ones by night too (fixtures r4d01, r4n00, r6a00, r6a01, r6b00, r6n01, r7a01, r7n00; the drum rack as it ships, dark, in r3d02: r4d01 shows a see-through trial of it that was dropped), and glass was left painted; the
two Street Doc curtains and the Coffin Hotel privacy divider are walked through and stand 2.7 m (user, 2026-12-17:
"curtain props need to be able to be walked through", "they should be at least 0.9 x troll height", for which they
were first made 2.5 m, then "go ahead and make them 1.1 x male troll height", 3.04 m, the Troll male standing
2.7627 m, then, a review of PR 270 finding those through the 2.8 m ceilings of the interiors, "drop them down to
2.7"): a `-tall27` picture is the `-open` one with its cloth and posts drawn out downwards between the rail and the
hem, the rings, pipe fittings and feet at their size, and the game set states the posts alone as what blocks a
walker (`blocks`); walkers crossed each in the client, the corner curtain through its front and its wing (fixtures
cza0, czb0, czc0, seen in r16v00); a rear face mirrors
the front, so lettering reads mirrored from behind; depths are set by the kind of prop, not measured from its sheet,
but for the cabinets below, and each prop takes the proportions of its drawing.

The cabinets (operator, 2026-12-16: "significant parts of the geometry are only painted on from one direction";
"redraw the cabinets in code"): fifty-one props that are a cabinet seen from all round (terminals, kiosks, coolers,
display cases, lockers, racks, shelf units, cabinets, cases, the trash bin, the bollard light and the warning barrier)
took two more drawings each on 2026-12-16, a square-on side elevation and a view from straight above, drawn by the
same model from the prop's sheet crop and its front elevation. Their ends and tops are painted from those, and each
one's depth is its side drawing's width against its height. The other props of this section are as first built, but for seventeen restated on 2026-12-16 after an audit of what
should go to Meshy (operator: "the rectangular enclosed reception desks actually look like better candidates for
procedural generation"; "many of these should be enclosed alcoves with room for chairs and npc's inside").

The eleven enclosed reception desks are alcoves 3 m deep: a counter 0.7 m deep in front, 2 m of clear floor, two end
walls, a back wall that carries the logo, and the roof over all (six boxes; the end walls stand where the drawing's
upper wall ends, and the back wall below counter height is painted plain: its part of the drawing is the counter). Only
the counter and the walls block (`blocks` in the game set), so chairs and characters can be placed inside, and the
right-hand end wall (as one faces the alcove) starts a metre behind the counter: a slot open to the roof that lets a
walker in (operator, 2026-12-16: "there needs to be a slot on the side of each to allow entrance"). A walker was sent
into each of the eleven in the client (operator, 2026-12-16: "send a walker through a slot in the client to test it";
`envkit check props --mode walk --target in=0,0`, fixtures b3w00 to b3w10): each set out three metres before the left
end of the counter, went round the alcove and in by the slot, and stopped on its target in the middle, ten to thirteen
metres' walk where the straight way through the counter is under five; no logged place lay in or across what the set
says blocks. Each took a side elevation and a view of its roof, drawn as the cabinets' were over an outline made from
its boxes, and laid out again in code to the 3 m depth (the end wall's panel repeated; `-alcove`); the plain rear is
that panel repeated along the length, so no logo reads mirrored from behind. Their lamps and screens glow on the faces
that carry the front elevation. The coffee table, the utility sink and the UCAS inspection table are built leg by leg (a
top, four legs, a shelf, what stands on them), and the floor scale and the sanitizer stand as a head, a post and a base;
a side drawing more than 3% off its prop's measures is resized across to them (`-fitted`). The map console, the floor
scale and the sanitizer stand got theirs later the same day (the Codex app's limit had run out) and were seen in the
client again (b3k00). The seventeen were seen by day in the client on 2026-12-16 (front, rear and side; all runs exit
0); the alcoves' sides are partly hidden in those captures by the next alcove's roof. A review of the batch on
2026-12-16 (operator: "Review all for defects and fix them"; every prop of the forty seen afresh in the client from the
front, the back and the side, by day and, the lit ones, by night) found that a prop of boxes with no rear elevation
shows its front mirrored behind: HORIZON read backwards behind its billboard, and the floor scale, the sanitizer stand
and the map console showed their screens on their backs, glowing. The front drawing of each of the 123 props that stood
free with no rear elevation was then looked at, and 41 bear lettering, a logo or a screen. Things with two faces show
their front again from behind, the front's picture stated as the rear elevation too (the doors and gates INT-1,
AMBULANCE BAY 01, S-1, CHK-03, U-01, BAY 2, LAB A-3, 3K-12 and ELEVATORS, the RESTRICTED AREA
barrier, the NABS site sign, the KE shield rack, the maintenance booth, the Horizon road case and display, the coat
check and the ON AIR window), or block by block where the boxes do not lie the same mirrored or are things of their own
(`"rear": "same"`: the Penrose banners, the six sector banners, which first showed each other's designs behind, the
cashier's and the UCAS guard booths). Equipment with a back has it painted as a plain panel in its casing's colour,
taken from its drawn sides or its front's rim (`"plain": "rear"`: the data, trade, lane-control, permit, fare, ticket
and pay terminals, the UPS, the data vault, the sample fridge, the pod bank, the magazine shelf, the evidence cabinet,
the Sioux wall sign, the PCC arm's cabinet, and the billboard's picture, the scale's head, the stand's head and the
console's top), and what glows on them is kept to the front. The billboard's lettering now glows with its picture and
its three floodlights glow and cast a light. `envkit built` names a prop it builds whose back is still its front
mirrored. On the two-faced props what glows off the middle of the front glows mirrored behind (fourteen props' lit boxes
stated for each face): about the prop's middle under a rear elevation, and about a box's own where it states
`"rear": "same"`. The cashier's booth had the second done as the first, so its roof beacon was dark along one end from
behind and its rear glow lay 5 cm off its lamps; its rear lit boxes were restated and its glow map made again on
2026-12-17 (review of PR 270), and it was seen by night from the front, the rear and the side (fixture r2n00). Seen close by night, seven props lit painted trim, pale wall or rust about their lamps as hard
rectangles, and their lit boxes were drawn in to the lamps off measured views (`envkit view --lit`): the maintenance
booth (the pale panel under its tube; its light moved up to the tube), the audio booth (the pale panel at the foot of
its window, the rusty top of its window frame), the elevator doors (the wall about their side lamps, the lintel; their
light moved to the tube), the coat check (the yellow frame of its sign and its counter's yellow edge), the service
bulkhead and the sealed checkpoint door (rust about their red lamps) and the service door (rust under its lamp).

By night (operator, 2026-12-15: "make the screens and lamps glow at night and the screens should be animated"): the
screens, lamps and indicator lights found on a prop's front elevation by their colour and brightness are its lit
boxes in `tools/envkit/sets/blocks-game.json`, each looked at over its drawing before it was written; a prop whose
lamp lights the ground round it (a door's or booth's lamp, the bollard light, the studio lights) states a cast light
there, and a screen, a sign or an indicator only glows. The props with a screen are listed in
`docs/placeables/screen-motion.json`, so the screen shader moves their light (`tilekit motion`).

Size and ground: a prop is as high as its boxes, which is less than its drawing where the drawing shows more than was
built (what stands on a desk, a faucet over a sink); the measures listed below are the drawing's. Thirty-seven props
first stood scaled up to their drawing's height, the utility sink 1.75 times, and were converted again at their
boxes' height (review of PR 270, 2026-12-16). The tunnel portal is walked under between its piers; the spike strip,
the trench cover and the drain grate are laid underfoot and walked across; the six wall-hung props (two hangings, the
reader panels, the wall monitor, the wall niche and the wall speaker) have an underside.

Checked in the client: each placeable by day from the front, the rear and the side beside a figure (2026-12-15 and
2026-12-16, four props a run), and each lit one by night from the front; some runs' first captures came late and
were looked at as kept. Not checked: a screen seen moving, the walk under the portal, the sign and the arch, the
Ambulance Bay door since its cast light was taken off, the props converted again after the review at night, and use
in an area.

The pictures, by sha256:

- `ek_bk_apdatate` (Apex Plasmids, Data Terminal; `apex-plasmids/data-terminal`; 0.86 by 0.43 by 1.5 m, 1 box): `apex-plasmids--data-terminal-filled.png` `3a6531bd71c2e32df6972eb637adbe656d7d244c0aa7078acdeaa5bc930151de`, made from `apex-plasmids--data-terminal.png` `604a090c91cebe2e58dca928c68783addf91d57bea9cdb635af26abccb5f17ff`; side `apex-plasmids--data-terminal-side.png` `fb07e94d0cace30fef134f2cf1158f9821d86bd351d84b43b4f1ad5b2943e2a7`; top `apex-plasmids--data-terminal-top.png` `0cc316160343f80cbc48c304d9784cfc27e1a52424e0dd0b84815869fad02933`
- `ek_bk_hareader` (Hub Access, Reader Panels; `hub-access/reader-panels`; 1.39 by 0.05 by 0.3 m, 4 boxes): `hub-access--reader-panels.png` `04c28bfdffe91370e8a33e08a488d0595b314412363ab557d6935d682ef9e40b`
- `ek_bk_kttradet` (Koshari Trading House, Trade Terminal; `koshari-trading-house/trade-terminal`; 0.81 by 0.41 by 1.4 m, 1 box): `koshari-trading-house--trade-terminal.png` `25af87cd2e655936de2e1a774536b4c896063b637bbcf423ad26bca2e0fe8275`; side `koshari-trading-house--trade-terminal-side.png` `4e35d60d7faa1cc0b6d347eb576de434e79aa3ddc3a8b9d77c1ceec3d27869b4`; top `koshari-trading-house--trade-terminal-top.png` `f1ddd04922b58373e9afc0997cee500e9f20acd9984ee4179e29fb91191465f6`
- `ek_bk_pccheckp` (PCC Customs, Checkpoint Terminal; `pcc-customs/checkpoint-terminal`; 0.85 by 0.36 by 1.4 m, 1 box): `pcc-customs--checkpoint-terminal.png` `c93ab86f81a4e8fbe406332541e08ca9d1cf8fa5cc12ba0682214c79b6bcab72`; side `pcc-customs--checkpoint-terminal-side.png` `657430eda590faaa199ed5373864e8727b81dbfef469b22d00a0530a7e2836e9`; top `pcc-customs--checkpoint-terminal-top.png` `b905d521e619a715dd561a30b43e604071567d6fc073fa1ba03f91034e6a2379`
- `ek_bk_pcpermit` (PCC Customs, Permit Kiosk; `pcc-customs/permit-kiosk`; 0.61 by 0.43 by 1.4 m, 2 boxes): `pcc-customs--permit-kiosk.png` `688a1aafc01ee0fef8f10bf5b6dd12f6bfca0e3fc2e07ee26e36cee601c66ddc`; side `pcc-customs--permit-kiosk-side.png` `3204a33f22499fa541a875ffc2279f20bad9229cf92326582423c58a1bc56dad`; top `pcc-customs--permit-kiosk-top.png` `06a6d8d7aa33eb9ed389725386aae5abfcc9da5976c9a2aefb9fc540faf07a52`
- `ek_bk_rsfarete` (RTG Station, Fare Terminal; `rtg-station/fare-terminal`; 0.39 by 0.38 by 1.4 m, 1 box): `rtg-station--fare-terminal.png` `276418009e88a635d6254c7063c317962a4450e05f1069f2dd55eb26e6def519`; side `rtg-station--fare-terminal-side.png` `b5a1f487aa864a3b16bdbbed5b0a4b14a36675e8ef6a0f032077d6048874d6dc`; top `rtg-station--fare-terminal-top.png` `4380f42d7b6d936af1197659f0d31e3af819281054e97a6c8fa3850e793870b0`
- `ek_bk_nsaudiob` (NABS Studio, Audio Booth; `nabs-studio/audio-booth`; 4.13 by 1.5 by 2.6 m, 1 box): `nabs-studio--audio-booth.png` `129f046d972a7c9e2bba22fc9d76fea0b3847596a0c54f4efa1b4e8f846cd359`; side `nabs-studio--audio-booth-side.png` `fbc33f86ad52ca17ddafbc50540723cda7bc8ab67221d1a77e93172309c843ff`
- `ek_bk_dfbanner` (Draco Foundation, Banner; `draco-foundation/banner`; 0.85 by 0.05 by 2.6 m, 1 box): `draco-foundation--banner.png` `f2c63998d6504f80f1420f8103fcca92785ceb60cf35080b9371bbbc02833b7a`
- `ek_bk_gcbanner` (Ghostwalker Compound, Banner Plinth; `ghostwalker-compound/banner-plinth`; 1.47 by 0.5 by 2.4 m, 1 box): `ghostwalker-compound--banner-plinth-open.png` `644fd195346c9fe97ac687ddf6fad768a916c8c753f9e873d1fcab2f87afcd67`, made from `ghostwalker-compound--banner-plinth.png` `2dae38c9ec4fc4cc37b6b94288b9c98383d63b88cda9a6a4b69757ff3e3358f8`
- `ek_bk_hasector` (Hub Access, Sector Banners; `hub-access/sector-banners`; 6.69 by 0.05 by 1.6 m, 6 boxes): `hub-access--sector-banners.png` `2714ad00f59d97597c92555cca44408363d3559b8695f592e8651f84cd723882`
- `ek_bk_kthangin` (Koshari Trading House, Hanging Banner; `koshari-trading-house/hanging-banner`; 1.14 by 0.4 by 2.2 m, 1 box): `koshari-trading-house--hanging-banner.png` `7bdde71ffe4cf9ff15911da4db6d621927e399fbc0d1f2a775b939cd51087d15`
- `ek_bk_plbanner` (Penrose Library, Banners; `penrose-library/banners`; 1.87 by 0.05 by 2.6 m, 4 boxes): `penrose-library--banners.png` `d35c519db2121089a83daf701f2497f230996bd1ede02584f02c324b4e8f36c5`
- `ek_bk_hsbillbo` (Horizon Studio, Billboard; `horizon-studio/billboard`; 10.12 by 1.5 by 5.0 m, 6 boxes): `horizon-studio--billboard-open.png` `97569303b5aba7a9b795a00708af59aafda8206c7ff18733b57125c594002fd3`, made from `horizon-studio--billboard.png` `7bc7c97c2110eb84f3f6eea9b26340a8e6824d4dbaed4006693ac4679ffc2c83`
- `ek_bk_ktbollar` (Koshari Trading House, Bollard Light; `koshari-trading-house/bollard-light`; 0.25 by 0.25 by 1.1 m, 1 box): `koshari-trading-house--bollard-light.png` `986981d01713830d91d7c66c4b9add63a1ea9ea7046cc18bac621cd7d4ed4cd9`; side `koshari-trading-house--bollard-light-side.png` `1a5c1a3a402035277aa5e7fc5e21c74cf8748e9cd323cc49a01827f276afb9ee`; top `koshari-trading-house--bollard-light-top.png` `682512011d1166db6a316ae7399609b92720fe6b0df36f4df2d6f2a2e6fae398`
- `ek_bk_escelldo` (Eagle Security, Cell Door; `eagle-security/cell-door`; 1.52 by 0.25 by 2.4 m, 1 box): `eagle-security--cell-door.png` `42a7fba44d7df1872b5b906c6555e8f84096f3b4ea8b91b27275a675afdcb8fc`
- `ek_bk_lscelldo` (Lone Star Precinct, Cell Door; `lone-star-precinct/cell-door`; 1.95 by 0.25 by 2.4 m, 1 box): `lone-star-precinct--cell-door-open.png` `88d9b1a9971ba5dc98f48674a8be628f59b10a709461e5ff56d4379af2b6c2b5`, made from `lone-star-precinct--cell-door-filled.png` `2f9e488715cb1e19ec001c5faa2f3128a981679299770c3a32bd605a6508809c`, itself from `lone-star-precinct--cell-door.png` `d90ba9522d46bd40ed1d41864efc697983b07cfa179a03f1b1d3134731022241`
- `ek_bk_sdcoffee` (Street Doc, Coffee Table; `street-doc/coffee-table`; 1.24 by 0.6 by 0.45 m, 6 boxes): `street-doc--coffee-table.png` `2653e591964b50964d5570165585ab5bdaec78614b3ce07c6aa0db6b54471391`; side `street-doc--coffee-table-side-fitted.png` `ba601dad2f34a87b51973022b364c76901ebb0f767a59d2d4ff5abeb25fb510c`, laid out from `street-doc--coffee-table-side.png` `addd09691d4088c7e2d1604ebe4c24c00bfa05043e72f4ca7f5896a74594fcbf`; top `street-doc--coffee-table-top.png` `9b3d7972a69564f2f984d81a1cd7bd63bfde7b7d4c811c299762c7d124436d8b`
- `ek_bk_acwarnin` (Aztechnology Compound, Warning Barrier; `aztechnology-compound/warning-barrier`; 1.37 by 0.56 by 1.3 m, 1 box): `aztechnology-compound--warning-barrier.png` `0f4f650cc17728d9038e44805dc5bfcc5f493ff1bd6069d7edb807c72affa2ff`; side `aztechnology-compound--warning-barrier-side.png` `e307df4690f48b22122a8a87514c9c56da409be25344ef21a0203dce23bf499e`; top `aztechnology-compound--warning-barrier-top.png` `5c3f25ec514311b598a5fa37f3c5112bc584b8d06f534c33a6537876f3bf1883`
- `ek_bk_sdcryoco` (Street Doc, Cryo Cooler; `street-doc/cryo-cooler`; 0.74 by 0.45 by 0.45 m, 1 box): `street-doc--cryo-cooler.png` `fa0d82fe653b9865f4181b924f1e465d4fff5e9434c57452a98a5d673f41d155`; side `street-doc--cryo-cooler-side.png` `f9be207f5a7167d6f27f6b0a509f325dd1a4f25ab6c924f2504aea7a14f89dd7`; top `street-doc--cryo-cooler-top.png` `6b614dffcf64dc930021726d7db1c8ef6d43b94263e3c0e1f3fc4035cf17e751`
- `ek_bk_rstrackb` (RTG Station, Track Barrier; `rtg-station/track-barrier`; 3.14 by 0.25 by 1.3 m, 4 boxes): `rtg-station--track-barrier-open.png` `921de3389bad928585bb81e987a185aed9ce3c1b8fd6983901d8d13ef92106eb`, made from `rtg-station--track-barrier.png` `34a8ca5f2457c7ac55ab7d5b0e564a67a2076d6940c040d507485b9f935fedc8`
- `ek_bk_cidispla` (Casquilho Imports, Display Cabinet; `casquilho-imports/display-cabinet`; 1.34 by 0.46 by 2.0 m, 1 box): `casquilho-imports--display-cabinet-filled.png` `fe84752877deb0cbede5a7a1a967f9ef54adcf7410785e61656c4bf85fd78a77`, made from `casquilho-imports--display-cabinet.png` `e2289b1c8564b754e27184e810ff0f9acb6a811bcbea1968fb3c0364c9e655b4`; side `casquilho-imports--display-cabinet-side.png` `a73d40f168f09d14defa221b5a3b385d151c2e81d9d9f1969db6fbfcb8d957ff`; top `casquilho-imports--display-cabinet-top.png` `a87dcdf560ff639072441c8bf39af44a74b48b4aba83273e0182a2fc8ee9cba6`
- `ek_bk_dfartifa` (Draco Foundation, Artifact Case; `draco-foundation/artifact-case`; 0.97 by 0.45 by 1.5 m, 1 box): `draco-foundation--artifact-case.png` `9e9fbb7dadcaedc1397ed1690d41f7e0fdc98f17f79fc16887a36081e3dc32f9`; side `draco-foundation--artifact-case-side.png` `6b7bf18148af291db4eb4cfca94f40bd871a33e9756d18853fae553c1110cb83`; top `draco-foundation--artifact-case-top.png` `bd5081245f6db1e407ab408f3060312bd2444fc834a7dc06ba2ad76ef9a1d4b4`
- `ek_bk_dfsmallc` (Draco Foundation, Small Cases; `draco-foundation/small-cases`; 1.53 by 0.45 by 1.5 m, 2 boxes): `draco-foundation--small-cases.png` `3d7fe7ca9f49a4f91160e27ba23d348cc77764f5f8901a2b66258dee0b7c8eae`; side `draco-foundation--small-cases-side.png` `46795f01d724583f57016c4333a75551de88bdc77fd0ee7fb3fe496d841800b4`; top `draco-foundation--small-cases-top.png` `2543a3371cb28f3e9d1db6c9597343267c7a6ea520f3ce990b448887986087fe`
- `ek_bk_hsdispla` (Horizon Studio, Display Plinth; `horizon-studio/display-plinth`; 1.31 by 0.51 by 1.5 m, 5 boxes): `horizon-studio--display-plinth.png` `da8ad9c150709b30b4889c8f28193e23df7734aa9994b11f9c5b67fc6815299c`; side `horizon-studio--display-plinth-side.png` `a1dda49064c8c43c2ee31aa41c714adad9ed79857b7485efd20dfc43bacc5439`; top `horizon-studio--display-plinth-top.png` `97920706bc47e6e5fd74fcf05c7a74eaf8472853a50f033e958370303ff57355`
- `ek_bk_pldispla` (Penrose Library, Display Case; `penrose-library/display-case`; 1.1 by 0.5 by 1.4 m, 1 box): `penrose-library--display-case.png` `b93b7492f6c8b4b647a5016156365049c25bc0fb2c06e274fe4eee81c8b22ada`; side `penrose-library--display-case-side.png` `1a2041c32067f2153bc51b3f9c86e15f03f61fd7674bb4897fbc0052edc27c8a`; top `penrose-library--display-case-top.png` `b5bcf0bae9bef98522f9bb7aef6c685435b2f161f998549c72d887903abbde36`
- `ek_bk_csgarage` (Chop Shop, Garage Door; `chop-shop/garage-door`; 5.09 by 0.4 by 3.2 m, 1 box): `chop-shop--garage-door.png` `1b13d6936747744fb76fd9946a732b9fb4d983654cc97adfcf33eefb91b78326`
- `ek_bk_cssecuri` (Chop Shop, Security Shutter; `chop-shop/security-shutter`; 3.87 by 0.4 by 2.6 m, 1 box): `chop-shop--security-shutter-open.png` `ca9992818e6127ce2af0e1e61d82ea507f834616b61cbfe89e31de53e3d97523`, made from `chop-shop--security-shutter-filled.png` `99a5034cccabc8d746197397c06a24ab0eb150383606f04c95aae932562d0429`, itself from `chop-shop--security-shutter.png` `fb21817f4b218c99e211708bf399ee2b7573ac21504402955e14764782b77639`
- `ek_bk_dsbaydoo` (DocWagon Station, Bay Door; `docwagon-station/bay-door`; 4.21 by 0.4 by 4.2 m, 1 box): `docwagon-station--bay-door.png` `cfc70f2aa6928de908d9eae071cab0494703e607e1588d99e785e0e53c4ac1a9`
- `ek_bk_gcservic` (GridGuide Center, Service Bay Door; `gridguide-center/service-bay-door`; 3.85 by 0.4 by 3.6 m, 2 boxes): `gridguide-center--service-bay-door.png` `1c98abad408bb35b03d1cad66edf39be542ab56322b1c79f8655dc57f1e456a6`
- `ek_bk_hablastg` (Hub Access, Blast Gate; `hub-access/blast-gate`; 5.62 by 0.4 by 4.5 m, 2 boxes): `hub-access--blast-gate.png` `1be1a93b5b7d6b6949f272acc0bc790bc320d612e6507e97285079a77c1d1836`
- `ek_bk_mfshutte` (Mesametric Facility, Shutter Door; `mesametric-facility/shutter-door`; 3.14 by 0.4 by 3.0 m, 2 boxes): `mesametric-facility--shutter-door.png` `d3735df71a370525bcedfb6872e51ea30d69fa92dc281810ba0fcecaa23943f4`
- `ek_bk_stsealed` (Smuggling Tunnel, Sealed Gate; `smuggling-tunnel/sealed-gate`; 4.2 by 0.4 by 3.2 m, 2 boxes): `smuggling-tunnel--sealed-gate-open.png` `cd36a02c089767f05dc142fb322f2ca51f0ab425fd3ed28dfc1b82b0cf2e86fc`, made from `smuggling-tunnel--sealed-gate.png` `5aab7eac514378980e06fbc47812c05b0283406205a3ca6b8d5be7d7add5ea81`
- `ek_bk_thhangar` (T-Bird Hangar, Hangar Door; `tbird-hangar/hangar-door`; 7.11 by 0.5 by 6.0 m, 1 box): `tbird-hangar--hangar-door-filled.png` `76d40242335a98f78b9841922e87fa82653b649b86bd1fa15a86c2f8c39ef52c`, made from `tbird-hangar--hangar-door.png` `e20d13edb668af7137714e669f813028ffbfaf8c25f0d347a20c2f0826cf1d0f`
- `ek_bk_uhbulkhe` (Utility Hub, Bulkhead Door; `utility-hub/bulkhead-door`; 7.0 by 0.5 by 4.2 m, 2 boxes): `utility-hub--bulkhead-door-filled.png` `efb3ffac1ef74c8a9c48832b6b34fefc03575abf22dba61d743abbd1be3818d3`, made from `utility-hub--bulkhead-door.png` `2ad9905cfd91cad60005e0992919d5be6edc4c437da919b2b2846574bca81fb9`
- `ek_bk_wtdockdo` (Wuxing Terminal, Dock Door; `wuxing-terminal/dock-door`; 4.48 by 0.4 by 4.2 m, 1 box): `wuxing-terminal--dock-door.png` `3f7e96acacff1857e4008692aa057d67253ca3b5b1bf59a6d0094f1f8fd901c5`
- `ek_bk_apcleanr` (Apex Plasmids, Cleanroom Airlock; `apex-plasmids/cleanroom-airlock`; 2.13 by 1.73 by 2.7 m, 3 boxes): `apex-plasmids--cleanroom-airlock.png` `234867dcd682d172e5236f59792d03455de75362cf2901d79b53c588f728ab12`; side `apex-plasmids--cleanroom-airlock-side.png` `2bc848ff48288e7a0dcc80830bccef4d6a91e41fea78d4a095651d2ef2da121e`
- `ek_bk_acairloc` (Aztechnology Compound, Airlock Door; `aztechnology-compound/airlock-door`; 2.93 by 0.4 by 2.9 m, 1 box): `aztechnology-compound--airlock-door.png` `42f1898b8c5ce4b2abd04a90d93efe8af2f17b23e568dd310aa32fc420baa999`
- `ek_bk_cisecure` (Casquilho Imports, Secure Door; `casquilho-imports/secure-door`; 1.42 by 0.25 by 2.5 m, 1 box): `casquilho-imports--secure-door.png` `13fcf0f4171aadddb31507779fa5bfad1121fc95dec0150a8a9870df3aa81a6a`
- `ek_bk_chhallwa` (Coffin Hotel, Hallway Door; `coffin-hotel/hallway-door`; 1.39 by 0.25 by 2.5 m, 1 box): `coffin-hotel--hallway-door.png` `36ce5036ce4553b4b30222ae92390faf04f6bbd93056f2ba9d151183ea48af9f`
- `ek_bk_chsafero` (Coffin Hotel, Safe Room Door; `coffin-hotel/safe-room-door`; 1.69 by 0.25 by 2.5 m, 1 box): `coffin-hotel--safe-room-door.png` `b2f456f24dcdedd873887cfc8c880591d8defb373e5638539d0e67774bb36bd9`
- `ek_bk_dfdragon` (Draco Foundation, Dragon Door; `draco-foundation/dragon-door`; 2.37 by 0.25 by 2.5 m, 1 box): `draco-foundation--dragon-door-filled.png` `ed0e766372eb6cacd368309d9e6dfee8c6076425704eb2e1841ba2f31473c12d`, made from `draco-foundation--dragon-door.png` `e25bbc5a9c85254168e319cfce49ca4b9bac5b4301d536022622b0cef1a5c195`
- `ek_bk_dfsteeld` (Draco Foundation, Steel Door; `draco-foundation/steel-door`; 1.73 by 0.25 by 2.5 m, 1 box): `draco-foundation--steel-door.png` `a53c3619d2eab9e386589d044d896331998363a047d4d94b44bac310e70705fb`
- `ek_bk_ecsecuri` (Evo Clinic, Security Door; `evo-clinic/security-door`; 2.12 by 0.25 by 2.5 m, 1 box): `evo-clinic--security-door.png` `6d5b7fe6bc01da89521ac29085491774cdbb6c8fe68cc7e78d46249eaa4ff098`
- `ek_bk_gcceremo` (Ghostwalker Compound, Ceremonial Door; `ghostwalker-compound/ceremonial-door`; 2.81 by 0.4 by 3.0 m, 1 box): `ghostwalker-compound--ceremonial-door.png` `45f904d09633409e81dc1f3c7f214ef30b35c544ad2afd0c778b5dce0feafb44`
- `ek_bk_ktsecure` (Koshari Trading House, Secure Door; `koshari-trading-house/secure-door`; 2.48 by 0.25 by 2.6 m, 1 box): `koshari-trading-house--secure-door.png` `cb890506f7fc15b8dea0edd6ff23b9fa459b18c6e140d60443f38b8271416d23`
- `ek_bk_mlairloc` (Mitsuhama Lab, Airlock Door; `mitsuhama-lab/airlock-door`; 2.84 by 0.4 by 2.8 m, 4 boxes): `mitsuhama-lab--airlock-door.png` `40a58f45f8891da61e034ad0c217cd514c1c621e7992003ff00a63dcdc216cf1`
- `ek_bk_plstaffd` (Penrose Library, Staff Door; `penrose-library/staff-door`; 1.2 by 0.25 by 2.5 m, 1 box): `penrose-library--staff-door-filled.png` `c5f3330a135f40f9d78dc5a1f749461b77578d8c5a4c033067a18127c8245dda`, made from `penrose-library--staff-door.png` `7f43b948d7b408038e31578721e7aebfceb75f8c14c05ce9967c0302be22e577`
- `ek_bk_mldroner` (Mitsuhama Lab, Drone Rack; `mitsuhama-lab/drone-rack`; 1.87 by 0.7 by 2.2 m, 3 boxes): `mitsuhama-lab--drone-rack.png` `beec10e426529b277ceed48b704e28423e099f0adebbd8bc379688adb20166e5`; side `mitsuhama-lab--drone-rack-side.png` `1f7eeb854fd622c60f403eb14072ead6d4e24abb01ad255e8edfd674b0ce96ac`; top `mitsuhama-lab--drone-rack-top.png` `2ef6747ddf08ecb1d71f635922112f11c27e51602da239a6126f677af49a4de1`
- `ek_bk_pgelevat` (Parking Garage, Elevator Door; `parking-garage/elevator-door`; 3.46 by 0.4 by 2.9 m, 1 box): `parking-garage--elevator-door-filled.png` `7602824df08eaf3bc6898df08eb0dd2d320b8be3c9708cc850b00796f2eb2280`, made from `parking-garage--elevator-door.png` `914101caca43aa16ab01f2061fb81e0a061a4f62470ba5ff61d92ecd5a4c88e8`
- `ek_bk_fcrecord` (Focused Consulting, Records Cabinet; `focused-consulting/records-cabinet`; 1.36 by 0.52 by 1.6 m, 1 box): `focused-consulting--records-cabinet.png` `97047f385946538a94d2d977510fef628df750179178254b29c334ba404587f4`; side `focused-consulting--records-cabinet-side.png` `12d5e3fa05f2e4f12a1d6e79635c0aa7570812e34ce73bc46080bbcaa898dad9`; top `focused-consulting--records-cabinet-top.png` `a9a01db589e4baac0b8ccdebc0d124b50583ec2f4c8912a37acbf90bf8539300`
- `ek_bk_sdfloors` (Street Doc, Floor Scale; `street-doc/floor-scale`; 0.58 by 0.4 by 1.2 m, 3 boxes): `street-doc--floor-scale.png` `dd624a66845406b9a41cd0bc17f352c3717ef128f25daec1d689ff12fe807934`; side `street-doc--floor-scale-side.png` `cf2975990d817ee56ffc32ced7ef4824c63f5b1f7904ed0717d367b781bea519`; top `street-doc--floor-scale-top-fitted.png` `f4deb7c0529ee33228c42d9cb91cb7a1400c3f3949bb485be201a600e8722a94`, laid out from `street-doc--floor-scale-top.png` `cbc61e7d647f617006a2ea72830918e17c53f4559408e8bdda39a3ec46959194`
- `ek_bk_apsample` (Apex Plasmids, Sample Freezer; `apex-plasmids/sample-freezer`; 1.27 by 0.6 by 1.9 m, 1 box): `apex-plasmids--sample-freezer-filled.png` `d63d9221c671ddeade4937c7fce7059429ab0f00035e948a6a139819ba5f485d`, made from `apex-plasmids--sample-freezer.png` `eee06e9f75c7faf4dde59f419089a8e1a6fa3654404fa344316687b38f5fc4ac`; side `apex-plasmids--sample-freezer-side.png` `e220749f8a9a85325eec58e4e372e2e68c09992b3208fdae92a2c8e3cfc06956`; top `apex-plasmids--sample-freezer-top.png` `e30aede6bdbde31adb819d83d84d4f646965cecda1732fd67c8f21b9fcf57565`
- `ek_bk_ccgarage` (CAS Checkpoint, Garage Bay; `cas-checkpoint/garage-bay`; 7.54 by 6.41 by 4.0 m, 3 boxes): `cas-checkpoint--garage-bay.png` `b1c12e35ddd1f4555075da9f454370de64e61865ed42068607903046c26b565d`; side `cas-checkpoint--garage-bay-side.png` `a83284d919d74ee26ecde8c700cd9358d1bcf24804603567dbeed3ac3c2132b1`
- `ek_bk_fcglassd` (Focused Consulting, Glass Door; `focused-consulting/glass-door`; 2.5 by 0.15 by 2.6 m, 1 box): `focused-consulting--glass-door.png` `2c812149269987c62a11a4cd5d0f9c84fc420fa99af9ec51d9fd81d396a17033`
- `ek_bk_plentran` (Penrose Library, Entrance Doors; `penrose-library/entrance-doors`; 2.49 by 0.15 by 2.6 m, 1 box): `penrose-library--entrance-doors-filled.png` `5e7bb2a98bda5edef77c70c9dd90224d2f79136caa6ef5f4ea28ff329a382693`, made from `penrose-library--entrance-doors.png` `55201574f3428b1c145630d09209ea637f2dd9e3368b82a81a535b92605ce2c1`
- `ek_bk_hsgreens` (Horizon Studio, Green Screen; `horizon-studio/green-screen`; 5.74 by 0.3 by 3.2 m, 1 box): `horizon-studio--green-screen-open.png` `6b7a6f2cfd5af0140e95f859b15858e603707ca0396922ed3a05ce35bbc61e47`, made from `horizon-studio--green-screen.png` `ce97829383d5040ebc46fa5e83671a30e95f388d7e31f2940ae2b187f6692649`
- `ek_bk_nsgreens` (NABS Studio, Green Screen; `nabs-studio/green-screen`; 3.0 by 0.3 by 2.8 m, 3 boxes): `nabs-studio--green-screen-open.png` `ed928b7295c60aa990db618bbf1d55b0f3185790106ab4ebdda89dcce10b375a`, made from `nabs-studio--green-screen.png` `bab1a152de9d72ac1e8859e881417840c94cfcbd2a5522a9d4a3f8333506b1f6`
- `ek_bk_ccinspec` (CAS Checkpoint, Inspection Booth; `cas-checkpoint/inspection-booth`; 2.9 by 2.29 by 2.9 m, 4 boxes): `cas-checkpoint--inspection-booth.png` `de8ca61d84cd3f07c5406bfa74c4e011d59b15dd773f8133ba1cb468d27bd155`; side `cas-checkpoint--inspection-booth-side.png` `f18f1e56c7c48e58c67547af7e29607c292bb3fdcb789d1949877a3d57dfe053`
- `ek_bk_ccsecuri` (CAS Checkpoint, Security Kiosk; `cas-checkpoint/security-kiosk`; 3.45 by 2.34 by 2.9 m, 2 boxes): `cas-checkpoint--security-kiosk.png` `6b9ce0c195724aeb1665d6f6907fd030be9a24a5b303a7064fd29b2e4d7741bd`; side `cas-checkpoint--security-kiosk-side.png` `dfedc0afb25cc6f2a8ea7ba4c1de929565159d066728ea80c1819b5055d63ea1`
- `ek_bk_haguardb` (Hub Access, Guard Booth; `hub-access/guard-booth`; 2.37 by 2.09 by 2.9 m, 2 boxes): `hub-access--guard-booth.png` `d3a6261c504c151561fc906e0863b32e2be7c819b931e1897053ea35dfbe90da`; side `hub-access--guard-booth-side.png` `a2b0f22cd047e2ea252c064da140713d1c358a4d1cbe577b1cf69a47518809bc`
- `ek_bk_haproces` (Hub Access, Processing Booth; `hub-access/processing-booth`; 5.12 by 2.75 by 2.9 m, 1 box): `hub-access--processing-booth.png` `d22d0a4b1c69f291aadf7e2d2ae576ee431860054129cccef8ded408a66dbf97`; side `hub-access--processing-booth-side.png` `42fe9a638d35c950c5838a26a30d4de48732874189d3c1fae9fc4b04bd4e9c08`
- `ek_bk_pgcashie` (Parking Garage, Cashier Booth; `parking-garage/cashier-booth`; 3.32 by 2.23 by 2.9 m, 4 boxes): `parking-garage--cashier-booth.png` `8b8571df4b563b765326d3176f9f0c50e768dc998392f79c5d2a734aa0d44bca`; side `parking-garage--cashier-booth-side.png` `0bc16e57d160c8e9535fbbc409707aed1625a3d59ff530e55e24e865d26284e9`
- `ek_bk_ssmainte` (Shiawase Substation, Maintenance Kiosk; `shiawase-substation/maintenance-kiosk`; 3.12 by 2.92 by 2.9 m, 3 boxes): `shiawase-substation--maintenance-kiosk.png` `b351f51c5489edd5ff1aab02088d9d7203b8b983a245fade8e47b9d9bfbf7e1b`; side `shiawase-substation--maintenance-kiosk-side.png` `1585fb6005eba0678f066b62ed65b8db560fa76a509c3fb176da6e9af6c8cba8`
- `ek_bk_ucguardb` (UCAS Checkpoint, Guard Booth; `ucas-checkpoint/guard-booth`; 2.38 by 2.35 by 2.9 m, 3 boxes): `ucas-checkpoint--guard-booth.png` `1890b5ad7306c4b28c1149e10eb333e121f2b6ba68ec2a81a558a00690eaa52d`; side `ucas-checkpoint--guard-booth-side.png` `87a49465c08dcfb4b2aa1624a17fa82f4077cdb8dd92eb604810043b589edc9e`
- `ek_bk_acbiohaz` (Aztechnology Compound, Biohazard Crate; `aztechnology-compound/biohazard-crate`; 1.06 by 0.9 by 0.9 m, 1 box): `aztechnology-compound--biohazard-crate.png` `943472d61d013af1d2cd513bc94cd24659ab9e117bc59a9a90765a90c10e44ee`; side `aztechnology-compound--biohazard-crate-side.png` `3cda92761bdc5351f816d20651a119eb3c322fc5d1a4bab25002669f36c1a400`; top `aztechnology-compound--biohazard-crate-top.png` `9a3748a5a5d154d6126ad70fc5ba3b0287b1ff39ff9fd6227e734556395d7509`
- `ek_bk_dfartif2` (Draco Foundation, Artifact Trunk; `draco-foundation/artifact-trunk`; 1.18 by 0.49 by 0.45 m, 1 box): `draco-foundation--artifact-trunk.png` `5dd0ba8ab827c3b888c6f9448528e0122e9032cca170fd86ba082737f0d3a9a5`; side `draco-foundation--artifact-trunk-side.png` `1dfda6d0dacd8023ddc9eb1c8fab2ee5e52695fd1f21b302e228c90a2442b606`; top `draco-foundation--artifact-trunk-top.png` `c006ce3a4f9507d7b38206d3625ac6861778d0476d6fac559fefdbcc8029ab48`
- `ek_bk_hsroadca` (Horizon Studio, Road Case; `horizon-studio/road-case`; 0.92 by 0.71 by 0.9 m, 6 boxes): `horizon-studio--road-case.png` `834e6947be2148408d75a2f098a27c9cc2be285267798b499a4a26dc6a39cdad`; side `horizon-studio--road-case-side.png` `12072cf6422748f41442fdf34f2af0146564e3f494db8842e8e9d0360ac6a74a`; top `horizon-studio--road-case-top.png` `c32d82f40842a2a0e13e43679b09683bfebeb8805e29b07495bbf206b916cc73`
- `ek_bk_apbiohaz` (Apex Plasmids, Biohazard Locker; `apex-plasmids/biohazard-locker`; 0.84 by 0.64 by 1.9 m, 1 box): `apex-plasmids--biohazard-locker.png` `e7c17cd2a721e8e65a8e8acfdf527eaf8607180cc8970a7b279bc86cd141296e`; side `apex-plasmids--biohazard-locker-side.png` `ef625cd812e2b6a40d6914896dc52bfd66967b52871c84db4a3d1d92b222356b`; top `apex-plasmids--biohazard-locker-top.png` `5cc293fe90304413890475eb1b3325ad14930c9f056b121132fdd9b9d2f513ce`
- `ek_bk_eseviden` (Eagle Security, Evidence Locker; `eagle-security/evidence-locker`; 1.55 by 0.59 by 2.0 m, 1 box): `eagle-security--evidence-locker.png` `e295c7ecfc2a4730dd945228056d02865b4574b63575b6aa72f64ada7502fa30`; side `eagle-security--evidence-locker-side.png` `bda7d919f25ccfa51915cd64851a041fc4e2632407fefe068d55efa783665d28`; top `eagle-security--evidence-locker-top.png` `d0a932974c27fc29b607d3c126525ccf3cc443006de341fa176cbb7c06740135`
- `ek_bk_ststashl` (Smuggling Tunnel, Stash Locker; `smuggling-tunnel/stash-locker`; 1.22 by 0.5 by 1.9 m, 1 box): `smuggling-tunnel--stash-locker.png` `0fc636fc0518a469c83dc82bf719f62ebf99ea6514336f381ba425365186c708`; side `smuggling-tunnel--stash-locker-side.png` `485fd1a1792f6941e732d5bc192dbb03d855823c9225b4fe59fd9a8c1b822e7a`; top `smuggling-tunnel--stash-locker-top.png` `3a1e86b351bbd2366a1bd54fe72b3adc52bef7ed19e1ef24ecf340e3620df29a`
- `ek_bk_zceviden` (ZDF Command, Evidence Locker; `zdf-command/evidence-locker`; 2.05 by 0.61 by 2.0 m, 1 box): `zdf-command--evidence-locker.png` `f88287265b91734d439af22c91ee3d0e63b970470b5ad6efe9c0435269b33546`; side `zdf-command--evidence-locker-side.png` `eea3922d61fdd5bf16fe12460f357b0a9daa6d30dcca228d630f8f00730f3db7`; top `zdf-command--evidence-locker-top.png` `528342f22a0a7bdd4ccbf23a16be15212d73242c071e723933e85acc5528b77c`
- `ek_bk_hamapcon` (Hub Access, Map Console; `hub-access/map-console`; 1.07 by 0.6 by 1.1 m, 2 boxes): `hub-access--map-console.png` `58f79992bbf7d6e32ceff3963bf11157819472fd21e396f86ad987b4e30bf28f`; side `hub-access--map-console-side-fitted.png` `1459802fb609f959c14f5a59d124bd80d8af8c92e074836f20d10f0bcaffa2c5`, laid out from `hub-access--map-console-side.png` `da57eaa7b485a0d43baadbfbe2c936ce6b0d43ac97f956cdc222ad88b4618919`; top `hub-access--map-console-top.png` `f712623af447ed8652e2d069dfd17c16aba83a92ca2a835d6b45840af9206d3e`
- `ek_bk_ccticket` (Chavez Casino, Ticket Kiosk; `chavez-casino/ticket-kiosk`; 0.94 by 0.45 by 1.7 m, 2 boxes): `chavez-casino--ticket-kiosk.png` `9ca1b79f87a403ae901717fa41e7b5297b0818e0ed0af487ba386ef051b9f083`; side `chavez-casino--ticket-kiosk-side.png` `40d0c544da620a2b186c4b9a55d723fa78f73591a26def0500767e82f1b7d96c`; top `chavez-casino--ticket-kiosk-top.png` `810cea61dd1330ad37f7e3a6709060633cc57a6fddcdf173a807c9d6b6493f1f`
- `ek_bk_pgpaykio` (Parking Garage, Pay Kiosk; `parking-garage/pay-kiosk`; 0.71 by 0.66 by 1.7 m, 1 box): `parking-garage--pay-kiosk.png` `40376013bbb91e1481aa5a0c0885c99a70a298dc01bd16b92a17e02539c0147e`; side `parking-garage--pay-kiosk-side.png` `50e890dba0133f1c4ec09bd79fe5328610b25da0f9af3600e29ef5f6adc082d5`; top `parking-garage--pay-kiosk-top.png` `099ac4b81bf88c8f1862aac5d6af8e99e280dd42f50c063c403f9f19d2072b66`
- `ek_bk_pgticket` (Parking Garage, Ticket Machine; `parking-garage/ticket-machine`; 0.86 by 0.5 by 1.7 m, 3 boxes): `parking-garage--ticket-machine.png` `3eead1df0c7f593585fb3f4556fe48e74e465f7c8a49570752efdf64aa0039f1`; side `parking-garage--ticket-machine-side.png` `3fd971b03e4d8d1062784ed14059035d2603331479e5c8b96faf6d6de8252f5d`; top `parking-garage--ticket-machine-top.png` `471465c297b594f588c52f8334ff5105be8f55fb721b710b1acc7e859c642e96`
- `ek_bk_nhbatter` (NeoNET Hub, Battery Cabinet; `neonet-hub/battery-cabinet`; 1.99 by 0.66 by 2.0 m, 1 box): `neonet-hub--battery-cabinet.png` `68838e13943fbfbe9224cd5165b025d8a01b92c42cb7bdbfa85c7987462613de`; side `neonet-hub--battery-cabinet-side.png` `7403671cb29b23dbbb5d97cee4ecda3b726167e8f19cdd7a80d1161001ac0ee4`; top `neonet-hub--battery-cabinet-top.png` `d36584b0dac8c05594bf83372660ccb012f5d99aa9b5c8cc24ad16ab928c603d`
- `ek_bk_nssitesi` (NABS Studio, Site Sign; `nabs-studio/site-sign`; 4.36 by 0.56 by 2.4 m, 2 boxes): `nabs-studio--site-sign.png` `58a4f5a7add5f1cf44f9a62e923f0d0d96550d2d2b237cda29cdba7f777f110e`; side `nabs-studio--site-sign-side.png` `ea73c369c06c369e6e30d4c90bd593b7dc9049afff0b493066b18b7acad6705d`; top `nabs-studio--site-sign-top.png` `19b9ab50dbd678019fccb661f992965a349f727a0490ce8e618b3245494c405e`
- `ek_bk_acrecept` (Aztechnology Compound, Reception Desk; `aztechnology-compound/reception-desk`; 3.34 by 3 by 2.8 m, 6 boxes): `aztechnology-compound--reception-desk.png` `5a045b09496bd5ff15bf86b9b24c1e9fab1876bc9ea1eeb300b5b61826af1b0f`; side `aztechnology-compound--reception-desk-side-alcove.png` `fe989b03d6d43c5d2283febad71851329f22d5fa4740d8b88dc93f9ffd0e74b8`, laid out from `aztechnology-compound--reception-desk-side.png` `e77c4bc4db125c495a27719c27dc803ce3652d91f1dc28f49b5eba2a74386bb0`; rear `aztechnology-compound--reception-desk-rear-alcove.png` `4f31ac0824441632ad8d38c8b9db268f8c596e5e99ee4b18d1ab4ca2fc28db3e`, laid out from `aztechnology-compound--reception-desk-side.png` `e77c4bc4db125c495a27719c27dc803ce3652d91f1dc28f49b5eba2a74386bb0`; top `aztechnology-compound--reception-desk-top-alcove.png` `d4b8c2e5dc7e0c8867a96db24ae6af6e04f95a0384abc6075b8ef562520e7bd1`, laid out from `aztechnology-compound--reception-desk-top.png` `9b98b92ffcfd34f6b07a70535a20a7e9994ffe5a42d585381da9262176d44a7a`
- `ek_bk_esrecept` (Eagle Security, Reception Desk; `eagle-security/reception-desk`; 5.67 by 3 by 2.8 m, 6 boxes): `eagle-security--reception-desk.png` `1220ae7cc52d4e80a34ecad71140b344515a7ef64c687ecef4292bd2958cd422`; side `eagle-security--reception-desk-side-alcove.png` `767e58ff748b61f0d22390ac8b03e891b2d8081d69d9be77eb935dd23a048d83`, laid out from `eagle-security--reception-desk-side.png` `5e2267d68ec466e8deccca1de581122e84920cfe412e88d736d613f5154841ab`; rear `eagle-security--reception-desk-rear-alcove.png` `e03fc2f11491ff8024293af03f157534821b210d189fabeb9c4ea62b2044f345`, laid out from `eagle-security--reception-desk-side.png` `5e2267d68ec466e8deccca1de581122e84920cfe412e88d736d613f5154841ab`; top `eagle-security--reception-desk-top-alcove.png` `e1653ed9aabd69da66c5e8c91509b77495ec4617362dccd2e699e72c2dfbced8`, laid out from `eagle-security--reception-desk-top.png` `8e31c5c41f57e6f60c1a0a18e5060d6920bfec4624f1a70c0ee5fcf1bea4ba19`
- `ek_bk_fcrecept` (Focused Consulting, Reception Desk; `focused-consulting/reception-desk`; 5.68 by 3 by 2.8 m, 6 boxes): `focused-consulting--reception-desk.png` `4a799751cc046a3a14a69c50fe1cd5ce7c7ee99fb4b6aaf76d397f1eb2814b7a`; side `focused-consulting--reception-desk-side-alcove.png` `d0acbe62d4209729d763e6e66a4ab86640bbc46b65712cf62f27a42523ae9a5a`, laid out from `focused-consulting--reception-desk-side.png` `4b3b084995ccb6b0579744d2d6463545194333038e50cb215480cb6c4c707f9c`; rear `focused-consulting--reception-desk-rear-alcove.png` `cc904b10f50c9fc8d20b986279dde31316dfeff89c856e30c9cfc1c6c6a078c2`, laid out from `focused-consulting--reception-desk-side.png` `4b3b084995ccb6b0579744d2d6463545194333038e50cb215480cb6c4c707f9c`; top `focused-consulting--reception-desk-top-alcove.png` `d2b10a5f5d8be14f43847ebeb2011c7743dde1a7d06d5cf264d8caabbd5774f5`, laid out from `focused-consulting--reception-desk-top.png` `23e537830ff511e0d2057d7efd3241d88334d42eb7bda40a2b20cd4ca926b021`
- `ek_bk_kerecept` (Knight Errant Post, Reception Desk; `knight-errant-post/reception-desk`; 5.79 by 3 by 2.8 m, 6 boxes): `knight-errant-post--reception-desk.png` `b2e61290ad00e3d0e359e69a8292c0e64fd9f61cda47f1b1cb21e252df7d0e91`; side `knight-errant-post--reception-desk-side-alcove.png` `d06cd29fe76933d742ea7565b8f37a2340f7bbde37cdd9ceebdcd601c8df85ad`, laid out from `knight-errant-post--reception-desk-side.png` `a9ed52ee26e5edb781eaf6f946ab7055a6abdcd31a89df351eeec2458ce222df`; rear `knight-errant-post--reception-desk-rear-alcove.png` `841b298ddb142306bccb2a5efb4fe4186b9b39246b7e6912b2966ced4c00bc55`, laid out from `knight-errant-post--reception-desk-side.png` `a9ed52ee26e5edb781eaf6f946ab7055a6abdcd31a89df351eeec2458ce222df`; top `knight-errant-post--reception-desk-top-alcove.png` `4ef3c3580f5b31e27a66697d4f29319822dc1d46de915b61d3154ea4ba82d59f`, laid out from `knight-errant-post--reception-desk-top.png` `733e39f3b8b16df98de9877712ecbab71f49ee7146a0406be5a95354f081b4c3`
- `ek_bk_lsrecept` (Lone Star Precinct, Reception Desk; `lone-star-precinct/reception-desk`; 5.77 by 3 by 2.8 m, 6 boxes): `lone-star-precinct--reception-desk.png` `b2709536fb47f46969419945c2e55156c19373b60cb2f64e944e3fa082939a10`; side `lone-star-precinct--reception-desk-side-alcove.png` `85f773e51513224e06cb159cd6aabd33d393b4b348e6a179f9a35851284c6db8`, laid out from `lone-star-precinct--reception-desk-side.png` `04d66182667949da609a882738fd720c4427f4bf37532e80c01e802df9bac561`; rear `lone-star-precinct--reception-desk-rear-alcove.png` `18c387793da86aa27f2b5113282b2f2dd6c56ebab3c815aa53b5cc7ed01123be`, laid out from `lone-star-precinct--reception-desk-side.png` `04d66182667949da609a882738fd720c4427f4bf37532e80c01e802df9bac561`; top `lone-star-precinct--reception-desk-top-alcove.png` `1a03e83b6accc7c61b566ab22ab5afaed3950125caa7a5c6fd005aa0d81ce12f`, laid out from `lone-star-precinct--reception-desk-top.png` `34a2bc6fbc99629cd81a293f7706f580dc8b86ca98a061cd4f9ac7a80ce9c641`
- `ek_bk_nsrecept` (NABS Studio, Reception Desk; `nabs-studio/reception-desk`; 5.52 by 3 by 2.8 m, 6 boxes): `nabs-studio--reception-desk.png` `e63f996de5f224f159680fbb10c8a289d7b2ae08166bee254d21aa237990a203`; side `nabs-studio--reception-desk-side-alcove.png` `ff9709564d5879d08e485a372a70e2bde57fa67937e5317056c5a1560a11d598`, laid out from `nabs-studio--reception-desk-side.png` `a98d68fb0ba1ced5d56feee257e8d77a529c60652241b371c3b33ba021f45fdf`; rear `nabs-studio--reception-desk-rear-alcove.png` `019063e4e9c996eaeee8ce1269e31ce282085624b3ea6bcd9dfd8ca0e3cb7d20`, laid out from `nabs-studio--reception-desk-side.png` `a98d68fb0ba1ced5d56feee257e8d77a529c60652241b371c3b33ba021f45fdf`; top `nabs-studio--reception-desk-top-alcove.png` `1a131f7e397ae7c02dad6cbc9dc315d9a2bbc7650d2815caa933a3a4217978bf`, laid out from `nabs-studio--reception-desk-top.png` `d664a34f16e678c9a86f79fb88a2a191d34abe499e0075cbf7e053171b6c800e`
- `ek_bk_pcpermi2` (PCC Customs, Permit Desk; `pcc-customs/permit-desk`; 5.65 by 3 by 2.8 m, 6 boxes): `pcc-customs--permit-desk.png` `be0c129602fa00634158b951aa916784431456c5d5ee7e32cd3df4914d2361dc`; side `pcc-customs--permit-desk-side-alcove.png` `c9b6f90ec378a4434b488a946371f89bf398979711bc8fea7552fe9c2d4cd0dc`, laid out from `pcc-customs--permit-desk-side.png` `75ab0b80cd9b0fdc8dcdd6a821b3e7296355e26ac603f44b091fc290e1e1dd6a`; rear `pcc-customs--permit-desk-rear-alcove.png` `7e961996b5d33e9c12d9780f4b270455439c62732b7b8745ea98cfaaece7b676`, laid out from `pcc-customs--permit-desk-side.png` `75ab0b80cd9b0fdc8dcdd6a821b3e7296355e26ac603f44b091fc290e1e1dd6a`; top `pcc-customs--permit-desk-top-alcove.png` `04e044459c127dd8822a002f077d5cda2a048ec0bfc8fb6947dca1cb2ef914eb`, laid out from `pcc-customs--permit-desk-top.png` `807f638d48f86babab559542980cec623ca5efcefd9cdab691decfed5aa160ee`
- `ek_bk_rnrecept` (Renraku Node, Reception Desk; `renraku-node/reception-desk`; 5.74 by 3 by 2.8 m, 6 boxes): `renraku-node--reception-desk.png` `fc35ed5669916abb69f319b86253d034fa20d5b3b829ad51768a7e3f5b42caf1`; side `renraku-node--reception-desk-side-alcove.png` `52ff740f1852e6261ada721da0014a11ed328f029d44bf3218aaf131c80d8528`, laid out from `renraku-node--reception-desk-side.png` `8ad59ed779bb9a558ead06c15b6a1265d233a8b8a5fac3c1c45b65c7058a74c3`; rear `renraku-node--reception-desk-rear-alcove.png` `119b11c287cc6835a3fbdcd6d6a50e19c2ff86dc524713330075618835c405bf`, laid out from `renraku-node--reception-desk-side.png` `8ad59ed779bb9a558ead06c15b6a1265d233a8b8a5fac3c1c45b65c7058a74c3`; top `renraku-node--reception-desk-top-alcove.png` `993b9e8c2c3a9cec08a8f3f4e9ad0db6331ec9e8463e4599cd76997b229f6876`, laid out from `renraku-node--reception-desk-top.png` `136e723f99c2d38865d7e0c3e02a0f7cf991b7dee4fd6b1d9996956678a5a73b`
- `ek_bk_scpermit` (Sioux Checkpoint, Permit Desk; `sioux-checkpoint/permit-desk`; 5.46 by 3 by 2.8 m, 6 boxes): `sioux-checkpoint--permit-desk.png` `6a713f3659d13f4683810dc905087ea8b9537b10d45c9f410f01bb410e6c684e`; side `sioux-checkpoint--permit-desk-side-alcove.png` `6a857376f6425e30400aca3b8713fc3beb4999c5b1e94471b13ebbfaa42aed0b`, laid out from `sioux-checkpoint--permit-desk-side.png` `c47b6a4c80e462f643258a91d04aa6a02bb0e6517cb0af7f4df4491ff5a0adf8`; rear `sioux-checkpoint--permit-desk-rear-alcove.png` `bfca18613dc306d69696b544b9c035ea626f479a5669ecfd2b39bb2052fcd3f8`, laid out from `sioux-checkpoint--permit-desk-side.png` `c47b6a4c80e462f643258a91d04aa6a02bb0e6517cb0af7f4df4491ff5a0adf8`; top `sioux-checkpoint--permit-desk-top-alcove.png` `617fe2519971d4b20947ea5fec8b2f96ff511e9c6876b9200342f7d65111442d`, laid out from `sioux-checkpoint--permit-desk-top.png` `53104d6e9216bcd7c80fdf68a4b156f5063401369cef5d1ee81f8e8257ee8bc7`
- `ek_bk_uccustom` (UCAS Checkpoint, Customs Desk; `ucas-checkpoint/customs-desk`; 5.49 by 3 by 2.8 m, 6 boxes): `ucas-checkpoint--customs-desk.png` `ca2cfc56b1ed2283d065a3c4aac01d1205c574c440311bc64a8a10a4b996d2d8`; side `ucas-checkpoint--customs-desk-side-alcove.png` `42861b393458260c76c5390699620bcb276f34fee25f5b7962e64d4bf6fbadef`, laid out from `ucas-checkpoint--customs-desk-side.png` `09b2c09ffa89409b53836e7340f5369e43335700fecd9388159825f6f2865ebd`; rear `ucas-checkpoint--customs-desk-rear-alcove.png` `4a851812e3fffea13834dbd8ccdd49cc511efcc7aade2212e04f12b6940cbe91`, laid out from `ucas-checkpoint--customs-desk-side.png` `09b2c09ffa89409b53836e7340f5369e43335700fecd9388159825f6f2865ebd`; top `ucas-checkpoint--customs-desk-top-alcove.png` `dd70f07823781eaa37a3a684e89d179ca13abbf553c0dd3be44ee7e5099eaefc`, laid out from `ucas-checkpoint--customs-desk-top.png` `0d5fed9ec5baca0a4eba570692923c551e461bc54f07147d218ba35a39db1821`
- `ek_bk_wtcustom` (Wuxing Terminal, Customs Desk; `wuxing-terminal/customs-desk`; 5.07 by 3 by 2.8 m, 6 boxes): `wuxing-terminal--customs-desk.png` `52812706a1cb559aba03353e78524c7f332c55dfe0fef31ff2ab3bd33436b9d4`; side `wuxing-terminal--customs-desk-side-alcove.png` `72a9023c9122ecf81af1ab3caed8bdd580ffaabce3f232a2d3bae141ef957876`, laid out from `wuxing-terminal--customs-desk-side.png` `920650c350938c1e3663eb713bcff706a940eadc535febc33a98a15681c0454e`; rear `wuxing-terminal--customs-desk-rear-alcove.png` `15b313c1800fef5a211c97953c3ca81d70ce2da405f5e3b8c798f21b100fbe6f`, laid out from `wuxing-terminal--customs-desk-side.png` `920650c350938c1e3663eb713bcff706a940eadc535febc33a98a15681c0454e`; top `wuxing-terminal--customs-desk-top-alcove.png` `ee9c41de28012abc81b494d8d8b493c3ce3ba1efbd001c5479064186488038bd`, laid out from `wuxing-terminal--customs-desk-top.png` `51546e70133a1e1516f519c779990b6ed4ddaa8f13361eb08a081975de8c7b69`
- `ek_bk_werestro` (Weekday Eclipse, Restroom Doors; `weekday-eclipse/restroom-doors`; 3.08 by 0.25 by 2.6 m, 2 boxes): `weekday-eclipse--restroom-doors.png` `d38717b6e61f718876b54093d95b280fd9236756f222d3185fdfc0add66cb6fa`
- `ek_bk_smsaniti` (Sports Medical, Sanitizer Stand; `sports-medical/sanitizer-stand`; 0.42 by 0.3 by 1.3 m, 3 boxes): `sports-medical--sanitizer-stand.png` `81235b8b9a66c1d268bce4da1e0a6e05e1e9a7e8efb94b7536d9546c2a4d8834`; side `sports-medical--sanitizer-stand-side.png` `511e4cbb023553c6770fff89ef261bf9680a5ce63a5c4c999912359c116b5699`; top `sports-medical--sanitizer-stand-top-fitted.png` `b1a55a93b02bcf8b75b3d34cdc3741a183e4f60a64b1efe49dc46da01c9ca007`, laid out from `sports-medical--sanitizer-stand-top.png` `6b78dae943e94070b185807f4dd4578c34fd4dd7425fa9b52c6f123953f40855`
- `ek_bk_rnserver` (Renraku Node, Server Racks; `renraku-node/server-racks`; 4.03 by 0.89 by 2.1 m, 1 box): `renraku-node--server-racks.png` `57bab0c4efc943e70ffa5bcb78ba6ecb83121bb8e7086b09e2a8998a2096e8ec`; side `renraku-node--server-racks-side.png` `61f4bc40ae6f1b705e06de8f1179ebd65d611aa8001191a56b0b292d86f82630`; top `renraku-node--server-racks-top.png` `142e2cbd6866e6b710eab21ff2856ab66164e9c2c94a28a4842ffcb229fc7b21`
- `ek_bk_wcserver` (Warpdrive Campus, Server Rack; `warpdrive-campus/server-rack`; 0.74 by 0.75 by 2.0 m, 1 box): `warpdrive-campus--server-rack.png` `d72f5ff1c7726c3c45b07eda8b574038165f16cf6e8d3927af715b2f801d8592`; side `warpdrive-campus--server-rack-side.png` `1f29eaec5aea9bae06d7882d49e03aeb596426b8837c22ea58b639b1b295a956`; top `warpdrive-campus--server-rack-top.png` `ab62e685c7ed5058245879be8e210c84f1d8fb47ac1decf020b78041e60b81f1`
- `ek_bk_cishelfu` (Casquilho Imports, Shelf Unit; `casquilho-imports/shelf-unit`; 1.26 by 0.42 by 1.8 m, 1 box): `casquilho-imports--shelf-unit.png` `04c8a80a66ee205da3cf59d58aae119b4b80fa6191baa30a68c07fb50e660961`; side `casquilho-imports--shelf-unit-side.png` `1b2c9326a8611931d5ba9eabf44cd9a32578f52d8ba2d231d79b14174af1b83c`; top `casquilho-imports--shelf-unit-top.png` `77d1017ef5a1e13f7a258ccc71ef66a0a31c3588c589b90381427c10d30c8cd0`
- `ek_bk_dfarchiv` (Draco Foundation, Archive Bookcase; `draco-foundation/archive-bookcase`; 2.94 by 0.5 by 2.2 m, 1 box): `draco-foundation--archive-bookcase.png` `9cd7b46700bb5675351e2b29b9a498428a27d119fa85a729bb6eca4d5a9b46f4`; side `draco-foundation--archive-bookcase-side.png` `95144bfe0694b628f5ebad721682c2935749026dfb31553a9fa02e773b537a26`; top `draco-foundation--archive-bookcase-top.png` `2634ca2add19ffc96b18c904a60acb30ab2cd5c9c01afd43efbe401f7f66648b`
- `ek_bk_gcarchiv` (Ghostwalker Compound, Archive Shelf; `ghostwalker-compound/archive-shelf`; 1.5 by 0.32 by 2.0 m, 1 box): `ghostwalker-compound--archive-shelf.png` `df348dec45c5eda58bd3c8d5b6ae48f31d2c9454071e046ae0ddfb87ce5a1790`; side `ghostwalker-compound--archive-shelf-side.png` `0939ddd4d17029c8edac54be37c323126678ce9d0afd6a305fafdb652d75adc0`; top `ghostwalker-compound--archive-shelf-top.png` `a229477c699474d43ca34c047c07d3594456594aaed07a35c3e66c1ab97887bc`
- `ek_bk_mfpartsr` (Mesametric Facility, Parts Rack; `mesametric-facility/parts-rack`; 1.76 by 0.63 by 2.0 m, 1 box): `mesametric-facility--parts-rack-filled.png` `2f5455c55e0ce5aba5e150fac825a2047024a5216786ac5a5a4e7530283eb10a`, made from `mesametric-facility--parts-rack.png` `d0e8b4eeda1f4c3a5c15b0040fde252243aab9227bb7acb43e8e81154ce90d8c`; side `mesametric-facility--parts-rack-side.png` `5f1e4f88debf74ee815d142121b42c2bafe1d4c6b5d3edded0545eb5fc2cee4e`; top `mesametric-facility--parts-rack-top.png` `2819d4ac3dc24d7420088a02950963e15e4eda29eea8005f116884cd0df31228`
- `ek_bk_plmagazi` (Penrose Library, Magazine Rack; `penrose-library/magazine-rack`; 2.28 by 0.42 by 1.5 m, 1 box): `penrose-library--magazine-rack.png` `b779b165593e52a4f557d1746ced3db30014e852eccd221f788e068072076f30`; side `penrose-library--magazine-rack-side.png` `c1b9f55d5e6a58194786a2c1f4a8f0837e8e66be5f6ef37c8a72f4f5cc33ed81`; top `penrose-library--magazine-rack-top.png` `060aa30fed511a82826b5930724e553870fa3b68212403e5c8cd8ebe1ebac0bb`
- `ek_bk_pltallbo` (Penrose Library, Tall Bookcase; `penrose-library/tall-bookcase`; 1.06 by 0.49 by 2.6 m, 1 box): `penrose-library--tall-bookcase.png` `8b86ceb5ba8edf1d81dd318f1aeca7b8b76e312ea689ddb0a2526d5bb93c0374`; side `penrose-library--tall-bookcase-side.png` `60d32f38b0afda7780c10f9567903a8b86e163ffc3e36af6806211d6d9883a93`; top `penrose-library--tall-bookcase-top.png` `265f6efcfee9b7ba39e3d583e6056cdac19f417c4f7eb108a588ab2a93b3c4c9`
- `ek_bk_plwidebo` (Penrose Library, Wide Bookcase; `penrose-library/wide-bookcase`; 2.0 by 0.51 by 2.0 m, 1 box): `penrose-library--wide-bookcase.png` `901ba2afe5806f3faebad00c8b084a50bcf7da5c1a08753efdc01e144d87693a`; side `penrose-library--wide-bookcase-side.png` `b34a7f9a36bfd60483cc1971dfb6637f622f52970271373f11179c05adc15408`; top `penrose-library--wide-bookcase-top.png` `fb2e7bb4e22cd190293f6a05d7a5b5d488165952542c1314ae5fd94a170dc779`
- `ek_bk_sdsupply` (Street Doc, Supply Shelving; `street-doc/supply-shelving`; 1.45 by 0.41 by 1.8 m, 1 box): `street-doc--supply-shelving-dark.png` `ce6e1e9350931e8dab3f2c054f743583a031b84b78f38bf1252e9e0745f1d75a`, made from `street-doc--supply-shelving-filled.png` `ad5339a6209bbfbb87045a83d86ec07ff60eac36c42687cb7d72253cf29e32bb`, itself from `street-doc--supply-shelving.png` `c6e8d6d0c350cd05cbaed1e788d71b0d6e7e455042f3bd42fd34303f67747e3a`; side `street-doc--supply-shelving-side.png` `5323840ff1b539f92c300608b2419f6cb4f2231d0364c42928035f9afa5669c3`; top `street-doc--supply-shelving-top.png` `64158ff68b47114d67d2cc6ae204de306cb8104ec391fd4388a55071222c5b34`
- `ek_bk_wrdrumra` (Water Reclamation, Drum Rack; `water-reclamation/drum-rack`; 2.25 by 0.8 by 2.4 m, 3 boxes): `water-reclamation--drum-rack-dark.png` `055761ac4a08b23616e0012a08bd0022b2e832055b85c68603725f13efdfdb56`, made from `water-reclamation--drum-rack.png` `b1fe1d1385ec47e0fc10644a1deaa3fe8ab0f96e2ba2b5e130a6caccc17ca2e1`; side `water-reclamation--drum-rack-side.png` `1189925b6114d1175cd722fc65b5148a5d70a7472083431e72a5af6d8b8d667b`; top `water-reclamation--drum-rack-top.png` `9b15472a7f816782f5e3925a506756a8859311f9fe375fce1b5127d737f51554`
- `ek_bk_keshield` (Knight Errant Post, Shield Rack; `knight-errant-post/shield-rack`; 1.61 by 0.39 by 1.6 m, 2 boxes): `knight-errant-post--shield-rack-open.png` `9ca7f474583641a50c8fdbf2e97ab1e08b524e28dff304d89220866912763948`, made from `knight-errant-post--shield-rack.png` `638de731d3c74e90f8b3f961c121dae530ec23fa4f569a238e7ee6c2ef2de32f`; side `knight-errant-post--shield-rack-side.png` `c823a3f4a17eb049ec61231361ca2afa0e260082a802a85dfa7f40605b3405c7`; top `knight-errant-post--shield-rack-top.png` `d8ed4cbc972d7feef73077c959579e2a67c4611aafa0956185997c3c28384d92`
- `ek_bk_wecoatch` (Weekday Eclipse, Coat Check; `weekday-eclipse/coat-check`; 4.22 by 1.11 by 2.6 m, 1 box): `weekday-eclipse--coat-check.png` `f52b472faef88c59761cc5a3e63ceace562bcee8d68ba44fe91b7d36d3bb2200`; side `weekday-eclipse--coat-check-side.png` `8c9065a80722bcb02c52d4e56161d751be113e0560fc0ae18639592e5cf7e91c`
- `ek_bk_pgskybri` (Parking Garage, Skybridge Segment; `parking-garage/skybridge-segment`; 6.82 by 2.79 by 3.2 m, 6 boxes): `parking-garage--skybridge-segment.png` `ce1b8b21b12c8a9cfc6800c3a134a83ec87a3120c904ba214695d0286a476c2e`; side `parking-garage--skybridge-segment-side.png` `812f1f2625f2ecdf390d1841b612ea8196dfe555db396a44e58a1e26a4a42a12`
- `ek_bk_haspikes` (Hub Access, Spike Strip; `hub-access/spike-strip`; 2.45 by 0.4 by 0.08 m, a slab): `hub-access--spike-strip.png` `69bc004f32850ab37340bfc0302791e37a9adffec46241b525694b90c27655ee`
- `ek_bk_acspecim` (Aztechnology Compound, Specimen Cabinet; `aztechnology-compound/specimen-cabinet`; 1.77 by 0.58 by 1.9 m, 2 boxes): `aztechnology-compound--specimen-cabinet.png` `2c4e6f4da9dbf47e4e95017d7e0eb439b043c69b01eb25306b2f90baeaa81174`; side `aztechnology-compound--specimen-cabinet-side.png` `744f6259ba11ca24ca8e273b1bcd785f22a114ce9b87fb1918079a6c079c988c`; top `aztechnology-compound--specimen-cabinet-top.png` `3ff8c41bf82ab0ec22a42bf4980d5c822743dde6a9b8400331dbfc1ff1a3bbcc`
- `ek_bk_cistashc` (Casquilho Imports, Stash Cabinet; `casquilho-imports/stash-cabinet`; 1.69 by 0.43 by 1.9 m, 1 box): `casquilho-imports--stash-cabinet.png` `b8bc303a66508c971d4a2e6928d0fc0cca11c5e2f5b446c1bd4cbae2f2c4cbf7`; side `casquilho-imports--stash-cabinet-side.png` `686d3622abd959dcd426368227169f3e2569eb0cd4b4c0809731bc538917fea5`; top `casquilho-imports--stash-cabinet-top.png` `fe584e1732e9b5b09ced8348dde234c05d6fe05173998f68c02528aae111b1dd`
- `ek_bk_dfcreden` (Draco Foundation, Credenza; `draco-foundation/credenza`; 1.41 by 0.46 by 0.7 m, 1 box): `draco-foundation--credenza.png` `5c199dac7c71451bddfafc9ff04e215c1db444eaa2d67109ed9d12b73544511f`; side `draco-foundation--credenza-side.png` `e7414efcf2dc3af144b7e94b73d35870466fb6fb524a10e4432563699f3e0174`; top `draco-foundation--credenza-top.png` `4be4d5edbda4db56faa2b5421adb23ff29e3ac97cfe7138d7b71cc4fc82cf686`
- `ek_bk_lseviden` (Lone Star Precinct, Evidence Cabinet; `lone-star-precinct/evidence-cabinet`; 1.72 by 0.52 by 2.0 m, 1 box): `lone-star-precinct--evidence-cabinet.png` `19ef792079fbb32a10aaced671467744200e3649fa46ef5107ea9fc37e4ee283`; side `lone-star-precinct--evidence-cabinet-side.png` `33ebaef95a22ff57f57138d4251b5834b881029e77bd5c0c89e69c05151cf2fb`; top `lone-star-precinct--evidence-cabinet-top.png` `b73bd5378faee50cfa07fabcfd61ed8ded50232bce8408c3d91fc3dc6efd0bca`
- `ek_bk_mlpartsc` (Mitsuhama Lab, Parts Cabinet; `mitsuhama-lab/parts-cabinet`; 1.83 by 0.46 by 1.9 m, 6 boxes): `mitsuhama-lab--parts-cabinet.png` `3499fda413294a68313656fd0a201362cd9c34786873cdd2b3af8dc9b99c00d0`; side `mitsuhama-lab--parts-cabinet-side.png` `e6c46816b144b5a380a39a5bc796f152b79cc2bf59bb411eb2393943ad1e67ce`; top `mitsuhama-lab--parts-cabinet-top.png` `95253baf44d58ec8884894502d4b66b91d3559729cd2955d3bb3d42a53a126f2`
- `ek_bk_sdcyberw` (Street Doc, Cyberware Storage; `street-doc/cyberware-storage`; 1.3 by 0.38 by 1.9 m, 1 box): `street-doc--cyberware-storage.png` `d17cd650e79c93fa20717bdb6b0d8ac5a34c58e28894dd3fe27bafa5b9277317`; side `street-doc--cyberware-storage-side.png` `9be2176b4f1bbbc27db8f88cdd8f69570eca849b19ea9d9a11babd92ada73170`; top `street-doc--cyberware-storage-top.png` `d0b58de4b75e3892868f7f803443da5c25aa3c1b401fd462080fdd1599a92b19`
- `ek_bk_sdmedic2` (Street Doc, Medical Cabinet; `street-doc/medical-cabinet`; 0.9 by 0.5 by 1.3 m, 1 box): `street-doc--medical-cabinet.png` `f76055d0a5da0987a8543dea6cab2d2ad112ba21cc6b83c541bd048bb2106f7b`; side `street-doc--medical-cabinet-side.png` `a9e05e43bd5b8e7a348482671a5c67b0bea4f1950e38f29cf1faaa66e9293335`; top `street-doc--medical-cabinet-top.png` `bb82b237b21047ce522f395ec7a6b45fd03b028c1da04fdea17d3cb2124f3370`
- `ek_bk_scwallsi` (Sioux Checkpoint, Wall Sign; `sioux-checkpoint/wall-sign`; 2.91 by 0.25 by 1.8 m, 3 boxes): `sioux-checkpoint--wall-sign.png` `b3e52fe040c18bfa03fac94e338ae3962e3f52b32b59cd0bb8b835e2ea763258`
- `ek_bk_sdtoolca` (Street Doc, Tool Cabinet; `street-doc/tool-cabinet`; 1.07 by 0.54 by 1.0 m, 6 boxes): `street-doc--tool-cabinet.png` `3d5649ff8bc42d816eab6f32b236c8cbe2facb4371458aaa65c23ebf9e53cf9b`; side `street-doc--tool-cabinet-side.png` `a2ef57595ed8003d633f47ecbfb640c183021af4b16788fb42d5341ba131c3b9`; top `street-doc--tool-cabinet-top.png` `5a28a0afc9bdd911ddc4e3a0758b9bedc78bc15c060c30934731e8a269e19e0e`
- `ek_bk_hatrashb` (Hub Access, Trash Bin; `hub-access/trash-bin`; 0.62 by 0.54 by 1.0 m, 1 box): `hub-access--trash-bin.png` `ee139f08b2a0df0febdea1f24a3d96cb66b54ffd2243d60dd146830761875e3e`; side `hub-access--trash-bin-side.png` `df9cfd43d56ff2ea93298e1a98ca33647652e695e0e17eb17b3677e7e458796f`; top `hub-access--trash-bin-top.png` `f2f624cbbc3e7a57ca9497167afb72b883f82957558aa15e2624fca4d39e4a67`
- `ek_bk_sstrench` (Shiawase Substation, Trench Cover; `shiawase-substation/trench-cover`; 3.69 by 1.2 by 0.06 m, a slab): `shiawase-substation--trench-cover.png` `8612334c50023b929dda1e56f720854d54a2b2a0eafd6cd6c920138425e120cc`
- `ek_bk_stdraing` (Smuggling Tunnel, Drain Grate; `smuggling-tunnel/drain-grate`; 0.6 by 0.6 by 0.06 m, a slab): `smuggling-tunnel--drain-grate.png` `39525ebd8e2872742e18918a1c4165822516d5f4029ce26bf8e1e8e18081dd98`
- `ek_bk_hatunnel` (Hub Access, Tunnel Portal; `hub-access/tunnel-portal`; 10.43 by 0.6 by 5.0 m, 3 boxes): `hub-access--tunnel-portal.png` `195debcc3cb7bb4fc44f99d651fdafc31bdf3a55a9257e10907833368aaec6c3`
- `ek_bk_sdutilit` (Street Doc, Utility Sink; `street-doc/utility-sink`; 0.76 by 0.5 by 0.95 m, 8 boxes): `street-doc--utility-sink-filled.png` `b6c70769b5a2c0598d4b55d8901d60ceb5ff5bc019720dcad986a370a0623264`, made from `street-doc--utility-sink.png` `1c415053e8fba88e7253616f268fe93e75bb546f88cfb1e40f524a5e8447b1e3`; side `street-doc--utility-sink-side-fitted.png` `cf17fa1cd93fdb68e190829c4bb5483f6a25353ac8bb0a886b0fb375a8d7a14b`, laid out from `street-doc--utility-sink-side.png` `823eb2558f711537656268ade33d042823e60e115dd5d2a6f90c513963310e3d`; top `street-doc--utility-sink-top.png` `8309af9e9ebaf5cf8501a45dd1ef90e1d402f78ad7050c79939b3d152772127c`
- `ek_bk_dfvaultc` (Draco Foundation, Vault Cabinet; `draco-foundation/vault-cabinet`; 0.99 by 0.75 by 1.0 m, 1 box): `draco-foundation--vault-cabinet.png` `2682cf44d3c52a632baba168a8400f3c9e0921b1e2632db4cfcaeba0da146790`; side `draco-foundation--vault-cabinet-side.png` `a109fac53667abcf52b342cc0f547bf7abc701d8e65b04370660740e599b58d2`; top `draco-foundation--vault-cabinet-top.png` `315d91b350886b221db581d8a5fb0a8e1f11e3d3514c23bef7796681134eb8eb`
- `ek_bk_nhdatava` (NeoNET Hub, Data Vault; `neonet-hub/data-vault`; 1.36 by 0.64 by 2.0 m, 1 box): `neonet-hub--data-vault.png` `2a0483dd4851fbfd6ef85e5acca549ff143e7cc48348abbef442963d983f22da`; side `neonet-hub--data-vault-side.png` `4f0f5c7045ea1e2090d442a0b1d3745134394ec453f657f92b5b3f34c9bd1505`; top `neonet-hub--data-vault-top.png` `caad4639619cf9817a0259bd167016523c16382c35572b26602853cdd90d058d`
- `ek_bk_lsvehicl` (Lone Star Precinct, Vehicle Gate; `lone-star-precinct/vehicle-gate`; 4.75 by 0.6 by 2.8 m, 3 boxes): `lone-star-precinct--vehicle-gate.png` `a07d72c41f8442987a82830f3c62bd156f240c8aadb665dd68c85b4b54713473`
- `ek_bk_sdwallmo` (Street Doc, Wall Monitor; `street-doc/wall-monitor`; 1.38 by 0.06 by 0.6 m, 1 box): `street-doc--wall-monitor.png` `c496d70bd8e3def1cd173fb097000e6d80c3431d42131ff90029c5c46cd114b9`
- `ek_bk_ciwallni` (Casquilho Imports, Wall Niche; `casquilho-imports/wall-niche`; 0.93 by 0.2 by 1.2 m, 1 box): `casquilho-imports--wall-niche.png` `97fe74496a1a180a1b02ade4654e153f36722bca6489737e5435e8bed70b16af`
- `ek_bk_hawallse` (Hub Access, Wall Segment; `hub-access/wall-segment`; 5.3 by 0.5 by 3.0 m, 2 boxes): `hub-access--wall-segment.png` `2e1c40a6f38fa74122bcc83b245d4ff2690bb422b420b3a89777bfbb0da351dc`
- `ek_bk_hawallsp` (Hub Access, Wall Speaker; `hub-access/wall-speaker`; 0.3 by 0.1 by 0.3 m, 1 box): `hub-access--wall-speaker.png` `d62d059742618f7414b344aefdf8b4ab24eb07355101af6da7560a4c93ae2550`
- `ek_bk_gcwardpa` (Ghostwalker Compound, Ward Panel; `ghostwalker-compound/ward-panel`; 2.61 by 0.5 by 2.4 m, 6 boxes): `ghostwalker-compound--ward-panel.png` `70c4c719bf10289a15cfdbd55b41bd9828b329acdb9696d0b5e1fe92030d3dd9`
- `ek_bk_ucinspec` (UCAS Checkpoint, Inspection Table; `ucas-checkpoint/inspection-table`; 1.72 by 0.8 by 0.9 m, 9 boxes): `ucas-checkpoint--inspection-table.png` `32e6d5e5fcd574756847ae2407016b2b3ca18861ceac7302831b672b794cca27`; side `ucas-checkpoint--inspection-table-side-fitted.png` `b64db3a18b3707dec300fafe0af5fac5271b8874cdeb67b3d57dc0feebda710e`, laid out from `ucas-checkpoint--inspection-table-side.png` `4e2fa00ee1fa93e7c483aac9badb0e4426f85cd61889e128f1bb72286c1cfce2`; top `ucas-checkpoint--inspection-table-top.png` `977979495a3fc007758f8c21d422d5e706fd47776d122337b5f4c5f459066a1a`

## Round, angled and piped props built in code (`srn_envprop`, `srn_2da`; 2026-12-21)

More props of the operator's concept sheets join `srn_envprop` as placeables, each with a row appended to
`srn_2da/placeables.2da` and a blueprint offered through `srn_placeable`'s `placeablepalstd.itp` (models `ek_bk_*`):
the first batch of those whose shape a few boxes could not give (operator, 2026-12-21: "Extend the builder", "Build
the first batch"). No existing row changes.

Origin: the shapes are original work, built in code by `tools/envkit/blocks.py` and `tools/envkit/shapes.py` (`envkit
built`, `tools/envkit/sets/blocks-built.json`): blocks cut to an outline, turned round an axis, or run as a pipe along
a stated path. No generated model goes into them. Their paint is pulled out of pictures drawn on 2026-12-21 with
OpenAI's image model through the Codex CLI, each a flat square-on elevation (front, and side or top where the prop is
seen from there) drawn from the prop's crop of its concept sheet. Roughness is one value and the relief map is worked
out from the colour. Nothing was sent to Meshy. Maps are 1024 pixels, 2048 for the checkpoint booth and the
filtration tanks.

Thirteen more (the list's second half) take their paint from pictures drawn on 2026-12-21 and 2026-12-22 on this
computer instead, by the local Qwen-Image 2.1 model on the shared ComfyUI, from the same crops, and doubled there
with RealESRGAN_x2plus (operator, 2026-12-21: "Can't you generate the needed images locally?"). Their maps are 1024
pixels.

- **Eagle Security, Checkpoint Booth**: eight-sided, with a hipped roof. Both ends show the front's windows and both
  sides the door; the glass is painted, not see-through. Its windows glow and it casts a light.
- **Water Reclamation, Filtration Tanks**: the lettering runs round each tank four times, so it reads from every side.
- **RTG Station, Turnstile Bank**: four cabinets set apart by hand to 1.05 m of clear lane (the drawing has them
  0.62 m apart), 4.34 m across in all. The arms reach part of the way over, so each lane is walked through: a walker
  stopped in the middle of two of them in the client (fixture shpwalk2). Both ends show the arrow and the reader.
- **Smuggling Tunnel, Pipe Bundle**: three pipes, with their couplings, on two posts.
- **Casquilho Imports, Ceramic Pots** and **Koshari Trading House, Ceramic Vessels**: three pots each, turned from
  their own outlines and set apart by hand. An open pot's dark mouth is painted on a closed top.
- **Ghostwalker Compound, Brazier**: a low heap of charcoal stands in the bowl, with a flame on it; it casts a light.
- **Centennial Airport, Fuel Tank**: a tank with domed ends, strapped to an open cradle.
- **Street Doc, Gas Cylinder Rack**: two cylinders in a rail of bent tube.
- **ZDF Command, Map Table**: the map and the corner strips glow.
- **Wuxing Terminal, Drone Pad**: 0.15 m high and laid underfoot, so characters walk over it. Its lamps glow.
- **Olympics Complex, Event Tent**: closed on all four sides, 4 m square; nobody walks in. The dark lines the drawing
  had along the roof's ridges are painted out to grey.
- **Denver Nexus, Legacy Console** and **Terminal Kiosk**: screens glow; both backs are plain.
- **Renraku Node, Cable Conduit**: five cables round a bend, 1.97 m high, to stand against a wall.
- **PCC Customs, Holding Barrier**: the same face front and rear.
- **Union Station, Crowd Barrier**: every bar is a tube, so the gaps are open.

Seen in the client from the front, behind and one side by day (fixtures shpday1 to shpday5), the lit ones by night
(shpnight1 to shpnight3; the brazier's flame and light in shpday2). The map table, the console, the kiosk and the
holding barrier were built again with their corners' shading corrected (review, 2026-12-22) and seen by day (shpday6).
The screens of the map table, the console and the kiosk move (`docs/placeables/screen-motion.json`; review, 2026-12-22).
Not checked: use in an area.

## Arches, neon and cyberware tubes built in code (`srn_envprop`, `srn_2da`; 2026-12-22)

Sixteen more props of the operator's concept sheets join `srn_envprop` as placeables, each with a row appended to
`srn_2da/placeables.2da` and a blueprint offered through `srn_placeable`'s `placeablepalstd.itp` (models `ek_bk_*`;
operator, 2026-12-22: "build the next batch once it's merged"). No existing row changes.

Origin: the shapes are original work, built in code as the batch of 2026-12-21 is (`envkit built`,
`tools/envkit/sets/blocks-built.json`). Their paint is pulled out of flat square-on pictures drawn on 2026-12-22 on
this computer by the local Qwen-Image 2.1 model on the shared ComfyUI, from each prop's crop of its concept sheet.
These drawings were not redrawn at twice the size: they are used at the 1024 pixels they were drawn at. Nothing was
sent to Meshy. Maps are 1024 pixels.

- **Street Doc, Cyberware Tubes**: three round glass cases, lit from floor and ceiling, with an arm, an eye over a
  spine and a leg in them, all solid (operator, 2026-12-22: "these are supposed to be 3d objects inside glass tube
  cases. also the arm doesn't look right": the drawing's arm had a hand at each end). The limbs are turned and bent
  shapes that take the drawing's metal, at life size beside a figure of 1.8 m (operator, 2026-12-22: "The cyberware
  parts are too big"); the eye, 6 cm across to be seen, and the spine's shape are made in code. The glass is a node of
  its own (`glass`, `tube`). It casts a white light.
- **Chavez Casino, Amusement Arch** and **Draco Foundation, Stone Arch**: open, walked through; only the posts block.
  The amusement arch's bulbs and star glow and it casts a light; its top view is made in code.
- **Chavez Casino, Neon Pylon** and **Velvet Stanchions**: the pylon has the same face front and rear, glows and casts
  a light; the stanchions' rope is a tube on its own curve.
- **Weekday Eclipse, Street Light**: 4.2 m high; its lamp glows and casts a light. Walked under past its banner.
- **Horizon Studio, Holo Podium**: the picture stands over the pedestal on nothing, glows, moves
  (`docs/placeables/screen-motion.json`) and casts a light.
- **Hub Access, Warning Beacon**: the red glass glows and casts no light; the sheet's wire cage is left out and its
  top view is made in code in the drawing's own colours.
- **Penrose Library, Drum Table**: the brushed brass top is made in code in the drawing's own colour.
- **Denver Nexus, Pressure Tank**, **Draco Foundation, Vase** (its mouth is a dark closed top) and **Focused
  Consulting, Document Cart**.
- **Weekday Eclipse, DJ Console**: the desk's front is drawn; its screens, decks, mixer, top and open shelves behind
  are painted in code. Both screens and the decks glow, the screens move, and it casts a light.
- **Denver Nexus, Tape Drive**: its reels stand out of the bay; the lamps glow. The back is plain.
- **Water Reclamation, Pipe Manifold**: one bent pipe over three pumps, the gaps open; the sheet's hand wheels and
  gauge are left out.
- **Smuggling Tunnel, Tunnel Wall**: a curved lining with three ribs, open towards the front; only its foot blocks.

Seen in the client on 2026-12-22 from the front, behind and one side by day (fixtures b2daya, b2dayb and b2dayc) and
the tubes, the street light, the podium and the beacon by night (b2niga). The last four were seen by day (b2dayd) and
the console, the tape drive and the amusement arch and pylon by night (b2nigb; the console once more in b2nigc). Eight of them (the
tubes, both arches, the street light, the stanchions, the beacon, the cart and the console) were then mended, their
paint without the drawing's white ground at its edges, and seen again by day
(b3daya, b3dayb), the tubes, the beacon and the amusement arch by night as well (b3nig). The tubes, the street light and the podium
had their lights and glass set anew after the day run and were seen so in the night run. Not checked: the street
light's lamp itself (over the camera's view; the ground under it is lit), the podium's and the console's pictures seen
moving, and use in an area.

## Gates, canopies, control walls and signs built in code (`srn_envprop`, `srn_2da`; 2026-12-23)

Seventeen more props of the operator's concept sheets join `srn_envprop` as placeables, each with a row appended to
`srn_2da/placeables.2da` and a blueprint offered through `srn_placeable`'s `placeablepalstd.itp` (models `ek_bk_*`;
operator, 2026-12-22: "build the next batch once it's merged"). No existing row changes.

Origin: the shapes are original work, built in code as the batch of 2026-12-21 is (`envkit built`,
`tools/envkit/sets/blocks-built.json`). Their paint is pulled out of flat square-on pictures drawn on 2026-12-22 on
this computer by the local Qwen-Image 2.1 model on the shared ComfyUI, from each prop's crop of its concept sheet, at
the 1024 pixels they were drawn at. Plain backs, sides, treads and both canopies' roofs are painted in code. Nothing was
sent to Meshy. Maps are 1024 pixels.

- **GridGuide Center, Highway Sign**: a gantry over two lanes, 4.25 m clear under its lane signals; its posts are drawn
  shorter and lengthened from their own paint. The signals and lamps glow and it casts a light. Driven and walked under.
- **RTG Station, Platform Canopy** and **PCC Customs, Solar Canopy**: walked under; only the posts block. Their lamps
  glow and cast a light.
- **CAS Checkpoint, Cargo X-Ray Gate**: 4.2 m clear, its console beside it with a moving screen. The drawing's label was
  no word: it reads CARGO X-RAY, set in code.
- **CAS Checkpoint, Turnstiles**: three full-height rotors under one roof; the bars are tubes and the gaps open. It blocks.
- **Chop Shop, Vehicle Lift**: two posts with two arms each; the stickers read as nothing, as drawn.
- **Penrose Library, Study Carrels** (the sheet's chairs are left out: the packs have chairs) and **Book Cart**, its books
  as high as each is drawn.
- **NABS Studio, Anchor Desk** and **Video Wall**: the sheet's one drawing as two props, to be set apart by the builder.
  The wall's map moves.
- **GridGuide Center, Traffic Control Wall**: screens over a desk with eight monitors, all moving; the sheet's chairs are
  left out.
- **T-Bird Hangar, Boarding Stairs**: twelve steps to a deck at 2.9 m. Not climbed: it blocks.
- **Chavez Casino, Cashier Cage** and **Casino Sign**, **Weekday Eclipse, Neon Wall Sign**: the signs hang at 2.6 m.
- **Centennial Airport, Apron Lamp**: two lit lanterns on a post, casting a light.
- **Water Reclamation, Catwalk Segment**: its deck stands at 3.3 m, 2.9 m clear below, its legs drawn shorter and
  lengthened. Walked under, not on.

Seen in the client on 2026-12-22 and 2026-12-23 from the front, behind and one side by day, all seventeen (fixtures
c4daya to c4daye), and by night the lit ones but the solar canopy (c4niga to c4nigd). After
its day run the video wall got grey sides and a grey back, and it, the highway sign and the traffic wall a white light;
the first two were seen so by night only. After its first night run the Weekday Eclipse sign was mended so that its
whole lettering glows, and seen again by night. Both hanging signs then got an underside, and the turnstiles' lamps a back
of their own, and were seen so by night. Not checked: the screens seen moving, the tops of the highway sign, the
signs and the stairs (over the camera's view), and use in an area.

Mended after the review of 2026-12-23: the cashier cage's neon, the anchor desk's strips, the casino sign's lettering and
the apron lamp's lanterns light whole and light nothing beside them; the platform canopy's bracket holes are dark, not
white; the apron lamp's post has its own paint between the lanterns; the traffic wall's back is closed.
Seen so in the client by night (the first four, c5nig) and by day (the canopy, the lamp and the wall, c5day). The tops of
the lamp and of the casino sign are over the camera's view and were seen in renders alone.

## Arches, canopies, rooftop machines and stands built in code (`srn_envprop`, `srn_2da`; 2026-12-23)

Seventeen more props of the operator's concept sheets join `srn_envprop` as placeables, each with a row appended to
`srn_2da/placeables.2da` and a blueprint offered through `srn_placeable`'s `placeablepalstd.itp` (models `ek_bk_*`;
operator, 2026-12-23: "merge when green and start the next batch"). No existing row changes.

Origin: the shapes are original work, built in code as the batch of 2026-12-21 is (`envkit built`,
`tools/envkit/sets/blocks-built.json`). Their paint is pulled out of flat square-on pictures drawn on 2026-12-23 on
this computer by the local Qwen-Image 2.1 model on the shared ComfyUI, from each prop's crop of its concept sheet, at
the 1024 pixels they were drawn at. Plain backs, sides, tops and hazard stripes are painted in code. Nothing was sent to
Meshy. Maps are 1024 pixels.

- **Aztechnology Compound** and **Mitsuhama Lab, Rooftop Exhaust**, **Hargreaves Clinic, Air Scrubber**, **NeoNET Hub** and
  **Renraku Node, Cooling Unit**, **Aztechnology Compound, Generator** and **Shiawase Substation, Transformer Bank**: plant
  for roofs and yards. The scrubber's lamp band and the NeoNET sign glow.
- **UCAS Checkpoint, Pedestrian Screening**: a row of turnstiles, a bar across each lane, under a sign. It blocks, as the
  other turnstiles do; it glows and casts a light.
- **PCC Customs, Scanner Arch** (2.2 m clear): walked under between its two feet; it glows and casts a light.
- **Wuxing Terminal, Cargo Scanner**: a roller bed through an arch, its console beside it. It blocks.
- **UCAS Checkpoint, Lane Gantry** (3.8 m clear) and **Hub Access, Lane Canopy** (2.7 m clear under its signals): driven
  and walked under. The gantry casts a light.
- **NeoNET Hub, Glass Turnstile**: two cabinets with two violet glass wings shut between them. It blocks.
- **DocWagon Station, Triage Desk**: a counter before a logo wall under one roof, casting a light. The staff's space
  between counter and wall is entered from either end.
- **Olympics Complex, Concession Stand**: bears no Olympic mark. It casts a light.
- **T-Bird Hangar, Hidden Crate Cache**: the hatch stands on the ground as a low kerb with its lid open, and one crate is
  set out beside it.
- **Aztechnology Compound, Dead Surveillance Console**: its screens are dead on the sheet and do not glow; the sheet's
  chair is left out.

Seen in the client on 2026-12-23 from the front, behind and one side by day, all seventeen but the pedestrian screening's
front and back (fixtures c6daa to c6dae), and by night the lit ones, that prop's front and back among them (c6nia to
c6nic). After those runs the lane canopy's signals were hung clear of its beam, which hid their upper half, and the
concession stand's lettering was painted dark red on its lit board, on which it had washed out, and its window's light
dimmed; both were seen so by night (c6nid). Not checked: the cargo scanner's screen seen moving, and use in an area.

A review of the pull request (2026-12-23) mended four props after those looks. The scanner arch was one solid block, its
opening being under the 2.2 m the converter takes for head height: it is built 6% larger. The pedestrian screening no
longer claims to be walked under. The triage desk blocks at its counter and its wall alone, its lamp panel raised over head
height. The cargo scanner's green strips stand still and its blue screen alone moves (`blue` in
`docs/placeables/screen-motion.json`, a third mode of `srn_screenp_fs.shd`). The arch and
the desk were seen again by night (c7rva); walking through them was not tried. A second look lit the arch's two corner
tubes and its control panel's screen and lamp, which had stayed dark, and it was seen so by night (c7rvc).

## Floating parts of eight props joined (`srn_envprop`; 2026-12-24)

The check for parts that hang in the air, new with the baggage carts' correction, was run over every prop built in code
(operator, 2026-12-24: "Check them") and named fourteen. Eight had parts joined to nothing and were built again from the
same drawings, under their own rows: the arms of the three barriers (`ek_bk_cas_arm`, `ek_bk_gg_arm`, `ek_bk_pcc_arm`)
stood 5 to 9 cm off their cabinets, the stone bench's seat (`ek_bk_kt_bench`) 2.5 cm over its legs, the solar canopy's
lamps (`ek_bk_pccsolar`) and the stage light rig's (`ek_bk_welights`) under what holds them, the pipe bundle's two large
pipes (`ek_bk_stpipebu`) behind their brackets, and the lift's sign (`ek_bk_rtlift`) before its glass, now on a bar.
Five hang on purpose and say so (reader panels, sponsor banners, a hologram, an orb, cyberware in glass tubes), and the
road sign gantry was named wrongly. Seen in the client the same day from the front, behind and one side, all eight
(fixtures c12b and c12c); the lift stood in the way of the canopy's side view.

## Dragon statuette through Meshy, from a description (`srn_envprop`, `srn_2da`; 2026-12-24)

One more prop of the operator's concept sheets joins `srn_envprop` as a placeable, with a row appended to
`srn_2da/placeables.2da` and a blueprint offered through `srn_placeable`'s `placeablepalstd.itp`. No existing row changes.
It is made by Meshy from words, not from a picture (operator, 2026-12-24: "raise the cap and submit the 2 that need
meshy", then "use text to model for these two instead of image to model"): text to 3D, smart topology
(`meshy-t3-preview`), textured, 20 credits, on the operator's paid plan. The concept sheet
`46_draco_foundation_denver_hub_office.png` told what to describe and was not sent.

- `ek_bk_dfstatue` (row 23436; Draco Foundation, Dragon Statuette; `draco-foundation/dragon-statuette`; 0.6 m high; key
  `draco-dragon-statuette-t1`, 10000 triangles asked for; dark), described as:

  > A small desk statuette of an eastern dragon in aged gold bronze, sitting upright on its haunches with straight
  > front legs on a stepped gold plinth, on a plain dark wood block base with a small blank brass plate. Scaled
  > body, head turned forward with a half open mouth, short thick swept back horns and mane tufts held close to the
  > head, a thick tail that curls up behind it in an S shape. No wings. Every part is thick and joined solidly, no
  > thin whiskers, no long thin horns. Worn polished metal with dark patina in the scales, realistic game asset, no
  > text.

The other of the two, the Centennial Airport's cargo tiltwing (`centennial-cargo-tiltwing-t1`, 20 credits), came back as
a propeller aeroplane with its engines halfway along the wings, and is not used.

Seen in the client the same day by day beside a figure, from the front, behind and one side (fixture c12d). Not checked:
the statuette standing on a desk.

## Offices, stage gear and airport carts built in code (`srn_envprop`, `srn_2da`; 2026-12-24)

Seventeen more props of the operator's concept sheets join `srn_envprop` as placeables, each with a row appended to
`srn_2da/placeables.2da` and a blueprint offered through `srn_placeable`'s `placeablepalstd.itp` (models `ek_bk_*`;
operator, 2026-12-23: "Start next batch"). No existing row changes. They are the last of the seventy props kept for Meshy
that code builds as well; each was compared with the props the packs hold first.

Origin: the shapes are original work, built in code as the batch of 2026-12-21 is (`envkit built`,
`tools/envkit/sets/blocks-built.json`). The paint of eight comes in part out of flat square-on pictures drawn on
2026-12-23 on this computer by the local Qwen-Image 2.1 model on the shared ComfyUI, from each prop's crop of its concept
sheet, at the 1024 pixels they were drawn at: the money counter's casing, the welder cart, the welding bench's cabinet and
case, the rooftop unit's housing, the ground power unit, the baggage carts' loads, the baggage scanner's housing and the
studio camera's body. The rest, and every screen, banknote, cloth, wood and metal, is painted in code. The banknotes are
invented ones: the drawing's showed a real note and is not used. Nothing was sent to Meshy. Maps are 1024 pixels.

- **Focused Consulting, Negotiation Table**: eight chairs, a wall screen that glows and moves, a lit ring in the table.
- **Focused Consulting, Workstations**: four desks back to back; screens glow and move, strip lamps cast a light.
- **Penrose Library, Reading Table**: eight chairs and three lamps, which cast a light.
- **Horizon Studio, Lamp Rig** and **Studio Camera**; **T-Bird Hangar, Landing Light Mast** (6.4 m); the lamps cast light.
- **Olympics Complex, Broadcast Platform**: bears no Olympic mark, but a plain peak and a transmitter's arcs. Its
  floodlights cast a light; its ladder cannot be climbed.
- **Spiritech, Rooftop Unit with Orb**: the caged orb and the chimneys' rims glow, and it casts a violet light.
- **Warpdrive Campus, Comms Mast** (8.1 m): its beacon glows.
- **Union Station, Baggage Scanner**: a belt through a real tunnel hung with strips; its desk's screens glow and move.
- **Centennial Airport, Ground Power Unit** and **Baggage Carts**; **Chop Shop, Welder Cart**; **MesaMetric Facility,
  Welding Bench**; **Chavez Casino, Money Counter**, which stands on a table; **Street Doc, Hospital Bed** and **IV Stand**.

Seen in the client on 2026-12-24 from the front, behind and one side by day, all seventeen (fixtures c10a2 to c10e), and by
night the thirteen lit ones (c10na to c10nd). Not checked: the comms mast's top with its beacon and the broadcast
platform's lamps from the front, which stood above the picture; the screens seen moving; and use in an area.
A review the same day found parts of four that hung in the air: the studio camera's handle, the broadcast platform's
floodlights, the baggage carts' decks and the comms mast's beacon and antennas. They were joined to what holds them and
looked at again in the client by day (fixture c11b); the mast's top stood above the picture and was seen in renders only.

## Casino games, towers and yard machines built in code (`srn_envprop`, `srn_2da`; 2026-12-23)

Sixteen more props of the operator's concept sheets join `srn_envprop` as placeables, each with a row appended to
`srn_2da/placeables.2da` and a blueprint offered through `srn_placeable`'s `placeablepalstd.itp` (models `ek_bk_*`;
operator, 2026-12-23: "do your recommendations for the next batch"). No existing row changes. They are those of the
seventy props kept for Meshy that code builds as well; each was compared with the props the packs hold first.

Origin: the shapes are original work, built in code as the batch of 2026-12-21 is (`envkit built`,
`tools/envkit/sets/blocks-built.json`). The paint of eleven comes in part out of flat square-on pictures drawn on
2026-12-23 on this computer by the local Qwen-Image 2.1 model on the shared ComfyUI, from each prop's crop of its concept
sheet, at the 1024 pixels they were drawn at: the slot machines, both casino tables, both towers, the sensor cluster, the
cargo loader, the luggage cart's cases, the pump and its control box, the cryo case and the vitals machine. The rest,
and every pipe, felt, roof, deck, wood and metal, is painted in code. Nothing was sent to Meshy. Maps are 1024 pixels.

- **Weekday Eclipse, Stage Light Rig**: its lamps, its strip and its cloth glow and it casts a magenta light.
- **Chavez Casino, Slot Machines**: three with their stools; signs and screens glow and move.
- **Chavez Casino, Roulette Table** and **Card Table** (with five chairs).
- **CAS Checkpoint, Guard Tower** (8.5 m): its windows and red lamp glow; it cannot be entered. It blocks at its shaft
  alone, so one walks under its balcony.
- **Olympics Complex, Watch Tower** (6.1 m): bears no Olympic mark; the ladder cannot be climbed, and it blocks between
  its legs, where its braces stand.
- **GridGuide Center, Sensor Cluster**: the camera's red lens glows.
- **Centennial Airport, Cargo Loader**, raised; its beacon glows. It does not move.
- **Utility Hub, Pump Unit**: its gauge glows.
- **Evo Clinic, Cryo Case**: unbranded; five vials stand as objects in its lit chamber behind glass, and it casts a light.
- **Street Doc, Vitals Machine**: its screens glow and move.
- **DocWagon Station, Stretcher Rack**, **Union Station, Luggage Cart**, **Sports Medical, Treadmill** (its screen glows
  and moves), **Draco Foundation, Armillary Sphere** and **Penrose Library, Orbit Sculpture**.

Seen in the client on 2026-12-23 from the front, behind and one side by day, all sixteen (fixtures c9a to c9d), and by
night the nine lit ones (c9na, c9nb, c9nc); the Olympics Complex banners of the batch before were seen hanging in the
last. The pump and the cryo case, whose lights first took in a highlight and a corner beside them, were changed
and seen again by night (c9ne); so were the treadmill, whose back had glowed, and the light rig, whose lamps had lit
the cloth's top (c9nf). Not checked: walking up to the guard tower, the screens seen moving, the watch tower and the
sensor cluster's tops from close by, and use in an area.

## Tents, cages, stairs and cable runs built in code (`srn_envprop`, `srn_2da`; 2026-12-23)

Thirteen more props of the operator's concept sheets join `srn_envprop` as placeables, each with a row appended to
`srn_2da/placeables.2da` and a blueprint offered through `srn_placeable`'s `placeablepalstd.itp` (models `ek_bk_*`;
operator, 2026-12-23: "start the next batch", "make sure we aren't repeating props"). No existing row changes. Each was
compared with the props and stock placeables the packs hold; what repeated one was left out.

Origin: the shapes are original work, built in code as the batch of 2026-12-21 is (`envkit built`,
`tools/envkit/sets/blocks-built.json`). Their paint is pulled out of flat square-on pictures drawn on 2026-12-23 on
this computer by the local Qwen-Image 2.1 model on the shared ComfyUI, from each prop's crop of its concept sheet, at
the 1024 pixels they were drawn at. Plain backs, sides, tops, stairs, rails, hazard stripes and the elevator's sign are
painted in code. Nothing was sent to Meshy. Maps are 1024 pixels.

- **T-Bird Hangar, Bulk Fuel Tank** and **Loading Ramp**: the ramp blocks; it cannot be walked up.
- **Mitsuhama Lab, Safety Cage**: its mesh is seen through.
- **Union Station, Sentry Box**.
- **Olympics Complex, Ares Vendor Tent** (2.2 m clear): it blocks at the counter and the two rear posts alone, so the
  staff stand behind the counter. The till's screen glows and moves.
- **Olympics Complex, Information Kiosk**: glazed; its signs and its map, a still panel, glow and it casts a light.
- **Olympics Complex, Banner Barrier** and **Sponsor Banners**: bear no Olympic mark. The banners
  hang 2.2 m up, on a wall or a line, and are walked under.
- **NeoNET Hub, Cable Run**: its blue and violet cables glow.
- **Smuggling Tunnel, Cable Rack**: seen through between its shelves.
- **RTG Station, Elevator and Stairs**: glazed; its sign and door lamps glow and it casts a light. The stairs block.
- **Street Doc, Doctor's Stool**.
- **Utility Hub, Open Ladder Hatch**: stands on the ground as a low kerb with its lid open; its lamp casts a light.

Seen in the client on 2026-12-23 from the front, behind and one side by day, all thirteen (fixtures c8a to c8d), and by
night the five lit ones (c8na, c8nb). The kiosk's signs were lit whole after the first night look, in which their
letters alone glowed, grey in a dark ring; they were seen so by night (c8nb). Not checked: the till's screen seen
moving, and use in an area.

## Machines, vehicles and medical equipment through Meshy (`srn_envprop`, `srn_2da`; 2026-12-22)

Sixteen props whose shapes the code builders cannot hold: vehicles, a digger, a robot arm, a drone, medical chairs, beds
and scanners, a stripped car, a stone idol, a lectern with its open book and a ruined sign. The operator chose them
from the catalog's props not made by any other route (operator, 2026-12-22: "send them", "send the eleven").

Each was generated by Meshy image-to-3D from its one reference of 2048 pixels or more through the pinned `meshy-cli`
on 2026-12-22, at the triangles its sheet's plan states (`tools/envkit/sets/<sheet>-meshy.json`; attribution:
[Meshy](https://www.meshy.ai/); paid plan, as the Stuffer Shack tile group's entry). The references were drawn alone
from the concept sheets by `envkit reference` (the local image model on the shared ComfyUI). 320 credits, 20 a prop;
the shared ledger stands at 4,325 of its cap of 4,335. The models came back with about twice the triangles asked for.
The game set is `tools/envkit/sets/machines-game.json`. Sizes are stated from what such things measure and looked at
beside a figure in the client.

The comms array's dishes came back torn, the big one with a hole round its feed: a clean bowl made in code is laid over
each (`built`, `dish`; `convert.bowl`), in the pale colour of the model's own picture.

By night seven glow: the screens of the scanner, the trauma cart, the exam bed, the treatment chair, the tug and the
drone's camera, the lamps over the bed and the chair, the chair's base strips, the tug's beacon and headlights, the
truck's roof beacons and the drone's red lamps. None casts a light. The screens of six move
(`docs/placeables/screen-motion.json`).

Checked in the client on 2026-12-22 by day from the front, the rear and the side beside a figure (`envkit check
props`; the treatment chair's rear by night only), and the seven lit ones by night. Not checked: a screen seen moving,
and use in an area.

The models, by the sha256 of their references:

- `ek_bk_csengine` (row 23324; Chop Shop, Engine Hoist; `chop-shop/engine-hoist`; 2.1 m high; key `chopshop-engine-hoist-a1`, 10000 triangles asked for; dark): reference `engine-hoist-s101-b0.png` `749cd4cec5a33f6ad9e11086a5b4285bf8c342754395d7d5d4f57ca197f8766e`, sent enlarged as `8992bfa22b3bd92c96f52f9d3853a41b2af0fd97f067268f6aa576c742a657a6`
- `ek_bk_csstripp` (row 23325; Chop Shop, Stripped Car; `chop-shop/stripped-chassis`; 1.6 m high; key `chopshop-stripped-chassis-a1`, 12000 triangles asked for; dark): reference `stripped-chassis-s101-b0.png` `127c5b4ebc55b31abd3daca5dd3351d0b67d0432e89b2e705ab1d69ce1fb65a5`, sent enlarged as `022e7b21e60bbdaf7554304e88d24514dfa85ad1e646e49b61ba3d4b96514a92`
- `ek_bk_dwtrauma` (row 23326; DocWagon Station, Trauma Cart; `docwagon-station/trauma-cart`; 1.75 m high; key `docwagon-trauma-cart-a1`, 10000 triangles asked for; glows): reference `trauma-cart-s102-b0.png` `757239cc61a332cc096561799d6104aa7d40c801a86df13287c9d9d6417a1c6d`, sent enlarged as `db9214ad175ab7d48b8d38012e41c18dafbfd97f05551d3c1c2856f879a496d6`
- `ek_bk_hctreatm` (row 23327; Hargreaves Clinic, Treatment Chair; `hargreaves-clinic/treatment-chair`; 2.2 m high; key `hargreaves-treatment-chair-a1`, 10000 triangles asked for; glows): reference `treatment-chair-s101-b0.png` `66aeef7588b8c137a8260c558fd0fda081ab36644f40eee16d77b44672a1b429`, sent enlarged as `4eef2f7a885855963f242aa36ba532562d6a88f01cde5902e4b4f21947993b77`
- `ek_bk_hcwheelc` (row 23328; Hargreaves Clinic, Wheelchair; `hargreaves-clinic/wheelchair`; 1.25 m high; key `hargreaves-wheelchair-a1`, 10000 triangles asked for; dark): reference `wheelchair-s101-b0.png` `ed87cb82d5bafa298f25e54dd4cc62fbaa15892fdc2785d3a27c8d471a7becef`, sent enlarged as `dd44f8976f331641cdacf1ae943becd39a3a0846e8a58397a7194317b3960ce6`
- `ek_bk_mfworkdr` (row 23329; Mesametric Facility, Work Drone; `mesametric-facility/work-drone`; 3.2 m high; key `mesametric-work-drone-a1`, 12000 triangles asked for; dark): reference `work-drone-s101-b0.png` `7d226ceb1e4f762e7899d29eca560ae7645accb17ebe5688b80ea71397829b88`, sent enlarged as `6346952ae5c4a47312239b37de9951ae8ef8adf9a23b0b32de075eeb667394e4`
- `ek_bk_mfutilit` (row 23330; Mesametric Facility, Utility Truck; `mesametric-facility/utility-truck`; 2.9 m high; key `mesametric-utility-truck-a1`, 12000 triangles asked for; glows): reference `utility-truck-s101-b0.png` `c9ea29a1ec9d68262b220eee7142e011809d35e7a1c33ff5a2a3ab5dbf99f6b7`, sent enlarged as `f7bced033931461cc42514d9b68a7a0c41fd32a75e032d356ca5fa364c347b2d`
- `ek_bk_thservic` (row 23331; T-Bird Hangar, Service Tug; `tbird-hangar/service-tug`; 1.9 m high; key `tbird-service-tug-a1`, 10000 triangles asked for; glows): reference `service-tug-s101-b0.png` `1a62c1bda2f425a77ebc31d175a777cba78d71820eacfac8c96fdf537e875ec8`, sent enlarged as `6de9e7fa9a556d403c310c8ca2f44fd84e177bcada14a4a15462484fa97290a0`
- `ek_bk_mlrobota` (row 23332; Mitsuhama Lab, Robot Arm; `mitsuhama-lab/robot-arm`; 2.5 m high; key `mitsuhama-robot-arm-a1`, 10000 triangles asked for; dark): reference `robot-arm-s101-b0.png` `0536fa5d910dc239a2b8d49ef2aef13f764dd9e560bd550ec26b030ee78da005`, sent enlarged as `758be16187554f14e7baffcb6c28afc2fa8da76a3d37ee418d79579c04413601`
- `ek_bk_ocsecuri` (row 23333; Olympics Complex, Security Drone; `olympics-complex/security-drone`; 0.6 m high, hung 2.2 m up and walked under; key `olympics-security-drone-a1`, 6000 triangles asked for; glows): reference `security-drone-s104-b0.png` `c393b170164f07214b85f4a341de9c0002592f47244be17a236cf2034a0cef38`, sent enlarged as `7631f0d33ab3138ad95827cba8e2595b1b782fbf3a03cd8dedca6c2c72c35ca8`
- `ek_bk_ecexambe` (row 23334; Evo Clinic, Exam Bed; `evo-clinic/exam-bed`; 2.2 m high; key `evo-exam-bed-a1`, 10000 triangles asked for; glows): reference `exam-bed-s104-b0.png` `992372178ab434be5596f8505a706d3fb7a1a27063edee65e1414c198ad619a4`, sent enlarged as `c7fd13623fe0a8a9f52af0f8720a0332da4fe70401ddc8f8927e8c50970f4c6f`
- `ek_bk_cistatue` (row 23335; Casquilho Imports, Stone Idol; `casquilho-imports/statue-pedestal`; 2.0 m high; key `casquilho-statue-pedestal-a1`, 8000 triangles asked for; dark): reference `statue-pedestal-s101-b0.png` `266fd2d7599f0394a2d8a60dc188d1f21e959cc5b57aeef868c9b4f1310f1b4d`, sent enlarged as `9fed0b050d0907fe6ae6980c859122baaa2d314bc1cba56b154c1b2717880e84`
- `ek_bk_gwarcane` (row 23336; Ghostwalker Compound, Arcane Lectern; `ghostwalker-compound/arcane-lectern`; 1.3 m high; key `ghostwalker-arcane-lectern-a1`, 6000 triangles asked for; dark): reference `arcane-lectern-s101-b0.png` `1ee7f4f2cf869478e695393a10fa48d84c4d1a90a1ee0a84f6fae674f2e7b1f4`, sent enlarged as `2d0f952907590697960f670c0d835fc88fa3db521fa249037f23cf0518654351`
- `ek_bk_acruined` (row 23337; Aztechnology Compound, Ruined Sign; `aztechnology-compound/ruined-sign`; 2.2 m high; key `aztech-ruined-sign-a1`, 8000 triangles asked for; dark): reference `ruined-sign-s101-b0.png` `ce70eacd1c4da666652524f10f543fa554620ec03c7b32bf3445a19aa9f567f5`, sent enlarged as `84fde2661541f2d93cbb64f7ec9aec3c53c5efe77fd81b58dd923048d4f8aed4`
- `ek_bk_rncommsa` (row 23338; Renraku Node, Comms Array; `renraku-node/comms-array`; 5.0 m high; key `renraku-comms-array-a1`, 12000 triangles asked for; dark): reference `comms-array-s101-b0.png` `0cefd33e90fe89b39b3f2d830204aa9dec86a1194d857ceb4e567f1199b08d8d`, sent enlarged as `a89fc407ae9d95382f924b769f054834949c02217077c68a423660181ff88670`
- `ek_bk_apmedsca` (row 23339; Apex Plasmids, Medical Scanner; `apex-plasmids/med-scanner`; 2.2 m high; key `apex-med-scanner-a1`, 8000 triangles asked for; glows): reference `med-scanner-s101-b0.png` `dac04da555e4afc2491c64407dca87b55940eeb072f3ba0db0dc1a162bd9aba8`, sent enlarged as `fc9975f0f0622e4a3243c7fbc8fada2930c733d164d5645219bc45691096e663`

## Furnishings through Meshy (`srn_envprop`, `srn_2da`; 2026-12-16)

Eighteen props that were first built of boxes in code (the two sections above) are generated models instead: desks,
consoles, benches and sinks with open legs, shelves and things standing on them, which boxes showed painted from one
direction (operator, 2026-12-16: "some of them look odd, like significant parts of the geometry are only painted on from
one direction"; "Send to Meshy"; "before submitting, audit the sheets and catalog"). Each keeps its model name
(`ek_bk_*`), its row in `srn_2da/placeables.2da`, its label and its blueprint; no row moves. The audit found none of
the forty props first listed made by another route, and left twenty-two of them in code (eleven reception alcoves, six
plain props restated with side and top drawings, five flat ones as they were).

Each was generated by Meshy image-to-3D from its one 2048-pixel reference through the pinned `meshy-cli` on
2026-12-16, at the triangles its sheet's plan states (`tools/envkit/sets/<sheet>-meshy.json`; attribution:
[Meshy](https://www.meshy.ai/); paid plan, as the Stuffer Shack tile group's entry). The references were drawn alone
from the concept sheets on 2026-12-16 by `envkit reference` (the local image model on the shared ComfyUI, seed 101)
and doubled by `envkit enlarge`. 270 credits; the shared ledger's cap was raised from 3,735 to 4,335 on the operator's
word and stands at 4,005 spent. The game set is `tools/envkit/sets/furnishings-game.json`. Sizes are the heights the
box versions' drawings gave, read from the sheets' proportions and not measured against a character.

By night fourteen glow: twelve by the colour of their own pictures (screens in cyan, the coffin sign in pink, the
Warpdrive desk's strips in violet, the hostess podium's crescent in magenta), and five by their lamps, which also cast
a light where the lamp is (the check-in desk's and the podium's desk lamps, the inspection table's arm lamp, the sink
station's two tubes; operator, 2026-12-16: "make the lamps on those four Meshy props glow"; boxes read off measured
views, `envkit view`; and the gear bench's tube, found dark in the review of the same day). The four without a screen,
sign or lamp are dark (exam table, executive desk, Apex desk, workbench). The same review took the garbled lettering
the generator drew on the back of the Apex desk off it and the scribbled pattern off the gear bench's end panels
(`smooth`), and stated the Warpdrive desk's two pale strips by their own boxes: they were too pale to pass as neon and
hardly glowed. The screens of nine move (`docs/placeables/screen-motion.json`).

Checked in the client on 2026-12-16 by day from the front, the rear and the side beside a figure (`envkit check
props`, four a run, all exit 0), and the thirteen lit ones by night from the front: screens, signs and lamps glow, nothing
else (the sink station's last view of its lamp run came late). Not checked: a screen seen moving, and use in an area.

The models, by the sha256 of their references:

- `ek_bk_sd_exam` (row 23159; Street Doc, Exam Table; `street-doc/exam-table`; 0.75 m high; key `streetdoc-exam-table-a1`, 5000 triangles; dark): reference `exam-table-s101-b0.png` `dddd7d4fdbe39a761cc115296b41cb45395ce2c98118030b4dbe594947ac3a9d`, sent enlarged as `7879d920e366f5b1efbd12a2c0ccc9edd6934c12402055333a38d12aefc2b245`
- `ek_bk_cideskte` (row 23180; Casquilho Imports, Desk Terminal; `casquilho-imports/desk-terminal`; 1.25 m high; key `casquilho-desk-terminal-a1`, 6000 triangles; glows): reference `desk-terminal-s101-b0.png` `65874777f68c4536c38d5fa93e98806db40aca0bc16b6610c202005892a6a901`, sent enlarged as `616df6ba791627ec4696305db7f8594b11f6336bc10a868a2afbaefc2e9f4683`
- `ek_bk_dfresear` (row 23181; Draco Foundation, Research Desk; `draco-foundation/research-desk`; 1.3 m high; key `draco-research-desk-a1`, 6000 triangles; glows): reference `research-desk-s101-b0.png` `543b8eaed8d2eb8efff2dc1d10a7d9b5e17c84af4ad47798c252a446e3f73fe5`, sent enlarged as `6df6f5acd72fb37811c606bc1714cbb342e5ce065371d2dc54a5a3f96bf517c2`
- `ek_bk_mfcontro` (row 23182; Mesametric Facility, Control Console; `mesametric-facility/control-console`; 1.3 m high; key `mesametric-control-console-a1`, 6000 triangles; glows): reference `control-console-s101-b0.png` `ab2103b33dcecd82c0d3066489413d46b01c77749bcfbc85000f01c976679b4c`, sent enlarged as `254afd42990721ec2c02537e044cb843cc23032ac578313e38409935eb5d98d7`
- `ek_bk_sdmedica` (row 23183; Street Doc, Medical Console; `street-doc/medical-console`; 1.3 m high; key `streetdoc-medical-console-a1`, 6000 triangles; glows): reference `medical-console-s101-b0.png` `8b30612e5448b9af6fbfbfebaf734b7ad2b2e996acf6bb8350b9a67770a1f1bc`, sent enlarged as `87264117afba59e097ea73c5b0d29e186abca9afaf05cabeff0885e5cdc54f9f`
- `ek_bk_dfexecut` (row 23215; Draco Foundation, Executive Desk; `draco-foundation/executive-desk`; 1.05 m high; key `draco-executive-desk-a1`, 6000 triangles; dark): reference `executive-desk-s101-b0.png` `c20b8b0dadc25a38b75760acfc4671a153b51aad6c5b2d0d6de49537cb0fba28`, sent enlarged as `265e0c4e2e4a074452646fa8f86dec64018527a8e2f7db6bbd2a1de85d065cb8`
- `ek_bk_esgearbe` (row 23220; Eagle Security, Gear Bench; `eagle-security/gear-bench`; 2.3 m high; key `eagle-gear-bench-a1`, 6000 triangles; dark): reference `gear-bench-s101-b0.png` `2854cfaaa0c12ead59e097e58a6e9256b725c23caaae5372ddcfcc1ca0675a15`, sent enlarged as `b0bd9ab5dcb27a1ef509fe616bf938fc8ac6e241b802fae2639f6487ff02e08a`
- `ek_bk_aprecept` (row 23245; Apex Plasmids, Reception Desk; `apex-plasmids/reception-desk`; 1.15 m high; key `apex-reception-desk-a1`, 8000 triangles; dark): reference `reception-desk-s101-b0.png` `cb7a3a48f33ae15dd28e1ad954655b7e93d616373b2f4f4e42f2f2c45f051e36`, sent enlarged as `bc478d21d477a77ce2ac37dbe36a9ed0932c68a9c13dd6fe37c3715f3a361020`
- `ek_bk_chchecki` (row 23247; Coffin Hotel, Check In Desk; `coffin-hotel/check-in-desk`; 1.3 m high; key `coffin-check-in-desk-a1`, 8000 triangles; glows): reference `check-in-desk-s101-b0.png` `c08c50196bdbe98801577fd35326b993a079e86215d278e74b6819ffb133f442`, sent enlarged as `159d2c3868c4670fe108061c4396e1b23abc3da181af119f62063e94e3759eb0`
- `ek_bk_sdrecept` (row 23256; Street Doc, Reception Desk; `street-doc/reception-desk`; 1.3 m high; key `streetdoc-reception-desk-a1`, 8000 triangles; glows): reference `reception-desk-s101-b0.png` `5edc4afbfa76f1d49f22fe391f89868b97193c6698d8abb3090ee45eb484f255`, sent enlarged as `0b85b9c23e5c36f01dff714c74313e013442f8a2ba553286e3adb86c818edba1`
- `ek_bk_wcrecept` (row 23258; Warpdrive Campus, Reception Desk; `warpdrive-campus/reception-desk`; 1.3 m high; key `warpdrive-reception-desk-a1`, 8000 triangles; glows): reference `reception-desk-s101-b0.png` `41c9a2b546eab0ebf03a4c19b22a7fbed58223690b2cbe177367ecf84e4dccc4`, sent enlarged as `97209baf1736373acaf4d81c1d7ffe73cbd1c0b5b40f1724dacb1871df8bce9f`
- `ek_bk_wehostes` (row 23259; Weekday Eclipse, Hostess Podium; `weekday-eclipse/hostess-podium`; 1.6 m high; key `weekday-hostess-podium-a1`, 8000 triangles; glows): reference `hostess-podium-s101-b0.png` `dda30e6eaab05001c5cb49820eb56338c6740deb08efaa35e8d51e90efaa6aa8`, sent enlarged as `a9d6ec30b5b18728ba85dd86cb80d7d1756be2d3764375cc688771c8ca845469`
- `ek_bk_cishopco` (row 23275; Casquilho Imports, Shop Counter; `casquilho-imports/shop-counter`; 1.1 m high; key `casquilho-shop-counter-a1`, 6000 triangles; glows): reference `shop-counter-s101-b0.png` `6b8118d113d1b320d3c81c5743b75d5c62756dfc6ceb802899fd8d6995b0f4c2`, sent enlarged as `c580e087f5b3976775dc583e46b48e0837b53e6f3aeaf70733a6ed45e714446d`
- `ek_bk_chsinkst` (row 23292; Coffin Hotel, Sink Station; `coffin-hotel/sink-station`; 1.9 m high; key `coffin-sink-station-a1`, 5000 triangles; dark): reference `sink-station-s101-b0.png` `7606224bec8c6fdca5ceb98d840a72256c789e35efc1b1ae02a70700a7cac463`, sent enlarged as `0cac24fb155390181d41e09676b8fef81ab38b63bf26910adcf45fcda0b40b7d`
- `ek_bk_ecsanita` (row 23293; Evo Clinic, Sanitation Station; `evo-clinic/sanitation-station`; 2 m high; key `evo-sanitation-station-a1`, 5000 triangles; glows): reference `sanitation-station-s101-b0.png` `ba8dfd7edc7a4aec9feeb08664e7da1a64ff379a0af3cc0af0069a7b3bd5e605`, sent enlarged as `94956581082a55372006b1a999a6a60f2f5c38e048aa4d7c3ba6ac1b20444da8`
- `ek_bk_aplabben` (row 23302; Apex Plasmids, Lab Bench; `apex-plasmids/lab-bench`; 1.8 m high; key `apex-lab-bench-a1`, 6000 triangles; glows): reference `lab-bench-s101-b0.png` `0aaf215c0ac6dc3ffbd2daf79a9cddef3be0b6f50c010052e10a679b9538a634`, sent enlarged as `b96c3bf4eb6e3f1efea3847fe4cf88ab2278dc1f50375ecdcfec4756ba9113d5`
- `ek_bk_pcinspec` (row 23303; PCC Customs, Inspection Table; `pcc-customs/inspection-table`; 1.3 m high; key `pcc-inspection-table-a1`, 6000 triangles; glows): reference `inspection-table-s101-b0.png` `b7f5c0ad7a009643cc8c389f845d6e89edc0719751ef62c41fd29a54bea1f2b6`, sent enlarged as `059d16b94dda2b86c48c98c99d48cf23dfb93661040a1f196eee759f3076382d`
- `ek_bk_sdworkbe` (row 23304; Street Doc, Workbench; `street-doc/workbench`; 1 m high; key `streetdoc-workbench-a1`, 6000 triangles; dark): reference `workbench-s101-b0.png` `b779fba494466477ed194f5aca44d55f78671eb93f1855f9b6e258a76caf5972`, sent enlarged as `3c0455320da9f8aa4abc3a3190cd136b2419ff529eafb4fd8dd8bb14177342a6`

## Cast lights as nodes of the models (`srn_envprop`, `srn_2da`; 2026-12-17)

Contributor: SRN project operator with Claude Code (`tools/envkit`). No new source: the sixty-three envkit placeables
that cast a light (every catalog entry with `cast`; their models, sources and makers are told in their own sections
above and below, which describe the light as it was first made, in the model's row of `placeables.2da`) had that
light moved into the model as a light node, `<name>_l0`, with four animations that switch it, and their rows'
`LightColor` and offsets cleared (user, 2026-12-17, of the two things left open after the props of boxes: "Do these
leftovers"; the choice of nodes followed the client trial of 2026-12-16 recorded in `docs/envkit/lights.md`: a row's
light draws a flare, and on a static prop lights from where its offset lies unturned). `envkit relight` decompiled
each compiled model with the pinned cleanmodels, added the node and the animations, compiled it again with the same
tool and read it back, and refused any whose meshes came out with other triangles, pictures or settings: 212,956
triangles in the sixty-three came out as they went in. The tool lists a mesh's vertices in its own order, so the
models' bytes differ from before by more than the node. No picture, material, walkmesh or blueprint changed. The
node's reach and strength (radius 12, the row's colour of the game's `lightcolor.2da`) were set by measuring it in
the client against the row's light, side by side (fixtures ncal1 and ncwb); the props were then seen from the pack
lit, put out by script and lit again, with static copies turned (fixtures npka and nfla), and a light put out while
the player was in another area was found out on coming back (fixture ntwa).

The eighteen blueprints of the furnishings (`ek_bk_*.utp` of `tools/envkit/sets/furnishings-game.json`) were made
again with `envkit blueprints` on 2026-12-18: four desks given lit parts after their blueprints were made had kept
static ones, which no script reaches (`ek_bk_chchecki` and `ek_bk_wehostes`, which cast a light, and `ek_bk_dfresear`
and `ek_bk_wcrecept`), and `ek_bk_dfexecut`, which has nothing to switch, was not static. The other thirteen
changed only in their comment, which named the set they had been moved out of. Six of the
sixty-three are also built into interior rooms (`ek_csc_lamp`, `ek_gr_bench`, `ek_gr_fire`, `ek_hs_sconce`,
`ek_isa_bench`, `ek_pt_workbnch`), so `tilekit rooms` built the rooms again and ten room tiles of `srn_t_srx02` and
their sources were written anew with their vertices in the props' new order: all ten hold the 212,357 triangles,
the nodes and the lights they held, and a room takes no light from a prop built into it, as before.

## Envkit signs built in code (`srn_envprop`, `srn_2da`; 2026-12-11)

Sixty-three signs from thirty-eight of the operator's concept sheets join `srn_envprop`, each with a row appended to
`srn_2da/placeables.2da` (23059-23121, labelled `[envkit]<Sheet>, <Sign>`; models `ek_sg_*`). They are the first prop
family built in code instead of generated (operator, 2026-12-10: signs first; 2026-12-11, on three examples: "Yes,
build them"). Each is a box built by `tools/envkit/signs.py` (`envkit built`, `tools/envkit/sets/signs-built.json`):
a panel on the mount its sheet draws (thirty-four on a wall, twenty-two pylons and monuments on the ground, two on
posts, three on feet, one on a pole and one hung from a wall arm), with a plinth, posts or a lamp bar where it has
them. Its face is the sign's reference picture, pulled square from four stated corners; nothing is lettered in code.
No existing row changes. Each prop is a compiled model, a collision file, a material file and its maps (colour 1024;
the Olympics Complex event display and the Stuffer Shack fascia 2048), and a blueprint named as its model, offered
through `srn_placeable`'s `placeablepalstd.itp` under Signs and Screens.

Origin: no paid service and no third-party mesh or texture was used. Each sign was cropped from the operator's
concept sheet, redrawn locally with Qwen-Image as a plain reference and enlarged to 2048 pixels or more with
RealESRGAN x2plus, both in the shared ComfyUI. Ten sheets draw small lettering the redraw could only guess at; their
sets' notes now state it (the DocWagon, Hargreaves, Spiritech, Wuxing and parking garage pylons, the Penrose
directory, the UCAS wall sign, the Casquilho hanging sign, the Union Station board and the Olympics display). Two of
those are worded by the operator (2026-12-11): the Union Station board "should just read \"DEPARTURES\"", and the
event display reads DENVER 2072 over WINTER GAMES ("change to this"), where the sheet has WINTER OLYMPICS.

Modifications, all by `tools/envkit` (SRN project operator with Claude): a face that takes in a shaped outline or
the gaps between stacked panels shows a plain plate there (five signs); the Casquilho hanging sign is a rectangle
and loses its carved outline; the Shiawase substation's sheet draws two signs and the larger is made. Posts, arms,
plinths and backs are plain steel or a greyed blur of the face. Thirty-one glow at night by a glow map and a
lights-out material (`<name>_o`): panels lit from within, neon tubes, screens and lamp bars. Eight with a lamp bar
over the face cast a light (`lightcolor.2da` row 1, at the lamp); the rest light nothing round them. Signs with an
arrow show one face, so that it points one way.

Checked in the game client from the converted files on 2026-12-11, by day and by night with a figure for scale: the
GridGuide monument, the Eagle Security wall sign, the NeoNET pylon, the RTG network map and the Coffin Hotel neon
sign. The NeoNET pylon stood dark by night as a neon sign and was made a lit face afterwards; it was seen again by
night that day, and both faces glow. The other fifty-eight signs were not seen in the client, nothing was checked from the pack's files, and the glows were
not put out by script. The look in the game is not yet approved by the operator.

Faces set level the same day (operator: "a lot of the sign textures look skewed as if the texture from the angled
reference image was applied directly to a flat face"): most references are drawn at an angle, and some forty faces had
been cut from a rough rectangle instead of the true corners of the flat face, which left their lettering sloping.
The corners of sixty-two faces were settled until their lines run level, every sign was built and converted again,
and its maps replaced in the pack; models, rows and blueprints are as they were. A face whose lines lean is now
refused when built; the check is off for four whose lean is their design (the Evo pylon's slanting band, the Horizon
pylon, the Penrose totem and the T-Bird pylon's rising wordmark). The Union Station departures board, all but dark by night as a dimmed face, glows at full
strength as a screen. All sixty-three were then seen in the client from the converted files by day, and the
thirty-one lit ones by night; nothing was checked from the pack's files, and the look is the operator's to approve.

Not made here: eight signs that are no box (the Aztechnology ruined slab, the Chavez casino sign and neon pylon, the
Horizon billboard, the NABS site sign, the Sioux wall-sign slab, the Talismonger storefront sign and the Weekday
Eclipse neon wall sign) are left to be generated.

## Envkit props moved to their own pack (`srn_envprop`, `srn_placeable`; 2026-11-24)

With the Happenstance props `srn_placeable` came to 2,103 MB, and a hak is not built past 2 GiB: the packer
(`nwn_erf`) refuses it, the archive's offsets being 32-bit. Every envkit prop file, 1,763 files of 865 MiB named
`ek_*` (models, collision files, materials, maps, blueprints and the shared dark halo `ek_off`), moved unchanged
from `srn_placeable` to the new pack `srn_envprop`, registered in `hakbuilder.json` (operator, 2026-11-24: "move
all envkit props to their own hak"). `srn_placeable` is left at 1,251 MiB (1,252 MiB as a built hak, `srn_envprop`
865 MiB) with the MDRNEE placeables and the two palette files; `placeablepalstd.itp` stays there, one file for every
placeable of a module, and still lists the envkit blueprints. No file's content, name or `placeables.2da` row changed, and the catalog's `pack` of each of the
178 envkit placeables now reads `srn_envprop`. The props' sections above name `srn_placeable` as the pack they
joined at the time and are left as written.

A module that uses envkit props, or an envkit tile group with lit parts (their lights-out materials name
`ek_off`), lists `srn_envprop` beside `srn_placeable`. `envkit placeables` and `blueprints` now write to
`srn_envprop` (`--pack`, `--dark-pack`), the palette to `srn_placeable` (`--palette-pack`), and `placeables`
refuses a pack it would fill past 1,900 MiB.

## MDRNEE placeable import (2026-09-11)

`mdrnee_placeable.hak` was imported in full under the `mdrnee_placeable` profile. Its verified
SHA-256 is
`E90B4F15EE15D8009D843C8B2EB70C77BD835FF0ED77F1534BB5EC4963B8A159`.
Of 15,256 source resources, 15,254 land in `srn_placeable`, `srn_sound`, or `srn_2da`; the two
credit text files are represented by this provenance record and the analysis reports rather than
packed as game resources. Exact per-resource hashes and dispositions are recorded in
`docs/imports/mdrnee_placeable-manifest.json`.

The archive's 30,000-row `placeables.2da` is a legacy aggregate containing base-game copies, empty
user allocations, and CEP reservations. The generated `srn_2da/placeables.2da` starts from the
pinned NWN:EE 89.8193.37-17 (`r1284`) baseline and imports only the 4,752 source rows whose model is
actually supplied by this HAK. No active EE placeable row is replaced. The generated
`placeableobjsnds.2da` adds only row 59 (`Brush`), used by 32 landed foliage appearances. The
single `CEP Specific` category is removed from `placeablepal.itp`; its other 141 legacy custom
references are migrated to 125 deduplicated canonical TLK entries. Allocation and transformation
evidence is recorded in the corresponding `mdrnee_placeable-*` reports under `docs/imports/`.
The malformed source identity `p_eng blk01.pwk` is repaired at landing to
`p_eng_blk01.pwk`, matching its model companion while preserving the original name and bytes in
quarantine.

Cross-checking against the tile and audio imports found 56 byte-identical `cq*.pwk` placeable
companions and two registered `shp_ceilg0*.mdl` placeables misplaced in the tile bundle. Their
canonical destination is `srn_placeable`; `udp1_a01_01.pwk` remains tile-owned. Four bundled WAVs
were already supplied byte-identically by the audio import, while two additional metallic-locker
sounds land in `srn_sound`. Shared texture identities and their order-sensitive variants are
declared in `hakbuilder.json` and documented in
`docs/imports/mdrnee_placeable-cross-hak-audit.md`.

The source credits name MGSkaggs, LOK, DOTF, DK, X12, Jezira, Brian Harrison, Chandigar UDP,
Purple Puppy, Ed Baumgarten, Vanya Mia, Chico, Aenea, Xenovant, OldTimeRadio, Plush Hyena of Doom,
VeilofShadows, DrA, Henesua, Shemsu-Heru, Cestus Dei, Amethyst Dragon, Vibrant Penumbra,
Valthrendir, Borden Haelven, and MerricksDad, with additional credited static-mesh sources recorded
in `creditdoc.txt`. This batch is covered by the same operator-reviewed open-project permission and
attribution conditions described for the MDRNEE tileset import; it is not relicensed under the
repository's default PolyForm license.


<!-- srn-size-exception {"path":"srn_t_vmp01/vmp01_building01.tga","reason":"Required original D20 Planetscape tileset texture; reviewed at 16,777,260 bytes and below GitHub's hard limit."} -->

## Accepted MDRNEE source limitations and repairs

The source archives contain no `sjm_udoor_01.dwk` or `sjm_udoor_02.dwk`; the corresponding
unreferenced SJM door registrations are therefore withheld, while their models remain available for
later recovery. D20 Parking Garage remains a group-centric legacy SET whose four named terrain and
crosser brushes have no source placement rules. UDP2 remains usable with its legacy edge behavior;
the unresolvable `gi_z*` edge references and missing `Office_Alum` edge rule are deferred polish.

No inspected staged HAK supplies `vmp01__ref01` or the 191 VMR01 `midr01_*` minimaps. Planetscape
therefore uses the EE `env_tti` environment-map fallback. Mars Interior remains usable but displays
blank custom area-map tiles until authentic minimaps are recovered. No substitute art was fabricated.

The DGT repair wraps 172 bare Blender AABB exports as standalone WOK resources without changing
geometry, corrects one internal edge-model identity, and restores evidence-backed edge/minimap metadata.
SRT04 shared-model door, crosser, and minimap records are restored from the matching packaged DGT
records. Planetscape tile 382 remains a decorative Wall Gate with `Doors=0`, matching both the
MDRNEE source and SWLOR's working decomposition; no unproven door transform was invented.

Final review also restores source-backed DGT/SRT minimap and group metadata, enables VMP's declared
height rules, aligns VMP edge aliases with its SET names, and restores ZSF stair-door visibility.

Withheld SJM doortype rows remain explicit blanks so later numeric IDs are stable. Final review also
restores Flow ramp lighting and the VMR Exterior Dais 2 walkmesh identity; fixture tooling now
resolves pinned GFF and ERF executables through the platform-aware tool manifest.

The shared chainlink_fence.dds source texture is owned by srn_t_common so both DGT tiles
and its placeable consumer close without a HAK-order duplicate. Final metadata repair also aligns Flow
door slots to model hooks, corrects SJM/SRT/ZSF minimaps, normalizes invalid ZSF boolean flags,
and binds the Planetscape palette to mp01.

## Textures that published placeables name (2026-11-25)

A scan of all `srn_placeable` model files found texture names that neither a pack nor the base game holds. The originals
of 159 of them are landed unchanged in `srn_placeable`: 155 from `mdrnee_item.hak` (nearly all the
VoS guns and gun racks) and 4 from `mdrnee_tile.hak` (`ceiling2_l3_2c`, `window3`, `window4`, `window6`). Models and
table rows are unchanged. `docs/imports/mdrnee_placeable-dependency-textures.md` lists each file with its archive,
size, SHA-256, upstream git blob and the models that name it. Every SHA-256 is the one `mdrnee_item-manifest.json` or
`mdrnee_tile-manifest.json` in `docs/imports/` records, and every git blob is the one at commit
`c01271d3ba053ada6d75bc070c5cf1ab94ec29c6` of the upstream project verified above
(`https://gitea.raptio.us/Jaysyn/d20ModernEE`). The item bytes were read from a local clone of that project, the tile
bytes from the quarantined extraction of the archive; where the tile archive holds both a DDS and a TGA, the DDS is
landed.

The item archive's credits are under "MDRNEE item analysis" below. The archive belongs to the same Neverwinter Vault
distribution as the placeables: the Version 2.1 project page
(<https://www.neverwintervault.org/project/nwn1/hakpak/combined/d20-modern-haks-version-21>) offers `mdrn21_item.rar`
beside `mdrn21_placeable.rar` under one permission, free and open when the consuming project is also open (read
2026-11-25). The tile textures keep the
terms of the MDRNEE tileset import. None is relicensed under the repository's default PolyForm license. These are the
only resources landed from `mdrnee_item.hak`, as dependencies of published placeables; the rest of that archive stays
analysis-only, and both manifests are left as written.

## Replacement textures for placeables (2026-11-25)

No original is known for the remaining texture names of the section above. Those whose absence showed in the game client
are replaced here, in `srn_placeable`, with the project owner's approval of client pictures; the rest are left.

Drawn for this repository by a script from noise and plain shapes, without any source image, and compressed with NWN
Crunch: three striped awning fabrics, an iron railing, a ship rail, plain stone (`nw2_es_walls1`; it is not the
Neverwinter Nights 2 texture of that name), couch cloth and a speeder hull.

| Texture | Bytes | SHA-256 |
|---|---:|---|
| `fence_c11b.dds` | 21892 | `2136afb472c7db14dd5c694de310ec57e2f47dc5c7cdab218010deaaf18e0c90` |
| `nw2_es_walls1.dds` | 174796 | `01cbd704906d7867393c7ef6df863951646ee861a55b88c9922dae21e5913a7d` |
| `plc_x50_cloth.dds` | 10956 | `23602b185abf8584e701e4e74b0e1744b0aeafd5ed145fc682d1a23bcf56d6fc` |
| `qp_awning01.dds` | 43724 | `52d495b1ba177eac1e3e1557b86ac30b54df5badc6e2c436756a70de7b5fe8a9` |
| `qp_awning02.dds` | 43724 | `9848db295084b4cc0ed8186717e6f74aea321990f7d5e29754bdcfbcce2bab9d` |
| `qp_awning03.dds` | 43724 | `0f9b48b8e89187be17073b0f7f7b5a8e1c7c25a63187e92d837272e554ca69b9` |
| `qp_railing.dds` | 349572 | `037f6229b05bf634727485e04bd3958b2749f895fb502b13938e1c40630639a0` |
| `v_ghtroc_body.dds` | 43724 | `0eff2edfc26bf1d060c9f2590b90a9d5b4d059fa1d856d42ea3fa353ad404b78` |

Made from textures this pack set already held, whose terms they keep: `vos_bldfronts_2.dds` is composed of two shops of
`vos_bldfronts_1.dds`, and `window_tall_bars.dds` is an unchanged copy of `srn_t_common/window_tall_b.dds`.

Copied unchanged from the SWLOR HAK decomposition at `SWLOR_Haks` commit `e349a8026ce226da1e2199295b0d9e34bc4e94f4`
(`https://github.com/givemedeath/SWLOR_Haks`), as six of the door dependencies above were: `v_snow.tga`
(`sw_plc/v_snow.tga`, git blob `d14f83dcf555e1432f2389a5a24a62fa86d34281`) and `bark01f.dds` (`sw_plc_cep/bark01f.dds`,
git blob `d34633948ac1023149343b39c4e48c9fef1bccea`). That repository states no licence for its assets. They retain the
provenance and permission terms of their respective upstream content and are not relicensed under the repository's
default PolyForm license.

| Texture | Bytes | SHA-256 |
|---|---:|---|
| `bark01f.dds` | 174796 | `e996f8339cbac365ec1c1201e24785f8ca0a4686aa59da6877e922325a9e4dd4` |
| `v_snow.tga` | 196652 | `3fb859e328b5cc345d62f14a6f155d171c31389aca6dd9c4211b083fb4e97900` |
| `vos_bldfronts_2.dds` | 699084 | `35a3093e5634de344c57ce515c15cd13f2726da78a4e5f9d7d1224de9f8b8af9` |
| `window_tall_bars.dds` | 87528 | `6d7386463ca3ae7a097692d0fc3d7ebcd66fdd51d9c6915a5cf1ab0cf21e4a08` |

These models name another texture of the pack in place of a missing one, and are otherwise unchanged:
`plc_mirror2` and `plc_mirror3` (`newhang1`), `pcl_slight` (`tmi_metal01`), `plc_x50` to `plc_x52` (`plc_x50_cloth`),
`plc_sith` (`nw2_es_walls1`), `plc_ghtroc` (`v_ghtroc_body` for `floor_car`), `jz_tractor01` and `jz_tractor02`
(`jz_tractorp01`), `plc_swpbike1` (`pkt_spdrwin01`), `pkt_m09x08` (`lsi_lite01`) and `jr_tank` (`tank_lanterns`).

`vos_awn2b_m` had black ambient light and drew black; its ambient and diffuse colours are now those of `vos_awn2b_l` and
`vos_awn2b_s`.

`plc_kruiz` flew a Nazi flag. Its flag mesh (`plane01`) and the texture only it used, `flag_nazi.dds`, are removed at the
project owner's request. Import manifests are left as written.

## MDRNEE item analysis (2026-09-12)

`mdrnee_item.hak` was decomposed in quarantine under the `mdrnee_item` analysis profile. Its
verified SHA-256 is
`3CE0229D041F12789BB7B4C44AA534570B8A56F4AC9F0DC75E9A018D3C0CC654`, covering exactly 3,406
resources. No item resource is landed by this analysis change. Exact source hashes and proposed
destinations are recorded in `docs/imports/mdrnee_item-manifest.json`.

The archive credit file attributes earlier work to the original D20 Modern team and later item,
weapon, lightsaber, icon, GUI, animation, and holdable contributions to Jezira, Prole, Xialya,
Vanya Mia, Taina, JKA, Forestwolf, Shemsu-Heru, Aenea, The Barbarian, Zwerkule, and Den of
Assassins. The credit record establishes attribution but is not itself a standalone license. Any
future promotion must retain the operator-reviewed open-project terms described above and confirm
that the item archive belongs to the same Neverwinter Vault distribution.

The HAK contains no UTI blueprints, but the companion project-source `d20modernupdate.erf` (SHA-256
`CD96273454F3C6AF55F40B683C9C0F237129D95B1BD07C68418756FE4FE71A4D`; 17,715,193 bytes; 5,534
resources) supplies 669 item blueprints. All 669 map to the HAK's friendly `itempal.itp` categories
and source `baseitems.2da` rows. Only the UTI records are item-import evidence; the ERF's areas,
creatures, doors, placeables, scripts, and other module content remain quarantined. See
`docs/imports/mdrnee_item-analysis.md` and `docs/imports/mdrnee_item-blueprint-report.md` for the full
consumer, dependency, and global-table assessment.

The SR3 appearance crosswalk comes from `sr3-blueprint-candidates.xlsx` (SHA-256
`06FFCF13C39C04B57F58E45EC75FE36D7805DBFC722B0EA97656A0492FA6F5FE`; 68,308 bytes). The
`Candidates!A1:T97` classification and `Method!A1:B24` provenance ranges identify 12 Exact identity
and 81 Visual stand-in candidates. All 93 join uniquely to the verified companion ERF by Blueprint
ResRef and source base-item row. This crosswalk contributes classification and catalog-identity
metadata only; its advisory dependency and rights fields do not supersede this repository's source,
dependency, or licensing review.

## Purpose-built muscular Human male (2026-10-03)

`srn_body` contains the project's accepted fourteen-part Human male body: 72
native model, palette texture, normal, roughness and material resources. The
operator requested publication of this current usable baseline and prioritized
the remaining races over further optional Human polishing.

The anatomy and textures were commissioned through the project's image-generation
and local ComfyUI individual-part workflow, then fitted and refined in this
workstream. Stock NWN:EE Human male parts, attachments and animation controllers
provided the dimensional and motion reference. The stock root, supermodels,
animations, neck/head, tables, equipment and test fixture are not redistributed
in this pack. The generated content is contributed by the SRN project operator
with Codex-assisted generation, fitting, material processing and validation.

Every published resource is byte-identical to the payload of the accepted
`human_male_body.hak`, SHA256
`01524cd39ad111021d30ba9a7c2241fdf8ef3afc7eb77f04346907d423d9f7c2`.
Per-resource hashes and sizes are in
[`docs/phenotypes/human-male-assets.json`](docs/phenotypes/human-male-assets.json).
The 527,885,123-byte resource payload has no individual file above 15 MiB, so no
size exception is needed. Models are already compiled; `CompileModels` stays
false. Rebuilt archive metadata may differ while all resource bytes must match.

[The delivery record](docs/phenotype-human-male-delivery.md) identifies the actual
native/offline/client evidence, animation sheets and accepted practical limits.
Generation masters and intermediate maps remain local working assets; packaged
runtime resources are versioned here. Only an explicitly better validated
selection should supersede this baseline.

## Head expansion and inspection gallery (2026-10-05)

The [head catalog](docs/heads/pilot-catalog.json) adds Elf, Dwarf and Orc male
donors generated with Meshy 7 from original OpenAI-generated SRN references.
Reference prompts, ancestry hashes, task IDs, retained source hashes, local LOD,
cap-only changes, materials and native candidate resource pins are recorded
there and in the [evidence notice](docs/heads/evidence/NOTICE.md). Meshy attribution
and conditional redistribution terms remain explicit. These candidates are
native validated; client and production acceptance remain pending. No runtime
heads are published in a production HAK at this checkpoint.

The gallery source was original project tooling that packaged registered
resources and verified candidates in an ignored local inspection module. It was
removed from the repository on 2026-10-14 pending a redesign; it committed no
installed game resources.

## Meshy robe trial (2026-10-06)

`docs/robes/` and `tools/robes/` record a bounded conversion experiment; no trial
asset is packed into any repository HAK. Outfit concepts were supplied by the SRN
project operator. 3D outfits were generated by the operator's Meshy account through
the pinned `meshy-cli@0.4.0`; the account tier was not verified, so generated
outputs and their derivatives are treated as CC BY 4.0 ("Model created with
Meshy", https://help.meshy.ai/en/articles/10137554-what-is-the-ownership-of-the-generated-models)
until confirmed. Meshy sources, fitted candidates, textures, the trial HAK and the
test module stay in ignored `output/robes/`. Committed evidence under
`docs/robes/evidence/` is limited to small review renders of those derivatives and
carries the attribution in its NOTICE. Stock NWN:EE robes, body parts, rig and
animations were read from the installed game as dimensional and weight references
and are not redistributed. Production use requires a separate rights review.

## PhenoMorpher reviewed body phenotypes (2026-10-13)

The selected twenty Human/Dwarf/Elf/Orc/Troll female/male Fit/Large bodies
are published into `srn_body`; their appearance routing is in `srn_2da`.
Contributor: SRN project operator, with Codex-assisted fitting, UV/material
processing, native verification and client review. The latest published Human
male v2 and female body donors are retained as the derivation basis. Fit
shapes/rigs and selected Large shapes remain unchanged in this publication.

The new Large chest sources were commissioned through the operator's local
ComfyUI purpose-built Pixal3D/Trellis workflow from approved original SRN
references, fitted to the existing bodies, UV-mapped to their materials and
reduced to 5,494 male / 5,482 female triangles. Generated masters, prompts and
operational receipts remain ignored working data. No Meshy source is used for
these replacement chests. Original generated anatomy/material contributions
retain the repository's applicable original-content license.

Private fitted animation closures and stock head routing aliases are NWN
compatibility derivatives, retaining installed-game authorship rather than
claiming original ownership of stock geometry or animations. Unmodified global
stock `a_*` animations and original Human heads/textures are installed-game
dependencies. A licensed NWN:EE installation is required. This record does not
license third-party platform content under the repository's original-content
license.

The exact source archive/payload hashes, published byte counts, target routing,
name-only Fit promotions and dependency closure are recorded in
`docs/phenomorpher/game-ready-assets.json`. The operator requested publication
after client review. Representative literal client screenshots and coverage are
included alongside that contract; no image-generation edits were made to them.
Diagnostic clothing, material comparison variants, game profiles, credentials,
raw crash dumps and test module resources are excluded. Every resource is below
15 MiB; no size exception is required.

srn_body_tex contains the exact-byte selected new skin normal/roughness maps. The stock-exact phenotype.2da and whitelisted racialtypes.2da changes, including disabled Half-Elf/Halfling player selection, are recorded in docs/phenomorpher/table-validation.json. Eight permanent Troll/Orc display strings are allocated in srn_tlk; ability/feat/gameplay rules retain installed values.

## PhenoMorpher stock armour conversion (2026-10-16)

`srn_armor` contains 6,180 native armour part models for the 16 non-Human
PhenoMorpher bodies (Dwarf, Elf, Orc and Troll; female/male Fit/Large). Each is
an installed stock NWN:EE Human armour part of the same gender and build, moved
onto the new body by one measured scale/rotation/translation per body part with
the pinned NWNArmory 1.3.4, renamed to the target body's stock part name and
compiled by the NWN:EE client. They are NWN compatibility derivatives and retain
installed-game authorship; the repository's original-content license does not
relicense this stock geometry. Their textures are not redistributed: every part
keeps its stock texture references, which resolve to the installed game. A
licensed NWN:EE installation is required.

Contributor: SRN project operator, with Codex-assisted fitting, conversion and
native/client verification. The operator approved the pilot client review and
requested the full conversion. Per-resource source, profile, conversion and
compile hashes are in `docs/phenomorpher/clothing/srn-armor-assets.json`;
method and evidence are in `docs/phenomorpher/clothing/`. Robes, cloaks, heads
and the bare body parts in `srn_body` are excluded. Every resource is below
15 MiB; no size exception is required.

## Approved female Troll heads (`srn_head`)

Original SRN-generated references and Pixal3D geometry/appearance, locally cleaned,
UV-mapped, fitted and encoded as NWN:EE native models with 1024-square PLTs.
User-approved heads: attempt63 `pfg0_head032`, attempt68 Samurai `pfg0_head090`,
attempt73 Bob `pfg0_head091`, and attempt74 Undercut `pfg0_head092`.
Each head has 20,000 triangles. Fixed-string compiler tails are zeroed using the
existing armour sanitizer; geometry, material references and PLTs are unchanged.
This batch contains only four compiled MDL/PLT
pairs; source images, masters, trial tools, demo modules and generated HAKs stay
outside the production source pack. Approval does not establish exhaustive
animation, equipment or palette-combination coverage.

## Approved Cougar blades and Colt L36 (`srn_weapon`, 2026-10-24)

The project operator supplied the detailed weapon references. Pixal3D generated
the geometry and appearance; local processing fitted, reduced, UV-mapped,
transferred textures and compiled the assets for NWN:EE. Published models and
textures are the exact accepted payload: Cougar Fineblade Longblade (short sword),
Cougar Fineblade Knife, Cougar Fineblade Longsword, and Colt L36 in its base and
cool gunmetal finishes. Five item blueprints and their multipart inventory icons
are included. Blueprint display names/descriptions receive only the documented
publication cleanup; all non-display fields are preserved. User approval and
per-resource/archive hashes are recorded in
`docs/items/approved-weapons-v1.json`. Supplied branding remains part of the
reference design; this record does not assert ownership of third-party marks.

The new `srn_2da/baseitems.2da` is an installed-game compatibility derivative.
It retains the accepted fixture's two display changes to Sling row 61:
`ModelType` 0 to 2 and `MaxRange` 50 to 52. All other parsed fields and the
original table's unrelated bytes are preserved. Installed-game authorship
applies to the underlying table; a licensed NWN:EE installation is required.
The operator explicitly requested including this display-table change in the
PR for review. Its effect on ordinary Sling appearances is documented in
`docs/items/approved-weapons.md`; this is not a new compatibility approval.

Raw references, high-resolution masters, test module actors, experimental
assets, SMG preparation and generated HAK archives are excluded. Every resource
is below 15 MiB. The original accepted packages and trial history remain intact.

## Approved male Troll heads (`srn_head`)

Original SRN-generated Flux.2 designs and Pixal3D single-view geometry/appearance,
locally wrapped, shaped, UV-mapped, fitted to `pmg0_head014` proportions and
encoded as NWN:EE native models with 1024-square PLTs by the headkit pipeline.
User-approved in game (client trial `srn_trl_batch1`, 2026-10-24): troll-male-01
`pmg0_head015`, troll-male-02 `pmg0_head016`, troll-male-03 `pmg0_head017`,
troll-male-04 (design A, rigger) `pmg0_head018`, troll-male-05 `pmg0_head019` and
troll-male-06 `pmg0_head020`. Each head has 20,000 triangles; skin shades are
tone-matched to the stock Troll male heads, and horns, tusks, metal and tattoos
use PLT channels 1, 2, 8 and 9 as reviewed. Fixed-string tails were zeroed by
the native stage with the existing armour sanitizer. This batch contains only six
compiled MDL/PLT pairs; source images, masters, trial tools, demo modules and
generated HAKs stay outside the production source pack. Approval does not
establish exhaustive animation, equipment or palette-combination coverage.

## Troll heads: neck cut, female batch 1 and batch 2 (`srn_head`, 2026-10-25)

Same origin and pipeline as the approved male Troll heads above: original
SRN-generated Flux.2 designs and Pixal3D single-view geometry/appearance,
processed by the headkit pipeline into NWN:EE native models with 1024-square
PLTs (20,000 triangles each). Every head now ends under the jaw; the body's own
neck part forms the neck (`mesh.neck.cut`). All 30 compile through Blender 5.2.1
LTS with NeverBlender 4.5.1 (cleanmodels v4.10.0); decoded geometry matches the
source within 1.5e-8.

- Neck-cut replacements for troll-male-01 to 06 (`pmg0_head015`-`020`); geometry
  above the cut, UVs, materials and palette rows are unchanged.
- Female batch 1, user-approved in game (2026-10-24) and neck cut:
  troll-female-04 `pfg0_head010`, 05 `pfg0_head011`, 07 `pfg0_head013` and
  08 `pfg0_head014`.
- Batch 2: troll-female-12 `pfg0_head012`, 15-23 `pfg0_head015`-`023`, and
  troll-male-21-30 `pmg0_head021`-`030`.

All 30 heads were checked in game on the release Troll bodies (appearance 15104)
in still client trials, and every actor loaded on its expected slot. The files
are byte-identical to those trials' payloads and to the hashes pinned in each
native-stage receipt. Fixed-string compiler tails were zeroed by the native stage
where present. Only the compiled MDL/PLT pairs are included; source images,
masters, trial tools, demo modules and generated HAKs stay outside the production
source pack. Checks do not establish exhaustive animation, equipment or
palette-combination coverage.

## PhenoMorpher release 1.3.0: race lore sizing and the c7 Human lock (2026-10-27)

Derived from the project's own published PhenoMorpher bodies (contract 1.2.0), with no new external source. All
changes come from local, deterministic transforms of those models:
* uniform rest-pose stature rescales;
* Large-male joint heights set to Fit;
* a sideways lore build scale;
* the Human b13/c6 hip, knee and torso join recipes ported to the race females;
* a root raise that puts idle soles on the floor;
* per-clip root lifts in the race animation libraries (`srn_an_*`), so no race body goes further below the floor
  than it did in 1.2.0.

The c7 Human lock adds the c6 female joins, torso polish and rebuilt skin, and `pmh2` with its joint heights at Fit.
The skin re-bake reuses the published body textures. The 34 published Troll heads in `srn_head` are rescaled
uniformly by the Troll stature factor. Their geometry is otherwise unchanged, and their PLTs are unchanged.

`srn_armor` is the installed-game stock armour re-fitted to the new race bodies with NWNArmory 1.3.4, with the same
origin and licensing note as the stock armour conversion above. A licensed NWN:EE installation is required.

Models are compiled with Blender 5.2.1 and Neverblender 4.5.1 (cleanmodels v4.10.0). Fixed-string tails are zeroed,
and every published binary passes the leaked-text check.

The user approved every race body, the armour and `pmh2` in game, and approved publication on 2026-10-27. Evidence
and per-resource hashes are in `docs/phenomorpher/race-sizing/` (`plan.md`, `release-1.3.0.json`) and
`docs/phenomorpher/human-bodies-lock-c7.json`. Generated stages, client fixtures and captures stay outside the
production source packs.

## PhenoMorpher release 1.6.0: the c8 Human necks (2026-11-26)

Derived from the project's own published Human bodies and heads (contract 1.5.0, `srn_head`), with no new external
source. The new `neck001` meshes for `pfh0`, `pfh2`, `pmh0` and `pmh2` are generated procedurally from measured
profiles (rings of 24 points with anatomical offsets) and keep the published neck textures (plain skin PLTs). The female
rigs lower `head_g` by 3.5 cm, and the female chests are edited in place (a trapezius lift and, for `pfh0`, a bulk behind
the neck), keeping their UVs, materials and textures. The Human male library heads `pmh0_head086` to `092` are scaled
uniformly by 1.06 about `head_g`; their PLTs are unchanged.

Models are compiled with Blender 5.2.1 and Neverblender 4.5.1 (cleanmodels v4.10.0); the female rigs keep their published
supermodel `srn_fa_h0`, and every audit passes with no warnings. The user approved the c8 candidate on 2026-11-26 and
chose the 3.5 cm head drop after the in-game check. Per-resource
hashes: `docs/phenomorpher/neck-c8/release-1.6.0.json` and `docs/phenomorpher/human-bodies-lock-c8.json`.

## PhenoMorpher release 1.7.0: c8 necks on the other races and race head review (2026-11-27)

Derived from the project's own published race bodies and heads (contract 1.6.0, `srn_body`, `srn_head`), with no new
external source. The new `neck001` meshes for the 16 Dwarf, Elf, Orc and Troll bodies are generated by the c8 Human
neck builders in a frame normalised to each body's old neck, and keep the published neck textures (plain skin PLTs).
The Troll necks are pulled in where four Troll library heads' skin is narrower. The female chests are edited in place
(a collar lift), keeping their UVs, materials and textures. The Elf and Orc female rigs lower `head_g` (2 cm and 3.3
cm). 56 race library heads are scaled uniformly; their PLTs are unchanged.

Models are compiled with Blender 5.2.1 and Neverblender 4.5.1, as for 1.6.0. The user approved the proposal on
2026-11-27 ("Approve, elf drop 2 cm"). Per-resource hashes and each head's scale:
`docs/phenomorpher/race-necks/release-1.7.0.json`; record: `docs/phenomorpher/race-necks-c8.md`.

## PhenoMorpher Large body candidate R23

The [R23 edits](docs/phenomorpher/large-bodies-r23.md) start from the project's
1.11.0 models and thigh palettes. The four new `l23` thigh normals derive from
the corresponding `s20` maps. Only the twenty Large thigh materials switch to
those maps. The [candidate manifest](docs/phenomorpher/game-ready-assets.json)
records each input hash in `largeR23.fromSHA256` and the resulting hash in
`sha256`. The comparison image shows in-game captures of the project's bodies.

## Approved Waves 1 and 2 private weapon review (2026-11-03)

The source-accurate SR4 catalog references and generated itemkit weapon assets in
`test-modules/weapon-waves` are the user-reviewed private candidates. Geometry
and appearance were produced through the retained clay/detail workflow, fitted
to the shipped Humans and converted to native resources. Katana, Crossbow, Bow,
Ingram orientation and Human weapon motion include the final reviewed repairs.
Stock-derived carrier/animation/environment resources require a licensed NWN:EE
installation. Existing approved comparison assets retain their prior provenance.
The payload manifest records exact bytes; source books, generation intermediates,
local bindings, HAK archives and body-pack duplicates are excluded. This publishes
a reproducible private test fixture, with no production promotion or new rights
claim over Shadowrun or Neverwinter Nights material.

## Approved weapon waves normal-pack integration (srn_weapon, srn_2da; 2026-11-03)

This supersedes the private layout above. The ten reviewed wave designs and
separate AK-98 launcher blueprint join the existing Cougar/Colt resources in
`srn_weapon`; no weapon geometry, material or embedded native animation is
regenerated. The Cougar long-blade knife moves to F1/row22 with equal-length
model aliases and fitted inventory icons; its original models/icons remain for
saved-item compatibility. The other Cougar and Colt assets retain their native
bytes and are explicitly assigned to the selected family plan. F2's appearance
picker MaxRange becomes111; other gameplay/table fields are preserved.

Crossbow texture pixels are unchanged under the corrected referenced resource
name. The Throwing Knife includes its reviewed shared native projectile. Resource
origins/hashes, routing migration and package validation are recorded in
`docs/items/approved-weapons-v1.json` and the release guide. The frozen grouping
plan is retained under `docs/items/weapon-baseitem-plan-v1/`.

The comparison module remains in `test-modules/weapon-waves` and consumes the
normal packs. Prototype Human motion roots and event hooks stay there exclusively
for itemkit testing. The production body packs and roots are unchanged;
production weapon animation belongs to PhenoMorpher toolkit. This PR publishes
release sources and performs no live deployment or new rights assertion.

## Troll heads: build allowance (`srn_head`, 2026-10-29)

The 34 published Troll heads in `srn_head` are derived from their own 1.3.0 binaries, with no new source. On top of
the 1.3.0 stature scaling, each head is scaled uniformly about its mesh node frame. Female heads use the square root
of the Troll stature ratio S: ×1.0729 (S 1.151). Male heads use ×1.5. The user first chose ×1.0483 (the square root of
S 1.099) for them, then chose ×1.5 after reviewing body renders. At ×1.0483 the male heads read about 20% smaller
than the base head001 and left the neck showing behind the skull. Both choices were made on 2026-10-29. Normals, UVs,
faces, materials and PLTs are unchanged.

The heads are decompiled and recompiled with Blender 5.2.1 and Neverblender 4.5.1 (cleanmodels v4.10.0). Fixed-string
tails are zeroed, and every binary passes the leaked-text check. Decoded positions equal the 1.3.0 positions × the
factor within 6e-8 (female) and 3e-8 (male). The stock-head routing aliases `srn_body/p[mf]g0_head001.mdl` belong to the PhenoMorpher contract
and are not changed. Per-head hashes are in `docs/heads/troll-build-allowance-r3.json`.

## Race heads v1: first 12 heads (`srn_head`, 2026-11-03)

Twelve generated heads join `srn_head`: five Human, four Orc, two Dwarf and one Troll. Each started from a local Flux.2 front design, then Pixal geometry and appearance, then the headkit chain with face masks, and native compile through Blender 5.2 and Neverblender. The content is contributed by the SRN project operator with Claude-assisted generation, fitting, texturing and validation. Stock palettes and body necks were local validation inputs and are not redistributed. The slots and client evidence are in `docs/heads/race-heads-v1-checkpoint.md`. This publishes no stock head, table or body change.

## Vibro Blades — Sword and Ares Predator IV (srn_weapon, srn_2da; 2026-11-05)

Same origin and pipeline as the approved weapon waves above: source-accurate SR4
catalog references (clay and detail pairs), Pixal3D single-view geometry and
saved-shape appearance generated through the shared itemkit trial ledger, then
fitted to the Cougar melee and Colt firearm grip standards, reduced, UV-mapped,
baked and compiled to NWN:EE native models. The Predator's engineering shell was
rebuilt from its textured donor surface and bakes with a reviewed four-face
sampling patch (22 of 687,404 texels) recorded in the private run. The
exact payload bytes are published in `srn_weapon`; hashes and approval statements
are in `docs/items/approved-weapons-v1.json`. `srn_2da/baseitems.2da` only
extends the F2 and Sling appearance-picker `MaxRange` values (to 121 and 65).
Generation intermediates, local bindings, HAK archives, ledger entries and client
captures stay outside the repository. The Ares and Shadowrun names, branding and
designs are third-party marks; this record asserts no ownership of them and adds
no new rights claim.

## Firearm sounds (`srn_sound`; 2026-11-07)

Seventeen WAVs were copied byte for byte from the user's `SRN_CC` staging folder, `content/staging/sounds/`, into `srn_sound`. No 2DA
row references them yet. Eight (`dryfire_*`, `ric_*`, `rocket`, `reload_rocket`) match the old Shadowrun mod's `gun sounds`
folder under `SR_NWN/OLD_SR_MOD_ASSETS`. The nine `fire_*` files have no copy in those assets, so their origin is unrecorded. The
user supplied them, but that isn't a record of their licence or recording source.

`fire_sup_pst_smg` is the staged `fire_sup_pistol_smg.wav`, shortened because 19 characters exceed the 16-character resref limit.

No resref collides with a stock `.wav` key or another WAV in this repository. The hyphenated names keep the spelling the old
`visualeffects.2da` rows used.

| File | SHA-256, first 12 |
|---|---|
| `dryfire_pistol.wav` | `343E14613D63` |
| `dryfire_rifle.wav` | `C80E1AE22325` |
| `fire_smg.wav` | `0733F3B1E84B` |
| `fire_shotgun.wav` | `9E3464A25450` |
| `fire_aslt_rifle.wav` | `A979225F38D9` |
| `fire_hvy_pistol.wav` | `F31A56417940` |
| `fire_lt_pistol.wav` | `8475D9A03B61` |
| `fire_snp_rifle.wav` | `549454453AE2` |
| `fire_spt_rifle.wav` | `6552910F3C17` |
| `fire_sup_pst_smg.wav` | `20FAE7D8F921` |
| `fire_sup_rifle.wav` | `B55D51DB4ADC` |
| `reload_rocket.wav` | `80218182147D` |
| `ric_conc-1.wav` | `43A8EC357F9F` |
| `ric_conc-2.wav` | `63B11392E757` |
| `ric_metal-1.wav` | `E1FB440E88FA` |
| `ric_metal-2.wav` | `6F9D545AE480` |
| `rocket.wav` | `40FE512E95EB` |

## Troll heads: five approved designs and gnome-slot replacement (2026-11-07)

Five new heads (four male, one female) were generated from operator-selected ImageGen designs, with clay/detail conditioning, Pixal geometry and saved-shape appearance, and headkit fitting, masks, PLT palette mapping and native compilation. The SRN project operator approved their publication after client review. The male trio designs are Breakwater, Ballast and Vesper; the earlier pair retains its approved proportions and palette textures.

All 40 Troll heads are renamed into male/female slots 001–020 to replace base-game gnome heads. The 35 existing designs have no new geometry or texture source: only bounded native name fields and resource filenames change. PLT bytes are unchanged. See docs/heads/troll-head-reindex-v1.md and its hash manifest for the complete mapping, evidence, load order and saved-character migration implications. Historical provenance entries retain their original slots.

## Firearm effects and crossbow carry (`srn_weapon`, `srn_body`; 2026-11-07)

**Emitters: credit hairybrain.** The muzzle flash and the shell casing come from hairybrain's emitters in the old
Shadowrun mod's `!Combat Override System` folder (`SR_NWN/OLD_SR_MOD_ASSETS`), credited at the user's direction:

- **Flash:** the nine `muzzle_flash01..09` emitters in `WIP/combat_ovr_v1.hak/models/wbwxh_m_154.mdl`, renamed
  `srn_flash01..09`, moved onto each gun's muzzle and retimed to start full and fade over 0.1 s. They draw the stock
  `fxpa_flare` texture.
- **Casing:** the `Casings39` emitter in `OLD/!DONE/gun models/wbwar_t_101.mdl`, renamed `srn_casing`, placed on each
  gun's ejection port and resized to 0.085.
- **Casing sheet:** `srnfx_casing.tga` is the old `fxpa_smoke02.tga` casing redrawn as 16 tumbling frames (the old
  file overwrote a stock texture name).

The gun geometry is unchanged from its approved publication. `tools/itemkit/firearm_fx_pilot.py --ship` adds the
emitters and their clips to the effect-free parts at commit `2805a5ec` and compiles them with the vendored
`nwnmdlcomp`. Compiled bytes vary between runs only in stored memory pointers; decompiles are identical.

| File | SHA-256, first 12 |
|---|---|
| `srn_weapon/wbwsl_b_051.mdl` | `99BC6299157A` |
| `srn_weapon/wbwsl_b_052.mdl` | `9ECE48AA714B` |
| `srn_weapon/wbwsl_b_065.mdl` | `69EDED3EEDD1` |
| `srn_weapon/wbwsl_m_023.mdl` | `688F616D009C` |
| `srn_weapon/wbwxh_t_015.mdl` | `621CA4693F9E` |
| `srn_weapon/srnfx_casing.tga` | `E8AA922AB82A` |
| `srn_body/a_ba_custom.mdl` | `71E091A80DF1` |
| `srn_body/a_ba_non_combat.mdl` | `708FD5B94F43` |

`a_ba_non_combat.mdl` is the installed NWN:EE model decompiled to ASCII with the keys of its `xbowr` clip removed;
it adds no new content. The `a_ba_custom.mdl` clips come from the old mod's combat clips as recorded for release 1.4.0.

## Two male Dwarf heads (srn_head; 2026-11-07)

The SRN project operator selected and approved two generated adult male Dwarf designs:
a Danny DeVito-like older Dwarf and a copper-bearded Dwarf. ImageGen supplied the
appearance and paired smooth-clay conditioning images. Pixal generated geometry
and saved-shape appearance; headbatch/headkit fitted the meshes, baked textures,
assigned PLT materials, mapped palettes and compiled native NWN:EE resources.
The user approved the final client appearance and requested publication in a
separate asset PR.

Only pmd0_head019.mdl/.plt and pmd0_head020.mdl/.plt are added. The portable
resource hashes, native checks, quality results, client evidence and known
limitations are in docs/heads/dwarf-male-pair-v1.md and its JSON manifest.
Installed stock palettes and body references were validation inputs and are
not redistributed by this change. Generated intermediates, machine bindings,
private receipts and HAK builds remain outside the repository.

## Basalt, Rime and Willowglass heads (srn_head; 2026-11-08)

The SRN project operator selected the generated Basalt and Rime male Dwarf
designs and Willowglass female Elf design with long hair. ImageGen supplied
appearance and paired clay references; Pixal supplied geometry and saved-shape
appearance. Headbatch/headkit performed fitting, repair, UVs, texture baking,
PLT ownership/palette mapping, native compilation and review. The user delegated
operator reviews through the private NWN:EE client and authorized separate
asset and tooling PRs.

Only pmd0_head021, pmd0_head022 and pfe0_head021 MDL/PLT pairs are added.
The exact client-reviewed resource hashes, submission counters, validation,
gallery evidence and limitations are in docs/heads/dwarf-elf-head-trio-v1.md
and its JSON manifest. Willowglass includes the verified local rear-temple
hair closure while preserving her selected fit and prior mapped texture.
The heads reference the game's built-in organic head materials; stock material
and palette payloads are not redistributed. Machine bindings, intermediate
models, private logs and generated HAKs remain outside the repository.

## Melee wave 1: Survival Knife, Sword, Club, Claymore (srn_weapon; 2026-11-13)

Same origin and toolchain as melee wave 2 below. The geometry was generated from source-accurate SR4 catalog references
(clay and detail pairs). For the Sword and Club these were oblique pairs drawn with the Codex app's image tool. The
geometry was then straightened, squared or thinned as recorded with each private run. The content is contributed by the
SRN project operator with Claude-assisted generation, fitting, texturing and validation. The exact payload bytes of each
user-approved run are published in `srn_weapon`, with hashes and approvals in `docs/items/approved-weapons-v1.json`. No
table change is needed. Intermediates, bindings, HAK archives, ledger entries and client captures stay outside the
repository. Shadowrun names and designs are third-party marks; this record asserts no ownership of them and adds no new
rights claim.

## Melee wave 2: Ceramic Knife, Extendable Baton, Tomahawk, Baseball Bat, Stun Staff (srn_weapon, srn_2da; 2026-11-13)

Same origin and pipeline as the Vibro sword above: SR4 catalog references, then
geometry generated from the colour detail image and saved-shape appearance, both
through the shared ComfyUI and the shared itemkit trial ledger. The itemkit
toolchain then fitted the pieces to the Cougar melee grip standard (round, two-hand
and even-section variants), reduced, UV-mapped and baked them, built quadric shadows
and compiled NWN:EE native models. The content is contributed by the SRN project
operator with Claude-assisted generation, fitting, texturing and validation. The
exact payload bytes are published in `srn_weapon`. Hashes and the user's approval
statements are in `docs/items/approved-weapons-v1.json`. `srn_2da/baseitems.2da`
only extends the F1 and F2 appearance-picker `MaxRange` values (to 111 and 181).
Generation intermediates, local bindings, HAK archives, ledger entries and client
captures stay outside the repository. Shadowrun names and designs are third-party
marks; this record asserts no ownership of them and adds no new rights claim.

## Facility Security outfit (`srn_parts`, `srn_2da`; 2026-11-15)

`srn_parts` is a new pack of modular outfit parts made with `tools/armorkit`. Its first
outfit is Facility Security, part number 6020 (set `facility-security`, group `corpsec`):
chest, pelvis, upper arms, hands, thighs, shins and feet for all 20 SRN bodies. That is
240 part models, each with a tint texture of its own name and a material file; normal
maps, and a roughness map for the upper-arm parts; four inventory icons (chest and
pelvis, one per gender). A map that is the same image on several bodies is published
once and named by each body's material file. 746 files, 423 MB.

The design follows the project operator's "Corporate Security: Facility & Patrol
Uniforms" concept sheet. The briefs are `tools/armorkit/briefs/corpsec-facility-male.json`
and `corpsec-facility-female.json` (models `corpsec-facility-male`,
`corpsec-facility-female`). Each reference image was generated locally from its brief's
prompt with the Qwen image model in the shared ComfyUI (profile `qwen21-int8-v1`), and
prepared for generation in the same ComfyUI (prepared images `7be59cf5...a64117`, male,
and `bb63e43b...a04ddb`, female). Geometry and appearance were generated locally from
those images with Pixal3D (`pixal3d_int8_convrot`, Trellis 2 shape VAE, DINOv3 image
encoder) in the same ComfyUI; one geometry submission per model. No third-party
generation service was used.

Local processing cut each outfit into the parts a body wears, fitted them to the seam
contract, reduced them, baked tint, normal and roughness textures and compiled the
models for NWN:EE. Light wear (mottling, scuffed edges, darker creases) is drawn into
the tint textures by the bake, not by the generator, and each part carries the colours
its brief suggests as a starting point for an item's colours. The Human male wears his
own outfit. The Human female wears her own generated chest and the male's other parts
carried to her body. The 18 other bodies wear the Human outfit of their gender carried
to them by `armorkit refit`; nothing was generated for them. The upper-arm parts share
their slot with the body's own skin, which is copied from `srn_body` and `srn_body_tex`
(see "PhenoMorpher reviewed body phenotypes").

`srn_2da` gains live row 6020 in seven `parts_*.2da` tables (chest, bicep, pelvis, legs,
shin, foot, hand). The tables are installed-game derivatives: the game's rows are kept
unchanged and a licensed NWN:EE installation is required. Per-file hashes, the pinned
generation records and the refit reports are in `docs/armorkit/parts-handoff.json`;
the registry is `docs/armorkit/parts-registry.json`.

Raw references, generation outputs, kept parts, bakes and trial packs stay in ignored
`output/armorkit/` and are not redistributed.

## Duty belt and logo brassard (`srn_parts`, `srn_2da`; 2026-11-17)

Two accessories join `srn_parts`, each on all 20 SRN bodies: the Facility Security
duty belt (belt 6020; brief `tools/armorkit/briefs/corpsec-duty-belt.json`, model
`corpsec-duty-belt`) and a shoulder brassard that shows a corporation's logo (shoulder
1000, both sides; model `brassard`). 92 files: 60 part models, the belt's material
files and one normal map shared by every body, one tint texture kept per piece (the
other names are listed in `docs/armorkit/parts-copies.json`), six inventory icons, and
the three logo files `srn_logo.mtr`, `srn_vslogo.shd` and `srn_logos.tga`.

The belt follows the project operator's "Corporate Security" concept sheets. Its
reference image was generated locally from the brief's prompt with the Qwen image
model in the shared ComfyUI (profile `qwen21-int8-v1`); geometry and appearance were
generated locally from it with Pixal3D in the same ComfyUI, two geometry submissions.
No third-party generation service was used for it. Local processing prepared the
piece once and fitted it over the Facility Security outfit on each body
(`armorkit accessory fit`); nothing was generated per body.

The brassard is drawn by `tools/armorkit/brassard.py`: a band round the upper arm over
the outfit's sleeve with a curved badge. Nothing was generated for it. The badge reads
one cell of the logo strip through the material `srn_logo`, whose vertex shader
`srn_vslogo` is the game's stock `vslit` with one line added; SR_NWN picks the cell
per wearer. The strip's pictures are `tools/armorkit/logos/*.png`: Ares, Renraku,
Saeder-Krupp, Wuxing, Mitsuhama, Aztechnology and Lone Star are cut from the project
operator's concept sheets; Evo, Horizon, NeoNET and Shiawase are cut from one image
drawn in the sheets' header style with the Codex app's image tool (OpenAI image
generation) and approved by the project operator. The corporation names and marks are
Shadowrun's, third-party marks; this record asserts no ownership of them and adds no
new rights claim.

`srn_2da` gains live row 6020 in `parts_belt.2da` and live row 1000 in
`parts_shoulder.2da`, installed-game derivatives as before. Per-file hashes, the
pinned generation records and the logo's material, parameter and cells are in
`docs/armorkit/parts-handoff.json`. The brassard's pinned records are
`tools/armorkit/brassard.py` and `logo.py` as they stood at commit `7743369f`, the
publication; both files have changed since. Raw references, generation outputs, fits and
trial packs stay in ignored `output/armorkit/` and are not redistributed.

Since 2026-12-04 the logo strip is cut out: `logo.py` takes each picture's dark ground out
(`logo.clear`) and writes `srn_logos.tga` with alpha, its blank cells clear. The pictures and
their sources are unchanged. The brassard's 40 models were drawn again with the same band
and badge geometry, the badge as a transparent node, so the band shows round the logo
(user decision; `docs/armorkit/spikes.md`, section 23). The handoff keeps the hashes they
replaced under `rebuilt`.

## T-shirt print on every chest part (`srn_parts`; 2026-12-04)

Three street graphics for the T-shirt print strip `srn_prints` (`tools/armorkit/prints.py`):
`troll-pride.png`, `barrens.png` and `jack-in.png`, each 256 texels square and cut out with
alpha. Each was redrawn with the Codex app's image tool (OpenAI image generation) from a crop of
a T-shirt in the project operator's concept sheets: "Troll Pride" from Urban Casual on
`10_outfits_workwear_01`, and "Born in the Barrens" and "Jack In / Burn Out" from Barrens Fashion
and Street Casual on `10_outfits_streetwear_01`. Each was drawn on a flat green ground, then keyed
out and scaled down locally. The project operator chose them and approved them as drawn. The
prompts, crops and full-size drawings stay in ignored `output/armorkit/prints-draft/`.

`srn_parts` gains the print's three files, `srn_print.mtr`, `srn_vsprint.shd` (the logo's vertex
shader reading `PrintCell`) and `srn_prints.tga`, and its 40 published chest models (Street Casual
3010 and Facility Security 6020 on all 20 bodies) were compiled again with a print badge as their
last node. Nothing was generated for the badges: `prints.py` read each published chest back,
laid a square on its front and compiled it again; every triangle of the chest is the published
one. The handoff keeps the replaced hashes under `rebuilt` and records `prints.py` as the history
record (user decision: every print usable on every chest part). The same day the 40 badges were
laid again the same way, checked against the triangles they are drawn as and against the chest's
own folds (up to 3.5 mm of chest had come through the first ones); the handoff keeps the first
badges' hashes under `rebuilt` too.

## Street Casual outfit and belt (`srn_parts`, `srn_2da`; 2026-11-26)

Street Casual joins `srn_parts` at part number 3010 (set `street-casual`, group
`street`, civilian family): T-shirt, cargo trousers and boots as chest, upper arms,
pelvis, thighs, shins and feet, and a leather belt with two hip pouches on the belt
slot, each on all 20 SRN bodies. Forearms and hands are left to the body, and the
upper-arm parts share their slot with the body's own skin, copied from `srn_body` and
`srn_body_tex` (see "PhenoMorpher reviewed body phenotypes").

The outfit's brief is `tools/armorkit/briefs/street-casual-typed.json` (model
`street-casual-typed`) and the belt's `tools/armorkit/briefs/street-casual-belt.json`
(model `street-casual-belt`). Each reference image was generated locally from its
brief's prompt with the Flux.2 image model in the shared ComfyUI (profile
`flux2-turbo-v1`); geometry and appearance were generated locally from those images
with Pixal3D (`pixal3d_int8_convrot`, Trellis 2 shape VAE, DINOv3 image encoder) in
the same ComfyUI, one geometry submission per model. No third-party generation service
was used.

Local processing cut the outfit into the parts a body wears, fitted them to the seam
contract, reduced them, baked tint, normal and roughness textures and compiled the
models for NWN:EE; light wear is drawn into the tint textures by the bake. The Human
male wears the outfit as generated. The Human female and the 18 other bodies wear it
carried to them by `armorkit refit`; nothing was generated per body. The belt was
prepared once and fitted over the outfit on each body (`armorkit accessory fit`); its
pouches keep the shape they were drawn in and may clip the trousers. Each part carries
the colours its brief suggests as a starting point for an item's colours.

`srn_2da` gains live row 3010 in seven `parts_*.2da` tables (chest, bicep, pelvis,
legs, shin, foot, belt), installed-game derivatives as before. Per-file hashes, the
pinned generation records and the refit reports are in
`docs/armorkit/parts-handoff.json`; the registry is `docs/armorkit/parts-registry.json`.
Raw references, generation outputs, kept parts, bakes and trial packs stay in ignored
`output/armorkit/` and are not redistributed.

## Street Casual jacket (`srn_parts`, `srn_2da`; 2026-12-03)

The Street Casual jacket joins `srn_parts` as robe 3010 (set `street-casual`, group
`street`, civilian family), worn open over the Street Casual outfit: one skinned model
with its sleeves on each of the 20 SRN bodies. Its row hides the upper arms and forearms
under the sleeves.

Its brief is `tools/armorkit/briefs/street-casual-jacket.json` (model
`street-casual-jacket`). The reference image was generated locally from the brief's
prompt with the Flux.2 image model in the shared ComfyUI (profile `flux2-turbo-v1`);
geometry and appearance were generated locally from it with Pixal3D
(`pixal3d_int8_convrot`, Trellis 2 shape VAE, DINOv3 image encoder) in the same ComfyUI,
from geometry submission 2 of the model. No third-party generation service was used.

Local processing (`armorkit robe build`) kept the jacket's outer shell, lined it, fitted it
to each body over the outfit, its girth and length scaled apart, weighted it to the
body's bones and to the base game's coat bones below the waist, and baked tint, normal
and roughness textures; the bands drawn round the upper sleeves are tinted as the
sleeves. Nothing was generated per body. The models ship as ASCII skinned models, which
the client compiles, as the stock robes do.

The jackets play their clips from coat overlays published with them
(`srn_ba_coat`, `srn_fa_coat`, `srn_fa_h0_coat` and `srn_an_<race><gender>_coat`, one of
each): animation-only models whose body keys are read from the installed game's and our
own body animations and whose coat-bone keys are derived from them and from the base
game's coat animations (`a_ba_coat`, `a_fa_coat`), parented on those. They are
installed-game derivatives like the parts tables.

`srn_2da` gains live row 3010 in `parts_robe.2da`. Per-file hashes, the pinned generation
records and the overlays' hashes are in `docs/armorkit/parts-handoff.json`; the registry
is `docs/armorkit/parts-registry.json`. Raw references, generation outputs and builds stay
in ignored folders and are not redistributed. Since 2026-12-04 the jacket is packed in
`srn_robe` and the overlays in `srn_body` (next entry).

## Robe pack and coat overlays (`srn_robe`, `srn_body`; 2026-12-04)

The built `srn_parts.hak` reached 1.47 GB with the Street Casual jacket, so robes moved
to a pack of their own, `srn_robe` (user decision 2026-12-04): robe 3010's 20 models, tint
textures, material files, normal maps, its shared roughness map and its two inventory
icons, unchanged in origin. Its normal maps were brought down from 2048 to 1024 texels a
side by averaging their directions (`texture.relief_at`); every other file moved byte for
byte. Future robes are published into `srn_robe` with 1024-texel normal maps.

The 11 coat overlays described above moved byte for byte into `srn_body` as part of body
contract 1.10.0 (`docs/phenomorpher/README.md`), since they derive from the body
animations held there. Their origin is unchanged: installed-game derivatives like the
parts tables. Hashes: `docs/armorkit/parts-handoff.json` for the robe files,
`docs/phenomorpher/game-ready-assets.json` for the overlays.

## Badge lanyard (`srn_parts`, `srn_2da`; 2026-12-04)

A badge lanyard on the neck slot (neck 2000, neckwear; model `badge-lanyard`) on all 20 SRN
bodies: a strap round the neck, a clip, and a card holder whose card shows a corporation's
logo. It is drawn by `tools/armorkit/lanyard.py`, not generated (user decision 2026-12-04):
the strap is laid on the Street Casual shirt (chest 3010) and the body's own neck, and the
card rests on the chest's front. Nothing was generated for it. Each neck part carries that
body's own neck from `srn_body` with its tint and maps, as every neck part must; the
lanyard is a skin bound to the torso and is shipped as an ASCII model, which the client
compiles. The badge reads the existing logo strip through `srn_logo` (entry above); SR_NWN
picks the cell per wearer. Files: 20 models, their material files, tint textures (one kept
per gender, the other names in `docs/armorkit/parts-copies.json`) and three neck maps shared
by every body. Hashes and the history records (`lanyard.py`, `logo.py`) are in
`docs/armorkit/parts-handoff.json`.

## Street vendor (`srn_vendor`, `srn_robe`, `srn_parts`, `srn_2da`; 2026-12-09)

The street food vendor's outfit (set `street-vendor`, model `street-vendor`) on all 20 SRN
bodies: a striped work shirt and its sleeves (chest and bicep 4020), knit protective sleeves
and work gloves (forearm and hand 4020), work trousers (pelvis, thigh and shin 4020), work
boots (foot 4020), a bib apron tied behind in a bow with a utility belt, pouches, sauce
bottles and a hanging towel on the belt slot (belt 4020; belt 4021 with the apron soiled;
belt 4022 the apron alone; belt 4023 a coated splash-resistant apron alone), and a work cap
alone on the neck slot (neck 4020), and a quilted puffer jacket on the robe slot, zipped (robe 4020) and worn open (robe 4021). It follows the project operator's "FRFZ Street Food Vendor" concept sheet, sent in
chat on 2026-12-05 and not in the repository. Nothing was generated for it: every piece is
built in code by TailorKit (`tools/tailorkit`) from the body's own parts in `srn_body`,
stood off the skin, held to the seam contract, let fall as cloth in a local Blender where
it drapes, and painted procedurally. The belt and neck parts are skins (the apron weighted
to the chest, pelvis and thighs, the towel a danglymesh, the cap on the head bone) and are
shipped as ASCII models, which the client compiles; each neck part carries that body's own
neck with its tint and maps. The puffer jacket's shape starts from a published coat: the
male Human cut of SWLOR's robe 221 (`pmh0_robe221.mdl` in SWLOR_Haks `sw_pt_robe`, read as
ASCII with its own skin weights; its file hash is in each jacket build's `robe.json`), its
arms turned out by those weights, subdivided, fitted to each body by armorkit's robe rig,
squared off, its sleeves drawn up to end at the wrists, rebuilt in rows along its baffles, puffed in code and painted procedurally; none of the donor's
texture is used. As republished on 2026-12-16 it is rested as each body's idle holds its arms (the base game's
`pause1` clip, read from the installed game's animation models and not shipped) and parted at its armholes: the
trunk follows the torso alone and each sleeve its own arm's bones, each sleeve's top rebuilt in code as a ball on
the shoulder joint and the sleeve below it set round the arm's bones; its supermodel is the body's robe overlay in
`srn_body`. Zipped and open alike it hides the arms only, the shirt drawn under it. The jacket is a skin and ships as ASCII in `srn_robe`; every other part of the outfit, its
maps, tint textures and its blueprints `srn_vendor4020.uti` to `srn_vendor4023.uti` are in a hak of their own,
`srn_vendor`; the jacket's two blueprints are in `srn_parts`. Files: the part models, their material files, normal and
roughness maps, tint textures (each kept under its own name: `srn_vendor` and `srn_robe` have no copies list),
sixteen inventory icons (chest, pelvis, belt 4020 to 4023 and robe 4020 and 4021, each per gender),
and toolset blueprints in the sheet's colours (`srn_vendor4020.uti` to `srn_vendor4023.uti`
and `srn_vendorjkt.uti` and `srn_vendorjko.uti`, the jacket zipped and open over the apron alone, from `docs/armorkit/looks/street-vendor.json`). `srn_2da` gains live
row 4020 in the chest, bicep, pelvis, legs, shin, foot, belt and neck tables and 4021 in
the belt table (and 4022, 4023), 4020 and 4021 in the robe table, installed-game derivatives as before. Hashes and the history record (the
TailorKit build ledger: each body's bake record and the commit and code digest it was built
with; the jackets as republished on 2026-12-16 were built with the jacket code of commit 572ea6906, the first
publication's with that of commit aec347f06, which recorded their bake alone) are in `docs/armorkit/parts-handoff.json`.

Republished on 2026-12-24 (user, 2026-12-23: "Publish"), all 20 bodies rebuilt in code, the outfit and both
jackets, at commit `3acdbadeb`: with the fitting corrections of 2026-12-23 for the Large bodies of 2026-12-22
(`docs/tailorkit/r23-fitting-corrections.md`), the short sleeve ending at 0.6 of the upper arm instead of 0.45 (user,
2026-12-23: "many of our procedural short-sleeved outfits have the sleeves a bit too short") and every point of its hem
standing out with its cuff. Nothing was generated and no third-party file added; the jackets' donor is the one named
above. The part numbers, blueprints and table rows are unchanged. The history record is the new build ledger
(`vendor-r23/ledger.json` in `docs/armorkit/parts-handoff.json`).

Its two puffer jackets were published again on 2026-12-30 with modelled detail, and sit with seated overlays in
`srn_body`: see the last paragraph of the office worker's entry below.

## Bartender (`srn_vendor`, `srn_parts`, `srn_2da`; 2026-12-09)

The dive bar bartender's outfit (set `bartender`, model `bartender`, number 4010) on all 20 SRN bodies: a dark work
shirt open at the throat with its sleeves rolled up (chest and bicep), work trousers (pelvis, thigh and shin), work
boots (foot) and, on the belt slot, a crossback leather bib apron under a leather belt with a bottle opener and a bar
towel. It follows look 02 of the project operator's "FRFZ service outfits" concept sheet, which is not in the
repository, by way of the design document `docs/tailorkit/designs/bartender.json`. Nothing was generated for it: every
piece is built in code by TailorKit (`tools/tailorkit`) from the body's own parts in `srn_body`, stood off the skin,
held to the seam contract, let fall as cloth in a local Blender where it drapes, and painted procedurally. The skin in
the open neck and below the sleeves carries the body's own tint. The belt part is a skin (the apron and the towel
weighted to the chest, pelvis and thighs) and ships as an ASCII model, which the client compiles. The part models,
material files, maps, tint textures and inventory icons are in `srn_vendor`; the toolset blueprint
`srn_bartender.uti`, in the sheet's colours (`docs/armorkit/looks/bartender.json`), is in `srn_parts`. `srn_2da` gains
live row 4010 in the chest, bicep, pelvis, legs, shin, foot and belt tables. Hashes and the history record (the
TailorKit build ledger) are in `docs/armorkit/parts-handoff.json`.

Republished on 2026-12-24 (user, 2026-12-23: "Publish"), all 20 bodies rebuilt in code at commit `3acdbadeb`
with the fitting corrections of 2026-12-23 for the Large bodies of 2026-12-22
(`docs/tailorkit/r23-fitting-corrections.md`). Nothing was generated and no third-party file added. The part number,
blueprint and table rows are unchanged. The history record is the new build ledger (`bartender-r23/ledger.json` in
`docs/armorkit/parts-handoff.json`).

## Office worker (`srn_office`, `srn_robe`, `srn_parts`, `srn_2da`; 2026-12-17)

The office worker's outfit (set `office`, model `office`, number 5010) on all 20 SRN bodies: a light dress shirt
with its sleeves rolled up above the elbows, a collar, a button strip, a patch pocket and a loose dark necktie (chest
and bicep), charcoal dress trousers with a pressed crease (pelvis, thigh and shin), brown derby shoes (foot), a brown
leather belt with a brass frame buckle on the belt slot and, on the neck slot, a badge lanyard of its own laid over the
shirt and tie (neck 5010; its badge shows the logo cells of `srn_logo`, as the published lanyard 2000 does). With it
come a charcoal blazer on the robe slot, worn open (robe 5010), and the same belt with a brown canvas messenger bag on
a webbing strap from the right shoulder to the right hip (belt 5011). It follows look 01, "Wage Slave", of the project
operator's "FRFZ corporate outfits" concept sheet, which is not in the repository, by way of the design document
`docs/tailorkit/designs/office.json`; the bag's logo patch on the sheet is left out. Nothing was generated for it:
every piece is built in code by TailorKit (`tools/tailorkit`, the lanyard by `tools/armorkit/lanyard.py`) from the
body's own parts in `srn_body`, stood off the skin, held to the seam contract, let fall as cloth in a local Blender
where it drapes, and painted procedurally. The skin below the sleeves carries the body's own tint. The belt and neck
parts are skins and ship as ASCII models, which the client compiles. The blazer's shape starts from the same published
coat as the street vendor's puffer jacket above, the male Human cut of SWLOR's robe 221 (`pmh0_robe221.mdl` in
SWLOR_Haks `sw_pt_robe`, read as ASCII with its own skin weights; its file hash is in each blazer build's
`robe.json`), fitted, rested and parted at its armholes as that jacket is, then left unpuffed, its collar laid down,
its trunk pressed smooth, its hem weighted to the hips and painted procedurally with lapels, buttons and pockets; none
of the donor's texture is used. It hides the arms only, the shirt drawn under it, and ships as an ASCII skin in
`srn_robe`. The other part models, material files, maps, tint textures and inventory icons are in a hak of their own,
`srn_office`; the toolset blueprints `srn_office.uti`, `srn_office_plain.uti` (the outfit without the lanyard),
`srn_office_suit.uti` (with the blazer) and `srn_office_bag.uti` (with the bag), in the sheet's colours
(`docs/armorkit/looks/office.json`), are in `srn_parts`. `srn_2da` gains live row 5010 in the chest, bicep, pelvis,
legs, shin, foot, belt, neck and robe tables and 5011 in the belt table. The builds are of commit `1707bb8a5`
(republished twice on 2026-12-18: on the four Troll bodies the shirt's sleeves are cut slimmer and the blazer's trunk closed in to
3 cm off the shirt, and after the pull request's review the Trolls' blazers are closed in against a corrected map by the collar,
their points there moved 2 mm at the most; the other sixteen bodies' files are byte for byte those of `2557dc73b`). Hashes
and the history record (the TailorKit build ledger) are in `docs/armorkit/parts-handoff.json`.

Republished on 2026-12-24 (user, 2026-12-23: "Publish"), all 20 bodies rebuilt in code, the outfit, its belt with the
shoulder bag and its blazer, at commit `cc974a181`: with the fitting corrections of 2026-12-23 for the Large bodies of
2026-12-22 (`docs/tailorkit/r23-fitting-corrections.md`), every point of the short sleeve's hem standing out with its
cuff, and the shirt's hidden end run 4 cm into the trousers, so that they do not show over the belt when the wearer
leans (the Dwarf male's read 4.0 mm on the average all round, now 0.4). Nothing was generated and no third-party file
added; the blazer's donor is the one named above. The part numbers, blueprints and table rows are unchanged. The history
record was the build ledger `office-r23/ledger.json`.

Republished again on 2026-12-24 (user: "Republish them") on nine of the ten Fit bodies, all but the Troll male: the tucked
shirt curves in behind the belt, so that the belt's buckle shows in front of it (`docs/tailorkit/r23-fitting-corrections.md`).
Their outfits and belts with the bag are of commit `803c3b61d`, their blazers, rebuilt over them, of `a523d2505`. The Troll
male, whose belly hangs over his belt (user, 2026-12-24), and the ten Large bodies keep the files of `cc974a181`. Nothing
was generated and no third-party file added; the part numbers, blueprints and table rows are unchanged. The history record
is the new build ledger (`office-buckle/ledger.json` in `docs/armorkit/parts-handoff.json`).

Published once more on 2026-12-25 (user: "Republish"), the street vendor, the bartender and the office worker together,
from the same 200 builds and with the same three ledgers: a map that is one image on several parts is now shared within
one pack only (`publish.shared_maps`). Published in one run on 2026-12-24, the three outfits had shared such maps across
`srn_vendor` and `srn_office`, so 202 material files of `srn_vendor` named a map in `srn_office` and 97 of `srn_office`
maps in `srn_vendor`. Those 299 material files now name a map of their own pack, and six maps are added for them (five in
`srn_office`, one in `srn_vendor`). No model, tint texture, icon, blueprint or table row changed.

The three coats of the robe slot, the street vendor's puffer jacket zipped and open (robes 4020 and 4021) and the office
worker's blazer (robe 5010), were published again on 2026-12-30 (user: "Publish and open PR") on all 20 bodies, from the
stage built in code at commit `4a954889e` (`docs/tailorkit/coat-production.md`). Their detail is modelled where it was
painted: zip tapes and pulls, pocket welts and flaps, cuffs, lapels and buttons. On every body but the Fit Human man and
woman the trunk is drawn in to the body. 300 files of `srn_robe` were replaced under their own names (246 differ) and the
six inventory icons drawn again. Nothing was generated and no third-party file added; the donor is the one named above.
The part numbers, blueprints and table rows are unchanged. With them `srn_body` gains 20 seated overlays,
`tk_lap1_<body>.mdl` (body contract 1.12.0-rc.5), which the coats name as their supermodel: animation-only models that
hold the `sitdown` and `sit` clips of the coat's lap and hem, derived from the body's own coat overlay, their parent, and
so installed-game derivatives like the 11 coat overlays above. Hashes: `docs/armorkit/parts-handoff.json` for the robe
files, with the stage's ledgers and `production.json` as the history record, and
`docs/phenomorpher/game-ready-assets.json` for the overlays.

## Firearm wave 1: Fichetti Security 600, Yamaha Pulsar, HK MP-5 TX, AK-97, Defiance T-250 (srn_weapon, srn_2da; 2026-11-17)

Same origin and pipeline as the Ares Predator IV above: SR4 catalog references, then
geometry generated from the colour detail image and saved-shape appearance, both
through the shared ComfyUI and the shared itemkit trial ledger. The itemkit firearm
route then fitted each gun to the Colt firearm grip standard (the Defiance by length),
squared it to its own middle plane, reduced, UV-mapped and baked it, built its shadow
and compiled NWN:EE native models. The shown model of each gun carries the muzzle
flash and casing emitters and fire clips described in `docs/items/firearm-fx-pilot.md`:
emitter settings from the operator's own earlier mod, sprites from the base game's
stock textures by name, and the casing sheet already published as `srnfx_casing.tga`.
The content is contributed by the SRN project operator with Claude-assisted
generation, fitting, texturing and validation. The exact payload bytes are published
in `srn_weapon`; hashes and the user's approval statements are in
`docs/items/approved-weapons-v1.json`. `srn_2da/baseitems.2da` only extends the F7
appearance-picker `MaxRange` (65 to 77). The Defiance's 2048 px diffuse carries its
reflection mask in an alpha channel, which put the uncompressed TGA just over the
size limit.

Until 2026-12-22 that TGA shipped at 2048 px under a size exception. It is now 1024 px, resampled (Lanczos) with its
alpha reflection mask, 4,194,348 bytes, so the NWSync download build takes it under its 15 MiB file limit (user,
2026-12-22: "Shrink them"). The approved package's 2048 px hash stays in `docs/items/approved-weapons-v1.json` as
`approvedSourceSha256`.

The same change turns the published Ares
Predator IV, Colt L36 and Ingram Smartgun X models rigidly upright; nothing else of
theirs changes. Generation intermediates, local bindings, HAK archives, ledger
entries and client captures stay outside the repository. Shadowrun names and designs
are third-party marks; this record asserts no ownership of them and adds no new
rights claim.

## Head library: 40 client-reviewed heads (srn_head; 2026-11-18)

The SRN project operator selected 40 generated head designs, five per race and gender for Human, Elf, Dwarf and Orc.
ImageGen supplied appearance and paired clay references; Pixal supplied geometry and saved-shape appearance.
Headbatch/headkit performed fitting, repair, UVs, texture baking, PLT ownership/palette mapping, native compilation and
review. The user delegated operator reviews through the private NWN:EE client, made the geometry, budget and threshold
decisions quoted in the manifest, and authorized this publication.

Only the 40 MDL/PLT pairs listed in docs/heads/head-library-40-v1.md are added: the exact bytes each head's final client
session loaded. Resource and design hashes, submission counters, client sessions, gallery frame hashes, user-accepted
exceptions and limitations are in that document and its JSON manifest. The heads reference the game's built-in head
materials; stock material and palette payloads are not redistributed. Machine bindings, intermediate models, private
logs and generated HAKs remain outside the repository.

## Head library: 10 client-reviewed troll heads (srn_head; 2026-11-20)

The SRN project operator selected 10 generated Troll head designs, five male and five female.
ImageGen supplied appearance and paired clay references; Pixal supplied geometry and saved-shape appearance.
Headbatch/headkit performed fitting, repair, UVs, texture baking, PLT ownership/palette mapping, native compilation and
review. The user delegated operator reviews through the private NWN:EE client, made the geometry, budget and threshold
decisions quoted in the manifest, and authorized this publication.

Only the 10 MDL/PLT pairs listed in docs/heads/head-library-trolls-v1.md are added: the exact bytes each head's final
client session loaded. Resource and design hashes, client sessions, gallery frame hashes, user-accepted exceptions and
limitations are in that document and its JSON manifest. Machine bindings, intermediate models, private logs and generated
HAKs remain outside the repository.

## Modern Exterior restyle, release 1 (`srn_t_common`, `srn_t_dgt04`, `srn_door`, `srn_placeable`; 2026-11-19)

The textures D20 Modern Exterior (`dgt04`) draws are restyled in place for a 2070s Shadowrun city, under the plan in
`docs/tilesets/dgt04-upfit-plan.md`, and the look was passed by the SRN project operator in the game client on
2026-11-19 (review captures in ignored `output/tilekit/tkacc1` to `tkacc3`). Each of the 215 textures in
`docs/tilesets/dgt04/materials.json` keeps its name and is now a material file (`<name>.mtr`, normal and specular
mapped) with DDS colour, normal, specular and roughness maps (`<stem>`, `_n`, `_s`, `_r`), written by
`tools/tilekit` (SRN project operator with Claude); the canal water `tcn01_water01` is a plain DDS beside the
game's own TXI, so its moving water is kept. The old TGA and DDS copies of those names are deleted. Four names
other packs share keep a copy in each pack that held them: `dumpster`, `dumpster_sign` and `tmi_metal01` in
`srn_t_common` and `srn_placeable`, `manhole_tex2` in `srn_door` and `srn_placeable`.

Origins, by route:

- Master (43 textures): CC0 scans from [ambientCG](https://ambientcg.com/) (1K JPG), tinted, graded and stained:
  Asphalt033, Bricks032, Bricks073C, Bricks090, Bricks094, Bricks097, Concrete034, Concrete046, Concrete047A,
  CorrugatedSteel007A, CorrugatedSteel009, Gravel043, MetalPlates013, Planks023A, Road012A and Rust009. The fetched
  archives and their hashes are recorded in `tilekit/masters/fetched.json` of the shared tool root.
- Layout (56): the original D20 Modern picture's own layout kept, with the grain of one of those scans laid over it.
- Upscale (116): the original picture doubled by the upscaling model of the shared local ComfyUI, with a normal map
  derived from it. Of these, 90 were first redrawn on their own layout by an image generator (OpenAI image
  generation through the Codex CLI, or the local Qwen image edit model on the shared ComfyUI), from prompts in
  `docs/tilesets/dgt04/redraw.json`: signs carry generic 2070s wording and no brand names.
- Ten base-game textures (`tcn01_bark02`, `tcn01_barnicle02`, `tcn01_blst02`, `tcn01_bridge02`,
  `tcn01_splotch01`, `tcn01_stone18`, `tcn01_treefol02`, `tcn01_water01`, `ttr01_grass02`, `ttr01_wood03`) are
  derivatives of Neverwinter Nights: Enhanced Edition stock textures, layout unchanged, in `srn_t_dgt04`; they
  replace the stock look in any module that loads that pack. A licensed NWN:EE installation is required.

Model edits, to 434 D20 Modern tile models in `srn_t_common` and `srn_t_dgt04` (402 tiles of the set and 32 edge
tiles of `srn_2da/dgt04_edge.2da`; the upstream D20 Modern Haks 2.2 terms above apply): tile lamps on 152 models are moved from source lights, which the game draws as flames, to main
lights of radius 7 (`tilekit lamps`); small trims and flat panels cast no shadow, which the game drew as wedges on
the walls behind them (`tilekit shadows`). No walkmesh, texture name or geometry changes: all 589 walkmeshes (467 in ASCII models, 122 `.wok` files of compiled ones) hash
as `docs/tilesets/dgt04/walkmesh.json` records. Areas built with a tile's source lights on go dark at those 152
tiles until switched to main lights. Generation intermediates, scans, review captures and local bindings stay
outside the repository.

## Modern Exterior restyle, strata 4 and 5 (`srn_t_common`, `srn_t_dgt04`, `srn_2da`; 2026-11-19)

Two building terrains are added to D20 Modern Exterior (`dgt04`) as copies of existing ones, by `tools/tilekit`
(`terrain.py`, spec `docs/tilesets/dgt04/terrains.json`; SRN project operator with Claude), and the look was passed
by the SRN project operator in the game client on 2026-11-19 (review captures in ignored `output/tilekit/tkter1`,
`tkter2`):

- `Highrise_08`, Residential Block: the six `Highrise_05` tile models `dgt04_e09_50`, `dgt04_e11_10`,
  `dgt04_e10_07`, `dgt04_e12_07`, `dgt05_h41_01` and `dgt05_h46_01` copied as `srt04_r01_01` to `srt04_r06_01`,
  with the roof-access group `Highrise8_RoofAccess`.
- `Highrise_09`, Derelict Tower: the six `Highrise_02` tile models `dgt04_e05_01`, `dgt04_e08_01`, `dgt04_e06_01`,
  `dgt04_e07_01`, `dgt05_h11_01` and `dgt05_h10_01` copied as `srt04_x01_01` to `srt04_x06_01`.

The copies are derivatives of the upstream D20 Modern models (the D20 Modern Haks 2.2 terms above apply): node
names and texture names are renamed, geometry, door hooks and minimap images are the source tiles' own, and each
walkmesh is the source's unchanged (`docs/tilesets/dgt04/walkmesh.json` now holds 603 entries; the 589 earlier ones
are unchanged). The models and walkmeshes are in `srn_t_dgt04`; `dgt04.set` gains tiles 556-567 and group 68 after
every earlier entry, so tile and group numbers of existing areas do not move; `srn_2da/dgt04_edge.2da` gains ten
rows; `dgt04palstd.itp` gains their entries.

Each copy also gets its own edge tile, laid outside an area's border next to Concrete, so the border shows the
copy's textures and not its source's: `dgt05_z08_01` copied as `srt04_r07_01` for `Highrise_08` and `dgt05_z06_01`
as `srt04_x07_01` for `Highrise_09` (the `edges` of each copy in `terrains.json`; textures renamed as for the tiles,
neither has a walkmesh). Edge rows 132 and 137 name them in place of the source models. Border views in the client
(ignored `output/tilekit/tkedg0` to `tkedg3`, spec `docs/tilesets/dgt04/edges-review.json`) showed no visible
difference; the SRN project operator approved applying them on 2026-11-19.

Their twelve textures (`hr08_*` and `hr09_*`, spec `docs/tilesets/dgt04/materials-terrains.json`) are made as in
release 1, from the pictures of the textures they copy. `hr08_wall`, `hr08_wall_g`, `hr09_build` and `hr09_win08`
were redrawn by the local Qwen image edit model on the shared ComfyUI, from prompts in
`docs/tilesets/dgt04/redraw-terrains.json` (curtained, balconied flats; broken and boarded windows). The others
reuse release 1's work for their source, or take the CC0 ambientCG scans listed above (Concrete034, Concrete047A,
Gravel043).

The palette's display names of the building terrains become descriptive ("Office Block, Concrete", "Tenement,
Brick", "Warehouse, Metal Siding" and so on, in `terrains.json`); terrain names in the set and edge table are
unchanged.

Stratum 5 evens wear across families: `concrete_07` and `concrete_08` take stain 0.3, `lab_wall02` and `lab_wall05`
stain 0.2, and `lab_floor01` the street grade (`docs/tilesets/dgt04/materials.json`).

## Dynamic skies: Denver, its acid storm, Awakened peaks (`srn_skybox`, `srn_2da`; 2026-11-19)

Eight new skybox rows (16 `SRN_Denver_Dynamic`, 17 `SRN_Sprawl_AcidStorm`, 18 `SRN_Denver_Dusk_Fixed`, 19
`SRN_Denver_Night_Fixed`, 20 `SRN_Awakened_Peaks`, 21 `SRN_Awakened_Aurora`, 22 `SRN_Denver_Day_Fixed`, 23
`SRN_Awakened_Day_Fixed`) are appended to `skyboxes.2da`; no
existing row changes. `srn_skybox` gains nine sky dome models (`srn_sky{den,pk}_*.mdl`,
ASCII, written by `tools/skykit`), their materials and fallback pictures, two land panoramas in two halves with two
light masks each (`srn_sky*_pa/_pb/_ma/_mb.dds`) and the fragment shader with its include (`srn_sky_fs.shd`,
`srn_sky_math.shd`). The vertex shader is the game's own `vsvt`, referenced and not copied; the fragment shader
includes the game's `inc_standard` by name.

Origin: the pictures are under `tools/skykit/art/`, prompts beside them. Denver's start view (`denver/view_w.png`)
was drawn for the SRN project operator with the Codex CLI's image generation from the Denver skyline concept the
operator supplied; Denver's four extensions and closing join (the acid storm row shares Denver's skyline), and the peaks views and
joins, were drawn with the local Qwen-Image 2.1 profile (`qwen21-int8-v1`) on the operator's shared ComfyUI, the
peaks views as edits of that start view. Denver's land was then redrawn at about 2.8 times in 14 overlapping detail tiles with the same Qwen profile
(`art/denver/detail/`), and the peaks land at about 2x in 10 (`art/peaks/detail/`). Their face normals were estimated with MoGe-2 (`moge_2_vitl_normal_fp16`) on that ComfyUI. The sky, clouds, stars, moon, aurora, lightning,
searchlights and rain are procedural, written for this project (SRN project operator with Claude); the approach of a
material-driven animated sky in a skybox model follows the community Dynamic Skies example by Bhaal in its general
method only: no code, models or pictures of it are included.

## Universal door set (`srn_door`, `srn_2da`; 2026-11-20)

Ten generic doors are original work built in code by `tools/tilekit/doorset.py` (SRN project operator with Claude):
`srn_dr_street`, `srn_dr_shop`, `srn_dr_double`, `srn_dr_steel`, `srn_dr_shut2`, `srn_dr_shut4`, `srn_dr_load`,
`srn_dr_gate`, `srn_dr_inner` and `srn_dr_strip`, each with its walkmesh (`.dwk`), and their shared material
`srn_doors` (`.mtr` and four maps). Node layout and animation names follow the pack's own doors' structure; no
geometry or picture of another door is used. The atlas is flat colours made in code, except the `iron` cell, which
takes the CC0 ambientCG scan MetalPlates013 listed under release 1. `srn_2da/genericdoors.2da` rows 1094-1103,
empty until now, name them. The SRN project operator passed the look in the game client on 2026-11-20 (review
captures in ignored `output/tilekit/doorset-review` and `doorset-review2`).

## Modern Exterior restyle, release 2, stage 4 (remeshing) (`srn_t_dgt04`, `srn_2da`; 2026-11-20)

`Highrise_10`, "Walled Compound, Glass, Crowned", is a crowned copy of `Highrise_07` added to D20 Modern Exterior
(`dgt04`) by `tools/tilekit` (`terrain.py`, `crown.py`, `remesh.py --add --joins`; spec
`docs/tilesets/dgt04/terrains-crowned.json`; SRN project operator with Claude). Its seven tiles 568-574
(`srt04_c01_01` to `srt04_c07_01`) and its edge tile `srt04_c08_01` copy `Highrise_07`'s tiles, as the copies of
strata 4 and 5 do, and the D20 Modern Haks 2.2 terms above apply to them. Each tile keeps its source's meshes, door
hooks, lamps and walkmesh, and gains a crown made in code: a parapet, coping and cornice on each facade, and a
grating screen with steel posts and a lit band 1 m behind it. The crown draws the release 2 kit atlas
(`dgt04_kit`); no picture is new. `dgt04.set` gains terrain 24, tiles 568-574 and their rules after every earlier
entry, so existing areas do not move; `srn_2da/dgt04_edge.2da` and `dgt04palstd.itp` gain their entries. The SRN
project operator passed the look in the game client on 2026-11-20 (review captures in ignored
`output/tilekit/crown-review3` and `crown-review4`).

## Modern Exterior restyle, release 2 finish (`srn_t_dgt04`; 2026-11-20)

- `hr08_trim`, `hr09_build_g` and `hr09_win08_g` are redrawn with records. Their release 1 pictures had been placed
  by hand with none.
  - `hr08_trim` is drawn by the local Qwen image edit model on the operator's shared ComfyUI (seed 2), from release
    1's `hrise_05_trim`. The prompt is in `docs/tilesets/dgt04/redraw-terrains.json`.
  - The two derelict lit variants are composed in code by `tools/tilekit/redraw.py` from their redrawn day pictures:
    a share of whole windows lit warm where the day picture is dark (`keep`).
  - Records: ignored `output/tilekit/redrawn-terrains`. Client check: `output/tilekit/redraw3-review`.
- The jamb door hooks of tiles 359, 361 and 560 in `dgt04.set` are turned 90°. Each hook stood in its doorway's
  frame but laid the door beside the opening; turned, the door fills it (client check
  `output/tilekit/jamb-review2`).

## Compiled tile models with ASCII sources (`srn_t_common`, `srn_t_dgt04`, `sources/`; 2026-11-20)

- The 500 ASCII tile models of `srn_t_common` and `srn_t_dgt04` moved, byte for byte, to `sources/<pack>/`. The packs
  now hold binaries that NeverBlender (cleanmodels port, run headless in Blender) compiled from them, through
  `tools/tilekit/compiled.py`. The SRN project operator asked for compiled models in the packs and ASCII kept in the
  repository.
- `sources/compiled.json` pins each pair by SHA-256, with its audit. The provenance and terms of each model are those
  recorded above for it; compiling changes its form, not its content.
- Three sources were repaired, as `sources/README.md` records: `dgt04_e09_21`, `dgt05_a00_01` and `dgt05_a01_01`.
  Their emitter animations had unclosed nodes and a spaced-out `endlist`.
- Client checks on 2026-11-20:
  - the review block, by day and night, matched the packed ASCII (`output/tilekit/compiled-look`);
  - the three repaired tiles matched (`output/tilekit/emit121-fix`, `emit-fix`).

## Unified city tileset `srx01` (`srn_t_srx01`, `srn_2da`, `srn_placeable`; 2026-11-21)

- `srn_t_srx01/srx01.set`, `srx01palstd.itp` and `srn_2da/srx01_edge.2da` are written by `tools/tilekit/merge.py` from
  the set files and edge tables of `srn_t_dgt04` (D20 Modern Exterior), `srn_t_udp1` (D20 Suburbs UDP) and
  `srn_t_fcx01` (D20 Futuristic City SW), under the names in `docs/tilesets/srx01/names.json`. They hold no model,
  texture or picture: every tile draws the source packs' own files, whose provenance and terms are recorded above.
  The names, the palette layout and the generated rules between the three sets are original work of the SRN project
  operator with Claude; the operator approved the names on 2026-11-21. `docs/tilesets/srx01/merged.json` pins what
  each merge read and wrote.
- The join tiles `srn_t_srx01/srx01_j*.mdl` (sources in `sources/srn_t_srx01/`), their walkmeshes and `mi_srx01_j*.tga`
  minimaps are written by `tools/tilekit/joins.py` (`docs/tilesets/srx01/joins.json`): each is cut from the plain
  ground and straight road tiles of the three source packs above (their geometry, texture coordinates and minimap
  pictures, clipped to each side of the boundary), with a boundary strip drawn from the `dgt04_kit` atlas. They hold
  no new texture. The cutting, the boundary shapes and the strip are original work of the SRN project operator with
  Claude. `docs/tilesets/srx01/joins-built.json` pins what a build read and wrote; the models are compiled as the
  other tile packs' are (`sources/compiled.json`).
- `srn_placeable/placeablepal.itp` gains the category Shadowrun City and eleven kinds under it; the 149 envkit
  blueprints (`ek_*.utp`) move there and `placeablepalstd.itp` is rebuilt by `envkit blueprints`. Only their palette
  category changes.
- `srn_2da/doortypes.2da` rows 266-268 are copies of rows 117, 260 and 261 keyed to SRX01 (same models and names), so
  the Toolset knows those door types in the merged set.
- `srn_2da/genericdoors.2da` rows 1094-1103 take a name each from the talk table (rows 156-165).
- `srn_t_common/pavement` (the Concrete ground of `dgt04` and `srx01`; maps `pavement.dds`, `pavement_n.dds`,
  `pavement_r.dds`) is made again from the CC0 scan
  [cracked_concrete](https://polyhaven.com/a/cracked_concrete) by Dimitrios Savva, Poly Haven (1K JPG: colour,
  normal, roughness), desaturated and graded to the sidewalk's brightness by `tilekit material`
  (`docs/tilesets/dgt04/materials.json`, grade `ground`; user, 2026-11-23). It replaces the ambientCG Road012A
  asphalt it was made from before. The fetched files and their hashes are in `tilekit/masters/fetched.json` of the
  shared tool root, under `CrackedConcrete`.

## Suburbs restyle, release B (`srn_t_udp1`, `srn_t_common`, `srn_door`, `srn_placeable`; 2026-11-24)

The D20 Suburbs tiles (`udp1`, and through them the unified `srx01`) keep their own pictures: 99 textures of
`docs/tilesets/udp1/materials.json` are the originals graded by `tilekit material`, each with a relief and a
roughness map made from the picture itself. Twelve take detail from the CC0 ambientCG scans listed under Modern
Exterior release 1: the road and parking pictures (Asphalt033), the walks (Concrete047A), the red brick
(Bricks097) and the grey metal (MetalPlates013). No other outside material was added. The five scans fetched
and tried on 2026-11-23 (Grass008, WoodSiding009, PaintedBricks004, RoofingTiles003 of ambientCG; brown_planks_03
of Poly Haven) are in no pack: the user kept the originals.

The tile models are the originals, compiled by NeverBlender from `sources/srn_t_udp1/` (node names made unique by
`tilekit unique`), with day and night animations for their lit windows and lamp lenses (`tilekit daylight`) and
the shadows of one-plane meshes turned off (`tilekit shadows`). Walkmeshes are unchanged.

## Unified interior tileset `srx02` (`srn_t_srx02`, `srn_2da`, `srn_t_nac01`; 2026-11-24)

- `srn_t_srx02/srx02.set`, `srx02palstd.itp` and `srn_2da/srx02_edge.2da` are written by `tools/tilekit/merge.py` from
  the set files of `srn_t_udp2` (D20 Office Interiors UDP), `srn_t_tfb01` (D20 Modern Interior), `srn_t_tbx78` (D20
  Modern Facility) and `srn_t_nac01` (D20 ServiceDucts) and the edge tables of the first and third, under the names in
  `docs/tilesets/srx02/names.json`. They hold no model, texture or picture: every tile draws the source packs' own
  files, whose provenance and terms are recorded above. The names, the palette layout and the generated rules between
  the four sets are original work of the SRN project operator with Claude; the operator approved the names on
  2026-11-24. `docs/tilesets/srx02/merged.json` pins what each merge read and wrote.
- `srn_2da/doortypes.2da` rows 269-273 are copies of the base game's rows 24, 42, 43, 54 and 146 keyed to `SRX02`.
- `srn_t_nac01/nac01.set`: one door hook's `X==-4.75` corrected to `X=-4.75` (a typing error of the source).
- The join tiles `srn_t_srx02/srx02_j*.mdl` (sources in `sources/srn_t_srx02/`), their walkmeshes and
  `mi_srx02_j*.tga` minimaps are written by `tools/tilekit/joins.py` (`docs/tilesets/srx02/joins.json`): each is cut
  from the straight passage tiles of two of the four source packs and draws their textures by name; the bulkhead
  between them is generated geometry in the same textures. Original work of the SRN project operator with Claude.
  `docs/tilesets/srx02/joins-built.json` pins what a build read and wrote; the models are compiled as the other tile
  packs' are (`sources/compiled.json`).

## Modern Interior textures drawn again (`srn_t_tfb01`, `srn_door`; 2026-11-24)

- 43 textures of the D20 Modern Interior source pack (`docs/tilesets/tfb01/materials.json`; 38 in `srn_t_tfb01`, and
  `tfb01_creats`, `tfb01_door2`, `tfb01_metaldoor`, `tfb01_shpflr1` and `tfb01_shpflr2` in `srn_door`) are replaced under
  their own names, as DDS of 1024 by 1024 in place of the TGAs. Each was redrawn locally with Qwen-Image 2.1
  (`tilekit redraw --bindings`) from the source pack's own picture as a layout reference; the prompts and what was
  kept of each picture are in `docs/tilesets/tfb01/redraw.json`, which also names the commit that holds the pictures
  replaced and the 25 textures left as they were. No third-party picture was used. The source pack's terms, recorded
  above, still hold for its models and the textures left. The operator approved the pictures on 2026-11-24.

## Interior rooms (`srn_t_srx02`; 2026-11-24)

- The room tiles `srn_t_srx02/srx02_<id>u_NN.mdl` and `srx02_<id>f_NN.mdl` (sources in `sources/srn_t_srx02/`) and their
  walkmeshes are written by `tools/tilekit/rooms.py` from the specs in `docs/tilesets/srx02/rooms/`. Each is a copy of a
  source set's tile without its furniture, with a generated ceiling and, where furnished, placeables of `srn_placeable`
  and `srn_envprop` baked in; they draw the textures of those packs by name. `docs/tilesets/srx02/rooms-built.json` lists
  the tiles and placeables each was made from, whose provenance and terms are recorded above.
- `srx02_bookscr.dds` (a bookcase round a screen) and `srx02_scrnews.tga` (the screen's frames, with `srx02_scrnews.txi`)
  were drawn locally with Qwen-Image 2.1 from a layout drawn in code and, for the frames, from that picture itself, and
  put together by the SRN project operator with Claude. No third-party picture was used. The operator approved the
  room on 2026-11-24.
- `srx02_clgplas.dds`, `srx02_clgconc.dds`, `srx02_clgtile.dds` (ceilings), `srx02_lampdif.dds` and `srx02_lamphous.dds` (lamps)
  are drawn in code by `tools/tilekit/ceilings.py` (2026-11-25); no picture of anyone's went into them. The shells of `r02`,
  `r04` and `c01` are drawn by `tools/tilekit/walls.py` with the source sets' textures. Props of more than 2,500 triangles
  are baked from copies reduced in Blender; the placeables themselves are unchanged.

## Names and blueprints of the imported placeables (`srn_placeable`, `srn_2da`, `srn_tlk`; 2026-11-25)

- 4,226 blueprints (`srn_placeable/*.utp`) and the labels of their rows in `srn_2da/placeables.2da` are written by
  `tools/envkit` (`envkit library`) from `docs/placeables/library.json`. The blueprints are this project's, made of the
  game's fields for a plain placeable. Their names are for the most part those of the blueprints of the d20 Modern
  update module, a local copy in SR_NWN's old assets, tidied; no file of that module is copied. 745 without one
  there were named by the project from the row's label and a picture of the piece. The categories
  (`docs/placeables/categories.json`, `srn_placeable/placeablepal.itp`, 70 strings of `srn_tlk`) are this project's.
  No model, texture or row number changes. The operator asked for the names, the blueprints and the categories.

## Pictures of imported placeables made anew (`srn_placeable`, `srn_t_udp2`, `srn_t_tbx78`; 2026-11-25)

- Pictures of the d20 Modern and UDP placeables too coarse for eye level, under their own names. Enlarged ones
  (`docs/placeables/enlarged.json`, `materials.json`) are the imported pictures, enlarged on the operator's ComfyUI by the upscaler named in
  each record. Redrawn ones (`redraw.json`) were drawn by the local Qwen image edit model on the imported picture's layout.
- What twenty screens show (`screen-pictures.json`) was drawn by the same model from a blank picture and the prompts there;
  `tools/tilekit/screens.py` lays them in. They replace screenshots of real desktops, programs and broadcasts; makers'
  logos beside them are painted out. The imported pictures stay in the history (`before` in each list).
- The operator asked for the pass and for all placeables to be in it.
- Screens that move (2026-11-25, the operator asked for all display screens to be animated): the shaders
  `srn_placeable/srn_screen.shd`, `srn_screen_fs.shd` and `srn_screenp_fs.shd` are this project's, written with Claude
  from the game's own `fslit` and `fslit_sm_nm`; the materials beside the pictures (`<picture>.mtr`) and the lines added
  to five `srn_envprop` materials are written by `tools/tilekit/motion.py` from `docs/placeables/screen-motion.json`.
  No picture changes.

## Lady Patricia's alchemy and wicca placeables (`srn_placeable`, `srn_2da`; 2026-11-26)

- Source: Lady Patricia, "Lady Patricia's Placeables" on the Neverwinter Vault
  (`https://neverwintervault.org/project/nwn1/prefab/placeable/lady-patricias-placeables`), archives
  `lpat_alchemy_v1_0.zip` (SHA-256 `8b33a072b08f139e5d59064aecc62fd413252602993d8adb41bc34ca9e347993`) and
  `lpat_wicca_v1_0.zip` (`9c6ef526313b03487d7665fbf1a7a5964ecb4b35d2d42d447916aa0ed2055b33`). The operator approved the
  download and the import on 2026-11-26.
- Terms as the Vault states them: "Free & open only if project also open". The author's permission detail says the
  contents are distributed free as is, may be incorporated in any combined haks, and asks for credit. This record is
  that credit; these files are not relicensed under the repository's default license, and they ship only in free,
  open releases of the project.
- 60 of the packs' 85 models (bottles, flasks, glassware, specimen jars, wall shelves, hanging herbs, bones, flasks
  and pots, bowls, sacks, urns, cauldrons, rune stones, a basket, alchemy tables and stills) are copied unchanged into
  `srn_placeable` but for their texture names, with their walk files, as `placeables.2da` rows 22918–22977 labelled
  `[lpat]`. Ivy, roots, floor mats, the wall roots, the werewolf head and the bookcase were left out.
- Pictures: the packs' own `lpat_*` pictures keep their names. Every other picture the models draw, base-game ones
  (`tcn01_*`, `plc_*`, `ttf01_*` and others, taken from the game's own files) and ones the packs ship under names other
  packs also use (`alchemy`, `st_*`, `pdag_hdec`), is copied under a new `lpx_` name so that no texture of the game or
  another hak is overridden. `docs/placeables/lpat-import.json` maps each new name to its source.

## Interior restyle, release C (`srn_t_udp2`, `srn_t_tfb01`, `srn_t_tbx78`, `srn_t_nac01`, `srn_t_srx02`, `srn_door`, `srn_placeable`; 2026-11-27)

The textures of the four interior families were made again by `tools/tilekit/material.py` from
`docs/tilesets/srx02/materials-c.json` (112 textures) and moved into the packs by `tilekit apply`; the old TGA and DDS
copies are deleted, and a name another pack also holds is written there too (`hakbuilder.json` expected overrides).

- Master (25 textures): CC0 scans from [ambientCG](https://ambientcg.com/) (1K JPG), tinted, graded and stained:
  Carpet012, Concrete034, Concrete047A, Concrete048, CorrugatedSteel007A, Fabric026, Marble012, OfficeCeiling001,
  PaintedPlaster017, Rust009, Tiles040, Tiles107 and WoodFloor051. The fetched archives and their hashes are recorded
  in `tilekit/masters/fetched.json` of the shared tool root.
- Layout (31): the original picture's own layout kept, with the grain of one of those scans laid over it.
- Upscale (56): the original picture (or, where the pack shipped a standard DDS, that picture: the Modern Interior
  redraws of release B and a few source pictures) enlarged in code, with relief and maps derived from it.
- `tfb01_flood` (the hanging banners, a small device face, wood and cork) is drawn in code by `tools/tilekit/drawn.py`
  from the CC0 scans Fabric026 and WoodFloor051; the banner's emblem is invented.
- `tfb01_ceilpl` and `tfb01_ceilti` are copies of srx02's own ceiling textures (`srx02_clgplas`, `srx02_clgtile`).
- `udp2_msc_clg` has a glow map over its light panels; `udp2_msc_clgo` is its material without the glow map (the
  panels switched off), written by `tilekit roomlights --materials`.
- `srn_t_srx02/srx02__ref01.tga`, the set's reflection picture, is drawn in code (`drawn.reflection`).

Models: the Modern Interior tiles open to the sky have ceilings made in code (`tilekit ceilings`,
`docs/tilesets/tfb01/ceilings.json`); the room light fittings of the four families and of the prefab rooms are
switched by the third tile loop (`tilekit roomlights`, `docs/tilesets/srx02/lights.json`): each lit mesh keeps its
geometry and gains an unlit copy. The four family packs now ship compiled by NeverBlender, their ASCII models kept in
`sources/<pack>/` (`compile --adopt`); in `udp2` node names were made unique (`tilekit unique`) and in 21 `tfb01`
sources plain material lines inside animations, which the compiler leaves out, were removed. No walkmesh changed.

## Interior caverns and sewers, release D (`srn_t_sxc01`, `srn_t_sxs01`, `srn_2da`; 2026-11-28)

- `srn_t_sxc01` (72 models) is a copy of Neverwinter Nights: Enhanced Edition's base tileset Beholder Caves `tib01`,
  and `srn_t_sxs01` (187 models) of its Steamworks `tsw01`: tile models, walkmeshes, set file and palette, with
  `srn_2da/sxc01_edge.2da` and `srn_2da/sxs01_edge.2da` from their edge tables. They are derivatives of NWN:EE stock
  content, made by `tilekit base` (`tools/tilekit/based.py`). Every model and node named for a tile is renamed
  (`tib01_a01_01` to `sxc01_a01_01`), so the stock tilesets are not changed in any module that loads these packs.
  tib01's compiled models were decompiled by NeverBlender. tsw01's models ship in the game as NWmax ASCII and are
  copied as they are. Both packs ship compiled by NeverBlender, with their ASCII in `sources/<pack>/`.
- Their area-map pictures are copies of the game's under the copies' names (`mi_sxc01_*`, `mi_sxs01_*`). Their
  textures are restyled copies under names of their own (`sxc01_*`, 7; `sxs01_*`, 42), each with a material and its
  maps: the game's pictures (derivatives of NWN:EE stock content, read from the install) with grain, relief and
  roughness from CC0 scans from [ambientCG](https://ambientcg.com/) (1K JPG): Rock020, Rock035, Rock037 and Rock048
  (fetched 2026-11-28 for release D) and Bricks032, Concrete034, Concrete047A, CorrugatedSteel009, DiamondPlate008A,
  Fabric026, MetalPlates013, Planks023A and Rust009 (listed above). The specs are
  `docs/tilesets/sxc01/materials.json` and `docs/tilesets/sxs01/materials.json`. Textures the copies leave as they
  are (plain black and gradient pictures, Steamworks' procedural fog, water, molten metal and panel, its decals and
  skull) and models other tilesets share (`tall_*`) stay the game's. A licensed NWN:EE installation is required.
- Seven of the sewers' brick textures (`sxs01_wallm01`, `sxs01_wall01`, `sxs01_wall01a`, `sxs01_wall02`, `sxs01_wall02a`,
  `sxs01_wall09`, `sxs01_pillar3`) were drawn again, damaged and worn with missing bricks, by the local Qwen image edit model
  (`qwen_image_2.1_int8_convrot`, on the shared ComfyUI) from the game's own pictures, as the srx02 home textures were
  (list and each picture's seed: `docs/tilesets/sxs01/redraw.json`; user, 2026-11-28).
- The ceilings over both copies are made in code (`tilekit ceilings`: rounded rock over the caverns, brick cross
  vaults over the sewers) and draw the copies' own rock and brick textures.
- `srn_2da/doortypes.2da` rows 274-281 are copies of the base game's rows 106 (TIB01) and 209-215 (TSW01), keyed to
  `SRX02` for the caverns' and sewers' door hooks. The caverns' set declares the `Room` terrain that tib01's tiles
  use and its set never names.

## PBR Phase 1 pilot companion pack (`srn_plc_pbr`, 2026-11-29)

Contributor: SRN project operator with Antigravity (`tools/tilekit` + local MoGe-2 normal bakes on the shared ComfyUI).
`srn_plc_pbr` holds the Phase 1 pilot PBR materials (`.mtr`), de-lit colour maps (`.dds`), and normal/shine/roughness/glow maps for 10 `srn_placeable` props (`docs/pbr/phase1-placeables-materials.json`), derived from the existing `srn_placeable` textures whose provenance is recorded above and tracked by hash in `sources/srn_plc_pbr/bases.json`.

## Published head library review (`srn_head`, 2026-12-22)

Contributor: SRN project operator with Claude (`tools/heads/plt_repair.py`, `tools/heads/head_normalize.py`).
All 118 heads in `srn_head` were repaired and normalized from their own published MDL and PLT files. No new source,
generated image or outside asset was used, so each head keeps the provenance recorded above. The specs, the plan and the
old and new hashes are in [docs/heads/library-review-v1](docs/heads/library-review-v1/README.md).

## Neck skins of the published bodies (`srn_body`, 2026-12-23)

Contributor: SRN project operator with Claude (`tools/heads/neck_tone.py`).
The twenty `neck001.plt` files were rewritten from their own previous bytes at the chest's shade. No outside source was used, so
they keep the provenance recorded for the bodies. See [docs/phenomorpher/neck-tone.md](docs/phenomorpher/neck-tone.md).

## Garment neck textures (`srn_armor`, 2026-12-23)

Contributor: SRN project operator with Claude (`tools/heads/neck_tone.py garments`).
`pmh0_neck003.plt`, `pmh0_neck005.plt` and `pmh0_neck006.plt` are derivatives of the Neverwinter Nights:
Enhanced Edition textures of those names: the skin texels are brought to the body neck's shade, every other texel is the base
game's. They keep installed-game authorship, replace the stock look in any module that loads the pack, and need a licensed
NWN:EE installation. Source and output hashes are in `docs/phenomorpher/clothing/srn-armor-assets.json` under `textures`.

## Large copies of 23 published heads (`srn_head`, 2026-12-23)

Contributor: SRN project operator with Claude (`tools/heads/large_heads.py`).
`pmg2_head001` to `013`, `pfg2_head001` to `009` and `pfh2_head028` are the published `p??0` heads of the same numbers with only
their model and node names changed; two published Troll textures are also kept under the names `pmg2_head001` and
`pfg2_head001`. They draw the published textures and keep the provenance of those heads. In a module that
loads the pack they replace the base game's Large heads of those names, and none of the base game's data is used. See
[docs/heads/large-body-heads-v1.md](docs/heads/large-body-heads-v1.md).

## Aircraft, a containment pod and plants built in code (`srn_envprop`, `srn_2da`; 2026-12-24)

The last seven props of the operator's concept sheets that no pack held join `srn_envprop` as placeables, each with a row
appended to `srn_2da/placeables.2da` and a blueprint offered through `srn_placeable`'s `placeablepalstd.itp` (models
`ek_bk_*`; operator, 2026-12-24: "try to build the rest in code"). No existing row changes.

Origin: the shapes are original work, built in code as the batch of 2026-12-21 is (`envkit built`,
`tools/envkit/sets/blocks-built.json`), and their paint is drawn in code after the sheets, without a picture model or a
Meshy task. One part is not new: the pod's sleeper (`tools/envkit/sets/figures/sleeper`) is made in code out of models this
repository publishes already, the Human male body (`srn_body/pmh0_*001`, the c8 bodies) and the head `srn_head/pmh0_head090`,
whose origins are recorded with them; they are fused, posed, reduced and dressed anew. Maps are 2048 pixels on the aircraft
and the pod and 1024 on the rest.

- **Centennial Airport, Cargo Jet** (28 m long, 26.5 m across), **Executive Jet** (17 by 15.3 m) and **Cargo Tiltwing**
  (15.4 by 17.6 m): parked, their doors shut; they cannot be entered and do not move. They bear no airline's name. Each
  blocks at its body and at what of its wings and engines hangs under head height, so one walks under the rest.
- **Apex Plasmids, Containment Pod** (2.74 m): a sleeper in a medical suit, with a breathing mask,
  hangs in a glass tube between two lit plates. Plates and panels glow and it casts a green light.
- **Draco Foundation, Bamboo Plant** (2.44 m), **Ghostwalker Compound, Planter with Conifer** (2.74 m) and **Koshari
  Trading House, Planter with Agave**: solid leaves and branches, not crossed pictures of a plant; they do not sway.

## Council Hall props built in code (`srn_envprop`, `srn_2da`; 2026-12-24)

Thirty-five props of the Council of Denver's administration hall (`tools/envkit/sets/council-hall.json`, sheet 62), rows
23444-23478, appended to `srn_2da/placeables.2da` and a blueprint each offered through `srn_placeable` (`ek_bk_ch*`; the user
lifted the kit's hold on 2026-12-24: "Start Council Hall"). No existing row changes.

Origin: the shapes are original work, built in code (`envkit built`, `tools/envkit/sets/blocks-built.json`), and all their
paint is drawn in code after the sheet: no picture model, no Meshy task and no outside source had a part in them. The
Council's emblem, a mountain in a laurel, is drawn in code too; the lettering is set in Bahnschrift, a font of Windows, and only
its picture is shipped. The flags of the United States and of Colorado are drawn from their public patterns. The ready-made
models once offered for this sheet were not used. Maps are 1024 pixels.

- **Outdoors:** Entry Canopy (7.4 m, walked under, its ceiling and posts lit, casts a warm light), Facade Sign, Crest
  Plaque, Round Seal, Facade Light and Civic Lamp Post (both cast a warm light), Lit Planter, Council, US and Colorado
  Flagpoles (6.6 m; the flags do not move), Drop-Off Marker, Folding Barricade, Pavement Seal (laid underfoot), Direction
  Sign, Site Map Board, Emergency Call Box, Banner Bracket.
- **Banners:** CAS, UCAS, PCC and Sioux Nation, each as a Hanging Banner for a wall and as a Banner Stand.
- **Indoors:** Reception Desk, Chamber Desk, Speaker Podium, Wall Screen, Lobby Directory, Overhead Sign, Side Table with
  Lamp (casts a warm light), Records Shelving, Records Boxes, Translation Console.

Twelve more props of the sheet repeat ones the packs hold and name those instead: a guard booth, a kiosk, an awning, a
loading door, a speaker, a roof beacon, a wall floodlight, a second bracket and four desks.

## Rail track pieces built in code (`srn_envprop`, `srn_2da`; 2026-12-24)

Eight pieces of loose railway track a builder lays (`tools/envkit/sets/rail-track-game.json`, `ek_rt_*`), rows 23479-23486,
appended to `srn_2da/placeables.2da` and a blueprint each offered through `srn_placeable` (the user, 2026-12-24: "we'll need the
track pieces"). No existing row changes.

Origin: original work, built and painted in code (`envkit track --piece loose|parallel|switch-left|switch-right|crossing|curve|
buffer|service`, seed 0; `tools/envkit/trackkit.py`) after the track modules of the rail freight yard's sheet, on the gauge,
rails, sleepers and ballast of the depot's own track (`tools/envkit/track.py`): no picture model, no Meshy task and no outside
source had a part in them. Maps are 2048 pixels; seven of the pieces show the straight track's pictures.

- **Straight Track, Parallel Tracks** (5 m apart), **Switch, Left**, **Switch, Right** (motor and a lit stand), **Track Crossing**
  (60 degrees), **Curved Track** (30 degrees, weeds), **Buffer Stop** (5 m long, a lit red lamp) and **Service Track** (an
  inspection pit with lamps, a signal, a hose cabinet, and a loading gauge whose floodlights cast a warm light).
- Track is walked across; only what stands above the knee blocks: the buffer stop, a switch's stand and motor, and the
  service track's posts, signal and cabinet. The pit is painted and 0.3 m deep under the rails: a placeable cannot cut the ground.

The service track leaves out the grey container the sheet stands beside it: the packs hold two.

## Five street fronts built in code (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`, `srn_envprop`, `srn_2da`; 2026-12-29)

Five small buildings of the FRFZ concept sheets, the first round of the remaining buildings (user, 2026-12-29: "Start with
Happenstance"; `docs/envkit/buildings-plan.md`). Each joins the packs twice: as a 2 by 2 tile group in `srn_t_common`,
listed in the city and suburb tilesets and the unified set, with door type 58 at its front entrance, and as a placeable
in `srn_envprop`. They are the Talismonger (`SF_Talismonger`, `ek_sf_talis`, 9 by 9 m, walls 4.6 m), Casquilho Imports
(`SF_Casquilho`, `ek_sf_casq`, 10.5 by 9 m, 4.5 m), a corner office drawn from the Focused Consulting sheet with no name
on it, so that it serves other firms (`SF_Focused`, `ek_sf_focus`, 12 by 10.5 m, 5.2 m), the Lone Star precinct
(`SF_LoneStar`, `ek_sf_lone`, 13 by 10.5 m, 5.4 m) and the Happenstance nightclub (`SF_Happenstance`, `ek_sf_happ`,
15 by 13.8 m, 6.8 m); the placeables carry the same names with an `x`. In its group Happenstance wears the neon sign,
the martini glass and the entrance canopy already published as placeables (`ek_hs_sign`, `ek_hs_martini`,
`ek_hs_canopy`; their origin is in Happenstance's own section); the placeable `ek_sf_happx` is the bare building.
No existing row or tile changes.

Origin: the shapes are original work, built in code by `tools/envkit/building.py` from the measures in
`tools/envkit/sets/street-fronts-building.json`; no new generated model goes into them and nothing was sent to Meshy.
Their paint comes from flat square-on elevations drawn with OpenAI's image model through the Codex CLI from the
operator's concept sheets (`52_talismonger_and_enchanting_shop.png`,
`37_casquilho_imports_antiques_and_specialty_goods_shop.png`, `42_focused_consulting_and_brokerage_office.png`,
`13_lone_star_precinct.png`, `61_happenstance_nightclub.png`). Roughness is one value and the relief map is worked out
from the colour. All maps are 2048 pixels.

The pictures as drawn, by sha256. Talismonger: `t-front.png` (1760 x 894) `497eacfe53fabc1a7f4ac133b406494d97dbdf171e216f9385588cb12e778df7`, `t-side.png` (1754 x 896) `ebd1e5ce4f4fc9e20563af6faffecd0b3a713705761dfe231e93128f9754ff6c`, `t-plain.png` (1756 x 896) `1bb0d9ed1465251a4b3dd4af32015341ef69e86f5854af3e96ff2b8e21c19768`, `t-sign.png` (2153 x 730) `acae44754dfec01c1ca9bf4ea50e23211f786acf5c1efd56336e2d0e7772d7f9`, `t-banner.png` (1093 x 1438) `aae1af13680b232a66d2ffc531034d8d621da92cc75d6d89b01122b7402c9b9e`. Casquilho Imports: `c-front.png` (1918 x 820) `836bbf74be142c59fea55d91f72554ad020f76a28cdd29bfafa47276a78ca8a8`, `c-side.png` (1774 x 887) `60ae1d95675310072894c7bac05ab4b152e324e2db9b1cf0d532eb7de6b1842c`, `c-plain.png` (1914 x 822) `2e0dfc3b2765209e9d9d2e5a79a194e85c27f8ee5f08a5fb4d25f822480d4459`, `c-banner.png` (841 x 1870) `7c391be173286bda81dca2bb54435d79a8fdde7c9b451872685ef4ff952120d3`. Corner office: `f-front.png` (1906 x 825) `c88fe7e6a40f846017b6def8755a3d4b76783690712e57606b1a5cd170f0d310`, `f-side.png` (1783 x 882) `0ca6148c5cbf55a11ec0c515904fbae85b075f84f64b8910a44c33c2b904b41b`, `f-rear.png` (1906 x 825) `5ca7dd0ca417e99c36e354f2623595d0269688440e9e92e778c968d5a2ee972a`. Lone Star: `l-front.png` (1942 x 809) `61ac12f10b6369ec65f9b578bdca25515a60ab1467e3b5e896cf2d842344ee04`, `l-side.png` (1747 x 900) `a4ae930328851a6f15dfdd9c09cfeaab314d19f116f3174f8c57235e9c0fb661`, `l-rear.png` (1947 x 808) `85667203c8a6651b1d0d99a48e90b53c830dae99baec3d790dda824ffe3b355f`, `l-sign.png` (2172 x 724) `191d683bf7c5820bbcf03dc9f0c2caf5bf648d119550e8961b3b3d77032257ba`. Happenstance: `h-front.png` (1859 x 846) `8be0ab9e959bca00d2d7b420383eddf64b8d3ecca21eeb94847a20594b222c24`, `h-side.png` (1983 x 793) `40769778bcbff727d2a5468d023f6cadaaa6141cb00a3abf5e85148d48d2f55a`, `h-rear.png` (1864 x 844) `01490febb4c82254c1fed34c6bc140b2f904eafaad1df88c63ad8cd13041d8a9`. Shared pieces: `k-hvac.png` (1642 x 958) `2f64b06a08f7508853c7cd1c961bb60ed58cabd87b999d254c4aeae60d757262`, `k-hvactop.png` (1536 x 1024) `c7a3f746c4c11b92831f305252e2654fa797758fe584643cb4fc1cfd14ec69c3`, `k-cabinet.png` (1024 x 1536) `31a4f2915ef318d54b1cd6284fa3510b883bd2c8cb54f1555ad5c67848749b41`, `k-acwall.png` (1447 x 1087) `317bc4af58b0dc273188301c3a4e57a97935c370b0b94fe304cfd74102651b46`, `k-lantern.png` (887 x 1774) `71ac9d05d29681ae821ff84d3bc1bd49bfdd56754af770cc277a6c8ad3449128`, `k-tar.png` (1254 x 1254) `90bed1dc628cf83d3f1b595f481ccb92e17b4159ebb228abf1f805937eb749e1`, `k-metal.png` (1254 x 1254) `3c0401330bd3bc54db4d17481602f7f2daeb0f6fe560c43150c56448b0d03b3a`.

Checked in the client on 2026-12-29: each group in the city tileset by day from all sides and by night, its lights put
out and on again, with walkers sent to its door and round it, none short; and each placeable, four by day and
Happenstance's by night. The light at Happenstance's door was softened after its walk and seen again by night. The thin glowing lines round some windows
were taken out the same day, and the five placeables seen again by night; Happenstance's back windows are dark glass. The corner office was then rebuilt with its
parapet lined, so that its upper windows light to their tops, and its placeable seen by night again. Not checked: the suburb tileset, the doors' transitions, and painting in the Toolset.

## Imported placeables taken out (`srn_placeable`, `srn_plc_pbr`, `srn_2da`; 2026-12-29)

218 pieces of the MDRNEE placeable import that do not fit the setting were removed (the user, 2026-12-29: "they can stay if they
fit the setting ok enough"; "Draft it" for 173 of them, "Yes to both" for the other 45). `docs/placeables/withdrawn.json` lists
each model, its rows and why.

- Removed: 218 models, their 145 walkmeshes and 219 blueprints, and 1,785 pictures, materials and texture settings that nothing
  else in the packs names (318 files in `srn_placeable`, 1,467 in `srn_plc_pbr`; about 373 MB).
- The 220 rows of `srn_2da/placeables.2da` are blank and keep their numbers. No other row changes.
- This is a choice about the setting. It records no permission for, and no claim about, the pieces that stay.

## Five more buildings built in code: three checkpoints, a clinic and a nightclub (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`, `srn_envprop`, `srn_2da`; 2026-12-29)

The second round of the remaining buildings (user, 2026-12-29: "start round 2 once it's merged"; `docs/envkit/buildings-plan.md`), and the rest of its first
group. Each joins the packs twice, as the first five did: as a tile group in `srn_t_common`, listed in the city and suburb tilesets and the unified set, with
door type 58 at its entrance, and as a placeable in `srn_envprop` under the same name with an `x`. They are a nightclub (`SF_Club`, `ek_sf_club`, 2 by 2 tiles, 15.5 by 13.5 m) and
a sports clinic (`SF_Clinic`, `ek_sf_medic`, 3 by 2, 22.7 by 14.8 m), both with no name on them so that they serve other firms, and the UCAS border checkpoint (`SF_UCAS`,
`ek_sf_ucas`, 3 by 2, 28.1 by 13.1 m), the Pueblo Corporate Council's customs station (`SF_PCC`, `ek_sf_pcc`, 3 by 2, 22.3 by 13.8 m) and the Sioux checkpoint
(`SF_Sioux`, `ek_sf_sioux`, the same shell in its own paint). The lanes under the checkpoints' roofs are open: one walks through them. No existing row or tile changes.

Origin: the shapes are original work, built in code by `tools/envkit/building.py` from the measures in `tools/envkit/sets/street-fronts-2-building.json`; no generated model
goes into them and nothing was sent to Meshy. Their paint comes from flat square-on elevations drawn with OpenAI's image model through the Codex CLI from the operator's concept
sheets (`41_weekday_eclipse_nightclub.png`, `43_aurora_village_sports_medical_center.png`, `18_ucas_sector_border_checkpoint.png`, `15_pueblo_corporate_council_customs_station.png`, `20_sioux_sector_border_checkpoint.png`). Put together from those drawings: the walls that turn a corner, the sides of the clinic's entrance hall (a plain length of its drawn rear wall, repeated), the PCC and Sioux office fronts (one drawn row of windows, set in each one's
own patterned wall), and plain adobe out of a drawn wall. Service doors drawn three metres tall were made 2.35. Made in code: the solar panels, and the lettering of the PCC and Sioux roof bands
(set in Arial Black). Roof units, cabinets and roofing are the first round's pictures. Roughness is one value and the relief map is worked out from the colour. All maps are 2048 pixels.

The pictures as drawn, by sha256. Nightclub: `e-bay.png` (1991 x 790) `c96f9c5067f6aa67eb9a048fe82f40477db45255bc87c911c9e6b443af0a1de0`, `e-front.png` (1701 x 924) `9ac78e91ecef1c97dbc1227887557ef0f380721ef966b040483f0cdfbe93e994`, `e-marquee.png` (1926 x 816) `e1398d8cb2c78b1e1ebfc4d3d8dcadc2994ac705aaca9943bbd790e1bba20a9b`, `e-plain.png` (1630 x 965) `52f2daeba703b647dd54fc7865d24961963a7a9b2da353d78ee302993218b452`, `e-poster.png` (940 x 1672) `7600bc0c952f27c07fc87cad3b5cfc3b36e71579561ec6ddd189c711065c969c`, `e-rear.png` (1701 x 925) `500e795143269a1c6d18f7dad5294cad0d37c1b04070ec1e6367702cec1cce8c`, `e-side.png` (1631 x 964) `f7d730e752ff6904551b14a68ac6ddeafa71bb6084c3a3b6f89ab72246afd306`. Clinic: `m-bay.png` (1392 x 1130) `bab56f6a42f7e3163dac11ea992ec00ae5f483cab19a23f9fc02d06b9c27a19c`, `m-bayside.png` (1902 x 827) `f2f1110b5f37a8b118ca377787ed940c378f0999cc81cd81432e575d3071ffc7`, `m-front.png` (1254 x 1254) `5329ee54501de770206234899b2bcbea5d0b7cdf1271d581c0d68eda26c419a0`, `m-glass.png` (1706 x 922) `62221f8bdae60601c057dd6fa430ab291ec988ebbb2c707191339505e1f58fe0`, `m-rear.png` (2243 x 701) `8d391186c1709abea4a029bbca7980881561a02fce912986b7730a8bce331903`, `m-side.png` (1591 x 989) `43cccce3d7f0d6b653642bbcb9022e57c6358d6b95f4ff296f3c3c5f33fc3ee6`. UCAS checkpoint: `u-booth.png` (1182 x 1330) `55e60030a478d60503ca49eb855c4037c6369ef2d2a046a921a719e5926f184d`, `u-cargo.png` (1993 x 789) `b0244dfc339fd2fb71a10181f2dab873d20cf12018c14065c573a3f030b0f422`, `u-cars.png` (1994 x 789) `04b6878a4f1822c9f90ba5328fd5c8007f25d758d7b74c91d166afc36ac89b34`, `u-fascia.png` (2172 x 724) `b27f4d18dd40e9d730a71430558bdab40e5204d0aee0a230eaefc7f56e2339e3`, `u-front.png` (1130 x 1392) `6dd9b9f6d5599623f9f1fef432e2902ed23ec64e5727110b5a815a84562a4b2b`, `u-garage.png` (1375 x 1144) `91522e49b02865d3009c627a12692c359b795b40059c2fdc649fb2ae67dcf7b9`, `u-garside.png` (1671 x 941) `08f30b8b24faa07d4d1c9731ccc23522bd64211a04a94cf9a36a460fd903305b`, `u-panel.png` (916 x 1717) `ac947db11b2da2817711993c21c855f3bc30db1a819c1a7be2d91eba9936e2a4`, `u-rear.png` (1130 x 1392) `db3d49d44b0d3f1ea05635cbc0e994108f464f2a548a3fc10c109d7fd6516cb3`, `u-screen.png` (1505 x 1045) `5d31e62e1dc8b5818269180865407128728986c39d16b1977ec312f6b8661d98`, `u-side.png` (1315 x 1196) `57b1b8ee14e595c24a6aa291f926e1c7e3f40512d208c73d3ddf38991821682d`, `u-sign.png` (2172 x 724) `3c050409c63cb23fd8c3f0495dd3272f7bb6588025aa943a83cde434ab11e078`, `u-soffit.png` (1254 x 1254) `f45f240f0e7ae96a493b7b43c774b596cf5ea42f240651dadd5e3baf4f29efed`, `u-walk.png` (2172 x 724) `f59b86e3bce75fabf88d4bb1760499d27e7be22ecf63b8a5f8a9417476a74f37`. PCC customs: `p-cargo.png` (1995 x 788) `cf11e97c8f606ead6f10920f04061aebdb13445ef2bc1ec03d196e1085188ed9`, `p-crest.png` (1254 x 1254) `672326b4fdeb789f7ae3cba498d9bd51c6df8f6971c1a2a950faea81cb6d5423`, `p-lane.png` (1983 x 793) `43fcebf8a76880347aa6f45084fe08ecfaa0e8b5de9f58f5f167e55256d1cfae`, `p-pier.png` (1804 x 872) `724e83556f7ad96d93cc129f5aa2df93141abf45a84d2efa4ba1fa2622d8d3b7`, `p-shoulder.png` (1797 x 875) `9ab00239fd8be88dcfeb8d83553073d3298d8a6a4f239ecee88c9e34e8254f9d`, `p-side.png` (1774 x 887) `d5d3d18cc15f7ae0418cab95c7c447eccded50f01c560838273bf6147b26c6be`, `p-upper.png` (2172 x 724) `96a4fbda0c166731d28fe3dc91dec0fbe35bf29959f349e3cdf3549f6b18d9e2`. Sioux checkpoint: `s-bay.png` (2172 x 724) `105891bf3bc2c3f68ce3b6b7d2e539775db15f91f01234b59730414b6fdd2aee`, `s-closed.png` (1254 x 1254) `2b8ffef55f83668162b6e54efe1f28c106621fd4d51d6df408aa6350d4a19bdd`, `s-crest.png` (1254 x 1254) `b7fc347d678ca8a9e43eb1b37a449ce640fe97ecc57271229e4cdba4ff78d4dc`, `s-lane.png` (1254 x 1254) `a672d9b01799cdcff188060b45269236390118e9d29bfc618ac58281c4249a3e`, `s-pier.png` (1802 x 873) `13db459d1b1643352145f8e3890c7d3875c72c19fe1dc2067290b5fe828e6c6e`, `s-shoulder.png` (1796 x 876) `51ce9a70e2461f1eed1a1341c0a9e8323ed8c7ec072d0f53e9f85ef1abd68567`, `s-side.png` (1774 x 887) `ab89e54a6e9a3bff8700b0f75978d4ee25700860a9689249e308fb5dc79fc837`, `s-upper.png` (2172 x 724) `01166568cc3757f2199f9bc86d71b685025d83b033fe831e6bafb994ab56d16f`.

Seen in the game client on 2026-12-30, each as a tile group by day and by night and as a placeable by day and by night: they look right, their windows, signs and lamps are lit by night, and the tile groups go dark
when switched off. Walkers reached every target around all five and through each of the nine checkpoint lanes. Put right on the way: the white lettering of the lane signs and the nightclub's poster, which
stayed dark; the paint of the UCAS booths, which glowed; and the sides of the clinic's entrance hall, which were a blurred plain grey. The large name boards of the checkpoints have no light of their own.
Changed after that check, on review the same day: on the clinic and the three checkpoints a wall or roof edge of one block lay in the very plane of another block's parapet, where the two pictures would flicker. Those
edges now stand 1.5 or 2 cm apart. Nothing one walks on moved. The four were seen in the client again the same day, by day and by night, as tile groups and as placeables from above: the edges are clean and the lights work. The nightclub's
placeable had shut the ground under its marquee; now only its walls and the marquee's two columns block. Walkers then went under that marquee to its doors, and through all nine lanes of the checkpoints' placeables. One of them,
sent to the UCAS checkpoint's far lane from the other end of the building, took a neighbouring lane and stopped at the booth between: the game's route-finding, for the lane is open, and walkers sent straight in went through.

## Ten area-map pictures the tilesets name (`srn_t_tbx78`, `srn_t_dgt04`; 2026-12-30)

`tbx78.set` and `srx02.set` name seven area-map pictures, and `dgt04.set` and `srx01.set` three, that no released pack held,
so their tiles showed white on the area map. The ten land unmodified, each a 32 by 32 TGA of 3,090 bytes.

- Origin: `mdrnee_tile.hak`, as the MDRNEE tileset import above records it. The hashes equal those in
  `docs/imports/mdrnee_tile-manifest.json`, which is left as written.
- The seven `mi_tbx79_*` pictures were quarantined because no dependency had been proven; tiles 77-83 of `tbx78.set` and
  644-650 of `srx02.set` prove it.
- The three `mird0*` pictures move from `srn_t_vmr01`, whose own set names none of them; tiles 38, 39, 42 and 406 of
  `dgt04.set` and `srx01.set` do. `srn_t_vmr01` stays left out of releases, and nothing else moves out of it.
- Terms: those of the D20 Modern Haks Version 2.2 page (<https://www.neverwintervault.org/project/nwn1/hakpak/combined/d20-modern-haks-version-22>,
  read 2026-12-30), free and open when the consuming project is also open, with credit for the authors' work clearly shown.
  They are not relicensed under the repository's default PolyForm license. The operator cleared these ten under those terms
  on 2026-12-30.
- Credit: the D20 Modern contributors named under the tileset import. The archive's credits name Tom Banjo for Modern Facility
  and Vahnhaunt for its later additions; no source names the author of any single picture.

| File | Pack | SHA-256 |
|---|---|---|
| `mi_tbx79_a01_01.tga` | `srn_t_tbx78` | `588284ca39d79a2c97706f85596d97d6c151f5acdc36df24adec2e6efb15c8c4` |
| `mi_tbx79_a01_02.tga` | `srn_t_tbx78` | `1890f1f550633f35f43752ad8fa333dd929a4b906e86777dd7ef00dfed545373` |
| `mi_tbx79_a01_03.tga` | `srn_t_tbx78` | `6813a672f4797ca648c37d03a4649872b26ed770600d4a7c2f1bdd23297d4056` |
| `mi_tbx79_b01_01.tga` | `srn_t_tbx78` | `588284ca39d79a2c97706f85596d97d6c151f5acdc36df24adec2e6efb15c8c4` |
| `mi_tbx79_b01_02.tga` | `srn_t_tbx78` | `3035cdc92bc3fef8dbf1839a8ff09ae8700ed9336f4720edaa80001f177f3b10` |
| `mi_tbx79_b01_03.tga` | `srn_t_tbx78` | `3d7fc355e4b52a6f4899295059345069bfc2aafbcecde0e75ed0a97a46a89000` |
| `mi_tbx79_c01_01.tga` | `srn_t_tbx78` | `f232a0021ea03e88dc67868fb1804572fa03a7d3aa492c94cab2ccee30f6f39e` |
| `mird01_e19_01.tga` | `srn_t_dgt04` | `51796a30eee4fd4a4aa9307edd8e97d016ecafa47efe8450db51bfd0c241395e` |
| `mird01_e20_01.tga` | `srn_t_dgt04` | `86b4f3cd9221636e7c7cd885755f637110f94fe598368820b12a72701d16a74e` |
| `mird02_w06_01.tga` | `srn_t_dgt04` | `fd5bd799e763168b879b645833052972cbfa0d8eabe241a990087e402a396e6e` |

## Five Free Zone buildings built in code: a liaison compound, a clinic, two gates and a watch tower (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`, `srn_envprop`, `srn_2da`; 2026-12-30)

The first round of the second group of the remaining buildings (user, 2026-12-30: "start group 2 once it's merged"; `docs/envkit/buildings-plan.md`). Each joins the packs
twice, as the first group did: as a tile group in `srn_t_common`, listed in the city and suburb tilesets and the unified set, with door type 58 at its entrance, and as a
placeable in `srn_envprop` under the same name with an `x`. They are Ghostwalker's liaison compound (`FZ_Ghostwalker`, `ek_fz_ghost`, 4 by 3 tiles, 38.3 by 24.2 m), the Evo
clinic (`FZ_Evo`, `ek_fz_evo`, 2 by 2, 15.8 by 13.8 m), the Hub's gate (`FZ_HubGate`, `ek_fz_gate`, 4 by 2, 38.4 by 13.0 m), the CAS border checkpoint (`FZ_CAS`,
`ek_fz_cas`, 4 by 2, 38.8 by 13.3 m) and the Hub's watch tower (`FZ_HubTower`, `ek_fz_tower`, 1 by 1, 6.7 by 6.7 m). The lanes under the gate and the checkpoint and the
clinic's ambulance entry are open: one walks through them. The compound is redrawn with fewer bays than its sheet's 162 metres. No existing row or tile changes, but for the
walkmesh of the first group's sports clinic as a placeable (`ek_sf_medicx`), which shut 17 square metres of open ground round its bay and now blocks only its three wings.

Origin: the shapes are original work, built in code by `tools/envkit/building.py` from the measures in `tools/envkit/sets/free-zone-building.json`; no generated model goes into
them and nothing was sent to Meshy. Their paint comes from flat square-on elevations drawn with OpenAI's image model through the Codex CLI from the operator's concept sheets
(`29_ghostwalker_arcane_liaison_compound.png`, `07_evo_biotech_and_augmentation_clinic.png`, `19_cas_sector_border_checkpoint.png`, `47b_hub_access_buildings.png`). Put together from those drawings: the walls that repeat a bay, the clinic's rounded corner, the
sides of the compound's hall, and the cabins, one drawn side on each of theirs. Lane signs, booths, roof units, cabinets and roofing are the first group's pictures. Roughness is one value and the relief map is worked out from the colour. All maps are 2048 pixels.

The pictures as drawn, by sha256. Ghostwalker compound: `g-annex.png` (2142 x 734) `0ab5c02d0090c73b6e9c48c4de14c156d46457a612c1f56e8639fc19be4c9d9b`, `g-arch.png` (1254 x 1254) `fe0a13578a11b0a0924eceba4f5e51a603b3d737baad5603dea23c1835411b32`, `g-banner.png` (724 x 2172) `d260ad2f1e160deb9bbf3f7a813a9e0d90f1d91add549e8cf0dc013420b15c3d`, `g-bays.png` (1561 x 1008) `6124d04fb07ec8191e1bc41d88f5418a96dc434573c8c5caeb6f098c28c3c4b6`, `g-dome.png` (822 x 1914) `03f42d2082ce9edd3cc36f022acecc00fd3be0d1498a5bf63188df319403a8fa`, `g-stone.png` (1254 x 1254) `c10e3f7ca73f04134d4b8d60e341930624a4d5737c091bf5afbf20e618925dd6`, `g-tower.png` (764 x 2059) `4b9958ee766714acbe4ab84b077f18a2f80507bc9e54c1e8cc852e2107973be9`. Evo clinic: `v-canopy.png` (2079 x 756) `57f114e4db1f6821f5915a3786d4a5d69557700342392665af18151cb97b9ba5`, `v-dna.png` (841 x 1870) `c300202ddd706ecf673f7b3fcbc4603c6d4b3efa445b10a0f2209fa14f113c54`, `v-front.png` (1515 x 1038) `58375b52304ab16a747b75e61c0d1d482be4374f37d854054b6f8168ceaed3e9`, `v-lab.png` (1190 x 1322) `0ba78b974d4500306713d5c855c94949358fb366e36bce6dee41224b5499387f`, `v-labrear.png` (1190 x 1322) `ab09a4ba2f1e90df8441c9902059d15a5ef9566a3ac1f3d53950bcf36658e93f`, `v-labside.png` (1397 x 1126) `3fe9694d4d596dac569f625f479ec05072d8660d99d41119b691d9d88557a848`, `v-plain.png` (1591 x 988) `0b3b14a684ffa382f63613a49f9a2bb1cd8a64cd2acfafc3d67d8f69eb638b78`, `v-rear.png` (1650 x 953) `a665baf4c613090fe160578b9d741d6fb7ab5ab01de5b150c7c39346f6d645d0`, `v-sign.png` (2172 x 724) `a17816cd0e43d66d23a888d2327c5a7a4f3141887c4b631b7387a3307d220cc4`. CAS checkpoint: `c-badge.png` (1890 x 832) `94a274962b14b5e8a35b8daeff8e152bcb80fc1bfb0491e62ff3113a32e61ac1`, `c-banner.png` (1583 x 994) `2e56f3954de96e9638e5e1e02d4574e09c6ce0761732ef7366dcd33b24a0e5c3`, `c-fascia.png` (2172 x 724) `ee81080aaea4cd15cdbcd92205597f4f4eab435c417e2e34adf5756e29fd20f2`, `c-garage.png` (1457 x 1080) `9f0659443abd24703cb07a05e8c09f7e962c955edb7d8b2469418227b85b9d2f`, `c-garside.png` (1780 x 884) `3c7ae5c6a2f945be83b66461a1f96625274ac223a55ffd0a565a4cf413e40ad0`, `c-office.png` (1938 x 811) `56b7e1fc644d9aa09c8efe3e073573adbdba913f6b9af615b8e3900b4d9fb04b`, `c-rear.png` (1938 x 812) `dfad6be87fdaa4b80f3c3551fd2e4a4b81530e790a85f154f41ce6d3e97e6a8b`, `c-shaft.png` (987 x 1594) `e6f0f0e34f5ff9a1bf230f6fc8030edfb942729ef486c54c777d40509d731012`. Hub gate: `h-crown.png` (2172 x 724) `7e943115379edc5a6fb5cefa5e1c1e3287858476d4e7f44b87a23e420b49c3e6`, `h-deck.png` (2172 x 724) `b2b19a069b43f435922c090d67ed757d0ce1e1e68469d12e8de963903f535c54`, `h-end.png` (987 x 1593) `d534deb7b64f03cd860206d367a846e4fbbe2ecfe11d51b07066e56fd9a49bc0`, `h-endside.png` (1473 x 1068) `639fe1106c3d4392a7d7e5196aceaddfca51a1d4ed4985423b9771d3951d484d`, `h-logo.png` (2172 x 724) `bc222e21ee8a5601f504e16f221c618bc3112a417fef64c164ec10e0b688eead`, `h-pier.png` (742 x 2120) `e52c4990face70e4c84459a9bec5b6d4efe7c93e285d2d82939c6781535350c4`, `h-sign.png` (2172 x 724) `763f0514c5dc3e899cccc5873b2009ef3c0194426a34fad9094f40795a353250`. Watch tower: `t-eave.png` (2172 x 724) `1260eab4b7394978cfd2f2f3de681caee915f3ab57bba8b2e4acc8b54cd8aac6`, `t-plain.png` (987 x 1593) `fd5d99edaeb728fab1022c933aa5336c22500b3bf6d7aeb1fc7b5ee1788dbc35`, `t-shaft.png` (987 x 1594) `203de9570414b62765cf16668f7e148f5185240289b965cbed3aa806bd209a95`. Both cabins: `k-cabin.png` (2034 x 773) `30927d2627dafc9c56ed86a5f7fc6dfd57806011579dacad5da06f10b5d02b97`.

Seen in the game client on 2026-12-30, all five as placeables and as tile groups in the city tileset, by day and by night. Walkers went through the gate's four lanes and the
checkpoint's three, under the clinic's canopy and to its lobby door, in both versions, and into the strip beside the checkpoint's office from the next tile. A first look at the night
pictures had the gate's name, the clinic's helix and the compound's sigil lit only at their rims, and a door jamb and two joints of stone lit that should not be; both were set right and seen again.

## Four more Free Zone buildings built in code: a parking garage, a coffin hotel, a DocWagon station and a platform canopy (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`, `srn_envbuild`, `srn_2da`; 2026-12-30)

The second round of the second group of the remaining buildings (user, 2026-12-30: "start group 2 once it's merged"; `docs/envkit/buildings-plan.md`), and the first in the second
props pack, `srn_envbuild` (user, 2026-12-30: "New pack"; `srn_envprop` is near its limit). Each joins the packs twice, as those before did: as a tile group in `srn_t_common`,
listed in the city and suburb tilesets and the unified set, with door type 58 at its entrance, and as a placeable in `srn_envbuild` under the same name with an `x`. They are a
parking garage with no name on it (`FZ_Garage`, `ek_fz_park`, 3 by 2 tiles, 20.3 by 17.4 m), the Coffin Hotel (`FZ_CoffinHotel`, `ek_fz_coff`, 2 by 2, 13.5 by 12.1 m), a DocWagon
response station (`FZ_DocWagon`, `ek_fz_doc`, 2 by 2, 16.9 by 14.4 m) and Union Station's platform canopy (`FZ_UnionCanopy`, `ek_fz_union`, 4 by 1, 38.0 by 9.0 m, no door). One
walks under the garage's lowest deck, between its pillars, and under the canopy. No existing row or tile changes.

Origin: the shapes are original work, built in code by `tools/envkit/building.py` from the measures in `tools/envkit/sets/free-zone-2-building.json`; no generated model goes into
them and nothing was sent to Meshy. Their paint comes from flat square-on elevations drawn with OpenAI's image model through the Codex CLI from the operator's concept sheets
(`33_denver_parking_garage_and_skybridge.png`, `53_coffin_hotel_and_runner_safehouse.png`, `11_docwagon_emergency_response_station.png`, `26_denver_union_station_cas_hub_border_and_transit_facility.png`). Put together from those drawings: the walls and bands that repeat a bay, the hotel's shop under its
storeys, and the station's name and bays over each other. The cars drawn on the garage's inner walls were taken out (user, 2026-12-30: "remove
the painted on cars from the parking deck"): the plain wall over them goes on down. The garage's lit P is set in Arial Black. Roof units, cabinets and roofing are the first group's pictures. Roughness is one value and the relief map is worked out from the colour. All maps are 2048 pixels.

The pictures as drawn, by sha256. Parking garage: `p-band.png` (2172 x 724) `0c458001e9b791fea5b0ebf7e59f7361bf37787a47b3340e39d9d55829618dda`, `p-deck.png` (2172 x 724) `fd643f7903633cf22abd3672c1a91e0feaae251b214fa0c142f6722eed9a2b74`, `p-lobby.png` (1867 x 842) `8ae07401202ef9af2d1961e42a8863b9cbe19f9e52898fb5f5f8cf26587954f5`, `p-plain.png` (2149 x 732) `6f522f51a3557401a69ad90d91e6043d0872517b637b39262891ccecc7bbda7b`, `p-pylon.png` (723 x 2174) `e6ec6ce3b97fd82bf8a2b70d3e476ac09eaedc462c9dcec97e57b1e3a4cf53d0`, `p-rear.png` (2149 x 732) `385823c27c8d27f398845cd57b6061911fa6126024375f16eaf7de703b12aa4f`, `p-tower.png` (763 x 2060) `311281c3f3584f2b12f51032cedc947c747ee1a247c9d61d26a6814d31537104`. Coffin Hotel: `o-awning.png` (1536 x 1024) `f2b394d7b71b3fd4347cf5fbc4d14c0c432f0105213467d4b741590f24e300ea`, `o-grate.png` (1254 x 1254) `f4bf50dc3298979d02a7a9d22806642b0b2b22f25af61872895b22ab7ef71fa5`, `o-rear.png` (1128 x 1394) `8067eb171524eee2d35fb0d578aa8f9e7cbe69ba6991e4a4d73f10815138d294`, `o-shop.png` (2149 x 731) `6541884c5ac5080087ac328f24ab9eee26119bf9fcb1b26b75a504cc5be01c82`, `o-side.png` (1182 x 1330) `db241293990aa20503dd4bca32bd73b4c24c685d80972bf43dc845157f30c17c`, `o-sign.png` (842 x 1869) `2147ad0a8f6898616bdd64b1ba2ebbc6faf805a2667e4a51d2fe2043857bb5f6`, `o-tank.png` (1254 x 1254) `fa6469e3c17fc618ae3a2756da003846da1dd624ebf8dd14db1f54e8edff60d9`, `o-upper.png` (1322 x 1190) `945950e56e853fd2049d733ab3c01222feaff155c8ebdb2046c50aca301b697e`. DocWagon station: `d-bays.png` (1652 x 952) `75a8c7d079c8c82e85a8a3f32aa904454776a272d589e981e3fdd6b6dc5de055`, `d-clinic.png` (1731 x 909) `4054ef3772a315ab7b9a885664df7bb26e58a522f4336dd1b4aa7e979aeeddc6`, `d-ems.png` (2173 x 724) `937220f69ef4530d8723712216ff28e2f03f7ff26671fee4ac9962f1a246c7a2`, `d-name.png` (2172 x 724) `0583a38f8c0d2212fe4088d1b00fa367a88811dfeb4befefb633cc1e6b59c090`, `d-pad.png` (1254 x 1254) `aaf085b3beff33fa6b16380564cd935895841022a625fa876a94a7523a983165`, `d-padedge.png` (2142 x 734) `582cd9eaff72c9817cd1704e4503d9a8d05150503a3d41c26b513fa70891dd75`, `d-rear.png` (1983 x 793) `c64e2a179458dfbd3cbee60a3d4dbda26180aa9b9a26e69ab7623ab49de56dca`, `d-side.png` (1747 x 900) `f89aafdb548cef77b0fff808ff5a71785f09b2a7a42976d598202dd531dcbd12`. Platform canopy: `n-boards.png` (1254 x 1254) `5f41d8efbbbd302d49fc00810ec780d7c7bd06d2f9e1f921aee1a7bf5b3c82c8`, `n-fascia.png` (2172 x 724) `01cb4860cabbced81771870630130b69444ab4245bd45f21bf779f8a2c49c4d2`, `n-glass.png` (1254 x 1254) `a24c46f51e7eef1359d3194abc7709199339db067b01248fd3d961b9d3184243`, `n-roof.png` (1254 x 1254) `a0c0c0e81c2db70840ec9e27099ce0422c6f950435b0d74205c2093f530be8e1`, `n-sign.png` (2132 x 738) `6da36ffaf124bac8725d36cafd59b9ccf29da0af30a9f958620cb86bbab02ca1`.

Checked in the client on 2026-12-30, by day and by night, as placeables and as tiles in the city tileset. Walkers sent round the tile groups, to their doors, under the
garage's lowest deck and under the canopy arrived, and so did those sent under the two placeables, but for one short walk: straight at the garage's long back wall for the recess
beside its stair tower, which a longer walk from the area's corner reached. After the first look the garage's P, the hotel's neon and shop windows, the station's signs and the
platform's signs were lit whole, their white parts with them.

On 2026-12-31 a review found that the Coffin Hotel's and the DocWagon station's placeables also blocked open ground, the strip beside the hotel's stair and the ground before
the station's bays: both state what they block since (`blocks`), and only their walkmeshes changed. Walkers sent beside the hotel, behind its
stair, under its awning and up to both bays arrived the same day. A second review that day found the hotel's box beside its shop, a metre wide, blocked at both ends only: one block
holds it whole since, and again only the walkmesh changed.

## The Chop Shop, a Free Zone building built in code (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`, `srn_envbuild`, `srn_2da`; 2026-12-31)

A two-storey garage of rusted corrugated steel with one open bay, a small annexe with the office on it and a steel stair up to the office: the tile group `FZ_ChopShop` (`ek_fz_chop`,
3 by 2 tiles, 20.0 by 14.8 m) in `srn_t_common`, listed in the city and suburb tilesets and the unified set, with door type 58 at the annexe's door, and the placeable `ek_fz_chopx`
in `srn_envbuild`. One walks into the bay, 7.4 m wide, 4.3 m high and 9 m deep. The stair is not walked. No existing row or tile changes.

Origin: the shape is original work, built in code by `tools/envkit/building.py` from the measures in `tools/envkit/sets/free-zone-3-building.json`; no generated model goes into it
and nothing of it was sent to Meshy. Its paint comes from flat square-on elevations drawn with OpenAI's image model through the Codex CLI from the operator's concept sheet of the
Chop Shop. Put together from those drawings: the walls cut at the bay's height, and the rear wall without the bay between its two windows. Roof units, cabinets, the water tank and
roofing are pictures of the group's earlier buildings. Roughness is one value and the relief map is worked out from the colour. All maps are 2048 pixels.

The pictures as drawn, by sha256: `s-annexe.png` (1397 x 1126) `a7e1efb87b167af0de65cd1f8cf942e4cb57fffde8c812e846de68e2a5fbae6b`, `s-front.png` (1724 x 912) `e20911ef9ff450a96d902a20d86117dcb2fc325481b40ada4a3085aeaa306134`, `s-inner.png` (1692 x 930) `37548d24f7fbaa003c81fecf77d3e26badb0b424b5b80ac0aafc129c7b44c685`, `s-office.png` (1505 x 1045) `3f94bebbc49ec03163da5b7b51777a3f62d6332b75ba47ed99ea4442d0ce5470`, `s-officeside.png` (1720 x 914) `61071bd7b0eb06f0b89d542ef81fafef7a2fbe0aa2b8e5c74362ac28ecd42e34`, `s-plain.png` (1665 x 945) `898ff6f46730069b4c2a204383b0559c141bc42901778d4e090d13b993f61f9f`, `s-rear.png` (1956 x 804) `ed39af275437ab50d2eba006fe6a2d3ac5b2c79e72b0295ff6679b95d1a1da73`, `s-side.png` (1723 x 913) `54b1accb059d9ad5c74db8a0e350df7415b6a4a27b012ca076a47480e73dcad8`, `s-sign.png` (2206 x 713) `b017c5039925aea1da4a4b4039aa04e1369609bb34fb66c02d90b492ba239730`, `s-tarp.png` (1254 x 1254) `f1a160b2b6f446d77066872b36305077b0c9007c606cf200d9c62919ce56bb3f`.

Seen in the client on 2026-12-31, as a placeable and as a tile group in the city tileset, by day and by night. Walkers went deep into the bay in both versions, and round the
tile group and to its door. A first look the same night had the sign dark after nightfall; it is lit since and seen again.

## Mitsuhama robotics laboratory, a Free Zone building from Meshy (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`, `srn_envbuild`, `srn_2da`; 2026-12-31)

A white and red corporate laboratory with a bowed, glazed upper band, a canopied glass entrance, a taller glazed tower and a low loading annexe: the tile group `FZ_Mitsuhama`
(`ek_fz_lab`, 3 by 2 tiles, 26.2 by 12.4 m) in `srn_t_common`, listed in the city and suburb tilesets and the unified set, with door type 58 at its glass doors, and the placeable
`ek_fz_labx` in `srn_envbuild`. No existing row or tile changes.

Origin: the operator's concept sheet `03_mitsuhama_robotics_fabrication_laboratory.png` was redrawn as two standalone views, the front and the rear, with OpenAI's image model through
the Codex CLI (the sheet `03b_mitsuhama_lab_building.png`, `tools/envkit/sets/mitsuhama-lab-buildings.json`). The operator's Meshy account made one model of the two views through the
pinned `meshy-cli@0.4.0`, as a trial of one large building (user, 2026-12-31: "Send it", then "Use it" of the result), and remeshed it once, to 55,200 triangles
(`mitsuhama-building-lab-a1`, 35 credits). Sent, by sha256: front `4bafddbff245c0536639abb4dd6af2ea0b9e45be830104286ba3e8505be7ed6d`, rear `dc79e11b53fdaac8de5e7fc9bc26b64cdeca76976b6bca4a43faec710da5768b`; the remeshed
model `d67000794200f84ea11d4763b9114add6153e4ebc35c5ce7fdad8584a2a1d582`. Attribution: [Meshy](https://www.meshy.ai/); paid plan, as the Stuffer Shack tile group's entry above records. The Mitsuhama name and marks are the sheet's.

Modifications, all by `tools/envkit` (SRN project operator with Claude; `tools/envkit/sets/mitsuhama-lab-buildings-game.json`): scaled to 13.5 metres, which gives the glass doors a leaf
of about 2.1 metres. The name came back as "MITSCIHAMA": its modelled letters were pressed flat, that stretch of the wall was laid anew as one clean board, and the name was drawn on it
in code, set in Bahnschrift (`tools/envkit/sets/liveries/mitsuhama-lab-sign.png`). A smudged panel low on the tower's side was painted the red of the wall round it. The lamps and
windows came back dark: glow maps made from the model's own colour light the name, the windows, the canopy and door lamps. The colour map is 4096 pixels and the others 2048; the relief
map was made at 4096 and its top mipmap level dropped, so that it stays under the 15 MiB the repository and the download build take (as the user chose for the power station,
2026-12-22).

Seen in the client on 2026-12-31, as a placeable and as a tile group in the city tileset, by day and by night: the sign reads right, and it, the windows and the front's lamps
glow. Walkers reached the placeable's doors, and went round the tile group and to its door.

## Four buildings of the later districts, built in code (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`, `srn_envbuild`, `srn_2da`; 2026-12-31)

Chavez Casino (`ek_fz_chav`), Centennial Airport's control tower (`ek_fz_ctow`) and executive terminal (`ek_fz_cexe`) and the Koshari trading house (`ek_fz_kosh`): each a tile group in
`srn_t_common`, listed in the city and suburb tilesets and the unified set, with door type 58 at its entrance, and a placeable of the same name with an `x` in `srn_envbuild`. The
terminal carries no name; the casino keeps its own on its sign, as its sheet has it. No existing row or tile changes.

Origin: the shapes are original work, built in code by `tools/envkit/building.py` from the measures in `tools/envkit/sets/lakeside-building.json`; no generated model goes into them and
nothing of them was sent to Meshy. Their paint comes from flat square-on elevations drawn on this PC with the pinned local Qwen image edit model (`tools/envkit`'s own local workflow, as
the user allowed for elevations of code-built props on 2026-12-21), from block layouts drawn in code at each wall's true measures and the operator's concept sheets. The rooms seen behind
the terminal's and tower's glass were drawn the same way and set behind the drawn frames in code; the tower cabin's steel, the terminal's roof edge, the roulette numbers, the dice,
the canopy's bulbs, Koshari's stepped patterns and the hazard stripes are painted in code. Roof units, cabinets
and roofing are pictures of earlier code-built buildings. Roughness is one value and the relief map is worked out from the colour. All maps are 2048 pixels.

The pictures as drawn, by sha256: `a-hall-s11-b0.png` (1216 x 864) `9cf4b14d7c73557ea6cf801413d520819098be79915940e4f91106fe11ec359e`, `a-pylon-s11-b0.png` (416 x 2464) `65b16f8d5c4ccb5a527c9040b89897e8e2dfc84086c3c94785dcb4c0f6f09c44`, `a-fan-s11-b0.png` (1408 x 736) `0d2c3207b082edafcc87840908ef95a610b3a3ef18281436f870db84e0788217`, `a-sign-s11-b0.png` (1696 x 608) `2b395c79c244be70a6a90200527d01a563ec7f7b5b49ddba9580cc3b748220ad`, `a-marquee-s11-b0.png` (3136 x 320) `05333983690f3c286a35efa15161a3b10970785055e48d8a11872186c3471135`, `a-wing-s11-b0.png` (1440 x 736) `e173f980bb5d78d70263ab63697e39befd7c6f1019e7476560a772813f71986d`, `a-rear-s11-b0.png` (1792 x 576) `d1eb35029c04aa59a68cf0491b70e1ffdf1549b1c172960f385287238ac1c70b`, `a-plain-s11-b0.png` (1664 x 640) `716300e6f0c850c5c80c71bebddf7ed02f66d3e674ea6f6f0303dbf80ca31baa`, `a-banner-s11-b0.png` (704 x 1472) `5d1d6c3e6ae3b3ce7d5b1a36f0bb593f01d0c29587f7fcb7d08d477e081821af`, `a-ceil-s11-b0.png` (1024 x 1024) `c5a993750ba71d0bf3c562580a9ee7b74de32e9d26d25607692f2153908b57e5`, `b-base-s11-b0.png` (1472 x 704) `9f4daad6664e8dacdd336cbd5508a901157d70e3f133be1e1c7337fd5698e997`, `b-baseside-s11-b0.png` (1472 x 704) `23f165b9eaaf86dbb4dd8448eb853ca35005d71c403e0e551327d9bc63f5ac27`, `b-shaft-s11-b0.png` (608 x 1728) `32453ce552c350cabdd299e3554a952a0057a459adaf0d7c550131d4e2fe1d7a`, `b-conc-s11-b0.png` (1024 x 1024) `94fcaf59921f4b09d1b60aa70b8bb683f6d3184513f6eeb16ca16a977dede460`, `e-west-s11-b0.png` (1280 x 832) `32905c33238c982a1c8b32e74c5cbbce2fc27fac4f96aafa9352b5ec61371404`, `e-hall-s11-b0.png` (1216 x 864) `f8854050afb9dc093db7d8567099e6d28ff5d3829dd2e14dfd57d6e46a2371b7`, `e-eastlow-s11-b0.png` (1856 x 576) `b8ffd11a2c5ff69201eb91afff3697765fa76381946538c51af97c369228dab4`, `e-eastup-s11-b0.png` (2016 x 512) `29c9a2021a3ddb76b628fc3628705283ce007d60f15345618691d4696279ea60`, `e-side-s11-b0.png` (1408 x 736) `ac05011ca0e63327060cd63509b5af6e68be910c5faf00306ba49fa4844efdd8`, `e-rear-s11-b0.png` (1216 x 864) `bb9e17832a283e73f29ba479b74863ff60c2f82d057d245d7766bf38e8504787`, `e-wood-s11-b0.png` (1024 x 1024) `2c492cc50a626fd442e2a0fd86132e36b731a66dbb73417741925ac6e20b2dcc`, `k-gate-s11-b0.png` (992 x 1056) `b2bddc64ec3fcfa5748ec1358e3e985d4c88b6dce12d7ac09e03e7523b803301`, `k-banner-s11-b0.png` (896 x 1152) `cdb2be9e8ae6d9a50cbd9cf7bec5503a3afff3fce818530c5ea84024914a4db1`, `k-wing-s11-b0.png` (1344 x 800) `c1de021c3b39abb3c4042ca2cf71dbac5d8457d9e5474e56b50251ee4ba7f12e`, `k-end-s11-b0.png` (1440 x 736) `eef901cd461d74a3f738d90e10bc21c56062681ded322c6287fb09c1e79a0a31`, `k-upper-s11-b0.png` (2464 x 416) `a6c9a058a9d68bc60c0d91689f8f908e054c03304e3755d95ad8eafa0b6d0531`, `k-side-s11-b0.png` (1728 x 608) `cbe594fd3f32dc1c034da3afce4264974dcde1766dbe4aeb9edbc353931b4ab9`, `k-dock-s11-b0.png` (1696 x 608) `a16345f5aa7110a2b5c0dd60ce3e6067161555bacc87ddb5beebb7f9a6fff2f0`, `k-adobe-s11-b0.png` (1024 x 1024) `ad3c326895a7bdf29fd158ddd76e1d487fe153d868b800e4e5bc513d6e42f2b1`, `k-wood-s11-b0.png` (1024 x 1024) `f4713d081b02a97afd224a20c59c739bccbd5e13333e9cd5877b5963eb112e07`, `m-cab-s11-b0.png` (1856 x 576) `273cb0dd73f627000b612c1987b733e259f8baceb03e98e6a064b9351700f4d6`, `m-gallery-s11-b0.png` (1696 x 608) `9378ea9a1d2390b43d2054371aefd239f3ccdb0c248aea7c7600fd7280ef25f4`, `m-lobby-s11-b0.png` (1856 x 576) `03508ce480466fc9a6335395b15d2a7a2cabae0fdef82b8b86416e560f79d490`, `m-lounge-s11-b0.png` (2176 x 480) `e51e4a590062c67d772b0f4d03e83dce531b88cee27c3dfe05a81514e45cf1e1`.

Seen in the game client on 2026-12-31 and 2027-01-01, all four as placeables and as tile groups in the city tileset, by day and by night. Walkers reached each entrance and went round the
outside from the south and the north. A first look had cracks under ledges, the casino's sign dark at night and two doors of the trading house cut off; all were set right and seen again,
the trading house once more by day after its leaning walls were cut finer. All four now ship their pictures as four files each. They were seen again by day, the casino and the tower by night too.

## Five company and campus buildings, built in code (`srn_t_common`, `srn_t_dgt04`, `srn_t_udp1`, `srn_envbuild`, `srn_2da`; 2026-12-31)

Wuxing's freight terminal (`ek_fz_wuxt`), an abandoned Aztechnology annex (`ek_fz_aztc`), an old hangar (`ek_fz_tbrd`), a Renraku matrix node (`ek_fz_renr`) and the Penrose Library
(`ek_fz_penr`): each a tile group in `srn_t_common`, listed in the city and suburb tilesets and the unified set, with door type 58 at its entrance, and a placeable of the same name with
an `x` in `srn_envbuild`. The three company sites keep their names on their walls, as their sheets have them; the hangar carries none. No existing row or tile changes.

Origin: the shapes are original work, built in code by `tools/envkit/building.py` from the measures in `tools/envkit/sets/company-sites-building.json`; no generated model goes into them
and nothing of them was sent to Meshy. Their paint comes from flat square-on elevations drawn on this PC with the pinned local Qwen image edit model (`tools/envkit`'s own local workflow,
as the user allowed for elevations of code-built props on 2026-12-21), from block layouts drawn in code at each wall's true measures and the operator's concept sheets. The rooms seen
behind the glass were drawn the same way (the lobby and the cabin's room are those of the airport's terminal and tower) and set behind the drawn frames in code. The company names and
marks, the banner's words, the shutters, louvres, hazard stripes, broken glass, light slots and the library's drum and dome are painted in code. Roof units, cabinets and roofing are
pictures of earlier code-built buildings. Roughness is one value and the relief map is worked out from the colour. All maps are 2048 pixels.

The pictures as drawn, by sha256: `p-banner-s11-b0.png` (608 x 1760) `da9c096e731d34ec09eaa3282b25dfd0008d3e2e0fac9b95bd45b1dec14ecd62`, `p-dome-s11-b0.png` (832 x 1248) `365cd884fccad4d93b45f7c7dd8131d0b442645870a493a4a2c4c2e55925a120`, `p-drum-s11-b0.png` (832 x 1248) `a20ff154ae3a5cb584b57f467623ee0ee53f7dee46716dfc458397724fcafee6`, `p-entry-s11-b0.png` (1504 x 704) `bc65c877a56bd27511299388ad650bac7f52c9d57895be900c512574a89a51d3`, `p-pier-s11-b0.png` (640 x 1632) `1f1e584b1b98428f4e3a222e098d7b1c15b8524de43e79fb7e4d34533de9cda3`, `p-rear-s11-b0.png` (1472 x 704) `94c27f9f913fcb3698c24ea8edd0300388c6d946b0d9b6a5496205569b99bf3f`, `p-side-s11-b0.png` (1376 x 768) `0f9be03b300ac86d43d34f237b8895f5450df54c993308cff6396dd6d20c2c14`, `p-slate-s11-b0.png` (1024 x 1024) `41850479b1c6682872e5ac9977331bd70dd37cc1f5b2eb0f01709026e2c1e32b`, `p-stone-s11-b0.png` (1024 x 1024) `aed85d0eb9382364a1eb49af445c0dadd9a9212e0e08de08972e82bbb33d7113`, `p-wing-s11-b0.png` (1184 x 896) `b44cebf900a16e76f149161586041d5865013ad40a277de693ea3caef0493299`, `r-entry-s11-b0.png` (1408 x 736) `e0cbc189e5e80ff91539fa46afd3c637fcfbdb14192397b5d3699677b9c4a3ae`, `r-plate-s11-b0.png` (1024 x 1024) `475c2f36db41b818d72ccecc5944a1cac8621a3d8970e9ebbaf94f0baceca122`, `r-rear-s11-b0.png` (2048 x 512) `821ad6ccb7ebb73c58270b6af03e919edb14d5d9707fc36a8ef452de7f8c7c42`, `r-side-s11-b0.png` (1728 x 608) `359af556f81315c1fd95c3f9e9c1dc15d3383fec44786959405d3a5c165e35fb`, `r-wall-s11-b0.png` (1248 x 832) `1c8b4680d35dade610e5ce11bd928a037c175ee0ce7e5a1113c02bd343b21f2a`, `t-gable-s11-b0.png` (1536 x 672) `62b7d94ca48ba5fc69b0a4cef574eee7970456c3e32f606e407897ee9848e56c`, `t-office-s11-b0.png` (1568 x 672) `85a9c49291922e8ccb02a7857f76a374bc4afa42155facdccf55050a7c8661fb`, `t-officeside-s11-b0.png` (1568 x 672) `37f7effc3c04171c4b0c5334c7cb5db0324804cd0ba76bfa8b0d9b3078ad2da3`, `t-rear-s11-b0.png` (1536 x 672) `b013dc497bda90c168a1066d85b6da87f2dafe6032ef36164a455abe58b9bd17`, `t-roof-s11-b0.png` (1024 x 1024) `791d5cb5074113bd48ea2ad8e609b632d91f93079ad11b938c470f24b461158f`, `t-side-s11-b0.png` (1920 x 544) `86026d84f2f012ae189d9699d7728b9634b46b346120946f24d3c93cee145ea7`, `w-bays-s11-b0.png` (1664 x 640) `d3fa4733cf00f52c653ff38d522bdd254de51a45b2d475576e17dadc55d8a7bd`, `w-hall-s11-b0.png` (1408 x 736) `a654066902a57fd2eee67de03bfb307099e8d55ccbdd2faa3db2168400d9c35d`, `w-mark-s11-b0.png` (1024 x 1024) `2fd4e649b2e9b989a9aaf2aa52919fde6aac618d97fa7983e5b66bc5d6608268`, `w-office-s11-b0.png` (1056 x 992) `b4959574f92aaaa0c96538bd90153929be0b8b44faaf8a2e7fbb86c303d61837`, `w-officeside-s11-b0.png` (1056 x 992) `bb5ec0c3fc24a267853609eaf22bc9afae39acdbc89faf0f8ab324f5a5141210`, `w-pylon-s11-b0.png` (416 x 2464) `2d4aabeb63516db830df658265047fac5c70e9742edc4985f269c29d449cc8ae`, `w-rear-s11-b0.png` (1408 x 736) `e806389b6147e22d1515bbe39a87e96761edd0abe045e1f383c445286182ac47`, `z-mask-s11-b0.png` (1216 x 864) `46915d47836ce94f8f838af34618de474672ef3f8ce5c24b2a740bf35bbd8450`, `z-portal-s11-b0.png` (992 x 1056) `f79724d9c34f921ff461315a74b327cf7e68d85c842a338a07477334de430100`, `z-rear-s11-b0.png` (1728 x 608) `af62275d70ecbcdc2326c2dd3bd81a2c12a799c3d6b3b43515b2e3465b69d842`, `z-side-s11-b0.png` (1376 x 768) `ef6965bb8cdd6c563405e0a41b08fed3215c12280bd8773ae53f3f2a098f565f`, `z-stone-s11-b0.png` (1024 x 1024) `fb3c88ca85ee210bb04c415f0aee0f1d51e4dd3b1fcb788e6ebeb6b40a9cffbd`, `z-wing-s11-b0.png` (992 x 1056) `ba7c76aec08223fabcbbea3105bf6131f417d6489ad9625e962028ccf2cd9487`, `m-office-s11-b0.png` (2112 x 480) `c75a2d19698b70dce32251eb98bf861cb1561c7621793197688a9cc0427693d9`, `m-data-s11-b0.png` (1440 x 736) `94f98b3c84295da63c807d97ff81e11bfbc5fb108929785d996c9efff4adcf67`, `m-library-s11-b0.png` (1440 x 736) `47ce575bc6b639942ef3f7054799d3ccc4d45b363632feb5a59e22408dc1d424`, `m-atrium-s11-b0.png` (1184 x 896) `9f1f02696fa00ff011ee8c50e313411946b871bab172c410a5f4aac34d7af065`, `m-lobby-s11-b0.png` (1856 x 576) `03508ce480466fc9a6335395b15d2a7a2cabae0fdef82b8b86416e560f79d490`, `m-cab-s11-b0.png` (1856 x 576) `273cb0dd73f627000b612c1987b733e259f8baceb03e98e6a064b9351700f4d6`.

Seen in the game client on 2027-01-01, all five as placeables and as tile groups in the city tileset, by day and by night. Walkers reached each entrance and went round the outside from
the south and the north, and along the west and east where the group leaves room. A first look had Wuxing's small lettering lit in patches and its customs sign dark, and the rear
door of the Renraku node bent; both were set right and seen again. The annex, the node and the library were rebuilt with their leaning walls cut finer and seen again by day. All five now ship their
pictures as several files (four each, nine for the hangar and the library) and were seen again by day, the library by night too. The hangar stands open with a hall one walks into: as a tile
group walkers came and went from every side, as a placeable from every side but straight behind it. Its hall has a white light of its own as a placeable.
