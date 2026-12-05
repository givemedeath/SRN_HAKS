"""Meshes brought down to a number of triangles, their pictures kept in place. Run inside Blender:

    blender -b -t 4 --python reduce_blender.py -- IN.json OUT.json

IN: [{verts, uvs (one for each corner of each face), faces: [[a, b, c]], most, keep}]; OUT the same without `most` and
`keep`. A mesh is welded at its pictures' seams first. It is reduced unwelded too when, welded, a side of its box moves
more than `keep` metres or it stops more than a quarter (and 100) over `most` triangles; the one that meets `most` is
kept, and of two that do, the one whose box moves less. Welded, a locally made consultation table lost its crystal
ball and chairs, a shelf rose 6 cm off the floor, and a reagent cabinet stopped at 8,832 of 2,500 triangles with its
front collapsed into a few large faces, its box unmoved (2026-12-05); unwelded, each piece of the picture keeps its
edge, though the cabinet's back stood out 6 cm."""
import json
import sys

import bmesh
import bpy

OVER, SPARE = 1.25, 100  # how far over its triangles a welded reduction may stop: a quarter, or 100 triangles (a display case's glass, cut to
# 1 of its 2-6 triangles unwelded, lost half its pane)


def _box(points):
    return [min(point[axis] for point in points) for axis in range(3)] + [max(point[axis] for point in points) for axis in range(3)]


def _reduced(part, welded):
    mesh = bpy.data.meshes.new('part'); mesh.from_pydata(part['verts'], [], part['faces']); layer = mesh.uv_layers.new(name='uv')
    for loop, uv in zip(layer.data, part['uvs']):
        loop.uv = uv
    if welded:
        work = bmesh.new(); work.from_mesh(mesh); bmesh.ops.remove_doubles(work, verts=work.verts, dist=1e-5); work.to_mesh(mesh); work.free()
    body = bpy.data.objects.new('part', mesh); bpy.context.collection.objects.link(body)
    change = body.modifiers.new('less', 'DECIMATE'); change.ratio = min(1.0, part['most'] / max(1, len(mesh.polygons))); change.use_collapse_triangulate = True
    made = bpy.data.meshes.new_from_object(body.evaluated_get(bpy.context.evaluated_depsgraph_get())); uv = made.uv_layers[0].data
    return {'verts': [list(vertex.co) for vertex in made.vertices], 'faces': [list(face.vertices) for face in made.polygons], 'uvs': [list(uv[loop].uv) for face in made.polygons for loop in face.loop_indices]}


def _moved(part, made):
    return max(abs(a - b) for a, b in zip(_box(part['verts']), _box(made['verts']))) if made['verts'] else float('inf')


def reduced(part):
    keep, most = part.get('keep', float('inf')), max(OVER * part['most'], part['most'] + SPARE)
    made = _reduced(part, True)
    if _moved(part, made) <= keep and len(made['faces']) <= most:
        return made
    return min((made, _reduced(part, False)), key=lambda one: (len(one['faces']) > most, _moved(part, one)))


if __name__ == '__main__':
    source, target = sys.argv[sys.argv.index('--') + 1:]
    with open(source, encoding='utf-8') as file:
        parts = json.load(file)
    with open(target, 'w', encoding='utf-8') as file:
        json.dump([reduced(part) for part in parts], file)
