"""Tailored pieces attached to an already fitted, open blazer. Distances are in metres."""
import numpy as np

from tools.armorkit import robe
from tools.armorkit.registry import require
from .tailor import _unit


class Front:
    """Walk horizontal sections of the outer shell from the actual opening, carrying skin weights."""

    def __init__(self, vertices, faces, matrix, marks):
        self.v, self.matrix = vertices, matrix
        self.torso, self.edge = marks['torso'], marks['edge']
        outer = (marks['arm'] < 0.5) & ~marks['hidden'] & ~marks['lining']
        self.faces = faces[outer[faces].all(axis=1)]
        self.top = vertices[outer & (self.edge == 0), 2].max()
        self.scale = (self.top - self.torso[2]) / 0.49

    def row(self, side, z, distances):
        # Each intersected triangle has two crossing edges. Use vertex indices for connectivity
        # so a sleeve, back or lining close in space cannot become part of the section.
        below = self.v[:, 2] < z
        mask = below[self.faces]
        cut = self.faces[mask.any(axis=1) & ~mask.all(axis=1)]
        edges = np.stack((cut, np.roll(cut, -1, axis=1)), axis=-1)
        crossed = edges[below[edges[:, :, 0]] != below[edges[:, :, 1]]]
        keys, inverse = np.unique(np.sort(crossed, axis=1), axis=0, return_inverse=True)
        graph = {}
        for a, b in inverse.reshape(-1, 2):
            graph.setdefault(a, []).append(b)
            graph.setdefault(b, []).append(a)
        i, j = keys.T
        part = ((z - self.v[i, 2]) / (self.v[j, 2] - self.v[i, 2]))[:, None]
        xyz = self.v[i] + part * (self.v[j] - self.v[i])
        weights = self.matrix[i] + part * (self.matrix[j] - self.matrix[i])
        rim = [k for k in graph if len(graph[k]) == 1 and (self.edge[keys[k]] == 0).all()
               and side * (xyz[k, 0] - self.torso[0]) > 0]
        require(rim, f'No open blazer rim on side {side} at {z:.4f} m')
        path = [max(rim, key=lambda k: xyz[k, 1])]
        while True:
            more = [k for k in graph[path[-1]] if k not in path]
            if not more:
                break
            path.append(more[0])
        lengths = np.r_[0., np.cumsum(np.linalg.norm(np.diff(xyz[path], axis=0), axis=1))]
        require(lengths[-1] >= max(distances), f'Blazer panel too narrow on side {side} at {z:.4f} m')
        def sample(values):
            return np.column_stack([np.interp(distances, lengths, field) for field in values[path].T])
        return sample(xyz), sample(weights)


def panel(rows, lift):
    """A gridded piece with a rolled face, a reverse and closed edges. Columns run outwards."""
    base, weights = (np.stack(items) for items in zip(*rows))
    h, w = base.shape[:2]
    ids = np.arange(h * w).reshape(h, w)
    a, b, c, d = (x.ravel() for x in (ids[:-1, :-1], ids[1:, :-1], ids[1:, 1:], ids[:-1, 1:]))
    front = np.vstack([np.column_stack((a, b, c)), np.column_stack((a, c, d))])
    rim = np.r_[ids[:, 0], ids[-1, 1:], ids[-2::-1, -1], ids[0, -2:0:-1]]
    normals = _unit(np.cross(np.gradient(base, axis=0), np.gradient(base, axis=1)))
    if normals[0, :, 1].mean() < 0:
        normals *= -1
        front, rim = front[:, ::-1], rim[::-1]
    outer = base + normals * np.asarray(lift)[..., None]
    inner = base - 0.001 * normals
    n = h * w
    other = np.roll(rim, -1)
    walls = np.vstack([np.column_stack((other, rim, rim + n)), np.column_stack((other, rim + n, other + n))])
    v = np.vstack((outer.reshape(-1, 3), inner.reshape(-1, 3)))
    f = np.vstack((front, front[:, ::-1] + n, walls))
    skin = np.tile(weights.reshape(n, -1), (2, 1))
    # Distance to the hem of this piece, for painted topstitching.
    across = np.cumsum(np.linalg.norm(np.diff(outer, axis=1), axis=2), axis=1)
    along = np.cumsum(np.linalg.norm(np.diff(outer, axis=0), axis=2), axis=0)
    across, along = np.pad(across, ((0, 0), (1, 0))), np.pad(along, ((1, 0), (0, 0)))
    border = np.minimum(np.minimum(across, across[:, -1:] - across), np.minimum(along, along[-1:] - along))
    return v, f, skin, np.tile(border.ravel(), 2)


def button(surface, z, inset, radius):
    """One rigid bevelled disc aligned with the tangent at its fastening."""
    samples, weights = surface.row(1, z, [inset - radius, inset, inset + radius])
    right = _unit(samples[2] - samples[0])
    above, _ = surface.row(1, z + radius, [inset])
    normal = _unit(np.cross(above[0] - samples[1], right))
    up = np.cross(right, normal)
    sides = 16
    theta = np.arange(sides) * (2 * np.pi / sides)
    circle = np.cos(theta)[:, None] * right + np.sin(theta)[:, None] * up
    profile = ((0.78, -0.16), (1., 0.30), (1., 0.63), (0.83, 0.82))
    v = [samples[1] + radius * (r * circle + depth * normal) for r, depth in profile]
    back, face = (samples[1] + radius * depth * normal for depth in (-0.16, 0.82))
    v = np.vstack([*v, back, face])
    f = []
    for i in range(sides):
        j = (i + 1) % sides
        f.append((len(v) - 2, i, j))
        for _ in profile[1:]:
            f.extend([(i, i + sides, j), (j, i + sides, j + sides)])
            i, j = i + sides, j + sides
        f.append((len(v) - 1, j, i))
    border = radius * np.r_[np.repeat([1 - r for r, _ in profile], sides), 1., 1.]
    return v, np.array(f), np.tile(weights[1], (len(v), 1)), border


def join_collar(base, end_rows):
    """Bridge each shoulder with a cubic matching the tangents of the front and nape.

    The opening and radial sections can overlap on a short neck or leave a long span on
    a broad one. Blend the two joins before computing the rolled panel's normals.
    """
    start, stop = end_rows - 3, end_rows + 4
    span = stop - start
    t = np.linspace(0, 1, span + 1)[:, None, None]
    for strip in (base, base[::-1]):
        a, b = strip[start], strip[stop]
        da = (a - strip[start - 1]) * span
        db = (strip[stop + 1] - b) * span
        strip[start:stop + 1] = (a + t ** 2 * (3 - 2 * t) * (b - a)
                                 + t * (1 - t) ** 2 * da - t ** 2 * (1 - t) * db)


def collar(surface, frames, gorge, width, band):
    """Fold a continuous collar from one notch over the shoulders and round the nape to the other."""
    s = surface.scale
    u = np.linspace(0, 1, 6)
    def end(side):
        rows = []
        for t in np.linspace(0, 1, 9):
            z = gorge + (surface.top - 0.022 * s - gorge) * t
            span = (1 - t) * width * 0.76 + t * band
            rows.append(surface.row(side, z, s * (0.003 + u * span)))
        return rows
    left, right = end(-1), end(1)
    centre = frames['neck_g'][:3, 3]
    # Read the upper silhouette along vertical sections through the neck. Follow the
    # crown down the outside of the garment rather than extending the front plane.
    tri = surface.v[surface.faces]
    tri = tri[tri[:, :, 2].max(axis=1) > gorge]
    edges = np.stack((tri, np.roll(tri, -1, axis=1)), axis=2).reshape(-1, 2, 3)
    bridge = []
    for angle in np.linspace(-2.39, 2.39, 43):
        radial = np.array([np.sin(angle), -np.cos(angle), 0.])
        side = (edges - centre) @ [radial[1], -radial[0], 0.]
        hit = (side[:, 0] < 0) != (side[:, 1] < 0)
        a, b = edges[hit].transpose(1, 0, 2)
        t = side[hit, 0] / (side[hit, 0] - side[hit, 1])
        points = a + t[:, None] * (b - a)
        r = (points - centre) @ radial
        valid = np.flatnonzero((r > 0.085 * s) & (r < 0.215 * s))
        require(len(valid), 'Blazer collar does not meet the neck section')
        # On a broad neck the rim can fold back on itself. Start on the crest and take
        # the highest crossing of each radius, avoiding the underside of that fold.
        peak = valid[np.argmax(points[valid, 2])]
        # Keep the fold inside the ridge so the outer lip still rests on the back.
        distance = np.maximum(0.092 * s, r[peak] - 0.018 * s) + u * band * s
        row = centre + distance[:, None] * radial
        r0, r1 = r.reshape(-1, 2).T
        z0, z1 = points[:, 2].reshape(-1, 2).T
        with np.errstate(divide='ignore', invalid='ignore'):
            fraction = (distance[:, None] - r0) / (r1 - r0)
            heights = z0 + fraction * (z1 - z0)
        top = np.where((fraction >= 0) & (fraction <= 1), heights, -np.inf).max(axis=1)
        top = np.where(np.isfinite(top), top, points[peak, 2])
        row[:, 2] = np.maximum(top, points[peak, 2] - u * 0.025 * s) + 0.004 * s
        bridge.append(row)
    crown = np.stack(bridge)
    # The outside of the collar reaches the shoulder before its inner fold.
    for column, fraction in enumerate(u):
        at = np.linspace(3 * fraction, len(crown) - 1 - 3 * fraction, len(crown))
        for axis in range(3):
            crown[:, column, axis] = np.interp(at, np.arange(len(crown)), crown[:, column, axis])
    for _ in range(8):
        crown[1:-1] = 0.25 * (crown[:-2] + 2 * crown[1:-1] + crown[2:])
    # The yoke and nape share the upper trunk's rigid binding.
    rows = left + [(row, left[-1][1]) for row in crown] + right[::-1]
    base, weights = (np.stack(items) for items in zip(*rows))
    join_collar(base, len(left))
    return panel(list(zip(base, weights)), (0.006 + 0.005 * np.sin(np.pi * u)) * s)


def pieces(surface, frames, lapel, buttons, flap):
    """Yield named additions in fixed order. The cut scales with the fitted torso."""
    s = surface.scale
    gorge, width, waist, band = lapel
    high, low = surface.top - gorge * s, surface.torso[2] + waist * s
    for side, name in ((-1, 'left'), (1, 'right')):
        u = np.linspace(0, 1, 6)
        rows, lift = [], []
        for t in np.r_[np.linspace(0, 0.93, 18), 0.965, 1.]:
            # The wide tip falls away into the notch, leaving daylight at the gorge.
            span = 0.004 + width * t ** 0.85 - 0.05 * max(0, (t - 0.93) / 0.07)
            rows.append(surface.row(side, low + 0.012 * s + t * (high - low - 0.012 * s), s * (0.002 + span * u)))
            lift.append(s * (0.004 + (0.007 * np.sin(np.pi * u) + 0.004 * u) * np.sqrt(t)))
        yield name + 'Lapel', panel(rows, lift)
        below, tall, inset, wide = flap
        rows = []
        u = np.linspace(0, 1, 11)
        for t in (0., 0.25, 0.5, 0.75, 0.9, 1.):
            bevel = 0.012 * max(0, (t - 0.75) / 0.25)
            rows.append(surface.row(side, surface.torso[2] - (below + t * tall) * s,
                                    (inset + bevel + u * (wide - 2 * bevel)) * s))
        yield name + 'Flap', panel(rows, s * np.linspace(0.004, 0.009, len(rows))[:, None])
    yield 'collar', collar(surface, frames, high, width, band)
    inset, drop, radius = buttons
    for i in range(2):
        yield f'button{i + 1}', button(surface, low - i * drop * s, inset * s, radius * s)


def attach(vertices, faces, matrix, marks, frames, lapel, buttons, flap):
    """Append the cut pieces without refitting or rebinding any of the original robe."""
    surface = Front(vertices, faces, matrix, marks)
    points, triangles, skin = [vertices], [faces], [matrix]
    kinds, borders = [np.zeros(len(vertices))], [np.zeros(len(vertices))]
    counts = {}
    offset = len(vertices)
    for name, (v, f, weights, border) in pieces(surface, frames, lapel, buttons, flap):
        points.append(v)
        triangles.append(f + offset)
        skin.append(robe.limited(weights))
        kinds.append(np.full(len(v), 2 if name.startswith('button') else 1))
        borders.append(border)
        counts[name] = {'firstVertex': offset, 'vertices': len(v), 'triangles': len(f)}
        offset += len(v)
    extended = marks.copy()
    for key, values in marks.items():
        if np.shape(values) == (len(vertices),):
            fill = np.inf if key in ('edge', 'collar', 'hem', 'cuff') else 0
            extended[key] = np.concatenate([values, np.full(offset - len(vertices), fill, dtype=values.dtype)])
    extended.update(trim=np.concatenate(kinds), border=np.concatenate(borders), scale=surface.scale, top=surface.top)
    detail = {'scale': float(surface.scale), 'pieces': counts}
    return np.vstack(points), np.vstack(triangles), np.vstack(skin), extended, detail
