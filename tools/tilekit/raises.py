"""A merged tileset's legacy raised tiles rebuilt for a lower raise (srx01, 2026-12-07: 15 m to 3 m).

srx01's height step is 1 m and the Toolset's raise tool lifts ground at most three steps, so a raise the Toolset can
paint stands 3 m up. The source sets' cliffs, stairs, raised streets and the fences and walls along a cliff stand 15 m
up. Each is rebuilt here under a model of its own (`<prefix><tile>`, in the merged pack), from the source tile's
uncompiled model, by moving every point down (`lowered`):

- on top of the raise (the source's height or more): down by the difference, so whatever stands there keeps its size;
- on the low ground (below `keep` metres): where it is, so a fence or wall running up to the cliff keeps its height;
- a cliff face or a stair (a mesh that spans the low ground and the top, or any mesh of a stair tile), and anything
  else between: squeezed into the new height. A stair's treads are snapped to `riser` metres, so its steps are steps.

A squeezed face keeps its texture's density where its texture runs with height (each texture axis is fitted against
height across the mesh). The walkmesh is moved the same way and lights with it. The source tile's corners, crossers,
minimap and groups stay; the merge gives the tile its new model and its corners the new height (`merge`, the spec's
`raises`).

spec: {set, pack, prefix, from (metres the source tiles rise), to (metres they rise now), keep, riser, low (the source
tiles' low ground, metres: 0.2 without it), tiles: [{tile,
model (the source model), kind: cliff | fence | wall | stair | street | block (squeezed whole)}], edges: [{model, name}]
(the border's edge pieces from a raised corner down to a low one, rebuilt the same way and named by the edge table),
offPalette: [group] (the rebuilt groups the Toolset cannot paint: it places only tiles that rise one step inside
themselves, so 3 m pieces are laid by tools that write the area, or by hand), retired: {tiles, groups, reason}}:
retired tiles are left as they were, at their source height, off the palette."""
import hashlib
import json
from pathlib import Path

import numpy as np

from . import geometry, require
from .ramps import SPOTS, _find, _local, _number, _renamed, forget

def name_of(spec, tile):
    return f'{spec["prefix"]}{tile:04d}'


def squeeze(z, high, low=0.2):
    """A height on a face or stair: the band from the low ground to the source's top squeezed into the new raise."""
    top = low + high['from']
    if z <= low:
        return z
    if z >= top:
        return z - (high['from'] - high['to'])
    return low + (z - low) * high['to'] / high['from']


def lowered(text, name, spec, kind):
    """(the rebuilt tile's uncompiled model, its walkmesh file) from the source tile's uncompiled model."""
    from tools.envkit import tile
    high = {'from': float(spec['from']), 'to': float(spec['to'])}; drop = high['from'] - high['to']; keep = float(spec['keep']); riser = float(spec['riser'])
    low = float(spec.get('low', 0.2))  # the source tiles' low ground
    lines, root, nodes = geometry.parse(text); moves = geometry.placed(nodes); back = _local(nodes)
    require(sum(node.kind.lower() == 'aabb' for node in nodes) <= 1, f'{root} has more than one walkmesh')
    root_node = next(node for node in nodes if node.name.lower() == root.lower())
    require(not any(abs(value) > 1e-9 for value in root_node.position) and not root_node.orientation[3], f'{root}: its root is moved or turned')
    stair = kind == 'stair'; whole = kind == 'block'  # a block: one mass from the low ground to the top, squeezed whole

    def moved(point, face_mesh):
        x, y, z = point
        if face_mesh or stair or whole:
            new = squeeze(z, high, low)
            if stair and low < new < low + high['to'] - 1e-6 and not face_mesh:
                new = low + round((new - low) / riser) * riser
            return (x, y, new)
        if z >= high['from'] + low - 0.25:  # on top of the raise
            return (x, y, z - drop)
        if z <= keep:  # on the low ground: a fence or wall running up to the cliff keeps its height
            return (x, y, z)
        return (x, y, squeeze(z, high, low))

    replaced, walk = {}, None
    for node in nodes:
        kind_ = node.kind.lower()
        if kind_ == 'aabb':
            points = [moves[id(node)](vertex) for vertex in node.verts]
            # as the visible meshes move, point by point: the top comes down, a fence or wall's collision on the low
            # ground keeps its height (else it stands a metre high behind a 3 m fence; the cliff face's walkmesh shares
            # its corners), what lies between is squeezed; a stair, a block, a cliff and a raised street's road squeezed whole
            vertices = np.array([(point[0], point[1], squeeze(point[2], high, low)) if stair or whole or kind in ('street', 'cliff') else moved(point, False) for point in points], float)
            walk = (np.round(vertices, 5), np.array([(*face[:3], face[7] if len(face) > 7 else 0) for face in node.faces], int)); replaced[id(node)] = None
        elif node.verts and node.faces:
            require(kind_ in ('trimesh', 'danglymesh'), f'{root}: {node.name} is a {kind_}, which a raise does not rebuild')
            require(not set(node.lists) & {'normals', 'tangents', 'colors', 'weights', 'constraints'}, f'{root}: {node.name} has lists a raise does not carry')
            points = [moves[id(node)](vertex) for vertex in node.verts]; heights_ = [point[2] for point in points]
            face_mesh = min(heights_) <= 1.0 and max(heights_) >= high['from'] - 1.0
            new_points = [moved(point, face_mesh) for point in points]; uvs = node.tverts
            corners = [(face[:3], face[4:7] if len(face) >= 7 and uvs else (0, 0, 0)) for face in node.faces]
            fit = None
            if uvs and (face_mesh or stair or whole):  # a squeezed face: its texture keeps its density where it runs with height
                rows = [(points[v], uvs[t]) for ids, tids in corners for v, t in zip(ids, tids)]
                A = np.array([[1.0, p[0], p[1], p[2]] for p, _ in rows]); fit = []
                for axis in (0, 1):
                    target = np.array([uv[axis] for _, uv in rows]); coef, *_ = np.linalg.lstsq(A, target, rcond=None)
                    spread = target.var(); left = ((A @ coef - target) ** 2).mean()
                    fit.append(coef[3] if spread > 1e-12 and left <= 0.05 * spread and abs(coef[3]) > 1e-6 else 0.0)
            verts, tverts, faces, at, uv_at = [], [], [], {}, {}

            def slot(table, found, key, row):
                if key not in table:
                    table[key] = len(found); found.append(row)
                return table[key]
            for face, (ids, tids) in zip(node.faces, corners):
                placed = [new_points[v] for v in ids]
                if stair and np.linalg.norm(np.cross(np.subtract(placed[1], placed[0]), np.subtract(placed[2], placed[0]))) < 1e-8:
                    continue  # a riser the snap closed
                vids, uv_ids = [], []
                for v, t, point in zip(ids, tids, placed):
                    local = back[id(node)](point)
                    vids.append(slot(at, verts, tuple(round(value, 5) for value in local), local))
                    if uvs:
                        u, w = uvs[t][:2]
                        if fit:
                            u += fit[0] * (point[2] - points[v][2]); w += fit[1] * (point[2] - points[v][2])
                        uv_ids.append(slot(uv_at, tverts, (round(u, 6), round(w, 6)), (u, w)))
                smooth = face[3] if len(face) > 3 else 1; material = face[7] if len(face) > 7 else 0
                faces.append((*vids, smooth, *(uv_ids if uvs else (0, 0, 0)), material))
            new = [f'  verts {len(verts)}'] + ['    ' + ' '.join(_number(value) for value in point) for point in verts]
            new += [f'  faces {len(faces)}'] + [f'    {a} {b} {c}  {s}  {ta} {tb} {tc}  {m}' for a, b, c, s, ta, tb, tc, m in faces]
            if uvs:
                new += [f'  tverts {len(tverts)}'] + [f'    {u:.6f} {v:.6f} 0' for u, v in tverts]
            replaced[id(node)] = new
        elif kind_ in SPOTS:
            require(node.parent and node.parent.lower() == root.lower(), f'{root}: {node.name} hangs from {node.parent}, not the root')
            x, y, z = moved(node.position, False)
            replaced[id(node)] = ('position', f'  position {x:.5f} {y:.5f} {z:.5f}')
    out, index, by_start, head_done = [], 0, {node.start: node for node in nodes}, False
    while index < len(lines):
        line = lines[index]; words = line.split(); head = words[0].lower() if words else ''
        if index in by_start and id(by_start[index]) in replaced:
            node = by_start[index]; new = replaced[id(node)]
            if new is None:
                index = node.end + 1; continue
            if isinstance(new, tuple):
                out += [new[1] if part.split() and part.split()[0].lower() == 'position' else part for part in lines[node.start:node.end + 1]]
                index = node.end + 1; continue
            block, at, placed_new = [], node.start, False
            while at <= node.end:
                part = lines[at]; said = part.split(); key = said[0].lower() if said else ''
                if key in geometry.GEOMETRY and len(said) > 1 and said[1].isdigit():
                    if not placed_new:
                        block += new; placed_new = True
                    at += int(said[1]) + 1; continue
                if key == 'endnode' and not placed_new:
                    block += new; placed_new = True
                block.append(part); at += 1
            out += block; index = node.end + 1; continue
        if head == 'endmodelgeom' and not head_done and walk is not None:
            out += tile._walk_node(name, name, *walk); head_done = True
        out.append(line); index += 1
    text = _renamed('\n'.join(out), root, name)
    return text.rstrip('\n') + '\n', (tile.walk_text(name, walk) if walk is not None else None)


def tiles(spec):
    return [{**one, 'name': name_of(spec, one['tile'])} for one in spec['tiles']]


def inputs(repo, spec):
    return {f'model:{one["model"]}': _find(repo, one['model'], '.mdl') for one in [*spec['tiles'], *spec.get('edges', ())]}


def work(repo, spec):
    made = {}
    for one in tiles(spec):
        text = _find(repo, one['model'], '.mdl').read_bytes().decode('cp1252')
        model, walk = lowered(text, one['name'], spec, one['kind'])
        made[f'sources/{spec["pack"]}/{one["name"]}.mdl'] = model.encode('ascii'); made[f'{spec["pack"]}/{one["name"]}.wok'] = walk.encode('ascii')
    for one in spec.get('edges', ()):  # a border edge piece from a raised corner down to a low one: no walkmesh
        model, _ = lowered(_find(repo, one['model'], '.mdl').read_bytes().decode('cp1252'), one['name'], spec, 'cliff')
        made[f'sources/{spec["pack"]}/{one["name"]}.mdl'] = model.encode('ascii')
    return made


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def stale(repo, spec_path, lock_path):
    repo = Path(repo); spec = json.loads(Path(spec_path).read_text(encoding='utf-8'))
    if not Path(lock_path).is_file():
        return ['never built']
    lock = json.loads(Path(lock_path).read_text(encoding='utf-8')); now = {'spec': _hash(Path(spec_path).read_bytes())}
    now.update({key: _hash(path.read_bytes()) for key, path in inputs(repo, spec).items()})
    changed = sorted(key for key in set(now) | set(lock['inputs']) if now.get(key) != lock['inputs'].get(key))
    return changed + sorted(path for path, said in lock['outputs'].items() if not (repo / path).is_file() or _hash((repo / path).read_bytes()) != said)


def build(repo, spec_path, lock_path):
    """Write the rebuilt tiles' sources and walkmeshes and the lock (then `compile` and `merge`)."""
    repo = Path(repo); spec = json.loads(Path(spec_path).read_text(encoding='utf-8')); made = work(repo, spec)
    if Path(lock_path).is_file():  # what the last build wrote and this one does not (a tile taken out of the spec) goes
        forget(repo, set(json.loads(Path(lock_path).read_text(encoding='utf-8'))['outputs']) - set(made))
    for path, data in made.items():
        (repo / path).parent.mkdir(parents=True, exist_ok=True); (repo / path).write_bytes(data)
    lock = {'schemaVersion': 1, 'kind': 'tilekit-raises', 'inputs': {'spec': _hash(Path(spec_path).read_bytes()), **{key: _hash(path.read_bytes()) for key, path in sorted(inputs(repo, spec).items())}},
            'outputs': {path: _hash(data) for path, data in sorted(made.items())}}
    Path(lock_path).write_text(json.dumps(lock, indent=1) + '\n', encoding='utf-8', newline='\n')
    return {'models': sum(path.endswith('.mdl') for path in made), 'files': len(made)}
