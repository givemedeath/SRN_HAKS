"""A code-built melee weapon as the game's own files: three part models with their shadows, one picture, three icons.

`model` takes the triangles of a finished weapon (metres, native axes: length along +y, the picture's up along +z) and the
name of the shape each belongs to. The game shows a melee weapon as three parts: b (pommel and grip), m (guard) and
t (blade). They are cut where the shapes meet, so every part is made of whole closed shapes.

The visible mesh casts no shadow. A second one, never drawn, does: convex pieces along each shape, closed and with few
faces, because the game builds a shadow volume from every edge of it, each frame.
"""
import numpy as np
from PIL import Image
from scipy.spatial import ConvexHull, QhullError

from .procgun import flat, mesh_node

SLOTS = 'bmt'
FACES = 300                  # a part's shadow; the published swords' have 50 to 170
WAYS = np.array([(np.cos(a), np.sin(a)) for a in np.arange(8) * np.pi / 4])


def clipped(tris, axis, low, high):
    """The points of the triangles' outlines between two planes across `axis`."""
    a, b = np.asarray(tris, float).reshape(-1, 3), np.roll(np.asarray(tris, float), -1, 1).reshape(-1, 3); out = [a[(a[:, axis] >= low) & (a[:, axis] <= high)]]
    for level in (low, high):
        cut = (a[:, axis] - level) * (b[:, axis] - level) < 0; w = ((level - a[cut, axis]) / (b[cut, axis] - a[cut, axis]))[:, None]
        point = a[cut] + w * (b[cut] - a[cut]); point[:, axis] = level; out.append(point)
    return np.concatenate(out)


def spare(points, axis):
    """The points furthest out in eight directions, at both ends of the piece and over the whole of it."""
    side = [i for i in range(3) if i != axis]; low, high = points[:, axis].min(), points[:, axis].max(); keep = set()
    for near in (points[:, axis] <= low + 1e-6, points[:, axis] >= high - 1e-6, np.ones(len(points), bool)):
        rows = np.flatnonzero(near); keep |= {int(rows[(points[rows][:, side] @ way).argmax()]) for way in WAYS}
    return points[sorted(keep)]


def hull(points):
    """The convex solid around the points, outward faces; None when they lie in one plane."""
    try: h = ConvexHull(points)
    except QhullError: return None
    t = points[h.simplices]; turned = np.einsum('ij,ij->i', np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), h.equations[:, :3]) < 0
    t[turned] = t[turned][:, ::-1]
    return t


def shadow(shapes, faces=FACES):
    """Triangles of the closed convex pieces that stand for the shapes' shadow, within `faces`."""
    for count in (8, 6, 5, 4, 3, 2, 1):
        out = []
        for tris in shapes:
            lo, hi = tris.reshape(-1, 3).min(0), tris.reshape(-1, 3).max(0); size = hi - lo; axis = int(size.argmax())
            n = max(1, min(count, round(count * size[axis] / max(max(np.ptp(s.reshape(-1, 3), 0)) for s in shapes)))); cuts = np.linspace(lo[axis], hi[axis], n + 1)
            for a, b in zip(cuts, cuts[1:]):
                points = clipped(tris, axis, a, b)
                if len(points) > 3 and (piece := hull(spare(points, axis))) is not None: out.append(piece)
        out = np.concatenate(out)
        if len(out) <= faces: return out
    raise ValueError(f'The shadow needs {len(out)} faces, more than {faces}: {len(shapes)} shapes in one part')


def split(names, parts):
    """The part (0 b, 1 m, 2 t) of every shape: `parts` is three lists of shape names, and names every shape once."""
    told = [name for part in parts for name in part]; have = set(names)
    if sorted(told) != sorted(have): raise ValueError(f'The parts name {sorted(told)}, the weapon has {sorted(have)}')
    if not all(parts): raise ValueError('A part without a shape: the game would show its loot bag')
    return {name: i for i, part in enumerate(parts) for name in part}


def ascii_model(name, texture, p, n, uv, shapes):
    """One part's ASCII model. `shapes`: the part's triangles by separate shape, for the shadow."""
    dark = shadow(shapes); note = f'newmodel {name}\nsetsupermodel {name} null\nclassification OTHER\nsetanimationscale 1\nbeginmodelgeom {name}\nnode dummy {name}\n  parent NULL\nendnode\n'
    return note + mesh_node(name + 'v', name, p, n, uv, texture) + mesh_node(name + 's', name, dark, flat(dark), np.zeros((len(dark), 3, 2)), 'null', shadow=1, render=0) + f'endmodelgeom {name}\ndonemodel {name}\n'


def pieces(p, shape, solid=()):
    """The separate closed shapes among triangles: those that share corners, never across two names. A name in `solid` is one shape."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    key = np.unique(np.round(p.reshape(-1, 3) / 2e-6).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1, 3); m = len(p); n = key.max() + 1
    graph = coo_matrix((np.ones(3 * m), (np.repeat(np.arange(m), 3), m + key.reshape(-1))), (m + n, m + n)); label = connected_components(graph, False)[1][:m]
    for s in solid: label[shape == s] = -1
    return [p[(label == k) & (shape == s)] for k, s in sorted(set(zip(label.tolist(), shape.tolist())))]


def seen(p, uv, picture, scale, size, at, over=6):
    """A straight side view from -x (+z to the right, +y up; from +x it would be mirrored) of triangles as an RGBA picture, drawn `over` times finer, then reduced."""
    W, H = size[0] * over, size[1] * over; colour = np.zeros((H, W, 3)); depth = np.full((H, W), -np.inf); tex = np.asarray(picture.convert('RGB'), float) / 255; th, tw = tex.shape[:2]
    q = np.stack(((p[..., 2] * scale + at[0]) * over, (at[1] - p[..., 1] * scale) * over), -1)
    for t, x, u in zip(q, -p[..., 0], uv):
        x0, y0 = np.maximum(np.floor(t.min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(t.max(0)).astype(int) + 1, (W, H)); area = np.linalg.det(np.array([t[1] - t[0], t[2] - t[0]]))
        if x1 <= x0 or y1 <= y0 or abs(area) < 1e-9: continue
        gy, gx = np.mgrid[y0:y1, x0:x1] + .5; b = ((gx - t[0, 0]) * (t[2, 1] - t[0, 1]) - (gy - t[0, 1]) * (t[2, 0] - t[0, 0])) / area; c = ((gy - t[0, 1]) * (t[1, 0] - t[0, 0]) - (gx - t[0, 0]) * (t[1, 1] - t[0, 1])) / area
        z = x[0] + b * (x[1] - x[0]) + c * (x[2] - x[0]); hit = (b >= 0) & (c >= 0) & (b + c <= 1) & (z > depth[y0:y1, x0:x1])
        if not hit.any(): continue
        s = u[0] + b[hit][:, None] * (u[1] - u[0]) + c[hit][:, None] * (u[2] - u[0]); depth[y0:y1, x0:x1][hit] = z[hit]
        colour[y0:y1, x0:x1][hit] = tex[np.clip(((1 - s[:, 1]) * th).astype(int), 0, th - 1), np.clip((s[:, 0] * tw).astype(int), 0, tw - 1)]
    a = np.isfinite(depth).astype(float); shrink = lambda v: v.reshape(size[1], over, size[0], over, -1).mean((1, 3)); alpha = shrink(a[..., None]); rgb = shrink(colour * a[..., None]) / np.maximum(alpha, 1e-6)
    return Image.fromarray((np.concatenate((np.minimum(rgb * 1.25, 1), alpha), -1) * 255).round().astype(np.uint8), 'RGBA')


def placed(p, old):
    """(scale, (x, y)) that puts the whole weapon where the published icon's was: same height, middle of the canvas."""
    canvas = Image.new('RGBA', old[0].size)
    for icon in old: canvas.alpha_composite(icon.convert('RGBA'))
    _, top, _, bottom = canvas.getchannel('A').getbbox(); lo, hi = p.reshape(-1, 3).min(0), p.reshape(-1, 3).max(0)
    scale = min((bottom - top) / (hi[1] - lo[1]), (canvas.width - 2) / (hi[2] - lo[2])); return scale, (canvas.width / 2 - (lo[2] + hi[2]) / 2 * scale, (top + bottom) / 2 + (lo[1] + hi[1]) / 2 * scale)


def model(out, prefix, number, texture, mesh, picture, parts, icons, solid=()):
    """The weapon's ASCII models in OUT/ascii, its picture and icons in OUT/resources. `mesh`: p, n, uv (triangles by corner)
    and `shape`, a name for every triangle; `icons`: the published icons of the three parts, for their canvas and place;
    `solid`: the shapes of many small pieces that cast one block's shadow."""
    p, n, uv, shape = (np.asarray(mesh[k]) for k in ('p', 'n', 'uv', 'shape')); part = split(shape.tolist(), parts); slot = np.array([part[s] for s in shape.tolist()])
    for name in ('ascii', 'resources'): (out / name).mkdir(parents=True, exist_ok=True)
    upright = np.stack((p[..., 0], p[..., 2], -p[..., 1]), -1) if np.ptp(p[..., 2]) > np.ptp(p[..., 1]) else p      # a katar's blade lies along z
    scale, at = placed(upright, icons); told = {}
    for i, letter in enumerate(SLOTS):
        own = slot == i; name = f'{prefix}_{letter}_{number}'; assert len(name) < 17
        text = ascii_model(name, texture, p[own], n[own], uv[own], pieces(p[own], shape[own], solid)); (out / 'ascii' / f'{name}.mdl').write_text(text, encoding='ascii', newline='\n')
        seen(upright[own], uv[own], picture, scale, icons[i].size, at).save(out / 'resources' / f'i{name}.tga'); told[name] = int(own.sum())
    picture.convert('RGB').save(out / 'resources' / f'{texture}.tga')
    return told
