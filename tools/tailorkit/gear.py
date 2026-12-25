"""A ganger's gear (user, 2026-12-22: "pilot one gang outfit to sheet fidelity"; the gangers' sheet, panel 10), worn
on the belt slot with the outfit's leather belt (`bag.write` lays them out together, one skin): of a design's pieces
(`design`, a `gear belt`), `pouches`, three flapped pouches on a strap round the belly, on the chest's bone; a
`hip cloth`, a cloth hung from the belt over the left thigh to above the knee, a woven band along its foot, and a
woven sash down its front edge to the knee, fringed, both on the hips and below them on the left thigh; and a
`holster` on the right thigh, a pistol in it, held by two straps round the thigh and one down from the belt, on the
thigh's bone. Belt-slot pieces may clip what moves past them (user, 2026-11-27).

A worker's pieces (user, 2026-12-24: "Detail pass"), on the hips' bone: `belt pouches`, a flapped pouch on the belt at
either hip; `tools`, an open holder on the right hip, a spanner, a driver and a hammer's handle standing in it; a
`radio` clipped before the left hip, its aerial over it; and a `rag` pulled through the belt on the left hip, hung
as the hip cloth is and passed to the left thigh.

Channels on the belt part: leather (the belt, the pouches and their strap) in the first leather; the hip cloth, the woven
bands' ground, the holster and its webbing straps in the first cloth; the bands' colours in the second cloth and the
second leather (a spare channel: it is thread), each at two shades, and the belt's leather (`THREAD`); buckles and
snaps in the first metal; the pistol in the second. A worker's: the pouches and the holder in the first leather, the
radio's case in the first cloth and its window in the second leather, the rag and the driver's grip in the second
cloth, the tools' steel in the second metal."""

import numpy as np

from tools.armorkit import export, lanyard, texture
from tools.armorkit.registry import require
from . import bag, bib, motif, utility
from .tailor import (AO_DARK, ROUGH, SEAM_LINE, STITCHED, STRAP, STRAP_OFF, WEATHER, Builder, _band, _box_edge, _box_local, _round, _smooth, _stitches, _unit,
                     landmarks, outline, rounded_box, weathered)

ROLES = ('strap', 'pouch', 'flap', 'cloth', 'sash', 'holster', 'pistol', 'band', 'webbing', 'bullets', 'vial', 'tusk', 'legpouch', 'legflap', 'legband', 'sling',
         'hippouch', 'hipflap', 'toolpouch', 'tool', 'radio', 'rag')  # appended only
PIECES = ('pouches', 'hip cloth', 'holster', 'bullets', 'vials', 'tusks', 'leg pouch', 'sling', 'belt pouches', 'tools', 'radio', 'rag')
BONES = bib.BONES
BELT_CHANNELS = {'metal2': 'metal1', 'cloth2': 'leather1'}  # the belt's own layers on this part: its buckle with the snaps, the trousers' loops over it drawn as leather keepers
TALL = 0.469  # metres from the Human male's waist to his neck's plane (`tailor.BUILD`): on a shorter torso the pouches are smaller by as much
AROUND = 48
RIG = (0.17, 0.026, 0.003)  # the pouches' strap: its middle above the waist as a share of the waist to the neck, its width and thickness
POUCH = ((0.064, 0.080, 0.032), 0.072, (0.068, 0.034, 0.036), 0.007)  # a pouch, wide, tall and deep; metres from one's middle to the next round the strap; its flap; its bevel
CLOTH = (np.radians(-24), np.radians(-112), 0.80, 0.003, 0.012, 20, 19)  # the hip cloth: round the waist from the front (the wearer's left is negative) its front
# and rear edges, its foot as a share of the hip to the knee, its thickness, metres it keeps off what is worn, its rows and columns
BORDER = 0.088  # metres: the woven band along the cloth's foot (`motif.BANDS['border']`)
SASH = (np.radians(-32), 0.072, 0.065, 0.0025, 0.005, 22, 5, 0.05)  # the sash: where it hangs, its width, its foot above the knee's joint, its thickness, metres it
# keeps off what is worn (over the cloth), its rows and columns, and the length of its fringe
HOLSTER = (np.radians(84), (0.080, 0.190, 0.040), 0.075, 0.004)  # where it hangs, on the right thigh's outside; wide, tall and deep; its top below the hip's joint; off the thigh
PISTOL = ((0.092, 0.034, 0.030), (0.036, 0.080, 0.028))  # its slide over the holster's mouth and its grip standing behind it: wide, tall and deep each
BANDS = ((0.045, 0.125), 0.026, 0.003, 0.002, 24)  # the thigh straps: below the holster's top; their width, thickness, how far off the trousers, points round
DROP = 0.030  # metres: the width of the strap from the belt down to the holster
LEATHER, CLOTH_SHADE, WEBBING = 100, 48, 60  # the leather's even shade; the cloth's, low, for the neutral grey row, which reads black; the webbing straps'
THREAD = (('cloth1', 38), ('cloth2', 128), ('leather2', 192), ('leather1', 118), ('cloth2', 74), ('leather2', 116))  # a woven band's yarns by `motif`'s codes: the
# ground, its two colours, a third, and the two again drawn darker
BUCKLE = (0.011, 0.008, 0.0035)  # a buckle's half width and half height and its frame's width
BULLETS = (0.036, 0.007, 0.046, 0.0165)  # a belt of cartridges slung round the hips (the Godz'): its width and thickness, metres its middle lies under the
# belt's, and from one cartridge to the next
VIALS = ((0.022, 0.078, 0.022), (np.radians(-26), np.radians(-40), np.radians(-54)), 0.0, 0.003)  # vials hung from the belt before the left hip (the Zombies'): one,
# wide, tall and deep; where each hangs; metres its top lies under the belt's middle (none: it hangs on the strap's lower half); not read since
# (it was what each stood off what is worn)
TUSKS = ((np.radians(34), 0.150, 0.0125), (np.radians(50), 0.118, 0.0105), (np.radians(-38), 0.135, 0.0115))  # tusks hung from the belt (the Brain Eaters'): each, where it
# hangs, its length and its root's half width


LEG_POUCH = (np.radians(-66), (0.088, 0.105, 0.036), 0.105, 0.003, (0.072, 0.040, 0.040), (0.022, 0.082))  # a pouch strapped to the left thigh: where it hangs, before its
# outside; wide, tall and deep; its top below the hip's joint; off the thigh; its flap; its two straps below its top


SLING = (0.036, 0.003, 0.004, (np.radians(38), np.radians(142)), 0.72, 0.0)  # a strap slung across the body from the left shoulder to the right hip: its width,
# thickness and how far it lies off what it crosses; where its two ends meet the belt, before and behind the right hip; the share of the way from the neck to the
# left shoulder's joint it crosses the shoulder's top at; metres over the belt's middle its ends lie (none: they lay 42 mm over it, on the shirt, and met nothing)

# A worker's gear (user, 2026-12-24: "Detail pass", of the uniforms and street clothes drawn with their belts hung with it):
BELT_POUCH = ((0.070, 0.088, 0.032), (np.radians(-58), np.radians(56)), 0.006, 0.008, (0.074, 0.036, 0.036))  # `belt pouches`, flapped, on the belt itself: one,
# wide, tall and deep; where each hangs round the waist; metres its top stands over the belt's upper edge; no longer read (what it stood off what is worn: it hangs on the strap, `_hang`); its flap
TOOLS = (np.radians(98), (0.074, 0.082, 0.030), 0.008, ((0.012, 0.062, 0.010, 0.024), (0.036, 0.040, 0.008, 0.014), (0.056, 0.074, 0.011, 0.011)))  # `tools`, an open
# holder on the right hip: where; wide, tall and deep; no longer read (as the pouches'); each tool standing in it: across from its left edge, metres it stands over its mouth,
# its shaft's width, and its head's (a spanner's jaw, a driver's grip, a hammer's handle)
RADIO = (np.radians(-30), (0.044, 0.092, 0.026), 0.012, 0.008, (0.007, 0.052))  # `radio`, clipped to the belt before the left hip: where; wide, tall and deep; metres its
# top stands over the belt's upper edge (34 mm at first: with its back on the strap its head stood in the shirt bloused over the belt, so it hangs as a
# pouch does); no longer read (as the pouches'); its aerial's width and height
RAG = (np.radians(-118), 0.105, 0.235, 0.003, 0.008, 14, 9, 0.5)  # `rag`, a cloth pulled through the belt on the left hip: where; its width and its length under
# the belt; its thickness; what it keeps off what is worn; rows and columns; its width under the belt as a share of its width at its foot
RAG_SHADE = 176  # a rag's even shade, in the second cloth
# What hangs on the belt hangs on its strap (user, 2026-12-24, of the custodian in the client: "looks like some belt parts are disconnected from the
# belts"). Each box was stood clear of the widest of what is worn behind all of it (`bag.stood_off`): the hips under the belt and the shirt bloused over
# it. On both Human bodies every belt pouch stood 19 to 22 mm off its strap, the tool pouch 28 to 29 mm, the radio 18 to 26 mm, the Zombies' vials and
# the Brain Eaters' tusks up to 40 mm, and the Ghost Riders' hip cloth hung 29 mm before the belt it is tucked in (measured on the builds)
ON_BELT = -0.0015  # metres a hung piece's back lies off the strap's face at its middle: sunk into the strap's 4 mm, since the strap goes round and a back is flat
LEAN = (0.002, 0.55)  # a piece hanging under the belt lies on the hip: metres its back keeps off what is worn there, and the most it leans out for it, as
# the tangent of its angle from plumb (29 degrees; what a hip stands out further it sinks into, as accessories may)
TUCK = 0.005  # metres of a hung cloth's top drawn up behind the belt's lower edge
HUNG = {'belt pouches': ('hippouch',), 'tools': ('toolpouch',), 'radio': ('radio',), 'rag': ('rag',), 'vials': ('vial',), 'tusks': ('tusk',),
        'hip cloth': ('cloth', 'sash'), 'sling': ('sling',)}  # each piece that hangs on the belt itself, by the roles of what must touch the strap (`afloat`)
AFLOAT = 0.0015  # metres off the strap at which a piece is no longer on it


def _wound(build, faces, role):
    faces = np.asarray(faces, int)
    v = np.concatenate(build.v)
    a, b, c = (v[faces[:, k]] - v[faces].reshape(-1, 3).mean(axis=0) for k in range(3))
    if np.einsum('ij,ij->i', a, np.cross(b, c)).sum() < 0:
        faces = faces[:, ::-1]
    build.add_faces(faces, role)


def _box(build, corner, frame, size, bevel, role, steps=2):
    v, f = rounded_box(corner, frame['right'], frame['up'], frame['out'], size, bevel, middle=False, steps=steps)
    _wound(build, build.add_points(v)[f], role)


def _hoop(build, middle, tall, thick, off, worn, role, around=AROUND):
    """A band round what is worn at the height of `middle` (a point on the vertical line it goes round), `tall` and
    `thick`, standing `off` it; returns its outside's distance from that line by the angle round from the front."""
    angle = np.arange(around) * 2 * np.pi / around
    ways = np.stack([np.sin(angle), np.cos(angle), np.zeros(around)], axis=1)
    rows = middle[2] + np.linspace(-tall / 2, tall / 2, 5)
    reads = np.stack([_round(np.tile(middle, (around, 1)) + np.array([0.0, 0.0, z - middle[2]]), middle, ways, worn) for z in rows])
    require(np.isfinite(reads).any(axis=0).all(), f'Nothing is worn all round where the {role} goes')
    radius = np.nanmax(reads, axis=0)
    radius = np.convolve(np.concatenate([radius[-2:], radius, radius[:2]]), np.ones(5) / 5, 'valid') + off
    level = lambda r, z: middle + r[:, None] * ways + np.array([0.0, 0.0, z - middle[2]])
    low, high = rows[0], rows[-1]
    numbered = [build.add_points(ring) for ring in (level(radius, low), level(radius, high), level(radius + thick, high), level(radius + thick, low))]
    faces = []
    for a, b in zip(numbered, numbered[1:] + numbered[:1]):
        faces += [(a[(i + 1) % around], b[i], a[i]) for i in range(around)] + [(a[(i + 1) % around], b[(i + 1) % around], b[i]) for i in range(around)]
    _wound(build, faces, role)
    return lambda at: float(np.interp(at % (2 * np.pi), np.append(angle, 2 * np.pi), np.append(radius, radius[0]))) + thick


def _horn(build, root, frame, long, half, curl, role, rings=7, around=6):
    """A tusk hung from `root` down `long`: round, `half` wide at its root and drawn to a point, bowed out off the leg and
    curled to one side (`curl`, 1 or -1 along the frame's right)."""
    numbered = []
    for k in range(rings):
        t = k / (rings - 1)
        middle = root - frame['up'] * (long * t) + frame['out'] * (0.16 * long * np.sin(np.pi * t)) + frame['right'] * (curl * 0.22 * long * t * t)
        wide = half * (1.0 - t) ** 0.7 + 0.0012
        turn = np.arange(around) * 2 * np.pi / around
        numbered.append(build.add_points(middle + wide * (np.cos(turn)[:, None] * frame['right'] + np.sin(turn)[:, None] * frame['out'])))
    faces = []
    for a, b in zip(numbered, numbered[1:]):
        faces += [(a[i], a[(i + 1) % around], b[i]) for i in range(around)] + [(a[(i + 1) % around], b[(i + 1) % around], b[i]) for i in range(around)]
    for ring, flip in ((numbered[0], False), (numbered[-1], True)):
        faces += [((ring[0], ring[i + 1], ring[i]) if flip else (ring[0], ring[i], ring[i + 1])) for i in range(1, around - 1)]
    _wound(build, faces, role)


def _sheet(build, outer, ways, thick, role):
    """A cloth of `outer` ((rows, columns, 3), its outside) and its inside `thick` in along `ways`, closed round its edges."""
    rows, columns = outer.shape[:2]
    o = build.add_points(outer.reshape(-1, 3)).reshape(rows, columns)
    n = build.add_points((outer - thick * ways).reshape(-1, 3)).reshape(rows, columns)
    faces = []
    for grid, flip in ((o, False), (n, True)):
        for r in range(rows - 1):
            for c in range(columns - 1):
                quad = [(grid[r, c], grid[r + 1, c], grid[r + 1, c + 1]), (grid[r, c], grid[r + 1, c + 1], grid[r, c + 1])]
                faces += [q[::-1] if flip else q for q in quad]
    for a, b in ((o[:, 0], n[:, 0]), (n[:, -1], o[:, -1]), (n[-1], o[-1]), (o[0], n[0])):
        faces += [(a[k], b[k], b[k + 1]) for k in range(len(a) - 1)] + [(a[k], b[k + 1], a[k + 1]) for k in range(len(a) - 1)]
    build.add_faces(np.asarray(faces, int), role)


HANG = (0.17, 0.13)  # the hip cloth's and the sash's weights, shares of the thigh's length: over the left hip's joint down to which they ride the hips alone,
# and under it from which they ride the thigh alone (8 and 6 cm on the Humans). Weighted as an apron's skirt (`bib.weights`), the Human female's hips stood
# through the cloth standing, though clear of it by a centimetre at rest; riding the hips down to the joint, her thigh stood 6 cm through it running. Of
# nine ways of sharing it read through her and the Human male's standing, walking and running (`gear_motion`), this alone kept all of the trousers
# under the cloth (client and measured, 2026-12-22)
NOTCH = 0.004  # metres a hung cloth's point may lie inside the middle of its two neighbours across
DRAW = 0.6  # metres a hung cloth comes in toward the leg per metre it falls, at the most: it hangs off the belly and lies on the thigh under it, in one slope.
# Hung plumb from the widest it passed over (`utility.hang`, a towel's), the cloth and its sash fell from the front of the Human male's hips, which stand
# 5 cm before his thigh, and with their clearances stood 14 cm off the leg (user, 2026-12-22: "the sash/belt is popping out significantly in front of the
# left thigh")


def _hung(grid, centre, worn, thick, clear, draw=DRAW):
    """`grid` ((rows, columns, 3)) as it hangs over `worn`: each point `clear` off what is worn on its way out from
    `centre`, drawn in under a bulge by `draw` at the most (`DRAW`), evened across as one sheet and no point left in a
    notch between its neighbours. Where nothing worn lies on a point's way out it hangs as the point over it."""
    grid = np.array(grid, float)
    rows, columns = grid.shape[:2]
    flat = (grid - centre).reshape(-1, 3) * np.array([1.0, 1.0, 0.0])
    radius = np.linalg.norm(flat, axis=1)
    ways = flat / np.maximum(radius, 1e-9)[:, None]
    found = np.asarray(utility._round(grid.reshape(-1, 3), centre, ways, worn), float).reshape(rows, columns)
    need = np.where(np.isfinite(found), found + clear + thick, -np.inf)
    fall = draw * np.abs(np.diff(grid[..., 2], axis=0))

    def fallen(wanted):
        wanted = wanted.copy()
        wanted[0] = np.where(np.isfinite(wanted[0]), wanted[0], radius.reshape(rows, columns)[0])
        for row in range(1, rows):
            wanted[row] = np.maximum(np.where(np.isfinite(wanted[row]), wanted[row], wanted[row - 1]), wanted[row - 1] - fall[row - 1])
        return wanted
    wanted = fallen(need)
    for _ in range(4):  # evened across, never under what is needed, and no point in a notch
        padded = np.pad(wanted, ((0, 0), (1, 1)), mode='edge')
        wanted = fallen(np.maximum(np.maximum((padded[:, :-2] + 2 * wanted + padded[:, 2:]) / 4, need), (padded[:, :-2] + padded[:, 2:]) / 2 - NOTCH))
    return grid + (ways * (wanted.reshape(-1) - radius)[:, None]).reshape(grid.shape)


def _thigh_straps(build, marks, leg, thigh, top, depths, size, role):
    """Straps round a thigh at `depths` below `top`, lying taut on the trouser leg `thigh`; each added to `marks['bands']`."""
    _, band_wide, band_thick, band_off, around = BANDS
    angle = np.arange(around) * 2 * np.pi / around
    ways = np.stack([np.sin(angle), np.cos(angle), np.zeros(around)], axis=1)
    fine = np.arange(4 * around) * 2 * np.pi / (4 * around)
    fine_ways = np.stack([np.sin(fine), np.cos(fine), np.zeros(len(fine))], axis=1)
    for depth in depths:
        z = top - depth * size
        share = (float(leg['hip'][2]) - z) / max(float(leg['hip'][2] - leg['knee'][2]), 1e-6)
        axis = np.asarray(leg['hip'], float) + share * (np.asarray(leg['knee'], float) - np.asarray(leg['hip'], float))
        # a strap is taut: it lies on the convex outline of the leg under it, read finely, over a ridge and across the hollow beside it. Read at
        # 24 places and evened, it lay in the hollows, and the Human male's thigh stood through it down its front (user, 2026-12-22: "the straps
        # get interrupted by something?")
        rings = []
        for dz in (-band_wide / 2, 0.0, band_wide / 2):
            origins = axis + np.array([0.0, 0.0, dz]) + 0.4 * fine_ways
            distance, _ = lanyard.hits(origins, -fine_ways, *thigh)
            require(np.isfinite(distance).all(), 'No trouser leg all round the thigh for its straps')
            rings.append(0.4 - distance)
        section = np.max(rings, axis=0)
        reach = outline(fine_ways[:, :2] * section[:, None], ways[:, :2])
        require(reach is not None, 'The thigh\'s section is no outline for its straps')
        reach = reach + band_off
        level = lambda r, dz: axis + np.array([0.0, 0.0, dz]) + r[:, None] * ways
        numbered = [build.add_points(ring) for ring in (level(reach, -band_wide / 2), level(reach, band_wide / 2),
                                                         level(reach + band_thick, band_wide / 2), level(reach + band_thick, -band_wide / 2))]
        faces = []
        for a, b in zip(numbered, numbered[1:] + numbered[:1]):
            faces += [(a[(i + 1) % around], b[i], a[i]) for i in range(around)] + [(a[(i + 1) % around], b[(i + 1) % around], b[i]) for i in range(around)]
        _wound(build, faces, role)
        marks['bands'].append((axis, float(z), role))


def _belt_face(worn, strap, centre, height):
    """The belt's outer face, as a function of the ways out from its axis (unit, level): metres from the axis each. Read off
    `strap` ((vertices, faces) of the belt worn, `utility.made`'s); with none, where that belt's strap is laid over `worn`
    at its `height`."""
    def face(ways):
        ways = np.atleast_2d(np.asarray(ways, float))
        reads = []
        for lift in (-0.3 * STRAP[0], 0.0, 0.3 * STRAP[0]):
            points = np.tile(np.array([centre[0], centre[1], height + lift]), (len(ways), 1))
            reads.append(_round(points, centre, ways, strap if strap is not None else worn))
        found = np.where(np.isfinite(reads), reads, -np.inf).max(axis=0)
        require(np.isfinite(found).all(), 'No belt lies where a piece hangs on it')
        return found + (0.0 if strap is not None else STRAP_OFF + STRAP[1])
    return face


def _hang(worn, strap, centre, at, height, top, size, lean=LEAN):
    """(frame, corner, plumb) of a box `size` (wide, tall) hung on the belt `at` round the waist, its top at `top`: its back on
    the strap's face at the belt's `height`, and from there down leant out about the belt, as far as what is worn under
    the belt stands out before it (`LEAN`): it lies on the hip. It turns about the strap's middle, or where its top is
    lower (a vial hung from the belt's lower edge) about a line 1 cm under its top, past its rounded edge: there its back
    stays on the strap however it leans. `plumb` is its frame unleant (`bag.frame_at`); `lean` None hangs it plumb."""
    wide, tall = size
    plumb = bag.frame_at(at)
    patch = (0.7 * wide, 0.6 * STRAP[0], 0.0)
    radius = bag.stood_off(strap if strap is not None else worn, centre, plumb, height + 0.3 * STRAP[0], patch,
                           ON_BELT + (0.0 if strap is not None else STRAP_OFF + STRAP[1]))
    flat = centre * np.array([1.0, 1.0, 0.0])
    slope, edge = 0.0, height - STRAP[0] / 2
    hinge = float(np.clip(top - 0.010, edge + 0.003, height))
    if lean is not None and top - tall < edge - 0.006:
        depths = np.linspace(hinge - edge + 0.004, hinge - (top - tall), 9)
        across = np.linspace(-0.4 * wide, 0.4 * wide, 5)
        places = np.array([flat + plumb['right'] * s + plumb['up'] * (hinge - d) + 0.8 * plumb['out'] for d in depths for s in across])
        distance, _ = lanyard.hits(places, np.tile(-plumb['out'], (len(places), 1)), *worn)
        reach = np.where(np.isfinite(distance), 0.8 - distance, -np.inf).reshape(len(depths), len(across)).max(axis=1)
        slope = float(np.clip(np.max((reach + lean[0] - radius) / depths), 0.0, lean[1]))
    turn = np.arctan(slope)
    frame = {'right': plumb['right'], 'up': np.cos(turn) * plumb['up'] - np.sin(turn) * plumb['out'], 'out': np.cos(turn) * plumb['out'] + np.sin(turn) * plumb['up']}
    corner = flat + radius * plumb['out'] + plumb['up'] * hinge + frame['up'] * (top - hinge) - frame['right'] * wide / 2
    return frame, corner, plumb


def _tucked(grid, centre, face, edge, tuck=TUCK):
    """A hung cloth (`_hung`'s grid) with its top row drawn up behind the belt's lower `edge`, just inside the strap's
    outer `face` (`_belt_face`): it comes out from under the belt it is tucked in, however far the hips hold the rest out."""
    grid = np.array(grid, float)
    flat = (grid[0] - centre) * np.array([1.0, 1.0, 0.0])
    ways = flat / np.maximum(np.linalg.norm(flat, axis=1), 1e-9)[:, None]
    grid[0] = centre * np.array([1.0, 1.0, 0.0]) + ways * (face(ways) - 0.0005)[:, None] + np.array([0.0, 0.0, edge + tuck])
    return grid


def afloat(vertices, faces, roles, strap, pieces=None, limit=AFLOAT):
    """The pieces that hang on the belt and do not touch it: {piece: millimetres off the `strap`} ((vertices, faces) of the
    belt worn) for each of `HUNG` (those in `pieces`, if given) whose shell stands more than `limit` off it. A shell that
    stands on another of its piece (a handset's aerial, a pouch's flap) is as far off as that one. A build is refused for
    any (`tailor.run`'s gates)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree

    def over(points, triangles, step=0.002):
        a, b, c = (np.asarray(points, float)[np.asarray(triangles, int)[:, k]] for k in range(3))
        long = np.maximum(np.linalg.norm(b - a, axis=1), np.maximum(np.linalg.norm(c - a, axis=1), np.linalg.norm(c - b, axis=1)))
        counts = np.clip(np.ceil(long / step), 1, 60).astype(int)
        found = []
        for n in np.unique(counts):
            k = counts == n
            found += [a[k] + (b[k] - a[k]) * (i / n) + (c[k] - a[k]) * (j / n) for i in range(n + 1) for j in range(n + 1 - i)]
        return np.concatenate(found)

    vertices, faces, roles = np.asarray(vertices, float), np.asarray(faces, int), np.asarray(roles)
    belt = over(*strap)
    tree = cKDTree(belt)
    low, high = belt[:, 2].min() - 0.02, belt[:, 2].max() + 0.02  # what touches the belt does so at its height: no more of a piece is read
    off = {}
    for piece, names in HUNG.items():
        mine = faces[np.isin(roles, [ROLES.index(name) for name in names])]
        if not len(mine) or (pieces is not None and piece not in pieces):
            continue
        size = int(mine.max()) + 1
        _, label = connected_components(coo_matrix((np.ones(3 * len(mine)), (mine.ravel(), np.roll(mine, 1, axis=1).ravel())), shape=(size, size)), directed=False)
        clouds = []
        for k in np.unique(label[mine[:, 0]]):
            shell = mine[label[mine[:, 0]] == k]
            near = shell[((vertices[shell][..., 2] > low) & (vertices[shell][..., 2] < high)).any(axis=1)]
            clouds.append((over(vertices, near) if len(near) else np.zeros((0, 3)), over(vertices, shell, 0.004)))
        gaps = [float(tree.query(near)[0].min()) if len(near) else np.inf for near, _ in clouds]
        stood = list(gaps)
        for k, gap in enumerate(gaps):  # off the belt itself: on a shell of its piece that is on it?
            if gap > limit:
                whole = cKDTree(clouds[k][1])
                stood[k] = min([gap] + [gaps[j] for j in range(len(clouds)) if j != k and gaps[j] <= limit and whole.query(clouds[j][1])[0].min() < 0.004])
        if max(stood) > limit:
            off[piece] = round(1000 * max(stood), 1)
    return off


def made(bones, worn, thigh, legs, pieces=PIECES, left=None, slack=0.0, sleeve=None, strap=None):
    """(vertices, faces, roles, marks) of the gear in body space over `worn` ((vertices, faces) of the shirt and
    trousers); `thigh` is the right trouser leg's (vertices, faces), which the holster's straps go round, and `legs`
    the legs' marks (`tailor.leg_marks`); `left` the left trouser leg's, which a leg pouch is strapped to; `slack` metres more the
    hip cloth and its sash hang clear of what is worn; `sleeve` the left upper arm's part, whose head a sling lies over; `strap` the belt it is
    worn with ((vertices, faces), `utility.made`'s), which every piece of `HUNG` hangs on (with none, where that belt is laid). `marks`: where each
    piece lies, for painting, and each point's weights on `BONES`."""
    centre = np.asarray(bones['belt_g'], float)[:3, 3]
    belt = centre - np.array([0.0, 0.0, utility.DRESS_DROP])  # the belt it is worn with lies on the waistband
    tall = float(landmarks(bones)['tall'])
    size = float(np.clip(tall / TALL, 0.75, 1.0))
    build = Builder(ROLES)
    marks = {'centre': centre, 'pouches': [], 'pieces': tuple(pieces)}
    face = _belt_face(worn, strap, centre, float(belt[2]))  # the belt's outer face, by the way out from its axis
    if 'pouches' in pieces:
        middle = centre + np.array([0.0, 0.0, RIG[0] * tall])
        at_radius = _hoop(build, middle, RIG[1], RIG[2], STRAP_OFF, worn, 'strap')
        (wide, high, deep), apart, flap, bevel = POUCH
        wide, high, deep, apart = wide * size, high * size, deep * size, apart * size
        marks['rig'] = float(middle[2])
        for k in (-1, 0, 1):
            at = k * apart / at_radius(0.0)
            frame = bag.frame_at(at)
            corner = middle + at_radius(at) * frame['out'] - frame['right'] * wide / 2 + frame['up'] * (high * 0.45)
            _box(build, corner, frame, (wide, high, deep), bevel * size, 'pouch')
            lid = corner + frame['up'] * 0.004 - frame['right'] * (flap[0] * size - wide) / 2 - frame['out'] * 0.001
            lid_size = (flap[0] * size, flap[1] * size, flap[2] * size)
            _box(build, lid, frame, lid_size, 0.006 * size, 'flap')
            marks['pouches'].append((frame, (corner, np.array([wide, high, deep])), (lid, np.asarray(lid_size, float))))
    if 'sling' in pieces:  # a strap slung across the body, taut over the left shoulder (`bag.strap_path`, the shoulder bag's)
        wide, thick, off, places, share, above_belt = SLING
        neck, shoulder = (np.asarray(bones[name], float)[:3, 3] for name in ('neck_g', 'lbicep_g'))
        lain = worn if sleeve is None else (np.concatenate([np.asarray(worn[0], float), np.asarray(sleeve[0], float)]),
                                            np.concatenate([np.asarray(worn[1], int), np.asarray(sleeve[1], int) + len(worn[0])]))
        ends = []
        for at in places:
            frame = bag.frame_at(at)
            origin = np.array([centre[0], centre[1], float(belt[2]) + above_belt])  # on the belt itself: `above_belt` is nothing
            distance, _ = lanyard.hits((origin + 0.8 * frame['out'])[None], -frame['out'][None], *worn)
            require(np.isfinite(distance[0]), 'Nothing is worn at the hip for the sling to end on')
            ends.append(origin + max(0.8 - float(distance[0]) + off, float(face(frame['out'])[0]) + 0.0003) * frame['out'])
        over = np.array([neck[0] + share * (shoulder[0] - neck[0]), neck[1], shoulder[2] + 0.4])
        distance, _ = lanyard.hits(over[None], np.array([[0.0, 0.0, -1.0]]), *lain)
        require(np.isfinite(distance[0]), 'Nothing is worn on the shoulder for the sling to lie on')
        path, outward, across = bag.strap_path(lain, ends[0], ends[1], over - np.array([0.0, 0.0, float(distance[0])]), width=wide, off=off, eased=False)
        for end in (0, -1):  # each end on the belt's own face: laid over the shirt bloused above it, it stood off the belt it is fixed to
            way = _unit((path[end] - centre) * np.array([1.0, 1.0, 0.0]))
            path[end] = np.array([centre[0], centre[1], path[end][2]]) + way * (float(face(way)[0]) + 0.0003)
        half = wide / 2
        corners = [build.add_points(c) for c in (path - half * across, path + half * across, path + half * across + thick * outward, path - half * across + thick * outward)]
        count = len(path)
        faces = []
        for a, b in zip(corners, corners[1:] + corners[:1]):
            faces += [(a[i], a[i + 1], b[i + 1]) for i in range(count - 1)] + [(a[i], b[i + 1], b[i]) for i in range(count - 1)]
        for end in (0, count - 1):
            faces += [(corners[0][end], corners[1][end], corners[2][end]), (corners[0][end], corners[2][end], corners[3][end])]
        _wound(build, faces, 'sling')
        marks['sling'] = (path, across, wide)
    hip, knee = float(np.asarray(bones['lthigh_g'])[2, 3]), float(np.asarray(bones['lshin_g'])[2, 3])
    top = float(belt[2]) - STRAP[0] / 2 - 0.001  # under the belt's lower edge
    if 'hip cloth' in pieces:
        front, rear, foot, thick, clear, rows, columns = CLOTH
        low = hip - foot * (hip - knee)
        angle = np.linspace(front, rear, columns)
        ways = np.stack([np.sin(angle), np.cos(angle), np.zeros(columns)], axis=1)
        heights = np.linspace(top, low, rows)
        grid = centre[None, None] * np.array([1.0, 1.0, 0.0]) + 0.05 * ways[None] + heights[:, None, None] * np.array([0.0, 0.0, 1.0])
        grid = _tucked(_hung(grid, centre, worn, thick, clear + slack), centre, face, top)
        share = ((top - heights) / (top - low))[:, None]
        radial = _unit((grid - centre) * np.array([1.0, 1.0, 0.0]))
        grid = grid + (0.004 * share * (1 + np.sin(np.linspace(0.4, 0.4 + 2.6 * np.pi, columns)))[None])[..., None] * radial  # it hangs in a few shallow folds, outward
        _sheet(build, grid, radial, thick, 'cloth')
        reach = float(np.linalg.norm((grid[rows // 2, columns // 2] - centre)[:2]))
        marks['cloth'] = (top, low, front, rear, reach)
        at, wide, above, thick, clear, rows, columns, fringe = SASH
        frame = bag.frame_at(at)
        low = knee + above
        across = np.linspace(-wide / 2, wide / 2, columns)
        heights = np.linspace(top, low, rows)
        origin = centre * np.array([1.0, 1.0, 0.0]) + 0.12 * frame['out']
        grid = origin[None, None] + across[None, :, None] * frame['right'] + heights[:, None, None] * np.array([0.0, 0.0, 1.0])
        grid = _hung(grid, centre, (np.concatenate([worn[0], np.concatenate(build.v)]), np.concatenate([worn[1], np.concatenate(build.f) + len(worn[0])])), thick, clear + slack)
        grid = _tucked(grid, centre, face, top)
        _sheet(build, grid, np.broadcast_to(frame['out'], grid.shape), thick, 'sash')
        marks['sash'] = (frame, origin, top, low, wide, fringe)
    if 'holster' in pieces:
        at, (wide, high, deep), below, off = HOLSTER
        frame = bag.frame_at(at)
        leg = legs['r']
        mouth = float(leg['hip'][2]) - below * size
        radius = bag.stood_off(worn, centre, frame, mouth, (wide, high, deep), off)
        corner = centre * np.array([1.0, 1.0, 0.0]) + radius * frame['out'] - frame['right'] * wide / 2 + frame['up'] * mouth
        _box(build, corner, frame, (wide, high, deep), 0.008, 'holster')
        (slide_w, slide_h, slide_d), (grip_w, grip_h, grip_d) = PISTOL
        slide = corner + frame['up'] * (slide_h - 0.004) - frame['right'] * (slide_w - wide) / 2 + frame['out'] * (deep - slide_d) / 2
        _box(build, slide, frame, PISTOL[0], 0.004, 'pistol')
        grip = slide + frame['up'] * (grip_h - 0.006) + frame['right'] * (slide_w - grip_w - 0.004) + frame['out'] * (slide_d - grip_d) / 2
        _box(build, grip, frame, PISTOL[1], 0.006, 'pistol')
        marks['holster'] = (frame, (corner, np.array([wide, high, deep])), mouth)
        marks.setdefault('bands', [])
        _thigh_straps(build, marks, leg, thigh, mouth, BANDS[0], size, 'band')
        # the strap from the belt down to the holster's back, hanging off the hip
        heights = np.linspace(float(belt[2]), mouth - 0.02, 7)
        probes = np.array([centre * np.array([1.0, 1.0, 0.0]) + np.array([0.0, 0.0, z]) for z in heights])
        found = np.nan_to_num(_round(probes, centre, np.tile(frame['out'], (len(probes), 1)), worn), nan=0.0)
        lie = np.maximum(found + STRAP_OFF + STRAP[1] + 0.001, np.linspace(0.0, radius - 0.002, len(heights)))
        lie = np.maximum.accumulate(lie)
        path = probes + lie[:, None] * frame['out']
        bag._strap(build, path, np.tile(frame['out'], (len(path), 1)), np.tile(frame['right'], (len(path), 1)), width=DROP, thick=0.003)
        marks['drop'] = (float(belt[2]), mouth)
    if 'leg pouch' in pieces:  # a flapped pouch strapped to the left thigh, as the holster is to the right
        require(left is not None, 'A leg pouch needs the left trouser leg it is strapped to')
        at, (wide, high, deep), below, off, flap, depths = LEG_POUCH
        wide, high, deep = wide * size, high * size, deep * size
        frame = bag.frame_at(at)
        leg = legs['l']
        top = float(leg['hip'][2]) - below * size
        over = (np.concatenate([np.asarray(worn[0], float), np.asarray(left[0], float)]), np.concatenate([np.asarray(worn[1], int), np.asarray(left[1], int) + len(worn[0])]))
        radius = bag.stood_off(over, centre, frame, top, (wide, high, deep), off)  # off the trouser leg itself, whatever `worn` holds
        corner = centre * np.array([1.0, 1.0, 0.0]) + radius * frame['out'] - frame['right'] * wide / 2 + frame['up'] * top
        _box(build, corner, frame, (wide, high, deep), 0.008 * size, 'legpouch')
        lid_size = (flap[0] * size + (wide - POUCH[0][0] * size), flap[1] * size, flap[2] * size)
        lid = corner + frame['up'] * 0.004 - frame['right'] * (lid_size[0] - wide) / 2 - frame['out'] * 0.001
        _box(build, lid, frame, lid_size, 0.006 * size, 'legflap')
        marks['pouches'].append((frame, (corner, np.array([wide, high, deep])), (lid, np.asarray(lid_size, float))))
        marks.setdefault('bands', [])
        _thigh_straps(build, marks, leg, left, top, depths, size, 'legband')
    if 'bullets' in pieces:
        wide, thick, under, _ = BULLETS
        middle = belt - np.array([0.0, 0.0, under])
        _hoop(build, middle, wide, thick, STRAP_OFF, worn, 'bullets')
        marks['bullets'] = float(middle[2])
    if 'vials' in pieces:
        size_of, where, under, off = VIALS
        size_of = tuple(value * size for value in size_of)
        marks['vials'] = []
        for at in where:
            top = float(belt[2]) - under
            frame, corner, _ = _hang(worn, strap, centre, at, float(belt[2]), top, size_of[:2])
            _box(build, corner, frame, size_of, 0.009 * size, 'vial')
            marks['vials'].append((frame, (corner, np.asarray(size_of, float))))
    if 'tusks' in pieces:
        marks['tusks'] = []
        for at, long, half in TUSKS:
            top = float(belt[2]) - 0.008  # its root on the strap's lower 6 mm
            long, half = long * size, half * size
            frame, corner, _ = _hang(worn, strap, centre, at, float(belt[2]), top, (2 * half, long))
            root = corner + frame['right'] * half + frame['out'] * 0.7 * half
            _horn(build, root, frame, long, half, np.sign(at), 'tusk')
            marks['tusks'].append((root, long))
    over_belt = float(belt[2]) + STRAP[0] / 2  # the belt's upper edge
    flat = centre * np.array([1.0, 1.0, 0.0])
    if 'belt pouches' in pieces:
        (wide, high, deep), where, above, off, flap = BELT_POUCH
        wide, high, deep = wide * size, high * size, deep * size
        for at in where:
            frame, corner, _ = _hang(worn, strap, centre, at, float(belt[2]), over_belt + above, (wide, high))
            _box(build, corner, frame, (wide, high, deep), 0.007 * size, 'hippouch')
            lid_size = (flap[0] * size, flap[1] * size, flap[2] * size)
            lid = corner + frame['up'] * 0.004 - frame['right'] * (lid_size[0] - wide) / 2 - frame['out'] * 0.001
            _box(build, lid, frame, lid_size, 0.006 * size, 'hipflap')
            marks['pouches'].append((frame, (corner, np.array([wide, high, deep])), (lid, np.asarray(lid_size, float))))
    if 'tools' in pieces:  # an open holder, a spanner, a driver and a hammer's handle standing out of its mouth
        at, (wide, high, deep), off, tools = TOOLS
        wide, high, deep = wide * size, high * size, deep * size
        frame, corner, plumb = _hang(worn, strap, centre, at, float(belt[2]), over_belt - 0.004, (wide, high))
        _box(build, corner, frame, (wide, high, deep), 0.006 * size, 'toolpouch')
        marks['tools plumb'] = plumb['up']  # the tools stand plumb in its mouth: leant with the holder, their tops went into the wearer's side
        marks['tools'] = (frame, (corner, np.array([wide, high, deep])), [])
        for across, stands, shaft, head in tools:
            across, stands = across * size, stands * size
            foot = corner + frame['right'] * (across - shaft / 2) + plumb['up'] * stands + frame['out'] * (deep - 0.008) / 2
            _box(build, foot, plumb, (shaft, stands + 0.03, 0.008), 0.002, 'tool')
            if head > shaft:  # its head, across the shaft's top
                _box(build, foot + plumb['up'] * 0.002 - plumb['right'] * (head - shaft) / 2, plumb, (head, 0.016, 0.008), 0.003, 'tool')
            marks['tools'][2].append((float((foot - corner) @ frame['right']), float(stands), float(shaft), float(head)))
    if 'radio' in pieces:  # a handset in its clip, its aerial standing over it
        at, (wide, high, deep), above, off, (aerial, stands) = RADIO
        frame, corner, _ = _hang(worn, strap, centre, at, float(belt[2]), over_belt + above, (wide, high))
        _box(build, corner, frame, (wide, high, deep), 0.005, 'radio')
        _box(build, corner + frame['up'] * stands + frame['right'] * 0.006 + frame['out'] * (deep - aerial) / 2, frame, (aerial, stands + 0.004, aerial), 0.002, 'radio')
        marks['radio'] = (frame, (corner, np.array([wide, high, deep])))
    if 'rag' in pieces:  # a cloth pulled through the belt: gathered under it, hanging wider down the hip
        at, wide, long, thick, clear, rows, columns, gathered = RAG
        frame = bag.frame_at(at)
        top = float(belt[2]) - STRAP[0] / 2 - 0.001  # under the belt's lower edge
        low = top - long * size
        heights = np.linspace(top, low, rows)
        share = ((top - heights) / (top - low))[:, None]
        across = np.linspace(-wide / 2, wide / 2, columns)[None] * (gathered + (1.0 - gathered) * share ** 0.6)
        origin = flat + 0.12 * frame['out']
        grid = origin[None, None] + across[..., None] * frame['right'] + heights[:, None, None] * np.array([0.0, 0.0, 1.0])
        grid = _hung(grid, centre, (np.concatenate([worn[0], np.concatenate(build.v)]), np.concatenate([worn[1], np.concatenate(build.f) + len(worn[0])])) if build.v else worn,
                     thick, clear + slack)
        grid = _tucked(grid, centre, face, top)
        grid = grid + (0.003 * share * np.sin(np.linspace(0.3, 0.3 + 2.2 * np.pi, columns))[None])[..., None] * frame['out']  # it hangs in a fold or two
        _sheet(build, grid, np.broadcast_to(frame['out'], grid.shape), thick, 'rag')
        marks['rag'] = (frame, origin, top, low, wide)
    require(build.v, 'A gear belt has at least one of its pieces: ' + ', '.join(PIECES))
    v, f, roles = build.mesh()
    marks['weights'] = weights(v, f, roles, marks, bones)
    return v, f, roles, marks


def weights(v, f, roles, marks, bones):
    """(vertices, `BONES`) each point's weights: the pouches and their strap on the chest; the hip cloth and the sash
    on the hips at the belt, passed to the left thigh about its joint (`HANG`); the holster, its pistol and its straps
    on the right thigh, the strap down from the belt passing from the pelvis to it."""
    v, f, roles = np.asarray(v, float), np.asarray(f, int), np.asarray(roles)
    out = np.zeros((len(v), len(BONES)))
    of = lambda *names: np.isin(np.arange(len(v)), np.unique(f[np.isin(roles, [ROLES.index(name) for name in names])]))
    out[of('strap', 'pouch', 'flap', 'sling'), BONES.index('torso_g')] = 1.0
    hung = of('cloth', 'sash', 'rag')
    if hung.any():  # on the hips down to the left hip's joint, then passed to the left thigh (`HANG`)
        hip, knee = float(np.asarray(bones['lthigh_g'])[2, 3]), float(np.asarray(bones['lshin_g'])[2, 3])
        share = _smooth(hip + HANG[0] * (hip - knee), hip - HANG[1] * (hip - knee), v[hung, 2])
        out[hung, BONES.index('pelvis_g')] = 1.0 - share
        out[hung, BONES.index('lthigh_g')] = share
    out[of('holster', 'pistol', 'band'), BONES.index('rthigh_g')] = 1.0
    out[of('legpouch', 'legflap', 'legband'), BONES.index('lthigh_g')] = 1.0
    out[of('bullets', 'vial', 'tusk', 'hippouch', 'hipflap', 'toolpouch', 'tool', 'radio'), BONES.index('pelvis_g')] = 1.0  # hung from the belt: they ride the hips
    drop = of('webbing')
    if drop.any():
        high, low = marks['drop']
        share = _smooth(low, high - 0.02, v[drop, 2])  # 0 at the mouth, 1 at the belt
        out[drop, BONES.index('pelvis_g')] = share
        out[drop, BONES.index('rthigh_g')] = 1.0 - share
    return out


def normals_of(v, f, roles):
    """A unit normal per vertex, each role lit as its own surface."""
    normals = np.tile([0.0, 0.0, 1.0], (len(v), 1))
    for k in range(len(ROLES)):
        mine = roles == k
        if mine.any():
            used = np.unique(f[mine])
            normals[used] = export.vertex_normals(v, f[mine])[used]
    return normals


def _threads(points, picked, shade, layer, mine, wear, seed):
    """`shade` and `layer` with a woven band's threads drawn on the texels `mine`, each by `picked` (`motif.woven`),
    worn as the brief's `wear` has it (`motif.worn`)."""
    picked, tint = motif.worn(points, picked, [value for _, value in THREAD], wear, seed)
    for k, (channel, _) in enumerate(THREAD):
        layer = np.where(mine & (picked == k), export.LAYERS[channel], layer)
    return np.where(mine, tint, shade), layer


def _buckle(across, up):
    """Where a buckle is drawn about its middle: its frame and its prong."""
    half_w, half_h, frame = BUCKLE
    inside = (np.abs(across) < half_w) & (np.abs(up) < half_h)
    return inside & ((np.abs(across) > half_w - frame) | (np.abs(up) > half_h - frame) | (np.abs(across) < 0.0013))


def paint(points, roles, normals, marks, wear=0.5, opened=None):
    """(shade, layer, height, rough) per texel of the gear: stitched leather pouches, each flap closed by a strap and
    a snap; a plain cloth with a woven band along its foot, and a sash woven all down, fringed; a holster of a coarse
    black nylon with its retention strap, the pistol's slide and grip in it; webbing straps."""
    role = lambda *names: np.isin(roles, [ROLES.index(name) for name in names])
    count = len(points)
    shade = LEATHER + 8 * (texture.grain(points, 0.006, seed=701) - 0.5)
    height = 0.00009 * texture.grain(points, 0.0011, seed=703)
    layer = np.full(count, export.LAYERS['leather1'])
    rough = np.full(count, ROUGH)
    centre = marks['centre']
    around = np.arctan2(points[:, 0] - centre[0], points[:, 1] - centre[1])
    reach = np.hypot(points[:, 0] - centre[0], points[:, 1] - centre[1])
    snap = np.zeros(count, bool)
    if 'rig' in marks:  # the pouches' strap: stitched along both edges
        across = np.abs(points[:, 2] - marks['rig'])
        strap = role('strap')
        shade -= STITCHED * strap * _stitches(across - (RIG[1] / 2 - 0.004), around * reach)
        shade += 10 * strap * (np.abs(normals[:, 2]) > 0.7)
    for frame, body, flap in marks['pouches']:
        local, on_body = _box_local(points, body, frame)
        flap_local, on_flap = _box_local(points, flap, frame)
        mine, lid = role('pouch', 'legpouch', 'hippouch') & on_body, role('flap', 'legflap', 'hipflap') & on_flap
        facing = mine & (local[:, 2] > body[1][2] - 0.002)
        shade -= STITCHED * facing * _stitches(_box_edge(local, body[1]) - 0.005, local[:, 0] + local[:, 1])
        below = local[:, 1] - (flap[1][1] - 0.004)
        shade -= 38 * mine * (below > 0) * (1 - _smooth(0.0, 0.012, below))  # the flap's shade on the pouch
        lid_face = lid & (flap_local[:, 2] > flap[1][2] - 0.002)
        shade -= STITCHED * lid_face * _stitches(_box_edge(flap_local, flap[1]) - 0.004, flap_local[:, 0] + flap_local[:, 1])
        tab = np.abs(flap_local[:, 0] - flap[1][0] / 2)  # a strap down the flap's middle and on down the pouch to its snap
        on_tab = (lid_face & (tab < 0.009)) | (facing & (np.abs(local[:, 0] - body[1][0] / 2) < 0.009) & (local[:, 1] < body[1][1] * 0.72))
        shade -= 14 * on_tab
        height += 0.0006 * on_tab
        snap |= facing & _buckle(local[:, 0] - body[1][0] / 2, local[:, 1] - body[1][1] * 0.62)  # the strap's buckle
        shade -= 14 * (mine | lid)  # a darker hide than the belt's
        for part, loc, box in ((mine, local, body[1]), (lid, flap_local, flap[1])):
            shade += 12 * part * (np.max(np.abs(normals @ np.stack([frame['right'], frame['up'], frame['out']]).T), axis=1) < 0.93)  # its edges rubbed pale
    if 'sling' in marks:  # the sling: a darker hide stitched along both edges, studded down its middle, a buckle on the chest
        from scipy.spatial import cKDTree
        path, way_across, wide = marks['sling']
        sling = role('sling')
        _, near = cKDTree(path).query(points)
        along = _unit(np.gradient(path, axis=0))
        run = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        ran = run[near] + np.einsum('ij,ij->i', points - path[near], along[near])
        off = np.einsum('ij,ij->i', points - path[near], way_across[near])
        shade -= 12 * sling
        shade -= STITCHED * sling * _stitches(np.abs(off) - (wide / 2 - 0.004), ran)
        snap |= sling & (np.hypot(np.mod(ran, 0.036) - 0.018, off) < 0.003) & (np.abs(ran - 0.30 * run[-1]) > 0.03)
        snap |= sling & _buckle(off, ran - 0.30 * run[-1])
    cloth = role('cloth')
    if 'cloth' in marks:
        top, low, front, rear, far = marks['cloth']
        weave = np.sin(2 * np.pi * (points[:, 2] + 0.5 * around * far) / 0.0021)
        shade = np.where(cloth, CLOTH_SHADE + 3 * weave + 4 * (texture.grain(points, 0.008, seed=705) - 0.5), shade)
        height = np.where(cloth, 0.0001 * weave, height)
        layer = np.where(cloth, export.LAYERS['cloth1'], layer)
        up = points[:, 2] - low
        band = cloth & (up < BORDER)
        picked = motif.woven((around - rear) * far, up, BORDER, 'border')
        shade, layer = _threads(points, picked, shade, layer, band, wear, 721)
        shade -= SEAM_LINE * cloth * _band(up - BORDER - 0.001, 0.0006)
        shade -= STITCHED * cloth * _stitches(np.minimum(np.abs(around - front), np.abs(around - rear)) * far - 0.006, points[:, 2])
    sash = role('sash')
    if 'sash' in marks:
        frame, origin, top, low, wide, fringe = marks['sash']
        across = (points - origin) @ frame['right'] + wide / 2
        down = top - points[:, 2]
        picked = motif.woven(down, across, wide)
        layer = np.where(sash, export.LAYERS['cloth1'], layer)
        shade, layer = _threads(points, picked, shade, layer, sash, wear, 723)
        height = np.where(sash, 0.00012 * np.sin(2 * np.pi * down / 0.003), height)
        tassel = sash & (points[:, 2] - low < fringe)  # its fringe: strands of the band's first colour, the cloth's dark between them
        strand = np.mod(across, 0.0072) < 0.0044
        layer = np.where(tassel, np.where(strand, export.LAYERS['cloth2'], export.LAYERS['cloth1']), layer)
        shade = np.where(tassel, np.where(strand, THREAD[1][1] - 26 * (np.mod(across, 0.0072) < 0.0012), 30.0), shade)
        shade -= SEAM_LINE * 1.5 * sash * _band(points[:, 2] - low - fringe, 0.0012)
    holster = role('holster')
    if 'holster' in marks:
        frame, body, mouth = marks['holster']
        local, _ = _box_local(points, body, frame)
        nylon = np.sin(2 * np.pi * local[:, 0] / 0.0024) * np.sin(2 * np.pi * local[:, 1] / 0.0024)
        layer = np.where(holster, export.LAYERS['cloth1'], layer)
        shade = np.where(holster, 52 + 4 * nylon + 4 * (texture.grain(points, 0.006, seed=707) - 0.5), shade)
        height = np.where(holster, 0.00012 * nylon, height)
        facing = holster & (local[:, 2] > body[1][2] - 0.002)
        shade -= STITCHED * facing * _stitches(_box_edge(local, body[1]) - 0.006, local[:, 0] + local[:, 1])
        keeper = facing & (np.abs(local[:, 1] - 0.032) < 0.010)  # the retention strap across its mouth, snapped at its front
        shade += 16 * keeper
        height += 0.0007 * keeper
        snap |= keeper & (np.hypot(local[:, 0] - 0.014, local[:, 1] - 0.032) < 0.005)
        shade += 14 * holster * (np.max(np.abs(normals @ np.stack([frame['right'], frame['up'], frame['out']]).T), axis=1) < 0.93)
        pistol = role('pistol')
        layer = np.where(pistol, export.LAYERS['metal2'], layer)
        lit = np.clip(normals @ _unit(np.array([0.4, 0.5, 0.75])), 0.0, 1.0)
        shade = np.where(pistol, 96 + 70 * lit ** 3 - 22 * (np.mod(local[:, 0], 0.004) < 0.0016) * (local[:, 1] < -0.012), shade)
        height = np.where(pistol, 0.0, height)
        rough = np.where(pistol, 0.38, rough)
    brass = np.zeros(count, bool)
    if 'bullets' in marks:  # a leather belt, a cartridge in each of its loops: brass, round, its bullet below
        mine = role('bullets')
        up = points[:, 2] - marks['bullets']
        place = np.mod(around * reach, BULLETS[3]) / BULLETS[3]
        round_ = np.sin(np.pi * np.clip((place - 0.12) / 0.76, 0.0, 1.0))
        outward = normals[:, 0] * np.sin(around) + normals[:, 1] * np.cos(around) > 0.3
        brass = mine & outward & (np.abs(up) < BULLETS[0] * 0.42) & (round_ > 0.05)
        loop = mine & outward & (np.abs(up - 0.003) < 0.0055)
        shade = np.where(brass, np.where(up < -0.006, 122.0, 150.0) + 80 * round_ ** 2, shade)
        height = np.where(brass, 0.0040 * round_, height)
        rough = np.where(brass, 0.36, rough)
        shade = np.where(loop, LEATHER - 26 + 10 * round_, shade)
        height = np.where(loop, 0.0046 * np.maximum(round_, 0.15), height)
        brass &= ~loop
        shade -= STITCHED * mine * ~brass * ~loop * _stitches(BULLETS[0] / 2 - 0.004 - np.abs(up), around * reach)
    for index, (frame, body) in enumerate(marks.get('vials', ())):  # a glass vial: a metal cap, a bright liquid, a strap round its neck
        local, on_body = _box_local(points, body, frame)
        mine = role('vial') & on_body
        cap = mine & (local[:, 1] < 0.014)
        loop = mine & (np.abs(local[:, 1] - 0.021) < 0.0045)
        liquid = mine & ~cap & ~loop
        glint = np.clip(normals @ _unit(np.array([0.5, 0.4, 0.6])), 0.0, 1.0) ** 6
        shade = np.where(liquid, np.where(local[:, 1] < 0.034, 120.0, 196.0) + 50 * glint, shade)
        layer = np.where(liquid, export.LAYERS['cloth2' if index % 2 == 0 else 'leather2'], layer)
        height = np.where(mine, 0.0, height) + 0.0008 * loop
        rough = np.where(liquid, 0.25, rough)
        snap |= cap
        shade = np.where(loop, LEATHER - 20.0, shade)
    for root, long in marks.get('tusks', ()):  # bone: pale, streaked along its length, stained at its root, a thong round it
        down = root[2] - points[:, 2]
        mine = role('tusk') & (np.hypot(points[:, 0] - root[0], points[:, 1] - root[1]) < long) & (down > -0.01) & (down < long + 0.01)
        streak = texture.grain(points * np.array([5.0, 5.0, 0.6]), 0.004, seed=741)
        shade = np.where(mine, 196 + 18 * (streak - 0.5) - 40 * (1 - _smooth(0.0, 0.035, down)) - 14 * _smooth(0.6 * long, long, down), shade)
        layer = np.where(mine, export.LAYERS['leather2'], layer)
        height = np.where(mine, 0.00025 * streak, height)
        rough = np.where(mine, 0.55, rough)
        thong = mine & (np.abs(down - 0.012) < 0.004)
        shade = np.where(thong, LEATHER - 24.0, shade)
        layer = np.where(thong, export.LAYERS['leather1'], layer)
        height += 0.0008 * thong
    steel = np.zeros(count, bool)
    if 'tools' in marks:  # the holder: a stitched hide, open at its top, a rivet at each upper corner; the tools steel, a driver's grip dark
        frame, body, tools = marks['tools']
        local, on_body = _box_local(points, body, frame)
        mine = role('toolpouch') & on_body
        facing = mine & (local[:, 2] > body[1][2] - 0.002)
        shade -= 14 * mine
        shade -= STITCHED * facing * _stitches(_box_edge(local, body[1]) - 0.005, local[:, 0] + local[:, 1])
        shade -= 30 * mine * (local[:, 1] < 0.004)  # its mouth, in shade
        snap |= facing & (np.hypot(np.abs(local[:, 0] - body[1][0] / 2) - (body[1][0] / 2 - 0.009), local[:, 1] - 0.011) < 0.0032)
        shade += 12 * mine * (np.max(np.abs(normals @ np.stack([frame['right'], frame['up'], frame['out']]).T), axis=1) < 0.93)
        steel = role('tool')
        rise = (points - body[0]) @ marks.get('tools plumb', frame['up'])  # metres over the holder's mouth, as the tools stand
        lit = np.clip(normals @ _unit(np.array([0.4, 0.5, 0.75])), 0.0, 1.0)
        shade = np.where(steel, 112 + 80 * lit ** 3 + 10 * (texture.grain(points, 0.003, seed=751) - 0.5), shade)
        grip = steel & (np.abs(local[:, 0] - tools[1][0] - tools[1][2] / 2) < tools[1][3] / 2 + 0.002) & (rise > 0.004) & (rise < tools[1][1] + 0.004)  # the driver's
        shade = np.where(grip, 62.0 + 10 * (np.mod(local[:, 1], 0.004) < 0.002), shade)
        layer = np.where(steel, export.LAYERS['metal2'], layer)
        layer = np.where(grip, export.LAYERS['cloth2'], layer)
        height = np.where(steel, 0.0, height)
        rough = np.where(steel & ~grip, 0.36, rough)
    radio = role('radio')
    if 'radio' in marks:  # a moulded black case: a speaker's slots, a dial and a small lit window over them
        frame, body = marks['radio']
        local, on_body = _box_local(points, body, frame)
        facing = radio & on_body & (local[:, 2] > body[1][2] - 0.002)
        shade = np.where(radio, 50 + 6 * (texture.grain(points, 0.004, seed=753) - 0.5), shade)
        layer = np.where(radio, export.LAYERS['cloth1'], layer)
        height = np.where(radio, 0.0, height)
        rough = np.where(radio, 0.5, rough)
        slots = facing & (local[:, 1] > 0.046) & (local[:, 1] < 0.082) & (np.abs(local[:, 0] - body[1][0] / 2) < body[1][0] / 2 - 0.008) & (np.mod(local[:, 1], 0.006) < 0.0026)
        shade -= 22 * slots
        height -= 0.0005 * slots
        window = facing & (local[:, 1] > 0.014) & (local[:, 1] < 0.034) & (np.abs(local[:, 0] - body[1][0] / 2) < body[1][0] / 2 - 0.009)
        shade = np.where(window, 168.0 - 40 * (np.mod(local[:, 1], 0.005) < 0.0015), shade)
        layer = np.where(window, export.LAYERS['leather2'], layer)
        rough = np.where(window, 0.25, rough)
        snap |= radio & on_body & (np.hypot(local[:, 0] - (body[1][0] - 0.010), local[:, 1] - 0.006) < 0.0045)
        shade += 16 * radio * ~window * (np.max(np.abs(normals @ np.stack([frame['right'], frame['up'], frame['out']]).T), axis=1) < 0.93)
    rag = role('rag')
    if 'rag' in marks:  # a shop rag: a loose plain weave, two stripes woven across its foot, hemmed; its grime is the wear's below
        frame, origin, top, low, wide = marks['rag']
        up = points[:, 2] - low
        across = (points - origin) @ frame['right']
        weave = np.sin(2 * np.pi * points[:, 2] / 0.0026) * np.sin(2 * np.pi * across / 0.0026)
        shade = np.where(rag, RAG_SHADE + 5 * weave + 6 * (texture.grain(points, 0.008, seed=755) - 0.5), shade)
        height = np.where(rag, 0.00012 * weave, height)
        layer = np.where(rag, export.LAYERS['cloth2'], layer)
        bars = rag & ((np.abs(up - 0.030) < 0.005) | (np.abs(up - 0.046) < 0.0025))
        shade = np.where(bars, RAG_SHADE - 62.0, shade)
        shade -= STITCHED * rag * _stitches(up - 0.006, across)
    webbing = role('band', 'webbing', 'legband')
    ribs = 0.5 + 0.5 * np.sin(2 * np.pi * points[:, 2] / 0.0028)
    shade = np.where(webbing, WEBBING + 8 * (ribs - 0.5) + 4 * (texture.grain(points, 0.004, seed=709) - 0.5), shade)  # black webbing
    height = np.where(webbing, 0.0002 * ribs, height)
    layer = np.where(webbing, export.LAYERS['cloth1'], layer)
    for axis, level, wound in marks.get('bands', ()):  # each thigh strap's buckle, on the thigh's front
        snap |= role(wound) & (normals[:, 1] > 0.6) & _buckle(points[:, 0] - axis[0], points[:, 2] - level)
    layer = np.where(snap | brass, export.LAYERS['metal1'], layer)
    shade = np.where(snap, 198.0, shade)
    height += 0.0012 * snap
    rough = np.where(snap, 0.4, rough)
    if opened is not None:
        shade *= 1.0 - AO_DARK * (1.0 - np.clip(opened, 0.0, 1.0))
    # worn (user, 2026-12-22: "looks too clean and crisp too. Outfits need to look at least a little worn and more natural"): the black cloth fades and
    # gathers dust as any other does, its wear no longer evened away; the leather is scratched and rubbed pale on what stands proud
    soft = ~snap & ~brass & ~steel & ~role('pistol', 'vial', 'tusk')
    dark = layer == export.LAYERS['cloth1']
    shade += soft * wear * (16 * (texture.grain(points, 0.03, seed=711) - 0.5) + 6 * (texture.grain(points, 0.004, seed=713) - 0.5))
    shade += soft * wear * WEATHER * np.where(dark, 0.5, 0.7) * weathered(points, normals, 715, fade=6.0, spots=4.0)  # few small stains: evenly scattered they read as dots
    crumple = texture.grain(points, 0.021, seed=725) - 0.5  # cloth that has been sat on and slept in
    shade += (cloth | sash | rag) * wear * 12 * crumple
    height += (cloth | sash | rag) * wear * 0.0016 * crumple
    shade -= rag * wear * 70 * _smooth(0.42, 0.74, texture.grain(points, 0.034, seed=757))  # a rag is what the grease is wiped on
    hem = (cloth | sash) * (1 - _smooth(0.0, 0.14, points[:, 2] - (marks['cloth'][1] if 'cloth' in marks else 0.0)))  # the street's dust at the hem, pale on black
    shade += wear * 22 * hem * texture.grain(points, 0.012, seed=717)
    hide = role('strap', 'pouch', 'flap', 'legpouch', 'legflap', 'sling', 'hippouch', 'hipflap', 'toolpouch') & ~snap
    scratch = _smooth(0.80, 0.86, texture.grain(points * np.array([1.0, 1.0, 7.0]), 0.006, seed=727)) + _smooth(0.82, 0.88, texture.grain(points * np.array([6.0, 6.0, 1.0]), 0.006, seed=729))
    shade += hide * wear * 26 * np.clip(scratch, 0.0, 1.0)
    shade -= hide * wear * 20 * _smooth(0.55, 0.85, texture.grain(points, 0.018, seed=731))  # handled dark in patches
    scuff = (holster | webbing | radio) * _smooth(0.70, 0.90, texture.grain(points, 0.011, seed=733))
    shade += wear * 24 * scuff
    return np.clip(np.round(shade), texture.SHADES[0], texture.SHADES[1]).astype(int), layer, height, rough
