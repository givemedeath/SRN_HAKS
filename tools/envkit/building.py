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
painted surface with a little wear. `pages`, 2 to 4, gives a large building that many picture files across and up in place of one: its game
set states the same (`convert.paged`). `fine` lays a picture on that many times as many texels a metre as the rest has: the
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
- `"plate": [left, foot, right, top], "out": [...], "front": "<picture>"`: a board or a cloth cut to the outline its trimmed picture has (`_profile`).
  A deep one is a pitched roof, its gable in front: `top` names the picture its upper side shows, all of it, along the slopes from left to right and back from the front,
  and `under` the one its underside does, laid the same way: where one stands under it, its edge's would be drawn out over the whole of it;
- `"pipe": [[across, up, out], ...], "thick"`: a round pipe with rounded corners (`bend`, twice its thickness where left out);
- `"turned": [[along, radius], ...], "at": [across, up, out], "axis": [0, 1, 0]`: a turned solid (a vent, a mast, a dish), `along` from its foot. An end whose
  ring has a radius is left open: end it at 0 where one can see it. It has 16 sides, or as many as `sides` says. With `"wraps": 12` its picture is one of that
  many equal pieces round it, whole from the first ring to the last (a glass dome: one bay between two ribs);
- `"rail": [[across, out], ...], "high": 1.0`: a handrail with posts and a middle rail, standing at `foot`;

each with `skin`, the picture its plain faces take, and `"glow": true` for one that is lit (a lamp's glass). A glowing tube is lit in one box
round it: state one that runs round a board as a pipe for each leg. An unlit part does not show a wall's picture that has glass. A part that touches
neither the building nor another part is refused: it would hang in the air. So is one that reaches under the ground.

A building of more than one box states `blocks` in place of its size, walls, relief, roof and parts:

    {"shape": "building", "pictures": {...}, "door": {"block": "hall", "on": "front", "at": 4.5}, "blocks": {
       "hall": {"at": [0, 2.4, 0], "size": [...], "walls": {...}, "relief": {...}, "roof": {...}, "parts": [...]},
       "canopy": {"at": [6.8, 1.4, 4.6], "under": "<picture>", "size": [...], ...},
       "wing": {"at": [11, 3.2, 0], "line": [[0, 0], [4, 0], [4, 7.2], [0, 7.2]], "round": [3.0, 0.6], "high": 5.4, "wall": "<picture>", "relief": [...], "roof": {...}, "parts": [...]}}}

`at` is where a block's front left corner stands as one faces the front: metres right of the building's left end, back from its foremost line and up. One
that stands off the ground is walked under (open lanes under a canopy need nothing else) and names the picture `under` it; it has to rest on something.
Blocks may run into each other, and a wall that stops at another block ends inside it; where both are seen in one plane they flicker, and are refused. The door is on a block that stands on the ground, with no other in the metre it is wide or the step before it, up to 2.2 metres. Places on a block are its own, and parts may stand well out from it.

A block with a `line` has one wall, along that line: [across, back] places from left to right as one faces it, which bulges outward everywhere. `round` is the
radius of its corners, or of each between its ends, in strips of 15 degrees or as many as `strips` says (1 cuts the corner off). A line that ends where it
begins stands free all round. Its one picture is the wall unrolled, as long as the line; places along it are told there, on its roof as `at` is. A relief that
runs to its end may be told up to 10 cm past it. It has no arches and no door. Glass round a corner is told as a box for each strip, square to the axes:
an unlit part or another block's wall that stands in the box of slanted glass is refused, for it would be lit too. A pipe or a rail on it follows the line between its places.

A block may `lean`: its walls stand in by that many metres at their top, all round, or out where it is less than 0 (a watch tower's battered shaft, its cabin's
slanting windows). Places on it are told as if it stood upright, and what hangs on it leans with it. A leaning wall has no arch, a box that leans no glass,
and a wall along a line that leans no lamp box on it.

A picture with glass on it belongs to one block."""
import hashlib
import json
from pathlib import Path

import numpy as np

from . import built, fresh, local, require, track
from .blocks import pack
from .reference import NAME
from .shed import STRETCH

SIZE = 4096
PAGE = 2016  # pixels of the maps to each file they ship as, where a building states its `pages`: what `convert.paged` cuts, without resampling
PAD = 12  # pixels of a picture's own edge repeated round it: the maps ship at half this size, and their smaller copies mix neighbours
WALLS = ('front', 'right', 'rear', 'left')  # in the order one meets them going round to the right: each ends where the next begins
FACING = {'front': 90, 'right': 180, 'rear': 270, 'left': 0}  # degrees a door in that wall faces, as a game set states it
KINDS = ('box', 'plate', 'pipe', 'turned', 'rail')
FACES = ('skin', 'front', 'side', 'top', 'under', 'rear')  # what a part names pictures as
SHADE, SHADE_REACH = 0.5, 0.22  # how much a deep recess is darkened, and over how many metres of its edge
PROFILE = 64  # columns a plate's outline is cut in
DRAWN = 30000  # pieces the converter may cut a building's drawn-out faces into
LOOSE = 0.03
END = 0.1  # metres a relief may be told past the end of a line, whose length is the sum of its strips'
TURN = np.radians(15)  # the most a rounded corner turns in one flat strip
DOOR, STEP = 1.0, 0.8  # metres of a door's leaf, and of the free ground before it
HEAD = 2.2  # metres: what hangs at least this high before a door is walked under, as `convert.OVERHEAD` has it
NEAR = 0.02  # metres two walls' statements of one window may differ by
FLUSH = 0.004  # metres two walls that look the same way are apart at least, or they flicker
KEEP = 0.002  # metres the light of a tube or a cut-out keeps off what it lies on
SPILT = 0.01  # square metres of something else that a glowing part would light
SPILT_GLASS = 0.1  # and of an unlit part that a strip of glass, or a lamp on a leaning wall, would: what only grazes its box does not show
SIDES = 10
LEAN = 0.5  # metres between the levels a leaning wall is cut at: a picture on one tall trapezium would bend along its diagonal
BEND = 0.01  # metres a picture on a leaning wall may be bent by still: each level of a long one is cut across until no piece bends more
GLASS_ROUGHNESS = 0.3
MOST, MOST_JOINED = 400, 480  # parts of a block, and of a building of several


def _axes(size, wall):
    """(the foot of the wall's left end as one faces it, the way along it to its right, the way out of it)."""
    width, depth, _ = size
    return {'front': (np.array([width / 2, depth / 2, 0.0]), np.array([-1.0, 0, 0]), np.array([0, 1.0, 0])),
            'right': (np.array([-width / 2, depth / 2, 0.0]), np.array([0, -1.0, 0]), np.array([-1.0, 0, 0])),
            'rear': (np.array([-width / 2, -depth / 2, 0.0]), np.array([1.0, 0, 0]), np.array([0, -1.0, 0])),
            'left': (np.array([width / 2, -depth / 2, 0.0]), np.array([0, 1.0, 0]), np.array([1.0, 0, 0]))}[wall]


def _leaned(block, spots, back=False):
    """Places of a block's own space, (n, 3), as its lean stands them, or those `back` upright."""
    lean = block.get('lean', 0.0); spots = np.array(spots, float).reshape(-1, 3)
    if lean:
        middle, half = _plan(block); scale = 1 - lean * np.clip(spots[:, 2:] / block['size'][2], 0, 1) / half; spots[:, :2] = middle + (spots[:, :2] - middle) * (1 / scale if back else scale)
    return spots


def _plan(block):
    """(the middle of a block as one looks down on it, half its width and depth)."""
    if 'line' not in block:
        return np.zeros(2), np.array(block['size'][:2], float) / 2
    path = _Line(block).path; return (path.min(0) + path.max(0)) / 2, (path.max(0) - path.min(0)) / 2


def _stand(made, start, block, shift):
    """Stands what was laid since `start` in a block's own space where the block stands, leaning as it does."""
    if block.get('lean') and len(made.vertices) > start:
        spots, looks = np.array(made.vertices[start:], float), np.array(made.normals[start:], float); middle, half = _plan(block); high = block['size'][2]
        slope = -block['lean'] / (high * half) * ((spots[:, 2:] > -1e-6) & (spots[:, 2:] < high + 1e-6)); scale = 1 - block['lean'] * np.clip(spots[:, 2:] / high, 0, 1) / half
        looks = np.column_stack([looks[:, :2] / scale, looks[:, 2] - ((spots[:, :2] - middle) * slope / scale * looks[:, :2]).sum(1)]); made.normals[start:] = list(looks / np.linalg.norm(looks, axis=1, keepdims=True)); made.vertices[start:] = list(_leaned(block, spots))
    if np.any(shift):
        made.vertices[start:] = [one + shift for one in made.vertices[start:]]


def _sides(spec):
    """The walls a block has: a box's four, or the one that runs along a `line`."""
    return ('front',) if 'line' in spec else WALLS


def _path(block):
    """The corners of a line as one looks down on it, its `round` ones cut into strips: [across, back] from the block's place, left to
    right as one faces it. A line that ends where it starts is a closed one."""
    line = [np.asarray(one, float) for one in block['line']]; radii = block.get('round', 0.0); radii = radii if isinstance(radii, list) else [radii] * (len(line) - 2); found = [line[0]]
    for before, corner, after, radius in zip(line, line[1:], line[2:], radii):
        one, two = (corner - before) / np.linalg.norm(corner - before), (after - corner) / np.linalg.norm(after - corner); turn = np.arctan2(one[0] * two[1] - one[1] * two[0], one @ two)
        if radius <= 0 or abs(turn) < 1e-6:
            found.append(corner); continue
        reach = radius * np.tan(turn / 2); count = int(block['strips']) if 'strips' in block else int(np.ceil(turn / TURN - 1e-9)); start = corner - one * reach; middle = start + np.array([-one[1], one[0]]) * radius
        for step in range(count + 1):
            angle = turn * step / count; arm = start - middle; found.append(middle + np.array([arm[0] * np.cos(angle) - arm[1] * np.sin(angle), arm[0] * np.sin(angle) + arm[1] * np.cos(angle)]))
    found.append(line[-1]); return np.array([one for index, one in enumerate(found) if index == 0 or np.linalg.norm(one - found[index - 1]) > 1e-6])


class _Line:
    """A block's line in its own space: where a place along it and out of it stands, and which way it looks."""
    def __init__(self, block):
        self.path = _path(block) * -1.0; self.closed = bool(np.linalg.norm(self.path[0] - self.path[-1]) < 1e-6); steps = np.diff(self.path, axis=0); self.long = np.linalg.norm(steps, axis=1)
        self.at = np.r_[0.0, np.cumsum(self.long)]; self.along = steps / self.long[:, None]; self.out = np.stack([self.along[:, 1], -self.along[:, 0]], 1)
        before, after = (np.vstack([self.out[-1:] if self.closed else self.out[:1], self.out]), np.vstack([self.out, self.out[:1] if self.closed else self.out[-1:]]))
        self.mitre = (before + after) / (1 + (before * after).sum(1, keepdims=True)); self.soft = (before * after).sum(1) > np.cos(TURN * 1.5)  # a corner the strips of a round one share looks both ways' mean

    def strip(self, u):
        return int(np.clip(np.searchsorted(self.at, u + 1e-6) - 1, 0, len(self.long) - 1))

    def place(self, u, off, z=0.0, strip=None):
        """A place `off` out of the line: at a corner of it, out along what halves the corner."""
        near = int(np.abs(self.at - u).argmin())
        if abs(self.at[near] - u) < 1e-4:
            spot = self.path[near] + self.mitre[near] * off
        else:
            strip = self.strip(u) if strip is None else strip; spot = self.path[strip] + self.along[strip] * (u - self.at[strip]) + self.out[strip] * off
        return np.array([*spot, z])

    def look(self, u, strip):
        """The way the surface looks at a place of a strip."""
        near = int(np.abs(self.at - u).argmin()); way = self.mitre[near] / np.linalg.norm(self.mitre[near]) if abs(self.at[near] - u) < 1e-4 and self.soft[near] else self.out[strip]
        return np.array([*way, 0.0])

    def reach(self, spots):
        """(how far along, how far out) of places, (n, 2): of the strip each is nearest, negative inside."""
        rel = spots[:, None] - self.path[None, :-1]; u = np.clip((rel * self.along[None]).sum(2), 0, self.long); away = spots[:, None] - (self.path[None, :-1] + self.along[None] * u[..., None]); far = np.linalg.norm(away, axis=2)
        depth = (rel * self.out[None]).sum(2); near = (far - 1e-6 * depth).argmin(1); rows = np.arange(len(spots)); inside = (depth <= 1e-9).all(1)
        off = np.where(inside, depth.max(1), far[rows, near])
        if not self.closed:  # what lies behind its two ends is outside too
            chord = self.path[0] - self.path[-1]; chord /= np.linalg.norm(chord); off = np.maximum(off, (spots - self.path[-1]) @ np.array([chord[1], -chord[0]]))
        return self.at[near] + u[rows, near], off


def blocks(spec):
    """[(name, the block as a building of its own, where its middle stands, the number of its first part)]: the whole where it is one
    box. The space a joined building is told in has its datum, the front's left end on the ground, at the origin."""
    if 'blocks' not in spec:
        return [('', spec, np.zeros(3), 0)]
    found, first = [], 0
    for name, block in spec['blocks'].items():
        left, back, foot = block['at']; own = {'shape': 'building', 'pictures': spec['pictures'], **{key: value for key, value in block.items() if key not in ('at', 'under')}}; shift = np.array([-left, -back, foot], float)
        if 'line' in block:
            path = _Line(block); own |= {'size': [float(path.at[-1]), float(-path.path[:, 1].min()), block['high']], 'walls': {'front': block['wall']}}; long = float(path.at[-1])  # what is told to its end is, by hand, some centimetres off it
            own['relief'] = {'front': [{**one, 'at': [*one['at'][:2], long if long < one['at'][2] <= long + END else one['at'][2], *one['at'][3:]]} for one in block.get('relief', [])]}
        else:
            shift[:2] -= np.array(block['size'][:2]) / 2
        found.append((name, own, shift, first)); first += len(block.get('parts', []))
    return found


def _parts(spec):
    """Every part of a building, block by block."""
    return [part for _, block, _, _ in blocks(spec) for part in block.get('parts', [])]


def _called(spec, index):
    """What a complaint calls a part."""
    part = _parts(spec)[index]; own = [(name, first) for name, block, _, first in blocks(spec) if first <= index < first + len(block.get('parts', []))][0]
    return f"{own[0] + ' ' if own[0] else ''}{index - own[1]} ({part.get('part', next(kind for kind in KINDS if kind in part))})"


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
    parts = _parts(spec); used = lambda part: {part[key] for key in FACES if key in part}; glowing = [(index, name) for index, part in enumerate(parts) if part.get('glow') for name in sorted(used(part))]
    plain = {name for part in parts if not part.get('glow') for name in used(part)} | {block['under'] for block in spec.get('blocks', {}).values() if 'under' in block}
    for _, block, _, _ in blocks(spec):
        plain |= {_wall(block, wall)['picture'] for wall in _sides(block)} | {block['roof'][key] for key in ('picture', 'cap', 'inside') if key in block['roof']}
    return {**{name: name for name in spec['pictures'] if name in plain}, **{f'{name}#{index}': name for index, name in glowing}}


def _across(spec):
    """Pixels across the building's maps."""
    return PAGE * spec['pages'] if 'pages' in spec else SIZE


def layout(spec):
    """({patch: (x, y, wide, high)} in pixels of the maps, pixels per metre)."""
    wanted = [(patch, 'face', tuple(value * spec['pictures'][name].get('fine', 1.0) for value in spec['pictures'][name]['size'])) for patch, name in patches(spec).items()]
    spots, scale = pack(wanted, _across(spec), PAD)
    return {name: spot for (name, _), spot in spots.items()}, scale


def grid(spec):
    """({wall: places along it}, heights, {wall: how far out each cell stands, (columns, rows)}): the relief as cells. The heights
    are every wall's, so that what goes round a corner meets."""
    size = spec['size']; relief = spec.get('relief', {}); tidy = lambda values: np.array(sorted({round(float(one), 4) for one in values}))
    walls = _sides(spec); corners = _Line(spec).at if 'line' in spec else ()  # a strip of a rounded wall is flat: its cells end at the strip's
    lean = abs(spec.get('lean', 0.0)) if 'line' not in spec else 0.0; pieces = max(1, int(np.ceil(lean * LEAN / size[2] / 2 / BEND)))  # a level narrows by twice what it leans, and bends by a quarter of that
    across = {wall: tidy([*np.linspace(0, length(size, wall), pieces + 1), *corners, *(edge for one in relief.get(wall, []) for edge in (one['at'][0], one['at'][2]))]) for wall in walls}
    heights = tidy([0, size[2], *(edge for wall in walls for one in relief.get(wall, []) for edge in (one['at'][1], one['at'][3])), *(np.arange(LEAN, size[2] - LEAN / 2, LEAN) if spec.get('lean') else ())]); out = {}
    for wall in walls:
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
        super().__init__(); self.pictures = spec['pictures']; self.spots, _ = layout(spec); self.across = _across(spec); self.own = ''  # ending of the patches of the part being laid, where it has its own

    def uv(self, name, across, up):
        """Where the maps hold a place of a picture, metres from its left and foot; past its edge, its edge."""
        x, y, wide, high = self.spots[name + self.own]; size = self.pictures[name]['size']
        return ((x + min(max(across / size[0], 0.0), 1.0) * wide) / self.across, (y + (1 - min(max(up / size[1], 0.0), 1.0)) * high) / self.across)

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


def _bowed(spec, made):
    """The wall along a line, laid as `_walls` lays the others: the sides of its steps first."""
    line = _Line(spec); across, heights, out = grid(spec); edges, cells = across['front'], out['front']; shown = _wall(spec, 'front'); long, name = spec['size'][0], shown['picture']; fronts = []
    read = lambda u, z: (shown['from'] + (long - min(max(u, 0), long) if shown['mirror'] else min(max(u, 0), long)), z)
    for column in range(len(edges) - 1):
        u0, u1 = edges[column], edges[column + 1]; strip = line.strip((u0 + u1) / 2); point = lambda u, off, z: line.place(u, off, z, strip); way = np.array([*line.along[strip], 0.0])
        for row in range(len(heights) - 1):
            off, low, high = cells[column, row], heights[row], heights[row + 1]
            fronts.append(([point(u0, off, low), point(u1, off, low), point(u1, off, high), point(u0, off, high)], [read(u0, low), read(u1, low), read(u1, high), read(u0, high)], [line.look(u, strip) for u in (u0, u1, u1, u0)]))
            following = column + 1 if column + 2 < len(edges) else 0 if line.closed else None
            if following is not None and cells[following, row] != off:
                other = cells[following, row]; deep = abs(off - other); near = u1 - deep if off > other else u1 + deep; lo, hi = min(off, other), max(off, other)
                made.face(name, [point(u1, lo, low), point(u1, hi, low), point(u1, hi, high), point(u1, lo, high)], [read(near, low), read(u1, low), read(u1, high), read(near, high)], way if off > other else -way)
            if row + 2 < len(heights) and cells[column, row + 1] != off:
                other = cells[column, row + 1]; deep = abs(off - other); near = high - deep if off > other else high + deep; inner, own = (near, high) if off > other else (high, near)
                made.face(name, [point(u0, off, high), point(u1, off, high), point(u1, other, high), point(u0, other, high)], [read(u0, own), read(u1, own), read(u1, inner), read(u0, inner)], (0, 0, 1) if off > other else (0, 0, -1))
    for corners, places, looks in fronts:
        made.smooth(name, corners, places, looks)


def _floor(made, name, outline, z, up):
    """A level picture over an outline that bulges everywhere, (n, 2), laid there and back so its edges meet."""
    tile = made.pictures[name]['size']; low, high = outline.min(0), outline.max(0); cells = [np.append(np.arange(low[axis], high[axis] - 1e-6, tile[axis]), high[axis]) for axis in (0, 1)]

    def cut(points, axis, edge, sign):  # what of a polygon lies on one side of a line
        kept = []
        for one, two in zip(points, np.roll(points, -1, axis=0)):
            a, b = sign * (one[axis] - edge), sign * (two[axis] - edge)
            if a >= 0:
                kept.append(one)
            if a * b < 0:
                kept.append(one + (two - one) * a / (a - b))
        return np.array(kept).reshape(-1, 2)
    for i, (a, b) in enumerate(zip(cells[0], cells[0][1:])):
        for j, (c, d) in enumerate(zip(cells[1], cells[1][1:])):
            piece = outline
            for axis, edge, sign in ((0, a, 1), (0, b, -1), (1, c, 1), (1, d, -1)):
                piece = cut(piece, axis, edge, sign) if len(piece) else piece
            show = lambda spot: (spot[0] - a if i % 2 == 0 else tile[0] - (spot[0] - a), spot[1] - c if j % 2 == 0 else tile[1] - (spot[1] - c))
            for one, two in zip(piece[1:], piece[2:]):
                made.smooth(name, [np.array([*spot, z]) for spot in (piece[0], one, two)], [show(spot) for spot in (piece[0], one, two)], [(0, 0, 1.0 if up else -1.0)] * 3)


def _bowed_roof(spec, made):
    line = _Line(spec); roof = spec['roof']; thick, deep = roof['thick'], roof['deep']; top = spec['size'][2]; across, _, out = grid(spec); edges, cells = across['front'], out['front'][:, -1]; shown = _wall(spec, 'front'); own = 'cap' in roof; cap = roof.get('cap', shown['picture']); long = spec['size'][0]
    lining = roof.get('inside', cap); tall = made.pictures[cap]['size'][1]; read = lambda u, down: (u if own else shown['from'] + (long - u if shown['mirror'] else u), (tall if own else top) - down); reads = (lambda u, down: (u, made.pictures[lining]['size'][1] - down)) if 'inside' in roof else read
    for u0, u1, off in zip(edges, edges[1:], cells):
        strip = line.strip((u0 + u1) / 2); point = lambda u, off, z: line.place(u, off, z, strip)
        made.face(cap, [point(u0, off, top), point(u1, off, top), point(u1, -thick, top), point(u0, -thick, top)], [read(u0, 0), read(u1, 0), read(u1, thick), read(u0, thick)], (0, 0, 1))
        made.face(lining, [point(u0, -thick, top - deep), point(u1, -thick, top - deep), point(u1, -thick, top), point(u0, -thick, top)], [reads(u0, thick + deep), reads(u1, thick + deep), reads(u1, thick), reads(u0, thick)], -np.array([*line.out[strip], 0.0]))
    rim = np.array([line.place(u, -thick)[:2] for u in line.at]); _floor(made, roof['picture'], rim[:-1] if line.closed else rim, top - deep, True)


def _under(spec, made, name):
    """The underside of a block that stands off the ground."""
    x, y, _ = spec['size']; path = _Line(spec) if 'line' in spec else None
    _floor(made, name, np.array([[x, y], [-x, y], [-x, -y], [x, -y]]) / 2 if path is None else path.path[:-1] if path.closed else path.path, 0.0, False)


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
    size = spec['size']; roof = part['on'] == 'roof'
    if 'line' in spec:  # along the line on its wall; on its roof, across and back from the block's own place, as its line is told
        line = _Line(spec); base = size[2] - spec['roof']['deep']
        return (lambda place: np.array([-place[0], place[2], base + place[1]])) if roof else (lambda place: line.place(place[0], place[2], place[1])), np.array([-1.0, 0, 0]), np.array([0, 1.0, 0])
    origin, along, outward = _axes(size, part.get('facing', 'front') if roof else part['on'])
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


def _followed(spec, part, places):
    """The places of a pipe or a rail, (along, up, out), and on a wall along a line one more at each of its corners between two of them, or a straight leg would cut the corner."""
    if 'line' not in spec or part['on'] == 'roof':
        return places
    corners = _Line(spec).at; found = [places[0]]
    for one, two in zip(places, places[1:]):
        one, two = np.asarray(one, float), np.asarray(two, float); between = [u for u in corners if min(one[0], two[0]) + 1e-3 < u < max(one[0], two[0]) - 1e-3]
        found += [one + (two - one) * (u - one[0]) / (two[0] - one[0]) for u in (between if two[0] > one[0] else between[::-1])] + [two]
    return found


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


def _turned(made, name, foot, axis, rings, sides=16, wraps=None):
    """A turned solid from `foot` along `axis`: rings of (metres along, radius)."""
    if sum((b - a) * (r * r + r * s + s * s) for (a, r), (b, s) in zip(rings, rings[1:])) < 0:  # told from its top down: it would face inward
        rings = rings[::-1]; turned = True
    else:
        turned = False
    whole = sum(np.hypot(b - a, s - r) for (a, r), (b, s) in zip(rings, rings[1:])); size = made.pictures[name]['size']; axis = axis / np.linalg.norm(axis); side = np.cross(axis, [0, 0, 1.0] if abs(axis[2]) < 0.9 else [1.0, 0, 0]); side /= np.linalg.norm(side); other = np.cross(axis, side)
    angle = np.linspace(0, 2 * np.pi, sides + 1); ring = np.outer(np.cos(angle), side) + np.outer(np.sin(angle), other); down = 0.0
    for (a, r), (b, s) in zip(rings, rings[1:]):
        slope = np.hypot(b - a, s - r)
        if slope < 1e-9:
            continue
        normal = ring * (b - a) / slope - axis * (s - r) / slope; u = lambda k: size[0] * (0.5 - abs(k / sides - 0.5)) * min(1.0, 4 * np.pi * max(r, s) / size[0]); v = lambda value: size[1] - abs(value % (2 * size[1]) - size[1])
        if wraps:  # one bay of it, there and there again
            u = lambda k, first=0: size[0] * (first * wraps % sides / sides + (k - first) * wraps / sides); v = lambda value: size[1] * (1 - value / whole if turned else value / whole)
        for k in range(sides):
            ends = (u(k, k), u(k + 1, k)) if wraps else (u(k), u(k + 1))
            made.smooth(name, [foot + axis * a + ring[k] * r, foot + axis * a + ring[k + 1] * r, foot + axis * b + ring[k + 1] * s, foot + axis * b + ring[k] * s], [(ends[0], v(down)), (ends[1], v(down)), (ends[1], v(down + slope)), (ends[0], v(down + slope))], [normal[k], normal[k + 1], normal[k + 1], normal[k]])
        down += slope


def _part(spec, part, made, images):
    put, along, outward = _frame(spec, part); up = np.array([0, 0, 1.0]); skin = part.get('skin'); size = lambda name: made.pictures[name]['size']
    if 'box' in part:
        left, foot, right, top = part['box']; near, far = part['out']; front, side, over = part.get('front', skin), part.get('side', skin), part.get('top', skin)
        whole = lambda name, wide, high: [(0, 0), (min(wide, size(name)[0]) if name == skin else size(name)[0], 0), (min(wide, size(name)[0]) if name == skin else size(name)[0], min(high, size(name)[1]) if name == skin else size(name)[1]), (0, min(high, size(name)[1]) if name == skin else size(name)[1])]
        wide, high, deep = right - left, top - foot, far - near; c = lambda a, b, o: put((a, b, o))
        if 'line' in spec and part['on'] != 'roof':  # it stands before one strip of the line, and looks as that does
            line = _Line(spec); strip = line.strip((left + right) / 2); along, outward = (np.array([*way[strip], 0.0]) for way in (line.along, line.out)); c = lambda a, b, o: line.place((left + right) / 2, o, b, strip) + along * (a - (left + right) / 2)
        made.face(front, [c(left, foot, far), c(right, foot, far), c(right, top, far), c(left, top, far)], whole(front, wide, high), outward)
        made.face(part.get('rear', skin), [c(right, foot, near), c(left, foot, near), c(left, top, near), c(right, top, near)], whole(part.get('rear', skin), wide, high), -outward)
        made.face(side, [c(right, foot, far), c(right, foot, near), c(right, top, near), c(right, top, far)], whole(side, deep, high), along)
        made.face(side, [c(left, foot, near), c(left, foot, far), c(left, top, far), c(left, top, near)], whole(side, deep, high), -along)
        made.face(over, [c(left, top, far), c(right, top, far), c(right, top, near), c(left, top, near)], whole(over, wide, deep), up)
        made.face(part.get('under', skin), [c(left, foot, near), c(right, foot, near), c(right, foot, far), c(left, foot, far)], whole(part.get('under', skin), wide, deep), -up)
    elif 'plate' in part:
        left, foot, right, top = part['plate']; near, far = part['out']; name = part['front']; tops, feet = _profile(images[name]); high, wide = top - foot, right - left; w, h = size(name)
        a = np.linspace(left, right, PROFILE + 1); u = np.linspace(0, w, PROFILE + 1); hi, lo = top - tops * high, top - feet * high; v, l = h * (1 - tops), h * (1 - feet); ways = [(along, outward)] * PROFILE
        if 'line' in spec and part['on'] != 'roof':  # it follows the line, and each strip of it looks as the line does there
            stands = np.array([put((one, 0, far)) for one in a]); steps = np.diff(stands, axis=0); ways = [(way, np.array([way[1], -way[0], 0.0])) for way in steps / np.linalg.norm(steps, axis=1, keepdims=True)]
        over, below = part.get('top'), part.get('under'); run = np.r_[0, np.cumsum(np.hypot(np.diff(a), np.diff(hi)))]; run = run / run[-1]
        strip = wide / PROFILE; start = lambda k: k * strip % max(size(skin)[0] - strip, 1e-6); behind = lambda k: [(start(k), 0), (start(k) + strip, 0), (start(k) + strip, size(skin)[1]), (start(k), size(skin)[1])]  # the skin from its foot to its top: a spot of it would be drawn out over the whole board
        for k in range(PROFILE):
            along, outward = ways[k]; j = k + 1; spots = lambda out: [put((a[k], lo[k], out)), put((a[j], lo[j], out)), put((a[j], hi[j], out)), put((a[k], hi[k], out))]
            made.face(name, spots(far), [(u[k], l[k]), (u[j], l[j]), (u[j], v[j]), (u[k], v[k])], outward)
            made.face(skin or name, spots(near), [(u[k], l[k]), (u[j], l[j]), (u[j], v[j]), (u[k], v[k])] if not skin else behind(k), -outward)
            for level, edge, inner, sign in ((hi, v, -0.02, 1), (lo, l, 0.02, -1)):
                ends = [put((a[k], level[k], far)), put((a[j], level[j], far)), put((a[j], level[j], near)), put((a[k], level[k], near))]
                if over and sign == 1:
                    made.face(over, ends, [(run[k] * size(over)[0], 0), (run[j] * size(over)[0], 0), (run[j] * size(over)[0], size(over)[1]), (run[k] * size(over)[0], size(over)[1])], up * (a[j] - a[k]) - along * (level[j] - level[k])); continue
                if below and sign == -1:
                    across, deep = size(below); made.face(below, ends, [(run[k] * across, 0), (run[j] * across, 0), (run[j] * across, deep), (run[k] * across, deep)], along * (level[j] - level[k]) - up * (a[j] - a[k])); continue
                back = (lambda at: 0.0 if at > h / 2 else h) if over else (lambda at: at + inner * h)  # under a roof the picture from its edge to the other: a hem of it would be drawn out over the whole depth
                made.face(name, ends, [(u[k], edge[k]), (u[j], edge[j]), (u[j], back(edge[j])), (u[k], back(edge[k]))], sign * (up * (a[j] - a[k]) - along * (level[j] - level[k])))
        for k, sign, inner in ((0, -1, 0.02), (PROFILE, 1, -0.02)):
            made.face(name, [put((a[k], lo[k], near)), put((a[k], lo[k], far)), put((a[k], hi[k], far)), put((a[k], hi[k], near))], [(u[k] + inner * w, l[k]), (u[k], l[k]), (u[k], v[k]), (u[k] + inner * w, v[k])], sign * ways[min(k, PROFILE - 1)][0])
    elif 'pipe' in part:
        _tube(made, skin, _round([put(one) for one in _followed(spec, part, part['pipe'])], part.get('bend', 2 * part['thick'])), part['thick'] / 2)
    elif 'turned' in part:
        way = put(np.asarray(part.get('axis', [0, 1, 0]), float)) - put((0, 0, 0)); _turned(made, skin, put(part['at']), way, part['turned'], part.get('sides', 16), part.get('wraps'))
    else:
        thick, tall, foot = part.get('thick', 0.05), part['high'], part.get('foot', 0.0); line = part['rail']
        for level in (tall, tall * 0.5):
            _tube(made, skin, [put(one) for one in _followed(spec, part, [(a, foot + level, o) for a, o in line])], thick / 2, 8)
        for (a, o), (b, q) in zip(line, line[1:]):
            count = max(1, round(np.hypot(b - a, q - o) / 1.3))
            for step in range(count + 1):
                x, y = a + (b - a) * step / count, o + (q - o) * step / count; _tube(made, skin, [put((x, foot, y)), put((x, foot + tall, y))], thick / 2, 8)


def mesh(spec, images=None):
    """(vertices, normals, uvs, faces, [(first vertex, vertex after the last) of each part])."""
    made = _Made(spec); spans = []; every = blocks(spec)
    for name, block, shift, _ in every:  # the walls of all of them first: what hangs on one is laid after them
        start = len(made.vertices); (_bowed if 'line' in block else _walls)(block, made); (_bowed_roof if 'line' in block else _roof)(block, made)
        if name and 'under' in spec['blocks'][name]:
            _under(block, made, spec['blocks'][name]['under'])
        _stand(made, start, block, shift)
    for name, block, shift, first in every:
        for index, part in enumerate(block.get('parts', []), first):
            made.own = f'#{index}' if part.get('glow') else ''; start = len(made.vertices); _part(block, part, made, images or {}); _stand(made, start, block, shift); spans.append((start, len(made.vertices)))
    vertices, normals, uvs, faces = made.arrays()
    for index, (part, (a, b)) in enumerate(zip(_parts(spec), spans)):
        if part.get('glow') and 'box' not in part:  # its light keeps off what it lies on (`_light`), and its back may show the picture its front does: the side away from there is laid last, and tells
            box, sides = _light(part, index, vertices, faces, spans)
            if sides:
                own = np.flatnonzero((faces[:, 0] >= a) & (faces[:, 0] < b)); middle = vertices[faces[own]].mean(1); off = sum(np.abs(middle[:, axis] - box[end][axis]) for axis, end in sides); faces[own] = faces[own][np.argsort(off.round(5), kind='stable')]
    return vertices, normals, uvs, faces, spans


def _through(start, end, least, most):
    """Whether a straight line between two places, (2,), runs through a box."""
    way = end - start; first, last = 0.0, 1.0
    for axis in (0, 1):
        if abs(way[axis]) < 1e-12:
            if not least[axis] <= start[axis] <= most[axis]:
                return False
            continue
        one, two = sorted(((least[axis] - start[axis]) / way[axis], (most[axis] - start[axis]) / way[axis])); first, last = max(first, one), min(last, two)
    return first <= last


def _apart(one, other, near):
    """Whether two outlines that bulge everywhere, (n, 2), stand more than `near` metres clear of each other: some side of one has all of the other beyond it."""
    for outline in (one, other):
        steps = np.roll(outline, -1, axis=0) - outline; steps = steps[np.linalg.norm(steps, axis=1) > 1e-6]; ways = np.stack([steps[:, 1], -steps[:, 0]], 1) / np.linalg.norm(steps, axis=1, keepdims=True); a, b = one @ ways.T, other @ ways.T
        if (np.maximum(b.min(0) - a.max(0), a.min(0) - b.max(0)) > near).any():
            return True
    return False


def _against(spec):
    """Tells whether a box, (its least corner, its greatest) in a block's own space, meets that block where it stands: the relief there, not the furthest of it."""
    if spec.get('lean'):  # the box as it would lie if the block stood upright
        upright = _against({key: value for key, value in spec.items() if key != 'lean'}); corners = lambda one: _leaned(spec, [(x, y, z) for x in (one[0][0], one[1][0]) for y in (one[0][1], one[1][1]) for z in (one[0][2], one[1][2])], back=True)
        return lambda one: upright((corners(one).min(0), corners(one).max(0)))
    size = spec['size']; thick = spec['roof']['thick']; floor = size[2] - spec['roof']['deep']; across, heights, out = grid(spec); touches = lambda one, a, b: bool((one[0] <= b + LOOSE).all() and (one[1] >= a - LOOSE).all())
    if 'line' in spec:
        line = _Line(spec); edges, cells = across['front'], out['front']; strips = [line.strip((a + b) / 2) for a, b in zip(edges, edges[1:])]

        def met(one):
            if one[0][2] > size[2] + LOOSE or one[1][2] < -LOOSE:
                return False
            spots = np.stack(np.meshgrid(*(np.linspace(one[0][axis], one[1][axis], 13) for axis in (0, 1))), -1).reshape(-1, 2); u, off = line.reach(spots); column = np.clip(np.searchsorted(edges, u) - 1, 0, len(edges) - 2)
            level = (one[0][2] <= heights[1:] + LOOSE) & (one[1][2] >= heights[:-1] - LOOSE); stands = np.where(level[None], cells, -np.inf).max(1)[column]
            if ((off <= stands + LOOSE) & ((off >= -thick - LOOSE) | (one[0][2] <= floor + LOOSE))).any():
                return True
            least, most = one[0][:2] - LOOSE, one[1][:2] + LOOSE  # a pillar may stand between those places: whether the wall itself runs through the box
            return any(level[row] and _through(line.place(a, cells[column_, row], 0, strip)[:2], line.place(b, cells[column_, row], 0, strip)[:2], least, most) for column_, (a, b, strip) in enumerate(zip(edges, edges[1:], strips)) for row in range(cells.shape[1]))
        return met
    x, y = size[0] / 2, size[1] / 2; arches = {wall: _arches(spec, wall) for wall in WALLS}
    deep = {wall: LOOSE * 2 + max(0.0, -float(cells.min())) for wall, cells in out.items()}; core = np.array([-x + deep['right'], -y + deep['rear'], 0]), np.array([x - deep['left'], y - deep['front'], floor])

    def against(one):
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
    return against


def loose(spec, vertices, spans):
    """[parts, and names of blocks] that touch neither the ground nor, through others, anything that stands on it: by the boxes round them."""
    boxes = [(vertices[a:b].min(0), vertices[a:b].max(0)) for a, b in spans]; every = {name: (block, shift, _against(block)) for name, block, shift, _ in blocks(spec)}; around, plans = {}, {}
    for name, (block, shift, _) in every.items():
        size = block['size']; x, y = size[0] / 2, size[1] / 2; plan = _Line(block).path if 'line' in block else np.array([[x, y], [-x, y], [-x, -y], [x, -y]]); plans[name] = plan, max(0.0, *(float(cells.max()) for cells in grid(block)[2].values())); high = np.linspace(0, size[2], 1 + max(1, int(np.ceil(abs(block.get('lean', 0.0)) / LOOSE * 2)))) + shift[2]; around[name] = list(zip(high, high[1:]))
    touches = lambda one, two: bool((one[0] <= two[1] + LOOSE).all() and (one[1] >= two[0] - LOOSE).all()); meets = lambda box, name: every[name][2]((box[0] - every[name][1], box[1] - every[name][1]))

    def outline(name, foot, top):
        """A block's outline as one looks down on it, between two heights: where it leans, the widest of it there."""
        block, shift, _ = every[name]; level = np.clip((foot if block.get('lean', 0.0) > 0 else top) - shift[2], 0, block['size'][2]); return _leaned(block, np.column_stack([plans[name][0], np.full(len(plans[name][0]), level)]))[:, :2] + shift[:2]

    def rests(one, other):  # height by height: a block that leans is not as wide at its foot as at its top
        return any(meets((np.append(own.min(0), foot), np.append(own.max(0), top)), other) and not _apart(own, outline(other, foot, top), LOOSE + plans[one][1] + plans[other][1]) for foot, top in around[one] for own in (outline(one, foot, top),))
    bearer = [name for name, block, _, _ in blocks(spec) for _ in block.get('parts', [])]; own = [boxes[index] if not every[name][0].get('lean') else (lambda spots: (spots.min(0), spots.max(0)))(_leaned(every[name][0], vertices[a:b] - every[name][1], back=True)) for index, (name, (a, b)) in enumerate(zip(bearer, spans))]
    stood = {name: _against({key: value for key, value in block.items() if key != 'lean'}) for name, (block, _, _) in every.items() if block.get('lean')}

    def hangs(index, name):  # a tall part on a leaning wall, against that wall as both would stand upright: the box round the two as they lean holds the air between
        return stood[name](own[index]) if name in stood and bearer[index] == name else meets(boxes[index], name)
    held = [name for name in every if every[name][1][2] <= LOOSE] + [index for index, one in enumerate(boxes) if one[0][2] <= LOOSE]; waiting = [one for one in (*range(len(boxes)), *every) if one not in held]; fresh_ = held

    def joined(one, other):
        named = [isinstance(value, str) for value in (one, other)]
        return rests(one, other) if all(named) else hangs(other, one) if named[0] else hangs(one, other) if named[1] else touches(own[one], own[other]) if bearer[one] == bearer[other] else touches(boxes[one], boxes[other])
    while fresh_:
        fresh_ = [one for one in waiting if any(joined(one, other) for other in fresh_)]; waiting = [one for one in waiting if one not in fresh_]
    return waiting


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
    if 'blocks' in spec:
        told_ = [shades(block, name, wide, high) for _, block, _, _ in blocks(spec) if name in {_wall(block, wall)['picture'] for wall in _sides(block)}]; return np.min([light for light, _ in told_], 0), np.any([glass for _, glass in told_], 0)
    across, up = spec['pictures'][name]['size']; light, glass = np.ones((high, wide)), np.zeros((high, wide), bool); u = (np.arange(wide) + 0.5) / wide * across; z = up - (np.arange(high) + 0.5) / high * up
    for wall in _sides(spec):
        shown = _wall(spec, wall)
        if shown['picture'] != name:
            continue
        long = length(spec['size'], wall); places = u - shown['from']; places = long - places if shown['mirror'] else places; held = (places >= 0) & (places <= long)
        off, panes = _panes(spec, wall, places, z)
        glass |= panes; behind = ndimage.gaussian_filter(off, (SHADE_REACH * high / up, SHADE_REACH * wide / across), mode='nearest') - off
        light = np.where(held[None], np.minimum(light, 1 - SHADE * np.clip(behind / 0.2, 0, 1)), light)
    return np.where(glass, 0.4 + 0.6 * light, light), glass


def maps(spec, images):
    """{base_color, metallic, roughness, normal} as square arrays (0-1), `_across` pixels a side."""
    spots, scale = layout(spec); size = _across(spec); colour = np.full((size, size, 3), 0.3); rough = np.full((size, size), float(spec.get('roughness', 0.88))); walls = {_wall(block, wall)['picture'] for _, block, _, _ in blocks(spec) for wall in _sides(block)}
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
    return {'base_color': colour.clip(0, 1), 'metallic': np.zeros((size, size)), 'roughness': rough, 'normal': normal * 0.5 + 0.5}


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


def _slanted(spec):
    """{a glowing box on a strip of a line that is not square to the axes, or on a wall that leans: (its block, where that stands)}."""
    found = {}
    for _, block, shift, first in blocks(spec):
        line = _Line(block) if 'line' in block else None
        for index, part in enumerate(block.get('parts', []) if line or block.get('lean') else [], first):
            if part.get('glow') and 'box' in part and part['on'] != 'roof' and (line is None or np.abs(line.out[line.strip((part['box'][0] + part['box'][2]) / 2)]).min() > 1e-3):
                found[index] = block, shift
    return found


def _bared(block, shift, part, low, high):
    """How much of its wall that one can see, in square metres, lies in the box a part before it is lit in: all of it there where the part stands off the wall, or what is not right behind it, some centimetres round it aside, which every lamp lights. What a frame or another part lying on the wall covers is not seen."""
    line = _Line(block) if 'line' in block else None; wall = 'front' if line else part['on']; origin, along, outward = _axes(block['size'], wall); left, _, right, _ = part['box']
    u, z = np.arange(0.01, block['size'][0 if wall in ('front', 'rear') else 1], 0.02), np.arange(0.01, block['size'][2], 0.02); off = _panes(block, wall, u, z)[0]
    foot, ways = (np.array([line.place(one, 0.0) for one in u]), np.array([[*line.out[line.strip(one)], 0.0] for one in u])) if line else (origin + along * u[:, None], np.tile(outward, (len(u), 1)))
    spots = foot[None] + off[..., None] * ways[None] + z[:, None, None] * np.array([0, 0, 1.0]); spots = _leaned(block, spots).reshape(spots.shape) + shift
    held = ((spots >= low) & (spots <= high)).all(-1)
    for other in block.get('parts', []):
        if other is not part and other.get('on') == part['on'] and 'box' in other and other['out'][0] <= LOOSE:
            a, foot, b, top = other['box']; held &= ~np.outer((z > foot) & (z < top), (u > a) & (u < b))
    return float((held & ((part['out'][0] > LOOSE) | (u < left - 0.05) | (u > right + 0.05))[None]).sum()) * 0.02 ** 2


def _framed(spec, block, shift, part, corners, low, high):
    """How much of another part that one can see, in square metres, lies in the box a lamp on a leaning wall is lit in: beside the lamp or before it. The frame right round it aside, some centimetres, which every lamp lights."""
    origin, along, outward = _axes(block['size'], part['on']); left, _, right, _ = part['box']

    def clear(spots):
        rel = _leaned(block, spots - shift, back=True) - origin; u = rel @ along; return (u < left - 0.05) | (u > right + 0.05) | (rel @ outward > part['out'][1] + 0.05)
    return sum(_seen(blocks(spec), three, low, high, clear) for three in corners)


def _spilt(spec, vertices, faces, spans):
    """[(a glowing part, what else stands in its light)]: a board or a pier a tube runs round, of which SPILT or more lies in the tube's box."""
    corners = vertices[faces]; least, most = corners.min(1), corners.max(1); owner = np.full(len(faces), -1); found = []
    for index, (a, b) in enumerate(spans):
        owner[(faces[:, 0] >= a) & (faces[:, 0] < b)] = index
    slanted = _slanted(spec)
    for index, (part, (a, b)) in enumerate(zip(_parts(spec), spans)):
        if index in slanted:  # a box on a slanted strip, or on a wall that leans, does not fill the bounds it is lit in, as others do
            low, high = _light(part, index, vertices, faces, spans)[0]; area = _shared(least, most, low, high); near = [int(other) for other in np.unique(owner) if other >= 0 and other != index and area[owner == other].sum() / 2 >= SPILT]
            found += [(index, other) for other in near if 'line' in slanted[index][0] or _framed(spec, *slanted[index], part, corners[owner == other], low, high) >= SPILT_GLASS]
            found += [(index, -1)] if _bared(*slanted[index], part, low, high) >= SPILT else []
        elif part.get('glow') and 'box' not in part:
            area = _shared(least, most, vertices[a:b].min(0) + KEEP / 2, vertices[a:b].max(0) - KEEP / 2); found += [(index, int(other)) for other in np.unique(owner) if other != index and area[owner == other].sum() / 2 >= SPILT]
    return found


def _strips(name, block, shift):
    """[(what the glass is called, the corners it is lit between)] of a block with a line, strip by strip: one box round a corner would hold what stands behind."""
    line = _Line(block); found = []
    for index, one in enumerate(block['relief']['front']):
        if one.get('glass'):
            left, foot, right, top = one['at']; cuts = [u for u in line.at if left + 1e-4 < u < right - 1e-4]
            for a, b in zip([left, *cuts], [*cuts, right]):
                strip = line.strip((a + b) / 2); found.append((one.get('part', f'{name} glass {index}'), _leaned(block, [line.place(u, one['out'], z, strip) for u in (a, b) for z in (foot, top)]) + shift))
    return found


def _before(spec, vertices, faces, spans, grow=0.02):
    """[(what a glass is called, an unlit part)]: a post or a frame before slanted glass, whose box is square to the axes and reaches out in front of it, so that it would be lit with it."""
    corners = vertices[faces]; least, most = corners.min(1), corners.max(1); parts = _parts(spec); found = {}
    boxes = [(called, places.min(0) - grow, places.max(0) + grow) for name, block, shift, _ in blocks(spec) if 'line' in block for called, places in _strips(name, block, shift)]
    for index, (part, (a, b)) in enumerate(zip(parts, spans)):
        if not part.get('glow'):
            own = (faces[:, 0] >= a) & (faces[:, 0] < b); found |= {(called, index): None for called, low, high in boxes if _shared(least[own], most[own], low, high).sum() / 2 >= SPILT_GLASS}
    return list(found)


def _filled(block, spots):
    """Which places of a block's own space, (n, 3), lie inside it: between its walls as they stand there, and under its roof or in its parapet."""
    spots = _leaned(block, spots, back=True); size = block['size']; across, heights, out = grid(block); row = np.clip(np.searchsorted(heights, spots[:, 2]) - 1, 0, len(heights) - 2); inside, inner = np.ones(len(spots), bool), np.ones(len(spots), bool)
    for wall in _sides(block):
        if 'line' in block:
            u, off = _Line(block).reach(spots[:, :2])
        else:
            origin, along, outward = _axes(size, wall); u, off = (spots - origin) @ along, (spots - origin) @ outward
        stands = out[wall][np.clip(np.searchsorted(across[wall], u) - 1, 0, len(across[wall]) - 2), row]; inside &= off < stands - 1e-3; inner &= off < -block['roof']['thick']
    return inside & (spots[:, 2] > 1e-3) & (spots[:, 2] < np.where(inner, size[2] - block['roof']['deep'], size[2]) - 1e-3)


def _shell(spec):
    """(the corners of each face of the walls, roofs and undersides, without parts, whose each is: a number in `blocks`)."""
    made = _Made(spec); starts = []
    for name, block, shift, _ in blocks(spec):
        starts.append(len(made.vertices)); (_bowed if 'line' in block else _walls)(block, made); (_bowed_roof if 'line' in block else _roof)(block, made)
        if name and 'under' in spec['blocks'][name]:
            _under(block, made, spec['blocks'][name]['under'])
        _stand(made, starts[-1], block, shift)
    vertices, _, _, faces = made.arrays(); return vertices[faces], np.searchsorted(starts, faces[:, 0], side='right') - 1


def _held(corners, low, high):
    """What of a triangle lies in a box: the triangles of it, (n, 3, 3)."""
    piece = list(corners)
    for axis in range(3):
        for edge, sign in ((low[axis], 1), (high[axis], -1)):
            kept = []
            for one, two in zip(piece, piece[1:] + piece[:1]):
                a, b = sign * (one[axis] - edge), sign * (two[axis] - edge); kept += [one] if a >= 0 else []; kept += [one + (two - one) * a / (a - b)] if a * b < 0 else []
            piece = kept
    return np.array([(piece[0], one, two) for one, two in zip(piece[1:], piece[2:])]).reshape(-1, 3, 3)


def _seen(every, three, low, high, where=None):
    """How much of a triangle, in square metres, lies in a box and can be seen: outside every block of `every`, and where `where` says so of places on it."""
    a, b = np.meshgrid(np.arange(0.5, 12) / 12, np.arange(0.5, 12) / 12); a, b = np.sqrt(a.ravel()), b.ravel(); weights = np.stack([1 - a, a * (1 - b), a * b], 1); way = np.cross(three[1] - three[0], three[2] - three[0]); way = way / max(np.linalg.norm(way), 1e-12); much = 0.0
    for piece in _held(three, low, high):
        spots = weights @ piece; seen = np.ones(len(spots), bool) if where is None else where(spots)
        for _, block, shift, _ in every if seen.any() else ():
            seen &= ~_filled(block, spots + way * 0.01 - shift)
        much += seen.mean() * np.linalg.norm(np.cross(piece[1] - piece[0], piece[2] - piece[0])) / 2
    return much


def _beside(spec, shell, own, low, high):
    """{another block: how much of its walls and roof that one can see, in square metres, lies in a box that something of the block `own` is lit in}."""
    corners, owner = shell; every = blocks(spec); found = {}
    for index in np.flatnonzero((corners.min(1) < high).all(1) & (corners.max(1) > low).all(1)):
        name = every[owner[index]][0]
        if name != own:
            found[name] = found.get(name, 0.0) + _seen(every, corners[index], low, high)
    return found


def _glare(spec):
    """[(what a glass or a lamp is called, a block)]: slanted glass, or a lamp on a slanted or leaning wall, in whose box, square to the axes, another block's wall or roof stands, so that it would be lit with it. The outermost centimetres of the light, which graze what the glass ends at, do not count."""
    if 'blocks' not in spec:
        return []
    shell = _shell(spec); found = {}; slanted = _slanted(spec)
    for name, block, shift, first in blocks(spec):
        if 'line' in block or block.get('lean'):
            line = _Line(block) if 'line' in block else None; lit = [(called, places, SPILT_GLASS) for called, places in _strips(name, block, shift)] if line else []
            for index, part in enumerate(block.get('parts', []), first):
                if index in slanted:
                    left, foot, right, top = part['box']; strip = line.strip((left + right) / 2) if line else None; put = (lambda u, z, out: line.place((left + right) / 2, out, z, strip) + np.append(line.along[strip], 0) * (u - (left + right) / 2)) if line else (lambda u, z, out, place=_frame(block, part)[0]: place((u, z, out)))
                    lit.append((f'part {_called(spec, index)}', _leaned(block, [put(u, z, out) for u in (left, right) for out in part['out'] for z in (foot, top)]) + shift, SPILT))
            for called, places, most in lit:
                found |= {(called, other): None for other, much in _beside(spec, shell, name, places.min(0) + 0.03, places.max(0) - 0.03).items() if much >= most}
    return list(found)


def _coplanar(every, corners, owner, pair):
    """{(an owner of faces, another): [square metres, a place]}: where faces of two owners that `pair` lets be compared lie in one plane, look the same way and are both seen, outside every block. The game shows now one and now the other: they flicker. Faces are told apart by the axis they look along most, and laid down along it."""
    way = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]); area = np.linalg.norm(way, axis=1); way /= np.maximum(area, 1e-12)[:, None]; least, most = corners.min(1), corners.max(1); main = np.abs(way).round(4).argmax(1); seen = {}  # rounded, or of two walls at 45 degrees each could go to another axis
    for axis in range(3):
        rest = [one for one in range(3) if one != axis]
        for sign in (1, -1):
            flat = np.flatnonzero((main == axis) & (way[:, axis] * sign > 0) & (area > 1e-6)); wide = np.minimum(most[flat][:, None, rest], most[flat][None, :, rest]) - np.maximum(least[flat][:, None, rest], least[flat][None, :, rest])
            pairs = np.argwhere(pair(owner[flat][:, None], owner[flat][None]) & (way[flat] @ way[flat].T > 0.9999) & (wide > 0.01).all(-1))
            for one, two in flat[pairs]:
                away = (corners[two] - corners[one, 0]) @ way[one]
                if away.min() >= FLUSH or away.max() <= -FLUSH:
                    continue
                low, high = np.maximum(least[one, rest], least[two, rest]), np.minimum(most[one, rest], most[two, rest]); spots = np.stack(np.meshgrid(*(np.linspace(a, b, 19)[1::2] for a, b in zip(low, high))), -1).reshape(-1, 2); both = np.ones(len(spots), bool); laid = []
                for face in (one, two):
                    three = corners[face][:, rest]; turns = np.stack([(b[0] - a[0]) * (spots[:, 1] - a[1]) - (b[1] - a[1]) * (spots[:, 0] - a[0]) for a, b in zip(three, np.roll(three, -1, axis=0))]); both &= (turns >= 0).all(0) | (turns <= 0).all(0)
                    laid.append(corners[face, 0, axis] - (spots - corners[face, 0, rest]) @ way[face, rest] / way[face, axis])
                both &= np.abs(laid[0] - laid[1]) * abs(way[one, axis]) < FLUSH; before = np.zeros((len(spots), 3)); before[:, rest] = spots; before[:, axis] = laid[0]; before += way[one] * 0.01
                for _, block, shift, _ in every if both.any() else ():
                    both &= ~_filled(block, before - shift)
                if both.any():
                    key = int(owner[one]), int(owner[two]); held = seen.setdefault(key, [0.0, before[both][0]]); held[0] += both.mean() * np.prod(high - low) / abs(way[one, axis])
    return {key: one for key, one in seen.items() if one[0] >= SPILT}


def _drawn(spec, vertices, uvs, faces):
    """{picture: pieces}: what the converter would cut the faces into whose picture is drawn out (`convert.relaid`), where it
    comes to more than DRAWN in all. The Chavez Casino went from 8,380 triangles to 216,565 that way, and past what a building
    may have, minutes into its conversion (2026-12-31)."""
    from . import convert
    least, _, area, _ = convert.picture_grain(vertices, uvs, faces); sound = area > 1e-8; spots, _ = layout(spec); found = {}
    for one in np.nonzero(sound & (area >= convert.STRETCH_AREA) & (least < np.median(least[sound]) * convert.STRETCH_SHARE))[0]:
        corners = vertices[faces[one]]; x, y = uvs[faces[one]].mean(0) * _across(spec); side = np.linalg.norm(corners - np.roll(corners, -1, 0), axis=1).max()
        name = next((key for key, (left, top, wide, high) in spots.items() if left - 1 <= x <= left + wide + 1 and top - 1 <= y <= top + high + 1), '?').split('#')[0]
        found[name] = found.get(name, 0) + int(min(max(np.ceil(side / convert.RELAY_PIECE), 1), 40)) ** 2
    return found if sum(found.values()) > DRAWN else {}


def _flush(spec):
    """[(a block, another, a place)]: where walls or roofs of two blocks flicker in one plane."""
    every = blocks(spec); corners, owner = _shell(spec); return [(every[one][0], every[two][0], place) for (one, two), (_, place) in _coplanar(every, corners, owner, lambda one, two: one < two).items()]


def _level(spec, vertices, faces, spans):
    """[(a part, a place)]: where a part flickers in one plane with a wall, a roof or an underside."""
    owner = np.full(len(faces), -1)
    for index, (a, b) in enumerate(spans):
        owner[(faces[:, 0] >= a) & (faces[:, 0] < b)] = index
    return [(part, place) for (_, part), (_, place) in _coplanar(blocks(spec), vertices[faces], owner, lambda one, two: (one < 0) & (two >= 0)).items()]


def _longest(spec):
    return max(length(spec['size'], wall) for wall in _sides(spec))


def _borrowed(spec):
    """[(picture, what shows it)] of the roof and the unlit parts that show glass of a wall's picture: they are laid after the walls, and
    the light goes by where the last of all that shows a place of a picture stands, so the window would stay dark."""
    size, roof = spec['size'], spec['roof']; thick, deep = roof['thick'], roof['deep']; found = []

    def glass(name, left, foot, right, top):  # whether a stretch of a picture is glass of some wall
        u, z = (np.arange(low + 0.005, high, 0.01) for low, high in ((left, right), (foot, top)))
        for wall in _sides(spec):
            shown = _wall(spec, wall); long = length(size, wall); places = u - shown['from']; places = long - places if shown['mirror'] else places; held = places[(places > 0) & (places < long)]
            if shown['picture'] == name and len(held) and len(z) and _panes(spec, wall, held, z)[1].any():
                return True
        return False
    whole = lambda name: glass(name, 0, 0, *spec['pictures'][name]['size'])
    for wall in _sides(spec):
        shown = _wall(spec, wall); long = length(size, wall); own = roof.get('cap'); name = own or shown['picture']; start = 0 if own else shown['from']; tall = spec['pictures'][name]['size'][1] if own else size[2]
        if glass(name, start, tall - thick - (0 if 'inside' in roof else deep), start + long, tall):
            found.append((name, 'the parapet'))
    if 'inside' in roof and glass(roof['inside'], 0, spec['pictures'][roof['inside']]['size'][1] - thick - deep, _longest(spec), spec['pictures'][roof['inside']]['size'][1] - thick):
        found.append((roof['inside'], 'the parapet'))
    if whole(roof['picture']):
        found.append((roof['picture'], 'the roof'))
    walls = {_wall(spec, wall)['picture'] for wall in _sides(spec)}
    for index, part in enumerate(spec.get('parts', [])):
        found += [(name, f"part {index} ({part.get('part', next(kind for kind in KINDS if kind in part))})") for name in sorted({part[key] for key in FACES if key in part} & walls) if not part.get('glow') and whole(name)]
    return list(dict.fromkeys(found))


def told(spec, vertices, faces, spans):
    """{height, door, lit}: what the game set copies, on the finished model, which the converter stands on the ground with the middle of its bounds over the origin."""
    middle = np.append((vertices[:, :2].min(0) + vertices[:, :2].max(0)) / 2, 0.0); neat = lambda values: [round(float(one), 3) for one in values]; lit = []

    def box(corners, part, grow=0.02):
        corners = np.asarray(corners, float) - middle; return {'part': part, 'box': [neat(corners.min(0) - grow), neat(corners.max(0) + grow)]}
    for name, block, shift, _ in blocks(spec):
        called = f'{name} ' if name else ''
        if 'line' in block:
            lit += [box(places, part) for part, places in _strips(name, block, shift)]; continue
        for wall in WALLS:
            origin, along, outward = _axes(block['size'], wall)
            for index, one in enumerate(block.get('relief', {}).get(wall, [])):
                if one.get('glass') and not _again(block, wall, one['at'][0], one['at'][2]):  # a wall laid later that shows it tells of it: the light goes by where that one stands, and both are lit
                    left, foot, right, top = one['at']; lit.append(box([origin + shift + along * u + outward * one['out'] + np.array([0, 0, z]) for u in (left, right) for z in (foot, top)], one.get('part', f'{called}{wall} glass {index}')))
    for index, (part, (a, b)) in enumerate(zip(_parts(spec), spans)):
        if part.get('glow'):
            lit.append(box(vertices[a:b], part.get('part', f'lamp {index}'))); low, high = _light(part, index, vertices, faces, spans)[0] - middle; lit[-1]['box'] = [neat(low), neat(high)]
    found = {'height': round(float(vertices[:, 2].max()), 4), 'lit': lit}
    if 'door' in spec:
        block, shift = next((block, shift) for name, block, shift, _ in blocks(spec) if name == spec['door'].get('block', ''))
        origin, along, outward = _axes(block['size'], spec['door']['on']); found['door'] = {'at': neat(origin + shift + along * spec['door']['at'] - middle), 'facing': FACING[spec['door']['on']]}
    return found


def _check_joined(name, spec):
    """Checks a building of several blocks: each as a building of its own, and what they share."""
    number = lambda one: type(one) in (int, float); unknown = set(spec) - {'shape', 'pictures', 'blocks', 'door', 'roughness', 'bump', 'of', 'pages'}; require(not unknown, f'{name}: a building of blocks has unknown keys {sorted(unknown)}')
    every = spec['blocks']; require(isinstance(every, dict) and every and all(isinstance(key, str) and key and isinstance(one, dict) for key, one in every.items()), f'{name}: blocks is {{name: block}}')
    for key, one in every.items():
        at = one.get('at'); require(isinstance(at, list) and len(at) == 3 and all(map(number, at)) and at[2] >= 0, f"{name}: the block {key} states where it stands, at [left, back, foot] metres from the front's left end")
        require(('line' in one) != ('size' in one), f'{name}: the block {key} states its size, or the line its wall runs along')
        require('door' not in one and 'pictures' not in one, f'{name}: the block {key} takes its pictures from the building, and the door is told of the whole')
        require(('under' in one) == (at[2] > 0) and ('under' not in one or one['under'] in spec['pictures']), f'{name}: a block that stands off the ground, and no other, names the picture under it: {key}')
        if 'line' in one:
            line = one['line']; places = isinstance(line, list) and len(line) >= 3 and all(isinstance(spot, list) and len(spot) == 2 and all(map(number, spot)) for spot in line); require(places and all(a != b for a, b in zip(line, line[1:])), f'{name}: the line of the block {key} runs through three places [across, back] or more')
            radii = one.get('round', 0.0); require((number(radii) and radii >= 0) or (isinstance(radii, list) and len(radii) == len(line) - 2 and all(number(radius) and radius >= 0 for radius in radii)), f'{name}: round is the radius of the corners of the line of the block {key}, or of each between its ends')
            require('strips' not in one or type(one['strips']) is int and 1 <= one['strips'] <= 24, f'{name}: strips is how many flat strips a rounded corner of the block {key} is made of'); require(number(one.get('high')) and one['high'] > 0 and 'wall' in one and 'walls' not in one, f'{name}: the block {key} states how high it is and the picture of its wall')
            relief = one.get('relief', []); require(isinstance(relief, list), f'{name}: the relief of the block {key} is one list, along its line'); steps = np.diff(np.asarray(line, float), axis=0); long = np.linalg.norm(steps, axis=1); way = steps / long[:, None]; turn = np.arctan2(way[:-1, 0] * way[1:, 1] - way[:-1, 1] * way[1:, 0], (way[:-1] * way[1:]).sum(1))
            require((turn >= -1e-6).all() and (turn < np.radians(170)).all() and turn.sum() <= 2 * np.pi + 1e-6, f'{name}: the line of the block {key} bulges outward everywhere, told from left to right as one faces it')
            taken = np.r_[0, (np.asarray(radii if isinstance(radii, list) else [radii] * len(turn), float) * np.tan(turn / 2)), 0]; require((taken[:-1] + taken[1:] <= long + 1e-6).all(), f'{name}: the corners of the line of the block {key} are rounder than its legs allow')
    parts = _parts(spec); require(len(parts) <= MOST_JOINED, f'{name}: a building of blocks has up to {MOST_JOINED} parts'); glassy, shown = {}, {}
    for key, block, _, _ in blocks(spec):
        check(f'{name}, {key}', block, joined=True); require(spec['blocks'][key]['at'][2] == 0 or all((cells[:, 0] == 0).all() for cells in grid(block)[2].values()), f'{name}: the walls of {key} stand level at their foot, or its underside would not meet them')
        walls = {wall: _wall(block, wall)['picture'] for wall in _sides(block)}; glassy |= {walls[wall]: key for wall in walls if any(one.get('glass') for one in block.get('relief', {}).get(wall, []))}
        for picture in {*walls.values(), *(block['roof'][one] for one in ('picture', 'cap', 'inside') if one in block['roof']), *(part[one] for part in block.get('parts', []) for one in FACES if one in part)}:
            shown.setdefault(picture, set()).add(key)
        shown.setdefault(spec['blocks'][key].get('under'), set()).add('an underside')
    twice = sorted(picture for picture in glassy if len(shown[picture]) > 1); require(not twice, f'{name}: a picture with glass on it is shown by more than one block, and only the last of them would be lit: ' + ', '.join(twice))
    door = spec.get('door'); boxes = {key for key, one in every.items() if 'size' in one}
    require(door is None or isinstance(door, dict) and set(door) == {'block', 'on', 'at'} and door['block'] in boxes and door['on'] in WALLS and number(door['at']) and 0 < door['at'] < length(every[door['block']]['size'], door['on']), f'{name}: the door states the block and the wall it is on and its middle along it; a line has none')
    if door is not None:
        require(every[door['block']]['at'][2] == 0, f"{name}: the door is on {door['block']}, which stands off the ground")
        block, shift = next((block, shift) for key, block, shift, _ in blocks(spec) if key == door['block']); origin, along, outward = _axes(block['size'], door['on']); spots = np.array([origin + shift + along * (door['at'] + aside) + outward * out + [0, 0, up] for aside in (-DOOR / 2, DOOR / 2) for out in (0.05, STEP) for up in (0.3, HEAD - LOOSE - 0.01)])
        shut = [key for key, other, place, _ in blocks(spec) if key != door['block'] and _against(other)(((spots - place).min(0), (spots - place).max(0)))]; require(not shut, f'{name}: the door opens into ' + ', '.join(shut))


def check(name, spec, joined=False):
    """Checks a building; `joined`: a block of one, as `blocks` tells it."""
    number = lambda one: type(one) in (int, float); numbers = lambda one, count: isinstance(one, list) and len(one) == count and all(map(number, one)); file = lambda one: isinstance(one, str) and Path(one).name == one
    require(isinstance(spec, dict) and spec.get('shape') == 'building', f'{name}: a building states "shape": "building"')
    require('pages' not in spec or type(spec['pages']) is int and 2 <= spec['pages'] <= 4, f'{name}: pages is 2 to 4, how many files across and up its picture ships as')
    if 'blocks' in spec:
        return _check_joined(name, spec)
    require(joined or 'line' not in spec, f'{name}: a wall along a line is told on a block: state `blocks`, one of them with the line')
    unknown = set(spec) - {'shape', 'size', 'pictures', 'walls', 'relief', 'roof', 'parts', 'door', 'roughness', 'bump', 'of', 'pages', 'lean', *(('line', 'round', 'strips', 'high', 'wall') if 'line' in spec else ())}; require(not unknown, f'{name}: unknown keys {sorted(unknown)}')
    size = spec.get('size'); require(numbers(size, 3) and all((0 if 'line' in spec else 0.3) <= one <= 100 for one in size), f'{name}: size is [width, depth, height] in metres')
    pictures = spec.get('pictures'); require(isinstance(pictures, dict) and pictures, f'{name}: a building states its pictures')
    for key, one in pictures.items():
        require(isinstance(one, dict) and not set(one) - {'reference', 'colour', 'size', 'corners', 'fine', 'trim', 'wear', 'roughness'} and ('reference' in one) != ('colour' in one) and numbers(one.get('size'), 2) and min(one['size']) > 0
                and (file(one['reference']) if 'reference' in one else numbers(one['colour'], 3)) and not ('trim' in one and 'corners' in one), f'{name}: the picture {key} is a reference (a file name) or a colour, with the size it shows in metres')
        require(number(one.get('fine', 1)) and 0.1 <= one.get('fine', 1) <= 8, f'{name}: the picture {key} is 0.1 to 8 times as fine as the rest')
        require('#' not in key, f'{name}: the picture {key} has a # in its name')
    shown = lambda key: isinstance(key, str) and key in pictures
    require(isinstance(spec.get('walls'), dict) and set(spec['walls']) == set(_sides(spec)), f'{name}: walls states the picture of each of {WALLS}')
    for wall in _sides(spec):
        one = _wall(spec, wall); long = length(size, wall); require(set(one) == {'picture', 'from', 'mirror'} and shown(one['picture']) and number(one['from']) and one['from'] >= 0 and type(one['mirror']) is bool, f'{name}: the {wall} wall names a picture')
        across, up = pictures[one['picture']]['size']; require(one['from'] + long <= across + 0.02, f'{name}: the {wall} wall is {long} m long and its picture shows {across - one["from"]:.2f}'); require(abs(up - size[2]) <= 0.02, f"{name}: the {wall} wall's picture shows {up} m up, and the wall is {size[2]}")
    relief = spec.get('relief', {}); require(isinstance(relief, dict) and not set(relief) - set(_sides(spec)), f'{name}: relief is told wall by wall')
    for wall, rows in relief.items():
        for index, one in enumerate(rows):
            require(isinstance(one, dict) and {'at', 'out'} <= set(one) <= {'at', 'out', 'glass', 'arch', 'face', 'part'} and numbers(one['at'], 4) and number(one['out']) and -3 <= one['out'] <= 3, f'{name}: relief {index} of the {wall} wall is at [left, foot, right, top] and stands out by metres')
            left, foot, right, top = one['at']; require(0 <= left < right <= length(size, wall) + 1e-6 and 0 <= foot < top <= size[2] + 1e-6, f'{name}: relief {index} of the {wall} wall lies on it')
            require('arch' not in one or 'line' not in spec, f'{name}: relief {index} is arched, which a wall along a line cannot be')
            require('arch' not in one or number(one['arch']) and 0 < one['arch'] <= top - foot and number(one.get('face', 0.0)), f'{name}: relief {index} of the {wall} wall is arched by a rise within its height')
            require('arch' not in one or left > 0 and right < length(size, wall) - 1e-6 and top < size[2] - 1e-6, f'{name}: relief {index} of the {wall} wall is arched and reaches a corner or the top of the building, which would stand open over the arch; keep it off them')
    lean = spec.get('lean', 0.0); require(number(lean) and abs(lean) < _plan(spec)[1].min() / 2, f'{name}: lean is how many metres its walls stand in at their top, less than a quarter of how wide it is')
    if lean:
        require(not any('arch' in one for rows in relief.values() for one in rows), f'{name}: a leaning wall has no arch'); require('line' in spec or not any(one.get('glass') for rows in relief.values() for one in rows), f'{name}: a box that leans has no glass: give the block a line')
        require('line' not in spec or not any(part.get('glow') and 'box' in part and part.get('on') != 'roof' for part in spec.get('parts', []) if isinstance(part, dict)), f'{name}: a wall along a line that leans has no lamp box on it')
    roof = spec.get('roof'); require(isinstance(roof, dict) and {'picture', 'deep', 'thick'} <= set(roof) <= {'picture', 'deep', 'thick', 'cap', 'inside'} and shown(roof['picture']) and ('cap' not in roof or shown(roof['cap'])) and ('inside' not in roof or shown(roof['inside'])) and number(roof['deep']) and 0 < roof['deep'] < size[2] and number(roof['thick']) and 0 < roof['thick'] < (min(size[:2]) / 3 if 'line' not in spec else 1.0), f'{name}: the roof states its picture, how deep it lies and how thick its parapet is')
    require('inside' not in roof or spec['pictures'][roof['inside']]['size'][0] >= _longest(spec) - 1e-6 and spec['pictures'][roof['inside']]['size'][1] >= roof['deep'] + roof['thick'], f'{name}: the picture inside the parapet is as wide as the longest wall')
    covers = roof['thick'] + (0 if 'inside' in roof else roof['deep']); require('cap' not in roof or pictures[roof['cap']]['size'][0] >= _longest(spec) - 1e-6 and pictures[roof['cap']]['size'][1] >= covers - 1e-6, f'{name}: the picture on the cap is as wide as the longest wall and shows {covers:g} m up')
    across, heights, out = grid(spec)
    for index, wall in enumerate(WALLS if 'line' not in spec else ()):  # what is set back at a corner takes that much off the end of the wall beside it
        first, last = np.maximum(0, -out[WALLS[index - 1]][-1]), np.maximum(0, -out[WALLS[(index + 1) % 4]][0]); wide = np.diff(across[wall])
        require((first <= wide[0] + 1e-6).all() and (last <= wide[-1] + 1e-6).all() and (len(wide) > 1 or (first + last <= wide[0] + 1e-6).all()), f'{name}: a recess beside the {wall} wall runs to the corner and is deeper than the first strip of that wall; keep it off the corner or make it shallower')
    if 'line' in spec:
        line = _Line(spec); deepest = max(roof['thick'], -out['front'].min()); inner = np.array([line.place(u, -deepest)[:2] for u in line.at]); require(((np.diff(inner, axis=0) * line.along).sum(1) > 0).all(), f'{name}: a corner is too tight for how deep its wall is set back, or how thick its parapet is')
    for wall in _sides(spec):
        require(out[wall][:, heights[1:] > size[2] - roof['deep'] + 1e-6].min() > -roof['thick'], f"{name}: a recess of the {wall} wall reaches above the roof and is as deep as the parapet there is thick ({roof['thick']} m) or deeper; make it shallower or end it at the roof")
        for one, face, round_ in _arches(spec, wall) if 'line' not in spec else ():
            require(one['out'] < face <= round_, f"{name}: the arch at {one['at']} of the {wall} wall is filled {face} m out, set back {one['out']}, and the wall beside or over it stands {round_} m out: an arch is set back from the wall all round it, and what fills it stands no further out than that wall, or its edge is open")
        for place, one in enumerate(relief.get(wall, [])):
            for later, _, _ in _again(spec, wall, one['at'][0], one['at'][2]) if one.get('glass') and 'line' not in spec else ():
                require(not _dark(spec, wall, one, later), f"{name}: the glass {one.get('part', place)} of the {wall} wall shows on the {later} wall too, which has the same picture; state all of it there as well, with nothing over it that this wall has not, or some of it stays unlit")
    met = _meet(spec) if 'line' not in spec else []; require(not met, f'{name}: recesses run into each other inside the building: ' + ', '.join(f'the {one} wall and the {other}' for one, other in met) + '; make them shallower or move them apart')
    parts = spec.get('parts', []); require(isinstance(parts, list) and len(parts) <= MOST, f'{name}: parts is a list of up to {MOST}')
    known = {'box': {'out', 'front', 'side', 'top', 'under', 'rear'}, 'plate': {'out', 'front', 'top', 'under'}, 'pipe': {'thick', 'bend'}, 'turned': {'at', 'axis', 'sides', 'wraps'}, 'rail': {'high', 'thick', 'foot'}}
    for index, part in enumerate(parts):
        kinds = [kind for kind in KINDS if isinstance(part, dict) and kind in part]; require(len(kinds) == 1, f'{name}: part {index} is one of {KINDS}'); kind = kinds[0]
        extra = set(part) - known[kind] - {kind, 'on', 'facing', 'skin', 'glow', 'part'}; require(not extra, f'{name}: part {index} has unknown keys {sorted(extra)}')
        require(part.get('on') in (*_sides(spec), 'roof') and part.get('facing', 'front') in _sides(spec) and ('facing' not in part or part['on'] == 'roof'), f'{name}: part {index} is on a wall or on the roof')
        require(all(shown(part[key]) for key in ('skin', 'front', 'side', 'top', 'under', 'rear') if key in part) and ('skin' in part or kind == 'plate'), f'{name}: part {index} names the pictures it shows, a skin among them')
        if kind in ('box', 'plate'):
            require(numbers(part[kind], 4) and part[kind][0] < part[kind][2] and part[kind][1] < part[kind][3] and numbers(part.get('out'), 2) and part['out'][0] < part['out'][1], f'{name}: part {index} is [left, foot, right, top] and out [near, far]')
            require(kind == 'box' or 'front' in part and pictures[part['front']].get('trim'), f'{name}: part {index}, a plate, shows a trimmed picture, whose outline it is cut to')
        elif kind == 'pipe':
            require(isinstance(part['pipe'], list) and len(part['pipe']) >= 2 and all(numbers(one, 3) for one in part['pipe']) and number(part.get('thick')) and part['thick'] > 0, f'{name}: part {index} is a pipe through two places or more, and states how thick it is')
        elif kind == 'turned':
            require(isinstance(part['turned'], list) and len(part['turned']) >= 2 and all(numbers(one, 2) and one[1] >= 0 for one in part['turned']) and numbers(part.get('at'), 3) and numbers(part.get('axis', [0, 1, 0]), 3) and any(part.get('axis', [1])), f'{name}: part {index} is turned rings of [along, radius] and states where its foot is')
            sides, wraps = part.get('sides', 16), part.get('wraps', 1); require(type(sides) is int and 3 <= sides <= 64 and type(wraps) is int and wraps >= 1 and sides % wraps == 0, f'{name}: part {index} has 3 to 64 sides, and wraps its picture a number of times that divides them')
            require('line' not in spec or part['on'] == 'roof' or part.get('axis', [0, 1, 0])[::2] == [0, 0], f'{name}: part {index} is turned about an upright, as all on a wall along a line are')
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
    require(not adrift, f'{name}: parts hang in the air: ' + ', '.join(one + ' (a block)' if isinstance(one, str) else _called(spec, one) for one in adrift))
    sunk = [_called(spec, index) for index, (a, b) in enumerate(spans) if vertices[a:b, 2].min() < -1e-3]
    require(not sunk, f'{name}: parts reach under the ground, which the converter would stand the building on: ' + ', '.join(sunk))
    spilt = _spilt(spec, vertices, faces, spans); called = lambda index: 'a wall or the roof' if index < 0 else 'part ' + _called(spec, index)
    require(not spilt, f'{name}: what stands within the outline of a glowing part would be lit with it: ' + ', '.join(f'{called(other)} in {called(index)}' for index, other in spilt) + '; state a tube that runs round something as a pipe for each leg, stand it further out, or cut a tall lamp on a slanted wall into shorter ones')
    before = _before(spec, vertices, faces, spans)
    require(not before, f'{name}: unlit parts stand in the light of slanted or rounded glass and would be lit with it: ' + ', '.join(f'part {_called(spec, index)} in {glass}' for glass, index in before) + '; stand them further out, or state the glass in shorter pieces')
    glare = _glare(spec)
    require(not glare, f'{name}: a wall or the roof of another block stands in the light of slanted glass or of a lamp on a slanted wall and would be lit with it: ' + ', '.join(f'{other} in {called_}' for called_, other in glare) + '; keep them clear of each other, or state the glass in shorter pieces')
    flush = _flush(spec) if 'blocks' in spec else []
    require(not flush, f'{name}: walls or roofs of two blocks lie in one plane and would flicker: ' + ', '.join(f'{one} and {two} at {[round(float(value), 2) for value in (-place[0], -place[1], place[2])]}' for one, two, place in flush) + ' (across, back, up); move one of them two centimetres')
    level = _level(spec, vertices, faces, spans)
    require(not level, f'{name}: parts lie in one plane with a wall or a roof and would flicker: ' + ', '.join(f'{_called(spec, index)} at {[round(float(value), 2) for value in place]}' for index, place in level) + '; stand their faces two centimetres out of it or behind it')
    drawn = _drawn(spec, vertices, uvs, faces)
    require(not drawn, f'{name}: faces show so little of their picture that the converter would cut them into {sum(drawn.values())} pieces: ' + ', '.join(f'{key} ({count})' for key, count in sorted(drawn.items(), key=lambda one: -one[1]))
            + '; give each a picture of its own, as large as the longest face it goes on, or a higher `fine`')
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
