"""Turn, scale and place published heads by editing the native MDL in place.

A row is a similarity transform about the head_g origin: p' = scale * R @ p + translation. Only the numbers that depend on
position change (positions, normals, tangents, face planes, bounds); names, UVs, faces, materials and every other byte stay
as published, so no compiler is involved and a rerun gives the same bytes. Three optional steps follow, in this order:
a collar tapers a flared neck rim onto the body's neck; a tuck draws the last of the neck stub inside the body's neck;
patches close holes in the hair with triangles that no view of the head shows, and rewrite the UVs and corners of those.
Normals that point into the head are always turned round. `material` binds the game's matte head material.

    python tools/heads/head_normalize.py apply --plan docs/heads/<plan>.json --output <new folder>
    python tools/heads/head_normalize.py check --plan docs/heads/<plan>.json

`apply` reads each source from --heads (default srn_head) and refuses one whose SHA-256 is not the plan's fromSHA256.
`check` compares --heads with the plan's sha256 for every row that has one.
"""
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from headkit.native_reader import decode  # noqa: E402

HEAD = 12
MODEL_BOUNDS = 0x88  # min(3), max(3), radius in the model header
MESH_BOUNDS = 0x84   # min(3), max(3), radius, average(3) in the mesh node
MATERIAL = 0x1a8     # the fourth 64-byte string of the mesh node: the name of the game material


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def mesh_node(data, name):
    """Offset of the head's only trimesh node, found through the reader's checks."""
    meshes = decode(data, name, require_tangents=False)
    require(len(meshes) == 1, f'{name}: one rigid mesh expected')
    raw = struct.unpack_from('<I', data, 4)[0]
    found = [node for node in range(HEAD, HEAD + raw - 0x264, 4)
             if struct.unpack_from('<I', data, node + 0x6c)[0] == 33
             and struct.unpack_from('<H', data, node + 0x230)[0] == len(meshes[0]['position'])
             and struct.unpack_from('<I', data, node + 0x7c)[0] == len(meshes[0]['faces'])]
    require(len(found) == 1, f'{name}: ambiguous mesh node')
    return found[0], meshes[0]


def similarity(row):
    rotation = np.asarray(row['rotation'], float)
    require(rotation.shape == (3, 3) and np.allclose(rotation @ rotation.T, np.eye(3), atol=1e-6)
            and np.linalg.det(rotation) > 0, 'rotation must be a proper rotation matrix')
    scale = float(row['scale'])
    require(0.5 <= scale <= 2, 'scale outside 0.5 to 2')
    offset = np.asarray(row['translation'], float)
    require(offset.shape == (3,) and np.isfinite(offset).all() and np.abs(offset).max() <= .1,
            'translation must be three metres within 0.1')
    return rotation, scale, offset


def collar(points, normal, spec):
    """Draw a flared rim in toward the vertical axis at `centre`. `rim` and `factor` are tables over the full circle
    (first entry at the front, turning toward +x), read with linear interpolation: at and below the rim height the
    distance to the axis is multiplied by the factor, and a smoothstep over `depth` metres above it leads back to the
    untouched head, so there is no shelf at either end. Hidden inner walls (normals toward the axis) move `inner` further
    in, from a little higher up, because the walls have different triangles and would otherwise cross."""
    centre, depth = np.asarray(spec['centre'], float), float(spec['depth'])
    rim, factor = np.asarray(spec['rim'], float), np.asarray(spec['factor'], float)
    require(len(rim) == len(factor) >= 8 and .5 <= factor.min() and factor.max() <= 1 and .01 <= depth <= .2,
            'collar needs matching tables, factors from 0.5 to 1 and a depth from 0.01 to 0.2')
    away = points[:, :2] - centre
    turn = np.arctan2(away[:, 0], away[:, 1]) / (2 * np.pi) * len(rim) % len(rim)
    low = np.floor(turn).astype(int) % len(rim)
    share = turn - np.floor(turn)
    at = lambda table: table[low] * (1 - share) + table[(low + 1) % len(rim)] * share
    ratio = at(factor)
    blend = lambda reach: (lambda t: t * t * (3 - 2 * t))(np.clip(1 - (points[:, 2] - at(rim)) / reach, 0, 1))
    inward = -np.einsum('ij,ij->i', normal[:, :2], away) / np.maximum(np.linalg.norm(away, axis=1), 1e-9)
    hidden = np.clip(2 * inward, 0, 1) * np.clip((1 - ratio) / .03, 0, 1) * blend(depth * 1.3)
    out = points.copy()
    out[:, :2] = centre + away * (1 - (1 - ratio) * blend(depth) - float(spec.get('inner', 0)) * hidden)[:, None]
    return out


def around(points, centre, count):
    """Table position of each point round the vertical axis: entry below, entry above, share of the upper one."""
    away = points[:, :2] - centre
    turn = np.arctan2(away[:, 0], away[:, 1]) / (2 * np.pi) * count % count
    low = np.floor(turn).astype(int) % count
    return away, low, (low + 1) % count, turn - np.floor(turn)


def tuck(points, spec, neck):
    """Draw what is left of a neck stub inside the body's neck, so the head ends in one clean line on it. `neck` holds the
    radius of the body's neck round its axis by height. `over` and `top` are tables over the full circle (first entry at
    the front, turning toward +x): how far the rim stands outside the neck, and the height above which the head stays as
    it is (eased over `fade` metres). A point moves by the full push up to the neck's surface and by less and less further
    out, reaching zero at 2.2 times `over`. The distance to the neck only ever stretches, so nothing folds or tears."""
    radius, base, step = np.asarray(neck['radius'], float), float(neck['z']), float(neck['step'])
    over, top, fade, inside = np.asarray(spec['over'], float), np.asarray(spec['top'], float), float(spec['fade']), float(spec['inside'])
    require(radius.ndim == 2 and radius.min() > 0 and len(over) == len(top) == radius.shape[1] >= 8 and step > 0,
            'tuck and neck tables must cover the same circle')
    require(0 <= over.min() and over.max() <= .05 and .005 <= fade <= .06 and 0 <= inside <= .01,
            'tuck needs over from 0 to 0.05, fade from 0.005 to 0.06 and inside from 0 to 0.01')
    away, low, high, share = around(points, np.asarray(neck['centre'], float), len(over))
    at = lambda table: table[low] * (1 - share) + table[high] * share
    level = np.clip((points[:, 2] - base) / step, 0, len(radius) - 1)
    floor = np.minimum(level.astype(int), len(radius) - 2)
    rise = level - floor
    ring = lambda row: radius[row, low] * (1 - share) + radius[row, high] * share
    skin = ring(floor) * (1 - rise) + ring(floor + 1) * rise
    distance = np.linalg.norm(away, axis=1)
    stub = at(over)
    reach = np.maximum(2.2 * stub, .01)
    ease = lambda v: (lambda s: s * s * (3 - 2 * s))(np.clip(v, 0, 1))
    push = (stub + inside) / (1 - ease(stub / reach)) * np.clip(stub / .002, 0, 1)
    push = push * (1 - ease((distance - skin) / reach)) * (1 - ease((points[:, 2] - at(top)) / fade))
    out = points.copy()
    out[:, :2] -= away * (np.minimum(push, distance * .8) / np.maximum(distance, 1e-9))[:, None]
    return out


def patch(mesh, points, normal, row):
    """Close holes: every patch moves vertices and triangles that no view of the head shows. `vertices` are only used by
    `faces` (checked), so nothing visible changes."""
    uv, faces = mesh['uv'].copy(), mesh['faces'].astype(int).copy()
    points, normal, used, placed = points.copy(), normal.copy(), set(), set()
    for item in row['patches']:
        vertices, chosen = np.asarray(item['vertices'], int), np.asarray(item['faces'], int)
        corners = np.asarray(item['corners'], int)
        require(len(set(item['vertices'])) == len(vertices) and len(set(item['faces'])) == len(chosen) == len(corners)
                and corners.min() >= 0 and corners.max() < len(vertices), 'patch lists differ')
        require(not used & set(item['faces']), 'two patches use one triangle')
        require(not placed & set(item['vertices']), 'two patches use one vertex')
        used |= set(item['faces']); placed |= set(item['vertices'])
        touched = np.isin(mesh['faces'], vertices).any(1)
        touched[list(used)] = False
        require(not touched.any(), 'a patch vertex belongs to a triangle outside the patch')
        place, chart = np.asarray(item['position'], float), np.asarray(item['uv'], float)
        require(place.shape == (len(vertices), 3) and chart.shape == (len(vertices), 2) and 0 <= chart.min()
                and chart.max() <= 1, 'patch needs a position and a UV inside the texture for every vertex')
        points[vertices], uv[vertices] = place, chart
        faces[chosen] = vertices[corners]
        local = np.zeros((len(points), 3))
        cross = np.cross(points[faces[chosen, 1]] - points[faces[chosen, 0]], points[faces[chosen, 2]] - points[faces[chosen, 0]])
        for k in range(3):
            np.add.at(local, faces[chosen, k], cross)
        normal[vertices] = local[vertices] / np.maximum(np.linalg.norm(local[vertices], axis=1, keepdims=True), 1e-20)
    return points, normal, uv, faces, np.array(sorted(used), int)


def corner_normals(points, faces):
    cross = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
    total = np.zeros_like(points)
    for k in range(3):
        np.add.at(total, faces[:, k], cross)
    # Vertices split at UV seams share a position: sum them so the seam stays smooth.
    _, group = np.unique(np.round(points, 6), axis=0, return_inverse=True)
    joined = np.zeros((group.max() + 1, 3))
    np.add.at(joined, group.ravel(), total)
    return joined[group.ravel()] / np.maximum(np.linalg.norm(joined[group.ravel()], axis=1, keepdims=True), 1e-20)


def relight(points, normal, faces):
    """Turn round the authored normals that point into the head: such a vertex draws a dark spot. Where a normal opposes
    the triangles that use it, the smooth geometric normal replaces it, or the triangles' own where a thin edge makes the
    smooth one oppose them too. All other normals stay as authored."""
    cross = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
    own = np.zeros_like(points)
    for k in range(3):
        np.add.at(own, faces[:, k], cross)
    size = np.linalg.norm(own, axis=1)
    own /= np.maximum(size, 1e-20)[:, None]
    smooth = corner_normals(points, faces)
    smooth = np.where((np.einsum('ij,ij->i', smooth, own) > .3)[:, None], smooth, own)
    wrong = (size > 1e-12) & (np.einsum('ij,ij->i', normal, own) < 0)
    return np.where(wrong[:, None], smooth, normal)


def relink(data, out, node, raw, start, faces, reused):
    """Write changed triangles to the face table and to the index list the game draws from, and cut their neighbours."""
    counts, offsets = (struct.unpack_from('<III', data, node + field) for field in (0x204, 0x210))
    require(counts[1] == offsets[1] == 1, 'one index list expected')
    count = struct.unpack_from('<I', data, HEAD + counts[0])[0]
    place = HEAD + raw + struct.unpack_from('<I', data, HEAD + offsets[0])[0]
    require(count == 3 * len(faces) and np.array_equal(np.frombuffer(data, '<u2', count, place),
            np.ndarray((len(faces), 3), '<u2', data, start + 26, (32, 2)).ravel()), 'index list differs from the face table')
    out[place:place + 2 * count] = faces.astype('<u2').tobytes()
    np.ndarray((len(faces), 3), '<u2', out, start + 26, (32, 2))[:] = faces
    beside = np.ndarray((len(faces), 3), '<i2', out, start + 20, (32, 2))
    beside[np.isin(beside, reused)] = -1
    beside[reused] = -1


def material(out, node, name, wanted):
    """Bind the game's own matte head material. A head that names itself there has no such file, and the shader then reads
    a palette colour's partial transparency as metal: light hair turns dark and shiny."""
    require(wanted == {'m': 'oldm_head', 'f': 'oldf_head'}.get(name[1]), 'the material is oldm_head or oldf_head, by sex')
    old = bytes(out[node + MATERIAL:node + MATERIAL + 64]).split(b'\0')[0].decode('ascii').lower()
    require(old in ('', 'null', name, wanted), f'{name} already uses the material {old}')
    out[node + MATERIAL:node + MATERIAL + 64] = wanted.encode().ljust(64, b'\0')


def normalize(data, name, row, necks=None):
    rotation, scale, offset = similarity(row)
    node, mesh = mesh_node(data, name)
    raw = struct.unpack_from('<I', data, 4)[0]
    out = bytearray(data)
    source, faces = mesh['position'].astype(float), mesh['faces'].astype(int)
    points = scale * source @ rotation.T + offset
    normal = mesh['normal'].astype(float) @ rotation.T
    for bend in (lambda p, n: collar(p, n, row['collar'])) if 'collar' in row else None, \
                (lambda p, n: tuck(p, row['tuck'], (necks or {})[name[:4]])) if 'tuck' in row else None:
        if bend is None:
            continue
        straight, points = points, bend(points, normal)
        moved = np.linalg.norm(points - straight, axis=1) > 1e-7
        # Carry the authored normals through the bend by the change of the geometric normal.
        shifted = normal + corner_normals(points, faces) - corner_normals(straight, faces)
        shifted /= np.maximum(np.linalg.norm(shifted, axis=1, keepdims=True), 1e-9)
        normal = np.where(moved[:, None], shifted, normal)
    chart, reused = mesh['uv'], np.zeros(0, int)
    if 'patches' in row:
        points, normal, chart, faces, reused = patch(mesh, points, normal, row)
    normal = relight(points, normal, faces)
    points = points.astype('<f4')

    def put(field, values):
        pointer = struct.unpack_from('<I', data, node + field)[0]
        if pointer != 0xffffffff:
            blob = np.asarray(values, '<f4').tobytes()
            out[HEAD + raw + pointer:HEAD + raw + pointer + len(blob)] = blob
    put(0x22c, points)
    put(0x244, normal)
    if len(reused):
        require('tangent' not in mesh, 'patches need a mesh without tangents')
        put(0x234, chart)
    if 'tangent' in mesh:
        put(0x258, mesh['tangent'].astype(float) @ rotation.T)
    start = HEAD + struct.unpack_from('<I', data, node + 0x78)[0]
    exact = points.astype(float)
    cross = np.cross(exact[faces[:, 1]] - exact[faces[:, 0]], exact[faces[:, 2]] - exact[faces[:, 0]])
    length = np.linalg.norm(cross, axis=1)
    old = np.ndarray((len(faces), 4), '<f4', data, start, (32, 4)).astype(float)
    plane = np.where(length[:, None] > 1e-14, cross / np.maximum(length, 1e-20)[:, None], old[:, :3] @ rotation.T)
    planes = np.ndarray((len(faces), 4), '<f4', out, start, (32, 4))
    planes[:, :3] = plane
    planes[:, 3] = -np.einsum('ij,ij->i', plane, exact[faces[:, 0]])
    if 'material' in row:
        material(out, node, name, row['material'])
    if len(reused):
        relink(data, out, node, raw, start, faces, reused)
    low, high, mean = exact.min(0), exact.max(0), exact.mean(0)
    radius = float(np.linalg.norm(exact - mean, axis=1).max())
    struct.pack_into('<10f', out, node + MESH_BOUNDS, *low, *high, radius, *mean)
    struct.pack_into('<7f', out, HEAD + MODEL_BOUNDS, *low, *high, float(np.linalg.norm(high - low) / 2))
    result = bytes(out)
    require(len(result) == len(data), 'length changed')
    again = decode(result, name, require_tangents=False)[0]
    require(np.array_equal(again['faces'], faces) and np.allclose(again['uv'], chart, atol=1e-6), 'faces or UVs differ')
    return result


def rows(plan):
    value = json.loads(Path(plan).read_text(encoding='utf-8'))
    require(value.get('kind') == 'SRN-head-normalization' and value.get('schemaVersion') == 1, 'Unknown plan')
    names = [row['head'] for row in value['heads']]
    require(len(set(names)) == len(names), 'A head appears twice')
    return value['heads'], value.get('necks')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('apply', 'check'))
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--heads', type=Path, default=ROOT / 'srn_head')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(argv)
    heads, necks = rows(args.plan)
    if args.command == 'check':
        known = [r for r in heads if r.get('sha256')]
        wrong = [r['head'] for r in known if sha256((args.heads / f"{r['head']}.mdl").read_bytes()) != r['sha256']]
        print(f"{len(known) - len(wrong)} heads match" + (f"; differ: {', '.join(wrong)}" if wrong else '')
              + (f"; not compared, no sha256 in the plan: {len(heads) - len(known)}" if len(known) < len(heads) else ''))
        return 1 if wrong else 0
    require(args.output is not None, 'apply needs --output')
    args.output.mkdir(parents=True, exist_ok=False)
    for row in heads:
        source = (args.heads / f"{row['head']}.mdl").read_bytes()
        require(sha256(source) == row['fromSHA256'], f"{row['head']}: source is not the plan's fromSHA256")
        result = normalize(source, row['head'], row, necks)
        require(row.get('sha256') in (None, sha256(result)), f"{row['head']}: result differs from the plan's sha256")
        (args.output / f"{row['head']}.mdl").write_bytes(result)
    print(f'{len(heads)} heads written to {args.output}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
