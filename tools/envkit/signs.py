"""Signs built here, not generated (user, 2026-12-10: signs are the first prop family built in code): a sign is a box
whose face is its reference picture, on the mount its sheet draws. Nothing is lettered here: the face is pulled square
out of the sign's chosen reference (`built.rectify`) from the four corners the set states, so the name, the emblem and
the wear are the redrawn sheet's.

A sign is a prop of the signs' built set (`sets/signs-built.json`, one file for every sheet, each sign naming the
sheet's prop it makes as `of`) with `"shape": "sign"`, and `envkit built` writes it as it writes a slab or a panel: a model folder (model.glb, its four maps and built.json) that a game set reads by
`"source": "built/<name>"`. built.json states what the game set copies: the model's `height` and its `lit` boxes.

Measures are in metres in the game's frame: x along the sign, y from its back (-) to its front (+), z up. The model
stands on z = 0, centred over the origin by its bounds, as a conversion stands every model (`convert.stand`): a lamp
bar or an arm moves the panel off the middle, and the lit boxes are stated from that same origin (`origin`). What
holds the panel (`mount`):

- `wall`: nothing; the game set lifts it to where it hangs. Its back is plain.
- `ground`: it stands on the ground, or on a `base` (a plinth, [width, depth, height]), whose front and back show
  the part of the picture inside `foot` where the set states those corners, and steel where it does not.
- `posts`: a post at each end, from the ground to its top.
- `pole`: one pole under its middle.
- `feet`: two legs under it, each on a foot that lies across it.
- `arm`: it hangs under an arm that reaches out from a wall plate at -x, and is read from both sides of the arm. It
  has no lamp bar: its hangers rise from the top of the panel, where the bar would lie.

A face lies within the sign in its picture: one that reaches the picture's background is refused, unless the set
says `"backing": true` for panels that hang apart on one plate or for a panel with a shaped outline. There the
background within the face is painted the set's `steel`, the plate they are on. The corners are those of the flat
face as the picture draws it, at whatever angle: a face whose lines lean is refused (`lean`), unless the set says
`"slant": true` for a design that is itself diagonal.

Every mount but `wall` shows the picture on both faces unless the set says `"double": false`. Each face reads the
right way round to whoever faces it, so an arrow on the back points the other way in the world than the one on the
front: a sign that points somewhere has one face."""
import hashlib
import json
from pathlib import Path

import numpy as np

from . import built, fresh, local, require, track

SIZE = built.SIZE
# Rows kept off each edge of a band, filled with the band's own edge rows: two pixels hold at full size only, and the
# third smaller copy of the maps already mixed a plinth's picture into the face's foot and the lamp's light into the steel.
# A picture keeps as many columns off each side of the maps, filled with its own edge columns: the maps repeat, and its
# left edge would otherwise take its right edge's colour.
GUTTER = 8
MOUNTS = ('wall', 'ground', 'posts', 'pole', 'feet', 'arm')
LIT = ('face', 'screen', 'neon')
# The maps from the top: the face, the front of the plinth where the set states it (`foot`), the plain band (the
# panel's edges and a single-faced sign's back), the steel of posts, arms and plinths, and the lamp's light. Shares of
# the maps' rows.
BANDS = (('front', 0.68), ('foot', 0.1), ('plain', 0.1), ('steel', 0.09), ('lamp', 0.03))
STEEL = (52, 54, 58)
LAMP = (255, 214, 150)
POST = 0.08  # how thick a post, pole, leg or arm is
SIDES = 8  # faces round one
CLEAR = {'posts': 0.6, 'pole': 2.2, 'feet': 0.35}  # the mounts that hold the panel clear of the ground, and by how much where the set does not say
HANG = 0.1  # between an arm and the top of the panel under it
REACH = 0.25  # between a wall plate and the near end of the panel on its arm
LAMP_BAR = (0.8, 0.14, 0.05)  # a lamp bar's share of the panel's width, its reach out of the face and its height
BACKING = 0.35  # the most of a face that a backing plate may show, where the picture has none of the sign
NEON = {'saturation': 0.5, 'value': 0.5}  # what of a neon sign's face is light: its bright, coloured tubes
# The least of a neon sign's face that is such tubes. The NeoNET pylon was stated neon for its pale emblem and white
# lettering: 0.2% of its face was vivid, and it stood dark in the game by night (2026-12-11). Such a sign is lit as a face.
NEON_LEAST = 0.02
# A face is level where its corners are the true corners of the sign's flat face. Most references are drawn at an angle,
# and corners stated as a rough rectangle left the lettering of some forty signs sloping in the game (user, 2026-12-11:
# "as if the texture from the angled reference image was applied directly to a flat face"). A face whose lines lean
# LEAN degrees or more, and read LEAN_GAIN times sharper once levelled, is refused; `slant` says the lean is the design's.
LEAN, LEAN_GAIN = 1.0, 1.08
LEAN_MOST = 10.0  # the steepest lean looked for, in degrees: a lean past 5, the first limit, sharpened too little there to be told
LEAN_SHORT, LEAN_LONG, LEAN_LEAST = 160, 1600, 24  # pixels a face is read at: its short side, the most of its long side, and the least short side read
FACE = {'gain': 0.4}  # a lit panel's whole face, dimmed: at full strength its picture washes out by night
# A screen's whole face at full strength: a dark screen of small type (the Union Station departures board) lit as a
# face was all but dark in the game by night (2026-12-11), and a device's screen glows (user, 2026-11-10).
SCREEN = {}
SKIN = 0.02  # how far a lit box stands out of the face it lights
HAIR = 0.002  # how far it reaches into the sign behind that face
EDGE = 0.0005  # how far it stops short of the face's foot and top, under a texel: what meets the face there (a plinth's top, a leg's cap, a lamp bar) lies on the bound itself


def bands():
    """{band: (first row, row after its last)} of a sign's maps."""
    found, row = {}, 0
    for name, share in BANDS:
        rows = int(SIZE * share); found[name] = (row, row + rows); row += rows
    found[BANDS[-1][0]] = (found[BANDS[-1][0]][0], SIZE)  # the last band takes the rows the shares leave: none is left black
    return found


def check(name, spec):
    number = lambda value, low, high: type(value) in (int, float) and low <= value <= high
    require(isinstance(spec, dict) and spec.get('shape') == 'sign' and spec.get('mount') in MOUNTS, f'{name}: a sign states its mount, one of {MOUNTS}')
    mount = spec['mount']
    known = {'shape', 'mount', 'size', 'reference', 'front', 'double', 'lit', 'lamp', 'steel', 'roughness', 'relief', 'of', 'backing', 'slant',
             *(('clear',) if mount in CLEAR else ()), *(('post',) if mount in CLEAR or mount == 'arm' else ()), *(('base', 'foot') if mount == 'ground' else ())}
    require(not set(spec) - known, f'{name}: unknown keys for a sign on {mount}: {sorted(set(spec) - known)}')
    size = spec.get('size')
    require(isinstance(size, list) and len(size) == 3 and number(size[0], 0.1, 20) and number(size[1], 0.01, 2) and number(size[2], 0.1, 20),
            f'{name}: size is the panel\'s [width, depth, height] in metres')
    require(isinstance(spec.get('reference'), str) and Path(spec['reference']).name == spec['reference'], f'{name}: reference is the file name of its picture')
    corners = lambda value: isinstance(value, list) and len(value) == 4 and all(isinstance(one, list) and len(one) == 2 and all(number(part, 0, 1) for part in one) for one in value)
    require(corners(spec.get('front')), f'{name}: a sign states the four corners of its front, each [x, y] as fractions of the picture')
    require('foot' not in spec or corners(spec['foot']), f'{name}: foot is the four corners of the front of the plinth, each [x, y] as fractions of the picture')
    require('of' not in spec or isinstance(spec['of'], str) and len(spec['of'].split('/')) == 2 and all(spec['of'].split('/')), f'{name}: of is the <sheet>/<prop> the sign makes')
    require(all(type(spec.get(key, False)) is bool for key in ('double', 'lamp', 'backing', 'slant')), f'{name}: double, lamp, backing and slant are true or false')
    require(mount != 'wall' or not spec.get('double', False), f'{name}: a sign on a wall has one face')
    require(mount != 'arm' or not spec.get('lamp', False), f'{name}: a sign on an arm has no lamp bar: its hangers rise where the bar would lie')
    require(spec.get('lit') in (None, *LIT), f'{name}: lit is one of {LIT}, or left out for a sign that is not lit')
    post = spec.get('post', POST)
    require(number(post, 0.02, 0.5) and number(spec.get('clear', 0), 0, 12), f'{name}: post is 0.02 to 0.5 metres and clear 0 to 12')
    require(mount != 'posts' and mount != 'feet' or post <= size[0] / 4, f'{name}: its posts are too thick for its width')
    clear = spec.get('clear', CLEAR.get(mount, 0.0))
    require(mount != 'pole' or clear > 0, f'{name}: a sign on a pole is clear of the ground')
    require(mount != 'feet' or clear >= post, f'{name}: a sign on feet is clear of the ground by its feet at least: clear {clear}, post {post}')
    base = spec.get('base')
    require(base is None or isinstance(base, list) and len(base) == 3 and all(number(one, 0.05, 20) for one in base) and base[0] >= size[0] and base[1] >= size[1],
            f'{name}: base is the plinth\'s [width, depth, height], no smaller than the panel that stands on it')
    require('foot' not in spec or base is not None, f'{name}: foot is the corners of the front of the plinth, and needs a base')
    steel = spec.get('steel', list(STEEL))
    require(isinstance(steel, list) and len(steel) == 3 and all(type(one) is int and 0 <= one <= 255 for one in steel), f'{name}: steel is a colour, [red, green, blue] of 0-255')
    require(number(spec.get('roughness', 0.9), 0, 1) and number(spec.get('relief', 2.0), 0, 20), f'{name}: roughness is 0-1 and relief 0-20')


def layout(spec):
    """Where a sign's parts are: {panel: (low corner, high corner), boxes: [(low, high, band, floor)], tubes: [(from,
    to, radius)], lamp: (low, high) or None, low, height}. A box's `floor` says whether its underside is seen; `low` is
    the height of the lowest part as laid out here, which `mesh` and `lit` set to 0."""
    width, depth, tall = spec['size']; mount = spec['mount']; post = spec.get('post', POST)
    clear = spec.get('clear', CLEAR.get(mount, 0.0)); boxes = []
    foot = clear + (spec['base'][2] if spec.get('base') else 0.0)
    if mount == 'ground' and spec.get('base'):
        wide, deep, high = spec['base']; boxes.append(((-wide / 2, -deep / 2, 0.0), (wide / 2, deep / 2, high), 'foot' if 'foot' in spec else 'steel', False))
    tubes = []  # (from, to, radius): round, as the sheets draw them (user, 2026-11-17, of the fences: "better than a square pole")
    if mount == 'posts':
        for side in (-1, 1):
            middle = side * (width + post) / 2
            tubes.append(((middle, 0.0, 0.0), (middle, 0.0, foot + tall + post / 2), post / 2))
            boxes.append(((middle - 1.25 * post, -1.25 * post, 0.0), (middle + 1.25 * post, 1.25 * post, post / 4), 'steel', False))  # its foot plate
    if mount == 'pole':
        tubes.append(((0.0, 0.0, 0.0), (0.0, 0.0, foot), post / 2))
        boxes.append(((-1.25 * post, -1.25 * post, 0.0), (1.25 * post, 1.25 * post, post / 4), 'steel', False))
    if mount == 'feet':
        reach = max(4 * depth, 0.4)
        for side in (-1, 1):
            middle = side * width * 0.35
            tubes.append(((middle, 0.0, post / 2), (middle, 0.0, foot), post / 2))
            boxes.append(((middle - post / 2, -reach / 2, 0.0), (middle + post / 2, reach / 2, post / 2), 'steel', False))
    top = foot + tall
    if mount == 'arm':
        wall = -width / 2 - REACH; over = top + HANG + post
        tubes.append(((wall, 0.0, top + HANG + post / 2), (width / 2, 0.0, top + HANG + post / 2), post / 2))  # the arm
        boxes.append(((wall, -1.5 * post, top + HANG - 2 * post), (wall + post / 3, 1.5 * post, over + 2 * post), 'steel', True))  # the wall plate
        for side in (-1, 1):  # the two hangers
            middle = side * width * 0.35
            tubes.append(((middle, 0.0, foot + tall), (middle, 0.0, top + HANG + post / 2), post / 4))
    lamp = None
    if spec.get('lamp'):
        share, reach, high = LAMP_BAR
        lamp = ((-width * share / 2, depth / 2, foot + tall), (width * share / 2, depth / 2 + reach, foot + tall + high))
        boxes.append((lamp[0], lamp[1], 'steel', False))
    low = min([foot] + [box[0][2] for box in boxes] + [min(start[2], end[2]) - (radius if start[2] == end[2] else 0) for start, end, radius in tubes])
    top = max([top] + [box[1][2] for box in boxes] + [max(start[2], end[2]) + (radius if start[2] == end[2] else 0) for start, end, radius in tubes])
    return {'panel': ((-width / 2, -depth / 2, foot), (width / 2, depth / 2, foot + tall)), 'boxes': boxes, 'tubes': tubes, 'lamp': lamp, 'low': low, 'height': top - low}


def double(spec):
    return spec.get('double', spec['mount'] != 'wall')


def _shape(spec):
    """(vertices, normals, uvs, faces) of the sign as `layout` places it: the panel centred on x = y = 0. Each face is
    flat and its corners its own, but round a tube. The picture's left is on the left of someone facing the front (+y),
    and on a second face it reads the right way round too."""
    rows = bands(); made = built._Mesh(); parts = layout(spec)
    v = lambda band, across: (rows[band][0] + GUTTER + across * (rows[band][1] - rows[band][0] - 2 * GUTTER)) / SIZE
    left, right = GUTTER / SIZE, 1 - GUTTER / SIZE  # a picture's sides in the maps

    def box(low, high, band, floor=True, faces='xyz', lit=None):
        (x0, y0, z0), (x1, y1, z1) = low, high
        span = lambda length: min(length / 2.0, 1.0)  # a plain face takes two metres of its band's length at most
        if 'y' in faces:  # a plinth's front and back show its picture whole; its other faces are steel
            start, end = (left, right) if band == 'foot' else (0.0, span(x1 - x0))
            shown = [(start, v(band, 1.0)), (end, v(band, 1.0)), (end, v(band, 0.0)), (start, v(band, 0.0))]
            made.quad([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], shown, (0, 1, 0))
            made.quad([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], shown, (0, -1, 0))
        band = 'steel' if band == 'foot' else band
        strip = lambda length: [(0.0, v(band, 1.0)), (span(length), v(band, 1.0)), (span(length), v(band, 0.0)), (0.0, v(band, 0.0))]
        if 'x' in faces:
            made.quad([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], strip(y1 - y0), (1, 0, 0))
            made.quad([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], strip(y1 - y0), (-1, 0, 0))
        if 'z' in faces:
            made.quad([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], strip(x1 - x0), (0, 0, 1))
            if floor:
                under = lit or band
                made.quad([(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)],
                          [(0.0, v(under, 1.0)), (span(x1 - x0), v(under, 1.0)), (span(x1 - x0), v(under, 0.0)), (0.0, v(under, 0.0))], (0, 0, -1))

    def tube(start, end, radius):
        """A round bar of SIDES faces from `start` to `end`, smooth round it and capped at both ends."""
        start, end = np.asarray(start, float), np.asarray(end, float); along = (end - start) / np.linalg.norm(end - start)
        one = np.cross(along, (0.0, 1.0, 0.0) if abs(along[1]) < 0.9 else (1.0, 0.0, 0.0)); one /= np.linalg.norm(one); two = np.cross(along, one)
        ring = [np.cos(angle) * one + np.sin(angle) * two for angle in np.linspace(0, 2 * np.pi, SIDES + 1)]
        length = min(float(np.linalg.norm(end - start)) / 2.0, 1.0); first = len(made.vertices)
        for index, out in enumerate(ring):  # a seam's two columns share a place and not a place in the maps
            for point, u in ((start, 0.0), (end, length)):
                made.vertices.append(point + radius * out); made.normals.append(out); made.uvs.append(np.array([u, v('steel', index / SIDES)]))
        for index in range(SIDES):
            a, b, c, d = first + 2 * index, first + 2 * index + 1, first + 2 * index + 3, first + 2 * index + 2
            made.faces += [[a, d, c], [a, c, b]]
        for point, facing in ((start, -along), (end, along)):
            made.fan([point + radius * out for out in ring[:-1]], [(0.5 * length, v('steel', 0.5))] * SIDES, facing)

    (x0, y0, z0), (x1, y1, z1) = parts['panel']
    picture = [(left, v('front', 1.0)), (right, v('front', 1.0)), (right, v('front', 0.0)), (left, v('front', 0.0))]
    made.quad([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], picture, (0, 1, 0))
    back = picture if double(spec) else [(0.0, v('plain', 1.0)), (min((x1 - x0) / 2.0, 1.0), v('plain', 1.0)), (min((x1 - x0) / 2.0, 1.0), v('plain', 0.0)), (0.0, v('plain', 0.0))]
    made.quad([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], back, (0, -1, 0))
    box((x0, y0, z0), (x1, y1, z1), 'plain', floor=z0 - parts['low'] > 1e-9 or spec['mount'] in ('wall', 'arm'), faces='xz')
    for low, high, band, floor in parts['boxes']:
        box(low, high, band, floor=floor or low == (parts['lamp'] or [None])[0], lit='lamp' if low == (parts['lamp'] or [None])[0] else None)
    for start, end, radius in parts['tubes']:
        tube(start, end, radius)
    return made.arrays()


def origin(spec):
    """Where the finished model's origin lies in `layout`'s frame: under the middle of its bounds, at its lowest part.
    A conversion stands a model so (`convert.stand`), whatever the builder centred it on; built on its panel, a sign
    with a lamp bar came out 7 cm behind its lit boxes and was refused, and one on an arm 14 cm beside them."""
    vertices = _shape(spec)[0]; low, high = vertices.min(0), vertices.max(0)
    return np.array([(low[0] + high[0]) / 2, (low[1] + high[1]) / 2, low[2]])


def mesh(spec):
    """(vertices, normals, uvs, faces) of the sign, standing on z = 0 and centred over the origin by its bounds."""
    vertices, normals, uvs, faces = _shape(spec)
    return vertices - origin(spec), normals, uvs, faces


def lit(spec):
    """The lit boxes of the sign as it is built, as a game set states them: the picture where the set says it is lit
    (the whole face of a lit panel or a screen, the bright tubes of a neon sign), and the light under its lamp bar. A box holds
    every texel within it, its bounds too, so each stops short of what meets the picture: a box to the panel's very
    edges lit its plain edges and the top of its plinth, and a lamp's box that began on the face lit the strip of the
    picture under the bar. The boxes are on the model as `mesh` gives it,
    from `origin`."""
    parts = layout(spec); found = []; shift = origin(spec)
    (x0, y0, z0), (x1, y1, z1) = parts['panel']
    if spec.get('lit'):
        how = {'neon': NEON, 'screen': SCREEN}.get(spec['lit'], FACE)
        # Two faces show one picture, and a conversion gives each texel of it to one of them (`glow.position_map`): a box
        # on the other face held nothing and was refused. So one box takes in both, through the panel, and stops short
        # of its ends as of its foot and top: the plain edges between the faces lie on those bounds.
        if double(spec):
            found.append({'part': 'both faces', 'box': [[x0 + EDGE, y0 - SKIN, z0 + EDGE], [x1 - EDGE, y1 + SKIN, z1 - EDGE]], **how})
        else:
            found.append({'part': 'face', 'box': [[x0 + EDGE, y1 - HAIR, z0 + EDGE], [x1 - EDGE, y1 + SKIN, z1 - EDGE]], **how})
    if parts['lamp']:
        low, high = parts['lamp']; edge = 2 * HAIR  # inside the bar's outline and in front of the face
        found.append({'part': 'lamp bar, the light under it', 'box': [[low[0] + edge, low[1] + edge, low[2] - SKIN], [high[0] - edge, high[1] - edge, low[2] + HAIR]]})
    return [{**part, 'box': [[round(float(value), 4) for value in np.asarray(corner, float) - shift] for corner in part['box']]} for part in found]


def lean(face, shape=None):
    """(degrees, gain): how far the lines across a face pulled square (an (h, w, 3) array, 0-1) lean off level, and how
    many times sharper its rows read once that lean is taken out. `shape` is the face's width over its height on the
    sign: the maps hold every face in one band, and a lean read in that band is not the lean on a tall or a wide
    sign. The middle of the face is read, where its lettering is: a slanted letter shape does not lean a line of
    text, so italics read level. Its upper and lower halves are read as well, and the worst of the three is given: a
    picture drawn at an angle and cut as a rectangle leans one way at its top and the other at its foot, and the two
    cancel across the whole. A part with no lines across it (a plain board)
    leans nothing, and so does a face too thin to read."""
    from PIL import Image
    grey = Image.fromarray((np.asarray(face, float).mean(axis=2).clip(0, 1) * 255).astype(np.uint8))
    shape = grey.width / grey.height if shape is None else float(shape)
    # Its short side at LEAN_SHORT pixels, where a line of lettering is a few rows: at 320 on the long side a wide wall
    # sign was 55 rows tall. The long side stops at LEAN_LONG, and a strip then under LEAN_LEAST on its short side is not read.
    wide = shape >= 1; long = min(LEAN_LONG, round(LEAN_SHORT * (shape if wide else 1 / shape))); short = round(long / (shape if wide else 1 / shape))
    if short < LEAN_LEAST:
        return 0.0, 1.0
    width, height = (long, short) if wide else (short, long)
    # A shear moves the ends of the face up and down, by more rows than a wide face keeps clear above and below what
    # is read: the black a shear brings in from outside the picture then blurred every angle but none. So the picture
    # is first padded above and below with its own edge rows, which a shear moves without making a line of them.
    pad = int(np.ceil(width / 2 * np.tan(np.radians(LEAN_MOST)))) + 1
    tall = Image.fromarray(np.pad(np.asarray(grey.resize((width, height), Image.Resampling.BILINEAR)), ((pad, pad), (0, 0)), mode='edge'))
    parts = ((0.15, 0.85), (0.1, 0.55), (0.45, 0.9))

    def sharp(angle):
        """[(how sharply the rows read, how much runs across them)] of the three parts, with the face sheared by `angle`."""
        slope = np.tan(np.radians(angle))
        turned = np.asarray(tall.transform(tall.size, Image.Transform.AFFINE, (1, 0, 0, slope, 1, -slope * width / 2), Image.Resampling.BILINEAR), float)
        found = []
        for low, high in parts:
            part = turned[pad + int(height * low):pad + int(height * high), int(width * 0.1):int(width * 0.9)]; rows = np.abs(np.diff(part, axis=0)).sum(axis=1)
            found.append((float((rows ** 2).sum() * len(rows) / max(rows.sum() ** 2, 1e-9)), float(rows.sum() / max(part.size, 1))))
        return found
    level = sharp(0.0); angles = np.arange(-LEAN_MOST, LEAN_MOST + 0.01, 0.5); found = [sharp(angle) for angle in angles]; worst = (0.0, 1.0)
    for index in range(len(parts)):
        if level[index][1] < 1.0:  # under one grey level a pixel: nothing runs across it
            continue
        best = max(range(len(angles)), key=lambda one: found[one][index][0]); gain = found[best][index][0] / level[index][0]
        if gain >= LEAN_GAIN and abs(angles[best]) > abs(worst[0]):
            worst = (float(angles[best]), gain)
    return worst


def maps(spec, image, name='sign'):
    """{base_color, metallic, roughness, normal} of the sign as SIZE-square arrays (0-1; colour and normal RGB): its
    face pulled out of `image`, the plain band a blurred, greyed face with the face's grain (as `built.maps` paints
    what a picture hides), the steel band the set's steel with a brushed grain, and the lamp band its light."""
    from PIL import Image
    rows = bands(); colour = np.zeros((SIZE, SIZE, 3)); metallic = np.zeros((SIZE, SIZE)); roughness = np.full((SIZE, SIZE), float(spec.get('roughness', 0.9)))
    ground = Image.fromarray((~local.subject(image)).astype(np.uint8) * 255, 'L')
    for face in ('front', 'foot'):
        if face in spec:  # the face within its gutters, which repeat its edge rows and columns
            top, bottom = rows[face]; across, down = SIZE - 2 * GUTTER, bottom - top - 2 * GUTTER
            shown = built.rectify(image, spec[face], across, down); beyond = built.rectify(ground, spec[face], across, down)[..., 0] > 0.5
            past = float(beyond.mean())
            if spec.get('backing', False):  # panels apart on one plate, or a shaped panel: the plate shows where the picture has none
                require(past <= BACKING, f"{name}: the {face} face is mostly the picture's background ({past:.1%} of it); backing is for the gaps of a sign, not for a face that misses it")
                shown[beyond] = np.asarray(spec.get('steel', STEEL), float) / 255
            else:
                require(past <= built.BACKGROUND, f"{name}: the {face} face reaches past the sign into the picture's background ({past:.1%} of it); move its corners in, or state backing")
            if face == 'front' and not spec.get('slant', False):
                degrees, gain = lean(shown, spec['size'][0] / spec['size'][2])
                require(abs(degrees) < LEAN, f"{name}: the lines of its face lean {degrees:+.1f} degrees: its corners are not the corners of the sign's "
                        'flat face in a picture drawn at an angle. State the true corners, or slant where the design itself is diagonal')
            colour[top:bottom] = np.pad(shown, ((GUTTER, GUTTER), (GUTTER, GUTTER), (0, 0)), mode='edge')
    top, bottom = rows['front']; front = colour[top + GUTTER:bottom - GUTTER].copy()
    if 'foot' not in spec:  # the band under the face is not shown: it repeats the face's last row
        colour[rows['foot'][0]:rows['foot'][1]] = front[-1]
    soft = built._blurred(front, SIZE // 8); rng = np.random.default_rng(0)
    rough = float((front.mean(axis=2) - built._blurred(front, 4).mean(axis=2)).std())
    grain = rough * (0.7 * track._noise(len(front), SIZE, rng, 2) + 0.7 * track._noise(len(front), SIZE, rng, 9))
    grey = soft.mean(axis=2, keepdims=True); plain = (0.3 * soft + 0.7 * grey) * 0.9 + grain[..., None]
    top, bottom = rows['plain']; colour[top:bottom] = plain[np.linspace(0, len(plain) - 1, bottom - top).round().astype(int)]
    top, bottom = rows['steel']; steel = np.asarray(spec.get('steel', STEEL), float) / 255
    brushed = 0.02 * track._noise(bottom - top, SIZE, rng, 2, 40) + 0.015 * track._noise(bottom - top, SIZE, rng, 12)
    colour[top:bottom] = steel + brushed[..., None]; metallic[top:bottom] = 0.8; roughness[top:bottom] = 0.55
    top, bottom = rows['lamp']; colour[top:bottom] = np.asarray(LAMP, float) / 255; roughness[top:bottom] = 0.4
    if spec.get('lit') == 'neon':
        top, bottom = rows['front']; face = colour[top:bottom].clip(0, 1); brightest = face.max(-1)
        tubes = float((((brightest - face.min(-1)) / np.maximum(brightest, 1e-6) >= NEON['saturation']) & (brightest >= NEON['value'])).mean())
        require(tubes >= NEON_LEAST, f"{name}: lit as neon, but only {tubes:.1%} of its face is bright and coloured, so it would stand dark by night; "
                                     'a pale or white-lettered sign is lit as a face')
    colour = colour.clip(0, 1); light = colour.mean(axis=2); height = light - built._blurred(np.repeat(light[..., None], 3, 2), 6).mean(axis=2)
    height[rows['lamp'][0]:] = 0  # the lamp's light is flat
    strength = float(spec.get('relief', 2.0))
    normal = np.stack([-(np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength, (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength, np.ones_like(height)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    return {'base_color': colour, 'metallic': metallic, 'roughness': roughness, 'normal': normal * 0.5 + 0.5}


def build(name, spec, references, output):
    """Write the sign into the fresh folder `output`: model.glb, its maps as `texture_0_<map>.png` (`local.MAPS`) and
    built.json, which records its measures, its `height` and `lit` boxes for the game set (the set's own `lit`, face,
    screen or neon, is kept as `litAs`), its reference's hash and each file's. Returns that record."""
    from PIL import Image
    check(name, spec); source = Path(references) / spec['reference']
    require(source.is_file(), 'Reference missing: ' + str(source))
    with Image.open(source) as image, fresh(output) as folder:
        vertices, normals, uvs, faces = mesh(spec)
        track.write_glb(folder / 'model.glb', vertices, normals, uvs, faces, generator='envkit signs')
        for kind, picture in maps(spec, image, name).items():
            require(kind in local.MAPS, 'An unknown map: ' + kind)
            Image.fromarray((picture * 255).round().astype(np.uint8)).save(folder / f'texture_0_{kind}.png')
        record = {'schemaVersion': 1, 'kind': 'envkit-built', 'prop': name, **spec, **({'litAs': spec['lit']} if 'lit' in spec else {}), 'height': round(float(vertices[:, 2].max()), 4), 'triangles': len(faces), 'lit': lit(spec),
                  'referenceSha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                  'files': {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(folder.iterdir())}}
        (folder / 'built.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8')
    return record
