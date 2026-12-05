"""A published chest moved sideways onto the body's midline, held where it meets the other parts.

The Human female's Facility Security chest (6020) sat 2 to 3 cm toward her left on all ten female bodies: the bake
put the torso's joints on the median x of every vertex of the generated outfit (`repose.landmarks`' `middle`), and
that export's torso lies 1.5% of its height to one side of that median, so the whole vest stood off the midline,
loose on one side and close on the other, and the print laid on the midline sat off the vest's middle (user,
2026-12-04: correct the garment, not the print).

The chest moves along x (`Shift`): its front by a line in height through the mirror centres (`centre`) of the
vest's front half bands (`CORE`), fitted until they lie on the torso bone, its back likewise, the two blended across
the sides (`SIDES`): the vest was drawn with its front and back up to 1 cm apart, and its front 2.6 cm off at the
hem and 1.4 cm at the bust. The move is held at nothing at the waist plane and
round each shoulder joint, where the seam contract's ends are cut and shaped and the pelvis and the upper arms meet
the chest, and grows to all of it over `FADE` and `SHOULDER_FADE`, smoothly (no shelf: AGENTS.md, connector taper
rule). The collar moves with the rest (user: "Slide, collar too"; the neck measure still holds it, `publish.neck`).
The move varies with height, depth and the way to the shoulders, so it shears the surface: each normal and
tangent is turned with it (`Shift.turned`; left as they were, a tenth of pfh0's faces shaded 15 degrees or more off,
2026-12-04). Texture coordinates, faces and everything else stay.

Tried on pfh0 first (2026-12-04, the user chose this one from renders of the four): the whole part moved 2.4 cm put
the left upper arm's end up to 1.9 cm out of the chest at rest (31% of it) and the pelvis's top 1.6 cm; a move found
band by band was thrown by the shirt's opening, drawn off the middle as a placket overlaps, and sheared the upper
chest; a slide round the torso keeping each point's height off the skin kept the outline as lopsided as it was. Held
at the joins, the vest from the waist to mid-chest lies on the midline; the upper chest, pinned to the shoulders'
ends, stays up to 1.5 cm off.
"""
import re

import numpy as np

from . import seams
from .registry import require

MEASURED = (0.25, 0.65)  # shares of the waist-to-neck height the vest's bands are measured over
CORE = (0.30, 0.55)  # and those the move is found from and the gate reads: above, the vest's top edge and the shirt's
# opening read as the vest's middle; below, its hem
STRAY = 0.008  # metres: a core band read this far from the median of its half's is a misreading, set aside
WHOLE = 0.9  # read on the points that take this share of the move at least: by a held shoulder the rest lags behind it
STEP, BAND = 0.05, 0.075  # band centres this far apart, each this far either way, in those shares: bands overlap
FADE = 0.08  # metres over which the move grows from nothing at the waist
SHOULDER_FADE = 0.08  # and round the shoulder joints: at 5 cm the cloth by a shoulder pressed to 0.13 of its width
SIDES = 0.12  # metres across the sides over which the front's move blends into the back's
HELD = 0.005  # metres from those ends inside which nothing moves
SPAN = 0.05  # metres either way a mirror centre is looked for
SAMPLES = 120000  # points spread over the chest to measure it
LEAST = 400  # points a half band needs to be measured
ROUNDS = 3  # rounds of measuring what is left and moving by it
SYMMETRIC = 0.005  # metres: once moved, each half band of `CORE` lies within this of the bone
UNCOVERED = 0.01  # share of the body's chest skin that may come out from under the chest beyond what did before
STRAIN = 0.7  # most change of the move along an edge, per metre of edge: more would fold the surface
GRADIENT = 1e-4  # metres either way the move's change is measured over (`Shift.gradient`)
KEPT = 1e-4  # most a compiled triangle may differ from the published one moved (positions, texture coordinates, normals)


def _smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def centre(points, span=SPAN, rng=None):
    """The x about which `points` are most nearly their own mirror image: the median distance of each point,
    mirrored, to the nearest point, least. NaN for too few points."""
    from scipy.spatial import cKDTree
    points = np.asarray(points, float)
    if len(points) < LEAST:
        return float('nan')
    rng = np.random.default_rng(0) if rng is None else rng
    points = points[rng.choice(len(points), min(len(points), 4000), replace=False)]
    tree = cKDTree(points)
    score = lambda d: float(np.median(tree.query(points * [-1, 1, 1] + [2 * d, 0, 0])[0]))
    coarse = np.linspace(-span, span, 41)
    best = coarse[int(np.argmin([score(d) for d in coarse]))]
    step = coarse[1] - coarse[0]
    fine = np.linspace(best - step, best + step, 21)
    return float(fine[int(np.argmin([score(d) for d in fine]))])


def surface(vertices, faces, count, rng):
    """Points spread evenly over a mesh's surface."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    a, b, c = (vertices[faces[:, i]] for i in range(3))
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    pick = rng.choice(len(faces), count, p=area / area.sum())
    s, t = rng.random(count), rng.random(count)
    over = s + t > 1
    s[over], t[over] = 1 - s[over], 1 - t[over]
    return a[pick] + s[:, None] * (b[pick] - a[pick]) + t[:, None] * (c[pick] - a[pick])


def halves(points, x, waist, neck, middle):
    """{band centre: [front, back]}: mirror centres (metres from `x`, the torso bone's) of the front and back halves
    (y past `middle` or not) of body-space `points` in each band in `MEASURED` of the height from `waist` to `neck`."""
    points = np.asarray(points, float)
    share, front = (points[:, 2] - waist) / (neck - waist), points[:, 1] > middle
    bands = np.round(np.arange(MEASURED[0], MEASURED[1] + 1e-9, STEP), 3)
    return {float(b): [centre(points[half & (np.abs(share - b) <= BAND)]) - x for half in (front, ~front)] for b in bands}


def off_middle(vertices, faces, bones, own):
    """(metres, halves): how far a chest's vest lies off the torso bone, the median of its half bands' mirror
    centres (`halves`), on the body whose rig is `bones` and whose own chest part is `own` (vertices, faces)."""
    bone = np.asarray(bones['torso_g'], float)
    skin = np.asarray(own[0], float)
    found = halves(surface(vertices, faces, SAMPLES, np.random.default_rng(1)), float(bone[0, 3]), float(bone[2, 3]),
                   float(np.asarray(bones['neck_g'], float)[2, 3]), float((skin[:, 1].min() + skin[:, 1].max()) / 2))
    values = np.array([value for pair in found.values() for value in pair])
    values = values[~np.isnan(values)]
    return (float(np.median(values)) if len(values) else float('nan')), found


class Shift:
    """The sideways move of one chest on one body: `Shift(bones, parts, body, tier)` (the rig and the body's parts as
    `measure.body` reads them, the outfit's seam tier) and then `fit(vertices, faces)`; called on body-space points it
    gives them moved."""

    def __init__(self, bones, parts, body, tier, contract=None):
        contract = seams.load_contract() if contract is None else contract
        bone = np.asarray(bones['torso_g'], float)
        self.x = float(bone[0, 3])
        self.waist, self.neck = float(bone[2, 3]), float(np.asarray(bones['neck_g'], float)[2, 3])
        # each shoulder's end lies round its joint no farther out than the seam contract's envelope there
        self.shoulders = [(np.asarray(seams.plane(bones, 'shoulder', side)[0], float), float(max(seams.envelope(contract, 'shoulder', body, tier, side))))
                          for side in 'lr']
        skin = np.asarray(parts['chest'][0], float)
        self.middle = float((skin[:, 1].min() + skin[:, 1].max()) / 2)  # front from back: the middle of the body's chest
        self.amount = np.zeros((2, 2))  # metres moved along x at the front and at the back: at the core's foot, and per share up it
        self.report = {}

    def share(self, z):
        return (np.asarray(z, float) - self.waist) / (self.neck - self.waist)

    def weight(self, points):
        """How much of the move a point takes: nothing at or below `HELD` above the waist plane, nor within a
        shoulder's envelope and `HELD` of its joint (the shoulder's end and its dome), all of it `FADE` farther up
        and `SHOULDER_FADE` farther in, smoothly between. Not the shoulder's plane: the arm's axis lies steep in the bind pose and the plane runs
        down through the torso (held past it, nine tenths of the chest did not move, 2026-12-04)."""
        points = np.asarray(points, float)
        weight = _smooth((points[:, 2] - self.waist - HELD) / FADE)
        for point, radius in self.shoulders:
            weight = weight * _smooth((np.linalg.norm(points - point, axis=1) - radius - HELD) / SHOULDER_FADE)
        return weight

    def moves(self, points):
        """How far each point moves along x: the front's move at the front, the back's at the back, blended across
        `SIDES` about the middle of the body front to back."""
        points = np.asarray(points, float)
        toward = _smooth((points[:, 1] - self.middle + SIDES / 2) / SIDES)  # 0 at the back, 1 at the front
        up = np.clip(self.share(points[:, 2]), *CORE) - CORE[0]  # as at the core's ends beyond them
        front, back = (self.amount[half, 0] + self.amount[half, 1] * up for half in range(2))
        return self.weight(points) * (back + (front - back) * toward)

    def gradient(self, points):
        """Per point, how the move changes along x, y and z (central differences over `GRADIENT`)."""
        points = np.asarray(points, float)
        found = np.empty_like(points)
        for axis in range(3):
            step = np.zeros(3)
            step[axis] = GRADIENT
            found[:, axis] = (self.moves(points + step) - self.moves(points - step)) / (2 * GRADIENT)
        return found

    def turned(self, points, normals=None, tangents=None):
        """(normals, tangents) at body-space `points` (before the move) turned as the move turns the surface there:
        it maps a direction `d` to `d + x (g . d)`, `g` its gradient, so a tangent goes so, and a normal by the inverse
        transpose, `n - g n_x / (1 + g_x)`; a tangent is then square to its normal again. Either may be None."""
        g = self.gradient(points)
        unit = lambda d: d / np.linalg.norm(d, axis=1, keepdims=True)
        if normals is not None:
            normals = np.asarray(normals, float)
            normals = unit(normals - g * (normals[:, :1] / (1 + g[:, :1])))
        if tangents is not None:
            tangents = np.array(tangents, float)
            tangents[:, 0] += (g * tangents).sum(axis=1)
            if normals is not None:
                tangents -= normals * (normals * tangents).sum(axis=1, keepdims=True)
            tangents = unit(tangents)
        return normals, tangents

    def __call__(self, points):
        points = np.array(points, float)
        points[:, 0] += self.moves(points)
        return points

    def halves(self, points):
        """`halves` of the points the move takes in full or nearly (`WHOLE`): the dwarves' backs at mid-chest lie
        within the shoulders' fade, and read with what lags there a band never came onto the bone (2026-12-04)."""
        points = np.asarray(points, float)
        return halves(points[self.weight(points) >= WHOLE], self.x, self.waist, self.neck, self.middle)

    def fit(self, vertices, faces):
        """Find the move, and measure the vest before and after it: the report (centimetres)."""
        self.amount = np.zeros((2, 2))  # found afresh: fitted again, the move is not added to the last
        samples = surface(vertices, faces, SAMPLES, np.random.default_rng(1))
        samples = samples[self.weight(samples) >= WHOLE]  # `halves` reads only these, before the move and after it
        before = now = self.halves(samples)
        core = [band for band in before if CORE[0] - 1e-9 <= band <= CORE[1] + 1e-9]
        read = []  # per half, the core bands read: one far from the others reads the shirt's opening or a strap, not the vest
        for half in range(2):
            values = np.array([before[band][half] for band in core])
            median = np.nanmedian(values) if (~np.isnan(values)).any() else np.nan
            read.append([band for band, value in zip(core, values) if not np.isnan(value) and abs(value - median) <= STRAY])
            require(len(read[half]) >= 2, 'The chest has too few bands to measure between the waist and the neck')
        for _ in range(ROUNDS):  # each half moved by a line through what is left of its core bands, fitted, round by round
            for half in range(2):
                found = np.array([[band - CORE[0], now[band][half]] for band in read[half] if not np.isnan(now[band][half])])
                require(len(found) >= 2, 'The moved chest has too few bands left to measure between the waist and the neck')
                slope, foot = np.polyfit(found[:, 0], found[:, 1], 1)
                self.amount[half] -= [foot, slope]
            now = self.halves(self(samples))
        after = now
        cm = lambda table: {f'{band:.2f}': [None if np.isnan(value) else round(value * 100, 2) for value in pair] for band, pair in table.items()}
        self.report = {'amount': {'front': [round(float(value) * 100, 2) for value in self.amount[0]],
                                  'back': [round(float(value) * 100, 2) for value in self.amount[1]]},
                       'before': cm(before), 'after': cm(after),
                       'read': {'front': [f'{band:.2f}' for band in read[0]], 'back': [f'{band:.2f}' for band in read[1]]}}
        return self.report


def shifted(shift, vertices, bone):
    """A chest's local (bone-space) vertices moved: the bone's 4x4 bind matrix."""
    from . import export
    bone = np.asarray(bone, float)
    return export.to_bone(shift(np.asarray(vertices, float) @ bone[:3, :3].T + bone[:3, 3]), bone)


def turned(shift, vertices, bone, normals=None, tangents=None):
    """`Shift.turned` for a chest's local vertices, normals and tangents (xyz): the bone's 4x4 bind matrix."""
    bone = np.asarray(bone, float)
    turn = bone[:3, :3]
    found = shift.turned(np.asarray(vertices, float) @ turn.T + bone[:3, 3],
                         *(None if d is None else np.asarray(d, float) @ turn.T for d in (normals, tangents)))
    return tuple(None if d is None else d @ turn for d in found)


def _block(lines, start, end, key):
    """(first row, count) of the `key` block between `start` and `end`, or None."""
    first = next((i + 1 for i in range(start, end) if re.fullmatch(rf'\s*{key}\s+\d+\s*', lines[i])), None)
    return None if first is None else (first, int(lines[first - 1].split()[1]))


def shifted_text(text, name, shift, bone):
    """The ASCII chest model `text` with the vertices of its mesh `<name>g` moved; everything else as it was."""
    lines = text.split('\n')
    start = next((i for i, line in enumerate(lines) if line.strip() == f'node trimesh {name}g'), None)
    require(start is not None, f'{name}: the model has no mesh {name}g')
    end = next((i for i in range(start, len(lines)) if lines[i].strip() == 'endnode'), None)
    require(end is not None, f'{name}: the mesh {name}g has no end')
    found = _block(lines, start, end, 'verts')
    require(found is not None, f'{name}g has no vertices')
    first, count = found
    rows = lambda first: [lines[i].split() for i in range(first, first + count)]
    vertices = np.array([[float(x) for x in row[:3]] for row in rows(first)])
    for i, row in zip(range(first, first + count), shifted(shift, vertices, bone)):
        lines[i] = '            {:.6f} {:.6f} {:.6f}'.format(*row)
    # the normals and tangents turn with the surface; a vertex the move leaves as it is keeps its line as it was
    still = ~shift.gradient(np.asarray(vertices, float) @ np.asarray(bone, float)[:3, :3].T + np.asarray(bone, float)[:3, 3]).any(axis=1)
    blocks = {key: _block(lines, start, end, key) for key in ('normals', 'tangents')}
    for key, found in blocks.items():
        require(found is None or found[1] == count, f'{name}g: its {key} are not one a vertex')
    normals = None if blocks['normals'] is None else np.array([[float(x) for x in row[:3]] for row in rows(blocks['normals'][0])])
    tangents = None if blocks['tangents'] is None else rows(blocks['tangents'][0])
    new_normals, new_tangents = turned(shift, vertices, bone, normals, None if tangents is None else np.array([[float(x) for x in row[:3]] for row in tangents]))
    if normals is not None:
        for k, row in enumerate(new_normals):
            if not still[k]:
                i = blocks['normals'][0] + k
                lines[i] = lines[i][:len(lines[i]) - len(lines[i].lstrip())] + '{:.6f} {:.6f} {:.6f}'.format(*row)
    if tangents is not None:
        for k, row in enumerate(new_tangents):
            if not still[k]:
                i = blocks['tangents'][0] + k
                lines[i] = lines[i][:len(lines[i]) - len(lines[i].lstrip())] + ' '.join(['{:.8f}'.format(x) for x in row] + tangents[k][3:])
    return '\n'.join(lines)


def gates(shift, before, after, faces, parts, neck=None):
    """(report, failures) of a chest moved from body-space `before` to `after` (one vertex list, `faces`):

    - `symmetric`: each half band of `CORE` read (`shift.report['read']`) within `SYMMETRIC` of the bone once moved,
      where the move is whole (`shift.report['after']`);
    - `held`: no vertex the move holds (`shift.weight` 0: at the waist and round the shoulder joints) moved;
    - `covered`: no more of the body's chest skin out from under the chest than before, give or take `UNCOVERED`;
    - `strain`: along no edge does the move change by more than `STRAIN` of the edge's length (a fold or a shelf);
    - `neck`: the chest still closes round the body's own neck (`publish.neck`), with `neck` (point, normal, bend, ends)."""
    from . import measure
    before, after, faces = np.asarray(before, float), np.asarray(after, float), np.asarray(faces, int)
    failures, report = [], {}
    found = [abs(pair[half]) for half, label in enumerate(('front', 'back')) for band, pair in shift.report['after'].items()
             if band in shift.report['read'][label] and pair[half] is not None]
    worst = max(found, default=float('nan')) / 100
    report['symmetric'] = round(worst, 4)
    if not worst <= SYMMETRIC:
        failures.append(f'a band of the vest lies {worst * 100:.1f} cm off the bone once moved, over {SYMMETRIC * 100:.1f} cm')
    held = shift.weight(before) == 0
    moved = float(np.linalg.norm(after[held] - before[held], axis=1).max()) if held.any() else 0.0
    report['held'] = {'vertices': int(held.sum()), 'moved': moved}
    if moved > 1e-7:
        failures.append(f'a vertex at the waist or a shoulder moved by {moved * 1000:.2f} mm')
    skin = surface(*parts['chest'], 20000, np.random.default_rng(2))
    skin = skin[(shift.weight(skin) > 0) & (shift.share(skin[:, 2]) < 1.0)]
    out = [float((measure.winding(skin, mesh, faces) < 0.5).mean()) for mesh in (before, after)]
    report['covered'] = {'outBefore': round(out[0], 5), 'outAfter': round(out[1], 5)}
    if out[1] > out[0] + UNCOVERED:
        failures.append(f'{out[1]:.2%} of the body\'s chest comes out from under the moved chest, against {out[0]:.2%} before')
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    length = np.linalg.norm(before[edges[:, 0]] - before[edges[:, 1]], axis=1)
    change = np.linalg.norm((after - before)[edges[:, 0]] - (after - before)[edges[:, 1]], axis=1)
    long = length > 1e-4
    strain = float((change[long] / length[long]).max()) if long.any() else 0.0
    report['strain'] = round(strain, 3)
    if strain > STRAIN:
        failures.append(f'the move changes by {strain:.2f} of an edge\'s length along one edge, over {STRAIN}: it would fold the surface')
    if neck is not None:
        from . import publish
        point, normal, bend, ends = neck
        measured, reasons = publish.neck((after, faces), parts['neck'], point, normal, bend, ends)
        report['neck'] = measured
        failures += [f'neck: {reason}' for reason in reasons]
    return report, failures


def kept(published, compiled, shift, bone):
    """How far, at most, a triangle of the `compiled` chest lies from its published one moved (its normals turned), and the other way:
    `prints.soup` rows (each a triangle's corners' local positions, texture coordinates and normals), each matched
    to its nearest. Sorted and compared row by row, as the print's own gate does, triangles that share texture
    coordinates sorted apart once a corner moved a millionth (2026-12-04)."""
    from scipy.spatial import cKDTree
    published, compiled = np.array(published, float), np.asarray(compiled, float)
    if published.shape != compiled.shape:
        return float('inf')
    if not len(published):
        return 0.0
    corners = published[:, :9].reshape(-1, 3)
    published[:, 15:24] = turned(shift, corners, bone, published[:, 15:24].reshape(-1, 3))[0].reshape(-1, 9)
    published[:, :9] = shifted(shift, corners, bone).reshape(-1, 9)
    return float(max(cKDTree(compiled).query(published)[0].max(), cKDTree(published).query(compiled)[0].max()))
