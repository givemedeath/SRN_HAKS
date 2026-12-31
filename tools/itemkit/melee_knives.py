"""The knives of `srn_weapon`, each built from its own side picture (docs/items/procedural-melee-plan.md, set 2).

The same rules as `melee_swords`. A katar is held by a grip that lies across the blade: `across` turns it a quarter. The
Cougar Knife's own picture is lost; its side picture here is the published knife seen straight from the side.
"""
import numpy as np

from .melee_shapes import Weapon, lerp, smoothed, spans, chosen


def grid(w, at, low, high, rows, off=.6, extra=(), tip=None):
    """A blade's grid from its outline: rows(x, top, bottom) gives (y, half thickness) across it, `tip` the point at its left end."""
    picks = sorted(set(chosen(at, low, high, off=off)) | {int(abs(at - x).argmin()) for x in extra}); out = [[(at[i], y, t) for y, t in rows(at[i], low[i], high[i])] for i in picks]
    return ([[(tip[0], tip[1], 0.)] * len(out[0])] if tip else []) + out


def held(length, back, y): s = length / 2032; return dict(metres=s, left=True, origin=(2040 - back / s, y))


def grip(w, a, b, group='grip', deep=.62, keep=None, smooth=2, off=1., sides=16, shape='soft', cap=None, start=None):
    """A handle along the outline from a to b; `keep(x, low, high)` cuts off what sticks out of it."""
    at, low, high = w.outline(a, b, 1, smooth)
    if keep: low, high = np.array([keep(x, l, h) for x, l, h in zip(at, low, high)]).T
    parts = spans(at, low, high, off, deep=lambda x, h: h * (deep(x) if callable(deep) else deep)); w.loft(([(start, *parts[0][1:])] if start is not None else []) + parts, group, sides, shape, cap=cap)


def ceramic():
    w = Weapon('ceramic'); w.swatch('white', (214, 209, 198), .05)
    at, low, high = w.outline(10, 1120, 1, 0); low, high = (np.where(at > 60, smoothed(v, 6), smoothed(v, 2)) for v in (low, high)); low = np.maximum(low, np.where(at > 1040, 44, 0)); high = np.minimum(high, 291)
    def rows(x, a, b):
        full = min(1., (b - a) / 120); r = min(max(a + .3 * (b - a), lerp(x, (10, 104), (150, 128), (300, 152), (450, 165), (1035, 165), (1065, 210), (1090, 270))), b - .08 * (b - a)); return [(a, 6 * full), (a + 5 * full, 8 * full), (r, 10 * full), (b, lerp(x, (1070, 0), (1100, 8)))]
    w.sheet(grid(w, at, low, high, rows, extra=(1035, 1065, 1090), tip=(8.2, 101)), 'blade')
    w.cross(np.arange(9, 381, 3.), None, (0, 999), (lambda y: lerp(y, (9, 1084), (35, 1075), (62, 1104), (200, 1112), (300, 1104), (345, 1112), (380, 1130)), lambda y: lerp(y, (9, 1106), (30, 1128), (60, 1150), (200, 1160), (300, 1178), (350, 1167), (380, 1147))), lambda y: lerp(y, (9, 26), (60, 62), (200, 78), (300, 60), (380, 18)), 'guard', 'white', off=1.5)
    grip(w, 1125, 2036, cap='white', keep=lambda x, l, h: (max(l, lerp(x, (1125, 52), (1210, 46), (1230, 0))), min(h, lerp(x, (1125, 285), (1200, 285), (1230, 999))))); return w, held(.402, .109, 175)


def knife():
    w = Weapon('knife'); w.swatch('steel', (150, 148, 145), .12); w.swatch('dark', (40, 41, 43), .15)
    at, low, high = w.outline(10, 1090, 1, 0); low, high = (np.where(at > 60, smoothed(v, 6), smoothed(v, 2)) for v in (low, high)); at0, _, raw = w.outline(10, 1090, 1, 0); high = np.where(at > 960, raw, high); low = np.maximum(low, np.where(at > 1000, 45, 0)); high = np.where(at > 1075, 251, high)
    def rows(x, a, b):
        full = min(1., (b - a) / 120); r = min(max(a + .15 * (b - a), lerp(x, (10, 117), (100, 126), (600, 139), (900, 146), (960, 160), (1000, 215), (1020, 238))), b - .06 * (b - a)); return [(a, 6 * full), (a + 4 * full, 8 * full), (r, 9 * full), (b, lerp(x, (998, 0), (1022, 8)))]
    w.sheet(grid(w, at, low, high, rows, extra=(900, 960, 998, 1022), tip=(8.2, 117)), 'blade')
    w.cross(np.arange(11, 336, 3.), None, (0, 999), (lambda y: lerp(y, (11, 1040), (45, 1020), (100, 1040), (240, 1088), (300, 1117), (335, 1136)), lambda y: lerp(y, (11, 1062), (28, 1114), (45, 1126), (150, 1148), (250, 1171), (290, 1175), (325, 1163), (335, 1158))), lambda y: lerp(y, (11, 40), (45, 66), (170, 76), (290, 58), (335, 24)), 'guard', 'steel', off=1.5)
    grip(w, 1130, 1916, cap='dark', keep=lambda x, l, h: (max(l, lerp(x, (1130, 42), (1200, 0))), min(h, lerp(x, (1130, 246), (1205, 252), (1225, 999)))))
    grip(w, 1912, 2036, 'pommel', .66, cap='steel'); return w, held(.509, .109, 165)


def survival():
    w = Weapon('survival'); w.swatch('steel', (58, 60, 54), .12); w.swatch('dark', (40, 42, 42), .15)
    at, low, high = w.outline(10, 1150, 1, 0); raw = high.copy(); low, high = (np.where(at > 60, smoothed(v, 6), smoothed(v, 2)) for v in (low, high)); high = np.where(at > 960, smoothed(raw, 2), high); low = np.maximum(low, np.where(at > 1040, 146, 0)); high = np.where(at > 1108, 404, high)
    def rows(x, a, b):
        full = min(1., (b - a) / 200); r = min(max(a + .15 * (b - a), lerp(x, (10, 224), (250, 226), (500, 240), (1040, 229), (1075, 300), (1100, 392))), b - .3 * (b - a) if x < 1040 else b - 6); e = min(max(r + 4, lerp(x, (10, 226), (100, 295), (300, 356), (500, 380), (1000, 376))), b - 2); return [(a, 4 * full), (a + 8 * full, 8 * full), (r, 10 * full), (e, 6 * full if x < 1000 else 8), (b, lerp(x, (1004, 0), (1030, 6)))]
    w.sheet(grid(w, at, low, high, rows, extra=(1004, 1030, 1040, 1075), tip=(8.2, 223)), 'blade')
    w.cross(np.arange(84, 491, 3.), None, (0, 999), (lambda y: lerp(y, (84, 1086), (100, 1069), (130, 1073), (250, 1121), (395, 1140), (412, 1118), (450, 1127), (480, 1142), (490, 1155)), lambda y: lerp(y, (84, 1106), (110, 1138), (150, 1163), (250, 1174), (340, 1200), (400, 1210), (450, 1194), (480, 1180), (490, 1170))), lambda y: lerp(y, (84, 34), (130, 76), (250, 94), (400, 72), (490, 22)), 'guard', 'steel', off=1.5)
    grip(w, 1160, 1900, deep=.6, cap='dark', smooth=3, keep=lambda x, l, h: (max(l, lerp(x, (1160, 150), (1200, 124), (1250, 121), (1700, 123), (1870, 135), (1900, 0))), min(h, lerp(x, (1160, 370), (1235, 384), (1245, 999))))); grip(w, 1896, 2036, 'pommel', .64, cap='steel')
    w.loft([(1245, 95, 68, None, 20), (1263, 95, 84, None, 25), (1422, 95, 84, None, 25), (1440, 95, 68, None, 20)], 'screen', shape='box', cap='dark', edge='dark', wrap=.1); w.loft([(1524, 146, 28, None, 24), (1536, 146, 33, None, 28), (1664, 148, 33, None, 28), (1684, 152, 24, None, 24)], 'screen', shape='box', cap='dark', edge='dark', wrap=.1); return w, held(.469, .141, 258)


def vibroknife():
    w = Weapon('vibroknife'); w.swatch('steel', (96, 95, 94), .12); w.swatch('dark', (36, 37, 39), .15)
    at, low, high = w.outline(10, 1080, 1, 0); high = np.where(at > 60, np.where(at > 970, high, smoothed(high, 5)), smoothed(high, 2)); low = np.where(at < 335, smoothed(low, 3), low); low = np.maximum(low, np.where(at > 990, 60, 0)); high = np.where(at > 1050, 262, high)
    def rows(x, a, b):
        full = min(1., (b - a) / 120); r = min(max(a + .25 * (b - a), lerp(x, (10, 89), (30, 93), (150, 130), (300, 155), (450, 163), (985, 173), (1000, 250))), b - .06 * (b - a)); f0, f1 = (114, 150) if x > 450 else (a + (r - a) * .4, a + (r - a) * .8); T = 9 * full; cut = 3.6 * lerp(x, (570, 0), (580, 1), (960, 1), (970, 0)); return [(a, 4 * full), (a + min(5, .3 * (f0 - a)), 6 * full), (f0, T), (f0 + (f1 - f0) * .14, T - cut), (f1 - (f1 - f0) * .14, T - cut), (f1, T), (max(r, f1 + .5), T), (b, lerp(x, (995, 0), (1015, 7)))]
    w.sheet(grid(w, at, low, high, rows, off=1.6, extra=(570, 580, 960, 970, 985, 995, 1015), tip=(8.2, 88)), 'blade')
    w.cross(np.arange(11, 311, 3.), None, (0, 999), (lambda y: lerp(y, (11, 1050), (30, 1034), (60, 1023), (100, 1005), (140, 1020), (250, 1066), (280, 1079), (310, 1090)), lambda y: lerp(y, (11, 1088), (45, 1101), (100, 1122), (225, 1154), (260, 1143), (310, 1114))), lambda y: lerp(y, (11, 32), (50, 62), (150, 78), (250, 62), (310, 28)), 'guard', 'steel', off=1.5)
    grip(w, 1105, 1962, cap='steel', smooth=1.5, off=1.4, keep=lambda x, l, h: (max(l, 41 if x < 1315 else 0), min(h, lerp(x, (1105, 255), (1155, 256), (1165, 999)))))
    w.loft([(1137, 48, 8, None, 15), (1150, 45, 11, None, 18), (1284, 45, 11, None, 18), (1297, 48, 8, None, 15)], 'grip', shape='box', cap='steel', edge='steel', wrap=.1); w.frame([(1958, 98), (1985, 104), (2028, 141), (2029, 235), (2003, 257), (1958, 262)], 8, 12, 'ring'); return w, held(.431, .101, 155)


def sai():
    w = Weapon('sai'); w.swatch('steel', (150, 146, 142), .1); w.swatch('dark', (34, 35, 37), .15)
    at, low, high = w.outline(10, 1300, 1, 4, near=377); w.loft([(8.2, 377.5, 1.5, None, 1.2)] + [(x, y, h, None, h * .85) for x, y, h, _, _ in spans(at, low, high, .8)][1:] + [(1480, 372, 45, None, 40)], 'blade', 8, cap='steel', wrap=.25)
    at, low, high = w.outline(1318, 1482, 1, 2, near=377); low, high = np.maximum(low, 285), np.minimum(high, 466); w.sheet(grid(w, at, low, high, lambda x, a, b: [(a, 14), (a + .22 * (b - a), 30), ((a + b) / 2, 39), (b - .22 * (b - a), 30), (b, 14)], off=1.5), 'hub')
    radii = (36, 32, 30, 30, 31, 30, 28, 25, 21, 14, 1.5)
    w.tube([(1405, 372, 0), (1402, 300, 0), (1403, 200, 0), (1390, 135, 0), (1350, 102, 0), (1290, 95, 0), (1150, 93, 0), (1070, 62, 0), (1013, 12, 0)], radii, 'prongs', flat=.85, step=7); w.tube([(1400, 377, 0), (1398, 450, 0), (1396, 560, 0), (1381, 620, 0), (1340, 648, 0), (1280, 652, 0), (1130, 652, 0), (1055, 682, 0), (985, 743, 0)], radii, 'prongs', flat=.85, step=7)
    grip(w, 1476, 1526, 'collar', .9, sides=16, shape='round', cap='steel'); grip(w, 1518, 1906, deep=.86, sides=16, shape='round', cap='dark', smooth=3, off=1.5); grip(w, 1902, 2036, 'pommel', .9, sides=16, shape='round', cap='steel'); return w, held(.624, .121, 371)


def katar():
    w = Weapon('katar'); w.swatch('steel', (74, 73, 72), .14); w.swatch('leather', (78, 72, 66), .16)
    at, low, high = w.outline(10, 1060, 1, 0, near=302); low, high = (np.where(at > 40, smoothed(v, 10), smoothed(v, 2)) for v in (low, high)); low, high = np.where(at > 1015, 68, low), np.where(at > 1015, 534, high)
    def rows(x, a, b):
        T = lerp(x, (10, 1), (200, 9), (1030, 15)); cut = lerp(x, (430, 0), (560, 4), (1030, 6)); y = lambda *p: min(max(lerp(x, *p), a + .02 * (b - a)), b - .02 * (b - a)); u, u2, l2, l = y((10, 301), (200, 298), (1030, 222)), y((10, 301.5), (450, 299), (1030, 249)), y((10, 302.5), (450, 304), (1030, 352)), y((10, 303), (200, 306), (1030, 377)); return [(a, .8), (u, T), (u2, T - cut), (302, T - cut * .3), (l2, T - cut), (l, T), (b, .8)]
    w.sheet(grid(w, at, low, high, rows, extra=(200, 450, 560), tip=(8.2, 302)), 'blade')
    top, end = 9.5, 583; w.cross(np.arange(top, end, 3.), None, (0, 999), (lambda y: lerp(y, (top, 1100), (60, 1040), (75, 1031), (515, 1031), (530, 1040), (end, 1095)), lambda y: lerp(y, (top, 1185), (76, 1185), (92, 1162), (118, 1150), (475, 1150), (500, 1160), (518, 1185), (end, 1185))), lambda y: 62, 'frame', 'steel', off=1.5)
    for near, side in ((45, 0), (545, 1)):
        at, low, high = w.outline(1150, 2036, 1, 1.5, near=near)
        if side: low = np.maximum(np.where(at < 1205, 518, low), 463)
        else: high = np.minimum(np.where(at < 1205, 75, high), 128)
        w.loft([(x, y, h, None, lerp(x, (1150, 60), (1600, 64), (2036, 88))) for x, y, h, _, _ in spans(at, low, high, 1.5)], 'bars', shape='box', cap='steel', edge='steel', wrap=.2)      # broad straps along the forearm, as published
    ys = np.arange(112, 482, 2.); lo, hi = np.array([[lerp(y, (112, 1340), (150, 1336), (237, 1337), (337, 1354), (437, 1363), (482, 1378)), lerp(y, (112, 1468), (150, 1472), (237, 1499), (337, 1521), (437, 1550), (482, 1562))] for y in ys]).T; seen = np.array([w.cols(y, 1430) for y in ys]); ok = (ys > 145) & (ys < 445); lo, hi = np.where(ok, smoothed(np.where(ok, seen[:, 0], lo), 3), lo), np.where(ok, smoothed(np.where(ok, seen[:, 1], hi), 3), hi)
    w.loft(spans(ys, lo, hi, 2., along='y', deep=lambda y, h: h * .62), 'grip', 16, cap='leather')
    for y in (98, 486): w.stud(1093, y, 29, 58, 74, 'frame')
    s = .601 / 2032; return w, dict(metres=s, across=True, origin=(8 + .444 / s, 297))


def kris():
    w = Weapon('kris'); w.swatch('steel', (92, 88, 86), .14); w.swatch('wood', (52, 38, 34), .16)
    grip(w, 10, 592, sides=18, shape='round', cap='wood', smooth=2, off=1.2, deep=lambda x: lerp(x, (10, .5), (60, .5), (190, .72), (592, .8)), keep=lambda x, l, h: (max(l, lerp(x, (520, 0), (530, 175), (592, 160))), min(h, lerp(x, (505, 999), (506, 336), (524, 322), (548, 342), (592, 342)))))
    w.cross(np.arange(11, 457, 3.), None, (0, 999), (lambda y: lerp(y, (11, 592), (150, 579), (350, 546), (440, 525), (456, 530)), lambda y: lerp(y, (11, 622), (30, 627), (100, 627), (170, 619), (300, 604), (400, 584), (456, 582))), lambda y: lerp(y, (11, 15), (100, 26), (235, 60), (350, 26), (456, 15)), 'guard', 'steel', off=1.5)
    at, low, high = w.outline(596, 2036, 1, 0); low, high = (np.where(at < 1980, smoothed(v, 6), smoothed(v, 2)) for v in (low, high)); outer = low.copy(), high.copy(); wing = at < 860; low = np.where(wing, np.maximum(low, np.interp(at, (596, 700, 780, 860), (168, 172, 181, 0))), low); high = np.where(wing, np.minimum(high, np.interp(at, (596, 780, 850, 860), (316, 324, 330, 999))), high)
    def rows(x, a, b):
        full = min(1., (b - a) / 70); T = 11 * full; heel = lerp(x, (700, 6), (900, 0)); c = (a + b) / 2; g = .17 * (b - a); return [(a, heel), (a + .1 * (b - a), max(heel, 3 * full)), (c - g, T), (c, T - 2.5 * full), (c + g, T), (b - .1 * (b - a), max(heel, 3 * full)), (b, heel)]
    points = grid(w, at, low, high, rows, off=.8); w.sheet(points + [[(2038.5, 239, 0.)] * 7], 'blade')
    for side, (a, inner) in enumerate(((628, ((628, 100), (650, 135), (675, 160), (740, 192), (870, 222))), (587, ((587, 385), (600, 372), (650, 333), (700, 316), (870, 292))))):
        pick = (at >= a) & (at <= 870) if side == 0 else (at >= 596) & (at <= 870); x, edge = at[pick], outer[side][pick]; line = np.interp(x, *zip(*inner)); rows3 = [(x[i], (edge[i], 4), ((edge[i] + line[i]) / 2, 11), (line[i], 9)) for i in chosen(x, edge, line, off=1.2)]
        w.sheet([[(q[0], y, t * lerp(q[0], (740, 1), (870, .15))) for y, t in (q[1:] if side == 0 else q[:0:-1])] for q in rows3], 'wings')
    s = .601 / 2032; return w, dict(metres=s, origin=(8 + .131 / s, 245))


def victorinox():
    w = Weapon('victorinox'); w.swatch('steel', (150, 150, 151), .1); w.swatch('dark', (38, 39, 42), .15); m = 183.
    at, low, high = w.outline(10, 1400, 1, 0); raw = low, high; low, high = (np.where(at > 60, smoothed(v, 6), smoothed(v, 2)) for v in raw); low, high = (np.where(at > 1290, smoothed(v, 1.5), u) for v, u in zip(raw, (low, high))); low, high = np.where(at > 1388, 124, low), np.where(at > 1388, 242, high)
    def rows(x, a, b): full = min(1., (b - a) / 120); g = min(19, .16 * (b - a)); T = 12 * full; cut = 5 * lerp(x, (280, 0), (380, 1)); heel = lerp(x, (1306, 0), (1330, 8)); return [(a, heel), (a + .06 * (b - a), max(2 * full, heel)), (m - g, T), (m - .55 * g, T - cut), (m + .55 * g, T - cut), (m + g, T), (b - .06 * (b - a), max(2 * full, heel)), (b, heel)]
    w.sheet(grid(w, at, low, high, rows, extra=(280, 380, 1306, 1330), tip=(8.2, m)), 'blade')
    near = lambda y: lerp(y, (9, 1384), (60, 1404), (112, 1415), (252, 1415), (300, 1406), (358, 1384)); w.cross(np.arange(11, 357, 2.), near, (104, 262), (lambda y: 1393., lambda y: lerp(y, (104, 1436), (120, 1441), (246, 1441), (262, 1436))), lambda y: lerp(y, (11, 9), (100, 22), (140, 50), (226, 50), (266, 24), (357, 9)), 'guard', 'steel', off=1.)
    grip(w, 1448, 1964, deep=.72, cap='steel', start=1436, off=.9); at, low, high = w.outline(1962, 2036, 1, .8); w.loft([(x, y, h, None, h * .74) for x, y, h, _, _ in spans(at, low, high, 1.5)], 'pommel', shape='box', cap='steel', wrap=.3); return w, held(.582, .122, m)


def cougarknife():
    w = Weapon('cougarknife'); w.swatch('steel', (120, 118, 116), .13); w.swatch('dark', (44, 44, 46), .15); w.far = ((1352, 62, 1832, 242), (1405, 110, 1792, 192)); m = 164.
    at, low, high = w.outline(10, 1075, 1, 0); low, high = (np.where(at > 60, smoothed(v, 6), smoothed(v, 2)) for v in (low, high)); low, high = np.where(at > 1010, np.maximum(low, 74), low), np.where(at > 1010, np.minimum(high, 262), high); low, high = np.where(at > 1035, 74, low), np.where(at > 1035, 262, high)
    def rows(x, a, b): full = min(1., (b - a) / 150); c = min(max(lerp(x, (10, 179), (443, 165), (1075, 162)), a + .2 * (b - a)), b - .2 * (b - a)); g = 15 * lerp(x, (400, .15), (470, 1), (880, 1), (930, .15)) * full; T = 14 * full; cut = 6 * lerp(x, (420, 0), (470, 1), (880, 1), (900, 0)); heel = lerp(x, (920, 0), (990, 10)); return [(a, heel), (a + .06 * (b - a), max(2 * full, heel)), (c - g - .5, T), (c - .6 * g, T - cut), (c + .6 * g, T - cut), (c + g + .5, T), (b - .06 * (b - a), max(2 * full, heel)), (b, heel)]
    w.sheet(grid(w, at, low, high, rows, extra=(400, 420, 470, 880, 900, 930, 990), tip=(8.2, 179)), 'blade')
    w.cross(np.arange(10, 323, 3.), None, (0, 999), (lambda y: lerp(y, (10, 1036), (60, 1052), (90, 1062), (240, 1064), (275, 1060), (322, 1062)), lambda y: lerp(y, (10, 1072), (40, 1108), (66, 1190), (76, 1212), (240, 1212), (255, 1190), (300, 1120), (322, 1108))), lambda y: lerp(y, (10, 18), (60, 42), (110, 64), (215, 64), (270, 42), (322, 18)), 'guard', 'steel', off=1.5); w.stud(1143, 153, 36, 55, 69, 'guard')
    grip(w, 1200, 1834, deep=.62, cap='dark', smooth=3, keep=lambda x, l, h: (max(l, lerp(x, (1200, 72), (1260, 0))), min(h, lerp(x, (1200, 240), (1260, 999)))))
    w.frame([(1926 + 73 * np.cos(a), 155 + 73 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 10, endpoint=False)], 31, 42, 'pommel'); w.loft([(1826, 153, 85, None, 47), (1866, 154, 82, None, 45), (1876, 154, 66, None, 38)], 'pommel', shape='box', cap='steel', edge='steel'); return w, held(.534, .132, 158)


# as `melee_swords.SWORDS`
KNIVES = {
    'knife': {'build': knife, 'item': 'sr4-knife-4951b06237', 'models': [('wswdg', '171')], 'texture': 'sr7cdc7982_17', 'parts': (['grip', 'pommel'], ['guard'], ['blade'])},
    'ceramic': {'build': ceramic, 'item': 'sr4-ceramic-knife-7f77d5dd6c', 'models': [('wswdg', '111')], 'texture': 'srd6342080_11', 'parts': (['grip'], ['guard'], ['blade'])},
    'survival': {'build': survival, 'item': 'sr4-survival-knife-1243dd1af8', 'models': [('wswdg', '091')], 'texture': 'sr1243dd1a_09', 'parts': (['grip', 'pommel'], ['guard', 'screen'], ['blade'])},
    'vibroknife': {'build': vibroknife, 'item': 'sr4-vibro-blades-knife-9604aa44b5', 'models': [('wswdg', '121')], 'texture': 'sr42aae67c_12', 'parts': (['grip', 'ring'], ['guard'], ['blade'])},
    'cougarknife': {'build': cougarknife, 'item': 'cougar-fineblade-knife', 'models': [('wswdg', '071')], 'texture': 'sr_cfk_07', 'parts': (['grip', 'pommel'], ['guard'], ['blade'])},
    'victorinox': {'build': victorinox, 'item': 'sr4-victorinox-memory-blade-92083024bb', 'models': [('wswdg', '161')], 'texture': 'sr8be642a3_16', 'parts': (['grip', 'pommel'], ['guard'], ['blade'])},
    'kris': {'build': kris, 'item': 'sr4-kris-8c429f7ba5', 'models': [('wswdg', '151')], 'texture': 'sr8070eecb_15', 'parts': (['grip'], ['guard'], ['wings', 'blade'])},
    'sai': {'build': sai, 'item': 'sr4-sai-2bf38d5135', 'models': [('wswdg', '131')], 'texture': 'sr6a19234a_13', 'parts': (['grip', 'collar', 'pommel'], ['hub', 'prongs'], ['blade'])},
    'katar': {'build': katar, 'item': 'sr4-katar-6abae69983', 'models': [('wswdg', '141')], 'texture': 'srdaa6941e_14', 'parts': (['grip'], ['frame', 'bars'], ['blade'])},
}
