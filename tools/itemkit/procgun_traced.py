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

HAMMERLI = {'scale': .315 / 1900, 'origin': (342, 836), 'bore': 155, 'stroke': 223, 'triggerPivot': (835, 392), 'triggerPull': 7.0, 'barrelBack': .004,
            'chrome': (((655, 742), (94, 262), .0104, .0022), ((742, 905), (164, 262), .0104, .0014), ((556, 655), (200, 262), .0104, .0014))}      # columns, rows, half width, cut: inside the closed slide's hollow
INSET = .0024                                                   # how far inside the edge a surface facing up or forward reads the picture
SWATCH = {'inside': 0, 'bore': 1, 'brass': 2, 'copper': 3, 'steel': 4}      # procgun.skin's squares under the picture
CUT = .0078                                                     # off a bright bar's upper edges, to stay under a slide's slopes
GRIP = [  # row, back edge, front edge, half thickness (mm): the picture's outline, the guard and the floor plate left out
    (372, 212, 716, 14.4), (385, 230, 716, 14.3), (400, 242, 716, 14.2), (430, 258, 716, 14.0), (460, 264, 716, 14.0), (490, 261, 716, 14.2), (520, 250, 716, 14.6),
    (550, 232, 716, 15.0), (580, 208, 706, 15.5), (610, 181, 660, 16.0), (640, 157, 607, 16.4), (670, 133, 589, 16.7), (700, 113, 583, 16.9), (730, 99, 581, 17.0),
    (752, 91, 583, 17.0), (768, 85, 578, 17.0), (790, 76, 563, 17.0), (820, 64, 537, 17.0), (850, 53, 516, 16.9), (880, 41, 499, 16.7), (910, 29, 482, 16.5),
    (940, 18, 470, 16.4), (970, 10, 457, 16.4), (1000, 10, 450, 16.6), (1030, 20, 448, 16.8), (1058, 40, 450, 17.0), (1074, 90, 453, 17.0), (1090, 150, 458, 17.0)]


class Traced:
    def __init__(self, d): self.d, self.k, (self.across, self.down) = d, d['scale'], d['origin']; self.sheet = d.get('sheet', 1900)      # the texture's width in the picture's pixels
    def at(self, x, row): return ((x - self.across) * self.k, (self.down - row) * self.k)
    def plate(self, name, points, half, part, material='skin', low=None):
        return pb.extruded(name, [self.at(*p) for p in points], -half if low is None else low, half, 'x', part, material)
    def block(self, x, half, rows, material='inside', part='', low=None):
        (a, top), (b, bottom) = self.at(x[0], rows[0]), self.at(x[1], rows[1]); return pb.box('c', (-half if low is None else low, half), (a, b), (bottom, top), part, material)
    def tube(self, name, row, radius, x, part, material='skin', sides=24): return pb.rod(name, (0, self.at(0, row)[1]), radius, self.at(x[0], 0)[0], self.at(x[1], 0)[0], part, material, sides=sides)
    def knob(self, name, centre, radius, base, height, part='frame', sides=18):
        return [pb.bevel(pb.rod(name, self.at(*centre), radius * self.k, *sorted((s * (base - .002), s * (base + height))), part, 'skin', axis='x', sides=sides if radius * self.k < .020 else 44), .0006, 1) for s in (-1, 1)]
    def button(self, name, x, rows, base, height, part='frame'):
        return [pb.bevel(self.block(x, max(ends), rows, 'skin', part, min(ends)), .0011) for ends in ((s * (base - .002), s * (base + height)) for s in (-1, 1))]
    def sloped(self, made, half, inward, rows, up=1):
        """Both upper edges (lower with up=-1) cut to a slope: `inward` metres off the top's half width, over these rows."""
        (_, top), (_, low) = self.at(0, rows[0]), self.at(0, rows[1])
        return pb.cut(made, *(pb.extruded('c', [(s * (half - inward), top), (s * (half - inward), top + .02 * up), (s * (half + .01), top + .02 * up), (s * (half + .01), low), (s * half, low)], -.2, .5, 'y', '', 'skin') for s in (-1, 1)))


def grip(t, rows=GRIP, name='grip'):
    around, verts = 36, []
    for row, back, front, thick, *round_off in reversed(rows):
        e = round_off[0] if round_off else 2 / 3
        (a, z), (b, _) = t.at(back, row), t.at(front, row); middle, reach = (a + b) / 2, (b - a) / 2
        for i in range(around):
            angle = 2 * math.pi * i / around; c, s = math.cos(angle), math.sin(angle)
            verts.append((thick / 1000 * math.copysign(abs(s) ** e, s), middle + reach * math.copysign(abs(c) ** e, c), z))
    n = len(rows); faces = [tuple(range(around)), tuple(range((n - 1) * around, n * around))]
    faces += [(i * around + j, i * around + (j + 1) % around, (i + 1) * around + (j + 1) % around, (i + 1) * around + j) for i in range(n - 1) for j in range(around)]
    return pb.solid(name, verts, faces, 'frame', 'skin')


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


def loop_plate(t, name, loops, half, part, bevel=0., material='skin'):
    """Plates over an area's outer outlines, its holes cut through."""
    made = [t.plate(name, points, half, part, material) for points in loops['outer']]
    for one in made:
        for hole in loops['holes']: pb.cut(one, t.plate('c', hole, .05, '', 'inside'))
        if bevel: pb.bevel(one, bevel)
    return made


def recreated(t):
    """A pistol of traced_pistols: its picture's outline, cut along the parts, each part as thick as the published gun's."""
    d, k, plates, wall = t.d, t.k, t.d['plates'], t.d['wall']; slide, housing, body, thick = (v / 1000 for v in d['half']); travel = d['stroke']; radius, inner, tip = d['barrel']; bore = d['bore']; slope = .0095 / k
    top = d['top']; edge = d['port'][0][0] if 'port' in d else d['gap'][0]; hollow = slide - wall; made = []; opened = min(x for x, _ in d['port']) if 'port' in d else edge
    for key, half, bevel in (('body', body, .0014), ('guard', .0085, .0014), ('floor', thick + .0004, .0016), ('trigger', .0052, .0010), ('hammer', .0048, .0010), *((key, half, .0012) for key, half, _ in d.get('extras', []))):
        if key in plates: made += loop_plate(t, key, plates[key], half, key if key in ('trigger', 'hammer') else 'slide' if key.startswith('slide ') else 'frame', bevel)
    if 'housing' in plates:
        for one in loop_plate(t, 'housing', plates['housing'], housing, 'frame'):
            t.sloped(one, housing, housing * .42, (top - 2, top + slope)); pb.cut(one, t.tube('c', bore, radius * k + .0004, (inner - 40, 1950), '', 'inside')); made.append(pb.bevel(one, .0010))
    for i, (part, half, _) in enumerate(d['sights']): made += loop_plate(t, 'sight', plates[f'sight {i}'], half, part, .0007)

    end = d['sleeve'] + 2 if 'sleeve' in d and 'housing' not in d else 1900; low = d['rows'][1] + 40; radius = barrel_radius(d, k) / k; back = opened - travel - 10
    def hollowed(half, name, x, part, material, lower=0.):
        """A prism along the bore, its upper edges sloped as the slide's."""
        (a, z), (b, bottom) = t.at(x[0], top), t.at(x[1], low); z -= wall + lower; inward = slide * .42; drop = .0095
        return pb.extruded(name, [(-half, bottom), (half, bottom), (half, z - drop), (half - inward, z), (inward - half, z), (-half, z - drop)], a, b, 'y', part, material)
    for one in loop_plate(t, 'slide', plates['slide'], slide, 'slide'):
        t.sloped(one, slide, slide * .42, (top - 2, top + slope)); low_end = d.get('dip'); break_at = low_end[0] if low_end else end; pb.cut(one, hollowed(hollow, 'c', (back, break_at), '', 'inside'))
        if low_end: pb.cut(one, hollowed(hollow, 'c', (break_at - 1, end), '', 'inside', (low_end[1] - top) * k))
        if end < 1900: pb.cut(one, t.tube('c', bore, radius * k + .0007, (end - 60, 1950), '', 'inside'))
        if 'port' in d: pb.cut(one, t.plate('c', d['port'], .05, '', 'inside'))
        made.append(pb.bevel(one, .0009))
    if 'hood' in plates:
        for one in loop_plate(t, 'hood', plates['hood'], hollow - .0004, 'barrel'):
            z = top + wall / k; t.sloped(one, hollow - .0004, slide * .42, (z, z + slope)); made.append(pb.bevel(one, .0006, 1))
    barrel = t.tube('barrel', bore, radius * k, (inner, tip), 'barrel', sides=28); rings = [t.tube('ring', bore, d['ring'][0] * k, d['ring'][1:], 'barrel', sides=28)] if 'ring' in d else []
    for one in (barrel, *rings): made.append(pb.bevel(pb.cut(one, t.tube('c', bore, d['caliber'], (1700, 1950), '', 'inside', sides=20)), .0010))
    high, deep = d['rows']; made.append(t.block((back + 4, inner + 40), hollow - .0014, (deep - 10, deep + 24), 'bore', 'frame'))                 # the floor under the chamber
    made += [t.tube('round', high + .0052 / k, .0042, (opened - .92 * travel, opened - .50 * travel), 'frame', 'brass', sides=14), pb.bevel(t.tube('bullet', high + .0052 / k, .0036, (opened - .51 * travel, opened - .40 * travel), 'frame', 'copper', sides=14), .0014)]
    made.append(t.block((back + 4, opened - .40 * travel), .0012, (high, deep), 'bore', 'frame'))      # behind the round: no daylight from side to side
    base = lambda on: (d['sights'][int(on[6:])][1], d['sights'][int(on[6:])][0]) if on.startswith('sight ') else (slide, 'slide') if on in ('slide', 'hood') else (housing, 'frame') if on == 'housing' else (thick - .0004, 'frame') if on in ('grip', 'floor') else (dict((key, half) for key, half, _ in d.get('extras', [])).get(on, body), 'frame')
    for x, y, r, height, on in d['knobs']: half, part = base(on); made += t.knob('knob', (x, y), r, half, height, part)
    for x, rows, height, on in d['buttons']: half, part = base(on); made += t.button('button', x, rows, half, height, part)
    made.append(grip(t, grip_rows(d, body, thick)))
    return made


def lathe(name, z, rings, part, material='skin', sides=28, x=0., start=0.):
    """A closed solid round the bore's direction: (y, radius) rings about (x, z), the first corner `start` degrees over the right side."""
    spot = lambda i, r: (x + r * math.cos(2 * math.pi * i / sides + math.radians(start)), z + r * math.sin(2 * math.pi * i / sides + math.radians(start)))
    verts = [(a, y, b) for y, r in rings for a, b in (spot(i, r) for i in range(sides))]; n = len(rings); at = lambda i, j: i * sides + j % sides
    return pb.solid(name, verts, [tuple(range(sides)), tuple(range((n - 1) * sides, n * sides))] + [(at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j)) for i in range(n - 1) for j in range(sides)], part, material)


def flute(d):
    """(radius of the cylinder where a flute runs, flute's cutter radius, depth) in metres: at a six-sided cylinder a flute lies in the flat."""
    k = d['scale']; face = d['cylinder'][3] * k * (math.cos(math.pi / 6) if len(d['cylinder']) > 4 else 1.); half = d['flutes'][1] * k; depth = .0036
    return face, (half ** 2 + depth ** 2) / (2 * depth), depth


def revolver(t):
    """A revolver of traced_pistols: the frame with a window, in it the cylinder with six equal sixths. The chambers lie between the flutes, one of
    them behind the barrel."""
    d, k, plates = t.d, t.k, t.d['plates']; barrel, body, thick = (v / 1000 for v in d['half']); a, b, row, radius, *sides = d['cylinder']; sides = sides[0] if sides else 48; bore = d['bore']; z = t.at(0, row)[1]; r = radius * k; y = lambda x: t.at(x, 0)[0]; made = []
    for key, half, bevel in (('tang', body, .0024), ('guard', d.get('guardHalf', .0085), .0016), ('trigger', .0046, .0010), ('hammer', .0048, .0010), *((key, half, .0016) for key, half, _ in d.get('extras', []))):
        if key in plates and key != 'body': made += loop_plate(t, key, plates[key], half, key if key in ('trigger', 'hammer') else 'frame', bevel)
    upper, lower, bottom = d['slopes']
    for one in loop_plate(t, 'body', plates['body'], body, 'frame'): t.sloped(one, body, body * .42, (d['top'] - 2, upper)); made.append(pb.bevel(one, .0016))
    if sides != 6: made.append(t.plate('dark', [(x + (6 if x > a else -6), line + (6 if line > row else -6)) for x, line in d['window']], .0010, 'frame', 'bore'))      # no daylight round the cylinder
    for one in loop_plate(t, 'housing', plates['housing'], barrel, 'frame'):
        t.sloped(one, barrel, barrel * .5, (d['top'] - 2, upper))
        if lower: t.sloped(one, barrel, barrel * .5, (bottom + 2, lower), -1)
        pb.cut(one, t.tube('c', bore, d['barrel'][0] * k + .0002, (1700, 1950), '', 'inside')); made.append(pb.bevel(one, .0012))
    for i, (part, half, _) in enumerate(d['sights']): made += loop_plate(t, 'sight', plates[f'sight {i}'], half, part, .0007)
    made.append(pb.bevel(pb.cut(t.tube('barrel', bore, d['barrel'][0] * k, (1690, d['barrel'][2]), 'frame', sides=28), t.tube('c', bore, d['caliber'], (1700, 1950), '', 'inside', sides=20)), .0012))
    for count, rings in d.get('drums', []): made.append(pb.bevel(lathe('drum', z, [(y(x), v * k) for x, v in rings], 'frame', sides=count, start=30. if count == 6 else 0.), .0008))
    ends = min(x for x, _ in d['window']), max(x for x, _ in d['window']); inner = r * .80
    made += [lathe('back', z, [(y(ends[0] - 4), inner), (y(a) - .0022, inner)], 'frame', 'bore'), lathe('front', z, [(y(b) + .0008, r * .42), (y(ends[1] + 4), r * .42)], 'frame', 'bore', sides=20)]

    drum = lathe('cylinder', z, [(y(a), r - .0012), (y(a) + .0012, r), (y(b) - .0016, r), (y(b), r - .0016)], 'cylinder', sides=sides, start=30. if sides == 6 else 0.); face, wide, deep = flute(d); chamber = .60 * r; round_ = min(.0054, .24 * r)
    for i in range(6):
        c, s = math.cos(math.radians(60 * i)), math.sin(math.radians(60 * i)); out = face - deep + wide; begin = y(d['flutes'][0]); half = d['flutes'][1] * k
        pb.cut(drum, lathe('c', z + s * out, [(begin, wide - deep + .0002), (begin + .35 * half, wide - .45 * deep), (begin + .9 * half, wide - .10 * deep), (begin + 1.6 * half, wide), (y(b) + .01, wide)], '', 'skin', 24, c * out, 60 * i + 7.5))
    for i in range(6):
        c, s = (chamber * f(math.radians(30 + 60 * i)) for f in (math.cos, math.sin)); pb.cut(drum, lathe('c', z + s, [(y(b) - .005, round_), (y(b) + .01, round_)], '', 'inside', 14, c))
        made += [lathe('bullet', z + s, [(y(b) - .0052, round_ - .0004), (y(b) - .0035, round_ - .0006), (y(b) - .0012, round_ * .45)], 'cylinder', 'copper', 10, c), lathe('case', z + s, [(y(a) - .0014, round_ + .0006), (y(a) + .001, round_ + .0006)], 'cylinder', 'brass', 14, c)]
    made.append(drum)
    base = lambda on: d['sights'][int(on[6:])][1] if on.startswith('sight ') else barrel if on == 'housing' else thick - .0004 if on == 'grip' else dict((key, half) for key, half, _ in d.get('extras', [])).get(on, body)
    for x, line, size, height, on in d['knobs']: made += t.knob('knob', (x, line), size, base(on), height)
    made.append(grip(t, grip_rows(d, body, thick)))
    return made


RIGHT = ('slide bolt', 'slide rod', 'slide handle')


def solids(key, part, one, inner, outer, raised):
    """The solids (low, high, part) of an area. A bolt opens on the right only, where the case comes out (user, 2026-12-24:
    "moving parts may be on the wrong side"): its left half stands with the frame and keeps that side shut, and a raised
    handle is on the right alone. `both` moves an area on both sides, as a handle on the left or over the top does."""
    right = key in RIGHT and part == 'slide' and not one.get('both')
    if raised: return [(inner, outer, part), *(() if right else ((-outer, -inner, part),))]
    return [(0., outer, part), (-outer, 0., 'frame')] if right else [(inner, outer, part)]


def pitch(belt): first, last, count = belt['rows']; return (last - first) / (count - 1)


def rounds(t):
    """A hanging `belt` on both sides: (case's back, its neck, the tip), rows (first, last, count), radius in pixels, `out` mm from the middle.
    One more round, that the picture does not show, waits under the last one behind a thicker part (`spare`: 0 where there is none); the first goes up behind another one."""
    belt = t.d['belt']; (back, neck, tip), r, made = belt['x'], belt['radius'], []; y = lambda x: t.at(x, 0)[0]; step = pitch(belt)
    for i in range(belt['rows'][2] + belt.get('spare', 1)):
        z = t.at(0, belt['rows'][0] + i * step)[1]; skins = ('skin', 'skin') if i < belt['rows'][2] else ('brass', 'copper')
        for s in (-1, 1):
            x = s * belt['out'] / 1000; made.append(lathe('round', z, [(y(back), r * t.k), (y(neck), r * t.k), (y(neck + .15 * (tip - neck)), .72 * r * t.k)], 'belt', skins[0], 12, x))
            made.append(lathe('bullet', z, [(y(neck + .1 * (tip - neck)), .66 * r * t.k), (y(neck + .55 * (tip - neck)), .6 * r * t.k), (y(tip), .15 * r * t.k)], 'belt', skins[1], 10, x))
    return made


def core(ring, n, bore):
    """The radius and look of the core within a ring of `n` tubes. Between barrels nothing may stand out: a bright core glints there as a broken line."""
    return (ring * math.cos(math.pi / n), 'inside') if bore else (ring, 'steel')


def housed(t):
    """A gun of traced_pistols whose housing stands still: plates over its areas, hollowed where something moves in them, and
    round pieces about their own rows. The parts of the `slide` are a bolt, a pump, a barrel or a pair of contacts."""
    d, k, plates = t.d, t.k, t.d['plates']; body, thick = (v / 1000 for v in d['half']); made = []; y = lambda x: t.at(x, 0)[0]; z = lambda row: t.at(0, row)[1]
    specs = {key: (part, half, one) for key, part, half, one in d['areas']} | {'body': ('frame', d['half'][0], {'slope': d.get('slope'), 'bevel': 1.4}), 'guard': ('frame', 1000 * d.get('guardHalf', .0085), {'bevel': 1.4}), 'trigger': ('trigger', 1000 * d.get('triggerHalf', .0052), {'bevel': 1.0})}
    slots = [(points, min(one_half) / 1000 - .002, one['slot'] if isinstance(one['slot'], str) else 'body') for key, _, one_half, one in d['areas'] if one.get('slot') for points in plates.get(key, {'outer': []})['outer']]      # what a handle on the right covers at rest: a dark slot, not the picture of itself
    bed = d.get('belt', {}).get('bed'); beds = [] if bed is None else [(low, high) for low, high in ((bed[4] / 1000, .05), (-.05, -bed[4] / 1000))]      # (columns, rows, half width) of the dark well the belt hangs in
    def cavity(x, rows, half, off=.4):
        h, c, low, top = half / 1000, off / 1000, z(rows[1]), z(rows[0]); return pb.extruded('c', [(-h, low), (h, low), (h, top - c), (h - c, top), (c - h, top), (-h, top - c)], y(x[0]), y(x[1]), 'y', '', 'inside')
    for key, (part, half, one) in specs.items():
        inner, outer = (half[1] / 1000, half[0] / 1000) if isinstance(half, list) else (-half / 1000, half / 1000); wide = outer
        for points in plates.get(key, {'outer': []})['outer']:
            for low, high, part in solids(key, part, one, inner, outer, isinstance(half, list)):
                solid = t.plate(key, points, high, part, low=low); holes = [*plates[key]['holes'], *one.get('holes', [])]
                for hole in holes: pb.cut(solid, t.plate('c', hole, .05, '', 'inside'))
                if one.get('slope'): t.sloped(solid, wide, wide * one['slope'][2], (one['slope'][0] - 2, one['slope'][1]))
                if one.get('under'): t.sloped(solid, wide, wide * one['under'][2], (one['under'][0] + 2, one['under'][1]), -1)
                for spec in d.get('hollows', {}).get(key, []): pb.cut(solid, cavity(*spec))
                for points, depth in (slot[:2] for slot in slots if slot[2] == key): pb.cut(solid, t.plate('c', points, .05, '', 'inside', low=depth))
                if key in d.get('belt', {}).get('in', ()):
                    for low, high in beds: pb.cut(solid, t.plate('c', [(bed[0], bed[2]), (bed[1], bed[2]), (bed[1], bed[3]), (bed[0], bed[3])], high, '', 'inside', low=low))
                made.append(pb.bevel(solid, one.get('bevel', 1.0) / 1000))
    if 'belt' in d: made += rounds(t)
    for part, row, rings, bore, *more in d.get('tubes', []):
        deep, material, sides = (*more, *(None, 'skin', 28)[len(more):]); grow = 1 / math.cos(math.pi / sides) if sides < 12 else 1.
        solid = lathe('tube', z(row), [(y(x), r * k * grow) for x, r in rings], part, material, sides, start=180 / sides if sides < 12 else 0.)
        if bore: pb.cut(solid, t.tube('c', row, bore / 1000, (deep or 1700, 1960), '', 'inside', sides=20))
        made.append(pb.bevel(solid, .0007))
    for part, x, row, radius, out in d.get('balls', []):      # a bolt handle's: on the right alone
        y0, r = y(x), radius * k; made.append(lathe('ball', z(row), [(y0 + r * math.sin(math.radians(a)), max(.0004, r * math.cos(math.radians(a)))) for a in range(-90, 91, 20)], part, sides=16, x=out / 1000))
    for part, row, radius, x in d.get('rods', []): made.append(pb.bevel(t.tube('rod', row, radius / 1000, x, part, 'steel'), .0007))      # inside the housing at rest: the picture does not show them
    if 'drum' in d:      # a ring of `n` tubes about its own row, side by side, over a core that shows between them; with a `bore` (mm) they are barrels, open in front
        a, b, row, radius, n, *bore = d['drum']; share = math.sin(math.pi / n); size = radius * k * share / (1 + share); ring = radius * k - size
        deep, look = core(ring, n, bore); made.append(lathe('core', z(row), [(y(a) + .001, deep), (y(b) - .001, deep)], 'cylinder', look, 24))
        ringed = [lathe('drum', z(row) + ring * math.sin(2 * math.pi * i / n), [(y(a), size * .9), (y(a) + .002, size), (y(b) - .002, size), (y(b), size * .9)], 'cylinder', 'skin', 14, ring * math.cos(2 * math.pi * i / n)) for i in range(n)]
        for i, one in enumerate(ringed if bore else ()):
            c, h = (ring * f(2 * math.pi * i / n) for f in (math.cos, math.sin)); pb.cut(one, lathe('c', z(row) + h, [(y(b) - .030, bore[0] / 1000), (y(b) + .010, bore[0] / 1000)], '', 'inside', 14, c))
        made += ringed
    base = lambda on: (max(specs[on][1]) if isinstance(specs[on][1], list) else specs[on][1]) / 1000 if on in specs else thick - .0004
    for x, row, r, height, on in d['knobs']: made += t.knob('knob', (x, row), r, base(on), height, specs.get(on, ('frame',))[0])
    for x, rows, height, on in d['buttons']: made += t.button('button', x, rows, base(on), height, specs.get(on, ('frame',))[0])
    for key, rows in d.get('rounds', {}).items(): made.append(grip(t, [(row, back, front, min(specs[key][1], 500 * (front - back) * k), 1.) for row, back, front in rows], key))      # an upright bottle: a circle at every row
    if 'gripIn' not in d: made.append(grip(t, grip_rows(d, body, thick, 40)))
    return made


def ribs(d):
    """The chrome of a revolver: a round rib (columns, row, radius, metres to the right) under each land, which the turning cylinder's flutes uncover."""
    k = d['scale']; face, _, deep = flute(d); size = min(.0052, .92 * d['flutes'][1] * k); out = face - deep + .0027 - size; begin = d['flutes'][0] + 1.2 * d['flutes'][1]
    return [((begin, d['cylinder'][1] - .0075 / k), d['cylinder'][2] - out * math.sin(math.radians(a)) / k, size, out * math.cos(math.radians(a))) for a in range(30, 390, 60)]


def grip_rows(d, body, thick, least=90):
    """The grip starts a little under the frame's plate, inside it, and reaches its own thickness and
    roundness 150 rows further down. `least` is how wide (px) the last row of a slanted butt may be; `gripWide` in a design
    is how wide its first row must be, for a grip with a narrow neck."""
    wide = d.get('gripWide') or min(90, .8 * max(row[2] - row[1] for row in d['grip'])); first = next(row for row in d['grip'] if row[2] - row[1] > wide); rows = [(row, back, front) for row, back, front in d['grip'] if row >= first[0] and front - back > least]; rows = [(first[0] - 26, first[1], first[2]), *rows]; start = body - .0002; far = lambda row: min(1., max(0., (row - first[0]) / 150))
    return [(row, back, front, 1000 * (start + (thick - start) * far(row)), .30 + (2 / 3 - .30) * far(row)) for row, back, front in rows]


def barrel_radius(d, k): return min(d['barrel'][0] * k, d['half'][0] / 1000 - d['wall'] - .0016)      # its bright part, .0005 m more, still passes inside the slide


def chamber(d, k):
    """The chrome of a recreated pistol, in the terms of procgun_traced.HAMMERLI plus round pieces (columns, row, radius)."""
    (high, deep), travel, hollow = d['rows'], d['stroke'], d['half'][0] / 1000 - d['wall'] - .0009; x = min(x for x, _ in d['port']) if 'port' in d else d['gap'][0]; step = high + .0094 / k
    bars = [((x - .40 * travel, x - 12), (high, deep), hollow, CUT), ((x - .97 * travel, x - .40 * travel), (min(step, deep - 12), deep), hollow, max(.0014, CUT - max(0., (min(step, deep - 12) - d['top']) * k - .0040)))]
    if 'under' in d: end, a, b = d['under']; bars.append(((end - .97 * travel, end - 34), (a, b), hollow, max(.0010, CUT - max(0., (a - d['top']) * k - .0040))))
    tubes = [((d.get('sleeveFrom', d['sleeve'] - .97 * travel), d['sleeve']), d['bore'], barrel_radius(d, k) + .0005)] if 'sleeve' in d else []
    return bars, tubes


def about(place, axis, degrees): c = Matrix.Translation((0, *place)); return c @ Matrix.Rotation(math.radians(degrees), 4, axis) @ c.inverted()


def worked(t, back):
    """What `procgun.worked` moves: a turning bolt, a lever, or barrels that slide forward and drop."""
    d = t.d; out = {}
    if 'boltTurn' in d: out['slide'] = Matrix.Translation((0, -d['stroke'] * t.k * back, 0)) @ about((0., t.at(0, d['bore'])[1]), 'Y', -d['boltTurn'] * back)
    if 'leverDrop' in d: out['lever'] = about(t.at(*d['lever']), 'X', d['leverDrop'] * back)
    if d.get('worked') == 'break': out['barrel'] = Matrix.Translation((0, -d['barrelBack'] * back, 0)) @ about(t.at(*d['hinge']), 'X', d['barrelDrop'] * back)
    return out


def pose(t, back=0., pull=0.):
    y, z = t.at(*t.d['triggerPivot']); turn = Matrix.Translation((0, y, z)) @ Matrix.Rotation(math.radians(-pull * t.d['triggerPull']), 4, 'X') @ Matrix.Translation((0, -y, -z))
    if 'hammerPivot' in t.d: a, b = t.at(*t.d['hammerPivot']); hammer = Matrix.Translation((0, a, b)) @ Matrix.Rotation(math.radians(back * t.d['hammerDown']), 4, 'X') @ Matrix.Translation((0, -a, -b))
    else: hammer = Matrix()
    if 'cylinder' in t.d:
        c = Matrix.Translation((0, 0, t.at(0, t.d['cylinder'][2])[1])); return {'hammer': hammer, 'frame': Matrix(), 'trigger': turn, 'cylinder': c @ Matrix.Rotation(math.radians(-30. * back), 4, 'Y') @ c.inverted()}
    return {'hammer': hammer, 'frame': Matrix(), 'slide': Matrix.Translation((0, -t.d['stroke'] * t.k * back, 0)), 'barrel': Matrix.Translation((0, -t.d['barrelBack'] * min(1., back * 6), 0)), 'trigger': turn, 'pump': Matrix.Translation((0, -t.d.get('pumpStroke', 0.) * back, 0)), **worked(t, back), **({'belt': Matrix.Translation((0, 0, pitch(t.d['belt']) * t.k * back / 2))} if 'belt' in t.d else {}), **({'reel': about(t.at(*t.d['reel']), 'X', -t.d.get('reelTurn', 180.) / 2 * back)} if 'reel' in t.d else {}), **({'cylinder': about(t.at(0, t.d['drum'][2]), 'Y', -180. / t.d['drum'][4] * back)} if 'drum' in t.d else {})}


def corners(t, one):
    """Positions, normals and picture places of every triangle corner."""
    mesh = one.data; mesh.calc_normals_split(); mesh.calc_loop_triangles(); tris = mesh.loop_triangles
    p = np.array([v.co[:] for v in mesh.vertices])[np.array([x.vertices[:] for x in tris])]; n = np.array([x.split_normals for x in tris]).reshape(-1, 3, 3); names = [m.name for m in mesh.materials]
    if one.name == 'cylinder':      # every sixth, or every tube of a drum, reads the picture as the one that faces the side does
        wheel = t.d.get('cylinder') or t.d['drum']; step = 360 / t.d['drum'][4] if 'drum' in t.d else 60; z = t.at(0, wheel[2])[1]; row, a, b, *half = t.d['face']; ca, cb = wheel[:2]; q, m = p.copy(), n.copy(); middle = p.mean(1); six = np.round(np.degrees(np.arctan2(middle[:, 2] - z, middle[:, 0])) / step) * step
        c, s = (f(np.radians(-six))[:, None] for f in (np.cos, np.sin)); rows = c * (p[..., 2] - z) + s * p[..., 0]; rows = -half[0] * np.abs(rows) if half else rows; y0, y1 = t.at(ca, 0)[0], t.at(cb, 0)[0]
        u = np.stack([(a + (b - a) * np.clip((p[..., 1] - y0) / (y1 - y0), .004, .996)) / t.sheet, 1 - (row - rows / t.k) / t.sheet], -1); flat = np.abs(n[..., 1]).min(1) > .8
    else: flat = np.zeros(len(p), bool)
    inward = p[..., 1:] - INSET * n[..., 1:] * (1 - np.abs(n[..., :1])); u = u if one.name == 'cylinder' else np.stack([(inward[..., 0] / t.k + t.across) / t.sheet, 1 - (t.down - inward[..., 1] / t.k) / t.sheet], -1)      # the picture fills the width from the top
    for i, x in enumerate(tris):
        name = names[x.material_index]
        if flat[i] and name == 'skin': name = 'steel'      # a cylinder's ends
        if t.d.get('name'): pass
        elif n[i, :, 2].min() > .97 and p[i, :, 2].min() > t.at(0, 78)[1] and one.name != 'barrel' and abs(p[i, :, 2] - t.at(0, 68)[1]).max() < .0015: name = 'steel'      # the flat top: the picture has only its bright edge
        if not t.d.get('name') and name == 'skin' and one.name == 'barrel' and t.at(745, 0)[0] < p[i, :, 1].mean() < t.at(1866, 0)[0] and np.hypot(p[i, :, 0], p[i, :, 2] - t.at(0, t.d['bore'])[1]).max() < .0105: name = 'bore'      # behind the windows: their painted edges would slide with it
        if name in SWATCH: u[i] = np.stack([(SWATCH[name] + .1 + .8 * np.clip((p[i, :, 1] + .06) / .34, 0, 1)) / 5, .02 + .16 * np.clip((p[i, :, 2] + p[i, :, 0]) / .15, 0, 1)], -1)
    return p, n, u


def seen(parts, matrices, lit, directions=((1, 0, 0), (-1, 0, 0), (.8, 0, .6), (-.8, 0, .6), (0, 0, 1), (.6, .6, .5), (-.6, .6, .5), (.6, -.6, .5), (-.6, -.6, .5), (.3, .9, .3), (0, 1, .1))):
    """The share of the chrome's surface points (cm2 beside it) that nothing covers, over views from all round."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    trees = []
    for name, one in parts.items():
        mesh = one.data; mesh.calc_loop_triangles(); trees.append(BVHTree.FromPolygons([matrices[name] @ v.co for v in mesh.vertices], [x.vertices[:] for x in mesh.loop_triangles]))
    found, rng = [], np.random.default_rng(2)
    for one in lit:
        mesh = one.data; mesh.calc_loop_triangles(); area = np.array([x.area for x in mesh.loop_triangles])
        for x in rng.choice(len(area), 160, p=area / area.sum()):
            tri = mesh.loop_triangles[x]; w = rng.dirichlet((1, 1, 1)); at = sum((mesh.vertices[v].co * float(k) for v, k in zip(tri.vertices, w)), Vector())
            for d in directions:
                d = Vector(d).normalized()
                if d.dot(tri.normal) > .05: found.append(not any(tree.ray_cast(at + tri.normal * 1e-5, d)[0] is not None for tree in trees))
    return round(float(np.mean(found)), 4)


def shadow(t):
    """Three closed boxes: the slide with the frame, the leaning grip, the guard."""
    d = t.d
    if 'cylinder' in d: return revolver_shadow(t)
    if 'strips' in d: return [[.0080, [t.at(a, 0)[0], t.at(b, 0)[0]], [t.at(0, low)[1], t.at(0, top)[1]], 0] for a, b, top, low in d['strips']]
    slide, _, body, thick = (v / 1000 for v in d['half']); upper = d['plates']['slide']['outer'][0]; xs = [p[0] for p in upper]; deep = max(p[1] for p in upper); rows = d['grip']; a, b = rows[len(rows) // 5], rows[-len(rows) // 5]
    y = lambda x: t.at(x, 0)[0]; z = lambda row: t.at(0, row)[1]; lean = ((a[1] + a[2]) - (b[1] + b[2])) / 2 / (b[0] - a[0]); middle = [(r[1] + r[2]) / 2 - d['hand'][0] - lean * (d['hand'][1] - r[0]) for r in (a, b)]; off = sum(middle) / 2; wide = (a[2] - a[1] + b[2] - b[1]) / 4
    guard = [p for loop in d['plates']['guard']['outer'] for p in loop]
    return [[slide, [y(min(xs)), y(d['barrel'][2])], [z(deep + 60), z(d['top'])], 0], [thick, [(off - wide) * t.k, (off + wide) * t.k], [z(d['high'] - 10), z(rows[0][0])], lean], [.0085, [y(min(p[0] for p in guard)), y(max(p[0] for p in guard))], [z(max(p[1] for p in guard)), z(deep + 60)], 0]]


def revolver_shadow(t):
    """Closed boxes: barrel, cylinder, frame, the leaning grip, the guard."""
    d = t.d; barrel, body, thick = (v / 1000 for v in d['half']); y = lambda x: t.at(x, 0)[0]; z = lambda row: t.at(0, row)[1]; a, b, row, radius, *_ = d['cylinder']; rows = d['grip']; p, q = rows[len(rows) // 5], rows[-len(rows) // 5]; lean = ((p[1] + p[2]) - (q[1] + q[2])) / 2 / (q[0] - p[0])
    off = sum((r[1] + r[2]) / 2 - d['hand'][0] - lean * (d['hand'][1] - r[0]) for r in (p, q)) / 2; wide = (p[2] - p[1] + q[2] - q[1]) / 4; box = lambda key: [f(point[i] for loop in d['plates'][key]['outer'] for point in loop) for i in (0, 1) for f in (min, max)]; h, g, f = box('housing'), box('guard'), box('body')
    return [[barrel, [y(b), y(d['barrel'][2])], [z(h[3]), z(h[2])], 0], [radius * t.k * .8, [y(a), y(b)], [z(row + radius * .8), z(row - radius * .8)], 0], [body, [y(f[0]), y(b)], [z(f[3]), z(d['top'])], 0], [thick, [(off - wide) * t.k, (off + wide) * t.k], [z(d['high'] - 10), z(rows[0][0])], lean], [.0085, [y(g[0]), y(g[1])], [z(g[3]), z(g[2])], 0]]


def main():
    argv = [a for a in sys.argv[sys.argv.index('--') + 1:] if a != 'quick']; quick = 'quick' in sys.argv; out = Path(argv[0]); bpy.ops.wm.read_factory_settings(use_empty=True);
    if (out / 'trace.json').is_file():
        d = json.loads((out / 'trace.json').read_text(encoding='utf-8')); k = d['length'] / 1900; wheel, still = 'cylinder' in d, 'areas' in d; rows = [0, 0] if wheel or still else [d['top'] + (d['wall'] + .0012) / k, max(p[1] for p in d['plates']['slide']['outer'][0]) - 4]
        d = {**d, 'scale': k, 'origin': d['hand'], 'stroke': d['stroke'] / k, 'triggerPivot': d['pivot'], 'triggerPull': d.get('pull', 12.), 'barrelBack': d.get('barrelBack', .003), 'hammerDown': d.get('hammerBack', 38.) if wheel else 50., 'caliber': .0056 if still else min(.0056, .62 * d['barrel'][0] * k), 'rows': d.get('gap', [0])[1:] or [d.get('chamber', rows[0]), d.get('floorRow', rows[1])]}
        t = Traced(d); made = revolver(t) if wheel else housed(t) if still else recreated(t)
    else: t = Traced(HAMMERLI); made = hammerli(t)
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
    np.savez(out / 'parts.npz', **rows); y, z = t.at(t.d.get('muzzle', 1898), t.d['bore']); pivot = t.at(*t.d['triggerPivot']); lift = lambda *p: [round(v, 6) for v in t.at(*p)]
    if 'cylinder' in t.d: bars, tubes = [], ribs(t.d)
    elif 'areas' in t.d: bars, tubes = [(*one[:2], *(v / 1000 for v in one[2:])) for one in t.d['chrome'] if len(one) > 3], [(*one[:2], one[2] * t.k) for one in t.d['chrome'] if len(one) == 3]
    elif t.d.get('name'): bars, tubes = chamber(t.d, t.k)
    else: bars, tubes = t.d['chrome'], []
    chrome = [[[lift(a, 0)[0], lift(b, 0)[0]], [lift(0, low)[1], lift(0, top)[1]], half, cut] for (a, b), (top, low), half, cut in bars] + [[[lift(a, 0)[0], lift(b, 0)[0]], [lift(0, row)[1]] * 2, round(r, 6), None, *(round(v, 6) for v in aside)] for (a, b), row, r, *aside in tubes]
    if t.d.get('name'):
        design = {'barrelPivot': (0., z), 'casePort': 0. if 'cylinder' in t.d else t.at(t.d.get('eject', 950), 0)[0] if 'areas' in t.d else t.at(min(x for x, _ in t.d['port']) - .2 * t.d['stroke'] if 'port' in t.d else t.d['gap'][0] - .4 * t.d['stroke'], 0)[0], 'boreRadius': t.d['caliber'], 'shadow': shadow(t)}
        if 'hammerPivot' in t.d: design.update(hammerPivot=t.at(*t.d['hammerPivot']), hammerCocked=0., hammerDown=t.d['hammerDown'])
        for key in ('cylinder', 'drum'):
            if key in t.d: design['cylinderPivot'] = t.at(t.d[key][0], t.d[key][2])
        if 'drum' in t.d: design['cylinderTurn'] = 360 / t.d['drum'][4]
        design.update({key: t.d[key] for key in ('fires', 'clips', 'case', 'pitch', 'pumpStroke', 'pumpClip', 'worked', 'boltTurn', 'leverDrop', 'reelTurn', 'barrelDrop') if key in t.d})
        if 'belt' in t.d: design['beltStep'] = pitch(t.d['belt']) * t.k
        if 'lever' in t.d: design['leverPivot'] = t.at(*t.d['lever'])
        if 'hinge' in t.d: design['barrelPivot'] = t.at(*t.d['hinge'])
        if 'reel' in t.d: design['reelPivot'] = t.at(*t.d['reel'])
        if 'breech' in t.d: design['breech'] = t.at(t.d['breech'], 0)[0]
        (out / 'design.json').write_text(json.dumps({'stroke': t.d['stroke'] * t.k, 'triggerPull': t.d['triggerPull'], 'barrelDrop': 0., 'barrelBack': t.d['barrelBack'], 'triggerPivot': pivot, 'boreZ': z, 'muzzle': y, 'chrome': chrome, **design}, indent=1), encoding='utf-8')
    else: (out / 'design.json').write_text(json.dumps({
        'stroke': t.d['stroke'] * t.k, 'triggerPull': t.d['triggerPull'], 'barrelDrop': 0., 'barrelBack': t.d['barrelBack'], 'triggerPivot': pivot, 'barrelPivot': (0., z), 'boreZ': z, 'muzzle': y, 'boreRadius': .0056,
        'casePort': t.at(610, 0)[0], 'chrome': chrome, 'shadow': [[.0165, [lift(50, 0)[0], lift(1898, 0)[0]], [lift(0, 376)[1], lift(0, 68)[1]], 0], [.0165, [-.036, .036], [lift(0, 1090)[1], lift(0, 380)[1]], .40],
                                              [.0078, [lift(700, 0)[0], lift(1090, 0)[0]], [lift(0, 612)[1], lift(0, 380)[1]], 0]]}, indent=1), encoding='utf-8')
    print('TRIANGLES', json.dumps({name: len(rows[f'{name}_p']) for name in parts})); bpy.ops.wm.save_as_mainfile(filepath=str((out / 'gun.blend').resolve()))
    bright = bpy.data.materials.new('chrome'); bright.use_nodes = True; shader = bright.node_tree.nodes['Principled BSDF']; shader.inputs['Base Color'].default_value = (.85, .87, .9, 1); shader.inputs['Roughness'].default_value = .35      # for the pictures only: procgun.model adds the real one
    lit = []
    for (a, b), (low, high), half, cut, *aside in chrome:
        one = pb.rod('chrome', (aside[0] if aside else 0, low), half, a, b, 'chrome', 'chrome', sides=28) if cut is None else pb.extruded('chrome', [(-half, low), (half, low), (half, high - cut), (half - cut, high), (cut - half, high), (-half, high - cut)], a, b, 'y', 'chrome', 'chrome'); lit.append(one); one.data.materials.clear(); one.data.materials.append(bright)
    if lit:
        print('CHROME SEEN', json.dumps({name: seen(parts, pose(t, back), lit) for name, back in (('closed', 0.), ('open', 1.))}))
    scene = bpy.context.scene; scene.render.film_transparent = True
    for shot in argv[1:] or ['rest:right', 'open:right', 'rest:three-quarter', 'open:three-quarter', 'rest:left', 'open:rear']:
        name, view = shot.split(':'); matrices = pose(t, *((1., 1.) if name == 'open' else (0., 0.)))
        for part, one in parts.items(): one.matrix_world = matrices[part]
        pb.studio((1200, 800), (0, (t.at(950, 0)[0]), t.at(0, t.d.get('high', 1140) / 2)[1]), 1.2, *((0, 0) if view == 'right' else pb.VIEWS[view]), max(.36, 1.2 * t.d.get('length', 0)))
        if quick: scene.cycles.samples = 8; scene.render.resolution_percentage = 70
        scene.render.filepath = str((out / f'{name}-{view}.png').resolve()); bpy.ops.render.render(write_still=True)


if __name__ == '__main__': main()
