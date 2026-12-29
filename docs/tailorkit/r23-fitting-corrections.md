# R23 fitting corrections: execution plan

Status: carried out 2026-12-22 and 2026-12-23. **The user approved the look of the twelve trial outfits on 2026-12-23**, from
client pictures; republishing, the order with PR 288 and the Fit coat baseline are open ([what was found](#what-was-found-carrying-it-out)
corrects the causes given below). This replaces the pasted handoff prompt. Work happens on
`claude/r23-tailorkit-defects-56f6d7`, already at `origin/main` (`79e015e69`); no new worktree is needed.

**Goal.** TailorKit clothes fit the ten Large R23 bodies without the four known defects, and the build gates refuse
those defects from now on. No body geometry changes. Nothing is published without the user's word.

## What was checked

| Handoff claim | Finding |
|---|---|
| PR 291 merged; R23 is the body reference | True (`3b7dbabb5`). It is approved **for fitting**; production acceptance is still pending ([R23 notes](../phenomorpher/large-bodies-r23.md)) |
| Merged assets are the ones the trial used | True. All 124 match the manifest, none is a Fit asset, and the body models match the trial's |
| Measurements may predate R23 | They do not. Seam contract 10 records the hash of all 20 bodies and each matches `srn_body`. The trial's contract differs only in its version number |
| 12,346 poses "per body" | 12,346 is the **total** over ten bodies, 17 clips each. The ankle table is right |
| Strap 72.1 mm below the badge on `pfd2` | Reproduced, cause found |
| Sleeve holes on `pmo2`, `pmg2` | Reproduced, build step found |
| Belt hidden on the five males | Reproduced, and it is **also hidden on all five females** |
| Orc rear belt lip | Reproduced, cause read from the code, fix not tried |
| Only Large bodies are affected | False. The **published** Fit Dwarf female (`pfd0`) has the strap defect too, 62.4 mm |

## Causes and corrections

Hypotheses in the handoff that are now ruled out: stale caches, wrong units or frames, Human proportions, separate
scaling of strap and badge, bounding-box measurement.

### D1 Strap (`tools/armorkit/lanyard.py`, `strap_line`)

The strap's 40 ring points are found by rays aimed at the root of the neck. On `pfd2` six rays pass through the gap
between collar and neck and land inside the shirt, up to 32 cm away. One is ray 39, the ring's end: ends are held
while the line is evened, and that strand is then drawn from there up to the clip. The strap gate reads only how far
cloth comes *through* the strap, so it passed.

*Correction:* a ring ray that lands much farther from its aim than the neck is wide is lost; its place is taken from its
neighbours round the ring. A prototype on the trial's `pfd2` chest gave 100 mm **above** the card's bottom (as on every
other body) and a longest edge of 9.9 mm instead of 114.8. `pmh2` and `pmo2`, which lose no ray, came out identical.

*Gate:* no ring ray left lost, and no strap point below the card. Fail the build when too few rays land to
interpolate.

### D2 Shoulder holes (`tools/tailorkit/tailor.py`, `yoked`)

Holes per shoulder (left/right samples where a one-sided renderer sees through), step by step:

| | Cut | Draped | Slimmed | Held | Yoked |
|---|---|---|---|---|---|
| `pmo2` | 0/0 | 0/0 | 0/0 | 0/0 | **13/10** |
| `pmg2` | 0/0 | 0/0 | 2/1 | 2/1 | **21/31** |

`yoked` carries the shirt's shoulder out over the sleeve's head. Carrying the chest alone gives 0/1 and 2/2; carrying the
sleeves alone gives 13/5 and 21/23. So the sleeve half is at fault. The chest's hidden dome follows its shell, but the
sleeve's hidden cap does not follow the sleeve. Moving the cap too cuts the holes to 8/6 and 17/14: **part of the fix, not
all of it**. The rest is still to be found; look next at sleeve faces left turned over, which `yoked` counts (`turned`)
and nothing reads.

*Correction:* the sleeve's cap follows its shell, and the sleeve is carried no further than stays closed against the
chest. Do not inflate sleeves or add cuffs. Undoing the yoke is no fix: it brings back the puffed shoulders the user
rejected on 2026-12-16.

*Gate:* the hole measure (`holes_metric.py` below). It reads 0 on the three bare bodies tried. Set its limit from builds
seen clean in the client.

*Open question:* the measure also counts 62 to 129 on the published Fit females `pfh0`, `pfd0` and `pfe0`, whose look was
approved. Look at one in the client before calling these holes or trusting the measure on females.

### D3 Hidden belt (`tailor.shirt` with `utility.made(dress=True)`)

The shirt is meant to be tucked in. Its visible cloth ends where the body's own chest faces enter the pelvis (`capped`),
a line nobody placed against the belt. The belt lies 10 to 38 mm below the waist joint. In front the shirt ends 23 to
49 mm below that joint; behind, about level with it (11 mm below on `pfd2`). R23's fuller belly also moved the male waist ring by 18 to 37 mm.

| Share of the front belt hidden | Human | Dwarf | Elf | Orc | Troll |
|---|---|---|---|---|---|
| Male Large, R23 trial | 68% | 81% | 78% | 76% | 98% |
| Female Large, R23 trial | 97% | 63% | 98% | 100% | 100% |
| Male Fit, published | 0% | 0% | 0% | 0% | 11% |
| Female Fit, published | 49% | 27% | 52% | 60% | 89% |

*Correction:* for a tucked shirt with a dress belt, place the turn-under line against the belt's top edge in each
direction round the waist, and keep the hidden dome behind the belt's inner face. This is a line per body, not a fixed
shortening. The dome keeps the contract's overlap, so bending opens nothing, and the belly keeps its volume.

*Watch:* the belt's outer face stands 9 to 28 mm off the trousers, where strap and clearance account for 7. A raised
hem will show that. If it reads as floating, fit the strap to the waistband's slope as part of D3.

*Gate:* front belt cover per direction, limit set from the approved Fit males.

### D4 Bartender rear belt (`tools/tailorkit/bib.py`, `waistband`)

The band takes the largest radius over its height, then the largest of each direction and its neighbours, then smooths;
the utility belt goes on top and smooths again. In the small of the back the radius changes fast, so the error adds up.
Belt face over shirt: 14 to 15 mm at the sides on both, but 34 to 36 mm behind on `pmo2` and 28 to 33 mm on `pmh2`.

*Correction to try first:* run the band along the convex outline of what is worn, as a taut strap lies. `bag.strap_path`
already does this for the shoulder bag. Check the cross-back straps still meet the belt.

*Gate:* rear stand-off against the sides, limit taken from the accepted `pmh2` result.

### D5 Contract guard

Nothing compares the body being fitted with the contract's recorded hashes. Refuse a build when they differ. That is the
only cache work needed: the drape cache is already keyed by its input geometry.

## What was found carrying it out

The sections above stay as planned. Where they differ from this one, this one holds.

* **D1** as planned (`lanyard.mended`, gate on `strapBelowCard`). `pfd0`, `pfd2`, `pfe2` and `pfh2` lose rays; the straps of
  the other 16 bodies are bit-identical.
* **D2 was a tear, not the yoke.** Setting the sleeve in moved the two sides of a texture seam by different amounts, up to
  26 mm apart, on every body tried. The yoke only carried the tear into sight. Points at one place now move as one
  (`mask_eased`); the sleeve's cap follows the yoke, and the neckline stays on its collar. All 20 bodies measure 0 holes.
* **The open question on the Fit females is closed.** Their 62 to 129 holes were read through the open collar: the
  measure had left out the neck.
* **`pmh0` does have the tear**, up to 13.7 mm, hidden inside its sleeve. The premise that its office outfit stays
  byte-identical no longer holds. No baseline v2 has been written.
* **D3 needed three steps.** Ending the shirt at the belt (`belted`) hid no belt with the wearer standing straight, and
  passed. In the client it opened a dark gap over the belt on all five Large females as soon as they stood with a twist.
  Trousers had also shown there before, at the back, in ordinary poses. So the shirt's hidden end now hangs as a tail
  (`TAIL`) inside the trousers, and the trousers' run into the shirt is let in behind the belt (`let_in`).
* **D3 gate.** `waist.bared` leans the chest 12 degrees in eight directions and turns it 15 either way, and reads how much
  trouser shows over the belt. Limit 4 mm on the average all round. The trial that opened the gap read 5.7 to 15.6 mm;
  the ten bodies now read 0.4 to 2.8 mm, and `pmg2` 3.8. A measure of a rigid outfit standing straight says nothing about
  what shows in motion.
* **The tail then came out through the belt** at the hip of every Large female standing (worst on `pfg2`), and by up to
  76 mm in a walk: the gate read the trousers only. A waist is not round, and with the chest turned its wide side swings
  into a narrow one. The tail is now shorter, leans in more, and lies inside the trousers' narrowest line within 9 degrees
  either way. `waist.poked` reads it in the same moves as `bared`; limit 2 mm. The first tail read 0.6 to 12 mm (over the limit
  on all but one of the bodies read), this one 0.1 to 0.3, and 1.4 on
  `pmg2`.
* **Two spots at the waist seen in the retaken pictures.** On `pmd2` a fold of the shirt's hem hung 15 mm in front of the
  belt at the right hip: where the line doubles back, `belted` read its height between the fold's two ends. It now takes the
  lowest, and no cloth at the waist ends under the belt's top edge. On `pmg2` a crease over the belt behind folded so far
  that one of its faces looked inward, which the game does not draw; `laid_open` opens such creases. `waist.edge` reads
  both on the finished outfit; limits 2 mm and 150 mm2. The ten bodies read 0 for the fold, and 0 for the crease but for
  35 mm2 on `pmd2`.
* **The dark spot on `pmg2`'s back was a hole** (client, 2026-12-23): opening the crease beside it left it as it was. Two
  steps moved one copy of a point on a texture seam and not the other, `held_to_contract` and `drawn_under`, and the part
  tore open between them: over the belt in plain sight on `pmg2`, behind the belt or at its edge on the other tucked shirts, and up to
  33 mm at the ends of the trouser legs, under the hems. The published kit does the same. Both steps now move every copy,
  and so does `yoked`, which left what closes a sleeve behind: `torn` found two points of one place 5 mm apart in `pmh0`'s
  sleeves (no edge stood open there).
  `torn` refuses an outfit whose copies came apart, and `waist.undrawn` one whose inside is seen from any side (limit
  50 mm2; that hole read 400, the ten bodies now 0 to 21).
* **Found reviewing the change** (2026-12-23). `torn` compares with the parts as they were made, so it missed a part torn
  while it was cut, as the sleeves of D2 were; `gaping` refuses any finished part that stands open, but for the neck. The
  waist's gates ran only where `belted` had drawn a shirt up; they now run for every shirt tucked in at a dress belt. And
  the strap's easing ended in a step where the strands leave the collar in front, up to 6 mm on `pmg2`, which `strapStep`
  did not read; the strands now come down by 1.5 mm a section and the gate reads across. The trial's client pictures show
  the strap before this.
* **The Fit bodies change, the street vendor too.** The kit as it was before this work (`79e015e69`) still builds the coat
  baseline byte for byte, so every difference is these corrections': on the vendor the evened neckline (4 to 5 mm on the
  males, up to 17 at the nape of `pfh0`), his apron after it, and the torn points of his
  legs closed (2.5 mm on the males, up to 22 on `pfh0`, under the hems).
* **The belly may hang over the belt on Large bodies** (user, 2026-12-22). No front belt cover gate, then: on `pmo2` and
  `pmg2` the belly hides the belt from a camera at eye level, though no cloth lies over it.
* **D4 was mostly the cross-back straps.** Their ends stood up to 12 mm off the shirt under the waistband and propped it
  and the belt up. They now end behind the band, which is drawn tight for a cross-back apron only. Belt face over shirt
  behind: `pmo2` 35 to 19 mm, `pmh2` 29 to 16.
* **The gap at the collar's foot** (user, 2026-12-22: "the collar also leaves a little gap where it connects to the
  shirt on most of the outfits"). No surface is open there: collar and shirt share one edge on all ten Large bodies.
  Two faults looked like a gap. The lanyard's strap was pushed clear of the shirt one section at a time, so round the
  back of a male's neck it ran in and out of the collar in zigzags, up to 16 mm between neighbours, with the shirt white
  between them; neighbours are now pushed together (`lanyard.eased`, gate on `strapStep`). And the neckline stepped up to
  5 mm off an even line behind the neck, which put dark notches along the collar's foot and a slit up it; it is now
  evened round the neck (`tailor.levelled`), except under a hood. Both faults are in the published Fit office workers of
  the males as well (`pmh0`, `pmo0`, `pmg0` measured), so a rebuild changes those.

## Rules that bind this work

* **Accessories may clip** (user, 2026-11-25 and 2026-11-26). No clearance or motion gate on what hangs from the belt or
  neck slot. D1's gate is about the strap's own shape, D4's about the part that holds the belt on.
* **Never add keys to an existing garment kind's defaults**: the design digests are pinned in `coat-baseline-v1.json`.
* **Approved Fit looks stay.** The coat baseline pins the office worker on `pmh0`, `pfh0` and `pmg0`, and the street
  vendor's outfit with them. Apply D2 and D3 only where a body measures the defect, so that `pmh0`, which has neither,
  stays byte-identical. `pfh0` and `pmg0` measure some of both and may change: then stop and show the user before writing
  a baseline v2.
* No outfit rebakes as part of body work, and no body edits here.
* Launcher: TailorKit is not a phenotype CLI and runs directly (`python -m tools.tailorkit`). The shared launcher and
  its migration evidence are for the body audit (step 6).
* One game client on the machine: wait for a running one. Runs are short, keyhole off, frame rate capped at 200. Four
  threads for previews. Codex's worktree is read-only.

## Steps

Commit after each step. Each is resumable from its commit and `.tmp/r23-fit/`.

**0. Freeze the baseline.**
Copy `tail24/r23`, `stock/`, `metrics24.json`, `r23-fitting-review/`, `stage23/hak` and the scene scripts (`pair24.py`,
`screen24.py`) from the last trial (`$large`) into `.tmp/r23-fit/baseline/`, with a hash list, since that worktree may be
retired. Point `$large`, `$stock` and the diagnostics at the copy. *Done when* the census on the copy repeats `trial-r23-large.jsonl`.

**1. D1 and D5**, test first. Synthetic cases: a gap at the ring's end, a gap mid-ring, no gap (output unchanged), too few
rays. *Done when* all 20 bodies pass the strap gate and bodies that lose no ray are byte-identical.

**2. D2** on `pmo2` and `pmg2`, then `pmh2` as control. Iterate from the saved `held` steps, which takes under two minutes a
try instead of a full build. Look at one published Fit female in the client. *Done when* both read clean in the measure and
in the client, and the shoulder line still runs from collar to sleeve.

**3. D3** on `pmh2`, `pmg2`, `pfg2` and `pfd2` (widest spread), then the rest. *Done when* the buckle shows on all ten, no
gap opens between shirt and trousers standing, sitting or arms up, and there is no shelf at the waist.

**4. D4** on `pmo2` and `pmh2`. *Done when* the Orc's lip is gone and the Human is no worse.

**5. Full trial.** Build the twelve outfits: office on all ten Large, bartender on `pmh2` and `pmo2`. The last trial took 10 to
16 minutes a build. Run the census and gates, then repeat the last trial's client scene (46 actors, 58 shots: front, back,
arms up, walking, without lanyard) with the same cameras. Add sitting and crouching for `pmh2`, `pmo2`, `pmg2`, `pfd2` only.
Verify the client loaded the candidates (`screen24.py` checks each actor's parts). Then run the tests
`tools/test_impact.py` selects and `coat_baseline` for the office and vendor outfits.
**Stop: the user judges the look.**

**6. Body audit, separate.** Findings only, on its own branch, after step 5 is accepted. Re-run the 17 clips on the ten bare
bodies, add clips only where a joint's extreme is not covered, and render the worst frame per joint. The merged review
found no new crossings, splits or turned faces, so expect few findings. A body change needs its own candidate and review.
Done 2026-12-29: [findings, and what was fixed](../phenomorpher/large-bodies-motion-audit.md).

## Deliverables

One review page with matched before/after pictures and the census per body; a findings table in this file (cause, fix,
commit, result, limits); tests and gates in the kit; README updated. Raw measurements and hashes stay in `.tmp/r23-fit/`.

## Decisions for the user

1. **Look approval** after step 5: given 2026-12-23 for the twelve trial outfits (office worker on the ten Large bodies,
   bartender on `pmh2` and `pmo2`). It covers neither publishing nor the changed Fit outfits.
2. **Republishing.** The published Large outfits were built on the pre-R23 bodies, and `pfd0`'s strap is wrong in
   `srn_office` today. Which outfits and bodies to republish is asked after step 5; other outfits built by the same code
   have not been measured.
3. **Order with draft PR 288** (26 Human outfits). It changes `tailor.py` too and already conflicts with `main`.
   Recommended: land this first, since its new shirts use the same yoke; PR 288 then merges `main` and rebuilds its drafts.

## Found in the republished outfits

* The Fit office worker's buckle stood half behind his shirt, its corner torn through (Human and Dwarf males, client,
  2026-12-24; user: "fix the belt buckle on the Fit bodies"). `belted` held the shirt out to the waist's envelope all the
  way down to the belt; before, a Fit body's shirt curved in over it. `rounded_in` curves it in again on the Fit bodies,
  and `waist.buckled` refuses a shirt before the buckle. The Fit
  Troll male is left out of both (`tailor.BELLIED`): with the curve and a buckle 3 mm thicker it came through
  his shirt in the client, though the check read 80% clear, and the user chose his belly over the belt (2026-12-24). The Large bodies are unchanged: there the belly may hang over.
  The other nine and their blazers were republished on 2026-12-24 (user: "Republish them").

## Ready to use

Ignored, in this worktree:

* `.tmp/runtime-bindings/r23-fit-001.json`: Python 3.12.14, Blender 5.2, game client, all hash-bound.
* `.tmp/r23-fit/baseline/`: census of the trial's ten Large and the ten published Fit bodies; saved build steps for
  `pmo2` and `pmg2`, final shapes for those with `pmh2` and `pfd2`; their drape results.
* `.tmp/r23-fit/diagnostics/`: `census.py` (one built outfit), `census.sh` (many), `holes_metric.py`, `holes.py` (holes by
  build step), `yoke_ablation.py`, `band.py` (bartender belt), `proto.py` (strap prototype). `open_edges.py` and
  `stages.py` still count holes with an earlier crop that gives false ones; use them only for open edges and belt heights.

`.tmp/r23-fit/env.ps1` sets the machine's paths. From the repository root:

```powershell
. .tmp/r23-fit/env.ps1
& $python -B .tmp/r23-fit/diagnostics/census.py srn_office pfd0
```

Build one outfit into a fresh folder:

```powershell
& $python -B -m tools.tailorkit build .tmp/r23-fit/trial-1/office/pmo2 --design office --body pmo2 --body-pack srn_body --body-textures srn_body_tex --xatlas $xatlas --blender $blender --nwn-root $game --resources srn_body --resources $stock
```
