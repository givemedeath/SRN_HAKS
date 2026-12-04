"""The shared T-shirt print: one strip texture of every print, one material, one small vertex shader.

A print is drawn like the shoulder logo (`logo`), on a material of its own, so the two take different cells on
one wearer (docs/armorkit/spikes.md, section 23; mechanism approved by the user, 2026-12-04). A part that shows a
print carries a badge mesh naming `MATERIAL`; SR_NWN sets the cell on the wearing creature with
`SetMaterialShaderUniformVec4(creature, MATERIAL, PARAMETER, cell)`. Cell 0 is clear and is what an unset
creature shows. The badge is a transparent node (`logo.BADGE_LINES`), and the stock `fslit` draws it.

The cells' pictures are `prints/<name>.png`, 256 texels square, cut out with alpha. The first three are street
graphics redrawn from the streetwear and workwear concept sheets (user, 2026-12-04: "Street graphics"; Troll
Pride first; Born in the Barrens and Jack In / Burn Out; approved as drawn). A cell once given keeps its number,
since SR_NWN stores it; a print added in a blank cell changes the strip alone.
"""
import hashlib
from pathlib import Path

import numpy as np
from PIL import Image

from . import logo, registry, texture
from .registry import require

MATERIAL, SHADER, STRIP, PARAMETER = 'srn_print', 'srn_vsprint', 'srn_prints', 'PrintCell'
FILES = (MATERIAL + '.mtr', SHADER + '.shd', STRIP + '.tga')  # what `write` writes: one set serves every part with a print
CELL = 256  # texels a side of one print
CELLS = (None, 'troll-pride', 'barrens', 'jack-in', None, None, None, None)  # the strip, cell by cell; None is blank
PICTURES = Path(__file__).resolve().parent / 'prints'
MATERIAL_TEXT = f'customshaderVS {SHADER}\ncustomshaderFS fslit\ntexture0 {STRIP}\nparameter float {PARAMETER} 0.0\n'
# the logo's vertex shader, reading this strip's parameter and count of cells
SHADER_TEXT = logo.SHADER_TEXT.replace(logo.PARAMETER, PARAMETER).replace(f'/ {len(logo.CELLS)}.0;', f'/ {len(CELLS)}.0;')


def cells():
    """{print name: cell} of the strip, for the handoff."""
    return {name: index for index, name in enumerate(CELLS) if name is not None}


def record():
    """What a part with a print records of it, and the handoff hands on: the material, its parameter, the strip and the cells."""
    return {'material': MATERIAL, 'parameter': PARAMETER, 'strip': STRIP, 'cells': cells()}


def strip(pictures=PICTURES):
    """The strip as 0-1 RGBA rows running down from the picture's top: every cell side by side, cell 0 first. A
    blank cell is clear, and a picture keeps the alpha it was cut with (`logo.clear`)."""
    row = np.zeros((CELL, CELL * len(CELLS), 4))
    for index, name in enumerate(CELLS):
        if name is not None:
            path = Path(pictures) / (name + '.png')
            require(path.is_file(), f'{name}: the strip names this print and {Path(pictures).name}/{name}.png is not there')
            with Image.open(path) as picture:
                require(picture.size == (CELL, CELL), f'{name}: a print is {CELL} texels square')
                require(('A' in picture.getbands() or 'transparency' in picture.info) and np.asarray(picture.convert('RGBA'))[..., 3].min() < 255,
                        f'{name}: a print is cut out with alpha of its own')
                row[:, index * CELL:(index + 1) * CELL] = logo.clear(picture) / 255
    return row


GRID = 16  # cells a side of the badge
FINE = 4  # surface samples a cell a side: the badge stands in front of every one
LIFT = 0.002  # metres the badge stands in front of the most forward surface under each of its cells
WIDTH = 0.5  # the print's side, as a share of the chest's width at its centre
HEIGHT = 0.62  # the print's centre, from the waist (0) to the base of the neck (1)
TALL = 0.5  # the print's side at most, as a share of the height from the waist to the base of the neck
ROUNDS = 32  # times `lay` lifts the cells the surface bulges through before it gives up
OFF = 0.01  # metres a badge may stand off the chest where a print shows: more, and it hangs in front of what is under it
# (share of the side, drop of the centre as a share of the waist to the neck) in the order `place` tries them: lower first, then smaller
TRIES = tuple((share, drop) for share in (1.0, 0.9, 0.8, 0.7) for drop in (0.0, 0.03, 0.06, 0.09, 0.12))
OUTWARD, UP = np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.0, 1.0])  # body space: the body faces +y


def front(vertices, faces, xs, zs):
    """The y of the chest's most forward surface straight in front of each point (x, z), as rows of `zs` by
    columns of `xs`; NaN where nothing is."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    corners = vertices[faces]  # (T, 3, 3)
    x, z = np.meshgrid(np.asarray(xs, float), np.asarray(zs, float))
    points = np.stack([x.ravel(), z.ravel()], axis=1)
    near = ((corners[:, :, 0].max(1) >= points[:, 0].min()) & (corners[:, :, 0].min(1) <= points[:, 0].max())
            & (corners[:, :, 2].max(1) >= points[:, 1].min()) & (corners[:, :, 2].min(1) <= points[:, 1].max()))
    corners = corners[near]
    a, b, c = (corners[:, k][:, [0, 2]] for k in range(3))
    e1, e2 = b - a, c - a
    den = e1[:, 0] * e2[:, 1] - e2[:, 0] * e1[:, 1]
    keep = np.abs(den) > 1e-14
    corners, a, e1, e2, den = corners[keep], a[keep], e1[keep], e2[keep], den[keep]
    best = np.full(len(points), -np.inf)
    for start in range(0, len(points), 256):
        p = points[start:start + 256, None, :] - a[None]  # (P, T, 2)
        s = (p[..., 0] * e2[:, 1] - e2[:, 0] * p[..., 1]) / den
        t = (e1[:, 0] * p[..., 1] - p[..., 0] * e1[:, 1]) / den
        inside = (s >= -1e-9) & (t >= -1e-9) & (s + t <= 1 + 1e-9)
        y = corners[:, 0, 1] + s * (corners[:, 1, 1] - corners[:, 0, 1]) + t * (corners[:, 2, 1] - corners[:, 0, 1])
        best[start:start + 256] = np.where(inside, y, -np.inf).max(axis=1)
    return np.where(np.isfinite(best), best, np.nan).reshape(x.shape)


def cover(pictures=PICTURES, alpha=None):
    """How much of each corner's cells some print shows, 0-1, as `GRID` + 1 rows running up by columns to the
    viewer's right: the most opaque texel of every print round each corner of the badge's grid. Where none shows,
    the badge may stand off the chest unseen. `alpha`, a strip's alpha as rows running up (a written strip as
    `texture.read_tga` reads it), is read in place of the pictures'."""
    alpha = strip(pictures)[::-1, :, 3] if alpha is None else np.asarray(alpha, float)
    # any count of cells: a strip that grew cells is compared with the one before it (`publish.grown`)
    require(alpha.ndim == 2 and alpha.shape[0] == CELL and alpha.shape[1] and alpha.shape[1] % CELL == 0, f'A print strip is cells of {CELL} texels side by side')
    seen = np.max([alpha[:, cell * CELL:(cell + 1) * CELL] for cell in range(alpha.shape[1] // CELL)], axis=0)  # rows up
    step = CELL / GRID
    out = np.zeros((GRID + 1, GRID + 1))
    for row in range(GRID + 1):
        for column in range(GRID + 1):
            r0, r1 = int(max(row - 1, 0) * step), int(min(row + 1, GRID) * step)
            c0, c1 = int(max(column - 1, 0) * step), int(min(column + 1, GRID) * step)
            out[row, column] = seen[r0:r1, c0:c1].max()
    return out


def lay(vertices, faces, middle, centre, side):
    """The badge of side `side` centred at (`middle`, `centre`) on the chest's front: (points, faces, uvs), how
    far each corner of its grid stands in front of the surface straight under it, how many samples found no
    chest, and how far the surface still comes through it (`through`). Each corner stands `LIFT` in front of the
    surface under it; a cell the surface still bulges through, read between its corners, lifts its corners by as
    much, until none does or `ROUNDS` have run."""
    steps = GRID * FINE + 1
    across = np.linspace(-side / 2, side / 2, steps)
    surface = front(vertices, faces, middle - across, centre + across)  # columns run to the viewer's right (-x), rows up
    missed = int(np.isnan(surface).sum())
    filled = np.where(np.isnan(surface), np.nanmax(surface) if missed < surface.size else 0.0, surface)
    under = filled[::FINE, ::FINE]
    corners = under + LIFT
    w = np.linspace(0.0, 1.0, FINE + 1)
    for rounds in range(ROUNDS + 1):
        bulge = np.zeros((GRID, GRID))
        for row in range(GRID):
            for column in range(GRID):
                c = corners[row:row + 2, column:column + 2]
                read = ((1 - w)[:, None] * ((1 - w)[None] * c[0, 0] + w[None] * c[0, 1])
                        + w[:, None] * ((1 - w)[None] * c[1, 0] + w[None] * c[1, 1]))
                bulge[row, column] = (filled[row * FINE:(row + 1) * FINE + 1, column * FINE:(column + 1) * FINE + 1] + LIFT / 2 - read).max()
        if bulge.max() <= 1e-5 or rounds == ROUNDS:
            break
        lift = np.zeros_like(corners)
        for dr in (0, 1):
            for dc in (0, 1):
                lift[dr:dr + GRID, dc:dc + GRID] = np.maximum(lift[dr:dr + GRID, dc:dc + GRID], np.maximum(bulge, 0))
        corners += lift
    t = np.linspace(0.0, 1.0, GRID + 1)
    u, v = np.meshgrid(t, t)  # u to the viewer's right, v up
    points = np.stack([middle - (u - 0.5) * side, corners, centre + (v - 0.5) * side], axis=-1).reshape(-1, 3)
    index = np.arange((GRID + 1) ** 2).reshape(GRID + 1, GRID + 1)
    a, b, c, d = index[:-1, :-1].ravel(), index[:-1, 1:].ravel(), index[1:, 1:].ravel(), index[1:, :-1].ravel()
    faces_out = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    normal = np.cross(points[faces_out[:, 1]] - points[faces_out[:, 0]], points[faces_out[:, 2]] - points[faces_out[:, 0]])
    if (normal @ OUTWARD).sum() < 0:
        faces_out = faces_out[:, [0, 2, 1]]
    through = max(float(bulge.max()) - LIFT / 2, 0.0)  # how far the surface still comes through the badge when the rounds ran out
    return (points, faces_out, np.stack([u.ravel(), v.ravel()], axis=1)), corners - under, missed, through


def place(vertices, faces, bones, shown=None):
    """The print's badge over a chest part in body space, with how it sits: ((vertices, faces, uvs), report).

    A square on the body's midline, seen straight from the front (`OUTWARD`): its picture is laid on it as it is
    seen from there, so a rounded chest or bust does not bend it (`lay`). It is tried at `WIDTH` of the chest's
    width (no taller than `TALL` of the height from the waist to the base of the neck) centred `HEIGHT` of that
    way up, then lower and smaller (`TRIES`), and the first the chest does not come through that stands no more than `OFF` off the chest where a
    print shows (`shown`, `cover`) is taken: over a vest whose top lies low on a bust, the print at the first try
    hung in front of the shirt above it (2026-12-04). With none, the one that stands off least. The report holds
    the centre, the side, the share and drop it was taken at, how far it stands off where a print shows (`off`),
    how many samples found no chest (`missed`) and how far the chest still comes through it (`through`)."""
    vertices = np.asarray(vertices, float)
    shown = cover() if shown is None else shown
    waist, neck = (np.asarray(bones[bone], float)[2, 3] for bone in ('torso_g', 'neck_g'))
    middle = float(np.asarray(bones['torso_g'], float)[0, 3])
    best = None
    for share, drop in TRIES:
        centre = waist + (HEIGHT - drop) * (neck - waist)
        band = vertices[np.abs(vertices[:, 2] - centre) < 0.02]
        require(len(band), 'The chest has no surface at the height of the print')
        # a share of the chest's width, and no taller than the chest is long below the neck: a stocky chest is wide and short
        side = share * min(WIDTH * float(band[:, 0].max() - band[:, 0].min()), TALL * (neck - waist))
        made, standing, missed, through = lay(vertices, faces, middle, centre, side)
        off = float((standing * (shown > 0.1)).max())
        tried = ((missed, through, off), made, {'centre': [round(middle, 4), round(float(centre), 4)], 'side': round(float(side), 4), 'share': share,
                                                'drop': drop, 'off': round(off, 4), 'missed': missed, 'through': round(through, 5)})
        if best is None or tried[0] < best[0]:
            best = tried
        if not missed and not through and off <= OFF:
            return made, tried[2]
    return best[1], best[2]


def node_text(name, vertices, faces, uvs, normals):
    """The ASCII lines of the print's badge node `<name>p` of chest model `name`, in the model's space: a
    transparent node on the print material and strip (`logo.BADGE_LINES`)."""
    lines = [f'node trimesh {name}p', f'  parent {name}', '  ambient 1 1 1', '  diffuse 1 1 1', '  specular 0 0 0', '  shininess 1',
             f'  bitmap {STRIP}', f'  materialname {MATERIAL}', *logo.BADGE_LINES, '  render 1', '  shadow 0', f'  verts {len(vertices)}']
    lines += [f'    {x:.6f} {y:.6f} {z:.6f}' for x, y, z in np.asarray(vertices).tolist()]
    lines += [f'  tverts {len(uvs)}'] + [f'    {a:.6f} {b:.6f} 0' for a, b in np.asarray(uvs).tolist()]
    lines += [f'  normals {len(normals)}'] + [f'    {x:.6f} {y:.6f} {z:.6f}' for x, y, z in np.asarray(normals).tolist()]
    lines += [f'  faces {len(faces)}'] + [f'    {a} {b} {c} 1 {a} {b} {c} 1' for a, b, c in np.asarray(faces).tolist()]
    return lines + ['endnode']


def with_badge(text, name, node):
    """The ASCII chest model `text` with the badge's `node` lines added as the last node of its geometry."""
    end = f'endmodelgeom {name}'
    require(text.count(end) == 1, f'{name}: the model text has no one end of its geometry')
    require(f'node trimesh {name}p' not in text, f'{name}: the model already carries a print')
    head, _, tail = text.partition(end)
    return head.rstrip('\n') + '\n' + '\n'.join(node) + '\n' + end + tail


def without_badge(text, name):
    """The ASCII chest model `text` without the print's badge node `<name>p`, where it carries one: a chest given
    the print again (after a strip that shows a print where its badge was not fitted, `publish.grown`) is fitted
    afresh over the chest alone."""
    start = text.find(f'node trimesh {name}p\n')
    if start < 0:
        return text
    end = text.index('\n', text.index('endnode', start)) + 1
    return text[:start] + text[end:]


def soup(blob, name, skip=()):
    """Every triangle of a compiled model's meshes but those named in `skip`, as sorted rows of its corners'
    positions, texture coordinates and normals: the same rows whatever order and welding the compiler chose."""
    from tools.headkit import native_reader
    rows = []
    for mesh in native_reader.decode(blob, name, require_tangents=False, allow_constant_alpha=True):
        if mesh['name'] in skip:
            continue
        faces = np.asarray(mesh['faces'], int)
        rows.append(np.hstack([np.asarray(mesh[key], float)[faces].reshape(len(faces), -1) for key in ('position', 'uv', 'normal')]))
    rows = np.concatenate(rows) if rows else np.zeros((0, 24))
    return rows[np.lexsort(np.round(rows, 5).T[::-1])]


def run(output, body_pack, number, *, body='pmh0', pack='srn_parts', game=None, resources=()):
    """Give the published chest `number` of `body` in `pack` the print's badge (`place`), write and gate it: the
    record, also written as `<output>/bake.json`. The chest is read back from its compiled model and compiled
    again with the badge as its last node; nothing else of it changes, and the gate `kept` holds every triangle
    of it to the published one. Needs `game`: the published model is compiled."""
    import json

    from . import export, measure
    require(game is not None, 'A published chest is read back and compiled again with the game folder: give it')
    name = registry.model_name(body, 'chest', number)
    published = Path(pack) / (name + '.mdl')
    require(published.is_file(), f'{published} is no published chest')
    bones = measure.rig((Path(body_pack) / (body + '.mdl')).read_bytes())
    vertices, faces = measure.mesh(published.read_bytes(), name, bones['torso_g'])
    (points, badge_faces, uvs), report = place(vertices, faces, bones)
    bone = np.asarray(bones['torso_g'], float)
    local = export.to_bone(points, bone)
    normals = export.to_bone(export.vertex_normals(points, badge_faces), bone, direction=True)
    # a chest that shows the print already is given it afresh: its old badge goes (`measure.mesh` never read it)
    text = with_badge(without_badge(export.decompiled(published, game=game), name), name, node_text(name, local, badge_faces, uvs, normals))
    ascii_dir, written = Path(output) / 'ascii', Path(output) / 'resources'
    for made in (ascii_dir, written):
        made.mkdir(parents=True, exist_ok=True)
    (ascii_dir / (name + '.mdl')).write_text(text, encoding='cp1252', newline='\n')
    write(written)
    compiled = export.compile_models([ascii_dir / (name + '.mdl')], written, game=game, resources=[pack, *resources])
    failures = [f'{name}: the print: {reason}' for reason in logo.reads_right(points, badge_faces, uvs, OUTWARD, UP)]
    failures += [f'{name}: {reason}' for reason in logo.node_failures(text, name + 'p', MATERIAL, STRIP)]
    if report['missed']:
        failures.append(f'{name}: {report["missed"]} of the print\'s samples find no chest in front of them: it runs off the chest')
    if report['off'] > OFF:
        failures.append(f'{name}: the print stands {report["off"] * 100:.1f} cm off the chest where a print shows at every size tried, '
                        f'more than {OFF * 100:.0f} cm: it hangs in front of what is under it')
    if report['through']:
        failures.append(f'{name}: the chest still comes {report["through"] * 1000:.1f} mm through the print after {ROUNDS} lifts')
    blob = Path(compiled[0]).read_bytes()
    kept = soup(published.read_bytes(), name, skip=(name + 'p',))
    again = soup(blob, name, skip=(name + 'p',))
    if kept.shape != again.shape:
        failures.append(f'{name}: compiled again, the chest is not the published one: {len(again)} triangles against {len(kept)}')
    elif len(kept) and float(np.abs(kept - again).max()) > 1e-5:
        failures.append(f'{name}: compiled again, the chest is not the published one: a corner moved by up to {float(np.abs(kept - again).max()):.6f}')
    if len(soup(blob, name)) - len(again) != len(badge_faces):
        failures.append(f'{name}: the compiled model does not hold the print\'s {len(badge_faces)} triangles')
    handoff = json.loads((Path(__file__).resolve().parents[2] / 'docs' / 'armorkit' / 'parts-handoff.json').read_text(encoding='utf-8'))
    outfit = next((one for one in handoff['outfits'] if any(resource['name'] == name + '.mdl' for resource in one['resources'])), None)
    require(outfit is not None, f'{name}: the handoff records no outfit with this chest')
    made = {'model': outfit['model'], 'body': body, 'number': number, 'tier': outfit['tier'], 'models': {'chest': name}, 'print': record(), 'compiled': len(compiled),
            'over': {'pack': Path(pack).name, 'sha256': hashlib.sha256(published.read_bytes()).hexdigest()},
            'gates': {'passed': not failures, 'failures': failures, 'triangles': int(len(badge_faces)), 'fit': report}}
    (Path(output) / 'bake.json').write_text(json.dumps(made, indent=1) + '\n', encoding='utf-8', newline='\n')
    return made


def write(folder, pictures=PICTURES):
    """Write the material, the shader and the strip into `folder`: the names written."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / (MATERIAL + '.mtr')).write_text(MATERIAL_TEXT, encoding='ascii', newline='\n')
    (folder / (SHADER + '.shd')).write_text(SHADER_TEXT, encoding='ascii', newline='\n')
    # `texture.tga` takes rows from v = 0, the picture's bottom: a badge's v runs up its picture
    (folder / (STRIP + '.tga')).write_bytes(texture.tga(strip(pictures)[::-1]))
    return list(FILES)
