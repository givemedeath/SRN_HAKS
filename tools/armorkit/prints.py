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
DIP = 0.02  # metres: a dip under a print narrower than this either way is a crease it bridges, wider a gap it hangs over (`wide_gap`)
THROUGH = 0.0001  # metres the compiled chest may stand in front of its badge (`standoff`): the compiler's rounding, no more
ROUNDS = 32  # times `lay` lifts the cells the surface bulges through before it gives up
OFF = 0.01  # metres a badge may stand off the chest where a print shows: more, and it hangs in front of what is under it
# (share of the side, drop of the centre as a share of the waist to the neck) in the order `place` tries them: lower first, then smaller
TRIES = tuple((share, drop) for share in (1.0, 0.9, 0.8, 0.7) for drop in (0.0, 0.03, 0.06, 0.09, 0.12))
OUTWARD, UP = np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.0, 1.0])  # body space: the body faces +y


def front(vertices, faces, xs, zs):
    """The y of the chest's most forward surface straight in front of each point (x, z), as rows of `zs` by
    columns of `xs`; NaN where nothing is."""
    x, z = np.meshgrid(np.asarray(xs, float), np.asarray(zs, float))
    return front_at(vertices, faces, np.stack([x.ravel(), z.ravel()], axis=1)).reshape(x.shape)


def front_at(vertices, faces, points):
    """The y of the chest's most forward surface straight in front of each of `points`, rows of (x, z); NaN where nothing is."""
    vertices, faces, points = np.asarray(vertices, float), np.asarray(faces, int), np.asarray(points, float).reshape(-1, 2)
    corners = vertices[faces]  # (T, 3, 3)
    if not len(points):
        return np.zeros(0)
    near =((corners[:, :, 0].max(1) >= points[:, 0].min()) & (corners[:, :, 0].min(1) <= points[:, 0].max())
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
        best[start:start + 256] = np.where(inside, y, -np.inf).max(axis=1, initial=-np.inf)
    return np.where(np.isfinite(best), best, np.nan)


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


def peaks(vertices, faces, middle, centre, side):
    """(rows, columns, y) of the points of the chest's most forward surface where it may come furthest through a
    badge of side `side` centred at (`middle`, `centre`), in the badge's grid units (rows up, columns to the
    viewer's right): its vertices inside the square, and where its edges cross the lines the badge's triangles
    meet along (each row and column of the grid, and each cell's diagonal). Between those the chest and the badge
    are both flat, so neither comes further through the other than at one of them."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    grid = lambda points: ((points[:, 2] - centre) / side * GRID + GRID / 2, (middle - points[:, 0]) / side * GRID + GRID / 2)
    corners = vertices[faces]
    near = ((corners[:, :, 0].max(1) >= middle - side / 2) & (corners[:, :, 0].min(1) <= middle + side / 2)
            & (corners[:, :, 2].max(1) >= centre - side / 2) & (corners[:, :, 2].min(1) <= centre + side / 2))
    found = [vertices[np.unique(faces[near])]]
    edges = np.unique(np.sort(np.concatenate([faces[near][:, [0, 1]], faces[near][:, [1, 2]], faces[near][:, [2, 0]]]), axis=1), axis=0)
    start, end = vertices[edges[:, 0]], vertices[edges[:, 1]]
    (r0, c0), (r1, c1) = grid(start), grid(end)
    for v0, v1 in ((r0, r1), (c0, c1), (r0 - c0, r1 - c1)):  # rows, columns, diagonals
        span = np.abs(v1 - v0) > 1e-12
        low, high = np.ceil(np.minimum(v0, v1)), np.floor(np.maximum(v0, v1))
        count = np.where(span, np.maximum(high - low + 1, 0), 0).astype(int)
        edge = np.repeat(np.arange(len(edges)), count)
        k = low[edge] + np.arange(count.sum()) - np.repeat(np.cumsum(count) - count, count)
        t = ((k - v0[edge]) / (v1[edge] - v0[edge]))[:, None]
        found.append(start[edge] + t * (end[edge] - start[edge]))
    points = np.concatenate(found)
    r, c = grid(points)
    keep = (r >= -1e-9) & (r <= GRID + 1e-9) & (c >= -1e-9) & (c <= GRID + 1e-9)
    points, r, c = points[keep], r[keep], c[keep]
    surface = front_at(vertices, faces, points[:, [0, 2]])
    ahead = np.isfinite(surface) & (points[:, 1] >= surface - 1e-6)  # on the most forward surface, not behind it
    return np.clip(r[ahead], 0, GRID), np.clip(c[ahead], 0, GRID), points[ahead, 1]


def wide_gap(gap, seen, step):
    """How far a badge stands off the chest over a patch at least `DIP` across every way where a print shows: the
    most of the least gap in any disc `DIP` across of `gap` (a grid of badge-minus-chest samples `step` apart, NaN
    where no chest is) that `seen` shows a print all over. A disc, so a gap running slantwise counts as one running
    along the grid. A narrower dip is a crease the print bridges, not a gap it hangs over."""
    from numpy.lib.stride_tricks import sliding_window_view
    gap, seen = np.asarray(gap, float), np.asarray(seen, bool)
    size = int(min(np.ceil(DIP / step - 1e-9) + 1, *gap.shape))  # samples a side that span DIP
    held = np.where(seen & np.isfinite(gap), gap, -np.inf)
    offset = np.arange(size) - (size - 1) / 2  # the disc fills the window, whose side spans DIP or a little more
    disc = np.hypot(offset[:, None], offset[None]) <= (size - 1) / 2 + 1e-9
    windows = sliding_window_view(held, (size, size))[..., disc]  # each window's samples inside its disc
    return max(float(windows.min(axis=-1).max()), 0.0)


def fine_seen(shown, steps):
    """Which of a `steps` square grid of samples over the badge lie in a cell a print shows in (`visible`)."""
    cell = np.clip((np.arange(steps) / (steps - 1) * GRID).astype(int), 0, GRID - 1)
    return visible(shown)[cell][:, cell]


def visible(shown):
    """Which cells of the badge's grid some print shows in, (`GRID`, `GRID`), from `cover`'s corners: a cell whose
    every corner a print shows round. A cell that shows art has it round all four of its corners."""
    shown = np.asarray(shown, float)
    return np.minimum.reduce([shown[:-1, :-1], shown[:-1, 1:], shown[1:, :-1], shown[1:, 1:]]) > 0.1


def standoff(chest, badge, shown=None):
    """(through, off) of a badge over a chest, both (vertices, faces) in body space (a compiled model's, as
    `measure.mesh` and `badge_mesh` read them): how far the chest comes through the badge, read at the chest's
    `peaks` and at the badge's own vertices, where alone the two flat-faced surfaces can cross; and how far the
    badge stands off the chest where a print shows (`shown`, `cover`), as `place` reads it: at the badge's corners,
    and over any patch `DIP` square (`wide_gap`). A badge laid by `lay` stands `LIFT` / 2 clear, so `through` is
    about -0.001; `off` is held to `OFF`."""
    (chest_v, chest_f), (badge_v, badge_f) = ((np.asarray(v, float), np.asarray(f, int)) for v, f in (chest, badge))
    shown = cover() if shown is None else np.asarray(shown, float)
    low, high = badge_v.min(0), badge_v.max(0)
    middle, centre, side = (low[0] + high[0]) / 2, (low[2] + high[2]) / 2, high[0] - low[0]
    r, c, y = peaks(chest_v, chest_f, middle, centre, side)
    at = np.stack([middle - (c - GRID / 2) * side / GRID, centre + (r - GRID / 2) * side / GRID], axis=1)
    chest_over = y - front_at(badge_v, badge_f, at)  # the chest in front of the badge at the chest's peaks
    badge_over = front_at(chest_v, chest_f, badge_v[:, [0, 2]]) - badge_v[:, 1]  # and at the badge's vertices
    over = np.concatenate([chest_over, badge_over])
    over = over[np.isfinite(over)]
    through = float(over.max()) if len(over) else float('-inf')
    corner_r = np.clip(np.round((badge_v[:, 2] - centre) / side * GRID + GRID / 2).astype(int), 0, GRID)
    corner_c = np.clip(np.round((middle - badge_v[:, 0]) / side * GRID + GRID / 2).astype(int), 0, GRID)
    corners = -badge_over[(shown[corner_r, corner_c] > 0.1) & np.isfinite(badge_over)]
    steps = GRID * FINE + 1
    across = np.linspace(-side / 2, side / 2, steps)
    gap = front(badge_v, badge_f, middle - across, centre + across) - front(chest_v, chest_f, middle - across, centre + across)
    patch = wide_gap(gap, fine_seen(shown, steps), side / (steps - 1))
    return through, max(float(corners.max()) if len(corners) else 0.0, patch)


def badge_mesh(blob, name, world):
    """(vertices, faces) of a compiled chest's print badge, moved into body space by its bone's bind matrix `world`."""
    from tools.headkit import native_reader
    world = np.asarray(world, float)
    meshes = [mesh for mesh in native_reader.decode(blob, name, require_tangents=False, apply_rigid_transforms=True, allow_constant_alpha=True)
              if ((mesh.get('textures') or [''])[0] or '').lower() == STRIP]
    require(meshes, f'{name}: the model has no mesh on the print strip')
    offsets = np.cumsum([0] + [len(mesh['position']) for mesh in meshes])
    vertices = np.concatenate([mesh['position'] for mesh in meshes]) @ world[:3, :3].T + world[:3, 3]
    return vertices, np.concatenate([np.asarray(mesh['faces'], int) + offset for mesh, offset in zip(meshes, offsets)])


def lay(vertices, faces, middle, centre, side):
    """The badge of side `side` centred at (`middle`, `centre`) on the chest's front: (points, faces, uvs), how
    far each corner of its grid stands in front of the surface straight under it, how many samples found no
    chest, how far the surface still comes through it (`through`), and how far the badge stands in front of the
    surface at each sample of the fine grid (`apart`, NaN where no chest is: a dip between corners). Each corner stands `LIFT` in front of the
    surface under it; a cell the surface still bulges through, read on the two triangles the cell is drawn as,
    lifts its corners by as much, until none does or `ROUNDS` have run."""
    steps = GRID * FINE + 1
    across = np.linspace(-side / 2, side / 2, steps)
    surface = front(vertices, faces, middle - across, centre + across)  # columns run to the viewer's right (-x), rows up
    missed = int(np.isnan(surface).sum())
    filled = np.where(np.isnan(surface), np.nanmax(surface) if missed < surface.size else 0.0, surface)
    under = filled[::FINE, ::FINE]
    corners = under + LIFT
    # The samples of the surface the badge must stand in front of, in grid units (rows up, columns to the viewer's
    # right): the fine grid, and the points where the chest may come furthest through it (`peaks`): a fold
    # narrower than the grid's spacing came 2.1 to 3.5 mm through the badges of three 6020 chests (2026-12-04).
    grid = np.arange(steps) / FINE
    rows, columns = np.meshgrid(grid, grid, indexing='ij')
    more = peaks(vertices, faces, middle, centre, side)
    r, c, y = (np.concatenate([one.ravel(), extra]) for one, extra in zip((rows, columns, filled), more))
    r0 = np.clip(np.floor(r).astype(int), 0, GRID - 1)
    c0 = np.clip(np.floor(c).astype(int), 0, GRID - 1)
    t, s = r - r0, c - c0
    # each cell is drawn as two triangles split from its corner (row, column) to (row + 1, column + 1) (`faces_out`
    # below), and the badge is read on them: a cell's four corners need not lie in one plane (review of PR 235)
    upper = t <= s
    for rounds in range(ROUNDS + 1):
        a, b, cc, d = corners[r0, c0], corners[r0, c0 + 1], corners[r0 + 1, c0 + 1], corners[r0 + 1, c0]
        read = np.where(upper, a + s * (b - a) + t * (cc - b), a + t * (d - a) + s * (cc - d))
        bulge = np.full((GRID, GRID), -np.inf)
        np.maximum.at(bulge, (r0, c0), y + LIFT / 2 - read)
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
    # how far the badge stands off the chest at each sample of the fine grid, read on its triangles: inside the cells too
    apart = np.where(np.isnan(surface), np.nan, (read[:steps * steps] - y[:steps * steps]).reshape(steps, steps))
    return (points, faces_out, np.stack([u.ravel(), v.ravel()], axis=1)), corners - under, missed, through, apart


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
        made, standing, missed, through, apart = lay(vertices, faces, middle, centre, side)
        # off at the corners, and over any patch `DIP` square inside the cells a print shows in: a wide dip between
        # corners hid under the corners' measure (review of PR 235); a narrower crease the print bridges
        off = max(float((standing * (shown > 0.1)).max()), wide_gap(apart, fine_seen(shown, len(apart)), side / (len(apart) - 1)))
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


def _outfit(name):
    """The handoff's outfit entry that holds chest model `name`."""
    import json
    handoff = json.loads((Path(__file__).resolve().parents[2] / 'docs' / 'armorkit' / 'parts-handoff.json').read_text(encoding='utf-8'))
    outfit = next((one for one in handoff['outfits'] if any(resource['name'] == name + '.mdl' for resource in one['resources'])), None)
    require(outfit is not None, f'{name}: the handoff records no outfit with this chest')
    return outfit


def run(output, body_pack, number, *, body='pmh0', pack='srn_parts', game=None, resources=(), recentre=False):
    """Give the published chest `number` of `body` in `pack` the print's badge (`place`), write and gate it: the
    record, also written as `<output>/bake.json`. The chest is read back from its compiled model and compiled
    again with the badge as its last node; nothing else of it changes, and the gate `kept` holds every triangle
    of it to the published one. Needs `game`: the published model is compiled.

    With `recentre`, the chest is first moved sideways until it is symmetric about the body's midline
    (`recentre.Shift`), its own gates (`recentre.gates`) join the print's, the record holds the move as
    `recentre`, and `kept` holds every triangle to the published one moved (`recentre.kept`)."""
    import json

    from . import export, measure
    require(game is not None, 'A published chest is read back and compiled again with the game folder: give it')
    name = registry.model_name(body, 'chest', number)
    published = Path(pack) / (name + '.mdl')
    require(published.is_file(), f'{published} is no published chest')
    bones = measure.rig((Path(body_pack) / (body + '.mdl')).read_bytes())
    vertices, faces = measure.mesh(published.read_bytes(), name, bones['torso_g'])
    bone = np.asarray(bones['torso_g'], float)
    # a chest that shows the print already is given it afresh: its old badge goes (`measure.mesh` never read it)
    text, shift, shift_failures = without_badge(export.decompiled(published, game=game), name), None, []
    if recentre:
        from . import recentre as recentring
        from . import seams
        parts = measure.body(body_pack, body)[1]
        shift = recentring.Shift(bones, parts, body, _outfit(name)['tier'])
        shift.fit(vertices, faces)
        text = recentring.shifted_text(text, name, shift, bone)
        before, vertices = np.asarray(vertices, float), shift(vertices)
        contract = seams.load_contract()
        held = contract['joints']['neck']['bodies'].get(body)
        neck = (*seams.plane(bones, 'neck', 'c'), held['bend'][contract['designBend']] if held else None, {**seams.ENDS, **contract.get('ends', {})})
        shift_report, shift_failures = recentring.gates(shift, before, vertices, faces, parts, neck=neck)
        shift_failures = [f'{name}: recentred: {reason}' for reason in shift_failures]
    (points, badge_faces, uvs), report = place(vertices, faces, bones)
    local = export.to_bone(points, bone)
    normals = export.to_bone(export.vertex_normals(points, badge_faces), bone, direction=True)
    text = with_badge(text, name, node_text(name, local, badge_faces, uvs, normals))
    ascii_dir, written = Path(output) / 'ascii', Path(output) / 'resources'
    for made in (ascii_dir, written):
        made.mkdir(parents=True, exist_ok=True)
    (ascii_dir / (name + '.mdl')).write_text(text, encoding='cp1252', newline='\n')
    write(written)
    compiled = export.compile_models([ascii_dir / (name + '.mdl')], written, game=game, resources=[pack, *resources])
    failures = shift_failures + [f'{name}: the print: {reason}' for reason in logo.reads_right(points, badge_faces, uvs, OUTWARD, UP)]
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
    elif shift is not None:  # each triangle where the move put it, matched to its nearest
        off = recentring.kept(kept, again, shift, bone)
        if off > recentring.KEPT:
            failures.append(f'{name}: compiled again, the chest is not the published one moved: a triangle lies {off:.6f} from it')
    elif len(kept) and float(np.abs(kept - again).max()) > 1e-5:
        failures.append(f'{name}: compiled again, the chest is not the published one: a corner moved by up to {float(np.abs(kept - again).max()):.6f}')
    if len(soup(blob, name)) - len(again) != len(badge_faces):
        failures.append(f'{name}: the compiled model does not hold the print\'s {len(badge_faces)} triangles')
    else:  # the compiled model itself, not `lay`'s own samples: a sampling slip in `lay` once passed its own gate
        through, off = standoff(measure.mesh(blob, name, bone), badge_mesh(blob, name, bone))
        report['compiled'], report['compiledOff'] = round(through, 5), round(off, 5)
        if through > THROUGH:
            failures.append(f'{name}: as compiled, the chest comes {through * 1000:.2f} mm through the print')
        if off > OFF + THROUGH:
            failures.append(f'{name}: as compiled, the print stands {off * 100:.2f} cm off the chest where a print shows, more than {OFF * 100:.0f} cm')
    outfit = _outfit(name)
    made = {'model': outfit['model'], 'body': body, 'number': number, 'tier': outfit['tier'], 'models': {'chest': name}, 'print': record(), 'compiled': len(compiled),
            'over': {'pack': Path(pack).name, 'sha256': hashlib.sha256(published.read_bytes()).hexdigest()},
            'gates': {'passed': not failures, 'failures': failures, 'triangles': int(len(badge_faces)), 'fit': report}}
    if shift is not None:
        made['recentre'] = {**shift.report, 'gates': shift_report}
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
