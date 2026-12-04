"""Whether a reduced model's thin walls survived the cut: a check any toolkit can run on a model it has made.

A generator's shell is remeshed into a solid and then cut down to a triangle count. Where the solid's walls are thinner
than the cut model's triangles are long, the inner and the outer skin are simplified apart and cross each other: the
rim and the thin members come out in tatters, and the shading is patchy because vertex normals end up pointing against
their faces. The Happenstance satellite dish (envkit, 2026-12-03) measured, before and after its remesh grid was made
coarser so that the walls came out thicker:

    17,092 faces: walls a third of an edge long, 574 of 25,058 edges shared by three faces or more, 21% of normals against their faces
     4,996 faces: walls as thick as an edge,       2 of  7,492,                                        0.9%

`measure` gives those numbers for any triangle mesh and `warnings` says which of them are past LIMITS. The remedy is the
toolkit's own: a coarser remesh grid, a higher triangle count, or a thicker source. Nothing here changes a model.

    python tools/thin_walls.py model.glb [more.glb ...] [--strict]

prints one line of JSON for each file; with --strict the exit code is 1 when any has a warning. A file that cannot be
read has its error as its line, and the exit code is then 2."""
import json
import struct
import sys
from pathlib import Path

import numpy as np

# Past these a model is warned about. The dish in tatters stood at 0.32, 2.3% and 21%; the same dish whole at 3,000
# triangles and more at 0.87 and over, 0.1% and under, and 1.7% and under. Six compact props (a keg, a safe, a stool)
# all stood well inside.
LIMITS = {'wallOverEdge': 0.5, 'sharedEdges': 0.01, 'normalsAgainstFaces': 0.05}
SAMPLES, NEIGHBOURS = 6000, 60
COMPONENT = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def _accessor(document, binary, index):
    accessor = document['accessors'][index]; view = document['bufferViews'][accessor['bufferView']]
    kind = np.dtype(COMPONENT[accessor['componentType']]); width = WIDTH[accessor['type']]
    start = view.get('byteOffset', 0) + accessor.get('byteOffset', 0); stride = view.get('byteStride') or kind.itemsize * width
    if stride == kind.itemsize * width:
        return np.frombuffer(binary, kind, accessor['count'] * width, start).reshape(-1, width)
    rows = np.frombuffer(binary, np.uint8, (accessor['count'] - 1) * stride + kind.itemsize * width, start)
    picked = np.lib.stride_tricks.as_strided(rows, (accessor['count'], kind.itemsize * width), (stride, 1))
    return np.ascontiguousarray(picked).view(kind).reshape(-1, width)


def _matrix(node):
    """A node's own 4x4 transform, from its `matrix` (column-major) or its translation, rotation and scale."""
    if 'matrix' in node:
        return np.array(node['matrix'], float).reshape(4, 4).T
    x, y, z, w = node.get('rotation', (0.0, 0.0, 0.0, 1.0)); found = np.eye(4)
    found[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                              [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(node.get('scale', (1.0, 1.0, 1.0)), float)
    found[:3, 3] = node.get('translation', (0.0, 0.0, 0.0))
    return found


def _placed(document):
    """[(mesh index, 4x4 transform)]: each mesh where each node of the scene puts it, once for every node that shows
    it. A file without nodes, or whose nodes show no mesh, has each mesh once as it is."""
    nodes = document.get('nodes', []); found = []
    scenes = document.get('scenes', [])
    roots = scenes[document.get('scene', 0)].get('nodes', []) if scenes else sorted(set(range(len(nodes))) - {child for node in nodes for child in node.get('children', [])})
    pending = [(index, np.eye(4)) for index in roots]; seen = 0
    while pending:
        index, above = pending.pop(); node = nodes[index]; here = above @ _matrix(node); seen += 1
        if seen > 100000:
            raise ValueError('The nodes of the model go round in a ring')
        if 'mesh' in node:
            found.append((node['mesh'], here))
        pending += [(child, here) for child in node.get('children', [])]
    return found or [(index, np.eye(4)) for index in range(len(document.get('meshes', [])))]


def read_glb(path):
    """(vertices, faces, normals or None) of every triangle primitive in a binary glTF, each where the scene's nodes put
    it: two meshes that stand apart in the scene are measured apart, not welded where their own spaces happen to meet
    (review, 2026-12-04)."""
    data = Path(path).read_bytes()
    if data[:4] != b'glTF':
        raise ValueError('Binary glTF required: ' + str(path))
    length, _ = struct.unpack_from('<II', data, 12); document = json.loads(data[20:20 + length]); offset = 20 + length
    size, _ = struct.unpack_from('<II', data, offset); binary = data[offset + 8:offset + 8 + size]
    vertices, faces, normals, total = [], [], [], 0
    for index, placing in _placed(document):
        turn = placing[:3, :3]; mirrored = np.linalg.det(turn) < 0
        for primitive in document['meshes'][index]['primitives']:
            if primitive.get('mode', 4) != 4:
                continue
            points = _accessor(document, binary, primitive['attributes']['POSITION']).astype(float)
            rows = (_accessor(document, binary, primitive['indices']).astype(int).reshape(-1, 3) if 'indices' in primitive
                    else np.arange(len(points)).reshape(-1, 3))
            normal = primitive['attributes'].get('NORMAL')
            if mirrored:  # a mirroring node turns its faces round, as the format has it
                rows = rows[:, ::-1]
            vertices.append(points @ turn.T + placing[:3, 3]); faces.append(rows + total); total += len(points)
            # A normal is carried by the inverse transpose, so it stays square to its face under an uneven scale.
            normals.append(None if normal is None else _accessor(document, binary, normal).astype(float) @ np.linalg.inv(turn))
    if not faces:
        raise ValueError('The model holds no triangles: ' + str(path))
    return np.concatenate(vertices), np.concatenate(faces), (None if any(one is None for one in normals) else np.concatenate(normals))


def measure(vertices, faces, normals=None, *, samples=SAMPLES, seed=0):
    """What the cut did to a mesh's walls. Vertices at one place count as one, as a model split along its texture seams
    needs.

    faces, edges: how many, once faces with two corners at one place are dropped.
    openEdges: edges with one face (a hole or a border).
    pieces: how many separate pieces the faces make, and `looseFaces`, the faces outside the largest. A model made as
        one solid has one piece; more are scraps the generator left beside it. No limit is set on these here, since a
        model may be several parts by design.
    sharedEdges: edges with three faces or more (two skins touching), and `sharedEdgeShare`, their share of the edges.
    wallOverEdge: the median wall thickness over the median edge length, or None where no wall is found (a solid with
        nothing thin). Under 1 the triangles are longer than the walls are thick. A wall is measured from a face to
        the nearest face behind it that looks the other way, over `samples` faces.
    normalsAgainstFaces: the share of faces whose own corner normals point against them, or None without normals."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    vertices = np.asarray(vertices, float); faces = np.asarray(faces, int)
    span = float(np.linalg.norm(vertices.max(0) - vertices.min(0)))
    if not span > 0:
        raise ValueError('The mesh has no size')
    _, welded = np.unique(np.round(vertices / (span * 1e-6)).astype(np.int64), axis=0, return_inverse=True); welded = welded.ravel()
    corners = welded[faces]; whole = (corners[:, 0] != corners[:, 1]) & (corners[:, 1] != corners[:, 2]) & (corners[:, 0] != corners[:, 2])
    corners = corners[whole]
    if not len(corners):
        raise ValueError('The mesh has no whole faces')
    edges = np.sort(np.concatenate([corners[:, [0, 1]], corners[:, [1, 2]], corners[:, [2, 0]]]), 1)
    unique, counts = np.unique(edges, axis=0, return_counts=True)
    order = np.argsort(welded, kind='stable'); points = vertices[order][np.searchsorted(welded[order], np.arange(welded.max() + 1))]
    triangles = points[corners]; facing = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    facing /= np.linalg.norm(facing, axis=1, keepdims=True) + 1e-30
    middles = triangles.mean(1); tree = cKDTree(middles)
    chosen = np.random.default_rng(seed).choice(len(middles), min(samples, len(middles)), replace=False)
    distances, near = tree.query(middles[chosen], k=min(NEIGHBOURS, len(middles)))
    distances, near = np.atleast_2d(distances), np.atleast_2d(near); walls = []
    for row, face in enumerate(chosen):
        behind = (facing[near[row]] @ facing[face] < -0.5) & ((middles[near[row]] - middles[face]) @ facing[face] < 0)
        if behind.any():
            walls.append(distances[row][behind][0])
    edge = float(np.median(np.linalg.norm(points[unique[:, 0]] - points[unique[:, 1]], axis=1)))
    against = None
    if normals is not None:
        own = np.asarray(normals, float)[faces[whole]].mean(1)
        against = round(float(((own * facing).sum(1) < 0).mean()), 4)
    shared = int((counts > 2).sum()); places = int(welded.max()) + 1
    _, piece = connected_components(coo_matrix((np.ones(len(unique)), (unique[:, 0], unique[:, 1])), shape=(places, places)), directed=False)
    sizes = np.bincount(piece[corners[:, 0]])
    return {'faces': int(len(corners)), 'edges': int(len(unique)), 'openEdges': int((counts == 1).sum()), 'sharedEdges': shared,
            'pieces': int((sizes > 0).sum()), 'looseFaces': int(sizes.sum() - sizes.max()),
            'sharedEdgeShare': round(shared / len(unique), 4),
            'wallOverEdge': round(float(np.median(walls)) / edge, 3) if len(walls) >= max(10, 0.02 * len(chosen)) else None,
            'normalsAgainstFaces': against}


def warnings(measured, limits=None):
    """What is past the limits, each as a sentence that says what it means; nothing where the model is sound."""
    unknown = sorted(set(limits or {}) - set(LIMITS))
    if unknown:  # the share's limit is `sharedEdges`, not the measure's own name: a misnamed limit would leave the default in force
        raise ValueError(f'Unknown limits {unknown}: the limits are {sorted(LIMITS)}')
    limits = {**LIMITS, **(limits or {})}; found = []
    ratio = measured['wallOverEdge']
    if ratio is not None and ratio < limits['wallOverEdge']:
        found.append(f"walls are {ratio:.2f} of an edge thick (under {limits['wallOverEdge']}): the cut is likely to have crossed the two skins")
    if measured['sharedEdgeShare'] > limits['sharedEdges']:
        found.append(f"{measured['sharedEdges']} edges are shared by three faces or more ({measured['sharedEdgeShare']:.1%} of them, "
                     f"over {limits['sharedEdges']:.0%}): two skins touch or cross")
    against = measured['normalsAgainstFaces']
    if against is not None and against > limits['normalsAgainstFaces']:
        found.append(f"{against:.1%} of faces have normals pointing against them (over {limits['normalsAgainstFaces']:.0%}): the shading will be patchy")
    return found


def check(path, limits=None):
    """{..measure, 'warnings': [...]} of a binary glTF."""
    measured = measure(*read_glb(path))
    return {**measured, 'warnings': warnings(measured, limits)}


def main(argv=None):
    arguments = list(sys.argv[1:] if argv is None else argv); strict = '--strict' in arguments
    paths = [one for one in arguments if one != '--strict']
    if not paths:
        print(__doc__); return 2
    warned = failed = False
    for path in paths:
        try:
            found = check(path)
        except (OSError, ValueError, KeyError, IndexError, struct.error) as error:  # one unreadable file does not stop the rest
            print(json.dumps({'model': str(path), 'error': f'{type(error).__name__}: {error}'}), flush=True); failed = True; continue
        warned = warned or bool(found['warnings'])
        print(json.dumps({'model': str(path), **found}), flush=True)
    return 2 if failed else 1 if strict and warned else 0


if __name__ == '__main__':
    sys.exit(main())
