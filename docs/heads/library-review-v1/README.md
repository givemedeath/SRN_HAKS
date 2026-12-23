# Published head library review (v1)

On 2026-12-22 the user asked for a review of all published heads: "improve their appearance and fix any defects as best
as you can. Try to work with just the published .mdl and .plt sources", with "scale and positioning alignment or
normalization". This record covers all 118 heads in `srn_head`. Every change starts from the published MDL and PLT; no
head was generated again, and faces, UVs and materials are unchanged.

**Status:** candidate. The user has not accepted the appearance yet. The game client check is incomplete: a private tour
loaded this pack and showed `pmg0_head003`, `005` and `011` seated on their necks, then ran out of its time limit on a
busy machine ([captures](../evidence/library-review-v1/client-troll-male-partial.jpg)). The other 115 heads were only
reviewed in offline renders.

**Before and after:** [dwarf female](../evidence/library-review-v1/dwarf-female.jpg),
[dwarf male](../evidence/library-review-v1/dwarf-male.jpg), [elf female](../evidence/library-review-v1/elf-female.jpg),
[elf male](../evidence/library-review-v1/elf-male.jpg), [human female](../evidence/library-review-v1/human-female.jpg),
[human male](../evidence/library-review-v1/human-male.jpg), [orc female](../evidence/library-review-v1/orc-female.jpg),
[orc male](../evidence/library-review-v1/orc-male.jpg), [troll female](../evidence/library-review-v1/troll-female.jpg),
[troll male](../evidence/library-review-v1/troll-male.jpg).

## Files

| File | Holds |
|---|---|
| `normalization.json` | One row per head: turn, scale, offset and optional neck collar, with source and result SHA-256. Applied by `tools/heads/head_normalize.py`. |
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

## Textures

- Skin tone meets the body's neck tone, and front-to-rear jumps, blotches and baked highlights are evened out.
- Stray patches moved to the right channel: hair on skin, skin in hair, sideburns, horn roots.
- Hair with specks was cleaned, and flat hair and horns got shading from the model's own shape.
- 13 older Trolls had their eyes repainted (white, rim, iris, pupil, glint).

## Known leftovers

- Holes in the hair mesh stay. The wall behind them is painted as hair on three heads (`pfd0_head019`, `pmg0_head021`,
  `pmo0_head022`), but some skin can still show there and on `pfg0_head021`, `pmg0_head025` and `pmo0_head019`.
- Male Elves `pme0_head020`, `024`, `025` and `026` keep their published neck stubs. Tapering tore the jaw on the last three.
- Small rim wings at the rear neck corners of some male Trolls, a neck stump on `pfg0_head020`, a step in the rear band of
  `pfg0_head002`, a soft oval on the rear of `pfg0_head019`.
- `pmo0_head018` stays rather large. Hair on the older Trolls stays fairly flat.
- Older Trolls keep horns and tusks on tattoo channel 1 instead of 2. Moving them changes the colours of existing
  characters, so it needs the user's decision.
- The armorkit head envelopes (`tools/armorkit/head-envelopes.json`) were measured on the earlier heads and wait for the
  user's decision to measure them again (`python -m tools.armorkit measure --only heads`). Until then
  `test_recorded_head_envelopes_reproduce_from_the_published_heads` fails. Bounds move by up to 3.8 cm.
