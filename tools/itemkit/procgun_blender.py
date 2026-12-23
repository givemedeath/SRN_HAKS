"""Blender worker: a pistol built from numbers, each moving part a solid of its own.

    blender -b --python-exit-code 1 --python tools/itemkit/procgun_blender.py -- render DESIGN.json OUTPUT_DIR [POSE:VIEW ...]
    blender -b --python-exit-code 1 --python tools/itemkit/procgun_blender.py -- bake DESIGN.json OUTPUT_DIR [draft]     (needs sheet-right/left.png there)
    blender -b --python-exit-code 1 --python tools/itemkit/procgun_blender.py -- show DESIGN.json OUTPUT_DIR [POSE:VIEW ...]   (the baked parts)

The gun frame is x = right, y = forward along the bore, z = up, in game metres, with its origin in the middle of the
grip. `tools.itemkit.procgun` turns it into the native hand frame. DESIGN.json overrides DESIGN below.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

DESIGN = {
    'rake': 17.0,                    # degrees the grip leans from square to the bore
    'gripThickness': .0340193, 'gripWidth': .071, 'gripTop': .056, 'gripBottom': -.064,
    'boreZ': .100, 'slideHalf': .0190, 'slideBottom': .0772, 'slideTop': .1215, 'slideRear': -.060, 'slideFront': .192,
    'slideChamfer': .0072, 'port': (.020, .076), 'muzzle': .1985, 'barrelRadius': .0104, 'boreRadius': .0062,
    'frameHalf': .0165, 'triggerPivot': (.056, .070), 'hammerPivot': (-.053, .0800),
    'stroke': .052, 'hammerCocked': 52.0, 'hammerDown': 80.0, 'triggerPull': 16.0, 'barrelDrop': 1.6,
}


def solid(name, verts, faces, part, material):
    mesh = bpy.data.meshes.new(name); mesh.from_pydata([tuple(v) for v in verts], [], faces); mesh.validate()
    made = bpy.data.objects.new(name, mesh); bpy.context.collection.objects.link(made)
    grown = bmesh.new(); grown.from_mesh(mesh); bmesh.ops.recalc_face_normals(grown, faces=grown.faces); grown.to_mesh(mesh); grown.free()
    made['part'] = part; mesh.materials.append(bpy.data.materials.get(material) or bpy.data.materials.new(material))
    return made


def extruded(name, outline, low, high, axis, part, material):
    """A closed outline pushed from `low` to `high` along x (outline in y, z) or y (outline in x, z)."""
    at = (lambda a, b, h: (h, a, b)) if axis == 'x' else (lambda a, b, h: (a, h, b)); n = len(outline)
    verts = [at(a, b, h) for h in (low, high) for a, b in outline]
    faces = [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return solid(name, verts, faces, part, material)


def box(name, x, y, z, part, material): return extruded(name, [(x[0], z[0]), (x[1], z[0]), (x[1], z[1]), (x[0], z[1])], *y, 'y', part, material)


def rod(name, centre, radius, low, high, part, material, axis='y', sides=24, squash=1.):
    ring = [(centre[0] + radius * math.cos(2 * math.pi * k / sides), centre[1] + radius * squash * math.sin(2 * math.pi * k / sides)) for k in range(sides)]
    return extruded(name, ring, low, high, axis, part, material)


def apply(made, kind, **settings):
    change = made.modifiers.new(kind, kind)
    for key, value in settings.items(): setattr(change, key, value)
    bpy.context.view_layer.objects.active = made; bpy.ops.object.modifier_apply(modifier=change.name)
    return made


def cut(made, *cutters):
    """The cut faces keep the cutter's material: the solver carries a face's slot number over, so both get one slot list."""
    slots = made.data.materials
    for cutter in cutters:
        material = cutter.data.materials[0]
        if material.name not in slots: slots.append(material)
        cutter.data.materials.clear()
        for slot in slots: cutter.data.materials.append(slot)
        for polygon in cutter.data.polygons: polygon.material_index = slots.find(material.name)
        apply(made, 'BOOLEAN', operation='DIFFERENCE', solver='EXACT', object=cutter); bpy.data.objects.remove(cutter, do_unlink=True)
    return made


def bevel(made, width, segments=2, angle=35): return apply(made, 'BEVEL', width=width, segments=segments, limit_method='ANGLE', angle_limit=math.radians(angle))


def leaning(outline, lean): return [(a + lean * (b - outline[0][1]), b) for a, b in outline]


def slide(d):
    h, c, b, t = d['slideHalf'], d['slideChamfer'], d['slideBottom'], d['slideTop']
    made = extruded('slide', [(-h, b), (h, b), (h, t - c), (h - c, t), (c - h, t), (-h, t - c)], d['slideRear'], d['slideFront'], 'y', 'slide', 'steel')
    nose = [(.166, b - .01), (.21, b - .01), (.21, b + .019)]                           # the lower nose is cut back under the muzzle
    cut(made, extruded('c', nose, -.03, .03, 'x', '', 'inside'))
    for side in (-1, 1):                                                             # a shallow step along each flank, front half
        cut(made, box('c', sorted((side * (h - .0016), side * .03)), (.090, .20), (b - .01, b + .0135), '', 'steel'))
        for k in range(6):                                                           # rear grips, bold enough to be real cuts
            y = -.0525 + .0078 * k
            cut(made, extruded('c', leaning([(y, b + .004), (y + .0038, b + .004), (y + .0038, t - c - .001), (y, t - c - .001)], .28),
                               *sorted((side * (h - .0014), side * .03)), 'x', '', 'inside'))
        for k in range(3):                                                           # windows on the barrel
            y = .112 + .0195 * k
            cut(made, extruded('c', leaning([(y, d['boreZ'] - .0045), (y + .0115, d['boreZ'] - .0045), (y + .0115, d['boreZ'] + .0095), (y, d['boreZ'] + .0095)], .35),
                               *sorted((side * .008, side * .03)), 'x', '', 'inside'))
    cut(made, box('c', (-.0136, .0136), (-.012, .180), (b - .02, d['boreZ'] + .0125), '', 'inside'),
        rod('c', (0, d['boreZ']), d['barrelRadius'] + .0009, .15, .25, '', 'inside'), rod('c', (0, .0835), .0056, .15, .25, '', 'inside'),
        box('c', (-.0035, .03), d['port'], (d['boreZ'] - .0035, .2), '', 'inside'),
        box('c', (-.0068, .0068), (-.08, -.015), (b - .02, .1085), '', 'inside'))
    bevel(made, .0011)
    front = extruded('front sight', [(.172, t - .001), (.186, t - .001), (.186, t + .0075), (.181, t + .0075)], -.0023, .0023, 'x', 'slide', 'dark')
    rear = extruded('rear sight', [(-.055, t - .001), (-.034, t - .001), (-.041, t + .0085), (-.053, t + .0085)], -.0125, .0125, 'x', 'slide', 'dark')
    cut(rear, box('c', (-.0026, .0026), (-.07, -.02), (t + .003, .2), '', 'dark'))
    dots = [rod('dot', (x, t + .0052), .0013, -.0549, -.0525, 'slide', 'glow', sides=10) for x in (-.0076, .0076)]
    hook = box('extractor', (h - .001, h + .0007), (.0785, .098), (d['boreZ'] + .0005, d['boreZ'] + .0065), 'slide', 'dark')
    return [made, bevel(front, .0006, 1), bevel(rear, .0007, 1), *dots, bevel(hook, .0005, 1)]


def barrel(d):
    z, r = d['boreZ'], d['barrelRadius']; h, c, t = d['slideHalf'] - .0006, d['slideChamfer'], d['slideTop'] - .0007
    tube = rod('barrel', (0, z), r, .070, d['muzzle'], 'barrel', 'gold', sides=28)
    cut(tube, rod('c', (0, z), d['boreRadius'], d['muzzle'] - .03, .25, '', 'inside', sides=20)); bevel(tube, .0011)
    hood = extruded('hood', [(-.0028, .0895), (.0126, .0895), (.0126, z - .0032), (h, z - .0032), (h, t - c), (h - c, t), (-.0028, t)],
                    d['port'][0] + .0007, d['port'][1] - .0007, 'y', 'barrel', 'gold')
    return [tube, bevel(hood, .0009)]


def hammer(d):
    """Drawn upright (uncocked, against the slide); the clips and the rest pose turn it back about its pin."""
    y, z = d['hammerPivot']; ring = rod('hammer', (y - .0015, z + .0165), .0088, -.0046, .0046, 'hammer', 'dark', axis='x', sides=22)
    cut(ring, rod('c', (y - .0015, z + .0165), .0042, -.02, .02, '', 'inside', axis='x', sides=16))
    stem = extruded('stem', [(y - .0058, z - .005), (y + .0052, z - .005), (y + .0052, z + .010), (y - .0058, z + .010)], -.0046, .0046, 'x', 'hammer', 'dark')
    spur = extruded('spur', [(y - .0065, z + .0225), (y - .017, z + .0275), (y - .0175, z + .0245), (y - .0085, z + .0165)], -.0050, .0050, 'x', 'hammer', 'dark')
    return [bevel(ring, .0008), bevel(stem, .0008, 1), bevel(spur, .0008, 1)]


def trigger(d):
    y, z = d['triggerPivot']
    back = [(y - .004, z + .002), (y - .0025, z - .010), (y - .001, z - .020), (y + .0035, z - .030), (y + .0065, z - .0365)]
    front = [(y + .0085, z - .0355), (y + .0065, z - .028), (y + .0035, z - .019), (y + .0030, z - .010), (y + .005, z + .002)]
    return [bevel(extruded('trigger', back + front, -.0050, .0050, 'x', 'trigger', 'accent'), .0012)]


def grip(d):
    """Rounded sections from the magazine's floor to the frame, leaning with the rake; the middle one is the standard's."""
    lean = math.tan(math.radians(d['rake'])); steps = 16; around = 32; verts = []; low, high = d['gripBottom'], d['gripTop']
    for i in range(steps + 1):
        z = low + (high - low) * i / steps; u = z / (high - low); swell = .0016 * math.cos(math.pi * z / .040)
        front = d['gripWidth'] / 2 + swell - (.003 if z > .035 else 0) * (z - .035) / .02; back = d['gripWidth'] / 2 + .0035 * math.exp(-((z + .008) / .035) ** 2)
        thick = d['gripThickness'] / 2 * (1 - .035 * abs(u)) - .0016 * max(0., min(1., (z - .026) / .008))     # under the frame's skirt
        for k in range(around):
            a = 2 * math.pi * k / around; c, s = math.cos(a), math.sin(a); p = 2 / 3.0
            verts.append((thick * math.copysign(abs(s) ** p, s), z * lean + (front if c > 0 else back) * math.copysign(abs(c) ** p, c), z))
    faces = [tuple(range(around)), tuple(range(steps * around, (steps + 1) * around))]
    faces += [(i * around + k, i * around + (k + 1) % around, (i + 1) * around + (k + 1) % around, (i + 1) * around + k) for i in range(steps) for k in range(around)]
    return solid('grip', verts, faces, 'frame', 'polymer')


def frame(d):
    h = d['frameHalf']; top = d['slideBottom'] - .0006; made = []
    body = extruded('frame', [(-.046, top), (.179, top), (.1815, .068), (.172, .0545), (.112, .0545), (.106, .0585), (.0485, .0585), (.0460, .0400),
                              (-.0200, .0330), (-.0335, .0480), (-.060, .0625), (-.0665, .0665), (-.062, .0700)], -h, h, 'x', 'frame', 'dark')
    cut(body, box('c', (-.0125, .0125), (-.034, .172), (.0690, .09), '', 'inside'), box('c', (-.0062, .0062), (-.075, -.030), (.0655, .09), '', 'inside'))
    for side in (-1, 1): cut(body, box('c', sorted((side * (h - .0013), side * .03)), (.118, .20), (.0600, .0665), '', 'inside'))
    made.append(bevel(body, .0013))
    guard = extruded('guard', [(.026, .058), (.026, .024), (.036, .0185), (.088, .0185), (.102, .0260), (.1125, .058)], -.0075, .0075, 'x', 'frame', 'dark')
    cut(guard, extruded('c', [(.030, .066), (.030, .0305), (.038, .0255), (.085, .0255), (.095, .0310), (.1035, .066)], -.03, .03, 'x', '', 'dark'))
    made += [bevel(guard, .0016), grip(d)]
    lean = math.tan(math.radians(d['rake'])); z = d['gripBottom']; y = z * lean; w = d['gripWidth'] / 2 - .001
    pad = extruded('floor plate', [(y - w - .004, z + .004), (y - w - .0065, z - .0085), (y + w + .0065, z - .0085), (y + w + .003, z + .004)], -.0168, .0168, 'x', 'frame', 'dark')
    made.append(bevel(pad, .0026))
    made.append(rod('guide rod', (0, .0835), .0046, -.004, .1865, 'frame', 'steel', sides=14))
    shell = rod('round', (.0015, .0925), .0062, -.021, .008, 'frame', 'brass', sides=14); made.append(shell)
    made.append(bevel(rod('bullet', (.0015, .0925), .0050, .007, .018, 'frame', 'copper', sides=14), .0022))
    pod = extruded('pod', [(.119, .056), (.119, .0405), (.124, .0360), (.168, .0360), (.1735, .0420), (.1735, .056)], -.0118, .0118, 'x', 'frame', 'polymer')
    made += [bevel(pod, .0016), rod('lens ring', (0, .0455), .0062, .170, .1752, 'frame', 'dark', sides=18), rod('lens', (0, .0455), .0044, .172, .1756, 'frame', 'glow', sides=16)]
    for side in (-1, 1):
        flank = lambda depth, base=h: sorted((side * (base - .001), side * (base + depth)))
        made.append(bevel(extruded('safety', [(-.040, .0655), (-.018, .0650), (-.018, .0715), (-.030, .0735), (-.041, .0735)], *flank(.0030), 'x', 'frame', 'steel'), .0007, 1))
        made.append(rod('takedown pin', (.0835, .0668), .0040, *flank(.0012), 'frame', 'steel', axis='x', sides=16))
        made.append(rod('trigger pin', d['triggerPivot'], .0024, *flank(.0006), 'frame', 'steel', axis='x', sides=12))
    made.append(bevel(extruded('slide stop', [(.004, .0660), (.050, .0650), (.050, .0700), (.018, .0730), (.004, .0735)], -h - .0026, -h + .001, 'x', 'frame', 'steel'), .0007, 1))
    made.append(rod('magazine catch', (.0335, .0470), .0046, -.0172, .0172, 'frame', 'steel', axis='x', sides=16))
    return made


def pose(d, back=0., hammer_turn=None, pull=0.):
    """Matrices per part in the gun frame. `back`: the slide's travel, 0 to 1."""
    turned = lambda pivot, degrees: Matrix.Translation((0, *pivot)) @ Matrix.Rotation(math.radians(degrees), 4, 'X') @ Matrix.Translation((0, -pivot[0], -pivot[1]))
    tilt = min(1., back / .12); hammer_turn = d['hammerCocked'] if hammer_turn is None else hammer_turn
    return {'frame': Matrix(), 'slide': Matrix.Translation((0, -d['stroke'] * back, 0)), 'hammer': turned(d['hammerPivot'], hammer_turn),
            'trigger': turned(d['triggerPivot'], -pull * d['triggerPull']),
            'barrel': Matrix.Translation((0, -.004 * tilt, 0)) @ turned((.07, .09), d['barrelDrop'] * tilt)}


def build(d):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    made = [*frame(d), *slide(d), *barrel(d), *hammer(d), *trigger(d)]
    for one in made:
        for polygon in one.data.polygons: polygon.use_smooth = True
        one.data.use_auto_smooth = True; one.data.auto_smooth_angle = math.radians(38)
    return made


def triangles(made):
    count = {}
    for one in made:
        one.data.calc_loop_triangles(); count[one['part']] = count.get(one['part'], 0) + len(one.data.loop_triangles)
    return count


COLOURS = {'steel': ((.56, .58, .60), .9, .30), 'dark': ((.060, .064, .072), .6, .42), 'polymer': ((.040, .042, .046), 0, .62), 'gold': ((.95, .62, .20), 1, .24),
           'accent': ((.60, .06, .035), .4, .4), 'brass': ((.85, .60, .22), 1, .3), 'copper': ((.75, .36, .20), 1, .35), 'inside': ((.018, .018, .020), .2, .7), 'glow': ((.1, 1, .55), 0, .4)}


def studio(size, target, distance, azimuth, elevation, span):
    scene = bpy.context.scene; scene.render.engine = 'CYCLES'; scene.cycles.samples = 48; scene.cycles.use_denoising = True
    scene.render.threads_mode = 'FIXED'; scene.render.threads = 4
    scene.render.resolution_x, scene.render.resolution_y = size; scene.view_settings.view_transform = 'Standard'
    if not scene.world:
        scene.world = bpy.data.worlds.new('w'); scene.world.use_nodes = True; scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.30, .32, .35, 1)
        for name, where, power, wide in (('key', (.5, .35, .7), 9, .5), ('fill', (.6, -.5, .15), 4, .6), ('back', (-.6, .2, .6), 6, .5)):
            light = bpy.data.lights.new(name, 'AREA'); light.energy = power; light.size = wide; lamp = bpy.data.objects.new(name, light)
            bpy.context.collection.objects.link(lamp); lamp.location = where; lamp.rotation_euler = (Vector((0, .05, .05)) - lamp.location).to_track_quat('-Z', 'Y').to_euler()
        camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); bpy.context.collection.objects.link(camera); scene.camera = camera
    camera = scene.camera; a, e = math.radians(azimuth), math.radians(elevation); camera.data.type = 'ORTHO'; camera.data.ortho_scale = span
    camera.location = Vector(target) + distance * Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat('-Z', 'Y').to_euler()


def coloured():
    for material in bpy.data.materials:
        rgb, metal, rough = COLOURS[material.name]; material.use_nodes = True; shader = material.node_tree.nodes['Principled BSDF']
        shader.inputs['Base Color'].default_value = (*rgb, 1); shader.inputs['Metallic'].default_value = metal; shader.inputs['Roughness'].default_value = rough
        if material.name == 'glow': shader.inputs['Emission Color'].default_value = (*rgb, 1); shader.inputs['Emission Strength'].default_value = 1.5


FRAME = (-.08, .21, -.09, .14)       # the marking sheets' span: y from, y to, z from, z to (procgun.sheets draws them)
PAINT = {'steel': ((156, 159, 164), .75, (205, 207, 210)), 'dark': ((47, 50, 56), .95, (128, 131, 136)), 'polymer': ((41, 42, 45), .25, (78, 79, 82)),
         'gold': ((196, 143, 58), .5, (232, 196, 120)), 'accent': ((146, 27, 20), .4, (190, 80, 66)), 'brass': ((186, 138, 62), .4, (226, 190, 120)),
         'copper': ((158, 86, 52), .3, (200, 130, 96)), 'inside': ((17, 17, 19), 0, (17, 17, 19)), 'glow': ((90, 255, 200), 0, (90, 255, 200))}


def linear(rgb): return tuple((c / 255 / 12.92 if c / 255 <= .04045 else ((c / 255 + .055) / 1.055) ** 2.4) for c in rgb)


def painted(material, sheets, target):
    """The colour a part's surface bakes: its paint, darker in corners, worn bright on edges, with the marking sheet of
    its side. The game lights a gun from a plain picture, so tops are painted a little lighter than undersides."""
    base, wear, worn = PAINT[material.name]; material.use_nodes = True; tree = material.node_tree; tree.nodes.clear(); links = tree.links
    def node(kind, inputs=(), **settings):
        made = tree.nodes.new('ShaderNode' + kind)
        for key, value in settings.items(): setattr(made, key, value)
        for index, value in inputs:
            if isinstance(value, bpy.types.NodeSocket): links.new(value, made.inputs[index])
            else: made.inputs[index].default_value = value
        return made
    math_ = lambda kind, a, b=0., clamp=False: node('Math', [(0, a), (1, b)], operation=kind, use_clamp=clamp).outputs[0]
    place = node('NewGeometry'); x, y, z = node('SeparateXYZ', [(0, place.outputs['Position'])]).outputs; nx, ny, nz = node('SeparateXYZ', [(0, place.outputs['Normal'])]).outputs
    soft = node('Bevel', [('Radius', .0014)], samples=8).outputs[0]
    edge = math_('MULTIPLY', math_('SUBTRACT', 1., node('VectorMath', [(0, soft), (1, place.outputs['True Normal'])], operation='DOT_PRODUCT').outputs['Value']), 7., True)
    closed = node('AmbientOcclusion', [('Distance', .012)], samples=16, only_local=True).outputs['AO']
    grain = node('TexNoise', [('Vector', place.outputs['Position']), ('Scale', 420.), ('Detail', 3.)]).outputs[0]
    broad = node('TexNoise', [('Vector', place.outputs['Position']), ('Scale', 45.), ('Detail', 4.)]).outputs[0]
    shade = math_('ADD', .72, math_('MULTIPLY', .28, closed)); shade = math_('MULTIPLY', shade, math_('ADD', .88, math_('MULTIPLY', .15, nz)))
    shade = math_('MULTIPLY', shade, math_('ADD', .86, math_('ADD', math_('MULTIPLY', .14, grain), math_('MULTIPLY', .16, broad))))
    where = node('CombineXYZ', [(0, math_('DIVIDE', math_('SUBTRACT', y, FRAME[0]), FRAME[1] - FRAME[0])), (1, math_('DIVIDE', math_('SUBTRACT', z, FRAME[2]), FRAME[3] - FRAME[2]))]).outputs[0]
    dark = light = 0.
    for side, sheet in zip((1., -1.), sheets):
        facing = math_('GREATER_THAN', math_('MULTIPLY', nx, side), .6)
        read = node('SeparateColor', [(0, node('TexImage', [(0, where)], image=sheet, extension='CLIP').outputs[0])]).outputs
        dark = math_('ADD', dark, math_('MULTIPLY', facing, read[0])); light = math_('ADD', light, math_('MULTIPLY', facing, read[1]))
    rub = math_('MULTIPLY', math_('MULTIPLY', edge, wear), math_('MULTIPLY', math_('SUBTRACT', math_('ADD', broad, math_('MULTIPLY', grain, .5)), .42), 2.2, True), True)
    mix = lambda f, a, b: node('MixRGB', [(0, f), (1, a), (2, b)]).outputs[0]
    colour = mix(rub, (*linear(base), 1), (*linear(worn), 1))
    if material.name in ('steel', 'dark', 'polymer'):                       # the sheets' marks belong to the outside, not the barrel under it
        colour = mix(math_('MULTIPLY', dark, .82), colour, (.004, .004, .005, 1)); colour = mix(math_('MULTIPLY', light, .85), colour, (.62, .62, .60, 1))
    if material.name not in ('inside', 'glow'):
        colour = node('VectorMath', [(0, colour), ('Scale', shade)], operation='SCALE').outputs[0]
    out = node('OutputMaterial'); links.new(node('Emission', [(0, colour)]).outputs[0], out.inputs[0])
    tree.nodes.active = node('TexImage', image=target)


def joined(made):
    """One object per moving part."""
    parts = {}
    for one in made: parts.setdefault(one['part'], []).append(one)
    for name, group in parts.items():
        bpy.ops.object.select_all(action='DESELECT')
        for one in group: one.select_set(True)
        bpy.context.view_layer.objects.active = group[0]; bpy.ops.object.join(); group[0].name = name; parts[name] = group[0]
        apply(group[0], 'WEIGHTED_NORMAL', keep_sharp=True, weight=80); apply(group[0], 'TRIANGULATE', keep_custom_normals=True)
    return parts


def mapped(parts):
    """One atlas for the whole gun; faces nobody looks at get a third of the room."""
    bpy.ops.object.select_all(action='DESELECT')
    for one in parts.values(): one.select_set(True)
    bpy.context.view_layer.objects.active = parts['frame']; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.004, area_weight=.2); bpy.ops.object.mode_set(mode='OBJECT')
    for one in parts.values():
        uv = one.data.uv_layers.active.data; hidden = {k for k, slot in enumerate(one.data.materials) if slot.name == 'inside'}
        for polygon in one.data.polygons:
            if polygon.material_index in hidden:
                for loop in polygon.loop_indices: uv[loop].uv *= .33
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, margin=.006); bpy.ops.object.mode_set(mode='OBJECT')


def bake(d, out, size=2048, samples=12):
    import numpy as np
    parts = joined(build(d)); mapped(parts); target = bpy.data.images.new('diffuse', size, size); scene = bpy.context.scene
    sheets = [bpy.data.images.load(str((out / f'sheet-{side}.png').resolve())) for side in ('right', 'left')]
    for sheet in sheets: sheet.colorspace_settings.name = 'Non-Color'
    for material in bpy.data.materials: painted(material, sheets, target)
    scene.render.engine = 'CYCLES'; scene.cycles.samples = samples; scene.render.threads_mode = 'FIXED'; scene.render.threads = 4
    bpy.ops.object.select_all(action='DESELECT')
    for one in parts.values(): one.select_set(True)
    bpy.context.view_layer.objects.active = parts['frame']; bpy.ops.object.bake(type='EMIT', margin=6, use_clear=True)
    target.filepath_raw = str((out / 'diffuse.png').resolve()); target.file_format = 'PNG'; target.save()
    rows = {}
    for name, one in parts.items():
        mesh = one.data; mesh.calc_normals_split(); mesh.calc_loop_triangles(); loops = np.array([t.loops[:] for t in mesh.loop_triangles])
        at = np.array([v.co[:] for v in mesh.vertices]); of = np.array([loop.vertex_index for loop in mesh.loops])
        rows[f'{name}_p'] = at[of[loops]]; rows[f'{name}_u'] = np.array([v.uv[:] for v in mesh.uv_layers.active.data])[loops]
        rows[f'{name}_n'] = np.array([t.split_normals for t in mesh.loop_triangles]).reshape(-1, 3, 3)
    np.savez(out / 'parts.npz', **rows)
    print('BAKED', json.dumps({name: len(rows[f'{name}_p']) for name in parts}))
    bpy.ops.wm.save_as_mainfile(filepath=str((out / 'gun.blend').resolve()))


def baked(out):
    """The baked gun opened again, wearing its texture as the game draws it."""
    bpy.ops.wm.open_mainfile(filepath=str((out / 'gun.blend').resolve())); image = bpy.data.images.load(str((out / 'diffuse.png').resolve()), check_existing=False)
    skin = bpy.data.materials.new('skin'); skin.use_nodes = True; tree = skin.node_tree; read = tree.nodes.new('ShaderNodeTexImage'); read.image = image
    tree.links.new(read.outputs[0], tree.nodes['Principled BSDF'].inputs['Base Color']); tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .6
    made = [bpy.data.objects[name] for name in ('frame', 'slide', 'barrel', 'hammer', 'trigger')]
    for one in made:
        one.data.materials.clear(); one.data.materials.append(skin)
        for polygon in one.data.polygons: polygon.material_index = 0
    return made


POSES = {'rest': {}, 'fired': {'back': .0, 'hammer_turn': 0., 'pull': 1.}, 'open': {'back': 1., 'hammer_turn': None, 'pull': 1.}}
VIEWS = {'right': (0, 4), 'three-quarter': (38, 24), 'left': (180, 4), 'front': (72, 12), 'rear': (-48, 26)}


def main():
    action, design, out = sys.argv[sys.argv.index('--') + 1:][:3]; out = Path(out); out.mkdir(parents=True, exist_ok=True)
    d = {**DESIGN, **json.loads(Path(design).read_text(encoding='utf-8'))}
    if action == 'bake': return bake(d, out, *((1024, 4) if 'draft' in sys.argv else ()))
    made = baked(out) if action == 'show' else build(d)
    if action == 'render': coloured()
    bpy.context.scene.render.film_transparent = action == 'show'
    print('TRIANGLES', json.dumps(triangles(made)))
    for shot in (sys.argv[sys.argv.index('--') + 4:] or ['rest:right', 'open:right', 'rest:three-quarter', 'open:three-quarter', 'rest:left', 'open:rear']):
        name, view = shot.split(':'); state = dict(POSES[name])
        if name == 'open': state['hammer_turn'] = d['hammerDown']
        matrices = pose(d, **state)
        for one in made: one.matrix_world = matrices[one.name if action == 'show' else one['part']]
        studio((1200, 800), (0, .055, .025), 1.2, *VIEWS[view], .36)
        bpy.context.scene.render.filepath = str((out / f'{name}-{view}.png').resolve()); bpy.ops.render.render(write_still=True)


if __name__ == '__main__': main()
