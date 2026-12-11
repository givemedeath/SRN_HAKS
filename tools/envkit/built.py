"""Flat props built here, not generated: a slab on the ground (a curb, a piece of sidewalk) or an upright panel (a
painted wall), written as a model folder (model.glb and its four maps) that a game set reads as it reads a Meshy
download.

A generator sees one picture and invents the side the picture hides. For a slab drawn from in front that guess is a
skirt of stray ground along its back (the Happenstance curb, 2026-12-03, two seeds alike), and the thing itself is a box.
So the box is built exact, and its reference picture is its paint: each face the picture shows is pulled square out of
it (`rectify`) from the four corners a set file states, and the faces it hides take a plain, blurred version of the
front.

Measures are in metres in the game's frame: x along the prop, y from its back (-) to its front (+), z up. The kit's
front is +y (`convert.TO_GAME`): the first panel was built facing -y, and the client's front view showed its blank back. Corners are
fractions of the picture, (0, 0) its top left, so they hold for a reference at any size."""
import hashlib
import json
from pathlib import Path

import numpy as np

from . import fresh, local, require, track

SIZE = 2048
INSET = 2  # pixels kept off a band's edge, so that a filtered sample stays inside it
ARC = 4  # faces round a slab's rounded front edge
SHAPES = ('slab', 'panel')
BACKGROUND = 0.002  # the most of a face that may be the picture's background


def _coefficients(quad, width, height):
    """What PIL's perspective transform wants: the eight numbers that carry a `width` by `height` picture's corners
    (top left, top right, bottom right, bottom left) to `quad`'s, in pixels of the source."""
    rows, values = [], []
    for (x, y), (u, v) in zip(((0, 0), (width, 0), (width, height), (0, height)), quad):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]; values += [u, v]
    return np.linalg.solve(np.array(rows, float), np.array(values, float)).tolist()


def rectify(image, quad, width, height):
    """The part of `image` inside `quad` (four corners as fractions of the picture: top left, top right, bottom right,
    bottom left of the face as it is to be laid out) pulled square, as a `height` by `width` RGB array (0-1)."""
    from PIL import Image
    quad = np.asarray(quad, float)
    require(quad.shape == (4, 2) and (quad >= 0).all() and (quad <= 1).all(), 'A face is four corners, each a fraction of the picture: ' + str(quad.tolist()))
    turn = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    turns = [turn(quad[index], quad[(index + 1) % 4], quad[(index + 2) % 4]) for index in range(4)]
    require(all(one > 0 for one in turns), 'A face has its corners in order round it, clockwise from the top left, and none folded in: ' + str(quad.tolist()))
    corners = quad * np.array(image.size, float)
    found = image.convert('RGB').transform((width, height), Image.Transform.PERSPECTIVE, _coefficients(corners, width, height), Image.Resampling.BICUBIC)
    return np.asarray(found, float) / 255


def profile(depth, height, rounded):
    """[(y, z, distance)] up a slab's front from the ground, round its front top edge and to the start of its top; and
    that distance. The front edge is a quarter circle of `rounded` metres, in ARC faces; none where it is 0."""
    front = -depth / 2
    points = [(front, 0.0, 0.0), (front, height - rounded, height - rounded)]
    for step in range(1, ARC + 1 if rounded else 1):
        angle = np.pi / 2 * step / ARC
        points.append((front + rounded * (1 - np.cos(angle)), height - rounded * (1 - np.sin(angle)), height - rounded + rounded * angle))
    return points, points[-1][2]


def bands(spec):
    """{band: (first row, row after its last)} of a prop's maps, from the top: the faces the picture shows, then `plain`
    for those it hides. The rows are shared out by each band's width in metres on the prop, so the picture is as fine
    across every face."""
    length, depth, height = spec['size']
    if spec['shape'] == 'slab':
        rounded = spec.get('round', 0.0); _, up = profile(depth, height, rounded)
        widths = [('top', depth - rounded), ('front', up), ('plain', height)]
    else:
        widths = [('front', height), ('plain', max(depth, 0.1 * height))]
    total = sum(width for _, width in widths); found, row = {}, 0
    for name, width in widths:
        rows = max(int(SIZE * width / total), 4 * INSET); found[name] = (row, row + rows); row += rows
    require(row <= SIZE, 'The faces of this prop do not fit its maps: ' + str(spec['size']))
    return found


class _Mesh(track._Mesh):
    def fan(self, corners, uvs, facing):
        """A flat face of any number of corners, given in order round it and bulging nowhere inward."""
        for index in range(1, len(corners) - 1):
            start = len(self.vertices); three = np.asarray([corners[0], corners[index], corners[index + 1]], float)
            normal = np.asarray(facing, float) / np.linalg.norm(facing)
            self.vertices += list(three); self.uvs += [np.asarray(uvs[0], float), np.asarray(uvs[index], float), np.asarray(uvs[index + 1], float)]; self.normals += [normal] * 3
            forward = np.cross(three[1] - three[0], three[2] - three[0]) @ normal > 0
            self.faces += [[start, start + 1, start + 2] if forward else [start, start + 2, start + 1]]


def mesh(spec):
    """(vertices, normals, uvs, faces) of the prop, centred on x = y = 0 and standing on z = 0. Each face is flat, its
    corners its own, but round a slab's front edge, which is smooth. The floor is left out: nothing sees it."""
    length, depth, height = spec['size']; rows = bands(spec); made = _Mesh(); x0, x1, back = -length / 2, length / 2, depth / 2
    v = lambda band, across: (rows[band][0] + INSET + across * (rows[band][1] - rows[band][0] - 2 * INSET)) / SIZE
    if spec['shape'] == 'slab':
        rounded = spec.get('round', 0.0); points, up = profile(depth, height, rounded)
        facing = lambda one, two: (0.0, -(two[1] - one[1]), two[0] - one[0])  # square to a piece of the profile, outward
        for one, two in zip(points, points[1:]):  # the front, from the ground up: the band's foot (1) to its top (0)
            made.quad([(x0, one[0], one[1]), (x1, one[0], one[1]), (x1, two[0], two[1]), (x0, two[0], two[1])],
                      [(0.0, v('front', 1 - one[2] / up)), (1.0, v('front', 1 - one[2] / up)), (1.0, v('front', 1 - two[2] / up)), (0.0, v('front', 1 - two[2] / up))], facing(one, two))
        edge = points[-1][0]  # the top, from the front edge (the band's foot) to the back (its top)
        made.quad([(x0, edge, height), (x1, edge, height), (x1, back, height), (x0, back, height)], [(0.0, v('top', 1.0)), (1.0, v('top', 1.0)), (1.0, v('top', 0.0)), (0.0, v('top', 0.0))], (0, 0, 1))
        outline = [(y, z) for y, z, _ in points] + [(back, height), (back, 0.0)]
    else:
        front = -depth / 2
        made.quad([(x0, front, 0.0), (x1, front, 0.0), (x1, front, height), (x0, front, height)], [(0.0, v('front', 1.0)), (1.0, v('front', 1.0)), (1.0, v('front', 0.0)), (0.0, v('front', 0.0))], (0, -1, 0))
        made.quad([(x0, front, height), (x1, front, height), (x1, back, height), (x0, back, height)], [(0.0, v('plain', 1.0)), (1.0, v('plain', 1.0)), (1.0, v('plain', 0.0)), (0.0, v('plain', 0.0))], (0, 0, 1))
        outline = [(front, 0.0), (front, height), (back, height), (back, 0.0)]
    made.quad([(x1, back, 0.0), (x0, back, 0.0), (x0, back, height), (x1, back, height)], [(0.0, v('plain', 1.0)), (1.0, v('plain', 1.0)), (1.0, v('plain', 0.0)), (0.0, v('plain', 0.0))], (0, 1, 0))
    span = min(depth / length, 1.0)  # an end takes as much of the plain band as it is deep
    for x, side in ((x0, -1), (x1, 1)):
        made.fan([(x, y, z) for y, z in outline], [((y + depth / 2) / depth * span, v('plain', 1 - z / height)) for y, z in outline], (side, 0, 0))
    vertices, normals, uvs, faces = made.arrays()  # laid out above with the front at -y; turned half round to the kit's front
    return vertices * [-1.0, -1.0, 1.0], normals * [-1.0, -1.0, 1.0], uvs, faces


def _blurred(picture, radius):
    from PIL import Image, ImageFilter
    return np.asarray(Image.fromarray((picture.clip(0, 1) * 255).round().astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius)), float) / 255


def maps(spec, image, name='prop'):
    """{base_color, metallic, roughness, normal} of the prop as SIZE-square arrays (0-1; colour and normal RGB): each
    shown face pulled out of `image`, the plain band a blurred, greyed front with the front's grain, and a shallow
    normal map from the colour's light and dark."""
    from PIL import Image
    rows = bands(spec); colour = np.zeros((SIZE, SIZE, 3))
    ground = Image.fromarray((~local.subject(image)).astype(np.uint8) * 255, 'L')
    for face in rows:
        if face != 'plain':
            top, bottom = rows[face]; colour[top:bottom] = rectify(image, spec[face], SIZE, bottom - top)
            # A corner set past the prop's edge paints the picture's background along that face: a white sliver.
            past = float((rectify(ground, spec[face], SIZE, bottom - top)[..., 0] > 0.5).mean())
            require(past <= BACKGROUND, f"{name}: the {face} face reaches past the prop into the picture's background ({past:.1%} of it); move its corners in")
    # The plain band: the front blurred until nothing drawn on it can be read, most of its colour taken out, and grain
    # as strong as the front's put on it. The grain is noise, not the front's own: a painted panel's lettering showed
    # through its back as a ghost under a lighter blur, and embossed under its own grain.
    top, bottom = rows['front']; front = colour[top:bottom]; soft = _blurred(front, SIZE // 8); rng = np.random.default_rng(0)
    rough = float((front.mean(axis=2) - _blurred(front, 4).mean(axis=2)).std())
    grain = rough * (0.7 * track._noise(len(front), SIZE, rng, 2) + 0.7 * track._noise(len(front), SIZE, rng, 9))
    grey = soft.mean(axis=2, keepdims=True); plain = (0.3 * soft + 0.7 * grey) * 0.9 + grain[..., None]
    # From the front's lower two thirds: its top third is a slab's lit front edge, and a bright line along every hidden face.
    top, bottom = rows['plain']; pick = np.linspace(len(plain) // 3, len(plain) - 1, bottom - top).round().astype(int); colour[top:bottom] = plain[pick]
    light = colour.mean(axis=2); height = light - _blurred(np.repeat(light[..., None], 3, 2), 6).mean(axis=2)
    strength = float(spec.get('relief', 2.0))
    normal = np.stack([-(np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength, (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength, np.ones_like(height)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    return {'base_color': colour.clip(0, 1), 'metallic': np.zeros((SIZE, SIZE)), 'roughness': np.full((SIZE, SIZE), float(spec.get('roughness', 0.9))), 'normal': normal * 0.5 + 0.5}


def check(name, spec):
    require(isinstance(spec, dict) and spec.get('shape') in SHAPES, f'{name}: a built prop is one of {SHAPES}')
    size = spec.get('size')
    require(isinstance(size, list) and len(size) == 3 and all(type(one) in (int, float) and 0.01 <= one <= 40 for one in size), f'{name}: size is [length, depth, height] in metres')
    faces = ('top', 'front') if spec['shape'] == 'slab' else ('front',)
    known = {'shape', 'size', 'reference', 'roughness', 'relief', 'of', *faces, *(('round',) if spec['shape'] == 'slab' else ())}
    require(not set(spec) - known, f'{name}: unknown keys {sorted(set(spec) - known)}')
    require(isinstance(spec.get('reference'), str) and Path(spec['reference']).name == spec['reference'], f'{name}: reference is the file name of its picture')
    # In a built set that names no `set` of its own, the sheet's prop this one makes (`reference.register`).
    require('of' not in spec or isinstance(spec['of'], str) and len(spec['of'].split('/')) == 2 and all(spec['of'].split('/')), f'{name}: of is the <sheet>/<prop> it makes')
    require(all(name_ in spec for name_ in faces), f'{name}: a {spec["shape"]} states the corners of {faces}')
    rounded = spec.get('round', 0.0)
    require(type(rounded) in (int, float) and 0 <= rounded <= min(size[1], size[2]) / 2, f'{name}: the rounded edge is at most half the depth and half the height')
    roughness, relief = spec.get('roughness', 0.9), spec.get('relief', 2.0)
    require(type(roughness) in (int, float) and type(relief) in (int, float) and 0 <= roughness <= 1 and 0 <= relief <= 20, f'{name}: roughness is 0-1 and relief 0-20')


def build(name, spec, references, output):
    """Write the prop into the fresh folder `output`: model.glb, its maps as `texture_0_<map>.png` (`local.MAPS`) and
    built.json, which records its measures, its reference's hash and each file's. Returns that record."""
    from PIL import Image
    check(name, spec); source = Path(references) / spec['reference']
    require(source.is_file(), 'Reference missing: ' + str(source))
    with Image.open(source) as image, fresh(output) as folder:
        track.write_glb(folder / 'model.glb', *mesh(spec))
        for kind, picture in maps(spec, image, name).items():
            require(kind in local.MAPS, 'An unknown map: ' + kind)
            Image.fromarray((picture * 255).round().astype(np.uint8)).save(folder / f'texture_0_{kind}.png')
        record = {'schemaVersion': 1, 'kind': 'envkit-built', 'prop': name, **spec,
                  'referenceSha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                  'files': {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(folder.iterdir())}}
        (folder / 'built.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8')
    return record
