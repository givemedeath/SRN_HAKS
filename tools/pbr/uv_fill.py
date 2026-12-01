"""Give texture coordinates to the meshes of ASCII models that draw a texture without any (docs/pbr/plan.md, Checks per
family): a material's maps are read through the coordinates a mesh has, so a mesh with none keeps its texture flat.

Two ways, chosen per texture by the caller:

- `box`: a tiling picture (metal, wood, stone). Each face is projected along the axis its normal is nearest, and the
  picture spans the mesh's extent on the other two axes, as the sibling meshes of these models map theirs (one picture
  across the piece).
- `pin`: an atlas (a hull or a label laid out for other meshes). Every corner takes one point of the picture, the
  texel nearest its median colour in a quiet neighbourhood, so the mesh keeps one plain colour of the atlas and its
  maps' one texel, instead of showing parts of the layout.

`python -m tools.pbr.uv_fill --texture NAME --way box|pin MODEL...` rewrites the models in place and prints what changed.
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np

MESHES = ('trimesh', 'skin', 'danglymesh', 'aabb')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin_point(picture):
    """(u, v) of the texel nearest the picture's median colour where its 5x5 neighbourhood is quietest; v counts up
    from the bottom row, as NWN's texture coordinates do. Only a texel whose whole neighbourhood is opaque is chosen,
    and the median is of the opaque texels: an atlas's see-through parts would draw the mesh see-through."""
    rgba = np.asarray(picture.convert('RGBA'), dtype=np.float32)
    rgb, alpha = rgba[..., :3], rgba[..., 3]
    height, width = rgb.shape[:2]
    opaque = alpha >= 255
    require(opaque.any(), 'The picture has no opaque texel to pin to')
    median = np.median(rgb[opaque], axis=0)
    pad = np.pad(rgb, ((2, 2), (2, 2), (0, 0)), mode='edge')
    windows = np.lib.stride_tricks.sliding_window_view(pad, (5, 5), axis=(0, 1))
    quiet = windows.std(axis=(-2, -1)).mean(axis=-1)
    score = np.abs(rgb - median).sum(axis=-1) + 2 * quiet
    solid = np.lib.stride_tricks.sliding_window_view(np.pad(opaque, 2, mode='edge'), (5, 5)).all(axis=(-2, -1))
    score[~solid] = np.inf
    require(np.isfinite(score).any(), 'The picture has no opaque 5x5 neighbourhood to pin to')
    row, column = np.unravel_index(int(np.argmin(score)), score.shape)
    return (column + 0.5) / width, 1 - (row + 0.5) / height


def _box(verts, faces):
    """(tverts, faces with their corner tverts) projecting each face along the axis its normal is nearest."""
    low, extent = verts.min(axis=0), np.maximum(verts.max(axis=0) - verts.min(axis=0), 1e-6)
    tverts, out = [], []
    for face in faces:
        a, b, c = (verts[index] for index in face[:3])
        normal = np.cross(b - a, c - a)
        axis = int(np.argmax(np.abs(normal)))
        u_axis, v_axis = [(1, 2), (0, 2), (0, 1)][axis]
        corners = []
        for index in face[:3]:
            point = (verts[index] - low) / extent
            corners.append(len(tverts)); tverts.append((float(point[u_axis]), float(point[v_axis])))
        out.append(face[:4] + corners + face[7:])
    return tverts, out


def fill(text, texture, way, point=None):
    """The model text with its meshes that draw `texture` (bitmap or texture0) and have no texture coordinates given
    them by `way` ('box' or 'pin' at `point`), and the names of the meshes changed."""
    lines = text.split('\n'); out, changed, i = [], [], 0
    while i < len(lines):
        line = lines[i]; words = line.split()
        if len(words) >= 3 and words[0].lower() == 'node' and words[1].lower() in MESHES:
            end = next(j for j in range(i + 1, len(lines)) if lines[j].split()[:1] and lines[j].split()[0].lower() == 'endnode')
            body = lines[i:end + 1]
            keys = {b.split()[0].lower(): k for k, b in enumerate(body) if b.split()}
            named = {body[keys[key]].split()[1].lower() for key in ('bitmap', 'texture0') if key in keys and len(body[keys[key]].split()) > 1}
            has_uv = 'tverts' in keys and int(body[keys['tverts']].split()[1]) > 0
            if texture in named and 'faces' in keys and 'verts' in keys and not has_uv:
                body = _rewrite(body, keys, way, point); changed.append(words[2])
            out.extend(body); i = end + 1; continue
        out.append(line); i += 1
    return '\n'.join(out), changed


def _block(body, keys, key):
    start = keys[key]; count = int(body[start].split()[1])
    return start, count, [body[start + 1 + k].split() for k in range(count)]


def _rewrite(body, keys, way, point):
    indent = re.match(r'\s*', body[keys['verts']]).group(0); deeper = indent + '  '
    _, _, verts = _block(body, keys, 'verts')
    face_start, face_count, faces = _block(body, keys, 'faces')
    verts = np.array([[float(x) for x in row[:3]] for row in verts]); faces = [[int(x) for x in row[:8]] for row in faces]
    require(all(len(face) == 8 for face in faces), 'A face line holds three corners, a smoothing group, three texture corners and a material')
    if way == 'box':
        tverts, faces = _box(verts, faces)
    else:
        require(point is not None, 'Pinning needs the point of the picture')
        tverts, faces = [point], [face[:4] + [0, 0, 0] + face[7:] for face in faces]
    face_lines = [f'{deeper}{f[0]} {f[1]} {f[2]}  {f[3]}  {f[4]} {f[5]} {f[6]}  {f[7]}' for f in faces]
    tvert_lines = [f'{indent}tverts {len(tverts)}'] + [f'{deeper}{u:.6g} {v:.6g} 0' for u, v in tverts]
    drop = set()
    if 'tverts' in keys:  # a `tverts 0` line
        drop.add(keys['tverts'])
    new = []
    for k, line in enumerate(body):
        if k in drop:
            continue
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
        require(args.picture is not None, '--way pin needs --picture')
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from tools.tilekit import pictures
        point = pin_point(pictures.read(args.picture))
    for model in args.models:
        raw = model.read_bytes(); newline = '\r\n' if b'\r\n' in raw else '\n'
        text = raw.decode('cp1252').replace('\r\n', '\n')
        result, changed = fill(text, args.texture.lower(), args.way, point)
        if changed:
            model.write_bytes(result.replace('\n', newline).encode('cp1252'))
        print(f'{model}: {len(changed)} mesh(es) {args.way}', ', '.join(changed))


if __name__ == '__main__':
    main()
