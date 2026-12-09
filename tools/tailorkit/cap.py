"""The street vendor's work cap, alone on the neck slot (user, 2026-12-05: the apron and belt go together on the belt
slot "so we can put the hat by itself on the neck slot").

A neck part keeps the body's own neck (`headgear`); the cap is a skin in it bound whole to the head bone, so it
turns and nods with the head. It is shaped on the head envelope of the body's race and gender (`headgear.envelope`,
the outer bounds of every published head, hair and all) drawn in to a head's size (`SNUG`; user 2026-12-05: "the
hat is way too big", hair clipping through it accepted for now): a ballcap's crown of six panels, `CLEAR` off that at its band and rounded over (`ROUND`) to a button on
top, its band low behind and high over the brow, and a curved bill in front tucked under the crown's edge (`TUCK`).
Inside the band a lining (`THICK` in) closes it, seen from under the bill.

Channels (`texture` layers): the crown and bill in the first cloth, the bill's underside and the front panel's
patch in the second, the adjustment strap behind in the first leather, the sweatband and lining in the second,
the strap's buckle and the panels' vent eyelets in the first metal. The neck's skin is the body's."""

import shutil
from pathlib import Path

import numpy as np

from tools.armorkit import export, headgear, registry, texture
from .tailor import SEAM_LINE, STITCHED, WEATHER, _band, _smooth, _stitches, _unit, weathered

ROLES = ('crown', 'lining', 'bill', 'under', 'button')
CLEAR = 0.004  # metres the crown stands off the head envelope as drawn in (`SNUG`)
SNUG = (0.72, 0.90)  # the envelope's radius and its height above the chin as shares: its outer bounds are the heads'
# hair (some 30 cm across), a cap sits on the skull (user 2026-12-05: "way too big", significant clipping accepted)
BAND = (0.78, 0.60, 0.68)  # where the band runs, as shares of the head's height above the chin (`SNUG`): over the brow, behind, at the sides; the bill above the eyes (client 2026-12-05: at 0.66 it hid them)
AROUND, UP = 48, 12  # the crown's grid: directions round, rows from the band to the top
THICK = 0.004  # metres the lining lies inside the crown
ROUND = 2.6  # the crown's profile from the band to the button, a superellipse's exponent: 2 an ellipse, more squarer
TUCK = 0.003  # metres the bill's back edge lies inside the crown (user 2026-12-05: "make it look like a ballcap")
GROWN = 1.15  # the whole cap's scale from its band (user 2026-12-05: "make the hat 10% larger", then 15%)
SINK = 0.05  # metres the rounded crown may lie inside the drawn-in envelope (`clears`): the hair clips through it, which
# the user accepted for now (2026-12-05: "accept significant hat clipping if needed")
BILL = (0.070, np.radians(80), 0.014, 0.006, 0.020)  # metres long at the middle, half its span round the head, its droop at the tip, thickness, and how far its sides curve down
BILL_GRID = (7, 21)  # rows out from the band, columns across
WIDTH = 0.96  # the bill's width as a share of the crown's across its sides
HUMAN = {'m': (0.097, 0.135), 'f': (0.086, 0.116)}  # metres: the Human cap's mean band radius and the Human neck's width, by gender
HEADROOM = 1.05  # a cap's band may be this much wider than the Human's scaled by the neck
BUTTON = (0.010, 0.004)  # metres: the button's radius and height
CAP_SHADE, UNDER_SHADE = 120, 110
TEXELS = 512


def _profile(row):
    """(radius(z, angle) -> metres, chin, top): the envelope stood `CLEAR` off, made a dome: in each direction never
    wider above than below, evened round, so the crown is a cap's and not the shape of any one head's hair."""
    radius, known, bottom = headgear.field(row)
    radius = radius * SNUG[0]
    levels = len(radius)
    ahead = headgear.DIRECTIONS // 4
    chin = bottom + float(np.flatnonzero(known[:, ahead]).min()) * headgear.LEVELS
    top = chin + SNUG[1] * (float(row['max'][2]) - chin)
    dome = radius.copy()
    for k in range(levels - 2, -1, -1):  # above, never wider than below: read downward, kept as the most above
        dome[k] = np.maximum(dome[k], dome[k + 1])
    dome = np.minimum(dome, radius.max(axis=0, keepdims=True))
    for _ in range(4):
        dome = (np.roll(dome, 1, axis=1) + 2 * dome + np.roll(dome, -1, axis=1)) / 4
    heights = bottom + (np.arange(levels) + 0.5) * headgear.LEVELS
    turns = (np.arange(headgear.DIRECTIONS) + 0.5) * 2 * np.pi / headgear.DIRECTIONS

    def at(z, angle):
        z, angle = np.broadcast_arrays(np.asarray(z, float), np.asarray(angle, float) % (2 * np.pi))
        column = np.interp(angle.ravel(), np.concatenate([turns - 2 * np.pi, turns, turns + 2 * np.pi]), np.tile(np.arange(headgear.DIRECTIONS), 3))
        low = np.floor(column).astype(int) % headgear.DIRECTIONS
        share = column - np.floor(column)
        left = np.array([np.interp(zz, heights, dome[:, c]) for zz, c in zip(z.ravel(), low)])
        right = np.array([np.interp(zz, heights, dome[:, (c + 1) % headgear.DIRECTIONS]) for zz, c in zip(z.ravel(), low)])
        return ((1 - share) * left + share * right).reshape(z.shape) + CLEAR
    return at, chin, top


def _band_z(angle, chin, top):
    """Height of the band in each direction (angle from +x; +y is straight ahead)."""
    forward = np.cos(np.asarray(angle) - np.pi / 2)  # 1 ahead, -1 behind
    lean = np.abs(forward) ** 1.5
    share = np.where(forward >= 0, BAND[2] + (BAND[0] - BAND[2]) * lean, BAND[2] + (BAND[1] - BAND[2]) * lean)
    return chin + share * (top - chin)


def largest(neck, female):
    """Metres: the widest a cap's band may be on average, by the body's own neck (`neck`, its part's vertices) against
    the Human's of its gender (`HUMAN`). A race's head envelope takes in every head's horns, tusks and hair, and a cap
    sized on it alone came out far too big on the Trolls and Orcs (user, 2026-12-06)."""
    band, width = HUMAN['f' if female else 'm']
    return band * float(np.ptp(np.asarray(neck, float)[:, 0])) / width * HEADROOM


def made(row, widest=None):
    """(vertices, faces, roles, marks) of the cap in the envelope's own head space (`headgear.field`'s axis), its band
    the whole cap drawn in about its band to `widest` (`largest`) on average where the envelope would make it wider."""
    at, chin, top = _profile(row)
    turn = np.arange(AROUND) * 2 * np.pi / AROUND
    band = _band_z(turn, chin, top)
    crown_top = top + CLEAR
    base = at(band, turn)
    shrink = 1.0 if widest is None or base.mean() <= widest else widest / float(base.mean())  # all of it, at the end
    rows = []
    for s in np.linspace(0.0, 0.97, UP):  # a ballcap's dome: upright from the band, rounded over to the button
        t = s * np.pi / 2
        z = band + (crown_top - band) * np.sin(t) ** (2 / ROUND)
        r = base * np.cos(t) ** (2 / ROUND)
        rows.append(np.stack([r * np.cos(turn), r * np.sin(turn), z], axis=1))
    outer = np.stack(rows)  # (UP, AROUND, 3)
    tip = np.array([0.0, 0.0, crown_top])
    below = np.zeros_like(outer)
    below[..., 2] = band.mean() - 0.10  # out of the crown: from a point on the axis below it
    inner = outer - THICK * _unit(outer - below)
    v, f, roles = [], [], []

    def add(points):
        start = sum(len(p) for p in v)
        v.append(np.asarray(points, float).reshape(-1, 3))
        return start + np.arange(len(v[-1]))

    def grid(ids, role, flip=False, wrap=True):
        rows_, cols = ids.shape
        for r in range(rows_ - 1):
            for c in range(cols if wrap else cols - 1):
                a, b, c2, d = ids[r, c], ids[r, (c + 1) % cols], ids[r + 1, (c + 1) % cols], ids[r + 1, c]
                tri = [(a, b, c2), (a, c2, d)]
                f.extend([t[::-1] for t in tri] if flip else tri)
                roles.extend([ROLES.index(role)] * 2)
    o = add(outer).reshape(UP, AROUND)
    i_ = add(inner).reshape(UP, AROUND)
    top_o, top_i = add(tip[None])[0], add((tip - [0, 0, THICK])[None])[0]
    grid(o, 'crown')
    grid(i_, 'lining', flip=True)
    for k in range(AROUND):  # the top, closed round its pole
        j = (k + 1) % AROUND
        f.extend([(o[-1, k], o[-1, j], top_o), (i_[-1, j], i_[-1, k], top_i)])
        roles.extend([ROLES.index('crown'), ROLES.index('lining')])
    grid(np.stack([i_[0], o[0]]), 'lining')  # the band's edge
    # the bill: from the band in front, out and down, its tip rounded, its sides curving down
    rows_out, columns = BILL_GRID
    length, half, droop, thick, curve = BILL
    across = np.linspace(-1.0, 1.0, columns)
    angle = np.pi / 2 + across * half
    root_z = _band_z(angle, chin, top) + thick  # its underside flush with the crown's edge
    root_r = at(_band_z(angle, chin, top), angle) - TUCK  # its back edge just inside the crown: no step where they meet
    # its outline a half ellipse ahead of the crown, `length` out at the middle and no wider than the crown's sides, so
    # its sides run into the crown at a slant and do not stand out past it (user 2026-12-05: "where the bill connects
    # to the hat on the sides, make it look like a ballcap"); its tips end on the crown
    wide = WIDTH * min(at(_band_z(np.array([0.0, np.pi]), chin, top), np.array([0.0, np.pi])))
    ahead = root_r[columns // 2] + TUCK + length
    edge = 1.0 / np.sqrt(np.cos(angle) ** 2 / wide ** 2 + np.sin(angle) ** 2 / ahead ** 2)
    reach = np.maximum(edge - root_r - TUCK, 0.0) * (1.0 - np.abs(across) ** 8) + TUCK
    out = np.linspace(0.0, 1.0, rows_out)[:, None]
    r = root_r[None] + reach[None] * out
    share = reach[None] / length  # where the bill is short (its sides) it bends down as little: no flaps below the crown
    z = root_z[None] - (droop * out ** 1.6 + curve * across[None] ** 2 * out) * share
    top_sheet = np.stack([r * np.cos(angle)[None], r * np.sin(angle)[None], z], axis=-1)
    under_sheet = top_sheet - np.array([0.0, 0.0, thick])
    bt, bu = add(top_sheet).reshape(rows_out, columns), add(under_sheet).reshape(rows_out, columns)
    grid(bt, 'bill', wrap=False)
    grid(bu, 'under', flip=True, wrap=False)
    for a_, b_ in ((bt[-1], bu[-1]), (bu[:, 0], bt[:, 0]), (bt[:, -1], bu[:, -1])):  # its edge
        grid(np.stack([a_, b_]), 'bill', wrap=False)
    # the button on top
    ring = np.arange(10) * 2 * np.pi / 10
    base = np.stack([BUTTON[0] * np.cos(ring), BUTTON[0] * np.sin(ring), np.full(10, crown_top - 0.001)], axis=1)
    b0 = add(base)
    b1 = add(base * [0.7, 0.7, 1] + [0, 0, BUTTON[1]])
    bc = add([[0.0, 0.0, crown_top - 0.001 + BUTTON[1] * 1.15]])[0]
    grid(np.stack([b0, b1]), 'button')
    for k in range(10):
        f.append((b1[k], b1[(k + 1) % 10], bc))
        roles.append(ROLES.index('button'))
    v = np.concatenate(v)
    pivot = np.array([0.0, 0.0, band.mean()])
    v = pivot + (v - pivot) * GROWN * shrink  # grown from its band on the head's axis: it sits as high, all of it larger
    f = np.asarray(f, int)
    roles = np.asarray(roles, int)
    # wound out: each face turned away from the cap's middle, but the lining's and the bill's underside, toward it
    middle = np.array([0.0, 0.0, (band.mean() + crown_top) / 2])
    normal = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    away = np.einsum('ij,ij->i', normal, v[f].mean(axis=1) - middle) > 0
    want = ~np.isin(roles, [ROLES.index('lining')])
    bill = np.isin(roles, [ROLES.index('bill'), ROLES.index('under')])
    centre_bill = pivot + (top_sheet.reshape(-1, 3).mean(axis=0) - [0, 0, thick / 2] - pivot) * GROWN * shrink
    away = np.where(bill, np.einsum('ij,ij->i', normal, v[f].mean(axis=1) - centre_bill) > 0, away)
    want = np.where(bill, True, want)
    # the bill's top up and its underside down, by their own normals: a drooping sheet 6 mm thick has its middle above
    # some of its underside, which turned those faces in and left the bill clear from below (user, 2026-12-06)
    flat = bill & (np.abs(normal[:, 2]) > 0.5 * np.linalg.norm(normal, axis=1))
    away = np.where(flat, normal[:, 2] > 0, away)
    want = np.where(flat, roles == ROLES.index('bill'), want)
    f = np.where((away != want)[:, None], f[:, ::-1], f)
    marks = {'chin': chin, 'top': crown_top, 'front': np.pi / 2, 'drawn in': shrink, 'pivot': float(band.mean())}
    return v, f, roles, marks


def paint(points, roles, normals, marks, wear=0.5):
    """(shade, layer, height) per texel of the cap."""
    from tools.armorkit import texture as tex
    n = len(points)
    role = lambda name: roles == ROLES.index(name)
    shade = np.full(n, float(CAP_SHADE))
    layer = np.full(n, export.LAYERS['cloth1'])
    height = 0.00008 * tex.grain(points * np.array([1.0, 1.0, 3.0]), 0.0012, seed=301)
    shade += 8 * (tex.grain(points, 0.004, seed=303) - 0.5)
    angle = np.arctan2(points[:, 1], points[:, 0]) % (2 * np.pi)
    crown = role('crown')
    # six panels: seams with a stitch either side, one straight down the front
    panel = np.mod(angle - np.pi / 2, np.pi / 3)
    seam = np.minimum(panel, np.pi / 3 - panel) * np.hypot(points[:, 0], points[:, 1])
    shade -= SEAM_LINE * crown * _band(seam, 0.0006)
    shade -= STITCHED * crown * _stitches(np.abs(seam) - 0.003, points[:, 2])
    # vent eyelets: one high on each panel
    for k in range(6):
        middle = np.pi / 2 + np.pi / 6 + k * np.pi / 3
        hole = crown & (np.abs(np.mod(angle - middle + np.pi, 2 * np.pi) - np.pi) * 0.11 < 0.004) & (np.abs(points[:, 2] - (marks['top'] - 0.05)) < 0.004)
        layer = np.where(hole, export.LAYERS['metal1'], layer)
        shade = np.where(hole, 150, shade)
    # the front panel's patch: a red badge with a light ring and a dark mark in its middle
    ahead = np.abs(np.mod(angle - np.pi / 2 + np.pi, 2 * np.pi) - np.pi)
    up = points[:, 2] - (marks['top'] - 0.085)
    across = ahead * 0.13
    patch = crown & (np.hypot(across / 0.034, up / 0.024) < 1.0)
    layer = np.where(patch, export.LAYERS['cloth2'], layer)
    shade = np.where(patch, 150 - 60 * (np.abs(np.hypot(across / 0.034, up / 0.024) - 0.75) < 0.06) - 70 * (np.hypot(across, up) < 0.008), shade)
    height += 0.0004 * patch
    # the adjustment strap behind, over the opening, with a buckle
    behind = np.abs(np.mod(angle - 3 * np.pi / 2 + np.pi, 2 * np.pi) - np.pi) * 0.13
    band_z = _band_z(angle, marks['chin'], marks['top'])
    over = points[:, 2] - band_z
    opening = crown & (behind < 0.030) & (over < 0.032)
    shade = np.where(opening, 40, shade)  # the hair seen through the opening: dark
    strap = crown & (behind < 0.034) & (over > 0.004) & (over < 0.016)
    layer = np.where(strap, export.LAYERS['leather1'], layer)
    shade = np.where(strap, 120, shade)
    buckle = strap & (np.abs(behind - 0.012) < 0.005)
    layer = np.where(buckle, export.LAYERS['metal1'], layer)
    shade = np.where(buckle, 190, shade)
    # the bill: stitched rows along it; its underside the second cloth, the lining and sweatband the second leather
    bill = role('bill')
    shade -= STITCHED * bill * (normals[:, 2] > 0.3) * _stitches(np.mod(np.hypot(points[:, 0], points[:, 1]) - 0.12, 0.008) - 0.004, angle * 0.13)
    layer = np.where(role('under'), export.LAYERS['cloth2'], layer)
    shade = np.where(role('under'), UNDER_SHADE, shade)
    layer = np.where(role('lining'), export.LAYERS['leather2'], layer)
    shade = np.where(role('lining'), 80, shade)
    shade = np.where(role('button'), CAP_SHADE - 10, shade)
    # worn: faded on top, sweat and grime at the band and along the bill's edge
    shade += wear * WEATHER * weathered(points, normals, 311) * ~role('lining')
    shade -= wear * 30 * crown * (1 - _smooth(0.0, 0.03, over)) * (tex.grain(points, 0.01, seed=313) > 0.45)
    return np.clip(shade, 0, 255), layer, height


def write(xatlas, ascii_dir, resources, body, number, row, bones, neck_skin, wear=0.5):
    """Lay out, paint and write the cap's neck part (`number`): (name, triangles, gate failures)."""
    v, f, roles, marks = made(row, largest(neck_skin['v'], body[1] == 'f'))
    mapping, faces, uvs, side = texture.laid_out(xatlas, v, f, TEXELS)
    mapped = v[mapping]
    face_roles = roles
    from .tailor import texels
    covered, points, owner, opened = texels(mapped, faces, uvs, side, np.ones(len(mapped)))
    face_normals = _unit(np.cross(mapped[faces[:, 1]] - mapped[faces[:, 0]], mapped[faces[:, 2]] - mapped[faces[:, 0]]))
    shade, layer, height = paint(points.reshape(-1, 3), face_roles[np.maximum(owner, 0)].reshape(-1), face_normals[np.maximum(owner, 0)].reshape(-1, 3), marks, wear)
    shade, layer, height = (a.reshape(side, side) for a in (shade, layer, height))
    _, shade, layer = texture.spread(covered, shade, layer, passes=None)
    span = texture.texel_span(mapped, faces, uvs, side)
    from .tailor import relief
    piece = {'uv': uvs, 'rgb': np.zeros((side, side, 3)), 'relief': relief(height, covered, span)}
    piece_uv, neck_uv, tint, relief_map, rough = headgear.beside_neck(piece, (shade, layer), neck_skin, limit=1024)
    name = registry.model_name(body, 'neck', number)
    neck_bone = np.asarray(bones['neck_g'], float)
    worn = headgear.in_body(mapped, row, bones['head_g'])
    to_part = lambda p, n: (export.to_bone(p, neck_bone), export.to_bone(n, neck_bone, direction=True))
    neck_v, neck_n = to_part(neck_skin['v'], neck_skin['n'])
    cap_v, cap_n = to_part(worn, export.vertex_normals(worn, faces))
    text = headgear.model_text(name, (neck_v, neck_skin['f'], neck_uv, neck_n), (cap_v, faces, piece_uv, cap_n))
    (Path(ascii_dir) / (name + '.mdl')).write_text(text, encoding='cp1252', newline='\n')
    (Path(ascii_dir) / (name + '.plt')).write_bytes(export.tint(*tint))
    shutil.copyfile(Path(ascii_dir) / (name + '.plt'), Path(resources) / (name + '.plt'))
    from .tailor import write_relief
    write_relief(resources, name, relief_map, rough=rough)
    failures = clears(v, f, roles, row, marks['drawn in'], marks['pivot'])  # read as the cap was before it was drawn in
    return name, int(len(faces)), failures


def clears(v, f, roles, row, shrink=1.0, pivot=0.0):
    """Gate failures: any point of the cap's outside (all but its lining, which the crown covers) nearer the head's
    axis than the envelope drawn in (`SNUG`) there by more than `SINK`: the hair's clipping through is accepted, a cap
    sunk into the head is not. A cap `made` drew in (its marks' `drawn in` about `pivot`) is read as it was before."""
    radius, known, bottom = headgear.field(row)
    radius = radius * SNUG[0]
    chin = bottom + float(np.flatnonzero(known[:, headgear.DIRECTIONS // 4]).min()) * headgear.LEVELS
    row = dict(row, max=[*row['max'][:2], chin + SNUG[1] * (float(row['max'][2]) - chin)])
    v = v[np.unique(f[roles != ROLES.index('lining')])]
    v = np.array([0.0, 0.0, pivot]) + (v - [0.0, 0.0, pivot]) / shrink  # the cap as it was before `made` drew it in
    angle = np.arctan2(v[:, 1], v[:, 0]) % (2 * np.pi)
    level = np.floor((v[:, 2] - bottom) / headgear.LEVELS).astype(int)  # below the envelope's bottom is no level of it
    column = (angle / (2 * np.pi) * headgear.DIRECTIONS).astype(int) % headgear.DIRECTIONS
    inside = (level >= 0) & (level < len(radius)) & (v[:, 2] <= float(row['max'][2]))  # above the envelope's top nothing is to clear
    short = np.where(inside, radius[np.clip(level, 0, len(radius) - 1), column] - np.hypot(v[:, 0], v[:, 1]), -1.0)
    short = np.where(known[np.clip(level, 0, len(radius) - 1), column], short, -1.0)
    worst = float(short.max())
    return [f'the cap stands up to {worst * 100:.1f} cm inside the head envelope'] if worst > SINK else []
