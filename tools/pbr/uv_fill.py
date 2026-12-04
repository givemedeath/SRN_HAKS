"""Give texture coordinates to the meshes of ASCII models that draw a texture without any (docs/pbr/plan.md, Checks per
family): a material's maps are read through the coordinates a mesh has, so a mesh with none keeps its texture flat.

Two ways, chosen per texture by the caller:

- `box`: a tiling picture (metal, wood, stone). Each face is projected along the axis its normal is nearest, at one
  scale on both axes: the texel density of the sibling meshes in the model that draw the same picture with their own
  coordinates (their median), else the whole picture across the mesh's longest side. A face whose (u, v) axes, seen
  from outside, would show the picture mirrored has its u turned (the -x, +y and -z sides), so no side is mirrored and
  every face's tangents keep one handedness (review of PR 220).
- `pin`: an atlas (a hull or a label laid out for other meshes). Every face takes its own small triangle a quarter
  texel across at one point of the picture (its own three coordinates, so no two faces share a render vertex and
  average their tangents), the opaque texel nearest its median colour in a quiet, wholly opaque
  neighbourhood: the mesh keeps one plain colour of the atlas, and its faces keep an area in the picture, which the
  client's tangents need (a triangle of three equal coordinates has none).

A mesh with no area (every corner at one point) is given one coordinate: there is nothing to see on it. A mesh whose
coordinates give no face an area in the picture (every corner at one texel, as `tverts 1`) counts as having none: its
maps have no direction to be read along (review of PR 220). Such a mesh keeps every corner's own coordinate (often one
colour of an atlas, sometimes a line across it): each face takes its own three, one moved `ONE_POINT_SPAN` off the
point or line they lie on, whatever the way.

`python -m tools.pbr.uv_fill --texture NAME --way box|pin MODEL...` rewrites the models in place and prints what changed.
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np

MESHES = ('trimesh', 'skin', 'danglymesh')  # not aabb: a walkmesh is never drawn (review of PR 220)
NAMED = ('bitmap', 'texture0', 'materialname')  # as tools.pbr.check (and the client) look a mesh's texture up
PIN_SPAN = 0.25  # texels across the triangle a pinned face takes
ONE_POINT_SPAN = 1e-4  # texture units across the triangle a face of a one-point mesh takes: under a texel up to 4096 px


def require(condition, message):
    if not condition:
        raise ValueError(message)


def _box_mean(values, size=5):
    """The mean of every size x size neighbourhood (edges padded by repeating them), from a summed-area table: no
    window copies, so a 2048 px atlas needs a few full-size arrays, not one per window cell (review of PR 220)."""
    pad = size // 2
    padded = np.pad(values, ((pad, pad), (pad, pad)) + ((0, 0),) * (values.ndim - 2), mode='edge').astype(np.float64)
    table = np.zeros((padded.shape[0] + 1, padded.shape[1] + 1) + padded.shape[2:]); table[1:, 1:] = padded.cumsum(0).cumsum(1)
    height, width = values.shape[:2]
    total = table[size:size + height, size:size + width] - table[:height, size:size + width] - table[size:size + height, :width] + table[:height, :width]
    return total / (size * size)


def pin_point(picture):
    """(u, v) of the texel nearest the picture's median colour where its 5x5 neighbourhood is quietest; v counts up
    from the bottom row, as NWN's texture coordinates do. Only a texel whose whole neighbourhood is opaque is chosen,
    and the median is of the opaque texels: an atlas's see-through parts would draw the mesh see-through."""
    rgba = np.asarray(picture.convert('RGBA'), dtype=np.float64)
    rgb, alpha = rgba[..., :3], rgba[..., 3]
    height, width = rgb.shape[:2]
    opaque = alpha >= 255
    require(opaque.any(), 'The picture has no opaque texel to pin to')
    median = np.median(rgb[opaque], axis=0)
    variance = np.maximum(_box_mean(rgb * rgb) - _box_mean(rgb) ** 2, 0)
    quiet = np.sqrt(variance).mean(axis=-1)
    score = np.abs(rgb - median).sum(axis=-1) + 2 * quiet
    solid = _box_mean(opaque.astype(np.float64)) >= 1 - 1e-9
    score[~solid] = np.inf
    margin = min(8, height // 8), min(8, width // 8)  # off the edges, where a smaller mip level blends across the wrap
    if margin[0]:
        score[:margin[0]] = score[-margin[0]:] = np.inf
    if margin[1]:
        score[:, :margin[1]] = score[:, -margin[1]:] = np.inf
    require(np.isfinite(score).any(), 'The picture has no opaque 5x5 neighbourhood to pin to')
    row, column = np.unravel_index(int(np.argmin(score)), score.shape)
    return (column + 0.5) / width, 1 - (row + 0.5) / height, PIN_SPAN / width, PIN_SPAN / height


def _area(verts, face):
    a, b, c = (verts[index] for index in face[:3])
    return float(np.linalg.norm(np.cross(b - a, c - a))) / 2


def density(meshes):
    """Texture units a metre: the median over the faces of meshes [(verts, faces, tverts)] that have coordinates, of
    the square root of each face's area in the picture over its area in the model; None when none has any."""
    found = []
    for verts, faces, tverts in meshes:
        for face in faces:
            world = _area(verts, face)
            if world <= 1e-12 or len(face) < 7 or max(face[4:7]) >= len(tverts):
                continue
            a, b, c = (np.array(tverts[index][:2]) for index in face[4:7])
            picture = abs(float((b - a)[0] * (c - a)[1] - (b - a)[1] * (c - a)[0])) / 2
            if picture > 0:
                found.append(np.sqrt(picture / world))
    return float(np.median(found)) if found else None


def _box(verts, faces, scale):
    """(tverts, faces with their corner tverts) projecting each face along the axis its normal is nearest, `scale`
    texture units a metre on both axes, u turned where (u, v) seen from outside would be mirrored (-x, +y, -z)."""
    low = verts.min(axis=0)
    tverts, out = [], []
    for face in faces:
        a, b, c = (verts[index] for index in face[:3])
        normal = np.cross(b - a, c - a)
        axis = int(np.argmax(np.abs(normal)))
        u_axis, v_axis = [(1, 2), (0, 2), (0, 1)][axis]
        facing = np.cross(np.eye(3)[u_axis], np.eye(3)[v_axis])[axis] * np.sign(normal[axis])  # +1: (u, v) as seen from outside
        corners = []
        for index in face[:3]:
            point = (verts[index] - low) * scale
            corners.append(len(tverts)); tverts.append((float(point[u_axis] * (1 if facing >= 0 else -1)), float(point[v_axis])))
        out.append(face[:4] + corners + face[7:])
    return tverts, out


def _parse(body, keys):
    _, _, verts = _block(body, keys, 'verts')
    _, _, faces = _block(body, keys, 'faces')
    tverts = _block(body, keys, 'tverts')[2] if 'tverts' in keys else []
    return (np.array([[float(x) for x in row[:3]] for row in verts]), [[int(x) for x in row[:8]] for row in faces],
            [[float(x) for x in row[:2]] for row in tverts])


def _nodes(lines, kinds=MESHES):
    """(start, end, keys, name) of every node of `kinds` (mesh nodes by default)."""
    i = 0
    while i < len(lines):
        words = lines[i].split()
        if len(words) >= 3 and words[0].lower() == 'node' and words[1].lower() in kinds:
            end = next((j for j in range(i + 1, len(lines)) if lines[j].split()[:1] and lines[j].split()[0].lower() == 'endnode'), None)
            require(end is not None, f'Mesh node {words[2]} has no endnode')
            body = lines[i:end + 1]
            yield i, end, {b.split()[0].lower(): k for k, b in enumerate(body) if b.split()}, words[2]
            i = end + 1; continue
        i += 1


def _drawn(body, keys):
    """Whether the client draws the mesh: not `render 0`, which tools.pbr.check leaves unchecked too."""
    words = body[keys['render']].split() if 'render' in keys else []
    return not (len(words) > 1 and words[1] == '0')


def _named(body, keys):
    return {body[keys[key]].split()[1].lower() for key in NAMED if key in keys and len(body[keys[key]].split()) > 1}


def _mapped(body, keys):
    """Whether some face of the mesh has an area in the picture: coordinates that all sit on one point (or a line)
    give the client no tangents, as none do. A mesh with no area itself counts as mapped once it has a coordinate."""
    if 'tverts' not in keys or int(body[keys['tverts']].split()[1]) == 0 or 'faces' not in keys or 'verts' not in keys:
        return False
    verts, faces, tverts = _parse(body, keys)
    if sum(_area(verts, face) for face in faces) <= 1e-12:
        return True
    for face in faces:
        if len(face) < 7 or max(face[4:7]) >= len(tverts):  # a short line has no texture corners
            continue
        a, b, c = (np.array(tverts[index][:2]) for index in face[4:7])
        if abs(float((b - a)[0] * (c - a)[1] - (b - a)[1] * (c - a)[0])) > 1e-12:
            return True
    return False


def fill(text, texture, way, point=None):
    """The model text with its meshes that draw `texture` (bitmap, texture0 or materialname) and have no texture
    coordinates given them by `way` ('box', or 'pin' at `point`: (u, v, du, dv)), and the names of the meshes changed."""
    texture = texture.lower()  # _named lowers what the model says: a caller's `Crate` would match no mesh
    lines = text.split('\n'); nodes = list(_nodes(lines))
    for start, end, keys, name in _nodes(lines, ('animmesh',)):
        body = lines[start:end + 1]  # its animations keep their own copies of the coordinates: changing them is not ours
        require(not (texture in _named(body, keys) and 'faces' in keys and 'verts' in keys and _drawn(body, keys) and not _mapped(body, keys)),
                f'Animmesh {name} draws {texture} without texture coordinates: fill it by hand, its animations hold their own')
    siblings = []
    for start, end, keys, _ in nodes:
        body = lines[start:end + 1]
        if texture in _named(body, keys) and _mapped(body, keys):
            siblings.append(_parse(body, keys))
    scale = density(siblings)
    out, changed, done = [], [], 0
    for start, end, keys, name in nodes:
        out.extend(lines[done:start]); body = lines[start:end + 1]; done = end + 1
        if texture in _named(body, keys) and 'faces' in keys and 'verts' in keys and _drawn(body, keys) and not _mapped(body, keys):
            # a further channel (a lightmap's tverts1) is read through the faces' own corners unless it has its own
            # texindices: renumbering the faces would point it past its rows
            shared = [key for key in ('tverts1', 'tverts2', 'tverts3') if key in keys and 'texindices' + key[-1] not in keys]
            require(not shared, f'Mesh {name} has {", ".join(shared)} read through its faces\' corners: fill it by hand')
            body = _rewrite(body, keys, way, point, scale); changed.append(name)
        out.extend(body)
    out.extend(lines[done:])
    return '\n'.join(out), changed


def _block(body, keys, key):
    start = keys[key]; count = int(body[start].split()[1])
    return start, count, [body[start + 1 + k].split() for k in range(count)]


def _nudged(corners):
    """A face's three (u, v) corners with an area in the picture: as they are when they have one, else the third moved
    ONE_POINT_SPAN off the line the corners lie on (or the second and third off their shared point), so the colours
    the corners sample stay (review of PR 220: a line of coordinates can sample several colours)."""
    a, b, c = (np.array(corner, dtype=np.float64) for corner in corners)
    if abs(float((b - a)[0] * (c - a)[1] - (b - a)[1] * (c - a)[0])) > 1e-12:
        return [tuple(map(float, corner)) for corner in (a, b, c)]
    # the client holds coordinates as 32-bit floats: past about 512 a step of ONE_POINT_SPAN is under four float steps
    # (past 2048, none at all), so the nudge grows to four of them there (unchanged below)
    span = max(ONE_POINT_SPAN, 4 * float(np.spacing(np.float32(max(abs(float(x)) for x in (*a, *b, *c))))))
    along = b - a if np.linalg.norm(b - a) >= np.linalg.norm(c - a) else c - a
    if np.linalg.norm(along) <= 1e-12:
        return [(float(a[0]), float(a[1])), (float(a[0]) + span, float(a[1])), (float(a[0]), float(a[1]) + span)]
    normal = np.array([-along[1], along[0]]) / np.linalg.norm(along) * span
    # either way the face winds positively in the picture, as box and pin faces do: one tangent handedness throughout
    if np.linalg.norm(b - a) >= np.linalg.norm(c - a):
        c = c + normal
    else:
        b = b - normal
    return [tuple(map(float, corner)) for corner in (a, b, c)]


def _rewrite(body, keys, way, point, scale):
    indent = re.match(r'\s*', body[keys['verts']]).group(0); deeper = indent + '  '
    face_start, face_count, rows = _block(body, keys, 'faces')
    # checked on the lines as written: _parse keeps eight words, so a longer line would lose its extra ones unseen
    require(all(len(row) == 8 for row in rows), 'A face line holds three corners, a smoothing group, three texture corners and a material')
    verts, faces, old = _parse(body, keys)
    if not faces or sum(_area(verts, face) for face in faces) <= 1e-12:
        tverts, faces = [(0.0, 0.0)], [face[:4] + [0, 0, 0] + face[7:] for face in faces]
    elif old:  # coordinates on one point or a line: keep every corner's own, nudged to give each face an area
        tverts = [corner for face in faces for corner in _nudged([old[min(i, len(old) - 1)][:2] for i in face[4:7]])]
        faces = [face[:4] + [3 * k, 3 * k + 1, 3 * k + 2] + face[7:] for k, face in enumerate(faces)]
    elif way == 'box':
        longest = float((verts.max(axis=0) - verts.min(axis=0)).max())
        tverts, faces = _box(verts, faces, scale if scale else 1 / max(longest, 1e-6))
    else:
        require(point is not None and len(point) == 4, 'Pinning needs the point of the picture and its texel size')
        u, v, du, dv = point
        # each face its own three coordinates, as box does: faces sharing a corner in the same slot would otherwise
        # share one render vertex, and the client would average their tangents, which can point opposite ways
        tverts = [(u, v), (u + du, v), (u, v + dv)] * len(faces)
        faces = [face[:4] + [3 * k, 3 * k + 1, 3 * k + 2] + face[7:] for k, face in enumerate(faces)]
    face_lines = [f'{deeper}{f[0]} {f[1]} {f[2]}  {f[3]}  {f[4]} {f[5]} {f[6]}  {f[7]}' for f in faces]
    # nine digits: six would round a ONE_POINT_SPAN nudge away on coordinates of 100 or more (tiled pictures)
    tvert_lines = [f'{indent}tverts {len(tverts)}'] + [f'{deeper}{u:.9g} {v:.9g} 0' for u, v in tverts]
    drop = set()  # the old `tverts N` block: none, or every row on one point
    if 'tverts' in keys:
        start, count, _ = _block(body, keys, 'tverts'); drop = set(range(start, start + count + 1))
    new = []
    for k, line in enumerate(body):
        if k in drop:
            continue
        if k == face_start and not face_count:  # `faces 0`: the coordinates still follow the faces
            new.append(line); new.extend(tvert_lines); continue
        if face_start < k <= face_start + face_count:
            if k == face_start + face_count:
                new.extend(face_lines); new.extend(tvert_lines)
            continue
        new.append(line)
    return new


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--texture', required=True); parser.add_argument('--way', choices=('box', 'pin'), required=True)
    parser.add_argument('--picture', type=Path, help='with pin: the texture\'s picture, for the point to pin to')
    parser.add_argument('models', nargs='+', type=Path)
    args = parser.parse_args(argv)
    point = None
    if args.way == 'pin':
        if args.picture is None:
            parser.error('--way pin needs --picture')
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from tools.tilekit import pictures
        point = pin_point(pictures.read(args.picture))
    done = []  # every model is filled before any is written: a refused one leaves the whole batch as it was
    for model in args.models:
        raw = model.read_bytes(); newline = '\r\n' if b'\r\n' in raw else '\n'
        text = raw.decode('latin-1').replace('\r\n', '\n')  # every byte round-trips: cp1252 leaves five undefined
        result, changed = fill(text, args.texture.lower(), args.way, point)
        done.append((model, result.replace('\n', newline).encode('latin-1'), changed))
    for model, data, changed in done:
        if changed:
            model.write_bytes(data)
        print(f'{model}: {len(changed)} mesh(es) {args.way}', ', '.join(changed))


if __name__ == '__main__':
    main()
