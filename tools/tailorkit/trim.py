"""Surface sections and closed trim on a fitted jacket. Distances are in metres."""
import numpy as np

from tools.armorkit import robe
from tools.armorkit.registry import require
from .tailor import _unit


class Front:
    """Walk horizontal sections of the outer shell from the centre or actual opening, carrying skin weights."""

    def __init__(self, vertices, faces, matrix, marks):
        self.v, self.matrix = vertices, matrix
        self.torso, self.edge = marks['torso'], marks['edge']
        outer = (marks['arm'] < 0.5) & ~marks['hidden'] & ~marks['lining']
        self.faces = faces[outer[faces].all(axis=1)]
        self.open = marks['open']
        if self.open:
            levels = vertices[outer & (self.edge == 0), 2]
            # How far each rim runs: fitted over an outfit that is not the same on both sides, one can stop short of
            # the other (the Dwarf man's left rim 9 mm under his right at the collar, 2026-12-29).
            rim = np.flatnonzero(outer & (self.edge == 0))
            self.rims = {side: (levels.min(), levels.max()) for side in (-1, 1)}
            for side in (-1, 1):
                own = vertices[rim[side * (vertices[rim, 0] - self.torso[0]) > 0], 2]
                if len(own):
                    self.rims[side] = (own.min(), own.max())
        else:
            # Where the zipped coat crosses the centre plane, in front of the torso.
            x = vertices[:, 0] - self.torso[0]
            ends = np.roll(self.faces, -1, axis=1)
            crosses = (x[self.faces] <= 0) != (x[ends] <= 0)
            i, j = self.faces[crosses], ends[crosses]
            fraction = -x[i] / (x[j] - x[i])
            hit = vertices[i] + fraction[:, None] * (vertices[j] - vertices[i])
            levels = hit[hit[:, 1] > self.torso[1], 2]
        require(len(levels), 'No jacket front to attach trim to')
        self.bottom, self.top = levels.min(), levels.max()
        self.scale = (self.top - self.torso[2]) / 0.49

    def row(self, side, z, distances, *, projected=False):
        """Sample outwards along an open front, or at fixed x offsets for projected rows and closed coats."""
        # Each intersected triangle has two crossing edges. Use vertex indices for connectivity
        # so a sleeve, back or lining close in space cannot become part of the section.
        below = self.v[:, 2] < z
        mask = below[self.faces]
        cut = self.faces[mask.any(axis=1) & ~mask.all(axis=1)]
        require(len(cut), f'No jacket section at {z:.4f} m')
        edges = np.stack((cut, np.roll(cut, -1, axis=1)), axis=-1)
        crossed = edges[below[edges[:, :, 0]] != below[edges[:, :, 1]]]
        keys, inverse = np.unique(np.sort(crossed, axis=1), axis=0, return_inverse=True)
        i, j = keys.T
        part = ((z - self.v[i, 2]) / (self.v[j, 2] - self.v[i, 2]))[:, None]
        xyz = self.v[i] + part * (self.v[j] - self.v[i])
        weights = self.matrix[i] + part * (self.matrix[j] - self.matrix[i])
        if not self.open or projected:
            # The closed hem can fold back across the centre plane. At each requested x,
            # take the frontmost segment, never a return along the underside of the hem.
            a, b = inverse.reshape(-1, 2).T
            x = xyz[:, 0] - self.torso[0]
            span = x[b] - x[a]
            offset = side * np.asarray(distances)[:, None] - x[a]
            t = np.divide(offset, span, out=np.full_like(offset, -1.), where=span != 0)
            y = np.where((t >= 0) & (t <= 1), xyz[a, 1] + t * (xyz[b, 1] - xyz[a, 1]), -np.inf)
            require((y.max(axis=1) > self.torso[1]).all(), f'No jacket front at {z:.4f} m')
            pick = y.argmax(axis=1)
            share = t[np.arange(len(pick)), pick, None]
            return tuple(field[a[pick]] + share * (field[b[pick]] - field[a[pick]]) for field in (xyz, weights))
        graph = {}
        for a, b in inverse.reshape(-1, 2):
            graph.setdefault(a, []).append(b)
            graph.setdefault(b, []).append(a)
        ends = [k for k in graph if len(graph[k]) == 1 and side * (xyz[k, 0] - self.torso[0]) > 0]
        rim = [k for k in ends if (self.edge[keys[k]] == 0).all()]
        if not rim:
            # At its foot the rim turns into the hem: the section can leave through the corner, across an edge with
            # one end on the rim and the other a millimetre along the hem (the Dwarf man, 2026-12-29).
            rim = [k for k in ends if (self.edge[keys[k]] == 0).any()]
        require(rim, f'No open jacket rim on side {side} at {z:.4f} m')
        path = [max(rim, key=lambda k: xyz[k, 1])]
        while True:
            more = [k for k in graph[path[-1]] if k not in path]
            if not more:
                break
            path.append(more[0])
        lengths = np.r_[0., np.cumsum(np.linalg.norm(np.diff(xyz[path], axis=0), axis=1))]
        require(lengths[-1] >= max(distances), f'Jacket panel too narrow on side {side} at {z:.4f} m')
        def sample(values):
            return np.column_stack([np.interp(distances, lengths, field) for field in values[path].T])
        return sample(xyz), sample(weights)


def panel(rows, lift, *, forward=False):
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
    if forward:  # Steep crests can reverse adjacent rows when offset along their normals.
        normals = np.array([0., 1., 0.])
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


def attach(vertices, faces, matrix, marks, surface, additions):
    """Append the cut pieces without refitting or rebinding any of the original robe."""
    points, triangles, skin = [vertices], [faces], [matrix]
    kinds, borders = [np.zeros(len(vertices))], [np.zeros(len(vertices))]
    counts = {}
    offset = len(vertices)
    for name, kind, (v, f, weights, border) in additions:
        points.append(v)
        triangles.append(f + offset)
        skin.append(robe.limited(weights))
        kinds.append(np.full(len(v), kind))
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
