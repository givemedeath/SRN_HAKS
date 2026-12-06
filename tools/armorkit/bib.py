"""The street vendor's bib apron (2026-12-05): a canvas apron on the neck slot, its bib over the shirt's front, its skirt
hung from the waist to above the knees, its strap round the back of the neck over the hood, a permit badge clipped
to the bib. It is one skin, weighted to the chest above the waist and to the pelvis and both thighs below it, so it
follows the legs as they move and does not stand rigid through them; the body's neck rides with it as a rigid mesh,
as every neck part carries it (`headgear.model_text`). Shipped as ASCII: the command-line compiler refuses a skin.

Channels: the canvas in the first cloth, the red stripe above the hem in the second, the strap's webbing in the first
leather, the badge's card in the second (spare channels: neither is leather), the strap's rings in the first metal and
the badge's clip in the second."""

import shutil
from pathlib import Path

import numpy as np

from . import export, headgear, lanyard, registry, texture
from .registry import require
from .tailor import (AO_DARK, ROUGH, SEAM_LINE, SHADE, STITCHED, WEATHER, Builder, weathered, _band, _ridge, _round, _smooth, _stitches,
                     _unit, apron_wave, relief, rounded_box, soiled, texels)

ROLES = ('skirt', 'bib', 'edge', 'strap', 'badge', 'clip', 'ring')
SPAN = np.radians(70)  # the skirt wraps this far either side of the front
HEM = 0.92  # of the thigh, from the hip joint to the knee: where the skirt's hem hangs
ROWS, COLUMNS = 22, 40  # the skirt's grid
BIB_ROWS, BIB_COLUMNS = 16, 18
BIB = (0.105, 0.135, 0.095)  # metres: the bib's half width at its top and at the waist, and its top below the neck's plane
THICK = 0.003
OFF = 0.006  # metres the canvas lies off what is worn
FLARE = 0.03  # metres the hem stands further out than the skirt's top
FOLD = 0.024  # metres its folds stand out at the hem: canvas hangs in deep, uneven folds
OVERLAP = 0.010  # metres the bib runs down past the waist, and the skirt up past it, both under the belt
STRAP = (0.022, 0.003, 0.003)  # metres: the neck strap's width, thickness and how far it lies off what it crosses
STRAP_FROM = np.radians(52)  # round the neck from the front where it leaves the shoulders for the bib's corners
RING = (0.016, 0.016, 0.004)  # metres: the strap's rings at the bib's top corners
BADGE = (0.054, 0.078, 0.0025)  # metres: the permit's card, wide, tall and thick
BADGE_AT = (-0.055, 0.045)  # metres: its middle across the bib (body left is -x) and its top below the bib's
CLIP = (0.014, 0.022, 0.005)
STRIPE = (0.055, 0.024)  # metres: the red stripe's bottom above the hem, and its width
TEXELS = 1024  # the apron is painted at this square, then drawn into the top `APRON_ROWS` of the neck part's texture
APRON_ROWS = 768  # rows of the 1,024 the apron takes; the neck's skin a 256 square below (`beside`): at a quarter of the
# texture, and its inside laid out apart from its outside, the apron was drawn blurred (user, 2026-12-05)
NECK_TEXELS = 256
DIRTY = 1  # the dirty apron's variant: its number follows the outfit's, its texture soiled at full strength
WORKED = 0.45  # how soiled the everyday apron is drawn: the reference's apron is stained (user, 2026-12-05)
HEM_WAVE = 0.016  # metres its hem hangs lower under a fold than between two
BONES = ('torso_g', 'pelvis_g', 'lthigh_g', 'rthigh_g')
LEGS_TAKE = 0.97  # of the skirt's hold the thighs take, `LEGS_FROM` below the hip and on down; the pelvis the rest
LEGS_FROM = 0.30  # of the thigh, from the hip joint toward the knee: within it the thighs take over from the pelvis (sitting, at half
# the thighs came through the skirt, 2026-12-05)
LEGS_APART = 0.12  # of the distance between the hips: how soft the change from one thigh to the other across the middle


def _sheet(build, outer, ways, role, edge='edge'):
    """Add a canvas sheet: `outer` (rows, columns, 3) its outside, `ways` (rows, columns, 3) out of it; inside it a
    `THICK` copy, the sides, the hem and the top closing it."""
    rows, columns = outer.shape[:2]
    inner = outer - THICK * ways
    o = build.add_points(outer.reshape(-1, 3)).reshape(rows, columns)
    i_ = build.add_points(inner.reshape(-1, 3)).reshape(rows, columns)
    if not hasattr(build, 'twins'):
        build.twins = []
    build.twins.append((i_.ravel(), o.ravel()))  # each inside point beside its outside one: they share the texture
    grid = lambda g, flip: [((g[r, c], g[r + 1, c], g[r + 1, c + 1]) if not flip else (g[r, c], g[r + 1, c + 1], g[r + 1, c]))
                            for r in range(rows - 1) for c in range(columns - 1)] + \
                           [((g[r, c], g[r + 1, c + 1], g[r, c + 1]) if not flip else (g[r, c], g[r, c + 1], g[r + 1, c + 1]))
                            for r in range(rows - 1) for c in range(columns - 1)]
    faces = grid(o, False) + grid(i_, True)
    rims = []
    for a, b in ((o[:, 0], i_[:, 0]), (i_[:, -1], o[:, -1]), (i_[-1], o[-1]), (o[0], i_[0])):
        rims += [(a[k], b[k], b[k + 1]) for k in range(len(a) - 1)] + [(a[k], b[k + 1], a[k + 1]) for k in range(len(a) - 1)]
    _wound(build, faces + rims, [role] * len(faces) + [edge] * len(rims))


def _wound(build, faces, roles):
    """Add `faces` (one closed piece, `roles` one a face) to `build`, wound to face out of it."""
    faces = np.asarray(faces, int)
    v = np.concatenate(build.v)
    a, b, c = (v[faces[:, k]] - v[faces].reshape(-1, 3).mean(axis=0) for k in range(3))
    if np.einsum('ij,ij->i', a, np.cross(b, c)).sum() < 0:
        faces = faces[:, ::-1]
    for role in dict.fromkeys(roles):
        build.add_faces(faces[np.asarray(roles) == role], role)


def made(bones, worn, chest):
    """(vertices, faces, roles, marks) of the bib apron in body space over `worn` ((vertices, faces) of the shirt with
    its hood, the trousers' pelvis and thighs) and `chest` (the shirt's chest part, {'v', 'f', 'role'}, whose hood
    the strap goes over); `marks` what painting reads: the waist, the hem round the skirt, the bib's outline."""
    from . import tailor
    centre = np.asarray(bones['belt_g'], float)[:3, 3]
    pivot = np.asarray(bones['neck_g'], float)[:3, 3]
    hip, knee = float(np.asarray(bones['lthigh_g'])[2, 3]), float(np.asarray(bones['lshin_g'])[2, 3])
    waist = centre[2]
    build = Builder(ROLES)
    # the skirt: columns round the front, each hung from the waist, pushed out by what is worn under it, folds at the hem
    hem = hip - HEM * (hip - knee)
    across = np.linspace(-SPAN, SPAN, COLUMNS)
    cols = np.stack([np.sin(across), np.cos(across), np.zeros(COLUMNS)], axis=1)
    top = waist + OVERLAP
    levels = np.linspace(top, hem, ROWS)
    reach = np.zeros((ROWS, COLUMNS))
    for k, z in enumerate(levels):
        found = _round(np.repeat(centre[None], COLUMNS, 0) + np.array([0, 0, z - centre[2]]), centre, cols, worn)
        reach[k] = np.nan_to_num(found, nan=0.0) + OFF
    reach[0] = np.maximum(reach[0], np.nanmax(reach[:3], axis=0))
    padded = np.pad(reach, 1, mode='edge')
    reach = np.max([padded[1 + dr:1 + dr + ROWS, 1 + dc:1 + dc + COLUMNS] for dr in (-1, 0, 1) for dc in (-1, 0, 1)], axis=0)
    share = ((top - levels) / (top - hem))[:, None]
    reach = np.maximum(reach, reach[:1] + FLARE * share)
    for k in range(1, ROWS):  # canvas hangs: it never draws in below where something pushed it out
        reach[k] = np.maximum(reach[k], reach[k - 1] - 0.15 * (levels[k - 1] - levels[k]))
    for _ in range(3):
        reach[:, 1:-1] = (reach[:, :-2] + 2 * reach[:, 1:-1] + reach[:, 2:]) / 4
    wave = apron_wave(across * tailor.APRON_SPAN / SPAN)[None]
    reach = reach + FOLD * share ** 1.5 * wave
    drop = levels[:, None] - share * HEM_WAVE * (wave - 0.5)
    outer = centre + reach[..., None] * cols[None] + np.array([0.0, 0.0, 1.0]) * (drop[..., None] - centre[2])
    _sheet(build, outer, np.broadcast_to(cols[None], outer.shape), 'skirt')
    hem_line = (across, drop[-1])
    # the bib: rows from its top down past the waist, laid on the shirt from the front, stiff: bridging its hollows
    bib_top = pivot[2] - BIB[2]
    zs = np.linspace(bib_top, waist - OVERLAP, BIB_ROWS)
    half = BIB[0] + (BIB[1] - BIB[0]) * ((bib_top - zs) / (bib_top - zs[-1])) ** 1.5
    xs = centre[0] + np.linspace(-1, 1, BIB_COLUMNS)[None, :] * half[:, None]
    origins = np.stack([xs, np.full_like(xs, pivot[1] + 0.6), np.repeat(zs[:, None], BIB_COLUMNS, 1)], axis=-1).reshape(-1, 3)
    distance, _ = lanyard.hits(origins, np.tile([0.0, -1.0, 0.0], (len(origins), 1)), *worn)
    front = (origins[:, 1] - distance).reshape(BIB_ROWS, BIB_COLUMNS)
    front = np.where(np.isfinite(front), front, np.nanmin(front))
    padded = np.pad(front, 1, mode='edge')
    front = np.max([padded[1 + dr:1 + dr + BIB_ROWS, 1 + dc:1 + dc + BIB_COLUMNS] for dr in (-1, 0, 1) for dc in (-1, 0, 1)], axis=0)
    # below the chest's fullest it runs straight to the waist, where the belt holds it to what is worn
    fullest = np.argmax(front, axis=0)
    for c in range(BIB_COLUMNS):
        k0 = fullest[c]
        t = (zs[k0] - zs[k0:]) / max(zs[k0] - zs[-1], 1e-6)
        front[k0:, c] = np.maximum(front[k0:, c], front[k0, c] + (front[-1, c] - front[k0, c]) * t)
    for _ in range(2):
        front[:, 1:-1] = (front[:, :-2] + 2 * front[:, 1:-1] + front[:, 2:]) / 4
    front += OFF
    outer = np.stack([xs, front, np.repeat(zs[:, None], BIB_COLUMNS, 1)], axis=-1)
    _sheet(build, outer, np.broadcast_to(np.array([0.0, 1.0, 0.0]), outer.shape), 'bib')
    corners = [outer[0, -1], outer[0, 0]]  # the wearer's right (+x) then left
    # the strap: from the right corner up over the shoulder, round the back of the neck over the hood, down to the left
    hood_v = chest['v'][np.unique(chest['f'][chest['role'] == tailor.ROLES.index('hood')])]
    rel = hood_v - pivot
    angle = np.arctan2(rel[:, 0], rel[:, 1]) % (2 * np.pi)
    radius = np.hypot(rel[:, 0], rel[:, 1])
    roll = hood_v[:, 2] > np.percentile(hood_v[:, 2], 40)  # the roll round the neck, not the hood down the back
    near = roll
    back = []
    for a in np.linspace(STRAP_FROM, 2 * np.pi - STRAP_FROM, 28):
        mine = near & (np.abs((angle - a + np.pi) % (2 * np.pi) - np.pi) < np.radians(5))
        k = np.argmax(np.where(mine, radius + 0.6 * hood_v[:, 2], -np.inf))  # over the roll's top, toward its outside
        r = radius[k] + STRAP[2] + STRAP[1]
        back.append(pivot + np.array([r * np.sin(a), r * np.cos(a), hood_v[k, 2] - pivot[2] + 0.004]))
    back = np.asarray(back)

    def descent(start, end, count=7):  # from the shoulder down the front to a corner, kept off the shirt
        between = start + (end - start) * np.linspace(0.0, 1.0, count + 2)[1:-1, None]
        ways = between - pivot
        ways[:, 2] = 0.0
        ways = _unit(ways)
        found = _round(between, pivot, ways, worn)
        r = np.maximum(np.hypot(between[:, 0] - pivot[0], between[:, 1] - pivot[1]), np.nan_to_num(found, nan=0.0) + STRAP[2] + STRAP[1])
        return np.column_stack([pivot[0] + r * ways[:, 0], pivot[1] + r * ways[:, 1], between[:, 2]])
    path = np.vstack([corners[0][None], descent(corners[0], back[0]), back, descent(back[-1], corners[1]), corners[1][None]])
    path = _evened(path)
    _swept(build, path, pivot, 'strap')
    for corner in corners:  # a ring where the strap meets each corner
        v, f = rounded_box(corner + np.array([RING[0] / 2, 0.0, RING[1] * 0.6]), np.array([-1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]),
                           np.array([0.0, 1.0, 0.0]), RING, 0.004)
        _wound(build, build.add_points(v)[f], ['ring'] * len(f))
    # the permit badge, clipped to the bib's left side
    column = np.argmin(np.abs(xs[0] - (centre[0] + BADGE_AT[0])))
    row = np.argmin(np.abs(zs - (bib_top - BADGE_AT[1])))
    face_y = float(outer[max(row - 1, 0):row + 3, max(column - 1, 0):column + 2, 1].max()) + 0.0008
    top_left = np.array([centre[0] + BADGE_AT[0] + BADGE[0] / 2, face_y, bib_top - BADGE_AT[1]])
    v, f = rounded_box(top_left, np.array([-1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]), np.array([0.0, 1.0, 0.0]), BADGE, 0.004)
    _wound(build, build.add_points(v)[f], ['badge'] * len(f))
    clip_at = np.array([centre[0] + BADGE_AT[0] + CLIP[0] / 2, face_y + BADGE[2] * 0.5, bib_top - BADGE_AT[1] + CLIP[1] * 0.55])
    v, f = rounded_box(clip_at, np.array([-1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]), np.array([0.0, 1.0, 0.0]), CLIP, 0.002)
    _wound(build, build.add_points(v)[f], ['clip'] * len(f))
    v, f, role = build.mesh()
    inside, outside = (np.concatenate(side) for side in zip(*build.twins))
    marks = {'twins': (inside, outside), 'waist': waist, 'centre': centre, 'hem': hem_line, 'top': top, 'bib_top': bib_top, 'bib': (zs, half),
             'badge': (top_left, BADGE)}
    return v, f, role, marks


def _evened(path, rounds=4):
    """A strap's path evened, its ends held: no kinks where its pieces meet."""
    path = np.array(path, float)
    for _ in range(rounds):
        path[1:-1] = (path[:-2] + 2 * path[1:-1] + path[2:]) / 4
    return path


def _swept(build, path, pivot, role):
    """Add a flat band along `path`: `STRAP` wide across the way it runs, its thickness out from the neck's axis."""
    tangent = _unit(np.gradient(path, axis=0))
    out = path - pivot
    out[:, 2] = 0.0
    out = _unit(out)
    across = _unit(np.cross(tangent, out))
    out = _unit(np.cross(across, tangent))
    width, thick = STRAP[0] / 2, STRAP[1]
    corners = [path - width * across, path + width * across, path + width * across + thick * out, path - width * across + thick * out]
    numbered = [build.add_points(c) for c in corners]
    faces = []
    n = len(path)
    for a, b in zip(numbered, numbered[1:] + numbered[:1]):
        faces += [(a[i], a[i + 1], b[i + 1]) for i in range(n - 1)] + [(a[i], b[i + 1], b[i]) for i in range(n - 1)]
    for end in (0, n - 1):
        faces += [(numbered[0][end], numbered[1][end], numbered[2][end]), (numbered[0][end], numbered[2][end], numbered[3][end])]
    _wound(build, faces, [role] * len(faces))


FALL = {'grow': 0.02, 'held': (1.0, 1.0, 0.7, 0.4, 0.15),  # the skirt's rows from the top: how firmly each is held at the waist
        'settings': {'bending_stiffness': 40.0, 'tension_stiffness': 60.0, 'compression_stiffness': 60.0, 'mass': 0.4}}  # canvas


def fallen(blender, v, f, marks, worn):
    """(vertices, moved): the apron with its skirt let fall as canvas in Blender (`drape`) over `worn`, held at the
    waist, its inside laid `THICK` under its outside again and its hem (`marks`) read anew; how far it moved at the
    most, in metres. The bib, strap and badge are kept as made."""
    from . import drape
    inside, outside = marks['twins']
    grid = (ROWS, COLUMNS)
    o, i_ = outside[:ROWS * COLUMNS].reshape(grid), inside[:ROWS * COLUMNS].reshape(grid)  # the skirt is the first sheet
    v = np.array(v, float)
    k = np.arange(ROWS * COLUMNS).reshape(grid)
    faces = np.concatenate([np.stack([k[:-1, :-1].ravel(), k[1:, :-1].ravel(), k[1:, 1:].ravel()], 1),
                            np.stack([k[:-1, :-1].ravel(), k[1:, 1:].ravel(), k[:-1, 1:].ravel()], 1)])
    held = np.zeros(grid)
    held[:len(FALL['held'])] = np.asarray(FALL['held'])[:, None]
    out = drape.drape(blender, {'skirt': {'v': v[o.ravel()], 'f': faces, 'pins': held.ravel(), 'grow': FALL['grow'],
                                          'colliders': [worn]}}, settings=FALL['settings'])['skirt'].reshape(grid + (3,))
    along_rows, along_columns = np.gradient(out, axis=0), np.gradient(out, axis=1)
    normal = np.cross(along_rows, along_columns)
    normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-12)
    before = v[o] - v[i_]
    normal *= np.sign(np.sum(normal * before, axis=-1, keepdims=True) + 1e-12)
    moved = float(np.abs(out - v[o]).max())
    v[o] = out
    v[i_] = out - THICK * normal
    marks['hem'] = (marks['hem'][0], out[-1, :, 2].copy())
    return v, round(moved, 4)


def weights(v, bones):
    """(vertices, `BONES`) the weight of each bone on each point: the chest above the waist, the pelvis at it, and below
    it more and more the thighs toward the hem, each thigh the side it is on, both alike down the middle."""
    v = np.asarray(v, float)
    waist = float(np.asarray(bones['belt_g'])[2, 3])
    hip, knee = float(np.asarray(bones['lthigh_g'])[2, 3]), float(np.asarray(bones['lshin_g'])[2, 3])
    left, right = float(np.asarray(bones['lthigh_g'])[0, 3]), float(np.asarray(bones['rthigh_g'])[0, 3])
    torso = _smooth(waist - 0.01, waist + 0.04, v[:, 2])
    down = np.clip((hip - v[:, 2]) / (LEGS_FROM * (hip - knee)), 0.0, 1.0)
    legs = (1 - torso) * LEGS_TAKE * down * down * (3 - 2 * down)
    to_right = 1 / (1 + np.exp(-(v[:, 0] - (left + right) / 2) / (LEGS_APART * (right - left))))
    w = np.stack([torso, (1 - torso) - legs, legs * (1 - to_right), legs * to_right], axis=1)
    w = np.where(w < 0.01, 0.0, w)
    return w / w.sum(axis=1, keepdims=True)


def paint(points, roles, normals, marks, wear=0.5, opened=None, dirt=0.0):
    """(shade, layer, height) per texel: the canvas with its weave, its folds drawn as well as made, a stitched hem and
    edges, the red stripe above the hem, the webbing strap, the badge with its photo, bar code and print, the rings and
    the clip; grime toward the hem and, `dirt`, the stains of a working day (`tailor.soiled`)."""
    role = lambda name: roles == ROLES.index(name)
    shade = np.full(len(points), float(SHADE))
    height = np.zeros(len(points))
    layer = np.full(len(points), export.LAYERS['cloth1'])
    x, y, z = points[:, 0] - marks['centre'][0], points[:, 1] - marks['centre'][1], points[:, 2]
    canvas = role('skirt') | role('bib') | role('edge')
    height += canvas * 0.00009 * (np.sin(2 * np.pi * x / 0.0015) + np.sin(2 * np.pi * z / 0.0015))
    shade += canvas * 10 * (texture.grain(points, 0.0012, seed=145) - 0.5)
    around = np.arctan2(x, y)
    hem_z = np.interp(around, *marks['hem'])
    up = z - hem_z  # metres above the hem
    skirt = role('skirt') | role('edge') & (z < marks['waist'])
    # folds: crests lighter, hollows darker, more toward the hem
    from . import tailor
    fall = np.clip((marks['top'] - z) / (marks['top'] - hem_z.mean()), 0.0, 1.0) ** 1.5
    shade += tailor.APRON_FOLD_SHADE * skirt * fall * (apron_wave(around * tailor.APRON_SPAN / SPAN) - 0.5)
    # the hem: turned up and stitched; the red stripe above it, stitched along both edges
    shade -= STITCHED * skirt * _stitches(up - 0.012, x + y)
    height += 0.0005 * skirt * _ridge(up - 0.008, 0.004)
    stripe = skirt & (up > STRIPE[0]) & (up < STRIPE[0] + STRIPE[1])
    layer = np.where(stripe, export.LAYERS['cloth2'], layer)
    shade -= STITCHED * skirt * (_stitches(up - STRIPE[0] - 0.003, x + y) + _stitches(up - STRIPE[0] - STRIPE[1] + 0.003, x + y))
    # the bib's edges: turned and stitched round
    zs, half = marks['bib']
    bib = role('bib')
    side_gap = np.interp(-z, -zs, half) - np.abs(x)
    rim = np.minimum(side_gap, marks['bib_top'] - z)
    shade -= STITCHED * bib * _stitches(rim - 0.008, x + z)
    shade -= SEAM_LINE * bib * _band(rim - 0.012, 0.0004)
    grime = 0.7 * skirt * (1 - _smooth(0.0, 0.06, up)) + 0.4 * bib * (1 - _smooth(0.0, 0.08, marks['bib_top'] - z))
    # the strap: webbing, its ribs running along it
    strap = role('strap')
    layer = np.where(strap, export.LAYERS['leather1'], layer)
    shade = np.where(strap, SHADE - 5 + 14 * (np.sin(2 * np.pi * (points @ np.array([0.3, 0.3, 0.9])) / 0.0016) > 0.6), shade)
    # the badge: a light card with a photo, a bar code and lines of print; its clip and the strap's rings in metal
    badge = role('badge')
    corner, size = marks['badge']
    bx, bz = corner[0] - points[:, 0], corner[2] - points[:, 2]  # across and down the card from its top left
    face = badge & (normals[:, 1] > 0.7)
    card = np.where(face, 212, 190)
    photo = face & (bx > 0.006) & (bx < 0.024) & (bz > 0.022) & (bz < 0.046)
    card = np.where(photo, 120 + 20 * (texture.grain(points, 0.003, seed=147) > 0.5), card)
    banner = face & (bz > 0.004) & (bz < 0.017)
    card = np.where(banner, 70, card)
    lines = face & (bx > 0.028) & (bx < size[0] - 0.005) & (bz > 0.024) & (bz < 0.046) & (np.mod(bz - 0.024, 0.006) < 0.0022)
    card = np.where(lines, 80, card)
    bars = face & (bx > 0.006) & (bx < size[0] - 0.006) & (bz > 0.054) & (bz < 0.070) & (np.mod(bx * 1000 * (1 + 0.3 * np.sin(bx * 900)), 1.6) < 0.7)
    card = np.where(bars, 40, card)
    shade = np.where(badge, card, shade)
    layer = np.where(badge, export.LAYERS['leather2'], layer)
    layer = np.where(role('clip'), export.LAYERS['metal2'], layer)
    shade = np.where(role('clip'), 190 - 30 * (texture.grain(points, 0.003, seed=149) > 0.7), shade)
    layer = np.where(role('ring'), export.LAYERS['metal1'], layer)
    shade = np.where(role('ring'), 185, shade)
    if opened is not None:
        shade *= 1.0 - AO_DARK * (1.0 - np.clip(opened, 0.0, 1.0))
    shade += wear * (22 * (texture.grain(points, 0.03, seed=151) - 0.5) + 8 * (texture.grain(points, 0.004, seed=153) - 0.5))
    shade += wear * WEATHER * weathered(points, normals, 241) * (canvas | strap)
    shade -= wear * 26 * np.clip(grime, 0, 1) * (0.5 + texture.grain(points, 0.012, seed=155))
    if dirt:
        down = marks['top'] - z
        shade -= dirt * soiled(points, canvas, strap, np.arctan2(x, y) * np.hypot(x, y), down, marks['top'] - hem_z)
    return np.clip(np.round(shade), texture.SHADES[0], texture.SHADES[1]).astype(int), layer, height


def normals_of(v, f, roles):
    """A unit normal per vertex, each role lit as its own surface."""
    normals = np.tile([0.0, 0.0, 1.0], (len(v), 1))
    for k in range(len(ROLES)):
        mine = roles == k
        if mine.any():
            used = np.unique(f[mine])
            normals[used] = export.vertex_normals(v, f[mine])[used]
    return normals


def model_text(name, neck, piece, weight):
    """The ASCII model of the neck part: the body's neck as a rigid mesh and the apron as a skin, each point weighted
    to `BONES` as `weight` has it (rows summing to one)."""
    v, f, uv, n = piece
    lines = headgear.model_text(name, neck, piece, bone=BONES[0]).split('\n')
    start = lines.index(f'node skin {name}h')
    at = start + lines[start:].index(f'  weights {len(v)}')
    rows = []
    for row in np.asarray(weight, float):
        kept = [(BONES[k], row[k]) for k in np.argsort(-row, kind='stable') if row[k] > 0]
        values = np.round([w for _, w in kept], 4)
        values[0] += round(1.0 - float(values.sum()), 4)
        rows.append('    ' + '  '.join(f'{bone} {value:.4f}' for (bone, _), value in zip(kept, values)))
    lines[at + 1:at + 1 + len(v)] = rows
    return '\n'.join(lines)


def laid_out(xatlas, v, f, twins):
    """(mapping, faces, uvs, inside): the apron laid out with its sheets' insides sharing their outsides' texture: the
    faces with all three corners inside a sheet are left out of the layout and take the texture coordinates of the
    outside face beside them, as new points; `inside` flags the laid faces that are such, painted by their twins."""
    inside_ids, outside_ids = twins
    twin = np.full(len(v), -1)
    twin[inside_ids] = outside_ids
    inner = (twin[f] >= 0).all(axis=1)
    mapping, laid, uvs, _ = texture.laid_out(xatlas, v, f[~inner], TEXELS)
    by_corners = {tuple(sorted(row)): k for k, row in enumerate(mapping[laid].tolist())}
    new_v, new_uv, new_f = [], [], []
    start = len(mapping)
    for face in f[inner]:
        k = by_corners[tuple(sorted(twin[face].tolist()))]
        corners = []
        for corner in face:
            at = laid[k][list(mapping[laid[k]]).index(twin[corner])]
            new_v.append(corner)
            new_uv.append(uvs[at])
            corners.append(start + len(new_v) - 1)
        new_f.append(corners)
    mapping = np.concatenate([mapping, np.asarray(new_v, int)])
    uvs = np.concatenate([uvs, np.asarray(new_uv, float).reshape(-1, 2)])
    faces = np.concatenate([laid, np.asarray(new_f, int).reshape(-1, 3)])
    return mapping, faces, uvs, np.arange(len(faces)) >= len(laid)


def beside(shade, layer, height_relief, skin):
    """(apron uv scale, neck uv place, (shades, layers), relief, rough): one 1,024 texture, the apron's maps (painted at
    `TEXELS` square) drawn into its top `APRON_ROWS` rows, the neck's skin in a `NECK_TEXELS` square below them."""
    from . import bodyskin
    side = TEXELS
    rows = (np.arange(APRON_ROWS) * TEXELS / APRON_ROWS).astype(int)  # the apron's rows, every one of its 1,024 drawn from
    shades = np.zeros((side, side), int)
    layers = np.zeros((side, side), int)
    relief_map = np.tile(np.array([0.5, 0.5, 1.0]), (side, side, 1))
    rough = np.full((side, side), texture.ROUGHNESS)
    shades[:APRON_ROWS], layers[:APRON_ROWS], relief_map[:APRON_ROWS] = shade[rows], layer[rows], height_relief[rows]
    rough[:APRON_ROWS] = ROUGH
    n = NECK_TEXELS
    shades[APRON_ROWS:, :n] = np.round(bodyskin.resized(skin['tint'][..., 0].astype(float), n)).astype(int)
    layers[APRON_ROWS:, :n] = bodyskin.resized(skin['tint'][..., 1], n, 'pick')
    relief_map[APRON_ROWS:, :n] = bodyskin.resized(skin['relief'], n, 'normal')
    given = np.asarray(skin['rough'], float)
    rough[APRON_ROWS:, :n] = given if given.ndim == 0 else bodyskin.resized(given, n)
    for target in (shades, layers):  # the strip beside the neck's square repeats its edge, so no seam bleeds black
        target[APRON_ROWS:, n:] = target[APRON_ROWS:, n - 1:n]
    neck_uv = np.asarray(skin['uv'], float) * np.array([n / side, n / side]) + np.array([0.0, APRON_ROWS / side])
    return np.array([1.0, APRON_ROWS / side]), neck_uv, (shades, layers), relief_map, rough


def write(xatlas, ascii_dir, resources, body, number, v, f, roles, marks, bones, neck_skin, wear=0.5, ao=None, dirt=0.0):
    """Lay out, paint and write the apron's neck part (`number`): returns (name, triangles). The neck's skin and the
    apron share one texture (`beside`); each sheet's inside shares its outside's texture (`laid_out`)."""
    normals = normals_of(v, f, roles)
    mapping, laid, uvs, inside = laid_out(xatlas, v, f, marks['twins'])
    side = TEXELS
    span = texture.texel_span(v[mapping], laid[~inside], uvs, side)
    covered, points, owner, opened = texels(v[mapping], laid[~inside], uvs, side, (np.ones(len(v)) if ao is None else ao)[mapping])
    face_normals = _unit(np.cross(*(v[mapping][laid[~inside][:, k]] - v[mapping][laid[~inside][:, 0]] for k in (1, 2))))
    face_roles = roles_of(f, roles, mapping, laid[~inside])
    shade, layer, height = paint(points.reshape(-1, 3), face_roles[np.maximum(owner, 0)].reshape(-1), face_normals[np.maximum(owner, 0)].reshape(-1, 3),
                                 marks, wear, opened.reshape(-1), dirt)
    shade, layer, height = (np.asarray(a).reshape(side, side) for a in (shade, layer, height))
    _, shade, layer = texture.spread(covered, shade, layer, passes=None)
    scale, neck_uv, tinted, image, rough = beside(np.round(shade).astype(int), layer, relief(height, covered, span), neck_skin)
    name = registry.model_name(body, 'neck', number)
    neck_bone = np.asarray(bones['neck_g'], float)
    require(np.linalg.det(neck_bone[:3, :3]) > 0, name + ': a mirrored bone would turn the part inside out')
    to_part = lambda p, ways: (export.to_bone(p, neck_bone), export.to_bone(ways, neck_bone, direction=True))
    neck_v, neck_n = to_part(neck_skin['v'], neck_skin['n'])
    piece_v, piece_n = to_part(v[mapping], normals[mapping])
    text = model_text(name, (neck_v, neck_skin['f'], neck_uv, neck_n), (piece_v, laid, uvs * scale, _unit(piece_n)), weights(v[mapping], bones))
    (Path(ascii_dir) / (name + '.mdl')).write_text(text, encoding='cp1252', newline='\n')
    (Path(ascii_dir) / (name + '.plt')).write_bytes(export.tint(*tinted))
    shutil.copyfile(Path(ascii_dir) / (name + '.plt'), Path(resources) / (name + '.plt'))
    shutil.copyfile(Path(ascii_dir) / (name + '.mdl'), Path(resources) / (name + '.mdl'))
    texture.write_relief(resources, name, image, rough=rough)
    return name, int(len(f))


def roles_of(f, roles, mapping, laid):
    """The role of each laid face: that of the face of `f` it was laid from (the same corners)."""
    by_corners = {tuple(sorted(row)): k for k, row in enumerate(np.asarray(f).tolist())}
    return np.array([roles[by_corners[tuple(sorted(row))]] for row in mapping[laid].tolist()], int)
