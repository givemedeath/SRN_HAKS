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
GAP = {'chest': 0.006, 'bicep': 0.004}  # metres cloth stands off the body at the least, where it is drawn over a hollow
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
COLLAR = 0.026  # metres the collar stands up from the neckline
COLLAR_OFF = 0.007  # metres its top stands off the neck
COLLAR_THICK = 0.003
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
    for _ in range(rounds):
        total = np.zeros_like(points)
        np.add.at(total, pairs[:, 0], points[pairs[:, 1]])
        np.add.at(total, pairs[:, 1], points[pairs[:, 0]])
        middle = np.where(degree[:, None] > 0, total / np.maximum(degree, 1)[:, None], points)
        points += rate * ((middle - points) * way).sum(axis=1)[:, None] * way  # along its way only: an edge stays put
        off = ((points - under) * way).sum(axis=1)
        points += np.maximum(gap - off, 0.0)[:, None] * way
    return points[place]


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


def clipped(vertices, faces, columns, point, normal):
    """The surface cut on a plane: (vertices, columns, near, far), the vertices and columns with those the cut made
    appended (each once, shared by both sides), and the faces on the near side (against `normal`) and the far one."""
    vertices, faces, columns = np.asarray(vertices, float), np.asarray(faces, int), np.asarray(columns, float)
    height = (vertices - point) @ seams.unit(normal)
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

    near, far = [], []
    for face in faces.tolist():
        side = [height[k] > 0 for k in face]
        if not any(side):
            near.append(face)
        elif all(side):
            far.append(face)
        else:
            lone = next(i for i in range(3) if side.count(side[i]) == 1)
            a, b, c = face[lone], face[(lone + 1) % 3], face[(lone + 2) % 3]
            ab, ac = cut(a, b), cut(a, c)
            mine, rest = (far, near) if side[lone] else (near, far)
            mine.append([a, ab, ac])
            rest += [[ab, b, c], [ab, c, ac]]
    if new_v:
        vertices, columns = np.concatenate([vertices, new_v]), np.concatenate([columns, new_c])
    return vertices, columns, np.array(near, int).reshape(-1, 3), np.array(far, int).reshape(-1, 3)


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


def collar_ring(rim, neck, bones):
    """The collar's top: over each point of the neckline `rim`, `COLLAR` higher and `COLLAR_OFF` off the body's neck,
    read from outside along the way out from the neck's axis, then evened round."""
    point = np.asarray(seams.plane(bones, 'neck')[0], float)
    up = np.array([0.0, 0.0, 1.0])
    rim = np.asarray(rim, float)
    out = rim - point
    out = _unit(out - np.outer(out @ up, up))
    level = rim + COLLAR * up
    axis_at = point + np.outer((level - point) @ up, up)
    distance, _ = lanyard.hits(axis_at + 0.4 * out, -out, *neck)
    found = np.isfinite(distance)
    top = np.where(found[:, None], axis_at + (0.4 - np.nan_to_num(distance) + COLLAR_OFF)[:, None] * out, level)
    count = len(top)
    for _ in range(4):  # evened round the neck
        top = (np.roll(top, 1, axis=0) + 2 * top + np.roll(top, -1, axis=0)) / 4
    return top, out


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
    under_neck = inside(chest, [part('neck')])
    ways = smooth_ways(chest['v'], chest['f'], chest['n'])
    shell = draped(chest['v'] + LOOSE['chest'] * ways, chest['v'], ways, chest['f'], GAP['chest'])
    point, normal = seams.plane(bones, 'waist')
    shell = shaped(shell, point, normal, np.asarray(seams.envelope(contract, 'waist', body, tier)), under=False)
    build = Builder()
    index = build.add_points(shell)
    kept = chest['f'][~under_neck]
    build.add_faces(kept[~capped[~under_neck]], 'shell')
    build.add_faces(kept[capped[~under_neck]], 'dome')
    rims = loops(chest['v'], kept)
    require(rims, f'{body}: the chest does not open under the neck')
    rim = max(rims, key=len)  # the neckline; anything else is a crumb of the neck's edge
    top, out = collar_ring(shell[rim], part('neck'), bones)
    outer, inner = build.ring(top), build.ring(top - COLLAR_THICK * out)
    body_rim = build.ring(chest['v'][rim])  # turned in onto the body's own chest where it goes under the neck
    build.add_faces(chain([build.ring(shell[rim]), outer]), 'collar')  # its own copy of the neckline: the collar's edge creases
    build.add_faces(chain([outer, inner]), 'collar')
    build.add_faces(chain([inner, body_rim]), 'collar')
    v, f, role = build.mesh()
    made['chest'] = {'v': v, 'f': f, 'role': role}
    over = (v, f)
    notes['chest'] = {'faces': int(len(f)), 'openings': len(rims), 'neckline': int(len(rim))}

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
        sleeve_v = draped(v + LOOSE['bicep'] * ways, v, ways, near, GAP['bicep'])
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
BUTTON = 0.0055  # metres: a button's radius
BUTTONS = 0.085  # metres between buttons
POCKET = {'x': -0.085, 'width': 0.105, 'top': 0.27, 'bottom': 0.55, 'flap': 0.075}  # body left is -x; heights as shares of neck to waist


def landmarks(bones):
    """The places the shirt's details are drawn from: the neck's and the waist's planes' points, the front's middle
    (x), the torso's middle front to back (y) and the height from the neck down to the waist."""
    neck, waist = (np.asarray(seams.plane(bones, joint)[0], float) for joint in ('neck', 'waist'))
    return {'neck': neck, 'waist': waist, 'x': float(neck[0]), 'y': float(np.asarray(bones['torso_g'])[1, 3]), 'tall': float(neck[2] - waist[2])}


def texels(vertices, faces, uvs, size):
    """(covered, points, face): per texel of a laid-out part whether a face covers it, where on the part it lies and
    the face that covers it."""
    owner, weight = texture.raster(uvs, faces, size)
    covered = owner >= 0
    corners = np.asarray(vertices, float)[np.asarray(faces, int)[np.maximum(owner, 0)]]
    points = (weight[..., None] * corners).sum(axis=2)
    return covered, points, owner


def _band(distance, width):
    """1 within `width` of zero, falling off over a texel's worth either side."""
    return np.clip(1.0 - (np.abs(distance) - width) / 0.0008, 0.0, 1.0)


def _stitches(distance, along, width=0.0006):
    """A line of stitches `distance` from zero, dashed along `along`."""
    return _band(distance, width) * (np.mod(along, STITCH) < 0.6 * STITCH)


def paint(token, points, roles, normals, marks, wear=0.5, hem=None):
    """(shade, layer, height) per texel of a cloth part: `points` where it lies, `roles` its face's role (`ROLES`)
    and `normals` its face's normal. Drawn: the woven grain, the button strip, buttons and the breast pocket on the
    chest's front, side and shoulder seams, the hems' stitching, the collar's and the cuff's, and the wear."""
    shade = np.full(len(points), float(SHADE))
    height = np.zeros(len(points))
    x, y, z = points[:, 0] - marks['x'], points[:, 1] - marks['y'], points[:, 2]
    front = normals[:, 1] > 0.25
    # the woven grain: a fine twill, in the relief only
    height += 0.00012 * np.sin(2 * np.pi * (points @ np.array([0.7, 0.0, 0.7])) / 0.0021)
    role = lambda name: roles == ROLES.index(name)
    if token == 'chest':
        below = marks['neck'][2] - z  # metres down from the neck's plane
        tall = marks['tall']
        waist = (points - marks['waist']) @ np.array([0.0, 0.0, -1.0])  # past the waist plane, into the trousers
        strip = front & (np.abs(x) < PLACKET) & (below > -0.02)
        height += 0.0012 * strip
        shade += 6 * strip
        shade -= 40 * _stitches(np.abs(x) - (PLACKET - 0.003), z) * front
        shade -= 30 * _band(np.abs(x) - PLACKET, 0.0005) * (front & (below > -0.02))
        for k in range(12):
            at = 0.045 + k * BUTTONS
            if at > tall - 0.04:
                break
            r = np.hypot(x, below - at)
            button = front & (r < BUTTON)
            height += np.where(button, 0.0016 * np.sqrt(np.clip(1 - (r / BUTTON) ** 2, 0, 1)), 0.0)
            shade = np.where(button, 212 - 50 * (r > 0.75 * BUTTON), shade)
            shade = np.where(front & (np.abs(r - 0.0015) < 0.0005) & ((np.abs(x) < 0.0006) | (np.abs(below - at) < 0.0006)), 120, shade)
        px, pw = POCKET['x'], POCKET['width']
        top, bottom, flap = POCKET['top'] * tall, POCKET['bottom'] * tall, POCKET['flap'] * tall
        inside_x, inside_z = np.abs(x - px) < pw / 2, (below > top) & (below < bottom)
        pocket = front & inside_x & inside_z
        height += 0.0011 * pocket
        shade -= 4 * pocket
        edge = front & ((_band(np.abs(x - px) - pw / 2, 0.0006) > 0) & inside_z | (_band(below - bottom, 0.0006) > 0) & inside_x)
        shade -= 45 * edge
        sewn = front & (inside_z & (_stitches(np.abs(x - px) - (pw / 2 - 0.004), z) > 0) | inside_x & (_stitches(below - (bottom - 0.004), x) > 0))
        shade -= 40 * sewn
        under_flap = pocket & (below < top + flap)
        height += 0.0007 * under_flap
        shade -= 50 * (front & inside_x & (_band(below - (top + flap), 0.0007) > 0))
        shade -= 40 * (front & inside_x & (_stitches(below - (top + 0.004), x) > 0))
        # side and shoulder seams: where the front meets the back
        seam = (np.abs(y) < 0.0012) & (np.abs(x) > 0.08)
        shade -= 35 * seam
        shade -= 30 * (_stitches(np.abs(y) - 0.004, z + x) * (np.abs(x) > 0.08))
        height -= 0.0006 * seam
        # the hem at the waist, stitched 2 cm up; what runs on past the waist is the hem's underside
        shade -= 40 * _stitches(waist + 0.02, x)
        # past the waist the hem turns under: shaded gently, as it shows between the shirt and the trousers (a band at
        # `INSIDE_SHADE` read as a dark belt in the client, 2026-12-05)
        shade = np.where(waist > 0.004, shade * (1.0 - (1.0 - HEM_SHADE) * np.clip((waist - 0.004) / 0.02, 0.0, 1.0)), shade)
        # the collar: a band, stitched along its top
        collar = role('collar')
        shade = np.where(collar, shade - 4, shade)
        rise = z - marks['neck'][2]
        shade -= 35 * collar * _stitches(rise - 0.0, x)
    else:  # an upper arm's sleeve
        cuff = role('cuff')
        if hem is not None:
            point, along = hem
            d = (points - point) @ along  # below zero: above the hem
            shade -= 40 * (_stitches(d + CUFF - 0.004, points[:, 2] + points[:, 0]) + _stitches(d + 0.004, points[:, 2] + points[:, 0]))
            shade -= 30 * _band(d + CUFF, 0.0005)
        shade = np.where(cuff, shade - 5, shade)
    shade = np.where(role('hem'), shade * INSIDE_SHADE, shade)  # a sleeve's top (`cap`) shows with the arm raised: it is cloth
    # wear: a slight mottle, grime in the creases and at the edges, as the brief's `wear` has it
    mottle = texture.grain(points, 0.03, seed=7) - 0.5
    fine = texture.grain(points, 0.004, seed=11) - 0.5
    shade += wear * (22 * mottle + 10 * fine)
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
    covered, points, owner = texels(v[mapping], laid, uvs, side)
    face_normals = _unit(np.cross(*(v[mapping][laid[:, k]] - v[mapping][laid[:, 0]] for k in (1, 2))))
    start, end = split.bone_line(bones, token) if token != 'chest' else (None, None)
    hem = None if token == 'chest' else (start + SLEEVE * np.linalg.norm(end - start) * seams.unit(end - start), seams.unit(end - start))
    flat_roles = roles[~skin][np.maximum(owner, 0)]
    shade, height = paint(token, points.reshape(-1, 3), flat_roles.reshape(-1), face_normals[np.maximum(owner, 0)].reshape(-1, 3), marks, wear, hem)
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
    laid = {token: laid_part(xatlas, token, part, marks, own, bones, wear) for token, part in parts.items()}
    worn = [(parts['chest']['v'], parts['chest']['f'])]  # the apron's strap goes round the shirt's hem and the trousers
    for token in ('pelvis', 'legl', 'legr'):
        path = Path(over[0]) / (registry.model_name(body, token, over[1]) + '.mdl')
        require(path.is_file(), f'{path}: the apron is hung over the outfit under it, and it has no {token} on {body}')
        worn.append(tuple(np.asarray(a) for a in measure.mesh(path.read_bytes(), path.stem, bones[seams.BONES[token]])[:2]))
    offsets = np.cumsum([0] + [len(v) for v, _ in worn])
    belt_v, belt_f, belt_roles = apron(bones, (np.concatenate([v for v, _ in worn]), np.concatenate([f + o for (_, f), o in zip(worn, offsets)])))
    laid['belt'] = laid_belt(xatlas, belt_v, belt_f, belt_roles, bones, wear)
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


def apron(bones, worn):
    """(vertices, faces, roles) of the apron and waist pack in body space, over `worn` ((vertices, faces) of what is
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
    outer = centre + reach[..., None] * cols[None] + np.array([0.0, 0.0, 1.0]) * (levels[:, None, None] - centre[2])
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
    for size, drop in ((PACK, 0.006), (FLAP, 0.003)):
        corner = centre + at * out - right * size[0] / 2 + up * (bottom - centre[2] - drop) - out * (0.003 if size is FLAP else 0.0)
        v, f, _, _ = lanyard.box(corner, right, up, out, size, (0, 0, 1, 1), (0, 0, 1, 1))
        build.add_faces(build.add_points(v)[f], 'pack')
    v, f, role = build.mesh()
    # each closed piece wound to face out: the strap, the apron with its edges, the pack
    for group in (('strap',), ('apron', 'edge'), ('pack',)):
        mine = np.isin(role, [BELT_ROLES.index(name) for name in group])
        a, b, c = (v[f[mine][:, k]] for k in range(3))
        if np.einsum('ij,ij->i', a, np.cross(b, c)).sum() < 0:
            f[mine] = f[mine][:, ::-1]
    return v, f, role


def paint_belt(points, roles, centre, bottom, hem, wear=0.5):
    """(shade, layer, height) per texel of the apron piece: the strap in leather with a metal buckle at the front, the
    apron in a second cloth with a row of three pockets and a stitched hem, the pack in leather with its flap's edge."""
    shade = np.full(len(points), float(SHADE))
    height = np.zeros(len(points))
    layer = np.full(len(points), export.LAYERS['cloth2'])
    role = lambda name: roles == BELT_ROLES.index(name)
    around = np.arctan2(points[:, 0] - centre[0], points[:, 1] - centre[1])  # 0 straight ahead, positive to the right
    down = bottom - points[:, 2]  # metres below the strap
    reach = np.hypot(points[:, 0] - centre[0], points[:, 1] - centre[1])
    strap = role('strap')
    layer = np.where(strap | role('pack'), export.LAYERS['leather1'], layer)
    shade = np.where(strap, 150 - 30 * _band(np.abs(points[:, 2] - centre[2]) - STRAP[0] / 2 + 0.002, 0.0006), shade)
    shade -= 35 * strap * _stitches(np.abs(points[:, 2] - centre[2]) - (STRAP[0] / 2 - 0.004), around * reach)
    buckle = strap & (np.abs(around * reach) < 0.028) & (np.abs(points[:, 2] - centre[2]) < STRAP[0] / 2 + 0.002)
    layer = np.where(buckle, export.LAYERS['metal2'], layer)
    frame = buckle & ((np.abs(np.abs(around * reach) - 0.024) < 0.004) | (np.abs(np.abs(points[:, 2] - centre[2]) - 0.011) < 0.003))
    shade = np.where(buckle, np.where(frame, 205, 120), shade)
    height += 0.0015 * frame
    apron = role('apron') | role('edge')
    shade = np.where(role('edge'), shade - 25, shade)
    side = around * reach  # metres round the waist from the front's middle
    pockets = apron & (down > 0.10) & (down < 0.22) & (np.abs(side) < 0.17)
    height += 0.0009 * pockets
    shade -= 45 * (apron & (np.abs(side) < 0.17) & (_band(down - 0.10, 0.0007) > 0))
    shade -= 40 * apron * ((down > 0.10) & (down < 0.22)) * (_band(np.abs(side) - 0.17, 0.0006) + _band(np.abs(np.abs(side) - 0.057), 0.0006) * (np.abs(side) < 0.17) > 0)
    shade -= 35 * apron * (np.abs(side) < 0.17) * (_stitches(down - 0.104, side) + _stitches(down - 0.216, side))
    shade -= 35 * apron * _stitches(down - (hem - 0.012), side)  # the hem, turned up and stitched
    pack = role('pack')
    flap_edge = pack & (np.abs(down - 0.042) < 0.003)
    shade = np.where(pack, 140 - 50 * flap_edge, shade)
    mottle = texture.grain(points, 0.03, seed=5) - 0.5
    fine = texture.grain(points, 0.004, seed=13) - 0.5
    shade += wear * (24 * mottle + 10 * fine)
    return np.clip(np.round(shade), texture.SHADES[0], texture.SHADES[1]).astype(int), layer, height


def laid_belt(xatlas, v, f, roles, bones, wear=0.5):
    """The apron piece laid out and coloured, as `laid_part` does a shirt's part."""
    normals = np.tile([0.0, 0.0, 1.0], (len(v), 1))
    for k in range(len(BELT_ROLES)):  # each role lit as its own surface: the strap's and the apron's edges crease
        mine = roles == k
        if mine.any():
            used = np.unique(f[mine])
            normals[used] = export.vertex_normals(v, f[mine])[used]
    mapping, laid, uvs, side = texture.laid_out(xatlas, v, f, 1024)
    span = texture.texel_span(v[mapping], laid, uvs, side)
    covered, points, owner = texels(v[mapping], laid, uvs, side)
    centre = np.asarray(bones['belt_g'], float)[:3, 3]
    bottom = centre[2] - STRAP[0] / 2
    hem = bottom - float(v[np.unique(f[roles == BELT_ROLES.index('apron')])][:, 2].min())
    shade, layer, height = paint_belt(points.reshape(-1, 3), roles[np.maximum(owner, 0)].reshape(-1), centre, bottom, hem, wear)
    shade, layer, height = (a.reshape(side, side) for a in (shade, layer, height))
    _, shade, layer = texture.spread(covered, shade, layer, passes=None)
    return {'v': v[mapping], 'f': laid, 'uv': uvs, 'n': normals[mapping], 'tint': (shade, layer), 'relief': relief(height, covered, span),
            'rough': np.full((side, side), ROUGH), 'span': span}
