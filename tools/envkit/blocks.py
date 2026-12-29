"""A prop of a few boxes built here, not generated: a barrier arm (a cabinet and a boom), a scanner frame (two posts
and a lintel), a bench (two blocks and a seat), a curtain on its rail, a ladder. Written as a model folder (model.glb
and its four maps) that a game set reads as it reads a Meshy download (user, 2026-12-15, of the props sorted for
Meshy: "double check that none of them are procgen candidates first"; "do the procedural ones first").

Such a prop is flat faces square to each other, and all that tells it from another is its paint. So it is drawn flat:
a front elevation, square on, of the whole prop on a plain ground, and where its side tells something a side
elevation, and each box is stated on the front elevation as the rectangle it covers there and how deep it reaches.
Every face of every box is then painted by looking straight at it: a face that looks forward takes the part of the
front elevation it covers, one that looks back the same mirrored (or the `rear` elevation's), one that looks sideways
the part of the side elevation it covers, mirrored on the far side, one that looks up the part of the top view it
covers, and one that looks down, or any way no elevation is drawn for, a plain blurred version of the box's front.
A cabinet painted from its front alone was a grey slab from every other side (operator, 2026-12-16: "significant
parts of the geometry are only painted on from one direction"): one that is seen from all round states its side and
its top.

Measures are in metres. A spec:

    {"shape": "blocks", "of": "<sheet>/<prop>", "size": [length, depth, height],
     "front": {"reference": "<file>", "corners": [[x, y] * 4]}, "side": {...}, "rear": {...}, "top": {...},
     "blocks": [{"front": [left, top, right, bottom], "depth": [near, far], "plain": false, "rear": "same"}, ...],
     "hung": false, "roughness": 0.9, "relief": 2.0}

(Every key a box may state is shown; it states `plain` or `rear`, not both, and under a `rear` elevation neither
`"plain": "rear"` nor `rear`: `check` refuses them.)

`size` is the box round the whole prop, and each elevation is that box seen from one side: the front elevation is
`length` by `height`, the side elevation `depth` by `height` seen from the prop's right end as one faces it (its front
at the picture's left), the rear elevation `length` by `height` seen from behind, the top view `length` by `depth`
seen from straight above with the prop's front at the picture's bottom. An elevation without corners is the
whole subject of its picture. A block's `front` is in fractions of the front elevation, (0, 0) its top left; its
`depth` in metres back from the prop's front. A block that stands behind another (an alcove's back wall below the
counter before it) states `plain`: its front is painted plain, and its rear too where no rear elevation is drawn, not
with the other's picture, which is what its part of the elevation shows (the alcoves' back walls repeated their
counters' logos, 2026-12-16). One whose front bears lettering or a screen states `"plain": "rear"`: without a rear
elevation a rear is the front mirrored, and it read HORIZON backwards behind a billboard and showed a console's map
on its back (review, 2026-12-16); its rear is then a plain panel in the colour of its casing (`_back`). A thing with two faces (a door, a banner, a sign
on posts) shows its front again from behind: the prop states the front's picture as its `rear` elevation too where
its boxes lie the same mirrored, or a block states `"rear": "same"` where they do not (two banners of different
widths). A square-on elevation is drawn at its measures: one
more than `shed.STRETCH` off them is refused, and so are corners that are no upright rectangle.

What is open in a prop (the gaps between a cell door's bars, a shutter's mesh, the braces of a truss) is open in its
drawing: an elevation with an alpha channel is seen through where its picture is, on every face painted from it, and
the colour map is then written with one, which the converter keeps (user, 2026-12-17, of the white first left
between a cell door's bars and then painted dark: "shouldn't in between the bars be transparent?"). The colour under
a gap is still drawn dark, as a filtered edge blends towards it. White that a drawing leaves inside the prop is
painted as it is drawn, white: `built` names a box whose front is more than `WHITE` plain white (`PALE` and up, so the
off-white of a `-filled` drawing too). Only what is see-through inside the prop's outline is a gap: the ground of a
drawing on no ground at all is filled as any ground under a box is.

The boxes need not fill the elevation: what stands on a desk may be left as paint, or left out. The prop is then as
high as its boxes (`stands`), not as its elevation, and that is the height its game set states: the converter scales
a model to its stated height, so one given the elevation's came out larger than drawn (a sink 1.75 times, found in
review, 2026-12-16). `hung` (true) is a prop that hangs on a wall, lifted in its game set: its boxes get an underside,
which one that stands on the ground has no use for. A part that hangs on purpose, joined to nothing, has one of its blocks named
in `apart` ([2]): a hologram over its podium, a wall panel beside the next (`loose`).

A block that is one plain material and stands before or behind others states `"paint": [left, top, right, bottom]`, a
stretch of that material drawn elsewhere on the front elevation (a chair before a desk, a lamp before a wall: each
elevation shows but one thing at a place). All its faces are laid with it at its own measure, its longer side along
theirs, there and back where they are longer than it, and it states no `plain` and no `rear`: it shows no picture.

A block need not be a box: `shapes` tells of the outlines carried through one, the turned solids and the pipes it may
be instead, which are painted from the same elevations."""
import hashlib
import json
from pathlib import Path

import numpy as np

from . import built, fresh, local, require, shapes, track
from .shed import STRETCH

SIZE = 2048
PAD = 6  # pixels of a face's own edge repeated round it
BACKGROUND = 0.12  # the most of a face that may be its elevation's background: a box is laid on what it holds
ELEVATIONS = ('front', 'side', 'rear', 'top')
PAINTED = 0.5  # how fine the paint of a block that states `paint` is beside a drawn face: it has nothing to read on it, and the maps' room goes to what has
MOST = 40  # boxes in one prop
LOOSE = 0.025  # how far a part may stand off the rest, in metres, before it is seen to hang in the air
WHITE = 0.05  # the share of a box's front that may be plain white before `built` names the box: white between bars, rails and rings came out as white panels on fourteen props
PALE = 0.86  # how light a plain texel counts as white: a `-filled` drawing has its white at 226 of 255, and its bars stood on that (review, 2026-12-17)


def _quad(image, face):
    """The corners of an elevation in pixels of its picture: those stated, or the box round the picture's subject."""
    if 'corners' in face:
        quad = np.asarray(face['corners'], float)
        return quad * np.array(image.size, float)
    found = local.subject(image); columns = np.flatnonzero(found.any(axis=0)); rows = np.flatnonzero(found.any(axis=1))
    require(len(columns) and len(rows), 'An elevation shows nothing on its ground')
    return np.array([(columns[0], rows[0]), (columns[-1] + 1, rows[0]), (columns[-1] + 1, rows[-1] + 1), (columns[0], rows[-1] + 1)], float)


def measures(spec):
    """{elevation: (metres across, metres up)}."""
    length, depth, height = spec['size']
    return {'front': (length, height), 'rear': (length, height), 'side': (depth, height), 'top': (length, depth)}


def stretch(name, spec, image):
    """How far an elevation's proportions are off its measures: positive too wide, negative too tall."""
    quad = _quad(image, spec[name]); wide = quad[1][0] - quad[0][0]; high = quad[3][1] - quad[0][1]
    across, up = measures(spec)[name]
    return float((wide / high) / (across / up) - 1)


def stands(spec):
    """(height, foot): how high the boxes stand from their lowest face to their highest, in metres, and how far that
    lowest face lies above the foot of the front elevation. The height is what a game set states for the prop."""
    height = spec['size'][2]; spans = [shapes.bounds(spec['size'], block) for block in spec['blocks']]; top = min(one[1] for one in spans); bottom = max(one[3] for one in spans)
    return round((bottom - top) * height, 4), round((1 - bottom) * height, 4)


def faces(spec):
    """[(block index, way, (across, up) in metres)] of every face drawn: 'front', 'rear', 'left', 'right', 'top' and,
    off the ground or on a prop that is hung, 'under'. Left and right are the prop's as one faces it. A block that is no
    box has the patches its shape is painted on (`shapes.patches`), the same ways and 'round'."""
    length, depth, height = spec['size']; found = []
    for index, block in enumerate(spec['blocks']):
        if shapes.shaped(block):
            fine = PAINTED if 'paint' in block and not shapes.OWN & set(block) else 1
            found += [(index, way, (extent[0] * fine, extent[1] * fine)) for way, extent in shapes.patches(spec, block).items()]
            continue
        left, top, right, bottom = block['front']; near, far = block['depth']
        fine = PAINTED if 'paint' in block else 1
        wide, high, deep = (right - left) * length * fine, (bottom - top) * height * fine, (far - near) * fine
        found += [(index, 'front', (wide, high)), (index, 'rear', (wide, high)), (index, 'left', (deep, high)), (index, 'right', (deep, high)), (index, 'top', (wide, deep))]
        if bottom < 1 - 1e-6 or spec.get('hung'):
            found.append((index, 'under', (wide, deep)))
    return found


def pack(wanted, size, pad):
    """({(key, way): (x, y, wide, high)} in pixels of `size`-square maps, pixels per metre): faces [(key, way, (across, up) in
    metres)] at one scale, the largest at which they all pack into shelves, `pad` pixels clear round each."""
    def packed(scale):
        spots, x, y, shelf = {}, 0, 0, 0
        for index, way, (across, up) in sorted(wanted, key=lambda one: -one[2][1]):
            wide, high = max(2, int(across * scale)), max(2, int(up * scale))
            if x + wide + 2 * pad > size:
                x, y, shelf = 0, y + shelf, 0
            if wide + 2 * pad > size or y + high + 2 * pad > size:
                return None
            spots[(index, way)] = (x + pad, y + pad, wide, high); x += wide + 2 * pad; shelf = max(shelf, high + 2 * pad)
        return spots
    low, high = 1.0, 4000.0
    for _ in range(40):
        middle = (low + high) / 2
        low, high = (middle, high) if packed(middle) else (low, middle)
    spots = packed(low)
    require(spots is not None, 'The faces do not fit the maps')
    return spots, low


def layout(spec, size=SIZE):
    """({(block, way): (x, y, wide, high)} in pixels of the maps, pixels per metre) of every face (`pack`)."""
    return pack(faces(spec), size, PAD)


def mesh(spec):
    """(vertices, normals, uvs, faces) of the prop in the game's frame, centred on x = y = 0 and standing on z = 0, its
    front at +y and, as one faces it, its left at +x."""
    length, depth, height = spec['size']; spots, _ = layout(spec); made = track._Mesh()

    def uv(key, across, down):
        x, y, wide, high = spots[key]
        return ((x + across * wide) / SIZE, (y + down * high) / SIZE)
    corners = lambda key: [uv(key, 0, 1), uv(key, 1, 1), uv(key, 1, 0), uv(key, 0, 0)]  # bottom left, bottom right, top right, top left of the face as it is seen
    for index, block in enumerate(spec['blocks']):
        if shapes.shaped(block):
            flat, wrapped = shapes.solid(spec, block); lay = lambda way, points, normals, at: shapes.lay(made, points, [uv((index, way), *one) for one in at], normals)
            for way, points, normals in flat:
                lay(way, points, normals, shapes.seen(way, points, shapes.box(spec['size'], block)))
            for points, normals, at in wrapped:
                lay('round', points, normals, at)
            continue
        left, top, right, bottom = block['front']; near, far = block['depth']
        x0, x1 = length / 2 - left * length, length / 2 - right * length  # the viewer's left is +x
        y0, y1 = depth / 2 - near, depth / 2 - far; z0, z1 = (1 - bottom) * height, (1 - top) * height
        made.quad([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], corners((index, 'front')), (0, 1, 0))
        made.quad([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], corners((index, 'rear')), (0, -1, 0))
        made.quad([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], corners((index, 'right')), (-1, 0, 0))  # seen from the right end: the front at its left
        made.quad([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], corners((index, 'left')), (1, 0, 0))
        made.quad([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], corners((index, 'top')), (0, 0, 1))
        if (index, 'under') in spots:
            made.quad([(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], corners((index, 'under')), (0, 0, -1))
    return made.arrays()


def _plain(picture, wide, high):
    """A face no elevation shows: the block's front blurred until nothing on it can be read, most of its colour taken
    out, with grain as strong as the front's."""
    from PIL import Image
    small = np.asarray(Image.fromarray((picture * 255).round().astype(np.uint8)).resize((max(2, wide), max(2, high)), Image.Resampling.BICUBIC), float) / 255
    soft = built._blurred(small, max(2, min(wide, high) // 3)); rng = np.random.default_rng(0)
    rough = float((picture.mean(axis=2) - built._blurred(picture, 3).mean(axis=2)).std())
    grey = soft.mean(axis=2, keepdims=True)
    return ((0.35 * soft + 0.65 * grey) * 0.9 + rough * rng.standard_normal((small.shape[0], small.shape[1], 1)) * 0.6).clip(0, 1)


def _cased(casing, front, wide, high):
    """A face no elevation shows of a block that is no box: in the colour of what it is joined to (`casing`, pixels of
    it), with the front's grain. Greyed as `_plain` does it, a tank's lid and a turnstile's top were a grey unlike the rest."""
    rough = float((front.mean(axis=2) - built._blurred(front, 3).mean(axis=2)).std()); rng = np.random.default_rng(0)
    return (np.median(casing.reshape(-1, 3), axis=0) * 0.95 + rough * rng.standard_normal((max(2, high), max(2, wide), 1)) * 0.6).clip(0, 1)


def _back(front, sides, wide, high):
    """The back of a box whose front must not show behind it (a kiosk, a cabinet): a panel in the colour of its casing,
    which is its drawn sides' middle colour, or its front's rim's where no side is drawn, with the front's grain and a
    darker edge. The front blurred and greyed (`_plain`) left a red cabinet a grey back and a lit sign a smudge
    (the ticket redemption kiosk, the ticket machine; review, 2026-12-16)."""
    rim = max(1, round(min(front.shape[:2]) * 0.08)); edge = np.ones(front.shape[:2], bool); edge[rim:-rim, rim:-rim] = False
    casing = np.median(np.concatenate([side.reshape(-1, 3) for side in sides]) if sides else front[edge], axis=0)
    rough = float((front.mean(axis=2) - built._blurred(front, 3).mean(axis=2)).std()); rng = np.random.default_rng(0)
    shade = np.ones((max(2, high), max(2, wide), 1)); band = max(1, round(min(wide, high) * 0.03))
    shade[:band] = shade[-band:] = 0.85; shade[:, :band] = shade[:, -band:] = 0.85
    return (casing * 0.92 * shade + rough * rng.standard_normal(shade.shape) * 0.6).clip(0, 1)


def maps(spec, pictures, name='prop', holes=None, white=None):
    """{base_color, metallic, roughness, normal} as SIZE-square arrays (0-1). pictures: {elevation: PIL image}.
    holes: {elevation: its alpha channel, an L image, solid over the drawing's ground}; where one is see-through so is every face painted from it, and
    the colour map then has a fourth channel. white: a list that takes (box, share) of each box whose front is more
    than WHITE plain white."""
    from PIL import Image
    spots, scale = layout(spec); length, depth, height = spec['size']; colour = np.zeros((SIZE, SIZE, 3)); colour[:] = 0.3
    holes = holes or {}; solid = np.ones((SIZE, SIZE))
    quads = {key: _quad(pictures[key], spec[key]) for key in pictures}
    grounds = {key: Image.fromarray((~local.subject(pictures[key])).astype(np.uint8) * 255, 'L') for key in pictures}
    for key in pictures:
        off = stretch(key, spec, pictures[key])
        require(abs(off) <= STRETCH, f"{name}: the {key} elevation is {abs(off):.0%} too {'wide' if off > 0 else 'tall'} for its measures; draw it at them, or fit the measures to it")

    drawings = {key: shapes.Drawing(pictures[key], quads[key], grounds[key], holes.get(key)) for key in pictures} if any(map(shapes.shaped, spec['blocks'])) else {}

    def part(key, a, t, b, u, wide, high, mirror=False):
        """The part of an elevation between fractions (a, t) and (b, u) of it, `wide` by `high`, and how much of it is ground."""
        (x0, y0), (x1, _), (_, y2), _ = quads[key][0], quads[key][1], quads[key][2], quads[key][3]
        w, h = pictures[key].size; box = [(x0 + a * (x1 - x0)) / w, (y0 + t * (y2 - y0)) / h, (x0 + b * (x1 - x0)) / w, (y0 + u * (y2 - y0)) / h]
        box = [min(max(one, 0.0), 1.0) for one in box]
        corners = [[box[0], box[1]], [box[2], box[1]], [box[2], box[3]], [box[0], box[3]]]
        found = built.rectify(pictures[key], corners, wide, high); ground = built.rectify(grounds[key], corners, wide, high)[..., 0] > 0.5
        if ground.any() and not ground.all():  # what is left of the ground inside a box takes the box's own middle colour
            found[ground] = np.median(found[~ground], axis=0)
        return (found[:, ::-1] if mirror else found), float(ground.mean())

    def gap(key, a, t, b, u, wide, high, mirror=False):
        """Where the same part of an elevation is see-through (a `high` by `wide` mask), or None where none of it is."""
        if key not in holes:
            return None
        (x0, y0), (x1, _), (_, y2), _ = quads[key][0], quads[key][1], quads[key][2], quads[key][3]
        w, h = pictures[key].size; box = [min(max(one, 0.0), 1.0) for one in ((x0 + a * (x1 - x0)) / w, (y0 + t * (y2 - y0)) / h, (x0 + b * (x1 - x0)) / w, (y0 + u * (y2 - y0)) / h)]
        found = built.rectify(holes[key], [[box[0], box[1]], [box[2], box[1]], [box[2], box[3]], [box[0], box[3]]], wide, high)[..., 0] < 0.5
        return (found[:, ::-1] if mirror else found) if found.any() else None

    def white_front(index, front, shown=None):
        """Note a box whose front (or what of it is `shown`) is much plain white."""
        pale = (front.min(axis=2) >= PALE) & (front.max(axis=2) - front.min(axis=2) <= 0.063); share = float((pale if shown is None else pale[shown]).mean())
        if white is not None and share > WHITE:
            white.append((index, round(share, 2)))

    def lay(index, way, picture, opened):
        x, y, wide, high = spots[(index, way)]
        colour[y - PAD:y + high + PAD, x - PAD:x + wide + PAD] = np.pad(picture, ((PAD, PAD), (PAD, PAD), (0, 0)), mode='edge')
        if opened is not None:
            solid[y - PAD:y + high + PAD, x - PAD:x + wide + PAD] = np.pad(~opened, PAD, mode='edge')

    def painted_plain(index, block):
        """Every face of a block that states its `paint`, laid with that stretch at its own measure, there and back."""
        a, t, b, u = block['paint']; across, up = (b - a) * length, (u - t) * height; swatch, past = part('front', a, t, b, u, max(2, round(across * scale * PAINTED)), max(2, round(up * scale * PAINTED)))
        require(past <= BACKGROUND, f"{name}: block {index} takes its paint {past:.0%} from the front elevation's ground; move the stretch onto its material")  # it came out in the ground's colour, unsaid (review, 2026-12-24)
        if up > across:
            swatch = swatch.transpose(1, 0, 2)
        back = lambda count, size: (size - 1 - abs(np.arange(count) % max(1, 2 * size - 2) - (size - 1)))
        for way in [way for number, way in spots if number == index]:
            _, _, wide, high = spots[(index, way)]; long, short = max(wide, high), min(wide, high)
            picture = swatch[np.ix_(back(short, swatch.shape[0]), back(long, swatch.shape[1]))]
            lay(index, way, picture if wide >= high else picture.transpose(1, 0, 2), None)

    def shaped(index, block):
        """Paint a block that is no box: its flat faces from their elevations as a box's are, but only what of a patch the
        shape fills need lie on the drawing, and what goes round it from all of them."""
        around = None
        if (index, 'round') in spots:
            _, _, wide, high = spots[(index, 'round')]
            picture, opened, past = (shapes.likeness if 'figure' in block else shapes.leaf if 'leaves' in block else shapes.along if 'pipe' in block else shapes.wrap)(spec, block, drawings, wide, high)
            require(past <= BACKGROUND, f"{name}: block {index} lies {past:.0%} on the front elevation's ground; move it onto the prop")
            lay(index, 'round', picture, opened); around = picture
        if shapes.OWN & set(block):
            return
        left, top, right, bottom = block['front']; near, far = block['depth']; front_size = [max(2, int((right - left) * length * scale)), max(2, int((bottom - top) * height * scale))]

        def look(key, a, t, b, u, way, wide, high, mirror=False):
            """(the part of an elevation, where it is open, how much of what the shape fills of it is ground)"""
            across, down = np.meshgrid((np.arange(wide) + 0.5) / wide, (np.arange(high) + 0.5) / high); across = a + (1 - across if mirror else across) * (b - a); down = t + down * (u - t)
            fills = shapes.covered(spec, block, way, wide, high) if way else np.ones((high, wide), bool); hole = drawings[key].open(across, down)
            return drawings[key].read(across, down), hole if hole.any() else None, float(drawings[key].off(across, down)[fills].mean()) if fills.any() else 0.0
        front, _, _ = look('front', left, top, right, bottom, None, *front_size); drawn = []

        def undrawn(way, wide, high):
            """A face with no drawing of its own, in the colour of the end of what goes round it, or of the sides that are drawn, or of its front."""
            end = max(2, len(around) // 12) if around is not None else 0; first = way in ('top', 'left', 'front')
            return _cased((around[:end] if first else around[-end:]) if end else np.concatenate([side.reshape(-1, 3) for side in drawn]) if drawn else front, front, wide, high)
        for way in sorted((way for number, way in spots if number == index and way != 'round'), key=lambda way: way not in ('left', 'right')):  # its sides first: what is not drawn takes their colour
            _, _, wide, high = spots[(index, way)]; opened = None
            if way in ('front', 'rear'):
                own = way == 'rear' and 'rear' in pictures; same = way == 'front' or own or block.get('rear') == 'same' or 'round' in block
                a, b = (1 - right, 1 - left) if own else (left, right)
                picture, opened, past = look(way if own else 'front', a, top, b, bottom, way, wide, high, mirror=not same)
                if way == 'front':
                    require(past <= BACKGROUND, f"{name}: block {index} lies {past:.0%} on the front elevation's ground; move it onto the prop")
                    if block.get('plain') is not True:
                        white_front(index, picture, shapes.covered(spec, block, way, wide, high))
                elif not own and block.get('rear') == 'same':
                    require(past <= BACKGROUND, f'{name}: block {index} shows its front again behind (rear: "same"), where its outline lies the other way round and {past:.0%} of it on the front elevation\'s ground; leave rear out, or draw a rear elevation')
                if block.get('plain') is True and not own:
                    picture, opened = _plain(front, wide, high), None
            elif way in ('left', 'right') and 'side' in pictures:
                picture, opened, past = look('side', near / depth, top, far / depth, bottom, way, wide, high, mirror=way == 'left')
                picture, opened = (picture, opened) if past <= 0.5 else (undrawn(way, wide, high), None)
                drawn += [picture] if past <= 0.5 else []
            elif way == 'top' and 'top' in pictures:
                picture, opened, past = look('top', left, 1 - far / depth, right, 1 - near / depth, way, wide, high)
                picture, opened = (picture, opened) if past <= 0.5 else (undrawn(way, wide, high), None)
            else:
                picture = undrawn(way, wide, high)
            lay(index, way, picture, opened)
        if block.get('plain') == 'rear' and 'rear' not in pictures and (index, 'rear') in spots:
            _, _, wide, high = spots[(index, 'rear')]; lay(index, 'rear', _back(front, drawn, wide, high), np.zeros((high, wide), bool))
    for index, block in enumerate(spec['blocks']):
        if 'paint' in block and not shapes.OWN & set(block):
            painted_plain(index, block)
            continue
        if shapes.shaped(block):
            shaped(index, block)
            continue
        left, top, right, bottom = block['front']; near, far = block['depth']
        _, _, wide, high = spots[(index, 'front')]
        front, past = part('front', left, top, right, bottom, wide, high)
        require(past <= BACKGROUND, f"{name}: block {index} lies {past:.0%} on the front elevation's ground; move it onto the prop")
        if block.get('plain') is not True:  # a box painted plain shows none of its part of the elevation
            white_front(index, front)
        painted = {'front': front}; ahead = gap('front', left, top, right, bottom, wide, high); opened = {'front': ahead}
        painted['rear'] = part('rear', 1 - right, top, 1 - left, bottom, wide, high)[0] if 'rear' in pictures else front[:, ::-1]
        opened['rear'] = gap('rear', 1 - right, top, 1 - left, bottom, wide, high) if 'rear' in pictures else None if ahead is None else ahead[:, ::-1]
        if block.get('plain') is True:  # a box behind another (an alcove's back wall below its counter): its part of the elevation is the other's picture
            painted['front'] = _plain(front, wide, high); opened['front'] = None
            if 'rear' not in pictures:  # a rear elevation is of the prop's back, which such a box may well show
                painted['rear'] = painted['front']; opened['rear'] = None
        if block.get('rear') == 'same' and 'rear' not in pictures:  # a banner reads the same from both sides
            painted['rear'] = front; opened['rear'] = ahead
        drawn = []
        for way in ('right', 'left'):
            _, _, wide, high = spots[(index, way)]
            if 'side' in pictures:
                seen, past = part('side', near / depth, top, far / depth, bottom, wide, high, mirror=way == 'left')
                painted[way] = seen if past <= 0.5 else _plain(front, wide, high)  # a box set back behind what the side elevation shows
                opened[way] = gap('side', near / depth, top, far / depth, bottom, wide, high, mirror=way == 'left') if past <= 0.5 else None
                drawn += [seen] if past <= 0.5 else []
            else:
                painted[way] = _plain(front, wide, high)
        if block.get('plain') == 'rear' and 'rear' not in pictures:  # lettering or a screen is not seen through from behind
            _, _, wide, high = spots[(index, 'rear')]; painted['rear'] = _back(front, drawn, wide, high); opened['rear'] = None
        for way in ('top', 'under'):
            if (index, way) in spots:
                _, _, wide, high = spots[(index, way)]; painted[way] = _plain(front, wide, high)
                if way == 'top' and 'top' in pictures:  # the front is at the top view's bottom: the far edge of the box is the upper one
                    seen, past = part('top', left, 1 - far / depth, right, 1 - near / depth, wide, high)
                    painted[way] = seen if past <= 0.5 else painted[way]  # a box the top view does not show (one under another's overhang) stays plain
                    opened[way] = gap('top', left, 1 - far / depth, right, 1 - near / depth, wide, high) if past <= 0.5 else None
        for way, picture in painted.items():
            lay(index, way, picture, opened.get(way))
    light = colour.mean(axis=2); relief = light - built._blurred(np.repeat(light[..., None], 3, 2), 6).mean(axis=2)
    strength = float(spec.get('relief', 2.0))
    normal = np.stack([-(np.roll(relief, -1, 1) - np.roll(relief, 1, 1)) * strength, (np.roll(relief, -1, 0) - np.roll(relief, 1, 0)) * strength, np.ones_like(relief)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    shown = colour.clip(0, 1) if solid.all() else np.dstack([colour.clip(0, 1), solid])
    return {'base_color': shown, 'metallic': np.zeros((SIZE, SIZE)), 'roughness': np.full((SIZE, SIZE), float(spec.get('roughness', 0.9))), 'normal': normal * 0.5 + 0.5}


def mirrored(spec):
    """Whether a prop's back is its front mirrored: it stands free and states neither a rear elevation nor a block's
    own rear. Lettering then reads backwards from behind and a screen shows on the back (HORIZON behind its billboard,
    BAY 2 behind its dock door; review, 2026-12-16), so `built` names such a prop when it builds one."""
    flat = [block for block in spec['blocks'] if not {'paint', *shapes.OWN} & set(block) and block.get('round', 'across') == 'across']  # what stands round reads alike from every side
    return bool(flat) and 'rear' not in spec and not spec.get('hung') and not any(block.get('plain') or block.get('rear') for block in flat)


def loose(spec):
    """[(block indices, metres to the nearest other part)] of a prop's parts that neither stand on the ground nor touch
    what does: a handle beside its head, a lamp over its bar, a deck over its wheels (review, 2026-12-24). What touches is
    told by points on the parts, a pipe by its middle line. A prop that is `hung` has one part that hangs, its largest.
    A part that holds a block the prop names in `apart` hangs on purpose."""
    from scipy.spatial import ConvexHull, cKDTree

    def points(block):
        """(points, how far the part reaches round them, its corners)"""
        if 'pipe' in block:
            line, _, _ = shapes.middle_line(spec['size'], block)
            return np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / 0.01) + 1))[:, None] for a, b in zip(line, line[1:])]), float(block['thick']) / 2, line
        if shapes.shaped(block):
            flat, wrapped = shapes.solid(spec, block); corners = [face[1] for face in flat] + [face[0] for face in wrapped]
        else:
            x0, x1, y0, y1, z0, z1 = shapes.box(spec['size'], block); at = [np.array([x, y, z]) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
            corners = [np.array([at[i] for i in four]) for four in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5))]
        found = []
        for face in corners:
            for one, two in zip(face[1:], face[2:]):
                u, v = np.meshgrid(*(np.linspace(0, 1, int(np.clip(np.linalg.norm(end - face[0]) / 0.02 + 1, 2, 60))) for end in (one, two))); inside = u + v <= 1 + 1e-9
                found.append(face[0] + u[inside][:, None] * (one - face[0]) + v[inside][:, None] * (two - face[0]))
        return np.concatenate(found), 0.0, np.concatenate(corners)
    parts = [points(block) for block in spec['blocks']]; count = len(parts); trees = [cKDTree(one) for one, _, _ in parts]; group = list(range(count))
    low, high = np.array([one.min(0) - reach for one, reach, _ in parts]), np.array([one.max(0) + reach for one, reach, _ in parts])
    full = {}  # the planes round a tapered box or a plain turned solid: a post let into its foot touches no face of it (a sign gantry was named, 2026-12-24)

    def fills(j, found):
        """whether any of the points lies inside part j, if that is full: a pipe, an outline and a solid of rings bend inward"""
        block = spec['blocks'][j]; found = found[((found >= low[j]) & (found <= high[j])).all(1)]
        if not shapes.shaped(block) or not len(found):
            return bool(len(found))
        if {'outline', 'rings', *shapes.OWN} & set(block):
            return False
        if j not in full:
            full[j] = ConvexHull(parts[j][2]).equations
        return bool((found @ full[j][:, :3].T + full[j][:, 3] <= 1e-6).all(1).any())
    apart = lambda i, j: float(np.linalg.norm(np.maximum(np.maximum(low[i] - high[j], low[j] - high[i]), 0)))  # their boxes: no part is nearer

    def near(i, j):
        i, j = (i, j) if len(parts[i][0]) <= len(parts[j][0]) else (j, i)
        if fills(j, parts[i][0]) or fills(i, parts[j][0]):
            return 0.0
        off = parts[i][0] - parts[i][0].clip(low[j] + parts[j][1], high[j] - parts[j][1]); off = np.linalg.norm(off, axis=1); order = np.argsort(off); best = np.inf; reach = parts[i][1] + parts[j][1]
        for start in range(0, len(order), 256):  # the points nearest the other part's box first: past the nearest found so far none is nearer
            some = order[start:start + 256]
            if off[some[0]] >= best or best <= reach:
                break
            best = min(best, float(trees[j].query(parts[i][0][some], distance_upper_bound=best)[0].min()))
        return max(0.0, best - reach)
    for i in range(count):
        for j in range(i):
            if group[i] != group[j] and apart(i, j) <= LOOSE and near(i, j) <= LOOSE:
                group = [group[i] if one == group[j] else one for one in group]
    held = {one: [index for index in range(count) if group[index] == one] for one in dict.fromkeys(group)}
    stands_ = [one for one in held.values() if low[one, 2].min() <= max(low[:, 2].min(), 0) + LOOSE] if not spec.get('hung') else [max(held.values(), key=len)]
    return [(one, round(min(near(i, j) for i in one for j in range(count) if j not in one), 3)) for one in held.values() if one not in stands_ and not set(one) & set(spec.get('apart', []))]


def check(name, spec):
    require(isinstance(spec, dict) and spec.get('shape') == 'blocks', f'{name}: a prop of boxes states "shape": "blocks"')
    known = {'shape', 'of', 'size', 'blocks', 'hung', 'apart', 'roughness', 'relief', *ELEVATIONS}
    require(not set(spec) - known, f'{name}: unknown keys {sorted(set(spec) - known)}')
    size = spec.get('size')
    require(isinstance(size, list) and len(size) == 3 and all(type(one) in (int, float) and 0.01 <= one <= 40 for one in size), f'{name}: size is [length, depth, height] in metres')
    require('of' not in spec or isinstance(spec['of'], str) and len(spec['of'].split('/')) == 2 and all(spec['of'].split('/')), f'{name}: of is the <sheet>/<prop> it makes')
    require(type(spec.get('hung', False)) is bool, f'{name}: hung is true for a prop that hangs on a wall and shows its underside')
    require('front' in spec, f'{name}: a prop of boxes has a front elevation')
    for key in ELEVATIONS:
        if key in spec:
            face = spec[key]
            require(isinstance(face, dict) and {'reference'} <= set(face) <= {'reference', 'corners'} and isinstance(face['reference'], str) and Path(face['reference']).name == face['reference'],
                    f'{name}: the {key} elevation states its reference, a file name, and may state its corners')
            if 'corners' in face:
                quad = np.asarray(face['corners'], float) if isinstance(face['corners'], list) else np.zeros(0)
                require(quad.shape == (4, 2) and (quad >= 0).all() and (quad <= 1).all() and quad[0][0] < quad[1][0] and quad[0][1] < quad[3][1],
                        f'{name}: the {key} elevation is four corners, fractions of its picture, clockwise from the top left')
                # A face is cut out of the elevation as an upright rectangle (`maps`): a skewed quad was sampled as its first corners' box, unsaid (review, 2026-12-16).
                require(max(abs(quad[0][1] - quad[1][1]), abs(quad[3][1] - quad[2][1]), abs(quad[0][0] - quad[3][0]), abs(quad[1][0] - quad[2][0])) < 1e-6,
                        f'{name}: the {key} elevation is drawn square on, so its corners are an upright rectangle')
    blocks = spec.get('blocks')
    require(isinstance(blocks, list) and 1 <= len(blocks) <= MOST, f'{name}: blocks is a list of one to {MOST} boxes')
    apart = spec.get('apart', [0])
    require(isinstance(apart, list) and apart and all(type(one) is int and 0 <= one < len(blocks) for one in apart) and len(set(apart)) == len(apart),
            f'{name}: apart lists one block of each part that hangs on purpose, joined to nothing, by its place in blocks')
    number = lambda one: type(one) in (int, float)
    for index, block in enumerate(blocks):
        if isinstance(block, dict) and shapes.OWN & set(block):
            shapes.check(name, index, spec, block)
            continue
        require(isinstance(block, dict) and {'front', 'depth'} <= set(block) <= {'front', 'depth', 'plain', 'rear', 'outline', 'taper', 'round', 'rings', 'sides', 'paint'} and block.get('rear', 'same') == 'same' and not ('rear' in block and 'plain' in block) and (type(block.get('plain', False)) is bool or block['plain'] == 'rear') and isinstance(block['front'], list) and len(block['front']) == 4 and all(map(number, block['front']))
                and isinstance(block['depth'], list) and len(block['depth']) == 2 and all(map(number, block['depth'])), f'{name}: block {index} states its front [left, top, right, bottom] and its depth [near, far] (plain: true for one that stands behind another, "rear" for one whose front must not show mirrored on its back; rear: "same" for one that shows its front again behind)')
        paint = block.get('paint', [0, 0, 1, 1])
        require(isinstance(paint, list) and len(paint) == 4 and all(map(number, paint)) and 0 <= paint[0] < paint[2] <= 1 and 0 <= paint[1] < paint[3] <= 1 and not ('paint' in block and {'plain', 'rear'} & set(block)),
                f'{name}: block {index} states its paint as [left, top, right, bottom] of the front elevation, a stretch of its material drawn there, and neither plain nor rear with it')
        # A rear elevation paints every back: a box's own word on its back would be passed over without one (`maps`).
        require('rear' not in spec or not ('rear' in block or block.get('plain') == 'rear'), f'{name}: block {index} states its own rear, and the prop a rear elevation, which paints it: state one')
        left, top, right, bottom = block['front']; near, far = block['depth']
        require(0 <= left < right <= 1 and 0 <= top < bottom <= 1, f'{name}: block {index} lies inside the front elevation, left of its right and above its bottom')
        require(0 <= near < far <= size[1] + 1e-9, f'{name}: block {index} reaches from near to far inside the depth of {size[1]} m')
        shapes.check(name, index, spec, block)
    roughness, relief = spec.get('roughness', 0.9), spec.get('relief', 2.0)
    require(number(roughness) and number(relief) and 0 <= roughness <= 1 and 0 <= relief <= 20, f'{name}: roughness is 0-1 and relief 0-20')


def build(name, spec, references, output):
    """Write the prop into the fresh folder `output`: model.glb, its maps and built.json, which records its measures,
    its references' hashes and each file's. Returns that record."""
    from PIL import Image
    check(name, spec); sources = {key: Path(references) / spec[key]['reference'] for key in ELEVATIONS if key in spec}
    missing = [str(path) for path in sources.values() if not path.is_file()]
    require(not missing, 'Reference missing: ' + ', '.join(missing))
    read = {key: Image.open(path) for key, path in sources.items()}; pictures = {key: one.convert('RGB') for key, one in read.items()}
    # A drawing that is see-through somewhere: its alpha channel says where (palette pictures are read as RGBA).
    alphas = {key: one.convert('RGBA').getchannel('A') for key, one in read.items() if one.mode in ('RGBA', 'LA') or 'transparency' in one.info}
    # Within the prop's outline only: a cut-out picture's own ground under a box's edge is no gap, and is filled as `maps` fills any ground (review, 2026-12-17).
    alphas = {key: Image.fromarray(np.where(local.subject(pictures[key]), np.asarray(alpha), 255).astype(np.uint8), 'L') for key, alpha in alphas.items() if alpha.getextrema()[0] < 128}
    holes = {key: alpha for key, alpha in alphas.items() if alpha.getextrema()[0] < 128}; pale = []; adrift = loose(spec)
    figures = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for named in sorted({block['figure'] for block in spec['blocks'] if 'figure' in block}) for path in (shapes.FIGURES / f'{named}.npz', shapes.FIGURES / f'{named}.png')}
    with fresh(output) as folder:
        track.write_glb(folder / 'model.glb', *mesh(spec))
        for kind, picture in maps(spec, pictures, name, holes, pale).items():
            require(kind in local.MAPS, 'An unknown map: ' + kind)
            Image.fromarray((picture * 255).round().astype(np.uint8)).save(folder / f'texture_0_{kind}.png')
        record = {'schemaVersion': 1, 'kind': 'envkit-blocks', 'prop': name, **spec, 'height': stands(spec)[0], **({'open': sorted(holes)} if holes else {}), **({'white': dict(pale)} if pale else {}), **({'loose': adrift} if adrift else {}),
                  'referenceSha256': {key: hashlib.sha256(path.read_bytes()).hexdigest() for key, path in sources.items()},
                  **({'figureSha256': figures} if figures else {}),
                  'files': {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(folder.iterdir())}}
        (folder / 'built.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8')
    return record
