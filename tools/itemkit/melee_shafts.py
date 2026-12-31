"""The axes, the spear and the staves of `srn_weapon`, each built from its own side picture (docs/items/procedural-melee-plan.md, set 4).

The same rules as `melee_swords`. A shaft is one loft along the outline; an axe's head is a patch between its own four edges.
In the game's pole stance the hands are .63 to .73 m apart, the left one towards the tip: a staff's grip reaches under both.
"""
import math

import numpy as np
from scipy import ndimage

from .melee_clubs import calm, held, turned
from .melee_shapes import Weapon, edged, lerp, spans


def line(points):
    """A point at each share 0..1 of a polyline's length."""
    P = np.asarray(points, float); far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; far /= far[-1]
    return lambda s: np.array([np.interp(s, far, P[:, 0]), np.interp(s, far, P[:, 1])])


def axe(w, base, edge, left, right, across, along, thick, group='blade'):
    """An axe's head as one sheet between four curves of 0..1: `base` (in the socket) and `edge` run from left to right, `left` and
    `right` from the base to the edge. thick(u, v) is the half thickness; it is 0 along the cutting edge."""
    p00, p10, p01, p11 = left(0), right(0), left(1), right(1); grid = []
    for v in along:
        row = []
        for u in across:
            q = (1 - v) * base(u) + v * edge(u) + (1 - u) * left(v) + u * right(v) - ((1 - u) * (1 - v) * p00 + u * (1 - v) * p10 + (1 - u) * v * p01 + u * v * p11); row.append((*q, thick(u, v) if v < 1 else 0.))
        grid.append(row)
    w.sheet(grid, group)


def moved(w, count, by):
    """The shapes added since `count` moved along the weapon by `by` pixels; their picture stays."""
    for p in w.p[count:]: p[..., 0] += by


def longer(w, a, b, by):
    """The stretch from a to b made longer by `by` pixels, away from the grip: what lies before a moves out. The picture stretches with it."""
    for p in w.p: x = p[..., 0].copy(); p[..., 0] = np.where(x < a, x - by, np.where(x < b, b + (x - b) * (1 + by / (b - a)), x))


def thinner(w, axis, by, but=()):
    """Every shape but those named drawn in towards the shaft's axis."""
    for p, (name, _) in zip(w.p, w.group):
        if name not in but: mid = axis(p[..., 0]); p[..., 1] = mid + (p[..., 1] - mid) * by; p[..., 2] *= by


def tomahawk():
    w = Weapon('tomahawk'); w.swatch('iron', (104, 100, 96), .16)
    at, low, high = w.outline(104, 1728, 2, 6, near=1172); w.loft(spans(at, low, high, 1.2, deep=lambda x, h: .8 * h) + [(1790, 1172, 80, None, 64)], 'haft', 18)
    w.loft([(1734, 1172, 90, None, 70), (1742, 1172, 98, None, 78), (1762, 1172, 98, None, 78), (1772, 1172, 106, None, 74), (1905, 1172, 106, None, 74), (1932, 1172, 99, None, 69), (1943, 1172, 88, None, 60)], 'binding', 20, 'soft', wrap=.3, cap='iron')
    # the head: between the cutting arc, both side outlines and the socket; its base sits inside the binding, whose rounded edge would leave a gap
    base = 1100.; ys = np.arange(700, 1046, 4.); left = ndimage.gaussian_filter1d(np.array([w.cols(y, 1850)[0] for y in ys]), 2.); right = lambda y: w.cols(min(max(y, 556), 1045), 1880)[1]
    xs = np.arange(1502, 1906, 4.); arc = ndimage.gaussian_filter1d(np.array([w.rows(x, 700 if x < 1700 else 800)[0] for x in xs]), 2.); top = 557.
    L = lambda v: np.array([np.interp(base + (ys[0] - base) * v, ys, left), base + (ys[0] - base) * v]); R = lambda v: np.array([right(base + (top - base) * v), base + (top - base) * v]); C = lambda u: np.array([lerp(u, (0, xs[0]), (1, xs[-1])), np.interp(lerp(u, (0, xs[0]), (1, xs[-1])), xs, arc)])
    body = lambda u, v: lerp(v, (0, 46), (.15, 34), (.45, 20), (.86, 10.5), (1, 0)) * lerp(min(u, 1 - u), (0, .5), (.035, .82), (.1, 1.))
    axe(w, lambda u: L(0) + (R(0) - L(0)) * u, C, L, R, [0, .035, .1, .2, .3, .4, .5, .6, .7, .8, .9, .965, 1.], [0, .1, .22, .34, .46, .58, .7, .8, .86, 1.], body, 'head')
    ys = np.arange(1262, 1500, 2.); a, b = (ndimage.gaussian_filter1d(v, 1.2) for v in np.array([w.cols(y, 1840) for y in ys]).T); a[ys < 1290], b[ys < 1290] = a[ys >= 1290][0], b[ys >= 1290][0]
    w.loft(spans(ys, a, b, 1.2, along='y', deep=lambda y, h: .92 * h), 'poll', 18, cap='iron'); s = .55 / 1840; return w, dict(metres=s, origin=(104 + .144 / s, 1172))


def combataxe():
    w = Weapon('combataxe'); w.swatch('steel', (74, 76, 80), .1); w.swatch('dark', (46, 46, 46), .12)
    for a, b, name, cap in ((348, 482, 'neck', 'steel'), (470, 502, 'neck', 'steel'), (496, 756, 'fore', 'dark'), (754, 792, 'shaft', 'steel'), (788, 1452, 'shaft', 'steel'), (1446, 1478, 'shaft', 'steel'), (1474, 1952, 'grip', 'dark'), (1948, 2039, 'pommel', 'steel')):
        short = b - a < 100; turned(w, a, b, name, smooth=.8 if short else 5, off=.8 if short else 1.4, cap=cap, near=155)
    # the head: poll at the top, cutting edge below; behind the socket its right side is not in the picture
    left = line([(w.cols(y, 130)[0], y) for y in range(20, 398, 6)] + [(8.5, 400)]); right = line([(w.cols(y, 190)[1], y) for y in range(10, 106, 6)] + [(300, 130), (300, 208)] + [(w.cols(y, 200)[1], y) for y in range(220, 480, 6)] + [(408, 482)])
    edge = line([(8.5, 400)] + [(x, w.rows(x, 440)[1]) for x in range(12, 406, 6)] + [(408, 482)])
    thick = lambda u, v: lerp(v, (0, 22), (.03, 29), (.3, 28), (.5, 19), (.86, 11), (1, 0)) * lerp(min(u, 1 - u), (0, .45), (.13, 1.))
    axe(w, line([(left(0)), (right(0))]), edge, left, right, [0, .13, .32, .5, .68, .87, 1.], [0, .03, .1, .2, .28, .35, .43, .5, .57, .64, .71, .79, .86, 1.], thick)
    w.loft([(146, 160, 30, None, 30), (156, 160, 35, None, 37), (240, 160, 40, None, 44), (320, 160, 52, None, 50), (340, 160, 53, None, 50), (358, 160, 46, None, 45), (365, 160, 38, None, 38)], 'socket', shape='box', cap='steel', wrap=.2)
    for p in w.p: p[..., 1] += 150 - np.interp(p[..., 0], (350, 480, 700, 1000, 1350, 1500, 1950), (157, 153, 146.5, 141, 140, 142, 149.5))      # the picture's haft is bent by a finger's width
    return w, held(1., .303, 150)


def macauitl():
    w = Weapon('macauitl'); w.swatch('wood', (150, 92, 44), .14); w.swatch('stone', (52, 58, 64), .14); deep = 33.
    w.frame([(80 + 50 * math.cos(a), 168 + 50 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)], 22.5, 21, 'ring')
    at, low, high = w.outline(124, 396, 1, 5); w.loft(spans(at, low, high, 1.2, deep=lambda x, h: .64 * h), 'grip', 16, 'soft', cap='wood')
    # the board, its straight edges read between the teeth; it ends in a curve
    top, low = (lambda x: lerp(x, (478, 106), (1960, 66))), (lambda x: lerp(x, (478, 229), (1960, 268))); ends = [(390, 120, 215, 28), (400, 118, 217, 29), (430, 101, 234, deep), (478, 101, 235, deep)]
    ends += [(x, top(x), low(x), deep) for x in (479, 1200, 1964)] + [(1966, 57, 278, deep), (2008, 57, 278, deep), (2022, 82, 253, deep - 2), (2033, 122, 213, deep - 5), (2039, 158, 177, deep - 9)]
    w.loft([(x, (a + b) / 2, (b - a) / 2, None, d) for x, a, b, d in ends], 'board', shape='box', cap='wood', wrap=0, edge='wood')
    for side in (0, 1):      # nine blades of stone in each edge, a wooden peg between every two
        rim, way = (top, -1) if side == 0 else (low, 1); on = np.array([w.mask[int(round(rim(x) + way * 32)), x] for x in range(460, 1985)]); starts, stops = np.flatnonzero(np.diff(np.r_[0, on.astype(int)]) == 1) + 460, np.flatnonzero(np.diff(np.r_[on.astype(int), 0]) == -1) + 460
        if len(starts) != 9: raise ValueError(f'macauitl: {len(starts)} stones on side {side}')
        for a, b in zip(starts, stops):
            grid = []
            for x, full in ((a + 1, .3), (a + 14, .72), (a + .28 * (b - a), 1.), (b - .3 * (b - a), .92), (b - 14, .72), (b - 1, .3)):
                out = w.rows(x)[side]; corner = x < a + 10 or x > b - 10; out = out + 3 * -way if corner else out; into = rim(x) - 9 * way; grid.append([(x, into, 24 * max(full, .6)), (x, into + (out - into) * .52, 23 * full), (x, out - way * 3, 5 * full), (x, out, 0.)])
            w.sheet(grid, 'teeth')
        for a, b in zip(stops, starts[1:]):
            x = (a + b) / 2; out = w.rows(x)[side]; y0, y1 = sorted((out, rim(x) - 6 * way)); w.loft([(a - 6, (y0 + y1) / 2, (y1 - y0) / 2, None, 26), (b + 6, (y0 + y1) / 2, (y1 - y0) / 2, None, 26)], 'teeth', shape='box', cap='wood', wrap=0, edge='wood')
    return w, held(1.11, .2, 168, False)


def polearm():
    w = Weapon('polearm'); w.swatch('iron', (92, 94, 96), .14); w.swatch('wood', (120, 70, 40), .12)
    straight = lambda a, b: calm(w, a, b, tube=True, near=70); under = lambda at, low, high: (np.maximum(low, 27), np.minimum(high, 100))
    turned(w, 282, 408, 'sleeve', off=1.1, cap='iron', cut=under); turned(w, 400, 1148, 'haft', smooth=4, off=1.4, cap='wood', cut=straight(430, 1130), near=70); turned(w, 1142, 1252, 'ferrule', cap='iron'); turned(w, 1246, 1688, 'grip', smooth=5, off=1.6, cap='wood')
    turned(w, 1680, 1852, 'low', smooth=3, off=1.4, cap='wood'); turned(w, 1842, 1904, 'butt', smooth=.8, cap='iron'); turned(w, 1898, 2039, 'butt', smooth=1.2, cap='iron')
    box = lambda *rows, deep: w.loft([(x, (a + b) / 2, (b - a) / 2, None, d) for x, a, b, d in rows], 'block', shape='box', cap='iron', wrap=.25)
    box((103, 34, 86, 24), (108, 28, 92, 31), (130, 28, 92, 31), deep=0); box((126, 27, 96, 34), (138, 21, 103, 43), (268, 21, 103, 43), (287, 28, 101, 38), deep=0); box((165, 11, 26, 12), (170, 8.5, 26, 17), (260, 8.5, 26, 17), (268, 12, 26, 12), deep=0)
    # the blade: from inside the block to the long edge, drawn out to a horn at both ends
    left = line([(131, 60)] + [(w.cols(y, 200)[0], y) for y in range(106, 226, 6)] + [(x, w.rows(x, 290)[0]) for x in range(92, 10, -6)] + [(9, 243)]); right = line([(272, 60), (268, 106)] + [(w.cols(y, 200)[1], y) for y in range(118, 200, 6)] + [(x, w.rows(x, 290)[0]) for x in range(262, 544, 8)] + [(547, 242)])
    edge = line([(9, 243)] + [(x, w.rows(x, 300)[1]) for x in range(12, 546, 6)] + [(547, 242)])
    thick = lambda u, v: lerp(v, (0, 22), (.3, 17), (.55, 13), (.84, 9), (1, 0)) * lerp(min(u, 1 - u), (0, .35), (.1, 1.))
    axe(w, line([(131, 60), (272, 60)]), edge, left, right, [0, .1, .22, .34, .45, .56, .67, .78, .9, 1.], [0, .13, .2, .27, .34, .42, .5, .58, .67, .76, .85, 1.], thick)
    thinner(w, lambda x: 62 + (x - 110) * .0085, .78, ('blade',)); longer(w, 420, 1130, 400); return w, held(2., .416, 78)


def spear():
    w = Weapon('spear'); w.swatch('dark', (40, 41, 43), .12); w.swatch('steel', (176, 178, 180), .06)
    turned(w, 9, 198, 'butt', smooth=1, off=1., cap='dark'); turned(w, 190, 1372, 'shaft', smooth=3, off=1.4, cap='steel', cut=calm(w, 200, 1360, tube=True)); turned(w, 1366, 1498, 'fore', smooth=1.5, off=1.4, cap='dark'); turned(w, 1490, 1712, 'neck', smooth=3, off=1.4, cap='steel', cut=calm(w, 1500, 1690, tube=True))
    w.loft([(x, 119.5, r, None, .72 * r) for x, r in ((1702, 21), (1714, 27), (1720, 36), (1729, 45), (1736, 46), (1739, 43), (1743, 46), (1749, 42), (1754, 30))], 'hub', 20, cap='dark', wrap=.3)
    for path in ([(1731, 84, 0), (1731, 58, 0), (1735, 36, 0), (1743, 20, 0), (1754, 12.5, 0)], [(1731, 156, 0), (1731, 182, 0), (1735, 203, 0), (1744, 217, 0), (1755, 222.5, 0)]): w.tube(path, (10, 9.5, 8.5, 6.5, 2.5), 'hub', 8, step=14.)
    edged(w, 1747, 2037, 116.5, lambda x, a, b: [(a, 0.), (lerp(x, (1747, a + .3 * (b - a)), (1800, a + .46 * (b - a)), (2037, (a + b) / 2)), .75 * lerp(x, (1747, 13), (1810, 12), (2037, 2))), (116.5, lerp(x, (1747, 17), (1810, 14), (2037, 2.5))), (lerp(x, (1747, b - .3 * (b - a)), (1800, b - .46 * (b - a)), (2037, (a + b) / 2)), .75 * lerp(x, (1747, 13), (1810, 12), (2037, 2))), (b, 0.)], near=116, soft=6, sharp=30, extra=(1757, 1810))
    return w, held(2.2, .8, 118, False)


def staff():
    w = Weapon('staff'); w.slim = .55; w.swatch('wood', (150, 98, 58), .1); wood = calm(w, 110, 1990, s=30)
    for a, b, name in ((9, 566, 'upper'), (560, 1560, 'grip'), (1554, 2039, 'lower')): turned(w, a, b, name, smooth=2, off=.7, sides=16, cap='wood', cut=wood)
    return w, held(1.18, .192, 52, slim=w.slim)


def cage(w, group, place, mid=63.):
    """The Stun Staff's open head: four bars around a rod, the picture's slot between them. place(x) mirrors it to the other end."""
    w.loft([(place(x), mid, r, None, r) for x, r in ((56, 13), (262, 13), (270, 24), (330, 27))], group, 12, cap='dark', wrap=.2)
    for a in (45, 135, 225, 315):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); rings = [[(place(x), mid + q * s + t * c, q * c - t * s) for q, t in ((low, -12), (out, -9), (out, 9), (low, 12))] for x, low, out in ((58, 20, 31), (80, 32, 46), (318, 32, 46), (336, 24, 36))]; tris = []
        for i in range(3):
            for j in range(4): k = (j + 1) % 4; tris += [(rings[i][j], rings[i][k], rings[i + 1][k]), (rings[i][j], rings[i + 1][k], rings[i + 1][j])]
        tris += [(rings[0][2], rings[0][1], rings[0][0]), (rings[0][3], rings[0][2], rings[0][0]), (rings[3][0], rings[3][1], rings[3][2]), (rings[3][0], rings[3][2], rings[3][3])]
        w.add(tris, [[q[:2] for q in t] for t in tris], group)


def stunstaff():
    w = Weapon('stunstaff'); w.slim = .8; w.swatch('dark', (44, 45, 47), .12); w.swatch('steel', (128, 129, 131), .1); more = 336      # the grip has five ribs more than the picture's
    even = lambda at, low, high: (np.maximum(low, 126 - high), np.minimum(high, 126 - low))      # without the catch that stands out on one side
    turned(w, 9, 38, 'head', smooth=.6, off=.7, sides=12, cap='steel'); turned(w, 35, 74, 'head', smooth=1.2, off=1.2, cap='steel', cut=even); cage(w, 'head', lambda x: x); turned(w, 322, 410, 'head', smooth=1.2, off=1.2, cap='dark', cut=even); turned(w, 402, 476, 'collar', smooth=.8, off=1., cap='steel'); turned(w, 470, 662, 'collar', smooth=2, off=1.5, cap='dark')
    w.loft([(341, 16, 6, None, 9), (346, 16, 7, None, 12), (384, 16, 7, None, 12), (389, 16, 6, None, 9)], 'head', shape='box', cap='dark', wrap=.2)
    turned(w, 656, 1095, 'grip', smooth=1, off=1.4, sides=16, cap='dark'); count = len(w.p); turned(w, 759, 1400, 'grip', smooth=1, off=1.4, sides=16, cap='dark')
    turned(w, 1394, 1578, 'low', smooth=2, off=1.5, cap='dark'); turned(w, 1572, 1646, 'low', smooth=.8, off=1., cap='steel'); turned(w, 1638, 1726, 'end', smooth=1.2, off=1.2, cap='dark', cut=even); cage(w, 'end', lambda x: 2048 - x); turned(w, 1974, 2014, 'end', smooth=1.2, off=1.2, cap='steel', cut=even); turned(w, 2011, 2039, 'end', smooth=.6, off=.7, sides=12, cap='steel')
    w.loft([(1659, 16, 6, None, 9), (1664, 16, 7, None, 12), (1702, 16, 7, None, 12), (1707, 16, 6, None, 9)], 'end', shape='box', cap='dark', wrap=.2)
    moved(w, count, more); return w, held(1.9, .707, 63, slim=w.slim)


def telestaff():
    w = Weapon('telestaff'); w.slim = .8; w.swatch('dark', (44, 45, 47), .12); w.swatch('steel', (150, 151, 153), .08); a, b = 860, 1220      # seven crossings of the grip's pattern, shown three times
    end = lambda points, name: [turned(w, x0, x1, name, smooth=s, off=o, cap=c, cut=calm(w, x0 + 8, x1 - 8, ramp=6, tube=True) if c == 'steel' else None) for x0, x1, s, o, c in points]
    end(((9, 92, .8, .8, 'dark'), (88, 344, 2, 1.2, 'steel'), (337, 356, .6, .8, 'dark'), (351, 536, 2, 1.2, 'steel'), (530, 550, .6, .8, 'dark'), (545, 652, 2, 1.2, 'steel')), 'head'); turned(w, 646, 772, 'lock', smooth=1, off=1., cap='dark')
    turned(w, 766, b, 'grip', smooth=6, off=1.4, sides=16, cap='dark'); count = len(w.p); turned(w, a, b, 'grip', smooth=6, off=1.4, sides=16, cap='dark'); moved(w, count, b - a); count = len(w.p)
    turned(w, a, 1290, 'grip', smooth=6, off=1.4, sides=16, cap='dark'); turned(w, 1282, 1404, 'low', smooth=1, off=1., cap='dark')
    end(((1398, 1510, 2, 1.2, 'steel'), (1503, 1522, .6, .8, 'dark'), (1517, 1704, 2, 1.2, 'steel'), (1698, 1716, .6, .8, 'dark'), (1711, 1962, 2, 1.2, 'steel'), (1957, 2039, .8, .8, 'dark')), 'end'); moved(w, count, 2 * (b - a)); return w, held(1.8, .908, 45, slim=w.slim)


# as `melee_swords.SWORDS`; 'solid' names shapes of many small pieces whose shadow is one block
SHAFTS = {
    'tomahawk': {'build': tomahawk, 'item': 'sr4-tomahawk-707e3f392c', 'models': [('wswls', '181')], 'texture': 'sre99544ae_18', 'parts': (['haft'], ['binding', 'poll'], ['head']), 'turned': True},
    'combataxe': {'build': combataxe, 'item': 'sr4-combat-axe-3870814348', 'models': [('wswgs', '101')], 'texture': 'sr9849b566_10', 'parts': (['pommel'], ['grip', 'shaft'], ['fore', 'neck', 'socket', 'blade'])},
    'macauitl': {'build': macauitl, 'item': 'sr4-macauitl-76b21d59a8', 'models': [('wswls', '211')], 'texture': 'sr994ca81b_21', 'parts': (['ring'], ['grip'], ['board', 'teeth']), 'solid': ('teeth',)},
    'polearm': {'build': polearm, 'item': 'sr4-pole-arm-68ca996c08', 'models': [('wdbqs', '091')], 'texture': 'src3ccd3b0_09', 'parts': (['butt', 'low'], ['grip', 'ferrule'], ['haft', 'sleeve', 'block', 'blade'])},
    'spear': {'build': spear, 'item': 'sr4-spear-2febc2a88a', 'models': [('wdbqs', '071')], 'texture': 'sr2febc2a8_07', 'parts': (['butt'], ['shaft'], ['fore', 'neck', 'hub', 'blade'])},
    'staff': {'build': staff, 'item': 'sr4-staff-dc4c1668ea', 'models': [('wdbqs', '061')], 'texture': 'srdc4c1668_06', 'parts': (['lower'], ['grip'], ['upper'])},
    'stunstaff': {'build': stunstaff, 'item': 'sr4-stun-staff-00af501c83', 'models': [('wdbqs', '081')], 'texture': 'sr05afd23e_08', 'parts': (['end', 'low'], ['grip'], ['collar', 'head']), 'solid': ('head', 'end')},
    'telestaff': {'build': telestaff, 'item': 'sr4-telescopic-staff-323c015a0e', 'models': [('wdbqs', '101')], 'texture': 'sr893e13e4_10', 'parts': (['end', 'low'], ['grip'], ['lock', 'head'])},
}
