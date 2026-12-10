"""blender -b --python tools/itemkit/jointed_cut.py -- WORK : cut the solid parts of wave 8's jointed weapons out of their
approved shells (WORK/<key>-shell.npz), reduce and unwrap them: WORK/<part>.npz with v, f and per-corner uv."""
import bpy,bmesh,os,sys,numpy as np
from mathutils import Vector
# planes: [point, normal]; the side the normal points away from is kept. seed: the component nearest it is kept.
CUTS=[
    {"src": "kus-shell.npz", "planes": [[[-0.352, 0, 0.37], [-0.991, -0.125, -0.038]]], "seed": [0.45, 0.12, 0.1], "faces": 5000, "out": "kus-sickle.npz"},
    {"src": "kus-shell.npz", "planes": [[[0.08578, 0.04312, -0.24309999999999998], [-0.669, 0.164, 0.725]]], "seed": [0.17275000000000001, 0.0218, -0.33735], "faces": 800, "out": "kus-weight.npz"},
    {"src": "whp-shell.npz", "planes": [[[-0.3925758423154965, 0.018086385009863412, -0.30685435902392033], [-0.2530462504221776, -0.6137728068988404, -0.7478305534402798]], [[-0.21685722892000003, 0.2824697048, 0.28476675884], [0.26171589, 0.3937734, 0.88116247]]], "seed": [-0.31421554, 0.135986, -0.04302568], "faces": 5500, "out": "whp-handle.npz"},
    {"src": "whp-shell.npz", "planes": [[[0.247, -0.2, -0.281], [-0.9012524245251861, 0.34663554789430234, 0.25997666092072674]]], "seed": [0.32, -0.224, -0.3], "faces": 700, "out": "whp-tip.npz"},
]
W=sys.argv[sys.argv.index("--")+1]
for c in CUTS:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    d=np.load(os.path.join(W,c['src']));me=bpy.data.meshes.new('m');me.from_pydata(d['v'].tolist(),[],d['f'].tolist());ob=bpy.data.objects.new('m',me);bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6)
    for p,n in c['planes']:          # keeps the side the normal points away from
        r=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=p,plane_no=n,clear_outer=True)
        e=[x for x in r['geom_cut'] if isinstance(x,bmesh.types.BMEdge) and x.is_boundary]
        if e: bmesh.ops.holes_fill(bm,edges=e,sides=0)
    bm.faces.ensure_lookup_table()   # components: keep those whose bounds exceed `keep` (largest only by default)
    seen=set();comps=[]
    for v in bm.verts:
        if v in seen: continue
        st=[v];seen.add(v);co=[]
        while st:
            x=st.pop();co.append(x)
            for e in x.link_edges:
                y=e.other_vert(x)
                if y not in seen: seen.add(y);st.append(y)
        comps.append(co)
    comps.sort(key=(lambda co:min((x.co-Vector(c['seed'])).length for x in co)) if c.get('seed') else (lambda co:-len(co)));print('components',[len(x) for x in comps[:6]])
    for co in comps[1:]: bmesh.ops.delete(bm,geom=co,context='VERTS')
    bm.to_mesh(ob.data);bm.free()
    if c.get('remesh'):
        m=ob.modifiers.new('r','REMESH');m.mode='VOXEL';m.voxel_size=c['remesh'];bpy.ops.object.modifier_apply(modifier='r')
    n=len(ob.data.polygons);bpy.ops.object.modifier_add(type='TRIANGULATE');bpy.ops.object.modifier_apply(modifier=ob.modifiers[-1].name);n=len(ob.data.polygons)
    if n>c['faces']:
        m=ob.modifiers.new('d','DECIMATE');m.ratio=c['faces']/n;bpy.ops.object.modifier_apply(modifier='d')
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.uv.smart_project(angle_limit=1.0,island_margin=.006,area_weight=.2);bpy.ops.object.mode_set(mode='OBJECT')
    me=ob.data;me.calc_loop_triangles();u=np.array([l.uv for l in me.uv_layers.active.data])
    f=np.array([t.vertices for t in me.loop_triangles]);v=np.array([x.co for x in me.vertices])
    print(c['out'],len(f),v.min(0),v.max(0));np.savez_compressed(os.path.join(W,c['out']),v=v,f=f,uv=u[np.array([t.loops for t in me.loop_triangles])])
