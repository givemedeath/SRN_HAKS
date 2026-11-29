"""Reading the pictures a pack holds, and the few picture sums a restyle needs.

The game shows a pack's DDS copy of a texture before its TGA (plan, stratum 0), and the packs' DDS copies are BioWare
DDS, which no image library reads: `read` decodes them, so that what a texture looks like "before" is what the game
drew. Everything here is whole-picture arithmetic on arrays; nothing knows about tiles or packs."""
import hashlib
import struct
from pathlib import Path

import numpy as np

from . import require


def _colours(blocks):
    """The sixteen pixels of each DXT colour block: (count, 4, 4, 4) RGBA 0-255, blocks as (count, 8) bytes."""
    c0 = blocks[:, 0].astype(np.uint16) | blocks[:, 1].astype(np.uint16) << 8; c1 = blocks[:, 2].astype(np.uint16) | blocks[:, 3].astype(np.uint16) << 8

    def rgb(c):
        return np.stack([(c >> 11 & 31) * 255 // 31, (c >> 5 & 63) * 255 // 63, (c & 31) * 255 // 31], axis=1).astype(np.int32)
    a, b = rgb(c0), rgb(c1); four = (c0 > c1)[:, None]
    palette = np.stack([a, b, np.where(four, (2 * a + b) // 3, (a + b) // 2), np.where(four, (a + 2 * b) // 3, 0)], axis=1)  # (count, 4, 3)
    alpha = np.full((len(blocks), 4), 255, np.int32); alpha[:, 3] = np.where(four[:, 0], 255, 0)
    bits = blocks[:, 4:8].astype(np.uint32); code = bits[:, 0] | bits[:, 1] << 8 | bits[:, 2] << 16 | bits[:, 3] << 24
    index = (code[:, None] >> (2 * np.arange(16, dtype=np.uint32))[None, :] & 3).astype(np.intp)  # (count, 16), row by row
    rows = np.arange(len(blocks))[:, None]
    return np.concatenate([palette[rows, index], alpha[rows, index][..., None]], axis=2).reshape(len(blocks), 4, 4, 4)


def _alphas(blocks):
    """The sixteen alpha values of each DXT5 alpha block: (count, 4, 4), blocks as (count, 8) bytes."""
    a0, a1 = blocks[:, 0].astype(np.int32), blocks[:, 1].astype(np.int32); eight = (a0 > a1)[:, None]
    steps = np.arange(1, 7)[None, :]
    long = ((7 - steps) * a0[:, None] + steps * a1[:, None]) // 7; short = ((5 - steps) * a0[:, None] + steps * a1[:, None]) // 5
    short[:, 4], short[:, 5] = 0, 255
    palette = np.concatenate([a0[:, None], a1[:, None], np.where(eight, long, short)], axis=1)  # (count, 8)
    code = sum(blocks[:, 2 + byte].astype(np.uint64) << np.uint64(8 * byte) for byte in range(6))
    index = (code[:, None] >> (np.uint64(3) * np.arange(16, dtype=np.uint64))[None, :] & np.uint64(7)).astype(np.intp)
    return palette[np.arange(len(blocks))[:, None], index].reshape(len(blocks), 4, 4)


def decode_dxt(data, width, height, alpha):
    """RGBA pixels (height, width, 4) of one DXT1 (`alpha` false) or DXT5 level, top row first as stored."""
    across, down = -(-width // 4), -(-height // 4); size = 16 if alpha else 8
    require(len(data) >= across * down * size, 'A compressed picture is shorter than its size says')
    blocks = np.frombuffer(data, np.uint8, across * down * size).reshape(across * down, size)
    pixels = _colours(blocks[:, size - 8:])
    if alpha:
        pixels[..., 3] = _alphas(blocks[:, :8])
    whole = pixels.reshape(down, across, 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(down * 4, across * 4, 4)
    return whole[:height, :width].astype(np.uint8)


def read(path, data=None):
    """A pack's picture as a PIL image, RGB or RGBA: a TGA or a standard DDS through the image library, a BioWare DDS
    (width, height, channels, size, alpha, then its largest level) decoded here. Top row first, whatever the file.
    data: the file's bytes, where they come from elsewhere than `path` (an older commit); `path` then names the kind."""
    import io
    from PIL import Image
    path = Path(path); data = path.read_bytes() if data is None else data
    if path.suffix.lower() == '.dds' and data[:4] != b'DDS ':
        require(len(data) > 20, f'{path.name} is no picture')
        width, height, channels = struct.unpack_from('<III', data, 0)
        require(channels in (3, 4) and 0 < width <= 8192 and 0 < height <= 8192, f'{path.name} is no BioWare DDS')
        # A BioWare DDS holds its bottom row first: against the TGA copy of `sidewalk10` the rows as stored differed by
        # 13 in 255 on average and turned over by 2.5, the compression's own loss (2026-11-18).
        pixels = np.ascontiguousarray(decode_dxt(data[20:], width, height, channels == 4)[::-1])
        return Image.fromarray(pixels, 'RGBA') if channels == 4 else Image.fromarray(pixels[..., :3], 'RGB')
    with Image.open(io.BytesIO(data), formats=['TGA'] if path.suffix.lower() == '.tga' else None) as picture:
        if picture.mode not in ('RGBA', 'LA', 'P'):
            return picture.convert('RGB')
        whole = picture.convert('RGBA')  # kept with its alpha only where some of it is see-through
        return whole if whole.getextrema()[3][0] < 255 else whole.convert('RGB')


def levels(path):
    """How many levels a standard DDS file states (its mip chain, the largest counted)."""
    data = Path(path).read_bytes()[:32]
    require(data[:4] == b'DDS ' and len(data) == 32, f'{Path(path).name} is no standard DDS')
    return max(struct.unpack_from('<I', data, 28)[0], 1)


def whole_chain(width, height):
    """The levels of a whole mip chain: down to one pixel on the longer side."""
    return max(width, height).bit_length()


def _wrapped_blur(values, radius):
    """A box blur that wraps at the edges, so a tiling picture stays one: a running sum over the picture wrapped by
    `radius` each way, two passes whatever the radius."""
    if radius < 1:
        return values
    out = values.astype(np.float64); width = 2 * radius + 1
    for axis in (0, 1):
        size = out.shape[axis]; index = np.arange(-radius - 1, size + radius) % size  # one extra before, for the difference
        total = np.cumsum(np.take(out, index, axis=axis), axis=axis)
        out = (np.take(total, np.arange(width, width + size), axis=axis) - np.take(total, np.arange(size), axis=axis)) / width
    return out


def relief(height, strength=2.0, *, wrap=True):
    """A normal map (uint8 RGB, +Y up the picture as the game reads one) from a height picture 0-1, lighter being
    higher. `strength` is how many pixels of rise full white stands over black; `wrap` treats the picture as tiling."""
    height = np.asarray(height, np.float64)
    if wrap:
        dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) / 2; dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) / 2
    else:
        dy, dx = np.gradient(height)
    normal = np.dstack([-dx * strength, dy * strength, np.ones_like(height)])  # rows run down the picture: up is -row
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    return np.uint8(np.clip(normal * 0.5 + 0.5, 0, 1) * 255 + 0.5)


def height_of(colour, *, detail=2, broad=24):
    """A height picture 0-1 guessed from a colour picture: its brightness with the broad light and shade taken out, so
    that mortar lines and cracks sink and nothing leans with a stain. For a picture that came with no relief of its own."""
    grey = np.asarray(colour, np.float64)[..., :3] @ np.array([0.2126, 0.7152, 0.0722]) / 255
    fine = _wrapped_blur(grey, detail // 2) - _wrapped_blur(grey, broad)
    spread = max(float(np.percentile(np.abs(fine), 99)), 1e-6)
    return np.clip(fine / spread * 0.5 + 0.5, 0, 1)


def delit(colour, strength=0.6, *, broad=None, alpha=None):
    """`colour` (uint8 RGB array) with the light and shade painted into it taken out, `strength` 0-1 of the way: each
    pixel is brightened or darkened by how far the picture's broad brightness round it (a blur `broad` pixels wide,
    an eighth of its shorter side by default) stands from the mean. Fine detail (grain, joints, rivets) and the mean
    colour stay; a gradient, a painted shadow or a hot spot flattens, so the game's lights do the shading (PBR plan,
    de-lighting). The change per pixel is held between half and twice, so a dark panel the painter meant stays dark."""
    require(0.0 <= float(strength) <= 1.0, 'De-lighting strength is 0-1')
    colour = np.asarray(colour, np.float64)[..., :3]
    grey = colour @ np.array([0.2126, 0.7152, 0.0722])
    radius = int(broad) if broad else max(4, min(grey.shape) // 8)
    # An atlas lays its parts on black: empty pixels count for nothing in the broad brightness and are left as they are,
    # or a part beside them is taken for shadowed and brightened (fence sheet, 2026-11-28).
    used = (grey > 6).astype(np.float64)
    if alpha is not None:
        used *= np.asarray(alpha, np.float64) >= 128
    blur = lambda values: _wrapped_blur(_wrapped_blur(values, radius), radius)  # two box passes, close to a Gaussian
    shade = blur(grey * used) / np.maximum(blur(used), 1e-3)
    mean = float((grey * used).sum() / max(used.sum(), 1.0))
    factor = np.clip((max(mean, 1.0) / np.maximum(shade, 1.0)) ** float(strength), 0.5, 2.0)
    factor = np.where(used > 0, factor, 1.0)
    return np.uint8(np.clip(colour * factor[..., None], 0, 255) + 0.5)


def toned(colour, like, amount=1.0):
    """`colour` (uint8 RGB array) with its mean colour moved `amount` of the way to that of the picture `like`, its
    light and dark kept: how a master takes the place of a texture without the district changing colour."""
    colour = np.asarray(colour, np.float64)[..., :3]; target = np.asarray(like, np.float64)[..., :3].reshape(-1, 3).mean(axis=0)
    mean = colour.reshape(-1, 3).mean(axis=0)
    scale = 1 + (target / np.maximum(mean, 1) - 1) * amount
    return np.uint8(np.clip(colour * scale, 0, 255) + 0.5)


def recoloured(colour, like, share=0.06):
    """`colour` (uint8 RGB array) with the broad colours of the picture `like` and its own detail: a generator asked to
    keep a red wood drew half of it blue (2026-11-25). Broad is wider than `share` of the picture's shorter side."""
    from PIL import Image
    colour = np.asarray(colour)[..., :3]; height, width = colour.shape[:2]; radius = max(1, round(min(height, width) * share))
    like = np.asarray(Image.fromarray(np.ascontiguousarray(np.asarray(like)[..., :3])).resize((width, height), Image.LANCZOS))
    broad = lambda values: np.dstack([_wrapped_blur(values[..., channel].astype(np.float64), radius) for channel in range(3)])
    return np.uint8(np.clip(colour * np.clip((broad(like) + 2) / (broad(colour) + 2), 0.2, 5), 0, 255) + 0.5)


def joined(colour, strip=0.12):
    """`colour` (uint8 RGB array) made to meet itself where it repeats: near each edge it fades into what lies half a
    picture away, which runs on across that edge. For a plain material; a pattern would show doubled in the strip."""
    values = np.asarray(colour)[..., :3].astype(np.float64)
    for axis in (1, 0):
        size = values.shape[axis]; place = (np.arange(size) + 0.5) / size; near = np.clip(np.minimum(place, 1 - place) / strip, 0, 1); keep = near * near * (3 - 2 * near)
        keep = keep[None, :, None] if axis == 1 else keep[:, None, None]
        values = values * keep + np.roll(values, size // 2, axis=axis) * (1 - keep)
    return np.uint8(values + 0.5)


def graded(colour, grade):
    """`colour` (uint8 RGB array) as a district's grade leaves it. grade: {saturation (1 keeps it, 0 is grey), contrast
    (about the picture's own mean brightness, 1 keeps it), gain (brightness, 1 keeps it), tint ([red, green, blue]
    multipliers), paint (0-1: how far what is painted on the surface, a lane line or a kerb mark, is spared the grade;
    paint is what stands well above the picture's middle brightness or is strongly coloured)}, each optional. Nothing
    here depends on where in the picture a pixel is, so a tiling picture still tiles and no stain is added to read as a
    repeat."""
    unknown = set(grade) - {'saturation', 'contrast', 'gain', 'tint', 'paint'}; require(not unknown, 'A grade has no ' + ', '.join(sorted(unknown)))
    values = np.asarray(colour, np.float64)[..., :3]
    if grade.get('paint'):
        plain = graded(colour, {key: value for key, value in grade.items() if key != 'paint'}).astype(np.float64)
        light = values @ np.array([0.2126, 0.7152, 0.0722]); chroma = values.max(axis=2) - values.min(axis=2)
        painted = np.maximum(np.clip((light - np.median(light) - 25) / 25, 0, 1), np.clip((chroma - 50) / 30, 0, 1))[..., None] * float(grade['paint'])
        return np.uint8(plain * (1 - painted) + values * painted + 0.5)
    grey = (values @ np.array([0.2126, 0.7152, 0.0722]))[..., None]
    values = grey + (values - grey) * float(grade.get('saturation', 1.0))
    middle = float(grey.mean()); values = middle + (values - middle) * float(grade.get('contrast', 1.0))
    tint = np.asarray(grade.get('tint', (1.0, 1.0, 1.0)), np.float64); require(tint.shape == (3,), 'A grade\'s tint is red, green and blue')
    return np.uint8(np.clip(values * float(grade.get('gain', 1.0)) * tint, 0, 255) + 0.5)


def offset_seams(colour):
    """How much a picture jumps where it wraps, against how much it changes from pixel to pixel within: about 1 for a
    picture that tiles, far above for one that does not. Left to right, then top to bottom."""
    grey = np.asarray(colour, np.float64)[..., :3].mean(axis=2)
    within = (np.abs(np.diff(grey, axis=1)).mean() + 1e-6, np.abs(np.diff(grey, axis=0)).mean() + 1e-6)
    return (float(np.abs(grey[:, 0] - grey[:, -1]).mean() / within[0]), float(np.abs(grey[0] - grey[-1]).mean() / within[1]))


def stain_field(shape, scale, seed, stretch=1.0):
    """Tileable noise in 0-1: white noise blurred in the frequency domain, so it wraps at every edge. `scale` is the
    size of a blotch as a share of the picture; `stretch` above 1 draws it out downwards (streaks)."""
    height, width = shape; rng = np.random.default_rng(seed)
    fy, fx = np.fft.fftfreq(height)[:, None], np.fft.fftfreq(width)[None, :]
    sigma = 1.0 / (scale * max(height, width) * np.pi)
    spectrum = np.fft.fft2(rng.standard_normal(shape)) * np.exp(-((fx / sigma) ** 2 + (fy * stretch / sigma) ** 2) / 2)
    values = np.real(np.fft.ifft2(spectrum)); values -= values.min(); top = values.max()
    return values / top if top > 0 else values


def stained(made, name, amount):
    """`made` with grime laid over it: soft soot and damp patches, fine grime and streaks running down, darker and duller
    where they lie, the same on every tiling of the texture. amount 0-1."""
    colour = made['colour'].astype(np.float64); shape = colour.shape[:2]
    seed = int(hashlib.sha256(name.encode()).hexdigest()[:8], 16)
    rough = stain_field(shape, 0.3, seed) * 0.55 + stain_field(shape, 0.1, seed + 4) * 0.3 + stain_field(shape, 0.03, seed + 5) * 0.15
    soot = np.clip((rough - 0.4) / 0.5, 0, 1)  # soft-edged: a texture repeats across a wall, and hard blotches repeat with it
    damp = np.clip(((stain_field(shape, 0.25, seed + 1) * 0.7 + stain_field(shape, 0.05, seed + 6) * 0.3) - 0.5) / 0.35, 0, 1)
    streak = np.clip((stain_field(shape, 0.012, seed + 2, stretch=25.0) - 0.55) / 0.3, 0, 1)
    fine = stain_field(shape, 0.008, seed + 3)
    mask = np.clip(soot * 0.35 + streak * 0.8 + (fine - 0.5) * 0.5, 0, 1) * amount
    colour *= (1 - 0.5 * mask)[..., None]
    colour = colour * (1 - 0.35 * damp[..., None] * amount) + np.array([38, 40, 30]) * 0.35 * damp[..., None] * amount
    out = dict(made); out['colour'] = np.uint8(np.clip(colour + 0.5, 0, 255))
    if 'roughness' in made:
        rough = np.asarray(made['roughness'], np.float64); require(rough.shape == shape, 'A roughness map is the colour\'s size')
        out['roughness'] = np.clip(rough + 0.25 * mask, 0, 1)
    return out


def wrapped_rows(picture, band=0.06):
    """`picture` (an array) made to run on from its bottom row into its top: within `band` of either edge it fades into
    itself moved half its height, which is seamless there, so a facade stacked floor on floor shows no hard line."""
    values = np.asarray(picture).astype(np.float64); height = values.shape[0]; edge = max(1.0, band * height)
    away = np.minimum(np.arange(height), height - 1 - np.arange(height)).astype(np.float64)
    weight = np.clip(1 - away / edge, 0, 1).reshape((height,) + (1,) * (values.ndim - 1))
    moved = np.roll(values, height // 2, axis=0)
    out = values * (1 - weight) + moved * weight
    return np.uint8(np.clip(out + 0.5, 0, 255)) if np.asarray(picture).dtype == np.uint8 else out
