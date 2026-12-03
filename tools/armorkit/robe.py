"""A jacket on the robe slot: one skinned model with its sleeves (docs/armorkit/starter-outfits-plan.md, step J).

The method is the robe trial's v10 (docs/robes/results.md), rebuilt here (user, 2026-11-27). The jacket ships in
the A-pose it was generated in, on a skeleton of its own: the body's bind skeleton with each arm turned about its
shoulder onto the jacket's sleeve (`rest`), so the elbow lies on the straight line from shoulder to wrist and
every bone keeps the body's length. Weights are set in that pose. The client skins a robe against its own rest
frames while the clips turn the bones, so nothing is converted to the arms-down bind pose, where the trial's
earlier builds sank the chest and the armpits.

`sleeves` reads each sleeve's line from horizontal sections; `rest` turns the body's arms onto them; `place`
scales and moves the jacket so its sleeves run through the body's shoulders and its shoulders rest on the
body's; `fitted` stretches each sleeve to the body's wrist and widens the jacket to clear the body; `weights`
names each vertex's bones; `model_text` writes the skinned ASCII model (the command-line compiler refuses skin
meshes, and the stock robes ship ASCII); `deform` skins it over the body's clips as the client does.

A robe has no `neck_g`: a robe's neck bone stops the client drawing the neck part, so the collar follows the
torso. Everything works in the bodies' axes: z up, the figure facing +y, its left at -x.
"""
import numpy as np
import scipy.ndimage
import scipy.sparse
import scipy.sparse.csgraph
import scipy.spatial

from . import measure, repose, seams, shell
from .registry import require

BUDGET = {'triangles': 30000, 'texture': 2048}  # jackets, coats and robes (user, 2026-12-02; 20k before, the workwear trial's,
# 2026-11-27); a jacket is chest and arms in one texture
LEVELS = 160  # horizontal sections taken through the jacket to find its sleeves
GIRTH = 0.45  # of the jacket's height: a section curve this long at least, wholly to one side of the middle, is a sleeve
LEAST = 6  # sections a sleeve is found in at least
STEP = 0.03  # of the jacket's height: a sleeve's next section has its middle this near the last one's
SEEN_VIEWS = 64  # directions a piece is looked for from (`seen`)
SEEN_CELL = 0.004  # metres across a cell of the depth grid
SEEN_DEPTH = 0.001  # metres behind the nearest surface in its cell that a point still shows: deeper, it lies under a wall
SEEN_DENSITY = 4  # points sampled per cell's area of surface
LOOSE = 1e-4  # square metres: a piece of surface smaller than this, apart from the rest, is a crumb
SHOULDER_GAP = 0.012  # metres: the jacket's shoulder top rests this far above the body's (a cloth's thickness)
SHOULDER_IN, SHOULDER_OUT = 0.05, 0.02  # metres inside and outside the shoulder joint, across, where the shoulder tops are compared
ARMPIT = 0.08  # metres below the shoulder joints the chest is compared from
FORWARD = np.linspace(-0.06, 0.06, 25)  # metres the jacket is tried forward of its depth's middle on the chest's
ENCLOSED = 0.9  # the share of the cells round the torso the jacket holds the body in, clear (`place`)
SCALES = np.linspace(0.8, 1.6, 321)  # the jacket's scale to the body is looked for among these
CUFF_PAST = 0.02  # metres: a cuff ends this far past the wrist joint, toward the hand
ARMHOLE_NEAR = 0.06  # metres from the torso's armhole edge within which a face is tinted as the sleeves (`run`, `plain_sleeves`): the
# bands ran on round the armhole caps, within 3 cm of it; the pocket flaps lie 10 cm and more away (robe-f90, user 2026-12-03)
BAND_SHARE = 0.2  # the share of a face's texels on another channel than the sleeves' for it to carry a band on from them (`plain_sleeves`)
CUFF_NEAR = 0.15  # metres from the wrist a sleeve's open rim may lie and be its cuff (`centred_cuffs`)
CLEARANCE = 0.02  # metres: the jacket stands this far outside the body, over a shirt
FOLLOWS = ('pelvis', 'torso', 'neck', 'upper', 'fore')  # the bones of `repose.BONES` a jacket's vertex follows by nearness:
# the whole hem on the thighs ballooned it sitting and crouching (user, 2026-11-27: "keep the hem off the thighs"); only the
# front panels take a share of them (`THIGH_HEM`)
SLEEVE, LOW, HIGH = {'l': 0, 'r': 1}, 2, 3  # the parts of a jacket `regions` tells apart
CUT = 0.01  # metres below the lower armpit the sleeves are parted from the body (`regions`)
SEAM = 0.06  # metres over the surface past its own part that a bone of another part fades out over (`allowed`): at 0.06 the
# underarm stretched 12 times with the arms up, at 0.2 10, while the sleeves were joined to the body; parted from it
# (`parted_sleeves`), at 0.2 the body's sides under the arms rose with them in shreds (robe-f44), at 0.06 they stay (robe-f51)
MAJORITY = 4 # passes in which a vertex below the armpits takes the part most of its neighbours are on (`regions`)
HEM_PELVIS = 0.3  # the share of the hem that follows the pelvis, from none at the waist (`follow`): whirlwind 8.3 stretch, was 9.2 blended by nearness
ARM_IN, ARM_FADE = -0.03, 0.08  # metres inboard of a shoulder joint an arm stops moving the body (negative: outboard), and over
# which it fades in (`follow`): from the joint itself the back of the shoulder cap still dipped into the shirt with the arms up
PUSH_SPREAD = 4  # rings of neighbours a vertex pushed out carries with it, fading (`pushed_out`)
PUSH_SAMPLES = 200000  # points spread over an outfit part a vertex inside it is set outside past the nearest of (`pushed_out`)
ARM_UNDER = 0.1 # metres below the shoulder joint an arm moves the body wholly again: the underarm
PELVIS_FRONT = 1.0 # the share of the front panels the pelvis takes at the hip joints, from none at the waist (`follow`)
PELVIS_BACK = 1.0  # and of the back panels: on the torso, the Human female's seat showed through them standing
POSED_FIT = (('pause1', 0.5, None), ('pause2', 0.5, None), ('getlow', 0.5, None), ('getlowlp', 0.5, 'back'), ('sit', 0.5, None), ('pause2', 0.5, None))  # the poses a
# jacket is also set clear of the outfit in (`posed_fit`), and the face only that moves for it: the standing idles (the
# Human female's second steps her left thigh forward through the front panel),
# getting low, the crouch the client holds (getlowlp: the shirt and trousers came through the back; carried to the front
# too it crumpled the chest standing) and sitting, where the Human female's thighs came through the panels
BACK_MOST = 0.025  # metres the crouch's push past the seat (`POSED_FIT`'s 'back') may move a vertex at rest: carried
# back whole, it stood the street jacket's back 10-13 cm off the seat standing (user, 2026-12-03: "the butt is pushed
# out too much"); without it, 4-6 cm, but the seat came through the back crouching
POSED_UNDER = ('legl', 'legr')  # and the outfit's parts besides `UNDER` it stands clear of there
POSED_TOP, POSED_FADE = 0.0, 0.05  # metres above the waist pivot the posed pushes reach, fading out over (`posed_fit`)
ARM_FREE = 0.02  # an arm's share of a vertex below which the posed pushes may move it
SLEEVE_CLIPS = ('pause1', 'pause2', 'sit')  # and the clips whose pushes move the sleeves too (`posed_fit`): the Human
# female's idle lays her forearms against her hips and sitting her thighs; kept off the sleeves the pushes left 3.7% of
# the jacket in the trousers standing and 6.8% sitting, on them 0.5% and 0.6%, the arms no worse (robe-f71 to f73)
STANDOFF = {'pelvis': 0.035}  # metres a jacket stands at least off an outfit's part at rest (`pushed_out`): the female idle sways the hips
THIGH_HEM = 1.0  # the share of the front hem that follows its side's thigh (`follow`): followed by the torso alone it
# went through the thighs sitting and crouching (user, 2026-11-28: "fix the hem on the legs")
THIGH_TOP = 0.06  # metres over the hip joints a front panel starts to follow the thigh: from 0.12 the panels between waist and hips folded into the trousers crouching
THIGH_FRONT = 0.2  # metres over which a panel comes to follow the thigh wholly, from `THIGH_BACK` behind the hip joints
THIGH_BACK = 0.14  # the side panels too: a seated thigh came out through them
THIGH_SPAN = 0.12  # metres below `THIGH_TOP` by which a panel follows its thigh wholly, at most: else by the hem; growing
# to the hem, the Human female's short span from hips to hem left her panels in her thighs sitting and crouching
THIGH_INNER, THIGH_ACROSS = 0.02, 0.08  # metres from the middle the thigh's share starts and is whole: the opening's edges,
# wholly on the thighs, rose into the trousers' belly crouching
THIGH_POWER = 0.5  # the share grows fast below `THIGH_TOP`: at 0.3 by the hip joints a seated thigh still went through the panel
LONGEST = 0.06  # metres an edge of the reduced surface is at most (`reduce`'s `longest`): the sleeves were left as slivers
# up to 25 cm long, from the cuff to the armpit, that cut across the arm bent or raised (robe-f41, 2026-12-01); at 5 cm it stopped at 20,048
LAST_SHIFT = 0.006  # metres the surface may move in the last reductions (`reduce`'s `shift`, else 4 mm): the street jacket stopped at 21,538
SHARP = 4.0  # how much narrower a blend is over the shoulder and round the outer elbow (`narrowed`)
UNDER = ('chest', 'pelvis', 'neck')  # an outfit's parts a jacket is fitted over: the shirt showed through by the hand at 2 cm off the skin
HIDE = ('BICEPR', 'BICEPL', 'FORER', 'FOREL')  # the parts a jacket's sleeves cover; the chest stays, an open jacket shows the shirt
TIER = 2  # the tier a robe's record names for the fixture's tables: it ends on no joint of the seam contract
INFLUENCES = 4  # bones a vertex follows at most (the client's limit)
DECIMALS = 4


def bone_name(name):
    """The body's bone for a bone of `repose.BONES`: the neck's is the torso's (a robe has no neck_g)."""
    kind = repose.kind(name)
    side = name[-1] if kind != name else ''
    return side + {'pelvis': 'pelvis_g', 'torso': 'torso_g', 'neck': 'torso_g', 'thigh': 'thigh_g', 'shin': 'shin_g', 'foot': 'foot_g',
                   'upper': 'bicep_g', 'fore': 'forearm_g', 'hand': 'hand_g'}[kind]


def unpinched(vertices, faces):
    """(vertices, faces, source): the generated surface's walls parted wherever more than two faces meet at an
    edge, its repeated faces taken out. `source[i]` is the vertex given that vertex i is a copy of.

    A jacket is exported as an open shell, its walls a cell apart; where two of them touch, the export joins
    them at an edge four faces share. The street jacket had 8,929 such edges, the reduction keeps every vertex
    on one, and it stopped at 115,561 of its 173,524 faces. Round such an edge the faces are taken in turn, and
    each is joined to the next one that runs the edge the other way: each wall goes on past the edge whole, and
    the two only lie together there. Left unjoined, every such edge was a rim, the shell fell into strips and
    the reduction stopped at 27,826 faces. A face left over (an odd count) ends in a rim."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    faces = faces[np.sort(np.unique(np.sort(faces, axis=1), axis=0, return_index=True)[1])]
    count = len(faces)
    ends = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    slot = np.concatenate([np.stack([np.arange(count) * 3 + a, np.arange(count) * 3 + b], axis=1) for a, b in ((0, 1), (1, 2), (2, 0))])
    third = np.concatenate([faces[:, 2], faces[:, 0], faces[:, 1]])
    forward = ends[:, 0] < ends[:, 1]
    slot[~forward] = slot[~forward][:, ::-1]  # the corner of each edge's lower vertex first
    key = np.sort(ends, axis=1)
    _, inverse, uses = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    order = np.argsort(inverse, kind='stable')
    starts = np.concatenate([[0], np.cumsum(uses)])
    pairs = [order[starts[k]:starts[k] + 2] for k in np.flatnonzero(uses == 2)]
    for k in np.flatnonzero(uses > 2):
        group = order[starts[k]:starts[k + 1]]
        a, b = vertices[key[group[0], 0]], vertices[key[group[0], 1]]
        axis = (b - a) / max(np.linalg.norm(b - a), 1e-12)
        u = np.cross(axis, [1.0, 0.0, 0.0] if abs(axis[0]) < 0.9 else [0.0, 1.0, 0.0])
        u /= np.linalg.norm(u)
        w = np.cross(axis, u)
        out = vertices[third[group]] - a
        group = group[np.argsort(np.arctan2(out @ w, out @ u))]
        best = []
        for start in (0, 1):
            ring = np.roll(group, -start)
            found = [ring[i:i + 2] for i in range(0, len(ring) - 1, 2) if forward[ring[i]] != forward[ring[i + 1]]]
            best = found if len(found) > len(best) else best
        pairs += best
    pairs = np.array(pairs, int).reshape(-1, 2)
    links = np.concatenate([np.stack([slot[pairs[:, 0], 0], slot[pairs[:, 1], 0]], axis=1),
                            np.stack([slot[pairs[:, 0], 1], slot[pairs[:, 1], 1]], axis=1)])
    graph = scipy.sparse.coo_matrix((np.ones(len(links)), (links[:, 0], links[:, 1])), shape=(3 * count, 3 * count))
    label = scipy.sparse.csgraph.connected_components(graph, directed=False)[1]
    corner_vertex = faces.ravel()
    new, first = np.unique(label, return_index=True)
    return vertices[corner_vertex[first]], np.searchsorted(new, label).reshape(-1, 3), corner_vertex[first]


def pieces(vertices, faces, least=LOOSE):
    """The faces of the pieces of a surface whose area is `least` or more: crumbs a pinch parted off go."""
    faces = np.asarray(faces, int)
    links = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]]])
    graph = scipy.sparse.coo_matrix((np.ones(len(links)), (links[:, 0], links[:, 1])), shape=(len(vertices), len(vertices)))
    label = scipy.sparse.csgraph.connected_components(graph, directed=False)[1][faces[:, 0]]
    corners = np.asarray(vertices, float)[faces]
    area = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1) / 2
    kept = np.bincount(label, weights=area)[label] >= least
    return faces[kept], int(len(np.unique(label[~kept])))


def seen(vertices, faces, views=SEEN_VIEWS, cell=SEEN_CELL, depth_limit=SEEN_DEPTH, rng=None):
    """Per face, whether it shows from any of `views` directions spread round the surface: its sampled points
    lie no deeper than `depth_limit` behind the nearest surface in their cell of a depth grid `cell` across."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    rng = np.random.default_rng(0) if rng is None else rng
    corners = vertices[faces]
    area = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1) / 2
    count = max(int(SEEN_DENSITY * area.sum() / cell ** 2), 1)
    owner = np.concatenate([np.arange(len(faces)), rng.choice(len(faces), count, p=area / area.sum())])
    s, t = rng.random(len(owner)), rng.random(len(owner))
    s[:len(faces)], t[:len(faces)] = 1 / 3, 1 / 3  # every face's own middle, however small
    over = s + t > 1
    s[over], t[over] = 1 - s[over], 1 - t[over]
    points = corners[owner, 0] + s[:, None] * (corners[owner, 1] - corners[owner, 0]) + t[:, None] * (corners[owner, 2] - corners[owner, 0])
    golden = np.pi * (3 - np.sqrt(5))
    shown = np.zeros(len(faces), bool)
    for k in range(views):
        z = 1 - 2 * (k + 0.5) / views
        d = np.array([np.sqrt(1 - z * z) * np.cos(golden * k), np.sqrt(1 - z * z) * np.sin(golden * k), z])
        u, w = seams.frame(d)
        grid = np.floor(np.stack([points @ u, points @ w], axis=1) / cell).astype(np.int64)
        grid -= grid.min(axis=0)
        depth = points @ d
        nearest = np.full(tuple(grid.max(axis=0) + 1), np.inf)
        np.minimum.at(nearest, (grid[:, 0], grid[:, 1]), depth)
        # the nearest over each cell and the eight round it: a cell no point of the near surface fell in
        # (one in seven, sampled this densely) let what lies behind it show
        nearest = scipy.ndimage.minimum_filter(nearest, size=3, mode='nearest')
        shown[owner[depth <= nearest[grid[:, 0], grid[:, 1]] + depth_limit]] = True
    return shown


def trimmed(vertices, faces):
    """(faces, record): the pieces of a surface apart from its largest that no view shows (`seen`) taken out.

    The street jacket's export, reduced, held 481 such pieces, 6,101 of its faces, most of them between its
    walls; what shows of them (a zip pull, a cuff's lining) stays."""
    faces = np.asarray(faces, int)
    links = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]]])
    graph = scipy.sparse.coo_matrix((np.ones(len(links)), (links[:, 0], links[:, 1])), shape=(len(vertices), len(vertices)))
    label = scipy.sparse.csgraph.connected_components(graph, directed=False)[1][faces[:, 0]]
    main = np.argmax(np.bincount(label))
    shows = np.zeros(label.max() + 1, bool)
    shows[label[seen(vertices, faces)]] = True
    kept = shows[label] | (label == main)
    return faces[kept], {'piecesApart': int(len(np.unique(label)) - 1), 'hiddenPieces': int(len(np.unique(label[~kept]))),
                         'hiddenFaces': int((~kept).sum())}


def sleeves(vertices, faces):
    """({side: {point, axis, cuff, armpit}}, middle): each sleeve's straight line through its sections' middles,
    `axis` pointing down the arm, `cuff` where the sleeve ends on that line and `armpit` the height of its
    highest section apart from the torso; `middle` lies across halfway between the cuffs.

    A sleeve is followed up from its cuff, section to section, while the next section has a curve near the last
    one's middle: a collar's or a shoulder's curve higher up, wholly to one side too, is no sleeve's (the street
    jacket's collar put its first line's middle 30 cm up the shoulder). A run of fewer than `LEAST` sections,
    a pocket's or a flap's below the cuff, is dropped and the search goes on above it."""
    vertices = np.asarray(vertices, float)
    floor, top = float(vertices[:, 2].min()), float(vertices[:, 2].max())
    height = top - floor
    levels = np.linspace(floor + 0.002 * height, top - 0.002 * height, LEVELS)
    rows = repose.slices(vertices, faces, levels)
    middle = float(np.median(vertices[:, 0]))
    found = {}
    for sign, side in ((-1, 'l'), (1, 'r')):
        points, boxes, last = [], [], None
        for z, row in zip(levels, rows):
            beside = [curve for curve in row if curve['perimeter'] > GIRTH * height
                      and (curve['lo'][0] - middle) * sign > 0 and (curve['hi'][0] - middle) * sign > 0]
            mine = beside
            if last is not None:
                mine = [curve for curve in beside if np.linalg.norm(curve['centre'] - last) < STEP * height]
                if not mine and len(points) >= LEAST:
                    break
                if not mine:
                    # too short a run for a sleeve: the 45-degree street jacket's front pocket, low on one side,
                    # ran two sections and ended the search before the sleeve above it began
                    points, boxes, last, mine = [], [], None, beside
            if mine:
                pick = max(mine, key=lambda curve: abs(curve['centre'][0] - middle)) if last is None else \
                    min(mine, key=lambda curve: np.linalg.norm(curve['centre'] - last))
                last = pick['centre']
                points.append([pick['centre'][0], pick['centre'][1], z])
                # the body's curves run across the middle; a sleeve's lining or a band round it lies in its box
                across = [curve['points'] for curve in row if curve['lo'][0] < middle < curve['hi'][0]]
                held = [curve['points'] for curve in row if ((curve['centre'] >= pick['lo']) & (curve['centre'] <= pick['hi'])).all()]
                boxes.append((z, np.concatenate(held), np.concatenate(across) if across else np.zeros((0, 2)), float(pick['centre'][0])))
        points = np.array(points).reshape(-1, 3)
        require(len(points) >= LEAST, f'No {"left" if sign < 0 else "right"} sleeve found apart from the torso')
        point, axis = repose.through(points, points[np.argmin(points[:, 2])], height)
        cuff = point + axis * float(((points - point) @ axis).max())
        found[side] = {'point': point, 'axis': axis, 'cuff': cuff, 'armpit': float(points[:, 2].max()), 'sections': len(points),
                       'rings': boxes}
    # the middle between the cuffs: the median of the vertices lay 3 cm aside on the street jacket, its detail uneven,
    # and tilted one arm 6 degrees more than the other
    return found, float((found['l']['cuff'][0] + found['r']['cuff'][0]) / 2)


def descendants(nodes, root):
    """The node `root` and every node under it."""
    below, grown = {root}, True
    while grown:
        more = {name for name, node in nodes.items() if node['parent'] in below} - below
        below |= more
        grown = bool(more)
    return below


def rest(nodes, bind, axes):
    """{node: 4x4}: the body's bind frames with each arm turned about its shoulder till the line from the
    shoulder to the wrist runs along `axes[side]`. Bone lengths stay the body's, and a straight arm stays straight."""
    frames = {name: np.asarray(matrix, float).copy() for name, matrix in bind.items()}
    for side, axis in axes.items():
        shoulder = frames[side + 'bicep_g'][:3, 3].copy()
        turn = repose.turn(seams.unit(frames[side + 'hand_g'][:3, 3] - shoulder), seams.unit(np.asarray(axis, float)))
        move = np.eye(4)
        move[:3, :3], move[:3, 3] = turn, shoulder - turn @ shoulder
        for name in descendants(nodes, side + 'bicep_g'):
            frames[name] = move @ frames[name]
    return frames


def moved_parts(parts, before, after):
    """The body's skin parts carried rigidly by their bones from frames `before` to `after`."""
    out = {}
    for name, (v, f) in parts.items():
        bone = seams.BONES[name]
        turn = np.asarray(after[bone], float) @ np.linalg.inv(np.asarray(before[bone], float))
        out[name] = (np.asarray(v, float) @ turn[:3, :3].T + turn[:3, 3], f)
    return out


def _tops(points, centre, outward):
    """Per 1 cm across from `SHOULDER_IN` inside the shoulder joint `centre` to `SHOULDER_OUT` outside it, the
    highest point within 6 cm of it front to back; nan where there is none. `outward` is -1 left, +1 right."""
    edges = np.arange(-SHOULDER_IN, SHOULDER_OUT + 1e-9, 0.01)
    across = (points[:, 0] - centre[0]) * outward
    near = np.abs(points[:, 1] - centre[1]) < 0.06
    bins = np.digitize(across, edges) - 1
    out = np.full(len(edges) - 1, -np.inf)
    keep = near & (bins >= 0) & (bins < len(out))
    np.maximum.at(out, bins[keep], points[keep, 2])
    return np.where(np.isfinite(out), out, np.nan)


def _sleeve_points(vertices, lines):
    """Per vertex, whether it lies in a sleeve: within its widest reach of a sleeve's line, below its armpit."""
    vertices = np.asarray(vertices, float)
    found = np.zeros(len(vertices), bool)
    for line in lines.values():
        relative = vertices - line['point']
        along = relative @ line['axis']
        off = np.linalg.norm(relative - along[:, None] * line['axis'], axis=1)
        reach = np.percentile(off[(vertices[:, 2] < line['armpit']) & (off < 0.15)], 95)
        found |= (vertices[:, 2] < line['armpit']) & (off <= reach)
    return found


def place(vertices, lines, middle, frames, parts, clearance=CLEARANCE):
    """(vertices, record): the jacket scaled about its middle so its torso holds the body's chest and pelvis
    `clearance` clear in `ENCLOSED` of the directions and heights round them, centred on the chest across and
    front to back, and set so its shoulder tops lie `SHOULDER_GAP` or more over the body's all along them.

    The first fit put the sleeves' lines through the body's shoulders and the shoulder tops on them: the street
    jacket came out at 0.98 of its generated size, the body's back and shoulders stood out through it, and the
    fit had to widen the torso 1.65 times, which rumpled its back."""
    vertices = np.asarray(vertices, float)
    sleeve = _sleeve_points(vertices, lines)
    torso_j = vertices[~sleeve] - [middle, 0.0, 0.0]
    skin = np.concatenate([parts[name][0] for name in ('chest', 'bicepl', 'bicepr')])
    shoulders = {side: frames[side + 'bicep_g'][:3, 3] for side in 'lr'}
    body = np.concatenate([parts['chest'][0], parts['pelvis'][0]])
    armpit = min(shoulders[side][2] for side in 'lr') - ARMPIT  # the chest below its armpits: above them the arms take the cloth
    level = (body[:, 2] > np.percentile(body[:, 2], 2)) & (body[:, 2] < armpit)
    middle_y = float((body[level, 1].min() + body[level, 1].max()) / 2)
    angle = lambda points: np.floor((np.arctan2(points[:, 1] - middle_y, points[:, 0]) + np.pi) / (2 * np.pi) * 24).astype(int) % 24
    radius = lambda points: np.hypot(points[:, 0], points[:, 1] - middle_y)
    body_tops = np.mean([_tops(skin, shoulders[side], -1 if side == 'l' else 1) for side in 'lr'], axis=0)
    def enclosed(placed):
        low, high = placed[:, 2].min(), min(placed[:, 2].max(), armpit)
        inside = body[(body[:, 2] > low) & (body[:, 2] < high)]
        ring_b, ring_j = np.floor(inside[:, 2] / 0.02).astype(int), np.floor(placed[:, 2] / 0.02).astype(int)
        base = min(ring_b.min(), ring_j.min())
        cells = (max(ring_b.max(), ring_j.max()) - base + 1, 24)
        need, total, count = np.zeros(cells), np.zeros(cells), np.zeros(cells)
        np.maximum.at(need, (ring_b - base, angle(inside)), radius(inside))
        np.add.at(total, (ring_j - base, angle(placed)), radius(placed))  # the walls' mean: a crease or a lining
        np.add.at(count, (ring_j - base, angle(placed)), 1)                # nearer the middle is no wall of it
        both = (need > 0) & (count > 0)
        return float(np.percentile((need[both] + clearance) / (total[both] / count[both]), 100 * ENCLOSED)) if both.any() else np.inf

    rows = []
    for scale in SCALES:
        whole = scale * (vertices - [middle, 0.0, 0.0])
        best = None
        for forward in FORWARD:  # front to back: the jacket's depth is no guide, its collar reaches back
            shift = np.array([0.0, middle_y - float((scale * torso_j[:, 1].min() + scale * torso_j[:, 1].max()) / 2) + forward, 0.0])
            gap = np.mean([_tops(whole + shift, shoulders[side], -1 if side == 'l' else 1) for side in 'lr'], axis=0) - body_tops
            if not np.isfinite(gap).any():
                continue
            # the middle of the gap from the neck's side to the joint: the shoulder the jacket hangs from. Every point
            # as far as 8 cm out held clear let the sleeve's slope over the arm set the height, and the jacket rode
            # 9 cm high at the joint and its collar 5 cm over the neck (user, 2026-11-27: "riding way too high")
            shift[2] = SHOULDER_GAP - float(np.nanmedian(gap))
            ratio = enclosed(scale * torso_j + shift)
            if best is None or ratio < best[2]:
                best = (scale, shift, ratio)
        if best is not None:
            rows.append(best)
            if best[2] <= 1.0:
                break
    require(rows, 'The jacket has no shoulder over the body at any scale')
    scale, shift, ratio = rows[-1]
    require(ratio <= 1.0, f'The jacket holds the body {ratio:.2f} times too tightly even at {scale:.2f} of its size')
    placed = scale * (vertices - [middle, 0.0, 0.0]) + shift
    return placed, {'scale': round(float(scale), 4), 'shift': np.round(shift, 4).tolist(), 'enclosed': round(ratio, 3),
                    'centreY': round(middle_y, 4)}


def regions(vertices, faces, lines=None):
    """Per vertex, which part of the jacket it is on: `SLEEVE['l']`, `SLEEVE['r']`, `LOW` (the body below the
    armpits) or `HIGH` (above them, where the shoulders blend). Below `CUT` under the lower armpit each sleeve is a
    tube apart from the body (`sleeves` finds it so): a vertex there is the sleeve's when, in the section nearest its
    height that `sleeves` found the sleeve in, it lies nearer the sleeve's curve than any other curve. Told by
    nearness to the bones, the pockets and the hem followed the forearms the hands hang beside: the shirt showed
    through them with the arms up and sitting. Nor does the surface's own connection tell them: on the street
    jacket both sleeves joined the body below the armpits, and a sleeve's box took in the body's side beside it."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    lines = sleeves(vertices, faces)[0] if lines is None else lines
    low = vertices[:, 2] < min(lines[side]['armpit'] for side in 'lr') - CUT
    out = np.where(low, LOW, HIGH)
    for side in 'lr':
        rings = lines[side]['rings']
        heights = np.array([ring[0] for ring in rings])
        nearest = np.argmin(np.abs(vertices[:, 2, None] - heights[None]), axis=1)
        sign = -1.0 if side == 'l' else 1.0
        for index, (_, sleeve, others, centre) in enumerate(rings):
            mine = np.flatnonzero(low & (nearest == index))
            if not len(mine):
                continue
            xy = vertices[mine, :2]
            to_sleeve = scipy.spatial.cKDTree(sleeve).query(xy)[0]
            to_others = scipy.spatial.cKDTree(others).query(xy)[0] if len(others) else np.full(len(mine), np.inf)
            # the sleeve's outer half is the sleeve's whatever lies near it: a body curve ran on through its lining
            out[mine[(to_sleeve < to_others) | ((xy[:, 0] - centre) * sign > 0)]] = SLEEVE[side]
    # a vertex below the armpits takes the part most of its neighbours there are on: a section's curve met a sleeve's
    # pocket or seam apart from the rest of its ring, and a sleeve vertex pinned to the torso tears it
    links = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    links = np.concatenate([links, links[:, ::-1]])
    links = links[low[links].all(axis=1)]
    for _ in range(MAJORITY):
        votes = np.zeros((len(vertices), 3))
        np.add.at(votes, (links[:, 0], out[links[:, 1]]), 1.0)
        votes[np.arange(len(vertices)), np.minimum(out, 2)] += 0.5
        out = np.where(low, votes.argmax(axis=1), out)
    require(len(np.unique(out)) == 4, 'The sleeves are not apart from the body below the armpits')
    return out


def parted_sleeves(vertices, faces, lines=None):
    """(vertices, faces): the sleeves cut from the body below the armpits (`regions`): a vertex there that faces of
    a sleeve and of the body share is doubled, the sleeve's faces taking the copy. A face is the part most of its
    corners are on, the body on a tie. The street jacket's sleeves were joined to its sides for 18 cm below the
    armpits: the body's weights faded through the join to the cuffs, and raised arms drew a sheet of jacket from
    the wrists to the waist (robe-f43, 2026-12-01)."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int).copy()
    region = regions(vertices, faces) if lines is None else regions(vertices, faces, lines)
    corners = region[faces]
    on_body = (corners == LOW).sum(axis=1)
    part = np.full(len(faces), HIGH)  # a face above the armpits joins both and keeps its vertices
    part[on_body > 0] = LOW
    for side in 'lr':
        on_sleeve = (corners == SLEEVE[side]).sum(axis=1)
        part[(on_sleeve > on_body) & (on_sleeve > 0)] = SLEEVE[side]
    body = np.zeros(len(vertices), bool)
    body[faces[part == LOW].ravel()] = True
    for side in 'lr':
        mine = part == SLEEVE[side]
        shared = np.unique(faces[mine].ravel())
        shared = shared[body[shared] & (region[shared] != HIGH)]
        copy = np.full(len(vertices), -1)
        copy[shared] = len(vertices) + np.arange(len(shared))
        vertices = np.concatenate([vertices, vertices[shared]])
        body = np.concatenate([body, np.zeros(len(shared), bool)])
        region = np.concatenate([region, region[shared]])
        rows = faces[mine]
        faces[mine] = np.where(copy[rows] >= 0, copy[rows], rows)
    return vertices, faces


CAPPED = True  # sleeves cut from the body all round the armhole, with a cap tucked under it (`capped_sleeves`), as the
# base game's coats make them: joined at the shoulder, the street jacket's shoulders stretched into shards with the arms
# raised whatever their blend (robe-f60 to f79); else parted below the armpits only (`parted_sleeves`)
CAP_SIDE = 0.01  # metres outboard of the torso's side at the armpit that the armhole seam stands, upright, from the shoulder
# down to the armpit (user, 2026-12-02: cut down the side of the body, not square to the sleeve, which left the shoulder's
# cap on the body; robe-f80)
CAP_TUCK, CAP_IN = 0.04, 0.01  # metres the cap runs on past the seam, in toward the body, and is drawn in toward the armhole's middle
CAP_BODY_IN = 0.05  # and the body's cap drawn in this far toward the armhole's middle
CAP_BODY_TUCK = 0.0  # metres the body's cap runs out past the seam: run out `CAP_TUCK` under the sleeve, it stood out
# from the torso's side as a disc with the arms raised (robe-f84); level with the seam, it is the torso's side
CAP_COLOUR_DROP = 0.03  # metres below the armhole's lowest point (along the sleeve for a sleeve's cap) that a cap's
# colour is read: from the generated jacket nearest its own place, the body's cap took the shoulder's accent panel (robe-f84)
CAP_FACES = 1200  # faces of each wall's budget kept for the caps and the faces cut along the seams
BRIDGED = True  # each sleeve joined to the body by a band of plain faces that stretches (`bridge`), not capped: rigid
# on the upper arm, a capped sleeve's armhole came 18 to 37 cm off the body's with the arms raised, talking or
# crouching, and its cap showed through as shards (robe-f86). The base game's coat sleeves stretch so: the top ring of
# pfh0_robe020's Arm_L carries torso weight
BRIDGE_WIDTH = 0.04  # metres outboard of the armhole seam that the sleeve starts; the generated surface between is
# left out and the band stands in its place
BRIDGE_PART = -2  # `sleeve_parts`'s part for a face between the seam and the sleeve's start


SLICE_SNAP = 0.004  # metres from a cut's plane within which a vertex is set onto it rather than a face cut beside it (`sliced`)


def sliced(vertices, faces, depth, zone, axis, snap=None):
    """(vertices, faces): the faces whose corners are all in `zone` (per vertex) and lie on both sides of the plane
    `depth` == 0 (per vertex, along the unit `axis`) cut along it, each into two or three, wound as they were; a
    vertex in `zone` within `snap` of the plane is first set onto it along `axis`, so no sliver is left beside it.
    A point made on an edge is made once for both its faces."""
    snap = SLICE_SNAP if snap is None else snap
    vertices, faces, depth = np.asarray(vertices, float).copy(), np.asarray(faces, int), np.asarray(depth, float).copy()
    zone = np.asarray(zone, bool)
    near = zone & (np.abs(depth) < snap)
    vertices[near] -= depth[near, None] * np.asarray(axis, float)
    depth[near] = 0.0
    sign = np.sign(depth).astype(int)
    crossing = zone[faces].all(axis=1) & (sign[faces].max(axis=1) > 0) & (sign[faces].min(axis=1) < 0)
    made, added = {}, []

    def on_edge(a, b):
        key = (min(a, b), max(a, b))
        if key not in made:
            share = depth[a] / (depth[a] - depth[b])
            made[key] = len(vertices) + len(added)
            added.append(vertices[a] + share * (vertices[b] - vertices[a]))
        return made[key]
    out = [faces[~crossing]]
    pieces = []
    for face in faces[crossing].tolist():
        signs = [sign[k] for k in face]
        if 0 in signs:
            # a corner on the plane, the other two either side: one cut, from it to the opposite edge
            turn = signs.index(0)
            z, a, b = face[turn:] + face[:turn]
            p = on_edge(a, b)
            pieces += [[z, a, p], [z, p, b]]
        else:
            # one corner alone on its side: cut across the two edges from it
            turn = next(k for k in range(3) if signs[k] != signs[(k + 1) % 3] and signs[k] != signs[(k + 2) % 3])
            lone, a, b = face[turn:] + face[:turn]
            p, q = on_edge(lone, a), on_edge(lone, b)
            pieces += [[lone, p, q], [p, a, b], [p, b, q]]
    if added:
        vertices = np.concatenate([vertices, np.array(added)])
    return vertices, np.concatenate(out + [np.array(pieces, int).reshape(-1, 3)])


def _capped(vertices, rim, way, inward=None, tuck=None):
    """(vertices, faces): a cap closing the opening `rim` (each edge a→b as its own face holds it): from each edge
    two faces b a a' and b a' b', their far edge `tuck` (`CAP_TUCK`) along the unit `way` and `inward` (`CAP_IN`) in toward the
    rim's middle, and from that far edge a face b' a' c to the middle c of it, so no hole is left (user, 2026-12-02:
    the caps whole, not bands)."""
    inward = CAP_IN if inward is None else inward
    tuck = CAP_TUCK if tuck is None else tuck
    rim = np.asarray(rim, int).reshape(-1, 2)
    ring = np.unique(rim.ravel())
    if not len(ring):
        return vertices, np.zeros((0, 3), int)
    relative = vertices[ring] - vertices[ring].mean(axis=0)
    out = relative - (relative @ way)[:, None] * way
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    tucked = np.full(len(vertices), -1)
    tucked[ring] = len(vertices) + np.arange(len(ring))
    far = vertices[ring] + way * tuck - out * inward
    middle = len(vertices) + len(ring)
    vertices = np.concatenate([vertices, far, far.mean(axis=0)[None]])
    a, b = rim[:, 0], rim[:, 1]
    return vertices, np.concatenate([np.stack([b, a, tucked[a]], axis=1), np.stack([b, tucked[a], tucked[b]], axis=1),
                                     np.stack([tucked[b], tucked[a], np.full(len(rim), middle)], axis=1)])


SIDE_SIGN = {'l': -1.0, 'r': 1.0}  # the way out across a side's armhole seam, along x
SEAM_BITS = {'l': 2, 'r': 4}  # `reduce`'s cut bits for each armhole seam (a rim's own is 1, `_rims`)


def capped_sleeves(vertices, faces, lines):
    """(vertices, faces, colour_from): the sleeves cut from the body all round their armholes (`sleeve_parts`), each
    piece with its armhole capped (`capped_parts`)."""
    vertices, faces, part = sleeve_parts(vertices, faces, lines)
    return capped_parts(vertices, faces, part)


def seam_bits(faces, part, count):
    """Per vertex, `SEAM_BITS` of each side whose armhole seam it lies on: on a face of that side's sleeve and on
    one of the body's (`reduce`'s `lines`, so the seam stays a line)."""
    faces, part = np.asarray(faces, int), np.asarray(part)
    bits = np.zeros(count, np.int64)
    body = np.zeros(count, bool)
    body[faces[part == -1].ravel()] = True
    for side in 'lr':
        sleeve = np.zeros(count, bool)
        sleeve[faces[part == SLEEVE[side]].ravel()] = True
        bits[sleeve & body] |= SEAM_BITS[side]
    return bits


def seam_planes(lines):
    """{side: (point, normal)}: each armhole seam's upright plane, `CAP_SIDE` outboard of the torso's side (how far
    the body's curves across the middle reach out, the median over the sections the sleeve was apart in: in the
    highest, at the armpit, the body's curve ran on round the sleeve), its normal out along x."""
    planes = {}
    for side, sign in SIDE_SIGN.items():
        reach = [float((sign * np.asarray(ring[2])[:, 0]).max()) for ring in lines[side]['rings'] if len(ring[2])]
        require(reach, f'No section of the body beside the {side} sleeve')
        normal = np.array([sign, 0.0, 0.0])
        planes[side] = (normal * (float(np.median(reach)) + CAP_SIDE), normal)
    return planes


def sleeve_parts(vertices, faces, lines, width=0.0):
    """(vertices, faces, part): the faces across each armhole's seam cut along it, and per face the piece it is on,
    `SLEEVE[side]` or -1 for the body; with a `width`, the sleeve starts that far outboard of the seam, cut along
    that plane too, and the faces between are `BRIDGE_PART` (`bridge` stands in for them). Below the armpits a sleeve is what `regions` parts; above them, what lies
    outboard of the upright plane `CAP_SIDE` outside the torso's side at the armpit (its section there, `sleeves`'s
    rings), joined to the sleeve; the faces across the plane are cut along it (`sliced`). A face is the sleeve's when
    two of its corners are. Cut on the shell before it is reduced, the seam is a line the reduction keeps (user,
    2026-12-02: cut before the reduction, not across the reduced shell's large faces)."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int).copy()
    region = regions(vertices, faces, lines)
    planes = seam_planes(lines)
    measured = lambda side: (vertices - planes[side][0]) @ planes[side][1]
    # the faces across the seam's plane cut along it, so the armhole runs straight, not round the faces; with a
    # `width`, across the plane where the sleeve starts too
    for side in 'lr':
        for offset in ((0.0, width) if width else (0.0,)):
            before = len(vertices)
            vertices, faces = sliced(vertices, faces, measured(side) - offset, region != LOW, planes[side][1])
            region = np.concatenate([region, np.full(len(vertices) - before, HIGH)])
    region = regions(vertices, faces, lines)
    links = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    behind = {}
    for side in 'lr':
        depth = measured(side)
        cap = (region == HIGH) & (depth > -SLICE_SNAP / 10)
        behind[side] = (region == HIGH) & (depth < -SLICE_SNAP / 10)
        mine = cap | (region == SLEEVE[side])
        # only the cap joined to its sleeve
        kept = links[mine[links].all(axis=1)]
        graph = scipy.sparse.coo_matrix((np.ones(len(kept)), (kept[:, 0], kept[:, 1])), shape=(len(vertices),) * 2)
        label = scipy.sparse.csgraph.connected_components(graph, directed=False)[1]
        joined = np.isin(label, np.unique(label[region == SLEEVE[side]]))
        region[cap & joined] = SLEEVE[side]
    corners = region[faces]
    part = np.full(len(faces), -1)
    for side in 'lr':
        # a face with a corner behind the seam's plane is the body's: its other two lie on the plane
        sleeve = ((corners == SLEEVE[side]).sum(axis=1) >= 2) & ~behind[side][faces].any(axis=1)
        part[sleeve] = SLEEVE[side]
        if width:
            part[sleeve & (measured(side) < width - SLICE_SNAP / 10)[faces].any(axis=1)] = BRIDGE_PART
    return vertices, faces, part


def _rim_loop(vertices, held, point, normal):
    """Of the closed runs of the edges one face of `held` alone has, as those faces hold them, the one with the most
    vertices on the plane through `point` square to `normal` (within `SLICE_SNAP`): a vertex list. An armhole runs
    along its seam's plane above the armpit and leaves it below, where `regions` parts the sleeve."""
    held = np.asarray(held, int)
    ends = np.concatenate([held[:, [0, 1]], held[:, [1, 2]], held[:, [2, 0]]])
    _, inverse, uses = np.unique(np.sort(ends, axis=1), axis=0, return_inverse=True, return_counts=True)
    after, forked = {}, set()
    for start, end in ends[uses[inverse.ravel()] == 1].tolist():
        if start in after:
            forked.add(start)
        after[start] = end
    on = np.abs((np.asarray(vertices, float) - point) @ normal) < SLICE_SNAP
    best, seen = [], set()
    for start in after:
        if start in seen or start in forked:
            continue
        loop, at = [], start
        while at in after and at not in seen and at not in forked:
            seen.add(at)
            loop.append(at)
            at = after[at]
        if at == start and on[loop].sum() > on[best].sum():
            best = loop
    require(on[best].sum() >= 3, 'No closed armhole rim along the seam plane')
    return np.array(best)


def lofted(vertices, inner, outer, axis):
    """Faces joining two closed loops round `axis`: `inner` as the faces beside it hold it, `outer` the other way
    round (as a band between them holds it), stepped round by their angles about `axis`, each face wound as the
    faces beside it are."""
    axis = seams.unit(np.asarray(axis, float))
    across = seams.unit(np.cross(axis, [0.0, 0.0, 1.0]) if abs(axis[2]) < 0.9 else np.cross(axis, [1.0, 0.0, 0.0]))
    upward = np.cross(axis, across)
    centre = vertices[inner].mean(axis=0)
    turn = lambda loop: np.arctan2((vertices[loop] - centre) @ upward, (vertices[loop] - centre) @ across)
    inner, outer = np.asarray(inner, int), np.asarray(outer, int)
    a = np.unwrap(turn(np.r_[inner, inner[:1]]))
    sign = 1.0 if a[-1] > a[0] else -1.0
    a = sign * a
    start = int(np.argmin(np.abs(np.angle(np.exp(1j * (sign * turn(outer) - a[0]))))))
    outer = np.roll(outer, -start)
    b = sign * np.unwrap(turn(np.r_[outer, outer[:1]]))
    require(b[-1] > b[0], 'The armhole rims run round opposite ways')
    b += a[0] - b[0] + np.angle(np.exp(1j * (b[0] - a[0])))
    n, m = len(inner), len(outer)
    out, i, j = [], 0, 0
    while i < n or j < m:
        if j == m or (i < n and a[i + 1] <= b[j + 1]):
            out.append((inner[(i + 1) % n], inner[i % n], outer[j % m]))
            i += 1
        else:
            out.append((outer[j % m], outer[(j + 1) % m], inner[i % n]))
            j += 1
    return np.array(out, int)


def bridge(vertices, faces, part, lines, width=None):
    """Faces joining each sleeve to the body: from the body's armhole rim on the seam's plane (`seam_planes`) to the
    sleeve's `width` (`BRIDGE_WIDTH`) outboard of it, as `sleeve_parts` left them with the faces between taken out.
    Each end keeps its own weights, so the band stretches as the arm moves, its faces plain where the generated
    surface's creases stretched into shards (robe-f60 to f79)."""
    width = BRIDGE_WIDTH if width is None else width
    vertices, faces, part = np.asarray(vertices, float), np.asarray(faces, int), np.asarray(part)
    out = []
    for side, (point, normal) in seam_planes(lines).items():
        inner = _rim_loop(vertices, faces[part == -1], point, normal)
        outer = _rim_loop(vertices, faces[part == SLEEVE[side]], point + width * normal, normal)
        out.append(lofted(vertices, inner, outer[::-1], normal))
    return np.concatenate(out)


def capped_parts(vertices, faces, part):
    """(vertices, faces, colour_from): each sleeve parted from the body along its seam (`part` per face, as
    `sleeve_parts` gives it), and both armholes capped. A vertex sleeve and body faces share is doubled, the sleeve's
    faces taking the copy, and from each edge of the cut the sleeve runs on `CAP_TUCK` in toward the body, `CAP_IN`
    in toward the armhole's middle, and the body `CAP_BODY_TUCK` out, `CAP_BODY_IN` in (`_capped`; user, 2026-12-02:
    the torso's armholes capped too, or they show the shirt). `colour_from` is per vertex the point its colour is
    read from: its own, but a cap's `CAP_COLOUR_DROP` below its armhole's lowest point, the fabric under the arm.
    Raised, the arm takes the sleeve and its cap from under the body's edge, no face stretched across the seam. The
    base game's coats (pfh0_robe020) are made so: each sleeve a skin of its own on the arm."""
    vertices, faces, part = np.asarray(vertices, float), np.asarray(faces, int).copy(), np.asarray(part).copy()
    capping = np.zeros(len(faces), bool)
    lids = []
    for side in 'lr':
        mine = part == SLEEVE[side]
        body = np.zeros(len(vertices), bool)
        body[faces[~mine].ravel()] = True
        shared = np.unique(faces[mine].ravel())
        shared = shared[body[shared]]
        copy = np.full(len(vertices), -1)
        copy[shared] = len(vertices) + np.arange(len(shared))
        vertices = np.concatenate([vertices, vertices[shared]])
        rows = faces[mine]
        # the cut: the edges a sleeve face and a body face held both, a→b as each side's face holds it
        sides = lambda held: np.concatenate([held[:, [0, 1]], held[:, [1, 2]], held[:, [2, 0]]])
        held_by = lambda edges, other: edges[np.array([tuple(edge) in other for edge in np.sort(edges, axis=1).tolist()], bool).reshape(-1)]
        sleeve_rim = copy[held_by(sides(rows), {tuple(edge) for edge in np.sort(sides(faces[~mine]), axis=1).tolist()})]
        body_rim = held_by(sides(faces[~mine]), {tuple(edge) for edge in np.sort(sides(rows), axis=1).tolist()})
        faces[mine] = np.where(copy[rows] >= 0, copy[rows], rows)
        # the caps: the sleeve's runs in under the body's edge, the body's out under the sleeve's, so neither armhole
        # opens onto the shirt when the arm moves
        normal = np.array([SIDE_SIGN[side], 0.0, 0.0])
        for rim, way, inward, tuck, owner in ((sleeve_rim, -1.0, CAP_IN, CAP_TUCK, SLEEVE[side]),
                                              (body_rim, 1.0, CAP_BODY_IN, CAP_BODY_TUCK, -1)):
            start = len(vertices)
            if len(rim):
                low = vertices[rim.ravel()[np.argmin(vertices[rim.ravel(), 2])]]
                lids.append((start, low + (np.array([0.0, 0.0, -CAP_COLOUR_DROP]) if owner == -1 else -way * CAP_COLOUR_DROP * normal)))
            vertices, more = _capped(vertices, rim, way * normal, inward, tuck)
            if len(rim):
                lids[-1] = (start, len(vertices), lids[-1][1])
            faces = np.concatenate([faces, more])
            part = np.concatenate([part, np.full(len(more), owner)])  # the next side's faces still line up
            capping = np.concatenate([capping, np.ones(len(more), bool)])
    # where the cut passed a vertex twice, its cap faces put a third face on an edge: they are left out
    while True:
        key = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
        unique, back, uses = np.unique(key, axis=0, return_inverse=True, return_counts=True)
        crowded = (uses[back.ravel()] > 2).reshape(3, -1).any(axis=0) & capping
        if not crowded.any():
            break
        faces, capping = faces[~crowded], capping[~crowded]
    used = np.zeros(len(vertices), bool)
    used[faces.ravel()] = True
    renumber = np.cumsum(used) - 1
    colour_from = vertices.copy()
    for start, end, point in lids:
        colour_from[start:end] = point
    return vertices[used], renumber[faces], colour_from[used]


def parted_weights(vertices, faces, bones, matrix):
    """`matrix` with each piece of the jacket on its own bones: a piece apart from the body that follows an arm more
    than anything else (a sleeve `capped_sleeves` cut off) wholly on that arm, all it followed besides that arm's upper
    arm and forearm moved onto the upper arm; on the rest, an arm's share moved onto that shoulder's helper, which turns
    half as far (`HELPERS`), or onto the torso without one, so the body's armhole edge rises half with the arm."""
    vertices, faces, matrix = np.asarray(vertices, float), np.asarray(faces, int), np.asarray(matrix, float).copy()
    links = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]]])
    graph = scipy.sparse.coo_matrix((np.ones(len(links)), (links[:, 0], links[:, 1])), shape=(len(vertices),) * 2)
    label = scipy.sparse.csgraph.connected_components(graph, directed=False)[1]
    for side in 'lr':
        arm = [bones.index(bone) for bone in (side + 'bicep_g', side + 'forearm_g') if bone in bones]
        if not arm:
            continue
        share = matrix[:, arm].sum(axis=1)
        means = np.bincount(label, share) / np.maximum(np.bincount(label), 1)
        sleeve = means[label] > 0.5
        others = np.ones(len(bones), bool)
        others[arm] = False
        moved = matrix[np.ix_(sleeve, others)].sum(axis=1)
        matrix[np.ix_(sleeve, np.flatnonzero(others))] = 0.0
        matrix[sleeve, arm[0]] += moved
        helper = 'srn_' + side + 'shoulder'
        to = bones.index(helper) if helper in bones else bones.index('torso_g')
        held = matrix[np.ix_(~sleeve, arm)].sum(axis=1)
        matrix[np.ix_(~sleeve, arm)] = 0.0
        matrix[~sleeve, to] += held
    return limited(matrix)


def allowed(vertices, faces, region):
    """({'l', 'r', 'trunk'}: per vertex, how far it may follow that arm's bones or the torso's): wholly on its own
    part (an arm on its sleeve and above the armpits, the torso on the body), fading to nothing `SEAM` over the
    surface past it. Parted at once, the street jacket's underarm, where a sleeve's surface runs on into the
    body's below the armpit, stretched 37 times with the arms raised."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    edges = np.unique(np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1), axis=0)
    length = np.linalg.norm(vertices[edges[:, 0]] - vertices[edges[:, 1]], axis=1)
    graph = scipy.sparse.coo_matrix((length, (edges[:, 0], edges[:, 1])), shape=(len(vertices), len(vertices))).tocsr()

    def fading(own):
        out = own.astype(float)
        if own.any() and not own.all():
            near = scipy.sparse.csgraph.dijkstra(graph, directed=False, indices=np.flatnonzero(own), limit=SEAM, min_only=True)
            out = np.where(own, 1.0, np.clip(1.0 - near / SEAM, 0.0, 1.0))
        return out
    region = np.asarray(region)
    return {'l': fading((region == SLEEVE['l']) | (region == HIGH)), 'r': fading((region == SLEEVE['r']) | (region == HIGH)),
            'trunk': fading((region == LOW) | (region == HIGH))}


def follow(vertices, faces, there, height, region):
    """Per bone of `repose.BONES` and vertex, how much the vertex follows it (`repose.repose`'s weights, here
    with the jacket already on the body), only the bones of `FOLLOWS`: a sleeve below the armpit its own arm's,
    the body below the armpits the torso's, above them the torso's and the arms' (`allowed`). The pelvis takes a
    share of the body below the waist growing to `HEM_PELVIS` at the hem: blended up to the chest by nearness, the
    jacket pinched in where a clip turns the torso against the hips (whirlwind turns it 119 degrees)."""
    names = [name for name, _, _ in repose.BONES]
    kinds = np.array([repose.kind(name) for name in names])
    sides = np.array([name[-1] if repose.kind(name) != name else '' for name in names])
    free = np.array([[kind in FOLLOWS and kind != 'pelvis'] * len(vertices) for kind in kinds])
    weight = repose.repose(vertices, faces, there, there, 1.0, height, free)[1]
    allowance = allowed(vertices, faces, region)
    trunk = np.isin(kinds, ('torso', 'neck'))
    weight[trunk] *= allowance['trunk']
    x_all = np.asarray(vertices, float)[:, 0]
    region = np.asarray(region)
    for side in 'lr':
        # off its sleeve, an arm moves the body only outboard of its shoulder joint (`ARM_IN`, fading over `ARM_FADE`):
        # the shoulder tops and the back, half on the upper arm, dipped into the shirt with the arms raised
        sign = -1.0 if side == 'l' else 1.0
        outboard = np.clip((sign * (x_all - there['shoulder' + side][0]) + ARM_IN) / ARM_FADE, 0.0, 1.0)
        # under the arm it moves the body all the same, `ARM_UNDER` below the joint wholly: held there, the underarm tore
        under = np.clip((there['shoulder' + side][2] - np.asarray(vertices, float)[:, 2]) / ARM_UNDER, 0.0, 1.0)
        outboard = outboard + (1.0 - outboard) * under
        outboard = np.where(region == SLEEVE[side], 1.0, outboard)
        weight[np.isin(kinds, ('upper', 'fore')) & (sides == side)] *= allowance[side] * outboard
    total = weight.sum(axis=0)
    lost = total < 1e-9
    # a vertex left following nothing (an arm's weight only, on the body far from its sleeve) follows the torso
    weight[names.index('torso'), lost] = 1.0
    weight /= np.maximum(weight.sum(axis=0), 1e-12)
    z = np.asarray(vertices, float)[:, 2]
    waist = float(there['waist'][2])
    hem = float(z[allowance['trunk'] > 0].min())
    y, x = np.asarray(vertices, float)[:, 1], np.asarray(vertices, float)[:, 0]
    front = np.clip((y - float(there['hips'][1]) + THIGH_BACK) / THIGH_FRONT, 0.0, 1.0)
    share = HEM_PELVIS * np.clip((waist - z) / max(waist - hem, 1e-6), 0.0, 1.0)
    # in front the pelvis takes the panels wholly by the hip joints (`PELVIS_FRONT`): there the torso's lean and the
    # thighs' lift crouching, blended, drew the panels in through the trousers
    hips = float(there['hips'][2])
    around = PELVIS_FRONT * front + PELVIS_BACK * (1.0 - front)
    share = np.maximum(share, around * np.clip((waist - z) / max(waist - hips, 1e-6), 0.0, 1.0)) * allowance['trunk']
    weight *= 1.0 - share
    weight[names.index('pelvis')] += share
    # the front panels below `THIGH_TOP` over the hips take a share of their side's thigh, growing to `THIGH_HEM` at
    # the hem, so they lift onto the lap sitting and crouching; the back stays off the thighs, which ballooned it
    top = hips + THIGH_TOP
    beside = np.clip((np.abs(x - float(there['hips'][0])) - THIGH_INNER) / THIGH_ACROSS, 0.0, 1.0)  # the opening's edges less
    share = THIGH_HEM * np.clip((top - z) / max(min(top - hem, THIGH_SPAN), 1e-6), 0.0, 1.0) ** THIGH_POWER * front * beside * allowance['trunk']
    weight *= 1.0 - share
    for side, mine in (('l', x < 0), ('r', x >= 0)):
        weight[names.index('thigh' + side)] += np.where(mine, share, 0.0)
    return weight


def pushed_out(vertices, parts, names, gap, faces=None, standoff=None, samples=PUSH_SAMPLES, rng=None):
    """(vertices, count): each vertex inside one of the closed parts `names` set `gap` outside it, past the nearest
    point of its surface: `repose.fit` widens round each bone by rings, and under the arms, between the torso's
    rings and the arm's, 197 vertices of the street jacket were still inside the shirt at rest. With `standoff` =
    {name: metres}, a vertex outside that part but nearer than that is set out to it too."""
    vertices = np.asarray(vertices, float).copy()
    rng = np.random.default_rng(0) if rng is None else rng
    count = 0
    for name in names:
        part_v, part_f = (np.asarray(item) for item in parts[name])
        within = inside(vertices, parts, [name])
        held = np.flatnonzero(within)
        keep = (standoff or {}).get(name, 0.0)
        surface_points = repose.surface(part_v.astype(float), part_f.astype(int), samples, rng)
        move = np.zeros_like(vertices)
        if len(held):
            _, nearest = scipy.spatial.cKDTree(surface_points).query(vertices[held])
            way = surface_points[nearest] - vertices[held]
            move[held] = way + way / np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9) * max(gap, keep)
        if keep > 0:
            distance, nearest = scipy.spatial.cKDTree(surface_points).query(vertices, distance_upper_bound=keep)
            close = np.flatnonzero(np.isfinite(distance) & ~within)
            way = vertices[close] - surface_points[nearest[close]]
            move[close] = way / np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9) * (keep - distance[close])[:, None]
            held = np.union1d(held, close)
        if not len(held):
            continue
        vertices += spread(move, faces)
        count += len(held)
    return vertices, count


def spread(move, faces):
    """`move` spread over the vertices round each moved one, fading, each keeping the larger move: one vertex pushed
    alone left a spike the clips stretched 91 times. Unspread without `faces`."""
    if faces is None:
        return move
    faces = np.asarray(faces, int)
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    edges = np.concatenate([edges, edges[:, ::-1]])
    degree = np.maximum(np.bincount(edges[:, 0], minlength=len(move)), 1)[:, None]
    own = move.copy()
    for _ in range(PUSH_SPREAD):
        around = np.stack([np.bincount(edges[:, 0], weights=move[edges[:, 1], axis], minlength=len(move))
                           for axis in range(3)], axis=1) / degree
        move = np.where((np.linalg.norm(around, axis=1) > np.linalg.norm(own, axis=1))[:, None], around, own)
    return move


ROUND_UNDER = ('pelvis', 'legl', 'legr')  # the outfit's parts a hem is set outside all round (`pushed_round`)
ROUND_ABOVE = 0.05  # metres above the hips' joint a jacket's vertices are set outside them from, posed
ROUND_CLIPS = ('pause1', 'pause2')  # standing only: sitting and crouching the thighs reach forward at the hem's
# height, and set out past them the front came back to rest pushed out and broke up the chest (robe-f27)
ROUND_STEP = (np.radians(1.0), 0.005)  # the outfit's outside is mapped round the hips per degree and per 5 mm of height
ROUND_SAMPLES = 6  # points along each edge of a face the map is drawn from (`round_outside`)


def surface_samples(parts, names, keep=None):
    """Points over the faces of the parts `names`, `ROUND_SAMPLES` along each edge; `keep(corners)` chooses faces."""
    steps = np.arange(ROUND_SAMPLES + 1) / ROUND_SAMPLES
    a, b = np.meshgrid(steps, steps, indexing='ij')
    inner = a + b <= 1.0 + 1e-9
    weights = np.stack([a[inner], b[inner], 1.0 - a[inner] - b[inner]], axis=1)
    points = []
    for name in names:
        if name not in parts:
            continue
        part_v, part_f = (np.asarray(item) for item in parts[name])
        corners = np.asarray(part_v, float)[np.asarray(part_f, int)]
        if keep is not None:
            corners = corners[keep(corners)]
        points.append(np.einsum('kc,fcd->fkd', weights, corners).reshape(-1, 3))
    return np.concatenate(points) if points else np.zeros((0, 3))


ALONG_STEP = 0.01  # metres a side of the cells a part's depth is mapped in (`pushed_along`)
ALONG_COVER = 0.04  # metres short of the jacket's own farthest reach a vertex is still its cover, seen along the
# push (`pushed_along`): farther, another layer of it lies over it. Leaning forward crouching, the upper back lies ahead
# of the seat, hidden by the lower back; pushed past the seat too, it was thrown up to half a metre (robe-f30, 2026-12-01)


ALONG_SPAN = 0.05  # metres round a vertex the parts' reach is taken over (`pushed_along`): about a jacket face's
# side. Each vertex cleared the seat where it stood, and the seat bulged up to 7 mm through the faces between them,
# which the client showed crouching (robe-f34, 2026-12-01)


ALONG_MOST = 0.04  # metres at most a vertex is set out along a push (`pushed_along`): seen from behind either side,
# the hem by the crouch's trailing leg was thrown out to it in spikes (robe-f38, 2026-12-01)


def _reach_map(points, way, across, up, low, shape, borrow=1):
    """The farthest `points` reach along `way` in each `ALONG_STEP` cell seen along it, each cell borrowing its
    neighbours' within `borrow` cells (sampled faces leave gaps); -inf where none."""
    from scipy.ndimage import maximum_filter
    cells = ((np.stack([points @ across, points @ up], axis=1) - low) / ALONG_STEP).astype(int) + 1
    reach = np.full(shape, -np.inf)
    np.maximum.at(reach, (cells[:, 0], cells[:, 1]), points @ way)
    return maximum_filter(reach, size=2 * borrow + 1, mode='constant', cval=-np.inf)


def pushed_along(vertices, parts, names, gap, direction, chosen, faces=None):
    """(vertices, count): each `chosen` vertex of the jacket's cover seen along `direction` (`ALONG_COVER`) not `gap`
    farther along it than the parts `names` reach there, set out along it to that. Crouching, the trousers' seat and
    the backs of the thighs came through the back of the jacket in the client (robe-f28, 2026-12-01): their meshes
    are open, so `inside` cannot tell; how far back they reach can."""
    vertices = np.asarray(vertices, float).copy()
    way = np.asarray(direction, float) / np.linalg.norm(direction)
    across = np.cross(way, [0.0, 0.0, 1.0] if abs(way[2]) < 0.9 else [1.0, 0.0, 0.0])
    across /= np.linalg.norm(across)
    up = np.cross(across, way)
    points = surface_samples(parts, names)
    chosen = np.asarray(chosen, bool)
    if not len(points) or not chosen.any():
        return vertices, 0
    if faces is not None and len(faces):
        # only faces that look out along it: the client draws a face from its front alone, and where the lining lay
        # behind the shell, the shell, taken for hidden, stayed in the seat and showed it (robe-f33, 2026-12-01)
        faces = np.asarray(faces, int)
        corners = vertices[faces]
        facing = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]) @ way > 0.0
        shown = np.zeros(len(vertices), bool)
        shown[faces[facing].ravel()] = True
        chosen = chosen & shown
        whole = facing & chosen[faces].all(axis=1)
        own = np.concatenate([surface_samples({'jacket': (vertices, faces[whole])}, ['jacket']), vertices[chosen]])
    else:
        own = vertices[chosen]
    seen = lambda p: np.stack([p @ across, p @ up], axis=1)
    every = np.concatenate([seen(points), seen(vertices)])
    low = every.min(axis=0) - ALONG_STEP
    shape = tuple(((every - low) / ALONG_STEP).astype(int).max(axis=0) + 3)
    reach = _reach_map(points, way, across, up, low, shape, max(1, round(ALONG_SPAN / ALONG_STEP)))
    cover = _reach_map(own, way, across, up, low, shape)
    at = ((seen(vertices) - low) / ALONG_STEP).astype(int) + 1
    there, outer = reach[at[:, 0], at[:, 1]], cover[at[:, 0], at[:, 1]]
    along = vertices @ way
    short = chosen & np.isfinite(there) & (along < there + gap) & (along > outer - ALONG_COVER)
    move = np.zeros_like(vertices)
    move[short] = np.outer(np.minimum(there[short] + gap - vertices[short] @ way, ALONG_MOST), way)
    return vertices + spread(move, faces), int(short.sum())


def round_outside(parts, names, centre):
    """(map, bottom): how far out from the upright line through `centre` the parts `names` reach, the largest
    radius per `ROUND_STEP` of angle round it and of height, from `bottom` up; 0 where they do not reach. The
    trousers' meshes are open, so `inside` cannot tell a jacket's hem in their cargo pockets; their reach round
    the hips can."""
    shift = np.array([centre[0], centre[1], 0.0])
    # a face across the back's seam of angles is left out
    whole = lambda corners: np.ptp(np.arctan2(corners[..., 1] - shift[1], corners[..., 0] - shift[0]), axis=1) < np.pi
    points = surface_samples(parts, names, whole) - shift
    if not len(points):
        return np.zeros((int(2 * np.pi / ROUND_STEP[0]) + 1, 1)), 0.0
    bottom = float(points[:, 2].min())
    span = np.arctan2(points[:, 1], points[:, 0]) + np.pi
    out = np.zeros((int(2 * np.pi / ROUND_STEP[0]) + 1, int((points[:, 2].max() - bottom) / ROUND_STEP[1]) + 1))
    np.maximum.at(out, ((span / ROUND_STEP[0]).astype(int), ((points[:, 2] - bottom) / ROUND_STEP[1]).astype(int)),
                  np.hypot(points[:, 0], points[:, 1]))
    return out, bottom


def pushed_round(vertices, parts, names, gap, centre, chosen, faces=None):
    """(vertices, count): each `chosen` vertex nearer the upright line through `centre` than the parts `names`
    reach round it there (`round_outside`) set out from that line to `gap` past them."""
    vertices = np.asarray(vertices, float).copy()
    reach, bottom = round_outside(parts, names, centre)
    away = vertices[:, :2] - np.asarray(centre, float)[:2]
    radius = np.linalg.norm(away, axis=1)
    turn = ((np.arctan2(away[:, 1], away[:, 0]) + np.pi) / ROUND_STEP[0]).astype(int).clip(0, reach.shape[0] - 1)
    level = ((vertices[:, 2] - bottom) / ROUND_STEP[1]).astype(int)
    there = np.zeros(len(vertices))
    within = (level >= 0) & (level < reach.shape[1])
    there[within] = reach[turn[within], level[within]]
    short = np.asarray(chosen, bool) & (there > 0) & (radius < there + gap)
    move = np.zeros_like(vertices)
    move[short, :2] = away[short] / np.maximum(radius[short], 1e-9)[:, None] * (there[short] + gap - radius[short])[:, None]
    return vertices + spread(move, faces), int(short.sum())


def fitted(vertices, faces, cuffs, frames, parts, clearance=CLEARANCE, lines=None):
    """(vertices, weight, there, record): the placed jacket with each sleeve stretched along its line to end
    `CUFF_PAST` beyond the body's wrist (`cuffs[side]`, where it ends as placed), then widened to stand `clearance` outside the body (`repose.fit`)."""
    vertices = np.asarray(vertices, float)
    there = repose.body_joints(frames, parts)
    height = float(max(np.asarray(v)[:, 2].max() for v, _ in parts.values()))
    region = regions(vertices, faces, lines)
    follow_ = lambda points: follow(points, faces, there, height, region)
    weight = follow_(vertices)
    names = [name for name, _, _ in repose.BONES]
    record, out = {}, vertices.copy()
    for side in 'lr':
        shoulder, wrist = there['shoulder' + side], there['wrist' + side]
        axis = seams.unit(wrist - shoulder)
        reach = float((np.asarray(cuffs[side], float) - shoulder) @ axis)
        stretch = (float(np.linalg.norm(wrist - shoulder)) + CUFF_PAST) / reach
        share = weight[names.index('upper' + side)] + weight[names.index('fore' + side)]
        along = np.clip((vertices - shoulder) @ axis, 0.0, None)
        out += (share * along * (stretch - 1.0))[:, None] * axis
        record[side] = round(float(stretch), 4)
    out, moved = centred_cuffs(out, faces, region, there, weight[[names.index('upper' + side) for side in 'lr']]
                               + weight[[names.index('fore' + side) for side in 'lr']])
    weight = follow_(out)
    widened, grown = repose.fit(out, weight, there, parts, clearance)
    widened, pushed = pushed_out(widened, parts, [name for name in UNDER if name in parts], clearance / 2, faces, STANDOFF)
    return widened, follow_(widened), there, {'sleeveStretch': record, 'cuffMoved': moved, 'widened': {k: list(v) for k, v in grown.items()}, 'pushedOut': pushed,
                                             'regions': {name: int((region == value).sum()) for name, value in
                                                         (('sleeveL', SLEEVE['l']), ('sleeveR', SLEEVE['r']), ('low', LOW), ('high', HIGH))}}


def cuff_rim(vertices, faces, mine, wrist, near=CUFF_NEAR):
    """The vertices of the open rim of the faces wholly on `mine` (per vertex) that comes nearest `wrist`, within
    `near` of it; None if there is none."""
    faces = np.asarray(faces, int)
    held = faces[np.asarray(mine, bool)[faces].all(axis=1)]
    if not len(held):
        return None
    ends = np.sort(np.concatenate([held[:, [0, 1]], held[:, [1, 2]], held[:, [2, 0]]]), axis=1)
    edges, uses = np.unique(ends, axis=0, return_counts=True)
    edges = edges[uses == 1]
    if not len(edges):
        return None
    graph = scipy.sparse.coo_matrix((np.ones(len(edges)), (edges[:, 0], edges[:, 1])), shape=(len(vertices),) * 2)
    label = scipy.sparse.csgraph.connected_components(graph, directed=False)[1]
    rim = np.unique(edges.ravel())
    apart = np.linalg.norm(np.asarray(vertices, float)[rim] - wrist, axis=1)
    if apart.min() > near:
        return None
    return rim[label[rim] == label[rim[apart.argmin()]]]


def centred_cuffs(vertices, faces, region, there, shares):
    """(vertices, {side: metres moved}): each sleeve moved so its cuff's middle (`cuff_rim`) lies on the body's arm
    line `CUFF_PAST` past the wrist, the move growing from none at the shoulder joint to whole at the cuff, by
    the vertex's share of the arm (`shares[k]` for side 'lr'[k]). Placed with the jacket and stretched along the
    arm, the street jacket's cuffs stood 3-4 cm outboard of the forearm and 5-7 cm past the wrist, and the hand
    came out of their inner edge (robe-f87; user, 2026-12-03: "The hands don't line up properly with the cuffs")."""
    vertices = np.asarray(vertices, float)
    out, moved = vertices.copy(), {}
    for k, side in enumerate('lr'):
        shoulder, wrist = np.asarray(there['shoulder' + side], float), np.asarray(there['wrist' + side], float)
        rim = cuff_rim(vertices, faces, np.asarray(region) == SLEEVE[side], wrist)
        if rim is None:
            continue
        axis = seams.unit(wrist - shoulder)
        span = float(np.linalg.norm(wrist - shoulder)) + CUFF_PAST
        move = wrist + CUFF_PAST * axis - vertices[rim].mean(axis=0)
        grows = np.clip((vertices - shoulder) @ axis / span, 0.0, 1.0)
        out += (np.asarray(shares[k], float) * grows)[:, None] * move
        moved[side] = round(float(np.linalg.norm(move)), 4)
    return out, moved


def plain_sleeves(tinted, uv, faces, sleeve, size, welded=None):
    """((shades, layers), texels moved): the tint texture with every texel of the sleeves (`sleeve`, per face; the
    pad round a chart goes with the face nearest it) on a channel of cloth or leather other than the sleeves'
    commonest moved onto that one, its shades moved by the difference of the two's medians there. The street
    jacket's bands round its upper sleeves stretched with the arm (user, 2026-12-03: "drop the colored armbands
    due to stretching and just have them be the same color as the sleeves"); the pocket flaps keep theirs.

    With `welded` (the faces on vertices shared across the layout's seams), so too each patch of faces `BAND_SHARE`
    or more on such a channel that meets the sleeves: the bands ran on past the armhole's seam onto the body's side, where
    the torso and the shoulders carry them (robe-f88)."""
    from . import export, texture
    shades, layers = (np.array(a) for a in tinted)
    owner, _ = texture.raster(uv, faces, size)
    require(owner.shape == layers.shape, 'The tint texture and the layout are one size')
    sleeve = np.asarray(sleeve, bool).copy()
    plain = [export.LAYERS[name] for name in export.LAYERS if name[:-1] in ('cloth', 'leather')]
    seen = (owner >= 0) & np.isin(layers, plain)
    found = np.bincount(layers[seen & sleeve[np.maximum(owner, 0)]].astype(int), minlength=max(plain) + 1)
    if not found.any():
        return (shades, layers), 0
    keep, count = int(found.argmax()), 0
    if welded is not None:
        tally = np.zeros((len(sleeve), max(plain) + 1), int)
        np.add.at(tally, (owner[seen], layers[seen].astype(int)), 1)
        other = (tally.sum(axis=1) - tally[:, keep]) >= BAND_SHARE * np.maximum(tally.sum(axis=1), 1)
        pick = sleeve | other
        a, b = shell._face_pairs(np.asarray(welded, int))
        both = pick[a] & pick[b]
        graph = scipy.sparse.coo_matrix((np.ones(both.sum()), (a[both], b[both])), shape=(len(sleeve),) * 2)
        label = scipy.sparse.csgraph.connected_components(graph, directed=False)[1]
        sleeve |= pick & np.isin(label, label[sleeve])
    _, (rows, cols) = scipy.ndimage.distance_transform_edt(owner < 0, return_indices=True)
    nearest = owner[rows, cols]
    mine = (nearest >= 0) & sleeve[np.maximum(nearest, 0)]
    for layer in plain:
        other = mine & (layers == layer)
        if layer == keep or not other.any():
            continue
        shift = float(np.median(shades[mine & (layers == keep)])) - float(np.median(shades[other]))
        shades[other] = np.clip(np.round(shades[other] + shift), 0, 255)
        layers[other] = keep
        count += int(other.sum())
    return (shades, layers), count


def narrowed(weight, vertices, there, sharp=SHARP):
    """`weight` with the blends round each shoulder and elbow narrowed on their outer side, as v10 narrowed them:
    full under the arm and inside the elbow, where the cloth folds, and `sharp` times narrower (a power) over the
    top, front and back of the shoulder and round the outside of the elbow, where a broad blend left the
    jacket's shoulder on the torso and the arm came out through it with the arms raised."""
    names = [name for name, _, _ in repose.BONES]
    weight = np.asarray(weight, float).copy()
    vertices = np.asarray(vertices, float)
    for side in 'lr':
        torso = [names.index('torso'), names.index('neck')]
        upper, fore = names.index('upper' + side), names.index('fore' + side)
        for joint, here, inner_way in (('shoulder', torso + [upper], None), ('elbow', [upper, fore], np.array([0.0, 1.0, 0.0]))):
            axis = seams.unit(there['wrist' + side] - there['shoulder' + side])
            # under the arm for the shoulder; inside the elbow, toward the front it folds to, for the elbow
            way = np.array([0.0, 0.0, -1.0]) if inner_way is None else inner_way
            way = seams.unit(way - (way @ axis) * axis)
            relative = vertices - there[joint + side]
            across = relative - (relative @ axis)[:, None] * axis
            inner = np.clip((across @ way) / np.maximum(np.linalg.norm(across, axis=1), 1e-9), 0.0, 1.0)
            power = 1.0 + (sharp - 1.0) * (1.0 - inner)
            mine = weight[here].sum(axis=0)
            rows = weight[here] / np.maximum(mine, 1e-12)
            top_two = np.sort(rows, axis=0)[-2]
            pick = (mine > 0.5) & (top_two > 0)  # the vertices this joint's bones hold, where two of them blend
            raised = rows[:, pick] ** power[pick]
            weight[np.ix_(here, np.flatnonzero(pick))] = raised / raised.sum(axis=0) * mine[pick]
    return weight


def weights(weight):
    """(bones, matrix): the body's bones a jacket's vertices follow and, per vertex, its share of each, at most
    `INFLUENCES` bones a vertex, rounded to `DECIMALS` and summing to one."""
    names = [bone_name(name) for name, _, _ in repose.BONES]
    bones = sorted(set(names), key=names.index)
    matrix = np.zeros((weight.shape[1], len(bones)))
    for row, name in zip(weight, names):
        matrix[:, bones.index(name)] += row
    order = np.argsort(-matrix, axis=1, kind='stable')
    matrix[np.arange(len(matrix))[:, None], order[:, INFLUENCES:]] = 0.0
    matrix /= matrix.sum(axis=1, keepdims=True)
    matrix = np.round(matrix, DECIMALS)
    top = order[:, 0]
    matrix[np.arange(len(matrix)), top] += 1.0 - matrix.sum(axis=1)
    used = matrix.max(axis=0) > 0
    return [bone for bone, kept in zip(bones, used) if kept], matrix[:, used]


def axis_angle(rotation):
    """The axis and angle (x y z angle) a model file gives a node's orientation in."""
    angle = float(np.arccos(np.clip((np.trace(rotation) - 1) / 2, -1.0, 1.0)))
    if angle < 1e-9:
        return np.array([0.0, 0.0, 0.0, 0.0])
    require(np.pi - angle > 1e-6, 'A half turn has no axis read this way')
    axis = np.array([rotation[2, 1] - rotation[1, 2], rotation[0, 2] - rotation[2, 0], rotation[1, 0] - rotation[0, 1]])
    return np.r_[axis / np.linalg.norm(axis), angle]


def skeleton(nodes, bones, root):
    """The nodes a skin on `bones` needs, in the body's order: those bones and every node above them up to `root`."""
    keep = set()
    for bone in bones:
        while bone is not None and bone != root and bone not in keep:
            keep.add(bone)
            bone = nodes[bone]['parent']
    return [name for name in nodes if name in keep]


def _number(value):
    text = f'{float(value):.6f}'.rstrip('0').rstrip('.')
    return '0' if text in ('-0', '') else text


SKIN_FACES = 21845  # faces a skin node holds at most: the game draws a mesh's faces by 16-bit indices, three a face
# (cleanmodels' triangle_limit); the 30,000-face jackets robe-f73 to f77 were one node over it


def skin_pieces(count, most=None):
    """[(start, end)]: `count` faces in order cut into the fewest runs of at most `most` faces, as even as can be:
    a shell and its lining (`shell.lined`), 15,000 faces each, one run apiece."""
    most = SKIN_FACES if most is None else most
    pieces = max(1, -(-count // most))
    edges = np.linspace(0, count, pieces + 1).round().astype(int)
    return list(zip(edges[:-1].tolist(), edges[1:].tolist()))


def model_text(name, supermodel, nodes, root, frames, vertices, faces, uvs, bones, matrix):
    """The skinned ASCII model of a robe: its root, its skeleton at the rest `frames` and its skin nodes, as many
    as `SKIN_FACES` asks (`skin_pieces`), each with the vertices its faces use; it is animated by its
    `supermodel` chain alone.

    `vertices` (welded) and `faces` are in body space, `uvs` one per face corner, `matrix` the weights per vertex
    on `bones`. The skin's texture is the model's own name, as a robe's tint texture must be."""
    vertices, faces, uvs = np.asarray(vertices, float), np.asarray(faces, int), np.asarray(uvs, float)
    require(len(name) <= 16 and name == name.lower(), 'A model name is a lowercase resref: ' + name)
    require(uvs.shape == (len(faces), 3, 2) and matrix.shape == (len(vertices), len(bones)), name + ': a uv per corner and a weight row per vertex')
    lines = ['#MAXMODEL ASCII', f'newmodel {name}', f'setsupermodel {name} {supermodel}', 'classification character',
             'setanimationscale 1', f'beginmodelgeom {name}', f'node dummy {name}', '  parent NULL', 'endnode']
    for bone in skeleton(nodes, bones, root):
        parent = nodes[bone]['parent']
        local = np.linalg.inv(frames[parent]) @ frames[bone]
        hidden = coat_name(bone) or helper_name(bone)
        lines += [f'node {"trimesh" if hidden else "dummy"} {nwn_name(bone)}',
                  f'  parent {name if parent == root else nwn_name(parent)}',
                  '  position ' + ' '.join(_number(x) for x in local[:3, 3]),
                  '  orientation ' + ' '.join(_number(x) for x in axis_angle(local[:3, :3]))]
        lines += (HIDDEN_MESH if hidden else []) + ['endnode']
    for number, (start, end) in enumerate(skin_pieces(len(faces))):
        used, local = np.unique(faces[start:end], return_inverse=True)
        mine, rows = local.reshape(-1, 3), matrix[used]
        require(len(used) < 65535, name + ': more vertices than a skin node holds')
        keys, index = np.unique(np.round(uvs[start:end].reshape(-1, 2), 6), axis=0, return_inverse=True)
        require(len(keys) < 65535, name + ': more texture points than a skin node holds')
        index = index.reshape(-1, 3)
        node = f'{name}g' if number == 0 else f'{name}g{number + 1}'
        lines += [f'node skin {node}', f'  parent {name}', '  ambient 1 1 1', '  diffuse 1 1 1', '  specular 0 0 0', '  shininess 1',
                  f'  bitmap {name}', '  render 1', '  shadow 1', '  beaming 0', '  rotatetexture 0', '  transparencyhint 0', '  tilefade 0',
                  f'  verts {len(used)}']
        lines += [f'    {x:.6f} {y:.6f} {z:.6f}' for x, y, z in vertices[used].tolist()]
        lines += [f'  tverts {len(keys)}'] + [f'    {u:.6f} {v:.6f} 0' for u, v in keys.tolist()]
        lines += [f'  faces {len(mine)}'] + [f'    {a} {b} {c} 1 {d} {e} {g} 0' for (a, b, c), (d, e, g) in zip(mine.tolist(), index.tolist())]
        lines += [f'  weights {len(used)}']
        for row in rows:
            order = np.argsort(-row, kind='stable')
            lines.append('    ' + '  '.join(f'{nwn_name(bones[k])} {row[k]:.{DECIMALS}f}' for k in order if row[k] > 0))
        lines.append('endnode')
    return '\n'.join(lines + [f'endmodelgeom {name}', f'donemodel {name}']) + '\n'


def gates(vertices, faces, bones, matrix, nodes, budget=BUDGET):
    """The automatic gates of a robe before the client: failures as text. No unbound vertex, at most `INFLUENCES`
    bones a vertex, weights summing to one, every bone in the body's skeleton, the triangle budget."""
    failures = []
    if len(faces) > budget['triangles']:
        failures.append(f'{len(faces)} triangles, over the budget of {budget["triangles"]}')
    counts = (matrix > 0).sum(axis=1)
    if (counts == 0).any():
        failures.append(f'{int((counts == 0).sum())} vertices follow no bone')
    if (counts > INFLUENCES).any():
        failures.append(f'{int((counts > INFLUENCES).sum())} vertices follow more than {INFLUENCES} bones')
    off = np.abs(matrix.sum(axis=1) - 1.0)
    if (off > 2e-3).any():
        failures.append(f'{int((off > 2e-3).sum())} vertices\' weights do not sum to one')
    failures += [f'{bone}: no bone of that name in the body' for bone in bones if bone not in nodes]
    if 'neck_g' in bones:
        failures.append('neck_g: a robe that moves the neck bone hides the neck part')
    used = np.unique(np.asarray(faces, int))
    if len(used) != len(vertices):
        failures.append(f'{len(vertices) - len(used)} vertices in no face')
    return failures


def model_failures(path, tool=None, run=None):
    """The warnings and errors the pinned model tool's `check` gives the written ASCII model at `path`, its
    supermodels read from its own folder: a mesh over the game's limits (30,000 faces in one skin node, robe-f73 to
    f77, which no gate of ours caught), edges three faces share, a skin's bones or weights the game cannot bind."""
    import json
    import subprocess
    from pathlib import Path
    from . import toolchain
    path = Path(path)
    tool = tool or toolchain.cleanmodels()
    run = run or (lambda command: subprocess.run(command, capture_output=True, text=True, timeout=600,
                                                 creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)))
    done = run([tool['path'], 'check', '--json', '--supermodel-dir', str(path.parent), str(path)])
    text = done.stdout
    try:
        found = json.JSONDecoder().raw_decode(text[text.index('{'):])[0]
    except ValueError:
        return [f'{path.name}: the model tool\'s check gave no report: {(done.stdout + done.stderr)[-300:]}']
    return [f'{entry["check"]} ({entry.get("node", "")}): {entry["message"].replace(path.as_posix(), path.name).replace(str(path), path.name)}'
            for entry in found.get('checks', []) if entry.get('severity') in ('warning', 'error')]


def deform(vertices, bones, matrix, rest_frames, posed_frames):
    """The skin's vertices with each bone moved from its rest frame to its posed one, blended by the weights."""
    vertices = np.asarray(vertices, float)
    out = np.zeros_like(vertices)
    for column, bone in enumerate(bones):
        move = np.asarray(posed_frames[bone], float) @ np.linalg.inv(np.asarray(rest_frames[bone], float))
        out += matrix[:, column, None] * (vertices @ move[:3, :3].T + move[:3, 3])
    return out


def robe_nodes(nodes, frames, root):
    """The body's nodes with each one's own transform set to its rest frame here: the robe's skeleton, as the
    client holds it, keyed only where a clip keys it."""
    out = {}
    for name, node in nodes.items():
        parent = node['parent']
        local = np.linalg.inv(frames[parent]) @ frames[name] if parent is not None else np.asarray(frames[name], float)
        w = np.sqrt(max(1.0 + np.trace(local[:3, :3]), 1e-12)) / 2
        r = local[:3, :3]
        quaternion = np.array([(r[2, 1] - r[1, 2]) / (4 * w), (r[0, 2] - r[2, 0]) / (4 * w), (r[1, 0] - r[0, 1]) / (4 * w), w])
        constant = lambda value: {'times': np.array([0.0]), 'values': np.array([value], float)}
        out[name] = {**node, 'controls': {8: constant(local[:3, 3]), 20: constant(quaternion)}}
    return out


def stretch(rest_vertices, posed_vertices, faces):
    """Per edge, its length posed over its length at rest."""
    faces = np.asarray(faces, int)
    edges = np.unique(np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1), axis=0)
    before = np.linalg.norm(rest_vertices[edges[:, 0]] - rest_vertices[edges[:, 1]], axis=1)
    after = np.linalg.norm(posed_vertices[edges[:, 0]] - posed_vertices[edges[:, 1]], axis=1)
    return after / np.maximum(before, 1e-9)


def inside(points, parts, names, chunk=measure.WINDING_CHUNK):
    """Per point, whether it lies inside any of the closed body parts `names`."""
    found = np.zeros(len(points), bool)
    for name in names:
        v, f = parts[name]
        lo, hi = np.asarray(v).min(axis=0) - 1e-3, np.asarray(v).max(axis=0) + 1e-3
        near = np.flatnonzero(((points >= lo) & (points <= hi)).all(axis=1) & ~found)
        if len(near):
            found[near] |= np.abs(measure.winding(points[near], np.asarray(v, float), np.asarray(f, int), chunk)) > 0.5
    return found


def _compact(vertices, faces):
    used = np.unique(faces)
    number = np.full(len(vertices), -1)
    number[used] = np.arange(len(used))
    return np.asarray(vertices, float)[used], number[faces]


def _rims(faces, count):
    """`reduce`'s `lines`: one bit on every vertex of an edge one face alone has."""
    edges = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
    unique, uses = np.unique(edges, axis=0, return_counts=True)
    lines = np.zeros(count, np.int64)
    lines[unique[uses == 1].ravel()] = 1
    return lines


def surface(path, budget=BUDGET['triangles'], say=lambda *_: None):
    """(vertices, faces, record): a generated jacket as generated (the bodies' axes, its own size) brought to
    `budget` triangles: crumbs off, its touching walls parted (`unpinched`), reduced along its rims, the
    pieces no view shows taken out (`trimmed`) and reduced again, the surface let move up to `LAST_SHIFT`; no edge left over `LONGEST`."""
    from . import reduce
    vertices, faces = repose.load(path)
    record = {'generated': int(len(faces))}
    faces, record['crumbs'] = pieces(vertices, faces)
    vertices, faces = _compact(vertices, faces)
    vertices, faces, _ = unpinched(vertices, faces)
    kept, faces, _ = reduce.reduce(vertices, faces, budget, None, _rims(faces, len(vertices)), longest=LONGEST)
    vertices, faces = _compact(vertices[kept], faces)
    record['reduced'] = int(len(faces))
    say('reduced', record)
    faces, record['trimmed'] = trimmed(vertices, faces)
    vertices, faces = _compact(vertices, faces)
    for _ in range(3):
        if len(faces) <= budget:
            break
        kept, faces, _ = reduce.reduce(vertices, faces, budget, None, _rims(faces, len(vertices)), shift=LAST_SHIFT, longest=LONGEST)
        vertices, faces = _compact(vertices[kept], faces)
    require(len(faces) <= budget, f'The jacket stops at {len(faces)} triangles, over its budget of {budget}')
    record['triangles'] = int(len(faces))
    return vertices, faces, record


WALLS_BUDGET = 20000  # triangles the jacket's two walls are reduced to for finding its sleeves (`sleeves`, `regions`):
# its shell alone has holes where seams pinched the walls, and its sections there are no closed curves


def shell_surface(path, walls, budget=BUDGET['triangles'] // 2, say=lambda *_: None):
    """(vertices, faces, part, record): the generated jacket's shell alone (`shell`), `budget` triangles at most, per
    face the piece it is on (`sleeve_parts`, cut before the reduction; all -1 unless `CAPPED`), its lining
    to be made from it (`shell.lined`). `walls` (vertices, faces) is the jacket's two walls reduced (`surface`), as
    generated: its sleeves and parts tell each face of the generated surface the way out from the body. Where the
    walls were pinched together at a seam (`unpinched`) the shell's two sides are joined again, unless that leaves
    an edge three faces have; a vertex the shell meets at two fans is parted; holes up to `shell.HOLE` round are
    closed. Kept apart, the street jacket's shell had 15,944 edges on rims; joined and closed, 10,220, its hems,
    front edges, collar and pocket flaps (2026-12-02)."""
    from . import reduce
    walls_v, walls_f = np.asarray(walls[0], float), np.asarray(walls[1], int)
    lines, middle = sleeves(walls_v, walls_f)
    part = regions(walls_v, walls_f, lines)
    vertices, faces = repose.load(path)
    record = {'generated': int(len(faces))}
    faces, _ = pieces(vertices, faces)
    vertices, faces = _compact(vertices, faces)
    vertices, faces, source = unpinched(vertices, faces)
    middles = vertices[faces].mean(axis=1)
    face_part = part[scipy.spatial.cKDTree(walls_v).query(middles)[1]]
    keep = shell.outer_wall(vertices, faces, shell.ways_out(middles, lines, middle, face_part, SLEEVE, HIGH))
    faces = faces[keep]
    record['shellFaces'] = int(keep.sum())
    faces = _zipped(faces, source)
    vertices, faces = _parted_forks(vertices, faces)
    vertices, faces, record['holesClosed'] = shell.filled(vertices, faces, spanned=shell.spanning(walls_v, walls_f))
    if CAPPED:
        vertices, faces, part = sleeve_parts(vertices, faces, lines, BRIDGE_WIDTH if BRIDGED else 0.0)
        if BRIDGED:
            vertices, faces = _compact(vertices, faces[part != BRIDGE_PART])
            part = part[part != BRIDGE_PART]
    else:
        part = np.full(len(faces), -1)
    seam = seam_bits(faces, part, len(vertices))

    def reduced(vertices, faces, part, seam, **given):
        kept, faces, which = reduce.reduce(vertices, faces, budget, None, _rims(faces, len(vertices)) | seam, longest=LONGEST, **given)
        used = np.unique(faces)
        vertices, faces = _compact(vertices[kept], faces)
        return vertices, faces, part[which], seam[kept][used]
    vertices, faces, part, seam = reduced(vertices, faces, part, seam)
    for _ in range(3):
        if len(faces) <= budget:
            break
        vertices, faces, part, seam = reduced(vertices, faces, part, seam, shift=LAST_SHIFT)
    require(len(faces) <= budget, f"The jacket's shell stops at {len(faces)} triangles, over its budget of {budget}")
    record['triangles'] = int(len(faces))
    say('shell', record)
    return vertices, faces, part, record


def _edge_uses(faces):
    edges = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
    return np.unique(edges, axis=0, return_counts=True)


def _zipped(faces, source):
    """`faces` with the vertices on their rims that are copies of one vertex (`source`) made one, except those
    whose joining leaves an edge more faces have than before or a face with no area."""
    faces = np.asarray(faces, int)
    unique, uses = _edge_uses(faces)
    rim = np.unique(unique[uses == 1].ravel())
    join = np.arange(int(faces.max()) + 1)
    first = {}
    for vertex in rim.tolist():
        join[vertex] = first.setdefault(int(source[vertex]), vertex)
    before = {tuple(edge) for edge in unique[uses > 2].tolist()}
    for _ in range(10):
        joined = join[faces]
        flat = (joined[:, 0] == joined[:, 1]) | (joined[:, 1] == joined[:, 2]) | (joined[:, 2] == joined[:, 0])
        unique_j, uses_j = _edge_uses(joined[~flat])
        bad = {vertex for edge in unique_j[uses_j > 2].tolist() if tuple(edge) not in before for vertex in edge}
        bad |= set(joined[flat].ravel().tolist())
        undo = np.flatnonzero((join != np.arange(len(join))) & (np.isin(join, list(bad)) | np.isin(np.arange(len(join)), list(bad))))
        if not len(undo):
            break
        join[undo] = undo
    joined = join[faces]
    return joined[~((joined[:, 0] == joined[:, 1]) | (joined[:, 1] == joined[:, 2]) | (joined[:, 2] == joined[:, 0]))]


def _parted_forks(vertices, faces):
    """(vertices, faces): each fan of faces round a vertex (faces joined across edges two of them have) given its
    own copy of it, unused vertices left out: a rim then runs once through each vertex on it (`shell.filled`)."""
    faces = np.asarray(faces, int)
    count = len(faces)
    ends = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    _, inverse, uses = np.unique(np.sort(ends, axis=1), axis=0, return_inverse=True, return_counts=True)
    inverse = inverse.ravel()
    order = np.argsort(inverse, kind='stable')
    starts = np.concatenate([[0], np.cumsum(uses)])
    pairs = np.array([order[starts[k]:starts[k] + 2] for k in np.flatnonzero(uses == 2)], int).reshape(-1, 2)
    face_a, face_b = pairs[:, 0] % count, pairs[:, 1] % count
    corner_a, corner_b = pairs[:, 0] // count, pairs[:, 1] // count

    def slot(face, corner, vertex):  # the slot of `vertex` among the corners of `face`, whose edge starts at `corner`
        return face * 3 + np.where(faces[face, corner] == vertex, corner, (corner + 1) % 3)
    links = []
    for end in (0, 1):
        vertex = ends[pairs[:, 0], end]
        links.append(np.stack([slot(face_a, corner_a, vertex), slot(face_b, corner_b, vertex)], axis=1))
    links = np.concatenate(links)
    graph = scipy.sparse.coo_matrix((np.ones(len(links)), (links[:, 0], links[:, 1])), shape=(3 * count,) * 2)
    label = scipy.sparse.csgraph.connected_components(graph, directed=False)[1]
    _, first, number = np.unique(label, return_index=True, return_inverse=True)
    return np.asarray(vertices, float)[faces.ravel()[first]], number.reshape(-1, 3)


def body_rig(body_pack, body):
    """(nodes, bind, parts): a body's nodes, their bind frames and its skin parts."""
    from pathlib import Path
    from tools.phenomorpher.phenomorpher.engine import anim_library, native_motion
    nodes = anim_library.load_model(None, (Path(body_pack) / (body + '.mdl')).read_bytes())['nodes']
    return nodes, native_motion.sample(nodes), measure.body(body_pack, body)[1]


def worn_under(body, bind, parts, outfit, tokens=UNDER):
    """The body's skin parts with those of `UNDER` the outfit `outfit` = (pack folder, number) has in their place,
    read as compiled models: what a jacket stands clear of. Its sleeves cover parts a robe hides (`HIDE`)."""
    from pathlib import Path
    from . import registry
    if outfit is None:
        return parts
    require(Path(outfit[0]).is_dir(), f'{outfit[0]} is no pack folder to fit over')
    out = dict(parts)
    for token in tokens:
        path = Path(outfit[0]) / (registry.model_name(body, token, outfit[1]) + '.mdl')
        if path.is_file():
            out[token] = measure.mesh(path.read_bytes(), path.stem, np.asarray(bind[seams.BONES[token]], float))
    return out


COAT_FLAPS = (('fl', -1.0, 'front'), ('fr', 1.0, 'front'), ('bl', -1.0, 'back'), ('br', 1.0, 'back'))  # the base game's
# coat helper bones under rootdummy (user, 2026-11-29: "special robe bones"; SWLOR's open coats ride them): each corner
# of the coat a chain of three joints from the waist down, played by the robe's own `<animations>_coat` supermodel
COAT_JOINTS = ('1', '1a', '2')
COAT_FACES = ('front', 'back')  # the faces of a jacket that ride the flaps (`thigh_rows` keys how): held on the pelvis,
# the sides and back stayed where the legs left them and the thighs came through them (robe-f17)
COAT_SIDE = 0.10  # metres over which a front flap and the back flap beside it share a vertex at the side: the front
# lifts with the thigh, the back only spreads with it
COAT_SPANS = (0.2056, 0.39)  # metres from the waist pivot to a flap's first knee and on to its second, SWLOR's coats on
# the Human (pmh0_robe009, pfh0_robe236), in proportion to the body's waist height
COAT_ACROSS = {'front': 1.5, 'back': 1.2}  # a flap's hinge out from the middle, times the hip joint's
COAT_DEPTH = {'front': 0.043, 'back': -0.104}  # metres in front of the waist pivot a flap hangs from
COAT_TOP, COAT_BAND = 0.05, 0.10  # metres over the waist pivot the flaps start to take the jacket, and over which wholly:
# the torso alone hung the panels into the thighs crouching, the pelvis and thighs folded them into the trousers
COAT_SEAM = 0.04  # metres over which neighbouring flaps share a vertex, at the middle of the back and at the sides
COAT_KNEE = 0.08  # and a flap's joints theirs
WAIST_HEIGHT = 1.2072  # the Human's waist pivot the spans were measured on


def coat_name(bone):
    return bone.lower().startswith('coat_')


def nwn_name(bone):
    """A bone's name as the base game spells it in its coat models (coat_FL1a); others as they are."""
    if not coat_name(bone) or bone.lower() == 'coat_root':
        return bone
    rest = bone[len('coat_'):]
    return 'coat_' + rest[:2].upper() + rest[2:]


HIDDEN_MESH = ['  render 0', '  shadow 0', '  bitmap NULL', '  verts 3', '    0 0 0', '    0.001 0 0', '    0 0.001 0',
               '  tverts 1', '    0 0 0', '  faces 1', '    0 1 2 1 0 0 0 0']  # a coat bone is a hidden triangle: the
# client plays a robe's own supermodel keys on its mesh nodes only; as dummies the flaps never moved (2026-11-30, client
# checks of robe-f13 against SWLOR's coat robe236, whose bones are such meshes)


HELPERS = {'srn_lshoulder': ('torso_g', 'lbicep_g'), 'srn_rshoulder': ('torso_g', 'rbicep_g')}  # {helper: (parent, arm)}:
# a hidden mesh at each shoulder joint, under the torso, that the overlays turn half as far as its upper arm turns
# (`overlay_clip`); the shoulder's blend of torso and upper arm rides it (`shoulder_weights`). Blended straight from
# torso to arm, the dropped shoulders stretched two to five times with the arms raised and the armbands on them broke
# up in the client (robe-f17, 2026-11-30); weighted onto the arm sooner they stretched more (robe-f18 to f20)


def helper_name(bone):
    return bone in HELPERS


def helper_nodes():
    """{helper: node}: the shoulder helpers' parents, as `robe_nodes` and `model_text` read a skeleton."""
    return {helper: {'parent': parent, 'controls': {}} for helper, (parent, _) in HELPERS.items()}


def rig_nodes():
    """The nodes a robe adds to the body's skeleton: the coat bones and the shoulder helpers."""
    return {**coat_nodes(), **helper_nodes()}


def helper_rest(frames):
    """{helper: 4x4}: each shoulder helper at its arm's joint, unturned from its parent, as the client binds it."""
    out = {}
    for helper, (parent, arm) in HELPERS.items():
        out[helper] = np.asarray(frames[parent], float).copy()
        out[helper][:3, 3] = np.asarray(frames[arm], float)[:3, 3]
    return out


def shoulder_weights(bones, matrix):
    """(bones, matrix): each vertex blending the torso and an upper arm carried onto that shoulder's helper, which
    turns halfway between them: a vertex half on each wholly on the helper, one a quarter on the arm half on the
    torso and half on the helper. The rest of a vertex's weights stay as they are."""
    bones, matrix = list(bones), np.asarray(matrix, float).copy()
    for helper, (parent, arm) in HELPERS.items():
        if parent not in bones or arm not in bones:
            continue
        t, b = bones.index(parent), bones.index(arm)
        both = (matrix[:, t] > 0) & (matrix[:, b] > 0)
        if not both.any():
            continue
        bones.append(helper)
        matrix = np.hstack([matrix, np.zeros((len(matrix), 1))])
        whole = matrix[both, t] + matrix[both, b]
        share = matrix[both, b] / whole
        matrix[both, t] = whole * np.clip(1.0 - 2.0 * share, 0.0, 1.0)
        matrix[both, b] = whole * np.clip(2.0 * share - 1.0, 0.0, 1.0)
        matrix[both, -1] = whole * (1.0 - np.abs(2.0 * share - 1.0))
    used = matrix.max(axis=0) > 0
    return [bone for bone, kept in zip(bones, used) if kept], matrix[:, used]


SMOOTH_REACH = 0.30  # metres about each shoulder joint whose weights `smooth_shoulders` evens over the surface
SMOOTH_STEPS = 200  # (40 before the sleeves were parted: at 200 the faces turned over raising the arms fell a fifth, robe-f60)
# and how many times, each half toward the neighbours' mean: the street jacket's upper sleeve went
# from all torso to all arm between neighbours and broke into shards as the arm moved; smoothed, the stretched
# faces halved or better reaching forward, talking and slashing, with no change standing (robe-f25, 2026-12-01)
SMOOTH_BONES = ('torso_g', 'neck_g', 'lbicep_g', 'rbicep_g', 'lforearm_g', 'rforearm_g', *HELPERS)


def smooth_shoulders(vertices, faces, bones, matrix, frames):
    """`matrix` with the weights of `SMOOTH_BONES` evened over the surface near each shoulder (`SMOOTH_REACH`,
    `SMOOTH_STEPS`), each vertex keeping its share of those bones; the rest stay as they are."""
    from scipy import sparse
    vertices, faces, matrix = np.asarray(vertices, float), np.asarray(faces, int), np.asarray(matrix, float).copy()
    columns = [i for i, bone in enumerate(bones) if bone in SMOOTH_BONES]
    near = np.zeros(len(vertices), bool)
    for side in 'lr':
        if side + 'bicep_g' in frames:
            near |= np.linalg.norm(vertices - np.asarray(frames[side + 'bicep_g'], float)[:3, 3], axis=1) < SMOOTH_REACH
    if not columns or not near.any():
        return matrix
    rows = np.concatenate([faces[:, 0], faces[:, 1], faces[:, 2], faces[:, 1], faces[:, 2], faces[:, 0]])
    cols = np.concatenate([faces[:, 1], faces[:, 2], faces[:, 0], faces[:, 0], faces[:, 1], faces[:, 2]])
    linked = sparse.coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(vertices),) * 2).tocsr()
    linked.data[:] = 1.0
    mean = sparse.diags(1.0 / np.maximum(np.asarray(linked.sum(axis=1)).ravel(), 1.0)) @ linked
    held = matrix[:, columns].sum(axis=1)
    part = matrix[:, columns]
    for _ in range(SMOOTH_STEPS):
        part[near] = 0.5 * part[near] + 0.5 * (mean @ part)[near]
    matrix[:, columns] = part * (held / np.maximum(part.sum(axis=1), 1e-12))[:, None]
    # spread, a vertex may follow more bones than the client takes
    return limited(matrix)


def limited(matrix):
    """`matrix` with each vertex following its strongest `INFLUENCES` bones only, rounded as `weights` rounds."""
    matrix = np.asarray(matrix, float).copy()
    order = np.argsort(-matrix, axis=1, kind='stable')
    matrix[np.arange(len(matrix))[:, None], order[:, INFLUENCES:]] = 0.0
    matrix = np.round(matrix / matrix.sum(axis=1, keepdims=True), DECIMALS)
    matrix[np.arange(len(matrix)), order[:, 0]] += 1.0 - matrix.sum(axis=1)
    return matrix


SLEEVE_FROM, SLEEVE_FADE = 0.02, 0.06  # metres along the arm past the shoulder joint where a sleeve starts following
# the upper arm alone, and over how far it comes to (`sleeve_follows`)
SLEEVE_RADIUS, SLEEVE_EDGE = 0.12, 0.03  # metres from the arm's line within which it does, fading out over the edge
TRUNK_BONES = ('torso_g', 'neck_g', *HELPERS)


def sleeve_follows(vertices, bones, matrix, frames):
    """`matrix` with each sleeve, past its shoulder seam, following its upper arm alone: the torso's, neck's and
    shoulder helper's weights of a vertex `SLEEVE_FROM` along the arm past its joint and within `SLEEVE_RADIUS` of its
    line moved onto the upper arm, fading in over `SLEEVE_FADE` along and `SLEEVE_EDGE` across, and nothing moved
    inboard of the joint. Smoothed over the shoulders (`smooth_shoulders`), the torso held half the 45-degree street
    jacket's upper sleeve: raised, the sleeve stayed down and the shirt's arm came out through its top (robe-f74)."""
    vertices, matrix = np.asarray(vertices, float), np.asarray(matrix, float).copy()
    trunk = [i for i, bone in enumerate(bones) if bone in TRUNK_BONES]
    for side, sign in (('l', -1.0), ('r', 1.0)):
        if side + 'bicep_g' not in bones or side + 'forearm_g' not in frames:
            continue
        joint = np.asarray(frames[side + 'bicep_g'], float)[:3, 3]
        axis = seams.unit(np.asarray(frames[side + 'forearm_g'], float)[:3, 3] - joint)
        relative = vertices - joint
        along = relative @ axis
        radial = np.linalg.norm(relative - along[:, None] * axis, axis=1)
        share = (np.clip((along - SLEEVE_FROM) / SLEEVE_FADE, 0.0, 1.0)
                 * np.clip((SLEEVE_RADIUS + SLEEVE_EDGE - radial) / SLEEVE_EDGE, 0.0, 1.0)
                 * (sign * relative[:, 0] > 0))
        moved = matrix[:, trunk] * share[:, None]
        matrix[:, trunk] -= moved
        matrix[:, bones.index(side + 'bicep_g')] += moved.sum(axis=1)
    return limited(matrix)

ARM_REST = 19.0  # degrees every jacket's upper arms rest turned out from the body's, about the body's forward axis
# (`arm_rest`): the street jacket's sleeves hung 24 to 25 degrees from upright, the body's arms 5 or 6. One rest for
# all lets the overlays key the shoulder helpers alike for every jacket (`helper_rows`); a jacket is set into it by
# its own weights (`to_arm_rest`)


def arm_turn(side):
    """The upper arm's turn from the body's rest into `ARM_REST`, out from the body: about +y on the left, -y on
    the right."""
    from scipy.spatial.transform import Rotation
    return Rotation.from_euler('y', ARM_REST if side == 'l' else -ARM_REST, degrees=True)


def arm_rest(nodes, bind):
    """{node: 4x4}: the body's bind frames with each upper arm and the bones below it turned `arm_turn` about the
    shoulder joint: the rest every jacket's sleeves are bound in."""
    frames = {name: np.asarray(matrix, float).copy() for name, matrix in bind.items()}
    for side in 'lr':
        shoulder = frames[side + 'bicep_g'][:3, 3].copy()
        turn = arm_turn(side).as_matrix()
        move = np.eye(4)
        move[:3, :3], move[:3, 3] = turn, shoulder - turn @ shoulder
        for name in descendants(nodes, side + 'bicep_g'):
            frames[name] = move @ frames[name]
    return frames


def to_arm_rest(vertices, bones, matrix, frames, standard):
    """(vertices, frames): the rigged jacket set from its own rest `frames` into the `standard` arm rest by its
    own weights, each shoulder helper turning half its arm's way (`HELPERS`), and its rest frames then those."""
    from scipy.spatial.transform import Rotation
    posed = {**frames, **{name: standard[name] for name in frames if name in standard}}
    for helper, (_, arm) in HELPERS.items():
        if helper in frames:
            move = np.asarray(standard[arm], float) @ np.linalg.inv(np.asarray(frames[arm], float))
            line = seams.unit(np.asarray(frames[arm[0] + 'forearm_g'], float)[:3, 3] - np.asarray(frames[arm], float)[:3, 3])
            half = Rotation.from_rotvec(swing(Rotation.from_matrix(move[:3, :3]), line).as_rotvec() / 2.0).as_matrix()
            pivot = np.asarray(frames[helper], float)[:3, 3]
            step = np.eye(4)
            step[:3, :3], step[:3, 3] = half, pivot - half @ pivot
            posed[helper] = step @ np.asarray(frames[helper], float)
    out = deform(vertices, bones, matrix, frames, posed)
    rest_frames = {**posed, **{helper: frame for helper, frame in helper_rest(posed).items() if helper in frames}}
    return out, rest_frames


def helper_rows(clip):
    """{helper: row}: each shoulder helper keyed half its arm's turn away from `ARM_REST`, constant where `clip`
    does not key the arm (the arm then rests as the body does, not as the jacket does). Every body's upper arms rest
    unturned and every jacket's in `ARM_REST`, so the keys are the same for every jacket on every body."""
    from scipy.spatial.transform import Rotation
    out = {}
    for helper, (_, arm) in HELPERS.items():
        controls = clip['nodes'].get(arm, {}).get('controls', {})
        side = arm[0]
        if 20 in controls:
            times, turns = controls[20]['times'], Rotation.from_quat(np.asarray(controls[20]['values'], float))
        else:
            times, turns = np.array([0.0]), Rotation.identity(1)
        half = Rotation.from_rotvec(swing(turns * arm_turn(side).inv(), arm_turn(side).apply([0.0, 0.0, -1.0])).as_rotvec() / 2.0)
        out[helper] = {'controls': {20: {'times': np.asarray(times, float), 'values': half.as_quat()}}}
    return out


def swing(turns, axis):
    """`turns` without their twist about `axis` (a unit vector, the arm resting): the swing alone, which takes
    the arm's line where the turn takes it. A helper turned half the twist too wrung the shoulder round, and the
    inside of the sleeve showed with the arms raised talking (robe-f22)."""
    from scipy.spatial.transform import Rotation
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    moved = np.atleast_2d(turns.apply(axis))
    cross = np.cross(np.broadcast_to(axis, moved.shape), moved)
    sine = np.linalg.norm(cross, axis=1, keepdims=True)
    angle = np.arctan2(sine[:, 0], moved @ axis)
    vectors = np.where(sine > 1e-12, cross / np.maximum(sine, 1e-12), 0.0) * angle[:, None]
    return Rotation.from_rotvec(vectors[0] if turns.single else vectors)


def coat_model(chain, folders):
    """The base game's coat animations for the body with the animation `chain`: `<model>_coat` of the first model
    in it that has one (a_ba_coat, a_fa_coat, a_ba2_coat, a_da_coat, ...), read from `folders`."""
    from pathlib import Path
    for model in chain[1:]:
        if any((Path(folder) / (model + '_coat.mdl')).is_file() for folder in folders):
            return model + '_coat'
    raise ValueError(f'No coat animations for the chain {chain} in {list(map(str, folders))}: '
                     'extract the base game\'s *_coat models into an animation folder')


def coat_rest(frames, idle):
    """{coat bone: 4x4}: the coat skeleton's rest frames on a body's rest `frames`, each joint turned as `idle`
    = {bone: xyzw quaternion} keys it, so that standing the flaps keep the jacket's shape."""
    from scipy.spatial.transform import Rotation
    root = np.asarray(frames['rootdummy'], float)
    scale = root[2, 3] / WAIST_HEIGHT
    hip = abs(float(np.asarray(frames['lthigh_g'])[0, 3] - root[0, 3]))

    def local(bone, offset):
        out = np.eye(4)
        out[:3, 3] = offset
        if bone in idle:
            out[:3, :3] = Rotation.from_quat(np.asarray(idle[bone], float)).as_matrix()
        return out
    out = {'coat_root': root @ local('coat_root', (0.0, 0.0, 0.0))}
    for flap, side, face in COAT_FLAPS:
        parent = 'coat_root'
        for joint, offset in zip(COAT_JOINTS, ((side * hip * COAT_ACROSS[face], COAT_DEPTH[face] * scale, 0.0),
                                               (0.0, 0.0, -COAT_SPANS[0] * scale), (0.0, 0.0, -COAT_SPANS[1] * scale))):
            bone = f'coat_{flap}{joint}'
            out[bone] = out[parent] @ local(bone, offset)
            parent = bone
    return out


def coat_nodes():
    """{coat bone: node}: the coat skeleton's parents, as `robe_nodes` and `model_text` read a skeleton."""
    out = {'coat_root': {'parent': 'rootdummy', 'controls': {}}}
    for flap, _, _ in COAT_FLAPS:
        parent = 'coat_root'
        for joint in COAT_JOINTS:
            out[f'coat_{flap}{joint}'] = {'parent': parent, 'controls': {}}
            parent = f'coat_{flap}{joint}'
    return out


def coat_weights(vertices, bones, matrix, frames):
    """(bones, matrix): the jacket below the waist taken from the torso, pelvis and legs onto the coat flaps, from
    `COAT_TOP` over the waist pivot, wholly `COAT_BAND` lower; each vertex to its corner's flap (left or right of
    the middle, in front or behind the waist pivot, sharing over `COAT_SEAM`) and along it to the joint above it
    (sharing over `COAT_KNEE`). Sleeves keep their arms."""
    vertices, matrix = np.asarray(vertices, float), np.asarray(matrix, float)
    legs = [i for i, bone in enumerate(bones) if bone in ('lthigh_g', 'rthigh_g', 'lshin_g', 'rshin_g')]
    if legs and 'pelvis_g' not in bones:
        bones, matrix = list(bones) + ['pelvis_g'], np.hstack([matrix, np.zeros((len(matrix), 1))])
    kept = matrix.copy()
    if legs:  # the faces not on the flaps hang from the pelvis: a leg stepping out (the female's pause2) tore the
        # sides, half on the thigh, from the front panels on their flap (2026-11-30)
        kept[:, list(bones).index('pelvis_g')] += kept[:, legs].sum(axis=1)
        kept[:, legs] = 0.0
    lower = [i for i, bone in enumerate(bones) if bone in ('pelvis_g', 'lthigh_g', 'rthigh_g', 'lshin_g', 'rshin_g')]
    arm = matrix[:, [i for i, bone in enumerate(bones) if 'bicep' in bone or 'forearm' in bone]].sum(axis=1)
    names = list(bones) + [bone for bone in frames if coat_name(bone) and bone != 'coat_root' and bone not in bones]
    out = np.zeros((len(vertices), len(names)))
    out[:, :len(bones)] = matrix
    torso = names.index('torso_g') if 'torso_g' in names else None
    if lower:
        if torso is None:
            names.append('torso_g'); out = np.hstack([out, np.zeros((len(out), 1))]); torso = len(names) - 1
        out[:, torso] += out[:, lower].sum(axis=1)
        out[:, lower] = 0.0
    root = np.asarray(frames['rootdummy'], float)[:3, 3]
    x, y, z = vertices[:, 0] - root[0], vertices[:, 1] - root[1], vertices[:, 2]
    share = np.clip((root[2] + COAT_TOP - z) / COAT_BAND, 0.0, 1.0) * (1.0 - arm)
    left = np.clip(0.5 - x / COAT_SEAM, 0.0, 1.0)
    front = np.clip(0.5 + y / COAT_SIDE, 0.0, 1.0)
    coat = np.zeros_like(out)
    for flap, side, face in COAT_FLAPS:
        if face not in COAT_FACES:
            continue
        corner = (left if side < 0 else 1.0 - left) * (front if face == 'front' else 1.0 - front)
        knees = [float(np.asarray(frames[f'coat_{flap}{joint}'])[2, 3]) for joint in COAT_JOINTS[1:]]
        first = np.clip((z - knees[0]) / COAT_KNEE + 0.5, 0.0, 1.0)
        second = np.clip((z - knees[1]) / COAT_KNEE + 0.5, 0.0, 1.0)
        for joint, part in zip(COAT_JOINTS, (first, (1.0 - first) * second, (1.0 - first) * (1.0 - second))):
            coat[:, names.index(f'coat_{flap}{joint}')] += corner * part
    # above the flaps the front hangs from the torso, the back from the pelvis (on the torso, the Human female's seat
    # showed through it standing); a face not on the flaps keeps that wholly
    riding = np.zeros(len(vertices))
    for face in COAT_FACES:
        riding += front if face == 'front' else 1.0 - front
    kept = np.hstack([kept, np.zeros((len(kept), len(names) - len(bones)))])
    out = out * front[:, None] + kept * (1.0 - front)[:, None]
    out = out * (1.0 - share * riding)[:, None] + coat * share[:, None]  # the flaps' weights sum to `riding`
    order = np.argsort(-out, axis=1, kind='stable')
    out[np.arange(len(out))[:, None], order[:, INFLUENCES:]] = 0.0
    out /= out.sum(axis=1, keepdims=True)
    out = np.round(out, DECIMALS)
    out[np.arange(len(out)), order[:, 0]] += 1.0 - out.sum(axis=1)
    used = out.max(axis=0) > 0
    return [bone for bone, kept in zip(names, used) if kept], out[:, used]


def overlay_name(model):
    """The coat overlay of the body animation model `model`: `<model>_coat`, as the base game names its own."""
    name = model + '_coat'
    require(len(name) <= 16 and name == name.lower(), 'A coat overlay name is a lowercase resref: ' + name)
    return name


def stock_overlay_name(coat):
    """The overlay that corrects the base game's `coat` model (a_ba_coat: `srn_ba_coat`)."""
    base = coat[:-len('_coat')]
    name = 'srn_' + (base[2:] if base.startswith('a_') else base) + '_coat'
    require(len(name) <= 16 and name == name.lower(), 'A coat overlay name is a lowercase resref: ' + name)
    return name


def coat_supermodels(chain, coat):
    """(supermodel, {overlay: (model, parent)}): what a robe on a body with the animation `chain` names as its
    supermodel, and the coat overlays that takes (user 2026-11-29: no animations baked into the robes themselves).
    The models of the chain ahead of the one the base game's `coat` copies (a_fa for a_fa_coat) are our own
    (`srn_fa_h0`, `srn_an_dm`, ...): each gets one overlay, shared by every robe on every body that plays it,
    holding its clips with the coat's flap keys, parented in the chain's order. The last parents on the stock
    overlay of `coat` (`stock_overlay_name`), its model the one `coat` copies, which parents on `coat`: it holds
    every stock clip the coat model plays, with the body's keys and the flaps keyed from the idle."""
    base = coat[:-len('_coat')]
    custom = chain[1:chain.index(base)] if base in chain else []
    stock = stock_overlay_name(coat)
    names = [overlay_name(model) for model in custom]
    overlays = {name: (model, parent) for name, model, parent in zip(names, custom, names[1:] + [stock])}
    overlays[stock] = (base, coat)
    return (names[0] if names else stock), overlays


FLAP_FRONT = 0.75  # the share of its thigh's swing (its lift and its spread, not its twist) a front flap turns
FLAP_BACK = 0.75  # and of its spread only a back flap turns (`thigh_rows`): keyed by the base game's coat clips,
# drawn by eye for long coats, the flaps fell behind the thighs, which came through the hem in wide stances, talking
# and crouching, and the sides and back held on the pelvis stayed where the legs left them (robe-f17, 2026-11-30);
# lifting with the thighs crouching, the back stood out like a tent
THIGH_DOWN = np.array([0.0, 0.0, -1.0])  # a thigh's line at rest: every body's thighs rest unturned, or within 3 degrees


def _turns_at(controls, times):
    """A row's orientation keys (control 20, xyzw) at `times`, eased between keys; unturned where it has none."""
    from scipy.spatial.transform import Rotation, Slerp
    if 20 not in controls:
        return Rotation.identity(len(times))
    keyed, values = np.asarray(controls[20]['times'], float), np.asarray(controls[20]['values'], float)
    if len(keyed) == 1:
        return Rotation.from_quat(np.repeat(values, len(times), axis=0))
    return Slerp(keyed, Rotation.from_quat(values))(np.clip(times, keyed[0], keyed[-1]))


def thigh_rows(clip):
    """{coat bone: row}: the coat flaps keyed from the thighs of `clip`, for coat bones that rest unturned under
    rootdummy: each front flap `FLAP_FRONT` of its thigh's swing away from the thigh's line at rest (the hips' turn
    and the thigh's own, without the twist along it), each back flap `FLAP_BACK` of that swing's spread only, out
    to the side; the root and the lower joints hold still. The same keys serve every jacket on every body."""
    from scipy.spatial.transform import Rotation
    nodes = clip['nodes']
    still = {'times': np.array([0.0]), 'values': np.array([[0.0, 0.0, 0.0, 1.0]])}
    out = {'coat_root': {'controls': {20: still}}}
    for flap, side, face in COAT_FLAPS:
        thigh = ('l' if side < 0 else 'r') + 'thigh_g'
        rows = [nodes.get(name, {}).get('controls', {}) for name in ('pelvis_g', thigh)]
        times = np.unique(np.concatenate([np.asarray(row[20]['times'], float) for row in rows if 20 in row] or [np.array([0.0])]))
        turns = _turns_at(rows[0], times) * _turns_at(rows[1], times)
        line = np.atleast_2d(turns.apply(THIGH_DOWN))
        if face == 'back':
            # its spread only: the thigh's angle out of the body's front-to-back plane, about the forward axis. Its
            # line laid into the side plane and made whole again grew a crouch's few degrees of spread toward 90 as
            # the thighs came level, and the back stood out like a tent (robe-f23, 2026-11-30)
            # and its swing back behind the body, never its lift forward: running, the trailing thigh came
            # through a back that only spread (robe-f24)
            spread = np.arcsin(np.clip(line[:, 0], -1.0, 1.0))
            back = np.arcsin(np.clip(-line[:, 1], 0.0, 1.0))
            moved = (Rotation.from_rotvec(np.outer(-back * FLAP_BACK, [1.0, 0.0, 0.0]))
                     * Rotation.from_rotvec(np.outer(-spread * FLAP_BACK, [0.0, 1.0, 0.0])))
            out[f'coat_{flap}1'] = {'controls': {20: {'times': times, 'values': moved.as_quat()}}}
            for joint in COAT_JOINTS[1:]:
                out[f'coat_{flap}{joint}'] = {'controls': {20: still}}
            continue
        share = FLAP_FRONT
        cross = np.cross(np.broadcast_to(THIGH_DOWN, line.shape), line)
        sine = np.linalg.norm(cross, axis=1, keepdims=True)
        angle = np.arctan2(sine[:, 0], line @ THIGH_DOWN)
        moved = Rotation.from_rotvec(np.where(sine > 1e-12, cross / np.maximum(sine, 1e-12), 0.0) * (angle * share)[:, None])
        out[f'coat_{flap}1'] = {'controls': {20: {'times': times, 'values': moved.as_quat()}}}
        for joint in COAT_JOINTS[1:]:
            out[f'coat_{flap}{joint}'] = {'controls': {20: still}}
    return out


def overlay_clip(model, clip, name=None):
    """`clip` of the body animation model `model` as a coat overlay plays it: the body's keys, its root renamed
    to the overlay's (`name`, else `model`'s own overlay), the coat flaps keyed from its thighs (`thigh_rows`) and
    the shoulder helpers from its upper arms (`helper_rows`)."""
    name = name or overlay_name(model)
    nodes = {(name if node == model else node): row for node, row in clip['nodes'].items() if not coat_name(node)}
    nodes.update(thigh_rows(clip))
    nodes.update(helper_rows(clip))
    out = {**{key: clip[key] for key in ('length', 'transition', 'animroot', 'events') if key in clip}, 'nodes': nodes}
    if out.get('animroot') == model:  # a_fa's clips are rooted on the model: the client refuses a root it lacks
        out['animroot'] = name
    return out


_ANIMATED = {}  # the last `animated` answer: a build asks three times (`rig`, `posed_fit`, `run`), ~400 clips keyed each


def animated(body, body_pack, folders):
    """What a robe on `body` plays: {'body': (models, owners), 'coat': the base game's coat model, 'supermodel': the
    robe's, 'overlays': {overlay: {'parent', 'model', 'nodes', 'clips'}} (`coat_supermodels`), 'clips': {clip:
    (owner, data)} the robe plays}. A robe is animated by its own supermodel chain, every clip from our overlays.
    The answer is kept for the same body, folders and body model file; callers only read it."""
    from pathlib import Path
    blob = Path(body_pack) / (body + '.mdl')
    key = (body, str(Path(body_pack).resolve()), tuple(str(Path(f).resolve()) for f in folders), blob.stat().st_mtime_ns)
    if key not in _ANIMATED:
        _ANIMATED.clear()
        _ANIMATED[key] = _animated(body, body_pack, folders)
    return _ANIMATED[key]


def _animated(body, body_pack, folders):
    from pathlib import Path
    from tools.phenomorpher.phenomorpher.engine import anim_library
    folders = [body_pack, *folders]
    models, _, chain = measure.animation_models(body, (Path(body_pack) / (body + '.mdl')).read_bytes(), folders)
    owners = anim_library.effective(chain, models)
    coat = coat_model(chain, folders)
    supermodel, chained = coat_supermodels(chain, coat)
    overlays = {name: {'parent': parent, 'model': model, 'nodes': models[model]['nodes'], 'clips': {}}
                for name, (model, parent) in chained.items()}
    fix = stock_overlay_name(coat)
    by_model = {row['model']: name for name, row in overlays.items() if name != fix}
    clips = {}
    # every clip the body plays is ours: the flaps keyed from the thighs and the shoulder helpers from the arms
    for clip, row in owners.items():
        owner = row['owner']
        name = by_model.get(owner, fix)
        data = overlay_clip(owner, models[owner]['clips'][clip], None if owner in by_model else fix)
        overlays[name]['clips'][clip] = data
        clips[clip] = (name, data)
    # a clip an overlay of our own models holds that the body takes from a model ahead of it still belongs in it:
    # the overlay is the model's, whatever body plays it
    for name, row in overlays.items():
        if name == fix:
            continue
        for clip, data in models[row['model']]['clips'].items():
            row['clips'].setdefault(clip, overlay_clip(row['model'], data))
    return {'body': (models, owners), 'coat': coat, 'supermodel': supermodel, 'overlays': overlays, 'clips': clips}


OVERLAY_ROWS = ('rootdummy', 'torso_g', 'lbicep_g', 'lforearm_g', 'lhand_g', 'rbicep_g', 'rforearm_g', 'rhand_g',
                'pelvis_g', 'lthigh_g', 'lshin_g', 'lfoot_g', 'rthigh_g', 'rshin_g', 'rfoot_g')  # the body rows a coat
# overlay's clips key, with the coat bones and shoulder helpers: the base game's coat clips' own. With every row of
# the animation model (tail, cloak, belt, head and the rest, 69 in all) the client played none of a clip on the robe and
# every flap and helper stayed at rest; with only the coat rows it crashed loading (client bisect b1 to b5, 2026-12-01)


def overlay_text(name, overlay):
    """The ASCII animation model of the coat overlay `name` (`animated`'s 'overlays'): its model's skeleton and the
    coat bones, at the model's own rest keys, and its clips (`clip_text`)."""
    from scipy.spatial.transform import Rotation
    model = overlay['model']
    nodes = {bone: {'parent': row['parent']} for bone, row in overlay['nodes'].items()
             if bone != model and not coat_name(bone) and not helper_name(bone)}
    nodes.update(rig_nodes())
    lines = ['#MAXMODEL ASCII', f'newmodel {name}', f'setsupermodel {name} {overlay["parent"]}', 'classification character',
             'setanimationscale 1', f'beginmodelgeom {name}', f'node dummy {name}', '  parent NULL', 'endnode']
    for bone, row in nodes.items():
        controls = overlay['nodes'].get(bone, {}).get('controls', {})
        lines += [f'node dummy {nwn_name(bone)}', f'  parent {nwn_name(row["parent"]) if row["parent"] in nodes else name}']
        if 8 in controls:
            lines.append('  position '+ ' '.join(_number(x) for x in np.asarray(controls[8]['values'], float)[0]))
        if 20 in controls:
            turn = Rotation.from_quat(np.asarray(controls[20]['values'], float)[0]).as_matrix()
            lines.append('  orientation ' + ' '.join(_number(x) for x in axis_angle(turn)))
        lines.append('endnode')
    lines.append(f'endmodelgeom {name}')
    keyed = {bone: row for bone, row in nodes.items() if bone in OVERLAY_ROWS or coat_name(bone) or helper_name(bone)}
    lines += [clip_text(clip, data, keyed, name) for clip, data in sorted(overlay['clips'].items())]
    return '\n'.join(lines + [f'donemodel {name}']) + '\n'


def overlays(body_pack, folders, bodies):
    """{overlay: ASCII model}: every coat overlay robes on `bodies` take (`animated`), each written once."""
    out = {}
    for body in bodies:
        for name, overlay in animated(body, body_pack, folders)['overlays'].items():
            out.setdefault(name, overlay_text(name, overlay))
    return out


def robe_keys(clip, owner, data, root):
    """A clip's keys as `native_motion.sample` reads them, its root renamed `root`."""
    return {(root if node == owner else node): row for node, row in data['nodes'].items()}


def clip_text(name, clip, nodes, root):
    """An ASCII animation block of `clip` (as `anim_library` reads one) on the model `root`, keyed on its skeleton
    `nodes` only, with the clip's events: a coat overlay's clip (`overlay_text`)."""
    from scipy.spatial.transform import Rotation
    lines = [f'newanim {name} {root}', f'  length {_number(clip["length"])}', f'  transtime {_number(clip.get("transition", 0.25))}',
             f'  animroot {clip.get("animroot") or "rootdummy"}']
    lines += [f'  event {_number(time)} {event}' for time, event in clip.get('events', ())]
    lines += [f'  node dummy {root}', '    parent NULL', '  endnode']
    for bone in nodes:
        row = clip['nodes'].get(bone)
        if row is None:
            continue
        parent = nodes[bone]['parent']
        lines += [f'  node dummy {nwn_name(bone)}', f'    parent {nwn_name(parent) if parent in nodes else root}']
        controls = row.get('controls', {})
        if 8 in controls:
            lines.append('    positionkey')
            lines += ['      ' + ' '.join(_number(v) for v in (t, *p)) for t, p in zip(controls[8]['times'], controls[8]['values'])]
            lines.append('    endlist')
        if 20 in controls:
            lines.append('    orientationkey')
            for t, q in zip(controls[20]['times'], controls[20]['values']):
                vector = Rotation.from_quat(np.asarray(q, float)).as_rotvec()
                angle = float(np.linalg.norm(vector))
                axis = vector / angle if angle > 1e-9 else np.array([0.0, 0.0, 0.0])
                lines.append('      ' + ' '.join(_number(v) for v in (t, *axis, angle)))
            lines.append('    endlist')
        lines.append('  endnode')
    return '\n'.join(lines + [f'doneanim {name} {root}'])


def posed_fit(vertices, faces, bones, matrix, frames, body, body_pack, folders, outfit, gap=CLEARANCE / 2):
    """(vertices, record): the rigged jacket set clear of the outfit in the poses of `POSED_FIT` too: skinned there,
    each vertex inside the outfit's parts (`UNDER` and `POSED_UNDER`) is pushed out as at rest (`pushed_out`) and the
    move carried back to the rest shape through its blended bones. The Human female's idle lays her forearms against
    her hips, wider than the male's, and the sleeves went into the trousers; at rest they were clear."""
    from tools.phenomorpher.phenomorpher.engine import native_motion
    vertices = np.asarray(vertices, float).copy()
    nodes, bind, parts = body_rig(body_pack, body)
    under = worn_under(body, bind, parts, outfit, UNDER + POSED_UNDER)
    names = [name for name in UNDER + POSED_UNDER if name in under]
    plays = animated(body, body_pack, folders)
    models, owners = plays['body']
    skeleton = robe_nodes({**nodes, **rig_nodes()}, frames, body)
    record = {}
    # 'back': the back, and below the waist what does not ride the flaps (crouching, the trousers' hips came out
    # through the sides); not the chest's front
    pivot = np.asarray(frames['rootdummy'], float)[:3, 3]
    behind = np.clip(0.5 - (vertices[:, 1] - pivot[1]) / (2 * COAT_SEAM), 0.0, 1.0)
    on_flaps = matrix[:, [i for i, bone in enumerate(bones) if coat_name(bone)]].sum(axis=1)
    # the shoulder helpers are the arm's too: pushed back crouching, the shoulders' faces stretched to 24 cm at rest
    arm_share = matrix[:, [i for i, bone in enumerate(bones) if any(key in bone for key in ('bicep', 'forearm', 'hand', 'shoulder'))]].sum(axis=1)
    low = np.clip((pivot[2] + COAT_TOP - vertices[:, 2]) / COAT_BAND, 0.0, 1.0)
    behind = np.maximum(behind, low * (1.0 - on_flaps))
    # only below the waist, and nothing an arm moves: pushed there, the shoulders and sleeves were left creased at
    # rest, and with the pushes the arms raised turned 189 faces over, without them 117 (robe-f65, 2026-12-02)
    free = np.clip((pivot[2] + POSED_TOP - vertices[:, 2]) / POSED_FADE, 0.0, 1.0) * (arm_share < ARM_FREE)
    for clip, share, face in POSED_FIT:
        if clip not in owners or clip not in plays['clips']:
            continue
        owner = owners[clip]['owner']
        data = models[owner]['clips'][clip]
        time = share * float(data['length'])
        posed_frames = native_motion.sample(skeleton, robe_keys(clip, *plays['clips'][clip], body), time)
        posed = deform(vertices, bones, matrix, frames, posed_frames)
        body_frames = native_motion.sample(nodes, robe_keys(clip, owner, data, body), time)
        moved = moved_parts(under, bind, body_frames)
        cleared, count = pushed_out(posed, moved, names, gap, faces)
        # and below the waist past the trousers all round: their meshes are open, and standing the female's left
        # thigh's cargo pocket came through the side of the hem in the client (robe-f26, 2026-12-01)
        hips = np.asarray(body_frames['pelvis_g'], float)[:3, 3]
        chosen = (cleared[:, 2] < hips[2] + ROUND_ABOVE) & (arm_share < 0.5) & (clip in ROUND_CLIPS)
        cleared, round_count = pushed_round(cleared, moved, ROUND_UNDER, gap, hips, chosen, faces)
        count += round_count
        if face == 'back':
            # and the back past the seat and the thighs, seen from behind the pelvis (crouching, up and back, where
            # the back faces), level from behind (robe-f32, 2026-12-01) and level from behind either side, where the
            # back meets the sides over the thighs (robe-f37); from the sides square on, it threw the hem out in
            # spikes (robe-f36)
            root = np.asarray(body_frames['rootdummy'], float)[:3, :3] * [[1.0], [1.0], [0.0]]
            for backward in (-np.asarray(body_frames['pelvis_g'], float)[:3, 1], -root[:, 1], -root[:, 1] + root[:, 0], -root[:, 1] - root[:, 0]):
                cleared, along_count = pushed_along(cleared, moved, ROUND_UNDER, gap, backward, (behind > 0.5) & (arm_share < 0.5), faces)
                count += along_count
        # each vertex's blended turn, undone: the move in the pose becomes a move at rest
        turn = np.zeros((len(vertices), 3, 3))
        for column, bone in enumerate(bones):
            move = np.asarray(posed_frames[bone], float) @ np.linalg.inv(np.asarray(frames[bone], float))
            turn += matrix[:, column, None, None] * move[:3, :3]
        moves = np.einsum('nij,nj->ni', np.linalg.inv(turn), cleared - posed)
        mine = np.maximum(free, arm_share >= 0.5) if clip in SLEEVE_CLIPS else free
        if face == 'back':
            moves *= np.minimum(1.0, BACK_MOST / np.maximum(np.linalg.norm(moves, axis=1), 1e-12))[:, None]
        vertices += moves * (behind[:, None] if face == 'back' else 1.0) * mine[:, None]
        record[clip] = count
    return vertices, record


def outward(vertices, faces, bones, matrix, frames):
    """Per face, the way out from the body at its middle: from the nearest point of its arm's bones (upper arm to
    hand) for a face mostly on them, else level from the torso's upright line through rootdummy. What a face's
    normal turned against is its lining (`accessory.body_side`)."""
    v, f = np.asarray(vertices, float), np.asarray(faces, int)
    middle = v[f].mean(axis=1)
    weights = np.asarray(matrix, float)[f].mean(axis=1)
    root = np.asarray(frames['rootdummy'], float)[:3, 3]
    out = (middle - root) * [1.0, 1.0, 0.0]
    for side in 'lr':
        chain = [name for name in (side + 'bicep_g', side + 'forearm_g', side + 'hand_g') if name in frames]
        columns = [i for i, bone in enumerate(bones) if bone in chain]
        if len(chain) < 2 or not columns:
            continue
        on = weights[:, columns].sum(axis=1) > 0.5
        joints = np.array([np.asarray(frames[name], float)[:3, 3] for name in chain])
        best, near = np.full(on.sum(), np.inf), np.zeros((on.sum(), 3))
        for a, b in zip(joints[:-1], joints[1:]):
            share = np.clip((middle[on] - a) @ (b - a) / max(float((b - a) @ (b - a)), 1e-12), 0.0, 1.0)
            point = a + share[:, None] * (b - a)
            apart = np.linalg.norm(middle[on] - point, axis=1)
            closer = apart < best
            best[closer], near[closer] = apart[closer], point[closer]
        out[on] = middle[on] - near
    return out


def rig(vertices, faces, body_pack, body='pmh0', outfit=None, animations=(), say=lambda *_: None, lines=None):
    """(fitted, faces, frames, bones, matrix, record): the reduced jacket fitted on `body` in its A-pose, its rest
    frames and its weights: `sleeves`, `rest`, `place`, the arms aimed at the cuffs, `fitted`, `narrowed`, `weights`.
    With `outfit` = (pack folder, number) it is widened to stand clear of that outfit's chest and pelvis, not the bare
    body; it is sized and seated on the body all the same. Sized on Street Casual's boxy shirt it came out at 1.36 of
    its generated size, its sleeves 15% too long. `lines` is `sleeves`'s answer when it was found on another surface
    of the jacket than this one (its shell's is found on both walls: `run`)."""
    nodes, bind, parts = body_rig(body_pack, body)
    under = worn_under(body, bind, parts, outfit)
    lines, middle = sleeves(vertices, faces) if lines is None else lines
    frames = rest(nodes, bind, {side: lines[side]['axis'] for side in 'lr'})
    placed, record = place(vertices, lines, middle, frames, moved_parts(parts, bind, frames))
    scale, shift = record['scale'], np.array(record['shift'])
    cuffs = {side: scale * (lines[side]['cuff'] - [middle, 0.0, 0.0]) + shift for side in 'lr'}
    # each arm runs from its shoulder joint to its cuff: the sleeve's own line, at the jacket's size, misses the shoulder
    axes = {side: seams.unit(cuffs[side] - frames[side + 'bicep_g'][:3, 3]) for side in 'lr'}
    record['armDegrees'] = {side: round(float(np.degrees(np.arccos(-axes[side][2]))), 1) for side in 'lr'}
    frames = rest(nodes, bind, axes)
    fitted_vertices, weight, there, grown = fitted(placed, faces, cuffs, frames, moved_parts(under, bind, frames),
                                                   lines=shell.moved_lines(lines, middle, scale, shift - scale * np.array([middle, 0.0, 0.0]))[0])
    record.update(grown)
    bones, matrix = weights(narrowed(weight, fitted_vertices, there))
    if animations:
        # below the waist the jacket rides the base game's coat bones, bound unturned: the overlays key them from
        # the thighs (`thigh_rows`)
        plays = animated(body, body_pack, animations)
        frames = {**frames, **coat_rest(frames, {}), **helper_rest(frames)}
        bones, matrix = coat_weights(fitted_vertices, bones, matrix, frames)
        bones, matrix = shoulder_weights(bones, matrix)
        matrix = smooth_shoulders(fitted_vertices, faces, bones, matrix, frames)
        matrix = parted_weights(fitted_vertices, faces, bones, matrix) if CAPPED else sleeve_follows(fitted_vertices, bones, matrix, frames)
        fitted_vertices, frames = to_arm_rest(fitted_vertices, bones, matrix, frames, arm_rest(nodes, bind))
        record['armRest'] = ARM_REST
        record['coat'] = {'supermodel': plays['supermodel'], 'overlays': sorted(plays['overlays']),
                          'vertices': int((matrix[:, [i for i, bone in enumerate(bones) if coat_name(bone)]].sum(axis=1) > 0).sum())}
    if animations and outfit is not None:
        fitted_vertices, record['posedFit'] = posed_fit(fitted_vertices, faces, bones, matrix, frames, body, body_pack, animations, outfit)
    say('rigged', record)
    return fitted_vertices, faces, frames, bones, matrix, {**record, 'bones': bones}


CACHE_FOLDER = 'robe-cache'  # beside a build's folder: the reduced surface and the texture bake, kept between builds
CACHE_VERSION = 1  # raised whenever this file's code changes what a kept surface, layout or read would hold; the
# keys also hold the source of the modules that make them (reduce, repose, texture, gltf)
# A build took 32 minutes, 28 of them reading the generated colours and the fine surface for the texture and 4
# reducing the surface, though neither depends on the fit being worked on (profile of robe-f25, 2026-12-01).


def digest(*parts):
    """A short hash of `parts`: files by their bytes, arrays by their bytes and shape, anything else by its repr."""
    import hashlib
    from pathlib import Path
    out = hashlib.sha256(repr(CACHE_VERSION).encode())
    for part in parts:
        if isinstance(part, Path):
            with open(part, 'rb') as handle:
                for chunk in iter(lambda: handle.read(1 << 24), b''):
                    out.update(chunk)
        elif isinstance(part, np.ndarray):
            out.update(repr((part.shape, part.dtype.str)).encode())
            out.update(np.ascontiguousarray(part).tobytes())
        else:
            out.update(repr(part).encode())
        out.update(b'|')
    return out.hexdigest()[:24]


def cached_surface(cache, mesh, say=lambda *_: None, budget=WALLS_BUDGET):
    """`surface(mesh)`, kept in `cache` by the mesh file's bytes and the triangle budget."""
    import json
    from pathlib import Path
    from . import reduce
    path = cache / f'surface-{digest(mesh, budget, LONGEST, Path(reduce.__file__), Path(repose.__file__))}.npz'
    if path.is_file():
        with np.load(path) as held:
            say('surface from the cache', path.name)
            return held['v'], held['f'], json.loads(str(held['record']))
    vertices, faces, record = surface(mesh, budget, say=say)
    cache.mkdir(parents=True, exist_ok=True)
    plain = json.dumps(record, default=lambda value: value.tolist() if hasattr(value, 'tolist') else str(value))
    _save(path, v=np.asarray(vertices), f=np.asarray(faces), record=np.array(plain))
    return vertices, faces, record


def cached_shell(cache, mesh, walls, say=lambda *_: None):
    """`shell_surface(mesh, walls)`, kept in `cache` by the mesh file's bytes, the walls and what makes the shell
    (`sleeve_parts`'s rules are this file's: its constants that change them are in the key, not the whole file)."""
    import json
    from pathlib import Path
    from . import reduce
    budget = BUDGET['triangles'] // 2 - (CAP_FACES if CAPPED else 0)
    path = cache / (f'shell-{digest(mesh, np.asarray(walls[0]), np.asarray(walls[1]), budget, LONGEST, LAST_SHIFT, CAPPED, CAP_SIDE, SLICE_SNAP, BRIDGED, BRIDGE_WIDTH, Path(reduce.__file__), Path(shell.__file__))}.npz')
    if path.is_file():
        with np.load(path) as held:
            say('shell from the cache', path.name)
            return held['v'], held['f'], held['part'], json.loads(str(held['record']))
    vertices, faces, part, record = shell_surface(mesh, walls, budget, say=say)
    cache.mkdir(parents=True, exist_ok=True)
    _save(path, v=np.asarray(vertices), f=np.asarray(faces), part=np.asarray(part), record=np.array(json.dumps(record)))
    return vertices, faces, part, record


def _save(path, **arrays):
    """`np.savez` to a temporary name first: a build stopped halfway leaves no broken entry behind."""
    partial = path.with_name(path.stem + '.partial.npz')
    np.savez(partial, **arrays)
    partial.replace(path)


class Baked:
    """A jacket's texture bake kept in `cache` by what it is made from: the reduced surface, the generated colours,
    the fine surface, the layout tool and the size limit, never the fit. Its layout is laid on the reduced surface
    (`layout`); what the bake reads off the colours and the fine surface at its texels is kept per `reader`. A
    fit changes what the normal map's flat faces are and where the texture is worn, so those are made each build."""

    def __init__(self, cache, vertices, faces, colours, raw, xatlas, limit, say=lambda *_: None):
        from pathlib import Path
        from tools.headkit import gltf
        from . import texture
        self.vertices, self.faces, self.colours, self.raw = np.asarray(vertices, float), np.asarray(faces, int), colours, raw
        self.xatlas, self.limit, self.say = xatlas, limit, say
        built = getattr(xatlas, '__file__', None)  # the loaded xatlas module: its binary, else a test's name
        key = digest(self.vertices, self.faces, colours, raw, Path(built) if built else str(xatlas), limit, Path(texture.__file__), Path(gltf.__file__))
        self.path = cache / f'texture-{key}.npz'
        self.held, self.changed = {}, False
        if self.path.is_file():
            with np.load(self.path) as held:
                self.held = {key: held[key] for key in held.files}
            say('texture bake from the cache', self.path.name)

    def layout(self):
        """(mapping, faces, uvs, size): `texture.laid_out` on the reduced surface."""
        from . import texture
        if 'mapping' not in self.held:
            mapping, laid, uv, size = texture.laid_out(self.xatlas, self.vertices, self.faces, self.limit)
            self.held.update(mapping=np.asarray(mapping), laid=np.asarray(laid), uv=np.asarray(uv), size=np.array(size))
            self.changed = True
        return self.held['mapping'], self.held['laid'], self.held['uv'], int(self.held['size'])

    def reader(self, name):
        """A `read(points)` for `texture.colour_map` ('colour') or `texture.normal_map` ('relief'), each called once
        per bake at the layout's texels: what it read is kept and given back to the next build."""
        def read(points):
            if name + '_values' not in self.held:
                values, missed = self._source(name)(points)
                self.held[name + '_values'], self.held[name + '_missed'] = np.asarray(values), np.asarray(missed)
                self.changed = True
            require(len(self.held[name + '_values']) == len(points), f'The kept {name} read does not fit this layout')
            return self.held[name + '_values'], self.held[name + '_missed']
        return read

    def _source(self, name):
        from tools.headkit import gltf
        from . import texture
        if name == 'colour':
            field, levels = texture.open_field(self.colours)
        else:
            raw_v, raw_f = gltf.positions(self.raw)
            field, levels = texture.normal_field(np.asarray(raw_v), np.asarray(raw_f))
            del raw_v, raw_f
        return lambda points: texture.read_field(field, levels, points)

    def save(self):
        """Keep what this build made that the cache lacked."""
        if self.changed:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            _save(self.path, **self.held)


def run(document, mesh, colours, raw, xatlas, output, body_pack, number, body='pmh0', outfit=None, animations=(), say=lambda *_: None):
    """Build a jacket on the robe slot for `body` as robe `number` into `output`: the record, also `robe.json`.

    `<output>/ascii` gets the skinned model and its tint texture, `<output>/resources` the tint texture again, the
    normal map and the material file; `robe.npz` keeps what `review` skins. The model stays ASCII: the
    command-line compiler refuses skin meshes, and the client compiles them itself."""
    import json
    from pathlib import Path
    from . import accessory, export, registry, texture
    from . import bake as baking
    require(document.get('accessory') == 'robe', 'A robe is built from a brief for the robe slot')
    output = Path(output)
    for made in (output / 'ascii', output / 'resources'):
        made.mkdir(parents=True, exist_ok=True)
    cache = output.parent / CACHE_FOLDER
    walls = cached_surface(cache, Path(mesh), say)
    lines = sleeves(walls[0], walls[1])
    generated, faces, part, record = cached_shell(cache, Path(mesh), walls[:2], say)
    band = np.zeros((0, 3), int)
    if CAPPED and BRIDGED:
        band, colour_from = bridge(generated, faces, part, lines[0]), generated
        record['band'] = int(len(band))
    elif CAPPED:
        generated, faces, colour_from = capped_parts(generated, faces, part)
    else:
        generated, faces = parted_sleeves(generated, faces, lines[0])
        colour_from = generated
    record['partedSleeves'] = int(len(generated) - len(np.unique(faces)))  # 0: every vertex is used
    fitted_vertices, faces, frames, bones, matrix, fit_record = rig(generated, faces, body_pack, body, outfit, animations, say, lines)
    # rigged apart, each sleeve on its arm and the body on the torso; the bands join them, each end on its own weights
    faces = np.concatenate([faces, band])
    # the lining: the shell again, wound inward `shell.GAP` inside it, on the very same weights (`shell`)
    shell_faces, count = faces, len(generated)
    generated, faces = shell.lined(generated, shell_faces, shell.GAP / fit_record['scale'])
    fitted_vertices = shell.lined(fitted_vertices, shell_faces)[0]
    matrix = np.concatenate([matrix, matrix])
    record['lining'] = {'vertices': count, 'gap': shell.GAP}
    held = Baked(cache, generated, faces, Path(colours), Path(raw), xatlas, BUDGET['texture'], say)
    mapping, laid, uv, size = held.layout()
    src = baking.to_field(generated)[mapping]
    # each lining vertex reads where its shell vertex does, moved with it
    read_at = baking.to_field(np.concatenate([colour_from, generated[count:] + colour_from - generated[:count]]))[mapping]
    rgb, covered, missed = texture.colour_map(uv, laid, read_at, held.reader('colour'), size)
    relief, _, lost = texture.normal_map(uv, laid, src, export.vertex_normals(src, laid), fitted_vertices[mapping],
                                         held.reader('relief'), size, added=np.zeros(len(laid), bool))
    held.save()
    say(f'{size} px, covered {covered.mean():.0%}, no colour {missed}, no normal {lost}')
    piece = {'v': fitted_vertices[mapping], 'f': laid, 'uv': uv, 'rgb': rgb, 'covered': covered, 'relief': relief, 'src': src,
             'out': outward(fitted_vertices[mapping], laid, bones, matrix[mapping], frames)}
    tinted, colour_record = accessory.tints(piece, document)
    arm = matrix[:, [i for i, bone in enumerate(bones) if any(key in bone for key in ('bicep', 'forearm', 'hand'))]].sum(axis=1)
    on_arm = arm[mapping][laid] > 0.5
    # and round the torso's armhole: the corners off the arm of the faces that join the two
    edge = np.unique(laid[on_arm.any(axis=1) & ~on_arm.all(axis=1)][~on_arm[on_arm.any(axis=1) & ~on_arm.all(axis=1)]])
    near = (scipy.spatial.cKDTree(fitted_vertices[mapping][edge]).query(fitted_vertices[mapping][laid].mean(axis=1))[0] < ARMHOLE_NEAR
            if len(edge) else np.zeros(len(laid), bool))
    tinted, colour_record['plainSleeves'] = plain_sleeves(tinted, uv, laid, on_arm.any(axis=1) | near, size, mapping[laid])
    name = registry.model_name(body, 'robe', number)
    nodes = body_rig(body_pack, body)[0]
    welded = mapping[laid]
    supermodel = body
    if 'coat' in fit_record:
        # a coat plays its supermodel chain's clips, our own animation models' from their shared coat overlays: the
        # robe carries none; its folders get the overlays too, for the client check (a pack ships each once)
        nodes = {**nodes, **rig_nodes()}
        plays = animated(body, body_pack, animations)
        supermodel = plays['supermodel']
        for overlay, row in plays['overlays'].items():
            text = overlay_text(overlay, row)
            for folder in ('ascii', 'resources'):
                (output / folder / (overlay + '.mdl')).write_text(text, encoding='cp1252', newline='\n')
    text = model_text(name, supermodel, nodes, body, frames, fitted_vertices, welded, uv[laid], bones, matrix)
    (output / 'ascii' / (name + '.mdl')).write_text(text, encoding='cp1252', newline='\n')
    for folder in ('ascii', 'resources'):
        (output / folder / (name + '.plt')).write_bytes(export.tint(*tinted))
    texture.write_relief(output / 'resources', name, relief)
    np.savez_compressed(output / 'robe.npz', v=fitted_vertices, f=welded, matrix=matrix, bones=np.array(bones),
                        **{'frame__' + key: np.asarray(value, float) for key, value in frames.items()})
    failures = gates(fitted_vertices, welded, bones, matrix, nodes) + model_failures(output / 'ascii' / (name + '.mdl'))
    record = {'model': document['model'], 'body': body, 'number': number, 'models': {'robe': name}, 'surface': record,
              'over': None if outfit is None else {'pack': Path(outfit[0]).name, 'number': outfit[1]}, 'fit': fit_record,
              'texels': int(size), **colour_record, 'gates': {'passed': not failures, 'failures': failures}}
    (output / 'robe.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8', newline='\n')
    fixture_record(output, record)
    return record


def fixture_record(output, record):
    """Write `<output>/bake.json`, what `poses` builds a client check from, for a robe `run` built, and put its
    ASCII model with its resources: the client compiles a skin mesh itself, and a robe hides the parts under
    its sleeves (`HIDE`)."""
    import json
    import shutil
    from pathlib import Path
    output, name = Path(output), record['models']['robe']
    shutil.copyfile(output / 'ascii' / (name + '.mdl'), output / 'resources' / (name + '.mdl'))
    bake = {'model': record['model'], 'body': record['body'], 'number': record['number'], 'tier': TIER, 'models': record['models'],
            'compiled': 0, 'ascii': ['robe'], 'hide': list(HIDE), 'gates': record['gates']}
    (output / 'bake.json').write_text(json.dumps(bake, indent=1) + '\n', encoding='utf-8', newline='\n')
    return bake


REVIEW = (('pause1', 0.5), ('walk', 0.25), ('run', 0.25), ('conjure2', 0.5), ('conjure1', 0.5), ('1hslashl', 0.4),
          ('sit', 0.5), ('getlow', 0.5), ('whirlwind', 0.6))  # the clips a review draws, each at this share of its length:
# `sit` and `getlow` are what the client check's sitting and crouching play
SAMPLES = 12  # times each clip is sampled at in a review's stretch table


def review(output, body_pack, folders, body='pmh0', sheet=None, worst=25, outfit=None):
    """The jacket in `output` (`run`) skinned over every clip of `body`'s animation chain, as the client skins a
    robe: {clip: (owner, the edges' 99.9th percentile stretch, the largest, at time)} for the `worst` clips, and
    with `sheet`, a sheet of the `REVIEW` poses with the share of the jacket's vertices inside the body, or with
    `outfit` = (pack folder, number) inside that outfit's parts of `UNDER` worn on it (`worn_under`)."""
    from pathlib import Path
    from tools.phenomorpher.phenomorpher.engine import anim_library, native_motion
    from . import view
    with np.load(Path(output) / 'robe.npz') as held:
        vertices, faces, matrix, bones = held['v'], held['f'], held['matrix'], held['bones'].tolist()
        frames = {key[len('frame__'):]: held[key] for key in held.files if key.startswith('frame__')}
    coat = any(coat_name(bone) for bone in bones)
    if coat:
        # a coat is played by its own supermodel chain, the body by the body's (`animated`)
        plays = animated(body, body_pack, folders)
        models, owners = plays['body']
    else:
        blob = (Path(body_pack) / (body + '.mdl')).read_bytes()
        models, _, chain = measure.animation_models(body, blob, [body_pack, *folders])
        owners = anim_library.effective(chain, models)
    nodes = models[body]['nodes']
    bind = native_motion.sample(nodes)
    skeleton_nodes = robe_nodes({**nodes, **(rig_nodes() if coat else {})}, frames, body)
    parts = worn_under(body, bind, measure.body(body_pack, body)[1], outfit)

    def keys(clip):
        owner = owners[clip]['owner']
        clip_data = models[owner]['clips'][clip]
        worn = robe_keys(clip, *plays['clips'][clip], body) if coat else None
        return robe_keys(clip, owner, clip_data, body), clip_data, worn

    rows = {}
    for clip, row in owners.items():
        if coat and clip not in plays['clips']:
            continue
        animated_keys, data, worn = keys(clip)
        worn = worn or animated_keys
        times = native_motion.sample_times(data)
        found = (0.0, 0.0, 0.0)
        for time in times[::max(1, len(times) // SAMPLES)]:
            ratio = stretch(vertices, deform(vertices, bones, matrix, frames, native_motion.sample(skeleton_nodes, worn, time)), faces)
            found = max(found, (float(np.percentile(ratio, 99.9)), float(ratio.max()), float(time)))
        rows[clip] = (row['owner'], *(round(value, 3) for value in found))
    table = dict(sorted(rows.items(), key=lambda item: -item[1][1])[:worst])
    shares = {}
    if sheet is not None:
        images, labels = [], []
        for clip, share in REVIEW:
            if clip not in owners:
                continue
            if coat and clip not in plays['clips']:
                continue
            animated_keys, data, worn = keys(clip)
            time = share * float(data['length'])
            posed = deform(vertices, bones, matrix, frames, native_motion.sample(skeleton_nodes, worn or animated_keys, time))
            moved = native_motion.sample(nodes, animated_keys, time)
            body_parts = moved_parts(parts, bind, moved)
            shares[clip] = round(float(inside(posed, body_parts, [name for name in body_parts if name[:4] not in ('hand', 'foot')]).mean()), 4)
            drawn = {**{name: {'v': v, 'f': f} for name, (v, f) in body_parts.items()}, 'jacket': {'v': posed, 'f': faces}}
            centre = np.asarray(moved['torso_g'], float)[:3, 3] + [0.0, 0.0, 0.1]
            for direction in ('front', 'left'):
                images.append(view.render(drawn, view.DIRECTIONS[direction], centre, 0.75, 400))
                labels.append(f'{clip} {time:.2f} s {direction}: {shares[clip]:.1%} inside')
        view.sheet(images, 4, sheet, labels, legend="the jacket grey, the body coloured; inside: the share of the jacket's vertices inside the body")
    return {'stretch': table, 'inside': shares}
