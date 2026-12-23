"""The bib apron (2026-12-05), as the street vendor's design has it: a canvas apron, its bib over the shirt's front, its skirt hung from the
waist to above the knees, its strap round the back of the neck over the hood, a permit badge clipped to the bib. It
is one skin, weighted to the chest above the waist and to the pelvis and both thighs below it, so it follows the legs
as they move and does not stand rigid through them. It rides on the belt slot with the utility belt (`write_belt`,
user 2026-12-05: the neck slot is left to headgear). Shipped as ASCII: the command-line compiler refuses a skin.

Channels as the apron paints them: the canvas in the first cloth, the red stripe above the hem in the second, the
strap in the first leather, the badge's card in the second, the strap's rings in the first metal and the badge's clip
in the second; on the belt part they are shared out with the belt's (`BELT_CHANNELS`).

A design (`design`) may have it in leather, its straps crossed behind, with patch pockets, or without its stripe, badge
or bow (the bartender's, 2026-12-09); a leather apron is painted in the first leather (`LEATHER_CHANNELS`)."""

import shutil
from pathlib import Path

import numpy as np

from tools.armorkit import export, headgear, lanyard, registry, texture
from tools.armorkit.registry import require
from .tailor import (AO_DARK, ROUGH, SEAM_LINE, SHADE, STITCHED, WEATHER, Builder, taut, weathered, _band, _ridge, _round, _smooth, _stitches,
                     _unit, apron_wave, relief, rounded_box, soiled, texels, write_relief)

ROLES = ('skirt', 'bib', 'edge', 'strap', 'badge', 'clip', 'ring', 'band', 'tie', 'knot')  # appended only
SPAN = np.radians(70)  # the skirt wraps this far either side of the front
HEM = 0.92  # of the thigh, from the hip joint to the knee: where the skirt's hem hangs
ROWS, COLUMNS = 18, 32  # the skirt's grid
BIB_ROWS, BIB_COLUMNS = 13, 14
BIB = (0.105, 0.135, 0.095)  # metres: the bib's half width at its top and at the waist, and its top below the neck's plane
THICK = 0.003
OFF = 0.006  # metres the canvas lies off what is worn
FLARE = 0.03  # metres the hem stands further out than the skirt's top
FOLD = 0.024  # metres its folds stand out at the hem: canvas hangs in deep, uneven folds
OVERLAP = 0.010  # metres the bib runs down past the waist, and the skirt up past it, both under the belt
STRAP = (0.022, 0.003, 0.003)  # metres: the neck strap's width, thickness and how far it lies off what it crosses
STRAP_FROM = np.radians(52)  # round the neck from the front where it leaves the shoulders for the bib's corners
RING = (0.016, 0.016, 0.004)  # metres: the strap's rings at the bib's top corners
SLIDER = (0.13, (0.030, 0.020, 0.006))  # a crossback strap's slider buckle: metres up the strap from the bib, its size
RING_ABOVE = 0.004  # metres a ring stands above the bib's top
LEATHER_DARK = 35  # shades a leather apron is drawn below canvas: the palette's brown rows read light (khaki) at canvas's
# shades, chocolate this much lower (bartender client check, 2026-12-09)
LEATHER_FOLD = 0.35  # leather hangs in shallower folds than canvas: this much of `FOLD`
CROSS = (0.55, 0.075, 40)  # a crossback strap: how far out over the shoulder from the neck toward the shoulder joint, how far
# past the spine it ends at the waist, and its points
POCKETS = {'chest': (0.045, 0.030, 0.070, 0.085), 'hip': (np.radians(32), 0.045, 0.13, 0.14)}  # (middle across, top below the bib's
# top or the waist, width, height) in metres; a hip pocket's middle is an angle round the waist from the front
BADGE = (0.054, 0.078, 0.0025)  # metres: the permit's card, wide, tall and thick
BADGE_AT = (-0.055, 0.045)  # metres: its middle across the bib (body left is -x) and its top below the bib's
CLIP = (0.014, 0.022, 0.005)
STRIPE = (0.055, 0.024)  # metres: the red stripe's bottom above the hem, and its width
TEXELS = 1024  # the belt part's texture, the apron and the belt laid out on it together
# texture, and its inside laid out apart from its outside, the apron was drawn blurred (user, 2026-12-05)
HEM_WAVE = 0.016  # metres its hem hangs lower under a fold than between two
BONES = ('torso_g', 'pelvis_g', 'lthigh_g', 'rthigh_g')
LEGS_TAKE = 0.97  # of the skirt's hold the thighs take, `LEGS_FROM` below the hip and on down; the pelvis the rest
LEGS_FROM = 0.30  # of the thigh, from the hip joint toward the knee: within it the thighs take over from the pelvis (sitting, at half
# the thighs came through the skirt, 2026-12-05)
LEGS_APART = 0.12  # of the distance between the hips: how soft the change from one thigh to the other across the middle
HOLD_ROWS = (-0.45, 0.95)  # of the thigh, from the hip joint (0) to the knee (1): the heights of `HOLD`'s first and last rows
HOLD_ROUND = np.radians(75)  # either side of the front: its last column
HOLD_BACK = (np.radians(85), np.radians(110))  # round from the front, past the skirt's sides, it gives way to `LEGS_TAKE` (the ties)
# How the skirt is held, rows down it and columns from the front round to the wearer's right: the pelvis's share, the
# right thigh's and the left's (mirrored on the left). Found by descent over the 4 bones (2026-12-10): the skirt posed
# standing, walking, running, arms up, sitting, crouching and fighting on six bodies, kept outside the trousers, near
# the lap and little stretched. Each thigh taking its whole side from `LEGS_FROM` below the hip, the hem stood 10 cm
# off the lap sitting and the sides came out behind crouching; it lies on the lap with the thighs taking over at the hip.
HOLD = tuple(np.array(rows) for rows in ((  # the pelvis
    (1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00),
    (1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00),
    (0.89, 0.88, 0.74, 0.50, 0.22, 0.28, 0.42),
    (0.69, 0.44, 0.17, 0.01, 0.00, 0.00, 0.00),
    (0.07, 0.00, 0.00, 0.00, 0.00, 0.03, 0.07),
    (0.00, 0.00, 0.00, 0.00, 0.01, 0.07, 0.09),
    (0.03, 0.00, 0.00, 0.00, 0.05, 0.08, 0.10),
    (0.11, 0.04, 0.02, 0.05, 0.06, 0.09, 0.10),
    (0.13, 0.07, 0.05, 0.05, 0.06, 0.09, 0.12),
    (0.15, 0.15, 0.10, 0.09, 0.10, 0.12, 0.14)), (  # the right thigh
    (0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00),
    (0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00),
    (0.06, 0.12, 0.24, 0.34, 0.37, 0.37, 0.33),
    (0.15, 0.45, 0.67, 0.81, 0.82, 0.84, 0.88),
    (0.47, 0.73, 0.83, 0.87, 0.88, 0.86, 0.85),
    (0.50, 0.81, 0.91, 0.93, 0.93, 0.88, 0.87),
    (0.48, 0.82, 0.90, 0.93, 0.91, 0.89, 0.87),
    (0.44, 0.78, 0.87, 0.89, 0.91, 0.88, 0.88),
    (0.43, 0.73, 0.85, 0.89, 0.90, 0.87, 0.86),
    (0.42, 0.62, 0.76, 0.82, 0.85, 0.84, 0.83)), (  # the left thigh
    (0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00),
    (0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00),
    (0.06, 0.00, 0.02, 0.16, 0.41, 0.35, 0.25),
    (0.15, 0.11, 0.16, 0.19, 0.18, 0.16, 0.12),
    (0.47, 0.27, 0.17, 0.13, 0.12, 0.10, 0.08),
    (0.50, 0.19, 0.09, 0.07, 0.06, 0.05, 0.05),
    (0.48, 0.18, 0.10, 0.07, 0.04, 0.03, 0.03),
    (0.44, 0.18, 0.10, 0.06, 0.04, 0.03, 0.02),
    (0.43, 0.19, 0.10, 0.06, 0.04, 0.03, 0.03),
    (0.42, 0.24, 0.13, 0.09, 0.05, 0.04, 0.03))))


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


def made(bones, worn, chest, cut=None):
    """(vertices, faces, roles, marks) of the bib apron in body space over `worn` ((vertices, faces) of the shirt with
    its hood, the trousers' pelvis and thighs) and `chest` (the shirt's chest part, {'v', 'f', 'role'}, whose hood
    the strap goes over); `marks` what painting reads: the waist, the hem round the skirt, the bib's outline. `cut` is
    the design's apron (`design`, the street vendor's by default): its material (leather hangs stiffer, `LEATHER_FOLD`),
    its straps round the neck or crossed behind (`crossback`), its pockets, badge and bow."""
    from . import design, tailor, utility
    cut = design.DEFAULTS['apron']['bib apron'] if cut is None else cut
    fold_depth = FOLD * (LEATHER_FOLD if cut['material'] == 'leather' else 1.0)
    centre = np.asarray(bones['belt_g'], float)[:3, 3]
    pivot = np.asarray(bones['neck_g'], float)[:3, 3]
    hip, knee = float(np.asarray(bones['lthigh_g'])[2, 3]), float(np.asarray(bones['lshin_g'])[2, 3])
    waist = centre[2]
    room = max((waist - knee) / utility.TOWEL_LEG, 1.0) ** 2 if cut['material'] == 'leather' else 1.0  # a Troll's thighs swing wider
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
    reach = reach + fold_depth * share ** 1.5 * wave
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
    # bridged across each row (between the breasts), not from the rows below: taking the bust's front, the top's
    # corners stood off the upper chest and came through a jacket worn over it (pfh0, 2026-12-08)
    padded = np.pad(front, ((0, 0), (1, 1)), mode='edge')
    front = np.max([padded[:, 1 + dc:1 + dc + BIB_COLUMNS] for dc in (-1, 0, 1)], axis=0)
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
    if cut['straps'] == 'crossback':
        for corner, side in zip(corners, (1.0, -1.0)):
            path, outward = crossed(corner, side, bones, worn)
            _swept(build, path, pivot, 'strap', outward=outward)
            _slider(build, path, outward)
    else:
        _neck_strap(build, corners, pivot, chest, worn)
    for corner in corners:  # a ring where the strap meets each corner, mostly over the bib: standing 1 cm above its top,
        # where the chest falls back, it came through a jacket worn over it (pfh0, 2026-12-08)
        v, f = rounded_box(corner + np.array([RING[0] / 2, 0.0, RING_ABOVE]), np.array([-1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]),
                           np.array([0.0, 1.0, 0.0]), RING, 0.004, middle=False, steps=1)
        _wound(build, build.add_points(v)[f], ['ring'] * len(f))
    column = np.argmin(np.abs(xs[0] - (centre[0] + BADGE_AT[0])))
    row = np.argmin(np.abs(zs - (bib_top - BADGE_AT[1])))
    face_y = float(outer[max(row - 1, 0):row + 3, max(column - 1, 0):column + 2, 1].max()) + 0.0008
    top_left = np.array([centre[0] + BADGE_AT[0] + BADGE[0] / 2, face_y, bib_top - BADGE_AT[1]])
    if cut['badge']:  # the permit badge, clipped to the bib's left side
        v, f = rounded_box(top_left, np.array([-1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]), np.array([0.0, 1.0, 0.0]), BADGE, 0.004, middle=False, steps=1)
        _wound(build, build.add_points(v)[f], ['badge'] * len(f))
        clip_at = np.array([centre[0] + BADGE_AT[0] + CLIP[0] / 2, face_y + BADGE[2] * 0.5, bib_top - BADGE_AT[1] + CLIP[1] * 0.55])
        v, f = rounded_box(clip_at, np.array([-1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]), np.array([0.0, 1.0, 0.0]), CLIP, 0.002, middle=False, steps=1)
        _wound(build, build.add_points(v)[f], ['clip'] * len(f))
    sheets = build.mesh()
    # over the bib and the skirt, not over a crossback strap's end: that goes behind it (`_under_band`)
    covered = sheets[1][np.asarray(sheets[2]) != build.roles.index('strap')] if cut['straps'] == 'crossback' else sheets[1]
    tie_knot = waistband(build, centre, waist, tailor.joined([worn, (sheets[0], covered)]), bow=cut['bow'], tight=cut['straps'] == 'crossback')
    v, f, role = build.mesh()
    inside, outside = (np.concatenate(side) for side in zip(*build.twins))
    marks = {'twins': (inside, outside), 'waist': waist, 'centre': centre, 'hem': hem_line, 'top': top, 'bib_top': bib_top, 'bib': (zs, half),
             'badge': (top_left, BADGE), 'knot': tie_knot, 'cut': cut, 'room': room, 'pockets': pockets(cut, bib_top, waist, half)}
    return v, f, role, marks


def crossed(corner, side, bones, worn):
    """(path, outward): a crossback strap's path from a bib corner (`side` +1 the wearer's right): up over that shoulder, down the back
    across the spine to the other side's waist, every point laid on what is worn from outside (over the shoulder from
    above, front and back from before and behind) and kept `STRAP[2]` off it."""
    pivot = np.asarray(bones['neck_g'], float)[:3, 3]
    centre = np.asarray(bones['belt_g'], float)[:3, 3]
    shoulder = np.asarray(bones['rbicep_g' if side > 0 else 'lbicep_g'], float)[:3, 3]
    over_x = pivot[0] + CROSS[0] * (shoulder[0] - pivot[0])
    top = shoulder[2] + 0.15
    waypoints = np.array([corner, [over_x, pivot[1] + 0.05, corner[2] + 0.06], [over_x, pivot[1], top], [over_x, pivot[1] - 0.06, corner[2] + 0.02],
                          [centre[0] - side * CROSS[1], centre[1] - 0.15, centre[2] - 0.004]])  # under the belt
    lengths = np.linalg.norm(np.diff(waypoints, axis=0), axis=1)
    at = np.concatenate([[0.0], np.cumsum(lengths)])
    path = np.stack([np.interp(np.linspace(0.0, at[-1], CROSS[2]), at, waypoints[:, k]) for k in range(3)], axis=1)
    # each point laid on what is worn along the way toward the torso's axis a little below it: from above over the
    # shoulder, from in front and behind lower down
    axis = np.column_stack([np.full(len(path), pivot[0]), np.full(len(path), pivot[1]), np.minimum(path[:, 2], shoulder[2]) - 0.12])
    axis[:, 0] = path[:, 0] * 0.6 + pivot[0] * 0.4
    ways = _unit(axis - path)
    # down the back, below the shoulder, straight from behind: aimed at the neck's axis, which lies near a broad back's surface, the strap was
    # turned on its edge or laid inside the shirt (Trolls, Orcs, Dwarves, 2026-12-09)
    crest = int(np.argmax(path[:, 2]))
    behind = np.where(np.arange(len(path)) > crest, np.clip((shoulder[2] - 0.01 - path[:, 2]) / 0.08, 0.0, 1.0), 0.0)[:, None]
    ways = _unit((1 - behind) * ways + behind * np.array([0.0, 1.0, 0.0]))
    origins = path - 0.5 * ways
    distance, _ = lanyard.hits(origins, ways, *worn)
    laid = origins + (np.where(np.isfinite(distance), distance, 0.5) - STRAP[2] - STRAP[1])[:, None] * ways
    laid[0] = corner
    met = np.isfinite(distance) | (np.arange(len(path)) == 0)  # a point over nothing is drawn between those that lie on it
    laid = np.stack([np.interp(np.arange(len(path)), np.flatnonzero(met), laid[met, k]) for k in range(3)], axis=1)
    outward = -ways
    outward[0] = [0.0, 1.0, 0.0]  # at the corner it lies on the bib's face
    for _ in range(6):
        outward[1:-1] = (outward[:-2] + 2 * outward[1:-1] + outward[2:]) / 4
    return _under_band(_cleared(_evened(laid, rounds=6), outward, worn), outward, worn, centre[2]), outward


UNDER_BAND = (0.001, 0.055)  # metres a crossback strap lies off what is worn behind the waistband, and over the waist from where it eases in to it


def _under_band(path, outward, worn, waist):
    """A crossback strap's `path` drawn in to what is worn where it goes behind the waistband, at the height `waist`. Laid
    clear of it with both its edges, as it is up the back, it stood 1.2 cm off the small of the back there, and the
    waistband and the belt laid over it stood off with it (the Large Orc male, 2026-12-22)."""
    path, reach = np.array(path, float), 0.3
    ways = _unit(outward)
    distance, _ = lanyard.hits(path + reach * ways, -ways, *worn)
    off = np.where(np.isfinite(distance), distance - reach, 0.0)  # how far each point stands off the cloth under it
    t = np.clip((waist + UNDER_BAND[1] - path[:, 2]) / (UNDER_BAND[1] - WAISTBAND[0] / 2 - 0.004), 0.0, 1.0)
    t[:int(np.argmax(path[:, 2])) + 1] = 0.0  # down the back alone, not where it starts at the bib
    return path - (t * t * (3 - 2 * t) * np.maximum(off - UNDER_BAND[0], 0.0))[:, None] * ways


def _cleared(path, outward, worn, rounds=3, reach=0.3):
    """A strap's `path` brought out along `outward` wherever evening it, or the width of the strap, sank it into what is
    worn (a Troll's broad back hid both straps, 2026-12-09); its first point, at the bib, is kept."""
    path = np.array(path, float)
    outward = _unit(outward)  # averaged along the strap they come out shorter, and `hits` reads true metres: the strap floated
    for _ in range(rounds):
        across = _unit(np.cross(_unit(np.gradient(path, axis=0)), outward))
        sunk = np.zeros(len(path))
        for share in (-0.5, 0.0, 0.5):
            origins = path + share * STRAP[0] * across + reach * outward
            distance, _ = lanyard.hits(origins, -outward, *worn)
            sunk = np.maximum(sunk, np.where(np.isfinite(distance), reach - distance + STRAP[2], 0.0))
        sunk[0] = 0.0
        padded = np.pad(sunk, 1, mode='edge')
        sunk = np.maximum(sunk, (padded[:-2] + 2 * sunk + padded[2:]) / 4)
        sunk[0] = 0.0
        path = path + sunk[:, None] * outward
    return path


def _slider(build, path, outward):
    """A steel slider buckle on a crossback strap `SLIDER[0]` up it from the bib, standing round the strap."""
    at, size = SLIDER[0], np.asarray(SLIDER[1], float)
    along = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    k = int(np.clip(np.searchsorted(along, at), 1, len(path) - 2))
    up = _unit(path[k + 1] - path[k - 1])
    out = _unit(outward[k] - (outward[k] @ up) * up)
    right = _unit(np.cross(up, out))
    corner = path[k] + up * size[1] / 2 - right * size[0] / 2 - out * (size[2] - STRAP[1] - 0.0015)
    v, f = rounded_box(corner, right, up, out, size, 0.002, middle=False, steps=1)
    _wound(build, build.add_points(v)[f], ['ring'] * len(f))


def pockets(cut, bib_top, waist, half):
    """The apron's patch pockets as painting reads them: [(where, middle across, top, width, height)], `where` 'bib'
    (across from the middle, heights in body space) or 'skirt' (across as an angle round the waist)."""
    out = []
    if 'chest' in cut['pockets']:
        out += [('bib', sign * POCKETS['chest'][0], bib_top - POCKETS['chest'][1], *POCKETS['chest'][2:]) for sign in (-1.0, 1.0)]
    if 'hip' in cut['pockets']:
        out += [('skirt', sign * POCKETS['hip'][0], waist - POCKETS['hip'][1], *POCKETS['hip'][2:]) for sign in (-1.0, 1.0)]
    return out


def _neck_strap(build, corners, pivot, chest, worn):
    """The strap: from the right corner up over the shoulder, round the back of the neck over the hood, down to the left."""
    from . import tailor
    hooded = (chest['role'] == tailor.ROLES.index('hood')).any()  # over the hood, or without one the collar (user, 2026-12-07)
    hood_v = chest['v'][np.unique(chest['f'][chest['role'] == tailor.ROLES.index('hood' if hooded else 'collar')])]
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


def _evened(path, rounds=4):
    """A strap's path evened, its ends held: no kinks where its pieces meet."""
    path = np.array(path, float)
    for _ in range(rounds):
        path[1:-1] = (path[:-2] + 2 * path[1:-1] + path[2:]) / 4
    return path


def _swept(build, path, pivot, role, width=STRAP[0], thick=STRAP[1], closed=False, outward=None):
    """Add a flat band along `path`: `width` wide across the way it runs, `thick` out from the neck's or waist's axis
    through `pivot` (or along `outward`, per point: a strap over the shoulder lies flat on its top); `closed`, a loop,
    its last point joined to its first."""
    path = np.asarray(path, float)
    tangent = _unit(np.roll(path, -1, axis=0) - np.roll(path, 1, axis=0)) if closed else _unit(np.gradient(path, axis=0))
    if outward is not None:
        out = _unit(np.asarray(outward, float))
    else:
        out = path - pivot
        out[:, 2] = 0.0
        out = _unit(out)
    across = _unit(np.cross(tangent, out))
    out = _unit(np.cross(across, tangent))
    half = width / 2
    corners = [path - half * across, path + half * across, path + half * across + thick * out, path - half * across + thick * out]
    numbered = [build.add_points(c) for c in corners]
    faces = []
    n = len(path)
    steps = [(i, (i + 1) % n) for i in range(n if closed else n - 1)]
    for a, b in zip(numbered, numbered[1:] + numbered[:1]):
        faces += [(a[i], a[j], b[j]) for i, j in steps] + [(a[i], b[j], b[i]) for i, j in steps]
    if not closed:
        for end in (0, n - 1):
            faces += [(numbered[0][end], numbered[1][end], numbered[2][end]), (numbered[0][end], numbered[2][end], numbered[3][end])]
    _wound(build, faces, [role] * len(faces))


WAISTBAND = (0.034, 0.003, 0.002, 40)  # metres: the apron's waistband, tall, thick and off what it goes over; directions round
# the waist. It closes the bib and the skirt where they meet, under the utility belt or, without it, seen (user, 2026-12-07)
KNOT = (0.030, 0.022, 0.012)  # metres: the knot the ties are tied in behind, wide, tall and deep, just under the waistband
BOW = (0.050, 0.026, 0.018)  # metres: a bow loop's length out from the knot, its height and its band's width
TAILS = (0.26, 0.020, 0.035)  # metres: the ties' ends, how far they hang below the knot, their width, how far apart they end
TIE_OFF = 0.004  # metres a tie's end lies off the seat at the least


def banded(radius, tight):
    """How far out the waistband lies round what stands `radius` out in evenly spaced directions: over the farthest of
    each direction and its neighbours, evened; or `tight`, along its taut line (`taut`). In the small of the back the
    radius changes fast from one direction to the next, and the first way stood a crossback apron's band, and the
    utility belt on it, off the Large Orc male's back like a lip (2026-12-22). A neck-strapped apron's lies as published."""
    radius = np.asarray(radius, float)
    if tight:
        return taut(radius)
    wide = np.maximum.reduce([np.roll(radius, k) for k in (-1, 0, 1)])
    return np.convolve(np.concatenate([wide[-2:], wide, wide[:2]]), np.ones(5) / 5, 'valid')


def waistband(build, centre, waist, over, bow=True, tight=False):
    """Add the apron's waistband round the waist over `over` ((vertices, faces): what is worn and the apron's sheets),
    its ties knotted behind in a bow with their ends hanging (the reference's back view), drawn `tight` or not (`banded`).
    Returns the knot's middle."""
    count = WAISTBAND[3]
    angle = np.arange(count) * 2 * np.pi / count
    ways = np.stack([np.sin(angle), np.cos(angle), np.zeros(count)], axis=1)  # 0 the front (+y), +x the wearer's right
    reads = [_round(np.repeat(centre[None], count, 0) + np.array([0.0, 0.0, z - centre[2]]), centre, ways, over)
             for z in waist + np.linspace(-WAISTBAND[0] / 2 - 0.004, WAISTBAND[0] / 2 + 0.004, 7)]
    radius = np.nanmax(np.stack(reads), axis=0)
    radius = np.where(np.isfinite(radius), radius, np.nanmax(radius))
    radius = banded(radius, tight) + WAISTBAND[2]
    path = centre + radius[:, None] * ways + np.array([0.0, 0.0, waist - centre[2]])
    pivot = np.array([centre[0], centre[1], waist])
    _swept(build, path, pivot, 'band', WAISTBAND[0], WAISTBAND[1], closed=True)
    if not bow:  # tied flat behind, out of sight under the belt
        return None
    back = path[count // 2] + np.array([0.0, -WAISTBAND[1], 0.0])  # the band's outside behind (-y)
    top = waist - WAISTBAND[0] / 2 + 0.004
    knot = np.array([back[0], back[1] - KNOT[2] * 0.4, top - KNOT[1] / 2])
    v, f = rounded_box(knot + np.array([KNOT[0] / 2, 0.0, KNOT[1] / 2]), np.array([-1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]),
                       np.array([0.0, -1.0, 0.0]), KNOT, 0.005, middle=False, steps=1)
    _wound(build, build.add_points(v)[f], ['knot'] * len(f))
    for sign in (-1.0, 1.0):  # a loop either side of the knot, lying on the back
        s = np.linspace(0.0, 2 * np.pi, 12, endpoint=False)
        loop = np.stack([knot[0] + sign * (KNOT[0] * 0.3 + BOW[0] / 2 * (1 - np.cos(s))), np.full_like(s, knot[1] - 0.002),
                         knot[2] + BOW[1] / 2 * np.sin(s) * (0.6 + 0.4 * (1 - np.cos(s)) / 2)], axis=1)
        _swept(build, loop, pivot, 'tie', BOW[2], WAISTBAND[1], closed=True)
        tail = np.stack([knot[0] + sign * np.linspace(0.004, TAILS[2], 6), np.full(6, knot[1] + 0.001),
                         knot[2] - np.linspace(0.0, TAILS[0], 6)], axis=1)
        origins = tail - np.array([0.0, 0.6, 0.0])  # each point laid on the seat from behind, never inside it
        distance, _ = lanyard.hits(origins, np.tile([0.0, 1.0, 0.0], (len(tail), 1)), *over)
        surface = origins[:, 1] + np.where(np.isfinite(distance), distance, 0.6)
        tail[:, 1] = np.minimum(tail[:, 1], surface - TIE_OFF)
        tail[1:, 1] = np.minimum.accumulate(tail[1:, 1])  # hanging from the knot it does not fall back in under the seat
        _swept(build, tail, pivot, 'tie', TAILS[1], WAISTBAND[1])
    return knot


FALL = {'grow': 0.02, 'held': (1.0, 1.0, 0.7, 0.4, 0.15),  # the skirt's rows from the top: how firmly each is held at the waist
        'settings': {'bending_stiffness': 40.0, 'tension_stiffness': 60.0, 'compression_stiffness': 60.0, 'mass': 0.4}}  # canvas


FALL_LIMIT = 0.06  # metres: a skirt the drape moved further than this is kept as made (`fallen`)
SIDE_ROOM = 0.025  # metres a skirt kept as made stands further out at its side edges, more than at its middle
FRONT_ROOM = 0.008  # and all across: a thigh came through its front (pfh0, 2026-12-08)


def _room():
    """(rows, columns, 1) metres a skirt stands further out, more toward its sides, none at its top under the waistband."""
    side = FRONT_ROOM + (np.abs(np.linspace(-1.0, 1.0, COLUMNS)) ** 2)[None, :, None] * SIDE_ROOM
    return side * np.clip(np.arange(ROWS) / 3.0, 0.0, 1.0)[:, None, None]


def fallen(blender, v, f, marks, worn):
    """(vertices, moved): the apron with its skirt let fall as canvas in Blender (`drape`) over `worn`, held at the
    waist, its inside laid `THICK` under its outside again and its hem (`marks`) read anew; how far it moved at the
    most, in metres, negative when it moved more than `FALL_LIMIT` and the skirt was kept as made. The bib, strap and
    badge are kept as made."""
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
    if moved > FALL_LIMIT:  # the cloth blew up (the female hips, 17-49 cm, 2026-12-06): the skirt stays as made,
        # with room at its sides, where the trousers came through it as the hips turned (user, 2026-12-07)
        side = marks.get('room', 1.0) * _room()
        out_dir = v[o] - v[i_]
        out_dir /= np.maximum(np.linalg.norm(out_dir, axis=-1, keepdims=True), 1e-12)
        v[o], v[i_] = v[o] + side * out_dir, v[i_] + side * out_dir
        return v, round(-moved, 4)
    if marks['cut']['material'] == 'leather':  # stiff, it does not close on the hips: draped close, the thighs came
        # through its sides just below the hip joint, standing (Trolls, Orcs, 2026-12-09)
        out = out + marks['room'] * _room() * normal
    v[o] = out
    v[i_] = out - THICK * normal
    marks['hem'] = (marks['hem'][0], out[-1, :, 2].copy())
    return v, round(moved, 4)


def weights(v, bones):
    """(vertices, `BONES`) the weight of each bone on each point: the chest above the waist, the pelvis at it, and below
    it the pelvis and thighs as `HOLD` has them; behind, where no skirt hangs, more and more the thigh on its side."""
    v = np.asarray(v, float)
    centre = np.asarray(bones['belt_g'], float)[:3, 3]
    waist = float(centre[2])
    hip, knee = float(np.asarray(bones['lthigh_g'])[2, 3]), float(np.asarray(bones['lshin_g'])[2, 3])
    left, right = float(np.asarray(bones['lthigh_g'])[0, 3]), float(np.asarray(bones['rthigh_g'])[0, 3])
    torso = _smooth(waist - 0.01, waist + 0.04, v[:, 2])[:, None]
    down = np.clip((hip - v[:, 2]) / (LEGS_FROM * (hip - knee)), 0.0, 1.0)
    legs = LEGS_TAKE * down * down * (3 - 2 * down)
    to_right = 1 / (1 + np.exp(-(v[:, 0] - (left + right) / 2) / (LEGS_APART * (right - left))))
    behind = np.stack([1 - legs, legs * to_right, legs * (1 - to_right)], axis=1)
    around = np.arctan2(v[:, 0] - centre[0], v[:, 1] - centre[1])
    rows, columns = HOLD[0].shape
    at = ((hip - v[:, 2]) / (hip - knee) - HOLD_ROWS[0]) / (HOLD_ROWS[1] - HOLD_ROWS[0]) * (rows - 1)
    row, column = np.clip(at, 0.0, rows - 1), np.clip(np.abs(around) / HOLD_ROUND * (columns - 1), 0.0, columns - 1)
    r, c = np.minimum(row.astype(int), rows - 2), np.minimum(column.astype(int), columns - 2)
    fr, fc = row - r, column - c
    pelvis, near, far = ((1 - fr) * ((1 - fc) * t[r, c] + fc * t[r, c + 1]) + fr * ((1 - fc) * t[r + 1, c] + fc * t[r + 1, c + 1]) for t in HOLD)
    before = np.stack([pelvis, np.where(around >= 0, near, far), np.where(around >= 0, far, near)], axis=1)
    back = _smooth(*HOLD_BACK, np.abs(around))[:, None]
    below = (1 - back) * before + back * behind
    w = np.concatenate([torso, (1 - torso) * below[:, [0, 2, 1]]], axis=1)
    w = np.where(w < 0.01, 0.0, w)
    return w / w.sum(axis=1, keepdims=True)


def paint(points, roles, normals, marks, wear=0.5, opened=None, dirt=0.0, coated=False):
    """(shade, layer, height) per texel: the canvas with its weave, its folds drawn as well as made, a stitched hem and
    edges, the red stripe above the hem, the webbing strap, the badge with its photo, bar code and print, the rings and
    the clip; grime toward the hem and, `dirt`, the stains of a working day (`tailor.soiled`). `coated`: the
    splash-resistant apron (user, 2026-12-07), smooth coated fabric with no weave and no stripe, wiped clean, its
    sheen in its roughness (`COATED_ROUGH`)."""
    from . import design
    cut = marks.get('cut') or design.DEFAULTS['apron']['bib apron']
    leather = cut['material'] == 'leather'
    role = lambda name: roles == ROLES.index(name)
    shade = np.full(len(points), float(SHADE))
    height = np.zeros(len(points))
    layer = np.full(len(points), export.LAYERS['leather1' if leather else 'cloth1'])
    x, y, z = points[:, 0] - marks['centre'][0], points[:, 1] - marks['centre'][1], points[:, 2]
    canvas = role('skirt') | role('bib') | role('edge') | role('band') | role('tie') | role('knot')
    if leather:  # a hide's pebbled grain, lighter where it is scuffed
        height += canvas * 0.00012 * (texture.grain(points, 0.0009, seed=171) - 0.5)
        shade += canvas * (12 * (texture.grain(points, 0.0011, seed=173) - 0.5) + 18 * (texture.grain(points, 0.02, seed=175) - 0.5))
        scuff = canvas & (texture.grain(points, 0.006, seed=177) > 0.8)
        shade += 16 * scuff - LEATHER_DARK * canvas
    elif not coated:
        height += canvas * 0.00009 * (np.sin(2 * np.pi * x / 0.0015) + np.sin(2 * np.pi * z / 0.0015))
    if not leather:
        shade += canvas * (3 if coated else 10) * (texture.grain(points, 0.0012, seed=145) - 0.5)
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
    stripe = skirt & (up > STRIPE[0]) & (up < STRIPE[0] + STRIPE[1]) & (not coated) & bool(cut['stripe'])
    layer = np.where(stripe, export.LAYERS['cloth2'], layer)
    shade -= STITCHED * stripe * (_stitches(up - STRIPE[0] - 0.003, x + y) + _stitches(up - STRIPE[0] - STRIPE[1] + 0.003, x + y))
    # the bib's edges: turned and stitched round
    zs, half = marks['bib']
    bib = role('bib')
    side_gap = np.interp(-z, -zs, half) - np.abs(x)
    rim = np.minimum(side_gap, marks['bib_top'] - z)
    shade -= STITCHED * bib * _stitches(rim - 0.008, x + z)
    shade -= SEAM_LINE * bib * _band(rim - 0.012, 0.0004)
    # the waistband and its ties: turned and stitched along both edges
    tape = role('band') | role('tie')
    edge_gap = WAISTBAND[0] / 2 - np.abs(z - marks['waist'])
    shade -= STITCHED * role('band') * _stitches(edge_gap - 0.004, x + y)
    shade -= SEAM_LINE * role('band') * _band(edge_gap - 0.0008, 0.0005)
    shade += 6 * tape - 10 * role('knot')
    grime = 0.7 * skirt * (1 - _smooth(0.0, 0.06, up)) + 0.4 * bib * (1 - _smooth(0.0, 0.08, marks['bib_top'] - z))
    # the strap: webbing, its ribs running along it; or leather as the apron, stitched along its edges
    strap = role('strap')
    layer = np.where(strap, export.LAYERS['leather1'], layer)
    if leather:
        shade = np.where(strap, SHADE - 8 + 10 * (texture.grain(points, 0.0011, seed=179) - 0.5), shade)
    else:
        shade = np.where(strap, SHADE - 5 + 14 * (np.sin(2 * np.pi * (points @ np.array([0.3, 0.3, 0.9])) / 0.0016) > 0.6), shade)
    # the patch pockets: raised, stitched round inside their edges, darker inside their mouths, a rivet at each top corner
    rivet = np.zeros(len(points), bool)
    radius_round = np.hypot(x, y)
    for where, middle, top, width, tall in marks.get('pockets', ()):
        on = bib if where == 'bib' else skirt
        u = (x - middle) if where == 'bib' else (around - middle) * radius_round
        v = top - z
        inside = on & (np.abs(u) < width / 2) & (v > 0.0) & (v < tall)
        rim = np.minimum(width / 2 - np.abs(u), np.minimum(v, tall - v))
        height += 0.0020 * inside * _smooth(0.0, 0.004, rim)  # a patch of the same leather: raised, its edges rubbed lighter
        shade += 14 * inside * (1 - _smooth(0.0, 0.004, rim))
        shade -= 2 * SEAM_LINE * on * (_band(np.abs(u) - width / 2, 0.0008) * (v > 0) * (v < tall) + _band(v - tall, 0.0008) * (np.abs(u) < width / 2))
        shade -= 1.5 * STITCHED * inside * _stitches(rim - 0.004, u + v)
        shade -= 40 * inside * (1 - _smooth(0.0, 0.014, v))  # its mouth open, dark under its top edge
        for corner_u in (-width / 2 + 0.006, width / 2 - 0.006):
            rivet |= on & (np.hypot(u - corner_u, v - 0.006) < 0.0035)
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
    layer = np.where(role('ring') | rivet, export.LAYERS['metal1'], layer)
    shade = np.where(role('ring'), (150 + 30 * (np.abs(normals[:, 1]) > 0.7)) if leather else 185, shade)  # a leather apron's
    # steel darker, its face catching the light (its rings read as white squares on the bartender, 2026-12-09)
    shade = np.where(rivet, 200, shade)
    height += 0.0008 * rivet
    if opened is not None:
        shade *= 1.0 - AO_DARK * (1.0 - np.clip(opened, 0.0, 1.0))
    shade += wear * (22 * (texture.grain(points, 0.03, seed=151) - 0.5) + 8 * (texture.grain(points, 0.004, seed=153) - 0.5))
    shade += wear * WEATHER * (0.4 if coated else 1.0) * weathered(points, normals, 241) * (canvas | strap)
    shade -= wear * (10 if coated else 26) * np.clip(grime, 0, 1) * (0.5 + texture.grain(points, 0.012, seed=155))
    if coated:
        shade = np.where(canvas, shade * COATED_DARK, shade)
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


def model_text(name, neck, piece, weight, dangly=None):
    """The ASCII model of a part with a rigid mesh (`neck`: the belt's pieces) and the apron as a skin, each point weighted
    to `BONES` as `weight` has it (rows summing to one); with `dangly` ((vertices, faces, uvs, normals, constraints),
    (period, tightness, displacement)) a danglymesh beside them, each point free to swing as far as its constraint
    (0 fixed, 255 the freest)."""
    v, f, uv, n = piece
    lines = headgear.model_text(name, neck, piece, bone=BONES[0]).split('\n')
    if dangly is not None:
        (dv, df, duv, dn, held), (period, tightness, displacement) = dangly
        node = [f'node danglymesh {name}i', f'  parent {name}', '  ambient 1 1 1', '  diffuse 1 1 1', '  specular 0 0 0', '  shininess 1',
                f'  bitmap {name}', '  render 1', '  shadow 1', f'  period {period:g}', f'  tightness {tightness:g}',
                f'  displacement {displacement:g}', f'  verts {len(dv)}']
        node += [f'    {x:.6f} {y:.6f} {z:.6f}' for x, y, z in np.asarray(dv).tolist()]
        node += [f'  tverts {len(duv)}'] + [f'    {a:.6f} {b:.6f} 0' for a, b in np.asarray(duv).tolist()]
        node += [f'  normals {len(dn)}'] + [f'    {x:.6f} {y:.6f} {z:.6f}' for x, y, z in np.asarray(dn).tolist()]
        node += [f'  faces {len(df)}'] + [f'    {a} {b} {c} 1 {a} {b} {c} 1' for a, b, c in np.asarray(df).tolist()]
        node += [f'  constraints {len(dv)}'] + [f'    {c:.1f}' for c in np.asarray(held, float).tolist()] + ['endnode']
        end = lines.index(f'endmodelgeom {name}')
        lines[end:end] = node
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


BELT_ROLES = 100  # a belt piece's role in `write_belt`'s joined roles: its own (`utility.ROLES`) and this
# on the belt part the apron and the belt share six channels: the canvas and the towel the first cloth, every red (the
# apron's stripe, the red bottle, the towel's stripes) the second, the leather of the belt, its pouches and the apron's
# strap the first leather, the yellow bottle the second, dark metal (rings, the reader, snaps) the first metal, and
# bright (the buckle, the clip, the badge's laminated card) the second. Each piece's own painter's channel -> the part's.
# A leather apron (the bartender, 2026-12-09) takes the first leather and its rivets and rings the first metal; the belt over
# it the second leather, its buckle the second metal, the towel the first cloth and its stripes the second, an opener the
# first metal.
LEATHER_CHANNELS = {'apron': {}, 'belt': {'leather1': 'leather2', 'leather2': 'cloth1', 'cloth1': 'cloth2'}}
BELT_CHANNELS = {'apron': {'leather2': 'metal2'}, 'belt': {'leather2': 'cloth1', 'cloth1': 'cloth2', 'cloth2': 'leather2'}}


COATED_ROUGH = 0.32  # the splash-resistant apron's coated face: it carries a sheen (user, 2026-12-08); at 0.18 the client's
# reflections lit its black row slate blue-grey
COATED_DARK = 0.6  # its coated face's shade against the canvas's: drawn darker so its row reads black under the sheen


def belt_meshes(laid_roles, skinned):
    """(each face's role in `write_belt`'s joined roles, `skinned`) which faces go in the belt part's rigid mesh, its skin
    and its towel's danglymesh, and whether the rigid mesh is only kept out of sight: the belt's pieces and the apron's
    knot behind rigid on the belt bone, the apron a skin, the towel a danglymesh. `skinned`: the belt, its knot and its
    towel weighted as the apron under them, the rigid mesh one of the belt's faces. Rigid, the strap tilted off the
    apron's waistband standing, dark between the two behind (the stance turns the belt's bone 10 degrees off the pelvis,
    2026-12-10), and the walking thigh pushed the skirt through the towel (the bartender, 2026-12-09); the knot left in
    neither mesh, the bow hung from a gap (review of PR 260, 2026-12-14)."""
    from . import utility
    laid_roles = np.asarray(laid_roles)
    is_towel = laid_roles == BELT_ROLES + utility.ROLES.index('towel')
    worn_belt = (laid_roles >= BELT_ROLES) & ~is_towel
    is_belt = worn_belt | (laid_roles == ROLES.index('knot'))
    apron = (laid_roles < BELT_ROLES) & ~is_belt
    if not (skinned and worn_belt.any()):
        return is_belt, apron | is_towel & bool(skinned), is_towel & (not skinned), False  # `~` on a bool is -1, no mask
    stand_in = np.arange(len(laid_roles)) == np.flatnonzero(worn_belt)[0]
    return stand_in, apron | is_belt | is_towel, np.zeros(len(laid_roles), bool), True


def write_belt(xatlas, ascii_dir, resources, body, number, apron, belt, bones, wear=0.5, apron_ao=None, belt_ao=None, dirt=0.0, coated=False,
               channels=BELT_CHANNELS, skinned=False):
    """Lay out, paint and write the belt part (`number`) that carries the apron and the utility belt together (user,
    2026-12-05: so the neck slot is free for headgear): the belt's pieces rigid on the belt bone, the apron a skin
    weighted to `BONES` (it follows the chest, pelvis and thighs), both on one texture laid out together, each sheet's
    inside sharing its outside's (`laid_out`). `apron` and `belt` are (vertices, faces, roles, marks) as `made` and
    `utility.made` give them; `belt` None writes the apron alone (its own variant, user 2026-12-07), its knot behind the
    rigid mesh then. `skinned` weights the whole belt as the apron under it, its towel too. `coated` paints it as the splash-resistant apron (`paint`). Returns (name, triangles)."""
    from . import utility
    from tools.armorkit import seams
    av, af, ar, am = apron
    bv, bf, br, bm = belt if belt is not None else (np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros(0, int), None)
    v = np.concatenate([av, bv])
    f = np.concatenate([af, bf + len(av)])
    roles = np.concatenate([ar, br + BELT_ROLES])
    ao = np.concatenate([np.ones(len(av)) if apron_ao is None else apron_ao, np.ones(len(bv)) if belt_ao is None else belt_ao])
    normals = np.concatenate([normals_of(av, af, ar)] + ([utility.normals_of(bv, bf, br)] if len(bv) else []))
    mapping, laid, uvs, inside = laid_out(xatlas, v, f, am['twins'])
    side = TEXELS
    seen = laid[~inside]
    span = texture.texel_span(v[mapping], seen, uvs, side)
    covered, points, owner, opened = texels(v[mapping], seen, uvs, side, ao[mapping])
    face_normals = _unit(np.cross(*(v[mapping][seen[:, k]] - v[mapping][seen[:, 0]] for k in (1, 2))))
    face_roles = roles_of(f, roles, mapping, seen)
    texel_roles = face_roles[np.maximum(owner, 0)].reshape(-1)
    texel_normals = face_normals[np.maximum(owner, 0)].reshape(-1, 3)
    points, opened = points.reshape(-1, 3), opened.reshape(-1)
    shade, layer, height = np.zeros(side * side), np.zeros(side * side, int), np.zeros(side * side)
    for mine, painted in ((texel_roles < BELT_ROLES, lambda m: paint(points[m], texel_roles[m], texel_normals[m], am, wear, opened[m], dirt, coated)),
                          (texel_roles >= BELT_ROLES, lambda m: utility.paint(points[m], texel_roles[m] - BELT_ROLES, texel_normals[m], bm, wear, opened[m]))):
        if mine.any():
            shade[mine], layer[mine], height[mine] = painted(mine)
    # one part, one set of channels: the pieces' materials shared out (`BELT_CHANNELS`)
    for mine, moves in ((texel_roles < BELT_ROLES, channels['apron']), (texel_roles >= BELT_ROLES, channels['belt'])):
        before = layer.copy()
        for source, target in moves.items():
            layer = np.where(mine & (before == export.LAYERS[source]), export.LAYERS[target], layer)
    shade, layer, height = (a.reshape(side, side) for a in (shade, layer, height))
    _, shade, layer = texture.spread(covered, shade, layer, passes=None)
    name = registry.model_name(body, 'belt', number)
    bone = np.asarray(bones[seams.BONES['belt']], float)
    require(np.linalg.det(bone[:3, :3]) > 0, name + ': a mirrored bone would turn the part inside out')
    to_part = lambda p, ways: (export.to_bone(p, bone), _unit(export.to_bone(ways, bone, direction=True)))
    # the three meshes: the belt's pieces rigid, the apron a skin, the towel a danglymesh; each its own points
    laid_roles = roles_of(f, roles, mapping, laid)
    rigid_faces, skin_faces, towel_faces, hidden = belt_meshes(laid_roles, skinned)

    def mesh(chosen):
        faces = laid[chosen]
        used = np.unique(faces)
        index = np.full(len(mapping), -1)
        index[used] = np.arange(len(used))
        p, n = to_part(v[mapping][used], normals[mapping][used])
        return (p, index[faces], uvs[used], n), used
    rigid, _ = mesh(rigid_faces)
    if hidden:
        rigid = (rigid[0] * 1e-3,) + rigid[1:]  # the part's rigid mesh kept, out of sight at the middle of the waist
    skin, used = mesh(skin_faces)
    dangly = None
    if towel_faces.any():
        towel, towel_used = mesh(towel_faces)
        dangly = (towel + (towel_held(v[mapping][towel_used], bm['towel']),), utility.TOWEL_SWING[1:])
    text = model_text(name, rigid, skin, weights(v[mapping][used], bones), dangly=dangly)
    (Path(ascii_dir) / (name + '.mdl')).write_text(text, encoding='cp1252', newline='\n')
    (Path(ascii_dir) / (name + '.plt')).write_bytes(export.tint(np.round(shade).astype(int), layer))
    shutil.copyfile(Path(ascii_dir) / (name + '.plt'), Path(resources) / (name + '.plt'))
    shutil.copyfile(Path(ascii_dir) / (name + '.mdl'), Path(resources) / (name + '.mdl'))
    rough = np.full(side * side, ROUGH)
    if coated:  # the apron's coated fabric takes a sheen; its strap, badge and metal as they were
        rough[np.isin(texel_roles, [ROLES.index(r) for r in ('skirt', 'bib', 'edge', 'band', 'tie', 'knot')])] = COATED_ROUGH
    write_relief(resources, name, relief(height, covered, span), rough=rough.reshape(side, side))
    return name, int(len(f))


STRAP_CHANNELS = {'metal2': 'metal1'}  # a dress belt alone on the belt part: its strap the first leather, its buckle the
# first metal (the belt's own painter has it in the second), the trousers' loops over it the second cloth


def write_strap(xatlas, ascii_dir, resources, body, number, belt, bones, wear=0.5, belt_ao=None):
    """Lay out, paint and write a belt part (`number`) that is a dress belt alone, no apron under it (the office
    worker, 2026-12-16): `belt` is (vertices, faces, roles, marks) as `utility.made(dress=True)` gives it. All of it is
    a skin on the pelvis's bone, so it lies on the trousers' waistband as they move: the belt's own bone turns 10
    degrees off the pelvis in the stance (`belt_meshes`). The part's rigid mesh is one of its faces, kept out of sight.
    Returns (name, triangles)."""
    from . import utility
    from tools.armorkit import seams
    v, f, roles, marks = belt
    laid = utility.laid(xatlas, v, f, roles, marks, wear, belt_ao)
    shade, layer = laid['tint']
    before = layer.copy()
    for source, target in STRAP_CHANNELS.items():
        layer = np.where(before == export.LAYERS[source], export.LAYERS[target], layer)
    name = registry.model_name(body, 'belt', number)
    bone = np.asarray(bones[seams.BONES['belt']], float)
    require(np.linalg.det(bone[:3, :3]) > 0, name + ': a mirrored bone would turn the part inside out')
    points, normals = export.to_bone(laid['v'], bone), _unit(export.to_bone(laid['n'], bone, direction=True))
    skin = (points, laid['f'], laid['uv'], normals)
    used = np.unique(laid['f'][:1])
    stand_in = (points[used] * 1e-3, np.array([[0, 1, 2]]), laid['uv'][used], normals[used])
    weight = np.zeros((len(points), len(BONES)))
    weight[:, BONES.index('pelvis_g')] = 1.0
    text = model_text(name, stand_in, skin, weight)
    (Path(ascii_dir) / (name + '.mdl')).write_text(text, encoding='cp1252', newline='\n')
    (Path(ascii_dir) / (name + '.plt')).write_bytes(export.tint(np.round(shade).astype(int), layer))
    shutil.copyfile(Path(ascii_dir) / (name + '.plt'), Path(resources) / (name + '.plt'))
    shutil.copyfile(Path(ascii_dir) / (name + '.mdl'), Path(resources) / (name + '.mdl'))
    write_relief(resources, name, laid['relief'], rough=laid['rough'])
    return name, int(len(laid['f']))


def towel_held(points, towel):
    """Each towel point's danglymesh constraint: 0 down its top quarter (`utility.TOWEL_SWING`: held where it loops
    over the strap), rising evenly to 255 at its end; `towel` is its mark (frame, origin, start, width, length)."""
    from . import utility
    _, _, start, _, length, *_ = towel
    fixed = utility.TOWEL_SWING[0] * length
    down = start - np.asarray(points, float)[:, 2]
    return np.round(255.0 * np.clip((down - fixed) / (length - fixed), 0.0, 1.0), 1)


def roles_of(f, roles, mapping, laid):
    """The role of each laid face: that of the face of `f` it was laid from (the same corners)."""
    by_corners = {tuple(sorted(row)): k for k, row in enumerate(np.asarray(f).tolist())}
    return np.array([roles[by_corners[tuple(sorted(row))]] for row in mapping[laid].tolist()], int)
