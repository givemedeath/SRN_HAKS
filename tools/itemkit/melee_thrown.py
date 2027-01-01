"""The thrown weapons of `srn_weapon`, each built from its own side picture (docs/items/procedural-melee-plan.md, set 5).

Flat weapons are slabs: the outline is traced from the picture, a bevel runs along it, and whatever lies between the bevels is flat.
Holes are real. A slab is cut across into the game's three parts; each piece is closed.
"""
import math

import numpy as np
from scipy import ndimage

from . import melee_native
from .melee_shapes import PICTURES, Weapon, lerp, spans
from .procgun import flat, mesh_node


def traced(mask):
    """Every outline of the mask as a closed loop of pixel corners, the longest first; the material lies on the right hand side."""
    m = np.pad(mask, 1); step = {}
    for (dy, dx), a, b in (((-1, 0), (0, 0), (1, 0)), ((1, 0), (1, 1), (0, 1)), ((0, -1), (0, 1), (0, 0)), ((0, 1), (1, 0), (1, 1))):
        ys, xs = np.nonzero(m & ~np.roll(m, (-dy, -dx), (0, 1)))
        for y, x in zip(ys.tolist(), xs.tolist()): step.setdefault((x + a[0], y + a[1]), []).append((x + b[0], y + b[1]))
    loops = []
    while step:
        at = start = next(iter(step)); loop = []
        while True:
            loop.append(at); ways = step[at]; to = ways.pop()
            if not ways: del step[at]
            at = to
            if at == start: break
        loops.append(np.array(loop, float) - 1)
    return sorted(loops, key=len, reverse=True)


def calmed(loop, smooth=2.5, off=1.2, keep=(), alone=0):
    """A loop smoothed and thinned to the points it needs. `keep`: points that stay corners; `alone`: how many pixels along the outline no other point follows one."""
    L = np.asarray(loop, float); soft = np.stack([ndimage.gaussian_filter1d(L[:, i], smooth, mode='wrap') for i in (0, 1)], 1); corner = [int(np.linalg.norm(L - k, axis=1).argmin()) for k in keep]; n = len(L)
    for c, k in zip(corner, keep): soft[c] = k
    first = corner[0] if corner else int(soft[:, 0].argmax()); soft = np.roll(soft, -first, 0); marks = sorted({(c - first) % n for c in corner} | {0} | ({n // 2} if len(corner) < 2 else set())); soft = np.vstack((soft, soft[:1])); out = set(marks); todo = list(zip(marks, marks[1:] + [n]))
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        d = soft[b] - soft[a]; l = np.linalg.norm(d); v = soft[a:b + 1] - soft[a]; far = abs(v[:, 0] * d[1] - v[:, 1] * d[0]) / l if l > 1e-6 else np.linalg.norm(v, axis=1); k = a + int(far.argmax())
        if far.max() > off: out.add(k); todo += [(a, k), (k, b)]
    near = [m for m in marks if corner]; lone = [i for i in sorted(out - {n}) if i in marks or all(min(abs(i - m), n - abs(i - m)) > alone for m in near)]; return soft[lone]


def inset(loop, far, limit=4.):
    """The loop with every side moved into the material by `far` pixels (a number, or one for each side from its first point)."""
    L = np.asarray(loop, float); n = len(L); way = np.roll(L, -1, 0) - L; normal = np.stack((-way[:, 1], way[:, 0]), 1) / np.linalg.norm(way, axis=1, keepdims=True); far = np.broadcast_to(far, n).astype(float); out = []
    for i in range(n):
        a, b, d, e = normal[i - 1], normal[i], far[i - 1], far[i]; det = a[0] * b[1] - a[1] * b[0]
        if abs(det) < .2 and a @ b > 0: q = (a + b) / np.linalg.norm(a + b) * (d + e) / 2
        else: q = np.array((d * b[1] - e * a[1], e * a[0] - d * b[0])) / det
        long = np.linalg.norm(q); out.append(L[i] + q * min(1., limit * max(d, e) / max(long, 1e-9)))
    return np.array(out)


def crossing(p, q, r, s):
    side = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return side(p, q, r) * side(p, q, s) < -1e-9 and side(r, s, p) * side(r, s, q) < -1e-9


def filled(outer, holes=()):
    """Triangles (x, y) over a loop with holes, by clipping ears; a hole is joined to the rest by a cut of no width."""
    clean = lambda L: [tuple(p) for i, p in enumerate(np.asarray(L).round(5).tolist()) if np.linalg.norm(np.subtract(p, np.asarray(L)[i - 1])) > 1e-3]
    area = lambda L: sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(L, L[1:] + L[:1])) / 2
    P = clean(outer); P = P if area(P) > 0 else P[::-1]; rest = [clean(h) for h in holes]; rest = [h if area(h) < 0 else h[::-1] for h in rest]
    for h in sorted(rest, key=lambda h: -max(p[0] for p in h)):
        walls = [e for L in [P, *rest] for e in zip(L, L[1:] + L[:1])]
        for _, i, j in sorted((math.dist(p, q), i, j) for i, p in enumerate(P) for j, q in enumerate(h)):
            if not any(crossing(P[i], h[j], a, b) for a, b in walls): break
        else: raise ValueError('a hole cannot be joined to its outline')
        P = P[:i + 1] + h[j:] + h[:j + 1] + P[i:]
    out = []
    while len(P) > 3:
        best = None
        for i in range(len(P)):
            a, b, c = P[i - 1], P[i], P[(i + 1) % len(P)]; turn = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if turn <= 1e-7: continue
            q = np.array([p for p in P if p not in (a, b, c)]).reshape(-1, 2); inside = np.ones(len(q), bool)
            for u, v in ((a, b), (b, c), (c, a)): inside &= (v[0] - u[0]) * (q[:, 1] - u[1]) - (v[1] - u[1]) * (q[:, 0] - u[0]) >= -1e-9
            if inside.any(): continue
            fat = turn / max(math.dist(a, b), math.dist(b, c), math.dist(c, a)) ** 2
            if best is None or fat > best[0]: best = fat, i, (a, b, c)
        if best is None:
            flat = [i for i in range(len(P)) if abs(np.cross(np.subtract(P[i], P[i - 1]), np.subtract(P[(i + 1) % len(P)], P[i]))) < 1e-6]
            if not flat: raise ValueError('an outline crosses itself')
            del P[flat[0]]; continue
        out.append(best[2]); del P[best[1]]
    return out + [tuple(P)]


def bevelled(rim, inner, low, high):
    """The band between a loop and its inset, as (x, y, half thickness) triangles; `low` at the rim, a number or one for each point."""
    n = len(rim); low = np.broadcast_to(low, n); out = []
    for i in range(n):
        k = (i + 1) % n; a, b, c, d = (*rim[i], low[i]), (*rim[k], low[k]), (*inner[k], high), (*inner[i], high)
        out += [(a, b, c), (a, c, d)] if math.dist(a, c) <= math.dist(b, d) else [(a, b, d), (b, c, d)]
    return out


def cut(tris, x):
    """Triangles before and after the line across the weapon at x."""
    sides = [], []
    for t in tris:
        for s, keep in ((-1, sides[0]), (1, sides[1])):
            poly = []
            for a, b in zip(t, t[1:] + t[:1]):
                if (a[0] - x) * s >= 0: poly.append(a)
                if (a[0] - x) * (b[0] - x) < 0: p, q = sorted((a, b)); w = (x - p[0]) / (q[0] - p[0]); poly.append((x, *(p[k] + w * (q[k] - p[k]) for k in (1, 2))))
            keep += [(poly[0], poly[i], poly[i + 1]) for i in range(1, len(poly) - 1)]
    return sides


def slab(w, tris, group):
    """A flat piece: the triangles in front, their mirror behind, and a wall wherever an open border is thick."""
    T = np.round(np.array(tris, float), 4); area = (T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 1, 1] - T[:, 0, 1]) * (T[:, 2, 0] - T[:, 0, 0]); T = T[abs(area) > 1e-3]; area = area[abs(area) > 1e-3]; T[area < 0] = T[area < 0][:, ::-1]
    T = T.tolist(); edges = {}
    for t in T:
        for a, b in zip(t, t[1:] + t[:1]): edges[tuple(a), tuple(b)] = edges.get((tuple(a), tuple(b)), 0) + 1
    back = lambda p: [p[0], p[1], -p[2]]; out = T + [[back(p) for p in t[::-1]] for t in T]
    for a, b in edges:
        if (b, a) not in edges: out += [[list(b), list(a), back(a)], [list(b), back(a), back(b)]]
    w.add(out, [[p[:2] for p in t] for t in out], group)


def pieces(w, tris, at, groups):
    """The slab cut at each x of `at`, one group a piece."""
    for x, group in zip(at, groups): left, tris = cut(tris, x); slab(w, left, group)
    slab(w, tris, groups[-1])


def throwknife(folder=PICTURES):
    w = Weapon('throwknife', folder); loops = traced(w.mask); W = w.mask.shape[1]; rim = loops[0]; tip = rim[rim[:, 0].argmax()]; shoulder = W - 505 * 2.141
    top, low = (min(rim[(abs(rim[:, 0] - shoulder) < 30) & ((rim[:, 1] - tip[1]) * s > 60)].tolist(), key=lambda p: -s * p[1]) for s in (-1, 1)); R = calmed(rim, 4, 1.3, keep=(tip, top, low)); full = 17.
    I = inset(R, 8.); blade = R[:, 0] > shoulder - 1; d = lambda x: W - x * 2.141
    for i in np.flatnonzero(blade):      # the ridges, a little bowed so that no three points lie on one line
        x, y = R[i]; up = y < tip[1]; x = min(x, d(46)); bow = 4 * math.sin(math.pi * lerp(-x, (-d(46), 0), (-d(440), 1))); ridge = lerp(-x, *((-a, b) for a, b in (((d(46), tip[1]), (d(440), 61 * 2.141), (d(499), 29 * 2.141)) if up else ((d(46), tip[1]), (d(445), 109 * 2.141), (d(496), 136 * 2.141)))))
        I[i] = x, max(ridge - bow, y + 5) if up else min(ridge + bow, y - 5)
    I[np.linalg.norm(R - tip, axis=1) < 1] = d(46), tip[1]; holes = [calmed(h, 3, 1.) for h in loops[1:3]]; into = [inset(h, 7.) for h in holes]
    tris = bevelled(R, I, np.where(blade, 0., .55 * full), full) + [tuple((*p, full) for p in t) for t in filled(I, into)]
    for h, i in zip(holes, into): tris += bevelled(h, i, .55 * full, full)
    between = (max(h[:, 0].max() for h in holes if h[:, 0].max() < 300) + min(h[:, 0].min() for h in holes if h[:, 0].max() > 300)) / 2
    pieces(w, tris, (between, shoulder - 40), ('ring', 'grip', 'blade')); return w, dict(metres=.28 / 1852, origin=(W / 2, tip[1]), smooth=14)


def shuriken(folder=PICTURES):
    w = Weapon('shuriken', folder); loops = traced(w.mask); rim = loops[0]; mid = loops[1].mean(0); R0 = rim - mid; far = np.linalg.norm(R0, axis=1); keep = []
    for k in range(4):
        way = np.array([(1, 0), (0, 1), (-1, 0), (0, -1)][k]); along, off = R0 @ way, R0 @ way[::-1]; own = along > .45 * far.max(); i = np.flatnonzero(own); keep.append(rim[i[along[i].argmax()]])
        for s in (-1, 1): j = i[(off[i] * s).argmax()]; keep.append(rim[j])
    R = calmed(rim, 3, 1.3, keep=keep, alone=62); r = np.linalg.norm(R - mid, axis=1); corner = r > .47 * far.max(); full = 25.; I = inset(R, np.where(corner & np.roll(corner, -1), 50., 26.)); hole = calmed(loops[1], 4, 1.2); ring = inset(hole, 24.)
    tris = bevelled(R, I, np.where(corner, 0., 9.), full) + [tuple((*p, full) for p in t) for t in filled(I, [ring])] + bevelled(hole, ring, 12., full); x0, x1 = rim[:, 0].min(), rim[:, 0].max()
    pieces(w, tris, (x0 + .31 * (x1 - x0), x0 + .69 * (x1 - x0)), ('low', 'mid', 'high')); return w, dict(metres=.16 / 1834, origin=(mid[0], mid[1]), smooth=14)


def boomerang(folder=PICTURES):
    """A bent strip: its two long sides are the outline between the two round ends."""
    w = Weapon('boomerang', folder); rim = traced(w.mask)[0]; rim = np.stack([ndimage.gaussian_filter1d(rim[:, i], 6, mode='wrap') for i in (0, 1)], 1); W, H = w.mask.shape[::-1]
    a, b = int(rim[:, 0].argmin()), int(rim[:, 1].argmax()); rim = np.roll(rim, -a, 0); b = (b - a) % len(rim); sides = [rim[:b + 1], np.vstack((rim[b:], rim[:1]))[::-1]]; u = np.linspace(0, 1, 400)
    even = lambda P: (lambda s: np.stack([np.interp(u, s / s[-1], P[:, i]) for i in (0, 1)], 1))(np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); A, B = (even(s) for s in sides)
    line = (A + B) / 2
    for _ in range(4):      # the points straight across the middle line, not at the same share of each side's length
        way = np.gradient(ndimage.gaussian_filter1d(line, 8, axis=0, mode='nearest'), axis=0); way /= np.linalg.norm(way, axis=1, keepdims=True); out = []
        for P in (A, B): d = (P[None] - line[:, None]) @ way[..., None]; d = abs(d[..., 0]) + .15 * np.linalg.norm(P[None] - line[:, None], axis=2); out.append(P[d.argmin(1)])
        new = (out[0] + out[1]) / 2; line[20:-20] = ndimage.gaussian_filter1d(new, 5, axis=0, mode='nearest')[20:-20]
    half = np.linalg.norm(out[0] - out[1], axis=1) / 2; half = np.where((u > .05) & (u < .95), ndimage.gaussian_filter1d(half, 5), half); far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]; L = far[-1]
    ends = {}; stations = []
    for s in [0, .004, .012, .024, .04, *np.linspace(.06, .30, 6), *np.linspace(.34, .66, 13), *np.linspace(.70, .94, 6), .96, .976, .988, .996, 1]:
        x, y = (np.interp(s, far / L, line[:, i]) for i in (0, 1)); dx, dy = (np.interp(s, far / L, way[:, i]) for i in (0, 1)); near = min(s, 1 - s) * L; side = lerp(s, (0, np.interp(.06, far / L, half)), (.06, np.interp(.06, far / L, half)), (.94, np.interp(.94, far / L, half)), (1, np.interp(.94, far / L, half))) if min(s, 1 - s) < .06 else np.interp(s, far / L, half)
        if near < side: side *= max(.05, math.sqrt(1 - (1 - near / side) ** 2))
        stations.append((x, y, side, math.atan2(dx, -dy), min(24., .30 * side)))
    i, j = (min(range(len(stations)), key=lambda k: abs(stations[k][0] - v) + (0 if stations[k][1] < 400 else 1e4)) for v in (.34 * W, .62 * W))
    for group, part in (('end', stations[:i + 1]), ('bend', stations[i:j + 1]), ('arm', stations[j:])): w.loft(part, group, 16, wrap=0.)
    return w, dict(metres=.34 / 1541, origin=(0, stations[i][1]), smooth=45)


def harpoon(folder=PICTURES):
    w = Weapon('harpoon', folder); w.swatch('iron', (92, 84, 76), .14); W, H = w.mask.shape[::-1]; d = lambda x: W - x * 2587 / 880
    mid = 551 * 1. ; mid = float(np.mean(w.rows(d(1300 - 900)))); cuts = [d(v - 900) for v in (1775, 1740, 1528, 1162, 1104)]
    for a, b, group, cap in zip(cuts, cuts[1:], ('butt', 'grip', 'shaft', 'collar'), ('iron', None, None, 'iron')):
        at, low, high = w.outline(a + (3 if group == 'butt' else 0), b, 2, 3 if group in ('butt', 'collar') else 8, near=mid); at = at.astype(float); at[-1] = b; w.loft(spans(at, low, high, 1.4, deep=lambda x, h: h), group, 16, cap=cap)
    at, low, high = w.outline(cuts[4] - 4, d(1030 - 900), 2, 6, near=mid); w.loft(spans(at, low, high, 1.5, deep=lambda x, h: lerp(x, (cuts[4], .95 * h), (d(1030 - 900), 11.))), 'neck', 14, cap='iron')
    head = w.mask.copy(); head[:, :int(d(1086 - 900))] = False; rim = traced(head)[0]; tip = rim[rim[:, 0].argmax()]; barbs = [min(rim[(rim[:, 1] - mid) * s > 40].tolist(), key=lambda p: p[0]) for s in (-1, 1)]; back = [p for p in rim.tolist() if abs(p[1] - mid) < 60 and p[0] <= rim[abs(rim[:, 1] - mid) < 30][:, 0].min() + 1]; keep = [tip, *barbs, min(back, key=lambda p: p[1]), max(back, key=lambda p: p[1])]
    R = calmed(rim, 2.5, 1.3, keep=keep, alone=60); I = inset(R, 9.); full = 15.; flat = filled(I)
    slab(w, bevelled(R, I, 2., full) + [tuple((*p, full) for p in t) for t in flat], 'head'); return w, dict(metres=1.4 / 2555, origin=(0, mid), smooth=24)


THROWN = {
    'throwknife': {'build': throwknife, 'item': 'sr4-throwing-knife-2273b8c3cf', 'models': [('wthax', '061')], 'texture': 'sr2273b8c_06', 'parts': (['ring'], ['grip'], ['blade']), 'flying': 'wthax_001'},
    'shuriken': {'build': shuriken, 'item': 'sr4-shuriken-d066df7e74', 'models': [('wthax', '051')], 'texture': 'sr76c47acf_05', 'parts': (['low'], ['mid'], ['high'])},
    'boomerang': {'build': boomerang, 'item': 'sr4-boomerang-00d9c20be1', 'models': [('wthax', '071')], 'texture': 'srecbfcf53_07', 'parts': (['end'], ['bend'], ['arm']), 'turned': True},
    'harpoon': {'build': harpoon, 'item': 'sr4-harpoon-javelin-8568b11a61', 'models': [('wthax', '081')], 'texture': 'sr8568b11a_08', 'parts': (['butt', 'grip'], ['shaft'], ['collar', 'neck', 'head'])},
}

FLIGHT = (0., -.110686, -.021)                    # where the flying copy lies on its turning node, as the published one's: it spins about its middle
TURNING = (.00039948, -.115519, .0231886)         # the turning node on the model


def flying(rig, name, texture, made, parts):
    """The game's thrown-axe projectile `name` with this weapon on it. `rig`: the published model's text without its meshes; the clips
    of the turning node and the trail are in it. The turning node is the middle part, and the first of the three: the others hang on it."""
    at = rig.index('    node emitter'); own = 'g_' + name; blocks = []
    for i, (seen, dark) in enumerate((('g_swthrow_b', 'g_swthrows_b'), (own, 'g_swthrows_m'), ('g_swthrow_t', 'g_swthrows_t'))):
        mine = np.isin(made['shape'], parts[i]); p = made['p'][mine] + FLIGHT; s = melee_native.shadow(melee_native.pieces(p, made['shape'][mine]))
        blocks += [(i != 1, mesh_node(seen, name if i == 1 else own, p, made['n'][mine], made['uv'][mine], texture, TURNING if i == 1 else (0, 0, 0))), (True, mesh_node(dark, own, s, flat(s), np.zeros((len(s), 3, 2)), 'null', shadow=1, render=0))]
    return rig[:at] + ''.join(block for _, block in sorted(blocks, key=lambda b: b[0])) + rig[at:]
