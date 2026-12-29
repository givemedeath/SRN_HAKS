# Large bodies in motion: audit

Findings only, 2026-12-29: step 6 of [the R23 fitting corrections](../tailorkit/r23-fitting-corrections.md). The ten bare
Large bodies (`pmh2 pfh2 pmd2 pfd2 pme2 pfe2 pmo2 pfo2 pmg2 pfg2`) of contract 1.12.0-rc.3, in all 172 clips each can
play, beside the Fit body of the same race and sex. No body, outfit or pack was changed.

**Result: no joint comes apart on any body in any clip.** Two faults belong to the Large women's hip piece, both in deep
bends. The other differences come from the animations or from the bigger body, and the Fit bodies share most of them.

## Findings

Offline drawings and measurements; none of this was looked at in the game client.

| # | Bodies | Joint | Worst frame | Size | Visible in play | Picture |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | all Large women, worst `pfg2`, `pfo2` | hip | `getlow` 0.50 s, `mount1start` 0.43 s, `sitcross` 0.35 to 0.70 s | Lumpy, ragged lower edge of the seat. Hidden surface laid bare per hip: 382 to 791 cm² on `pfh2 pfe2 pfd2`, 943 to 2,465 cm² on `pfo2 pfg2`; Fit women 102 to 414 cm² | Yes, from behind, crouching or sitting cross-legged, in underwear. An outfit with its own hip part replaces the piece | [crouch](large-audit/crouch.png) |
| 2 | all Large women | hip piece at the inner thigh | `dodgelr` 0.50 s (`pfh2`), `getlow` 0.50 s (`pfg2`) | Up to 3 mm wide and 9 cm long; 0.7 to 4.0 cm² open. Three Fit women show at most 1.3 cm² in one pose each. None in `pause1`, `walk`, `run`, `sit` or `sitcross` | Barely: skin-coloured surface lies behind it | [slot](large-audit/slot.png) |
| 3 | all women, Large and Fit | hand and thigh (not joined) | `sit` | Hand inside the thigh by 42 to 147 mm on the Large, 14 to 109 mm on the Fit; the Troll woman's right hand disappears on both builds. In `pause1` the left hand is 12 to 28 mm in on the Large, up to 9 mm on the Fit | Yes, sitting. Comes from the shared clip, made worse by the wider thigh | [hands and belly](large-audit/hands-and-belly.png) |
| 4 | all Large, worst `pmg2` | thigh and belly (not joined) | `getlow` 0.50 s, `gustandb` 0.27 s | Up to 242 mm on `pmg2` (Fit 147); `run` up to 20 mm, `sit` up to 50 mm (Fit 0) | Reads as a belly resting on the thigh; no fault seen | [hands and belly](large-audit/hands-and-belly.png) |
| 5 | all, plainer on the Fit men | waist | `whirlwind` 0.80 to 1.00 s | Flat cut end of the chest shows for a moment, 308 to 1,691 cm² bared | For a moment, in one attack | [waist](large-audit/waist.png) |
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
| Waist | 575 to 1,691; 89% | 435 to 1,225; 81% | 308 to 1,123; 90% | 190 to 553; 89% |
| Shoulders | 329 to 1,357; 40% | 256 to 1,421; 54% | 424 to 1,431; 8% | 330 to 1,214; 7% |
| Elbows | 65 to 274; 89% | 65 to 272; 88% | 32 to 93; 95% | 24 to 73; 96% |
| Wrists | 24 to 116; 90% | 22 to 118; 91% | 17 to 66; 94% | 14 to 56; 92% |
| Hips | 321 to 1,070; 85% | 249 to 884; 90% | 382 to 2,465; 75% | 102 to 414; 76% |
| Knees | 82 to 316; 83% | 79 to 304; 86% | 68 to 246; 98% | 58 to 217; 99% |
| Ankles | 32 to 131; 62% | 57 to 250; 54% | 20 to 76; 88% | 24 to 87; 82% |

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

* Offline only. A look in the client is needed before a finding is called confirmed there.
* The project's own `phenomorpher sweep` was started with the 17 clips and stopped after about 45 minutes with no body
  finished; its standing part alone was stopped after 30 minutes. So triangle crossing pairs were **not** counted again;
  the R23 review's count stands. The overlap, opening and limb measures here answer a different question.
* The sampled frames are the clips' own key times and the sweep's steps between them, not blends between two clips.
* Working data, scripts and all 28 contact sheets are in the ignored `.tmp/large-audit/` of the worktree that ran this.

## If a change is wanted

Nothing here blocks the Large bodies. Findings 1 and 2 would be one body change: rebuild the lower edge of the Large
women's hip piece so that the seat stays round in a crouch, and close its inner-thigh edge. That needs its own candidate
and visual review. Finding 3 would be an animation change to `sit`, for the women's hands. Both wait for the user's decision.
