"""The utility belt (2026-12-05), as the street vendor's design has it, on the belt slot over the bib apron: a leather strap with a metal
buckle, a payment reader's pouch on the right front, a holder on the left front with a red and a yellow sauce bottle
in it, a towel hung from the strap on the left hip and a pack on the right hip. Rigid on the belt's bone but the
towel, a danglymesh whose lower three quarters swing (user 2026-12-05, `bib.write_belt`); it hangs over the hip and
thigh from where it loops over the strap (`hang`).

Channels: the strap and pouches in the first leather, the towel in the second (a spare channel: it is cloth), the red
bottle and the towel's stripes in the first cloth, the yellow bottle in the second, the reader's face and the pouches'
snaps in the first metal, the buckle and the pack's clip in the second.

A design (`design`) says which of the pieces hang on it; the bartender's leather belt (2026-12-09) has a bottle opener
and, over the leather apron, a tucked towel weighted with the apron's skirt instead of swinging (`bib.write_belt`)."""

import numpy as np

from tools.armorkit import export, texture
from .tailor import (WEATHER, weathered, AO_DARK, FLAP, FLAP_BEVEL, PACK, PACK_AT, PACK_BEVEL, ROUGH, SEAM_LINE, SHADE, STITCHED, STRAP, STRAP_OFF, Builder,
                     _band, _box_edge, _box_local, _round, _smooth, _stitches, _unit, relief, rounded_box, texels)
from tools.armorkit.registry import require

ROLES = ('strap', 'reader', 'holder', 'pack', 'red', 'yellow', 'towel', 'opener', 'buckle')  # appended only
BUCKLE = (0.046, 0.038, 0.006, 0.0045)  # metres: a dress belt's frame buckle, wide, tall and thick, and its frame's width
PROUD = (0.0, 0.003, 0.005)  # metres a dress belt's buckle is thicker, the least that leaves it clear of the wearer's shirt (a Fit Troll's own belly leans over it)
LOOPS = (np.radians(28), np.radians(82), np.radians(150), np.radians(180))  # round the waist from the front, either side: where
# the trousers' belt loops cross a dress belt (the last, behind, once); `LOOP` their half width
LOOP = 0.006
DRESS_DARK = 35  # shades a dress belt's leather is drawn below the utility belt's: a brown row then reads chocolate, not khaki (`bib.LEATHER_DARK`)
LOOP_SHADE = 72  # the trousers' loops over a dress belt, as the dress trousers are drawn (`tailor.DRESS_SHADE`, `tailor.EVEN`)
DRESS_DROP = 0.024  # metres a dress belt's middle lies below the waist's joint: on the trousers' waistband, the tucked shirt bloused over its top
PIECES = ('reader', 'holder', 'bottles', 'towel')  # the street vendor's: the reader's pouch with the pack, the holder, its bottles, the towel
OPENER = (np.radians(38), (0.028, 0.110, 0.003), 0.004, (0.020, 0.020, 0.004))  # a bottle opener on a ring: round the waist from the
# front, its plate wide, long and thick, how far it hangs off what is under it, and its ring
AROUND = 64
READER = (np.radians(32), (0.085, 0.105, 0.036), (0.089, 0.034, 0.041))  # round the waist from the front (+x is the wearer's right); the pouch and its flap
HOLDER = (np.radians(-36), (0.082, 0.070, 0.044))  # an open pouch on the left front
BOTTLE = (0.0155, 0.115, 0.024, 0.006)  # metres: a sauce bottle's radius, its body's height, its nozzle's height and tip radius
TOWEL = (np.radians(-80), 0.11, 0.30, 0.004)  # where it hangs round the waist, its width, its length below the strap, its thickness
TOWEL_ON_APRON = (np.radians(-46), 0.14, 0.27)  # over a stiff leather apron: on the front of the hip over the skirt's side,
# wider, its width and length; weighted with the skirt under it so it swings with the thigh (bartender, 2026-12-09:
# hung on the belt alone the walking thigh pushed the skirt through it). All of it over the skirt, which wraps
# `bib.SPAN` (70 degrees) round: at -58 its back corner reached past the skirt onto the trousers and the thigh came
# through it there
TOWEL_LEG = 0.643  # metres from the Human male's waist to his knee: on a shorter leg (a Dwarf's) the towel is shorter
# and narrower by as much, where its hem reached the thighs' swing and kicked out (2026-12-09)
TOWEL_ROWS, TOWEL_COLUMNS = 20, 9
TUCK = (0.42, 0.40, 0.012, 0.22, 13)  # a tucked towel (`tucked`): its width under the strap, the share of its length it fans
# out over, metres its roll over the strap stands out, how much longer its outer corner hangs, its columns
TOWEL_CLEAR = 0.010  # metres the towel's inside keeps off what is worn under it
TOWEL_CLEAR_ON_APRON = 0.022  # over a leather apron's side, which the thigh swings out: at 1 cm it came through (2026-12-09)
TOWEL_SWING = (0.25, 6.0, 4.0, 0.05)  # the fixed top's share of its length, then the danglymesh's period, tightness and
# displacement (user 2026-12-05: "the towel looks stiff"; the bottom three quarters swing; a stock coat has 6, 5, 0.03)


def _wound(build, faces, role):
    faces = np.asarray(faces, int)
    v = np.concatenate(build.v)
    a, b, c = (v[faces[:, k]] - v[faces].reshape(-1, 3).mean(axis=0) for k in range(3))
    if np.einsum('ij,ij->i', a, np.cross(b, c)).sum() < 0:
        faces = faces[:, ::-1]
    build.add_faces(faces, role)


def _boxed(build, corner, frame, size, bevel, role):
    v, f = rounded_box(corner, frame['right'], frame['up'], frame['out'], size, bevel, middle=False)  # with the apron, within one accessory's budget
    _wound(build, build.add_points(v)[f], role)


def _frame(at):
    out = np.array([np.sin(at), np.cos(at), 0.0])
    return {'right': np.cross(out, [0.0, 0.0, 1.0]), 'up': np.array([0.0, 0.0, 1.0]), 'out': out}


def _bottle(build, base, role, turns=20):
    """A squeeze bottle standing at `base` (its bottom's middle): a rounded body, a shoulder, a cone nozzle."""
    radius, tall, nozzle, tip = BOTTLE
    heights = [0.0, 0.004, tall * 0.5, tall - 0.012, tall - 0.004, tall, tall + 0.004, tall + nozzle]
    radii = [radius * 0.85, radius, radius, radius, radius * 0.7, radius * 0.45, radius * 0.4, tip]
    angle = np.arange(turns) * 2 * np.pi / turns
    rings = [build.add_points(base + np.column_stack([r * np.cos(angle), r * np.sin(angle), np.full(turns, h)])) for h, r in zip(heights, radii)]
    poles = build.add_points([base, base + np.array([0.0, 0.0, tall + nozzle + 0.002])])
    faces = []
    for a, b in zip(rings[:-1], rings[1:]):
        faces += [(a[i], a[(i + 1) % turns], b[(i + 1) % turns]) for i in range(turns)] + [(a[i], b[(i + 1) % turns], b[i]) for i in range(turns)]
    faces += [(poles[0], rings[0][(i + 1) % turns], rings[0][i]) for i in range(turns)]
    faces += [(poles[1], rings[-1][i], rings[-1][(i + 1) % turns]) for i in range(turns)]
    _wound(build, faces, role)


def made(bones, worn, pieces=PIECES, towel=None, dress=False, proud=0.0):
    """(vertices, faces, roles, marks) of the utility belt in body space over `worn` ((vertices, faces) of what is worn
    at the waist, the apron with it); `marks` where each pouch lies, for painting. `pieces` is what hangs on the strap
    (the design's belt, `design`): the reader's pouch with the pack, the holder, its bottles, the towel, a bottle opener;
    none of them, a plain belt and its buckle. `towel` is (where round the waist, width, length) when not `TOWEL`'s.
    `dress`: a dress belt worn in the trousers' loops with no apron under it (the office worker, 2026-12-16): its strap
    `DRESS_DROP` below the waist's joint, on the waistband, a frame buckle of its own standing on its front
    (`BUCKLE`, `proud` thicker) and the trousers' loops drawn over it (`LOOPS`)."""
    centre = np.asarray(bones['belt_g'], float)[:3, 3] - (np.array([0.0, 0.0, DRESS_DROP]) if dress else 0.0)
    angle = np.arange(AROUND) * 2 * np.pi / AROUND
    ways = np.stack([np.sin(angle), np.cos(angle), np.zeros(AROUND)], axis=1)
    height, thick = STRAP
    rows = centre[2] + np.linspace(-height / 2, height / 2, 5)
    reads = np.stack([_round(centre + np.array([0, 0, z - centre[2]]) + 0 * ways, centre, ways, worn) for z in rows])
    radius = np.nanmax(reads, axis=0)
    require(np.isfinite(radius).all(), 'Nothing is worn all round the waist where the belt goes')
    radius = np.convolve(np.concatenate([radius[-2:], radius, radius[:2]]), np.ones(5) / 5, 'valid') + STRAP_OFF
    build = Builder(ROLES)
    level = lambda r, z: centre + r[:, None] * ways + np.array([0.0, 0.0, z - centre[2]])
    bottom, top = centre[2] - height / 2, centre[2] + height / 2
    numbered = [build.ring(ring) for ring in (level(radius, bottom), level(radius, top), level(radius + thick, top), level(radius + thick, bottom))]
    faces = []
    for a, b in zip(numbered, numbered[1:] + numbered[:1]):
        faces += [(a[(i + 1) % AROUND], b[i], a[i]) for i in range(AROUND)] + [(a[(i + 1) % AROUND], b[(i + 1) % AROUND], b[i]) for i in range(AROUND)]
    _wound(build, faces, 'strap')
    under = lambda a: float(np.interp(a % (2 * np.pi), np.append(angle, 2 * np.pi), np.append(radius, radius[0])))  # the strap's inside
    at_radius = lambda a: under(a) + thick
    marks = {'centre': centre, 'bottom': bottom, 'boxes': {}}
    if dress:
        wide, tall, deep, _ = BUCKLE  # its depth by its own name: as `thick` it was the strap's too, for all that hangs on it after
        frame = _frame(0.0)
        # a box hangs down from its corner; its back 1 mm off the strap's face, as the office worker's is published
        corner = centre + (under(0.0) + deep - 0.001) * frame['out'] - frame['right'] * wide / 2 + frame['up'] * tall / 2
        deep += proud  # its back stays where it was
        _boxed(build, corner, frame, (wide, tall, deep), 0.002, 'buckle')
        marks['buckle'] = (frame, corner, np.array([wide, tall, deep]))
    # the reader's pouch and its flap; the pack on the right hip and its flap
    for name, at, size, flap, bevel in (('reader', READER[0], READER[1], READER[2], 0.008), ('pack', PACK_AT, PACK, FLAP, PACK_BEVEL)) if 'reader' in pieces else ():
        frame = _frame(at)
        corner = centre + at_radius(at) * frame['out'] - frame['right'] * size[0] / 2 + frame['up'] * (top - centre[2] + 0.004)
        _boxed(build, corner, frame, size, bevel, name)
        flap_corner = corner + frame['up'] * 0.004 - frame['right'] * (flap[0] - size[0]) / 2 - frame['out'] * 0.002
        _boxed(build, flap_corner, frame, flap, FLAP_BEVEL, name)
        marks['boxes'][name] = (frame, (corner, np.asarray(size, float)), (flap_corner, np.asarray(flap, float)))
    # the holder, open at its top, with its two bottles standing in it
    if 'holder' in pieces:
        at, size = HOLDER
        frame = _frame(at)
        corner = centre + at_radius(at) * frame['out'] - frame['right'] * size[0] / 2 + frame['up'] * (bottom - centre[2] + 0.010)
        _boxed(build, corner, frame, size, 0.008, 'holder')
        marks['boxes']['holder'] = (frame, (corner, np.asarray(size, float)), None)
        middle = corner + frame['right'] * size[0] / 2 + frame['out'] * size[2] / 2 - frame['up'] * size[1]
        for shift, role in ((-0.019, 'red'), (0.019, 'yellow')) if 'bottles' in pieces else ():
            _bottle(build, middle + frame['right'] * shift + frame['up'] * 0.012, role)
    if 'opener' in pieces:
        marks['opener'] = _opener(build, centre, bottom, worn, at_radius)
    if 'towel' in pieces:
        _towel(build, centre, top, worn, at_radius, marks, towel)
    v, f, role = build.mesh()
    return v, f, role, marks


def _opener(build, centre, bottom, worn, at_radius):
    """A steel bottle opener hanging from a ring under the strap at `OPENER`'s place, its plate standing off what is
    under it all down its length. Returns (frame, plate's top left corner, plate size) for painting."""
    at, plate, off, ring = OPENER
    frame = _frame(at)
    ring_top = bottom - 0.002
    ring_corner = centre + (at_radius(at) - 0.002) * frame['out'] - frame['right'] * ring[0] / 2 + frame['up'] * (ring_top - centre[2])
    _boxed(build, ring_corner, frame, ring, 0.006, 'opener')
    plate_top = ring_top - ring[1] + 0.004
    heights = plate_top - np.linspace(0.0, plate[1], 6)
    probes = np.array([centre + np.array([0.0, 0.0, h - centre[2]]) for h in heights])
    found = _round(probes, centre, np.tile(frame['out'], (len(probes), 1)), worn)
    out = float(np.nanmax(np.append(np.nan_to_num(found, nan=0.0), at_radius(at)))) + off
    corner = centre + out * frame['out'] - frame['right'] * plate[0] / 2 + frame['up'] * (plate_top - centre[2])
    _boxed(build, corner, frame, plate, 0.010, 'opener')
    return frame, corner, np.asarray(plate, float)


def towel_on_apron(bones):
    """`TOWEL_ON_APRON`, its width and length cut down with a body's legs (`TOWEL_LEG`)."""
    at, width, length = TOWEL_ON_APRON
    leg = float(np.asarray(bones['belt_g'])[2, 3] - np.asarray(bones['lshin_g'])[2, 3])
    share = min(leg / TOWEL_LEG, 1.0)
    return at, width * share ** 0.5, length * share


def _towel(build, centre, top, worn, at_radius, marks, placed=None):
    """The towel: looped over the strap, hanging on the left hip over what is worn (`hang`), or where `placed` says."""
    at, width, length, towel_thick = TOWEL
    if placed is not None:
        at, width, length = placed
    frame = _frame(at)
    over = at_radius(at) + 0.004
    rows, columns = TOWEL_ROWS, TOWEL_COLUMNS
    if placed is None:
        across = np.linspace(-width / 2, width / 2, TOWEL_COLUMNS)
        down = np.concatenate([[-0.012], np.linspace(0.0, length, TOWEL_ROWS - 1)])
        lie = np.zeros((TOWEL_ROWS, TOWEL_COLUMNS))
        lie += 0.006 * np.sin(across / width * 2 * np.pi * 1.5 + 0.7)[None] * (down / length)[:, None].clip(0)
        z = top + 0.004 - down
        outer = (centre + over * frame['out'])[None, None] + across[None, :, None] * frame['right'] + lie[..., None] * frame['out'] + (z - centre[2])[:, None, None] * frame['up']
        tilt, folds = 0.0, None
    else:
        outer, folds, rows, columns, tilt = tucked(centre + over * frame['out'], frame, top, width, length, centre)
    outer = hang(outer, centre, worn, towel_thick, clear=TOWEL_CLEAR if placed is None else TOWEL_CLEAR_ON_APRON)
    if folds is not None:  # its folds laid on after it hangs, which would even them out
        outer = outer + folds[..., None] * frame['out']
    inner = outer - towel_thick * frame['out']
    o = build.add_points(outer.reshape(-1, 3)).reshape(rows, columns)
    n = build.add_points(inner.reshape(-1, 3)).reshape(rows, columns)
    faces = []
    for g, flip in ((o, False), (n, True)):
        for r in range(rows - 1):
            for c in range(columns - 1):
                quad = [(g[r, c], g[r + 1, c], g[r + 1, c + 1]), (g[r, c], g[r + 1, c + 1], g[r, c + 1])]
                faces += [q[::-1] if flip else q for q in quad]
    for a, b in ((o[:, 0], n[:, 0]), (n[:, -1], o[:, -1]), (n[-1], o[-1]), (o[0], n[0])):
        faces += [(a[k], b[k], b[k + 1]) for k in range(len(a) - 1)] + [(a[k], b[k + 1], a[k + 1]) for k in range(len(a) - 1)]
    _wound(build, faces, 'towel')
    marks['towel'] = (frame, centre + over * frame['out'], top + 0.004, width, length) + ((tilt,) if tilt else ())


def tucked(origin, frame, top, width, length, centre):
    """(points (rows, columns, 3), folds, rows, columns, tilt) of a bar towel tucked under the belt as the bartender's sheet
    draws it (user 2026-12-09: "a bit bunched up where it hooks around the belt"): gathered to `TUCK[0]` of its width
    under the strap and fanning out over `TUCK[1]` of its length, rolled over the strap's top, in tight folds where it
    is gathered easing into two broad ones, its hem slanting (`tilt`, its outer corner lower) and a little uneven.
    `folds` are metres out from the hung sheet, laid on after `hang`."""
    rows, columns = TOWEL_ROWS, TUCK[4]
    tilt = TUCK[3]
    u = np.linspace(-0.5, 0.5, columns)
    reach = length * (1 + tilt * u + 0.03 * np.sin(u * 7.0 + 1.3))  # each column's own length: the hem slants and wavers
    share = np.linspace(0.0, 1.0, rows - 1)
    down = np.vstack([np.full((1, columns), -0.012), share[:, None] * reach[None, :]])
    fan = np.clip(down / (TUCK[1] * length), 0.0, 1.0)
    fan = fan * fan * (3 - 2 * fan)
    gather = TUCK[0] + (1 - TUCK[0]) * fan  # pinched under the strap, its full width below
    across = u[None, :] * width * gather
    roll = TUCK[2] * np.exp(-((down - 0.010) / 0.016) ** 2)  # the cloth rolled over the strap's top
    tight = 0.005 * (1 - fan) * np.sin(2 * np.pi * u * 4.0)[None, :]  # gathered folds under the strap
    broad = 0.009 * fan * np.sin(2 * np.pi * u * 1.6 + 0.9)[None, :] * np.clip(down / length, 0, 1) ** 0.5
    lie = roll + tight + broad
    lie[0] = TUCK[2] * 0.6  # the loop over the strap's top stands off it
    z = top + 0.004 - down
    points = origin[None, None] + across[..., None] * frame['right'] + (z - centre[2])[..., None] * frame['up']
    return points, lie, rows, columns, tilt


def paint(points, roles, normals, marks, wear=0.5, opened=None):
    """(shade, layer, height) per texel of the utility belt."""
    role = lambda name: roles == ROLES.index(name)
    shade = np.full(len(points), 138.0 - (DRESS_DARK if 'buckle' in marks else 0.0))
    height = 0.00009 * texture.grain(points, 0.0011, seed=161)
    layer = np.full(len(points), export.LAYERS['leather1'])
    shade += 8 * (texture.grain(points, 0.006, seed=163) - 0.5)
    centre = marks['centre']
    around = np.arctan2(points[:, 0] - centre[0], points[:, 1] - centre[1])
    side = around * np.hypot(points[:, 0] - centre[0], points[:, 1] - centre[1])
    strap = role('strap')
    across = np.abs(points[:, 2] - centre[2])
    shade -= SEAM_LINE * strap * _band(across - STRAP[0] / 2 + 0.002, 0.0005)
    shade -= STITCHED * strap * _stitches(across - (STRAP[0] / 2 - 0.004), side)
    shade += 12 * strap * (np.abs(normals[:, 2]) > 0.7)
    buckle = strap & (np.abs(side) < 0.030) & (across < STRAP[0] / 2 + 0.002) & ('buckle' not in marks)
    layer = np.where(buckle, export.LAYERS['metal2'], layer)
    frame_part = buckle & ((np.abs(np.abs(side) - 0.026) < 0.004) | (np.abs(across - 0.011) < 0.003))
    shade = np.where(buckle, np.where(frame_part, 200, 112), shade)
    height += 0.0015 * frame_part
    if 'buckle' in marks:  # a dress belt: a frame buckle of its own, the strap's end through it and under a keeper, and
        # the trousers' loops over the strap (the second cloth, as the trousers are)
        frame, corner, size = marks['buckle']
        mine = role('buckle')
        local, _ = _box_local(points, (corner, size), frame)
        rim = np.minimum(np.minimum(local[:, 0], size[0] - local[:, 0]), np.minimum(local[:, 1], size[1] - local[:, 1]))
        facing = mine & (local[:, 2] > size[2] - 0.002)
        bar = facing & (rim >= BUCKLE[3])  # inside the frame: the strap through it, and the prong across it
        prong = bar & (np.abs(local[:, 1] - size[1] / 2) < 0.0022) & (local[:, 0] > size[0] * 0.30)
        layer = np.where(mine, export.LAYERS['metal2'], layer)
        shade = np.where(mine, 190 + 14 * (texture.grain(points, 0.004, seed=175) - 0.5), shade)
        layer = np.where(bar & ~prong, export.LAYERS['leather1'], layer)
        shade = np.where(bar & ~prong, 138.0 - DRESS_DARK + 8 * (texture.grain(points, 0.006, seed=163) - 0.5), shade)
        height += 0.0012 * (mine & ~bar) + 0.0008 * prong
        shade -= 30 * bar * ~prong * (1 - _smooth(0.0, 0.004, rim - BUCKLE[3]))
        # the strap's free end, to the wearer's left of the buckle (+x is the wearer's right): its edge, holes, a keeper
        end = strap & (side < -BUCKLE[0] / 2) & (side > -0.16) & (np.abs(normals[:, 2]) < 0.7)
        height += 0.0006 * end
        shade -= SEAM_LINE * strap * _band(side + 0.16, 0.0006) * (np.abs(normals[:, 2]) < 0.7)
        for k in range(4):
            hole = end & (np.hypot(side + 0.060 + 0.022 * k, points[:, 2] - centre[2]) < 0.0022)
            shade = np.where(hole, 60, shade)
        keeper = strap & (np.abs(side + 0.045) < 0.005) & (np.abs(normals[:, 2]) < 0.7)
        height += 0.0012 * keeper
        shade -= 12 * keeper
        turn = np.abs(around)
        for at in LOOPS:
            loop = strap & (np.abs((turn - at) * np.hypot(points[:, 0] - centre[0], points[:, 1] - centre[1])) < LOOP)
            layer = np.where(loop, export.LAYERS['cloth2'], layer)
            shade = np.where(loop, LOOP_SHADE + 3 * (texture.grain(points, 0.0012, seed=177) - 0.5), shade)
            height += 0.0011 * loop
    # each pouch: stitched round its front, its edges rubbed lighter, its flap's shade on its front, a snap
    for name in [name for name in ('reader', 'pack', 'holder') if name in marks['boxes']]:
        frame, body, flap = marks['boxes'][name]
        mine = role(name)
        local, _ = _box_local(points, body, frame)
        parts = [(mine, local, body[1])]
        if flap is not None:
            flap_local, on_flap = _box_local(points, flap, frame)
            parts = [(mine & ~on_flap, local, body[1]), (mine & on_flap, flap_local, flap[1])]
            below = local[:, 1] - (flap[1][1] - 0.003)
            shade -= 40 * (mine & ~on_flap) * (below > 0) * (1 - _smooth(0.0, 0.012, below))
            snap = mine & on_flap & (np.hypot(flap_local[:, 0] - flap[1][0] / 2, flap_local[:, 1] - (flap[1][1] - 0.010)) < 0.005) & (flap_local[:, 2] > flap[1][2] - 0.003)
            layer = np.where(snap, export.LAYERS['metal1'], layer)
            shade = np.where(snap, 196, shade)
        for part, loc, size in parts:
            facing = part & (loc[:, 2] > size[2] - 0.002)
            edge = _box_edge(loc, size)
            shade -= STITCHED * facing * _stitches(edge - 0.005, loc[:, 0] + loc[:, 1])
        shade += 14 * mine * (np.max(np.abs(normals @ np.stack([frame['right'], frame['up'], frame['out']]).T), axis=1) < 0.93)
        if name == 'reader':  # the reader's face on the pouch's front, below the flap: a dark glass panel with the contactless mark
            face = mine & (local[:, 2] > body[1][2] - 0.002) & (local[:, 1] > 0.045) & (local[:, 1] < body[1][1] - 0.012) & \
                (np.abs(local[:, 0] - body[1][0] / 2) < body[1][0] / 2 - 0.012)
            cx, cy = local[:, 0] - body[1][0] / 2 + 0.008, local[:, 1] - (0.045 + body[1][1] - 0.012) / 2
            r = np.hypot(cx, cy)
            arcs = face & (cx > 0) & (np.abs(cy) < 0.8 * cx + 0.002) & (np.abs(np.mod(r, 0.0065) - 0.003) < 0.0011) & (r < 0.022)
            layer = np.where(face, export.LAYERS['metal1'], layer)
            shade = np.where(face, np.where(arcs, 205, 62), shade)
    # the bottles: smooth plastic, a highlight down one side, their nozzles the same colour
    for name in ('red', 'yellow'):
        mine = role(name)
        layer = np.where(mine, export.LAYERS['cloth1' if name == 'red' else 'cloth2'], layer)
        shade = np.where(mine, 150 + 30 * np.clip(normals @ _unit(np.array([0.5, 0.6, 0.6])), 0, 1) ** 4, shade)
    # the bottle opener: brushed steel, its cap-lifting mouth near its end and a hole at its top
    if 'opener' in marks:
        frame, corner, size = marks['opener']
        mine = role('opener')
        local, _ = _box_local(points, (corner, size), frame)
        mouth = mine & (np.hypot((local[:, 0] - size[0] / 2) / 0.009, (local[:, 1] - (size[1] - 0.018)) / 0.006) < 1.0)
        hole = mine & (np.hypot(local[:, 0] - size[0] / 2, local[:, 1] - 0.010) < 0.005)
        layer = np.where(mine, export.LAYERS['metal1'], layer)
        shade = np.where(mine, np.where(mouth | hole, 40, 196 + 10 * (np.sin(2 * np.pi * local[:, 1] / 0.0008) > 0)), shade)
    # the towel: a terry weave, two red stripes near its end
    frame, origin, start, width, length, *tilt = marks.get('towel', (None, None, 0.0, 1.0, 1.0))
    towel = role('towel')
    down = start - points[:, 2]
    if tilt:  # a tucked towel's slanting hem: its stripes run along it
        u = np.clip((points - origin) @ frame['right'] / width, -0.5, 0.5)
        down = down / (1 + tilt[0] * u + 0.03 * np.sin(u * 7.0 + 1.3))
    layer = np.where(towel, export.LAYERS['leather2'], layer)
    shade = np.where(towel, 182 + 14 * (texture.grain(points, 0.0012, seed=165) - 0.5) - 10 * (texture.grain(points, 0.02, seed=167) - 0.5), shade)
    height = np.where(towel, 0.00015 * texture.grain(points, 0.001, seed=169), height)
    stripes = towel & ((np.abs(down - (length - 0.045)) < 0.008) | (np.abs(down - (length - 0.075)) < 0.004))
    layer = np.where(stripes, export.LAYERS['cloth1'], layer)
    shade = np.where(stripes, 150, shade)
    if opened is not None:
        shade *= 1.0 - AO_DARK * (1.0 - np.clip(opened, 0.0, 1.0))
    shade += wear * (18 * (texture.grain(points, 0.03, seed=171) - 0.5) + 6 * (texture.grain(points, 0.004, seed=173) - 0.5))
    leather = role('strap') | role('reader') | role('holder') | role('pack')
    if 'buckle' in marks:  # a dress belt's loops are cloth
        leather &= layer == export.LAYERS['leather1']
    shade += wear * WEATHER * weathered(points, normals, 251, fade=6.0) * (leather | towel)
    # the towel: wiped hands and spills, darker toward its end
    shade -= wear * WEATHER * towel * (18 * _smooth(0.58, 0.68, texture.grain(points, 0.02, seed=253)) + 10 * _smooth(0.0, length, down))
    # the leather: rubbed lighter along its edges and scratched
    rubbed = np.max(np.abs(normals @ np.stack([np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])]).T), axis=1) < 0.80
    shade += wear * WEATHER * 10 * leather * rubbed
    scratch = leather & (_smooth(0.72, 0.76, texture.grain(points * np.array([1.0, 1.0, 6.0]), 0.004, seed=255)) > 0)
    shade += wear * WEATHER * 12 * scratch
    return np.clip(np.round(shade), texture.SHADES[0], texture.SHADES[1]).astype(int), layer, height


def normals_of(v, f, roles):
    normals = np.tile([0.0, 0.0, 1.0], (len(v), 1))
    for k in range(len(ROLES)):
        mine = roles == k
        if mine.any():
            used = np.unique(f[mine])
            normals[used] = export.vertex_normals(v, f[mine])[used]
    return normals


def hang(grid, centre, worn, thick, rounds=4, clear=TOWEL_CLEAR):
    """A towel's (rows, columns, 3) outside points as it hangs: each row pushed off what is worn (`worn`) to keep
    `TOWEL_CLEAR` under its inside, never drawn back in below a bulge it hangs over (a cloth does not tuck under the
    hip), its columns evened so it lies as one sheet; the loop over the strap (the first row) is kept."""
    grid = np.array(grid, float)
    shape = grid.shape
    flat = grid.reshape(-1, 3)
    ways = flat - centre
    ways[:, 2] = 0.0
    radius = np.linalg.norm(ways, axis=1)
    ways = _unit(ways)
    found = np.nan_to_num(_round(flat, centre, ways, worn), nan=0.0)
    need = (found + clear + thick).reshape(shape[:2])
    radius = radius.reshape(shape[:2])
    wanted = np.maximum(radius, need)
    wanted[1:] = np.maximum.accumulate(wanted[1:], axis=0)
    for _ in range(rounds):  # even across, never back under what is needed
        padded = np.pad(wanted, ((0, 0), (1, 1)), mode='edge')
        wanted = np.maximum((padded[:, :-2] + 2 * wanted + padded[:, 2:]) / 4, need)
        wanted[1:] = np.maximum.accumulate(wanted[1:], axis=0)
    wanted[0] = radius[0]
    flat = flat + ways * (wanted.ravel() - radius.ravel())[:, None]
    return flat.reshape(shape)


def laid(xatlas, v, f, roles, marks, wear=0.5, ao=None):
    """The utility belt laid out and coloured, as `tailor.laid_part` does a garment's part."""
    normals = normals_of(v, f, roles)
    mapping, faces, uvs, side = texture.laid_out(xatlas, v, f, 1024)
    span = texture.texel_span(v[mapping], faces, uvs, side)
    covered, points, owner, opened = texels(v[mapping], faces, uvs, side, (np.ones(len(v)) if ao is None else ao)[mapping])
    face_normals = _unit(np.cross(*(v[mapping][faces[:, k]] - v[mapping][faces[:, 0]] for k in (1, 2))))
    shade, layer, height = paint(points.reshape(-1, 3), roles[np.maximum(owner, 0)].reshape(-1), face_normals[np.maximum(owner, 0)].reshape(-1, 3),
                                 marks, wear, opened.reshape(-1))
    shade, layer, height = (a.reshape(side, side) for a in (shade, layer, height))
    _, shade, layer = texture.spread(covered, shade, layer, passes=None)
    return {'v': v[mapping], 'f': faces, 'uv': uvs, 'n': normals[mapping], 'tint': (shade, layer), 'relief': relief(height, covered, span),
            'rough': np.full((side, side), ROUGH), 'span': span}
