"""Melee weapons built from numbers and one side picture.

A weapon is a few closed solids: `loft` (rings of a round or boxed section along a line: grips, collars, pommels, guards),
`sheet` (a grid of points with a half thickness: blades with bevels, fullers and teeth), `cross` (a cross-guard), `tube`
and `frame` (bent and square bars), `stud`, `ball`, `disc`, `link`. The outline is read from the picture's mask, the depth
is given by numbers. The picture is also the texture: every face is mapped straight onto it, and plain worn material
(`swatch`) covers what a side picture cannot show.

All lengths are picture pixels, x right, y down, z towards the viewer, until `finish` turns them into metres and native axes.
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from .procgun import dimmed

PICTURES = Path(__file__).resolve().parents[2] / 'sources/srn_weapon/melee-pictures'


class Weapon:
    def __init__(self, name, folder=PICTURES):
        self.name = name; self.picture, self.mask = np.asarray(Image.open(Path(folder) / f'{name}.png').convert('RGB')), np.asarray(Image.open(Path(folder) / f'{name}-mask.png').convert('L')) > 127
        if self.picture.shape[:2] != self.mask.shape: raise ValueError(f'{name}: the picture and its mask differ in size')
        self.p, self.t, self.group = [], [], []; self.swatches = {}; self._box = None
        self.far = None      # (patch, lettering) boxes (x0, y0, x1, y1): the far side reads a copy of the patch whose lettering is turned round

    # ---- reading the picture
    def rows(self, x, near=None):
        """The top and bottom of the outline at column x (the run that holds `near`, or the whole span)."""
        return self._span(self.mask[:, int(round(x))], near)

    def cols(self, y, near=None): return self._span(self.mask[int(round(y))], near)

    @staticmethod
    def _span(line, near):
        on = np.flatnonzero(line)
        if not len(on): return None
        if near is None: return on[0] + 1.5, on[-1] - .5
        runs = np.split(on, np.flatnonzero(np.diff(on) > 1) + 1); run = min(runs, key=lambda r: 0 if r[0] <= near <= r[-1] else min(abs(r[0] - near), abs(r[-1] - near))); return run[0] + 1.5, run[-1] - .5

    def outline(self, a, b, step=2, smooth=0., near=None, along='x'):
        """at, low, high arrays of the outline between a and b."""
        at = np.arange(a, b + .1, step); f = self.rows if along == 'x' else self.cols
        got = np.array([f(v, near(v) if callable(near) else near) for v in at], float); low, high = got.T
        if smooth: low, high = (ndimage.gaussian_filter1d(v, smooth / step, mode='nearest') for v in (low, high))
        return at, low, high

    # ---- mesh
    def add(self, tris, uv, group, outward=True):
        tris, uv = np.asarray(tris, float), np.asarray(uv, float); area = np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1); keep = area > 1e-6; tris, uv = tris[keep], uv[keep]
        if outward:      # one closed solid: turn it inside out if its volume is negative (y points down, so the sign is reversed)
            volume = np.einsum('ij,ij->i', tris[:, 0] - tris.mean((0, 1)), np.cross(tris[:, 1] - tris.mean((0, 1)), tris[:, 2] - tris.mean((0, 1)))).sum()
            if volume < 0: tris, uv = tris[:, ::-1], uv[:, ::-1]
        self.p.append(tris); self.t.append(uv); self.group.append((group, len(tris)))

    def swatch(self, name, colour, grain=.10, size=128):
        """A square of plain worn material for what the picture does not show; `at` maps -1..1 onto it."""
        if name not in self.swatches: self.swatches[name] = (len(self.swatches), colour, grain)

    def loft(self, stations, group, sides=16, shape='round', depth=.8, cap=None, wrap=.5, spin=0., edge=None, fit=1., along=None):
        """stations: (x, y, half width along the picture, normal angle in the picture or None, half depth or None). `cap`: a swatch for the two ends."""
        if shape == 'round': ring = [(math.cos(a), math.sin(a)) for a in np.linspace(0, 2 * math.pi, sides, endpoint=False) + spin]
        elif shape == 'box': c = .72; ring = [(1, c), (c, 1), (-c, 1), (-1, c), (-1, -c), (-c, -1), (c, -1), (1, -c)]
        elif shape == 'soft': ring = [(math.copysign(abs(math.cos(a)) ** .62, math.cos(a)), math.copysign(abs(math.sin(a)) ** .62, math.sin(a))) for a in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
        elif shape == 'hex': ring = [(1, 0), (.4, 1), (-.4, 1), (-1, 0), (-.4, -1), (.4, -1)]
        rings, maps = [], []
        for x, y, half, angle, deep in stations:
            nx, ny = (0., -1.) if angle is None else (math.cos(angle), math.sin(angle)); deep = depth * half if deep is None else deep
            rings.append([(x + nx * half * a, y + ny * half * a, deep * b) for a, b in ring])
            across = [a if wrap == 0 else (1 - wrap) * a + wrap * (1 - 2 * math.atan2(abs(b), a) / math.pi) for a, b in ring]; maps.append([((along(x) if along else x) + nx * half * a * fit, y + ny * half * a * fit) for a in across])
        tris, uv = [], []; n = len(ring); far = np.r_[0, np.cumsum([math.dist(stations[i][:2], stations[i + 1][:2]) for i in range(len(stations) - 1)])]; far = 2 * far / far[-1] - 1
        for i in range(len(rings) - 1):
            for j in range(n):
                k = (j + 1) % n; a, b, c, d = rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]; e, f, g, h = maps[i][j], maps[i][k], maps[i + 1][k], maps[i + 1][j]
                if edge and abs(ring[j][0]) == 1 and ring[j][0] == ring[k][0]: e, f, g, h = (self.at(edge, *q) for q in ((far[i], -1), (far[i], 1), (far[i + 1], 1), (far[i + 1], -1)))
                tris += [(a, b, c), (a, c, d)]; uv += [(e, f, g), (e, g, h)]
        for end, flip in ((0, True), (-1, False)):
            middle = tuple(np.mean(rings[end], 0)); centre = tuple(np.mean(maps[end], 0)); spread = max(1e-6, max(math.dist(p, middle) for p in rings[end]))
            for j in range(n):
                k = (j + 1) % n; tri = (rings[end][k], rings[end][j], middle) if flip else (rings[end][j], rings[end][k], middle); tris.append(tri)
                if cap is None: one = (maps[end][k], maps[end][j], centre) if flip else (maps[end][j], maps[end][k], centre)
                else: one = tuple(self.at(cap, (p[2] - middle[2]) / spread, math.copysign(math.dist(p[:2], middle[:2]), (p[1] - middle[1]) or 1.) / spread) for p in tri)
                uv.append(one)
        self.add(tris, uv, group)

    SIZE, WIDE = 128, 512

    def at(self, name, a, b):
        """The place of -1..1 on a swatch, in the picture's pixels: swatches lie in a row under the cropped picture."""
        k = self.swatches[name][0]; x0, y0, _, y1 = self.box(); s, l = self.SIZE, self.WIDE; return x0 + l * k + l / 2 + a * (l / 2 - 8), y1 + 8 + s / 2 + b * (s / 2 - 8)

    def box(self):
        if self._box is None: ys, xs = np.nonzero(self.mask); self._box = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        return self._box

    def sheet(self, grid, group, side=None):
        """grid[i][j] = (x, y, half thickness): the front and its mirror behind, joined by walls wherever the border is thick."""
        G = np.asarray(grid, float); m, n = G.shape[:2]; tris, uv = [], []
        for sign in (1, -1):
            P = G * (1, 1, sign)
            for i in range(m - 1):
                for j in range(n - 1):
                    a, b, c, d = P[i, j], P[i, j + 1], P[i + 1, j + 1], P[i + 1, j]
                    # split along the shorter diagonal, so narrow teeth keep their shape
                    pair = [(a, b, c), (a, c, d)] if np.linalg.norm(a - c) <= np.linalg.norm(b - d) else [(a, b, d), (b, c, d)]
                    for tri in pair: tri = tri if sign > 0 else tri[::-1]; tris.append(tri); uv.append([q[:2] for q in tri])
        T = G[..., :2].copy()
        for edge, near, next_ in ((0, 1, 2), (-1, -2, -3)):
            way = G[:, next_, :2] - G[:, edge, :2]; far = np.maximum(np.linalg.norm(way, axis=1), 1e-6); T[:, edge] += way * np.minimum(.6, 5.5 / far)[:, None]; close = np.linalg.norm(G[:, near, :2] - G[:, edge, :2], axis=1) < 4; T[close, near] = T[close, edge]
        inner = {(round(g[0], 4), round(g[1], 4)): tuple(q) for g, q in zip(G.reshape(-1, 3), T.reshape(-1, 2))}; uv = [[inner[round(q[0], 4), round(q[1], 4)] for q in tri] for tri in uv]
        rim = [G[0, j] for j in range(n)] + [G[i, n - 1] for i in range(1, m)] + [G[m - 1, j] for j in range(n - 2, -1, -1)] + [G[i, 0] for i in range(m - 2, 0, -1)]; middle = G[..., :2].reshape(-1, 2).mean(0)
        for a, b in zip(rim, rim[1:] + rim[:1]):
            A, B, C, D = a, b, b * (1, 1, -1), a * (1, 1, -1)
            for tri in ((A, D, C), (A, C, B)): tris.append(tri); uv.append([inner[round(q[0], 4), round(q[1], 4)] for q in tri])
        self.add(tris, uv, group)

    def link(self, x, y, angle, roll, long, wide, wire, group, around=12, sides=6):
        """A stadium-shaped ring lying along `angle`, turned by `roll` about its own length."""
        straight = long / 2 - wide / 2; path = []
        for a in np.linspace(0, 2 * math.pi, around, endpoint=False) + math.pi / around: path.append((math.copysign(straight, math.cos(a)) + (wide / 2 - wire) * math.cos(a), (wide / 2 - wire) * math.sin(a), math.cos(a), math.sin(a)))
        cosr, sinr, cosa, sina = math.cos(roll), math.sin(roll), math.cos(angle), math.sin(angle); rings = []
        for u, v, nu, nv in path:
            ring = []
            for b in np.linspace(0, 2 * math.pi, sides, endpoint=False):
                U, V, W = u + wire * math.cos(b) * nu, v + wire * math.cos(b) * nv, wire * math.sin(b); V, W = V * cosr - W * sinr, V * sinr + W * cosr; ring.append((x + U * cosa - V * sina, y + U * sina + V * cosa, W))
            rings.append(ring)
        tris = []
        for i in range(around):
            for j in range(sides):
                k, l = (i + 1) % around, (j + 1) % sides; a, b, c, d = rings[i][j], rings[i][l], rings[k][l], rings[k][j]; tris += [(a, b, c), (a, c, d)]
        self.add(tris, [[q[:2] for q in tri] for tri in tris], group)

    def tube(self, path, radii, group, sides=8, flat=1., closed=False, step=9.):
        """A bent bar through (x, y, z) points, smoothed; `flat` thins it across the picture's depth."""
        from scipy.interpolate import CubicSpline
        P = np.array(path, float); P = np.vstack((P, P[:1])) if closed else P; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; curve = CubicSpline(d, P, bc_type='periodic' if closed else 'natural'); fine = np.linspace(0, d[-1], 400); way = curve(fine, 1); way /= np.linalg.norm(way, axis=1, keepdims=True)
        turn = np.r_[0, np.cumsum(np.arccos(np.clip((way[1:] * way[:-1]).sum(1), -1, 1)))]; cost = turn / math.radians(17) + fine / (step * 9); n = max(2, int(math.ceil(cost[-1]))); at = np.interp(np.linspace(0, cost[-1], n + 1), cost, fine); at = at[:-1] if closed else at; R = np.interp(at / d[-1], np.linspace(0, 1, len(radii)), radii) if np.ndim(radii) else np.full(len(at), float(radii)); rings = []
        for s, rad in zip(at, R):
            c, w = curve(s), curve(s, 1); w = w / np.linalg.norm(w); side = np.cross(w, (0, 0, 1.)); side /= max(np.linalg.norm(side), 1e-6); up = np.cross(side, w); rings.append([c + rad * (math.cos(a) * side + flat * math.sin(a) * up) for a in np.linspace(0, 2 * math.pi, sides, endpoint=False)])
        rings = np.array(rings); m = len(rings); middle = [curve(s) for s in at]; soft = [[c + (q - c) * .72 for q in ring] for c, ring in zip(middle, rings)]; tris, uv = [], []
        for i in range(m if closed else m - 1):
            for j in range(sides):
                k, l = (i + 1) % m, (j + 1) % sides
                for tri in (((i, j), (i, l), (k, l)), ((i, j), (k, l), (k, j))): tris.append([rings[a][b] for a, b in tri]); uv.append([soft[a][b][:2] for a, b in tri])
        if not closed:
            for e in (0, m - 1):
                for j in range(sides): l = (j + 1) % sides; tri = (rings[e][l], rings[e][j], middle[e]) if e == 0 else (rings[e][j], rings[e][l], middle[e]); tris.append(tri); uv.append([middle[e][:2]] * 3)
        self.add(tris, uv, group)

    def frame(self, points, half, deep, group):
        """A closed bar with square corners through (x, y) points."""
        P = np.array(points, float); n = len(P); rings = []
        for i in range(n):
            a, b = P[i] - P[i - 1], P[(i + 1) % n] - P[i]; a /= np.linalg.norm(a); b /= np.linalg.norm(b); d = a + b; d /= np.linalg.norm(d); wide = half / max(.6, float(d @ a)); side = np.array((-d[1], d[0])); rings.append([(*(P[i] + side * wide * u), deep * v) for u, v in ((1, .6), (.6, 1), (-.6, 1), (-1, .6), (-1, -.6), (-.6, -1), (.6, -1), (1, -.6))])
        tris, uv = [], []
        for i in range(n):
            for j in range(8):
                k, l = (i + 1) % n, (j + 1) % 8
                for tri in (((i, j), (i, l), (k, l)), ((i, j), (k, l), (k, j))): tris.append([rings[a][b] for a, b in tri]); uv.append([tuple(P[a] + (np.array(rings[a][b][:2]) - P[a]) * .7) for a, b in tri])
        self.add(tris, uv, group)

    def stud(self, x, y, r, z0, z1, group, sides=14):
        """A round boss on both faces."""
        for s in (1, -1):
            R = [[(x + q * math.cos(a), y + q * math.sin(a), s * z) for a in np.linspace(0, 2 * math.pi, sides, endpoint=False)] for q, z in ((r, z0), (r, z1 - r * .15), (r * .84, z1))]; tris = []
            for j in range(sides):
                k = (j + 1) % sides
                for i in range(2): tris += [(R[i][j], R[i][k], R[i + 1][k]), (R[i][j], R[i + 1][k], R[i + 1][j])]
                tris += [(R[2][j], R[2][k], (x, y, s * z1)), (R[0][k], R[0][j], (x, y, s * z0))]
            self.add(tris, [[(x + (q[0] - x) * .9, y + (q[1] - y) * .9) for q in t] for t in tris], group)

    def ball(self, x, y, z, r, group, sides=12):
        n = sides // 2; rings = [[(x + r * math.cos(b), y + r * math.sin(b) * math.cos(a), z + r * math.sin(b) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, sides, endpoint=False)] for b in np.linspace(0, math.pi, n + 1)]; tris = []
        for i in range(n):
            for j in range(sides): l = (j + 1) % sides; tris += [(rings[i][j], rings[i][l], rings[i + 1][l]), (rings[i][j], rings[i + 1][l], rings[i + 1][j])]
        self.add(tris, [[(x + (q[0] - x) * .85, y + (q[1] - y) * .85) for q in t] for t in tris], group)

    def disc(self, x0, x1, y0, y1, group, cap, depth=.93, sides=28):
        """A guard plate across the weapon."""
        mid, half = (y0 + y1) / 2, (y1 - y0) / 2; b = min(3., (x1 - x0) / 4); self.loft([(x0, mid, half - 5, None, None), (x0 + b, mid, half, None, None), (x1 - b, mid, half, None, None), (x1, mid, half - 5, None, None)], group, sides, depth=depth, cap=cap)

    def cross(self, ys, near, hidden, lo_hi, deep, group, cap, off=1.2, shape='box'):
        """A cross-guard along y: read from the outline, and from lo_hi where the blade and the grip hide it."""
        ys = np.asarray(ys, float); lo, hi = np.array([[f(y) for f in lo_hi] if hidden[0] < y < hidden[1] else self.cols(y, near(y)) for y in ys], float).T; self.loft(spans(ys, lo, hi, off, along='y', deep=lambda y, h: deep(y)), group, shape=shape, cap=cap, wrap=.25, edge=cap if shape == 'box' else None)

    # ---- finishing
    def texture(self):
        """The picture from edge to edge, its outside filled with the nearest inside colour, swatches under it; a power of two each way."""
        x0, y0, x1, y1 = self.box(); row = max(self.SIZE if self.swatches else 0, self.far[0][3] - self.far[0][1] if self.far else 0); y2 = y1 + (row + 16 if row else 0); inside = ndimage.binary_erosion(self.mask, iterations=4)
        need = self.WIDE * len(self.swatches) + (self.far[0][2] - self.far[0][0] if self.far else 0)
        if need > x1 - x0: raise ValueError(f'{self.name}: the plain materials and the lettering need {need} px beside each other, the picture is {x1 - x0} wide')
        near = ndimage.distance_transform_edt(~inside, return_distances=False, return_indices=True); full = self.picture[tuple(near)]; sheet = np.zeros((y2 - y0, x1 - x0, 3)); sheet[:] = full[min(self.picture.shape[0] - 1, y1 - 1), x0:x1][None]
        end = min(y2, full.shape[0]); sheet[:end - y0] = full[y0:end, x0:x1]; rng = np.random.default_rng(5)
        for name, (k, colour, grain) in self.swatches.items():
            s, l = self.SIZE, self.WIDE; noise = ndimage.gaussian_filter(rng.normal(0, 1, (s, l)), (.7, 5)) * 3 + ndimage.gaussian_filter(rng.normal(0, 1, (s, l)), 9) * 9; sheet[y1 + 8 - y0:y1 + 8 - y0 + s, l * k:l * (k + 1)] = np.clip(np.array(colour) * (1 + grain * noise[..., None]), 0, 255)
        if self.far:
            (a, b, c, d), (e, f, g, h) = self.far; patch = sheet[b - y0:d - y0, a - x0:c - x0].copy(); letters = patch[f - b:h - b, e - a:g - a]; u = np.minimum(np.arange(letters.shape[1]), np.arange(letters.shape[1])[::-1]); v = np.minimum(np.arange(letters.shape[0]), np.arange(letters.shape[0])[::-1]); k = np.clip(np.minimum(u[None], v[:, None]) / 5., 0, 1)[..., None]
            patch[f - b:h - b, e - a:g - a] = letters[:, ::-1] * k + letters * (1 - k); q = self.WIDE * len(self.swatches); sheet[y1 + 8 - y0:y1 + 8 - y0 + d - b, q:q + c - a] = patch
        wide = 2 ** round(math.log2(sheet.shape[1])); tall = 2 ** math.ceil(math.log2(sheet.shape[0] * wide / sheet.shape[1]) - .25)
        while wide * tall > 2 ** 20: wide, tall = (wide, tall // 2) if tall * 2 <= wide else (wide // 2, tall // 2)      # no more texture memory than a published melee weapon
        return Image.fromarray(dimmed(sheet.round().astype(np.uint8))).resize((wide, tall), Image.LANCZOS), (x0, y0, x1, y2)

    def finish(self, metres, left=False, origin=None, smooth=38, high=1., across=False):
        """({p, n, uv, shape}, texture): triangles in metres and native axes, the weapon's length along +y, the picture's up along +z, its
        depth along x. `origin`: the picture point in the hand; `left`: the grip is at the picture's right; `high` squeezes the picture's height;
        `across`: held by a grip across the picture, whose right goes to +z and whose up goes to +y."""
        picture, (x0, y0, x1, y2) = self.texture(); p, t = np.concatenate(self.p), np.concatenate(self.t)
        if self.far:
            (a, b, c, d), _ = self.far; back = (p[..., 2].mean(1) < 0) & (t[..., 0] > a - .01).all(1) & (t[..., 0] < c + .01).all(1) & (t[..., 1] > b).all(1) & (t[..., 1] < d).all(1)
            box = self.box(); t = t.copy(); t[back] += (box[0] + self.WIDE * len(self.swatches) - a, box[3] + 8 - b)
        uv = np.stack(((t[..., 0] - x0) / (x1 - x0), 1 - (t[..., 1] - y0) / (y2 - y0)), -1); (ox, oy), s = origin, -1 if left else 1
        q = np.stack((s * p[..., 2], s * (p[..., 0] - ox), -(p[..., 1] - oy) * high), -1) * metres
        if across: q = np.stack((-q[..., 0], q[..., 2], q[..., 1]), -1)
        n = normals(q, smooth)
        if np.einsum('ij,ij->i', q[:, 0], np.cross(q[:, 1], q[:, 2])).sum() < 0: q, uv, n = q[:, ::-1], uv[:, ::-1], -n[:, ::-1]
        return {'p': q, 'n': n, 'uv': uv, 'shape': np.concatenate([[g] * c for g, c in self.group])}, picture


def normals(q, smooth):
    """Corner normals: faces that meet at a point at less than `smooth` degrees share theirs, weighted by area."""
    face = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); unit = face / np.maximum(np.linalg.norm(face, axis=1, keepdims=True), 1e-20); key = np.round(q.reshape(-1, 3) / 2e-6).astype(np.int64)
    _, where = np.unique(key, axis=0, return_inverse=True); where = where.reshape(-1); order = np.argsort(where, kind='stable'); out = np.zeros((len(q) * 3, 3)); limit = math.cos(math.radians(smooth)); starts = np.flatnonzero(np.r_[True, np.diff(where[order]) > 0]); ends = np.r_[starts[1:], len(order)]
    for a, b in zip(starts, ends):
        corners = order[a:b]; faces = corners // 3; near = unit[faces] @ unit[faces].T > limit; out[corners] = near @ face[faces]
    return (out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-20)).reshape(-1, 3, 3)


def chosen(at, *curves, off=.7):
    """The fewest stations between which straight lines stay within `off` pixels of every curve (Douglas-Peucker)."""
    keep = {0, len(at) - 1}; todo = [(0, len(at) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        w = (at[a:b + 1] - at[a]) / (at[b] - at[a]); far = np.max([abs(c[a:b + 1] - (c[a] + w * (c[b] - c[a]))) for c in curves], 0); k = a + int(far.argmax())
        if far.max() > off: keep.add(k); todo += [(a, k), (k, b)]
    return sorted(keep)


def spans(at, low, high, off=.7, **more):
    """Loft stations along x (or y with along='y') from an outline."""
    y = more.get('along') == 'y'; deep = more.get('deep'); out = []
    for i in chosen(at, low, high, off=off):
        mid, half = (low[i] + high[i]) / 2, max(.3, (high[i] - low[i]) / 2); d = deep(at[i], half) if callable(deep) else deep; out.append((mid, at[i], half, 0., d) if y else (at[i], mid, half, None, d))
    return out


def lerp(x, *points): xs, ys = zip(*points); return float(np.interp(x, xs, ys))


def smoothed(v, s, a=0, b=None):
    out = v.copy(); out[a:b] = ndimage.gaussian_filter1d(v, s, mode='nearest')[a:b]; return out


def edged(w, a, b, tip, section, near=None, soft=10, off=.5, sharp=60, group='blade', extra=(), start=None):
    """A blade from x = a to the tip at x = b; section(x, top, bottom) gives the rows (y, half thickness) across it."""
    at, low, high = w.outline(a, b, 1, 0, near=near); calm = at < b - sharp; low = np.where(calm, smoothed(low, soft), smoothed(low, 2)); high = np.where(calm, smoothed(high, soft), smoothed(high, 2)); grid = []
    if start: low, high = (np.where(at < start[0], v, u) for v, u in ((start[1], low), (start[2], high)))
    for i in sorted(set(chosen(at, low, high, off=off)) | {int(abs(at - x).argmin()) for x in extra}): grid.append([(at[i], y, t) for y, t in section(at[i], low[i], high[i])])
    grid.append([(b + 1.5, tip, 0.)] * len(grid[0])); w.sheet(grid, group)


def single(ridge, thick, spine=.66):
    """Spine above, cutting edge below, a ridge between them."""
    def rows(x, a, b): full = min(1., (b - a) / 34); return [(a, .88 * spine * thick * full), (a + 1.2 * full, spine * thick * full), (a + ridge * (b - a), thick * full), (b, 0.)]
    return rows
