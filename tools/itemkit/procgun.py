"""A pistol built from numbers, with parts that move while it fires: the game side of `procgun_blender`.

    python -m tools.itemkit.procgun sheets OUT                          the marking sheets the bake reads
    python -m tools.itemkit.procgun model BAKED OUT --part 53 --name RESREF --old OLD_ASSETS [--design DESIGN.json]
    python -m tools.itemkit.procgun icon RENDER.png OUT --part 53
    python -m tools.itemkit.procgun package RESOURCES OUT --part 53 --item sr4-NAME-HASH --title "NAME"

BAKED is the folder `procgun_blender bake` wrote (parts.npz, diffuse.png). OUT gets the gun as an ASCII model with one
node per moving part, its texture, and the spent case as a small model of its own that the casing emitter throws.

A held gun plays its own clip of the name the body's mapped clip has. The slide, hammer, trigger and barrel are keyed in
every pistol fire clip `firearm_fx_pilot.effect_clips` names, on that clip's own shot times, and held at rest in the
quiet clips, so a shot that is broken off returns home. Nothing on the body changes. Nothing here publishes an asset:
`package` wraps compiled RESOURCES as the firearm package `publish.py` reads, with OUT/fixture left for the module
`moving_gun_fixture` films.
"""
import argparse
from contextlib import contextmanager
import json
import math
import re
import sys
from pathlib import Path

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np

RAKE = math.radians(17.0)                                       # the bore sits this far nose-up in the native hand frame
ORIGIN = np.array([.000394182, -.0157349, .000168169])          # the Colt standard's native grip origin
def turning(rake): return np.array([[1, 0, 0], [0, math.sin(rake), math.cos(rake)], [0, -math.cos(rake), math.sin(rake)]])


TURN = turning(RAKE)
MOVING = ('slide', 'barrel', 'hammer', 'trigger')
PUMP = ((0., .83), (.103, .56), (.17, .41), (.237, .27), (.303, .14), (.37, .02), (.45, 0.), (.87, 0.), (.937, 1.), (1., .83))      # how far back the left hand of `fire_sg` holds the fore-end: it goes home, the shot falls at .5, and it is pulled back again
RACK = .905                                                      # the open breech throws the hull
BY_HAND = {'bolt': (.565, .625, .70, .80, .885, .945), 'lever': (.57, .57, .69, .77, .90, .90), 'break': (.57, .57, .69, .80, .92, .92)}      # a gun worked after each shot (`worked` in a design), its shot at .5: the bolt's handle turns up, it opens, stands open, shuts, the handle turns down
DESIGN = {'stroke': .052, 'hammerCocked': 52., 'hammerDown': 80., 'triggerPull': 16., 'barrelDrop': 1.6, 'barrelBack': .004,
          'triggerPivot': (.056, .070), 'hammerPivot': (-.053, .0800), 'barrelPivot': (.07, .09), 'boreZ': .100, 'muzzle': .1985, 'boreRadius': .0062}
CASE = 'srn_shell_pst'                                          # the thrown model; its picture has the same name
CASES = {'pistol': CASE, 'shotgun': 'srn_shell_sg', 'rifle': 'srn_shell_rfl'}      # what a gun's design may throw: a brass case, a shotgun's red hull with a brass head, a rifle's bottleneck
HULL = .0095, .054                                              # that hull's radius and length in metres; the pistol's take the first gun's
SHELLS = {'shotgun': HULL, 'rifle': (.0060, .043)}              # the published guns are about .85 of life size, their cases as large as life or a little more, to be seen
NECK = .60, .72, .74                                            # a rifle case: where the shoulder begins and ends along it, and the neck's share of the radius
CHROME, SHINE = 'srn_chrome', .35                               # the picture of a chamber's bright metal, and how far it lights itself
FIRES = ('flash', 'flash only', 'gas', 'shock', 'jet', 'rocket', 'laser', 'wave', 'flame', 'flare')      # what a gun's design may fire: a flash and a spent case, a flash, a puff of gas, a taser's lightning, a jet of droplets, a rocket's blast at both ends, a red beam, rings of a microwave pulse, a stream of fire, a burning star with its smoke
SHEET = (-.08, .21, -.09, .14)                                  # procgun_blender.FRAME


def resref(part):
    """The model a gun's part number stands for: 53 is the bottom part 053, 'm_023' the middle part 023 that machine pistols
    use, 't_017' the top part 017 of the crossbow class, which every two-handed gun is."""
    return f'wbwsl_b_{part:03d}' if isinstance(part, int) else f'{"wbwxh" if part[0] == "t" else "wbwsl"}_{part}'


def base_item(part): return 6 if resref(part).startswith('wbwxh') else 61


def number(part): return part if isinstance(part, int) else int(part[2:])


def part_name(text):
    if not re.fullmatch(r'\d+|[bmt]_\d{3}', text): raise argparse.ArgumentTypeError(f'A part is a number or like m_023, not {text}')
    return int(text) if text.isdigit() else text


@contextmanager
def pitched(degrees):
    """The gun's frame turned muzzle-down in the hand: the machine pistols' clips hold the hand some 10 degrees higher than the
    pistols' do, and their published guns were turned as much the other way."""
    global RAKE, TURN
    before = RAKE, TURN; RAKE = RAKE - math.radians(degrees); TURN = turning(RAKE)
    try: yield
    finally: RAKE, TURN = before


def native(points): return np.asarray(points, float) @ TURN.T + ORIGIN
def direction(vector): return np.asarray(vector, float) @ TURN.T


def strokes(shots, length=1.):
    """(slide keys 0..1, barrel keys 0..1, hammer keys in turns of the design, trigger keys 0..1) for shots at these clip
    seconds. The slide leaves just before the flash, so the port is open while the case passes; a lone shot closes
    slowly enough to be seen: its slide stays open for a tenth of a second, so the bright chamber shows from the game's
    own camera distance (user, 2026-12-23). Shots closer than .21 s apart close before the next."""
    if shots and shots[0] < .014: return looped(shots, length)
    slide, barrel, hammer = [(0., 0.)], [(0., 0.)], [(0., 'cocked')]
    for index, t in enumerate(shots):
        quick = (shots[index + 1] if index + 1 < len(shots) else length) - t < .21 or (index and t - shots[index - 1] < .21)
        off = t - .008; back, dwell, home = (t + .014, t + .022, t + .046) if quick else (t + .018, t + .110, t + .190)
        slide += [(off, 0.), (back, 1.), (dwell, 1.), (home, 0.)]
        barrel += [(off, 0.), (off + .15 * (back - off), 1.), (home - .15 * (home - dwell), 1.), (home, 0.)]
        hammer += [(t - .0135, 'cocked'), (t - .0065, 'fallen'), (back, 'down'), (home, 'cocked')]
    trigger = [(0., 0.)]
    if shots: trigger += [(max(.001, shots[0] - .12), 0.), (max(.004, shots[0] - .02), 1.), (min(length - .021, shots[-1] + .10), 1.), (min(length - .001, shots[-1] + .22), 0.)]
    return [keys + [(length, keys[-1][1])] for keys in (slide, barrel, hammer, trigger)]


def looped(shots, length):
    """A clip that starts on a shot and plays round and round (`fire_rfla`): its tracks begin and end in the middle of that
    shot's movement, and the trigger stays pulled."""
    lead = .2; tracks = strokes([lead + t for t in shots] + [lead + length], lead + length + .3)[:3]; out = []
    for keys in tracks:
        inner = [(round(t - lead, 6), v) for t, v in keys if lead < t < lead + length]; before, after = ([k for k in keys if k[0] <= lead][-1], [k for k in keys if k[0] > lead][0])
        edge = before[1] if isinstance(before[1], str) else before[1] + (after[1] - before[1]) * (lead - before[0]) / (after[0] - before[0]); out.append([(0., edge), *inner, (length, edge)])
    return [*out, [(0., 1.), (length, 1.)]]


def turns(shots, length=1.):
    """(cylinder keys in chambers 0..1, hammer keys) of a revolver. The hammer goes back before each shot and falls on it;
    after a shot it comes back again while the cylinder turns by one chamber, slowly enough to be seen after a lone shot.
    The turned cylinder looks as it did, so it jumps back to 0 and every shot turns it anew. In a clip that plays round and
    round (`looped`) the first shot of the next round follows the last one."""
    cylinder, hammer = [(0., 0.)], [(0., 'cocked')]; again = [length + shots[0]] if shots and shots[0] < .014 else []
    for index, t in enumerate(shots):
        following = [*shots, *again][index + 1] if index + 1 < len(shots) + len(again) else None; quick = following is not None and following - t < .40
        if not index or t - shots[index - 1] >= .40: hammer += [(max(.001, t - .110), 'cocked'), (t - .030, 'down')]
        hammer += [(t - .0135, 'down'), (t - .0065, 'fallen')]; start, end = (t + .004, following - .018) if quick else (t + .030, t + .250)
        cylinder += [(start, 0.), (end, 1.), (end + .0005, 0.)]; hammer += [(start, 'fallen'), (end - .003, 'down')] + ([] if quick else [(end + .030, 'down'), (min(length - .001, end + .130), 'cocked')])
    return [keys + [(length, keys[-1][1])] for keys in (cylinder, hammer)]


def worked(shot, how):
    """(how far open 0..1, how far the bolt's handle is up 0..1, hammer keys) of a gun worked by hand after its one shot. The hammer is
    cocked before the shot and stays down after it."""
    up, start, opened, shut, home, down = (shot - .5 + t for t in BY_HAND[how])
    return ([(0., 0.), (start, 0.), (opened, 1.), (shut, 1.), (home, 0.), (1., 0.)], [(0., 0.), (up, 0.), (start, 1.), (home, 1.), (down, 0.), (1., 0.)] if how == 'bolt' else [(0., 0.), (1., 0.)],
            [(0., 'cocked'), (shot - .22, 'cocked'), (shot - .09, 'down'), (shot - .0135, 'down'), (shot - .0065, 'fallen'), (1., 'cocked')])


def turned(degrees, axis=(1, 0, 0)): return ' '.join(f'{v:.6g}' for v in axis) + f' {math.radians(degrees):.6f}'


def key_nodes(d, shots, root, parts=None):
    """The moving parts' nodes of one clip."""
    slide, barrel, hammer, trigger = strokes(shots); rest = places(d); moving = MOVING if parts is None else parts; cylinder, hers = turns(shots) if 'cylinderPivot' in d else ([], hammer); hammer = hers if 'hammer' in moving else hammer; pump = PUMP if shots else ((0., 0.), (1., 0.))
    if 'pumpStroke' in d: slide = pump      # the fore-end works the bolt
    still = [(0., 0.), (1., 0.)]; up = opened = still; drum = cylinder if 'cylinderPivot' in d else turns(shots)[0] if 'reelTurn' in d or 'beltStep' in d else []
    if 'worked' in d:      # a burst leaves no time to work it: there its bolt runs by itself and nothing else moves
        if by_hand(d, shots): slide, up, hammer = worked(shots[0], d['worked']); opened = slide
        if d['worked'] == 'break': barrel = opened
    def row(kind, keys):
        times = [round(t, 4) for t, _ in keys]
        if times and (times[0] < 0 or times[-1] > 1) or any(b <= a for a, b in zip(times, times[1:])): raise ValueError(f'{kind} keys that do not run forward inside the clip: {times}')      # the drum's did not in full auto (2026-12-29)
        return f'    {kind}key {len(keys)}\n' + ''.join(f'      {t:.4f} {value}\n' for t, value in keys) + '    endlist\n'
    at = lambda part, back: ' '.join(f'{v:.6f}' for v in rest[part] + direction((0, -back, 0)))
    turn = {'cocked': d['hammerCocked'], 'fallen': 0., 'down': d['hammerDown']}
    tracks = {'slide': row('position', [(t, at('slide', d['stroke'] * v)) for t, v in slide]) + (row('orientation', [(t, turned(-d['boltTurn'] * v, direction((0, 1, 0)))) for t, v in up]) if 'boltTurn' in d else ''),
              'lever': row('orientation', [(t, turned(d['leverDrop'] * v)) for t, v in opened]) if 'leverDrop' in d else '',
              'pump': row('position', [(t, at('pump', d['pumpStroke'] * v)) for t, v in pump]) if 'pumpStroke' in d else '',
              'barrel': row('position', [(t, at('barrel', d['barrelBack'] * v)) for t, v in barrel]) + row('orientation', [(t, turned(d['barrelDrop'] * v)) for t, v in barrel]),
              'belt': row('position', [(t, ' '.join(f'{c:.6f}' for c in rest['belt'] + direction((0, 0, d['beltStep'] * v)))) for t, v in drum]) if 'beltStep' in d else '',      # up by one round after every shot; it looks as it did, so it jumps back
              'hammer': row('orientation', [(t, turned(turn[v])) for t, v in hammer]),
              'trigger': row('orientation', [(t, turned(-d['triggerPull'] * v)) for t, v in trigger]),
              'cylinder': row('orientation', [(t, turned(-d.get('cylinderTurn', 60.) * v, direction((0, 1, 0)))) for t, v in cylinder]),
              'reel': row('orientation', [(t, turned(-d['reelTurn'] * v)) for t, v in drum] if 'reelTurn' in d else [(t, turned(-REEL * v)) for t, v in slide])}
    return ''.join(f'  node dummy {part}\n    parent {root}\n{tracks[part]}  endnode\n' for part in moving)


def by_hand(d, shots): return 'worked' in d and len(shots) == 1


def pivots(d): return {'frame': (0, 0, 0), 'slide': (0, 0, d['boreZ']), **{part: (0, *d[f'{part}Pivot']) for part in ('barrel', 'hammer', 'trigger', 'cylinder', 'reel', 'lever') if f'{part}Pivot' in d}, **({'pump': (0, 0, d['boreZ'])} if 'pumpStroke' in d else {}), **({'belt': (0, 0, d['boreZ'])} if 'beltStep' in d else {})}
def places(d): return {part: native(at) for part, at in pivots(d).items()}


def welded(*arrays):
    """Corners as unique vertices: their rows and the triangles over them."""
    corners = np.concatenate([a.reshape(-1, a.shape[-1]) for a in arrays], 1)
    _, first, back = np.unique(corners.round(6), axis=0, return_index=True, return_inverse=True)
    return first, back.reshape(-1, 3)


def mesh_node(name, root, p, n, u, bitmap, position=(0, 0, 0), orientation='0 0 0 0', shadow=0, render=1, light=0.):
    first, faces = welded(p, n, u); p, n, u = p.reshape(-1, 3)[first], n.reshape(-1, 3)[first], u.reshape(-1, 2)[first]
    rows = lambda label, values, tail='': f'  {label} {len(values)}\n' + ''.join('    ' + ' '.join(f'{v:.6f}' for v in value) + tail + '\n' for value in values)
    return (f'node trimesh {name}\n  parent {root}\n  position ' + ' '.join(f'{v:.6f}' for v in position) + f'\n  orientation {orientation}\n  ambient 1 1 1\n  diffuse 1 1 1\n'
            f'  specular 0 0 0\n  shininess 0\n' + (f'  selfillumcolor {light} {light} {light}\n' if light else '') + f'  bitmap {bitmap}\n  render {render}\n  shadow {shadow}\n' + rows('verts', p) + rows('normals', n) + rows('tverts', u, ' 0')
            + f'  faces {len(faces)}\n' + ''.join(f'    {a} {b} {c} 1 {a} {b} {c} 1\n' for a, b, c in faces) + 'endnode\n')


def flat(p):
    """Face normals for triangles that carry none."""
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True)
    return np.repeat(n[:, None], 3, 1)


def boxes(d):
    """The cast shadow: the slide, the grip and the frame as closed boxes."""
    out = []
    for (x, y, z, lean) in d.get('shadow') or ((.019, (-.060, .1985), (.056, .1215), 0), (.0165, (-.034, .034), (-.068, .060), math.tan(RAKE)), (.0118, (.026, .112), (.0185, .058), 0)):
        v = np.array([(sx * x, yy + lean * zz, zz) for zz in z for yy in y for sx in (-1, 1)])
        for a, b, c, e in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)): out += [v[[a, b, c]], v[[a, c, e]]]
    return np.array(out)


def chrome_mesh(bars):
    """The bright chamber: bars along the bore, ((y from, to), (z from, to), half width, cut of the upper edges), that the
    closed slide covers and the open one shows; with no cut, a round one: ((y from, to), (z, z), radius, None, and how far
    it lies to the right of the middle). A side reads the picture by its height, the top reads its upper half from edge to edge."""
    out = []
    for (y0, y1), (low, top), h, c, *aside in bars:
        ring = [(h, low), (h, top - c), (h - c, top), (c - h, top), (-h, top - c), (-h, low)] if c is not None else [(h * math.cos(a), low + h * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 11 if aside else 29)[:-1]]
        if c is None: low, top = low - h, low + h
        high = lambda z: (z - low) / (top - low); faces = []
        for (xa, za), (xb, zb) in zip(ring, ring[1:] + ring[:1]):
            va, vb = (.60, 1.) if za == zb and za == top else (high(za), high(zb)); corner = [((xa, y0, za), (0, va)), ((xb, y0, zb), (0, vb)), ((xb, y1, zb), (1, vb)), ((xa, y1, za), (1, va))]
            faces += [[corner[k] for k in tri] for tri in ((0, 1, 2), (0, 2, 3))]
        for y in (y0, y1): faces += [[((x, y, z), (.5, high(z))) for x, z in (ring[0], ring[i], ring[i + 1])] for i in range(1, len(ring) - 1)]
        if aside: faces = [[((x + aside[0], y, z), uv) for (x, y, z), uv in face] for face in faces]
        p, u = (np.array([[corner[k] for corner in face] for face in faces], float) for k in (0, 1)); inward = ((p.mean(1) - (aside[0] if aside else 0, (y0 + y1) / 2, (low + top) / 2)) * flat(p)[:, 0]).sum(1) < 0
        p[inward], u[inward] = p[inward][:, ::-1], u[inward][:, ::-1]; out.append((p, flat(p), u))
    return [np.concatenate(one) for one in zip(*out)]


def chrome_picture(size=128):
    """What polished metal shows from any side: steel grey, a dark horizon and one thin bright streak. Daylight already shows a
    picture at its full value, so a mostly light one comes out as white paint (user, 2026-12-23: "the chrome parts look white")."""
    from PIL import Image
    v, x = np.linspace(1, 0, size)[:, None], np.linspace(0, 2 * np.pi, size)[None]; sky = np.interp(v, (0, .14, .30, .40, .46, .52, .62, .72, .77, .81, .87, 1), (38, 84, 150, 116, 26, 34, 92, 132, 250, 250, 138, 66))
    return Image.fromarray(np.stack([sky * (.98 + .02 * np.cos(x)), sky * (.99 + .01 * np.cos(x)), sky * 1.02 + 0 * x], -1).clip(0, 255).astype(np.uint8))


def case_mesh(radius, length, sides=10, neck=None):
    """A spent case standing on its head along +z, centred: head, rim, groove, wall, open mouth with a dark inside.
    The picture's lower half is the head, seen flat; its upper half is the wall, head to mouth."""
    r, h = radius, length; ring = [(.98 * r, 0), (.98 * r, .045 * h), (.80 * r, .065 * h), (.80 * r, .115 * h), (r, .155 * h), (.96 * r, h), (.82 * r, h), (.80 * r, .35 * h)]; v_at = [.52, .56, .58, .63, .67, .94, .96, 1.]
    if neck: low, high, small = neck; ring[5:] = [(.97 * r, low * h), (small * r, high * h), (small * r, h), (.86 * small * r, h), (.84 * small * r, .45 * h)]; v_at[5:] = [.80, .85, .94, .96, 1.]
    angle = [2 * math.pi * k / sides for k in range(sides + 1)]
    at = lambda i, k: (ring[i][0] * math.cos(angle[k]), ring[i][0] * math.sin(angle[k]), ring[i][1] - h / 2)
    uv = lambda i, k: (k / sides, v_at[i])
    p, u = [], []
    for i in range(len(ring) - 1):
        for k in range(sides):
            for tri in (((i, k), (i, k + 1), (i + 1, k + 1)), ((i, k), (i + 1, k + 1), (i + 1, k))): p.append([at(*c) for c in tri]); u.append([uv(*c) for c in tri])
    head = lambda k: (.25 + .235 * math.cos(angle[k]), .25 + .235 * math.sin(angle[k]))
    for k in range(sides):
        p.append([at(0, k + 1), at(0, k), (0, 0, -h / 2)]); u.append([head(k + 1), head(k), (.25, .25)])
        if k % sides < sides: p.append([at(-1, k), at(-1, k + 1), (0, 0, ring[-1][1] - h / 2)]); u.append([(.75, .25)] * 3)
    p = np.array(p); n = flat(p); side = np.abs(n[..., 2]) < .5                       # round walls, flat ends
    round_ = p * (1, 1, 0); length_ = np.linalg.norm(round_, axis=2, keepdims=True); outward = np.sign((n * round_).sum(2, keepdims=True))
    return p, np.where(side[..., None] & (length_ > 1e-9), outward * round_ / np.maximum(length_, 1e-9), n), np.array(u)


def case_picture(size=128, hull=False):
    """The case's picture; with `hull`, the wall over the brass head's rim is a shotgun cartridge's red plastic."""
    from PIL import Image
    y, x = np.mgrid[0:size, 0:size] / size; v = 1 - y; rng = np.random.default_rng(7)
    turn = .5 + .5 * np.cos(2 * np.pi * (x * 2 - .15)); metal = .78 + .30 * turn ** 3 + rng.normal(0, .015, x.shape)          # two soft streaks of light round the wall
    metal = np.where((v > .565) & (v < .645), metal * .55, metal); metal = np.where(v > .915, metal * .82, metal); metal = np.where(v > .97, .10, metal)
    away = np.hypot(x - .25, v - .25); face = .92 + .10 * (x - .25) / .25; face = np.where(away > .205, face * .75, face); face = np.where((away > .085) & (away < .098), .45, face); face = np.where(away < .03, .35, face)
    metal = np.where(v < .5, np.where(x < .5, face, .10), metal)
    colour = np.where((v > .72)[..., None], (176, 34, 28), (214, 164, 84)) if hull else np.array((214, 164, 84))
    return Image.fromarray((np.clip(metal, 0, 1.1)[..., None] * colour).clip(0, 255).astype(np.uint8))


def case_model(radius, length, name=CASE):
    p, n, u = case_mesh(radius, length, neck=NECK if name == CASES['rifle'] else None)
    return (f'newmodel {name}\nsetsupermodel {name} NULL\nclassification Item\nsetanimationscale 1\nbeginmodelgeom {name}\nnode dummy {name}\n  parent NULL\nendnode\n'
            + mesh_node('shell', name, p, n, u, name) + f'endmodelgeom {name}\n\ndonemodel {name}\n')


def aimed(towards):
    """Axis and angle turning an emitter's +z to this direction."""
    a = np.asarray(towards, float) / np.linalg.norm(towards); axis = np.cross((0, 0, 1), a); size = np.linalg.norm(axis)
    return ' '.join(f'{v:.6f}' for v in (*(axis / size), math.atan2(size, a[2])))


# xSize and ySize are the rectangle (in cm) a particle starts at a random place of: the old casing's 89 x 40 put it up to
# 45 cm from the port (seen in the client 2026-12-23).
CASE_FIELDS = {'chunkName': CASE, 'sizeStart': 1.0, 'sizeEnd': 1.0, 'velocity': 2.0, 'randvel': .3, 'spread': .12, 'mass': 1.0, 'bounce_co': .4, 'particleRot': 3.0, 'lifeExp': 5.0, 'bounce': 1,
               'texture': CASE, 'xSize': 0.0, 'ySize': 0.0, 'xgrid': 1, 'ygrid': 1, 'fps': 0, 'framestart': 0, 'frameend': 0}


def case_emitter(block, d, **changes):
    """The old casing emitter throwing the case model instead of a sprite, out of the open port: right, up, a little back."""
    case = CASES[d.get('case', 'pistol')]; fields = {**CASE_FIELDS, 'chunkName': case, 'texture': case, 'position': ' '.join(f'{v:.5f}' for v in native((.002, d.get('casePort', -.004), d['boreZ'] + .003))), 'orientation': aimed(direction((1., -.30, .75))), **changes}
    return dressed(block, fields)


def dressed(block, fields):
    """An emitter with these fields set, in any case of letters; one it does not have is added."""
    for name, value in fields.items():
        block, count = re.subn(r'(?mi)^(\s*' + name + r')\s.*$', lambda m: f'{m[1]} {value}', block)
        if not count: block = block.replace('endnode\n', f'  {name} {value}\nendnode\n')
        elif count != 1: raise ValueError(f'{name} appears {count} times')
    return block


GREEN, PALE = ('0.55 1 0.38', '0.38 0.85 0.26'), ('0.92 1 0.86', '0.75 1 0.6')
JET = (*((800, speed, 1.5, .003, .024, .04, 1., .1, GREEN) for speed in (4.5, 4.65, 4.8, 4.95)), (450, 4., 2.5, .02, .022, .015, 1., .15, GREEN),
       *((350, speed, 1.5, .003, .018, .012, .9, .1, PALE) for speed in (5.4, 5.6)))      # droplets a second, speed, its spread, angle, size at the start and the end, life, weight, colours

BEAM = 8, 40., .035, .16                                          # a laser's streaks: how many, the speed (m/s) of the fastest, the thickness of the red ones, how long they live
GLOW = .12                                                       # s: a glow stays where it was lit, so it is gone before the gun kicks up
FLAME = (190, 4.2, .8, .08, .11, .42, .50, ('1 0.95 0.8', '1 0.45 0.1')), (150, 5.4, .8, .05, .08, .26, .42, ('1 1 0.9', '1 0.7 0.25')), (12, 3.2, .8, .16, .12, .55, .80, ('0.3 0.28 0.26', '0.16 0.15 0.14'))      # a flamethrower's fire, its hot middle and its smoke: a second's birth rate, speed and its spread (m/s), the cone (rad), sizes at birth and death, life, colours
BURN = .28, .03                                                  # s: how long it burns before the first shot of a clip and after the last: the kick lifts the gun, and fire would follow it into the sky
STAR = 11., .55                                                  # a flare: its speed (m/s) and how long it is seen
REEL = 150.                                                      # degrees a grapple's reel turns while its hook is out
PULSE = 2., 4., 6., 8.                                            # m/s: the rings of a microwave pulse


def gas(flash, tip):
    """A puff of compressed gas from the mouth in place of the flash: pale smoke that swells and fades. The numbers are
    those of the needler published in weapon wave 13; the stock smoke sheet holds 4 x 4 pictures."""
    made = {}
    for i in range(5):
        size = .07 + .025 * i; name = f'srn_flash{i + 1:02}'
        fields = {'position': ' '.join(f'{v:.5f}' for v in tip + (0, .004 * (i % 2), -.025 * i)), 'texture': 'fxpa_smoke01', 'xgrid': 4, 'ygrid': 4, 'fps': 0, 'random': 1, 'frameStart': 0, 'frameEnd': 15,
                  'colorStart': '0.92 0.93 0.95', 'colorEnd': '0.8 0.82 0.85', 'alphaStart': .6, 'alphaEnd': 0, 'lifeExp': round(.5 + .06 * i, 2),
                  **{key: round(size * grow, 4) for key, grow in (('sizeStart', .5), ('sizeEnd', 2.2), ('sizeStart_y', .5), ('sizeEnd_y', 2.2))}}
        made[name] = dressed(flash.replace('node emitter srn_flash01\n', f'node emitter {name}\n'), fields)
    return made


def shock(made):
    """The flash as the tasers' lightning, which jumps over the contacts: the numbers are those of the two published tasers (weapon
    waves 1 and 13); the stock sheet holds 4 x 4 pictures."""
    colours = '1 1 1', '0.55 0.8 1', '0.35 0.6 1'; out = {}
    for i, name in enumerate(sorted(n for n in made if n != 'srn_casing')):
        size = (.34, .30, .26, .22)[i % 4]; frame = (1, 13, 4, 8, 9, 5, 15, 3, 1)[i]
        out[name] = dressed(made[name], {'texture': 'fxpa_elect', 'xgrid': 4, 'ygrid': 4, 'fps': 1, 'random': 0, 'frameStart': frame, 'frameEnd': frame, 'colorStart': colours[i % 3], 'colorEnd': colours[(i + 1) % 3], 'alphaStart': 1, 'alphaEnd': 0,
                                         'lifeExp': .35, 'sizeStart': size, 'sizeEnd': round(.6 * size, 3), 'sizeStart_y': size, 'sizeEnd_y': round(.6 * size, 3)})
    return out


def jet(flash, tip):
    """The flash as the jet of the Super Squirt: two splashes at the mouth and seven streams of droplets, whose birth rate `sprayed`
    keys in the clips. The numbers are those of the published gun; one picture a droplet."""
    out = {}; place = ' '.join(f'{v:.5f}' for v in tip); along = aimed(direction((0, 1., 0)))
    for i in range(2 + len(JET)):
        name = f'srn_flash{i + 1:02}'; block = flash.replace('node emitter srn_flash01\n', f'node emitter {name}\n')
        if i < 2:
            out[name] = dressed(block, {'position': ' '.join(f'{v:.5f}' for v in tip + (0, 0, -.012 * i)), 'texture': 'fxpa_explode1', 'xgrid': 4, 'ygrid': 4, 'fps': 40, 'frameStart': 0, 'frameEnd': 15, 'colorStart': '0.5 0.95 0.32', 'colorEnd': '0.3 0.75 0.2',
                                            'alphaStart': 1, 'alphaEnd': 0, 'lifeExp': .12, 'sizeStart': .03, 'sizeEnd': .05, 'sizeStart_y': .03, 'sizeEnd_y': .05}); continue
        speed, wander, spread, small, big, life, mass, (start, end) = JET[i - 2][1:]
        out[name] = dressed(block, {'position': place, 'orientation': along, 'update_sel': 1, 'update': 'Fountain', 'render_sel': 7, 'render': 'Motion_Blur', 'texture': 'fxpa_dot01', 'xgrid': 1, 'ygrid': 1, 'fps': 0, 'frameStart': 0, 'frameEnd': 0, 'colorStart': start, 'colorEnd': end,
                                        'alphaStart': .9, 'alphaEnd': .3, 'sizeStart': small, 'sizeEnd': big, 'sizeStart_y': small, 'sizeEnd_y': big, 'birthrate': 0, 'lifeExp': life, 'mass': mass, 'spread': spread, 'velocity': speed, 'randvel': wander, 'particleRot': .4, 'blurlength': 8})
    return out


def laser(flash, tip):
    """The flash as a laser's: a red glow at the mouth and streaks of light that leave it so fast, one behind the other, that
    they are seen as one beam along the bore."""
    out = {}; red, hot = ('1 0.16 0.08', '1 0.02 0.02'), ('1 0.85 0.75', '1 0.25 0.15'); along = aimed(direction((0, 1., 0)))
    def light(name, fields): out[name] = dressed(flash.replace('node emitter srn_flash01\n', f'node emitter {name}\n'), {'position': ' '.join(f'{v:.5f}' for v in tip), 'xgrid': 1, 'ygrid': 1, 'fps': 0, 'frameStart': 0, 'frameEnd': 0, 'random': 0, 'alphaStart': 1, 'alphaEnd': 0, **fields})
    for i, (size, colours) in enumerate(((.20, red), (.09, hot))): light(f'srn_flash{i + 1:02}', {'texture': 'fxpa_flare', 'colorStart': colours[0], 'colorEnd': colours[1], 'lifeExp': GLOW, 'sizeStart': size, 'sizeEnd': round(.4 * size, 3), 'sizeStart_y': size, 'sizeEnd_y': round(.4 * size, 3)})
    for i in range(BEAM[0]):
        size = BEAM[2] * (1 if i % 2 else .5); colours = red if i % 2 else hot
        light(f'srn_flash{i + 3:02}', {'orientation': along, 'render_sel': 7, 'render': 'Motion_Blur', 'texture': 'fxpa_dot01', 'colorStart': colours[0], 'colorEnd': colours[1], 'lifeExp': BEAM[3], 'velocity': round(BEAM[1] * (i + 1) / BEAM[0], 2), 'randvel': 0, 'spread': 0, 'mass': 0,
                                       'particleRot': 0, 'blurlength': 10, 'sizeStart': size, 'sizeEnd': size, 'sizeStart_y': size, 'sizeEnd_y': size})
    return out


def wave(flash, tip):
    """The flash as a microwave pulse, which has no light of its own in the open air: pale rings square to the bore that run
    ahead of the mouth and widen, and a faint glow on it. The rings' picture is a sheet of two by two: a grid of one draws all four."""
    out = {}; along = aimed(direction((0, 1., 0))); place = ' '.join(f'{v:.5f}' for v in tip)
    for i, speed in enumerate(PULSE):
        name = f'srn_flash{i + 1:02}'
        out[name] = dressed(flash.replace('node emitter srn_flash01\n', f'node emitter {name}\n'), {'position': place, 'orientation': along, 'render_sel': 3, 'render': 'Billboard_to_Local_Z', 'texture': 'fxpa_ringwave', 'xgrid': 2, 'ygrid': 2, 'fps': 0, 'frameStart': 0, 'frameEnd': 0, 'random': 0,
                                    'colorStart': '0.85 0.95 1', 'colorEnd': '0.45 0.7 1', 'alphaStart': .8, 'alphaEnd': 0, 'lifeExp': .45, 'velocity': speed, 'randvel': 0, 'spread': 0, 'mass': 0, 'particleRot': 0, 'sizeStart': .06, 'sizeEnd': round(.18 + .05 * speed, 3), 'sizeStart_y': .06, 'sizeEnd_y': round(.18 + .05 * speed, 3)})
    name = f'srn_flash{len(PULSE) + 1:02}'; out[name] = dressed(flash.replace('node emitter srn_flash01\n', f'node emitter {name}\n'), {'position': place, 'texture': 'fxpa_flare', 'xgrid': 1, 'ygrid': 1, 'fps': 0, 'frameStart': 0, 'frameEnd': 0, 'random': 0, 'colorStart': '0.7 0.88 1', 'colorEnd': '0.4 0.65 1',
                                    'alphaStart': .7, 'alphaEnd': 0, 'lifeExp': GLOW, 'sizeStart': .14, 'sizeEnd': .05, 'sizeStart_y': .14, 'sizeEnd_y': .05})
    return out


def rocket(flash, tip, breech):
    """The flash as a launcher's: a burst of fire at the mouth, a longer one out of the open back, `breech` m behind it, and smoke
    behind that. The numbers are those of the Striker published in weapon wave 12, but the smoke's
    sheet is four by four: read as eight by four, as there, it cut every puff in half and left straight edges in the air."""
    out = {}; white, amber = ('1 1 1', '1 1 1'), ('0.988235 0.858824 0', '0.968628 0.890196 0')
    def puff(name, back, size, end, colours, **more):
        out[name] = dressed(flash.replace('node emitter srn_flash01\n', f'node emitter {name}\n'), {'position': ' '.join(f'{v:.5f}' for v in tip + (0, 0, back)), 'xgrid': 4, 'ygrid': 4, 'fps': 40, 'frameStart': 0, 'frameEnd': 15, 'texture': 'fxpa_explode1', 'colorStart': colours[0], 'colorEnd': colours[1],
                             'alphaStart': 1, 'alphaEnd': 0, 'sizeStart': round(size, 4), 'sizeEnd': round(end, 4), 'sizeStart_y': round(size, 4), 'sizeEnd_y': round(end, 4), **more})
    for i in range(9):
        colours = amber if i in (1, 4, 5) else white; puff(f'srn_flash{i + 1:02}', -.022 * i, .132 - .009 * i, .22 - .015 * i, colours, lifeExp=.3); puff(f'srn_blast{i + 1:02}', breech + .045 * i, .15 - .01 * i, .30 - .02 * i, colours, lifeExp=.35)
    for i in range(5): puff(f'srn_smoke{i + 1:02}', breech + .05 + .1 * i, .125 + .04 * i, .4 + .128 * i, ('0.62 0.6 0.56', '0.45 0.44 0.42'), texture='fxpa_smoke01', random=1, fps=0, alphaStart=.75, lifeExp=round(1.1 + .15 * i, 2))
    return out


def flame(flash, tip):
    """The flash as a flamethrower's: a ball of fire at the mouth and a stream that widens and darkens as it runs on, whose birth rate
    `sprayed` keys in the clips. The stock sheet's sixteen pictures are a fire that swells and dies."""
    out = {}; place = ' '.join(f'{v:.5f}' for v in tip); along = aimed(direction((0, 1., 0)))
    def fire(name, fields): out[name] = dressed(flash.replace('node emitter srn_flash01\n', f'node emitter {name}\n'), {'position': place, 'texture': 'fxpa_explode1', 'xgrid': 4, 'ygrid': 4, 'fps': 30, 'frameStart': 2, 'frameEnd': 13, 'random': 0, 'alphaStart': 1, 'alphaEnd': 0, **fields})
    for i, size in enumerate((.10, .06)): fire(f'srn_flash{i + 1:02}', {'colorStart': '1 0.95 0.8', 'colorEnd': '1 0.5 0.1', 'lifeExp': .3, 'sizeStart': size, 'sizeEnd': 2 * size, 'sizeStart_y': size, 'sizeEnd_y': 2 * size})
    for i, (_, speed, wander, spread, small, big, life, (start, end)) in enumerate(FLAME):
        smoke = {'texture': 'fxpa_smoke01', 'fps': 0, 'random': 1, 'frameStart': 0, 'frameEnd': 15, 'alphaStart': .35} if i == 2 else {}
        fire(f'srn_flash{i + 3:02}', {'orientation': along, 'update_sel': 1, 'update': 'Fountain', 'birthrate': 0, 'velocity': speed, 'randvel': wander, 'spread': spread, 'mass': -.15, 'particleRot': 1.5, 'lifeExp': life, 'colorStart': start, 'colorEnd': end, 'sizeStart': small, 'sizeEnd': big, 'sizeStart_y': small, 'sizeEnd_y': big, **smoke})
    return out


def flare(flash, tip):
    """The flash as a signal flare: a red glow at the mouth, a burning star that flies off along the bore, and the red smoke it leaves."""
    out = {}; place = ' '.join(f'{v:.5f}' for v in tip); along = aimed(direction((0, 1., 0)))
    def light(name, fields): out[name] = dressed(flash.replace('node emitter srn_flash01\n', f'node emitter {name}\n'), {'position': place, 'orientation': along, 'texture': 'fxpa_flare', 'xgrid': 1, 'ygrid': 1, 'fps': 0, 'frameStart': 0, 'frameEnd': 0, 'random': 0, 'alphaStart': 1, 'alphaEnd': 0, 'spread': 0, 'randvel': 0, 'mass': 0, 'velocity': 0, 'particleRot': 0, **fields})
    size = lambda a, b: {'sizeStart': a, 'sizeEnd': b, 'sizeStart_y': a, 'sizeEnd_y': b}
    light('srn_flash01', {'colorStart': '1 0.4 0.2', 'colorEnd': '1 0.1 0.05', 'lifeExp': GLOW, **size(.34, .16)})
    for i, (big, start, end) in enumerate(((.42, '1 0.18 0.1', '1 0.08 0.04'), (.20, '1 0.9 0.75', '1 0.5 0.3'))): light(f'srn_flash{i + 2:02}', {'colorStart': start, 'colorEnd': end, 'alphaEnd': .6, 'lifeExp': STAR[1], 'velocity': STAR[0], **size(big, .8 * big)})
    for i in range(5): light(f'srn_flash{i + 4:02}', {'texture': 'fxpa_smoke01', 'xgrid': 4, 'ygrid': 4, 'random': 1, 'frameEnd': 15, 'colorStart': '0.95 0.42 0.34', 'colorEnd': '0.6 0.42 0.4', 'alphaStart': .55, 'lifeExp': round(.6 + .1 * i, 2), 'velocity': round(.5 + .9 * i, 2), **size(.06 + .015 * i, .24 + .05 * i)})
    return out


def sprayed(clip, emitters=JET, before=.03, after=.025):
    """The jet runs from just before the first shot of a clip to just after its last; a stream of fire burns while the gun is aimed."""
    shots = [float(t) for t in re.findall(r'(?m)^  event (\S+) detonate', clip)]; rates = {f'srn_flash{i + 3:02}': one[0] for i, one in enumerate(emitters)}
    if not shots: return clip
    def keyed(m):
        if m[1] not in rates: return m[0]
        rows = ((0, 0), (max(shots[0] - before, .02) - .01, 0), (max(shots[0] - before, .02), rates[m[1]]), (min(shots[-1] + after, .97), rates[m[1]]), (min(shots[-1] + after, .97) + .01, 0), (1, 0)); return m[0].replace('  endnode', f'    birthratekey {len(rows)}\n' + ''.join(f'      {t:.4f} {v:g}\n' for t, v in rows) + '    endlist\n  endnode')
    return re.sub(r'(?ms)^  node emitter (\S+)\n.*?^  endnode', keyed, clip)


def effects(d, root, old, **case):
    from . import firearm_fx_pilot as fx
    read = lambda source: fx.emitter_blocks((Path(old) / source[0]).read_text(encoding='cp1252'), source[1])
    tip = native((0, d['muzzle'], d['boreZ'])); spot = lambda b: np.array([float(v) for v in re.search(r'(?m)^\s*position (.*)$', b)[1].split()])
    probe = '  verts 1\n    ' + ' '.join(str(v) for v in tip) + '\n'
    made = fx.old_effects(root, probe, read(fx.OLD_FLASH), read(fx.OLD_CASING), (0, 0, 0))
    fires = d.get('fires', 'flash')
    if fires not in FIRES: raise ValueError(f'A gun fires one of {FIRES}, not {fires}')
    if fires == 'gas': made = gas(made['srn_flash01'], tip)
    if fires == 'shock': made = shock(made)
    if fires == 'jet': made = jet(made['srn_flash01'], tip)
    if fires == 'laser': made = laser(made['srn_flash01'], tip)
    if fires == 'wave': made = wave(made['srn_flash01'], tip)
    if fires == 'flame': made = flame(made['srn_flash01'], tip)
    if fires == 'flare': made = flare(made['srn_flash01'], tip)
    if fires == 'rocket': made = rocket(made['srn_flash01'], tip, d['muzzle'] - d['breech'])
    if fires != 'flash': made.pop('srn_casing', None)
    lift = np.array([[1, 0, 0], [0, math.cos(RAKE), -math.sin(RAKE)], [0, math.sin(RAKE), math.cos(RAKE)]])
    for name, block in made.items():      # the old flash is strung along -z; the bore sits nose-up
        if name != 'srn_casing': made[name] = fx.set_field(block, 'position', ' '.join(f'{v:.5f}' for v in lift @ (spot(block) - tip) + tip))
    if 'srn_casing' in made: made['srn_casing'] = case_emitter(made['srn_casing'], d, **case)
    return made


def racked(clip, text, rack=RACK):
    """A pump gun's fire clip, or one of a gun worked by hand: the flash burns at the shot, and the case flies when the breech is opened, at `rack`. An event sets off every
    emitter of the clip, so the ones it does not mean have no particle to give at that time."""
    if ' detonate\n' not in clip: return clip
    shots = [float(t) for t in re.findall(r'(?m)^  event (\S+) detonate', clip)]; turn = (shots[-1] + rack) / 2; last = clip.rindex(' detonate\n') + len(' detonate\n'); clip = f'{clip[:last]}  event {rack:g} detonate\n{clip[last:]}'
    def keyed(m):
        block = re.search(rf'(?ms)^node emitter {re.escape(m[1])}\n.*?^endnode', text)[0]; rate = float(re.search(r'(?mi)^\s*birthrate (\S+)', block)[1]); a, b = (0., rate) if m[1] == 'srn_casing' else (rate, 0.)
        return m[0].replace('  endnode', f'    birthratekey 4\n      0 {a:g}\n      {turn:.4f} {a:g}\n      {turn + .002:.4f} {b:g}\n      1 {b:g}\n    endlist\n  endnode')
    return re.sub(r'(?ms)^  node emitter (\S+)\n.*?^  endnode', keyed, clip)


def model(baked, d, part, bitmap, old, **case):
    """The whole gun as ASCII: static frame, moving nodes, bright chamber, shadow, emitters, and a clip for every name it may be asked."""
    with pitched(d.get('pitch', 0.)): return _model(baked, d, part, bitmap, old, **case)


def _model(baked, d, part, bitmap, old, **case):
    from . import firearm_fx_pilot as fx
    root = resref(part); data = np.load(Path(baked) / 'parts.npz'); at = places(d); nodes = ''
    moving = [name for name in (*MOVING, 'cylinder', 'pump', 'reel', 'lever', 'belt') if f'{name}_p' in data]                         # a striker-fired design has no hammer
    for name in ('frame', *moving):
        pivot = np.array(pivots(d)[name]); p = direction(data[f'{name}_p'] - pivot); n = direction(data[f'{name}_n'])
        nodes += mesh_node('gun' if name == 'frame' else name, root, p, n, data[f'{name}_u'], bitmap, at[name], turned(d['hammerCocked']) if name == 'hammer' else '0 0 0 0')
    if d.get('chrome'): p, n, u = chrome_mesh(d['chrome']); nodes += mesh_node('chrome', root, native(p), direction(n), u, CHROME, light=SHINE)
    cast = native(boxes(d)); nodes += mesh_node('cast', root, cast, flat(cast), np.zeros((*cast.shape[:2], 2)), 'NULL', shadow=1, render=0)
    text = f'newmodel {root}\nsetsupermodel {root} NULL\nclassification Character\nsetanimationscale 1\nbeginmodelgeom {root}\nnode dummy {root}\n  parent NULL\nendnode\n{nodes}endmodelgeom {root}\n\ndonemodel {root}\n'
    fx_nodes = effects(d, root, old, **case); muzzle, fx.muzzle = fx.muzzle, lambda _text: native((0, d['muzzle'], d['boreZ']))
    try: text = fx.tagged_gun(text, d.get('clips', 'fire_pst'), 'replaced', True, fx.BURST_TIME, fx_nodes)
    finally: fx.muzzle = muzzle
    pumps = lambda clip: 'pumpStroke' in d or 'pumpClip' in d and clip.startswith(f"newanim {d['pumpClip']}_")      # a pistol's pump gun is pumped in a clip of its own and only kicks in the pistol's
    def keyed(m): one = d if 'pumpStroke' in d or not pumps(m[0]) else {**d, 'pumpStroke': d['stroke']}; return m[0].replace('doneanim', key_nodes(one, [float(t) for t in re.findall(r'(?m)^  event (\S+) detonate', m[0])], root, moving) + 'doneanim', 1)
    def handled(m): shots = [float(t) for t in re.findall(r'(?m)^  event (\S+) detonate', m[0])]; return racked(keyed(m), text, round(shots[0] - .5 + BY_HAND[d['worked']][2], 4)) if by_hand(d, shots) and 'srn_casing' in fx_nodes else keyed(m)
    text = re.sub(r'(?ms)^newanim .*?^doneanim[^\n]*\n', handled if 'worked' in d else (lambda m: racked(keyed(m), text) if pumps(m[0]) else keyed(m)) if 'pumpStroke' in d or 'pumpClip' in d else (lambda m: sprayed(keyed(m))) if d.get('fires') == 'jet' else (lambda m: sprayed(keyed(m), FLAME, *BURN)) if d.get('fires') == 'flame' else keyed, text)
    return text if text.rstrip().endswith(f'donemodel {root}') else text.rstrip('\n') + f'\ndonemodel {root}\n'


def grip_sections(baked, fractions=(.1, .25, .5, .75, .9), usable=.0525901):
    """Thickness and width of the grip across its own axis (native y), measured on the finished mesh. A level
    the grip does not reach has None."""
    p = native(np.load(Path(baked) / 'parts.npz')['frame_p']) - ORIGIN; rows = []
    for fraction in fractions:
        level = (fraction - .5) * usable; hits = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            s, e = p[:, a], p[:, b]; over = (s[:, 1] - level) * (e[:, 1] - level) < 0; s, e = s[over], e[over]
            hits.append(s + (e - s) * ((level - s[:, 1]) / (e[:, 1] - s[:, 1]))[:, None])
        hits = np.concatenate(hits); hits = hits[np.abs(hits[:, 2]) < .06]; across = [float(np.ptp(hits[:, axis])) if len(hits) else None for axis in (0, 2)]
        rows.append({'fractionFromPommel': fraction, 'depth': across[0], 'visibleFaceWidth': across[1]})
    return rows


def sheets(out, scale=10000):
    """What is painted, not built: lettering, panel lines, the grip's stippling. Red darkens, green lightens."""
    from PIL import Image, ImageChops, ImageDraw, ImageFont
    out = Path(out); out.mkdir(parents=True, exist_ok=True); size = (round((SHEET[1] - SHEET[0]) * scale), round((SHEET[3] - SHEET[2]) * scale))
    font = lambda height, name='bahnschrift.ttf': ImageFont.truetype(name, round(height * scale))
    for side in ('right', 'left'):
        layers = [Image.new('L', size), Image.new('L', size)]; flip = side == 'left'
        at = lambda y, z: ((y - SHEET[0]) * scale, (SHEET[3] - z) * scale); draw = [ImageDraw.Draw(layer) for layer in layers]
        def words(text, y, z, height, layer=0):      # y: the end the text starts from as the viewer reads it
            one = Image.new('L', size); x, top = at(y, z); x = size[0] - x if flip else x
            ImageDraw.Draw(one).text((x, top), text, font=font(height), fill=255); one = one.transpose(Image.FLIP_LEFT_RIGHT) if flip else one
            layers[layer].paste(ImageChops.lighter(layers[layer], one)); draw[layer] = ImageDraw.Draw(layers[layer])
        line = lambda points, width=.0005, layer=0, value=255: draw[layer].line([at(*p) for p in points], fill=value, width=max(1, round(width * scale)), joint='curve')
        if side == 'left': words('SHRIKE', .098, .1120, .0125); words('10', .046, .1120, .0125); words('10 MM AUTO', .087, .0945, .0050)
        else: words('SHRIKE 10', .022, .0925, .0065); words('A 7731904', .118, .0670, .0045, 1)
        lean = lambda y, z: (y + math.tan(RAKE) * z, z)
        panel = [lean(*c) for c in ((-.027, -.053), (.025, -.053), (.028, -.040), (.025, .002), (.016, .016), (-.020, .022), (-.030, .010), (-.029, -.040))]
        mask = Image.new('L', size); ImageDraw.Draw(mask).polygon([at(*c) for c in panel], fill=255); dots = Image.new('L', size); pen = ImageDraw.Draw(dots)
        for i in range(-40, 40):
            for j in range(-60, 40):
                y, z = at(*lean(i * .0022 + (j % 2) * .0011, j * .0019)); pen.ellipse([y - 6, z - 6, y + 6, z + 6], fill=235)
        badge = at(*lean(-.001, -.018)); reach = .0095 * scale; ImageDraw.Draw(mask).ellipse([badge[0] - reach, badge[1] - reach, badge[0] + reach, badge[1] + reach], fill=0)
        layers[0].paste(ImageChops.lighter(layers[0], ImageChops.multiply(dots, mask))); draw[0] = ImageDraw.Draw(layers[0]); line([*panel, panel[0]], .0007)
        draw[0].ellipse([badge[0] - reach, badge[1] - reach, badge[0] + reach, badge[1] + reach], outline=255, width=8)
        cy, cz = lean(-.001, -.018); wing = [(-.0060, .0035), (.0010, .0010), (.0065, .0045), (.0030, -.0010), (.0010, -.0060), (-.0015, -.0010)]
        draw[1].polygon([at(cy + a, cz + b) for a, b in wing], fill=230)
        line([(-.030, .0615), (.020, .0600), (.0485, .0600)]); line([(.1180, .0590), (.1700, .0590)])                                  # frame seams
        for y in (.126, .150): line([(y, .0370), (y, .0530)], .0006)                                                               # the sight module's joints
        for y, z in ((.138, .0450), (.1620, .0450)): c = at(y, z); draw[0].ellipse([c[0] - 16, c[1] - 16, c[0] + 16, c[1] + 16], outline=255, width=5); draw[0].line([c[0] - 10, c[1] - 10, c[0] + 10, c[1] + 10], fill=255, width=5)
        c = at(-.0455, .0690); draw[1].ellipse([c[0] - 11, c[1] - 11, c[0] + 11, c[1] + 11], fill=255)                                # safety dot
        Image.merge('RGB', (*layers, Image.new('L', size))).save(out / f'sheet-{side}.png')


TALL = .79


def sheet_width(tall):
    """How many times the gun's length the texture is wide."""
    return max(1., tall / TALL)


def rim(picture, inside, wide=14):
    """Pixels of a white line drawn along the edge of some catalogue pictures: close to it and half again as bright as the metal behind."""
    from scipy import ndimage
    value = picture.max(-1).astype(np.float32); deep = ndimage.distance_transform_edt(np.pad(inside, 1))[1:-1, 1:-1]; far = (deep > wide).astype(np.float32); sigma = 1.5 * wide
    behind = ndimage.gaussian_filter(value * far, sigma) / np.maximum(ndimage.gaussian_filter(far, sigma), 1e-3); return ndimage.binary_dilation(inside & (deep <= wide) & (value > 1.5 * behind) & (value > 90) & (behind > 0), iterations=2)


BLACK = 16                                                     # a picture's openings are darker than this in every channel; blackened steel is not


def dimmed(picture):
    """A picture's colours as the texture has them: the game's light lifts bright metal by about a fifth (client 2026-12-23)."""
    value = picture.max(-1, keepdims=True) / 255; return (picture * (1 - .20 * np.clip((value - .2) / .35, 0, 1))).astype(np.uint8)


def skin(picture, mask, out, size=2048):
    """The catalogue picture as a traced gun's texture: its foreground from edge to edge, the outside filled with the
    nearest inside colour, and five plain squares for what the picture does not show (procgun_traced.SWATCH). A gun
    more than TALL times as high as it is long is drawn smaller, so that it leaves the squares free."""
    from PIL import Image
    from scipy import ndimage
    picture = np.asarray(Image.open(picture).convert('RGB')); inside = np.asarray(Image.open(mask).convert('L')) > 127
    rows, columns = np.flatnonzero(inside.any(1)), np.flatnonzero(inside.any(0)); box = np.s_[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1]
    tall = (rows[-1] + 1 - rows[0]) / (columns[-1] + 1 - columns[0])
    solid = ndimage.binary_erosion(inside, iterations=5) & ~rim(picture, inside)      # the outermost pixels are the picture's bright or black rim
    source = solid & ~ndimage.binary_dilation(solid & (picture.max(-1) < BLACK), iterations=4); source = source if source.any() else solid      # a black slot close under the edge is not the edge's colour: the Antioch-2's ran up over its rail
    nearest = ndimage.distance_transform_edt(~source, return_distances=False, return_indices=True); filled = np.where(solid[..., None], picture, picture[tuple(nearest)])[box]
    filled = Image.fromarray(dimmed(filled)).resize((round(size / sheet_width(tall)), round(size * tall / sheet_width(tall))), Image.LANCZOS)
    rng = np.random.default_rng(3); sheet = np.zeros((size, size, 3)); fifth = size // 5; grain = ndimage.gaussian_filter1d(rng.normal(0, 1, (size, size)), 9, axis=1) * 3
    for i, colour in enumerate(((20, 20, 22), (44, 45, 48), (128, 98, 52), (128, 74, 48), (142, 144, 148))): sheet[:, i * fifth:(i + 1) * fifth] = colour
    sheet = Image.fromarray((sheet * (1 + .12 * grain[..., None])).clip(0, 255).astype(np.uint8)); sheet.paste(filled, (0, 0)); Path(out).mkdir(parents=True, exist_ok=True); sheet.save(Path(out) / 'diffuse.png'); return sheet


def icon(render, out, part, turn=24):
    """The inventory picture: the baked gun's right side, muzzle up and right as the other pistols lie."""
    from PIL import Image, ImageEnhance
    size = (64, 128) if base_item(part) == 6 else (32, 64); image = Image.open(render).convert('RGBA').convert('RGBa').rotate(turn, expand=True, resample=Image.BICUBIC).convert('RGBA'); image = image.crop(image.getchannel('A').point(lambda v: 255 * (v > 20)).getbbox())
    k = min((size[0] - 2) / image.width, (size[1] - 2) / image.height); image = image.convert('RGBa').resize((round(image.width * k), round(image.height * k)), Image.LANCZOS).convert('RGBA')
    alpha = image.getchannel('A'); image = ImageEnhance.Brightness(image.convert('RGB')).enhance(1.35); image.putalpha(alpha)
    canvas = Image.new('RGBA', size); canvas.paste(image, ((size[0] - image.width) // 2, (size[1] - image.height) // 2)); Path(out).mkdir(parents=True, exist_ok=True); canvas.save(Path(out) / f'i{resref(part)}.tga'); return canvas


OLD_IDS = {'ingram-smartgun-x': 'sre9a211be', 'sr4-ak-98-84e46602ea': 'sra84e4660', 'colt-l36-pistol': 'sr_cl36'}      # the first three published guns are named otherwise than their ids say


def names(item, part):
    """The published names of a catalogue item at this part number, as itemkit's other firearms have them."""
    found = re.fullmatch(r'sr4-[a-z0-9-]+-([0-9a-f]{10})', item)
    if not found and item not in OLD_IDS: raise ValueError(f'Not a catalogue item id: {item}')
    prefix = OLD_IDS.get(item) or 'sr' + found[1][:8]; part = number(part)
    return {'blueprint': f'{prefix}_{part % 10}', 'texture': f'{prefix}_{part:03d}', 'hak': f'{prefix}h'}


def described(item, part, title):
    """What the item's text calls a gun: a two-handed one by its name, a one-hand one a pistol unless its design's `kind` says otherwise ('' when the name says it)."""
    from .traced_pistols import GUNS
    d = next((d for d in GUNS.values() if d['item'] == item), {}); kind = d.get('kind')
    if kind is None and base_item(part) == 61:
        if d.get('fires', 'flash') not in ('flash', 'flash only') or d.get('clips') == 'fire_smg' and not title.lower().endswith('pistol'): raise ValueError(f'{title} is not a plain pistol: say in its design what `kind` of weapon it is')
        kind = '' if title.lower().endswith('pistol') else 'pistol'
    return f'{title} {kind}.' if kind else f'{title}.'


def own_files(folder, part, texture):
    """The names of the files a gun's package holds, by what its compiled model in this folder shows and throws; other guns' files may lie beside them."""
    model = resref(part); shown = Path(folder) / f'{model}.mdl'; body = shown.read_bytes() if shown.is_file() else b''; own = {f'{model}.mdl', f'i{model}.tga', f'{texture}.tga'}
    if CHROME.encode() in body: own.add(f'{CHROME}.tga')
    return own | {f'{case}.{kind}' for case in CASES.values() if case.encode() in body for kind in ('mdl', 'tga')}      # not every gun throws cases


def package(resources, out, part, item, title, replaces=()):
    """OUT/native: the compiled files and the item's blueprint in one HAK, and the record `publish.survey_firearm` reads. `replaces`: the package's files
    whose names the base game uses too (allowed by the user, 2026-11-15), which `publish` wants declared."""
    import hashlib, shutil, tempfile
    from .moving_gun_fixture import blueprint
    from .publish import REPO, Tools
    name = names(item, part); model = resref(part); native_dir = Path(out).resolve() / 'native'
    expected = own_files(resources, part, name['texture']); thrown = [case for case in CASES.values() if f'{case}.mdl' in expected]
    found = {p.name for p in Path(resources).iterdir()}
    if found != expected: raise ValueError(f'The package holds exactly {sorted(expected)}, not {sorted(found)}')
    if name['texture'].encode() not in (Path(resources) / f'{model}.mdl').read_bytes(): raise ValueError(f'The model does not name its texture {name["texture"]}')
    if any((Path(resources) / f'{one}.mdl').read_bytes()[:4] != bytes(4) for one in (model, *thrown)): raise ValueError('The models are not compiled')
    held = native_dir / 'resources'; shutil.copytree(resources, held); tools = Tools(REPO, None)
    for shared in (f'{case}.{kind}' for case in thrown for kind in ('mdl', 'tga')):       # every gun uses the published case; the compiler does not write the same bytes twice
        if (held / shared).is_file() and (REPO / 'srn_weapon' / shared).is_file(): shutil.copyfile(REPO / 'srn_weapon' / shared, held / shared)
    item_blueprint = blueprint(name['blueprint'], part); item_blueprint['LocalizedName']['value'] = {'0': title}
    with tempfile.TemporaryDirectory() as work:
        shipped = REPO / 'srn_weapon' / f'{name["blueprint"]}.uti'       # a published gun is recreated under its own blueprint, byte for byte
        if shipped.is_file():
            shutil.copyfile(shipped, held / shipped.name); item_blueprint = tools.to_json(shipped, work)
            slot = {'b': 1, 'm': 2, 't': 3}[model[6]]; shows = item_blueprint[f'ModelPart{slot}']['value']
            if shows != number(part): raise ValueError(f'{shipped.name} shows part {shows}, not {part}')
        else: item_blueprint['Description']['value'] = {'0': described(item, part, title)}; tools.to_gff(item_blueprint, held / f'{name["blueprint"]}.uti', work)
        if tools.to_json(held / f'{name["blueprint"]}.uti', work) != item_blueprint: raise ValueError('The blueprint did not read back as written')
    hak = native_dir / f'{name["hak"]}.hak'; tools.run('erf', '-c', '-e', 'HAK', '-f', hak, held)
    record = {'schemaVersion': 1, 'route': 'procedural (tools/itemkit/procgun.py)', 'item': item, 'baseItem': base_item(part), 'hak': {'path': str(hak), 'sha256': hashlib.sha256(hak.read_bytes()).hexdigest()},
              'identity': {'blueprint': name['blueprint'], 'displayName': title}, 'allocation': {'itemClass': model[:5], 'slot': model[6], 'placeholders': [], 'resources': sorted(p.name for p in held.iterdir()), **({'replacesStock': sorted(replaces)} if replaces else {})}}
    (native_dir / 'native.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8'); return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0]); acts = parser.add_subparsers(dest='action', required=True)
    acts.add_parser('sheets').add_argument('out', type=Path)
    one = acts.add_parser('model'); one.add_argument('baked', type=Path); one.add_argument('out', type=Path); one.add_argument('--part', type=part_name, required=True)
    one.add_argument('--name', required=True); one.add_argument('--old', type=Path, required=True); one.add_argument('--design', type=Path); one.add_argument('--case', type=json.loads, default={})
    one = acts.add_parser('skin'); one.add_argument('picture', type=Path); one.add_argument('mask', type=Path); one.add_argument('out', type=Path)
    one = acts.add_parser('icon'); one.add_argument('render', type=Path); one.add_argument('out', type=Path); one.add_argument('--part', type=part_name, required=True)
    one = acts.add_parser('package'); one.add_argument('resources', type=Path); one.add_argument('out', type=Path); one.add_argument('--part', type=part_name, required=True)
    one.add_argument('--item', required=True); one.add_argument('--title', required=True)
    a = parser.parse_args(argv)
    if a.action == 'sheets': sheets(a.out)
    elif a.action == 'package': print(json.dumps(package(a.resources, a.out, a.part, a.item, a.title), indent=1))
    elif a.action == 'skin': skin(a.picture, a.mask, a.out)
    elif a.action == 'icon': icon(a.render, a.out, a.part)
    else:
        from PIL import Image
        d = {**DESIGN, **(json.loads(a.design.read_text(encoding='utf-8')) if a.design else {})}; a.out.mkdir(parents=True, exist_ok=True)
        text = model(a.baked, d, a.part, a.name, a.old, **a.case); (a.out / f'{resref(a.part)}.mdl').write_bytes(text.encode('ascii'))
        for kind, case in CASES.items():
            if case in text: (a.out / f'{case}.mdl').write_bytes(case_model(*SHELLS.get(kind, (d['boreRadius'], .029)), case).encode('ascii')); case_picture(hull=kind == 'shotgun').save(a.out / f'{case}.tga')
        if d.get('chrome'): chrome_picture().save(a.out / f'{CHROME}.tga')
        Image.open(a.baked / 'diffuse.png').convert('RGB').save(a.out / f'{a.name}.tga')
        data = np.load(a.baked / 'parts.npz')
        print(json.dumps({'triangles': {k[:-2]: len(data[k]) for k in data if k.endswith('_p')}, 'case': len(case_mesh(1, 1)[0]), 'clips': len(re.findall(r'(?m)^newanim ', text)), 'grip': grip_sections(a.baked)}, indent=1))
    return 0


if __name__ == '__main__': sys.exit(main())
