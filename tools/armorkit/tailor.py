"""Clothes cut from the body itself: a garment is the body's own parts stood off their skin, closed at its openings,
and its details drawn into its textures (pilot: the street vendor's work shirt, 4020; user, 2026-12-05).

A generated outfit is made in a pose of its own, then fitted, cut on the joint planes, its ends brought to the seam
contract and carried to the other bodies. A garment that follows the body has none of that to do. Each body's parts
already meet their neighbours at the joints, and the contract measures its envelopes from the body's own rings, so
the body's part pushed out along its smoothed normals (`LOOSE`) is a garment part in that body's slot, already in the
bind pose, on the body's own bone, with its ends near the envelope. What is left is small:

* each end is brought exactly to the contract within `BLEND` of its joint plane (`shaped`): an over end
  `MARGIN` outside the envelope, an under end `MARGIN` inside it, one slope from the garment to the envelope (no
  shelves);
* each opening is closed as the contract has it (`dome`): an over end by a shallow dome on past its plane into the
  part under it, an under end rounded in toward its axis inside the part over it, and the neck by a collar that
  turns in onto the body's own chest rim, under the body's neck;
* a sleeve that ends above the elbow is cut on a plane (`clipped`), its hem turned in onto the arm, and the arm below
  is the body's own skin, as `bodyskin.worn` lays a short sleeve's out;
* an under end that stands out of the part over it is drawn back under it (`tucked`).

The details that would cost faces (placket, buttons, pocket, seams, stitching, hems, cuff, wear) are painted into the
tint texture and the normal map from a field read on the garment's surface in body space (`paint`), as the repository's
authoring default has it for shallow detail. A garment whose silhouette leaves the body (a coat's skirt, a hood, a plate)
is no shell of the body; it stays with generation.
"""
import json
import shutil
from pathlib import Path

import numpy as np

from tools.robes import mesh_ops

from . import bake, bodyskin, export, lanyard, measure, registry, seams, split, texture
from .registry import require

TIER = 1  # every end of the pilot is cloth (`seams.TIER_OFFSETS`)
LOOSE = {'chest': 0.014, 'bicep': 0.009}  # metres a part stands off the body along its smoothed normals: the sleeve inside the torso
GAP = {'chest': 0.008, 'bicep': 0.004}  # metres cloth stands off the body at the least, where it is drawn over a hollow
SLEEVE_LOOSE = (0.003, 0.012)  # metres a sleeve stands off the arm at the shoulder and at its hem: it opens as it falls (more read as puffed, 2026-12-05)
SHOULDER_LOOSE = 0.006  # metres the chest stands off the body where it runs into the sleeve: looser, the shoulders puffed
HANG = 0.3  # metres cloth draws in for each metre it falls below what holds it out (the chest, the shoulder blades)
FOLDS = ((0.004, 15, 0.07), (0.003, 7, 0.30))  # (metres out, folds round the waist, metres up from it they fade over):
# the gathers over the waistband, and broad folds falling from the chest
GATHER = 0.07  # metres above the waist the shirt is drawn in to its waistband over
BRIDGE = 30  # rounds the body is evened before cloth is kept `GAP` off it: cloth does not show a nipple or a rib
CLEAR = 0.003  # metres cloth stands off the body itself at the least, over what the evening took away
DRAPE = 40  # rounds the shell is evened over its neighbours: cloth lies across the hollows between muscles
SMOOTH = 6  # rounds the offset directions are evened over their neighbours: a crease's normals would fold the shell
PLATEAU = 0.012  # metres from a joint plane an end stands fully on its envelope, before it blends back over `BLEND`
DOME_MIDDLE = 0.7  # of the envelope's radius: a point of an over end nearer the axis than this is its dome's middle
DEEPER = 0.004  # metres an under end runs past the plane beyond the contract's overlap
BLEND = 0.06  # metres from a joint plane over which an end is brought to its envelope
MARGIN = 0.003  # metres an over end stands outside the envelope and an under end inside it: a coarse end's section, read between its rings, lies up to a millimetre nearer
SLEEVE = 0.45  # of the upper arm from the shoulder joint to the elbow: where a short sleeve's hem lies
CUFF = 0.032  # metres of the sleeve above its hem turned up as a cuff
CUFF_OUT = 0.0025  # metres the cuff stands over the sleeve
CUFF_EASE = 0.006  # metres the cuff's upper edge takes to stand out
COLLAR = (0.012, 0.021)  # metres the collar stands up from the neckline at the throat and at the nape: higher, it rode up to the jaw as the head bowed (2026-12-05)
COLLAR_OFF = 0.007  # metres its top stands off the neck
COLLAR_THICK = 0.003
NECK_ROOM = 0.011  # metres the neckline stands off the neck: room for the neck to turn in it
CAP_DEPTH = 0.5  # an under end's cap runs in this share of its rim's mean radius past its rim, `CAP_MOST` at most
CAP_MOST = 0.03
RINGS = 4  # rings of a cap
TUCK = 0.004  # metres an under end is drawn back inside the part over it
TUCK_ROUNDS = 12
GRAIN = 0.0021  # metres of surface a cloth texel spans at most (`texture.TEXEL` is the generated outfits')
SLOT_LIMIT = {'chest': 1024, 'bicep': 512}  # texels a side of a part's cloth: a sleeve shares its texture with the arm's skin
ROLES = ('shell', 'cuff', 'hem', 'dome', 'cap', 'collar', 'skin')
HEM_SHADE = 0.8  # the shade the shirt's hem turns under at, past the waist, against its cloth's
INSIDE_SHADE = 0.45  # what is seen only up a gap (domes, caps, a hem's underside) is drawn this much of its cloth's shade


def _unit(vectors):
    vectors = np.asarray(vectors, float)
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-12)


def smooth_ways(vertices, faces, normals, rounds=SMOOTH):
    """Per vertex the way it is pushed off the body: its normal, the same at every copy of its point, evened over the
    points beside it `rounds` times."""
    place = mesh_ops.weld_ids(vertices, split.WELD)
    count = int(place.max()) + 1
    way = np.zeros((count, 3))
    np.add.at(way, place, normals)
    way = _unit(way)
    pairs = place[np.asarray(faces, int)][:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    pairs = np.unique(np.sort(pairs[pairs[:, 0] != pairs[:, 1]], axis=1), axis=0)
    for _ in range(rounds):
        total = way.copy()
        np.add.at(total, pairs[:, 0], way[pairs[:, 1]])
        np.add.at(total, pairs[:, 1], way[pairs[:, 0]])
        way = _unit(total)
    return way[place]


def draped(shell, base, ways, faces, gap, rounds=DRAPE, rate=0.5):
    """The shell evened as cloth lies: each point drawn toward the middle of the points beside it `rounds` times, and
    never nearer the body than `gap` along its way off it (`base`, the body's points, and `ways`). A hollow between
    two muscles is bridged and a ridge kept clear, so the shirt shows the body's shape and not its anatomy. A point
    moves only along its way: slid along the surface, a sleeve's edge drew back up the arm and bared its hem."""
    place = mesh_ops.weld_ids(base, split.WELD)
    count = int(place.max()) + 1
    first = np.zeros(count, int)
    first[place[::-1]] = np.arange(len(place))[::-1]
    points, under, way = np.asarray(shell, float)[first].copy(), np.asarray(base, float)[first], _unit(np.asarray(ways, float)[first])
    pairs = place[np.asarray(faces, int)][:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    pairs = np.unique(np.sort(pairs[pairs[:, 0] != pairs[:, 1]], axis=1), axis=0)
    degree = np.bincount(pairs.ravel(), minlength=count).astype(float)

    def middles(of):
        total = np.zeros_like(of)
        np.add.at(total, pairs[:, 0], of[pairs[:, 1]])
        np.add.at(total, pairs[:, 1], of[pairs[:, 0]])
        return np.where(degree[:, None] > 0, total / np.maximum(degree, 1)[:, None], of)

    # the body as cloth feels it: evened (Taubin, so it does not shrink) until a nipple, a rib or a muscle's edge is gone
    felt = under.copy()
    for _ in range(BRIDGE):
        felt += 0.5 * (middles(felt) - felt)
        felt -= 0.53 * (middles(felt) - felt)
    for _ in range(rounds):
        points += rate * ((middles(points) - points) * way).sum(axis=1)[:, None] * way  # along its way only: an edge stays put
        off = np.minimum(((points - felt) * way).sum(axis=1) - gap, ((points - under) * way).sum(axis=1) - CLEAR)
        points -= np.minimum(off, 0.0)[:, None] * way
    return points[place]


def hung(points, centre, top, bottom, slope=HANG, columns=72, rows=48):
    """`points` (a torso's shell) with each point between the heights `top` and `bottom` pushed out to the cloth that
    hangs from above it: about the vertical line through `centre`, no point stands nearer the line than the farthest
    point above it in its direction, less `slope` for each metre between them. A shirt falls from the chest and the
    shoulder blades instead of following the body in at the waist."""
    points = np.array(points, float)
    rel = points - centre
    angle = np.arctan2(rel[:, 0], rel[:, 1]) % (2 * np.pi)
    radius, height = np.hypot(rel[:, 0], rel[:, 1]), points[:, 2]
    mine = (height <= top) & (height >= bottom)
    column = np.floor(angle / (2 * np.pi) * columns).astype(int) % columns
    row = np.clip(np.floor((top - height) / (top - bottom) * rows).astype(int), 0, rows - 1)
    reach = np.zeros((rows, columns))
    np.maximum.at(reach, (row[mine], column[mine]), radius[mine])
    step = (top - bottom) / rows
    for k in range(1, rows):
        reach[k] = np.maximum(reach[k], reach[k - 1] - slope * step)
    for _ in range(2):
        reach = (np.roll(reach, 1, axis=1) + 2 * reach + np.roll(reach, -1, axis=1)) / 4
    x = angle / (2 * np.pi) * columns - 0.5
    y = np.clip((top - height) / (top - bottom) * rows - 0.5, 0, rows - 1)
    c0, r0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fc, fr = x - c0, y - r0
    r1 = np.minimum(r0 + 1, rows - 1)
    read = lambda r, c: reach[r, c % columns]
    held = ((1 - fr) * ((1 - fc) * read(r0, c0) + fc * read(r0, c0 + 1)) + fr * ((1 - fc) * read(r1, c0) + fc * read(r1, c0 + 1)))
    fade = np.clip((top - height) / 0.04, 0.0, 1.0)  # from nothing at the top, so the shoulders are left as they are
    wanted = np.where(mine, np.maximum(radius, radius + fade * (held - radius)), radius)
    out = _unit(np.stack([rel[:, 0], rel[:, 1], np.zeros(len(rel))], axis=1))
    points += ((wanted - radius) * mine)[:, None] * out
    return points


def folded(points, centre, waist, folds=FOLDS, seed=3):
    """`points` with the cloth's folds pushed out round the vertical line through `centre`: per (amount, count, reach)
    of `folds`, `count` folds round the body, `amount` out at the most, fading over `reach` metres up from the
    waist's height `waist`. Their places wander a little, so no two lie evenly."""
    points = np.array(points, float)
    rel = points - centre
    angle = np.arctan2(rel[:, 0], rel[:, 1])
    up = points[:, 2] - waist
    out = _unit(np.stack([rel[:, 0], rel[:, 1], np.zeros(len(rel))], axis=1))
    rng = np.random.default_rng(seed)
    for amount, count, reach in folds:
        phase = rng.uniform(0, 2 * np.pi, 3)
        wander = 0.6 * np.sin(angle * 2 + phase[0]) + 0.3 * np.sin(angle * 5 + phase[1])
        wave = 0.5 + 0.5 * np.sin(angle * count + wander + phase[2])
        fade = np.clip(1.0 - up / reach, 0.0, 1.0) * (up > -0.005)
        points += (amount * wave ** 2 * fade)[:, None] * out
    return points


def loops(vertices, faces):
    """The open edges of a surface as closed loops of vertex numbers, the points at one place being one, each running
    the way its faces run it (the surface on its left seen from outside)."""
    faces = np.asarray(faces, int)
    place = mesh_ops.weld_ids(vertices, split.WELD)
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    welded = place[edges]
    _, inverse, counts = np.unique(np.sort(welded, axis=1), axis=0, return_inverse=True, return_counts=True)
    single = counts[inverse.reshape(-1)] == 1
    onward = {}
    for (a, b), (raw, _) in zip(welded[single].tolist(), edges[single].tolist()):
        require(a not in onward, 'A point of the surface has two open edges leaving it: it is no single sheet there')
        onward[a] = (b, raw)
    found, seen = [], set()
    for start in list(onward):
        if start in seen:
            continue
        loop, at = [], start
        while at not in seen and at in onward:
            seen.add(at)
            at, raw = onward[at]
            loop.append(raw)
        require(at == start, 'An open edge of the surface does not come round to where it began')
        found.append(np.array(loop))
    return found


def chain(rings, closed=True, pole=None):
    """Faces joining rings of vertex numbers one after another, each ring as long as the first and in its order, the
    first a rim of a surface run the way its faces run it: wound to go on from that surface. With `pole`, a vertex
    number, the last ring is closed on it."""
    faces = []
    count = len(rings[0])
    steps = range(count if closed else count - 1)
    for here, there in zip(rings[:-1], rings[1:]):
        for i in steps:
            j = (i + 1) % count
            faces += [(here[j], here[i], there[i]), (here[j], there[i], there[j])]
    if pole is not None:
        last = rings[-1]
        faces += [(last[(i + 1) % count], last[i], pole) for i in steps]
    return faces


def dome(rim, way, depth, rings=RINGS):
    """(rings of points, pole): a dome closing the loop of points `rim`, run on past it along `way` by `depth` at its
    pole and drawn in toward the rim's middle, a quarter of an ellipse."""
    rim = np.asarray(rim, float)
    middle = rim.mean(axis=0)
    out, levels = [], np.linspace(0.0, np.pi / 2, rings + 1)[1:]
    for angle in levels[:-1]:
        out.append(middle + (rim - middle) * np.cos(angle) + way * depth * np.sin(angle))
    return out, middle + way * depth


def clipped(vertices, faces, columns, point, normal, height=None, sources=False):
    """The surface cut on a plane: (vertices, columns, near, far), the vertices and columns with those the cut made
    appended (each once, shared by both sides), and the faces on the near side (against `normal`) and the far one.
    `height`, a value per vertex, cuts where it is zero instead (near below it). With `sources`, also the face each
    near and far face was cut from."""
    vertices, faces, columns = np.asarray(vertices, float), np.asarray(faces, int), np.asarray(columns, float)
    height = (vertices - point) @ seams.unit(normal) if height is None else np.asarray(height, float)
    height = np.where(np.abs(height) < 1e-9, 1e-9, height)
    made, new_v, new_c = {}, [], []

    def cut(a, b):
        key = (min(a, b), max(a, b))
        if key not in made:
            t = height[key[0]] / (height[key[0]] - height[key[1]])
            made[key] = len(vertices) + len(new_v)
            new_v.append(vertices[key[0]] + t * (vertices[key[1]] - vertices[key[0]]))
            new_c.append(columns[key[0]] + t * (columns[key[1]] - columns[key[0]]))
        return made[key]

    near, far, from_near, from_far = [], [], [], []
    for number, face in enumerate(faces.tolist()):
        side = [height[k] > 0 for k in face]
        if not any(side):
            near.append(face)
            from_near.append(number)
        elif all(side):
            far.append(face)
            from_far.append(number)
        else:
            lone = next(i for i in range(3) if side.count(side[i]) == 1)
            a, b, c = face[lone], face[(lone + 1) % 3], face[(lone + 2) % 3]
            ab, ac = cut(a, b), cut(a, c)
            (mine, mine_from), (rest, rest_from) = ((far, from_far), (near, from_near)) if side[lone] else ((near, from_near), (far, from_far))
            mine.append([a, ab, ac])
            mine_from.append(number)
            rest += [[ab, b, c], [ab, c, ac]]
            rest_from += [number, number]
    if new_v:
        vertices, columns = np.concatenate([vertices, new_v]), np.concatenate([columns, new_c])
    out = vertices, columns, np.array(near, int).reshape(-1, 3), np.array(far, int).reshape(-1, 3)
    return out + (np.array(from_near, int), np.array(from_far, int)) if sources else out


def shaped(points, point, normal, ring, under, blend=BLEND, margin=MARGIN, keep=None):
    """`points` with those within `blend` of a joint plane brought to its envelope `ring` (16 radii about the joint's
    axis, `seams.frame`): an under end no farther out than `margin` inside it, an over end no nearer in than `margin`
    outside it, fully at the plane and less with the distance from it (one smooth slope). `keep` flags points left
    as they are."""
    points = np.array(points, float)
    normal = seams.unit(normal)
    u, w = seams.frame(normal)
    relative = points - point
    height = relative @ normal
    flat = np.stack([relative @ u, relative @ w], axis=1)
    radius = np.linalg.norm(flat, axis=1)
    angle = np.arctan2(flat[:, 1], flat[:, 0]) % (2 * np.pi)
    target = seams.around(ring, angle) + (-margin if under else margin)
    t = np.clip(1.0 - (np.abs(height) - PLATEAU) / blend, 0.0, 1.0)
    weight = t * t * (3 - 2 * t)
    # an over end's dome past the plane is drawn in toward the axis: only its rim is brought out, not its middle
    wrong = (radius > target) if under else (radius < target) & (radius > DOME_MIDDLE * target)
    if keep is not None:
        wrong &= ~np.asarray(keep, bool)
    moved = np.where(wrong, radius + weight * (target - radius), radius)
    scale = np.where(radius > 1e-9, moved / np.maximum(radius, 1e-9), 1.0)
    points[wrong] = point + height[wrong, None] * normal + (flat[wrong] * scale[wrong, None]) @ np.stack([u, w])
    return points


def tucked(points, ways, mask, over, depth=TUCK, rounds=TUCK_ROUNDS):
    """`points` with those `mask` flags drawn back along their `ways` until they lie `depth` inside the closed surface
    `over` (vertices, faces): an under end that stood out of the part over it. Returns (points, still out)."""
    points = np.array(points, float)
    mask = np.asarray(mask, bool)
    step = 0.003
    for _ in range(rounds):
        probe = points[mask] + depth * _unit(ways[mask])  # a point inside by `depth` stays inside with this much room
        out = measure.winding(probe, *over) < 0.5
        if not out.any():
            break
        index = np.flatnonzero(mask)[out]
        points[index] -= step * _unit(ways[index])
    probe = points[mask] + depth * _unit(ways[mask])
    return points, int((measure.winding(probe, *over) < 0.5).sum())


class Builder:
    """A part's mesh as it is put together: vertices, faces and each face's role (`ROLES`)."""

    def __init__(self, roles=ROLES):
        self.v, self.f, self.role, self.roles = [], [], [], roles

    def add_points(self, points):
        start = sum(len(block) for block in self.v)
        self.v.append(np.asarray(points, float).reshape(-1, 3))
        return start + np.arange(len(self.v[-1]))

    def add_faces(self, faces, role):
        faces = np.asarray(faces, int).reshape(-1, 3)
        self.f.append(faces)
        self.role += [self.roles.index(role)] * len(faces)

    def ring(self, points):
        return self.add_points(points)

    def mesh(self):
        return np.concatenate(self.v), np.concatenate(self.f), np.asarray(self.role, int)


def classify(rim_points, bones):
    """The joint an opening of the chest lies at: the neck, the waist or a shoulder ((joint, side))."""
    middle = np.asarray(rim_points, float).mean(axis=0)
    places = {('neck', 'c'): seams.plane(bones, 'neck')[0], ('waist', 'c'): seams.plane(bones, 'waist')[0],
              ('shoulder', 'l'): seams.plane(bones, 'shoulder', 'l')[0], ('shoulder', 'r'): seams.plane(bones, 'shoulder', 'r')[0]}
    return min(places, key=lambda key: np.linalg.norm(places[key] - middle))


def neck_reach(neck, pivot, turns=72, step=0.004):
    """A reader of the body's neck: (angle round the vertical through `pivot`, height) -> how far out the neck's
    outside lies there, read from outside along level rays; 0 above and below the neck."""
    vertices, faces = neck
    angles = np.arange(turns) * 2 * np.pi / turns
    heights = np.arange(vertices[:, 2].min() - step, vertices[:, 2].max() + 2 * step, step)
    ways = np.stack([np.sin(angles), np.cos(angles), np.zeros(turns)], axis=1)
    origins = (pivot[None, None, :2] + 0.4 * ways[None, :, :2])
    origins = np.concatenate([np.broadcast_to(origins, (len(heights), turns, 2)), np.broadcast_to(heights[:, None, None], (len(heights), turns, 1))], axis=2)
    distance, _ = lanyard.hits(origins.reshape(-1, 3), -np.tile(ways, (len(heights), 1)), vertices, faces)
    table = np.nan_to_num(0.4 - distance.reshape(len(heights), turns), nan=0.0).clip(0.0)

    def read(angle, height):
        x = (np.asarray(angle) % (2 * np.pi)) / (2 * np.pi) * turns
        y = np.clip((np.asarray(height) - heights[0]) / step, 0, len(heights) - 1.001)
        c0, r0 = np.floor(x).astype(int), np.floor(y).astype(int)
        fc, fr = x - c0, y - r0
        at = lambda r, c: table[r, c % turns]
        return (1 - fr) * ((1 - fc) * at(r0, c0) + fc * at(r0, c0 + 1)) + fr * ((1 - fc) * at(r0 + 1, c0) + fc * at(r0 + 1, c0 + 1))
    return read


def collar(build, rim, reach, pivot):
    """The collar's faces on `build`, standing up from the neckline `rim` (points, run as the shirt's faces run it)
    about the neck `reach` reads: its outside rising `COLLAR` (lower at the throat) to a rolled top `COLLAR_OFF` off
    the neck, its inside coming back down, and under it a lip turned in into the neck, where the neck hides it as it turns."""
    rim = np.asarray(rim, float)
    rel = rim - pivot
    angle = np.arctan2(rel[:, 0], rel[:, 1])
    out = _unit(np.stack([rel[:, 0], rel[:, 1], np.zeros(len(rim))], axis=1))
    radius, low = np.hypot(rel[:, 0], rel[:, 1]), rim[:, 2]

    def evened(values, rounds=3):
        for _ in range(rounds):
            values = (np.roll(values, 1) + 2 * values + np.roll(values, -1)) / 4
        return values

    tall = COLLAR[0] + (COLLAR[1] - COLLAR[0]) * (1 - np.cos(angle)) / 2  # angle 0 is the throat
    top = evened(low) + tall
    top_r = evened(reach(angle, top)) + COLLAR_OFF
    ring = lambda r, z: build.ring(np.column_stack([pivot[0] + r * out[:, 0], pivot[1] + r * out[:, 1], z]))
    middle_r = np.maximum(0.5 * (radius + top_r), evened(reach(angle, low + tall / 2)) + COLLAR_OFF)
    neck_low = evened(reach(angle, low + 0.004))
    rings = [build.ring(rim),  # its own copy of the neckline: the collar's edge creases there
             ring(middle_r, low + tall / 2), ring(top_r, top),
             ring(top_r - COLLAR_THICK / 2, top + COLLAR_THICK / 2),  # the rolled top
             ring(top_r - COLLAR_THICK, top),
             ring(np.maximum(top_r - COLLAR_THICK, neck_low + 0.002), low + 0.004),
             ring(np.maximum(neck_low - 0.006, 0.01), low + 0.004)]  # into the neck
    build.add_faces(chain(rings), 'collar')
    return {'top': [round(float(tall.min()), 4), round(float(tall.max()), 4)], 'least off the neck': round(float((top_r - COLLAR_THICK - reach(angle, top)).min()), 4)}


def inside(part, neighbours):
    """Per face of a body part (a closed solid), whether its middle lies inside one of `neighbours`, the body's parts
    beside it: the part's cap at a joint, or its skin under a neighbour's overlap. The rest is what is seen."""
    middles = np.asarray(part['v'], float)[np.asarray(part['f'], int)].mean(axis=1)
    hidden = np.zeros(len(middles), bool)
    for vertices, faces in neighbours:
        hidden |= measure.winding(middles, np.asarray(vertices, float), np.asarray(faces, int)) > 0.5
    return hidden


def shirt(bones, skin, own, contract, body, sleeve=SLEEVE, tier=TIER):
    """{'chest', 'bicepl', 'bicepr'}: the work shirt on one body, each part {'v', 'f', 'role'} in body space (an upper
    arm also the body's texture coordinates and normals on its skin, `skin_uv` and `skin_n`), and the measures of its
    making. `skin` is the body's parts (`measure.body`), `own` reads a part with its normals and textures
    (`bodyskin.body_part`).

    A body's part is a closed solid, capped inside the parts beside it, so its shell is closed too: the chest's caps
    pushed out are the domes the contract asks of an over end, past the waist into the trousers and past each
    shoulder into the sleeve, and the upper arm's cap is its under end, rounded in inside the chest. Only the neck is
    opened, where the chest's skin comes out from under the body's neck, for the collar."""
    made, notes = {}, {}
    part = lambda token: (np.asarray(skin[token][0], float), np.asarray(skin[token][1], int))
    chest = own('chest')
    capped = inside(chest, [part(token) for token in ('pelvis', 'bicepl', 'bicepr')])
    ways = smooth_ways(chest['v'], chest['f'], chest['n'])
    arms = np.zeros(len(chest['v']))  # how far into an upper arm each point lies: the chest is drawn in there
    for token in ('bicepl', 'bicepr'):
        arms = np.maximum(arms, measure.winding(chest['v'], *part(token)))
    loose = LOOSE['chest'] + (SHOULDER_LOOSE - LOOSE['chest']) * np.clip(arms, 0.0, 1.0)
    shell = draped(chest['v'] + loose[:, None] * ways, chest['v'], ways, chest['f'], GAP['chest'])
    point, normal = seams.plane(bones, 'waist')
    centre = np.asarray(bones['torso_g'], float)[:3, 3]
    armpit = min(float(np.asarray(bones[name])[2, 3]) for name in ('lbicep_g', 'rbicep_g')) - 0.06
    shell = hung(shell, centre, armpit, point[2] - 0.004)
    # gathered in at the waistband: drawn back toward the envelope over the last `GATHER` above it, the folds then pushed out
    waistband = np.asarray(seams.envelope(contract, 'waist', body, tier)) + 2 * MARGIN
    shell = shaped(shell, point, normal, waistband, under=True, blend=GATHER)
    shell = folded(shell, centre, point[2])
    shell = shaped(shell, point, normal, np.asarray(seams.envelope(contract, 'waist', body, tier)), under=False)
    # the neckline: the shell cut where it comes within `NECK_ROOM` of the neck, read round the neck's own axis, so its
    # edge runs evenly round the neck and not along the body's faces (a neckline along them was jagged, and its teeth
    # came through the neck in the client, 2026-12-05)
    pivot = np.asarray(bones['neck_g'], float)[:3, 3]
    reach = neck_reach(part('neck'), pivot)
    rel = shell - pivot
    room = np.hypot(rel[:, 0], rel[:, 1]) - (reach(np.arctan2(rel[:, 0], rel[:, 1]), shell[:, 2]) + NECK_ROOM)
    room = np.where(reach(np.arctan2(rel[:, 0], rel[:, 1]), shell[:, 2]) > 0, room, 1.0)
    cut_v, _, _, kept, _, source = clipped(shell, chest['f'], np.zeros((len(shell), 1)), None, None, height=room, sources=True)
    labels, _ = mesh_ops.islands(cut_v, kept)
    largest = labels == np.bincount(labels).argmax()  # a crumb cut off inside the neck goes
    kept, source = kept[largest], source[largest]
    build = Builder()
    build.add_points(cut_v)
    build.add_faces(kept[~capped[source]], 'shell')
    build.add_faces(kept[capped[source]], 'dome')
    rims = loops(cut_v, kept)
    require(len(rims) == 1, f'{body}: the chest opens {len(rims)} times round the neck, not once')
    notes_collar = collar(build, cut_v[rims[0]], reach, pivot)
    v, f, role = build.mesh()
    made['chest'] = {'v': v, 'f': f, 'role': role}
    over = (v, f)
    notes['chest'] = {'faces': int(len(f)), 'neckline': int(len(rims[0])), 'collar': notes_collar}

    # each upper arm: a short sleeve over the body's arm, cut on a plane, the arm below it the body's own
    for side in 'lr':
        token = 'bicep' + side
        arm = own(token)
        ways = smooth_ways(arm['v'], arm['f'], arm['n'])
        start, end = split.bone_line(bones, token)
        along = seams.unit(end - start)
        hem = start + sleeve * float(np.linalg.norm(end - start)) * along
        columns = np.concatenate([ways, arm['n'], arm['uv']], axis=1)
        v, columns, near, far = clipped(arm['v'], arm['f'], columns, hem, along)
        ways, normals, uv = _unit(columns[:, :3]), _unit(columns[:, 3:6]), columns[:, 6:8]
        height = (v - hem) @ along  # below zero: above the hem, toward the shoulder
        t = np.clip((height + CUFF) / CUFF_EASE, 0.0, 1.0)
        cuff = t * t * (3 - 2 * t) * (height <= 0)
        down = np.clip(((v - start) @ along) / (sleeve * float(np.linalg.norm(end - start))), 0.0, 1.0)
        loose = SLEEVE_LOOSE[0] + (SLEEVE_LOOSE[1] - SLEEVE_LOOSE[0]) * down ** 2
        sleeve_v = draped(v + loose[:, None] * ways, v, ways, near, GAP['bicep'])
        sleeve_v = sleeve_v + (CUFF_OUT * cuff)[:, None] * ways
        point, normal = seams.plane(bones, 'shoulder', side)
        normal = seams.unit(normal)
        # the end under the chest runs past the plane by the contract's overlap: what lies past it is drawn on deeper
        height_at = (sleeve_v - point) @ normal
        deepest = -float(height_at[np.unique(near)].min())
        wanted = float(seams.overlap(contract, 'shoulder', body, tier)) + DEEPER
        if deepest < wanted:
            stretch = np.where(height_at < 0, height_at * (wanted / deepest - 1.0), 0.0)
            sleeve_v = sleeve_v + stretch[:, None] * normal
        sleeve_v = shaped(sleeve_v, point, normal, np.asarray(seams.envelope(contract, 'shoulder', body, tier, side)), under=True)
        hidden = measure.winding(v, *part('chest')) > 0.5  # under the body's chest: under the shirt's chest too
        sleeve_v, out = tucked(sleeve_v, ways, np.isin(np.arange(len(v)), np.unique(near)) & hidden, over)
        cap = inside({'v': v, 'f': near}, [part('chest')])
        build = Builder()
        top = build.add_points(sleeve_v)
        cuffed = np.isin(near, np.flatnonzero(cuff > 0.5)).all(axis=1)
        build.add_faces(near[~cap & ~cuffed], 'shell')
        build.add_faces(near[~cap & cuffed], 'cuff')
        build.add_faces(near[cap], 'cap')
        rims = loops(v, near)
        require(len(rims) == 1, f'{body} {token}: the sleeve opens {len(rims)} times, not at its hem alone')
        arm_v = build.add_points(v)  # the body's arm, as it is, below the hem and turned in under it
        build.add_faces(arm_v[far], 'skin')
        build.add_faces(chain([build.ring(sleeve_v[rims[0]]), build.ring(v[rims[0]])]), 'hem')  # on copies: the hem creases
        mv, mf, role = build.mesh()
        skin_uv, skin_n = np.zeros((len(mv), 2)), np.zeros((len(mv), 3))
        skin_uv[arm_v], skin_n[arm_v] = uv, normals  # the body's own texture coordinates and authored normals on its skin
        made[token] = {'v': mv, 'f': mf, 'role': role, 'skin_uv': skin_uv, 'skin_n': skin_n}
        notes[token] = {'tuckedOut': out, 'faces': int(len(mf)), 'hemAt': round(float(sleeve * np.linalg.norm(end - start)), 4)}
    return made, notes


# --- The textures: the shirt's details drawn from where each texel lies on the body ---

SHADE = 168  # the cloth's even shade (`texture.MIDDLE` is the generated outfits' middle lightness)
RELIEF = 1.0  # how steeply the drawn relief tilts the normal map: 1 is as the heights say
ROUGH = 0.85  # the cloth's roughness
STITCH = 0.004  # metres from one stitch to the next
PLACKET = 0.017  # metres either side of the front's middle the button strip spans
BUTTON = 0.0062  # metres: a button's radius
BUTTONS = 0.085  # metres between buttons
POCKET = {'x': -0.085, 'width': 0.105, 'top': 0.27, 'bottom': 0.55, 'flap': 0.075}  # body left is -x; heights as shares of neck to waist


def landmarks(bones):
    """The places the shirt's details are drawn from: the neck's and the waist's planes' points, the front's middle
    (x), the torso's middle front to back (y), the height from the neck down to the waist, the torso's middle (`centre`)
    and the shoulders' joints (`arms`)."""
    neck, waist = (np.asarray(seams.plane(bones, joint)[0], float) for joint in ('neck', 'waist'))
    return {'neck': neck, 'waist': waist, 'x': float(neck[0]), 'y': float(np.asarray(bones['torso_g'])[1, 3]), 'tall': float(neck[2] - waist[2]),
            'centre': np.asarray(bones['torso_g'], float)[:3, 3], 'arms': [np.asarray(bones[name], float)[:3, 3] for name in ('lbicep_g', 'rbicep_g')]}


def texels(vertices, faces, uvs, size, values=None):
    """(covered, points, face, value): per texel of a laid-out part whether a face covers it, where on the part it
    lies, the face that covers it and `values` (one per vertex, or None) read there."""
    owner, weight = texture.raster(uvs, faces, size)
    covered = owner >= 0
    corners = np.asarray(faces, int)[np.maximum(owner, 0)]
    points = (weight[..., None] * np.asarray(vertices, float)[corners]).sum(axis=2)
    value = None if values is None else (weight * np.asarray(values, float)[corners]).sum(axis=2)
    return covered, points, owner, value


AO_REACH = 0.10  # metres: what is farther from a point than this does not shade it
AO_RAYS = 16
AO_DARK = 0.85  # how much of its shade a point closed in all round loses


def occlusion(points, normals, scene, reach=AO_REACH, rays=AO_RAYS, cell=0.025, seed=5, wanted=None):
    """Per point, 0-1 how open it lies (ambient occlusion): rays over the half of the sky its `normals` face, each
    stopped by `scene` (vertices, faces) within `reach` shutting out light the more the nearer it is met. The armpit,
    the collar's fold, the hem over the trousers and the apron's top come out darker, as cloth is in the shade of
    what is beside it. Each place is read once, however many vertices lie there; with `wanted` (flags), only those
    vertices are read and the rest are open (what is hidden: a dome, a cap, the body's skin). Rays are tested only
    against the faces near their place, `cell` metres of places at a time."""
    points, normals = np.asarray(points, float), _unit(normals)
    wanted = np.ones(len(points), bool) if wanted is None else np.asarray(wanted, bool)
    result = np.ones(len(points))
    if not wanted.any():
        return result
    place = mesh_ops.weld_ids(points, split.WELD)
    chosen, first = np.unique(place[wanted], return_index=True)
    first = np.flatnonzero(wanted)[first]
    way = np.zeros((int(place.max()) + 1, 3))
    np.add.at(way, place, normals)
    points, normals = points[first], _unit(way[chosen])
    scene_v, scene_f = np.asarray(scene[0], float), np.asarray(scene[1], int)
    corners = scene_v[scene_f]
    low_t, high_t = corners.min(axis=1), corners.max(axis=1)
    k = np.arange(rays) + 0.5
    r, turn = np.sqrt(k / rays), k * 2.399963  # a cosine-weighted spiral over the hemisphere
    local = np.stack([r * np.cos(turn), r * np.sin(turn), np.sqrt(1 - r * r)], axis=1)
    helper = np.where(np.abs(normals[:, 2:3]) < 0.9, [[0.0, 0.0, 1.0]], [[1.0, 0.0, 0.0]])
    across = _unit(np.cross(normals, helper))
    spin = np.random.default_rng(seed).uniform(0, 2 * np.pi, len(points))[:, None]  # each point's spiral turned its own way: no banding
    first = np.cos(spin) * across + np.sin(spin) * np.cross(normals, across)
    second = np.cross(normals, first)
    opened = np.ones(len(points))
    _, group = np.unique(np.floor(points / cell).astype(int), axis=0, return_inverse=True)
    group = group.reshape(-1)
    for g in range(int(group.max()) + 1 if len(points) else 0):
        mine = np.flatnonzero(group == g)
        low, high = points[mine].min(axis=0) - reach, points[mine].max(axis=0) + reach
        near = np.all((high_t >= low) & (low_t <= high), axis=1)
        if not near.any():
            continue
        ways = (local[None, :, 0, None] * first[mine, None] + local[None, :, 1, None] * second[mine, None]
                + local[None, :, 2, None] * normals[mine, None])
        origins = np.repeat(points[mine] + 0.0015 * normals[mine], rays, axis=0)
        distance, _ = lanyard.hits(origins, ways.reshape(-1, 3), scene_v, scene_f[near], chunk=256)
        distance = distance.reshape(len(mine), rays)
        shut = np.where(np.isfinite(distance) & (distance < reach), 1.0 - distance / reach, 0.0)
        opened[mine] = 1.0 - shut.mean(axis=1)
    lookup = np.ones(int(place.max()) + 1)
    lookup[chosen] = opened
    result[wanted] = lookup[place[wanted]]
    return result


def _band(distance, width):
    """1 within `width` of zero, falling off over a texel's worth either side."""
    return np.clip(1.0 - (np.abs(distance) - width) / 0.0008, 0.0, 1.0)


def _stitches(distance, along, width=0.0006):
    """A line of stitches `distance` from zero, dashed along `along`."""
    return _band(distance, width) * (np.mod(along, STITCH) < 0.6 * STITCH)


def _smooth(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _ridge(distance, width):
    """A soft rise 1 on the line `distance` = 0, gone `width` either side."""
    return np.exp(-(distance / width) ** 2)


SEAM_LINE = 16  # how much darker a seam's fold or a panel's edge is drawn: a soft line, not ink (black lines read as drawn on, 2026-12-05)
STITCHED = 18  # how much darker a stitch is
FOLD_SHADE = 56  # how much lighter a fold's crest than its trough


def folds(token, points, normals, marks, line=None):
    """Metres each point of a cloth part stands out of its surface in the cloth's folds, 0 at a trough: the gathers
    over the waistband, the folds that run down and in from each armpit, the long soft folds a shirt falls in and, on
    a sleeve, the folds bunched under the arm."""
    centre = marks['centre']
    rel = points - centre
    around = np.arctan2(rel[:, 0], rel[:, 1])
    height = np.zeros(len(points))
    # long soft folds, falling: cells a centimetre across and six long
    height += 0.0016 * texture.grain(points * np.array([1.0, 1.0, 0.17]), 0.011, seed=21)
    if token == 'chest':
        up = points[:, 2] - marks['waist'][2]
        lean = up * 14 * np.sin(around * 3 + 1.1)  # the gathers slant as they rise
        wander = 0.8 * np.sin(around * 5 + 0.4) + 2.5 * (texture.grain(points, 0.05, seed=23) - 0.5)
        wave = 0.5 + 0.5 * np.sin(around * 26 + wander + lean)
        height += 0.0034 * wave ** 3 * (1 - _smooth(0.0, 0.11, up)) * (up > -0.012)
        for arm in marks['arms']:
            out = np.sign(arm[0] - centre[0])
            inward, down = (arm[0] - points[:, 0]) * out, arm[2] - 0.03 - points[:, 2]
            reach = np.hypot(inward, down)
            angle = np.arctan2(down, inward)  # 0 straight in across the chest, a quarter turn straight down the side
            wave = 0.5 + 0.5 * np.sin(angle * 13 + 3 * texture.grain(points, 0.03, seed=29))
            fade = _smooth(0.015, 0.05, reach) * (1 - _smooth(0.10, 0.21, reach)) * _smooth(-0.35, 0.0, angle) * (1 - _smooth(1.5, 1.8, angle))
            height += 0.0028 * wave ** 2 * fade * (np.abs(normals[:, 0]) < 0.97)
    elif line is not None:  # a sleeve: bunched under the arm, where it meets the side
        start, along = line
        down = (points - start) @ along
        out = np.sign(start[0] - centre[0])
        under = np.clip(-normals[:, 0] * out - 0.1, 0.0, 1.0) + 0.5 * np.clip(-normals[:, 2], 0.0, 1.0)
        twist = 2.5 * texture.grain(points, 0.03, seed=31) + 2.0 * np.arctan2(normals[:, 1], normals[:, 2])
        wave = 0.5 + 0.5 * np.sin(down * 2 * np.pi / 0.021 + twist)
        height += 0.0024 * wave ** 2 * np.clip(under, 0, 1) * (1 - _smooth(0.03, 0.12, down))
    return height


def paint(token, points, roles, normals, marks, wear=0.5, hem=None, opened=None):
    """(shade, height) per texel of a cloth part: `points` where it lies, `roles` its face's role (`ROLES`),
    `normals` its face's normal and `opened` how open it lies (`occlusion`). Drawn: the woven and heathered cloth, its
    folds, the button strip, buttons and the breast pocket on the chest's front, side and shoulder seams, the hems'
    stitching, the collar's and the cuff's, the shade of what is beside it, the grime and the wear."""
    shade = np.full(len(points), float(SHADE))
    height = np.zeros(len(points))
    x, y, z = points[:, 0] - marks['x'], points[:, 1] - marks['y'], points[:, 2]
    front = normals[:, 1] > 0.25
    # the cloth: a fine twill in the relief, heathered threads in the shade
    height += 0.00011 * np.sin(2 * np.pi * (points @ np.array([0.7, 0.0, 0.7])) / 0.0021)
    height += 0.00005 * np.sin(2 * np.pi * (points @ np.array([0.7, 0.0, -0.7])) / 0.0009)
    shade += 9 * (texture.grain(points, 0.0013, seed=17) - 0.5) + 7 * (texture.grain(points * np.array([1.0, 1.0, 0.12]), 0.0016, seed=19) - 0.5)
    fold = folds(token, points, normals, marks, None if hem is None else hem[:2])
    height += fold
    shade += FOLD_SHADE * (fold / 0.0034 - 0.35)
    role = lambda name: roles == ROLES.index(name)
    grime = np.zeros(len(points))  # 0-1: where hands, sweat and dust darken a worn shirt
    if token == 'chest':
        below = marks['neck'][2] - z  # metres down from the neck's plane
        tall = marks['tall']
        waist = (points - marks['waist']) @ np.array([0.0, 0.0, -1.0])  # past the waist plane, into the trousers
        # the button strip: two layers of cloth, raised, its edges folded and stitched
        strip = front & (below > -0.02)
        height += 0.0011 * _smooth(PLACKET + 0.0012, PLACKET - 0.0008, np.abs(x)) * strip
        shade -= SEAM_LINE * _band(np.abs(x) - PLACKET - 0.0006, 0.0004) * strip
        shade += 5 * _smooth(PLACKET - 0.002, PLACKET - 0.006, np.abs(x)) * strip
        shade -= STITCHED * _stitches(np.abs(x) - (PLACKET - 0.003), z) * strip
        for k in range(12):
            at = 0.045 + k * BUTTONS
            if at > tall - 0.04:
                break
            r = np.hypot(x, below - at)
            button = front & (r < BUTTON)
            dome_h = np.sqrt(np.clip(1 - (r / BUTTON) ** 2, 0, 1))
            height += np.where(button, 0.0018 * (0.6 + 0.4 * (r > 0.7 * BUTTON)) * dome_h, 0.0)
            shade = np.where(button, 196 - 26 * (r < 0.7 * BUTTON) + 14 * (normals[:, 2] > 0) * (r > 0.7 * BUTTON), shade)
            holes = np.min([np.hypot(x - dx, below - at - dz) for dx in (-0.0013, 0.0013) for dz in (-0.0013, 0.0013)], axis=0)
            shade = np.where(button & (holes < 0.00055), 90, shade)
            shadow = front & ~button & (below - at > 0) & (r < BUTTON + 0.003)
            shade -= 22 * shadow * (1 - (r - BUTTON) / 0.003)
        # the breast pocket: a patch, raised, its flap over its top casting a shade on it
        px, pw = POCKET['x'], POCKET['width']
        top, bottom, flap = POCKET['top'] * tall, POCKET['bottom'] * tall, POCKET['flap'] * tall
        inside_x, inside_z = np.abs(x - px) < pw / 2, (below > top) & (below < bottom)
        pocket = front & inside_x & inside_z
        rim = np.minimum(pw / 2 - np.abs(x - px), np.minimum(below - top, bottom - below))
        height += 0.0010 * pocket * _smooth(0.0, 0.002, rim)
        shade -= SEAM_LINE * (front & (_band(np.abs(x - px) - pw / 2, 0.0004) > 0) & inside_z | front & (_band(below - bottom, 0.0004) > 0) & inside_x)
        shade -= STITCHED * front * (inside_z & (_stitches(np.abs(x - px) - (pw / 2 - 0.004), z) > 0) | inside_x & (_stitches(below - (bottom - 0.004), x) > 0))
        flap_end = top + flap
        under_flap = pocket & (below < flap_end)
        height += 0.0008 * under_flap * _smooth(flap_end, flap_end - 0.003, below)
        shade -= 40 * (front & inside_x & (below > flap_end)) * (1 - _smooth(0.0, 0.007, below - flap_end))
        shade -= SEAM_LINE * (front & inside_x & (_band(below - flap_end, 0.0005) > 0))
        shade -= STITCHED * (front & inside_x & (_stitches(below - (top + 0.004), x) > 0) & (below < flap_end))
        shade -= STITCHED * (front & inside_x & (_stitches(below - (flap_end - 0.004), x) > 0))
        # side and shoulder seams: where the front meets the back, a soft ridge with its fold's shade and a stitch beside it
        sides = np.abs(x) > 0.08
        seam = _ridge(y, 0.0025) * sides
        height += 0.0006 * seam
        shade -= SEAM_LINE * _band(y, 0.0003) * sides
        shade -= STITCHED * (_stitches(np.abs(y) - 0.004, z + x) * sides)
        # the hem at the waist, stitched 2 cm up; past the waist the hem turns under, shaded gently, as it shows
        # between the shirt and the trousers (a band at `INSIDE_SHADE` read as a dark belt in the client, 2026-12-05)
        shade -= STITCHED * _stitches(waist + 0.02, x)
        height += 0.0005 * _ridge(waist + 0.022, 0.003)
        shade = np.where(waist > 0.004, shade * (1.0 - (1.0 - HEM_SHADE) * np.clip((waist - 0.004) / 0.02, 0.0, 1.0)), shade)
        collar = role('collar')
        shade = np.where(collar, shade - 4, shade)
        shade -= STITCHED * collar * _stitches(z - marks['neck'][2], x)
        grime += 0.8 * (1 - _smooth(-0.02, 0.05, -waist))  # the waistband
        for arm in marks['arms']:
            grime += 0.7 * (1 - _smooth(0.02, 0.09, np.linalg.norm((points - (arm - np.array([0, 0, 0.05]))) * np.array([1.6, 1.0, 1.0]), axis=1)))
        grime += 0.6 * (collar | (below < 0.03))
    else:  # an upper arm's sleeve
        cuff = role('cuff')
        if hem is not None:
            start, along, point = hem
            d = (points - point) @ along  # below zero: above the hem
            ring = points[:, 2] + points[:, 0]
            shade -= STITCHED * (_stitches(d + CUFF - 0.004, ring) + _stitches(d + 0.004, ring))
            shade -= SEAM_LINE * _band(d + CUFF, 0.0004)
            height += 0.0006 * _ridge(d + CUFF + 0.001, 0.0025)
            grime += 0.5 * (1 - _smooth(0.0, 0.02, -d))
        shade = np.where(cuff, shade - 5, shade)
        grime += 0.4 * np.clip(-normals[:, 2], 0.0, 1.0)
    shade = np.where(role('hem'), shade * INSIDE_SHADE, shade)  # a sleeve's top (`cap`) shows with the arm raised: it is cloth
    if opened is not None:
        shade *= 1.0 - AO_DARK * (1.0 - np.clip(opened, 0.0, 1.0))
    # wear: a slight mottle, grime where it gathers, as the brief's `wear` has it
    mottle = texture.grain(points, 0.03, seed=7) - 0.5
    fine = texture.grain(points, 0.004, seed=11) - 0.5
    shade += wear * (20 * mottle + 8 * fine)
    shade -= wear * 26 * np.clip(grime, 0, 1) * (0.5 + texture.grain(points, 0.012, seed=37))
    return np.clip(np.round(shade), texture.SHADES[0], texture.SHADES[1]).astype(int), height


def relief(height, covered, span, strength=RELIEF):
    """A normal map (0-1, rows from v = 0) from heights per texel, `span` metres a texel: red along u, green along v,
    blue out, as `texture.normal_map` writes them."""
    filled, height = texture.spread(covered, height, passes=None)
    du = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) / (2 * span)
    dv = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) / (2 * span)
    n = _unit(np.stack([-strength * du, -strength * dv, np.ones_like(du)], axis=2))
    return n * 0.5 + 0.5


def normals_by_role(vertices, faces, roles, groups):
    """A unit normal per vertex, each group of roles lit as one surface (`export.vertex_normals`): a part's own vertices
    are each in one group, so a collar's or a hem's edge creases where its copy of the rim meets the shell."""
    normals = np.tile([0.0, 0.0, 1.0], (len(vertices), 1))
    for group in groups:
        mine = np.isin(roles, [ROLES.index(name) for name in group])
        if mine.any():
            used = np.unique(faces[mine])
            normals[used] = export.vertex_normals(vertices, faces[mine])[used]
    return normals


GROUPS = (('shell', 'cuff', 'dome', 'cap'), ('collar',), ('hem',))


def laid_part(xatlas, token, part, marks, own, bones, wear=0.5):
    """A part laid out and coloured: {'v', 'f', 'uv', 'n', 'tint': (shade, layer), 'relief', 'rough'} in body space.
    An upper arm holds the body's skin below its sleeve, laid out as `bodyskin.worn` lays it: the cloth in the quarter
    from texture coordinate 0, the body's whole textures in the quarter that ends at 1."""
    v, f, roles = part['v'], part['f'], part['role']
    skin = roles == ROLES.index('skin')
    normals = normals_by_role(v, f, roles, GROUPS)
    if skin.any():
        normals[np.unique(f[skin])] = part['skin_n'][np.unique(f[skin])]
    cloth = f[~skin]
    limit = SLOT_LIMIT['chest' if token == 'chest' else 'bicep']
    mapping, laid, uvs, side = texture.laid_out(xatlas, v, cloth, limit)
    side = limit if token != 'chest' else max(side, limit // 2)  # a sleeve's cloth takes its whole quarter: the arm's skin beside it is drawn at half the body's size
    span = texture.texel_span(v[mapping], laid, uvs, side)
    covered, points, owner, opened = texels(v[mapping], laid, uvs, side, part.get('ao', np.ones(len(v)))[mapping])
    face_normals = _unit(np.cross(*(v[mapping][laid[:, k]] - v[mapping][laid[:, 0]] for k in (1, 2))))
    start, end = split.bone_line(bones, token) if token != 'chest' else (None, None)
    hem = None if token == 'chest' else (start, seams.unit(end - start), start + SLEEVE * np.linalg.norm(end - start) * seams.unit(end - start))
    flat_roles = roles[~skin][np.maximum(owner, 0)]
    shade, height = paint(token, points.reshape(-1, 3), flat_roles.reshape(-1), face_normals[np.maximum(owner, 0)].reshape(-1, 3), marks, wear, hem,
                         opened.reshape(-1))
    shade, height = shade.reshape(side, side), height.reshape(side, side)
    layer = np.full((side, side), export.LAYERS['cloth1'])
    _, shade = texture.spread(covered, shade, passes=None)
    image = relief(height, covered, span)
    rough = np.full((side, side), ROUGH)
    out_v, out_f, out_uv, out_n = v[mapping], laid, uvs, normals[mapping]
    if skin.any():  # the body's own arm, its textures in the last quarter
        body = own(token)
        whole = 2 * side
        used, faces = np.unique(f[skin], return_inverse=True)
        faces = faces.reshape(-1, 3) + len(out_v)

        def quartered(mine, theirs, kind='mean'):
            block = bodyskin.resized(theirs, side, kind).reshape((side, side) + np.shape(mine)[2:])
            out = np.empty((whole, whole) + np.shape(mine)[2:], dtype=np.result_type(np.asarray(mine).dtype, block.dtype))
            out[:side, :side] = mine
            out[side:, side:] = block
            out[:side, side:] = block[:1]
            out[side:, :side] = block[:, :1]
            return out

        shade = np.round(quartered(shade.astype(float), body['tint'][..., 0].astype(float))).astype(int)
        layer = quartered(layer, body['tint'][..., 1], 'pick').astype(int)
        image = quartered(image, body['relief'], 'normal')
        rough = quartered(rough, body['rough'])
        out_v = np.concatenate([out_v, v[used]])
        out_f = np.concatenate([out_f, faces])
        out_uv = np.concatenate([uvs / 2, 0.5 + part['skin_uv'][used] / 2])
        out_n = np.concatenate([out_n, normals[used]])
    return {'v': out_v, 'f': out_f, 'uv': out_uv, 'n': _unit(out_n), 'tint': (shade, layer), 'relief': image, 'rough': rough, 'span': span}


# --- Writing and gating one body's garment ---

def write_part(ascii_dir, resources, body, token, number, laid, bones):
    """Write one part: its ASCII model and tint texture into `ascii_dir`, its tint texture, normal map, roughness map
    and material file into `resources`. Returns the model's name."""
    name = registry.model_name(body, token, number)
    bone = np.asarray(bones[seams.BONES[token]], float)
    require(np.linalg.det(bone[:3, :3]) > 0, name + ': a mirrored bone would turn the part inside out')
    text = export.model_text(name, export.to_bone(laid['v'], bone), laid['f'], laid['uv'], export.to_bone(laid['n'], bone, direction=True))
    (Path(ascii_dir) / (name + '.mdl')).write_text(text, encoding='cp1252', newline='\n')
    (Path(ascii_dir) / (name + '.plt')).write_bytes(export.tint(*laid['tint']))
    shutil.copyfile(Path(ascii_dir) / (name + '.plt'), Path(resources) / (name + '.plt'))
    texture.write_relief(resources, name, laid['relief'], rough=laid['rough'])
    return name


def gates(parts, laid, bones, body, contract, names, packs=()):
    """(failures, measures) of one body's garment: the seam contract at every joint (`bake.ends`), each part within
    its triangle budget (`bake.BUDGET`) and texture size, and no pack holding a model of its name."""
    worn = {token: {'v': part['v'], 'f': part['f'], 'added': np.isin(part['role'], [ROLES.index(r) for r in ('dome', 'cap', 'collar', 'hem')]),
                    **({'skin': part['role'] == ROLES.index('skin')} if 'skin_uv' in part else {})} for token, part in parts.items()}
    report, failures = bake.ends(worn, bones, body, TIER, contract)
    triangles = {token: int(len(part['f'])) for token, part in laid.items()}
    for token, count in triangles.items():
        budget = ACCESSORY_BUDGET if token == 'belt' else bake.BUDGET['chest' if token == 'chest' else 'slot']
        if count > budget:
            failures.append(f'{names[token]}: {count} triangles, over the budget of {budget}')
        if len(laid[token]['tint'][0]) > bake.BUDGET['texture']:
            failures.append(f'{names[token]}: a texture {len(laid[token]["tint"][0])} texels a side, over {bake.BUDGET["texture"]}')
    failures += [f'{names[token]}: {pack} holds a model of that name' for token in names for pack in packs if (Path(pack) / (names[token] + '.mdl')).exists()]
    return failures, {'seams': report, 'triangles': triangles}


def joined(meshes):
    """One (vertices, faces) of several."""
    offsets = np.cumsum([0] + [len(v) for v, _ in meshes])
    return (np.concatenate([np.asarray(v, float) for v, _ in meshes]),
            np.concatenate([np.asarray(f, int) + o for (_, f), o in zip(meshes, offsets)]))


def run(output, body_pack, body_textures, number, xatlas, *, body='pmh0', over=('srn_parts', 3010), game=None, packs=(), resources=(), wear=0.5,
        model='street-vendor'):
    """Build the street vendor's work shirt and apron for `body`, write and gate them: the record, also written as
    `<output>/bake.json`. The apron hangs over the trousers of `over` = (pack folder, number). With `game` the models
    are compiled."""
    import functools
    bones, skin = measure.body(body_pack, body)
    own = functools.lru_cache(maxsize=None)(lambda token: bodyskin.body_part(body_pack, body_textures, body, token, bones))
    contract = seams.load_contract()
    parts, notes = shirt(bones, skin, own, contract, body)
    marks = landmarks(bones)
    ascii_dir, written = Path(output) / 'ascii', Path(output) / 'resources'
    for folder in (ascii_dir, written):
        folder.mkdir(parents=True, exist_ok=True)
    worn = [(parts['chest']['v'], parts['chest']['f'])]  # the apron's strap goes round the shirt's hem and the trousers
    for token in ('pelvis', 'legl', 'legr'):
        path = Path(over[0]) / (registry.model_name(body, token, over[1]) + '.mdl')
        require(path.is_file(), f'{path}: the apron is hung over the outfit under it, and it has no {token} on {body}')
        worn.append(tuple(np.asarray(a) for a in measure.mesh(path.read_bytes(), path.stem, bones[seams.BONES[token]])[:2]))
    belt_v, belt_f, belt_roles, pack = apron(bones, joined(worn))
    # the shade each piece lies in: the shirt, the apron, the trousers under them and the body's neck and forearms
    scene = joined(worn + [(parts[t]['v'], parts[t]['f']) for t in ('bicepl', 'bicepr')] + [(belt_v, belt_f)]
                   + [tuple(np.asarray(a) for a in skin[t][:2]) for t in ('neck', 'forel', 'forer')])
    for token, part in parts.items():
        seen = np.isin(part['role'], [ROLES.index(name) for name in ('shell', 'cuff', 'collar', 'hem')])
        part['ao'] = occlusion(part['v'], normals_by_role(part['v'], part['f'], part['role'], GROUPS), scene, wanted=np.isin(np.arange(len(part['v'])), part['f'][seen]))
    belt_ao = occlusion(belt_v, belt_normals(belt_v, belt_f, belt_roles), scene)
    laid = {token: laid_part(xatlas, token, part, marks, own, bones, wear) for token, part in parts.items()}
    laid['belt'] = laid_belt(xatlas, belt_v, belt_f, belt_roles, bones, pack, wear, belt_ao)
    names = {token: write_part(ascii_dir, written, body, token, number, laid[token], bones) for token in laid}
    failures, measures = gates(parts, laid, bones, body, contract, names, packs)
    record = {'model': model, 'body': body, 'tier': TIER, 'number': number, 'models': names, 'built': 'tailor', 'drawn': True,
              'gates': {'passed': not failures, 'failures': failures, **measures, 'made': notes,
                        'texels': {token: int(len(part['tint'][0])) for token, part in laid.items()}}}
    if game is not None:
        compiled = export.compile_models(sorted(ascii_dir / (name + '.mdl') for name in names.values()), written, game=game, resources=list(resources))
        record['compiled'] = len(compiled)
    (Path(output) / 'bake.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8', newline='\n')
    return record


# --- The apron and waist pack: one piece on the belt slot, hung from a strap round what is worn at the waist ---

STRAP = (0.028, 0.004)  # metres: the waist strap's height and thickness
STRAP_OFF = 0.003  # metres it stands off what is worn
AROUND = 64  # the strap's columns round the waist
APRON_SPAN = np.radians(64)  # the apron wraps this far either side of the front
APRON_DOWN = 0.45  # of the thigh, from the hip joint to the knee: where the apron's hem hangs
APRON_THICK = 0.003
APRON_OFF = 0.01  # metres the apron hangs off what is worn
FLARE = 0.03  # metres the apron's hem stands further out than its top: canvas hangs, it does not cling
APRON_ROWS, APRON_COLUMNS = 18, 36
APRON_FOLDS = 5  # folds the apron hangs in across its front
APRON_FOLD = 0.011  # metres its folds stand out at its hem, growing from nothing at the strap
APRON_FOLD_SHADE = 60  # how much lighter a fold's crest than its hollow at the hem
HEM_WAVE = 0.008  # metres its hem hangs lower under a fold than between two
PACK_BEVEL, FLAP_BEVEL = 0.012, 0.005  # metres the waist pack's and its flap's edges round over
PACK = (0.15, 0.11, 0.055)  # metres: the waist pack's width, height and depth
PACK_AT = np.radians(96)  # round the waist from the front, to the wearer's right (+x)
FLAP = (0.156, 0.042, 0.061)
ACCESSORY_BUDGET = 4000  # triangles of an accessory (user decision 2026-11-17)
BELT_ROLES = ('strap', 'apron', 'edge', 'pack')


def _round(points, centre, ways, worn):
    """Per point, the distance from the vertical line through `centre` to what is worn, read from outside along
    each point's `ways` (unit, level): NaN where nothing is worn there."""
    origins = np.array(points, float)
    origins[:, :2] = centre[:2] + 0.6 * ways[:, :2]
    distance, _ = lanyard.hits(origins, -ways, *worn)
    return 0.6 - distance


def rounded_box(corner, right, up, out, size, bevel):
    """(vertices, faces) of a box with rounded edges, placed as `lanyard.box` places one: from its back face's top-left
    `corner`, `size` = (width, height, depth) along `right`, down `up` and along `out`. Each face is cut where its
    edges begin to round, so a few faces carry the bevel; every point is one vertex, so it is lit as one surface."""
    size = np.asarray(size, float)
    axes = []
    for length in size:
        b = min(bevel, length / 2 - 1e-4)
        axes.append(np.unique(np.round([0.0, 0.35 * b, b, length / 2, length - b, length - 0.35 * b, length], 7)))
    points, faces = [], []
    for fixed in range(3):
        a1, a2 = [k for k in range(3) if k != fixed]
        for value in (0.0, size[fixed]):
            grid = np.zeros((len(axes[a1]), len(axes[a2]), 3))
            grid[..., a1], grid[..., a2], grid[..., fixed] = axes[a1][:, None], axes[a2][None, :], value
            start = sum(len(p) for p in points)
            points.append(grid.reshape(-1, 3))
            n2 = len(axes[a2])
            for i in range(len(axes[a1]) - 1):
                for j in range(n2 - 1):
                    a, b, c, d = start + i * n2 + j, start + (i + 1) * n2 + j, start + (i + 1) * n2 + j + 1, start + i * n2 + j + 1
                    faces += [(a, b, c), (a, c, d)]
    local = np.concatenate(points)
    local, back = np.unique(np.round(local, 7), axis=0, return_inverse=True)
    faces = back.reshape(-1)[np.asarray(faces, int)]
    faces = faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])]
    b = np.minimum(bevel, size / 2 - 1e-4)
    held = np.clip(local, b, size - b)
    local = held + b * _unit(local - held)
    corners = local[faces]  # each face wound out from the box's middle: it is convex
    flip = (np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]) * (corners.mean(axis=1) - size / 2)).sum(axis=1) < 0
    faces[flip] = faces[flip][:, ::-1]
    corner, right, up, out = (np.asarray(value, float) for value in (corner, right, up, out))
    world = corner + local[:, :1] * right - local[:, 1:2] * up + local[:, 2:3] * out
    if np.linalg.det(np.stack([right, -up, out])) < 0:
        faces = faces[:, ::-1]
    return world, faces


def apron_wave(across):
    """0-1 round the apron, by its angle from the front: where its folds stand out (1) and fall in (0)."""
    return 0.5 + 0.5 * np.sin(across * APRON_FOLDS * np.pi / APRON_SPAN + 0.7 + 0.6 * np.sin(across * 2.3 + 0.4))


def apron(bones, worn):
    """(vertices, faces, roles, pack) of the apron and waist pack in body space (`pack` where the pack and its flap
    lie: their frame and each box's corner and size), over `worn` ((vertices, faces) of what is
    worn at the waist and down the thighs): a strap round the waist at the belt's bone, a canvas apron hung from it at
    the front, wrapped round the hips and hanging straight down past the thighs, and a waist pack on the right hip."""
    centre = np.asarray(bones['belt_g'], float)[:3, 3]
    knee = float(np.asarray(bones['lshin_g'])[2, 3])
    hip = float(np.asarray(bones['lthigh_g'])[2, 3])
    angle = np.arange(AROUND) * 2 * np.pi / AROUND
    ways = np.stack([np.sin(angle), np.cos(angle), np.zeros(AROUND)], axis=1)  # 0 straight ahead (+y), a quarter turn to the right (+x)
    height, thick = STRAP
    rows = centre[2] + np.linspace(-height / 2, height / 2, 5)
    reads = np.stack([_round(centre + 0 * ways + np.array([0, 0, z - centre[2]]), centre, ways, worn) for z in rows])
    radius = np.nanmax(reads, axis=0)
    require(np.isfinite(radius).all(), 'Nothing is worn all round the waist where the strap goes')
    radius = np.convolve(np.concatenate([radius[-2:], radius, radius[:2]]), np.ones(5) / 5, 'valid') + STRAP_OFF
    build = Builder(BELT_ROLES)
    level = lambda r, z: centre + r[:, None] * ways + np.array([0.0, 0.0, z - centre[2]])
    bottom, top = centre[2] - height / 2, centre[2] + height / 2
    rings = [level(radius, bottom), level(radius, top), level(radius + thick, top), level(radius + thick, bottom)]
    numbered = [build.ring(ring) for ring in rings]
    # a closed band: inside wall, top, outside wall, underside, each strip wound to face out of the band
    for a, b in zip(numbered, numbered[1:] + numbered[:1]):
        build.add_faces([(a[(i + 1) % AROUND], b[i], a[i]) for i in range(AROUND)] + [(a[(i + 1) % AROUND], b[(i + 1) % AROUND], b[i]) for i in range(AROUND)], 'strap')
    # the apron: columns across the front, each hanging from the strap and pushed out by what is worn under it
    hem = hip - APRON_DOWN * (hip - knee)
    across = np.linspace(-APRON_SPAN, APRON_SPAN, APRON_COLUMNS)
    cols = np.stack([np.sin(across), np.cos(across), np.zeros(len(across))], axis=1)
    top_r = np.interp(across % (2 * np.pi), np.append(angle, 2 * np.pi), np.append(radius, radius[0])) + thick + 0.001
    levels = np.linspace(bottom + 0.004, hem, APRON_ROWS)
    reach = np.zeros((APRON_ROWS, APRON_COLUMNS))
    for k, z in enumerate(levels):
        found = _round(np.repeat(centre[None], APRON_COLUMNS, 0) + np.array([0, 0, z - centre[2]]), centre, cols, worn)
        share = (centre[2] - z) / (centre[2] - hem)
        reach[k] = np.maximum(top_r + FLARE * share, np.nan_to_num(found, nan=0.0) + APRON_OFF)
    # what is worn between two columns or rows pokes through a sheet that stood off it only at them: each takes the
    # most of its neighbours first (the trousers' cargo pockets came through the first apron, 2026-12-05)
    padded = np.pad(reach, 1, mode='edge')
    reach = np.max([padded[1 + dr:1 + dr + APRON_ROWS, 1 + dc:1 + dc + APRON_COLUMNS] for dr in (-1, 0, 1) for dc in (-1, 0, 1)], axis=0)
    for k in range(1, APRON_ROWS):  # canvas hangs: it never draws in below where something pushed it out
        reach[k] = np.maximum(reach[k], reach[k - 1] - 0.15 * (levels[k - 1] - levels[k]))
    for _ in range(3):
        reach[:, 1:-1] = (reach[:, :-2] + 2 * reach[:, 1:-1] + reach[:, 2:]) / 4
    # its folds, out from what it hangs over only, so nothing comes through: none at the strap, the most at the hem,
    # where under each fold the hem hangs a little lower
    share = ((centre[2] - levels) / (centre[2] - hem))[:, None]
    wave = apron_wave(across)[None]
    reach = reach + APRON_FOLD * share ** 1.5 * wave
    drop = (levels[:, None] - share * HEM_WAVE * (wave - 0.5))[..., None]
    outer = centre + reach[..., None] * cols[None] + np.array([0.0, 0.0, 1.0]) * (drop - centre[2])
    inner = outer - APRON_THICK * cols[None]
    o = build.add_points(outer.reshape(-1, 3)).reshape(APRON_ROWS, APRON_COLUMNS)
    i_ = build.add_points(inner.reshape(-1, 3)).reshape(APRON_ROWS, APRON_COLUMNS)
    grid = lambda g, flip: [((g[r, c], g[r + 1, c], g[r + 1, c + 1]) if not flip else (g[r, c], g[r + 1, c + 1], g[r + 1, c]))
                            for r in range(APRON_ROWS - 1) for c in range(APRON_COLUMNS - 1)] + \
                           [((g[r, c], g[r + 1, c + 1], g[r, c + 1]) if not flip else (g[r, c], g[r, c + 1], g[r + 1, c + 1]))
                            for r in range(APRON_ROWS - 1) for c in range(APRON_COLUMNS - 1)]
    build.add_faces(grid(o, False), 'apron')
    build.add_faces(grid(i_, True), 'apron')
    edges = [(o[:, 0], i_[:, 0]), (i_[:, -1], o[:, -1]), (i_[-1], o[-1]), (o[0], i_[0])]  # the sides, the hem, the top
    for a, b in edges:
        build.add_faces([(a[k], b[k], b[k + 1]) for k in range(len(a) - 1)] + [(a[k], b[k + 1], a[k + 1]) for k in range(len(a) - 1)], 'edge')
    # the waist pack: a box on the right hip, hung from the strap, its flap over its top
    at = np.interp(PACK_AT, np.append(angle, 2 * np.pi), np.append(radius, radius[0])) + thick
    out = np.array([np.sin(PACK_AT), np.cos(PACK_AT), 0.0])
    right = np.cross(out, [0.0, 0.0, 1.0])  # seen from outside, to the viewer's right
    up = np.array([0.0, 0.0, 1.0])
    pack = {'right': right, 'up': up, 'out': out}
    for name, size, drop, bevel in (('pack', PACK, 0.006, PACK_BEVEL), ('flap', FLAP, 0.003, FLAP_BEVEL)):
        corner = centre + at * out - right * size[0] / 2 + up * (bottom - centre[2] - drop) - out * (0.003 if name == 'flap' else 0.0)
        v, f = rounded_box(corner, right, up, out, size, bevel)
        build.add_faces(build.add_points(v)[f], 'pack')
        pack[name] = (corner, np.asarray(size, float))
    v, f, role = build.mesh()
    # each closed piece wound to face out: the strap, the apron with its edges, the pack
    for group in (('strap',), ('apron', 'edge'), ('pack',)):
        mine = np.isin(role, [BELT_ROLES.index(name) for name in group])
        a, b, c = (v[f[mine][:, k]] for k in range(3))
        if np.einsum('ij,ij->i', a, np.cross(b, c)).sum() < 0:
            f[mine] = f[mine][:, ::-1]
    return v, f, role, pack


def _box_local(points, box, frame):
    """Per point (x right, y down, z out) from a box's back face's top-left corner, and whether it lies on the box."""
    corner, size = box
    rel = points - corner
    local = np.stack([rel @ frame['right'], -(rel @ frame['up']), rel @ frame['out']], axis=1)
    on = np.all((local > -0.0015) & (local < size + 0.0015), axis=1)
    return local, on


def _box_edge(local, size):
    """Metres from a point on a box's front face to that face's nearest edge."""
    return np.minimum(np.minimum(local[:, 0], size[0] - local[:, 0]), np.minimum(local[:, 1], size[1] - local[:, 1]))


def paint_belt(points, roles, normals, centre, bottom, hem, pack, wear=0.5, opened=None):
    """(shade, layer, height) per texel of the apron piece: the strap in leather with a metal buckle at the front, the
    apron in a canvas (a second cloth) with a row of three pockets and a stitched hem, the pack in leather, stitched
    round, its flap shading its front and closed by a metal clip."""
    shade = np.full(len(points), float(SHADE))
    height = np.zeros(len(points))
    layer = np.full(len(points), export.LAYERS['cloth2'])
    role = lambda name: roles == BELT_ROLES.index(name)
    around = np.arctan2(points[:, 0] - centre[0], points[:, 1] - centre[1])  # 0 straight ahead, positive to the right
    down = bottom - points[:, 2]  # metres below the strap
    reach = np.hypot(points[:, 0] - centre[0], points[:, 1] - centre[1])
    side = around * reach  # metres round the waist from the front's middle
    grime = np.zeros(len(points))
    leather = role('strap') | role('pack')
    # leather: a fine pebbled grain; canvas: a plain weave and heathered threads
    height += np.where(leather, 0.00009 * texture.grain(points, 0.0011, seed=41),
                       0.00009 * (np.sin(2 * np.pi * side / 0.0015) + np.sin(2 * np.pi * points[:, 2] / 0.0015)))
    shade += np.where(leather, 8 * (texture.grain(points, 0.006, seed=43) - 0.5), 10 * (texture.grain(points, 0.0012, seed=45) - 0.5))
    strap = role('strap')
    layer = np.where(leather, export.LAYERS['leather1'], layer)
    across = np.abs(points[:, 2] - centre[2])
    shade = np.where(strap, 148 - SEAM_LINE * _band(across - STRAP[0] / 2 + 0.002, 0.0005), shade)
    shade -= STITCHED * strap * _stitches(across - (STRAP[0] / 2 - 0.004), side)
    shade += 12 * strap * (np.abs(normals[:, 2]) > 0.7)  # its top and bottom edges rubbed lighter
    buckle = strap & (np.abs(side) < 0.028) & (across < STRAP[0] / 2 + 0.002)
    layer = np.where(buckle, export.LAYERS['metal2'], layer)
    frame = buckle & ((np.abs(np.abs(side) - 0.024) < 0.004) | (np.abs(across - 0.011) < 0.003))
    shade = np.where(buckle, np.where(frame, 205 - 30 * (texture.grain(points, 0.003, seed=47) > 0.7), 118), shade)
    height += 0.0015 * frame
    tongue = buckle & ~frame & (np.abs(side) < 0.0035)
    shade = np.where(tongue, 190, shade)
    height += 0.001 * tongue
    # the apron: its hem lower under each fold (`apron_wave`), turned up and stitched; a row of three pockets
    apron = role('apron') | role('edge')
    hem_here = hem + HEM_WAVE * (apron_wave(around) - 0.5)
    shade = np.where(role('edge'), shade - 18, shade)
    # its folds drawn as well as made: crests lighter, the hollows between them darker, more toward the hem
    fall = np.clip(down / np.maximum(hem, 1e-6), 0.0, 1.0) ** 1.5
    shade += APRON_FOLD_SHADE * apron * fall * (apron_wave(around) - 0.5)
    pockets = apron & (down > 0.10) & (down < 0.22) & (np.abs(side) < 0.17)
    rim = np.minimum(np.minimum(down - 0.10, 0.22 - down), 0.17 - np.abs(side))
    height += 0.0009 * pockets * _smooth(0.0, 0.002, rim)
    shade -= 30 * pockets * (1 - _smooth(0.0, 0.007, down - 0.10))  # the shade inside each pocket's mouth
    shade -= SEAM_LINE * (apron & (np.abs(side) < 0.17) & (_band(down - 0.10, 0.0005) > 0))
    shade -= SEAM_LINE * apron * ((down > 0.10) & (down < 0.22)) * ((_band(np.abs(side) - 0.17, 0.0005) + _band(np.abs(np.abs(side) - 0.057), 0.0005) * (np.abs(side) < 0.17)) > 0)
    shade -= STITCHED * apron * (np.abs(side) < 0.17) * (_stitches(down - 0.104, side) + _stitches(down - 0.216, side))
    shade -= STITCHED * apron * (_stitches(down - (hem_here - 0.012), side))
    height += 0.0005 * apron * _ridge(down - (hem_here - 0.008), 0.004)
    grime += 0.7 * apron * (1 - _smooth(0.0, 0.05, hem_here - down)) + 0.5 * pockets * (1 - _smooth(0.0, 0.02, down - 0.10))
    # the pack: stitched round its front, its edges rubbed lighter, the flap's shade on its front and a clip
    mine = role('pack')
    body_local, _ = _box_local(points, pack["pack"], pack)
    flap_local, on_flap = _box_local(points, pack['flap'], pack)
    flap = mine & on_flap
    box = mine & ~flap
    shade = np.where(mine, 138, shade)
    for part, (local, (_, size)) in ((box, (body_local, pack['pack'])), (flap, (flap_local, pack['flap']))):
        facing = part & (local[:, 2] > size[2] - 0.002)
        edge = _box_edge(local, size)
        shade -= STITCHED * facing * _stitches(edge - 0.006, local[:, 0] + local[:, 1])
        shade -= SEAM_LINE * facing * _band(edge - 0.0085, 0.0004)
    shade += 16 * mine * (np.max(np.abs(normals @ np.stack([pack['right'], pack['up'], pack['out']]).T), axis=1) < 0.93)
    below_flap = body_local[:, 1] - (pack['flap'][1][1] - 0.003)
    shade -= 45 * box * (below_flap > 0) * (1 - _smooth(0.0, 0.012, below_flap))
    clip = flap & (np.abs(flap_local[:, 0] - pack['flap'][1][0] / 2) < 0.013) & (flap_local[:, 1] > pack['flap'][1][1] - 0.018) & (flap_local[:, 2] > pack['flap'][1][2] - 0.004)
    layer = np.where(clip, export.LAYERS['metal2'], layer)
    clip_rim = clip & ((np.abs(np.abs(flap_local[:, 0] - pack['flap'][1][0] / 2) - 0.011) < 0.002) | (flap_local[:, 1] > pack['flap'][1][1] - 0.004))
    shade = np.where(clip, np.where(clip_rim, 198, 150), shade)
    height += 0.0012 * clip
    grime += 0.4 * mine * (normals[:, 2] < -0.5)
    if opened is not None:
        shade *= 1.0 - AO_DARK * (1.0 - np.clip(opened, 0.0, 1.0))
    mottle = texture.grain(points, 0.03, seed=5) - 0.5
    fine = texture.grain(points, 0.004, seed=13) - 0.5
    shade += wear * (22 * mottle + 8 * fine)
    shade -= wear * 26 * np.clip(grime, 0, 1) * (0.5 + texture.grain(points, 0.012, seed=49))
    return np.clip(np.round(shade), texture.SHADES[0], texture.SHADES[1]).astype(int), layer, height


def belt_normals(v, f, roles):
    """A unit normal per vertex of the apron piece, each role lit as its own surface: the strap's and the apron's
    edges crease."""
    normals = np.tile([0.0, 0.0, 1.0], (len(v), 1))
    for k in range(len(BELT_ROLES)):
        mine = roles == k
        if mine.any():
            used = np.unique(f[mine])
            normals[used] = export.vertex_normals(v, f[mine])[used]
    return normals


def laid_belt(xatlas, v, f, roles, bones, pack, wear=0.5, ao=None):
    """The apron piece laid out and coloured, as `laid_part` does a shirt's part; `pack` where its pack lies
    (`apron`), `ao` how open each vertex lies."""
    normals = belt_normals(v, f, roles)
    mapping, laid, uvs, side = texture.laid_out(xatlas, v, f, 1024)
    span = texture.texel_span(v[mapping], laid, uvs, side)
    covered, points, owner, opened = texels(v[mapping], laid, uvs, side, (np.ones(len(v)) if ao is None else ao)[mapping])
    face_normals = _unit(np.cross(*(v[mapping][laid[:, k]] - v[mapping][laid[:, 0]] for k in (1, 2))))
    centre = np.asarray(bones['belt_g'], float)[:3, 3]
    bottom = centre[2] - STRAP[0] / 2
    apron_v = v[np.unique(f[roles == BELT_ROLES.index('apron')])]
    hem = bottom - float(apron_v[:, 2].min()) - HEM_WAVE / 2  # under the folds' middle: `paint_belt` waves it
    shade, layer, height = paint_belt(points.reshape(-1, 3), roles[np.maximum(owner, 0)].reshape(-1),
                                      face_normals[np.maximum(owner, 0)].reshape(-1, 3), centre, bottom, hem, pack, wear, opened.reshape(-1))
    shade, layer, height = (a.reshape(side, side) for a in (shade, layer, height))
    _, shade, layer = texture.spread(covered, shade, layer, passes=None)
    return {'v': v[mapping], 'f': laid, 'uv': uvs, 'n': normals[mapping], 'tint': (shade, layer), 'relief': relief(height, covered, span),
            'rough': np.full((side, side), ROUGH), 'span': span}
