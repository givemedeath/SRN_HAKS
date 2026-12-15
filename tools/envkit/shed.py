"""A gabled shed built here, not generated: a box under a pitched roof (a hangar, a warehouse), written as a model
folder (model.glb and its four maps) that a game set reads as it reads a Meshy download. First a trial (user,
2026-12-11: "try the hangar as a code-built trial"), accepted 2026-12-11 and run by `envkit built`.

Such a building is four flat walls and two flat roof slopes, and all that tells it from another is its paint. So the
shape is built exact from four measures and each face is pulled square out of a picture (`built.rectify`'s way), a
flat elevation drawn for the purpose from the building's two references: the front wall, the rear wall, one side
wall and the roof. A reference shows the side and the roof too slanted to read, and a front or rear pulled straight
out of one keeps the perspective of all that has depth (balconies, reveals, canopies); only a wall as flat as the
hangar's, whose two were made that way, survives it. One side picture
paints both side walls and one roof picture both slopes, each mirrored on the far side so that its front end stays at
the front.

Measures are in metres in the game's frame: x across the gable, y from the rear (-) to the front (+), z up. The ridge
runs from front to rear. Looking at the front from outside, the building's left is +x. A ridge level with the eave
is a flat roof: a box, whose roof picture is the whole roof seen from above with the front at its foot.

A set of sheds (`sets/<sheet>-shed.json`) is {"set": <the set whose views they are>, "sheds": {name: spec}}, a spec:

    {"size": [width, depth, eave, ridge],
     "faces": {"front": {"reference": "<file>", "corners": [[x, y] * 4]}, "rear": {...},
               "side": {"reference": "<file>"}, "roof": {"reference": "<file>"}},
     "roughness": 0.9, "relief": 2.0}

Corners are fractions of the picture, (0, 0) its top left, clockwise from the top left of the face as it is seen from
outside. A gable wall states the corners of its rectangle alone, eave to foot: the gable above is found by carrying
the same plane on up to the ridge, and may state its `peak`, the point of the picture where the roof lines meet, to
steady that. A face without corners is the whole subject of its picture (a flat elevation on a
plain ground). A square-on picture is drawn at its face's measures: one more than `STRETCH` off its proportions is
refused, unless the face
states the `stretch` it was seen and accepted with (`"stretch": 0.13`, too wide; negative, too tall; no shipped face
states one)."""
import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np

from . import built, fresh, local, require, track

SIZE = 4096
PAD = 8  # pixels of a face's own edge repeated round it, so that a filtered sample finds no neighbour's paint
INSET = 2  # pixels kept off a face's edge
FACES = ('front', 'rear', 'side', 'roof')
BACKGROUND = 0.01  # the most of a face that may be its picture's background
RIM = 3  # pixels of a face next to background that count as background when it is filled over
STRETCH = 0.08  # the most a square-on picture's proportions may differ from its face's


def measures(spec):
    """{face: (metres across, metres up)} of the four painted faces; a roof slope is measured up its slope."""
    width, depth, eave, ridge = spec['size']
    if ridge == eave:  # a flat roof is one face, seen from above
        return {'front': (width, ridge), 'rear': (width, ridge), 'side': (depth, eave), 'roof': (width, depth)}
    return {'front': (width, ridge), 'rear': (width, ridge), 'side': (depth, eave), 'roof': (depth, float(np.hypot(width / 2, ridge - eave)))}


def layout(spec, size=SIZE):
    """({face: (left, top, wide, high)} in pixels of the maps, pixels a metre): the four faces at one scale, laid in rows
    from the top, tallest first, each with PAD round it; the largest scale at which they fit."""
    faces = sorted(measures(spec).items(), key=lambda row: -row[1][1])

    def packed(scale):
        found, x, y, row = {}, 0, 0, 0
        for name, (across, up) in faces:
            wide, high = int(across * scale), int(up * scale)
            if wide + 2 * PAD > size:
                return None
            if x + wide + 2 * PAD > size:
                x, y, row = 0, y + row, 0
            found[name] = (x + PAD, y + PAD, wide, high); x += wide + 2 * PAD; row = max(row, high + 2 * PAD)
        return found if y + row <= size else None

    low, high = 1.0, float(size)
    require(packed(low) is not None, 'The faces of this shed do not fit its maps: ' + str(spec['size']))
    for _ in range(40):
        middle = (low + high) / 2
        low, high = (middle, high) if packed(middle) is not None else (low, middle)
    return packed(low), low


def _carry(image, quad, target, wide, high, resample=None, fill=None):
    """`image` pulled square as a `high` by `wide` array (0-1), such that the points `quad` (pixels of the image) land
    on the points `target` (pixels of the result): four of them exactly, more as nearly as one plane can. The rest of
    the result is the same plane carried on, and what it carries in from past the picture's edge is `fill` (black, unless
    stated)."""
    from PIL import Image
    rows, values = [], []
    for (x, y), (u, v) in zip(target, quad):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]; values += [u, v]
    coefficients = np.linalg.lstsq(np.array(rows, float), np.array(values, float), rcond=None)[0].tolist()  # exact for four points
    found = image.transform((wide, high), Image.Transform.PERSPECTIVE, coefficients, Image.Resampling.BICUBIC if resample is None else resample, fillcolor=fill)
    return np.asarray(found, float) / 255


def _stated(corners, what='A face'):
    """A face's stated corners as a 4 by 2 array of fractions of its picture; anything else is refused, and so are
    corners out of order."""
    try:
        quad = np.asarray(corners, float)
    except (TypeError, ValueError):
        quad = np.zeros((0, 2))
    require(quad.shape == (4, 2) and (quad >= 0).all() and (quad <= 1).all(), f'{what} is four corners, each a fraction of the picture: {corners}')
    turn = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    require(all(turn(quad[index], quad[(index + 1) % 4], quad[(index + 2) % 4]) > 0 for index in range(4)),
            f'{what} has its corners in order round it, clockwise from the top left, and none folded in: {corners}')
    return quad


def _corners(image, face):
    """The four corners of a face in pixels of its picture: those stated, or the box round the picture's subject."""
    if 'corners' in face:
        return _stated(face['corners']) * np.array(image.size, float)
    where = np.argwhere(local.subject(image))
    require(len(where) > 0, 'A picture without a subject has no face')
    (top, left), (bottom, right) = where.min(axis=0), where.max(axis=0) + 1
    trim = 0.01 * max(right - left, bottom - top)  # off the subject's soft edge
    return np.array([[left + trim, top + trim], [right - trim, top + trim], [right - trim, bottom - trim], [left + trim, bottom - trim]], float)


def stretch(name, spec, image):
    """How much wider (+) or taller (-) a face's picture is than the face, as a share of the face's proportions, where
    the picture is square on (its corners an upright rectangle); None for a face seen at an angle, whose corners say
    nothing of its proportions. A drawing made at other measures than its face's is stretched onto it without a
    word otherwise (an end wall drawn square for a 13 by 16.4 m wall, a roof drawn 1.9 to 1 for 29 by 12 m,
    2026-12-11)."""
    quad = _corners(image, spec['faces'][name]); wide = quad[1][0] - quad[0][0]; high = quad[3][1] - quad[0][1]
    level = max(abs(quad[0][1] - quad[1][1]), abs(quad[3][1] - quad[2][1])) <= 0.01 * high
    plumb = max(abs(quad[0][0] - quad[3][0]), abs(quad[1][0] - quad[2][0])) <= 0.01 * wide
    if not (level and plumb):
        return None
    width, depth, eave, _ = spec['size']
    across, up = {'front': (width, eave), 'rear': (width, eave)}.get(name) or measures(spec)[name]  # a gable wall's corners are its rectangle, eave to foot
    return float((wide / high) / (across / up) - 1)


def proportioned(name, face, spec, picture):
    """Refuse a square-on picture more than `STRETCH` off the face's proportions, or further off than the `stretch` its
    face states and the same way: a wall accepted too wide is not thereby accepted too tall."""
    off = stretch(face, spec, picture); kept = spec['faces'][face].get('stretch', 0)
    require(off is None or abs(off) <= STRETCH or bool(kept) and 0 < off / kept <= 1,
            f"{name}: the {face} face's picture is {abs(off or 0):.0%} too {'wide' if (off or 0) > 0 else 'tall'} for the face and would be stretched onto it; draw it at the face's measures")


def gable(wide, high, spec):
    """A boolean `high` by `wide` array: where a gable wall's picture is wall, under its two roof lines."""
    width, _, eave, ridge = spec['size']
    x = (np.arange(wide) + 0.5) / wide; y = (np.arange(high) + 0.5) / high  # across, and down from the ridge
    roof = (ridge - eave) / ridge * np.abs(x - 0.5) * 2  # how far down the roof line is at each column
    return y[:, None] >= roof[None, :]


def face_picture(name, spec, image):
    """(colour, background) of one face at its size in the maps: the face pulled out of `image` as an array (0-1), and
    the share of it that is the picture's plain background. A gable wall is filled out past its roof lines, and over
    any background left under them, with the wall beside it, and background along the top or the foot of any face with
    the wall over or under it, so that none lies along an edge."""
    from PIL import Image
    spots, _ = layout(spec); _, _, wide, high = spots[name]; face = spec['faces'][name]; quad = _corners(image, face)
    top = high * (spec['size'][3] - spec['size'][2]) / spec['size'][3] if name in ('front', 'rear') else 0.0
    target = [(0, top), (wide, top), (wide, high), (0, high)]
    if 'peak' in face:  # a fifth point steadies the plane where the four corners alone set the gable's peak off centre
        quad = np.vstack([quad, np.asarray(face['peak'], float) * np.array(image.size, float)]); target.append((wide / 2, 0))
    colour = _carry(image.convert('RGB'), quad, target, wide, high)
    ground = _carry(Image.fromarray((~local.subject(image)).astype(np.uint8) * 255, 'L'), quad, target, wide, high, Image.Resampling.BILINEAR, fill=255) > 0.5  # past the picture's edge there is no wall either
    inside = gable(wide, high, spec) if name in ('front', 'rear') else np.ones((high, wide), bool)
    past = float((ground & inside).sum() / inside.sum())
    # Specks the background's fill did not reach are background too, not wall to fill from, and so is the soft rim of
    # a drawing's edge, a few pixels of the background's colour.
    from scipy import ndimage
    ground = ndimage.binary_dilation(~local.islands(~ground), iterations=RIM)
    # Background that reaches in from the top or the foot of the face, where the plane sets an edge past the drawn
    # one, is filled over from the wall next to it, column by column, before a gable's rows are filled out sideways (the
    # hangar's front wall kept a white band along its foot and its rear gable a white peak, 2026-12-11).
    above = np.cumprod(ground, axis=0).sum(axis=0); below = np.cumprod(ground[::-1], axis=0).sum(axis=0); step = max(INSET, high // 100)
    held = above + below < high  # a column that is background from end to end has no wall to fill it from
    upper = np.where(held & (above > 0), above + step, 0); lower = np.where(held & (below > 0), high - 1 - below - step, high - 1)
    upper, lower = np.minimum(upper, np.maximum(lower, above)), np.maximum(lower, np.minimum(upper, high - 1 - below))
    rows = np.clip(np.arange(high)[:, None].repeat(wide, 1), upper[None, :], lower[None, :]); colour = np.take_along_axis(colour, rows[..., None].repeat(3, 2), axis=0)
    ground = np.take_along_axis(ground, rows, axis=0)
    if name in ('front', 'rear'):  # each row's wall carried out to the picture's edges
        # The wall of a row is what lies under the roof lines and is not the picture's background: where the plane sets a
        # roof line above the drawn one, the background between them is filled over as well (the hangar's rear gable
        # kept a white line along its rakes, 2026-12-11). A row without wall, at a steep gable's peak, takes the middle column.
        columns = np.arange(wide)[None, :].repeat(high, 0); wall = inside & ~ground; walled = wall.any(axis=1)
        first = np.where(walled, wall.argmax(axis=1), wide // 2); last = np.where(walled, wide - 1 - wall[:, ::-1].argmax(axis=1), wide // 2)
        step = max(INSET, wide // 100)  # in from the roof line, past a drawing's soft edge
        # A row whose wall reaches the face's edge has nothing to fill and keeps its own ends (the station wing's walls
        # were smeared a hundredth in at both ends, 2026-12-11).
        first = np.where(first > 0, first + step, 0); last = np.where(last < wide - 1, last - step, wide - 1)
        columns = np.clip(columns, np.minimum(first, wide // 2)[:, None], np.maximum(last, wide // 2)[:, None]); colour = np.take_along_axis(colour, columns[..., None].repeat(3, 2), axis=1)
    return colour, past


def mesh(spec):
    """(vertices, normals, uvs, faces) of the shed, centred on x = y = 0 and standing on z = 0: two gable walls, two side
    walls and two roof slopes, each flat with corners of its own. The floor is left out: nothing sees it."""
    width, depth, eave, ridge = spec['size']; spots, _ = layout(spec); made = built._Mesh(); x, y = width / 2, depth / 2

    def uv(name, across, down):
        left, top, wide, high = spots[name]
        return ((left + INSET + across * (wide - 2 * INSET)) / SIZE, (top + INSET + down * (high - 2 * INSET)) / SIZE)

    rise = (ridge - eave) / ridge
    # The gable walls, each from its viewer's left: the front is seen from +y, its left +x; the rear from -y, its left -x.
    for name, side in (('front', 1), ('rear', -1)):
        corners = [(side * x, side * y, 0.0), (-side * x, side * y, 0.0), (-side * x, side * y, eave), (0.0, side * y, ridge), (side * x, side * y, eave)]
        points = [uv(name, 0, 1), uv(name, 1, 1), uv(name, 1, rise), uv(name, 0.5, 0), uv(name, 0, rise)]
        if ridge == eave:  # under a flat roof the wall is its rectangle
            del corners[3], points[3]
        made.fan(corners, points, (0, side, 0))
    # The side walls and the slopes over them: the picture's left end is the rear on the left side (+x), and mirrored on
    # the right side its left end is the rear there too.
    for side in (1, -1):
        wall = [(side * x, -y, 0.0), (side * x, y, 0.0), (side * x, y, eave), (side * x, -y, eave)]
        made.quad(wall, [uv('side', 0, 1), uv('side', 1, 1), uv('side', 1, 0), uv('side', 0, 0)], (side, 0, 0))
        if ridge == eave:
            continue
        slope = [(side * x, -y, eave), (side * x, y, eave), (0.0, y, ridge), (0.0, -y, ridge)]
        made.quad(slope, [uv('roof', 0, 1), uv('roof', 1, 1), uv('roof', 1, 0), uv('roof', 0, 0)], (side * (ridge - eave), 0, x))
    if ridge == eave:  # the flat roof as it is seen from above with the front at the foot of its picture: the picture's left is +x
        made.quad([(x, -y, eave), (-x, -y, eave), (-x, y, eave), (x, y, eave)], [uv('roof', 0, 0), uv('roof', 1, 0), uv('roof', 1, 1), uv('roof', 0, 1)], (0, 0, 1))
    return made.arrays()


def maps(spec, pictures, name='shed'):
    """{base_color, metallic, roughness, normal} of the shed as SIZE-square arrays (0-1; colour and normal RGB), from
    `pictures`, {face: its picture}: each face pulled out of its picture with its own edge repeated round it, the rest
    of the map the mean of the faces, and a shallow normal map from the colour's light and dark."""
    spots, _ = layout(spec); colour = np.zeros((SIZE, SIZE, 3)); filled = np.zeros((SIZE, SIZE), bool); background = {}
    for face in FACES:
        left, top, wide, high = spots[face]; picture, background[face] = face_picture(face, spec, pictures[face])
        require(background[face] <= BACKGROUND, f"{name}: the {face} face reaches past the building into its picture's background ({background[face]:.1%} of it); move its corners in")
        proportioned(name, face, spec, pictures[face])
        colour[top - PAD:top + high + PAD, left - PAD:left + wide + PAD] = np.pad(picture, ((PAD, PAD), (PAD, PAD), (0, 0)), mode='edge')
        filled[top - PAD:top + high + PAD, left - PAD:left + wide + PAD] = True
    colour[~filled] = colour[filled].mean(axis=0)
    light = colour.mean(axis=2); height = light - built._blurred(np.repeat(light[..., None], 3, 2), 6).mean(axis=2)
    strength = float(spec.get('relief', 2.0))
    normal = np.stack([-(np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength, (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength, np.ones_like(height)], -1)
    normal[~filled] = (0.0, 0.0, 1.0); normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    return {'base_color': colour.clip(0, 1), 'metallic': np.zeros((SIZE, SIZE)), 'roughness': np.full((SIZE, SIZE), float(spec.get('roughness', 0.9))), 'normal': normal * 0.5 + 0.5}


def check(name, spec):
    require(isinstance(name, str) and re.fullmatch(r'[a-z0-9][a-z0-9-]*', name) is not None, f'A shed is named as its folder is, in lower-case letters, digits and hyphens: {name!r}')
    require(isinstance(spec, dict) and not set(spec) - {'size', 'faces', 'roughness', 'relief'}, f'{name}: a shed states size and faces, and may state roughness and relief')
    size = spec.get('size')
    require(isinstance(size, list) and len(size) == 4 and all(type(one) in (int, float) and 0.5 <= one <= 120 for one in size), f'{name}: size is [width, depth, eave, ridge] in metres')
    require(size[3] >= size[2], f'{name}: the ridge is above the eave, or level with it under a flat roof')
    faces = spec.get('faces')
    require(isinstance(faces, dict) and set(faces) == set(FACES), f'{name}: a shed states its faces {FACES}')
    for key, face in faces.items():
        require(isinstance(face, dict) and {'reference'} <= set(face) <= {'reference', 'corners', 'peak', 'stretch'}, f'{name}: the {key} face states its reference and may state its corners')
        require('stretch' not in face or type(face['stretch']) in (int, float) and STRETCH < abs(face['stretch']) <= 0.25, f'{name}: a stretch the {key} face was accepted with is a share over {STRETCH}, to a quarter: too wide (+) or too tall (-)')
        require(isinstance(face['reference'], str) and Path(face['reference']).name == face['reference'], f'{name}: the reference of {key} is the file name of its picture')
        require(key in ('side', 'roof') or 'corners' in face, f'{name}: the {key} wall states the corners of its rectangle, eave to foot')
        if 'corners' in face:
            _stated(face['corners'], f'{name}: the {key} face')
        peak = face.get('peak', [0.5, 0.5])
        require(('peak' not in face or (key in ('front', 'rear') and size[3] > size[2])) and isinstance(peak, list) and len(peak) == 2 and all(type(one) in (int, float) and 0 <= one <= 1 for one in peak),
                f'{name}: a gable wall may state its peak, a point of its picture')
    roughness, relief = spec.get('roughness', 0.9), spec.get('relief', 2.0)
    require(type(roughness) in (int, float) and type(relief) in (int, float) and 0 <= roughness <= 1 and 0 <= relief <= 20, f'{name}: roughness is 0-1 and relief 0-20')


def build(name, spec, references, output):
    """Write the shed into the fresh folder `output`: model.glb, its maps as `texture_0_<map>.png` (`local.MAPS`) and
    built.json, which records its measures, each reference's hash, how fine its paint is and each file's hash. Returns
    that record."""
    from PIL import Image
    check(name, spec); sources = {face: Path(references) / spec['faces'][face]['reference'] for face in FACES}
    for source in sources.values():
        require(source.is_file(), 'Reference missing: ' + str(source))
    pictures = {face: Image.open(source).convert('RGB') for face, source in sources.items()}
    with fresh(output) as folder:
        track.write_glb(folder / 'model.glb', *mesh(spec), generator='envkit shed')
        for kind, picture in maps(spec, pictures, name).items():
            require(kind in local.MAPS, 'An unknown map: ' + kind)
            Image.fromarray((picture * 255).round().astype(np.uint8)).save(folder / f'texture_0_{kind}.png')
        record = {'schemaVersion': 1, 'kind': 'envkit-built', 'prop': name, 'shape': 'shed', **spec, 'pixelsPerMetre': round(layout(spec)[1], 1),
                  'referenceSha256': {face: hashlib.sha256(source.read_bytes()).hexdigest() for face, source in sources.items()},
                  'files': {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(folder.iterdir())}}
        (folder / 'built.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8')
    return record


def run(path, references, output, wanted=()):
    """Build the sheds of the set file `path` (those `wanted`, or all) into one fresh folder each under `output`, and
    print a line for each: `envkit built --set <sheet>-shed.json`."""
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    require(isinstance(data, dict) and set(data) == {'set', 'sheds'} and isinstance(data['sheds'], dict), 'A set of sheds states its set and its sheds: ' + str(path))
    sheds = data['sheds']
    unknown = sorted(set(wanted) - set(sheds))
    require(not unknown, 'Not in the set: ' + ', '.join(unknown))
    for name in dict.fromkeys(wanted) or sheds:  # one named twice is built once
        record = build(name, sheds[name], references, Path(output) / name)
        print(json.dumps({'shed': name, 'size': record['size'], 'pixelsPerMetre': record['pixelsPerMetre'], 'folder': str(Path(output) / name)}), flush=True)


def main(arguments=None):
    parser = argparse.ArgumentParser(prog='python -m tools.envkit.shed', description='build the sheds of a set of sheds')
    parser.add_argument('--set', required=True, help='sets/<sheet>-shed.json'); parser.add_argument('--references', required=True, help='the folder holding their pictures')
    parser.add_argument('--output', required=True); parser.add_argument('--shed', action='append', default=[], help='only this one (repeatable)')
    args = parser.parse_args(arguments); run(args.set, args.references, args.output, args.shed)


if __name__ == '__main__':
    main()
