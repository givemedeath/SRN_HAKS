"""The shapes a prop built in code (`blocks`) may have besides its plain boxes (user, 2026-12-21: "Extend the builder"): 88
of the props left on the sheets are a guard booth of eight sides, a turnstile with a sloping top, a tank, a run of pipes.
Each is stated as a box is and painted from the same flat elevations.

**An outline** carried through a box. The block keeps its `front` and `depth`, the box round it, and states the outline
it has seen from one side:

    "outline": {"seen": "front" | "side" | "top", "points": [[across, down], ...]}, "taper": [at the top, at the foot]

`points` are fractions of the block's own box as that elevation draws it, (0, 0) its top left: seen from the side the
front is at the left, seen from the top it is at the bottom. An arch or a sign cut to a shape is seen from the front, a
console, a road barrier, a flight of steps or a ramp from the side, an eight-sided booth or a table from the top. An
outline may bend inward and not cross itself. `taper` narrows one seen from the top, or a plain box, towards its middle:
each a share of the box, or [across, deep] for the two ways apart. [0.7, 1] is a booth's roof, [0, 1] a tent's, [[1, 0],
1] a pitched roof with its ridge along the prop.

Every face is painted by the elevation it looks at most squarely, laid on it as light through a slide: so a sloping face
takes the part of the drawing that shows it, faces that meet in one elevation meet in their paint, and nothing is
skewed. An elevation that is not drawn counts for little (`UNDRAWN`): a console's sloping top is painted from the front
where there is no top view. The faces of a block that share an elevation share its patch of the maps, which is why a
block of any outline needs no more of them than a box.

**A turned solid**: `"round": "upright" | "across" | "deep"`, the way its axis runs, in the block's box, round or oval as
the box is. `rings` is its outline, [[along, radius], ...] from the axis's top, left or front end (0) to the other (1),
each radius a share of the box's half: [[0, 1], [1, 1]], a drum, where left out. It is painted from four sides, each blended
into the next. A side with no drawing of its own takes the front's, read the right way round, since what stands upright
is drawn alike from every side: a tank's number is then on all four. On one that lies across the front, the front goes on over the
top and down behind, so its back is its front mirrored, as a box's is, and `"rear": "same"` letters it the right way round. The light and dark a drawing gives a round thing across its
width is taken out (`_levelled`), or it would come round four times.

A ring may lie off the axis: `[along, radius, [one way, the other]]`, how far its middle is moved, in shares of the box's half:
[to the right, to the back] on an upright solid, [to the back, down] on one that lies across, [to the right, down] on one that runs deep. The box
is drawn round the whole of it. So an aircraft's nose droops and its tail sweeps up, a wing is one flat oval solid whose tips
lie back, and an arm hangs out from its shoulder (user, 2026-12-24: "try to build the rest in code").

**Leaves**: a block of its own keys, `"leaves": [[[across, down, back], ...], ...]`, up to 120 of them, each a middle line of two
to eight places from its foot to its tip, stated as a pipe's are, and `wide`, how wide each is in metres. `widths` are
shares of that at even steps from foot to tip ([0.4, 1, 0.7, 0], a blade; [1, 1] where left out). A leaf lies flat, its upper side up, across the
way it grows; `turn` rolls it that many degrees about its middle line. All are painted with one stretch of the front elevation,
`"paint": [left, top, right, bottom]`, its longer side along the leaf and its left or lower end at the foot; where the drawing is
see-through there the leaf is too (a fir's branch, a spray of flowers). Each is seen from both sides.

**A figure**: a body that no box or turned solid makes, modelled beforehand: `"figure": "sleeper"`, a file in `sets/figures` with
its picture beside it, `"at": [across, down, back]`, where the middle of its foot is, stated as a pipe's corner, and `tall`, its height in metres.
It keeps its own shape and paint, so it takes nothing of the elevations; `fine` lays its picture on that many times as many
texels as the rest of the prop has, 1 to 4 (a face is looked at from nearer than a wall). `figure_file` writes one (user,
2026-12-24, on a sleeper of turned solids: "doesn't look very realistic").

**A pipe**: a block of its own keys, `"pipe": [[across, down, back], ...]`, its middle line's corners (across and down as
fractions of the front elevation, back in metres from the prop's front), and `thick`, its diameter in metres. `bend` is the radius
its corners are rounded to (one and a half times its thickness where left out; 0 mitres them) and `closed` true joins its end to
its start (a ring). Cable, conduit, handrails and hoops are pipes. The front elevation paints it all round, the paint
running from its middle to its edges and back again behind. One the drawing does not show, or shows behind something
else, states `"paint": [left, top, right, bottom]`, a stretch of pipe drawn elsewhere on the front elevation, which is
laid along it by its longer side instead.

`sides` is how many flats a round thing or a pipe is made of. `plain` and `rear` mean what they mean on a box. A turned
solid takes neither but that one `rear`, and `"plain": true` on a pipe that runs behind something paints it in its own
middle colour. A pipe's back is its front mirrored: letter a box on it, not the pipe."""
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import built, require

WAYS = {'top': (0, 0, 1), 'front': (0, 1, 0), 'rear': (0, -1, 0), 'left': (1, 0, 0), 'right': (-1, 0, 0), 'under': (0, 0, -1)}  # in the game's frame: the viewer's left is +x. A face that looks at two alike takes the first: a roof at 45 degrees its top view, a corner its front
UNDRAWN = 0.35  # how much an elevation nobody drew counts for when a face picks the one it looks at
SOFT = np.cos(np.radians(40))  # faces that meet more gently than this are one curve
STRETCH = 1.6  # the most extra pixels a sloping face's elevation gets for its slope
POINTS = 80
SIDES = {'round': 24, 'pipe': 10}
FLAT = 0.8  # a turned face that looks this much along its axis is painted from the axis's end
LEVEL = 0.98  # the same where nobody drew that end: a dome is then painted from round it, and only what is truly level is left without a drawing
BLEND = 10.0  # degrees either side of the join over which one side's paint goes over into the next
EDGE = 24.0  # a change of light (its logarithm, by the turn) round a solid quicker than this is something painted there and not its shading
LEAVES = 120  # the most leaves of one block
OWN = {'pipe', 'leaves', 'figure'}  # blocks of their own keys, without a box
FIGURES = Path(__file__).parent / 'sets' / 'figures'
SHAPED = ('outline', 'taper', 'round', 'pipe', 'leaves', 'figure')


def shaped(block):
    return any(key in block for key in SHAPED)


def box(size, block):
    """(x0, x1, y0, y1, z0, z1) of a block's box in the game's frame: x0 the viewer's left (+), y0 its near face (+)."""
    length, depth, height = size; left, top, right, bottom = block['front']; near, far = block['depth']
    return length / 2 - left * length, length / 2 - right * length, depth / 2 - near, depth / 2 - far, (1 - bottom) * height, (1 - top) * height


def seen(way, points, bounds):
    """Where points lie in an elevation of a box, as (across, down) fractions of the box."""
    x0, x1, y0, y1, z0, z1 = bounds; points = np.asarray(points, float); x, y, z = points[..., 0], points[..., 1], points[..., 2]
    across = {'front': lambda: (x0 - x) / (x0 - x1), 'rear': lambda: (x - x1) / (x0 - x1), 'right': lambda: (y0 - y) / (y0 - y1), 'left': lambda: (y - y1) / (y0 - y1)}.get(way, lambda: (x0 - x) / (x0 - x1))()
    down = {'top': lambda: (y - y1) / (y0 - y1), 'under': lambda: (y0 - y) / (y0 - y1)}.get(way, lambda: (z1 - z) / (z1 - z0))()
    return np.stack([across, down], -1)


def facing(normal, drawn):
    """The elevation a face looks at most squarely, one that is not drawn counting for little."""
    return max(WAYS, key=lambda way: round(float(np.dot(normal, WAYS[way])) * (1.0 if way in drawn else UNDRAWN), 9))


def drawn(spec):
    """The ways a prop's faces can look and find a drawing: its front, its back (the front again) and those it states."""
    return {'front', 'rear', *(('left', 'right') if 'side' in spec else ()), *(('top',) if 'top' in spec else ())}


def _area(points):
    x, y = np.asarray(points, float).T
    return float((x * np.roll(y, -1) - np.roll(x, -1) * y).sum() / 2)


def _crosses(points):
    """Whether an outline's sides cross or touch one another."""
    turn = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); count = len(points)
    for i in range(count):
        for j in range(i + 1, count):
            if j - i in (1, count - 1):
                continue
            a, b, c, d = points[i], points[(i + 1) % count], points[j], points[(j + 1) % count]
            if max(abs(turn(a, b, c)), abs(turn(a, b, d))) < 1e-12:  # in one line, as an arch's two feet are: they touch only where they overlap
                if all(max(min(a[k], b[k]), min(c[k], d[k])) <= min(max(a[k], b[k]), max(c[k], d[k])) for k in (0, 1)):
                    return True
            elif turn(a, b, c) * turn(a, b, d) <= 0 and turn(c, d, a) * turn(c, d, b) <= 0:
                return True
    return False


def triangles(points):
    """An outline that may bend inward cut into triangles of its corners, by its ears."""
    points = np.asarray(points, float); left = list(range(len(points))); sign = 1.0 if _area(points) > 0 else -1.0; found = []
    turn = lambda a, b, c: sign * ((points[b][0] - points[a][0]) * (points[c][1] - points[a][1]) - (points[b][1] - points[a][1]) * (points[c][0] - points[a][0]))
    same = (np.abs(points[:, None] - points) <= 1e-8 + 1e-5 * np.abs(points)).all(2).tolist()  # `np.allclose` of every two corners, once
    while len(left) > 3:
        for place in range(len(left)):
            a, b, c = left[place - 1], left[place], left[(place + 1) % len(left)]
            if turn(a, b, c) <= 1e-12:
                if abs(turn(a, b, c)) <= 1e-12 and (points[b] - points[a]) @ (points[c] - points[b]) >= 0:  # a corner on a straight side
                    left.pop(place); break
                continue
            if not any(min(turn(a, b, d), turn(b, c, d), turn(c, a, d)) >= -1e-12 for d in left if d not in (a, b, c) and not any(same[d][e] for e in (a, b, c))):
                found.append((a, b, c)); left.pop(place); break
        else:
            require(False, 'An outline that crosses itself has no inside')
    return found + ([tuple(left)] if turn(*left) > 1e-12 else [])


def _taper(block):
    share = lambda one: tuple(map(float, one)) if isinstance(one, list) else (float(one), float(one))
    return [share(one) for one in block.get('taper', [1, 1])]


def outlined(size, block, spec):
    """[(way, corners, normals)] of a block that is an outline carried through its box: flat faces, each of three
    corners or more bulging nowhere inward. One that lies on the ground is left out: nothing sees it."""
    x0, x1, y0, y1, z0, z1 = box(size, block); kind = block.get('outline', {}).get('seen', 'top'); shares = _taper(block); known = drawn(spec)
    points = np.asarray(block.get('outline', {}).get('points', [[0, 0], [1, 0], [1, 1], [0, 1]]), float)
    lift = {'front': lambda a, d, t: (x0 + a * (x1 - x0), y0 + t * (y1 - y0), z1 + d * (z0 - z1)),
            'side': lambda a, d, t: (x0 + t * (x1 - x0), y0 + a * (y1 - y0), z1 + d * (z0 - z1)),
            'top': lambda a, d, t: (x0 + a * (x1 - x0), y1 + d * (y0 - y1), z1 + t * (z0 - z1))}[kind]
    ends = [np.array([lift(0.5 + (a - 0.5) * sa, 0.5 + (d - 0.5) * sd, t) for a, d in points]) for t, (sa, sd) in zip((0, 1), shares)]
    caps = {'front': ('front', 'rear'), 'side': ('left', 'right'), 'top': ('top', 'under')}[kind]; found = []
    for way, end, share in zip(caps, ends, shares):
        if min(share) > 1e-9:
            found += [(way, end[list(three)], np.repeat([WAYS[way]], 3, 0)) for three in triangles(points)]
    out = 1.0 if _area(points) > 0 else -1.0; count = len(points); normals, corners, turns = [], [], []
    for index in range(count):
        after = (index + 1) % count; four = np.array([ends[0][index], ends[0][after], ends[1][after], ends[1][index]])
        normal = np.cross(four[2] - four[0], four[3] - four[1]); run = points[after] - points[index]
        away = np.asarray(lift(0.5 + out * run[1], 0.5 - out * run[0], 0.5), float) - np.asarray(lift(0.5, 0.5, 0.5), float)  # out of the outline
        size_ = np.linalg.norm(normal); normal = normal / size_ if size_ > 1e-12 else np.zeros(3)
        normals.append(normal * (1 if normal @ away > 0 else -1)); corners.append(four)
        square = np.cross(np.subtract(lift(*points[after], 0), lift(*points[index], 0)), np.subtract(lift(0.5, 0.5, 1), lift(0.5, 0.5, 0)))  # in metres: in shares of a box that is not square a corner has another angle
        turns.append(square / np.linalg.norm(square) * (1 if square @ away > 0 else -1))
    for index in range(count):
        if np.linalg.norm(normals[index]) < 0.5:  # a side drawn in to nothing
            continue
        at = lambda other: normals[index] + normals[other] if turns[index] @ turns[other] > SOFT else normals[index]  # by the outline's own corner: a roof of eight sides keeps its hips, however flat it is
        first, last = at(index - 1), at((index + 1) % count)
        found.append((facing(normals[index], known), corners[index], np.array([first, last, last, first])))
    return [one for one in found if spec.get('hung') or not (one[2].mean(0)[2] < -0.99 * np.linalg.norm(one[2].mean(0)) and one[1][:, 2].max() < 1e-6)]


def rings(block):
    """[(along, radius, and how far the ring lies off the axis along each of the two half-widths `_axes` gives)]"""
    found = []
    for along, radius, *off in block.get('rings', [[0, 1], [1, 1]]):
        a, b = off[0] if off else (0, 0); found.append((float(along), float(radius), *map(float, {'upright': (-b, a), 'across': (-a, -b), 'deep': (-b, -a)}[block['round']])))
    return found


def _axes(size, block):
    """(where a turned solid's axis starts, the axis, the two half-widths across it) in the game's frame: the first of
    the two points at the elevation its paint starts from, the second a quarter turn on (`_quarters`)."""
    x0, x1, y0, y1, z0, z1 = box(size, block); middle = np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]); wide, deep, high = (x0 - x1) / 2, (y0 - y1) / 2, (z1 - z0) / 2
    if block['round'] == 'upright':
        return middle + [0, 0, high], np.array([0, 0, -2 * high]), np.array([0, deep, 0]), np.array([-wide, 0, 0])
    if block['round'] == 'across':
        return middle + [wide, 0, 0], np.array([-2 * wide, 0, 0]), np.array([0, deep, 0]), np.array([0, 0, high])
    return middle + [0, deep, 0], np.array([0, -2 * deep, 0]), np.array([0, 0, high]), np.array([wide, 0, 0])


def _quarters(block):
    """The elevations round a turned solid's axis, a quarter turn apart, from the one its paint starts from."""
    return {'upright': ('front', 'right', 'rear', 'left'), 'across': ('front', 'top', 'rear', 'under'), 'deep': ('top', 'left', 'under', 'right')}[block['round']]


def _ends(block):
    return {'upright': ('top', 'under'), 'across': ('left', 'right'), 'deep': ('front', 'rear')}[block['round']]


def _runs(spec, block):
    """[(ring, next ring, its length, the way it is painted from or None for the paint that goes round)] of a turned solid."""
    start, axis, one, two = _axes(spec['size'], block); known = drawn(spec); long = float(np.linalg.norm(axis)); half = float(np.linalg.norm(one) + np.linalg.norm(two)) / 2; found = []
    for first, last in zip(rings(block), rings(block)[1:]):
        along, out = (last[0] - first[0]) * long, (last[1] - first[1]) * half; length = float(np.hypot(along, out))
        end = _ends(block)[0 if out > 0 else 1]
        found.append((first, last, length, end if abs(out) > (FLAT if end in known else LEVEL) * length else None))
    return found


def turned(size, block, spec):
    """(faces as `outlined` gives them, [(corners, normals, (across, down))] of the faces the paint goes round) of a
    turned solid. Its open ends are closed."""
    start, axis, one, two = _axes(size, block); sides = block.get('sides', SIDES['round']); profile = rings(block); runs = _runs(spec, block)
    point = lambda angle, ring: start + ring[0] * axis + (ring[1] * np.cos(angle) + ring[2]) * one + (ring[1] * np.sin(angle) + ring[3]) * two
    flat, wrapped = [], []; angles = 2 * np.pi * np.arange(sides + 1) / sides; total = sum(run[2] for run in runs if run[3] is None); gone = 0.0
    unit = axis / np.linalg.norm(axis); a, b = np.linalg.norm(one), np.linalg.norm(two)

    def normal(index, angle):
        (a0, r0, *c0), (a1, r1, *c1), _, _ = runs[index]; along = (a1 - a0) * np.linalg.norm(axis)
        out = np.cos(angle) / a * one / a + np.sin(angle) / b * two / b; out = out / np.linalg.norm(out); reach = (np.cos(angle) * one + np.sin(angle) * two) @ out  # how far the rim lies out the way it looks: on an oval less than from the axis
        found = out * along - unit * ((r1 - r0) * reach + ((c1[0] - c0[0]) * one + (c1[1] - c0[1]) * two) @ out)
        return found / np.linalg.norm(found)

    def soft(index, angle, end):
        other = index + (1 if end else -1); here = normal(index, angle)
        if 0 <= other < len(runs):
            there = normal(other, angle)
            return here + there if here @ there > SOFT else here
        return here
    for index, (first, last, length, way) in enumerate(runs):
        for one_, two_ in zip(range(sides), range(1, sides + 1)):
            f, g = angles[one_], angles[two_]
            corners = np.array([point(f, first), point(g, first), point(g, last), point(f, last)]); normals = np.array([soft(index, f, 0), soft(index, g, 0), soft(index, g, 1), soft(index, f, 1)])
            if way is None:
                v0, v1 = gone / total, (gone + length) / total; wrapped.append((corners, normals, np.array([[one_ / sides, v0], [two_ / sides, v0], [two_ / sides, v1], [one_ / sides, v1]])))
            else:
                flat.append((way, corners, normals))
        gone += length if way is None else 0.0
    for way, ring in zip(_ends(block), (profile[0], profile[-1])):
        if ring[1] > 1e-9:
            flat.append((way, np.array([point(angle, ring) for angle in angles[:-1]]), np.repeat([WAYS[way]], sides, 0)))
    ground = lambda corners, normals: not spec.get('hung') and corners[:, 2].max() < 1e-6 and normals.mean(0)[2] < 0
    return [face for face in flat if not ground(face[1], face[2])], wrapped


def middle_line(size, block):
    """(points, tangents, distance along) of a pipe's middle line in the game's frame, its corners rounded."""
    length, depth, height = size; thick = float(block['thick']); bend = float(block.get('bend', 1.5 * thick))
    points = np.array([(length / 2 - a * length, depth / 2 - back, (1 - d) * height) for a, d, back in block['pipe']]); closed = block.get('closed', False); count = len(points); line = []
    for index in range(count):
        here = points[index]
        if not closed and index in (0, count - 1):
            line.append((here, None)); continue
        back, on = points[index - 1] - here, points[(index + 1) % count] - here; lb, lo = np.linalg.norm(back), np.linalg.norm(on); back, on = back / lb, on / lo
        angle = np.arccos(np.clip(back @ on, -1, 1)); turn = np.pi - angle
        if turn < 1e-3:
            continue
        reach = bend * np.tan(turn / 2)
        room = lambda span, other: span * (0.5 if closed or 0 < other < count - 1 else 1.0)
        require(reach <= min(room(lb, index - 1), room(lo, (index + 1) % count)) + 1e-9, f'corner {index} of the pipe has no room for a bend of {bend:g} m: shorten the bend or move the corner')
        if bend <= 1e-9:
            line.append((here, on - back)); continue
        inward = (back + on) / np.linalg.norm(back + on); centre = here + inward * bend / np.cos(turn / 2); e1 = (here + back * reach - centre) / bend; e2 = -back; steps = max(2, int(np.ceil(np.degrees(turn) / 18)))
        line += [(centre + bend * (np.cos(turn * step / steps) * e1 + np.sin(turn * step / steps) * e2), -np.sin(turn * step / steps) * e1 + np.cos(turn * step / steps) * e2) for step in range(steps + 1)]
    where = np.array([one for one, _ in line]); keep = [0] + [index for index in range(1, len(where)) if np.linalg.norm(where[index] - where[index - 1]) > 1e-6]
    line = [line[index] for index in keep]; where = where[keep]
    tangents = [tangent if tangent is not None else (where[1] - where[0] if index == 0 else where[-1] - where[-2]) for index, (_, tangent) in enumerate(line)]
    if closed:
        where, tangents = np.vstack([where, where[:1]]), [*tangents, tangents[0]]
    tangents = np.array([one / np.linalg.norm(one) for one in tangents]); gone = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(where, axis=0), axis=1))])
    return where, tangents, gone


def _frames(tangents, closed):
    """[(front, side)] across a pipe at each of its points, carried along it without a twist: the first looks to the
    prop's front as nearly as it can. A ring's last is its first."""
    first = next(way for way in (np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.0, 1.0])) if abs(way @ tangents[0]) < 0.9); found = []
    for index, tangent in enumerate(tangents):
        if index:
            before = tangents[index - 1]; axis = np.cross(before, tangent); sine, cosine = np.linalg.norm(axis), before @ tangent
            if sine > 1e-9:
                axis = axis / sine; first = first * cosine + np.cross(axis, first) * sine + axis * (axis @ first) * (1 - cosine)
        first = first - tangent * (first @ tangent); first = first / np.linalg.norm(first); found.append((first, np.cross(tangent, first)))
    if closed:  # what the ring turned the frame by is given back along it
        turn = np.arctan2(found[-1][0] @ found[0][1], found[-1][0] @ found[0][0]); count = len(found) - 1
        found = [(np.cos(back) * one + np.sin(back) * two, np.cos(back) * two - np.sin(back) * one) for (one, two), back in zip(found, -turn * np.arange(count + 1) / count)]
    return found


def _radials(where, tangents, frames, angles, mitred):
    """(each run's way at its start, at its end, the ways out of the pipe round it at its start, at its end). A mitred
    corner belongs to two straight runs, and each keeps its own way up to it: shared, a run's light and the drawing it
    is painted from turned with the corner along all its length (review, 2026-12-22)."""
    out = np.array([np.cos(angles)[:, None] * one + np.sin(angles)[:, None] * two for one, two in frames])
    if not mitred:
        return tangents[:-1], tangents[1:], out[:-1], out[1:]
    ways = np.diff(where, axis=0); ways = ways / np.linalg.norm(ways, axis=1, keepdims=True)
    flat = lambda one: one - np.einsum('rak,rk->ra', one, ways)[..., None] * ways[:, None]; even = lambda one: one / np.linalg.norm(one, axis=2, keepdims=True)
    return ways, ways, even(flat(out[:-1])), even(flat(out[1:]))


def piped(size, block):
    """[(corners, normals, (across, down))] of a pipe's faces: across its patch runs along it, down it round it. Its
    ends are closed with the paint they end in."""
    where, tangents, gone = middle_line(size, block); frames = _frames(tangents, block.get('closed', False)); sides = block.get('sides', SIDES['pipe']); radius = float(block['thick']) / 2; angles = 2 * np.pi * np.arange(sides + 1) / sides; found = []
    out = np.array([[np.cos(angle) * one + np.sin(angle) * two for angle in angles] for one, two in frames]); _, _, starts, ends = _radials(where, tangents, frames, angles, block.get('bend') == 0)
    rim = where[:, None] + out * radius
    if block.get('bend') == 0:  # a mitred corner's rim lies on the plane between its two runs
        for index in range(1, len(where) - (0 if block.get('closed') else 1)):
            before = where[index] - where[index - 1]; before = before / np.linalg.norm(before); plane = tangents[index]
            flat = out[index] - np.outer(out[index] @ before, before); flat = flat / np.linalg.norm(flat, axis=1, keepdims=True)
            rim[index] = where[index] + radius * (flat - np.outer(flat @ plane / (before @ plane), before))
        if block.get('closed'):
            rim[0] = rim[-1]
    for i in range(len(where) - 1):
        for j in range(sides):
            u0, u1 = gone[i] / gone[-1], gone[i + 1] / gone[-1]
            found.append((np.array([rim[i, j], rim[i + 1, j], rim[i + 1, j + 1], rim[i, j + 1]]), np.array([starts[i, j], ends[i, j], ends[i, j + 1], starts[i, j + 1]]), np.array([[u0, j / sides], [u1, j / sides], [u1, (j + 1) / sides], [u0, (j + 1) / sides]])))
    if not block.get('closed', False):
        for index, u, sign in ((0, 0.0, -1), (-1, 1.0, 1)):
            reach = min(0.03 * block['thick'] / gone[-1], 0.1); high = 0.03 / np.pi  # a small disc of the paint it ends in, a little in from the rim, on the side that faces front
            found.append((rim[index, :-1], np.repeat([sign * tangents[index]], sides, 0), np.array([[u - sign * reach * (4 + np.cos(angle)), 0.5 + high * np.sin(angle)] for angle in angles[:-1]])))
    return found


def _lines(size, block):
    """The middle lines of a block's leaves in the game's frame."""
    length, depth, height = size
    return [np.array([(length / 2 - a * length, depth / 2 - back, (1 - d) * height) for a, d, back in leaf], float) for leaf in block['leaves']]


def leafed(size, block):
    """[(corners, normals, (across, down))] of a block's leaves, each a strip along its middle line, seen from both sides:
    across its patch is from its foot to its tip. The two sides lie a hair apart, or the converter takes one for the other."""
    lines = _lines(size, block); wide = float(block['wide']); shares = np.array(block.get('widths', [1, 1]), float); roll = np.radians(float(block.get('turn', 0))); found = []; up = np.array([0.0, 0.0, 1.0])
    unit = lambda one: one / np.linalg.norm(one, axis=-1, keepdims=True)
    for line in lines:
        steps = np.diff(line, axis=0); gone = np.concatenate([[0.0], np.cumsum(np.linalg.norm(steps, axis=1))]); u = gone / gone[-1]; ways = unit(steps)
        along = unit(np.vstack([ways[:1], ways[:-1] + ways[1:], ways[-1:]])); heading = (line[-1] - line[0]) * [1, 1, 0]
        level = np.cross(unit(heading) if np.linalg.norm(heading) > 1e-4 else np.array([0.0, 1.0, 0.0]), up)  # one that stands upright faces the front
        across = unit(level - along * (along @ level)[:, None]); over = np.cross(across, along)
        across, over = np.cos(roll) * across + np.sin(roll) * over, np.cos(roll) * over - np.sin(roll) * across
        half = np.interp(u, np.linspace(0, 1, len(shares)), shares) / 2
        for sign in (1, -1):
            lit = unit(sign * over + 0.5 * up); base = line + sign * 0.0008 * over; left, right = base - across * (half * wide)[:, None], base + across * (half * wide)[:, None]
            for i in range(len(line) - 1):
                found.append((np.array([left[i], right[i], right[i + 1], left[i + 1]]), np.array([lit[i], lit[i], lit[i + 1], lit[i + 1]]),
                              np.array([[u[i], 0.5 - half[i]], [u[i], 0.5 + half[i]], [u[i + 1], 0.5 + half[i + 1]], [u[i + 1], 0.5 - half[i + 1]]])))
    return found


def leaf(spec, block, drawings, wide, high):
    """What `wrap` gives, of a block's leaves: the stretch of the front elevation they state, foot to tip."""
    left, top, right, bottom = block['paint']; run, down = (np.arange(wide) + 0.5) / wide, (np.arange(high) + 0.5) / high
    at = np.meshgrid(left + run * (right - left), top + down * (bottom - top)) if (right - left) * spec['size'][0] >= (bottom - top) * spec['size'][2] else np.meshgrid(bottom - run * (bottom - top), left + down * (right - left))[::-1]
    opened = drawings['front'].open(*at)
    return drawings['front'].read(*at), opened if opened.any() else None, float(drawings['front'].off(*at).mean())


def figure_file(name, corners, normals, uvs, picture, folder=None):
    """Write a figure for `figure` blocks: triangles as [corner of face 0, 0, 0, 1, 1, 1, ...] in the game's frame, facing +y, wound
    to look outward, with the way each corner is lit and where it lies in the picture (from its top left). The figure is
    moved to stand on its middle and drawn one metre tall."""
    corners, normals, uvs = (np.asarray(one, float) for one in (corners, normals, uvs)); low, high = corners.min(0), corners.max(0)
    folder = Path(folder or FIGURES); folder.mkdir(parents=True, exist_ok=True)
    corners = (corners - [(low[0] + high[0]) / 2, (low[1] + high[1]) / 2, low[2]]) / (high[2] - low[2])
    square = np.cross(corners[1::3] - corners[::3], corners[2::3] - corners[::3]); size_ = np.linalg.norm(square, axis=1); keep = size_ > 1e-12
    against = (square * normals.reshape(-1, 3, 3).sum(1)).sum(1) <= 0  # `lay` winds a face the way it is lit: one lit from behind would be turned inside out
    normals = normals.reshape(-1, 3, 3).copy(); normals[against & keep] = (square[against & keep] / size_[against & keep, None])[:, None]
    np.savez_compressed(folder / f'{name}.npz', corners=corners.reshape(-1, 3, 3)[keep].astype('f4'), normals=normals[keep].astype('f4'), uvs=uvs.reshape(-1, 3, 2)[keep].astype('f4'))
    picture.convert('RGB').save(folder / f'{name}.png', optimize=True)


@lru_cache(maxsize=4)
def _figure(name, folder):
    """(corners, normals, uvs, picture, the picture's side in metres on a figure one metre tall)"""
    from PIL import Image
    with np.load(Path(folder) / f'{name}.npz') as held:
        corners, normals, uvs = (held[key].astype(float) for key in ('corners', 'normals', 'uvs'))
    with Image.open(Path(folder) / f'{name}.png') as image:
        picture = np.asarray(image.convert('RGB'), float) / 255
    area = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1).sum()
    u, v = uvs[:, 1] - uvs[:, 0], uvs[:, 2] - uvs[:, 0]
    return corners, normals, uvs, picture, float(np.sqrt(area / np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]).sum()))


def figured(size, block):
    """[(corners, normals, (across, down))] of a block's figure."""
    length, depth, height = size; corners, normals, uvs, _, _ = _figure(block['figure'], str(FIGURES)); across, down, back = block['at']
    return list(zip(corners * block['tall'] + [length / 2 - across * length, depth / 2 - back, (1 - down) * height], normals, uvs))


def likeness(spec, block, drawings, wide, high):
    """What `wrap` gives, of a block's figure: its own picture, at the size of its patch."""
    from PIL import Image
    picture = (_figure(block['figure'], str(FIGURES))[3] * 255).round().astype(np.uint8)
    return np.asarray(Image.fromarray(picture).resize((wide, high), Image.LANCZOS), float) / 255, None, 0.0


def bounds(size, block):
    """A block's (left, top, right, bottom, near, far): what a box or an outline states, and what a turned solid or a
    pipe takes up. A solid of six flats that lies down does not fill its box, and the converter scales a model to the
    height its game set states (`blocks.stands`): the box's made it a sixth too large (review, 2026-12-22)."""
    if not {'round', *OWN} & set(block):
        return (*block['front'], *block['depth'])
    if 'round' in block:
        start, axis, one, two = _axes(size, block); sides = block.get('sides', SIDES['round']); angles = 2 * np.pi * np.arange(sides) / sides
        rim = np.cos(angles)[:, None] * one + np.sin(angles)[:, None] * two; points = np.concatenate([start + along * axis + radius * rim + a * one + b * two for along, radius, a, b in rings(block)])
    else:
        points = np.concatenate([face[0] for face in (piped if 'pipe' in block else figured if 'figure' in block else leafed)(size, block)])
    length, depth, height = size; low, high = points.min(0), points.max(0)
    return tuple(map(float, ((length / 2 - high[0]) / length, 1 - high[2] / height, (length / 2 - low[0]) / length, 1 - low[2] / height, depth / 2 - high[1], depth / 2 - low[1])))


def solid(spec, block):
    """(flat faces [(way, corners, normals)], faces of a patch of their own [(corners, normals, (across, down))]) of a block of any shape here."""
    size = spec['size']
    return ([], figured(size, block)) if 'figure' in block else ([], leafed(size, block)) if 'leaves' in block else ([], piped(size, block)) if 'pipe' in block else turned(size, block, spec) if 'round' in block else (outlined(size, block, spec), [])


def patches(spec, block):
    """{way or 'round': (across, up) in metres} of the patches a block is painted on: the box as each elevation sees
    it, made finer where a face slopes away, and what goes round a turned solid or a pipe."""
    size = spec['size']; flat, wrapped = solid(spec, block); found = {}
    for way in dict.fromkeys(face[0] for face in flat):
        x0, x1, y0, y1, z0, z1 = box(size, block); wide, high = {'left': (y0 - y1, z1 - z0), 'right': (y0 - y1, z1 - z0), 'top': (x0 - x1, y0 - y1), 'under': (x0 - x1, y0 - y1)}.get(way, (x0 - x1, z1 - z0))
        axis = int(np.flatnonzero(WAYS[way])[0]); u, v = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[axis]; steep = [1.0, 1.0]
        for _, _, normals in (face for face in flat if face[0] == way):
            normal = normals.mean(0); normal = normal / np.linalg.norm(normal); deep = max(abs(normal[axis]), 1e-6)
            steep = [max(steep[0], float(np.hypot(1, normal[u] / deep))), max(steep[1], float(np.hypot(1, normal[v] / deep)))]
        found[way] = (wide * min(steep[0], STRETCH), high * min(steep[1], STRETCH))
    if 'figure' in block:
        side = _figure(block['figure'], str(FIGURES))[4] * block['tall'] * block.get('fine', 1); found['round'] = (side, side)
    elif 'leaves' in block:
        found['round'] = (max(float(np.linalg.norm(np.diff(line, axis=0), axis=1).sum()) for line in _lines(size, block)), float(block['wide']))
    elif wrapped and 'pipe' in block:
        found['round'] = (float(middle_line(size, block)[2][-1]), float(np.pi * block['thick']))
    elif wrapped:
        _, _, one, two = _axes(size, block); most = max(ring[1] for ring in rings(block)); a, b = np.linalg.norm(one) * most, np.linalg.norm(two) * most
        found['round'] = (float(np.pi * (3 * (a + b) - np.sqrt((3 * a + b) * (a + 3 * b)))), sum(run[2] for run in _runs(spec, block) if run[3] is None))
    return found


def lay(made, corners, uvs, normals):
    """Put a flat face of any number of corners on a mesh, wound to look the way its normals do; corners that fall
    together (a roof's peak) are one."""
    corners, uvs, normals = np.asarray(corners, float), np.asarray(uvs, float), np.asarray(normals, float); normals = normals / np.linalg.norm(normals, axis=1, keepdims=True)
    for index in range(1, len(corners) - 1):
        three = [0, index, index + 1]; across = np.cross(corners[index] - corners[0], corners[index + 1] - corners[0])
        if np.linalg.norm(across) < 1e-10:
            continue
        start = len(made.vertices); made.vertices += list(corners[three]); made.uvs += list(uvs[three]); made.normals += list(normals[three])
        made.faces.append([start, start + 1, start + 2] if across @ normals.mean(0) > 0 else [start, start + 2, start + 1])


def covered(spec, block, way, wide, high):
    """Which texels of a `wide` by `high` patch the faces painted from it lie on: what of the box the shape fills."""
    from PIL import Image, ImageDraw
    image = Image.new('L', (wide, high)); draw = ImageDraw.Draw(image); limits = box(spec['size'], block)
    for name, corners, _ in solid(spec, block)[0]:
        if name == way:
            draw.polygon([(across * wide, down * high) for across, down in seen(way, corners, limits)], fill=255)
    return np.asarray(image) > 0


class Drawing:
    """An elevation read at points of it (fractions of the prop's box there) and not as a rectangle. Its ground is filled
    outward from the prop's edge, so that a face that reaches a hair past the drawing takes the edge's colour and not
    the ground's; `off` still says where the ground was."""

    def __init__(self, picture, quad, ground, hole=None):
        from scipy import ndimage
        shown = np.asarray(picture.convert('RGB'), float) / 255; self.ground = np.asarray(ground) > 127; self.quad = quad; self.hole = None if hole is None else np.asarray(hole) < 128
        rim = ndimage.binary_dilation(self.ground, iterations=2) if not self.ground.all() else self.ground  # the drawing's edge is half ground already
        rows, columns = ndimage.distance_transform_edt(rim if not rim.all() else self.ground, return_distances=False, return_indices=True) if self.ground.any() and not self.ground.all() else np.indices(self.ground.shape)
        self.colour = shown[rows, columns]

    def _at(self, across, down):
        (x0, y0), (x1, _), (_, y2), _ = self.quad
        return x0 + np.asarray(across, float) * (x1 - x0) - 0.5, y0 + np.asarray(down, float) * (y2 - y0) - 0.5

    def read(self, across, down):
        x, y = self._at(across, down); high, wide = self.ground.shape; x, y = x.clip(0, wide - 1.001), y.clip(0, high - 1.001); i, j = np.floor(y).astype(int), np.floor(x).astype(int); s, t = (x - j)[..., None], (y - i)[..., None]
        k, m = np.minimum(i + 1, high - 1), np.minimum(j + 1, wide - 1)
        return (self.colour[i, j] * (1 - s) + self.colour[i, m] * s) * (1 - t) + (self.colour[k, j] * (1 - s) + self.colour[k, m] * s) * t

    def _mask(self, mask, across, down):
        x, y = self._at(across, down); high, wide = mask.shape
        return mask[y.round().astype(int).clip(0, high - 1), x.round().astype(int).clip(0, wide - 1)]

    def off(self, across, down):
        return self._mask(self.ground, across, down)

    def open(self, across, down):
        return np.zeros(np.shape(across), bool) if self.hole is None else self._mask(self.hole, across, down)


def _levelled(picture, turn=1.0):
    """What one drawing shows of a round solid, `turn` of the way round it, without the light and dark the drawing gave
    it across its width. Each drawing's part is brought to its own middle light before they are blended, so that a side
    drawn darker than the front stays darker; the front carried on over a tank's top and down behind is one part, or it
    came out in steps (review, 2026-12-22). That light changes little by little, and what is painted on the
    solid changes at an edge: so it is added up across the drawing from the small changes alone, each column's middle
    one over the rows that have no edge there. A label keeps its colour however tall it is; levelled by each column's
    own light, one of three quarters the height came out dim, in a dark band (review, 2026-12-22). The light and dark
    up and down it stays."""
    from scipy import ndimage
    high, wide = picture.shape[:2]; closed = turn >= 1; mode = 'wrap' if closed else 'nearest'; soft = max(1.0, wide / turn / 400); light = np.log(ndimage.gaussian_filter(picture.mean(axis=2), soft, mode=('nearest', mode)).clip(0.02))
    change = np.diff(light, axis=1, append=light[:, :1]) if closed else np.diff(light, axis=1); edge = np.abs(change) * wide / turn > EDGE; reach = int(np.ceil(3 * soft))
    edge = ndimage.maximum_filter1d(edge.astype(np.uint8), 2 * reach + 1, axis=1, mode=mode) > 0
    kept = np.flatnonzero((~edge).mean(axis=0) >= 0.1)
    if not len(kept):
        return picture
    steps = np.array([np.median(change[~edge[:, column], column]) for column in kept]); steps = np.interp(np.arange(change.shape[1]), kept, steps, period=wide if closed else None)
    shade = np.concatenate([[0.0], np.cumsum(steps - steps.mean() if closed else steps)])[:wide]; shade = np.exp(np.median(shade) - shade)
    return (picture * shade.clip(0.7, 1.4)[None, :, None]).clip(0, 1)


def wrap(spec, block, drawings, wide, high):
    """(what goes round a turned solid as a `high` by `wide` picture, where it is see-through, the share of it read off its front elevation's ground)."""
    size = spec['size']; start, axis, one, two = _axes(size, block); limits = box(size, block); runs = [run for run in _runs(spec, block) if run[3] is None]; total = sum(run[2] for run in runs)
    gone = np.concatenate([[0.0], np.cumsum([run[2] for run in runs])]) / total; v = (np.arange(high) + 0.5) / high; which = np.searchsorted(gone, v, side='right').clip(1, len(runs)) - 1
    share = (v - gone[which]) / np.maximum(gone[which + 1] - gone[which], 1e-12); ends = np.array([[*run[0], *run[1]] for run in runs])[which]
    along, radius = ends[:, 0] + share * (ends[:, 4] - ends[:, 0]), ends[:, 1] + share * (ends[:, 5] - ends[:, 1])
    degrees = (np.arange(wide) + 0.5) / wide * 360; angle = np.radians(degrees)
    off = [(ends[:, at] + share * (ends[:, at + 4] - ends[:, at]))[:, None] for at in (2, 3)]  # how far each row's ring lies off the axis
    points = start + along[:, None, None] * axis + (radius[:, None, None] * np.cos(angle)[None, :, None] + off[0][..., None]) * one + (radius[:, None, None] * np.sin(angle)[None, :, None] + off[1][..., None]) * two
    left, top, right, bottom = block['front']; near, far = block['depth']; depth = size[1]
    parts, opened, weights, ground = {}, np.zeros((high, wide)), np.zeros((1, wide)), []; behind = 0.0
    for quarter, way in enumerate(_quarters(block)):
        away = np.abs((degrees - 90 * quarter + 180) % 360 - 180); weight = ((45 + BLEND - away) / (2 * BLEND)).clip(0, 1)[None, :]
        used = np.flatnonzero(weight[0] > 0)
        across, down = np.moveaxis(seen(way, points[:, used], limits), -1, 0); name = 'side' if way in ('left', 'right') else way
        if name in drawings:
            drawing = drawings[name]
            if name == 'side':  # the side elevation is seen from the right: the left end is it mirrored
                across = across if way == 'right' else 1 - across; across, down = (near + across * (far - near)) / depth, top + down * (bottom - top)
            elif name == 'top':
                across, down = left + across * (right - left), 1 - far / depth + down * (far - near) / depth
            else:
                across, down = (left + across * (right - left)) if name == 'front' else (1 - right + across * (right - left)), top + down * (bottom - top)
        elif way == 'under' and block['round'] == 'deep' and 'top' in drawings and any(np.abs(one).max() > 1e-6 for one in off):  # a wing's underside is its upper side again: the front shows the body before it, and a jet's stripe came out across its wings (review, 2026-12-24)
            drawing = drawings['top']; across, down = np.moveaxis(seen('top', points[:, used], limits), -1, 0); across, down = left + across * (right - left), 1 - far / depth + down * (far - near) / depth
        else:
            drawing = drawings['front']
            if block['round'] == 'deep':  # a disc's rim is the colour its face has at the edge
                across, down = 0.5 - np.sin(angle[used])[None, :] * 0.46 * radius[:, None] - off[1] / 2, 0.5 - np.cos(angle[used])[None, :] * 0.46 * radius[:, None] - off[0] / 2
            elif block['round'] == 'across':  # the front goes on over the top and down behind, as on a pipe, so that a collar or a band meets itself
                across, down = np.moveaxis(seen('front', points[:, used], limits), -1, 0); down = 0.5 + (down - 0.5) * 0.94
                across = 1 - across if way == 'rear' and block.get('rear') == 'same' else across
            across, down = left + across * (right - left), top + down * (bottom - top)
        if drawing is drawings['front'] and len(used):  # a rod two pixels round may show nothing of a quarter
            ground.append(drawing.off(across, down).ravel()); behind = float(ground[-1].mean()) if way == 'rear' and block.get('rear') == 'same' else behind  # the front again behind a lopsided solid lies off it there alone
        colour, share = parts.setdefault(name if name in drawings else 'front', (np.zeros((high, wide, 3)), np.zeros(wide))); colour[:, used] += drawing.read(across, down) * weight[:, used, None]; share += weight[0]
        opened[:, used] += drawing.open(across, down) * weight[:, used]; weights += weight
    opened = opened / weights > 0.5; made = np.zeros((high, wide, 3))
    for colour, share in parts.values():
        gaps = np.flatnonzero(share <= 0); columns = np.arange(wide) if not len(gaps) else (np.arange(wide) + gaps[0]) % wide; columns = columns[share[columns] > 0]  # from a gap on, so that no stretch crosses the picture's edge
        for stretch in np.split(columns, np.flatnonzero(np.diff(columns) % wide != 1) + 1) if len(columns) else ():  # a rod two pixels round may show nothing of a drawing
            made[:, stretch] += _levelled(colour[:, stretch] / share[stretch][None, :, None], len(stretch) / wide) * share[stretch][None, :, None]
    return made / weights[..., None], opened if opened.any() else None, max(behind, float(np.concatenate(ground).mean())) if ground else 0.0


def along(spec, block, drawings, wide, high):
    """What `wrap` gives, of a pipe: along it is across the picture. It is nowhere see-through, and it is its middle line
    that is held to the drawing, or the stretch it takes its paint from."""
    size = spec['size']; length, depth, height = size; where, tangents, gone = middle_line(size, block); frames = _frames(tangents, block.get('closed', False)); radius = float(block['thick']) / 2
    u = (np.arange(wide) + 0.5) / wide * gone[-1]; angle = (np.arange(high) + 0.5) / high * 2 * np.pi; run = np.searchsorted(gone, u, side='right').clip(1, len(gone) - 1) - 1; share = ((u - gone[run]) / (gone[run + 1] - gone[run]))[:, None]
    blend = lambda first, last: first[run] * (1 - share if first.ndim == 2 else (1 - share)[..., None]) + last[run] * (share if first.ndim == 2 else share[..., None])
    way0, way1, starts, ends = _radials(where, tangents, frames, angle, block.get('bend') == 0); middle, tangent = blend(where[:-1], where[1:]), blend(way0, way1)
    points = middle[None] + 0.85 * radius * np.moveaxis(blend(starts, ends), 0, 1)
    if 'paint' in block:
        left, top, right, bottom = block['paint']; round_ = 0.5 + 0.425 * np.sin(angle)
        run = (np.arange(wide) + 0.5) / wide  # a stretch drawn upright is read down, along the pipe and not across it (the cable conduit, 2026-12-22)
        colour = drawings['front'].read(*(np.meshgrid(left + run * (right - left), top + round_ * (bottom - top)) if (right - left) * length >= (bottom - top) * height
                                          else np.meshgrid(top + run * (bottom - top), left + round_ * (right - left))[::-1]))
        across, down = np.meshgrid(np.linspace(left, right, 50), np.linspace(top, bottom, 20)); return colour, None, float(drawings['front'].off(across, down).mean())
    whole = (length / 2, -length / 2, depth / 2, -depth / 2, 0.0, height); fit = lambda way, points_: np.moveaxis(seen(way, points_, whole), -1, 0)
    colour = drawings['front'].read(*fit('front', points))
    for name, way in (('top', 'top'), ('side', 'right')):  # a run that goes straight back shows the front only its end
        if name in drawings:
            deep = np.abs(tangent[:, 1]) > FLAT; colour[:, deep] = drawings[name].read(*fit(way, points[:, deep]))
    if block.get('plain'):
        rough = colour.mean(axis=2) - built._blurred(colour, 3).mean(axis=2); colour = np.clip(np.median(colour.reshape(-1, 3), axis=0) + rough[..., None] * 0.6, 0, 1)
    straight = np.abs(tangent[:, 1]) <= FLAT
    return colour, None, float(drawings['front'].off(*fit('front', middle[straight])).mean()) if straight.any() else 0.0


def check(name, index, spec, block):
    """Hold a block of one of these shapes to what it may state."""
    number = lambda one: type(one) in (int, float) and np.isfinite(one); told = f'{name}: block {index}'
    kinds = [key for key in ('outline', 'round', 'pipe', 'leaves', 'figure') if key in block]
    require(len(kinds) <= 1 and not ('taper' in block and kinds not in ([], ['outline'])), f'{told} is an outline, a turned solid or a pipe, one of them, and only an outline or a box tapers')
    if 'sides' in block:
        require(kinds in (['round'], ['pipe']) and type(block['sides']) is int and 3 <= block['sides'] <= 64, f'{told}: sides, 3 to 64, is of a turned solid or a pipe')
    if 'figure' in block:
        named, at = block['figure'], block.get('at')
        require(set(block) <= {'figure', 'at', 'tall', 'fine'} and isinstance(at, list) and len(at) == 3 and all(map(number, at)) and number(block.get('tall')) and 0.05 <= block['tall'] <= 5 and number(block.get('fine', 1)) and 1 <= block.get('fine', 1) <= 4,
                f'{told}: a figure states its name, at ([across, down, back] of the middle of its foot) and tall, and may state fine, 1 to 4')
        require(isinstance(named, str) and Path(named).name == named and all((FIGURES / f'{named}{kind}').is_file() for kind in ('.npz', '.png')), f'{told}: no figure {named!r} in sets/figures')
        left, top, right, bottom, near, far = bounds(spec['size'], block); length, depth, height = spec['size']
        require(min(left * length, top * height, near, (1 - right) * length, (1 - bottom) * height, depth - far) >= -0.01, f'{told}: the figure reaches out of the prop\'s size')
        return
    if 'leaves' in block:
        paint, lines, shares = block.get('paint'), block['leaves'], block.get('widths', [1, 1])
        require(set(block) <= {'leaves', 'wide', 'widths', 'turn', 'paint'} and number(block.get('wide')) and 0.004 <= block['wide'] <= 5 and number(block.get('turn', 0)) and abs(block.get('turn', 0)) <= 180,
                f'{told}: leaves state leaves, wide and paint, and may state widths and turn (degrees)')
        require(isinstance(paint, list) and len(paint) == 4 and all(map(number, paint)) and 0 <= paint[0] < paint[2] <= 1 and 0 <= paint[1] < paint[3] <= 1, f'{told}: leaves state their paint, [left, top, right, bottom] of the front elevation')
        require(isinstance(shares, list) and 2 <= len(shares) <= 12 and all(number(one) and 0 <= one <= 1 for one in shares) and max(shares) == 1, f'{told}: widths are shares of wide from foot to tip, the widest 1')
        require(isinstance(lines, list) and 1 <= len(lines) <= LEAVES and all(isinstance(line, list) and 2 <= len(line) <= 8 and all(isinstance(one, list) and len(one) == 3 and all(map(number, one)) for one in line) for line in lines),
                f'{told}: leaves are one to {LEAVES} middle lines, each of two to eight places [across, down, back]')
        for line in _lines(spec['size'], block):
            steps = np.diff(line, axis=0); long = np.linalg.norm(steps, axis=1)
            require((long > 1e-4).all() and all(a @ b > -0.5 * m * n for a, b, m, n in zip(steps, steps[1:], long, long[1:])), f'{told}: a leaf\'s places lie apart, and it does not double back')
        left, top, right, bottom, near, far = bounds(spec['size'], block); length, depth, height = spec['size']
        require(min(left * length, top * height, near, (1 - right) * length, (1 - bottom) * height, depth - far) >= -0.01, f'{told}: a leaf reaches out of the prop\'s size with its width')
        return
    if 'pipe' in block:
        require(set(block) <= {'pipe', 'thick', 'bend', 'closed', 'sides', 'plain', 'paint'} and type(block.get('plain', False)) is bool and type(block.get('closed', False)) is bool, f'{told}: a pipe states pipe and thick, and may state bend, closed, sides, plain and paint')
        paint = block.get('paint', [0, 0, 1, 1])
        require(isinstance(paint, list) and len(paint) == 4 and all(map(number, paint)) and 0 <= paint[0] < paint[2] <= 1 and 0 <= paint[1] < paint[3] <= 1 and not {'plain', 'paint'} <= set(block),
                f'{told}: paint is [left, top, right, bottom] of the front elevation, a stretch of pipe drawn there, and is not stated with plain')
        path = block['pipe']; closed = block.get('closed', False)
        require(isinstance(path, list) and (3 if closed else 2) <= len(path) <= POINTS and all(isinstance(one, list) and len(one) == 3 and all(map(number, one)) for one in path), f'{told}: a pipe is its middle line\'s corners, [across, down, back], two or more')
        require(number(block.get('thick')) and 0.004 <= block['thick'] <= 5 and number(block.get('bend', 0)) and 0 <= block.get('bend', 0) <= 40, f'{told}: thick is a pipe\'s diameter in metres and bend the radius of its corners')
        points = np.array(path, float) * [spec['size'][0], spec['size'][2], 1]; steps = np.diff(np.vstack([points, points[:1]]) if closed else points, axis=0)
        require((np.linalg.norm(steps, axis=1) > 1e-4).all(), f'{told}: a pipe\'s corners lie apart')
        units = steps / np.linalg.norm(steps, axis=1, keepdims=True); turns = (units * np.roll(units, -1, 0)).sum(1)[: None if closed else -1]
        require((turns > -0.98).all(), f'{told}: a pipe does not double back on itself')
        try:
            left, top, right, bottom, near, far = bounds(spec['size'], block)
        except ValueError as failure:
            raise ValueError(f'{told}: {failure}') from None
        length, depth, height = spec['size']; slack = 0.01
        require(min(left * length, top * height, near, (1 - right) * length, (1 - bottom) * height, depth - far) >= -slack, f'{told}: the pipe reaches out of the prop\'s size with its thickness')
        return
    if 'round' in block:
        require(block['round'] in ('upright', 'across', 'deep') and 'plain' not in block and ('rear' not in block or block['round'] == 'across'), f'{told}: round is the way its axis runs, upright, across or deep, and a turned solid states neither plain nor rear, but for the rear of one that lies across')
        profile = block.get('rings', [[0, 1], [1, 1]])
        require(isinstance(profile, list) and 2 <= len(profile) <= POINTS and all(isinstance(one, list) and len(one) in (2, 3) and all(map(number, one[:2])) and 0 <= one[0] <= 1 and 0 <= one[1] <= 1
                and (len(one) == 2 or isinstance(one[2], list) and len(one[2]) == 2 and all(map(number, one[2]))) for one in profile), f'{told}: rings are [along, radius], shares of the box, two or more, and a ring may state a third, [one way, the other], off the axis')
        array = np.array([one[:2] for one in profile], float); reach = array[:, 1] + np.array([max(map(abs, one[2])) if len(one) == 3 else 0.0 for one in profile])
        require(array[0][0] == 0 and array[-1][0] == 1 and (np.diff(array[:, 0]) >= 0).all() and (np.abs(np.diff(array, axis=0)).sum(1) > 0).all() and abs(reach.max() - 1) < 1e-3,
                f'{told}: rings run from one end of the box (0) to the other (1), never back, and the widest fills it (1), with how far it lies off the axis')
        require(array[0][1] + array[1][1] > 0 and array[-1][1] + array[-2][1] > 0, f'{told}: a turned solid begins and ends with something of it: rings of no radius at an end are bare axis; draw the box in to the solid')  # its height would count them (`bounds`)
        require(any(run[3] is None for run in _runs(spec, block)), f'{told}: a turned solid has a side that goes round')
        return
    require('rings' not in block, f'{told}: rings are of a turned solid')
    if 'outline' in block:
        outline = block['outline']
        require(isinstance(outline, dict) and set(outline) == {'seen', 'points'} and outline['seen'] in ('front', 'side', 'top') and isinstance(outline['points'], list) and 3 <= len(outline['points']) <= POINTS
                and all(isinstance(one, list) and len(one) == 2 and all(map(number, one)) and 0 <= one[0] <= 1 and 0 <= one[1] <= 1 for one in outline['points']), f'{told}: an outline states the side it is seen from, front, side or top, and its points, shares of the block\'s box')
        points = np.array(outline['points'], float)
        require((points.min(0) == 0).all() and (points.max(0) == 1).all(), f'{told}: an outline reaches every edge of its box; draw the box in to it')
        require((np.linalg.norm(points - np.roll(points, -1, 0), axis=1) > 1e-6).all() and abs(_area(points)) > 1e-6 and not _crosses(points), f'{told}: an outline does not cross or touch itself')
    if 'taper' in block:
        taper = block['taper']; fine = lambda one: number(one) and 0 <= one <= 1
        require(isinstance(taper, list) and len(taper) == 2 and all(fine(one) or isinstance(one, list) and len(one) == 2 and all(map(fine, one)) for one in taper), f'{told}: taper is the share of the outline at its top and at its foot, each a number or [across, deep], 0 to 1')
        shares = np.array(_taper(block)); require((shares.max(0) == 1).all(), f'{told}: one end of a taper fills the box each way (1); draw the box in to it')
        require(block.get('outline', {}).get('seen', 'top') == 'top', f'{told}: an outline seen from the top tapers, or a plain box')
