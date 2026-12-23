"""The badge lanyard: a strap round the neck, lying on what is worn, down to a clip and a card holder at mid-chest
whose card shows the logo, on the neck slot.

It is built, not generated (user, 2026-12-04, as the brassard, `brassard.py`): a strap generates badly. The strap is a
flat ribbon laid on what the body wears (an outfit's chest and the body's own neck): round the back of the neck it
comes down onto the root of the neck from above and behind, and in front it runs straight, as seen from the front,
from each side of the neck to the clip, flat across and pushed out wherever what is worn comes through it. Under
the clip hangs a card holder, a flat plate that rests on the chest's most forward points,
and on its card a badge that names the shared logo material (`logo.py`): SR_NWN sets the logo on the wearer.

A neck part carries the body's own neck as well (docs/armorkit/plan.md, neck-slot rules), so the neck never
disappears: both are drawn from one tint texture named like the model, the neck's skin in one quarter of it
(`headgear.beside_neck`). The neck is rigid on the part, as the body's own; the lanyard is a skin bound whole to the
torso (`BONE`), as the plan has a piece that wraps the torso, and is shipped as an ASCII model, as a robe is: the
command-line compiler refuses a skin mesh, and the client compiles it itself.
Clipping is expected on the neck slot; only what holds the piece on, the strap round the neck, is kept out of
what is worn under it.
"""
import json
import shutil
from pathlib import Path

import numpy as np

from . import bodyskin, export, headgear, logo, measure, registry, seams, texture
from .registry import require

WIDTH = 0.018  # metres across the strap
THICK = 0.0015  # metres through it
CLEARANCE = 0.002  # metres the strap's underside lies off what is worn under it
RING = 40  # the strap's sections round the back of the neck
SIDE = np.radians(55)  # where each strand leaves the neck, from straight ahead
DOWN = np.radians(65)  # round the neck the strap is laid from above and behind, at this angle down from level: at 40 it
# came down on the shirt's shoulders 3 to 5 cm out from the neck
ROOT = 0.3  # times the neck's radius below the neck's plane the ring's rays are aimed, so they meet the neck at its root
RUN = 28  # sections down each strand from the neck to the clip
SMOOTH = 6  # times the strap's middle line is evened after it is laid (four times as many for its normals)
CARD = (0.056, 0.086, 0.004)  # metres: the card holder's width, height and depth
CARD_TOP = 0.4  # of the height from the neck's plane down to the waist's: where the card holder's top hangs
CLIP = (0.014, 0.022, 0.006)  # metres: the clip's width, height and depth, between the strands and the card
SLOPES = np.radians(np.arange(-30, 31, 2))  # the tilts a card is tried at, forward and back
TILTS = np.radians(np.arange(-8, 9, 2))  # and to either side
REST = 0.002  # metres the card's back stands off the chest's most forward point under it
BADGE = 0.044  # metres a side of the logo on the card
BADGE_DOWN = 0.006  # metres from the card's top to the logo's
PROUD = 0.0008  # metres the logo stands off the card
LOST = 2.0  # times the neck's radius: a ring's ray that lands farther than this from where it was aimed met nothing of the
# neck's root (`mended`); one that does lands within 1.2 of it on all twenty bodies, a lost one 5 and more
INSIDE = 0.002  # metres what is worn may come through the strap round the neck (`gates`)
PUSH = 0.001  # metres a section the surface comes through is moved out at a time
PUSHES = 20
UNEVEN = 0.003  # metres: two sections side by side round the neck pushed out by more than this apart are eased together (`shared`)
SPAN = 5  # sections either way a dip in what the strap was pushed out is filled over
BESIDE = 6  # sections down each strand, past where it leaves the neck, eased with those round it
EASINGS = 5  # times at most the strap is pushed clear and eased
FALL = 0.0015  # metres a section less from one to the next, where what is eased round the neck comes down onto the strands
STEPS = 0.005  # metres two neighbours round the neck may stand apart in what they were pushed out (`gates`)
TEXELS = 128
BUDGET = 8000  # as every accessory (user decision 2026-11-25)
BONE = 'torso_g'  # what the lanyard is bound to: rigid on the neck part it turned with the neck, and standing and idle the card
# 19 cm below sank into the shirt; it showed only with the head thrown back (client, pmh0, 2026-12-04)


def _unit(vectors):
    vectors = np.asarray(vectors, float)
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-12)


def hits(origins, directions, vertices, faces, chunk=64):
    """(distance, normal) where each ray first meets the surface, the normal turned against the ray; NaN where it
    meets nothing. Rays start outside what is worn and go in, so the first surface met is the outermost."""
    origins, directions = np.asarray(origins, float).reshape(-1, 3), _unit(np.asarray(directions, float).reshape(-1, 3))
    corners = np.asarray(vertices, float)[np.asarray(faces, int)]
    a, e1, e2 = corners[:, 0], corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
    normal = _unit(np.cross(e1, e2))
    near, facing = np.full(len(origins), np.nan), np.full((len(origins), 3), np.nan)
    for start in range(0, len(origins), chunk):
        o, d = origins[start:start + chunk, None], directions[start:start + chunk, None]
        p = np.cross(d, e2[None])
        det = (e1[None] * p).sum(-1)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        s = o - a[None]
        u = (s * p).sum(-1) * inv
        q = np.cross(s, e1[None])
        v = (d * q).sum(-1) * inv
        t = (e2[None] * q).sum(-1) * inv
        good = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
        t = np.where(good, t, np.inf)
        first = t.argmin(axis=1)
        found = np.isfinite(t[np.arange(len(t)), first])
        rows = np.arange(start, start + len(t))
        near[rows[found]] = t[found, first[found]]
        n = normal[first[found]]
        n = np.where(((n * directions[rows[found]]).sum(-1) > 0)[:, None], -n, n)
        facing[rows[found]] = n
    return near, facing


def laid(points, directions, vertices, faces, reach=0.4):
    """(points on the surface, its normals): each point moved along its direction, from `reach` metres back, onto the
    first surface met. A point whose ray meets nothing keeps its place, with its direction reversed as the normal."""
    points, directions = np.asarray(points, float), _unit(directions)
    origins = points - reach * directions
    distance, normal = hits(origins, directions, vertices, faces)
    found = np.isfinite(distance)
    at = np.where(found[:, None], origins + np.nan_to_num(distance)[:, None] * directions, points)
    return at, np.where(found[:, None], normal, -directions)


def evened(points, rounds=SMOOTH, keep=()):
    """A line of points evened by averaging each with its neighbours, `rounds` times; its ends and `keep` stay."""
    points = np.array(points, float)
    fixed = np.zeros(len(points), bool)
    fixed[[0, -1]] = True
    fixed[list(keep)] = True
    for _ in range(rounds):
        middle = (points[:-2] + 2 * points[1:-1] + points[2:]) / 4
        points[1:-1] = np.where(fixed[1:-1, None], points[1:-1], middle)
    return points


def frame(bones, neck):
    """(neck point, its unit up, the neck's radius at its plane, waist point): where the strap is laid from."""
    point, up = (np.asarray(value, float) for value in seams.plane(bones, 'neck', 'c'))
    waist = np.asarray(seams.plane(bones, 'waist', 'c')[0], float)
    # read in from outside in 16 directions level with the plane: the neck's vertices near it are too few on a coarse neck
    angle = np.arange(16) * np.pi / 8
    ways = np.stack([np.cos(angle), np.sin(angle), np.zeros(16)], axis=1)
    ways = _unit(ways - np.outer(ways @ up, up))
    distance, _ = hits(point + 0.5 * ways, -ways, *neck)
    require(np.isfinite(distance).sum() >= 8, 'The neck does not stand round its plane: its radius cannot be read')
    return point, up, float(np.nanmedian(0.5 - distance)), waist


def card_place(vertices, faces, centre_x, top_z, size=CARD, rest=REST):
    """(corner, right, up, out, gap) of the card holder's back face: its top-left corner seen from the front, the unit
    ways to the viewer's right and up the card, out of the chest, and the card's mean gap over the chest under it. The card hangs with its top at `top_z` on
    `centre_x`, tried at every tilt in `SLOPES` and `TILTS`; the one that stands least off the chest under it,
    resting on its most forward point, is kept. A card over nothing of the chest is refused."""
    width, height, _ = size
    columns = centre_x - np.linspace(-width / 2, width / 2, 9)  # to the viewer's right is -x
    rows = top_z - np.linspace(0.0, height, 13)
    x, z = np.meshgrid(columns, rows)
    origins = np.stack([x.ravel(), np.full(x.size, 2.0), z.ravel()], axis=1)
    distance, _ = hits(origins, np.tile([0.0, -1.0, 0.0], (len(origins), 1)), vertices, faces)
    front = 2.0 - distance
    require(np.isfinite(front).sum() >= len(front) // 2, 'The card holder hangs over nothing of the chest')
    sx, sz = x.ravel() - centre_x, z.ravel() - top_z
    best = None
    for slope in SLOPES:
        for tilt in TILTS:
            plane = np.tan(slope) * sz + np.tan(tilt) * sx  # the card's y, less its own, at each sample
            base = np.nanmax(front - plane) + rest
            gap = np.nanmean(base + plane - front)
            if best is None or gap < best[0] - 1e-9:
                best = (gap, slope, tilt, base)
    _, slope, tilt, base = best
    up = _unit(np.array([0.0, np.tan(slope), 1.0]))  # the card's y grows with z by tan(slope): a negative slope leans its top back
    right = _unit(np.array([-1.0, -np.tan(tilt), 0.0]))
    out = _unit(np.cross(up, right) * -1.0)
    out = out if out[1] > 0 else -out
    corner = np.array([centre_x, base, top_z]) - right * width / 2
    return corner, right, up, out, float(best[0])


def box(corner, right, up, out, size, front_uv, side_uv):
    """(vertices, faces, uvs, normals) of a flat box from its back face's top-left `corner` seen from the front: `size` =
    (width, height, depth) along `right`, down `up` and along `out`. Its front face is mapped over `front_uv` = (u0, v0,
    u1, v1) the right way round, every other face to `side_uv`. Each face has its own corners, so its edges stay sharp."""
    width, height, depth = size
    corner, right, up, out = (np.asarray(value, float) for value in (corner, right, up, out))
    at = lambda i, j, k: corner + i * width * right - j * height * up + k * depth * out
    sides = [  # four corners each, counter-clockwise seen from outside
        ((0, 1, 1), (1, 1, 1), (1, 0, 1), (0, 0, 1)),  # front: bottom-left, bottom-right, top-right, top-left
        ((1, 1, 0), (0, 1, 0), (0, 0, 0), (1, 0, 0)),  # back
        ((0, 0, 0), (0, 0, 1), (1, 0, 1), (1, 0, 0)),  # top
        ((0, 1, 1), (0, 1, 0), (1, 1, 0), (1, 1, 1)),  # bottom
        ((0, 1, 0), (0, 1, 1), (0, 0, 1), (0, 0, 0)),  # left
        ((1, 1, 1), (1, 1, 0), (1, 0, 0), (1, 0, 1)),  # right
    ]
    v, f, uv, n = [], [], [], []
    for index, quad in enumerate(sides):
        start = len(v)
        points = [at(i, j, k) for i, j, k in quad]
        normal = _unit(np.cross(points[1] - points[0], points[2] - points[0]))
        u0, v0, u1, v1 = front_uv if index == 0 else side_uv
        v += points
        uv += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        n += [normal] * 4
        f += [(start, start + 1, start + 2), (start, start + 2, start + 3)]
    return np.array(v), np.array(f), np.array(uv, float), np.array(n)


def mended(ring, aim, radius):
    """(the ring with its lost points put back, how many were lost). A ray aimed at the root of the neck may pass between a
    collar and the neck and come down inside the shirt, 30 cm on: the point is then no place on the neck's root. Where it
    was the ring's last, a whole strand ran from there up to the clip and hung below the card (the office worker's Dwarf
    females, 2026-12-22). A lost point stands off its aim as its neighbours round the ring do."""
    off = np.asarray(ring, float) - aim
    lost = np.linalg.norm(off, axis=1) > LOST * radius
    if not lost.any():
        return ring, 0
    require(lost.sum() <= len(lost) // 2, f'{int(lost.sum())} of the {len(lost)} rays round the neck miss its root: the strap has nothing to lie on')
    at = np.arange(len(off))
    return aim + np.stack([np.interp(at, at[~lost], off[~lost, k]) for k in range(3)], axis=1), int(lost.sum())


def strap_line(bones, worn, neck, clip_top):
    """(middle line, its normals, index of each strand's end at the neck): the strap's middle line from the
    clip up the viewer's left strand, round the back of the neck and down the other strand to the clip, laid on
    `worn` ((vertices, faces) of what is worn and the neck together). The normals are the ways it was laid from,
    evened along the line, not the surface's own."""
    point, up, radius, _ = frame(bones, neck)
    forward = _unit(np.array([0.0, 1.0, 0.0]) - up * up[1])
    left = np.cross(up, forward)
    # round the back of the neck: rays from above and behind each direction, aimed at the neck's root
    angles = np.linspace(SIDE, 2 * np.pi - SIDE, RING)
    radial = np.cos(angles)[:, None] * forward + np.sin(angles)[:, None] * left
    toward = _unit(-np.cos(DOWN) * radial - np.sin(DOWN) * up)
    aim = point - ROOT * radius * up + radius * radial  # where a ray would meet a neck as wide at its root as at its plane
    ring, _ = mended(laid(aim, toward, *worn)[0], aim, radius)
    # each strand: straight in a front view from where the ring leaves the neck to the clip, laid from the front
    strands = []
    for end in (ring[0], ring[-1]):
        share = np.linspace(0.0, 1.0, RUN)[1:, None]
        line = end + share * (clip_top - end)
        strands.append(laid(line, np.tile(-forward, (len(line), 1)), *worn)[0])
    middle = np.concatenate([strands[0][::-1], ring, strands[1]])  # from the clip up the first strand, round and down
    ends = (len(strands[0]), len(strands[0]) + RING - 1)
    # the strap faces where it was laid from: the surface's own normals turn every way in a shirt's collar folds (one
    # laid again along them came down 25 cm away), so the way each ray came is the normal, evened over the line
    normals = _unit(evened(np.concatenate([np.tile(forward, (len(strands[0]), 1)), -toward, np.tile(forward, (len(strands[1]), 1))]), rounds=4 * SMOOTH))
    return evened(middle, keep=ends), normals, ends


def ribbon(middle, normals, width=WIDTH, thick=THICK, clearance=CLEARANCE):
    """The strap's sections along its middle line, four corners each (under-left, under-right, top-right, top-left):
    flat across, square to `normals` (the ways the line was laid from, `strap_line`), `clearance` off it and `thick` deep.
    Each edge laid on the surface on its own threw long faces wherever one edge's ray met another surface."""
    along = np.gradient(middle, axis=0)
    across = _unit(np.cross(along, normals))
    under = middle + clearance * normals
    a, b = under - width / 2 * across, under + width / 2 * across
    return np.stack([a, b, b + thick * normals, a + thick * normals], axis=1)


def band(corners):
    """(vertices, faces, uvs, normals) of a strap from its sections' four corners: top, underside and both edges, each
    with its own vertices so that the edges stay sharp, wound to face out."""
    count = len(corners)
    length = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(corners.mean(axis=1), axis=0), axis=1))])
    u = length / max(length[-1], 1e-9)
    v, f, uv = [], [], []
    rows = {(3, 2): (0.06, 0.44), (1, 0): (0.06, 0.44), (0, 3): (0.02, 0.04), (2, 1): (0.02, 0.04)}  # texture rows of each face
    for (i, j), (r0, r1) in rows.items():
        start = len(v)
        for k in range(count):
            v += [corners[k, i], corners[k, j]]
            uv += [(u[k] * 0.5, r0), (u[k] * 0.5, r1)]
        for k in range(count - 1):
            p, q, r, s = start + 2 * k, start + 2 * k + 1, start + 2 * k + 2, start + 2 * k + 3
            f += [(p, r, s), (p, s, q)]
    v, f = np.array(v), np.array(f)
    centre_line = np.repeat(corners.mean(axis=1), 2, axis=0)
    middle = np.tile(centre_line, (4, 1))
    normal = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    flip = (normal * (v[f].mean(axis=1) - middle[f[:, 0]])).sum(axis=1) < 0
    f[flip] = f[flip][:, [0, 2, 1]]
    return v, f, np.array(uv), own_normals(v, f)


def own_normals(vertices, faces):
    """A unit normal per vertex from its own faces alone, area-weighted: vertices at one place that belong to faces
    of different sides keep their side's normal, so a band's or a box's edges stay sharp."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    of_face = np.cross(vertices[faces[:, 1]] - vertices[faces[:, 0]], vertices[faces[:, 2]] - vertices[faces[:, 0]])
    total = np.zeros((len(vertices), 3))
    for corner in range(3):
        np.add.at(total, faces[:, corner], of_face)
    return _unit(total)


def through(points, worn, normals=None):
    """How far each point lies inside what is worn under it, metres; 0 outside. Inside is told by the winding number of
    each closed surface, and the depth read from the point along `normals` (out of the surface) to where it leaves it."""
    points = np.asarray(points, float)
    inside = np.zeros(len(points), bool)
    for v, f in worn:
        inside |= measure.winding(points, v, f) > 0.5
    depth = np.zeros(len(points))
    if inside.any():
        ways = np.tile([0.0, 0.0, 1.0], (len(points), 1)) if normals is None else _unit(normals)
        for v, f in worn:  # from the point out: the first surface met is where it leaves what it is in
            distance, _ = hits(points[inside], ways[inside], v, f)
            depth[inside] = np.maximum(depth[inside], np.nan_to_num(distance))
    return np.clip(depth, 0.0, None)


def pushed(corners, worn, step=PUSH, rounds=PUSHES):
    """(corners, most): the strap's sections moved out, each as one, while what is worn comes through any corner of
    it; `most` is how far the surface still comes through after the last round."""
    corners = np.array(corners, float)
    out = _unit(corners[:, 2] + corners[:, 3] - corners[:, 0] - corners[:, 1])
    for _ in range(rounds):
        depth = through(corners.reshape(-1, 3), worn, np.repeat(out, 4, axis=0)).reshape(-1, 4).max(axis=1)
        if not (depth > 0).any():
            return corners, 0.0
        corners += ((depth > 0) * np.maximum(depth, step))[:, None, None] * out[:, None, :]
    return corners, float(through(corners.reshape(-1, 3), worn, np.repeat(out, 4, axis=0)).max())


def shared(amounts, span=SPAN, rounds=40):
    """How far each section is pushed out when its neighbours are pushed with it: a dip narrower than twice `span`
    sections is filled and the whole eased, none left below its own amount. Each pushed out alone, a section laid down
    between a shirt's collar and the neck stayed there, the next one was lifted 1 cm over the collar, and the strap ran
    round the back of the collar in zigzags, the shirt showing white between them (user, 2026-12-22: "the collar also
    leaves a little gap where it connects to the shirt"; every male office worker, Fit and Large)."""
    amounts = np.asarray(amounts, float)
    over = lambda values, i: values[max(0, i - span):i + span + 1]
    raised = np.array([over(amounts, i).max() for i in range(len(amounts))])
    least = np.array([over(raised, i).min() for i in range(len(amounts))])
    result = least
    for _ in range(rounds):
        padded = np.pad(result, 1, 'edge')
        result = np.maximum((padded[:-2] + 2 * padded[1:-1] + padded[2:]) / 4, least)
    return result


def eased(corners, laid_at, ends):
    """(the strap's sections `pushed` out from where they were `laid_at`, those round the neck pushed as `shared`; the
    greatest step between two neighbours of them, or to the next section down a strand, before, and after). A strap that
    lies even already is left alone. The strands come down from it by `FALL` a section: ended where the easing ends, it
    left a step of up to 6 mm under the collar in front (the Large Troll male, 2026-12-23)."""
    out = _unit(laid_at[:, 2] + laid_at[:, 3] - laid_at[:, 0] - laid_at[:, 1])
    amounts = ((corners - laid_at).mean(axis=1) * out).sum(axis=1)
    part = slice(max(0, ends[0] - BESIDE), ends[1] + BESIDE + 1)
    read = slice(max(0, part.start - 1), part.stop + 1)
    before = float(np.abs(np.diff(amounts[read])).max())
    if before <= UNEVEN:
        return corners, before, before
    amounts[part] = shared(amounts[part])
    at = np.arange(len(amounts))
    beyond = [k for k in (part.start - 1, part.stop) if 0 <= k < len(amounts)]
    # down from the eased part both ways, and up into it to a section beside it that itself stands higher
    slope = lambda ids: (amounts[ids][:, None] - FALL * np.abs(at[ids][:, None] - at)).max(axis=0, initial=0.0)
    amounts = np.maximum(amounts, np.maximum(slope(at[part]), slope(np.array(beyond, int))))
    return laid_at + amounts[:, None, None] * out[:, None], before, float(np.abs(np.diff(amounts[read])).max())


def build(bones, chest, neck):
    """({'strap', 'clip', 'card', 'badge'}: (vertices, faces, uvs, normals) in body space, facing ((out, up) of the badge,
    for `logo.reads_right`), measures): one body's lanyard over `chest` and its `neck`, each (vertices, faces)."""
    point, up, radius, waist = frame(bones, neck)
    worn = (np.concatenate([chest[0], neck[0]]), np.concatenate([np.asarray(chest[1], int), np.asarray(neck[1], int) + len(chest[0])]))
    top = point[2] - CARD_TOP * (point[2] - waist[2])
    corner, right, card_up, out, standoff = card_place(*chest, point[0], top)
    card_top_middle = corner + right * CARD[0] / 2 + out * CARD[2] / 2
    clip_corner = card_top_middle - right * CLIP[0] / 2 + card_up * CLIP[1] * 0.85 - out * CLIP[2] / 2
    clip_top = card_top_middle + card_up * CLIP[1] * 0.85 + out * (CLIP[2] / 2)
    middle, normals, ends = strap_line(bones, worn, neck, clip_top)
    flat = ribbon(middle, normals)
    held = slice(ends[0], ends[1] + 1)  # what holds the piece on: round the neck
    corners = flat
    for _ in range(EASINGS):
        corners, _ = pushed(corners, [chest, neck])  # an evened line cuts into the surface where it bulges
        corners, _, step = eased(corners, flat, ends)
        round_neck = corners[held]
        out_of = np.repeat(_unit(round_neck[:, 2] + round_neck[:, 3] - round_neck[:, 0] - round_neck[:, 1]), 4, axis=0)
        still = float(through(round_neck.reshape(-1, 3), [chest, neck], out_of).max())
        if still == 0:
            break  # else a section lifted with its neighbours came up into the collar's own wall (pme2): out again
    strap = band(corners)
    card = box(corner, right, card_up, out, CARD, (0.5, 0.5, 1.0, 1.0), (0.5, 0.5, 0.52, 0.52))
    clip = box(clip_corner, right, card_up, out, CLIP, (0.75, 0.0, 1.0, 0.25), (0.75, 0.0, 1.0, 0.25))
    # the logo: square, on the card's face near its top, u to the viewer's right and v up
    face = corner + out * (CARD[2] + PROUD)
    left_top = face + right * (CARD[0] - BADGE) / 2 - card_up * BADGE_DOWN
    grid = np.linspace(0.0, 1.0, 3)
    bv = np.array([left_top + i * BADGE * right - (1 - j) * BADGE * card_up for j in grid for i in grid])
    buv = np.array([(i, j) for j in grid for i in grid])
    bf = []
    for j in range(2):
        for i in range(2):
            a, b, c, d = j * 3 + i, j * 3 + i + 1, (j + 1) * 3 + i, (j + 1) * 3 + i + 1
            bf += [(a, b, d), (a, d, c)]
    bf = np.array(bf)
    if (np.cross(bv[bf[:, 1]] - bv[bf[:, 0]], bv[bf[:, 2]] - bv[bf[:, 0]]) @ out).sum() < 0:
        bf = bf[:, [0, 2, 1]]
    badge = (bv, bf, buv, np.tile(out, (len(bv), 1)))
    below = float((-(strap[0] - corner) @ card_up).max()) - CARD[1]  # metres the strap hangs below the card's lower edge
    measures = {'strapBelowCard': round(below, 4), 'cardStandoff': round(standoff, 4), 'cardTop': round(float(point[2] - top), 4), 'strapThrough': round(still, 4), 'strapStep': round(step, 4),
                'neckRadius': round(radius, 4)}
    return {'strap': strap, 'clip': clip, 'card': card, 'badge': badge}, (out, card_up), measures


def tint(size=TEXELS):
    """(shades, layers) of the lanyard's tint texture: the strap's woven cloth in the top half's left (stitched along
    both edges), the card holder's plate in the bottom half's right (a light card in a darker frame, with a photo and
    lines of print below where the logo sits), and the clip's metal in the top right corner."""
    rows = (np.arange(size)[:, None] + 0.5) / size  # v, 0 first
    columns = (np.arange(size)[None, :] + 0.5) / size
    shade = np.full((size, size), 150.0)
    layers = np.full((size, size), export.LAYERS['cloth1'])
    strap = (columns < 0.5) & (rows < 0.5)
    weave = 160 + 12 * np.sin(rows * size * np.pi / 1.5)
    edge = strap & ((np.abs(rows - 0.09) < 0.012) | (np.abs(rows - 0.41) < 0.012))
    shade = np.where(strap, np.where(edge, 205, weave), shade)
    card = (columns >= 0.5) & (rows >= 0.5)
    cu, cv = (columns - 0.5) * 2, (rows - 0.5) * 2  # within the card's face: u to the viewer's right, v up
    frame_band = (cu < 0.07) | (cu > 0.93) | (cv < 0.05) | (cv > 0.95)
    photo = (cu > 0.12) & (cu < 0.42) & (cv > 0.1) & (cv < 0.36)
    lines = (cu > 0.5) & (cu < 0.88) & (((cv > 0.3) & (cv < 0.33)) | ((cv > 0.23) & (cv < 0.26)) | ((cv > 0.16) & (cv < 0.19)))
    card_shade = np.where(frame_band, 70, np.where(photo, 120, np.where(lines, 60, 228)))
    shade = np.where(card, card_shade, shade)
    layers = np.where(card, export.LAYERS['leather1'], layers)
    clip = (columns >= 0.75) & (rows < 0.25)
    shade = np.where(clip, 170 + 30 * np.sin(columns * 12), shade)
    layers = np.where(clip, export.LAYERS['metal2'], layers)
    return np.clip(np.round(shade), 30, 240).astype(int), layers


def model_text(name, neck, piece, badge):
    """The ASCII model of the lanyard's neck part: the body's neck, rigid on the part's tint texture, and the lanyard as a
    skin bound whole to `BONE` on the same texture, with the badge, a skin too, on the logo material, the one transparent node."""
    def node(label, bitmap, mesh, extra=(), skin=False):
        v, f, uv, n = mesh
        lines = [f'node {"skin" if skin else "trimesh"} {label}', f'  parent {name}', '  ambient 1 1 1', '  diffuse 1 1 1', '  specular 0 0 0', '  shininess 1',
                 f'  bitmap {bitmap}', *extra, '  render 1', '  shadow 0', f'  verts {len(v)}']
        lines += [f'    {x:.6f} {y:.6f} {z:.6f}' for x, y, z in np.asarray(v).tolist()]
        lines += [f'  tverts {len(uv)}'] + [f'    {a:.6f} {b:.6f} 0' for a, b in np.asarray(uv).tolist()]
        lines += [f'  normals {len(n)}'] + [f'    {x:.6f} {y:.6f} {z:.6f}' for x, y, z in np.asarray(n).tolist()]
        lines += [f'  faces {len(f)}'] + [f'    {a} {b} {c} 1 {a} {b} {c} 1' for a, b, c in np.asarray(f).tolist()]
        if skin:
            lines += [f'  weights {len(v)}'] + [f'    {BONE} 1.0000'] * len(v)
        return lines + ['endnode']
    require(len(name) <= 16 and name == name.lower(), 'A model name is a lowercase resref: ' + name)
    lines = ['#MAXMODEL ASCII', f'newmodel {name}', 'classification CHARACTER', f'setsupermodel {name} NULL', 'setanimationscale 1',
             f'beginmodelgeom {name}', f'node dummy {name}', '  parent NULL', 'endnode']
    lines += node(name + 'g', name, neck) + node(name + 'h', name, piece, skin=True)
    lines += node(name + 'b', logo.STRIP, badge, (f'  materialname {logo.MATERIAL}', *logo.BADGE_LINES), skin=True)
    return '\n'.join(lines + [f'endmodelgeom {name}', f'donemodel {name}']) + '\n'


def joined(*meshes):
    """One mesh of several (vertices, faces, uvs, normals)."""
    offsets = np.cumsum([0] + [len(mesh[0]) for mesh in meshes])
    return (np.concatenate([m[0] for m in meshes]), np.concatenate([np.asarray(m[1], int) + o for m, o in zip(meshes, offsets)]),
            np.concatenate([m[2] for m in meshes]), np.concatenate([m[3] for m in meshes]))


def write(ascii_dir, written, body_pack, body_textures, body, number, bones, chest, neck):
    """The lanyard of `body` laid on `chest` ((vertices, faces), body space: the body's own, or what is worn) round
    `neck`, written as the neck part `number` into `ascii_dir` (model and tint) and `written` (tint, maps, the logo's
    material): (name, triangles, failures, measures, texels a side). The model is not yet in `written`."""
    made, (out, up), measures = build(bones, chest, neck)
    piece = joined(made['strap'], made['clip'], made['card'])
    neck_skin = bodyskin.body_part(body_pack, body_textures, body, 'neck', bones)
    shades, layers = tint()
    flat = {'rgb': np.zeros((TEXELS, TEXELS)), 'relief': np.full((TEXELS, TEXELS, 3), (0.5, 0.5, 1.0)), 'uv': piece[2]}
    piece_uv, neck_uv, tinted, relief, rough = headgear.beside_neck(flat, (shades, layers), neck_skin)
    name = registry.model_name(body, 'neck', number)
    neck_bone = np.asarray(bones['neck_g'], float)
    require(np.linalg.det(neck_bone[:3, :3]) > 0, name + ': a mirrored bone would turn the part inside out')
    to_part = lambda v, n: (export.to_bone(v, neck_bone), export.to_bone(n, neck_bone, direction=True))
    logo.write(written)
    neck_v, neck_n = to_part(neck_skin['v'], neck_skin['n'])
    piece_v, piece_n = to_part(piece[0], piece[3])
    badge_v, badge_n = to_part(made['badge'][0], made['badge'][3])
    text = model_text(name, (neck_v, neck_skin['f'], neck_uv, neck_n), (piece_v, piece[1], piece_uv, piece_n),
                      (badge_v, made['badge'][1], made['badge'][2], badge_n))
    (ascii_dir / (name + '.mdl')).write_text(text, encoding='cp1252', newline='\n')
    (ascii_dir / (name + '.plt')).write_bytes(export.tint(*tinted))
    shutil.copyfile(ascii_dir / (name + '.plt'), written / (name + '.plt'))
    texture.write_relief(written, name, relief, rough=rough)
    failures = []
    triangles = int(len(piece[1]) + len(made['badge'][1]))
    if measures['strapThrough'] > INSIDE:
        failures.append(f'what is worn comes {measures["strapThrough"] * 100:.1f} cm through the strap round the neck')
    if measures['strapStep'] > STEPS:
        failures.append(f'the strap steps {measures["strapStep"] * 1000:.0f} mm from one section to the next round the neck')
    if measures['strapBelowCard'] > 0:
        failures.append(f'the strap hangs {measures["strapBelowCard"] * 100:.1f} cm below the card')
    failures += [f'the badge: {reason}' for reason in logo.reads_right(*made['badge'][:3], out, up)]
    failures += logo.node_failures(text, name + 'b', logo.MATERIAL, logo.STRIP)
    if triangles > BUDGET:
        failures.append(f'{triangles} triangles, over the budget of {BUDGET}')
    return name, triangles, failures, measures, int(len(tinted[0]))


def model_failures(path, body_pack):
    """The model tool's own check of a written lanyard: a skin's bones and weights the game cannot bind. Every badge
    names its material with no render hint, as the brassard's and the prints' do, which the client draws."""
    from . import robe
    name = Path(path).stem
    return [reason for reason in robe.model_failures(path, supermodels=Path(body_pack)) if not reason.startswith(f'renderhint_consistency ({name}b)')]


def run(output, body_pack, body_textures, number, *, body='pmh0', outfit=None, packs=()):
    """Build the lanyard for `body` over `outfit` = (pack folder, number), write and gate it: the record, also written
    as `<output>/bake.json`. Without `outfit` it lies on the body's own chest. The model ships as the ASCII it is
    written as (a skin the command-line compiler refuses), checked by the pinned model tool against the body pack."""
    require(outfit is None or Path(outfit[0]).is_dir(), f'{outfit and outfit[0]} is no pack folder to fit over')
    bones, skin = measure.body(body_pack, body)
    require('neck' in skin and 'chest' in skin, f'{body_pack} holds no neck or chest part of {body}')
    chest = skin['chest']
    if outfit is not None:
        path = Path(outfit[0]) / (registry.model_name(body, 'chest', outfit[1]) + '.mdl')
        require(path.is_file(), f'{path} is no chest to fit over')
        chest = measure.mesh(path.read_bytes(), path.stem, bones[seams.BONES['chest']])
    ascii_dir, written = Path(output) / 'ascii', Path(output) / 'resources'
    for folder in (ascii_dir, written):
        folder.mkdir(parents=True, exist_ok=True)
    name, triangles, failures, measures, texels = write(ascii_dir, written, body_pack, body_textures, body, number, bones, chest, skin['neck'])
    failures += [f'{pack} holds a model of that name' for pack in packs if (Path(pack) / (name + '.mdl')).exists()]
    record = {'model': 'badge-lanyard', 'body': body, 'tier': 1, 'number': number, 'models': {'neck': name},
              'drawn': True,  # from no brief: a publication asks for none (`publish.survey`)
              'logo': logo.record(),
              'over': None if outfit is None else {'pack': Path(outfit[0]).name, 'number': outfit[1]},
              'gates': {'passed': not failures, 'failures': [f'{name}: {reason}' for reason in failures], 'triangles': triangles,
                        'texels': texels, 'fit': measures}}
    # shipped as the ASCII model it was built as: the command-line compiler refuses a skin mesh (`robe.fixture_record`)
    shutil.copyfile(ascii_dir / (name + '.mdl'), written / (name + '.mdl'))
    record.update({'compiled': 0, 'ascii': ['neck']})
    record['gates']['failures'] += [f'{name}: {reason}' for reason in model_failures(ascii_dir / (name + '.mdl'), body_pack)]
    record['gates']['passed'] = not record['gates']['failures']
    (Path(output) / 'bake.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8', newline='\n')
    return record
