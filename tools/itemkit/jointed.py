"""Pieces of a jointed weapon (nunchaku, kusarigama, weighted chain, monofilament whip): code-built solids, an atlas
baked from a generated donor, ASCII nodes, and the clips of a line that reels into its handle.

tools.itemkit.chain_motion makes the swinging clips; tools.itemkit.jointed_wave8 holds the four published weapons.
A piece is (P, U, N): corner positions (T,3,3) in metres with the weapon along +Y, atlas pixels (T,3,2) and normals.
Nothing here grants an approval.
"""
import math
import re

import numpy as np

SIZE=2048


def unit(v): v=np.asarray(v,float);return v/np.linalg.norm(v)


def corner_normals(p,angle):
    a=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);ar=np.linalg.norm(a,axis=1);fn=a/np.maximum(ar,1e-15)[:,None]
    _,ix=np.unique(np.round(p.reshape(-1,3),6),axis=0,return_inverse=True);ix=ix.ravel().reshape(-1,3)
    e=[p[:,(k+1)%3]-p[:,k] for k in range(3)];out=np.zeros_like(p);by={}
    for t in range(len(p)):
        for k in range(3): by.setdefault(ix[t,k],[]).append(t)
    cos=math.cos(math.radians(angle))
    for t in range(len(p)):
        for k in range(3):
            o=by[ix[t,k]];g=[q for q in o if fn[q]@fn[t]>cos];w=(fn[g]*ar[g][:,None]).sum(0);l=np.linalg.norm(w);out[t,k]=w/l if l>1e-12 else fn[t]
    return out


def lathe(profile,sides,rect):
    """profile [(y,r)] increasing y, along +Y; rect (x,y,w,h) px: u round, v along (arc length). An end radius 0 closes it."""
    y=np.array([a for a,_ in profile]);r=np.array([b for _,b in profile]);s=np.r_[0,np.cumsum(np.hypot(np.diff(y),np.diff(r)))];s/=s[-1]
    x0,y0,w,h=rect;P=[];U=[];th=np.linspace(0,2*math.pi,sides+1)
    pt=lambda i,j:(r[i]*math.cos(th[j]),y[i],-r[i]*math.sin(th[j]))
    tx=lambda i,j:(x0+w*j/sides,y0+h*(1-s[i]))
    for i in range(len(y)-1):
        for j in range(sides):
            q=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
            for t in ((0,1,2),(0,2,3)):
                tri=[pt(*q[k]) for k in t]
                if np.linalg.norm(np.cross(np.subtract(tri[1],tri[0]),np.subtract(tri[2],tri[0])))<1e-12: continue
                P.append(tri);U.append([tx(*q[k]) for k in t])
    P,U=np.array(P),np.array(U)
    c=P.mean(1);c[:,1]-=.5*(y[0]+y[-1]);fl=np.einsum('ij,ij->i',np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),c)
    if fl.sum()<0: P,U=P[:,::-1],U[:,::-1]
    return P,U


def torus(length,width,r,rect,n=14,m=6):
    """A stadium link centred at 0 along Y (outer length, outer width, wire radius)."""
    R=width/2-r;half=length/2-width/2;arc=math.pi*R;L=2*half;tot=2*arc+2*L
    cl=[]
    k=max(2,n//2)
    for a in np.linspace(0,math.pi,k+1): cl.append((R*math.cos(a),half+R*math.sin(a)))
    for a in np.linspace(math.pi,2*math.pi,k+1): cl.append((R*math.cos(a),-half+R*math.sin(a)))
    cl=np.array(cl)
    if half<1e-9: cl=np.array([(R*math.cos(a),R*math.sin(a)) for a in np.linspace(0,2*math.pi,n,endpoint=False)])
    N=len(cl);d=np.roll(cl,-1,0)-np.roll(cl,1,0);d/=np.linalg.norm(d,axis=1)[:,None];o=np.c_[d[:,1],-d[:,0]]
    s=np.r_[0,np.cumsum(np.linalg.norm(np.roll(cl,-1,0)-cl,axis=1))];s/=s[-1];x0,y0,w,h=rect;P=[];U=[]
    def pt(i,j):
        a=2*math.pi*j/m;i%=N;return (cl[i,0]+r*math.cos(a)*o[i,0],cl[i,1]+r*math.cos(a)*o[i,1],r*math.sin(a))
    tx=lambda i,j:(x0+w*s[i],y0+h*j/m)
    for i in range(N):
        for j in range(m):
            q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            for t in ((0,1,2),(0,2,3)): P.append([pt(*q[k]) for k in t]);U.append([tx(*q[k]) for k in t])
    P,U=np.array(P),np.array(U)
    f0=P[0];nn=np.cross(f0[1]-f0[0],f0[2]-f0[0]);ctr=np.r_[cl[0],0]
    if nn@(f0.mean(0)-ctr)<0:P,U=P[:,::-1],U[:,::-1]
    return P,U


class Donor:
    def __init__(s,npz,png):
        import igl
        from PIL import Image
        s.igl=igl;d=np.load(npz);s.v,s.f,s.uv=d['v'].astype(float),d['f'].astype(np.int64),d['uv'];s.img=np.asarray(Image.open(png).convert('RGB'),float)
    def colour(s,q):
        out=np.zeros((len(q),3));d2,fi,c=s.igl.point_mesh_squared_distance(np.ascontiguousarray(q),s.v,s.f);t=s.v[s.f[fi]]
        e0,e1,e2=t[:,1]-t[:,0],t[:,2]-t[:,0],c-t[:,0];d=lambda a,b:np.einsum('ij,ij->i',a,b)
        a,b,cc,x,y=d(e0,e0),d(e0,e1),d(e1,e1),d(e2,e0),d(e2,e1);D=np.maximum(a*cc-b*b,1e-18);v=(cc*x-b*y)/D;w=(a*y-b*x)/D
        bc=np.clip(np.c_[1-v-w,v,w],0,1);bc/=bc.sum(1)[:,None];uv=np.einsum('ij,ijk->ik',bc,s.uv[fi]);H,W=s.img.shape[:2]
        x=np.clip(uv[:,0]*W-.5,0,W-1.001);y=np.clip((1-uv[:,1])*H-.5,0,H-1.001);i,j=x.astype(int),y.astype(int);fx,fy=(x-i)[:,None],(y-j)[:,None];I=s.img
        return (1-fy)*((1-fx)*I[j,i]+fx*I[j,i+1])+fy*((1-fx)*I[j+1,i]+fx*I[j+1,i+1])


class Atlas:
    def __init__(s): s.img=np.zeros((SIZE,SIZE,3));s.mask=np.zeros((SIZE,SIZE),bool)
    def bake(s,P,U,N,colour):
        """colour(points, normals) -> rgb for every texel the triangles cover (with a pixel of slack)."""
        ys=[];xs=[];pts=[];ns=[]
        for p,u,n in zip(P,U,N):
            lo=np.floor(u.min(0)-1).astype(int);hi=np.ceil(u.max(0)+1).astype(int);lo=np.maximum(lo,0);hi=np.minimum(hi,SIZE-1)
            X,Y=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));g=np.c_[X.ravel()+.5,Y.ravel()+.5]
            m=np.c_[u[1]-u[0],u[2]-u[0]];det=np.linalg.det(m)
            if abs(det)<1e-9: continue
            b=np.linalg.solve(m,(g-u[0]).T).T;bc=np.c_[1-b.sum(1),b];slack=1.5/np.sqrt(abs(det)) if abs(det)>2 else .5
            k=(bc>-slack).all(1);bc=bc[k];
            if not len(bc): continue
            xs.append(X.ravel()[k]);ys.append(Y.ravel()[k]);cb=np.clip(bc,0,1);cb/=cb.sum(1)[:,None];pts.append(cb@p);ns.append(cb@n)
        xs,ys,pts,ns=np.concatenate(xs),np.concatenate(ys),np.vstack(pts),np.vstack(ns)
        s.img[ys,xs]=colour(pts,ns);s.mask[ys,xs]=True
    def save(s,path):
        from PIL import Image
        from scipy.ndimage import distance_transform_edt as edt
        i=edt(~s.mask,return_distances=False,return_indices=True);Image.fromarray(np.clip(s.img[i[0],i[1]],0,255).astype(np.uint8)).save(path)


def steel(base,seed=0,spot=8):
    from scipy.ndimage import gaussian_filter as gf
    rng=np.random.default_rng(seed);tex=gf(rng.normal(size=(64,64,64)),1.2,mode='wrap');tex/=tex.std()
    def f(p,n):
        q=(p*700).astype(int)%64;g=tex[q[:,0],q[:,1],q[:,2]]
        shade=.8+.2*n[:,2]**2+.06*g
        return np.clip(np.array(base)*shade[:,None],0,255)
    return f


def chain_shade(base,R,r,seed=0):
    """Link colour: steel worn bright on the outside, dark on the inside of the loop (torus-local points)."""
    s=steel(base,seed)
    def f(p,n):
        c=s(p,n);o=np.linalg.norm(p[:,:1],axis=1)/max(R,1e-9);k=np.clip((o-.55)/.5,0,1)
        return c*(.62+.45*k)[:,None]
    return f


def mesh(name,parent,P,U,N,tex,render=1,shadow=0,glow=None):
    m=len(P);L=[f'node trimesh {name}',f'  parent {parent}','  position 0 0 0','  orientation 0 0 0 0',f'  render {render}',f'  shadow {shadow}','  ambient 1 1 1','  diffuse 1 1 1','  specular 0 0 0','  shininess 0',f'  bitmap {tex if render else "NULL"}']
    if glow: L+=['  selfillumcolor %g %g %g'%tuple(glow)]
    p=P.reshape(-1,3);n=N.reshape(-1,3);u=U.reshape(-1,2)/SIZE;u=np.c_[u[:,0],1-u[:,1]]
    key=np.round(np.c_[p*1e6,n*1e4,u*1e6]).astype(np.int64);_,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.ravel()
    p,n,u=p[first],n[first],u[first];f=inv.reshape(-1,3);f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
    for h,rows in (('verts',p),('normals',n)): L+=[f'  {h} {len(rows)}']+['    %.6f %.6f %.6f'%tuple(x) for x in rows]
    L+=[f'  tverts {len(u)}']+['    %.6f %.6f 0'%tuple(x) for x in u]+[f'  faces {len(f)}']+['    %d %d %d 1 %d %d %d 1'%(*t,*t) for t in f]+['endnode']
    return '\n'.join(L)+'\n'


def ribbons(ys,half,planes=3):
    """A glow round a line along +Y: crossed double-sided ribbons, the atlas's whole width across and height along."""
    P=[];U=[];N=[]
    for k in range(planes):
        a=math.pi*k/planes;d=np.array([math.cos(a),0,math.sin(a)]);n=np.array([-math.sin(a),0,math.cos(a)])
        for y0,y1 in zip(ys,ys[1:]):
            c=[(d*half*s+(0,y,0),(SIZE*(.5+.5*s),SIZE*(1-(y-ys[0])/(ys[-1]-ys[0])))) for s,y in ((-1,y0),(1,y0),(1,y1),(-1,y1))]
            for t in ((0,1,2),(0,2,3)):
                p=[c[i][0] for i in t];u=[c[i][1] for i in t];face=1 if np.cross(p[1]-p[0],p[2]-p[0])@n>0 else -1
                P+=[p,p[::-1]];U+=[u,u[::-1]];N+=[[n*face]*3,[-n*face]*3]
    return np.array(P),np.array(U),np.array(N)


def glow_image(colour,size=(64,256)):
    """The ribbons' picture for additive blending: bright down the middle, black at every edge."""
    w,h=size;x=np.abs(np.linspace(-1,1,w));y=np.linspace(0,1,h)
    across=(.5*np.exp(-(x/.2)**2)+.5*np.exp(-(x/.6)**2))*np.clip((1-x)/.25,0,1);along=np.clip(np.minimum(y,1-y)/.04,0,1)
    k=np.outer(along,across);return np.clip(k[...,None]*np.array(colour,float),0,255).astype(np.uint8)


def head(n): return f'newmodel {n}\nsetsupermodel {n} NULL\nclassification CHARACTER\nsetanimationscale 1\nbeginmodelgeom {n}\nnode dummy {n}\n  parent NULL\nendnode\n'


def hull(P):
    """A closed outward proxy of a piece for its shadow."""
    from scipy.spatial import ConvexHull
    p=np.unique(np.round(P.reshape(-1,3),3),axis=0);h=ConvexHull(p);f=h.simplices.copy();c=p.mean(0)
    if len(f)>160:
        d=np.array([unit(np.random.default_rng(i).normal(size=3)) for i in range(60)]);p=np.unique(p[np.argmax(p@d.T,axis=0)],axis=0);h=ConvexHull(p);f=h.simplices.copy();c=p.mean(0)
    for t in f:
        if np.cross(p[t[1]]-p[t[0]],p[t[2]]-p[t[0]])@(p[t].mean(0)-c)<0: t[1],t[2]=t[2],t[1]
    T=p[f];n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);n/=np.linalg.norm(n,axis=1)[:,None];return T,np.repeat(n[:,None],3,1)


def shadow(name,parent,P):
    T,N=hull(P);return mesh(name,parent,T,np.zeros((len(T),3,2)),N,'NULL',0,1)


def shadow_cells(P,cell=.06):
    """A piece's triangles split into (y, z) cells, one shadow hull each: one hull over a hooked piece fills the hook
    in, and the client shows that as a dark wedge (kusarigama, 2026-12-10)."""
    at=np.floor(P.mean(1)[:,1:]/cell).astype(int)
    for key in np.unique(at,axis=0):
        q=P[(at==key).all(1)];spread=np.linalg.svd(q.reshape(-1,3)-q.reshape(-1,3).mean(0),compute_uv=False)
        if len(q)>3 and spread[2]>1e-3: yield q


def retract(clips,old,bones,body,start,back,blow):
    """A whip model's clips (its ASCII after the geometry) with the line reeled into the handle except while a blow lands.

    bones: [(name, distance of the bone along the line)]; start: the first bone's (x, z); back: every bone's offset from
    its parent while reeled in; blow: whether a clip strikes; body: {clip: length} of every clip the body plays, because
    a clip the weapon does not carry would show the line in its bind pose, fully out."""
    full=[b-a for a,b in zip([0]+[y for _,y in bones],[y for _,y in bones])]
    def q(a): v=np.array(a[:3],float);n=np.linalg.norm(v) or 1;return np.r_[math.cos(a[3]/2),v/n*math.sin(a[3]/2)]
    def ax(w): w=w if w[0]>=0 else -w;n=np.linalg.norm(w[1:]);return (0,0,0,0) if n<1e-9 else (*(w[1:]/n),2*math.atan2(n,w[0]))
    def sl(a,b,f):
        d=a@b
        if d<0: b,d=-b,-d
        if d>.9999: r=a+(b-a)*f;return r/np.linalg.norm(r)
        t=math.acos(d);return (math.sin((1-f)*t)*a+math.sin(f*t)*b)/math.sin(t)
    ONE=np.array([1.,0,0,0]);ss=lambda x:(lambda c:c*c*(3-2*c))(min(max(x,0),1))
    def clip(n,length,keys):
        L=[f'newanim {n} {old}',f'  length {length:.6g}','  transtime 0.15',f'  animroot {old}',f'  node dummy {old}','    parent NULL','  endnode']
        for i,(b,_) in enumerate(bones):
            x=start if i==0 else (0,0);k=keys.get(b) if keys else None
            if k is None: P=[(t,back[i]) for t in (0,length)];R=[(t,(0,0,0,0)) for t in (0,length)]
            else:
                u=length;f=lambda t:min(ss((t/u-.04)/.22),ss((1-t/u)/.22))
                ts=sorted({round(v,5) for v in [t for t,_ in k]+[u*v for v in np.linspace(0,.28,9)]+[u*v for v in np.linspace(.76,1,9)]})
                P=[(t,back[i]+f(t)*(full[i]-back[i])) for t in ts];R=[]
                for t in ts:
                    j=max((m for m,(a,_) in enumerate(k) if a<=t+1e-6),default=0);a=k[j];c=k[min(j+1,len(k)-1)]
                    w=q(a[1]) if c is a else sl(q(a[1]),q(c[1]),max(0,t-a[0])/(c[0]-a[0]));R.append((t,ax(sl(ONE,w,f(t)))))
            L+=[f'  node dummy {b}',f'    parent {bones[i-1][0] if i else old}',f'    positionkey {len(P)}']+[f'      {t:.5f} {x[0]:.6f} {y:.6f} {x[1]:.6f}' for t,y in P]+[f'    orientationkey {len(R)}']+[f'      {t:.5f} '+' '.join(f'{v:.6f}' for v in r) for t,r in R]+['  endnode']
        return chr(10).join(L+[f'doneanim {n} {old}',''])
    names='|'.join(re.escape(b) for b,_ in bones)
    head_,out,seen=clips[:clips.index('newanim')],'',set()
    for m in re.finditer(r'(?ms)^newanim (\S+) .*?^  length (\S+)(.*?)^doneanim.*?$',clips):
        n=m[1];seen.add(n);keys={}
        for b,kk in re.findall(r'(?ms)node dummy (' + names + r')\n(?:(?!^  endnode).)*?orientationkey \d+\n(.*?)^  endnode',m[3]): keys[b]=[(float(l.split()[0]),tuple(map(float,l.split()[1:5]))) for l in kk.splitlines()]
        out+=clip(n,float(m[2]),keys if blow(n) else None)
    for n,l in body.items():
        if n not in seen: out+=clip(n,max(l,.1),None)
    return head_+out+clips[clips.index('donemodel'):]


def smooth_weights(y,b,reach=.12):
    """weights() averaged over a stretch of line round each vertex, which bends in a curve and not at the bones. The
    stretch closes to nothing at both ends, so the line stays with its handle and tip."""
    W=[]
    for v in y:
        h=float(np.clip(min(v-b[0],b[-1]-v),0,reach));w=weights(v+np.linspace(-h,h,33),b).mean(0);w[np.argsort(w)[:-4]]=0;W.append(w/w.sum())
    return np.array(W)


def weights(y,b,tip=.19):
    """Skin weights along a line: vertices at distances y, bones at distances b, each blended into its neighbour."""
    b=np.array(b);ends=np.r_[b[1:],b[-1]+tip];mid=(b+ends)/2;W=np.zeros((len(y),len(b)))
    for i,v in enumerate(y):
        j=int(np.clip(np.searchsorted(mid,v)-1,-1,len(b)-1))
        if j<0: W[i,0]=1
        elif j>=len(b)-1: W[i,-1]=1
        else: f=(v-mid[j])/(mid[j+1]-mid[j]);W[i,j]=1-f;W[i,j+1]=f
    return W
