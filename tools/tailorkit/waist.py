"""How much of the trousers comes out over a dress belt when the wearer moves.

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
LIMIT = 0.004  # metres of trousers over the belt, on the average all round, at the most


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


def bared(chest, trousers, belt, bones, belt_top, joint):
    """How many metres of `trousers` show over the top edge of `belt` (each (vertices, faces)), at the height `belt_top`,
    on the average all round, by `moves` of the `chest` about the waist's `joint`."""
    centre, joint = np.asarray(bones['belt_g'], float)[:3, 3], np.asarray(joint, float)

    def near(mesh):
        v, f = np.asarray(mesh[0], float), np.asarray(mesh[1], int)
        z = v[f][:, :, 2] - belt_top
        return _points(v, f[(z.max(axis=1) > -REACH[0]) & (z.min(axis=1) < REACH[1])])
    legs, strap, (cloth, facing) = near(trousers), near(belt), near(chest)
    require(len(strap[0]) and len(legs[0]) and len(cloth), 'No belt, trousers or shirt at the belt')
    rel = strap[0] - centre
    column = (np.arctan2(rel[:, 0], rel[:, 1]) % (2 * np.pi) / (2 * np.pi) * COLUMNS).astype(int) % COLUMNS
    edge = np.full(COLUMNS, -np.inf)
    np.maximum.at(edge, column, np.hypot(rel[:, 0], rel[:, 1]))
    edge = np.where(np.isfinite(edge), edge, np.median(edge[np.isfinite(edge)]))
    under, over = (_seen(*one, centre, belt_top, edge) for one in (legs, strap))
    above = np.arange(under.shape[1]) >= int(round(REACH[0] / ROW))
    out = {}
    for name, turn in moves().items():
        shirt = _seen((cloth - joint) @ turn.T + joint, facing @ turn.T, centre, belt_top, edge)
        out[name] = round(float(((under > shirt) & (under > over) & above).sum(axis=1).mean() * ROW), 5)
    return out


def failures(measured, limit=LIMIT):
    """Why an outfit's `bared` does not pass."""
    worst = max(measured, key=measured.get)
    return [f'{measured[worst] * 1000:.1f} mm of the trousers show over the belt with the chest at "{worst}", over {limit * 1000:.0f}'] if measured[worst] > limit else []
