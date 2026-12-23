"""Turn, scale and place published heads by editing the native MDL in place.

A row is a similarity transform about the head_g origin: p' = scale * R @ p + translation. Only the numbers that depend on
position change (positions, normals, tangents, face planes, bounds); names, UVs, faces, materials and every other byte stay
as published, so no compiler is involved and a rerun gives the same bytes. An optional collar, applied after the
similarity, tapers a flared neck rim onto the body's neck.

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


def normalize(data, name, row):
    rotation, scale, offset = similarity(row)
    node, mesh = mesh_node(data, name)
    raw = struct.unpack_from('<I', data, 4)[0]
    out = bytearray(data)
    source, faces = mesh['position'].astype(float), mesh['faces'].astype(int)
    points = scale * source @ rotation.T + offset
    normal = mesh['normal'].astype(float) @ rotation.T
    if 'collar' in row:
        straight, points = points, collar(points, normal, row['collar'])
        moved = np.linalg.norm(points - straight, axis=1) > 1e-7
        # Carry the authored normals through the bend by the change of the geometric normal.
        shifted = normal + corner_normals(points, faces) - corner_normals(straight, faces)
        shifted /= np.maximum(np.linalg.norm(shifted, axis=1, keepdims=True), 1e-9)
        normal = np.where(moved[:, None], shifted, normal)
    points = points.astype('<f4')

    def put(field, values):
        pointer = struct.unpack_from('<I', data, node + field)[0]
        if pointer != 0xffffffff:
            blob = np.asarray(values, '<f4').tobytes()
            out[HEAD + raw + pointer:HEAD + raw + pointer + len(blob)] = blob
    put(0x22c, points)
    put(0x244, normal)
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
    low, high, mean = exact.min(0), exact.max(0), exact.mean(0)
    radius = float(np.linalg.norm(exact - mean, axis=1).max())
    struct.pack_into('<10f', out, node + MESH_BOUNDS, *low, *high, radius, *mean)
    struct.pack_into('<7f', out, HEAD + MODEL_BOUNDS, *low, *high, float(np.linalg.norm(high - low) / 2))
    result = bytes(out)
    require(len(result) == len(data), 'length changed')
    again = decode(result, name, require_tangents=False)[0]
    require(np.array_equal(again['faces'], mesh['faces']) and np.array_equal(again['uv'], mesh['uv']), 'faces or UVs changed')
    return result


def rows(plan):
    value = json.loads(Path(plan).read_text(encoding='utf-8'))
    require(value.get('kind') == 'SRN-head-normalization' and value.get('schemaVersion') == 1, 'Unknown plan')
    names = [row['head'] for row in value['heads']]
    require(len(set(names)) == len(names), 'A head appears twice')
    return value['heads']


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('apply', 'check'))
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--heads', type=Path, default=ROOT / 'srn_head')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(argv)
    if args.command == 'check':
        wrong = [r['head'] for r in rows(args.plan) if sha256((args.heads / f"{r['head']}.mdl").read_bytes()) != r['sha256']]
        print(f"{len(rows(args.plan)) - len(wrong)} heads match" + (f"; differ: {', '.join(wrong)}" if wrong else ''))
        return 1 if wrong else 0
    require(args.output is not None, 'apply needs --output')
    args.output.mkdir(parents=True, exist_ok=False)
    for row in rows(args.plan):
        source = (args.heads / f"{row['head']}.mdl").read_bytes()
        require(sha256(source) == row['fromSHA256'], f"{row['head']}: source is not the plan's fromSHA256")
        result = normalize(source, row['head'], row)
        require(row.get('sha256') in (None, sha256(result)), f"{row['head']}: result differs from the plan's sha256")
        (args.output / f"{row['head']}.mdl").write_bytes(result)
    print(f'{len(rows(args.plan))} heads written to {args.output}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
