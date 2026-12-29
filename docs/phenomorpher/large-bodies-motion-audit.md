# Large bodies in motion: audit

Audit of 2026-12-29 (contract 1.12.0-rc.3), step 6 of [the R23 fitting corrections](../tailorkit/r23-fitting-corrections.md). The ten bare
Large bodies (`pmh2 pfh2 pmd2 pfd2 pme2 pfe2 pmo2 pfo2 pmg2 pfg2`) in all 172 clips each can
play, beside the Fit body of the same race and sex. The same day the user asked for the findings to be fixed: candidate
**1.12.0-rc.4**, [What was changed](#what-was-changed). The user approved its look the same day ("Approve the look"). The findings and the
measurements below describe the bodies as they were before it.

**Result: no joint comes apart on any body in any clip.** Two faults belong to the Large women's hip piece, both in deep
bends. The other differences come from the animations or from the bigger body, and the Fit bodies share most of them.

## Findings

Offline drawings and measurements of the bodies before the change; none of this was looked at in the game client.

| # | Bodies | Joint | Worst frame | Size | Visible in play | Picture |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | all Large women, worst `pfg2`, `pfo2` | hip | `getlow` 0.50 s, `mount1start` 0.43 s, `sitcross` 0.35 to 0.70 s | Lumpy, ragged lower edge of the seat. Hidden surface laid bare per hip: 372 to 553 cm² on `pfh2 pfe2 pfd2`, 706 to 1,372 cm² on `pfo2 pfg2`; Fit women 270 to 1,059 cm² | Yes, from behind, crouching or sitting cross-legged, in underwear. An outfit with its own hip part replaces the piece | [crouch](large-audit/crouch.png) |
| 2 | all Large women | hip piece at the inner thigh | `dodgelr` 0.50 s (`pfh2`), `getlow` 0.50 s (`pfg2`) | Up to 3 mm wide and 9 cm long; 0.7 to 4.0 cm² open. Three Fit women show at most 1.3 cm² in one pose each. None in `pause1`, `walk`, `run`, `sit` or `sitcross` | Barely: skin-coloured surface lies behind it | [slot](large-audit/slot.png) |
| 3 | all women, Large and Fit | hand and thigh (not joined) | `sit` | Hand inside the thigh by 42 to 147 mm on the Large, 14 to 109 mm on the Fit; the Troll woman's right hand disappears on both builds. In `pause1` the left hand is 12 to 28 mm in on the Large, up to 9 mm on the Fit | Yes, sitting. Comes from the shared clip, made worse by the wider thigh | [hands and belly](large-audit/hands-and-belly.png) |
| 4 | all Large, worst `pmg2` | thigh and belly (not joined) | `getlow` 0.50 s, `gustandb` 0.27 s | Up to 242 mm on `pmg2` (Fit 147); `run` up to 20 mm, `sit` up to 50 mm (Fit 0) | Reads as a belly resting on the thigh; no fault seen | [hands and belly](large-audit/hands-and-belly.png) |
| 5 | all, plainer on the Fit men | waist | `whirlwind` 0.80 to 1.00 s | Flat cut end of the chest shows for a moment, 575 to 1,691 cm² bared | For a moment, in one attack | [waist](large-audit/waist.png) |
| 6 | men, Large and Fit | hip | `getlow` 0.50 s, `mount1start` 0.43 s | Thigh ends show as flat round patches, 321 to 1,070 cm² | Yes, from behind, crouching | [crouch](large-audit/crouch.png), second row |

Neck, shoulders, elbows, knees and the men's wrists show only their rounded ends when bent. The women's wrists show a
small angular cut end in hard swings (`1hslashl`, `2hslashl`), and the ankles the rim of the foot, on both builds. The women's shoulders are the
thinnest joint: with the arm raised or swung across, 8 to 16% of the standing overlap is left (Fit women 7 to 15%), and
the drawings show the arm still seated. The Large ankles bare less than the Fit ones.

## Measured per joint

Most hidden surface laid bare in any clip, in cm², and the least overlap left as a share of standing. Ranges run over the
five bodies of each group; left and right together.

| Joint | Large men | Fit men | Large women | Fit women |
| --- | --- | --- | --- | --- |
| Neck | 63 to 208; 97% | 83 to 317; 88% | 52 to 163; 89% | 57 to 190; 89% |
| Waist | 575 to 1,691; 89% | 435 to 1,225; 81% | 578 to 1,545; 80% | 279 to 681; 81% |
| Shoulders | 329 to 1,357; 40% | 256 to 1,421; 54% | 424 to 1,431; 8% | 330 to 1,214; 7% |
| Elbows | 65 to 274; 89% | 65 to 272; 88% | 32 to 93; 95% | 24 to 73; 96% |
| Wrists | 24 to 116; 90% | 22 to 118; 91% | 17 to 66; 94% | 14 to 56; 92% |
| Hips | 321 to 1,070; 85% | 249 to 884; 90% | 372 to 1,372; 95% | 270 to 1,059; 93% |
| Knees | 82 to 316; 83% | 79 to 304; 86% | 68 to 246; 98% | 58 to 217; 99% |
| Ankles | 32 to 131; 62% | 57 to 250; 54% | 20 to 76; 88% | 24 to 87; 82% |

**Corrected the same day.** The first version of this audit gave the women's waist and hips wrongly (hips 382 to 2,465 cm² and
75% on the Large, 102 to 414 cm² and 76% on the Fit). The women's hip piece has an outer and an inner wall, and only the space
between the two had been counted as solid. The table now counts everything inside the outer wall. So the Large women's hips do not
bare several times what the Fit women's do, but about as much for their size; what sets them apart is the ragged edge.

## Clips

The 17 clips of the R23 review: `pause1 walk run sit sitcross getlow getlowlp nwkickl nwkickr castup castout victoryfr
worship whirlwind plslashr 2wslasho kdfntdmg`. Every other clip in each body's chain was measured too, because some go
further: `dodgelr` (neck, knee), `1hstab` (waist), `mount1start` (women's shoulders and hips), `plclosel` (shoulders),
`victorymg` and `plstab` (elbows), `1hslashl` and `2hslashl` (wrists), `kdfnt` (knees), `nwclosel`, `disappear` and `2hreach`
(ankles). 6,718 to 7,978 poses per body.

## Method

* A body part is a rigid closed solid on one bone, so a joint depends only on how its two parts are placed. Each of the 14
  joints was measured at every distinct placing (2°, 2 mm) with 2.5 mm voxel solids: the overlap of the two solids, and
  the surface hidden while standing that comes out by more than 1 mm.
* Limbs against parts they are not joined to: the deepest of 600 surface points of the limb inside the other part's solid.
  Points sampled on 5 mm voxels, so read it to about 5 mm.
* Openings: 8 views of each of 27 to 29 poses (standing and each joint's worst), looking for places where the nearest
  surface is a face seen from behind, which the client leaves out. The five Large men have none. The Large women
  were also looked at in 15 frames of `pause1 walk run sit sitcross`, and the Fit women and `pmh0` as the Large were.
* The worst frame of every joint on every body was drawn and looked at, one-sided as the client draws it, plain skin
  without textures.
* The body files' hashes matched the contract before and after the joint measurement.

## Limits

* The audit itself was offline only.
* The project's own `phenomorpher sweep` was started with the 17 clips and stopped after about 45 minutes with no body
  finished; its standing part alone was stopped after 30 minutes. So triangle crossing pairs were **not** counted again;
  the R23 review's count stands. The overlap, opening and limb measures here answer a different question.
* The sampled frames are the clips' own key times and the sweep's steps between them, not blends between two clips.
* Working data, scripts and all 28 contact sheets are in the ignored `.tmp/large-audit/` of the worktree that ran this.

## What was changed

User, 2026-12-29: "Fix all the remaining issues and then open a PR". Before on the left, after on the right in each pair:
[women](large-audit/fixed-women.png), [men](large-audit/fixed-men.png), [sitting](large-audit/fixed-sit.png).

| # | Change | Result |
| --- | --- | --- |
| 1 | The part of the Large women's hip piece that the thighs hide is smoothed | Round seat in `getlow`, `sitcross` and `mount1start` |
| 2 | The slot at the inner thighs is closed: its edges are joined, in the same triangles | 64 to 86 open edges before, none now; no opening in any of the 27 or 28 poses looked at per body |
| 3 | `sit` has new arms on all ten women: the fists rest on the thighs | Deepest point of a hand in its thigh on the Large 41 to 145 mm before, 7 to 17 mm now; on the Fit at most 1 mm, and up to 15 mm above it |
| 4 | None: the belly rests on the thigh | |
| 5 | The hidden lower end of all ten Large chests is rounded | A smooth end shows in `whirlwind`, not a flat cut |
| 6 | The hidden upper ends of the Large men's thighs are rounded | A smooth thigh shows in `getlow`, not a round patch |

* **Models.** 25 files: `pf?2_pelvis001`, `pf?2_chest001`, `pm?2_legl001`, `pm?2_legr001`, `pm?2_chest001`. Positions, normals, tangents and
  bounds were written into the shipped files; triangles, UVs, rigs, textures and file sizes are the same. Only surface that lies inside
  the neighbouring part while standing was moved, and new normals fade in over 2 to 5 cm. Standing, no pixel changes on the men and at most
  54 of about 35,000 in a view on the women.
* **As much surface comes out as before** (women's hips 373 to 1,352 cm², waist 570 to 1,517; men's hips 314 to 1,062, waist 541 to 1,642),
  and the joints overlap as before to within 3 points: the change is to what that surface looks like, not to how far the parts move.
* **`sit`.** Both builds of a race share one clip, so the Fit women's hands move too. `srn_an_df`, `srn_an_ef`, `srn_an_of` and `srn_an_gf` hold
  it in place; the Human women took it from the base game's `a_fa` and now have one of their own in `srn_fa_h0`, whose two idle clips keep
  their keys. Only the arm bones move. The runtime rules allow that layer these clips by name.
* **`sitdown`**, the clip that leads into `sit`, turns its arms into the same pose over its first 0.8 of 1.17 s (`srn_fa_h0` holds its own for
  that too), so the hands do not jump as `sit` takes over. With `sit` alone changed they stood 15 to 94 mm apart there (found in the review of the
  pull request). On the way down a hand is at most 50 mm in its thigh for a moment (`pfg2`), 154 mm before. Every other clip is as it was.
* **Coat overlays.** Five (`srn_fa_h0_coat`, `srn_an_df_coat`, `srn_an_ef_coat`, `srn_an_of_coat`, `srn_an_gf_coat`) are written again for the new `sit` and `sitdown`, and
  `srn_fa_coat` no longer holds them: every body that plays it has its own nearer.
* **Armorkit** seam contract version 12 ([seam contract](../armorkit/seam-contract.md)). No outfit was rebuilt.
* **Guard:** `tools/armorkit/test_body_motion.py` refuses an open edge on the Large women's hip piece, a hand more than 3 cm deep in
  its thigh in `sit`, a `sitdown` that ends in another pose than `sit` holds, and a coat overlay whose arms sit otherwise.

**Seen in the game client** (2026-12-29, bare bodies, packs built from this branch): [`sit` on all ten women](large-audit/client-sit.jpg), hands on
the thighs; and the ten Large bodies in the held end of `getlow`, from the side, with no hole or fault. The worst frames of findings 1, 2, 5 and 6
last a moment and were judged on the drawings only.

**Coats sitting, in the game client** (2026-12-29, the women in the held `sit`, old arms before and new after): the published
[blazer](large-audit/client-sit-blazer.jpg) (5010) and [closed puffer](large-audit/client-sit-puffer.jpg) (4020). The sleeves follow the new arms and
the hands lie on the thighs, not in them. All ten women were seen in both coats with the new arms. With the old ones both Human
women's blazers and the Elf and Troll Large women's puffers are missing. The blazer's lining shows at the front edge and on the Dwarf Fit woman's
upper arm, and the vendor's belt comes through the puffer, with the old arms too; the Dwarf Fit woman shows a little more
lining at the front with the new ones. `sitdown` was not looked at in the client. The user accepted how the coats sit the same day.

Left as they are: the Fit bodies' hip pieces, waists and thigh ends (Fit women have the same slot, faintly), the left fist against the
thigh in the approved `pause1`, and the women's angular wrist ends in hard swings.
