"""Loose railway track a builder lays piece by piece (user, 2026-12-24: "we'll need the track pieces"): the eight track
modules of the rail freight yard's sheet, each a placeable, built to the gauge and the pictures of `track`.

The pieces meet on a grid. Each has its place at the middle of its through track, and every arm of it runs ARM metres
from there, along x or at a multiple of TURN from it: a straight, a switch and a crossing are ten metres of track, and
the curve is a straight bent TURN in its middle, its place where its two arms' lines cross. A switch's track leaves
LEAD metres past the piece's end, chosen so that a curve laid at (10, 5) from the switch, turned half round (one at
(10, -5) from a right-hand switch, turned 330 degrees), takes it over and brings it onto a line OFFSET metres beside the through track, on the grid again at (15, 5): the line spacing of
the parallel tracks. Measures are in metres in the game's frame: x along the track, y across it, z up."""
import numpy as np

from . import track

ARM, TURN, OFFSET = track.LENGTH / 2, np.radians(30.0), 5.0
RADIUS = ARM / np.tan(TURN / 2)  # 18.66 metres: an arc of TURN whose tangents are ARM long, so two of them step OFFSET across
LEAD = 2 * ARM - 2 * ARM * np.cos(TURN)  # 1.34 metres of the switch before its track leaves
CROSS = 2 * TURN  # the angle the crossing's tracks meet at
LOWER = track.BED - 0.015  # the bed of a track that leaves or crosses another lies under it, so the two never share a surface
FLANGE = 0.045  # the gap a wheel's flange runs in, where one rail crosses another
BUFFER = 5.0  # the length of the track a buffer stop ends
# Paints, in slots along the band that a crane runway's concrete has in `track`: no piece here shows that concrete.
PAINTS = ('yellow', 'red', 'dark', 'steel', 'hazard', 'green', 'signal', 'lamp')
WEED = (1634, 1662)  # rows of the maps the weeds are drawn in, between two bands of `track`
SLOT = track.SIZE // len(PAINTS)
PIT, KERB, FLOOR = 0.5, 1.05, 0.012  # the service pit's half width, its kerbs' outer edge and its floor
PIT_ENDS = (-4.2, 4.2)


def _slot(paint, u, v):
    """The place in the maps of a point `u`, `v` (0-1) of a paint's slot, kept off the slot's edges."""
    top, bottom = track.BANDS['concrete']; keep = 6
    return ((PAINTS.index(paint) * SLOT + keep + u * (SLOT - 2 * keep)) / track.SIZE, (top + keep + v * (bottom - top - 2 * keep)) / track.SIZE)


def _patch(paint, wide, high):
    """uvs of a face `wide` by `high` metres in its paint, its picture at one scale on every face: half a metre to a slot's
    height, the whole slot where the face is larger."""
    scale = 0.5; long = min(wide / (scale * SLOT / 96), 1.0); up = min(high / scale, 1.0)
    return [_slot(paint, 0, up), _slot(paint, long, up), _slot(paint, long, 0), _slot(paint, 0, 0)]


def _box(made, low, high, paint, *, skip=(), turn=0.0, at=(0.0, 0.0), faces=None):
    """A box from `low` to `high` in one paint, but for the sides in `skip` ('-z' always, as no camera sees a floor);
    `turn` (radians) turns it about the vertical and `at` then moves it. `faces` gives a side another paint."""
    (x0, y0, z0), (x1, y1, z1) = low, high; c, s = np.cos(turn), np.sin(turn)
    place = lambda p: (at[0] + p[0] * c - p[1] * s, at[1] + p[0] * s + p[1] * c, p[2]); way = lambda n: (n[0] * c - n[1] * s, n[0] * s + n[1] * c, n[2])
    sides = {'+z': ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), x1 - x0, y1 - y0),
             '-y': ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), x1 - x0, z1 - z0), '+y': ([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], (0, 1, 0), x1 - x0, z1 - z0),
             '+x': ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0), y1 - y0, z1 - z0), '-x': ([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], (-1, 0, 0), y1 - y0, z1 - z0)}
    for side, (corners, facing, wide, high_) in sides.items():
        if side not in skip:
            made.quad([place(p) for p in corners], _patch((faces or {}).get(side, paint), wide, high_), way(facing))


def _bar(made, one, two, wide, deep, paint):
    """A square bar from `one` to `two`, `wide` across the track and `deep` the other way, its two ends closed."""
    one, two = np.asarray(one, float), np.asarray(two, float); along = (two - one) / np.linalg.norm(two - one); across = np.array([0.0, 1.0, 0.0])
    if abs(along @ across) > 0.9:
        across = np.array([1.0, 0.0, 0.0])
    up = np.cross(along, across); up /= np.linalg.norm(up); across = np.cross(up, along); long = float(np.linalg.norm(two - one))
    ring = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; corner = lambda end, a, b: end + a * wide / 2 * across + b * deep / 2 * up
    for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]):
        facing = (a + c) / 2 * across + (b + d) / 2 * up
        made.quad([corner(one, a, b), corner(two, a, b), corner(two, c, d), corner(one, c, d)], _patch(paint, long, wide if a != c else deep), facing)
    for end, facing in ((one, -along), (two, along)):
        made.quad([corner(end, a, b) for a, b in ring], _patch(paint, wide, deep), facing)


def _rod(made, one, two, thick, paint, sides=8, cap=None):
    """A round rod `thick` across from `one` to `two`, its ends closed in `cap` (its own paint)."""
    one, two = np.asarray(one, float), np.asarray(two, float); long = float(np.linalg.norm(two - one)); along = (two - one) / long
    side = np.cross(along, [0.0, 0.0, 1.0] if abs(along[2]) < 0.9 else [1.0, 0.0, 0.0]); side /= np.linalg.norm(side); other = np.cross(along, side)
    out = [np.cos(a) * side + np.sin(a) * other for a in np.linspace(0, 2 * np.pi, sides, endpoint=False)]; r = thick / 2
    for index in range(sides):
        a, b = out[index], out[(index + 1) % sides]
        if long < 0.05 and (a + b)[2] < -0.1:
            continue  # a lens's own underside, in the few centimetres before its lamp: no camera sees it
        made.quad([one + r * a, one + r * b, two + r * b, two + r * a], _patch(paint, r, long)[:2] + _patch(paint, r, long)[2:], a + b)
    for end, facing in ((one, -along), (two, along)):
        for index in range(0, sides - 2, 2):  # a fan of quads
            a, b, c, d = out[0], out[index + 1], out[index + 2], out[(index + 3) % sides]
            made.quad([end + r * p for p in (a, b, c, d)], [_slot(cap or paint, 0.5 + 0.4 * p @ side, 0.5 + 0.4 * p @ other) for p in (a, b, c, d)], facing)


def _weeds(made, spots, rng, tall=(0.10, 0.26)):
    """A tuft of thin three-sided blades at each of `spots` (x, y, z): under the knee, so it is walked through."""
    for x, y, z in spots:
        count = int(rng.integers(5, 8)); first = rng.uniform(0, 2 * np.pi)
        for index in range(count):  # each on its own side of the tuft, so that none stands in another
            a = first + index * 2 * np.pi / count; out = rng.uniform(0.035, 0.06); high = rng.uniform(*tall); lean = rng.uniform(0.03, 0.11); r = rng.uniform(0.012, 0.02)
            foot = np.array([x + out * np.cos(a), y + out * np.sin(a), z - 0.01]); tip = foot + [lean * np.cos(a), lean * np.sin(a), high]; u = rng.uniform(0.02, 0.96)
            ring = [foot + [r * np.cos(a + k * 2 * np.pi / 3), r * np.sin(a + k * 2 * np.pi / 3), 0.0] for k in range(3)]; middle = (foot + tip) / 2
            for k in range(3):
                p, q = ring[k], ring[(k + 1) % 3]; facing = np.cross(q - p, tip - p); facing = facing if facing @ ((p + q + tip) / 3 - (2 * foot + tip) / 3) > 0 else -facing
                start = len(made.vertices); made.vertices += [p, q, tip]; made.normals += [facing / np.linalg.norm(facing)] * 3
                made.uvs += [np.array([u, (WEED[1] - 2) / track.SIZE]), np.array([u + 0.01, (WEED[1] - 2) / track.SIZE]), np.array([u + 0.005, (WEED[0] + 2) / track.SIZE])]
                made.faces += [[start, start + 1, start + 2] if np.cross(q - p, tip - p) @ facing > 0 else [start, start + 2, start + 1]]


def _beside(line, lateral, along, z=track.BED):
    """A spot `lateral` metres left of the track's middle, `along` metres down it."""
    return track._place(track._at(line, along), lateral, z)


def _track(made, line, bed=track.BED, ends=(True, True), sleepers=True):
    """A whole track along `line`: bed, rails, sleepers and closed ends."""
    track._ballast(made, line, bed); track._rails(made, line)
    for sample, outward, shut in ((line[0], -1, ends[0]), (line[-1], 1, ends[1])):
        if shut:
            track._end(made, sample, outward, bed)
    if sleepers:
        for index, sample in enumerate(track._pitches(line)):
            track._sleeper(made, sample, index, foot=bed - 0.01)


def _straight(y=0.0, length=track.LENGTH):
    return track.path((-length / 2, y), 0.0, [('line', length)])


def straight():
    """Ten metres of straight track: `track.mesh`, the piece the depot's tiles are laid with."""
    return track.mesh()


def parallel():
    """Two tracks OFFSET metres apart, half of that either side of the piece's middle, on one bed of ballast."""
    made = track._Mesh(); rng = np.random.default_rng(11); half = OFFSET / 2; inner = half - track.BED_TOP; lines = [_straight(y) for y in (-half, half)]
    profile, across = track._bed()
    for side, line in zip((-1, 1), lines):
        for (y0, z0, d0), (y1, z1, d1) in zip(profile, profile[1:]):
            if (y0 + y1) * side >= 0:  # the bed's top and its outer slope: between the tracks it is filled
                track._sweep(made, line, 'ballast', (y0, z0), (y1, z1), (z0 - z1, y1 - y0), (d0 / across, d1 / across))
        track._rails(made, line)
        for index, sample in enumerate(track._pitches(line)):
            track._sleeper(made, sample, index)
    count = 5; wide = 2 * inner / count; edge = profile[2][2]  # filled with strips of the shoulder's stones, each other one turned over
    for index in range(count):
        y = -inner + index * wide; v0, v1 = (track._v('ballast', (edge - d) / across) for d in ((wide, 0.0) if index % 2 else (0.0, wide)))
        for step in range(4):  # half a picture at a time, begun and turned about differently in each strip, so that no stone is seen beside itself
            x = -ARM + step * ARM / 2; u0 = 0.5 * ((step + index // 2) % 2); u0, u1 = (1.0 - u0, 0.5 - u0) if index % 2 else (u0, u0 + 0.5)
            made.quad([(x, y, track.BED), (x + ARM / 2, y, track.BED), (x + ARM / 2, y + wide, track.BED), (x, y + wide, track.BED)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], (0, 0, 1))
    for x, outward in ((-ARM, -1), (ARM, 1)):
        for line in lines:
            sample = line[0 if outward < 0 else -1]; _rail_ends(made, sample, outward)
        foot, top = half + track.BED_BASE, half + track.BED_TOP
        made.quad([(x, -foot, 0.0), (x, foot, 0.0), (x, top, track.BED), (x, -top, track.BED)],
                  [(0.0, track._v('ballast', 0.0)), (0.0, track._v('ballast', 1.0)), (0.03, track._v('ballast', 1.0)), (0.03, track._v('ballast', 0.0))], (outward, 0, 0))
    _weeds(made, [(rng.uniform(-4.8, 4.8), rng.uniform(-0.95, 0.95), track.BED) for _ in range(26)], rng)
    return made.arrays()


def _rail_ends(made, sample, outward):
    """Each rail closed at `sample`, as `track._end` closes it, with no bed."""
    whole = track._Mesh(); track._end(whole, sample, outward, track.BED); start = len(made.vertices)
    made.vertices += whole.vertices[4:]; made.normals += whole.normals[4:]; made.uvs += whole.uvs[4:]
    made.faces += [[corner - 4 + start for corner in face] for face in whole.faces[2:]]


def switch_left():
    """A switch: ten metres of through track and, from LEAD metres in, a track that leaves it to the left on a curve of
    RADIUS metres and TURN, with the motor that throws it and its stand to the right."""
    made = track._Mesh(); through = _straight(); other = track.path((-ARM + LEAD, 0.0), 0.0, [('arc', RADIUS, TURN)])
    track._ballast(made, through); track._rails(made, through); track._end(made, through[0], -1, track.BED); track._end(made, through[-1], 1, track.BED)
    track._ballast(made, other, LOWER); track._end(made, other[-1], 1, LOWER)
    clear = next(index for index, sample in enumerate(other) if sample[2] >= track.HEAD); track._rails(made, other, clear)
    track._shared_sleepers(made, through, other, LOWER)
    last = track._at(other, other[-1][0] - track.PITCH / 2); track._sleeper(made, last, 0, (-0.98, 1.1), LOWER - 0.01)  # under the end that stands out past the through track
    # The motor on two long timbers beside the blades, its rod under the rails, and the stand with its target and lamp.
    x = -2.72
    for at in (x - 0.31, x + 0.31):
        _box(made, (at - 0.11, -2.75, 0.0), (at + 0.11, -1.31, track.SLEEPER_TOP), 'dark')
    _box(made, (x - 0.42, -2.45, track.SLEEPER_TOP), (x + 0.42, -1.85, 0.40), 'yellow', faces={'+z': 'yellow'})
    _box(made, (x - 0.46, -2.49, 0.40), (x + 0.46, -1.81, 0.435), 'dark')
    _box(made, (x - 0.03, -1.85, track.SLEEPER_TOP + 0.005), (x + 0.03, 0.60, track.SLEEPER_TOP + 0.045), 'steel')
    post = (x + 0.95, -2.2); _box(made, (post[0] - 0.17, post[1] - 0.17, 0.0), (post[0] + 0.17, post[1] + 0.17, 0.16), 'steel')
    _rod(made, (*post, 0.16), (*post, 1.10), 0.07, 'dark'); _box(made, (post[0] - 0.09, post[1] - 0.09, 1.10), (post[0] + 0.09, post[1] + 0.09, 1.30), 'dark')
    for facing, paint in (((1, 0), 'green'), ((-1, 0), 'green'), ((0, 1), 'signal'), ((0, -1), 'signal')):
        one = np.array([post[0] + 0.085 * facing[0], post[1] + 0.085 * facing[1], 1.20]); _rod(made, one, one + [0.035 * facing[0], 0.035 * facing[1], 0.0], 0.13, paint, 10)
    _box(made, (post[0] - 0.015, post[1] - 0.24, 0.78), (post[0] + 0.015, post[1] + 0.24, 1.02), 'signal', faces={side: 'red' for side in ('+x', '-x', '+y', '-y', '+z')})
    rng = np.random.default_rng(12); _weeds(made, [_beside(through, side * rng.uniform(1.36, 1.6), rng.uniform(0.3, 9.7), 0.05) for side in (-1, -1, -1, -1, -1, -1)] + [_beside(other, rng.uniform(1.36, 1.6), rng.uniform(2, 9.5), 0.04) for _ in range(6)], rng)
    return made.arrays()


def switch_right():
    """`switch_left` seen in a mirror: its track leaves to the right."""
    vertices, normals, uvs, faces = switch_left()
    return vertices * [1, -1, 1], normals * [1, -1, 1], uvs, faces[:, ::-1]


def _spans(line, gaps):
    """`line` cut where a stretch of it lies in one of `gaps` ((from, to) metres along it): the lines that are left."""
    left, at = [], line[0][0]
    for low, high in sorted(gaps):
        left.append((at, low)); at = high
    left.append((at, line[-1][0]))
    return [[track._at(line, a), *[one for one in line if a + 1e-6 < one[0] < b - 1e-6], track._at(line, b)] for a, b in left if b - a > 1e-3]


def crossing():
    """Two tracks that cross at CROSS in the piece's middle. The one along x runs through; the other's rails are broken
    where they meet its rails, for the flanges of the wheels, and its bed lies a little under."""
    made = track._Mesh(); through = _straight(); c, s = np.cos(CROSS), np.sin(CROSS); other = track.path((-ARM * c, -ARM * s), CROSS, [('line', track.LENGTH)])
    _track(made, through, sleepers=False); track._ballast(made, other, LOWER)
    for middle in track.rails():
        cuts = []
        for rail in track.rails():  # where the line of this rail meets each rail of the through track
            along = ARM + (rail - middle * c) / s; half = (track.HEAD / 2 + FLANGE) / s + track.HEAD / 2 * abs(c / s); cuts.append((along - half, along + half))
        for piece in _spans(other, cuts):
            _one_rail(made, piece, middle)
    for sample, outward in ((other[0], -1), (other[-1], 1)):
        track._end(made, sample, outward, LOWER)
    for index, sample in enumerate(track._pitches(through)):
        track._sleeper(made, sample, index)
    clear = track.SLEEPER_LENGTH / 2 + 0.03 + track.SLEEPER_WIDTH / 2 * s
    for index, sample in enumerate(track._pitches(other)):  # its own up to the through track's, cut off where they would stand in those, which carry its rail there
        along = sample[0] - ARM; short = (clear - abs(along) * s) / c; low, high = max(-1.3, short), 1.3
        if high - low > 0.55:
            track._sleeper(made, sample, index, (low, high) if along > 0 else (-high, -low), LOWER - 0.01)
    rng = np.random.default_rng(13); _weeds(made, [_beside(line, side * rng.uniform(1.4, 1.6), rng.uniform(0.3, 2.4) if k % 2 else rng.uniform(7.6, 9.7), 0.04) for line in (through, other) for side in (-1, 1) for k in range(4)], rng)
    return made.arrays()


def _one_rail(made, line, middle):
    """One rail along `line`, `middle` metres left of it, its two ends closed."""
    both = track._Mesh(); keep = track.rails()[0 if middle < 0 else 1]; track._rails(both, line)
    for sample, outward in ((line[0], -1), (line[-1], 1)):
        _rail_ends(both, sample, outward)
    h = line[0][3]; normal = np.array([-np.sin(h), np.cos(h)]); origin = np.array(line[0][1:3])
    for face in range(0, len(both.faces), 2):
        corners = sorted(set(both.faces[face]) | set(both.faces[face + 1])); lateral = float(np.mean([(np.array(both.vertices[c][:2]) - origin) @ normal for c in corners]))
        if abs(lateral - keep) < track.GAUGE / 2:
            start = len(made.vertices); index = {corner: start + k for k, corner in enumerate(corners)}
            made.vertices += [both.vertices[c] for c in corners]; made.normals += [both.normals[c] for c in corners]; made.uvs += [both.uvs[c] for c in corners]
            made.faces += [[index[c] for c in both.faces[f]] for f in (face, face + 1)]


def curve():
    """A straight bent TURN to the left in its middle, weeds among its sleepers: the siding's piece. Turned about, it bends
    to the right. Its place is where its arms' lines cross, a little outside the curve."""
    made = track._Mesh(); line = track.path((-ARM, 0.0), 0.0, [('arc', RADIUS, TURN)]); _track(made, line, LOWER); rng = np.random.default_rng(14)
    spots = [_beside(line, side * rng.uniform(1.34, 1.62), rng.uniform(0.2, line[-1][0] - 0.2), 0.03) for side in (-1, 1) for _ in range(13)]
    for _ in range(20):  # between two sleepers, clear of the rails
        spots.append(_beside(line, rng.choice([-1.0, -0.4, 0.0, 0.35, 1.05]) + rng.uniform(-0.1, 0.1), track.PITCH * int(rng.integers(1, 15)) + rng.uniform(-0.08, 0.08), LOWER))
    _weeds(made, spots, rng)
    return made.arrays()


def buffer():
    """BUFFER metres of track that end at a buffer stop: a red beam with two pads on raked legs bolted to the rails, a lamp on it."""
    made = track._Mesh(); line = _straight(length=BUFFER); _track(made, line); top = track.HEIGHT; x = 1.0
    for y in track.rails():
        _box(made, (x - 0.95, y - 0.09, top - 0.10), (x + 1.15, y + 0.09, top + 0.05), 'dark')  # the shoe clamped over the rail
        _bar(made, (x, y, top + 0.03), (x, y, 1.20), 0.13, 0.13, 'red'); _bar(made, (x + 1.02, y, top + 0.03), (x + 0.02, y, 1.13), 0.12, 0.12, 'yellow')
        _bar(made, (x - 0.82, y, top + 0.03), (x - 0.02, y, 0.90), 0.09, 0.09, 'yellow')
    _box(made, (x - 0.15, -1.25, 1.02), (x + 0.12, 1.25, 1.38), 'red', faces={'-x': 'hazard'})
    for y in (-0.87, 0.87):
        _rod(made, (x - 0.15, y, 1.20), (x - 0.42, y, 1.20), 0.13, 'steel'); _rod(made, (x - 0.42, y, 1.20), (x - 0.49, y, 1.20), 0.38, 'dark', 14)
    _box(made, (x - 0.09, -0.09, 1.38), (x + 0.07, 0.09, 1.44), 'dark'); _rod(made, (x - 0.01, 0.0, 1.44), (x - 0.01, 0.0, 1.60), 0.14, 'signal', 10); _rod(made, (x - 0.01, 0.0, 1.60), (x - 0.01, 0.0, 1.63), 0.17, 'dark', 10)
    _bar(made, (x + 0.55, -0.75, 0.72), (x + 0.55, 0.75, 0.72), 0.07, 0.07, 'steel')
    rng = np.random.default_rng(15); _weeds(made, [(rng.uniform(1.5, 2.45), rng.uniform(-1.3, 1.3), track.BED) for _ in range(14)] + [(rng.uniform(-2.3, 2.3), side * rng.uniform(1.36, 1.6), 0.04) for side in (-1, 1) for _ in range(4)], rng)
    return made.arrays()


def service():
    """Ten metres of track over an inspection pit: rails on two concrete kerbs, the pit between them with lamps along its
    walls, a stair at one end and a grating across it; a signal, a hose cabinet, and a loading gauge with floodlights
    that a car clears."""
    made = track._Mesh(); line = _straight(); profile, across = track._bed(); track._rails(made, line); top = track.SLEEPER_TOP
    place = lambda y: float(np.interp(y, [one for one, _, _ in profile], [d for _, _, d in profile])) / across
    for sample, outward in ((line[0], -1), (line[-1], 1)):
        track._end(made, sample, outward, track.BED)
    for side in (-1, 1):
        for low, high, z0, z1 in ((KERB, track.BED_TOP, track.BED, track.BED), (track.BED_TOP, track.BED_BASE, track.BED, 0.0), (PIT, KERB, top, top)):
            track._sweep(made, line, 'ballast', (side * low, z0), (side * high, z1), (side * (z0 - z1), high - low), (place(side * low), place(side * high)))
        track._sweep(made, line, 'sleeperSide', (side * KERB, track.BED), (side * KERB, top), (side, 0), (0.6, 0.0))
        track._sweep(made, line, 'sleeperSide', (side * PIT, FLOOR), (side * PIT, top), (-side, 0), (1.0, 0.1))
        for x, outward in ((-ARM, -1), (ARM, 1)):  # the kerb's end, over the bed's
            y0, y1 = sorted((side * PIT, side * KERB)); made.quad([(x, y0, track.BED), (x, y1, track.BED), (x, y1, top), (x, y0, top)], [(0.0, track._v('sleeperSide', v)) if k in (0, 3) else (0.03, track._v('sleeperSide', v)) for k, v in enumerate((0.6, 0.6, 0.0, 0.0))], (outward, 0, 0))
    a, b = PIT_ENDS; u = lambda x: (x + ARM) / track.SEGMENT % 1.0; clean = (place(1.12), place(1.42))
    for x0, x1 in ((-ARM, a), (b, ARM)):  # solid at each end, level with the bed
        made.quad([(x0, -PIT, track.BED), (x1, -PIT, track.BED), (x1, PIT, track.BED), (x0, PIT, track.BED)], [(0.1, track._v('ballast', clean[0])), (0.26, track._v('ballast', clean[0])), (0.26, track._v('ballast', clean[1])), (0.1, track._v('ballast', clean[1]))], (0, 0, 1))
    pit = [(sample[0], *sample[1:]) for sample in (track._at(line, a + ARM), track._at(line, ARM), track._at(line, b + ARM))]
    track._sweep(made, pit, 'ballast', (-PIT, FLOOR), (PIT, FLOOR), (0, 1), (place(-PIT), place(PIT)))
    for x, outward in ((a, 1), (b, -1)):
        made.quad([(x, -PIT, FLOOR), (x, PIT, FLOOR), (x, PIT, track.BED), (x, -PIT, track.BED)], [(0.0, track._v('sleeperSide', 1.0)), (0.2, track._v('sleeperSide', 1.0)), (0.2, track._v('sleeperSide', 0.3)), (0.0, track._v('sleeperSide', 0.3))], (outward, 0, 0))
    for step in range(3):  # the stair down into it
        _box(made, (a + 0.28 * step, -PIT, FLOOR), (a + 0.28 * (step + 1), PIT, track.BED - 0.016 * (step + 1)), 'steel', skip=('-y', '+y', '-x'))
    for side in (-1, 1):  # the lamps, tilted up out of the wall's foot, so they show from above
        for x in (-2.4, -0.9, 0.6, 3.0):
            _box(made, (x - 0.45, *sorted((side * (PIT - 0.075), side * PIT))[:1], 0.06), (x + 0.45, sorted((side * (PIT - 0.075), side * PIT))[1], 0.105), 'lamp', skip=('+y' if side > 0 else '-y',))
    for x in np.arange(1.35, 2.36, 0.10):  # a grating of bars across the pit, to walk over it
        _box(made, (x - 0.014, -PIT, 0.10), (x + 0.014, PIT, 0.135), 'steel', skip=('-y', '+y'))
    for y in (-PIT + 0.03, 0.0, PIT - 0.03):
        _box(made, (1.30, y - 0.02, 0.095), (2.40, y + 0.02, 0.139), 'steel')
    # The signal at the pit's west end, two lenses each way along the track.
    x, y = -4.45, 2.15; _box(made, (x - 0.2, y - 0.2, 0.0), (x + 0.2, y + 0.2, 0.22), 'steel'); _rod(made, (x, y, 0.22), (x, y, 1.75), 0.09, 'red'); _box(made, (x - 0.10, y - 0.13, 1.72), (x + 0.10, y + 0.13, 2.28), 'dark')
    for z, paint in ((1.86, 'signal'), (2.12, 'green')):
        for side in (-1, 1):
            _rod(made, (x + side * 0.095, y, z), (x + side * 0.135, y, z), 0.17, paint, 10)
    # The hose cabinet, its reel on its side.
    x, y = -3.1, 2.25; _box(made, (x - 0.38, y - 0.27, 0.0), (x + 0.38, y + 0.27, 0.10), 'dark'); _box(made, (x - 0.34, y - 0.23, 0.10), (x + 0.34, y + 0.23, 1.15), 'yellow'); _box(made, (x - 0.38, y - 0.27, 1.15), (x + 0.38, y + 0.27, 1.20), 'dark')
    _box(made, (x - 0.24, y - 0.245, 0.78), (x + 0.24, y - 0.23, 1.04), 'dark', skip=('+y',)); _rod(made, (x + 0.34, y, 0.62), (x + 0.42, y, 0.62), 0.42, 'dark', 14); _rod(made, (x + 0.42, y, 0.62), (x + 0.47, y, 0.62), 0.16, 'steel', 8)
    # The loading gauge: two posts and a beam that a car on the track passes under, floodlights hung from it.
    x, high = 4.2, 5.15
    for side in (-1, 1):
        y = side * 2.2; _box(made, (x - 0.24, y - 0.24, 0.0), (x + 0.24, y + 0.24, 0.20), 'steel'); _box(made, (x - 0.09, y - 0.09, 0.20), (x + 0.09, y + 0.09, high), 'yellow', faces=None)
        _box(made, (x - 0.095, y - 0.095, 0.55), (x + 0.095, y + 0.095, 1.25), 'hazard'); _bar(made, (x, y, high - 0.38), (x, y - side * 0.38, high), 0.08, 0.08, 'yellow')
    _box(made, (x - 0.10, -2.45, high), (x + 0.10, 2.45, high + 0.20), 'yellow'); made.quad([(x - 0.10, -2.45, high), (x + 0.10, -2.45, high), (x + 0.10, 2.45, high), (x - 0.10, 2.45, high)], _patch('yellow', 0.2, 0.5), (0, 0, -1))
    for y in (-1.1, 1.1):
        _box(made, (x - 0.30, y - 0.21, high + 0.02), (x - 0.10, y + 0.21, high + 0.18), 'dark', skip=('+x',))
        made.quad([(x - 0.30, y - 0.21, high + 0.02), (x - 0.10, y - 0.21, high + 0.02), (x - 0.10, y + 0.21, high + 0.02), (x - 0.30, y + 0.21, high + 0.02)], [_slot('lamp', *p) for p in ((0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9))], (0, 0, -1))
    return made.arrays()


PIECES = {'loose': straight, 'parallel': parallel, 'switch-left': switch_left, 'switch-right': switch_right, 'crossing': crossing, 'curve': curve, 'buffer': buffer, 'service': service}


def record(vertices):
    """What a piece's record says of it: its extent, and `origin`, its place on the grid as seen from the middle of that
    extent, where the converter puts a model: a game set moves the piece by it the other way (`move`)."""
    low, high = vertices.min(0), vertices.max(0)
    return {'height': float(high[2]), 'gauge': track.GAUGE, 'pitch': track.PITCH, 'extent': [[round(float(v), 5) for v in one] for one in (low, high)],
            'move': [round(float(v), 5) for v in (low[:2] + high[:2]) / 2]}


def maps(kind, seed=0):
    """`track.maps` with the paints of the fittings and the weeds drawn in: one picture for every piece on ballast, so that
    a game set shows one piece's pictures on all of them (`skin`). The service track's has concrete where they have ballast."""
    made = track.maps(seed); rng = np.random.default_rng(1000 + seed); size = track.SIZE; colour, metal, rough = made['base_color'], made['metallic'], made['roughness']; noise = track._noise
    top, bottom = track.BANDS['concrete']; rows = bottom - top; v, u = np.mgrid[0:rows, 0:SLOT]; v, u = v / rows, u / SLOT; made['normal'][top:bottom] = [0.5, 0.5, 1.0]
    for index, paint in enumerate(PAINTS):
        cut = np.s_[top:bottom, index * SLOT:(index + 1) * SLOT]; tone = {'yellow': (0.80, 0.56, 0.10), 'red': (0.62, 0.09, 0.07), 'dark': (0.13, 0.13, 0.14), 'steel': (0.45, 0.46, 0.47), 'hazard': (0.80, 0.56, 0.10), 'green': (0.25, 0.95, 0.45), 'signal': (1.0, 0.22, 0.14), 'lamp': (1.0, 0.93, 0.78)}[paint]
        lit = paint in ('green', 'signal', 'lamp'); face = np.ones((rows, SLOT, 3)) * tone
        if paint == 'hazard':
            face[((u * SLOT + v * rows) / 40).astype(int) % 2 == 1] = (0.09, 0.09, 0.10)
        if not lit:  # worn: grime that gathers low, chips down to rusty steel
            grime = 0.5 + 0.5 * noise(rows, SLOT, rng, 26); face = face * (1 + 0.05 * noise(rows, SLOT, rng, 3))[..., None] * (1 - 0.20 * v * grime.clip(0, 1))[..., None]
            chip = (noise(rows, SLOT, rng, 5) > (2.6 if paint in ('dark', 'steel') else 2.3)); face[chip] = np.array([0.30, 0.18, 0.11]) * rng.uniform(0.8, 1.2, (int(chip.sum()), 1))
        colour[cut] = face.clip(0, 1); metal[cut] = 0.55 if paint in ('dark', 'steel') else 0.0; rough[cut] = 0.35 if lit else 0.6
    top, bottom = WEED; rows = bottom - top; along = np.clip(0.5 + 0.35 * noise(rows, size, rng, 6, 20), 0, 1)[..., None]; up = (1 - np.arange(rows) / rows)[:, None, None]
    colour[top:bottom] = (np.array([0.20, 0.27, 0.09]) * (1 - along) + np.array([0.42, 0.40, 0.17]) * along) * (0.6 + 0.6 * up); metal[top:bottom] = 0; rough[top:bottom] = 0.95; made['normal'][top:bottom] = [0.5, 0.5, 1.0]
    if kind == 'service':
        top, bottom = track.BANDS['ballast']; rows = bottom - top; bed, across = track._bed(); distance = ((np.arange(rows) + 0.5) / rows) * across; y = np.abs(np.interp(distance, [d for _, _, d in bed], [one for one, _, _ in bed]))[:, None]
        cloud = noise(rows, size, rng, 70); face = np.array([0.50, 0.49, 0.47]) * (1 + 0.05 * noise(rows, size, rng, 2) + 0.035 * cloud)[..., None]
        joint = (np.abs((np.arange(size) / size * 2) % 1 - 0.5) < 0.003)[None, :] & (y > PIT); face[joint] *= 0.45
        oil = (0.75 * np.exp(-((y - abs(track.rails()[0])) / 0.16) ** 2) * (0.6 + 0.4 * noise(rows, size, rng, 34)).clip(0, 1) + 0.22 * (noise(rows, size, rng, 90) - 1.0).clip(0, 1)).clip(0, 0.8)[..., None]
        face = face * (1 - oil) + np.array([0.13, 0.10, 0.08]) * oil; pit = np.broadcast_to(y <= PIT, face.shape[:2])
        face[pit] = (face * (0.30 + 0.12 * (1 - y / PIT)[..., None]))[pit]; yellow = np.broadcast_to((y > PIT + 0.005) & (y < PIT + 0.075), face.shape[:2]) & (noise(rows, size, rng, 5) < 1.3)
        face[yellow] = np.array([0.74, 0.53, 0.12]); colour[top:bottom] = face.clip(0, 1); metal[top:bottom] = 0; rough[top:bottom] = 0.85
        height = 0.4 * noise(rows, size, rng, 3); slope = np.stack([-(np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2, (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / 2, np.full(height.shape, 3.0)], -1)
        made['normal'][top:bottom] = slope / np.linalg.norm(slope, axis=-1, keepdims=True) * 0.5 + 0.5
    return made
