# Published head library review (v1)

On 2026-12-22 the user asked for a review of all published heads: "improve their appearance and fix any defects as best
as you can. Try to work with just the published .mdl and .plt sources", with "scale and positioning alignment or
normalization". This record covers all 118 heads in `srn_head`. Every change starts from the published MDL and PLT; no
head was generated again. Faces and UVs are unchanged, except for hidden triangles that now close holes in the hair.

**Status:** the user accepted the appearance on 2026-12-23; not yet merged. On 2026-12-23 twelve private game client tours showed 36
of the heads, in every race and sex, from the front, three quarters and rear
([captures](../evidence/library-review-v1/client.jpg), brightened). They sat on their necks, the hair covers held and no
dark patches were left. The other 82 heads were reviewed in offline renders only. After those tours unused
texture padding was cleaned on 58 heads, and the skin of all heads was lifted with the body necks; six more tours showed 17
heads in the final tone ([client check](../../phenomorpher/neck-tone.md#client-check)). An earlier tour of the same day's first
version found the dark hair patches that the material and the shade limit below now fix.

**Before and after:** [dwarf female](../evidence/library-review-v1/dwarf-female.jpg),
[dwarf male](../evidence/library-review-v1/dwarf-male.jpg), [elf female](../evidence/library-review-v1/elf-female.jpg),
[elf male](../evidence/library-review-v1/elf-male.jpg), [human female](../evidence/library-review-v1/human-female.jpg),
[human male](../evidence/library-review-v1/human-male.jpg), [orc female](../evidence/library-review-v1/orc-female.jpg),
[orc male](../evidence/library-review-v1/orc-male.jpg), [troll female](../evidence/library-review-v1/troll-female.jpg),
[troll male](../evidence/library-review-v1/troll-male.jpg).

## Files

| File | Holds |
|---|---|
| `normalization.json` | One row per head: turn, scale, offset, and the optional neck collar, neck tuck, hair covers and game material, with source and result SHA-256. `necks` holds the body neck sizes the tucks use. Applied by `tools/heads/head_normalize.py`. |
| `plt/<slot>.json` | The texture repair spec of each head, pinned to the published PLT and MDL. Applied by `tools/heads/plt_repair.py` ([operations](../plt-repair.md)). |
| `revision.json` | Old and new hashes of all 236 files, for `publish_library.py verify --revision`. |

Textures are repaired against the published MDL first, and the MDL is normalized after that. To reproduce or check:

```powershell
& <workspace-python> -B tools/heads/head_normalize.py check --plan docs/heads/library-review-v1/normalization.json
```

## Position and scale

Heads are turned to face straight ahead, scaled about `head_g`, and moved so that eyes, chin, face front and midline sit
at one place per race and sex. The targets are the medians of the published heads. Where a race had two clusters (Orcs and
Trolls), the target was set by hand between them. A head keeps up to 3% of its own size difference. Heads whose chin is
hidden by a beard were scaled by eye spacing and head width.

Spread between the highest and lowest head, in centimetres:

| Race and sex | Heads | Eye height | Face front | Scale factors |
|---|---|---|---|---|
| Dwarf female | 9 | 4.7 to 0.7 | 1.7 to 0.5 | 0.92-1.07 |
| Dwarf male | 9 | 3.2 to 0.4 | 3.4 to 0.9 | 0.93-1.00 |
| Elf female | 9 | 5.9 to 0.7 | 2.1 to 0.4 | 0.96-1.06 |
| Elf male | 9 | 0.8 to 0.5 | 1.1 to 0.7 | 0.97-1.11 |
| Human female | 9 | 0.8 to 0.6 | 1.5 to 0.5 | 0.95-1.04 |
| Human male | 7 | 1.8 to 0.8 | 2.3 to 0.4 | 0.87-1.03 |
| Orc female | 9 | 5.3 to 0.9 | 2.8 to 0.6 | 0.89-1.04 |
| Orc male | 7 | 5.6 to 0.9 | 4.4 to 0.5 | 0.94-1.12 |
| Troll female | 25 | 9.2 to 1.4 | 7.1 to 1.2 | 0.81-1.11 |
| Troll male | 25 | 4.3 to 1.3 | 5.3 to 3.5 | 0.92-1.15 |

The "after" figures apply each row to the measured landmarks; they are not a second measurement. 27 Troll heads and the
Elf females `pfe0_head018` and `pfe0_head020` also have their neck rim tapered onto the body's neck.

## Necks and hair holes

- **Collar:** a flared neck rim tapers onto the body's neck.
- **Tuck:** the last of a neck stub that stood outside the body's neck is drawn inside it, so no rim wings, steps or stumps
  show. 42 heads have one.
- **Covers:** 40 holes in the hair of 14 heads are closed. A cover uses triangles that no outside view of the
  head shows, set just under the hair around the hole, with hair texture cloned from beside it.
- **Normals:** all 118 published heads had surface normals that point into the head, up to about 1,350 of them on one head.
  They showed as dark specks and torn-looking triangles. They now follow the surface; all other normals stay as authored.
- **Material:** the 80 older heads named a material that does not exist. The game then read the partly transparent hair
  palettes as metal, and light hair showed dark, shiny patches. They now use the game's own matte head material
  (`oldm_head` or `oldf_head`), as the 38 newer heads already did. Metal parts on these heads are matte too.

## Textures

- Skin tone meets the body's neck tone, and front-to-rear jumps, blotches and baked highlights are evened out.
- The body necks themselves were darker than the chests. They now have the chest's shade
  ([neck-tone.md](../../phenomorpher/neck-tone.md)), and the last skin step of every spec (`body-tone`) lifts the head by the
  same amount: about 25 shades on males and 29 on females, less in the deepest shadows and brightest lights.
- Stray patches moved to the right channel: hair on skin, skin in hair, sideburns, horn roots.
- Hair with specks was cleaned, streaks that were far brighter than the rest were pulled in, and flat hair and horns got
  shading from the model's own shape.
- No texel is brighter than shade 252. The game draws shades 254 and 255 as dark reflections; 73 published heads had some.
- Eyes: 13 older Trolls were repainted (white, rim, iris, pupil, glint). On all heads the whites are on skin and only the
  iris is on tattoo channel 1.
- Horns and tusks of all Trolls are on tattoo channel 2, at one brightness (user decision, 2026-12-22). Existing characters
  with an older Troll head show their tattoo 2 colour there instead of tattoo 1.

## Known leftovers

- `pfh0_head030`, `pfd0_head015`: the hair at the rear is ragged, thin sheets in the published model. It is evenly lit now, but the
  torn outline stays. A better one needs a new model.
- `pfo0_head021`: a crease in the model runs down the chin.
- `pfg0_head002` (undercut band at the rear), `pfh0_head031` (slit in the hair) and `pmg0_head007` (bare strip at the nape)
  read as part of the design and were left.
- `pfe0_head024`, `pme0_head026`: a small step remains at the front of the neck rim.
- `pfg0_head020`: seams of the covers show faintly in the hair from close behind.
