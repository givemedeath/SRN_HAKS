"""Fittings built here, not generated: booth seating, a vent grille, a ceiling fan and tables, written as model folders
(model.glb and its four maps) that a game set reads as it reads a Meshy download.

A survey of the props made on the shared ComfyUI (2026-12-08) found a few that code does better than a generator: seating
that has to join (the booth bench and its corner came out in two leathers on two bases, 12,000 triangles each), a grille
(ragged slats and a torn corner), a fan (15,000 triangles for four warped blades), and plain tables (a meeting table of
40,000 triangles with ten chairs fused to it). User, 2026-12-08: "procedurally generate all of these as well and show me
side by side comparisons". Each is a few boxes, turned shapes and one section carried along a line, painted from an atlas
of patches (`_Atlas`), a patch to a material.

Measures are in metres in the game's frame: a model's front is its +y side, z up. A piece stands on z = 0 over the middle
of its footprint; one that hangs (the fan, the ceiling grille) is built from z = 0 up and a game set lifts it."""
import hashlib
import json

import numpy as np

from . import fresh, local, require
from .bar import _Mesh, _middle, _relief, _shade
from .track import _noise, _smooth, write_glb

SIZE = 1024
INSET = 2  # pixels kept off a patch's edge, so that a filtered sample stays inside it
MODULE = 1.0  # a booth's maps repeat every one along the seat

LEATHER, PALE, STEEL, RUST = (0.4, 0.035, 0.04), (0.62, 0.3, 0.26), (0.34, 0.34, 0.35), (0.36, 0.2, 0.13)
WOOD, DARK_WOOD, GLOW = (0.33, 0.16, 0.075), (0.15, 0.055, 0.04), (0.5, 0.25, 1.0)


class _Atlas:
    """Patches of one SIZE-square set of maps, laid out in rows in the order given: [(name, columns, rows, painter)]. A
    painter is `paint(rows, columns, rng)` giving {'colour', 'metal', 'rough', 'bump'} of that many pixels."""

    def __init__(self, patches):
        self.patches, self.painters = {}, {}; x = y = tall = 0
        for name, columns, rows, painter in patches:
            if x + columns > SIZE:
                x, y, tall = 0, y + tall, 0
            require(y + rows <= SIZE and columns <= SIZE, 'The patches do not fit the maps: ' + name)
            self.patches[name] = (x, y, columns, rows); self.painters[name] = painter; x += columns; tall = max(tall, rows)

    def uv(self, name, s, t):
        """The place `s` along and `t` down a patch (0-1 each), kept INSET pixels inside it."""
        x, y, columns, rows = self.patches[name]
        return ((x + INSET + s * (columns - 2 * INSET)) / SIZE, (y + INSET + t * (rows - 2 * INSET)) / SIZE)

    def maps(self, seed=0):
        colour = np.zeros((SIZE, SIZE, 3)); metal = np.zeros((SIZE, SIZE)); rough = np.full((SIZE, SIZE), 0.8); height = np.zeros((SIZE, SIZE))
        for index, (name, (x, y, columns, rows)) in enumerate(self.patches.items()):
            made = self.painters[name](rows, columns, np.random.default_rng([seed, index])); at = (slice(y, y + rows), slice(x, x + columns))
            colour[at] = made['colour']; metal[at] = made.get('metal', 0.0); rough[at] = made.get('rough', 0.8); height[at] = made.get('bump', 0.0)
        return {'base_color': colour.clip(0, 1), 'metallic': metal.clip(0, 1), 'roughness': rough.clip(0, 1), 'normal': _relief(height) * 0.5 + 0.5}


# Painters: a material each.

def _leather(*, channels=0, worn=0.3):
    """Buttonless channel-tufted leather: `channels` puffed strips to the patch's width, none for a plain hide."""
    base, pale = np.array(LEATHER), np.array(PALE)

    def paint(rows, columns, rng):
        grain = lambda across, along=None: _noise(rows, columns, rng, across, along)
        u = (np.arange(columns) + 0.5)[None, :] / columns * np.ones((rows, 1)); v = (np.arange(rows) + 0.5)[:, None] / rows * np.ones((1, columns))
        face = base * (1 + 0.04 * grain(2) + 0.07 * grain(40))[..., None]; bump = 0.06 * grain(2)
        if channels:
            ridge = np.abs(np.sin(np.pi * u * channels)); bump = bump + 1.4 * np.sqrt(ridge)
            face = face * (0.4 + 0.6 * _smooth(0.0, 0.3, ridge))[..., None] * (0.9 + 0.22 * ridge ** 2)[..., None]  # dark in the seams, a sheen on each puff
        scuff = _smooth(0.9, 2.6, grain(30, 50) + 0.4 * grain(80))[..., None]; crack = _smooth(2.1, 2.5, np.abs(grain(3, 12)) + 0.6 * grain(50))[..., None]
        face = face * (1 - worn * scuff) + pale * worn * scuff; face = face * (1 - 0.5 * worn * crack)
        face = face * (0.86 + 0.14 * _smooth(0.0, 0.12, np.minimum(v, 1 - v)))[..., None]  # piping's shadow along its edges
        return {'colour': face * _shade(bump, 0.35)[..., None], 'rough': 0.42 + 0.25 * scuff[..., 0], 'bump': bump}
    return paint


def _steel(base=STEEL, *, rust=0.5, brushed=120, plates=(), round_=False):
    """Worn steel sheet, brushed along the patch and rusted in blotches. `plates` are (u, v, half width, half height)
    of the patch: cable grommets let into a table's top. `round_` is a top seen from above: dull and rusted at its rim."""
    base, wear = np.array(base), np.array(RUST)

    def paint(rows, columns, rng):
        grain = lambda across, along=None: _noise(rows, columns, rng, across, along)
        u = (np.arange(columns) + 0.5)[None, :] / columns * np.ones((rows, 1)); v = (np.arange(rows) + 0.5)[:, None] / rows * np.ones((1, columns))
        scuff = _smooth(0.4, 2.0, grain(18, 30)); face = base * (1 + 0.04 * grain(1.0, brushed) + 0.05 * grain(30))[..., None] * (1 + 0.16 * scuff)[..., None]
        edge = np.clip(1 - np.hypot(2 * u - 1, 2 * v - 1), 0, 1) if round_ else np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) * 2
        rusted = _smooth(1.7 - rust, 2.9 - rust, grain(10, 14) + 0.5 * grain(40) + (1.3 * (1 - _smooth(0.0, 0.1, edge)) if round_ else 0.0))
        face = face * (1 - 0.75 * rusted[..., None]) + wear * (1 + 0.2 * grain(5))[..., None] * 0.75 * rusted[..., None]
        metal = 0.9 * (1 - rusted); rough = 0.4 + 0.15 * scuff + 0.4 * rusted; bump = 0.12 * grain(2, 40) + 0.3 * rusted * grain(4)
        for pu, pv, wide, tall in plates:
            inside = 1 - np.hypot((u - pu) / wide, (v - pv) / tall); plate = _smooth(0.0, 0.06, inside); hole = _smooth(0.45, 0.55, inside)
            face = face * (1 - plate[..., None]) + (np.array(STEEL) * 1.25 * (1 + 0.05 * grain(1.0, 60))[..., None] * (1 - 0.85 * hole[..., None])) * plate[..., None]
            metal = np.where(plate > 0.5, 0.9, metal); rough = np.where(plate > 0.5, 0.35, rough); bump = bump + 0.8 * plate - 1.5 * hole
        return {'colour': face, 'metal': metal, 'rough': rough, 'bump': bump}
    return paint


def _wood(base=WOOD, *, boards=0, plates=(), worn=0.25):
    """Wood with its figure along the patch; `boards` upright planks to its width where it is boarded. `plates` as `_steel`'s."""
    base = np.array(base)

    def paint(rows, columns, rng):
        grain = lambda across, along=None: _noise(rows, columns, rng, across, along)
        u = (np.arange(columns) + 0.5)[None, :] / columns * np.ones((rows, 1)); v = (np.arange(rows) + 0.5)[:, None] / rows * np.ones((1, columns))
        figure = (0.12 * grain(200, 2.5) + 0.05 * grain(40)) if boards else (0.12 * grain(2.5, 200) + 0.07 * np.sin(40 * v * rows / 256 + 2.5 * grain(40, 300)) + 0.05 * grain(50))
        face = base * (1 + figure)[..., None]; bump = 0.2 * figure
        if boards:
            gap = np.abs(np.sin(np.pi * u * boards)); face = face * (0.35 + 0.65 * _smooth(0.0, 0.08, gap))[..., None]; bump = bump + _smooth(0.0, 0.08, gap)
        scuff = _smooth(1.2, 2.6, grain(12, 20))[..., None]; face = face * (1 - worn * scuff) + base * 1.9 * worn * scuff
        metal = np.zeros((rows, columns)); rough = 0.45 + 0.25 * scuff[..., 0]
        for pu, pv, wide, tall in plates:
            inside = 1 - np.hypot((u - pu) / wide, (v - pv) / tall); plate = _smooth(0.0, 0.06, inside); hole = _smooth(0.45, 0.55, inside)
            face = face * (1 - plate[..., None]) + (np.array(STEEL) * 1.3 * (1 + 0.05 * grain(1.0, 60))[..., None] * (1 - 0.85 * hole[..., None])) * plate[..., None]
            metal = np.where(plate > 0.5, 0.9, metal); rough = np.where(plate > 0.5, 0.35, rough); bump = bump + 0.8 * plate - 1.5 * hole
        return {'colour': face * _shade(bump, 0.3)[..., None], 'metal': metal, 'rough': rough, 'bump': bump}
    return paint


def _flat(colour, *, rough=0.85, metal=0.0, mottle=0.08):
    colour = np.array(colour)
    return lambda rows, columns, rng: {'colour': colour * (1 + mottle * _noise(rows, columns, rng, 6))[..., None], 'rough': rough, 'metal': metal}


def _light(colour=GLOW):
    """A tube of light along the patch, in a dark channel."""
    colour = np.array(colour)

    def paint(rows, columns, rng):
        v = (np.arange(rows) + 0.5)[:, None] / rows * np.ones((1, columns)); tube = (np.abs(v - 0.5) < 0.36)[..., None]
        return {'colour': np.where(tube, colour, colour * 0.3 * np.ones((rows, columns, 1))), 'rough': 0.4}
    return paint


# Shapes: each lays faces on a mesh, painted from an atlas's patches.

def _face(made, atlas, patch, corners, normal, rect=(0.0, 0.0, 1.0, 1.0)):
    """A flat face over four corners given from its lower left round to its upper left, as seen from where `normal`
    points; `rect` is the part of the patch it shows (s0, t0, s1, t1), its lower edge at t1."""
    s0, t0, s1, t1 = rect
    made.quad(corners, [atlas.uv(patch, s0, t1), atlas.uv(patch, s1, t1), atlas.uv(patch, s1, t0), atlas.uv(patch, s0, t0)], [normal] * 4)


def _placed(matrix=None, offset=(0.0, 0.0, 0.0)):
    """A turn about the origin and then a move: `turn(point)`, and `turn(normal, True)` for a direction."""
    matrix = np.eye(3) if matrix is None else np.asarray(matrix, float); offset = np.asarray(offset, float)
    return lambda point, direction=False: tuple(matrix @ np.asarray(point, float) + (0.0 if direction else offset))


def _about(axis, degrees):
    c, s = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])


def _box(made, atlas, low, high, patch, *, turn=None, rects=None):
    """A box between two corners. `patch` is one patch for every face or {'+x', '-x', '+y', '-y', '+z', '-z', '*'}: a
    face named None, or not named where there is no '*', is left out. `rects` gives a face the part of its patch."""
    (x0, y0, z0), (x1, y1, z1) = low, high; turn = turn or _placed(); rects = rects or {}
    faces = {'+y': ([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], (0, 1, 0)), '-y': ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
             '+x': ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)), '-x': ([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], (-1, 0, 0)),
             '+z': ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1)), '-z': ([(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], (0, 0, -1))}
    for name, (corners, normal) in faces.items():
        which = patch if isinstance(patch, str) else patch.get(name, patch.get('*'))
        if which is not None:
            _face(made, atlas, which, [turn(corner) for corner in corners], turn(normal, True), rects.get(name, (0.0, 0.0, 1.0, 1.0)))


def _lathe(made, atlas, patch, centre, rings, sides=16, *, rect=(0.0, 0.0, 1.0, 1.0), turn=None):
    """A shape turned about an upright axis through `centre`: `rings` are (radius, height) from its foot to its top, the
    patch wrapped once round it with its lower edge at the foot. A ring pair at one height is a flat annulus, facing up
    where the rings narrow and down where they widen."""
    turn = turn or _placed(); s0, t0, s1, t1 = rect; rings = [(float(r), float(z)) for r, z in rings]
    lengths = np.concatenate([[0.0], np.cumsum([np.hypot(r1 - r0, z1 - z0) for (r0, z0), (r1, z1) in zip(rings, rings[1:])])]); total = max(float(lengths[-1]), 1e-9)
    at = lambda angle, r, z: turn((centre[0] + r * np.cos(angle), centre[1] + r * np.sin(angle), centre[2] + z))
    for index in range(sides):
        a0, a1 = 2 * np.pi * index / sides, 2 * np.pi * (index + 1) / sides; u0, u1 = s0 + (s1 - s0) * index / sides, s0 + (s1 - s0) * (index + 1) / sides
        for ((r0, z0), (r1, z1)), l0, l1 in zip(zip(rings, rings[1:]), lengths, lengths[1:]):
            out, up = z1 - z0, -(r1 - r0); facing = lambda angle: turn((out * np.cos(angle), out * np.sin(angle), up), True)
            v0, v1 = t1 - (t1 - t0) * l0 / total, t1 - (t1 - t0) * l1 / total
            made.quad([at(a0, r0, z0), at(a1, r0, z0), at(a1, r1, z1), at(a0, r1, z1)], [atlas.uv(patch, u0, v0), atlas.uv(patch, u1, v0), atlas.uv(patch, u1, v1), atlas.uv(patch, u0, v1)],
                      [facing(a0), facing(a1), facing(a1), facing(a0)])


def _disc(made, atlas, patch, centre, radius, sides=24, *, facing=1, turn=None):
    """A round flat face at `centre`, the patch laid flat over it as seen from above."""
    turn = turn or _placed(); cx, cy, cz = centre; paint = lambda x, y: atlas.uv(patch, 0.5 + 0.5 * x / radius, 0.5 - 0.5 * y / radius)
    for index in range(sides):
        (x0, y0), (x1, y1) = ((radius * np.cos(2 * np.pi * i / sides), radius * np.sin(2 * np.pi * i / sides)) for i in (index, index + 1))
        made.quad([turn((cx, cy, cz)), turn((cx + x0, cy + y0, cz)), turn((cx + x1, cy + y1, cz)), turn((cx, cy, cz))], [paint(0, 0), paint(x0, y0), paint(x1, y1), paint(0, 0)], [turn((0, 0, facing), True)] * 4)


# The booth: one section carried along the wall. (d0, z0, d1, z1, patch, t0, t1) from the foot of its front over its
# top to the foot of its back, d metres out from the wall; a run faces the way its line turns its right side to.
BOOTH_DEPTH, BOOTH_HEIGHT, BOOTH_SEAT = 0.62, 1.1, 0.45
BOOTH_SECTION = [(0.56, 0.0, 0.56, 0.10, 'kick', 1.0, 0.0), (0.56, 0.10, 0.62, 0.10, 'dark', 0.0, 1.0), (0.62, 0.10, 0.62, 0.40, 'front', 1.0, 0.22), (0.62, 0.40, 0.58, 0.45, 'front', 0.22, 0.0),
                 (0.58, 0.45, 0.19, 0.43, 'seat', 1.0, 0.0), (0.19, 0.43, 0.12, 1.03, 'back', 1.0, 0.1), (0.12, 1.03, 0.08, 1.10, 'back', 0.1, 0.0), (0.08, 1.10, 0.0, 1.10, 'cap', 1.0, 0.0),
                 (0.0, 1.10, 0.0, 0.0, 'rear', 0.0, 1.0)]
BOOTH_ENDS = [[(0.0, 0.0), (0.56, 0.0), (0.56, 0.10), (0.0, 0.10)], [(0.0, 0.10), (0.62, 0.10), (0.62, 0.40), (0.0, 0.40)], [(0.0, 0.40), (0.62, 0.40), (0.58, 0.45), (0.0, 0.45)],
              [(0.0, 0.43), (0.19, 0.43), (0.12, 1.03), (0.0, 1.03)], [(0.0, 1.03), (0.12, 1.03), (0.08, 1.10), (0.0, 1.10)]]  # the section in convex parts, for a piece's ends
BOOTH_LEG = MODULE + BOOTH_DEPTH  # a corner's length along either wall: a module of seat beyond the other leg's front
BOOTHS = ('booth1', 'booth2', 'boothCorner')


def _booth_atlas():
    return _Atlas([('back', 1024, 300, _leather(channels=6)), ('seat', 1024, 200, _leather(channels=2, worn=0.45)), ('front', 1024, 160, _leather()), ('cap', 1024, 48, _leather(worn=0.4)),
                   ('rear', 1024, 160, _wood(DARK_WOOD, boards=8)), ('kick', 1024, 48, _steel(rust=0.3)), ('side', 256, 104, _leather()), ('dark', 64, 64, _flat((0.03, 0.03, 0.03)))])


def _booth_end(made, atlas, place, normal):
    """A piece's end: the section, flat, in plain leather. `place(d, z)` is a point of it."""
    for part in BOOTH_ENDS:
        made.quad([place(d, z) for d, z in part], [atlas.uv('side', d / BOOTH_DEPTH, 1 - z / BOOTH_HEIGHT) for d, z in part], [normal] * 4)


def _booth(piece):
    made, atlas = _Mesh(), _booth_atlas()
    if piece == 'boothCorner':
        # Two legs along two walls (y = 0 and x = 0), mitred where they meet: a point d out from the wall runs from d
        # to the leg's end, so each run of the section meets its fellow on the diagonal. The maps are counted from each
        # leg's open end, where the next piece joins.
        for d0, z0, d1, z1, patch, t0, t1 in BOOTH_SECTION:
            out, up = z1 - z0, -(d1 - d0)
            for leg, (place, facing) in enumerate(((lambda along, d, z: (along, d, z), (0.0, out, up)), (lambda along, d, z: (d, along, z), (out, 0.0, up)))):
                # A module from the open end, then what is left of the leg, up to the mitre: (along at the run's first edge, at its second).
                for (a0, a1), (b0, b1), base in (((BOOTH_LEG, BOOTH_LEG), (BOOTH_LEG - MODULE, BOOTH_LEG - MODULE), BOOTH_LEG), ((BOOTH_LEG - MODULE, BOOTH_LEG - MODULE), (d0, d1), BOOTH_LEG - MODULE)):
                    made.quad([place(a0, d0, z0), place(b0, d0, z0), place(b1, d1, z1), place(a1, d1, z1)],
                              [atlas.uv(patch, base - a0, t0), atlas.uv(patch, base - b0, t0), atlas.uv(patch, base - b1, t1), atlas.uv(patch, base - a1, t1)], [facing] * 4)
        _booth_end(made, atlas, lambda d, z: (BOOTH_LEG, d, z), (1, 0, 0)); _booth_end(made, atlas, lambda d, z: (d, BOOTH_LEG, z), (0, 1, 0))
        return made, atlas
    modules = int(piece[len('booth'):])
    for module in range(modules):
        for d0, z0, d1, z1, patch, t0, t1 in BOOTH_SECTION:
            made.quad([(module, d0, z0), (module + 1, d0, z0), (module + 1, d1, z1), (module, d1, z1)],
                      [atlas.uv(patch, 0, t0), atlas.uv(patch, 1, t0), atlas.uv(patch, 1, t1), atlas.uv(patch, 0, t1)], [(0.0, z1 - z0, -(d1 - d0))] * 4)
    _booth_end(made, atlas, lambda d, z: (0.0, d, z), (-1, 0, 0)); _booth_end(made, atlas, lambda d, z: (float(modules), d, z), (1, 0, 0))
    return made, atlas


# The vent grille: a flanged frame about a row of louvres over a dark duct, 0.6 m square. Built lying face up, and
# turned face down for a ceiling or face out for a wall.
VENT, VENT_FLANGE, VENT_DEPTH, VENT_SLATS = 0.6, 0.045, 0.07, 9


def _vent(piece):
    made = _Mesh(); atlas = _Atlas([('frame', 512, 64, _steel((0.4, 0.4, 0.4), rust=0.25)), ('slat', 512, 48, _steel((0.36, 0.36, 0.36), rust=0.15)), ('dark', 64, 64, _flat((0.015, 0.015, 0.015))),
                                    ('duct', 256, 64, _steel((0.22, 0.22, 0.22), rust=0.4))])
    # Its face is at z = VENT_DEPTH and its duct's back at 0, the room on +z; then it is turned to where it hangs.
    turn = _placed(_about('x', 180), (0, 0, VENT_DEPTH)) if piece == 'ventCeiling' else _placed(_about('x', -90) @ _about('z', 180), (0, -VENT_DEPTH / 2, VENT / 2))
    half, inner, face = VENT / 2, VENT / 2 - VENT_FLANGE, VENT_DEPTH
    for low, high in (((-half, inner, face - 0.012), (half, half, face)), ((-half, -half, face - 0.012), (half, -inner, face)),
                      ((-half, -inner, face - 0.012), (-inner, inner, face)), ((inner, -inner, face - 0.012), (half, inner, face))):  # the flange: four bars
        _box(made, atlas, low, high, {'*': 'frame', '-z': 'dark'}, turn=turn)
    _box(made, atlas, (-inner, -inner, 0.0), (inner, inner, face - 0.012), {'+x': 'duct', '-x': 'duct', '+y': 'duct', '-y': 'duct', '-z': 'duct'}, turn=turn)  # the duct's outside
    _face(made, atlas, 'dark', [turn(corner) for corner in ((-inner, -inner, 0.004), (inner, -inner, 0.004), (inner, inner, 0.004), (-inner, inner, 0.004))], turn((0, 0, 1), True))  # and the dark inside it
    pitch = 2 * inner / VENT_SLATS
    for index in range(VENT_SLATS):  # louvres, each a blade tilted to throw the air one way
        blade = _placed(_about('x', 38), (0, -inner + (index + 0.5) * pitch, face - 0.03))
        _box(made, atlas, (-inner, -0.032, -0.003), (inner, 0.032, 0.003), 'slat', turn=lambda point, direction=False, blade=blade: turn(blade(point, direction), direction))
    return made, atlas


# The ceiling fan: a canopy at the ceiling, a rod, a motor and four pitched blades on irons. It hangs from z = FAN_DROP.
FAN_DROP, FAN_BLADES, FAN_REACH = 0.5, 4, 0.66


def _fan(piece):
    made = _Mesh(); atlas = _Atlas([('blade', 512, 128, _wood((0.2, 0.12, 0.07), worn=0.4)), ('motor', 512, 128, _steel((0.3, 0.29, 0.28), rust=0.35, brushed=4)),
                                    ('iron', 256, 32, _steel((0.24, 0.23, 0.22), rust=0.3)), ('dark', 64, 64, _flat((0.05, 0.05, 0.05)))])
    _lathe(made, atlas, 'motor', (0, 0, 0), [(0.035, 0.06), (0.10, 0.075), (0.125, 0.11), (0.125, 0.17), (0.08, 0.2), (0.014, 0.2), (0.014, 0.44), (0.07, 0.46), (0.07, FAN_DROP)], 16)
    _disc(made, atlas, 'motor', (0, 0, 0.06), 0.035, 16, facing=-1)
    for index in range(FAN_BLADES):
        about = _about('z', 360 * index / FAN_BLADES + 20); arm = _placed(about @ _about('x', 12), (0, 0, 0.125))  # pitched about its own length, which runs out along +x
        _box(made, atlas, (0.10, -0.016, -0.004), (0.24, 0.016, 0.004), 'iron', turn=arm)
        inner, outer, x0, x1, thick = 0.05, 0.075, 0.2, FAN_REACH, 0.005  # a blade widens to its tip
        top = [(x0, -inner, thick), (x1, -outer, thick), (x1, outer, thick), (x0, inner, thick)]; under = [(x, y, -thick) for x, y, _ in top]
        made.quad([arm(p) for p in top], [atlas.uv('blade', s, t) for s, t in ((0, 1), (1, 1), (1, 0), (0, 0))], [arm((0, 0, 1), True)] * 4)
        made.quad([arm(p) for p in under], [atlas.uv('blade', s, t) for s, t in ((0, 1), (1, 1), (1, 0), (0, 0))], [arm((0, 0, -1), True)] * 4)
        for (a, b), normal in (((top[0], top[1]), (0, -1, 0)), ((top[1], top[2]), (1, 0, 0)), ((top[2], top[3]), (0, 1, 0)), ((top[3], top[0]), (-1, 0, 0))):  # its edges
            made.quad([arm((a[0], a[1], -thick)), arm((b[0], b[1], -thick)), arm(b), arm(a)], [atlas.uv('blade', s, t) for s, t in ((0, 0.06), (1, 0.06), (1, 0.0), (0, 0.0))], [arm(normal, True)] * 4)
    return made, atlas


# Tables. A cafe table is a top on a column over a base plate; the cocktail table stands at bar height on a trumpet
# foot, a ring of light under its top; the meeting table is a board on two slab legs and a stretcher.
TABLE, TABLE_TOP = 0.75, 0.04
MEETING = (2.4, 1.1)  # the meeting table's top


def _tables(piece):
    made = _Mesh()
    if piece == 'cafeSquare':
        atlas = _Atlas([('top', 512, 512, _steel((0.42, 0.43, 0.45), rust=0.55, brushed=60)), ('column', 512, 256, _steel(rust=0.4)), ('base', 256, 256, _steel((0.3, 0.3, 0.31), rust=0.7)),
                        ('edge', 1024, 40, _wood()), ('dark', 64, 64, _flat((0.04, 0.035, 0.03)))])
        half = 0.35; _box(made, atlas, (-half, -half, TABLE - TABLE_TOP), (half, half, TABLE), {'*': 'edge', '+z': 'top', '-z': 'dark'},
                          rects={name: (index / 4, 0, (index + 1) / 4, 1) for index, name in enumerate(('+y', '+x', '-y', '-x'))})
        _box(made, atlas, (-0.22, -0.22, 0.0), (0.22, 0.22, 0.025), {'*': 'base', '-z': None}, rects={name: (0, 0, 1, 0.06) for name in ('+y', '+x', '-y', '-x')})
        _lathe(made, atlas, 'column', (0, 0, 0), [(0.075, 0.025), (0.075, 0.04), (0.04, 0.06), (0.04, TABLE - TABLE_TOP - 0.03), (0.1, TABLE - TABLE_TOP - 0.01), (0.1, TABLE - TABLE_TOP)], 12)
    elif piece == 'cafeRound':
        atlas = _Atlas([('top', 512, 512, _steel((0.5, 0.48, 0.5), rust=0.6, brushed=8, round_=True)), ('column', 512, 320, _steel(rust=0.45)), ('edge', 1024, 40, _steel((0.45, 0.44, 0.45), rust=0.3)),
                        ('dark', 64, 64, _flat((0.05, 0.05, 0.05)))])
        radius = 0.4; _disc(made, atlas, 'top', (0, 0, TABLE), radius, 28); _disc(made, atlas, 'dark', (0, 0, TABLE - TABLE_TOP), radius, 28, facing=-1)
        _lathe(made, atlas, 'edge', (0, 0, 0), [(radius, TABLE - TABLE_TOP), (radius, TABLE)], 28)
        _lathe(made, atlas, 'column', (0, 0, 0), [(0.24, 0.0), (0.24, 0.02), (0.09, 0.05), (0.045, 0.08), (0.045, TABLE - TABLE_TOP - 0.04), (0.11, TABLE - TABLE_TOP - 0.01), (0.11, TABLE - TABLE_TOP)], 16)
    elif piece == 'cocktail':
        atlas = _Atlas([('top', 512, 512, _steel((0.52, 0.48, 0.56), rust=0.3, brushed=8, round_=True)), ('column', 512, 384, _steel((0.5, 0.46, 0.46), rust=0.4, brushed=4)),
                        ('edge', 1024, 40, _steel((0.5, 0.47, 0.52), rust=0.2)), ('glow', 1024, 24, _light()), ('dark', 64, 64, _flat((0.05, 0.04, 0.06)))])
        radius, high = 0.3, 1.1; _disc(made, atlas, 'top', (0, 0, high), radius, 28)
        _lathe(made, atlas, 'edge', (0, 0, 0), [(radius, high - TABLE_TOP), (radius, high)], 28)
        _lathe(made, atlas, 'dark', (0, 0, 0), [(radius - 0.025, high - TABLE_TOP), (radius, high - TABLE_TOP)], 28)
        _lathe(made, atlas, 'glow', (0, 0, 0), [(radius - 0.025, high - TABLE_TOP - 0.03), (radius - 0.025, high - TABLE_TOP)], 28)  # the ring of light, set back under the top's edge
        _lathe(made, atlas, 'dark', (0, 0, 0), [(0.15, high - TABLE_TOP - 0.03), (radius - 0.025, high - TABLE_TOP - 0.03)], 28)
        _lathe(made, atlas, 'column', (0, 0, 0), [(0.21, 0.0), (0.21, 0.02), (0.12, 0.05), (0.06, 0.16), (0.04, 0.45), (0.045, 0.75), (0.08, 0.95), (0.15, high - TABLE_TOP - 0.03)], 16)
    else:
        long, wide = MEETING; plates = [(u, 0.5, 0.045, 0.1) for u in (0.25, 0.5, 0.75)]
        atlas = _Atlas([('top', 1024, 470, _wood(plates=plates)), ('edge', 1024, 40, _wood()), ('leg', 512, 256, _steel((0.13, 0.13, 0.14), rust=0.2)), ('dark', 64, 64, _flat((0.06, 0.035, 0.02)))])
        _box(made, atlas, (-long / 2, -wide / 2, TABLE - 0.05), (long / 2, wide / 2, TABLE), {'*': 'edge', '+z': 'top', '-z': 'dark'},
             rects={'+y': (0, 0, 0.5, 1), '-y': (0.5, 0, 1, 1), '+x': (0, 0, 0.23, 1), '-x': (0.25, 0, 0.48, 1)})
        for x in (-0.8, 0.8):
            _box(made, atlas, (x - 0.05, -0.36, 0.04), (x + 0.05, 0.36, TABLE - 0.05), {'*': 'leg', '+z': None, '-z': None}, rects={'+y': (0, 0, 0.15, 1), '-y': (0.85, 0, 1, 1)})
            _box(made, atlas, (x - 0.09, -0.46, 0.0), (x + 0.09, 0.46, 0.04), {'*': 'leg', '-z': None}, rects={name: (0, 0.9, 1, 1) for name in ('+y', '-y', '+x', '-x')})
        _box(made, atlas, (-0.75, -0.025, 0.3), (0.75, 0.025, 0.42), {'*': 'leg', '+x': None, '-x': None}, rects={'+z': (0, 0, 1, 0.1), '-z': (0, 0, 1, 0.1)})
    return made, atlas


PIECES = {**{piece: _booth for piece in BOOTHS}, 'ventCeiling': _vent, 'ventWall': _vent, 'fan': _fan, 'cafeSquare': _tables, 'cafeRound': _tables, 'cocktail': _tables, 'meetingTable': _tables}


def _made(piece):
    require(piece in PIECES, 'A fitting is one of ' + ', '.join(PIECES) + ': ' + str(piece))
    return PIECES[piece](piece)


def mesh(piece):
    """(vertices, normals, uvs, faces) of a piece over the middle of its footprint, its foot (or, hung, its lowest point) on z = 0."""
    vertices, normals, uvs, faces = _made(piece)[0].arrays(); middle = _middle(vertices); middle[2] = vertices[:, 2].min()
    return vertices - middle, normals, uvs, faces


def maps(piece, seed=0):
    """{base_color, metallic, roughness, normal} of a piece. Every booth piece's are the same pictures."""
    return _made(piece)[1].maps(seed)


def lit(piece):
    """The game set's `lit` boxes of a piece: the cocktail table's ring of light, by its colour."""
    if piece != 'cocktail':
        return []
    return [{'part': 'ring of light under the top', 'box': [[-0.31, -0.31, 1.025], [0.31, 0.31, 1.065]], 'saturation': 0.5, 'value': 0.45}]


def blocks(piece):
    """The game set's `blocks` of a piece: a corner booth's two legs, so the floor in its crook is walked; None for the rest."""
    if piece != 'boothCorner':
        return None
    half = BOOTH_LEG / 2; leg = lambda low, high: [[round(x - half, 4), round(y - half, 4)] for x, y in ((low[0], low[1]), (high[0], low[1]), (high[0], high[1]), (low[0], high[1]))]
    return [leg((0.0, 0.0), (BOOTH_LEG, BOOTH_DEPTH)), leg((0.0, BOOTH_DEPTH), (BOOTH_DEPTH, BOOTH_LEG))]


def build(output, piece, seed=0):
    """Write a piece into the fresh folder `output`: model.glb, its maps as `texture_0_<map>.png` (`local.MAPS`) and
    fittings.json, which records its measures, its seed and each file's hash. Returns that record."""
    from PIL import Image
    require(isinstance(seed, int) and seed >= 0, 'A seed is a whole number from 0')
    vertices, normals, uvs, faces = mesh(piece); pictures = maps(piece, seed)
    with fresh(output) as folder:
        write_glb(folder / 'model.glb', vertices, normals, uvs, faces, generator='envkit fittings')
        for name, picture in pictures.items():
            require(name in local.MAPS, 'An unknown map: ' + name)
            Image.fromarray((picture * 255).round().astype(np.uint8)).save(folder / f'texture_0_{name}.png')
        low, high = vertices.min(0), vertices.max(0)
        record = {'schemaVersion': 1, 'kind': 'envkit-fittings', 'piece': piece, 'seed': seed, 'height': round(float(high[2]), 4),
                  'box': [[round(float(v), 4) for v in low], [round(float(v), 4) for v in high]], 'triangles': int(len(faces)), 'lit': lit(piece), 'blocks': blocks(piece),
                  'files': {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(folder.iterdir())}}
        (folder / 'fittings.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8')
    return record
