"""Changes to a prop's drawing before a prop of boxes is built from it (`blocks`).

A drawing is never changed in place: each function returns a new picture and its command writes it beside the one it
was made from under a new name, so the raw reference and every earlier version stay as they were.

`cut` takes the white a drawing leaves between bars, rails, rings and braces out of it. `blocks.build` paints a prop's
faces from the drawing as it is, so that white shipped as pale panels on fourteen props (user, 2026-12-17: "shouldn't
in between the bars be transparent?", then "check for others that should have the transparency treatment that were
missed"). An `open` picture has those gaps see-through (alpha 0) and `blocks` builds them so; a `dark` one has them
painted dark, for the depth of a rack or a shelf, which is not seen through.

`lengthen` draws a prop out downwards between bands of its outline: a curtain's cloth and posts, say, while its rail,
rings, fittings, hem and feet keep their size (user, 2026-12-17: "the curtains aren't tall enough either").
`lengthened` tells the built set's new size and box fronts for it.
"""
import numpy as np
from PIL import Image

from . import local, shapes
from .convert import require

DARK = (27.0, 28.0, 31.0)  # what a gap painted dark is painted, and the colour left under a see-through one
WHITE, NEUTRAL = 222, 14  # the least a gap's texel is in its darkest part (a `-filled` drawing's white is 226), and how far its parts may differ
RIM, RIM_NEUTRAL, RIM_DARK, RIM_LIGHT = 2, 40, 110, 232  # texels round a gap, a bar's own soft edge, darkened by how light they are
KINDS = ('open', 'dark')


def _share(value, what):
    require(isinstance(value, (list, tuple)) and len(value) == 4 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in value)
            and 0 <= value[0] < value[2] <= 1 and 0 <= value[1] < value[3] <= 1, f'{what} is [left, top, right, bottom], shares of the picture from 0 to 1')
    return [float(v) for v in value]


def cut(image, kind='open', regions=None, least=150):
    """(picture, told) with the white gaps of `image` cut out: neutral texels of WHITE and up inside the prop's outline
    (`local.subject`: the drawing's ground is no gap), within `regions` ([[left, top, right, bottom]] as shares of the
    picture; default all of it), in pieces of `least` texels or more, so a highlight or a white label's speck stays.
    kind 'open' returns an RGBA picture with the gaps at alpha 0 over a dark colour; 'dark' an RGB one with them painted
    dark. The soft edge round each gap is darkened by how light it is, so no pale line is left round a bar. `told` is
    {share, pieces, dropped}: the part of the picture cut, its pieces, and the smaller pieces left. What `image` has
    see-through already stays so, whichever kind is asked: a drawing cut in one part and then in another keeps the
    first cut, whose dark texels are no white to find again (review of PR 275, 2026-12-17)."""
    from scipy import ndimage
    require(kind in KINDS, 'A gap is cut ' + ' or '.join(KINDS)); require(isinstance(least, int) and not isinstance(least, bool) and least >= 1, 'least is a number of texels, 1 or more')
    regions = [_share(region, 'A region') for region in (regions or [[0, 0, 1, 1]])]
    was = (np.asarray(image.convert('RGBA').getchannel('A')) < 128) if image.mode in ('RGBA', 'LA') or 'transparency' in image.info else None
    image = image.convert('RGB'); pixels = np.asarray(image).astype(float); high, wide = pixels.shape[:2]
    inside = np.asarray(local.subject(image)); looked = np.zeros((high, wide), bool)
    for left, top, right, bottom in regions:
        looked[int(top * high):int(bottom * high), int(left * wide):int(right * wide)] = True
    spread = pixels.max(2) - pixels.min(2); gap = (spread <= NEUTRAL) & (pixels.min(2) >= WHITE) & inside & looked
    labels, count = ndimage.label(gap); sizes = ndimage.sum(gap, labels, range(1, count + 1)) if count else np.zeros(0)
    gap = np.isin(labels, 1 + np.flatnonzero(sizes >= least))
    rim = ndimage.binary_dilation(gap, iterations=RIM) & ~gap & (spread <= RIM_NEUTRAL) & inside
    share = np.clip((pixels.mean(2) - RIM_DARK) / (RIM_LIGHT - RIM_DARK), 0, 1) * rim; dark = np.array(DARK)
    made = pixels * (1 - share[..., None]) + dark * share[..., None]; made[gap] = dark + np.random.default_rng(0).normal(0, 1.5, (high, wide, 1))[gap]
    made = made.clip(0, 255).round().astype(np.uint8); told = {'share': round(float(gap.mean()), 4), 'pieces': int((sizes >= least).sum()), 'dropped': int((sizes < least).sum())}
    kept = was if was is not None and was.any() else None
    if kind == 'open' or kept is not None:
        through = (gap if kind == 'open' else np.zeros_like(gap)) | (kept if kept is not None else False)
        return Image.fromarray(np.dstack([made, np.where(through, 0, 255).astype(np.uint8)]), 'RGBA'), told
    return Image.fromarray(made, 'RGB'), told


def _bands(bands):
    require(isinstance(bands, (list, tuple)) and bands and all(isinstance(band, (list, tuple)) and len(band) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in band)
                                                                 for band in bands), 'Bands are [[top, bottom]], shares of the prop\'s outline from its top')
    bands = [[float(a), float(b)] for a, b in bands]; edges = [edge for band in bands for edge in band]
    require(all(0 <= a < b <= 1 for a, b in bands) and edges == sorted(edges), 'Each band runs from its top down to its bottom within 0 to 1, and the bands follow one another without overlapping')
    return bands


def lengthened(spec, bands, height):
    """{grow, size, fronts, height} of a prop of boxes `spec` (`blocks`) drawn out to stand `height` metres, measured
    over its boxes: `grow` is what each band's height is multiplied by, `size` the prop's new measures, `fronts` each
    box's front in the new outline, top to bottom as before. The boxes must reach from above the first band to below
    the last, so what is drawn out lies between them."""
    odd = [index for index, block in enumerate(spec['blocks']) if shapes.shaped(block)]
    require(not odd, f'Only plain boxes are drawn out: block {", ".join(map(str, odd))} is an outline, a turned solid or a pipe, whose shape would be drawn out with it. Draw the prop at its new height instead')
    bands = _bands(bands); high = float(spec['size'][2]); fronts = [block['front'] for block in spec['blocks']]
    top, bottom = min(front[1] for front in fronts), max(front[3] for front in fronts)
    require(top <= bands[0][0] and bottom >= bands[-1][1], 'The bands lie within the prop\'s boxes, top to bottom')
    added = float(height) - (bottom - top) * high
    require(added > 0, f'The prop stands {(bottom - top) * high:.3f} metres already: lengthening draws it out, to more than that')
    grow = 1 + (added / high) / sum(b - a for a, b in bands)

    def moved(share):  # where a share of the old outline lies in the new one
        return (share + sum((min(share, b) - a) * (grow - 1) for a, b in bands if share > a)) / (1 + added / high)
    boxes = [[front[0], round(moved(front[1]), 4), front[2], round(moved(front[3]), 4)] for front in fronts]
    return {'grow': round(grow, 4), 'size': [spec['size'][0], spec['size'][1], round(high + added, 4)], 'fronts': boxes,
            'height': round((max(box[3] for box in boxes) - min(box[1] for box in boxes)) * (high + added), 4)}


def outline(image, corners=None):
    """(first row, rows) of what a picture shows of an elevation, as `blocks` takes it: between the corners the
    elevation states (shares of the picture; top left, top right, bottom right, bottom left), or the rows of the
    picture's subject. Stated corners are a level box here: a leaning one has no rows to draw out between."""
    if corners is None:
        rows = np.flatnonzero(np.asarray(local.subject(image.convert('RGB'))).any(axis=1)); require(len(rows), 'The picture shows nothing on its ground')
        return int(rows[0]), int(rows[-1]) + 1 - int(rows[0])
    quad = np.asarray(corners, float)
    require(quad.shape == (4, 2) and abs(quad[0, 1] - quad[1, 1]) < 1e-6 and abs(quad[2, 1] - quad[3, 1]) < 1e-6 and quad[2, 1] > quad[0, 1],
            'An elevation with stated corners is lengthened where they are a level box (top left, top right, bottom right, bottom left)')
    first, last = round(float(quad[0, 1]) * image.height), round(float(quad[2, 1]) * image.height); require(last > first, 'The stated corners hold no row of the picture')
    return first, last - first


def lengthened_corners(corners, was, now):
    """An elevation's stated corners in the lengthened picture, `was` and `now` the picture's height in texels before
    and after: the top where it was, the bottom lower by what was added, each as a share of the new height. Stretching
    changes the picture's height, so the old shares would name other rows (review of PR 275, 2026-12-17)."""
    quad = np.asarray(corners, float); lower = [0.0, 0.0, float(now - was), float(now - was)]
    return [[round(float(x), 4), round((float(y) * was + add) / now, 4)] for (x, y), add in zip(quad, lower)]


def lengthen(image, bands, grow, corners=None):
    """`image` with each band of its outline's height (`outline`: the rows of its subject, or of the elevation's stated
    `corners`) drawn out `grow` times and the rest at its size. Colour is drawn out smoothly and see-through gaps by
    their nearest texel, so none comes out half see-through; a picture with no alpha channel gets a solid one."""
    bands = _bands(bands); require(isinstance(grow, (int, float)) and grow > 1, 'grow is more than 1')
    image = image.convert('RGBA'); first, rows = outline(image, corners)
    cuts = [0] + [first + round(share * rows) for band in bands for share in band] + [image.height]; pieces = []
    for index, (top, bottom) in enumerate(zip(cuts, cuts[1:])):
        if bottom <= top:
            continue
        piece = image.crop((0, top, image.width, bottom))
        if index % 2:  # a band
            tall = max(1, round((bottom - top) * grow)); colour = piece.convert('RGB').resize((image.width, tall), Image.LANCZOS)
            piece = Image.merge('RGBA', (*colour.split(), piece.getchannel('A').resize((image.width, tall), Image.NEAREST)))
        pieces.append(piece)
    whole = Image.new('RGBA', (image.width, sum(piece.height for piece in pieces)), (255, 255, 255, 255)); at = 0
    for piece in pieces:
        whole.paste(piece, (0, at)); at += piece.height
    return whole


def new_name(name, suffix, drop=('-filled', '-open', '-dark')):
    """The file name of a picture made from `name`: its stem without the suffix of the version it was made from, and `suffix`."""
    stem = name[:-4] if name.lower().endswith('.png') else name
    for old in drop:
        stem = stem.removesuffix(old)
    return f'{stem}-{suffix}.png'
