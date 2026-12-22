# Open blazer detail study

The optional `jacket --detail` build adds seven closed pieces to the open office blazer after fitting
robe 221. The painted build remains the default. A detailed blazer requires an open cut.
Both [puffer cuts](puffer-detail.md) also support the option.
No pack or published recipe changes here.

Use the Python, shared tools, donor and animation setup in [Coat baseline](coat-baseline.md). Use a
verified office build from that Blender 5.2.1 reference for both sides of the comparison. Set `$before`
to the root containing each body's `office` and `coat5010` folders. Choose a fresh output under `.tmp`.
Start with `pmh0`, then repeat on `pfh0` and `pmg0`, one at a time.

```powershell
$body = 'pmh0'
$after = ".tmp/blazer-detail/$body/coat5010"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '4'
& $python -B -m tools.tailorkit.coat_baseline $before --body $body --job office --job coat5010
if ($LASTEXITCODE) { throw 'Baseline verification failed' }
& $python -B -m tools.tailorkit jacket $after --body $body --body-pack srn_body --number 5010 `
    --xatlas (Join-Path $tools 'xatlas-0.0.11') --donor "$inputs/donor/ascii/pmh0_robe221.mdl" `
    --animations "$inputs/animations" --over "$before/$body/office/resources" --over-number 5010 `
    --kind blazer --model office --open --detail --sheet
```

## What to compare

- The cut follows sections of the fitted outer shell, with widths and button placement scaled by the
  height from the torso joint to the opening's top. The collar bridges the two notches over the neck.
  Each button takes a single binding from its fastening so the disc stays rigid.
- `robe.json` records the scale and vertex ranges under `fit.detail`. The original vertices, faces,
  skin weights, bone order and rest frames in `robe.npz` should remain identical. The atlas is rebuilt.
  Colour stays at 2048 square and relief at 1024 square. Seams, stitches, chest welt, back vent,
  buttonholes and cuff buttons stay painted. The front buttons use the first leather channel.
- Inspect both nine-pose sheets for protrusions or separation at the nape, opening and hips.
  The percentage inside the outfit counts vertices. Adding detail changes that denominator.
  Compare the same vertex ranges when investigating a difference.
- After permission to launch the client, compare idle, walk and sit on the same outfit with matched
  camera and lighting for each body. Visual review precedes a decision on puffer detail.
  Republishing and a twenty-body run each need separate approval.
