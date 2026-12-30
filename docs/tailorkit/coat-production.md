# Staging the detailed coats

The [production reference](coat-production-v1.json) pins the actual client comparison
resources for the closed puffer (4020), open puffer (4021) and blazer (5010) on
Human male (`pmh0`), Human female (`pfh0`) and Troll male (`pmg0`). It covers 45 robe
files, three unique seated overlays and the four existing body overlays they inherit.
The [baseline](coat-baseline.md) still describes the earlier painted coats used for
timing. The production reference pins that lock for the underlying outfits, donor,
rigs, stock animations and runtime.

Since 2026-12-24 the street vendor and the office worker are republished with other
shapes (the fitting corrections, a longer short sleeve, a deeper tuck: [baseline
v2](coat-baseline.md)), and the kit no longer builds v1's outfits.

**v2 (2026-12-29).** [Reference v2](coat-production-v2.json) pins the same nine coats
staged again over the republished outfits (user: "finish it up and update the PR"),
with the body pack's coat overlays as they are since the pistols' clips (PR 319):
`srn_ba_coat` and `srn_fa_coat` changed, the other two parents did not. It pins
baseline v2's hash. Of its 45 robe files 9 are v1's own bytes, and the three seated
overlays were v1's. All nine pass their gates (13,326 to 21,024 triangles). The nine
were built twice on main `742baf1e9` with this change, 31 and 22 minutes, to the same
bytes; the second run is this command's own.

v2's pins were renewed the same day for body contract 1.12.0-rc.4, whose women sit down and sit with new arms:
`srn_fa_coat`, `srn_fa_h0_coat`, baseline v2's hash and the seated overlay `tk_lap1_pfh0`, which holds the new clips.
All nine coats were built again, three at a time by the same `jacket` command and not by the staging command below: all 45
robe files and the other two seated overlays are v2's own bytes.
The client shots below were taken before that, so the Human woman's seated ones show the old arms. A v2 stage saved before the
renewal no longer verifies: build it again.

v2 was written as a build reference, since the client comparison was of v1's
shapes. The nine v2 coats were shot in the client on 2026-12-29, 27 runs with no
missed shot: in review colours standing, sitting and walking, then in their shipped
colours standing and sitting, beside the plain coats shipping now. Each loads with its
seated overlay and plays all three. Zippers and pulls, pocket welts and flaps, cuffs,
lapels and buttons show. Seen and put to the user with the sheets: the sleeve caps stand
out from the chest on the Human and Large male, as they do on the shipped coats; the
street vendor's apron lies over the lap when seated, as shipped; the blazer's right
pocket flap reads fainter than its left in review colours. The user approved the
look of the nine from those sheets on 2026-12-29. That approves the look alone, not a
rollout or publication. The commands below build and verify against v2.
`--reference v1` verifies a saved v1 stage; a `--build` against v1 stops at the street
vendor's changed design.

**v3 (2026-12-29).** The user asked for the detailed coats on every body before a
release ("All twenty first"). [Reference v3](coat-production-v3.json) pins the three
coats on all twenty bodies: 60 coats, 300 robe files, 20 seated overlays and the 11
coat overlays of the body pack they inherit. It stands on [baseline
v3](coat-baseline-v3.json), which pins both outfits as published on every body.

- Each body sits on the fit of the reviewed body of its kind (`seated.tucked`,
  `seated.broad`). The open puffer's tape, welts and baffles are fitted to fronts that
  end at unequal heights (`trim.Front.rims`, `puffer.tape`, `puffer.pocket`).
- The puffer was the donor's coat scaled to enclose the body and never drawn in again.
  It stood 19 cm off a Large Ork or Troll woman's belly and 11 to 14 cm behind a Troll
  man's back, where the Human man's stands 5 to 8 (per metre of body size). The user
  saw it in the side views ("these three don't look right", then "Yes, pull it in").
  Puffers and blazers are now drawn in by the body's size (`jacket.fit_room`), falling
  plumb below the bust and the shoulder blades. The Human man and woman hang as
  approved, and the Trolls' blazers keep their own room. The user accepted the side
  views of all twenty on 2026-12-29 ("They look right"), from offline drawings.
- The Human man's and woman's coats and overlays are v2's own bytes, and so is the
  Troll man's blazer. The Troll man's two puffers changed, so v2 is no longer built by
  the kit: a saved v2 stage verifies with `--reference v2`, and a `--build` against v2 is
  refused before it starts.
- The 60 pass their gates (9,827 to 21,229 triangles). The stage was built four coats
  at a time on `4a954889e`, 36 minutes, byte for byte the coats built singly before it.
- Not reviewed in the client: the seventeen new bodies, and the Troll man's puffers as
  they now hang. The Dwarf women stay boxy: a short coat over a large bust.

The commands below build and verify against v3.

## Build and check

Use the bundled Python and local Blender binding from the baseline setup. Run from
the repository root. Supply the verified Blender 5.2.1 vendor and office builds of
the reference's baseline (v2: the builds as republished, which `coat_baseline` verifies)
under `$outfits/<body>/vendor` and `$outfits/<body>/office`. The jacket step reuses
their compiled clothes and does not run another drape. Choose a new output for
every build. The verification command can be run again on the saved result.

```powershell
Import-Module ./tools/SrnTools.psm1
$tools = (Get-SrnToolsRoot).path
$env:PYTHONPATH = Join-Path $tools 'itemkit-python-v1'
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '4'
$inputs = '.tmp/coat-baseline'
$outfits = "$inputs/step2-full"
$stage = '.tmp/coat-production/new'
& $python -B -m tools.tailorkit.coat_production $stage --build --jobs 4 --inputs $inputs `
    --reuse-outfits $outfits --blender $blender --xatlas (Join-Path $tools 'xatlas-0.0.11')
if ($LASTEXITCODE) { throw 'Coat staging failed' }
& $python -B -m tools.tailorkit.coat_production $stage
```

Each job runs the normal `jacket` command with `--detail --shoulders --seated`, one
process a coat, `--jobs` of them at once (default one); the bytes are the same either way.
v3's outfits are the publication builds, gathered under `$outfits/<body>/`: `coat_baseline
$outfits --reference v3` verifies them, and does not build them.
Omitting `--seated` keeps the earlier animation path. For one-off work, add all three
flags to the [blazer](blazer-detail.md) or [puffer](puffer-detail.md) command.
The optional `--sheet` reads the extra joints and clips from the staged overlay.
The flags alone do not verify the approved bytes. Use the full command above to
check the source, outfit and resource hashes and produce the stage's handoff.

## Reading the stage

- Each `<body>/coat<number>` contains the final skin in `robe.npz`, model and tint
  in `ascii`, five robe files in `resources`, the separate overlay in `overlays`
  and the build and fit records. `bake.json` pins the overlay name, hash and parent.
- `body-overlays.json` lists the seated overlays (v3: twenty) as additions for a
  future body contract. The `body-overlays` folder also includes copies of the
  required parent models (v3: eleven) for the publisher's dependency check. Only the
  entries in `add` are new.
- `street-vendor.ledger.json` covers the puffer bakes and `office.ledger.json` the
  blazer bakes. They cover this stage only. Keep the shipped ledgers.
- `production.json` records wall seconds, input and helper digests and hashes of
  the local records and skins. A failed or interrupted run without this file is
  incomplete. A byte mismatch needs investigation before changing the reference.

This command stages a candidate without modifying the body contract, registry,
published handoff or packs. The existing ArmorKit publisher adds new registry
parts and requires the complete body set, so it cannot put these in place: the
three numbers are published on all twenty bodies. Compare against the shipped
outfits and obtain rollout and publication approval before releasing. For v2 the
look is approved. v3 was reviewed in the client and published on 2026-12-30
([Published](#published)).

## Release

`coat_release` puts a verified stage in place of the plain coats published under
the same numbers, body by body: with v3, on all twenty bodies.

```powershell
& $python -B -m tools.tailorkit.coat_release $stage                      # the gates alone, nothing written
& $python -B -m tools.tailorkit.coat_release $stage --trial .tmp/coat-release/new --build
& $python -B -m tools.tailorkit.coat_release $stage --apply              # the repository, after approval
```

It first verifies the stage against the reference (`--reference`, default v3), as
above. Then, per staged coat:

- the five robe files replace the published ones of the same names in `srn_robe`,
  each published file first held to the hash its handoff records;
- the handoff entry of that robe takes the new bake, its ledger and `production.json`
  as history, and the new file hashes;
- the two inventory icons of each number are drawn again from the new Human models;
- the seated overlay `tk_lap1_<body>.mdl` joins `srn_body`, byte for byte the pinned one.

The registry, parts tables, blueprints and `hakbuilder.json` do not change: the part,
its bodies, channels and colours stay. A map is replaced under its own name, so no
shared map is made or broken; a material that stays and names a replaced map fails.
The gates also hold the channels of each part across all its bodies, the map size,
the pinned parent overlays in `srn_body` and the robe pack's size.

The seated overlays are additions to the body contract. Before `--apply`, list
them in `docs/phenomorpher/game-ready-assets.json` with their hashes, in a release of
that contract: the command refuses the repository until they are there. A body pack
that moved on since the stage was built fails the parents' pins: renew the reference
and build the stage again.

`--trial` writes a new scratch folder holding copies of `srn_robe`, `srn_body` and the
records, and `--build` packs the two for a client check. A release grants no approval.

## Published

v3 is published: the detailed coats replace the plain ones of robes 4020, 4021 and 5010
on all twenty bodies. A trial release passed every gate, and fifty-five of the sixty coats
were shot in the client from its packs, standing, walking and sitting, in review colours.
The other five are v2's own bytes and were shot in the v2 check on 2026-12-29, not from the
trial: the Human man's three, the Human woman's open puffer and the Troll man's blazer. Of
those, the Human woman's open puffer has not been shot seated since her seated overlay was
renewed for body contract 1.12.0-rc.4; her other two coats, which share it, were. The
user saw the sheets and approved the publication on 2026-12-30 ("Publish and open PR").
`coat_release --apply` then replaced the 300 robe files (246 differ from the plain coats'),
drew the six icons again and added the twenty seated overlays to `srn_body`, listed by
body contract 1.12.0-rc.5 (role `coat-overlay`).

Faults seen in the client and published as they are:

- Seated, the trousers show through the back hem of the blazer on both Troll women, and
  in small spots on both Ork women and the Large Human woman. The user, shown the Large
  Troll and Large Ork women's: "the known faults are acceptable".
- On the Fit Dwarf man a small corner of the shirt shows through each coat at the upper
  arm while walking.
- The vendor's apron, a belt accessory, lies over the puffers' front when seated, most on
  the Dwarf men. Belt accessories may clip.
- The Dwarf women's puffers stand off at the hem, as in the side views the user accepted.
