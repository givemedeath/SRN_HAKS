"""Ramp tiles of a merged tileset (srx01 graded ground, 2026-12-07): flat ground and straight-street tiles bent so one
side or corner of the tile stands one height step (1 m) above the rest. On a 10 m tile that is a 10% grade.

A ramp tile is its donor tile with every vertex lifted by the bilinear blend of its four corners' heights (`lift`):
a corner in the mask is `step` metres up, the others stay. Along a tile edge the blend is linear, so two ramp tiles,
or a ramp and a flat tile, meet along their whole shared edge wherever their corner heights agree. A mask whose four
corners are not coplanar (one corner, three corners, two diagonal corners) bends the tile: its faces are first cut
along the grid lines x, y = -2.5, 0 and 2.5 (`GRID`), on which the blend is linear too, so no crack opens inside the
tile and no face strays more than about 2 cm from the blend. The walkmesh is the donor's, cut and lifted alike, with
every corner shared (`joins.conformed`). Lights stand as high above the ground as they did.

The ramp keeps the donor's look, corners, crossers, lights, sounds and path node: the merge copies the donor's tile
section with the ramp's model, minimap and corner heights (`merge.merged_set`). The minimap is the donor's, shaded
darker toward the low side (`minimap`).

Masks name corners in BL, BR, TL, TR order: bit 0 the bottom left, 1 the bottom right, 2 the top left, 3 the top
right, in the tile's own frame. A tile laid turned `r` quarters counter-clockwise shows the mask `turned(mask, r)`.

spec (docs/tilesets/<set>/ramps.json): {set, pack, prefix, step (metres a mask's corner rises), legacyScale (what a
source set's corner height of 1 is in steps of `step`), donors: [{tile (its number in the merged set), model, role,
masks ("all" for every one-step mask 1..14, or a list)}], groups: [{name, display, rows, columns, tiles: [[donor tile,
mask]]}], roles: {role: {description, streetMasks}}}."""
import hashlib
import io
import json
from pathlib import Path

import numpy as np

from . import TILE_MODEL, geometry, require

HALF = 5.0
GRID = (-2.5, 0.0, 2.5)
CORNERS = ('BottomLeft', 'BottomRight', 'TopLeft', 'TopRight')  # bits 0..3 of a mask
PLANAR = {0, 3, 5, 10, 12, 15}  # masks whose blend is a plane: the donor's faces are lifted as they are
ALL = tuple(range(1, 15))
SHADE = 0.18  # how much darker the low side of a ramp's minimap is than its high side
MINIMAP = 32
SPOTS = {'light', 'emitter'}  # nodes with no geometry that hang at a height over the ground: lifted with it


def lift(mask, x, y, step=1.0):
    """The metres the point (x, y) of a tile rises in a ramp of `mask`."""
    a, b, c, d = ((mask >> bit) & 1 for bit in range(4))
    u = min(1.0, max(0.0, (x + HALF) / (2 * HALF))); v = min(1.0, max(0.0, (y + HALF) / (2 * HALF)))
    return step * ((a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v)


def turned(mask, turns):
    """The mask a tile of `mask` shows when laid turned `turns` quarters counter-clockwise: a quarter turn takes the
    bottom left corner to the bottom right, the bottom right to the top right, and so round."""
    to = {0: 1, 1: 3, 3: 2, 2: 0}  # bit of BL, BR, TR, TL after one quarter
    for _ in range(turns % 4):
        mask = sum(1 << to[bit] for bit in range(4) if (mask >> bit) & 1)
    return mask


def corners(mask):
    """{BottomLeft...: 0 or 1} of a mask."""
    return {corner: (mask >> bit) & 1 for bit, corner in enumerate(CORNERS)}


def name_of(spec, tile, mask):
    name = f'{spec["prefix"]}{tile:04d}{mask:x}'
    require(len(name) <= TILE_MODEL and name == name.lower(), f'A ramp model name is a lowercase name of at most {TILE_MODEL} characters: {name}')
    return name


def masks_of(donor):
    masks = ALL if donor['masks'] == 'all' else tuple(donor['masks'])
    require(all(isinstance(mask, int) and 1 <= mask <= 14 for mask in masks), f'Tile {donor["tile"]}: a ramp mask is a one-step mask, 1 to 14')
    return masks


def tiles(spec):
    """[{model, donor (its number in the merged set), donorModel, mask, role, minimap}] of the ramp tiles, in the
    order a merge numbers those new to it."""
    made = []
    for donor in spec['donors']:
        for mask in masks_of(donor):
            name = name_of(spec, donor['tile'], mask)
            made.append({'model': name, 'donor': donor['tile'], 'donorModel': donor['model'], 'mask': mask, 'role': donor['role'], 'minimap': 'mi_' + name})
    require(len({one['model'] for one in made}) == len(made), 'Two ramp tiles share a model name')
    return made


def groups(spec):
    """[{name, display, rows, columns, models: [model of each slot]}] of the ramp groups."""
    built = {(one['donor'], one['mask']): one['model'] for one in tiles(spec)}; made = []
    for group in spec.get('groups', ()):
        require(len(group['tiles']) == group['rows'] * group['columns'], f'Ramp group {group["name"]} has not rows times columns tiles')
        require(all(tuple(member) in built for member in group['tiles']), f'Ramp group {group["name"]} names a ramp that is not built')
        made.append({'name': group['name'], 'display': group['display'], 'rows': group['rows'], 'columns': group['columns'],
                     'models': [built[tuple(member)] for member in group['tiles']]})
    return made


def _clip(polygon, axis, value):
    """The parts of a convex polygon (rows x, y, z, u, v, ...) below and above the line `axis` = `value`."""
    below, above = [], []
    for index, here in enumerate(polygon):
        there = polygon[(index + 1) % len(polygon)]; a, b = here[axis] - value, there[axis] - value
        if a <= 1e-9:
            below.append(here)
        if a >= -1e-9:
            above.append(here)
        if (a < -1e-9 and b > 1e-9) or (a > 1e-9 and b < -1e-9):
            cut = here + (there - here) * (a / (a - b)); cut[axis] = value
            below.append(cut); above.append(cut)
    return below, above


def cut(triangle):
    """The triangles of `triangle` (3 rows x, y, z, then any attributes, in the tile's frame) cut along the grid lines."""
    pieces = [list(triangle)]
    for axis in (0, 1):
        for value in GRID:
            again = []
            for piece in pieces:
                for part in _clip(piece, axis, value):
                    if len(part) >= 3:
                        again.append(part)
            pieces = again
    made = []
    for piece in pieces:
        for index in range(1, len(piece) - 1):
            one = np.array([piece[0], piece[index], piece[index + 1]], float)
            if np.linalg.norm(np.cross(one[1, :3] - one[0, :3], one[2, :3] - one[0, :3])) > 1e-8:
                made.append(one)
    return made


def _unrotate(axis_angle, point):
    x, y, z, angle = axis_angle
    return geometry._rotate((x, y, z, -angle), point)


def _local(nodes):
    """{id(node): function taking a point in the model's space back to the node's own}: `geometry.placed` undone."""
    named = {}
    for node in nodes:
        named.setdefault(node.name.lower(), node)

    def chain(node):
        found, seen = [], set()
        while node is not None and id(node) not in seen:
            seen.add(id(node)); found.append(node)
            parent = named.get(node.parent.lower()) if node.parent else None
            node = parent if parent is not node else None
        return found

    def back(node):
        steps = list(reversed(chain(node)))

        def move(point):
            for one in steps:
                point = _unrotate(one.orientation, tuple(point[axis] - one.position[axis] for axis in range(3)))
            return point
        return move
    return {id(node): back(node) for node in nodes}


def _array(lines, kind, rows):
    return [f'  {kind} {len(rows)}'] + ['    ' + ' '.join(row) for row in rows]


def _number(value):
    return f'{value:.5f}'


def ramp_model(text, name, mask, step=1.0):
    """(the ramp's uncompiled model, its walkmesh file) from the donor's uncompiled model."""
    from tools.envkit import tile
    from .joins import conformed
    require(1 <= mask <= 14, 'A ramp has a one-step mask, 1 to 14')
    lines, root, nodes = geometry.parse(text); moves = geometry.placed(nodes); back = _local(nodes); bend = mask not in PLANAR
    require(sum(node.kind.lower() == 'aabb' for node in nodes) == 1, f'{root} has not exactly one walkmesh')
    root_node = next(node for node in nodes if node.name.lower() == root.lower())
    require(not any(abs(value) > 1e-9 for value in root_node.position) and not root_node.orientation[3], f'{root}: its root is moved or turned')
    up = lambda point: (point[0], point[1], point[2] + lift(mask, point[0], point[1], step))
    replaced, walk = {}, []
    for node in nodes:
        kind = node.kind.lower()
        if kind == 'aabb':
            points = [moves[id(node)](vertex) for vertex in node.verts]
            for face in node.faces:
                triangle = np.array([[*points[corner], face[7] if len(face) > 7 else 0, 0.0] for corner in face[:3]], float)
                for piece in (cut(triangle) if bend else [triangle]):
                    # corners a cut leaves a fraction of a millimetre apart are one: else they make faces of no area
                    snapped = [(round(row[0], 3), round(row[1], 3), row[2]) for row in piece]
                    walk.append(np.array([[*up(point), row[3], 0.0] for point, row in zip(snapped, piece)], float))
            replaced[id(node)] = None
        elif node.verts and node.faces:
            require(kind in ('trimesh', 'danglymesh'), f'{root}: {node.name} is a {kind}, which a ramp does not bend')
            require(not set(node.lists) & {'normals', 'tangents', 'colors', 'weights', 'constraints'}, f'{root}: {node.name} has lists a ramp does not carry')
            points = [moves[id(node)](vertex) for vertex in node.verts]; uvs = node.tverts
            verts, tverts, faces, at, uv_at = [], [], [], {}, {}

            def slot(table, found, key, row):
                if key not in table:
                    table[key] = len(found); found.append(row)
                return table[key]
            for face in node.faces:
                corners_ = face[:3]; mapped = face[4:7] if len(face) >= 7 and uvs else (0, 0, 0)
                triangle = np.array([[*points[corner], *(uvs[mapped[i]][:2] if uvs else (0.0, 0.0))] for i, corner in enumerate(corners_)], float)
                for piece in (cut(triangle) if bend else [triangle]):
                    ids, uv_ids = [], []
                    for row in piece:
                        local = back[id(node)](up(row[:3]))
                        ids.append(slot(at, verts, tuple(round(value, 5) for value in local), local))
                        uv_ids.append(slot(uv_at, tverts, (round(row[3], 6), round(row[4], 6)), (row[3], row[4])))
                    smooth = face[3] if len(face) > 3 else 1; material = face[7] if len(face) > 7 else 0
                    faces.append((*ids, smooth, *(uv_ids if uvs else (0, 0, 0)), material))
            new = [f'  verts {len(verts)}'] + ['    ' + ' '.join(_number(value) for value in point) for point in verts]
            new += [f'  faces {len(faces)}'] + [f'    {a} {b} {c}  {s}  {ta} {tb} {tc}  {m}' for a, b, c, s, ta, tb, tc, m in faces]
            if uvs:
                new += [f'  tverts {len(tverts)}'] + [f'    {u:.6f} {v:.6f} 0' for u, v in tverts]
            replaced[id(node)] = new
        elif kind in SPOTS:
            require(node.parent and node.parent.lower() == root.lower(), f'{root}: {node.name} hangs from {node.parent}, not the root')
            x, y, z = node.position
            replaced[id(node)] = ('position', f'  position {x:.5f} {y:.5f} {z + lift(mask, x, y, step):.5f}')
    out = []; index = 0; by_start = {node.start: node for node in nodes}; head_done = False
    while index < len(lines):
        line = lines[index]; words = line.split(); head = words[0].lower() if words else ''
        if index in by_start and id(by_start[index]) in replaced:
            node = by_start[index]; new = replaced[id(node)]
            if new is None:  # the old walkmesh: written again below, cut and lifted
                index = node.end + 1; continue
            if isinstance(new, tuple):  # a lifted light
                block = lines[node.start:node.end + 1]
                out += [new[1] if part.split() and part.split()[0].lower() == 'position' else part for part in block]
                index = node.end + 1; continue
            block, at = [], node.start; placed_new = False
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
        if head == 'endmodelgeom' and not head_done:
            out += [line for line in tile._walk_node(name, name, *conformed(walk))]; head_done = True
        out.append(line); index += 1
    text = '\n'.join(out)
    text = _renamed(text, root, name)
    vertices, faces = conformed(walk)
    return text.rstrip('\n') + '\n', tile.walk_text(name, (vertices, faces))


def _renamed(text, old, new):
    """The model's text with its root renamed: the model, its geometry and every node hanging from the root."""
    import re
    keys = r'newmodel|setsupermodel|beginmodelgeom|endmodelgeom|donemodel|parent|node\s+dummy'
    text = re.sub(rf'(?mi)^(\s*(?:{keys})\s+){re.escape(old)}(?=\s|$)', lambda found: found.group(1) + new, text)
    # a tile's main and source lights are found by the tile model's name: <model>ml1, ml2, sl1, sl2
    return re.sub(rf'(?i)(?<![A-Za-z0-9_]){re.escape(old)}(?=(?:ml|sl)[12](?![A-Za-z0-9_]))', new, text)


def minimap(picture, mask):
    """The ramp's area-map picture: the donor's (any size, north at the top), MINIMAP square, darker toward the low
    side."""
    from PIL import Image
    made = np.asarray(picture.convert('RGB').resize((MINIMAP, MINIMAP)), float)
    for row in range(MINIMAP):
        for column in range(MINIMAP):
            x = (column + 0.5) / MINIMAP * 2 * HALF - HALF; y = HALF - (row + 0.5) / MINIMAP * 2 * HALF
            made[row, column] *= 1 - SHADE * (1 - lift(mask, x, y))
    return Image.fromarray(np.clip(np.round(made), 0, 255).astype(np.uint8))


def _find(repo, name, suffix):
    found = sorted(Path(repo).glob(f'sources/srn_t_*/{name}{suffix}')) + sorted(Path(repo).glob(f'srn_t_*/{name}{suffix}'))
    require(found, f'No tile pack holds {name}{suffix}')
    return found[0]


def donor_minimaps(repo, spec):
    """{donor tile: its minimap's name} from the merged set's tile sections."""
    from . import inventory
    text = (Path(repo) / f'srn_t_{spec["set"]}' / f'{spec["set"]}.set').read_bytes().decode('cp1252')
    found = {}
    wanted = {donor['tile'] for donor in spec['donors']}
    for section, keys in inventory.sections(text):
        if section.startswith('TILE') and section[4:].isdigit() and int(section[4:]) in wanted:
            keys = dict(keys); found[int(section[4:])] = (keys['Model'], keys.get('ImageMap2D', ''))
    for donor in spec['donors']:
        require(donor['tile'] in found, f'The merged set has no tile {donor["tile"]}')
        require(found[donor['tile']][0].lower() == donor['model'].lower(), f'Tile {donor["tile"]} of the merged set is {found[donor["tile"]][0]}, not the donor {donor["model"]}')
    return {tile: picture for tile, (_, picture) in found.items()}


def inputs(repo, spec, pictures_=None):
    """{what: path} of every file the ramps are made from."""
    from .joins import _picture
    pictures_ = pictures_ or donor_minimaps(repo, spec); found = {}
    for donor in spec['donors']:
        found[f'model:{donor["model"]}'] = _find(repo, donor['model'], '.mdl')
        found[f'minimap:{pictures_[donor["tile"]]}'] = _picture(repo, pictures_[donor['tile']])
    return found


def work(repo, spec):
    """{file path in the repository: its bytes} of everything a build writes. The donors' minimaps are read from the
    merged set's tile sections, so a build follows a merge that names the donors."""
    from PIL import Image
    from . import pictures
    from .joins import _picture
    repo = Path(repo); made = {}; shown = donor_minimaps(repo, spec)
    for donor in spec['donors']:
        text = _find(repo, donor['model'], '.mdl').read_bytes().decode('cp1252')
        path = _picture(repo, shown[donor['tile']])
        picture = pictures.read(path) if path.suffix.lower() == '.dds' else Image.open(path)
        for mask in masks_of(donor):
            name = name_of(spec, donor['tile'], mask)
            model, walk = ramp_model(text, name, mask, spec.get('step', 1.0))
            made[f'sources/{spec["pack"]}/{name}.mdl'] = model.encode('ascii'); made[f'{spec["pack"]}/{name}.wok'] = walk.encode('ascii')
            held = io.BytesIO(); minimap(picture, mask).save(held, format='TGA'); made[f'{spec["pack"]}/mi_{name}.tga'] = held.getvalue()
    return made


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def stale(repo, spec_path, lock_path):
    """What changed since the ramps were built: the spec, a donor, or a file they wrote."""
    repo = Path(repo); spec = json.loads(Path(spec_path).read_text(encoding='utf-8'))
    if not Path(lock_path).is_file():
        return ['never built']
    lock = json.loads(Path(lock_path).read_text(encoding='utf-8')); now = {'spec': _hash(Path(spec_path).read_bytes())}
    now.update({key: _hash(path.read_bytes()) for key, path in inputs(repo, spec).items()})
    changed = sorted(key for key in set(now) | set(lock['inputs']) if now.get(key) != lock['inputs'].get(key))
    return changed + sorted(path for path, said in lock['outputs'].items() if not (repo / path).is_file() or _hash((repo / path).read_bytes()) != said)


def forget(repo, paths):
    """Remove files an earlier build wrote and this one does not; a model's source takes its compiled pack copy and
    its row in the compiled models' manifest with it (else `compile --check` finds a row with no source)."""
    from .compiled import MANIFEST
    repo = Path(repo); rows = []
    for path in sorted(paths):
        (repo / path).unlink(missing_ok=True); parts = Path(path).parts
        if len(parts) == 3 and parts[0] == 'sources' and parts[2].lower().endswith('.mdl'):
            (repo / parts[1] / parts[2]).unlink(missing_ok=True); rows.append(f'{parts[1]}/{parts[2]}')
    listed = repo / MANIFEST
    if rows and listed.is_file():
        told = json.loads(listed.read_text(encoding='utf-8-sig'))
        if [row for row in rows if told['models'].pop(row, None) is not None]:  # every row taken, not only up to the first
            listed.write_text(json.dumps(told, indent=1) + '\n', encoding='utf-8', newline='\n')


def build(repo, spec_path, lock_path):
    """Write the ramps' sources, walkmeshes and minimaps, and the lock. The sources are then compiled (`tilekit
    compile`) and the set merged again (`tilekit merge`). Returns {models, files}."""
    repo = Path(repo); spec = json.loads(Path(spec_path).read_text(encoding='utf-8')); made = work(repo, spec)
    if Path(lock_path).is_file():  # what the last build wrote and this one does not (a tile taken out of the spec) goes
        forget(repo, set(json.loads(Path(lock_path).read_text(encoding='utf-8'))['outputs']) - set(made))
    for path, data in made.items():
        (repo / path).parent.mkdir(parents=True, exist_ok=True); (repo / path).write_bytes(data)
    lock = {'schemaVersion': 1, 'kind': 'tilekit-ramps', 'inputs': {'spec': _hash(Path(spec_path).read_bytes()), **{key: _hash(path.read_bytes()) for key, path in sorted(inputs(repo, spec).items())}},
            'outputs': {path: _hash(data) for path, data in sorted(made.items())}}
    Path(lock_path).write_text(json.dumps(lock, indent=1) + '\n', encoding='utf-8', newline='\n')
    return {'models': sum(path.endswith('.mdl') for path in made), 'files': len(made)}
