"""The clubs and batons of `srn_weapon`, each built from its own side picture (docs/items/procedural-melee-plan.md, set 3).

The same rules as `melee_swords`. Nearly all are round: one loft along the outline. A tonfa is held by its handle, across
the shaft, so its picture is stored with the handle up and placed with `across`.
"""
import math

import numpy as np

from .melee_shapes import Weapon, lerp, spans


def turned(w, a, b, group, deep=1., smooth=1.2, off=1.1, sides=20, cap=None, shape='round', cut=None, near=None):
    """What a lathe makes of the outline from a to b; `cut(at, low, high)` corrects the outline first; `near`: a row in it, where an axe's blade runs beside the shaft."""
    at, low, high = w.outline(a, b, 1, smooth, near)
    if cut: low, high = cut(at, low, high)
    w.loft(spans(at, low, high, off, deep=lambda x, h: h * deep * getattr(w, 'slim', 1.)), group, sides, shape, cap=None if a < 10 or b > 2035 else cap, fit=.92)      # short of the picture's rim light; the weapon's own ends keep the picture's colour


def calm(w, a, b, s=16, ramp=24, tube=False, near=None):
    """For `turned`'s cut: between a and b the outline of the picture without its one-pixel steps, which a slow taper would show as a staircase. A `tube` is straight."""
    at, low, high = w.outline(max(9, a - 4 * s), min(2039, b + 4 * s), 1, s, near)
    if tube: inner = (at >= a) & (at <= b); at = at[inner]; low, high = (np.polyval(np.polyfit(at, v[inner], 1), at) for v in (low, high))
    return lambda x, lo, hi: tuple(v + (np.interp(x, at, u) - v) * np.interp(x, (a, a + ramp, b - ramp, b), (0, 1, 1, 0)) for v, u in ((lo, low), (hi, high)))


def held(length, back, y, left=True, slim=1.): s = length / 2032; return dict(metres=s, left=left, origin=(2040 - back / s if left else 8 + back / s, y), high=slim)      # `slim`: thinner than drawn, to a grip the fist closes on


def mace():
    w = Weapon('mace'); w.swatch('hollow', (62, 62, 64), .16); at, low, high = w.outline(104, 1336, 1, 1.2); mid = 1024.
    half = (high - low) / 2; w.loft([(x, m, h, None, None) for x, m, h, _, _ in spans(at, low, high, 1.1)], 'haft', 20, depth=1.)
    at, low, high = w.outline(1322, 1943, 1, 2); radius = lambda x: float(np.interp(x, at, (high - low) / 2)) / math.cos(math.radians(22.5)) if x < 1826 else float(np.interp(x, at, (high - low) / 2)); axis = float(np.median((low + high) / 2))
    # the core in the slots, its colour taken from the slot in the middle of the picture
    tris = []; ring = np.linspace(0, 2 * math.pi, 16, endpoint=False) + math.radians(11.25); stations = [(1322, 44), (1380, radius(1380) * .84), (1440, radius(1440) * .86), (1452, radius(1452) * .70), (1806, radius(1806) * .72), (1818, radius(1818) * .86), (1836, 126)]; rings = [[(x, axis + r * math.sin(a), r * math.cos(a)) for a in ring] for x, r in stations]; uv = []
    for i in range(len(rings) - 1):
        for j in range(16):
            k = (j + 1) % 16; tri = [(rings[i][j], rings[i][k], rings[i + 1][k]), (rings[i][j], rings[i + 1][k], rings[i + 1][j])]; tris += tri; shade = lambda q, s: (q[0], axis + s * (18 if 1445 < q[0] < 1812 else 26)); uv += [[shade(rings[i][j], -1), shade(rings[i][k], 1), shade(rings[i + 1][k], 1)], [shade(rings[i][j], -1), shade(rings[i + 1][k], 1), shade(rings[i + 1][j], -1)]] if 3 <= i < 4 else [[w.at('hollow', (q[0] - 1580) / 280, (j % 4) / 2 - .75) for q in one] for one in tri]
    for end in (0, -1):
        c = (stations[end][0], axis, 0.)
        for j in range(16): k = (j + 1) % 16; tri = (rings[end][j], rings[end][k], c); tris.append(tri if end else tri[::-1]); uv.append([(1700, axis)] * 3)
    w.add(tris, uv, 'core')
    # eight ribs: one profile turned about the axis, coloured from the rib just above the middle
    seen = lambda x: axis - lerp(x, (1330, 32), (1440, 70), (1822, 72), (1850, 40))
    xs = [1326, 1380, 1434, 1446, 1560, 1690, 1814, 1826, 1862]; outer = [radius(1330) * .96, radius(1380), radius(1436), radius(1446), radius(1560), radius(1690), radius(1812), radius(1822) , 118.]
    for k in range(8):
        a = math.radians(22.5 + 45 * k); c, s = math.cos(a), math.sin(a); tris, uv = [], []; R = []
        for x, r in zip(xs, outer):
            deep = min(r - 6, lerp(x, (1326, 34), (1434, 84), (1814, 92), (1862, 90))); wide = lerp(x, (1326, 15), (1434, 19), (1826, 20), (1862, 26)); section = [(deep, -wide * 1.45), (r - 8, -wide), (r, -wide * .62), (r, wide * .62), (r - 8, wide), (deep, wide * 1.45)]
            R.append([(x, axis + rr * s + tt * c, rr * c - tt * s, tt, rr - r) for rr, tt in section])
        col = lambda q: (q[0], seen(q[0]) + max(-22., min(22., q[3] * .9)))
        for i in range(len(R) - 1):
            for j in range(6):
                l = (j + 1) % 6; A, B, C, D = R[i][j], R[i][l], R[i + 1][l], R[i + 1][j]
                for tri in ((A, B, C), (A, C, D)): tris.append([q[:3] for q in tri]); uv.append([w.at('hollow', (q[0] - 1580) / 280, -.8 - q[4] / 40) for q in tri] if j in (0, 4) and i >= 2 else [col(q) for q in tri])
        for end in (0, -1):
            for j in range(1, 5): tri = (R[end][0], R[end][j], R[end][j + 1]); tri = tri if end else tri[::-1]; tris.append([q[:3] for q in tri]); uv.append([col(q) for q in tri])
        w.add(tris, uv, 'ribs')
    w.loft([(1826, axis, 126, None, None)] + [(x, axis, radius(x), None, None) for x in (1850, 1870, 1890, 1906, 1920, 1932, 1939)] + [(1943.5, axis, 8, None, None)], 'ball', 20, depth=1., along=lambda x: lerp(x, (1826, 1850), (1850, 1858), (1890, 1874), (1920, 1890), (1939, 1906), (1943.5, 1914))); return w, dict(metres=.751 / 1840, origin=(104 + .212 / (.751 / 1840), 1024))


def club():
    w = Weapon('club'); w.swatch('dark', (44, 45, 47), .12); turned(w, 9, 1392, 'shaft', off=.6, cap='dark', cut=calm(w, 130, 1340)); turned(w, 1386, 1500, 'collar', cap='dark'); turned(w, 1494, 1956, 'grip', .94, smooth=4, off=1.6, cap='dark'); turned(w, 1950, 2038, 'pommel', cap='dark'); return w, held(.763, .152, 121)


def bat():
    w = Weapon('bat'); w.swatch('wood', (176, 112, 58), .1); turned(w, 9, 100, 'knob', smooth=.8, cap='wood'); wood = calm(w, 220, 1930); turned(w, 96, 1200, 'grip', smooth=3, off=.6, cap='wood', cut=wood); turned(w, 1190, 2039, 'barrel', smooth=2, off=.6, cap='wood', cut=wood); return w, held(.95, .281, 114, False)


def baton():
    w = Weapon('baton'); w.swatch('steel', (92, 93, 95), .1); w.swatch('dark', (40, 41, 43), .12); turned(w, 9, 82, 'tip', smooth=.8, off=.8, cap='steel'); turned(w, 78, 690, 'thin', smooth=5, off=1.4, cap='steel', cut=calm(w, 110, 640, tube=True)); turned(w, 684, 1380, 'thick', smooth=3, off=1.4, cap='steel', cut=calm(w, 730, 1350, tube=True)); turned(w, 1372, 1462, 'collar', smooth=.8, off=.8, cap='steel'); turned(w, 1456, 1992, 'grip', smooth=6, off=1.6, cap='dark'); turned(w, 1986, 2038, 'pommel', smooth=.8, off=.8, cap='steel'); return w, held(.65, .122, 76)


def stunbaton():
    w = Weapon('stunbaton'); w.slim = .92; w.swatch('steel', (74, 75, 77), .1); w.swatch('dark', (38, 39, 41), .12); turned(w, 9, 404, 'head', off=1.2, sides=24, cap='dark'); turned(w, 398, 1236, 'shaft', smooth=4, off=1.4, cap='steel'); turned(w, 1222, 1296, 'guard', smooth=.8, off=.9, sides=24, cap='steel'); turned(w, 1290, 1940, 'grip', smooth=4, off=1.6, cap='dark'); turned(w, 1934, 2039, 'pommel', smooth=.9, off=.9, sides=24, cap='steel'); return w, held(.627, .14, 126, slim=w.slim)


def az150():
    w = Weapon('az150'); w.slim = .82; w.swatch('steel', (70, 71, 73), .1); w.swatch('dark', (40, 41, 43), .12)
    turned(w, 9, 170, 'pommel', sides=16, cap='dark'); turned(w, 164, 655, 'grip', smooth=5, off=1.6, cap='dark'); turned(w, 642, 912, 'box', .84, smooth=1, off=1.6, sides=16, shape='soft', cap='dark'); turned(w, 904, 1772, 'shaft', smooth=1.5, off=1.3, cap='steel'); turned(w, 1766, 2039, 'head', smooth=.9, off=1.1, sides=24, cap='dark')
    w.stud(844, 113, 32, 66, 81, 'box', 18); return w, held(.75, .182, 119, False, w.slim)


def taserclub():
    w = Weapon('taserclub'); w.slim = .82; w.swatch('steel', (78, 79, 81), .1); w.swatch('dark', (38, 39, 41), .12)
    turned(w, 9, 205, 'pommel', cap='dark'); turned(w, 200, 632, 'grip', smooth=5, off=1.6, cap='dark'); turned(w, 624, 836, 'collar', off=1.2, cap='dark'); turned(w, 826, 1842, 'shaft', smooth=4, off=1.2, cap='steel'); turned(w, 1832, 1953, 'head', smooth=1, off=.9, cap='steel')
    for near, inner in ((60, lambda x: lerp(x, (1945, 80), (2010, 80), (2016, 90), (2036, 84))), (145, lambda x: lerp(x, (1945, 128), (2015, 128), (2016, 122), (2039, 131)))):      # the two prongs of the fork
        at, low, high = w.outline(1945, 2036, 1, .8, near=near); inner = np.array([inner(x) for x in at]); low, high = (low, np.minimum(high, inner)) if near < 100 else (np.maximum(low, inner), high)
        w.loft([(x, y, h, None, lerp(x, (1945, 43), (1985, 40), (2036, 22))) for x, y, h, _, _ in spans(at, low, high, .9)], 'fork', shape='box', cap='steel', wrap=.3)
    w.loft([(1945, 106, 26, None, 25), (2008, 106, 26, None, 25), (2015, 106, 22, None, 21)], 'fork', shape='box', cap='dark', wrap=.2); w.stud(1985, 106, 10, 23, 30, 'fork', 10)
    w.loft([(722, 41, 14, None, 38), (730, 41, 20, None, 46), (786, 43, 20, None, 46), (794, 43, 14, None, 38)], 'collar', shape='box', cap='dark', wrap=.1); return w, held(.75, .156, 107, False, w.slim)


def rattan():
    w = Weapon('rattan'); w.swatch('wood', (186, 150, 96), .1); how = dict(deep=1.45, smooth=4, off=1., sides=16, cap='wood'); turned(w, 9, 1070, 'shaft', **how); turned(w, 1066, 1330, 'middle', **how); turned(w, 1326, 2039, 'grip', **how); return w, dict(held(.7, .15, 41), high=1.45)      # as thick as published: the picture's stick is too thin for the fist


def tonfa():
    w = Weapon('tonfa'); w.swatch('dark', (46, 47, 49), .1); shaft = lambda at, low, high: (np.where((at > 270) & (at < 520), 431., np.maximum(low, 425)), high)
    turned(w, 9, 160, 'cap', smooth=.8, off=1., cap='dark'); turned(w, 154, 2039, 'shaft', smooth=1.2, off=1., cap='dark', cut=shaft)
    at, low, high = w.outline(9, 452, 1, 1., near=398, along='y'); low, high = np.where(at > 420, np.interp(at, (420, 452), (low[at == 420][0], low[at == 420][0] - 14)), low), np.where(at > 420, np.interp(at, (420, 452), (high[at == 420][0], high[at == 420][0] + 14)), high)
    w.loft(spans(at, low, high, 1.2, along='y', deep=lambda y, h: min(h * 1.25, 67)), 'grip', 20, cap='dark')
    s = .6 / 2032; return w, dict(metres=s, across=True, origin=(398, 9 + .025 / s))


# as `melee_swords.SWORDS`
CLUBS = {
    'mace': {'build': mace, 'item': 'sr4-mace-cc01910405', 'models': [('wswls', '201')], 'texture': 'sr4c45ec83_20', 'parts': (['haft'], ['core'], ['ribs', 'ball'])},
    'club': {'build': club, 'item': 'sr4-club-0eabace56a', 'models': [('wswls', '141')], 'texture': 'sr0eabace5_14', 'parts': (['grip', 'pommel'], ['collar'], ['shaft'])},
    'bat': {'build': bat, 'item': 'sr4-baseball-bat-202ef7e755', 'models': [('wswgs', '091')], 'texture': 'sr1d8f6e60_09', 'parts': (['knob'], ['grip'], ['barrel'])},
    'baton': {'build': baton, 'item': 'sr4-extendable-baton-aa91d3d2e3', 'models': [('wswls', '171')], 'texture': 'srd1aaa8cd_17', 'parts': (['grip', 'pommel'], ['collar', 'thick'], ['thin', 'tip'])},
    'stunbaton': {'build': stunbaton, 'item': 'sr4-stun-baton-7f6ac2799c', 'models': [('wswls', '111')], 'texture': 'sr_stbaton_11', 'parts': (['grip', 'pommel'], ['guard'], ['shaft', 'head'])},
    'az150': {'build': az150, 'item': 'sr4-az-150-stun-baton-6814da7647', 'models': [('wswls', '091')], 'texture': 'sr01fdfcd3_09', 'parts': (['pommel', 'grip'], ['box'], ['shaft', 'head'])},
    'taserclub': {'build': taserclub, 'item': 'sr4-jupiter-taser-club-e35e6a838a', 'models': [('wswls', '161')], 'texture': 'srd88e01a2_16', 'parts': (['pommel', 'grip'], ['collar'], ['shaft', 'head', 'fork'])},
    'tonfa': {'build': tonfa, 'item': 'sr4-tonfa-0cf54e380b', 'models': [('wswls', '221')], 'texture': 'srb8bdf709_22', 'parts': (['grip'], ['cap'], ['shaft'])},
    'rattan': {'build': rattan, 'item': 'sr4-rattan-stick-1f8c423340', 'models': [('wswls', '231')], 'texture': 'sr48d86616_23', 'parts': (['grip'], ['middle'], ['shaft'])},
}
