"""A private client fixture that films a held gun: a table of views, each one clip on one actor seen from one place.

    python -m tools.itemkit.moving_gun_fixture OUT --gun FOLDER --parts 53,63 --template MODULE_RESOURCES --packs HAKS
        --views VIEWS.json --nwn-root GAME_INSTALL [--wait SECONDS]

`review_session` keeps the three brightest pictures of a shot. A part that moves inside a shot needs the whole shot, in
order: this driver grabs the window as fast as it can for a view's hold and keeps every frame with its time.

A clip can be looped at a fraction of its speed (`ActionPlayAnimation` on `custom12lp`, mapped to the clip): the held gun
plays its own clip of that name at the same fraction, so a slide's 60 ms stroke is some ten frames at a quarter speed.

VIEWS.json: [{"label", "actor": "male"|"female", "mode": "loop"|"cut"|"break"|"attack"|"stock"|"idle"|"walk", "clip": "fire_pst",
"speed": .25, "face": camera direction in degrees (the actor looks to 90, so 180 shows its right side), "dist", "pitch", "height", "fwd": metres the
view centre stands in front of the actor, "side": metres to its right, "hold": seconds, "gun": which of the parts, from 1,
"outfit": what the actor wears, a blueprint of the game or of --outfits}].

`cut` starts the clip and stops the actor 0.53 clip seconds in, while a slide is back: what the idle shows then is what
an interrupted shot leaves behind. `break` does the same and starts a taunt, a clip the gun has no copy of. Put a view of
another clip before either, or the loop already running is the one that is stopped. The slower the clip, the later the
stop: `hold` must reach past it, or the view is refused.

Everything goes to the ignored output folder. Nothing here approves or publishes an asset.
"""
import argparse
import json
import os
import re
import shutil
import struct
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.itemkit.fixture import field
from tools.itemkit.procgun import base_item, part_name, resref
from tools.itemkit.publish import Tools

REPO = Path(__file__).resolve().parents[2]
MODULE, HAK, TABLE, PREFIX = 'mgun_test', 'mgun_test', 'mgun_views', 'MGUN_'
COLUMNS = ('Label', 'Actor', 'Mode', 'Clip', 'Speed', 'Face', 'Dist', 'Pitch', 'Height', 'Fwd', 'Side', 'Hold', 'Gun', 'Outfit')
DEFAULTS = {'actor': 'male', 'mode': 'loop', 'speed': 1.0, 'clip': 'fire_pst', 'face': 180, 'dist': 1.2, 'pitch': 85, 'height': 1.4, 'fwd': .45, 'side': 0, 'hold': 5.0, 'gun': 1, 'outfit': 'nw_cloth001'}
# A plain bright day without cast shadows: from beside the hand the gun's own shadow lies across the picture.
DAYLIGHT = (('SunAmbientColor', 'dword', 0xB8B8B8), ('SunDiffuseColor', 'dword', 0xE8F0F0), ('SunShadows', 'byte', 0), ('SkyBox', 'byte', 1))
MODES, ACTORS = ('loop', 'cut', 'break', 'attack', 'stock', 'idle', 'walk'), ('male', 'female')
LEAD = 2.5          # seconds an actor has to equip, settle and start before a view is filmed
# User rules for every client test: frame limiter on at 200, keyholing off (client.SETTINGS), FogClipDist 9999.
LIMITS = '[graphics.framelimiter]\nenabled = true\n' + ''.join(
    f'[graphics.framelimiter.{name}]\ntarget-fps = 200\n' for name in ('background', 'foreground', 'non-interactive'))

ENTER = r'''
string Cell(string c,int n){ return Get2DAString("mgun_views",c,n); }
float Num(string c,int n){ return StringToFloat(Cell(c,n)); }
void Arm(object a,string r){
  object g=GetItemPossessedBy(a,r); if(!GetIsObjectValid(g)) g=CreateItemOnObject(r,a);
  AssignCommand(a,ActionEquipItem(g,INVENTORY_SLOT_RIGHTHAND));
  if(!GetIsObjectValid(GetItemInSlot(INVENTORY_SLOT_BULLETS,a))) AssignCommand(a,ActionEquipItem(CreateItemOnObject("nw_wambu001",a,99),INVENTORY_SLOT_BULLETS));
  if(!GetIsObjectValid(GetItemInSlot(INVENTORY_SLOT_BOLTS,a))) AssignCommand(a,ActionEquipItem(CreateItemOnObject("nw_wambo001",a,99),INVENTORY_SLOT_BOLTS));
}
void Dress(object a,string r){
  object worn=GetItemInSlot(INVENTORY_SLOT_CHEST,a); if(GetIsObjectValid(worn) && GetResRef(worn)==r) return;
  object o=CreateItemOnObject(r,a); if(!GetIsObjectValid(o)){ WriteTimestampedLogEntry("MGUN_NO_OUTFIT "+r); return; }
  SetIdentified(o,TRUE); AssignCommand(a,ActionEquipItem(o,INVENTORY_SLOT_CHEST));
}
void Stand(object a){      // a shooter backs away from a target that is near, and stops when one dies: ten metres off, unkillable, rooted
  object t=GetLocalObject(a,"TARGET"); vector v=GetPositionFromLocation(GetLocalLocation(a,"HOME")); v.y+=10.0;
  SetPlotFlag(t,FALSE); SetImmortal(t,FALSE); DestroyObject(t); t=CreateObject(OBJECT_TYPE_CREATURE,"sr_it_target",Location(GetArea(a),v,270.0)); SetLocalObject(a,"TARGET",t);
  SetPlotFlag(t,TRUE); ApplyEffectToObject(DURATION_TYPE_PERMANENT,EffectCutsceneImmobilize(),t);
}
void Map(object a,string stock,string clip){ ReplaceObjectAnimation(a,stock,clip); }
void Ready61(object a,string clip){      // the pistol class stands on the longbow's stances (firearm-clips-handoff.md)
  Map(a,"bowrdy",clip); Map(a,"bow",clip); Map(a,"1hreadyr",clip); Map(a,"1hreadyl",clip); Map(a,"nwreadyr",clip); Map(a,"nwreadyl",clip);
}
void Clear(object a){ Ready61(a,""); Map(a,"throwr",""); Map(a,"xbowshot",""); Map(a,"xbowrdy",""); Map(a,"custom12lp",""); }
string Ready(string clip){      // a two-handed gun is a crossbow to the game: its stance between shots is the clip's own
  return GetStringLeft(clip,7)=="fire_sg" ? "ready_sg" : GetStringLeft(clip,8)=="fire_smg" ? "ready_smg" : "ready_rfl";
}
void Film(object pc,object a,int n){
  WriteTimestampedLogEntry("MGUN_VIEW n="+IntToString(n)+" label="+Cell("Label",n)+" held="+GetTag(GetItemInSlot(INVENTORY_SLOT_RIGHTHAND,a))
    +" worn="+GetResRef(GetItemInSlot(INVENTORY_SLOT_CHEST,a))+" facing="+FloatToString(GetFacing(a),0,1)+" combat="+IntToString(GetIsInCombat(a)));
}
void View(object pc,int n){
  string label=Cell("Label",n);
  object male=GetObjectByTag("sr_it_male"); object female=GetObjectByTag("sr_it_female");
  if(label==""){ WriteTimestampedLogEntry("MGUN_DONE"); return; }
  object a=Cell("Actor",n)=="female" ? female : male; object other=a==male ? female : male;
  string mode=Cell("Mode",n); string clip=Cell("Clip",n)+(a==female ? "_hf" : "_hm"); float hold=Num("Hold",n); float speed=Num("Speed",n);
  AssignCommand(other,ClearAllActions(TRUE)); AssignCommand(a,ClearAllActions(TRUE));
  Clear(a); Clear(other);
  AssignCommand(a,JumpToLocation(Location(GetArea(a),GetPositionFromLocation(GetLocalLocation(a,"HOME")),90.0)));   // towards the target and away from the sun
  vector off=GetPositionFromLocation(GetLocalLocation(other,"HOME")); off.y-=12.0; AssignCommand(other,JumpToLocation(Location(GetArea(a),off,90.0)));
  Arm(a,"mgun_"+Cell("Gun",n)); Dress(a,Cell("Outfit",n));
  object target=GetLocalObject(a,"TARGET");
  if(GetBaseItemType(GetItemPossessedBy(a,"mgun_"+Cell("Gun",n)))==BASE_ITEM_HEAVYCROSSBOW && mode!="stock") Map(a,"xbowrdy",Ready(clip)+(a==female ? "_hf" : "_hm"));
  if(GetStringLeft(clip,8)=="fire_psg") Ready61(a,"ready_psg"+(a==female ? "_hf" : "_hm"));      // the Roomsweeper's hand waits on its pump
  if(mode=="loop" || mode=="cut" || mode=="break"){ Map(a,"custom12lp",clip); DelayCommand(1.0,AssignCommand(a,ActionPlayAnimation(ANIMATION_LOOPING_CUSTOM12,speed,hold+3.0))); }
  if(mode=="cut" || mode=="break") DelayCommand(1.0+0.53/speed,AssignCommand(a,ClearAllActions(TRUE)));
  if(mode=="break") DelayCommand(1.05+0.53/speed,AssignCommand(a,ActionPlayAnimation(ANIMATION_FIREFORGET_TAUNT)));
  if(mode=="attack"){ Map(a,"throwr",clip); Map(a,"xbowshot",clip); DelayCommand(1.0,AssignCommand(a,ActionAttack(target))); }
  if(mode=="stock") DelayCommand(1.0,AssignCommand(a,ActionAttack(target)));
  vector v=GetPositionFromLocation(GetLocalLocation(a,"HOME"));
  if(mode=="walk"){ vector w=v; w.y+=3.0; DelayCommand(1.5,AssignCommand(a,ActionMoveToLocation(Location(GetArea(a),w,90.0),FALSE))); }
  v.y+=Num("Fwd",n); v.x+=Num("Side",n);
  AssignCommand(pc,ClearAllActions(TRUE)); AssignCommand(pc,JumpToLocation(Location(GetArea(a),v,90.0)));
  DelayCommand(1.0,SetCameraHeight(pc,Num("Height",n)));
  DelayCommand(1.0,AssignCommand(pc,SetCameraFacing(Num("Face",n),Num("Dist",n),Num("Pitch",n),CAMERA_TRANSITION_TYPE_SNAP)));
  DelayCommand(1.8,AssignCommand(pc,SetCameraFacing(Num("Face",n),Num("Dist",n),Num("Pitch",n),CAMERA_TRANSITION_TYPE_SNAP)));
  DelayCommand(@LEAD@,Film(pc,a,n));
  DelayCommand(@LEAD@+hold+0.5,View(pc,n+1));
}
void Begin(object pc,int tries){
  object male=GetObjectByTag("sr_it_male"); object female=GetObjectByTag("sr_it_female"); object area=GetArea(pc);
  if(!GetIsObjectValid(area) || !GetIsObjectValid(male) || !GetIsObjectValid(female)){ if(tries>0) DelayCommand(0.5,Begin(pc,tries-1)); return; }
  SetCameraLimits(pc,1.0,89.0,0.3,40.0);
  ApplyEffectToObject(DURATION_TYPE_PERMANENT,EffectVisualEffect(VFX_DUR_CUTSCENE_INVISIBILITY),pc);
  ApplyEffectToObject(DURATION_TYPE_PERMANENT,EffectCutsceneGhost(),pc);
  SetCutsceneMode(pc,TRUE,FALSE); SetCommandable(TRUE,pc);
  Arm(male,"mgun_1"); Arm(female,"mgun_1");
  Dress(male,"nw_cloth001"); Dress(female,"nw_cloth001");
  Stand(male); Stand(female);
  WriteTimestampedLogEntry("MGUN_READY"); DelayCommand(3.0,View(pc,0));
}
void main(){ object pc=GetEnteringObject(); if(GetIsPC(pc)) DelayCommand(1.0,Begin(pc,240)); }
'''


def views_table(views, guns=None):
    """The table the module reads. What it would take without a word is refused here: a wrong mode, actor or gun number,
    a cell that shifts the ones after it, a stop that would hit the next view."""
    rows, labels = [], set()
    for index, view in enumerate(views):
        view = {**DEFAULTS, **view}; label = str(view.get('label', ''))
        assert re.fullmatch(r'[\w-]+(\.[\w-]+)*', label, re.ASCII) and label.lower() not in labels, f'A label names a folder of its own: {label!r}'; labels.add(label.lower())
        unknown = sorted(set(view) - {name.lower() for name in COLUMNS}); assert not unknown, f'{label}: no column {unknown}'
        shifted = [name for name, value in view.items() if not re.fullmatch(r'[^\s"]+', str(value))]; assert not shifted, f'{label}: one word each, please: {shifted}'
        assert view['mode'] in MODES and view['actor'] in ACTORS, f'{label}: no mode {view["mode"]!r} or no actor {view["actor"]!r}'
        assert view['gun'] in range(1, (guns or 99) + 1), f'{label}: there is no gun {view["gun"]!r}'      # the hand would keep the gun before it
        assert view['speed'] > 0 and view['hold'] > 0, f'{label}: speed and hold are above zero'
        stop = 1.05 + .53 / view['speed']                                             # ENTER's delays for `cut` and `break`
        assert view['mode'] not in ('cut', 'break') or stop < LEAD + view['hold'], f'{label}: at this speed the clip is stopped {stop:.1f} s in; hold it for more than {stop - LEAD:.1f} s'
        rows.append(f'{index}  ' + '  '.join(str(view[name.lower()]) for name in COLUMNS))
    return ('2DA V2.0\n\n   ' + '  '.join(COLUMNS) + '\n' + '\n'.join(rows) + '\n').encode('ascii')


def blueprint(tag, part):
    """A gun that shows this part (53, 'm_023' for a middle part, 't_017' for a two-handed gun) and hides the other two."""
    slot, count = ('b', part) if isinstance(part, int) else (part[0], int(part[2:])); base = base_item(part); shown = [count if one == slot else {61: 11, 6: 15}[base] for one in 'bmt']
    number = lambda kind, value: {'type': kind, 'value': value}
    text = lambda value: number('cexolocstring', {'0': value})
    return {'__data_type': 'UTI ', 'AddCost': number('dword', 0), 'BaseItem': number('int', base), 'Charges': number('byte', 0),
            'Cost': number('dword', 0), 'DescIdentified': number('cexolocstring', {}), 'Description': text('Private moving gun fixture.'),
            'Identified': number('byte', 1), 'LocalizedName': text('Moving gun ' + tag), 'ModelPart1': number('byte', shown[0]),
            'ModelPart2': number('byte', shown[1]), 'ModelPart3': number('byte', shown[2]), 'Plot': number('byte', 0), 'PropertiesList': number('list', []),
            'StackSize': number('word', 1), 'Stolen': number('byte', 0), 'Tag': number('cexostring', tag), 'TemplateResRef': number('resref', tag)}


def leftovers(gun, packs):
    """Files in the packs that the game would show in place of a tested gun's own picture: a DDS or a material (MTR) of the
    same name wins over the TGA, whichever HAK comes first."""
    own = {p.stem.lower() for p in Path(gun).glob('*.tga')}; brought = {p.name.lower() for p in Path(gun).iterdir()}; out = []
    for pack in packs:
        with open(pack, 'rb') as f:
            head = f.read(160)
            if len(head) < 160: continue
            count, keys = struct.unpack_from('<I', head, 16)[0], struct.unpack_from('<I', head, 24)[0]; f.seek(keys); body = f.read(24 * count)
        for i in range(count):
            name, kind = body[24 * i:24 * i + 16].rstrip(b'\0').decode('ascii').lower(), {2033: 'dds', 2072: 'mtr'}.get(struct.unpack_from('<H', body, 24 * i + 20)[0])
            if kind and name in own and f'{name}.{kind}' not in brought: out.append(f'{Path(pack).name}: {name}.{kind}')
    return out


def build(out, gun, parts, template, packs, nwn_root, repo=REPO, outfits=()):
    """The fixture's module and HAKs in the new folder `out`. `gun` holds the models, textures and icons under test."""
    packs = sorted(Path(packs).glob('*.hak'))
    if not packs: raise ValueError('The packs folder holds no HAK: the bodies would have no clips to fire with')
    old = leftovers(gun, packs)
    if old: raise ValueError(f'The game would show these in place of the tested guns\' own pictures; film with a copy of the pack that lacks them: {old}')
    absent = [f'{resref(part)}.mdl' for part in parts if not (Path(gun) / f'{resref(part)}.mdl').is_file()]
    if absent: raise ValueError(f'The gun folder has no {absent}: the game would show its loot bag. A two-handed gun is t_105, not 105')      # filmed so on 2026-12-29
    out = Path(out).resolve(); out.mkdir(parents=True); tools = Tools(repo, nwn_root); user = out / 'userdir'
    for name in ('hak', 'modules', 'override'): (user / name).mkdir(parents=True)
    staged = out / 'module-resources'; shutil.copytree(template, staged)
    for outfit in outfits: shutil.copyfile(outfit, staged / Path(outfit).name)
    order = [HAK]
    for pack in packs:
        order.append(pack.stem); os.link(pack, user / 'hak' / pack.name)       # the game only reads them
    with tempfile.TemporaryDirectory() as work:
        for tag, part in ((f'mgun_{index}', part) for index, part in enumerate(parts, 1)): tools.to_gff(blueprint(tag, part), staged / f'{tag}.uti', work)
        ifo = tools.to_json(staged / 'module.ifo', work)
        ifo['Mod_HakList'] = field('list', [{'__struct_id': 8, 'Mod_Hak': field('cexostring', name)} for name in order])
        ifo['Mod_Name'] = field('cexolocstring', {'0': 'Moving gun fixture'})
        for hook in ('Mod_OnPlrEqItm', 'Mod_OnPlrUnEqItm'): ifo[hook] = field('resref', '')
        tools.to_gff(ifo, staged / 'module.ifo', work)
        area = tools.to_json(staged / 'sr_it_floor.are', work); area['FogClipDist'] = field('float', 9999.0)
        area.update({name: field(kind, value) for name, kind, value in DAYLIGHT})
        tools.to_gff(area, staged / 'sr_it_floor.are', work)
    (staged / 'sr_it_enter.nss').write_bytes(ENTER.replace('@LEAD@', str(LEAD)).encode('ascii'))
    (staged / 'sr_it_hb.nss').write_bytes(b'void main(){}\n')
    tools.compile(staged, ['sr_it_enter.nss', 'sr_it_hb.nss'])
    tools.run('erf', '-c', '-e', 'MOD', '-f', user / 'modules' / f'{MODULE}.mod', staged)
    # The base-item table comes from the checkout: with the stock sling row a part number past its range has no model,
    # and the game puts its loot bag in the hand (2026-12-23).
    held = out / 'hak'; shutil.copytree(gun, held); shutil.copyfile(Path(repo) / 'srn_2da/baseitems.2da', held / 'baseitems.2da')
    tools.run('erf', '-c', '-e', 'HAK', '-f', user / 'hak' / f'{HAK}.hak', held)
    return user


def started(client, nwn_root, user, size, wait):
    """The client, once it may start (`client.busy`). One may start between the check and ours: then wait again. Two may also
    start in the same second, each having seen none (2026-12-23): ours closes and waits. A session on an older checkout
    does not take the start lock, so this is still looked at."""
    from tools.armorkit import client_guard
    deadline = time.monotonic() + wait
    while True:
        if wait: client.wait_free(max(1., deadline - time.monotonic()), poll=2.0)
        try:
            process = client.start(nwn_root, user, MODULE, width=size[0], height=size[1])
            try: alone = client_guard.limit() > 1 or set(client.running()) <= {process.pid}      # with two, `start` has looked
            except BaseException: client.stop(process); raise        # nobody else would close it
            if alone: return process
            client.stop(process); raise ValueError('Another client is already running since the same second; ours was closed')
        except ValueError as error:
            if 'already running' not in str(error) or time.monotonic() >= deadline: raise


def undressed(line, view):
    """What is wrong with the clothes of a view's log line, or None. An item that cannot be worn stays in the pack without a
    word, and the film would show the outfit before it."""
    from tools.armorkit import client
    worn = client.parse_line(line).get('worn')
    if worn is None: return f'{view["label"]}: the module was built before its log named the outfit; build it again without --again'
    return None if worn.lower() == str(view['outfit']).lower() else f'{view["label"]}: the actor wears {worn or "nothing"}, not {view["outfit"]}'


def film(user, views, captures, nwn_root, *, wait=0, crop=None, size=(1280, 720), guns=None):
    """Start the client, keep every frame of every view (`<label>/NNN-<ms>.jpg`), stop the client. Frame times count
    from the moment the view's log line was read. `crop`: (x0, y0, x1, y1) as fractions of the window. A frame that may
    have been taken after its view's hold is dropped: it can show the next view."""
    from tools.armorkit import client
    table = views_table(views, guns); user, captures = Path(user), Path(captures); captures.mkdir(parents=True)
    (user / 'override' / f'{TABLE}.2da').write_bytes(table)
    (user / 'settings.tml').write_text(client.settings_text(*size, LIMITS), encoding='utf-8')
    process = started(client, nwn_root, user, size, wait); tail = client.LogTail(user, PREFIX); record, seen, saved, polled = [], 0, [], time.monotonic()
    saving = ThreadPoolExecutor(3); keep = lambda image, path: image.convert('RGB').save(path, quality=92)     # saved between views, a long one ran into the next
    try:
        deadline = time.monotonic() + 150 + sum(LEAD + .5 + {**DEFAULTS, **view}['hold'] for view in views)
        while time.monotonic() < deadline:
            time.sleep(.02); before, polled = polled, time.monotonic(); lines = tail.lines(); new, seen = lines[seen:], len(lines)
            if process.poll() is not None: raise RuntimeError('The client exited early')
            for line in new:
                if not line.startswith('MGUN_VIEW'): continue
                view = {**DEFAULTS, **views[int(client.parse_line(line)['n'])]}
                wrong = undressed(line, view)
                if wrong: raise RuntimeError(wrong)
                began = time.monotonic(); frames = 0; folder = captures / view['label']; folder.mkdir()
                end = before + view['hold']          # the line was written after the read before this one
                while time.monotonic() < end - .1:
                    try: image = client.grab(process.pid)
                    except OSError: continue
                    if (taken := time.monotonic()) > end: break
                    if crop: image = image.crop((int(crop[0] * image.width), int(crop[1] * image.height), int(crop[2] * image.width), int(crop[3] * image.height)))
                    saved.append(saving.submit(keep, image, folder / f'{frames:03d}-{round((taken - began) * 1000):05d}.jpg')); frames += 1
                record.append({'view': view, 'line': line, 'frames': frames}); print(line, frames, flush=True)
            bare = next((line for line in new if line.startswith('MGUN_NO_OUTFIT')), None)
            if bare: raise RuntimeError(f'{bare}: neither the game nor --outfits has it')
            if any(line == 'MGUN_DONE' for line in lines): break
        else: raise RuntimeError('The views did not finish in time')
    finally:
        tail.close(); client.stop(process); saving.shutdown()
        log = user / 'logs' / 'nwclientLog1.txt'
        if log.is_file(): shutil.copyfile(log, captures / 'nwclientLog1.txt')
        (captures / 'film.json').write_text(json.dumps(record, indent=1), encoding='utf-8')
    for one in saved: one.result()       # a picture that could not be written is an error, not a frame
    empty = [row['view']['label'] for row in record if not row['frames']]
    if empty: raise RuntimeError(f'No picture was taken of {", ".join(empty)}')
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('out', type=Path); parser.add_argument('--gun', type=Path, required=True); parser.add_argument('--parts', type=lambda text: [part_name(part) for part in text.split(',')], required=True)
    parser.add_argument('--template', type=Path, required=True); parser.add_argument('--packs', type=Path, required=True)
    parser.add_argument('--views', type=Path, required=True); parser.add_argument('--nwn-root', type=Path, required=True)
    parser.add_argument('--size', type=lambda text: tuple(int(v) for v in text.split('x')), default=(1280, 720)); parser.add_argument('--captures', default='captures'); parser.add_argument('--wait', type=float, default=0)
    parser.add_argument('--outfits', type=lambda text: [Path(one) for one in text.split(',')], default=(), help='armour blueprints (.uti) the views may name')
    parser.add_argument('--again', action='store_true', help='film with the module already in OUT')
    a = parser.parse_args(argv)
    if a.again and a.outfits: parser.error('--again films with the module as it is: --outfits needs a new OUT')
    views = json.loads(a.views.read_text(encoding='utf-8')); views_table(views, len(a.parts))
    user = a.out.resolve() / 'userdir' if a.again else build(a.out, a.gun, a.parts, a.template, a.packs, a.nwn_root, outfits=a.outfits)
    film(user, views, a.out / a.captures, a.nwn_root, wait=a.wait, size=a.size, guns=len(a.parts))
    return 0


if __name__ == '__main__':
    sys.exit(main())
