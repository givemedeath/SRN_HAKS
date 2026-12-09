"""Fittings built here, not generated: booth seating, a vent grille, a ceiling fan, tables and a gaming cabinet, written as model folders
(model.glb and its four maps) that a game set reads as it reads a Meshy download.

A survey of the props made on the shared ComfyUI (2026-12-08) found a few that code does better than a generator: seating
that has to join (the booth bench and its corner came out in two leathers on two bases, 12,000 triangles each), a grille
(ragged slats and a torn corner), a fan (15,000 triangles for four warped blades), and plain tables (a meeting table of
40,000 triangles with ten chairs fused to it). User, 2026-12-08: "procedurally generate all of these as well and show me
side by side comparisons", and of the first build, "polish them all up". Each is a few boxes, turned shapes and one
section carried along a line, painted from an atlas of patches (`_Atlas`), a patch to a material. The AR gaming cabinet
followed (user, 2026-12-08, of the generated one seen in the rebuilt bar: "looks like the AR game station needs a
rework too").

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

LEATHER, PALE, STEEL, RUST = (0.36, 0.03, 0.035), (0.55, 0.2, 0.17), (0.34, 0.34, 0.35), (0.36, 0.2, 0.13)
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

    def fit(self, name, wide, tall):
        """The part of a patch a face `wide` by `tall` shows unstretched: its whole width or its whole height, about its middle."""
        _, _, columns, rows = self.patches[name]; face, patch = wide / max(tall, 1e-9), columns / rows
        return (0.0, 0.5 - patch / face / 2, 1.0, 0.5 + patch / face / 2) if face > patch else (0.5 - face / patch / 2, 0.0, 0.5 + face / patch / 2, 1.0)

    def maps(self, seed=0):
        colour = np.zeros((SIZE, SIZE, 3)); metal = np.zeros((SIZE, SIZE)); rough = np.full((SIZE, SIZE), 0.8); height = np.zeros((SIZE, SIZE))
        for index, (name, (x, y, columns, rows)) in enumerate(self.patches.items()):
            made = self.painters[name](rows, columns, np.random.default_rng([seed, index])); at = (slice(y, y + rows), slice(x, x + columns))
            colour[at] = made['colour']; metal[at] = made.get('metal', 0.0); rough[at] = made.get('rough', 0.8); height[at] = made.get('bump', 0.0)
        return {'base_color': colour.clip(0, 1), 'metallic': metal.clip(0, 1), 'roughness': rough.clip(0, 1), 'normal': _relief(height) * 0.5 + 0.5}


# Painters: a material each.

def _grid(rows, columns):
    return (np.arange(columns) + 0.5)[None, :] / columns * np.ones((rows, 1)), (np.arange(rows) + 0.5)[:, None] / rows * np.ones((1, columns))


def _leather(*, channels=0, worn=0.25, piping=False, sat=False):
    """Channel-tufted leather: `channels` puffed strips to the patch's width, none for a plain hide. `piping` is a cord
    along its upper and lower edges; `sat` is a seat, rubbed pale in the middle of each cushion."""
    base, pale = np.array(LEATHER), np.array(PALE)

    def paint(rows, columns, rng):
        grain = lambda across, along=None: _noise(rows, columns, rng, across, along); u, v = _grid(rows, columns)
        face = base * (1 + 0.035 * grain(1.5) + 0.09 * grain(70) + 0.05 * grain(22))[..., None]; bump = 0.05 * grain(1.5); rough = np.full((rows, columns), 0.4)
        ridge = np.ones((rows, columns))
        if channels:
            ridge = np.abs(np.sin(np.pi * u * channels)); bump = bump + 1.5 * np.sqrt(ridge)
            face = face * (0.32 + 0.68 * _smooth(0.0, 0.28, ridge))[..., None] * (0.92 + 0.2 * ridge ** 3)[..., None]  # dark in the seams, a sheen down each puff
            rough = rough - 0.1 * ridge ** 3
        fold = (1 - _smooth(0.0, 0.07, np.abs(grain(5, 26)))) * _smooth(0.1, 1.3, grain(70))  # creases, where the hide has been sat into folds
        face = face * (1 - 0.35 * fold)[..., None]; bump = bump - 0.5 * fold
        rubbed = _smooth(1.2, 2.8, grain(40, 60) + 0.5 * grain(12) + (1.3 * ridge ** 2 * _smooth(0.15, 0.5, np.minimum(v, 1 - v)) if sat else 0.0))[..., None]
        face = face * (1 - worn * rubbed) + pale * worn * rubbed; rough = rough + 0.25 * rubbed[..., 0]
        scratch = (1 - _smooth(0.0, 0.03, np.abs(grain(2, 40) + 0.3 * grain(25)))) * _smooth(1.0, 2.0, grain(90))  # a few pale scores along it
        face = face * (1 - 0.5 * worn * scratch[..., None]) + pale * 0.5 * worn * scratch[..., None]
        face = face * (0.8 + 0.2 * _smooth(0.0, 0.1, np.minimum(v, 1 - v)))[..., None]  # shadow where it tucks in at its edges
        if piping:
            cord = np.exp(-((np.minimum(v, 1 - v) * rows - 5) / 2.2) ** 2); face = face * (1 - 0.6 * cord[..., None]) + base * 1.5 * 0.6 * cord[..., None]; bump = bump + 1.2 * cord
        return {'colour': face * _shade(bump, 0.3)[..., None], 'rough': rough.clip(0.2, 1), 'bump': bump}
    return paint


def _fittings(face, metal, rough, bump, u, v, rows, columns, grain, plates, screws):
    """Bright steel let into a surface: `plates` are (u, v, half width, half height) of a patch, cable grommets with a
    dark hole; `screws` are (u, v) of slotted heads, a sixth of the patch's rows across."""
    for pu, pv, wide, tall in plates:
        inside = 1 - np.hypot((u - pu) / wide, (v - pv) / tall); plate = _smooth(0.0, 0.06, inside); hole = _smooth(0.45, 0.55, inside); ring = plate - hole
        steel = np.array(STEEL) * 1.3 * (1 + 0.05 * grain(1.0, 60))[..., None] * (1 - 0.9 * hole[..., None]) * (0.8 + 0.4 * _smooth(0.0, 0.3, inside) - 0.3 * _smooth(0.3, 0.45, inside))[..., None]
        face = face * (1 - plate[..., None]) + steel * plate[..., None]
        metal = np.where(plate > 0.5, 0.9 * (1 - hole), metal); rough = np.where(plate > 0.5, 0.35 + 0.5 * hole, rough); bump = bump + 0.8 * ring - 1.5 * hole
    for pu, pv in screws:
        away = np.hypot((u - pu) * columns, (v - pv) * rows) / (rows / 6); head = _smooth(1.0, 0.85, away); slot = head * (np.abs((v - pv) * rows - (u - pu) * columns * 0.4) < rows / 40)
        steel = np.array(STEEL) * 1.25 * (1.15 - 0.4 * away.clip(0, 1))[..., None] * (1 - 0.75 * slot[..., None]); shadow = _smooth(1.5, 1.0, away) - head
        face = face * (1 - 0.45 * shadow[..., None]); face = face * (1 - head[..., None]) + steel * head[..., None]
        metal = np.where(head > 0.5, 0.9, metal); rough = np.where(head > 0.5, 0.4, rough); bump = bump + 1.5 * head - 1.5 * slot
    return face, metal, rough, bump


def _steel(base=STEEL, *, rust=0.5, brushed=120, plates=(), screws=(), round_=False, rings=0, tint=0.0, wash=None, spill=None, slots=None, dust=0.0):
    """Worn steel sheet, brushed along the patch and rusted in blotches. `round_` is a top seen from above: dull and
    rusted at its rim. `rings` are stains glasses left on it; `tint` is how far it is heat-blued and browned in
    patches; `wash` is (colour, strength) of a stain spread over part of it; `spill` is (colour, extent) of a light's
    glow down from its upper edge; `slots` is (v0, v1, count) of a row of vents cut in it; `dust` lies on its upper edge."""
    base, wear = np.array(base), np.array(RUST)

    def paint(rows, columns, rng):
        grain = lambda across, along=None: _noise(rows, columns, rng, across, along); u, v = _grid(rows, columns)
        scuff = _smooth(0.4, 2.0, grain(18, 30)); face = base * (1 + 0.04 * grain(1.0, brushed) + 0.05 * grain(30) + 0.08 * grain(110))[..., None] * (1 + 0.16 * scuff)[..., None]
        if tint:
            warm = grain(90)[..., None]; face = face * (1 + 0.14 * tint * warm * np.array([0.5, 0.05, -0.6]))
        if wash:
            spread = (wash[1] * _smooth(-0.2, 1.4, grain(150) + 0.3 * grain(30)))[..., None]; face = face * (1 - spread) + np.array(wash[0]) * (0.55 + 0.1 * grain(20))[..., None] * spread
        edge = np.clip(1 - np.hypot(2 * u - 1, 2 * v - 1), 0, 1) if round_ else np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) * 2
        blotch = 0.55 * grain(10, 14) + 1.15 * grain(55) + 0.3 * grain(3) + (1.3 * (1 - _smooth(0.0, 0.1, edge)) if round_ else 0.0)
        rusted = _smooth(1.7 - rust, 2.9 - rust, blotch); pitted = _smooth(0.5, 1.0, rusted) * (0.75 + 0.25 * grain(2))
        halo = (_smooth(1.0 - rust, 2.2 - rust, blotch) - rusted).clip(0, 1)[..., None]; face = face * (1 - 0.3 * halo) + wear * 0.3 * halo  # a brown bloom about each blotch
        face = face * (1 - 0.8 * rusted[..., None]) + wear * (1 + 0.25 * grain(5))[..., None] * 0.8 * rusted[..., None] * (1 - 0.35 * pitted[..., None])
        metal = 0.9 * (1 - rusted); rough = 0.38 + 0.15 * scuff + 0.45 * rusted; bump = 0.12 * grain(2, 40) + 0.4 * rusted * grain(3)
        for _ in range(rings):
            cu, cv, radius = rng.uniform(0.25, 0.75), rng.uniform(0.25, 0.75), rng.uniform(0.04, 0.055)
            mark = np.exp(-((np.hypot(u - cu, (v - cv) * rows / columns) - radius) / 0.005) ** 2) * (0.5 + 0.5 * _smooth(-1, 1, grain(20)))
            face = face * (1 - 0.2 * mark[..., None]); rough = rough + 0.25 * mark
        if slots:
            v0, v1, count = slots; cut = ((v > v0) & (v < v1) & (np.abs(np.sin(np.pi * u * count)) > 0.55)).astype(float)
            face = face * (1 - 0.92 * cut[..., None]); metal = metal * (1 - cut); rough = rough + 0.5 * cut; bump = bump - 2.0 * cut
        if dust:
            lying = (dust * _smooth(0.5, 0.0, v) * (0.6 + 0.4 * _smooth(-1, 1, grain(12))))[..., None]; face = face * (1 - lying) + np.array([0.3, 0.27, 0.23]) * lying; rough = rough + 0.4 * lying[..., 0]
        face, metal, rough, bump = _fittings(face, metal, rough, bump, u, v, rows, columns, grain, plates, screws)
        if spill:
            lit = (np.exp(-v / spill[1]) * 0.6)[..., None]; face = face * (1 - 0.5 * lit) + np.array(spill[0]) * lit
        return {'colour': face, 'metal': metal, 'rough': rough.clip(0, 1), 'bump': bump}
    return paint


def _wood(base=WOOD, *, boards=0, planks=0, plates=(), worn=0.25, rings=0):
    """Wood with its figure along the patch: `boards` upright planks to its width where it is boarded, `planks` boards
    laid along it where it is a top glued up of them. `plates` as `_steel`'s; `rings` are stains glasses left on it."""
    base = np.array(base)

    def paint(rows, columns, rng):
        grain = lambda across, along=None: _noise(rows, columns, rng, across, along); u, v = _grid(rows, columns)
        figure = (0.12 * grain(200, 2.5) + 0.05 * grain(40)) if boards else (0.11 * grain(2.5, 200) + 0.07 * np.sin(40 * v * rows / 256 + 2.5 * grain(40, 300)) + 0.05 * grain(50) + 0.04 * grain(1.2, 30))
        face = base * (1 + figure)[..., None]; bump = 0.2 * figure
        if boards:
            gap = np.abs(np.sin(np.pi * u * boards)); face = face * (0.35 + 0.65 * _smooth(0.0, 0.08, gap))[..., None]; bump = bump + _smooth(0.0, 0.08, gap)
        if planks:
            tone = rng.uniform(-0.14, 0.14, planks)[np.minimum((v * planks).astype(int), planks - 1)]; seam = _smooth(0.0, 0.035, np.abs(np.sin(np.pi * v * planks)))
            face = face * (1 + tone)[..., None] * (0.45 + 0.55 * seam)[..., None]; bump = bump + 0.6 * seam
        scuff = _smooth(1.2, 2.6, grain(12, 20) + 0.5 * grain(60))[..., None]; face = face * (1 - worn * scuff) + base * 1.9 * worn * scuff
        edge = np.minimum(np.minimum(u, 1 - u) * columns / rows, np.minimum(v, 1 - v)); face = face * (0.72 + 0.28 * _smooth(0.0, 0.06, edge))[..., None]  # darker and worn dull about its edge
        metal = np.zeros((rows, columns)); rough = 0.42 + 0.25 * scuff[..., 0]
        for _ in range(rings):
            cu, cv, radius = rng.uniform(0.1, 0.9), rng.uniform(0.2, 0.8), rng.uniform(0.014, 0.018)
            mark = np.exp(-((np.hypot(u - cu, (v - cv) * rows / columns) - radius) / 0.0018) ** 2) * (0.5 + 0.5 * _smooth(-1, 1, grain(20)))
            face = face * (1 - 0.35 * mark[..., None]) + base * 1.7 * 0.12 * mark[..., None]; rough = rough + 0.2 * mark
        face, metal, rough, bump = _fittings(face, metal, rough, bump, u, v, rows, columns, grain, plates, ())
        return {'colour': face * _shade(bump, 0.3)[..., None], 'metal': metal, 'rough': rough.clip(0, 1), 'bump': bump}
    return paint


def _flat(colour, *, rough=0.85, metal=0.0, mottle=0.08):
    colour = np.array(colour)
    return lambda rows, columns, rng: {'colour': colour * (1 + mottle * _noise(rows, columns, rng, 6))[..., None], 'rough': rough, 'metal': metal}


def _light(colour=GLOW):
    """A tube of light along the patch, in a dark channel."""
    colour = np.array(colour)

    def paint(rows, columns, rng):
        _, v = _grid(rows, columns); tube = (np.abs(v - 0.5) < 0.36)[..., None]
        return {'colour': np.where(tube, colour, colour * 0.3 * np.ones((rows, columns, 1))), 'rough': 0.4}
    return paint


# Shapes: each lays faces on a mesh, painted from an atlas's patches.

def _face(made, atlas, patch, corners, normal, rect=None):
    """A flat face over four corners given from its lower left round to its upper left, as seen from where `normal`
    points; `rect` is the part of the patch it shows (s0, t0, s1, t1), its lower edge at t1, or what fits it unstretched."""
    if rect is None:
        a, b, c, d = (np.asarray(corner, float) for corner in corners); rect = atlas.fit(patch, float(np.linalg.norm(b - a)), float(np.linalg.norm(d - a)))
    s0, t0, s1, t1 = rect
    made.quad(corners, [atlas.uv(patch, s0, t1), atlas.uv(patch, s1, t1), atlas.uv(patch, s1, t0), atlas.uv(patch, s0, t0)], [normal] * 4)


def _placed(matrix=None, offset=(0.0, 0.0, 0.0), then=None):
    """A turn about the origin and then a move: `turn(point)`, and `turn(normal, True)` for a direction. `then` is a
    placing done after it."""
    matrix = np.eye(3) if matrix is None else np.asarray(matrix, float); offset = np.asarray(offset, float)
    first = lambda point, direction=False: tuple(matrix @ np.asarray(point, float) + (0.0 if direction else offset))
    return first if then is None else (lambda point, direction=False: then(first(point, direction), direction))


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
            _face(made, atlas, which, [turn(corner) for corner in corners], turn(normal, True), rects.get(name))


def _lathe(made, atlas, patch, centre, rings, sides=16, *, rect=(0.0, 0.0, 1.0, 1.0), turn=None, flat=False):
    """A shape turned about an upright axis through `centre`: `rings` are (radius, height) from its foot to its top, the
    patch wrapped once round it with its lower edge at the foot. A ring pair at one height is a flat annulus, facing up
    where the rings narrow and down where they widen. `flat` is one of few sides that are flats, not a round."""
    turn = turn or _placed(); s0, t0, s1, t1 = rect; rings = [(float(r), float(z)) for r, z in rings]
    lengths = np.concatenate([[0.0], np.cumsum([np.hypot(r1 - r0, z1 - z0) for (r0, z0), (r1, z1) in zip(rings, rings[1:])])]); total = max(float(lengths[-1]), 1e-9)
    at = lambda angle, r, z: turn((centre[0] + r * np.cos(angle), centre[1] + r * np.sin(angle), centre[2] + z))
    slopes = [np.array([z1 - z0, -(r1 - r0)]) / max(np.hypot(z1 - z0, r1 - r0), 1e-12) for (r0, z0), (r1, z1) in zip(rings, rings[1:])]

    def slope(run, end):  # a ring's normal is its two runs' together where they meet at a soft angle, and each run's own at a sharp one
        other = run + (1 if end else -1)
        return slopes[run] + slopes[other] if 0 <= other < len(slopes) and slopes[run] @ slopes[other] > 0.7 else slopes[run]
    for index in range(sides):
        a0, a1 = 2 * np.pi * index / sides, 2 * np.pi * (index + 1) / sides; u0, u1 = s0 + (s1 - s0) * index / sides, s0 + (s1 - s0) * (index + 1) / sides
        for run, (((r0, z0), (r1, z1)), l0, l1) in enumerate(zip(zip(rings, rings[1:]), lengths, lengths[1:])):
            def facing(angle, end, run=run):
                out, up = slope(run, end); angle = (a0 + a1) / 2 if flat else angle
                return turn((out * np.cos(angle), out * np.sin(angle), up), True)
            v0, v1 = t1 - (t1 - t0) * l0 / total, t1 - (t1 - t0) * l1 / total
            made.quad([at(a0, r0, z0), at(a1, r0, z0), at(a1, r1, z1), at(a0, r1, z1)], [atlas.uv(patch, u0, v0), atlas.uv(patch, u1, v0), atlas.uv(patch, u1, v1), atlas.uv(patch, u0, v1)],
                      [facing(a0, 0), facing(a1, 0), facing(a1, 1), facing(a0, 1)])


def _disc(made, atlas, patch, centre, radius, sides=24, *, facing=1, turn=None):
    """A round flat face at `centre`, the patch laid flat over it as seen from above."""
    turn = turn or _placed(); cx, cy, cz = centre; paint = lambda x, y: atlas.uv(patch, 0.5 + 0.5 * x / radius, 0.5 - 0.5 * y / radius)
    for index in range(sides):
        (x0, y0), (x1, y1) = ((radius * np.cos(2 * np.pi * i / sides), radius * np.sin(2 * np.pi * i / sides)) for i in (index, index + 1))
        made.quad([turn((cx, cy, cz)), turn((cx + x0, cy + y0, cz)), turn((cx + x1, cy + y1, cz)), turn((cx, cy, cz))], [paint(0, 0), paint(x0, y0), paint(x1, y1), paint(0, 0)], [turn((0, 0, facing), True)] * 4)


def _arc(d, z, radius, start, stop, steps=4):
    return [(round(d + radius * float(np.cos(np.radians(angle))), 6), round(z + radius * float(np.sin(np.radians(angle))), 6)) for angle in np.linspace(start, stop, steps + 1)]


# The booth: one section carried along the wall. Each run of it is (patch, [(d, z)], (t at its first point, at its
# last)), d metres out from the wall, from the foot of its front over its top to the foot of its back: a kick plate, a
# seat cushion rolled over at its front, a raked back rolled over at its top, and a boarded rear.
BOOTH_DEPTH, BOOTH_HEIGHT, BOOTH_SEAT = 0.62, 1.1, 0.43
BOOTH_RUNS = [('kick', [(0.56, 0.0), (0.56, 0.10)], (1.0, 0.0)), ('dark', [(0.56, 0.10), (0.62, 0.10)], (0.0, 1.0)), ('front', [(0.62, 0.10), *_arc(0.57, 0.38, 0.05, 0, 90)], (1.0, 0.0)),
              ('seat', [(0.57, 0.43), (0.20, 0.41)], (1.0, 0.0)), ('back', [(0.20, 0.41), *_arc(0.075, 1.045, 0.055, 0, 90)], (1.0, 0.0)), ('cap', [(0.075, 1.10), (0.0, 1.10)], (1.0, 0.0)),
              ('rear', [(0.0, 1.10), (0.0, 0.0)], (0.0, 1.0))]
# The section in convex parts, for a piece's ends: the base, the cushion (its top carried on back under the back) and the back.
BOOTH_ENDS = [[(0.0, 0.0), (0.56, 0.0), (0.56, 0.10), (0.0, 0.10)], [(0.0, 0.10), *BOOTH_RUNS[2][1], (0.0, 0.43 - 0.57 * 0.02 / 0.37)], [(0.0, 0.41), *BOOTH_RUNS[4][1], (0.0, 1.10)]]
BOOTH_LEG = MODULE + BOOTH_DEPTH  # a corner's length along either wall: a module of seat beyond the other leg's front
BOOTHS = ('booth1', 'booth2', 'boothCorner')


def _booth_section():
    """[(d0, z0, (nd, nz), d1, z1, (nd, nz), patch, t0, t1)]: the section's faces, each end with the way it faces. A
    run's faces share a normal where they meet, so a roll is round; two runs meet at an edge."""
    faces = []
    for patch, points, (first, last) in BOOTH_RUNS:
        own = [np.array([z1 - z0, -(d1 - d0)]) / np.hypot(z1 - z0, d1 - d0) for (d0, z0), (d1, z1) in zip(points, points[1:])]
        lengths = np.concatenate([[0.0], np.cumsum([np.hypot(d1 - d0, z1 - z0) for (d0, z0), (d1, z1) in zip(points, points[1:])])]); total = float(lengths[-1])
        at = lambda index: own[max(index - 1, 0)] + own[min(index, len(own) - 1)]
        for index, ((d0, z0), (d1, z1)) in enumerate(zip(points, points[1:])):
            n0, n1 = at(index), at(index + 1)
            faces.append((d0, z0, tuple(n0 / np.linalg.norm(n0)), d1, z1, tuple(n1 / np.linalg.norm(n1)), patch, first + (last - first) * lengths[index] / total, first + (last - first) * lengths[index + 1] / total))
    return faces


def _booth_atlas():
    return _Atlas([('back', 1024, 280, _leather(channels=6, piping=True)), ('seat', 1024, 190, _leather(channels=2, worn=0.4, sat=True)), ('front', 1024, 150, _leather(piping=True)),
                   ('cap', 1024, 40, _leather(worn=0.35)), ('rear', 1024, 150, _wood(DARK_WOOD, boards=8)), ('kick', 1024, 40, _steel(rust=0.3, dust=0.3)),
                   ('side', 512, 174, _leather(worn=0.2)), ('dark', 64, 64, _flat((0.03, 0.03, 0.03)))])


def _booth_end(made, atlas, place, normal):
    """A piece's end: the section, flat, in plain leather. `place(d, z)` is a point of it."""
    paint = lambda d, z: atlas.uv('side', d / BOOTH_DEPTH, 1 - z / BOOTH_HEIGHT)
    for part in BOOTH_ENDS:
        for second, third in zip(part[1:], part[2:]):
            made.quad([place(*part[0]), place(*second), place(*third), place(*part[0])], [paint(*part[0]), paint(*second), paint(*third), paint(*part[0])], [normal] * 4)


def _booth(piece):
    made, atlas = _Mesh(), _booth_atlas()
    if piece == 'boothCorner':
        # Two legs along two walls (y = 0 and x = 0), mitred where they meet: a point d out from the wall runs from d
        # to the leg's end, so each run of the section meets its fellow on the diagonal. The maps are counted from each
        # leg's open end, where the next piece joins.
        for d0, z0, n0, d1, z1, n1, patch, t0, t1 in _booth_section():
            for place, facing in ((lambda along, d, z: (along, d, z), lambda n: (0.0, n[0], n[1])), (lambda along, d, z: (d, along, z), lambda n: (n[0], 0.0, n[1]))):
                # A module from the open end, then what is left of the leg, up to the mitre: (along at the face's first edge, at its second).
                for (a0, a1), (b0, b1), base in (((BOOTH_LEG, BOOTH_LEG), (BOOTH_LEG - MODULE, BOOTH_LEG - MODULE), BOOTH_LEG), ((BOOTH_LEG - MODULE, BOOTH_LEG - MODULE), (d0, d1), BOOTH_LEG - MODULE)):
                    made.quad([place(a0, d0, z0), place(b0, d0, z0), place(b1, d1, z1), place(a1, d1, z1)],
                              [atlas.uv(patch, base - a0, t0), atlas.uv(patch, base - b0, t0), atlas.uv(patch, base - b1, t1), atlas.uv(patch, base - a1, t1)], [facing(n0), facing(n0), facing(n1), facing(n1)])
        _booth_end(made, atlas, lambda d, z: (BOOTH_LEG, d, z), (1, 0, 0)); _booth_end(made, atlas, lambda d, z: (d, BOOTH_LEG, z), (0, 1, 0))
        return made, atlas
    modules = int(piece[len('booth'):])
    for module in range(modules):
        for d0, z0, n0, d1, z1, n1, patch, t0, t1 in _booth_section():
            made.quad([(module, d0, z0), (module + 1, d0, z0), (module + 1, d1, z1), (module, d1, z1)],
                      [atlas.uv(patch, 0, t0), atlas.uv(patch, 1, t0), atlas.uv(patch, 1, t1), atlas.uv(patch, 0, t1)], [(0.0, *n0), (0.0, *n0), (0.0, *n1), (0.0, *n1)])
    _booth_end(made, atlas, lambda d, z: (0.0, d, z), (-1, 0, 0)); _booth_end(made, atlas, lambda d, z: (float(modules), d, z), (1, 0, 0))
    return made, atlas


# The vent grille: a flanged frame, a screw at each corner, about a row of louvres over a dark duct, 0.6 m square.
# Built lying face up, and turned face down for a ceiling or face out for a wall.
VENT, VENT_FLANGE, VENT_DEPTH, VENT_SLATS = 0.6, 0.05, 0.07, 9


def _vent(piece):
    made = _Mesh(); atlas = _Atlas([('frame', 704, 64, _steel((0.42, 0.42, 0.41), rust=0.3, screws=[(0.036, 0.5)], dust=0.25)), ('slat', 512, 64, _steel((0.4, 0.4, 0.39), rust=0.2, dust=0.5)),
                                    ('lip', 512, 24, _steel((0.3, 0.3, 0.3), rust=0.2)), ('dark', 64, 64, _flat((0.012, 0.012, 0.012))), ('duct', 256, 64, _steel((0.22, 0.22, 0.22), rust=0.4))])
    # Its face is at z = VENT_DEPTH and its duct's back at 0, the room on +z; then it is turned to where it hangs.
    hung = _placed(_about('x', 180), (0, 0, VENT_DEPTH)) if piece == 'ventCeiling' else _placed(_about('x', -90) @ _about('z', 180), (0, -VENT_DEPTH / 2, VENT / 2))
    half, inner, face = VENT / 2, VENT / 2 - VENT_FLANGE, VENT_DEPTH
    for quarter in range(4):  # the flange: four bars, each from one corner to the next bar's side, its screw at the corner
        _box(made, atlas, (-half, inner, face - 0.012), (inner, half, face), {'*': 'frame', '-z': 'dark', '-y': 'lip'}, turn=_placed(_about('z', 90 * quarter), then=hung))
        _box(made, atlas, (-inner, inner - 0.012, face - 0.03), (inner - 0.012, inner, face - 0.004), {'-y': 'lip', '+z': 'lip'}, turn=_placed(_about('z', 90 * quarter), then=hung))  # a lip stepped down inside it
    _box(made, atlas, (-inner, -inner, 0.0), (inner, inner, face - 0.012), {'+x': 'duct', '-x': 'duct', '+y': 'duct', '-y': 'duct', '-z': 'duct'}, turn=hung)  # the duct's outside
    _face(made, atlas, 'dark', [hung(corner) for corner in ((-inner, -inner, 0.004), (inner, -inner, 0.004), (inner, inner, 0.004), (-inner, inner, 0.004))], hung((0, 0, 1), True))  # and the dark inside it
    reach = inner - 0.012; pitch = 2 * reach / VENT_SLATS
    for index in range(VENT_SLATS):  # louvres, each a blade tilted to throw the air one way
        _box(made, atlas, (-reach, -0.034, -0.003), (reach, 0.034, 0.003), 'slat', turn=_placed(_about('x', 38), (0, -reach + (index + 0.5) * pitch, face - 0.034), then=hung))
    _box(made, atlas, (-0.008, -reach, face - 0.05), (0.008, reach, face - 0.02), {'+x': 'lip', '-x': 'lip', '+z': 'lip'}, turn=hung)  # the bar the louvres are pinned to
    return made, atlas


# The ceiling fan: a canopy at the ceiling, a rod, a motor with a row of vents and a switch housing under it, and four
# pitched blades on irons, each widening to a rounded tip. It hangs from z = FAN_DROP.
FAN_DROP, FAN_BLADES, FAN_REACH = 0.5, 4, 0.66
FAN_BLADE = [(0.2, 0.045), (0.34, 0.058), (0.5, 0.07), (0.6, 0.072), (0.64, 0.056), (FAN_REACH, 0.028)]  # (out along it, its half width there)


def _fan(piece):
    made = _Mesh(); atlas = _Atlas([('blade', 640, 160, _steel((0.5, 0.49, 0.46), rust=0.45, brushed=160, tint=0.3)), ('under', 384, 96, _steel((0.42, 0.41, 0.39), rust=0.3)),
                                    ('motor', 640, 192, _steel((0.3, 0.29, 0.28), rust=0.4, brushed=3, slots=(0.42, 0.5, 28))), ('iron', 256, 40, _steel((0.2, 0.19, 0.18), rust=0.3, screws=[(0.2, 0.5), (0.8, 0.5)])),
                                    ('dark', 64, 64, _flat((0.05, 0.05, 0.05)))])
    _lathe(made, atlas, 'motor', (0, 0, 0), [(0.025, 0.0), (0.05, 0.012), (0.055, 0.05), (0.10, 0.062), (0.13, 0.095), (0.135, 0.13), (0.13, 0.165), (0.09, 0.2), (0.018, 0.206), (0.018, 0.44), (0.045, 0.45),
                                             (0.075, 0.47), (0.075, FAN_DROP)], 20)
    _disc(made, atlas, 'dark', (0, 0, 0.0), 0.025, 20, facing=-1)
    outline = [(x, -half) for x, half in FAN_BLADE] + [(x, half) for x, half in reversed(FAN_BLADE)]; x0, thick = FAN_BLADE[0][0], 0.004
    paint = lambda patch, x, y: atlas.uv(patch, (x - x0) / (FAN_REACH - x0), 0.5 - y / 0.16)
    for index in range(FAN_BLADES):
        arm = _placed(_about('z', 360 * index / FAN_BLADES + 20) @ _about('x', 12), (0, 0, 0.13))  # pitched about its own length, which runs out along +x
        _box(made, atlas, (0.09, -0.02, 0.004), (0.3, 0.02, 0.012), {'*': 'iron', '-z': None, '-x': None}, turn=arm)
        middle = (0.45, 0.0)
        for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1]):
            for z, facing, patch in ((thick, 1, 'blade'), (-thick, -1, 'under')):
                made.quad([arm((*middle, z)), arm((ax, ay, z)), arm((bx, by, z)), arm((*middle, z))], [paint(patch, *middle), paint(patch, ax, ay), paint(patch, bx, by), paint(patch, *middle)], [arm((0, 0, facing), True)] * 4)
            out = np.array([by - ay, -(bx - ax), 0.0]); out = out / np.linalg.norm(out)  # its edge, facing out of the outline
            made.quad([arm((ax, ay, -thick)), arm((bx, by, -thick)), arm((bx, by, thick)), arm((ax, ay, thick))], [atlas.uv('under', s, t) for s, t in ((0, 0.08), (1, 0.08), (1, 0.0), (0, 0.0))], [arm(out, True)] * 4)
    return made, atlas


# Tables. A cafe table is a top on a column over a base plate, and a booth's table a longer one on two; the cocktail table stands at bar height on a trumpet
# foot, a ring of light under its top; the meeting table is a board glued up of planks on two steel trestles.
TABLE = 0.75
MEETING = (2.4, 1.1)  # the meeting table's top
COCKTAIL = 0.36  # the cocktail table's top, its radius
BOOTH_TABLE = (1.4, 0.75)  # a booth's table, between two 2 m benches: a cafe table there was too small (user, 2026-12-08)


def _tables(piece):
    made = _Mesh()
    if piece == 'cafeSquare':
        atlas = _Atlas([('top', 512, 512, _steel((0.4, 0.41, 0.44), rust=0.65, brushed=60, rings=4, tint=0.5)), ('column', 512, 256, _steel(rust=0.45)), ('base', 256, 256, _steel((0.3, 0.3, 0.31), rust=0.8)),
                        ('edge', 1024, 40, _wood(worn=0.4)), ('skirt', 512, 24, _steel((0.3, 0.3, 0.31), rust=0.7)), ('dark', 64, 64, _flat((0.04, 0.035, 0.03)))])
        half, thick = 0.35, 0.055; quarters = {name: (index / 4, 0, (index + 1) / 4, 1) for index, name in enumerate(('+y', '+x', '-y', '-x'))}
        _box(made, atlas, (-half, -half, TABLE - thick), (half, half, TABLE), {'*': 'edge', '+z': 'top', '-z': 'dark'}, rects={**quarters, '+z': (0, 0, 1, 1)})
        square = _placed(_about('z', 45)); wide = 0.23 * np.sqrt(2)  # a plate of four flats, bevelled
        _lathe(made, atlas, 'skirt', (0, 0, 0), [(wide, 0.0), (wide, 0.014), (wide - 0.035, 0.03)], 4, turn=square, flat=True); _disc(made, atlas, 'base', (0, 0, 0.03), wide - 0.035, 4, turn=square)
        _lathe(made, atlas, 'column', (0, 0, 0), [(0.085, 0.03), (0.085, 0.045), (0.05, 0.075), (0.042, 0.1), (0.042, TABLE - thick - 0.1), (0.05, TABLE - thick - 0.05), (0.12, TABLE - thick - 0.012), (0.12, TABLE - thick)], 14)
    elif piece == 'boothTable':
        long, wide = BOOTH_TABLE; thick = 0.055
        atlas = _Atlas([('top', 1024, 548, _steel((0.4, 0.41, 0.44), rust=0.6, brushed=60, rings=7, tint=0.5)), ('edge', 1024, 40, _wood(worn=0.4)), ('column', 512, 256, _steel(rust=0.45)), ('base', 256, 256, _steel((0.3, 0.3, 0.31), rust=0.8)),
                        ('skirt', 512, 24, _steel((0.3, 0.3, 0.31), rust=0.7)), ('dark', 64, 64, _flat((0.04, 0.035, 0.03)))])
        _box(made, atlas, (-long / 2, -wide / 2, TABLE - thick), (long / 2, wide / 2, TABLE), {'*': 'edge', '+z': 'top', '-z': 'dark'},
             rects={'+y': (0, 0, 0.5, 1), '-y': (0.5, 0, 1, 1), '+x': (0, 0, 0.27, 1), '-x': (0.3, 0, 0.57, 1), '+z': (0, 0, 1, 1)})
        plate = 0.2 * np.sqrt(2)
        for x in (-0.4, 0.4):  # two columns, each on a bevelled plate of four flats
            square, stood = _placed(_about('z', 45), (x, 0, 0)), _placed(offset=(x, 0, 0))
            _lathe(made, atlas, 'skirt', (0, 0, 0), [(plate, 0.0), (plate, 0.014), (plate - 0.035, 0.03)], 4, turn=square, flat=True); _disc(made, atlas, 'base', (0, 0, 0.03), plate - 0.035, 4, turn=square)
            _lathe(made, atlas, 'column', (0, 0, 0), [(0.085, 0.03), (0.085, 0.045), (0.05, 0.075), (0.042, 0.1), (0.042, TABLE - thick - 0.1), (0.05, TABLE - thick - 0.05), (0.12, TABLE - thick - 0.012), (0.12, TABLE - thick)], 14, turn=stood)
    elif piece == 'cafeRound':
        atlas = _Atlas([('top', 512, 512, _steel((0.5, 0.47, 0.5), rust=0.75, brushed=8, round_=True, rings=3, tint=0.5)), ('column', 512, 320, _steel(rust=0.5)), ('edge', 1024, 40, _steel((0.47, 0.45, 0.46), rust=0.5)),
                        ('dark', 64, 64, _flat((0.05, 0.05, 0.05)))])
        radius, thick = 0.4, 0.04; _disc(made, atlas, 'top', (0, 0, TABLE), radius - 0.008, 32); _disc(made, atlas, 'dark', (0, 0, TABLE - thick), radius - 0.012, 32, facing=-1)
        _lathe(made, atlas, 'edge', (0, 0, 0), [(radius - 0.012, TABLE - thick), (radius, TABLE - thick + 0.01), (radius, TABLE - 0.008), (radius - 0.008, TABLE)], 32)  # a rolled edge
        _lathe(made, atlas, 'column', (0, 0, 0), [(0.25, 0.0), (0.25, 0.012), (0.22, 0.03), (0.1, 0.055), (0.055, 0.09), (0.043, 0.13), (0.043, TABLE - thick - 0.1), (0.055, TABLE - thick - 0.05),
                                                  (0.13, TABLE - thick - 0.012), (0.13, TABLE - thick)], 18)
    elif piece == 'cocktail':
        atlas = _Atlas([('top', 512, 512, _steel((0.5, 0.47, 0.53), rust=0.45, brushed=8, round_=True, rings=3, tint=0.3, wash=(GLOW, 0.4))),
                        ('column', 512, 384, _steel((0.5, 0.45, 0.45), rust=0.5, brushed=4, tint=0.4, spill=(GLOW, 0.09))), ('edge', 1024, 40, _steel((0.5, 0.47, 0.52), rust=0.3)), ('glow', 1024, 24, _light()),
                        ('under', 256, 64, _flat((0.16, 0.08, 0.3), mottle=0.15)), ('dark', 64, 64, _flat((0.05, 0.04, 0.06)))])
        radius, high = COCKTAIL, 1.1; low = high - 0.045; _disc(made, atlas, 'top', (0, 0, high), radius - 0.008, 32)
        _lathe(made, atlas, 'edge', (0, 0, 0), [(radius - 0.012, low), (radius, low + 0.01), (radius, high - 0.008), (radius - 0.008, high)], 32)
        _lathe(made, atlas, 'dark', (0, 0, 0), [(radius - 0.03, low), (radius - 0.012, low)], 32)
        _lathe(made, atlas, 'glow', (0, 0, 0), [(radius - 0.03, low - 0.03), (radius - 0.03, low)], 32)  # the ring of light, set back under the top's edge
        _lathe(made, atlas, 'under', (0, 0, 0), [(0.19, low - 0.03), (radius - 0.03, low - 0.03)], 32)  # the plate it is let into, in its light
        _lathe(made, atlas, 'column', (0, 0, 0), [(0.26, 0.0), (0.26, 0.014), (0.22, 0.035), (0.13, 0.07), (0.08, 0.18), (0.058, 0.42), (0.058, 0.7), (0.075, 0.86), (0.12, 0.97), (0.19, low - 0.03)], 20)
    else:
        long, wide = MEETING; thick = 0.05; plates = [(u, 0.5, 0.04, 0.09) for u in (0.25, 0.5, 0.75)]
        atlas = _Atlas([('top', 1024, 470, _wood(planks=5, plates=plates, rings=7)), ('edge', 1024, 40, _wood((0.24, 0.11, 0.05))), ('leg', 512, 96, _steel((0.075, 0.075, 0.085), rust=0.25, brushed=200)),
                        ('foot', 512, 48, _steel((0.075, 0.075, 0.085), rust=0.45, dust=0.4)), ('dark', 64, 64, _flat((0.06, 0.035, 0.02)))])
        _box(made, atlas, (-long / 2, -wide / 2, TABLE - thick), (long / 2, wide / 2, TABLE), {'*': 'edge', '+z': 'top', '-z': 'dark'},
             rects={'+y': (0, 0, 0.5, 1), '-y': (0.5, 0, 1, 1), '+x': (0, 0, 0.23, 1), '-x': (0.25, 0, 0.48, 1), '+z': (0, 0, 1, 1)})
        for x in (-0.85, 0.85):  # a trestle: a foot, two posts and a rail under the top
            _box(made, atlas, (x - 0.045, -0.46, 0.0), (x + 0.045, 0.46, 0.05), {'*': 'foot', '-z': None})
            _box(made, atlas, (x - 0.045, -0.42, TABLE - thick - 0.05), (x + 0.045, 0.42, TABLE - thick), {'*': 'leg', '+z': None})
            for y in (-0.3, 0.3):
                _box(made, atlas, (x - 0.035, y - 0.035, 0.05), (x + 0.035, y + 0.035, TABLE - thick - 0.05), {'*': 'leg', '+z': None, '-z': None})
        _box(made, atlas, (-0.815, -0.03, 0.2), (0.815, 0.03, 0.28), {'*': 'leg', '+x': None, '-x': None})  # the stretcher between them, on two more posts' worth of rail
        for x in (-0.85, 0.85):
            _box(made, atlas, (x - 0.035, -0.265, 0.2), (x + 0.035, 0.265, 0.28), {'*': 'leg', '+y': None, '-y': None})
    return made, atlas


# The AR gaming cabinet: an upright arcade cabinet between two side panels cut to one outline, their edges trimmed with
# a tube of light where they face the player; a screen lettered AR, a lit marquee over it and a control deck.
ARCADE = (0.72, 0.75, 1.75)  # wide, deep, high
ARCADE_PANEL = 0.03  # a side panel's thickness
ARCADE_STICK = (0.62, 0.5)  # the stick's plate on the deck's picture: along it and down it, in the picture's heights
# The outline from the foot of the front up, over and down the back: (y, z, the patch of the face that leaves the point, its edge lit).
ARCADE_LINE = [(0.22, 0.0, 'door', True), (0.22, 0.78, 'dark', True), (0.375, 0.86, 'lip', True), (0.375, 0.92, 'deck', True), (0.16, 1.02, 'screen', True), (0.06, 1.5, 'dark', True),
               (0.2, 1.56, 'marquee', True), (0.2, 1.75, 'body', False), (-0.3, 1.75, 'body', False), (-0.375, 1.6, 'body', False), (-0.375, 0.0, None, False)]
# The outline in convex parts, for the side panels.
ARCADE_PARTS = [[(-0.375, 0.0), (0.22, 0.0), (0.22, 0.78), (-0.375, 0.78)], [(-0.375, 0.78), (0.22, 0.78), (0.375, 0.86), (0.375, 0.92), (0.16, 1.02), (-0.375, 1.02)],
                [(-0.375, 1.02), (0.16, 1.02), (0.06, 1.5), (-0.375, 1.5)], [(-0.375, 1.5), (0.06, 1.5), (0.2, 1.56), (0.2, 1.75), (-0.3, 1.75), (-0.375, 1.6)]]
AR_STROKES = [((0.2, 0.8), (0.34, 0.2)), ((0.34, 0.2), (0.48, 0.8)), ((0.25, 0.58), (0.43, 0.58)),  # A
              ((0.58, 0.8), (0.58, 0.2)), ((0.58, 0.2), (0.72, 0.22)), ((0.72, 0.22), (0.78, 0.34)), ((0.78, 0.34), (0.72, 0.47)), ((0.72, 0.47), (0.58, 0.5)), ((0.66, 0.5), (0.8, 0.8))]  # R


def _strokes(u, v, strokes, wide, tall):
    """How far each pixel lies from the nearest of some strokes, in the patch's heights: u and v are 0-1 along and down it."""
    x, y = u * wide / tall, v; far = np.full(u.shape, 9.0)
    for (ax, ay), (bx, by) in strokes:
        ax, bx = ax * wide / tall, bx * wide / tall; along = (((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)).clip(0, 1)
        far = np.minimum(far, np.hypot(x - ax - along * (bx - ax), y - ay - along * (by - ay)))
    return far


def _screen():
    """The cabinet's screen: AR in tubes of light on a dark violet field with scan lines, in a lit frame."""
    def paint(rows, columns, rng):
        u, v = _grid(rows, columns); far = _strokes(u, v, AR_STROKES, columns, rows); edge = np.minimum(np.minimum(u, 1 - u) * columns / rows, np.minimum(v, 1 - v))
        field = np.array([0.1, 0.03, 0.22]) * (0.75 + 0.25 * np.sin(v * rows * np.pi / 2) ** 2 + 0.2 * _noise(rows, columns, rng, 40))[..., None] * (0.55 + 0.9 * np.exp(-((u - 0.5) ** 2 + (v - 0.5) ** 2) / 0.12))[..., None]
        tube = np.exp(-(far / 0.022) ** 2)[..., None]; halo = np.exp(-(far / 0.09) ** 2)[..., None]
        colour = field + halo * np.array([0.45, 0.2, 0.9]) * 0.7 + tube * np.array([0.9, 0.82, 1.0])
        frame = ((edge > 0.025) & (edge < 0.055))[..., None]; colour = np.where(frame, np.array([0.85, 0.3, 1.0]), colour); colour = np.where((edge <= 0.025)[..., None], np.array([0.03, 0.03, 0.04]), colour)
        return {'colour': colour, 'rough': np.where(edge <= 0.025, 0.6, 0.12), 'bump': np.where(edge <= 0.025, 0.4, 0.0)}
    return paint


def _marquee():
    """The band over the screen: a lit violet panel, three bars of brighter light across it."""
    def paint(rows, columns, rng):
        u, v = _grid(rows, columns); edge = np.minimum(np.minimum(u, 1 - u) * columns / rows, np.minimum(v, 1 - v)); panel = np.array([0.42, 0.16, 0.85]) * (0.8 + 0.2 * np.cos((u - 0.5) * np.pi))[..., None]
        bars = (np.abs(v - 0.5) < 0.16) & (np.abs(((u - 0.14) * 3 / 0.72) % 1 - 0.5) < 0.38) & (u > 0.14) & (u < 0.86)
        colour = np.where(bars[..., None], np.array([0.95, 0.85, 1.0]), panel); colour = np.where((edge < 0.08)[..., None], np.array([0.03, 0.03, 0.04]), colour)
        return {'colour': colour, 'rough': np.where(edge < 0.08, 0.6, 0.15), 'bump': np.where(edge < 0.08, 0.4, 0.0)}
    return paint


def _cabinet(*, door=False, deck=False, stripes=False):
    """The cabinet's black laminate, scuffed along its edges: with a coin door let into it, with the deck's buttons and
    its stick's plate painted on, or with two violet stripes across a side."""
    def paint(rows, columns, rng):
        u, v = _grid(rows, columns); wide = columns / rows; edge = np.minimum(np.minimum(u, 1 - u) * wide, np.minimum(v, 1 - v))
        scuff = (0.5 + 0.5 * _noise(rows, columns, rng, 12, 30)).clip(0, 1) * np.exp(-edge / 0.05) + 0.25 * (_noise(rows, columns, rng, 3) > 1.9)
        colour = np.array([0.045, 0.04, 0.06]) * (1 + 0.25 * _noise(rows, columns, rng, 24))[..., None] + scuff[..., None] * np.array([0.07, 0.065, 0.075])
        metal = np.zeros((rows, columns)); rough = 0.55 + 0.3 * scuff; bump = -0.1 * scuff
        if stripes:
            band = v + 0.55 * (u - 0.5); lines = (np.abs(band - 0.42) < 0.035) | (np.abs(band - 0.52) < 0.012)
            colour = np.where(lines[..., None], np.array([0.3, 0.1, 0.5]) * (0.7 + 0.3 * (1 - scuff))[..., None], colour)
        if door:
            x, y = (u - 0.5) * wide, v - 0.56; inside = (np.abs(x) < 0.2) & (np.abs(y) < 0.24); rim = inside & ~((np.abs(x) < 0.18) & (np.abs(y) < 0.22))
            plate = np.array(STEEL) * 0.55 * (1 + 0.12 * _noise(rows, columns, rng, 2, 60))[..., None]; colour = np.where(inside[..., None], plate, colour); metal = np.where(inside, 0.85, metal); rough = np.where(inside, 0.45, rough)
            slots = (np.abs(np.abs(x) - 0.08) < 0.035) & (np.abs(y + 0.1) < 0.045); colour = np.where(slots[..., None], np.array([0.3, 0.07, 0.03]), colour); metal = np.where(slots, 0.0, metal)
            lock = np.hypot(x, y - 0.12) < 0.022; colour = np.where(lock[..., None], np.array(STEEL) * 1.3, colour); bump = np.where(rim | lock, 0.8, np.where(slots, -0.6, bump))
            band = np.abs(v - 0.1) < 0.018; colour = np.where(band[..., None], np.array([0.3, 0.1, 0.5]), colour)
        if deck:
            x, y = u * wide, v; colour = colour + np.array([0.05, 0.02, 0.1]) * np.exp(-v / 0.5)[..., None]  # the screen's light on it
            for index, (bx, by) in enumerate([(1.45 + 0.3 * column + 0.08 * row, 0.34 + 0.34 * row) for row in range(2) for column in range(3)]):
                far = np.hypot(x - bx, y - by); cap = far < 0.095; ring = (far < 0.125) & ~cap
                colour = np.where(cap[..., None], np.array([(0.5, 0.18, 0.75), (0.75, 0.75, 0.8), (0.12, 0.5, 0.6)][index % 3]) * 0.7, np.where(ring[..., None], np.array([0.02, 0.02, 0.02]), colour))
                bump = np.where(cap, 1.0, np.where(ring, -0.5, bump)); rough = np.where(cap, 0.3, rough)
            far = np.hypot(x - ARCADE_STICK[0], y - ARCADE_STICK[1]); plate = far < 0.3; colour = np.where(plate[..., None], np.array(STEEL) * 0.5, colour); metal = np.where(plate, 0.8, metal); rough = np.where(plate, 0.4, rough); bump = np.where(plate, 0.4, bump)
        return {'colour': colour, 'metal': metal, 'rough': rough, 'bump': bump}
    return paint


def _arcade(piece):
    made = _Mesh(); wide, deep, high = ARCADE; out = wide / 2; inner = out - ARCADE_PANEL
    atlas = _Atlas([('side', 220, 512, _cabinet(stripes=True)), ('door', 420, 512, _cabinet(door=True)), ('screen', 384, 288, _screen()), ('deck', 512, 184, _cabinet(deck=True)), ('marquee', 384, 112, _marquee()),
                    ('body', 128, 128, _cabinet()), ('glow', 512, 24, _light((0.75, 0.3, 1.0))), ('lip', 256, 24, _light((0.75, 0.3, 1.0))), ('edge', 64, 64, _flat((0.03, 0.03, 0.035), rough=0.5)),
                    ('dark', 64, 64, _flat((0.02, 0.02, 0.025))), ('stick', 64, 64, _flat((0.5, 0.1, 0.12), rough=0.3)), ('shaft', 64, 64, _steel(rust=0.1))])
    for (y0, z0, patch, lit_), (y1, z1, _, _) in zip(ARCADE_LINE, ARCADE_LINE[1:]):
        normal = np.array([0.0, z1 - z0, -(y1 - y0)]); normal = normal / np.linalg.norm(normal)
        _face(made, atlas, patch, [(inner, y0, z0), (-inner, y0, z0), (-inner, y1, z1), (inner, y1, z1)], normal, (0, 0, 1, 1))
        for near, far in ((out, inner), (-inner, -out)):  # a side panel's edge: its length along the patch, a tube of light where it faces the player
            _face(made, atlas, 'glow' if lit_ else 'edge', [(near, y1, z1), (near, y0, z0), (far, y0, z0), (far, y1, z1)], normal, (0, 0, 1, 1))
    for part in ARCADE_PARTS:
        for x in (out, -out):
            point = lambda y, z: (x, y, z); paint = lambda y, z: atlas.uv('side', (0.375 - y if x > 0 else y + 0.375) / deep, 1 - z / high)
            for second, third in zip(part[1:], part[2:]):
                made.quad([point(*part[0]), point(*second), point(*third), point(*part[0])], [paint(*part[0]), paint(*second), paint(*third), paint(*part[0])], [(np.sign(x), 0, 0)] * 4)
    # The stick, upright through the plate painted on the deck: the deck's picture runs from the player's left (+x) and down to its front edge.
    columns, rows = atlas.patches['deck'][2:]; x = inner - ARCADE_STICK[0] * rows / columns * 2 * inner; y = 0.16 + ARCADE_STICK[1] * 0.215; foot = 0.92 + (0.375 - y) / 0.215 * 0.1 - 0.012
    _lathe(made, atlas, 'shaft', (x, y, 0), [(0.011, foot), (0.011, foot + 0.085)], 8); _lathe(made, atlas, 'stick', (x, y, 0), [(0.011, foot + 0.085), (0.03, foot + 0.098), (0.034, foot + 0.12), (0.024, foot + 0.142)], 10)
    _disc(made, atlas, 'stick', (x, y, foot + 0.142), 0.024, 10)
    return made, atlas


PIECES = {**{piece: _booth for piece in BOOTHS}, 'ventCeiling': _vent, 'ventWall': _vent, 'fan': _fan, 'cafeSquare': _tables, 'cafeRound': _tables, 'cocktail': _tables, 'meetingTable': _tables, 'boothTable': _tables, 'arcade': _arcade}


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
    """The game set's `lit` boxes of a piece: the cocktail table's ring of light and the cabinet's screen, marquee and
    trim, by their colour."""
    if piece == 'arcade':
        return [{'part': 'screen, marquee and edge trim', 'box': [[-ARCADE[0] / 2 - 0.01, 0.0, 0.0], [ARCADE[0] / 2 + 0.01, ARCADE[1] / 2 + 0.01, ARCADE[2] + 0.01]], 'saturation': 0.5, 'value': 0.6}]
    if piece != 'cocktail':
        return []
    reach = COCKTAIL + 0.01
    return [{'part': 'ring of light under the top', 'box': [[-reach, -reach, 1.022], [reach, reach, 1.058]], 'saturation': 0.5, 'value': 0.6}]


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
