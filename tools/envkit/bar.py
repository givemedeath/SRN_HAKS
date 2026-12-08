"""Bar counters built here, not generated: modular pieces of one counter, written as model folders (model.glb and
its four maps) that a game set reads as it reads a Meshy download.

A bar is laid out of pieces, and pieces that are generated never meet: each comes out with its own height, depth and
panelling, so a run of them steps at every join (Happenstance's straight, corner and end pieces, sheet 61, were
generated and never published; user, 2026-12-07: "we should probably procedurally generate the modular bar parts").
So the counter's cross-section is stated once (`profile`) and every piece is that section carried along a line: straight
runs, a quarter turn either way and a rounded end, as the sheet draws them. Their maps repeat every MODULE metres
along the counter, a panel to a module with half a post at each end, so pieces laid end to end are one counter. A
style (`STYLES`) is the same counter in other materials (user, 2026-12-07: "a few styles").

Measures are in metres in the game's frame: x along the counter, y across it (the customers stand on the +y side, a model's front),
z up."""
import hashlib
import json
from pathlib import Path

import numpy as np

from . import fresh, local, require
from .track import _noise, _smooth, write_glb

HEIGHT = 1.10  # the counter's top: bar height
TOP = 0.06  # the top's thickness
BODY = 0.30  # from the counter's middle to the face of its panels, either way
REACH = 0.35  # from its middle to the edge of its top
FOOT = 0.32  # from its middle to the face of its plinth
PLINTH = 0.12  # the plinth's height
STRIP = 0.04  # the light strip's height, under the top
MODULE = 1.0  # a panel's length along the counter: the maps repeat every one
POST = 0.08  # a post's width, half of it at each end of a module
PROUD = 0.022  # how far a post stands out from the panels
RADIUS = 1.05  # a corner's radius at the counter's middle
STEP = np.radians(7.5)  # a curve's faces turn this far each
SIZE = 1024
INSET = 2  # pixels kept off a band's edge, so that a filtered sample stays inside it
# Rows of the maps, top to bottom: each band is a strip of the counter's surface, run along it.
BANDS = {'top': (0, 320), 'panel': (320, 704), 'back': (704, 880), 'plinth': (880, 936), 'lip': (936, 964), 'strip': (964, 984), 'plain': (984, 1024)}
PIECES = ('straight1', 'straight2', 'straight3', 'cornerOut', 'cornerIn', 'end')

# A style is the counter's materials (user, 2026-12-07: club, neon, scrap and a corporate lounge): colours are sRGB 0-1.
# `strip` None is a counter with no light; `glow` is how a game set tells the strip's light from what stands by it.
STYLES = {
    # Happenstance's own (sheet 61): a worn steel top over dark panelled fronts, lit red from under the top.
    'club': {'top': 'steel', 'topColour': (0.3, 0.31, 0.33), 'panel': 'framed', 'panelColour': (0.115, 0.095, 0.09), 'carcassColour': (0.1, 0.085, 0.08),
             'trimColour': (0.2, 0.17, 0.16), 'trimMetal': 0.4, 'wear': (0.36, 0.2, 0.13), 'strip': (1.0, 0.1, 0.13), 'glow': {'saturation': 0.6, 'value': 0.6}},
    # Black glass lit at every edge: a cyan strip under the top and in the top's edge, a magenta line in each panel.
    'neon': {'top': 'gloss', 'topColour': (0.02, 0.02, 0.028), 'panel': 'neon', 'panelColour': (0.02, 0.02, 0.03), 'carcassColour': (0.05, 0.05, 0.06),
             'trimColour': (0.1, 0.1, 0.12), 'trimMetal': 0.9, 'wear': (0.2, 0.2, 0.22), 'accent': (1.0, 0.12, 0.72), 'strip': (0.1, 0.9, 1.0),
             'glow': {'saturation': 0.5, 'value': 0.6}},
    # A gang's bar knocked up from scrap: tread plate over corrugated sheet between angle irons, no light (user, 2026-12-07: "drop the welded plate": one painted on every panel read as a pattern).
    'scrap': {'top': 'plate', 'topColour': (0.3, 0.3, 0.31), 'panel': 'corrugated', 'panelColour': (0.36, 0.38, 0.39), 'carcassColour': (0.16, 0.15, 0.14),
              'trimColour': (0.17, 0.16, 0.15), 'trimMetal': 0.5, 'wear': (0.38, 0.19, 0.1), 'strip': None},
    # A corporate lounge: polished black stone over dark veneer with brass posts and a brass line, a thin warm light under the top.
    'lounge': {'top': 'stone', 'topColour': (0.045, 0.045, 0.05), 'panel': 'veneer', 'panelColour': (0.2, 0.11, 0.06), 'carcassColour': (0.14, 0.08, 0.045),
               'trimColour': (0.62, 0.47, 0.2), 'trimMetal': 0.9, 'wear': (0.3, 0.2, 0.12), 'strip': (1.0, 0.8, 0.5), 'glow': {'saturation': 0.3, 'value': 0.8}},
}


def profile():
    """[(y0, z0, y1, z1, band, across0, across1, (ny, nz))] of the counter's cross-section from the foot of its front
    round over its top to the foot of its back: each run of it, the band it is painted from, how far through the band
    its two ends lie, and the way it faces. Its outline is the same either side of its middle, so a rounded end meets
    both; only the paint differs, panels to the front and the bartender's shelves behind."""
    side = []
    for sign, face in ((1, 'panel'), (-1, 'back')):
        rise = HEIGHT - TOP - PLINTH  # the face's height: a strip of light, where the style has one, over the panel
        runs = [(FOOT, 0.0, FOOT, PLINTH, 'plinth', 1.0, 0.0, (sign, 0)), (FOOT, PLINTH, BODY, PLINTH, 'plain', 0.2, 0.3, (0, 1)),
                (BODY, PLINTH, BODY, HEIGHT - TOP - STRIP, face, 1.0, STRIP / rise if face == 'back' else 0.0, (sign, 0)),
                (BODY, HEIGHT - TOP - STRIP, BODY, HEIGHT - TOP, face if face == 'back' else 'strip', STRIP / rise if face == 'back' else 1.0, 0.0, (sign, 0)),
                (BODY, HEIGHT - TOP, REACH, HEIGHT - TOP, 'plain', 0.5, 0.6, (0, -1)), (REACH, HEIGHT - TOP, REACH, HEIGHT, 'lip', 1.0, 0.0, (sign, 0))]
        runs = [(sign * y0, z0, sign * y1, z1, band, a0, a1, facing) for y0, z0, y1, z1, band, a0, a1, facing in runs]
        side.append(runs if sign == 1 else [(y1, z1, y0, z0, band, a1, a0, facing) for y0, z0, y1, z1, band, a0, a1, facing in reversed(runs)])
    return side[0] + [(REACH, HEIGHT, -REACH, HEIGHT, 'top', 0.0, 1.0, (0, 1))] + side[1]


def _v(band, across):
    """v of a point `across` (0-1) through a band, kept INSET pixels off its edges."""
    top, bottom = BANDS[band]
    return (top + INSET + across * (bottom - top - 2 * INSET)) / SIZE


class _Mesh:
    def __init__(self):
        self.vertices, self.normals, self.uvs, self.faces = [], [], [], []

    def quad(self, corners, uvs, normals):
        """Two faces over four corners given in order round the quad, each with its own normal, wound to be seen from
        the side the normals point to. A quad two of whose corners are one point (a fan's middle) is one face."""
        corners = np.asarray(corners, float); normals = np.asarray(normals, float); start = len(self.vertices)
        self.vertices += list(corners); self.uvs += list(np.asarray(uvs, float)); self.normals += list(normals / np.linalg.norm(normals, axis=1, keepdims=True))
        for face in ((0, 1, 2), (0, 2, 3)):
            a, b, c = corners[list(face)]; across = np.cross(b - a, c - a)
            if np.linalg.norm(across) > 1e-12:
                self.faces.append([start + i for i in (face if across @ normals[list(face)].sum(0) > 0 else face[::-1])])

    def arrays(self):
        return np.array(self.vertices), np.array(self.normals), np.array(self.uvs), np.array(self.faces)


def line(piece):
    """[[(x, y, heading)]] along the middle of a piece's counter, a list of samples for each module of its maps. A
    straight run heads along +x from the origin. A corner turns a quarter about RADIUS: `cornerOut` to the right, its
    customers round the outside of the curve, `cornerIn` to the left, its customers inside it. The maps are spread
    over whole modules by the length of the panelled face, so a corner's panels are whole ones too."""
    if piece.startswith('straight'):
        return [[(float(module), 0.0, 0.0), (float(module + 1), 0.0, 0.0)] for module in range(int(piece[len('straight'):]))]
    turn = {'cornerOut': -1, 'cornerIn': 1}[piece]; modules = max(1, round(np.pi / 2 * (RADIUS - turn * BODY) / MODULE))
    steps = int(np.ceil((np.pi / 2) / STEP / modules)); at = lambda angle: (RADIUS * float(np.sin(angle)), turn * RADIUS * float(1 - np.cos(angle)), turn * float(angle))
    return [[at((module + index / steps) * (np.pi / 2) / modules) for index in range(steps + 1)] for module in range(modules)]


def _across(sample, y, z):
    x, across, heading = sample
    return (x - np.sin(heading) * y, across + np.cos(heading) * y, z)


def _facing(sample, facing):
    return (-np.sin(sample[2]) * facing[0], np.cos(sample[2]) * facing[0], facing[1])


def _cut(made, sample, outward):
    """The flat face where a piece is cut off, across the counter at `sample` and facing `outward` (1 on along the
    line, -1 back along it): seen only where a run stops with no end piece."""
    heading = sample[2]; normal = (outward * np.cos(heading), outward * np.sin(heading), 0.0)
    for y0, y1, z0, z1 in ((-FOOT, FOOT, 0.0, PLINTH), (-BODY, BODY, PLINTH, HEIGHT - TOP), (-REACH, REACH, HEIGHT - TOP, HEIGHT)):
        corners = [_across(sample, y0, z0), _across(sample, y1, z0), _across(sample, y1, z1), _across(sample, y0, z1)]
        made.quad(corners, [(0.05 + 0.1 * (y + REACH), _v('plain', 0.7 + 0.25 * z / HEIGHT)) for y, z in ((y0, z0), (y1, z0), (y1, z1), (y0, z1))], [normal] * 4)


def _post(made, place, facing, side):
    """Half a post at a module's end, standing PROUD of the panels from the plinth to the top: `place(along, out, z)`
    gives a point `along` metres into the module from its end and `out` metres from the counter's middle, `facing(x)`
    the way a face looks that looks `x` along the module (0 straight out). `side` is 0 at a module's start, 1 at its end."""
    half = POST / 2; u = lambda along: along / MODULE if side == 0 else 1 - along / MODULE
    low, high = PLINTH, HEIGHT - TOP
    made.quad([place(0.0, BODY + PROUD, low), place(half, BODY + PROUD, low), place(half, BODY + PROUD, high), place(0.0, BODY + PROUD, high)],
              [(u(0.0), _v('panel', 1.0)), (u(half), _v('panel', 1.0)), (u(half), _v('panel', 0.0)), (u(0.0), _v('panel', 0.0))], [facing(0)] * 4)
    made.quad([place(half, BODY, low), place(half, BODY + PROUD, low), place(half, BODY + PROUD, high), place(half, BODY, high)],
              [(u(half * 0.5), _v('panel', 1.0)), (u(half * 0.8), _v('panel', 1.0)), (u(half * 0.8), _v('panel', 0.0)), (u(half * 0.5), _v('panel', 0.0))], [facing(1)] * 4)


def _made(piece):
    """A piece's mesh as it is drawn, its counter's middle running from the origin (`line`; `end` rounds the counter
    off from the origin on along +x)."""
    require(piece in PIECES, 'A piece of bar is one of ' + ', '.join(PIECES) + ': ' + str(piece))
    made = _Mesh()
    if piece == 'end':
        # The front half of the section turned half a circle about the counter's end: its panels run on round the
        # end to the bartender's side, a module of them, and its top is the top's own paint laid flat.
        steps = int(round(np.pi / STEP)); front = [run for run in profile() if run[4] != 'top' and run[0] >= 0 and run[2] >= 0]
        turned = lambda angle, d, z: (d * float(np.cos(angle)), d * float(np.sin(angle)), z)  # 90 degrees is the customers' side
        for index in range(steps):
            a0, a1 = np.pi / 2 - index * np.pi / steps, np.pi / 2 - (index + 1) * np.pi / steps; u0, u1 = index / steps, (index + 1) / steps
            for y0, z0, y1, z1, band, across0, across1, (ny, nz) in front:
                out = lambda angle: (ny * np.cos(angle), ny * np.sin(angle), nz)
                made.quad([turned(a0, y0, z0), turned(a1, y0, z0), turned(a1, y1, z1), turned(a0, y1, z1)],
                          [(u0, _v(band, across0)), (u1, _v(band, across0)), (u1, _v(band, across1)), (u0, _v(band, across1))], [out(a0), out(a1), out(a1), out(a0)])
            rim = [turned(a0, REACH, HEIGHT), turned(a1, REACH, HEIGHT)]
            for side, angle, sense in ((0, np.pi / 2, -1), (1, -np.pi / 2, 1)) if index == 0 else ():  # where the end meets the run, either side
                step = lambda along, out, z, angle=angle, sense=sense: turned(angle + sense * along / out, out, z)  # into the end from where it meets the run
                look = lambda x, angle=angle, sense=sense: ((np.cos(angle), np.sin(angle), 0.0) if x == 0 else (-sense * np.sin(angle), sense * np.cos(angle), 0.0))
                _post(made, step, look, side)
            flat = lambda point: (point[0] / MODULE, _v('top', (REACH - point[1]) / (2 * REACH)))
            made.quad([(0.0, 0.0, HEIGHT), rim[0], rim[1], (0.0, 0.0, HEIGHT)], [flat((0.0, 0.0)), flat(rim[0]), flat(rim[1]), flat((0.0, 0.0))], [(0, 0, 1)] * 4)
        return made
    modules = line(piece)
    for samples in modules:  # each module's faces have the whole of the maps' width, so the maps start again at every panel
        for index, (first, second) in enumerate(zip(samples, samples[1:])):
            u0, u1 = index / (len(samples) - 1), (index + 1) / (len(samples) - 1)
            for y0, z0, y1, z1, band, across0, across1, facing in profile():
                made.quad([_across(first, y0, z0), _across(second, y0, z0), _across(second, y1, z1), _across(first, y1, z1)],
                          [(u0, _v(band, across0)), (u1, _v(band, across0)), (u1, _v(band, across1)), (u0, _v(band, across1))],
                          [_facing(first, facing), _facing(second, facing), _facing(second, facing), _facing(first, facing)])
        for side, sample in ((0, samples[0]), (1, samples[-1])):
            heading = sample[2]; sense = 1 if side == 0 else -1  # into the module from its end
            step = lambda along, out, z, sample=sample, sense=sense: tuple(np.array(_across(sample, out, z)) + sense * along * np.array([np.cos(sample[2]), np.sin(sample[2]), 0.0]))
            look = lambda x, heading=heading, sense=sense: ((-np.sin(heading), np.cos(heading), 0.0) if x == 0 else (sense * np.cos(heading), sense * np.sin(heading), 0.0))
            _post(made, step, look, side)
    _cut(made, modules[0][0], -1); _cut(made, modules[-1][-1], 1)
    return made


def _middle(vertices):
    """The middle of a piece's footprint: a conversion stands a model there (`convert.stand`), so a piece is built there."""
    return np.array([(vertices[:, 0].min() + vertices[:, 0].max()) / 2, (vertices[:, 1].min() + vertices[:, 1].max()) / 2, 0.0])


def mesh(piece):
    """(vertices, normals, uvs, faces) of a piece standing on z = 0 over the middle of its footprint, as a conversion
    leaves it. The floor is left out: nothing sees it."""
    vertices, normals, uvs, faces = _made(piece).arrays()
    return vertices - _middle(vertices), normals, uvs, faces


def joints(piece):
    """[(x, y, heading in degrees)] where a piece meets the next, on the piece as `mesh` gives it: the middle of its
    counter at each cut, heading on out of the piece. A layout chains pieces by these."""
    middle = _middle(_made(piece).arrays()[0]); place = lambda x, y, heading: (round(float(x - middle[0]), 4), round(float(y - middle[1]), 4), round(float(heading), 3))
    if piece == 'end':
        return [place(0.0, 0.0, 180.0)]
    modules = line(piece); first, last = modules[0][0], modules[-1][-1]
    return [place(first[0], first[1], np.degrees(first[2]) + 180.0), place(last[0], last[1], np.degrees(last[2]))]


def _relief(height, strength=2.0):
    """A normal map from heights, the way glTF reads it: green up the picture."""
    along = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2; down = np.gradient(height, axis=0)
    normal = np.stack([-strength * along, strength * down, np.ones_like(height)], -1)
    return normal / np.linalg.norm(normal, axis=-1, keepdims=True)


def _shade(bump, strength=0.9):
    """How a relief is lit from over the left shoulder, to paint into its colour: the game's own light is flat on it."""
    return (1 + strength * (-0.5 * (np.roll(bump, -1, 1) - np.roll(bump, 1, 1)) / 2 - 0.9 * np.gradient(bump, axis=0)) * 4).clip(0.55, 1.5)


def maps(style='club', seed=0):
    """{base_color, metallic, roughness, normal} of a style as SIZE-square arrays (0-1; colour and normal RGB), each
    seamless from its first column to its last: a module of the counter, half a post at either end of it."""
    require(style in STYLES, 'A style of bar is one of ' + ', '.join(STYLES) + ': ' + str(style))
    look = STYLES[style]; rng = np.random.default_rng(seed)
    colour = np.empty((SIZE, SIZE, 3)); metal = np.zeros((SIZE, SIZE)); rough = np.full((SIZE, SIZE), 0.8); height = np.zeros((SIZE, SIZE))
    u = (np.arange(SIZE) + 0.5)[None, :] / SIZE; trim = np.array(look['trimColour']); wear = np.array(look['wear'])
    post = np.minimum(u, 1 - u) * MODULE < POST / 2  # half a post at each end of the module
    grain = lambda rows, across, along: _noise(rows, SIZE, rng, across, along)
    strip = None if look['strip'] is None else np.array(look['strip'])

    def band(name):
        top, bottom = BANDS[name]; rows = bottom - top
        return slice(top, bottom), rows, ((np.arange(rows) + 0.5)[:, None] - INSET) / (rows - 2 * INSET)

    # The top.
    rows_at, rows, v = band('top'); base = np.array(look['topColour']); edge = np.minimum(v, 1 - v).clip(0, 1); relief = np.zeros((rows, SIZE))
    if look['top'] == 'steel':  # brushed along the counter, scuffed pale where glasses stand, dull and rust-flecked at its edges
        brushed = 0.035 * grain(rows, 1.0, 140) + 0.04 * grain(rows, 40, 40); scuff = _smooth(0.6, 2.0, grain(rows, 22, 40))
        face = base * (1 + brushed)[..., None] * (1 + 0.18 * scuff)[..., None]
        rusted = _smooth(1.9, 3.0, grain(rows, 9, 14) + 1.5 * (1 - _smooth(0.0, 0.08, edge)))
        face = face * (1 - 0.75 * rusted[..., None]) + wear * 0.75 * rusted[..., None]
        metal[rows_at] = 0.9 * (1 - rusted); rough[rows_at] = (0.38 + 0.2 * scuff + 0.4 * rusted).clip(0, 1); relief = 0.15 * grain(rows, 2, 60)
    elif look['top'] == 'plate':  # tread plate: rows of raised lozenges turned one way and the other, worn bright, grime between them
        cell = MODULE / 32; along, across = u * MODULE / cell * np.ones((rows, 1)), v * 2 * REACH / cell * np.ones((1, SIZE))
        turn = np.where((np.floor(along) + np.floor(across)) % 2 == 0, 1.0, -1.0); a, b = along % 1 - 0.5, across % 1 - 0.5
        lozenge = _smooth(1.0, 0.7, ((a + turn * b) / 0.62) ** 2 + ((a - turn * b) / 0.2) ** 2)
        rusted = _smooth(1.2, 2.4, grain(rows, 14, 22) + 1.2 * (1 - _smooth(0.0, 0.1, edge)))[..., None]
        face = base * (0.72 + 0.6 * lozenge)[..., None] * (1 + 0.07 * grain(rows, 30, 30))[..., None] * _shade(lozenge, 0.5)[..., None]
        face = face * (1 - 0.7 * rusted) + wear * (0.8 + 0.4 * lozenge[..., None]) * 0.7 * rusted
        metal[rows_at] = 0.85 * (1 - rusted[..., 0]); rough[rows_at] = (0.6 - 0.25 * lozenge + 0.3 * rusted[..., 0]).clip(0, 1); relief = lozenge
    elif look['top'] == 'gloss':  # black glass: nothing on it but a faint bloom of the room's light, and the strip's colour along its front edge
        face = base * (1 + 0.5 * _smooth(-0.5, 1.5, grain(rows, 70, 160)))[..., None] * np.ones((rows, SIZE, 1))
        if strip is not None:
            face = face + strip * (0.55 * np.exp(-v / 0.02) + 0.08 * np.exp(-v / 0.12))[..., None]
        rough[rows_at] = 0.06
    else:  # polished stone: near black, veined pale
        vein = np.abs(grain(rows, 60, 90) + 0.4 * grain(rows, 12, 16)); streak = (1 - _smooth(0.0, 0.07, vein)) * _smooth(-0.2, 0.8, grain(rows, 80, 120))
        face = base * (1 + 0.3 * grain(rows, 40, 40))[..., None]; face = face + np.array([0.5, 0.48, 0.44]) * 0.5 * streak[..., None]
        rough[rows_at] = 0.14 + 0.08 * streak
    colour[rows_at] = face * (0.8 + 0.2 * _smooth(0.0, 0.05, edge))[..., None]; height[rows_at] = relief

    # The front: a module's panel between two half posts, dirtier towards the floor where the style is a worn one.
    rows_at, rows, v = band('panel'); base = np.array(look['panelColour']); rise = HEIGHT - TOP - PLINTH
    x = u * MODULE * np.ones((rows, 1)); z = (1 - v) * rise * np.ones((1, SIZE)); bump = np.zeros((rows, SIZE))
    inside = np.minimum(np.minimum(x, MODULE - x) - POST / 2 - 0.07, np.minimum(z - 0.07, rise - STRIP - 0.09 - z))  # into the panel from its border
    glow = np.zeros((rows, SIZE))  # what of the panel is itself a light, 0-1
    if look['panel'] == 'framed':  # a raised frame about a sunk field, its edges rubbed to bare metal
        sunk = _smooth(0.05, 0.062, inside); frame = _smooth(0.0, 0.01, inside) - sunk; bump = frame - 0.5 * sunk
        rubbed = (_smooth(1.0, 2.2, grain(rows, 5, 5)) * frame + 0.4 * _smooth(1.6, 2.8, grain(rows, 14, 20)))[..., None]
        face = base * (1 + 0.07 * grain(rows, 2, 40) + 0.08 * grain(rows, 26, 26))[..., None] * (1 - 0.22 * sunk + 0.35 * frame)[..., None]
        face = face * (1 - 0.55 * rubbed) + wear * 0.55 * rubbed
        metal[rows_at] = 0.35 + 0.3 * rubbed[..., 0]; rough[rows_at] = 0.62; dirt = 0.3
    elif look['panel'] == 'neon':  # black glass with a line of light let into it, and the line's bloom on the glass about it
        glow = np.exp(-((inside - 0.05) / 0.007) ** 2); bloom = 0.4 * np.exp(-np.abs(inside - 0.05) / 0.05) * (inside > -0.03)
        face = base * (1 + 0.4 * _smooth(-0.5, 1.5, grain(rows, 90, 90)))[..., None] + np.array(look['accent']) * (glow + bloom)[..., None]
        rough[rows_at] = 0.08; dirt = 0.0
    elif look['panel'] == 'corrugated':  # corrugated sheet, rust run down it from the top and up it from the floor
        pitch = MODULE / 14; wave = np.sin(2 * np.pi * x / pitch); bump = 0.8 * wave
        run = _smooth(0.5, 2.0, grain(rows, 70, 4) + 0.8 * grain(rows, 12, 12) + 1.5 * _smooth(0.3, 0.0, z) + 0.5 * _smooth(rise - 0.25, rise, z))[..., None]
        face = base * (0.8 + 0.22 * wave)[..., None] * (1 + 0.06 * grain(rows, 30, 30))[..., None]
        face = face * (1 - 0.8 * run) + wear * (0.85 + 0.2 * wave)[..., None] * 0.8 * run
        metal[rows_at] = 0.7 * (1 - run[..., 0]); rough[rows_at] = 0.5 + 0.35 * run[..., 0]; dirt = 0.35
    else:  # veneer: one sheet of dark wood, its figure running along the counter, a brass line let in near its foot
        figure = 0.1 * grain(rows, 2.5, 200) + 0.07 * np.sin(55 * z + 2.5 * grain(rows, 40, 300)) + 0.05 * grain(rows, 50, 50)
        face = base * (1 + figure)[..., None]; inlay = np.abs(z - 0.1) < 0.008
        face = np.where(inlay[..., None], trim * (1 + 0.06 * grain(rows, 1, 60))[..., None], face)
        metal[rows_at] = np.where(inlay, 0.9, 0.0); rough[rows_at] = np.where(inlay, 0.3, 0.3); bump = 0.15 * figure; dirt = 0.05
    grime = 1 - dirt * _smooth(0.35, 0.0, z)[..., None] * (0.6 + 0.4 * _smooth(-1, 1, grain(rows, 30, 30)))[..., None]
    face = face * grime * _shade(bump)[..., None]
    nearness = _smooth(0.0, POST / 2, np.minimum(u, 1 - u) * MODULE) * np.ones((rows, 1))  # 0 at the module's end, the post's middle
    posted = trim * (1 + 0.1 * grain(rows, 40, 3) + 0.06 * grain(rows, 10, 10))[..., None] * (1 - dirt * _smooth(0.3, 0.0, z))[..., None] * (1.1 - 0.3 * nearness)[..., None]
    posts = np.broadcast_to(post, (rows, SIZE)); face = np.where(posts[..., None], posted, face); bump = np.where(posts, 1.6, bump); glow = np.where(posts, 0.0, glow)
    metal[rows_at] = np.where(posts, look['trimMetal'], metal[rows_at]); rough[rows_at] = np.where(posts, 0.35 if look['trimMetal'] > 0.5 else 0.7, rough[rows_at])
    if strip is not None:  # the strip's light on the panel under it, strongest at its top and between the posts
        spill = (np.exp(-((rise - STRIP - z) / 0.16)) * 0.5 * (z < rise - STRIP))[..., None] * np.where(posts, 0.5, 1.0)[..., None]
        face = face * (1 - 0.4 * spill) + strip * spill * 0.7
    colour[rows_at] = face; height[rows_at] = 0.5 * bump

    # The bartender's side: two open shelves in the carcass, dark inside, a rail of trim above and between them.
    rows_at, rows, v = band('back'); x = u * MODULE; z = (1 - v) * rise
    opening = (np.minimum(x, MODULE - x) > POST / 2 + 0.02) & (((z > 0.05) & (z < 0.43)) | ((z > 0.49) & (z < 0.84)))
    side = np.array(look['carcassColour'])
    carcass = side * (1 + 0.08 * grain(rows, 2, 40) + 0.06 * grain(rows, 20, 20))[..., None]
    depth = np.where((z > 0.49), (z - 0.49) / 0.35, (z - 0.05) / 0.38).clip(0, 1)  # darker up under each shelf's lid
    within = side * (0.5 - 0.3 * depth)[..., None] * (1 + 0.1 * grain(rows, 12, 12))[..., None]
    colour[rows_at] = np.where(opening[..., None], within, carcass); height[rows_at] = np.where(opening, -1.0, 0.0); rough[rows_at] = 0.75

    # The plinth, the top's edge, the strip and the plain patch the hidden faces and the cuts are painted from.
    rows_at, rows, v = band('plinth'); scuffed = (dirt / 0.3) * _smooth(1.6, 2.8, grain(rows, 4, 14) + 1.4 * v)[..., None]
    colour[rows_at] = (trim * 0.7 * (1 + 0.08 * grain(rows, 3, 30))[..., None] * (1.15 - 0.4 * v)[..., None]) * (1 - 0.5 * scuffed) + wear * 0.5 * scuffed
    metal[rows_at] = look['trimMetal']; rough[rows_at] = 0.4 if look['trimMetal'] > 0.5 else 0.75
    rows_at, rows, v = band('lip'); shine = (1 - 0.35 * np.abs(v - 0.35) * 2)[..., None]; top_at = BANDS['top'][0] + INSET + 2
    colour[rows_at] = np.array(look['topColour']) * shine * (1 + 0.06 * grain(rows, 1.5, 120))[..., None]
    if look['top'] == 'gloss' and strip is not None:  # the glass's edge carries the light
        colour[rows_at] = colour[rows_at] + strip * (0.5 * np.exp(-((v - 0.5) / 0.12) ** 2))[..., None]
    metal[rows_at] = float(metal[top_at:top_at + 1].mean()); rough[rows_at] = float(rough[top_at:top_at + 1].mean())
    rows_at, rows, v = band('strip')
    if strip is not None:  # a tube of light between the posts, in a dark channel
        tube = (~np.broadcast_to(post, (rows, SIZE)) & (np.abs(v - 0.5) < 0.3))[..., None]
        colour[rows_at] = np.where(tube, strip, strip * 0.25 * np.ones((rows, SIZE, 1))); rough[rows_at] = 0.4
    else:
        colour[rows_at] = trim * 0.7 * (1 + 0.1 * grain(rows, 2, 30))[..., None]
    rows_at, rows, v = band('plain')
    colour[rows_at] = side * 0.6 * (1 + 0.08 * grain(rows, 6, 6))[..., None]; rough[rows_at] = 0.85
    return {'base_color': colour.clip(0, 1), 'metallic': metal.clip(0, 1), 'roughness': rough.clip(0, 1), 'normal': _relief(height) * 0.5 + 0.5}


def lit(piece, style):
    """The game set's `lit` boxes of a piece (`convert.load_models`): its strip of light and, where the style's panels
    carry a line of light, the panels, each by the colour its light is painted in so that nothing beside it glows;
    none for a style with no light. The piece is taken as `build` writes it."""
    look = STYLES[style]
    if not look['strip']:
        return []
    vertices = mesh(piece)[0]; low, high = vertices.min(0), vertices.max(0); test = look['glow']
    span = lambda z0, z1: [[round(float(low[0]) - 0.01, 3), round(float(low[1]) - 0.01, 3), round(z0, 3)], [round(float(high[0]) + 0.01, 3), round(float(high[1]) + 0.01, 3), round(z1, 3)]]
    boxes = [{'part': 'light strip under the top', 'box': span(HEIGHT - TOP - STRIP - 0.005, HEIGHT - TOP + 0.005), **test}]
    if look['panel'] == 'neon':
        boxes.append({'part': 'lines of light in the panels', 'box': span(PLINTH + 0.02, HEIGHT - TOP - STRIP - 0.01), 'saturation': 0.5, 'value': 0.55})
    if look['top'] == 'gloss':
        boxes.append({'part': "light in the top's edge", 'box': span(HEIGHT - TOP + 0.005, HEIGHT + 0.005), 'saturation': 0.5, 'value': 0.55})
    return boxes


# The back bar: a shelf unit of bottles that stands behind the counter, a module or two wide, in the counter's styles.
SHELF_HEIGHT, SHELF_DEPTH = 2.0, 0.36  # the unit's height, and its depth from its back to the front of its sides
SHELF_BOARD, SHELF_SIDE = 0.04, 0.045  # a shelf's thickness and a side's
SHELVES = (PLINTH, 0.73, 1.34)  # the height each shelf's bottles stand at; the first is the top of the plinth
SHELF_BANDS = {'wood': (0, 224), 'back': (224, 640), 'bottles': (640, 1024)}
SKINS = 8  # bottles' paintings, side by side in their band
SHELF_PIECES = ('backbar1', 'backbar2')


def _box(made, low, high, band, *, skip=(), bands=SHELF_BANDS):
    """A box between two corners, each face painted from `band` with its longer side along the maps, but for the
    faces named in `skip` ('-x', '+x', '-y', '+y', '-z', '+z'): what stands against something, and floors."""
    (x0, y0, z0), (x1, y1, z1) = low, high; top, bottom = bands[band]
    v = lambda across: (top + INSET + min(max(across, 0.0), 1.0) * (bottom - top - 2 * INSET)) / SIZE
    faces = {'-x': ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0)), '+x': ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)),
             '-y': ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)), '+y': ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0)),
             '-z': ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1)), '+z': ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1))}
    for name, (corners, facing) in faces.items():
        if name in skip:
            continue
        a, b = np.linalg.norm(np.subtract(corners[1], corners[0])), np.linalg.norm(np.subtract(corners[3], corners[0]))
        along, across = (min(a / MODULE, 1.0), min(b / 0.45, 1.0)) if a >= b else (min(b / MODULE, 1.0), min(a / 0.45, 1.0))
        uvs = [(0, v(0)), (along, v(0)), (along, v(across)), (0, v(across))] if a >= b else [(0, v(0)), (0, v(across)), (along, v(across)), (along, v(0))]
        made.quad(corners, uvs, [facing] * 4)


def _bottle(made, x, y, z, tall, wide, skin, sides=8):
    """A bottle stood at (x, y, z): a body, a shoulder and a neck turned about its middle, painted from its skin."""
    top, bottom = SHELF_BANDS['bottles']; v = lambda up: (bottom - INSET - up * (bottom - top - 2 * INSET)) / SIZE
    rings = [(0.0, wide), (0.58, wide), (0.72, 0.3 * wide), (0.97, 0.3 * wide), (1.0, 0.36 * wide)]
    slope = [(wide, 0.0), (wide, 0.0), (0.6, 0.8), (wide, 0.0), (wide, 0.0)]  # the way each ring faces: out, and up at the shoulder
    for index in range(sides):
        a0, a1 = 2 * np.pi * index / sides, 2 * np.pi * (index + 1) / sides
        # The half of a skin that holds the label faces the room; the bottle's back takes the plain glass at the skin's edge.
        u = lambda angle: (skin + 0.5 + 0.42 * np.sin(angle - np.pi / 2) * (1 if np.cos(angle - np.pi / 2) >= -1e-9 else 0.2)) / SKINS
        for (up0, r0), (up1, r1), (n0, _), (n1, rise) in zip(rings, rings[1:], slope, slope[1:]):
            at = lambda angle, r, up: (x + r * np.cos(angle), y + r * np.sin(angle), z + up * tall)
            out = lambda angle, lift: (np.cos(angle), np.sin(angle), lift)
            lift = 0.8 if (r0 != r1 and up1 < 0.9) else 0.0
            made.quad([at(a0, r0, up0), at(a1, r0, up0), at(a1, r1, up1), at(a0, r1, up1)], [(u(a0), v(up0)), (u(a1), v(up0)), (u(a1), v(up1)), (u(a0), v(up1))],
                      [out(a0, lift), out(a1, lift), out(a1, lift), out(a0, lift)])
        made.quad([(x, y, z + tall), (x + rings[-1][1] * np.cos(a0), y + rings[-1][1] * np.sin(a0), z + tall), (x + rings[-1][1] * np.cos(a1), y + rings[-1][1] * np.sin(a1), z + tall), (x, y, z + tall)],
                  [((skin + 0.5) / SKINS, v(0.99))] * 4, [(0, 0, 1)] * 4)


def shelf_mesh(piece, seed=0):
    """(vertices, normals, uvs, faces) of a back bar `backbar<modules>` wide, standing on z = 0 over the middle of its
    footprint, its open front to +y: a plinth, two sides, a top, a back and two shelves over the plinth's, with a row
    of bottles on each, set out from `seed`."""
    require(piece in SHELF_PIECES, 'A back bar is one of ' + ', '.join(SHELF_PIECES) + ': ' + str(piece))
    modules = int(piece[len('backbar'):]); half = modules * MODULE / 2; front, back = SHELF_DEPTH / 2, -SHELF_DEPTH / 2
    made = _Mesh(); rng = np.random.default_rng([seed, modules])
    _box(made, (-half, back, 0.0), (-half + SHELF_SIDE, front, SHELF_HEIGHT), 'wood', skip=('-z',))
    _box(made, (half - SHELF_SIDE, back, 0.0), (half, front, SHELF_HEIGHT), 'wood', skip=('-z',))
    for module in range(modules):  # each module's boards have the whole of the maps' width
        x0, x1 = max(-half + module * MODULE, -half + SHELF_SIDE), min(-half + (module + 1) * MODULE, half - SHELF_SIDE)
        _box(made, (x0, back, 0.0), (x1, front - 0.02, PLINTH), 'wood', skip=('-z', '-x', '+x'))
        _box(made, (x0, back, SHELF_HEIGHT - 0.06), (x1, front, SHELF_HEIGHT), 'wood', skip=('-x', '+x'))
        for at in SHELVES[1:]:
            _box(made, (x0, back, at - SHELF_BOARD), (x1, front - 0.02, at), 'wood', skip=('-x', '+x', '-y'))
        top, bottom = SHELF_BANDS['back']; v = lambda z: (bottom - INSET - z / SHELF_HEIGHT * (bottom - top - 2 * INSET)) / SIZE
        u0, u1 = (x0 - (-half + module * MODULE)) / MODULE, (x1 - (-half + module * MODULE)) / MODULE
        made.quad([(x0, back + 0.02, PLINTH), (x1, back + 0.02, PLINTH), (x1, back + 0.02, SHELF_HEIGHT - 0.06), (x0, back + 0.02, SHELF_HEIGHT - 0.06)],
                  [(u0, v(PLINTH)), (u1, v(PLINTH)), (u1, v(SHELF_HEIGHT - 0.06)), (u0, v(SHELF_HEIGHT - 0.06))], [(0, 1, 0)] * 4)
        made.quad([(x0, back, 0.0), (x1, back, 0.0), (x1, back, SHELF_HEIGHT), (x0, back, SHELF_HEIGHT)],
                  [(u0, _box_v('wood', 0.0)), (u1, _box_v('wood', 0.0)), (u1, _box_v('wood', 1.0)), (u0, _box_v('wood', 1.0))], [(0, -1, 0)] * 4)
    count = 7 * modules
    for at in SHELVES:
        for index in range(count):
            x = -half + SHELF_SIDE + 0.05 + (index + 0.5 + rng.uniform(-0.18, 0.18)) * (2 * half - 2 * SHELF_SIDE - 0.1) / count
            _bottle(made, x, rng.uniform(-0.02, 0.05), at, rng.uniform(0.25, 0.34), rng.uniform(0.034, 0.044), int(rng.integers(SKINS)))
    vertices, normals, uvs, faces = made.arrays()
    return vertices - _middle(vertices), normals, uvs, faces


def _box_v(band, across):
    top, bottom = SHELF_BANDS[band]
    return (top + INSET + across * (bottom - top - 2 * INSET)) / SIZE


def shelf_maps(style='club', seed=0):
    """{base_color, metallic, roughness, normal} of a style's back bar: its carcass in the counter's own material, a
    back lit from behind in the style's light where it has one, and SKINS bottles' glass and labels."""
    require(style in STYLES, 'A style of bar is one of ' + ', '.join(STYLES) + ': ' + str(style))
    look = STYLES[style]; rng = np.random.default_rng([seed, 7])
    colour = np.empty((SIZE, SIZE, 3)); metal = np.zeros((SIZE, SIZE)); rough = np.full((SIZE, SIZE), 0.7); height = np.zeros((SIZE, SIZE))
    grain = lambda rows, across, along: _noise(rows, SIZE, rng, across, along)
    light = None if look['strip'] is None else np.array(look.get('accent', look['strip'])); side = np.array(look['carcassColour']); wear = np.array(look['wear'])
    top, bottom = SHELF_BANDS['wood']; rows = bottom - top
    figure = 0.1 * grain(rows, 2.5, 160) + 0.06 * grain(rows, 30, 30); worn = (0.0 if style in ('neon', 'lounge') else 0.5) * _smooth(1.2, 2.6, grain(rows, 8, 14))[..., None]
    board = side * 1.35 * (1 + figure)[..., None]; colour[top:bottom] = board * (1 - worn) + wear * worn
    metal[top:bottom] = 0.6 if style in ('scrap', 'neon') else 0.0; rough[top:bottom] = 0.2 if style == 'neon' else 0.35 if style == 'lounge' else 0.7; height[top:bottom] = 0.3 * figure
    top, bottom = SHELF_BANDS['back']; rows = bottom - top; z = (1 - (np.arange(rows) + 0.5)[:, None] / rows) * SHELF_HEIGHT
    if light is None:  # no light: the sheet the counter is fronted with, in the unit's shadow
        wave = np.sin(2 * np.pi * (np.arange(SIZE)[None, :] + 0.5) / SIZE * 14)
        colour[top:bottom] = np.array(look['panelColour']) * 0.45 * (0.8 + 0.22 * wave)[..., None] * (1 + 0.1 * grain(rows, 40, 6))[..., None]; height[top:bottom] = 0.8 * wave
    else:  # lit from behind each shelf: brightest low in a compartment, where the tube lies, fading up it
        over = z[:, 0][:, None] - np.array(SHELVES)[None, :]; above = np.where(over >= 0, over, 9.0).min(1)[:, None]  # how far over the shelf it stands on
        glow = (0.25 + 0.75 * np.exp(-above / 0.22)) * (1 + 0.05 * grain(rows, 30, 60))
        colour[top:bottom] = light * glow[..., None] * 0.95; rough[top:bottom] = 0.5
    top, bottom = SHELF_BANDS['bottles']; rows = bottom - top; wide = SIZE // SKINS
    glasses = [(0.45, 0.24, 0.06), (0.1, 0.26, 0.12), (0.62, 0.66, 0.68), (0.5, 0.1, 0.08), (0.12, 0.2, 0.42), (0.56, 0.4, 0.1), (0.08, 0.08, 0.09), (0.6, 0.56, 0.44)]
    papers = [(0.86, 0.8, 0.62), (0.9, 0.9, 0.86), (0.12, 0.1, 0.1), (0.82, 0.68, 0.3), (0.86, 0.84, 0.8), (0.14, 0.14, 0.2), (0.78, 0.2, 0.16), (0.9, 0.86, 0.7)]
    up = 1 - (np.arange(rows) + 0.5)[:, None] / rows; across = ((np.arange(wide) + 0.5)[None, :] / wide - 0.5) * 2
    for skin in range(SKINS):
        glass = np.array(glasses[skin]); paper = np.array(papers[skin]); columns = slice(skin * wide, (skin + 1) * wide)
        round_ = 0.55 + 0.45 * np.sqrt(np.clip(1 - (across * 0.95) ** 2, 0, 1)) + 0.5 * np.exp(-((across + 0.45) / 0.07) ** 2)  # round to the eye, a highlight down one side
        full = _smooth(0.52 + 0.1 * rng.random(), 0.46, up)  # the drink's level: thinner colour above it
        face = glass * (0.5 + 0.5 * full)[..., None] * round_[..., None] * np.ones((rows, wide, 1))
        label = (np.abs(across) < 0.6) & (up > 0.14 + 0.06 * rng.random()) & (up < 0.42 + 0.08 * rng.random())
        ink = _smooth(0.4, 1.2, _noise(rows, wide, rng, 3, 9)) * (np.abs(across) < 0.5)
        face = np.where(label[..., None], paper * (1 - 0.7 * ink)[..., None] * (0.75 + 0.25 * round_)[..., None], face)
        cap = up > 0.955; face = np.where(cap[..., None] * np.ones((1, wide, 1), bool), np.array([0.5, 0.42, 0.2]) if skin % 2 else np.array([0.1, 0.1, 0.1]), face)
        colour[top:bottom, columns] = face; rough[top:bottom, columns] = np.where(label, 0.8, 0.12); metal[top:bottom, columns] = np.where(cap, 0.8, 0.0)
    return {'base_color': colour.clip(0, 1), 'metallic': metal.clip(0, 1), 'roughness': rough.clip(0, 1), 'normal': _relief(height) * 0.5 + 0.5}


def shelf_lit(piece, style):
    """The game set's `lit` box of a back bar: its lit back and nothing before it, so no bottle glows; none for a
    style with no light."""
    if not STYLES[style]['strip']:
        return []
    half = int(piece[len('backbar'):]) * MODULE / 2
    return [{'part': 'the lit back behind the bottles', 'box': [[round(-half - 0.01, 3), round(-SHELF_DEPTH / 2 + 0.01, 3), round(PLINTH - 0.01, 3)], [round(half + 0.01, 3), round(-SHELF_DEPTH / 2 + 0.03, 3), round(SHELF_HEIGHT, 3)]]}]


def build(output, piece='straight2', style='club', seed=0):
    """Write a piece in a style into the fresh folder `output`: model.glb, its maps as `texture_0_<map>.png`
    (`local.MAPS`) and bar.json, which records its measures, where it joins the next piece, its seed and each file's
    hash. Returns that record."""
    from PIL import Image
    require(isinstance(seed, int) and seed >= 0, 'A seed is a whole number from 0')
    shelf = piece in SHELF_PIECES
    vertices, normals, uvs, faces = shelf_mesh(piece, seed) if shelf else mesh(piece); pictures = shelf_maps(style, seed) if shelf else maps(style, seed)
    with fresh(output) as folder:
        write_glb(folder / 'model.glb', vertices, normals, uvs, faces)
        for name, picture in pictures.items():
            require(name in local.MAPS, 'An unknown map: ' + name)
            Image.fromarray((picture * 255).round().astype(np.uint8)).save(folder / f'texture_0_{name}.png')
        low, high = vertices.min(0), vertices.max(0)
        record = {'schemaVersion': 1, 'kind': 'envkit-bar', 'piece': piece, 'style': style, 'seed': seed, 'height': SHELF_HEIGHT if shelf else HEIGHT, 'module': MODULE,
                  'radius': RADIUS, 'depth': SHELF_DEPTH if shelf else 2 * REACH, 'box': [[round(float(v), 4) for v in low], [round(float(v), 4) for v in high]],
                  'joints': [] if shelf else [list(joint) for joint in joints(piece)], 'triangles': int(len(faces)), 'lit': shelf_lit(piece, style) if shelf else lit(piece, style),
                  'files': {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(folder.iterdir())}}
        (folder / 'bar.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8')
    return record
