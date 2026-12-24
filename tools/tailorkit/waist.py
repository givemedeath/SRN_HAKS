"""How much of the trousers comes out over a dress belt, and of the shirt through it, when the wearer moves.

A tucked shirt is one rigid part and the trousers another, and the game turns and bends the one against the other in
every animation, standing at ease included. Read with the wearer standing straight, a shirt that ended at its belt
hid all of the trousers' run into it and passed; in the client a dark strip of them stood over the belt on all five
Large women (2026-12-22). So the shirt is moved here as the animations move it, and what then shows is read.
"""
import numpy as np

from tools.armorkit.registry import require

LEAN = 12.0  # degrees the chest leans against the hips, in each of `WAYS` directions: what standing at ease, talking and walking ask
WAYS = 8
TWIST = 15.0  # degrees it turns to either side
DOWN = 7.0  # degrees the camera looks down
COLUMNS = 90  # directions round the waist, each read in `ROW` metres of height
ROW = 0.004
REACH = (0.15, 0.30)  # metres under and over the belt's top edge that are read
SPACING = 0.002  # metres between the points a surface is read at
THROUGH = 0.0005  # metres a surface stands out past another before it is taken to have come through it
LIMIT = 0.004  # metres of trousers over the belt, on the average all round, at the most
POKED = 0.002  # and of the shirt's hidden end through the belt: the tail that hung out at the women's hips read 2.7 to 12 mm (client, 2026-12-22)

UNDER = 0.002  # metres the shirt's cloth may end under the belt's top edge: a fold of it hung 15 mm in front of the belt (client, 2026-12-22)
OPEN = (0.012, 0.12)  # metres over the waist's joint the cloth is read for faces that look inward
ROUND, DOWNS = 36, (0.0, 10.0, 25.0)  # directions round the wearer, and degrees down, the shirt is read from for faces seen from behind
UNDRAWN = 0.00005  # square metres of them in one view: the hole seen in the client read 0.0004, a whole shirt's armhole slivers up to 0.00002
INSIDE = np.array([[4, 1, 1], [1, 4, 1], [1, 1, 4], [1, 3, 3], [3, 1, 3], [3, 3, 1], [2, 2, 2]]) / np.array([[6], [6], [6], [7], [7], [7], [6]])  # points of a face that are read
OVERTURNED = 0.00015  # square metres of them: the Large Troll male's shirt read 0.0007 before its creases were laid open, creases that did not show under 0.0001

EASE = (7.0, 9.0)  # degrees forward the chest leans, and turns, standing at ease (the males' `pause1`)
CLEAR = 0.003  # metres behind its buckle's face a Fit wearer's shirt stays, standing straight
COVERED = {'straight': 0.02, 'at ease': 0.40}  # share of the buckle the shirt may stand before, `CLEAR` counted standing straight. At ease the
# Human male's read 0.33 and the Troll's 0.73 to 0.80 with the buckle torn through the shirt (client, 2026-12-24), a Troll's own belly up to 0.35


def moves():
    """The rotations the chest is read in, by name."""
    out = {'straight': np.eye(3)}
    for k in range(WAYS):
        turn, angle = 2 * np.pi * k / WAYS, np.radians(LEAN)
        out[f'lean {round(np.degrees(turn))}'] = _about(np.array([np.cos(turn), np.sin(turn), 0.0]), angle)
    for side, name in ((1, 'left'), (-1, 'right')):
        out[f'turn {name}'] = _about(np.array([0.0, 0.0, 1.0]), side * np.radians(TWIST))
    return out


def _about(axis, angle):
    x, y, z = axis
    cross = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(angle) * cross + (1 - np.cos(angle)) * cross @ cross


def _points(vertices, faces, seed=1):
    """(points, normals) about `SPACING` apart over the faces."""
    corners = np.asarray(vertices, float)[np.asarray(faces, int)]
    normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    double = np.linalg.norm(normal, axis=1)
    corners, normal, double = corners[double > 1e-10], normal[double > 1e-10], double[double > 1e-10]
    face = np.repeat(np.arange(len(corners)), np.maximum(np.ceil(double / SPACING ** 2).astype(int), 3))
    a, b = np.random.default_rng(seed).random((2, len(face)))
    a = np.sqrt(a)
    weight = np.stack([1 - a, a * (1 - b), a * b], axis=1)
    return np.einsum('ij,ijk->ik', weight, corners[face]), (normal / double[:, None])[face]


def _seen(points, normals, centre, belt_top, edge=None):
    """Per direction and height over the belt's top edge, as the camera looks down at it, how far out the outermost of
    the surface facing it stands; -inf for none. `edge`: how far out the belt itself stands per direction."""
    rows = int(round(sum(REACH) / ROW))
    out = np.full((COLUMNS, rows), -np.inf)
    rel = points - centre
    radius = np.hypot(rel[:, 0], rel[:, 1])
    down = np.radians(DOWN)
    faces_it = (normals[:, 0] * rel[:, 0] + normals[:, 1] * rel[:, 1]) / np.maximum(radius, 1e-6) * np.cos(down) + normals[:, 2] * np.sin(down) > 0
    column = (np.arctan2(rel[:, 0], rel[:, 1]) % (2 * np.pi) / (2 * np.pi) * COLUMNS).astype(int) % COLUMNS
    out_to = np.zeros(COLUMNS) if edge is None else edge
    row = np.floor((points[:, 2] - belt_top + (out_to[column] - radius) * np.tan(down) + REACH[0]) / ROW).astype(int)
    good = faces_it & (row >= 0) & (row < rows)
    np.maximum.at(out, (column[good], row[good]), radius[good])
    return out


def _near(mesh, belt_top):
    v, f = np.asarray(mesh[0], float), np.asarray(mesh[1], int)
    z = v[f][:, :, 2] - belt_top
    return _points(v, f[(z.max(axis=1) > -REACH[0]) & (z.min(axis=1) < REACH[1])])


def _at_rest(trousers, belt, bones, belt_top):
    """What of the hips' own is seen round the belt: (the belt's middle, how far out it stands per direction, the
    trousers' and the belt's `_seen`, which rows lie over the belt's top edge)."""
    centre = np.asarray(bones['belt_g'], float)[:3, 3]
    legs, strap = _near(trousers, belt_top), _near(belt, belt_top)
    require(len(strap[0]) and len(legs[0]), 'No belt or trousers at the belt')
    rel = strap[0] - centre
    column = (np.arctan2(rel[:, 0], rel[:, 1]) % (2 * np.pi) / (2 * np.pi) * COLUMNS).astype(int) % COLUMNS
    edge = np.full(COLUMNS, -np.inf)
    np.maximum.at(edge, column, np.hypot(rel[:, 0], rel[:, 1]))
    edge = np.where(np.isfinite(edge), edge, np.median(edge[np.isfinite(edge)]))
    under, over = (_seen(*one, centre, belt_top, edge) for one in (legs, strap))
    return centre, edge, under, over, np.arange(under.shape[1]) >= int(round(REACH[0] / ROW))


def bared(chest, trousers, belt, bones, belt_top, joint):
    """How many metres of `trousers` show over the top edge of `belt` (each (vertices, faces)), at the height `belt_top`,
    on the average all round, by `moves` of the `chest` about the waist's `joint`."""
    joint = np.asarray(joint, float)
    centre, edge, under, over, above = _at_rest(trousers, belt, bones, belt_top)
    cloth, facing = _near(chest, belt_top)
    require(len(cloth), 'No shirt at the belt')
    out = {}
    for name, turn in moves().items():
        shirt = _seen((cloth - joint) @ turn.T + joint, facing @ turn.T, centre, belt_top, edge)
        out[name] = round(float(((under > shirt) & (under > over) & above).sum(axis=1).mean() * ROW), 5)
    return out


def poked(chest, hidden, trousers, belt, bones, belt_top, joint):
    """How many metres of what the shirt hides behind its belt (`hidden`, flags of the `chest`'s faces) come out through
    the belt or the trousers under the belt's top edge, on the average all round, by `moves` of the chest, as `bared`."""
    joint, hidden = np.asarray(joint, float), np.asarray(hidden, bool)
    centre, edge, under, over, above = _at_rest(trousers, belt, bones, belt_top)
    faces = np.asarray(chest[1], int)
    tail, cloth = _near((chest[0], faces[hidden]), belt_top), _near((chest[0], faces[~hidden]), belt_top)
    before = np.maximum(under, over)
    out = {}
    for name, turn in moves().items():
        came, shirt = (_seen((points - joint) @ turn.T + joint, facing @ turn.T, centre, belt_top, edge) for points, facing in (tail, cloth))
        out[name] = round(float(((came > before + THROUGH) & (came > shirt) & np.isfinite(before) & ~above).sum(axis=1).mean() * ROW), 5)
    return out


def overturned(vertices, faces, cloth, centre, joint):
    """(which of the `cloth`'s faces, flags, look inward in `OPEN` over the waist's `joint`, every face's area). The game
    draws no face from behind: what is under the shirt shows through one."""
    corners = np.asarray(vertices, float)[np.asarray(faces, int)]
    normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    area = np.linalg.norm(normal, axis=1) / 2
    middle = corners.mean(axis=1)
    out = (middle - np.asarray(centre, float))[:, :2]
    over = middle[:, 2] - float(np.asarray(joint, float)[2])
    return np.asarray(cloth, bool) & (over > OPEN[0]) & (over < OPEN[1]) & (area > 1e-9) & ((normal[:, :2] * out).sum(axis=1) < 0), area


def undrawn(vertices, faces, cloth, centre, joint):
    """Per face, the square metres of it that some view of `ROUND` by `DOWNS` sees from behind with nothing drawn in front,
    and the most all of the `cloth` shows so in one view, in `OPEN` over the waist's `joint`. A surface that does not pass
    through itself and has no hole never does; else a slit shows, though no face need look inward (`overturned`): the dark
    spot on the Large Troll male's back was a hole torn along a texture seam, and `overturned` missed it (2026-12-23)."""
    corners = np.asarray(vertices, float)[np.asarray(faces, int)]
    normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    middle = corners.mean(axis=1)
    out = (middle - np.asarray(centre, float))[:, :2]
    out /= np.maximum(np.linalg.norm(out, axis=1), 1e-9)[:, None]
    over = middle[:, 2] - float(np.asarray(joint, float)[2])
    mine = np.asarray(cloth, bool) & (over > OPEN[0]) & (over < OPEN[1])
    near = (over > OPEN[0] - 0.05) & (over < OPEN[1] + 0.1)
    per, most = np.zeros(len(corners)), 0.0
    for turn in 2 * np.pi * np.arange(ROUND) / ROUND:
        across, ahead = np.array([np.cos(turn), -np.sin(turn), 0.0]), np.array([np.sin(turn), np.cos(turn), 0.0])
        side = out @ ahead[:2] > 0.2
        for down in np.radians(DOWNS):
            view = np.cos(down) * ahead + [0.0, 0.0, np.sin(down)]
            axes = np.stack([across, np.cross(view, across), view], axis=1)
            behind = np.flatnonzero(mine & side & (normal @ view < 0))
            if not len(behind):
                continue
            drawn = corners[near & side & (normal @ view > 0)] @ axes
            shows = (1 - _covered(np.einsum('ij,njk->nik', INSIDE, corners[behind]) @ axes, drawn).mean(axis=1)) * -(normal[behind] @ view) / 2
            per[behind] = np.maximum(per[behind], shows)
            most = max(most, float(shows.sum()))
    return per, most


def _covered(points, drawn, clear=0.0002):
    """Which `points` (faces x points of each) have one of the `drawn` triangles before them, both as (across, up, toward
    the camera)."""
    out = np.zeros(points.shape[:2], bool)
    low, high = drawn.min(axis=1), drawn.max(axis=1)
    least, most = points.min(axis=1)[:, None], points.max(axis=1)[:, None]
    face, by = np.nonzero(((low[None, :, :2] <= most[..., :2]) & (high[None, :, :2] >= least[..., :2])).all(axis=2) & (high[None, :, 2] > least[..., 2]))
    a, b, c = drawn[by].transpose(1, 0, 2)
    double = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    good = np.abs(double) > 1e-12
    face, a, b, c, double = face[good], a[good], b[good], c[good], double[good]
    for k in range(points.shape[1]):
        x, y, z = points[face, k].T
        q = ((b[:, 0] - x) * (c[:, 1] - y) - (b[:, 1] - y) * (c[:, 0] - x)) / double
        r = ((c[:, 0] - x) * (a[:, 1] - y) - (c[:, 1] - y) * (a[:, 0] - x)) / double
        s = 1 - q - r
        out[face[(q >= 0) & (r >= 0) & (s >= 0) & (q * a[:, 2] + r * b[:, 2] + s * c[:, 2] > z + clear)], k] = True
    return out


def edge(chest, cloth, bones, belt_top, joint):
    """{'under': metres the `cloth` (flags of the `chest`'s faces) hangs under the belt's top edge at the most, 'overturned':
    square metres of it over the belt that look inward, 'undrawn': square metres seen from behind in one view at the most}."""
    vertices, faces, cloth = np.asarray(chest[0], float), np.asarray(chest[1], int), np.asarray(cloth, bool)
    centre = np.asarray(bones['belt_g'], float)[:3, 3]
    height = vertices[np.unique(faces[cloth])][:, 2]
    turned, area = overturned(vertices, faces, cloth, centre, joint)
    return {'under': round(max(float(belt_top - height.min()), 0.0), 5), 'overturned': round(float(area[turned].sum()), 7),
            'undrawn': round(undrawn(vertices, faces, cloth, centre, joint)[1], 7)}


def buckled(chest, buckle, joint):
    """The share of a dress belt's `buckle` (its frame, corner and size, `utility.made`'s mark) that has the `chest`
    ((vertices, faces)) before it, seen straight from the front: standing straight, what comes nearer than `CLEAR` behind its face, and leaning and turned at
    ease (`EASE`) about the waist's `joint`."""
    frame, corner, size = buckle
    axes = np.stack([frame['right'], -np.asarray(frame['up'], float), frame['out']], axis=1)
    across, down = (np.linspace(0.04, 0.96, n) * length for n, length in ((12, size[0]), (10, size[1])))
    points = np.stack(np.meshgrid(across, down), axis=-1).reshape(1, -1, 2)
    points = np.concatenate([points, np.full((1, points.shape[1], 1), size[2])], axis=2)  # on its front face: the corner is its back's
    vertices, joint = np.asarray(chest[0], float), np.asarray(joint, float)
    corners = vertices[np.asarray(chest[1], int)]
    out = {}
    ease = _about(np.array([0.0, 0.0, 1.0]), np.radians(EASE[1])) @ _about(np.array([-1.0, 0.0, 0.0]), np.radians(EASE[0]))
    for name, turn, back in (('straight', np.eye(3), CLEAR), ('at ease', ease, 0.0)):
        drawn = ((corners - joint) @ turn.T + joint - np.asarray(corner, float)) @ axes
        out[name] = round(float(_covered(points - [0.0, 0.0, back], drawn).mean()), 3)
    return out


def covered(shares):
    """Why an outfit's `buckled` does not pass."""
    return [f'{share:.0%} of the buckle is behind the shirt {"standing straight" if name == "straight" else "leaning at ease"}, over {COVERED[name]:.0%}'
            for name, share in shares.items() if share > COVERED[name]]


def failures(bare, poke=None, line=None):
    """Why an outfit's `bared`, and `poked` and `edge` if read, do not pass."""
    out = []
    for measured, limit, what in ((bare, LIMIT, 'of the trousers show over the belt'), (poke or {}, POKED, "of the shirt's hidden end come out through the belt")):
        if measured and max(measured.values()) > limit:
            worst = max(measured, key=measured.get)
            out.append(f'{measured[worst] * 1000:.1f} mm {what} with the chest at "{worst}", over {limit * 1000:.0f}')
    if line and line['under'] > UNDER:
        out.append(f"the shirt hangs {line['under'] * 1000:.1f} mm under the belt's top edge, over {UNDER * 1000:.0f}")
    if line and line['overturned'] > OVERTURNED:
        out.append(f"{line['overturned'] * 1e6:.0f} mm2 of the shirt over the belt look inward and are not drawn, over {OVERTURNED * 1e6:.0f}")
    if line and line['undrawn'] > UNDRAWN:
        out.append(f"{line['undrawn'] * 1e6:.0f} mm2 of the shirt over the belt are seen from behind, where it is not drawn, over {UNDRAWN * 1e6:.0f}")
    return out
