# Staging the nine reviewed coats

The [production reference](coat-production-v1.json) pins the actual client comparison
resources for the closed puffer (4020), open puffer (4021) and blazer (5010) on
Human male (`pmh0`), Human female (`pfh0`) and Troll male (`pmg0`). It covers 45 robe
files, three unique seated overlays and the four existing body overlays they inherit.
The [baseline](coat-baseline.md) still describes the earlier painted coats used for
timing. The production reference pins that lock for the underlying outfits, donor,
rigs, stock animations and runtime.

Since 2026-12-24 the street vendor and the office worker are republished with other
shapes (the fitting corrections, a longer short sleeve, a deeper tuck: [baseline
v2](coat-baseline.md)). The nine coats here still stand on v1's outfits, which the kit
no longer builds; `--reuse-outfits` needs those saved builds. Stage the coats again
over the republished outfits before they are published.

## Build and check

Use the bundled Python and local Blender binding from the baseline setup. Run from
the repository root. Supply the verified Blender 5.2.1 vendor and office builds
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
& $python -B -m tools.tailorkit.coat_production $stage --build --inputs $inputs `
    --reuse-outfits $outfits --blender $blender --xatlas (Join-Path $tools 'xatlas-0.0.11')
if ($LASTEXITCODE) { throw 'Coat staging failed' }
& $python -B -m tools.tailorkit.coat_production $stage
```

Each serial job runs the normal `jacket` command with `--detail --shoulders --seated`.
Omitting `--seated` keeps the earlier animation path. For one-off work, add all three
flags to the [blazer](blazer-detail.md) or [puffer](puffer-detail.md) command.
The optional `--sheet` reads the extra joints and clips from the staged overlay.
The flags alone do not verify the approved bytes. Use the full command above to
check the source, outfit and resource hashes and produce the nine-bake handoff.

## Reading the stage

- Each `<body>/coat<number>` contains the final skin in `robe.npz`, model and tint
  in `ascii`, five robe files in `resources`, the separate overlay in `overlays`
  and the build and fit records. `bake.json` pins the overlay name, hash and parent.
- `body-overlays.json` lists three additions for a future body contract. The
  `body-overlays` folder also includes copies of the four required parent models
  for the publisher's dependency check. Only the three entries in `add` are new.
- `street-vendor.ledger.json` covers six puffer bakes and `office.ledger.json` covers
  three blazer bakes. They cover this review group only. Keep the shipped ledgers.
- `production.json` records wall seconds, input and helper digests and hashes of
  the local records and skins. A failed or interrupted run without this file is
  incomplete. A byte mismatch needs investigation before changing the reference.

This command stages a candidate without modifying the body contract, registry,
published handoff or packs. The existing ArmorKit publisher adds new registry
parts and requires the complete body set. Replacing existing robe numbers needs a
separate release path with published-file checks, shared maps, icons and handoff
updates. Compare against the shipped outfits and obtain rollout and publication
approval before proceeding.
