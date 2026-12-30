# PhenoMorpher game-ready bodies

Version 1.0 published twenty reviewed bodies: Human, Dwarf, Elf, Orc and Troll,
female and male, Fit and Large. Version 1.1.0 keeps those shapes, UVs and rigs and
optimizes their runtime resources (see [Runtime optimization](#runtime-optimization-110)).
Version 1.2.0 rebases offset model roots onto the origin (see [root-rebase/client.md](root-rebase/client.md)).
Version 1.3.0 reshapes the race bodies to canon lore and publishes the c7 Human lock
(see [Release 1.3.0](#release-130-race-lore-sizing-and-the-c7-human-lock)).
Version 1.4.0 adds firearm animation clips in `srn_body/a_ba_custom.mdl` (see [Release 1.4.0](#release-140-firearm-clips)).
Version 1.5.0 adds firearm effects and fixes the crossbow carry (see [Release 1.5.0](#release-150-firearm-effects-and-crossbow-carry)).
Version 1.6.0 publishes the c8 Human lock: new necks and a shorter female neck (see [Release 1.6.0](#release-160-the-c8-human-necks)).
Version 1.7.0 puts the c8 neck on the other races and resizes 56 race library heads (see [Release 1.7.0](#release-170-the-c8-neck-on-every-race)).
Version 1.8.0 rebuilds the pistol and SMG stance clips so they hold the aim instead of firing (see [Release 1.8.0](#release-180-pistol-and-smg-stances-hold-the-aim)).
Version 1.9.0 adds burst and single-shot fire clips for the rifle, pistol, SMG and dual pistols (see [Release 1.9.0](#release-190-burst-and-single-shot-fire)).
Version 1.10.0 takes in the coat overlays robes play their clips from (see [Release 1.10.0](#release-1100-the-robe-coat-overlays)).
Version 1.11.0 adds pistol full-auto clips (`fire_pstt`) to `srn_body/a_ba_custom.mdl` (see [Release 1.11.0](#release-1110-pistol-full-auto)).
The [R23 Large body candidate](large-bodies-r23.md) updates the ten Large bodies for review as 1.12.0-rc.1. Production approval is pending.
Candidate 1.12.0-rc.2 brings the neck skin to the chest's shade on all twenty bodies (see [neck-tone.md](neck-tone.md)).
Candidate 1.12.0-rc.3 puts the left hand on the pump guns' fore-ends (see [Candidate 1.12.0-rc.3](#candidate-1120-rc3-pump-guns)).
Candidate 1.12.0-rc.4 smooths the Large bodies' joint ends and rests the women's hands on their thighs in `sit` (see [the motion audit](large-bodies-motion-audit.md#what-was-changed)).
Candidate 1.12.0-rc.5 adds the twenty seated overlays (`tk_lap1_<body>.mdl`) the detailed TailorKit coats sit with (see [the coats' publication](../tailorkit/coat-production.md#published)). No body model, texture or 2DA changes.
Use [game-ready-assets.json](game-ready-assets.json) as the current resource and
target contract. Previous Human delivery manifests remain historical records.

The user approved these shapes and requested publication on 2026-10-13 after
the final client and clothing checks. That release changed resource routing and
skin/material defaults; it did not reshape any approved body or change its rig.
The selected female posture is **hips level + original upper lean/breathing**.

## Candidate 1.12.0-rc.3: pump guns

User, 2026-12-24, on two sets of clips for the pump guns: "both"; on their film: "Approve both"; on putting them in
`srn_body`: "Yes to all but i think the roomsweeper needs to be scaled up slightly in size". The Roomsweeper was then made a
tenth larger and its clips solved again on it.

* **`srn_body/a_ba_custom.mdl`** (`tools/itemkit/pump_clips.py`): `fire_sg` and `ready_sg` of all 15 slots are refitted. They
  were solved on the AK-98 before there was a shotgun: the left hand stood 4.5 cm behind the middle of the fore-ends and
  pulled 12 cm. It now holds the fore-end of the Remington 990 and the Defiance T-250 and pulls it 4.8 cm after the shot.
  The names are the same. `fire_psg` and `ready_psg` are new, 15 of each: the same shot with a pump gun of the pistol class,
  the Remington Roomsweeper, pulled 3.6 cm. Every other clip is byte-identical to 1.11.0: 338 -> 368 clips, 5,392,155 -> 6,047,808 bytes.
* **Desk check** (`test_pump_clips.py`): on all 15 bodies the palm stays within 12 mm of the pump through the whole clip.
  Seen in the client on Human male and female only.
* **Coat overlays** `srn_ba_coat.mdl` and `srn_fa_coat.mdl` rewritten (2026-12-25, code review), so that a long coat's shoulders and
  flaps follow the arms. They were last written before 1.8.0's stances and lacked the burst and full-auto clips too: 130 clips
  added and 75 changed in each. The other nine overlays came out byte for byte as they were. Not seen in the client yet.
  `test_pump_clips.CoatOverlays` compares them with `a_ba_custom.mdl` from now on.
* **Armorkit seam contract** re-measured on these clips (version 11, [seam contract](../armorkit/seam-contract.md)).
* **SR_NWN:** the shotguns need no change. For the Roomsweeper (`wbwsl_b_033`) map `throwr` to `fire_psg` and the stance names
  to `ready_psg`; under `fire_pst` its pump stays shut ([handoff](firearm-clips-handoff.md)).

## Release 1.11.0: pistol full auto

SR_NWN's EA23 sitting r2 (2026-12-04) found the Steyr TMP (pistol class, base 61, part `wbwsl_b_051`) playing the
single-shot clip and the 3-round sound on full auto, because no pistol full-auto assets existed. SR_NWN asked for them.

* **`srn_body/a_ba_custom.mdl`** adds 15 `fire_pstt` clips, one per slot and Female Large, each placed right after
  that slot's `fire_pstb`. Ten rounds at 0.0625 to 0.625 s (16 a second, as `fire_smgt`), then a hold until the next
  attack; one round is at 0.5 s for the engine's shot. Built like `fire_pstb` (`combat_clip_pilot.BURSTS`, scale 0.4,
  climb 0.06, cap 0.35, settle 0.2), but spliced into the shipped file from each slot's shipped `fire_pst`
  (`spliced_burst`) instead of a full pilot build. The same splice rebuilds the shipped `fire_pstb` to within 1e-5 on
  every key. Every other clip is byte-identical to 1.10.0 (and 1.9.0): 323 -> 338 clips, 5,071,558 -> 5,392,155 bytes. No events,
  as for every body burst clip; the gun copy carries the `detonate`s.
* **Desk check** (Human male, Human female Fit and Large, Dwarf male, Troll male): every clip ends on its first pose
  (0.00 cm in the torso frame) with no foot travel and no events. Right-hand recoil per round climbs to the
  `fire_pstb` peak and holds there: Human male 4.7 to 8.3 cm (`fire_pstb` 5.8, 7.0, 8.3), Human female 4.0 to 7.2,
  Dwarf male 2.4 to 4.4, Troll male 6.2 to 11.2. How it reads in the client is a person's call.
* **Effect gun (`srn_weapon`):** only the Colt L36 part `wbwsl_b_051`, which SR's pistols use, gets the 15 matching
  `fire_pstt` clips with 10 `detonate`s each (`refreshed_gun`, compiled with `nwnmdlcomp`; the old binary round-trips
  to identical text). The other pistol effect guns (`wbwsl_b_052`, `b_065`, `b_076`, `b_077`) were left unchanged in 1.11.0
  and got `fire_pstt` on 2026-12-07 with `refreshed_gun(text, 'fire_pst')`
  (weapon parts only, no body or contract change; see
  [firearm-fx-pilot.md](../items/firearm-fx-pilot.md#pistol-full-auto-contract-1110-2026-12-04)).
* **Sound (`srn_sound`):** `fire_hvp_b10`, the heavy-pistol shot at `fire_pstt`'s ten round times, built by
  `burst_sounds.py` like the other bursts (1.74 s, 22,050 Hz, 8-bit, mono). Every other WAV is unchanged.
* **Armorkit seam contract** re-measured on 1.11.0 (version 9), at the user's request
  ([seam contract](../armorkit/seam-contract.md)).
* **SR_NWN:** map pistol full auto `throwr` to `fire_pstt` (in place of `fire_pst`), and its shot sound to
  `fire_hvp_b10` ([handoff](firearm-clips-handoff.md)).

## Release 1.10.0: the robe coat overlays

The built `srn_parts.hak` reached 1.47 GB with the Street Casual jacket (robe 3010). The user split robes into a pack of
their own, `srn_robe`, and asked that the coat overlays go into `srn_body` (2026-12-04): they are copies of the body
animation models in this pack with the base game's coat flaps keyed, and go stale whenever those animations change.

* **11 resources added, byte for byte from `srn_parts`** (PR 230), role `coat-overlay`: `srn_an_df_coat` to
  `srn_an_om_coat` (one per race animation library, parented on `srn_fa_coat` or `srn_ba_coat`), `srn_fa_h0_coat`
  (the Human female posture layer), and `srn_ba_coat` and `srn_fa_coat` (every stock clip the base game's `a_ba_coat`
  and `a_fa_coat` play, with the body's keys, parented on those). A robe names its body's overlay as its supermodel and
  carries no clips. 31 MB in all.
* **When the body animations change** (a new clip in `srn_an_*`, `srn_fa_h0` or the stock chain's overrides), rewrite
  the overlays in the same release: `python -m tools.armorkit coat-overlays <folder> --body-pack srn_body --animations
  <stock folder with the base game's *_coat.mdl>`, and record their new hashes here. The clips of `a_ba_custom` are in
  the two stock overlays as well, so a change to it needs them rewritten too (corrected 2026-12-25).
* No body, rig, head, texture or clip changes. The runtime rules pass (structural): the overlays are no rig role and
  shadow no stock model. `tools/armorkit/publish.py` now finds a robe's overlays in `srn_body` (gate `overlays`) and
  publishes none.

Rollback is contract 1.9.0: revert PR 231 as a whole, which puts the 11 overlays back in `srn_parts` together with the
parts handoff's `overlayFiles`, `srn_robe`'s files and the `--overlays` option of `publish`; moving the overlays alone
fails `tools/Test-Repository.ps1`.

## Release 1.9.0: burst and single-shot fire

The user asked for better or new clips for SMG single shot, SMG 3- and 10-round bursts, rifle 3- and 10-round bursts,
pistol 3-round burst and dual pistol 3-round burst (2026-12-01). They chose a fast burst followed by a pause for the
10-round clips (not the looping `fire_rfla`), the right gun's burst then the left's for dual pistols, and a rebuild of
the existing rifle 3-round `fire_rflb`.

* **`srn_body/a_ba_custom.mdl`** adds 85 clips and rebuilds the 15 `fire_rflb` clips (`combat_clip_pilot.BURSTS`):

  | Clip | Rounds | Rounds at (s) | Slots |
  |---|---|---|---|
  | `fire_rflb` | Rifle 3-round burst (rebuilt) | 0.42, 0.5, 0.58 | 15 |
  | `fire_rflt` | Rifle 10-round burst, 12.5 a second | 0.02 to 0.74, every 0.08 | 15 |
  | `fire_pstb` | Pistol 3-round burst | 0.44, 0.5, 0.56 | 15 |
  | `fire_smgs` | SMG single shot | 0.5 | 15 |
  | `fire_smgb` | SMG 3-round burst | 0.4375, 0.5, 0.5625 | 15 |
  | `fire_smgt` | SMG 10-round burst, 16 a second | 0.0625 to 0.625, every 0.0625 | 15 |
  | `fire_dpstb` | Dual pistol 3-round bursts: right gun, then left | Right 0.44, 0.5, 0.56; left 0.67, 0.73, 0.79 | 10 (shared) |

* **How they're built:** each clip holds the fire clip's first pose (the stance pose) and pushes the upper body toward
  that clip's own recoil peak once per round: back in 0.025 s, home over 0.12 s. Each round also leaves part of the
  kick behind (muzzle climb), which settles home over the last 0.17 to 0.3 s. The hips and legs hold the first pose, so
  the feet never move. No events; every clip is 1 s long and starts and ends on the stance pose. Each has a round at
  0.5 s, where the engine fires the native shot. In the dual clip each arm follows its own gun's rounds.
* **Desk check** (Human male, Human female Fit and Large, Dwarf male, Troll male): every clip returns to the first pose
  (0.00 cm in the torso frame) with no foot travel and no events. Right-hand recoil per round, Human male: rifle 3-round
  5.6, 6.7, 7.5 cm (the single `fire_rfl` kick is 7.5); rifle 10-round climbs from 4.1 to 6.3; pistol 3-round 8.6,
  10.2, 11.9 (the single kick is 16); SMG single shot 3.9 (as one `fire_smg` kick); SMG 3-round up to 6.1; SMG 10-round
  up to 5.8; dual pistols 8.1 to 11.3 right and 7.9 to 10.8 left. How they read in the client is a person's call.
* Every other clip, including `fire_rfla`, `fire_smg` and the stances, is byte-identical to 1.8.0. Sizes: 4,240,516 ->
  5,071,558 bytes, 238 -> 323 clips.
* **Effect guns (`srn_weapon`):** the nine effect guns get one `detonate` per round on each new clip they can play
  (`firearm_fx_pilot.effect_clips`, `refreshed_gun`): Colt L36 (both colours), Predator, Fichetti and Pulsar take
  `fire_pstb` and `fire_dpstb`; Ingram and MP-5 TX take `fire_smgs`, `fire_smgb` and `fire_smgt`; AK-98 and AK-97
  take `fire_rflt` and the new `fire_rflb` times. The Defiance (shotgun) is unchanged. The wave-1 guns were rebuilt
  from their archived compile inputs and compiled with the client's `compilemodel`, as they were published.
  Hashes are in `docs/items/approved-weapons-v1.json` and the combat release manifest.
* **SR_NWN:** map the new names like the clips they come from (`xbowshot` for rifle clips, `throwr` for pistol and
  SMG clips). `fire_dpstb` is shared by Fit and Large, so `ClipSlot` must treat it like `fire_dpst`
  ([handoff](firearm-clips-handoff.md)).
* `tools/armorkit/seam-contract.json` is re-measured on 1.9.0 as version 8, adopted as measured (user 2026-12-01).
  The new clips add no larger bend, but they spend most of their frames near the stance pose, so the percentiles fall:
  knee p95 -4.0 to -6.1 degrees, waist p95 -2.0 to -2.5, other p95 and p99 within -3.4 and +2.8; the waist minimum
  overlap falls by 5.7 to 21.5 mm and the neck's by 1.2 to 3.3 mm (smallest overlap 18.3 mm). See
  [seam-contract version 8](../armorkit/seam-contract.md).

Rollback is contract 1.8.0: restore `srn_body/a_ba_custom.mdl` (`df485cc8…`, 4,240,516 bytes), this contract, the pin
in `runtime_rules.py`, the nine effect guns and their rows in `docs/items/approved-weapons-v1.json` and the release
manifest, `tools/armorkit/seam-contract.json` and the seam contract version (7) in `tools/armorkit/measure.py` and
`test_seams.py`.

## Release 1.8.0: pistol and SMG stances hold the aim

A live SR_NWN session (2026-11-30) showed a pistol idle that read as the pistol firing. Since 1.5.0, `ready_pst` and
`ready_smg` were copies of `fire_pst` and `fire_smg` under their own names, so the looping stance replayed the recoil
kick every second. The user asked for stances that read as a held aim.

* **`srn_body/a_ba_custom.mdl`** rebuilds the 30 `ready_pst` and `ready_smg` clips the way `ready_rfl` and `ready_sg`
  are built (`combat_clip_pilot.READY`): the fire clip's first, pre-kick pose held for the 1 s loop, the stock
  `xbowrdy` breathing laid over the pelvis, torso, neck and head, and the feet pinned. No `hit` or other event.
  The arms ride the torso, so the gun stays forward where the fire clip aims it.
* Clip names, the 15 slots per stem, lengths and the mapping SR_NWN uses are unchanged. Every other clip in the file
  is byte-identical to 1.7.0, and so is every other resource. The gun parts' empty stance clips are untouched.
* Desk check (Human male, Human female Fit and Large, Troll male): across the loop the right hand stays at the fire
  clip's rest pose in the torso frame (0.0 cm, 0.0 degrees), where `fire_pst` moves it 13 to 21 cm and `fire_smg` 4 to
  6.5 cm. The breathing moves the hand 6.3 cm (pistol, Human) and 3.1 cm (SMG) in the world, against 4.5 cm for the
  rifle stance. Foot drift is 0. How the stance reads in the client is still a person's call.
* `tools/armorkit/seam-contract.json` is re-measured on 1.8.0 as version 7 (user approval 2026-12-01). No body
  model changes; the bend statistics move because the stances now hold the aim: knee p95 up to +1.7 degrees, waist
  p95 +0.1 to +0.4, other p95 and p99 under 1 degree, shoulder median about -3; the waist minimum overlap rises up to
  4 mm and the neck's under 1 mm. See [seam-contract version 7](../armorkit/seam-contract.md).

Rollback is contract 1.7.0: restore `srn_body/a_ba_custom.mdl` (`71e091a8…`, 4,541,847 bytes), this contract, the
pin in `runtime_rules.py`, `tools/armorkit/seam-contract.json` and the seam contract version (6) in
`tools/armorkit/measure.py` and `test_seams.py`.

## Release 1.7.0: the c8 neck on every race

The user asked for the c8 neck on the other races and a careful review of the race heads' size and position, and
approved the proposal on 2026-11-27 ("Approve, elf drop 2 cm"). Record, gates and evidence:
[race-necks-c8.md](race-necks-c8.md). Every changed resource and its 1.6.0 hash, the build numbers and the head
scales: [race-necks/release-1.7.0.json](race-necks/release-1.7.0.json).

* **Necks.** `neck001` of every Dwarf, Elf, Orc and Troll body is the c8 anatomical neck, built in a frame normalised
  to the body's old neck. The Troll necks are fitted inside the four Troll heads that carry their own short neck.
* **Head drops.** Elf female rigs lower `head_g` 2 cm and Orc female rigs 3.3 cm (rest stature lower by the same);
  every other race rig is unchanged.
* **Female collars.** The Dwarf, Elf, Orc and Troll female chests rise into the c8 trapezius slope.
* **Heads.** 56 race library heads in `srn_head` are rescaled: Elf x1.15, the small Orc batch up, the large Dwarf
  heads down, Troll male x1.12 with the chin kept at its height. The receipt lists each head.
* `neck_g`, every other part, the Human bodies, textures and animation libraries are unchanged. Outfits and armour are
  not refitted (armorkit owns them). `tools/armorkit/seam-contract.json` (version 6) and `head-envelopes.json` are
  re-measured.

Rollback is contract 1.6.0: restore the 28 body files and 56 head models from 1.6.0 (hashes in the receipt), this
contract, the two armorkit measurement files and the seam contract version (5) in `tools/armorkit/measure.py` and
`test_seams.py`. Verify the rolled-back `srn_head.hak` without the 1.7.0 receipt (`publish_library.py verify` requires the
latest bytes of every `--revision` it is given). `docs/heads/race-head-standard-v1.json` was measured on the 1.7.0
library: retire it (or remove `raceSizing` from new manifests) with the rollback, or new heads are sized to heads no
longer published.

## Release 1.6.0: the c8 Human necks

The user asked for a more realistic female neck and fixes to the male neck, and approved the c8 candidate on
2026-11-26. Record, gates and evidence: [human-bodies-lock-c8.md](human-bodies-lock-c8.md). Every changed resource and
its 1.5.0 hash: [neck-c8/release-1.6.0.json](neck-c8/release-1.6.0.json).

* **Necks.** `neck001` of `pfh0`, `pfh2`, `pmh0` and `pmh2` is a new 24-sided anatomical neck: rounder, with the
  sternocleidomastoid ridges, a throat hollow and a nape groove; the male neck has a slight Adam's apple. It
  replaces the stock 16-face diamond, whose male version stuck out as side points in several clips.
* **Female height of neck.** The female rigs (`pfh0.mdl`, `pfh2.mdl`) lower `head_g` by 3.5 cm, so the neck runs
  7.6 cm joint to joint instead of 11.1 cm. The rest stature drops by the same 3.5 cm (`statureMeters`). A first
  candidate at 2 cm still looked long to the user in game (2026-11-26).
* **Female collar.** `pfh0_chest001` and `pfh2_chest001` rise into a trapezius slope from the collarbones to the back of
  the neck (`pfh2` already had one and rises up to 1.2 cm).
* `neck_g`, every other part, the male rigs and chests, the textures and the animation libraries are unchanged.
* **Heads.** The Human male library heads `pmh0_head086` to `092` in `srn_head` are scaled by 1.06 about `head_g`. They
  were 8.4 heads to the body with faces the size of the female heads. No head was moved.
* Outfits and armour are not refitted here (armorkit owns them). `tools/armorkit/seam-contract.json` and
  `head-envelopes.json` are re-measured on the new packs (seam contract version 5).

Rollback is contract 1.5.0: restore the eight body files and seven head models from 1.5.0 (hashes in the receipt), this
contract, the two armorkit measurement files, and the seam contract version (4) in `tools/armorkit/measure.py` and
`test_seams.py`. Verify the rolled-back `srn_head.hak` without the 1.6.0 receipt: `publish_library.py verify` requires the latest bytes of every `--revision` it is given.

## Release 1.5.0: firearm effects and crossbow carry

The user asked to ship these on 2026-11-07. Pilot, gates and evidence: [firearm-fx-pilot.md](../items/firearm-fx-pilot.md).

* **`srn_body/a_ba_custom.mdl`** adds 30 automatic rifle clips (`fire_rfla` full auto, `fire_rflb` three-round burst)
  and changes 45: the rifle and shotgun fire clips kick 0.37 s later, on the engine's 0.5 s shot, and the pistol
  support elbow bends down and out. `ready_pst` and `ready_smg` (30 clips) carry the pistol and SMG fire motion
  for their stances, so a stance never fires gun effects. 235 firearm clips in all.
* **`srn_body/a_ba_non_combat.mdl`** overrides the installed model. Its `xbowr` clip, which the client lays over a
  crossbow holder's arm whenever it's out of combat, keeps its nodes but has no keys. Rifles stay crossbow-class and
  aim forward outside combat; they hang muzzle-down at idle. Stock crossbows lose their shoulder carry too. Every
  other clip is the stock one, decompiled to ASCII.
* **Gun effects (`srn_weapon`)**: the Colt L36 (both colours), Ares Predator IV, Ingram Smartgun X and AK-98 barrel
  parts carry a muzzle flash and a tumbling casing (`srnfx_casing.tga`) that fire on a `detonate` event at the shot,
  in the gun's copy of each fire clip. SMG and automatic rifle clips fire one per kick. Each gun also has empty
  clips for every stance, reload and grenade name, so its effects stop between shots.
* Burst and full-auto mapping to native attacks belongs to SR_NWN, so those clips may change later.
* Firing sounds stay with SR_NWN's D377 plan; rifles on the crossbow row still need their own mute there.

Rollback is contract 1.4.0: restore `a_ba_custom.mdl` and the five gun parts from 1.4.0, remove `a_ba_non_combat.mdl`
and `srnfx_casing.tga`, and restore this contract, `ASSETS.md` and the pins in `runtime_rules.py`.

## Release 1.4.0: firearm clips

The user asked to ship these on 2026-11-07. `srn_body/a_ba_custom.mdl` overrides the installed `a_ba_custom` with its stock clips
unchanged and 175 added firearm clips: fire, ready, reload and grenade throw for all five races, both genders, Fit and Large.
Clip names are `<action>_<weapon>_<slot>`, listed in [Clip names](animation-chain-probe.md#clip-names).

* Nothing plays these clips until a script maps them with `ReplaceObjectAnimation`. SR_NWN builds that framework.
* Bodies, rigs, the `srn_an_*` libraries and the 2DA tables are unchanged.
* `srn-armor-assets.json` still names contract 1.3.0, which is the body build its armour was fitted to.
* A game patch to `a_ba_custom` would be shadowed by this file.
* Open items are in [Client results](animation-chain-probe.md#client-results): native dual fire, the upright rifle during a
  reload out of combat, and the robe refit.

Rollback is contract 1.3.0: remove `srn_body/a_ba_custom.mdl` and restore this contract and `ASSETS.md`.

## Release 1.3.0: race lore sizing and the c7 Human lock

The user reviewed every race in game and approved publication on 2026-10-27. Plan,
evidence and gates: [race-sizing/plan.md](race-sizing/plan.md). Every changed
resource and its 1.2.0 hash: [race-sizing/release-1.3.0.json](race-sizing/release-1.3.0.json).

* **Race bodies.**
  * Each body's rest pose is at its lore height (target = reference × 1.1051), with
    Fit and Large equal.
  * Large-male joint heights match Fit.
  * Build matches lore relative to Human: Elf 0.80, Dwarf 2.15, Ork 1.28, Troll 1.32.
  * The female hip, knee and torso joins are ported from the Human c6 lock.
  * Idle soles rest on the floor.
* **Humans (c7 lock).** These are the c6 female joins, torso polish and rebuilt skin, and
  `pmh2` with its joint heights at Fit. See [human-bodies-lock-c7.md](human-bodies-lock-c7.md).
* **Troll heads (`srn_head`).** All 34 published Troll heads are rescaled by the Troll
  stature factor so they keep fitting the shorter Troll necks.
* **Stock armour (`srn_armor`).** It is re-fitted to the new race bodies, user-approved in
  game. Its manifest is [clothing/srn-armor-assets.json](clothing/srn-armor-assets.json).
* **Height in game.** The client shows the idle stance, which is 0.8–2.6% shorter than
  the rest-pose heights in the contract (calibrated in the plan, item 5).

Rigs, the eight `srn_an_*` libraries and `pmh2` are compiled with Blender 5.2.1 and
Neverblender 4.5.1 against the stock `a_ba`/`a_fa`. The 2DA tables are unchanged.
Rollback is contract 1.2.0 and its resources at commit `d5f3645d`.

## Build and consume

Native models, PLTs, the eight shared animation libraries, `srn_fa_h0`, the two
declared stock animation overrides (`a_ba_custom.mdl`, `a_ba_non_combat.mdl`), and the
eleven robe coat overlays (`*_coat.mdl`) land in the flat `srn_body` pack. Required material descriptors and new skin maps land in `srn_body_tex`, keeping the body pack below the bundler's 2 GB limit. Appearance, race and phenotype tables land in `srn_2da`.

```powershell
./tools/Build-Haks.ps1 -Pack srn_body,srn_body_tex,srn_2da
```

Attach all three built HAKs to your module and set its custom TLK to `srn`. Place `srn_2da` above another appearance
table provider and use the target contract rather than the old diagnostic HAKs.
The published appearance rows are 15100 Human, 15101 Dwarf, 15102 Elf,
15103 Orc and 15104 Troll. Gender is 0 male / 1 female. Phenotype is **0 Fit /
2 Large**, and all fifteen body/neck part numbers default to **1**. No tone237
button or test script is needed. Do not substitute stock phenotype 1 for Large.

Trolls intentionally occupy the project's **Gnome body slot G**, as established
by the derived target policy. Dwarf D, Elf E, Human H and Half-Orc O bodies also
replace the corresponding slot's part001 resources. This is a project body
replacement pack; it does not preserve stock bodies in those slots. Half-Elves
share Human resources, and Halflings are outside the release.

The selected Fit model237 and its palette are promoted to part001. Only fixed
model/node name fields change in those model binaries; raw geometry, UVs,
lighting attributes, transforms and animation data remain exact. Large native
models and fitted rigs are copied byte-for-byte apart from the 1.1.0 supermodel
field; texture payloads above 1024 px are 1.1.0 reductions of the selected ones.
The dependency inventory records original archive and payload hashes. No diagnostic garments, alternate skin comparisons, test areas, or undeclared stock
animation overrides are published (only the two pinned overrides `a_ba_custom.mdl`
and `a_ba_non_combat.mdl` in `tools/phenomorpher/phenomorpher/engine/runtime_rules.py:DECLARED_STOCK_OVERRIDES`
ship in `srn_body`).

## Runtime optimization (1.1.0)

Bodies now follow the stock supermodel structure. Each non-Human Fit and Large root
names one shared library, `srn_an_<race><gender>` (`dm`, `df`, `em`, `ef`, `om`, `of`,
`gm`, `gf`; Troll uses slot G), over the installed `a_fa` (female) or `a_ba` (male) chain.
Human Large roots name `srn_fa_h0` (female) or `a_ba` (male), like Human Fit. Each library holds
only the clips stock cannot supply; they are byte-exact copies of the published clips.
The clips inherited from stock had identical keys in the published chains. The female
Large `2hslashl` now uses the Fit clip, as authorized. The 108 private carrier models are retired.

Body palettes and skin maps above 1024 px are reduced 2:1 by area with their names,
formats, materials and PLT files unchanged. The published payload falls from 1.66 GB
to 847 MB. The installed `a_fa`/`a_ba` chain observed at build time is pinned in
`installedAnimationChain`.

Evidence: [plan](runtime-optimization/plan.md), [baseline](runtime-optimization/baseline.md),
[pilot libraries](runtime-optimization/pilots.md), [all libraries](runtime-optimization/libraries.md),
[textures](runtime-optimization/textures.md), [packaging](runtime-optimization/packaging.md),
[offline review](runtime-optimization/review.md) and [client comparison](runtime-optimization/client.md).
1.1.0 was compared with 1.0.0 in the client and accepted on 2026-10-14; see the
[checkpoint](runtime-optimization/checkpoint.md). Rollback is contract 1.0.0 and its resources at
commit `0866bcaf`. Stock clothing on these rigs still needs conversion through nwnarmory with the new
phenotype profiles (separate work).

## Validation and limits

[Client coverage](client-coverage.json) records the original reviewed selections.
[Publication verification](publication-validation.json) covers contract 1.1.0. The 1.0.0 record is kept as
[publication-validation-1.0.0.json](publication-validation-1.0.0.json); it records source matching,
dependency closure and the rebuilt pack inventories. The coverage's historical
`productionAccepted: false` fields describe the earlier review fixture, not the
later user instruction to publish this selected release.

Client checks covered all twenty bodies in white/warm indoor and outdoor light,
sampled idles, walk/run, both kicks, casting, representative solid close/loose/
plate clothing and sword, greatsword, bow and shield combat. Useful joint overlap
and the accepted imperfect Large waist transition remain intentional.

The Large chests have 5,494 male / 5,482 female triangles, compared with 5,500
for the Fit chest. Skin uses the selected no-grain detail and tone correction;
garment and material-map resolutions retain their reviewed payloads. Original
stock head001 geometry supplies context. Finished race-specific heads, a complete
armor wardrobe, weighted robes/cloaks and exhaustive palette/frame testing are
separate work; the robe refit for all races is a [TODO](animation-chain-probe.md#todo). Bind stature is measured; client height was calibrated for 1.3.0 (idle stance, see above).
The previously observed client exit crash remains unsymbolicated and was also
present before this package; the final checks had no in-session crash.

The earlier Human body asset records no longer match these files and are kept as history; see
[superseded Human records](../phenotypes/human-assets-superseded.md). The toolkit's `verify-runtime`
checks the runtime layout rules (no private animation carriers, stock-terminated chains,
textures at most 1024 px, `root-transform` keeping published rig/library/carrier roots
at the origin and unkeyed, and `stock-shadow` forbidding pack models that shadow the
installed chain unless pinned in `DECLARED_STOCK_OVERRIDES`); see [Phase 9](runtime-optimization/phase9.md).

PhenoMorpher tooling lives in `tools/phenomorpher` in this repository. This asset pack
can also be built and consumed using the repository's HAK bundler without running that toolkit.

## Race and phenotype tables

The installed table schema and row IDs are retained. `racialtypes.2da` maps
Dwarf 0, Elf 1, Troll 2, Orc 5 and Human 6 to their release appearances. Troll
and Orc display names use permanent entries in `srn.tlk`; underlying ability
adjustments, feat tables, constants and all other gameplay fields retain the
installed defaults. Half-Elf 4 and Halfling 3 have `PlayerRace=0` and remain
available for existing NPC/save data. These changes do not rebalance races or
rewrite existing creature instances.

`phenotype.2da` is stock-exact: 0 Normal/Fit, 1 hidden Skinny with an unset display
name and fallback 0, and 2 Large. No Skinny body set is added. Mounted/joust
variants retain their stock table entries but are outside this body release's
client validation. See [table verification](table-validation.json).

The runtime folders contain only the selected dependency closure. The 84 superseded Human maps/materials were removed from packaging and remain recoverable in Git history. No model, palette, rig or selected material/map payload was changed by this cleanup.

## File review

[ASSETS.md](ASSETS.md) provides the complete clickable runtime inventory. The large generated appearance table and hash manifest have their raw diffs suppressed for GitHub review; their file contents remain available and byte-for-byte unchanged. Race/phenotype changes and validation summaries retain readable diffs.
