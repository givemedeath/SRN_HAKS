"""Published pistols recreated in code: where each one's parts lie in its catalogue picture, and the step that cuts the
picture's outline along them.

    python -m tools.itemkit.traced_pistols GUN PICTURE MASK OUTPUT_DIR [--left]

Everything is in the picture's own pixels, as in procgun_traced: the foreground cropped and scaled to 1900 across, the
muzzle at the right (--left turns a picture that looks left). An area below only has to separate one part from the next;
the outer edge is the picture's. What no area claims is the frame. The step writes diffuse.png and trace.json for the
Blender worker (`procgun_traced.py -- OUTPUT_DIR`).

`length` and `hand` lay the gun over the published one: metres over the 1900 pixels, and the pixel at the grip's origin.
A slide has a window (`port`) over a barrel hood that stays, or ends at a standing `housing`; behind either lies the
bright chamber the open slide shows. `sleeve` is where the bright part of the barrel under the slide's nose ends. `half` holds half widths in millimetres,
measured on the published gun: slide, housing, frame, grip.
"""
import argparse
import json
from pathlib import Path

import numpy as np

STROKE, WALL = .036, .0020                                                   # metres the slides travel, as the approved Hammerli's; the slides' wall
PISTOLS = {
    'slivergun': {
        'item': 'sr4-ares-viper-slivergun-2e8f57ae67', 'part': 25, 'half': (15.5, 15.5, 14.6, 14.6), 'length': .279, 'hand': (275, 713), 'bore': 150, 'barrel': (62, 700, 1893), 'top': 40,
        'slide': [(30, 268), (90, 20), (492, 20), (492, 58), (468, 112), (456, 130), (456, 178), (490, 206), (1016, 206), (1062, 286), (640, 286), (625, 268)],
        'housing': [(492, 20), (1910, 20), (1910, 400), (1085, 400), (1062, 286), (1016, 206), (490, 206), (456, 178), (456, 130), (468, 112), (492, 58)],
        'sights': [('slide', .0085, [(170, -5), (330, -5), (330, 50), (170, 50)]), ('frame', .0035, [(1710, -5), (1862, -5), (1862, 48), (1710, 48)])],
        'gap': (474, 48, 206), 'under': (1040, 210, 286),
        'trigger': [(590, 345), (705, 345), (705, 366), (676, 400), (670, 460), (692, 535), (668, 548), (640, 528), (612, 472), (570, 458), (570, 440), (588, 370)], 'pivot': (640, 350),
        'guard': [(575, 362), (985, 362), (940, 420), (870, 592), (560, 592), (535, 604), (575, 545)],
        'grip': [(100, 385), (575, 385), (560, 480), (545, 600), (425, 960), (300, 975), (60, 905), (-5, 890)], 'floor': [(-5, 880), (55, 885), (75, 890), (300, 955), (440, 990), (440, 1050), (-5, 1050)],
        'knobs': [(527, 456, 17, .0008)], 'buttons': [((705, 795), (300, 344), .0012)]},
    'lightfire': {
        'item': 'sr4-ares-light-fire-70-3aa24bdc54', 'part': 54, 'half': (16.2, 0, 15.2, 15.0), 'length': .2515, 'hand': (438, 948), 'bore': 243, 'barrel': (84, 1000, 1897), 'top': 84,
        'slide': [(50, 368), (112, 80), (1905, 80), (1852, 110), (1852, 368)], 'port': [(790, 60), (1060, 60), (1060, 232), (790, 232)], 'sleeve': 1836,
        'sights': [('slide', .0085, [(200, -5), (770, -5), (770, 62), (690, 92), (200, 96)]), ('slide', .0060, [(1295, -5), (1800, -5), (1800, 88), (1295, 92)])],
        'hammer': [(-5, 145), (112, 145), (62, 290), (40, 285), (-5, 240)], 'hammerPivot': (70, 330),
        'trigger': [(1000, 440), (1100, 440), (1100, 465), (1045, 520), (1030, 600), (1055, 700), (1048, 716), (960, 716), (925, 690), (898, 640), (893, 612), (920, 560), (985, 470)], 'pivot': (1010, 455),
        'guard': [(935, 465), (1545, 460), (1490, 505), (1440, 545), (1400, 625), (1340, 710), (1260, 770), (830, 770), (862, 725), (866, 610), (890, 540)],
        'grip': [(195, 515), (900, 515), (850, 640), (800, 745), (745, 790), (700, 920), (645, 1075), (680, 1090), (680, 1200), (380, 1185), (190, 1075), (90, 1075), (90, 1000)],
        'floor': [(90, 1060), (195, 1062), (385, 1172), (590, 1182), (590, 1345), (90, 1345)],
        'knobs': [(932, 463, 23, .0010), (264, 435, 34, .0010), (437, 1113, 36, .0010)], 'buttons': [((527, 638), (408, 522), .0022)]},
    'beretta': {
        'item': 'sr4-beretta-101t-58731cc4fa', 'part': 43, 'half': (17.4, 0, 16.4, 16.8), 'length': .284, 'hand': (320, 1008), 'bore': 188, 'barrel': (92, 738, 1897), 'top': 66,
        'slide': [(125, 286), (240, 110), (285, 50), (640, 50), (748, 66), (770, 130), (776, 226), (1500, 226), (1572, 170), (1594, 90), (1580, 50), (1800, 50), (1800, 286), (1690, 288), (1655, 307), (1150, 307), (1098, 286)],
        'sights': [('slide', .0060, [(280, -5), (480, -5), (480, 62), (280, 62)]), ('slide', .0040, [(1636, 10), (1795, 10), (1795, 78), (1636, 78)])],
        'gap': (742, 96, 286), 'sleeve': 1784, 'sleeveFrom': 1606, 'hammer': [(55, 88), (250, 88), (215, 140), (125, 286), (95, 286), (110, 200), (55, 140)], 'hammerPivot': (135, 300),
        'trigger': [(860, 430), (1000, 430), (1000, 455), (945, 530), (928, 600), (942, 660), (972, 695), (965, 714), (895, 710), (838, 665), (806, 600), (812, 550), (796, 515)], 'pivot': (900, 440),
        'guard': [(775, 455), (1420, 455), (1420, 492), (1290, 535), (1245, 660), (1165, 775), (750, 775), (690, 748), (765, 640)],
        'grip': [(110, 480), (775, 480), (755, 640), (690, 755), (640, 850), (535, 1315), (420, 1302), (40, 1262), (-5, 1250), (-5, 900)], 'floor': [(40, 1262), (420, 1302), (520, 1312), (520, 1390), (40, 1390)],
        'knobs': [(718, 450, 40, .0014), (268, 776, 40, .0010), (133, 1161, 38, .0010)], 'buttons': [((280, 486), (300, 388), .0024), ((575, 640), (620, 735), .0014)]},
    'government': {
        'item': 'sr4-colt-government-2066-6ced0ebb54', 'part': 32, 'half': (16.1, 0, 15.2, 15.8), 'length': .3127, 'hand': (283, 783), 'bore': 161, 'barrel': (78, 900, 1897), 'top': 48, 'chamber': 98,
        'slide': [(30, 308), (100, 60), (150, 36), (1905, 36), (1872, 80), (1872, 268), (1712, 268), (1685, 308)], 'sleeve': 1856,
        'port': [(573, 30), (985, 30), (982, 60), (962, 114), (716, 117), (708, 176), (694, 190), (582, 190), (570, 172)],
        'sights': [('slide', .0085, [(170, -5), (355, -5), (355, 48), (170, 48)]), ('slide', .0035, [(1715, -5), (1845, -5), (1845, 46), (1715, 46)])],
        'trigger': [(692, 360), (788, 360), (788, 378), (762, 420), (748, 470), (756, 520), (778, 535), (768, 554), (738, 550), (712, 510), (700, 440), (690, 398)], 'pivot': (735, 365),
        'guard': [(620, 376), (1130, 376), (1115, 445), (1065, 482), (1012, 602), (620, 612), (575, 604), (625, 560)],
        'grip': [(100, 430), (625, 430), (610, 560), (565, 640), (495, 945), (520, 965), (515, 1015), (480, 1026), (30, 988), (-5, 890)], 'floor': [(-5, 1000), (30, 982), (470, 1022), (455, 1165), (-5, 1165)],
        'knobs': [(543, 551, 42, .0014), (621, 564, 17, .0008)], 'buttons': [((402, 498), (334, 378), .0014), ((636, 738), (318, 360), .0016)]},
    'manhunter': {
        'item': 'sr4-colt-manhunter-c3eaecaa8e', 'part': 89, 'half': (17.5, 0, 15.9, 15.8), 'length': .3729, 'hand': (319, 561), 'bore': 176, 'barrel': (74, 700, 1872), 'ring': (98, 1842, 1897), 'top': 56,
        'slide': [(60, 256), (72, 172), (112, 176), (150, 45), (1870, 45), (1862, 160), (1862, 262), (1735, 250), (1262, 244), (1242, 260), (862, 260), (848, 226), (742, 226), (735, 256)], 'sleeve': 1846,
        'port': [(562, 40), (782, 40), (776, 122), (562, 122)],
        'sights': [('slide', .0095, [(155, -5), (372, -5), (372, 58), (155, 76)]), ('slide', .0045, [(1690, -5), (1862, -5), (1862, 56), (1690, 60)])],
        'hammer': [(90, 78), (152, 78), (112, 178), (90, 178)], 'hammerPivot': (125, 262),
        'trigger': [(640, 335), (720, 335), (720, 354), (688, 395), (682, 450), (704, 500), (752, 535), (738, 546), (690, 534), (642, 472), (616, 405), (596, 380)], 'pivot': (655, 345),
        'guard': [(585, 352), (1000, 352), (935, 420), (908, 500), (830, 578), (590, 578), (545, 556), (498, 552), (575, 500)], 'extras': [('laser', .0163, [(1258, 258), (1735, 252), (1735, 410), (1258, 410)])],
        'grip': [(140, 345), (585, 345), (565, 500), (500, 560), (440, 890), (45, 825), (-5, 812)], 'floor': [(-5, 806), (45, 818), (440, 888), (440, 970), (-5, 970)],
        'knobs': [(400, 429, 28, .0010), (98, 798, 25, .0010), (1300, 303, 26, .0010)], 'buttons': [((487, 556), (428, 498), .0020), ((520, 730), (272, 320), .0014), ((416, 500), (240, 290), .0016), ((752, 838), (242, 268), .0014)]},
    'fichetti': {
        'item': 'sr4-fichetti-executive-action-493692114e', 'part': 42, 'half': (16.4, 17.2, 15.6, 16.5), 'length': .2393, 'hand': (316, 977), 'bore': 194, 'barrel': (102, 1100, 1897), 'top': 52,
        'slide': [(100, 298), (165, 90), (175, 36), (1432, 36), (1432, 78), (1345, 298)], 'housing': [(1432, 36), (1905, 36), (1858, 90), (1858, 520), (1700, 520), (1720, 386), (1200, 386), (1188, 330), (1205, 298), (1345, 298), (1432, 78)],
        'port': [(690, 96), (1130, 92), (1146, 112), (1146, 215), (1100, 246), (700, 246), (676, 226)], 'sleeve': 1340,
        'sights': [('slide', .0085, [(210, -5), (425, -5), (425, 52), (210, 80)]), ('frame', .0050, [(1690, -5), (1830, -5), (1830, 52), (1690, 52)])],
        'hammer': [(60, 145), (100, 78), (166, 78), (166, 110), (108, 270), (90, 250), (60, 215)], 'hammerPivot': (105, 300),
        'trigger': [(790, 420), (940, 420), (940, 438), (888, 480), (868, 560), (884, 640), (908, 680), (898, 702), (850, 698), (780, 645), (732, 575), (736, 520), (775, 455)], 'pivot': (840, 430),
        'guard': [(735, 410), (1195, 410), (1195, 600), (1130, 765), (1062, 790), (650, 790), (722, 715), (700, 560)],
        'grip': [(55, 400), (690, 400), (690, 560), (715, 715), (735, 790), (700, 860), (655, 1030), (600, 1060), (535, 1295), (60, 1220), (-5, 1200)], 'floor': [(35, 1215), (75, 1208), (545, 1288), (545, 1370), (35, 1370)],
        'knobs': [(175, 245, 32, .0010), (458, 681, 46, .0010), (702, 697, 36, .0012), (355, 1050, 46, .0010), (1235, 432, 23, .0010)], 'buttons': [((490, 654), (482, 548), .0022)]},
    'urban': {
        'item': 'sr4-hk-urban-fighter-e224caf1ac', 'part': 38, 'half': (17.4, 17.0, 16.4, 15.8), 'length': .2716, 'hand': (373, 892), 'bore': 143, 'barrel': (66, 1000, 1897), 'top': 30,
        'slide': [(55, 202), (55, 150), (100, 45), (125, 18), (1726, 18), (1712, 186), (1100, 194), (300, 202)], 'housing': [(1726, 18), (1905, 18), (1860, 60), (1860, 262), (1712, 262), (1712, 186)],
        'port': [(757, 10), (1050, 10), (1044, 140), (768, 140), (757, 130)], 'sleeve': 1704,
        'sights': [('slide', .0085, [(185, -5), (345, -5), (345, 28), (185, 28)]), ('frame', .0040, [(1712, -5), (1865, -5), (1865, 28), (1712, 28)])],
        'trigger': [(850, 372), (1040, 372), (1040, 398), (938, 432), (900, 500), (914, 560), (964, 612), (955, 632), (912, 632), (850, 565), (806, 490), (776, 432)], 'pivot': (850, 385),
        'guard': [(780, 385), (1160, 385), (1225, 480), (1250, 600), (1110, 675), (1000, 688), (740, 688), (700, 705), (755, 600), (770, 500)],
        'grip': [(100, 415), (775, 415), (760, 600), (755, 690), (700, 830), (622, 1184), (50, 1180), (20, 1000)], 'floor': [(75, 1172), (440, 1160), (622, 1180), (622, 1340), (75, 1340)],
        'knobs': [(118, 320, 22, .0010), (1030, 288, 23, .0010)], 'buttons': [((388, 506), (246, 313), .0020)]},
    'guardian': {
        'item': 'sr4-savalette-guardian-96ea03454f', 'part': 48, 'half': (17.0, 18.0, 16.4, 17.0), 'length': .2846, 'hand': (245, 920), 'bore': 160, 'barrel': (82, 640, 1897), 'top': 64,
        'slide': [(92, 278), (150, 120), (170, 45), (676, 45), (612, 224), (935, 226), (972, 245), (990, 290), (985, 318), (950, 278)],
        'housing': [(676, 45), (1838, 45), (1865, 90), (1865, 520), (1430, 528), (1380, 502), (1000, 502), (955, 440), (985, 318), (990, 290), (972, 245), (935, 226), (612, 224)],
        'sights': [('slide', .0085, [(190, -5), (350, -5), (350, 66), (190, 76)]), ('frame', .0035, [(1655, -5), (1820, -5), (1820, 62), (1655, 62)])], 'gap': (645, 72, 226), 'under': (960, 230, 276),
        'hammer': [(58, 145), (100, 112), (150, 118), (92, 276), (75, 230), (58, 212)], 'hammerPivot': (115, 295),
        'trigger': [(690, 375), (755, 375), (755, 398), (742, 450), (744, 520), (770, 575), (758, 592), (732, 588), (686, 522), (664, 450), (648, 412)], 'pivot': (715, 385),
        'guard': [(612, 394), (955, 394), (990, 502), (955, 600), (905, 645), (580, 645), (525, 665), (590, 600)],
        'grip': [(130, 410), (612, 410), (590, 600), (545, 680), (505, 835), (425, 1115), (20, 1120), (-5, 1050)], 'floor': [(15, 1114), (400, 1114), (425, 1098), (470, 1150), (440, 1210), (15, 1210)],
        'knobs': [(535, 598, 36, .0014), (948, 352, 25, .0010), (1015, 408, 26, .0010), (323, 893, 38, .0012)], 'buttons': [((326, 424), (272, 342), .0018), ((512, 622), (272, 322), .0016)]},
    'tmp': {
        'item': 'sr4-steyr-tmp-351213c494', 'part': 99, 'half': (17.1, 0, 16.4, 16.1), 'length': .2744, 'hand': (430, 874), 'bore': 274, 'barrel': (67, 860, 1897), 'top': 100,
        'slide': [(5, 326), (45, 80), (1905, 80), (1794, 120), (1794, 286), (1226, 288), (1208, 326)],
        'port': [(556, 156), (882, 156), (878, 252), (556, 256)], 'sleeve': 1778,
        'sights': [('slide', .0085, [(70, 65), (195, -5), (350, -5), (385, 90), (385, 100), (70, 100)]), ('slide', .0045, [(1615, 40), (1753, 40), (1753, 100), (1615, 100)])],
        'trigger': [(870, 415), (985, 415), (985, 434), (952, 480), (948, 550), (978, 620), (1016, 650), (1008, 668), (950, 664), (888, 602), (846, 530), (842, 500)], 'pivot': (915, 425),
        'guard': [(845, 432), (1320, 432), (1310, 498), (1262, 540), (1208, 735), (900, 735), (700, 695), (780, 645), (815, 560)],
        'grip': [(250, 480), (845, 480), (810, 560), (770, 650), (722, 692), (690, 780), (505, 1320), (110, 1262), (60, 1310), (25, 1250)], 'floor': [(55, 1310), (112, 1252), (515, 1315), (515, 1450), (55, 1450)],
        'knobs': [(763, 440, 38, .0012), (1448, 396, 38, .0012)], 'buttons': [((582, 696), (338, 396), .0014)]},
    'streetline': {
        'item': 'sr4-streetline-special-69890a170c', 'part': 22, 'half': (13.0, 0, 12.2, 13.6), 'length': .2192, 'hand': (372, 913), 'bore': 189, 'barrel': (81, 1100, 1897), 'top': 58, 'chamber': 84, 'stroke': .033,
        'slide': [(90, 292), (160, 90), (200, 45), (1905, 45), (1850, 90), (1850, 292)], 'port': [(866, 40), (1188, 40), (1186, 172), (1160, 196), (908, 196), (864, 150)], 'sleeve': 1834,
        'sights': [('slide', .0080, [(220, -5), (380, -5), (380, 57), (220, 72)]), ('slide', .0035, [(1660, 10), (1810, 10), (1810, 57), (1660, 57)])],
        'trigger': [(950, 495), (1050, 495), (1050, 510), (1030, 570), (1044, 660), (1102, 760), (1090, 784), (1060, 774), (1002, 724), (946, 625), (904, 592)], 'pivot': (985, 510),
        'guard': [(870, 510), (1500, 495), (1445, 600), (1395, 760), (1300, 835), (1050, 865), (850, 832), (780, 832), (860, 700)],
        'grip': [(195, 470), (900, 500), (865, 600), (862, 700), (850, 834), (760, 865), (685, 1060), (655, 1212), (180, 1122), (130, 1152), (-5, 1100)], 'floor': [(125, 1160), (170, 1112), (655, 1206), (685, 1340), (125, 1340)],
        'knobs': [(886, 432, 34, .0010)], 'buttons': [((706, 826), (695, 780), .0016), ((1148, 1246), (336, 368), .0010)]},
}


def loops(area):
    """The closed outlines of a yes/no picture, area on the left hand: outer ones and holes, as pixel-corner polygons."""
    a = np.pad(area.astype(bool), 1); edges = {}
    for dy, dx, start, end in ((-1, 0, (1, 0), (0, 0)), (1, 0, (0, 1), (1, 1)), (0, -1, (0, 0), (0, 1)), (0, 1, (1, 1), (1, 0))):       # an edge wherever the neighbour is outside
        for y, x in np.argwhere(a & ~np.roll(a, (-dy, -dx), (0, 1))): edges.setdefault((x + start[0] - 1, y + start[1] - 1), []).append((x + end[0] - 1, y + end[1] - 1))
    out = []
    while edges:
        first = here = next(iter(edges)); path = []
        while True:
            path.append(here); ways = edges[here]; here = ways.pop()
            if not ways: del edges[path[-1]]
            if here == first: break
        out.append(np.array(path, float))
    return out


def signed(p): return float((np.roll(p[:, 0], -1) * p[:, 1] - p[:, 0] * np.roll(p[:, 1], -1)).sum() / 2)      # above 0 for an outer outline: rows run down


def simple(path, slack):
    """Ramer-Douglas-Peucker on a closed path, begun at two far points."""
    a = int(np.argmin(path[:, 0] + path[:, 1])); path = np.roll(path, -a, 0); b = int(np.argmax(np.linalg.norm(path - path[0], axis=1))); keep = {0, b}
    ring = np.concatenate([path, path[:1]]); todo = [(0, b), (b, len(path))]
    while todo:
        i, j = todo.pop()
        if j - i < 2: continue
        d = ring[j] - ring[i]; off = ring[i + 1:j] - ring[i]; along = np.clip(off @ d / max(d @ d, 1e-9), 0, 1); far = np.hypot(*(off - along[:, None] * d).T); k = int(far.argmax())      # from the stretch itself: a line would hide a hook that turns back
        if far[k] > slack: keep.add(i + 1 + k); todo += [(i, i + 1 + k), (i + 1 + k, j)]
    return path[sorted(keep)]


def outline(area, slack=1.7, least=150):
    """(outer outlines, holes) of an area, its pixel steps smoothed away."""
    from scipy import ndimage
    soft = ndimage.gaussian_filter(np.pad(area.astype(float), 8), 2.2)[8:-8, 8:-8] > .5; outer, holes = [], []
    for path in loops(soft):
        size = signed(path)
        if abs(size) < least: continue
        (outer if size > 0 else holes).append([[round(float(v), 1) for v in p] for p in simple(path, slack)])
    return outer, holes


def spans(area, step=24):
    """The grip as rows (row, back edge, front edge), its ribs averaged out."""
    from scipy import ndimage
    rows = np.flatnonzero(area.sum(1) > 60); rows = np.arange(rows[0], rows[-1] + 1); back, front = area[rows].argmax(1), area.shape[1] - area[rows][:, ::-1].argmax(1)
    back, front = (ndimage.uniform_filter1d(ndimage.median_filter(v.astype(float), 9, mode='nearest'), 61, mode='nearest') for v in (back, front))
    pick = np.unique(np.r_[np.arange(0, len(rows), step), len(rows) - 1]); return [[int(rows[i]), round(float(back[i]), 1), round(float(front[i]), 1)] for i in pick]


def trace(name, mask):
    """The picture's outline (a yes/no array 1900 across) cut along the gun's areas."""
    from PIL import Image, ImageDraw
    from scipy import ndimage
    d = PISTOLS[name]; high, wide = mask.shape
    def region(points):
        im = Image.new('1', (wide, high)); ImageDraw.Draw(im).polygon([tuple(p) for p in points], fill=1); return np.asarray(im)
    rows, columns = np.mgrid[:high, :wide]; radius, _, tip = d['barrel']; free = mask.copy(); taken = {}
    def take(key, points, area=None):
        nonlocal free
        area = region(points) if area is None else area; taken[key] = area & free; free = free & ~area
    opening = region(d['guard']) & ~mask; first = np.flatnonzero(opening.any(1))[0]
    trigger = region(d['trigger']); take('trigger', None, trigger & (rows >= first)); muzzle = max(p[0] for key in ('slide', 'housing') for p in d.get(key, []) if p[0] < 1900)
    if 'hammer' in d: take('hammer', d['hammer'])
    for i, (part, half, points) in enumerate(d['sights']): take(f'sight {i}', points)
    take('slide', d['slide'])
    if 'housing' in d: take('housing', d['housing'])
    take('barrel', None, (np.abs(rows - d['bore']) < max(radius, d.get('ring', (0,))[0]) + 8) & (columns >= muzzle - 2))
    if 'port' not in d and 'housing' not in d: take('open barrel', None, (np.abs(rows - d['bore']) < radius + 4) & (columns > d['gap'][0]))
    for i, (key, _, points) in enumerate(d.get('extras', [])): take(key, points)
    take('floor', d['floor']); take('grip', d['grip']); take('guard', d['guard'])
    lab, count = ndimage.label(free); sizes = np.bincount(lab.ravel()); scraps = np.isin(lab, [i for i in range(1, count + 1) if sizes[i] < 12000]); below = rows > np.flatnonzero(taken['grip'].any(1))[0]
    front = np.where(taken['grip'].any(1), wide - taken['grip'][:, ::-1].argmax(1), 0)[:, None]; near = scraps & below & (columns < front + 45)      # what lies further off is the guard's rim
    taken['grip'] |= near; taken['guard'] |= scraps & ~near; taken['body'] = free & ~scraps
    held = np.zeros_like(mask)
    for key in ('slide', 'trigger', 'hammer', 'barrel', 'open barrel', 'housing'):
        if key in taken: held |= taken[key]
    grown = {key: ndimage.binary_dilation(area, iterations=7) & mask & ~held if key in ('guard', 'body', 'floor') else area for key, area in taken.items()}      # plates of the frame reach into each other
    grown['trigger'] = trigger & mask; grown['grip'] = taken['grip'] | (region(d['grip']) & taken['floor'])
    for i, (part, _, points) in enumerate(d['sights']): grown[f'sight {i}'] = ndimage.binary_dilation(taken[f'sight {i}'], np.ones((13, 1))) & mask & (rows <= d['top'] + 14)
    if 'port' in d:      # the hood under the window: a little larger than it, and lower than the slide's top by its wall
        grown['hood'] = ndimage.binary_dilation(region(d['port']), iterations=10) & taken['slide'] & (rows > d['top'] + WALL / (d['length'] / 1900))
    on = lambda x, y: next((key for key, area in taken.items() if area[int(y), int(x)]), 'body')
    d = {**d, 'knobs': [(*k, on(*k[:2])) for k in d.get('knobs', [])], 'buttons': [(*b, on(sum(b[0]) / 2, sum(b[1]) / 2)) for b in d.get('buttons', [])]}
    out = {'name': name, 'stroke': STROKE, 'wall': WALL, **{k: v for k, v in d.items() if k not in ('slide', 'housing', 'guard', 'grip', 'floor', 'trigger', 'hammer')}, 'high': high, 'grip': spans(grown['grip']), 'plates': {}}
    for key, area in grown.items():
        if key in ('grip', 'barrel', 'open barrel') or not area.any(): continue
        found = dict(zip(('outer', 'holes'), outline(area)))
        if key == 'guard': found['outer'] = [max(found['outer'], key=lambda p: signed(np.array(p)))]      # not the picture's rim left round the trigger
        out['plates'][key] = found
    return out, taken


def main(argv=None):
    from PIL import Image, ImageOps
    from . import procgun
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('gun', choices=sorted(PISTOLS)); p.add_argument('picture', type=Path); p.add_argument('mask', type=Path)
    p.add_argument('out', type=Path); p.add_argument('--left', action='store_true'); a = p.parse_args(argv); a.out.mkdir(parents=True, exist_ok=True)
    picture, mask = Image.open(a.picture).convert('RGB'), Image.open(a.mask).convert('L').point(lambda v: 255 * (v > 127))
    if a.left: picture, mask = ImageOps.mirror(picture), ImageOps.mirror(mask)
    picture.save(a.out / 'picture.png'); mask.save(a.out / 'picture-mask.png'); procgun.skin(a.out / 'picture.png', a.out / 'picture-mask.png', a.out)
    box = mask.getbbox(); flat = mask.crop(box); flat = flat.resize((1900, round(1900 * flat.height / flat.width)), Image.LANCZOS)
    found, _ = trace(a.gun, np.asarray(flat) > 127); (a.out / 'trace.json').write_text(json.dumps(found), encoding='utf-8'); print(a.gun, {k: [len(o) for o in v['outer']] for k, v in found['plates'].items()})


if __name__ == '__main__': main()
