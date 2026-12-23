"""Blender worker: a pistol traced from a side-on catalogue picture, each moving part a solid of its own.

    blender -b --python-exit-code 1 --python tools/itemkit/procgun_traced.py -- OUTPUT_DIR [POSE:VIEW ...]

OUTPUT_DIR holds diffuse.png, written by `procgun skin` from the picture; the worker adds parts.npz, gun.blend and studio
pictures. The outlines below are in the picture's own pixels: its foreground cropped and scaled to 1900 across, the
muzzle at the right. The picture is the texture: a surface reads it at its own place, moved inward where it turns away
from the side, so tops and fronts take the colour of the edge next to them. The left side is the right one mirrored.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import procgun_blender as pb

HAMMERLI = {'scale': .315 / 1900, 'origin': (360, 775), 'bore': 155, 'stroke': 223, 'triggerPivot': (835, 392), 'triggerPull': 7.0, 'barrelBack': .004,
            'chrome': (((655, 742), (94, 262), .0104, .0022), ((742, 905), (164, 262), .0104, .0014), ((556, 655), (200, 262), .0104, .0014))}      # columns, rows, half width, cut: inside the closed slide's hollow
INSET = .0024                                                   # how far inside the edge a surface facing up or forward reads the picture
SWATCH = {'inside': 0, 'bore': 1, 'brass': 2, 'copper': 3, 'steel': 4}      # procgun.skin's squares under the picture
GRIP = [  # row, back edge, front edge, half thickness (mm): the picture's outline, the guard and the floor plate left out
    (372, 212, 716, 14.4), (385, 230, 716, 14.3), (400, 242, 716, 14.2), (430, 258, 716, 14.0), (460, 264, 716, 14.0), (490, 261, 716, 14.2), (520, 250, 716, 14.6),
    (550, 232, 716, 15.0), (580, 208, 706, 15.5), (610, 181, 660, 16.0), (640, 157, 607, 16.4), (670, 133, 589, 16.7), (700, 113, 583, 16.9), (730, 99, 581, 17.0),
    (752, 91, 583, 17.0), (768, 85, 578, 17.0), (790, 76, 563, 17.0), (820, 64, 537, 17.0), (850, 53, 516, 16.9), (880, 41, 499, 16.7), (910, 29, 482, 16.5),
    (940, 18, 470, 16.4), (970, 10, 457, 16.4), (1000, 10, 450, 16.6), (1030, 20, 448, 16.8), (1058, 40, 450, 17.0), (1074, 90, 453, 17.0), (1090, 150, 458, 17.0)]


class Traced:
    def __init__(self, d): self.d, self.k, (self.across, self.down) = d, d['scale'], d['origin']
    def at(self, x, row): return ((x - self.across) * self.k, (self.down - row) * self.k)
    def plate(self, name, points, half, part, material='skin', low=None):
        return pb.extruded(name, [self.at(*p) for p in points], -half if low is None else low, half, 'x', part, material)
    def block(self, x, half, rows, material='inside', part='', low=None):
        (a, top), (b, bottom) = self.at(x[0], rows[0]), self.at(x[1], rows[1]); return pb.box('c', (-half if low is None else low, half), (a, b), (bottom, top), part, material)
    def tube(self, name, row, radius, x, part, material='skin', sides=24): return pb.rod(name, (0, self.at(0, row)[1]), radius, self.at(x[0], 0)[0], self.at(x[1], 0)[0], part, material, sides=sides)
    def knob(self, name, centre, radius, base, height, part='frame', sides=18):
        return [pb.bevel(pb.rod(name, self.at(*centre), radius * self.k, *sorted((s * (base - .002), s * (base + height))), part, 'skin', axis='x', sides=sides), .0006, 1) for s in (-1, 1)]
    def button(self, name, x, rows, base, height, part='frame'):
        return [pb.bevel(self.block(x, max(ends), rows, 'skin', part, min(ends)), .0011) for ends in ((s * (base - .002), s * (base + height)) for s in (-1, 1))]
    def sloped(self, made, half, inward, rows):
        """Both upper edges cut to a slope: `inward` metres off the top's half width, over these rows."""
        (_, top), (_, low) = self.at(0, rows[0]), self.at(0, rows[1])
        return pb.cut(made, *(pb.extruded('c', [(s * (half - inward), top), (s * (half - inward), top + .02), (s * (half + .01), top + .02), (s * (half + .01), low), (s * half, low)], -.2, .5, 'y', '', 'skin') for s in (-1, 1)))


def grip(t):
    around, verts = 36, []
    for row, back, front, thick in reversed(GRIP):
        (a, z), (b, _) = t.at(back, row), t.at(front, row); middle, reach = (a + b) / 2, (b - a) / 2
        for i in range(around):
            angle = 2 * math.pi * i / around; c, s = math.cos(angle), math.sin(angle)
            verts.append((thick / 1000 * math.copysign(abs(s) ** (2 / 3), s), middle + reach * math.copysign(abs(c) ** (2 / 3), c), z))
    n = len(GRIP); faces = [tuple(range(around)), tuple(range((n - 1) * around, n * around))]
    faces += [(i * around + j, i * around + (j + 1) % around, (i + 1) * around + (j + 1) % around, (i + 1) * around + j) for i in range(n - 1) for j in range(around)]
    return pb.solid('grip', verts, faces, 'frame', 'skin')


def hammerli(t):
    """The silver rear is the slide; the silver front, the dark frame and the grip stand still. The picture shows no
    hammer. The slide's travel opens a gap behind the front housing, where the case comes out."""
    made = [grip(t)]; k = t.k
    front = t.plate('housing', [(738, 68), (1866, 68), (1875, 80), (1875, 321), (1229, 321), (1195, 280), (1142, 268), (1173, 158), (750, 158), (738, 148)], .0168, 'frame')
    t.sloped(front, .0168, .0072, (66, 124))
    pb.cut(front, t.tube('c', t.d['bore'], .0108, (700, 1868), '', 'inside'), t.tube('c', t.d['bore'], .0101, (1700, 1950), '', 'skin'))
    for low, high in ((1520, 1597), (1604, 1667), (1676, 1742)):
        for s in (-1, 1): pb.cut(front, pb.extruded('c', [t.at(*p) for p in ((low, 188), (high - 14, 188), (high, 119), (low + 14, 119))], *sorted((s * .006, s * .03)), 'x', '', 'inside'))
    made.append(pb.bevel(front, .0010))
    made.append(pb.bevel(t.plate('rail', [(1205, 312), (1875, 312), (1875, 330), (1847, 376), (1212, 376)], .0142, 'frame'), .0014))
    body = t.plate('body', [(50, 266), (1190, 266), (1230, 326), (1230, 370), (1205, 387), (215, 387), (196, 371), (62, 370), (40, 348), (44, 300)], .0150, 'frame')
    pb.cut(body, t.block((540, 1100), .0108, (200, 285)))
    made.append(pb.bevel(body, .0020))
    guard = t.plate('guard', [(690, 350), (1190, 350), (1172, 390), (1148, 402), (1064, 552), (1036, 598), (1004, 612), (745, 612), (680, 602)], .0078, 'frame')
    pb.cut(guard, t.plate('c', [(716, 388), (1046, 388), (1070, 398), (1077, 424), (1070, 450), (1002, 562), (976, 579), (770, 579), (735, 552), (716, 480)], .03, '', 'skin'))
    made.append(pb.bevel(guard, .0016))
    made.append(pb.bevel(t.plate('floor plate', [(7, 974), (104, 1014), (446, 1078), (467, 1092), (449, 1138), (100, 1077), (20, 1045)], .0180, 'frame'), .0020))
    made += t.knob('front pin', (825, 320), 37, .0150, .0014) + t.knob('screw', (525, 335), 25, .0150, .0006) + t.knob('catch pin', (632, 473), 30, .0140, .0012) + t.knob('grip screw', (158, 937), 23, .0152, .0010)
    made += t.button('takedown', (903, 1057), (295, 345), .0150, .0016) + t.button('magazine catch', (607, 683), (520, 570), .0142, .0022)
    made += [pb.bevel(t.plate('front sight', [(1718, 74), (1764, 17), (1816, 17), (1851, 50), (1853, 74)], .0030, 'frame'), .0006, 1), t.tube('plug', 272, .0070, (1860, 1888), 'frame', sides=20)]
    made += [t.block((560, 1100), .0104, (226, 284), 'bore', 'frame'), t.tube('round', t.d['bore'], .0055, (575, 652), 'frame', 'brass', sides=14), pb.bevel(t.tube('bullet', t.d['bore'], .0045, (650, 688), 'frame', 'copper', sides=14), .0018)]

    slide = t.plate('slide', [(100, 68), (728, 68), (732, 76), (732, 142), (752, 162), (906, 162), (882, 265), (62, 265), (50, 240), (76, 108)], .0162, 'slide')
    t.sloped(slide, .0162, .0070, (66, 122))
    pb.cut(slide, t.block((545, 950), .0110, (92, 300)))
    made.append(pb.bevel(slide, .0010))
    sight = t.plate('rear sight', [(136, 90), (136, 46), (152, 3), (205, 3), (213, 20), (328, 32), (343, 48), (343, 90)], .0100, 'slide')
    pb.cut(sight, t.block((100, 240), .0021, (-20, 24), 'skin')); made.append(pb.bevel(sight, .0007, 1))

    barrel = t.tube('barrel', t.d['bore'], .0098, (692, 1898), 'barrel', sides=28)
    pb.cut(barrel, t.tube('c', t.d['bore'], .0056, (1740, 1950), '', 'inside', sides=20), t.tube('c', t.d['bore'], .0058, (600, 760), '', 'inside', sides=20)); made.append(pb.bevel(barrel, .0012))
    made.append(pb.bevel(t.plate('breech', [(909, 162), (1170, 162), (1140, 266), (885, 266)], .0152, 'barrel'), .0008))
    blade = t.plate('trigger', [(760, 380), (858, 380), (843, 420), (824, 465), (815, 515), (822, 573), (792, 577), (755, 555), (730, 520), (722, 480), (732, 435)], .0052, 'trigger')
    made.append(pb.bevel(blade, .0014))
    return made


def pose(t, back=0., pull=0.):
    y, z = t.at(*t.d['triggerPivot']); turn = Matrix.Translation((0, y, z)) @ Matrix.Rotation(math.radians(-pull * t.d['triggerPull']), 4, 'X') @ Matrix.Translation((0, -y, -z))
    return {'frame': Matrix(), 'slide': Matrix.Translation((0, -t.d['stroke'] * t.k * back, 0)), 'barrel': Matrix.Translation((0, -t.d['barrelBack'] * min(1., back * 6), 0)), 'trigger': turn}


def corners(t, one):
    """Positions, normals and picture places of every triangle corner."""
    mesh = one.data; mesh.calc_normals_split(); mesh.calc_loop_triangles(); tris = mesh.loop_triangles
    p = np.array([v.co[:] for v in mesh.vertices])[np.array([x.vertices[:] for x in tris])]; n = np.array([x.split_normals for x in tris]).reshape(-1, 3, 3); names = [m.name for m in mesh.materials]
    inward = p[..., 1:] - INSET * n[..., 1:] * (1 - np.abs(n[..., :1])); u = np.stack([(inward[..., 0] / t.k + t.across) / 1900, 1 - (t.down - inward[..., 1] / t.k) / 1900], -1)      # the picture fills the width from the top
    for i, x in enumerate(tris):
        name = names[x.material_index]
        if n[i, :, 2].min() > .97 and p[i, :, 2].min() > t.at(0, 78)[1] and one.name != 'barrel' and abs(p[i, :, 2] - t.at(0, 68)[1]).max() < .0015: name = 'steel'      # the flat top: the picture has only its bright edge
        if name == 'skin' and one.name == 'barrel' and t.at(745, 0)[0] < p[i, :, 1].mean() < t.at(1866, 0)[0] and np.hypot(p[i, :, 0], p[i, :, 2] - t.at(0, t.d['bore'])[1]).max() < .0105: name = 'bore'      # behind the windows: their painted edges would slide with it
        if name in SWATCH: u[i] = np.stack([(SWATCH[name] + .1 + .8 * np.clip((p[i, :, 1] + .06) / .34, 0, 1)) / 5, .05 + .2 * np.clip((p[i, :, 2] + p[i, :, 0]) / .15, 0, 1)], -1)
    return p, n, u


def main():
    argv = [a for a in sys.argv[sys.argv.index('--') + 1:] if a != 'quick']; quick = 'quick' in sys.argv; out = Path(argv[0]); bpy.ops.wm.read_factory_settings(use_empty=True); t = Traced(HAMMERLI); made = hammerli(t)
    for one in made:
        for polygon in one.data.polygons: polygon.use_smooth = True
        one.data.use_auto_smooth = True; one.data.auto_smooth_angle = math.radians(38)
    parts = pb.joined(made); rows = {}
    image = bpy.data.images.load(str((out / 'diffuse.png').resolve())); skin = bpy.data.materials.new('worn'); skin.use_nodes = True; tree = skin.node_tree; read = tree.nodes.new('ShaderNodeTexImage'); read.image = image
    shader = tree.nodes['Principled BSDF']; tree.links.new(read.outputs[0], shader.inputs['Base Color']); shader.inputs['Roughness'].default_value = .6
    for name, one in parts.items():
        p, n, u = corners(t, one); rows.update({f'{name}_p': p, f'{name}_n': n, f'{name}_u': u}); mesh = one.data; layer = mesh.uv_layers.active or mesh.uv_layers.new()
        for tri, place in zip(mesh.loop_triangles, u):
            for loop, at in zip(tri.loops, place): layer.data[loop].uv = at
        mesh.materials.clear(); mesh.materials.append(skin)
        for polygon in mesh.polygons: polygon.material_index = 0
    np.savez(out / 'parts.npz', **rows); y, z = t.at(1898, t.d['bore']); pivot = t.at(*t.d['triggerPivot']); lift = lambda *p: [round(v, 6) for v in t.at(*p)]
    (out / 'design.json').write_text(json.dumps({
        'stroke': t.d['stroke'] * t.k, 'triggerPull': t.d['triggerPull'], 'barrelDrop': 0., 'barrelBack': t.d['barrelBack'], 'triggerPivot': pivot, 'barrelPivot': (0., z), 'boreZ': z, 'muzzle': y, 'boreRadius': .0056,
        'casePort': t.at(610, 0)[0], 'chrome': [[[lift(a, 0)[0], lift(b, 0)[0]], [lift(0, low)[1], lift(0, top)[1]], half, cut] for (a, b), (top, low), half, cut in t.d['chrome']], 'shadow': [[.0165, [lift(50, 0)[0], lift(1898, 0)[0]], [lift(0, 376)[1], lift(0, 68)[1]], 0], [.0165, [-.036, .036], [lift(0, 1090)[1], lift(0, 380)[1]], .40],
                                              [.0078, [lift(700, 0)[0], lift(1090, 0)[0]], [lift(0, 612)[1], lift(0, 380)[1]], 0]]}, indent=1), encoding='utf-8')
    print('TRIANGLES', json.dumps({name: len(rows[f'{name}_p']) for name in parts})); bpy.ops.wm.save_as_mainfile(filepath=str((out / 'gun.blend').resolve()))
    scene = bpy.context.scene; scene.render.film_transparent = True
    for shot in argv[1:] or ['rest:right', 'open:right', 'rest:three-quarter', 'open:three-quarter', 'rest:left', 'open:rear']:
        name, view = shot.split(':'); matrices = pose(t, *((1., 1.) if name == 'open' else (0., 0.)))
        for part, one in parts.items(): one.matrix_world = matrices[part]
        pb.studio((1200, 800), (0, (t.at(950, 0)[0]), t.at(0, 570)[1]), 1.2, *((0, 0) if view == 'right' else pb.VIEWS[view]), .36)
        if quick: scene.cycles.samples = 8; scene.render.resolution_percentage = 70
        scene.render.filepath = str((out / f'{name}-{view}.png').resolve()); bpy.ops.render.render(write_still=True)


if __name__ == '__main__': main()
