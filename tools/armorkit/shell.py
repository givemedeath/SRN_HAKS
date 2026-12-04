"""A generated jacket's outer wall alone, its small holes closed, and a lining made from it.

A generated jacket is exported as two walls a cell apart, its shell and its lining, turning into each other at
every hem, cuff and seam. Skinned, the two were weighted apart: with the arms raised the lining came out through
the shell at the armpits, the shoulders and along the sleeves (robe-f65, 2026-12-02), and no weighting of the
shoulders mended it. Kept alone, the shell is weighted as one sheet; the lining is a copy of it, wound inward
and set `GAP` inside it, following the very same weights, so the two move together and never cross. Raising the
arms, the faces turned over fell from 189 to 75 and the shirt showing through from 898 pixels to 135 (robe-f68).

Which wall is the shell is told by the way its faces turn: away from the body's lines (the torso's upright line
through the jacket's middle, each sleeve's own line) on the shell, toward them on the lining. That score is
spread over each wall (not across a fold-over, where neighbours turn more than `FOLD` apart) before it decides,
and pieces of either smaller than `ISLAND` go with what is round them: alone, each face's own turn left the
shell speckled with thousands of holes where the generated surface wrinkles."""
import numpy as np
import scipy.sparse
import scipy.sparse.csgraph

FOLD = -0.7  # cosine between neighbouring faces' normals below which the score does not spread: a fold-over
SPREAD = 10  # times the score is spread, each half toward the mean of its neighbours on the wall
ISLAND = 0.012  # square metres: a piece of shell or lining smaller than this goes with the wall round it; the
# armpits' creases left pieces of shell turned toward the sleeves on the lining's side (2026-12-02)
HOLE = 0.12  # metres round: a hole in the shell up to this is closed, a fan from its middle
GAP = 0.004  # metres the lining lies inside the shell
SPANNED = 0.8  # metres round: a hole up to this that the generated surface runs across is closed too (`filled`)
SPAN = 0.015  # metres from the generated surface a point of a hole's fan may lie and be on it
SPAN_SHARE = 0.9  # the share of the fan's points on the surface for the surface to run across the hole


def spanning(vertices, faces, samples=200000, rng=None):
    """points -> (on, nearest): whether each point lies within `SPAN` of the surface (`vertices`, `faces`), sampled
    at `samples` points, and the nearest of those."""
    import scipy.spatial
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    rng = np.random.default_rng(0) if rng is None else rng
    _, area = _normals(vertices, faces)
    pick = rng.choice(len(faces), samples, p=area / area.sum())
    u, v = rng.random((2, samples))
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    corners = vertices[faces[pick]]
    points = corners[:, 0] + u[:, None] * (corners[:, 1] - corners[:, 0]) + v[:, None] * (corners[:, 2] - corners[:, 0])
    tree = scipy.spatial.cKDTree(points)

    def spanned(query):
        distance, nearest = tree.query(np.asarray(query, float))
        return distance < SPAN, points[nearest]
    return spanned


def _normals(vertices, faces):
    cross = np.cross(vertices[faces[:, 1]] - vertices[faces[:, 0]], vertices[faces[:, 2]] - vertices[faces[:, 0]])
    area = np.linalg.norm(cross, axis=1) / 2
    return cross / np.maximum(2 * area, 1e-30)[:, None], area


def vertex_normals(vertices, faces):
    """Per vertex, the area-weighted mean of its faces' normals, of unit length."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    cross = np.cross(vertices[faces[:, 1]] - vertices[faces[:, 0]], vertices[faces[:, 2]] - vertices[faces[:, 0]])
    out = np.zeros_like(vertices)
    for corner in range(3):
        np.add.at(out, faces[:, corner], cross)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)


def ways_out(points, lines, middle, part, sleeve, high):
    """Per point, the way out from the body: level from the torso's upright line (through `middle` across and the
    points' median depth, from the hem to the lower armpit, beyond which it runs toward the shoulders), or from its
    sleeve's line for a point on a sleeve (`part` is `sleeve[side]`), and for one above the armpits (`high`) that
    lies nearer its side's sleeve line than the torso's."""
    points = np.asarray(points, float)
    depth = float(np.median(points[:, 1]))
    top = min(lines[side]['armpit'] for side in 'lr')
    axis = np.stack([np.full(len(points), middle), np.full(len(points), depth), np.clip(points[:, 2], points[:, 2].min(), top)], axis=1)
    out = points - axis
    for side in 'lr':
        start, along = np.asarray(lines[side]['point'], float), np.asarray(lines[side]['axis'], float)
        reach = (points - start) @ along
        radial = points - (start + reach[:, None] * along)
        near = ((part == high) & (reach > 0) & (np.linalg.norm(radial, axis=1) < np.linalg.norm(out, axis=1))
                & (np.sign(points[:, 0] - middle) == np.sign(start[0] - middle)))
        mine = (part == sleeve[side]) | near
        out[mine] = radial[mine]
    return out


def _face_pairs(faces):
    """(a, b): the faces either side of each edge two faces share."""
    ends = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    owner = np.tile(np.arange(len(faces)), 3)
    key = np.sort(ends, axis=1)
    order = np.lexsort(key.T[::-1])
    key, owner = key[order], owner[order]
    same = (key[1:] == key[:-1]).all(axis=1)
    return owner[:-1][same], owner[1:][same]


def outer_wall(vertices, faces, ways):
    """Per face, whether it is on the shell: its turn toward `ways` (per face, the way out), spread over its wall,
    is outward, small pieces gone with what is round them."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    normal, area = _normals(vertices, faces)
    a, b = _face_pairs(faces)
    join = (normal[a] * normal[b]).sum(axis=1) > FOLD
    graph = scipy.sparse.coo_matrix((np.ones(2 * join.sum()), (np.r_[a[join], b[join]], np.r_[b[join], a[join]])),
                                    shape=(len(faces),) * 2).tocsr()
    ways = np.asarray(ways, float)
    score = (normal * ways / np.maximum(np.linalg.norm(ways, axis=1, keepdims=True), 1e-12)).sum(axis=1)
    count = np.maximum(np.asarray(graph.sum(axis=1)).ravel(), 1)
    for _ in range(SPREAD):
        score = 0.5 * score + 0.5 * (graph @ score) / count
    keep = score > 0
    for _ in range(3):
        for side in (True, False):
            mine = (keep[a] == side) & (keep[b] == side)
            pieces = scipy.sparse.coo_matrix((np.ones(mine.sum()), (a[mine], b[mine])), shape=(len(faces),) * 2)
            label = scipy.sparse.csgraph.connected_components(pieces, directed=False)[1]
            size = np.bincount(label, weights=area * (keep == side))
            keep[(keep == side) & (size[label] < ISLAND)] = not side
    return keep


def filled(vertices, faces, most=HOLE, spanned=None, widest=SPANNED):
    """(vertices, faces, count): each hole whose rim runs once round, `most` long at most, closed by a fan of faces
    from a new vertex at its middle, wound as the faces round it. With `spanned` (points -> (on, nearest): whether
    each point lies on the generated surface, and the nearest point of it), so too a hole up to `widest` round that
    the surface runs across (`SPAN_SHARE` of the fan's points on it), its middle set on the surface: the shell
    missed the street jacket's back either side of the spine, two holes 35 cm round that showed the shirt, wider
    than its cuffs (robe-f83). A cuff, the neck or a hem has no surface across it."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    ends = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    _, inverse, uses = np.unique(np.sort(ends, axis=1), axis=0, return_inverse=True, return_counts=True)
    after, forked = {}, set()
    for start, end in ends[uses[inverse.ravel()] == 1].tolist():
        if start in after:
            forked.add(start)
        after[start] = end
    seen, added, fans, count = set(), [], [], 0
    for start in list(after):
        if start in seen or start in forked:
            continue
        loop, at = [], start
        while at not in seen and at in after and at not in forked:
            seen.add(at)
            loop.append(at)
            at = after[at]
        if at != start or len(loop) < 3:
            continue
        ring = vertices[loop]
        round_ = np.linalg.norm(ring - np.roll(ring, -1, axis=0), axis=1).sum()
        middle = ring.mean(axis=0)
        if round_ > most:
            if spanned is None or round_ > widest:
                continue
            fan = np.concatenate([middle[None], middle + (ring - middle) * 0.5, (ring + np.roll(ring, -1, axis=0)) / 2 * 0.25 + middle * 0.75])
            on, _ = spanned(fan)
            if np.mean(on) < SPAN_SHARE:
                continue
            middle = spanned(middle[None])[1][0]
        centre = len(vertices) + len(added)
        added.append(middle)
        fans += [[loop[(k + 1) % len(loop)], loop[k], centre] for k in range(len(loop))]
        count += 1
    return (np.concatenate([vertices, np.array(added).reshape(-1, 3)]),
            np.concatenate([faces, np.array(fans, int).reshape(-1, 3)]), count)


def lined(vertices, faces, gap=GAP):
    """(vertices, faces): the shell and its lining, a copy of it `gap` inside along its vertex normals, wound
    inward; lining vertex `i + len(vertices)` is shell vertex `i`'s copy and follows its weights."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    inside = vertices - gap * vertex_normals(vertices, faces)
    return np.concatenate([vertices, inside]), np.concatenate([faces, faces[:, ::-1] + len(vertices)])


def moved_lines(lines, middle, scale, shift):
    """`sleeves`'s answer for a surface `scale`d and `shift`ed whole (as `place` sets a jacket on a body); `scale`
    is one number or one per axis (x, y, z), as `place` scales girth and length apart. A line's axis stays a unit."""
    shift, scale = np.asarray(shift, float), np.broadcast_to(np.asarray(scale, float), (3,))
    out = {}
    for side, line in lines.items():
        rings = [(scale[2] * z + shift[2], scale[:2] * np.asarray(sleeve) + shift[:2],
                  scale[:2] * np.asarray(others) + shift[:2] if len(others) else np.asarray(others), scale[0] * centre + shift[0])
                 for z, sleeve, others, centre in line['rings']]
        axis = scale * np.asarray(line['axis'], float)
        out[side] = {**line, 'point': scale * np.asarray(line['point'], float) + shift, 'cuff': scale * np.asarray(line['cuff'], float) + shift,
                     'axis': axis / np.linalg.norm(axis), 'armpit': scale[2] * line['armpit'] + shift[2], 'rings': rings}
    return out, scale[0] * middle + shift[0]
