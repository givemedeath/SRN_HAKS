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
END_RING = 0.8  # an end's top is laid flat out to this part of its reach and follows the rim beyond: wider than any style's edge paint
SIZE = 1024
INSET = 2  # pixels kept off a band's edge, so that a filtered sample stays inside it
# Rows of the maps, top to bottom: each band is a strip of the counter's surface, run along it.
BANDS = {'top': (0, 320), 'panel': (320, 704), 'back': (704, 880), 'plinth': (880, 936), 'lip': (936, 964), 'strip': (964, 984), 'plain': (984, 1024)}
PIECES = ('straight1', 'straight2', 'straight3', 'cornerOut', 'cornerIn', 'end', 'flap')
FLAP_BACK = 0.01  # a raised flap stands this far back from its stub's face to the way through: in one plane with it, a conversion mended that face with the flap's picture (`convert.relaid`)
STUB = 0.08  # the length of counter left standing either side of a flap's way through: a post's width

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
                # Either face's band is painted `rise` high, its top STRIP behind the strip: the face under the strip stops short of it
                # (the front's ran to the band's top, its panels squeezed and an unlit band of them under the strip; review, 2026-12-08).
                (BODY, PLINTH, BODY, HEIGHT - TOP - STRIP, face, 1.0, STRIP / rise, (sign, 0)),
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
    if piece.startswith('straight') or piece == 'flap':  # a flap is a module long, as a 1 m straight is
        return [[(float(module), 0.0, 0.0), (float(module + 1), 0.0, 0.0)] for module in range(1 if piece == 'flap' else int(piece[len('straight'):]))]
    turn = {'cornerOut': -1, 'cornerIn': 1}[piece]; modules = max(1, round(np.pi / 2 * (RADIUS - turn * BODY) / MODULE))
    steps = int(np.ceil((np.pi / 2) / STEP / modules)); at = lambda angle: (RADIUS * float(np.sin(angle)), turn * RADIUS * float(1 - np.cos(angle)), turn * float(angle))
    return [[at((module + index / steps) * (np.pi / 2) / modules) for index in range(steps + 1)] for module in range(modules)]


def _across(sample, y, z):
    x, across, heading = sample
    return (x - np.sin(heading) * y, across + np.cos(heading) * y, z)


def _facing(sample, facing):
    return (-np.sin(sample[2]) * facing[0], np.cos(sample[2]) * facing[0], facing[1])


def _cut(made, sample, outward, shown=False):
    """The flat face where a piece is cut off, across the counter at `sample` and facing `outward` (1 on along the
    line, -1 back along it): seen only where a run stops with no end piece. `shown` is one that is always seen, a side
    of a flap's way through: it is painted as the bartender's side is, across the whole of that band. A sliver of the
    plain band drawn out over it, a conversion mended with the raised flap's own picture, which stands within reach
    of its plane (`convert.relaid`; the scrap flap's first build, 2026-12-08)."""
    heading = sample[2]; normal = (outward * np.cos(heading), outward * np.sin(heading), 0.0)
    paint = (lambda y, z: (0.12 + 0.76 * (y + REACH) / (2 * REACH), _v('back', 1 - z / HEIGHT))) if shown else (lambda y, z: (0.05 + 0.1 * (y + REACH), _v('plain', 0.7 + 0.25 * z / HEIGHT)))
    for y0, y1, z0, z1 in ((-FOOT, FOOT, 0.0, PLINTH), (-BODY, BODY, PLINTH, HEIGHT - TOP), (-REACH, REACH, HEIGHT - TOP, HEIGHT)):
        corners = [_across(sample, y0, z0), _across(sample, y1, z0), _across(sample, y1, z1), _across(sample, y0, z1)]
        made.quad(corners, [paint(y, z) for y, z in ((y0, z0), (y1, z0), (y1, z1), (y0, z1))], [normal] * 4)


def _post(made, place, facing, side, v=None, closed=False):
    """Half a post at a module's end, standing PROUD of the panels from the plinth to the top: `place(along, out, z)`
    gives a point `along` metres into the module from its end and `out` metres from the counter's middle, `facing(x)`
    the way a face looks that looks `x` along the module (0 straight out, 1 on into it, -1 back out of it). `side` is 0
    at a module's start, 1 at its end. `closed` gives it its end face, where the piece is cut off there: a cut
    closes the counter's section and the post stands proud of that (a slot the game drew nothing in; review, 2026-12-08)."""
    half = POST / 2; u = lambda along: along / MODULE if side == 0 else 1 - along / MODULE; v = v or _v
    low, high = PLINTH, HEIGHT - TOP
    made.quad([place(0.0, BODY + PROUD, low), place(half, BODY + PROUD, low), place(half, BODY + PROUD, high), place(0.0, BODY + PROUD, high)],
              [(u(0.0), v('panel', 1.0)), (u(half), v('panel', 1.0)), (u(half), v('panel', 0.0)), (u(0.0), v('panel', 0.0))], [facing(0)] * 4)
    made.quad([place(half, BODY, low), place(half, BODY + PROUD, low), place(half, BODY + PROUD, high), place(half, BODY, high)],
              [(u(half * 0.5), v('panel', 1.0)), (u(half * 0.8), v('panel', 1.0)), (u(half * 0.8), v('panel', 0.0)), (u(half * 0.5), v('panel', 0.0))], [facing(1)] * 4)
    if closed:  # where the piece stops: the post's own end, which no next piece's post stands against
        made.quad([place(0.0, BODY, low), place(0.0, BODY + PROUD, low), place(0.0, BODY + PROUD, high), place(0.0, BODY, high)],
                  [(u(half * 0.2), v('panel', 1.0)), (u(half * 0.5), v('panel', 1.0)), (u(half * 0.5), v('panel', 0.0)), (u(half * 0.2), v('panel', 0.0))], [facing(-1)] * 4)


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
            # The top's edge follows the rim: a ring of the paint's front edge, turned with the end as the lip under it is, round a
            # middle laid flat. Laid flat to the rim, the edge's paint (a line of light, a worn rim) ran straight on and stopped
            # where the curve began (review, 2026-12-08; user: "Yes, paint it").
            inner = [turned(a0, END_RING * REACH, HEIGHT), turned(a1, END_RING * REACH, HEIGHT)]; ring = _v('top', (1 - END_RING) / 2)
            made.quad([inner[0], rim[0], rim[1], inner[1]], [(u0, ring), (u0, _v('top', 0.0)), (u1, _v('top', 0.0)), (u1, ring)], [(0, 0, 1)] * 4)
            flat = lambda point: (point[0] / MODULE, _v('top', (REACH - point[1]) / (2 * REACH)))
            made.quad([(0.0, 0.0, HEIGHT), inner[0], inner[1], (0.0, 0.0, HEIGHT)], [flat((0.0, 0.0)), flat(inner[0]), flat(inner[1]), flat((0.0, 0.0))], [(0, 0, 1)] * 4)
        _cut(made, (0.0, 0.0, 0.0), -1)  # closed where it meets the run, as a run is: it stood open, a shell wherever no counter met it (review, 2026-12-08)
        return made
    if piece == 'flap':
        # The way behind the bar (user, 2026-12-08: "yes, build the flap section"): a module of counter with its middle
        # taken out. A stub of the counter stands at either end, a post's width of it, cut flat toward the way through,
        # and the top that covered the way stands raised on the first stub, hinged there: drawn shut, whoever walked
        # through would pass through the top at the chest. The flap is drawn first and the stubs last: a texel glows by
        # the one place it is read at, the last face's (`glow.position_map`), and the flap's are the top's and its edge's
        # own, read high over the boxes that light them.
        rise = MODULE - 2 * STUB; x0, x1 = STUB - TOP - FLAP_BACK, STUB - FLAP_BACK; across = lambda y: _v('top', (REACH - y) / (2 * REACH))
        for x, facing in ((x1, 1), (x0, -1)):  # its upper face to the way through, its underside to the run it stands by
            made.quad([(x, REACH, HEIGHT), (x, -REACH, HEIGHT), (x, -REACH, HEIGHT + rise), (x, REACH, HEIGHT + rise)],
                      [(STUB / MODULE, across(REACH)), (STUB / MODULE, across(-REACH)), ((STUB + rise) / MODULE, across(-REACH)), ((STUB + rise) / MODULE, across(REACH))], [(facing, 0, 0)] * 4)
        for y, facing in ((REACH, 1), (-REACH, -1)):  # its two long edges, the top's edge stood on end
            made.quad([(x0, y, HEIGHT), (x1, y, HEIGHT), (x1, y, HEIGHT + rise), (x0, y, HEIGHT + rise)],
                      [(STUB / MODULE, _v('lip', 1.0)), (STUB / MODULE, _v('lip', 0.0)), ((STUB + rise) / MODULE, _v('lip', 0.0)), ((STUB + rise) / MODULE, _v('lip', 1.0))], [(0, facing, 0)] * 4)
        made.quad([(x0, REACH, HEIGHT + rise), (x1, REACH, HEIGHT + rise), (x1, -REACH, HEIGHT + rise), (x0, -REACH, HEIGHT + rise)],  # the edge that met the far stub
                  [(0.3, _v('lip', 1.0)), (0.3, _v('lip', 0.0)), (0.7, _v('lip', 0.0)), (0.7, _v('lip', 1.0))], [(0, 0, 1)] * 4)
        for side, (start, stop) in enumerate(((0.0, STUB), (MODULE - STUB, MODULE))):
            first, second = (start, 0.0, 0.0), (stop, 0.0, 0.0)
            for y0, z0, y1, z1, band, across0, across1, facing in profile():
                made.quad([_across(first, y0, z0), _across(second, y0, z0), _across(second, y1, z1), _across(first, y1, z1)],
                          [(start / MODULE, _v(band, across0)), (stop / MODULE, _v(band, across0)), (stop / MODULE, _v(band, across1)), (start / MODULE, _v(band, across1))],
                          [_facing(first, facing), _facing(second, facing), _facing(second, facing), _facing(first, facing)])
            sample = (0.0, 0.0, 0.0) if side == 0 else (MODULE, 0.0, 0.0); sense = 1 if side == 0 else -1
            step = lambda along, out, z, sample=sample, sense=sense: (sample[0] + sense * along, out, z)
            look = lambda x, sense=sense: (0.0, 1.0, 0.0) if x == 0 else (x * sense, 0.0, 0.0)
            _post(made, step, look, side, closed=True)
            _cut(made, first, -1, shown=True); _cut(made, second, 1, shown=True)  # to the next piece and to the way through
        return made
    modules = line(piece)
    for number, samples in enumerate(modules):  # each module's faces have the whole of the maps' width, so the maps start again at every panel
        for index, (first, second) in enumerate(zip(samples, samples[1:])):
            u0, u1 = index / (len(samples) - 1), (index + 1) / (len(samples) - 1)
            for y0, z0, y1, z1, band, across0, across1, facing in profile():
                made.quad([_across(first, y0, z0), _across(second, y0, z0), _across(second, y1, z1), _across(first, y1, z1)],
                          [(u0, _v(band, across0)), (u1, _v(band, across0)), (u1, _v(band, across1)), (u0, _v(band, across1))],
                          [_facing(first, facing), _facing(second, facing), _facing(second, facing), _facing(first, facing)])
        for side, sample in ((0, samples[0]), (1, samples[-1])):
            heading = sample[2]; sense = 1 if side == 0 else -1  # into the module from its end
            step = lambda along, out, z, sample=sample, sense=sense: tuple(np.array(_across(sample, out, z)) + sense * along * np.array([np.cos(sample[2]), np.sin(sample[2]), 0.0]))
            look = lambda x, heading=heading, sense=sense: ((-np.sin(heading), np.cos(heading), 0.0) if x == 0 else (x * sense * np.cos(heading), x * sense * np.sin(heading), 0.0))
            _post(made, step, look, side, closed=(number, side) in ((0, 0), (len(modules) - 1, 1)))
    _cut(made, modules[0][0], -1); _cut(made, modules[-1][-1], 1)
    return made


BLOCK_STEPS = 2  # a curve's faces to each of a corner's collision blocks: 15 degrees, its chord 12 mm inside the top's rim at most


def blocks(piece):
    """The game set's `blocks` of a piece (`convert.load_models`): where it blocks the ground, as convex polygons on the
    piece as `mesh` gives it. None for a piece that is convex from above, which its footprint blocks; a corner's are a
    run of them along its curve, each as wide as its top, so the floor inside the curve is walked on: one block on a
    corner's footprint shut the bartender out of the crook of the bar (review, 2026-12-08; user: "fix this too")."""
    if piece == 'flap':  # its two stubs: the way through between them is walked
        middle = _middle(_made(piece).arrays()[0])[:2]
        return [[[round(float(x - middle[0]), 4), round(float(y - middle[1]), 4)] for x, y in ((start, -REACH), (stop, -REACH), (stop, REACH), (start, REACH))]
                for start, stop in ((0.0, STUB), (MODULE - STUB, MODULE))]
    if piece not in ('cornerOut', 'cornerIn'):
        return None
    middle = _middle(_made(piece).arrays()[0]); samples = [sample for module in line(piece) for sample in module]
    samples = [sample for index, sample in enumerate(samples) if index == 0 or sample != samples[index - 1]]  # a module starts where the last ended
    samples = samples[:-1:BLOCK_STEPS] + samples[-1:]  # to the curve's end, whatever its faces number
    corner = lambda sample, y: [round(float(value), 4) for value in (np.array(_across(sample, y, 0.0)) - middle)[:2]]
    return [[corner(first, REACH), corner(second, REACH), corner(second, -REACH), corner(first, -REACH)] for first, second in zip(samples, samples[1:])]


def height(piece):
    """How high a piece stands, which a game set states as its `height`: the counter's, a back bar's, or a flap's raised."""
    return SHELF_HEIGHT if piece in SHELF_PIECES else HEIGHT + MODULE - 2 * STUB if piece == 'flap' else HEIGHT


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
        metal[rows_at] = np.where(inlay, 0.9, 0.0); rough[rows_at] = 0.3; bump = 0.15 * figure; dirt = 0.05  # polished wood and polished brass alike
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
        colour[rows_at] = colour[rows_at] + strip * (0.95 * np.exp(-((v - 0.5) / 0.16) ** 2))[..., None]  # bright enough for its lit box to tell (`lit`): at half this the back bar's lit nothing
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
    if look['panel'] == 'neon' and piece != 'flap':  # a flap's stubs are its posts, with no panel between them
        boxes.append({'part': 'lines of light in the panels', 'box': span(PLINTH + 0.02, HEIGHT - TOP - STRIP - 0.01), 'saturation': 0.5, 'value': 0.55})
    if look['top'] == 'gloss':
        boxes.append({'part': "light in the top's edge", 'box': span(HEIGHT - TOP - 0.002, float(high[2]) + 0.005), 'saturation': 0.5, 'value': 0.55})  # to the piece's top, a raised flap's edges with it; the whole of the edge's face: a box that cut it lit nothing on the back bar
    return boxes


# The back bar: what stands behind the counter, a module or two wide, in the counter's styles. Its lower half is the counter
# itself against the wall, and over it two shelves of bottles before a lit back, between the counter's posts, under a cornice of
# its top (user, 2026-12-07: "Lower, counter-backed", "Better bottles", "More carcass detail"; "they need to match the bar
# pieces more closely", of a cupboard with doors of its own).
SHELF_HEIGHT, SHELF_DEPTH, SHELF_UPPER = 2.16, 0.5, 0.3  # the unit's height, the cupboard's depth and the shelves' over it
SHELF_BOARD, SHELF_SIDE, CORNICE = 0.04, 0.045, 0.08  # a shelf's thickness, a side's, and the cornice's height
SHELVES = (HEIGHT, 1.44, 1.76)  # the heights bottles stand at: the worktop's back and the two shelves
# Rows of its maps: the counter's own bands (the top's in fewer rows), then what is the back bar's alone.
SHELF_BANDS = {'panel': (0, 384), 'plinth': (384, 440), 'lip': (440, 468), 'strip': (468, 488), 'top': (488, 584), 'wood': (584, 648), 'back': (648, 768), 'bottles': (768, 1024)}
SKINS = 8  # bottles' paintings, side by side in their band
UPRIGHT_PROUD = 0.005  # an upright stands this far before the shelves' edges: in one plane with them, the game drew now one, now the other (review, 2026-12-08)
BOTTLE_CLEAR = 0.015  # the least room between a bottle's top and what is over its shelf
SHELF_PIECES = ('backbar1', 'backbar2')
# A bottle's shape: the sides it is turned in, how tall and wide it is (metres, from-to), and its rings (how far up it, its width there).
BOTTLES = {'tall': (10, (0.29, 0.34), (0.036, 0.041), [(0.0, 1.0), (0.55, 1.0), (0.64, 0.82), (0.72, 0.36), (0.96, 0.33), (1.0, 0.4)]),
           'squat': (10, (0.19, 0.23), (0.05, 0.058), [(0.0, 0.9), (0.08, 1.0), (0.42, 1.0), (0.55, 0.7), (0.64, 0.3), (0.95, 0.28), (1.0, 0.36)]),
           'square': (4, (0.24, 0.28), (0.05, 0.056), [(0.0, 1.0), (0.64, 1.0), (0.72, 0.4), (0.76, 0.3), (0.96, 0.3), (1.0, 0.38)]),
           'decanter': (10, (0.24, 0.28), (0.052, 0.06), [(0.0, 0.7), (0.12, 1.0), (0.34, 1.0), (0.52, 0.5), (0.62, 0.26), (0.9, 0.24), (0.93, 0.42), (1.0, 0.42)])}


def _bottle(made, x, y, z, kind, tall, wide, skin):
    """A bottle of a kind (`BOTTLES`) stood at (x, y, z), turned about its middle and painted from its skin: its label
    faces the room (+y), and a square one stands with a flat side to it."""
    sides, _, _, rings = BOTTLES[kind]; top, bottom = SHELF_BANDS['bottles']; turn = np.pi / 4 if sides == 4 else np.pi / 2 - np.pi / sides
    v = lambda up: (bottom - INSET - up * (bottom - top - 2 * INSET)) / SIZE
    # Round the facets that face the room the skin runs from edge to edge, its label in the middle. Every other facet is
    # its edge's glass, a sliver of the skin at the edge nearer it: read by each corner's own angle, a side or a back
    # facet ran from the skin's edge to its middle and showed half the label, mirrored (review, 2026-12-08).
    def u(angle, facet, far):
        if np.sin(facet) > 1e-9:
            return (skin + 0.5 + 0.46 * float(np.clip(-np.cos(angle), -1, 1))) / SKINS
        side = 1.0 if -np.cos(facet) >= 0 else -1.0
        return (skin + 0.5 + side * (0.46 - 0.03 * far)) / SKINS
    at = lambda angle, width, up: (x + wide * width * np.cos(angle), y + wide * width * np.sin(angle), z + up * tall)
    for index in range(sides):
        a0, a1 = turn + 2 * np.pi * index / sides, turn + 2 * np.pi * (index + 1) / sides
        for (up0, w0), (up1, w1) in zip(rings, rings[1:]):
            lift = wide * (w0 - w1) / max(tall * (up1 - up0), 1e-9)  # a shoulder faces up as it slopes in
            flat = (np.cos((a0 + a1) / 2), np.sin((a0 + a1) / 2)); facing = (lambda angle: flat) if sides == 4 else (lambda angle: (np.cos(angle), np.sin(angle)))
            middle = (a0 + a1) / 2; near, far = (0, 1) if -np.cos(middle) >= 0 else (1, 0)  # the skin's edge at the facet's corner nearer the front
            made.quad([at(a0, w0, up0), at(a1, w0, up0), at(a1, w1, up1), at(a0, w1, up1)], [(u(a0, middle, near), v(up0)), (u(a1, middle, far), v(up0)), (u(a1, middle, far), v(up1)), (u(a0, middle, near), v(up1))],
                      [(*facing(a0), lift), (*facing(a1), lift), (*facing(a1), lift), (*facing(a0), lift)])
        made.quad([(x, y, z + tall), at(a0, rings[-1][1], 1.0), at(a1, rings[-1][1], 1.0), (x, y, z + tall)], [((skin + 0.5) / SKINS, v(0.995))] * 4, [(0, 0, 1)] * 4)


def _box_v(band, across):
    top, bottom = SHELF_BANDS[band]
    return (top + INSET + min(max(across, 0.0), 1.0) * (bottom - top - 2 * INSET)) / SIZE


def _slab(made, low, high, *, ends=()):
    """A board of the counter's top between two corners: its top and underside from the top's band, its front edge and
    the `ends` named ('-x', '+x') from the top's edge's. Its back stands against the unit's."""
    (x0, y0, z0), (x1, y1, z1) = low, high; deep = min((y1 - y0) / (2 * REACH), 1.0)
    for z, facing in ((z1, 1), (z0, -1)):
        made.quad([(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)], [(0, _box_v('top', 0.0)), (1, _box_v('top', 0.0)), (1, _box_v('top', deep)), (0, _box_v('top', deep))], [(0, 0, facing)] * 4)
    made.quad([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], [(0, _box_v('lip', 1.0)), (1, _box_v('lip', 1.0)), (1, _box_v('lip', 0.0)), (0, _box_v('lip', 0.0))], [(0, 1, 0)] * 4)
    for name, x, facing in (('-x', x0, -1), ('+x', x1, 1)):
        if name in ends:
            made.quad([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], [(0, _box_v('lip', 1.0)), (deep, _box_v('lip', 1.0)), (deep, _box_v('lip', 0.0)), (0, _box_v('lip', 0.0))], [(facing, 0, 0)] * 4)


def _upright(made, x, back, front, low, high):
    """A side or a divider of the shelves: a post of the counter's, painted as its posts are, from `low` up to `high`."""
    half = SHELF_SIDE / 2; wide = POST / 2 / MODULE; v = lambda z: _box_v('panel', 1 - (z - low) / (high - low) * 0.9)
    for corners, facing in (([(x - half, front, low), (x + half, front, low), (x + half, front, high), (x - half, front, high)], (0, 1, 0)),
                            ([(x - half, back, low), (x - half, front, low), (x - half, front, high), (x - half, back, high)], (-1, 0, 0)),
                            ([(x + half, back, low), (x + half, front, low), (x + half, front, high), (x + half, back, high)], (1, 0, 0))):
        made.quad(corners, [(0.0, v(low)), (wide, v(low)), (wide, v(high)), (0.0, v(high))], [facing] * 4)


def shelf_mesh(piece, seed=0):
    """(vertices, normals, uvs, faces) of a back bar `backbar<modules>` wide, standing on z = 0 over the middle of its
    footprint, its front to +y. Its lower half is the counter itself (`profile`'s front, its panels, posts, plinth,
    strip and top), stood against the wall; over its back two posts, one between modules, two shelves and a cornice
    of the counter's top before a back; and bottles on the top's back and each shelf, set out from `seed`."""
    require(piece in SHELF_PIECES, 'A back bar is one of ' + ', '.join(SHELF_PIECES) + ': ' + str(piece))
    modules = int(piece[len('backbar'):]); half = modules * MODULE / 2; back, front = -SHELF_DEPTH / 2, SHELF_DEPTH / 2; shelf_front = back + SHELF_UPPER
    made = _Mesh(); rng = np.random.default_rng([seed, modules]); under = SHELF_HEIGHT - CORNICE; shift = front - REACH  # the counter's middle, were it whole
    runs = [run for run in profile() if run[4] != 'top' and run[0] >= 0 and run[2] >= 0]; v = lambda band, across: _box_v('wood' if band == 'plain' else band, across)
    spans = [(-half + module * MODULE, -half + (module + 1) * MODULE) for module in range(modules)]  # each module's faces have the whole of the maps' width
    # What stands over the counter is drawn first and the counter last. A texel glows by the one place it is read at, the
    # last face's that reads it (`glow.position_map`), and the shelves, the cornice and the uprights are painted from the
    # counter's own rows: drawn last, the cornice's ends put half of every lit edge outside its box, and its underside
    # and the uprights' sides, inside the lit back's, lit a stripe across a steel worktop (review, 2026-12-08).
    for x in [-half + SHELF_SIDE / 2, half - SHELF_SIDE / 2, *(-half + module * MODULE for module in range(1, modules))]:
        _upright(made, x, back, shelf_front + UPRIGHT_PROUD, HEIGHT, under)
    for module, (x0, x1) in enumerate(spans):
        for at in SHELVES[1:]:
            _slab(made, (x0, back, at - SHELF_BOARD), (x1, shelf_front, at))
        _slab(made, (x0, back, under), (x1, shelf_front + 0.04, SHELF_HEIGHT), ends=(('-x',) if module == 0 else ()) + (('+x',) if module == modules - 1 else ()))
        top, bottom = SHELF_BANDS['back']; lit_v = lambda z: (bottom - INSET - (z - HEIGHT) / (under - HEIGHT) * (bottom - top - 2 * INSET)) / SIZE
        made.quad([(x0, back + 0.02, HEIGHT), (x1, back + 0.02, HEIGHT), (x1, back + 0.02, under), (x0, back + 0.02, under)], [(0, lit_v(HEIGHT)), (1, lit_v(HEIGHT)), (1, lit_v(under)), (0, lit_v(under))], [(0, 1, 0)] * 4)
        made.quad([(x0, back, 0.0), (x1, back, 0.0), (x1, back, SHELF_HEIGHT), (x0, back, SHELF_HEIGHT)],
                  [(0, _box_v('wood', 0.0)), (1, _box_v('wood', 0.0)), (1, _box_v('wood', 1.0)), (0, _box_v('wood', 1.0))], [(0, -1, 0)] * 4)
    for x, facing in ((-half, -1), (half, 1)):  # the unit's ends: the counter's section, cut flat
        for y1, z0, z1 in ((FOOT + shift, 0.0, PLINTH), (BODY + shift, PLINTH, HEIGHT - TOP), (front, HEIGHT - TOP, HEIGHT)):
            made.quad([(x, back, z0), (x, y1, z0), (x, y1, z1), (x, back, z1)], [(0.0, _box_v('wood', z0 / HEIGHT)), (0.45, _box_v('wood', z0 / HEIGHT)), (0.45, _box_v('wood', z1 / HEIGHT)), (0.0, _box_v('wood', z1 / HEIGHT))], [(facing, 0, 0)] * 4)
    for module, (x0, x1) in enumerate(spans):  # the counter itself
        for y0, z0, y1, z1, band, across0, across1, (ny, nz) in runs:
            made.quad([(x0, y0 + shift, z0), (x1, y0 + shift, z0), (x1, y1 + shift, z1), (x0, y1 + shift, z1)],
                      [(0, v(band, across0)), (1, v(band, across0)), (1, v(band, across1)), (0, v(band, across1))], [(0, ny, nz)] * 4)
        _post(made, lambda along, out, z, x0=x0: (x0 + along, out + shift, z), lambda x: (0, 1, 0) if x == 0 else (x, 0, 0), 0, v=v, closed=module == 0)
        _post(made, lambda along, out, z, x1=x1: (x1 - along, out + shift, z), lambda x: (0, 1, 0) if x == 0 else (-x, 0, 0), 1, v=v, closed=module == modules - 1)
        deep = SHELF_DEPTH / (2 * REACH)
        made.quad([(x0, front, HEIGHT), (x1, front, HEIGHT), (x1, back, HEIGHT), (x0, back, HEIGHT)], [(0, v('top', 0.0)), (1, v('top', 0.0)), (1, v('top', deep)), (0, v('top', deep))], [(0, 0, 1)] * 4)
    kinds = list(BOTTLES); room = 2 * half - 2 * SHELF_SIDE - 0.06
    for at, above in zip(SHELVES, (*(shelf - SHELF_BOARD for shelf in SHELVES[1:]), under)):  # each shelf, and the underside of what is over it
        count = 6 * modules
        for index in range(count):
            x = -half + SHELF_SIDE + 0.03 + (index + 0.5 + rng.uniform(-0.12, 0.12)) * room / count
            if any(abs(x - (-half + module * MODULE)) < SHELF_SIDE / 2 + 0.06 for module in range(1, modules)):
                continue  # a divider stands here
            kind = kinds[int(rng.integers(len(kinds)))]; _, tall, wide, _ = BOTTLES[kind]
            y, tall, wide, skin = back + SHELF_UPPER / 2 + rng.uniform(-0.03, 0.05), rng.uniform(*tall), rng.uniform(*wide), int(rng.integers(SKINS))
            # No taller than its shelf has room for: a tall one stood up through the board over it (review, 2026-12-08).
            _bottle(made, x, y, at, kind, min(tall, above - at - BOTTLE_CLEAR), wide, skin)
    vertices, normals, uvs, faces = made.arrays()
    return vertices - _middle(vertices), normals, uvs, faces


def shelf_maps(style='club', seed=0):
    """{base_color, metallic, roughness, normal} of a style's back bar: the counter's own panel, plinth, strip, top and
    top's edge (`maps`, band for band), its carcass's colour for what is plain, a back lit from behind each shelf in
    the style's light where it has one, and SKINS bottles' glass and labels."""
    require(style in STYLES, 'A style of bar is one of ' + ', '.join(STYLES) + ': ' + str(style))
    look = STYLES[style]; rng = np.random.default_rng([seed, 7]); counter = maps(style, seed)
    colour = np.empty((SIZE, SIZE, 3)); metal = np.zeros((SIZE, SIZE)); rough = np.full((SIZE, SIZE), 0.7); height = np.zeros((SIZE, SIZE))
    grain = lambda rows, across, along: _noise(rows, SIZE, rng, across, along)
    light = None if look['strip'] is None else np.array(look.get('accent', look['strip'])); side = np.array(look['carcassColour']); wear = np.array(look['wear'])
    clean = style in ('neon', 'lounge'); u = (np.arange(SIZE) + 0.5)[None, :] / SIZE
    top, bottom = SHELF_BANDS['wood']; rows = bottom - top
    figure = 0.1 * grain(rows, 2.5, 160) + 0.06 * grain(rows, 30, 30); worn = (0.0 if clean else 0.4) * _smooth(1.4, 2.6, grain(rows, 8, 14))[..., None]
    colour[top:bottom] = side * (1 + figure)[..., None] * (1 - worn) + wear * worn; rough[top:bottom] = 0.2 if style == 'neon' else 0.35 if style == 'lounge' else 0.7; height[top:bottom] = 0.3 * figure
    top, bottom = SHELF_BANDS['back']; rows = bottom - top; z = HEIGHT + (1 - (np.arange(rows) + 0.5)[:, None] / rows) * (SHELF_HEIGHT - CORNICE - HEIGHT)
    if light is None:  # no light: the sheet the counter is fronted with, in the unit's shadow
        wave = np.sin(2 * np.pi * u * 14)
        colour[top:bottom] = np.array(look['panelColour']) * 0.45 * (0.8 + 0.22 * wave)[..., None] * (1 + 0.1 * grain(rows, 40, 6))[..., None]; height[top:bottom] = 0.8 * wave
    else:  # lit from behind each shelf: brightest low in a compartment, where the tube lies, fading up it
        over = z[:, 0][:, None] - np.array(SHELVES)[None, :]; above = np.where(over >= 0, over, 9.0).min(1)[:, None]  # how far over the shelf it stands on
        glow = (0.3 + 0.7 * np.exp(-above / 0.18)) * (1 + 0.05 * grain(rows, 30, 60))
        colour[top:bottom] = light * glow[..., None] * 0.95; rough[top:bottom] = 0.5
    # The bottles: each skin a glass, a drink's level in it, and a label of a band, a mark and lines of print.
    top, bottom = SHELF_BANDS['bottles']; rows = bottom - top; wide = SIZE // SKINS
    glasses = [(0.5, 0.26, 0.06), (0.1, 0.28, 0.13), (0.66, 0.7, 0.72), (0.5, 0.1, 0.08), (0.12, 0.22, 0.46), (0.6, 0.42, 0.1), (0.07, 0.07, 0.08), (0.62, 0.58, 0.45)]
    papers = [(0.9, 0.84, 0.66), (0.92, 0.92, 0.88), (0.1, 0.09, 0.09), (0.86, 0.72, 0.32), (0.9, 0.88, 0.84), (0.12, 0.12, 0.18), (0.8, 0.2, 0.16), (0.92, 0.88, 0.72)]
    bands = [(0.6, 0.12, 0.1), (0.1, 0.2, 0.5), (0.8, 0.66, 0.2), (0.1, 0.1, 0.1), (0.12, 0.4, 0.2), (0.82, 0.7, 0.3), (0.95, 0.9, 0.8), (0.5, 0.1, 0.3)]
    up = (1 - (np.arange(rows) + 0.5)[:, None] / rows) * np.ones((1, wide)); across = ((np.arange(wide) + 0.5)[None, :] / wide - 0.5) * 2 * np.ones((rows, 1))
    for skin in range(SKINS):
        glass, paper, mark = np.array(glasses[skin]), np.array(papers[skin]), np.array(bands[skin]); columns = slice(skin * wide, (skin + 1) * wide)
        round_ = 0.5 + 0.5 * np.sqrt(np.clip(1 - (across * 0.97) ** 2, 0, 1)) + 0.55 * np.exp(-((across + 0.5) / 0.06) ** 2)  # round to the eye, a highlight down one side
        level = 0.5 + 0.12 * rng.random(); face = glass * np.where(up < level, 0.95, 0.5)[..., None] * round_[..., None]
        low, high = 0.14 + 0.05 * rng.random(), 0.44 + 0.06 * rng.random(); label = (np.abs(across) < 0.62) & (up > low) & (up < high)
        within = (up - low) / (high - low); ink = paper * 0.15 if paper.mean() > 0.4 else np.array([0.85, 0.8, 0.65])
        printed = np.where((within > 0.78)[..., None], mark, paper * np.ones((rows, wide, 1)))  # a band of colour across its top
        emblem = (across / 0.26) ** 2 + ((within - 0.52) / 0.16) ** 2 < 1; printed = np.where(emblem[..., None], mark, printed)
        lines = ((np.abs(within - 0.24) < 0.03) | (np.abs(within - 0.12) < 0.02)) & (np.abs(across) < 0.44); printed = np.where(lines[..., None], ink, printed)
        face = np.where(label[..., None], printed * (0.72 + 0.28 * round_)[..., None], face)
        cap = up > 0.94; face = np.where(cap[..., None], (np.array([0.55, 0.45, 0.2]) if skin % 2 else np.array([0.1, 0.1, 0.1])) * round_[..., None], face)
        colour[top:bottom, columns] = face; rough[top:bottom, columns] = np.where(label, 0.8, 0.1); metal[top:bottom, columns] = np.where(cap, 0.8, 0.0)
    made = {'base_color': colour.clip(0, 1), 'metallic': metal.clip(0, 1), 'roughness': rough.clip(0, 1), 'normal': _relief(height) * 0.5 + 0.5}
    for name in ('panel', 'plinth', 'lip', 'strip', 'top'):  # the counter's own paint, row for row; its top's, fewer rows of it
        (top, bottom), (from_top, from_bottom) = SHELF_BANDS[name], BANDS[name]
        rows = np.linspace(from_top, from_bottom - 1, bottom - top).round().astype(int)
        for kind in made:
            made[kind][top:bottom] = counter[kind][rows]
    return made


def shelf_lit(piece, style):
    """The game set's `lit` boxes of a back bar: the counter's own (`lit`) on its lower half, and its lit back with
    nothing before it, so no bottle glows; none for a style with no light."""
    look = STYLES[style]
    if not look['strip']:
        return []
    half = int(piece[len('backbar'):]) * MODULE / 2; front, back = SHELF_DEPTH / 2, -SHELF_DEPTH / 2
    span = lambda y0, y1, z0, z1: [[round(-half - 0.01, 3), round(y0, 3), round(z0, 3)], [round(half + 0.01, 3), round(y1, 3), round(z1, 3)]]
    # The lit back alone: clear of the worktop it stands on and of the cornice over it. The shelves and the uprights pass
    # through the box, and none of their texels is placed there (`shelf_mesh` draws the counter after them).
    boxes = [{'part': 'the lit back behind the bottles', 'box': span(back + 0.01, back + 0.03, HEIGHT + 0.002, SHELF_HEIGHT - CORNICE - 0.002)},
             {'part': 'light strip under the top', 'box': span(back, front + 0.01, HEIGHT - TOP - STRIP - 0.005, HEIGHT - TOP + 0.005), **look['glow']}]
    if look['panel'] == 'neon':
        boxes.append({'part': 'lines of light in the panels', 'box': span(0.0, front + 0.01, PLINTH + 0.02, HEIGHT - TOP - STRIP - 0.01), 'saturation': 0.5, 'value': 0.55})
    if look['top'] == 'gloss':
        # Every edge of the top's material, the shelves' and the cornice's with the worktop's: they are painted from the same
        # rows, and a texel glows by the one place it is read at (`glow.position_map`), so a box about the worktop's edge
        # alone lit nothing. The bottles stand behind the shelves' edges, out of the box.
        boxes.append({'part': "light in the edges of the top and the shelves", 'box': span(back + SHELF_UPPER - 0.005, front + 0.01, HEIGHT - TOP - 0.002, SHELF_HEIGHT + 0.005), 'saturation': 0.5, 'value': 0.55})
    return boxes


def build(output, piece='straight2', style='club', seed=0):
    """Write a piece in a style into the fresh folder `output`: model.glb, its maps as `texture_0_<map>.png`
    (`local.MAPS`) and bar.json, which records its measures, where it joins the next piece, its seed and each file's
    hash. Returns that record."""
    from PIL import Image
    require(isinstance(seed, int) and seed >= 0, 'A seed is a whole number from 0')
    require(piece in PIECES + SHELF_PIECES, 'A piece of bar is one of ' + ', '.join(PIECES + SHELF_PIECES) + ': ' + str(piece))
    require(style in STYLES, 'A style of bar is one of ' + ', '.join(STYLES) + ': ' + str(style))
    shelf = piece in SHELF_PIECES
    vertices, normals, uvs, faces = shelf_mesh(piece, seed) if shelf else mesh(piece); pictures = shelf_maps(style, seed) if shelf else maps(style, seed)
    with fresh(output) as folder:
        write_glb(folder / 'model.glb', vertices, normals, uvs, faces, generator='envkit bar')
        for name, picture in pictures.items():
            require(name in local.MAPS, 'An unknown map: ' + name)
            Image.fromarray((picture * 255).round().astype(np.uint8)).save(folder / f'texture_0_{name}.png')
        low, high = vertices.min(0), vertices.max(0)
        record = {'schemaVersion': 1, 'kind': 'envkit-bar', 'piece': piece, 'style': style, 'seed': seed, 'height': height(piece), 'module': MODULE,
                  'radius': RADIUS, 'depth': SHELF_DEPTH if shelf else 2 * REACH, 'box': [[round(float(v), 4) for v in low], [round(float(v), 4) for v in high]],
                  'joints': [] if shelf else [list(joint) for joint in joints(piece)], 'triangles': int(len(faces)), 'lit': shelf_lit(piece, style) if shelf else lit(piece, style), 'blocks': None if shelf else blocks(piece),
                  'files': {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(folder.iterdir())}}
        (folder / 'bar.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8')
    return record
