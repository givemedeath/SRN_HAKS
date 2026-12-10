"""Weapon wave 8's four jointed weapons: how the published models were built from their approved generated shells.

    blender -b --python tools/itemkit/jointed_cut.py -- WORK         the cut parts, from CUTS
    python -m tools.itemkit.jointed_wave8 build WORK KEY...          pieces and atlas -> WORK/<key>.pkl, .png
    python -m tools.itemkit.jointed_wave8 model WORK ANIM WHIP KEY...  ASCII models and texture -> WORK/ascii, resources
    python -m tools.itemkit.jointed_wave8 package WORK NWN_ROOT KEY...  run folders tools.itemkit.publish reads

WORK holds <key>-donor.npz/.png (coloured shell: v, f, per-corner uv) and <key>-shell.npz (approved clay shell).
ANIM is a folder of the Human animation models (pmh0, a_ba...): pmh0 must be the binary one, as the ASCII reader drops
a skeleton's bind pose. WHIP is the stock Whip (wwhip_m_021) as ASCII. Model compiling
(neverblender_mdl.compile_folder into WORK/nvb; the CLI compiler rejects the whip's skin) comes between model and
package, and so do the icons (WORK/resources/i<model>.tga). Keys: nun, whp, kus, chn. Grants no approval.
"""
import math
import pickle
import re
import sys
import time
from pathlib import Path

import numpy as np

from tools.itemkit.jointed import *
from tools.itemkit.jointed import unit

B = Path('.')               # the work folder, set from the command line
WHIP_START = (0.000394182, 0.000168169)     # the stock whip's first bone: x, z
HALO = .015                 # metres the line's glow reaches each way: reeled in, it must fit inside the handle
YELLOW = (255, 190, 25)
WHIP_BACK = [-.04] + [0] * 7 + [.098]       # reeled in: only the weighted tip shows at the handle's mouth


def blow(clip):
    return any(word in clip for word in ('slash', 'stab', 'close', 'reach'))


def stem(d):
    import hashlib;return 'sr'+hashlib.sha256(d.encode()).hexdigest()[:8]
IDS={'nun':('sr4-nunchaku-ad74a361ab','wswls',241),'whp':('sr4-monofilament-whip-c44bfed9d4','wwhip',31),'kus':('sr4-kusarigama-8f71120a2d','wwhip',41),'chn':('sr4-weighted-chain-6f538ad7fb','wwhip',51)}


def tex(k): return f'{stem(IDS[k][0])}_{IDS[k][2]//10:02d}'
I3=np.eye(3);FLIP=np.diag([1.,-1,-1]);QUARTER=np.array([[0,0,1.],[0,1,0],[-1,0,0]])


def add(parts,bone,P,U,N): parts.setdefault(bone,[]).append((P,U,N))


def mv(P,N,R,t): return P@R.T+np.asarray(t,float),N@R.T


def links(parts,at,bone,offset,count,pitch,wire,width,first,L,sign=1):
    P,U,N=L
    for k in range(count):
        R=QUARTER if (first+k)%2 else I3
        p,n=mv(P,N,R,(0,sign*(offset+pitch*(k+.5)),0));add(parts,bone,p,U,n)


def link_piece(atlas,rect,pitch,wire,width,base,seed):
    P,U=torus(pitch+2*wire,width,wire/2,rect,14,6);N=corner_normals(P,60)
    atlas.bake(P,U,N,chain_shade(base,width/2,wire/2,seed));return P,U,N


def nun():
    A=Atlas();D=Donor(B/'nun-donor.npz',B/'nun-donor.png');parts={}
    c=np.array([-.2311,.0059,-.0699]);ax=unit([.078,.2812,.9565]);e1=unit(np.cross(ax,(0,0,1)));e1=unit(np.cross(ax,(0,1,0)));e2=np.cross(e1,ax)
    prof=[(-.36,0),(-.36,.030),(-.352,.046),(-.340,.0585),(-.322,.065),(-.30,.0675),(-.1,.066),(.1,.0635),(.25,.060),(.363,.0563),(.372,.0577),(.445,.0577),(.470,.0475),(.497,.038),(.50,.033),(.50,0)]
    sl=.30/.86;sr=.30
    P,U=lathe([((t+.36)*sl-.10,r*sr) for t,r in prof],24,(8,8,700,1900));N=corner_normals(P,35)
    def col(p,n):
        t=(p[:,1]+.10)/sl-.36;q=c+np.outer(t,ax)+np.outer(p[:,0]/sr,e1)+np.outer(p[:,2]/sr,e2);return D.colour(q)
    A.bake(P,U,N,col);add(parts,'body',P,U,N)
    pitch,wire,width=.034,.0062,.0215
    L=link_piece(A,(760,8,700,120),pitch,wire,width,(150,150,152),1)
    Rp,Ru=torus(.026,.026,.0031,(760,160,700,120),16,6);Rn=corner_normals(Rp,60);A.bake(Rp,Ru,Rn,chain_shade((150,150,152),.013,.0031,2))
    top=.20
    add(parts,'body',Rp+(0,top+.008,0),Ru,Rn)
    anchor=top+.008+.013-.0062
    for i in range(3): links(parts,None,f'c{i}',0,1,pitch,wire,width,i+1,L)
    # loose stick: its eyelet then the stick, butt outward
    add(parts,'stick',*[Rp+(0,.013-.0062,0),Ru,Rn]) 
    q,n=mv(P,N,FLIP,(0,top+.013-.0062+.008,0));add(parts,'stick',q,U,n)
    return A,parts,dict(segments=[pitch]*3+[.30],masses=[.03,.03,.10,.16],anchor=(0,anchor,0),rest=(0,1,0),names=['c0','c1','c2','stick'],model='wswls_m_241')


def part(A,D,npz,rect,frame):
    """A cut part in donor space -> weapon space by frame (R rows = weapon axes in donor space, origin, scale); UVs into rect."""
    d=np.load(B/npz);P=d['v'][d['f']];N=corner_normals(P,38);x,y,w,h=rect;U=np.stack([x+d['uv'][...,0]*w,y+(1-d['uv'][...,1])*h],-1)
    A.bake(P,U,N,lambda p,n:D.colour(p));R,o,k=frame
    return (P-o)@R.T*k,U,N@R.T


def sickle_parts(A,D):
    ey=unit([.991,.125,.038]);ez=np.array([.026,-.115,.993]);ez=unit(ez-ez@ey*ey);ex=np.cross(ey,ez)
    K=.577;return part(A,D,'kus-sickle.npz',(8,8,2032,1500),(np.array([ex,ey,ez]),np.array([-.13,.024,.376]),K))


def weight_part(A,D,rect,sign,t0=-.080):
    a=unit([.669,-.164,-.725]);c=np.array([.1393,.03,-.3011])+a*t0;e=unit(np.cross(a,(0,1,0)));R=np.array([e,a,np.cross(e,a)])
    if sign<0: R=FLIP@R
    return part(A,D,'kus-weight.npz',rect,(R,c,.577))
STEEL=(118,116,116)


def kus():
    A=Atlas();D=Donor(B/'kus-donor.npz',B/'kus-donor.png');parts={}
    s=sickle_parts(A,D);add(parts,'body',*s);butt=s[0][...,1].min();print('sickle',s[0].reshape(-1,3).min(0),s[0].reshape(-1,3).max(0))
    pitch,wire,width=.03,.0068,.0225
    L=link_piece(A,(8,1530,700,120),pitch,wire,width,STEEL,3)
    Rp,Ru=torus(.030,.030,.0036,(8,1670,700,120),16,6);Rn=corner_normals(Rp,60);A.bake(Rp,Ru,Rn,chain_shade(STEEL,.015,.0036,4))
    add(parts,'body',Rp+(0,butt-.007,0),Ru,Rn);anchor=butt-.007-.015+.0072
    for i in range(9): links(parts,None,f'c{i}',0,3,pitch,wire,width,1+3*i,L,-1)
    w=weight_part(A,D,(760,1530,1280,510),-1);P,U,N=w
    add(parts,'weight',Rp@QUARTER.T+(0,-.0078,0),Ru,Rn@QUARTER.T) if 27%2==0 else add(parts,'weight',Rp+(0,-.0078,0),Ru,Rn)
    add(parts,'weight',P+(0,-.019,0),U,N)
    return A,parts,dict(segments=[.09]*9+[.14],masses=[.06]*8+[.15,.35],anchor=(0,float(anchor),0),rest=(0,-1,0),names=[f'c{i}' for i in range(9)]+['weight'],model='wwhip_m_041')


def chn():
    A=Atlas();D=Donor(B/'kus-donor.npz',B/'kus-donor.png');parts={}
    pitch,wire,width=.0333333,.0078,.026
    L=link_piece(A,(8,8,1200,220),pitch,wire,width,STEEL,3)
    Rp,Ru=torus(.034,.034,.0042,(8,260,1000,180),16,6);Rn=corner_normals(Rp,60);A.bake(Rp,Ru,Rn,chain_shade(STEEL,.017,.0042,4))
    for k in range(3):     # the length in the fist; behind it the loose end hangs (user, 2026-12-10)
        p,n=mv(L[0],L[2],QUARTER if k%2 else I3,(0,.05-pitch*(k+.5),0));add(parts,'body',p,L[1],n)
    for i in range(4): links(parts,None,f't{i}',0,1,pitch,wire,width,1+i,L,-1)
    add(parts,'t4',Rp@QUARTER.T+(0,-.0095,0),Ru,Rn@QUARTER.T)
    tail=dict(segments=[pitch]*4+[.03],masses=[.03]*4+[.05],anchor=(0,.05-3*pitch,0),rest=(0,-1,0),names=[f't{i}' for i in range(5)])
    for i in range(10): links(parts,None,f'c{i}',0,3,pitch,wire,width,1+3*i,L)
    P,U,N=weight_part(A,D,(8,500,2032,1500),1)
    add(parts,'weight',Rp@QUARTER.T+(0,.0095,0),Ru,Rn@QUARTER.T)
    add(parts,'weight',P*1.1+(0,.021,0),U,N)
    return A,parts,dict(segments=[.10]*10+[.14],masses=[.06]*9+[.15,.35],anchor=(0,.05,0),rest=(0,1,0),names=[f'c{i}' for i in range(10)]+['weight'],model='wwhip_m_051',tail=tail)


def straight(P,U):
    q=P.reshape(-1,3);w=np.clip((.0-q[:,1])/.06,0,1);w=w*w*(3-2*w);q=q+np.c_[0*w,.39*q[:,0]*w,0*w]
    ys=np.arange(-.094,.2,.013);m=np.array([[(lambda r:(r.max(0)+r.min(0))/2)(q[(q[:,1]>=y)&(q[:,1]<y+.013)][:,[0,2]])] for y in ys])[:,0]
    for k,i in ((0,0),(1,2)): q[:,i]-=np.polyval(np.polyfit(ys+.0065,m[:,k],7),np.clip(q[:,1],-.09,.205))
    P=q.reshape(P.shape);print('straight',abs(m).max(0));return P,U,corner_normals(P,38)


def whp():
    A=Atlas();D=Donor(B/'whp-donor.npz',B/'whp-donor.png');parts={}
    c=np.array([-.31421554,.135986,-.04302568]);a=unit([.26171589,.3937734,.88116247]);e=unit(np.cross(a,(1,0,0)));R=np.array([e,a,np.cross(e,a)])
    k=.449;P,U,N=part(A,D,'whp-handle.npz',(8,8,1400,1600),(R,c-.315*a,k));P=P*(.88,1,.88)+(0,-.10,0);N=N*(1/.88,1,1/.88);P,U,N=straight(P,U);add(parts,'body',P,U,N)
    Cp,Cu=lathe([(-.1005,0),(-.1005,.0105),(-.0985,.015),(-.0945,.0198),(-.090,.0198)],20,(1420,160,580,90));Cn=corner_normals(Cp,35);A.bake(Cp,Cu,Cn,steel((96,92,88),5));add(parts,'body',Cp,Cu,Cn)
    Rp,Ru=torus(.034,.028,.0034,(1420,8,600,120),16,6);Rn=corner_normals(Rp,60);A.bake(Rp,Ru,Rn,chain_shade((110,108,104),.014,.0034,4));add(parts,'body',Rp+(0,-.1135,0),Ru,Rn)
    d=unit([.104,-.04,-.03]);e=unit(np.cross(d,(0,1,0)));P,U,N=part(A,D,'whp-tip.npz',(1420,260,600,500),(np.array([e,d,np.cross(e,d)]),np.array([.247,-.200,-.281]),.55));add(parts,'tip',P+(0,2.235-2.0967,0),U,N)
    ys=np.r_[.185,np.arange(.22,2.24,.03),2.245];P,U=lathe([(float(y),.0032) for y in ys],6,(1420,800,60,1200));N=corner_normals(P,80);A.bake(P,U,N,lambda p,n:np.tile([255.,238,150],(len(p),1)));add(parts,'line',P,U,N)
    parts['halo']=[ribbons(ys[ys<2.15],HALO)]      # the line glows yellow (user, 2026-12-10)
    b=[.2176563,.1811241,.2052981,.2557753,.2409591,.2487121,.2580725,.2485803,.2405529];names=['whipbone0']+[f'whipbone{i:02d}' for i in range(1,9)]
    A.save(B/'whp.png');out={q:tuple(np.concatenate([x[i] for x in v]) for i in range(3)) for q,v in parts.items()}
    ch=dict(anchor=(0,0,0),segments=[2.0967,1],names=['line','tip'],rest=(0,1,0));pickle.dump(dict(parts=out,bones=list(zip(names,np.cumsum(b))),chain=ch),open(B/'whp.pkl','wb'));print({q:len(v[0]) for q,v in out.items()},out['body'][0].reshape(-1,3).min(0),out['body'][0].reshape(-1,3).max(0))


def done(k,r):
    A,parts,ch=r;A.save(B/f'{k}.png')
    out={b:tuple(np.concatenate([x[i] for x in v]) for i in range(3)) for b,v in parts.items()}
    pickle.dump(dict(parts=out,chain=ch),open(B/f'{k}.pkl','wb'));print(k,{b:len(v[0]) for b,v in out.items()},sum(len(v[0]) for v in out.values()))


def jointed(k,anim,whip):
    from tools.phenomorpher.phenomorpher.engine.anim_library import load_model
    from tools.itemkit import chain_motion as cm
    d=pickle.load(open(B/f'{k}.pkl','rb'));ch=d['chain'];parts=d['parts'];name=f'{IDS[k][1]}_m_{IDS[k][2]:03d}';t=tex(k)
    root=load_model(anim/'pmh0.mdl');clips={}
    if root['format']!='binary': raise SystemExit('pmh0.mdl must be binary: the ASCII reader drops its bind pose')
    for n in ('a_ba','a_ba_non_combat','a_ba_med_weap','a_ba_casts'):
        for a,b in load_model(anim/(n+'.mdl'))['clips'].items(): clips.setdefault(a,b)
    wanted=re.findall(r'(?m)^newanim (\S+)',whip)+['walk','run','pause1','pause2','turnl','turnr','hturnl','hturnr','crun']
    use={w:clips[w] for w in wanted if w in clips};use['default']=clips['1hreadyr']
    chains=[(cm.Chain(c['segments'],c['masses'],c['anchor'],c['rest']),c['names']) for c in (ch,ch.get('tail')) if c];x=head(name)
    for b,p,o in [r for c in chains for r in cm.bones(*c)]: x+=f'node dummy {b}\n  parent {p or name}\n  position {o[0]:.6f} {o[1]:.6f} {o[2]:.6f}\n  orientation 0 0 0 0\nendnode\n'
    for b,(P,U,N) in parts.items():
        x+=mesh('v_'+b,name if b=='body' else b,P,U,N,t)
    for i,P in enumerate(shadow_cells(parts['body'][0]) if k=='kus' else [parts['body'][0]]): x+=shadow(f's_body{i}',name,P)
    for b in parts:
        if b in ('stick','weight') or (b!='body' and b[-1] in '02468'): x+=shadow('s_'+b,b,parts[b][0])
    x+=f'endmodelgeom {name}\n';s=time.time();x+=cm.clips_text(name,chains,root['nodes'],use,use['1hreadyr'],12)+f'donemodel {name}\n'
    print(name,len(use),'clips',round(time.time()-s),'s');return name,x


def whip(k,ascii_,body):
    d=pickle.load(open(B/'whp.pkl','rb'));old=re.search(r'(?m)^newmodel (\S+)',ascii_)[1];name=f'wwhip_m_{IDS[k][2]:03d}';t=tex(k);parts=d['parts'];bones=d['bones']
    pre=ascii_[ascii_.index('newmodel '):ascii_.index('node skin ')];suf=retract(ascii_[ascii_.index('endmodelgeom '):],old,d['bones'],body,WHIP_START,WHIP_BACK,blow)
    x=mesh('v_body',name,*parts['body'],t)+mesh('v_tip','whipbone08',*parts['tip'],t)+shadow('s_body',name,parts['body'][0])
    for q,m in (('line',mesh('v_line',name,*parts['line'],t,glow=(1,.9,.45))),('halo',mesh('v_halo',name,*parts['halo'],t+'g',glow=(1,1,1)))):
        if q=='halo': m=m.replace('diffuse 1 1 1','diffuse 0 0 0').replace('ambient 1 1 1','ambient 0 0 0').replace('  bitmap','  transparencyhint 1\n  bitmap')
        # weights follow mesh()'s welded vertices
        vs=np.array([l.split() for l in re.search(r'  verts \d+\n((?:    .*\n)+)',m)[1].splitlines()],float);W=smooth_weights(vs[:,1],[b for _,b in bones])
        rows=[f'  weights {len(vs)}']+['    '+' '.join(f'{bones[i][0]} {w:.6f}' for i,w in enumerate(r) if w>1e-6) for r in W]
        x+=m.replace('node trimesh','node skin',1).rsplit('endnode',1)[0]+'\n'.join(rows)+'\nendnode\n'
    return name,re.sub(r'\b'+old+r'\b',name,pre)+x+re.sub(r'\b'+old+r'\b',name,suf)


def model(anim,stock,keys):
    from PIL import Image
    from tools.phenomorpher.phenomorpher.engine.anim_library import load_model
    anim=Path(anim);w=open(stock,encoding='cp1252').read();(B/'ascii').mkdir(exist_ok=True);(B/'resources').mkdir(exist_ok=True)
    body={a:b['length'] for q in ('a_ba','a_ba_non_combat','a_ba_med_weap','a_ba_casts','a_ba_custom') for a,b in load_model(anim/(q+'.mdl'))['clips'].items()}
    for k in keys:
        name,x=whip(k,w,body) if k=='whp' else jointed(k,anim,w);(B/'ascii'/f'{name}.mdl').write_text(x,encoding='ascii',newline='\n')
        for p in 'bt':
            h=name.replace('_m_',f'_{p}_');v=np.array([[(0,0,0),(.0001,0,0),(0,.0001,0)]],float)
            (B/'ascii'/f'{h}.mdl').write_text(head(h)+mesh('hid',h,v,np.ones((1,3,2)),np.tile([0,0,1.],(1,3,1)),tex(k),0,0)+f'endmodelgeom {h}\ndonemodel {h}\n',encoding='ascii',newline='\n')
        Image.open(B/f'{k}.png').save(B/'resources'/f'{tex(k)}.tga')
        if k=='whp':
            Image.fromarray(glow_image(YELLOW)).save(B/'resources'/f'{tex(k)}g.tga');(B/'resources'/f'{tex(k)}g.txi').write_bytes(b'blending additive\n')
        print(name,len(x),tex(k))


def package(nwn,keys):
    import shutil,tempfile
    from tools.itemkit import native,fixture,review_session as rs
    from tools.itemkit.family_contract import display_name
    from tools.headkit.common import pin,write
    T=rs.Tools(rs.REPO,nwn)
    runs={k:Path('output/itemkit')/IDS[k][0]/'run-jointed-v1' for k in keys};there=[str(r) for r in runs.values() if r.exists()]
    if there: raise SystemExit(f'Already there: {", ".join(there)}')
    for k,run in runs.items():
        d,cls,num=IDS[k]
        out=run/'native/attempt-1/native';res=out/'resources';res.mkdir(parents=True);st=stem(d)
        models={p:f'{cls}_{p}_{num:03d}' for p in 'bmt'}
        for p in models.values(): shutil.copyfile(B/'nvb/resources'/f'{p}.mdl',res/f'{p}.mdl')
        tgas=[(tex(k),'DXT1')]+[('i'+m,'DXT5') for m in models.values()]
        if k=='whp': tgas.append((tex(k)+'g','DXT1'));shutil.copyfile(B/'resources'/f'{tex(k)}g.txi',res/f'{tex(k)}g.txi')
        for n,_ in tgas: shutil.copyfile(B/'resources'/f'{n}.tga',res/f'{n}.tga')
        crunch=native.dds_converter([res/f'{n}.tga' for n,_ in tgas])
        for n,c in tgas: native.nwn_dds(res/f'{n}.tga',res/f'{n}.dds',c,crunch=crunch)
        hak=out/(st+'h.hak');native.write_verified_hak(hak,sorted(res.iterdir()))
        ident={'blueprint':st,'hak':st+'h','module':st+'m','displayName':display_name(d),'texturePrefix':st};al={'modelIndex':num//10,'colourIndex':1,'models':models,'icons':{p:'i'+m for p,m in models.items()},'texture':tex(k)}
        base={'wswls':1,'wwhip':111}[cls]
        write(out/'native.json',{'hak':pin(hak),'resources':[pin(p) for p in sorted(res.iterdir())],'allocation':al,'baseItem':base,'identity':ident,'compilationBackend':'neverblender-cleanmodels','jointed':True,'clientValidated':False,'productionAccepted':False},fresh=True)
        uti=fixture.blueprint(base,al,ident);uti['Description']=fixture.field('cexolocstring',{})
        m=run/'fixture/attempt-1/fixture/userdir/modules';m.mkdir(parents=True)
        with tempfile.TemporaryDirectory() as w:
            f=Path(w)/'r';f.mkdir();T.to_gff(uti,f/(st+'.uti'),w);T.run('erf','-c','-e','MOD','-f',(m/(st+'m.mod')).resolve(),f)
        print(d,ident['displayName'],st,models['m'])


def main(argv):
    global B
    if len(argv)<3 or argv[0] not in ('build','model','package'): raise SystemExit(__doc__)
    step,B,rest=argv[0],Path(argv[1]).resolve(),argv[2:]
    keys=rest[{'build':0,'model':2,'package':1}[step]:]
    if not keys or set(keys)-set(IDS): raise SystemExit(f'Give one or more keys of {", ".join(IDS)}')
    if step=='build':
        for k in keys:
            made=globals()[k]()
            if made: done(k,made)      # whp() saves its own
    elif step=='model': model(rest[0],rest[1],keys)
    else: package(rest[0],keys)


if __name__=='__main__':
    main(sys.argv[1:])
