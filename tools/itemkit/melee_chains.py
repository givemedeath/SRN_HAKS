"""Set 6: the chains and whips. The published joints and clips stay; the shapes that hang on them are built here.

A weapon is {bone: triangles in the bone's own metres}, with one picture. The turned parts are lofts from level cuts of the
catalogue's pictures (`melee_shapes.Weapon`); the links, rings and the whip's thong are measured solids.
"""
import math
from pathlib import Path
import re

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.interpolate import CubicSpline

from .jointed import smooth_weights, torus
from .melee_native import pieces, shadow
from .melee_shapes import PICTURES, Weapon, chosen, lerp, normals
from .procgun import dimmed, flat, mesh_node

QUARTER = np.array([[0, 0, 1.], [0, 1, 0], [-1, 0, 0]])
TURN = np.diag([1., -1, -1])


class Jointed:
    """Triangles per bone, and the picture they share: cuts of the weapon's parts and plain materials, each in its own box."""
    def __init__(self, size): self.sheet = np.zeros((size[1], size[0], 3), np.uint8); self.parts = {}; self.rng = np.random.default_rng(6)

    def picture(self, image, box): x, y, w, h = box; self.sheet[y:y + h, x:x + w] = np.asarray(image.convert('RGB').resize((w, h), Image.LANCZOS))

    def plain(self, colour, box, grain=.13):
        x, y, w, h = box; n = ndimage.gaussian_filter(self.rng.normal(0, 1, (h, w)), (.8, 4)) * 3 + ndimage.gaussian_filter(self.rng.normal(0, 1, (h, w)), 9) * 9; round_ = .72 + .5 * np.cos(np.linspace(0, 2 * math.pi, h, endpoint=False))[:, None] ** 2
        self.sheet[y:y + h, x:x + w] = dimmed((np.array(colour) * (1 + grain * n[..., None]) * round_[..., None]).clip(0, 255).astype(np.uint8))

    def add(self, bone, name, p, px, smooth=40, n=None):
        """px: the corners' places in the shared picture, in pixels."""
        p = np.asarray(p, float); H, W = self.sheet.shape[:2]; uv = np.stack((np.asarray(px, float)[..., 0] / W, 1 - np.asarray(px, float)[..., 1] / H), -1); m = p.mean((0, 1))
        if np.einsum('ij,ij->i', p[:, 0] - m, np.cross(p[:, 1] - m, p[:, 2] - m)).sum() < 0: p, uv = p[:, ::-1], uv[:, ::-1]
        self.parts.setdefault(bone, []).append((p, normals(p, smooth) if n is None else n, uv, [name] * len(p)))

    def cut(self, bone, weapon, box, metres, origin, turn=None, move=(0, 0, 0), slim=1., smooth=38, names=None):
        """A finished `Weapon` with its picture drawn into `box`."""
        made, image = weapon.finish(metres=metres, origin=origin, smooth=smooth); self.picture(image, box); return self.again(bone, made, box, turn, move, slim, smooth)

    def again(self, bone, made, box, turn=None, move=(0, 0, 0), slim=1., smooth=38):
        x, y, w, h = box; p = made['p'] * (slim, 1, slim); p = p @ (np.eye(3) if turn is None else turn).T + move; px = np.stack((x + .5 + made['uv'][..., 0] * (w - 1), y + .5 + (1 - made['uv'][..., 1]) * (h - 1)), -1)
        for name in dict.fromkeys(made['shape']): own = made['shape'] == name; self.add(bone, str(name), p[own], px[own], smooth)
        return made

    def ring(self, bone, name, length, width, wire, at, box, quarter=False, around=8, sides=5):
        """A link (outer length and width, wire thickness) standing along y; `quarter` turns it about y."""
        x, y, w, h = box; p, u = torus(length, width, wire / 2, (x + 2, y + .5, w - 4, h - 1), around, sides); p = p @ (QUARTER if quarter else np.eye(3)).T + at; self.add(bone, name, p, u, 75)

    def links(self, bone, count, pitch, width, wire, first, box, sign=1, start=0.):
        for k in range(count): self.ring(bone, f'link{k}', pitch + 2 * wire, width, wire, (0, sign * (start + pitch * (k + .5)), 0), box, bool((first + k) % 2))

    def done(self):
        return {bone: {'p': np.concatenate([x[0] for x in v]), 'n': np.concatenate([x[1] for x in v]), 'uv': np.concatenate([x[2] for x in v]), 'shape': np.concatenate([x[3] for x in v])} for bone, v in self.parts.items()}, Image.fromarray(self.sheet)


def nunchaku(folder=PICTURES):
    J = Jointed((1024, 256)); steel = (0, 200, 1024, 56); J.plain((112, 110, 108), steel); w = Weapon('nunchaku', folder); w.swatch('dark', (40, 36, 33)); x0, _, x1, _ = w.box(); mid = np.mean(w.rows(1200)); top = float(x1) - 1
    half = lambda x: lerp(x, (x0, 30), (x0 + 6, 62), (x0 + 22, 92), (x0 + 50, 113), (x0 + 90, 124), (300, 127), (940, 119), (1580, 96), (1584, 101), (1700, 97), (1738, 84), (1766, 62), (1778, 42), (top, 12)); xs = [x0, x0 + 6, x0 + 22, x0 + 50, x0 + 90, 300, 940, 1580, 1584, 1700, 1738, 1766, 1778, top]
    w.loft([(x, mid, half(x), None, None) for x in xs], 'stick', 16, depth=1., cap='dark', along=lambda x: lerp(x, (x0, x0 + 26), (x0 + 50, x0 + 58), (x0 + 90, x0 + 90), (1738, 1738), (top, 1752)))
    for x in (362, 494, 628, 760, 890):      # five rows of six studs, at the places the picture shows them
        r, a0 = half(x), math.asin(49 / 127)
        for a in (a0, -a0, math.pi / 2, -math.pi / 2, math.pi - a0, math.pi + a0):
            out = np.array([0, -math.sin(a), math.cos(a)]); side = np.array([0, math.cos(a), math.sin(a)]); c = np.array([x, mid, 0]) + out * r; foot = [c + 25 * (math.cos(t) * np.array([1., 0, 0]) + math.sin(t) * side) - 3 * out for t in np.linspace(0, 2 * math.pi, 6, endpoint=False)]; ridge = [c + .74 * (q - c + 3 * out) + 9 * out for q in foot]; high = c + 14 * out; px, py = x, mid - math.copysign(49, math.sin(a)); near = lambda k, t: (px + t * math.cos(math.pi * k / 3), py + t * math.sin(math.pi * k / 3))
            tris = [t for i in range(6) for t in ((foot[i], foot[(i + 1) % 6], ridge[(i + 1) % 6]), (foot[i], ridge[(i + 1) % 6], ridge[i]), (ridge[i], ridge[(i + 1) % 6], high), (foot[(i + 1) % 6], foot[i], c - 3 * out))]; uv = [t for i in range(6) for t in ((near(i, 22), near(i + 1, 22), near(i + 1, 15)), (near(i, 22), near(i + 1, 15), near(i, 15)), (near(i, 15), near(i + 1, 15), (px, py)), ((px, py),) * 3)]
            w.add(tris, uv, f'stud{x}{a:.1f}')
    long = .292; s = long / (top - x0); end = .1985; box = (0, 0, 1024, 196); made = J.cut('body', w, box, s, (top - end / s, mid), slim=.94, smooth=50); eye = dict(length=.024, width=.022, wire=.005); J.ring('body', 'eye', **eye, at=(0, end + .0068, 0), box=steel, around=12)
    J.again('stick', made, box, TURN, (0, end + .0138, 0), .94, 50); J.ring('stick', 'eye', **eye, at=(0, .007, 0), box=steel, around=12)
    for i in range(3): J.links(f'c{i}', 1, .034, .019, .0052, i + 1, steel)
    return J.done()


def weight(folder):
    """The pyramid on the chain's end, six-sided, its broad face towards the viewer."""
    w = Weapon('chainweight', folder); x0, _, x1, _ = w.box(); mid = 557. * .981; at = lambda x: w.rows(x); xs = [x0 + 2, 268, 274, 290, 300, 622, x1 - 3]; rows = [at(x) for x in xs]; mid = float(np.mean(rows[-2])); h = [(b - a) / 2 for a, b in rows]
    w.loft([(x, mid if i != 6 else float(np.mean(rows[6])), max(4., q), None, .8 * max(4., q)) for i, (x, q) in enumerate(zip(xs, h))], 'weight', shape='hex', wrap=0., fit=.95); return w, x0 + 2., mid


STEEL = (100, 99, 100)


def sickle(folder):
    w = Weapon('kusarigama', folder); w.swatch('steel', (104, 106, 110), .14)
    bar = [(216, 219, 332), (262, 207, 337), (1218, 207, 337), (1248, 233, 337), (1330, 234, 338), (1560, 234, 312), (1598, 234, 312), (1622, 234, 350), (1722, 234, 354), (1752, 226, 372), (1773, 217, 372), (1843, 237, 372), (1849, 246, 366)]
    deep = lambda x: lerp(x, (216, 38), (262, 46), (1218, 46), (1248, 30), (1622, 27), (1780, 32), (1843, 32), (1849, 26)); w.loft([(x, (a + b) / 2, (b - a) / 2, None, deep(x)) for x, a, b in bar], 'bar', shape='box', cap='steel', wrap=.2, edge='steel')
    path = np.array([(302, 322), (302, 478), (326, 502), (1126, 502), (1146, 482), (1146, 322)], float); stations = []
    for i, p in enumerate(path):
        ways = [q / np.linalg.norm(q) for q in ((p - path[i - 1]) if i else None, (path[i + 1] - p) if i < len(path) - 1 else None) if q is not None]; d = np.sum(ways, 0); d /= np.linalg.norm(d); stations.append((*p, 21. / max(.7, float(d @ ways[0])), math.atan2(-d[0], d[1]), 19.))
    w.loft(stations, 'guard', shape='box', wrap=.2, edge='steel'); w.stud(1808, 281, 32, 28, 42, 'bolt'); grid = []; end = (1796.5, 1314.)
    for y in np.r_[250, 290, 330, 372, np.arange(400, 1170, 70), 1176, 1200, 1235, 1270, 1298]:
        a, b = w.cols(y, 1800 if y < 1176 else 1790); a = 1756. if y < 372 else a; full = lerp(y, (330, 1), (1170, .85), (1314, 0.05)); ridge = lerp(y, (330, .30), (430, .42), (1170, .2), (1314, .4)); wide = b - a; grid.append([(a, y, 0 if y > 372 else 6.), (a + ridge * wide, y, 15 * full), (a + .72 * wide, y, 15 * full), (b, y, 6 * full)])
    grid.append([(*end, 0.)] * 4); w.sheet(grid, 'blade'); return w


def kusarigama(folder=PICTURES):
    J = Jointed((1024, 1024)); steel = (520, 720, 496, 64); J.plain(STEEL, steel); butt, s = -.129, .488 / (1850 - 216); J.cut('body', sickle(folder), (0, 0, 1024, 700), s, (216 - butt / s, 272), smooth=24)
    eye = dict(length=.030, width=.028, wire=.0066); J.ring('body', 'eye', **eye, at=(0, butt - .0065, 0), box=steel, around=12)
    for i in range(9): J.links(f'c{i}', 3, .03, .022, .0062, 1 + 3 * i, steel, -1)
    w, x0, mid = weight(folder); J.cut('weight', w, (0, 720, 512, 300), .125 / (w.box()[2] - x0), (x0, mid), TURN, (0, -.018, 0), smooth=20); J.ring('weight', 'eye', **eye, at=(0, -.0078, 0), box=steel, quarter=False, around=12); return J.done()


def chain(folder=PICTURES):
    J = Jointed((512, 512)); steel = (0, 312, 512, 80); J.plain(STEEL, steel); pitch = .1 / 3; link = dict(pitch=pitch, width=.026, wire=.0074, box=steel); eye = dict(length=.034, width=.032, wire=.0078, box=steel, around=12)
    for k in range(3): J.ring('body', f'link{k}', pitch + .0148, .026, .0074, (0, .05 - pitch * (k + .5), 0), steel, bool(k % 2))
    for i in range(4): J.links(f't{i}', 1, first=1 + i, sign=-1, **link)
    J.ring('t4', 'eye', at=(0, -.0095, 0), quarter=True, **eye)
    for i in range(10): J.links(f'c{i}', 3, first=1 + 3 * i, **link)
    w, x0, mid = weight(folder); J.ring('weight', 'eye', at=(0, .0095, 0), quarter=True, **eye); J.cut('weight', w, (0, 0, 512, 300), .135 / (w.box()[2] - x0), (x0, mid), None, (0, .021, 0), smooth=20); return J.done()


def turned(w, xs, group, mid, sides, cap, along=None, trim=2.):
    w.loft([(x, mid, max(3., (np.ptp(w.rows(x)) - 2 * trim) / 2), None, None) for x in xs], group, sides, depth=1., cap=cap, along=along)


def monowhip(folder=PICTURES):
    J = Jointed((1024, 512)); steel, glow = (0, 440, 900, 64), (920, 440, 96, 64); J.plain((110, 108, 104), steel); J.sheet[440:504, 920:1016] = (255, 238, 150); w = Weapon('monowhip', folder); w.swatch('steel', (58, 56, 55)); x0, _, x1, _ = w.box(); axis = lambda x: float(np.mean(w.rows(x)))
    at, low, high = w.outline(226, x1 - 6, 2, 3.); half = (high - low) / 2 - 1.5; mid = axis(1000)
    w.loft([(at[i], float((low[i] + high[i]) / 2), float(half[i]), None, None) for i in chosen(at, half, off=2.2)], 'handle', 20, depth=1., cap='steel', along=lambda x: lerp(x, (226, 366), (400, 392), (440, 440), (x1, float(x1)))); s = .296 / (x1 - 6 - 226); p = np.array(w.p[0]); xs = p[..., 0]; centre = np.interp(xs, at, ndimage.gaussian_filter1d((low + high) / 2, 20)); w.p[0] = np.stack((xs, p[..., 1] - centre + mid, p[..., 2]), -1)
    J.cut('body', w, (0, 0, 1024, 250), s, (x1 - 6 - .209 / s, mid), slim=.92); J.ring('body', 'ring', .034, .028, .0066, (0, -.097, 0), steel, around=14)
    t = Weapon('monowhiptip', folder); t.swatch('steel', (96, 92, 88)); tx0, _, tx1, _ = t.box(); at, low, high = t.outline(tx0 + 6, tx1 - 4, 2, 3.); half = (high - low) / 2 - 2; tm = float(np.mean((low + high) / 2)); sw = .062 / (tx1 - tx0); own = [(float(at[i]), float((low[i] + high[i]) / 2), float(max(1.5, half[i])), None, None) for i in chosen(at, half, off=2.)]; t.loft(own, 'tip', 16, depth=1., cap='steel'); q = np.array(t.p[0]); c = np.interp(q[..., 0], at, (low + high) / 2); t.p[0] = np.stack((q[..., 0], q[..., 1] - c + tm, q[..., 2]), -1)
    J.cut('tip', t, (0, 260, 512, 170), sw, (tx0, tm), None, (0, .138, 0), slim=.95); return (*J.done(), {'line': glow})


BONES = ['whipbone0'] + [f'whipbone{i:02d}' for i in range(1, 9)]
ALONG = np.cumsum([.2176563, .1811241, .2052981, .2557753, .2409591, .2487121, .2580725, .2485803, .2405529])


def whip(folder=PICTURES):
    J = Jointed((1024, 512)); w = Weapon('whip', folder); w.swatch('dark', (60, 32, 24)); x0, _, x1, _ = w.box(); braid, strap = (0, 300, 1024, 180), (0, 484, 1024, 28); J.plain((84, 43, 32), strap)
    at, low, high = w.outline(x0 + 4, x1 - 2, 2, 4.); low = low.copy(); near = at < 330; c0 = 300.; high = np.where(near, np.minimum(high, c0 + np.sqrt(np.maximum(0, 1 - ((at - 240) / 168) ** 2)) * 160), high); low = np.where(near, np.maximum(low, c0 - np.sqrt(np.maximum(0, 1 - ((at - 240) / 168) ** 2)) * 165), low); half = np.maximum(6, (high - low) / 2 - 2)
    w.loft([(float(at[i]), float((low[i] + high[i]) / 2), float(half[i]), None, None) for i in chosen(at, half, off=3.)], 'grip', 18, depth=1., cap='dark'); mid = float(np.mean((low + high) / 2)); p = np.array(w.p[0]); c = np.interp(p[..., 0], at, ndimage.gaussian_filter1d((low + high) / 2, 30)); w.p[0] = np.stack((p[..., 0], p[..., 1] - c + mid, p[..., 2]), -1)
    s = .32 / (x1 - x0); J.cut('body', w, (0, 0, 1024, 290), s, (x1 - .222 / s, mid), slim=.84)
    source = Image.open(Path(folder) / 'whip.png').convert('RGB').crop((440, 205, 1360, 395)); J.picture(Image.fromarray(dimmed((np.asarray(source) * .86).astype(np.uint8))), braid)
    loop = np.array([(0, -.088, 0), (.003, -.120, -.008), (.006, -.141, -.040), (.006, -.145, -.090), (0, -.132, -.135), (-.006, -.115, -.112), (-.006, -.112, -.065), (-.003, -.112, -.020)])
    P = np.vstack((loop, loop[:1])); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; f = CubicSpline(d, P, bc_type='periodic'); rings = []; n = 16
    for k in range(n): c = f(d[-1] * k / n); way = f(d[-1] * k / n, 1); way /= np.linalg.norm(way); up = np.array([1., 0, 0]); up -= way * (up @ way); up /= np.linalg.norm(up); out = np.cross(way, up); rings.append([c + a * up * .0042 + b * out * .0018 for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
    tris, px = [], []
    for k in range(n):
        for j in range(4): l, m = (j + 1) % 4, (k + 1) % n; A, B, C, D = rings[k][j], rings[k][l], rings[m][l], rings[m][j]; u = [(40 + 50 * k, 488 + 20 * (j % 2)), (40 + 50 * k, 488 + 20 * (1 - j % 2)), (90 + 50 * k, 488 + 20 * (1 - j % 2)), (90 + 50 * k, 488 + 20 * (j % 2))]; tris += [(A, B, C), (A, C, D)]; px += [(u[0], u[1], u[2]), (u[0], u[2], u[3])]
    J.add('body', 'loop', tris, px, 50)
    # the thong: 2.07 m of braid, thinning to the cracker; each stretch shows the whole braid once
    end = 2.285; radius = lambda y: lerp(y, (.205, .0128), (.30, .0118), (1.2, .0085), (1.95, .0045), (2.12, .0028), (2.172, .0024), (2.180, .0058), (2.192, .0058), (2.200, .0022), (end, .0016)); cuts = [.205]
    while cuts[-1] < 2.1: cuts.append(cuts[-1] + 9. * 2 * radius(cuts[-1]))
    cuts[-1] = end; sides = 8; tris, px = [], []
    for a, b in zip(cuts, cuts[1:]):
        ys = np.unique(np.r_[np.linspace(a, b, max(2, int(math.ceil((b - a) / .05)) + 1)), [k for k in (2.172, 2.180, 2.192, 2.200) if a < k < b]]); x, y, W, H = braid
        for u, v in zip(ys, ys[1:]):
            for j in range(sides):
                t0, t1 = 2 * math.pi * j / sides, 2 * math.pi * (j + 1) / sides; q = lambda g, t: (radius(g) * math.cos(t), g, radius(g) * math.sin(t)); e = lambda g, k: (x + 1 + (W - 2) * (g - a) / (b - a), y + 3 + (H - 6) * (abs(2 * k / sides - 1))); A, B, C, D = q(u, t0), q(u, t1), q(v, t1), q(v, t0); E, F, G, I = e(u, j), e(u, j + 1), e(v, j + 1), e(v, j); tris += [(A, B, C), (A, C, D)]; px += [(E, F, G), (E, G, I)]
    for y0, flip in ((.205, 1), (end, 0)):
        for j in range(sides): t0, t1 = 2 * math.pi * j / sides, 2 * math.pi * (j + 1) / sides; r = radius(y0); q = [(r * math.cos(t0), y0, r * math.sin(t0)), (r * math.cos(t1), y0, r * math.sin(t1)), (0, y0, 0)]; tris.append(q[::-1] if flip else q); px.append([(300, 400)] * 3)
    J.add('line', 'thong', tris, px, 60); return J.done()


CHAINS = {
    'nunchaku': {'build': nunchaku, 'item': 'sr4-nunchaku-ad74a361ab', 'models': [('wswls', '241')], 'texture': 'srebeced92_24'},
    'kusarigama': {'build': kusarigama, 'item': 'sr4-kusarigama-8f71120a2d', 'models': [('wwhip', '041')], 'texture': 'sr7bbd1c7d_04', 'pictures': ['kusarigama', 'chainweight']},
    'chain': {'build': chain, 'item': 'sr4-weighted-chain-6f538ad7fb', 'models': [('wwhip', '051')], 'texture': 'srb82b6da2_05', 'pictures': ['chainweight']},
    'whip': {'build': whip, 'item': 'sr4-whip-eab35fc25c', 'models': [('wwhip', '021')], 'texture': 'sreab35fc_02'},
    'monowhip': {'build': monowhip, 'item': 'sr4-monofilament-whip-c44bfed9d4', 'models': [('wwhip', '031')], 'texture': 'sr2cfd9956_03', 'pictures': ['monowhip', 'monowhiptip'],
                 'kept': ['sr2cfd9956_03g.tga', 'sr2cfd9956_03g.txi']},
}


def rows_of(block, name):
    got = re.search(rf'(?m)^\s*{name} (\d+)\s*\n', block); count = int(got[1]); return got.end(), count, np.array([line.split() for line in block[got.end():].split('\n')[:count]], float)


def skinned(block, blend):
    """A mesh node bound to the whip's bones."""
    y = rows_of(block, 'verts')[2][:, 1]; W = blend(y, list(ALONG)); lines = [f'  weights {len(y)}'] + ['    ' + ' '.join(f'{BONES[i]} {v:.6f}' for i, v in enumerate(row) if v > 1e-6) for row in W]
    return block.replace('node trimesh', 'node skin', 1).rsplit('endnode', 1)[0] + '\n'.join(lines) + '\nendnode\n'


def recoloured(line, patch, size):
    """The monofilament line's node with its texture places moved into `patch` (x, y, width, height) of the new picture."""
    at, count, uv = rows_of(line, 'tverts'); x, y, w, h = patch; lo, hi = uv[:, :2].min(0), uv[:, :2].max(0); lines = line[at:].split('\n')
    new = np.array([(x + 8) / size[0], 1 - (y + h - 8) / size[1]]) + (uv[:, :2] - lo) / (hi - lo) * [(w - 16) / size[0], (h - 16) / size[1]]
    lines[:count] = [f'    {a:.6f} {b:.6f} 0' for a, b in new]; return line[:at] + '\n'.join(lines)


def thong_shadow():
    """The whip's shadow: a three-sided bar as wide as the thong, in triangles that face outwards."""
    ys = np.linspace(.21, 2.28, 24); ring = lambda y: [(.008 * math.cos(t), y, .008 * math.sin(t)) for t in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]; tris = []
    for a, b in zip(ys, ys[1:]):
        for i in range(3): k = (i + 1) % 3; tris += [(ring(a)[i], ring(a)[k], ring(b)[k]), (ring(a)[i], ring(b)[k], ring(b)[i])]
    q = np.array(tris + [tuple(ring(ys[0])[::-1]), tuple(ring(ys[-1]))]); return q[:, ::-1] if np.einsum('ij,ij->i', q[:, 0], np.cross(q[:, 1], q[:, 2])).sum() < 0 else q


def model(rig, name, texture, made, patch=None, size=(1, 1)):
    """The weapon's middle part as ASCII text. `rig`: the published one's without the meshes built here: its joints and clips and,
    for the monofilament whip, the glowing line, whose colour lies in `patch` of the new picture."""
    geometry, clips = rig.split('endmodelgeom', 1); first = re.search(r'(?m)^[ \t]*node skin ', geometry); joints, line = (geometry[:first.start()], geometry[first.start():]) if first else (geometry, ''); out = []
    if line: cut = line.index('endnode') + len('endnode'); line = recoloured(line[:cut], patch, size) + line[cut:]
    for bone, v in made.items():
        parent = {'body': name, 'line': name, 'tip': 'whipbone08'}.get(bone, bone); block = mesh_node('v_' + bone, parent, v['p'], v['n'], v['uv'], texture); cast = ~np.char.startswith(v['shape'].astype(str), 'stud')      # studs are too small to cast a shadow
        dark = thong_shadow() if bone == 'line' else shadow([x for x in pieces(v['p'][cast], v['shape'][cast]) if len(x) > 3]); block2 = mesh_node('s_' + bone, parent, dark, flat(dark), np.zeros((len(dark), 3, 2)), 'null', shadow=1, render=0)
        out += [skinned(b, smooth_weights) for b in (block, block2)] if bone == 'line' else [block, block2]
    return joints + ''.join(out) + line + 'endmodelgeom' + clips
