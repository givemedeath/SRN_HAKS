"""The swords of `srn_weapon`, each built from its own side picture (docs/items/procedural-melee-plan.md, set 1).

A builder returns the finished `Weapon` and how `finish` places it: metres a pixel, the picture point in the hand. The
published sword's length and hand place are kept. `SWORDS` says where each is published and which shapes make which part.
"""
import math

import numpy as np
from scipy import ndimage

from .melee_shapes import Weapon, chosen, edged, lerp, single, smoothed, spans


def katana():
    w = Weapon('katana'); w.swatch('guard', (62, 63, 66), .12)
    at, low, high = w.outline(104, 690, 1, 3); w.loft(spans(at, low, high, .8) + [(706, (low[-1] + high[-1]) / 2, (high[-1] - low[-1]) / 2, None, None)], 'grip', 18, depth=.74)
    lo, hi = w.rows(711); mid, half = (lo + hi) / 2, (hi - lo) / 2; w.loft([(703, mid, half - 5, None, None), (705.5, mid, half, None, None), (715, mid, half, None, None), (717.5, mid, half - 5, None, None)], 'guard', 28, depth=.93, cap='guard')
    lo, hi = w.rows(742); w.loft([(712, (lo + hi) / 2, (hi - lo) / 2, None, 11), (757, (lo + hi) / 2, (hi - lo) / 2, None, 10), (759, (lo + hi) / 2, (hi - lo) / 2 - 2, None, 7.5)], 'collar', 12, 'soft')
    at, low, high = w.outline(750, 1943, 1, 0); back = at < 1860; low = np.where(back, ndimage.gaussian_filter1d(low, 14, mode='nearest'), ndimage.gaussian_filter1d(low, 3, mode='nearest')); high = np.where(back, ndimage.gaussian_filter1d(high, 14, mode='nearest'), ndimage.gaussian_filter1d(high, 2, mode='nearest')); grid = []
    for i in chosen(at, low, high, off=.45):
        x, a, b = at[i], low[i], high[i]; full = min(1., (b - a) / 40); r = .36; grid.append([(x, a, 4.4 * full), (x, a + 1.2 * full, 5 * full), (x, a + r * (b - a), 6.6 * full), (x, b, 0.)])
    x = 1944.5; a = w.rows(1943)[0]; grid.append([(x, a, 0.)] * 4); w.sheet(grid, 'blade'); return w, dict(metres=1.028 / 1840, origin=(104 + 344, 1022))


def vibro():
    w = Weapon('vibro'); w.swatch('steel', (120, 122, 126), .10); w.swatch('dark', (38, 39, 42), .15)
    at, low, high = w.outline(105, 1352, 1, 0); high = ndimage.gaussian_filter1d(high, 2, mode='nearest'); plain = at < 296; low = np.where(plain, ndimage.gaussian_filter1d(low, 4, mode='nearest'), low); grid = []
    picks = set(chosen(at, low, high, off=1.8)) | {int(np.abs(at - x).argmin()) for x in (770, 778, 1282, 1290, 1300, 206, 246, 340)}; tip = low[0]
    for i in sorted(picks):
        x, a, b = at[i], low[i], high[i]; ramp = lerp(x, (104, .05), (206, .8), (260, 1.)); one = max(a + 2, lerp(x, (104, tip + 1), (206, 988), (260, 985.5))); two = max(one + .5, lerp(x, (104, tip + 1.2), (206, 992), (246, 1004), (340, 1024), (430, 1027.6))); one, two = min(one, b - 1), min(two, b - .5); T = 8 * ramp
        cut = 3.6 if 777 <= x <= 1283 else 0.; f0, f1 = max(one + .2, min(998, two - 1)), min(two - .2, 1016.); f0, f1 = (f0, f1) if f1 > f0 else (one + (two - one) * .33, one + (two - one) * .66); heel = lerp(x, (1290, 0.), (1345, 6.))
        grid.append([(x, a, 3.6 * ramp), (x, a + min(6, (one - a) * .4), 5.4 * ramp), (x, one, T), (x, f0, T), (x, f0 + (f1 - f0) * .12, T - cut), (x, f1 - (f1 - f0) * .12, T - cut), (x, f1, T), (x, two, T), (x, b, heel)])
    grid.insert(0, [(103.5, tip + .8, 0.)] * 9); grid.append([(1366, y, t) for _, y, t in grid[-1]]); w.sheet(grid, 'blade')      # its root ends inside the guard
    # the cross-guard runs along y; its middle is hidden behind blade and grip
    lo, top = [], []; ys = np.arange(858, 1189, 2.)
    for y in ys:
        a, b = w.cols(y, 1405)
        if 936 < y < 1108: a, b = np.nan, np.nan
        lo.append(a); top.append(b)
    lo, top = np.array(lo), np.array(top); good = ~np.isnan(lo); lo[~good] = np.interp(ys[~good], [936, 975, 1070, 1108], [1368, 1356, 1356, 1372]); top[~good] = np.interp(ys[~good], [936, 965, 1080, 1108], [1408, 1427, 1427, 1417])
    lo, top = (ndimage.gaussian_filter1d(v, 1.5, mode='nearest') for v in (lo, top)); w.loft(spans(ys, lo, top, 1.2, along='y', deep=lambda y, h: lerp(y, (858, 13), (930, 17), (985, 27), (1060, 27), (1115, 17), (1190, 13))), 'guard', shape='box', cap='steel', wrap=.25, edge='steel')
    at, low, high = w.outline(1430, 1943, 1, 1.5); grip = spans(at, low, high, 1.3, deep=lambda x, h: min(h, 60) * lerp(x, (1430, .74), (1800, .74), (1860, .9), (1950, .95)))
    w.loft([(1418, *grip[0][1:])] + grip, 'grip', 16, 'soft', cap='dark'); return w, dict(metres=.816 / 1840, left=True, origin=(1945 - .185 / (.816 / 1840), 1022))


def nodachi():
    w = Weapon('nodachi'); w.swatch('guard', (66, 64, 60), .12); w.tube([(35 + 20.5 * math.cos(a), 215 + 20.5 * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)], 7.6, 'ring', 8, flat=1.5, closed=True, step=4)
    at, low, high = w.outline(55, 664, 1, 3); w.loft([(x, y, h, None, .78 * h) for x, y, h, _, _ in spans(at, low, high, .6)] + [(668, 214, 23, None, 18)], 'grip', 18, cap='guard'); a, b = w.rows(677); w.disc(668, 686, a, b, 'guard', 'guard')
    a, b = w.rows(702); w.loft([(684, (a + b) / 2, (b - a) / 2, None, 13), (717, (a + b) / 2, (b - a) / 2 - .5, None, 12), (719, (a + b) / 2, (b - a) / 2 - 3, None, 9)], 'collar', 12, 'soft')
    edged(w, 712, 2038, float(w.rows(2038)[0]) + .8, single(.33, 7.4), sharp=70, start=None, soft=14, off=.55); return w, dict(metres=1.5 / 2032, origin=(8 + .295 / (1.5 / 2032), 214))


def claymore():
    w = Weapon('claymore'); w.swatch('steel', (128, 124, 116), .14); y0 = float(np.mean(w.rows(300)))
    at, low, high = w.outline(9, 472, 1, .8); parts = spans(at, low, high, 1.1); w.loft([(x, y, h, None, h * (.92 if x < 98 else .8)) for x, y, h, _, _ in parts if x <= 98] + [(97, y0, 18.6, None, 17.)], 'pommel', 8, spin=0., cap='steel'); w.loft([(90, y0, 15, None, 12)] + [(x, y, h, None, h * .8) for x, y, h, _, _ in parts if x >= 92], 'grip', 16); w.loft([(470, y0, 29, None, 25), (474, y0, 31, None, 27), (494, y0, 31, None, 27), (504, y0, 26, None, 24)], 'collar', 16, 'soft')
    ys = np.arange(10, 442, 2.); near = lambda y: lerp(y, (10, 550), (190, 526), (260, 522), (440, 531)); w.cross(ys, near, (176, 274), (lambda y: lerp(y, (176, 507), (190, 499), (262, 499), (274, 506)), lambda y: lerp(y, (176, 541), (200, 546), (224, 566), (248, 546), (274, 537))), lambda y: lerp(y, (10, 6), (36, 24), (60, 17), (150, 17), (200, 27), (250, 27), (300, 17), (392, 17), (415, 24), (441, 6)), 'guard', 'steel')
    def rows(x, a, b): full = min(1., (b - a) / 60); m = (a + b) / 2; g = 7 * min(1., max(0., (1500 - x) / 60)); T = 9.5 * full; return [(a, 0.), (a + .2 * (b - a), .72 * T), (m - g - 4 * full, T), (m - g * .6, T - .42 * g), (m + g * .6, T - .42 * g), (m + g + 4 * full, T), (b - .2 * (b - a), .72 * T), (b, 0.)]
    edged(w, 590, 2038, float(np.mean(w.rows(2038))), rows, soft=16, sharp=200, extra=(1440, 1500), group='blade', start=None); a, b = w.rows(600); w.sheet([[(x, y, t) for y, t in rows(x, a, b)] for x in (520, 590)], 'blade'); return w, dict(metres=1.45 / 2032, origin=(8 + .251 / (1.45 / 2032), y0))


def sword():
    w = Weapon('sword'); w.swatch('steel', (150, 150, 150), .12); m = 195.
    at, low, high = w.outline(9, 318, 1, .8); parts = spans(at, low, high, 1.1); w.loft([(x, m, h, None, h * .8) for x, y, h, _, _ in parts if x <= 104], 'pommel', 8, cap='steel'); w.loft([(x, y, h, None, h * .74) for x, y, h, _, _ in parts if x >= 98], 'grip', 18, cap='steel')
    ys = np.arange(9, 390, 2.); ys = ys[ys < w.box()[3] - 1.5]; w.cross(ys, lambda y: 348, (112, 282), (lambda y: lerp(y, (112, 326), (195, 316), (282, 327)), lambda y: lerp(y, (112, 371), (195, 372), (282, 372))), lambda y: lerp(y, (9, 17), (26, 25), (110, 25), (195, 33), (282, 25), (372, 25), (390, 17)), 'guard', 'steel')
    def rows(x, a, b): c = m + (b + a - 2 * m) / 2 * lerp(x, (400, 0), (1900, 1)); full = min(1., (b - a) / 100); return [(a, 0.), (a + .07 * (b - a), 2.4 * full), (c, 13 * full), (b - .07 * (b - a), 2.4 * full), (b, 0.)]
    edged(w, 374, 2038, float(np.mean(w.rows(2038))), rows, soft=4, sharp=190, off=.6); a, b = w.rows(380); w.sheet([[(x, y, t) for y, t in rows(380, a, b)] for x in (350, 374)], 'blade'); return w, dict(metres=1.1 / 2032, origin=(8 + .117 / (1.1 / 2032), m))


def mono():
    w = Weapon('mono'); w.swatch('steel', (122, 123, 126), .12); w.swatch('dark', (42, 43, 46), .15); m = 237.
    at, low, high = w.outline(9, 556, 1, .8); parts = spans(at, low, high, 1.2); w.loft([(x, y, h, None, h * .74) for x, y, h, _, _ in parts if x <= 118], 'pommel', shape='box', cap='steel', wrap=.3); w.loft([(x, y, h, None, h * .7) for x, y, h, _, _ in parts if x >= 90], 'grip', 18, 'soft', cap='dark')
    top, end = w.box()[1] + 2, w.box()[3] - 2; ys = np.arange(top, end, 2.); near = lambda y: lerp(y, (top, 684), (60, 645), (150, 625), (322, 625), (410, 645), (end, 680))
    w.cross(ys, near, (142, 332), (lambda y: lerp(y, (142, 583), (182, 552), (292, 552), (332, 583)), lambda y: lerp(y, (142, 690), (160, 706), (237, 744), (314, 706), (332, 690))), lambda y: lerp(y, (top, 5), (60, 13), (142, 20), (190, 32), (284, 32), (332, 20), (410, 13), (end, 5)), 'guard', 'steel')
    def rows(x, a, b):
        full = min(1., (b - a) / 150); g = 11 * min(1., max(0., (1850 - x) / 70)); T = 9 * full; c = (a + b) / 2; return [(a, 1.6 * full), (a + 7 * full, 2.6 * full), (a + 16 * full, 3.4 * full), (c - g - 5 * full, T), (c - g * .7, T - .32 * g), (c + g * .7, T - .32 * g), (c + g + 5 * full, T), (b - 16 * full, 3.4 * full), (b - 7 * full, 2.6 * full), (b, 1.6 * full)]
    edged(w, 760, 2038, float(np.mean(w.rows(2038))), rows, soft=9, sharp=260, extra=(1780, 1850)); a, b = w.rows(770); w.sheet([[(x, y, t) for y, t in rows(x, a, b)] for x in (690, 760)], 'blade'); return w, dict(metres=.964 / 2032, origin=(8 + .171 / (.964 / 2032), m))


def rapier():
    w = Weapon('rapier'); w.swatch('steel', (140, 141, 143), .12); m = 232.
    at, low, high = w.outline(9, 116, 1, .6, near=m); w.loft([(x, y, h, None, h) for x, y, h, _, _ in spans(at, low, high, .9)], 'pommel', 16)
    w.loft([(112, m, 20, None, 19), (117, m, 25, None, 23), (123, m, 25, None, 23), (128, m, 23, None, 20), (160, m, 26, None, 22), (200, m, 28, None, 23), (250, m, 27, None, 22), (298, m, 24, None, 20), (301, m, 27, None, 23), (309, m, 27, None, 23), (311, m, 22, None, 17)], 'grip', 16, along=lambda x: lerp(x, (112, 112), (128, 128), (298, 262), (311, 120)))
    section = lambda x, a, b: [(a, 0.), (a + .36 * (b - a), 9.5 * min(1, (b - a) / 40)), (b - .36 * (b - a), 9.5 * min(1, (b - a) / 40)), (b, 0.)]; a, b = w.rows(500, m); w.loft([(306, m, 26, None, 15), (452, (a + b) / 2, (b - a) / 2, None, 11)], 'ricasso', shape='box', along=lambda x: x + 230)
    edged(w, 490, 2038, float(np.mean(w.rows(2038))), section, near=m, soft=16, sharp=120); w.sheet([[(x, y, t) for y, t in section(x, a, b)] for x in (446, 490)], 'blade')
    w.loft([(447, 234, 26, None, 24), (456, 234, 44, None, 40), (468, 234, 45, None, 41), (478, 234, 37, None, 33)], 'shell', 20, cap='steel')
    w.tube([(367, 30, 0), (357, 85, 0), (344, 140, 0), (326, 232, 0), (307, 330, 0), (290, 405, 0), (275, 470, 0)], [8, 9, 13, 15, 13, 9, 8], 'quillons', 10); w.ball(366, 24, 0, 16.5, 'quillons'); w.ball(273, 474, 0, 16.5, 'quillons'); w.ball(84, 303, 0, 15, 'bars'); w.ball(460, 299, 6, 16.5, 'bars')
    w.tube([(88, 308, 0), (125, 338, 0), (185, 355, 0), (245, 347, 0), (298, 318, 0), (326, 285, 0)], [6, 7.5, 8.5, 8.5, 8, 8], 'bars')
    w.tube([(194, 216, 6), (207, 150, 34), (238, 108, 46), (277, 95, 50), (309, 118, 53), (327, 170, 54), (342, 230, 52), (361, 282, 45), (393, 322, 32), (430, 333, 18), (458, 303, 7)], [6, 7.5, 9, 11, 13, 14, 14, 13, 11, 9, 7], 'bars', 8, flat=.55)
    w.tube([(238, 346, -4), (268, 292, -28), (286, 230, -38), (312, 172, -30), (346, 146, -14), (385, 130, -6), (425, 133, -4), (456, 158, -2), (470, 196, 0)], [6, 7, 7.5, 8, 8, 7.5, 7, 7, 6.5], 'bars'); w.tube([(316, 300, 0), (323, 338, 10), (345, 366, 16), (378, 376, 16), (418, 358, 12), (454, 312, 6)], 7.5, 'bars'); w.tube([(318, 292, 4), (350, 258, 20), (386, 218, 26), (420, 203, 24), (450, 206, 18)], 7, 'bars')
    return w, dict(metres=1.11 / 2032, origin=(8 + .102 / (1.11 / 2032), m))


def cougarshort():
    """The Longblade, from the user's own picture (grip at the right, as drawn)."""
    w = Weapon('cougarshort'); w.swatch('steel', (112, 110, 108), .14); w.swatch('dark', (44, 45, 48), .15); w.far = ((1486, 44, 1890, 226), (1548, 98, 1846, 168)); mid = lambda x: lerp(x, (9, 152), (400, 126), (440, 125), (1300, 126))
    at, low, high = w.outline(10, 1232, 1, 0); low = np.minimum(np.where(at > 1190, 60, 999), low); high = np.maximum(np.where(at > 1165, 211, 0), np.minimum(high, 216)); low = np.where(at > 90, smoothed(low, 9), smoothed(low, 2)); high = np.where(at > 90, smoothed(high, 9), smoothed(high, 2)); grid = [[(8.2, 152, 0.)] * 8]
    for i in sorted(set(chosen(at, low, high, off=.6)) | {int(abs(at - x).argmin()) for x in (400, 440, 480, 1100, 1140)}):
        x, a, b = at[i], low[i], high[i]; full = min(1., (b - a) / 140); T = 14 * full; g = 14 * min(1., max(.12, (x - 395) / 60)) * min(1., max(.12, (1150 - x) / 45)); g = min(g, .12 * (b - a)); c = min(max(mid(x), a + .2 * (b - a)), b - .2 * (b - a)); e = 6 * full; cut = T * (1 - .5 * min(1., g / 14) if g > 2 else 1); grid.append([(x, a, 0.), (x, a + e, 1.8 * full), (x, c - g - 1, T), (x, c - .7 * g, cut), (x, c + .7 * g, cut), (x, c + g + 1, T), (x, b - e, 1.8 * full), (x, b, 0.)])
    w.sheet(grid, 'blade'); ys = np.arange(12, 272, 4.); full = (0, 999); w.cross(np.arange(30, 246, 4.), None, full, (lambda y: lerp(y, (30, 1254), (52, 1224), (72, 1232), (126, 1192), (184, 1232), (206, 1224), (245, 1262)), lambda y: 1292), lambda y: 20, 'mount', 'dark')
    w.cross(ys, None, full, (lambda y: lerp(y, (12, 1276), (30, 1284), (128, 1292), (245, 1282), (272, 1272)), lambda y: lerp(y, (12, 1294), (28, 1306), (48, 1352), (70, 1372), (190, 1372), (215, 1354), (240, 1322), (272, 1290))), lambda y: lerp(y, (12, 15), (45, 30), (90, 42), (170, 42), (225, 30), (272, 13)), 'guard', 'steel'); w.stud(1337, 131, 25, 38, 50, 'guard')
    w.loft([(1366, 135, 76, None, 31), (1450, 135, 75, None, 31)], 'neck', shape='box', cap='dark', edge='dark')
    at, low, high = w.outline(1440, 1902, 1, 3); low[at < 1462] = np.maximum(low[at < 1462], 57); parts = [spans(at[k], low[k], high[k], .9) for k in (at <= 1486, (at >= 1486) & (at <= 1890), at >= 1890)]; w.loft([(x, y, h, None, h * .42) for q in parts for x, y, h, _, _ in q], 'grip', 16, 'soft', cap='dark')
    w.loft([(1892, 146, 72, None, 33), (1908, 158, 86, None, 36), (1925, 162, 92, None, 36), (1952, 164, 91, None, 36), (1966, 168, 76, None, 32)], 'pommel', shape='box', cap='dark', edge='dark'); w.loft([(1920, 100, 28, None, 26), (1945, 98, 30, None, 28), (1985, 100, 30, None, 28), (2003, 108, 20, None, 22)], 'pommel', shape='box', cap='dark', edge='dark'); w.stud(1927, 152, 19, 34, 41, 'pommel'); w.stud(1944, 225, 14, 34, 41, 'pommel')
    w.frame([(1958, 160), (1986, 139), (2010, 172), (2030, 208), (2031, 232), (2018, 247), (1962, 248)], 6.5, 9, 'ring'); s = .895 / 2032; return w, dict(metres=s, left=True, origin=(2040 - .21 / s, 135), high=.67)


def cougarsword():
    """The Longsword, from the user's own picture (grip at the right, as drawn)."""
    w = Weapon('cougarsword'); w.swatch('steel', (122, 114, 106), .14); w.swatch('dark', (40, 40, 42), .15); m = 141.5; w.far = ((1296, 90, 1462, 196), (1330, 126, 1456, 156))
    at, low, high = w.outline(10, 1524, 1, 0); low, high = (np.where(at > 90, smoothed(v, 9), smoothed(v, 2)) for v in (low, high)); calm = at < 1400; low = np.where(calm, low, w.outline(10, 1524, 1, 1.5)[1]); high = np.where(calm, high, w.outline(10, 1524, 1, 1.5)[2]); low = np.maximum(low, 62); high = np.minimum(high, 233); grid = [[(8.2, m - 1, 0.)] * 8]
    for i in sorted(set(chosen(at, low, high, off=.7)) | {int(abs(at - x).argmin()) for x in (190, 235, 1180, 1216, 1296, 1462)}):
        x, a, b = at[i], low[i], high[i]; full = min(1., (b - a) / 80); T = lerp(x, (1180, 9), (1230, 11), (1480, 14)) * full; g = min(12.5, .15 * (b - a)); deep = lerp(x, (190, 0), (235, .5), (1180, .5), (1216, 0)); heel = lerp(x, (1400, 0), (1500, 6)); c = m; grid.append([(x, a, heel), (x, a + 5 * full, 1.8 * full + heel), (x, c - g - 1.5, T), (x, c - .75 * g, T * (1 - deep)), (x, c + .75 * g, T * (1 - deep)), (x, c + g + 1.5, T), (x, b - 5 * full, 1.8 * full + heel), (x, b, heel)])
    w.sheet(grid, 'blade'); top, end = w.box()[1] + 2, w.box()[3] - 2; ys = np.arange(top, end, 2.); w.cross(ys, lambda y: lerp(y, (10, 1515), (60, 1535), (235, 1535), (290, 1515)), (58, 236), (lambda y: lerp(y, (58, 1523), (95, 1518), (188, 1518), (236, 1523)), lambda y: lerp(y, (58, 1563), (92, 1580), (142, 1588), (192, 1580), (236, 1563))), lambda y: lerp(y, (top, 9), (40, 15), (100, 27), (184, 27), (245, 15), (end, 9)), 'guard', 'steel', off=1.); w.stud(1564, 141, 14, 22, 33, 'guard')
    for y in (104, 179): w.stud(1557, y, 8, 20, 30, 'guard', 10)
    at, low, high = w.outline(1586, 1938, 1, 1.); low = np.maximum(low, 98); high = np.minimum(high, 187); w.loft([(x, y, h, None, h * .66) for x, y, h, _, _ in spans(at, low, high, .9)], 'grip', 16, 'soft', cap='dark')
    w.loft([(1926, m, 38, None, 25), (1945, m, 44, None, 27), (1966, m, 48, None, 24), (1974, m, 40, None, 20)], 'pommel', shape='box', cap='steel', edge='steel'); w.loft([(1966, m, 22, None, 17), (1992, m, 20, None, 17), (2008, m, 9, None, 10)], 'pommel', shape='box', cap='dark', edge='dark'); w.frame([(1966, 92), (1996, 90), (2030, m), (1996, 194), (1966, 192)], 8, 13, 'ring')
    s = 1.307 / 2032; return w, dict(metres=s, left=True, origin=(2040 - .235 / s, m), high=.905)


GRIP, HILT = ['pommel', 'grip'], ['guard', 'collar']
# item of the publication record; (prefix, number) of its part models; the shapes of parts b, m and t; `turned`: half a turn
# about its length, so that the side the published one showed stays outside
SWORDS = {
    'katana': {'build': katana, 'item': 'sr4-katana-f7ac8ecfb3', 'models': [('wswgs', '061')], 'texture': 'srf7ac8ec_06', 'parts': (['grip'], HILT, ['blade'])},
    'vibro': {'build': vibro, 'item': 'sr4-vibro-blades-sword-421b34c61a', 'models': [('wswls', '121')], 'texture': 'sr421b34c6_12', 'parts': (['grip'], ['guard'], ['blade'])},
    'nodachi': {'build': nodachi, 'item': 'sr4-nodachi-92b43582ff', 'models': [('wswgs', '111')], 'texture': 'sr36b5c592_11', 'parts': (['ring', 'grip'], HILT, ['blade'])},
    'claymore': {'build': claymore, 'item': 'sr4-claymore-f91fc563dc', 'models': [('wswgs', '081')], 'texture': 'srf91fc563_08', 'parts': (GRIP, HILT, ['blade'])},
    'sword': {'build': sword, 'item': 'sr4-sword-47885d5d1a', 'models': [('wswls', '131')], 'texture': 'sr47885d5d_13', 'parts': (GRIP, ['guard'], ['blade']), 'turned': True},
    'mono': {'build': mono, 'item': 'sr4-monofilament-sword-463d9cc9c1', 'models': [('wswls', '151')], 'texture': 'sr79104ee8_15', 'parts': (GRIP, ['guard'], ['blade'])},
    'rapier': {'build': rapier, 'item': 'sr4-rapier-c89da3d7df', 'models': [('wswls', '191')], 'texture': 'sr84ad1333_19', 'parts': (GRIP, ['quillons', 'bars'], ['ricasso', 'shell', 'blade'])},
    'cougarshort': {'build': cougarshort, 'item': 'cougar-fineblade-longblade', 'models': [('wswdg', '081'), ('wswss', '071')], 'texture': 'sr_cfl_07', 'parts': (['neck', 'grip', 'pommel', 'ring'], ['mount', 'guard'], ['blade']), 'turned': True},
    'cougarsword': {'build': cougarsword, 'item': 'cougar-fineblade-longsword', 'models': [('wswls', '101')], 'texture': 'sr_cfs_10', 'parts': (['grip', 'pommel', 'ring'], ['guard'], ['blade']), 'turned': True},
}
