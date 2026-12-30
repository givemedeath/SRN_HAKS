"""Pilot: muzzle flash and shell casings from emitters on the firearm models.

Gate 1 asks which clip name an attached gun plays while the body clip is swapped with `ReplaceObjectAnimation`.
`detonate` fires every Explosion emitter on the model, whichever clip sends it, so one build can't test both names.
The `stock` build puts a red burst on the stock clip names and the `replaced` build a green burst on the replaced names.
A small white marker is always on, which proves the edited model loaded.

Output goes to ignored `output/`, and nothing ships. The edited guns are ASCII copies in the test hak, which loads
before `srn_weapon`.
"""
import argparse
from functools import partial
import json
from pathlib import Path
import re
import subprocess
import sys

import numpy as np

REPO = Path(__file__).resolve().parents[2]
# Appended, so these modules can share a test process with tools that have a same-named module.
if str(REPO) not in sys.path:
    sys.path.append(str(REPO))
from tools.itemkit import combat_clip_pilot as pilot

# Label: (barrel part, fire clip) of each shipped firearm that gets its effects here. A gun built in code (`procgun.py`)
# brings its own flash, case and clips, so it left this table when it replaced the old one: `--ship` would write the old
# mesh over it. The last ones, the Colt L36 and the AK-98, left on 2026-12-24.
GUNS = {}
STOCK_CLIPS = ('throwr', 'xbowshot')
BURST_TIME = .1
# Gate 2: recoil onsets from hand speed in the clip keys, shared by every slot. Moving `hit` to these doesn't move
# the shot: the engine launches on the stock clip's own `hit` (0.5 s in `throwr` and `xbowshot`). Diagnostic only.
HIT_TIMES = {'fire_pst': .5, 'fire_rfl': .13, 'fire_sg': .13, 'fire_smg': .1}
FIRE_CLIP = re.compile(r'(?ms)^(newanim (fire_(?:pst|rfl|sg|smg))_\S+ a_ba_custom\n)(.*?)(^doneanim )')
# Names the body plays outside the shot. A gun with no clip of the name keeps looping its last one, detonate and all.
QUIET_CLIPS = ('pause1', 'pause2', 'walk', 'run', 'xbowrdy', 'bowrdy', 'bow', '1hreadyr', '1hreadyl', 'nwreadyr', 'nwreadyl')
# The replacement names a body plays between shots (stances, reloads, the grenade), for every slot. Each gets an empty
# clip too, or the gun keeps looping its fire clip through them.
QUIET_STEMS = (*pilot.READY.values(), 'ready_psg', *pilot.RELOAD_VARIANTS, 'reload_dual', 'throw_gren')      # ready_psg: the Roomsweeper's stance (pump_clips.py)
BURST_LIFE = 1.5
BURST_SIZE = .5
# Old mod effects (`--old-fx`), relative to the `!Combat Override System` folder. The flash is 9 sprites on stock
# `fxpa_flare`; the casing is one bouncing sprite whose sheet the old mod saved over the stock `fxpa_smoke02`.
OLD_FLASH = ('WIP/combat_ovr_v1.hak/models/wbwxh_m_154.mdl', 'muzzle_flash')
OLD_CASING = ('OLD/!DONE/gun models/wbwar_t_101.mdl', 'Casings')
OLD_CASING_SHEET = 'OLD/!DONE/gun models/fxpa_smoke02.tga'
CASING_SHEET = 'srnfx_casing'
# The old flash grows from nothing and peaks 0.2 s after the shot. Start it full and fade it out instead.
FLASH_FIELDS = {'sizeStart': .12, 'sizeEnd': .02, 'sizeStart_y': .12, 'sizeEnd_y': .02, 'alphaEnd': 0, 'lifeExp': .1}
# The casing fills 80% of its sprite (`tumbling_sheet`). The old size, 0.15, drew it about 12 cm long. This draws
# 1.75 times a 39 mm rifle casing, about 68 mm, so it still reads from the overhead camera.
CASING_SIZE = .085
# The stock attack's `hit`, where the engine launches the shot.
SHOT_TIME = .5
# The SMG clip kicks six times. Each kick gets a flash and a casing, so the native shot lands on the third.
# Times are where the hand moves back fastest, the same on every slot.
# Bursts and single shots (`pilot.BURSTS`) get one detonate per round.
SINGLE_BURSTS = {code: spec for code, spec in pilot.BURSTS.items() if spec['source'] not in pilot.DUAL}
KICK_TIMES = {'fire_smg': (.1, .3, .47, .63, .8, .93), **{code: spec['kicks'] for code, spec in pilot.AUTO.items()},
              **{code: spec['kicks'] for code, spec in SINGLE_BURSTS.items()}}
# The automatic, burst and single-shot clips play on the same gun as the fire clip they are built from.
AUTO_STEMS = {stem: tuple([*(pilot.AUTO if stem == 'fire_rfl' else ()),
                           *(code for code, spec in SINGLE_BURSTS.items() if pilot.CLIPS[spec['source']] == stem)])
              for stem in {'fire_rfl', *(pilot.CLIPS[spec['source']] for spec in SINGLE_BURSTS.values())}}
# Clips a gun part plays beyond its own stem's, by model name. SR_NWN's stocked SMGs (Uzi IV, HK-227X) are base 6 on
# the AK-98's parts 15/15/15, so the AK top part also carries the SMG single, burst and ten-round clips SR maps for
# them (EA23 sitting r1, 2026-12-03). Checked by `firearm_clip_coverage.py`. Their own published parts, the Uzi IV's
# 019 (wave 7) and the HK-227X's 027 (wave 9), carry the same clips, and so do the catalogue's machine pistols of that class.
# The Roomsweeper, a pump gun on a pistol part, also has the shotgun's clip on its own pump (`pump_clips.py`).
EXTRA_CLIPS = {**dict.fromkeys(('wbwxh_t_015', 'wbwxh_t_019', 'wbwxh_t_027', *(f'wbwxh_t_{n:03}' for n in (48, 55, 56, 57, 58, 59, 65, 66, 67, 68, 69, 146))), ('fire_smgs', 'fire_smgb', 'fire_smgt')), 'wbwsl_b_033': ('fire_psg',)}
# Dual fire: (clip stem, right-hand kicks, left-hand kicks) per dual clip. Each gun is its own model, so each fires on
# its own hand's kicks. Dual clips are shared by Fit and Large, so they have no `l` slots.
DUAL = {'fire_pst': (('fire_dpst', (.5,), (.73,)), ('fire_dpstb', *pilot.BURSTS['fire_dpstb']['kicks'])),
        'fire_smg': (('fire_dsmg', (.14, .34, .5, .68, .85), (.14, .34, .5, .68, .85)),)}
# The stand-in parts that carry each gun's mesh (`pilot.STANDINS`), by hand. Dual fire shows only on stand-ins: the
# engine refuses a left-hand item beside a ranged weapon.
STANDIN_PARTS = {}
# Ejection ports on each gun's right side (+x), placed by hand from its cross-sections.
PORTS = {}
# Guns of the table published before fits measured their sideways lean (firearm_lean.py). Their fits cannot all be
# rerun, so the build turns each shape rigidly about the hand's grip point until its middle plane stands upright: same
# size, proportions and texture mapping. User, 2026-11-17: "Refit published".
STRAIGHTEN = ()
# What `--ship` copies from a build into the packs. Stand-ins, test clips and the test module stay in output/.
SHIP_BODY = ('a_ba_custom.mdl', 'a_ba_non_combat.mdl')
TEST_CLIP = re.compile(r'(?ms)^newanim (srp_\S+) a_ba_custom\n.*?^doneanim \1 a_ba_custom\n')
EMITTER = '''node emitter {name}
  parent {root}
  position {x:.5f} {y:.5f} {z:.5f}
  orientation 0 0 0 0
  wirecolor 1 1 1
  update {update}
  render Normal
  Blend Lighten
  spawnType 0
  xSize 0
  ySize 0
  inherit 1
  inherit_local 0
  inheritvel 0
  inherit_part 0
  renderorder 0
  threshold 0
  combinetime 0
  deadspace 0
  opacity 1
  colorStart {color}
  colorEnd {color}
  alphaStart 1
  alphaEnd 1
  sizeStart {size}
  sizeEnd {size}
  sizeStart_y 0
  sizeEnd_y 0
  birthrate {rate}
  lifeExp {life}
  mass 0
  spread 0
  particleRot 0
  velocity 0
  randvel 0
  bounce_co 0
  blurlength 10
  loop 0
  bounce 0
  m_isTinted 1
  Splat 0
  affectedByWind false
  texture fxpa_flare
  twosidedtex 0
  xgrid 1
  ygrid 1
  fps 1
  framestart 1
  frameend 1
  random 0
  lightningDelay 0
  lightningRadius 0
  lightningSubDiv 0
  lightningScale 0
  blastRadius 0
  blastLength 0
  p2p 0
  p2p_type Bezier
  p2p_bezier2 0
  p2p_bezier3 0
  grav 0
  Drag 0
endnode
'''
CLIP = '''newanim {clip} {root}
  length 1
  transtime 0.25
  animroot {root}
{event}  node dummy {root}
    parent NULL
  endnode
{nodes}doneanim {clip} {root}

'''
EMITTER_CLIP_NODE = '''  node emitter {name}
    parent {root}
  endnode
'''
INC = r'''
void StockAttack(){
 object target=GetObjectByTag("SRP_T");
 int n=0;object a=GetObjectByTag("SRP_A",n);
 while(GetIsObjectValid(a)){
  ReplaceObjectAnimation(a,"pause1","");ReplaceObjectAnimation(a,"pause2","");
  ReplaceObjectAnimation(a,"throwr","");ReplaceObjectAnimation(a,"xbowshot","");
  AssignCommand(a,ClearAllActions(TRUE));AssignCommand(a,ActionAttack(target));
  a=GetObjectByTag("SRP_A",++n);}
 Say("attack stock");SrpLog("phase attack stock");}
void TimedAttack(string shot,string code,string text){
 object target=GetObjectByTag("SRP_T");
 SetEventScript(target,EVENT_SCRIPT_CREATURE_ON_MELEE_ATTACKED,"srp_dmg");
 SetEventScript(target,EVENT_SCRIPT_CREATURE_ON_DAMAGED,"srp_dmg");
 SetLocalInt(GetModule(),"SRP_T0",GetMicrosecondCounter());
 Attack(shot,code,"timed "+text);}
void Speed(float speed){
 int n=0;object a=GetObjectByTag("SRP_A",n);
 while(GetIsObjectValid(a)){
  SetObjectVisualTransform(a,OBJECT_VISUAL_TRANSFORM_ANIMATION_SPEED,speed);
  a=GetObjectByTag("SRP_A",++n);}
 Say("speed "+FloatToString(speed,3,2));}
void Solo(){
 int n=1;object a=GetObjectByTag("SRP_A",n);
 while(GetIsObjectValid(a)){DestroyObject(a);a=GetObjectByTag("SRP_A",++n);}
 Say("solo "+GetName(GetObjectByTag("SRP_A",0)));}
void Behind(){
 object pc=GetFirstPC();object a=GetObjectByTag("SRP_A",0);float f=GetFacing(a);
 AssignCommand(pc,ClearAllActions(TRUE));
 AssignCommand(pc,JumpToLocation(Location(GetArea(a),GetPosition(a)-AngleToVector(f)*1.5,f)));
 DelayCommand(0.5,Camera(pc,f,3.0,75.0));Say("behind");}
'''
# Logs each attack landing on the target, in milliseconds since the timed attack began.
DAMAGE = '''#include "srp_inc"
void main(){
 int damaged=GetCurrentlyRunningEvent()==EVENT_SCRIPT_CREATURE_ON_DAMAGED;
 object a=damaged?GetLastDamager():GetLastAttacker();
 int ms=(GetMicrosecondCounter()-GetLocalInt(GetModule(),"SRP_T0"))/1000;
 SrpLog("land "+(damaged?"damaged":"attacked")+" | "+GetName(a)+" | ms="+IntToString(ms));}
'''
CHAT = '''if(text=="fstock")StockAttack();
 else if(text=="ak")Arm();
 else if(text=="lpistol")Clips("custom12lp","fire_pst",ANIMATION_LOOPING_CUSTOM12,"pistol loop");
 else if(text=="lsmg")Clips("custom14lp","fire_smg",ANIMATION_LOOPING_CUSTOM14,"smg loop");
 else if(text=="tpistol")TimedAttack("throwr","fire_pst","pistol");
 else if(text=="tsmg")TimedAttack("throwr","fire_smg","smg");
 else if(text=="trifle")TimedAttack("xbowshot","fire_rfl","rifle");
 else if(text=="tshot")TimedAttack("xbowshot","fire_sg","shotgun");
 else if(text=="slow")Speed(0.2);
 else if(text=="fast")Speed(1.0);
 else if(text=="solo")Solo();
 else if(text=="behind")Behind();
 else if(text=="probe"){SetLocalInt(GetModule(),"P_L",0);SetLocalInt(GetModule(),"P_M",0);Probe(200);Say("probe 10 s");}
 else if(text=="lauto")Clips("custom11lp","fire_rfla",ANIMATION_LOOPING_CUSTOM11,"rifle auto loop");
 else if(text=="lburst")Clips("custom11lp","fire_rflb",ANIMATION_LOOPING_CUSTOM11,"rifle burst loop");
 else if(text=="fauto")Attack("xbowshot","fire_rfla","attack xbowshot rifle auto");
 else if(text=="fburst")Attack("xbowshot","fire_rflb","attack xbowshot rifle burst");
 else if(text=="lrflt")Clips("custom11lp","fire_rflt",ANIMATION_LOOPING_CUSTOM11,"rifle 10-round loop");
 else if(text=="frflt")Attack("xbowshot","fire_rflt","attack xbowshot rifle 10-round");
 else if(text=="lpstb")Clips("custom12lp","fire_pstb",ANIMATION_LOOPING_CUSTOM12,"pistol burst loop");
 else if(text=="fpstb")Attack("throwr","fire_pstb","attack throwr pistol burst");
 else if(text=="lsmgs")Clips("custom14lp","fire_smgs",ANIMATION_LOOPING_CUSTOM14,"smg single loop");
 else if(text=="fsmgs")Attack("throwr","fire_smgs","attack throwr smg single");
 else if(text=="lsmgb")Clips("custom14lp","fire_smgb",ANIMATION_LOOPING_CUSTOM14,"smg burst loop");
 else if(text=="fsmgb")Attack("throwr","fire_smgb","attack throwr smg burst");
 else if(text=="lsmgt")Clips("custom14lp","fire_smgt",ANIMATION_LOOPING_CUSTOM14,"smg 10-round loop");
 else if(text=="fsmgt")Attack("throwr","fire_smgt","attack throwr smg 10-round");
 else if(text=="ldpstb")Clips("custom13lp","fire_dpstb",ANIMATION_LOOPING_CUSTOM13,"dual pistol burst loop");
 else if(text=="fdpstb")Attack("throwr","fire_dpstb","attack throwr dual pistol burst");
 else '''


def muzzle(text):
    """The barrel tip in the gun's own frame. The barrel points down -Z on every test gun."""
    match = re.search(r'(?m)^\s*verts\s+(\d+)\s*\n', text)
    rows = text[match.end():].splitlines()[:int(match[1])]
    verts = np.array([[float(v) for v in row.split()[:3]] for row in rows])
    tip = verts[:, 2].min()
    return np.array([0., verts[verts[:, 2] < tip + .02, 1].mean(), tip])


def slots():
    return [*pilot.SLOTS, *(slot + 'l' for slot in pilot.SLOTS if slot.endswith('f'))]


def quiet_names():
    """Every name an effect gun gets an empty clip for: the stock between-shot names and each slot's stance and reload."""
    return [*QUIET_CLIPS, *(f'{stem}_{slot}' for stem in QUIET_STEMS for slot in slots())]


def retimed_hits(text, times=HIT_TIMES):
    """Move or add the `hit` event of every rifle, shotgun, pistol and SMG fire clip to its `times` entry."""
    def retime(match):
        body = re.sub(r'(?m)^\s*event \S+ hit\n', '', match[3])
        header = re.search(r'(?m)^\s*animroot \S+\n', body)
        body = body[:header.end()] + f'  event {times[match[2]]} hit\n' + body[header.end():]
        return match[1] + body + match[4]
    text, count = FIRE_CLIP.subn(retime, text)
    if count != 15 * len(HIT_TIMES):
        raise ValueError(f'Expected {15 * len(HIT_TIMES)} fire clips, found {count}')
    return text


def emitter_blocks(text, prefix):
    """Every geometry emitter whose name starts with `prefix`, as {name: block} with Windows line ends removed."""
    geometry = text.replace('\r\n', '\n').split('\nnewanim', 1)[0] + '\n'
    return {m[1]: m[0] for m in re.finditer(r'(?ms)^node emitter (' + re.escape(prefix) + r'\w*)\n.*?^endnode\n', geometry)}


def set_field(block, field, value):
    block, count = re.subn(r'(?m)^(\s*' + field + r')\s.*$', lambda m: f'{m[1]} {value}', block)
    if count != 1:
        raise ValueError(f'{field} appears {count} times')
    return block


def old_effects(root, text, flashes, casing, port):
    """The old flash moved onto this gun's muzzle and the old casing onto its port, renamed and re-parented."""
    tip = muzzle(text)
    first = np.array([float(v) for v in re.search(r'(?m)^\s*position (.*)$', flashes[min(flashes)])[1].split()])
    nodes = {}
    for index, (name, block) in enumerate(sorted(flashes.items()), 1):
        offset = np.array([float(v) for v in re.search(r'(?m)^\s*position (.*)$', block)[1].split()]) - first
        block = set_field(set_field(block, 'parent', root), 'position', ' '.join(f'{v:.5f}' for v in tip + offset))
        for field, value in FLASH_FIELDS.items():
            block = set_field(block, field, value)
        nodes[f'srn_flash{index:02}'] = block.replace(f'node emitter {name}\n', f'node emitter srn_flash{index:02}\n')
    (name, block), = casing.items()
    block = set_field(set_field(block, 'parent', root), 'position', ' '.join(f'{v:.5f}' for v in port))
    block = set_field(block, 'texture', CASING_SHEET)
    for field, value in (('fps', 24), ('framestart', 0), ('frameend', 15), ('sizeStart', CASING_SIZE),
                         ('sizeEnd', CASING_SIZE)):
        block = set_field(block, field, value)
    nodes['srn_casing'] = block.replace(f'node emitter {name}\n', 'node emitter srn_casing\n')
    return nodes


def tumbling_sheet(source, target):
    """The old casing sheet redrawn as a tumble: 16 frames turning the casing from side-on to end-on and back."""
    from PIL import Image
    sheet = Image.open(source).convert('RGBA')
    cell = sheet.width // 4
    casing = sheet.crop((0, 0, cell, cell))
    casing = casing.crop(casing.getbbox())
    size = 64
    scale = (size * .8) / casing.width
    out = Image.new('RGBA', (size * 4, size * 4), (0, 0, 0, 0))
    for frame in range(16):
        turn = np.cos(2 * np.pi * frame / 16)
        width = max(int(round(casing.width * scale * abs(turn))), int(round(casing.height * scale)))
        image = casing.resize((width, max(1, int(round(casing.height * scale)))), Image.LANCZOS)
        if turn < 0:
            image = image.transpose(Image.FLIP_LEFT_RIGHT)
        x, y = (frame % 4) * size + (size - image.width) // 2, (frame // 4) * size + (size - image.height) // 2
        out.alpha_composite(image, (x, y))
    out.save(target)


def effect_clips(stem, left=False, root=None):
    """(clip stem, detonate times, slots) for each clip a gun with effects plays.

    `left` is 'left' or 'right' for a dual stand-in, which plays only its stem's dual clips (`DUAL`), on that hand's
    kicks. `root`, the gun's model name, adds its `EXTRA_CLIPS`."""
    if left:
        return [(code, kicks if left == 'left' else right, list(pilot.SLOTS)) for code, right, kicks in DUAL[stem]]
    codes = (stem, *AUTO_STEMS.get(stem, ()), *EXTRA_CLIPS.get(root, ()))
    clips = [(each, KICK_TIMES.get(each, (SHOT_TIME,)), slots()) for each in codes]
    clips += [(code, kicks, list(pilot.SLOTS)) for code, kicks, _ in DUAL.get(stem, ())]
    return clips


def tagged_gun(text, stem, names, quiet=False, burst_time=BURST_TIME, effects=None, left=False):
    """Add emitters to one decompiled gun, with clips for the `stock` or `replaced` names that fire them.

    Without `effects` it gets the test burst and the white marker. With `effects` ({node name: emitter block}) it gets
    those instead, fired on the clips from `effect_clips`."""
    root = re.search(r'(?m)^newmodel (\S+)', text)[1]
    tip = muzzle(text)
    times = (burst_time,)
    if effects:
        nodes, listed, times = ''.join(effects.values()), list(effects), (SHOT_TIME,)
    else:
        emitter, color = ('srp_red', '1 0 0') if names == 'stock' else ('srp_green', '0 1 0')
        nodes = EMITTER.format(name=emitter, root=root, x=tip[0], y=tip[1], z=tip[2], update='Explosion', color=color,
                               size=BURST_SIZE, rate=1, life=BURST_LIFE)
        nodes += EMITTER.format(name='srp_marker', root=root, x=0., y=0., z=tip[2] / 2, update='Fountain',
                                color='1 1 1', size=.08, rate=4, life=.3)
        listed = [emitter]
    close = f'endmodelgeom {root}'
    if text.count(close) != 1 or re.search(r'(?m)^newanim ', text):
        raise ValueError('Unexpected gun shape: ' + root)

    if names == 'stock':
        timed = [(name, times) for name in STOCK_CLIPS]
    else:
        plan = effect_clips(stem, left, root) if effects else [(stem, times, slots())]
        timed = [(f'{each}_{slot}', at) for each, at, where in plan for slot in where]
    listing = ''.join(EMITTER_CLIP_NODE.format(name=name, root=root) for name in listed)
    clips = ''.join(CLIP.format(clip=name, root=root, event=''.join(f'  event {t} detonate\n' for t in at), nodes=listing)
                    for name, at in timed)
    if quiet:
        clips += ''.join(CLIP.format(clip=name, root=root, event='', nodes='') for name in quiet_names())
    head = f'setsupermodel {root} NULL\n'
    if text.count(head) != 1:
        raise ValueError('Unexpected gun header: ' + root)
    text = text.replace(head, head + 'classification Character\n') if 'classification' not in text else text
    return text.replace(close, nodes + close + '\n\n' + clips.rstrip('\n'))


def refreshed_gun(text, stem):
    """An effect gun already built with `tagged_gun` (or a copy of its clips), brought up to `effect_clips(stem)` plus
    its model's `EXTRA_CLIPS` (the AK-98 top part also gets the SMG clips).

    Existing clips get the plan's detonate times; missing ones are copied from the gun's own `<stem>_hm` clip, with its
    emitter list. Guns built outside this pilot (firearm wave 1) take new burst clips this way without a rebuild."""
    root = re.search(r'(?m)^newmodel (\S+)', text)[1]
    template = re.search(r'(?ms)^newanim ' + re.escape(stem) + r'_hm ' + re.escape(root) + r'\n.*?^doneanim .*?\n', text)
    if template is None:
        raise ValueError(f'{root} has no {stem}_hm clip to copy')
    template = re.sub(r'(?m)^  event \S+ detonate\n', '', template[0])
    added = []
    for code, times, where in effect_clips(stem, root=root):
        for slot in where:
            name = f'{code}_{slot}'
            events = ''.join(f'  event {t} detonate\n' for t in times)
            clip = re.compile(r'(?m)^(newanim ' + re.escape(name) + ' ' + re.escape(root) + r'\n(?:  (?!node )\S.*\n)*?)'
                              r'((?:  event \S+ detonate\n)*)(  node )')
            found = clip.search(text)
            if found:
                text = text[:found.start(2)] + events + text[found.end(2):]
                continue
            block = template.replace(f'{stem}_hm {root}', f'{name} {root}').replace('  node ', events + '  node ', 1)
            close = 'donemodel ' + root
            if text.count(close) != 1:
                raise ValueError('Unexpected gun shape: ' + root)
            text = text.replace(close, block + close)
            added.append(name)
    return text, added


def straightened(text, port):
    """A published gun's text stood upright about the grip point, and its hand-placed ejection port moved with it."""
    from tools.itemkit.firearm_lean import straightened_model
    standard = json.loads((REPO / 'docs/items/firearm-grip-standard-v1.json').read_text(encoding='utf-8'))
    pivot = np.array(standard['nativeGripOrigin'], float)
    text, turned = straightened_model(text, pivot)
    moved = np.array(turned['matrix']) @ (np.array(port, float) - pivot) + pivot
    return text, tuple(float(v) for v in moved.round(5)), turned


def extend(names, quiet, corrected, hit_at, old_fx, hak, stock_dir, scripts):
    """corrected: move fire clip `hit` events to HIT_TIMES and burst the gun at the same time.
    hit_at: move every fire clip `hit` to this time instead, keeping the burst at clip start as a marker.
    old_fx: the old mod's `!Combat Override System` folder; fit its flash and casing in place of the test burst."""
    times = {stem: hit_at for stem in HIT_TIMES} if hit_at is not None else HIT_TIMES if corrected else None
    if old_fx:
        old_fx = Path(old_fx)
        flashes = emitter_blocks((old_fx / OLD_FLASH[0]).read_text(encoding='cp1252'), OLD_FLASH[1])
        casing = emitter_blocks((old_fx / OLD_CASING[0]).read_text(encoding='cp1252'), OLD_CASING[1])
        if len(flashes) != 9 or len(casing) != 1:
            raise ValueError(f'Expected 9 old flashes and 1 casing, found {len(flashes)} and {len(casing)}')
        tumbling_sheet(old_fx / OLD_CASING_SHEET, hak / (CASING_SHEET + '.tga'))
    for label, (part, stem) in GUNS.items():
        if not (stock_dir / part).exists():
            binary = stock_dir / (part + '.bin')
            binary.write_bytes(pilot.gun_source(part))
            subprocess.run([str(REPO / 'tools/vendor/nwnmdlcomp/nwnmdlcomp.exe'), '-d', '-e', str(binary), str(stock_dir / part)],
                           check=True, capture_output=True, timeout=120)
        text = (stock_dir / part).read_text(encoding='cp1252')
        port = PORTS[label]
        if label in STRAIGHTEN:
            text, port, turned = straightened(text, port)
            (stock_dir / (part + '.straightened.json')).write_text(json.dumps(turned, indent=1), encoding='utf-8')
        burst = HIT_TIMES[stem] if corrected and hit_at is None else BURST_TIME
        root = re.search(r'(?m)^newmodel (\S+)', text)[1]
        effects = old_effects(root, text, flashes, casing, port) if old_fx else None
        (hak / part).write_text(tagged_gun(text, stem, names, quiet, burst, effects), encoding='cp1252', newline='\n')
        for hand, standin in STANDIN_PARTS.get(label, {}).items() if effects else ():
            # Each stand-in is the same gun under a short sword part name, firing on its own hand's kicks.
            moved = {name: block.replace(root, standin) for name, block in effects.items()}
            (hak / (standin + '.mdl')).write_text(tagged_gun(text.replace(root, standin), stem, names, quiet, burst, moved,
                                                             left=hand), encoding='cp1252', newline='\n')
    if times:
        custom = hak / 'a_ba_custom.mdl'
        custom.write_text(retimed_hits(custom.read_text(encoding='cp1252'), times), encoding='cp1252', newline='\n')
    scripts['srp_inc'] += INC
    scripts['srp_dmg'] = DAMAGE
    marker = 'if(text=="hold")'
    if scripts['srp_chat'].count(marker) != 1:
        raise ValueError('Unexpected chat script')
    scripts['srp_chat'] = scripts['srp_chat'].replace(marker, CHAT + marker)


def ship(output, repo=REPO):
    """Copy a finished `--old-fx` build into srn_weapon and srn_body; returns {pack path: bytes}.

    The build solves the shotgun's clips on the AK-98, so the pump guns' own (`pump_clips.py`) go in on the way."""
    from tools.itemkit import pump_clips
    hak, compiled = Path(output) / 'stage-hak', Path(output) / 'compiled'
    files = {}
    # srn_weapon models are binary. The legacy compiler needs a chitin.key it can find (tools/vendor/nwnmdlcomp).
    for part, _ in GUNS.values():
        subprocess.run(['pwsh', '-NoProfile', '-File', str(REPO / 'tools/Invoke-NwnMdlComp.ps1'), '-Mode', 'Compile',
                        '-InputModel', str(hak / part), '-OutputModel', str(compiled / part)], check=True, timeout=300)
        data = (compiled / part).read_bytes()
        if not data.startswith(b'\0\0\0\0'):
            raise ValueError('Not a binary model: ' + part)
        files[f'srn_weapon/{part}'] = data
    files[f'srn_weapon/{CASING_SHEET}.tga'] = (hak / (CASING_SHEET + '.tga')).read_bytes()
    custom = (hak / SHIP_BODY[0]).read_text(encoding='cp1252')
    files['srn_body/' + SHIP_BODY[0]] = pump_clips.spliced(TEST_CLIP.sub('', custom), Path(repo) / 'srn_body')[0].encode('cp1252')
    files['srn_body/' + SHIP_BODY[1]] = (hak / SHIP_BODY[1]).read_bytes()
    if b'srp_' in b''.join(files.values()):
        raise ValueError('A pilot-only name would ship')
    for path, data in files.items():
        (Path(repo) / path).write_bytes(data)
    return {path: len(data) for path, data in files.items()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ('output', 'source-dir', 'game-root', 'tool-dir', 'game-userdir'):
        parser.add_argument('--' + option, required=True)
    parser.add_argument('--client')
    parser.add_argument('--names', choices=('stock', 'replaced'), required=True)
    parser.add_argument('--quiet', action='store_true', help='Add empty clips for the names in QUIET_CLIPS')
    parser.add_argument('--corrected-hits', action='store_true', help='Move fire clip hit events to HIT_TIMES')
    parser.add_argument('--hit-at', type=float, help='Diagnostic: put every fire clip hit event at this time')
    parser.add_argument('--old-fx', help="The old mod's '!Combat Override System' folder, for its flash and casing")
    parser.add_argument('--ship', action='store_true', help='Copy the built guns, casing sheet and body clips into the packs')
    options = vars(parser.parse_args())
    shipping = options.pop('ship')
    if shipping and not (options['old_fx'] and options['names'] == 'replaced' and options['quiet']):
        parser.error('--ship needs --old-fx, --names replaced and --quiet')
    hooks = partial(extend, options.pop('names'), options.pop('quiet'), options.pop('corrected_hits'), options.pop('hit_at'),
                    options.pop('old_fx'))
    result = pilot.build(extend=hooks, **options)
    print('built', result['customBytes'])
    if shipping:
        for path, size in ship(options['output']).items():
            print('shipped', path, size)
