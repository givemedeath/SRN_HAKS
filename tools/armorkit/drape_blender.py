"""Run inside Blender (`blender -b --factory-startup --python drape_blender.py -- in.npz out.npz`) by `drape.drape`:
each garment part in `in.npz` let fall as cloth over the colliders, its points after the last frame written to
`out.npz` in the order given."""

import sys

import bpy
import numpy as np

source, result = sys.argv[sys.argv.index('--') + 1:][:2]
data = np.load(source)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
frames = int(data['frames'])
settings = dict(zip([str(k) for k in data['settings_keys']], [float(x) for x in data['settings_values']]))
gravity = settings.pop('gravity', 1.0)
self_collision = settings.pop('self_collision', 1.0) > 0.5
collide = settings.pop('collide', 1.0) > 0.5
scene.gravity = (0.0, 0.0, -9.81 * gravity)


def mesh(name, v, f):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in v.tolist()], [], [tuple(t) for t in f.tolist()])
    me.update()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    return ob


names = [str(n) for n in data['names']]
for name in names:
    # its own collider, in a collection of its own: no part is thrown off by another's
    group_of = bpy.data.collections.new(name + '_under')
    scene.collection.children.link(group_of)
    me = bpy.data.meshes.new(name + '_body')
    me.from_pydata([tuple(p) for p in data[name + '_body_v'].tolist()], [], [tuple(t) for t in data[name + '_body_f'].tolist()])
    me.update()
    body = bpy.data.objects.new(name + '_body', me)
    group_of.objects.link(body)
    if collide:
        body.modifiers.new('collision', 'COLLISION')
        body.collision.thickness_outer = float(data['gap'])
        body.collision.cloth_friction = 8.0
        body.collision.damping = 0.5
    ob = mesh(name, data[name + '_v'], data[name + '_f'])
    group = ob.vertex_groups.new(name='pin')
    for i, w in enumerate(data[name + '_pin'].tolist()):
        if w > 1e-4:
            group.add([i], float(min(w, 1.0)), 'REPLACE')
    rest = name + '_rest'
    if rest in data.files:  # the shape its springs rest in
        ob.shape_key_add(name='Basis')
        key = ob.shape_key_add(name='rest')
        key.data.foreach_set('co', data[rest].ravel())
        key.value = 0.0
    cloth = ob.modifiers.new('cloth', 'CLOTH')
    s = cloth.settings
    for key, value in settings.items():
        if key == 'quality':
            s.quality = int(value)
        else:
            setattr(s, key, value)
    s.vertex_group_mass = 'pin'
    if rest in data.files:
        s.rest_shape_key = ob.data.shape_keys.key_blocks['rest']
    s.shrink_min = -float(data[name + '_grow'])
    c = cloth.collision_settings
    c.distance_min = float(data['gap'])
    c.use_self_collision = self_collision
    c.self_distance_min = 0.002
    c.collision_quality = 4
    c.collection = group_of
    cloth.point_cache.frame_start = 1
    cloth.point_cache.frame_end = frames

scene.frame_start, scene.frame_end = 1, frames
for frame in range(1, frames + 1):
    scene.frame_set(frame)
graph = bpy.context.evaluated_depsgraph_get()
out = {}
for name in names:
    ob = bpy.data.objects[name].evaluated_get(graph)
    me = ob.to_mesh()
    points = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', points)
    out[name] = points.reshape(-1, 3)
    ob.to_mesh_clear()
np.savez(result, **out)
print('drape done', {name: len(points) for name, points in out.items()})
