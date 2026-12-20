# Puffer detail study

Use `jacket --detail` to add a raised zipper, slider, pull and slanted pocket welts to either fitted
street-vendor puffer. Without the flag the zipper stays painted. The cut, baffles, rig and fit over the
vendor outfit come from the same robe 221 pipeline on both sides.

## Reproduce an offline pair

Follow [Coat baseline](coat-baseline.md) for the tools, donor and animations. Set `$before` to the root
of the verified Blender 5.2.1 builds, including the vendor outfit. The published puffers differ from
this baseline. Keep any comparison against shipped assets separate.

```powershell
$body = 'pmh0'
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '4'
& $python -B -m tools.tailorkit.coat_baseline $before --body $body --job vendor --job coat4020 --job coat4021
if ($LASTEXITCODE) { throw 'Baseline verification failed' }
foreach ($number in 4020, 4021) {
    $after = ".tmp/puffer-detail/$body/coat$number"
    if (Test-Path -LiteralPath $after) { throw "Choose a fresh output folder for $after" }
    $cut = @()
    if ($number -eq 4021) { $cut += '--open' }
    & $python -B -m tools.tailorkit jacket $after --body $body --body-pack srn_body --number $number `
        --xatlas (Join-Path $tools 'xatlas-0.0.11') --donor "$inputs/donor/ascii/pmh0_robe221.mdl" `
        --animations "$inputs/animations" --over "$before/$body/vendor/resources" @cut --detail --sheet
    if ($LASTEXITCODE) { throw "Puffer $number failed" }
}
```

## Review

- Check the original range of each array in `robe.npz` against the reference. Only the new pieces
  should extend the mesh and skin. Their vertex ranges are in `robe.json` under `fit.detail.pieces`.
- On 4020 the tape follows the centre of the front, stopping above the turned hem. On 4021 it follows
  each open edge separately. Teeth and stitches stay in the maps. The slider and pull share a single
  skin binding. Inspect the pull against the collar when zipped and against the lower folds when open.
- Compare the front and side poses for gaps, buried trim and exposed lining. Track existing shoulder
  and armhole issues separately. Repeat on `pfh0` and `pmg0` before the three-body client comparison.
- Launch the game only with permission. Compare matched idle, walk and sit views before considering
  release. Publishing and a twenty-body rollout each require separate approval.
