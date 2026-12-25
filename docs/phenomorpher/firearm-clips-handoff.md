# Firearm clips, effects and sounds: SR_NWN handoff

Everything SR_NWN needs to use the firearm animations, gun effects and sounds shipped from SRN_HAKS. The sources are
[givemedeath/SRN_HAKS#95](https://github.com/givemedeath/SRN_HAKS/pull/95) (contract 1.4.0: clips and sounds) and
[givemedeath/SRN_HAKS#98](https://github.com/givemedeath/SRN_HAKS/pull/98) (contract 1.5.0: gun effects, automatic rifle
clips, recoil and elbow fixes, crossbow carry fix). Contract 1.8.0 rebuilds the pistol and SMG stance clips so they
hold the aim instead of replaying the fire kick ([Release 1.8.0](README.md#release-180-pistol-and-smg-stances-hold-the-aim)).
Contract 1.9.0 adds burst and single-shot clips and rebuilds `fire_rflb`
([Release 1.9.0](README.md#release-190-burst-and-single-shot-fire)). Contract 1.11.0 adds pistol full auto, `fire_pstt`
([Release 1.11.0](README.md#release-1110-pistol-full-auto)).
Check that these have merged before relying on the packs.

Nothing plays these resources yet. SRN_HAKS supplies them, and SR_NWN owns the firing framework and the sound wiring.

## SR_NWN work to do

1. **Crossbow sound mute, as D442 did for slings** (user request 2026-11-07; see [Crossbow sound mute](#crossbow-sound-mute)).
   Rifles and shotguns are crossbow-class, so the crossbow miss sound plays on every shot until this lands.
2. **Map the clips on equip** with `ReplaceObjectAnimation` (see [Playing them](#playing-them)). The gun effects fire
   only when the body plays the replaced names.
3. **Decide burst and full-auto mapping** for `fire_rfla`, `fire_rflb`, `fire_rflt`, `fire_pstb`, `fire_pstt` (pistol full
   auto, with the `fire_hvp_b10` sound, new in 1.11.0), `fire_smgs`, `fire_smgb`, `fire_smgt`, `fire_dpstb` and `fire_smg` (see [Automatic fire](#automatic-fire)), and add
   `fire_dpstb` to the shared names in `ClipSlot`. Tell SRN_HAKS if a clip needs a different round count or timing.
4. **Wire shot sounds** per weapon through `ShotSound` (see [Sounds](#sounds)).
5. **Record the new `srn_body` override** in `sr_firearm_ovr`'s rollback notes: removing `srn_body` also removes
   `a_ba_non_combat.mdl`, which brings back the stock crossbow carry and the rifle through the head out of combat.

## Packs

| Pack | Resource | Change |
|---|---|---|
| `srn_body` | `a_ba_custom.mdl` | Overrides the installed model: stock clips unchanged, 365 clips added, parent still `a_ba_casts` |
| `srn_body` | `a_ba_non_combat.mdl` | New in 1.5.0. Overrides the installed model: `xbowr` keeps its nodes but has no keys; every other clip is stock |
| `srn_weapon` | `wbwsl_b_051`, `wbwsl_b_052`, `wbwsl_b_065`, `wbwsl_m_023`, `wbwxh_t_015` | New in 1.5.0: muzzle flash and casing emitters with their clips (Colt L36 both colours, Ares Predator IV, Ingram, AK-98). 1.9.0 adds the burst clips. Since 2026-12-03 `wbwxh_t_015` also carries `fire_smgs`, `fire_smgb` and `fire_smgt`, for SR's SMGs on base 6. 1.11.0 adds `fire_pstt` to `wbwsl_b_051`; since 2026-12-07 `wbwsl_b_052`, `wbwsl_b_065`, `wbwsl_b_076` and `wbwsl_b_077` carry it too |
| `srn_weapon` | `wbwsl_b_076`, `wbwsl_b_077`, `wbwsl_m_038`, `wbwxh_t_017`, `wbwxh_t_018` | Firearm wave 1 (Fichetti, Pulsar, MP-5 TX, AK-97, Defiance), published with effects. 1.9.0 adds the burst clips to all but the Defiance |
| `srn_weapon` | `srnfx_casing.tga` | New in 1.5.0: tumbling casing sheet |
| `srn_weapon` | `srn_noprj.mdl`, an invisible projectile model (one dummy node) | Added 2026-12-01 for `ammunitiontypes.2da` firearm rows, see [No projectile models](#no-projectile-models) |
| `srn_sound` | 17 WAVs, plus 15 burst WAVs, listed under Sounds | WAVs new in 1.4.0, burst WAVs added 2026-12-01, `fire_hvp_b10` 2026-12-04. No 2DA row references them |

- SHA-256: `a_ba_custom.mdl` `6804b9a9a608a54332979b1adeee5cb6b1ce2a9fac557fb71f0a396739ef62c6` (6,047,808 bytes ASCII,
  1.12.0-rc.3; 1.11.0 shipped `8ef4f8c2…`, 5,392,155 bytes; 1.9.0 and 1.10.0 shipped `a0083e21…`, 5,071,558 bytes; 1.8.0 shipped `df485cc8…`, 4,240,516 bytes; 1.5.0 to 1.7.0
  `71e091a8…`, 4,541,847 bytes),
  `a_ba_non_combat.mdl` `708fd5b94f431e32e4991f960ddcfe16ea2bee9be07c1100f8f876be0cd9e632` (712,917 bytes ASCII). The gun
  parts' hashes are in `docs/items/approved-weapons-v1.json`, which keeps each part's pre-effects hash too.
- Body contract is 1.12.0-rc.3 (candidate), in `docs/phenomorpher/game-ready-assets.json`. No 2DA changed, so `ammunitiontypes.2da`,
  `weaponsounds.2da` and `visualeffects.2da` are SR_NWN's to supply.
- A game patch to `a_ba_custom` or `a_ba_non_combat` would be shadowed by these files.
- `srn_body` now changes every crossbow holder, stock crossbows included: no shoulder carry out of combat.

## Clips

Names are `<action>_<weapon>_<slot>`. All 365 firearm clips (368 total clips including the 3 stock clips) are in `a_ba_custom`, which every playable body reaches.

| Clip stem | Use | Clips | Length | `hit` event | Stock name to replace |
|---|---|---:|---:|---|---|
| `fire_rfl` | Rifle fire, one shot | 15 | 1 s | 0 s | `xbowshot` |
| `fire_rfla` | Rifle full auto, 10 rounds a second | 15 | 1 s | None | `xbowshot` |
| `fire_rflb` | Rifle three-round burst (rebuilt in 1.9.0) | 15 | 1 s | None | `xbowshot` |
| `fire_rflt` | Rifle ten-round burst, then a pause | 15 | 1 s | None | `xbowshot` |
| `ready_rfl` | Rifle stance | 15 | 1 s | None | `xbowrdy` |
| `fire_sg` | Shotgun fire, the pump pulled after the shot (refitted in 1.12.0-rc.3) | 15 | 1 s | 0 s | `xbowshot` |
| `ready_sg` | Shotgun stance | 15 | 1 s | None | `xbowrdy` |
| `fire_psg` | Remington Roomsweeper fire: a pump gun on a pistol part (new in 1.12.0-rc.3) | 15 | 1 s | 0 s | `throwr` |
| `ready_psg` | Roomsweeper stance, the left hand on the pump (new in 1.12.0-rc.3) | 15 | 1 s | None | Ready names, below |
| `fire_pst` | Pistol fire | 15 | 1 s | 0 s | `throwr` |
| `fire_pstb` | Pistol three-round burst | 15 | 1 s | None | `throwr` |
| `fire_pstt` | Pistol full auto: ten rounds, 16 a second, then a pause (new in 1.11.0) | 15 | 1 s | None | `throwr` |
| `fire_smg` | SMG fire | 15 | 1 s | None | `throwr` |
| `fire_smgs` | SMG single shot | 15 | 1 s | None | `throwr` |
| `fire_smgb` | SMG three-round burst | 15 | 1 s | None | `throwr` |
| `fire_smgt` | SMG ten-round burst, then a pause | 15 | 1 s | None | `throwr` |
| `ready_pst` | Pistol stance: `fire_pst`'s aim held still, with breathing | 15 | 1 s | None | Ready names, below |
| `ready_smg` | SMG stance: `fire_smg`'s aim held still, with breathing | 15 | 1 s | None | Ready names, below |
| `fire_dpst` | Dual pistol fire | 10 | 1 s | None | `throwr` |
| `fire_dpstb` | Dual pistol three-round bursts, right gun then left | 10 | 1 s | None | `throwr` |
| `fire_dsmg` | Dual SMG fire | 10 | 1 s | None | `throwr` |
| `reload_rfl` | Rifle reload, and shotgun until it has its own | 15 | 2 s | None | `custom16lp` |
| `reload_smg` | SMG reload | 15 | 2 s | None | `custom16lp` |
| `reload_pst` | Pistol reload | 15 | 2 s | None | `custom16lp` |
| `reload_dual` | Dual reload | 10 | 4 s | None | `custom17lp` |
| `throw_gren` | Grenade throw | 10 | 1 s | 0.5 s | `custom18lp` |

- The engine launches the shot on the stock clip's own `hit` (0.5 s in `xbowshot` and `throwr`), not on ours. In 1.5.0
  the rifle and shotgun kicks moved 0.37 s later so they land at 0.5 s; the pistol already did.
- 1.5.0 also bends the pistol support elbow down and out instead of into the chest.
- Since 1.8.0 every stance (`ready_rfl`, `ready_sg`, `ready_pst`, `ready_smg`) is its fire clip's pre-kick pose held for
  the loop, with the stock `xbowrdy` breathing on the hips, torso, neck and head and the feet pinned. No stance kicks.
  Before 1.8.0 `ready_pst` and `ready_smg` were copies of the fire clips, so a pistol or SMG stance read as firing.
- Since 1.9.0 the burst and single-shot clips (`fire_rflb`, `fire_rflt`, `fire_pstb`, `fire_smgs`, `fire_smgb`,
  `fire_smgt`, `fire_dpstb`) start and end on the stance pose, push the upper body toward the fire clip's recoil peak
  once per round with some muzzle climb, and keep the hips and feet still. Each has a round at 0.5 s for the engine's shot.

### Slot

| Race | Appearance | Male | Female | Female Large |
|---|---:|---|---|---|
| Human | 15100 | `hm` | `hf` | `hfl` |
| Dwarf | 15101 | `dm` | `df` | `dfl` |
| Elf | 15102 | `em` | `ef` | `efl` |
| Orc | 15103 | `om` | `of` | `ofl` |
| Troll | 15104 | `tm` | `tf` | `tfl` |

- Male Large uses the male clip.
- Female Large is phenotype 2. Its `l` slot exists only for the 15-clip stems. `fire_dpst`, `fire_dpstb`, `fire_dsmg`,
  `reload_dual` and `throw_gren` use the plain female slot.
- Troll bodies use Gnome part prefixes (`pmg`, `pfg`), but the slot is `t`.
- A wrong name fails silently to the stock animation, so build names in one place.

```
string ClipSlot(object oActor, string sStem)
{
    int nType = GetAppearanceType(oActor);
    string sRace = "h";
    if (nType == 15101) sRace = "d";
    if (nType == 15102) sRace = "e";
    if (nType == 15103) sRace = "o";
    if (nType == 15104) sRace = "t";
    int bFemale = GetGender(oActor) == GENDER_FEMALE;
    string sSlot = sRace + (bFemale ? "f" : "m");
    int bShared = sStem == "fire_dpst" || sStem == "fire_dpstb" || sStem == "fire_dsmg" || sStem == "reload_dual"
               || sStem == "throw_gren";
    if (!bShared && bFemale && GetPhenoType(oActor) == 2) sSlot += "l";
    return sSlot;
}

void MapClip(object oActor, string sStock, string sStem)
{
    ReplaceObjectAnimation(oActor, sStock, sStem + "_" + ClipSlot(oActor, sStem));
}
```

## Playing them

`ReplaceObjectAnimation` works on names with no clip in the chain, and it applies to robes. No placeholder clips are needed.

- **Fire:** use native attacks. Map the stock name from the table, then `ActionAttack`.
- **Rifle and shotgun stance:** map `xbowrdy` to `ready_rfl` or `ready_sg`.
- **Never map `xbowr`.** Mapping it folds the right forearm over the shoulder for the whole of combat and reverses the rifle.
  The 1.5.0 `a_ba_non_combat` override already handles the out-of-combat carry, and `ReplaceObjectAnimation` on `xbowr`
  doesn't reach that overlay anyway.
- **Pistol and SMG stance:** map `ready_pst` or `ready_smg` (Roomsweeper: `ready_psg`) onto `bowrdy`, `bow`, `1hreadyr`, `1hreadyl`, `nwreadyr` and `nwreadyl`.
  Never map the `fire_*` names onto stances: the effect guns fire on those names, so the stance would flash and eject
  casings (1.5.0 changed this from 1.4.0's advice). The names and this mapping are unchanged in 1.8.0; only the clips'
  motion changed, so `FirearmClipTable` needs no edit, only the new `srn_body` pack.
  Without it, the stock ready stance hides the pistol behind the body between shots.
- **Grenade:** map `custom18lp` to `throw_gren` and play `ANIMATION_LOOPING_CUSTOM18`.

### Gun effects

Each effect gun carries its own copies of the fire clips under the same names (`fire_pst_hm` and so on), plus empty clips
for idle, walk, run, the stock ready names and every slot's `ready_*`, `reload_*` and `throw_gren` name. A gun
with no clip for the name the body plays keeps looping its last clip, effects and all. When the body plays a replaced fire clip, the gun plays its copy and sends a
`detonate` event that fires a muzzle flash (`srn_flash01..09`) and one casing (`srn_casing`).

| Gun clip | Detonates at |
|---|---|
| `fire_pst`, `fire_rfl` | 0.5 s, on the engine's shot |
| `fire_smg` | 0.1, 0.3, 0.47, 0.63, 0.8 and 0.93 s, one per kick |
| `fire_rfla` | Every 0.1 s, 10 per clip |
| `fire_rflb` | 0.42, 0.5 and 0.58 s (0.4, 0.5 and 0.6 before 1.9.0) |
| `fire_rflt` | 0.02 to 0.74 s, every 0.08 s, 10 per clip |
| `fire_pstb` | 0.44, 0.5 and 0.56 s |
| `fire_pstt` | 0.0625 to 0.625 s, every 0.0625 s, 10 per clip (`wbwsl_b_051`; since 2026-12-07 also `wbwsl_b_052`, `b_065`, `b_076`, `b_077`) |
| `fire_smgs` | 0.5 s |
| `fire_smgb` | 0.4375, 0.5 and 0.5625 s |
| `fire_smgt` | 0.0625 to 0.625 s, every 0.0625 s, 10 per clip |
| `fire_dpstb` | Right gun 0.44, 0.5 and 0.56 s; left gun 0.67, 0.73 and 0.79 s |
| `fire_dpst` | Right gun 0.5 s, left gun 0.73 s |
| `fire_dsmg` | 0.14, 0.34, 0.5, 0.68 and 0.85 s |

- **SR's SMGs on base 6** (Uzi IV, HK-227X, parts 15/15/15) play the AK-98 top part `wbwxh_t_015`, which since
  2026-12-03 carries `fire_smgs`, `fire_smgb` and `fire_smgt` with the times above (1, 3 and 10 detonates), beside its
  rifle clips (`firearm_fx_pilot.EXTRA_CLIPS`). Before that it had only the rifle clips, so SMG shots fired no flash
  or casing (EA23 sitting r1). The `b` and `m` 015 parts have no emitters and no clips. No name changed.
  `python tools/itemkit/firearm_clip_coverage.py` checks every SR firearm's mapped fire names against its parts.
- A gun built in code (`tools/itemkit/procgun.py`) brings its own effects and clips. `tools/itemkit/firearm_fx_pilot.py`
  adds them only to a gun listed in its `GUNS` and `PORTS`, both empty since 2026-12-24; its `--ship` also puts the pump
  guns' clips (`pump_clips.py`) into the body file. `refreshed_gun` brings a gun built elsewhere up to the current clip plan.
- The gun plays its copy only when the body plays exactly that name, so the effects stay off under stock clip names.
- The flash and casing emitters are credited to hairybrain (`PROVENANCE.md`).
- Seen in the client on Trolls only, from the shipped packs: casings eject from the AK and the Predator in and out of
  combat. The flash was confirmed in the pilot builds.

### Automatic fire

One native attack is one engine shot at 0.5 s. `fire_rfla` and `fire_smg` show several kicks around it,
`fire_rflb`, `fire_pstb`, `fire_smgb` and `fire_dpstb` (per gun) three, `fire_rflt`, `fire_smgt` and `fire_pstt` ten, then a
pause,
and `fire_smgs` one. How many rounds an attack spends, how damage maps to them and whether the attack rate changes
are SR_NWN's call (user, 2026-11-07). If that changes kick counts or timing, SRN_HAKS rebuilds the clips and the gun
copies together.

### Reload at any speed

```
ReplaceObjectAnimation(oActor, "custom16lp", sClip);
AssignCommand(oActor, ClearAllActions(TRUE));
AssignCommand(oActor, ActionPlayAnimation(ANIMATION_LOOPING_CUSTOM16, fSpeed, 2.0 / fSpeed));
AssignCommand(oActor, ActionAttack(oTarget));
```

- The dual reload uses `custom17lp`, `ANIMATION_LOOPING_CUSTOM17` and `4.0 / fSpeed`.
- The duration must be clip length over speed, or the clip is cut short or holds its last frame.
- Without the `ActionAttack`, the actor drops to stock idle when the clip ends.
- A reload sent during an attack waits for the attack clip, up to about 1.5 s.
- Speeds 0.25, 0.5 and 2.0 were timed at about 8.0, 3.7 and 1.1 s, on Human male with a rifle in combat.

## Sounds

Firearm reloads are silent by user decision on 2026-11-07, so don't add a reload sound.

| Resref | Intended use | Length | SHA-256 |
|---|---|---:|---|
| `fire_lt_pistol` | Light pistol shot | 0.57 s | `8475d9a03b611a756a86f06d682b02a3416b5f62fcfce672045fd1b8eeb7dc2f` |
| `fire_hvy_pistol` | Heavy pistol shot | 1.15 s | `f31a564179401b2db013851b39db424106a82e808f8912c99756fa83d1cdb647` |
| `fire_sup_pst_smg` | Suppressed pistol or SMG shot | 0.26 s | `20fae7d8f92159564ce249509d28f3557ec3ab850080b49eca21119e09722456` |
| `fire_smg` | SMG shot | 0.39 s | `0733f3b1e84b8057e101a46f07fb2afc0281f22855417d3469c86e997b3fb7a5` |
| `fire_aslt_rifle` | Assault rifle shot | 0.85 s | `a979225f38d9960f6c6cda04220639f695b9c4706d7fbd1e6b894a2b8139b44c` |
| `fire_spt_rifle` | Sport rifle shot, from the file name | 1.30 s | `6552910f3c17b253ca7c3f440e43b2a61f87821ca9bb916d959bbe73a2339a85` |
| `fire_snp_rifle` | Sniper rifle shot, from the file name | 1.83 s | `549454453ae2de0df1eaeb3fc74e1bf334fcabd7eb6b03d02121c3dc5a3360c7` |
| `fire_sup_rifle` | Suppressed rifle shot | 0.85 s | `b55d51db4adce73f40b50f1c29e7f84d84256e9ae0775fc50cd4ef4f7b0644e4` |
| `fire_shotgun` | Shotgun shot | 1.51 s | `9e3464a25450f87bb9df68955426d48325aa361664c4ae7c50732fd1dd74a922` |
| `rocket` | Rocket launcher shot | 3.63 s | `40fe512e95eb40b9650c233d241ed518a11e76e3bad529d0e7d5b8002f7e5c9b` |
| `reload_rocket` | Rocket reload, no clip exists | 1.70 s | `80218182147dcba38730a68ad71aecd528080272d3d4cf10122f7a206a2096f6` |
| `dryfire_pistol` | Empty pistol | 0.12 s | `343e14613d639ec3ba2a20218825fcfadd36051cbc5079eef126d9a5e885b84d` |
| `dryfire_rifle` | Empty rifle | 0.14 s | `c80e1ae22325a45302f107899e9feb99b23d2ee867f071745df916a636b60ed6` |
| `ric_conc-1` | Ricochet, concrete | 0.58 s | `43a8ec357f9fdc7f7d16bec3d974d421342fdb7335376a56bac80761d9f11329` |
| `ric_conc-2` | Ricochet, concrete | 0.57 s | `63b11392e7570206cf3c9baf44ce0c69bd35503b36e8b6016aef21ae6323afbe` |
| `ric_metal-1` | Ricochet, metal | 0.73 s | `e1fb440e88fac0680be54c5a8e82feaadeebbccdfaa3691f58bc454160093593` |
| `ric_metal-2` | Ricochet, metal | 0.56 s | `6f9d545ae480c2f282df1fb266f8886989892a765285fe2a6ae86ebd1f7b4b48` |

- Shot sounds belong in `ShotSound` under your projectile sound plan, not on clip events, which would double them.
- The old mod played `ric_*`, `dryfire_*` and `rocket` from `visualeffects.2da` rows (`richochette1` to `4`, `p_ammo_empty`,
  `r_ammo_empty`, `rocket_launcher`, `missile_launcher`). They can also be `ImpactSound` or `ShotSound`.
- The intended uses come from file names and those old rows. The weapon-to-sound mapping is yours.
- `fire_sup_pst_smg` is `fire_sup_pistol_smg.wav` in `SRN_CC` staging, shortened to fit the 16-character resref limit.
- None of these has been heard in the client.

### Burst sounds

Added 2026-12-01 by `tools/itemkit/burst_sounds.py`, which builds them from the single shots above. Each is the
single shot repeated at the round times of its burst clip, so rounds line up with the clip's kicks and muzzle flashes
when the sound starts with the first round. Each round after the first gets a small pitch and level change. Same
format as the singles: 22,050 Hz, 8-bit, mono. `python tools/itemkit/burst_sounds.py --check` confirms the shipped
files match a rebuild.

Rebuilt 2026-12-03 (EA23 sitting r1: rounds ran together and a burst sounded like one long shot). The single shots
stay near full scale for about 200 ms, so cutting each round only as the next fired left no dip. Now every round but
the last keeps 12 ms at full level (through the shot's own peak for the suppressed shots, about 27 ms), fades over
the next part of its slot and is silent for the last 35% of the burst's closest spacing (60 ms apart: 12 ms held,
27 ms fade, 21 ms silent). The last round keeps its full echo. Names, round
times, lengths and format are unchanged. `python tools/itemkit/burst_sounds.py --envelope` checks that each file has
one onset per round (4 ms RMS, onsets at half the peak, at least 30 ms apart, up to 30 ms or the round's hold after the last round) with a
dip of at least 40% below the neighbouring rounds' peaks; every file dips to silence. How they sound in the client is
still a person's call.

| Resref | Single shot | Clip | Rounds | Length |
|---|---|---|---|---:|
| `fire_ar_b3` | `fire_aslt_rifle` | `fire_rflb` | 3, 80 ms apart | 1.03 s |
| `fire_ar_b10` | `fire_aslt_rifle` | `fire_rflt` | 10, 80 ms apart | 1.54 s |
| `fire_supr_b3` | `fire_sup_rifle` | `fire_rflb` | 3, 80 ms apart | 1.00 s |
| `fire_supr_b10` | `fire_sup_rifle` | `fire_rflt` | 10, 80 ms apart | 1.58 s |
| `fire_ltp_b3` | `fire_lt_pistol` | `fire_pstb` | 3, 60 ms apart | 0.68 s |
| `fire_hvp_b3` | `fire_hvy_pistol` | `fire_pstb` | 3, 60 ms apart | 1.26 s |
| `fire_supp_b3` | `fire_sup_pst_smg` | `fire_pstb` | 3, 60 ms apart | 0.38 s |
| `fire_hvp_b10` | `fire_hvy_pistol` | `fire_pstt` | 10, 62.5 ms apart (added 2026-12-04) | 1.74 s |
| `fire_ltp_d3` | `fire_lt_pistol` | `fire_dpstb` | 3 right, then 3 left 230 ms after the first | 0.93 s |
| `fire_hvp_d3` | `fire_hvy_pistol` | `fire_dpstb` | 3 right, then 3 left | 1.51 s |
| `fire_supp_d3` | `fire_sup_pst_smg` | `fire_dpstb` | 3 right, then 3 left | 0.61 s |
| `fire_smg_b3` | `fire_smg` | `fire_smgb` | 3, 62.5 ms apart | 0.51 s |
| `fire_smg_b10` | `fire_smg` | `fire_smgt` | 10, 62.5 ms apart | 0.96 s |
| `fire_sups_b3` | `fire_sup_pst_smg` | `fire_smgb` | 3, 62.5 ms apart | 0.39 s |
| `fire_sups_b10` | `fire_sup_pst_smg` | `fire_smgt` | 10, 62.5 ms apart | 0.82 s |

- The SMG single shot (`fire_smgs`) uses the existing `fire_smg` sound.
- The first round starts the file. In the clips it fires before the native shot at 0.5 s: at 0.42 s (`fire_rflb`),
  0.02 s (`fire_rflt`), 0.44 s (`fire_pstb`, `fire_dpstb`), 0.4375 s (`fire_smgb`) and 0.0625 s (`fire_smgt`, `fire_pstt`). A
  sound started at the native shot, as `ShotSound` is, lags the flashes by that difference; for the 10-round bursts
  that is about half a second. How to start the sound in time is SR_NWN's call.
- None of these has been heard in the client.

### No projectile models

Guns show their own muzzle flash, casing and sound, so no bullet or bolt model should fly from them. Point `Model`
at `srn_noprj` on every `ammunitiontypes.2da` row a firearm can fire. Today that is row 1 (`bolt`) and row 2
(`bullet`), any burst-sound rows you add, and the elemental bolt and bullet rows (7, 8, 13, 14, 19, 20, 25, 26, 31,
32) if a gun's ammunition can carry elemental damage. Those rows have glowing models of their own (`WAmBo_fx*`,
`WAmBu_fx*`). Leave the arrow, dart, shuriken and throwing-axe rows alone. `srn_noprj` is a model with a single dummy
node and nothing drawn, so the engine has a valid model to load, which a blank `****` might not give it.

Client check (2026-12-01, firearm pilot module, `output/firearm-noprj-check`): with a test override setting rows 1
and 2 to `srn_noprj`, a Troll female Large actor fired the AK-98 at the target repeatedly, with the shots landing (two
bolts spent and damage logged), and no projectile showed. The user watched it live. The same actor then fired the Colt
L36 (row 2, `bullet`) with the camera behind her, the shots landing and damage logged, and the user again saw no
projectile. The SMGs fire the same bullet row; no SMG was fired on camera.

### Crossbow sound mute

Do for the crossbow what D442's `sr_firearm_ovr` did for the sling: mute the base item's swing sound in
`weaponsounds.2da`, and move the crossbow's fire sound into the bolt's `ShotSound` in `ammunitiontypes.2da` (user
request 2026-11-07). Rifles and shotguns are heavy-crossbow class (base item 6), firing bolts (ammunition family 2).

| Table | Row | Column | Stock | Override |
|---|---|---|---|---|
| `weaponsounds.2da` | 15 `Crossbow_Low` (heavy crossbow's `WeaponMatType`) | `Miss0` | `cb_sh_xbowlow1` | `****` |
| `weaponsounds.2da` | 15 | `Miss1` | `cb_sh_xbowlow2` | `****` |
| `ammunitiontypes.2da` | 1 `bolt` | `ShotSound` | `****` | `cb_sh_xbowlow1` |

- **Light crossbow:** base item 7 uses row 9 `Crossbow` (`cb_sh_xbow1`, `cb_sh_xbow2`). Mute it too only if a firearm
  will ever sit on base item 7. The bolt's single `ShotSound` would then serve both, and light crossbows would take the
  heavy sound.
- **Users** (SRN_HAKS `srn_2da`, 2026-11-07): `WeaponMatType` 15 is base item 6 only, and ammunition family 2 is base
  items 6 and 7. The shipped Heavy Crossbow (`sr6abe18c_6`) and the AK-98 (`sra84e4660_5`, `sra84e4660gl`) are both base
  item 6. The real crossbow keeps its sound through the bolt, and the rifle sounds like a crossbow until a firearm
  profile gives it `fire_aslt_rifle`. Re-run `premises.py`'s user scan on the merged tables before relying on this.
- **One sound:** `ShotSound` names one resref, so the two-sample random variation becomes one sample.
- **Elemental bolts** (rows 7, 13, 19, 25, 31) keep their own `ShotSound`, as the elemental bullets do under D442.
- **Same pack:** these cells belong in `sr_firearm_ovr` beside D442's, with `closure-table.json`, `rollback.json`,
  `firearm-profiles.json` (`secondCarrier` already names base item 6 and family 2) and `SlingPresentationPackTests`
  updated. It needs its own ruling and package entry under SR_NWN's manifest rules.
- **Nothing proves it plays.** As with the sling, check in the client that the miss sound is gone and the bolt's
  `ShotSound` plays once per shot.

## Open items

- **Crossbow class chosen for rifles (user, 2026-11-07).** The crossbow mute is SR_NWN work item 1. Pistol and SMG stay on
  the sling.
- **SMG on `throwr`:** unconfirmed. `fire_smg` also ran on `xbowshot` in testing.
- **Native dual fire is untested.** Ranged weapons refuse any left-hand item, and `0B2B-02-firearms.md` rejects dual firearms so
  far. Dual poses were only seen on short sword stand-ins.
- **Upright rifle out of combat:** fixed in contract 1.5.0. `srn_body/a_ba_non_combat.mdl` keeps stock `xbowr`'s
  nodes but drops its keys, so crossbow-class rifles stay aimed outside combat. Stock crossbows lose their shoulder carry
  too. See `docs/items/firearm-fx-pilot.md`.
- **Shotgun:** the Defiance T-250 shotgun (`srn_weapon/wbwxh_t_018.mdl`) and the Remington 990 have clips of their own since 1.12.0-rc.3 (`fire_sg`, `ready_sg`), viewed on Human bodies only.
- **Robes:** refit is deferred, and Trolls in robes break.
- **Close-up review** covers Human male only. Other races were checked in group shots.
- **The 1.5.0 client check** covers Trolls only, which the user accepted on 2026-11-07. Default camera and frame rate
  weren't measured.
- **Origin:** the nine `fire_*` WAVs have no recorded source in `PROVENANCE.md`.

## References

- Clip record and test results: [animation-chain-probe.md](animation-chain-probe.md)
- Release notes and rollback: [Release 1.5.0](README.md#release-150-firearm-effects-and-crossbow-carry) and
  [Release 1.4.0](README.md#release-140-firearm-clips)
- Gun effects, crossbow carry root cause and evidence: [firearm-fx-pilot.md](../items/firearm-fx-pilot.md)
- Clip builder and test module: `tools/itemkit/combat_clip_pilot.py`
- Effects builder and `--ship`: `tools/itemkit/firearm_fx_pilot.py`
