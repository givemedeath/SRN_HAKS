"""A whole building built in code: four walls with real depth, a parapet, a sunk roof and what stands on it, written as a
model folder (model.glb, its maps and built.json) that a game set reads as it reads a Meshy download, for a tile group
and a placeable alike (user, 2026-12-29: the street fronts of `docs/envkit/buildings-plan.md`). `envkit built` makes those of a set
file `{"buildings": {name: spec}}` (`run`).

`shed` makes a plain box under a painted skin. A street front painted so is flat: its shop windows, its piers and its
cornice are one plane, and what stood on its roof was left out. Here a wall is one flat, square-on picture laid over a
relief: rectangles of it stand back (a window, a door, a shop front) or out (a pier, a cornice, a sill), and the sides
of every step carry the wall's own picture on round the edge. So nothing but the walls has to be drawn, and no picture
is pulled out of an angled view.

Measures are in metres. A spec:

    {"shape": "building", "size": [width, depth, height],
     "pictures": {"<name>": {"reference": "<file>", "size": [across, up], "corners": [[x, y] * 4], "fine": 1.5, "trim": true},
                  "<name>": {"colour": [r, g, b], "size": [across, up]}},
     "walls": {"front": "<picture>", "right": {"picture": "<picture>", "from": 0.0, "mirror": true}, "rear": ..., "left": ...},
     "relief": {"front": [{"at": [left, foot, right, top], "out": -0.3, "glass": true, "arch": 0.8}, ...]},
     "roof": {"picture": "<picture>", "deep": 0.5, "thick": 0.3, "cap": "<picture>", "inside": "<picture>"},
     "parts": [{"on": "front", ...}], "door": {"on": "front", "at": 4.5}, "roughness": 0.88, "bump": 2.0}

`size` is the building from wall face to wall face and from the ground to the top of its parapet. A picture with a
`reference` states the metres it shows across and up; without `corners` it is the whole file, or with `trim` the subject
on its plain ground (a sign, an air conditioner), whose ground is then filled from its edge. One with a `colour` is a plain
painted surface with a little wear. `fine` lays a picture on that many times as many texels a metre as the rest has: the
street front over the back.

A place on a wall is told as one faces that wall from outside: metres from its left end and up from the ground. `right`
and `left` are the building's as one faces its front. A wall may start `from` some metres into its picture and may show it mirrored, so
one picture serves two walls: a picture with lettering on it is not mirrored. Glass on a picture two walls show is stated on both.

`relief`: rectangles of a wall and how far each stands `out` of it, back where less than 0; a later one wins over an earlier. Where a
rectangle reaches a wall's end it goes round the corner to meet the next wall, whatever that stands out by at that height: state a
cornice on all four and it is closed at the corners. `arch` rounds a set-back rectangle's top, by that rise, off the
building's corners and its top: the corners over it are filled level with the wall beside and above, or where `face` says, no further out. `glass` marks what is lit from within at
night and shines by day; built.json gives its boxes as `lit`, which the game set copies. The colour is darkened a little where
a surface lies behind its neighbours, as a recess is.

`roof` lies `deep` under the top of a parapet `thick` metres wide. The parapet's inner faces show the wall outside them, read through
it; where that wall bears a painted name, or glass within the parapet's depth and width of its top, state a plain picture as wide as the longest wall as `inside`, or the name shows there backwards and the glass is refused.
`cap`, a picture for the parapet's top, is as wide too; without `inside` it lines the parapet as well.

`parts` hang on a wall (`"on": "front"`) or stand on the roof (`"on": "roof"`, with `"facing"` the wall they look the same way as,
front where left out). Theirs are the same places: across and up as one faces that wall, up from the roof for what stands on it,
and out from the wall's face, less than 0 behind it (on the roof all of them are). A part is one of:

- `"box": [left, foot, right, top], "out": [near the wall, far from it]`, painted with `front`, `side` and `top`, names of pictures (`skin` where one is left out);
- `"plate": [left, foot, right, top], "out": [...], "front": "<picture>"`: a board or a cloth cut to the outline its trimmed picture has (`_profile`);
- `"pipe": [[across, up, out], ...], "thick"`: a round pipe with rounded corners (`bend`, twice its thickness where left out);
- `"turned": [[along, radius], ...], "at": [across, up, out], "axis": [0, 1, 0]`: a turned solid (a vent, a mast, a dish), `along` from its foot. An end whose
  ring has a radius is left open: end it at 0 where one can see it;
- `"rail": [[across, out], ...], "high": 1.0`: a handrail with posts and a middle rail, standing at `foot`;

each with `skin`, the picture its plain faces take, and `"glow": true` for one that is lit (a lamp's glass). A glowing tube is lit in one box
round it: state one that runs round a board as a pipe for each leg. An unlit part does not show a wall's picture that has glass. A part that touches
neither the building nor another part is refused: it would hang in the air. So is one that reaches under the ground."""
import hashlib
import json
from pathlib import Path

import numpy as np

from . import built, fresh, local, require, track
from .blocks import pack
from .reference import NAME
from .shed import STRETCH

SIZE = 4096
PAD = 12  # pixels of a picture's own edge repeated round it: the maps ship at half this size, and their smaller copies mix neighbours
WALLS = ('front', 'right', 'rear', 'left')  # in the order one meets them going round to the right: each ends where the next begins
FACING = {'front': 90, 'right': 180, 'rear': 270, 'left': 0}  # degrees a door in that wall faces, as a game set states it
KINDS = ('box', 'plate', 'pipe', 'turned', 'rail')
FACES = ('skin', 'front', 'side', 'top', 'under', 'rear')  # what a part names pictures as
SHADE, SHADE_REACH = 0.5, 0.22  # how much a deep recess is darkened, and over how many metres of its edge
PROFILE = 64  # columns a plate's outline is cut in
LOOSE = 0.03
NEAR = 0.02  # metres two walls' statements of one window may differ by
KEEP = 0.002  # metres the light of a tube or a cut-out keeps off what it lies on
SPILT = 0.01  # square metres of something else that a glowing part would light
SIDES = 10
GLASS_ROUGHNESS = 0.3
MOST = 120  # parts


def _axes(size, wall):
    """(the foot of the wall's left end as one faces it, the way along it to its right, the way out of it)."""
    width, depth, _ = size
    return {'front': (np.array([width / 2, depth / 2, 0.0]), np.array([-1.0, 0, 0]), np.array([0, 1.0, 0])),
            'right': (np.array([-width / 2, depth / 2, 0.0]), np.array([0, -1.0, 0]), np.array([-1.0, 0, 0])),
            'rear': (np.array([-width / 2, -depth / 2, 0.0]), np.array([1.0, 0, 0]), np.array([0, -1.0, 0])),
            'left': (np.array([width / 2, -depth / 2, 0.0]), np.array([0, 1.0, 0]), np.array([1.0, 0, 0]))}[wall]


def length(size, wall):
    """How long a wall is."""
    return size[0] if wall in ('front', 'rear') else size[1]


def _wall(spec, wall):
    """{picture, from, mirror} of a wall, however it is stated."""
    stated = spec['walls'][wall]
    return {'from': 0.0, 'mirror': False, **(stated if isinstance(stated, dict) else {'picture': stated})}


def _over(spec, wall, other, u):
    """Where along another wall with the same picture a place along this one is shown."""
    own, its = _wall(spec, wall), _wall(spec, other); end = own['from'] + (length(spec['size'], wall) - u if own['mirror'] else u)
    return length(spec['size'], other) - (end - its['from']) if its['mirror'] else end - its['from']


def _again(spec, wall, left, right):
    """[(wall, from, to)] of the walls laid after this one that show any of a stretch of it, and where along them the stretch lies: past
    an end of that wall, where it shows only some."""
    found = []
    for later in WALLS[WALLS.index(wall) + 1:]:
        a, b = sorted(_over(spec, wall, later, end) for end in (left, right))
        if _wall(spec, later)['picture'] == _wall(spec, wall)['picture'] and b > NEAR and a < length(spec['size'], later) - NEAR:
            found.append((later, a, b))
    return found


def _bow(one, u):
    """How high an arched rectangle's opening reaches at places along its wall; over that it is filled level with the wall."""
    left, _, right, top = one['at']; return top - one['arch'] * (1 - np.sqrt(np.clip(1 - ((u - (left + right) / 2) / ((right - left) / 2)) ** 2, 0, 1)))


def patches(spec):
    """{patch of the maps: the picture on it}. A part that glows has patches of its own, `<picture>#<part>`: what is lit is told by
    where a patch lies on the model, so of lamps that shared one only the last drawn would be lit and have a halo."""
    parts = spec.get('parts', []); used = lambda part: {part[key] for key in FACES if key in part}; glowing = [(index, name) for index, part in enumerate(parts) if part.get('glow') for name in sorted(used(part))]
    plain = {name for part in parts if not part.get('glow') for name in used(part)} | {_wall(spec, wall)['picture'] for wall in WALLS} | {spec['roof'][key] for key in ('picture', 'cap', 'inside') if key in spec['roof']}
    return {**{name: name for name in spec['pictures'] if name in plain}, **{f'{name}#{index}': name for index, name in glowing}}


def layout(spec):
    """({patch: (x, y, wide, high)} in pixels of the maps, pixels per metre)."""
    wanted = [(patch, 'face', tuple(value * spec['pictures'][name].get('fine', 1.0) for value in spec['pictures'][name]['size'])) for patch, name in patches(spec).items()]
    spots, scale = pack(wanted, SIZE, PAD)
    return {name: spot for (name, _), spot in spots.items()}, scale


def grid(spec):
    """({wall: places along it}, heights, {wall: how far out each cell stands, (columns, rows)}): the relief as cells. The heights
    are every wall's, so that what goes round a corner meets."""
    size = spec['size']; relief = spec.get('relief', {}); tidy = lambda values: np.array(sorted({round(float(one), 4) for one in values}))
    across = {wall: tidy([0, length(size, wall), *(edge for one in relief.get(wall, []) for edge in (one['at'][0], one['at'][2]))]) for wall in WALLS}
    heights = tidy([0, size[2], *(edge for wall in WALLS for one in relief.get(wall, []) for edge in (one['at'][1], one['at'][3]))]); out = {}
    for wall in WALLS:
        cells = np.zeros((len(across[wall]) - 1, len(heights) - 1)); middle, level = (across[wall][1:] + across[wall][:-1]) / 2, (heights[1:] + heights[:-1]) / 2
        for one in relief.get(wall, []):
            left, foot, right, top = one['at']; cells[np.ix_((middle > left) & (middle < right), (level > foot) & (level < top))] = one['out']
        out[wall] = cells
    return across, heights, out


def _ends(size, wall, across, out):
    """(left, right) of each cell of a wall along it, (columns, rows): the first and the last run to where the walls beside it stand."""
    rows = out[wall].shape[1]; left, right = (np.repeat(edges[:, None], rows, 1) for edges in (across[wall][:-1], across[wall][1:])); index = WALLS.index(wall)
    left[0], right[-1] = -out[WALLS[index - 1]][-1], length(size, wall) + out[WALLS[(index + 1) % 4]][0]
    return left, right


def _arches(spec, wall):
    """[(an arched rectangle, how far out what fills its corners stands, the least the wall round it does)]: beside the arch and over
    it. The first is the `face` it states, or the second."""
    rows = [one for one in spec.get('relief', {}).get(wall, []) if 'arch' in one]
    if not rows:
        return []
    across, heights, out = grid(spec); cells = out[wall]; near = lambda edges, value: int(np.abs(edges - value).argmin()); found = []
    for one in rows:
        left, _, right, top = one['at']; a, b, c = near(across[wall], left), near(across[wall], right), near(heights, top); beside = heights[1:c + 1] > top - one['arch'] + 1e-6
        round_ = float(min(cells[a - 1, :c][beside].min(), cells[b, :c][beside].min(), cells[a:b, c].min())); found.append((one, one.get('face', round_), round_))
    return found


def _meet(spec):
    """[(wall, wall)] whose recesses run into each other inside the building."""
    size = spec['size']; across, _, out = grid(spec); hollows = {}
    for wall in WALLS:
        origin, along, outward = _axes(size, wall); ends = [np.stack([origin[axis] + along[axis] * u + outward[axis] * off for axis in (0, 1)]) for u, off in zip(_ends(size, wall, across, out), (np.zeros_like(out[wall]), out[wall]))]
        hollows[wall] = np.minimum(*ends), np.maximum(*ends), out[wall] < 0
    meet = lambda one, two: bool(((np.minimum(one[1][:, :, None], two[1][:, None]) - np.maximum(one[0][:, :, None], two[0][:, None]) > 1e-6).all(0) & one[2][:, None] & two[2][None]).any())
    return [(wall, other) for index, wall in enumerate(WALLS) for other in WALLS[index + 1:] if meet(hollows[wall], hollows[other])]


class _Made(track._Mesh):
    """A mesh whose faces are laid by the name of the picture they show, at metres of it."""
    def __init__(self, spec):
        super().__init__(); self.pictures = spec['pictures']; self.spots, _ = layout(spec); self.own = ''  # ending of the patches of the part being laid, where it has its own

    def uv(self, name, across, up):
        """Where the maps hold a place of a picture, metres from its left and foot; past its edge, its edge."""
        x, y, wide, high = self.spots[name + self.own]; size = self.pictures[name]['size']
        return ((x + min(max(across / size[0], 0.0), 1.0) * wide) / SIZE, (y + (1 - min(max(up / size[1], 0.0), 1.0)) * high) / SIZE)

    def face(self, name, corners, places, facing):
        """Four corners in order round a face, and the metres of the picture each shows."""
        corners = np.asarray(corners, float); kept = [index for index in range(4) if np.linalg.norm(corners[index] - corners[index - 1]) > 1e-6]
        if len(kept) == 3:  # a corner drawn out to nothing, as at the crown of an arch
            facing = np.asarray(facing, float) / np.linalg.norm(facing); self.smooth(name, corners[kept], [places[index] for index in kept], [facing] * 3)
        elif np.linalg.norm(np.cross(corners[2] - corners[0], corners[3] - corners[1])) > 1e-9:
            self.quad(corners, [self.uv(name, *place) for place in places], facing)

    def smooth(self, name, corners, places, normals):
        """Three or four corners with a normal at each."""
        corners, normals = np.asarray(corners, float), np.asarray(normals, float); start = len(self.vertices)
        self.vertices += list(corners); self.uvs += [np.asarray(self.uv(name, *place), float) for place in places]; self.normals += list(normals)
        for a, b, c in ((0, 1, 2), (0, 2, 3))[:len(corners) - 2]:
            way = np.cross(corners[b] - corners[a], corners[c] - corners[a])
            if np.linalg.norm(way) > 1e-10:
                self.faces.append([start + a, start + b, start + c] if way @ normals[[a, b, c]].sum(0) > 0 else [start + a, start + c, start + b])


def _walls(spec, made):
    """The walls: first the sides of every step in them, then their faces. A side shows the strip of the picture beside it, which a
    face shows too, and the converter lights a texel by where the last face drawn with it stands: with the sides last, the end of a
    window's reveal that touches the glass lit a line on the wall as far from the window as the reveal is deep (2026-12-29)."""
    size = spec['size']; across, heights, out = grid(spec); rows = len(heights) - 1; fronts = []
    for index, wall in enumerate(WALLS):
        origin, along, outward = _axes(size, wall); cells = out[wall]; edges = across[wall]; long = length(size, wall); shown = _wall(spec, wall); name = shown['picture']
        before, after = out[WALLS[index - 1]][-1], out[WALLS[(index + 1) % 4]][0]  # how far out the walls beside it stand at the corners

        def at(edge, row, off):  # an end of the wall lies where the next wall's face is at that height
            u = -before[row] if edge == 0 else long + after[row] if edge == len(edges) - 1 else edges[edge]
            return u, off
        point = lambda place, z: origin + along * place[0] + outward * place[1] + np.array([0, 0, z])
        read = lambda u, z: ((shown['from'] + (long - min(max(u, 0), long) if shown['mirror'] else min(max(u, 0), long))), z)
        arches = _arches(spec, wall); late = []  # (how far out, whether it fills an arch's corners, the face): the furthest out last
        for column in range(len(edges) - 1):
            for row in range(rows):
                off = cells[column, row]; low, high = heights[row], heights[row + 1]; a, b = at(column, row, off), at(column + 1, row, off)
                cell = (name, [point(a, low), point(b, low), point(b, high), point(a, high)], [read(edges[column], low), read(edges[column + 1], low), read(edges[column + 1], high), read(edges[column], high)], outward)
                if any(off > face and one['at'][0] - 1e-4 <= edges[column] < one['at'][2] - 1e-4 and one['at'][1] - 1e-4 <= low < one['at'][3] - 1e-4 for one, face, _ in arches):  # it hides some of what fills an arch's corners
                    late.append((off, False, cell))
                else:
                    fronts.append(cell)
                if column + 2 < len(edges) and cells[column + 1, row] != off:  # a step to the next cell: its side carries on the picture of the one that stands out
                    other = cells[column + 1, row]; u = edges[column + 1]; deep = abs(off - other); near = u - deep if off > other else u + deep; lo, hi = min(off, other), max(off, other)
                    made.face(name, [point((u, lo), low), point((u, hi), low), point((u, hi), high), point((u, lo), high)], [read(near, low), read(u, low), read(u, high), read(near, high)], along if off > other else -along)
                if row + 1 < rows and cells[column, row + 1] != off:  # and one to the cell above: a sill, a lintel, a cornice's top
                    other = cells[column, row + 1]; deep = abs(off - other); near = high - deep if off > other else high + deep; c, d = at(column, row + 1, other), at(column + 1, row + 1, other)
                    inner, own = (near, high) if off > other else (high, near)  # of the upper cell's edge and of this one's
                    made.face(name, [point(a, high), point(b, high), point(d, high), point(c, high)], [read(edges[column], own), read(edges[column + 1], own), read(edges[column + 1], inner), read(edges[column], inner)], (0, 0, 1) if off > other else (0, 0, -1))
        for one, face, _ in arches:
            late += [(face, True, filled) for filled in _arch(made, name, one, face, point, read)]
        fronts += [face for _, _, face in sorted(late, key=lambda one: one[:2])]
    for front in fronts:
        made.face(*front)


def _arch(made, name, one, face, point, read):
    """Lays the arch's underside and returns the faces of what fills the upper corners of a set-back rectangle, `face` metres out as the wall round it is."""
    left, foot, right, top = one['at']; middle, half = (left + right) / 2, (right - left) / 2; back = one['out']; steps = 16
    u = middle - half * np.cos(np.linspace(0, np.pi, steps + 1)); z = _bow(one, u); filled = []
    for a, b, c, d in zip(u, u[1:], z, z[1:]):
        outward = point((0, 1), 0) - point((0, 0), 0); filled.append((name, [point((a, face), c), point((b, face), d), point((b, face), top), point((a, face), top)], [read(a, c), read(b, d), read(b, top), read(a, top)], outward))
        under = np.array([0, 0, -1.0]) * abs(b - a) + (point((1, 0), 0) - point((0, 0), 0)) * (d - c)
        made.face(name, [point((a, back), c), point((b, back), d), point((b, face), d), point((a, face), c)], [read(a, c + face - back), read(b, d + face - back), read(b, d), read(a, c)], under)
    return filled


def _roof(spec, made):
    size = spec['size']; roof = spec['roof']; thick, deep = roof['thick'], roof['deep']; across, _, out = grid(spec); top = size[2]; level = top - deep
    for index, wall in enumerate(WALLS):
        origin, along, outward = _axes(size, wall); long = length(size, wall); shown = _wall(spec, wall); cap = roof.get('cap', shown['picture']); own = 'cap' in roof; edges = across[wall]; cells = out[wall][:, -1]
        before, after = out[WALLS[index - 1]][-1, -1], out[WALLS[(index + 1) % 4]][0, -1]; tall = made.pictures[cap]['size'][1]
        point = lambda u, off, z: origin + along * u + outward * off + np.array([0, 0, z])
        read = lambda u, down: (u if own else shown['from'] + (long - u if shown['mirror'] else u), (tall if own else top) - down)
        for column, off in enumerate(cells):
            u0, u1 = edges[column], edges[column + 1]; a = -before if column == 0 else u0; b = long + after if column == len(cells) - 1 else u1; c, d = max(u0, thick), min(u1, long - thick)
            c, d = min(c, long - thick), max(d, thick)
            made.face(cap, [point(a, off, top), point(b, off, top), point(d, -thick, top), point(c, -thick, top)], [read(u0, 0), read(u1, 0), read(u1, thick), read(u0, thick)], (0, 0, 1))
        lining = roof.get('inside', cap); reads = (lambda u, down: (u, made.pictures[lining]['size'][1] - down)) if 'inside' in roof else read
        made.face(lining, [point(thick, -thick, level), point(long - thick, -thick, level), point(long - thick, -thick, top), point(thick, -thick, top)],
                  [reads(thick, thick + deep), reads(long - thick, thick + deep), reads(long - thick, thick), reads(thick, thick)], -outward)
    name = roof['picture']; tile = made.pictures[name]['size']; x = np.arange(0, size[0] - 2 * thick, tile[0]).tolist() + [size[0] - 2 * thick]; y = np.arange(0, size[1] - 2 * thick, tile[1]).tolist() + [size[1] - 2 * thick]
    origin, along, outward = _axes(size, 'front'); point = lambda u, back: origin + along * (thick + u) - outward * (thick + back) + np.array([0, 0, level])
    for i, (a, b) in enumerate(zip(x, x[1:])):  # the picture is laid there and back, so its edges meet
        for j, (c, d) in enumerate(zip(y, y[1:])):
            u = lambda value: value - a if i % 2 == 0 else tile[0] - (value - a); v = lambda value: value - c if j % 2 == 0 else tile[1] - (value - c)
            made.face(name, [point(a, c), point(b, c), point(b, d), point(a, d)], [(u(a), v(c)), (u(b), v(c)), (u(b), v(d)), (u(a), v(d))], (0, 0, 1))


def _frame(spec, part):
    """What carries a part's places to the building's: (across, up, out) of the wall it is on or faces."""
    size = spec['size']; roof = part['on'] == 'roof'; origin, along, outward = _axes(size, part.get('facing', 'front') if roof else part['on'])
    base = size[2] - spec['roof']['deep'] if roof else 0.0
    return lambda place: origin + along * place[0] + outward * place[2] + np.array([0, 0, base + place[1]]), along, outward


def _profile(image):
    """(tops, feet) of a trimmed picture's subject at PROFILE + 1 places across it, as shares of its height from the top."""
    inside = local.subject(image); columns = np.flatnonzero(inside.any(axis=0)); rows = np.flatnonzero(inside.any(axis=1)); inside = inside[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1]; high, wide = inside.shape
    spots = np.linspace(0, wide - 1, PROFILE + 1).round().astype(int); tops, feet = [], []
    for spot in spots:
        held = np.flatnonzero(inside[:, max(0, spot - 1):spot + 2].any(axis=1)); tops.append(held[0] / high if len(held) else 0.5); feet.append((held[-1] + 1) / high if len(held) else 0.5)
    return np.array(tops), np.array(feet)


def _round(line, bend):
    """A line of corners with each inner one rounded to `bend` metres, or as far as its legs allow."""
    line = [np.asarray(one, float) for one in line]; found = [line[0]]
    for before, corner, after in zip(line, line[1:], line[2:]):
        one, two = before - corner, after - corner; reach = min(bend, np.linalg.norm(one) * 0.45, np.linalg.norm(two) * 0.45); one, two = one / np.linalg.norm(one), two / np.linalg.norm(two)
        found += [corner + one * reach * (1 - t) ** 2 + two * reach * t ** 2 for t in (0, 0.25, 0.5, 0.75, 1)] if reach > 1e-6 and abs(one @ two) < 0.999 else [corner]
    return found + [line[-1]]


def _tube(made, name, line, radius, sides=SIDES):
    """A round pipe along points of the building, its paint laid along it there and back."""
    size = made.pictures[name]['size']; dense = [line[0]]
    for a, b in zip(line, line[1:]):
        count = max(1, int(np.ceil(np.linalg.norm(b - a) / size[1]))); dense += [a + (b - a) * (step + 1) / count for step in range(count)]
    line = np.array(dense); ways = np.gradient(line, axis=0) if len(line) > 2 else np.repeat((line[1] - line[0])[None], 2, 0); ways /= np.linalg.norm(ways, axis=1, keepdims=True)
    side = np.cross(ways[0], [0, 0, 1.0] if abs(ways[0][2]) < 0.9 else [1.0, 0, 0]); rings, distance = [], 0.0; angle = np.linspace(0, 2 * np.pi, sides + 1)
    for spot, way in zip(line, ways):
        side = side - way * (side @ way); side /= np.linalg.norm(side); other = np.cross(way, side); rings.append((spot, np.outer(np.cos(angle), side) + np.outer(np.sin(angle), other)))
    along = lambda value: size[1] - abs(value % (2 * size[1]) - size[1]); round_ = lambda k: size[0] * (0.5 - abs(k / sides - 0.5)) * min(1.0, 2 * np.pi * radius / size[0] * 2)
    for (a, one), (b, two) in zip(rings, rings[1:]):
        step = np.linalg.norm(b - a)
        for k in range(sides):
            made.smooth(name, [a + one[k] * radius, a + one[k + 1] * radius, b + two[k + 1] * radius, b + two[k] * radius], [(round_(k), along(distance)), (round_(k + 1), along(distance)), (round_(k + 1), along(distance + step)), (round_(k), along(distance + step))], [one[k], one[k + 1], two[k + 1], two[k]])
        distance += step
    for (spot, ring), way in ((rings[0], -ways[0]), (rings[-1], ways[-1])):
        for k in range(sides):
            made.smooth(name, [spot, spot + ring[k] * radius, spot + ring[k + 1] * radius], [(0.1, 0.1), (0.1, 0.12), (0.12, 0.12)], [way] * 3)


def _turned(made, name, foot, axis, rings, sides=16):
    """A turned solid from `foot` along `axis`: rings of (metres along, radius)."""
    if sum((b - a) * (r * r + r * s + s * s) for (a, r), (b, s) in zip(rings, rings[1:])) < 0:  # told from its top down: it would face inward
        rings = rings[::-1]
    size = made.pictures[name]['size']; axis = axis / np.linalg.norm(axis); side = np.cross(axis, [0, 0, 1.0] if abs(axis[2]) < 0.9 else [1.0, 0, 0]); side /= np.linalg.norm(side); other = np.cross(axis, side)
    angle = np.linspace(0, 2 * np.pi, sides + 1); ring = np.outer(np.cos(angle), side) + np.outer(np.sin(angle), other); down = 0.0
    for (a, r), (b, s) in zip(rings, rings[1:]):
        slope = np.hypot(b - a, s - r)
        if slope < 1e-9:
            continue
        normal = ring * (b - a) / slope - axis * (s - r) / slope; u = lambda k: size[0] * (0.5 - abs(k / sides - 0.5)) * min(1.0, 4 * np.pi * max(r, s) / size[0]); v = lambda value: size[1] - abs(value % (2 * size[1]) - size[1])
        for k in range(sides):
            made.smooth(name, [foot + axis * a + ring[k] * r, foot + axis * a + ring[k + 1] * r, foot + axis * b + ring[k + 1] * s, foot + axis * b + ring[k] * s], [(u(k), v(down)), (u(k + 1), v(down)), (u(k + 1), v(down + slope)), (u(k), v(down + slope))], [normal[k], normal[k + 1], normal[k + 1], normal[k]])
        down += slope


def _part(spec, part, made, images):
    put, along, outward = _frame(spec, part); up = np.array([0, 0, 1.0]); skin = part.get('skin'); size = lambda name: made.pictures[name]['size']
    if 'box' in part:
        left, foot, right, top = part['box']; near, far = part['out']; front, side, over = part.get('front', skin), part.get('side', skin), part.get('top', skin)
        whole = lambda name, wide, high: [(0, 0), (min(wide, size(name)[0]) if name == skin else size(name)[0], 0), (min(wide, size(name)[0]) if name == skin else size(name)[0], min(high, size(name)[1]) if name == skin else size(name)[1]), (0, min(high, size(name)[1]) if name == skin else size(name)[1])]
        wide, high, deep = right - left, top - foot, far - near; c = lambda a, b, o: put((a, b, o))
        made.face(front, [c(left, foot, far), c(right, foot, far), c(right, top, far), c(left, top, far)], whole(front, wide, high), outward)
        made.face(part.get('rear', skin), [c(right, foot, near), c(left, foot, near), c(left, top, near), c(right, top, near)], whole(part.get('rear', skin), wide, high), -outward)
        made.face(side, [c(right, foot, far), c(right, foot, near), c(right, top, near), c(right, top, far)], whole(side, deep, high), along)
        made.face(side, [c(left, foot, near), c(left, foot, far), c(left, top, far), c(left, top, near)], whole(side, deep, high), -along)
        made.face(over, [c(left, top, far), c(right, top, far), c(right, top, near), c(left, top, near)], whole(over, wide, deep), up)
        made.face(part.get('under', skin), [c(left, foot, near), c(right, foot, near), c(right, foot, far), c(left, foot, far)], whole(part.get('under', skin), wide, deep), -up)
    elif 'plate' in part:
        left, foot, right, top = part['plate']; near, far = part['out']; name = part['front']; tops, feet = _profile(images[name]); high, wide = top - foot, right - left; w, h = size(name)
        a = np.linspace(left, right, PROFILE + 1); u = np.linspace(0, w, PROFILE + 1); hi, lo = top - tops * high, top - feet * high; v, l = h * (1 - tops), h * (1 - feet)
        for k in range(PROFILE):
            j = k + 1; spots = lambda out: [put((a[k], lo[k], out)), put((a[j], lo[j], out)), put((a[j], hi[j], out)), put((a[k], hi[k], out))]
            made.face(name, spots(far), [(u[k], l[k]), (u[j], l[j]), (u[j], v[j]), (u[k], v[k])], outward)
            made.face(skin or name, spots(near), [(u[k], l[k]), (u[j], l[j]), (u[j], v[j]), (u[k], v[k])] if not skin else [(0.1, 0.1), (0.2, 0.1), (0.2, 0.3), (0.1, 0.3)], -outward)
            for level, edge, inner, sign in ((hi, v, -0.02, 1), (lo, l, 0.02, -1)):
                ends = [put((a[k], level[k], far)), put((a[j], level[j], far)), put((a[j], level[j], near)), put((a[k], level[k], near))]
                made.face(name, ends, [(u[k], edge[k]), (u[j], edge[j]), (u[j], edge[j] + inner * h), (u[k], edge[k] + inner * h)], sign * (up * (a[j] - a[k]) - along * (level[j] - level[k])))
        for k, sign, inner in ((0, -1, 0.02), (PROFILE, 1, -0.02)):
            made.face(name, [put((a[k], lo[k], near)), put((a[k], lo[k], far)), put((a[k], hi[k], far)), put((a[k], hi[k], near))], [(u[k] + inner * w, l[k]), (u[k], l[k]), (u[k], v[k]), (u[k] + inner * w, v[k])], sign * along)
    elif 'pipe' in part:
        _tube(made, skin, _round([put(one) for one in part['pipe']], part.get('bend', 2 * part['thick'])), part['thick'] / 2)
    elif 'turned' in part:
        way = put(np.asarray(part.get('axis', [0, 1, 0]), float)) - put((0, 0, 0)); _turned(made, skin, put(part['at']), way, part['turned'])
    else:
        thick, tall, foot = part.get('thick', 0.05), part['high'], part.get('foot', 0.0); line = part['rail']
        for level in (tall, tall * 0.5):
            _tube(made, skin, [put((a, foot + level, o)) for a, o in line], thick / 2, 8)
        for (a, o), (b, q) in zip(line, line[1:]):
            count = max(1, round(np.hypot(b - a, q - o) / 1.3))
            for step in range(count + 1):
                x, y = a + (b - a) * step / count, o + (q - o) * step / count; _tube(made, skin, [put((x, foot, y)), put((x, foot + tall, y))], thick / 2, 8)


def mesh(spec, images=None):
    """(vertices, normals, uvs, faces, [(first vertex, vertex after the last) of each part])."""
    made = _Made(spec); _walls(spec, made); _roof(spec, made); spans = []
    for index, part in enumerate(spec.get('parts', [])):
        made.own = f'#{index}' if part.get('glow') else ''; start = len(made.vertices); _part(spec, part, made, images or {}); spans.append((start, len(made.vertices)))
    vertices, normals, uvs, faces = made.arrays()
    for index, (part, (a, b)) in enumerate(zip(spec.get('parts', []), spans)):
        if part.get('glow') and 'box' not in part:  # its light keeps off what it lies on (`_light`), and its back may show the picture its front does: the side away from there is laid last, and tells
            box, sides = _light(part, index, vertices, faces, spans)
            if sides:
                own = np.flatnonzero((faces[:, 0] >= a) & (faces[:, 0] < b)); middle = vertices[faces[own]].mean(1); off = sum(np.abs(middle[:, axis] - box[end][axis]) for axis, end in sides); faces[own] = faces[own][np.argsort(off.round(5), kind='stable')]
    return vertices, normals, uvs, faces, spans


def loose(spec, vertices, spans):
    """[parts] that touch neither the building nor, through others, anything that does: by the boxes round them."""
    size = spec['size']; x, y, z = size[0] / 2, size[1] / 2, size[2]; thick = spec['roof']['thick']; boxes = [(vertices[a:b].min(0), vertices[a:b].max(0)) for a, b in spans]; floor = z - spec['roof']['deep']
    arches = {wall: _arches(spec, wall) for wall in WALLS}; across, heights, out = grid(spec); held, waiting = [], list(range(len(boxes))); touches = lambda one, a, b: bool((one[0] <= b + LOOSE).all() and (one[1] >= a - LOOSE).all())
    deep = {wall: LOOSE * 2 + max(0.0, -float(cells.min())) for wall, cells in out.items()}; core = np.array([-x + deep['right'], -y + deep['rear'], 0]), np.array([x - deep['left'], y - deep['front'], floor])

    def against(one):  # whether a box meets a wall where it stands: the relief there, not the furthest of it
        if touches(one, *core):
            return True
        corners = np.array([[a, b, 0] for a in (one[0][0], one[1][0]) for b in (one[0][1], one[1][1])])
        for wall in WALLS:
            origin, along, outward = _axes(size, wall); u, off = (corners - origin) @ along, (corners - origin) @ outward; cells = out[wall]
            left, right = _ends(size, wall, across, out)
            if ((u.min() <= right + LOOSE) & (u.max() >= left - LOOSE) & (one[0][2] <= heights[1:] + LOOSE) & (one[1][2] >= heights[:-1] - LOOSE) & (off.min() <= cells + LOOSE) & (off.max() >= np.minimum(cells, -thick) - LOOSE)).any():
                return True
            for arch, face, _ in arches[wall]:  # or what fills the corners over an arch
                a, b = max(u.min(), arch['at'][0]), min(u.max(), arch['at'][2])
                if a <= b and one[1][2] >= min(_bow(arch, a), _bow(arch, b)) - LOOSE and one[0][2] <= arch['at'][3] + LOOSE and off.min() <= face + LOOSE and off.max() >= arch['out'] - LOOSE:
                    return True
        return False
    for index in list(waiting):
        if against(boxes[index]) or boxes[index][0][2] <= LOOSE:
            held.append(index); waiting.remove(index)
    while True:
        found = [index for index in waiting if any(touches(boxes[index], *boxes[other]) for other in held)]
        if not found:
            return waiting
        held += found; waiting = [index for index in waiting if index not in found]


def _picture(name, one, image, wide, high):
    """A picture as the maps hold it, `high` by `wide`: a stated colour with a little wear, or a drawing's face."""
    from PIL import Image
    if 'colour' in one:
        rng = np.random.default_rng(int(hashlib.sha256(name.encode()).hexdigest()[:8], 16)); wear = 0.05 * track._noise(high, wide, rng, 60) + 0.03 * track._noise(high, wide, rng, 6)
        return (np.asarray(one['colour'], float) / 255 * (1 + wear[..., None] * one.get('wear', 1.0))).clip(0, 1)
    image = image.convert('RGB')
    if one.get('trim'):
        from scipy import ndimage
        inside = local.subject(image); columns, rows = np.flatnonzero(inside.any(axis=0)), np.flatnonzero(inside.any(axis=1)); require(len(columns) and len(rows), f'The picture {name} shows nothing on its ground')
        core = ndimage.binary_erosion(inside, iterations=3); core = core if core.any() else inside; near = ndimage.distance_transform_edt(~core, return_distances=False, return_indices=True)
        filled = np.asarray(image)[near[0], near[1]]; image = Image.fromarray(np.where(core[..., None], np.asarray(image), filled)[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1])
    elif 'corners' in one:
        return built.rectify(image, one['corners'], wide, high)
    return np.asarray(image.resize((wide, high), Image.LANCZOS), float) / 255


def stretch(one, image):
    """How far a drawing's proportions are off the metres it states: positive too wide, negative too tall."""
    wide, high = image.size
    if one.get('trim'):
        inside = local.subject(image); columns, rows = np.flatnonzero(inside.any(axis=0)), np.flatnonzero(inside.any(axis=1)); wide, high = columns[-1] + 1 - columns[0], rows[-1] + 1 - rows[0]
    elif 'corners' in one:
        quad = np.asarray(one['corners'], float) * image.size; wide, high = quad[1][0] - quad[0][0], quad[3][1] - quad[0][1]
    return float((wide / high) / (one['size'][0] / one['size'][1]) - 1)


def _panes(spec, wall, places, z):
    """(how far out a wall stands, where it shows glass) at places along it and heights up it, (heights, places)."""
    edges, heights, out = grid(spec)
    column = np.clip(np.searchsorted(edges[wall], places) - 1, 0, len(edges[wall]) - 2); row = np.clip(np.searchsorted(heights, z) - 1, 0, len(heights) - 2)
    off = out[wall][np.ix_(column, row)].T; panes = np.zeros((len(z), len(places)), bool)
    for one in spec.get('relief', {}).get(wall, []):
        left, foot, right, top = one['at']; inside = np.outer((z > foot) & (z < top), (places > left) & (places < right))
        panes = panes | inside if one.get('glass') else panes & ~inside
    for one, face, _ in _arches(spec, wall):  # the corners over an arch are filled level with the wall (`_arch`): no recess and no glass there, but for what stands before them
        left, foot, right, top = one['at']; filled = np.outer((z > foot) & (z < top), (places > left) & (places < right)) & (z[:, None] > _bow(one, places)[None]) & (off <= face); off = np.where(filled, face, off); panes &= ~filled
    return off, panes


def _dark(spec, wall, one, later):
    """Whether some of a wall's glass is no glass on a wall laid later that has the same picture: the light goes by where that wall stands."""
    left, foot, right, top = one['at']; across, heights, _ = grid(spec); fine = lambda edges, low, high: np.unique(np.clip(np.r_[edges, np.linspace(low, high, 33)], low, high))
    u = fine(np.r_[across[wall], _over(spec, later, wall, across[later])], left, right); z = fine(heights, foot, top)
    places, up = ((edges[:-1] + edges[1:]) / 2 for edges in (u, z)); reach = length(spec['size'], later); lit = np.zeros((len(up), len(places)), bool)
    for aside in (-NEAR, 0, NEAR):  # an edge the two walls state that much apart is one edge
        there = _over(spec, wall, later, places + aside)
        for higher in (-NEAR, 0, NEAR):
            lit |= _panes(spec, later, there, up + higher)[1] & (there > 0) & (there < reach)
    return bool((_panes(spec, wall, places, up)[1] & ~lit).any())


def shades(spec, name, wide, high):
    """(how light, 1 or less, each texel of a wall's picture is left; where it is glass): the recesses of the walls that show it."""
    from scipy import ndimage
    across, up = spec['pictures'][name]['size']; light, glass = np.ones((high, wide)), np.zeros((high, wide), bool); u = (np.arange(wide) + 0.5) / wide * across; z = up - (np.arange(high) + 0.5) / high * up
    for wall in WALLS:
        shown = _wall(spec, wall)
        if shown['picture'] != name:
            continue
        long = length(spec['size'], wall); places = u - shown['from']; places = long - places if shown['mirror'] else places; held = (places >= 0) & (places <= long)
        off, panes = _panes(spec, wall, places, z)
        glass |= panes; behind = ndimage.gaussian_filter(off, (SHADE_REACH * high / up, SHADE_REACH * wide / across), mode='nearest') - off
        light = np.where(held[None], np.minimum(light, 1 - SHADE * np.clip(behind / 0.2, 0, 1)), light)
    return np.where(glass, 0.4 + 0.6 * light, light), glass


def maps(spec, images):
    """{base_color, metallic, roughness, normal} as SIZE-square arrays (0-1)."""
    spots, scale = layout(spec); colour = np.full((SIZE, SIZE, 3), 0.3); rough = np.full((SIZE, SIZE), float(spec.get('roughness', 0.88))); walls = {_wall(spec, wall)['picture'] for wall in WALLS}
    held = patches(spec)
    for patch, (x, y, wide, high) in spots.items():
        name = held[patch]; one = spec['pictures'][name]
        if 'reference' in one:
            off = stretch(one, images[name]); require(abs(off) <= STRETCH, f"The picture {name} is {abs(off):.0%} too {'wide' if off > 0 else 'tall'} for its metres; draw it at them, or fit them to it")
        picture = _picture(name, one, images.get(name), wide, high); shine = np.full((high, wide), float(one.get('roughness', spec.get('roughness', 0.88))))
        if name in walls:
            light, glass = shades(spec, name, wide, high); picture = picture * light[..., None]; shine[glass] = GLASS_ROUGHNESS
        around = ((PAD, PAD), (PAD, PAD)); rows, columns = slice(y - PAD, y + high + PAD), slice(x - PAD, x + wide + PAD); colour[rows, columns] = np.pad(picture, (*around, (0, 0)), mode='edge'); rough[rows, columns] = np.pad(shine, around, mode='edge')
    light = colour.mean(axis=2); relief = light - built._blurred(np.repeat(light[..., None], 3, 2), 6).mean(axis=2); strength = float(spec.get('bump', 2.0))
    normal = np.stack([-(np.roll(relief, -1, 1) - np.roll(relief, 1, 1)) * strength, (np.roll(relief, -1, 0) - np.roll(relief, 1, 0)) * strength, np.ones_like(relief)], -1); normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    return {'base_color': colour.clip(0, 1), 'metallic': np.zeros((SIZE, SIZE)), 'roughness': rough, 'normal': normal * 0.5 + 0.5}


def _shared(least, most, low, high):
    """How much of each face lies in a box, in square metres, by the boxes round the faces: twice that of a triangle square to the axes."""
    shared = np.minimum(most, high) - np.maximum(least, low)
    return np.where((shared >= -1e-9).all(1), np.sort(shared, axis=1)[:, 1:].prod(1), 0)


def _light(part, index, vertices, faces, spans, grow=0.02):
    """([low, high], [(axis, end)]): the box a glowing part is lit in, 2 cm round it, and the sides of it that keep off a surface there. A
    part which does not fill its box, as a tube or a cut-out does not, leaves what it lies on bare: a wall, the parapet's top or inner
    face, the roof, the top of another part. Its light ends short of that, or all of it in the box would be lit too."""
    a, b = spans[index]; low, high = vertices[a:b].min(0), vertices[a:b].max(0); box = np.array([low - grow, high + grow]); sides = []
    if 'box' in part:
        return box, sides
    corners = vertices[faces[(faces[:, 0] < a) | (faces[:, 0] >= b)]]; least, most = corners.min(1), corners.max(1); way = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]); way = np.abs(way) / np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-12)
    for axis in range(3):
        for end in (0, 1):
            slab = box.copy(); slab[1 - end][axis] = (low[axis] + KEEP / 2) if end == 0 else (high[axis] - KEEP / 2); flat = way[:, axis] > 0.7
            if _shared(least[flat], most[flat], *slab).sum() / 2 >= SPILT:
                sides.append((axis, end))
    for axis, end in sides:
        box[end][axis] = low[axis] + KEEP if end == 0 else high[axis] - KEEP
    return box, sides


def _spilt(spec, vertices, faces, spans):
    """[(a glowing part, what else stands in its light)]: a board or a pier a tube runs round, of which SPILT or more lies in the tube's box."""
    corners = vertices[faces]; least, most = corners.min(1), corners.max(1); owner = np.full(len(faces), -1); found = []
    for index, (a, b) in enumerate(spans):
        owner[(faces[:, 0] >= a) & (faces[:, 0] < b)] = index
    for index, (part, (a, b)) in enumerate(zip(spec.get('parts', []), spans)):
        if part.get('glow') and 'box' not in part:
            area = _shared(least, most, vertices[a:b].min(0) + KEEP / 2, vertices[a:b].max(0) - KEEP / 2); found += [(index, int(other)) for other in np.unique(owner) if other != index and area[owner == other].sum() / 2 >= SPILT]
    return found


def _borrowed(spec):
    """[(picture, what shows it)] of the roof and the unlit parts that show glass of a wall's picture: they are laid after the walls, and
    the light goes by where the last of all that shows a place of a picture stands, so the window would stay dark."""
    size, roof = spec['size'], spec['roof']; thick, deep = roof['thick'], roof['deep']; found = []

    def glass(name, left, foot, right, top):  # whether a stretch of a picture is glass of some wall
        u, z = (np.arange(low + 0.005, high, 0.01) for low, high in ((left, right), (foot, top)))
        for wall in WALLS:
            shown = _wall(spec, wall); long = length(size, wall); places = u - shown['from']; places = long - places if shown['mirror'] else places; held = places[(places > 0) & (places < long)]
            if shown['picture'] == name and len(held) and len(z) and _panes(spec, wall, held, z)[1].any():
                return True
        return False
    whole = lambda name: glass(name, 0, 0, *spec['pictures'][name]['size'])
    for wall in WALLS:
        shown = _wall(spec, wall); long = length(size, wall); own = roof.get('cap'); name = own or shown['picture']; start = 0 if own else shown['from']; tall = spec['pictures'][name]['size'][1] if own else size[2]
        if glass(name, start, tall - thick - (0 if 'inside' in roof else deep), start + long, tall):
            found.append((name, 'the parapet'))
    if 'inside' in roof and glass(roof['inside'], 0, spec['pictures'][roof['inside']]['size'][1] - thick - deep, max(size[:2]), spec['pictures'][roof['inside']]['size'][1] - thick):
        found.append((roof['inside'], 'the parapet'))
    if whole(roof['picture']):
        found.append((roof['picture'], 'the roof'))
    walls = {_wall(spec, wall)['picture'] for wall in WALLS}
    for index, part in enumerate(spec.get('parts', [])):
        found += [(name, f"part {index} ({part.get('part', next(kind for kind in KINDS if kind in part))})") for name in sorted({part[key] for key in FACES if key in part} & walls) if not part.get('glow') and whole(name)]
    return list(dict.fromkeys(found))


def told(spec, vertices, faces, spans):
    """{height, door, lit}: what the game set copies, on the finished model, which the converter stands on the ground with the middle of its bounds over the origin."""
    middle = np.append((vertices[:, :2].min(0) + vertices[:, :2].max(0)) / 2, 0.0); neat = lambda values: [round(float(one), 3) for one in values]; lit = []

    def box(corners, part, grow=0.02):
        corners = np.asarray(corners, float) - middle; return {'part': part, 'box': [neat(corners.min(0) - grow), neat(corners.max(0) + grow)]}
    for wall in WALLS:
        origin, along, outward = _axes(spec['size'], wall)
        for index, one in enumerate(spec.get('relief', {}).get(wall, [])):
            if one.get('glass') and not _again(spec, wall, one['at'][0], one['at'][2]):  # a wall laid later that shows it tells of it: the light goes by where that one stands, and both are lit
                left, foot, right, top = one['at']; lit.append(box([origin + along * u + outward * one['out'] + np.array([0, 0, z]) for u in (left, right) for z in (foot, top)], one.get('part', f'{wall} glass {index}')))
    for index, (part, (a, b)) in enumerate(zip(spec.get('parts', []), spans)):
        if part.get('glow'):
            lit.append(box(vertices[a:b], part.get('part', f'lamp {index}'))); low, high = _light(part, index, vertices, faces, spans)[0] - middle; lit[-1]['box'] = [neat(low), neat(high)]
    found = {'height': round(float(vertices[:, 2].max()), 4), 'lit': lit}
    if 'door' in spec:
        origin, along, outward = _axes(spec['size'], spec['door']['on']); found['door'] = {'at': neat(origin + along * spec['door']['at'] - middle), 'facing': FACING[spec['door']['on']]}
    return found


def check(name, spec):
    number = lambda one: type(one) in (int, float); numbers = lambda one, count: isinstance(one, list) and len(one) == count and all(map(number, one)); file = lambda one: isinstance(one, str) and Path(one).name == one
    require(isinstance(spec, dict) and spec.get('shape') == 'building', f'{name}: a building states "shape": "building"')
    unknown = set(spec) - {'shape', 'size', 'pictures', 'walls', 'relief', 'roof', 'parts', 'door', 'roughness', 'bump', 'of'}; require(not unknown, f'{name}: unknown keys {sorted(unknown)}')
    size = spec.get('size'); require(numbers(size, 3) and all(1 <= one <= 100 for one in size), f'{name}: size is [width, depth, height] in metres')
    pictures = spec.get('pictures'); require(isinstance(pictures, dict) and pictures, f'{name}: a building states its pictures')
    for key, one in pictures.items():
        require(isinstance(one, dict) and not set(one) - {'reference', 'colour', 'size', 'corners', 'fine', 'trim', 'wear', 'roughness'} and ('reference' in one) != ('colour' in one) and numbers(one.get('size'), 2) and min(one['size']) > 0
                and (file(one['reference']) if 'reference' in one else numbers(one['colour'], 3)) and not ('trim' in one and 'corners' in one), f'{name}: the picture {key} is a reference (a file name) or a colour, with the size it shows in metres')
        require(number(one.get('fine', 1)) and 0.1 <= one.get('fine', 1) <= 8, f'{name}: the picture {key} is 0.1 to 8 times as fine as the rest')
        require('#' not in key, f'{name}: the picture {key} has a # in its name')
    shown = lambda key: isinstance(key, str) and key in pictures
    require(isinstance(spec.get('walls'), dict) and set(spec['walls']) == set(WALLS), f'{name}: walls states the picture of each of {WALLS}')
    for wall in WALLS:
        one = _wall(spec, wall); long = length(size, wall); require(set(one) == {'picture', 'from', 'mirror'} and shown(one['picture']) and number(one['from']) and one['from'] >= 0 and type(one['mirror']) is bool, f'{name}: the {wall} wall names a picture')
        across, up = pictures[one['picture']]['size']; require(one['from'] + long <= across + 0.02, f'{name}: the {wall} wall is {long} m long and its picture shows {across - one["from"]:.2f}'); require(abs(up - size[2]) <= 0.02, f"{name}: the {wall} wall's picture shows {up} m up, and the wall is {size[2]}")
    relief = spec.get('relief', {}); require(isinstance(relief, dict) and not set(relief) - set(WALLS), f'{name}: relief is told wall by wall')
    for wall, rows in relief.items():
        for index, one in enumerate(rows):
            require(isinstance(one, dict) and {'at', 'out'} <= set(one) <= {'at', 'out', 'glass', 'arch', 'face', 'part'} and numbers(one['at'], 4) and number(one['out']) and -3 <= one['out'] <= 3, f'{name}: relief {index} of the {wall} wall is at [left, foot, right, top] and stands out by metres')
            left, foot, right, top = one['at']; require(0 <= left < right <= length(size, wall) + 1e-6 and 0 <= foot < top <= size[2] + 1e-6, f'{name}: relief {index} of the {wall} wall lies on it')
            require('arch' not in one or number(one['arch']) and 0 < one['arch'] <= top - foot and number(one.get('face', 0.0)), f'{name}: relief {index} of the {wall} wall is arched by a rise within its height')
            require('arch' not in one or left > 0 and right < length(size, wall) - 1e-6 and top < size[2] - 1e-6, f'{name}: relief {index} of the {wall} wall is arched and reaches a corner or the top of the building, which would stand open over the arch; keep it off them')
    roof = spec.get('roof'); require(isinstance(roof, dict) and {'picture', 'deep', 'thick'} <= set(roof) <= {'picture', 'deep', 'thick', 'cap', 'inside'} and shown(roof['picture']) and ('cap' not in roof or shown(roof['cap'])) and ('inside' not in roof or shown(roof['inside'])) and number(roof['deep']) and 0 < roof['deep'] < size[2] and number(roof['thick']) and 0 < roof['thick'] < min(size[:2]) / 3, f'{name}: the roof states its picture, how deep it lies and how thick its parapet is')
    require('inside' not in roof or spec['pictures'][roof['inside']]['size'][0] >= max(size[:2]) - 1e-6 and spec['pictures'][roof['inside']]['size'][1] >= roof['deep'] + roof['thick'], f'{name}: the picture inside the parapet is as wide as the longest wall')
    covers = roof['thick'] + (0 if 'inside' in roof else roof['deep']); require('cap' not in roof or pictures[roof['cap']]['size'][0] >= max(size[:2]) - 1e-6 and pictures[roof['cap']]['size'][1] >= covers - 1e-6, f'{name}: the picture on the cap is as wide as the longest wall and shows {covers:g} m up')
    across, heights, out = grid(spec)
    for index, wall in enumerate(WALLS):  # what is set back at a corner takes that much off the end of the wall beside it
        first, last = np.maximum(0, -out[WALLS[index - 1]][-1]), np.maximum(0, -out[WALLS[(index + 1) % 4]][0]); wide = np.diff(across[wall])
        require((first <= wide[0] + 1e-6).all() and (last <= wide[-1] + 1e-6).all() and (len(wide) > 1 or (first + last <= wide[0] + 1e-6).all()), f'{name}: a recess beside the {wall} wall runs to the corner and is deeper than the first strip of that wall; keep it off the corner or make it shallower')
        require(out[wall][:, heights[1:] > size[2] - roof['deep'] + 1e-6].min() > -roof['thick'], f"{name}: a recess of the {wall} wall reaches above the roof and is as deep as the parapet there is thick ({roof['thick']} m) or deeper; make it shallower or end it at the roof")
        for one, face, round_ in _arches(spec, wall):
            require(one['out'] < face <= round_, f"{name}: the arch at {one['at']} of the {wall} wall is filled {face} m out, set back {one['out']}, and the wall beside or over it stands {round_} m out: an arch is set back from the wall all round it, and what fills it stands no further out than that wall, or its edge is open")
        for place, one in enumerate(relief.get(wall, [])):
            for later, _, _ in _again(spec, wall, one['at'][0], one['at'][2]) if one.get('glass') else ():
                require(not _dark(spec, wall, one, later), f"{name}: the glass {one.get('part', place)} of the {wall} wall shows on the {later} wall too, which has the same picture; state all of it there as well, with nothing over it that this wall has not, or some of it stays unlit")
    met = _meet(spec); require(not met, f'{name}: recesses run into each other inside the building: ' + ', '.join(f'the {one} wall and the {other}' for one, other in met) + '; make them shallower or move them apart')
    parts = spec.get('parts', []); require(isinstance(parts, list) and len(parts) <= MOST, f'{name}: parts is a list of up to {MOST}')
    known = {'box': {'out', 'front', 'side', 'top', 'under', 'rear'}, 'plate': {'out', 'front'}, 'pipe': {'thick', 'bend'}, 'turned': {'at', 'axis'}, 'rail': {'high', 'thick', 'foot'}}
    for index, part in enumerate(parts):
        kinds = [kind for kind in KINDS if isinstance(part, dict) and kind in part]; require(len(kinds) == 1, f'{name}: part {index} is one of {KINDS}'); kind = kinds[0]
        extra = set(part) - known[kind] - {kind, 'on', 'facing', 'skin', 'glow', 'part'}; require(not extra, f'{name}: part {index} has unknown keys {sorted(extra)}')
        require(part.get('on') in (*WALLS, 'roof') and part.get('facing', 'front') in WALLS and ('facing' not in part or part['on'] == 'roof'), f'{name}: part {index} is on a wall or on the roof')
        require(all(shown(part[key]) for key in ('skin', 'front', 'side', 'top', 'under', 'rear') if key in part) and ('skin' in part or kind == 'plate'), f'{name}: part {index} names the pictures it shows, a skin among them')
        if kind in ('box', 'plate'):
            require(numbers(part[kind], 4) and part[kind][0] < part[kind][2] and part[kind][1] < part[kind][3] and numbers(part.get('out'), 2) and part['out'][0] < part['out'][1], f'{name}: part {index} is [left, foot, right, top] and out [near, far]')
            require(kind == 'box' or 'front' in part and pictures[part['front']].get('trim'), f'{name}: part {index}, a plate, shows a trimmed picture, whose outline it is cut to')
        elif kind == 'pipe':
            require(isinstance(part['pipe'], list) and len(part['pipe']) >= 2 and all(numbers(one, 3) for one in part['pipe']) and number(part.get('thick')) and part['thick'] > 0, f'{name}: part {index} is a pipe through two places or more, and states how thick it is')
        elif kind == 'turned':
            require(isinstance(part['turned'], list) and len(part['turned']) >= 2 and all(numbers(one, 2) and one[1] >= 0 for one in part['turned']) and numbers(part.get('at'), 3) and numbers(part.get('axis', [0, 1, 0]), 3) and any(part.get('axis', [1])), f'{name}: part {index} is turned rings of [along, radius] and states where its foot is')
        else:
            require(isinstance(part['rail'], list) and len(part['rail']) >= 2 and all(numbers(one, 2) for one in part['rail']) and number(part.get('high')) and part['high'] > 0, f'{name}: part {index} is a rail through two places or more, and states how high it is')
    borrowed = _borrowed(spec); require(not borrowed, f'{name}: glass of a wall is shown again by what is laid after it and would stay dark: ' + ', '.join(f'{what} shows the picture {key}' for key, what in borrowed) + '; give the parapet an `inside` and a `cap` picture without glass, and the roof and each part one of their own')
    door = spec.get('door'); require(door is None or isinstance(door, dict) and set(door) == {'on', 'at'} and door['on'] in WALLS and number(door['at']) and 0 < door['at'] < length(size, door['on']), f'{name}: the door states the wall it is on and its middle along it')


def build(name, spec, references, output):
    """Write the building into the fresh folder `output`: model.glb, its maps and built.json, which records its measures,
    its references' hashes, each file's, and what its game set copies (`told`). Returns that record."""
    from PIL import Image
    check(name, spec); sources = {key: Path(references) / one['reference'] for key, one in spec['pictures'].items() if 'reference' in one}
    missing = sorted(str(path) for path in sources.values() if not path.is_file()); require(not missing, 'Reference missing: ' + ', '.join(missing))
    images = {key: Image.open(path).convert('RGB') for key, path in sources.items()}; vertices, normals, uvs, faces, spans = mesh(spec, images); adrift = loose(spec, vertices, spans)
    require(not adrift, f'{name}: parts hang in the air: ' + ', '.join(f"{index} ({spec['parts'][index].get('part', next(kind for kind in KINDS if kind in spec['parts'][index]))})" for index in adrift))
    sunk = [f"{index} ({part.get('part', next(kind for kind in KINDS if kind in part))})" for index, (part, (a, b)) in enumerate(zip(spec.get('parts', []), spans)) if vertices[a:b, 2].min() < -1e-3]
    require(not sunk, f'{name}: parts reach under the ground, which the converter would stand the building on: ' + ', '.join(sunk))
    spilt = _spilt(spec, vertices, faces, spans); called = lambda index: 'a wall or the roof' if index < 0 else f"part {index} ({spec['parts'][index].get('part', next(kind for kind in KINDS if kind in spec['parts'][index]))})"
    require(not spilt, f'{name}: what stands within the outline of a glowing part would be lit with it: ' + ', '.join(f'{called(other)} in {called(index)}' for index, other in spilt) + '; state a tube that runs round something as a pipe for each leg, or stand it further out')
    with fresh(output) as folder:
        track.write_glb(folder / 'model.glb', vertices, normals, uvs, faces, generator='envkit building')
        for kind, picture in maps(spec, images).items():
            require(kind in local.MAPS, 'An unknown map: ' + kind); Image.fromarray((picture * 255).round().astype(np.uint8)).save(folder / f'texture_0_{kind}.png')
        record = {'schemaVersion': 1, 'kind': 'envkit-building', 'prop': name, **spec, **told(spec, vertices, faces, spans), 'triangles': len(faces), 'pixelsPerMetre': round(layout(spec)[1], 1),
                  'referenceSha256': {key: hashlib.sha256(path.read_bytes()).hexdigest() for key, path in sources.items()},
                  'files': {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(folder.iterdir())}}
        (folder / 'built.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8')
    return record


def run(set_path, references, output, names=()):
    """Build the set's buildings, or those named, each into a folder of its name under `output`, and print what its game set copies."""
    data = json.loads(Path(set_path).read_text(encoding='utf-8')); every = data.get('buildings') if isinstance(data, dict) and set(data) == {'buildings'} else None
    require(isinstance(every, dict) and every, 'A set of buildings is {"buildings": {name: spec}}'); unknown = sorted(set(names) - set(every)); require(not unknown, 'Not in the set: ' + ', '.join(unknown))
    unsafe = sorted(name for name in every if NAME.fullmatch(name) is None); require(not unsafe, 'Building names must be safe IDs: ' + ', '.join(unsafe))
    for name in names or every:
        record = build(name, every[name], references, Path(output) / name); print(json.dumps({'building': name, **{key: record[key] for key in ('size', 'height', 'triangles', 'pixelsPerMetre', 'door', 'lit') if key in record}, 'folder': str(Path(output) / name)}), flush=True)
