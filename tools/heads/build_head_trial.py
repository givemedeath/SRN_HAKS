"""Package several finished native heads into one top-priority trial HAK and an isolated client test module."""
import argparse
import hashlib
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phenotypes'))
from build_test_module import field
from tool_runtime import tool
from head_workflow import model_name,pin,read,require,sha,write_fresh,verify_pins
from verify_head_hak import TYPES,payload,write_hak
import build_head_fixture as fixture

SPEC_KIND='srn-head-trial-spec'
MANIFEST_KIND='srn-head-trial-client-view'
RESREF=re.compile(r'[a-z0-9_]{1,16}')
NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}')
SLOT=re.compile(r'(p[mf][hedog]0)_head(\d{3})')
EXTENSIONS={kind:suffix for suffix,kind in TYPES.items()}
TEXTURES={TYPES['tga'],TYPES['dds'],TYPES['plt']}
MODULE_TYPES={'git':2023,'uti':2025}
PALETTE_ROWS=176
ACTOR_X=8.0  # the one NPC on the floor always stands here
ACTOR_Y=20.0
MOTION_TARGET_Y=32.0
INSPECT_HEIGHT=1.7  # camera pivot above the floor when the spec gives no height for a prefix
INSPECT_DISTANCE=1.5
INSPECT_PITCH=87.0  # degrees from straight down: a level view with a slight downward look


def entries(path,signature=b'HAK V1.0'):
    """(name, type, bytes) of a V1.0 HAK/MOD archive; payload() hashes the same table for HAKs."""
    data=Path(path).read_bytes()
    require(len(data)>=160 and data[:8]==signature,'Expected native '+signature[:3].decode('ascii')+' archive: '+str(path))
    count=struct.unpack_from('<I',data,16)[0];keys,resources=struct.unpack_from('<II',data,24)
    require(keys>=160 and resources>=160 and keys+24*count<=len(data) and resources+8*count<=len(data),'Invalid archive table bounds')
    rows=[];seen=set()
    for index in range(count):
        name,identity,kind=struct.unpack_from('<16sIH',data,keys+24*index)
        require(identity<count,'Invalid archive resource ID')
        offset,size=struct.unpack_from('<II',data,resources+8*identity)
        require(offset>=160 and offset+size<=len(data),'Invalid archive payload bounds')
        key=(name.split(b'\0',1)[0].decode('ascii'),kind);require(key not in seen,'Duplicate archive resource')
        seen.add(key);rows.append((*key,data[offset:offset+size]))
    return rows


def _rows(value,label,*,single=False):
    values=[value] if single else value
    require(isinstance(values,list) and values and all(type(v) is int and 0<=v<PALETTE_ROWS for v in values)
            and len(set(values))==len(values),label+' must be '+('a palette row' if single else 'distinct palette rows')+' 0-175')
    return value


def _identity(identity,label):
    require(isinstance(identity,dict) and set(identity)=={'appearanceRow','raceId','visualScale'},
            label+' needs exactly appearanceRow, raceId and visualScale')
    require(type(identity['appearanceRow']) is int and identity['appearanceRow']>=0
            and type(identity['raceId']) is int and 0<=identity['raceId']<=255,'Integer appearance and race rows required')
    require(isinstance(identity['visualScale'],(int,float)) and 0<identity['visualScale']<=3,'Bounded positive visual scale required')


def gender(prefix):
    """Creature gender for a head family: pf* heads load on female actors (1), pm* on male (0)."""
    return 1 if prefix[1]=='f' else 0


def prefixes(spec):
    """Head families of a trial: one prefix, or a list of one race's families so a race's male and female heads share a module."""
    return list(spec['prefix']) if isinstance(spec['prefix'],list) else [spec['prefix']]


def validate_spec(spec):
    """Check a trial spec without touching the filesystem; returns the normalized spec."""
    require(isinstance(spec,dict) and spec.get('kind')==SPEC_KIND,'Explicit '+SPEC_KIND+' required')
    for key in ('trial','hak','module','prefix','identity','base','heads','gameRoot'):
        require(key in spec,'Trial spec omits '+key)
    require(isinstance(spec['trial'],str) and NAME.fullmatch(spec['trial']),'Trial name must be a short plain name')
    for key in ('hak','module'):
        require(isinstance(spec[key],str) and RESREF.fullmatch(spec[key]),key+' must be a lowercase resref of at most 16 characters')
    families=prefixes(spec)
    require(families and all(isinstance(f,str) for f in families) and len(set(families))==len(families),'prefix must be a family or a list of distinct families')
    for family in families:model_name(family,1)
    require(len({f[2] for f in families})==1,'One trial holds one race: prefixes '+', '.join(families)+' mix races')
    _identity(spec['identity'],'identity')
    require(spec.get('lighting') in ('ambient','directional'),'Explicit lighting (ambient or directional) required')
    require(type(spec.get('motion',False)) is bool,'motion must be true or false')
    require(type(spec.get('captureCoverageRequired',False)) is bool,'captureCoverageRequired must be true or false')
    inspect=spec.get('inspect',{})
    require(isinstance(inspect,dict) and set(inspect)<={'height','distance'},'inspect may give height (per prefix) and distance only')
    heights=inspect.get('height',{})
    require(isinstance(heights,dict) and set(heights)<=set(families)
            and all(type(v) in (int,float) and .3<=v<=6 for v in heights.values()),'inspect height must map trial prefixes to 0.3-6 m')
    require(type(inspect.get('distance',INSPECT_DISTANCE)) in (int,float) and .5<=inspect.get('distance',INSPECT_DISTANCE)<=25,
            'inspect distance must be 0.5-25 m')
    base=spec['base']
    require(isinstance(base,dict) and isinstance(base.get('haks'),list) and base['haks'] and isinstance(base.get('module'),dict),
            'base needs the fixture module and its HAKs')
    if 'actorIdentity' in base:_identity(base['actorIdentity'],'base actorIdentity')
    names=[]
    for item in base['haks']+[base['module']]:
        require(isinstance(item,dict) and isinstance(item.get('path'),str) and isinstance(item.get('sha256'),str)
                and re.fullmatch(r'[0-9a-f]{64}',item['sha256']),'Base inputs must be sha256 pins')
    for item in base['haks']:
        path=Path(item['path']);require(path.suffix.lower()=='.hak' and RESREF.fullmatch(path.stem),'Base HAK names must be resrefs')
        names.append(path.stem)
    require(len(set(names))==len(names),'Base HAK names repeat')
    require(spec['hak'] not in names,'Trial HAK name collides with a base HAK')
    require(Path(base['module']['path']).suffix.lower()=='.mod','Base module must be a .mod')
    heads=spec['heads']
    require(isinstance(heads,list) and heads,'At least one head required')
    ids=set();models=set()
    for head in heads:
        require(isinstance(head,dict),'Each head must be an object')
        require(isinstance(head.get('id'),str) and NAME.fullmatch(head['id']) and head['id'] not in ids,'Each head needs a unique plain id')
        ids.add(head['id'])
        match=SLOT.fullmatch(str(head.get('model','')))
        require(match is not None and match[1] in families,head['id']+': model must be '+' or '.join(f+'_headNNN' for f in families))
        slot=int(match[2]);require(model_name(match[1],slot)==head['model'] and head['model'] not in models,head['id']+': head slot repeats or is out of range')
        models.add(head['model'])
        require(sum(key in head for key in ('native','resources','fromBase'))==1 and head.get('fromBase',True) is True,head['id']+': give exactly one of native, resources or fromBase: true')
        if 'fromBase' in head:pass
        elif 'resources' in head:
            require(isinstance(head['resources'],list) and head['resources'] and all(isinstance(p,str) for p in head['resources']),
                    head['id']+': resources must list files')
            require(isinstance(head.get('ascii',''),str),head['id']+': ascii must be the ASCII model path')
        else:require(isinstance(head['native'],str),head['id']+': native must be the native stage folder')
        if 'nativeReceiptSha256' in head:
            digest=head['nativeReceiptSha256']
            require('native' in head and isinstance(digest,str) and re.fullmatch(r'[0-9a-f]{64}',digest) is not None,
                    head['id']+': native receipt hash requires a native stage folder')
        _rows(head.get('skinRows'),head['id']+': skinRows');_rows(head.get('hairRows'),head['id']+': hairRows')
        _rows(head.get('tattoo1Row'),head['id']+': tattoo1Row',single=True);_rows(head.get('tattoo2Row'),head['id']+': tattoo2Row',single=True)
        for key in ('tattoo1Rows','tattoo2Rows'):
            if key in head:_rows(head[key],head['id']+': '+key)
        require(head.get('metalRow',0)==0,head['id']+': metal shows stock row 0 without armour; metalRow must be 0')
        helmets=head.get('helmets',[1,2])
        require(isinstance(helmets,list) and len(set(helmets))==len(helmets) and set(helmets)<={1,2},head['id']+': helmets must be drawn from 1 and 2')
        armour=head.get('armour',[])
        require(isinstance(armour,list) and len(set(armour))==len(armour) and all(isinstance(r,int) and 0<=r<=175 for r in armour),
                head['id']+': armour must list distinct leather1 rows 0-175')
        external=head.get('externalTextures',[])
        require(isinstance(external,list) and all(isinstance(n,str) and RESREF.fullmatch(n) for n in external),head['id']+': externalTextures must be resrefs')
    require(isinstance(spec.get('shared',[]),list) and all(isinstance(p,str) for p in spec.get('shared',[])),'shared must list files')
    require(spec.get('client') is None or isinstance(spec['client'],str),'client must be a path string')
    return {**spec,'shared':spec.get('shared',[]),
            'heads':[{**head,'slot':int(SLOT.fullmatch(head['model'])[2]),'gender':gender(SLOT.fullmatch(head['model'])[1]),'metalRow':0,'helmets':head.get('helmets',[1,2]),'armour':head.get('armour',[]),
                      'externalTextures':head.get('externalTextures',[])} for head in heads]}


def plan_actors(spec):
    """Actors per head: every skin x hair row pair, then each helmet, then each armour (stock chest armour on that leather1 row). The module keeps one NPC
    on the floor, always on the same spot: `row` is the head's index in spec order, `column` its case. Column 0 shows by default, `look N` swaps in the others."""
    actors=[]
    for row,head in enumerate(spec['heads']):
        cases=[(skin,hair,0,None) for skin in head['skinRows'] for hair in head['hairRows']]
        cases+=[(head['skinRows'][0],head['hairRows'][0],helmet,None) for helmet in head['helmets']]
        cases+=[(head['skinRows'][0],head['hairRows'][0],0,row) for row in head.get('armour',[])]
        cases=[(*case,head['tattoo1Row'],head['tattoo2Row']) for case in cases]
        for channel in ('tattoo1','tattoo2'):
            for choice in head.get(channel+'Rows',[]):
                if choice==head[channel+'Row']:continue
                cases.append((head['skinRows'][0],head['hairRows'][0],0,None,
                              choice if channel=='tattoo1' else head['tattoo1Row'],
                              choice if channel=='tattoo2' else head['tattoo2Row']))
        for column,(skin,hair,helmet,armour,tattoo1,tattoo2) in enumerate(cases):
            index=len(actors)
            actors.append({'tag':f'sr_h_actor{index}','headId':head['id'],'model':head['model'],'slot':head['slot'],'gender':head['gender'],
                           'skin':skin,'hair':hair,'tattoo1':tattoo1,'tattoo2':tattoo2,'metal':0,'helmet':helmet,'armour':armour,
                           'name':f"{head['id']} "+(f'helmet{helmet}' if helmet else f'armour leather1 {armour}' if armour is not None else f'skin{skin} hair{hair}'),
                           'row':row,'column':column,'x':ACTOR_X,'y':ACTOR_Y})
    return actors


def model_identity(data):
    """Internal model name of a binary (geometry header name at byte 20) or ASCII (newmodel) MDL."""
    if data[:4]==bytes(4):return data[20:84].split(bytes(1),1)[0].decode('ascii',errors='replace').lower()
    match=re.search(r'(?im)^\s*newmodel\s+(\S+)',data.decode('ascii',errors='replace'))
    return match[1].lower() if match else None


def texture_references(text):
    """Required (bitmap/textureN) and optional (materialname) names in an ASCII model."""
    required,optional=set(),set()
    for key,value in re.findall(r'(?im)^\s*(bitmap|texture\d|materialname)\s+(\S+)',text):
        value=value.lower()
        if value!='null':(optional if key.lower()=='materialname' else required).add(value)
    return required,optional


def head_resources(head):
    """Read one head's resources as (name, type, bytes) plus the ASCII model used for dependency checks, if any.
    A fromBase head has none: it shows the published bytes in a base HAK."""
    if 'fromBase' in head:return [],None,[]
    if 'native' in head:
        stage=Path(head['native']);receipt=stage/'native.json'
        pins=[]
        if 'nativeReceiptSha256' in head:
            receipt_pin=pin(receipt)
            require(head['nativeReceiptSha256']==receipt_pin['sha256'],head['id']+': selected native fit receipt changed')
            pins.append(receipt_pin)
        record=read(receipt)
        require(record.get('model')==head['model'],head['id']+': native stage builds '+str(record.get('model')))
        require(head.get('nativeMaterial')==record.get('nativeMaterial'),head['id']+': native material policy differs from the trial spec')
        hak=stage/(head['model']+'.hak')
        require(hak.is_file() and sha(hak)==record['hak']['sha256'],head['id']+': native HAK differs from native.json')
        found=entries(hak);hashes=payload(hak)
        for key,kind in (('mdl',TYPES['mdl']),('plt',TYPES['plt'])):
            if key in record:require(hashes.get((head['model'],kind))==record[key]['sha256'],head['id']+': native '+key+' pin differs from its HAK')
        ascii_model=stage/'converted'/'ascii'/(head['model']+'.mdl')
        return found,(ascii_model if ascii_model.is_file() else None),[*pins,pin(hak)]
    found=[];pins=[]
    for item in head['resources']:
        path=Path(item);require(path.is_file(),head['id']+': resource missing: '+item)
        require(path.suffix[1:].lower() in TYPES and RESREF.fullmatch(path.stem),head['id']+': unsupported resource '+path.name)
        found.append((path.stem,TYPES[path.suffix[1:].lower()],path.read_bytes()));pins.append(pin(path))
    ascii_model=head.get('ascii')
    return found,(Path(ascii_model) if ascii_model else None),pins


def plan_hak(heads,shared,base):
    """Merge head and shared resources, refusing collisions; returns (name, type, bytes) in head then archive order.

    heads: [(head, [(name,type,bytes)], ascii_text_or_None)]; shared: [(name,type,bytes)];
    base: {hak name: {(name,type): sha256}} for every lower-priority HAK the module also loads."""
    owners={};merged={}
    def family(kind):return 'texture' if kind in TEXTURES else kind
    def add(name,kind,data,owner,*,owned_prefix=None):
        require(RESREF.fullmatch(name),owner+': resource name is not a resref: '+name)
        if owned_prefix:require(name.startswith(owned_prefix),owner+': '+name+'.'+EXTENSIONS[kind]+' is not named for its head model')
        for hak,rows in base.items():
            clash=[f'{n}.{EXTENSIONS.get(k,k)}' for n,k in rows if n==name and family(k)==family(kind)]
            require(not clash,f'{owner}: {name}.{EXTENSIONS[kind]} would shadow {", ".join(clash)} in base HAK {hak}')
        key=(name,family(kind))
        if key in owners:
            other,other_kind=owners[key]
            same=other_kind==kind and merged[(name,kind)]==data and owner=='shared' and other=='shared'
            require(same,f'Resource collision: {name}.{EXTENSIONS[kind]} from {owner} and {name}.{EXTENSIONS[other_kind]} from {other}')
            return
        owners[key]=(owner,kind);merged[(name,kind)]=data
    for head,resources,_ in heads:
        if 'fromBase' in head:
            require(all(any((head['model'],TYPES[key]) in rows for rows in base.values()) for key in ('mdl','plt')),head['id']+': fromBase, but no base HAK holds '+head['model'])
            continue
        models=[data for name,kind,data in resources if (name,kind)==(head['model'],TYPES['mdl'])]
        require(models,head['id']+': no '+head['model']+'.mdl')
        require(model_identity(models[0])==head['model'],head['id']+': '+head['model']+'.mdl is internally named '+str(model_identity(models[0])))
        for name,kind,data in resources:add(name,kind,data,head['id'],owned_prefix=head['model'])
    for name,kind,data in shared:add(name,kind,data,'shared')
    available={n for n,k in merged if k in TEXTURES}|{n for rows in base.values() for n,k in rows if k in TEXTURES}
    materials={n for n,k in merged if k==TYPES['mtr']}|{n for rows in base.values() for n,k in rows if k==TYPES['mtr']}
    dependencies={}
    for head,_,text in heads:
        if text is None:dependencies[head['id']]={'checked':False};continue
        required,optional=texture_references(text)
        missing=sorted(required-available-set(head['externalTextures']))
        require(not missing,head['id']+': model textures not packaged or declared external: '+', '.join(missing))
        dependencies[head['id']]={'checked':True,'textures':sorted(required),'external':sorted(required&set(head['externalTextures'])),
                                  'materials':sorted(optional&materials),'materialFallbackToBitmap':sorted(optional-materials)}
    for (name,kind),data in merged.items():
        if kind==TYPES['mtr']:
            for texture in re.findall(r'(?m)^texture\d+\s+(\S+)',data.decode('ascii',errors='replace')):
                require(texture.lower() in available,f'{name}.mtr texture not packaged: {texture}')
    return [(name,kind,data) for (name,kind),data in merged.items()],dependencies


def launch_scripts(module,client=None):
    """Launch.cmd/Launch.ps1 for an isolated user directory, matching the troll-male-01 client view."""
    default=("'"+client.replace("'","''")+"'") if client else "''"
    ps1=f'''param([string]$Client = {default})
$ErrorActionPreference = 'Stop'
# Python can carry PowerShell 7's PSModulePath into Windows PowerShell 5.
# Load this host's own hash functions before verifying any runtime file.
if ($PSVersionTable.PSVersion.Major -lt 6) {{
  Import-Module (Join-Path $PSHOME 'Modules/Microsoft.PowerShell.Utility/Microsoft.PowerShell.Utility.psd1') -Force -ErrorAction Stop
}}
$Root = $PSScriptRoot
$UserDir = Join-Path $Root 'userdir'
if (!$Client -or !(Test-Path -LiteralPath $Client -PathType Leaf)) {{ throw 'Supply -Client with the path to your installed NWN:EE nwmain.exe.' }}
$Manifest = Get-Content -LiteralPath (Join-Path $Root 'runtime-manifest.json') -Raw | ConvertFrom-Json
foreach ($File in $Manifest.files) {{
  $Path = Join-Path $Root $File.relativePath
  if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $File.sha256) {{ throw "Runtime hash mismatch: $($File.relativePath)" }}
}}
# Two games on one user folder overwrite each other's log and settings.
$Here = @(Get-CimInstance Win32_Process -Filter "Name='nwmain.exe'" | Where-Object {{ $_.CommandLine -and $_.CommandLine.IndexOf($UserDir, [StringComparison]::OrdinalIgnoreCase) -ge 0 }})
if ($Here.Count -ne 0) {{ throw 'A client already runs on this folder; close it first.' }}
$Lines = @('[Alias]', "hd0=$UserDir")
foreach ($Name in @('hak','modules','override','logs','currentgame','temp','localvault','database')) {{
  $Dir = Join-Path $UserDir $Name
  New-Item -ItemType Directory -Path $Dir -Force | Out-Null
  $Lines += "$Name=$Dir"
}}
$Lines += @('[Game Options]', 'cliententirelog=1')
Set-Content -LiteralPath (Join-Path $UserDir 'nwn.ini') -Value $Lines -Encoding ASCII
Start-Process -FilePath $Client -WorkingDirectory (Split-Path -Parent $Client) -ArgumentList @('-userdirectory', ('"' + $UserDir + '"'), '+TestNewModule', '{module}')
'''
    return '@powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Launch.ps1" %*\r\n',ps1.replace('\n','\r\n')


SWEEP_SECONDS=2.0
ROW_LIBRARY='''void HeadSpawn(string res,int row){
  object area=GetObjectByTag("sr_h_floor");
  object o=CreateObject(OBJECT_TYPE_CREATURE,res,Location(area,Vector(ACTOR_X,ACTOR_Y,0.0),90.0));
  ApplyEffectToObject(DURATION_TYPE_PERMANENT,SupernaturalEffect(EffectCutsceneGhost()),o);  // the inspection camera puts the player on this spot
  SetLocalInt(o,"HEAD_ROW",row+1);}
void HeadClear(){
  object area=GetObjectByTag("sr_h_floor");object o=GetFirstObjectInArea(area);
  while(GetIsObjectValid(o)){
    if(GetLocalInt(o,"HEAD_ROW")>0){
      if(GetIsDead(o)) ApplyEffectToObject(DURATION_TYPE_INSTANT,EffectResurrection(),o);
      AssignCommand(o,SetIsDestroyable(TRUE,FALSE,FALSE));DestroyObject(o,0.2);}
    o=GetNextObjectInArea(area);}}
'''
# Inspection camera: the camera orbits the player, so the player is hidden, ghosted and jumped onto the chosen actor
# (actors face north), then the camera snaps to a fixed compass view at the head's height and is locked against
# stray turn/tilt/zoom/scroll input until `free`. Each placement logs HEAD_INSPECT with the player-actor offset.
ROW_INSPECT='''float HeadView(string v){
  if(v=="front") return 270.0; if(v=="back") return 90.0; if(v=="right") return 180.0; if(v=="left") return 0.0;
  if(v=="three") return 225.0; if(v=="threeleft") return 315.0; if(v=="backright") return 135.0; if(v=="backleft") return 45.0; return -1.0;}
int HeadHide(object p){
  if(GetLocalInt(p,"HEAD_HIDDEN")) return FALSE;
  effect e=TagEffect(SupernaturalEffect(EffectLinkEffects(EffectVisualEffect(VFX_DUR_CUTSCENE_INVISIBILITY),EffectCutsceneGhost())),"HEAD_INSPECT");
  ApplyEffectToObject(DURATION_TYPE_PERMANENT,e,p);SetLocalInt(p,"HEAD_HIDDEN",1);return TRUE;}
void HeadJump(object p,object a){
  AssignCommand(p,ClearAllActions(TRUE));AssignCommand(p,JumpToLocation(Location(GetArea(a),GetPosition(a),GetFacing(a))));}
void HeadCameraSet(object p,object a,string v,float h,float d){
  SetCameraMode(p,CAMERA_MODE_TOP_DOWN);SetCameraLimits(p,1.0,89.0,0.5,25.0);SetCameraHeight(p,h);
  SetCameraFlags(p,CAMERA_FLAG_DISABLE_COLLISION|CAMERA_FLAG_DISABLE_SCROLL|CAMERA_FLAG_DISABLE_TURN|CAMERA_FLAG_DISABLE_TILT|CAMERA_FLAG_DISABLE_ZOOM);
  AssignCommand(p,SetCameraFacing(HeadView(v),d,INSPECT_PITCH,CAMERA_TRANSITION_TYPE_SNAP));
  WriteTimestampedLogEntry("HEAD_INSPECT actor="+GetTag(a)+" view="+v+" height="+FloatToString(h,0,2)+" distance="+FloatToString(d,0,2)
    +" offset="+FloatToString(GetDistanceBetween(p,a),0,3));}
void HeadCamera(object p){
  object m=GetModule();string v=GetLocalString(m,"HEAD_VIEW");if(v=="") return;
  int row=GetLocalInt(m,"HEAD_ROW_SHOWN");int col=GetLocalInt(m,"HEAD_COLUMN");object a=GetObjectByTag(HeadActor(row,col));
  if(!GetIsObjectValid(a)){SendMessageToPC(p,"Head "+IntToString(row+1)+" has no actor "+IntToString(col+1));return;}
  float h=GetLocalFloat(m,"HEAD_HEIGHT");if(h<=0.0) h=HeadHeight(row);
  float d=GetLocalFloat(m,"HEAD_DISTANCE");if(d<=0.0) d=INSPECT_DISTANCE;
  // Both the player and the actors carry cutscene ghost, or the jump lands beside the actor; a fresh ghost gets 0.3 s to land first.
  // The client drops the first placement after hiding (camera stayed at the chase view), so a fresh hide places it twice.
  float wait=0.0;if(HeadHide(p)) wait=0.3;
  DelayCommand(wait,HeadJump(p,a));DelayCommand(wait+0.8,HeadCameraSet(p,a,v,h,d));
  if(wait>0.0) DelayCommand(wait+1.8,HeadCameraSet(p,a,v,h,d));}
void HeadFree(object p){
  DeleteLocalString(GetModule(),"HEAD_VIEW");
  effect e=GetFirstEffect(p);
  while(GetIsEffectValid(e)){if(GetEffectTag(e)=="HEAD_INSPECT") RemoveEffect(p,e);e=GetNextEffect(p);}
  DeleteLocalInt(p,"HEAD_HIDDEN");SetCameraFlags(p,0);SetCameraLimits(p);SetCameraHeight(p,0.0);
  WriteTimestampedLogEntry("HEAD_INSPECT free");}
void HeadAnimate(int row){
  object area=GetObjectByTag("sr_h_floor");object o=GetFirstObjectInArea(area);
  while(GetIsObjectValid(o)){
    if(GetLocalInt(o,"HEAD_ROW")==row+1){
      WriteTimestampedLogEntry("HEAD_MOTION actor="+GetTag(o)+" sequence=talk-look");
      AssignCommand(o,ClearAllActions());AssignCommand(o,ActionPlayAnimation(ANIMATION_LOOPING_TALK_FORCEFUL,1.0,3.0));
      AssignCommand(o,ActionPlayAnimation(ANIMATION_LOOPING_LOOK_FAR,1.0,2.0));AssignCommand(o,ActionDoCommand(SetFacing(90.0)));}
    o=GetNextObjectInArea(area);}}
'''
ROW_SHOW='''void HeadPut(int row,int col){
  int request=GetLocalInt(GetModule(),"HEAD_REQUEST")+1;SetLocalInt(GetModule(),"HEAD_REQUEST",request);
  HeadClear();SetLocalInt(GetModule(),"HEAD_ROW_SHOWN",row);SetLocalInt(GetModule(),"HEAD_COLUMN",col);DelayCommand(0.5,HeadSpawnActor(row,col,request));
  WriteTimestampedLogEntry("HEAD_FIXTURE_ROW shown="+IntToString(row)+" head="+HeadName(row)+" look="+IntToString(col+1));
  object p=GetFirstPC();
  while(GetIsObjectValid(p)){
    SendMessageToPC(p,"Head "+IntToString(row+1)+"/"+IntToString(HEAD_ROWS)+": "+HeadName(row)+"   (chat: next, prev, head N, look N, sweep; front, left, right, back, three, threeleft, backright, backleft, dist X, height X, anim, free)");
    if(GetLocalString(GetModule(),"HEAD_VIEW")!="") DelayCommand(1.2,HeadCamera(p));
    p=GetNextPC();}}
void HeadShow(int row){HeadPut(((row%HEAD_ROWS)+HEAD_ROWS)%HEAD_ROWS,0);}
void HeadSweep(){
  int r;for(r=0;r<HEAD_ROWS;r++) DelayCommand(IntToFloat(r)*SWEEP,HeadShow(r));
  DelayCommand(IntToFloat(HEAD_ROWS)*SWEEP,HeadShow(0));}
'''
ROW_ENTER='''void main(){object p=GetEnteringObject();if(!GetIsPC(p))return;
  SetLocalInt(GetModule(),"HEAD_TEST_STARTED",1);
  SendMessageToPC(p,"Head trial: one NPC on the floor at a time. A start-up sweep shows each head for "+FloatToString(SWEEP,0,0)+" s (it logs every slot), then head 1 stays. Chat: next, prev, head N, look N, sweep.");
  WriteTimestampedLogEntry("HEAD_FIXTURE_CLIENT_ENTER");
  if(!GetLocalInt(GetModule(),"HEAD_SWEPT")){SetLocalInt(GetModule(),"HEAD_SWEPT",1);AssignCommand(GetModule(),HeadSweep());}}
'''
ROW_CHAT='''void main(){
  string m=GetStringLowerCase(GetPCChatMessage());int row=GetLocalInt(GetModule(),"HEAD_ROW_SHOWN");int handled=TRUE;
  object p=GetPCChatSpeaker();object mod=GetModule();
  if(m=="next") HeadShow(row+1);
  else if(m=="prev") HeadShow(row-1);
  else if(m=="sweep") HeadSweep();
  else if(GetStringLeft(m,5)=="head "){int n=StringToInt(GetStringRight(m,GetStringLength(m)-5));
    if(n>=1 && n<=HEAD_ROWS) HeadShow(n-1); else handled=FALSE;}
  else if(HeadView(m)>=0.0){SetLocalString(mod,"HEAD_VIEW",m);HeadCamera(p);}
  else if(GetStringLeft(m,5)=="look "){int n=StringToInt(GetStringRight(m,GetStringLength(m)-5));
    if(HeadActor(row,n-1)!="") HeadPut(row,n-1); else handled=FALSE;}
  else if(GetStringLeft(m,5)=="dist "){float d=StringToFloat(GetStringRight(m,GetStringLength(m)-5));
    if(d>=0.5 && d<=25.0){SetLocalFloat(mod,"HEAD_DISTANCE",d);HeadCamera(p);} else handled=FALSE;}
  else if(GetStringLeft(m,7)=="height "){float h=StringToFloat(GetStringRight(m,GetStringLength(m)-7));
    if(h>=0.0 && h<=6.0){SetLocalFloat(mod,"HEAD_HEIGHT",h);HeadCamera(p);} else handled=FALSE;}
  else if(m=="anim") HeadAnimate(row);
  else if(m=="free") HeadFree(p);
  else handled=FALSE;
  if(handled) SetPCChatMessage("");}
'''


def _nss(text):
    require('"' not in text and '\\' not in text,'Script strings must be plain');return text


def row_scripts(spec,actors,sweep=SWEEP_SECONDS):
    """Module enter + player-chat scripts that keep one NPC on the floor: a start-up sweep spawns each head's first
    actor for `sweep` seconds (each spawn logs HEAD_FIXTURE_SLOT/COLORS), then head 1 stays; chat next/prev/head N/sweep
    cycles and look N swaps in that head's Nth actor. Actors spawn from per-actor blueprints (resref = tag)."""
    rows=len(spec['heads']);require(rows>=1 and 1<=sweep<=60,'Row sweep needs heads and 1-60 s per head')
    for index,head in enumerate(spec['heads']):require(any(a['row']==index for a in actors),head['id']+': no actors in its row')
    # Only the newest show or look spawns, so quick commands (even the same look twice) still leave one NPC.
    spawn=['void HeadSpawnActor(int row,int col,int request){','  if(GetLocalInt(GetModule(),"HEAD_REQUEST")==request) HeadSpawn(HeadActor(row,col),row);}']
    names=['string HeadName(int row){']+[f'  if(row=={i}) return "{_nss(h["id"])} ({_nss(h["model"])})";' for i,h in enumerate(spec['heads'])]+['  return "";}']
    inspect=spec.get('inspect',{});heights=inspect.get('height',{})
    columns=['string HeadActor(int row,int col){']+[f'  if(row=={i} && col=={c}) return "{_nss(actor["tag"])}";'
             for i in range(rows) for c,actor in enumerate([a for a in actors if a['row']==i])]+['  return "";}']
    height=['float HeadHeight(int row){']+[f'  if(row=={i}) return {heights.get(h["model"][:4],INSPECT_HEIGHT):.3f};' for i,h in enumerate(spec['heads'])]+[f'  return {INSPECT_HEIGHT:.3f};}}']
    library=(f'const int HEAD_ROWS={rows};\nconst float SWEEP={sweep:.1f};\nconst float INSPECT_DISTANCE={inspect.get("distance",INSPECT_DISTANCE):.2f};\n'
             f'const float INSPECT_PITCH={INSPECT_PITCH:.1f};\nconst float ACTOR_X={ACTOR_X:.2f};\nconst float ACTOR_Y={ACTOR_Y:.2f};\n'+ROW_LIBRARY+'\n'.join(names+columns+height+spawn)+'\n'+ROW_INSPECT+ROW_SHOW)
    enter=ROW_ENTER
    if spec.get('inspectionTour') is True:
        # Reuse the same camera, spawn and animation paths as manual inspection.
        tour=['void HeadInspectView(string v){SetLocalString(GetModule(),"HEAD_VIEW",v);HeadCamera(GetFirstPC());}',
              'void HeadTourDistance(float d){SetLocalFloat(GetModule(),"HEAD_DISTANCE",d);HeadCamera(GetFirstPC());}',
              'void HeadTourPose(string v,float d){SetLocalString(GetModule(),"HEAD_VIEW",v);HeadTourDistance(d);}',
              'void HeadTourLook(int row,int col){SetLocalFloat(GetModule(),"HEAD_DISTANCE",INSPECT_DISTANCE);HeadPut(row,col);}',
              'void HeadTour(){']
        compact = spec.get('captureCoverageRequired') is True and rows <= 5 and sweep == SWEEP_SECONDS
        delay=rows*sweep+2 if compact else rows*sweep+8
        for row in range(rows):
            # The startup sweep has already returned to row zero by this point.
            if not compact or row!=0:
                tour.append(f'  DelayCommand({delay:.1f},HeadShow({row}));')
            if compact:
                if row!=0:delay+=2
                for view in ('three','threeleft','backright','backleft'):
                    tour.append(f'  DelayCommand({delay:.1f},HeadTourPose("{view}",INSPECT_DISTANCE));')
                    # The first placement runs twice after hiding the player. Leave
                    # room for the camera to settle and for the first capture to initialize.
                    delay+=7.5 if row==0 and view=='three' else 2.5
                tour.append(f'  DelayCommand({delay:.1f},HeadTourPose("front",INSPECT_DISTANCE*4.0));')
                tour.append(f'  DelayCommand({delay+3:.1f},HeadTourDistance(INSPECT_DISTANCE*1.75));')
                tour.append(f'  DelayCommand({delay+5:.1f},HeadAnimate({row}));')
                alternate = any(actor['row']==row and actor['column']==1 for actor in actors)
                tour.append(f'  DelayCommand({delay+10:.1f},HeadTourLook({row},{int(alternate)}));')
                delay+=14
                continue
            delay+=4
            for view in ('front','three','threeleft','backright','backleft','front'):
                tour.append(f'  DelayCommand({delay:.1f},HeadInspectView("{view}"));')
                delay+=8
            # Show the silhouette on the body at play distance before the closer motion check.
            tour.append(f'  DelayCommand({delay:.1f},HeadTourDistance(INSPECT_DISTANCE*4.0));')
            delay+=8
            # A talk/look lean can bring the chin below the close portrait frame.
            tour.append(f'  DelayCommand({delay:.1f},HeadTourDistance(INSPECT_DISTANCE*1.75));')
            delay+=3
            tour.append(f'  DelayCommand({delay:.1f},HeadAnimate({row}));')
            delay+=6
            tour.append(f'  DelayCommand({delay:.1f},HeadTourDistance(INSPECT_DISTANCE));')
            delay+=3
            if any(actor['row']==row and actor['column']==1 for actor in actors):
                tour.append(f'  DelayCommand({delay:.1f},HeadPut({row},1));')
                delay+=8
            tour.append(f'  DelayCommand({delay:.1f},HeadPut({row},0));')
            delay+=8
        library+='\n'.join(tour+['}'])+'\n'
        enter=enter.replace('AssignCommand(GetModule(),HeadSweep());','AssignCommand(GetModule(),HeadSweep());AssignCommand(GetModule(),HeadTour());')
    return {'sr_h_enter':library+enter,'sr_h_chat':library+ROW_CHAT}


def blueprint(creature, motion=False):
    """Per-actor creature blueprint (UTC) from its fixture instance: the same fields without placement. By default trial
    actors stand still for head inspection: no heartbeat animation cycle (the fixture's walk/cast/attack loop) and plot, so a
    stray click cannot start combat. With `motion` (spec "motion": true) they keep the fixture's heartbeat cycle and death
    with a 10 s revive, for idle-and-motion client checks. The spawn script, which logs HEAD_FIXTURE_SLOT/COLORS, stays."""
    item={k:v for k,v in creature.items() if k not in ('__struct_id','XPosition','YPosition','ZPosition','XOrientation','YOrientation')}
    if not motion:item.update(ScriptHeartbeat=field('resref',''),Plot=field('byte',1))
    return {'__data_type':'UTC ','__struct_id':-1,**item}


def readme(spec,actors,hak_order):
    lines=[f"# {spec['trial']} client view (trial)",'',
           f"Run `Launch.cmd` (or `Launch.ps1 -Client <nwmain.exe>`). It opens an isolated user directory straight into the "
           f"`{spec['module']}` test module. HAK order (first wins): {', '.join('`'+n+'`' for n in hak_order)}.",'',
           f"One NPC stands on the floor at a time. On entry a sweep shows each head's first look for {SWEEP_SECONDS:.0f} s (every spawn is logged "
           "for verification), then head 1 stays. Type in chat: `next`, `prev`, `head N` (the Head row column) or `sweep`. "
           "`look N` swaps in that head's Nth look (the Look column): other colours, helmets and armour.",'',
           "Inspection camera: `front`, `left`, `right`, `back`, or a three-quarter view (`three` front right, `threeleft` front left, `backright`, `backleft`; sides are the actor's) hides and "
           "ghosts the player on the shown head's actor and locks the camera on that view at head height; it stays on that view "
           "through `next`/`prev`/`head N`/`look N`. `dist X` and `height X` (metres) adjust "
           "the framing, `anim` plays a short talk and look cycle, and `free` gives the camera back. Each placement logs HEAD_INSPECT.",'',
           '| Head row | Look | Actor | Head | Slot | Skin | Hair | Tattoo1 | Tattoo2 | Helmet |','|---|---|---|---|---|---|---|---|---|---|']
    lines+=[f"| {a['row']+1} | {a['column']+1} | {a['tag']} | {a['headId']} | {a['model']} | {a['skin']} | {a['hair']} | {a['tattoo1']} | {a['tattoo2']} | {a['helmet'] or (f"armour (leather1 {a['armour']})" if a['armour'] is not None else '-')} |" for a in actors]
    lines+=['','PLT channels: 0 skin, 1 hair, 2 metal, 8 tattoo1, 9 tattoo2. Metal shows stock row 0 when no armour is worn. '
            +('The inspection tour shows each actor at gameplay distance, moves in for the talk/look animation, then restores the close portrait camera.' if spec.get('inspectionTour')
              else 'Actors run the fixture walk/cast/attack/death cycle and revive 10 s after death (spec motion).' if spec.get('motion')
              else 'Actors stand still in idle for inspection (no heartbeat animation cycle) and are plot, so they cannot be attacked.'),'',
            "Before recording the tour, bring the game to the foreground and park the pointer clear of the actor. Inspect the first saved portrait for an unobstructed face, neutral lighting and both horns when present. Check the saved gallery again before signing the client review. A matching camera log can accompany an obscured frame.",'',
            "After a run, check spawns with `verify_head_trial.py --manifest runtime-manifest.json`; it requires each head's first look. Not client-validated or production-accepted.",'']
    return '\n'.join(lines)



def stock_material_inputs(spec):
    wanted = {head['nativeMaterial']['material']:head['nativeMaterial']['expectedStockSha256']
              for head in spec['heads'] if head.get('nativeMaterial',{}).get('applied')}
    proof_pin = spec.get('stockMaterialCheck')
    require(not wanted or proof_pin is not None, 'Stock head materials need a current trial check')
    if proof_pin is None:
        return []
    verify_pins([proof_pin]);proof=read(proof_pin['path'])
    require(proof.get('kind')=='headbatch-stock-material-check-v1' and proof.get('passed') is True
            and proof.get('expected')==wanted and proof.get('baseHaks')==spec['base']['haks']
            and Path(proof.get('gameRoot','')).resolve()==Path(spec['gameRoot']).resolve(),
            'Stock material check belongs to different trial inputs')
    payloads = [row['payload'] for row in proof['materials'].values()]
    require(set(proof['materials'])==set(wanted) and all(
        row['payload']['sha256']==wanted[name] for name,row in proof['materials'].items()),
        'Stock material check omitted or changed a material')
    pins = [proof_pin,*proof['inputs'],*payloads];verify_pins(pins)
    return [Path(row['path']) for row in pins]

def input_paths(spec_path):
    """Every file build() reads, for the guarded launcher's frozen input list: the spec, base HAKs and module, each head's
    native.json, HAK and ASCII model (or its declared resources and ASCII), and shared resources."""
    spec=validate_spec(read(spec_path));paths=[Path(spec_path),*stock_material_inputs(spec)]
    paths+=[Path(item['path']) for item in spec['base']['haks']+[spec['base']['module']]]
    for head in spec['heads']:
        if 'native' in head:
            stage=Path(head['native']);paths+=[stage/'native.json',stage/(head['model']+'.hak')]
            ascii_model=stage/'converted'/'ascii'/(head['model']+'.mdl')
            if ascii_model.is_file():paths.append(ascii_model)
        elif 'resources' in head:
            paths+=[Path(item) for item in head['resources']]
            if head.get('ascii'):paths.append(Path(head['ascii']))
    paths+=[Path(item) for item in spec['shared']]
    return list(dict.fromkeys(str(path.resolve()) for path in paths))


def build(spec_path,output):
    spec=validate_spec(read(spec_path));output=Path(output)
    stock_material_inputs(spec)
    require(not output.exists(),'Fresh trial output folder required')
    base_haks=spec['base']['haks'];base_module=spec['base']['module']
    for item in base_haks+[base_module]:
        require(sha(item['path'])==item['sha256'],'Base input changed: '+item['path'])
    base={Path(item['path']).stem:payload(item['path']) for item in base_haks}
    heads=[];consumed=[]
    for head in spec['heads']:
        resources,ascii_model,pins=head_resources(head);consumed+=pins
        if ascii_model is not None:consumed.append(pin(ascii_model))
        heads.append((head,resources,ascii_model.read_text(encoding='ascii',errors='replace') if ascii_model else None))
    shared=[]
    for item in spec['shared']:
        path=Path(item);require(path.suffix[1:].lower() in TYPES,'Unsupported shared resource '+path.name)
        shared.append((path.stem,TYPES[path.suffix[1:].lower()],path.read_bytes()));consumed.append(pin(path))
    planned,dependencies=plan_hak(heads,shared,base)
    require(planned,'The trial HAK would be empty, and the client refuses to load one: add a shared resource')
    user=output/'userdir';work=output/'work';stage=work/'module'
    for folder in (user/'hak',user/'modules',user/'override',stage):folder.mkdir(parents=True)
    trial_hak=user/'hak'/(spec['hak']+'.hak');write_hak(trial_hak,planned)
    expected={(name,kind):hashlib.sha256(data).hexdigest() for name,kind,data in planned}
    require(payload(trial_hak)==expected,'Trial HAK payload differs from its plan')
    for item in base_haks:
        destination=user/'hak'/Path(item['path']).name;shutil.copyfile(item['path'],destination)
        require(sha(destination)==item['sha256'],'Base HAK copy differs: '+destination.name)
    binaries={}  # each resolve hashes and registers the tool, so once per build
    def run(name,arguments):
        if name not in binaries:binaries[name]=str(tool(name))
        result=subprocess.run([binaries[name],*map(str,arguments)],capture_output=True)
        if result.returncode:
            raise ValueError(name+' failed: '+result.stderr.decode('utf-8',errors='replace')+' '+result.stdout.decode('utf-8',errors='replace'))
    def gff(name,document):
        path=work/(name+'.json');write_fresh(path,document);run('nwn_gff',['-i',path,'-o',stage/name])
    # The base fixture module supplies the actor template (stock merchant with the protected body identity) and helmet items.
    # A base built for another body declares that body as actorIdentity; the trial actors then take the spec identity.
    base_resources={(name,kind):data for name,kind,data in entries(base_module['path'],signature=b'MOD V1.0')}
    git=base_resources.get(('sr_h_floor',MODULE_TYPES['git']));require(git is not None,'Base module has no fixture GIT')
    (work/'base.git').write_bytes(git);run('nwn_gff',['-i',work/'base.git','-o',work/'base.git.json'])
    creatures=[c for c in read(work/'base.git.json')['Creature List']['value'] if c['Tag']['value'].startswith('sr_h_actor')]
    require(creatures,'Base module has no fixture actors')
    identity=spec['identity'];template_identity=spec['base'].get('actorIdentity',identity);sex=gender(prefixes(spec)[0])  # the motion target
    for creature in creatures:
        scale=[v['Value']['value'] for v in creature['VarTable']['value'] if v['Name']['value']=='BODY_VISUAL_SCALE']
        require(creature['Appearance_Type']['value']==template_identity['appearanceRow'] and creature['Race']['value']==template_identity['raceId']
                and len(scale)==1 and abs(scale[0]-template_identity['visualScale'])<1e-6,'Base fixture actors use another body identity')
    for helmet in sorted({h for head in spec['heads'] for h in head['helmets']}):
        data=base_resources.get((f'sr_h_helm{helmet}',MODULE_TYPES['uti']));require(data is not None,f'Base module lacks sr_h_helm{helmet}.uti')
        (stage/f'sr_h_helm{helmet}.uti').write_bytes(data)
    actors=plan_actors(spec)
    def creature(actor):
        return fixture.make_creature(creatures[0],actor['tag'],actor['name'],actor['x'],actor['y'],actor['slot'],actor['skin'],actor['hair'],
            identity['appearanceRow'],identity['raceId'],identity['visualScale'],actor['helmet'],tattoo=(actor['tattoo1'],actor['tattoo2']),gender=actor['gender'],armour=actor['armour'])
    hak_order=[spec['hak']]+[Path(item['path']).stem for item in base_haks]
    for actor in actors:gff(actor['tag']+'.utc',blueprint(creature(actor),spec.get('motion',False) and not spec.get('inspectionTour')))
    # Only the motion cycle casts at and attacks head_target; a still trial keeps the floor to its one NPC.
    target=[fixture.target_creature(creatures[0],identity['appearanceRow'],identity['raceId'],identity['visualScale'],40,MOTION_TARGET_Y,gender=sex)]
    documents=fixture.module_documents(target if spec.get('motion') and not spec.get('inspectionTour') else [],hak_order,spec['lighting'],
        name='SRN head trial '+spec['trial'],description='Trial heads: '+', '.join(h['model'] for h in spec['heads'])+'. Client acceptance pending.',
        events={'Mod_OnPlrChat':'sr_h_chat'})
    for name,document in documents.items():gff(name,document)
    for name,text in {**fixture.module_scripts(tattoo=True,armour=any(a['armour'] is not None for a in actors)),**row_scripts(spec,actors)}.items():
        path=stage/(name+'.nss');path.write_text(text,encoding='ascii')
        run('nwn_script_comp',['--root',spec['gameRoot'],'--userdirectory',user,'--no-ovr',path])
        require(path.with_suffix('.ncs').is_file(),'Script compiler produced no bytecode')
    module=user/'modules'/(spec['module']+'.mod');run('nwn_erf',['-c','-f',module,'-e','MOD',stage])
    cmd,ps1=launch_scripts(spec['module'],spec.get('client'))
    (output/'Launch.cmd').write_bytes(cmd.encode('ascii'));(output/'Launch.ps1').write_bytes(ps1.encode('utf-8'))
    (output/'README.md').write_text(readme(spec,actors,hak_order),encoding='utf-8')
    for item in base_haks+[base_module]+consumed:require(sha(item['path'])==item['sha256'],'Input changed during build: '+item['path'])
    files=[{'relativePath':f'userdir/hak/{name}.hak','sha256':sha(user/'hak'/(name+'.hak'))} for name in hak_order]
    files.append({'relativePath':f"userdir/modules/{spec['module']}.mod",'sha256':sha(module)})
    write_fresh(output/'runtime-manifest.json',{'kind':MANIFEST_KIND,'trial':spec['trial'],'hak':spec['hak'],'module':spec['module'],
        'hakOrder':hak_order,'files':files,'spec':pin(spec_path),'base':{'haks':base_haks,'module':base_module},'inputs':consumed,
        'heads':[{'id':h['id'],'model':h['model'],'slot':h['slot'],'resources':sorted(f'{n}.{EXTENSIONS[k]}' for n,k,_ in r),
                  'dependencies':dependencies[h['id']]} for h,r,_ in heads],
        'trialHakResources':[{'name':f'{n}.{EXTENSIONS[k]}','sha256':expected[(n,k)]} for n,k,_ in planned],
        'identity':identity,'actorIdentity':template_identity,'gender':sex,'prefix':spec['prefix'],'lighting':spec['lighting'],'actors':[{k:v for k,v in a.items() if k not in ('x','y','name')} for a in actors],
        'rows':[{'index':i,'headId':h['id'],'model':h['model'],'actors':[a['tag'] for a in actors if a['row']==i]} for i,h in enumerate(spec['heads'])],
        'rowSweepSeconds':SWEEP_SECONDS,'motion':spec.get('motion',False),
        'inspect':{'height':{p:spec.get('inspect',{}).get('height',{}).get(p,INSPECT_HEIGHT) for p in prefixes(spec)},
                   'distance':spec.get('inspect',{}).get('distance',INSPECT_DISTANCE),'pitch':INSPECT_PITCH},
        'captureCoverageRequired':spec.get('captureCoverageRequired',False),
        'ignoredActors':['head_target'],'colorsLogged':True,'clientObserved':False,'productionAccepted':False,
        'limitation':'Packaging and logged slots are not client or anatomy acceptance; review the heads in the client.'})
    return output/'runtime-manifest.json'


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--spec',type=Path,required=True);target=p.add_mutually_exclusive_group(required=True)
    target.add_argument('--output',type=Path);target.add_argument('--inputs',type=Path,help='write the consumed input paths (JSON) and exit')
    a=p.parse_args()
    if a.inputs:write_fresh(a.inputs,input_paths(a.spec));print(a.inputs)
    else:print(build(a.spec,a.output))
