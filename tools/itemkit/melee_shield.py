"""The Riot Shield: a bent clear pane with a raised rim, a grip and a forearm strap, from the picture of its inner face.

The game hangs a shield on the middle of the left forearm (`lforearm`): the arm runs along z, the fist is .15 to .20 behind the
hook (-z), up is +y and the outside is -x. The grip therefore stands at the fist and the strap goes round the forearm.
"""
import math

import numpy as np
from PIL import Image
from scipy import ndimage

from .melee_native import clipped, hull, spare
from .melee_shapes import PICTURES, Weapon, normals
from .procgun import dimmed, flat, mesh_node
from .melee_thrown import bevelled, calmed, cut, filled, inset, slab, traced

HIGH, WIDE = .92, .52                  # metres; real ones are .90 to 1.00 by .50 to .60
MIDDLE = (-.045, -.02)                 # the pane's middle: y, z
INSIDE, BOW = -.108, .050              # the inner face's x in the middle, and how far its two sides come back towards the arm
FIST = (.008, .024, -.180)             # the grip's middle: inside both Human fists (male -.005, .023, -.207; female .025, .022, -.159)
STRAP = .075                           # where along the forearm the strap sits
HANDLE = (30, 590, 888, 1060)          # the handle in the picture
SHEET = 1024


def back(z): return INSIDE + BOW * ((np.asarray(z) - MIDDLE[1]) / (WIDE / 2)) ** 2


def leaning(z, middle): return 2 * BOW * (middle - MIDDLE[1]) / (WIDE / 2) ** 2 * (z - middle)


class Parts:
    def __init__(self): self.p, self.t, self.g = [], [], []

    def add(self, tris, uv, group):
        tris, uv = np.asarray(tris, float), np.asarray(uv, float); keep = np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1) > 1e-10; tris, uv = tris[keep], uv[keep]; m = tris.mean((0, 1))
        if np.einsum('ij,ij->i', tris[:, 0] - m, np.cross(tris[:, 1] - m, tris[:, 2] - m)).sum() < 0: tris, uv = tris[:, ::-1], uv[:, ::-1]
        self.p.append(tris); self.t.append(uv); self.g += [group] * len(tris)

    def sweep(self, rings, maps, group, cap):
        """Rings of points joined one after another, both ends closed. maps: each point's place in the picture."""
        tris, uv = [], []; n = len(rings[0])
        for i in range(len(rings) - 1):
            for j in range(n):
                k = (j + 1) % n; (a, b, c, d), (e, f, g, h) = ((R[i][j], R[i][k], R[i + 1][k], R[i + 1][j]) for R in (rings, maps)); tris += [(a, b, c), (a, c, d)]; uv += [(e, f, g), (e, g, h)]
        for end, flip in ((0, 1), (-1, 0)):
            mid = np.mean(rings[end], 0)
            for j in range(n): k = (j + 1) % n; t = (rings[end][k], rings[end][j], mid) if flip else (rings[end][j], rings[end][k], mid); tris.append(t); uv.append([cap] * 3)
        self.add(tris, uv, group)

    def box(self, lo, hi, group, at, soft=.003, lean=None):
        """A block with its edges broken; `at` maps its y and z (0..1) to the picture. `lean`: pushed along x by the pane's curve, so it lies flat on it."""
        lo, hi = np.array(lo, float), np.array(hi, float); ring = lambda x, s: [(x, y, z) for y, z in ((lo[1] + s, lo[2]), (hi[1] - s, lo[2]), (hi[1], lo[2] + s), (hi[1], hi[2] - s), (hi[1] - s, hi[2]), (lo[1] + s, hi[2]), (lo[1], hi[2] - s), (lo[1], lo[2] + s))]
        grow = lambda r, d: [(x, y - math.copysign(d, y - (lo[1] + hi[1]) / 2), z - math.copysign(d, z - (lo[2] + hi[2]) / 2)) for x, y, z in r]; R = [ring(lo[0], soft), ring(hi[0] - soft / 2, soft), grow(ring(hi[0], soft), soft / 2)]
        if lean: R = [[(x + leaning(z, (lo[2] + hi[2]) / 2), y, z) for x, y, z in r] for r in R]
        self.sweep(R, [[at((p[1] - lo[1]) / (hi[1] - lo[1]), (p[2] - lo[2]) / (hi[2] - lo[2])) for p in r] for r in R], group, at(.5, .5))


def painted(folder):
    """One picture: the pane with the handle painted out on the left, the handle and plain materials on the right."""
    w = Weapon('riotshield', folder); x0, y0, x1, y1 = w.box(); pic = w.picture.astype(float); a, b, c, d = HANDLE; inside = ndimage.binary_erosion(w.mask, iterations=4); near = ndimage.distance_transform_edt(~inside, return_distances=False, return_indices=True); pic = pic[tuple(near)]
    pane = pic.copy(); top, low = (ndimage.gaussian_filter(pic[r - 24:r + 24].mean(0), (2, 0)) for r in (b - 34, d + 34)); k = np.linspace(0, 1, d - b)[:, None, None]; fill = top * (1 - k) + low * k
    soft = np.clip(np.minimum(np.arange(d - b), np.arange(d - b)[::-1]) / 14., 0, 1)[:, None, None]; pane[b:d] = pane[b:d] * (1 - soft) + fill * soft; rng = np.random.default_rng(3)
    sheet = np.zeros((SHEET, SHEET, 3)); left = Image.fromarray(pane[y0:y1, x0:x1].clip(0, 255).astype(np.uint8)).resize((504, SHEET), Image.LANCZOS); sheet[:, :504] = np.asarray(left); sheet[:, 504:508] = sheet[:, 503:504]
    hand = Image.fromarray(w.picture[b:d, a:c]).resize((512, int(512 * (d - b) / (c - a))), Image.LANCZOS); sheet[:hand.height, 512:] = np.asarray(hand); rows = {'plastic': ((34, 35, 37), 420), 'steel': ((150, 152, 156), 560), 'web': ((30, 30, 32), 700)}
    for name, (colour, y) in rows.items():
        n = ndimage.gaussian_filter(rng.normal(0, 1, (128, 504)), (1, 1)) * 2 + ndimage.gaussian_filter(rng.normal(0, 1, (128, 504)), 12) * 10; v = np.array(colour) * (1 + .16 * n[..., None])
        if name == 'web': v = v * (1 + .30 * np.sin(np.arange(504) * 2 * math.pi / 9)[None, :, None] * np.where(np.arange(128) // 5 % 2, 1, -1)[:, None, None])
        sheet[y:y + 128, 516:1020] = v.clip(0, 255)
    on = lambda name: (lambda u, v: (516 + 8 + 488 * (u % 1.0 if 0 <= u <= 1 else min(max(u, 0), 1)), rows[name][1] + 8 + 112 * min(max(v, 0), 1)))
    return w, (x0, y0, x1, y1), Image.fromarray(dimmed(sheet.round().astype(np.uint8))), on


def riotshield(folder=PICTURES):
    """({p, n, uv, shape}, picture): native metres; the shapes are 'handle', 'pane' (clear) and 'rim' (half clear)."""
    w, (x0, y0, x1, y1), picture, on = painted(folder); s = HIGH / (y1 - y0); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; across = WIDE / (x1 - x0)
    R = calmed(traced(w.mask)[0], 8, 1.0); I = inset(R, 26.); J = inset(I, 1.); halves = {}
    lines = np.linspace(x0, x1, 15)[1:-1]
    def bands(tris):
        out = []
        for x in lines: left, tris = cut(tris, x); out += left
        return out + tris
    out = Parts(); place = lambda q: ((q[..., 0] - x0) / (x1 - x0) * 503 + .5, (q[..., 1] - y0) / (y1 - y0) * (SHEET - 1) + .5)
    for group, tris, deep in (('pane', [tuple((*p, 1.) for p in t) for t in filled(I)], .0025), ('rim', bevelled(R, I, .62, 1.), .0050)):
        w.p, w.t, w.group = [], [], []; slab(w, bands(tris), group); q, uv = np.concatenate(w.p), np.concatenate(w.t); z = MIDDLE[1] - (q[..., 0] - cx) * across; y = MIDDLE[0] - (q[..., 1] - cy) * s; slope = 2 * BOW * (z - MIDDLE[1]) / (WIDE / 2) ** 2; h = q[..., 2] * deep; l = np.sqrt(1 + slope ** 2)
        out.p.append(np.stack((back(z) - .0025 + h / l, y, z - h * slope / l), -1)); out.t.append(np.stack(place(uv), -1)); out.g += [group] * len(q)
    plastic, steel, web = on('plastic'), on('steel'), on('web'); fx, fy, fz = FIST; a, b, c, d = HANDLE; k = 512 / (c - a); grip = lambda u, v: (512 + (298 + 300 * u - a) * k, (798 + 68 * v - b) * k)
    # the grip: the picture's ribbed bar stood upright
    ring = lambda y, r: [(fx + r * math.cos(t), y, fz + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 14, endpoint=False)]; side = [abs(2 * (j / 14) - 1) for j in range(14)]; ys = [(-.066, .0150), (-.060, .0165), (-.050, .0165), (0, .0175), (.050, .0165), (.060, .0165), (.066, .0150)]
    out.sweep([ring(fy + y, r) for y, r in ys], [[grip((y + .066) / .132, v) for v in side] for y, _ in ys], 'handle', plastic(.5, .5))
    screw = lambda x, y, z: out.sweep([[(x + h, y + r * math.cos(t), z + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 10, endpoint=False)] for h, r in ((0, .0058), (.0024, .0052))], [[steel(.5 + .3 * math.cos(t), .5 + .3 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 10, endpoint=False)]] * 2, 'handle', steel(.5, .5))
    for way in (-1, 1):
        y = fy + way * .074; wall = float(back(fz)); out.box((wall + .005, y - .013, fz - .020), (fx + .021, y + .013, fz + .020), 'handle', plastic, .005)      # the arm that carries the grip
        far = y + way * .024; lo, hi = sorted((y - way * .010, far + way * .020)); out.box((wall, lo, fz - .026), (wall + .009, hi, fz + .026), 'handle', plastic, .004, True)
        for z in (-.014, .014): screw(wall + .0085 + leaning(fz + z, fz), far + way * .006, fz + z)
    # the strap: a band bent round the forearm from plate to plate, its ends under them
    wall = float(back(STRAP)); path = np.array([(wall + .006, -.108), (wall + .020, -.084), (-.050, -.060), (-.010, -.050), (.030, -.048), (.058, -.037), (.073, -.011), (.075, .025), (.062, .058), (.030, .073), (-.010, .078), (-.050, .088), (wall + .020, .107), (wall + .006, .130)]); d1 = np.gradient(path, axis=0); d1 /= np.linalg.norm(d1, axis=1, keepdims=True); nor = np.stack((-d1[:, 1], d1[:, 0]), 1); far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; far /= far[-1]; rings, maps = [], []
    for (x, y), n, u in zip(path, nor, far): rings.append([(x + n[0] * t, y + n[1] * t, STRAP + v) for v, t in ((-.027, -.0022), (.027, -.0022), (.027, .0022), (-.027, .0022))]); maps.append([web(u, v) for v in (0, 1, 1, 0)])
    out.sweep(rings, maps, 'handle', web(.5, .5))
    for lo, hi in ((-.152, -.100), (.122, .174)):
        out.box((wall, lo, STRAP - .032), (wall + .013, hi, STRAP + .032), 'handle', plastic, .004, True)
        for z in (-.018, .018): screw(wall + .0125 + leaning(STRAP + z, STRAP), (lo + hi) / 2 + math.copysign(.008, lo + hi), STRAP + z)
    p, t = np.concatenate(out.p), np.concatenate(out.t); uv = np.stack((t[..., 0] / SHEET, 1 - t[..., 1] / SHEET), -1); return {'p': p, 'n': normals(p, 38), 'uv': uv, 'shape': np.array(out.g)}, picture


CLEAR = {'pane': .35, 'rim': .8}


SHIELDS = {'riotshield': {'build': riotshield, 'item': 'sr4-riot-shield-800e3413e3', 'models': [('ashlw', '014')], 'texture': 'sr800e341'}}


def model(rig, name, texture, made):
    """The game's one-piece shield as ASCII text: the handle, the two clear layers and the shadow. `rig`: the published model without
    its meshes, for the two points where a blow lands."""
    at = rig.index('endmodelgeom'); text = rig[:at]
    for group, letter in (('handle', 'v'), ('rim', 'r'), ('pane', 'p')):
        own = made['shape'] == group; node = mesh_node(name + letter, name, made['p'][own], made['n'][own], made['uv'][own], texture); text += node.replace('  render 1\n', f'  render 1\n  alpha {CLEAR[group]}\n') if group in CLEAR else node
    board = made['p'][np.isin(made['shape'], ('pane', 'rim'))]; z = np.linspace(board[..., 2].min(), board[..., 2].max(), 6); dark = np.concatenate([hull(spare(clipped(board, 2, a, b), 2)) for a, b in zip(z, z[1:])])
    return text + mesh_node(name + 's', name, dark, flat(dark), np.zeros((len(dark), 3, 2)), 'null', shadow=1, render=0) + rig[at:]
