# Itemkit comparison module

The weapons are released from the normal `srn_weapon` pack, with their carrier
table in `srn_2da`. This directory contains only the separate comparison module,
its environment and its experimental motion overlay. There are no duplicate
weapon HAKs or module-local copies of the released weapon blueprints.

See [the release guide](../../docs/items/approved-weapons-release.md) for the
weapon designs, grouping assignments and normal pack build.

## Build the test fixture

Build the normal packs first, then run from the repository root:

```powershell
Import-Module ./tools/SrnHaks.Common.psm1 -Force
$erf = Get-SrnTool -Name erf
$source = Join-Path (Get-Location) 'test-modules/weapon-waves'
$out = Join-Path (Get-Location) 'output/weapon-waves-test'
New-Item -ItemType Directory -Force -Path $out | Out-Null
foreach ($folder in Get-ChildItem "$source/haks" -Directory) {
    & $erf -c -e HAK -f "$out/$($folder.Name).hak" $folder.FullName
    if ($LASTEXITCODE) { throw "Failed: $($folder.Name)" }
}
& $erf -c -e MOD -f "$out/sw_weapon_w2.mod" "$source/module"
if ($LASTEXITCODE) { throw 'Module build failed' }
```

Use a separate NWN user directory. Supply the released `srn_weapon.hak` and
`srn_2da.hak`, the existing `srn_body.hak` and `srn_body_tex.hak`, plus the two
fixture HAKs built above. The module IFO records the priority order. It starts
on Cougar Knife pair 11; click the male reviewer for the next pair or the female
for a 60-second action test. Every published weapon finish has a male/female NPC pair;
`SwPairCount()` in the generated `sw_pairs.nss` gives the count (91 pairs after weapon wave 13).
The first 47 are:
the ten designs of the original weapon waves 1 and 2 (2026-11-03, `sw1_` and `sw2_`,
not the later melee waves), all three Cougar blades and both Colt finishes (`sw3_`),
the Vibro Blades Sword and the Ares Predator IV (`sw4_`), the five melee wave 2
designs (`sw5_`: Ceramic Knife, Extendable Baton, Tomahawk, Baseball Bat, Stun Staff),
the four melee wave 1 designs (`sw6_`: Survival Knife, Sword, Club, Claymore),
`sw7_` (Vibro Blades Knife, Rapier, Combat Axe, Spear), `sw8_` (Sai, Mace, Macauitl,
Nodachi, Pole Arm), `sw9_` (Katar, Tonfa, Telescopic Staff), `sw10_` (Kris,
Monofilament Sword, Jupiter Taser Club, Rattan Stick), and `sw11_` (Fichetti
Security 600, Yamaha Pulsar, HK MP-5 TX, AK-97, Defiance T-250). The Cougar, Colt,
Vibro, Predator and later weapon pairs occupy the southern rows and are included in
the full selector cycle. Later waves (`sw12_` on) were added by `tools.itemkit.publish`. The area is
160 x 80 m: it was widened eastward from 80 m on 2026-12-22, when wave 13 had filled all six rows to
x 75, and has room for 138 more pairs east of that. No reviewer moved.
The Vibro and Predator pairs were added 2026-11-05. In this
module's client the selector stages both pairs and both bodies hold the weapon (static
inspection); their 60-second attack tests were not run. The `sw5_`–`sw11_` pairs were
added between 2026-11-13 and 2026-11-17 and have not been run in this module's client.
Each was reviewed in its own itemkit fixture instead. Both shipped Human bodies are
represented for every weapon/finish.
Launching and client controls remain manual.

`sw_f7motion` and `sr_f7_*` are itemkit experiments only. They retain the approved
Ingram, AK and Crossbow body poses; the test F7 selector also recognizes both Colt
finishes. They do not ship in the normal release packs. Production weapon
animations will be implemented through the PhenoMorpher toolkit. Do not install
these prototype roots or event hooks globally.

The original client review captures remain in `review/`. The original 202-payload
manifest and validation report are retained there as historical approval evidence
from commit `5b105893bf187529c84bd0a81ebca9fe0d5e4447`; their old private-HAK paths
describe that commit, not the restructured layout. The current `manifest.json`
and `validation.json` describe this fixture's current payloads and dependencies.
The new grouping migration has native/package checks; a fresh in-game review of
that migration is not claimed.
