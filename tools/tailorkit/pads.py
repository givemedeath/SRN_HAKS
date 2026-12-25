"""Shoulder pads (user, 2026-12-23: "we are missing the shoulder pads"): the plates on the gangers' sheets, each a
piece of its own on the shoulder slot (user decision 2026-11-12: a pad is an item of its own, never cut from the
outfit), built, not generated. A design names them as its `shoulders` (`design`, kind `pads`); the `pads` command
builds them after the outfit, over its finished parts, and over its jacket where it has one.

A pad is rigid on the shoulder's bone, which rides the upper arm: a cap over the shoulder's top and the head of the arm,
one or two plates under it down the outside of the arm, each lapped under the one above, and a strap round the arm
that holds them (left off over a jacket: the pads are sewn to it). Each is laid over what is worn there, read from
outside (`_reach`), evened to a plate's own smooth shape and never under what it covers (`_enveloped`). The cap is
read about a point a set depth under the shoulder's corner and the plates round the arm's own middle line, not about
the shoulder's joint: the Human male's joint lies 11 cm inside his shoulder and against the arm's inner side, the
Human female's 4 cm, and read about it his cap came out twice hers and up his collar (2026-12-23). By its
`style`: `piped` (the Aurora Angels'), smooth steel plates edged in a cord and riveted; `spiked` (the Godz'), riveted
steel plates bound in hide, with steel spikes and daubs of the gang's colour; `fringed` (the Ghost Riders'), one plate under the cap,
stitched and set with conchos, a leather fringe hung from its lower edge.

Channels on a shoulder part: the plates in the second metal (steel; a spiked or fringed pad's bound in the first
leather along its edges, a piped pad's edged in its cord); the strap and the fringe in the second leather; the piping, the daubs and the conchos'
stones in the second cloth; rivets, conchos and spikes in the first metal. A pad lifts with the
arm and passes through the collar and the neck as the stock ones do: accessories may clip what moves past them
(user, 2026-11-27)."""

import json
import re
from pathlib import Path

import numpy as np

from tools.armorkit import brassard, export, lanyard, measure, registry, seams, texture
from tools.armorkit.registry import require
from .tailor import ACCESSORY_BUDGET, ROUGH, STITCHED, WEATHER, _smooth, _stitches, _unit, joined, outline, relief, texels, weathered, write_part

ROLES = ('cap', 'lame', 'strap', 'spike', 'fringe')  # appended only
STYLES = {'piped': {'lames': 2, 'spikes': False, 'fringe': False}, 'spiked': {'lames': 2, 'spikes': True, 'fringe': False},
          'fringed': {'lames': 1, 'spikes': False, 'fringe': True}}
TOKENS = {'l': 'shol', 'r': 'shor'}
FIELDS = ('rim', 'run', 'face', 'top', 'tip', 'strand')  # per point, read per texel by `paint`: metres from its piece's edge and along it; 1 on a
# piece's outside; metres below its piece's upper edge; 0 at a spike's foot to 1 at its point; a fringe's strand, counted from 1
ARM = 0.305  # metres: the Human male's upper arm. The plates down the arm are sized by the wearer's against it
SCALE = (0.85, 1.0)
HALF = 0.201  # metres from the middle of the Human male's shoulders to a joint: the cap is sized by the wearer's against it
SIZE = (0.7, 1.0)
CORNER = (np.radians(45), 0.068, (0.02, 0.10))  # the cap's middle: under the shoulder's corner, read up and out at this angle from the arm's middle line;
# metres in from what is worn there (the cap's own radius, by `SIZE`); metres down the arm between which the arm's middle is read (`brassard.centred`)
CAP = ((np.radians(125), np.radians(-27)), np.radians(72), (11, 13), (0.006, 0.016), 0.005)  # the cap, read about its middle: from over the
# shoulder's top toward the neck (straight out from the body is 0, up a quarter turn) to down the arm's outside; either way fore and aft; its rows and
# columns; metres its inside stands off what is worn at its upper edge and at its lower, flared; its thickness
LAMES = (((0.014, 0.074), np.radians(66), (0.001, 0.010)), ((0.060, 0.126), np.radians(60), (0.001, 0.009)))  # each plate under it: metres down the arm from
# the cap's middle, its upper edge and its lower; either way round the arm from straight out; its inside off what is worn at its upper edge, lapped under
# the piece above, and at its lower. Sized up from a radius of 5.5 cm and plates to 10 cm down the arm (user, 2026-12-23, of the Godz' beside their
# sheet: "make them bigger and more steel-coloured like the sheet")
ROUND = 0.78  # how far the cap's upper and lower edges are drawn in fore and aft: 0 leaves its four corners standing, wings on the shoulder
LAME_GRID, LAME_THICK, LAME_CORNER = (5, 13), 0.004, 0.020  # its rows and columns, its thickness, and metres its lower corners are cut round
EVEN = 10  # rounds a plate's shape is evened (`_enveloped`)
FINE = 3  # how many times as finely as its own grid what is worn under a plate is read (`_pooled`)
FAR = 0.6  # metres out a reading starts from
MOST = 1.7  # of the cap's radius from its middle (of a plate's own median, from the arm's line): what lies past it is something else, a collar or a hood
STRAP = (0.092, 0.024, 0.0025, 0.002, 28, np.radians(10))  # the strap round the arm: metres down it from the joint, its width, thickness, how far off the sleeve,
# its points round, and how far under the plate's edges its ends run
SPIKES = (((0.30, 0.5), (0.52, 0.18), (0.52, 0.82), (0.78, 0.34), (0.78, 0.66)), 0.055, 0.012, 8)  # where each stands on the cap, down its rows and across its columns; its
# height, its foot's radius, its sides
STUDS = (((0.55, 0.2), (0.55, 0.5), (0.55, 0.8)), 0.030, 0.009)  # and the two short ones on the plate under it
FRINGE = (18, 0.0055, (0.060, 0.100), 0.0012, 4)  # the fringe: its strands, a strand's half width, the shortest and the longest, its thickness, its rows
INSIDE = 0.002  # metres what is worn may come through a plate
TEXELS = 512
LEATHER, INNER, STRAP_SHADE = 104.0, 52.0, 84.0


class Pieces:
    """The pad's mesh as it is put together: points with their `FIELDS`, faces and each face's role; every piece a
    closed surface wound out (`close`)."""

    def __init__(self):
        self.v, self.f, self.role, self.fields = [], [], [], {name: [] for name in FIELDS}
        self.count = 0

    def add(self, points, **fields):
        points = np.asarray(points, float).reshape(-1, 3)
        unknown = set(fields) - set(FIELDS)
        require(not unknown, f'A pad\'s points carry {", ".join(FIELDS)}: not {", ".join(sorted(unknown))}')
        for name in FIELDS:
            self.fields[name].append(np.broadcast_to(np.asarray(fields.get(name, 0.0), float).reshape(-1), (len(points),)).copy())
        self.v.append(points)
        self.count += len(points)
        return self.count - len(points) + np.arange(len(points))

    def close(self, faces, role):
        """Add a closed piece's faces, wound alike, turned to face out of it."""
        faces = np.asarray(faces, int).reshape(-1, 3)
        v = np.concatenate(self.v)
        a, b, c = (v[faces[:, k]] - v[np.unique(faces)].mean(axis=0) for k in range(3))
        if np.einsum('ij,ij->i', a, np.cross(b, c)).sum() < 0:
            faces = faces[:, ::-1]
        self.f.append(faces)
        self.role += [ROLES.index(role)] * len(faces)

    def mesh(self):
        return np.concatenate(self.v), np.concatenate(self.f), np.asarray(self.role, int), {name: np.concatenate(values) for name, values in self.fields.items()}


def _reach(origins, ways, worn, far=FAR):
    """Metres from each origin out along its way to the outermost of what is worn there within `far`; NaN where nothing is."""
    distance, _ = lanyard.hits(np.asarray(origins, float) + far * np.asarray(ways, float), -np.asarray(ways, float), *worn)
    return far - distance


def _pooled(need, fine=FINE):
    """`need`, read `fine` times as finely as a plate's own grid, at the plate's points: each the most of the readings
    round it, out to its neighbours, so no fold between two of its points stands through it."""
    from scipy.ndimage import maximum_filter
    return maximum_filter(np.where(np.isfinite(need), need, -np.inf), size=2 * fine - 1, mode='nearest')[::fine, ::fine]


def _enveloped(need, rounds=EVEN):
    """A plate's shape over `need` ((rows, columns), metres out): evened as one smooth sheet and never under it, so a
    plate does not follow a sleeve's folds; a reading that met nothing takes its neighbours'."""
    need = np.array(need, float)
    require(np.isfinite(need).any(), 'Nothing is worn where a shoulder pad goes')
    need = np.where(np.isfinite(need), need, np.median(need[np.isfinite(need)]))
    shape = need.copy()
    for _ in range(rounds):
        padded = np.pad(shape, 1, mode='edge')
        shape = np.maximum((padded[:-2, 1:-1] + padded[2:, 1:-1] + padded[1:-1, :-2] + padded[1:-1, 2:] + 4 * shape) / 8, need)
    return shape


def _along(grid, axis):
    """Metres along each line of a grid of points from its first point, and each line's length."""
    step = np.linalg.norm(np.diff(grid, axis=axis), axis=2)
    run = np.concatenate([np.zeros_like(np.take(step, [0], axis=axis)), np.cumsum(step, axis=axis)], axis=axis)
    return run, np.take(run, [-1], axis=axis)


def _plate(build, outer, ways, thick, role, strand=0.0):
    """Add a plate: `outer` ((rows, columns, 3)) its outside, its inside `thick` in along `ways`, closed round its
    edges. Each point carries how far it lies from the plate's edge and along it, and below its upper edge (row 0)."""
    rows, columns = outer.shape[:2]
    down, tall = _along(outer, 0)
    across, wide = _along(outer, 1)
    edges = np.stack([down, tall - down, across, wide - across])
    rim = edges.min(axis=0)
    run = np.where(edges.argmin(axis=0) < 2, across, down)
    numbered = []
    for points, face in ((outer, 1.0), (outer - thick * ways, 0.0)):
        numbered.append(build.add(points, rim=rim.reshape(-1), run=run.reshape(-1), top=down.reshape(-1), face=face, strand=strand).reshape(rows, columns))
    o, n = numbered
    faces = []
    for grid, flip in ((o, False), (n, True)):
        for r in range(rows - 1):
            for c in range(columns - 1):
                quad = [(grid[r, c], grid[r + 1, c], grid[r + 1, c + 1]), (grid[r, c], grid[r + 1, c + 1], grid[r, c + 1])]
                faces += [q[::-1] if flip else q for q in quad]
    for a, b in ((o[:, 0], n[:, 0]), (n[:, -1], o[:, -1]), (n[-1], o[-1]), (o[0], n[0])):
        faces += [(a[k], b[k], b[k + 1]) for k in range(len(a) - 1)] + [(a[k], b[k + 1], a[k + 1]) for k in range(len(a) - 1)]
    build.close(faces, role)


def _spike(build, foot, way, tall, half, sides):
    """Add a spike standing `tall` along `way` from `foot`, sunk a little into the plate it stands on."""
    way = _unit(way)
    side = _unit(np.cross(way, [0.0, 0.0, 1.0] if abs(way[2]) < 0.9 else [1.0, 0.0, 0.0]))
    other = np.cross(way, side)
    turn = np.arange(sides) * 2 * np.pi / sides
    ring = build.add(foot - 0.003 * way + half * (np.cos(turn)[:, None] * side + np.sin(turn)[:, None] * other), tip=0.0, face=1.0)
    point = build.add(foot + tall * way, tip=1.0, face=1.0)[0]
    faces = [(ring[k], ring[(k + 1) % sides], point) for k in range(sides)] + [(ring[0], ring[k + 1], ring[k]) for k in range(1, sides - 1)]
    build.close(faces, 'spike')


def made(bones, worn, side, style, arm, strap=True):
    """(vertices, faces, roles, fields, marks) of one shoulder's pad in body space, over `worn` ((vertices, faces) of
    all that is worn at the shoulder); `arm` is the upper arm's own (vertices, faces), whose middle line the plates
    are read round and which the strap goes round (`strap` False: none, over a jacket). `marks`: its style, its
    middle and what it is made of."""
    require(style in STYLES, f'A shoulder pad\'s style is one of {", ".join(STYLES)}')
    cut = STYLES[style]
    joint, axis, out, third, length = brassard.frame(bones, side)
    up = -axis
    scale = float(np.clip(length / ARM, *SCALE))
    half = float(np.linalg.norm(joint - (np.asarray(bones['lbicep_g'], float)[:3, 3] + np.asarray(bones['rbicep_g'], float)[:3, 3]) / 2))
    angle, radius, between = CORNER
    radius *= float(np.clip(half / HALF, *SIZE))
    line = brassard.centred(arm, joint, axis, out, third, *between)  # a point of the arm's middle line, level with the joint
    toward = np.cos(angle) * out + np.sin(angle) * up
    found = float(_reach(line[None], toward[None], worn)[0])
    require(np.isfinite(found), 'Nothing is worn on the shoulder\'s corner for a pad to lie on')
    joint = line + (found - radius) * toward  # the cap's middle, from here on what every piece is read about
    build = Pieces()
    # the cap: a lens over the shoulder, read about its joint; its rows run from over the top toward the neck down to the arm's outside
    (first, last), fore, (rows, columns), (close, flared), thick = CAP
    fine = ((rows - 1) * FINE + 1, (columns - 1) * FINE + 1)
    over = np.linspace(first, last, fine[0])[:, None]
    aft = np.linspace(-fore, fore, fine[1])[None, :] * np.sqrt(1.0 - (ROUND * np.linspace(-1.0, 1.0, fine[0])[:, None]) ** 2)  # its corners cut round
    ways = (np.cos(aft)[..., None] * (np.cos(over)[..., None] * out + np.sin(over)[..., None] * up) + np.sin(aft)[..., None] * third)
    # read from `MOST` of its radius out, no farther: from outside, a collar or a hood beside the shoulder is met first, and the shoulder under it not at all
    need = _pooled(_reach(np.tile(joint, (fine[0] * fine[1], 1)), ways.reshape(-1, 3), worn, far=MOST * radius).reshape(fine))
    ways = ways[::FINE, ::FINE]
    stood = _enveloped(need) + close + (flared - close) * (np.arange(rows) / (rows - 1))[:, None] ** 2
    cap = joint + (stood + thick)[..., None] * ways
    _plate(build, cap, ways, thick, 'cap')
    marks = {'style': style, 'side': side, 'joint': joint, 'lames': cut['lames'], 'scale': scale, 'reach': float(stood.max() + thick), 'near': MOST * radius}
    if cut['spikes']:
        where, tall, half, sides = SPIKES
        for down, across in where:
            r, c = int(round(down * (rows - 1))), int(round(across * (columns - 1)))
            _spike(build, cap[r, c], ways[r, c], tall * scale, half, sides)
    # the plates under it, read round the arm's own line
    rows, columns = LAME_GRID
    edge = None
    for index, ((high, low), around, (lapped, flared)) in enumerate(LAMES[:cut['lames']]):
        fine = ((rows - 1) * FINE + 1, (columns - 1) * FINE + 1)
        turn = np.linspace(-around, around, fine[1])
        ways = np.broadcast_to(np.cos(turn)[:, None] * out + np.sin(turn)[:, None] * third, (*fine, 3))
        foot = low * scale - LAME_CORNER * scale * np.abs(turn / around) ** 4  # its lower corners cut round
        depth = high * scale + (foot - high * scale)[None, :] * np.linspace(0.0, 1.0, fine[0])[:, None]
        origins = joint + depth[..., None] * axis
        need = _reach(origins.reshape(-1, 3), ways.reshape(-1, 3), worn).reshape(fine)
        need = _pooled(np.minimum(need, MOST * np.nanmedian(need)))
        turn, foot, ways, origins = turn[::FINE], foot[::FINE], ways[::FINE, ::FINE], origins[::FINE, ::FINE]
        stood = _enveloped(need) + lapped + (flared - lapped) * (np.arange(rows) / (rows - 1))[:, None]
        lame = origins + (stood + LAME_THICK)[..., None] * ways
        _plate(build, lame, ways, LAME_THICK, 'lame')
        edge = (turn, foot, stood[-1], around)
        if cut['spikes'] and index == 0:
            where, tall, half = STUDS
            for down, across in where:
                r, c = int(round(down * (rows - 1))), int(round(across * (columns - 1)))
                _spike(build, lame[r, c], ways[r, c], tall * scale, half, SPIKES[3])
    if cut['fringe']:  # strands hung from the lowest plate's edge, each lying down the sleeve under it
        strands, half, (short, long), thick, rows = FRINGE
        turn, foot, stood, around = edge
        for k in range(strands):
            at = -0.94 * around + 1.88 * around * (k + 0.5) / strands
            hang = (short + (long - short) * ((np.sin((k + 1) * 12.9898 + (0.0 if side == 'l' else 3.1)) * 43758.5453) % 1.0)) * scale
            top = float(np.interp(at, turn, foot)) - 0.008
            wide = half / max(float(np.interp(at, turn, stood)), 0.02)
            angles = np.array([at - wide, at + wide])
            ways = np.broadcast_to(np.cos(angles)[:, None] * out + np.sin(angles)[:, None] * third, (rows, 2, 3))
            depth = np.linspace(top, top + hang, rows)
            origins = np.broadcast_to((joint + depth[:, None] * axis)[:, None, :], (rows, 2, 3))
            need = _reach(origins.reshape(-1, 3), ways.reshape(-1, 3), worn).reshape(rows, 2)
            hung = float(np.interp(at, turn, stood)) - 0.001 - 0.004 * np.arange(rows)[:, None]  # it falls in toward the arm from the plate's edge
            lie = np.maximum(np.where(np.isfinite(need), need + 0.0025, -np.inf), hung)
            _plate(build, origins + (lie + thick)[..., None] * ways, ways, thick, 'fringe', strand=k + 1.0)
    if strap:  # the strap round the arm, taut on the outline of the sleeve, its ends under the plate's edges
        below, wide, thick, off, points, under = STRAP
        below = below * scale if cut['lames'] > 1 else (LAMES[0][0][0] + LAMES[0][0][1]) / 2 * scale
        around = LAMES[cut['lames'] - 1][1]
        fine = np.arange(4 * points) * 2 * np.pi / (4 * points)
        fine_ways = np.cos(fine)[:, None] * out + np.sin(fine)[:, None] * third
        section = np.nanmax([_reach(np.tile(joint + (below + dz) * axis, (len(fine), 1)), fine_ways, arm) for dz in (-wide / 2, 0.0, wide / 2)], axis=0)
        require(np.isfinite(section).all(), 'No sleeve or arm all round where a shoulder pad\'s strap goes')
        turn = np.linspace(around - under, 2 * np.pi - (around - under), points)
        flat = np.stack([np.cos(turn), np.sin(turn)], axis=1)
        taut = outline(np.stack([np.cos(fine), np.sin(fine)], axis=1) * section[:, None], flat)
        require(taut is not None, 'The arm\'s section is no outline for a shoulder pad\'s strap')
        ways = np.broadcast_to(np.cos(turn)[:, None] * out + np.sin(turn)[:, None] * third, (3, points, 3))
        depth = (below + np.array([-wide / 2, 0.0, wide / 2]))[:, None, None]
        band = joint + depth * axis + (taut + off + thick)[None, :, None] * ways
        _plate(build, band, ways, thick, 'strap')
        marks['strap'] = float(below)
    v, f, roles, fields = build.mesh()
    return v, f, roles, fields, marks


def normals_of(v, f, roles):
    """A unit normal per vertex, each role lit as its own surface."""
    normals = np.tile([0.0, 0.0, 1.0], (len(v), 1))
    for k in range(len(ROLES)):
        mine = roles == k
        if mine.any():
            used = np.unique(f[mine])
            normals[used] = export.vertex_normals(v, f[mine])[used]
    return normals


def through(v, f, roles, worn, joint, near):
    """The most what is worn stands outside a pad's plates, metres: each of its points near the shoulder read along its
    way out from the pad's middle (`joint`), outside where a plate lies between the two and none past it. `near`: metres from
    the middle within which they are read (`marks['near']`): past it lie the collar and the hood, beside the pad, not under it."""
    plates = f[np.isin(roles, [ROLES.index('cap'), ROLES.index('lame')])]
    points = np.asarray(worn[0], float)
    points = points[np.linalg.norm(points - joint, axis=1) < near]
    if not len(points):
        return 0.0
    ways = _unit(points - joint)
    beyond, _ = lanyard.hits(points + 1e-4 * ways, ways, v, plates)
    behind, _ = lanyard.hits(points - 1e-4 * ways, -ways, v, plates)
    outside = ~np.isfinite(beyond) & np.isfinite(behind) & (behind < np.linalg.norm(points - joint, axis=1))  # a plate between it and the middle, none past it
    return float(behind[outside].max()) if outside.any() else 0.0


def paint(points, roles, normals, fields, marks, wear=0.5):
    """(shade, layer, height, rough) per texel of a pad, by its style (`marks['style']`): the plates' hide, their edges
    piped, stitched or rubbed pale, rivets or conchos set along them; steel spikes; the strap; the fringe's strands."""
    style = marks['style']
    role = lambda *names: np.isin(roles, [ROLES.index(name) for name in names])
    count = len(points)
    rim, run, top = fields['rim'], fields['run'], fields['top']
    outside = fields['face'] > 0.5
    plate, strap, spike, fringe = role('cap', 'lame'), role('strap'), role('spike'), role('fringe')
    shown = plate & outside
    shade = LEATHER + 10 * (texture.grain(points, 0.006, seed=801) - 0.5)
    height = 0.00012 * texture.grain(points, 0.0012, seed=803)
    layer = np.full(count, export.LAYERS['leather1'])
    rough = np.full(count, {'piped': 0.5, 'spiked': 0.7, 'fringed': 0.8}[style])  # a moulded plate carries a sheen; hide does not
    metal = np.zeros(count, bool)
    cord = np.zeros(count, bool)
    steel = np.zeros(count, bool)
    shade -= 34 * (role('lame') & outside) * (1 - _smooth(0.0, 0.016, top))  # each plate lies in the shade of the one over it
    if style == 'piped':  # a cord sewn round every plate's edge, a row of rivets inside it
        cord = shown & (rim < 0.0055)
        twist = 0.5 + 0.5 * np.sin(2 * np.pi * (run + 0.6 * rim) / 0.004)
        shade = np.where(cord, 150 + 26 * (twist - 0.5), shade)
        height += cord * 0.0013 * np.sin(np.pi * np.clip(rim / 0.0055, 0.0, 1.0))
        metal = shown & (np.hypot(np.mod(run, 0.030) - 0.015, rim - 0.014) < 0.0030)
        steel = shown & ~cord & ~metal  # the plates steel inside their cord, as the Angels' sheet draws them (2026-12-23: hide, they read as part of the jacket)
    elif style == 'spiked':  # steel plate bound in hide along its edge and riveted through it, the gang's colour daubed on it
        steel = shown & (rim > 0.0065)
        metal = shown & (np.hypot(np.mod(run, 0.026) - 0.013, rim - 0.011) < 0.0032)
        # daubed on by hand: ragged, and thinning out toward the rivets. Cut off straight at a set distance from the edge, a daub on the narrow
        # lower plate filled it edge to edge and read as a red label (client, 2026-12-23)
        cord = shown & ~metal & (rim > 0.008) & (_smooth(0.60, 0.68, texture.grain(points, 0.034, seed=811)) * (0.5 + texture.grain(points, 0.004, seed=813))
                                                 * _smooth(0.008, 0.030, rim + 0.012 * (texture.grain(points, 0.009, seed=817) - 0.5)) > 0.6)
        steel &= ~cord & ~metal
        height += 0.0006 * (shown & ~steel & ~cord)  # the binding stands proud of the plate
        shade = np.where(cord, 138 + 30 * (texture.grain(points, 0.005, seed=815) - 0.5), shade)
        shade -= STITCHED * shown * _stitches(rim - 0.0045, run)  # the binding's stitches
    else:  # steel bound in tooled hide along its edge, the binding stitched, conchos with a stone in each (user, 2026-12-23: "make the Ghost Riders
        # pads steel too"; their sheet draws grey plates over the fringe)
        shade += 34 * shown * _stitches(rim - 0.0035, run)
        disc = np.hypot(np.mod(run, 0.045) - 0.0225, rim - 0.016)
        metal = shown & (disc < 0.0058)
        cord = shown & (disc < 0.0022)
        shade = np.where(cord, 170.0, shade)
        steel = shown & (rim > 0.0065) & ~metal & ~cord
        height += 0.0006 * (shown & ~steel & ~cord & ~metal)  # the binding stands proud of the plate
        shade += wear * 22 * shown * ~steel * (1 - _smooth(0.0, 0.004, rim))
    if steel.any():  # worked steel: brushed down its length, dull, pitted and rust-stained; a piped pad's is kept, and brighter
        kept = 0.5 if style == 'piped' else 1.0
        brushed = texture.grain(points * np.array([9.0, 9.0, 1.0]), 0.004, seed=841)
        stained = _smooth(0.58, 0.78, texture.grain(points, 0.022, seed=843))
        plain = (144 if style == 'piped' else 128) + 22 * (brushed - 0.5) + 30 * np.clip(normals @ _unit(np.array([0.3, 0.4, 0.85])), 0.0, 1.0) ** 3
        plain -= kept * wear * (46 * stained + 20 * _smooth(0.7, 0.8, texture.grain(points, 0.003, seed=845)))
        plain += wear * 30 * _smooth(0.0, 0.004, 0.0105 - rim)  # worn bright beside its binding or its cord
        shade = np.where(steel, plain, shade)
        layer = np.where(steel, export.LAYERS['metal2'], layer)
        rough = np.where(steel, (0.38 if style == 'piped' else 0.46) + 0.2 * kept * wear * stained, rough)
        height = np.where(steel, 0.00006 * brushed, height)
    layer = np.where(cord, export.LAYERS['cloth2'], layer)
    metal &= ~cord
    shade = np.where(plate & ~outside, INNER, shade)
    # the strap: a darker hide, stitched along both edges
    shade = np.where(strap, STRAP_SHADE + 8 * (texture.grain(points, 0.005, seed=821) - 0.5) - STITCHED * outside * _stitches(rim - 0.004, run), shade)
    layer = np.where(strap, export.LAYERS['leather2'], layer)
    # the fringe: cut strands, each its own shade, darker under the plate and paler at its worn tip
    strand = np.round(fields['strand'])
    tone = (np.sin(strand * 78.233) * 43758.5453) % 1.0
    hung = 112 + 30 * (tone - 0.5) - 30 * (1 - _smooth(0.0, 0.014, top)) + 6 * (texture.grain(points * np.array([8.0, 8.0, 1.0]), 0.004, seed=823) - 0.5)
    shade = np.where(fringe, hung - 14 * (rim < 0.0012), shade)
    layer = np.where(fringe, export.LAYERS['leather2'], layer)
    rough = np.where(fringe | strap, ROUGH, rough)
    # steel: the rivets and conchos proud of the hide, the spikes bright along their length
    lit = np.clip(normals @ _unit(np.array([0.4, 0.5, 0.75])), 0.0, 1.0)
    shade = np.where(metal, 196.0, shade)
    height += 0.0011 * metal
    shade = np.where(spike, 112 + 84 * lit ** 2 + 26 * fields['tip'], shade)
    height = np.where(spike, 0.0, height)
    layer = np.where(metal | spike, export.LAYERS['metal1'], layer)
    rough = np.where(metal | spike, 0.38, rough)
    # worn (user, 2026-12-22: outfits look worn and natural, never clean and crisp): faded and stained, scratched, handled dark
    hide = ((shown & ~metal & ~cord) | strap | fringe) & (layer != export.LAYERS['metal2'])
    shade += hide * wear * (16 * (texture.grain(points, 0.03, seed=825) - 0.5) + WEATHER * 0.6 * weathered(points, normals, 827, fade=6.0, spots=4.0))
    scratch = _smooth(0.80, 0.86, texture.grain(points * np.array([1.0, 1.0, 7.0]), 0.006, seed=829)) + _smooth(0.82, 0.88, texture.grain(points * np.array([6.0, 6.0, 1.0]), 0.006, seed=831))
    shade += shown * ~metal * ~cord * wear * np.where(layer == export.LAYERS['metal2'], 44, 28) * np.clip(scratch, 0.0, 1.0)  # steel scratches bright
    shade -= cord * wear * 26 * _smooth(0.5, 0.8, texture.grain(points, 0.012, seed=833))  # the cord and the paint rubbed and chipped
    return np.clip(np.round(shade), texture.SHADES[0], texture.SHADES[1]).astype(int), layer, height, rough


def laid(xatlas, v, f, roles, fields, marks, wear=0.5):
    """The pad laid out and coloured, as `tailor.laid_part` does a garment's part."""
    normals = normals_of(v, f, roles)
    mapping, faces, uvs, side = texture.laid_out(xatlas, v, f, TEXELS)
    span = texture.texel_span(v[mapping], faces, uvs, side)
    covered, points, owner, read = texels(v[mapping], faces, uvs, side, {name: values[mapping] for name, values in fields.items()})
    owner = np.maximum(owner, 0).reshape(-1)
    face_normals = _unit(np.cross(*(v[mapping][faces[:, k]] - v[mapping][faces[:, 0]] for k in (1, 2))))
    shade, layer, height, rough = paint(points.reshape(-1, 3), roles[owner], face_normals[owner], {name: values.reshape(-1) for name, values in read.items()}, marks, wear)
    shade, layer, height, rough = (a.reshape(side, side) for a in (shade, layer, height, rough))
    _, shade, layer, rough = texture.spread(covered, shade, layer, rough, passes=None)
    return {'v': v[mapping], 'f': faces, 'uv': uvs, 'n': normals[mapping], 'tint': (shade, layer), 'relief': relief(height, covered, span), 'rough': rough, 'span': span}


def skin(path):
    """(vertices, faces) of an ASCII model's one skin, in the model's own space: a belt part's, or a jacket's."""
    text = Path(path).read_text(encoding='cp1252')
    blocks = [block for block in re.split(r'\nnode ', text)[1:] if block.startswith('skin')]
    require(len(blocks) == 1, f'{path} holds {len(blocks)} skins: a belt part or a jacket is one')

    def rows(key):
        found = re.search(rf'\n\s*{key} (\d+)\n', blocks[0])
        require(found is not None, f'{path}: its skin has no {key}')
        return blocks[0][found.end():].split('\n')[:int(found.group(1))]
    vertices = np.array([[float(x) for x in row.split()[:3]] for row in rows('verts')])
    placed = re.search(r'\n\s*position (\S+) (\S+) (\S+)\n', blocks[0][:blocks[0].find('verts')])
    if placed is not None:
        vertices = vertices + np.array([float(x) for x in placed.groups()])
    return vertices, np.array([[int(x) for x in row.split()[:3]] for row in rows('faces')])


def worn_at(over, body, number, bones, robe=None):
    """({'l': worn, 'r': worn}, {'l': arm, 'r': arm}) for `made`: what an outfit built into the folder `over` wears at
    each shoulder, its shirt, that side's sleeve and its belt part's gear (a sling lies over the shoulder); with `robe`,
    the folder of its jacket, the jacket in the sleeves' place (the arms are the outfit's own either way: the plates are read round their middle lines)."""
    over = Path(over)
    name = lambda token: registry.model_name(body, token, number)
    part = lambda token: measure.mesh((over / (name(token) + '.mdl')).read_bytes(), name(token), np.asarray(bones[seams.BONES[token]], float))[:2]
    require((over / (name('chest') + '.mdl')).is_file(), f'{over} holds no {name("chest")}: shoulder pads are fitted over a built outfit')
    both = [part('chest')]
    belt = over / (name('belt') + '.mdl')
    if belt.is_file():
        v, f = skin(belt)
        both.append((v + np.asarray(bones[seams.BONES['belt']], float)[:3, 3], f))
    if robe is not None:
        found = sorted(Path(robe).glob(f'{body}_robe*.mdl'))
        require(len(found) == 1, f'{robe} holds {len(found)} jackets of {body}: shoulder pads are fitted over one')
        both.append(skin(found[0]))
    arms = {side: part('bicep' + side) for side in 'lr'}
    return {side: joined(both + ([] if robe is not None else [arms[side]])) for side in 'lr'}, arms


def run(output, body_pack, over, xatlas, designed, *, body='pmh0', robe=None, game=None, packs=(), resources=(), wear=None, number=None):
    """Build both shoulders' pads of a design for `body` over its outfit built into `over` (its resources folder) and,
    with `robe`, its jacket's; write and gate them: the record, also written as `<output>/bake.json`. With `game` the
    models are compiled."""
    cut = designed['garments'].get('shoulders')
    require(cut is not None, f'{designed["model"]}: its design has no shoulders')
    number = designed['number'] if number is None else number
    wear = designed['wear'] if wear is None else wear
    bones, _ = measure.body(body_pack, body)
    worn, arms = worn_at(over, body, number, bones, robe)
    ascii_dir, written = Path(output) / 'ascii', Path(output) / 'resources'
    for folder in (ascii_dir, written):
        folder.mkdir(parents=True, exist_ok=True)
    models, failures, triangles, stands = {}, [], {}, {}
    for side, token in TOKENS.items():
        v, f, roles, fields, marks = made(bones, worn[side], side, cut['style'], arms[side], strap=robe is None)
        models[token] = write_part(ascii_dir, written, body, token, number, laid(xatlas, v, f, roles, fields, marks, wear), bones)
        triangles[token] = int(len(f))
        stands[token] = {'through': round(through(v, f, roles, worn[side], marks['joint'], marks['near']), 4), 'reach': round(marks['reach'], 4)}
        if triangles[token] > ACCESSORY_BUDGET:
            failures.append(f'{models[token]}: {triangles[token]} triangles, over the budget of {ACCESSORY_BUDGET}')
        if stands[token]['through'] > INSIDE:
            failures.append(f'{models[token]}: what is worn stands {stands[token]["through"] * 1000:.1f} mm through its plates, over {INSIDE * 1000:.0f} mm')
        failures += [f'{models[token]}: {pack} holds a model of that name' for pack in packs if (Path(pack) / (models[token] + '.mdl')).exists()]
    record = {'model': designed['model'], 'body': body, 'tier': 2, 'number': number, 'models': models, 'built': 'tailor', 'drawn': True,
              'style': cut['style'], 'over': {'outfit': Path(over).parent.name, 'robe': robe is not None},
              'gates': {'passed': not failures, 'failures': failures, 'triangles': triangles, 'texels': TEXELS, 'fit': stands}}
    if game is not None:
        compiled = export.compile_models(sorted(ascii_dir / (name + '.mdl') for name in models.values()), written, game=game, resources=list(resources))
        record['compiled'] = len(compiled)
    (Path(output) / 'bake.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8', newline='\n')
    return record
