"""The shoulder bag (user, 2026-12-17: "the carry bag accessory"), as the office worker's sheet has it: a canvas
messenger bag with a flap closed by two buckled straps, hung on the right hip from a webbing strap over the right
shoulder. It rides on the belt slot with the outfit's dress belt, a belt part of its own number (`write`: the neck
slot holds the lanyard, and a shoulder part is rigid on one bone). The whole part is a skin: the bag on the pelvis's
bone, its strap on the chest above the waist and on the pelvis below it (`bib.BONES`). The strap lies as a taut one
does: round the outline of what is worn where a plane through the shoulder's top and the bag's two ends cuts it
(`strap_path`), straight where it spans a hollow or hangs free to the bag, and flat on what it lies on. An arm passes through the bag at times:
belt-slot pieces may (user, 2026-11-27).

Channels on the belt part (`write`): the canvas in the first cloth, the webbing in the second leather (a spare channel:
it is cloth), its buckles and rings in the second metal; the belt's own as `bib.write_strap` has them (strap the first
leather, buckle the first metal, the trousers' loops the second cloth)."""

import shutil
from pathlib import Path

import numpy as np
import scipy.spatial

from tools.armorkit import export, lanyard, registry, texture
from tools.armorkit.registry import require
from .tailor import AO_DARK, ROUGH, SEAM_LINE, STITCHED, WEATHER, Builder, _band, _smooth, _stitches, _unit, relief, rounded_box, texels, weathered, write_relief

ROLES = ('canvas', 'flap', 'webbing', 'fitting')  # appended only
AT = np.radians(85)  # round the waist from the front (a quarter turn is the wearer's right side): on the right hip, a little forward,
# so its strap lies down the chest to it and the arm hangs behind its middle (plumb under the shoulder, 97 to 103
# degrees, the strap folds back off the chest to reach it: tried 2026-12-17)
SIZE = (0.22, 0.24, 0.075)  # metres: the bag, wide (front to back along the hip), tall and deep: taller than wide, as the sheet's
BEVEL = 0.016
TOP = 0.045  # metres its top lies over the hip joints
FOOT = 0.62  # of the thigh, from the hip joint toward the knee: its foot hangs no lower; on a short leg its top lies higher,
# but `BELOW_WAIST` under the waist at the least
BELOW_WAIST = 0.04
OFF = 0.006  # metres its back stands off what is worn at the least
FLAP = (0.62, 0.006, 0.003)  # the flap: the share of the bag's front it covers, its thickness, how far it overhangs each side
TAB = (0.27, 0.028, 0.030, 0.022, 0.006)  # the flap's two straps: each one's middle from the bag's side as a share of its width, its
# width; its buckle, wide, tall and thick
STRAP = (0.045, 0.003, 0.004)  # metres: the shoulder strap's width, its thickness, how far it lies off what it crosses
SHOULDER = 0.75  # of the way from the neck to the shoulder joint: where the strap crosses the shoulder's top, as the
# sheet's (at half it lay against the neck's side, pmh0 client, 2026-12-17; further out it is on the sleeve's head)
FLAT = (0.012, np.radians(55), 6)  # (`strap_path`) metres off its outline within which the strap lies on what is worn, the most
# it is turned from the plane's own way out to lie flat on it, and rounds that turn is evened along it
BEND = (0.08, 0.09, 0.006)  # (`strap_path`) metres: a free run of the strap at least this long leaves what is worn round an
# arc of this radius, not at one point, and stands this far off its taut line there at the most
RING = (0.044, 0.016, 0.008)  # metres: the fitting each end of the strap is sewn to, on the bag's top
STEP = 0.015  # metres from one point of the strap's path to the next
TEXELS = 1024  # the belt part's texture, the belt and the bag laid out on it together
BAG_ROLES = 100  # a bag piece's role in `write`'s joined roles: its own (`ROLES`) and this
CANVAS_SHADE, WEBBING_SHADE = 112, 88  # drawn low: at 138 a brown row read pale khaki beside the sheet's (pmh0 client, 2026-12-17)
BONES = ('torso_g', 'pelvis_g', 'lthigh_g', 'rthigh_g')  # `bib.BONES`: the bones `bib.model_text` writes a belt part's skin on


def _wound(build, faces, role):
    """Add `faces` to `build`, turned to face out from their own middle."""
    faces = np.asarray(faces, int)
    v = np.concatenate(build.v)
    a, b, c = (v[faces[:, k]] - v[faces].reshape(-1, 3).mean(axis=0) for k in range(3))
    if np.einsum('ij,ij->i', a, np.cross(b, c)).sum() < 0:
        faces = faces[:, ::-1]
    build.add_faces(faces, role)


def _box(build, corner, frame, size, bevel, role, steps=2):
    v, f = rounded_box(corner, frame['right'], frame['up'], frame['out'], size, bevel, middle=False, steps=steps)
    _wound(build, build.add_points(v)[f], role)


def frame_at(at):
    """A box's axes where it hangs `at` round the waist from the front: `out` from the body, `up`, and `right` along the hip
    (toward the back on the wearer's right side)."""
    out = np.array([np.sin(at), np.cos(at), 0.0])
    return {'right': np.cross(out, [0.0, 0.0, 1.0]), 'up': np.array([0.0, 0.0, 1.0]), 'out': out}


def section(worn, origin, normal):
    """The points where the plane through `origin` with `normal` cuts the surface `worn` (vertices, faces)."""
    v, f = np.asarray(worn[0], float), np.asarray(worn[1], int)
    side = (v - origin) @ normal
    out = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        sa, sb = side[f[:, a]], side[f[:, b]]
        cut = (sa > 0) != (sb > 0)
        share = (sa[cut] / (sa[cut] - sb[cut]))[:, None]
        out.append(v[f[cut, a]] + share * (v[f[cut, b]] - v[f[cut, a]]))
    return np.concatenate(out) if out else np.zeros((0, 3))


def strap_path(worn, front, rear, top, width=STRAP[0], off=STRAP[2], step=STEP, eased=True):
    """(path, outward, across): a taut strap's middle line from `front` over the shoulder to `rear`, both on the bag, in
    the plane through them and `top` (a point on the shoulder's top): the convex outline of what that plane cuts from
    `worn`, with the two ends, a point every `step` metres. Where it lies on what is worn the band lies flat on it:
    `outward`, each point's way out, is the surface's own there (`FLAT`), so over a sloping shoulder the strap slopes
    with it (user, 2026-12-17: "the bag strap doesn't sit on the shoulder very well": level across a shoulder that
    falls away, its inner edge stood in the neck's side and its outer edge in the air); where it spans a hollow or
    hangs free, the plane's own. `across` is the way its width lies, per point. Last it is lifted so its middle and
    both edges stand `off` clear. Not `eased`: its ends lie on what is worn too (`gear`'s sling), stood off like the rest."""
    from scipy.spatial import ConvexHull
    front, rear, top = (np.asarray(p, float) for p in (front, rear, top))
    along = _unit(rear - front)
    side = _unit(np.cross(top - front, along))
    up = np.cross(along, side)
    if up @ (top - front) < 0:
        side, up = -side, -up
    cut = section(worn, front, side)
    flat = np.column_stack([(cut - front) @ along, (cut - front) @ up])
    span = float(np.linalg.norm(rear - front))
    flat = flat[flat[:, 1] > 0.02]  # what lies over the bag's top
    require(len(flat) >= 3, 'Nothing is worn between the bag and the shoulder for its strap to lie on')
    def outline(points):
        hull = points[ConvexHull(points).vertices]  # counter-clockwise
        first = int(np.argmin(np.linalg.norm(hull, axis=1)))
        hull = np.roll(hull, -first, axis=0)  # from the front end
        last = int(np.argmin(np.linalg.norm(hull - [span, 0.0], axis=1)))
        chain = hull[:last + 1] if last != 1 or len(hull) == 2 else np.concatenate([hull[:1], hull[:0:-1]])[:len(hull)]
        if chain[:, 1].max() < 0.05:  # the direct way, along the bag's top: the other way round goes over the shoulder
            chain = np.concatenate([hull[:1], hull[:last - 1:-1]])
        return chain

    points = np.concatenate([[[0.0, 0.0], [span, 0.0]], flat])
    chain = outline(points)
    # webbing bends, it does not fold: where it leaves what is worn for a free run (`BEND[0]` or longer) and turns
    # there at one point, over the edge of a low-polygon breast, it follows an arc of `BEND[1]` laid in that corner,
    # leaving the cloth a little sooner, by `BEND[2]` at the most: a sharper turn takes a tighter arc, so over the
    # shoulder's top it still lies on the shoulder (user, 2026-12-17: "the strap has a sharp angle on the chest")
    free, bend, lift = BEND
    legs = np.diff(chain, axis=0)
    long = np.linalg.norm(legs, axis=1)
    ways = legs / np.maximum(long, 1e-9)[:, None]
    arcs = []
    for k in range(1, len(chain) - 1):
        turn = float(np.arccos(np.clip(ways[k - 1] @ ways[k], -1.0, 1.0)))
        if max(long[k - 1], long[k]) >= free and turn > np.radians(4):
            inward = _unit(ways[k] - ways[k - 1])  # the corner's bisector, into the outline
            radius = min(bend, lift / (1.0 - np.cos(turn / 2)))
            around = np.linspace(0.0, 2 * np.pi, 48, endpoint=False)
            arcs.append(chain[k] + radius * inward + radius * np.column_stack([np.cos(around), np.sin(around)]))
    if arcs:
        ring = np.concatenate(arcs)
        chain = outline(np.concatenate([points, ring[ring[:, 1] > 0.02]]))
    lengths = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(chain, axis=0), axis=1))])
    count = max(int(np.ceil(lengths[-1] / step)) + 1, 8)
    at = np.linspace(0.0, lengths[-1], count)
    line = np.column_stack([np.interp(at, lengths, chain[:, k]) for k in range(2)])
    tangent = _unit(np.gradient(line, axis=0))
    normal = np.column_stack([tangent[:, 1], -tangent[:, 0]])
    middle = flat.mean(axis=0)
    if np.einsum('ij,ij->i', normal, line - middle).sum() < 0:
        normal = -normal
    path = front + line[:, :1] * along + line[:, 1:] * up
    outward = normal[:, :1] * along + normal[:, 1:] * up
    ease = np.minimum(1.0, np.minimum(at, lengths[-1] - at) / 0.03) if eased else np.ones(count)  # it leaves each end on the bag itself
    # flat on what it lies on: the surface's own way out where the outline touches it, turned no more than `FLAT[1]`
    reach, near, most, rounds = 0.3, *FLAT
    distance, facing = lanyard.hits(path + reach * outward, -outward, *worn)
    lying = np.isfinite(distance) & (np.abs(reach - distance) < near) & (ease >= 1.0)
    turned = np.where(lying[:, None], np.nan_to_num(facing), outward)
    low = np.einsum('ij,ij->i', turned, outward) < np.cos(most)
    turned[low] = outward[low]
    for _ in range(rounds):
        turned[1:-1] = (turned[:-2] + 2 * turned[1:-1] + turned[2:]) / 4
    way = _unit(np.gradient(path, axis=0))
    turned = _unit(turned - np.einsum('ij,ij->i', turned, way)[:, None] * way)
    across = _unit(np.cross(way, turned))
    if np.einsum('ij,j->i', across, side).sum() < 0:
        across = -across
    # and clear of it: stood `off` its outline all along, so an arc it bends round keeps its shape, then its middle
    # and both edges lifted wherever they are still nearer
    path = path + off * ease[:, None] * turned
    for _ in range(3):
        sunk = np.zeros(count)
        for share in (-0.5, 0.0, 0.5):
            distance, _ = lanyard.hits(path + share * width * across + reach * turned, -turned, *worn)
            sunk = np.maximum(sunk, np.where(np.isfinite(distance), reach - distance + off, 0.0))
        padded = np.pad(sunk, 1, mode='edge')
        sunk = np.maximum(sunk, (padded[:-2] + 2 * sunk + padded[2:]) / 4) * ease
        path = path + sunk[:, None] * turned
    return path, turned, across


def _strap(build, path, outward, across, width=STRAP[0], thick=STRAP[1]):
    """Add the strap along `path`: a flat band `width` wide along `across`, `thick` along `outward`."""
    half = width / 2
    corners = [path - half * across, path + half * across, path + half * across + thick * outward, path - half * across + thick * outward]
    numbered = [build.add_points(c) for c in corners]
    count = len(path)
    faces = []
    for a, b in zip(numbered, numbered[1:] + numbered[:1]):
        faces += [(a[i], a[i + 1], b[i + 1]) for i in range(count - 1)] + [(a[i], b[i + 1], b[i]) for i in range(count - 1)]
    for end in (0, count - 1):
        faces += [(numbered[0][end], numbered[1][end], numbered[2][end]), (numbered[0][end], numbered[2][end], numbered[3][end])]
    _wound(build, faces, 'webbing')


def stood_off(worn, centre, frame, top, size=SIZE, off=OFF):
    """Metres out from the waist's axis (along the frame's `out`) the bag's back lies: `off` outside the furthest of
    what is worn behind it, read straight in from outside at places over its back."""
    wide, tall, _ = size
    places = [centre + frame['right'] * s + frame['up'] * (top - centre[2] - d) + 0.8 * frame['out']
              for s in np.linspace(-wide / 2, wide / 2, 7) for d in np.linspace(0.0, tall, 7)]
    distance, _ = lanyard.hits(np.array(places), np.tile(-frame['out'], (len(places), 1)), *worn)
    require(np.isfinite(distance).any(), 'Nothing is worn at the hip for the bag to hang on')
    return float(np.nanmax(0.8 - distance)) + off


def made(bones, worn, sleeve=None):
    """(vertices, faces, roles, marks) of the shoulder bag in body space over `worn` ((vertices, faces) of the shirt
    and trousers): the bag and its flap on the right hip, its strap over the right shoulder. `sleeve` is the right
    upper arm's part, if the outfit has one: the strap lies over its head as over the shirt, and hangs in front of and
    behind the arm, never through it at rest. `marks`: its frame and boxes for painting, each point's weights on
    `BONES` (`weights`) and the strap's path."""
    centre = np.asarray(bones['belt_g'], float)[:3, 3]
    hip, knee = float(np.asarray(bones['rthigh_g'])[2, 3]), float(np.asarray(bones['rshin_g'])[2, 3])
    neck, shoulder = (np.asarray(bones[name], float)[:3, 3] for name in ('neck_g', 'rbicep_g'))
    wide, tall, deep = SIZE
    top = min(hip + TOP + max(0.0, tall - TOP - FOOT * (hip - knee)), float(centre[2]) - BELOW_WAIST)  # on a short leg, higher on the hip
    frame = frame_at(AT)
    radius = stood_off(worn, centre, frame, top)
    corner = centre + radius * frame['out'] - frame['right'] * wide / 2 + frame['up'] * (top - centre[2])
    build = Builder(ROLES)
    _box(build, corner, frame, SIZE, BEVEL, 'canvas')
    share, thick, over = FLAP
    lid = corner - frame['right'] * over + frame['up'] * thick - frame['out'] * 0.002
    _box(build, lid, frame, (wide + 2 * over, thick + 0.012, deep + thick + 0.002), 0.004, 'flap')  # over the top
    face = corner - frame['right'] * over + frame['up'] * thick + frame['out'] * (deep - 0.001)
    _box(build, face, frame, (wide + 2 * over, share * tall + thick, thick), 0.003, 'flap')  # down the front
    tab_at, tab_wide, buckle_wide, buckle_tall, buckle_thick = TAB
    buckles = []
    for along in (tab_at, 1.0 - tab_at):
        at = corner + frame['right'] * (along * wide - buckle_wide / 2) - frame['up'] * (share * tall - 0.006) + frame['out'] * (deep + thick - 0.001)
        _box(build, at, frame, (buckle_wide, buckle_tall, buckle_thick), 0.002, 'fitting', steps=1)
        buckles.append((at, np.array([buckle_wide, buckle_tall, buckle_thick])))
    ring_wide, ring_tall, ring_thick = RING
    ends = []
    for sign in (-1.0, 1.0):  # the strap's two ends on the bag's top: toward the front, toward the back
        middle = corner + frame['right'] * (wide / 2 + sign * (wide / 2 - 0.03)) + frame['out'] * deep / 2 + frame['up'] * (thick + 0.012)
        flat = {'right': frame['out'], 'up': frame['up'], 'out': frame['right']}  # the fitting lies across the bag's top
        _box(build, middle - flat['right'] * ring_wide / 2 + flat['up'] * ring_tall * 0.5 - flat['out'] * ring_thick / 2, flat,
             (ring_wide, ring_tall, ring_thick), 0.002, 'fitting', steps=1)
        ends.append(middle)
    over_x = neck[0] + SHOULDER * (shoulder[0] - neck[0])
    above = np.array([over_x, neck[1], shoulder[2] + 0.4])
    lain = worn if sleeve is None else (np.concatenate([np.asarray(worn[0], float), np.asarray(sleeve[0], float)]),
                                        np.concatenate([np.asarray(worn[1], int), np.asarray(sleeve[1], int) + len(worn[0])]))
    distance, _ = lanyard.hits(above[None], np.array([[0.0, 0.0, -1.0]]), *lain)
    require(np.isfinite(distance[0]), 'Nothing is worn on the shoulder for the strap to lie on')
    crest = above - np.array([0.0, 0.0, float(distance[0])])
    path, outward, across = strap_path(lain, ends[0], ends[1], crest)
    _strap(build, path, outward, across)
    v, f, roles = build.mesh()
    marks = {'frame': frame, 'body': (corner, np.asarray(SIZE, float)), 'flap': share * tall + thick, 'buckles': buckles, 'path': path,
             'across': across, 'waist': float(centre[2]), 'top': top}
    marks['weights'] = weights(v, f, roles, marks)
    return v, f, roles, marks


def weights(v, f, roles, marks):
    """(vertices, `BONES`) each point's weights: the bag and its fittings on the pelvis; the strap on the chest from a
    hand's width over the waist up, on the pelvis at the bag, and between them shared, so it runs unbroken as the body bends."""
    v = np.asarray(v, float)
    out = np.zeros((len(v), len(BONES)))
    strap = np.zeros(len(v), bool)
    strap[np.unique(np.asarray(f)[np.asarray(roles) == ROLES.index('webbing')])] = True
    chest = np.where(strap, _smooth(marks['top'] + 0.03, marks['waist'] + 0.10, v[:, 2]), 0.0)
    out[:, BONES.index('torso_g')] = chest
    out[:, BONES.index('pelvis_g')] = 1.0 - chest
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


def paint(points, roles, normals, marks, wear=0.5, opened=None):
    """(shade, layer, height, rough) per texel of the bag: a coarse canvas, the flap's edges bound and stitched, two
    webbing straps down its front to their buckles; the shoulder strap's webbing, ribbed along its length; brass fittings."""
    role = lambda name: roles == ROLES.index(name)
    frame, (corner, size) = marks['frame'], marks['body']
    rel = points - corner
    across, down, out = rel @ frame['right'], -(rel @ frame['up']), rel @ frame['out']
    weave = 0.5 * (np.mod(across + down, 0.0024) < 0.0012) + 0.5 * (np.mod(across - down + out, 0.0024) < 0.0012)
    shade = CANVAS_SHADE + 10 * (weave - 0.5) + 8 * (texture.grain(points, 0.006, seed=601) - 0.5)
    height = 0.00012 * weave
    layer = np.full(len(points), export.LAYERS['cloth1'])
    rough = np.full(len(points), ROUGH)
    cloth = role('canvas') | role('flap')
    facing = out > size[2] - 0.004  # the bag's front and the flap on it
    # the body under the flap: a seam round its front panel
    edge = np.minimum(np.minimum(across, size[0] - across), np.minimum(down, size[1] - down))
    shade -= SEAM_LINE * role('canvas') * facing * _band(edge - 0.012, 0.0006)
    shade -= STITCHED * role('canvas') * facing * _stitches(edge - 0.015, across + down)
    # the flap: bound along its sides and foot, a row of stitches inside the binding
    flap = role('flap')
    foot = marks['flap'] - down
    bound = np.minimum(np.minimum(across + FLAP[2], size[0] + FLAP[2] - across), foot)
    binding = flap & facing & (bound < 0.009)
    shade -= 22 * binding
    shade -= STITCHED * flap * facing * _stitches(bound - 0.012, across + down)
    shade -= 20 * role('canvas') * facing * (1 - _smooth(0.0, 0.008, -foot)) * (foot < 0)  # the flap's shadow on the bag
    # the flap's two straps, down the front to their buckles and on to the bag's foot
    tab_at, tab_wide = TAB[0], TAB[1]
    tab = np.minimum(np.abs(across - tab_at * size[0]), np.abs(across - (1 - tab_at) * size[0]))
    on_tab = cloth & facing & (tab < tab_wide / 2) & ((flap & (down > 0.02)) | (role('canvas') & (foot < 0) & (down < size[1] - 0.02)))
    webbing = role('webbing') | on_tab
    along = np.where(role('webbing'), points @ np.array([0.0, 0.3, 1.0]), down)
    ribs = 0.5 + 0.5 * np.sin(2 * np.pi * along / 0.0028)
    shade = np.where(webbing, WEBBING_SHADE + 12 * (ribs - 0.5) + 6 * (texture.grain(points, 0.004, seed=603) - 0.5), shade)
    height = np.where(webbing, 0.00025 * ribs + 0.0006 * on_tab, height)
    layer = np.where(webbing, export.LAYERS['leather2'], layer)
    shade -= STITCHED * on_tab * _stitches(tab - (tab_wide / 2 - 0.004), down)
    if role('webbing').any():  # metres from the strap's middle line, across it
        nearest = np.zeros(len(points), int)
        # by a tree: every texel against every point of the path was 1.6 GB on a Troll's strap
        nearest[role('webbing')] = scipy.spatial.cKDTree(marks['path']).query(points[role('webbing')])[1]
        side = np.abs(np.einsum('ij,ij->i', points - marks['path'][nearest], marks['across'][nearest]))
    else:
        side = np.zeros(len(points))
    shade -= STITCHED * role('webbing') * _stitches(side - (STRAP[0] / 2 - 0.005), along)
    # the fittings: brass, their frames lit, their middles dark
    fitting = role('fitting')
    layer = np.where(fitting, export.LAYERS['metal2'], layer)
    shade = np.where(fitting, 176 + 24 * (np.max(np.abs(normals @ np.stack([frame['right'], frame['up'], frame['out']]).T), axis=1) < 0.93), shade)
    for at, box in marks['buckles']:
        local = np.stack([(points - at) @ frame['right'], -((points - at) @ frame['up'])], axis=1)
        inner = fitting & (local[:, 0] > 0.006) & (local[:, 0] < box[0] - 0.006) & (local[:, 1] > 0.005) & (local[:, 1] < box[1] - 0.005) & (out > size[2])
        shade = np.where(inner, WEBBING_SHADE - 10, shade)
        layer = np.where(inner, export.LAYERS['leather2'], layer)
    height += 0.0008 * fitting
    rough = np.where(fitting, 0.4, rough)
    if opened is not None:
        shade *= 1.0 - AO_DARK * (1.0 - np.clip(opened, 0.0, 1.0))
    soft = ~fitting
    shade += soft * wear * (16 * (texture.grain(points, 0.03, seed=605) - 0.5) + 6 * (texture.grain(points, 0.004, seed=607) - 0.5))
    shade += soft * wear * WEATHER * 0.6 * weathered(points, normals, 609, fade=6.0)
    rubbed = np.max(np.abs(normals @ np.stack([frame['right'], frame['up'], frame['out']]).T), axis=1) < 0.85  # its corners and edges, rubbed pale
    shade += wear * WEATHER * 9 * cloth * rubbed
    return np.clip(np.round(shade), texture.SHADES[0], texture.SHADES[1]).astype(int), layer, height, rough


def write(xatlas, ascii_dir, resources, body, number, belt, bag, bones, wear=0.5, belt_ao=None, bag_ao=None, *, painter=None, lit=None, channels=None):
    """Lay out, paint and write the belt part (`number`) that is the outfit's dress belt with the shoulder bag: `belt`
    is (vertices, faces, roles, marks) as `utility.made(dress=True)` gives it, `bag` as `made` does. One texture, laid
    out together; all of it a skin (`bib.model_text`), the belt on the pelvis's bone as `bib.write_strap` has it, the bag
    by its own weights. The part's rigid mesh is one of its faces, kept out of sight. Returns (name, triangles).

    Another piece worn with the belt is written the same way (a ganger's gear, `gear`): `bag` then its (vertices,
    faces, roles, marks), its marks holding its `weights`; `painter` and `lit` its own `paint` and `normals_of`, and
    `channels` the channels the belt's own layers take beside it (`bib.STRAP_CHANNELS` by default)."""
    from . import bib, utility
    from tools.armorkit import seams
    require(tuple(bib.BONES) == BONES, 'The bag is weighted to the bones a belt part\'s skin is written on (`bib.BONES`)')
    bv, bf, br, bm = belt
    gv, gf, gr, gm = bag
    v = np.concatenate([bv, gv])
    f = np.concatenate([bf, gf + len(bv)])
    roles = np.concatenate([br, gr + BAG_ROLES])
    ao = np.concatenate([np.ones(len(bv)) if belt_ao is None else belt_ao, np.ones(len(gv)) if bag_ao is None else bag_ao])
    normals = np.concatenate([utility.normals_of(bv, bf, br), (lit or normals_of)(gv, gf, gr)])
    weight = np.zeros((len(v), len(BONES)))
    weight[:len(bv), BONES.index('pelvis_g')] = 1.0
    weight[len(bv):] = gm['weights']
    mapping, laid, uvs, side = texture.laid_out(xatlas, v, f, TEXELS)
    span = texture.texel_span(v[mapping], laid, uvs, side)
    covered, points, owner, opened = texels(v[mapping], laid, uvs, side, ao[mapping])
    face_normals = _unit(np.cross(*(v[mapping][laid[:, k]] - v[mapping][laid[:, 0]] for k in (1, 2))))
    owner = np.maximum(owner, 0).reshape(-1)
    texel_roles, texel_normals = roles[owner], face_normals[owner]
    points, opened = points.reshape(-1, 3), opened.reshape(-1)
    shade, layer, height, rough = np.zeros(side * side), np.zeros(side * side, int), np.zeros(side * side), np.full(side * side, ROUGH)
    mine = texel_roles < BAG_ROLES
    if mine.any():
        shade[mine], layer[mine], height[mine] = utility.paint(points[mine], texel_roles[mine], texel_normals[mine], bm, wear, opened[mine])
        before = layer.copy()
        for source, target in (bib.STRAP_CHANNELS if channels is None else channels).items():
            layer = np.where(mine & (before == export.LAYERS[source]), export.LAYERS[target], layer)
    mine = ~mine
    if mine.any():
        shade[mine], layer[mine], height[mine], rough[mine] = (painter or paint)(points[mine], texel_roles[mine] - BAG_ROLES, texel_normals[mine], gm, wear, opened[mine])
    shade, layer, height, rough = (a.reshape(side, side) for a in (shade, layer, height, rough))
    _, shade, layer = texture.spread(covered, shade, layer, passes=None)
    name = registry.model_name(body, 'belt', number)
    bone = np.asarray(bones[seams.BONES['belt']], float)
    require(np.linalg.det(bone[:3, :3]) > 0, name + ': a mirrored bone would turn the part inside out')
    placed, lit = export.to_bone(v[mapping], bone), _unit(export.to_bone(normals[mapping], bone, direction=True))
    skin = (placed, laid, uvs, lit)
    used = np.unique(laid[:1])
    stand_in = (placed[used] * 1e-3, np.array([[0, 1, 2]]), uvs[used], lit[used])
    text = bib.model_text(name, stand_in, skin, weight[mapping])
    (Path(ascii_dir) / (name + '.mdl')).write_text(text, encoding='cp1252', newline='\n')
    (Path(ascii_dir) / (name + '.plt')).write_bytes(export.tint(np.round(shade).astype(int), layer))
    shutil.copyfile(Path(ascii_dir) / (name + '.plt'), Path(resources) / (name + '.plt'))
    shutil.copyfile(Path(ascii_dir) / (name + '.mdl'), Path(resources) / (name + '.mdl'))
    write_relief(resources, name, relief(height, covered, span), rough=rough)
    return name, int(len(laid))
