# Coat baseline on Blender 5.2.1 LTS

Use [the v1 reference](coat-baseline-v1.json) for speed comparisons. Both outfits use Blender **5.2.1 LTS**
(build `9e2066aef7ef`, the latest installed on 2026-12-19). Blender drapes the outfit. The jacket command fits
over its compiled parts, so a puffer must use the rebuilt vendor and a blazer the rebuilt office worker.
All 15 builds passed their gates on clean main `8d38c227eb2a2f876e26af3b78f38dce7e7dac8a`. No pack changed.

**v2 (2026-12-24).** The kit no longer makes v1's bytes: the R23 fitting corrections changed the vendor and the office
worker (PR 298), the street vendor's short sleeve ends at 0.6 of the upper arm, not 0.45, and a tucked shirt's hidden end
runs 4 cm into its trousers (user, 2026-12-23: "Publish"). [The v2 reference](coat-baseline-v2.json) pins both outfits
and their three coats as republished on all twenty bodies, on the same three bodies, inputs, Blender and layout library as
v1: 534 files, 257 of them v1's own bytes. Its `builds` name the commit and code digest of each job (the vendor and its
coats `3acdbadeb`, the office worker and its blazer `cc974a181`, which differ only in the tuck) and its `runtime` the
Python they ran on (3.12.10, with v1's packages). The commands below verify and build against v2. Before v2 was merged the
office worker was republished once more, on the Fit bodies but the Troll male, with its shirt curved in behind the belt so
that the buckle shows (user, 2026-12-24: "Republish them"): v2 pins those files for `pmh0` and `pfh0`, and `bodies` under
`office` and `coat5010` names their commits (outfits `803c3b61d`, blazers `a523d2505`).

v2's body pack pin was renewed on 2026-12-29 (user: "renew the a_ba_custom pin"). The pistols' clips (PR 319) rewrote
`srn_body/a_ba_custom.mdl`, so a `--build` against v2 stopped at its input check. No resource changed: the nine coats
were built again on main `742baf1e9` over the saved v2 outfits, with the new file, and all 45 files are v2's own bytes.
The outfits were not built again; an outfit reads the animation chain for its model check alone. v1's pin stays as written.

Its `srn_fa_h0.mdl` pin was renewed the same day for body contract 1.12.0-rc.4, whose women sit with new arms
([motion audit](../phenomorpher/large-bodies-motion-audit.md#what-was-changed)). `pfh0`'s three coats were built again with the
new file and are v2's own bytes; no file `pmh0` and `pmg0` are built from changed.

v1 stays as it was written: the [nine staged coats](coat-production.md) were built over v1's outfits, and their reference
pins v1's hash. `--reference v1` verifies saved v1 builds; a `--build` against v1 stops at the street vendor's changed design.
The coats were staged again over v2's outfits on 2026-12-29 ([production reference v2](coat-production-v2.json)); they
were shot in the client the same day, and the user approved their look. Their release is a separate step.

**v3 (2026-12-29).** [The v3 reference](coat-baseline-v3.json) pins both outfits as published on all twenty bodies
(`bodies`), for [production reference v3](coat-production.md). Its 3,260 files are the publication builds, gathered and
held to the hashes the parts handoff records (materials apart, which publication rewrites for shared maps); the three
bodies v2 covers wear v2's own bytes. It pins no plain coat, and its outfits are verified, not built:
`coat_baseline <root> --reference v3`. The donor, clips, Blender and runtime pins are v2's.

Since the same day a puffer is drawn in to the body on every body but the Fit Human man and woman (`jacket.fit_room`),
so the kit no longer makes v2's bytes for the Troll man's two puffers (`pmg0` `coat4020` and `coat4021`). Their saved
builds still verify. A `--build` that would make them is refused before it starts (`coat_baseline.UNBUILT`): build the
Human bodies with `--body`, and the Troll's blazer with `--reuse-outfits` and `--job coat5010` over his saved outfits.

## Reproduce or verify

Work from the repository root. Use the bundled Python 3.12.14, shared `itemkit-python-v1` on `PYTHONPATH`,
xatlas 0.0.11 for Windows CPython 3.12, and the pinned cleanmodels 4.17.5. The lock records library versions,
the original kit digest, designs, body and animation models, Blender and xatlas binary hashes, and each output
resource by name and SHA-256. The kit digest identifies the original code. Later speed work must be able to
change code while reproducing the same files.

Keep inputs and generated results ignored. Under `$inputs` (here `.tmp/coat-baseline`) supply these files.

- `donor/pmh0_robe221.mdl` is SWLOR robe 221 from nwsync, compiled, 97,504 bytes, manifest SHA-1
  `4ee6d96d9002549b3da83cfff9607db46bbec522`. The builder reads its 151,256-byte ASCII decompile from
  `donor/ascii/pmh0_robe221.mdl` (use `tools.armorkit.export.decompiled`, writing cp1252 with LF line endings).
- `animations/` holds the stock compiled models `a_ba`, `a_ba_casts`, `a_ba_coat`, `a_ba_med_weap`,
  `a_fa` and `a_fa_coat` with the `.mdl` extension. The remaining chain comes from `srn_body`.

Resolve `$python`, `$blender` and `$game` from the local runtime bindings. The first two are executables and
the last is the game installation root. The first command below checks existing results without building.
Each build invocation needs a fresh output directory.

```powershell
Import-Module ./tools/SrnTools.psm1
$tools = (Get-SrnToolsRoot).path
$env:PYTHONPATH = Join-Path $tools 'itemkit-python-v1'
$inputs = '.tmp/coat-baseline'
$runtime = @('--inputs', $inputs, '--blender', $blender, '--xatlas', (Join-Path $tools 'xatlas-0.0.11'))
& $python -B -m tools.tailorkit.coat_baseline "$inputs/base"
& $python -B -m tools.tailorkit.coat_baseline "$inputs/full" --build @runtime --nwn-root $game
& $python -B -m tools.tailorkit.coat_baseline "$inputs/loop" --build @runtime --body pmh0 --reuse-outfits "$inputs/base"
```

The full run built vendor, office, closed puffer, open puffer and blazer serially for each body; against v2 it is now
refused for the Troll's puffers (above), so add `--body pmh0` or `--body pfh0` to it. It passes
`srn_parts` and `srn_robe` to the compiler. Adding an already published outfit pack trips the duplicate-name
gate. The short run checks both outfits before and after reusing them. To isolate the blazer, add
`--job coat5010` to that build. To verify a coat-only output directory, omit `--build` and specify the
same body and one `--job` per coat in that directory. Each job checks the bake gates
and exact contents of its top-level `resources/`. The 534 files include the belt variants in their parent
outfits. The variant subfolders duplicate those files. Logs, ledgers and generated staging files are excluded.

**Since 2026-12-23** `srn_body` has lighter neck skins ([neck tone](../phenomorpher/neck-tone.md)). A new build of vendor or
office therefore differs from the v1 reference in one file per body, `<body>_neck4020.plt` or `<body>_neck5010.plt`. The v1
hashes stay as recorded on 2026-12-19. The coats do not read these files.

## Timings and triangles

The original serial run took about 51 minutes. Human male drapes may have been cached. Other bodies started
cold. Coat cells give wall seconds / triangles. Trolls exceed the approximate 15,000 target but remain
below the 30,000 limit.

| Body | Vendor s | Office s | 4020 | 4021 | 5010 |
|---|---:|---:|---:|---:|---:|
| Human male `pmh0` | 324.1 | 210.5 | 143.6 / 10,261 | 113.9 / 11,558 | 117.2 / 11,320 |
| Human female `pfh0` | 417.8 | 273.2 | 73.7 / 10,161 | 91.7 / 10,526 | 90.9 / 11,167 |
| Troll male `pmg0` | 420.4 | 377.7 | 108.4 / 15,604 | 124.9 / 17,460 | 148.9 / 18,073 |

On a separate serial Human male repeat, 4020 took 97.9 s and 5010 took 96.4 s. All ten resources matched.
Cold Human male outfit repeats also matched all 163 files. Timing the blocking Blender subprocesses
inside each build gave 29.59 + 2.85 s of 343.87 s for vendor (9.4%) and 25.81 s of 219.30 s for office
(11.8%). These times include Blender startup and I/O. A warm drape cache can skip those calls.
The new runner also rebuilt 4021 over the repeated vendor outfit with `--profile` in 94.2 s. Its five
resources matched, bringing the Human male repeat to 178 of 178 files.

The original Human male stage profiles also matched all ten files. Times below exclude nested calls to
other instrumented kit functions. The totals include unlisted work.

| Work | 4020 seconds | 5010 seconds |
|---|---:|---:|
| Whole profiled build | 134.3 | 125.8 |
| `texture.spread` (2 calls) | 42.2 | 19.8 |
| `texture.grain` (8 / 11 calls) | 26.5 | 34.9 |
| `robe.place` and `robe._tops` | 21.9 | 20.0 |
| `tailor.texels` (11 calls) | 11.0 | 10.5 |
| `robe.inside` | 7.4 | 3.8 |
| `tailor.occlusion` | 4.4 | 6.6 |

For future profiles add `--profile` to a build. It writes one cProfile file per job in the output root.
Use the same profiler on both revisions. cProfile accounts for nested calls differently from the original
stage timer. Compare unprofiled wall times separately, alternating old and new runs over the same outfits
and reporting the median and range. Keep cache state explicit. No saving has been measured yet.

## Differences from the published coats

Checked all 45 shipped files against [the handoff](../armorkit/parts-handoff.json) at the baseline commit.
Each new coat matches only its material file. Its model, tint texture, normal and roughness maps differ.
The office outfit reproduces the published non-material content by hash. Publishing rewrites material
references to shared maps. For all three blazers the vertex triples of every face match in order, with at
most 1, 1 and 4 micrometres of coordinate drift respectively. Tiny coordinate changes can change xatlas
charts and the resulting textures. The original numeric environment remains uncertain.

For puffers, the table gives the largest distance from a vertex to the nearest vertex on the other mesh,
in both directions, in millimetres. This sampling measure is sensitive to triangulation and cannot certify
fit or clearance.

| Body | 4020 rebuilt → shipped / reverse | 4021 rebuilt → shipped / reverse |
|---|---:|---:|
| `pmh0` | 20.6 / 16.5 | 11.7 / 11.8 |
| `pfh0` | 32.0 / 44.2 | 35.6 / 48.7 |
| `pmg0` | 28.8 / 28.8 | 28.8 / 28.8 |

The older Blender 4.0 comparison also differed on `pfh0` and `pmg0`, including the underlying vendor models.
To isolate the outfit, I ran the current `jacket.made` directly over `srn_vendor` 4020 with the same donor
and animations, before unwrap or painting. Both Troll fits recovered the shipped face triples in order
(15,595 and 17,431 triangles), within 1.5 micrometres per coordinate. The vendor inputs explain the large
Troll shape change in this comparison. Human female fits still had 10,502 and 11,546 triangles against
10,460 and 11,502 shipped. Maximum rebuilt-to-shipped nearest distances were 28.0 and 27.1 mm.
The outfit change alone cannot explain that result. Keep the cause open and inspect both female puffers
before any release.

## Approved next steps

1. After the baseline PR merges, start the second PR from main. Add the optional nine-pose sheet at four
   preview threads. Optimize spreading and reuse the texel calculations, then reprofile before considering
   grain, distance queries or additional caching. Preserve the current up, down, left, right tie order,
   one-pixel steps, no edge wrap and finite pass counts. Test empty, full, isolated and competing seeds
   against the original. The raster is already cached. Reuse corners and weights and avoid recomputing
   3D points for each scalar mark. Check all 534 resources because the texture helper also serves outfits.
2. In a separate third PR, model the blazer lapels, collar, pocket flaps and front buttons on the fitted
   robe 221. Keep seams, stitching, vent, welt and cuff buttons painted. Use the 2048 colour and 1024
   normal limits. Start with `pmh0`, then `pfh0` and `pmg0`. Keep shoulder and motion fixes separate.
3. Ask before launching the game. Compare the same framing, lighting, outfit, pose and camera before and
   after on all three bodies in idle, walking and sitting. Use this baseline for the detail comparison
   and the shipped assets for a separate migration review. The user reviews the blazer by eye before
   puffer detail is proposed. Republishing and a twenty-body run each need explicit approval.
