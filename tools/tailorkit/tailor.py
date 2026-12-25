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
authoring default has it for shallow detail. What leaves the body's silhouette is built beside the shells from simple
shapes laid on them: the hoodie's hood bunched round the neck (`hood`), the bib apron (`bib`, a skin on the neck slot
weighted to the chest, the pelvis and the thighs) and the utility belt with its pouches, bottles and towel (`utility`).
A coat's skirt or a plate stays with generation.
"""
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
import scipy.sparse.csgraph
import scipy.spatial

from tools.robes import mesh_ops

from tools.armorkit import bake, bodyskin, export, lanyard, logo, measure, reduce, registry, seams, split, texture
from tools.armorkit import ends as shaping  # armorkit's end shaping; `bake.ends` is the seam gate
from tools.armorkit.registry import require

from . import design

REPO = Path(__file__).resolve().parents[2]
TIER = {'default': 1, 'ankle': 2, 'wrist': 0}  # every end is cloth (`seams.TIER_OFFSETS`) but the ankles, where the trousers hang over the
# shoes, and the wrists, skin-tight: a knit sleeve over a glove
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
UNTANGLE = 60  # rounds at most a shell's folds are smoothed out over
DRAPE = 40  # rounds the shell is evened over its neighbours: cloth lies across the hollows between muscles
SMOOTH = 6  # rounds the offset directions are evened over their neighbours: a crease's normals would fold the shell
PLATEAU = 0.012  # metres from a joint plane an end stands fully on its envelope, before it blends back over `BLEND`
DOME_MIDDLE = 0.7  # of the envelope's radius: a point of an over end nearer the axis than this is its dome's middle
STRETCH = 2.0  # times at the most an under end is stretched past its plane to reach the contract's overlap
FOOT_STRETCH = 30.0  # and a boot's: its shaft, under the trouser leg; the Human female's bare foot runs only 1.5 cm past
# her ankle's plane, short of the 5.9 cm the contract asks (2026-12-05, every body)
ROOM = 300  # triangles a part cut from the body keeps free under its budget (`bake.BUDGET`): a body part denser than that
# is reduced first (`reduce.reduce`, its ends kept), as the Human female's pelvis is (8,132 against 5,800)
DEEPER = 0.004  # metres an under end runs past the plane beyond the contract's overlap
SET_IN = 3  # rounds a set-in sleeve's deepening eases in from where the chest hides it (`shirt`)
BLEND = 0.06  # metres from a joint plane over which an end is brought to its envelope
MARGIN = 0.004  # metres an over end stands outside the envelope and an under end inside it: a coarse end's section, read between its rings, lies up to a millimetre nearer
SLEEVE = 0.6  # of the upper arm from the shoulder joint to the elbow: where a short sleeve's hem lies. 0.45 until 2026-12-23, read off the street vendor's
# sheet and kept by every kind after it: measured from the joint, which lies inside the shoulder, it left a sleeve that ended on the shoulder's own curve
# (user: "many of our procedural short-sleeved outfits have the sleeves a bit too short", then "fix the vendor and any others")
CUFF = 0.032  # metres of the sleeve above its hem turned up as a cuff
CUFF_OUT = 0.0025  # metres the cuff stands over the sleeve
ROLL = (0.050, 0.007)  # metres: a long sleeve rolled up to the elbow, how tall its roll and how far it stands over the sleeve
CUFF_EASE = 0.006  # metres the cuff's upper edge takes to stand out
COLLAR = (0.012, 0.021)  # metres the collar stands up from the neckline at the throat and at the nape: higher, it rode up to the jaw as the head bowed (2026-12-05)
COLLAR_OFF = 0.007  # metres its top stands off the neck
COLLAR_THICK = 0.003
OPEN = (0.050, 0.115, 0.25)  # an open neck: metres either side of the middle the V is wide at the neck, how far down it
# reaches (to the second button), and its collar's height at the throat as a share of a buttoned one's
CHAIN = (0.032, 0.0011)  # a chain on the bare chest: metres it hangs below the neck at the middle, and its half width
LEVEL = (np.radians(14), 0.02, np.radians(1))  # a shirt's neckline made even (`levelled`): over how much of the way round, how
# far down the shirt goes with it (metres), and the least way round between two of its points
NECK_ROOM = 0.011  # metres the neckline stands off the neck: room for the neck to turn in it
CAP_DEPTH = 0.5  # an under end's cap runs in this share of its rim's mean radius past its rim, `CAP_MOST` at most
CAP_MOST = 0.03
RINGS = 4  # rings of a cap
NUDGE = (0.0, 0.001, -0.001, 0.002, -0.002, 0.003, -0.003)  # metres a sleeve's cut is moved, in turn, until it is clean (`cut_round`)
TUCK = 0.004  # metres an under end is drawn back inside the part over it
TUCK_ROUNDS = 12
GRAIN = 0.0021  # metres of surface a cloth texel spans at most (`texture.TEXEL` is the generated outfits')
SLOT_LIMIT = {'chest': 1024, 'bicep': 512, 'pelvis': 1024, 'leg': 1024, 'shin': 1024, 'foot': 512, 'fore': 512, 'hand': 512}  # texels a side of a part's cloth: a sleeve shares its texture with the arm's skin
ROLES = ('shell', 'cuff', 'hem', 'dome', 'cap', 'collar', 'skin', 'sole', 'hood', 'tie', 'pad', 'rag')  # appended only: the indices are kept
HEM_SHADE = 0.9  # the shade the shirt's hem turns under at, past the waist, against its cloth's
INSIDE_SHADE = 0.6  # what is seen only up a gap (domes, caps, a hem's underside) is drawn this much of its cloth's shade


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


def draped(shell, base, ways, faces, gap, rounds=DRAPE, rate=0.5, bridge=BRIDGE):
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
    for _ in range(bridge):
        felt += 0.5 * (middles(felt) - felt)
        felt -= 0.53 * (middles(felt) - felt)
    for _ in range(rounds):
        points += rate * ((middles(points) - points) * way).sum(axis=1)[:, None] * way  # along its way only: an edge stays put
        off = np.minimum(((points - felt) * way).sum(axis=1) - gap, ((points - under) * way).sum(axis=1) - CLEAR)
        points -= np.minimum(off, 0.0)[:, None] * way
    return points[place]


def flipped(points, base, faces):
    """Per face, whether pushing the body's points `base` to `points` turned it over: the shell folded on itself."""
    a, b = (np.cross(p[faces[:, 1]] - p[faces[:, 0]], p[faces[:, 2]] - p[faces[:, 0]]) for p in (np.asarray(points, float), np.asarray(base, float)))
    return (a * b).sum(axis=1) <= 0


def untangled(points, base, ways, faces, gap, rounds=UNTANGLE):
    """`points` (a shell of the body's points `base`) with its folds smoothed out: where a face was turned over (a
    groove narrower than the cloth's stand-off, the spine's or an armpit's), it and the points round it are drawn to
    the middle of the points beside them, every way, until none is, and kept `CLEAR` off the body. A fold showed as
    a crease down the back and under the arms in the client (2026-12-05)."""
    faces = np.asarray(faces, int)
    place = mesh_ops.weld_ids(base, split.WELD)
    count = int(place.max()) + 1
    first = np.zeros(count, int)
    first[place[::-1]] = np.arange(len(place))[::-1]
    shell, under, way = np.asarray(points, float)[first].copy(), np.asarray(base, float)[first], _unit(np.asarray(ways, float)[first])
    welded = place[faces]
    pairs = welded[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    pairs = np.unique(np.sort(pairs[pairs[:, 0] != pairs[:, 1]], axis=1), axis=0)
    degree = np.bincount(pairs.ravel(), minlength=count).astype(float)
    for _ in range(rounds):
        bad = flipped(shell, under, welded)
        if not bad.any():
            break
        near = np.zeros(count, bool)
        near[welded[bad].ravel()] = True
        for _ in range(2):  # and the points round them
            near[pairs[near[pairs[:, 0]], 1]] = True
            near[pairs[near[pairs[:, 1]], 0]] = True
        total = np.zeros_like(shell)
        np.add.at(total, pairs[:, 0], shell[pairs[:, 1]])
        np.add.at(total, pairs[:, 1], shell[pairs[:, 0]])
        middle = total / np.maximum(degree, 1)[:, None]
        shell[near] += 0.5 * (middle[near] - shell[near])
        off = ((shell - under) * way).sum(axis=1)
        shell += np.maximum(CLEAR - off, 0.0)[:, None] * way
    return shell[place]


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


def loops(vertices, faces, touching=False):
    """The open edges of a surface as closed loops of vertex numbers, the points at one place being one, each running
    the way its faces run it (the surface on its left seen from outside). With `touching`, two loops may meet in a
    point (two holes of a body's part that touch: the Elf female's pelvis without its lining, 2026-12-17), and each is
    given alone, passing no point twice; without it such a point is refused."""
    faces = np.asarray(faces, int)
    place = mesh_ops.weld_ids(vertices, split.WELD)
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    welded = place[edges]
    _, inverse, counts = np.unique(np.sort(welded, axis=1), axis=0, return_inverse=True, return_counts=True)
    single = counts[inverse.reshape(-1)] == 1
    onward = {}
    for (a, b), (raw, _) in zip(welded[single].tolist(), edges[single].tolist()):
        require(touching or a not in onward, 'A point of the surface has two open edges leaving it: it is no single sheet there')
        onward.setdefault(a, []).append((b, raw))
    found = []
    for start in list(onward):
        while onward[start]:
            path, loop, at = [start], [], start  # the places passed, and the vertex each edge taken leaves
            while True:
                require(onward.get(at), 'An open edge of the surface does not come round to where it began')
                at, raw = onward[at].pop(0)
                loop.append(raw)
                if at not in path:
                    path.append(at)
                    continue
                back = path.index(at)  # round to a place already passed: that much is a loop of its own
                found.append(np.array(loop[back:]))
                del path[back + 1:], loop[back:]
                if not loop:
                    break
    return found


def unpinched(vertices, faces, rounds=6):
    """Per face of `faces`, whether it is kept: not where the surface's open edge passes a point twice (a cut that
    touched itself there). Each round drops every face round such a point, and what that cuts off, until the edge
    runs once through every point it reaches."""
    faces = np.asarray(faces, int)
    total, alive = len(faces), np.arange(len(faces))
    place = mesh_ops.weld_ids(vertices, split.WELD)
    for _ in range(rounds):
        edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
        welded = place[edges]
        _, inverse, counts = np.unique(np.sort(welded, axis=1), axis=0, return_inverse=True, return_counts=True)
        open_from = welded[counts[inverse.reshape(-1)] == 1][:, 0]
        twice = np.flatnonzero(np.bincount(open_from, minlength=int(place.max()) + 1) > 1)
        if not len(twice):
            break
        keep = ~np.isin(place[faces], twice).any(axis=1)
        faces, alive = faces[keep], alive[keep]
        labels, _ = mesh_ops.islands(vertices, faces)
        keep = labels == np.bincount(labels).argmax()
        faces, alive = faces[keep], alive[keep]
    return np.isin(np.arange(total), alive)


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


def cut_round(vertices, faces, columns, point, normal, kept, where):
    """`clipped` on a plane across a limb, with the one loop its cut leaves open: (vertices, columns, near, far, rim),
    `kept` ('near' or 'far') the side that is open there alone. A plane passing almost through a point of the body cuts
    the edges round it all at one place, where the loop touches itself: it is moved `NUDGE` along the limb until its
    loop is clean."""
    for by in NUDGE:
        cut_v, cut_c, near, far = clipped(vertices, faces, columns, point + by * seams.unit(normal), normal)
        try:
            rims = loops(cut_v, near if kept == 'near' else far)
        except ValueError:
            continue
        if len(rims) == 1:
            return cut_v, cut_c, near, far, rims[0]
    raise ValueError(f'{where}: the limb is not cut in one clean loop there')


def shaped(points, point, normal, ring, under, blend=BLEND, margin=MARGIN, keep=None, fade=None):
    """`points` with those within `blend` of a joint plane brought to its envelope `ring` (16 radii about the joint's
    axis, `seams.frame`): an under end no farther out than `margin` inside it, an over end no nearer in than `margin`
    outside it, fully at the plane and less with the distance from it (one smooth slope). `keep` flags points left
    as they are. `fade` (metres), on an under end, lets points on the part's own side of the plane farther out than
    the envelope by up to it go less and less: a boot's toe in front of the ankle is the boot's, not the ankle's end."""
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
    if fade is not None and under:
        weight = weight * np.where(height > 0, 1.0 - _smooth(target + 0.005, target + fade, radius), 1.0)
    # an over end's dome past the plane is drawn in toward the axis: only its rim is brought out, not its middle; short
    # of the plane all of it is (a trouser leg's hem round the heel the ankle's ring holds, 2026-12-05)
    # and so is the first of the dome, within `PLATEAU` past it, but for its very middle: on a coarse end the faces from
    # the last point before the plane to the first past it are what is measured short of it
    wrong = (radius > target) if under else (radius < target) & ((radius > DOME_MIDDLE * target) | (height < PLATEAU) & (radius > 0.3 * target))
    if keep is not None:
        wrong &= ~np.asarray(keep, bool)
    moved = np.where(wrong, radius + weight * (target - radius), radius)
    scale = np.where(radius > 1e-9, moved / np.maximum(radius, 1e-9), 1.0)
    points[wrong] = point + height[wrong, None] * normal + (flat[wrong] * scale[wrong, None]) @ np.stack([u, w])
    return points


def flared(points, point, normal, ring, reach):
    """`points` of an under end drawn out (never in) to `ring` (16 radii about the joint's axis): fully about the plane,
    less with the distance below it, none `reach` below it (one smooth slope); and less again past it, none
    3 `PLATEAU` past it, so the run inside the part over it stays as deep as the contract has it."""
    points = np.array(points, float)
    normal = seams.unit(normal)
    u, w = seams.frame(normal)
    relative = points - point
    height = relative @ normal  # below zero: past the plane, inside the part over it
    flat = np.stack([relative @ u, relative @ w], axis=1)
    radius = np.linalg.norm(flat, axis=1)
    target = seams.around(ring, np.arctan2(flat[:, 1], flat[:, 0]) % (2 * np.pi))
    t = np.clip(1.0 - height / reach, 0.0, 1.0) * np.clip((height + 3 * PLATEAU) / (2 * PLATEAU), 0.0, 1.0)
    weight = t * t * (3 - 2 * t)
    moved = np.where(radius < target, radius + weight * (target - radius), radius)
    scale = np.where(radius > 1e-9, moved / np.maximum(radius, 1e-9), 1.0)
    return point + height[:, None] * normal + (flat * scale[:, None]) @ np.stack([u, w])


def mask_eased(vertices, faces, mask, rounds=None):
    """1 at the points `mask` flags, easing to 0 toward the rest over `rounds` neighbours (`SET_IN`), inside the mask. The
    points at one place are one: eased apart, those at a seam of the arm's texture were drawn on by different amounts
    and the sleeve's head was torn open by up to 2.6 cm. The chest hid it until the yoke lifted the tear out (the Orc
    and Troll males' shoulders, 2026-12-22)."""
    place = mesh_ops.weld_ids(vertices, split.WELD)
    count = int(place.max()) + 1
    share = np.ones(count)
    np.minimum.at(share, place, np.asarray(mask, float))
    welded = place[np.asarray(faces, int)]
    pairs = np.unique(np.concatenate([welded[:, [0, 1]], welded[:, [1, 2]], welded[:, [2, 0]]]), axis=0)
    pairs = np.unique(np.concatenate([pairs, pairs[:, ::-1]]), axis=0)
    beside = np.maximum(np.bincount(pairs[:, 0], minlength=count), 1)
    for _ in range(SET_IN if rounds is None else rounds):
        share = np.minimum(share, np.bincount(pairs[:, 0], weights=share[pairs[:, 1]], minlength=count) / beside)
    return share[place]


def tucked(points, ways, mask, over, depth=TUCK, rounds=TUCK_ROUNDS):
    """`points` with those `mask` flags drawn back along their `ways` until they lie `depth` inside the closed surface
    `over` (vertices, faces): an under end that stood out of the part over it. Returns (points, still out)."""
    points = np.array(points, float)
    mask = np.asarray(mask, bool)
    step = 0.003
    for _ in range(rounds):
        probe = points[mask] + depth * _unit(ways[mask])  # a point inside by `depth` stays inside with this much room
        out = wound(probe, *over) < 0.5
        if not out.any():
            break
        index = np.flatnonzero(mask)[out]
        points[index] -= step * _unit(ways[index])
    probe = points[mask] + depth * _unit(ways[mask])
    return points, int((wound(probe, *over) < 0.5).sum())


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


HOOD_ROLL = ((0.005, 0.018), (0.028, 0.058))  # metres: the hood's roll round the neck, half thick and tall, at the throat and at the nape
HOOD_AROUND, HOOD_SECTION = 56, 10
HOOD_BAG = (0.150, 0.050, 0.040)  # metres: the hood gathered under the roll across the top of the back, half wide, half tall and thick at the most (not hanging down it: user 2026-12-05)
HOOD_RINGS, HOOD_TURNS = 11, 36
HOOD_OFF = 0.003  # metres it lies off the shirt


def hood(build, worn, reach, pivot, neckline):
    """Add the hoodie's hood to the chest's `build`, over the shirt `worn` ((vertices, faces)): a soft roll round the
    neck outside the collar, thin at the throat and thickest at the nape, and the hood itself bunched on the upper back
    below it, a soft teardrop of cloth with its folds running down from the roll. Each a closed surface wound out."""
    around = np.arange(HOOD_AROUND) * 2 * np.pi / HOOD_AROUND  # 0 straight ahead (+y), a quarter turn to the right (+x)
    out = np.stack([np.sin(around), np.cos(around), np.zeros(HOOD_AROUND)], axis=1)
    rel = neckline - pivot
    turns = np.arctan2(rel[:, 0], rel[:, 1]) % (2 * np.pi)
    top = np.full(HOOD_AROUND, -np.inf)
    np.maximum.at(top, (turns / (2 * np.pi) * HOOD_AROUND).astype(int) % HOOD_AROUND, neckline[:, 2])
    top = np.where(np.isfinite(top), top, np.nanmax(np.where(np.isfinite(top), top, np.nan)))
    for _ in range(4):
        top = (np.roll(top, 1) + 2 * top + np.roll(top, -1)) / 4
    nape = (0.5 - 0.5 * np.cos(around)) ** 0.6  # 0 at the throat, 1 at the nape: thick round the sides too, on the shoulders
    half = HOOD_ROLL[0][0] + (HOOD_ROLL[1][0] - HOOD_ROLL[0][0]) * nape
    tall = HOOD_ROLL[0][1] + (HOOD_ROLL[1][1] - HOOD_ROLL[0][1]) * nape
    middle = top + COLLAR[0] * 0.3 - 0.25 * tall * nape  # over the collar at the throat; at the nape lying down on it
    radial = np.zeros(HOOD_AROUND)
    for z in (middle - tall / 2, middle, middle + tall / 2):
        radial = np.maximum(radial, reach(around, z))
    centre_r = radial + COLLAR_OFF + COLLAR_THICK + HOOD_OFF + half
    section = np.arange(HOOD_SECTION) * 2 * np.pi / HOOD_SECTION
    lumpy = 1 + 0.16 * np.sin(around * 5 + 0.7) + 0.09 * np.sin(around * 11 + 2.0) + 0.05 * np.sin(around * 19 + 0.3)  # cloth bunched, not a tube
    rings = []
    for phi in section:
        r = centre_r + half * lumpy * np.cos(phi) * (1 + 0.25 * nape * (np.cos(phi) > 0))  # spread out over the shoulders
        z = middle + tall / 2 * lumpy * np.sin(phi) * (0.65 if np.sin(phi) < 0 else 1.0)  # lying flatter on them underneath
        rings.append(build.ring(np.column_stack([pivot[0] + r * out[:, 0], pivot[1] + r * out[:, 1], z])))
    faces = []
    for k in range(HOOD_SECTION):
        a, b = rings[k], rings[(k + 1) % HOOD_SECTION]
        for i in range(HOOD_AROUND):
            j = (i + 1) % HOOD_AROUND
            faces += [(a[i], a[j], b[i]), (a[j], b[j], b[i])]
    _wound_out(build, faces, 'hood')
    # the hood down the back: a teardrop laid on the shirt, its top under the roll
    width, height, thick = HOOD_BAG
    back_top = float(np.interp(np.pi, around, middle)) + 0.15 * float(np.interp(np.pi, around, tall))  # its crown up in the roll
    centre_z = back_top - height
    rho = np.linspace(0.0, 1.0, HOOD_RINGS)[1:]
    turn = np.arange(HOOD_TURNS) * 2 * np.pi / HOOD_TURNS  # 0 to the wearer's right, a quarter turn up
    upper = 0.5 + 0.5 * np.sin(turn)
    x = pivot[0] + width * (0.70 + 0.30 * upper)[None, :] * rho[:, None] * np.cos(turn)[None, :]
    z = centre_z + height * rho[:, None] * np.sin(turn)[None, :]
    origins = np.stack([x, np.full_like(x, pivot[1] - 0.6), z], axis=-1).reshape(-1, 3)
    distance, _ = lanyard.hits(origins, np.tile([0.0, 1.0, 0.0], (len(origins), 1)), *worn)
    surface = origins[:, 1] + distance
    surface = np.where(np.isfinite(surface), surface, np.nanmin(surface)).reshape(x.shape)
    # the cloth bridges the shirt's hollows (the spine's groove): each point stands out as far as its neighbours round
    padded = np.pad(surface, ((0, 0), (1, 1)), mode='wrap')
    surface = np.minimum(surface, np.minimum(padded[:, :-2], padded[:, 2:]))
    lying = surface - HOOD_OFF  # back is -y
    swell = (1 - rho[:, None] ** 2) ** 0.5 * (0.85 + rho[:, None] * (0.65 * upper - 0.30)[None, :])  # fullest at its crown, under the roll
    # its folds run down from the roll, uneven, fading toward the point at its bottom
    across = (x - pivot[0]) / width
    folds = (0.22 * np.sin(across * 9.0 + 0.8 + 1.5 * np.sin(z * 40.0)) + 0.10 * np.sin(across * 17.0 + 2.1)) * (0.3 + 0.7 * upper)[None, :]
    outer_y = lying - thick * swell * (1 + folds)
    inner = np.stack([x, lying, z], axis=-1)
    outer = np.stack([x, outer_y, z], axis=-1)
    edge = build.add_points(inner[-1])  # the rim, shared by both sides
    o = np.vstack([build.add_points(outer[:-1].reshape(-1, 3)).reshape(len(rho) - 1, HOOD_TURNS), edge[None]])
    n = np.vstack([build.add_points(inner[:-1].reshape(-1, 3)).reshape(len(rho) - 1, HOOD_TURNS), edge[None]])
    poles = build.add_points([[pivot[0], float(outer_y[0].mean()), centre_z], [pivot[0], float(lying[0].mean()), centre_z]])
    faces = []
    for grid, pole in ((o, poles[0]), (n, poles[1])):
        faces += [(pole, grid[0][j], grid[0][(j + 1) % HOOD_TURNS]) for j in range(HOOD_TURNS)]
        for r in range(len(grid) - 1):
            for j in range(HOOD_TURNS):
                k = (j + 1) % HOOD_TURNS
                faces += [(grid[r][j], grid[r + 1][j], grid[r + 1][k]), (grid[r][j], grid[r + 1][k], grid[r][k])]
    _wound_out(build, faces, 'hood')


def _wound_out(build, faces, role):
    """Add `faces` as one closed piece of `role` to `build`, each wound to face out of it."""
    faces = np.asarray(faces, int)
    v = np.concatenate(build.v)
    a, b, c = (v[faces[:, k]] - v[faces].reshape(-1, 3).mean(axis=0) for k in range(3))
    if np.einsum('ij,ij->i', a, np.cross(b, c)).sum() < 0:
        faces = faces[:, ::-1]
    build.add_faces(faces, role)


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


def levelled(points, rim, reach, pivot):
    """(`points`, a shirt's, with its neckline `rim` (points of it, in order round the neck) made an even line about the
    neck, that line, how far in height the edge lay off it): height and room off the neck each evened over `LEVEL[0]` of the way
    round, the points kept in one order round the neck, and the shirt within `LEVEL[1]` drawn along with its edge. Cut
    where the shell comes near the neck, the edge steps down and up again wherever the chest's few faces behind the neck
    turn (2 to 5 mm off an even line), and doubles back at a sharp step: the collar standing on it had dark notches along
    its foot and a slit up it, and looked parted from the shirt (user, 2026-12-22)."""
    rim = np.asarray(rim, float)
    rel = rim - pivot
    angle, radius = np.arctan2(rel[:, 0], rel[:, 1]), np.hypot(rel[:, 0], rel[:, 1])
    wrapped = lambda a: (a + np.pi) % (2 * np.pi) - np.pi
    length = np.linalg.norm(np.roll(rim, -1, axis=0) - rim, axis=1)
    weight = np.exp(-0.5 * (wrapped(angle[:, None] - angle[None]) / LEVEL[0]) ** 2) * ((length + np.roll(length, 1)) / 2)[None]
    weight /= weight.sum(axis=1, keepdims=True)
    height, room = weight @ rim[:, 2], weight @ (radius - reach(angle, rim[:, 2]))
    turn = 1.0 if wrapped(np.roll(angle, -1) - angle).sum() > 0 else -1.0
    run = np.concatenate([[0.0], np.cumsum(wrapped(np.diff(angle) * turn))])
    round_ = np.concatenate([run - 2 * np.pi, run, run + 2 * np.pi])  # three times round, so its start is no end
    round_ = (np.maximum.accumulate(round_) + np.minimum.accumulate(round_[::-1])[::-1]) / 2
    for _ in range(200):
        short = np.maximum(LEVEL[2] - np.diff(round_), 0.0) / 2
        if short.max() < 1e-6:
            break
        round_[:-1] -= short
        round_[1:] += short
    at = angle[0] + turn * round_[len(run):2 * len(run)]
    out = reach(wrapped(at), height) + np.maximum(room, 0.6 * NECK_ROOM)
    even = np.stack([pivot[0] + out * np.sin(at), pivot[1] + out * np.cos(at), height], axis=1)
    away, nearest = scipy.spatial.cKDTree(rim).query(points)
    return points + (1 - _smooth(0.0, LEVEL[1], away))[:, None] * (even - rim)[nearest], even, float(np.abs(height - rim[:, 2]).max())


def collar(build, rim, reach, pivot, opened=False):
    """The collar's faces on `build`, standing up from the neckline `rim` (points, run as the shirt's faces run it)
    about the neck `reach` reads: its outside rising `COLLAR` (lower at the throat) to a rolled top `COLLAR_OFF` off
    the neck, its inside coming back down, and under it a lip turned in into the neck, where the neck hides it as it turns.
    `opened`, unbuttoned at the top: the collar falls to `OPEN[2]` of its height at the throat, laid open."""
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
    if opened:
        tall = tall * (OPEN[2] + (1 - OPEN[2]) * _smooth(np.radians(20), np.radians(60), np.abs(angle)))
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


def wound(points, vertices, faces):
    """The winding number of a body's part about each point (`measure.winding`: 1 inside, 0 outside), read of the whole
    surface and of each of its pieces alone, the greatest of them. A part is a closed solid, and of one piece the two
    are the same; the Human female's pelvis is two, its skin and a lining inside it turned inside out (2,538 of its
    8,132 faces, body c8), and inside it the two cancel: nothing was read as inside her pelvis, so her shirt's waist
    was never an end and her thighs' tops lay bare (the office worker, 2026-12-16; under an apron it was not seen)."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    whole = measure.winding(points, vertices, faces)
    labels, _ = mesh_ops.islands(vertices, faces, split.WELD)
    if labels.max() == 0:
        return whole
    for label in range(labels.max() + 1):
        whole = np.maximum(whole, measure.winding(points, vertices, faces[labels == label]))
    return whole


def unlined(vertices, faces):
    """Per face of a body's part, whether it is of the part's skin: not of a piece turned inside out (one whose volume,
    read by its faces' winding, is negative), the lining `wound` tells of. A garment cut from the lining too stood it
    off inward as cloth: a third of the Human female's trousers' seat was lining, its edge a second, ragged hem."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    labels, _ = mesh_ops.islands(vertices, faces, split.WELD)
    a, b, c = (vertices[faces[:, k]] for k in range(3))
    volume = np.bincount(labels, weights=np.einsum('ij,ij->i', a, np.cross(b, c)))
    return volume[labels] > 0 if (volume > 0).any() else np.ones(len(faces), bool)


def inside(part, neighbours):
    """Per face of a body part (a closed solid), whether its middle lies inside one of `neighbours`, the body's parts
    beside it: the part's cap at a joint, or its skin under a neighbour's overlap. The rest is what is seen."""
    middles = np.asarray(part['v'], float)[np.asarray(part['f'], int)].mean(axis=1)
    hidden = np.zeros(len(middles), bool)
    for vertices, faces in neighbours:
        hidden |= wound(middles, np.asarray(vertices, float), np.asarray(faces, int)) > 0.5
    return hidden


def cuff_share(points, height, rim, tall):
    """Per point of a sleeve, 0-1 how far it stands out with its cuff: in full from the hem up to `tall` over it (`height`:
    metres past the hem's plane, below zero toward the shoulder), easing off over `CUFF_EASE` above that, and not at all
    below the hem. The hem's own points (`rim`; none for a sleeve that is not cut) and their copies on a texture seam
    stand out in full whatever their height says: they lie on the plane to a rounding either way, and read by
    `height <= 0` alone near half of them (36 of the Human male's 83) stood no cuff out, the hem's line stepping 2.5 mm
    from point to point; where a seam's two copies fell either side, the sleeve stood open (the Large Human male's at
    0.6, 2.5 mm by 15: `gaping`, 2026-12-23)."""
    t = np.clip((np.asarray(height, float) + tall) / CUFF_EASE, 0.0, 1.0)
    on_hem = np.zeros(len(points), bool)
    if rim is not None and len(rim):
        place = mesh_ops.weld_ids(points, split.WELD)
        on_hem = np.isin(place, place[np.asarray(rim, int)])
    return t * t * (3 - 2 * t) * ((np.asarray(height, float) <= 0) | on_hem)


def shirt(bones, skin, own, contract, body, sleeve=SLEEVE, tier=TIER, hooded=True, sleeve_end='cuff', neck='buttoned', set_in=False):
    """{'chest', 'bicepl', 'bicepr'}: the work shirt on one body, each part {'v', 'f', 'role'} in body space (an upper
    arm also the body's texture coordinates and normals on its skin, `skin_uv` and `skin_n`), and the measures of its
    making. `skin` is the body's parts (`measure.body`), `own` reads a part with its normals and textures
    (`bodyskin.body_part`).

    A body's part is a closed solid, capped inside the parts beside it, so its shell is closed too: the chest's caps
    pushed out are the domes the contract asks of an over end, past the waist into the trousers and past each
    shoulder into the sleeve, and the upper arm's cap is its under end, rounded in inside the chest. Only the neck is
    opened, where the chest's skin comes out from under the body's neck, for the collar. `hooded`: the hoodie worn
    under it shows as its hood bunched round the neck and down the back (`hood`). `sleeve_end`: the sleeve's end, a cuff turned
    up (`CUFF`) or a long sleeve rolled up (`ROLL`, thicker and taller), or `long`: the sleeve is the whole upper arm,
    its end at the elbow an over end of the contract's (drawn to the join and held out of its envelope, its cap the
    dome into the forearm's sleeve, `long_sleeves`), and no skin is left on the part. `set_in`: a sleeve's head is drawn on deeper
    under the chest only where the body's chest hides it, and what is seen of it keeps the arm's own round top; without
    it the whole head is stretched, which on the Human female (her arm's top 2.8 cm past the joint, 5.5 asked) stood
    6 cm up in a point over the shirt's shoulder (user, 2026-12-16: "the female biceps have a sharp point at the top")."""
    made, notes = {}, {}
    part = lambda token: (np.asarray(skin[token][0], float), np.asarray(skin[token][1], int))
    chest = own('chest')
    capped = inside(chest, [part(token) for token in ('pelvis', 'bicepl', 'bicepr')])
    ways = smooth_ways(chest['v'], chest['f'], chest['n'])
    arms = np.zeros(len(chest['v']))  # how far into an upper arm each point lies: the chest is drawn in there
    for token in ('bicepl', 'bicepr'):
        arms = np.maximum(arms, wound(chest['v'], *part(token)))
    loose = LOOSE['chest'] + (SHOULDER_LOOSE - LOOSE['chest']) * np.clip(arms, 0.0, 1.0)
    shell = draped(chest['v'] + loose[:, None] * ways, chest['v'], ways, chest['f'], GAP['chest'])
    shell = untangled(shell, chest['v'], ways, chest['f'], GAP['chest'])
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
    keep = unpinched(cut_v, kept)  # a neckline that touched itself (pmh2, 2026-12-05) is opened a face wider there
    kept, source = kept[keep], source[keep]
    rims = loops(cut_v, kept)
    require(len(rims) == 1, f'{body}: the chest opens {len(rims)} times round the neck, not once')
    off_even = None
    if not hooded:  # under a hood the collar's foot is not seen
        cut_v, _, off_even = levelled(cut_v, cut_v[rims[0]], reach, pivot)
    build = Builder()
    build.add_points(cut_v)
    build.add_faces(kept[~capped[source]], 'shell')
    build.add_faces(kept[capped[source]], 'dome')
    notes_collar = collar(build, cut_v[rims[0]], reach, pivot, opened=neck == 'open')
    if off_even is not None:
        notes_collar['neckline off even'] = round(off_even, 4)
    if hooded:
        v, f, role = build.mesh()
        hood(build, (v, f[np.isin(role, [ROLES.index('shell'), ROLES.index('collar')])]), reach, pivot, cut_v[rims[0]])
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
        long = sleeve_end == 'long'
        if long:  # the whole upper arm: nothing is cut, and no skin is left below a hem
            v, near, far, rim = np.asarray(arm['v'], float), np.asarray(arm['f'], int), np.zeros((0, 3), int), None
            normals, uv = _unit(arm['n']), np.asarray(arm['uv'], float)
        else:
            columns = np.concatenate([ways, arm['n'], arm['uv']], axis=1)
            v, columns, near, far, rim = cut_round(arm['v'], arm['f'], columns, hem, along, 'near', f'{body} {token}')
            ways, normals, uv = _unit(columns[:, :3]), _unit(columns[:, 3:6]), columns[:, 6:8]
        height = (v - hem) @ along  # below zero: above the hem, toward the shoulder
        cuff_tall, cuff_out = (0.0, 0.0) if long else (CUFF, CUFF_OUT) if sleeve_end == 'cuff' else ROLL
        cuff = cuff_share(v, height, rim, cuff_tall)
        down = np.clip(((v - start) @ along) / (sleeve * float(np.linalg.norm(end - start))), 0.0, 1.0)
        loose = SLEEVE_LOOSE[0] + (SLEEVE_LOOSE[1] - SLEEVE_LOOSE[0]) * down ** 2
        if long:  # no open hem to stand off the arm: evenly full, and closing on the elbow's join
            loose = LONG_UPPER[0] + (LONG_UPPER[1] - LONG_UPPER[0]) * np.sin(np.pi * np.clip(down, 0.0, 1.0)) ** 2
        sleeve_v = draped(v + loose[:, None] * ways, v, ways, near, GAP['bicep'])
        sleeve_v = untangled(sleeve_v, v, ways, near, GAP['bicep'])
        sleeve_v = sleeve_v + (cuff_out * cuff)[:, None] * ways
        elbow_dome = np.zeros(len(near), bool)
        if long:  # its end at the elbow: drawn to the join and held out of its envelope, as a trouser leg's at the knee
            e_point, e_normal = seams.plane(bones, 'elbow', side)
            e_normal = seams.unit(e_normal)
            e_ring = np.asarray(seams.envelope(contract, 'elbow', body, tier, side))
            sleeve_v = shaped(sleeve_v, e_point, e_normal, e_ring + 2 * MARGIN, under=True, blend=JOIN_GATHER)
            sleeve_v = shaped(sleeve_v, e_point, e_normal, e_ring, under=False)
            beyond = (v[near].mean(axis=1) - e_point) @ e_normal
            axial = np.abs(_unit(np.cross(v[near[:, 1]] - v[near[:, 0]], v[near[:, 2]] - v[near[:, 0]])) @ e_normal) > 0.5
            elbow_dome = inside({'v': v, 'f': near}, [part('fore' + side)]) & ((beyond > 0) | axial)
        point, normal = seams.plane(bones, 'shoulder', side)
        normal = seams.unit(normal)
        # the end under the chest runs past the plane by the contract's overlap: what lies past it is drawn on deeper
        height_at = (sleeve_v - point) @ normal
        deepest = -float(height_at[np.unique(near)].min())
        wanted = float(seams.overlap(contract, 'shoulder', body, tier)) + DEEPER
        hidden = wound(v, *part('chest')) > 0.5  # under the body's chest: under the shirt's chest too
        if deepest < wanted:
            stretch = np.where(height_at < 0, height_at * (wanted / deepest - 1.0), 0.0)
            if set_in:  # only what is hidden, easing in over its neighbours
                stretch = stretch * mask_eased(v, near, hidden)
            sleeve_v = sleeve_v + stretch[:, None] * normal
        sleeve_v = shaped(sleeve_v, point, normal, np.asarray(seams.envelope(contract, 'shoulder', body, tier, side)), under=True)
        sleeve_v, out = tucked(sleeve_v, ways, np.isin(np.arange(len(v)), np.unique(near)) & hidden, over)
        cap = inside({'v': v, 'f': near}, [part('chest')])
        elbow_dome &= ~cap
        build = Builder()
        top = build.add_points(sleeve_v)
        cuffed = np.isin(near, np.flatnonzero(cuff > 0.5)).all(axis=1)
        build.add_faces(near[~cap & ~cuffed & ~elbow_dome], 'shell')
        build.add_faces(near[~cap & cuffed & ~elbow_dome], 'cuff')
        build.add_faces(near[cap], 'cap')
        if long:
            build.add_faces(near[elbow_dome], 'dome')
            mv, mf, role = build.mesh()
            skin_uv, skin_n = np.zeros((len(mv), 2)), np.zeros((len(mv), 3))
        else:
            arm_v = build.add_points(v)  # the body's arm, as it is, below the hem and turned in under it
            build.add_faces(arm_v[far], 'skin')
            build.add_faces(chain([build.ring(sleeve_v[rim]), build.ring(v[rim])]), 'hem')  # on copies: the hem creases
            mv, mf, role = build.mesh()
            skin_uv, skin_n = np.zeros((len(mv), 2)), np.zeros((len(mv), 3))
            skin_uv[arm_v], skin_n[arm_v] = uv, normals  # the body's own texture coordinates and authored normals on its skin
        made[token] = {'v': mv, 'f': mf, 'role': role, 'skin_uv': skin_uv, 'skin_n': skin_n}
        notes[token] = {'tuckedOut': out, 'faces': int(len(mf)), 'hemAt': round(float(sleeve * np.linalg.norm(end - start)), 4)}
    return made, notes


YOKE = (0.10, 0.06, 0.12, 0.03, 4)  # metres below a shoulder's joint its shape is read from; round the joint the chest is carried
# out in full, and to where that eases off; the most a point is carried; the rounds what is carried is evened over


YOKE_DOME = 12  # rounds a dome's points follow the yoke over them, and a turned face's points are eased at the most
YOKE_ARM = (0.02, 0.02)  # metres under and over a shoulder joint's height between which a sleeve's head comes to be carried in full


def _carried(part, lift, rounds):
    """`part`'s shell carried out along its own normals, and what is carried laid even: (its points before, its faces,
    their roles, each point's welded place, a point of each place, the places' points after, which places were
    carried, each place's neighbours over the shell as pairs, how many each has). `lift(points, shell, normals)`
    gives the shell's points to carry and the metres for each; the metres are evened over `rounds` first."""
    v, f, role = np.array(part['v'], float), np.asarray(part['f'], int), np.asarray(part['role'])
    shell_f = f[role == ROLES.index('shell')]
    shell = np.unique(shell_f)
    place = mesh_ops.weld_ids(v, split.WELD)
    count = int(place.max()) + 1
    normals = np.zeros((count, 3))
    across = np.cross(v[shell_f[:, 1]] - v[shell_f[:, 0]], v[shell_f[:, 2]] - v[shell_f[:, 0]])
    for corner in range(3):
        np.add.at(normals, place[shell_f[:, corner]], across)
    normals = _unit(normals)[place]
    need = np.zeros(count)
    for ids, metres in lift(v, shell, normals):
        np.maximum.at(need, place[ids], metres)
    # what the shell shares with a collar or a hem stays: the neckline of a narrow shoulder was carried off its collar
    need[place[np.unique(f[~np.isin(role, [ROLES.index(name) for name in ('shell', 'dome', 'cap')])])]] = 0.0
    ends = np.unique(np.concatenate([place[shell_f[:, [0, 1]]], place[shell_f[:, [1, 2]]], place[shell_f[:, [2, 0]]]]), axis=0)
    ends = np.concatenate([ends, ends[:, ::-1]])
    shares = np.maximum(np.bincount(ends[:, 0], minlength=count), 1)
    field, on = need.copy(), need > 0
    for _ in range(rounds):
        field[on] = ((field + np.bincount(ends[:, 0], weights=field[ends[:, 1]], minlength=count) / shares) / 2)[on]
    first = np.zeros(count, int)
    first[place[::-1]] = np.arange(len(place))[::-1]
    at = (v + field[place][:, None] * normals * np.isin(np.arange(len(v)), shell)[:, None])[first]
    for _ in range(rounds):  # each point half way to the middle of its neighbours on the shell
        middle = np.stack([np.bincount(ends[:, 0], weights=at[ends[:, 1], k], minlength=count) for k in range(3)], axis=1) / shares[:, None]
        at[on] = ((at + middle) / 2)[on]
    return v, f, role, place, first, at, on


def _followed(v, f, role, place, first, at, name):
    """(the faces of a part's shell and of what closes it, `name`; the closing's own places, not the shell's), the closing
    taken along in place in `at` as the shell round it went, evened from its rim in over `YOKE_DOME` rounds."""
    closing = f[np.isin(role, (ROLES.index('shell'), ROLES.index(name)))]
    links = np.unique(np.concatenate([place[closing[:, [0, 1]]], place[closing[:, [1, 2]]], place[closing[:, [2, 0]]]]), axis=0)
    links = np.concatenate([links, links[:, ::-1]])
    beside = np.maximum(np.bincount(links[:, 0], minlength=len(at)), 1)[:, None]
    went = at - v[first]
    under = np.zeros(len(at), bool)
    under[place[f[role == ROLES.index(name)]]] = True
    under[place[f[role == ROLES.index('shell')]]] = False
    for _ in range(YOKE_DOME):
        went[under] = (np.stack([np.bincount(links[:, 0], weights=went[links[:, 1], k], minlength=len(at)) for k in range(3)], axis=1) / beside)[under]
    at[under] += went[under]
    return closing, under


def _unturned(v, faces, place, at, free):
    """How many welded points are still of a face turned over, after the points of each such face (those `free` to go)
    went half way to their neighbours' middle, `YOKE_DOME` times at the most; `at` is changed in place."""
    count = len(at)
    links = np.unique(np.concatenate([place[faces[:, [0, 1]]], place[faces[:, [1, 2]]], place[faces[:, [2, 0]]]]), axis=0)
    links = np.concatenate([links, links[:, ::-1]])
    beside = np.maximum(np.bincount(links[:, 0], minlength=count), 1)[:, None]
    was = _unit(np.cross(v[faces[:, 1]] - v[faces[:, 0]], v[faces[:, 2]] - v[faces[:, 0]]))
    turned = np.zeros(count, bool)
    for _ in range(YOKE_DOME):
        now = np.cross(at[place[faces[:, 1]]] - at[place[faces[:, 0]]], at[place[faces[:, 2]]] - at[place[faces[:, 0]]])
        turned = np.zeros(count, bool)
        turned[place[faces[(_unit(now) * was).sum(axis=1) < 0.2]]] = True
        turned &= free
        if not turned.any():
            break
        middle = np.stack([np.bincount(links[:, 0], weights=at[links[:, 1], k], minlength=count) for k in range(3)], axis=1) / beside
        at[turned] = ((at + middle) / 2)[turned]
    return int(turned.sum())


def _short_of(points, normals, planes, offsets):
    """Metres from each of `points` along its normal to the hull `planes @ x <= offsets`; 0 where it never meets it."""
    along = normals @ planes.T
    room = np.where(along > 1e-6, (offsets[None, :] - points @ planes.T) / np.where(along > 1e-6, along, 1.0), np.inf).min(axis=1)
    return np.clip(np.where(np.isfinite(room), room, 0.0), 0.0, None)


def yoked(chest, sleeves, bones, yoke=YOKE):
    """`chest` and `sleeves` ({side: the sleeve's part}; all changed in place) with a dress shirt's shoulders carried
    out over its sleeves' heads: {side: (the chest's points carried, the most in metres, the sleeve's points carried,
    the most), 'turned': the points left of a face turned over}. The body's chest and upper arm meet in a notch, the
    arm's top a ball beside it, and a shirt cut from them part by part keeps the notch: the sleeve's head then reads
    as a puffed sleeve (user, 2026-12-16: "fix the puffed shoulders too"). Round each shoulder the chest's cloth is
    carried out along its own normals to the surface stretched over the chest and the sleeve's head together (their
    convex hull, above `yoke[0]` under the joint), in full within `yoke[1]` of the joint and easing off to `yoke[2]`;
    then the sleeve's head, where the chest does not hide it and above `YOKE_ARM` round the joint's height (its
    underarm stays the arm's), is carried out to the same surface: the shoulder's line then runs from the collar onto
    the sleeve, as a yoke's does. Carrying the chest alone filled the Human female's notch and left most of the
    male's, his arm's ball standing 7 cm over the joint (client, 2026-12-16)."""
    below, full, ease, most, rounds = yoke
    notes, hulls = {}, {}

    def chest_lift(v, shell, normals):
        for side, sleeve in sleeves.items():
            pivot = np.asarray(seams.plane(bones, 'shoulder', side)[0], float)
            head = np.asarray(sleeve['v'], float)[np.unique(np.asarray(sleeve['f'], int)[np.asarray(sleeve['role']) == ROLES.index('shell')])]
            head = head[head[:, 2] > pivot[2] - below]
            mine = shell[(np.linalg.norm(v[shell] - pivot, axis=1) < ease) & (v[shell][:, 2] > pivot[2] - below)]
            if len(mine) < 4 or len(head) < 4:
                continue
            hull = scipy.spatial.ConvexHull(np.concatenate([v[mine], head]))
            hulls[side] = (pivot, hull.equations[:, :3], -hull.equations[:, 3])  # planes @ x <= offsets inside it
            t = np.clip((np.linalg.norm(v[mine] - pivot, axis=1) - full) / (ease - full), 0.0, 1.0)
            carried = np.clip(_short_of(v[mine], normals[mine], *hulls[side][1:]), 0.0, most) * (1.0 - t * t * (3 - 2 * t))
            notes[side] = (int((carried > 0.001).sum()), round(float(carried.max()), 4))
            yield mine, carried

    v, f, role, place, first, at, on = _carried(chest, chest_lift, rounds)
    # the domes under what was carried go with it, each point as its neighbours went: left behind, a dome's faces under
    # the yoke's edge turned to face down, and from above the client drew through them (pmh0 walking, 2026-12-16)
    closing, under = _followed(v, f, role, place, first, at, 'dome')
    notes['turned'] = _unturned(v, closing, place, at, on | under)  # and no face of it is left turned over
    moved = np.flatnonzero(np.isin(place, place[np.unique(closing)]))
    v[moved] = at[place][moved]
    chest['v'] = v
    chest_f = np.asarray(chest['f'], int)
    for side, sleeve in sleeves.items():
        if side not in hulls:
            continue
        pivot, planes, offsets = hulls[side]

        def sleeve_lift(points, shell, normals):
            head = shell[points[shell][:, 2] > pivot[2] - YOKE_ARM[0]]
            head = head[wound(points[head], v, chest_f) < 0.5]
            t = np.clip((points[head][:, 2] - pivot[2] + YOKE_ARM[0]) / (YOKE_ARM[0] + YOKE_ARM[1]), 0.0, 1.0)
            carried = np.clip(_short_of(points[head], normals[head], planes, offsets), 0.0, most) * t * t * (3 - 2 * t)
            notes[side] = notes[side] + (int((carried > 0.001).sum()), round(float(carried.max()), 4) if len(carried) else 0.0)
            yield head, carried

        sv, sf, srole, splace, sfirst, sat, son = _carried(sleeve, sleeve_lift, rounds)
        # and the cap that closes the sleeve under the chest goes with it: left behind, it stood open from the sleeve's
        # head, and the client drew through the shoulder (the Orc and Troll males, 2026-12-22)
        closing, under = _followed(sv, sf, srole, splace, sfirst, sat, 'cap')
        notes['turned'] += _unturned(sv, closing, splace, sat, son | under)
        moved = np.unique(closing)
        moved = moved[(son | under)[splace[moved]]]
        moved = np.flatnonzero(np.isin(splace, splace[moved]))  # every copy of each, or the sleeve tears along its seam (`torn`)
        sv[moved] = sat[splace][moved]
        sleeve['v'] = sv
    return notes


def throat_of(chest, marks):
    """The height of the neckline's front on a built chest: the lowest point of its collar before the neck, within
    1.5 cm of the front's middle."""
    v, f = np.asarray(chest['v'], float), np.asarray(chest['f'], int)
    mine = v[np.unique(f[np.asarray(chest['role']) == ROLES.index('collar')])]
    near = mine[(np.abs(mine[:, 0] - marks['x']) < 0.015) & (mine[:, 1] > marks['neck'][1])]
    require(len(near), 'The collar has no front to hang a tie from')
    return float(near[:, 2].min())


def _tube(build, rings, top, bottom, role):
    """A closed solid of `role` on `build`: `rings` (each the same count of points, run the same way round) joined in
    turn, closed by a fan to the point `top` over the first and to `bottom` under the last, wound to face out."""
    v = np.concatenate(build.v) if build.v else np.zeros((0, 3))
    start = len(v)
    numbered = [build.add_points(ring) for ring in rings]
    poles = build.add_points([top, bottom])
    n = len(numbered[0])
    k = np.arange(n)
    j = (k + 1) % n
    faces = []
    for a, b in zip(numbered[:-1], numbered[1:]):
        faces += [np.column_stack([a[k], a[j], b[j]]), np.column_stack([a[k], b[j], b[k]])]
    faces += [np.column_stack([np.full(n, poles[0]), numbered[0][j], numbered[0][k]]),
              np.column_stack([np.full(n, poles[1]), numbered[-1][k], numbered[-1][j]])]
    faces = np.concatenate(faces)
    points = np.concatenate(build.v)
    a, b, c = (points[faces[:, i]] for i in range(3))
    if np.einsum('ij,ij->i', a, np.cross(b, c)).sum() < 0:  # turned in: turned out
        faces = faces[:, ::-1]
    build.add_faces(faces, role)
    return start


def necktie(chest, marks, throat, knot='loose'):
    """`chest` (a built shirt's chest, changed in place) with a necktie hung on its front, and the tie's mark
    ({'knot': (top, bottom) heights, 'tip'}): a knot under the collar (`knot`: `neat` at it, or `loose`, drawn down
    under an open top button) and a blade from it to `TIE['above']` over the waist's joint, widening to its point. The
    blade lies `TIE['off']` off the shirt, read across its width from the front, and below a fullness it hangs clear of
    the hollow under it as cloth does (`TIE['hang']`), never inside the shirt. Its faces are of the role `tie`: the seam
    gate reads them as added to the part (`ADDED_ROLES`)."""
    v, f, role = np.asarray(chest['v'], float), np.asarray(chest['f'], int), np.asarray(chest['role'])
    shirt_faces = f[np.isin(role, [ROLES.index(name) for name in ('shell', 'collar')])]
    x0, far = marks['x'], float(v[:, 1].max()) + 0.2
    wide_k, narrow_k, tall_k, out_k = TIE['knot']
    top = throat - TIE[knot]
    under = top - tall_k
    tip = float(marks['waist'][2]) + TIE['above']
    widest = tip + TIE['point']
    require(widest < under - 0.05, 'The chest is too short for a tie')
    heights = np.concatenate([[top, under], np.linspace(under, widest, TIE['rows'])[1:], [tip]])
    half = np.concatenate([[wide_k / 2, narrow_k / 2], np.linspace(TIE['narrow'] / 2, TIE['wide'] / 2, TIE['rows'])[1:], [0.004]])
    across = np.array([-1.0, -0.5, 0.0, 0.5, 1.0])
    origins = np.stack([x0 + across[None, :] * half[:, None], np.full((len(heights), len(across)), far),
                        np.broadcast_to(heights[:, None], (len(heights), len(across)))], axis=2).reshape(-1, 3)
    distance, _ = lanyard.hits(origins, np.tile([0.0, -1.0, 0.0], (len(origins), 1)), v, shirt_faces)
    found = (far - distance).reshape(len(heights), len(across))
    require(np.isfinite(found).any(axis=1).all(), 'No shirt under the tie at some height')
    surface = np.nanmax(np.where(np.isfinite(found), found, -np.inf), axis=1)  # the blade bridges across its width
    held = np.maximum.accumulate(surface)  # from the knot down: below a fullness it hangs
    lie = surface + TIE['off'] + np.minimum(TIE['hang'][0] * (held - surface), TIE['hang'][1])
    for _ in range(2):  # evened down its length, never back into the shirt
        lie[1:-1] = np.maximum((lie[:-2] + 2 * lie[1:-1] + lie[2:]) / 4, surface[1:-1] + TIE['off'])
    build = Builder()
    build.add_points(v)
    build.add_faces(f[role == 0], ROLES[0])  # placeholders: only the new faces are read back
    before = len(f[role == 0])

    def ring(k, out=0.0):  # round one height: the back's two corners, then the front from one edge over the ridge to the other
        z, w, y = heights[k], half[k], lie[k] + out
        front = [(x0 + u * w, y + TIE['thick'] + TIE['ridge'] * (1 - abs(u)), z) for u in across]
        return np.array([(x0 + w, lie[k] - TIE['off'] * 0.5, z), (x0 - w, lie[k] - TIE['off'] * 0.5, z)] + front)
    # the knot: its top and bottom, standing out; then the blade from under it to its widest, and its point
    knot_rings = [ring(0, out_k), ring(1, out_k * 0.8)]
    _tube(build, knot_rings, knot_rings[0].mean(axis=0), knot_rings[1].mean(axis=0), 'tie')
    blade = [ring(k) for k in range(1, len(heights) - 1)]
    _tube(build, blade, blade[0].mean(axis=0), np.array([x0, lie[-1] + TIE['thick'] / 2, tip]), 'tie')
    new_v, new_f, new_role = build.mesh()
    chest['v'] = new_v
    chest['f'] = np.concatenate([f, new_f[before:]])
    chest['role'] = np.concatenate([role, new_role[before:]])
    return {'knot': (float(top), float(under)), 'tip': tip, 'faces': int(len(new_f) - before)}


# --- The textures: the shirt's details drawn from where each texel lies on the body ---

SHADE = 168  # the cloth's even shade (`texture.MIDDLE` is the generated outfits' middle lightness)
RELIEF = 1.0  # how steeply the drawn relief tilts the normal map: 1 is as the heights say
# texels a side a part's normal map is written at most (`write_relief`): at 1024 the street vendor's 20 bodies of
# rigid parts came to 1.62 GB in their own hak; at 512 to 1.10 GB, and alike in the client on pmh0 and pfh0 (user,
# 2026-12-08: "Use 512 px"). The tint and roughness maps keep their sizes; a jacket's is `robe.RELIEF_SIDE`.
RELIEF_SIDE = 512
GLOW = (0.55,)  # how bright a lit texel is at its darkest shade, of its colour; at the lightest shade it is the colour
ROUGH = 0.85  # the cloth's roughness
STITCH = 0.004  # metres from one stitch to the next
SHIRT = design.DEFAULTS['shirt']['work shirt']  # a shirt's settings where no design gives them (`paint`'s `marks['shirt']`)
POPLIN = 0.45  # a dress shirt's weave against a work shirt's twill: smoother in the relief, evener in the shade
POCKET_HEM = 0.014  # metres a dress shirt's pocket is turned down at its top
LEAF = (0.005, 0.046, 0.060, 0.092, 0.035)  # a pointed collar's leaf on the chest: metres out from the front's middle its
# inner edge starts at the neckline, its point lies (out, and down from the neckline's front), and its outer edge ends
# (out, and up from the neckline's front, where the neckline has risen round the neck)
EVEN = 0.4  # how much of its shading a cloth drawn low on the neutral row keeps: that row runs a grey a shade, 2.5 times the dark rows'
TIE_SHADE = 46  # a necktie's even shade, in the second cloth: low, so a grey row (cloth 60, the one neutral ramp) reads near black on it
TIE = {'narrow': 0.034, 'wide': 0.074, 'point': 0.042, 'above': 0.024, 'off': 0.0035, 'thick': 0.003, 'ridge': 0.0015,
       'knot': (0.044, 0.030, 0.036, 0.010), 'neat': 0.004, 'loose': 0.030, 'hang': (0.5, 0.012), 'rows': 13}
# metres: the blade's width under the knot and at its widest, its point's length, how far above the waist's joint its
# tip ends (the chest is rigid on the torso: past the waist it would cut into the trousers as the body bends), how
# far it lies off the shirt, its thickness and its middle's ridge; the knot's width at its top and bottom, its height
# and how far it stands off the shirt; how far below the neckline's front a neat knot's top and a loose one's lie;
# below a fullness (the chest) the blade hangs clear of the shirt by this share of the hollow, this far at the most
PATCH = (0.07, 0.05, 0.035)  # metres: the right sleeve's patch, its top down from the shoulder, its height and half width
ZIP = (0.0026, 0.0032, 0.0042, 0.028, 0.016)  # metres: a zip's teeth, half their width and their pitch; its pull, half its width, its top below the neck's plane and its height
NAME = (0.046, 0.022, 0.012)  # metres: a name tape, half its width, its height, and its foot above the pocket's top
SHIELD = (0.021, 0.034, 0.062)  # metres: a badge, half its width, how far its point hangs below its middle, and its middle above the pocket's top
JERSEY = 0.3  # a T-shirt's jersey and a hoodie's fleece against a work shirt's twill
DARK_EVEN = 0.75  # how much of its shading a `dark` shirt keeps: at `EVEN` its fading and grime were evened away with its weave and it read as new
# (user, 2026-12-22: "looks too clean and crisp too")
BACK_WORD = (0.050, 0.230, 0.30, 204.0, 0.016, 0.078)  # a word stencilled across the back (`back`): its letters' height at the most; the width it must fit in; its first line's
# middle as a share of the neck to the waist (under a hood, `PATCH_BACK`'s); its shade; and a word over the breast (`breast`): its letters' height at the most and the width it must fit in
SOIL = {'shirt': 30.0, 'trousers': 44.0}  # how dark a `soiled` garment's grease and dirt are drawn at the most, at a wear of 1
LETTERING = (0.030, 0.140, 0.80)  # a word painted on a chest: its letters' height at the most; the width it must fit in (between a cut-off's fronts);
# and how far under a print's middle it starts, as a share of the print's reach
VEST_DETAIL = {'lapel': (0.030, 0.40), 'zip': 0.0042, 'pocket': (0.128, 0.31, 0.066, 0.068, 0.022), 'welt': (0.128, 0.74, 0.072, 0.30),
               'patch': (0.128, 0.215, 0.021, 0.013), 'badge': (0.128, 0.205, 0.017), 'pins': ((0.108, 0.105), (0.150, 0.125), (0.160, 0.255)), 'pin': 0.0052,
               'panel': 0.158}  # a cut-off's `vest_detail`: its lapel's width at the neck and how far down it runs (a share of neck to waist); its zip's teeth;
# a chest pocket's middle from the front's middle, its top (a share), its width, depth and flap; a hand pocket's welt, its middle, height (a share),
# width and slant; a sewn patch on the wearer's left (middle, height as a share, half width, half height) and a round badge on the right (middle,
# height, radius); pins on the left (each: from the middle, height as a share) and their radius; the side panel's seam from the middle
SHIRT_TORN = (0.045, 0.85, 0.05)  # a `torn` shirt: the size of its rips' grain, the share of it left whole, and the share beside a hole that is frayed
DARK_VEST = 104  # a `dark_vest`'s even shade: at the shirt's own (`SHADE`) a black cut-off read slate and a brown leather one a light tan (client, 2026-12-22)
DARK_SHADE = 48  # a `dark` shirt's even shade: on the neutral grey row (cloth 60) it reads black, where the darkest rows read navy or slate
POUCH = (0.60, 0.93, 0.115, 0.035)  # a hoodie's pouch pocket: its top and foot as shares of the neck to the waist, its half width at its foot and how much narrower at its top
CORD = (0.030, 0.17, 0.0022)  # metres: a hoodie's drawstrings, either side of the middle, how far below the neck's plane they hang, half their width
STUDS = (0.013, 0.019, 0.0042)  # metres: a cut-off's studs, in from its edge, apart, and their radius
PATCH_BACK = (0.46, 0.060, 0.075, 0.098, 0.024)  # a cut-off's back patch: its middle as a share of the neck to the waist; a diamond's half width and half height; its rockers' inner radius and their width
VESTS = {'hi-vis': {'armhole': 0.098, 'above_waist': 0.028, 'v': (0.062, 0.19), 'back': 0.045, 'binding': 0.007, 'bands': (0.078, 0.66, 0.046)},
         'cut-off': {'armhole': 0.094, 'above_waist': 0.022, 'v': (0.058, 0.32), 'back': 0.032, 'binding': 0.006, 'open': 0.034}}  # a vest by kind: metres from a shoulder's joint its armhole lies; above the waist's
# plane its hem; its V's half width at the neck's plane and its depth below it; below the neck's plane its back begins; its
# binding's width; its reflective bands: either side of the middle they run over the shoulders, the chest's band as a share of
# the neck to the waist, their width; a cut-off's fronts hang `open` this far either side of the middle
SIZED = ('uniform shirt', 'tee', 'hoodie')  # the kinds whose chest details are sized to the wearer's build (`paint`)
BUILD = (0.201, 0.469)  # metres: the Human male's half span between the shoulders' joints, and his neck's plane over his waist's
HI_VIS = 208.0  # the shade a high-visibility vest's mesh is drawn about
PRINT_INK = (196, 40, 0.080)  # a print's shade, light and dark (a design's `ink`), and metres from the middle a cut-off hangs open over one
PRINT = (0.40, 0.098)  # a T-shirt's chest print: its middle as a share of the neck to the waist, and metres from it to its longest rays' ends
NECKLACE = ((0.050, 0.046, 0.0030), (0.058, 0.078, 0.0037))  # a T-shirt's chains, each: metres either side of the middle it leaves the neck, how far below the neck's plane it hangs at the middle, half its width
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
    lies, the face that covers it and `values` read there. Pass a single scalar field (one value per vertex),
    a dictionary of fields sharing this layout, or None."""
    owner, weight = texture.raster(uvs, faces, size)
    covered = owner >= 0
    corners = np.asarray(faces, int)[np.maximum(owner, 0)]
    points = (weight[..., None] * np.asarray(vertices, float)[corners]).sum(axis=2)
    def read(field):
        return (weight * np.asarray(field, float)[corners]).sum(axis=2)

    if isinstance(values, dict):
        value = {key: read(field) for key, field in values.items()}
    else:
        value = None if values is None else read(values)
    return covered, points, owner, value


AO_REACH = 0.10  # metres: what is farther from a point than this does not shade it
AO_RAYS = 16
AO_LEAST = 0.65  # how open a point is taken to be at the least: shut in standing, it is seen as the body moves, and what lay
# under the belt, the seat or the waistband came out black there (Dwarf and Troll females, 2026-12-10)
AO_DARK = 0.85  # how much of its shade a point closed in all round would lose (never met: no point is less open than `AO_LEAST`)


def occlusion(points, normals, scene, reach=AO_REACH, rays=AO_RAYS, cell=0.025, seed=5, wanted=None):
    """Per point, 0-1 how open it lies (ambient occlusion): rays over the half of the sky its `normals` face, each
    stopped by `scene` (vertices, faces) within `reach` shutting out light the more the nearer it is met. The armpit,
    the collar's fold, the hem over the trousers and the apron's top come out darker, as cloth is in the shade of
    what is beside it. Each place is read once, however many vertices lie there; with `wanted` (flags), only those
    vertices are read and the rest are open (what is hidden: a dome, a cap, the body's skin). No point comes out less
    open than `AO_LEAST`. Rays are tested only against the faces near their place, `cell` metres of places at a time."""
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
    return np.maximum(result, AO_LEAST)


def near_scene(scene, points, reach=AO_REACH):
    """(vertices, faces): the faces of `scene` that `occlusion` may read from `points` within `reach`, in their order,
    on their own vertices. `occlusion` of them is `occlusion` of the whole scene; a kept result (`cache`) is asked for
    by them, so a part is not shaded again for a change out of its sight."""
    scene_v, scene_f = np.asarray(scene[0], float), np.asarray(scene[1], int)
    points = np.asarray(points, float)
    if not len(points) or not len(scene_f):
        return scene_v[:0], scene_f[:0]
    corners = scene_v[scene_f]
    low, high = points.min(axis=0) - reach - 1e-6, points.max(axis=0) + reach + 1e-6
    near = np.all((corners.max(axis=1) >= low) & (corners.min(axis=1) <= high), axis=1)
    used, faces = np.unique(scene_f[near], return_inverse=True)
    return scene_v[used], faces.reshape(-1, 3)


def staged(store, stage, function, given, keyed=None, tools=None, files=()):
    """`function(**given, **keyed, **tools)`, read from `store` (a `cache.Store`) where there is one and it was made
    before from the same (`cache.Store.memo`)."""
    if store is None:
        return function(**given, **(keyed or {}), **(tools or {}))
    return store.memo(stage, function, given, keyed=keyed, tools=tools, files=files)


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
            height += 0.0028 * wave ** 2 * fade  # not cut off by each face's normal: that drew odd triangles (bartender, 2026-12-09)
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
    """(shade, layer, height) per texel of a shirt part, its cloth in the first cloth, its red stripe and shoulder patch
    in the second, its trim (collar, button strip, pocket flap and cuffs) in the first leather and the hoodie's hood
    in the second (spare channels, cloth), its snaps in the first metal: `points` where it lies, `roles` its face's role (`ROLES`),
    `normals` its face's normal and `opened` how open it lies (`occlusion`). Drawn: the woven and heathered cloth, its
    folds, the button strip, buttons and the breast pocket on the chest's front, side and shoulder seams, the hems'
    stitching, the collar's and the cuff's, the shade of what is beside it, the grime and the wear."""
    shade = np.full(len(points), float(SHADE))
    height = np.zeros(len(points))
    x, y, z = points[:, 0] - marks['x'], points[:, 1] - marks['y'], points[:, 2]
    front = normals[:, 1] > 0.25
    cut = marks.get('shirt', SHIRT)  # the design's shirt (`design`): its placket, pocket, stripe and patch
    dress = cut.get('kind') == 'dress shirt'  # an office shirt: a smooth poplin, a pointed collar, a pocket without a flap
    zipped = bool(cut.get('zip'))  # a uniform shirt's or a coverall's front: a zip under a narrow strip
    knit = cut.get('kind') in ('tee', 'hoodie')  # a jersey or a fleece: no weave to speak of, its collar and cuffs ribbed
    worn_over = cut.get('vest') if cut.get('vest') in VESTS else None
    # the wearer's build against the Human male's (`BUILD`), whose shoulders and torso the kinds added after him had their details measured on: a vest's
    # armholes and bands, a back patch, a pocket, a name tape, a badge and a pouch are as wide as the shoulders and as tall as the torso allow. Drawn at his
    # measures on the Human female, a third narrower, a vest was a bib between armholes wider than her chest (client, 2026-12-22). The work shirt and the
    # dress shirt keep theirs: their builds are published
    sized = cut.get('kind') in SIZED and len(marks.get('arms', ())) == 2
    build_w = round(float(np.linalg.norm(np.asarray(marks['arms'][0]) - np.asarray(marks['arms'][1]))) / 2 / BUILD[0], 3) if sized else 1.0
    build_h = round(float(marks['tall']) / BUILD[1], 3) if sized else 1.0
    at_pocket = {**POCKET, 'x': POCKET['x'] * build_w, 'width': POCKET['width'] * build_w}
    tape_size, shield_size = (NAME[0] * build_w, NAME[1], NAME[2]), (SHIELD[0] * build_w, SHIELD[1] * build_w, SHIELD[2])
    pouch_size, cord_size = (POUCH[0], POUCH[1], POUCH[2] * build_w, POUCH[3] * build_w), (CORD[0] * build_w, CORD[1] * build_h, CORD[2])
    back_patch = (PATCH_BACK[0], *(value * build_w for value in PATCH_BACK[1:]))
    weave = POPLIN if dress else JERSEY if knit else 1.0
    # the cloth: a fine twill in the relief, heathered threads in the shade
    height += weave * 0.00011 * np.sin(2 * np.pi * (points @ np.array([0.7, 0.0, 0.7])) / 0.0021)
    height += weave * 0.00005 * np.sin(2 * np.pi * (points @ np.array([0.7, 0.0, -0.7])) / 0.0009)
    shade += weave * (9 * (texture.grain(points, 0.0013, seed=17) - 0.5) + 7 * (texture.grain(points * np.array([1.0, 1.0, 0.12]), 0.0016, seed=19) - 0.5))
    fold = folds(token, points, normals, marks, None if hem is None else hem[:2])
    height += fold
    shade += FOLD_SHADE * (fold / 0.0034 - 0.35)
    plain = (shade.copy(), height.copy())  # the cloth alone: what a vest drawn over the shirt is drawn on (`VEST`)
    vest = np.zeros(len(points), bool)  # the second leather
    reflective = np.zeros(len(points), bool)  # a hi-vis vest's bands (the second cloth) or a cut-off's back patch (the second metal, lit by a design's glow)
    badge = np.zeros(len(points), bool)  # a patch sewn on a cut-off's front (`vest_detail`): the first leather
    holed = np.zeros(len(points), bool)  # a torn shirt's holes: the wearer's own skin
    ink = np.zeros(len(points), bool)  # a chest print's under a cut-off: the second leather, or under a hooded one, whose hood has that, the second metal
    role = lambda name: roles == ROLES.index(name)
    grime = np.zeros(len(points))  # 0-1: where hands, sweat and dust darken a worn shirt
    trim = np.zeros(len(points), bool)  # the first leather
    stripe = np.zeros(len(points), bool)  # the second cloth
    snap = np.zeros(len(points), bool)  # the first metal
    hooded = role('hood')
    tie = role('tie')
    band_at = None if cut.get('stripe') is None else (cut['stripe']['below_neck'], cut['stripe']['width'], cut['stripe']['sleeve_from'])
    if token == 'chest':
        below = marks['neck'][2] - z  # metres down from the neck's plane
        tall = marks['tall']
        waist = (points - marks['waist']) @ np.array([0.0, 0.0, -1.0])  # past the waist plane, into the trousers
        # the button strip: two layers of cloth, raised, its edges folded and stitched
        open_neck = cut['neck'] == 'open'
        throat = front & ~hooded & (points[:, 1] > marks['neck'][1])  # before the neck: behind it the inside of the collar faces forward too
        bare = throat & open_neck & (below < OPEN[1]) & (np.abs(x) < OPEN[0] * np.clip(1 - below / OPEN[1], 0, 1) ** 0.8)
        strip = front & (below > (OPEN[1] - 0.005 if open_neck else -0.02)) & bool(cut['placket'])
        trim |= strip & (np.abs(x) < PLACKET + 0.0006) & (not zipped)
        height += 0.0011 * _smooth(PLACKET + 0.0012, PLACKET - 0.0008, np.abs(x)) * strip
        shade -= SEAM_LINE * _band(np.abs(x) - PLACKET - 0.0006, 0.0004) * strip
        shade += 5 * _smooth(PLACKET - 0.002, PLACKET - 0.006, np.abs(x)) * strip
        shade -= STITCHED * _stitches(np.abs(x) - (PLACKET - 0.003), z) * strip
        if zipped:  # the zip's teeth down the middle of the strip, its pull under the collar
            teeth = strip & (np.abs(x) < ZIP[0])
            tooth = np.mod(z, ZIP[1]) < 0.6 * ZIP[1]
            snap |= teeth & tooth
            shade = np.where(teeth, np.where(tooth, 188, 96), shade)
            height += 0.0007 * teeth * tooth
            pull = strip & (np.abs(x) < ZIP[2]) & (below > ZIP[3]) & (below < ZIP[3] + ZIP[4])
            snap |= pull
            shade = np.where(pull, 200 - 30 * (np.abs(x) < 0.4 * ZIP[2]) * (below > ZIP[3] + 0.6 * ZIP[4]), shade)
            height += 0.0014 * pull
        for k in range(12 if cut['placket'] and not zipped else 0):
            at = 0.045 + k * BUTTONS
            if at > tall - 0.04:
                break
            if open_neck and at < OPEN[1]:  # undone: the open neck reaches past it
                continue
            r = np.hypot(x, below - at)
            button = front & (r < BUTTON)
            snap |= button
            dome_h = np.sqrt(np.clip(1 - (r / BUTTON) ** 2, 0, 1))
            height += np.where(button, 0.0018 * (0.6 + 0.4 * (r > 0.7 * BUTTON)) * dome_h, 0.0)
            shade = np.where(button, 196 - 26 * (r < 0.7 * BUTTON) + 14 * (normals[:, 2] > 0) * (r > 0.7 * BUTTON), shade)
            holes = np.min([np.hypot(x - dx, below - at - dz) for dx in (-0.0013, 0.0013) for dz in (-0.0013, 0.0013)], axis=0)
            shade = np.where(button & (holes < 0.00055), 90, shade)
            shadow = front & ~button & (below - at > 0) & (r < BUTTON + 0.003)
            shade -= 22 * shadow * (1 - (r - BUTTON) / 0.003)
        # the breast pocket: a patch, raised, its flap over its top casting a shade on it
        for way in {'left': (1.0,), 'right': (-1.0,), 'both': (1.0, -1.0), None: (1.0,)}[cut['pocket']]:  # body left is -x
            px, pw = at_pocket['x'] * way, at_pocket['width']
            top, bottom, flap = POCKET['top'] * tall, POCKET['bottom'] * tall, POCKET['flap'] * tall
            inside_x, inside_z = ((np.abs(x - px) < pw / 2) & (cut['pocket'] is not None),
                                  (below > top) & (below < bottom) & (cut['pocket'] is not None))  # no pocket, no stitching of one
            pocket = front & inside_x & inside_z
            rim = np.minimum(pw / 2 - np.abs(x - px), np.minimum(below - top, bottom - below))
            height += 0.0010 * pocket * _smooth(0.0, 0.002, rim)
            shade -= SEAM_LINE * (front & (_band(np.abs(x - px) - pw / 2, 0.0004) > 0) & inside_z | front & (_band(below - bottom, 0.0004) > 0) & inside_x)
            shade -= STITCHED * front * (inside_z & (_stitches(np.abs(x - px) - (pw / 2 - 0.004), z) > 0) | inside_x & (_stitches(below - (bottom - 0.004), x) > 0))
            flap_end = top + flap
            if dress:  # no flap: the pocket's top turned down in a hem, stitched below it, the opening's shade above
                hemmed = front & inside_x & (cut['pocket'] is not None)
                trim |= pocket & (below < top + POCKET_HEM)
                shade -= SEAM_LINE * hemmed * _band(below - top, 0.0005)
                shade -= STITCHED * hemmed * (_stitches(below - (top + POCKET_HEM), x) > 0)
                shade -= 16 * hemmed * (below < top) * (1 - _smooth(0.0, 0.004, top - below))
            else:
                under_flap = pocket & (below < flap_end)
                trim |= front & inside_x & (below > top) & (below < flap_end)
                height += 0.0008 * under_flap * _smooth(flap_end, flap_end - 0.003, below)
                shade -= 40 * (front & inside_x & (below > flap_end)) * (1 - _smooth(0.0, 0.007, below - flap_end))
                shade -= SEAM_LINE * (front & inside_x & (_band(below - flap_end, 0.0005) > 0))
                shade -= STITCHED * (front & inside_x & (_stitches(below - (top + 0.004), x) > 0) & (below < flap_end))
                shade -= STITCHED * (front & inside_x & (_stitches(below - (flap_end - 0.004), x) > 0))
        if cut.get('name'):  # a name tape sewn over the wearer's right pocket: a strip in the stripe's channel, its letters stitched dark
            nx, low = -at_pocket['x'], POCKET['top'] * tall - tape_size[2]
            rim = np.minimum(tape_size[0] - np.abs(x - nx), np.minimum(below - (low - tape_size[1]), low - below))
            tape = front & (rim > 0)
            stripe |= tape
            height += 0.0005 * tape
            shade -= STITCHED * tape * (_stitches(rim - 0.002, x + z) > 0)
            letters = tape & (np.abs(below - (low - tape_size[1] / 2)) < 0.0042) & (np.abs(x - nx) < 0.7 * tape_size[0]) & (np.mod(x - nx, 0.0072) < 0.0048)
            shade = np.where(letters, shade - 70, shade)
        if cut.get('badge'):  # a metal shield pinned over the wearer's left pocket
            bx, at = at_pocket['x'], POCKET['top'] * tall - shield_size[2]
            wide = shield_size[0] * np.clip(1.0 - np.clip(below - at, 0.0, None) / shield_size[1], 0.0, 1.0) ** 0.5
            shield = front & (np.abs(x - bx) < wide) & (below > at - 0.45 * shield_size[1]) & (below < at + shield_size[1])
            snap |= shield
            rise = np.clip(1.0 - np.abs(x - bx) / shield_size[0], 0.0, 1.0)
            shade = np.where(shield, 150 + 60 * rise - 30 * (np.hypot(x - bx, below - at) < 0.006), shade)
            height += 0.0016 * shield * (0.4 + 0.6 * rise)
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
        trim |= collar
        shade = np.where(collar, shade - 4, shade)
        if knit:  # a ribbed band round the neck
            ribs = 0.5 + 0.5 * np.sin(2 * np.pi * np.arctan2(x, y) * 0.06 / 0.0028)
            shade -= 9 * collar * (1 - ribs)
            height += 0.00025 * collar * ribs
        else:
            shade -= STITCHED * collar * _stitches(z - marks['neck'][2], x)
        if cut.get('pouch'):  # a hoodie's pouch pocket over the belly, its openings slanting in at either side; its drawstrings
            top, low = pouch_size[0] * tall, pouch_size[1] * tall
            half = pouch_size[2] - pouch_size[3] * np.clip((low - below) / (low - top), 0.0, 1.0)  # narrower at its top
            rim = np.minimum(half - np.abs(x), np.minimum(below - top, low - below))
            pouch = front & (rim > 0)
            height += 0.0011 * pouch * _smooth(0.0, 0.003, rim)
            shade -= SEAM_LINE * front * _band(rim, 0.0005) * (below > top - 0.002) * (below < low + 0.002)
            shade -= STITCHED * pouch * _stitches(rim - 0.004, x + z)
            shade -= 26 * pouch * (rim < 0.012) * (np.abs(x) > 0.5 * pouch_size[2]) * (1 - _smooth(0.0, 0.012, rim)) * (below < low - 0.02)
            for way in (-1.0, 1.0):
                cord = front & (np.abs(x - way * cord_size[0]) < cord_size[2]) & (below > 0.02) & (below < cord_size[1])
                trim |= cord
                shade = np.where(cord, shade - 10 + 8 * np.sin(2 * np.pi * z / 0.002), shade)
                height += 0.0009 * cord
                tip = front & (np.abs(x - way * cord_size[0]) < cord_size[2] + 0.0008) & (below > cord_size[1]) & (below < cord_size[1] + 0.012)
                snap |= tip
                shade = np.where(tip, 185.0, shade)
                height += 0.0011 * tip
        if dress and 'throat' in marks:  # a pointed collar's leaves, laid down on the chest either side of the front's middle
            down = marks['throat'] - z  # metres below the neckline's front
            away = np.abs(x)
            low = np.where(away < LEAF[1], LEAF[2] * (away - LEAF[0]) / (LEAF[1] - LEAF[0]),
                           LEAF[2] - (LEAF[2] + LEAF[4]) * (away - LEAF[1]) / (LEAF[3] - LEAF[1]))  # the leaf's lower edge, by how far out
            into = low - down  # above zero: on the leaf
            leaf = throat & role('shell') & (away > LEAF[0]) & (away < LEAF[3]) & (into > 0)
            trim |= leaf
            height += 0.0014 * leaf * _smooth(0.0, 0.002, into)
            shade -= STITCHED * leaf * _stitches(into - 0.005, x + z)
            shade += 9 * leaf
            shade -= SEAM_LINE * 1.5 * leaf * _band(into, 0.0006)
            beside = throat & role('shell') & ~leaf & (away > LEAF[0] - 0.01) & (away < LEAF[3]) & (into > -0.014)
            shade -= 46 * beside * (1 - _smooth(0.0, 0.014, -into))  # the leaf's shade on the shirt under its edge
        if (cut.get('print') or cut.get('lettering')) and worn_over in (None, 'cut-off'):  # a motif printed on the chest (`motif`), in the stripe's channel: its ink cracked with wear.
            # Under a cut-off, which is drawn in that channel, it has a channel of its own (`ink`) and shows between the vest's fronts
            from . import motif
            inked = np.zeros(len(points), bool)
            if cut.get('print'):
                inked |= motif.printed(cut['print'], x, PRINT[0] * tall - below, PRINT[1] * build_w)
            if cut.get('lettering'):  # a word painted under it by hand; read from before the wearer, whose left is -x
                word = str(cut['lettering'])
                letter = min(LETTERING[0], LETTERING[1] / (motif.LETTERED[0] / 6.0 * len(word))) * build_w
                under = PRINT[1] * build_w * motif.SPAN[cut['print']] * LETTERING[2] if cut.get('print') else 0.0
                inked |= motif.lettered(word, -x, PRINT[0] * tall + under + 0.75 * letter - below, letter)
            inked &= front & throat & role('shell')
            inked &= texture.grain(points, 0.0035, seed=141) > 0.42 * wear
            if worn_over is None:
                stripe |= inked
            else:
                ink = inked
            shade = np.where(inked, (PRINT_INK[1] if cut.get('ink') == 'dark' else PRINT_INK[0]) + 8 * (texture.grain(points, 0.002, seed=143) - 0.5), shade)
            height += 0.00012 * inked
        if cut.get('necklace'):  # two chains hung round the neck, over the shirt: each a curve from the neck's sides, its links lit and dark in turn
            for half, hang, thick in NECKLACE:
                half, sag = half * build_w, hang * build_h
                curve = sag * np.sqrt(np.clip(1.0 - (x / half) ** 2, 0.0, 1.0))
                links = front & throat & role('shell') & (np.abs(x) < half) & (np.abs(below - curve) < thick) & (below > 0.012)
                snap |= links
                shade = np.where(links, 150 + 60 * (np.mod(np.arctan2(x, sag - below + half) * half, 0.0074) < 0.0044), shade)
                height += 0.0009 * links
                shade -= 16 * front * ~links * (np.abs(x) < half) * (np.abs(below - curve - thick - 0.002) < 0.002)  # its shade on the cloth under it
        grime += 0.35 * (1 - _smooth(-0.02, 0.05, -waist))  # the waistband (more read as a dark band over the belt, 2026-12-05)
        for arm in marks['arms']:
            grime += 0.7 * (1 - _smooth(0.02, 0.09, np.linalg.norm((points - (arm - np.array([0, 0, 0.05]))) * np.array([1.6, 1.0, 1.0]), axis=1)))
        grime += 0.6 * (collar | (below < 0.03))
        # the red stripe round the chest, below the shoulder blades, stitched along both edges
        if band_at is not None:
            band = (below > band_at[0]) & (below < band_at[0] + band_at[1]) & ~role('collar')
            stripe |= band
            shade -= STITCHED * (_stitches(below - band_at[0] - 0.003, x + y) + _stitches(below - band_at[0] - band_at[1] + 0.003, x + y)) * (np.abs(below - band_at[0] - band_at[1] / 2) < band_at[1])
        # the hood: a soft knit, its ribs running down, darker in its folds (`opened`)
        shade = np.where(hooded, SHADE - 6 + 7 * (texture.grain(points, 0.0015, seed=21) - 0.5) + 6 * np.sin(2 * np.pi * (x + 0.3 * z) / 0.0025), shade)
        height = np.where(hooded, 0.00012 * np.sin(2 * np.pi * (x + 0.3 * z) / 0.0025), height)
    else:  # an upper arm's sleeve
        cuff = role('cuff')
        if hem is not None:
            start, along, point = hem
            d = (points - point) @ along  # below zero: above the hem
            ring = points[:, 2] + points[:, 0]
            if cut['sleeve']['end'] == 'rolled':  # turned up twice over itself: two folds, the cloth's inside showing between
                tall = ROLL[0]
                for fold in (0.0, tall / 2, tall):
                    shade -= SEAM_LINE * 1.6 * _band(d + fold, 0.0012)
                    height += 0.0010 * _ridge(d + fold + tall / 4, tall / 5) * (fold < tall)
                shade += 6 * (np.mod(d + tall, tall / 2) < tall / 4) * (d > -tall)
                grime += 0.5 * (1 - _smooth(0.0, 0.02, -d))
            elif cut['sleeve']['end'] == 'long':  # it runs on over the forearm: creased above the elbow's inside
                bent = 0.0020 * creases(points, d, 91, 0.017) * (1 - _smooth(0.0, 0.08, -d)) * np.clip(0.35 + normals[:, 1], 0.0, 1.0)
                height += bent
                shade += FOLD_SHADE * (bent / 0.0034)
                grime += 0.3 * (1 - _smooth(0.0, 0.05, -d)) * (normals[:, 1] < 0)
            else:
                shade -= STITCHED * (_stitches(d + CUFF - 0.004, ring) + _stitches(d + 0.004, ring))
                shade -= SEAM_LINE * _band(d + CUFF, 0.0004)
                height += 0.0006 * _ridge(d + CUFF + 0.001, 0.0025)
                grime += 0.5 * (1 - _smooth(0.0, 0.02, -d))
                trim |= d > -CUFF - 0.0004
            # the chest's stripe carried round the top of the sleeve, and a patch on the right shoulder's outside
            from_shoulder = (points - start) @ along
            if band_at is not None:
                stripe |= (from_shoulder > band_at[2]) & (from_shoulder < band_at[2] + band_at[1])
            if cut.get('patch') is not None and (cut['patch'] == 'both' or token.endswith(cut['patch'][0])):
                outside = (points[:, 0] - start[0]) * (1.0 if token.endswith('r') else -1.0)  # +x is the wearer's right
                spot = (from_shoulder > PATCH[0]) & (from_shoulder < PATCH[0] + PATCH[1]) & (outside > 0.0) & (np.abs(points[:, 1] - start[1]) < PATCH[2])
                stripe |= spot
                shade -= STITCHED * spot * _stitches(np.minimum(np.minimum(from_shoulder - PATCH[0], PATCH[0] + PATCH[1] - from_shoulder), PATCH[2] - np.abs(points[:, 1] - start[1])) - 0.003, from_shoulder + points[:, 1])
        trim |= (cuff if cut['sleeve']['end'] == 'cuff' else False) | role('hem')  # a rolled sleeve is the shirt's own cloth
        shade = np.where(cuff, shade - 5, shade)
        grime += 0.4 * np.clip(-normals[:, 2], 0.0, 1.0)
    studs = np.zeros(len(points), bool)
    if token == 'chest' and worn_over is not None:  # a vest drawn over the shirt (`VESTS`): bound or frayed at its edges, the
        # shirt left at the neck's V, round each shoulder's joint and in a band over the waist. A high-visibility vest: a
        # mesh cloth closed down the front, two reflective bands over the shoulders and one round the chest. A cut-off: a
        # sleeveless jacket open down the front, frayed where its sleeves were torn off, studs on its shoulders and along
        # its fronts, a diamond patch between two rockers on its back
        made = VESTS[worn_over]
        made = {**made, 'armhole': made['armhole'] * build_w, 'above_waist': made['above_waist'] * build_h, 'v': (made['v'][0] * build_w, made['v'][1] * build_h),
                'back': made['back'] * build_h, **({'bands': (made['bands'][0] * build_w, made['bands'][1], made['bands'][2] * build_w)} if 'bands' in made else {}),
                **({'open': made['open'] * build_w} if 'open' in made else {})}
        cutoff = worn_over == 'cut-off'
        if cutoff and (cut.get('print') or cut.get('lettering')):  # hanging further open over a printed shirt, the print between its fronts
            made['open'] = PRINT_INK[2] * build_w
        before = points[:, 1] > marks['neck'][1]
        edge = np.full(len(points), 1.0)  # metres inside the vest's outline
        arm_edge = np.full(len(points), 1.0)
        for arm in marks['arms']:
            arm_edge = np.minimum(arm_edge, np.linalg.norm(points - arm, axis=1) - made['armhole'])
        if cutoff:
            arm_edge = arm_edge + 0.010 * (texture.grain(points, 0.006, seed=121) - 0.5)
        edge = np.minimum(arm_edge, -waist - made['above_waist'])
        v_neck = made['v'][0] * np.clip(1.0 - below / made['v'][1], 0.0, 1.0)
        front_edge = np.abs(x) - np.maximum(v_neck, made.get('open', 0.0))
        edge = np.minimum(edge, np.where(before, front_edge, below - made['back']))
        vest = (edge > 0) & (role('shell') | role('dome'))
        if cutoff:  # a heavy twill, worn pale along its seams
            twill = np.sin(2 * np.pi * (points @ np.array([0.7, 0.0, 0.7])) / 0.0026)
            shade = np.where(vest, plain[0] - 6 + 9 * twill + 8 * (texture.grain(points, 0.01, seed=123) - 0.5), shade)
            height = np.where(vest, plain[1] + 0.0018 + 0.00016 * twill, height)
        else:
            mesh = np.sin(2 * np.pi * x / 0.0022) * np.sin(2 * np.pi * z / 0.0022)
            shade = np.where(vest, HI_VIS + 0.35 * (plain[0] - plain[0].mean()) + 6 * mesh, shade)  # bright whatever the shirt under it: drawn at the shirt's own shade, a safety orange read as rust (client, 2026-12-22)
            height = np.where(vest, plain[1] + 0.0012 + 0.00008 * mesh, height)
        bound = vest & (edge < made['binding'])
        shade -= (-10 if cutoff else 22) * bound  # a cut-off's edges are frayed pale
        height += 0.0005 * bound
        shade -= STITCHED * vest * _stitches(edge - made['binding'] - 0.0015, x + y + z)
        shade -= 30 * ~vest * (edge > -0.008) * (1 - _smooth(0.0, 0.008, -edge)) * role('shell')  # its edge's shade on the shirt
        if cutoff:
            for way in (-1.0, 1.0):  # studs: a row over each shoulder beside the armhole, a row down each front
                arm = marks['arms'][0 if way < 0 else 1]
                about = np.arctan2(points[:, 1] - arm[1], points[:, 2] - arm[2])
                dot = np.hypot(arm_edge - STUDS[0], (np.mod(about * made['armhole'], STUDS[1]) - STUDS[1] / 2))
                studs |= vest & (points[:, 2] > arm[2] - 0.02) & ((points[:, 0] - marks['x']) * way > 0) & (dot < STUDS[2])
            dot = np.hypot(front_edge - STUDS[0], np.mod(z, STUDS[1]) - STUDS[1] / 2)
            studs |= vest & before & (below > made['v'][1] * 0.5) & (dot < STUDS[2])
            lit_front = np.zeros(len(points), bool)
            if cut.get('vest_detail'):  # a jacket's making: a lapel turned back down each front, a zip's teeth along its edge, a flapped pocket
                # on each chest and a hand pocket's welt under it, a panel's seam down each side; a sewn patch and pins on the wearer's left, a
                # round badge on the right in the back patch's channel
                made_of = VEST_DETAIL
                panel = vest & before
                lapel_w = made_of['lapel'][0] * build_w * np.clip(1.0 - below / (made_of['lapel'][1] * tall), 0.0, 1.0) ** 0.6
                lapel = panel & (front_edge < lapel_w)
                shade += 15 * lapel
                height += 0.0009 * lapel
                shade -= SEAM_LINE * 2.4 * panel * (lapel_w > 0.003) * _band(front_edge - lapel_w - 0.0008, 0.0011)
                studs |= panel & (front_edge < made_of['zip']) & (below > made_of['lapel'][1] * tall * 0.5) & (np.mod(z, 0.0028) < 0.0016)
                shade -= SEAM_LINE * vest * _band(np.abs(x) - made_of['panel'] * build_w, 0.0005) * (below > 0.06)
                for way in (-1.0, 1.0):
                    u = x * way - made_of['pocket'][0] * build_w
                    v = below - made_of['pocket'][1] * tall
                    half = made_of['pocket'][2] * build_w / 2
                    inside = panel & (np.abs(u) < half) & (v > 0) & (v < made_of['pocket'][3])
                    flap_end = made_of['pocket'][4] + 0.008 * (1.0 - np.abs(u) / half)
                    flap = inside & (v < flap_end)
                    height += 0.0009 * inside + 0.0007 * flap
                    rim = np.minimum(half - np.abs(u), np.minimum(v, made_of['pocket'][3] - v))
                    shade -= STITCHED * inside * _stitches(rim - 0.003, u + v)
                    shade -= SEAM_LINE * 2.6 * inside * _band(v - flap_end - 0.0006, 0.0009)
                    shade += 12 * flap
                    shade -= 8 * inside * ~flap
                    shade -= 20 * panel * ~inside * (np.abs(u) < half + 0.002) * (v > made_of['pocket'][3]) * (v < made_of['pocket'][3] + 0.005)  # its shade on the hide under it
                    studs |= flap & (np.hypot(u, v - flap_end + 0.007) < 0.0042)
                    slit = below - made_of['welt'][1] * tall + made_of['welt'][3] * u
                    on_welt = panel & (np.abs(u) < made_of['welt'][2] * build_w / 2)
                    shade -= SEAM_LINE * 2.2 * on_welt * _band(slit, 0.0013)
                    height -= 0.0006 * on_welt * (np.abs(slit) < 0.0013)
                    shade -= STITCHED * on_welt * _stitches(np.abs(slit) - 0.005, u)
                u, v = x + made_of['patch'][0] * build_w, below - made_of['patch'][1] * tall  # the wearer's left is -x
                rim = np.minimum(made_of['patch'][2] - np.abs(u), made_of['patch'][3] - np.abs(v))
                badge = panel & (rim > 0)
                shade = np.where(badge, 152 + 10 * (texture.grain(points, 0.003, seed=127) - 0.5) - 26 * (np.abs(v) < 0.0022) * (np.abs(u) < made_of['patch'][2] - 0.005), shade)
                shade -= STITCHED * badge * _stitches(rim - 0.002, u + v)
                height += 0.0006 * badge
                around_badge = np.hypot(x - made_of['badge'][0] * build_w, below - made_of['badge'][1] * tall) / made_of['badge'][2]
                lit_front = panel & ((around_badge < 0.42) | ((around_badge > 0.70) & (around_badge < 1.0)))
                height += 0.0006 * panel * (around_badge < 1.12)
                shade -= STITCHED * panel * (np.abs(around_badge - 1.12) < 0.06) * (np.mod(np.arctan2(x - made_of['badge'][0] * build_w, below - made_of['badge'][1] * tall), 0.5) < 0.3)
                for across, down in made_of['pins']:
                    studs |= panel & (np.hypot(x + across * build_w, below - down * tall) < made_of['pin'])
                badge &= ~studs
            shade = np.where(studs, 150 + 70 * (normals[:, 2] > 0.1), shade)
            height += 0.0016 * studs
            behind = vest & ~before & (normals[:, 1] < -0.2)
            mid = back_patch[0] * tall
            diamond = np.abs(x) / back_patch[1] + np.abs(below - mid) / back_patch[2]
            around_patch = np.hypot(x, (below - mid) * 0.9)
            emblem = (diamond < 1.0) & ((diamond > 0.72) | (diamond < 0.36))
            rockers = (around_patch > back_patch[3]) & (around_patch < back_patch[3] + back_patch[4]) & (np.abs(below - mid) > 0.55 * back_patch[2]) & (np.abs(x) < 1.7 * back_patch[1])
            reflective = (behind & (emblem | rockers)) | (lit_front & ~studs)
            shade = np.where(reflective, 186 + 10 * (texture.grain(points, 0.002, seed=125) - 0.5), shade)
            height += 0.0006 * reflective
            shade -= STITCHED * behind * ~reflective * ((np.abs(diamond - 1.06) < 0.03) & (np.mod(x + z, STITCH) < 0.6 * STITCH))
            shade -= SEAM_LINE * vest * ~before * _band(below - 0.105, 0.0005)  # its back yoke's seam
        else:
            over = np.abs(np.abs(x) - made['bands'][0]) < made['bands'][2] / 2
            round_chest = np.abs(below - made['bands'][1] * tall) < made['bands'][2] / 2
            reflective = vest & ~bound & (over | round_chest)
            shade = np.where(reflective, 178 + 9 * np.sin(2 * np.pi * (x + z) / 0.0018) * np.sin(2 * np.pi * (x - z) / 0.0018), shade)
            height += 0.0003 * reflective
            tape_edge = np.minimum(np.abs(np.abs(np.abs(x) - made['bands'][0]) - made['bands'][2] / 2), np.abs(np.abs(below - made['bands'][1] * tall) - made['bands'][2] / 2))
            shade -= SEAM_LINE * vest * ~bound * _band(tape_edge, 0.0005)
            closure = vest & front & before
            shade -= SEAM_LINE * 1.6 * closure * _band(x, 0.0007)
            shade -= STITCHED * closure * _stitches(np.abs(x) - 0.006, z)
        grime = np.where(vest, 0.5 * grime, grime)
        trim, stripe, snap, ink = trim & ~vest, stripe & ~vest, (snap & ~vest) | studs, ink & ~vest
    if token == 'chest' and (cut.get('back') or cut.get('breast')) and worn_over != 'cut-off':  # stencilled words (`BACK_WORD`): across the shoulder blades, and over
        # the wearer's left breast; their ink cracked with wear. Read from behind, the wearer's left is on the reader's left
        from . import motif
        worded = np.zeros(len(points), bool)
        if cut.get('back'):
            lines = str(cut['back']).split('/')
            letter = min(BACK_WORD[0], BACK_WORD[1] / (motif.LETTERED[0] / 6.0 * max(map(len, lines)))) * build_w
            behind = (normals[:, 1] < -0.25) & (points[:, 1] < marks['neck'][1]) & ~hooded
            first = PATCH_BACK[0] if cut.get('hood') else BACK_WORD[2]  # under a hood's bag, where a cut-off's patch lies: across the shoulder blades it was half hidden
            for row, word in enumerate(lines):
                worded |= behind & motif.lettered(word, x, first * tall + row * 1.5 * letter - below, letter, neat=True)
        if cut.get('breast') and worn_over is None:
            word = str(cut['breast'])
            letter = min(BACK_WORD[4], BACK_WORD[5] / (motif.LETTERED[0] / 6.0 * len(word))) * build_w
            worded |= front & throat & motif.lettered(word, -(x - at_pocket['x']), POCKET['top'] * tall - NAME[2] - letter / 2 - below, letter, neat=True)
        worded &= (role('shell') | vest) & (texture.grain(points, 0.0035, seed=147) > 0.36 * wear)
        shade = np.where(worded, (PRINT_INK[1] if cut.get('ink') == 'dark' else BACK_WORD[3]) + 8 * (texture.grain(points, 0.002, seed=149) - 0.5), shade)
        height += 0.00012 * worded
        stripe |= worded
        reflective = reflective | (worded & vest)
    if cut.get('soiled'):  # grease and dirt (`SOIL`): wiped down the front and rubbed into the sleeves, in broad ragged patches
        wiped = _smooth(0.50, 0.76, texture.grain(points * np.array([1.0, 1.0, 0.6]), 0.065, seed=221 + sum(map(ord, token)) % 5))
        where = (0.35 + 0.65 * front) if token == 'chest' else 1.0
        grime = grime + SOIL['shirt'] / 26.0 * wiped * where * (0.5 + 0.9 * texture.grain(points, 0.007, seed=223)) * ~vest
    if cut.get('torn'):  # torn: ragged holes, what is under them in shadow, their edges frayed pale
        rip = texture.grain(points * np.array([1.0, 1.0, 0.6]), SHIRT_TORN[0], seed=181 + sum(map(ord, token)) % 7)
        strands = np.sin(2 * np.pi * z / 0.0019)
        sound = role('shell') & ~vest & ~ink & ~stripe & ~snap & ~tie & ~badge & ~hooded
        hole = sound & (rip > SHIRT_TORN[1])
        frayed = sound & (rip > SHIRT_TORN[1] - SHIRT_TORN[2]) & ~hole
        lip = texture.grain((points + np.array([0.0, 0.0, HOLE[1]])) * np.array([1.0, 1.0, 0.6]), SHIRT_TORN[0], seed=181 + sum(map(ord, token)) % 7) <= SHIRT_TORN[1]
        shade = np.where(hole, HOLE[0] - 46.0 * lip, shade)  # the wearer's skin in it, in the cloth's shade under its upper edge
        height = np.where(hole, -0.0010, height)
        shade += 34 * frayed * (0.4 + 0.6 * (strands > 0.2))
        grime = np.where(hole, 0.0, grime)
        holed = hole
    if tie.any():  # a necktie: a woven silk, its ribs running across it on the slant, its knot's wraps
        knot = marks['tie']['knot']  # (top, bottom) heights
        ribs = np.sin(2 * np.pi * (x + z) / 0.0017)
        shade = np.where(tie, TIE_SHADE + 5 * ribs + 6 * (texture.grain(points, 0.004, seed=41) - 0.5), shade)
        height = np.where(tie, 0.00007 * ribs, height)
        on_knot = tie & (z > knot[1]) & (normals[:, 1] > 0.2)
        wrap = (z - knot[1]) - 0.45 * (knot[0] - knot[1]) + 0.55 * x  # the last wrap across the knot's front, on the slant
        shade -= SEAM_LINE * 1.5 * on_knot * _band(wrap, 0.0007)
        height += 0.0008 * on_knot * (wrap > 0)
        shade -= 22 * tie * (z < knot[1]) * (1 - _smooth(0.0, 0.012, knot[1] - z))  # the knot's shade on the blade under it
        grime = np.where(tie, 0.0, grime)
    shade = np.where(role('hem'), shade * INSIDE_SHADE, shade)  # a sleeve's top (`cap`) shows with the arm raised: it is cloth
    if opened is not None:
        shade *= 1.0 - AO_DARK * (1.0 - np.clip(opened, 0.0, 1.0))
    # wear: a slight mottle, grime where it gathers, as the brief's `wear` has it
    mottle = texture.grain(points, 0.03, seed=7) - 0.5
    fine = texture.grain(points, 0.004, seed=11) - 0.5
    shade += wear * (20 * mottle + 8 * fine) + wear * WEATHER * weathered(points, normals, 201)
    shade -= wear * 26 * np.clip(grime, 0, 2.0 if cut.get('soiled') else 1.0) * (0.5 + texture.grain(points, 0.012, seed=37))
    layer = np.where(snap, export.LAYERS['metal1'], np.where(trim, export.LAYERS['leather1'], np.where(stripe, export.LAYERS['cloth2'], export.LAYERS['cloth1'])))
    layer = np.where(hooded, export.LAYERS['leather2'], layer)
    if worn_over == 'cut-off':
        layer = np.where(vest & ~studs, np.where(reflective, export.LAYERS['metal2'], export.LAYERS['cloth2']), layer)
        layer = np.where(badge, export.LAYERS['leather1'], layer)
    elif worn_over is not None:  # the vest the second leather, its reflective bands the second cloth, with the shirt's own bands. In a metal channel the
        # vest read as bronze at any shade and its bands near black (client, 2026-12-22): the client draws a metal channel as metal, dark under a dark sky
        layer = np.where(vest & ~studs, np.where(reflective, export.LAYERS['cloth2'], export.LAYERS['leather2']), layer)
    layer = np.where(tie, export.LAYERS['cloth2'], layer)
    layer = np.where(ink & ~snap, export.LAYERS['metal2' if hooded.any() or cut.get('lit_print') else 'leather2'], layer)  # `lit_print`: with the back patch, where a glow lights both
    layer = np.where(holed, export.LAYERS['skin'], layer)
    if token == 'chest' and cut['neck'] == 'open':  # the bare chest in the open neck: the body's own skin (`laid_part` copies its
        # shades in), its edges the shirt's fronts laid open, shaded where they turn, a thin chain hung across it
        edge = OPEN[0] * np.clip(1 - below / OPEN[1], 0, 1) ** 0.8 - np.abs(x)
        lapel = throat & ~bare & (below < OPEN[1] + 0.01) & (edge > -0.012)
        shade -= 30 * lapel * (1 - _smooth(-0.012, 0.0, edge))
        shade += 14 * lapel * _band(edge + 0.002, 0.0012)
        chain = bare & (np.abs(below - CHAIN[0] * (0.25 + 0.75 * (1 - (x / OPEN[0]) ** 2))) < CHAIN[1])
        layer = np.where(bare, export.LAYERS['skin'], layer)
        layer = np.where(chain, export.LAYERS['metal1'], layer)
        shade = np.where(chain, 175 + 40 * (np.sin(2 * np.pi * x / 0.003) > 0), shade)
        height = np.where(bare, 0.0, height) + 0.0006 * chain
    shade = np.where(tie, TIE_SHADE + EVEN * (shade - TIE_SHADE), shade)
    if cut.get('dark'):  # a black shirt: its cloth and trim drawn low on the neutral grey row, as dress trousers are (`DRESS_SHADE`, `EVEN`)
        dark = np.isin(layer, [export.LAYERS['cloth1'], export.LAYERS['leather1']]) | hooded
        shade = np.where(dark, DARK_SHADE + DARK_EVEN * (shade - SHADE), shade)
    if cut.get('dark_vest'):  # a cut-off of black or dark leather: its hide drawn low, where a brown row reads a dark brown and the darkest row black
        hide = vest & (layer == export.LAYERS['cloth2']) & ~badge
        shade = np.where(hide, DARK_VEST + DARK_EVEN * (shade - SHADE), shade)
    strips = role('rag')  # a cut-off's ragged hem or fringe (`rag_strips`): its hide, cut into strips, paler where each is torn off
    if strips.any():
        fallen = np.clip((marks['waist'][2] - z) / 0.09, 0.0, 1.0)
        hide = (DARK_VEST if cut.get('dark_vest') else SHADE - 20.0) + 9 * (texture.grain(points, 0.006, seed=197) - 0.5) + 22 * _smooth(0.6, 1.0, fallen) * (texture.grain(points, 0.003, seed=199) > 0.4)
        shade = np.where(strips, hide, shade)
        height = np.where(strips, 0.0002, height)
        layer = np.where(strips, export.LAYERS['cloth2'], layer)
    return np.clip(np.round(shade), texture.SHADES[0], texture.SHADES[1]).astype(int), layer, height


WEATHER = 2.0  # how strongly `weathered` draws a part at the brief's `wear` 0.5: once was too clean beside the reference (user, 2026-12-05)


def weathered(points, normals, seed, fade=14.0, blotch=14.0, spots=12.0):
    """How much lighter (above zero) or darker each texel of a worn garment is drawn: broad uneven fading and the
    patches between, the sun's bleaching on what faces up, grime gathered in ragged blotches and a scatter of small
    stains. Scaled by the caller by `wear` and `WEATHER`."""
    points, normals = np.asarray(points, float), np.asarray(normals, float)
    shift = 24.0 * (texture.grain(points, 0.08, seed=seed) - 0.5) + 12.0 * (texture.grain(points, 0.022, seed=seed + 1) - 0.5)
    shift += fade * np.clip(normals[:, 2], 0.0, 1.0)
    ragged = 0.6 + 0.8 * texture.grain(points, 0.005, seed=seed + 3)
    shift -= blotch * _smooth(0.66, 0.80, texture.grain(points, 0.045, seed=seed + 2)) * ragged
    shift -= spots * _smooth(0.78, 0.84, texture.grain(points, 0.009, seed=seed + 4))
    return shift


def dusted(points, ground, seed, reach=0.40, strength=26.0):
    """How much lighter each texel is drawn for the street's dust: thickest at the ground, gone `reach` metres above
    it, settled unevenly."""
    up = np.asarray(points, float)[:, 2] - ground
    return strength * (1.0 - _smooth(0.0, reach, up)) ** 1.5 * (0.4 + 1.2 * texture.grain(points, 0.012, seed=seed))


def write_relief(resources, name, image, rough=None):
    """`texture.write_relief` with the normal map brought down to `RELIEF_SIDE` texels a side (`texture.relief_at`)."""
    return texture.write_relief(resources, name, texture.relief_at(image, RELIEF_SIDE), rough=rough)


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


GROUPS = (('shell', 'cuff', 'dome', 'cap'), ('collar',), ('hem',), ('sole',), ('hood',), ('tie',), ('pad',), ('rag',))


def kind_of(token):
    """The kind of part a token names, as `SLOT_LIMIT` has them: 'legl' -> 'leg'."""
    return token if token in ('chest', 'pelvis') else token[:-1]


def laid_part(xatlas, token, part, marks, own, bones, wear=0.5, legs=None):
    """A part laid out and coloured: {'v', 'f', 'uv', 'n', 'tint': (shade, layer), 'relief', 'rough'} in body space.
    An upper arm holds the body's skin below its sleeve, laid out as `bodyskin.worn` lays it: the cloth in the quarter
    from texture coordinate 0, the body's whole textures in the quarter that ends at 1."""
    v, f, roles = part['v'], part['f'], part['role']
    skin = roles == ROLES.index('skin')
    normals = normals_by_role(v, f, roles, GROUPS)
    if skin.any():
        normals[np.unique(f[skin])] = part['skin_n'][np.unique(f[skin])]
    cloth = f[~skin]
    kind = kind_of(token)
    limit = SLOT_LIMIT[kind]
    mapping, laid, uvs, side = texture.laid_out(xatlas, v, cloth, limit)
    side = limit if kind in ('bicep', 'fore') else max(side, limit // 2)  # a sleeve's cloth takes its whole quarter: the arm's skin beside it is drawn at half the body's size
    span = texture.texel_span(v[mapping], laid, uvs, side)
    covered, points, owner, opened = texels(v[mapping], laid, uvs, side, part.get('ao', np.ones(len(v)))[mapping])
    face_normals = _unit(np.cross(*(v[mapping][laid[:, k]] - v[mapping][laid[:, 0]] for k in (1, 2))))
    flat_roles = roles[~skin][np.maximum(owner, 0)].reshape(-1)
    at = points.reshape(-1, 3), flat_roles, face_normals[np.maximum(owner, 0)].reshape(-1, 3)
    if kind in ('pelvis', 'leg', 'shin', 'foot'):
        painter = paint_shoe if kind == 'foot' else paint_trousers
        shade, layer, height = painter(token, *at, marks, legs, wear, opened.reshape(-1))
    elif kind == 'fore' and (marks.get('forearms') or {}).get('kind') == 'shirt sleeves':
        shade, layer, height = paint_sleeve(token, *at, split.bone_line(bones, token), marks, wear, opened.reshape(-1))
    elif kind in ('fore', 'hand'):
        forearms = marks.get('forearms') or design.DEFAULTS['forearms']['knit sleeves']
        forearms = {**design.DEFAULTS['forearms']['knit sleeves'], **forearms}  # a glove on a long sleeve: no knit sleeve's settings
        elbow, wrist = split.bone_line(bones, 'fore' + token[-1])
        cut_off = kind == 'hand' and (marks.get('hands') or {}).get('kind') == 'fingerless gloves'
        gear_kind = FOREARM_GEAR.get((marks.get('forearms') or {}).get('kind')) if kind == 'fore' else None
        shade, layer, height = paint_arm(token, *at, (elbow, wrist), wear, opened.reshape(-1), sleeve_from=forearms['from'], marked=forearms['marks'] and gear_kind is None,
                                         gear=gear_kind,
                                         fingerless=float(((v - wrist) @ seams.unit(wrist - elbow)).max()) if cut_off else None,
                                         bare_wrist=kind == 'hand' and marks.get('forearms') is None and 'hands' in marks)
        if kind == 'hand':  # a fingerless glove's fingers: the body's own skin
            shade = skin_shades(at[0], shade, layer, covered.reshape(-1), own(token))
        elif gear_kind == 'straps':  # a strapped forearm's bare skin: the body's own, darker where a strap's shade was painted on it
            shade = skin_shades(at[0], shade, layer, covered.reshape(-1), own(token)) + np.where(layer == export.LAYERS['skin'], shade - ARM_STRAPS[3], 0.0)
    else:
        start, end = split.bone_line(bones, token) if token != 'chest' else (None, None)
        sleeve = marks.get('shirt', SHIRT)['sleeve']['to']
        hem = None if token == 'chest' else (start, seams.unit(end - start), start + sleeve * np.linalg.norm(end - start) * seams.unit(end - start))
        shade, layer, height = paint(token, *at, marks, wear, hem, opened.reshape(-1))
        if token == 'chest':
            shade = skin_shades(at[0], shade, layer, covered.reshape(-1), own('chest'))
    shade, layer, height = (a.reshape(side, side) for a in (shade, layer, height))
    _, shade, layer = texture.spread(covered, shade, layer, passes=None)
    image = relief(height, covered, span)
    rough = np.full((side, side), GLOVE_ROUGH if kind == 'hand' else ROUGH)
    glow = None
    lit = marks.get('glow')  # the design's: what this part draws in its lit channel glows from within (`write_part`)
    if lit is not None and kind in lit['channels'] and (layer == export.LAYERS[lit['channels'][kind]]).any():
        glow = (layer == export.LAYERS[lit['channels'][kind]])[..., None] * np.asarray(lit['colour'], float) * (GLOW[0] + (1.0 - GLOW[0]) * shade[..., None] / 255.0)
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
        if glow is not None:
            glow = quartered(glow, np.zeros(np.shape(body['relief'])[:2] + (3,)))
        out_v = np.concatenate([out_v, v[used]])
        out_f = np.concatenate([out_f, faces])
        out_uv = np.concatenate([uvs / 2, 0.5 + part['skin_uv'][used] / 2])
        out_n = np.concatenate([out_n, normals[used]])
    return {'v': out_v, 'f': out_f, 'uv': out_uv, 'n': _unit(out_n), 'tint': (shade, layer), 'relief': image, 'rough': rough, 'span': span,
            **({} if glow is None else {'glow': glow})}


def eased_in(values, faces, unread, points, rounds=40):
    """`values` with the vertices `unread` given what their neighbours across `faces` have, spread in from the read
    ones; vertices at one place of `points` (a seam's) count as one, read if any of them is."""
    values = np.array(values, float)
    if not len(unread):
        return values
    place = mesh_ops.weld_ids(points, split.WELD)
    size = int(place.max()) + 1
    blank = np.zeros(len(values), bool)
    blank[unread] = True
    known = np.bincount(place[~blank], minlength=size)
    at = np.where(known > 0, np.bincount(place[~blank], weights=values[~blank], minlength=size) / np.maximum(known, 1), 1.0)
    edges = place[np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])]
    a, b = np.concatenate([edges, edges[:, ::-1]]).T
    count = np.maximum(np.bincount(a, minlength=size), 1)
    for _ in range(rounds):
        at = np.where(known > 0, at, np.bincount(a, weights=at[b], minlength=size) / count)
    values[unread] = at[place[unread]]
    return values


def skin_shades(points, shade, layer, covered, body):
    """`shade` with each covered texel painted as skin (an open neck's bare chest) given the body's own skin shade
    under it: the body part `body`'s tint read where its nearest vertices' texture coordinates point."""
    mine = covered & (layer == export.LAYERS['skin'])
    if not mine.any():
        return shade
    from scipy.spatial import cKDTree
    want = points[mine]
    corners = body['v'][body['f']]
    _, near = cKDTree(corners.mean(axis=1)).query(want, k=8)
    best, best_uv = np.full(len(want), np.inf), np.zeros((len(want), 2))
    for k in range(near.shape[1]):  # each texel on the nearest of its candidate faces, by its point's projection
        a, b, c = (corners[near[:, k], j] for j in range(3))
        ab, ac, ap = b - a, c - a, want - a
        d00, d01, d11 = (ab * ab).sum(1), (ab * ac).sum(1), (ac * ac).sum(1)
        d20, d21 = (ap * ab).sum(1), (ap * ac).sum(1)
        den = np.maximum(d00 * d11 - d01 * d01, 1e-12)
        v_, w_ = np.clip((d11 * d20 - d01 * d21) / den, 0, 1), np.clip((d00 * d21 - d01 * d20) / den, 0, 1)
        total = np.maximum(v_ + w_, 1.0)
        v_, w_ = v_ / total, w_ / total
        on = a + v_[:, None] * ab + w_[:, None] * ac
        gap = np.linalg.norm(want - on, axis=1)
        uvs = body['uv'][body['f'][near[:, k]]]
        closer = gap < best
        best = np.where(closer, gap, best)
        best_uv[closer] = ((1 - v_ - w_)[:, None] * uvs[:, 0] + v_[:, None] * uvs[:, 1] + w_[:, None] * uvs[:, 2])[closer]
    uv = best_uv
    tint = body['tint']
    rows = np.clip((uv[:, 1] % 1.0 * tint.shape[0]).astype(int), 0, tint.shape[0] - 1)
    columns = np.clip((uv[:, 0] % 1.0 * tint.shape[1]).astype(int), 0, tint.shape[1] - 1)
    shade = shade.copy()
    shade[mine] = tint[rows, columns, 0]
    return shade


# --- Trousers and shoes: the legs' parts cut as the shirt is, from the body's own ---

LEG = {'pelvis': (0.012, 0.006), 'thigh': (0.017, 0.007), 'shin': (0.013, 0.006)}  # (metres off the body, least gap) of each trouser part
LEG_HANG = {'thigh': 0.25, 'shin': 0.04}  # metres a trouser leg draws in for each metre it falls below what holds it out
JOIN_GATHER = 0.08  # metres from the knee and the ankle over which a trouser leg is drawn to its join, so no shelf is left there
KNEE_FLARE = (0.002, 0.05)  # metres inside the knee's envelope a shin's top is drawn out to, and below the plane that eases off
SEEN_INSIDE = 0.85  # a trouser end's dome and cap are drawn this much of their cloth's shade: a hem's underside is seen from below
TOE_BOX = (0.62, 0.80)  # a shoe's toe box: from this far along the foot (0 heel, 1 toe) its slices are raised and widened to the ball's, rounding off past the second
BOOT_FADE = 0.03  # metres past the ankle's envelope a boot's foot is drawn in to it less and less: its toe box is its own
SHOE_LOOSE, SHOE_GAP = 0.005, 0.003  # metres a shoe stands off the foot, and at the least
SHOE_BRIDGE = 90  # rounds the foot is evened before the shoe is kept off it: a shoe does not show the toes
RELAX = 60  # rounds a shoe is evened over its toe box
SOLE = 0.010  # metres up the side of the shoe its sole runs
FLAT = 0.005  # metres above the sole a shoe's point is laid flat on it
WELT = 0.004  # metres the sole stands out round the shoe
GROUND = 0.003  # metres the sole's tread lies below the bare foot's lowest point


def token_of(slot, side):
    """The model token of a slot on a side: 'thigh' and 'l' make 'legl'."""
    return {'chest': 'chest', 'pelvis': 'pelvis', 'neck': 'neck', 'bicep': 'bicep' + side, 'thigh': 'leg' + side, 'shin': 'shin' + side,
            'foot': 'foot' + side, 'forearm': 'fore' + side, 'hand': 'hand' + side}[slot]


def hung_along(points, start, end, slope):
    """`points` hung (`hung`) down the line from `start` to `end`, a limb's bone, as cloth falls from its widest."""
    along = seams.unit(np.asarray(end, float) - start)
    down = np.array([0.0, 0.0, -1.0])
    axis, cos = np.cross(along, down), float(along @ down)
    sin = float(np.linalg.norm(axis))
    if sin < 1e-9:
        turn = np.eye(3) if cos > 0 else np.diag([1.0, -1.0, -1.0])
    else:
        k = axis / sin
        skew = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        turn = np.eye(3) + sin * skew + (1 - cos) * skew @ skew
    local = (np.asarray(points, float) - start) @ turn.T
    local = hung(local, np.zeros(3), 0.0, -float(np.linalg.norm(np.asarray(end, float) - start)), slope)
    return local @ turn + start


HIP_GATHER = (0.09, 0.012, 0.35, 0.85, 0.035)  # (`seat_gathered`) metres over a hip's joint the seat and the lap are drawn in to the leg; what they are left
# standing outside the joint's envelope there; round the joint, how far toward the body's middle (the cosine of the way from straight inward) it is done in
# full and where not at all; and metres from the body's middle over which it eases in. The knee and the ankle are drawn to their joins (`JOIN_GATHER`);
# the seat was not, and ended 15 to 32 mm outside the thigh, a rim hung round each leg (user, 2026-12-24: the shape fixes with the detail pass)
TAUT = (0.02, 0.014, ('uniform trousers', 'street trousers'))  # (`taut_leg`) metres of a leg read together, the most a point is set out, and the kinds of
# trousers whose thighs are drawn taut: the kinds added on 2026-12-22 (the published kinds' builds are pinned as they are)


def outline(across, ways):
    """How far out the convex outline of the points `across` ((n, 2), round the origin) reaches along each of the unit
    `ways` ((m, 2)); None where the origin lies outside it or the points span no area."""
    import scipy.spatial
    across = np.asarray(across, float)
    if len(across) < 4:
        return None
    try:
        hull = scipy.spatial.ConvexHull(across)
    except scipy.spatial.QhullError:
        return None
    normal, offset = hull.equations[:, :2], hull.equations[:, 2]
    if (offset >= 0).any():
        return None
    reach = np.asarray(ways, float) @ normal.T
    return np.where(reach > 1e-9, -offset / np.where(reach > 1e-9, reach, 1.0), np.inf).min(axis=1)


def taut_leg(points, start, end, slice_=TAUT[0], most=TAUT[1]):
    """`points`, a trouser leg's, drawn taut round the limb from `start` to `end`: each set out from the limb's line to
    the convex outline of the leg at its height, as cloth lies over what stands out under it and does not follow a
    hollow beside it, by `most` at the most. The Human male's thigh has a ridge down its front a centimetre proud of
    the hollows either side; a leg cut `LEG`'s gap off it kept the ridge, which stood through a strap round the thigh
    as a fin (user, 2026-12-22: "shouldn't the strap stay where it is and whatever is protruding down the thigh be
    fixed?"). Read `slice_` of the leg at a time with the slices either side, each point's distance first divided
    by the leg's own taper so a slice's outline is not its widest ring's."""
    points = np.array(points, float)
    start, end = np.asarray(start, float), np.asarray(end, float)
    axis = seams.unit(end - start)
    rel = points - start
    along = rel @ axis
    flat = rel - along[:, None] * axis
    u = seams.unit(np.cross(axis, np.array([0.0, 1.0, 0.0])))
    w = np.cross(axis, u)
    radius = np.maximum(np.hypot(flat @ u, flat @ w), 1e-9)
    ways = np.column_stack([flat @ u, flat @ w]) / radius[:, None]
    taper = np.maximum(np.polyval(np.polyfit(along, radius, 2), along), 1e-6) if len(points) > 8 else np.ones(len(points))
    level = radius / taper
    rows = np.floor(along / slice_).astype(int)
    out = level.copy()
    for row in np.unique(rows):
        window = (rows >= row - 1) & (rows <= row + 1)
        mine = rows == row
        reach = outline(ways[window] * level[window, None], ways[mine])
        if reach is not None:
            out[mine] = np.maximum(level[mine], np.minimum(reach, level[mine] + most / taper[mine]))
    return start + along[:, None] * axis + flat * (out / level)[:, None]


def seat_gathered(points, point, normal, ring, outward, middle=0.0, gather=HIP_GATHER):
    """`points` of a pelvis with what stands outside a hip's envelope `ring` (16 radii about the joint's axis, `seams.frame`) drawn in to
    `gather[1]` outside it: fully at the joint's plane, less with the height over it, none `gather[0]` over it (one smooth slope, no shelf);
    on the leg's own side of the body (`outward` is its sign along x, `middle` the body's middle) and not toward the crotch, which is no leg's."""
    points = np.array(points, float)
    normal = seams.unit(normal)
    u, w = seams.frame(normal)
    relative = points - point
    height = relative @ normal
    flat = np.stack([relative @ u, relative @ w], axis=1)
    radius = np.linalg.norm(flat, axis=1)
    target = seams.around(ring, np.arctan2(flat[:, 1], flat[:, 0]) % (2 * np.pi)) + gather[1]
    way = (flat @ np.stack([u, w])) / np.maximum(radius, 1e-9)[:, None]  # each point's way out from the joint's axis
    inward = way[:, 0] * -outward  # 1: straight toward the body's middle
    t = np.clip(1.0 - (np.abs(height) - PLATEAU) / gather[0], 0.0, 1.0)
    weight = t * t * (3 - 2 * t) * (1.0 - _smooth(gather[2], gather[3], inward)) * _smooth(0.0, gather[4], (points[:, 0] - middle) * outward)
    moved = np.where(radius > target, radius + weight * (target - radius), radius)
    scale = np.where(radius > 1e-9, moved / np.maximum(radius, 1e-9), 1.0)
    return point + height[:, None] * normal + (flat * scale[:, None]) @ np.stack([u, w])


def fitted(token, slot, side, bones, skin, own, contract, body, built, loose, gap, tier=None, shape=None, bridge=BRIDGE, gathered=False):
    """A garment part cut from the body's part `token` (of `slot`, on `side`): its points stood `loose` off the body
    (metres, or one per point), evened as cloth and its folds smoothed out, shaped by `shape` (points -> points), then
    each end brought to the seam contract as the shirt's are: an over end drawn to the join over `JOIN_GATHER` and held
    `MARGIN` outside its envelope, its cap the dome into the part under it; an under end run past its plane by the
    overlap, held inside its envelope and drawn back under the garment part over it (`built`, by token). Returns
    ({'v', 'f', 'role'}, notes)."""
    tier = TIER if tier is None else tier
    part = own(token)
    v, f, n = np.asarray(part['v'], float), np.asarray(part['f'], int), np.asarray(part['n'], float)
    skin_only = unlined(v, f)
    if not skin_only.all():  # a garment is cut from the part's skin, not from a lining inside it as well
        used, f = np.unique(f[skin_only], return_inverse=True)
        v, n, f = v[used], n[used], f.reshape(-1, 3)
        for loop in loops(v, f, touching=True):  # and where the lining met the skin, the skin is closed: each hole fanned from its middle
            loop = np.asarray(loop, int)
            f = np.concatenate([f, np.stack([np.roll(loop, -1), loop, np.full(len(loop), len(v))], axis=1)])
            v, n = np.concatenate([v, v[loop].mean(axis=0)[None]]), np.concatenate([n, _unit(n[loop].mean(axis=0))[None]])
    budget = bake.BUDGET['chest' if slot == 'chest' else 'slot'] - ROOM
    if len(f) > budget:  # a dense body part thinned first, its ends as they are
        kept, f, _ = reduce.reduce(v, f, budget)
        v, n = v[kept], n[kept]
    body_part = lambda name: (np.asarray(skin[name][0], float), np.asarray(skin[name][1], int))
    ways = smooth_ways(v, f, n)
    loose = np.broadcast_to(np.asarray(loose(v, ways) if callable(loose) else loose, float), (len(v),))
    shell = draped(v + loose[:, None] * ways, v, ways, f, gap, bridge=bridge)
    shell = untangled(shell, v, ways, f, gap)
    if shape is not None:
        shell = shape(shell, v, ways, f)
    role = np.full(len(f), ROLES.index('shell'))
    notes = {}
    ends = [(joint, letter) for joint in registry.SLOT_JOINTS[slot] for letter in seams.sides(joint) if side is None or letter in (side, 'c')]
    for joint, letter in ends:
        spec = seams.JOINTS[joint]
        point, normal = seams.plane(bones, joint, 'l' if letter == 'c' else letter)
        normal = seams.unit(normal)
        ring = np.asarray(seams.envelope(contract, joint, body, tier, None if letter == 'c' else letter))
        beyond = (v[f].mean(axis=1) - point) @ normal  # per face, how far past the plane into the under part
        # the body part's end: its faces inside its neighbour past the plane, or turned to face along the joint's axis
        # (the closed end rounding in); the bare foot runs up inside the shin, but the trouser leg over it is still seen
        axial = np.abs(_unit(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])) @ normal) > 0.5
        if spec['over'] == slot:
            other = token_of(spec['under'], letter)
            role[inside({'v': v, 'f': f}, [body_part(other)]) & ((beyond > 0) | axial) & (role == ROLES.index('shell'))] = ROLES.index('dome')
            if joint in ('knee', 'ankle'):  # one width either side of the join: drawn in to it, then held out of its envelope
                shell = shaped(shell, point, normal, ring + 2 * MARGIN, under=True, blend=JOIN_GATHER)
            if joint == 'hip' and gathered:  # the seat and the lap drawn in to each leg, so no rim hangs round it
                shell = seat_gathered(shell, point, normal, ring, -1.0 if letter == 'l' else 1.0, middle=float(np.asarray(bones['belt_g'], float)[0, 3]))
            shell = shaped(shell, point, normal, ring, under=False)
        else:
            other = token_of(spec['over'], letter)
            cap = inside({'v': v, 'f': f}, [body_part(other)]) & ((beyond < 0) | axial)
            for _ in range(3):  # read again after each stretch: a sector stretched pulls its neighbours along only partly
                height = (shell - point) @ normal
                # how far the end runs past the plane in each direction round the joint, read as the gate reads it
                limit = bake.REACH * max(np.max(seams.envelope(contract, joint, body, t, None if letter == 'c' else letter)) for t in registry.TIERS)
                depth = bake._past(shell, f, point, normal, limit)
                wanted = float(seams.overlap(contract, joint, body, tier)) + DEEPER
                # each direction stretched as far as it falls short, `STRETCH` times at the most, read round between them
                factor = np.where(depth > (0.001 if slot == 'foot' else 0.01), np.clip(wanted / np.maximum(depth, 1e-9), 1.0, FOOT_STRETCH if slot == 'foot' else STRETCH), 1.0)
                u, w = seams.frame(normal)
                factor = seams.around(factor, np.arctan2((shell - point) @ w, (shell - point) @ u))  # a sector is centred on its direction (`seams.sectors`)
                shell = shell + np.where(height < 0, height * (factor - 1.0), 0.0)[:, None] * normal
            shell = shaped(shell, point, normal, ring, under=True, fade=BOOT_FADE if slot == 'foot' else None)
            if joint == 'knee' or (joint == 'elbow' and slot == 'forearm'):  # its top drawn out to the envelope, so no lip is
                # seen under the thigh's hem (2026-12-05), nor under a long sleeve's upper arm at the elbow (2026-12-22)
                shell = flared(shell, point, normal, ring - KNEE_FLARE[0], KNEE_FLARE[1])
            hidden = wound(v, *body_part(other)) > 0.5
            role[cap] = ROLES.index('cap')
            if other in built:
                shell, out = tucked(shell, ways, hidden, (built[other]['v'], built[other]['f']))
                notes[joint + letter + 'TuckedOut'] = out
    notes['faces'] = int(len(f))
    notes['folded'] = int(flipped(shell, v, f).sum())
    return {'v': shell, 'f': f, 'role': role}, notes


def sole(foot_v):
    """A shape (`fitted`'s) laying a shoe's underside flat on a sole `GROUND` below the bare foot and standing its
    edge out by `WELT` round it, the sole running `SOLE` up its sides."""
    ground = float(np.asarray(foot_v)[:, 2].min()) - GROUND

    def shape(shell, base, ways, faces):
        shell = toe_box(np.array(shell, float), ground)
        push = boxed(np.array(shell, float), base)

        def hold(points):  # on the toe box, and on the sole: never below it, laid on it within `FLAT` of it
            points = push(points)
            points[:, 2] = np.where(points[:, 2] < ground + FLAT, ground, points[:, 2])
            return points
        shell = relaxed(hold(np.array(shell, float)), base, faces, hold)
        spread = base[:, :2] - base[:, :2].mean(axis=0)
        main = np.linalg.svd(spread, full_matrices=False)[2][0]  # heel to toe
        out = np.concatenate([_toe(spread, main), np.zeros((len(shell), 1))], axis=1)
        band = 1.0 - np.clip((shell[:, 2] - ground) / SOLE, 0.0, 1.0)
        shell += (WELT * band * (shell[:, 2] > ground + 1e-6))[:, None] * out
        return shell
    return shape, ground


def toe_box(points, ground, bins=24):
    """`points` of a shoe with its front made a toe box: each slice across the foot in front of the ball (`TOE_BOX`)
    raised off the sole and widened about its middle toward the ball's, a little lower and rounding off only toward
    the tip, where a foot's toes taper to a point and a slipper's sloping front would show (2026-12-05)."""
    points = np.array(points, float)
    plan = points[:, :2] - points[:, :2].mean(axis=0)
    main = np.linalg.svd(plan, full_matrices=False)[2][0]
    main = main if main[1] > 0 else -main  # heel to toe: the toe is forward, +y
    along = plan @ main
    across = plan @ np.array([-main[1], main[0]])
    t = (along - along.min()) / max(np.ptp(along), 1e-9)
    edges = np.linspace(0.0, 1.0, bins + 1)
    middle = (edges[:-1] + edges[1:]) / 2
    which = np.clip(np.searchsorted(edges, t) - 1, 0, bins - 1)
    tall, low_side, high_side = (np.full(bins, np.nan) for _ in range(3))
    for k in range(bins):
        mine = which == k
        if mine.any():
            tall[k], low_side[k], high_side[k] = points[mine, 2].max() - ground, across[mine].min(), across[mine].max()
    ok = ~np.isnan(tall)
    tall, low_side, high_side = (np.interp(middle, middle[ok], a[ok]) for a in (tall, low_side, high_side))
    ball = int(np.searchsorted(middle, TOE_BOX[0]))
    tip = np.clip((middle - TOE_BOX[0]) / (1.0 - TOE_BOX[0]), 0.0, 1.0)
    want_tall = tall[ball] * (1.0 - 0.30 * tip ** 2)
    width = high_side - low_side
    want_width = width[ball] * np.clip(1.0 - np.clip((middle - TOE_BOX[1]) / (1.0 - TOE_BOX[1]), 0.0, 1.0) ** 3, 0.05, 1.0) ** 0.25
    lift = np.where(middle > TOE_BOX[0], np.clip(want_tall / np.maximum(tall, 1e-6), 1.0, 2.5), 1.0)
    spread = np.where(middle > TOE_BOX[0], np.clip(want_width / np.maximum(width, 1e-6), 1.0, 1.6), 1.0)
    centre = (low_side + high_side) / 2
    lift_at, spread_at, centre_at = (np.interp(t, middle, a) for a in (lift, spread, centre))
    points[:, 2] = ground + (points[:, 2] - ground) * lift_at
    sideways = np.array([-main[1], main[0], 0.0])
    points += ((across - centre_at) * (spread_at - 1.0))[:, None] * sideways
    return points


def relaxed(points, base, faces, hold, rounds=RELAX):
    """`points` evened over their neighbours `rounds` times, every way, each time held by `hold` (points -> points):
    a surface pushed onto a smooth one crumples where many points landed together; this lays them out on it again."""
    place = mesh_ops.weld_ids(base, split.WELD)
    count = int(place.max()) + 1
    first = np.zeros(count, int)
    first[place[::-1]] = np.arange(len(place))[::-1]
    shell = np.asarray(points, float)[first].copy()
    welded = place[np.asarray(faces, int)]
    pairs = welded[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    pairs = np.unique(np.sort(pairs[pairs[:, 0] != pairs[:, 1]], axis=1), axis=0)
    degree = np.maximum(np.bincount(pairs.ravel(), minlength=count), 1).astype(float)
    for _ in range(rounds):
        total = np.zeros_like(shell)
        np.add.at(total, pairs[:, 0], shell[pairs[:, 1]])
        np.add.at(total, pairs[:, 1], shell[pairs[:, 0]])
        shell += 0.5 * (total / degree[:, None] - shell)
        shell = hold(shell)
    return shell[place]


def boxed(points, foot, columns=40, rows=28, passes=3):
    """What holds a shoe's points (points -> points): each pushed out round the foot's length to the most the shoe's
    section reaches in its direction, evened across directions and along the foot, so the toes and the hollows
    between them are filled to one toe box."""
    foot = np.asarray(foot, float)
    middle = foot.mean(axis=0)
    flat = foot[:, :2] - middle[:2]
    main = np.linalg.svd(flat - flat.mean(axis=0), full_matrices=False)[2][0]
    axis = np.array([main[0], main[1], 0.0])
    up = np.array([0.0, 0.0, 1.0])
    side = np.cross(up, axis)

    def frame(p):
        rel = p - middle
        return rel @ axis, np.arctan2(rel @ up, rel @ side) % (2 * np.pi), np.hypot(rel @ up, rel @ side)
    along, angle, radius = frame(points)
    f_along, f_angle, f_radius = frame(foot)
    low, high = f_along.min() - 1e-6, f_along.max() + 1e-6
    row = lambda a: np.clip(((a - low) / (high - low) * rows).astype(int), 0, rows - 1)
    column = lambda t: (t / (2 * np.pi) * columns).astype(int) % columns
    reach = np.zeros((rows, columns))
    np.maximum.at(reach, (row(along), column(angle)), radius)  # the shell's own reach, so nothing is drawn in
    # a shoe bridges every hollow along the foot, as its arch: each direction reaches as far as the lesser of the most
    # before it and the most after it
    reach = np.maximum(reach, np.minimum(np.maximum.accumulate(reach, axis=0), np.maximum.accumulate(reach[::-1], axis=0)[::-1]))
    for _ in range(passes):
        reach = np.maximum(reach, (np.roll(reach, 1, axis=1) + np.roll(reach, -1, axis=1)) / 2)
        reach[1:-1] = np.maximum(reach[1:-1], (reach[:-2] + reach[2:]) / 2)
    for _ in range(2):  # and evened, never below what it was
        even = (np.roll(reach, 1, axis=1) + 2 * reach + np.roll(reach, -1, axis=1)) / 4
        even[1:-1] = (even[:-2] + 2 * even[1:-1] + even[2:]) / 4
        reach = np.maximum(reach, even)

    def hold(points):
        along, angle, radius = frame(points)
        wanted = reach[row(along), column(angle)]
        out = _unit(np.outer(np.cos(angle), side) + np.outer(np.sin(angle), up))
        within = (along >= low) & (along <= high)
        return points + (np.maximum(wanted - radius, 0.0) * within)[:, None] * out
    return hold


def _toe(spread, main):
    """Per point of a foot's plan, the way out of its outline: across the foot along its sides, rounding to straight
    ahead or behind toward the toe and the heel."""
    along = spread @ main
    across = spread - np.outer(along, main)
    reach = np.abs(along) / max(np.abs(along).max(), 1e-9)
    end = np.clip((reach - 0.6) / 0.4, 0.0, 1.0)
    return _unit(across * (1 - end)[:, None] + np.outer(np.sign(along) * end * 0.04, main))


BAGGY = {'thigh': (0.044, 0.25, 0.10), 'shin': (0.042, 0.0), 'inside': 0.022, 'boot': (0.14, 0.21, 0.014), 'grow': 0.09, 'fold': 2.0, 'slack': 0.0026, 'under a cloth': (-10.0, 140.0)}
# baggy trouser legs (`baggy`): a thigh's ease below a share of its length from the hip, and how it draws in as it falls; a shin's; the ease kept on the
# inside of a leg, where the other leg is; metres over the ankle's joint under which a shin hugs a tall boot, over which it has its ease in full, and
# its ease there (`boot_tops`: the leg bloused over the boot); how much the legs are grown before they fall as cloth; how much deeper their
# painted folds are, and the slack folds added; degrees round the left thigh, from its front toward its outside, that stay as cut under a hip cloth, which
# hangs there: the Human female's baggy thigh stood 4 mm through it running (`gear_motion`), and hung clearer of it the cloth stood off the leg (user,
# 2026-12-23: "The female's sash is also popping out over the thigh again"); that thigh is not grown before it falls either


def baggy_ease(start, end, out, full, base, from_share=0.0, boot=None, under=None):
    """A leg part's ease per point (`fitted`'s `loose`): `full` on its outside, front and back and `BAGGY['inside']` on
    the inside, where the other leg is (`out`: +1 or -1, the way its outside faces); `base` at its top, eased out to
    `full` by `from_share` of the way from `start` to `end`; with `boot` (the ankle's height), drawn in to a tall
    boot's shaft under it; with `under` (degrees round the leg from its front toward its outside, from and to), as it
    was cut there: a cloth hung over that side lies on the leg (`BAGGY['under a cloth']`)."""
    def ease(v, ways):
        along = seams.unit(np.asarray(end, float) - start)
        share = ((v - start) @ along) / float(np.linalg.norm(np.asarray(end, float) - start))
        mine = base + (full - base) * (_smooth(0.0, from_share, share) if from_share > 0 else 1.0)
        mine = np.minimum(mine, BAGGY['inside'] + (mine - BAGGY['inside']) * _smooth(-0.75, 0.0, ways[:, 0] * out))
        if under is not None:
            round_leg = np.degrees(np.arctan2(ways[:, 0] * out, ways[:, 1]))
            covered = _smooth(under[0] - 30.0, under[0], round_leg) * (1.0 - _smooth(under[1], under[1] + 30.0, round_leg))
            mine = mine + (np.minimum(mine, base) - mine) * covered
        if boot is not None:
            low, high, hugged = BAGGY['boot']
            mine = hugged + (mine - hugged) * _smooth(boot + low, boot + high, v[:, 2])
        return mine
    return ease


def trousers_and_shoes(bones, skin, own, contract, body, chest, feet='work boots', drawn_taut=False, baggy=None, gathered=False):
    """{'pelvis', 'legl', 'legr', 'shinl', 'shinr', 'footl', 'footr'}: the work trousers and shoes on one body, cut from
    its parts, each brought to the contract at its joins and drawn back under what goes over it (the shirt's chest
    over the trousers at the waist, the trousers over the shoes at the ankles), and the notes of their making. With
    `drawn_taut` each thigh is drawn taut round the leg (`taut`). `baggy` (`{'boot_tops': bool, 'hip_cloth': bool}` or None): the legs cut
    with ease (`BAGGY`), bloused over a tall boot's shaft or wide to the hem. `gathered`: the seat drawn in to each leg at the hip (`seat_gathered`)."""
    from . import boot
    made, notes = {}, {}
    built = {'chest': chest}
    loose, gap = LEG['pelvis']
    made['pelvis'], notes['pelvis'] = fitted('pelvis', 'pelvis', None, bones, skin, own, contract, body, built, loose, gap, gathered=gathered)
    built['pelvis'] = made['pelvis']
    for side in 'lr':
        hip, knee = split.bone_line(bones, 'leg' + side)
        _, ankle = split.bone_line(bones, 'shin' + side)
        loose, gap = LEG['thigh']
        outward = -1.0 if side == 'l' else 1.0  # the body's left is -x
        thigh_hang, shin_hang = LEG_HANG['thigh'], LEG_HANG['shin']
        if baggy is not None:
            loose = baggy_ease(hip, knee, outward, BAGGY['thigh'][0], loose, from_share=BAGGY['thigh'][1],
                               under=BAGGY['under a cloth'] if side == 'l' and baggy.get('hip_cloth') else None)
            thigh_hang, shin_hang = BAGGY['thigh'][2], BAGGY['shin'][1]
        token = 'leg' + side
        made[token], notes[token] = fitted(token, 'thigh', side, bones, skin, own, contract, body, built, loose, gap,
                                           shape=lambda shell, base, ways, faces, a=hip, b=knee, slope=thigh_hang: (taut_leg(hung_along(shell, a, b, slope), a, b) if drawn_taut
                                                                                                                      else hung_along(shell, a, b, slope)))
        built[token] = made[token]
        token = 'shin' + side
        loose, gap = LEG['shin']
        if baggy is not None:
            loose = baggy_ease(knee, ankle, outward, BAGGY['shin'][0], loose, boot=float(ankle[2]) if baggy.get('boot_tops') else None)
        made[token], notes[token] = fitted(token, 'shin', side, bones, skin, own, contract, body, built, loose, gap,
                                           shape=lambda shell, base, ways, faces, a=knee, b=ankle, slope=shin_hang: hung_along(shell, a, b, slope))
        built[token] = made[token]
        token = 'foot' + side
        foot_v = np.asarray(own(token)['v'], float)
        last = boot.Last(foot_v, float(foot_v[:, 2].min()) - GROUND, ankle=float(ankle[2]), style=boot.STYLES[feet])  # a work boot on a last, not the foot's own shape (user, 2026-12-05), sized to the body's foot
        made[token], notes[token] = fitted(token, 'foot', side, bones, skin, own, contract, body, built, SHOE_LOOSE, SHOE_GAP,
                                           shape=boot.shape(last), bridge=SHOE_BRIDGE)
        built[token] = made[token]
        shoe = made[token]
        sole_v, sole_f = boot.slab(last)
        shoe['f'] = np.concatenate([shoe['f'], sole_f + len(shoe['v'])])
        shoe['v'] = np.concatenate([shoe['v'], sole_v])
        shoe['role'] = np.concatenate([shoe['role'], np.full(len(sole_f), ROLES.index('sole'))])
        notes[token]['faces'] = int(len(shoe['f']))
        notes[token]['ground'] = round(last.ground, 4)
        notes[token]['size'], notes[token]['rise'] = round(last.size, 4), round(last.rise, 4)
        notes[token]['slab'] = last.style('SLAB')
    return made, notes


FOREARM_FROM = 0.16  # of the forearm from the elbow joint to the wrist: where the protective sleeve's top lies, the arm above it bare
FOREARM_LOOSE = (0.004, 0.0025)  # (metres off the arm, least gap): a knit sleeve, close but not painted on
FOREARM_BAND = (0.022, 0.0015)  # metres: the sleeve's elastic top, how far down it runs and how far it stands over the sleeve
GLOVE_LOOSE = (0.0012, 0.0008, 4)  # (metres off the hand, least gap, rounds the hand is evened): a work glove, its fingers its own


def arms(bones, skin, own, contract, body, built, tier=TIER, sleeve_from=FOREARM_FROM):
    """{'forel', 'forer', 'handl', 'handr'}: the protective sleeves and the food-service gloves of the reference (user,
    2026-12-07), and the notes of their making. A sleeve is cut from the body's forearm on a plane `sleeve_from` (a share of it) down it,
    as the short sleeve is from the upper arm: the arm above it the body's own, so the elbow joins the upper arm's skin
    as the body does, its elastic top a band turned in to the arm; at the wrist it is drawn in to the join over
    `JOIN_GATHER` and held out of the envelope over the glove, as a trouser leg is over the boot. A glove is the hand cut
    close (`fitted`), its cuff run up inside the sleeve."""
    made, notes, built = {}, {}, dict(built)  # what is made here is worn here, in a list of this function's own
    body_part = lambda name: (np.asarray(skin[name][0], float), np.asarray(skin[name][1], int))
    for side in 'lr':
        token = 'fore' + side
        arm = own(token)
        ways = smooth_ways(arm['v'], arm['f'], arm['n'])
        start, end = split.bone_line(bones, token)
        along = seams.unit(end - start)
        length = float(np.linalg.norm(end - start))
        top = start + sleeve_from * length * along
        columns = np.concatenate([ways, arm['n'], arm['uv']], axis=1)
        v, columns, bare, covered, rim = cut_round(arm['v'], arm['f'], columns, top, along, 'far', f'{body} {token}')
        ways, normals, uv = _unit(columns[:, :3]), _unit(columns[:, 3:6]), columns[:, 6:8]
        down = (v - top) @ along  # metres below the sleeve's top
        t = np.clip(1.0 - down / FOREARM_BAND[0], 0.0, 1.0)
        band = _smooth(0.0, 0.35, t) * (down >= 0)
        loose = FOREARM_LOOSE[0] + FOREARM_BAND[1] * band
        sleeve_v = draped(v + loose[:, None] * ways, v, ways, covered, FOREARM_LOOSE[1])
        sleeve_v = untangled(sleeve_v, v, ways, covered, FOREARM_LOOSE[1])
        point, normal = seams.plane(bones, 'wrist', side)
        normal = seams.unit(normal)
        ring = np.asarray(seams.envelope(contract, 'wrist', body, seams.at(tier, 'wrist'), side))
        beyond = (v[covered].mean(axis=1) - point) @ normal
        axial = np.abs(_unit(np.cross(v[covered[:, 1]] - v[covered[:, 0]], v[covered[:, 2]] - v[covered[:, 0]])) @ normal) > 0.5
        dome = inside({'v': v, 'f': covered}, [body_part('hand' + side)]) & ((beyond > 0) | axial)
        sleeve_v = shaped(sleeve_v, point, normal, ring + 2 * MARGIN, under=True, blend=JOIN_GATHER)
        sleeve_v = shaped(sleeve_v, point, normal, ring, under=False)
        build = Builder()
        build.add_points(sleeve_v)
        banded = np.isin(covered, np.flatnonzero(band > 0.5)).all(axis=1)
        build.add_faces(covered[~dome & ~banded], 'shell')
        build.add_faces(covered[~dome & banded], 'cuff')
        build.add_faces(covered[dome], 'dome')
        arm_v = build.add_points(v)  # the body's forearm above it, as it is
        build.add_faces(arm_v[bare], 'skin')
        build.add_faces(chain([build.ring(sleeve_v[rim]), build.ring(v[rim])]), 'hem')  # on copies: the top creases
        mv, mf, role = build.mesh()
        skin_uv, skin_n = np.zeros((len(mv), 2)), np.zeros((len(mv), 3))
        skin_uv[arm_v], skin_n[arm_v] = uv, normals
        made[token] = {'v': mv, 'f': mf, 'role': role, 'skin_uv': skin_uv, 'skin_n': skin_n}
        notes[token] = {'faces': int(len(mf)), 'topAt': round(sleeve_from * length, 4), 'folded': int(flipped(sleeve_v, v, covered).sum())}
        built[token] = made[token]
        token = 'hand' + side
        made[token], notes[token] = fitted(token, 'hand', side, bones, skin, own, contract, body, built, GLOVE_LOOSE[0], GLOVE_LOOSE[1],
                                           tier=tier, bridge=GLOVE_LOOSE[2])
        built[token] = made[token]
    return made, notes


LONG_UPPER = (0.004, 0.009)  # metres a long sleeve stands off the upper arm at its ends and at its middle
LONG_LOOSE = (0.008, 0.003, 0.12)  # a shirt's sleeve over the forearm: metres off the arm, least gap, and how far it draws in for each metre it falls
LONG_CUFF = {'buttoned': 0.058, 'elastic': 0.042}  # metres above the wrist's joint a long sleeve's cuff begins, by its kind
LONG_BAND = (0.42, 0.05)  # a reflective band round a long sleeve: its top, of the forearm from the elbow, and its width in metres


def long_sleeves(bones, skin, own, contract, body, built, tier=TIER, gloves=False):
    """{'forel', 'forer'} (and with `gloves` 'handl', 'handr'): a long-sleeved shirt's sleeves over the forearms, and
    the notes of their making. Each is the body's forearm cut as cloth (`fitted`): its top an under end run up inside
    the upper arm's sleeve (`built`), its wrist an over end held out of the envelope over the hand, the body's own or a
    glove. The cuff is drawn on it (`paint_sleeve`): the wrist's envelope is skin-tight (`TIER`), so the cloth closes on
    the wrist as a buttoned cuff does."""
    made, notes, built = {}, {}, dict(built)  # as `arms`
    for side in 'lr':
        token = 'fore' + side
        start, end = split.bone_line(bones, token)
        made[token], notes[token] = fitted(token, 'forearm', side, bones, skin, own, contract, body, built, LONG_LOOSE[0], LONG_LOOSE[1], tier=tier,
                                           shape=lambda shell, base, ways, faces, a=start, b=end: hung_along(shell, a, b, LONG_LOOSE[2]))
        built[token] = made[token]
        if gloves:
            token = 'hand' + side
            made[token], notes[token] = fitted(token, 'hand', side, bones, skin, own, contract, body, built, GLOVE_LOOSE[0], GLOVE_LOOSE[1],
                                               tier=tier, bridge=GLOVE_LOOSE[2])
            built[token] = made[token]
    return made, notes


def paint_sleeve(token, points, roles, normals, line, marks, wear=0.5, opened=None):
    """(shade, layer, height) per texel of a long sleeve's forearm (`long_sleeves`); `line` the forearm's bone, elbow to
    wrist. The shirt's own cloth, drawn as `paint` draws it (the first cloth), creased inside the elbow and stacked
    above the cuff; the cuff in the first leather (a spare channel, cloth, as the shirt's collar): `buttoned`, a band
    stitched along both edges, closed by a button (the first metal) behind the wrist's outside, the sleeve's slit run
    up from it; or `elastic`, ribbed. `band`: a reflective band round the middle of the forearm, in the second cloth."""
    cut = marks.get('shirt', SHIRT)
    sleeves = marks.get('forearms') or design.DEFAULTS['forearms']['shirt sleeves']
    weave = POPLIN if cut.get('kind') == 'dress shirt' else JERSEY if cut.get('kind') in ('tee', 'hoodie') else 1.0  # as `paint` has the chest and the upper
    # sleeve: drawn as twill, a hoodie's forearm was another cloth below the elbow (review of PR 288, 2026-12-24)
    start, end = line
    along = seams.unit(end - start)
    length = float(np.linalg.norm(end - start))
    rel = points - start
    down = rel @ along
    to_wrist = length - down
    flat = rel - down[:, None] * along
    outward = np.array([-1.0 if token[-1] == 'l' else 1.0, 0.0, 0.0])
    outward = seams.unit(outward - (outward @ along) * along)
    back = np.cross(along, outward) * (1.0 if token[-1] == 'l' else -1.0)  # toward the body's back on either arm
    angle = np.arctan2(flat @ back, flat @ outward)  # 0 on the outside of the arm, a quarter turn behind it
    arc = angle * np.maximum(np.linalg.norm(flat, axis=1), 0.02)
    role = lambda name: roles == ROLES.index(name)
    shade = np.full(len(points), float(SHADE))
    height = weave * 0.00011 * np.sin(2 * np.pi * (points @ np.array([0.7, 0.0, 0.7])) / 0.0021)
    height += weave * 0.00005 * np.sin(2 * np.pi * (points @ np.array([0.7, 0.0, -0.7])) / 0.0009)
    shade += weave * (9 * (texture.grain(points, 0.0013, seed=17) - 0.5) + 7 * (texture.grain(points * np.array([1.0, 1.0, 0.12]), 0.0016, seed=19) - 0.5))
    tall = LONG_CUFF[sleeves['cuff']]
    above = to_wrist - tall  # metres above the cuff's upper edge
    fold = 0.0016 * texture.grain(points * np.array([1.0, 1.0, 0.17]), 0.011, seed=21)
    fold += 0.0020 * creases(points, down, 93, 0.017) * (1 - _smooth(0.0, 0.07, down)) * np.clip(0.35 + normals[:, 1], 0.0, 1.0)  # inside the elbow
    fold += 0.0022 * creases(points, to_wrist + 0.01 * np.sin(angle * 2), 95, 0.021) * (1 - _smooth(0.0, 0.09, above)) * (above > 0)  # stacked over the cuff
    height += fold
    shade += FOLD_SHADE * (fold / 0.0034 - 0.35)
    cuff = above < 0
    trim = cuff.copy()
    snap = np.zeros(len(points), bool)
    stripe = np.zeros(len(points), bool)
    if sleeves['cuff'] == 'buttoned':
        height += 0.0008 * cuff
        shade -= SEAM_LINE * _band(above, 0.0005)
        shade -= STITCHED * cuff * (_stitches(above + 0.004, arc) + _stitches(to_wrist - 0.004, arc))
        shade -= 14 * (above > 0) * (1 - _smooth(0.0, 0.006, above))  # the sleeve's fullness over the cuff's edge
        slit = np.radians(125)  # behind the wrist's outside: where a shirt's cuff closes
        off = (angle - slit) * np.maximum(np.linalg.norm(flat, axis=1), 0.02)
        r = np.hypot(off - 0.012, to_wrist - tall / 2)
        button = cuff & (r < BUTTON)
        snap |= button
        height += np.where(button, 0.0016 * np.sqrt(np.clip(1 - (r / BUTTON) ** 2, 0, 1)), 0.0)
        shade = np.where(button, 196 - 26 * (r < 0.7 * BUTTON), shade)
        shade -= SEAM_LINE * 1.5 * _band(off, 0.0005) * (above < 0.09)  # the cuff's opening and the slit above it
        shade -= STITCHED * _stitches(np.abs(off) - 0.006, to_wrist) * (above > 0) * (above < 0.09)
    else:
        ribs = 0.5 + 0.5 * np.sin(2 * np.pi * arc / 0.003)
        height += 0.0003 * cuff * ribs
        shade -= 10 * cuff * (1 - ribs)
        shade -= SEAM_LINE * _band(above, 0.0004)
        shade -= STITCHED * _stitches(above - 0.003, arc)
    if sleeves['band']:
        at = down - LONG_BAND[0] * length
        band = (at > 0) & (at < LONG_BAND[1])
        stripe |= band
        shade = np.where(band, 176 + 10 * np.sin(2 * np.pi * (points @ np.array([0.7, 0.0, 0.7])) / 0.0016) * np.sin(2 * np.pi * (points @ np.array([0.7, 0.0, -0.7])) / 0.0016), shade)
        height = np.where(band, 0.0003, height)
        shade -= STITCHED * (_stitches(at - 0.003, arc) + _stitches(at - LONG_BAND[1] + 0.003, arc))
    shade = np.where(trim, shade - 4, shade)
    grime = 0.6 * (1 - _smooth(0.0, 0.07, to_wrist)) + 0.3 * np.clip(-normals[:, 2], 0.0, 1.0) + 0.3 * (1 - _smooth(0.0, 0.05, down)) * (normals[:, 1] < 0)
    shade = np.where(role('dome') | role('cap'), shade * SEEN_INSIDE, shade)
    if opened is not None:
        shade *= 1.0 - AO_DARK * (1.0 - np.clip(opened, 0.0, 1.0))
    shade += wear * (20 * (texture.grain(points, 0.03, seed=7) - 0.5) + 8 * (texture.grain(points, 0.004, seed=11) - 0.5)) + wear * WEATHER * weathered(points, normals, 203)
    if cut.get('soiled'):  # as the shirt's (`paint`): a forearm is what leans in it
        grime = grime + SOIL['shirt'] / 26.0 * _smooth(0.46, 0.72, texture.grain(points * np.array([1.0, 1.0, 0.6]), 0.065, seed=221 + sum(map(ord, token)) % 5)) * (0.5 + 0.9 * texture.grain(points, 0.007, seed=223))
    shade -= wear * 26 * np.clip(grime, 0, 2.0 if cut.get('soiled') else 1.0) * (0.5 + texture.grain(points, 0.012, seed=37))
    layer = np.where(snap, export.LAYERS['metal1'], np.where(stripe, export.LAYERS['cloth2'], np.where(trim, export.LAYERS['leather1'], export.LAYERS['cloth1'])))
    if cut.get('dark'):  # a black shirt's sleeves are black to the wrist, as its chest is drawn (`paint`): at the cloth's even shade the neutral row
        # they share read a pale grey below the elbow (client, 2026-12-22)
        shade = np.where(snap | stripe, shade, DARK_SHADE + DARK_EVEN * (shade - SHADE))
    if cut.get('forearm_gear'):  # a guard strapped over the sleeve or strips wound round it (`forearm_gear`), down to the cuff
        span = length - tall
        shade, layer, height = forearm_gear(cut['forearm_gear'], points, normals, down / span, span, angle, np.linalg.norm(flat, axis=1), shade, layer, height)
    return np.clip(np.round(shade), texture.SHADES[0], texture.SHADES[1]).astype(int), layer, height


SLEEVE_SHADE, GLOVE_SHADE = 70, 58  # the protective sleeve's dark knit and the gloves' black
GLOVE_ROUGH = 0.45  # a glove's coated face takes a sheen the cloth does not
FINGERLESS = (0.60, 0.034, 0.020)  # a fingerless glove: of the hand's length past the wrist where its fingers are cut off; metres past the wrist its strap's middle lies, and the strap's width
GLOVED = ('gloves', 'fingerless gloves')  # the kinds of hands that are a glove (`arms`, `long_sleeves`, `fitted`)
MARKS = ((0.030, 0.006), (0.042, 0.006))  # metres below the sleeve's top and wide: the two bars of its heat-band mark (the reference's "=")
MARK_SPAN = np.radians(32)  # either side of the arm's outside the bars run


FOREARM_GEAR = {'arm guards': 'guards', 'arm straps': 'straps'}  # the forearm kinds that are a knit sleeve with gear over it, and which
ARM_GUARD = (0.12, 0.88, 1.25, 0.95, 0.006, (0.26, 0.74), 0.017, 0.0042)  # a forearm guard: the shares of the covered forearm its shell starts and ends
# at; its half angle round the arm at its upper end and its lower; its rim; its two straps' places (shares of the shell) and their width; a rivet's radius
ARM_STRAPS = (((0.035, 0.030), (0.30, 0.018), (0.56, 0.022), (0.84, 0.030)), 0.0035, 10, 150.0, 0.0045)  # leather straps buckled round a bare forearm (`straps`):
# each one's place (a share of the covered forearm) and width; metres each lies aslant; how often a tattoo's figure repeats round the arm; the shade bare skin is
# painted at, which `laid_part` reads the straps' shade on the arm against; and metres ink keeps off a strap
ARM_WRAP = (0.021, 4 * 0.021 / (2 * np.pi), (0.05, 0.96))  # forearm wraps: a strip's width; metres it climbs in a turn's radian (its four strips' in a whole
# turn, so they meet themselves round the arm); the shares of the covered forearm it winds over


def forearm_gear(style, points, normals, share, span, angle, radius, shade, layer, height):
    """(shade, layer, height) with a forearm's gear drawn over what is there: `guards`, a moulded shell on the outside
    of the arm with a ridge down it, riveted, held by two buckled straps (the second leather; rivets and buckles the
    first metal); or `wraps`, strips wound round it, each lapped over the last, every other one coloured (the second
    cloth and the second leather in turn; the rest what the sleeve is). `share` runs 0 to 1 down the covered forearm,
    `span` metres long; `angle` is 0 on the arm's outside and `radius` each point's from its bone."""
    shade, layer, height = np.array(shade, float), np.array(layer), np.array(height, float)
    arc = angle * np.maximum(radius, 0.02)
    if style == 'guards':
        low, high, wide_top, wide_end, rim, straps, strap_wide, rivet = ARM_GUARD
        along = (share - low) / (high - low)
        half = wide_top + (wide_end - wide_top) * np.clip(along, 0.0, 1.0)
        down = along * (high - low) * span  # metres from the shell's upper end
        long = (high - low) * span
        edge = np.minimum(np.minimum(down, long - down), (half - np.abs(angle)) * np.maximum(radius, 0.02))
        shell = edge > 0
        ridge = _ridge(arc, 0.007)
        lit = 86 + 30 * np.clip(normals[:, 2], 0.0, 1.0) - 16 * np.clip(-normals[:, 2], 0.0, 1.0)
        shade = np.where(shell, lit + 16 * ridge - 24 * _band(edge - rim, 0.0012) + 7 * (texture.grain(points, 0.003, seed=331) - 0.5), shade)
        height = np.where(shell, 0.0030 * _smooth(0.0, rim, edge) + 0.0012 * ridge - 0.0009 * _band(edge - rim, 0.0012), height)
        layer = np.where(shell, export.LAYERS['leather2'], layer)
        shade -= 26 * ~shell * (edge > -0.006) * (1 - _smooth(0.0, 0.006, -edge))  # its shade on the arm round it
        strap = np.zeros(len(points), bool)
        stud = np.zeros(len(points), bool)
        for at in straps:
            off = down - at * long
            mine = ~shell & (np.abs(off) < strap_wide / 2) & (along > 0) & (along < 1)
            strap |= mine
            stud |= mine & _buckle_like(arc - np.sign(arc) * (half * np.maximum(radius, 0.02) + 0.016), off) & (angle > 0)
        shade = np.where(strap, 72 + 6 * np.sin(2 * np.pi * arc / 0.0016), shade)
        height = np.where(strap, 0.0010, height)
        layer = np.where(strap, export.LAYERS['leather2'], layer)
        for at in (0.07, 0.93):
            for way in (-1.0, 1.0):
                stud |= shell & (np.hypot(down - at * long, (angle * way - (half - 0.26)) * np.maximum(radius, 0.02)) < rivet)
        shade = np.where(stud, 198.0, shade)
        height += 0.0010 * stud
        layer = np.where(stud, export.LAYERS['metal1'], layer)
    elif style == 'wraps':
        width, climb, (low, high) = ARM_WRAP
        wound = (share > low) & (share < high)
        along = share * span + climb * angle
        strip = np.floor(along / width)
        within = np.mod(along, width) / width
        colour = np.mod(strip, 4)
        cloth = 0.5 + 0.5 * np.sin(2 * np.pi * arc / 0.0017)
        coloured = wound & np.isin(colour, (1, 3))
        shade = np.where(coloured, 162 + 9 * (cloth - 0.5) + 10 * (texture.grain(points, 0.006, seed=333) - 0.5), shade)
        shade -= 30 * wound * (within < 0.11)  # each strip's edge on the one it laps
        shade += 8 * wound * (within > 0.86)
        height = np.where(wound, height + 0.0008 * (0.35 + 0.65 * within) + 0.00010 * cloth, height)
        layer = np.where(wound & (colour == 1), export.LAYERS['cloth2'], np.where(wound & (colour == 3), export.LAYERS['leather2'], layer))
    elif style == 'straps':
        straps, aslant, repeats, bare, clear = ARM_STRAPS
        ink = (export.BODY_LAYERS['tattoo1'], export.BODY_LAYERS['tattoo2'])
        covered = (share > -0.5) & (share < 1.5)
        down = share * span
        layer = np.where(covered, export.LAYERS['skin'], layer)  # the arm bare between them: the wearer's own skin (`laid_part` copies its shades in)
        shade = np.where(covered, bare, shade)
        height = np.where(covered, 0.0, height)
        turn = angle * repeats / (2 * np.pi)  # a tattoo's figures round the arm, a whole number of them
        wave = np.abs(2.0 * np.mod(turn, 1.0) - 1.0)  # 0 to 1 and back in each
        faded = texture.grain(points, 0.004, seed=335) > 0.16
        strapped = np.zeros(len(points), bool)
        nearest = np.full(len(points), np.inf)
        places = []
        for k, (at, wide) in enumerate(straps):
            off = down + aslant * np.sin(angle + 1.7 * k) * (1 if k % 2 else -1) - at * span
            places.append(off)
            mine = covered & (np.abs(off) < wide / 2)
            nearest = np.minimum(nearest, np.abs(off) - wide / 2)
            hide = 74 + 9 * (texture.grain(points, 0.005, seed=337 + k) - 0.5) + 16 * np.clip(normals[:, 2], 0.0, 1.0) + 8 * _band(np.abs(off) - wide / 2 + 0.0008, 0.0008)
            shade = np.where(mine, hide - STITCHED * _stitches(np.abs(off) - (wide / 2 - 0.0032), arc), shade)
            height = np.where(mine, 0.0015 - 0.0004 * _band(np.abs(off) - (wide / 2 - 0.0032), 0.0006), height)
            layer = np.where(mine, export.LAYERS['leather2'], layer)
            around = arc - (0.010 if k % 2 else -0.006)  # its buckle on the outside of the arm, its end run on through a keeper
            buckle = mine & _buckle_like(around, off, half=(0.0085, min(wide / 2 - 0.002, 0.0075)))
            keeper = mine & (np.abs(around - 0.022) < 0.0022)
            hole = mine & (np.hypot(np.mod(around + 0.004, 0.008) - 0.004, off) < 0.0011) & (around < -0.012) & (around > -0.05)
            shade = np.where(buckle, 200.0, np.where(keeper, 58.0, np.where(hole, 30.0, shade)))
            height += 0.0011 * buckle + 0.0005 * keeper
            layer = np.where(buckle, export.LAYERS['metal1'], layer)
            strapped |= mine
        skin = covered & ~strapped
        shade -= 34 * skin * (1 - _smooth(0.0, 0.0045, nearest))  # each strap's shade on the arm beside it
        for k in range(len(straps) - 1):  # between each two straps, ink on the skin in the wearer's two tattoo colours
            top, low = straps[k][0] * span + straps[k][1] / 2 + clear, straps[k + 1][0] * span - straps[k + 1][1] / 2 - clear
            room, at = low - top, (down - (top + low) / 2)
            between = skin & (down > top) & (down < low)
            if room < 0.012:
                continue
            if k % 3 == 0:  # a zigzag round the arm, a dot in each of its hollows
                first = np.abs(at - (wave - 0.5) * 0.62 * room) < 0.0017
                second = (np.hypot((np.mod(turn + 0.5, 1.0) - 0.5) * 2 * np.pi * np.maximum(radius, 0.02) / repeats, at - 0.30 * room) < 0.0026) \
                    | (np.hypot((np.mod(turn, 1.0) - 0.5) * 2 * np.pi * np.maximum(radius, 0.02) / repeats, at + 0.30 * room) < 0.0026)
            elif k % 3 == 1:  # a row of solid teeth between two rings
                first = (at > -0.30 * room) & (at < 0.30 * room) & ((at + 0.30 * room) / (0.60 * room) > wave)
                second = np.abs(np.abs(at) - 0.43 * room) < 0.0012
            else:  # a row of diamonds on a ring
                first = np.abs(at) / (0.40 * room) + np.abs(wave - 0.5) / 0.34 < 1.0
                second = (np.abs(at) < 0.0011) & ~first
            for mine, channel in ((first, ink[0]), (second & ~first, ink[1])):
                mine = between & mine & faded
                layer = np.where(mine, channel, layer)
                shade = np.where(mine, 146 + 14 * (texture.grain(points, 0.007, seed=339 + k) - 0.5), shade)
    else:
        raise ValueError(f'No forearm gear {style!r}: guards, wraps, straps')
    return shade, layer, height


def _buckle_like(across, up, half=(0.008, 0.0065), frame=0.0026):
    """A small buckle's frame about a point: `across` and `up` metres from it."""
    inside = (np.abs(across) < half[0]) & (np.abs(up) < half[1])
    return inside & ((np.abs(across) > half[0] - frame) | (np.abs(up) > half[1] - frame) | (np.abs(across) < 0.0011))


def paint_arm(token, points, roles, normals, line, wear=0.5, opened=None, sleeve_from=FOREARM_FROM, marked=True, fingerless=None, bare_wrist=False, gear=None):
    """(shade, layer, height) per texel of a protective sleeve or a glove; `line` the forearm's bone, elbow to wrist.
    The sleeve: a dark knit in the first cloth, its elastic top ribbed, the reference's two bars on the outside of the
    arm below it in the second cloth, its end over the glove turned and stitched. The glove: the first leather, its cuff
    ribbed, creased over the knuckles and the back of the hand, its face's sheen in its roughness (`GLOVE_ROUGH`)."""
    start, end = line
    along = seams.unit(end - start)
    length = float(np.linalg.norm(end - start))
    rel = points - start
    down = rel @ along  # metres from the elbow toward the wrist and on into the hand
    flat = rel - down[:, None] * along
    outward = np.array([-1.0 if token[-1] == 'l' else 1.0, 0.0, 0.0])
    outward = seams.unit(outward - (outward @ along) * along)
    angle = np.arctan2(flat @ np.cross(along, outward), flat @ outward)  # 0 on the outside of the arm
    radius = np.linalg.norm(flat, axis=1)
    arc = angle * np.maximum(radius, 0.02)  # metres round the arm
    role = lambda name: roles == ROLES.index(name)
    height = np.zeros(len(points))
    if token.startswith('fore'):
        shade = np.full(len(points), float(SLEEVE_SHADE))
        layer = np.full(len(points), export.LAYERS['cloth1'])
        below = down - sleeve_from * length
        height += 0.00007 * np.sin(2 * np.pi * below / 0.0014) + 0.00005 * np.sin(2 * np.pi * arc / 0.0011)  # its knit
        shade += 8 * (texture.grain(points, 0.0012, seed=301) - 0.5)
        band = below < FOREARM_BAND[0]
        ribs = 0.5 + 0.5 * np.sin(2 * np.pi * arc / 0.003)
        height += 0.0003 * band * ribs
        shade -= 10 * band * (1 - ribs)
        shade -= STITCHED * _stitches(below - FOREARM_BAND[0], arc)
        shade -= SEAM_LINE * _band(below - FOREARM_BAND[0] - 0.0015, 0.0004)
        for top, width in (MARKS if marked else ()):
            bar = (below > top) & (below < top + width) & (np.abs(angle) < MARK_SPAN)
            layer = np.where(bar, export.LAYERS['cloth2'], layer)
            shade = np.where(bar, 150 + 10 * (texture.grain(points, 0.003, seed=303) - 0.5), shade)
            height += 0.0002 * bar
        to_wrist = length - down
        shade -= STITCHED * _stitches(to_wrist - 0.012, arc)
        height += 0.0004 * _ridge(to_wrist - 0.008, 0.004)
        if gear is not None:  # a guard strapped over the sleeve or strips wound round it (`forearm_gear`), on what of the forearm the sleeve covers
            span = (1.0 - sleeve_from) * length
            shade, layer, height = forearm_gear(gear, points, normals, np.clip(below / span, -1.0, 2.0), span, angle, radius, shade, layer, height)
        grime = 0.6 * (1 - _smooth(0.0, 0.08, to_wrist)) + 0.3 * (np.abs(angle) > 2.2)  # the wrist and the inside of the arm
        seen_inside = role('dome') | role('hem')
    else:
        shade = np.full(len(points), float(GLOVE_SHADE))
        layer = np.full(len(points), export.LAYERS['leather1'])
        past = down - length  # metres past the wrist, into the hand
        height += 0.00006 * texture.grain(points, 0.0009, seed=305)
        shade += 6 * (texture.grain(points, 0.004, seed=307) - 0.5)
        cuff = past < 0.018
        ribs = 0.5 + 0.5 * np.sin(2 * np.pi * arc / 0.0025)
        height += 0.00025 * cuff * ribs
        shade -= 8 * cuff * (1 - ribs)
        shade -= SEAM_LINE * _band(past - 0.018, 0.0004)
        creased = texture.grain(points * np.array([1.0, 1.0, 2.5]), 0.005, seed=309)
        knuckles = _smooth(0.045, 0.06, past)
        height += 0.0005 * knuckles * _smooth(0.55, 0.8, creased)
        shade += 14 * knuckles * _smooth(0.55, 0.8, creased)
        grime = 0.4 * knuckles
        seen_inside = role('cap')
        if bare_wrist:  # on a bare forearm the cuff's end runs up inside the wrist: drawn as the skin it lies in, so where a facet of it
            # stands through the forearm it does not show as black teeth (client, 2026-12-22)
            layer = np.where(past < 0.002, export.LAYERS['skin'], layer)
        if fingerless is not None:  # cut off at the fingers' first joints (`fingerless`: metres the hand reaches past the wrist): past
            # it the hand's own skin (`laid_part` copies its shades in), the cut's edge rolled and darker, a strap across the back of
            # the hand closed by a snap
            cut_at = FINGERLESS[0] * fingerless
            bare = past > cut_at
            layer = np.where(bare, export.LAYERS['skin'], layer)
            height = np.where(bare, 0.0, height + 0.0007 * _ridge(past - cut_at + 0.003, 0.003))
            shade -= 14 * ~bare * (past > cut_at - 0.006)
            strap = ~bare & (np.abs(past - FINGERLESS[1]) < FINGERLESS[2] / 2) & (np.abs(angle) < 1.9)
            height += 0.0007 * strap
            shade -= 10 * strap
            shade -= STITCHED * strap * _stitches(np.abs(past - FINGERLESS[1]) - (FINGERLESS[2] / 2 - 0.003), arc)
            snap = strap & (np.hypot(arc, past - FINGERLESS[1]) < 0.0045)
            layer = np.where(snap, export.LAYERS['metal1'], layer)
            shade = np.where(snap, 196.0, shade)
    shade = np.where(seen_inside, shade * SEEN_INSIDE, shade)
    if opened is not None:
        shade *= 1.0 - AO_DARK * (1.0 - np.clip(opened, 0.0, 1.0))
    shade += wear * (14 * (texture.grain(points, 0.02, seed=311) - 0.5) + 6 * (texture.grain(points, 0.004, seed=313) - 0.5))
    shade += wear * WEATHER * 0.6 * weathered(points, normals, 251)
    shade -= wear * 18 * np.clip(grime, 0, 1) * (0.5 + texture.grain(points, 0.012, seed=315))
    return np.clip(np.round(shade), texture.SHADES[0], texture.SHADES[1]).astype(int), layer, height


ROLL_HOLD = 0.04  # metres up a rolled sleeve over which the hold on its roll eases off as it drapes
DRAPED = {  # model token stem: (slot, how much it is grown as it falls, roles held where they are, rounds its rest shape is smoothed)
    'chest': ('chest', 0.0, ('collar', 'hood'), 30),  # the shirt, its collar and hood kept as made; not grown: held at the neck and
    # waist, grown cloth buckles in ridges across the belly
    'bicep': ('bicep', 0.04, ('skin',), 10),  # a sleeve; the arm's skin below it the body's
    'leg': ('thigh', 0.05, (), 20), 'shin': ('shin', 0.05, (), 15),
}  # the trousers' seat is left as cut: under the apron, belt and shirt, and draped it crumples between its three held ends


BRIDGED = (0.01, 0.04, 0.010, 72, 0.10)  # metres above the waist and below the shoulders a shirt is wrapped round the
# trunk; the height of its slices, the directions round them, and how far cloth draws in falling a metre below a fullness
BRIDGED_BACK = 0.55  # how far it draws in down the back, below the shoulder blades: tucked into the belt it follows the
# small of the back (user 2026-12-05: at 0.10 "the shirt looks a bit ballooned out in the back")


def bridged(points, faces, chosen, low, high):
    """`points` (those `chosen`) between the heights `low` and `high` pushed out to an envelope round the trunk,
    easing off toward both: each slice's convex outline, so cloth spans the hollows across the chest and belly, and
    below a fullness (the chest's muscles) it hangs, drawing in only `BRIDGED[4]` a metre, as cloth falls; down the
    back it draws in `BRIDGED_BACK`, as a shirt tucked into the belt follows the small of the back."""
    from scipy.spatial import ConvexHull
    step, directions, draw = BRIDGED[2], BRIDGED[3], BRIDGED[4]
    points = np.array(points, float)
    chosen = np.asarray(chosen, bool)
    z = points[:, 2]
    weight = _smooth(low, low + 0.09, z) * (1.0 - _smooth(high - 0.05, high, z)) * chosen  # eased in slowly at the waist: no shelf
    middle = points[chosen & (z > low) & (z < high), :2].mean(axis=0)
    rel = points[:, :2] - middle
    angle = np.arctan2(rel[:, 1], rel[:, 0]) % (2 * np.pi)
    radius = np.linalg.norm(rel, axis=1)
    levels = np.arange(low - 0.02, high + 0.02, step)
    rows, columns = np.clip(((z - levels[0]) / step).astype(int), 0, len(levels) - 1), (angle / (2 * np.pi) * directions).astype(int) % directions
    envelope = np.full((len(levels), directions), np.nan)
    inside = chosen & (z >= levels[0]) & (z < levels[-1] + step)
    np.fmax.at(envelope, (rows[inside], columns[inside]), radius[inside])
    turn = (np.arange(directions) + 0.5) / directions * 2 * np.pi
    for k in range(len(levels)):  # each slice: its directions filled round, then its convex outline
        known = ~np.isnan(envelope[k])
        if known.sum() < 6:
            continue
        r = np.interp(turn, np.concatenate([turn[known] - 2 * np.pi, turn[known], turn[known] + 2 * np.pi]), np.tile(envelope[k, known], 3))
        flat = np.stack([r * np.cos(turn), r * np.sin(turn)], axis=1)
        hull = flat[ConvexHull(flat).vertices]
        a, b = hull, np.roll(hull, -1, axis=0)
        edge = b - a
        cross = lambda u, w: u[..., 0] * w[..., 1] - u[..., 1] * w[..., 0]
        ray = np.stack([np.cos(turn), np.sin(turn)], axis=1)
        den = cross(ray[:, None], edge[None])
        den = np.where(np.abs(den) < 1e-12, np.nan, den)
        t = cross(a[None], edge[None]) / den
        u = cross(a[None], ray[:, None]) / den
        t = np.where((u >= -1e-9) & (u <= 1 + 1e-9) & (t > 0), t, np.nan)
        envelope[k] = np.maximum(r, np.nan_to_num(np.nanmax(np.where(np.isnan(t), -np.inf, t), axis=1), neginf=0.0))
    envelope = np.where(np.isnan(envelope), 0.0, envelope)
    drawn = draw + (BRIDGED_BACK - draw) * np.clip(-np.sin(turn), 0.0, 1.0)  # more down the back (-y) than the front
    for k in range(len(levels) - 2, -1, -1):  # downward from the top: below a fullness cloth hangs
        envelope[k] = np.maximum(envelope[k], envelope[k + 1] - drawn * step)
    for _ in range(2):
        envelope[1:-1] = np.maximum(envelope[1:-1], (envelope[:-2] + 2 * envelope[1:-1] + envelope[2:]) / 4)
        envelope = np.maximum(envelope, (np.roll(envelope, 1, axis=1) + 2 * envelope + np.roll(envelope, -1, axis=1)) / 4)
    # each point pushed out to the envelope, then evened over its neighbours and pushed out again, by its weight (the
    # held ends, collar and hood not at all): points from a hollow pushed onto one outline crowd and fold
    place = mesh_ops.weld_ids(points, split.WELD)
    count = int(place.max()) + 1
    first = np.zeros(count, int)
    first[place[::-1]] = np.arange(len(place))[::-1]
    welded = place[np.asarray(faces, int)]
    pairs = welded[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    pairs = np.unique(np.sort(pairs[pairs[:, 0] != pairs[:, 1]], axis=1), axis=0)
    degree = np.maximum(np.bincount(pairs.ravel(), minlength=count), 1).astype(float)
    start = points[first]
    w = np.zeros(count)
    np.maximum.at(w, place, weight)
    row = np.clip(((start[:, 2] - levels[0]) / step).astype(int), 0, len(levels) - 1)

    def hold(p):
        r_ = p[:, :2] - middle
        rad = np.linalg.norm(r_, axis=1)
        column = ((np.arctan2(r_[:, 1], r_[:, 0]) % (2 * np.pi)) / (2 * np.pi) * directions).astype(int) % directions
        wanted = np.maximum(envelope[row, column], rad)
        p = p.copy()
        p[:, :2] = middle + r_ * (wanted / np.maximum(rad, 1e-9))[:, None]
        return start + (p - start) * w[:, None]
    shell = hold(start)
    for _ in range(40):
        total = np.zeros_like(shell)
        np.add.at(total, pairs[:, 0], shell[pairs[:, 1]])
        np.add.at(total, pairs[:, 1], shell[pairs[:, 0]])
        shell = hold(shell + 0.5 * (total / degree[:, None] - shell))
    return shell[place]


THROWN = ((-0.04, 0.015), (-0.10, 0.03), 2, 12)  # (metres from the shoulders' height, the most a shirt's point falls there),
# at the yoke and at the chest, between them in between; the rings round a thrown point evened with it, and the rounds


def unthrown(cut, fallen, faces, shoulder, limits=THROWN):
    """(points, how many were thrown): a shirt as it fell, with every point that moved further than cloth falls there
    (`THROWN`: on the shoulders it lies on the body and hardly moves; the Human male's moves 1.2 cm at the most, 2.5 cm
    below them) back where it was cut, and the points round it eased between it and the rest. The Human female's shirt
    starts in and on her shoulders' tops (the c8 trapezius slope) and the fall threw it up to 6 cm, into spikes beside
    the collar (the office worker, client, 2026-12-16); lifting it clear first, or holding it there, moved the spikes."""
    cut, fallen, faces = np.asarray(cut, float), np.array(fallen, float), np.asarray(faces, int)
    (high, least), (low, most), rings, rounds = limits
    limit = np.interp(cut[:, 2] - shoulder, [low, high], [most, least])
    place = mesh_ops.weld_ids(cut, split.WELD)
    count = int(place.max()) + 1
    thrown = np.zeros(count, bool)
    thrown[place[(np.linalg.norm(fallen - cut, axis=1) > limit) & (cut[:, 2] - shoulder > low)]] = True
    if not thrown.any():
        return fallen, 0
    first = np.zeros(count, int)
    first[place[::-1]] = np.arange(len(place))[::-1]
    ends = np.unique(np.concatenate([place[faces[:, [0, 1]]], place[faces[:, [1, 2]]], place[faces[:, [2, 0]]]]), axis=0)
    ends = np.concatenate([ends, ends[:, ::-1]])
    eased = thrown.copy()
    for _ in range(rings):
        eased[ends[eased[ends[:, 0]], 1]] = True
    way = (fallen - cut)[first]
    way[thrown] = 0.0
    free = eased & ~thrown
    shares = np.maximum(np.bincount(ends[:, 0], minlength=count), 1)[:, None]
    for _ in range(rounds):  # the ring between: each point's move the mean of its neighbours'
        total = np.zeros((count, 3))
        np.add.at(total, ends[:, 0], way[ends[:, 1]])
        way[free] = (total / shares)[free]
    out = fallen.copy()
    out[eased[place]] = (cut + way[place])[eased[place]]
    return out, int(thrown.sum())


def draped_parts(blender, made, bones, skin, rolled=False, grown=None):
    """The garment parts of `made` named in `DRAPED` let fall as cloth in Blender (`drape`), each over the body's own
    part under it, in place: what moved, in metres at the most, by part. `rolled`: a sleeve's roll and hem are held as
    cut, the hold easing off `ROLL_HOLD` up the sleeve (bartender 2026-12-09: let fall, the roll's edge came out
    ragged). `grown`: how much a part (by token, or by stem) is grown, where not as `DRAPED` has it (baggy legs)."""
    from . import drape
    parts = {}
    for token in sorted(made):
        stem = token if token in DRAPED else token[:-1]
        if stem not in DRAPED:
            continue
        slot, grow, kept, rest = DRAPED[stem]
        grow = (grown or {}).get(token, (grown or {}).get(stem, grow))
        part = made[token]
        v = part['v']
        collider = (np.asarray(skin[token][0], float), np.asarray(skin[token][1], int))
        if stem == 'chest':  # the shirt wrapped round the trunk's hollows first: no muscle shows through cloth
            waist = float(np.asarray(bones['belt_g'])[2, 3])
            shoulder = min(float(np.asarray(bones[k])[2, 3]) for k in ('lbicep_g', 'rbicep_g'))
            v = bridged(v, part['f'], np.isin(np.arange(len(v)), part['f'][part['role'] == ROLES.index('shell')]), waist + BRIDGED[0], shoulder - BRIDGED[1])
        pins = drape.pins(v, bones, slot, None if token == stem else token[-1])
        held = np.unique(part['f'][np.isin(part['role'], [ROLES.index(r) for r in kept])])
        pins[held] = 1.0
        if rolled and stem == 'bicep':
            start, end = split.bone_line(bones, token)
            down = (v - start) @ seams.unit(end - start)
            ends = np.unique(part['f'][np.isin(part['role'], [ROLES.index('cuff'), ROLES.index('hem')])])
            if len(ends):
                t = np.clip((down[ends].min() - down) / ROLL_HOLD, 0.0, 1.0)
                pins = np.maximum(pins, 1.0 - t * t * (3 - 2 * t))
        parts[token] = {'v': v, 'f': part['f'], 'grow': grow, 'pins': pins, 'rest': rest, 'colliders': [collider]}
    fallen = drape.drape(blender, parts)
    if 'chest' in fallen:  # cloth lying on the shoulders has nowhere to fall: what moved far there was thrown (`unthrown`)
        shoulder = min(float(np.asarray(bones[k])[2, 3]) for k in ('lbicep_g', 'rbicep_g'))
        fallen['chest'], thrown = unthrown(made['chest']['v'], fallen['chest'], made['chest']['f'], shoulder)
    moved = {'chest thrown': thrown} if 'chest' in fallen and thrown else {}
    for token, points in fallen.items():
        moved[token] = round(float(np.abs(points - made[token]['v']).max()), 4)
        made[token]['v'] = points
    return moved


TROUSER_SHADE = 160  # the trousers' even shade, in the second cloth
DRESS_SHADE = 72  # dress trousers': low, so a neutral grey row reads charcoal (cloth 23, the darkest row, is blue: it read navy in the client, 2026-12-16)
DERBY_SHADE = 78  # a derby shoe's leather, as the work boots': at 104 the brown rows read tan in the client (2026-12-16)
SHOE_SHADE, SOLE_SHADE = 78, 60  # the boots' leather (dark: the reference's work boots, 2026-12-05) and their rubber soles
SNEAKER_SHADE = (150, 196)  # a sneaker's canvas, in the middle of its row, and its pale rubber sole and toe cap


def leg_marks(bones, feet):
    """Per side, where the trousers' and shoes' details are drawn from: the hip, knee and ankle joints, the way out
    from the body (body left is -x), and from the boot's notes (`feet`, by side) the ground under it and its last's
    `size` and `rise` against the Human male's (`boot.Last`)."""
    marks = {}
    for side, out in (('l', -1.0), ('r', 1.0)):
        hip, knee = split.bone_line(bones, 'leg' + side)
        _, ankle = split.bone_line(bones, 'shin' + side)
        marks[side] = {'hip': hip, 'knee': knee, 'ankle': ankle, 'out': out, 'ground': feet[side]['ground'],
                       'size': feet[side].get('size', 1.0), 'rise': feet[side].get('rise', 1.0), 'slab': feet[side].get('slab'),
                       'foot': np.asarray(bones[side + 'foot_g'], float)[:3, 3]}
    return marks


def _axis_at(points, top, bottom):
    """Per point, the point of the line from `top` to `bottom` (a limb's bone) at its height."""
    t = np.clip((top[2] - points[:, 2]) / max(top[2] - bottom[2], 1e-6), -0.5, 1.5)
    return top + t[:, None] * (bottom - top)


RIVET = 0.0028  # metres: a copper rivet's radius
WOOL = 0.5  # dress trousers' weave against work trousers' twill
WAISTBAND = 0.038  # metres below the waist's joint dress trousers' waistband ends: its seam shows under the belt
POCKET_IN = (0.008, (0.0, 1 / 3, 2 / 3), 0.5, 0.6)  # dress trousers' front pockets: metres their opening keeps inside what faces forward, at which parts of its length; the least it is drawn in by; the normal's forward part that counts as facing forward
WELT_POCKET = (0.085, 0.085, 0.058)  # metres: a welt pocket behind, its middle out from the seat's seam, below the waist, and its half width
CARGO = (0.13, 0.31, 0.065, 0.055)  # metres: a cargo pocket's bottom and top above the knee, its half width and its flap's depth
TRIM_LEG = {'pelvis': 'leather2', 'leg': 'leather1'}  # the channel of a trouser leg's reflective bands and side stripe: a leather the part has no other use for (the pelvis's
# first is its back pockets', a leg's second its knee pads' with the stripe's over it). In the second metal they read near black: the client draws a metal channel as metal (2026-12-22)
BANDS = (0.15, 0.24, 0.05)  # metres: a uniform's reflective bands round the shin, each one's foot above the ankle, and their width
KNEE_PAD = (0.068, 0.085, 0.024, 0.04, -0.012)  # metres: a knee pad's half width and half height, its straps' width, and its middle before and above the knee's joint
STAINS = {'street trousers': 4.0}  # by kind, how dark `weathered` draws a pair of trousers' small stains: at a ganger's wear the usual scatter read as
# spots all over (client, 2026-12-22); the published kinds keep theirs
KNEE_SHELL = (0.058, 0.070, 0.028, 0.010, 0.024, 5, 16, 0.05)  # a knee pad's hard shell (`knee_shells`): metres, its half width and half height, its middle below the knee's
# joint, how far its rim and its crown stand off the cloth; its rings and spokes; metres behind its middle's cloth it wraps round the leg at the most
CHECK = 0.009  # metres: a cook's check, the width of one of its stripes
STRIPE_LEG = 0.013  # metres: half the width of a stripe down a trouser leg's outside
BANDANA = (0.19, 0.045)  # metres: a bandana tied round the thigh, its foot above the knee, and its width
HEM_UNDER = 0.035  # metres a trouser leg's hem hangs under the ankle's joint, over the boot: where a shin's heights are measured from
BOOT_TOP = (0.150, 0.021, 0.023, 0.012, 0.095, 0.016)  # a tall boot's shaft drawn on a shin (`boot_tops`): metres it stands over the shin's foot; half its tongue's
# width; from one pair of eyelets to the next; its padded collar; a buckled strap's height and its width
SHIN_GUARD = (0.118, 0.045, 0.050, 0.038, 0.006, (0.22, 0.78), 0.018, 0.0042)  # a shin guard (`shin_guards`): metres its top lies under the knee's joint and its foot
# over the shin's (over a boot's top, with `boot_tops`); its half width at its top and its foot; its rim; its two straps' places and their width; a rivet's radius
LEG_MARKS = (0.074, 0.086, 0.42, 0.0034)  # gang marks daubed on a leg (`marks`): a cell's width round the leg and its height; the share of cells marked; a stroke's half width
LEG_WORD = (0.305, 0.032, 0.16, 0.10)  # a word painted on the right thigh (`lettering`): its middle over the knee's joint, its letters' height at the most, the
# width round the thigh it must fit in, and how steeply it climbs
FLAMES = (0.085, 0.025, 0.21, 5.0)  # street trousers' `flames`: metres over the knee they start on a thigh; their least and furthest lick; tongues round a leg
PATCHES = ((0.012, 0.215, 0.048, 0.052), (-0.006, 0.19, 0.042, 0.047))  # `patches`: one on a thigh's front and one on a shin's, each: metres across from the leg's
# line towards its outside, its middle above the knee (a shin's above its hem), its half width and half height
TORN_HEAVY = (0.065, 0.030, 0.022, 0.87, 0.105, 0.06)  # `torn` with `rags`: how much less of the cloth is left whole; metres of threads hung under each hole; the size of a second,
# finer grain of nicks and the share of it left whole; metres the longest rag hangs over a boot's top (`boot_tops`), heavy and not
HOLE = (132.0, 0.007, 0.0085, 0.0012)  # a rip's hole (`torn`): the shade the wearer's skin is drawn in it (its own colour), metres of shade under its upper edge,
# metres between the threads left across it, and a thread's width
SHIRT_TAILS = (0.045, 0.105, 0.030, 0.006)  # a ragged shirt's tails hung over the trousers (`shirt_tails`, drawn on the pelvis in the pocket bags' channel): metres
# below the waist the shortest end, how much longer the longest, the width of a strip, and its frayed edge
RIPPED = (0.05, 0.80, 0.055, 0.07)  # `torn`: the size of its rips' grain, the share of it left whole, the share beside a hole that is frayed, and metres of hem in tatters
CHAIN_HIP = (0.55, 2.35, 0.03, 0.12, 0.0042)  # a wallet chain: round the hips from before the body (radians) where it begins and ends; metres below the waist its ends hang, how much lower its middle sags, and half its thickness
def knee_shells(parts, legs):
    """`parts` (changed in place) with a hard shell on each shin's top, over the knee (`KNEE_SHELL`; a design's
    `knee_shells`): a domed cap that follows the trouser leg's front and wraps a little round it, its rim sunk into the
    cloth all round so no gap shows. It is the shin's, so it turns with the lower leg as a strapped pad does. Its faces
    are of the role `pad`: the seam gate reads them as added to the part (`ADDED_ROLES`). Faces added, by side."""
    half_w, half_h, drop, rim, crown, rings, spokes, wrap = KNEE_SHELL
    out = {}
    for side in 'lr':
        shin, thigh = parts['shin' + side], parts['leg' + side]
        cloth_v = np.concatenate([np.asarray(shin['v'], float), np.asarray(thigh['v'], float)])
        cloth_f = np.concatenate([np.asarray(shin['f'], int), np.asarray(thigh['f'], int) + len(shin['v'])])
        knee = np.asarray(legs[side]['knee'], float)
        far = float(cloth_v[:, 1].max()) + 0.3
        around = np.arange(spokes) * 2 * np.pi / spokes
        reach = np.linspace(0.0, 1.0, rings + 1)[1:]
        spots = np.array([(0.0, 0.0)] + [(r * np.cos(a), r * np.sin(a)) for r in reach for a in around])
        origins = np.column_stack([knee[0] + half_w * spots[:, 0], np.full(len(spots), far), knee[2] - drop + half_h * spots[:, 1]])
        distance, _ = lanyard.hits(origins, np.tile([0.0, -1.0, 0.0], (len(origins), 1)), cloth_v, cloth_f)
        cloth = far - distance
        require(np.isfinite(cloth[0]), f'No trouser leg before the {side} knee for its pad')
        cloth = np.maximum(np.where(np.isfinite(cloth), cloth, -np.inf), cloth[0] - wrap)  # past the leg's side it wraps no further round
        lift = rim + (crown - rim) * np.sqrt(np.clip(1.0 - np.hypot(spots[:, 0], spots[:, 1]) ** 2, 0.0, 1.0))
        points = np.column_stack([origins[:, 0], cloth + lift, origins[:, 2]])
        skirt = points[-spokes:] - np.array([0.0, rim + 0.006, 0.0])
        start = len(shin['v'])
        ring = lambda k: start + 1 + k * spokes + np.arange(spokes)
        faces = [(start, ring(0)[i], ring(0)[(i + 1) % spokes]) for i in range(spokes)]
        rows = [ring(k) for k in range(rings)] + [start + len(points) + np.arange(spokes)]
        for a, b in zip(rows[:-1], rows[1:]):
            faces += [(a[i], b[i], b[(i + 1) % spokes]) for i in range(spokes)] + [(a[i], b[(i + 1) % spokes], a[(i + 1) % spokes]) for i in range(spokes)]
        faces = np.asarray(faces, int)
        added = np.concatenate([points, skirt])
        corners = np.concatenate([np.asarray(shin['v'], float), added])[faces]
        if np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])[:, 1].sum() < 0:  # it faces forward
            faces = faces[:, ::-1]
        shin['v'] = np.concatenate([np.asarray(shin['v'], float), added])
        shin['f'] = np.concatenate([np.asarray(shin['f'], int), faces])
        shin['role'] = np.concatenate([np.asarray(shin['role']), np.full(len(faces), ROLES.index('pad'))])
        out[side] = int(len(faces))
    return out


RAG_STRIPS = {'thick': 0.0016, 'off': 0.003, 'rows': 5, 'draw': 0.35, 'below': 0.040, 'reach': 0.35,
              'thigh': ((0.48, 100, 0.105, 0.052), (0.64, -155, 0.080, 0.044), (0.58, 25, 0.070, 0.040)),
              'shin': ((0.14, 105, 0.115, 0.050), (0.22, -160, 0.095, 0.044), (0.44, 150, 0.085, 0.040), (0.40, 40, 0.070, 0.038)),
              'vest': {'tatters': (tuple((0.985, a, l, w) for a, l, w in ((-165, 0.090, 0.050), (-122, 0.070, 0.045), (-74, 0.100, 0.050), (-32, 0.062, 0.040),
                                                                         (30, 0.085, 0.045), (76, 0.070, 0.050), (124, 0.100, 0.045), (168, 0.075, 0.050))), 5, 0.014),
                       'fringe': (tuple((0.985, a, 0.070 + 0.035 * ((k * 7) % 5) / 4, 0.013) for k, a in enumerate(range(-166, 167, 14)) if abs(a) > 24), 3, 0.012)},
              'pelvis': ((0.0, -150, 0.062, 0.050), (0.0, -100, 0.088, 0.046), (0.0, -42, 0.050, 0.048), (0.0, 38, 0.055, 0.046), (0.0, 96, 0.066, 0.050), (0.0, 152, 0.084, 0.046))}
# rags hung off the cloth (`rag_strips`; trousers in `rags`, a shirt's `shirt_tails`): a strip's thickness, metres it hangs off the cloth, its rows, metres it comes
# in per metre it falls where the cloth under it does, metres under the waist a shirt tail begins, and the angle round its place the cloth is read over; then each
# part's strips: the share of the way down the part it hangs from, degrees round from the front toward the leg's outside (the wearer's right, on the hips), metres
# long and wide. `vest`: a cut-off's ragged hem or its fringe (`vest_rags`): its strips hung from its hem round the waist, their rows, and metres they hang
# off the cloth (over the belt)


def rag_strips(part, start, end, outward, specs, front_clear=False, rows=None, off=None, under=None):
    """`part` (changed in place) with a ragged strip of cloth hung off it for each of `specs` (`RAG_STRIPS`): a thin
    closed sheet, its top sunk into the cloth, hung down the part clear of it, narrowing unevenly to a torn end. Read
    about the line from `start` to `end` (a leg's joints; the hips' middle), `outward` the sign of x that is its
    outside. A rigid part's rag turns with its bone; it is of the role `rag`, which the seam gate reads as added and
    as no end of the part (`worn_parts`). With `front_clear` none hangs before the leg (a shin guard is there).
    `under`: the vertices of what it hangs on over, past the part's own end (the hips under a cut-off's hem).
    Returns [(degrees, top, long)] of the strips hung."""
    v = np.asarray(part['v'], float)
    start, end = np.asarray(start, float), np.asarray(end, float)
    middle = lambda z: start + ((np.asarray(z, float) - start[2]) / (end[2] - start[2]))[..., None] * (end - start)
    seen = v if under is None else np.concatenate([v, np.asarray(under, float)])
    rel = seen - middle(seen[:, 2])
    angle, radius = np.arctan2(rel[:, 0] * outward, rel[:, 1]), np.hypot(rel[:, 0], rel[:, 1])
    rows, thick, off = rows or RAG_STRIPS['rows'], RAG_STRIPS['thick'], RAG_STRIPS['off'] if off is None else off
    hung, added, faces = [], [], []
    count = len(v)
    specs = [spec for spec in specs if not (front_clear and abs(spec[1]) < 60)]
    each = 4 * rows * 2 + 4 * (rows + 2)  # a strip's triangles: its two faces and its rim
    room = max((bake.BUDGET['chest' if len(part['f']) > bake.BUDGET['slot'] else 'slot'] - len(part['f'])) // each, 0)  # no more than the part's budget has room for (pfh0's hips: 4 of 6, client 2026-12-22)
    if room < len(specs):
        specs = [specs[i] for i in np.unique(np.round(np.linspace(0, len(specs) - 1, room)).astype(int))] if room else []
    for k, (share, degrees, long, wide) in enumerate(specs):
        a = np.radians(degrees)
        way, across = np.array([np.sin(a) * outward, np.cos(a), 0.0]), np.array([np.cos(a) * outward, -np.sin(a), 0.0])
        top = start[2] + share * (end[2] - start[2]) if share > 0 else start[2] - RAG_STRIPS['below']
        heights = top - long * np.linspace(0.0, 1.0, rows + 1)
        near = np.abs((angle - a + np.pi) % (2 * np.pi) - np.pi) < RAG_STRIPS['reach']
        found = np.array([radius[near & (np.abs(seen[:, 2] - z) < 0.025)].max(initial=-np.inf) for z in heights])
        if not np.isfinite(found[0]):
            continue
        out = np.empty(rows + 1)
        out[0] = found[0] + off
        for r in range(1, rows + 1):  # hung: clear of the cloth under it, coming in under a bulge only slowly
            out[r] = max(found[r] + off, out[r - 1] - RAG_STRIPS['draw'] * (heights[r - 1] - heights[r]))
        rng = np.random.default_rng(1000 + 37 * k + int(outward > 0) + int(round(1000 * share)))
        half = wide / 2 * (1 - 0.86 * np.linspace(0.0, 1.0, rows + 1) ** 1.4) * (1 + 0.3 * (rng.random(rows + 1) - 0.5))
        drift = np.cumsum(0.007 * (rng.random(rows + 1) - 0.5))
        drift[0] = 0.0
        mid = middle(heights) * np.array([1.0, 1.0, 0.0]) + heights[:, None] * np.array([0.0, 0.0, 1.0]) + out[:, None] * way + drift[:, None] * across
        outer = np.stack([mid - half[:, None] * across, mid + 0.003 * way, mid + half[:, None] * across], axis=1)
        outer[0] -= (off + 0.004) * way  # its top sunk into the cloth: no gap is seen over it
        o = count + np.arange((rows + 1) * 3).reshape(rows + 1, 3)
        twin = (rows + 1) * 3  # each outside point's own on the inside
        points = np.concatenate([outer.reshape(-1, 3), (outer - thick * way).reshape(-1, 3)])
        outside = np.asarray([q for r in range(rows) for c in range(2)
                              for q in ((o[r, c], o[r + 1, c], o[r + 1, c + 1]), (o[r, c], o[r + 1, c + 1], o[r, c + 1]))], int)
        corners = points[outside - count]
        if (np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]) @ way).sum() < 0:  # its outside faces out
            outside = outside[:, ::-1]
        sides = {(int(q[i]), int(q[(i + 1) % 3])) for q in outside for i in range(3)}
        rim = [(one, other) for one, other in sides if (other, one) not in sides]  # the sheet's edge, walked as its outside's faces turn
        walls = [q for one, other in rim for q in ((other, one, one + twin), (other, one + twin, other + twin))]
        mine = np.concatenate([outside, outside[:, ::-1] + twin, np.asarray(walls, int)])
        added.append(points)
        faces.append(mine)
        count += len(points)
        hung.append((float(degrees), float(top), float(long)))
    if added:
        faces = np.concatenate(faces)
        part['v'] = np.concatenate([v] + added)
        part['f'] = np.concatenate([np.asarray(part['f'], int), faces])
        part['role'] = np.concatenate([np.asarray(part['role']), np.full(len(faces), ROLES.index('rag'))])
    return hung


def ragged(parts, legs, marks, cut, shirt=None):
    """`parts` (changed in place) with their rags hung (`rag_strips`): off each leg of trousers in `rags`, and a
    shirt's tails round the hips with `shirt_tails`. Each leg's are kept in `legs` (`'strips'`), for the paint. The
    strips hung, by part."""
    out = {}
    if cut.get('rags'):
        for side in 'lr':
            leg = legs[side]
            outward = -1.0 if side == 'l' else 1.0
            leg['strips'] = {'thigh': rag_strips(parts['leg' + side], leg['hip'], leg['knee'], outward, RAG_STRIPS['thigh']),
                             'shin': rag_strips(parts['shin' + side], leg['knee'], leg['ankle'], outward, RAG_STRIPS['shin'], front_clear=bool(cut.get('shin_guards')))}
            out['leg' + side], out['shin' + side] = len(leg['strips']['thigh']), len(leg['strips']['shin'])
    if (shirt or {}).get('vest_rags'):  # a cut-off's hem in tatters, or fringed, hung over the belt all round but before, where it hangs open
        specs, rows, off = RAG_STRIPS['vest'][shirt['vest_rags']]
        waist = np.array([marks['x'], marks['y'], marks['waist'][2]])
        out['chest'] = len(rag_strips(parts['chest'], waist + np.array([0.0, 0.0, marks['tall']]), waist, 1.0, specs, rows=rows, off=off,
                                      under=parts['pelvis']['v']))
    if cut.get('shirt_tails'):
        waist = np.array([marks['x'], marks['y'], marks['waist'][2]])
        out['pelvis'] = len(rag_strips(parts['pelvis'], waist, waist - np.array([0.0, 0.0, 0.3]), 1.0, RAG_STRIPS['pelvis']))
    return out


def creases(points, along, seed, spacing=0.024):
    """0-1 per texel: soft creases across a trouser leg `along` (metres, up the leg), unevenly spaced and tilted, each
    fading in and out round the leg, not the even rings a single wave draws."""
    bend = 0.35 * spacing * (texture.grain(points, 0.04, seed=seed) - 0.5) * 4
    wave = 0.5 + 0.5 * np.sin((along + bend) * 2 * np.pi / spacing + 2.5 * texture.grain(points, 0.018, seed=seed + 100))
    there = _smooth(0.35, 0.65, texture.grain(points * np.array([1.0, 1.0, 0.5]), 0.025, seed=seed + 200))
    return wave ** 3 * there


def paint_trousers(token, points, roles, normals, marks, legs, wear=0.5, opened=None):
    """(shade, layer, height) per texel of a trouser part: a twill in the second cloth, its seams (outside, inside,
    the seat's and the yoke's), the fly, slant front pockets (their bags in the first cloth) and patch pockets behind,
    the back pockets in the first leather (a spare channel), no patches over the knees (user, 2026-12-06), copper
    rivets in the first metal, the folds at the crotch, behind the knee and stacked over the shoe, the hem, wear at the
    knees, the grime of a working day."""
    cut = marks.get('trousers') or {}
    dress = cut.get('kind') == 'dress trousers'  # a fine wool: welt pockets behind, no rivets or cargo pockets, a pressed crease
    cargo = not dress and cut.get('cargo', True)  # a uniform's trousers may have none
    reflect = np.zeros(len(points), bool)  # a uniform's reflective bands and a side stripe: `TRIM_LEG`'s channel
    pad = np.zeros(len(points), bool)  # the second leather: its knee pads
    hard = roles == ROLES.index('pad')  # a knee pad's hard shell (`knee_shells`), on a shin
    seen_through = np.zeros(len(points), bool)  # a rip's hole: the wearer's own skin under it
    stud = np.zeros(len(points), bool)  # its rivets: metal on the pad, where the pad's own channel is drawn over every other rivet
    shade = np.full(len(points), float(DRESS_SHADE if dress else TROUSER_SHADE))
    height = np.zeros(len(points))
    x, y, z = points[:, 0] - marks['x'], points[:, 1] - marks['y'], points[:, 2]
    front, back = normals[:, 1] > 0.3, normals[:, 1] < -0.3
    weave = WOOL if dress else 1.0
    height += weave * 0.00014 * np.sin(2 * np.pi * (points @ np.array([0.6, 0.0, 0.8])) / 0.0017)
    shade += weave * (8 * (texture.grain(points, 0.0012, seed=63) - 0.5) + 6 * (texture.grain(points * np.array([1.0, 1.0, 0.15]), 0.0014, seed=65) - 0.5))
    grime = np.zeros(len(points))
    fold = np.zeros(len(points))
    role = lambda name: roles == ROLES.index(name)
    waist = marks['waist'][2]
    lining = np.zeros(len(points), bool)  # the first cloth
    canvas = np.zeros(len(points), bool)  # the first leather
    rivet = np.zeros(len(points), bool)  # the first metal
    if token == 'pelvis':
        below = waist - z
        # the fly: a stitched J on the wearer's left of the front's middle, the middle seam beside it
        fly = front & (below > 0.0) & (below < 0.19)
        shade -= SEAM_LINE * fly * _band(x, 0.0004)
        curve = np.where(below < 0.15, np.abs(x + 0.032), np.hypot(x + 0.012, below - 0.15) - 0.02)
        shade -= STITCHED * fly * _stitches(curve, z + x)
        height += 0.0005 * fly * (x < 0) * (x > -0.032)
        # slant front pockets: their openings run from the waist down to the side seam, the shade inside them
        for out in (-1.0, 1.0):
            a, b = np.array([0.10 * out, waist - 0.005]), np.array([0.165 * out, waist - 0.11])
            mine = front & (x * out > 0.05)
            if dress:  # drawn on what of this body's hips faces forward: the Human female's waist is 2 cm narrower than
                # where the opening began, and only ragged scraps of it were drawn on her side (client, 2026-12-16)
                fits = 1.0
                for part in POCKET_IN[1]:
                    here = a + part * (b - a)
                    faced = mine & (normals[:, 1] > POCKET_IN[3]) & (np.abs(z - here[1]) < 0.008)
                    if faced.any():  # squarely forward, and most of it: one facet out on the side is not the hip's front
                        fits = min(fits, (float(np.percentile(x[faced] * out, 90)) - POCKET_IN[0]) / abs(here[0]))
                a[0], b[0] = a[0] * max(fits, POCKET_IN[2]), b[0] * max(fits, POCKET_IN[2])
            rel = np.stack([x, z], axis=1) - a
            t = np.clip(rel @ (b - a) / ((b - a) @ (b - a)), 0.0, 1.0)
            gap = np.linalg.norm(rel - t[:, None] * (b - a), axis=1)
            shade -= SEAM_LINE * mine * _band(gap, 0.0005)
            shade -= STITCHED * mine * _stitches(gap - 0.005, z)
            inner = mine & (((b - a)[0] * rel[:, 1] - (b - a)[1] * rel[:, 0]) * out > 0) & (gap < 0.012)
            shade -= 18 * inner * (1 - _smooth(0.0, 0.012, gap))
            lining |= inner & (gap < 0.006) & (gap > 0.0008)
            for end in (a, b) if not dress else ():  # a rivet at each end of the opening
                rivet |= mine & (np.hypot(x - end[0], z - end[1]) < RIVET)
        if dress:  # the waistband's lower seam, under the belt; behind, a welt pocket each side, a button under it
            shade -= SEAM_LINE * _band(below - WAISTBAND, 0.0004)
            height += 0.0005 * (below < WAISTBAND)
            for out in (-1.0, 1.0):
                px, at = WELT_POCKET[0] * out, waist - WELT_POCKET[1]
                across = back & (np.abs(x - px) < WELT_POCKET[2])
                shade -= SEAM_LINE * 2.2 * across * _band(z - at, 0.0009)
                height -= 0.0005 * across * (_band(z - at, 0.0009) > 0)
                shade -= STITCHED * back * (np.abs(x - px) < WELT_POCKET[2] + 0.004) * (_stitches(np.abs(z - at) - 0.005, x) > 0)
                shade -= STITCHED * back * (np.abs(z - at) < 0.005) * (_stitches(np.abs(x - px) - WELT_POCKET[2] - 0.004, z) > 0)
                r = np.hypot(x - px, z - (at - 0.013))
                button = back & (r < BUTTON)
                rivet |= button
                height += 0.0014 * button * np.sqrt(np.clip(1 - (r / BUTTON) ** 2, 0, 1))
        # patch pockets behind, the yoke over them and the seat's middle seam
        for out in (-1.0, 1.0) if not dress else ():
            px, top, low = 0.085 * out, waist - 0.075, waist - 0.215
            inside_x, inside_z = np.abs(x - px) < 0.065, (z < top) & (z > low)
            patch = back & inside_x & inside_z
            for corner in (-1.0, 1.0):
                rivet |= back & (np.hypot(x - px - corner * 0.058, z - top + 0.006) < RIVET)
            rim = np.minimum(0.065 - np.abs(x - px), np.minimum(top - z, z - low))
            canvas |= patch & (rim > 0.0)
            height += 0.0008 * patch * _smooth(0.0, 0.002, rim)
            shade -= SEAM_LINE * (back & ((_band(np.abs(x - px) - 0.065, 0.0004) > 0) & inside_z | (_band(z - low, 0.0004) > 0) & inside_x))
            shade -= STITCHED * (back & (inside_z & (_stitches(np.abs(x - px) - 0.061, z) > 0) | inside_x & (_stitches(z - low - 0.004, x) > 0)))
            shade -= STITCHED * back * inside_x * (_stitches(top - z - 0.004, x) + _stitches(top - z - 0.009, x))
            shade -= 14 * back * inside_x * (z < top) * (1 - _smooth(0.0, 0.006, top - z))
            yoke = waist - 0.05 - 0.05 * (1 - np.abs(x) / 0.18)
            shade -= SEAM_LINE * back * (np.abs(x) < 0.19) * _band(z - yoke, 0.0004)
            shade -= STITCHED * back * (np.abs(x) < 0.19) * _stitches(z - yoke + 0.005, x)
        shade -= SEAM_LINE * back * _band(x, 0.0004) * (below > 0.05)
        # the folds at the crotch: whiskers fanning out over the tops of the thighs
        for out in (-1.0, 1.0):
            rel = np.stack([x * out, z - (waist - 0.24)], axis=1)
            angle = np.arctan2(rel[:, 1], rel[:, 0])
            reach = np.linalg.norm(rel, axis=1)
            wave = 0.5 + 0.5 * np.sin(angle * 11 + 2 * texture.grain(points, 0.03, seed=67))
            fold += 0.0017 * front * wave ** 3 * _smooth(0.03, 0.06, reach) * (1 - _smooth(0.10, 0.18, reach)) * (angle > 0.1) * (angle < 1.3)
        grime += 0.3 * back * (1 - _smooth(0.0, 0.15, np.abs(z - (waist - 0.2))))
    else:
        side = token[-1]
        leg = legs[side]
        top, bottom = (leg['hip'], leg['knee']) if token.startswith('leg') else (leg['knee'], leg['ankle'])
        axis = _axis_at(points, top, bottom)
        rel = points - axis
        out = rel[:, 0] * leg['out']
        # the seams down each leg's outside and inside, a ridge with a stitch beside it
        shade -= SEAM_LINE * _band(rel[:, 1] + 0.004, 0.0004)
        height += 0.0006 * _ridge(rel[:, 1] + 0.004, 0.0025)
        shade -= STITCHED * (out > 0) * (_stitches(rel[:, 1] + 0.008, z) + _stitches(rel[:, 1], z))
        shade -= STITCHED * (out < 0) * _stitches(rel[:, 1] - 0.0, z)
        knee = leg['knee']
        to_knee = points - knee
        if token.startswith('leg'):
            # wear on the knee's front, and creases behind it
            near = 1 - _smooth(0.02, 0.09, np.linalg.norm((to_knee - np.array([0, 0.05, 0])) * np.array([1.0, 1.0, 0.6]), axis=1))
            shade += 16 * wear * front * near
            grime += 0.4 * front * near
            # a cargo pocket on the outside of the thigh: a bellows patch, its flap over its top closed by a snap
            up_k = z - knee[2]
            pocket = (out > 0.0) & (np.abs(rel[:, 1]) < CARGO[2]) & (up_k > CARGO[0]) & (up_k < CARGO[1]) & cargo
            rim = np.minimum(np.minimum(up_k - CARGO[0], CARGO[1] - up_k), CARGO[2] - np.abs(rel[:, 1]))
            height += 0.0014 * pocket * _smooth(0.0, 0.004, rim)
            shade -= SEAM_LINE * pocket * _band(rim, 0.0005)
            shade -= STITCHED * pocket * _stitches(rim - 0.004, up_k + rel[:, 1])
            flap = pocket & (up_k > CARGO[1] - CARGO[3])
            shade -= 30 * pocket * ~flap * (1 - _smooth(0.0, 0.010, CARGO[1] - CARGO[3] - up_k))
            shade -= SEAM_LINE * pocket * _band(up_k - (CARGO[1] - CARGO[3]), 0.0005)
            snap = flap & (np.hypot(rel[:, 1], up_k - (CARGO[1] - CARGO[3] + 0.010)) < 0.0045)
            rivet |= snap
            grime += 0.3 * pocket * (1 - _smooth(0.0, 0.02, rim))
            fold += 0.0018 * back * creases(points, z - knee[2], 69) * (1 - _smooth(0.02, 0.10, np.abs(z - knee[2] - 0.02)))
        else:
            ankle = leg['ankle']
            near = 1 - _smooth(0.02, 0.09, np.linalg.norm((to_knee - np.array([0, 0.05, 0])) * np.array([1.0, 1.0, 0.6]), axis=1))
            shade += 16 * wear * front * near
            fold += 0.0018 * back * creases(points, z - knee[2], 71) * (1 - _smooth(0.02, 0.08, np.abs(z - knee[2] + 0.02)))
            # stacked over the shoe: ripples round the leg, more toward the hem
            up = z - ankle[2]
            fold += (0.0012 if dress else 0.0024) * creases(points, up + 0.012 * np.sin(np.arctan2(rel[:, 1], rel[:, 0]) * 2), 73, 0.032) * (1 - _smooth(0.02, 0.14, up))
            # the hem, turned up 2 cm and stitched
            shade -= STITCHED * _stitches(up - 0.022, rel[:, 0] + rel[:, 1])
            height += 0.0005 * _ridge(up - 0.024, 0.003)
            grime += 0.8 * (1 - _smooth(0.0, 0.10, up))
            if cut.get('bands'):  # two reflective bands round the shin, sewn on
                for low in BANDS[:2]:
                    at = up - low
                    band = (at > 0) & (at < BANDS[2])
                    reflect |= band
                    shade = np.where(band, 204 + 9 * np.sin(2 * np.pi * (rel[:, 0] + z) / 0.0018) * np.sin(2 * np.pi * (rel[:, 1] - z) / 0.0018), shade)
                    height = np.where(band, 0.0003, height)
                    fold = np.where(band, 0.4 * fold, fold)
                    shade -= STITCHED * (_stitches(at - 0.003, rel[:, 0] + rel[:, 1]) + _stitches(at - BANDS[2] + 0.003, rel[:, 0] + rel[:, 1]))
        if cut.get('knee_pads'):  # a pad strapped over each knee: a ribbed shell on the front, its two straps round the leg
            off = (points - knee - np.array([0.0, KNEE_PAD[3], KNEE_PAD[4]])) / np.array([KNEE_PAD[0], 1.0, KNEE_PAD[1]])
            reach = np.hypot(off[:, 0], off[:, 2])
            shell = (reach < 1.0) & (normals[:, 1] > 0.1)
            strap = ~shell & (np.minimum(np.abs(z - knee[2] - KNEE_PAD[4] - 0.55 * KNEE_PAD[1]), np.abs(z - knee[2] - KNEE_PAD[4] + 0.55 * KNEE_PAD[1])) < KNEE_PAD[2] / 2)
            pad |= shell | strap
            ribs = 0.5 + 0.5 * np.sin(2 * np.pi * (z - knee[2]) / 0.022)
            shade = np.where(shell, 92 + 16 * ribs * (reach < 0.8) + 8 * (texture.grain(points, 0.004, seed=97) - 0.5), np.where(strap, 84 + 6 * np.sin(2 * np.pi * z / 0.0015), shade))
            height = np.where(shell, 0.0030 * _smooth(1.0, 0.82, reach) + 0.0008 * ribs * (reach < 0.8), np.where(strap, 0.0009, height))
            fold = np.where(pad, 0.0, fold)
            shade -= 26 * ~pad * (reach > 1.0) * (reach < 1.12) * (normals[:, 1] > 0.1)  # the pad's shade on the cloth round it
    if token != 'pelvis' and cut.get('stripe'):  # a stripe down the outside of each leg, in the gang's colour
        striped = (out > 0) & (np.abs(rel[:, 1] + 0.004) < STRIPE_LEG)
        reflect |= striped
        shade = np.where(striped, 182 + 8 * (texture.grain(points, 0.003, seed=131) - 0.5), shade)
        fold = np.where(striped, 0.5 * fold, fold)
    if token == 'pelvis' and cut.get('stripe'):
        striped = (np.abs(x) > 0.09) & (np.abs(y + 0.004) < STRIPE_LEG) & (waist - z > 0.045) & (np.abs(normals[:, 0]) > 0.5)
        reflect |= striped
        shade = np.where(striped, 182 + 8 * (texture.grain(points, 0.003, seed=131) - 0.5), shade)
    if token == 'legr' and cut.get('bandana'):  # a bandana tied round the right thigh: a band, its knot and two ends on the outside
        at = z - knee[2] - BANDANA[0]
        knot = np.hypot(rel[:, 1] + 0.004, at - BANDANA[1] / 2) < 0.016
        tails = (np.abs(rel[:, 1] + 0.004 + 0.3 * at) < 0.012) & (at < 0) & (at > -0.07)
        tied = ((at > 0) & (at < BANDANA[1])) | ((out > 0) & (knot | tails))
        lining |= tied
        dots = np.sin(2 * np.pi * (rel[:, 0] + z) / 0.011) * np.sin(2 * np.pi * (rel[:, 1] - z) / 0.011)
        shade = np.where(tied, 168 + 26 * (dots > 0.55) - 12 * (texture.grain(points, 0.004, seed=133) - 0.5), shade)
        height = np.where(tied, 0.0012 + 0.0008 * ((out > 0) & knot), height)
        fold = np.where(tied, 0.3 * fold, fold)
    if token != 'pelvis' and (cut.get('flames') or cut.get('patches') or cut.get('torn')):
        thigh = token.startswith('leg')
        side = 1.0 if token[-1] == 'l' else -1.0
        up = z - (knee[2] if thigh else float(leg['ankle'][2]) - HEM_UNDER)
        turn = np.arctan2(rel[:, 1], rel[:, 0])
        if cut.get('flames'):  # flames licking up each leg from its hem and from over the knee, printed in the gang's colour and cracked with wear
            start = FLAMES[0] if thigh else BOOT_TOP[0] + 0.012 if cut.get('boot_tops') else 0.012
            tongue = 0.5 + 0.5 * np.sin(FLAMES[3] * (turn + 2.2 * up) + 1.3 * side)
            lick = FLAMES[1] + FLAMES[2] * tongue ** 2 * (0.55 + 0.9 * texture.grain(points * np.array([1.0, 1.0, 0.2]), 0.03, seed=151))
            hollow = (up - start) < 0.45 * (lick - FLAMES[1]) * (tongue > 0.75)  # each tongue's heart is the cloth's
            aflame = (up > start) & (up - start < lick) & ~hollow & ~pad & ~hard & (texture.grain(points, 0.0035, seed=153) > 0.4 * wear)
            reflect |= aflame
            shade = np.where(aflame, 178 + 10 * (texture.grain(points, 0.003, seed=155) - 0.5), shade)
            fold = np.where(aflame, 0.6 * fold, fold)
        if cut.get('patches'):  # patches of other cloth sewn on the front with big stitches
            across, middle, half_w, half_h = PATCHES[0 if thigh else 1]
            lean = rel[:, 0] * side - across + 0.25 * (up - middle)
            rim = np.minimum(half_w - np.abs(lean), half_h - np.abs(up - middle))
            patch = (rel[:, 1] > 0.0) & (rim > 0.0) & ~pad & ~hard
            if thigh == (side > 0):  # a leg's two patches are of two cloths, and the other leg's the other way about
                lining |= patch
            else:
                reflect |= patch
            shade = np.where(patch, 150 + 22 * (texture.grain(points, 0.012, seed=157) - 0.5) + 10 * np.sin(2 * np.pi * (rel[:, 0] + z) / 0.0021), shade)
            height += 0.0011 * patch * _smooth(0.0, 0.003, rim)
            shade -= 2.2 * STITCHED * patch * (np.abs(rim - 0.006) < 0.0012) * (np.mod(lean + up, 0.011) < 0.007)
            fold = np.where(patch, 0.5 * fold, fold)
        if cut.get('torn'):  # torn: ragged holes with what is under them in shadow, their edges frayed pale, the hem in tatters
            heavy = bool(cut.get('rags'))  # in rags: more of it gone, nicked all over, threads hung under each hole
            seed = 159 + int(side > 0) + 2 * int(thigh)
            whole = RIPPED[1] - (TORN_HEAVY[0] if heavy else 0.0)
            rip = texture.grain(points * np.array([1.0, 1.0, 0.55]), RIPPED[0], seed=seed)
            threads = np.sin(2 * np.pi * z / 0.0019)
            hole = (rip > whole) & ~pad & ~hard & ~reflect & ~lining
            if heavy:
                hole |= (texture.grain(points * np.array([1.0, 1.0, 0.4]), TORN_HEAVY[2], seed=seed + 20) > TORN_HEAVY[3]) & ~pad & ~hard & ~reflect & ~lining
            ripped = hole.copy()  # a rip in the leg, not a tatter at its hem: the wearer's leg is seen in it, in the cloth's shade under its upper
            # edge, a few of the weave's threads left across it
            if not thigh:
                hole |= (up < RIPPED[3] * texture.grain(points * np.array([1.0, 1.0, 0.08]), 0.011, seed=163)) & (up > 0.004)
            frayed = (rip > whole - RIPPED[2]) & ~hole & ~pad & ~hard
            lip = texture.grain((points + np.array([0.0, 0.0, HOLE[1]])) * np.array([1.0, 1.0, 0.55]), RIPPED[0], seed=seed) <= whole
            strand = ripped & (np.mod(z + 0.004 * texture.grain(points * np.array([1.0, 1.0, 0.0]), 0.02, seed=seed + 40), HOLE[2]) < HOLE[3]) \
                & (texture.grain(points * np.array([0.3, 0.3, 1.0]), 0.006, seed=seed + 41) > 0.35)
            seen_through |= ripped & ~strand
            shade = np.where(hole, 24 + 14 * (threads > 0.75), shade)
            shade = np.where(ripped, np.where(strand, 196.0, HOLE[0] - 46.0 * lip), shade)
            height = np.where(hole, -0.0012, height)
            height = np.where(strand, 0.0002, height)
            shade += 42 * frayed * (0.4 + 0.6 * (threads > 0.2))
            height += 0.0005 * frayed
            if heavy:
                over = texture.grain((points + np.array([0.0, 0.0, TORN_HEAVY[1]])) * np.array([1.0, 1.0, 0.55]), RIPPED[0], seed=seed) > whole
                hung = over & ~hole & ~pad & ~hard & (np.mod(turn * 0.085, 0.0046) < 0.0015)
                shade += 34 * hung
                height += 0.0006 * hung
            fold = np.where(hole, 0.0, fold)
    if token != 'pelvis' and (cut.get('shin_guards') or cut.get('boot_tops') or cut.get('marks') or cut.get('lettering')):
        thigh = token.startswith('leg')
        side = 1.0 if token[-1] == 'l' else -1.0
        foot = float(leg['ankle'][2]) - HEM_UNDER  # not the lowest texel: a part's unused texels lie at the origin (client, 2026-12-22: no boot was drawn)
        up = z - (knee[2] if thigh else foot)
        round_leg = np.arctan2(rel[:, 0], rel[:, 1])  # 0 before the leg
        girth = np.maximum(np.hypot(rel[:, 0], rel[:, 1]), 0.02)
        if cut.get('marks'):  # the gang's marks daubed on in its colour: a cross, a chevron, a triangle, strokes; cracked with wear
            from . import motif
            wide, tall_cell, share, half = LEG_MARKS
            cells = np.floor(round_leg * girth / wide), np.floor(z / tall_cell)
            pick = np.mod(np.sin(cells[0] * 12.9898 + cells[1] * 78.233 + 3.1 * side + 1.7 * thigh) * 43758.5453, 1.0)
            a = (np.mod(round_leg * girth, wide) / wide - 0.5) * 2.0  # -1 to 1 in its cell
            b = (np.mod(z, tall_cell) / tall_cell - 0.5) * 2.0
            which = np.floor(pick / share * 4.0)  # 0-3 in the marked cells
            stroke = half / (wide / 2)
            drawn = np.zeros(len(points), bool)
            drawn |= (which == 0) & (motif._stroke(a, b, [(-0.5, -0.5), (0.5, 0.5)], stroke) | motif._stroke(a, b, [(-0.5, 0.5), (0.5, -0.5)], stroke))
            drawn |= (which == 1) & (motif._stroke(a, b, [(-0.55, -0.1), (0.0, 0.45), (0.55, -0.1)], stroke) | motif._stroke(a, b, [(-0.55, -0.55), (0.0, 0.0), (0.55, -0.55)], stroke))
            drawn |= (which == 2) & motif._stroke(a, b, [(-0.5, -0.45), (0.0, 0.5), (0.5, -0.45), (-0.5, -0.45)], stroke)
            drawn |= (which == 3) & (motif._stroke(a, b, [(-0.45, -0.5), (-0.15, 0.5)], stroke) | motif._stroke(a, b, [(-0.05, -0.5), (0.25, 0.5)], stroke) | motif._stroke(a, b, [(0.35, -0.5), (0.6, 0.35)], stroke))
            daubed = (pick < share) & drawn & ~pad & ~hard & ~reflect & ~lining & ~seen_through & (texture.grain(points, 0.0035, seed=165) > 0.45 * wear)
            if not thigh and cut.get('boot_tops'):
                daubed &= up > BOOT_TOP[0] + 0.02
            if token == 'legr' and cut.get('lettering'):  # none across the word painted there
                daubed &= (np.abs(up - LEG_WORD[0] - LEG_WORD[3] * -round_leg * girth) > 0.6 * LEG_WORD[1] + 0.012) | (np.abs(round_leg) > 1.45)
            reflect |= daubed
            shade = np.where(daubed, 172 + 10 * (texture.grain(points, 0.003, seed=167) - 0.5), shade)
            fold = np.where(daubed, 0.6 * fold, fold)
        if cut.get('lettering') and token == 'legr':  # a word painted across the right thigh's front by hand, read from before the wearer
            from . import motif
            middle, letter, fits, climb = LEG_WORD
            word = str(cut['lettering'])
            letter = min(letter, fits / (motif.LETTERED[0] / 6.0 * len(word)))
            across = -round_leg * girth  # laid round the thigh, so no letter is drawn short where the leg turns away
            worded = (np.abs(round_leg) < 1.45) & motif.lettered(word, across, up - middle - climb * across, letter) & ~hard
            worded &= texture.grain(points, 0.0035, seed=169) > 0.40 * wear
            if cut.get('knee_pads'):  # the pads' channel is the pads' colour: the word goes in the gang's
                reflect |= worded
            else:
                pad |= worded
            shade = np.where(worded, 186 + 10 * (texture.grain(points, 0.003, seed=171) - 0.5), shade)
            fold = np.where(worded, 0.6 * fold, fold)
        booted = np.zeros(len(points), bool)
        if not thigh and cut.get('boot_tops'):  # a tall boot's shaft up the shin, the trouser leg bloused over its top: laced up the front through
            # eyelets, a padded collar, a buckled strap round it; in the knee pads' channel, which is the boots' colour
            shaft, tongue, apart, collar, strap_at, strap_wide = BOOT_TOP
            rag = np.zeros(len(points))
            if cut.get('torn'):  # the leg's hem in rags hung down over the boot, each strip its own length, frayed pale at its end
                rag = TORN_HEAVY[4 if cut.get('rags') else 5] * texture.grain(points * np.array([1.0, 1.0, 0.05]), 0.013, seed=191) ** 1.4
            booted = (up < shaft - rag) & ~hard
            across = rel[:, 0]
            before_leg = rel[:, 1] > 0.0
            leather = 80 + 7 * (texture.grain(points, 0.006, seed=173) - 0.5) + 10 * np.clip(normals[:, 2], 0.0, 1.0)
            on_tongue = booted & before_leg & (np.abs(across) < tongue)
            zig = np.abs(2.0 * np.mod(up / apart, 1.0) - 1.0)  # a lace from one side's eyelet to the other's and back
            lace = on_tongue & (np.abs(np.abs(across) / tongue - zig) < 0.16) & (up > 0.012) & (up < shaft - collar)
            eyelet = booted & before_leg & (np.hypot(np.abs(across) - tongue - 0.004, np.mod(up, apart) - apart / 2) < 0.0036) & (up < shaft - collar)
            banded = booted & (np.abs(up - strap_at) < strap_wide / 2) & ~on_tongue
            shade = np.where(booted, leather - 10 * on_tongue + 44 * lace - 12 * banded - 20 * _band(np.abs(across) - tongue, 0.0009) * before_leg, shade)
            height = np.where(booted, 0.0006 + 0.0008 * lace - 0.0005 * on_tongue + 0.0009 * banded + 0.0012 * (up > shaft - collar), height)
            shade -= STITCHED * booted * _stitches(shaft - collar - up, round_leg * girth)
            shade -= 30 * ~booted * (up < shaft + 0.014) * (1 - _smooth(0.0, 0.014, up - shaft))  # the bloused leg's shade on the boot under it
            ragged = ~booted & ~hard & (up < shaft) & (up - (shaft - rag) < 0.006)
            shade += 30 * ragged * (np.mod(round_leg * girth, 0.0042) < 0.0022)
            shade -= 22 * booted * (1 - _smooth(0.0, 0.010, shaft - rag - up))  # the rags' shade on the boot
            height += 0.0026 * ~booted * _ridge(up - shaft - 0.016, 0.016)  # the leg gathered over the boot's top
            buckle = banded & (out > 0) & _buckle_like(rel[:, 1] - 0.004, up - strap_at)
            stud |= eyelet | buckle
            pad |= booted
            seen_through &= ~booted
            reflect &= ~booted
            lining &= ~booted
            fold = np.where(booted, 0.0, fold)
        if not thigh and cut.get('shin_guards'):  # a moulded plate on the shin's front under the knee's shell, a ridge down it, riveted, held by two
            # straps round the calf; the gang's mark on it in its colour
            under, over, wide_top, wide_end, guard_rim, straps, strap_wide, rivet_size = SHIN_GUARD
            high = knee[2] - under
            low = foot + (BOOT_TOP[0] + 0.012 if cut.get('boot_tops') else over)
            long = max(high - low, 1e-6)
            down = high - z
            half = wide_top + (wide_end - wide_top) * np.clip(down / long, 0.0, 1.0)
            edge = np.minimum(np.minimum(down, long - down), half - np.abs(rel[:, 0]))
            plate = (edge > 0) & (rel[:, 1] > 0.0) & ~hard
            ridge = _ridge(rel[:, 0], 0.007)
            lit = 84 + 30 * np.clip(normals[:, 2], 0.0, 1.0) - 16 * np.clip(-normals[:, 2], 0.0, 1.0)
            shade = np.where(plate, lit + 16 * ridge - 24 * _band(edge - guard_rim, 0.0012) + 7 * (texture.grain(points, 0.003, seed=175) - 0.5), shade)
            height = np.where(plate, 0.0032 * _smooth(0.0, guard_rim, edge) + 0.0012 * ridge - 0.0009 * _band(edge - guard_rim, 0.0012), height)
            shade -= 26 * ~plate * (edge > -0.006) * (rel[:, 1] > 0.0) * (1 - _smooth(0.0, 0.006, -edge))
            held = np.zeros(len(points), bool)
            for at in straps:
                held |= ~plate & (np.abs(down - at * long) < strap_wide / 2) & ~hard
                stud |= ~plate & (out > 0) & _buckle_like(rel[:, 1] - 0.002, down - at * long)
            shade = np.where(held, 74 + 6 * np.sin(2 * np.pi * round_leg * girth / 0.0016), shade)
            height = np.where(held, 0.0010, height)
            for at in (0.06, 0.94):
                for way in (-1.0, 1.0):
                    stud |= plate & (np.hypot(down - at * long, rel[:, 0] * way - (half - 0.011)) < rivet_size)
            sign = plate & (np.abs(rel[:, 0]) / 0.016 + np.abs(down - 0.36 * long) / 0.026 < 1.0) & (np.abs(rel[:, 0]) / 0.016 + np.abs(down - 0.36 * long) / 0.026 > 0.55)
            pad |= (plate | held) & ~sign
            reflect = (reflect & ~plate & ~held) | sign
            lining &= ~(plate | held)
            shade = np.where(sign, 184.0, shade)
            fold = np.where(plate | held, 0.0, fold)
    if token == 'pelvis' and cut.get('shirt_tails'):  # a ragged shirt's tails hung out over the trousers all round, each strip its own length,
        # frayed pale at its end, holed; in the pocket bags' channel, which the look gives the shirt's colour
        short, longer, strip, fray = SHIRT_TAILS
        level = np.array([1.0, 1.0, 0.0])
        round_hips = np.arctan2(x, y) * 0.16  # metres round the hips, about
        which = np.floor(round_hips / strip + 0.35 * np.sin(z / 0.05))  # each strip torn down a wavering line
        hang = short + longer * ((np.sin(which * 12.9898) * 43758.5453) % 1.0) + 0.012 * texture.grain(points * level, strip / 3, seed=183)
        down = waist - z
        slit = (np.abs(np.mod(round_hips / strip + 0.35 * np.sin(z / 0.05), 1.0) - 0.5) > 0.47) & (down > short * 0.5)
        tail = (down > 0.0) & (down < hang) & ~slit & (texture.grain(points * np.array([1.0, 1.0, 0.6]), 0.03, seed=185) < 0.86)
        weave = np.sin(2 * np.pi * (points @ np.array([0.7, 0.0, 0.7])) / 0.0021)
        tail_shade = (DARK_SHADE if (marks.get('shirt') or {}).get('dark') else 150.0) + 5 * weave + 8 * (texture.grain(points, 0.012, seed=187) - 0.5)
        ragged = tail & (hang - down < fray)
        shade = np.where(tail, tail_shade + 26 * ragged * (np.mod(np.arctan2(x, y) * 0.13, 0.0042) < 0.0022), shade)
        shade -= 28 * ~tail * (down > 0.0) * (down < hang + 0.012) * (1 - _smooth(0.0, 0.012, down - hang))  # their shade on the trousers
        height = np.where(tail, 0.0013, height)
        fold = np.where(tail, 0.5 * fold, fold)
        lining |= tail
        rivet &= ~tail
        canvas &= ~tail
    if token == 'pelvis' and cut.get('chain'):  # a wallet chain on the wearer's left, hung from the belt before the hip to the back pocket
        round_hip = np.arctan2(-x, y)  # 0 before the body, a quarter turn at the wearer's left
        t = (round_hip - CHAIN_HIP[0]) / (CHAIN_HIP[1] - CHAIN_HIP[0])
        hang = waist - CHAIN_HIP[2] - CHAIN_HIP[3] * np.sin(np.pi * np.clip(t, 0.0, 1.0))
        linked = (t > 0) & (t < 1) & (np.abs(z - hang) < CHAIN_HIP[4]) & (waist - z > 0.0)
        rivet |= linked
        chain_shade = np.where(np.mod(t * 46, 1.0) < 0.55, 205.0, 140.0)
        height += 0.0012 * linked
    if cut.get('check'):  # woven in a small check: two tones crossing, darkest where both threads are dark
        checked = (np.mod(np.floor((points[:, 0] + 0.6 * points[:, 1]) / CHECK), 2) + np.mod(np.floor(points[:, 2] / CHECK), 2))
        shade += 30 - 34 * checked
    if dress and cut.get('crease') and token != 'pelvis':  # pressed down the middle of each leg's front and back, from
        # below the pockets to the hem: a sharp ridge, lit along its crest and shaded beside it
        leg = legs[token[-1]]
        off = (points - _axis_at(points, *((leg['hip'], leg['knee']) if token.startswith('leg') else (leg['knee'], leg['ankle']))))[:, 0]
        pressed = (front | back) * _smooth(leg['hip'][2] - 0.05, leg['hip'][2] - 0.14, z)
        height += 0.0011 * pressed * _ridge(off, 0.0026)
        shade += pressed * (10 * _ridge(off, 0.0016) - 7 * _ridge(off, 0.007))
    if cut.get('baggy') and token != 'pelvis':  # cloth to spare: its folds deeper, slack ones across them
        slack = texture.grain(points * np.array([1.0, 1.0, 0.28]), 0.04, seed=177) ** 2
        fold = np.where(pad | hard, fold, BAGGY['fold'] * fold + BAGGY['slack'] * slack)
    height += fold
    shade += FOLD_SHADE * (fold / 0.0026 - 0.3)
    if hard.any():  # a moulded shell: lit from above, a raised boss down its middle, a groove inside its rim, a rivet at each corner
        knee = legs[token[-1]]['knee']
        off = (points - np.array([knee[0], 0.0, knee[2] - KNEE_SHELL[2]])) / np.array([KNEE_SHELL[0], 1.0, KNEE_SHELL[1]])
        reach = np.hypot(off[:, 0], off[:, 2])
        boss = _smooth(0.34, 0.26, np.abs(off[:, 0])) * _smooth(0.62, 0.52, np.abs(off[:, 2] + 0.05))
        moulded = 82 + 34 * np.clip(normals[:, 2], 0.0, 1.0) - 20 * np.clip(-normals[:, 2], 0.0, 1.0) + 12 * boss - 22 * _band(reach - 0.84, 0.03) + 7 * (texture.grain(points, 0.003, seed=99) - 0.5)
        shade = np.where(hard, moulded, shade)
        height = np.where(hard, 0.0012 * boss - 0.0010 * _band(reach - 0.84, 0.03), height)
        pad |= hard
        for across in (-0.62, 0.62):
            for up in (-0.6, 0.6):
                stud |= hard & (np.hypot((off[:, 0] - across) * KNEE_SHELL[0], (off[:, 2] - up) * KNEE_SHELL[1]) < 0.0045)
        rivet |= stud
    shade = np.where(role('dome') | role('cap'), shade * SEEN_INSIDE, shade)
    if opened is not None:
        shade *= 1.0 - AO_DARK * (1.0 - np.clip(opened, 0.0, 1.0))
    shade += wear * (20 * (texture.grain(points, 0.03, seed=75) - 0.5) + 8 * (texture.grain(points, 0.004, seed=77) - 0.5))
    shade += wear * WEATHER * weathered(points, normals, 211, spots=STAINS.get(cut.get('kind'), 12.0))
    if token != 'pelvis':
        leg = legs[token[-1]]
        shade += wear * WEATHER * dusted(points, leg['ground'], 213)
        kneel = 1 - _smooth(0.03, 0.08, np.linalg.norm((points - leg['knee'] - np.array([0.0, 0.06, 0.0])) * np.array([1.0, 1.0, 0.7]), axis=1))
        shade += wear * WEATHER * 14 * front * kneel * texture.grain(points, 0.01, seed=215) * (not dress)  # dust ground into the knees
    if cut.get('soiled'):  # grease and dirt (`SOIL`): hands wiped down the thighs, the knees and shins knelt in it, in broad ragged patches
        wiped = _smooth(0.48, 0.74, texture.grain(points * np.array([1.0, 1.0, 0.6]), 0.065, seed=225 + sum(map(ord, token)) % 5))
        shade -= wear * SOIL['trousers'] * wiped * (0.4 + 0.6 * front) * (0.5 + 0.9 * texture.grain(points, 0.007, seed=227))
    shade -= wear * 26 * np.clip(grime, 0, 1) * (0.5 + texture.grain(points, 0.012, seed=79))
    if dress:
        shade = DRESS_SHADE + EVEN * (shade - DRESS_SHADE)
    strips = roles == ROLES.index('rag')  # rags hung off it (`rag_strips`): the trousers' cloth, a shirt's on the hips; woven, grimed, frayed pale at their torn ends
    if strips.any():
        down = np.zeros(len(points))
        if token == 'pelvis':
            down = np.clip((waist - RAG_STRIPS['below'] - z) / 0.08, 0.0, 1.0)
        else:
            leg = legs[token[-1]]
            a, b = (leg['hip'], leg['knee']) if token.startswith('leg') else (leg['knee'], leg['ankle'])
            about = points - (a + ((z - a[2]) / (b[2] - a[2]))[:, None] * (np.asarray(b, float) - a))
            angle = np.arctan2(about[:, 0] * (-1.0 if token[-1] == 'l' else 1.0), about[:, 1])
            for degrees, top, long in leg.get('strips', {}).get('thigh' if token.startswith('leg') else 'shin', ()):
                mine = strips & (np.abs((angle - np.radians(degrees) + np.pi) % (2 * np.pi) - np.pi) < 0.7) & (z < top + 0.01) & (z > top - long - 0.01)
                down = np.where(mine, np.clip((top - z) / long, 0.0, 1.0), down)
        weave = np.sin(2 * np.pi * (points @ np.array([0.7, 0.0, 0.7])) / 0.0021)
        base = (DARK_SHADE if token == 'pelvis' and (marks.get('shirt') or {}).get('dark') else 150.0 if token == 'pelvis' else TROUSER_SHADE - 12.0)
        torn_end = _smooth(0.62, 0.95, down) * (np.sin(2 * np.pi * (points @ np.array([0.7, 0.7, 0.0])) / 0.0034) > -0.1)
        shade = np.where(strips, base + 5 * weave + 14 * (texture.grain(points, 0.01, seed=193) - 0.5) - wear * 16 * (1 - down) * texture.grain(points, 0.02, seed=195) + 30 * torn_end, shade)
        height = np.where(strips, 0.0001 * weave, height)
        lining = (lining | strips) if token == 'pelvis' else (lining & ~strips)
        rivet, canvas, reflect, pad, stud = rivet & ~strips, canvas & ~strips, reflect & ~strips, pad & ~strips, stud & ~strips
    shade = np.where(rivet, np.where(texture.grain(points, 0.002, seed=80) > 0.5, 200, 176), shade)
    if token == 'pelvis' and cut.get('chain'):
        shade = np.where(linked & ~strips, chain_shade, shade)
    layer = np.where(rivet, export.LAYERS['metal1'], np.where(canvas, export.LAYERS['leather1'], np.where(lining, export.LAYERS['cloth1'], export.LAYERS['cloth2'])))
    layer = np.where(reflect, export.LAYERS[TRIM_LEG['pelvis' if token == 'pelvis' else 'leg']], np.where(pad, export.LAYERS['leather2'], layer))
    layer = np.where(seen_through & ~pad & ~reflect & ~lining & ~(roles == ROLES.index('rag')), export.LAYERS['skin'], layer)
    layer = np.where(stud, export.LAYERS['metal1'], layer)
    return np.clip(np.round(shade), texture.SHADES[0], texture.SHADES[1]).astype(int), layer, height


def paint_shoe(token, points, roles, normals, marks, legs, wear=0.5, opened=None):
    """(shade, layer, height) per texel of a shoe: pebbled leather (the first leather), the rubber sole with its tread
    and a stitched welt (the second), a toe cap, the heel counter, the padded tongue (the second cloth) under criss-crossed laces (the first cloth) through metal eyelets (the first metal), scuffs at the toe."""
    from . import boot
    leg = legs[token[-1]]
    ground, ankle = leg['ground'], leg['ankle']
    derby = (marks.get('feet') or {}).get('kind') == 'derby shoes'  # a smooth leather shoe on a thin leather sole, five eyelets
    sneaker = (marks.get('feet') or {}).get('kind') == 'sneakers'  # a canvas trainer on a thick pale rubber sole with a toe cap
    slab = leg.get('slab') or boot.SLAB
    shade = np.full(len(points), float(DERBY_SHADE if derby else SNEAKER_SHADE[0] if sneaker else SHOE_SHADE))
    height = (0.00003 if derby else 0.00009) * texture.grain(points, 0.0011, seed=81)
    shade += (6 if derby else 10) * (texture.grain(points, 0.006, seed=83) - 0.5)
    if sneaker:  # its canvas's weave
        height += 0.00010 * np.sin(2 * np.pi * points[:, 0] / 0.0016) * np.sin(2 * np.pi * points[:, 2] / 0.0016)
    layer = np.full(len(points), export.LAYERS['leather1'])
    # drawn in the Human male's measures: the boot's lengths over its last's `size`, its heights over its `rise`
    up = (points[:, 2] - ground) / leg['rise']
    along = (points[:, 1] - ankle[1]) / leg['size']  # forward from the ankle
    across = (points[:, 0] - ankle[0]) * leg['out'] / leg['size']  # out from the foot's middle
    rubber = roles == ROLES.index('sole')
    layer = np.where(rubber, export.LAYERS['leather2'], layer)
    shade = np.where(rubber, (SNEAKER_SHADE[1] if sneaker else SOLE_SHADE) + 8 * (texture.grain(points, 0.004, seed=85) - 0.5), shade)
    # the sole: a lug tread underneath, a groove round its edge, the welt's top stitched round the boot
    under = rubber & (normals[:, 2] < -0.5)
    lugs = under & ((np.sin(along * 2 * np.pi / 0.014) > 0.2) | (np.abs(np.sin(across * 2 * np.pi / 0.020)) > 0.85)) & (not derby) & (not sneaker)
    shade -= 22 * lugs
    height -= 0.0010 * lugs
    edge = rubber & (np.abs(normals[:, 2]) < 0.5)
    shade -= SEAM_LINE * edge * _band(up - 0.45 * slab, 0.0007)
    welt = rubber & (normals[:, 2] > 0.5)
    shade += 14 * welt
    shade -= STITCHED * welt * _stitches(np.full(len(points), 0.0), along + across)
    shade -= SEAM_LINE * ~rubber * _band(up - slab, 0.0006)
    shade -= STITCHED * ~rubber * _stitches(up - slab - 0.004, along + across)
    toe = along.max() if len(along) else 0.0
    upper = ~rubber
    # the toe cap's seam, round the front of the foot
    cap = np.hypot(across * 1.3, along - (toe - 0.11)) - 0.06
    shade -= SEAM_LINE * upper * (along > toe - 0.12) * _band(cap, 0.0005)
    shade -= STITCHED * upper * (along > toe - 0.12) * _stitches(cap + 0.004, along + up)
    # the heel counter behind
    heel = (along < -0.01) & (up < 0.07 - 0.25 * np.clip(-along - 0.01, 0, 0.1))
    shade -= SEAM_LINE * upper * _band(up - (0.07 - 0.25 * np.clip(-along - 0.01, 0, 0.1)), 0.0005) * (along < -0.01)
    shade -= 6 * upper * heel
    # the tongue and the laces over the instep, through metal eyelets either side
    laced = (5, 0.040, 0.013, 0.110, 0.030) if derby else (7, 0.034, 0.014, 0.135, 0.035)  # eyelets a side, the first's place
    # along the foot and their spacing, where the instep's lacing ends and the least height it is drawn at
    instep = upper & (normals[:, 2] > 0.25) & (along > 0.0) & (along < laced[3]) & (up > laced[4])  # run forward of the trouser hem (2026-12-05)
    shade = np.where(instep & (np.abs(across) < 0.016), shade - 18, shade)
    for k in range(laced[0]):
        at = laced[1] + k * laced[2]
        for sign in (-1.0, 1.0):
            r = np.hypot(across - sign * 0.017, along - at)
            eyelet = instep & (r < 0.0026)
            layer = np.where(eyelet, export.LAYERS['metal1'], layer)
            shade = np.where(eyelet, np.where(r < 0.0012, 60, 190), shade)
            height += 0.0006 * eyelet
    lace_band = instep & (np.abs(across) < 0.017) & (along > laced[1] - 0.004) & (along < laced[1] + (laced[0] - 1) * laced[2] + 0.004)
    cross = np.minimum(np.abs(np.mod(along - across * 0.82, 0.014) - 0.007), np.abs(np.mod(along + across * 0.82, 0.014) - 0.007))
    lace = lace_band & (cross < 0.0017)
    tongue = instep & (np.abs(across) < 0.016) & ~lace
    layer = np.where(tongue, export.LAYERS['cloth2'], layer)
    shade = np.where(tongue, 95 + 8 * (texture.grain(points, 0.0015, seed=88) - 0.5), shade)
    layer = np.where(lace, export.LAYERS['cloth1'], layer)
    shade = np.where(lace, 150 + 30 * (cross < 0.0008), shade)
    height += 0.0010 * lace * (1 - cross / 0.0017)
    if sneaker:  # a rubber cap over the toes, in the sole's channel, and two slanted stripes on each side in the laces'
        capped = upper & (cap > 0.004) & (along > toe - 0.12) & ~instep
        layer = np.where(capped, export.LAYERS['leather2'], layer)
        shade = np.where(capped, SNEAKER_SHADE[1] - 6 + 6 * (texture.grain(points, 0.004, seed=91) - 0.5), shade)
        height += 0.0007 * capped
        slant = along - 0.55 * up
        side = upper & ~capped & ~instep & (np.abs(across) > 0.018) & (up > slab + 0.006) & (up < 0.062) & (along > 0.0)
        bars = side & ((np.abs(slant - 0.030) < 0.0055) | (np.abs(slant - 0.050) < 0.0055))
        layer = np.where(bars, export.LAYERS['cloth1'], layer)
        shade = np.where(bars, 160.0, shade)
        height += 0.0004 * bars
    # the creases where the foot bends, and scuffs at the toe
    flex = upper & (np.abs(along - (toe - 0.075)) < 0.02) & (normals[:, 2] > 0.2)
    wave = 0.5 + 0.5 * np.sin((along + 0.3 * across) * 2 * np.pi / 0.008)
    height += 0.0005 * flex * wave ** 2
    shade -= 14 * flex * wave ** 2
    shade += wear * 22 * upper * (along > toe - 0.04) * (texture.grain(points, 0.004, seed=87) > 0.6)
    if opened is not None:
        shade *= 1.0 - AO_DARK * (1.0 - np.clip(opened, 0.0, 1.0))
    shade += wear * 14 * (texture.grain(points, 0.02, seed=89) - 0.5)
    shade += wear * WEATHER * (0.7 * weathered(points, normals, 221, fade=8.0) + dusted(points, ground, 223, reach=0.12, strength=34.0))
    scuffs = upper & (_smooth(0.70, 0.76, texture.grain(points * np.array([1.0, 1.0, 3.0]), 0.006, seed=225)) > 0)
    shade += wear * WEATHER * 16 * scuffs * (along > toe - 0.07)
    return np.clip(np.round(shade), texture.SHADES[0], texture.SHADES[1]).astype(int), layer, height


# --- Writing and gating one body's garment ---

def collapsed(vertices, faces, places=6):
    """Which faces have two corners at one point as a model writes them (`places` decimals, `export.model_text`): the
    game's compiler drops such a face. Seen on the female boots and chests, where the shaping drew two points of a
    sliver together (2026-12-06)."""
    printed = np.round(np.asarray(vertices, float), places)[np.asarray(faces)]
    same = lambda a, b: np.all(printed[:, a] == printed[:, b], axis=1)
    return same(0, 1) | same(1, 2) | same(2, 0)


def write_part(ascii_dir, resources, body, token, number, laid, bones):
    """Write one part: its ASCII model and tint texture into `ascii_dir`, its tint texture, normal map, roughness map
    and material file into `resources`. Returns the model's name."""
    name = registry.model_name(body, token, number)
    bone = np.asarray(bones[seams.BONES[token]], float)
    require(np.linalg.det(bone[:3, :3]) > 0, name + ': a mirrored bone would turn the part inside out')
    local = export.to_bone(laid['v'], bone)
    faces = laid['f'][~collapsed(local, laid['f'])]  # the compiler drops them, and refuses a model that lost faces
    text = export.model_text(name, local, faces, laid['uv'], export.to_bone(laid['n'], bone, direction=True))
    (Path(ascii_dir) / (name + '.mdl')).write_text(text, encoding='cp1252', newline='\n')
    (Path(ascii_dir) / (name + '.plt')).write_bytes(export.tint(*laid['tint']))
    shutil.copyfile(Path(ascii_dir) / (name + '.plt'), Path(resources) / (name + '.plt'))
    write_relief(resources, name, laid['relief'], rough=laid['rough'])
    if laid.get('glow') is not None:  # an illumination map, bound as the material's sixth texture: the game adds it to the lit part
        lit = np.asarray(laid['glow'], float)
        while len(lit) > RELIEF_SIDE:
            lit = lit.reshape(len(lit) // 2, 2, lit.shape[1] // 2, 2, 3).mean(axis=(1, 3))
        require(len(name) < 16, name + ': no room in a resref for its illumination map')
        (Path(resources) / (name + 'i.tga')).write_bytes(texture.tga(lit))
        material = Path(resources) / (name + '.mtr')
        material.write_text(material.read_text(encoding='ascii') + f'texture5 {name}i\n', encoding='ascii', newline='\n')
    return name


ADDED_ROLES = ('dome', 'cap', 'collar', 'hem', 'hood', 'tie', 'pad', 'rag')  # what the seam gate reads as added to a part, not its own surface
HELD = (0.003, 0.03, 24)  # metres past the gate's line an end is held, the band about the plane it is moved over, rounds:
# a glove's cuff short of the wrist's overlap in some directions is read at its closed end's depth there (`bake._past`'s
# pole), so each round lengthens it little; in 8 the left glove still fell 3 mm short on pmg0, pmg2 and pmo2 (2026-12-08)


def worn_parts(parts):
    """The parts as the seam gate (`bake.ends`) reads them: what was added to each (`ADDED_ROLES`) flagged, the
    body's skin beside a sleeve, and a knee's hard shell as the gate's pad over a joint, which is no end of its part."""
    return {token: {'v': part['v'], 'f': part['f'], 'added': np.isin(part['role'], [ROLES.index(r) for r in ADDED_ROLES]),
                    **({'skin': part['role'] == ROLES.index('skin')} if 'skin_uv' in part else {}),
                    # a knee shell, and a rag hung off the cloth (`rag_strips`): the gate's pad, which is no end of its part
                    **({'pad': np.isin(part['role'], [ROLES.index('pad'), ROLES.index('rag')])} if np.isin(part['role'], [ROLES.index('pad'), ROLES.index('rag')]).any() else {})}
            for token, part in parts.items()}


YOKED = ('dress shirt', 'uniform shirt', 'tee', 'hoodie')  # the kinds whose sleeves are set in and whose shoulders run out over them (`yoked`): every kind but the work
# shirt, whose published builds keep their shoulders (`docs/tailorkit/coat-baseline-v1.json`). Left to the dress shirt alone, the kinds added after it had the
# puffed sleeve heads it was made to end (client, Human female, 2026-12-22)
SLIM = {'dress shirt': {'g': (0.215, 20, 0.03)}}  # (`sleeves_slimmed`) by the shirt's kind and the body's race letter: of the upper arm's length, the mean radius a sleeve
# is cut to at the most (a Human male's upper arm is 0.21 of its length round the shoulder, a Troll male's 0.26, bare);
# rings the sleeve is read in from its shoulder joint to its hem; of the arm's length either side of a ring it is read
# over. The Trolls alone (user, 2026-12-17: "some of the chests and upper arms look like balloons. is that the troll?",
# then "Slim the Troll first"): the other bodies' sleeves stay as they were approved, and so do the other kinds of shirt
# on a Troll (the street vendor's and the bartender's work shirts are published as built, and their puffer jackets
# are sized over them): a kind is given the cut when its look on the Trolls is reviewed.


def sleeves_slimmed(parts, bones, body, kind, slim=None):
    """Each upper-arm part of `parts` cut slimmer than the arm it stands for, in place, where a shirt of `kind` has such
    a cut on the body's race (`SLIM`): a Troll's upper arm is a barrel 27 cm across from shoulder to mid arm, and cloth held 1.5 cm off it
    all round read as a balloon. The sleeve is cut as a tube: no ring of it, from the shoulder joint to its hem, is
    wider than `slim[0]` of the arm's length, each wider one drawn in about its own middle; where the arm itself is
    narrower, toward the hem, the sleeve lies on it as before, and its hem keeps its place. The sleeve's head in the
    chest goes with its top ring. (Drawn in to a straight taper from its top to its hem, a female Troll's sleeve was
    pinched to 0.6 of her arm under a shoulder left standing as a ball: her arm is narrow at the joint and widens
    below it.) A sleeve replaces the body's upper arm, so nothing shows through one cut inside it. Returns the least
    share of its girth each sleeve kept, by side (nothing for a body with no such cut)."""
    slim = SLIM.get(kind, {}).get(body[2:3]) if slim is None else slim
    kept = {}
    if slim is None:
        return kept
    cloth, bare = [ROLES.index(name) for name in ('shell', 'cuff', 'hem')], ROLES.index('skin')
    for side in 'lr':
        part = parts.get('bicep' + side)
        if part is None or side + 'bicep_g' not in bones or side + 'forearm_g' not in bones:
            continue
        top, elbow = (np.asarray(bones[side + name], float)[:3, 3] for name in ('bicep_g', 'forearm_g'))
        length = float(np.linalg.norm(elbow - top))
        axis = (elbow - top) / length
        vertices = np.asarray(part['v'], float)
        along = (vertices - top) @ axis
        flat = (vertices - top) - np.outer(along, axis)
        along = along / length
        seen = np.unique(np.asarray(part['f'])[np.isin(part['role'], cloth)])
        if not len(seen):
            continue
        hem = float(along[seen].max())
        # read with what closes it in the chest's shade: the cloth that is seen does not go all the way round the top
        worn = np.unique(np.asarray(part['f'])[np.asarray(part['role']) != bare])
        at = np.linspace(0.0, hem, slim[1] + 1)
        middle, girth = np.zeros((len(at), 3)), np.zeros(len(at))
        for index, place in enumerate(at):
            ring = worn[(np.abs(along[worn] - place) < slim[2]) & (along[worn] >= 0.0)]  # not its head: closing in, it read the top thin
            if len(ring) < 3:  # a gap in the sleeve's rows: read from its nearest points
                ring = worn[np.argsort(np.abs(along[worn] - place))[:8]]
            middle[index] = flat[ring].mean(axis=0)
            girth[index] = np.linalg.norm(flat[ring] - middle[index], axis=1).mean()
        share = np.minimum(1.0, slim[0] * length / np.maximum(girth, 1e-9))
        share[-1] = 1.0  # the hem as it lies on the arm
        mine = np.where(along <= hem, np.interp(np.clip(along, 0.0, hem), at, share), 1.0)
        centre = np.stack([np.interp(np.clip(along, 0.0, hem), at, middle[:, k]) for k in range(3)], axis=1)
        part['v'] = np.where((along <= hem)[:, None], top + np.outer(along * length, axis) + centre + mine[:, None] * (flat - centre), vertices)
        kept[side] = round(float(share.min()), 3)
    return kept


BELTED = (0.002, 0.10, 0.004, 0.012, 72)  # a tucked shirt over a dress belt (`belted`): metres its turn-under line lies over
# the belt's top, over the line the shirt it is drawn up from, its hidden dome lies inside the trousers, and under the line
# it turns in within; and the directions round the waist the line is read in
UNDERCUT = (0.004, 0.012)  # metres over the waist's joint from where such a shirt rounds in to its belt, as far in as down, and what it keeps off the trousers


TAIL = (0.03, 0.03, 0.4, np.radians(9))  # metres such a shirt's hidden end hangs down inside its trousers, as a shirt's tail, before it
# closes; over which it then does; how much farther in it lies per metre down; and how far it may turn in them. Longer and
# straighter (0.05, 0.03, 0.3, not turned) it came out through the belt at the hip of every Large female standing and walking (client, 2026-12-22)
TUCKED_ROUND = 0.19  # metres out the trousers stand at the belt that `TAIL` and `LET_IN` are given for, the Large Human male's:
# an edge farther out rises by as much more in the same bend, so both grow with a wider waist (the Troll's, by 1.6)
TAIL_DEEP = 0.04  # metres under its line such a shirt's hidden end runs at the least: what the far edge of a waist `TUCKED_ROUND`
# out rises when the chest leans as the belt's gate reads it (`waist.LEAN`), and grown as `TAIL` with a wider one. At 0.03
# the Fit Dwarf male still bared 1.6 mm on the average all round; at 0.06 the Fit Human male's tail came 1.6 mm through his belt, of the 2 allowed


def taut(radius):
    """How far out a band drawn tight lies round something that stands `radius` out in evenly spaced directions: along its
    convex outline, bridging every hollow. Averaging the radii of neighbouring directions instead stood a band off the
    back, where they change fastest: the bartender's by 3.4 to 3.6 cm on the Large Orc male, against 1.4 at his sides."""
    radius = np.asarray(radius, float)
    turns = np.arange(len(radius)) * 2 * np.pi / len(radius)
    ways = np.column_stack([np.sin(turns), np.cos(turns)])
    planes = scipy.spatial.ConvexHull(radius[:, None] * ways).equations  # planes[:, :2] @ x + planes[:, 2] <= 0 inside
    along = ways @ planes[:, :2].T
    return np.where(along > 1e-9, -planes[:, 2] / np.where(along > 1e-9, along, 1.0), np.inf).min(axis=1)


def _around_axis(point, normal, ring, centre, ways):
    """How far from the vertical line through `centre`, along each level way of `ways`, a joint's envelope `ring` (radii about
    its axis, `seams.frame`) lies."""
    u, w = seams.frame(normal)
    fine = np.arange(360) * np.pi / 180
    rim = point + seams.around(ring, fine)[:, None] * (np.cos(fine)[:, None] * u + np.sin(fine)[:, None] * w)
    rel = rim[:, :2] - centre[:2]
    turned = np.arctan2(rel[:, 0], rel[:, 1]) % (2 * np.pi)
    order = np.argsort(turned)
    return np.interp(np.arctan2(ways[:, 0], ways[:, 1]) % (2 * np.pi), turned[order], np.hypot(*rel[order].T), period=2 * np.pi)


def _profile(surface, centre, heights, columns):
    """How far `surface` (vertices, faces) stands from the vertical line through `centre`, as a function of (angles, heights):
    read on a grid of `columns` directions at `heights` (rising), between the grid's lines straight. A ray that slips
    between two faces, or meets nothing, is filled from the readings beside it in its row, so no single one makes a spike."""
    turns = (np.arange(columns) + 0.5) * 2 * np.pi / columns
    ways = np.stack([np.sin(turns), np.cos(turns), np.zeros(columns)], axis=1)
    grid = np.empty((len(heights), columns))
    for row, height in enumerate(heights):
        found = _round(np.tile([centre[0], centre[1], height], (columns, 1)), centre, ways, surface)
        beside = np.nanmedian(np.where(found > 0, found, np.nan)[(np.arange(columns)[:, None] + np.arange(-3, 4)) % columns], axis=1)
        good = np.isfinite(found) & (found > 0.7 * beside)
        require(good.sum() >= columns // 2, 'The shirt does not go round the waist')
        grid[row] = np.interp(turns, turns[good], found[good], period=2 * np.pi)

    def read(angles, at):
        x, y = (angles / (2 * np.pi) * columns - 0.5) % columns, np.interp(at, heights, np.arange(len(heights)))
        c, r = np.floor(x).astype(int) % columns, np.minimum(np.floor(y).astype(int), len(heights) - 2)
        fc, fr = x - np.floor(x), y - r
        level = lambda k: (1 - fc) * grid[k, c] + fc * grid[k, (c + 1) % columns]
        return (1 - fr) * level(r) + fr * level(r + 1)
    return read


def belted(chest, trousers, bones, belt_top, ring, belted=BELTED):
    """`chest` (a tucked shirt's, changed in place) with the line it turns under at brought up to a dress belt's top edge, at
    the height `belt_top`, wherever it hangs lower: the most it was drawn up, in metres. The line is the body's own, where
    its chest runs into its pelvis, and dips 2 to 5 cm under the waist's joint in front, over the belt's whole front and
    its buckle (every Large body and the Fit females, 2026-12-22). The cloth is drawn up along the surface it lies in,
    evenly over `belted[1]` above the line, so the belly stands as it stood, and its last centimetre rounds in to the belt
    (`UNDERCUT`), no farther than the waist's envelope `ring` (`seams.envelope`) lets it. Drawn straight up, the belly's underside stood where the contract reads the waist, too far in, and held
    out to it again flared in a ledge over the belt. What is hidden under the line turns in at once behind the belt, inside the `trousers` ((vertices, faces)), and its deepest point stays or runs deeper
    (`TAIL_DEEP`), so the shirt still runs as far into them as the contract asks."""
    over, ease, behind, turn, columns = belted
    v, f, role = np.array(chest['v'], float), np.asarray(chest['f'], int), np.asarray(chest['role'])
    place = mesh_ops.weld_ids(v, split.WELD)
    waist = np.asarray(seams.plane(bones, 'waist')[0], float)
    centre = np.asarray(bones['belt_g'], float)[:3, 3]
    shell, dome = (np.unique(place[f[role == ROLES.index(name)]]) for name in ('shell', 'dome'))
    count = int(place.max()) + 1
    first = np.zeros(count, int)
    first[place[::-1]] = np.arange(len(place))[::-1]
    at = v[first]
    line = np.intersect1d(shell, dome)
    line = line[np.abs(at[line][:, 2] - waist[2]) < 0.10]  # the waist's, not a shoulder's
    require(len(line) >= 8, 'The shirt turns under at no line round the waist')
    angle = lambda p: np.arctan2(p[:, 0] - centre[0], p[:, 1] - centre[1]) % (2 * np.pi)
    order = line[np.argsort(angle(at[line]))]
    turns = np.arange(columns) * 2 * np.pi / columns
    hem = np.interp(turns, angle(at[order]), at[order][:, 2], period=2 * np.pi)
    # where the line doubles back in a fold its lowest point counts: read between the fold's two ends, that point stayed
    # hanging in front of the belt (the Large Dwarf male's right hip, 2026-12-22)
    apart = np.abs((turns[:, None] - angle(at[order]) + np.pi) % (2 * np.pi) - np.pi)
    hem = np.minimum(hem, np.where(apart < 2 * np.pi / columns, at[order][:, 2], np.inf).min(axis=1))
    lift = np.maximum(belt_top + over - hem, 0.0)
    if lift.max() <= 0:
        return 0.0
    read = lambda values, a: np.interp(a, turns, values, period=2 * np.pi)
    a, z = angle(at), at[:, 2].copy()
    here, up = read(hem, a), read(lift, a)
    below = np.isin(np.arange(count), dome) & ~np.isin(np.arange(count), line) & (z < waist[2] + 0.02) & (np.hypot(*(at - centre)[:, :2].T) < 0.6)
    cloth = np.isin(np.arange(count), shell) & ~below
    share = np.clip((here + ease - z) / ease, 0.0, 1.0)
    moved = at.copy()
    raised = up * share * share * (3 - 2 * share)
    # and no cloth at the waist ends under the belt's top edge
    raised = np.where(cloth & (up > 1e-6) & (np.abs(z - waist[2]) < 0.10), np.maximum(raised, belt_top + over - z), raised)
    ways = _unit(np.stack([at[:, 0] - centre[0], at[:, 1] - centre[1], np.zeros(count)], axis=1))
    ids = np.flatnonzero(cloth & (raised > 1e-6))
    # the trousers behind and under the belt, off a grid: a single ray that slipped between two of their faces met the far
    # side, and threw the point it was read for across the waist
    wall = _profile(trousers, centre, np.arange(belt_top - 0.16, belt_top + 0.004, 0.01), columns)
    # read down to a little over the line: under it, in a direction beside the lowest, there is no cloth to read
    lowest = float(hem.max()) + 0.002
    stands = _profile((v, f[role == ROLES.index('shell')]), centre, np.arange(lowest, belt_top + ease + 0.02, 0.005), columns)
    radius = np.hypot(at[ids, 0] - centre[0], at[ids, 1] - centre[1])
    # each point on the surface at its new height, with the fold it had; one from under what was read has none to keep
    fold = (radius - stands(a[ids], z[ids])) * np.clip((z[ids] - lowest) / 0.02, 0.0, 1.0)
    radius = np.maximum(radius, stands(a[ids], z[ids] + raised[ids]) + fold)
    down = np.clip(waist[2] + UNDERCUT[0] - z[ids] - raised[ids], 0.0, None)
    within = wall(a[ids], np.full(len(ids), belt_top)) + UNDERCUT[1]
    point, normal = seams.plane(bones, 'waist')
    asked = _around_axis(point, seams.unit(normal), ring, centre, ways[ids]) + 2 * MARGIN
    within = np.maximum(within, asked)
    radius -= np.minimum(down, np.clip(radius - within, 0.0, None))
    # and out to the envelope where the shirt itself fell short of it, eased over 4 cm: held out to it after, it stood in a point
    t = np.clip((waist[2] + 0.045 - z[ids] - raised[ids]) / 0.04, 0.0, 1.0)
    radius += np.clip(asked - radius, 0.0, None) * t * t * (3 - 2 * t)
    moved[ids] = np.column_stack([centre[:2] + radius[:, None] * ways[ids, :2], z[ids] + raised[ids]])
    deep = np.maximum(here - z, 0.0)
    pole = float(deep[below].max()) if below.any() else 0.0
    # the hidden part: its first `turn`, and every point a face joins to the line, drawn level with the line (a face from
    # the line to a point farther down passed in front of the belt), the rest stretched between there and its deepest point
    rest = np.clip((deep - turn) / max(pole - turn, 1e-6), 0.0, 1.0)
    hidden = place[f[role == ROLES.index('dome')]]
    rest[np.unique(hidden[np.isin(hidden, line).any(axis=1)])] = 0.0
    moved[below, 2] = np.minimum(here + up - 0.001 - rest * (up + pole - 0.001), here + up - 0.001)[below]
    ids = np.flatnonzero(below)
    inside = wall(a[ids], np.minimum(moved[ids, 2], belt_top)) - behind
    radius = np.hypot(moved[ids, 0] - centre[0], moved[ids, 1] - centre[1])
    kept = np.minimum(radius, inside)
    moved[ids, :2] = centre[:2] + kept[:, None] * ways[ids, :2]
    # only as far as the line over it was drawn up: behind, where it was not, the trousers would show over the belt
    moved[ids] = at[ids] + np.clip(up[ids] / BELTED[0], 0.0, 1.0)[:, None] * (moved[ids] - at[ids])
    # and it hangs straight a while before it closes: closing at once, as the body does, it left the trousers to be seen
    # over the belt wherever the chest turned or bent against the hips (the client, 2026-12-22)
    size = max(1.0, float(wall(turns, np.full(columns, belt_top)).max()) / TUCKED_ROUND)
    # and it runs `TAIL_DEEP` under its line at the least. The contract asks a Fit body's shirt only 16 to 23 mm into its
    # trousers, so its tail hung that far and no farther, and a bend that lifts the far side of a wide waist 4 cm bared the
    # trousers under it: 20 mm of them over the Fit Dwarf male's belt there, 4.0 mm on the average all round (2026-12-23)
    hung = (here + up)[ids] - moved[ids, 2]
    deepest = float(hung.max()) if len(ids) else 0.0
    if 0.0 < deepest < TAIL_DEEP * size:
        moved[ids, 2] -= np.maximum(hung, 0.0) * (TAIL_DEEP * size / deepest - 1.0)
    hung = (here + up)[ids] - moved[ids, 2]
    # inside the trousers where they are narrowest within the turn: no waist is round, and turned, its wide side came out
    # through the belt at the hip
    ways_round = np.linspace(-TAIL[3], TAIL[3], 7)
    room = np.min([wall((a[ids] + turned) % (2 * np.pi), np.minimum(moved[ids, 2], belt_top)) for turned in ways_round], axis=0)
    inside = room - behind - TAIL[2] * np.maximum(hung, 0.0)
    radius = np.hypot(moved[ids, 0] - centre[0], moved[ids, 1] - centre[1])
    t = np.clip((TAIL[0] + TAIL[1] - hung / size) / TAIL[1], 0.0, 1.0) * (hung > 0)
    moved[ids, :2] += (t * t * (3 - 2 * t) * (inside - radius))[:, None] * ways[ids, :2]
    mine = np.isin(np.arange(len(v)), f[np.isin(role, [ROLES.index('shell'), ROLES.index('dome')])])
    v[mine] = (v + (moved - at)[place])[mine]
    chest['v'] = laid_open(v, f, role == ROLES.index('shell'), centre, waist)
    return round(float(lift.max()), 4)


BELLIED = ('pmg0',)  # Fit bodies whose belly hangs over the belt as every Large body's may (user, 2026-12-24)
ROUNDED = (0.015, 2.0, 0.001)  # a Fit body's tucked shirt over its dress belt (`rounded_in`): metres over the waist's joint from
# where it curves in, how late in that run it does (the power), and how far inside the strap's back it reaches
# the belt; the first grows with a wider waist as `TAIL` does (`TUCKED_ROUND`)


def buckle_shows(body):
    """Whether a `body`'s tucked shirt leaves its belt's buckle clear; the others' bellies hang over the belt (`BELLIED`)."""
    return body.endswith('0') and body not in BELLIED


def rounded_in(chest, trousers, bones, belt_top, rounded=ROUNDED):
    """`chest` (a shirt drawn up to its dress belt, `belted`, changed in place) curved in over the belt all round, so it
    comes out from behind the strap and not in front of it: how far in it went, in metres at the most. `belted` holds the
    cloth out to the waist's envelope down to the belt; on a Fit body, whose shirt had curved in there of itself, that
    stood it 3 to 14 mm in front of the buckle's top, and leaning at ease it hung over half the buckle, torn through by its corner (the Fit
    Human and Dwarf males, client, 2026-12-24). The contract reads the shirt 5 mm over the joint, near where the curve
    starts; what little it takes there is held out again after. Not on a Large body: its belly may hang over (user, 2026-12-22)."""
    over, late, behind = rounded
    v, f, role = np.array(chest['v'], float), np.asarray(chest['f'], int), np.asarray(chest['role'])
    centre = np.asarray(bones['belt_g'], float)[:3, 3]
    heights = np.linspace(belt_top - STRAP[0], belt_top, 5)
    wall = _profile(trousers, centre, heights, 72)
    round_it = np.arange(72) * 2 * np.pi / 72
    size = max(1.0, float(wall(round_it, np.full(72, belt_top)).max()) / TUCKED_ROUND)
    start = float(seams.plane(bones, 'waist')[0][2]) + over * size
    rel = v[:, :2] - centre[:2]
    radius, turn = np.hypot(*rel.T), np.arctan2(rel[:, 0], rel[:, 1]) % (2 * np.pi)
    strap = np.max([wall(turn, np.full(len(v), z)) for z in heights], axis=0) + STRAP_OFF - behind  # as the belt is laid round them (`utility.made`)
    cloth = np.zeros(len(v), bool)
    cloth[f[role == ROLES.index('shell')]] = True
    cloth = np.isin(mesh_ops.weld_ids(v, split.WELD), mesh_ops.weld_ids(v, split.WELD)[cloth])  # every copy of each point
    cloth &= (v[:, 2] > belt_top) & (v[:, 2] < start)
    share = np.clip((start - v[:, 2]) / (start - belt_top - BELTED[0]), 0.0, 1.0) ** late
    drawn = np.where(cloth, np.maximum(radius - strap, 0.0) * share, 0.0)
    v[:, :2] -= rel * (drawn / np.maximum(radius, 1e-9))[:, None]
    chest['v'] = v
    return round(float(drawn.max()), 4)


def laid_open(v, f, cloth, centre, waist, rounds=30):
    """`v` with the creases over the belt that fold so far a face of the `cloth` (flags of faces) looks inward laid open:
    the game does not draw such a face, and the trousers would show through it (0.0007 m2 of them on the Large Troll male,
    2026-12-22; the dark spot on his back was a hole beside them, `torn`). Only those faces' points move, each toward the middle of its neighbours, and none at the line itself."""
    from . import waist as gate
    place = mesh_ops.weld_ids(v, split.WELD)
    first = np.zeros(int(place.max()) + 1, int)
    first[place[::-1]] = np.arange(len(place))[::-1]
    at, own = v[first].copy(), place[f]
    was = at.copy()
    edges = np.unique(np.sort(own[cloth][:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1), axis=0)
    held = np.isin(np.arange(len(at)), own[~cloth]) | (at[:, 2] < waist[2] + gate.OPEN[0])
    for _ in range(rounds):
        bad = gate.overturned(at[place], f, cloth, centre, waist)[0]
        ids = np.unique(own[bad])
        ids = ids[~held[ids]]
        if not len(ids):
            break
        total, count = np.zeros_like(at), np.zeros(len(at))
        for a, b in (edges.T, edges.T[::-1]):
            np.add.at(total, a, at[b])
            np.add.at(count, a, 1)
        at[ids] += 0.5 * (total[ids] / count[ids][:, None] - at[ids])
    return v + (at - was)[place]


LET_IN = (0.010, 0.030, 0.8, 72)  # trousers over their dress belt (`let_in`): metres under the belt's top edge they start
# in from, how far in they are at it, how much further per metre over it, and the directions round the waist they are read in


def let_in(trousers, bones, belt_top, let=LET_IN):
    """`trousers` (the pelvis part, changed in place) drawn in from behind their belt's top edge, at the height `belt_top`,
    on up: the most, in metres. They run on into the shirt, as the contract's overlap asks, and stood at their full width
    there, a few millimetres under it: with the chest turned or bent against the hips, standing at ease or walking, a dark
    strip of them came out over the belt where the shirt's edge rose (the client, 2026-12-22). Let in, they leave the
    shirt's own hidden end to be seen there, as the tail of a shirt tucked in is."""
    start, there, slope, columns = let
    v = np.array(trousers['v'], float)
    centre = np.asarray(bones['belt_g'], float)[:3, 3]
    own = (v, np.asarray(trousers['f'], int))
    wall = _profile(own, centre, np.array([belt_top - start - 0.005, belt_top - start]), columns)
    rel = v - centre
    radius = np.hypot(rel[:, 0], rel[:, 1])
    over = v[:, 2] - (belt_top - start)
    ids = np.flatnonzero((over > 0) & (radius > 1e-6))
    t = np.clip(over[ids] / start, 0.0, 1.0)
    most = wall(np.arctan2(rel[ids, 0], rel[ids, 1]) % (2 * np.pi), np.full(len(ids), belt_top - start))
    size = max(1.0, float(most.max()) / TUCKED_ROUND) if len(ids) else 1.0
    most = most - there * size * t * t * (3 - 2 * t) - slope * np.maximum(over[ids] - start, 0.0)
    kept = np.clip(np.minimum(radius[ids], most), np.minimum(0.02, radius[ids]), None)
    v[ids, :2] = centre[:2] + rel[ids, :2] * (kept / radius[ids])[:, None]
    trousers['v'] = v
    return round(float((radius[ids] - kept).max()), 4) if len(ids) else 0.0


def held_to_contract(parts, bones, body, contract, tier=None, joints=None):
    """`parts` with every end the seam gate measures (`bake.ends`) brought to it as the gate reads it: an over end's
    section `bake.INSIDE` short of its plane out to the envelope, an under end's at the plane in to it, by what it falls
    short in each direction and `HELD[0]` more, its points moved about the joint's axis over `HELD[1]` either side of the
    plane, and read again (`HELD[2]` rounds). The shaping before holds every point to the envelope; on a coarse body (a
    Troll's waist) the section between two points still dipped 0.5 cm inside it (2026-12-05). How far each end moved, in
    metres at the most, by part and joint. `joints`: only the ends at these."""
    tier = TIER if tier is None else tier
    moved = {}
    offsets = {t: contract['tierOffsets'][str(t)] for t in registry.TIERS}
    for _ in range(HELD[2]):
        changed = False
        worn = worn_parts(parts)
        for joint, spec in seams.JOINTS.items():
            if joints is not None and joint not in joints:
                continue
            for side in seams.sides(joint):
                letter, paired = ('l', None) if side == 'c' else (side, side)
                point, normal = seams.plane(bones, joint, letter)
                normal = seams.unit(normal)
                envelope = {t: np.array(seams.envelope(contract, joint, body, t, paired)) for t in registry.TIERS}
                ring = envelope[0] - offsets[0]
                here = seams.at(tier, joint)
                limit = bake.REACH * envelope[registry.TIERS[-1]].max()
                for role in ('under', 'over'):
                    token = split.token(spec[role], letter)
                    if token not in parts or (role == 'over' and joint in measure.TORSO_OPENINGS):
                        continue
                    if role == 'under' and skin_end(parts[token], point, normal):  # the body's own arm meets the body's own
                        continue  # upper arm there, as a bare body does: read without its skin, it fell 6 cm short and was
                        # drawn up through the upper arm (the forearm's top at the elbow, 2026-12-08)
                    vertices, faces, _ = bake._outfit(worn[token], own=role == 'over')
                    at = point - bake.INSIDE * normal if role == 'over' else point
                    widest, nearest = seams.standoff(seams.section(vertices, faces, at, normal), ring, limit=limit)
                    if role == 'under':  # as the gate reads it: the opening the part is cut on, not a boot's toe box past it
                        skin_of = worn[token].get('skin', np.zeros(len(part_faces := np.asarray(parts[token]['f'])), bool))
                        opened = shaping.opening(vertices, part_faces[~worn[token]['added'] & ~skin_of], mesh_ops.weld_ids(vertices, split.WELD), point, normal)
                        if opened is not None:
                            widest = np.minimum(widest, shaping._around(opened, np.arange(len(ring)) * 2 * np.pi / len(ring)) - ring)
                    # out (over) or in (under), per direction: what it falls short of the envelope by, and `HELD[0]` more
                    need = (offsets[here] - nearest + HELD[0]) if role == 'over' else -(widest - offsets[here] + HELD[0])
                    need = np.where(np.isnan(need), 0.0, need)
                    need = np.where(need > 0, need, 0.0) if role == 'over' else np.where(need < 0, need, 0.0)
                    if role == 'under' and reached(parts, worn, token, split.token(spec['over'], letter), joint, contract, body, here, point, normal, limit):
                        changed = True
                        key = f'{token} {joint} overlap'
                        moved[key] = round(max(moved.get(key, 0.0), parts[token].pop('reached')), 4)
                    if not need.any():
                        continue
                    part = parts[token]
                    mine = np.asarray(part['f'])[~worn[token]['added']]
                    v = np.array(part['v'], float)
                    place = mesh_ops.weld_ids(v, split.WELD)
                    own = np.flatnonzero(np.isin(place, place[mine]))  # every copy of a point: one that only the hidden
                    # closing had stayed behind, and the part tore open there, up to 3.3 cm (the legs, 2026-12-23)
                    u, w = seams.frame(normal)
                    rel = v[own] - point
                    height = rel @ normal
                    flat = np.stack([rel @ u, rel @ w], axis=1)
                    radius = np.linalg.norm(flat, axis=1)
                    delta = seams.around(need, np.arctan2(flat[:, 1], flat[:, 0]) % (2 * np.pi))
                    t = np.clip(1.0 - (np.abs(height) - PLATEAU) / HELD[1], 0.0, 1.0)
                    weight = t * t * (3 - 2 * t)
                    if role == 'over':  # and a point past that band of a face the section is read through: left where
                        # it was, a tall face's section hardly moved, and its points in the band were moved on round
                        # after round (a Troll's flank, its hem evened across 5 cm faces: 22 cm out and still 0.6 cm
                        # inside the envelope, pmg2, 2026-12-17). Read by place: of a point on a texture seam one copy
                        # was in such a face and the other not, and the shirt tore open between them, up to 2.6 cm (the
                        # dark spot on the Large Troll male's back, client, 2026-12-23)
                        side_of = ((v - at) @ normal)[mine] > 0
                        through = np.isin(place[own], place[mine[side_of.any(axis=1) & ~side_of.all(axis=1)]])
                        weight[through & (np.abs(height) > PLATEAU + HELD[1])] = 1.0
                    scale = np.where(radius > 1e-6, np.maximum(radius + weight * delta, 0.0) / np.maximum(radius, 1e-6), 1.0)
                    v[own] = point + height[:, None] * normal + (flat * scale[:, None]) @ np.stack([u, w])
                    part['v'] = v
                    key = f'{token} {joint}'
                    moved[key] = round(max(moved.get(key, 0.0), float(np.abs(need).max())), 4)
                    changed = True
        if not changed:
            break
    return moved


ISLAND = 12  # faces: fewer than this of one kind, cut off from the rest of their kind, are a hem line's stray patch
TIDY = (12, 0.5, 0.014)  # rounds a hem line is evened along itself, how much of its move the faces beside it follow, and
# metres the dome under it is drawn in from the line toward its own middle: the part under it then comes out at the line


TORN = 0.0005  # metres the copies of one point, on either side of a texture seam, may come apart


def torn(parts, places):
    """Per part whose surface came apart, how far in metres at the most: `places`, the parts' points by place when they were
    made (`mesh_ops.weld_ids`), against where the copies of each point are now. A step that moves one copy and not the
    other tears the part open along its texture seam, and what is under it shows (client, 2026-12-22 and 12-23)."""
    out = {}
    for token, place in places.items():
        v = np.asarray(parts[token]['v'], float)[:len(place)]
        low, high = np.full((int(place.max()) + 1, 3), np.inf), np.full((int(place.max()) + 1, 3), -np.inf)
        np.minimum.at(low, place, v)
        np.maximum.at(high, place, v)
        apart = float(np.linalg.norm(high - low, axis=1).max())
        if apart > TORN:
            out[token] = round(apart, 4)
    return out


OPENINGS = {'chest': 1}  # how many times a finished part stands open: a shirt round the neck, every other part nowhere
SHUT = 0.0002  # metres: points this close are one, read so
SLIT = 0.002  # metres an opening is across at the least
STOOD_ON = ('pad',)  # roles stood on a part, their rims sunk into its cloth: a knee pad's shell has no back, and that is no opening of the shin


def gaping(parts):
    """Per part that stands open more often than `OPENINGS` says, how far across in metres the widest opening too many is
    (the widest of all is taken for the neck's). `torn` reads what comes apart after the parts are made; a part torn while
    it is cut starts out open, its two sides already two places: the sleeves the old setting-in tore by up to 2.6 cm.
    Faces of the roles `STOOD_ON` are left out: the part under them is read as it stands without them (the Koshari's
    shins were refused for their knee pads' shells, 195 mm across, 2026-12-23)."""
    out = {}
    for token, part in parts.items():
        v, f = np.asarray(part['v'], float), np.asarray(part['f'], int)
        if 'role' in part:
            f = f[~np.isin(np.asarray(part['role']), [ROLES.index(role) for role in STOOD_ON])]
        near = scipy.spatial.cKDTree(v).query_pairs(SHUT, output_type='ndarray')
        joins = lambda pairs, n: scipy.sparse.csgraph.connected_components(scipy.sparse.coo_matrix((np.ones(len(pairs)), pairs.T), (n, n)), directed=False)[1]
        place = joins(near, len(v))
        edges, count = np.unique(np.sort(place[f][:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1), axis=0, return_counts=True)
        rim = edges[(count % 2 == 1) & (edges[:, 0] != edges[:, 1])]  # a face drawn into a line by `SHUT` still counts true
        if not len(rim):
            continue
        at = np.zeros((int(place.max()) + 1, 3))
        at[place] = v
        ids, rim = np.unique(rim, return_inverse=True)
        whole = joins(rim.reshape(-1, 2), len(ids))
        across = sorted((float(np.linalg.norm(np.ptp(at[ids[whole == k]], axis=0))) for k in range(whole.max() + 1)), reverse=True)
        more = [one for one in across[OPENINGS.get(token, 0):] if one > SLIT]
        if more:
            out[token] = round(more[0], 4)
    return out


UNDER = (0.03, 10, 0.15)  # metres past a joint's plane, inside the part over it, a cap's stray points are drawn toward; the
# halvings their way is found in; and how much further than found they go


def drawn_under(part, over, point, normal):
    """`part` (changed in place) with every point of its cap that lies outside the garment part `over` ((vertices,
    faces), a closed solid) drawn in under it: how many were. A cap is the under end's closing, hidden inside the part
    over it; the Human female's thighs' caps lay half outside her trousers' seat, facets of them showing along its hem
    (the office worker, 2026-12-16; under an apron they were never seen). Each stray point goes toward a point
    `UNDER[0]` past the joint's plane inside `over`, only as far as it takes to be inside."""
    v = np.array(part['v'], float)
    cap = np.unique(np.asarray(part['f'], int)[np.asarray(part['role']) == ROLES.index('cap')])
    if not len(cap):
        return 0
    # `wound`, not the plain winding number: a garment cut from a part with a lining has the lining too
    over_v, over_f = np.asarray(over[0], float), np.asarray(over[1], int)
    stray = cap[wound(v[cap], over_v, over_f) < 0.5]
    if not len(stray):
        return 0
    way = (np.asarray(point, float) - UNDER[0] * seams.unit(normal)) - v[stray]
    low, high = np.zeros(len(stray)), np.ones(len(stray))
    for _ in range(UNDER[1]):
        middle = (low + high) / 2
        inside = wound(v[stray] + middle[:, None] * way, over_v, over_f) > 0.5
        low, high = np.where(inside, low, middle), np.where(inside, middle, high)
    move = np.zeros_like(v)
    move[stray] = np.minimum(high + UNDER[2], 1.0)[:, None] * way
    place = mesh_ops.weld_ids(v, split.WELD)
    one = np.full(int(place.max()) + 1, -1)
    one[place[stray]] = stray
    copies = np.flatnonzero(one[place] >= 0)  # every copy of a point goes, or the leg stands open there (2026-12-23)
    v[copies] += move[one[place[copies]]]
    part['v'] = v
    return int(len(stray))


def one_line(welded, role):
    """`role` (per face) with a part's shell and domes told apart along one line each: a patch of fewer than `ISLAND`
    faces of the one kind that no edge joins to the rest of its kind is given to the other (the Human female's seat had
    patches of dome above her hips' line: drawn in, they were windows onto the thigh under them), and a face with two
    of its three neighbours of the other kind, a tooth of the line, likewise. `welded` is each face's corners' places."""
    role = np.array(role)
    shell, dome = ROLES.index('shell'), ROLES.index('dome')
    both = np.flatnonzero(np.isin(role, (shell, dome)))
    by_edge = {}
    for k in both:
        a, b, c = welded[k]
        for edge in ((a, b), (b, c), (c, a)):
            by_edge.setdefault((min(edge), max(edge)), []).append(k)
    pairs = np.array([faces for faces in by_edge.values() if len(faces) == 2], int).reshape(-1, 2)

    def patches(kind):  # (label per face, size per label) of the faces of `kind`, joined across shared edges
        label = np.arange(len(role))
        joined = pairs[(role[pairs] == kind).all(axis=1)]
        for _ in range(4096):
            was = label.copy()
            low = np.minimum(label[joined[:, 0]], label[joined[:, 1]])
            np.minimum.at(label, joined[:, 0], low)
            np.minimum.at(label, joined[:, 1], low)
            label = label[label]
            if (label == was).all():
                break
        return label, np.bincount(label, minlength=len(role))
    for _ in range(3):
        for kind, other in ((dome, shell), (shell, dome)):
            label, size = patches(kind)
            role[(role == kind) & (size[label] < ISLAND)] = other
        across = np.zeros(len(role), int)  # per face, its neighbours of the other kind
        differ = role[pairs[:, 0]] != role[pairs[:, 1]]
        np.add.at(across, pairs[differ, 0], 1)
        np.add.at(across, pairs[differ, 1], 1)
        teeth = np.isin(role, (shell, dome)) & (across >= 2)
        if not teeth.any():
            break
        role[teeth] = np.where(role[teeth] == shell, dome, shell)
    return role


def tidied(part, rounds=TIDY[0], follow=TIDY[1]):
    """`part` (changed in place) with each line where its shell turns under into a dome evened along itself: how far
    it moved, in metres at the most. An over end's cap is the body part's own, told from its shell face by face, so
    the line between them runs in teeth along the body's triangles (1.5 cm at the Human male's waist, more round his
    hips); under an apron and a belt that was never seen, and without them the shirt's hem and the trousers' seat
    ended in a torn edge (the office worker, 2026-12-16). The line's points are evened between their two neighbours
    along it, a point where lines meet kept, and the points one edge away follow by `follow`, so no face folds. Each
    dome's other points are then drawn in toward its middle by `TIDY[2]` (half their way at the most): the part under
    it passed through the dome's shallow rise in a second ragged line beside the first."""
    v = np.array(part['v'], float)
    f = np.asarray(part['f'], int)
    place = mesh_ops.weld_ids(v, split.WELD)
    part['role'] = role = one_line(place[f], np.array(part['role']))
    edges = lambda faces: {tuple(pair) for pair in np.sort(place[faces][:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1).tolist() if pair[0] != pair[1]}
    line = edges(f[role == ROLES.index('shell')]) & edges(f[role == ROLES.index('dome')])
    if not line:
        return 0.0
    beside = {}
    for a, b in line:
        beside.setdefault(a, []).append(b)
        beside.setdefault(b, []).append(a)
    count = int(place.max()) + 1
    first = np.zeros(count, int)
    first[place[::-1]] = np.arange(len(place))[::-1]
    at = v[first].copy()
    before = at.copy()
    ends = np.array([(p, other) for p, others in beside.items() for other in others], int)
    shares = np.bincount(ends[:, 0], minlength=count).astype(float)
    on = shares > 0
    for _ in range(rounds):  # each point of the line between its neighbours along it, however many meet there
        total = np.zeros((count, 3))
        np.add.at(total, ends[:, 0], at[ends[:, 1]])
        at[on] = (at[on] + total[on] / shares[on, None]) / 2
    moved = at - before
    on_line = np.zeros(count, bool)
    on_line[list(beside)] = True
    welded = place[f]
    total, shares = np.zeros((count, 3)), np.zeros(count)
    for a, b in ((0, 1), (1, 2), (2, 0), (1, 0), (2, 1), (0, 2)):  # each point beside the line follows the line's points it shares an edge with
        mine = on_line[welded[:, b]] & ~on_line[welded[:, a]]
        np.add.at(total, welded[mine, a], moved[welded[mine, b]])
        np.add.at(shares, welded[mine, a], 1.0)
    moved = np.where(on_line[:, None], moved, follow * total / np.maximum(shares, 1.0)[:, None])
    at = before + moved
    dome = welded[role == ROLES.index('dome')]
    group = np.arange(count)  # each dome's places, joined across its faces
    for _ in range(64):
        low = group[dome].min(axis=1)
        was = group.copy()
        np.minimum.at(group, dome.ravel(), np.repeat(low, 3))
        group = group[group]
        if (group == was).all():
            break
    inner = np.zeros(count, bool)
    inner[np.unique(dome)] = True
    inner &= ~on_line
    for label in np.unique(group[inner]):
        mine = inner & (group == label)
        way = at[np.unique(dome[group[dome[:, 0]] == label])].mean(axis=0) - at[mine]
        far = np.linalg.norm(way, axis=1, keepdims=True)
        at[mine] += way / np.maximum(far, 1e-9) * np.minimum(TIDY[2], 0.5 * far)
    moved = at - before
    part['v'] = v + moved[place]
    return round(float(np.linalg.norm(moved[on_line], axis=1).max()), 4)


def skin_end(part, point, normal, near=0.02):
    """Whether a part's end at a joint plane is the body's own skin (role 'skin' within `near` metres of the plane):
    a sleeve cut short of the joint, the arm past it bare."""
    if 'skin_uv' not in part:
        return False
    v, f = np.asarray(part['v'], float), np.asarray(part['f'], int)
    mine = f[np.asarray(part['role']) == ROLES.index('skin')]
    return bool(len(mine)) and bool((np.abs((v[mine].mean(axis=1) - point) @ seams.unit(normal)) < near).any())


def reached(parts, worn, token, over, joint, contract, body, tier, point, normal, limit):
    """Whether an under end that runs past its joint's plane less than the contract's overlap in some direction
    (`bake._past`, the overlap capped by the room in a torso as `bake.ends` caps it) was lengthened: its points past the
    plane, the cap that closes it too, moved on along the plane's normal by the shortfall and `HELD[0]` more, nothing at the plane and all of it from
    the overlap's depth on, so it stretches and does not fold. A drape drew pfg0's sleeve 2 mm short (2026-12-06); its
    flat end cap is what the gate reads in six directions. The most
    it moved is left in the part's `reached`."""
    overlap = seams.overlap(contract, joint, body, tier)
    if joint in measure.TORSO_OPENINGS and over in parts:
        deepest = split.room(*bake._outfit(worn[over])[:2], point, normal)
        if deepest is not None:
            overlap = min(overlap, deepest - split.SEAT_GAP - bake.ROOM_SLACK)
    past = bake._past(*bake._outfit(worn[token], pads=True)[:2], point, normal, limit)
    short = np.where(past < overlap, overlap - past + HELD[0], 0.0)
    if not short.any():
        return False
    part = parts[token]
    v = np.array(part['v'], float)
    rel = v - point
    height = rel @ normal
    u, w = seams.frame(normal)
    delta = seams.around(short, np.arctan2(rel @ w, rel @ u) % (2 * np.pi))
    weight = np.clip(-height / max(overlap, 1e-6), 0.0, 1.0)
    v = v - (weight * delta)[:, None] * normal
    part['v'], part['reached'] = v, float(short.max())
    return True


def gates(parts, laid, bones, body, contract, names, packs=()):
    """(failures, measures) of one body's garment: the seam contract at every joint (`bake.ends`), each part within
    its triangle budget (`bake.BUDGET`) and texture size, and no pack holding a model of its name."""
    report, failures = bake.ends(worn_parts(parts), bones, body, TIER, contract)
    triangles = {token: int(len(part['f'])) for token, part in laid.items()}
    for token, count in triangles.items():
        budget = ACCESSORY_BUDGET if token in ('belt', 'neck') else bake.BUDGET['chest' if token == 'chest' else 'slot']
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


def run(output, body_pack, body_textures, number, xatlas, *, body='pmh0', game=None, packs=(), resources=(), wear=None,
        model=None, blender=None, designed=None, store=None):
    """Build a design's outfit for `body`, write and gate it: the shirt, trousers and boots, and where the design has them
    the protective sleeves and gloves (`arms`); on the belt slot the bib apron (`bib`, a skin) with the belt
    (`utility`), and the design's variants of it (the street vendor's: dirty, the apron alone and the splash-resistant
    apron alone); on the neck slot the work cap alone, if any (`cap`, a skin on the head bone). Both slots are shipped as ASCII. The record, also written as
    `<output>/bake.json`, each variant also as a bake of its own (`write_variant`). With `game` the models are compiled; with `blender`
    (an installed Blender's path) the shirt, its sleeves, the trouser legs (`DRAPED`) and the apron's skirt (`bib.fallen`)
    are draped as cloth (`drape`).

    `designed` is the outfit's design (`design.load`; the street vendor's by default): its garments and their settings,
    its number, model and wear where `number`, `model` and `wear` are None. Its `robe`s are not built here but by the
    `jacket` command (`jacket.write`).

    With `store` (a `cache.Store`) the slow stages are read from it where they were made before from the same: the
    parts' cutting, their shade and their painting (`staged`); the record's notes say how many (`cache`)."""
    import functools
    designed = design.load('street-vendor') if designed is None else designed
    garments = designed['garments']
    number = designed['number'] if number is None else number
    taken = [one['name'] for one in designed['variants'] if one['number'] == number]
    require(not taken, f'{number} is the number of the design\'s variant {", ".join(taken)}: its belt would be written over the outfit\'s')
    model = designed['model'] if model is None else model
    wear = designed['wear'] if wear is None else wear
    unbuilt = unbuilt_settings(designed)
    require(not unbuilt, f'{model}: TailorKit does not build these yet: ' + '; '.join(unbuilt))
    bones, skin = measure.body(body_pack, body)
    own = functools.lru_cache(maxsize=None)(lambda token: bodyskin.body_part(body_pack, body_textures, body, token, bones))
    contract = seams.load_contract()
    measure.require_measured(body_pack, body, contract)
    shirt_cut = garments['shirt']
    body_given = {'bones': bones, 'skin': skin, 'contract': contract, 'body': body}
    parts, notes = staged(store, 'shirt', shirt, {**body_given, 'sleeve': shirt_cut['sleeve']['to'], 'hooded': shirt_cut.get('hood', False), 'sleeve_end': shirt_cut['sleeve']['end'],
                                                  'neck': shirt_cut['neck'], 'set_in': shirt_cut['kind'] in YOKED}, keyed={'own': own})  # the vendor's without its hood (user, 2026-12-07)
    hip_cloth = garments['belt'] is not None and 'hip cloth' in garments['belt']['pieces']
    baggy = {'boot_tops': bool(garments['trousers'].get('boot_tops')), 'hip_cloth': hip_cloth} if garments['trousers'].get('baggy') else None
    legs, leg_notes = staged(store, 'trousers', trousers_and_shoes, {**body_given, 'chest': parts['chest'], 'feet': garments['feet']['kind'],
                                                                     'drawn_taut': garments['trousers']['kind'] in TAUT[2], 'baggy': baggy,
                                                                     'gathered': garments['trousers']['kind'] in TAUT[2] and baggy is None}, keyed={'own': own})
    parts.update(legs)
    if garments['forearms']['kind'] == 'shirt sleeves':  # the shirt's own sleeves run on to the wrists, the hands bare or gloved
        sleeves, arm_notes = staged(store, 'long sleeves', long_sleeves, {**body_given, 'built': dict(parts), 'gloves': garments['hands']['kind'] in GLOVED}, keyed={'own': own})
        parts.update(sleeves)
        notes.update(arm_notes)
    elif garments['forearms']['kind'] == 'bare' and garments['hands']['kind'] in GLOVED:  # work gloves on bare arms: each cuff
        # runs up inside the body's own forearm
        worn_so_far = {**parts, **{token: {'v': np.asarray(skin[token][0], float), 'f': np.asarray(skin[token][1], int)} for token in ('forel', 'forer')}}
        for side in 'lr':  # its cuff drawn in under the forearm's own skin: left as cut, its closed end stood out of the wrist in teeth (client, 2026-12-22)
            token = 'hand' + side
            parts[token], notes[token] = staged(store, 'gloves', fitted, {**body_given, 'token': token, 'slot': 'hand', 'side': side, 'built': worn_so_far, 'loose': GLOVE_LOOSE[0],
                                                                          'gap': GLOVE_LOOSE[1], 'bridge': GLOVE_LOOSE[2]}, keyed={'own': own})
    elif garments['forearms']['kind'] != 'bare':  # knit sleeves and gloves (`unbuilt_settings`: the two together)
        sleeves, arm_notes = staged(store, 'arms', arms, {**body_given, 'built': dict(parts), 'sleeve_from': garments['forearms']['from']}, keyed={'own': own})
        parts.update(sleeves)
        notes.update(arm_notes)
    places = {token: mesh_ops.weld_ids(part['v'], split.WELD) for token, part in parts.items()}
    if blender is not None:  # the shirt, its sleeves and the trouser legs fall as cloth, before what is worn over them is made
        leg_notes['draped'] = draped_parts(blender, parts, bones, skin, rolled=shirt_cut['sleeve']['end'] == 'rolled',
                                           grown=({'shin': BAGGY['grow'], 'legr': BAGGY['grow'], **({} if hip_cloth else {'legl': BAGGY['grow']})}
                                                  if baggy is not None else None))
    notes.update(leg_notes)
    aproned = garments['apron'] is not None  # without one (the office worker), the belt slot holds a dress belt alone, or nothing
    if not aproned:  # the shirt's hem and the trousers' seat are seen: their lines evened (`tidied`)
        notes['tidied'] = {token: tidied(parts[token]) for token in ('chest', 'pelvis')}
        seat = (parts['pelvis']['v'], parts['pelvis']['f'])  # and each thigh's top is under the seat (`drawn_under`)
        notes['drawn under'] = {token: drawn_under(parts[token], seat, *seams.plane(bones, 'hip', token[-1])) for token in ('legl', 'legr')}
    slimmed = sleeves_slimmed(parts, bones, body, shirt_cut['kind'])  # after the cloth fell: let fall over the body's own arm, a slimmer sleeve was pushed out again
    if slimmed:
        notes['slimmed'] = slimmed
    notes['held'] = held_to_contract(parts, bones, body, contract)  # every end as the seam gate reads it, last
    if not aproned and garments['belt'] is not None:  # a tucked shirt over a dress belt: its hem at the belt's top, not over it
        from .utility import DRESS_DROP
        legs_worn = joined([(parts[t]['v'], parts[t]['f']) for t in ('pelvis', 'legl', 'legr')])
        notes['belted'] = belted(parts['chest'], legs_worn, bones, float(np.asarray(bones['belt_g'], float)[2, 3]) - DRESS_DROP + STRAP[0] / 2,
                                 np.asarray(seams.envelope(contract, 'waist', body, TIER)))
        if notes['belted']:
            notes['let in'] = let_in(parts['pelvis'], bones, float(np.asarray(bones['belt_g'], float)[2, 3]) - DRESS_DROP + STRAP[0] / 2)
        if buckle_shows(body):
            notes['rounded in'] = rounded_in(parts['chest'], legs_worn, bones, float(np.asarray(bones['belt_g'], float)[2, 3]) - DRESS_DROP + STRAP[0] / 2)
        notes['held after the belt'] = held_to_contract(parts, bones, body, contract, joints=('waist',))
    marks = {**landmarks(bones), **({'glow': designed['glow']} if designed.get('glow') else {}), 'shirt': shirt_cut, 'forearms': garments['forearms'] if garments['forearms']['kind'] != 'bare' else None,
             'trousers': garments['trousers'], 'feet': garments['feet'], 'hands': garments['hands']}
    if shirt_cut['kind'] in YOKED:  # its shoulders run out onto its sleeves (`yoked`)
        notes['yoke'] = yoked(parts['chest'], {side: parts['bicep' + side] for side in 'lr'}, bones)
        # and the shoulders' ends are held again: a yoke gives a sleeve's head more room in the chest, and the
        # contract's overlap is capped by that room, so a sleeve held before it was then short of it (pfg2 by 0.5 cm,
        # 2026-12-17)
        notes['held after the yoke'] = held_to_contract(parts, bones, body, contract, joints=('shoulder',))
    if shirt_cut['kind'] == 'dress shirt':  # its collar's leaves are drawn from the neckline's front; its tie hangs from it,
        # hung last, on the shirt as it fell and was held: it is no cloth of the shirt's and no end of the part
        marks['throat'] = throat_of(parts['chest'], marks)
        if shirt_cut['tie'] is not None:
            marks['tie'] = notes['tie'] = necktie(parts['chest'], marks, marks['throat'], shirt_cut['tie'])
    leg_at = leg_marks(bones, {side: leg_notes['foot' + side] for side in 'lr'})
    if garments['trousers'].get('knee_shells'):  # each knee pad's hard shell, stood on the shin as it fell and was held
        notes['knee shells'] = knee_shells(parts, leg_at)
    if garments['trousers'].get('rags') or garments['trousers'].get('shirt_tails') or shirt_cut.get('vest_rags'):  # rags hung off the legs, the shirt's tails and a
        # cut-off's hem, last: no cloth of the parts'
        notes['rags'] = ragged(parts, leg_at, marks, garments['trousers'], shirt_cut)
    ascii_dir, written = Path(output) / 'ascii', Path(output) / 'resources'
    for folder in (ascii_dir, written):
        folder.mkdir(parents=True, exist_ok=True)
    from . import bib, cap, utility
    from tools.armorkit import headgear
    # the bib apron, on the belt slot: a skin over the shirt and trousers; the utility belt over it, in the same part
    worn = joined([(parts[t]['v'], parts[t]['f']) for t in ('chest', 'pelvis', 'legl', 'legr')])
    apron_v, apron_f, belt_v, belt_f = (np.zeros((0, 3)), np.zeros((0, 3), int)) * 2
    if aproned:
        apron_v, apron_f, apron_roles, apron_marks = bib.made(bones, worn, parts['chest'], garments['apron'])
        if blender is not None:
            apron_v, notes['apron draped'] = bib.fallen(blender, apron_v, apron_f, apron_marks, worn)
        belt_v, belt_f, belt_roles, belt_marks = utility.made(bones, joined([worn, (apron_v, apron_f)]), tuple(garments['belt']['pieces']),
                                                            utility.towel_on_apron(bones) if garments['apron']['material'] == 'leather' else None)
        channels = bib.LEATHER_CHANNELS if garments['apron']['material'] == 'leather' else bib.BELT_CHANNELS
    elif garments['belt'] is not None:
        belt_v, belt_f, belt_roles, belt_marks = utility.made(bones, joined([(parts[t]['v'], parts[t]['f']) for t in ('pelvis', 'legl', 'legr')]), (), dress=True)
    geared = None
    if not aproned and garments['belt'] is not None and garments['belt']['kind'] == 'gear belt':  # a ganger's gear, worn with the belt (`gear`)
        from . import gear
        geared = gear.made(bones, worn, (parts['legr']['v'], parts['legr']['f']), leg_at, tuple(garments['belt']['pieces']),
                           left=(parts['legl']['v'], parts['legl']['f']),
                           sleeve=(parts['bicepl']['v'], parts['bicepl']['f']) if 'bicepl' in parts else None, strap=(belt_v, belt_f))
        notes['gear'] = {'pieces': list(garments['belt']['pieces']), 'triangles': int(len(geared[1])),
                         'off the belt': gear.afloat(*geared[:3], (belt_v, belt_f), garments['belt']['pieces'])}  # millimetres, of each piece that hangs on it
    # the shade each piece lies in: the whole outfit and the body's neck, forearms and hands
    scene = joined([(part['v'], part['f']) for part in parts.values()] + [(apron_v, apron_f), (belt_v, belt_f)] + ([geared[:2]] if geared is not None else [])
                   + [tuple(np.asarray(a) for a in skin[t][:2]) for t in ('neck', 'forel', 'forer', 'handl', 'handr') if t not in parts])
    def shade(points, normals, scene, wanted=None):  # `occlusion`, kept by what of the scene the points may see (`near_scene`)
        if store is None:
            return occlusion(points, normals, scene, wanted=wanted)
        points = np.asarray(points, float)
        wanted = np.ones(len(points), bool) if wanted is None else np.asarray(wanted, bool)
        return store.memo('shade', occlusion, {'points': points, 'normals': np.asarray(normals, float), 'scene': near_scene(scene, points[wanted]), 'wanted': wanted})

    for token, part in parts.items():
        seen = np.isin(part['role'], [ROLES.index(name) for name in ('shell', 'cuff', 'collar', 'hem', 'hood', 'tie', 'pad', 'rag')])
        part['ao'] = shade(part['v'], normals_by_role(part['v'], part['f'], part['role'], GROUPS), scene, wanted=np.isin(np.arange(len(part['v'])), part['f'][seen]))
        if token == 'chest':  # with an arm raised the hidden dome shows: unread and so fully open, it met the shaded cloth
            # at a hard edge, a pale star at the armpit (bartender, 2026-12-09)
            part['ao'] = eased_in(part['ao'], part['f'], np.setdiff1d(part['f'][part['role'] == ROLES.index('dome')], part['f'][seen]), part['v'])
    belt_ao = shade(belt_v, utility.normals_of(belt_v, belt_f, belt_roles), scene) if len(belt_v) else None
    apron_ao = shade(apron_v, bib.normals_of(apron_v, apron_f, apron_roles), scene) if aproned else None
    # worn alone the apron lies in no shade of the utility belt: it left a dark band under the waistband (2026-12-08)
    apron_alone_ao = None
    if not all(one['belt'] for one in designed['variants']):
        bare = joined([(part['v'], part['f']) for part in parts.values()] + [(apron_v, apron_f)]
                      + [tuple(np.asarray(a) for a in skin[t][:2]) for t in ('neck', 'forel', 'forer', 'handl', 'handr') if t not in parts])
        apron_alone_ao = shade(apron_v, bib.normals_of(apron_v, apron_f, apron_roles), bare)
    laid = {token: staged(store, 'laid', laid_part, {'token': token, 'part': part, 'bones': bones, 'wear': wear, 'legs': leg_at}, keyed={'marks': marks, 'own': own},
                          tools={'xatlas': xatlas}, files=(xatlas.__file__,) if store is not None else ()) for token, part in parts.items()}
    names = {token: write_part(ascii_dir, written, body, token, number, laid[token], bones) for token in laid}
    # the apron and the utility belt together on the belt slot (the apron a skin), the neck slot left to the cap
    belt_triangles = 0
    if aproned:
        apron, belt = (apron_v, apron_f, apron_roles, apron_marks), (belt_v, belt_f, belt_roles, belt_marks)
        names['belt'], belt_triangles = bib.write_belt(xatlas, ascii_dir, written, body, number, apron, belt, bones, wear, apron_ao, belt_ao,
                                                       dirt=garments['apron']['dirt'], channels=channels,
                                                       skinned=garments['apron']['material'] == 'leather')
    elif geared is not None:  # the belt with a ganger's gear, one skin (`bag.write`)
        from . import bag
        gear_ao = shade(geared[0], gear.normals_of(*geared[:3]), scene)
        names['belt'], belt_triangles = bag.write(xatlas, ascii_dir, written, body, number, (belt_v, belt_f, belt_roles, belt_marks), geared, bones, wear, belt_ao, gear_ao,
                                                  painter=gear.paint, lit=gear.normals_of, channels=gear.BELT_CHANNELS)
    elif len(belt_v):  # a dress belt alone
        names['belt'], belt_triangles = bib.write_strap(xatlas, ascii_dir, written, body, number, (belt_v, belt_f, belt_roles, belt_marks), bones, wear, belt_ao)
    # the variants, each the belt part in its own number: the dirty apron, its texture soiled; the apron alone, without
    # the utility belt; the splash-resistant apron, coated, alone (user, 2026-12-07)
    variants = {}
    for one in designed['variants']:
        if one['bag']:  # the dress belt with a shoulder bag: a belt part of its own (the office worker's, `bag`)
            from . import bag
            carried = bag.made(bones, worn, sleeve=(parts['bicepr']['v'], parts['bicepr']['f']) if 'bicepr' in parts else None)
            notes['bag'] = {'strap': len(carried[3]['path']), 'top': round(carried[3]['top'], 4)}
            bag_ao = shade(carried[0], bag.normals_of(*carried[:3]), scene)
            variant_name, variant_triangles = bag.write(xatlas, ascii_dir, written, body, one['number'], (belt_v, belt_f, belt_roles, belt_marks), carried,
                                                        bones, wear, belt_ao, bag_ao)
            variants[one['name']] = {'slot': 'belt', 'number': one['number'], 'model': variant_name, 'triangles': variant_triangles}
            continue
        worn_belt = belt if one['belt'] else None
        variant_name, variant_triangles = bib.write_belt(xatlas, ascii_dir, written, body, one['number'], apron, worn_belt, bones, wear,
                                                         apron_ao if worn_belt is not None else apron_alone_ao,
                                                         belt_ao if worn_belt is not None else None, dirt=one['dirt'], coated=one['coated'], channels=channels,
                                                         skinned=garments['apron']['material'] == 'leather')
        variants[one['name']] = {'slot': 'belt', 'number': one['number'], 'model': variant_name, 'triangles': variant_triangles}
    cap_triangles, cap_failures = 0, []
    badged = garments['neck'] is not None and garments['neck']['kind'] == 'badge lanyard'
    if badged:  # the outfit's own lanyard, laid on its own shirt and tie: the published one (neck 2000) lies on another
        # chest, and lay hidden under the Human female's shirt (the office worker, client, 2026-12-16)
        worn_chest = (np.asarray(parts['chest']['v'], float), np.asarray(parts['chest']['f'], int))
        names['neck'], cap_triangles, cap_failures, notes['lanyard'], _ = lanyard.write(ascii_dir, written, body_pack, body_textures, body, number, bones, worn_chest, skin['neck'])
    elif garments['neck'] is not None:
        names['neck'], cap_triangles, cap_failures = cap.write(xatlas, ascii_dir, written, body, number, headgear.envelope(body), bones, own('neck'), wear)
    failures, measures = gates(parts, laid, bones, body, contract, {token: name for token, name in names.items() if token in laid}, packs)
    measures['triangles'].update({**({'belt': belt_triangles} if 'belt' in names else {}), **({'neck': cap_triangles} if 'neck' in names else {})})
    for name, count in ([(names['belt'], belt_triangles)] if 'belt' in names else []) + ([(names['neck'], cap_triangles)] if 'neck' in names else []) + [(v['model'], v.pop('triangles')) for v in variants.values()]:
        if count > ACCESSORY_BUDGET:
            failures.append(f'{name}: {count} triangles, over the budget of {ACCESSORY_BUDGET}')
    failures += [f'{names["neck"]}: {reason}' for reason in cap_failures]
    failures += [f'{names["belt"]}: its {piece} hang {gap} mm off the belt they hang on' for piece, gap in (notes['gear']['off the belt'] if geared is not None else {}).items()]
    failures += [f'{names[token]}: torn open {apart * 1000:.1f} mm along a texture seam' for token, apart in torn(parts, places).items()]
    failures += [f'{names[token]}: stands open, {across * 1000:.0f} mm across' for token, across in gaping(parts).items()]
    if not aproned and garments['belt'] is not None:  # a shirt tucked in at its belt, drawn up to it (`belted`) or not: what
        # shows between the two once the wearer moves
        from . import waist
        cloth = (parts['chest']['v'], parts['chest']['f'])
        hips = (joined([(parts[t]['v'], parts[t]['f']) for t in ('pelvis', 'legl', 'legr')]), (belt_v, belt_f), bones,
                float(np.asarray(bones['belt_g'], float)[2, 3]) - utility.DRESS_DROP + STRAP[0] / 2, seams.plane(bones, 'waist')[0])
        notes['bared'] = waist.bared(cloth, *hips)
        notes['poked'] = waist.poked(cloth, np.asarray(parts['chest']['role']) == ROLES.index('dome'), *hips)
        notes['waist edge'] = waist.edge(cloth, np.asarray(parts['chest']['role']) == ROLES.index('shell'), bones, *hips[3:])
        failures += [f'{names["chest"]}: {reason}' for reason in waist.failures(notes['bared'], notes['poked'], notes['waist edge'])]
        if buckle_shows(body) and 'buckle' in belt_marks:
            notes['buckle covered'] = waist.buckled(cloth, belt_marks['buckle'], hips[-1])
            failures += [f'{names["chest"]}: {reason}' for reason in waist.covered(notes['buckle covered'])]
    skins = ((names['belt'],) if 'belt' in names else ()) + ((names['neck'],) if 'neck' in names else ()) + tuple(v['model'] for v in variants.values())
    failures += [f'{name}: {pack} holds a model of that name' for name in skins for pack in packs if (Path(pack) / (name + '.mdl')).exists()]
    from tools.armorkit import robe
    for name in skins:  # the model tool's own check: a skin's bones and weights the game cannot bind
        found = lanyard.model_failures(ascii_dir / (name + '.mdl'), body_pack) if badged and name == names['neck'] else robe.model_failures(ascii_dir / (name + '.mdl'), supermodels=Path(body_pack))
        failures += [f'{name}: {reason}' for reason in found]
    if store is not None:
        notes['cache'] = store.used
    record = {'model': model, 'body': body, 'tier': TIER, 'number': number, 'models': names, 'built': 'tailor', 'drawn': True,
              'variants': variants, **({'logo': logo.record()} if badged else {}),
              'gates': {'passed': not failures, 'failures': failures, **measures, 'made': notes,
                        'texels': {token: int(len(part['tint'][0])) for token, part in laid.items()}}}
    if game is not None:
        compiled = export.compile_models(sorted(ascii_dir / (name + '.mdl') for token, name in names.items() if token not in ('neck', 'belt')),
                                         written, game=game, resources=list(resources))
        for name in skins:  # compiling may clear the folder's copy
            shutil.copyfile(ascii_dir / (name + '.mdl'), written / (name + '.mdl'))
        stems = {Path(path).stem.lower() for path in compiled}
        record['compiled'] = sum(name.lower() in stems for name in names.values())  # the outfit's own models, as `poses` counts them
        record['ascii'] = [token for token in ('belt', 'neck') if token in names]  # skins, which the command-line compiler refuses (`lanyard`)
        for variant in variants.values():
            variant['ascii'] = True
    record['build'] = built(body_pack, body, {'wear': wear, 'draped': blender is not None, 'compiled': game is not None, 'design': design.digest(designed)})
    (Path(output) / 'bake.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8', newline='\n')
    for variant in variants:
        write_variant(output, record, variant)
    return record


SOURCES = ('tools/tailorkit', 'tools/armorkit')  # the code an outfit is built by, hashed into its record (`built`)


def unbuilt_settings(designed):
    """What a design asks of `run` that it does not build yet: a list of reasons, empty when it builds it all. The
    design format names features before their builders exist (`design.DEFAULTS`), so a design can be read off a sheet
    and approved first; this keeps a build from passing over one without a word. A jacket is no reason: the `jacket`
    command builds a design's `robe`s apart from `run`."""
    garments, out = designed['garments'], []
    shirt_cut = garments['shirt']
    long = shirt_cut['sleeve']['end'] == 'long'
    if long != (garments['forearms']['kind'] == 'shirt sleeves') or long != (shirt_cut['sleeve']['to'] == 1.0):
        out.append('a long sleeve that is not all three of: the shirt\'s sleeve to 1.0, its end long, and shirt sleeves on the forearms')
    elif shirt_cut['sleeve']['to'] > 0.95 and not long:
        out.append('a sleeve past 0.95 of the upper arm: its hem would lie on the elbow, the join to the forearm')
    if not shirt_cut['collar']:
        out.append('a shirt without its collar')
    arms = (garments['forearms']['kind'], garments['hands']['kind'])
    if arms not in (('knit sleeves', 'gloves'), ('bare', 'bare'), ('bare', 'gloves'), ('shirt sleeves', 'bare'), ('shirt sleeves', 'gloves'),
                    ('bare', 'fingerless gloves'), ('shirt sleeves', 'fingerless gloves'), ('arm guards', 'gloves'), ('arm guards', 'fingerless gloves'),
                    ('arm straps', 'gloves'), ('arm straps', 'fingerless gloves')):
        out.append(f'{arms[0]} forearms with {arms[1]} hands')
    if garments['trousers'].get('knee_shells') and not garments['trousers'].get('knee_pads'):
        out.append('knee shells without the knee pads whose straps hold them')
    if (shirt_cut.get('print') or shirt_cut.get('lettering')) and shirt_cut.get('vest') == 'hi-vis':
        out.append('a print under a high-visibility vest, which is closed over it')
    for where, word in (('shirt', shirt_cut.get('lettering')), ('trousers', garments['trousers'].get('lettering'))):
        if word is not None:
            from . import motif
            if not (isinstance(word, str) and 1 <= len(word) <= 8 and set(word.upper()) <= set(motif.LETTERS)):
                out.append(f'the {where}\' lettering {word!r}: one word of up to eight letters')
    back = shirt_cut.get('back')
    if back is not None:
        from . import motif
        lines = back.split('/') if isinstance(back, str) else []
        if not (1 <= len(lines) <= 2 and all(1 <= len(line) <= 10 and set(line.upper()) <= set(motif.LETTERS) for line in lines)):
            out.append(f'the shirt\'s back {back!r}: one word of up to ten letters, or two as ONE/TWO')
        if shirt_cut.get('vest') == 'cut-off':
            out.append('a word on the back under a cut-off, whose patch lies there')
    breast = shirt_cut.get('breast')
    if breast is not None:
        from . import motif
        if not (isinstance(breast, str) and 1 <= len(breast) <= 8 and set(breast.upper()) <= set(motif.LETTERS)):
            out.append(f'the shirt\'s breast {breast!r}: one word of up to eight letters')
        if shirt_cut.get('badge') or shirt_cut.get('vest') not in (None, 'none'):
            out.append('a word over the breast under a badge or a vest')
    if garments['trousers'].get('rags') and not garments['trousers'].get('torn'):
        out.append('trousers in rags that are not torn')
    if garments['belt'] is not None and {'leg pouch', 'hip cloth'} <= set(garments['belt']['pieces']):
        out.append('a leg pouch under a hip cloth, which hangs over the same thigh')
    for one, other, why in (('rag', 'hip cloth', 'both hang on the left hip'), ('tools', 'holster', 'both lie on the right hip'), ('vials', 'radio', 'both hang before the left hip'),
                            ('vials', 'belt pouches', 'both hang before the left hip')):
        if garments['belt'] is not None and {one, other} <= set(garments['belt']['pieces']):
            out.append(f'{one} with {other}: {why}')
    if shirt_cut.get('vest_rags') and shirt_cut.get('vest') != 'cut-off':
        out.append('a ragged or fringed hem on no cut-off')
    if shirt_cut.get('vest_detail') and shirt_cut.get('vest') != 'cut-off':
        out.append('a vest\'s detail without a cut-off to draw it on')
    belt = garments['belt']
    if garments['apron'] is None:  # the belt slot then holds a dress belt alone (`bib.write_strap`), or nothing
        if belt is not None and belt['kind'] != 'gear belt' and (belt['kind'] != 'leather belt' or belt['pieces']):
            out.append(f'a {belt["kind"]} with its pieces and no apron under it: only a plain leather belt or a gear belt is worn alone')
        if belt is not None and belt['kind'] == 'gear belt' and (not belt['pieces'] or any(one['bag'] for one in designed['variants'])):
            out.append('a gear belt without a piece, or with a shoulder bag\'s variant: the bag takes the belt part\'s other piece')
    elif belt is not None and belt['kind'] == 'gear belt':
        out.append('a gear belt over an apron')
    elif belt is None:
        out.append('an apron without its belt')
    if belt is not None and 'bottles' in belt['pieces'] and 'holder' not in belt['pieces']:
        out.append('bottles without their holder')
    if belt is not None and {'reader', 'opener'} <= set(belt['pieces']):
        out.append('a bottle opener beside the reader: it would hang inside the reader\'s pouch')
    apron = garments['apron']
    if apron is not None and garments['shirt'].get('tie') is not None:
        out.append('a tie under an apron: the bib would lie through it')
    if apron is not None and apron['material'] == 'leather':  # `bib.LEATHER_CHANNELS` leaves no channel for these
        if belt is not None and 'bottles' in belt['pieces']:
            out.append('sauce bottles over a leather apron: both would take one colour')
        if belt is not None and {'holder', 'towel'} <= set(belt['pieces']):
            out.append('a holder and a towel over a leather apron: the towel would hang through the holder')
        out += [f'the variant {one["name"]!r}, a coated leather apron' for one in designed['variants'] if one['coated']]
        if apron['badge']:
            out.append('a badge on a leather apron: it would take the belt\'s colour')
    if apron is not None and not apron['bow']:  # the bow's knot is the belt part's one rigid piece without the belt
        out += [f'the variant {one["name"]!r}, without the belt, of an apron without its bow' for one in designed['variants'] if not one['belt']]
    return out


def source_digest(root=REPO):
    """One sha256 over every Python file of `SOURCES` under `root`, each as its path and its own hash, in path order."""
    digest = hashlib.sha256()
    for path in sorted(p for folder in SOURCES for p in (Path(root) / folder).glob('*.py')):
        digest.update(f'{path.relative_to(root).as_posix()} {hashlib.sha256(path.read_bytes()).hexdigest()}\n'.encode())
    return digest.hexdigest()


def built(body_pack, body, options, root=REPO):
    """How an outfit was built, for its record: the commit and whether the tree had changes, the digest of the kit's
    code (`source_digest`), the body model's hash and the build's options. The ledger (`ledger`) pins these."""
    import subprocess
    git = lambda *a: subprocess.run(['git', *a], cwd=root, capture_output=True, text=True).stdout.strip()
    model = Path(body_pack) / (body + '.mdl')
    return {'commit': git('rev-parse', 'HEAD') or None, 'changed': bool(git('status', '--porcelain', '--', *SOURCES)),
            'source': source_digest(root), 'bodyModel': hashlib.sha256(model.read_bytes()).hexdigest() if model.is_file() else None,
            'options': options}


def write_variant(output, record, name):
    """A variant (`record['variants'][name]`) as a bake of its own, `<output>/<number>/`: its record names its one
    part model, as armorkit's `publish` reads a bake at its registry number, and its resources are copies of the
    variant's files: its model, tint texture, material file and the maps that names. The outfit's own folder keeps them
    too, for armorkit's `poses`. The outfit's logo (`record['logo']`, its lanyard's badge) is not the variant's: a
    record that says `logo` is held to bring the logo's files (`publish.survey`), and the office worker's belt with a
    bag, the first variant of an outfit with a lanyard, was refused on all twenty bodies for bringing none
    (2026-12-17). Returns the folder."""
    variant = record['variants'][name]
    folder = Path(output) / str(variant['number'])
    resources = folder / 'resources'
    if resources.is_dir():
        shutil.rmtree(resources)
    resources.mkdir(parents=True)
    held = Path(output) / 'resources'
    names = [variant['model'] + suffix for suffix in ('.mdl', '.plt', '.mtr')]
    if (held / names[2]).is_file():  # and the maps its material file names (`publish.survey`)
        from tools.armorkit import publish
        names += [name + '.tga' for name in publish.material_maps((held / names[2]).read_text(encoding='ascii'))]
    for file in names:
        if (held / file).is_file():
            shutil.copyfile(held / file, resources / file)
    token = registry.SLOTS[variant['slot']]['tokens'][0]
    own = {key: value for key, value in record.items() if key not in ('models', 'variants', 'number', 'compiled', 'ascii', 'logo')}
    own.update({'number': variant['number'], 'models': {token: variant['model']}, 'variantOf': {'number': record['number'], 'variant': name}})
    if variant.get('ascii'):
        own.update({'compiled': 0, 'ascii': [token]})
    (folder / 'bake.json').write_text(json.dumps(own, indent=1) + '\n', encoding='utf-8', newline='\n')
    return folder


def ledger(path, folders, model='street-vendor', parts=None):
    """The generation record of an outfit's builds, for armorkit's `publish --record MODEL=FILE`: per bake folder (the
    outfit's own and its variants'), its body, number, the hash of its `bake.json` and how it was built (`built`).
    Every folder must be a bake of `model` that passed its gates, and a robe's bake must hide the body parts its
    registered part does (`parts`, the model's own by default, `register.parts_of`): the game hides what the part
    lists, and the zipped jacket's bake stopped hiding the chest while its part went on hiding it (robe 4020,
    2026-12-16)."""
    builds, listed = [], None
    for folder in folders:
        found = Path(folder) / 'bake.json'
        require(found.is_file(), f'{folder} holds no bake.json')
        record = json.loads(found.read_text(encoding='utf-8'))
        require(record.get('model') == model, f'{found} is a bake of {record.get("model")}, not {model}')
        require(record.get('gates', {}).get('passed') is True, f'{found} did not pass its gates')
        if 'hide' in record:
            if listed is None:
                from . import register
                listed = {part['number']: part.get('hide', []) for part in (register.parts_of(model) if parts is None else parts)
                          if part['slot'] == 'robe'}
            require(record['number'] in listed and sorted(listed[record['number']]) == sorted(record['hide']),
                    f'{found} hides {record["hide"]}, but the registered robe {record["number"]} of {model} hides '
                    f'{listed.get(record["number"])}: the game hides what the part lists (outfits/{model}.parts.json)')
        builds.append({'folder': Path(folder).name, 'body': record['body'], 'number': record['number'], 'models': record['models'],
                       'bake': hashlib.sha256(found.read_bytes()).hexdigest(), 'build': record.get('build')})
    builds.sort(key=lambda b: (b['number'], b['body']))
    document = {'schemaVersion': 1, 'kind': 'srn-tailorkit-ledger', 'model': model, 'builds': builds}
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(document, indent=1) + '\n', encoding='utf-8', newline='\n')
    return document


# --- What the bib apron (`bib`) and the utility belt (`utility`) share: the belt's strap and pack, the apron's folds, boxes ---

STRAP = (0.028, 0.004)  # metres: the waist strap's height and thickness
STRAP_OFF = 0.003  # metres it stands off what is worn
APRON_SPAN = np.radians(64)  # the span `apron_wave`'s folds are drawn over
APRON_FOLDS = 5  # folds the apron hangs in across its front
APRON_FOLD_SHADE = 60  # how much lighter a fold's crest than its hollow at the hem
HEM_WAVE = 0.008  # metres its hem hangs lower under a fold than between two
PACK_BEVEL, FLAP_BEVEL = 0.012, 0.005  # metres the waist pack's and its flap's edges round over
PACK = (0.15, 0.11, 0.055)  # metres: the waist pack's width, height and depth
PACK_AT = np.radians(96)  # round the waist from the front, to the wearer's right (+x)
FLAP = (0.156, 0.042, 0.061)
ACCESSORY_BUDGET = 8000  # triangles of an accessory (user decision 2026-11-25, `lanyard.BUDGET`; 4000 before)


def _round(points, centre, ways, worn):
    """Per point, the distance from the vertical line through `centre` to what is worn, read from outside along
    each point's `ways` (unit, level): NaN where nothing is worn there."""
    origins = np.array(points, float)
    origins[:, :2] = centre[:2] + 0.6 * ways[:, :2]
    distance, _ = lanyard.hits(origins, -ways, *worn)
    return 0.6 - distance


def rounded_box(corner, right, up, out, size, bevel, middle=True, steps=2):
    """(vertices, faces) of a box with rounded edges, placed as `lanyard.box` places one: from its back face's top-left
    `corner`, `size` = (width, height, depth) along `right`, down `up` and along `out`. Each face is cut where its
    edges begin to round, so a few faces carry the bevel; every point is one vertex, so it is lit as one surface.
    `middle` False leaves out each face's middle cut: a third fewer triangles, for a box that stays flat. `steps` 1
    rounds each edge in one cut, not two: a small box (a ring, a clip) at a quarter of the triangles."""
    size = np.asarray(size, float)
    axes = []
    for length in size:
        b = min(bevel, length / 2 - 1e-4)
        cuts = [0.35 * b, b] if steps == 2 else [b]
        axes.append(np.unique(np.round([0.0] + cuts + ([length / 2] if middle else []) + [length - c for c in cuts[::-1]] + [length], 7)))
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
    """0-1 round the apron, by its angle from the front: where its folds stand out (1) and fall in (0). The folds are
    neither evenly spaced nor alike: even, they hung as a row of scallops (2026-12-05)."""
    phase = across * APRON_FOLDS * np.pi / APRON_SPAN + 0.7 + 0.9 * np.sin(across * 2.3 + 0.4) + 0.4 * np.sin(across * 5.1 + 2.0)
    size = 0.6 + 0.4 * np.sin(across * 2.9 + 0.8)
    return np.clip(size * (0.5 + 0.5 * np.sin(phase)) ** 1.3 + 0.12 * (0.5 + 0.5 * np.sin(2.1 * phase + 1.0)), 0.0, 1.0)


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


def soiled(points, apron, leather, side, down, hem):
    """How much darker each texel of a worked-in apron is drawn: grease stains with darker rims, splashes, the
    smears either side where hands are wiped, grime gathering toward the hem and round the pocket mouths, and the
    leather scuffed and darkened (a design's `dirt`)."""
    dark = np.zeros(len(points))
    stain = texture.grain(points, 0.035, seed=51)
    blot = _smooth(0.68, 0.75, stain)
    dark += apron * (30 * blot + 16 * _ridge(stain - 0.73, 0.01))  # a stain, darker where it dried at its edge
    small = texture.grain(points, 0.012, seed=55)
    dark += apron * 20 * _smooth(0.78, 0.83, small)
    splash = texture.grain(points, 0.005, seed=53)
    dark += apron * 32 * _smooth(0.88, 0.92, splash) * _smooth(0.05, 0.15, down)
    for hip in (-1.0, 1.0):  # wiped hands: streaks down either side
        streak = texture.grain(points * np.array([1.0, 1.0, 0.18]), 0.006, seed=57 + int(hip))
        mine = (1 - _smooth(0.03, 0.08, np.abs(side - hip * 0.15))) * _smooth(0.0, 0.03, down) * (1 - _smooth(0.18, 0.30, down))
        dark += apron * 42 * mine * _smooth(0.35, 0.65, streak)
    dark += apron * 34 * _smooth(0.3, 1.0, down / np.maximum(hem, 1e-6)) * (0.6 + 0.8 * texture.grain(points, 0.02, seed=59))
    dark += apron * 24 * ((down > 0.10) & (down < 0.13) & (np.abs(side) < 0.17)) * (1 - _smooth(0.10, 0.13, down))
    dark += leather * (14 + 18 * texture.grain(points, 0.01, seed=61))
    return dark


