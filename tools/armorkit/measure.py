"""Measure the seam contract and the head envelopes from published pack folders.

Reads binary models as the packs ship them (rigid parts through headkit's native reader, skeletons and
animation through PhenoMorpher's animation library). Nothing here edits a pack. Stock supermodels that
the packs do not carry are read from an explicit folder of extracted game models.
"""
import hashlib
import math
from pathlib import Path

import numpy as np

from tools.headkit import native_reader
from tools.phenomorpher.phenomorpher.engine import anim_library, native_motion

from . import registry, seams
from .registry import require

GUARD = 0.01  # the rings are also taken 1 cm to each side of the plane, where a body part ends right on it
OVER_LIMIT = 1.6  # the over part's ring counts only this many under-ring radii from the centre
# Where a limb or the neck leaves the torso, the plane also cuts the torso itself. A plane section says
# nothing about the torso piece there (it is a wall with a hole, not a tube), so only the limb's ring
# counts and the over part is not measured.
TORSO_OPENINGS = ('neck', 'shoulder', 'hip')
SLICE = 0.02
SURFACE_STEP = 0.003  # head surfaces are sampled at least this densely before they are binned
SEAT_DIRECTIONS = 64  # the line the pelvis's skin ends on round a thigh is read in this many directions
SEAT_EVEN = 5  # and evened over this many of them, so that a cut along it runs smoothly
SEAT_STEP = 0.004  # the pelvis's skin is sampled this densely
ARMHOLE_STEP = 0.006  # the upper arm's skin is sampled this densely where it leaves the chest
ARMHOLE_HEIGHT = 0.2  # and this far to either side of the shoulder plane
WINDING_CHUNK = 64  # points whose winding number is read at once
SEEN_DEPTH = 0.02  # metres: under a face turned in, cloth this near and turned out is what the client shows; farther, a hole (`seen_through`)


def token(slot, side):
    """The model token of a slot on a side; unpaired slots have one token whatever the side."""
    tokens = registry.SLOTS[slot]['tokens']
    return tokens[0] if len(tokens) == 1 else next(name for name in tokens if name.endswith(side))


BADGES = ('srn_logos', 'srn_prints')  # the strips a badge is drawn from: `logo.STRIP`, `prints.STRIP`


def rig(blob):
    """{bone: 4x4 world matrix} of a body model's bind pose."""
    return native_motion.sample(anim_library.load_model(None, blob)['nodes'])


def mesh(blob, name, world):
    """(vertices, faces) of a rigid part model, moved into body space by its bone's bind matrix. A badge (a mesh
    on the logo or print strip, `BADGES`) is a picture laid on the part, not its surface, and is left out: an open
    sheet in front of a chest would turn what is inside it and what is out."""
    meshes = [mesh for mesh in native_reader.decode(blob, name, require_tangents=False, apply_rigid_transforms=True, allow_constant_alpha=True)
              if ((mesh.get('textures') or [''])[0] or '').lower() not in BADGES]
    require(meshes, 'Model has no rigid mesh: ' + name)
    offsets = np.cumsum([0] + [len(m['position']) for m in meshes])
    vertices = np.concatenate([m['position'] for m in meshes]) @ world[:3, :3].T + world[:3, 3]
    return vertices, np.concatenate([m['faces'].astype(int) + offset for m, offset in zip(meshes, offsets)])


def body_files(folder, name, number=1):
    """{model token: path} of the skin part models one body has in a pack folder."""
    folder = Path(folder)
    paths = {key: folder / f'{registry.model_name(name, key, number)}.mdl' for key in seams.BONES}
    return {key: path for key, path in paths.items() if path.is_file()}


def body(folder, name, number=1):
    """(rig, {model token: (vertices, faces)}) of one body from a pack folder."""
    bones = rig((Path(folder) / (name + '.mdl')).read_bytes())
    return bones, {key: mesh(path.read_bytes(), path.stem, bones[seams.BONES[key]])
                   for key, path in body_files(folder, name, number).items()}


def require_measured(folder, name, contract):
    """Refuse a body other than the one the seam contract was measured on: every tier and overlap an outfit is held to is
    read from that body's rings, so on another version of it the ends pass the gate and still stand off or cut in."""
    recorded = contract['source']['bodies'].get(name)
    require(recorded, f'The seam contract was not measured on {name}')
    folder = Path(folder)
    files = {path.name: path for path in [folder / (name + '.mdl'), *body_files(folder, name).values()]}
    differs = sorted({key for key in recorded if key not in files or sha(files[key]) != recorded[key]} | (set(files) - set(recorded)))
    require(not differs, f'{name} is not the body the seam contract (version {contract["version"]}) was measured on: {", ".join(differs)}. Measure it again first')


def skin(parts, slot, side):
    name = token(slot, side)
    require(name in parts, 'The body has no skin part ' + name)
    return parts[name]


def part_ring(part, point, normal, offset=0.0, limit=None):
    vertices, faces = part
    return seams.ring(seams.section(vertices, faces, point + offset * seams.unit(normal), normal), limit=limit)


def joint_ring(parts, point, normal, joint, side='l'):
    """The body's own ring at a joint: both skin parts' sections at the plane and 1 cm to its two sides."""
    spec = seams.JOINTS[joint]
    inner = np.max([part_ring(skin(parts, spec['under'], side), point, normal, offset) for offset in (0.0, GUARD)], axis=0)
    if joint in TORSO_OPENINGS:
        return inner
    limit = OVER_LIMIT * inner.max()
    outer = np.max([part_ring(skin(parts, spec['over'], side), point, normal, offset, limit) for offset in (0.0, -GUARD)], axis=0)
    return np.maximum(inner, outer)


def seat(parts, point, normal, side, directions=SEAT_DIRECTIONS, even=SEAT_EVEN, step=SEAT_STEP):
    """How far the body's pelvis runs past a hip plane down its thigh, per direction round the joint.

    The body's skin parts do not meet on the hip plane: the pelvis is cut like briefs, round the seat to the
    fold under the buttock and down to the crotch, 6 to 9 cm below the plane on the Human male, and the thigh
    runs up inside it. An outfit cut on the plane gives its thigh half of the trousers' seat, which no other
    pelvis has room for; cut on this line instead (`split.seated`), the seat stays on the pelvis, as the
    body's own. Directions are those of `seams.frame` about the plane, direction k at k turns over
    `directions`; the pelvis counts as far from the joint as `OVER_LIMIT` body-ring radii. Directions with
    none of it are read across from their neighbours, and every direction is evened with the `even` round it."""
    normal = seams.unit(normal)
    ring = joint_ring(parts, point, normal, 'hip', side)
    points = surface_points(*skin(parts, 'pelvis', 'c'), step)
    relative = points - point
    height = relative @ normal
    a, b = seams.frame(normal)
    flat = relative - height[:, None] * normal
    near = np.linalg.norm(flat, axis=1) < OVER_LIMIT * ring.max()
    angle = np.arctan2(relative[near] @ b, relative[near] @ a) % (2 * math.pi)
    sector = np.floor(angle / (2 * math.pi / directions) + 0.5).astype(int) % directions
    reach = np.full(directions, -np.inf)
    np.maximum.at(reach, sector, height[near])
    require(np.isfinite(reach).sum() >= directions // 2, f"hip {side}: the body's pelvis does not come round the thigh")
    return _evened(reach, even)


def armhole(parts, point, normal, side, directions=SEAT_DIRECTIONS, even=SEAT_EVEN, step=ARMHOLE_STEP):
    """How far past a shoulder plane, down the arm, the body's upper arm comes out of its chest, per direction
    round the joint (negative before the plane).

    The body's skin parts overlap at the shoulder: the upper arm holds the whole deltoid and runs up inside the
    chest, and the chest's own end runs down inside the arm. Where the arm shows is the body's armhole: over
    the shoulder it lies up to 6 cm before the plane, and at the armpit, where the arm hangs inside the torso's
    side, 6 to 15 cm past it on the Human male. A point of the arm's skin shows where it is outside the chest
    (`winding`). Directions are those of `seams.frame` about the plane, as `seat`; the arm counts as far from
    the joint as `OVER_LIMIT` body-ring radii and `ARMHOLE_HEIGHT` to either side of the plane. Directions
    with none of it are read across from their neighbours, and every direction is evened with the `even`
    round it."""
    normal = seams.unit(normal)
    ring = joint_ring(parts, point, normal, 'shoulder', side)
    points = surface_points(*skin(parts, 'bicep', side), step)
    relative = points - point
    height = relative @ normal
    a, b = seams.frame(normal)
    flat = relative - height[:, None] * normal
    near = (np.linalg.norm(flat, axis=1) < OVER_LIMIT * ring.max()) & (np.abs(height) < ARMHOLE_HEIGHT)
    chest = skin(parts, 'chest', 'c')
    require(closed(*chest), "The body's chest skin is open: its winding number does not tell inside from outside")
    shows = near.copy()
    shows[near] = np.abs(winding(points[near], *chest)) < 0.5
    angle = np.arctan2(relative[shows] @ b, relative[shows] @ a) % (2 * math.pi)
    sector = np.floor(angle / (2 * math.pi / directions) + 0.5).astype(int) % directions
    line = np.full(directions, np.inf)
    np.minimum.at(line, sector, height[shows])
    require(np.isfinite(line).sum() >= directions // 2, f"shoulder {side}: the body's upper arm does not come out of the chest round the joint")
    return _evened(line, even)


def _evened(values, even):
    """A line given per direction round a joint, the directions it has no value in (not finite) read across from
    their neighbours, and each direction the mean of the `even` round it, an odd number centred on it."""
    require(even >= 1 and even % 2 == 1, 'A line is evened over an odd number of directions, centred on each')
    known = np.isfinite(values)
    index = np.arange(len(values))
    values = np.interp(index, index[known], values[known], period=len(values))
    half = even // 2
    wrapped = np.concatenate([values[len(values) - half:], values, values[:half]])
    return np.convolve(wrapped, np.ones(even) / even, mode='valid')


def closed(vertices, faces, weld=1e-5):
    """Whether a surface has no edge on one face only, vertices within `weld` of each other being one point."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int).reshape(-1, 3)
    _, point = np.unique(np.round(vertices / weld).astype(np.int64), axis=0, return_inverse=True)
    point = point.reshape(-1)[faces]
    edges = np.sort(np.concatenate([point[:, [0, 1]], point[:, [1, 2]], point[:, [2, 0]]]), axis=1)
    edges = edges[edges[:, 0] != edges[:, 1]]
    _, count = np.unique(edges, axis=0, return_counts=True)
    return bool(len(edges)) and not (count == 1).any()


def winding(points, vertices, faces, chunk=WINDING_CHUNK):
    """The winding number of a closed surface about each point: 1 inside it, 0 outside (the solid angle its
    triangles fill, as seen from the point, over a whole sphere's)."""
    corners = np.asarray(vertices, float)[np.asarray(faces, int)]
    points = np.asarray(points, float)
    out = np.empty(len(points))
    for start in range(0, len(points), chunk):
        a, b, c = (corners[None, :, k] - points[start:start + chunk, None] for k in range(3))
        la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
        dot = lambda x, y: np.einsum('pfi,pfi->pf', x, y)
        det = dot(a, np.cross(b, c))
        below = la * lb * lc + dot(a, b) * lc + dot(b, c) * la + dot(c, a) * lb
        out[start:start + chunk] = np.arctan2(det, below).sum(axis=1) / (2 * math.pi)
    return out


END_DOWN = 0.5  # and the least where it looks down the limb, away from the bone's start: the mouth of a sleeve, closed (30 degrees off square)
END_ON = 0.7  # the least a face's normal lies along a bone for the face to be a wall across the limb, not cloth round it (45 degrees): at 0.9 the
# upper side of a rolled hem, 0.75 along the bone, was cloth, tipped further with each push out and took 3.4 cm of pushes where 5 mm cleared the arm (2026-11-25)


def round_limb(vertices, faces, axis, made=None):
    """Which of `faces` are cloth round a limb with unit `axis`, and which a wall across it: a face whose normal
    lies within `END_ON` of the axis closes an end, as the wall a solid export draws across a sleeve's hem, and
    is no cover over the skin beside it. A ray square out from the bone only grazes it, and what it reads there
    is the wall's edge, not a sleeve: the arm kept below the hem of Street Casual's second, looser sleeves was
    read 2.2 cm out through such a wall, which no push out from the bone moves clear, and the push grew to 3.4
    and 4.8 cm in four passes (2026-11-25). A face `made` flags, the split's own (a dome at an armpit, whose
    middle looks along the bone too), counts whichever way it looks.

    `axis` runs from the bone's start to its end, shoulder to elbow. A face that looks down the limb, toward the
    bone's end, is a wall from `END_DOWN` on: what closes a sleeve's mouth is often no flat wall but a funnel
    into the sleeve, and the cloth of a sleeve that flares looks the other way, up the limb. The funnel in the
    mouth of the Human female's own sleeves lay 52 degrees off the bone, counted as cloth, and her arm below the
    hem was read 3.5 cm out through it (2026-11-25)."""
    corners = np.asarray(vertices, float)[np.asarray(faces, int)]
    normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    along = (normal @ np.asarray(axis, float)) / np.maximum(np.linalg.norm(normal, axis=1), 1e-30)
    counted = (along < END_DOWN) & (along > -END_ON)
    return counted if made is None else counted | np.asarray(made, bool)


def beyond(points, start, axis, vertices, faces, chunk=WINDING_CHUNK, facing=False):
    """(outside, face): for each point, how far it stands outside the surface `faces` along the ray from the
    line through `start` along unit `axis` square out through it, a bone's axis to a limb: the point's
    distance from the line less where the ray last crosses the surface, positive where the point lies
    beyond it, and the face crossed last. NaN and -1 where the ray crosses none of it. The last crossing is
    what is seen from outside: a fold or a wall of cloth turned in under it lies inside the arm unseen, and
    read first it pushed a sleeve out 14 cm. With `facing`, only faces wound to face out along the ray count:
    the client draws no face from behind, and the Human female's arm showed through a sleeve whose cloth over
    it was all turned in (2026-11-13). The result then holds a third array, the face crossed last of all,
    whichever way it faces (-1 where none is), read on the same rays."""
    corners = np.asarray(vertices, float)[np.asarray(faces, int)]
    points, start, axis = np.asarray(points, float), np.asarray(start, float), np.asarray(axis, float)
    foot = start + ((points - start) @ axis)[:, None] * axis
    radial = points - foot
    reach = np.linalg.norm(radial, axis=1)
    ways = radial / np.maximum(reach, 1e-12)[:, None]
    first, second = corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
    outside, face, any_face = np.full(len(points), np.nan), np.full(len(points), -1), np.full(len(points), -1)
    for at in range(0, len(points), chunk):
        way, origin = ways[at:at + chunk], foot[at:at + chunk]
        across = np.cross(way[:, None], second[None])
        det = np.einsum('fi,pfi->pf', first, across)
        met = np.abs(det) > 1e-15
        inverse = np.where(met, 1.0 / np.where(met, det, 1.0), 0.0)
        offset = origin[:, None] - corners[None, :, 0]
        u = np.einsum('pfi,pfi->pf', offset, across) * inverse
        turned = np.cross(offset, first[None])
        w = np.einsum('pi,pfi->pf', way, turned) * inverse
        far = np.einsum('fi,pfi->pf', second, turned) * inverse
        crossed = met & (u >= 0) & (w >= 0) & (u + w <= 1) & (far > 0)
        if facing:
            every = np.where(crossed, far, -np.inf)
            last = every.argmax(axis=1)
            any_face[at:at + len(far)] = np.where(np.isfinite(every[np.arange(len(far)), last]), last, -1)
            crossed &= det < 0  # the face's own normal, first x second, along the ray
        far = np.where(crossed, far, -np.inf)
        last = far.argmax(axis=1)
        hit = np.isfinite(far[np.arange(len(far)), last])
        rows = np.arange(at, at + len(far))[hit]
        outside[rows] = reach[rows] - far[hit, last[hit]]
        face[rows] = last[hit]
    return (outside, face, any_face) if facing else (outside, face)


def seen_through(vertices, faces, within, depth=SEEN_DEPTH, chunk=WINDING_CHUNK):
    """Per face of a part, whether the game client shows a hole there: the face is turned in, with nothing
    of the part behind it to hide that and nothing close under it to be seen in its place.

    The client draws no face from behind. A face is read along the line through its middle, square to it:

    * it is turned in where its own normal points toward `within`, the points the part lies round (one per
      face, or one for all: its bone, or its middle);
    * its back is bare where the line, followed against its normal, out of the part, crosses no other face:
      a lining under the cloth has the cloth behind it, and is never seen from there;
    * and nothing stands in for it where the line, followed along its normal, into the part, first meets a
      face turned toward the viewer more than `depth` on, or none: the far wall of a sleeve, seen through the
      near one. Cloth a centimetre under a lining that came out through it is what is seen there, and is no hole.

    The Human male's right sleeve of Facility Security had a slit along its inner seam where its end was left
    open, and a gate that read only the skin kept beside the cloth passed it (2026-11-14). A face with no
    area is never one."""
    corners = np.asarray(vertices, float)[np.asarray(faces, int).reshape(-1, 3)]
    first, second = corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
    normal = np.cross(first, second)
    size = np.linalg.norm(normal, axis=1)
    real = size > 1e-14
    normal = normal / np.maximum(size, 1e-14)[:, None]
    middle = corners.mean(axis=1)
    inward = real & (((np.asarray(within, float) - middle) * normal).sum(axis=1) > 0)
    found = np.zeros(len(corners), bool)
    asked = np.flatnonzero(inward)
    for at in range(0, len(asked), chunk):
        rows = asked[at:at + chunk]
        way, origin = normal[rows], middle[rows]
        across = np.cross(way[:, None], second[None])
        det = np.einsum('fi,pfi->pf', first, across)  # negative where the face crossed has its normal along the line
        met = (np.abs(det) > 1e-15) & real[None]
        inverse = np.where(met, 1.0 / np.where(met, det, 1.0), 0.0)
        offset = origin[:, None] - corners[None, :, 0]
        u = np.einsum('pfi,pfi->pf', offset, across) * inverse
        turned = np.cross(offset, first[None])
        w = np.einsum('pi,pfi->pf', way, turned) * inverse
        far = np.einsum('fi,pfi->pf', second, turned) * inverse
        crossed = met & (u >= 0) & (w >= 0) & (u + w <= 1)
        crossed[np.arange(len(rows)), rows] = False
        bare = ~(crossed & (far < -1e-9)).any(axis=1)
        ahead = np.where(crossed & (far > 1e-9) & (det > 0), far, np.inf).min(axis=1)
        found[rows] = bare & (ahead > depth)
    return found


def joints(bones, parts):
    """Per joint and side: plane, body ring and how far each skin part runs past the plane.

    The right side is measured, not mirrored: a body need not be centred on x = 0. `overPastPlane` is
    left out at the torso openings, where the over part is the torso itself."""
    result = {}
    for joint, spec in seams.JOINTS.items():
        result[joint] = {}
        for side in seams.sides(joint):
            point, normal = seams.plane(bones, joint, side)
            ring = joint_ring(parts, point, normal, joint, side)
            require(ring.min() > 0, f'{joint} {side}: the body ring has an empty direction')
            row = {'point': point, 'normal': normal, 'bodyRing': ring,
                   'underPastPlane': max(0.0, -seams.extent(skin(parts, spec['under'], side)[0], point, normal)[0])}
            if joint not in TORSO_OPENINGS:
                row['overPastPlane'] = max(0.0, seams.extent(skin(parts, spec['over'], side)[0], point, normal)[1])
            result[joint][side] = row
    return result


def animation_models(name, blob, folders):
    """({model name: model}, {model name: path}, chain) of a body and the animation models it inherits.

    The chain runs nearest first; each supermodel is read from the first folder that has it."""
    models, paths, chain = {name: anim_library.load_model(None, blob)}, {}, [name]
    parent = models[name]['parent']
    while parent and parent.lower() != 'null':
        require(parent not in models, 'Cyclic supermodel chain at ' + parent)
        path = next((Path(folder) / (parent + '.mdl') for folder in folders if (Path(folder) / (parent + '.mdl')).is_file()), None)
        require(path is not None, 'Supermodel not found in the given folders: ' + parent)
        models[parent], paths[parent] = anim_library.load_model(path), path
        chain.append(parent)
        parent = models[parent]['parent']
    return models, paths, chain


def ancestors(nodes, names):
    """The named nodes and every node above them: all a pose needs to place those bones."""
    keep = set()
    for name in names:
        while name is not None and name not in keep:
            keep.add(name)
            name = nodes[name]['parent']
    return {name: node for name, node in nodes.items() if name in keep}


def bends(name, body_blob, folders):
    """Per joint: how far the under part swings from the bind pose across the clips the body plays, in degrees.

    A clip name that several models in the chain carry plays from the nearest one, as in the client; the
    copies behind it are counted as shadowed and not sampled."""
    models, paths, chain = animation_models(name, body_blob, folders)
    owners = anim_library.effective(chain, models)
    pairs = [(joint, side, seams.BONES[token(spec['under'], side)], seams.BONES[token(spec['over'], side)])
             for joint, spec in seams.JOINTS.items() for side in seams.sides(joint)]
    nodes = ancestors(models[name]['nodes'], {bone for _, _, moving, reference in pairs for bone in (moving, reference)})
    rest = native_motion.sample(nodes)
    terms = {(joint, side): seams.swing_terms(rest, moving, reference, seams.plane(rest, joint, side)[1])
             for joint, side, moving, reference in pairs}
    samples = {joint: [] for joint in seams.JOINTS}
    worst = {joint: (0.0, '') for joint in seams.JOINTS}
    for clip_name, row in owners.items():
        owner = row['owner']
        clip = models[owner]['clips'][clip_name]
        animated = {(name if node == owner else node): keys for node, keys in clip['nodes'].items()}
        for time in native_motion.sample_times(clip):
            pose = native_motion.sample(nodes, animated, time)
            turned = {bone: seams.rotation(matrix) for bone, matrix in pose.items()}
            for joint, side, moving, reference in pairs:
                angle = seams.swing_angle(*terms[joint, side], turned[reference], turned[moving])
                samples[joint].append(angle)
                if angle > worst[joint][0]:
                    worst[joint] = (angle, f'{owner}:{clip_name}')
    return {'models': chain[1:], 'paths': paths, 'clips': len(owners), 'shadowedClips': sum(len(row['shadowed']) for row in owners.values()),
            'joints': {joint: {'max': worst[joint][0], 'maxClip': worst[joint][1],
                               'p99': float(np.percentile(samples[joint], 99)), 'p95': float(np.percentile(samples[joint], 95)),
                               'median': float(np.median(samples[joint]))} for joint in seams.JOINTS}}


def clearance(part, slot, bones, parts, joint, side='l'):
    """Per direction, how far a worn part's ring stands outside the body ring at a joint; nan where it has none.

    `slot` is the worn part's slot. It must end at the joint, and a torso piece cannot be measured at its
    neck hole, armholes or leg holes: a plane section there cuts the torso wall, not a tube."""
    spec = seams.JOINTS[joint]
    require(slot in (spec['over'], spec['under']), f'A {slot} part does not end at the {joint}')
    require(slot == spec['under'] or joint not in TORSO_OPENINGS,
            f'The {slot} cannot be measured at the {joint} by a plane section; only the {spec["under"]} can')
    side = 'l' if side == 'c' else side
    point, normal = seams.plane(bones, joint, side)
    base = joint_ring(parts, point, normal, joint, side)
    worn = np.max([part_ring(part, point, normal, offset, 3.0 * base.max()) for offset in (-GUARD, 0.0, GUARD)], axis=0)
    return np.where(worn > 0, worn - base, np.nan)


def surface_points(vertices, faces, step=SURFACE_STEP):
    """Points on every triangle no more than `step` apart, vertices included (`seams.surface_points`)."""
    return seams.surface_points(vertices, faces, step)


def head_envelope(folder, prefix):
    """Outer bounds of the published heads of one body prefix, in the head bone's space.

    Returns the head numbers, the bounding box and, per 2 cm of height, the largest radius of the head
    surfaces in 16 directions about the vertical line through the box centre."""
    found = sorted((int(path.stem.rsplit('head', 1)[1]), path) for path in Path(folder).glob(prefix + '_head*.mdl'))
    require(found, 'No published heads for ' + prefix)
    cloud = np.concatenate([surface_points(*mesh(path.read_bytes(), path.stem, np.eye(4))) for _, path in found])
    low, high = cloud.min(axis=0), cloud.max(axis=0)
    centre = np.array([0.0, (low[1] + high[1]) / 2])
    flat = cloud[:, :2] - centre
    first = math.floor(low[2] / SLICE)
    rings = np.zeros((math.floor(high[2] / SLICE) - first + 1, seams.DIRECTIONS))
    np.maximum.at(rings, (np.floor(cloud[:, 2] / SLICE).astype(int) - first, seams.sectors(flat)), np.linalg.norm(flat, axis=1))
    return {'heads': [number for number, _ in found], 'min': low, 'max': high, 'axis': centre, 'sliceHeight': SLICE,
            'firstSlice': first * SLICE, 'rings': rings}


def rounded(value, digits=4):
    return [round(float(v), digits) for v in value] if np.ndim(value) else round(float(value), digits)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def seam_contract(body_folder, supermodel_folders, bodies=registry.BODIES, design_bend='p95'):
    """The seam contract document, measured from the body pack and the animation models the bodies inherit: every
    one of the 20 bodies, each on its own models and the clips it plays (version 4; the two Human Fit bodies
    alone through version 3; version 5 re-measures the c8 Human necks, version 6 the c8 necks of the other races,
    version 7 the bends of the 1.8.0 pistol and SMG stances, version 8 those of the 1.9.0 burst clips, version 9
    those of the 1.11.0 pistol full-auto clip, version 10 the R23 Large body contours, version 11 the bends of the
    1.12.0-rc.3 pump gun clips, version 12 the Large bodies' smoothed joint ends and the women's `sit` and `sitdown` of 1.12.0-rc.4)."""
    body_folder = Path(body_folder)
    document = {'schemaVersion': 1, 'kind': seams.KIND, 'version': 12, 'units': 'metres', 'directions': seams.DIRECTIONS,
                'tierOffsets': {str(tier): offset for tier, offset in seams.TIER_OFFSETS.items()},
                'designBend': design_bend, 'ends': dict(seams.ENDS), 'joints': {}, 'source': {'bodies': {}, 'animation': {}}}
    for name in bodies:
        bones, parts = body(body_folder, name)
        measured = joints(bones, parts)
        swing = bends(name, (body_folder / (name + '.mdl')).read_bytes(), supermodel_folders)
        document['source']['animation'][name] = {'models': {model: sha(swing['paths'][model]) for model in swing['models']},
                                                 'clips': swing['clips'], 'shadowedClips': swing['shadowedClips']}
        document['source']['bodies'][name] = {path.name: sha(path) for path in
                                              [body_folder / (name + '.mdl'), *sorted(body_files(body_folder, name).values())]}
        for joint, rows in measured.items():
            spec = seams.JOINTS[joint]
            entry = document['joints'].setdefault(joint, {'over': spec['over'], 'under': spec['under'], 'bodies': {}})
            angle = swing['joints'][joint]
            bend = {'max': rounded(angle['max'], 1), 'maxClip': angle['maxClip'], 'p99': rounded(angle['p99'], 1),
                    'p95': rounded(angle['p95'], 1), 'median': rounded(angle['median'], 1)}
            recorded = {side: {key: rounded(value, 5 if key == 'normal' else 4) for key, value in row.items()} for side, row in rows.items()}
            # Tier numbers come from the recorded (rounded) rings and bend, so the file agrees with itself exactly.
            tiers = {str(tier): {key: rounded(value) for key, value in
                                 seams.tier_values([row['bodyRing'] for row in recorded.values()], offset, bend[design_bend]).items()}
                     for tier, offset in seams.TIER_OFFSETS.items()}
            entry['bodies'][name] = {'sides': recorded, 'bend': bend, 'tiers': tiers}
    return seams.validate_contract(document)


def head_envelopes(head_folder, body_folder):
    """Head envelopes per race and gender (heads are published for the Fit build), with each body's head bone height."""
    document = {'schemaVersion': 1, 'kind': 'srn-armorkit-head-envelopes', 'version': 2, 'units': 'metres',
                'directions': seams.DIRECTIONS, 'space': 'head bone (head_g)', 'surfaceStep': SURFACE_STEP, 'bodies': {}}
    for name in registry.BODIES:
        if name[3] != '0':
            continue
        measured = head_envelope(head_folder, name)
        bones = rig((Path(body_folder) / (name + '.mdl')).read_bytes())
        document['bodies'][name] = {'heads': measured['heads'], 'min': rounded(measured['min']), 'max': rounded(measured['max']),
                                    'axis': rounded(measured['axis']), 'sliceHeight': measured['sliceHeight'],
                                    'firstSlice': rounded(measured['firstSlice']), 'rings': [rounded(row) for row in measured['rings']],
                                    'headBone': rounded(bones['head_g'][:3, 3]), 'neckBone': rounded(bones['neck_g'][:3, 3])}
    return document
